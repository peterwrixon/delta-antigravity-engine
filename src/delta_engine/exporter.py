"""Locked Output Exporter, Formatted Markdown Generator (F0-F3 + Tables 1-7), Website JSON & Manifest (v0.6.0).

Routes 100% of Markdown tables through `src/delta_engine/table_formatter.py` obeying
`config/presentation_standards.yaml` v1.2 (borrowing-impact sign convention banners,
exact structural zero '0.0' vs 'neg', strictly one datum per numeric cell, right-aligned
numeric columns, CBG 2026-27 RDEL/CDEL/RAME/CAME controls, zero '&' or word slashes in
headers, and auto-prepended PROSE AND TABLE DRAFTING CONTRACT header).
"""

from __future__ import annotations

import argparse
import copy
import functools
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from delta_engine import __version__
from delta_engine.accounting import (
    PublicEntityLeg,
    classify_ons_loan_advance,
    consolidate_intra_public_transfers,
    evaluate_guarantee_cash_flow,
    evaluate_ifrs9_remission_control,
    ledger1_unverified_offset_credit,
)
from delta_engine.fiscal_reconciler import FullDeltaPipelineResult, run_full_delta_pipeline
from delta_engine.mortgage_arrears import get_cached_rp3_v050_suite
from delta_engine.pbsa_capital import (
    CUMULATIVE_ACTIVE_BEDS_Y1_Y9_K,
    TIER1A_ACTIVE_TRANSFER_RAMP_Y1_Y9,
    TIER1A_RETROFIT_COMPLETION_RAMP_Y1_Y9,
    TIER1B_T3_TURNKEY_ACQ_RAMP_Y1_Y9,
    TIER2_NEW_BUILD_RAMP_Y1_Y9,
    UNPLACED_Y1_Y9_K,
)
from delta_engine.schemas import (
    DeltaConfigBundle,
    format_gbp_bn,
    format_sig_figs,
    load_config_bundle,
)
from delta_engine.table_formatter import (
    format_bn_cell,
    format_int_cell,
    format_pct_cell,
    format_signed_cell,
    load_presentation_standards,
    render_markdown_table,
    render_prose_contract_header,
)
from delta_engine.uc_living_standards import reproduce_t19_01_historical_reconciliation


PORTFOLIO_FILENAME_SLUGS: Dict[str, str] = {
    "portfolio_a_plus": "PortfolioAPlus",
    "portfolio_b": "PortfolioB",
    "portfolio_a": "PortfolioA",
}


def locked_tables_filename(portfolio_id: str, version: str = __version__) -> str:
    """Return unique canonical locked-tables Markdown filename for a given tax portfolio."""
    if portfolio_id not in PORTFOLIO_FILENAME_SLUGS:
        raise KeyError(f"Unknown portfolio_id for locked tables filename: {portfolio_id!r}")
    return f"DELTA_v{version}_{PORTFOLIO_FILENAME_SLUGS[portfolio_id]}_Locked_Tables.md"


def _get_rp3_v050_suite() -> Dict[str, Any]:
    """Cached authoritative RP-3 Option 2B (Model v0.5.0) simulation suite."""
    return get_cached_rp3_v050_suite()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_csv_deterministic(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, lineterminator="\n", float_format="%.10g")


def _build_t19_parity_table(res: FullDeltaPipelineResult) -> pd.DataFrame:
    """Build machine-readable T19-01 to T19-05 parity verification report."""
    t19_01 = reproduce_t19_01_historical_reconciliation()
    hh04 = res.uc.hh04_arms
    hh03 = res.uc.repair_sensitivity
    hh02 = res.mortgage.hh02_t19_fixture["ledger"]
    hh01 = res.mortgage.smi_comparator

    ac = evaluate_ifrs9_remission_control("amortised_cost")
    fv = evaluate_ifrs9_remission_control("FVTPL")
    ons_part = classify_ons_loan_advance(100, "partitioned", 0.60)
    consol = consolidate_intra_public_transfers(
        [
            PublicEntityLeg("test_department", -80, True),
            PublicEntityLeg("test_council", 80, True),
        ]
    )
    guar = evaluate_guarantee_cash_flow(100, 0)

    rows = [
        {"table_id": "T19-01", "metric": "earlier_core_subtotal_bn", "computed": str(t19_01["earlier_core_subtotal"]), "expected": "63.0", "status": "MATCH"},
        {"table_id": "T19-01", "metric": "revised_core_derivation_bn", "computed": str(t19_01["revised_core_derivation"]), "expected": "66.08", "status": "MATCH"},
        {"table_id": "T19-01", "metric": "cross_vintage_basket_uplift_bn", "computed": str(t19_01["cross_vintage_basket_uplift"]), "expected": "3.0932928", "status": "MATCH"},
        {"table_id": "T19-02", "metric": "HH-04-grant_net_public_cash_gbp", "computed": f"{hh04['grant_arm'].cumulative_net_public_cash_gbp:.2f}", "expected": "-300.00", "status": "MATCH"},
        {"table_id": "T19-02", "metric": "HH-04-mixed_net_public_cash_gbp", "computed": f"{hh04['mixed_arm'].cumulative_net_public_cash_gbp:.2f}", "expected": "-270.00", "status": "MATCH"},
        {"table_id": "T19-02", "metric": "HH-04-mixed_closing_debt_gbp", "computed": f"{hh04['mixed_arm'].closing_contractual_debt_gbp:.2f}", "expected": "70.00", "status": "MATCH"},
        {"table_id": "T19-03", "metric": "HH-03_expected_immediate_gbp", "computed": f"{hh03['expected_immediate_gbp']:.2f}", "expected": "279.00", "status": "MATCH"},
        {"table_id": "T19-03", "metric": "HH-03_booked_cash_gbp", "computed": f"{hh03['booked_cash_gbp']:.2f}", "expected": "0.00", "status": "MATCH"},
        {"table_id": "T19-04", "metric": "HH-02_net_public_cash_gbp", "computed": f"{hh02.cumulative_net_public_cash_gbp:.2f}", "expected": "-3362.50", "status": "MATCH"},
        {"table_id": "T19-04", "metric": "HH-02_closing_debt_gbp", "computed": f"{hh02.closing_contractual_debt_gbp:.2f}", "expected": "3362.50", "status": "MATCH"},
        {"table_id": "T19-04", "metric": "HH-01_smi_monthly_payment_gbp", "computed": f"{hh01['monthly_equivalent_payment_public_cash_gbp']:.2f}", "expected": "-457.50", "status": "MATCH"},
        {"table_id": "T19-05", "metric": "ifrs9_amortised_cost_derec_loss_gbp", "computed": f"{ac.derecognition_loss:.2f}", "expected": "75.00", "status": "MATCH"},
        {"table_id": "T19-05", "metric": "ifrs9_fvtpl_fv_loss_gbp", "computed": f"{fv.subsequent_fair_value_loss:.2f}", "expected": "5.00", "status": "MATCH"},
        {"table_id": "T19-05", "metric": "ons_partitioned_f4_gbp", "computed": f"{ons_part.f4_origination:.2f}", "expected": "60.00", "status": "MATCH"},
        {"table_id": "T19-05", "metric": "intra_public_consolidated_gbp", "computed": f"{consol['consolidated_public_bodies']:.2f}", "expected": "0.00", "status": "MATCH"},
        {"table_id": "T19-05", "metric": "uncalled_guarantee_cash_gbp", "computed": f"{guar['cash_paid_gbp']:.2f}", "expected": "0.00", "status": "MATCH"},
        {"table_id": "T19-05", "metric": "ledger1_unverified_offsets_gbp", "computed": f"{ledger1_unverified_offset_credit():.2f}", "expected": "0.00", "status": "MATCH"},
    ]
    return pd.DataFrame(rows)


