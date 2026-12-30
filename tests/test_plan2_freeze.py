"""Automated verification tests for the standalone Plan 2 threshold freeze module."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

from delta_engine.icr_core import simulate_icr_cohort
from delta_engine.plan2_freeze import (
    Plan2FreezeAnalysisResult,
    _generate_shared_plan2_panel,
    _simulate_plan2_panel,
    build_threshold_indices,
    run_plan2_freeze_analysis,
    verify_live_plan2_parity,
)
from delta_engine.schemas import load_config_bundle
from delta_engine.student_finance import _plan2_tapered_nominal_interest

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs" / "plan2_freeze"


def _assert_no_nan_or_inf_in_json(obj: Any, path: str = "root") -> None:
    """Recursively assert zero NaN or infinite float values in a JSON object."""
    if isinstance(obj, float):
        assert math.isfinite(obj), f"Non-finite float at {path}: {obj}"
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _assert_no_nan_or_inf_in_json(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            _assert_no_nan_or_inf_in_json(item, f"{path}[{i}]")


@pytest.fixture(scope="module")
def cfg():
    return load_config_bundle(ROOT / "config")


@pytest.fixture(scope="module")
def freeze_result(cfg) -> Plan2FreezeAnalysisResult:
    return run_plan2_freeze_analysis(cfg)


def test_exact_live_plan2_parity_with_locked_v060(cfg) -> None:
    """Reproducing student_finance.py's legacy Plan 2 indexing matches locked 38.33% RAB / 52.80% D.99."""
    panel = _generate_shared_plan2_panel(cfg)
    parity = verify_live_plan2_parity(cfg, panel=panel)

    assert abs(parity["mean_principal_gbp"] - 52_000.0) < 0.5
    assert round(parity["dfe_frem_rab_pct"], 2) == 38.33
    assert round(parity["ons_d99_pct"], 2) == 52.80
    assert round(parity["dfe_ons_gap_pp"], 2) == 14.47
    assert round(parity["full_repayment_share_pct"], 1) == 19.3
    assert round(parity["cohort_dfe_rab_outlay_bn"], 2) == 8.97

    # Direct equivalence check against shared icr_core.simulate_icr_cohort()
    h = int(panel["plan2_writeoff_years"])
    rpi_h = panel["rpi_nom_58"][:h]
    price_h = panel["price_idx_58"][:h]
    disc_pes_h = panel["disc_pes_nom_58"][:h]
    earn_nom_h = panel["earnings_real_58"][:, :h] * price_h.reshape(1, -1)
    legacy_idx = build_threshold_indices(
        horizon_years=h,
        rpi_nom=rpi_h,
        real_awe_growth=panel["real_awe"],
        mode="enacted_freeze",
        freeze_end_year_1idx=panel["freeze_end_year_1idx"],
        legacy_student_finance_indexing=True,
    )
    low_nom = panel["base_lower_thresh_gbp"] * legacy_idx
    up_nom = panel["base_upper_thresh_gbp"] * legacy_idx
    int_mat = _plan2_tapered_nominal_interest(
        earnings_nom=earn_nom_h,
        lower_thresholds_nom=low_nom,
        upper_thresholds_nom=up_nom,
        indicative_rpi_nom=rpi_h,
        spread_min=panel["spread_min"],
        spread_max=panel["spread_max"],
        nominal_cap=panel["nominal_cap"],
    )
    ons_disc = np.cumprod(1.0 / (1.0 + int_mat), axis=1)

    icr_res = simulate_icr_cohort(
        principals_gbp=panel["plan2_principals"],
        earnings_matrix_gbp=earn_nom_h,
        thresholds_by_year_gbp=low_nom,
        icr_marginal_rate=panel["icr_rate"],
        contractual_real_interest=int_mat,
        discount_factors_by_basis={"pes_frem_budgeting": disc_pes_h, "ons_contractual_d99": ons_disc},
        writeoff_after_year=h,
        rng=np.random.default_rng(panel["rng_seed"] + 314),
        death_year_by_borrower=panel["death_years"],
    )
    panel_res = _simulate_plan2_panel(
        cohort_key="parity_check",
        scenario_key="S1_legacy_idx",
        scenario_label="Parity check",
        principals_gbp=panel["plan2_principals"],
        earnings_nom_gbp=earn_nom_h,
        weights=panel["weights"],
        death_years=panel["death_years"],
        price_idx=price_h,
        rpi_nom=rpi_h,
        disc_pes_nom=disc_pes_h,
        repay_lower_nom=low_nom,
        int_lower_nom=low_nom,
        int_upper_nom=up_nom,
        icr_rate=panel["icr_rate"],
        spread_min=panel["spread_min"],
        spread_max=panel["spread_max"],
        nominal_cap=panel["nominal_cap"],
        term_years=h,
    )
    assert np.allclose(
        panel_res.borrower_pv_pes_gbp, icr_res.borrower_pv_by_basis_gbp["pes_frem_budgeting"], atol=1e-8
    )
    assert np.allclose(
        panel_res.borrower_pv_ons_d99_gbp, icr_res.borrower_pv_by_basis_gbp["ons_contractual_d99"], atol=1e-8
    )
    assert np.array_equal(panel_res.borrower_writeoff_flag, icr_res.borrower_writeoff_flag)


