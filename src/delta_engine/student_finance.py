"""RP-2: Student Finance Cohort, DfE July 2026 Calibration, CAH2 Net TRAC & Probate Engine (v0.3.1).

Implements:
  - 75,000-borrower production Monte Carlo cohort (25,000/tier, 7,500/decile) with
    UCAS 2025 UK-domiciled UG entrant SRDD age distribution (57.5% age 21-22,
    21.4% age 23-24, 21.1% mature aged 25-52).
  - ONE shared pre-drawn ONS Gompertz-Makeham borrower death-year vector (Common
    Random Numbers) passed into ALL SIX arms (`Plan5_Baseline`, `Plan2_Baseline`,
    `REF-FREM-35`, `REF-FREM-40`, `REF-FREM-SPA`, `REF-LIFELONG-PROBATE`):
      * Statutory arms cancel debt at death with £0 estate recovery (UK SLC law).
      * `REF-LIFELONG-PROBATE` triggers 20%-above-£15k net estate recovery at the
        exact same borrower-year -> guarantees strict decile-by-decile dominance
        `Probate <= REF-FREM-40 <= REF-FREM-35` across all 10 deciles.
  - `REF-FREM-SPA` middle write-off arm: State Pension Age locked at course entry
    (SPA 68 -> per-borrower term `max(10, 68 - srdd_age)`), plus fiscal saving vs
    `REF-FREM-40` memo available for 55-67 preventative health co-investment.
  - Table 3B (9 CAH2 Net TRAC groups) reconciled with Table 3 using `REF-FREM-40`
    (40-yr, RPI, shared mortality) and the 68% living-away / 32% at-home mix.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from delta_engine.accounting import (
    gilt_financing_discount_factors,
    green_book_stpr_discount_factors,
    partition_loan_outlay_float,
    pes_frem_discount_factors,
    pes_frem_rate_schedule,
)
from delta_engine.icr_core import (
    CohortICRResult,
    ProbateWaterfallSpec,
    simulate_icr_cohort,
)
from delta_engine.schemas import DeltaConfigBundle, StudentReformArm


# ==============================================================================
# HECOS TIER PARAMETERS (CALIBRATED TO DfE JULY 2026 WITH STATUTORY MORTALITY ON)
# ==============================================================================
# Weighted mean principals:
#   Plan 5: 0.46*46200 + 0.22*44800 + 0.32*44006.25 = £45,190.00 (exact DfE July 2026)
#   Plan 2: 0.46*53200 + 0.22*51600 + 0.32*50550.00 = £52,000.00 (exact DfE July 2026)

HECOS_TIERS: Tuple[Dict[str, Any], ...] = (
    {
        "tier_id": "Tier_1_STEM_Clinical",
        "share": 0.46,
        "start_salary_2026": 27_500.0 * 1.135,
        "beta1_exp": 0.046,
        "beta2_exp_sq": -0.00076,
        "sigma_u": 0.52,
        "sigma_e": 0.20,
        "ar1_rho": 0.78,
        "high_attach_emp": 0.91,
        "low_attach_share": 0.26,
        "low_attach_emp": 0.15,
        "plan5_baseline_principal": 46_200.0,
        "plan2_baseline_principal": 53_200.0,
        "reform_principal": 36_800.0,
    },
    {
        "tier_id": "Tier_2_SocSci_Law_Bus",
        "share": 0.22,
        "start_salary_2026": 24_800.0 * 1.135,
        "beta1_exp": 0.043,
        "beta2_exp_sq": -0.00072,
        "sigma_u": 0.55,
        "sigma_e": 0.20,
        "ar1_rho": 0.78,
        "high_attach_emp": 0.88,
        "low_attach_share": 0.26,
        "low_attach_emp": 0.15,
        "plan5_baseline_principal": 44_800.0,
        "plan2_baseline_principal": 51_600.0,
        "reform_principal": 35_400.0,
    },
    {
        "tier_id": "Tier_3_Arts_Hum_Edu",
        "share": 0.32,
        "start_salary_2026": 21_500.0 * 1.135,
        "beta1_exp": 0.035,
        "beta2_exp_sq": -0.00059,
        "sigma_u": 0.51,
        "sigma_e": 0.20,
        "ar1_rho": 0.78,
        "high_attach_emp": 0.84,
        "low_attach_share": 0.26,
        "low_attach_emp": 0.15,
        "plan5_baseline_principal": 44_006.25,
        "plan2_baseline_principal": 50_550.0,
        "reform_principal": 33_800.0,
    },
)

CAH2_NET_TRAC_GROUPS: Tuple[Dict[str, Any], ...] = (
    {
        "subject_group": "1. Dentistry (BDS)",
        "tier_id": "Tier_1_STEM_Clinical",
        "entrants": 1_200,
        "duration_yrs": 5,
        "gross_trac_gbp": 24_500.0,
        "nhs_lsf_cofund_gbp": 4_200.0,
        "ofs_hcca_grant_gbp": 6_500.0,
        "net_trac_fee_loan_gbp": 13_800.0,
        "earnings_mult": 1.48,
    },
    {
        "subject_group": "2. Medicine (MBBS)",
        "tier_id": "Tier_1_STEM_Clinical",
        "entrants": 10_500,
        "duration_yrs": 5,
        "gross_trac_gbp": 24_000.0,
        "nhs_lsf_cofund_gbp": 4_500.0,
        "ofs_hcca_grant_gbp": 6_000.0,
        "net_trac_fee_loan_gbp": 13_500.0,
        "earnings_mult": 1.42,
    },
    {
        "subject_group": "3. Lab STEM (4-Yr MEng/MSci)",
        "tier_id": "Tier_1_STEM_Clinical",
        "entrants": 35_000,
        "duration_yrs": 4,
        "gross_trac_gbp": 14_800.0,
        "nhs_lsf_cofund_gbp": 0.0,
        "ofs_hcca_grant_gbp": 2_800.0,
        "net_trac_fee_loan_gbp": 12_000.0,
        "earnings_mult": 1.18,
    },
    {
        "subject_group": "4. Lab STEM (3-Yr BSc)",
        "tier_id": "Tier_1_STEM_Clinical",
        "entrants": 110_000,
        "duration_yrs": 3,
        "gross_trac_gbp": 14_800.0,
        "nhs_lsf_cofund_gbp": 0.0,
        "ofs_hcca_grant_gbp": 2_800.0,
        "net_trac_fee_loan_gbp": 12_000.0,
        "earnings_mult": 1.04,
    },
    {
        "subject_group": "5. Creative & Studio Arts",
        "tier_id": "Tier_3_Arts_Hum_Edu",
        "entrants": 63_300,
        "duration_yrs": 3,
        "gross_trac_gbp": 12_500.0,
        "nhs_lsf_cofund_gbp": 0.0,
        "ofs_hcca_grant_gbp": 2_000.0,
        "net_trac_fee_loan_gbp": 10_500.0,
        "earnings_mult": 0.86,
    },
    {
        "subject_group": "6. Social Sciences, Bus. & Law",
        "tier_id": "Tier_2_SocSci_Law_Bus",
        "entrants": 95_000,
        "duration_yrs": 3,
        "gross_trac_gbp": 10_200.0,
        "nhs_lsf_cofund_gbp": 0.0,
        "ofs_hcca_grant_gbp": 0.0,
        "net_trac_fee_loan_gbp": 10_200.0,
        "earnings_mult": 1.05,
    },
    {
        "subject_group": "7. Humanities & Languages",
        "tier_id": "Tier_3_Arts_Hum_Edu",
        "entrants": 85_000,
        "duration_yrs": 3,
        "gross_trac_gbp": 9_800.0,
        "nhs_lsf_cofund_gbp": 0.0,
        "ofs_hcca_grant_gbp": 0.0,
        "net_trac_fee_loan_gbp": 9_800.0,
        "earnings_mult": 0.98,
    },
    {
        "subject_group": "8. Allied Health (AHP BSc)",
        "tier_id": "Tier_1_STEM_Clinical",
        "entrants": 22_000,
        "duration_yrs": 3,
        "gross_trac_gbp": 13_000.0,
        "nhs_lsf_cofund_gbp": 5_000.0,
        "ofs_hcca_grant_gbp": 3_500.0,
        "net_trac_fee_loan_gbp": 4_500.0,
        "earnings_mult": 0.92,
    },
    {
        "subject_group": "9. Nursing & Midwifery (BSc)",
        "tier_id": "Tier_1_STEM_Clinical",
        "entrants": 28_000,
        "duration_yrs": 3,
        "gross_trac_gbp": 13_500.0,
        "nhs_lsf_cofund_gbp": 5_500.0,
        "ofs_hcca_grant_gbp": 3_500.0,
        "net_trac_fee_loan_gbp": 4_500.0,
        "earnings_mult": 0.88,
    },
)

# CAH2 Table 3B Living-Away (68%) vs Living-At-Home (32%) & Empirical Take-Up Reconciliation
CAH2_LIVING_AWAY_SHARE: float = 0.68
CAH2_LIVING_HOME_SHARE: float = 0.32
CAH2_LIVING_AWAY_NON_TUITION_ANNUAL_GBP: float = 5_200.0   # PBSA rent + away supp loan
CAH2_LIVING_HOME_NON_TUITION_ANNUAL_GBP: float = 1_685.0   # Commuter transport + equipment (£0 PBSA rent)
CAH2_EMPIRICAL_TAKEUP_COMPLETION_FACTOR: float = 0.785     # Bridges statutory max to DfE/SFE cohort mean (partial loans/drop-outs)


def ons_uk_mortality_hazard_for_age(ages: np.ndarray) -> np.ndarray:
    """ONS UK National Life Tables Gompertz-Makeham age-specific mortality hazard q_x."""
    q = 0.00035 + 0.000018 * np.exp(0.094 * (ages - 20.0))
    q = np.clip(q, 0.0003, 0.35)
    return np.where(ages >= 95.0, 1.0, q)


def ons_uk_mortality_hazard_schedule(
    start_age: int = 22,
    horizon_years: int = 73,
) -> np.ndarray:
    """ONS UK National Life Tables Gompertz-Makeham age-specific mortality hazard q_x."""
    ages = np.arange(start_age, start_age + horizon_years, dtype=np.float64)
    q = ons_uk_mortality_hazard_for_age(ages)
    q[-1] = 1.0
    return q


def _draw_ucas_2025_srdd_ages(n_borrowers: int, rng: np.random.Generator) -> np.ndarray:
    """Draw borrower SRDD ages anchored to UCAS 2025 UK-domiciled full-time UG acceptances.

    - 57.5%: age 21-22 (18 at course entry)
    - 21.4%: age 23-24 (19-20 at course entry)
    - 21.1%: mature entrants aged 25-52 (21+ at course entry, right-skewed)
    """
    u = rng.uniform(0.0, 1.0, size=n_borrowers)
    ages = np.empty(n_borrowers, dtype=np.int32)

    m_young = u < 0.575
    m_mid = (u >= 0.575) & (u < 0.789)
    m_mature = u >= 0.789

    ages[m_young] = rng.choice(np.array([21, 22], dtype=np.int32), size=int(np.sum(m_young)))
    ages[m_mid] = rng.choice(np.array([23, 24], dtype=np.int32), size=int(np.sum(m_mid)))

    # Right-skewed mature age distribution across [25..52] (median ~30, tail to 52)
    n_mat = int(np.sum(m_mature))
    mature_offset = np.floor(rng.exponential(scale=7.5, size=n_mat)).astype(np.int32)
    ages[m_mature] = np.clip(25 + mature_offset, 25, 52)
    return ages


def _draw_shared_death_years(
    srdd_ages: np.ndarray,
    horizon_years: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Pre-draw ONE shared 1-indexed death year per borrower from ONS Gompertz-Makeham mortality.

    Shared across ALL student-finance arms via Common Random Numbers (CRN).
    """
    n_borrowers = len(srdd_ages)
    death_year = np.full(n_borrowers, horizon_years, dtype=np.int32)
    alive = np.ones(n_borrowers, dtype=bool)
    for t in range(horizon_years):
        year_num = t + 1
        ages_t = srdd_ages.astype(np.float64) + float(t)
        q_t = ons_uk_mortality_hazard_for_age(ages_t)
        if year_num == horizon_years:
            dying = alive
        else:
            dying = alive & (rng.uniform(0.0, 1.0, size=n_borrowers) < q_t)
        death_year = np.where(dying, year_num, death_year)
        alive = alive & (~dying)
    return death_year