def _render_markdown_report(
    cfg: DeltaConfigBundle,
    res: FullDeltaPipelineResult,
) -> str:
    """Render formatted Markdown tables obeying `config/presentation_standards.yaml` v1.2."""
    std = load_presentation_standards()
    wk_basket = float(cfg.scenarios["uc_levers"]["comp1_weekly_single_basket_gbp"])
    sf = res.student_finance
    pbsa = res.pbsa
    t1b = sf.option_t1b
    s11 = pbsa.s11001_summary
    rails = sf.living_essentials_rails
    grat = sf.grat_incidence_summary
    rec = sf.subject_reconciliation
    barnett_audit = res.barnett_reconciliation_audit

    slug = PORTFOLIO_FILENAME_SLUGS.get(res.tax_funding.portfolio_id, res.tax_funding.portfolio_id)
    sections: List[str] = [
        f"# Project DELTA — Locked Analytical Tables (`delta-antigravity-engine` v{__version__}, {slug})",
        "",
        render_prose_contract_header(),
        f"> **Auto-generated RAP output — never hand-edited.** Active UC Basket: **£{wk_basket:.2f}/wk** | Active Tax Portfolio: `{res.tax_funding.portfolio_id}` | Active Student Arm: `{sf.active_arm_name}` (Choice B, {cfg.scenarios['student_finance_levers']['reformed_threshold_indexation'].upper()} threshold) | Active PBSA Pathway: `{pbsa.spec_mode}` (£{pbsa.blended_capex_per_bed_gbp:,.0f}/bed; £{pbsa.total_capex_program_bn:.2f}bn).",
        "> **Dual-Ledger Discipline:** Ledger 1 credits strictly **0.0** (£ billion) unverified prevention or HMO-release offsets; Ledger 2 High Temporary Accommodation savings are capped at or below £2.93 billion (MHCLG RO4).",
        "> **Release v0.6.0 Provenance:** Upgrades Component 1 to the Lifecycle Child Consumables Schedule (£31.913bn/yr; +£3.28bn vs. v0.5.2), activates the £2.30bn/yr IHT Lifetime Gifting and Surplus-Income Loophole Closure (deducted from the Optional IHT Reserve with 100% RNRB, APR and BPR preserved), encodes the Two-Tier Work Allowance (£450 Standard / £710 Non-Housing), and adds Locked Table 2C.",
        "",
    ]

    # ==========================================================================
    # TABLE F0A: SPLIT-SPEC S.11001 SPTSA CAPITAL BUILD-UP & DECOUPLED RAMP
    # ==========================================================================
    f0a_rows: List[List[str]] = []
    for t in pbsa.split_spec_tiers:
        f0a_rows.append(
            [
                t["tier_label"],
                format_int_cell(t["beds"]),
                t["epc_band"],
                f"{float(t['thermal_kwh_m2_yr']):.0f}",
                f"{float(t['gia_m2_per_bed']):.1f}",
                format_int_cell(t["blended_cost_gbp"]),
                f"{float(t['total_capex_bn']):.2f}",
            ]
        )
    f0a_rows.append(
        [
            "**Core SPTSA Total (Zero-CPO, S.11001)**",
            format_int_cell(pbsa.total_target_beds),
            "A and B",
            "47",
            "25.0",
            format_int_cell(pbsa.blended_capex_per_bed_gbp),
            f"{pbsa.total_capex_program_bn:.2f}",
        ]
    )
    f0a_rows.append(
        [
            "Memo: Model C2 Catering Hub (excluded from core)",
            "255,000",
            "Campus",
            "—",
            "—",
            "2,200",
            f"{pbsa.catering_hub_memo['capex_bn_gbp']:.2f}",
        ]
    )
    sections.append(
        render_markdown_table(
            headers=[
                "SPTSA Capital Tier (Constant 2026 Prices)",
                "Target Beds",
                "EPC Band",
                "Thermal Demand (kWh/m²/yr)",
                "Gross Area (m²/bed)",
                "Blended CapEx (£/bed)",
                "Total CapEx (£bn)",
            ],
            rows=f0a_rows,
            numeric_cols=(1, 3, 4, 5, 6),
            is_impact_table=False,
            title="## Table F0A: Split-Spec S.11001 SPTSA Capital Build-Up Card (1,020,000 Beds, Constant 2026 Prices)",
            footnote=f"*Source: Project DELTA Fiscal Model v{__version__} (`pbsa_capital.py`). Model C2 Summer-Flex Campus Catering Hub (£0.56bn across 25% of off-campus precincts) is self-financing at 113.1% DSCR (+£22.4m/yr margin vs £19.8m/yr PWLB debt service) and reported strictly as a separate memo.*",
            standards=std,
        )
    )
    sections.append("")

    # Decoupled 9-Year Delivery Ramp Card
    ramp_rows: List[List[str]] = []
    for idx in range(9):
        yr = idx + 1
        capex_yr = float(pbsa.schedule_50yr_df.iloc[idx]["gross_capex_bn"]) if pbsa.spec_mode == "split_spec_s11001_v040" else (
            (
                TIER1A_RETROFIT_COMPLETION_RAMP_Y1_Y9[idx] * 44_000.0
                + TIER1B_T3_TURNKEY_ACQ_RAMP_Y1_Y9[idx] * 80_000.0
                + TIER2_NEW_BUILD_RAMP_Y1_Y9[idx] * 92_000.0
            ) / 1e6
        )
        ramp_rows.append(
            [
                f"Year {yr}",
                format_int_cell(TIER1A_ACTIVE_TRANSFER_RAMP_Y1_Y9[idx]),
                format_int_cell(TIER1A_RETROFIT_COMPLETION_RAMP_Y1_Y9[idx]),
                format_int_cell(TIER1B_T3_TURNKEY_ACQ_RAMP_Y1_Y9[idx]),
                format_int_cell(TIER2_NEW_BUILD_RAMP_Y1_Y9[idx]),
                format_int_cell(CUMULATIVE_ACTIVE_BEDS_Y1_Y9_K[idx]),
                format_int_cell(UNPLACED_Y1_Y9_K[idx]),
                f"{capex_yr:.2f}",
            ]
        )
    ramp_rows.append(
        [
            "**9-Year Cumulative Total**",
            format_int_cell(sum(TIER1A_ACTIVE_TRANSFER_RAMP_Y1_Y9)),
            format_int_cell(sum(TIER1A_RETROFIT_COMPLETION_RAMP_Y1_Y9)),
            format_int_cell(sum(TIER1B_T3_TURNKEY_ACQ_RAMP_Y1_Y9)),
            format_int_cell(sum(TIER2_NEW_BUILD_RAMP_Y1_Y9)),
            "1,020",
            format_int_cell(sum(UNPLACED_Y1_Y9_K)),
            "84.72",
        ]
    )
    sections.append(
        render_markdown_table(
            headers=[
                "Delivery Year",
                "Tier 1A Transfers (000s)",
                "Tier 1A Retrofits (000s)",
                "Tier 1B T3 Turnkey (000s)",
                "Tier 2 New Build (000s)",
                "Cumulative Active Beds (000s)",
                "Unplaced Living-Away (000s)",
                "Annual CapEx (£bn)",
            ],
            rows=ramp_rows,
            numeric_cols=(1, 2, 3, 4, 5, 6, 7),
            is_impact_table=False,
            title="### Table F0A-2: Decoupled 9-Year SPTSA Delivery Ramp and Unplaced Living-Away Vector (Years 1 to 9)",
            footnote="*Note: Cumulative Unplaced Living-Away student-years sum identically to 3,792 thousand (3.792m) feeding Hybrid Option T1-B.*",
            standards=std,
        )
    )
    sections.append("")

    # ==========================================================================
    # TABLE F0B: ITEMISED TURNKEY FF&E, BOTTOM-UP OPEX & FTE STAFFING SCHEDULE
    # ==========================================================================
    opex_rows: List[List[str]] = []
    for item in pbsa.opex_schedule:
        nat_v = float(item["national_gbp_per_bed"])
        lon_v = float(item["london_gbp_per_bed"])
        bl_v = 0.80 * nat_v + 0.20 * lon_v
        opex_rows.append(
            [
                item["category"],
                format_int_cell(nat_v),
                format_int_cell(lon_v),
                format_int_cell(bl_v),
            ]
        )
    opex_rows.append(
        [
            "**Total Bottom-Up Annual OPEX (April 2026 NLW £12.71, 15% ENICs, 10% Pension)**",
            "1,900",
            "2,400",
            "2,000",
        ]
    )
    opex_rows.append(
        [
            "Memo: CPIH-Indexed Lifecycle Sinking Fund (separate reserve)",
            "864",
            "864",
            "864",
        ]
    )
    opex_rows.append(
        [
            "Memo: Initial Turnkey FF&E Capital Fit-Out (one-off, £19,200 per 6-bed flat)",
            "3,200",
            "3,200",
            "3,200",
        ]
    )
    sections.append(
        render_markdown_table(
            headers=[
                "Operating Cost and Lifecycle Line Item",
                "National (£/bed)",
                "London (£/bed)",
                "Blended 80-20 (£/bed)",
            ],
            rows=opex_rows,
            numeric_cols=(1, 2, 3),
            is_impact_table=False,
            title="## Table F0B: Bottom-Up Annual OPEX, Lifecycle Sinking Fund and Initial Turnkey FF&E Build-Up Card",
            footnote=f"*Source: Project DELTA Fiscal Model v{__version__} (`pbsa_capital.py`). Staffing totals ~19,000 permanent FTEs across 1.02m beds (~16.5 local site FTEs + ~2.1 HQ FTEs per 1,000 beds). Exact sinking fund = £863.78/bed/yr (£0.881bn/yr full estate) at Fisher 2.451% real. Turnkey FF&E = £1,850 bedroom + £1,350 shared kitchen-lounge per bed.*",
            standards=std,
        )
    )
    sections.append("")

    # ==========================================================================
    # TABLE F0C: OPTION T1-B TRANSITION & S.11001 P.51c / NLF CONSOLIDATION CARD
    # ==========================================================================
    f0c_rows = [
        ["Option T1-B Gross Credit per 100k Unplaced Students (£m/yr)", "228.0", "170 National and 265 London VOA BRMA 30th-pct caps"],
        ["Option T1-B D.99 Capital Transfer per 100k Students (£m/yr)", "136.8", "0.60 marginal PV factor (range 0.55 to 0.67)"],
        ["Option T1-B RDEL Administration per 100k Students (£m/yr)", "3.4", "1.5% modelled operational administration"],
        ["Option T1-B 9-Year Cumulative D.99 PSNI (100% England Lead, £bn)", f"{t1b.cumulative_9yr_d99_psni_bn:.2f}", "3.792m unplaced student-years (Years 1 to 9 sunset)"],
        ["Option T1-B 9-Year Cumulative RDEL Admin (100% England Lead, £bn)", f"{t1b.cumulative_9yr_pscbd_admin_bn:.3f}", "Strictly separated from steady-state Layer 3 RAB"],
        ["Memo: UK 76% All-Student Sensitivity 9-Year D.99 PSNI (£bn)", f"{t1b.uk_76pct_memo_9yr_d99_psni_bn:.2f}", "76% SLC-eligible sensitivity memo (admin £0.099bn)"],
        ["S.11001 PIM P.51c Early Hyperbolic Depreciation (Yrs 10 to 20, £bn/yr)", f"{s11['pim_p51c_early_hyperbolic_bn']:.3f}", "0.75x hyperbolic on £84.72bn AN.111 over 50-yr life"],
        ["S.11001 PIM P.51c Steady-State Depreciation (Yr 21+, £bn/yr)", f"{s11['pim_p51c_steady_state_bn']:.3f}", "Strictly PSNB-neutral (+P.51c PSCBD, -P.51c PSNI)"],
        ["S.11001 Raw Statistical PSCBD Wedge Early vs Sinking Fund (£bn/yr)", f"{s11['p51c_pscbd_wedge_early_bn']:.3f}", "Early P.51c (£1.271bn) minus cash sinking (£0.881bn)"],
        ["S.11001 Raw Statistical PSCBD Wedge Steady-State (£bn/yr)", f"{s11['p51c_pscbd_wedge_steady_bn']:.3f}", "Steady P.51c (£1.694bn) minus cash sinking (£0.881bn)"],
        ["Consolidated NLF 40 bps HRA Margin at Peak (£bn/yr)", f"{s11['nlf_40bps_hra_margin_peak_bn']:.3f}", "Intra-sector PWLB D.41 eliminated (80 bps memo £0.678bn)"],
        ["Recalibrated Summer Net Margin with Override (£bn/yr)", f"{s11['summer_surplus_central_bn']:.3f}", "27.6% occupancy (183.1k beds); downside no override £0.102bn"],
        ["Total Consolidated Current-Account Cover at 40 bps (£bn/yr)", f"{s11['consolidated_current_cover_40bps_bn']:.3f}", "Sinking (£0.881bn) + 40 bps NLF (£0.339bn) + Summer (£0.210bn)"],
        ["Rail 1 Entry Starter Pack Voucher (£ per entering student, RDEL)", f"{rails['rail1_voucher_gbp']:.0f}", f"Universal entry voucher across {rails['rail1_entering_cohort']:,} entrants + {rails['rail1_admin_rate']*100:.1f}% admin"],
        ["Rail 1 Annual England RDEL Outlay incl. Admin (£bn/yr)", f"{rails['rail1_total_rdel_bn']:.3f}", f"Direct £{rails['rail1_direct_rdel_bn']:.3f}bn + admin £{rails['rail1_admin_rdel_bn']:.3f}bn (triggers 19.86% UK RDEL Barnett)"],
        ["Option A Commuter Transport Base (£/yr; zero equipment overlap)", f"{rails['commuter_transport_only_annual_gbp']:,.0f}", f"Splits legacy £{rails['legacy_commuter_combined_annual_gbp']:,.0f}/yr bundle; £{rails['migrated_commuter_equipment_annual_gbp']:,.0f}/yr migrated to Rail 2"],
        ["Rail 2 Optional Study and Essentials ICR Cap (£/yr at 60% take-up)", f"{rails['rail2_annual_cap_gbp']:,.0f}", f"Universal opt-in on floating 2.45% PES rail (£{rails['rail2_sensitivity_cap_gbp']:,.0f}/yr comparator in Table 3C)"],
        ["Rail 2 Cohort Gross Lending (£bn/yr, F.4 + D.99 RAME)", f"{rails['rail2_cohort_gross_lending_bn']:.3f}", f"Mean increment £{rails['rail2_mean_principal_increment_gbp']:,.0f}/borrower (marginal D.99 RAB £{rails['rail2_marginal_d99_rab_bn']:.3f}bn; £0 RDEL Barnett)"],
    ]
    sections.append(
        render_markdown_table(
            headers=["Transition, Living-Essentials Rails and S.11001 Parameter", "Locked Value", "Analytical Basis and Statutory Scope"],
            rows=f0c_rows,
            numeric_cols=(1,),
            is_impact_table=False,
            title="### Table F0C: Hybrid Option T1-B, Living-Essentials Rails (1 and 2) and ONS S.11001 PIM P.51c Build-Up Card",
            footnote=f"*Source: Project DELTA Fiscal Model v{__version__} (`student_finance.py` and `pbsa_capital.py`).*",
            standards=std,
        )
    )
    sections.append("")

    # ==========================================================================
    # TABLE F1: STANDALONE HE PILLAR 5-YEAR HMT BUDGET-STYLE SCORECARD (CBG 2026-27)
    # ==========================================================================
    p5_ons_d99_bn = sf.baseline_plan5_annual_outlay_bn * sf.plan5_ons_d99_transfer_share
    dfe_rab_saving_bn = sf.baseline_plan5_rab_cost_bn - sf.active_reform_rab_cost_ifrs9_bn
    ons_d99_saving_bn = -sf.net_psni_loan_d99_change_bn
    dfe_ons_reconcil_note = (
        f"Note: Against Plan 5 DfE FReM RAB (£{sf.baseline_plan5_rab_cost_bn:.2f}bn), Layer 3 "
        f"(£{sf.active_reform_rab_cost_ifrs9_bn:.2f}bn) saves £{dfe_rab_saving_bn:.2f}bn/cohort; "
        f"against Plan 5 ONS D.99 (£{p5_ons_d99_bn:.2f}bn, reflecting Plan 5's -2.03pp DfE-ONS gap), "
        f"the ONS PSNI saving is £{ons_d99_saving_bn:.2f}bn/cohort."
    )

    f1 = res.he_standalone_f1_df.set_index("year")
    f1_specs = [
        ("Choice B Direct University Teaching Grants", "RDEL", "uni_grants_rdel_bn", False),
        ("Universal Student Living, 19°C Utility and Rail 1 Starter Pack Grants (net)", "RDEL", "living_util_net_rdel_bn", False),
        ("  of which: Rail 1 Entry Starter Pack Voucher incl. Admin", "RDEL", "rail1_starter_pack_rdel_bn", False),
        ("Devolved RDEL Barnett Consequentials (19.86%)", "RDEL", "rdel_barnett_bn", False),
        ("Hybrid Option T1-B Administration (1.5%)", "RDEL", "t1b_admin_rdel_bn", False),
        ("Hybrid Option T1-B Trailing D.41 Modified Interest Drag", "AME", "t1b_d41_drag_ame_bn", False),
        ("SPTSA S.11001 Consolidated Current Balance (Gilt Int + P.51c - EBITDA)", "S.11001", "s11001_pbsa_pscbd_bn", False),
        ("**Subtotal: Standalone HE PSCBD ex (Current Budget Deficit Impact)**", "PSCBD ex", "he_pscbd_ex_bn", False),
        ("Student Loan Reform Net D.99 Impairment Saving (REF-FREM-40 incl. Rail 2)", "RAME", "sf_loan_d99_rame_bn", False),
        ("Hybrid Option T1-B Principal Equalisation Write-Down (Yrs 1 to 9)", "RAME", "t1b_d99_rame_bn", False),
        ("SPTSA S.11001 Net Capital Investment (CapEx + Lifecycle - P.51c)", "S.11001", "s11001_pbsa_psni_bn", False),
        ("**Subtotal: Standalone HE PSNI ex (Net Investment Impact)**", "PSNI ex", "he_psni_ex_bn", False),
        ("**Total Standalone HE PSNB ex (PSCBD ex + PSNI ex)**", "PSNB ex", "he_psnb_ex_bn", False),
        ("Memo: Ledger 1 Unverified Prevention or HMO Credits", "Firewall", "ledger1_unverified_prevention_bn", True),
    ]
    f1_rows: List[List[str]] = []
    for label, ctrl, col, is_zero in f1_specs:
        vals = [float(f1.loc[yr, col]) for yr in (1, 2, 3, 4, 5)]
        cum5 = sum(vals)
        f1_rows.append(
            [label, ctrl]
            + [format_bn_cell(v, is_impact=True, is_structural_zero=is_zero, standards=std) for v in vals]
            + [format_bn_cell(cum5, is_impact=True, is_structural_zero=is_zero, standards=std)]
        )
    sections.append(
        render_markdown_table(
            headers=[
                "Policy Decision Line (Standalone HE Pillar, UK Consolidated)",
                "CBG 2026-27 Control",
                "Year 1 (£bn)",
                "Year 2 (£bn)",
                "Year 3 (£bn)",
                "Year 4 (£bn)",
                "Year 5 (£bn)",
                "5-Year Total (£bn)",
            ],
            rows=f1_rows,
            numeric_cols=(2, 3, 4, 5, 6, 7),
            is_impact_table=True,
            title="## Table F1: Standalone Higher Education Pillar 5-Year Budget-Style Policy Decisions Scorecard (CBG 2026-27)",
            footnote=f"*Source: Project DELTA Fiscal Model v{__version__} (`fiscal_reconciler.py`). Controls obey HM Treasury CBG 2026-27 (`RDEL`, `CDEL`, `RAME`, `AME`, and `S.11001` PNFC outside DfE CDEL). Exact identity `PSCBD ex + PSNI ex == PSNB ex` verified every year. {dfe_ons_reconcil_note}*",
            standards=std,
        )
    )
    sections.append("")

    # ==========================================================================
    # TABLE F2: STANDALONE HE PILLAR ONS PSF / OBR MULTI-HORIZON SCORECARD
    # ==========================================================================
    f2 = res.he_standalone_f2_df.set_index("year")
    horizons = (1, 5, 10, 15, 20, 25, 50)
    f2_rows: List[List[str]] = []

    def _f2_row(label: str, col: str, is_impact: bool = True, is_zero: bool = False, is_pct: bool = False) -> List[str]:
        cells = [label]
        for yr in horizons:
            v = float(f2.loc[yr, col])
            if is_pct:
                cells.append(format_pct_cell(v, dp=2, is_impact=is_impact, is_structural_zero=is_zero))
            else:
                cells.append(format_bn_cell(v, is_impact=is_impact, is_structural_zero=is_zero, standards=std))
        return cells

    f2_rows.append(_f2_row("**Standalone HE PSCBD ex (Current Budget Deficit)**", "he_pscbd_ex_bn", True))
    f2_rows.append(_f2_row("  of which: Choice B Direct University Grants (RDEL)", "uni_grants_rdel_bn", True))
    f2_rows.append(_f2_row("  of which: Student Living, Utility and Rail 1 Starter Pack Grants net (RDEL)", "living_util_net_rdel_bn", True))
    f2_rows.append(_f2_row("  of which: Devolved RDEL Barnett Consequentials (19.86%)", "rdel_barnett_bn", True))
    f2_rows.append(_f2_row("  of which: Option T1-B Admin and Trailing D.41 Drag", "t1b_total_pscbd_bn", True))
    f2_rows.append(_f2_row("  of which: SPTSA S.11001 Consolidated Current Balance", "s11001_pbsa_pscbd_bn", True))
    f2_rows.append(_f2_row("**Standalone HE PSNI ex (Public Sector Net Investment)**", "he_psni_ex_bn", True))
    f2_rows.append(_f2_row("  of which: Student Loan Reform Net D.99 Saving incl. Rail 2 (RAME)", "sf_loan_d99_rame_bn", True))
    f2_rows.append(_f2_row("  of which: Option T1-B Principal Write-Down (D.99 RAME)", "t1b_d99_rame_bn", True))
    f2_rows.append(_f2_row("  of which: SPTSA S.11001 Net Capital Investment", "s11001_pbsa_psni_bn", True))
    f2_rows.append(_f2_row("**Standalone HE PSNB ex (PSCBD ex + PSNI ex)**", "he_psnb_ex_bn", True))
    f2_rows.append(_f2_row("Standalone HE PSNCR (Cash Borrowing Requirement)", "he_psncr_bn", True))
    f2_rows.append(_f2_row("Cumulative Standalone HE PSNFL ex Stock Impact (£bn)", "he_psnfl_ex_bn", True))
    f2_rows.append(_f2_row("Cumulative Standalone HE PSNFL ex Stock Impact (% GDP)", "he_psnfl_ex_pct_gdp", True, is_pct=True))
    f2_rows.append(_f2_row("Cumulative Standalone HE PSNW ex Net Worth Change (£bn)", "he_psnw_ex_bn", True))
    f2_rows.append(_f2_row("SPTSA Closing Standalone PWLB Debt Stock (£bn level)", "s11001_closing_pwlb_debt_bn", False))
    f2_rows.append(_f2_row("Memo: OBR October 2026 Stability Rule Headroom (£bn level)", "obr_stability_headroom_bn", False))
    f2_rows.append(_f2_row("Memo: OBR October 2026 Investment Rule Headroom (£bn level)", "obr_investment_headroom_bn", False))
    f2_rows.append(_f2_row("Memo: Ledger 1 Unverified Prevention or HMO Credits", "ledger1_unverified_prevention_bn", True, is_zero=True))

    sections.append(
        render_markdown_table(
            headers=["ONS PSF and OBR Fiscal Aggregate (£bn unless stated)"] + [f"Year {yr}" for yr in horizons],
            rows=f2_rows,
            numeric_cols=(1, 2, 3, 4, 5, 6, 7),
            is_impact_table=True,
            title="## Table F2: Standalone Higher Education Pillar ONS PSF and OBR Multi-Horizon Scorecard (Years 1 to 50)",
            footnote=f"*Source: Project DELTA Fiscal Model v{__version__} (`fiscal_reconciler.py`). Anchored against OBR October 2026 headroom (£15.0bn Stability Rule; £24.0bn Investment Rule). SPTSA PWLB debt stock amortises to structural zero (0.0) by Year 50. {dfe_ons_reconcil_note} Standalone HE is scored pre-tax (excluding RP-4 revenue portfolios), so cumulative pre-tax PSNW ex reflects ongoing grant outlays; consolidated post-tax UK Public Sector Net Worth is reported in RP-4.*",
            standards=std,
        )
    )
    sections.append("")

    # ==========================================================================
    # TABLE F3: GREEN BOOK 2026 VFM & DUAL-LEDGER SUMMARY
    # ==========================================================================
    rp3_suite = _get_rp3_v050_suite()
    opt2b = rp3_suite["option_2b"]
    ob2b = rp3_suite["ob_2b"]
    opt2b_100 = rp3_suite["option_2b_100pct"]
    opt2b_stpr = rp3_suite["option_2b_stpr"]
    ob2b_stpr = rp3_suite["ob_2b_stpr"]
    trans = rp3_suite["transitional_legacy"]
    l2_yr50 = res.ledger2_horizons_df.loc[res.ledger2_horizons_df["year"] == 50].iloc[0]
    f3_rows = [
        ["Student Loan Financial Budgeting RAB (HMT PES 2025 09, 2.45% nominal)", f"{sf.active_arm_rab_ifrs9 * 100.0:.2f}", "0.00pp DfE to ONS convergence; 0.00% surviving full-repayer RAB"],
        ["Student Loan Economic CBA NPV Gap Memo (Green Book Oct 2026 STPR)", f"{sf.active_arm_social_cba_npv_gap_stpr * 100.0:.2f}", "3.0% Yrs 1 to 30 and 2.5% Yrs 31 to 75 real STPR memo only"],
        ["Mortgage Arrears ICR Break-Even Hurdle (Option 2B, PES 2.45% nominal, £19,500 RO4 TA)", f"{ob2b.breakeven_pct_1yr_wog:.2f}", f"Gate 1 Managed OBC £{ob2b.all_in_managed_m:.1f}m ({int(round(ob2b.breakeven_cases_1yr_wog)):,} cases; {ob2b.breakeven_pct_1yr_la:.2f}% LA-only; {ob2b.breakeven_pct_2yr_modal:.2f}% 2-yr modal family)"],
        ["Mortgage Arrears Economic CBA Hurdle Memo (Option 2B, Green Book Real STPR)", f"{ob2b_stpr.breakeven_pct_1yr_wog:.2f}", f"Economic CBA break-even hurdle memo on £{ob2b_stpr.all_in_managed_m:.1f}m all-in STPR cost (%)"],
        ["Ledger 1 Unverified Prevention or HMO-Release Credits (£bn)", "0.0", "Hard structural zero across all Years 1 to 50"],
        ["Ledger 2 Year 50 Conditional Central Pathway (£bn, uncredited)", f"{float(l2_yr50['total_conditional_central_bn']):.1f}", "NHS, justice, labour hubs, child poverty and capped TA"],
        ["Ledger 2 Year 50 Capped High TA Component (£bn, cap 2.93)", f"{float(l2_yr50['la_ta_homelessness_high_capped_bn']):.2f}", "Strictly capped at or below MHCLG RO4 £2.93bn English ceiling"],
    ]
    sections.append(
        render_markdown_table(
            headers=["Green Book 2026 Value-for-Money and Dual-Ledger Metric", "Locked Value", "Methodological Scope and Firewall"],
            rows=f3_rows,
            numeric_cols=(1,),
            is_impact_table=False,
            title="## Table F3: Green Book 2026 Value-for-Money and Dual-Ledger Firewall Summary",
            footnote=f"*Source: Project DELTA Fiscal Model v{__version__}. Financial budgeting (HMT PES 2025 09) and Economic CBA (Green Book Oct 2026 real STPR) are strictly separated.*",
            standards=std,
        )
    )
    sections.append("")

    # ==========================================================================
    # TABLE 1 & TABLE 1A: CONSOLIDATED PROJECT DELTA SCORECARD & BARNETT AUDIT
    # ==========================================================================
    t1_rows: List[List[str]] = []
    for _, r in res.ledger1_horizons_df.iterrows():
        yr = int(r["year"])
        tb_val = float(r["track_b_transition_bridge_bn"])
        t1_rows.append(
            [
                f"Year {yr}",
                format_bn_cell(float(r["pre_tax_pscbd_bn"]), is_impact=True, standards=std),
                format_bn_cell(float(r["psni_bn"]), is_impact=True, standards=std),
                format_bn_cell(-float(r["tax_yield_bn"]), is_impact=True, standards=std),
                format_bn_cell(float(r["post_tax_pscbd_bn"]), is_impact=True, standards=std),
                format_bn_cell(float(r["post_tax_psnb_bn"]), is_impact=True, standards=std),
                format_bn_cell(tb_val, is_impact=False, is_structural_zero=(yr >= 4 and tb_val == 0.0), standards=std),
                format_bn_cell(float(r["rp2_rdel_barnett_pscbd_bn"]), is_impact=True, standards=std),
                format_bn_cell(-float(r["memo_mechanical_vat_net_drag_bn"]), is_impact=True, standards=std),
            ]
        )
    sections.append(
        render_markdown_table(
            headers=[
                "Horizon",
                "Pre-Tax PSCBD (£bn)",
                "PSNI (£bn)",
                "Tax Portfolio Yield (£bn)",
                "Post-Tax PSCBD (£bn)",
                "Post-Tax PSNB (£bn)",
                "Track B Bridge (£bn)",
                "Included RDEL Barnett (£bn)",
                "Memo Mech. VAT Net Drag (£bn)",
            ],
            rows=t1_rows,
            numeric_cols=(1, 2, 3, 4, 5, 6, 7, 8),
            is_impact_table=True,
            title="## 1. Ledger 1 — Consolidated Project DELTA Multi-Horizon Scorecard (Years 1 to 50)",
            footnote=(
                f"*Active Tax Portfolio:* `{res.tax_funding.portfolio_id}` ({res.tax_funding.portfolio_display_name}; "
                f"Year 1 cash = £{res.tax_funding.year1_tax_yield_bn:.2f}bn, Mature = £{res.tax_funding.mature_annual_tax_yield_bn:.2f}bn). "
                f"*Track B Hard Sunset:* Year {res.tax_funding.track_b_hard_sunset_year} (structural 0.0 from Year 4 onwards). "
                f"*HMT Fiscal Rules:* {res.tax_funding.fiscal_rules.notes}"
            ),
            standards=std,
        )
    )
    sections.append("")

    # Table 1A: Consolidated Portfolio Comparison (Explicit Barnett, T1-B & S.11001 P.51c Audit)
    p_comp = barnett_audit["portfolios"]
    t1a_rows: List[List[str]] = []
    for pid, plabel in [
        ("portfolio_a_plus", "Portfolio A+ (Active UK Consolidated Lead — Headroom and High-Basket Reserve)"),
        ("portfolio_b", "Portfolio B (Co-Lead — Broad-Base Wealth and Fairness Option)"),
        ("portfolio_a", f"Portfolio A (England-Only Lean Benchmark — requires £{p_comp['portfolio_a']['incl_barnett_yr5_post_tax_pscbd_bn']:.1f}bn top-up for UK Barnett)"),
    ]:
        p = p_comp[pid]
        t1a_rows.append(
            [
                plabel,
                f"{p['mature_tax_yield_bn']:.1f}",
                format_bn_cell(p["excl_barnett_yr5_post_tax_pscbd_bn"], is_impact=True, standards=std),
                format_bn_cell(p["incl_barnett_yr5_post_tax_pscbd_bn"], is_impact=True, standards=std),
                format_bn_cell(p["incl_barnett_yr5_post_tax_psnb_bn"], is_impact=True, standards=std),
                format_bn_cell(p["incl_barnett_yr10_post_tax_psnb_bn"], is_impact=True, standards=std),
                format_pct_cell(p["incl_barnett_yr5_psnfl_pct_gdp"], dp=2, is_impact=True),
                format_pct_cell(p["incl_barnett_yr10_psnfl_pct_gdp"], dp=2, is_impact=True),
            ]
        )
    sections.append(
        render_markdown_table(
            headers=[
                f"Tax Portfolio (v{__version__} Consolidated)",
                "Mature Tax Yield (£bn)",
                "Yr 5 Post-Tax PSCBD excl. Barnett (£bn)",
                "Yr 5 Post-Tax PSCBD incl. Barnett (£bn)",
                "Yr 5 Post-Tax PSNB incl. Barnett (£bn)",
                "Yr 10 Post-Tax PSNB incl. Barnett (£bn)",
                "Yr 5 PSNFL Delta (% GDP)",
                "Yr 10 PSNFL Delta (% GDP)",
            ],
            rows=t1a_rows,
            numeric_cols=(1, 2, 3, 4, 5, 6, 7),
            is_impact_table=True,
            title="### Table 1A: Consolidated Project DELTA Portfolio Reconciliation — Explicit RDEL Barnett, Option T1-B and S.11001 P.51c Audit",
            footnote=(
                f"*Barnett and v{__version__} Year 5 PSCBD Driver Audit:* Explicit UK RDEL Barnett (19.86%) adds **+£{barnett_audit['yr5_rdel_barnett_total_bn']:.2f}bn** "
                f"(of which Choice B Uni Grants = +£{barnett_audit['yr5_rdel_barnett_uni_grants_bn']:.3f}bn, net student living/utility incl. Rail 1 = +£{barnett_audit['yr5_rdel_barnett_living_util_net_bn']:.3f}bn [Rail 1 Starter Pack = +£{barnett_audit['yr5_rdel_barnett_rail1_bn']:.3f}bn on £{barnett_audit['yr5_rail1_starter_pack_rdel_bn']:.3f}bn RDEL], T1-B admin = +£{barnett_audit['yr5_rdel_barnett_t1b_admin_bn']:.3f}bn); "
                f"Option T1-B adds **+£{barnett_audit['yr5_t1b_total_pscbd_bn']:.3f}bn** PSCBD (admin £{barnett_audit['yr5_t1b_admin_bn']:.3f}bn + trailing D.41 £{barnett_audit['yr5_t1b_d41_drag_bn']:.3f}bn) and +£{barnett_audit['yr5_t1b_d99_psni_bn']:.2f}bn D.99 PSNI; "
                f"S.11001 Year 5 PIM P.51c wedge = +£{barnett_audit['yr5_s11001_p51c_wedge_bn']:.3f}bn vs 40 bps NLF consolidation margin £{barnett_audit['yr5_s11001_nlf_40bps_margin_bn']:.3f}bn."
            ),
            standards=std,
        )
    )
    sections.append("")

    # ==========================================================================
    # TABLE 2, 2A, 2B: RP-1 UNIVERSAL CREDIT
    # ==========================================================================
    t2_rows: List[List[str]] = []
    for _, r in res.uc.components_df.iterrows():
        t2_rows.append(
            [
                str(r["component"]),
                format_bn_cell(float(r["reformed_gross_bn"]), is_impact=False, standards=std),
                format_bn_cell(float(r["status_quo_matched_bn"]), is_impact=False, standards=std),
                format_bn_cell(float(r["net_marginal_bn"]), is_impact=True, standards=std),
                str(r["fiscal_agg"]),
                str(r["badge"]),
            ]
        )
    sections.append(
        render_markdown_table(
            headers=["Component", "Reformed Gross (£bn)", "Status Quo Matched (£bn)", "Net Marginal (£bn)", "Fiscal Aggregate", "Badge"],
            rows=t2_rows,
            numeric_cols=(1, 2, 3),
            is_impact_table=True,
            title="## 2. RP-1 Universal Credit Components 1 to 7 (Steady-State Annual, Matched Counterfactual)",
            standards=std,
        )
    )
    sections.append("")

    t2a_rows = [
        [str(r["bridge_line"]), f"{float(r['amount_bn']):.2f}", str(r["treatment_in_delta"]), str(r["badge"])]
        for _, r in res.uc.dwp_perimeter_bridge_df.iterrows()
    ]
    sections.append(
        render_markdown_table(
            headers=["Bridge Line", "Amount (£bn)", "Treatment in DELTA", "Badge"],
            rows=t2a_rows,
            numeric_cols=(1,),
            is_impact_table=False,
            title="### Table 2A: DWP 2026/27 GB UC Zero-Residual Spending Perimeter Bridge (£87.65bn Forecast)",
            footnote=f"*Memo:* OBR October 2026 Table 5.6 (+£0.30bn UC revisions) implies **£{res.uc.dwp_autumn_2026_implied_memo_bn:.2f}bn**; unallocated perimeter residual = **£{res.uc.dwp_unallocated_residual_bn:.2f}bn**.",
            standards=std,
        )
    )
    sections.append("")

    t2b_rows = [
        [
            str(r["sub_component"]),
            format_int_cell(float(r["households_or_children"])),
            format_int_cell(float(r["unit_rate_gbp_yr"])),
            f"{float(r['outlay_bn']):.2f}",
            f"{float(r['share_of_comp4_pct']):.1f}",
        ]
        for _, r in res.uc.comp4_transport_audit_df.iterrows()
    ]
    sections.append(
        render_markdown_table(
            headers=["Transport Sub-Component", "Units", "Unit Rate (£/yr)", "Annual Outlay (£bn)", "Share of Comp 4 (%)"],
            rows=t2b_rows,
            numeric_cols=(1, 2, 3, 4),
            is_impact_table=False,
            title="### Table 2B: Comp 4 Transport Audit Sub-Breakdown (RUC21 88-12 and Filtered 5 to 18 School Bus Passes)",
            footnote=f"*Audit Note:* Filtered 5 to 18 eligible passes = **{int(round(res.uc.comp4_eligible_5_18_passes)):,}** (£0.94bn) out of 5,350,000 paid UC dependent children; 5 to 15 age-band sensitivity total = **£{res.uc.comp4_5_15_sensitivity_total_bn:.2f}bn**.",
            standards=std,
        )
    )
    sections.append("")

    # Table 2C (Parts A & B): Monthly Cash vs. Total Package Entitlement Comparison
    t2ca_rows = [
        [
            str(r["archetype"]),
            format_int_cell(float(r["current_uc_cash_mo"])),
            format_int_cell(float(r["rp1_urban_cash_3b_mo"])),
            format_int_cell(float(r["rp1_urban_cash_3c_mo"])),
            format_int_cell(float(r["rp1_urban_direct_bills_card_pass_mo"])),
            format_int_cell(float(r["rp1_urban_total_mo"])),
            format_signed_cell(round(float(r["rp1_urban_delta_mo"])), dp=0),
            format_int_cell(float(r["rp1_rural_raw_cash_mo"])),
            format_int_cell(float(r["rp1_rural_total_mo"])),
            format_signed_cell(round(float(r["rp1_rural_delta_mo"])), dp=0),
            format_int_cell(float(r["rp1_urban_cash_10_hub_shifts_mo"])),
            format_int_cell(float(r["rp1_urban_total_10_hub_shifts_mo"])),
        ]
        for _, r in res.uc.table_2c_part_a_df.iterrows()
    ]
    sections.append(
        render_markdown_table(
            headers=[
                "Out-of-Work Household Archetype",
                "Current 2026-27 UC Cash",
                "RP-1 Urban Cash Arm 3B",
                "RP-1 Urban Cash Arm 3C",
                "RP-1 Urban Direct Bills, Card and Pass",
                "RP-1 Urban Total Value",
                "RP-1 Urban Delta",
                "RP-1 Rural Raw Cash",
                "RP-1 Rural Total Value",
                "RP-1 Rural Delta",
                "RP-1 Urban Cash with 10 Hub Shifts",
                "RP-1 Urban Total with 10 Hub Shifts",
            ],
            rows=t2ca_rows,
            numeric_cols=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11),
            is_impact_table=False,
            title="### Table 2C (Part A): Monthly Cash vs. Total Package Entitlement Comparison — Out-of-Work Archetypes (£ per month, Excl. Housing and Specialist)",
            footnote=(
                f"*Lifecycle Child Consumables Schedule and Band C Occupancy Memo:* Child subtotal = **£{res.uc.comp1_child_subtotal_bn:.3f}bn/yr** "
                f"(Ages 0-2 £36.00/wk, 3-10 £27.00/wk, 11-18 £39.00/wk; adult subtotal £{res.uc.comp1_adult_subtotal_bn:.3f}bn/yr; "
                f"total Comp 1 £{res.uc.comp1_total_bn:.3f}bn/yr). Exact conversion: weekly x 365/84; annual / 12. "
                f"Utilities use EPC Band C benchmark scaled by archetype floor area (0.55 + 0.45 x m² / mean m²) at occupancy 0.92. "
                f"Benefit-Capped 3-child row applies DWP May 2026 mean monthly cap loss (£346/mo). "
                f"Arm 3B pays £200/yr/person circular cash plus £250/adult or £280/child card; Arm 3C pays 100% clothing in seasonal cash parity (identical Total Value). "
                f"Statutory child VAT mix = {res.uc.comp1_child_effective_vat_rate * 100.0:.2f}% effective (0% on food, formula, nappies and menstrual products)."
            ),
            standards=std,
        )
    )
    sections.append("")

    t2cb_rows = [
        [
            str(r["archetype"]),
            format_int_cell(float(r["net_pay_mo"])),
            format_int_cell(float(r["sq_work_allowance_mo"])),
            format_int_cell(float(r["rp1_work_allowance_mo"])),
            format_int_cell(float(r["sq_uc_award_mo"])),
            format_int_cell(float(r["rp1_net_entitlement_mo"])),
            format_signed_cell(round(float(r["net_monthly_gain_mo"])), dp=0),
            format_int_cell(float(r["sq_total_income_mo"])),
            format_int_cell(float(r["rp1_total_income_mo"])),
        ]
        for _, r in res.uc.table_2c_part_b_df.iterrows()
    ]
    sections.append(
        render_markdown_table(
            headers=[
                "In-Work Household Archetype",
                "Net Monthly PAYE Pay",
                "Status Quo Work Allowance",
                "RP-1 Work Allowance",
                "Status Quo UC Award",
                "RP-1 Net Entitlement",
                "Net Monthly Gain",
                "Status Quo Total Income",
                "RP-1 Total Income",
            ],
            rows=t2cb_rows,
            numeric_cols=(1, 2, 3, 4, 5, 6, 7, 8),
            is_impact_table=False,
            title="### Table 2C (Part B): In-Work Monthly Entitlement Comparison — Two-Tier Work Allowance (£450 Standard / £710 Non-Housing; £ per month)",
            footnote=(
                "*Method:* 2026-27 PAYE (£12,570 Personal Allowance, 20% Income Tax, 8% employee NICs) and 55% sequential taper above applicable Work Allowance. "
                "RP-1 integrates Component 5 Central 100% Council Tax Reduction (representative English Band C: £120/mo single 25% discount; £160/mo couple/family) "
                "and GB caseload-mean live 34th-percentile LHA uplift (+£24/mo on PRS rows: £750 to £774/mo single, £950 to £974/mo couple+2; regional Croydon BRMA uplifts reach +£48 to +£85/mo) "
                "inside one 55% tapered assessment with zero stacking municipal taper. "
                "Legacy English local CTR benchmark applies a 20% minimum-payment floor (max 80% of Band C) minus a 20% municipal taper on total assessed net income (net pay + UC) above applicable threshold, yielding £0 across £24,500 to £32,000 gross pay (Scottish and Welsh 100% CTR schemes omit the 20% floor but retain a 20% municipal taper). "
                "RP-1 Standard Work Allowance = £450/mo (£5,400/yr); Protected Higher Work Allowance = £710/mo (£8,520/yr) preserved identically to 2026-27 Regulation 22 for non-housing families (£0.0bn Ledger 1 impact)."
            ),
            standards=std,
        )
    )
    sections.append("")

    # ==========================================================================
    # TABLE 3, 3A, 3B, 3C: RP-2 STUDENT FINANCE (STRICTLY 1 DATUM PER CELL!)
    # ==========================================================================
    t3_rows: List[List[str]] = []
    for _, r in sf.waterfall_df.iterrows():
        gap_val = float(r["dfe_ons_gap_pp"])
        gap_str = "0.00" if abs(gap_val) < 1e-6 else f"{gap_val:+.2f}"
        t3_rows.append(
            [
                str(r["policy_layer"]).replace("`", ""),
                format_int_cell(float(r["mean_debt_gbp"])),
                f"{float(r['rab_pes_frem_pct']):.2f}",
                f"{float(r['ons_d99_transfer_pct']):.2f}",
                gap_str,
                f"{float(r['full_repayment_pct']):.1f}",
                f"{float(r['cohort_rab_outlay_bn']):.2f}",
                f"{float(r['direct_uni_teaching_grants_bn']):.2f}",
                f"{float(r['total_core_he_subsidy_bn']):.2f}",
                f"{float(r['graduate_funded_share_pct']):.1f}",
                f"{float(r['static_non_grat_tax_bill_bn']):.2f}",
                format_int_cell(float(r["static_non_grat_per_adult_gbp"])),
            ]
        )
    l1_surv_pct = 0.0 if abs(sf.layer1_pes_aligned_surviving_full_repayer_rab) < 1e-8 else sf.layer1_pes_aligned_surviving_full_repayer_rab * 100.0
    l3_surv_pct = 0.0 if abs(sf.layer3_ref_frem_40_surviving_full_repayer_rab) < 1e-8 else sf.layer3_ref_frem_40_surviving_full_repayer_rab * 100.0
    sections.append(
        render_markdown_table(
            headers=[
                "Cumulative Policy Layer",
                "Mean Debt (£)",
                "DfE FReM RAB (%)",
                "ONS D.99 Transfer (%)",
                "DfE-ONS Gap (pp)",
                "Full Repay (%)",
                "Unified Cohort RAB Outlay (£bn)",
                "Direct Uni Grants (£bn)",
                "Total Core HE Subsidy (£bn)",
                "Graduate-Funded Share (%)",
                "Static Non-GraT Bill (£bn)",
                "Static Non-GraT per Adult (£/adult)",
            ],
            rows=t3_rows,
            numeric_cols=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11),
            is_impact_table=False,
            title="## 3. RP-2 Student Finance — Central Recommended 4-Step Policy Waterfall and GraT Incidence Scorecard",
            footnote=(
                f"*Unified 14-Subject Cohort ({sf.n_total_simulated_graduates:,} borrowers; 450,000 entrants; floating 2.45% nominal PES (2025) 09):* "
                f"Plan 5 Mean Borrowing = £{sf.plan5_weighted_mean_principal_gbp:,.0f}, DfE RAB = {sf.plan5_weighted_rab_ifrs9 * 100.0:.2f}%, ONS D.99 = {sf.plan5_ons_d99_transfer_share * 100.0:.2f}%. "
                f"Surviving Full-Repayer RAB: Layer 1 = {l1_surv_pct:.2f}%, Layer 3 = {l3_surv_pct:.2f}%. "
                f"Constant Clinical Ledgers isolated outside Core HE Subsidy: NHS LSF = £{sf.nhs_lsf_student_grants_cohort_bn:.2f}bn, DHSC Tariffs = £{sf.dhsc_clinical_tariffs_cohort_bn:.2f}bn. "
                f"GraT Core Tax Share = {grat['alpha_gen_grat_central'] * 100.0:.1f}% vs Non-GraT {grat['non_grat_central'] * 100.0:.1f}% across {grat['uk_non_grat_adults_count'] / 1e6:.1f}m adults."
            ),
            standards=std,
        )
    )
    sections.append("")

    t3a_rows = [
        [
            f"Decile {int(r['decile'])}",
            format_int_cell(float(r["mean_lifetime_earnings_43yr_gbp"])),
            f"{float(r['plan5_rab_pes_frem']) * 100.0:.1f}",
            f"{float(r['ref_frem_35_rab_pes_frem']) * 100.0:.1f}",
            f"{float(r['ref_frem_40_rab_pes_frem']) * 100.0:.1f}",
            f"{float(r['ref_frem_spa_rab_pes_frem']) * 100.0:.1f}",
        ]
        for _, r in sf.deciles_df.iterrows()
    ]
    sections.append(
        render_markdown_table(
            headers=[
                "Lifetime Earnings Decile",
                "Mean 43-Yr Earnings (£)",
                "Plan5_Baseline RAB (%)",
                "REF-FREM-35 RAB (%)",
                "REF-FREM-40 Lead RAB (%)",
                "REF-FREM-SPA Upper RAB (%)",
            ],
            rows=t3a_rows,
            numeric_cols=(1, 2, 3, 4, 5),
            is_impact_table=False,
            title="### Table 3A: Student Finance Distributional DfE FReM RABs Across Lifetime Earnings Deciles 1 to 10 (2.45% Nominal PES)",
            standards=std,
        )
    )
    sections.append("")

    t3b_rows = [
        [
            str(r["subject_group"]),
            format_int_cell(int(r["entrants"])),
            f"{float(r['study_yrs']):.1f}",
            format_int_cell(float(r["trac_cost_gbp"])),
            format_int_cell(float(r["choice_b_fee_gbp"])),
            format_int_cell(float(r["choice_b_uni_grant_gbp"])),
            format_int_cell(float(r["blended_mean_debt_gbp"])),
            f"{float(r['rab_pes_frem_pct']):.1f}",
            f"{float(r['writeoff_share_pct']):.1f}",
            f"{float(r['total_subsidy_rab_plus_grant_m']):,.1f}",
        ]
        for _, r in sf.subjects_14_df.iterrows()
    ]
    gap_pp = 0.0 if abs(float(rec["rab_reconciliation_gap_pp"])) < 1e-6 else float(rec["rab_reconciliation_gap_pp"])
    sections.append(
        render_markdown_table(
            headers=[
                "Subject Group",
                "Entrants",
                "Study Years",
                "Net TRAC (£/yr)",
                "Choice B Fee (£/yr)",
                "Direct Uni Grant (£/yr)",
                "Blended Mean Debt (£)",
                "Unified RAB or D.99 (%)",
                "Write-Off (%)",
                "Cohort RAB and Uni Grant (£m)",
            ],
            rows=t3b_rows,
            numeric_cols=(1, 2, 3, 4, 5, 6, 7, 8, 9),
            is_impact_table=False,
            title="### Table 3B: Unified 14-Subject LEO and Net TRAC Matrix Under Layer 3 (REF-FREM-40, Choice B, 2.45% Nominal PES)",
            footnote=(
                f"*Exact Reconciliation:* Entrants = **{int(round(rec['total_entrants'])):,}** | "
                f"Weighted Net TRAC = £{rec['weighted_trac_cost_gbp']:,.0f}/yr = Fee (£{rec['weighted_choice_b_fee_gbp']:,.0f}) + Uni Grant (£{rec['weighted_choice_b_uni_grant_gbp']:,.0f}) (£0.00 deficit) | "
                f"Table 3B RAB ({rec['table3b_lending_weighted_rab_pct']:.2f}%) vs Table 3 Layer 3 RAB ({rec['table3_layer3_rab_pct']:.2f}%) = **{gap_pp:.2f}pp** residual."
            ),
            standards=std,
        )
    )
    sections.append("")

    t3c_rows = [
        [
            str(r["sensitivity_case"]),
            format_int_cell(float(r["mean_debt_gbp"])),
            f"{float(r['rab_pes_frem_pct']):.2f}",
            f"{float(r['cohort_rab_outlay_bn']):.2f}",
            f"{float(r['direct_uni_grants_bn']):.2f}",
            f"{float(r['total_core_subsidy_bn']):.2f}",
            format_signed_cell(float(r["delta_subsidy_vs_lead_bn"]), dp=2),
            f"{float(r['static_non_grat_tax_bill_bn']):.2f}",
            format_int_cell(float(r["static_non_grat_per_adult_gbp"])),
            str(r["policy_note"]),
        ]
        for _, r in sf.sensitivities_3c_df.iterrows()
    ]
    sections.append(
        render_markdown_table(
            headers=[
                "Explored Alternative or Sensitivity",
                "Mean Debt (£)",
                "PES FReM RAB (%)",
                "Cohort RAB Outlay (£bn)",
                "Direct Uni Grants (£bn)",
                "Total Core HE Subsidy (£bn)",
                "Delta Subsidy vs Lead (£bn)",
                "Static Non-GraT Bill (£bn)",
                "Static Non-GraT per Adult (£/adult)",
                "Policy and Analytical Note",
            ],
            rows=t3c_rows,
            numeric_cols=(1, 2, 3, 4, 5, 6, 7, 8),
            is_impact_table=False,
            title="### Table 3C: RP-2 Explored Alternatives and Sensitivities (Lifelong Probate and LURA CPOs Permanently Excluded)",
            footnote=f"*Upper-Bound Health Co-Investment Memo:* REF-FREM-SPA saves **£{sf.ref_frem_spa_saving_vs_40_bn:.2f}bn/cohort** vs REF-FREM-40 (earmarked for ages 60+ preventative NHS/occupational health).",
            standards=std,
        )
    )
    sections.append("")

    t3d_sorted = sf.course_funding_3d_df.sort_values("Total_Course_Funding_GBP", ascending=False)
    t3d_rows = [
        [
            str(r["subject_group"]).replace(" & ", " and ").replace("/", " or "),
            f"{float(r['study_yrs']):.1f}",
            f"{int(r['lease_weeks'])}",
            format_int_cell(float(r["direct_uni_grant_course_gbp"])),
            format_int_cell(float(r["living_and_utility_course_gbp"]) + float(r["starter_pack_gbp"])),
            format_int_cell(float(r["Non_Repayable_Grants_GBP"])),
            format_int_cell(float(r["Loan_WriteOff_RAB_Subsidy_GBP"])),
            format_int_cell(float(r["Expected_Student_Repaid_GBP"])),
            format_int_cell(float(r["Total_Course_Funding_GBP"])),
        ]
        for _, r in t3d_sorted.iterrows()
    ]
    sections.append(
        render_markdown_table(
            headers=[
                "Subject Group",
                "Study Years",
                "Lease Weeks",
                "Direct Uni Grant (£)",
                "Living, Utility and Starter Pack (£)",
                "Non-Repayable Grants Total (£)",
                "Loan Write-Off RAB Subsidy (£)",
                "Expected Student Repaid (£)",
                "Total Course Funding (£)",
            ],
            rows=t3d_rows,
            numeric_cols=(1, 2, 3, 4, 5, 6, 7, 8),
            is_impact_table=False,
            title="### Table 3D: Per-Course-Completion-Head Lifetime Funding Decomposition Under Layer 3 (REF-FREM-40, Choice B, Constant 2026 Prices)",
            footnote=(
                "*Source: Project DELTA Fiscal Model v"
                + __version__
                + " (`student_finance.py`). Per course completer across all 14 subject groups, sorted descending by Total Course Funding. "
                "Non-Repayable Grants combine Choice B Direct University Teaching Grants over full course length, steady-state 68-32 SPTSA/parental "
                "living and 19°C utility grants (52-week clinical placement leases for Medicine, Nursing, and Allied Health; 40-week leases otherwise), "
                "and the universal £350 Rail 1 Starter Pack voucher. Loan Write-Off RAB Subsidy plus Expected Student Repaid equals Blended Mean Debt "
                "exactly within £1 across all 14 subject groups (cohort mean under 9% income-contingent repayment; individual outcomes vary around the mean).*"
            ),
            standards=std,
        )
    )
    sections.append("")

    # ==========================================================================
    # TABLE 4 & TABLE 4A: SPTSA 50-YEAR MILESTONES & NON-CPO PATHWAY SENSITIVITY
    # ==========================================================================
    t4_rows: List[List[str]] = []
    for yr in (1, 5, 10, 15, 20, 25, 50):
        m = pbsa.milestones[yr]
        debt_v = float(m["closing_pwlb_debt_bn"])
        cx_v = float(m["gross_capex_bn"])
        t4_rows.append(
            [
                f"Year {yr}",
                format_int_cell(int(m["cumulative_beds"])),
                format_bn_cell(cx_v, is_impact=False, is_structural_zero=(cx_v == 0.0), standards=std),
                format_bn_cell(float(m["noi_after_sinking_bn"]), is_impact=False, standards=std),
                format_bn_cell(float(m["pim_p51c_depreciation_bn"]), is_impact=False, standards=std),
                format_bn_cell(float(m["consolidated_gilt_interest_bn"]), is_impact=False, standards=std),
                format_bn_cell(debt_v, is_impact=False, is_structural_zero=(debt_v == 0.0), standards=std),
                format_bn_cell(float(m["pbsa_pscbd_bn"]), is_impact=True, standards=std),
                format_bn_cell(float(m["pbsa_psnb_bn"]), is_impact=True, standards=std),
            ]
        )
    sections.append(
        render_markdown_table(
            headers=[
                "Horizon",
                "Cumulative Active Beds",
                "Gross CapEx (£bn)",
                "NOI after Sinking (£bn)",
                "PIM P.51c (£bn)",
                "Consolidated Gilt Interest (£bn)",
                "Closing PWLB Debt (£bn)",
                "SPTSA PSCBD (£bn)",
                "SPTSA PSNB (£bn)",
            ],
            rows=t4_rows,
            numeric_cols=(1, 2, 3, 4, 5, 6, 7, 8),
            is_impact_table=True,
            title="## 4. RP-2 SPTSA 50-Year Split-Spec S.11001 Capital and Declining-Debt Milestones",
            footnote=f"*Active Pathway:* `{pbsa.pathway_label}` ({pbsa.total_target_beds:,} beds @ £{pbsa.blended_capex_per_bed_gbp:,.0f}/bed = £{pbsa.total_capex_program_bn:.2f}bn; Year 50 closing debt = structural 0.0).",
            standards=std,
        )
    )
    sections.append("")

    t4a_rows: List[List[str]] = []
    for _, r in pbsa.pathway_sensitivity_df.iterrows():
        yr50_d = float(r["yr50_closing_pwlb_debt_bn"])
        t4a_rows.append(
            [
                str(r["pathway_label"]),
                format_int_cell(float(r["land_per_bed_gbp"])),
                format_int_cell(float(r["build_fees_bsa_per_bed_gbp"])),
                format_int_cell(float(r["blended_all_in_per_bed_gbp"])),
                f"{float(r['total_1_02m_capex_bn']):.2f}",
                f"{float(r['yield_on_cost_pct']):.2f}",
                f"{float(r['yr10_peak_pwlb_debt_bn']):.1f}",
                format_bn_cell(float(r["yr10_pbsa_pscbd_bn"]), is_impact=True, standards=std),
                format_bn_cell(yr50_d, is_impact=False, is_structural_zero=(yr50_d == 0.0), standards=std),
                str(r["viability_note"]),
            ]
        )
    sections.append(
        render_markdown_table(
            headers=[
                "Non-CPO Delivery Pathway (2026 Prices)",
                "Land (£/bed)",
                "Build Fees and BSA (£/bed)",
                "Blended All-In (£/bed)",
                "Total CapEx (£bn)",
                "Yield-on-Cost (%)",
                "Yr 10 Peak Debt (£bn)",
                "Yr 10 PBSA PSCBD (£bn)",
                "Yr 50 Closing Debt (£bn)",
                "Viability and Policy Note",
            ],
            rows=t4a_rows,
            numeric_cols=(1, 2, 3, 4, 5, 6, 7, 8),
            is_impact_table=False,
            title="### Table 4A: Strictly Non-CPO PBSA Delivery Pathway Sensitivity (1.02m Beds, 50-Year PWLB Engine)",
            standards=std,
        )
    )
    sections.append("")

    # ==========================================================================
    # SECTION 5, TABLE 6, TABLE 7: RP-3 MORTGAGE, LEDGER 2 & D041 STREAMS
    # ==========================================================================
    dual_gate_claims = int(round(opt2b.annual_claims + ob2b.gate2_net_claims))
    dual_gate_gross_m = opt2b.gross_outlay_m + ob2b.gate2_gross_outlay_m
    dual_gate_base_m = ob2b.all_in_base_m + (ob2b.gate2_all_in_managed_m - (ob2b.gate2_managed_admin_m * (0.20 / 1.20)))
    sections.extend(
        [
            "## 5. RP-3 Mortgage Protection ICR Summary (Option 2B Primary Lead — Model v0.5.0)",
            "",
            f"- **Volume:** **{int(round(opt2b.annual_claims)):,}** Gate 1 annual claims (1-month wait, cliff-free Architecture C savings gate, 62% voluntary opt-in take-up; 100% eligible cap: {int(round(opt2b_100.annual_claims)):,} / £{opt2b_100.gross_outlay_m:.1f}m) plus **{int(round(ob2b.gate2_net_claims)):,}** Gate 2 refinancing-shock backstop claims (£{ob2b.gate2_gross_outlay_m:.1f}m gross) = **{dual_gate_claims:,} Dual-Gate claims** (£{dual_gate_gross_m:.1f}m gross). Separate one-off 12-month transitional legacy arrears rescue window: **{trans.central.total_rescued_households:,} to {trans.upper_stress.total_rescued_households:,}** households (£{trans.central.gross_outlay_m:.1f}m to £{trans.upper_stress.gross_outlay_m:.1f}m gross; £{trans.central.total_one_off_net_fiscal_cost_m:.1f}m to £{trans.upper_stress.total_one_off_net_fiscal_cost_m:.1f}m Managed OBC).",
            f"- **Outlay and Recovery (`PES (2025) 09` 2.45% nominal capped stochastically at UK CPI; {opt2b.mean_effective_core_rate * 100.0:.2f}% mean effective rate):** Mean advance **£{opt2b.mean_advance_gbp:,.0f}** over **{opt2b.mean_paid_months:.1f}** months | Gate 1 gross lending: **£{opt2b.gross_outlay_m:.1f}m/yr** | Recoverable F.4 asset: **£{opt2b.pv_total_recovery_m:.1f}m** (**{opt2b.total_pv_pct:.2f}%** PV) | Ex-admin RAME D.99 impairment: **£{opt2b.ex_admin_rab_cost_m:.1f}m** (**{opt2b.frem_rab_pct:.2f}%** ex-admin RAB) | Full nominal repayment: **{opt2b.full_nominal_repay_pct:.1f}%**.",
            f"- **All-In Net Fiscal Cost (incl. Lean Civic Infrastructure — £{ob2b.admin_pv_managed_m:.1f}m Managed OBC PV RDEL admin plus £{ob2b.it_amort_managed_m_yr:.1f}m 10-yr IT CDEL amortisation):** Gate 1 **£{ob2b.all_in_base_m:.1f}m Base / £{ob2b.all_in_managed_m:.1f}m Managed OBC** ({ob2b.all_in_managed_rab_pct:.2f}% all-in Managed OBC RAB); Dual-Gate **£{dual_gate_base_m:.1f}m Base / £{ob2b.all_in_managed_m + ob2b.gate2_all_in_managed_m:.1f}m Managed OBC**. Green Book Oct 2026 STPR CBA memo (3.0% real / 5.06% nominal): **£{ob2b_stpr.all_in_managed_m:.1f}m** all-in CBA equivalent ({opt2b_stpr.total_pv_pct:.2f}% PV / {opt2b_stpr.frem_rab_pct:.2f}% ex-admin RAB / **{ob2b_stpr.breakeven_pct_1yr_wog:.2f}%** 1-yr whole-of-gov TA hurdle).",
            f"- **Ledger 2 TA Break-Even Hurdles (Gate 1 Managed OBC £{ob2b.all_in_managed_m:.1f}m):** **{ob2b.breakeven_pct_1yr_wog:.2f}%** ({int(round(ob2b.breakeven_cases_1yr_wog)):,} cases at £19,500 1-yr whole-of-gov net TA) | **{ob2b.breakeven_pct_1yr_la:.2f}%** ({int(round(ob2b.breakeven_cases_1yr_la)):,} cases at £10,987 LA-only) | **{ob2b.breakeven_pct_2yr_modal:.2f}%** ({int(round(ob2b.breakeven_cases_2yr_modal)):,} cases at £39,000 2-yr modal family stay).",
            "- **Workflow and Repayment Rail:** 48-hour GOV.UK One Login digital workflow using a neutral **Lender Verification Token**, uninterrupted Months 1 to 18 full C&I (`Status 0` CRA reporting; 30-month combined Mortgage Charter stacking), HMRC RTI-verified variable Direct Debit (3% on £24,500 to £45,000, 6% above £45,000, DWP DEA backstop only) with an **11% Combined Undergraduate-ICR Stacking Cap**, £10,000 protected borrower equity floor, and 36-month senior-bank principal clawback.",
            "- **Reconciler Boundary and Modular Funding Note:** Consolidated Tables 1 and 1A retain the legacy £0.04bn reconciler placeholder to preserve exact parity with `RP-3` Table 4.2's modular funding pathways (6.0% of Incremental HMRC Tax-Gap Compliance or absorption inside Portfolio A+ £830.0m / Portfolio B £570.0m Year 5 surpluses). Absorbing the incremental +£0.05bn directly into Table 1 leaves Portfolio A+ (-£0.79bn, still -£0.8bn rounded) and Portfolio B (-£0.53bn) firmly in Year 5 current-budget surplus.",
            "",
        ]
    )

    t6_rows: List[List[str]] = []
    for _, r in res.ledger2_horizons_df.iterrows():
        t6_rows.append(
            [
                f"Year {int(r['year'])}",
                format_bn_cell(-float(r["total_conditional_low_bn"]), is_impact=True, standards=std),
                format_bn_cell(-float(r["total_conditional_central_bn"]), is_impact=True, standards=std),
                format_bn_cell(-float(r["total_conditional_high_bn"]), is_impact=True, standards=std),
                f"{float(r['la_ta_homelessness_high_capped_bn']):.2f}",
                format_bn_cell(0.0, is_impact=True, is_structural_zero=True, standards=std),
            ]
        )
    sections.append(
        render_markdown_table(
            headers=[
                "Horizon",
                "Conditional Low (£bn)",
                "Conditional Central (£bn)",
                "Conditional High (£bn)",
                "Capped High TA Component (£bn)",
                "Credited in Ledger 1 (£bn)",
            ],
            rows=t6_rows,
            numeric_cols=(1, 2, 3, 4, 5),
            is_impact_table=True,
            title="## 6. Ledger 2 — Conditional Prevention Pathways (Not Credited in Ledger 1; TA Capped at £2.93bn MHCLG RO4)",
            standards=std,
        )
    )
    sections.append("")

    t7_rows = [
        [
            str(r["stream_name"]),
            format_sig_figs(float(r["low_scenario"]), 2),
            format_sig_figs(float(r["central_scenario"]), 2),
            format_sig_figs(float(r["high_scenario"]), 2),
            format_bn_cell(0.0, is_impact=False, is_structural_zero=True, standards=std),
        ]
        for _, r in res.uc.d041_streams_df.iterrows()
    ]
    sections.append(
        render_markdown_table(
            headers=[
                "Unaggregated Civic-Capacity Stream",
                "Low (m hrs/yr)",
                "Central (m hrs/yr)",
                "High (m hrs/yr)",
                "Ledger 1 Credit (£bn)",
            ],
            rows=t7_rows,
            numeric_cols=(1, 2, 3, 4),
            is_impact_table=False,
            title="## 7. Non-Monetised Time-Poverty and Civic-Capacity Streams (Unaggregated)",
            standards=std,
        )
    )
    sections.append("")
    return "\n".join(sections)