CLEARANCE_YEAR_COLS = {
    "median_clear_yrs_s1",
    "median_clear_yrs_s2",
    "median_clear_yrs_s3",
    "mean_clear_yrs_s1",
    "mean_clear_yrs_s2",
    "mean_clear_yrs_s3",
}


def test_zero_nans_or_infs_in_dataframes_and_exports(freeze_result: Plan2FreezeAnalysisResult) -> None:
    """Assert zero NaN/inf in all monetary/share outputs and valid NaN/null-only empty clearance slices."""
    for name, df in [
        ("headline_df", freeze_result.headline_df),
        ("deciles_df", freeze_result.deciles_df),
        ("subjects_14_df", freeze_result.subjects_14_df),
        ("yearly_cash_squeeze_df", freeze_result.yearly_cash_squeeze_df),
    ]:
        num_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c not in CLEARANCE_YEAR_COLS]
        num = df[num_cols].to_numpy(dtype=np.float64)
        assert np.all(np.isfinite(num)), f"Non-finite value found in {name} non-clearance columns"
        # Clearance-year columns may contain NaN only when zero borrowers clear, never +/-inf
        clr_cols = [c for c in df.columns if c in CLEARANCE_YEAR_COLS]
        if clr_cols:
            clr_vals = df[clr_cols].to_numpy(dtype=np.float64)
            assert not np.any(np.isinf(clr_vals)), f"Infinite value found in {name} clearance columns"

    _assert_no_nan_or_inf_in_json(freeze_result.summary_json)

    csv_names = [
        "plan2_freeze_headline.csv",
        "plan2_freeze_deciles.csv",
        "plan2_freeze_subjects_14.csv",
        "plan2_freeze_yearly_cash_squeeze.csv",
    ]
    for csv_name in csv_names:
        path = OUT_DIR / csv_name
        assert path.exists(), f"Expected exported CSV missing: {path}"
        df_disk = pd.read_csv(path)
        num_cols = [c for c in df_disk.select_dtypes(include=[np.number]).columns if c not in CLEARANCE_YEAR_COLS]
        num_disk = df_disk[num_cols].to_numpy(dtype=np.float64)
        assert np.all(np.isfinite(num_disk)), f"Non-finite value in exported CSV {csv_name}"
        clr_cols = [c for c in df_disk.columns if c in CLEARANCE_YEAR_COLS]
        if clr_cols:
            clr_disk = df_disk[clr_cols].to_numpy(dtype=np.float64)
            assert not np.any(np.isinf(clr_disk)), f"Infinite value in exported CSV {csv_name} clearance columns"

    json_path = OUT_DIR / "plan2_freeze_summary_v0.6.0.json"
    assert json_path.exists(), f"Expected exported JSON missing: {json_path}"
    loaded = json.loads(json_path.read_text(encoding="utf-8"))
    _assert_no_nan_or_inf_in_json(loaded)