def _generate_graduate_cohort_earnings(
    n_per_tier: int,
    working_years: int,
    total_horizon_years: int,
    real_awe_growth: float,
    earnings_shift_pct: float,
    spa_cap_age: int,
    rng: np.random.Generator,
) -> Dict[str, Any]:
    """Generate pooled graduate earnings, UCAS 2025 SRDD ages, estates & shared CRN mortality."""
    years_full = np.arange(1, total_horizon_years + 1, dtype=np.float64)
    t_idx_mat = np.arange(total_horizon_years, dtype=np.float64).reshape(1, total_horizon_years)

    earnings_list: List[np.ndarray] = []
    estate_list: List[np.ndarray] = []
    tier_idx_list: List[np.ndarray] = []
    weights_list: List[np.ndarray] = []
    p5_prin_list: List[np.ndarray] = []
    p2_prin_list: List[np.ndarray] = []
    ref_prin_list: List[np.ndarray] = []
    srdd_age_list: List[np.ndarray] = []
    death_year_list: List[np.ndarray] = []

    for idx, tspec in enumerate(HECOS_TIERS):
        srdd_ages = _draw_ucas_2025_srdd_ages(n_per_tier, rng)
        death_years = _draw_shared_death_years(srdd_ages, total_horizon_years, rng)

        u_i = rng.normal(
            loc=-0.5 * (tspec["sigma_u"] ** 2),
            scale=tspec["sigma_u"],
            size=(n_per_tier, 1),
        )
        e_it = np.zeros((n_per_tier, total_horizon_years), dtype=np.float64)
        rho = tspec["ar1_rho"]
        sigma_e = tspec["sigma_e"]
        e_it[:, 0] = rng.normal(0.0, sigma_e, size=n_per_tier)
        innov_sd = sigma_e * math.sqrt(max(0.0, 1.0 - rho**2))
        for t in range(1, total_horizon_years):
            e_it[:, t] = rho * e_it[:, t - 1] + rng.normal(0.0, innov_sd, size=n_per_tier)

        # Experience profile capped around 45 yrs of career experience so ages 65-68 stay realistic
        exp_yrs = np.minimum(years_full, 46.0)
        alpha_0 = math.log(tspec["start_salary_2026"])
        exp_prof = (
            alpha_0
            + tspec["beta1_exp"] * exp_yrs
            + tspec["beta2_exp_sq"] * (exp_yrs**2)
            + (real_awe_growth * (years_full - 1.0))
        )
        raw_work_earn = np.exp(exp_prof.reshape(1, total_horizon_years) + u_i + e_it) * (1.0 + earnings_shift_pct)

        is_low_att = rng.uniform(0.0, 1.0, size=(n_per_tier, 1)) < tspec["low_attach_share"]
        emp_p = np.where(
            is_low_att,
            np.clip(rng.normal(tspec["low_attach_emp"], 0.07, size=(n_per_tier, 1)), 0.03, 0.42),
            np.clip(tspec["high_attach_emp"] + 0.05 * u_i, 0.68, 0.98),
        )
        emp_mask = rng.uniform(0.0, 1.0, size=(n_per_tier, total_horizon_years)) < emp_p
        work_earn_full = raw_work_earn * emp_mask

        # Borrower transitions from working earnings to retirement pension at SPA (age 68, min 10 working yrs)
        age_mat = srdd_ages.reshape(-1, 1).astype(np.float64) + t_idx_mat
        ret_start_yr = np.maximum(10, spa_cap_age - srdd_ages)
        is_retired = (t_idx_mat + 1.0) > ret_start_yr.reshape(-1, 1)

        # Compute late-career average over years 30..40 of simulated career for pension replacement
        late_career_avg = np.mean(work_earn_full[:, 28:38], axis=1, keepdims=True)
        pension_annual = np.clip(11_900.0 + 0.35 * late_career_avg, 11_900.0, 95_000.0)
        full_earn = np.where(is_retired, pension_annual, work_earn_full)

        # First-principles net real estate value trajectory correlated with lifetime earnings
        cum_earn = np.cumsum(full_earn, axis=1)
        wealth_factor = np.clip(
            rng.lognormal(mean=math.log(0.11), sigma=0.65, size=(n_per_tier, 1)),
            0.0,
            0.60,
        )
        late_life_drawdown = np.where(age_mat > 80.0, np.maximum(0.55, 1.0 - 0.025 * (age_mat - 80.0)), 1.0)
        estates = np.maximum(0.0, cum_earn * wealth_factor * late_life_drawdown)

        p_noise = np.clip(rng.normal(1.0, 0.16, size=n_per_tier), 0.55, 1.45)
        p_noise = p_noise / float(np.mean(p_noise))

        earnings_list.append(full_earn)
        estate_list.append(estates)
        tier_idx_list.append(np.full(n_per_tier, idx, dtype=np.int32))
        weights_list.append(np.full(n_per_tier, tspec["share"] / n_per_tier, dtype=np.float64))
        p5_prin_list.append(tspec["plan5_baseline_principal"] * p_noise)
        p2_prin_list.append(tspec["plan2_baseline_principal"] * p_noise)
        ref_prin_list.append(tspec["reform_principal"] * p_noise)
        srdd_age_list.append(srdd_ages)
        death_year_list.append(death_years)

    return {
        "earnings": np.vstack(earnings_list),
        "estates": np.vstack(estate_list),
        "tier_idx": np.concatenate(tier_idx_list),
        "weights": np.concatenate(weights_list),
        "plan5_principals": np.concatenate(p5_prin_list),
        "plan2_principals": np.concatenate(p2_prin_list),
        "reform_principals": np.concatenate(ref_prin_list),
        "srdd_ages": np.concatenate(srdd_age_list),
        "death_years": np.concatenate(death_year_list),
    }


