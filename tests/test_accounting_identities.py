"""Accounting, fiscal identity, valuation separation, strata conservation & QA tests (v0.3.0)."""

from __future__ import annotations

import copy
from decimal import Decimal
import pytest

from delta_engine.accounting import (
    PublicEntityLeg,
    consolidate_intra_public_transfers,
    green_book_stpr_discount_factors,
    ifrs9_hmt_discount_factors,
    pes_frem_rate_schedule,
    verify_psnb_identity,
)
from delta_engine.fiscal_reconciler import SCORECARD_HORIZONS, run_full_delta_pipeline
from delta_engine.schemas import format_gbp_bn, load_config_bundle
from delta_engine.tax_funding import parse_tax_measures, validate_portfolio_no_double_counting


def test_exact_psnb_identity_and_zero_plugs_across_all_50_years() -> None:
    cfg = load_config_bundle()
    res = run_full_delta_pipeline(cfg, fast_mode=True)

    df = res.ledger1_50yr_df
    assert len(df) == 50
    for _, row in df.iterrows():
        verify_psnb_identity(float(row["pre_tax_pscbd_bn"]), float(row["psni_bn"]), float(row["pre_tax_psnb_bn"]))
        verify_psnb_identity(float(row["post_tax_pscbd_bn"]), float(row["psni_bn"]), float(row["post_tax_psnb_bn"]))
        assert float(row["unverified_offsets_credited_bn"]) == 0.0

    assert tuple(res.ledger1_horizons_df["year"].tolist()) == SCORECARD_HORIZONS
    assert tuple(res.ledger2_horizons_df["year"].tolist()) == SCORECARD_HORIZONS
    assert (res.ledger2_horizons_df["credited_in_ledger1_bn"] == 0.0).all()


def test_track_b_hard_sunset_year4_and_all_tax_portfolios_zero_double_counting() -> None:
    cfg = load_config_bundle()
    all_measures = parse_tax_measures(cfg)

    # Confirm TAX-PASSIVE-RENTAL-NICS was dropped completely and TAX-IHT-REFORM sits only in optional_iht_reserve
    assert "TAX-PASSIVE-RENTAL-NICS" not in all_measures
    assert "TAX-IHT-REFORM" in cfg.tax_packages.get("optional_iht_reserve", [])

    for port_id in ("portfolio_a", "portfolio_a_plus", "portfolio_b"):
        res = run_full_delta_pipeline(cfg, portfolio_override=port_id, fast_mode=True)
        yr1_3_max = float(res.ledger1_50yr_df.loc[res.ledger1_50yr_df["year"] <= 3, "track_b_transition_bridge_bn"].max())
        yr4_plus = res.ledger1_50yr_df.loc[res.ledger1_50yr_df["year"] >= 4, "track_b_transition_bridge_bn"]
        assert yr1_3_max <= 18.0 + 1e-9, f"Track B bridge exceeded £18bn cap in Years 1-3: {yr1_3_max}"
        assert float(yr4_plus.max()) == 0.0
        assert res.tax_funding.track_b_year4_plus_max_issuance_bn == 0.0

        measure_ids = {m.measure_id for m in res.tax_funding.selected_measures}
        assert "TAX-IHT-REFORM" not in measure_ids, f"Optional reserve TAX-IHT-REFORM leaked into {port_id}"
        for m in res.tax_funding.selected_measures:
            assert m.basic_rate_it_impact is False

    # Negative test: combining two CGT measures sharing tax_base_id MUST raise ValueError
    with pytest.raises(ValueError, match="Anti-Defect Rule #6"):
        validate_portfolio_no_double_counting(
            "invalid_double_cgt",
            ["TAX-CGT-EQ-RRA", "TAX-CGT-GRADUATED-PB"],
            all_measures,
        )


def test_strict_valuation_rate_separation_no_deflated_real_stpr() -> None:
    cfg = load_config_bundle()
    rates = cfg.valuation_rates

    assert rates.stpr_rate_for_year(1) == 0.030
    assert rates.stpr_rate_for_year(30) == 0.030
    assert rates.stpr_rate_for_year(31) == 0.025
    assert rates.stpr_rate_for_year(75) == 0.025
    assert rates.stpr_rate_for_year(76) == 0.0225

    assert rates.ifrs9_real_rate_for_year(1) == -0.0055
    assert rates.ifrs9_real_rate_for_year(4) == -0.0055
    assert rates.ifrs9_real_rate_for_year(5) == 0.0035
    assert rates.ifrs9_real_rate_for_year(40) == 0.0035
    assert rates.pes_frem_nominal_rate == 0.0245

    eff_high_intr = pes_frem_rate_schedule(10, rates, indexation_basis="rpi_real", intrinsic_contractual_rate=0.015)
    assert all(abs(r - 0.015) < 1e-12 for r in eff_high_intr)
    eff_zero_nom = pes_frem_rate_schedule(10, rates, indexation_basis="nominal_0pct", intrinsic_contractual_rate=0.0)
    assert all(abs(r - 0.0245) < 1e-12 for r in eff_zero_nom)

    stpr_df = green_book_stpr_discount_factors(40, rates)
    ifrs9_df = ifrs9_hmt_discount_factors(40, rates)
    assert abs(stpr_df[9] - (1.03 ** -10)) < 1e-12
    assert ifrs9_df[9] > stpr_df[9]


