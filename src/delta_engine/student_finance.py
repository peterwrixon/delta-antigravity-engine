"""RP-2: Unified 14-Subject Bottom-Up LEO 2023-24 Student Finance Engine (v0.3.2).

Architectural Upgrade (v0.3.2):
  - Replaces the split 3-tier / 9-CAH2 structure with ONE unified bottom-up
    75,000-borrower cohort (Common Random Numbers + one shared pre-drawn ONS
    Gompertz-Makeham mortality vector with statutory £0 estate recovery at death).
  - Stratified proportionally across 14 verified subject buckets summing identically
    to 450,000 English FT UG entrants (splitting Engineering into 2A 3-yr BEng / 2B
    4-yr MEng and Sciences into 4A 3-yr BSc / 4B 4-yr Integrated Master's via
    mean-preserving LEO decompositions [Badge C/D]).
  - Choice B (Lead): Priority/Clinical/STEM Direct University Teaching Grants
    (£2.77bn/cohort) + 100% Full-TRAC Fees on Non-Priority Subjects -> £0.00
    domestic teaching deficit across all 14 subjects (Fee + Uni Grant == TRAC).
  - Permanently excludes Lifelong Probate (`REF-LIFELONG-PROBATE` removed).
  - Evaluates the exact same 75,000 borrowers across:
      * Table 3: 4-Step Cumulative Recommended Policy Ladder (Layers 0-3 + Plan 2 Memo)
        with Total Core HE Public Subsidy (RAB + Uni Grants) & GraT / Non-GraT Incidence.
      * Table 3A: Lifetime Earnings Deciles 1-10 (`Plan5_Baseline`, `REF-FREM-35`,
        `REF-FREM-40` Lead, `REF-FREM-SPA` Upper Bound).
      * Table 3B: Unified 14-Subject LEO & Net TRAC Matrix sliced directly from Layer 3
        (`REF-FREM-40`) borrowers -> exact 0.00pp reconciliation to Table 3 Layer 3.
      * Table 3C: Explored Alternatives & Sensitivities (`REF-FREM-SPA` Upper Bound +
        ages 60+ preventative NHS/occupational health co-investment memo, `REF-FREM-35`,
        `AWE` indexation, Choice A £4.06bn vs Choice C £2.77bn w/o non-priority grants,
        and GraT/Non-GraT tax-mix sensitivity 42.9% / 46.5% / 51.2%).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from delta_engine.accounting import (
    gilt_financing_discount_factors,
    green_book_stpr_discount_factors,
    partition_loan_outlay_float,
    pes_frem_discount_factors,
    pes_frem_rate_schedule,
)
from delta_engine.icr_core import CohortICRResult, simulate_icr_cohort
from delta_engine.pbsa_capital import UNPLACED_Y1_Y9_K
from delta_engine.schemas import DeltaConfigBundle, StudentReformArm


# ==============================================================================
# UNIFIED 14-SUBJECT BOTTOM-UP PARAMETER MATRIX (450,000 ENGLISH FT UG ENTRANTS)
# ==============================================================================
# Verified December 2026 empirical parameters (DfE LEO 2023-24, KPMG RR1641 +6.5%
# to 2026-27, OfS 2026.40/2026.36, HESA SB273).
# Exact identity across ALL 14 rows: choice_b_fee + choice_b_uni_grant == trac_cost_2026_27
# and choice_a_fee + choice_a_uni_grant == trac_cost_2026_27.

UNIFIED_14_SUBJECTS: Tuple[Dict[str, Any], ...] = (
    {
        "code": "1",
        "subject_group": "1. Medicine & Dentistry",
        "funding_tier": "Priority Grant",
        "share": 0.02600,
        "entrants": 11_700,
        "study_yrs": 5.0,
        "trac_cost_gbp": 21_285.0,
        "choice_b_fee_gbp": 13_750.0,
        "choice_b_uni_grant_gbp": 7_535.0,
        "choice_a_fee_gbp": 13_750.0,
        "choice_a_uni_grant_gbp": 7_535.0,
        "leo_yr1_gbp": 43_600.0,
        "leo_yr5_gbp": 56_400.0,
        "leo_yr10_gbp": 66_200.0,
        "leo_yr5_iqr_gbp": 20_000.0,
        "emp_rate": 0.924,
        "late_sigma_boost": 0.00,
    },
    {
        "code": "2A",
        "subject_group": "2A. Engineering & Tech — 3-Yr BEng/BSc",
        "funding_tier": "Priority Grant",
        "share": 0.04225,
        "entrants": 19_012,
        "study_yrs": 3.0,
        "trac_cost_gbp": 15_440.0,
        "choice_b_fee_gbp": 12_000.0,
        "choice_b_uni_grant_gbp": 3_440.0,
        "choice_a_fee_gbp": 12_000.0,
        "choice_a_uni_grant_gbp": 3_440.0,
        "leo_yr1_gbp": 31_100.0,
        "leo_yr5_gbp": 42_300.0,
        "leo_yr10_gbp": 50_300.0,
        "leo_yr5_iqr_gbp": 19_500.0,
        "emp_rate": 0.880,
        "late_sigma_boost": 0.00,
    },
    {
        "code": "2B",
        "subject_group": "2B. Engineering & Tech — 4-Yr MEng",
        "funding_tier": "Priority Grant",
        "share": 0.02275,
        "entrants": 10_238,
        "study_yrs": 4.0,
        "trac_cost_gbp": 15_440.0,
        "choice_b_fee_gbp": 12_000.0,
        "choice_b_uni_grant_gbp": 3_440.0,
        "choice_a_fee_gbp": 12_000.0,
        "choice_a_uni_grant_gbp": 3_440.0,
        "leo_yr1_gbp": 34_200.0,
        "leo_yr5_gbp": 48_000.0,
        "leo_yr10_gbp": 58_300.0,
        "leo_yr5_iqr_gbp": 22_000.0,
        "emp_rate": 0.920,
        "late_sigma_boost": 0.02,
    },
    {
        "code": "3",
        "subject_group": "3. Computing",
        "funding_tier": "Priority Grant",
        "share": 0.06200,
        "entrants": 27_900,
        "study_yrs": 3.1,
        "trac_cost_gbp": 11_980.0,
        "choice_b_fee_gbp": 11_200.0,
        "choice_b_uni_grant_gbp": 780.0,
        "choice_a_fee_gbp": 11_200.0,
        "choice_a_uni_grant_gbp": 780.0,
        "leo_yr1_gbp": 29_300.0,
        "leo_yr5_gbp": 39_900.0,
        "leo_yr10_gbp": 46_800.0,
        "leo_yr5_iqr_gbp": 27_100.0,
        "emp_rate": 0.858,
        "late_sigma_boost": 0.02,
    },
    {
        "code": "4A",
        "subject_group": "4A. Sciences & Biosciences — 3-Yr BSc",
        "funding_tier": "Priority Grant",
        "share": 0.10000,
        "entrants": 45_000,
        "study_yrs": 3.0,
        "trac_cost_gbp": 14_750.0,
        "choice_b_fee_gbp": 11_800.0,
        "choice_b_uni_grant_gbp": 2_950.0,
        "choice_a_fee_gbp": 11_800.0,
        "choice_a_uni_grant_gbp": 2_950.0,
        "leo_yr1_gbp": 25_300.0,
        "leo_yr5_gbp": 35_000.0,
        "leo_yr10_gbp": 42_500.0,
        "leo_yr5_iqr_gbp": 18_000.0,
        "emp_rate": 0.894,
        "late_sigma_boost": 0.00,
    },
    {
        "code": "4B",
        "subject_group": "4B. Phys., Math & Nat. Sci. — 4-Yr Int. Master's",
        "funding_tier": "Priority Grant",
        "share": 0.02500,
        "entrants": 11_250,
        "study_yrs": 4.0,
        "trac_cost_gbp": 14_750.0,
        "choice_b_fee_gbp": 11_800.0,
        "choice_b_uni_grant_gbp": 2_950.0,
        "choice_a_fee_gbp": 11_800.0,
        "choice_a_uni_grant_gbp": 2_950.0,
        "leo_yr1_gbp": 31_300.0,
        "leo_yr5_gbp": 46_000.0,
        "leo_yr10_gbp": 57_500.0,
        "leo_yr5_iqr_gbp": 26_000.0,
        "emp_rate": 0.919,
        "late_sigma_boost": 0.03,
    },
    {
        "code": "5",
        "subject_group": "5. Economics (Standalone)",
        "funding_tier": "Full TRAC Fee",
        "share": 0.02600,
        "entrants": 11_700,
        "study_yrs": 3.0,
        "trac_cost_gbp": 11_555.0,
        "choice_b_fee_gbp": 11_555.0,
        "choice_b_uni_grant_gbp": 0.0,
        "choice_a_fee_gbp": 10_800.0,
        "choice_a_uni_grant_gbp": 755.0,
        "leo_yr1_gbp": 30_700.0,
        "leo_yr5_gbp": 51_200.0,
        "leo_yr10_gbp": 71_400.0,
        "leo_yr5_iqr_gbp": 32_900.0,
        "emp_rate": 0.879,
        "late_sigma_boost": 0.04,
    },
    {
        "code": "6",
        "subject_group": "6. Business & Management",
        "funding_tier": "Full TRAC Fee",
        "share": 0.15500,
        "entrants": 69_750,
        "study_yrs": 3.0,
        "trac_cost_gbp": 11_770.0,
        "choice_b_fee_gbp": 11_770.0,
        "choice_b_uni_grant_gbp": 0.0,
        "choice_a_fee_gbp": 10_800.0,
        "choice_a_uni_grant_gbp": 970.0,
        "leo_yr1_gbp": 26_000.0,
        "leo_yr5_gbp": 35_100.0,
        "leo_yr10_gbp": 42_100.0,
        "leo_yr5_iqr_gbp": 21_900.0,
        "emp_rate": 0.854,
        "late_sigma_boost": 0.00,
    },
    {
        "code": "7",
        "subject_group": "7. Law",
        "funding_tier": "Full TRAC Fee",
        "share": 0.05600,
        "entrants": 25_200,
        "study_yrs": 3.0,
        "trac_cost_gbp": 10_090.0,
        "choice_b_fee_gbp": 10_090.0,
        "choice_b_uni_grant_gbp": 0.0,
        "choice_a_fee_gbp": 10_090.0,
        "choice_a_uni_grant_gbp": 0.0,
        "leo_yr1_gbp": 23_800.0,
        "leo_yr5_gbp": 33_300.0,
        "leo_yr10_gbp": 43_900.0,
        "leo_yr5_iqr_gbp": 20_100.0,
        "emp_rate": 0.875,
        "late_sigma_boost": 0.10,  # Captures Law's sharp Yr5->Yr10 widening (P75 £66.6k vs P25 £29.6k)
    },
    {
        "code": "8",
        "subject_group": "8. Social Sciences & Psychology",
        "funding_tier": "Full TRAC Fee",
        "share": 0.13500,
        "entrants": 60_750,
        "study_yrs": 3.0,
        "trac_cost_gbp": 11_660.0,
        "choice_b_fee_gbp": 11_660.0,
        "choice_b_uni_grant_gbp": 0.0,
        "choice_a_fee_gbp": 10_500.0,
        "choice_a_uni_grant_gbp": 1_160.0,
        "leo_yr1_gbp": 23_600.0,
        "leo_yr5_gbp": 31_100.0,
        "leo_yr10_gbp": 35_000.0,
        "leo_yr5_iqr_gbp": 13_700.0,
        "emp_rate": 0.884,
        "late_sigma_boost": 0.00,
    },
    {
        "code": "9",
        "subject_group": "9. Humanities, History & Languages",
        "funding_tier": "Full TRAC Fee",
        "share": 0.11500,
        "entrants": 51_750,
        "study_yrs": 3.1,
        "trac_cost_gbp": 12_250.0,
        "choice_b_fee_gbp": 12_250.0,
        "choice_b_uni_grant_gbp": 0.0,
        "choice_a_fee_gbp": 10_500.0,
        "choice_a_uni_grant_gbp": 1_750.0,
        "leo_yr1_gbp": 23_000.0,
        "leo_yr5_gbp": 32_400.0,
        "leo_yr10_gbp": 38_500.0,
        "leo_yr5_iqr_gbp": 15_900.0,
        "emp_rate": 0.872,
        "late_sigma_boost": 0.00,
    },
    {
        "code": "10",
        "subject_group": "10. Creative Arts, Design & Perf. Arts",
        "funding_tier": "Full TRAC Fee",
        "share": 0.11500,
        "entrants": 51_750,
        "study_yrs": 3.0,
        "trac_cost_gbp": 14_485.0,
        "choice_b_fee_gbp": 14_485.0,
        "choice_b_uni_grant_gbp": 0.0,
        "choice_a_fee_gbp": 10_800.0,
        "choice_a_uni_grant_gbp": 3_685.0,
        "leo_yr1_gbp": 20_500.0,
        "leo_yr5_gbp": 26_600.0,
        "leo_yr10_gbp": 30_000.0,
        "leo_yr5_iqr_gbp": 13_300.0,
        "emp_rate": 0.858,
        "late_sigma_boost": 0.00,
    },
    {
        "code": "11",
        "subject_group": "11. Nursing & Midwifery",
        "funding_tier": "Protected NHS Grant",
        "share": 0.06500,
        "entrants": 29_250,
        "study_yrs": 3.0,
        "trac_cost_gbp": 13_470.0,
        "choice_b_fee_gbp": 4_500.0,
        "choice_b_uni_grant_gbp": 8_970.0,
        "choice_a_fee_gbp": 4_500.0,
        "choice_a_uni_grant_gbp": 8_970.0,
        "leo_yr1_gbp": 34_000.0,
        "leo_yr5_gbp": 37_300.0,
        "leo_yr10_gbp": 38_400.0,
        "leo_yr5_iqr_gbp": 16_200.0,
        "emp_rate": 0.937,
        "late_sigma_boost": -0.02,  # Compressed Agenda for Change career trajectory
    },
    {
        "code": "12",
        "subject_group": "12. Allied Health Professions (ex-Nursing)",
        "funding_tier": "Protected NHS Grant",
        "share": 0.05500,
        "entrants": 24_750,
        "study_yrs": 3.0,
        "trac_cost_gbp": 13_685.0,
        "choice_b_fee_gbp": 5_500.0,
        "choice_b_uni_grant_gbp": 8_185.0,
        "choice_a_fee_gbp": 5_500.0,
        "choice_a_uni_grant_gbp": 8_185.0,
        "leo_yr1_gbp": 27_500.0,
        "leo_yr5_gbp": 37_600.0,
        "leo_yr10_gbp": 40_500.0,
        "leo_yr5_iqr_gbp": 18_600.0,
        "emp_rate": 0.908,
        "late_sigma_boost": 0.00,
    },
)

# Verified accommodation, commuter deduplication (Option A) & take-up parameters
LIVING_AWAY_SHARE: float = 0.68
LIVING_HOME_SHARE: float = 0.32
CLINICAL_52WK_SUBJECT_CODES: Tuple[str, ...] = ("1", "11", "12")  # Medicine & Dentistry, Nursing & Midwifery, Allied Health (52-wk clinical placements)
PBSA_LIVING_AWAY_NON_TUITION_ANNUAL_GBP: float = 5_391.60  # Blended 40-wk SPTSA rent (83.8% £5,100 + 16.2% £6,900; £0 equipment)
LEGACY_COMMUTER_COMBINED_ANNUAL_GBP: float = 1_685.00      # v0.4.0 legacy commuter transport + embedded equipment bundle
COMMUTER_TRANSPORT_ONLY_ANNUAL_GBP: float = 1_080.00       # v0.4.1 Option A pure commuter transport (matches RP-1 Comp 4 urban pass; £605/yr equipment migrated to Rail 2)
PBSA_LIVING_HOME_NON_TUITION_ANNUAL_GBP: float = COMMUTER_TRANSPORT_ONLY_ANNUAL_GBP
EMPIRICAL_TAKEUP_COMPLETION_FACTOR: float = 0.785          # Bridges statutory max to DfE/SFE cohort mean borrowing

# Uniform DfE July 2026 lifecycle calibration anchors (bridges LEO sustained-employment medians
# to DfE's full SLC borrower pool incl. part-year/career-break/overseas borrowers)
LEO_2023_TO_2026_SCALAR: float = 0.860
BASE_LOW_ATTACH_SHARE: float = 0.285
LOW_ATTACH_MEAN_EMP: float = 0.132
DISPERSION_LIFECYCLE_SCALE: float = 1.00


def _allocate_stratified_counts(total_n: int) -> List[int]:
    """Allocate `total_n` borrowers proportionally across the 14 subjects (largest-remainder)."""
    exact = [total_n * float(s["share"]) for s in UNIFIED_14_SUBJECTS]
    floors = [int(math.floor(x)) for x in exact]
    remainder = total_n - sum(floors)
    order = sorted(range(len(exact)), key=lambda i: exact[i] - floors[i], reverse=True)
    for i in range(remainder):
        floors[order[i]] += 1
    return floors


def _sigma_from_leo_iqr(median_yr5: float, iqr_yr5: float) -> float:
    """Exact lognormal standard deviation from empirical LEO Year 5 Median & IQR.

    For Y ~ LogNormal(mu, sigma^2): IQR / Median = 2 * sinh(0.67449 * sigma).
    """
    ratio = max(0.05, iqr_yr5 / (2.0 * max(1.0, median_yr5)))
    return float(math.asinh(ratio) / 0.67449)


def _subject_career_log_profile(
    leo_yr1: float,
    leo_yr5: float,
    leo_yr10: float,
    horizon_years: int,
    real_awe_growth: float,
    macro_scalar: float,
) -> np.ndarray:
    """Build smooth, concave log-earnings career trajectory anchored identically to LEO Yr1, Yr5, Yr10."""
    t_arr = np.arange(1, horizon_years + 1, dtype=np.float64)
    l1 = math.log(leo_yr1 * macro_scalar)
    l5 = math.log(leo_yr5 * macro_scalar)
    l10 = math.log(leo_yr10 * macro_scalar)

    # Annualised cross-sectional progression rates
    g5_10 = max(0.002, (l10 - l5) / 5.0)
    # Decelerating post-Year-10 career progression (capped for flat NHS bands vs steep Econ/Law/Med)
    post10_rate = min(0.028, 0.55 * g5_10)

    prof = np.empty(horizon_years, dtype=np.float64)
    for idx, t in enumerate(t_arr):
        if t <= 5.0:
            # Concave power curve from Yr1 to Yr5 (exact at t=1 and t=5)
            frac = ((t - 1.0) / 4.0) ** 0.80
            base_l = l1 + (l5 - l1) * frac
        elif t <= 10.0:
            frac = ((t - 5.0) / 5.0) ** 0.90
            base_l = l5 + (l10 - l5) * frac
        else:
            # Career experience saturates gradually around 25-30 yrs post-SRDD
            dt = min(t - 10.0, 32.0)
            base_l = l10 + post10_rate * 14.0 * (1.0 - math.exp(-dt / 14.0))
        # Add economy-wide real AWE growth across calendar years
        prof[idx] = base_l + real_awe_growth * (t - 1.0)
    return prof


def ons_uk_mortality_hazard_for_age(ages: np.ndarray) -> np.ndarray:
    """ONS UK National Life Tables Gompertz-Makeham age-specific mortality hazard q_x."""
    q = 0.00035 + 0.000018 * np.exp(0.094 * (ages - 20.0))
    q = np.clip(q, 0.0003, 0.35)
    return np.where(ages >= 95.0, 1.0, q)


def _draw_ucas_2025_srdd_ages(
    n_borrowers: int,
    study_yrs: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """Draw borrower SRDD ages anchored to UCAS 2025 UK-domiciled FT UG acceptances.

    - 57.5%: age 21-22 (18 at entry, + extra study yrs above 3)
    - 21.4%: age 23-24 (19-20 at entry)
    - 21.1%: mature entrants aged 25-52 (21+ at entry, right-skewed)
    """
    extra_yrs = int(round(max(0.0, study_yrs - 3.0)))
    u = rng.uniform(0.0, 1.0, size=n_borrowers)
    ages = np.empty(n_borrowers, dtype=np.int32)

    m_young = u < 0.575
    m_mid = (u >= 0.575) & (u < 0.789)
    m_mature = u >= 0.789

    ages[m_young] = rng.choice(np.array([21, 22], dtype=np.int32), size=int(np.sum(m_young))) + extra_yrs
    ages[m_mid] = rng.choice(np.array([23, 24], dtype=np.int32), size=int(np.sum(m_mid))) + extra_yrs

    n_mat = int(np.sum(m_mature))
    mature_offset = np.floor(rng.exponential(scale=7.5, size=n_mat)).astype(np.int32)
    ages[m_mature] = np.clip(25 + extra_yrs + mature_offset, 25, 54)
    return ages


def _draw_shared_death_years(
    srdd_ages: np.ndarray,
    horizon_years: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Pre-draw ONE shared 1-indexed death year per borrower from ONS Gompertz-Makeham mortality."""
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


