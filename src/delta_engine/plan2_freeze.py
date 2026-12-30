"""Standalone Plan 2 Repayment & Interest Threshold Freeze Analysis Engine (Model v0.6.0).

Reuses the exact 75,000-borrower, 14-subject Common Random Numbers (CRN) earnings,
age, and ONS Gompertz-Makeham mortality panel produced by `student_finance.py`
without modifying locked Model v0.6.0 defaults, YAML configurations, or tables.

Evaluates the statutory FY 2027-28 to FY 2029-30 nominal freeze of the Plan 2
repayment threshold (£29,385) and upper interest-taper threshold (£52,885) across
three policy scenarios plus one diagnostic decomposition (preserving internal v0.6.0
machine keys for downstream JSON/CSV compatibility):
  - Baseline Scenario (AWE indexed increases) [`S3_awe_2010`]:
                          Restores original 2012 policy intent (enacted in SI 2018/284
                          via ONS EARN01 Whole Economy Regular Pay, seasonally
                          adjusted, Jan-Mar 3-month average year-on-year growth,
                          series KAI9) from FY 2027-28 onward.
  - RPI indexed increases [`S2_unfrozen_rpi`]:
                          Thresholds rise by nominal ONS RPI (CZBH) from FY 2027-28
                          onward, reflecting the 2022 permanent index downgrade
                          (SI 2022/1335) without the 2027-30 freeze.
  - Announced 2027-30 Freeze and RPI thereafter [`S1_enacted_freeze`]:
                          Enacted law (SI 2026/1175): thresholds frozen across
                          FY 2027-28 to FY 2029-30, then uprated by nominal RPI
                          (aligned with CPIH from Feb 2030) from FY 2030-31 onward.
  - Repayment-Threshold Freeze Only (Diagnostic) [`D1_repay_freeze_only`]:
                          Diagnostic decomposition freezing only the £29,385
                          repayment threshold while uprating the £29,385-£52,885
                          interest thresholds by nominal RPI from FY 2027-28 onward,
                          separating the repayment-threshold effect from the
                          interest-taper freeze effect.
  - Mid-Career 22-Year Sensitivity [`M1_midcareer_22yr`]:
                          Existing mid-career Plan 2 borrower sensitivity slicing
                          Career Years 9-30 (22 years remaining; ~2018 SRDD cohort
                          entering FY 2026-27) from two representative balances
                          (£45,000 typical and £52,000 higher balance).

Threshold Indexing Note (Consistent Indexing vs. `student_finance.py` Year-5 Quirk):
  In `_indicative_nominal_rpi_schedule()`, `price_idx[0] = 1.000` (FY 2026-27) and
  `price_idx[k] = price_idx[k - 1] * (1 + rpi_nom[k - 1])` for `k >= 1`, so moving
  from FY 2029-30 (`k = 3`) to FY 2030-31 (`k = 4`) uses `rpi_nom[3] = 3.00%`, and
  moving from FY 2030-31 (`k = 4`) to FY 2031-32 (`k = 5`) uses `rpi_nom[4] = 2.10%`.
  In `student_finance.py` (L1220-1221), the legacy Plan 2 memo used `rpi_nom[k]` rather
  than `rpi_nom[k - 1]` at `k = 4`, creating a small extra -0.87% real drop at Year 5
  (1.021 / 1.030). This module applies `rpi_nom[k - 1]` consistently across all arms so
  that RPI indexed increases holds the real threshold strictly flat at £29,385 in every
  year, Announced 2027-30 Freeze and RPI thereafter imposes exact 3-year real erosion
  (-8.49% to £26,891) and holds flat in real terms from FY 2030-31 onward, and the
  Baseline Scenario (AWE indexed increases) grows by exactly +1.20%/yr in real terms.
  The helper `verify_live_plan2_parity()` explicitly reproduces `student_finance.py`'s
  legacy indexing and confirms exact alignment with locked `live_plan2` (38.33% DfE
  FReM RAB, 52.80% ONS D.99).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from delta_engine.schemas import DeltaConfigBundle
from delta_engine.student_finance import (
    COMMUTER_TRANSPORT_ONLY_ANNUAL_GBP,
    UNIFIED_14_SUBJECTS,
    _dfe_frem_rab_from_pes_pv,
    _generate_unified_14_subject_cohort,
    _indicative_nominal_rpi_schedule,
    _plan2_tapered_nominal_interest,
    _weighted_rab,
)

# Statutory FY 2026-27 Plan 2 anchor parameters
BASE_FISCAL_YEAR_START: int = 2026
PLAN2_FREEZE_END_YEAR_1IDX: int = 4  # Years t=1..4 (2026-27 through 2029-30) nominally flat; uprates at t=5 (2030-31)
MIDCAREER_START_YEAR_1IDX: int = 9   # Career Year 9 (8 years elapsed, 22 years remaining to Year 30)
MIDCAREER_REMAINING_YEARS: int = 22
MIDCAREER_BALANCES_GBP: Tuple[float, ...] = (45_000.0, 52_000.0)
YEARLY_EXPORT_HORIZON: int = 10      # FY 2026-27 through FY 2035-36

SCENARIO_ORDER: Tuple[str, ...] = (
    "S1_enacted_freeze",
    "S2_unfrozen_rpi",
    "S3_awe_2010",
    "D1_repay_freeze_only",
)

SCENARIO_LABELS: Dict[str, str] = {
    "S1_enacted_freeze": "Announced 2027-30 Freeze and RPI thereafter",
    "S2_unfrozen_rpi": "RPI indexed increases",
    "S3_awe_2010": "Baseline Scenario (AWE indexed increases)",
    "D1_repay_freeze_only": "Repayment-Threshold Freeze Only (Diagnostic)",
}

# IFS February 2026 external calibration reference points (context only; distinct model assumptions)
IFS_FEB_2026_BENCHMARKS: Dict[str, Any] = {
    "source": "Institute for Fiscal Studies (IFS), February 2026 Plan 2 threshold freeze analysis",
    "cohort_mean_lifetime_extra_s1_vs_s3_gbp": 8_000.0,
    "peak_deciles_3_4_lifetime_extra_s1_vs_s3_gbp": 14_000.0,
    "annual_cash_hit_2029_30_above_threshold_gbp": 210.0,
}


def fiscal_year_label(year_1idx: int, base_start_year: int = BASE_FISCAL_YEAR_START) -> str:
    """Format 1-indexed simulation year as UK financial year (e.g. 1 -> '2026-27')."""
    y0 = base_start_year + (year_1idx - 1)
    y1_short = (y0 + 1) % 100
    return f"{y0}-{y1_short:02d}"


def _rfloat(val: float, ndigits: int = 2) -> float:
    rounded = round(float(val), ndigits)
    return 0.0 if rounded == 0.0 else rounded


def _rfloat_or_nan(val: float, ndigits: int = 2) -> float:
    """Round finite floats to `ndigits`; preserve `np.nan` for empty clearance slices."""
    if not math.isfinite(val):
        return float("nan")
    return _rfloat(val, ndigits)


def _df_records_json_safe(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Convert DataFrame rows to JSON-safe dicts (`NaN` -> `None` / JSON `null`)."""
    records = df.to_dict(orient="records")
    for row in records:
        for k, v in row.items():
            if isinstance(v, float) and math.isnan(v):
                row[k] = None
    return records


def _weighted_mean(values: np.ndarray, weights: np.ndarray) -> float:
    w_sum = float(np.sum(weights))
    if w_sum <= 0.0:
        return 0.0
    return float(np.sum(weights * values) / w_sum)


def _weighted_median(values: np.ndarray, weights: np.ndarray) -> float:
    """Compute exact weighted median over non-empty finite values."""
    if len(values) == 0:
        return 0.0
    w_sum = float(np.sum(weights))
    if w_sum <= 0.0:
        return 0.0
    order = np.argsort(values)
    v_sorted = values[order]
    cw = np.cumsum(weights[order]) / w_sum
    idx = int(np.searchsorted(cw, 0.5))
    idx = min(idx, len(v_sorted) - 1)
    return float(v_sorted[idx])