def test_dwp_zero_residual_perimeter_bridge_and_comp4_transport_audit() -> None:
    cfg = load_config_bundle()
    res = run_full_delta_pipeline(cfg, fast_mode=True)

    # Table 2A: Official DWP £87.65bn reconciled identically across 6 statutory elements with £0.00bn residual
    bridge = res.uc.dwp_perimeter_bridge_df
    official_total = float(bridge.iloc[0]["amount_bn"])
    components_sum = float(bridge.iloc[1:7]["amount_bn"].sum())
    residual = float(bridge.iloc[7]["amount_bn"])
    assert abs(official_total - 87.65) < 1e-6
    assert abs(components_sum - 87.65) < 1e-6
    assert abs(residual) < 1e-9
    assert abs(res.uc.dwp_autumn_2026_implied_memo_bn - 87.95) < 1e-6

    # Table 2B: Comp 4 Transport sub-components sum identically to £9.48bn with 2,935,652 passes
    c4_audit = res.uc.comp4_transport_audit_df
    sub_sum = float(c4_audit.iloc[:5]["outlay_bn"].sum())
    total_row = float(c4_audit.iloc[5]["outlay_bn"])
    assert abs(sub_sum - total_row) < 1e-9
    assert abs(res.uc.comp4_eligible_5_18_passes - 2_935_652.0) < 1.0
    assert abs(total_row - 9.48) < 0.01
    assert abs(res.uc.comp4_5_15_sensitivity_total_bn - 9.36) < 0.02


def test_ons_three_way_pipeline_switch_monotonicity() -> None:
    """QA Test #3: Run full pipeline across full_loan -> partitioned -> full_expenditure."""
    cfg = load_config_bundle()
    results = {}
    for mode in ("full_loan", "partitioned", "full_expenditure"):
        sc = copy.deepcopy(cfg.scenarios)
        sc["simulation_controls"]["ons_loan_classification_mode"] = mode
        results[mode] = run_full_delta_pipeline(cfg.model_copy(update={"scenarios": sc}), fast_mode=True)

    # Gross cash lending is invariant across ONS statistical classification switches
    for mode in ("partitioned", "full_expenditure"):
        assert abs(results[mode].mortgage.gross_annual_lending_bn - results["full_loan"].mortgage.gross_annual_lending_bn) < 1e-9
        assert abs(results[mode].student_finance.active_reform_annual_loan_outlay_bn - results["full_loan"].student_finance.active_reform_annual_loan_outlay_bn) < 1e-9

    # Year 1 and Year 5 PSNB MUST rise strictly monotonically: full_loan < partitioned < full_expenditure
    assert results["full_loan"].mortgage.d99_psni_transfer_bn < results["partitioned"].mortgage.d99_psni_transfer_bn < results["full_expenditure"].mortgage.d99_psni_transfer_bn
    assert results["full_loan"].uc.net_marginal_psni_bn < results["partitioned"].uc.net_marginal_psni_bn < results["full_expenditure"].uc.net_marginal_psni_bn

    for yr in (1, 5):
        psnb_full = float(results["full_loan"].ledger1_50yr_df.loc[results["full_loan"].ledger1_50yr_df["year"] == yr, "post_tax_psnb_bn"].iloc[0])
        psnb_part = float(results["partitioned"].ledger1_50yr_df.loc[results["partitioned"].ledger1_50yr_df["year"] == yr, "post_tax_psnb_bn"].iloc[0])
        psnb_exp = float(results["full_expenditure"].ledger1_50yr_df.loc[results["full_expenditure"].ledger1_50yr_df["year"] == yr, "post_tax_psnb_bn"].iloc[0])
        assert psnb_full < psnb_part < psnb_exp, (
            f"Year {yr} PSNB not strictly monotonic across ONS switch: "
            f"full_loan={psnb_full:.2f}, partitioned={psnb_part:.2f}, full_expenditure={psnb_exp:.2f}"
        )