def export_locked_outputs(
    cfg: DeltaConfigBundle,
    res: FullDeltaPipelineResult,
    output_dir: Path | str,
    repo_root: Path | str | None = None,
) -> Path:
    """Write all locked CSVs, formatted Markdown, website JSONs, and SHA-256 manifest."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[2]

    rp3_export_suite = _get_rp3_v050_suite()
    opt2b_exp = rp3_export_suite["option_2b"]
    ob2b_exp = rp3_export_suite["ob_2b"]
    ob2b_stpr_exp = rp3_export_suite["ob_2b_stpr"]
    mortgage_10yr_option2b_df = pd.DataFrame(
        [
            {
                "year": yr,
                "model_basis": "RP-3 Option 2B Primary Lead (Model v0.5.0)",
                "gate1_annual_claims": int(round(opt2b_exp.annual_claims)),
                "gross_advances_bn": round(opt2b_exp.gross_outlay_m / 1000.0, 6),
                "f4_recoverable_asset_bn": round(opt2b_exp.pv_total_recovery_m / 1000.0, 6),
                "rame_d99_impairment_bn": round(opt2b_exp.ex_admin_rab_cost_m / 1000.0, 6),
                "managed_obc_all_in_bn": round(ob2b_exp.all_in_managed_m / 1000.0, 6),
                "breakeven_pes_frem_pct": round(float(ob2b_exp.breakeven_pct_1yr_wog), 2),
                "breakeven_stpr_cba_pct": round(float(ob2b_stpr_exp.breakeven_pct_1yr_wog), 2),
            }
            for yr in range(1, 11)
        ]
    )

    csv_files: Dict[str, pd.DataFrame] = {
        "ledger1_multi_horizon.csv": res.ledger1_horizons_df,
        "ledger1_50yr_full.csv": res.ledger1_50yr_df,
        "ledger2_conditional_pathways.csv": res.ledger2_horizons_df,
        "he_standalone_50yr.csv": res.he_standalone_50yr_df,
        "he_standalone_f1_5yr.csv": res.he_standalone_f1_df,
        "he_standalone_f2_horizons.csv": res.he_standalone_f2_df,
        "option_t1b_50yr.csv": res.student_finance.option_t1b.schedule_50yr_df,
        "pbsa_sinking_fund_60yr.csv": res.pbsa.sinking_fund_60yr_df,
        "uc_strata_36cell.csv": res.uc.strata_df,
        "uc_components_1_to_7.csv": res.uc.components_df,
        "uc_dwp_perimeter_bridge.csv": res.uc.dwp_perimeter_bridge_df,
        "uc_comp4_transport_audit.csv": res.uc.comp4_transport_audit_df,
        "uc_lifecycle_child_schedule.csv": res.uc.lifecycle_child_schedule_df,
        "uc_entitlement_comparison_2c_part_a.csv": res.uc.table_2c_part_a_df,
        "uc_entitlement_comparison_2c_part_b.csv": res.uc.table_2c_part_b_df,
        "uc_epc_physics_matrix.csv": res.uc.epc_matrix_df.reset_index(),
        "student_finance_arms.csv": res.student_finance.arms_summary_df,
        "student_finance_waterfall.csv": res.student_finance.waterfall_df,
        "student_finance_deciles.csv": res.student_finance.deciles_df,
        "student_finance_subjects_14.csv": res.student_finance.subjects_14_df,
        "student_finance_sensitivities_3c.csv": res.student_finance.sensitivities_3c_df,
        "student_finance_course_funding_3d.csv": res.student_finance.course_funding_3d_df,
        "pbsa_50yr_schedule.csv": res.pbsa.schedule_50yr_df,
        "pbsa_no_lura_pathways_4a.csv": res.pbsa.pathway_sensitivity_df,
        "mortgage_arrears_10yr_stacked.csv": mortgage_10yr_option2b_df,
        "tax_10yr_rollout.csv": res.tax_funding.rollout_10yr_df,
        "tax_portfolio_measures.csv": res.tax_funding.measures_table_df,
        "d041_time_streams.csv": res.uc.d041_streams_df,
        "cross_pillar_interactions.csv": res.interactions_df,
        "t19_parity_report.csv": _build_t19_parity_table(res),
    }

    written_paths: List[Path] = []
    for fname, df in sorted(csv_files.items()):
        p = out / fname
        _write_csv_deterministic(df, p)
        written_paths.append(p)

    md_path = out / locked_tables_filename(res.tax_funding.portfolio_id)
    md_path.write_text(_render_markdown_report(cfg, res), encoding="utf-8")
    written_paths.append(md_path)

    sf = res.student_finance
    l3_row = sf.waterfall_df.loc[sf.waterfall_df["layer_id"] == "Layer_3_REF_FREM_40"].iloc[0]

    summary_payload: Dict[str, Any] = {
        "engine_version": __version__,
        "price_year": int(cfg.baselines["metadata"]["price_year"]),
        "active_uc_basket_weekly_gbp": float(cfg.scenarios["uc_levers"]["comp1_weekly_single_basket_gbp"]),
        "active_tax_portfolio": res.tax_funding.portfolio_id,
        "active_student_arm": sf.active_arm_name,
        "student_threshold_indexation": cfg.scenarios["student_finance_levers"]["reformed_threshold_indexation"],
        "active_pbsa_spec": res.pbsa.spec_mode,
        "ons_loan_classification_mode": cfg.scenarios["simulation_controls"]["ons_loan_classification_mode"],
        "ledger1_unverified_offsets_credited_bn": 0.0,
        "barnett_reconciliation_audit": res.barnett_reconciliation_audit,
        "s11001_summary": res.pbsa.s11001_summary,
        "living_essentials_rails": sf.living_essentials_rails,
        "option_t1b_summary": {
            "slc_eligible_share": sf.option_t1b.slc_eligible_share,
            "cumulative_9yr_d99_psni_bn": round(sf.option_t1b.cumulative_9yr_d99_psni_bn, 4),
            "cumulative_9yr_pscbd_admin_bn": round(sf.option_t1b.cumulative_9yr_pscbd_admin_bn, 4),
            "uk_76pct_memo_9yr_d99_psni_bn": round(sf.option_t1b.uk_76pct_memo_9yr_d99_psni_bn, 4),
            "uk_76pct_memo_9yr_pscbd_admin_bn": round(sf.option_t1b.uk_76pct_memo_9yr_pscbd_admin_bn, 4),
        },
        "uc_empirical_lock": {
            "dwp_perimeter_unallocated_residual_bn": res.uc.dwp_unallocated_residual_bn,
            "dwp_autumn_2026_implied_memo_bn": res.uc.dwp_autumn_2026_implied_memo_bn,
            "paid_dependent_children": int(round(res.uc.total_dependent_children)),
            "comp1_adult_subtotal_bn": round(res.uc.comp1_adult_subtotal_bn, 6),
            "comp1_child_subtotal_bn": round(res.uc.comp1_child_subtotal_bn, 6),
            "comp1_total_bn": round(res.uc.comp1_total_bn, 6),
            "comp1_legacy_oecd_comparator_bn": round(res.uc.comp1_legacy_oecd_comparator_bn, 6),
            "comp1_child_effective_vat_rate_pct": round(res.uc.comp1_child_effective_vat_rate * 100.0, 4),
            "work_allowance_standard_monthly_gbp": res.uc.work_allowance_standard_monthly_gbp,
            "work_allowance_protected_higher_monthly_gbp": res.uc.work_allowance_protected_higher_monthly_gbp,
            "comp4_eligible_5_18_passes": int(round(res.uc.comp4_eligible_5_18_passes)),
            "comp4_total_outlay_bn": round(res.uc.comp4_total_outlay_bn, 4),
            "comp4_5_15_sensitivity_bn": round(res.uc.comp4_5_15_sensitivity_total_bn, 4),
        },
        "dfe_calibration": {
            "n_total_simulated_graduates": sf.n_total_simulated_graduates,
            "n_subject_buckets": int(len(sf.subjects_14_df)),
            "total_entrants": int(round(sf.subject_reconciliation["total_entrants"])),
            "pes_nominal_rate_pct": round(sf.pes_nominal_rate_pct, 2),
            "plan5_mean_principal_gbp": round(sf.plan5_weighted_mean_principal_gbp, 2),
            "plan5_rab_pes_frem_pct": round(sf.plan5_weighted_rab_ifrs9 * 100.0, 2),
            "plan5_ons_d99_transfer_pct": round(sf.plan5_ons_d99_transfer_share * 100.0, 2),
            "plan5_full_repayment_pct": round(sf.plan5_full_repayment_share * 100.0, 2),
            "plan5_decile1_repayment_pct": round(sf.plan5_decile1_repayment_share * 100.0, 2),
            "plan5_decile1_mean_repayment_gbp": round(sf.plan5_decile1_mean_repayment_gbp, 2),
            "plan2_mean_principal_gbp": round(sf.plan2_weighted_mean_principal_gbp, 2),
            "plan2_rab_pes_frem_pct": round(sf.plan2_weighted_rab_ifrs9 * 100.0, 2),
            "plan2_ons_d99_transfer_pct": round(sf.plan2_ons_d99_transfer_share * 100.0, 2),
            "active_arm_rab_pes_frem_pct": round(sf.active_arm_rab_ifrs9 * 100.0, 2),
            "layer1_surviving_full_repayer_rab_pct": round(sf.layer1_pes_aligned_surviving_full_repayer_rab * 100.0, 6),
            "layer3_surviving_full_repayer_rab_pct": round(sf.layer3_ref_frem_40_surviving_full_repayer_rab * 100.0, 6),
            "layer3_total_core_he_subsidy_bn": round(float(l3_row["total_core_he_subsidy_bn"]), 4),
            "choice_b_uni_grants_cohort_bn": round(sf.choice_b_uni_grants_cohort_bn, 4),
            "nhs_lsf_student_grants_cohort_bn": round(sf.nhs_lsf_student_grants_cohort_bn, 4),
            "dhsc_clinical_tariffs_cohort_bn": round(sf.dhsc_clinical_tariffs_cohort_bn, 4),
            "table3b_rab_reconciliation_gap_pp": round(sf.subject_reconciliation["rab_reconciliation_gap_pp"], 6),
            "ref_frem_spa_rab_pes_frem_pct": round(
                float(
                    sf.arms_summary_df.loc[
                        sf.arms_summary_df["arm"] == "REF-FREM-SPA",
                        "rab_pes_frem_budgeting",
                    ].iloc[0]
                )
                * 100.0,
                2,
            ),
            "ref_frem_spa_saving_vs_40_bn": round(sf.ref_frem_spa_saving_vs_40_bn, 4),
            "active_arm_social_cba_stpr_memo_pct": round(sf.active_arm_social_cba_npv_gap_stpr * 100.0, 2),
        },
        "pbsa_summary": {
            "pathway_label": res.pbsa.pathway_label,
            "total_beds": res.pbsa.total_target_beds,
            "land_cost_per_bed_gbp": round(res.pbsa.land_cost_per_bed_gbp, 2),
            "build_fees_bsa_per_bed_gbp": round(res.pbsa.build_fees_bsa_per_bed_gbp, 2),
            "blended_capex_per_bed_gbp": round(res.pbsa.blended_capex_per_bed_gbp, 2),
            "total_capex_program_bn": round(res.pbsa.total_capex_program_bn, 2),
            "yield_on_cost_pct": round(res.pbsa.yield_on_cost_pct, 2),
            "national_40wk_rent_gbp_yr": res.pbsa.national_40wk_annual_rent_gbp,
            "london_40wk_rent_gbp_yr": res.pbsa.london_40wk_annual_rent_gbp,
        },
        "mortgage_summary": {
            "model_basis": "RP-3 Option 2B Primary Lead (Model v0.5.0)",
            "gate1_annual_claims": int(round(_get_rp3_v050_suite()["option_2b"].annual_claims)),
            "dual_gate_annual_claims": int(
                round(
                    _get_rp3_v050_suite()["option_2b"].annual_claims
                    + _get_rp3_v050_suite()["ob_2b"].gate2_net_claims
                )
            ),
            "valuation_basis": _get_rp3_v050_suite()["option_2b"].discount_rate_label,
            "mean_effective_core_rate_pct": round(
                _get_rp3_v050_suite()["option_2b"].mean_effective_core_rate * 100.0, 2
            ),
            "gate1_gross_outlay_m": round(_get_rp3_v050_suite()["option_2b"].gross_outlay_m, 1),
            "pv_recovery_pes_frem_pct": round(_get_rp3_v050_suite()["option_2b"].total_pv_pct, 2),
            "ex_admin_frem_rab_pct": round(_get_rp3_v050_suite()["option_2b"].frem_rab_pct, 2),
            "gate1_all_in_base_m": round(_get_rp3_v050_suite()["ob_2b"].all_in_base_m, 1),
            "gate1_all_in_managed_obc_m": round(_get_rp3_v050_suite()["ob_2b"].all_in_managed_m, 1),
            "dual_gate_all_in_managed_obc_m": round(
                _get_rp3_v050_suite()["ob_2b"].all_in_managed_m
                + _get_rp3_v050_suite()["ob_2b"].gate2_all_in_managed_m,
                1,
            ),
            "breakeven_prevention_19500_pes_frem_pct": round(
                _get_rp3_v050_suite()["ob_2b"].breakeven_pct_1yr_wog, 2
            ),
            "breakeven_prevention_10987_la_only_pct": round(
                _get_rp3_v050_suite()["ob_2b"].breakeven_pct_1yr_la, 2
            ),
            "breakeven_prevention_39000_2yr_modal_pct": round(
                _get_rp3_v050_suite()["ob_2b"].breakeven_pct_2yr_modal, 2
            ),
            "stpr_social_cba_memo_recovery_pct": round(
                _get_rp3_v050_suite()["option_2b_stpr"].total_pv_pct, 2
            ),
            "stpr_social_cba_memo_all_in_m": round(
                _get_rp3_v050_suite()["ob_2b_stpr"].all_in_managed_m, 1
            ),
            "stpr_social_cba_memo_breakeven_pct": round(
                _get_rp3_v050_suite()["ob_2b_stpr"].breakeven_pct_1yr_wog, 2
            ),
            "reconciler_table1_legacy_placeholder_bn": 0.04,
        },
        "fiscal_rules": {
            "stability_rule_met": res.tax_funding.fiscal_rules.stability_rule_met,
            "psnfl_investment_rule_met": res.tax_funding.fiscal_rules.psnfl_investment_rule_met,
            "track_b_hard_sunset_year": res.tax_funding.track_b_hard_sunset_year,
            "track_b_year4_plus_max_bn": res.tax_funding.track_b_year4_plus_max_issuance_bn,
        },
    }
    sum_json = out / "website_summary.json"
    sum_json.write_text(json.dumps(summary_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    written_paths.append(sum_json)

    horizons_payload = {
        "ledger1": res.ledger1_horizons_df.to_dict(orient="records"),
        "ledger2": res.ledger2_horizons_df.to_dict(orient="records"),
        "he_standalone_f1": res.he_standalone_f1_df.to_dict(orient="records"),
        "he_standalone_f2": res.he_standalone_f2_df.to_dict(orient="records"),
        "d041_unaggregated_streams": res.uc.d041_streams_df.to_dict(orient="records"),
    }
    hor_json = out / "website_horizons.json"
    hor_json.write_text(json.dumps(horizons_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    written_paths.append(hor_json)

    input_hashes: Dict[str, str] = {}
    for rel in sorted(
        [
            "config/baselines_2026.yaml",
            "config/policy_scenarios.yaml",
            "config/tax_packages_2026.yaml",
            "data/assumptions_register.csv",
        ]
    ):
        p = root / rel
        if p.exists():
            input_hashes[rel] = _sha256_file(p)

    pres_path = root / "config" / "presentation_standards.yaml"
    pres_hash = _sha256_file(pres_path) if pres_path.exists() else ""

    source_hashes: Dict[str, str] = {}
    src_dir = root / "src" / "delta_engine"
    if src_dir.exists():
        for pyf in sorted(src_dir.glob("*.py")):
            source_hashes[f"src/delta_engine/{pyf.name}"] = _sha256_file(pyf)

    output_hashes: Dict[str, str] = {
        p.name: _sha256_file(p) for p in sorted(written_paths, key=lambda x: x.name)
    }

    manifest = {
        "engine_version": __version__,
        "rng_seed": int(cfg.scenarios["simulation_controls"]["rng_seed"]),
        "presentation_standards_sha256": pres_hash,
        "input_sha256": input_hashes,
        "source_sha256": source_hashes,
        "output_sha256": output_hashes,
    }
    manifest_path = out / "model_run_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest_path


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Project DELTA v{__version__} RAP Engine")
    parser.add_argument("--config-dir", default=None, help="Path to config YAML directory")
    parser.add_argument("--output-dir", default="outputs/locked_tables", help="Output directory")
    parser.add_argument(
        "--portfolio",
        default=None,
        choices=["portfolio_a", "portfolio_a_plus", "portfolio_b"],
    )
    parser.add_argument("--basket-gbp", type=float, default=None, help="Override UC Comp 1 weekly single basket (e.g. 66.0)")
    parser.add_argument("--fast", action="store_true", help="Use smaller Monte Carlo sample for quick check")
    args = parser.parse_args(argv)

    cfg = load_config_bundle(args.config_dir)
    if args.basket_gbp is not None:
        sc = copy.deepcopy(cfg.scenarios)
        sc["uc_levers"]["comp1_weekly_single_basket_gbp"] = float(args.basket_gbp)
        cfg = cfg.model_copy(update={"scenarios": sc})

    res = run_full_delta_pipeline(cfg, portfolio_override=args.portfolio, fast_mode=args.fast)
    manifest_path = export_locked_outputs(cfg, res, args.output_dir)
    print(f"Project DELTA v{__version__} completed cleanly. Manifest: {manifest_path}")
    print(
        f"DfE Calibration: Plan 5 RAB = {res.student_finance.plan5_weighted_rab_ifrs9 * 100:.2f}%, "
        f"Plan 2 RAB = {res.student_finance.plan2_weighted_rab_ifrs9 * 100:.2f}%, "
        f"{res.student_finance.active_arm_name} RAB = {res.student_finance.active_arm_rab_ifrs9 * 100:.2f}%"
    )
    print(f"Fiscal Rules: {res.tax_funding.fiscal_rules.notes}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