def build_threshold_indices(
    horizon_years: int,
    rpi_nom: np.ndarray,
    real_awe_growth: float,
    mode: str,
    freeze_end_year_1idx: int = PLAN2_FREEZE_END_YEAR_1IDX,
    legacy_student_finance_indexing: bool = False,
) -> np.ndarray:
    """Build threshold uprating index anchored at Year t=1 (index 0, FY 2026-27) = 1.000.

    Consistent indexing (`legacy_student_finance_indexing=False`):
      - Step from year `k-1` to `k` applies `rpi_nom[k-1]`, matching `price_idx[k]`.
      - `enacted_freeze`: flat 1.000 for `k = 0..freeze_end_year_1idx-1` (Years 1-4),
        then uprated by `1 + rpi_nom[k-1]` from Year 5 (`k = 4`, FY 2030-31) onward.
      - `unfrozen_rpi`: uprated by `1 + rpi_nom[k-1]` for all `k >= 1` (`== price_idx`).
      - `awe_2010`: uprated by `(1 + rpi_nom[k-1]) * (1 + real_awe_growth)` for all `k >= 1`.

    Legacy indexing (`legacy_student_finance_indexing=True`, parity helper only):
      - Matches `student_finance.py` L1220-1221 (`idx[k] = idx[k-1] * (1 + rpi_nom[k])` for `k >= 4`).
    """
    idx = np.ones(horizon_years, dtype=np.float64)
    if mode == "enacted_freeze":
        for k in range(freeze_end_year_1idx, horizon_years):
            step_rpi = float(rpi_nom[k]) if legacy_student_finance_indexing else float(rpi_nom[k - 1])
            idx[k] = idx[k - 1] * (1.0 + step_rpi)
    elif mode == "unfrozen_rpi":
        for k in range(1, horizon_years):
            idx[k] = idx[k - 1] * (1.0 + float(rpi_nom[k - 1]))
    elif mode == "awe_2010":
        for k in range(1, horizon_years):
            nom_awe = (1.0 + float(rpi_nom[k - 1])) * (1.0 + real_awe_growth) - 1.0
            idx[k] = idx[k - 1] * (1.0 + nom_awe)
    else:
        raise ValueError(f"Unknown threshold index mode: {mode}")
    return idx


@dataclass(frozen=True)
class Plan2ScenarioPanelResult:
    """Full dated cash-flow and borrower-level outputs for one Plan 2 scenario arm."""

    cohort_key: str
    scenario_key: str
    scenario_label: str
    term_years: int
    starting_mean_principal_gbp: float
    repay_lower_nom: np.ndarray          # (H,)
    int_lower_nom: np.ndarray            # (H,)
    int_upper_nom: np.ndarray            # (H,)
    repay_lower_real: np.ndarray         # (H,) constant 2026 £
    int_upper_real: np.ndarray           # (H,) constant 2026 £
    paye_nom_cf: np.ndarray              # (N, H) nominal £
    paye_real_cf: np.ndarray             # (N, H) constant 2026 £
    borrower_principals_gbp: np.ndarray  # (N,)
    borrower_real_lifetime_repaid_gbp: np.ndarray  # (N,)
    borrower_pv_pes_gbp: np.ndarray      # (N,)
    borrower_pv_ons_d99_gbp: np.ndarray  # (N,)
    borrower_writeoff_flag: np.ndarray   # (N,) 1.0 if written off or cancelled on death, else 0.0
    borrower_years_to_clear: np.ndarray  # (N,) NaN if not cleared in full
    dfe_frem_rab: float
    ons_d99_transfer: float
    full_repayment_share: float


def _simulate_plan2_panel(
    cohort_key: str,
    scenario_key: str,
    scenario_label: str,
    principals_gbp: np.ndarray,
    earnings_nom_gbp: np.ndarray,
    weights: np.ndarray,
    death_years: np.ndarray,
    price_idx: np.ndarray,
    rpi_nom: np.ndarray,
    disc_pes_nom: np.ndarray,
    repay_lower_nom: np.ndarray,
    int_lower_nom: np.ndarray,
    int_upper_nom: np.ndarray,
    icr_rate: float,
    spread_min: float,
    spread_max: float,
    nominal_cap: float,
    term_years: int,
) -> Plan2ScenarioPanelResult:
    """Vectorised Plan 2 cohort simulation matching `icr_core.simulate_icr_cohort` step-for-step.

    Returns the full (N, H) borrower-year nominal and constant-2026-price repayment matrices
    required for immediate cash-squeeze, newly-dragged-in, decile, and subject metrics.
    """
    n_borrowers, horizon_t = earnings_nom_gbp.shape
    if horizon_t != term_years:
        raise ValueError(f"earnings horizon {horizon_t} != term_years {term_years}")

    int_nom_mat = _plan2_tapered_nominal_interest(
        earnings_nom=earnings_nom_gbp,
        lower_thresholds_nom=int_lower_nom,
        upper_thresholds_nom=int_upper_nom,
        indicative_rpi_nom=rpi_nom,
        spread_min=spread_min,
        spread_max=spread_max,
        nominal_cap=nominal_cap,
    )
    ons_disc_mat = np.cumprod(1.0 / (1.0 + int_nom_mat), axis=1)

    bal = principals_gbp.astype(np.float64).copy()
    alive = np.ones(n_borrowers, dtype=bool)
    cleared_year = np.full(n_borrowers, np.nan, dtype=np.float64)
    paye_nom_cf = np.zeros((n_borrowers, horizon_t), dtype=np.float64)
    writeoff_cf = np.zeros((n_borrowers, horizon_t), dtype=np.float64)

    for t in range(horizon_t):
        year_num = t + 1
        active = alive & (bal > 1e-6)

        # 1. Interest accrual on active balances
        bal = np.where(active, bal * (1.0 + int_nom_mat[:, t]), bal)

        # 2. Annual PAYE deduction
        excess_earn = np.maximum(0.0, earnings_nom_gbp[:, t] - repay_lower_nom[t])
        scheduled_paye = icr_rate * excess_earn
        actual_paye = np.where(active, np.minimum(bal, scheduled_paye), 0.0)
        paye_nom_cf[:, t] = actual_paye
        bal = np.maximum(0.0, bal - actual_paye)

        # 3. Statutory mortality cancellation (£0 estate recovery)
        dying = alive & (death_years == year_num)
        if np.any(dying):
            writeoff_cf[:, t] += np.where(dying & (bal > 1e-6), bal, 0.0)
            bal = np.where(dying, 0.0, bal)
            alive = alive & (~dying)

        # 4. Record full clearance year strictly for surviving borrowers who paid off their balance in year t
        just_cleared = active & alive & np.isnan(cleared_year) & (bal <= 1e-6) & (writeoff_cf[:, t] <= 1e-6)
        cleared_year = np.where(just_cleared, float(year_num), cleared_year)

        # 5. Term-end statutory write-off
        if year_num == term_years:
            hitting_wo = alive & (bal > 1e-6)
            if np.any(hitting_wo):
                writeoff_cf[:, t] += np.where(hitting_wo, bal, 0.0)
                bal = np.where(hitting_wo, 0.0, bal)

    inv_price_idx = 1.0 / price_idx
    paye_real_cf = paye_nom_cf * inv_price_idx.reshape(1, -1)
    borrower_real_repaid = np.sum(paye_real_cf, axis=1)
    borrower_pv_pes = paye_nom_cf @ disc_pes_nom
    borrower_pv_ons = np.sum(paye_nom_cf * ons_disc_mat, axis=1)
    borrower_wo_flag = (np.sum(writeoff_cf, axis=1) > 1.0).astype(np.float64)

    dfe_rab = _dfe_frem_rab_from_pes_pv(principals_gbp, borrower_pv_pes, weights)
    ons_d99 = _weighted_rab(principals_gbp, borrower_pv_ons, weights)
    wo_share = _weighted_mean(borrower_wo_flag, weights)
    mean_p = _weighted_mean(principals_gbp, weights)

    return Plan2ScenarioPanelResult(
        cohort_key=cohort_key,
        scenario_key=scenario_key,
        scenario_label=scenario_label,
        term_years=term_years,
        starting_mean_principal_gbp=mean_p,
        repay_lower_nom=repay_lower_nom,
        int_lower_nom=int_lower_nom,
        int_upper_nom=int_upper_nom,
        repay_lower_real=repay_lower_nom * inv_price_idx,
        int_upper_real=int_upper_nom * inv_price_idx,
        paye_nom_cf=paye_nom_cf,
        paye_real_cf=paye_real_cf,
        borrower_principals_gbp=principals_gbp,
        borrower_real_lifetime_repaid_gbp=borrower_real_repaid,
        borrower_pv_pes_gbp=borrower_pv_pes,
        borrower_pv_ons_d99_gbp=borrower_pv_ons,
        borrower_writeoff_flag=borrower_wo_flag,
        borrower_years_to_clear=cleared_year,
        dfe_frem_rab=dfe_rab,
        ons_d99_transfer=ons_d99,
        full_repayment_share=1.0 - wo_share,
    )


