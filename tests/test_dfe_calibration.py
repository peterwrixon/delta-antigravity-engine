"""DfE July 2026 (`2025-26`) Unified 14-Subject Student Finance Calibration & v0.3.2 QA Checks."""

from __future__ import annotations

import copy
from typing import get_args

from delta_engine.schemas import StudentReformArm, load_config_bundle
from delta_engine.student_finance import UNIFIED_14_SUBJECTS, run_student_finance_engine


def test_dfe_july_2026_plan5_all_four_benchmarks_and_plan2() -> None:
    """Verify unified 14-subject cohort hits ALL FOUR DfE July 2026 Plan 5 benchmarks + Plan 2:
      1. Plan 5 weighted mean principal: £45,190 (±£100)
      2. Plan 5 HMT PES (2025) 09 FReM RAB: 33% (±1.5pp)
      3. Plan 5 full repayment share: 55% (±3pp)
      4. Plan 5 Lifetime Earnings Decile 1 repayment share: ~8% (±3pp)
      5. Plan 2 baseline: £52,000 mean balance & 39% (±1.5pp) RAB
    """
    cfg = load_config_bundle()
    sf = run_student_finance_engine(cfg, n_total=20_000)

    print("\n=== DfE July 2026 Unified 14-Subject Calibration Printout (v0.3.2) ===")
    print(f"Plan 5 Weighted Mean Principal:   £{sf.plan5_weighted_mean_principal_gbp:,.2f} (target £45,190)")
    print(f"Plan 5 PES (2025) 09 FReM RAB:    {sf.plan5_weighted_rab_ifrs9 * 100:.2f}% (target 33.0% ± 1.5pp)")
    print(f"Plan 5 Full Repayment Share:      {sf.plan5_full_repayment_share * 100:.2f}% (target 55.0% ± 3.0pp)")
    print(
        f"Plan 5 Decile 1 Repayment Share:  {sf.plan5_decile1_repayment_share * 100:.2f}% "
        f"(£{sf.plan5_decile1_mean_repayment_gbp:,.0f}; target ~8.0% ± 3.0pp)"
    )
    print(f"Plan 2 Weighted Mean Principal:   £{sf.plan2_weighted_mean_principal_gbp:,.2f} (target £52,000)")
    print(f"Plan 2 PES (2025) 09 FReM RAB:    {sf.plan2_weighted_rab_ifrs9 * 100:.2f}% (target 39.0% ± 1.5pp)")

    assert abs(sf.plan5_weighted_mean_principal_gbp - 45_190.0) <= 100.0
    assert abs(sf.plan5_weighted_rab_ifrs9 - 0.33) <= 0.015
    assert abs(sf.plan5_full_repayment_share - 0.55) <= 0.03
    assert abs(sf.plan5_decile1_repayment_share - 0.08) <= 0.03

    assert abs(sf.plan2_weighted_mean_principal_gbp - 52_000.0) <= 100.0
    assert abs(sf.plan2_weighted_rab_ifrs9 - 0.39) <= 0.015

    # Economic / Social CBA Memo (STPR 3.0%/2.5%) must exceed PES FReM financial RAB
    assert sf.active_arm_social_cba_npv_gap_stpr > sf.active_arm_rab_ifrs9


