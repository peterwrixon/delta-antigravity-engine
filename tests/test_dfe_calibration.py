"""DfE July 2026 (`2025-26`) Student Finance Calibration & FReM PES (2025) 09 Verification."""

from __future__ import annotations

import copy
import numpy as np

from delta_engine.schemas import load_config_bundle
from delta_engine.student_finance import run_student_finance_engine


def test_dfe_july_2026_plan5_all_four_benchmarks_and_plan2() -> None:
    """Verify Plan 5 hits ALL FOUR DfE July 2026 benchmarks + Plan 2 baseline simultaneously:
      1. Plan 5 weighted mean principal: £45,190 (±£100)
      2. Plan 5 HMT PES (2025) 09 FReM RAB: 33% (±1.5pp)
      3. Plan 5 full repayment share: 55% (±3pp)
      4. Plan 5 Lifetime Earnings Decile 1 repayment share: ~8% (±3pp)
      5. Plan 2 baseline: £52,000 mean balance & 39% (±1.5pp) RAB
    """
    cfg = load_config_bundle()
    sf = run_student_finance_engine(cfg, n_per_tier=4000)

    print("\n=== DfE July 2026 Calibration Printout ===")
    print(f"Plan 5 Weighted Mean Principal:   £{sf.plan5_weighted_mean_principal_gbp:,.2f} (target £45,190)")
    print(f"Plan 5 PES (2025) 09 FReM RAB:    {sf.plan5_weighted_rab_ifrs9 * 100:.2f}% (target 33.0% ± 1.5pp)")
    print(f"Plan 5 Full Repayment Share:      {sf.plan5_full_repayment_share * 100:.2f}% (target 55.0% ± 3.0pp)")
    print(
        f"Plan 5 Decile 1 Repayment Share:  {sf.plan5_decile1_repayment_share * 100:.2f}% "
        f"(£{sf.plan5_decile1_mean_repayment_gbp:,.0f}; target ~8.0% ± 3.0pp)"
    )
    print(f"Plan 2 Weighted Mean Principal:   £{sf.plan2_weighted_mean_principal_gbp:,.2f} (target £52,000)")
    print(f"Plan 2 PES (2025) 09 FReM RAB:    {sf.plan2_weighted_rab_ifrs9 * 100:.2f}% (target 39.0% ± 1.5pp)")
    for _, row in sf.arms_summary_df.iterrows():
        print(
            f"  Arm {row['arm']:20s} | Principal=£{row['weighted_mean_principal_gbp']:,.0f} | "
            f"PES FReM RAB={row['rab_pes_frem_budgeting']*100:5.2f}% | "
            f"FullRepay={row['full_repayment_share']*100:5.1f}% | "
            f"STPR CBA Memo={row['social_cba_npv_gap_stpr_memo']*100:5.1f}%"
        )

    assert abs(sf.plan5_weighted_mean_principal_gbp - 45_190.0) <= 100.0
    assert abs(sf.plan5_weighted_rab_ifrs9 - 0.33) <= 0.015
    assert abs(sf.plan5_full_repayment_share - 0.55) <= 0.03
    assert abs(sf.plan5_decile1_repayment_share - 0.08) <= 0.03

    assert abs(sf.plan2_weighted_mean_principal_gbp - 52_000.0) <= 100.0
    assert abs(sf.plan2_weighted_rab_ifrs9 - 0.39) <= 0.015

    # Economic / Social CBA Memo (STPR 3.0%/2.5%) must exceed PES FReM financial RAB
    assert sf.active_arm_social_cba_npv_gap_stpr > sf.active_arm_rab_ifrs9