def _generate_unified_14_subject_cohort(
    total_n: int,
    horizon_years: int,
    real_awe_growth: float,
    earnings_shift_pct: float,
    spa_cap_age: int,
    plan5_target_mean_principal: float,
    plan2_target_mean_principal: float,
    statutory_2026_fee: float,
    rng: np.random.Generator,
    commuter_transport_only_gbp: float = COMMUTER_TRANSPORT_ONLY_ANNUAL_GBP,
    rail2_annual_cap_gbp: float = 1_000.0,
    rail2_takeup_share: float = 0.60,
    rail2_sensitivity_cap_gbp: float = 750.0,
    rng_rail2: Optional[np.random.Generator] = None,
) -> Dict[str, Any]:
    """Generate ONE unified bottom-up 14-subject cohort with CRN earnings, ages, mortality & principals."""
    counts = _allocate_stratified_counts(total_n)
    t_idx_mat = np.arange(horizon_years, dtype=np.float64).reshape(1, horizon_years)
    mean_non_emp = 1.0 - 0.881  # Cohort mean non-sustained-employment rate (11.9%)
    r2_rng = rng_rail2 if rng_rail2 is not None else np.random.default_rng(202601 + 399)

    earnings_list: List[np.ndarray] = []
    subj_idx_list: List[np.ndarray] = []
    weights_list: List[np.ndarray] = []
    srdd_age_list: List[np.ndarray] = []
    death_year_list: List[np.ndarray] = []
    is_away_list: List[np.ndarray] = []
    is_rail2_optin_list: List[np.ndarray] = []

    p_l0_raw_list: List[np.ndarray] = []
    p_l1_pbsa_list: List[np.ndarray] = []
    p_l2_choice_b_list: List[np.ndarray] = []
    p_l2_choice_b_no_rail2_list: List[np.ndarray] = []
    p_l2_choice_b_rail2_sens_list: List[np.ndarray] = []
    p_rail2_inc_list: List[np.ndarray] = []
    p_choice_a_list: List[np.ndarray] = []

    for s_idx, spec in enumerate(UNIFIED_14_SUBJECTS):
        n_s = counts[s_idx]
        dur = float(spec["study_yrs"])
        srdd_ages = _draw_ucas_2025_srdd_ages(n_s, dur, rng)
        death_years = _draw_shared_death_years(srdd_ages, horizon_years, rng)

        # Subject-specific log-earnings dispersion derived directly from LEO Yr5 IQR
        sigma_leo = _sigma_from_leo_iqr(float(spec["leo_yr5_gbp"]), float(spec["leo_yr5_iqr_gbp"]))
        sigma_total = max(0.24, sigma_leo * DISPERSION_LIFECYCLE_SCALE)
        sigma_u = math.sqrt(0.82) * sigma_total
        sigma_e = math.sqrt(0.18) * sigma_total
        rho = 0.78

        u_i = rng.normal(loc=0.0, scale=sigma_u, size=(n_s, 1))
        e_it = np.zeros((n_s, horizon_years), dtype=np.float64)
        e_it[:, 0] = rng.normal(0.0, sigma_e, size=n_s)
        innov_sd = sigma_e * math.sqrt(max(0.0, 1.0 - rho**2))
        for t in range(1, horizon_years):
            e_it[:, t] = rho * e_it[:, t - 1] + rng.normal(0.0, innov_sd, size=n_s)

        # Career-age dispersion ramp (captures Law's steep Yr5->Yr10 widening vs Nursing AfC compression)
        late_boost = float(spec["late_sigma_boost"])
        if abs(late_boost) > 1e-9:
            ramp = np.clip((t_idx_mat - 4.0) / 8.0, 0.0, 1.0)
            u_scale_t = 1.0 + (late_boost / max(0.15, sigma_u)) * ramp
        else:
            u_scale_t = 1.0

        log_prof = _subject_career_log_profile(
            leo_yr1=float(spec["leo_yr1_gbp"]),
            leo_yr5=float(spec["leo_yr5_gbp"]),
            leo_yr10=float(spec["leo_yr10_gbp"]),
            horizon_years=horizon_years,
            real_awe_growth=real_awe_growth,
            macro_scalar=LEO_2023_TO_2026_SCALAR,
        )
        # Note: exp(log_prof) is the exact median of lognormal when E[u_i + e_it] == 0!
        raw_work_earn = np.exp(log_prof.reshape(1, horizon_years) + u_i * u_scale_t + e_it) * (
            1.0 + earnings_shift_pct
        )

        # Employment attachment anchored to empirical LEO Yr5 sustained emp/study rate
        subj_emp = float(spec["emp_rate"])
        rel_non_emp = (1.0 - subj_emp) / mean_non_emp
        low_att_share = float(np.clip(BASE_LOW_ATTACH_SHARE * (0.70 + 0.30 * rel_non_emp), 0.14, 0.33))
        is_low_att = rng.uniform(0.0, 1.0, size=(n_s, 1)) < low_att_share
        emp_p = np.where(
            is_low_att,
            np.clip(rng.normal(LOW_ATTACH_MEAN_EMP, 0.055, size=(n_s, 1)), 0.02, 0.30),
            np.clip(subj_emp + 0.055 + 0.04 * (u_i / max(0.20, sigma_u)), 0.78, 0.99),
        )
        emp_mask = rng.uniform(0.0, 1.0, size=(n_s, horizon_years)) < emp_p
        work_earn_full = raw_work_earn * emp_mask

        # Retirement transition at State Pension Age (age 68, minimum 10 working years)
        ret_start_yr = np.maximum(10, spa_cap_age - srdd_ages)
        is_retired = (t_idx_mat + 1.0) > ret_start_yr.reshape(-1, 1)
        late_career_avg = np.mean(work_earn_full[:, 25:35], axis=1, keepdims=True)
        pension_annual = np.clip(11_900.0 + 0.35 * late_career_avg, 11_900.0, 95_000.0)
        full_earn = np.where(is_retired, pension_annual, work_earn_full)

        # Shared borrower accommodation draw (68% living away / 32% living at home) & empirical take-up
        is_away = rng.uniform(0.0, 1.0, size=n_s) < LIVING_AWAY_SHARE
        takeup_noise = np.clip(rng.normal(1.0, 0.15, size=n_s), 0.55, 1.35)
        takeup_noise = takeup_noise / float(np.mean(takeup_noise))
        eff_takeup = EMPIRICAL_TAKEUP_COMPLETION_FACTOR * takeup_noise

        # Layer 0 (Current Law Plan 5): £9,790 fee + status-quo private-rent maintenance borrowing
        sq_non_tuition = np.where(is_away, 9_800.0, 6_700.0)
        p_l0_raw = dur * (statutory_2026_fee + sq_non_tuition) * eff_takeup

        # v0.4.1 Option A Deduplication + Rail 2 (Optional Capped Study & Personal Essentials ICR Loan):
        #   - Dedicated independent RNG stream preserves Plan 5 / Plan 2 CRN draws identically.
        #   - Base non-tuition = pure 40-wk SPTSA rent (£5,391.60 away) OR pure commuter transport
        #     (£1,080.00 home, migrating the legacy £605/yr commuter equipment slice into universal Rail 2).
        is_rail2_optin = r2_rng.uniform(0.0, 1.0, size=n_s) < rail2_takeup_share
        base_non_tuition = np.where(
            is_away,
            PBSA_LIVING_AWAY_NON_TUITION_ANNUAL_GBP,
            commuter_transport_only_gbp,
        )
        rail2_annual = np.where(is_rail2_optin, rail2_annual_cap_gbp, 0.0)
        rail2_sens_annual = np.where(is_rail2_optin, rail2_sensitivity_cap_gbp, 0.0)

        pbsa_non_tuition = base_non_tuition + rail2_annual
        pbsa_non_tuition_sens = base_non_tuition + rail2_sens_annual

        # Layer 1 (+ Statutory Public Trust PBSA + Rail 2): £9,790 fee + rent/transport + optional Rail 2
        p_l1_pbsa = dur * (statutory_2026_fee + pbsa_non_tuition) * eff_takeup

        # Layer 2 & Layer 3 (+ Choice B Net TRAC Fees & Priority/Clinical/STEM Grants + Rail 2)
        p_l2_choice_b = dur * (float(spec["choice_b_fee_gbp"]) + pbsa_non_tuition) * eff_takeup
        p_l2_choice_b_no_rail2 = dur * (float(spec["choice_b_fee_gbp"]) + base_non_tuition) * eff_takeup
        p_l2_choice_b_rail2_sens = dur * (float(spec["choice_b_fee_gbp"]) + pbsa_non_tuition_sens) * eff_takeup
        p_rail2_inc = dur * rail2_annual * eff_takeup

        # Sensitivity: Choice A / Choice C capped non-priority fee schedule
        p_choice_a = dur * (float(spec["choice_a_fee_gbp"]) + pbsa_non_tuition) * eff_takeup

        earnings_list.append(full_earn)
        subj_idx_list.append(np.full(n_s, s_idx, dtype=np.int32))
        weights_list.append(np.full(n_s, float(spec["share"]) / float(n_s), dtype=np.float64))
        srdd_age_list.append(srdd_ages)
        death_year_list.append(death_years)
        is_away_list.append(is_away)
        is_rail2_optin_list.append(is_rail2_optin)

        p_l0_raw_list.append(p_l0_raw)
        p_l1_pbsa_list.append(p_l1_pbsa)
        p_l2_choice_b_list.append(p_l2_choice_b)
        p_l2_choice_b_no_rail2_list.append(p_l2_choice_b_no_rail2)
        p_l2_choice_b_rail2_sens_list.append(p_l2_choice_b_rail2_sens)
        p_rail2_inc_list.append(p_rail2_inc)
        p_choice_a_list.append(p_choice_a)

    weights = np.concatenate(weights_list)
    p_l0_raw_all = np.concatenate(p_l0_raw_list)
    # Normalise Layer 0 Plan 5 to exact DfE July 2026 £45,190 weighted mean principal (preserving exact subject/duration ratios)
    l0_scale = plan5_target_mean_principal / float(np.sum(weights * p_l0_raw_all))
    plan5_principals = p_l0_raw_all * l0_scale
    plan2_principals = plan5_principals * (plan2_target_mean_principal / plan5_target_mean_principal)

    return {
        "earnings": np.vstack(earnings_list),
        "subject_idx": np.concatenate(subj_idx_list),
        "weights": weights,
        "srdd_ages": np.concatenate(srdd_age_list),
        "death_years": np.concatenate(death_year_list),
        "is_away": np.concatenate(is_away_list),
        "is_rail2_optin": np.concatenate(is_rail2_optin_list),
        "plan5_principals": plan5_principals,
        "plan2_principals": plan2_principals,
        "layer1_pbsa_principals": np.concatenate(p_l1_pbsa_list),
        "layer2_choice_b_principals": np.concatenate(p_l2_choice_b_list),
        "layer2_choice_b_no_rail2_principals": np.concatenate(p_l2_choice_b_no_rail2_list),
        "layer2_choice_b_rail2_sens_principals": np.concatenate(p_l2_choice_b_rail2_sens_list),
        "rail2_principal_increment": np.concatenate(p_rail2_inc_list),
        "choice_a_principals": np.concatenate(p_choice_a_list),
    }