def test_frem_reform_arms_no_negative_rab_and_interest_switch() -> None:
    """Verify REF-FREM-35, REF-FREM-40, and REF-FREM-SPA never produce negative RAB."""
    cfg = load_config_bundle()
    sf = run_student_finance_engine(cfg, n_total=12_000)

    for arm_name in ("REF-FREM-35", "REF-FREM-40", "REF-FREM-SPA"):
        row = sf.arms_summary_df.loc[sf.arms_summary_df["arm"] == arm_name].iloc[0]
        assert float(row["rab_pes_frem_budgeting"]) >= 0.0, f"Negative RAB artefact on {arm_name}!"

    # Test switchable `fixed_nominal_override` at high 4.50% nominal contractual interest:
    # Under FReM 2025-26 Ch. 8 Table 8.2 IFRS 9 Interpretation 4, max(intrinsic_IRR, 2.45% nominal)
    # MUST cap fair value at par and prevent negative portfolio RAB!
    sc_hi_int = copy.deepcopy(cfg.scenarios)
    sc_hi_int["student_finance_levers"]["reformed_interest_mode"] = "fixed_nominal_override"
    sc_hi_int["student_finance_levers"]["reformed_nominal_interest_rate"] = 0.045
    sf_hi_int = run_student_finance_engine(cfg.model_copy(update={"scenarios": sc_hi_int}), n_total=10_000)
    spa_hi_rab = float(
        sf_hi_int.arms_summary_df.loc[
            sf_hi_int.arms_summary_df["arm"] == "REF-FREM-SPA", "rab_pes_frem_budgeting"
        ].iloc[0]
    )
    assert spa_hi_rab >= 0.0, f"FReM max(intrinsic_IRR, 2.45% nominal) failed to prevent negative RAB ({spa_hi_rab:.4f})!"


def test_floating_pes_nominal_dfe_ons_convergence_and_full_repayer_zero_rab() -> None:
    """Surgical Patch QA Check:
      1. Layer 0 (Plan 5 unaligned) exhibits a non-zero DfE-ONS valuation gap (>0.5pp),
         and Live Plan 2 exhibits a large positive DfE-ONS gap (ONS D.99 > DfE FReM RAB).
      2. Layers 1, 2, and 3 (floating 2.45% nominal PES alignment) collapse DfE FReM RAB
         and ONS D.99 Transfer Share identically (|DfE RAB - ONS D.99| < 1e-6 -> 0.00pp gap).
      3. Surviving borrowers who repay in full have an exact 0.00% RAB charge on Layer 1 and Layer 3.
    """
    cfg = load_config_bundle()
    sf = run_student_finance_engine(cfg, n_total=15_000)
    wf = sf.waterfall_df.set_index("layer_id")

    # 1. Non-zero baseline accounting wedge on Layer 0 (Plan 5) and Live Plan 2
    l0_dfe = float(wf.loc["Layer_0_Plan5", "rab_pes_frem"])
    l0_ons = float(wf.loc["Layer_0_Plan5", "ons_d99_transfer"])
    assert abs(l0_dfe - l0_ons) > 0.005, (
        f"Expected non-zero baseline DfE-ONS gap on Layer 0 Plan 5 (>0.5pp), got {(l0_ons - l0_dfe)*100:+.2f}pp"
    )
    p2_dfe = float(wf.loc["Memo_Plan2", "rab_pes_frem"])
    p2_ons = float(wf.loc["Memo_Plan2", "ons_d99_transfer"])
    assert p2_ons > p2_dfe + 0.05, "Expected large positive ONS D.99 > DfE FReM RAB wedge on Plan 2!"

    # 2. Exact 0.00pp DfE-ONS convergence on all floating 2.45% nominal PES-aligned layers
    for lid in ("Layer_1_PES_Alignment", "Layer_2_PBSA", "Layer_3_REF_FREM_40"):
        dfe_r = float(wf.loc[lid, "rab_pes_frem"])
        ons_r = float(wf.loc[lid, "ons_d99_transfer"])
        assert abs(dfe_r - ons_r) < 1e-6, (
            f"{lid}: DfE FReM RAB ({dfe_r:.6f}) != ONS D.99 ({ons_r:.6f})"
        )

    # 3. Exact 0.00% RAB for surviving borrowers who repay in full
    assert abs(sf.layer1_pes_aligned_surviving_full_repayer_rab) < 1e-6
    assert abs(sf.layer3_ref_frem_40_surviving_full_repayer_rab) < 1e-6


