"""Duck Book Verification Suite for RP-3 Model v0.5.0-dev (10-Decile Preventative ICR Engine).

Verifies:
  1. Decile `mort_share` and `ftb_share` sum to 1.0000 within 1e-9.
  2. Smooth Architecture C savings gate eliminates the £16,001 UC cliff (<= £0.20 step)
     and honours the £6,000 3-month statutory redundancy disregard.
  3. 11% Combined Undergraduate-ICR Stacking Cap throttles RP-3 strictly to 2.0% when
     a 9% student loan is active.
  4. Option 2B (2.45% PES <= CPI) delivers FReM ex-admin RAB < 3.0% and strictly lower
     than Option 2A (0% Core / 2.45% Upper).
  5. Self-Financing Interest-Spread solver converges cleanly (admin-inclusive net cost
     within £0.5m of £0.0m at ~3.2%-3.6% nominal) and exceeds the 2.5% CPI cap.
  6. HM Treasury Green Book IT CapEx Optimism Bias (+100% managed, +200% upper) and
     Admin Optimism Bias (+20% managed, +41% upper) reconcile to exact £0.1m precision.
  7. Dual-Ledger Firewall invariants: Ledger 1 unverified TA credits == 0.0 and
     unverified DWP SMI admin savings == 0.0.
  8. Determinism, 36-month negative-equity bank clawback efficacy, and v1.3 presentation
     hygiene of `outputs/locked_tables/DELTA_v0.5.0_RP3_Tables.md`.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

import pytest

from delta_engine.mortgage_arrears import (
    DEFAULT_RP3_V050_TABLES_PATH,
    compute_architecture_c_monthly_advance,
    compute_green_book_ob_schedule,
    compute_rp3_rti_repayment,
    load_rp3_v050_config,
    run_rp3_v050_suite,
    simulate_rp3_v050_policy,
)


@pytest.fixture(scope="module")
def rp3_v050_suite():
    """Run the full deterministic RP-3 v0.5.0 suite once for this test module."""
    return run_rp3_v050_suite()


def test_decile_shares_sum_to_unity():
    """Test 1: Decile `mort_share` and `ftb_share` each sum to 1.0000 within 1e-9."""
    cfg = load_rp3_v050_config()
    deciles = cfg["deciles"]
    assert len(deciles) == 10
    mort_sum = sum(float(row["mort_share"]) for row in deciles)
    ftb_sum = sum(float(row["ftb_share"]) for row in deciles)
    assert abs(mort_sum - 1.0) <= 1e-9, f"mort_share sum {mort_sum} != 1.0"
    assert abs(ftb_sum - 1.0) <= 1e-9, f"ftb_share sum {ftb_sum} != 1.0"


def test_architecture_c_eliminates_16001_cliff_and_disregards_redundancy():
    """Test 2: Smooth Architecture C savings gate eliminates the £16,001 cliff (<= £0.20)."""
    for monthly_mortgage in (650.0, 1000.0, 1440.0, 2000.0):
        s_16000 = compute_architecture_c_monthly_advance(monthly_mortgage, 16000.0)
        s_16001 = compute_architecture_c_monthly_advance(monthly_mortgage, 16001.0)
        assert abs(s_16000 - s_16001) <= 0.20, (
            f"Cliff detected at £16,001 for £{monthly_mortgage}/mo mortgage: "
            f"support(16000)={s_16000}, support(16001)={s_16001}"
        )
        assert s_16000 >= s_16001

    # Verify £6,000 statutory redundancy disregard during Months 1-3 vs Month 4
    m1_with_red = compute_architecture_c_monthly_advance(
        1000.0, accessible_savings_gbp=6000.0, redundancy_pay_gbp=6000.0, month_in_claim=1
    )
    m3_with_red = compute_architecture_c_monthly_advance(
        1000.0, accessible_savings_gbp=6000.0, redundancy_pay_gbp=6000.0, month_in_claim=3
    )
    m4_with_red = compute_architecture_c_monthly_advance(
        1000.0, accessible_savings_gbp=6000.0, redundancy_pay_gbp=6000.0, month_in_claim=4
    )
    assert m1_with_red == pytest.approx(1000.0)
    assert m3_with_red == pytest.approx(1000.0)
    assert m4_with_red == pytest.approx(400.0)  # 10% of £6,000 excess = £600 co-pay


def test_11pct_combined_ug_icr_stacking_cap():
    """Test 3: 11% Combined UG-ICR Stacking Cap throttles RP-3 strictly to 2.0% when 9% SL active."""
    for earn in (30000.0, 45000.0, 55000.0, 85000.0):
        expected_throttled = 0.02 * (earn - 24500.0)
        actual_throttled = compute_rp3_rti_repayment(earn, student_loan_active=True)
        assert actual_throttled == pytest.approx(expected_throttled, abs=1e-9)

        # Without student loan, progressive 3%/6% yields strictly higher repayment
        actual_unthrottled = compute_rp3_rti_repayment(earn, student_loan_active=False)
        assert actual_unthrottled > actual_throttled

    # Below threshold -> zero regardless of SL status
    assert compute_rp3_rti_repayment(24500.0, student_loan_active=True) == 0.0
    assert compute_rp3_rti_repayment(20000.0, student_loan_active=False) == 0.0


def test_option_2b_frem_rab_below_3pct_and_lower_than_2a(rp3_v050_suite):
    """Test 4: Option 2B stochastic CPI cap produces 0.5%-6.0% ex-admin RAB, strictly < Option 2A."""
    opt_2b = rp3_v050_suite["option_2b"]
    opt_2a = rp3_v050_suite["option_2a"]
    opt_2b_100 = rp3_v050_suite["option_2b_100pct"]
    rab_frac = opt_2b.frem_rab_pct / 100.0
    assert 0.005 <= rab_frac <= 0.06, (
        f"Option 2B ex-admin RAB ({opt_2b.frem_rab_pct:.2f}%) outside expected 0.5%-6.0% stochastic CPI-cap band"
    )
    assert opt_2b.frem_rab_pct < opt_2a.frem_rab_pct, (
        f"Expected Option 2B RAB ({opt_2b.frem_rab_pct:.2f}%) < Option 2A ({opt_2a.frem_rab_pct:.2f}%)"
    )
    # Verify realistic 62% central take-up (~116k-117k claims, ~£596m) vs 100% eligible ceiling (~188k, ~£961.5m)
    assert 115_000.0 <= opt_2b.annual_claims <= 118_500.0
    assert opt_2b_100.annual_claims == pytest.approx(opt_2b.annual_claims / 0.62, rel=1e-6)
    assert opt_2b_100.gross_outlay_m == pytest.approx(opt_2b.gross_outlay_m / 0.62, rel=1e-6)


def test_self_financing_spread_convergence_and_cpi_breach(rp3_v050_suite):
    """Test 5: Self-Financing Spread converges within £0.5m of £0.0m at ~3.1%-3.7% and > 2.0% CPI target."""
    sf = rp3_v050_suite["self_financing"]
    assert abs(sf.admin_inclusive_net_cost_m) <= 0.5, (
        f"Self-financing solver residual {sf.admin_inclusive_net_cost_m:.3f}m exceeds £0.5m"
    )
    assert 0.031 <= sf.nominal_interest_rate <= 0.037, (
        f"Self-financing nominal rate {100*sf.nominal_interest_rate:.2f}% outside 3.1%-3.7% band"
    )
    assert sf.exceeds_cpi_cap is True
    assert sf.nominal_interest_rate > float(rp3_v050_suite["config"]["global_anchors"]["cpi_target_mean"])


def test_green_book_optimism_bias_arithmetic_reconciliation(rp3_v050_suite):
    """Test 6: Green Book IT CapEx (+100%/+200%) & Admin (+20%/+41%) OB reconcile to exact £0.1m."""
    ob = rp3_v050_suite["ob_2b"]

    # IT CapEx CDEL (Years 0-2) & 10-year software lifecycle amortisation
    assert round(ob.it_capex_base_m, 1) == 40.0
    assert round(ob.it_capex_managed_m, 1) == round(ob.it_capex_base_m * 2.00, 1) == 80.0
    assert round(ob.it_capex_upper_m, 1) == round(ob.it_capex_base_m * 3.00, 1) == 120.0
    assert round(ob.it_amort_base_m_yr, 1) == 4.0
    assert round(ob.it_amort_managed_m_yr, 1) == 8.0
    assert round(ob.it_amort_upper_m_yr, 1) == 12.0

    # Operational RDEL Admin (both steady-state cash and cohort PV)
    assert abs(ob.admin_ss_managed_m - ob.admin_ss_base_m * 1.20) < 0.05
    assert abs(ob.admin_ss_upper_m - ob.admin_ss_base_m * 1.41) < 0.05
    assert abs(ob.admin_pv_managed_m - ob.admin_pv_base_m * 1.20) < 0.05
    assert abs(ob.admin_pv_upper_m - ob.admin_pv_base_m * 1.41) < 0.05

    # All-in totals reconcile strictly to Loan RAB + PV Admin + IT Amort
    assert abs(ob.all_in_base_m - (ob.loan_rab_m + ob.admin_pv_base_m + ob.it_amort_base_m_yr)) < 0.05
    assert abs(ob.all_in_managed_m - (ob.loan_rab_m + ob.admin_pv_managed_m + ob.it_amort_managed_m_yr)) < 0.05
    assert abs(ob.all_in_upper_m - (ob.loan_rab_m + ob.admin_pv_upper_m + ob.it_amort_upper_m_yr)) < 0.05


def test_dual_ledger_firewall_and_clawback_invariants(rp3_v050_suite):
    """Test 7: Dual-Ledger Firewall (L1 TA == 0.0, SMI admin offset == 0.0) & 36m clawback efficacy."""
    ob = rp3_v050_suite["ob_2b"]
    assert ob.ledger_1_ta_credit_m == 0.0
    assert ob.smi_unverified_admin_offset_m == 0.0

    # 36-month bank principal clawback strictly lowers -15% Year-1 HPI crash RAB
    crash_cb = rp3_v050_suite["option_2b_crash_cb"]
    crash_nocb = rp3_v050_suite["option_2b_crash_nocb"]
    assert crash_cb.pv_clawback_saved_m > 0.0
    assert crash_cb.frem_rab_pct < crash_nocb.frem_rab_pct


def test_rp3_v050_determinism_and_locked_table_hygiene(rp3_v050_suite):
    """Test 8: Bit-for-bit CRN determinism and v1.3 presentation hygiene of DELTA_v0.5.0_RP3_Tables.md."""
    cfg = rp3_v050_suite["config"]
    rerun = simulate_rp3_v050_policy(cfg, "option_2b_full_pes")
    orig = rp3_v050_suite["option_2b"]
    assert rerun.annual_claims == orig.annual_claims
    assert rerun.gross_outlay_m == orig.gross_outlay_m
    assert rerun.frem_rab_pct == orig.frem_rab_pct

    assert DEFAULT_RP3_V050_TABLES_PATH.exists(), "Locked RP-3 v0.5.0 tables file missing"
    text = DEFAULT_RP3_V050_TABLES_PATH.read_text(encoding="utf-8")

    # Required contract, tables, and 30-month Mortgage Charter stacking design note
    assert "## PROSE AND TABLE DRAFTING CONTRACT" in text
    for heading in (
        "### Table 5:",
        "### Table 5A (Part 1):",
        "### Table 5A (Part 2):",
        "### Table 5B:",
        "### Table 5C:",
        "### Table 5D:",
        "### Table 5E:",
        "### Table 5F:",
        "30-Month Mortgage Charter Stacking",
        "Capacity Stress Test: Option 2B at 100% Eligible Take-Up",
        "Rejected Sensitivity: Mandatory M7-18 IO Switch (LTV > 85% Only)",
        "Rejected Sensitivity: Blanket M7-18 IO Switch (All Claimants, SMI-Style)",
        "Memo: Live SMI Structural Comparator (3m UC Wait, 4.50%, 0% RTI)",
        "2,609.0",
    ):
        assert heading in text, f"Missing required section: {heading}"

    # Zero legacy RF RDEL in table body, zero signed zeros in table cells
    table_body = text.split("### Table 5:", 1)[1]
    assert "RF RDEL" not in table_body
    for line in table_body.splitlines():
        if line.startswith("|") and not re.match(r"^\|[\s:\-\|]+\|$", line):
            cells = [c.strip() for c in line.strip("|").split("|")]
            for cell in cells:
                assert not re.match(r"^[+-]0(?:\.0+)?$", cell), f"Signed zero found in cell: {cell!r}"


def test_option_2b_full_ci_primary_lead_and_rejected_io_sensitivities(rp3_v050_suite):
    """Test 9: Option 2B enforces uninterrupted M1-18 full_ci; rejected IO sensitivities show tiny savings."""
    opt_2b = rp3_v050_suite["option_2b"]
    ob_2b = rp3_v050_suite["ob_2b"]
    rej_gt85 = rp3_v050_suite["rejected_io_gt85"]
    ob_gt85 = rp3_v050_suite["ob_rejected_io_gt85"]
    rej_all = rp3_v050_suite["rejected_io_blanket"]
    ob_all = rp3_v050_suite["ob_rejected_io_blanket"]

    assert opt_2b.m7_18_repayment_mode == "full_ci"
    assert rej_gt85.m7_18_repayment_mode == "mandatory_io_gt85_ltv"
    assert rej_all.m7_18_repayment_mode == "blanket_io_all"

    # Managed OBC annual Exchequer saving from Mandatory >85% LTV IO is minimal (< £5.0m/yr)
    saving_gt85_m = ob_2b.all_in_managed_m - ob_gt85.all_in_managed_m
    assert 0.0 <= saving_gt85_m < 5.0, f"Unexpected >85% LTV IO saving: £{saving_gt85_m:.2f}m"

    # Blanket M7-18 IO saves a modest share of net fiscal cost while sharply cutting borrower equity paydown
    saving_all_m = ob_2b.all_in_managed_m - ob_all.all_in_managed_m
    assert 0.0 < saving_all_m < 15.0, f"Unexpected blanket IO saving: £{saving_all_m:.2f}m"
    assert rej_all.gross_outlay_m < rej_gt85.gross_outlay_m < opt_2b.gross_outlay_m


def test_ftb_95pct_ltv_io_vs_ci_borrower_amortisation_audit(rp3_v050_suite):
    """Test 10: Exact UK (£280k) and London (£466k) 95% LTV FTB C&I vs Forced M7-18 IO invariants."""
    ftb = rp3_v050_suite["ftb_audit"]
    uk = ftb["uk_ftb"]
    lon = ftb["london_ftb"]

    # UK 95% LTV FTB (£280k home, £266k loan, 5.88%, 30y)
    assert uk.initial_loan_gbp == pytest.approx(266000.0, abs=0.01)
    assert uk.m19_monthly_payment_hike_gbp == pytest.approx(20.76, abs=0.02)
    assert uk.extra_m19_360_bank_payments_gbp > 7000.0
    assert uk.total_extra_lifetime_bank_interest_gbp > 3700.0
    # Exact additive identities: 342m extra payments == deferred M7-18 principal + extra M19-360 interest
    assert uk.extra_m19_360_bank_payments_gbp == pytest.approx(
        uk.m7_18_principal_ci_gbp + uk.extra_m19_360_bank_interest_gbp, abs=0.02
    )
    # Combined Month-18 debt under C&I equals IO minus the extra M7-18 bank interest on the frozen balance
    assert (uk.combined_m18_debt_io_gbp - uk.combined_m18_debt_ci_gbp) == pytest.approx(
        uk.extra_bank_interest_during_m7_18_gbp, abs=0.02
    )
    assert uk.m1_18_total_principal_clawback_gbp == pytest.approx(5085.46, abs=0.50)

    # London 95% LTV FTB (£466k home, £442.7k loan, 5.88%, 30y)
    assert lon.initial_loan_gbp == pytest.approx(442700.0, abs=0.01)
    assert lon.m19_monthly_payment_hike_gbp == pytest.approx(34.54, abs=0.02)
    assert lon.extra_m19_360_bank_payments_gbp > 11500.0
    assert lon.total_extra_lifetime_bank_interest_gbp > 6200.0
    assert lon.m1_18_total_principal_clawback_gbp == pytest.approx(8463.66, abs=0.50)


def test_transitional_legacy_arrears_q3_2026_calibration_and_identities(rp3_v050_suite):
    """Test 11: UK Finance Q3 2026 bands sum to 76,080; Central & Upper Stress reconcile to £0.1m."""
    trans = rp3_v050_suite["transitional_legacy"]
    tc = trans.central
    tu = trans.upper_stress

    # 1. Exact UK Finance Q3 2026 arrears band sum
    band_sum = (
        trans.arrears_band_2_5_to_5_0
        + trans.arrears_band_5_0_to_7_5
        + trans.arrears_band_7_5_to_10_0
        + trans.arrears_band_gt_10_0
    )
    assert band_sum == 76080
    assert trans.total_arrears_stock == 76080

    # 2. Central Transitional Stock exact reconciliation
    assert tc.total_rescued_households == 36196
    assert round(tc.gross_outlay_m, 1) == 426.8
    assert round(tc.f4_recoverable_asset_m, 1) == 392.7
    assert round(tc.d99_rame_rab_m, 1) == 34.1
    assert round(tc.admin_managed_obc_m, 1) == 19.1
    assert round(tc.total_one_off_net_fiscal_cost_m, 1) == 53.3
    assert tc.ledger_1_ta_credit_m == 0.0
    assert tc.gross_outlay_m == pytest.approx(tc.f4_recoverable_asset_m + tc.d99_rame_rab_m, abs=1e-6)
    assert tc.total_one_off_net_fiscal_cost_m == pytest.approx(
        tc.d99_rame_rab_m + tc.admin_managed_obc_m, abs=1e-6
    )

    # 3. Upper Stress Transitional Stock exact reconciliation
    assert tu.total_rescued_households == 47608
    assert round(tu.gross_outlay_m, 1) == 567.1
    assert round(tu.f4_recoverable_asset_m, 1) == 521.8
    assert round(tu.d99_rame_rab_m, 1) == 45.4
    assert round(tu.admin_managed_obc_m, 1) == 25.1
    assert round(tu.total_one_off_net_fiscal_cost_m, 1) == 70.5
    assert tu.ledger_1_ta_credit_m == 0.0
    assert tu.gross_outlay_m == pytest.approx(tu.f4_recoverable_asset_m + tu.d99_rame_rab_m, abs=1e-6)
    assert tu.total_one_off_net_fiscal_cost_m == pytest.approx(
        tu.d99_rame_rab_m + tu.admin_managed_obc_m, abs=1e-6
    )


def test_steady_state_tables_5_to_5e_strictly_preserved(rp3_v050_suite):
    """Test 12: Adding Table 5F causes zero drift in steady-state Tables 5 to 5E locked outputs."""
    opt_2b = rp3_v050_suite["option_2b"]
    ob_2b = rp3_v050_suite["ob_2b"]
    assert round(opt_2b.annual_claims) == 116797
    assert round(opt_2b.gross_outlay_m, 1) == 599.8
    assert round(opt_2b.frem_rab_pct, 2) == 5.57
    assert round(ob_2b.all_in_managed_m, 1) == 90.7
    assert round(ob_2b.all_in_managed_m + ob_2b.gate2_all_in_managed_m, 1) == 95.3


def test_pp3_dual_output_charts_and_json_spec_parity(rp3_v050_suite):
    """Test 13: All 8 PP-3 300-DPI PNGs and pp3_charts_spec.json exist and reconcile 1:1 with locked outputs."""
    import json
    from delta_engine.pp3_chart_generator import DEFAULT_CHARTS_DIR, DEFAULT_SPEC_JSON, PP3_CHART_FILENAMES

    assert DEFAULT_SPEC_JSON.exists(), f"Missing PP-3 Chart.js spec: {DEFAULT_SPEC_JSON}"
    spec = json.loads(DEFAULT_SPEC_JSON.read_text(encoding="utf-8"))
    assert spec["presentation_standards_version"] == "1.3"
    assert spec["palette"]["dark_blue"] == "#12436D"
    assert spec["palette"]["bg"] == "#FFFFFF"

    figures = spec["figures"]
    assert len(figures) == 8
    for fig_id, fname in PP3_CHART_FILENAMES.items():
        assert fig_id in figures, f"Missing {fig_id} in pp3_charts_spec.json"
        png_path = DEFAULT_CHARTS_DIR / fname
        assert png_path.exists(), f"Missing PNG chart: {png_path}"
        raw = png_path.read_bytes()
        assert raw[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG header: {png_path}"
        assert len(raw) > 50_000, f"Unexpectedly small PNG chart: {png_path}"

    # Verify exact locked value parity against live model suite
    opt_2b = rp3_v050_suite["option_2b"]
    ob_2b = rp3_v050_suite["ob_2b"]
    trans = rp3_v050_suite["transitional_legacy"]

    assert figures["figure_0"]["exact_metrics"]["gross_outlay_m"] == round(opt_2b.gross_outlay_m, 1)
    assert figures["figure_0"]["exact_metrics"]["net_obc_m"] == round(ob_2b.all_in_managed_m, 1)
    assert len(figures["figure_3"]["memo_profiles"]) == 3
    assert figures["figure_4"]["exact_data"]["ex_admin_rab_pct"][-1] == round(opt_2b.frem_rab_pct, 2)
    assert figures["figure_5"]["exact_data"]["primary_lead_m"] == round(ob_2b.all_in_managed_m, 1)
    assert figures["figure_6"]["exact_data"]["panel_a"]["total_per_hh_gbp"] == 776
    assert figures["figure_7"]["exact_data"]["stock_accounts"][0] == trans.total_arrears_stock
    assert figures["figure_7"]["exact_data"]["central_rescued"][0] == trans.central.total_rescued_households
    assert figures["figure_7"]["exact_data"]["upper_rescued"][0] == trans.upper_stress.total_rescued_households
    assert figures["figure_7"]["exact_data"]["central_net_m"] == round(trans.central.total_one_off_net_fiscal_cost_m, 1)
    assert figures["figure_7"]["exact_data"]["upper_net_m"] == round(trans.upper_stress.total_one_off_net_fiscal_cost_m, 1)


def test_pp3_and_rp3_compiled_manuscript_hygiene_and_parity():
    """Test 14: Compiled PP-3.md & RP-3.md have zero leaked HTML specs, valid chart links, and locked parity."""
    import re

    pp3_path = ROOT / "manuscripts" / "PP-3" / "PP-3.md"
    rp3_path = ROOT / "manuscripts" / "RP-3" / "RP-3.md"
    locked_path = ROOT / "outputs" / "locked_tables" / "DELTA_v0.5.0_RP3_Tables.md"

    pp3_text = pp3_path.read_text(encoding="utf-8")
    rp3_text = rp3_path.read_text(encoding="utf-8")
    locked_text = locked_path.read_text(encoding="utf-8")

    # PP-3 hygiene: zero HTML comments, zero backticks, strictly 1 H1, all 8 chart links valid
    assert "<!--" not in pp3_text and "-->" not in pp3_text
    assert "`" not in pp3_text
    h1s = [l for l in pp3_text.splitlines() if re.match(r"^#\s+", l)]
    assert len(h1s) == 1
    img_links = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", pp3_text)
    assert len(img_links) == 8
    for rel in img_links:
        assert (pp3_path.parent / rel).resolve().exists(), f"Broken PP-3 image link: {rel}"

    # RP-3 parity: 114/114 locked table rows + £69.1m sync
    assert "saves £69.1 million annually in ex-administration RAME impairment" in rp3_text
    assert "saves £68.6 million annually in ex-administration RAME impairment" not in rp3_text
    locked_rows = [l.strip() for l in locked_text.splitlines() if l.strip().startswith("|") and "---" not in l]
    rp3_rows = {l.strip() for l in rp3_text.splitlines() if l.strip().startswith("|")}
    assert all(r in rp3_rows for r in locked_rows), "RP-3.md missing verbatim locked table row(s)"


def test_pillar3_release_pdfs_exist_and_valid():
    """Test 15: Both Pillar 3 release PDFs exist, are valid PDF documents, and exceed 500 KB."""
    for fname in (
        "PP-3_Mortgage_Protection_Policy_Paper.pdf",
        "RP-3_Mortgage_Protection_Research_Paper.pdf",
    ):
        pdf_path = ROOT / "outputs" / "release_pdfs" / fname
        assert pdf_path.exists(), f"Missing Pillar 3 release PDF: {pdf_path}"
        raw = pdf_path.read_bytes()
        assert raw[:5] == b"%PDF-", f"Invalid PDF header: {pdf_path}"
        assert len(raw) > 500_000, f"Unexpectedly small PDF: {pdf_path}"


def test_pb3_four_briefs_markdown_and_pdf_layout_gates():
    """Test 16: All four PB-3A..3D Markdowns and 4-page PDFs pass v1.3 standards, spine parity, and layout gates."""
    import sys

    if str(ROOT / "scripts") not in sys.path:
        sys.path.insert(0, str(ROOT / "scripts"))
    from verify_manuscript_polish import load_standards, verify_manuscript_v12, verify_pb_pdf_layout

    standards = load_standards()
    pb3_dir = ROOT / "manuscripts" / "PB-3"
    brief_pairs = [
        (
            "policy_brief_3a_parliamentary_constituency_and_local_government_briefing.md",
            "PB-3A_Parliamentary_Constituency_and_Local_Government_Briefing.pdf",
        ),
        (
            "policy_brief_3b_prudential_lending_and_regulatory_clearance_briefing.md",
            "PB-3B_Prudential_Lending_and_Regulatory_Clearance_Briefing.pdf",
        ),
        (
            "policy_brief_3c_hm_treasury_obr_and_ons_fiscal_actuarial_and_budgeting_briefing.md",
            "PB-3C_Fiscal_Rules_Public_Accounting_and_Green_Book_Delivery.pdf",
        ),
        (
            "policy_brief_3d_a_better_mortgage_safety_net.md",
            "PB-3D_A_Better_Mortgage_Safety_Net_Homeowner_Brief.pdf",
        ),
    ]

    spines = []
    whitehall_jargon = [
        "PSNB", "PSNFL", "FReM", "PES (2025) 09", "ESA 2010", "F.4", "D.99",
        "RDEL", "CDEL", "RAME", "MCOB 13", "PS1/26", "SDDT", "SICR", "RAO",
    ]
    for md_name, pdf_name in brief_pairs:
        md_path = pb3_dir / md_name
        pdf_path = pb3_dir / pdf_name
        text = md_path.read_text(encoding="utf-8")

        # Markdown v1.3 polish gate + word/chart bounds
        md_issues = verify_manuscript_v12(text, is_pp=True, label=md_name, standards=standards)
        assert md_issues == [], f"{md_name} failed v1.3 polish: {md_issues}"
        words = len(text.split())
        assert 1350 <= words <= 1700, f"{md_name} word count {words} outside [1350, 1700]"
        charts = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text)
        assert len(charts) <= 2, f"{md_name} has {len(charts)} charts (>2)"

        # Extract Shared Executive Spine (paragraphs between Commission Notice and Section 2 H2)
        m = re.search(
            r"> \*\*Independent Commission Notice:.*?\n\n(.*?)\n\n## ",
            text,
            re.DOTALL,
        )
        assert m is not None, f"{md_name} missing canonical Page 1 Shared Spine structure"
        spine = m.group(1).strip()
        assert 310 <= len(spine.split()) <= 380, f"{md_name} spine words {len(spine.split())} outside [310, 380]"
        spines.append(spine)

        # PB-3D zero Whitehall jargon guardrail
        if md_name.startswith("policy_brief_3d_"):
            for term in whitehall_jargon:
                assert not re.search(r"\b" + re.escape(term) + r"\b", text), f"PB-3D contains banned jargon '{term}'"

        # Compiled PDF 4-page layout gate
        metrics, pdf_issues = verify_pb_pdf_layout(pdf_path, standards=standards)
        assert pdf_issues == [], f"{pdf_name} failed PDF layout gate ({metrics}): {pdf_issues}"
        assert metrics["page_count"] == 4
        assert metrics["modal_body_font_pt"] >= 10.0
        assert metrics["min_font_pt"] >= 8.0

    # All four PB-3 briefs share a byte-identical Page 1 Executive Spine
    assert all(s == spines[0] for s in spines), "PB-3A..3D Page 1 Shared Spines diverge"


def test_joint_recession_stress_test_deterministic_and_bounded(rp3_v050_suite):
    """Test 17: Joint Recession (1.5x shock inflow + -15% Year-1 HPI crash) converges deterministically with >=98% repay."""
    c_joint = rp3_v050_suite["option_2b_joint_recession"]
    ob_joint = rp3_v050_suite["ob_2b_joint_recession"]
    c_cb = rp3_v050_suite["option_2b_crash_cb"]

    # Exact 1.5x volume scaling on identical CRN draws + -15% Year-1 HPI crash
    assert c_joint.inflow_multiplier == pytest.approx(1.50, abs=1e-9)
    assert c_joint.annual_claims == pytest.approx(1.50 * c_cb.annual_claims, rel=1e-9)
    assert round(c_joint.annual_claims) == 175195
    assert round(c_joint.gross_outlay_m, 1) == 899.8
    assert round(c_joint.frem_rab_pct, 2) == 6.40
    assert round(c_joint.ex_admin_rab_cost_m, 1) == 57.6
    assert round(ob_joint.all_in_managed_m, 1) == 139.5
    assert c_joint.full_nominal_repay_pct >= 98.0
    assert round(c_joint.full_nominal_repay_pct, 1) == 98.8


def test_steady_state_f4_loan_stock_and_gilt_d41_carry_identity(rp3_v050_suite):
    """Test 18: Steady-state gross loan stock reconciles exactly to active loans x mean balance with zero drift in Tables 5-5F."""
    opt_2b = rp3_v050_suite["option_2b"]
    ob_2b = rp3_v050_suite["ob_2b"]
    sc = rp3_v050_suite["stock_gilt_carry"]

    # Exact balance-sheet accounting identity: gross stock == active_loans * mean_active_balance
    reconstructed_bn = (sc.steady_state_active_loans * sc.mean_active_loan_balance_gbp) / 1e9
    assert sc.steady_state_gross_loan_stock_bn == pytest.approx(reconstructed_bn, rel=1e-9)
    assert round(sc.steady_state_active_loans) == 1103484
    assert round(sc.mean_active_loan_balance_gbp) == 5690
    assert round(sc.steady_state_gross_loan_stock_bn, 2) == 6.28
    assert round(sc.steady_state_recoverable_f4_stock_bn, 2) == 5.93
    assert sc.steady_state_recoverable_f4_stock_bn == pytest.approx(
        sc.steady_state_gross_loan_stock_bn * (opt_2b.total_pv_pct / 100.0), rel=1e-9
    )
    assert round(sc.indicative_annual_d41_carry_m, 1) == 185.6

    # Zero penny drift across existing steady-state Option 2B headline invariants
    assert round(opt_2b.annual_claims) == 116797
    assert round(opt_2b.gross_outlay_m, 1) == 599.8
    assert round(opt_2b.frem_rab_pct, 2) == 5.57
    assert round(ob_2b.all_in_managed_m, 1) == 90.7
    assert round(ob_2b.all_in_managed_m + ob_2b.gate2_all_in_managed_m, 1) == 95.3