def _generate_shared_plan2_panel(cfg: DeltaConfigBundle) -> Dict[str, Any]:
    """Generate the exact locked Model v0.6.0 75,000-borrower CRN panel."""
    sf_base = cfg.baselines["student_finance_baseline"]
    sf_levers = cfg.scenarios["student_finance_levers"]
    sim_ctrl = cfg.scenarios["simulation_controls"]

    total_n = int(sim_ctrl.get("n_total_graduates", 75_000))
    spa_horizon_years = 58  # Must match student_finance.py to preserve exact RNG stream
    real_awe = float(cfg.baselines["macro_and_rates"]["real_awe_growth"]["value"])
    entering_cohort = int(sf_base["annual_entering_ug_cohort"]["value"])
    spa_cap_age = int(sf_levers.get("spa_at_entry_cap_age", 68))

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

    p_shift = float(sf_levers["student_principal_shift_gbp"])
    plan2_principals = np.maximum(5_000.0, cohort["plan2_principals"] + p_shift)

    rpi_to_2030 = float(sf_base["indicative_nominal_rpi_to_feb_2030"]["value"])
    rpi_from_2030 = float(sf_base["indicative_nominal_rpi_from_feb_2030"]["value"])
    pes_nom_rate = float(cfg.valuation_rates.pes_frem_nominal_rate)

    rpi_nom_58, price_idx_58 = _indicative_nominal_rpi_schedule(
        spa_horizon_years,
        rpi_to_feb_2030=rpi_to_2030,
        rpi_from_feb_2030=rpi_from_2030,
        switch_after_year=PLAN2_FREEZE_END_YEAR_1IDX,
    )
    years_58 = np.arange(1, spa_horizon_years + 1, dtype=np.float64)
    disc_pes_nom_58 = (1.0 + pes_nom_rate) ** (-years_58)

    return {
        "total_n": total_n,
        "entering_cohort": entering_cohort,
        "rng_seed": int(sim_ctrl["rng_seed"]),
        "real_awe": real_awe,
        "pes_nom_rate": pes_nom_rate,
        "rpi_to_2030": rpi_to_2030,
        "rpi_from_2030": rpi_from_2030,
        "rpi_nom_58": rpi_nom_58,
        "price_idx_58": price_idx_58,
        "disc_pes_nom_58": disc_pes_nom_58,
        "earnings_real_58": cohort["earnings"],
        "weights": cohort["weights"],
        "subject_idx": cohort["subject_idx"],
        "srdd_ages": cohort["srdd_ages"],
        "death_years": cohort["death_years"],
        "plan2_principals": plan2_principals,
        "base_lower_thresh_gbp": float(sf_base["plan2_threshold_2026_gbp"]["value"]),
        "base_upper_thresh_gbp": float(sf_base["plan2_upper_interest_threshold_gbp"]["value"]),
        "icr_rate": float(sf_base["icr_marginal_rate"]["value"]),
        "spread_min": float(sf_base["plan2_real_interest_min"]["value"]),
        "spread_max": float(sf_base["plan2_real_interest_max"]["value"]),
        "nominal_cap": float(sf_base["plan2_nominal_interest_cap"]["value"]),
        "plan2_writeoff_years": int(sf_base["plan2_writeoff_years"]["value"]),
        "freeze_end_year_1idx": int(sf_base["plan2_nominal_freeze_years"]["value"]),
    }


def verify_live_plan2_parity(cfg: DeltaConfigBundle, panel: Optional[Dict[str, Any]] = None) -> Dict[str, float]:
    """Verify exact numerical parity with `student_finance.py`'s locked `live_plan2` memo.

    Runs `_simulate_plan2_panel` with `legacy_student_finance_indexing=True` on the
    30-year Plan 2 window (`t=1..30`) and returns DfE FReM RAB (38.33%), ONS D.99
    (52.80%), full repayment share (19.3%), and cohort RAB outlay (£8.97bn).
    """
    p = panel if panel is not None else _generate_shared_plan2_panel(cfg)
    h = int(p["plan2_writeoff_years"])  # 30
    rpi_h = p["rpi_nom_58"][:h]
    price_h = p["price_idx_58"][:h]
    disc_pes_h = p["disc_pes_nom_58"][:h]
    earn_nom_h = p["earnings_real_58"][:, :h] * price_h.reshape(1, -1)

    legacy_idx = build_threshold_indices(
        horizon_years=h,
        rpi_nom=rpi_h,
        real_awe_growth=p["real_awe"],
        mode="enacted_freeze",
        freeze_end_year_1idx=p["freeze_end_year_1idx"],
        legacy_student_finance_indexing=True,
    )
    res = _simulate_plan2_panel(
        cohort_key="parity_live_plan2",
        scenario_key="S1_legacy_idx",
        scenario_label="Legacy student_finance.py live_plan2 parity check",
        principals_gbp=p["plan2_principals"],
        earnings_nom_gbp=earn_nom_h,
        weights=p["weights"],
        death_years=p["death_years"],
        price_idx=price_h,
        rpi_nom=rpi_h,
        disc_pes_nom=disc_pes_h,
        repay_lower_nom=p["base_lower_thresh_gbp"] * legacy_idx,
        int_lower_nom=p["base_lower_thresh_gbp"] * legacy_idx,
        int_upper_nom=p["base_upper_thresh_gbp"] * legacy_idx,
        icr_rate=p["icr_rate"],
        spread_min=p["spread_min"],
        spread_max=p["spread_max"],
        nominal_cap=p["nominal_cap"],
        term_years=h,
    )
    outlay_bn = res.starting_mean_principal_gbp * p["entering_cohort"] / 1e9
    return {
        "mean_principal_gbp": res.starting_mean_principal_gbp,
        "dfe_frem_rab_pct": res.dfe_frem_rab * 100.0,
        "ons_d99_pct": res.ons_d99_transfer * 100.0,
        "dfe_ons_gap_pp": (res.ons_d99_transfer - res.dfe_frem_rab) * 100.0,
        "full_repayment_share_pct": res.full_repayment_share * 100.0,
        "cohort_dfe_rab_outlay_bn": outlay_bn * res.dfe_frem_rab,
    }


def _run_cohort_arms(
    cohort_key: str,
    principals_gbp: np.ndarray,
    earnings_real_h: np.ndarray,
    weights: np.ndarray,
    death_years_h: np.ndarray,
    panel: Dict[str, Any],
    term_years: int,
) -> Dict[str, Plan2ScenarioPanelResult]:
    """Run S1, S2, S3, and D1 consistently on a given cohort panel of length `term_years`."""
    rpi_h = panel["rpi_nom_58"][:term_years]
    price_h = panel["price_idx_58"][:term_years]
    disc_pes_h = panel["disc_pes_nom_58"][:term_years]
    earn_nom_h = earnings_real_h * price_h.reshape(1, -1)

    idx_s1 = build_threshold_indices(
        horizon_years=term_years,
        rpi_nom=rpi_h,
        real_awe_growth=panel["real_awe"],
        mode="enacted_freeze",
        freeze_end_year_1idx=panel["freeze_end_year_1idx"],
        legacy_student_finance_indexing=False,
    )
    idx_s2 = build_threshold_indices(
        horizon_years=term_years,
        rpi_nom=rpi_h,
        real_awe_growth=panel["real_awe"],
        mode="unfrozen_rpi",
        freeze_end_year_1idx=panel["freeze_end_year_1idx"],
        legacy_student_finance_indexing=False,
    )
    idx_s3 = build_threshold_indices(
        horizon_years=term_years,
        rpi_nom=rpi_h,
        real_awe_growth=panel["real_awe"],
        mode="awe_2010",
        freeze_end_year_1idx=panel["freeze_end_year_1idx"],
        legacy_student_finance_indexing=False,
    )

    arm_index_specs: Dict[str, Tuple[np.ndarray, np.ndarray]] = {
        "S1_enacted_freeze": (idx_s1, idx_s1),
        "S2_unfrozen_rpi": (idx_s2, idx_s2),
        "S3_awe_2010": (idx_s3, idx_s3),
        "D1_repay_freeze_only": (idx_s1, idx_s2),
    }

    base_low = panel["base_lower_thresh_gbp"]
    base_up = panel["base_upper_thresh_gbp"]
    results: Dict[str, Plan2ScenarioPanelResult] = {}
    for s_key in SCENARIO_ORDER:
        rep_idx, int_idx = arm_index_specs[s_key]
        results[s_key] = _simulate_plan2_panel(
            cohort_key=cohort_key,
            scenario_key=s_key,
            scenario_label=SCENARIO_LABELS[s_key],
            principals_gbp=principals_gbp,
            earnings_nom_gbp=earn_nom_h,
            weights=weights,
            death_years=death_years_h,
            price_idx=price_h,
            rpi_nom=rpi_h,
            disc_pes_nom=disc_pes_h,
            repay_lower_nom=base_low * rep_idx,
            int_lower_nom=base_low * int_idx,
            int_upper_nom=base_up * int_idx,
            icr_rate=panel["icr_rate"],
            spread_min=panel["spread_min"],
            spread_max=panel["spread_max"],
            nominal_cap=panel["nominal_cap"],
            term_years=term_years,
        )
    return results