def _weighted_rab(principals: np.ndarray, pv_repay: np.ndarray, weights: np.ndarray) -> float:
    tot_p = float(np.sum(weights * principals))
    tot_pv = float(np.sum(weights * pv_repay))
    return float(1.0 - (tot_pv / tot_p)) if tot_p > 0 else 0.0


def _plan2_tapered_nominal_interest(
    earnings_nom: np.ndarray,
    lower_thresholds_nom: np.ndarray,
    upper_thresholds_nom: np.ndarray,
    indicative_rpi_nom: np.ndarray,
    spread_min: float = 0.00,
    spread_max: float = 0.03,
    nominal_cap: float = 0.0600,
) -> np.ndarray:
    """Statutory Plan 2 income-contingent nominal interest rate (indicative RPI + 0%..3% taper, capped at 6.00% nominal)."""
    span = np.maximum(1.0, upper_thresholds_nom - lower_thresholds_nom)
    frac = np.clip((earnings_nom - lower_thresholds_nom.reshape(1, -1)) / span.reshape(1, -1), 0.0, 1.0)
    raw_nom = indicative_rpi_nom.reshape(1, -1) + spread_min + (spread_max - spread_min) * frac
    return np.minimum(nominal_cap, raw_nom)


def _indicative_nominal_rpi_schedule(
    horizon_years: int,
    rpi_to_feb_2030: float = 0.0300,
    rpi_from_feb_2030: float = 0.0210,
    switch_after_year: int = 4,
) -> Tuple[np.ndarray, np.ndarray]:
    """Return (annual_rpi_nom, cumulative_price_index) anchored to Year 1 = 1.000 (2026-27 prices)."""
    rpi = np.array(
        [rpi_to_feb_2030 if t <= switch_after_year else rpi_from_feb_2030 for t in range(1, horizon_years + 1)],
        dtype=np.float64,
    )
    price_index = np.ones(horizon_years, dtype=np.float64)
    for t in range(1, horizon_years):
        price_index[t] = price_index[t - 1] * (1.0 + rpi[t - 1])
    return rpi, price_index


def _dfe_frem_rab_from_pes_pv(principals: np.ndarray, pv_pes: np.ndarray, weights: np.ndarray) -> float:
    """FReM 2025-26 Ch. 8 Table 8.2 IFRS 9 Interpretation 4: max(intrinsic_IRR, PES 2.45% nominal) caps FV at par (RAB >= 0%)."""
    tot_p = float(np.sum(weights * principals))
    tot_pv = float(np.sum(weights * pv_pes))
    if tot_p <= 0.0:
        return 0.0
    fv_dfe = min(tot_p, tot_pv)
    return float(1.0 - (fv_dfe / tot_p))


def _surviving_full_repayer_rab(res: CohortICRResult, weights: np.ndarray) -> float:
    """Compute PES FReM RAB strictly over surviving borrowers who clear their balance in full (zero write-off/death)."""
    full_mask = res.borrower_writeoff_flag < 0.5
    if not np.any(full_mask):
        return 0.0
    w_f = weights[full_mask]
    w_f = w_f / np.sum(w_f)
    return _weighted_rab(
        res.borrower_principals_gbp[full_mask],
        res.borrower_pv_by_basis_gbp["pes_frem_budgeting"][full_mask],
        w_f,
    )


# ==============================================================================
# STUDENT 3-WAY TENURE EPC UTILITIES & LIVING GRANTS
# ==============================================================================

def compute_student_utilities_and_grants(
    cfg: DeltaConfigBundle,
    pbsa_beds_active: float = 180_000.0,
) -> Dict[str, float]:
    """Compute student 3-way tenure 19C EPC utilities & direct living grant outlays."""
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

    # Non-CPO Band A/B PBSA thermal spec (47.6 kWh/m2/yr)
    pbsa_kwh_m2 = 47.6
    useful_t3 = 18.67 * pbsa_kwh_m2
    energy_t3 = (useful_t3 / 3.00 + 550.0) * elec_rate + (elec_sc / 6.0)
    t3_net = (energy_t3 + 95.0 + 48.0 + 96.0) * ccs_mult

    parental_beds = LIVING_HOME_SHARE * n_students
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

    # v0.4.1 Rail 1: Entry Starter Pack Voucher (universal one-off RDEL grant per entering English FT UG cohort)
    entering_cohort = int(sf_base["annual_entering_ug_cohort"]["value"])  # 450,000
    r1_voucher_gbp = float(sf_levers.get("rail1_starter_pack_voucher_gbp", 350.0))
    r1_takeup = float(sf_levers.get("rail1_starter_pack_takeup_share", 1.00))
    r1_admin_rate = float(sf_levers.get("rail1_starter_pack_admin_rate", 0.015))
    r1_direct_bn = entering_cohort * r1_voucher_gbp * r1_takeup / 1e9
    r1_admin_bn = r1_direct_bn * r1_admin_rate
    r1_total_rdel_bn = r1_direct_bn + r1_admin_bn

    return {
        "t1_prs_utility_gbp": t1_net_weighted,
        "t2_parental_utility_gbp": t2_net_weighted,
        "t3_pbsa_utility_gbp": t3_net,
        "total_utility_grant_bn": utility_grant_bn,
        "living_grant_gross_bn": living_grant_gross_bn,
        "existing_grants_replaced_bn": existing_grants_replaced_bn,
        "net_living_grant_marginal_bn": net_living_grant_marginal_bn,
        "rail1_starter_pack_voucher_gbp": r1_voucher_gbp,
        "rail1_starter_pack_takeup_share": r1_takeup,
        "rail1_starter_pack_admin_rate": r1_admin_rate,
        "rail1_starter_pack_direct_rdel_bn": r1_direct_bn,
        "rail1_starter_pack_admin_rdel_bn": r1_admin_bn,
        "rail1_starter_pack_total_rdel_bn": r1_total_rdel_bn,
    }


# ==============================================================================
# HYBRID OPTION T1-B TRANSITION MODULE (EX-POST PLAN 5 LOAN EQUALISATION CREDIT)
# ==============================================================================
# Strictly separated from steady-state Layer 3 cohort RAB; sunsetted Years 1-9.
# Formula: Credit_i = max(0, min(Rent_i, Cap_Student_BRMA_30pct) - Rent_SPTSA) * Weeks_i

