"""Exact penny-level regression parity against audited Codex T19-01 to T19-05 fixtures."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pandas as pd

from delta_engine.accounting import (
    PublicEntityLeg,
    classify_ons_loan_advance,
    consolidate_intra_public_transfers,
    evaluate_guarantee_cash_flow,
    evaluate_ifrs9_remission_control,
    ledger1_unverified_offset_credit,
)
from delta_engine.mortgage_arrears import (
    evaluate_post_april_2023_smi_comparator,
    reproduce_t19_04_hh02_fixture,
)
from delta_engine.uc_living_standards import (
    evaluate_hh04_asset_finance_arms,
    evaluate_repair_sensitivity_t19_03,
    reproduce_t19_01_historical_reconciliation,
)

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "data" / "t19_fixtures"


def _load_t19_figures() -> dict[str, str]:
    df = pd.read_csv(FIXTURES_DIR / "figures.csv", dtype=str).fillna("")
    return dict(zip(df["row_id"], df["value"]))


def _load_t19_hist() -> dict[str, str]:
    df = pd.read_csv(FIXTURES_DIR / "historical_reconciliation.csv", dtype=str).fillna("")
    return dict(zip(df["row_id"], df["value"]))


def test_t19_01_historical_welfare_reconciliation_parity() -> None:
    expected = _load_t19_hist()
    got = reproduce_t19_01_historical_reconciliation()

    assert got["earlier_core_subtotal"] == Decimal(expected["T19-01/earlier/Core living package subtotal from printed components"])
    assert got["earlier_ord_marginal"] == Decimal(expected["T19-01/earlier/Ordinary allowance marginal uplift"])
    assert got["earlier_ann_marginal"] == Decimal(expected["T19-01/earlier/Annual marginal sum of components"])
    assert got["earlier_gross_less_comp"] == Decimal(expected["T19-01/earlier/Annual gross less comparator"])
    assert got["earlier_specialist_net"] == Decimal(expected["T19-01/earlier/Specialist support carried on both sides"])
    assert got["earlier_yr1_identified"] == Decimal(expected["T19-01/earlier/Reported Year 1 compared with identified components"])
    assert got["earlier_yr1_residual"] == Decimal("0.1")

    assert got["revised_core_subtotal"] == Decimal(expected["T19-01/revised/Core living package subtotal from printed components"])
    assert got["revised_core_derivation"] == Decimal(expected["T19-01/revised/Core living package subtotal from derivation note"])
    assert got["revised_ord_marginal"] == Decimal(expected["T19-01/revised/Ordinary allowance marginal uplift"])
    assert got["revised_ann_marginal"] == Decimal(expected["T19-01/revised/Annual marginal sum of components"])
    assert got["revised_gross_less_comp"] == Decimal(expected["T19-01/revised/Annual gross less comparator"])
    assert got["revised_yr1_identified"] == Decimal(expected["T19-01/revised/Reported Year 1 compared with identified components"])

    assert got["cross_vintage_basket_uplift"] == Decimal(expected["T19-01/cross-vintage/Basket uplift"])
    assert got["cross_vintage_revised_core"] == Decimal(expected["T19-01/cross-vintage/Revised core subtotal from basket increment"])
    assert got["cross_vintage_revised_gross"] == Decimal(expected["T19-01/cross-vintage/Revised gross from basket increment"])
    assert got["cross_vintage_revised_marginal"] == Decimal(expected["T19-01/cross-vintage/Revised annual marginal from basket increment"])


def test_t19_02_hh04_household_asset_finance_parity() -> None:
    expected = _load_t19_figures()
    res = evaluate_hh04_asset_finance_arms()
    g = res["grant_arm"]
    m = res["mixed_arm"]

    assert g.gross_public_out_gbp == Decimal(expected["T19-02/HH-04-grant/installer-total"])
    assert g.cumulative_net_public_cash_gbp == Decimal(expected["T19-02/HH-04-grant/net_public_cash"])
    assert g.closing_contractual_debt_gbp == Decimal(expected["T19-02/HH-04-grant/closing_debt"])

    assert m.gross_public_out_gbp == Decimal(expected["T19-02/HH-04-mixed/installer-total"])
    assert m.total_public_receipts_gbp == Decimal(expected["T19-02/HH-04-mixed/receipt"])
    assert m.cumulative_net_public_cash_gbp == Decimal(expected["T19-02/HH-04-mixed/net_public_cash"])
    assert m.closing_contractual_debt_gbp == Decimal(expected["T19-02/HH-04-mixed/closing_debt"])
    assert res["mixed_less_grant_net_cash_gbp"] == Decimal(expected["T19-02/cash-difference"])


def test_t19_03_hh03_repair_sensitivity_parity() -> None:
    expected = _load_t19_figures()
    res = evaluate_repair_sensitivity_t19_03(
        callout_gbp=109.00,
        parts_on_success_gbp=50.00,
        direct_replacement_gbp=250.00,
        success_prob=0.40,
    )
    assert res["success_percent"] == Decimal(expected["T19-03/success_percent"])
    assert res["expected_immediate_gbp"] == Decimal(expected["T19-03/expected_immediate"])
    assert res["direct_invoice_gbp"] == Decimal(expected["T19-03/direct_invoice"])
    assert res["booked_cash_gbp"] == Decimal(expected["T19-03/booked_cash"])
    assert res["breakeven_success_prob"] == Decimal("0.545")


def test_t19_04_mortgage_arrears_and_smi_parity() -> None:
    expected = _load_t19_figures()

    # HH-02 arrears advance & voluntary sale equity waterfall
    hh02 = reproduce_t19_04_hh02_fixture()
    ledger = hh02["ledger"]
    wf = hh02["sale_waterfall"]

    assert ledger.gross_public_out_gbp == Decimal(expected["T19-04/HH-02/advance"])
    assert ledger.events[1].public_cash_gbp == Decimal(expected["T19-04/HH-02/income collection"])
    assert wf["sale_recovery_gbp"] == Decimal(expected["T19-04/HH-02/sale recovery"])
    assert ledger.cumulative_net_public_cash_gbp == Decimal(expected["T19-04/HH-02/net_public_cash"])
    assert ledger.closing_contractual_debt_gbp == Decimal(expected["T19-04/HH-02/closing_debt"])

    # HH-01 post-April 2023 SMI monthly equivalent with open post-observation fields
    smi = evaluate_post_april_2023_smi_comparator()
    assert smi["monthly_equivalent_payment_public_cash_gbp"] == Decimal(expected["T19-04/HH-01/payment"])
    assert smi["last_observed_contractual_balance_gbp"] == Decimal(expected["T19-04/HH-01/last-balance"])
    assert smi["fy_end_closing_stock_gbp"] is None
    assert smi["fy_end_closing_principal_gbp"] is None
    assert smi["fy_end_closing_interest_gbp"] is None
    assert smi["fy_end_collectible_gbp"] is None
    assert smi["later_net_recovery_gbp"] is None
    assert smi["smi_uc_waiting_months"] == 3
    assert smi["smi_zero_earnings_rule_active"] is False


def test_t19_05_accounting_controls_and_zero_offset_parity() -> None:
    expected = _load_t19_figures()

    # IFRS 9 amortised cost vs FVTPL
    ac = evaluate_ifrs9_remission_control("amortised_cost")
    assert ac.carrying_amount_before_remission == Decimal(expected["T19-05/amortised cost/carrying_amount_before_remission"])
    assert ac.derecognition_loss == Decimal(expected["T19-05/amortised cost/derecognition_loss"])
    assert ac.derecognition_cash == Decimal(expected["T19-05/amortised cost/derecognition_cash"])
    assert ac.closing_carrying_amount == Decimal(expected["T19-05/amortised cost/closing_carrying_amount"])
    assert ac.incremental_ecl == Decimal(expected["T19-05/amortised cost/incremental_ecl"])
    assert ac.subsequent_fair_value_loss is None

    fv = evaluate_ifrs9_remission_control("FVTPL")
    assert fv.carrying_amount_before_remission == Decimal(expected["T19-05/FVTPL/carrying_amount_before_remission"])
    assert fv.derecognition_loss == Decimal(expected["T19-05/FVTPL/derecognition_loss"])
    assert fv.derecognition_cash == Decimal(expected["T19-05/FVTPL/derecognition_cash"])
    assert fv.closing_carrying_amount == Decimal(expected["T19-05/FVTPL/closing_carrying_amount"])
    assert fv.incremental_ecl is None
    assert fv.subsequent_fair_value_loss == Decimal(expected["T19-05/FVTPL/subsequent_fair_value_loss"])

    # ONS 3-way statistical partition
    full_loan = classify_ons_loan_advance(Decimal("100.00"), "full_loan")
    assert full_loan.posted_public_cash == Decimal(expected["T19-05/full loan/posted_public_cash"])
    assert full_loan.f4_origination == Decimal(expected["T19-05/full loan/hypothetical_f4_origination"])
    assert full_loan.nonfinancial_expenditure_d99 == Decimal(expected["T19-05/full loan/hypothetical_nonfinancial_expenditure"])

    part = classify_ons_loan_advance(Decimal("100.00"), "partitioned", partition_f4_share=0.60)
    assert part.posted_public_cash == Decimal(expected["T19-05/illustrative partition/posted_public_cash"])
    assert part.f4_origination == Decimal(expected["T19-05/illustrative partition/hypothetical_f4_origination"])
    assert part.nonfinancial_expenditure_d99 == Decimal(expected["T19-05/illustrative partition/hypothetical_nonfinancial_expenditure"])

    full_exp = classify_ons_loan_advance(Decimal("100.00"), "full_expenditure")
    assert full_exp.posted_public_cash == Decimal(expected["T19-05/full expenditure/posted_public_cash"])
    assert full_exp.f4_origination == Decimal(expected["T19-05/full expenditure/hypothetical_f4_origination"])
    assert full_exp.nonfinancial_expenditure_d99 == Decimal(expected["T19-05/full expenditure/hypothetical_nonfinancial_expenditure"])

    # Intra-public consolidation control
    consol = consolidate_intra_public_transfers(
        [
            PublicEntityLeg("test department", Decimal("-80.00"), is_intra_public=True),
            PublicEntityLeg("test council", Decimal("80.00"), is_intra_public=True),
        ]
    )
    assert consol["test department"] == Decimal(expected["T19-05/consolidation/test department"])
    assert consol["test council"] == Decimal(expected["T19-05/consolidation/test council"])
    assert consol["consolidated_public_bodies"] == Decimal(expected["T19-05/consolidation/consolidated public bodies"])

    # Uncalled guarantee & zero unverified offset credit
    guar = evaluate_guarantee_cash_flow(Decimal("500.00"), Decimal("0.00"))
    assert guar["cash_paid_gbp"] == Decimal(expected["T19-05/uncalled-guarantee"])
    assert ledger1_unverified_offset_credit() == Decimal(expected["T19-05/zero-offset-credit"])