def test_uc_36_cell_strata_and_tenure_epc_conservation() -> None:
    """QA Test #4: Assert 36 strata conservation, empirical margins & EHS tenure EPC sums."""
    cfg = load_config_bundle()
    res = run_full_delta_pipeline(cfg, fast_mode=True)
    strata = res.uc.strata_df

    assert len(strata) == 36
    assert abs(float(strata["cell_share"].sum()) - 1.0) < 1e-9
    assert abs(float(strata.loc[strata["has_children"], "cell_share"].sum()) - 0.441) < 1e-9
    assert abs(float(strata.loc[strata["is_couple"], "cell_share"].sum()) - 0.164) < 1e-9
    assert abs(float(strata.loc[strata["ruc"] == "Rural", "cell_share"].sum()) - 0.120) < 1e-9
    assert abs(res.uc.total_dependent_children - 5_350_000.0) < 1.0

    # All 3 EHS 2024-25 tenure EPC vectors must sum to 1.0
    epc_vecs = cfg.baselines["universal_credit_baseline"]["ehs_2024_25_tenure_epc_weights"]
    for tenure_name, vec in epc_vecs.items():
        assert abs(sum(float(v) for v in vec.values()) - 1.0) < 1e-9, f"EPC vector {tenure_name} does not sum to 1.0"


def test_rp4_funding_corridor_both_default_portfolios() -> None:
    """QA Test #5: Verify Year 5 Stability Rule funding corridor across v0.6.0 UK-consolidated
    portfolios (with Lifecycle Child Consumables Schedule, IHT Lifetime Gifting and Surplus-Income
    Loophole Closure, explicit RDEL Barnett, Option T1-B & S.11001 P.51c) and legacy v0.3.2 baseline.
      - Under v0.6.0 UK-consolidated accounting: `portfolio_a_plus` (£33.0bn) and `portfolio_b` (£32.7bn)
        strictly satisfy Year 5 PSCBD <= 0 without over-taxation (>= -6.0), while `portfolio_a` (£27.5bn)
        remains unchanged as the England-only benchmark exposing its ~+£4.9bn gap.
      - Under the legacy v0.3.2 England-only / Pathway 1b baseline (excl. Barnett & T1-B), both
        `portfolio_a_plus` and `portfolio_b` satisfy Year 5 PSCBD <= 0.
    """
    cfg = load_config_bundle()
    for port_id in ("portfolio_a_plus", "portfolio_b"):
        res = run_full_delta_pipeline(cfg, portfolio_override=port_id, fast_mode=True)
        yr5_pscbd = float(res.ledger1_horizons_df.loc[res.ledger1_horizons_df["year"] == 5, "post_tax_pscbd_bn"].iloc[0])
        assert yr5_pscbd <= 0.0, f"{port_id} failed v0.6.0 Year 5 Stability Rule: PSCBD = £{yr5_pscbd:+.2f}bn"
        assert yr5_pscbd >= -6.0, f"{port_id} over-taxed Year 5 PSCBD: £{yr5_pscbd:+.2f}bn (< -£6.0bn)"

    # Verify legacy v0.3.2 England-perimeter / Pathway 1b baseline preserves portfolio_a_plus & portfolio_b <= 0
    sc_v032 = copy.deepcopy(cfg.scenarios)
    sc_v032["simulation_controls"]["active_pbsa_spec"] = "surplus_public_land_central"
    cfg_v032 = cfg.model_copy(update={"scenarios": sc_v032})
    for port_id in ("portfolio_a_plus", "portfolio_b"):
        res_v032 = run_full_delta_pipeline(
            cfg_v032,
            portfolio_override=port_id,
            fast_mode=True,
            include_rdel_barnett_override=False,
            enable_option_t1b_override=False,
        )
        yr5_pscbd = float(res_v032.ledger1_horizons_df.loc[res_v032.ledger1_horizons_df["year"] == 5, "post_tax_pscbd_bn"].iloc[0])
        assert yr5_pscbd <= 0.0, f"{port_id} failed legacy v0.3.2 Year 5 Stability Rule: £{yr5_pscbd:+.2f}bn"
        assert yr5_pscbd >= -6.0, f"{port_id} over-taxed legacy v0.3.2 Year 5 PSCBD: £{yr5_pscbd:+.2f}bn"


def test_ledger2_ta_homelessness_cross_pillar_non_duplication_cap() -> None:
    """QA Test #8: Assert Ledger 2 TA savings are capped at MHCLG RO4 £2.93bn across all pathways."""
    cfg = load_config_bundle()
    ro4_cap = float(cfg.baselines["macro_and_rates"]["mhclg_ro4_english_ta_spend_cap_bn"]["value"])
    assert abs(ro4_cap - 2.93) < 1e-9

    # Even if user perturbs raw central TA savings to an extreme £5.0bn, cap MUST bind at £2.93bn
    sc_ext = copy.deepcopy(cfg.scenarios)
    sc_ext["ledger2_conditional_pathways"]["la_ta_homelessness_central_mature_bn"] = 5.0
    res_ext = run_full_delta_pipeline(cfg.model_copy(update={"scenarios": sc_ext}), fast_mode=True)
    l2 = res_ext.ledger2_horizons_df
    assert (l2["la_ta_homelessness_low_capped_bn"] <= ro4_cap + 1e-9).all()
    assert (l2["la_ta_homelessness_central_bn"] <= ro4_cap + 1e-9).all()
    assert (l2["la_ta_homelessness_high_capped_bn"] <= ro4_cap + 1e-9).all()
    assert abs(float(l2.loc[l2["year"] == 50, "la_ta_homelessness_high_capped_bn"].iloc[0]) - ro4_cap) < 1e-9


