"""v0.4.0 Accounting, Split-Spec S.11001 SPTSA, Hybrid Option T1-B & Barnett Reconciliation Tests."""

from __future__ import annotations

import pytest

from delta_engine.accounting import verify_psnb_identity
from delta_engine.fiscal_reconciler import SCORECARD_HORIZONS, run_full_delta_pipeline
from delta_engine.pbsa_capital import (
    BOTTOM_UP_OPEX_SCHEDULE,
    CUMULATIVE_ACTIVE_BEDS_Y1_Y9_K,
    INITIAL_TURNKEY_FFE_SCHEDULE,
    MODEL_C2_CATERING_HUB_MEMO,
    OPEX_LONDON_TOTAL_GBP,
    OPEX_NATIONAL_TOTAL_GBP,
    SINKING_FUND_LIFECYCLE_SPEC,
    SPLIT_SPEC_TOTAL_BEDS,
    SPLIT_SPEC_TOTAL_CAPEX_BN,
    SUMMER_REVENUE_SCHEDULE,
    TIER1A_ACTIVE_TRANSFER_RAMP_Y1_Y9,
    TIER1A_RETROFIT_BEDS,
    TIER1A_RETROFIT_CAPEX_BN,
    TIER1A_RETROFIT_COMPLETION_RAMP_Y1_Y9,
    TIER1B_T3_TURNKEY_ACQ_RAMP_Y1_Y9,
    TIER1B_T3_TURNKEY_BEDS,
    TIER1B_T3_TURNKEY_CAPEX_BN,
    TIER2_NEW_BUILD_BEDS,
    TIER2_NEW_BUILD_CAPEX_BN,
    TIER2_NEW_BUILD_RAMP_Y1_Y9,
    UNPLACED_Y1_Y9_K,
    compute_s11001_consolidation_summary,
    run_pbsa_capital_engine,
)
from delta_engine.schemas import load_config_bundle
from delta_engine.student_finance import compute_option_t1b_transition


def test_v040_split_spec_beds_capex_and_decoupled_ramps_exact() -> None:
    """Assert Split-Spec bed sum == 1,020,000, CapEx == £84.72bn, and decoupled ramps sum identically."""
    assert TIER2_NEW_BUILD_BEDS == 800_000
    assert TIER1A_RETROFIT_BEDS == 180_000
    assert TIER1B_T3_TURNKEY_BEDS == 40_000
    assert SPLIT_SPEC_TOTAL_BEDS == 1_020_000

    assert abs(TIER2_NEW_BUILD_CAPEX_BN - 73.60) < 1e-9
    assert abs(TIER1A_RETROFIT_CAPEX_BN - 7.92) < 1e-9
    assert abs(TIER1B_T3_TURNKEY_CAPEX_BN - 3.20) < 1e-9
    assert abs(SPLIT_SPEC_TOTAL_CAPEX_BN - 84.72) < 1e-9

    assert sum(TIER1A_ACTIVE_TRANSFER_RAMP_Y1_Y9) == 180
    assert sum(TIER1A_RETROFIT_COMPLETION_RAMP_Y1_Y9) == 180
    assert sum(TIER1B_T3_TURNKEY_ACQ_RAMP_Y1_Y9) == 40
    assert sum(TIER2_NEW_BUILD_RAMP_Y1_Y9) == 800
    assert CUMULATIVE_ACTIVE_BEDS_Y1_Y9_K == [150, 245, 353, 471, 603, 735, 857, 954, 1020]
    assert UNPLACED_Y1_Y9_K == [870, 775, 667, 549, 417, 285, 163, 66, 0]
    assert sum(UNPLACED_Y1_Y9_K) == 3_792

    # Separate Model C2 Catering Hub memo
    assert abs(MODEL_C2_CATERING_HUB_MEMO["capex_m_gbp"] - 561.0) < 1e-9
    assert MODEL_C2_CATERING_HUB_MEMO["dscr_pct"] >= 113.0


