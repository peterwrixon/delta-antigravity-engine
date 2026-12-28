"""Cached Student Loans Ready-Reckoner Simulation Engine (Model v0.6.0).

Reuses the EXACT 75,000-borrower, 14-subject, Common Random Numbers (CRN) earnings,
age, and ONS Gompertz-Makeham mortality panel produced by `student_finance.py`
with zero modifications to locked Model v0.6.0 defaults, YAML configs, or tables.

Supports 5 interest rails, 4 repayment schedules, 3 write-off terms, 2 threshold
indexations, 4 borrowing structures, and Rail 2 essentials-loan cap sensitivities,
plus the fixed Live Plan 2 statutory comparator anchor.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

import numpy as np

from delta_engine.schemas import DeltaConfigBundle
from delta_engine.student_finance import (
    CLINICAL_52WK_SUBJECT_CODES,
    COMMUTER_TRANSPORT_ONLY_ANNUAL_GBP,
    LIVING_AWAY_SHARE,
    LIVING_HOME_SHARE,
    UNIFIED_14_SUBJECTS,
    _dfe_frem_rab_from_pes_pv,
    _generate_unified_14_subject_cohort,
    _indicative_nominal_rpi_schedule,
    _plan2_tapered_nominal_interest,
    _weighted_rab,
    compute_student_utilities_and_grants,
)

INTEREST_RAILS: Tuple[str, ...] = (
    "zero_nominal",
    "cpi_200",
    "pes_245",
    "plan5_rpi",
    "boe_base_400",
)
REPAYMENT_SCHEDULES: Tuple[str, ...] = (
    "flat_8",
    "flat_9",
    "flat_10",
    "prog_6_12",
)
WRITE_OFF_TERMS: Tuple[str, ...] = (
    "35",
    "40",
    "spa_68",
)
THRESHOLD_INDEXATIONS: Tuple[str, ...] = (
    "rpi",
    "awe_real_12",
)
BORROWING_STRUCTURES: Tuple[str, ...] = (
    "plan5_private",
    "spts_cap_fee",
    "spts_net_trac",
    "spts_capped_non_priority",
)
RAIL2_CAPS: Tuple[int, ...] = (1000, 750, 0)

HIGHER_RATE_BASE_THRESHOLD_GBP: float = 50_270.0


@dataclass(frozen=True)
class ReadyReckonerParams:
    """Single policy configuration evaluated on the cached 75,000-borrower CRN panel."""

    interest_rail: str = "pes_245"
    repayment_schedule: str = "flat_9"
    write_off_term: str = "40"
    threshold_indexation: str = "rpi"
    borrowing_structure: str = "spts_net_trac"
    rail2_cap: int = 1000


def scenario_key(params: ReadyReckonerParams) -> str:
    """Canonical deterministic key shared across macro and subject JSON matrices."""
    return (
        f"{params.interest_rail}|{params.repayment_schedule}|{params.write_off_term}|"
        f"{params.threshold_indexation}|{params.borrowing_structure}|{params.rail2_cap}"
    )


def _rfloat(val: float, ndigits: int) -> float:
    rounded = round(float(val), ndigits)
    return 0.0 if rounded == 0.0 else rounded


def _rint(val: float) -> int:
    return int(round(float(val)))


def build_ready_reckoner_cohort_cache(cfg: DeltaConfigBundle) -> Dict[str, Any]:
    """Generate and pre-index the exact Model v0.6.0 75,000-borrower CRN panel once."""
    sf_base = cfg.baselines["student_finance_baseline"]
    sf_levers = cfg.scenarios["student_finance_levers"]
    sim_ctrl = cfg.scenarios["simulation_controls"]
    grat_box = sf_base["grat_incidence_box"]

    total_n = int(sim_ctrl.get("n_total_graduates", 75_000))
    working_years = int(sf_base["cohort_simulation_years"]["value"])  # 43
    spa_horizon_years = 58
    real_awe = float(cfg.baselines["macro_and_rates"]["real_awe_growth"]["value"])  # 0.012
    entering_cohort = int(sf_base["annual_entering_ug_cohort"]["value"])  # 450,000
    spa_cap_age = int(sf_levers.get("spa_at_entry_cap_age", 68))
    spa_min_term = int(sf_levers.get("spa_min_repayment_term_years", 10))

    alpha_gen = float(grat_box["alpha_gen_grat_central"])  # 0.535
    non_grat_share = 1.0 - alpha_gen  # 0.465
    non_grat_adults = float(grat_box["uk_non_grat_adults_count"])  # 36,500,000

    status_quo_spg_bn = float(sf_base["ofs_spg_status_quo_cohort_bn"]["value"])  # 0.85
    england_ni_trac_deficit_bn = -float(sf_base["england_ni_trac_domestic_deficit_bn"]["value"])  # -1.67
    choice_b_uni_grants_bn = (
        sum(
            float(s["share"]) * float(entering_cohort) * float(s["study_yrs"]) * float(s["choice_b_uni_grant_gbp"])
            for s in UNIFIED_14_SUBJECTS
        )
        / 1e9
    )
    choice_a_uni_grants_bn = (
        sum(
            float(s["share"]) * float(entering_cohort) * float(s["study_yrs"]) * float(s["choice_a_uni_grant_gbp"])
            for s in UNIFIED_14_SUBJECTS
        )
        / 1e9
    )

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
    weights = cohort["weights"]
    subject_idx = cohort["subject_idx"]
    srdd_ages = cohort["srdd_ages"]
    death_years = cohort["death_years"]

    p_shift = float(sf_levers["student_principal_shift_gbp"])
    principals_by_structure: Dict[Tuple[str, int], np.ndarray] = {
        ("plan5_private", 1000): np.maximum(5_000.0, cohort["plan5_principals"] + p_shift),
        ("spts_cap_fee", 1000): np.maximum(5_000.0, cohort["layer1_pbsa_principals"] + p_shift),
        ("spts_net_trac", 1000): np.maximum(5_000.0, cohort["layer2_choice_b_principals"] + p_shift),
        ("spts_net_trac", 750): np.maximum(5_000.0, cohort["layer2_choice_b_rail2_sens_principals"] + p_shift),
        ("spts_net_trac", 0): np.maximum(5_000.0, cohort["layer2_choice_b_no_rail2_principals"] + p_shift),
        ("spts_capped_non_priority", 1000): np.maximum(5_000.0, cohort["choice_a_principals"] + p_shift),
    }
    plan2_principals = np.maximum(5_000.0, cohort["plan2_principals"] + p_shift)

    # Nominal inflation & PES (2025) 09 schedules (length 58)
    years_58 = np.arange(1, spa_horizon_years + 1, dtype=np.float64)
    rpi_to_2030 = float(sf_base["indicative_nominal_rpi_to_feb_2030"]["value"])
    rpi_from_2030 = float(sf_base["indicative_nominal_rpi_from_feb_2030"]["value"])
    pes_nom_rate = float(cfg.valuation_rates.pes_frem_nominal_rate)  # 0.0245
    p5_spread = float(sf_base["plan5_real_interest_rate"]["value"])  # 0.00

    rpi_nom_58, price_idx_58 = _indicative_nominal_rpi_schedule(
        spa_horizon_years, rpi_to_feb_2030=rpi_to_2030, rpi_from_feb_2030=rpi_from_2030, switch_after_year=4
    )
    inv_price_idx_58 = 1.0 / price_idx_58
    disc_pes_nom_58 = (1.0 + pes_nom_rate) ** (-years_58)
    earnings_nom_58 = cohort["earnings"] * price_idx_58.reshape(1, -1)

    # Precompute the 5 interest rails & corresponding ONS contractual discount curves
    rail_nominal_rates: Dict[str, np.ndarray] = {
        "zero_nominal": np.zeros(spa_horizon_years, dtype=np.float64),
        "cpi_200": np.full(spa_horizon_years, 0.0200, dtype=np.float64),
        "pes_245": np.full(spa_horizon_years, pes_nom_rate, dtype=np.float64),
        "plan5_rpi": rpi_nom_58 + p5_spread,
        "boe_base_400": np.full(spa_horizon_years, 0.0400, dtype=np.float64),
    }
    rail_ons_disc: Dict[str, np.ndarray] = {
        k: np.cumprod(1.0 / (1.0 + arr)) for k, arr in rail_nominal_rates.items()
    }

    # Precompute SPA write-off terms (max = 47 years)
    spa_writeoff_terms = np.maximum(spa_min_term, spa_cap_age - srdd_ages).astype(np.int32)
    max_eff_horizon = max(40, int(np.max(spa_writeoff_terms)))

    # Precompute scheduled annual PAYE matrices (75,000, max_eff_horizon) for 4 schedules x 2 indexations
    base_thresh = float(sf_levers["reformed_icr_threshold_2026_gbp"])  # 25,000
    earnings_nom_h = np.ascontiguousarray(earnings_nom_58[:, :max_eff_horizon], dtype=np.float64)
    idx_factors: Dict[str, np.ndarray] = {
        "rpi": price_idx_58[:max_eff_horizon],
        "awe_real_12": price_idx_58[:max_eff_horizon] * ((1.0 + real_awe) ** (years_58[:max_eff_horizon] - 1.0)),
    }
    sched_paye_by_key: Dict[Tuple[str, str], np.ndarray] = {}
    for ti_key, factor in idx_factors.items():
        low_t = (base_thresh * factor).reshape(1, -1)
        high_t = (HIGHER_RATE_BASE_THRESHOLD_GBP * factor).reshape(1, -1)
        excess_low = np.maximum(0.0, earnings_nom_h - low_t)
        excess_mid = np.clip(earnings_nom_h - low_t, 0.0, high_t - low_t)
        excess_high = np.maximum(0.0, earnings_nom_h - high_t)
        sched_paye_by_key[("flat_8", ti_key)] = np.ascontiguousarray(0.08 * excess_low)
        sched_paye_by_key[("flat_9", ti_key)] = np.ascontiguousarray(0.09 * excess_low)
        sched_paye_by_key[("flat_10", ti_key)] = np.ascontiguousarray(0.10 * excess_low)
        sched_paye_by_key[("prog_6_12", ti_key)] = np.ascontiguousarray(0.06 * excess_mid + 0.12 * excess_high)

    # Precompute decile slices (exact Table 3A sorting on 43-yr real lifetime earnings)
    lifetime_earn_43 = np.sum(earnings_real_43, axis=1)
    order = np.argsort(lifetime_earn_43)
    cum_w = np.cumsum(weights[order])
    decile_bins = np.clip(np.floor(cum_w * 10.0).astype(int) + 1, 1, 10)
    decile_indices: List[np.ndarray] = []
    decile_weights: List[np.ndarray] = []
    decile_mean_43yr_earnings_gbp: List[int] = []
    for d in range(1, 11):
        idx_d = order[decile_bins == d]
        w_d = weights[idx_d]
        w_d = w_d / np.sum(w_d)
        decile_indices.append(idx_d)
        decile_weights.append(w_d)
        decile_mean_43yr_earnings_gbp.append(_rint(np.sum(w_d * lifetime_earn_43[idx_d])))

    # Precompute 14-subject masks & normalised weights
    subject_indices: List[np.ndarray] = []
    subject_weights: List[np.ndarray] = []
    for s_idx in range(len(UNIFIED_14_SUBJECTS)):
        idx_s = np.flatnonzero(subject_idx == s_idx)
        w_s = weights[idx_s]
        subject_indices.append(idx_s)
        subject_weights.append(w_s / np.sum(w_s))

    # Precompute Table 3D steady-state non-repayable living, utility & Rail 1 Starter Pack grants per subject
    util_grants_steady = compute_student_utilities_and_grants(cfg, pbsa_beds_active=1_020_000.0)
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
    clinical_extra_food_care = food_care_40wk * (12.0 / 40.0)
    universal_targeted_yr = max(0.0, targeted_avg_yr - clinical_cohort_share * clinical_extra_food_care)

    spts_living_util_starter_by_subj: List[float] = []
    lead_uni_grant_course_by_subj: List[float] = []
    full_uni_grant_course_by_subj: List[float] = []
    status_quo_uni_grant_course_by_subj: List[float] = []
    weighted_ofs_spg_yr = float(sf_base["ofs_spg_status_quo_weighted_gbp_fte"]["value"])  # £599/FTE/yr

    for spec in UNIFIED_14_SUBJECTS:
        code_s = str(spec["code"])
        dur_s = float(spec["study_yrs"])
        is_clin = code_s in CLINICAL_52WK_SUBJECT_CODES
        ann_living = food_care_40wk * (52.0 / 40.0 if is_clin else 1.0) + clothing_yr + universal_targeted_yr
        ann_util = blended_util_40wk * (52.0 / 40.0 if is_clin else 1.0)
        spts_living_util_starter_by_subj.append((ann_living + ann_util) * dur_s + starter_pack_gbp)
        lead_uni_grant_course_by_subj.append(float(spec["choice_b_uni_grant_gbp"]) * dur_s)
        full_uni_grant_course_by_subj.append(float(spec["choice_a_uni_grant_gbp"]) * dur_s)
        status_quo_uni_grant_course_by_subj.append(weighted_ofs_spg_yr * dur_s)

    # Cohort-level Direct Uni Grants & TRAC deficit by borrowing structure
    structure_grants_bn: Dict[str, float] = {
        "plan5_private": status_quo_spg_bn,
        "spts_cap_fee": status_quo_spg_bn,
        "spts_net_trac": choice_b_uni_grants_bn,
        "spts_capped_non_priority": choice_a_uni_grants_bn,  # Full 14-subject grant default; metadata also provides Capped-Only £2.77bn / -£1.29bn
    }
    structure_trac_deficit_bn: Dict[str, float] = {
        "plan5_private": england_ni_trac_deficit_bn,
        "spts_cap_fee": england_ni_trac_deficit_bn,
        "spts_net_trac": 0.0,
        "spts_capped_non_priority": 0.0,
    }

    # Precompute Plan 2 statutory anchor matrices (30-year term, frozen to April 2030, 6.00% nom cap)
    p2_wo_yrs = int(sf_base["plan2_writeoff_years"]["value"])  # 30
    p2_freeze_yrs = int(sf_base["plan2_nominal_freeze_years"]["value"])  # 4
    p2_idx = np.ones(p2_wo_yrs, dtype=np.float64)
    for t in range(p2_freeze_yrs, p2_wo_yrs):
        p2_idx[t] = p2_idx[t - 1] * (1.0 + rpi_nom_58[t])
    p2_lower = float(sf_base["plan2_threshold_2026_gbp"]["value"]) * p2_idx
    p2_upper = float(sf_base["plan2_upper_interest_threshold_gbp"]["value"]) * p2_idx
    p2_int_mat = _plan2_tapered_nominal_interest(
        earnings_nom=earnings_nom_58[:, :p2_wo_yrs],
        lower_thresholds_nom=p2_lower,
        upper_thresholds_nom=p2_upper,
        indicative_rpi_nom=rpi_nom_58[:p2_wo_yrs],
        spread_min=float(sf_base["plan2_real_interest_min"]["value"]),
        spread_max=float(sf_base["plan2_real_interest_max"]["value"]),
        nominal_cap=float(sf_base["plan2_nominal_interest_cap"]["value"]),
    )
    p2_ons_disc_mat = np.cumprod(1.0 / (1.0 + p2_int_mat), axis=1)
    p2_sched_paye = np.ascontiguousarray(
        float(sf_base["icr_marginal_rate"]["value"])
        * np.maximum(0.0, earnings_nom_58[:, :p2_wo_yrs] - p2_lower.reshape(1, -1))
    )

    return {
        "total_n": total_n,
        "entering_cohort": entering_cohort,
        "real_awe": real_awe,
        "alpha_gen": alpha_gen,
        "non_grat_share": non_grat_share,
        "non_grat_adults": non_grat_adults,
        "status_quo_spg_bn": status_quo_spg_bn,
        "choice_b_uni_grants_bn": choice_b_uni_grants_bn,
        "choice_a_uni_grants_bn": choice_a_uni_grants_bn,
        "england_ni_trac_deficit_bn": england_ni_trac_deficit_bn,
        "weights": weights,
        "death_years": death_years,
        "spa_writeoff_terms": spa_writeoff_terms,
        "max_eff_horizon": max_eff_horizon,
        "principals_by_structure": principals_by_structure,
        "plan2_principals": plan2_principals,
        "pes_nom_rate": pes_nom_rate,
        "rpi_nom_58": rpi_nom_58,
        "price_idx_58": price_idx_58,
        "inv_price_idx_58": inv_price_idx_58,
        "disc_pes_nom_58": disc_pes_nom_58,
        "rail_nominal_rates": rail_nominal_rates,
        "rail_ons_disc": rail_ons_disc,
        "sched_paye_by_key": sched_paye_by_key,
        "decile_indices": decile_indices,
        "decile_weights": decile_weights,
        "decile_mean_43yr_earnings_gbp": decile_mean_43yr_earnings_gbp,
        "subject_indices": subject_indices,
        "subject_weights": subject_weights,
        "spts_living_util_starter_by_subj": spts_living_util_starter_by_subj,
        "lead_uni_grant_course_by_subj": lead_uni_grant_course_by_subj,
        "full_uni_grant_course_by_subj": full_uni_grant_course_by_subj,
        "status_quo_uni_grant_course_by_subj": status_quo_uni_grant_course_by_subj,
        "structure_grants_bn": structure_grants_bn,
        "structure_trac_deficit_bn": structure_trac_deficit_bn,
        "p2_wo_yrs": p2_wo_yrs,
        "p2_int_mat": p2_int_mat,
        "p2_ons_disc_mat": p2_ons_disc_mat,
        "p2_sched_paye": p2_sched_paye,
        "util_grants_steady": util_grants_steady,
        "grat_box": {k: float(v) for k, v in grat_box.items()},
        "sf_base": sf_base,
    }


def _aggregate_scenario_outputs(
    cohort_cache: Dict[str, Any],
    principals: np.ndarray,
    pv_pes: np.ndarray,
    pv_ons: np.ndarray,
    pv_real_2026: np.ndarray,
    wo_total: np.ndarray,
    cleared_year: np.ndarray,
    direct_uni_grants_bn: float,
    unpaid_trac_deficit_bn: float,
    uni_grant_course_by_subj: List[float],
    living_util_starter_by_subj: List[float],
) -> Tuple[Dict[str, Any], List[List[float | int]]]:
    """Compute exact macro KPIs, 10-decile vectors, and 14-subject rows from 1D accumulators."""
    weights: np.ndarray = cohort_cache["weights"]
    entering_cohort: int = cohort_cache["entering_cohort"]
    alpha_gen: float = cohort_cache["alpha_gen"]
    non_grat_share: float = cohort_cache["non_grat_share"]
    non_grat_adults: float = cohort_cache["non_grat_adults"]

    wo_flag = (wo_total > 1.0).astype(np.float64)
    mean_debt = float(np.sum(weights * principals))
    rab_dfe = _dfe_frem_rab_from_pes_pv(principals, pv_pes, weights)
    ons_d99 = _weighted_rab(principals, pv_ons, weights)
    dfe_ons_gap_pp = (ons_d99 - rab_dfe) * 100.0
    wo_share = float(np.sum(weights * wo_flag))
    full_repay = 1.0 - wo_share

    # Surviving full-repayer PES FReM RAB
    full_mask = wo_flag < 0.5
    if np.any(full_mask):
        w_f = weights[full_mask]
        w_f = w_f / np.sum(w_f)
        surv_full_rab = _weighted_rab(principals[full_mask], pv_pes[full_mask], w_f)
    else:
        surv_full_rab = 0.0

    paid_mask = ~np.isnan(cleared_year)
    if np.any(paid_mask):
        w_p = weights[paid_mask]
        mean_repay_yrs = float(np.sum(w_p * cleared_year[paid_mask]) / np.sum(w_p))
    else:
        mean_repay_yrs = 0.0

    loan_outlay_bn = mean_debt * entering_cohort / 1e9
    rab_outlay_bn = loan_outlay_bn * rab_dfe
    direct_grad_pv_repay_bn = loan_outlay_bn - rab_outlay_bn
    total_core_subsidy_bn = rab_outlay_bn + direct_uni_grants_bn
    total_core_resource_bn = loan_outlay_bn + direct_uni_grants_bn

    grad_funded_bn = direct_grad_pv_repay_bn + alpha_gen * total_core_subsidy_bn
    grad_funded_share_pct = 100.0 * grad_funded_bn / max(1e-9, total_core_resource_bn)
    non_grat_bill_bn = non_grat_share * total_core_subsidy_bn
    non_grat_per_adult_gbp = (non_grat_bill_bn * 1e9) / non_grat_adults

    # 10-Decile Distributional Vector
    decile_rab_pct: List[float] = []
    decile_mean_repaid_gbp: List[int] = []
    decile_full_repay_pct: List[float] = []
    for idx_d, w_d in zip(cohort_cache["decile_indices"], cohort_cache["decile_weights"]):
        rab_d = _weighted_rab(principals[idx_d], pv_pes[idx_d], w_d)
        rep_d = float(np.sum(w_d * pv_real_2026[idx_d]))
        full_d = 1.0 - float(np.sum(w_d * wo_flag[idx_d]))
        decile_rab_pct.append(_rfloat(rab_d * 100.0, 1))
        decile_mean_repaid_gbp.append(_rint(rep_d))
        decile_full_repay_pct.append(_rfloat(full_d * 100.0, 1))

    macro_entry: Dict[str, Any] = {
        "mean_debt_gbp": _rint(mean_debt),
        "dfe_frem_rab_pct": _rfloat(rab_dfe * 100.0, 2),
        "ons_d99_pct": _rfloat(ons_d99 * 100.0, 2),
        "dfe_ons_gap_pp": _rfloat(dfe_ons_gap_pp, 2),
        "full_repay_pct": _rfloat(full_repay * 100.0, 1),
        "cohort_rab_outlay_bn": _rfloat(rab_outlay_bn, 3),
        "direct_uni_grants_bn": _rfloat(direct_uni_grants_bn, 3),
        "total_core_he_subsidy_bn": _rfloat(total_core_subsidy_bn, 3),
        "unpaid_trac_deficit_bn": _rfloat(unpaid_trac_deficit_bn, 2),
        "graduate_funded_share_pct": _rfloat(grad_funded_share_pct, 1),
        "non_grat_bill_central_bn": _rfloat(non_grat_bill_bn, 3),
        "non_grat_per_adult_central_gbp": _rint(non_grat_per_adult_gbp),
        "surviving_full_repayer_rab_pct": _rfloat(surv_full_rab * 100.0, 2),
        "mean_repayment_years_full_repayers": _rfloat(mean_repay_yrs, 1),
        "decile_rab_pct": decile_rab_pct,
        "decile_mean_lifetime_repaid_gbp": decile_mean_repaid_gbp,
        "decile_full_repay_pct": decile_full_repay_pct,
    }

    # 14-Subject Matrix (compact positional rows matching columns header in subject JSON)
    subject_rows: List[List[float | int]] = []
    for s_idx, spec in enumerate(UNIFIED_14_SUBJECTS):
        idx_s = cohort_cache["subject_indices"][s_idx]
        w_s = cohort_cache["subject_weights"][s_idx]
        p_s = principals[idx_s]
        mean_debt_s = float(np.sum(w_s * p_s))
        rab_s = _weighted_rab(p_s, pv_pes[idx_s], w_s)
        wo_s = float(np.sum(w_s * wo_flag[idx_s]))

        direct_uni_grant_course = float(uni_grant_course_by_subj[s_idx])
        living_util_starter = float(living_util_starter_by_subj[s_idx])
        rab_sub_gbp = mean_debt_s * rab_s
        exp_repaid_gbp = mean_debt_s * (1.0 - rab_s)
        total_funding_gbp = direct_uni_grant_course + living_util_starter + rab_sub_gbp + exp_repaid_gbp

        exact_ent_s = float(spec["share"]) * float(entering_cohort)
        cohort_lending_m = exact_ent_s * mean_debt_s / 1e6
        cohort_rab_m = cohort_lending_m * rab_s
        cohort_uni_grant_m = exact_ent_s * direct_uni_grant_course / 1e6

        subject_rows.append(
            [
                _rint(mean_debt_s),
                _rfloat(rab_s * 100.0, 1),
                _rfloat(wo_s * 100.0, 1),
                _rint(direct_uni_grant_course),
                _rint(living_util_starter),
                _rint(rab_sub_gbp),
                _rint(exp_repaid_gbp),
                _rint(total_funding_gbp),
                _rfloat(cohort_rab_m + cohort_uni_grant_m, 1),
            ]
        )

    return macro_entry, subject_rows


def simulate_ready_reckoner_scenario(
    cohort_cache: Dict[str, Any],
    params: ReadyReckonerParams,
) -> Tuple[Dict[str, Any], List[List[float | int]]]:
    """Run one cached 75,000-borrower CRN scenario with exact icr_core.py step parity."""
    principals: np.ndarray = cohort_cache["principals_by_structure"][
        (params.borrowing_structure, params.rail2_cap)
    ]
    death_years: np.ndarray = cohort_cache["death_years"]
    nom_rates: np.ndarray = cohort_cache["rail_nominal_rates"][params.interest_rail]
    disc_pes: np.ndarray = cohort_cache["disc_pes_nom_58"]
    disc_ons: np.ndarray = cohort_cache["rail_ons_disc"][params.interest_rail]
    inv_pidx: np.ndarray = cohort_cache["inv_price_idx_58"]
    sched_paye: np.ndarray = cohort_cache["sched_paye_by_key"][
        (params.repayment_schedule, params.threshold_indexation)
    ]

    if params.write_off_term == "35":
        eff_horizon = 35
        writeoff_vec = np.full(len(principals), 35, dtype=np.int32)
    elif params.write_off_term == "40":
        eff_horizon = 40
        writeoff_vec = np.full(len(principals), 40, dtype=np.int32)
    elif params.write_off_term == "spa_68":
        writeoff_vec = cohort_cache["spa_writeoff_terms"]
        eff_horizon = int(np.max(writeoff_vec))
    else:
        raise ValueError(f"Unsupported write_off_term: {params.write_off_term!r}")

    n = len(principals)
    bal = principals.copy()
    alive = np.ones(n, dtype=bool)
    cleared_year = np.full(n, np.nan, dtype=np.float64)
    wo_total = np.zeros(n, dtype=np.float64)
    pv_pes = np.zeros(n, dtype=np.float64)
    pv_ons = np.zeros(n, dtype=np.float64)
    pv_real = np.zeros(n, dtype=np.float64)

    for t in range(eff_horizon):
        year_num = t + 1
        active = alive & (bal > 1e-6)
        bal = np.where(active, bal * (1.0 + nom_rates[t]), bal)
        paid = np.where(active, np.minimum(bal, sched_paye[:, t]), 0.0)
        bal = np.maximum(0.0, bal - paid)

        pv_pes += paid * disc_pes[t]
        pv_ons += paid * disc_ons[t]
        pv_real += paid * inv_pidx[t]

        dying = alive & (death_years == year_num)
        wo_t = np.zeros(n, dtype=np.float64)
        if np.any(dying):
            wo_t = np.where(dying & (bal > 1e-6), bal, 0.0)
            bal = np.where(dying, 0.0, bal)
            alive = alive & (~dying)

        just_cleared = np.isnan(cleared_year) & (bal <= 1e-6) & (wo_t <= 1e-6)
        cleared_year = np.where(just_cleared, float(year_num), cleared_year)

        hitting_wo = alive & (bal > 1e-6) & (year_num == writeoff_vec)
        if np.any(hitting_wo):
            wo_total += wo_t + np.where(hitting_wo, bal, 0.0)
            bal = np.where(hitting_wo, 0.0, bal)
        else:
            wo_total += wo_t

    if params.borrowing_structure == "spts_net_trac":
        uni_grant_course = cohort_cache["lead_uni_grant_course_by_subj"]
        liv_util_starter = cohort_cache["spts_living_util_starter_by_subj"]
    elif params.borrowing_structure == "spts_capped_non_priority":
        uni_grant_course = cohort_cache["full_uni_grant_course_by_subj"]
        liv_util_starter = cohort_cache["spts_living_util_starter_by_subj"]
    elif params.borrowing_structure == "spts_cap_fee":
        uni_grant_course = cohort_cache["status_quo_uni_grant_course_by_subj"]
        liv_util_starter = cohort_cache["spts_living_util_starter_by_subj"]
    else:  # plan5_private
        uni_grant_course = cohort_cache["status_quo_uni_grant_course_by_subj"]
        liv_util_starter = [0.0] * len(UNIFIED_14_SUBJECTS)

    return _aggregate_scenario_outputs(
        cohort_cache=cohort_cache,
        principals=principals,
        pv_pes=pv_pes,
        pv_ons=pv_ons,
        pv_real_2026=pv_real,
        wo_total=wo_total,
        cleared_year=cleared_year,
        direct_uni_grants_bn=cohort_cache["structure_grants_bn"][params.borrowing_structure],
        unpaid_trac_deficit_bn=cohort_cache["structure_trac_deficit_bn"][params.borrowing_structure],
        uni_grant_course_by_subj=uni_grant_course,
        living_util_starter_by_subj=liv_util_starter,
    )


def simulate_live_plan2_anchor(
    cohort_cache: Dict[str, Any],
) -> Tuple[Dict[str, Any], List[List[float | int]]]:
    """Run the fixed statutory Live Plan 2 comparator (30-yr, frozen to Apr 2030, 6.00% cap)."""
    principals: np.ndarray = cohort_cache["plan2_principals"]
    death_years: np.ndarray = cohort_cache["death_years"]
    p2_wo_yrs: int = cohort_cache["p2_wo_yrs"]
    int_mat: np.ndarray = cohort_cache["p2_int_mat"]
    ons_disc_mat: np.ndarray = cohort_cache["p2_ons_disc_mat"]
    sched_paye: np.ndarray = cohort_cache["p2_sched_paye"]
    disc_pes: np.ndarray = cohort_cache["disc_pes_nom_58"]
    inv_pidx: np.ndarray = cohort_cache["inv_price_idx_58"]

    n = len(principals)
    bal = principals.copy()
    alive = np.ones(n, dtype=bool)
    cleared_year = np.full(n, np.nan, dtype=np.float64)
    wo_total = np.zeros(n, dtype=np.float64)
    pv_pes = np.zeros(n, dtype=np.float64)
    pv_ons = np.zeros(n, dtype=np.float64)
    pv_real = np.zeros(n, dtype=np.float64)

    for t in range(p2_wo_yrs):
        year_num = t + 1
        active = alive & (bal > 1e-6)
        bal = np.where(active, bal * (1.0 + int_mat[:, t]), bal)
        paid = np.where(active, np.minimum(bal, sched_paye[:, t]), 0.0)
        bal = np.maximum(0.0, bal - paid)

        pv_pes += paid * disc_pes[t]
        pv_ons += paid * ons_disc_mat[:, t]
        pv_real += paid * inv_pidx[t]

        dying = alive & (death_years == year_num)
        wo_t = np.zeros(n, dtype=np.float64)
        if np.any(dying):
            wo_t = np.where(dying & (bal > 1e-6), bal, 0.0)
            bal = np.where(dying, 0.0, bal)
            alive = alive & (~dying)

        just_cleared = np.isnan(cleared_year) & (bal <= 1e-6) & (wo_t <= 1e-6)
        cleared_year = np.where(just_cleared, float(year_num), cleared_year)

        if year_num == p2_wo_yrs:
            hitting_wo = alive & (bal > 1e-6)
            wo_total += wo_t + np.where(hitting_wo, bal, 0.0)
            bal = np.where(hitting_wo, 0.0, bal)
        else:
            wo_total += wo_t

    return _aggregate_scenario_outputs(
        cohort_cache=cohort_cache,
        principals=principals,
        pv_pes=pv_pes,
        pv_ons=pv_ons,
        pv_real_2026=pv_real,
        wo_total=wo_total,
        cleared_year=cleared_year,
        direct_uni_grants_bn=cohort_cache["status_quo_spg_bn"],
        unpaid_trac_deficit_bn=cohort_cache["england_ni_trac_deficit_bn"],
        uni_grant_course_by_subj=cohort_cache["status_quo_uni_grant_course_by_subj"],
        living_util_starter_by_subj=[0.0] * len(UNIFIED_14_SUBJECTS),
    )