T1B_NATIONAL_SHARE: float = 0.8182
T1B_LONDON_SHARE: float = 0.1818
T1B_SPTSA_RENT_NATIONAL_WK_GBP: float = 127.50
T1B_SPTSA_RENT_LONDON_WK_GBP: float = 172.50
T1B_CAP_CENTRAL_NATIONAL_WK_GBP: float = 170.00
T1B_CAP_CENTRAL_LONDON_WK_GBP: float = 265.00
T1B_CAP_LOW_NATIONAL_WK_GBP: float = 155.00
T1B_CAP_LOW_LONDON_WK_GBP: float = 245.00
T1B_CAP_HIGH_NATIONAL_WK_GBP: float = 185.00
T1B_CAP_HIGH_LONDON_WK_GBP: float = 295.00
T1B_WEIGHTED_WEEKS: float = 44.2
T1B_MARGINAL_PV_FACTOR_CENTRAL: float = 0.60
T1B_MARGINAL_PV_FACTOR_RANGE: Tuple[float, float] = (0.55, 0.67)
T1B_ADMIN_RATE: float = 0.015


@dataclass(frozen=True)
class OptionT1BResult:
    """Hybrid Option T1-B Transition Loan Equalisation Credit (Years 1-9 Sunset)."""

    slc_eligible_share: float
    blended_weekly_gap_gbp: float
    weighted_weeks: float
    annual_credit_per_student_gbp: float
    marginal_pv_factor: float
    admin_rate: float
    per_100k_gross_credit_m_gbp: float
    per_100k_d99_psni_m_gbp: float
    per_100k_pscbd_admin_m_gbp: float
    per_100k_trailing_d41_drag_low_m_gbp: float
    per_100k_trailing_d41_drag_high_m_gbp: float
    unplaced_student_years_m: float
    cumulative_9yr_gross_credit_bn: float
    cumulative_9yr_d99_psni_bn: float
    cumulative_9yr_pscbd_admin_bn: float
    uk_76pct_memo_9yr_d99_psni_bn: float
    uk_76pct_memo_9yr_pscbd_admin_bn: float
    cap_sensitivities_gbp_per_student: Dict[str, float]
    schedule_50yr_df: pd.DataFrame


def compute_option_t1b_transition(
    slc_eligible_share: float = 1.00,
    unplaced_y1_y9_k: Sequence[int] = UNPLACED_Y1_Y9_K,
    marginal_pv_factor: float = T1B_MARGINAL_PV_FACTOR_CENTRAL,
    admin_rate: float = T1B_ADMIN_RATE,
    rpi_to_2030: float = 0.0300,
    rpi_from_2030: float = 0.0210,
    pes_nominal_rate: float = 0.0245,
) -> OptionT1BResult:
    """Compute Hybrid Option T1-B Ex-Post Plan 5 Loan-Principal Equalisation Credit (Yrs 1-9).

    Strictly separated from steady-state Layer 3 cohort RAB. Scores:
      - D.99 capital transfer (PSNI/PSNB/PSNFL) = 0.60 * gross principal credit;
      - RDEL administration (PSCBD) = 1.5% * gross principal credit;
      - Trailing D.41 modified interest drag (PSCBD) = RPI * Cumulative_Recoverable_WriteDown
        (with gradual 3%/yr repayment decay across 40-year loan amortisation).
    """
    gap_central_wk = (
        T1B_NATIONAL_SHARE * max(0.0, T1B_CAP_CENTRAL_NATIONAL_WK_GBP - T1B_SPTSA_RENT_NATIONAL_WK_GBP)
        + T1B_LONDON_SHARE * max(0.0, T1B_CAP_CENTRAL_LONDON_WK_GBP - T1B_SPTSA_RENT_LONDON_WK_GBP)
    )  # £51.59/wk
    gap_low_wk = (
        T1B_NATIONAL_SHARE * max(0.0, T1B_CAP_LOW_NATIONAL_WK_GBP - T1B_SPTSA_RENT_NATIONAL_WK_GBP)
        + T1B_LONDON_SHARE * max(0.0, T1B_CAP_LOW_LONDON_WK_GBP - T1B_SPTSA_RENT_LONDON_WK_GBP)
    )
    gap_high_wk = (
        T1B_NATIONAL_SHARE * max(0.0, T1B_CAP_HIGH_NATIONAL_WK_GBP - T1B_SPTSA_RENT_NATIONAL_WK_GBP)
        + T1B_LONDON_SHARE * max(0.0, T1B_CAP_HIGH_LONDON_WK_GBP - T1B_SPTSA_RENT_LONDON_WK_GBP)
    )

    credit_per_student = gap_central_wk * T1B_WEIGHTED_WEEKS  # £2,280.28/student/yr
    per_100k_gross_m = credit_per_student * 100_000.0 / 1e6     # £228.03m
    per_100k_d99_m = per_100k_gross_m * marginal_pv_factor    # £136.82m
    per_100k_admin_m = per_100k_gross_m * admin_rate          # £3.42m
    per_100k_d41_low_m = per_100k_d99_m * pes_nominal_rate    # £3.35m (~£3.4m)
    per_100k_d41_high_m = per_100k_d99_m * rpi_to_2030        # £4.10m (~£4.1m)

    unplaced_total_sy_m = float(sum(unplaced_y1_y9_k)) / 1_000.0  # 3.792m student-years

    # 50-year schedule (Years 1-9 issuance; trailing D.41 modified interest drag on outstanding stock)
    cum_recoverable_bn = 0.0
    rows: List[Dict[str, Any]] = []
    for yr in range(1, 51):
        unp_k = float(unplaced_y1_y9_k[yr - 1]) if yr <= len(unplaced_y1_y9_k) else 0.0
        elig_students = unp_k * 1_000.0 * slc_eligible_share
        gross_credit_bn = elig_students * credit_per_student / 1e9
        d99_psni_bn = gross_credit_bn * marginal_pv_factor
        pscbd_admin_bn = gross_credit_bn * admin_rate

        rpi_yr = rpi_to_2030 if yr <= 4 else rpi_from_2030
        # Amortise cumulative recoverable write-down gently over 40-year loan life (~2.5% real/yr)
        cum_recoverable_bn = cum_recoverable_bn * 0.975 + d99_psni_bn
        trailing_d41_bn = cum_recoverable_bn * rpi_yr

        total_pscbd_bn = pscbd_admin_bn + trailing_d41_bn
        total_psnb_bn = total_pscbd_bn + d99_psni_bn
        rows.append(
            {
                "year": yr,
                "unplaced_living_away_k": unp_k,
                "eligible_students": elig_students,
                "gross_principal_credit_bn": gross_credit_bn,
                "d99_psni_bn": d99_psni_bn,
                "pscbd_admin_bn": pscbd_admin_bn,
                "trailing_d41_interest_drag_bn": trailing_d41_bn,
                "total_pscbd_bn": total_pscbd_bn,
                "total_psnb_bn": total_psnb_bn,
                "cumulative_recoverable_writedown_bn": cum_recoverable_bn,
            }
        )

    df = pd.DataFrame(rows)
    cum_9yr_gross = float(df.loc[df["year"] <= 9, "gross_principal_credit_bn"].sum())
    cum_9yr_d99 = float(df.loc[df["year"] <= 9, "d99_psni_bn"].sum())
    cum_9yr_admin = float(df.loc[df["year"] <= 9, "pscbd_admin_bn"].sum())

    # 100%-scaled base for 76% UK all-student sensitivity memo
    full_100_gross = unplaced_total_sy_m * 1e6 * credit_per_student / 1e9
    memo_76_d99 = full_100_gross * 0.76 * marginal_pv_factor
    memo_76_admin = full_100_gross * 0.76 * admin_rate

    return OptionT1BResult(
        slc_eligible_share=slc_eligible_share,
        blended_weekly_gap_gbp=gap_central_wk,
        weighted_weeks=T1B_WEIGHTED_WEEKS,
        annual_credit_per_student_gbp=credit_per_student,
        marginal_pv_factor=marginal_pv_factor,
        admin_rate=admin_rate,
        per_100k_gross_credit_m_gbp=per_100k_gross_m,
        per_100k_d99_psni_m_gbp=per_100k_d99_m,
        per_100k_pscbd_admin_m_gbp=per_100k_admin_m,
        per_100k_trailing_d41_drag_low_m_gbp=per_100k_d41_low_m,
        per_100k_trailing_d41_drag_high_m_gbp=per_100k_d41_high_m,
        unplaced_student_years_m=unplaced_total_sy_m,
        cumulative_9yr_gross_credit_bn=cum_9yr_gross,
        cumulative_9yr_d99_psni_bn=cum_9yr_d99,
        cumulative_9yr_pscbd_admin_bn=cum_9yr_admin,
        uk_76pct_memo_9yr_d99_psni_bn=memo_76_d99,
        uk_76pct_memo_9yr_pscbd_admin_bn=memo_76_admin,
        cap_sensitivities_gbp_per_student={
            "low_cap_155_245": gap_low_wk * T1B_WEIGHTED_WEEKS,
            "central_cap_170_265": credit_per_student,
            "high_cap_185_295": gap_high_wk * T1B_WEIGHTED_WEEKS,
        },
        schedule_50yr_df=df,
    )


# ==============================================================================
# MASTER RP-2 STUDENT FINANCE SIMULATION ENGINE (v0.4.1)
# ==============================================================================

@dataclass(frozen=True)
class StudentFinanceResult:
    plan5_baseline: CohortICRResult
    plan2_baseline: CohortICRResult
    arms: Dict[str, CohortICRResult]
    arms_summary_df: pd.DataFrame
    waterfall_df: pd.DataFrame          # Table 3: 4-Step Cumulative Policy Ladder + Plan 2 Memo
    deciles_df: pd.DataFrame            # Table 3A: Lifetime Earnings Deciles 1-10 (NO Probate)
    subjects_14_df: pd.DataFrame        # Table 3B: Unified 14-Subject LEO & Net TRAC Matrix
    sensitivities_3c_df: pd.DataFrame   # Table 3C: Explored Alternatives & Sensitivities
    course_funding_3d_df: pd.DataFrame  # Table 3D: Per-Course-Completion-Head Lifetime Funding Decomposition (Layer 3 Choice B)
    subject_reconciliation: Dict[str, float]
    grat_incidence_summary: Dict[str, float]
    utilities_and_grants: Dict[str, float]
    n_total_simulated_graduates: int
    # DfE July 2026 calibration checkpoints & DfE vs ONS accounting convergence diagnostics
    plan5_weighted_mean_principal_gbp: float
    plan5_weighted_rab_ifrs9: float
    plan5_ons_d99_transfer_share: float
    plan5_full_repayment_share: float
    plan5_decile1_repayment_share: float
    plan5_decile1_mean_repayment_gbp: float
    plan2_weighted_mean_principal_gbp: float
    plan2_weighted_rab_ifrs9: float
    plan2_ons_d99_transfer_share: float
    layer1_pes_aligned_surviving_full_repayer_rab: float
    layer3_ref_frem_40_surviving_full_repayer_rab: float
    pes_nominal_rate_pct: float
    # Direct University Teaching Grants & Clinical Zero-Double-Counting Ledgers
    status_quo_ofs_spg_cohort_bn: float
    choice_b_uni_grants_cohort_bn: float
    choice_a_uni_grants_cohort_bn: float
    incremental_uni_grants_bn: float
    nhs_lsf_student_grants_cohort_bn: float
    dhsc_clinical_tariffs_cohort_bn: float
    # REF-FREM-SPA Upper-Bound Sensitivity Memo (ages 60+ preventative health co-investment)
    ref_frem_spa_saving_vs_40_bn: float
    # Active reform arm metrics feeding Table 1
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
    # v0.4.0 Hybrid Option T1-B Transition Module (strictly separated from Layer 3 steady-state RAB)
    option_t1b: OptionT1BResult
    # v0.4.1 Living-Essentials Rails (Rail 1 Starter Pack Voucher + Rail 2 Optional Capped ICR Loan)
    living_essentials_rails: Dict[str, Any]


