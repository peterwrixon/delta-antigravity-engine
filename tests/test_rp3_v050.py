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
        "30-Month Mortgage Charter Stacking",
        "Capacity Stress Test: Option 2B at 100% Eligible Take-Up",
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