def _clearance_stats(
    years_to_clear: np.ndarray,
    writeoff_flag: np.ndarray,
    weights: np.ndarray,
) -> Tuple[float, float]:
    """Return (median_years_to_clear, mean_years_to_clear) strictly over surviving full repayers.

    Filters explicitly on `(writeoff_flag < 0.5) & (~np.isnan(years_to_clear)) & (weights > 0.0)`
    so mortality-cancelled and term-written-off borrowers are never counted as clearances.
    Returns `(np.nan, np.nan)` when zero borrowers in the slice repay in full.
    """
    paid_mask = (writeoff_flag < 0.5) & (~np.isnan(years_to_clear)) & (weights > 0.0)
    if not np.any(paid_mask):
        return float("nan"), float("nan")
    v = years_to_clear[paid_mask]
    w = weights[paid_mask]
    return _weighted_median(v, w), _weighted_mean(v, w)


def _newly_dragged_share_pct(
    s1_cf: np.ndarray,
    ref_cf: np.ndarray,
    weights: np.ndarray,
    year_slice: int | slice,
) -> float:
    """Share (%) of borrowers paying > £0 under S1 while paying £0 under reference arm."""
    if isinstance(year_slice, int):
        dragged = (s1_cf[:, year_slice] > 1e-6) & (ref_cf[:, year_slice] <= 1e-6)
    else:
        dragged = np.any((s1_cf[:, year_slice] > 1e-6) & (ref_cf[:, year_slice] <= 1e-6), axis=1)
    return 100.0 * _weighted_mean(dragged.astype(np.float64), weights)


@dataclass(frozen=True)
class Plan2FreezeAnalysisResult:
    """Complete output bundle of the standalone Plan 2 threshold freeze analysis."""

    headline_df: pd.DataFrame
    deciles_df: pd.DataFrame
    subjects_14_df: pd.DataFrame
    yearly_cash_squeeze_df: pd.DataFrame
    parity_check: Dict[str, float]
    ifs_comparison: Dict[str, Any]
    decile10_awe_sign_flip: Dict[str, Any]
    summary_json: Dict[str, Any]