def test_clearance_years_exclude_mortality_and_null_when_zero_full_repayers(
    cfg,
    freeze_result: Plan2FreezeAnalysisResult,
) -> None:
    """Regression test: mortality write-offs never count as clearances, and 0% full-repay slices emit NaN / null."""
    # 1. Borrower-level direct check: synthetic borrowers dying with unpaid balance must have NaN cleared_year
    n = 4
    h = 10
    principals = np.array([50_000.0, 50_000.0, 5_000.0, 50_000.0])
    # Borrower 0: zero earnings, dies at year 3 -> mortality write-off
    # Borrower 1: low earnings, survives to term write-off at year 10 -> term write-off
    # Borrower 2: high earnings, clears in year 2 while alive -> surviving full repayer
    # Borrower 3: zero earnings, dies at year 1 -> mortality write-off
    earnings = np.zeros((n, h), dtype=np.float64)
    earnings[1, :] = 35_000.0
    earnings[2, :] = 100_000.0
    deaths = np.array([3, 50, 50, 1], dtype=np.int32)
    weights = np.full(n, 0.25, dtype=np.float64)
    rpi = np.full(h, 0.02, dtype=np.float64)
    pidx = np.ones(h, dtype=np.float64)
    disc = (1.0245) ** (-np.arange(1, h + 1, dtype=np.float64))
    low_t = np.full(h, 29_385.0, dtype=np.float64)
    up_t = np.full(h, 52_885.0, dtype=np.float64)

    syn = _simulate_plan2_panel(
        cohort_key="synthetic_mortality_test",
        scenario_key="S1_test",
        scenario_label="Synthetic mortality regression",
        principals_gbp=principals,
        earnings_nom_gbp=earnings,
        weights=weights,
        death_years=deaths,
        price_idx=pidx,
        rpi_nom=rpi,
        disc_pes_nom=disc,
        repay_lower_nom=low_t,
        int_lower_nom=low_t,
        int_upper_nom=up_t,
        icr_rate=0.09,
        spread_min=0.0,
        spread_max=0.03,
        nominal_cap=0.06,
        term_years=h,
    )
    assert syn.borrower_writeoff_flag[0] == 1.0 and np.isnan(syn.borrower_years_to_clear[0])
    assert syn.borrower_writeoff_flag[1] == 1.0 and np.isnan(syn.borrower_years_to_clear[1])
    assert syn.borrower_writeoff_flag[2] == 0.0 and syn.borrower_years_to_clear[2] == 1.0
    assert syn.borrower_writeoff_flag[3] == 1.0 and np.isnan(syn.borrower_years_to_clear[3])

    # 2. Full production panel check: zero mortality-cancelled or written-off borrowers get a clearance year
    dec_df = freeze_result.deciles_df
    dec_json = freeze_result.summary_json["deciles"]
    for _, row in dec_df.iterrows():
        c_key = str(row["cohort"])
        d_num = int(row["decile"])
        term_yrs = float(row["term_years"])
        j_row = next(r for r in dec_json[c_key] if int(r["decile"]) == d_num)

        for arm in ("s1", "s2", "s3"):
            fr_pct = float(row[f"full_repay_{arm}_pct"])
            med_val = row[f"median_clear_yrs_{arm}"]
            mean_val = row[f"mean_clear_yrs_{arm}"]
            j_med = j_row[f"median_clear_yrs_{arm}"]
            j_mean = j_row[f"mean_clear_yrs_{arm}"]

            if fr_pct == 0.0:
                assert pd.isna(med_val), f"{c_key} D{d_num} {arm}: expected NaN median_clear_yrs, got {med_val}"
                assert pd.isna(mean_val), f"{c_key} D{d_num} {arm}: expected NaN mean_clear_yrs, got {mean_val}"
                assert j_med is None, f"{c_key} D{d_num} {arm}: expected null JSON median_clear_yrs, got {j_med}"
                assert j_mean is None, f"{c_key} D{d_num} {arm}: expected null JSON mean_clear_yrs, got {j_mean}"
            else:
                assert 1.0 <= float(med_val) <= term_yrs
                assert 1.0 <= float(mean_val) <= term_yrs
                assert j_med is not None and 1.0 <= float(j_med) <= term_yrs
                assert j_mean is not None and 1.0 <= float(j_mean) <= term_yrs

    # Specifically assert Deciles 1 and 2 in fresh_30yr have 0.0% full repayment and NaN/null clearance years
    d12_fresh = dec_df[(dec_df["cohort"] == "fresh_30yr") & (dec_df["decile"].isin([1, 2]))]
    assert (d12_fresh["full_repay_s1_pct"] == 0.0).all()
    assert d12_fresh["median_clear_yrs_s1"].isna().all()
    assert d12_fresh["mean_clear_yrs_s1"].isna().all()


def test_exact_decomposition_additivity_across_every_decile_and_subject(
    freeze_result: Plan2FreezeAnalysisResult,
) -> None:
    """(S1 - S2) == (D1 - S2) + (S1 - D1) to floating-point tolerance across all deciles and subjects."""
    dec = freeze_result.deciles_df
    assert len(dec) == 30  # 3 cohorts x 10 deciles
    lhs = dec["extra_lifetime_s1_minus_s2_gbp"].to_numpy(dtype=np.float64)
    rhs = (
        dec["extra_lifetime_d1_minus_s2_gbp"].to_numpy(dtype=np.float64)
        + dec["extra_lifetime_s1_minus_d1_gbp"].to_numpy(dtype=np.float64)
    )
    assert np.allclose(lhs, rhs, atol=1e-9, rtol=0.0)

    subj = freeze_result.subjects_14_df
    assert len(subj) == 14
    s_lhs = subj["extra_lifetime_s1_minus_s2_gbp"].to_numpy(dtype=np.float64)
    s_rhs = (
        subj["extra_lifetime_d1_minus_s2_gbp"].to_numpy(dtype=np.float64)
        + subj["extra_lifetime_s1_minus_d1_gbp"].to_numpy(dtype=np.float64)
    )
    assert np.allclose(s_lhs, s_rhs, atol=1e-9, rtol=0.0)