def test_unified_14_subjects_trac_identity_reconciliation_and_grat_scorecard() -> None:
    """v0.3.2 QA Checks:
      - Exact 14 subjects summing identically to 450,000 entrants
      - Exact Fee + Direct Uni Grant == Net TRAC Cost across all 14 subjects (Choice B & A)
      - Exact 0.00pp reconciliation between Table 3B lending-weighted RAB and Table 3 Layer 3 RAB
      - Total Core HE Public Subsidy == Cohort RAB Outlay + Direct Uni Grants across all layers
      - GraT + Non-GraT == 1.0 across central, low, and high bounds
    """
    cfg = load_config_bundle()
    sf = run_student_finance_engine(cfg, n_total=15_000)

    # 1. Exact 14 subjects & 450,000 entrants
    subj = sf.subjects_14_df
    assert len(UNIFIED_14_SUBJECTS) == 14
    assert len(subj) == 14
    assert int(subj["entrants"].sum()) == 450_000
    assert abs(float(subj["share_pct"].sum()) - 100.0) < 1e-9

    # 2. Exact Fee + Direct Uni Grant == Net TRAC Cost across all 14 subjects
    for s in UNIFIED_14_SUBJECTS:
        assert abs((s["choice_b_fee_gbp"] + s["choice_b_uni_grant_gbp"]) - s["trac_cost_gbp"]) < 1e-9
        assert abs((s["choice_a_fee_gbp"] + s["choice_a_uni_grant_gbp"]) - s["trac_cost_gbp"]) < 1e-9

    # Check Economics has lower RAB than Creative Arts, and 4B Int. Master's < 4A 3-Yr BSc
    econ_rab = float(subj.loc[subj["code"] == "5", "rab_pes_frem"].iloc[0])
    arts_rab = float(subj.loc[subj["code"] == "10", "rab_pes_frem"].iloc[0])
    sci_3yr_rab = float(subj.loc[subj["code"] == "4A", "rab_pes_frem"].iloc[0])
    sci_4yr_rab = float(subj.loc[subj["code"] == "4B", "rab_pes_frem"].iloc[0])
    assert econ_rab < arts_rab
    assert sci_4yr_rab < sci_3yr_rab

    # 3. Exact 0.00pp reconciliation between Table 3B and Table 3 Layer 3 (`REF-FREM-40`)
    assert abs(float(sf.subject_reconciliation["rab_reconciliation_gap_pp"])) < 1e-6

    # 4. Total Core HE Public Subsidy == Cohort RAB Outlay + Direct Uni Grants across all rows of Table 3
    for _, r in sf.waterfall_df.iterrows():
        expected_sub = float(r["cohort_rab_outlay_bn"]) + float(r["direct_uni_teaching_grants_bn"])
        assert abs(float(r["total_core_he_subsidy_bn"]) - expected_sub) < 1e-9

    # 5. GraT + Non-GraT == 1.0 across central, low, and high incidence bounds
    g = sf.grat_incidence_summary
    assert abs(g["alpha_gen_grat_central"] + g["non_grat_central"] - 1.0) < 1e-9
    assert abs(g["alpha_gen_grat_high"] + g["non_grat_low"] - 1.0) < 1e-9
    assert abs(g["alpha_gen_grat_low"] + g["non_grat_high"] - 1.0) < 1e-9


def test_plan5_upper_deciles_near_full_repayment() -> None:
    """Assert Plan 5 Lifetime Earnings Deciles 8-10 achieve >= 90% real repayment."""
    cfg = load_config_bundle()
    sf = run_student_finance_engine(cfg, n_total=15_000)
    dec = sf.deciles_df
    for d in (8, 9, 10):
        rep_share = float(dec.loc[dec["decile"] == d, "plan5_repayment_share_pes_frem"].iloc[0])
        assert rep_share >= 0.90, f"Plan 5 Decile {d} real repayment share {rep_share:.4f} < 90%"