def _score_waterfall_row(
    layer_id: str,
    layer_label: str,
    res: CohortICRResult,
    weights: np.ndarray,
    entering_cohort: int,
    direct_uni_grants_bn: float,
    alpha_gen: float,
    non_grat_adults: float,
    trac_deficit_note: str,
) -> Dict[str, Any]:
    """Build one row of Table 3 (Cumulative Policy Ladder + DfE RAB vs ONS D.99 + GraT/Non-GraT)."""
    mean_debt = float(np.sum(weights * res.borrower_principals_gbp))
    rab_dfe = _dfe_frem_rab_from_pes_pv(
        res.borrower_principals_gbp, res.borrower_pv_by_basis_gbp["pes_frem_budgeting"], weights
    )
    ons_d99 = _weighted_rab(
        res.borrower_principals_gbp, res.borrower_pv_by_basis_gbp["ons_contractual_d99"], weights
    )
    dfe_ons_gap_pp = (ons_d99 - rab_dfe) * 100.0
    cba_stpr = _weighted_rab(
        res.borrower_principals_gbp, res.borrower_pv_by_basis_gbp["social_cba_stpr_memo"], weights
    )
    wo_share = float(np.sum(weights * res.borrower_writeoff_flag))
    full_repay = 1.0 - wo_share
    surv_full_rab = _surviving_full_repayer_rab(res, weights)

    loan_outlay_bn = mean_debt * entering_cohort / 1e9
    rab_outlay_bn = loan_outlay_bn * rab_dfe
    ons_d99_outlay_bn = loan_outlay_bn * ons_d99
    direct_grad_pv_repay_bn = loan_outlay_bn - rab_outlay_bn
    total_core_subsidy_bn = rab_outlay_bn + direct_uni_grants_bn
    total_core_resource_bn = loan_outlay_bn + direct_uni_grants_bn

    non_grat_share = 1.0 - alpha_gen
    grad_funded_bn = direct_grad_pv_repay_bn + alpha_gen * total_core_subsidy_bn
    grad_funded_share_pct = 100.0 * grad_funded_bn / max(1e-9, total_core_resource_bn)
    static_non_grat_bill_bn = non_grat_share * total_core_subsidy_bn
    static_non_grat_per_adult_gbp = (static_non_grat_bill_bn * 1e9) / non_grat_adults

    return {
        "layer_id": layer_id,
        "policy_layer": layer_label,
        "mean_debt_gbp": mean_debt,
        "rab_pes_frem_pct": rab_dfe * 100.0,
        "rab_pes_frem": rab_dfe,
        "ons_d99_transfer_pct": ons_d99 * 100.0,
        "ons_d99_transfer": ons_d99,
        "dfe_ons_gap_pp": dfe_ons_gap_pp,
        "surviving_full_repayer_rab_pct": surv_full_rab * 100.0,
        "full_repayment_pct": full_repay * 100.0,
        "writeoff_pct": wo_share * 100.0,
        "cohort_loan_outlay_bn": loan_outlay_bn,
        "cohort_rab_outlay_bn": rab_outlay_bn,
        "cohort_ons_d99_outlay_bn": ons_d99_outlay_bn,
        "direct_uni_teaching_grants_bn": direct_uni_grants_bn,
        "total_core_he_subsidy_bn": total_core_subsidy_bn,
        "graduate_funded_share_pct": grad_funded_share_pct,
        "static_non_grat_tax_bill_bn": static_non_grat_bill_bn,
        "static_non_grat_per_adult_gbp": static_non_grat_per_adult_gbp,
        "social_cba_stpr_memo_pct": cba_stpr * 100.0,
        "trac_deficit_note": trac_deficit_note,
    }