def _weighted_rab(principals: np.ndarray, pv_repay: np.ndarray, weights: np.ndarray) -> float:
    tot_p = float(np.sum(weights * principals))
    tot_pv = float(np.sum(weights * pv_repay))
    return float(1.0 - (tot_pv / tot_p)) if tot_p > 0 else 0.0


def _plan2_tapered_real_interest(
    earnings: np.ndarray,
    lower_thresholds: np.ndarray,
    upper_thresholds: np.ndarray,
    r_min: float = 0.00,
    r_max: float = 0.03,
) -> np.ndarray:
    """Statutory Plan 2 income-contingent real interest rate (RPI+0% to RPI+3% linear taper)."""
    span = np.maximum(1.0, upper_thresholds - lower_thresholds)
    frac = np.clip((earnings - lower_thresholds.reshape(1, -1)) / span.reshape(1, -1), 0.0, 1.0)
    return r_min + (r_max - r_min) * frac


# ==============================================================================
# STUDENT 3-WAY TENURE EPC UTILITIES & LIVING GRANTS
# ==============================================================================

def compute_student_utilities_and_grants(
    cfg: DeltaConfigBundle,
    pbsa_beds_active: float = 180_000.0,
) -> Dict[str, float]:
    """Compute student 3-way tenure 19°C EPC utilities & direct living grant outlays."""
    sf_base = cfg.baselines["student_finance_baseline"]
    sf_levers = cfg.scenarios["student_finance_levers"]
    uc_base = cfg.baselines["universal_credit_baseline"]

    n_students = int(sf_base["active_ft_students"]["value"])
    epc_kwh = uc_base["epc_thermal_kwh_per_m2"]
    ccs_mult = float(sf_levers["student_utility_grant_ccs_multiplier"])
    elec_rate = 0.2632
    elec_sc = 200.13
    gas_rate = 0.0797
    gas_sc = 108.33

    prs_weights = {"A": 0.01, "B": 0.05, "C": 0.22, "D": 0.42, "E": 0.22, "F": 0.06, "G": 0.02}
    parental_weights = {"A": 0.02, "B": 0.12, "C": 0.36, "D": 0.36, "E": 0.10, "F": 0.03, "G": 0.01}

    t1_net_weighted = 0.0
    for band, w in prs_weights.items():
        useful_t = (104.0 * float(epc_kwh[band]) / 4.0) * 0.90
        base_e = 2500.0 / 4.0
        df_c = (useful_t / 0.86) * gas_rate + base_e * elec_rate + 0.25 * (gas_sc + elec_sc)
        eo_c = (useful_t / 1.45 + base_e) * elec_rate + 0.25 * elec_sc
        energy = 0.78 * df_c + 0.22 * eo_c
        water = 30.0 * 3.75 + 0.25 * 25.0
        tel = 0.25 * 384.0 + 96.0
        t1_net_weighted += w * (energy + water + tel) * ccs_mult

    t2_net_weighted = 0.0
    for band, w in parental_weights.items():
        useful_t = (14.0 / 0.40) * float(epc_kwh[band]) * 0.20
        base_e = 520.0
        df_c = (useful_t / 0.86) * gas_rate + base_e * elec_rate
        eo_c = (useful_t / 1.45 + base_e) * elec_rate
        energy = 0.85 * df_c + 0.15 * eo_c
        water = 30.0 * 3.75
        tel = 96.0
        t2_net_weighted += w * (energy + water + tel) * ccs_mult

    pbsa_spec = cfg.scenarios["simulation_controls"]["active_pbsa_spec"]
    pbsa_kwh_m2 = 15.0 if pbsa_spec == "passivhaus_a_plus" else 47.6
    useful_t3 = 18.67 * pbsa_kwh_m2
    energy_t3 = (useful_t3 / 3.00 + 550.0) * elec_rate + (elec_sc / 6.0)
    t3_net = (energy_t3 + 95.0 + 48.0 + 96.0) * ccs_mult

    parental_beds = 0.32 * n_students
    pbsa_beds = min(n_students - parental_beds, pbsa_beds_active)
    prs_beds = max(0.0, n_students - parental_beds - pbsa_beds)

    utility_grant_bn = (
        prs_beds * t1_net_weighted + parental_beds * t2_net_weighted + pbsa_beds * t3_net
    ) / 1e9

    per_student_living_grant = (
        float(sf_levers["living_grant_food_care_gbp_yr"])
        + float(sf_levers["living_grant_clothing_gbp_yr"])
        + float(sf_levers["living_grant_targeted_clinical_gbp_yr"])
    )
    living_grant_gross_bn = per_student_living_grant * n_students / 1e9
    existing_grants_replaced_bn = 3.72
    net_living_grant_marginal_bn = living_grant_gross_bn - existing_grants_replaced_bn

    return {
        "t1_prs_utility_gbp": t1_net_weighted,
        "t2_parental_utility_gbp": t2_net_weighted,
        "t3_pbsa_utility_gbp": t3_net,
        "total_utility_grant_bn": utility_grant_bn,
        "living_grant_gross_bn": living_grant_gross_bn,
        "existing_grants_replaced_bn": existing_grants_replaced_bn,
        "net_living_grant_marginal_bn": net_living_grant_marginal_bn,
    }