def test_rpi_default_vs_awe_student_threshold_direction() -> None:
    """Assert REF-FREM-40 (RPI default) RAB < Plan5_Baseline, and AWE raises RAB monotonically."""
    cfg = load_config_bundle()
    sf_rpi = run_student_finance_engine(cfg, n_total=12_000)

    p5_rab = float(sf_rpi.arms_summary_df.loc[sf_rpi.arms_summary_df["arm"] == "Plan5_Baseline", "rab_pes_frem_budgeting"].iloc[0])
    r35_rpi = float(sf_rpi.arms_summary_df.loc[sf_rpi.arms_summary_df["arm"] == "REF-FREM-35", "rab_pes_frem_budgeting"].iloc[0])
    r40_rpi = float(sf_rpi.arms_summary_df.loc[sf_rpi.arms_summary_df["arm"] == "REF-FREM-40", "rab_pes_frem_budgeting"].iloc[0])
    assert r40_rpi < p5_rab, f"REF-FREM-40 (RPI default) RAB {r40_rpi:.4f} must fall below Plan5_Baseline {p5_rab:.4f}"

    sc_awe = copy.deepcopy(cfg.scenarios)
    sc_awe["student_finance_levers"]["reformed_threshold_indexation"] = "awe"
    sf_awe = run_student_finance_engine(cfg.model_copy(update={"scenarios": sc_awe}), n_total=12_000)
    r35_awe = float(sf_awe.arms_summary_df.loc[sf_awe.arms_summary_df["arm"] == "REF-FREM-35", "rab_pes_frem_budgeting"].iloc[0])
    r40_awe = float(sf_awe.arms_summary_df.loc[sf_awe.arms_summary_df["arm"] == "REF-FREM-40", "rab_pes_frem_budgeting"].iloc[0])

    assert r35_awe > r35_rpi, "Switching threshold indexation RPI -> AWE must increase REF-FREM-35 RAB!"
    assert r40_awe > r40_rpi, "Switching threshold indexation RPI -> AWE must increase REF-FREM-40 RAB!"


def test_shared_mortality_monotonicity_spa_upper_bound_and_zero_probate() -> None:
    """v0.3.2 QA Check:
      - Zero REF-LIFELONG-PROBATE or probate fields in active schemas, scenarios, or output tables
      - Overall cohort ordering: REF-FREM-SPA <= REF-FREM-40 <= REF-FREM-35
      - Every single decile d in 1..10: REF-FREM-40[d] <= REF-FREM-35[d]
    """
    assert "REF-LIFELONG-PROBATE" not in get_args(StudentReformArm)
    cfg = load_config_bundle()
    assert "probate_exempt_ringfence_gbp" not in cfg.scenarios["student_finance_levers"]
    assert "probate_marginal_recovery_cap" not in cfg.scenarios["student_finance_levers"]

    sf = run_student_finance_engine(cfg, n_total=15_000)
    assert "REF-LIFELONG-PROBATE" not in sf.arms
    assert all("probate" not in c.lower() for c in sf.arms_summary_df.columns)
    assert all("probate" not in c.lower() for c in sf.deciles_df.columns)
    assert all("probate" not in c.lower() for c in sf.waterfall_df.columns)

    dec = sf.deciles_df
    assert len(dec) == 10
    for d in range(1, 11):
        row = dec.loc[dec["decile"] == d].iloc[0]
        rab_40 = float(row["ref_frem_40_rab_pes_frem"])
        rab_35 = float(row["ref_frem_35_rab_pes_frem"])
        assert rab_40 <= rab_35 + 1e-9, (
            f"Decile {d}: REF-FREM-40 RAB ({rab_40:.6f}) > REF-FREM-35 RAB ({rab_35:.6f})"
        )

    arms_map = {
        str(r["arm"]): float(r["rab_pes_frem_budgeting"])
        for _, r in sf.arms_summary_df.iterrows()
    }
    assert arms_map["REF-FREM-SPA"] <= arms_map["REF-FREM-40"] + 1e-9
    assert arms_map["REF-FREM-40"] <= arms_map["REF-FREM-35"] + 1e-9
    assert sf.ref_frem_spa_saving_vs_40_bn > 0.0