def test_frem_reform_arms_no_negative_rab_and_interest_switch() -> None:
    """Verify REF-FREM-35, REF-FREM-40, and REF-LIFELONG-PROBATE never produce negative RAB."""
    cfg = load_config_bundle()
    sf = run_student_finance_engine(cfg, n_per_tier=2000)

    # All reform arms must have strictly non-negative PES FReM RAB under FReM max(intrinsic, PES) rule
    for arm_name in ("REF-FREM-35", "REF-FREM-40", "REF-LIFELONG-PROBATE"):
        row = sf.arms_summary_df.loc[sf.arms_summary_df["arm"] == arm_name].iloc[0]
        assert float(row["rab_pes_frem_budgeting"]) >= 0.0, f"Negative RAB artefact on {arm_name}!"

    # Test switchable `pes_frem_matched` interest mode AND stress with high 1.5% contractual interest:
    # Even at 1.5% real contractual interest, FReM max(intrinsic, PES) MUST prevent negative RAB!
    sc_matched = copy.deepcopy(cfg.scenarios)
    sc_matched["student_finance_levers"]["reformed_interest_mode"] = "pes_frem_matched"
    sf_matched = run_student_finance_engine(cfg.model_copy(update={"scenarios": sc_matched}), n_per_tier=1500)
    prob_matched_rab = float(
        sf_matched.arms_summary_df.loc[
            sf_matched.arms_summary_df["arm"] == "REF-LIFELONG-PROBATE", "rab_pes_frem_budgeting"
        ].iloc[0]
    )
    assert prob_matched_rab >= 0.0

    sc_hi_int = copy.deepcopy(cfg.scenarios)
    sc_hi_int["student_finance_levers"]["reformed_interest_mode"] = "rpi_plus_0"
    sc_hi_int["student_finance_levers"]["reformed_real_interest_rate"] = 0.015
    sf_hi_int = run_student_finance_engine(cfg.model_copy(update={"scenarios": sc_hi_int}), n_per_tier=1500)
    prob_hi_rab = float(
        sf_hi_int.arms_summary_df.loc[
            sf_hi_int.arms_summary_df["arm"] == "REF-LIFELONG-PROBATE", "rab_pes_frem_budgeting"
        ].iloc[0]
    )
    assert prob_hi_rab >= 0.0, f"FReM max(intrinsic, PES) failed to prevent negative RAB ({prob_hi_rab:.4f})!"


def test_deciles_cah2_and_genuine_first_principles_probate_arm() -> None:
    cfg = load_config_bundle()
    sf = run_student_finance_engine(cfg, n_per_tier=2000)

    # 1. Lifetime Earnings Deciles 1-10
    dec = sf.deciles_df
    assert len(dec) == 10
    assert float(dec.loc[dec["decile"] == 1, "plan5_rab_pes_frem"].iloc[0]) > float(
        dec.loc[dec["decile"] == 10, "plan5_rab_pes_frem"].iloc[0]
    )

    # 2. All 9 CAH2 Net TRAC subject groups dynamically simulated
    cah2 = sf.cah2_df
    assert len(cah2) == 9
    dent_rab = float(cah2.loc[cah2["subject_group"].str.contains("Dentistry"), "simulated_rab_pes_frem"].iloc[0])
    arts_rab = float(cah2.loc[cah2["subject_group"].str.contains("Creative"), "simulated_rab_pes_frem"].iloc[0])
    assert dent_rab < arts_rab

    # 3. Lifelong + 20% Probate generates genuine dated probate inflows and lowers RAB monotonically
    probate_arm = sf.arms["REF-LIFELONG-PROBATE"]
    assert float(np.sum(probate_arm.annual_probate_inflows_gbp)) > 0.0
    rab_35 = float(sf.arms_summary_df.loc[sf.arms_summary_df["arm"] == "REF-FREM-35", "rab_pes_frem_budgeting"].iloc[0])
    rab_40 = float(sf.arms_summary_df.loc[sf.arms_summary_df["arm"] == "REF-FREM-40", "rab_pes_frem_budgeting"].iloc[0])
    rab_prob = float(sf.arms_summary_df.loc[sf.arms_summary_df["arm"] == "REF-LIFELONG-PROBATE", "rab_pes_frem_budgeting"].iloc[0])
    assert 0.0 <= rab_prob < rab_40 < rab_35


def test_plan5_upper_deciles_near_full_repayment() -> None:
    """QA Test #1: Assert Plan 5 Lifetime Earnings Deciles 8-10 achieve >= 90% real repayment."""
    cfg = load_config_bundle()
    sf = run_student_finance_engine(cfg, n_per_tier=4000)
    dec = sf.deciles_df
    for d in (8, 9, 10):
        rep_share = float(dec.loc[dec["decile"] == d, "plan5_repayment_share_pes_frem"].iloc[0])
        assert rep_share >= 0.90, f"Plan 5 Decile {d} real repayment share {rep_share:.4f} < 90%"