def test_economic_directionality_and_threshold_identities(
    freeze_result: Plan2FreezeAnalysisResult,
) -> None:
    """Verify S1 > S2 > S3 ordering, strictly positive D3-D6 penalties, and clean threshold trajectories."""
    hl = freeze_result.headline_df
    for cohort_key in ("fresh_30yr", "midcareer_22yr_45k", "midcareer_22yr_52k"):
        sub = hl[hl["cohort"] == cohort_key].set_index("scenario")
        assert (
            sub.loc["S1_enacted_freeze", "mean_real_lifetime_repaid_gbp"]
            > sub.loc["S2_unfrozen_rpi", "mean_real_lifetime_repaid_gbp"]
            > sub.loc["S3_awe_2010", "mean_real_lifetime_repaid_gbp"]
        )
        # DfE RAB moves inversely to repayment: S1 < S2 < S3
        assert (
            sub.loc["S1_enacted_freeze", "dfe_frem_rab_pct"]
            < sub.loc["S2_unfrozen_rpi", "dfe_frem_rab_pct"]
            < sub.loc["S3_awe_2010", "dfe_frem_rab_pct"]
        )

    # Middle lifetime earnings deciles (D3-D6) face strictly positive lifetime penalty under both S1-S2 and S1-S3
    dec = freeze_result.deciles_df
    for cohort_key in ("fresh_30yr", "midcareer_22yr_45k", "midcareer_22yr_52k"):
        mid_dec = dec[(dec["cohort"] == cohort_key) & (dec["decile"].isin([3, 4, 5, 6]))]
        assert (mid_dec["extra_lifetime_s1_minus_s2_gbp"] > 0.0).all()
        assert (mid_dec["extra_lifetime_s1_minus_s3_gbp"] > 0.0).all()

    # Consistent threshold trajectories across 2026-27 to 2035-36
    yr_all = freeze_result.yearly_cash_squeeze_df
    traj = yr_all[(yr_all["cohort"] == "fresh_30yr") & (yr_all["group"] == "ALL")].sort_values("year_index")
    # S2 strictly flat at £29,385 in constant 2026 prices
    assert np.allclose(traj["real_lower_thresh_s2_gbp"].to_numpy(), 29_385.0, atol=0.05)
    # S1 falls across Years 1-4 (2026-27 to 2029-30) and stays strictly flat in real terms from Year 4 onward
    s1_low = traj["real_lower_thresh_s1_gbp"].to_numpy()
    assert s1_low[0] > s1_low[1] > s1_low[2] > s1_low[3]
    assert np.allclose(s1_low[3:], s1_low[3], atol=0.05)
    # S3 strictly increasing in real terms (+1.2%/yr)
    s3_low = traj["real_lower_thresh_s3_gbp"].to_numpy()
    assert np.all(np.diff(s3_low) > 0.0)
    # Year 1 (2026-27) base year has identical £0.00 cash difference across arms
    assert float(traj.iloc[0]["cash_hit_s1_minus_s2_gbp"]) == 0.0
    assert float(traj.iloc[0]["cash_hit_s1_minus_s3_gbp"]) == 0.0


def test_decile10_interest_compounding_dynamics_and_ifs_metadata(
    freeze_result: Plan2FreezeAnalysisResult,
) -> None:
    """Verify Decile 10 compounding mechanics and non-failing IFS Feb 2026 benchmark metadata."""
    dec = freeze_result.deciles_df
    d10_fresh = dec[(dec["cohort"] == "fresh_30yr") & (dec["decile"] == 10)].iloc[0]
    d10_mid45 = dec[(dec["cohort"] == "midcareer_22yr_45k") & (dec["decile"] == 10)].iloc[0]

    # Repayment freeze alone (D1 - S2) saves Decile 10 high earners real interest via faster amortisation
    assert float(d10_fresh["extra_lifetime_d1_minus_s2_gbp"]) < 0.0
    assert float(d10_fresh["extra_lifetime_s1_minus_d1_gbp"]) > 0.0
    assert float(d10_fresh["extra_lifetime_s1_minus_s2_gbp"]) < 0.0
    # Mid-career D10 (99.5% full clearance) exhibits the clear negative sign flip under S1 - S3
    assert float(d10_mid45["extra_lifetime_s1_minus_s3_gbp"]) < 0.0
    assert freeze_result.decile10_awe_sign_flip["midcareer_22yr_45k_d10_negative_under_s3"] is True

    # IFS Feb 2026 sense-check metadata populated cleanly (non-failing calibration reference)
    ifs = freeze_result.ifs_comparison
    assert ifs["delta_fresh_30yr_mean_s1_minus_s3_gbp"] > 0.0
    assert ifs["delta_fresh_30yr_d3_d4_mean_s1_minus_s3_gbp"] > 0.0
    assert ifs["delta_statutory_2029_30_hit_above_thresh_vs_s2_gbp"] > 0.0