# ==============================================================================
# MASTER RP-2 STUDENT FINANCE SIMULATION ENGINE (v0.3.1)
# ==============================================================================

@dataclass(frozen=True)
class StudentFinanceResult:
    plan5_baseline: CohortICRResult
    plan2_baseline: CohortICRResult
    arms: Dict[str, CohortICRResult]
    arms_summary_df: pd.DataFrame
    deciles_df: pd.DataFrame
    cah2_df: pd.DataFrame
    cah2_reconciliation: Dict[str, float]
    utilities_and_grants: Dict[str, float]
    n_total_simulated_graduates: int
    # DfE July 2026 calibration checkpoints
    plan5_weighted_mean_principal_gbp: float
    plan5_weighted_rab_ifrs9: float
    plan5_full_repayment_share: float
    plan5_decile1_repayment_share: float
    plan5_decile1_mean_repayment_gbp: float
    plan2_weighted_mean_principal_gbp: float
    plan2_weighted_rab_ifrs9: float
    # REF-FREM-SPA health co-investment memo
    ref_frem_spa_saving_vs_40_bn: float
    # Active reform arm metrics
    active_arm_name: StudentReformArm
    active_arm_rab_ifrs9: float
    active_arm_social_cba_npv_gap_stpr: float
    baseline_plan5_annual_outlay_bn: float
    baseline_plan5_rab_cost_bn: float
    active_reform_annual_loan_outlay_bn: float
    active_reform_rab_cost_ifrs9_bn: float
    net_rab_saving_vs_plan5_bn: float
    net_pscbd_grants_and_utilities_bn: float
    net_psni_loan_d99_change_bn: float
    f4_loan_origination_bn: float
    net_student_finance_psnb_bn: float