def test_rpi_default_vs_awe_student_threshold_direction() -> None:
    """QA Test #2: Assert REF-FREM-40 (RPI default) RAB < Plan5_Baseline, and AWE raises RAB monotonically."""
    cfg = load_config_bundle()
    sf_rpi = run_student_finance_engine(cfg, n_per_tier=2000)

    p5_rab = float(sf_rpi.arms_summary_df.loc[sf_rpi.arms_summary_df["arm"] == "Plan5_Baseline", "rab_pes_frem_budgeting"].iloc[0])
    r35_rpi = float(sf_rpi.arms_summary_df.loc[sf_rpi.arms_summary_df["arm"] == "REF-FREM-35", "rab_pes_frem_budgeting"].iloc[0])
    r40_rpi = float(sf_rpi.arms_summary_df.loc[sf_rpi.arms_summary_df["arm"] == "REF-FREM-40", "rab_pes_frem_budgeting"].iloc[0])
    assert r40_rpi < p5_rab, f"REF-FREM-40 (RPI default) RAB {r40_rpi:.4f} must fall below Plan5_Baseline {p5_rab:.4f}"

    sc_awe = copy.deepcopy(cfg.scenarios)
    sc_awe["student_finance_levers"]["reformed_threshold_indexation"] = "awe"
    sf_awe = run_student_finance_engine(cfg.model_copy(update={"scenarios": sc_awe}), n_per_tier=2000)
    r35_awe = float(sf_awe.arms_summary_df.loc[sf_awe.arms_summary_df["arm"] == "REF-FREM-35", "rab_pes_frem_budgeting"].iloc[0])
    r40_awe = float(sf_awe.arms_summary_df.loc[sf_awe.arms_summary_df["arm"] == "REF-FREM-40", "rab_pes_frem_budgeting"].iloc[0])

    assert r35_awe > r35_rpi, "Switching threshold indexation RPI -> AWE must increase REF-FREM-35 RAB!"
    assert r40_awe > r40_rpi, "Switching threshold indexation RPI -> AWE must increase REF-FREM-40 RAB!"


def test_shared_mortality_decile_monotonicity_and_spa_arm_ordering() -> None:
    """v0.3.1 QA Check #28: Shared CRN mortality enforces strict decile-by-decile dominance
    (`REF-LIFELONG-PROBATE <= REF-FREM-40 <= REF-FREM-35` for every decile d in 1..10),
    overall cohort ordering `REF-LIFELONG-PROBATE <= REF-FREM-SPA <= REF-FREM-40 <= REF-FREM-35`,
    and clean Table 3B CAH2 reconciliation to Table 3.
    """
    cfg = load_config_bundle()
    sf = run_student_finance_engine(cfg, n_per_tier=4000)

    dec = sf.deciles_df
    assert len(dec) == 10
    for d in range(1, 11):
        row = dec.loc[dec["decile"] == d].iloc[0]
        rab_prob = float(row["ref_lifelong_probate_rab_pes_frem"])
        rab_40 = float(row["ref_frem_40_rab_pes_frem"])
        rab_35 = float(row["ref_frem_35_rab_pes_frem"])
        assert rab_prob <= rab_40 + 1e-9, (
            f"Decile {d}: REF-LIFELONG-PROBATE RAB ({rab_prob:.6f}) > REF-FREM-40 RAB ({rab_40:.6f})"
        )
        assert rab_40 <= rab_35 + 1e-9, (
            f"Decile {d}: REF-FREM-40 RAB ({rab_40:.6f}) > REF-FREM-35 RAB ({rab_35:.6f})"
        )

    arms_map = {
        str(r["arm"]): float(r["rab_pes_frem_budgeting"])
        for _, r in sf.arms_summary_df.iterrows()
    }
    assert arms_map["REF-LIFELONG-PROBATE"] <= arms_map["REF-FREM-SPA"] + 1e-9
    assert arms_map["REF-FREM-SPA"] <= arms_map["REF-FREM-40"] + 1e-9
    assert arms_map["REF-FREM-40"] <= arms_map["REF-FREM-35"] + 1e-9
    assert sf.ref_frem_spa_saving_vs_40_bn >= 0.0

    # Table 3B CAH2 columns & reconciliation bridge to Table 3
    assert "living_away_principal_gbp" in sf.cah2_df.columns
    assert "cohort_blended_mean_principal_gbp" in sf.cah2_df.columns
    assert abs(float(sf.cah2_reconciliation["reconciliation_gap_gbp"])) < 2500.0