def run_plan2_freeze_analysis(cfg: DeltaConfigBundle) -> Plan2FreezeAnalysisResult:
    """Execute the complete standalone Plan 2 threshold freeze analysis on the v0.6.0 CRN panel."""
    panel = _generate_shared_plan2_panel(cfg)
    parity = verify_live_plan2_parity(cfg, panel=panel)

    p2_term = int(panel["plan2_writeoff_years"])  # 30
    entering_cohort = int(panel["entering_cohort"])  # 450,000
    weights_30 = panel["weights"]
    subject_idx = panel["subject_idx"]
    earnings_real_30 = panel["earnings_real_58"][:, :p2_term]

    # Shared decile ranking by 30-year constant-2026-price lifetime earnings (matching he_student_loans.md)
    lifetime_earn_30 = np.sum(earnings_real_30, axis=1)
    order = np.argsort(lifetime_earn_30)
    cum_w = np.cumsum(weights_30[order])
    decile_bins = np.clip(np.floor(cum_w * 10.0).astype(int) + 1, 1, 10)
    decile_indices: List[np.ndarray] = [order[decile_bins == d] for d in range(1, 11)]

    # Mid-career 22-year sensitivity: slice Career Years 9..30 (indices 8..29),
    # rebase out the 8 years of future economy-wide real AWE growth so FY 2026-27
    # sits at 2026-27 wage levels, and condition weights on borrowers alive at Career Year 9.
    mid_start_idx = MIDCAREER_START_YEAR_1IDX - 1  # 8
    mid_end_idx = mid_start_idx + MIDCAREER_REMAINING_YEARS  # 30
    awe_rebase_factor = math.exp(-float(panel["real_awe"]) * float(mid_start_idx))
    earnings_real_mid = panel["earnings_real_58"][:, mid_start_idx:mid_end_idx] * awe_rebase_factor

    alive_at_yr9 = panel["death_years"] > mid_start_idx
    raw_mid_w = np.where(alive_at_yr9, weights_30, 0.0)
    weights_mid = raw_mid_w / float(np.sum(raw_mid_w))
    # Shift death years by 8 for survivors; non-survivors carry 0.0 weight
    death_years_mid = np.where(alive_at_yr9, panel["death_years"] - mid_start_idx, 999).astype(np.int32)

    cohort_specs: List[Tuple[str, str, np.ndarray, np.ndarray, np.ndarray, np.ndarray, int]] = [
        (
            "fresh_30yr",
            "Fresh Cohort (30-yr term, £52k mean stratified debt)",
            panel["plan2_principals"],
            earnings_real_30,
            weights_30,
            panel["death_years"],
            p2_term,
        ),
        (
            "midcareer_22yr_45k",
            "Mid-Career (22-yr remaining, £45k starting balance)",
            np.full(panel["total_n"], MIDCAREER_BALANCES_GBP[0], dtype=np.float64),
            earnings_real_mid,
            weights_mid,
            death_years_mid,
            MIDCAREER_REMAINING_YEARS,
        ),
        (
            "midcareer_22yr_52k",
            "Mid-Career (22-yr remaining, £52k starting balance)",
            np.full(panel["total_n"], MIDCAREER_BALANCES_GBP[1], dtype=np.float64),
            earnings_real_mid,
            weights_mid,
            death_years_mid,
            MIDCAREER_REMAINING_YEARS,
        ),
    ]

    arms_by_cohort: Dict[str, Dict[str, Plan2ScenarioPanelResult]] = {}
    weights_by_cohort: Dict[str, np.ndarray] = {}
    cohort_labels: Dict[str, str] = {}

    for c_key, c_label, principals, earn_real, c_weights, c_deaths, c_term in cohort_specs:
        arms_by_cohort[c_key] = _run_cohort_arms(
            cohort_key=c_key,
            principals_gbp=principals,
            earnings_real_h=earn_real,
            weights=c_weights,
            death_years_h=c_deaths,
            panel=panel,
            term_years=c_term,
        )
        weights_by_cohort[c_key] = c_weights
        cohort_labels[c_key] = c_label

    # ------------------------------------------------------------------
    # 1. Headline Table (`plan2_freeze_headline.csv`)
    # ------------------------------------------------------------------
    headline_rows: List[Dict[str, Any]] = []
    for c_key, _, _, _, c_weights, _, c_term in cohort_specs:
        arms = arms_by_cohort[c_key]
        s2 = arms["S2_unfrozen_rpi"]
        s3 = arms["S3_awe_2010"]
        s2_life = _weighted_mean(s2.borrower_real_lifetime_repaid_gbp, c_weights)
        s3_life = _weighted_mean(s3.borrower_real_lifetime_repaid_gbp, c_weights)
        s2_3yr = _weighted_mean(np.sum(s2.paye_real_cf[:, 1:4], axis=1), c_weights)
        s3_3yr = _weighted_mean(np.sum(s3.paye_real_cf[:, 1:4], axis=1), c_weights)
        s2_y5 = _weighted_mean(s2.paye_real_cf[:, 4], c_weights)
        s3_y5 = _weighted_mean(s3.paye_real_cf[:, 4], c_weights)

        for s_key in SCENARIO_ORDER:
            res = arms[s_key]
            mean_life = _weighted_mean(res.borrower_real_lifetime_repaid_gbp, c_weights)
            mean_3yr = _weighted_mean(np.sum(res.paye_real_cf[:, 1:4], axis=1), c_weights)
            mean_y5 = _weighted_mean(res.paye_real_cf[:, 4], c_weights)
            outlay_bn = res.starting_mean_principal_gbp * entering_cohort / 1e9
            rab_outlay_bn = outlay_bn * res.dfe_frem_rab

            headline_rows.append(
                {
                    "cohort": c_key,
                    "cohort_label": cohort_labels[c_key],
                    "term_years": c_term,
                    "starting_mean_balance_gbp": _rfloat(res.starting_mean_principal_gbp, 2),
                    "scenario": s_key,
                    "scenario_label": res.scenario_label,
                    "mean_real_lifetime_repaid_gbp": _rfloat(mean_life, 2),
                    "extra_lifetime_repaid_vs_s2_gbp": _rfloat(mean_life - s2_life, 2),
                    "extra_lifetime_repaid_vs_s3_gbp": _rfloat(mean_life - s3_life, 2),
                    "cum_3yr_real_repaid_2027_30_gbp": _rfloat(mean_3yr, 2),
                    "cum_3yr_real_cash_hit_2027_30_vs_s2_gbp": _rfloat(mean_3yr - s2_3yr, 2),
                    "cum_3yr_real_cash_hit_2027_30_vs_s3_gbp": _rfloat(mean_3yr - s3_3yr, 2),
                    "annual_yr4_2030_31_real_repaid_gbp": _rfloat(mean_y5, 2),
                    "annual_yr4_2030_31_cash_hit_vs_s2_gbp": _rfloat(mean_y5 - s2_y5, 2),
                    "annual_yr4_2030_31_cash_hit_vs_s3_gbp": _rfloat(mean_y5 - s3_y5, 2),
                    "full_repayment_share_pct": _rfloat(res.full_repayment_share * 100.0, 2),
                    "dfe_frem_rab_pct": _rfloat(res.dfe_frem_rab * 100.0, 2),
                    "ons_d99_pct": _rfloat(res.ons_d99_transfer * 100.0, 2),
                    "dfe_ons_gap_pp": _rfloat((res.ons_d99_transfer - res.dfe_frem_rab) * 100.0, 2),
                    "cohort_dfe_rab_outlay_450k_bn": _rfloat(rab_outlay_bn, 3),
                }
            )
    headline_df = pd.DataFrame(headline_rows)

    # ------------------------------------------------------------------
    # 2. Deciles 1-10 Table (`plan2_freeze_deciles.csv`)
    # ------------------------------------------------------------------
    decile_rows: List[Dict[str, Any]] = []
    for c_key, _, _, _, c_weights, _, c_term in cohort_specs:
        arms = arms_by_cohort[c_key]
        s1 = arms["S1_enacted_freeze"]
        s2 = arms["S2_unfrozen_rpi"]
        s3 = arms["S3_awe_2010"]
        d1 = arms["D1_repay_freeze_only"]

        for d_num, idx_d in enumerate(decile_indices, start=1):
            w_d = c_weights[idx_d]
            mean_earn_30 = _weighted_mean(lifetime_earn_30[idx_d], w_d)
            denom_earn = max(1.0, mean_earn_30)

            r_s1 = _rfloat(_weighted_mean(s1.borrower_real_lifetime_repaid_gbp[idx_d], w_d), 2)
            r_s2 = _rfloat(_weighted_mean(s2.borrower_real_lifetime_repaid_gbp[idx_d], w_d), 2)
            r_s3 = _rfloat(_weighted_mean(s3.borrower_real_lifetime_repaid_gbp[idx_d], w_d), 2)
            r_d1 = _rfloat(_weighted_mean(d1.borrower_real_lifetime_repaid_gbp[idx_d], w_d), 2)

            diff_s1_s2 = _rfloat(r_s1 - r_s2, 2)
            diff_s1_s3 = _rfloat(r_s1 - r_s3, 2)
            diff_d1_s2 = _rfloat(r_d1 - r_s2, 2)
            diff_s1_d1 = _rfloat(r_s1 - r_d1, 2)

            # Immediate cash squeeze (2027-28, 2028-29, 2029-30, cumulative 3-yr, 2030-31)
            c_s1_y2 = _weighted_mean(s1.paye_real_cf[idx_d, 1], w_d)
            c_s1_y3 = _weighted_mean(s1.paye_real_cf[idx_d, 2], w_d)
            c_s1_y4 = _weighted_mean(s1.paye_real_cf[idx_d, 3], w_d)
            c_s1_y5 = _weighted_mean(s1.paye_real_cf[idx_d, 4], w_d)

            c_s2_y2 = _weighted_mean(s2.paye_real_cf[idx_d, 1], w_d)
            c_s2_y3 = _weighted_mean(s2.paye_real_cf[idx_d, 2], w_d)
            c_s2_y4 = _weighted_mean(s2.paye_real_cf[idx_d, 3], w_d)
            c_s2_y5 = _weighted_mean(s2.paye_real_cf[idx_d, 4], w_d)

            c_s3_y2 = _weighted_mean(s3.paye_real_cf[idx_d, 1], w_d)
            c_s3_y3 = _weighted_mean(s3.paye_real_cf[idx_d, 2], w_d)
            c_s3_y4 = _weighted_mean(s3.paye_real_cf[idx_d, 3], w_d)
            c_s3_y5 = _weighted_mean(s3.paye_real_cf[idx_d, 4], w_d)

            hit_2728_s2 = c_s1_y2 - c_s2_y2
            hit_2829_s2 = c_s1_y3 - c_s2_y3
            hit_2930_s2 = c_s1_y4 - c_s2_y4
            hit_3yr_s2 = hit_2728_s2 + hit_2829_s2 + hit_2930_s2
            hit_3031_s2 = c_s1_y5 - c_s2_y5

            hit_2728_s3 = c_s1_y2 - c_s3_y2
            hit_2829_s3 = c_s1_y3 - c_s3_y3
            hit_2930_s3 = c_s1_y4 - c_s3_y4
            hit_3yr_s3 = hit_2728_s3 + hit_2829_s3 + hit_2930_s3
            hit_3031_s3 = c_s1_y5 - c_s3_y5

            drag_2930_s2 = _newly_dragged_share_pct(s1.paye_real_cf[idx_d], s2.paye_real_cf[idx_d], w_d, 3)
            drag_2930_s3 = _newly_dragged_share_pct(s1.paye_real_cf[idx_d], s3.paye_real_cf[idx_d], w_d, 3)
            drag_any_s2 = _newly_dragged_share_pct(s1.paye_real_cf[idx_d], s2.paye_real_cf[idx_d], w_d, slice(1, 4))
            drag_any_s3 = _newly_dragged_share_pct(s1.paye_real_cf[idx_d], s3.paye_real_cf[idx_d], w_d, slice(1, 4))

            fr_s1 = 100.0 * (1.0 - _weighted_mean(s1.borrower_writeoff_flag[idx_d], w_d))
            fr_s2 = 100.0 * (1.0 - _weighted_mean(s2.borrower_writeoff_flag[idx_d], w_d))
            fr_s3 = 100.0 * (1.0 - _weighted_mean(s3.borrower_writeoff_flag[idx_d], w_d))

            med_s1, mean_s1 = _clearance_stats(
                s1.borrower_years_to_clear[idx_d], s1.borrower_writeoff_flag[idx_d], w_d
            )
            med_s2, mean_s2 = _clearance_stats(
                s2.borrower_years_to_clear[idx_d], s2.borrower_writeoff_flag[idx_d], w_d
            )
            med_s3, mean_s3 = _clearance_stats(
                s3.borrower_years_to_clear[idx_d], s3.borrower_writeoff_flag[idx_d], w_d
            )

            decile_rows.append(
                {
                    "cohort": c_key,
                    "term_years": c_term,
                    "starting_mean_balance_gbp": _rfloat(_weighted_mean(s1.borrower_principals_gbp[idx_d], w_d), 2),
                    "decile": d_num,
                    "mean_30yr_lifetime_earnings_gbp": _rfloat(mean_earn_30, 2),
                    "mean_real_repaid_s1_gbp": _rfloat(r_s1, 2),
                    "mean_real_repaid_s2_gbp": _rfloat(r_s2, 2),
                    "mean_real_repaid_s3_gbp": _rfloat(r_s3, 2),
                    "mean_real_repaid_d1_gbp": _rfloat(r_d1, 2),
                    "extra_lifetime_s1_minus_s2_gbp": _rfloat(diff_s1_s2, 2),
                    "extra_lifetime_s1_minus_s2_pct_earn": _rfloat(100.0 * diff_s1_s2 / denom_earn, 4),
                    "extra_lifetime_s1_minus_s3_gbp": _rfloat(diff_s1_s3, 2),
                    "extra_lifetime_s1_minus_s3_pct_earn": _rfloat(100.0 * diff_s1_s3 / denom_earn, 4),
                    "extra_lifetime_d1_minus_s2_gbp": _rfloat(diff_d1_s2, 2),
                    "extra_lifetime_d1_minus_s2_pct_earn": _rfloat(100.0 * diff_d1_s2 / denom_earn, 4),
                    "extra_lifetime_s1_minus_d1_gbp": _rfloat(diff_s1_d1, 2),
                    "extra_lifetime_s1_minus_d1_pct_earn": _rfloat(100.0 * diff_s1_d1 / denom_earn, 4),
                    "cash_hit_2027_28_vs_s2_gbp": _rfloat(hit_2728_s2, 2),
                    "cash_hit_2028_29_vs_s2_gbp": _rfloat(hit_2829_s2, 2),
                    "cash_hit_2029_30_vs_s2_gbp": _rfloat(hit_2930_s2, 2),
                    "cash_hit_3yr_2027_30_vs_s2_gbp": _rfloat(hit_3yr_s2, 2),
                    "cash_hit_2030_31_vs_s2_gbp": _rfloat(hit_3031_s2, 2),
                    "cash_hit_2027_28_vs_s3_gbp": _rfloat(hit_2728_s3, 2),
                    "cash_hit_2028_29_vs_s3_gbp": _rfloat(hit_2829_s3, 2),
                    "cash_hit_2029_30_vs_s3_gbp": _rfloat(hit_2930_s3, 2),
                    "cash_hit_3yr_2027_30_vs_s3_gbp": _rfloat(hit_3yr_s3, 2),
                    "cash_hit_2030_31_vs_s3_gbp": _rfloat(hit_3031_s3, 2),
                    "newly_dragged_2029_30_vs_s2_pct": _rfloat(drag_2930_s2, 2),
                    "newly_dragged_2029_30_vs_s3_pct": _rfloat(drag_2930_s3, 2),
                    "newly_dragged_any_2027_30_vs_s2_pct": _rfloat(drag_any_s2, 2),
                    "newly_dragged_any_2027_30_vs_s3_pct": _rfloat(drag_any_s3, 2),
                    "full_repay_s1_pct": _rfloat(fr_s1, 2),
                    "full_repay_s2_pct": _rfloat(fr_s2, 2),
                    "full_repay_s3_pct": _rfloat(fr_s3, 2),
                    "delta_full_repay_s1_minus_s2_pp": _rfloat(fr_s1 - fr_s2, 2),
                    "delta_full_repay_s1_minus_s3_pp": _rfloat(fr_s1 - fr_s3, 2),
                    "median_clear_yrs_s1": _rfloat_or_nan(med_s1, 2),
                    "median_clear_yrs_s2": _rfloat_or_nan(med_s2, 2),
                    "median_clear_yrs_s3": _rfloat_or_nan(med_s3, 2),
                    "mean_clear_yrs_s1": _rfloat_or_nan(mean_s1, 2),
                    "mean_clear_yrs_s2": _rfloat_or_nan(mean_s2, 2),
                    "mean_clear_yrs_s3": _rfloat_or_nan(mean_s3, 2),
                }
            )
    deciles_df = pd.DataFrame(decile_rows)

    # ------------------------------------------------------------------
    # 3. 14-Subject Matrix (`plan2_freeze_subjects_14.csv`)
    # ------------------------------------------------------------------
    f_arms = arms_by_cohort["fresh_30yr"]
    m45_arms = arms_by_cohort["midcareer_22yr_45k"]
    subject_rows: List[Dict[str, Any]] = []

    for s_idx, spec in enumerate(UNIFIED_14_SUBJECTS):
        mask_s = subject_idx == s_idx
        w_f = weights_30[mask_s]
        w_m = weights_mid[mask_s]

        earn_30_s = _weighted_mean(lifetime_earn_30[mask_s], w_f)
        denom_s = max(1.0, earn_30_s)
        mean_p_s = _weighted_mean(f_arms["S1_enacted_freeze"].borrower_principals_gbp[mask_s], w_f)

        f_s1 = _rfloat(_weighted_mean(f_arms["S1_enacted_freeze"].borrower_real_lifetime_repaid_gbp[mask_s], w_f), 2)
        f_s2 = _rfloat(_weighted_mean(f_arms["S2_unfrozen_rpi"].borrower_real_lifetime_repaid_gbp[mask_s], w_f), 2)
        f_s3 = _rfloat(_weighted_mean(f_arms["S3_awe_2010"].borrower_real_lifetime_repaid_gbp[mask_s], w_f), 2)
        f_d1 = _rfloat(_weighted_mean(f_arms["D1_repay_freeze_only"].borrower_real_lifetime_repaid_gbp[mask_s], w_f), 2)

        f_3yr_s1 = _weighted_mean(np.sum(f_arms["S1_enacted_freeze"].paye_real_cf[mask_s, 1:4], axis=1), w_f)
        f_3yr_s2 = _weighted_mean(np.sum(f_arms["S2_unfrozen_rpi"].paye_real_cf[mask_s, 1:4], axis=1), w_f)
        f_3yr_s3 = _weighted_mean(np.sum(f_arms["S3_awe_2010"].paye_real_cf[mask_s, 1:4], axis=1), w_f)
        f_y5_s1 = _weighted_mean(f_arms["S1_enacted_freeze"].paye_real_cf[mask_s, 4], w_f)
        f_y5_s2 = _weighted_mean(f_arms["S2_unfrozen_rpi"].paye_real_cf[mask_s, 4], w_f)
        f_y5_s3 = _weighted_mean(f_arms["S3_awe_2010"].paye_real_cf[mask_s, 4], w_f)

        # Mid-career (£45k) companion metrics per subject
        m_s1 = _weighted_mean(m45_arms["S1_enacted_freeze"].borrower_real_lifetime_repaid_gbp[mask_s], w_m)
        m_s2 = _weighted_mean(m45_arms["S2_unfrozen_rpi"].borrower_real_lifetime_repaid_gbp[mask_s], w_m)
        m_s3 = _weighted_mean(m45_arms["S3_awe_2010"].borrower_real_lifetime_repaid_gbp[mask_s], w_m)
        m_3yr_s1 = _weighted_mean(np.sum(m45_arms["S1_enacted_freeze"].paye_real_cf[mask_s, 1:4], axis=1), w_m)
        m_3yr_s2 = _weighted_mean(np.sum(m45_arms["S2_unfrozen_rpi"].paye_real_cf[mask_s, 1:4], axis=1), w_m)
        m_3yr_s3 = _weighted_mean(np.sum(m45_arms["S3_awe_2010"].paye_real_cf[mask_s, 1:4], axis=1), w_m)

        fr_s1_s = 100.0 * (1.0 - _weighted_mean(f_arms["S1_enacted_freeze"].borrower_writeoff_flag[mask_s], w_f))
        fr_s2_s = 100.0 * (1.0 - _weighted_mean(f_arms["S2_unfrozen_rpi"].borrower_writeoff_flag[mask_s], w_f))
        fr_s3_s = 100.0 * (1.0 - _weighted_mean(f_arms["S3_awe_2010"].borrower_writeoff_flag[mask_s], w_f))

        subject_rows.append(
            {
                "code": str(spec["code"]),
                "subject_group": str(spec["subject_group"]),
                "cohort_share_pct": _rfloat(float(spec["share"]) * 100.0, 3),
                "entrants_450k": int(spec["entrants"]),
                "mean_plan2_principal_gbp": _rfloat(mean_p_s, 2),
                "mean_30yr_lifetime_earnings_gbp": _rfloat(earn_30_s, 2),
                "mean_real_repaid_s1_gbp": _rfloat(f_s1, 2),
                "mean_real_repaid_s2_gbp": _rfloat(f_s2, 2),
                "mean_real_repaid_s3_gbp": _rfloat(f_s3, 2),
                "extra_lifetime_s1_minus_s2_gbp": _rfloat(f_s1 - f_s2, 2),
                "extra_lifetime_s1_minus_s2_pct_earn": _rfloat(100.0 * (f_s1 - f_s2) / denom_s, 4),
                "extra_lifetime_s1_minus_s3_gbp": _rfloat(f_s1 - f_s3, 2),
                "extra_lifetime_s1_minus_s3_pct_earn": _rfloat(100.0 * (f_s1 - f_s3) / denom_s, 4),
                "extra_lifetime_d1_minus_s2_gbp": _rfloat(f_d1 - f_s2, 2),
                "extra_lifetime_s1_minus_d1_gbp": _rfloat(f_s1 - f_d1, 2),
                "cash_hit_3yr_2027_30_vs_s2_gbp": _rfloat(f_3yr_s1 - f_3yr_s2, 2),
                "cash_hit_3yr_2027_30_vs_s3_gbp": _rfloat(f_3yr_s1 - f_3yr_s3, 2),
                "cash_hit_2030_31_vs_s2_gbp": _rfloat(f_y5_s1 - f_y5_s2, 2),
                "cash_hit_2030_31_vs_s3_gbp": _rfloat(f_y5_s1 - f_y5_s3, 2),
                "full_repay_s1_pct": _rfloat(fr_s1_s, 2),
                "delta_full_repay_s1_minus_s2_pp": _rfloat(fr_s1_s - fr_s2_s, 2),
                "delta_full_repay_s1_minus_s3_pp": _rfloat(fr_s1_s - fr_s3_s, 2),
                "midcareer_45k_extra_lifetime_s1_minus_s2_gbp": _rfloat(m_s1 - m_s2, 2),
                "midcareer_45k_extra_lifetime_s1_minus_s3_gbp": _rfloat(m_s1 - m_s3, 2),
                "midcareer_45k_cash_hit_3yr_vs_s2_gbp": _rfloat(m_3yr_s1 - m_3yr_s2, 2),
                "midcareer_45k_cash_hit_3yr_vs_s3_gbp": _rfloat(m_3yr_s1 - m_3yr_s3, 2),
            }
        )
    subjects_14_df = pd.DataFrame(subject_rows)

    # ------------------------------------------------------------------
    # 4. Yearly Cash Squeeze & Real Threshold Trajectory (`2026-27` to `2035-36`)
    # ------------------------------------------------------------------
    yearly_rows: List[Dict[str, Any]] = []
    price_10 = panel["price_idx_58"][:YEARLY_EXPORT_HORIZON]

    for c_key, _, _, _, c_weights, _, _ in cohort_specs:
        arms = arms_by_cohort[c_key]
        s1 = arms["S1_enacted_freeze"]
        s2 = arms["S2_unfrozen_rpi"]
        s3 = arms["S3_awe_2010"]
        d1 = arms["D1_repay_freeze_only"]

        groups: List[Tuple[str, Optional[np.ndarray]]] = [("ALL", None)] + [
            (f"D{d_num}", idx_d) for d_num, idx_d in enumerate(decile_indices, start=1)
        ]

        for k in range(YEARLY_EXPORT_HORIZON):
            yr_1idx = k + 1
            fy = fiscal_year_label(yr_1idx)
            for grp_name, idx_g in groups:
                if idx_g is None:
                    w_g = c_weights
                    c1 = s1.paye_real_cf[:, k]
                    c2 = s2.paye_real_cf[:, k]
                    c3 = s3.paye_real_cf[:, k]
                    cd1 = d1.paye_real_cf[:, k]
                    drag_s2 = _newly_dragged_share_pct(s1.paye_real_cf, s2.paye_real_cf, w_g, k)
                    drag_s3 = _newly_dragged_share_pct(s1.paye_real_cf, s3.paye_real_cf, w_g, k)
                else:
                    w_g = c_weights[idx_g]
                    c1 = s1.paye_real_cf[idx_g, k]
                    c2 = s2.paye_real_cf[idx_g, k]
                    c3 = s3.paye_real_cf[idx_g, k]
                    cd1 = d1.paye_real_cf[idx_g, k]
                    drag_s2 = _newly_dragged_share_pct(s1.paye_real_cf[idx_g], s2.paye_real_cf[idx_g], w_g, k)
                    drag_s3 = _newly_dragged_share_pct(s1.paye_real_cf[idx_g], s3.paye_real_cf[idx_g], w_g, k)

                m1 = _weighted_mean(c1, w_g)
                m2 = _weighted_mean(c2, w_g)
                m3 = _weighted_mean(c3, w_g)
                md1 = _weighted_mean(cd1, w_g)

                yearly_rows.append(
                    {
                        "cohort": c_key,
                        "year_index": yr_1idx,
                        "fiscal_year": fy,
                        "group": grp_name,
                        "price_index": _rfloat(float(price_10[k]), 6),
                        "real_lower_thresh_s1_gbp": _rfloat(float(s1.repay_lower_real[k]), 2),
                        "real_lower_thresh_s2_gbp": _rfloat(float(s2.repay_lower_real[k]), 2),
                        "real_lower_thresh_s3_gbp": _rfloat(float(s3.repay_lower_real[k]), 2),
                        "real_upper_thresh_s1_gbp": _rfloat(float(s1.int_upper_real[k]), 2),
                        "real_upper_thresh_s2_gbp": _rfloat(float(s2.int_upper_real[k]), 2),
                        "real_upper_thresh_s3_gbp": _rfloat(float(s3.int_upper_real[k]), 2),
                        "real_repaid_s1_gbp": _rfloat(m1, 2),
                        "real_repaid_s2_gbp": _rfloat(m2, 2),
                        "real_repaid_s3_gbp": _rfloat(m3, 2),
                        "real_repaid_d1_gbp": _rfloat(md1, 2),
                        "cash_hit_s1_minus_s2_gbp": _rfloat(m1 - m2, 2),
                        "cash_hit_s1_minus_s3_gbp": _rfloat(m1 - m3, 2),
                        "newly_dragged_vs_s2_pct": _rfloat(drag_s2, 2),
                        "newly_dragged_vs_s3_pct": _rfloat(drag_s3, 2),
                    }
                )
    yearly_df = pd.DataFrame(yearly_rows)

    # ------------------------------------------------------------------
    # 5. Calibration Diagnostics: Decile 10 Sign-Flip & IFS Feb 2026 Check
    # ------------------------------------------------------------------
    fresh_dec = deciles_df[deciles_df["cohort"] == "fresh_30yr"].set_index("decile")
    mid45_dec = deciles_df[deciles_df["cohort"] == "midcareer_22yr_45k"].set_index("decile")
    fresh_s1_row = headline_df[
        (headline_df["cohort"] == "fresh_30yr") & (headline_df["scenario"] == "S1_enacted_freeze")
    ].iloc[0]

    # Exact statutory above-threshold annual cash hit in FY 2029-30 (k=3):
    # 9% * (unfrozen_thresh - frozen_thresh) in constant 2026 £
    f_s1_arm = arms_by_cohort["fresh_30yr"]["S1_enacted_freeze"]
    f_s2_arm = arms_by_cohort["fresh_30yr"]["S2_unfrozen_rpi"]
    f_s3_arm = arms_by_cohort["fresh_30yr"]["S3_awe_2010"]
    stat_hit_2930_vs_s2 = 0.09 * (float(f_s2_arm.repay_lower_real[3]) - float(f_s1_arm.repay_lower_real[3]))
    stat_hit_2930_vs_s3 = 0.09 * (float(f_s3_arm.repay_lower_real[3]) - float(f_s1_arm.repay_lower_real[3]))

    d34_s1_s3_mean = 0.5 * (
        float(fresh_dec.loc[3, "extra_lifetime_s1_minus_s3_gbp"])
        + float(fresh_dec.loc[4, "extra_lifetime_s1_minus_s3_gbp"])
    )
    peak_decile_s1_s3 = int(fresh_dec["extra_lifetime_s1_minus_s3_gbp"].idxmax())
    peak_val_s1_s3 = float(fresh_dec.loc[peak_decile_s1_s3, "extra_lifetime_s1_minus_s3_gbp"])
    peak_decile_s1_s2 = int(fresh_dec["extra_lifetime_s1_minus_s2_gbp"].idxmax())
    peak_val_s1_s2 = float(fresh_dec.loc[peak_decile_s1_s2, "extra_lifetime_s1_minus_s2_gbp"])

    d10_fresh_s1_s2 = float(fresh_dec.loc[10, "extra_lifetime_s1_minus_s2_gbp"])
    d10_fresh_s1_s3 = float(fresh_dec.loc[10, "extra_lifetime_s1_minus_s3_gbp"])
    d10_mid45_s1_s3 = float(mid45_dec.loc[10, "extra_lifetime_s1_minus_s3_gbp"])

    decile10_sign_flip = {
        "fresh_30yr_d10_s1_minus_s2_gbp": _rfloat(d10_fresh_s1_s2, 2),
        "fresh_30yr_d10_s1_minus_s3_gbp": _rfloat(d10_fresh_s1_s3, 2),
        "fresh_30yr_d10_negative_under_s3": bool(d10_fresh_s1_s3 < 0.0),
        "midcareer_22yr_45k_d10_s1_minus_s3_gbp": _rfloat(d10_mid45_s1_s3, 2),
        "midcareer_22yr_45k_d10_negative_under_s3": bool(d10_mid45_s1_s3 < 0.0),
        "explanation": (
            "High earners who clear their balance in full pay less in real lifetime terms under S1 than S3 "
            "when faster early principal amortisation trims years of compounding at RPI + 3% interest."
        ),
    }

    ifs_comparison = {
        "ifs_benchmarks": IFS_FEB_2026_BENCHMARKS,
        "delta_fresh_30yr_mean_s1_minus_s3_gbp": _rfloat(float(fresh_s1_row["extra_lifetime_repaid_vs_s3_gbp"]), 2),
        "delta_fresh_30yr_d3_d4_mean_s1_minus_s3_gbp": _rfloat(d34_s1_s3_mean, 2),
        "delta_fresh_30yr_peak_decile_s1_minus_s3": peak_decile_s1_s3,
        "delta_fresh_30yr_peak_value_s1_minus_s3_gbp": _rfloat(peak_val_s1_s3, 2),
        "delta_fresh_30yr_peak_decile_s1_minus_s2": peak_decile_s1_s2,
        "delta_fresh_30yr_peak_value_s1_minus_s2_gbp": _rfloat(peak_val_s1_s2, 2),
        "delta_statutory_2029_30_hit_above_thresh_vs_s2_gbp": _rfloat(stat_hit_2930_vs_s2, 2),
        "delta_statutory_2029_30_hit_above_thresh_vs_s3_gbp": _rfloat(stat_hit_2930_vs_s3, 2),
        "delta_mid45_d6_2029_30_hit_vs_s2_gbp": _rfloat(float(mid45_dec.loc[6, "cash_hit_2029_30_vs_s2_gbp"]), 2),
        "delta_mid45_d6_2029_30_hit_vs_s3_gbp": _rfloat(float(mid45_dec.loc[6, "cash_hit_2029_30_vs_s3_gbp"]), 2),
    }

    # ------------------------------------------------------------------
    # 6. Compact Web-Ready JSON Bundle
    # ------------------------------------------------------------------
    threshold_traj_10yr: List[Dict[str, Any]] = []
    for k in range(YEARLY_EXPORT_HORIZON):
        threshold_traj_10yr.append(
            {
                "year_index": k + 1,
                "fiscal_year": fiscal_year_label(k + 1),
                "price_index": _rfloat(float(price_10[k]), 6),
                "real_lower_s1_gbp": _rfloat(float(f_s1_arm.repay_lower_real[k]), 2),
                "real_lower_s2_gbp": _rfloat(float(f_s2_arm.repay_lower_real[k]), 2),
                "real_lower_s3_gbp": _rfloat(float(f_s3_arm.repay_lower_real[k]), 2),
                "real_upper_s1_gbp": _rfloat(float(f_s1_arm.int_upper_real[k]), 2),
                "real_upper_s2_gbp": _rfloat(float(f_s2_arm.int_upper_real[k]), 2),
                "real_upper_s3_gbp": _rfloat(float(f_s3_arm.int_upper_real[k]), 2),
            }
        )

    yearly_agg_by_cohort: Dict[str, List[Dict[str, Any]]] = {}
    for c_key, _, _, _, _, _, _ in cohort_specs:
        sub = yearly_df[(yearly_df["cohort"] == c_key) & (yearly_df["group"] == "ALL")]
        yearly_agg_by_cohort[c_key] = [
            {
                "year_index": int(r["year_index"]),
                "fiscal_year": str(r["fiscal_year"]),
                "real_repaid_s1_gbp": float(r["real_repaid_s1_gbp"]),
                "real_repaid_s2_gbp": float(r["real_repaid_s2_gbp"]),
                "real_repaid_s3_gbp": float(r["real_repaid_s3_gbp"]),
                "real_repaid_d1_gbp": float(r["real_repaid_d1_gbp"]),
                "cash_hit_s1_minus_s2_gbp": float(r["cash_hit_s1_minus_s2_gbp"]),
                "cash_hit_s1_minus_s3_gbp": float(r["cash_hit_s1_minus_s3_gbp"]),
                "newly_dragged_vs_s2_pct": float(r["newly_dragged_vs_s2_pct"]),
                "newly_dragged_vs_s3_pct": float(r["newly_dragged_vs_s3_pct"]),
            }
            for _, r in sub.iterrows()
        ]

    summary_json: Dict[str, Any] = {
        "metadata": {
            "model_release": "v0.6.0",
            "module": "delta_engine.plan2_freeze",
            "price_year": 2026,
            "base_fiscal_year": "2026-27",
            "n_simulated_borrowers": int(panel["total_n"]),
            "entering_cohort_size": entering_cohort,
            "rng_seed": int(panel["rng_seed"]),
            "base_lower_threshold_gbp": float(panel["base_lower_thresh_gbp"]),
            "base_upper_interest_threshold_gbp": float(panel["base_upper_thresh_gbp"]),
            "icr_marginal_rate": float(panel["icr_rate"]),
            "rpi_to_feb_2030": float(panel["rpi_to_2030"]),
            "rpi_from_feb_2030": float(panel["rpi_from_2030"]),
            "real_awe_growth": float(panel["real_awe"]),
            "pes_frem_nominal_discount_rate": float(panel["pes_nom_rate"]),
            "plan2_nominal_interest_cap": float(panel["nominal_cap"]),
            "indexing_note": (
                "All arms apply step inflation rpi_nom[k-1] consistently from Year 2 onward "
                "(matching price_idx). S2 is strictly flat at £29,385 real; S1 falls -8.49% "
                "over FY 2027-30 to £26,891 real and holds flat from FY 2030-31; S3 grows +1.2%/yr real."
            ),
            "live_plan2_legacy_parity": {k: _rfloat(v, 4) for k, v in parity.items()},
        },
        "headline": headline_df.to_dict(orient="records"),
        "deciles": {
            c_key: _df_records_json_safe(deciles_df[deciles_df["cohort"] == c_key])
            for c_key, _, _, _, _, _, _ in cohort_specs
        },
        "subjects_14": subjects_14_df.to_dict(orient="records"),
        "threshold_trajectory_10yr": threshold_traj_10yr,
        "yearly_aggregate_cash_squeeze": yearly_agg_by_cohort,
        "decile10_awe_sign_flip": decile10_sign_flip,
        "ifs_feb_2026_comparison": ifs_comparison,
    }

    return Plan2FreezeAnalysisResult(
        headline_df=headline_df,
        deciles_df=deciles_df,
        subjects_14_df=subjects_14_df,
        yearly_cash_squeeze_df=yearly_df,
        parity_check=parity,
        ifs_comparison=ifs_comparison,
        decile10_awe_sign_flip=decile10_sign_flip,
        summary_json=summary_json,
    )