def test_intra_public_consolidation_and_sub_50m_formatting() -> None:
    consol = consolidate_intra_public_transfers(
        [
            PublicEntityLeg("hm_treasury", Decimal("-1250.00"), is_intra_public=True),
            PublicEntityLeg("local_council", Decimal("1250.00"), is_intra_public=True),
        ]
    )
    assert consol["consolidated_public_bodies"] == Decimal("0.00")

    with pytest.raises(ValueError, match="failed to eliminate"):
        consolidate_intra_public_transfers(
            [
                PublicEntityLeg("hm_treasury", Decimal("-100.00"), is_intra_public=True),
                PublicEntityLeg("local_council", Decimal("90.00"), is_intra_public=True),
            ]
        )

    assert format_gbp_bn(0.032) == "+£32m"
    assert format_gbp_bn(-0.012) == "-£12m"
    assert format_gbp_bn(0.0) == "£0.0bn"
    assert format_gbp_bn(39.14) == "+£39.1bn"


def test_pbsa_declining_debt_amortises_to_zero_by_year_50_and_zero_lura() -> None:
    """v0.3.2 QA Check: Pathway 1b (£81,800/bed lead) and Pathway 4 (£103,000/bed sensitivity)
    PWLB amortisation profiles + zero LURA/hope-value CPO references in active PBSA outputs."""
    from delta_engine.pbsa_capital import run_pbsa_capital_engine

    cfg = load_config_bundle()
    pbsa_1b = run_pbsa_capital_engine(cfg, spec_override="surplus_public_land_central")
    pbsa_4 = run_pbsa_capital_engine(cfg, spec_override="voluntary_open_market_brownfield")

    assert abs(pbsa_1b.blended_capex_per_bed_gbp - 81_800.0) < 1e-6
    assert abs(pbsa_4.blended_capex_per_bed_gbp - 103_000.0) < 1e-6

    for pbsa in (pbsa_1b, pbsa_4):
        df = pbsa.schedule_50yr_df
        yr10_debt = float(df.loc[df["year"] == 10, "closing_pwlb_debt_bn"].iloc[0])
        yr25_debt = float(df.loc[df["year"] == 25, "closing_pwlb_debt_bn"].iloc[0])
        yr50_debt = float(df.loc[df["year"] == 50, "closing_pwlb_debt_bn"].iloc[0])
        assert yr10_debt > yr25_debt > yr50_debt
        assert yr50_debt == 0.0
        assert float(df.loc[df["year"] == 50, "sinking_fund_reserve_bn"].iloc[0]) > 0.0

    # Table 4A true cash-flow-only amortisation check:
    # Split-Spec v0.4.0 lead plus legacy Pathways 1a, 1b, and 4 self-amortise to £0.0bn by Year 50;
    # Pathway 3 (£155k/bed Standalone London HRB) MUST retain large unpaid Yr 50 debt (>£50bn)!
    t4a = pbsa_1b.pathway_sensitivity_df
    assert len(t4a) == 5
    t4a_idx = t4a.set_index("spec_mode")
    assert float(t4a_idx.loc["split_spec_s11001_v040", "yr50_closing_pwlb_debt_bn"]) == 0.0
    assert float(t4a_idx.loc["low_rise_campus_floor", "yr50_closing_pwlb_debt_bn"]) == 0.0
    assert float(t4a_idx.loc["surplus_public_land_central", "yr50_closing_pwlb_debt_bn"]) == 0.0
    assert float(t4a_idx.loc["voluntary_open_market_brownfield", "yr50_closing_pwlb_debt_bn"]) == 0.0
    london_hrb_yr50 = float(t4a_idx.loc["london_open_market_hrb_memo", "yr50_closing_pwlb_debt_bn"])
    assert london_hrb_yr50 > 50.0, f"Standalone London HRB Yr 50 closing debt must exceed £50bn, got £{london_hrb_yr50:.1f}bn"

    joined_t4a = " ".join(t4a["pathway_label"].tolist() + t4a["viability_note"].tolist()).lower()
    assert "lura" not in joined_t4a
    assert "hope-value" not in joined_t4a