def run_student_finance_engine(
    cfg: DeltaConfigBundle,
    n_total: Optional[int] = None,
    pbsa_beds_active: float = 180_000.0,
) -> StudentFinanceResult:
    """Execute unified 14-subject bottom-up RP-2 Student Finance simulation (v0.3.2)."""
    sf_base = cfg.baselines["student_finance_baseline"]
    sf_levers = cfg.scenarios["student_finance_levers"]
    sim_ctrl = cfg.scenarios["simulation_controls"]
    grat_box = sf_base["grat_incidence_box"]

    total_n = n_total if n_total is not None else int(sim_ctrl.get("n_total_graduates", 75_000))
    working_years = int(sf_base["cohort_simulation_years"]["value"])  # 43 yrs
    spa_horizon_years = 58  # Sufficient for SPA 68 across ages 21-54 (max term = 47 yrs)
    real_awe = float(cfg.baselines["macro_and_rates"]["real_awe_growth"]["value"])
    entering_cohort = int(sf_base["annual_entering_ug_cohort"]["value"])  # 450,000
    ons_mode = sim_ctrl["ons_loan_classification_mode"]
    active_arm: StudentReformArm = sim_ctrl["active_student_arm"]
    spa_cap_age = int(sf_levers.get("spa_at_entry_cap_age", 68))
    spa_min_term = int(sf_levers.get("spa_min_repayment_term_years", 10))

    # Exact cohort-level Direct University Teaching Grants across all 14 subjects
    choice_b_uni_grants_bn = sum(
        float(s["share"]) * float(entering_cohort) * float(s["study_yrs"]) * float(s["choice_b_uni_grant_gbp"])
        for s in UNIFIED_14_SUBJECTS
    ) / 1e9
    choice_a_uni_grants_bn = sum(
        float(s["share"]) * float(entering_cohort) * float(s["study_yrs"]) * float(s["choice_a_uni_grant_gbp"])
        for s in UNIFIED_14_SUBJECTS
    ) / 1e9
    status_quo_spg_bn = float(sf_base["ofs_spg_status_quo_cohort_bn"]["value"])
    nhs_lsf_bn = float(sf_base["nhs_lsf_student_grants_cohort_bn"]["value"])
    dhsc_tariffs_bn = float(sf_base["dhsc_clinical_placement_tariffs_cohort_bn"]["value"])

    # GraT / Non-GraT Incidence parameters
    alpha_gen = float(grat_box["alpha_gen_grat_central"])
    non_grat_adults = float(grat_box["uk_non_grat_adults_count"])

    # --- 1. Generate ONE unified 14-subject bottom-up cohort (shared CRN earnings & mortality) ---
    commuter_transport_gbp = float(
        sf_levers.get("commuter_transport_only_annual_gbp", COMMUTER_TRANSPORT_ONLY_ANNUAL_GBP)
    )
    rail2_cap_gbp = float(sf_levers.get("rail2_essentials_loan_annual_cap_gbp", 1_000.0))
    rail2_takeup = float(sf_levers.get("rail2_essentials_loan_takeup_share", 0.60))
    rail2_sens_cap_gbp = float(sf_levers.get("rail2_sensitivity_cap_gbp", 750.0))

    rng = np.random.default_rng(int(sim_ctrl["rng_seed"]) + 302)
    rng_rail2 = np.random.default_rng(int(sim_ctrl["rng_seed"]) + 399)
    cohort = _generate_unified_14_subject_cohort(
        total_n=total_n,
        horizon_years=spa_horizon_years,
        real_awe_growth=real_awe,
        earnings_shift_pct=float(sf_levers["student_earnings_shift_pct"]),
        spa_cap_age=spa_cap_age,
        plan5_target_mean_principal=float(sf_base["dfe_plan5_expected_borrowing_gbp"]["value"]),
        plan2_target_mean_principal=float(sf_base["dfe_plan2_expected_borrowing_gbp"]["value"]),
        statutory_2026_fee=float(sf_base["statutory_tuition_fee_2026_27_gbp"]["value"]),
        rng=rng,
        commuter_transport_only_gbp=commuter_transport_gbp,
        rail2_annual_cap_gbp=rail2_cap_gbp,
        rail2_takeup_share=rail2_takeup,
        rail2_sensitivity_cap_gbp=rail2_sens_cap_gbp,
        rng_rail2=rng_rail2,
    )

    earnings_real_43 = cohort["earnings"][:, :working_years]
    earnings_real_58 = cohort["earnings"]
    weights = cohort["weights"]
    subject_idx = cohort["subject_idx"]
    srdd_ages = cohort["srdd_ages"]
    shared_death_years = cohort["death_years"]

    p_shift = float(sf_levers["student_principal_shift_gbp"])
    p5_principals = np.maximum(5_000.0, cohort["plan5_principals"] + p_shift)
    p2_principals = np.maximum(5_000.0, cohort["plan2_principals"] + p_shift)
    l2_pbsa_principals = np.maximum(5_000.0, cohort["layer1_pbsa_principals"] + p_shift)
    l3_choice_b_principals = np.maximum(5_000.0, cohort["layer2_choice_b_principals"] + p_shift)
    l3_choice_b_no_rail2_principals = np.maximum(5_000.0, cohort["layer2_choice_b_no_rail2_principals"] + p_shift)
    l3_choice_b_rail2_sens_principals = np.maximum(5_000.0, cohort["layer2_choice_b_rail2_sens_principals"] + p_shift)
    choice_a_principals = np.maximum(5_000.0, cohort["choice_a_principals"] + p_shift)

    icr_rate = float(sf_base["icr_marginal_rate"]["value"])
    years_58 = np.arange(1, spa_horizon_years + 1, dtype=np.float64)

    # --- Explicit Nominal Inflation & HM Treasury PES (2025) 09 Nominal Discounting ---
    # PES (2025) 09: 2.45% nominal financial instruments rate across all years;
    # indicative nominal RPI path = 3.00% nominal until Feb 2030 (Yrs 1-4), 2.10% nominal from Feb 2030 (Yrs 5+).
    rpi_to_2030 = float(sf_base["indicative_nominal_rpi_to_feb_2030"]["value"])
    rpi_from_2030 = float(sf_base["indicative_nominal_rpi_from_feb_2030"]["value"])
    pes_nom_rate = float(cfg.valuation_rates.pes_frem_nominal_rate)  # 2.45% nominal

    rpi_nom_58, price_idx_58 = _indicative_nominal_rpi_schedule(
        spa_horizon_years, rpi_to_feb_2030=rpi_to_2030, rpi_from_feb_2030=rpi_from_2030, switch_after_year=4
    )
    rpi_nom_43 = rpi_nom_58[:working_years]
    price_idx_43 = price_idx_58[:working_years]

    earnings_nom_43 = earnings_real_43 * price_idx_43.reshape(1, -1)
    earnings_nom_58 = earnings_real_58 * price_idx_58.reshape(1, -1)

    # Nominal discount factors for PES (2025) 09 (2.45% nominal), Green Book STPR (nominal-equivalent), and Gilts
    disc_pes_nom_58 = (1.0 + pes_nom_rate) ** (-years_58)
    disc_pes_nom_43 = disc_pes_nom_58[:working_years]
    disc_stpr_nom_58 = green_book_stpr_discount_factors(spa_horizon_years, cfg.valuation_rates) / price_idx_58
    disc_stpr_nom_43 = disc_stpr_nom_58[:working_years]
    disc_gilt_nom_58 = gilt_financing_discount_factors(spa_horizon_years, cfg.valuation_rates) / price_idx_58
    disc_gilt_nom_43 = disc_gilt_nom_58[:working_years]

    # --- 2. Layer 0 — Baseline: Current Law (`Plan 5`, Unaligned Accounts) ---
    # Contractual nominal interest tracks indicative RPI (3.00% nom to Feb 2030 / 2.10% nom from Feb 2030).
    p5_spread = float(sf_base["plan5_real_interest_rate"]["value"])
    p5_nom_int_43 = rpi_nom_43 + p5_spread
    p5_ons_disc_43 = np.cumprod(1.0 / (1.0 + p5_nom_int_43))
    p5_wo_yrs = int(sf_base["plan5_writeoff_years"]["value"])
    disc_p5_43 = {
        "pes_frem_budgeting": disc_pes_nom_43,
        "ons_contractual_d99": p5_ons_disc_43,
        "social_cba_stpr_memo": disc_stpr_nom_43,
        "gilt_financing": disc_gilt_nom_43,
        "real_2026_undiscounted": 1.0 / price_idx_43,
    }
    p5_thresh_nom_43 = float(sf_base["plan5_threshold_2026_gbp"]["value"]) * price_idx_43

    plan5_res = simulate_icr_cohort(
        principals_gbp=p5_principals,
        earnings_matrix_gbp=earnings_nom_43,
        thresholds_by_year_gbp=p5_thresh_nom_43,
        icr_marginal_rate=icr_rate,
        contractual_real_interest=p5_nom_int_43,
        discount_factors_by_basis=disc_p5_43,
        writeoff_after_year=p5_wo_yrs,
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 311),
        death_year_by_borrower=shared_death_years,
    )

    # --- 3. Plan 2 Baseline Memo (Live 2026-27 £29,385/£52,885 nominal freeze to Apr 2030, 6.00% nom cap) ---
    p2_freeze_yrs = int(sf_base["plan2_nominal_freeze_years"]["value"])  # 4 years (Yrs 1-4 frozen nominally)
    p2_idx_after_freeze = np.ones(working_years, dtype=np.float64)
    for t in range(p2_freeze_yrs, working_years):
        p2_idx_after_freeze[t] = p2_idx_after_freeze[t - 1] * (1.0 + rpi_nom_43[t])
    p2_lower_nom_43 = float(sf_base["plan2_threshold_2026_gbp"]["value"]) * p2_idx_after_freeze
    p2_upper_nom_43 = float(sf_base["plan2_upper_interest_threshold_gbp"]["value"]) * p2_idx_after_freeze
    p2_nom_cap = float(sf_base["plan2_nominal_interest_cap"]["value"])  # 6.00% nominal cap
    p2_int_nom_mat = _plan2_tapered_nominal_interest(
        earnings_nom=earnings_nom_43,
        lower_thresholds_nom=p2_lower_nom_43,
        upper_thresholds_nom=p2_upper_nom_43,
        indicative_rpi_nom=rpi_nom_43,
        spread_min=float(sf_base["plan2_real_interest_min"]["value"]),
        spread_max=float(sf_base["plan2_real_interest_max"]["value"]),
        nominal_cap=p2_nom_cap,
    )
    p2_ons_disc_mat = np.cumprod(1.0 / (1.0 + p2_int_nom_mat), axis=1)
    disc_p2_43 = {
        "pes_frem_budgeting": disc_pes_nom_43,
        "ons_contractual_d99": p2_ons_disc_mat,
        "social_cba_stpr_memo": disc_stpr_nom_43,
        "gilt_financing": disc_gilt_nom_43,
    }
    plan2_res = simulate_icr_cohort(
        principals_gbp=p2_principals,
        earnings_matrix_gbp=earnings_nom_43,
        thresholds_by_year_gbp=p2_lower_nom_43,
        icr_marginal_rate=icr_rate,
        contractual_real_interest=p2_int_nom_mat,
        discount_factors_by_basis=disc_p2_43,
        writeoff_after_year=int(sf_base["plan2_writeoff_years"]["value"]),
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 314),
        death_year_by_borrower=shared_death_years,
    )

    # --- 4. Reformed Floating PES Nominal Rail (`2.45%` nominal `PES (2025) 09`) ---
    # Because contractual nominal interest == PES nominal discount rate (2.45% nominal) in every period:
    #   (a) DfE FReM RAB (%) == ONS D.99 Transfer Share (%) identically (0.00pp valuation gap);
    #   (b) Surviving Full-Repayer RAB == 0.00% identically.
    interest_mode = str(sf_levers.get("reformed_interest_mode", "floating_pes_nominal"))
    if interest_mode == "floating_pes_nominal":
        ref_nom_int_58 = np.full(spa_horizon_years, pes_nom_rate, dtype=np.float64)
    elif interest_mode == "fixed_nominal_override":
        r_nom_val = float(sf_levers.get("reformed_nominal_interest_rate", pes_nom_rate))
        ref_nom_int_58 = np.full(spa_horizon_years, r_nom_val, dtype=np.float64)
    else:
        raise ValueError(f"Unknown reformed_interest_mode: {interest_mode}")

    ref_ons_disc_58 = np.cumprod(1.0 / (1.0 + ref_nom_int_58))
    disc_ref_58 = {
        "pes_frem_budgeting": disc_pes_nom_58,
        "ons_contractual_d99": ref_ons_disc_58,
        "social_cba_stpr_memo": disc_stpr_nom_58,
        "gilt_financing": disc_gilt_nom_58,
    }

    thresh_index_mode = str(sf_levers.get("reformed_threshold_indexation", "rpi"))
    base_ref_thresh = float(sf_levers["reformed_icr_threshold_2026_gbp"])
    if thresh_index_mode == "rpi":
        ref_thresh_nom_58 = base_ref_thresh * price_idx_58
    elif thresh_index_mode == "awe":
        ref_thresh_nom_58 = base_ref_thresh * price_idx_58 * ((1.0 + real_awe) ** (years_58 - 1.0))
    else:
        raise ValueError(f"Unknown reformed_threshold_indexation: {thresh_index_mode}")
    ref_icr_rate = float(sf_levers["reformed_icr_marginal_rate"])
    ref_wo_40 = int(sf_levers["ref_frem_40_writeoff_years"])

    # Layer 1 — + Floating PES Nominal Interest Alignment (2.45% Nominal Lock; holds £9,790 fee & £45,190 debt constant)
    layer1_pes_align_res = simulate_icr_cohort(
        principals_gbp=p5_principals,
        earnings_matrix_gbp=earnings_nom_58,
        thresholds_by_year_gbp=ref_thresh_nom_58,
        icr_marginal_rate=ref_icr_rate,
        contractual_real_interest=ref_nom_int_58,
        discount_factors_by_basis=disc_ref_58,
        writeoff_after_year=ref_wo_40,
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 312),
        death_year_by_borrower=shared_death_years,
    )

    # Layer 2 — + Statutory Public Trust PBSA (No-LURA, £81,800/bed; on floating 2.45% nominal PES rail)
    layer2_pbsa_pes_res = simulate_icr_cohort(
        principals_gbp=l2_pbsa_principals,
        earnings_matrix_gbp=earnings_nom_58,
        thresholds_by_year_gbp=ref_thresh_nom_58,
        icr_marginal_rate=ref_icr_rate,
        contractual_real_interest=ref_nom_int_58,
        discount_factors_by_basis=disc_ref_58,
        writeoff_after_year=ref_wo_40,
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 313),
        death_year_by_borrower=shared_death_years,
    )

    # Layer 3 Arms (Choice B Net TRAC Fees & Priority/Clinical/STEM Grants on floating 2.45% nominal PES rail)
    ref_frem_35 = simulate_icr_cohort(
        principals_gbp=l3_choice_b_principals,
        earnings_matrix_gbp=earnings_nom_58,
        thresholds_by_year_gbp=ref_thresh_nom_58,
        icr_marginal_rate=ref_icr_rate,
        contractual_real_interest=ref_nom_int_58,
        discount_factors_by_basis=disc_ref_58,
        writeoff_after_year=int(sf_levers["ref_frem_35_writeoff_years"]),
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 315),
        death_year_by_borrower=shared_death_years,
    )

    ref_frem_40 = simulate_icr_cohort(
        principals_gbp=l3_choice_b_principals,
        earnings_matrix_gbp=earnings_nom_58,
        thresholds_by_year_gbp=ref_thresh_nom_58,
        icr_marginal_rate=ref_icr_rate,
        contractual_real_interest=ref_nom_int_58,
        discount_factors_by_basis=disc_ref_58,
        writeoff_after_year=ref_wo_40,
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 316),
        death_year_by_borrower=shared_death_years,
    )

    spa_writeoff_terms = np.maximum(spa_min_term, spa_cap_age - srdd_ages).astype(np.int32)
    ref_frem_spa = simulate_icr_cohort(
        principals_gbp=l3_choice_b_principals,
        earnings_matrix_gbp=earnings_nom_58,
        thresholds_by_year_gbp=ref_thresh_nom_58,
        icr_marginal_rate=ref_icr_rate,
        contractual_real_interest=ref_nom_int_58,
        discount_factors_by_basis=disc_ref_58,
        writeoff_after_year=spa_writeoff_terms,
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 317),
        death_year_by_borrower=shared_death_years,
    )

    # --- 5. Sensitivities for Table 3C (AWE threshold, Choice A & Choice C on floating 2.45% nominal PES rail) ---
    awe_thresh_nom_58 = base_ref_thresh * price_idx_58 * ((1.0 + real_awe) ** (years_58 - 1.0))
    ref_frem_40_awe = simulate_icr_cohort(
        principals_gbp=l3_choice_b_principals,
        earnings_matrix_gbp=earnings_nom_58,
        thresholds_by_year_gbp=awe_thresh_nom_58,
        icr_marginal_rate=ref_icr_rate,
        contractual_real_interest=ref_nom_int_58,
        discount_factors_by_basis=disc_ref_58,
        writeoff_after_year=ref_wo_40,
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 318),
        death_year_by_borrower=shared_death_years,
    )

    choice_ac_ref40 = simulate_icr_cohort(
        principals_gbp=choice_a_principals,
        earnings_matrix_gbp=earnings_nom_58,
        thresholds_by_year_gbp=ref_thresh_nom_58,
        icr_marginal_rate=ref_icr_rate,
        contractual_real_interest=ref_nom_int_58,
        discount_factors_by_basis=disc_ref_58,
        writeoff_after_year=ref_wo_40,
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 319),
        death_year_by_borrower=shared_death_years,
    )

    # v0.4.1 Rail 2 Sensitivities (£750/yr comparator & £0/yr no-Rail-2 base on identical floating 2.45% PES rail)
    ref_frem_40_rail2_sens = simulate_icr_cohort(
        principals_gbp=l3_choice_b_rail2_sens_principals,
        earnings_matrix_gbp=earnings_nom_58,
        thresholds_by_year_gbp=ref_thresh_nom_58,
        icr_marginal_rate=ref_icr_rate,
        contractual_real_interest=ref_nom_int_58,
        discount_factors_by_basis=disc_ref_58,
        writeoff_after_year=ref_wo_40,
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 320),
        death_year_by_borrower=shared_death_years,
    )
    ref_frem_40_no_rail2 = simulate_icr_cohort(
        principals_gbp=l3_choice_b_no_rail2_principals,
        earnings_matrix_gbp=earnings_nom_58,
        thresholds_by_year_gbp=ref_thresh_nom_58,
        icr_marginal_rate=ref_icr_rate,
        contractual_real_interest=ref_nom_int_58,
        discount_factors_by_basis=disc_ref_58,
        writeoff_after_year=ref_wo_40,
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 321),
        death_year_by_borrower=shared_death_years,
    )

    # --- 6. Build Arms Summary (5 Active Arms — ZERO Probate) ---
    arms_map: Dict[str, CohortICRResult] = {
        "Plan5_Baseline": plan5_res,
        "Plan2_Baseline": plan2_res,
        "REF-FREM-35": ref_frem_35,
        "REF-FREM-40": ref_frem_40,
        "REF-FREM-SPA": ref_frem_spa,
    }

    def _arm_metrics(name: str, res: CohortICRResult) -> Dict[str, Any]:
        mean_p = float(np.sum(weights * res.borrower_principals_gbp))
        rab_dfe = _dfe_frem_rab_from_pes_pv(
            res.borrower_principals_gbp, res.borrower_pv_by_basis_gbp["pes_frem_budgeting"], weights
        )
        ons_d99 = _weighted_rab(
            res.borrower_principals_gbp, res.borrower_pv_by_basis_gbp["ons_contractual_d99"], weights
        )
        cba_stpr = _weighted_rab(
            res.borrower_principals_gbp, res.borrower_pv_by_basis_gbp["social_cba_stpr_memo"], weights
        )
        rab_gilt = _weighted_rab(
            res.borrower_principals_gbp, res.borrower_pv_by_basis_gbp["gilt_financing"], weights
        )
        wo_share = float(np.sum(weights * res.borrower_writeoff_flag))
        outlay_bn = mean_p * entering_cohort / 1e9
        return {
            "arm": name,
            "weighted_mean_principal_gbp": mean_p,
            "rab_pes_frem_budgeting": rab_dfe,
            "ons_d99_transfer_share": ons_d99,
            "dfe_ons_gap_pp": (ons_d99 - rab_dfe) * 100.0,
            "social_cba_npv_gap_stpr_memo": cba_stpr,
            "rab_gilt_financing": rab_gilt,
            "full_repayment_share": 1.0 - wo_share,
            "writeoff_share": wo_share,
            "median_years_to_clear": res.median_years_to_clear_paid,
            "annual_cohort_outlay_bn": outlay_bn,
            "annual_cohort_rab_pes_frem_bn": outlay_bn * rab_dfe,
            "annual_cohort_ons_d99_bn": outlay_bn * ons_d99,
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
    p5_ons_d99 = float(p5_row["ons_d99_transfer_share"])
    p5_full_repay = float(p5_row["full_repayment_share"])
    p2_mean_p = float(p2_row["weighted_mean_principal_gbp"])
    p2_rab_pes = float(p2_row["rab_pes_frem_budgeting"])
    p2_ons_d99 = float(p2_row["ons_d99_transfer_share"])

    l1_surv_full_rab = _surviving_full_repayer_rab(layer1_pes_align_res, weights)
    l3_surv_full_rab = _surviving_full_repayer_rab(ref_frem_40, weights)

    # --- 7. Table 3: Clean 4-Step Cumulative Ladder (Framework Alignment FIRST!) + Live Plan 2 Memo ---
    waterfall_rows = [
        _score_waterfall_row(
            "Layer_0_Plan5",
            "Layer 0 — Baseline: Current Law (`Plan 5`, Unaligned Accounts, 3.00%→2.10% Nom. RPI)",
            plan5_res,
            weights,
            entering_cohort,
            status_quo_spg_bn,
            alpha_gen,
            non_grat_adults,
            "Unaligned DfE/ONS gap; leaves -£1.67bn Eng/NI TRAC deficit",
        ),
        _score_waterfall_row(
            "Layer_1_PES_Alignment",
            "Layer 1 — + Floating PES Nominal Interest Alignment (2.45% Nom. `PES (2025) 09` Lock)",
            layer1_pes_align_res,
            weights,
            entering_cohort,
            status_quo_spg_bn,
            alpha_gen,
            non_grat_adults,
            "0.00pp DfE-ONS gap & 0.00% full-repayer RAB; leaves -£1.67bn TRAC deficit",
        ),
        _score_waterfall_row(
            "Layer_2_PBSA",
            "Layer 2 — + Statutory Public Trust PBSA (Split-Spec S.11001 SPTSA £83,059/bed, 2.45% Nom. PES Rail)",
            layer2_pbsa_pes_res,
            weights,
            entering_cohort,
            status_quo_spg_bn,
            alpha_gen,
            non_grat_adults,
            "0.00pp DfE-ONS gap; cuts away rent debt; leaves -£1.67bn TRAC deficit",
        ),
        _score_waterfall_row(
            "Layer_3_REF_FREM_40",
            "Layer 3 — + Net TRAC Fees & Priority/Clinical/STEM Grants (Choice B — Final Package, `REF-FREM-40`)",
            ref_frem_40,
            weights,
            entering_cohort,
            choice_b_uni_grants_bn,
            alpha_gen,
            non_grat_adults,
            "0.00pp DfE-ONS gap & £0.00 domestic TRAC deficit (Lead)",
        ),
        _score_waterfall_row(
            "Memo_Plan2",
            "Memo — Live Plan 2 (2026-27 £29,385/£52,885 Freeze to Apr 2030, 6.00% Nom. Cap)",
            plan2_res,
            weights,
            entering_cohort,
            status_quo_spg_bn,
            alpha_gen,
            non_grat_adults,
            "Legacy cohort comparator (large positive DfE-ONS wedge)",
        ),
    ]
    waterfall_df = pd.DataFrame(waterfall_rows)

    # --- 8. Table 3A: Lifetime Earnings Deciles 1-10 (ZERO Probate column; 2026 constant-price earnings) ---
    lifetime_earn_43 = np.sum(earnings_real_43, axis=1)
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
        p5_d_real_repay = float(np.sum(w_d * plan5_res.borrower_pv_by_basis_gbp["real_2026_undiscounted"][idx_d]))
        if d == 1:
            d1_rep_share = p5_d_rep_share
            d1_rep_gbp = p5_d_real_repay
        decile_rows.append(
            {
                "decile": d,
                "mean_lifetime_earnings_43yr_gbp": float(np.sum(w_d * lifetime_earn_43[idx_d])),
                "plan5_mean_repayment_gbp": p5_d_real_repay,
                "plan5_repayment_share_pes_frem": p5_d_rep_share,
                "plan5_rab_pes_frem": p5_d_rab,
                "ref_frem_35_rab_pes_frem": _weighted_rab(
                    l3_choice_b_principals[idx_d], ref_frem_35.borrower_pv_by_basis_gbp["pes_frem_budgeting"][idx_d], w_d
                ),
                "ref_frem_40_rab_pes_frem": _weighted_rab(
                    l3_choice_b_principals[idx_d], ref_frem_40.borrower_pv_by_basis_gbp["pes_frem_budgeting"][idx_d], w_d
                ),
                "ref_frem_spa_rab_pes_frem": _weighted_rab(
                    l3_choice_b_principals[idx_d], ref_frem_spa.borrower_pv_by_basis_gbp["pes_frem_budgeting"][idx_d], w_d
                ),
                "ref_frem_40_social_cba_stpr_memo": _weighted_rab(
                    l3_choice_b_principals[idx_d], ref_frem_40.borrower_pv_by_basis_gbp["social_cba_stpr_memo"][idx_d], w_d
                ),
            }
        )
    deciles_df = pd.DataFrame(decile_rows)

    # --- 9. Table 3B: Unified 14-Subject Matrix Sliced DIRECTLY from Layer 3 (`REF-FREM-40`) ---
    # Guarantees EXACT 0.00pp lending-weighted RAB reconciliation with Table 3 Layer 3!
    subj_rows: List[Dict[str, Any]] = []
    tot_lending_m = 0.0
    tot_rab_m = 0.0
    tot_uni_grant_m = 0.0
    for s_idx, spec in enumerate(UNIFIED_14_SUBJECTS):
        mask_s = subject_idx == s_idx
        w_s = weights[mask_s]
        w_s_norm = w_s / np.sum(w_s)
        p_s = l3_choice_b_principals[mask_s]
        pv_s = ref_frem_40.borrower_pv_by_basis_gbp["pes_frem_budgeting"][mask_s]
        wo_s = ref_frem_40.borrower_writeoff_flag[mask_s]

        mean_debt_s = float(np.sum(w_s_norm * p_s))
        rab_s = _weighted_rab(p_s, pv_s, w_s_norm)
        wo_share_s = float(np.sum(w_s_norm * wo_s))

        ent_s = int(spec["entrants"])
        exact_ent_s = float(spec["share"]) * float(entering_cohort)
        dur_s = float(spec["study_yrs"])
        cohort_lending_m = exact_ent_s * mean_debt_s / 1e6
        cohort_rab_m = cohort_lending_m * rab_s
        cohort_uni_grant_m = exact_ent_s * dur_s * float(spec["choice_b_uni_grant_gbp"]) / 1e6
        total_subsidy_m = cohort_rab_m + cohort_uni_grant_m

        tot_lending_m += cohort_lending_m
        tot_rab_m += cohort_rab_m
        tot_uni_grant_m += cohort_uni_grant_m

        subj_rows.append(
            {
                "code": spec["code"],
                "subject_group": spec["subject_group"],
                "funding_tier": spec["funding_tier"],
                "entrants": ent_s,
                "share_pct": float(spec["share"]) * 100.0,
                "study_yrs": dur_s,
                "trac_cost_gbp": float(spec["trac_cost_gbp"]),
                "choice_b_fee_gbp": float(spec["choice_b_fee_gbp"]),
                "choice_b_uni_grant_gbp": float(spec["choice_b_uni_grant_gbp"]),
                "leo_yr1_gbp": float(spec["leo_yr1_gbp"]),
                "leo_yr5_gbp": float(spec["leo_yr5_gbp"]),
                "leo_yr10_gbp": float(spec["leo_yr10_gbp"]),
                "leo_yr5_iqr_gbp": float(spec["leo_yr5_iqr_gbp"]),
                "emp_rate_pct": float(spec["emp_rate"]) * 100.0,
                "blended_mean_debt_gbp": mean_debt_s,
                "rab_pes_frem": rab_s,
                "rab_pes_frem_pct": rab_s * 100.0,
                "writeoff_share": wo_share_s,
                "writeoff_share_pct": wo_share_s * 100.0,
                "cohort_lending_m": cohort_lending_m,
                "cohort_rab_outlay_m": cohort_rab_m,
                "cohort_uni_grant_m": cohort_uni_grant_m,
                "total_subsidy_rab_plus_grant_m": total_subsidy_m,
            }
        )
    subjects_14_df = pd.DataFrame(subj_rows)

    l3_row = waterfall_df.loc[waterfall_df["layer_id"] == "Layer_3_REF_FREM_40"].iloc[0]
    table3b_lending_weighted_rab = tot_rab_m / max(1e-9, tot_lending_m)
    table3_layer3_rab = float(l3_row["rab_pes_frem"])
    rab_reconciliation_gap_pp = (table3b_lending_weighted_rab - table3_layer3_rab) * 100.0

    subject_reconciliation = {
        "total_entrants": float(subjects_14_df["entrants"].sum()),
        "weighted_trac_cost_gbp": float(
            sum(float(s["share"]) * float(s["trac_cost_gbp"]) for s in UNIFIED_14_SUBJECTS)
        ),
        "weighted_choice_b_fee_gbp": float(
            sum(float(s["share"]) * float(s["choice_b_fee_gbp"]) for s in UNIFIED_14_SUBJECTS)
        ),
        "weighted_choice_b_uni_grant_gbp": float(
            sum(float(s["share"]) * float(s["choice_b_uni_grant_gbp"]) for s in UNIFIED_14_SUBJECTS)
        ),
        "table3b_weighted_mean_debt_gbp": float(
            (subjects_14_df["entrants"] * subjects_14_df["blended_mean_debt_gbp"]).sum() / entering_cohort
        ),
        "table3_layer3_mean_debt_gbp": float(l3_row["mean_debt_gbp"]),
        "table3b_lending_weighted_rab_pct": table3b_lending_weighted_rab * 100.0,
        "table3_layer3_rab_pct": table3_layer3_rab * 100.0,
        "rab_reconciliation_gap_pp": rab_reconciliation_gap_pp,
        "table3b_total_rab_bn": tot_rab_m / 1e3,
        "table3b_total_uni_grant_bn": tot_uni_grant_m / 1e3,
        "table3b_total_subsidy_bn": (tot_rab_m + tot_uni_grant_m) / 1e3,
    }

    # --- 10. Table 3C: Explored Alternatives & Sensitivities ---
    l3_subsidy_bn = float(l3_row["total_core_he_subsidy_bn"])
    l3_rab_outlay_bn = float(l3_row["cohort_rab_outlay_bn"])

    spa_wf = _score_waterfall_row(
        "Sens_SPA", "REF-FREM-SPA (Upper-Bound Sensitivity: SPA 68 Locked at Entry)",
        ref_frem_spa, weights, entering_cohort, choice_b_uni_grants_bn, alpha_gen, non_grat_adults,
        f"Saves £{spa_saving_vs_40_bn:.2f}bn/cohort vs REF-FREM-40 (earmarked for ages 60+ preventative NHS/occupational health)",
    )
    r35_wf = _score_waterfall_row(
        "Sens_35", "REF-FREM-35 (Lower-Bound Sensitivity: 35-Yr Write-Off)",
        ref_frem_35, weights, entering_cohort, choice_b_uni_grants_bn, alpha_gen, non_grat_adults,
        "Shorter 35-year write-off tail",
    )
    awe_wf = _score_waterfall_row(
        "Sens_AWE", "AWE Threshold Indexation (+1.2%/yr Real — End Fiscal Drag)",
        ref_frem_40_awe, weights, entering_cohort, choice_b_uni_grants_bn, alpha_gen, non_grat_adults,
        "Ends real threshold drag on 40-yr arm",
    )
    choice_a_wf = _score_waterfall_row(
        "Sens_ChoiceA", "Choice A: Full 14-Subject Grants (£4.06bn Grants, Capped Non-Priority Fees)",
        choice_ac_ref40, weights, entering_cohort, choice_a_uni_grants_bn, alpha_gen, non_grat_adults,
        "£0.00 domestic TRAC deficit (+£1.29bn extra grant vs Choice B)",
    )
    choice_c_wf = _score_waterfall_row(
        "Sens_ChoiceC", "Choice C: Capped Non-Priority Fees w/o Non-Priority Grants (£2.77bn Grants)",
        choice_ac_ref40, weights, entering_cohort, choice_b_uni_grants_bn, alpha_gen, non_grat_adults,
        f"Leaves -£{choice_a_uni_grants_bn - choice_b_uni_grants_bn:.2f}bn/cohort unpaid domestic TRAC deficit on universities",
    )
    rail2_sens_wf = _score_waterfall_row(
        "Sens_Rail2_750",
        f"Rail 2 Essentials ICR Loan Comparator (£{int(round(rail2_sens_cap_gbp)):,}/yr Cap at {int(round(rail2_takeup * 100))}% Take-Up vs £{int(round(rail2_cap_gbp)):,}/yr Lead)",
        ref_frem_40_rail2_sens, weights, entering_cohort, choice_b_uni_grants_bn, alpha_gen, non_grat_adults,
        "Lower Rail 2 cap; 0.00pp DfE-ONS gap; Option A commuter transport £1,080/yr deduplicated",
    )
    rail2_zero_wf = _score_waterfall_row(
        "Sens_Rail2_Zero",
        "Rail 2 Essentials ICR Loan Excluded (£0/yr — Pure Rent and £1,080 Commuter Transport Base)",
        ref_frem_40_no_rail2, weights, entering_cohort, choice_b_uni_grants_bn, alpha_gen, non_grat_adults,
        "Baseline without optional Rail 2 drawdown; isolates exact marginal Rail 2 D.99 cost",
    )

    sens_3c_rows: List[Dict[str, Any]] = []
    for wf in (spa_wf, r35_wf, awe_wf, choice_a_wf, choice_c_wf, rail2_sens_wf, rail2_zero_wf):
        sens_3c_rows.append(
            {
                "sensitivity_id": wf["layer_id"],
                "sensitivity_case": wf["policy_layer"],
                "mean_debt_gbp": wf["mean_debt_gbp"],
                "rab_pes_frem_pct": wf["rab_pes_frem_pct"],
                "cohort_rab_outlay_bn": wf["cohort_rab_outlay_bn"],
                "direct_uni_grants_bn": wf["direct_uni_teaching_grants_bn"],
                "total_core_subsidy_bn": wf["total_core_he_subsidy_bn"],
                "delta_subsidy_vs_lead_bn": wf["total_core_he_subsidy_bn"] - l3_subsidy_bn,
                "static_non_grat_tax_bill_bn": wf["static_non_grat_tax_bill_bn"],
                "static_non_grat_per_adult_gbp": wf["static_non_grat_per_adult_gbp"],
                "policy_note": wf["trac_deficit_note"],
            }
        )

    # GraT / Non-GraT Tax-Mix Sensitivity rows (42.9% Low / 46.5% Central / 51.2% High Non-GraT share)
    for label_tm, ng_share in [
        ("GraT/Non-GraT Tax-Mix Sensitivity — Low Non-GraT (42.9% Non-GraT / 57.1% GraT)", float(grat_box["non_grat_low"])),
        ("GraT/Non-GraT Tax-Mix Sensitivity — Central (46.5% Non-GraT / 53.5% GraT)", float(grat_box["non_grat_central"])),
        ("GraT/Non-GraT Tax-Mix Sensitivity — High Non-GraT (51.2% Non-GraT / 48.8% GraT)", float(grat_box["non_grat_high"])),
    ]:
        ng_bill = ng_share * l3_subsidy_bn
        sens_3c_rows.append(
            {
                "sensitivity_id": f"Sens_TaxMix_{int(round(ng_share * 1000))}",
                "sensitivity_case": label_tm,
                "mean_debt_gbp": float(l3_row["mean_debt_gbp"]),
                "rab_pes_frem_pct": float(l3_row["rab_pes_frem_pct"]),
                "cohort_rab_outlay_bn": l3_rab_outlay_bn,
                "direct_uni_grants_bn": choice_b_uni_grants_bn,
                "total_core_subsidy_bn": l3_subsidy_bn,
                "delta_subsidy_vs_lead_bn": 0.0,
                "static_non_grat_tax_bill_bn": ng_bill,
                "static_non_grat_per_adult_gbp": (ng_bill * 1e9) / non_grat_adults,
                "policy_note": f"HMRC/LFS tax-incidence sensitivity on Layer 3 subsidy (£{l3_subsidy_bn:.2f}bn)",
            }
        )
    sensitivities_3c_df = pd.DataFrame(sens_3c_rows)

    # --- 11. Fiscal Summary for Active Student Reform Arm (Propagating into Table 1) ---
    active_row = arms_summary_df.loc[arms_summary_df["arm"] == active_arm].iloc[0]

    base_outlay_bn = float(p5_row["annual_cohort_outlay_bn"])
    base_rab_bn = float(p5_row["annual_cohort_rab_pes_frem_bn"])
    ref_outlay_bn = float(active_row["annual_cohort_outlay_bn"])
    ref_rab_pes = float(active_row["rab_pes_frem_budgeting"])
    ref_ons_d99 = float(active_row["ons_d99_transfer_share"])
    ref_cba_stpr = float(active_row["social_cba_npv_gap_stpr_memo"])
    ref_rab_bn = float(active_row["annual_cohort_rab_pes_frem_bn"])
    net_rab_change_bn = ref_rab_bn - base_rab_bn

    # Incremental Choice B Direct University Teaching Grants above Status-Quo OfS SPG (£0.85bn)
    incremental_uni_grants_bn = choice_b_uni_grants_bn - status_quo_spg_bn

    util_grants = compute_student_utilities_and_grants(cfg, pbsa_beds_active=pbsa_beds_active)
    util_grants_steady = compute_student_utilities_and_grants(cfg, pbsa_beds_active=1_020_000.0)

    # --- 10B. Table 3D: Per-Course-Completion-Head Lifetime Funding Decomposition (Layer 3 Choice B) ---
    # Exact 68/32 steady-state SPTSA/Parental tenure mix and 40-week vs 52-week clinical lease rules
    # (Medicine & Dentistry, Nursing & Midwifery, Allied Health Professions receive 52/40 clinical duration).
    # Cohort-weighted mean annual living grant conserves `per_student_living_grant` identically.
    food_care_40wk = float(sf_levers["living_grant_food_care_gbp_yr"])
    clothing_yr = float(sf_levers["living_grant_clothing_gbp_yr"])
    targeted_avg_yr = float(sf_levers["living_grant_targeted_clinical_gbp_yr"])
    starter_pack_gbp = float(util_grants_steady["rail1_starter_pack_voucher_gbp"])

    blended_util_40wk = (
        LIVING_AWAY_SHARE * float(util_grants_steady["t3_pbsa_utility_gbp"])
        + LIVING_HOME_SHARE * float(util_grants_steady["t2_parental_utility_gbp"])
    )
    clinical_cohort_share = sum(
        float(s["share"]) for s in UNIFIED_14_SUBJECTS if str(s["code"]) in CLINICAL_52WK_SUBJECT_CODES
    )
    clinical_extra_food_care = food_care_40wk * (12.0 / 40.0)  # 52-wk vs 40-wk clinical placement uplift
    universal_targeted_yr = max(0.0, targeted_avg_yr - clinical_cohort_share * clinical_extra_food_care)

    t3d_rows: List[Dict[str, Any]] = []
    for _, row_s in subjects_14_df.iterrows():
        code_s = str(row_s["code"])
        is_clin_52wk = code_s in CLINICAL_52WK_SUBJECT_CODES
        dur_s = float(row_s["study_yrs"])
        lease_weeks = 52 if is_clin_52wk else 40

        ann_living_s = food_care_40wk * (52.0 / 40.0 if is_clin_52wk else 1.0) + clothing_yr + universal_targeted_yr
        ann_util_s = blended_util_40wk * (52.0 / 40.0 if is_clin_52wk else 1.0)

        uni_grant_course = float(row_s["choice_b_uni_grant_gbp"]) * dur_s
        living_util_course = (ann_living_s + ann_util_s) * dur_s
        non_repay_grants = uni_grant_course + living_util_course + starter_pack_gbp

        mean_debt_s = float(row_s["blended_mean_debt_gbp"])
        rab_frac_s = float(row_s["rab_pes_frem"])
        loan_writeoff_rab_gbp = mean_debt_s * rab_frac_s
        expected_repaid_gbp = mean_debt_s * (1.0 - rab_frac_s)
        total_funding_gbp = non_repay_grants + loan_writeoff_rab_gbp + expected_repaid_gbp

        t3d_rows.append(
            {
                "code": code_s,
                "subject_group": str(row_s["subject_group"]),
                "funding_tier": str(row_s["funding_tier"]),
                "study_yrs": dur_s,
                "lease_weeks": lease_weeks,
                "direct_uni_grant_course_gbp": uni_grant_course,
                "living_and_utility_course_gbp": living_util_course,
                "starter_pack_gbp": starter_pack_gbp,
                "Non_Repayable_Grants_GBP": non_repay_grants,
                "blended_mean_debt_gbp": mean_debt_s,
                "rab_pes_frem_pct": rab_frac_s * 100.0,
                "Loan_WriteOff_RAB_Subsidy_GBP": loan_writeoff_rab_gbp,
                "Expected_Student_Repaid_GBP": expected_repaid_gbp,
                "Total_Course_Funding_GBP": total_funding_gbp,
                "grants_share_pct": 100.0 * non_repay_grants / max(1e-9, total_funding_gbp),
                "rab_share_pct": 100.0 * loan_writeoff_rab_gbp / max(1e-9, total_funding_gbp),
                "repaid_share_pct": 100.0 * expected_repaid_gbp / max(1e-9, total_funding_gbp),
            }
        )
    course_funding_3d_df = pd.DataFrame(t3d_rows)
    pscbd_grants_utilities_bn = (
        util_grants["net_living_grant_marginal_bn"]
        + util_grants["total_utility_grant_bn"]
        + util_grants["rail1_starter_pack_total_rdel_bn"]
        + incremental_uni_grants_bn
    )

    # ONS National Accounts partitioning uses each loan product's exact ONS D.99 Transfer Share
    # (for floating 2.45% nominal PES-aligned arms, ONS D.99 == DfE FReM RAB identically!)
    base_f4_bn, base_d99_bn = partition_loan_outlay_float(base_outlay_bn, "partitioned", 1.0 - p5_ons_d99)
    ref_f4_bn, ref_d99_bn = partition_loan_outlay_float(ref_outlay_bn, ons_mode, 1.0 - ref_ons_d99)
    net_psni_d99_change_bn = ref_d99_bn - base_d99_bn
    net_sf_psnb_bn = pscbd_grants_utilities_bn + net_psni_d99_change_bn

    # Exact v0.4.1 Rail 1 + Rail 2 living-essentials summary (Option A commuter deduplication audit)
    rail2_mean_inc_gbp = float(np.sum(weights * cohort["rail2_principal_increment"]))
    rail2_gross_lending_bn = rail2_mean_inc_gbp * entering_cohort / 1e9
    rail2_marginal_rab_bn = float(l3_row["cohort_rab_outlay_bn"]) - float(rail2_zero_wf["cohort_rab_outlay_bn"])
    rail2_marginal_f4_bn = rail2_gross_lending_bn - rail2_marginal_rab_bn
    living_essentials_rails: Dict[str, Any] = {
        "rail1_voucher_gbp": util_grants["rail1_starter_pack_voucher_gbp"],
        "rail1_takeup_share": util_grants["rail1_starter_pack_takeup_share"],
        "rail1_admin_rate": util_grants["rail1_starter_pack_admin_rate"],
        "rail1_entering_cohort": entering_cohort,
        "rail1_direct_rdel_bn": util_grants["rail1_starter_pack_direct_rdel_bn"],
        "rail1_admin_rdel_bn": util_grants["rail1_starter_pack_admin_rdel_bn"],
        "rail1_total_rdel_bn": util_grants["rail1_starter_pack_total_rdel_bn"],
        "commuter_deduplication_mode": "Option_A_pure_transport_split",
        "legacy_commuter_combined_annual_gbp": LEGACY_COMMUTER_COMBINED_ANNUAL_GBP,
        "commuter_transport_only_annual_gbp": commuter_transport_gbp,
        "migrated_commuter_equipment_annual_gbp": LEGACY_COMMUTER_COMBINED_ANNUAL_GBP - commuter_transport_gbp,
        "rail2_annual_cap_gbp": rail2_cap_gbp,
        "rail2_takeup_share": rail2_takeup,
        "rail2_sensitivity_cap_gbp": rail2_sens_cap_gbp,
        "rail2_mean_principal_increment_gbp": rail2_mean_inc_gbp,
        "rail2_cohort_gross_lending_bn": rail2_gross_lending_bn,
        "rail2_marginal_d99_rab_bn": rail2_marginal_rab_bn,
        "rail2_marginal_f4_asset_bn": rail2_marginal_f4_bn,
        "rail2_zero_base_mean_debt_gbp": float(rail2_zero_wf["mean_debt_gbp"]),
        "rail2_zero_base_rab_pct": float(rail2_zero_wf["rab_pes_frem_pct"]),
        "rail2_sens_750_mean_debt_gbp": float(rail2_sens_wf["mean_debt_gbp"]),
        "rail2_sens_750_rab_pct": float(rail2_sens_wf["rab_pes_frem_pct"]),
        "rail2_sens_750_rab_outlay_bn": float(rail2_sens_wf["cohort_rab_outlay_bn"]),
        "rail2_sens_750_delta_rab_vs_lead_bn": float(rail2_sens_wf["cohort_rab_outlay_bn"]) - float(l3_row["cohort_rab_outlay_bn"]),
    }

    grat_summary = {k: float(v) for k, v in grat_box.items()}
    t1b_share = float(sim_ctrl.get("option_t1b_slc_eligible_share", 1.00))
    option_t1b_res = compute_option_t1b_transition(
        slc_eligible_share=t1b_share,
        unplaced_y1_y9_k=UNPLACED_Y1_Y9_K,
        rpi_to_2030=rpi_to_2030,
        rpi_from_2030=rpi_from_2030,
        pes_nominal_rate=pes_nom_rate,
    )

    return StudentFinanceResult(
        plan5_baseline=plan5_res,
        plan2_baseline=plan2_res,
        arms=arms_map,
        arms_summary_df=arms_summary_df,
        waterfall_df=waterfall_df,
        deciles_df=deciles_df,
        subjects_14_df=subjects_14_df,
        sensitivities_3c_df=sensitivities_3c_df,
        course_funding_3d_df=course_funding_3d_df,
        subject_reconciliation=subject_reconciliation,
        grat_incidence_summary=grat_summary,
        utilities_and_grants=util_grants,
        n_total_simulated_graduates=total_n,
        plan5_weighted_mean_principal_gbp=p5_mean_p,
        plan5_weighted_rab_ifrs9=p5_rab_pes,
        plan5_ons_d99_transfer_share=p5_ons_d99,
        plan5_full_repayment_share=p5_full_repay,
        plan5_decile1_repayment_share=d1_rep_share,
        plan5_decile1_mean_repayment_gbp=d1_rep_gbp,
        plan2_weighted_mean_principal_gbp=p2_mean_p,
        plan2_weighted_rab_ifrs9=p2_rab_pes,
        plan2_ons_d99_transfer_share=p2_ons_d99,
        layer1_pes_aligned_surviving_full_repayer_rab=l1_surv_full_rab,
        layer3_ref_frem_40_surviving_full_repayer_rab=l3_surv_full_rab,
        pes_nominal_rate_pct=pes_nom_rate * 100.0,
        status_quo_ofs_spg_cohort_bn=status_quo_spg_bn,
        choice_b_uni_grants_cohort_bn=choice_b_uni_grants_bn,
        choice_a_uni_grants_cohort_bn=choice_a_uni_grants_bn,
        incremental_uni_grants_bn=incremental_uni_grants_bn,
        nhs_lsf_student_grants_cohort_bn=nhs_lsf_bn,
        dhsc_clinical_tariffs_cohort_bn=dhsc_tariffs_bn,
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
        option_t1b=option_t1b_res,
        living_essentials_rails=living_essentials_rails,
    )