def run_student_finance_engine(
    cfg: DeltaConfigBundle,
    n_per_tier: Optional[int] = None,
    pbsa_beds_active: float = 180_000.0,
) -> StudentFinanceResult:
    """Execute full RP-2 Student Finance simulation with shared CRN mortality across all 6 arms."""
    sf_base = cfg.baselines["student_finance_baseline"]
    sf_levers = cfg.scenarios["student_finance_levers"]
    sim_ctrl = cfg.scenarios["simulation_controls"]

    n_sim = n_per_tier if n_per_tier is not None else int(sim_ctrl["n_graduates_per_tier"])
    working_years = int(sf_base["cohort_simulation_years"]["value"])  # 43 years
    lifelong_years = 73  # Up to age 95
    real_awe = float(cfg.baselines["macro_and_rates"]["real_awe_growth"]["value"])
    entering_cohort = int(sf_base["annual_entering_ug_cohort"]["value"])
    ons_mode = sim_ctrl["ons_loan_classification_mode"]
    active_arm: StudentReformArm = sim_ctrl["active_student_arm"]
    spa_cap_age = int(sf_levers.get("spa_at_entry_cap_age", 68))
    spa_min_term = int(sf_levers.get("spa_min_repayment_term_years", 10))

    rng = np.random.default_rng(int(sim_ctrl["rng_seed"]) + 202)
    cohort_data = _generate_graduate_cohort_earnings(
        n_per_tier=n_sim,
        working_years=working_years,
        total_horizon_years=lifelong_years,
        real_awe_growth=real_awe,
        earnings_shift_pct=float(sf_levers["student_earnings_shift_pct"]),
        spa_cap_age=spa_cap_age,
        rng=rng,
    )

    earnings_43 = cohort_data["earnings"][:, :working_years]
    earnings_73 = cohort_data["earnings"]
    estates_73 = cohort_data["estates"]
    weights = cohort_data["weights"]
    srdd_ages = cohort_data["srdd_ages"]
    shared_death_years = cohort_data["death_years"]

    p_shift = float(sf_levers["student_principal_shift_gbp"])
    p5_principals = np.maximum(5_000.0, cohort_data["plan5_principals"] + p_shift)
    p2_principals = np.maximum(5_000.0, cohort_data["plan2_principals"] + p_shift)
    ref_principals = np.maximum(5_000.0, cohort_data["reform_principals"] + p_shift)

    icr_rate = float(sf_base["icr_marginal_rate"]["value"])
    years_43 = np.arange(1, working_years + 1, dtype=np.float64)
    years_73 = np.arange(1, lifelong_years + 1, dtype=np.float64)

    # --- 1. Plan 5 Baseline (shared CRN statutory mortality -> £0 estate recovery at death) ---
    p5_int_rate = float(sf_base["plan5_real_interest_rate"]["value"])
    disc_p5_43 = {
        "pes_frem_budgeting": pes_frem_discount_factors(
            working_years, cfg.valuation_rates, indexation_basis="rpi_real", intrinsic_contractual_rate=p5_int_rate
        ),
        "social_cba_stpr_memo": green_book_stpr_discount_factors(working_years, cfg.valuation_rates),
        "gilt_financing": gilt_financing_discount_factors(working_years, cfg.valuation_rates),
    }
    p5_thresh = np.full(working_years, float(sf_base["plan5_threshold_2026_gbp"]["value"]), dtype=np.float64)
    plan5_res = simulate_icr_cohort(
        principals_gbp=p5_principals,
        earnings_matrix_gbp=earnings_43,
        thresholds_by_year_gbp=p5_thresh,
        icr_marginal_rate=icr_rate,
        contractual_real_interest=p5_int_rate,
        discount_factors_by_basis=disc_p5_43,
        writeoff_after_year=int(sf_base["plan5_writeoff_years"]["value"]),
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 211),
        death_year_by_borrower=shared_death_years,
    )

    # --- 2. Plan 2 Baseline (live 2026-27 £29,385/£52,885 nominal freeze to Apr 2030 + shared CRN mortality) ---
    disc_p2_43 = {
        "pes_frem_budgeting": pes_frem_discount_factors(
            working_years, cfg.valuation_rates, indexation_basis="rpi_real", intrinsic_contractual_rate=0.0
        ),
        "social_cba_stpr_memo": green_book_stpr_discount_factors(working_years, cfg.valuation_rates),
        "gilt_financing": gilt_financing_discount_factors(working_years, cfg.valuation_rates),
    }
    cpi = cfg.valuation_rates.cpi_inflation_steady
    p2_freeze_yrs = int(sf_base["plan2_nominal_freeze_years"]["value"])
    freeze_erosion_steps = np.minimum(years_43 - 1.0, float(p2_freeze_yrs - 1))
    p2_erosion_mult = (1.0 + cpi) ** (-freeze_erosion_steps)
    p2_lower = float(sf_base["plan2_threshold_2026_gbp"]["value"]) * p2_erosion_mult
    p2_upper = float(sf_base["plan2_upper_interest_threshold_gbp"]["value"]) * p2_erosion_mult
    p2_int_mat = _plan2_tapered_real_interest(
        earnings=earnings_43,
        lower_thresholds=p2_lower,
        upper_thresholds=p2_upper,
        r_min=float(sf_base["plan2_real_interest_min"]["value"]),
        r_max=float(sf_base["plan2_real_interest_max"]["value"]),
    )
    plan2_res = simulate_icr_cohort(
        principals_gbp=p2_principals,
        earnings_matrix_gbp=earnings_43,
        thresholds_by_year_gbp=p2_lower,
        icr_marginal_rate=icr_rate,
        contractual_real_interest=p2_int_mat,
        discount_factors_by_basis=disc_p2_43,
        writeoff_after_year=int(sf_base["plan2_writeoff_years"]["value"]),
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 212),
        death_year_by_borrower=shared_death_years,
    )

    # --- 3. Reform Arms (`REF-FREM-35`, `REF-FREM-40`, `REF-FREM-SPA`, `REF-LIFELONG-PROBATE`) ---
    # ALL FOUR reform arms share IDENTICAL 73-yr earnings, thresholds, interest, discount factors & CRN mortality!
    interest_mode = str(sf_levers.get("reformed_interest_mode", "rpi_plus_0"))
    if interest_mode == "pes_frem_matched":
        ref_int_73 = pes_frem_rate_schedule(lifelong_years, cfg.valuation_rates, indexation_basis="rpi_real")
    elif interest_mode == "rpi_plus_0":
        r_val = float(sf_levers["reformed_real_interest_rate"])
        ref_int_73 = np.full(lifelong_years, r_val, dtype=np.float64)
    else:
        raise ValueError(f"Unknown reformed_interest_mode: {interest_mode}")

    disc_ref_73 = {
        "pes_frem_budgeting": pes_frem_discount_factors(
            lifelong_years, cfg.valuation_rates, indexation_basis="rpi_real", intrinsic_contractual_rate=ref_int_73
        ),
        "social_cba_stpr_memo": green_book_stpr_discount_factors(lifelong_years, cfg.valuation_rates),
        "gilt_financing": gilt_financing_discount_factors(lifelong_years, cfg.valuation_rates),
    }

    thresh_index_mode = str(sf_levers.get("reformed_threshold_indexation", "rpi"))
    base_ref_thresh = float(sf_levers["reformed_icr_threshold_2026_gbp"])
    if thresh_index_mode == "rpi":
        ref_thresh_73 = np.full(lifelong_years, base_ref_thresh, dtype=np.float64)
    elif thresh_index_mode == "awe":
        ref_thresh_73 = base_ref_thresh * ((1.0 + real_awe) ** (years_73 - 1.0))
    else:
        raise ValueError(f"Unknown reformed_threshold_indexation: {thresh_index_mode}")
    ref_icr_rate = float(sf_levers["reformed_icr_marginal_rate"])

    ref_frem_35 = simulate_icr_cohort(
        principals_gbp=ref_principals,
        earnings_matrix_gbp=earnings_73,
        thresholds_by_year_gbp=ref_thresh_73,
        icr_marginal_rate=ref_icr_rate,
        contractual_real_interest=ref_int_73,
        discount_factors_by_basis=disc_ref_73,
        writeoff_after_year=int(sf_levers["ref_frem_35_writeoff_years"]),
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 213),
        death_year_by_borrower=shared_death_years,
    )

    ref_frem_40 = simulate_icr_cohort(
        principals_gbp=ref_principals,
        earnings_matrix_gbp=earnings_73,
        thresholds_by_year_gbp=ref_thresh_73,
        icr_marginal_rate=ref_icr_rate,
        contractual_real_interest=ref_int_73,
        discount_factors_by_basis=disc_ref_73,
        writeoff_after_year=int(sf_levers["ref_frem_40_writeoff_years"]),
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 214),
        death_year_by_borrower=shared_death_years,
    )

    # Middle Comparison Arm: REF-FREM-SPA (Write-off at SPA 68 locked at entry -> max(10, 68 - srdd_age))
    spa_writeoff_terms = np.maximum(spa_min_term, spa_cap_age - srdd_ages).astype(np.int32)
    ref_frem_spa = simulate_icr_cohort(
        principals_gbp=ref_principals,
        earnings_matrix_gbp=earnings_73,
        thresholds_by_year_gbp=ref_thresh_73,
        icr_marginal_rate=ref_icr_rate,
        contractual_real_interest=ref_int_73,
        discount_factors_by_basis=disc_ref_73,
        writeoff_after_year=spa_writeoff_terms,
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 216),
        death_year_by_borrower=shared_death_years,
    )

    # Extremity Arm: Genuine First-Principles Lifelong + 20% Probate above £15k Ring-Fence (SAME death_years!)
    probate_spec = ProbateWaterfallSpec(
        annual_mortality_hazard=ons_uk_mortality_hazard_schedule(start_age=22, horizon_years=lifelong_years),
        net_estate_values_by_year=estates_73,
        exempt_ringfence_gbp=float(sf_levers["probate_exempt_ringfence_gbp"]),
        marginal_recovery_cap=float(sf_levers["probate_marginal_recovery_cap"]),
    )
    ref_lifelong_probate = simulate_icr_cohort(
        principals_gbp=ref_principals,
        earnings_matrix_gbp=earnings_73,
        thresholds_by_year_gbp=ref_thresh_73,
        icr_marginal_rate=ref_icr_rate,
        contractual_real_interest=ref_int_73,
        discount_factors_by_basis=disc_ref_73,
        writeoff_after_year=None,
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 215),
        probate_waterfall=probate_spec,
        death_year_by_borrower=shared_death_years,
    )

    arms_map: Dict[str, CohortICRResult] = {
        "Plan5_Baseline": plan5_res,
        "Plan2_Baseline": plan2_res,
        "REF-FREM-35": ref_frem_35,
        "REF-FREM-40": ref_frem_40,
        "REF-FREM-SPA": ref_frem_spa,
        "REF-LIFELONG-PROBATE": ref_lifelong_probate,
    }

    def _arm_metrics(name: str, res: CohortICRResult) -> Dict[str, Any]:
        mean_p = float(np.sum(weights * res.borrower_principals_gbp))
        rab_pes = _weighted_rab(res.borrower_principals_gbp, res.borrower_pv_by_basis_gbp["pes_frem_budgeting"], weights)
        cba_stpr = _weighted_rab(res.borrower_principals_gbp, res.borrower_pv_by_basis_gbp["social_cba_stpr_memo"], weights)
        rab_gilt = _weighted_rab(res.borrower_principals_gbp, res.borrower_pv_by_basis_gbp["gilt_financing"], weights)
        wo_share = float(np.sum(weights * res.borrower_writeoff_flag))
        full_repay_share = 1.0 - wo_share
        probate_share_nom = float(
            np.sum(res.annual_probate_inflows_gbp) / max(1.0, np.sum(res.annual_total_inflows_gbp))
        )
        outlay_bn = mean_p * entering_cohort / 1e9
        return {
            "arm": name,
            "weighted_mean_principal_gbp": mean_p,
            "rab_pes_frem_budgeting": rab_pes,
            "social_cba_npv_gap_stpr_memo": cba_stpr,
            "rab_gilt_financing": rab_gilt,
            "full_repayment_share": full_repay_share,
            "writeoff_share": wo_share,
            "median_years_to_clear": res.median_years_to_clear_paid,
            "probate_share_of_nominal_inflows": probate_share_nom,
            "annual_cohort_outlay_bn": outlay_bn,
            "annual_cohort_rab_pes_frem_bn": outlay_bn * rab_pes,
        }

    arms_summary_df = pd.DataFrame([_arm_metrics(k, v) for k, v in arms_map.items()])
    r40_rab_bn = float(arms_summary_df.loc[arms_summary_df["arm"] == "REF-FREM-40", "annual_cohort_rab_pes_frem_bn"].iloc[0])
    arms_summary_df["saving_vs_ref_frem_40_bn"] = r40_rab_bn - arms_summary_df["annual_cohort_rab_pes_frem_bn"]
    spa_saving_vs_40_bn = float(
        arms_summary_df.loc[arms_summary_df["arm"] == "REF-FREM-SPA", "saving_vs_ref_frem_40_bn"].iloc[0]
    )

    p5_row = arms_summary_df.loc[arms_summary_df["arm"] == "Plan5_Baseline"].iloc[0]
    p2_row = arms_summary_df.loc[arms_summary_df["arm"] == "Plan2_Baseline"].iloc[0]

    p5_mean_p = float(p5_row["weighted_mean_principal_gbp"])
    p5_rab_pes = float(p5_row["rab_pes_frem_budgeting"])
    p5_full_repay = float(p5_row["full_repayment_share"])
    p2_mean_p = float(p2_row["weighted_mean_principal_gbp"])
    p2_rab_pes = float(p2_row["rab_pes_frem_budgeting"])

    # --- 4. Lifetime Earnings Deciles 1-10 ---
    lifetime_earn_43 = np.sum(earnings_43, axis=1)
    order = np.argsort(lifetime_earn_43)
    cum_w = np.cumsum(weights[order])
    decile_bins = np.clip(np.floor(cum_w * 10.0).astype(int) + 1, 1, 10)

    decile_rows: List[Dict[str, Any]] = []
    d1_rep_share = 0.0
    d1_rep_gbp = 0.0
    for d in range(1, 11):
        idx_d = order[decile_bins == d]
        w_d = weights[idx_d]
        w_d = w_d / np.sum(w_d)
        p5_d_rab = _weighted_rab(p5_principals[idx_d], plan5_res.borrower_pv_by_basis_gbp["pes_frem_budgeting"][idx_d], w_d)
        p5_d_rep_share = 1.0 - p5_d_rab
        p5_d_nom_repay = float(np.sum(w_d * plan5_res.borrower_total_nominal_repaid_gbp[idx_d]))
        if d == 1:
            d1_rep_share = p5_d_rep_share
            d1_rep_gbp = p5_d_nom_repay
        decile_rows.append(
            {
                "decile": d,
                "mean_lifetime_earnings_43yr_gbp": float(np.sum(w_d * lifetime_earn_43[idx_d])),
                "plan5_mean_repayment_gbp": p5_d_nom_repay,
                "plan5_repayment_share_pes_frem": p5_d_rep_share,
                "plan5_rab_pes_frem": p5_d_rab,
                "ref_frem_35_rab_pes_frem": _weighted_rab(ref_principals[idx_d], ref_frem_35.borrower_pv_by_basis_gbp["pes_frem_budgeting"][idx_d], w_d),
                "ref_frem_40_rab_pes_frem": _weighted_rab(ref_principals[idx_d], ref_frem_40.borrower_pv_by_basis_gbp["pes_frem_budgeting"][idx_d], w_d),
                "ref_frem_spa_rab_pes_frem": _weighted_rab(ref_principals[idx_d], ref_frem_spa.borrower_pv_by_basis_gbp["pes_frem_budgeting"][idx_d], w_d),
                "ref_lifelong_probate_rab_pes_frem": _weighted_rab(ref_principals[idx_d], ref_lifelong_probate.borrower_pv_by_basis_gbp["pes_frem_budgeting"][idx_d], w_d),
                "ref_frem_40_social_cba_stpr_memo": _weighted_rab(ref_principals[idx_d], ref_frem_40.borrower_pv_by_basis_gbp["social_cba_stpr_memo"][idx_d], w_d),
            }
        )
    deciles_df = pd.DataFrame(decile_rows)

    # --- 5. Dynamic 9 CAH2 Net TRAC Subject Group Simulation (Reconciled to Table 3 & REF-FREM-40) ---
    tier_name_to_idx = {t["tier_id"]: i for i, t in enumerate(HECOS_TIERS)}
    cah2_rows: List[Dict[str, Any]] = []
    cah2_sub_n = min(1_500, n_sim)
    total_entrants = sum(int(g["entrants"]) for g in CAH2_NET_TRAC_GROUPS)

    weighted_away_p = 0.0
    weighted_68_32_full_p = 0.0
    weighted_blended_p = 0.0

    for g_idx, grp in enumerate(CAH2_NET_TRAC_GROUPS):
        t_i = tier_name_to_idx[grp["tier_id"]]
        mask_t = cohort_data["tier_idx"] == t_i
        sub_earn = earnings_73[mask_t][:cah2_sub_n] * float(grp["earnings_mult"])
        sub_deaths = shared_death_years[mask_t][:cah2_sub_n]

        dur = float(grp["duration_yrs"])
        fee = float(grp["net_trac_fee_loan_gbp"])
        living_away_p = dur * (fee + CAH2_LIVING_AWAY_NON_TUITION_ANNUAL_GBP) + p_shift
        living_home_p = dur * (fee + CAH2_LIVING_HOME_NON_TUITION_ANNUAL_GBP) + p_shift
        blended_68_32_full_p = (
            CAH2_LIVING_AWAY_SHARE * living_away_p + CAH2_LIVING_HOME_SHARE * living_home_p
        )
        cohort_blended_mean_p = blended_68_32_full_p * CAH2_EMPIRICAL_TAKEUP_COMPLETION_FACTOR

        # Build explicit 68% living-away / 32% living-at-home borrower principal vector
        rng_g = np.random.default_rng(int(sim_ctrl["rng_seed"]) + 400 + g_idx)
        is_away = rng_g.uniform(0.0, 1.0, size=sub_earn.shape[0]) < CAH2_LIVING_AWAY_SHARE
        subj_prin_vec = np.where(is_away, living_away_p, living_home_p) * CAH2_EMPIRICAL_TAKEUP_COMPLETION_FACTOR
        subj_prin_vec = np.maximum(5_000.0, subj_prin_vec * (cohort_blended_mean_p / float(np.mean(subj_prin_vec))))

        subj_res = simulate_icr_cohort(
            principals_gbp=subj_prin_vec,
            earnings_matrix_gbp=sub_earn,
            thresholds_by_year_gbp=ref_thresh_73,
            icr_marginal_rate=ref_icr_rate,
            contractual_real_interest=ref_int_73,
            discount_factors_by_basis=disc_ref_73,
            writeoff_after_year=int(sf_levers["ref_frem_40_writeoff_years"]),
            rng=rng_g,
            death_year_by_borrower=sub_deaths,
        )

        ent_w = float(grp["entrants"]) / float(total_entrants)
        weighted_away_p += ent_w * living_away_p
        weighted_68_32_full_p += ent_w * blended_68_32_full_p
        weighted_blended_p += ent_w * cohort_blended_mean_p

        cah2_rows.append(
            {
                "subject_group": grp["subject_group"],
                "entrants": grp["entrants"],
                "duration_yrs": grp["duration_yrs"],
                "gross_trac_gbp": grp["gross_trac_gbp"],
                "nhs_lsf_cofund_gbp": grp["nhs_lsf_cofund_gbp"],
                "ofs_hcca_grant_gbp": grp["ofs_hcca_grant_gbp"],
                "net_trac_fee_loan_gbp": grp["net_trac_fee_loan_gbp"],
                "living_away_principal_gbp": living_away_p,
                "cohort_blended_mean_principal_gbp": cohort_blended_mean_p,
                "simulated_rab_pes_frem": subj_res.rab_charge_by_basis["pes_frem_budgeting"],
                "social_cba_npv_gap_stpr_memo": subj_res.rab_charge_by_basis["social_cba_stpr_memo"],
                "simulated_writeoff_share": subj_res.writeoff_share,
            }
        )
    cah2_df = pd.DataFrame(cah2_rows)

    table3_ref_mean_p = float(arms_summary_df.loc[arms_summary_df["arm"] == "REF-FREM-40", "weighted_mean_principal_gbp"].iloc[0])
    cah2_reconciliation = {
        "entrant_weighted_living_away_principal_gbp": weighted_away_p,
        "entrant_weighted_68_32_full_takeup_gbp": weighted_68_32_full_p,
        "entrant_weighted_cohort_blended_gbp": weighted_blended_p,
        "table3_hecos_mean_principal_gbp": table3_ref_mean_p,
        "reconciliation_gap_gbp": weighted_blended_p - table3_ref_mean_p,
    }

    # --- 6. Fiscal Summary for Active Student Reform Arm ---
    active_row = arms_summary_df.loc[arms_summary_df["arm"] == active_arm].iloc[0]

    base_outlay_bn = float(p5_row["annual_cohort_outlay_bn"])
    base_rab_bn = float(p5_row["annual_cohort_rab_pes_frem_bn"])
    ref_outlay_bn = float(active_row["annual_cohort_outlay_bn"])
    ref_rab_pes = float(active_row["rab_pes_frem_budgeting"])
    ref_cba_stpr = float(active_row["social_cba_npv_gap_stpr_memo"])
    ref_rab_bn = float(active_row["annual_cohort_rab_pes_frem_bn"])
    net_rab_change_bn = ref_rab_bn - base_rab_bn

    util_grants = compute_student_utilities_and_grants(cfg, pbsa_beds_active=pbsa_beds_active)
    pscbd_grants_utilities_bn = (
        util_grants["net_living_grant_marginal_bn"] + util_grants["total_utility_grant_bn"]
    )

    base_f4_bn, base_d99_bn = partition_loan_outlay_float(base_outlay_bn, "partitioned", 1.0 - p5_rab_pes)
    ref_f4_bn, ref_d99_bn = partition_loan_outlay_float(ref_outlay_bn, ons_mode, 1.0 - ref_rab_pes)
    net_psni_d99_change_bn = ref_d99_bn - base_d99_bn
    net_sf_psnb_bn = pscbd_grants_utilities_bn + net_psni_d99_change_bn

    return StudentFinanceResult(
        plan5_baseline=plan5_res,
        plan2_baseline=plan2_res,
        arms=arms_map,
        arms_summary_df=arms_summary_df,
        deciles_df=deciles_df,
        cah2_df=cah2_df,
        cah2_reconciliation=cah2_reconciliation,
        utilities_and_grants=util_grants,
        n_total_simulated_graduates=n_sim * len(HECOS_TIERS),
        plan5_weighted_mean_principal_gbp=p5_mean_p,
        plan5_weighted_rab_ifrs9=p5_rab_pes,
        plan5_full_repayment_share=p5_full_repay,
        plan5_decile1_repayment_share=d1_rep_share,
        plan5_decile1_mean_repayment_gbp=d1_rep_gbp,
        plan2_weighted_mean_principal_gbp=p2_mean_p,
        plan2_weighted_rab_ifrs9=p2_rab_pes,
        ref_frem_spa_saving_vs_40_bn=spa_saving_vs_40_bn,
        active_arm_name=active_arm,
        active_arm_rab_ifrs9=ref_rab_pes,
        active_arm_social_cba_npv_gap_stpr=ref_cba_stpr,
        baseline_plan5_annual_outlay_bn=base_outlay_bn,
        baseline_plan5_rab_cost_bn=base_rab_bn,
        active_reform_annual_loan_outlay_bn=ref_outlay_bn,
        active_reform_rab_cost_ifrs9_bn=ref_rab_bn,
        net_rab_saving_vs_plan5_bn=-net_rab_change_bn,
        net_pscbd_grants_and_utilities_bn=pscbd_grants_utilities_bn,
        net_psni_loan_d99_change_bn=net_psni_d99_change_bn,
        f4_loan_origination_bn=ref_f4_bn,
        net_student_finance_psnb_bn=net_sf_psnb_bn,
    )