def test_v040_bottom_up_opex_ffe_and_sinking_fund_sums() -> None:
    """Assert OPEX bottom-up items sum to £1,900 National & £2,400 London, and FF&E sums to £3,200/bed."""
    nat_sum = sum(r["national_gbp_per_bed"] for r in BOTTOM_UP_OPEX_SCHEDULE)
    lon_sum = sum(r["london_gbp_per_bed"] for r in BOTTOM_UP_OPEX_SCHEDULE)
    assert abs(nat_sum - 1_900.0) < 1e-9
    assert abs(lon_sum - 2_400.0) < 1e-9
    assert abs(OPEX_NATIONAL_TOTAL_GBP - 1_900.0) < 1e-9
    assert abs(OPEX_LONDON_TOTAL_GBP - 2_400.0) < 1e-9

    bed_ffe = sum(INITIAL_TURNKEY_FFE_SCHEDULE["bedroom_items_per_bed_gbp"].values())
    kit_ffe = sum(INITIAL_TURNKEY_FFE_SCHEDULE["shared_kitchen_lounge_items_per_6bed_flat_gbp"].values())
    assert abs(bed_ffe - 1_850.0) < 1e-9
    assert abs(kit_ffe - 8_100.0) < 1e-9
    assert abs(bed_ffe + kit_ffe / 6.0 - 3_200.0) < 1e-9
    assert abs(SINKING_FUND_LIFECYCLE_SPEC["annual_contribution_per_bed_exact_gbp"] - 863.78) < 1e-9
    assert abs(SINKING_FUND_LIFECYCLE_SPEC["annual_contribution_full_estate_bn"] - 0.8810556) < 1e-6


def test_v040_option_t1b_transition_totals_100pct_and_76pct() -> None:
    """Assert Option T1-B 9-yr cumulative D.99 == £5.19bn (100%) / £3.94bn (76%) & admin == £0.130bn / £0.099bn."""
    res_100 = compute_option_t1b_transition(slc_eligible_share=1.00)
    res_76 = compute_option_t1b_transition(slc_eligible_share=0.76)

    assert abs(res_100.blended_weekly_gap_gbp - 51.59) < 0.01
    assert abs(res_100.annual_credit_per_student_gbp - 2_280.28) < 1.0
    assert abs(res_100.per_100k_gross_credit_m_gbp - 228.0) < 0.1
    assert abs(res_100.per_100k_d99_psni_m_gbp - 136.8) < 0.1
    assert abs(res_100.per_100k_pscbd_admin_m_gbp - 3.42) < 0.05

    assert abs(res_100.cumulative_9yr_d99_psni_bn - 5.19) < 0.01
    assert abs(res_100.cumulative_9yr_pscbd_admin_bn - 0.130) < 0.001
    assert abs(res_100.uk_76pct_memo_9yr_d99_psni_bn - 3.94) < 0.01
    assert abs(res_100.uk_76pct_memo_9yr_pscbd_admin_bn - 0.099) < 0.001
    assert abs(res_76.cumulative_9yr_d99_psni_bn - 3.94) < 0.01
    assert abs(res_76.cumulative_9yr_pscbd_admin_bn - 0.099) < 0.001

    # Strict Years 1-9 sunset on D.99 issuance & admin
    df = res_100.schedule_50yr_df
    assert float(df.loc[df["year"] >= 10, "d99_psni_bn"].max()) == 0.0
    assert float(df.loc[df["year"] >= 10, "pscbd_admin_bn"].max()) == 0.0


def test_v040_s11001_p51c_psnb_neutral_and_nlf_cover_identity() -> None:
    """Assert S.11001 P.51c wedge (+0.390bn early / +0.813bn steady) is strictly PSNB-neutral,
    and 40 bps NLF margin (£0.339bn) + summer surplus (£0.210bn) + sinking fund (£0.881bn) == £1.430bn."""
    s11 = compute_s11001_consolidation_summary()
    assert s11["ons_sector_code"] == "S.11001"
    assert abs(s11["pim_p51c_early_hyperbolic_bn"] - 1.271) < 0.001
    assert abs(s11["pim_p51c_steady_state_bn"] - 1.694) < 0.001
    assert abs(s11["p51c_pscbd_wedge_early_bn"] - 0.390) < 0.001
    assert abs(s11["p51c_pscbd_wedge_steady_bn"] - 0.813) < 0.001
    assert s11["p51c_psnb_net_impact_bn"] == 0.0
    assert abs(s11["nlf_40bps_hra_margin_peak_bn"] - 0.339) < 0.001
    assert abs(s11["nlf_80bps_certainty_memo_bn"] - 0.678) < 0.001
    assert abs(s11["summer_surplus_central_bn"] - 0.2095) < 0.001
    assert abs(s11["consolidated_current_cover_40bps_bn"] - 1.430) < 0.001

    # Verify year-by-year exact PSNB neutrality of PIM P.51c on the active v0.4.0 engine
    cfg = load_config_bundle()
    pbsa = run_pbsa_capital_engine(cfg, spec_override="split_spec_s11001_v040")
    assert abs(pbsa.total_capex_program_bn - 84.72) < 1e-6
    df = pbsa.schedule_50yr_df
    assert abs(float(df["gross_capex_bn"].sum()) - 84.72) < 1e-6
    assert float(df.loc[df["year"] == 50, "closing_pwlb_debt_bn"].iloc[0]) == 0.0

    for _, row in df.iterrows():
        # PSNB = PSCBD + PSNI must equal cash-basis (consolidated_gilt_int - ebitda + gross_capex + lifecycle_draw)
        # proving +P.51c in PSCBD and -P.51c in PSNI cancel identically to £0.0bn!
        psnb_from_agg = float(row["pbsa_pscbd_bn"]) + float(row["pbsa_psni_bn"])
        psnb_cash_identity = (
            float(row["consolidated_gilt_interest_bn"])
            - float(row["ebitda_bn"])
            + float(row["gross_capex_bn"])
            + float(row["lifecycle_capex_draw_bn"])
        )
        assert abs(psnb_from_agg - float(row["pbsa_psnb_bn"])) < 1e-12
        assert abs(psnb_from_agg - psnb_cash_identity) < 1e-12


def test_v040_standalone_he_f1_f2_and_barnett_reconciliation() -> None:
    """Assert Standalone HE F1/F2 exact PSCBD + PSNI == PSNB, zero L1 credits & Barnett audit."""
    cfg = load_config_bundle()
    res = run_full_delta_pipeline(cfg, fast_mode=True)

    he50 = res.he_standalone_50yr_df
    assert len(he50) == 50
    assert len(res.he_standalone_f1_df) == 5
    assert tuple(res.he_standalone_f2_df["year"].tolist()) == SCORECARD_HORIZONS

    for _, r in he50.iterrows():
        verify_psnb_identity(float(r["he_pscbd_ex_bn"]), float(r["he_psni_ex_bn"]), float(r["he_psnb_ex_bn"]))
        assert float(r["ledger1_unverified_prevention_bn"]) == 0.0

    # Verify Choice B Uni Grants Barnett consequential = 19.86% of +£1.921bn == ~+£0.382bn/yr steady-state
    audit = res.barnett_reconciliation_audit
    assert audit["include_rdel_barnett_in_active_ledger1"] is True
    assert abs(audit["yr5_rdel_barnett_uni_grants_bn"] - 0.382) < 0.005
    assert audit["yr5_rdel_barnett_total_bn"] > audit["yr5_rdel_barnett_uni_grants_bn"]

    # Confirm explicit RDEL Barnett adds exact positive delta between excl_barnett and incl_barnett PSCBD
    pa = audit["portfolios"]["portfolio_a"]
    assert pa["incl_barnett_yr5_post_tax_pscbd_bn"] > pa["excl_barnett_yr5_post_tax_pscbd_bn"] + 0.90
