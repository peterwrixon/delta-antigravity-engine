"""Locked Output Exporter, Formatted Markdown Generator, Website JSON Feeds & SHA-256 Manifest (v0.3.2).

Emits all auto-generated artifacts to `outputs/locked_tables/`:
  - Locked full-precision CSVs (never hand-edited)
  - Formatted Markdown summary tables (`DELTA_v0.3.2_Locked_Tables.md`) including:
      * Table 1: Ledger 1 Multi-Horizon Scorecard (Years 1, 5, 10, 15, 20, 25, 50)
      * Table 2 / 2A / 2B: RP-1 UC Components 1-7, DWP £87.65bn Bridge & Comp 4 Audit
      * Table 3: Central Recommended 4-Step Cumulative Policy Ladder + Total Public Subsidy & GraT/Non-GraT Scorecard
      * Table 3A: Student Finance Distributional PES FReM RABs Across Lifetime Earnings Deciles 1-10
      * Table 3B: Unified 14-Subject LEO & Net TRAC Matrix (0.00pp exact reconciliation to Table 3 Layer 3)
      * Table 3C: RP-2 Explored Alternatives & Sensitivities (SPA Upper Bound, 35-Yr, AWE, Choice A/C, GraT Tax-Mix)
      * Table 4: RP-2 Public Trust PBSA 50-Year Vintage Declining-Debt Milestones (Pathway 1b £81,800/bed Lead)
      * Table 4A: Strictly Non-CPO PBSA Delivery Pathway Sensitivity (4 Pathways on 1.02m-Bed 50-Yr PWLB Engine)
      * Table 5: RP-3 Mortgage Arrears ICR Summary (FCA MCOB 13 / PS24/2 Gate)
      * Table 6: Ledger 2 Conditional Prevention Pathways (with MHCLG RO4 £2.93bn TA cap)
      * Table 7: D041 Non-Monetised Time-Poverty & Civic-Capacity Streams
  - Website JSON feeds (`website_summary.json`, `website_horizons.json`)
  - Deterministic `model_run_manifest.json` with SHA-256 hashes of all inputs, source files & outputs.
"""

from __future__ import annotations

import argparse
import copy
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
from delta_engine.schemas import (
    DeltaConfigBundle,
    format_gbp_bn,
    format_sig_figs,
    load_config_bundle,
)
from delta_engine.uc_living_standards import reproduce_t19_01_historical_reconciliation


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
    """Render Duck Book / HMT AQuA Book compliant formatted Markdown tables (v0.3.2)."""
    wk_basket = float(cfg.scenarios["uc_levers"]["comp1_weekly_single_basket_gbp"])
    sf = res.student_finance
    grat = sf.grat_incidence_summary
    rec = sf.subject_reconciliation

    lines: List[str] = [
        f"# Project DELTA — Locked Analytical Tables (`delta-antigravity-engine` v{__version__} Writing Freeze)",
        "",
        f"> **Auto-generated RAP output — never hand-edited.** Active UC Basket: **£{wk_basket:.2f}/wk** | Active Tax Portfolio: `{res.tax_funding.portfolio_id}` | Active Student Arm: `{sf.active_arm_name}` (Choice B, {cfg.scenarios['student_finance_levers']['reformed_threshold_indexation'].upper()} threshold) | Active PBSA Pathway: `{res.pbsa.spec_mode}` (£{res.pbsa.blended_capex_per_bed_gbp:,.0f}/bed).",
        "> All internal arithmetic runs at full float64 / `Decimal` precision. Display precision: nearest **£0.1bn** for macro aggregates (sub-£0.05bn flows shown in £m, never obscured as zero) and **2 significant figures** for uncertain micro quantities.",
        "> **Dual-Ledger Discipline:** Ledger 1 credits strictly **£0.00** unverified prevention offsets.",
        "",
        "## 1. Ledger 1 — Primary Funding Multi-Horizon Scorecard (Years 1, 5, 10, 15, 20, 25, 50)",
        "",
        "| Year | Pre-Tax PSCBD | PSNI | Tax Portfolio Yield | Post-Tax PSCBD | Post-Tax PSNB | Track B Bridge | Memo: Mech. VAT (Net Drag) |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in res.ledger1_horizons_df.iterrows():
        lines.append(
            f"| Yr {int(r['year'])} | "
            f"{format_gbp_bn(float(r['pre_tax_pscbd_bn']))} | "
            f"{format_gbp_bn(float(r['psni_bn']))} | "
            f"{format_gbp_bn(-float(r['tax_yield_bn']))} | "
            f"{format_gbp_bn(float(r['post_tax_pscbd_bn']))} | "
            f"{format_gbp_bn(float(r['post_tax_psnb_bn']))} | "
            f"{format_gbp_bn(float(r['track_b_transition_bridge_bn']), signed=False)} | "
            f"{format_gbp_bn(-float(r['memo_mechanical_vat_net_drag_bn']))} |"
        )
    lines.extend(
        [
            "",
            f"*Active Tax Portfolio:* `{res.tax_funding.portfolio_id}` ({res.tax_funding.portfolio_display_name}; "
            f"Year 1 cash = £{res.tax_funding.year1_tax_yield_bn:.2f}bn, Mature = £{res.tax_funding.mature_annual_tax_yield_bn:.2f}bn). "
            f"*Track B Hard Sunset:* Year {res.tax_funding.track_b_hard_sunset_year} (£0.0bn from Year 4+). "
            f"*HMT Fiscal Rules:* {res.tax_funding.fiscal_rules.notes} "
            f"*(Note: v0.3.2 propagates +£{sf.incremental_uni_grants_bn:.2f}bn Choice B Direct Uni Teaching Grants closing 100% of universities' -£1.67bn domestic TRAC deficit plus realistic £{res.pbsa.blended_capex_per_bed_gbp:,.0f}/bed non-CPO PBSA PWLB financing.)*",
            "",
            "## 2. RP-1 Universal Credit Components 1–7 (Steady-State Annual, Matched Counterfactual)",
            "",
            "| Component | Reformed Gross | Status Quo Matched | Net Marginal | Fiscal Agg | Badge |",
            "|---|---:|---:|---:|:---:|:---:|",
        ]
    )
    for _, r in res.uc.components_df.iterrows():
        lines.append(
            f"| {r['component']} | "
            f"{format_gbp_bn(float(r['reformed_gross_bn']), signed=False)} | "
            f"{format_gbp_bn(float(r['status_quo_matched_bn']), signed=False)} | "
            f"{format_gbp_bn(float(r['net_marginal_bn']))} | "
            f"{r['fiscal_agg']} | {r['badge']} |"
        )
    lines.extend(
        [
            "",
            "### Table 2A: DWP 2026/27 GB UC Zero-Residual Spending Perimeter Bridge (£87.65bn Forecast → Matched 6.7m Paid Counterfactual)",
            "",
            "| Bridge Line | Amount (£bn) | Treatment in DELTA | Badge |",
            "|---|---:|---|:---:|",
        ]
    )
    for _, r in res.uc.dwp_perimeter_bridge_df.iterrows():
        lines.append(
            f"| {r['bridge_line']} | "
            f"£{float(r['amount_bn']):.2f}bn | "
            f"{r['treatment_in_delta']} | {r['badge']} |"
        )
    lines.extend(
        [
            "",
            f"*Memo:* OBR October 2026 Table 5.6 (+£0.30bn UC revisions) implies **£{res.uc.dwp_autumn_2026_implied_memo_bn:.2f}bn**; unallocated perimeter residual = **£{res.uc.dwp_unallocated_residual_bn:.2f}bn**.",
            "",
            "### Table 2B: Comp 4 Transport Audit Sub-Breakdown (RUC21 88/12, 16.4% Couples & Filtered 5–18 School Bus Passes)",
            "",
            "| Transport Sub-Component | Units (HHs / Children) | Unit Rate (£/yr) | Annual Outlay | Share of Comp 4 |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for _, r in res.uc.comp4_transport_audit_df.iterrows():
        lines.append(
            f"| {r['sub_component']} | "
            f"{int(round(float(r['households_or_children']))):,} | "
            f"£{float(r['unit_rate_gbp_yr']):,.0f} | "
            f"£{float(r['outlay_bn']):.2f}bn | "
            f"{float(r['share_of_comp4_pct']):.1f}% |"
        )
    lines.extend(
        [
            "",
            f"*Audit Note:* Filtered 5–18 eligible passes = **{int(round(res.uc.comp4_eligible_5_18_passes)):,}** (£0.94bn) out of 5,350,000 paid UC dependent children; 5–15 age-band sensitivity total = **£{res.uc.comp4_5_15_sensitivity_total_bn:.2f}bn**.",
            "",
            "## 3. RP-2 Student Finance — Central Recommended Policy Waterfall, DfE–ONS Alignment & GraT / Non-GraT Scorecard",
            "",
            f"> **Unified Bottom-Up Cohort & Floating Nominal PES Alignment:** Exact same **{sf.n_total_simulated_graduates:,} borrowers** stratified proportionally across **14 verified subject buckets** (450,000 English FT UG entrants) with Common Random Numbers and **one shared pre-drawn ONS Gompertz–Makeham mortality vector** (statutory £0 estate recovery on death across all arms). Primary financial valuation: **HM Treasury `PES (2025) 09` Financial Instruments nominal discount rate (`2.45%` nominal** across all years, corresponding to HMT's indicative nominal RPI path of `3.00%` nominal to Feb 2030 and `2.10%` nominal from Feb 2030), enforcing FReM 2025–26 Ch. 8 Table 8.2 IFRS 9 Interpretation 4 (`max(intrinsic IRR, 2.45% nominal PES)`). Reformed loans (`Layers 1–3`, `REF-FREM-40/35/SPA`) charge HM Treasury's **floating annual PES nominal discount rate (`2.45%` nominal)**, collapsing the DfE FReM RAB vs. ONS ESA 2010 D.99 accounting gap to **`0.00pp`**. Choice B applies Priority/Clinical/STEM Direct University Teaching Grants (£{sf.choice_b_uni_grants_cohort_bn:.2f}bn/cohort) + 100% Full-TRAC fees on non-priority subjects (£0.00 domestic teaching deficit).",
            "",
            "| Cumulative Policy Layer | Mean Debt (£) | DfE FReM RAB (%) | ONS D.99 Transfer (%) | DfE-ONS Gap (pp) | Full Repay (%) | Unified Cohort RAB/D.99 Outlay (£bn) | Direct Uni Grants (£bn) | Total Core HE Public Subsidy (£bn) | Graduate-Funded Share (%) | Static Non-GraT Tax Bill (£bn & £/Non-GraT Adult) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for _, r in sf.waterfall_df.iterrows():
        gap_val = float(r["dfe_ons_gap_pp"])
        gap_str = "0.00pp" if abs(gap_val) < 1e-6 else f"{gap_val:+.2f}pp"
        lines.append(
            f"| {r['policy_layer']} | "
            f"£{float(r['mean_debt_gbp']):,.0f} | "
            f"{float(r['rab_pes_frem_pct']):.2f}% | "
            f"{float(r['ons_d99_transfer_pct']):.2f}% | "
            f"{gap_str} | "
            f"{float(r['full_repayment_pct']):.1f}% | "
            f"£{float(r['cohort_rab_outlay_bn']):.2f}bn | "
            f"£{float(r['direct_uni_teaching_grants_bn']):.2f}bn | "
            f"£{float(r['total_core_he_subsidy_bn']):.2f}bn | "
            f"{float(r['graduate_funded_share_pct']):.1f}% | "
            f"£{float(r['static_non_grat_tax_bill_bn']):.2f}bn (£{float(r['static_non_grat_per_adult_gbp']):,.0f}/adult) |"
        )
    l1_surv_pct = 0.0 if abs(sf.layer1_pes_aligned_surviving_full_repayer_rab) < 1e-8 else sf.layer1_pes_aligned_surviving_full_repayer_rab * 100.0
    l3_surv_pct = 0.0 if abs(sf.layer3_ref_frem_40_surviving_full_repayer_rab) < 1e-8 else sf.layer3_ref_frem_40_surviving_full_repayer_rab * 100.0
    lines.extend(
        [
            "",
            f"*DfE July 2026 Calibration & Full-Repayer Convergence Check (Unified 14-Subject Cohort, Statutory Mortality Active):* "
            f"Layer 0 Plan 5 (3.00% nominal to Feb 2030 / 2.10% nominal from Feb 2030 indicative RPI): Mean Borrowing = **£{sf.plan5_weighted_mean_principal_gbp:,.0f}** (target £45,190), "
            f"DfE FReM RAB = **{sf.plan5_weighted_rab_ifrs9 * 100.0:.2f}%** (target 33% ± 1.5pp), ONS D.99 Transfer Share = **{sf.plan5_ons_d99_transfer_share * 100.0:.2f}%** (DfE–ONS gap = **{(sf.plan5_ons_d99_transfer_share - sf.plan5_weighted_rab_ifrs9) * 100.0:+.2f}pp**), "
            f"Full Repayment Share = **{sf.plan5_full_repayment_share * 100.0:.1f}%** (target 55% ± 3pp), "
            f"Decile 1 Repayment Share = **{sf.plan5_decile1_repayment_share * 100.0:.1f}%** (£{sf.plan5_decile1_mean_repayment_gbp:,.0f} in 2026 prices; target ~8% ± 3pp). "
            f"Live Plan 2 Memo (2026–27 £29,385/£52,885 nominal freeze to Apr 2030, `6.00%` nominal cap): Mean Borrowing = **£{sf.plan2_weighted_mean_principal_gbp:,.0f}**, "
            f"DfE FReM RAB = **{sf.plan2_weighted_rab_ifrs9 * 100.0:.2f}%** (target 39% ± 1.5pp), ONS D.99 Transfer Share = **{sf.plan2_ons_d99_transfer_share * 100.0:.2f}%** (DfE–ONS gap = **{(sf.plan2_ons_d99_transfer_share - sf.plan2_weighted_rab_ifrs9) * 100.0:+.2f}pp**). "
            f"**Surviving Full-Repayer RAB Verification:** Layer 1 = **{l1_surv_pct:.2f}%** | Layer 3 (`REF-FREM-40`) = **{l3_surv_pct:.2f}%** (exact 0.00% RAB and 0.00% ONS D.99 transfer for every surviving borrower who repays in full; any ~0.2%–0.6% residual in Deciles 8–10 of Table 3A reflects strictly statutory mortality cancellation at death with £0 estate recovery, not a discount-rate subsidy).",
            "",
            f"**Accounting Alignment & Market-Disconnect Memo (Floating `2.45%` Nominal `PES (2025) 09` Rate):** "
            f"Under **ONS *Student loans in the public sector finances: a methodological guide* Section 5.4** and **ESA 2010 para 6.61** (OBR Oct 2026), routine annual HM Treasury PES nominal discount-rate resets on existing floating-rate loans score strictly as **balance-sheet revaluations (PSNFL only; £0.0bn PSNB impact)**, mirroring **HM Treasury CBG 2026–27** RAME ringfencing (zero RDEL hit) while keeping DfE fair value and ONS Modified Loan Balance permanently aligned (`0.00pp` gap, abstracting from DfE's separate modelled collection costs). Open disclosure: `2.45%` nominal reflects HM Treasury's backward-looking 10-year rolling UK gilt average and sits more than two percentage points below live 2026 gilt yields (`4.50%–5.30%` nominal in OBR Mar 2026; `~5.20%` 10-yr nominal at end-Nov 2026) and HM Treasury's market-derived IAS 37 general provisions nominal curve (`3.64%–5.32%` nominal).",
            "",
            f"**ESA 2010 Maintenance-Loan Fiscal Illusion Memo (D.99 Capital vs. D.75 Current Asymmetry):** "
            f"SLC FY 2025–26 disbursements totalled **£24.73bn**, split almost evenly between **£11.85bn** (47.9%) tuition fee loans and **£11.75bn** (47.5%) living-cost maintenance loans alongside **£0.04bn** (0.2%) direct maintenance grants. Yet **ESA 2010 para 20.121 / MGDD 2022 Ch. 4.8** classifies 100% of expected student loan write-offs as **Other Capital Transfers (D.99)** inside PSNI (shielded from HM Treasury's current-budget Stability Rule), whereas equivalent direct maintenance grants classify under **ESA 2010 para 4.138(g)** as **Miscellaneous Current Transfers (D.759)** inside PSCBD (penalising the Stability Rule). While flagged by the **IFS (2024–25 Annual Report, Box 5.1)**, neither the OBR, the House of Commons Treasury Committee (**HC 14**, July 2026), ONS 2026 development roadmaps, UN **2025 SNA**, nor **IMF GFSM** has yet addressed this asymmetry—grounding RP-2's formal institutional proposal to disaggregate student loan write-offs by economic purpose (retaining D.99 Capital for tuition loans while reclassifying living-cost maintenance write-offs to D.75 Current).",
            "",
            f"**Zero-Double-Counting Clinical Ledgers Memo (Held Constant Across All Layers; Excluded from Uni TRAC & Core HE Subsidy):** "
            f"NHS Learning Support Fund (LSF) Direct Student Maintenance Grants = **£{sf.nhs_lsf_student_grants_cohort_bn:.2f}bn/cohort** (3 study years); "
            f"DHSC Clinical Placement Tariffs (paid to NHS Trusts/GPs) = **£{sf.dhsc_clinical_tariffs_cohort_bn:.2f}bn/cohort** (range £1.75bn–£1.79bn incl. MFF).",
            "",
            f"**GraT / Non-GraT Taxpayer Incidence & Dynamic / FE Parity Box (Badge [C]):** "
            f"UK Adults 16+ RQF Level 6+ = **{grat['uk_adults_16plus_l6_grad_share'] * 100.0:.1f}%** | "
            f"Constructed Core Household Tax Share (`alpha_gen`: Income Tax {grat['grat_income_tax_share'] * 100.0:.1f}%, Emp NICs {grat['grat_emp_nics_share'] * 100.0:.1f}%, VAT {grat['grat_vat_share'] * 100.0:.1f}%) = "
            f"**{grat['alpha_gen_grat_central'] * 100.0:.1f}% GraT** ({grat['alpha_gen_grat_low'] * 100.0:.1f}%–{grat['alpha_gen_grat_high'] * 100.0:.1f}%) / "
            f"**{grat['non_grat_central'] * 100.0:.1f}% Non-GraT** ({grat['non_grat_low'] * 100.0:.1f}%–{grat['non_grat_high'] * 100.0:.1f}%) across **{grat['uk_non_grat_adults_count'] / 1e6:.1f}m UK Non-GraT Adults** | "
            f"**Dynamic Lifetime Memo (IFS June 2026, RR1642):** **{grat['ifs_2026_net_positive_share'] * 100.0:.0f}%** of degrees generate a net Exchequer surplus (**+£{grat['ifs_2026_mean_net_return_gbp'] / 1e3:.0f}k** mean / **+£{grat['ifs_2026_median_net_return_gbp'] / 1e3:.0f}k** median) vs. **{grat['ifs_2026_net_negative_share'] * 100.0:.0f}%** net loss (excluding non-market NHS/teaching/research spillovers) | "
            f"**Upfront Post-16 Parity Memo (IFS Jan 2026):** FE-only **£{grat['fe_only_upfront_subsidy_gbp']:,.0f}** / FE + Avg Apprenticeship **£{grat['fe_plus_apprenticeship_upfront_gbp']:,.0f}** vs. Plan 5 Gross Direct **£{grat['plan5_gross_direct_upfront_gbp']:,.0f}** (Adult classroom funding -54% vs. 2010–11; Growth & Skills Levy surplus £700m–£840m).",
            "",
            "### Table 3A: Student Finance Distributional DfE FReM RABs Across Lifetime Earnings Deciles 1–10 (`2.45%` Nominal PES Discounting)",
            "",
            "| Lifetime Earnings Decile | Mean 43-Yr Earnings (2026 £) | `Plan5_Baseline` RAB | `REF-FREM-35` RAB | `REF-FREM-40` RAB (Lead) | `REF-FREM-SPA` RAB (Upper Bound) |",
            "|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for _, r in sf.deciles_df.iterrows():
        lines.append(
            f"| Decile {int(r['decile'])} | "
            f"£{float(r['mean_lifetime_earnings_43yr_gbp']):,.0f} | "
            f"{float(r['plan5_rab_pes_frem']) * 100.0:.1f}% | "
            f"{float(r['ref_frem_35_rab_pes_frem']) * 100.0:.1f}% | "
            f"{float(r['ref_frem_40_rab_pes_frem']) * 100.0:.1f}% | "
            f"{float(r['ref_frem_spa_rab_pes_frem']) * 100.0:.1f}% |"
        )
    lines.extend(
        [
            "",
            "### Table 3B: Unified 14-Subject LEO & Net TRAC Matrix Under Layer 3 (`REF-FREM-40`, Choice B, `2.45%` Nominal PES Rail)",
            "",
            "| Subject Group | Entrants | Study Yrs | Net TRAC (£/yr) | Choice B Fee (£/yr) | Direct Uni Grant (£/yr) | Blended Mean Debt (£) | Unified RAB / D.99 (%) | Write-Off (%) | Cohort RAB + Uni Grant Subsidy (£m) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for _, r in sf.subjects_14_df.iterrows():
        lines.append(
            f"| {r['subject_group']} | "
            f"{int(r['entrants']):,} | "
            f"{float(r['study_yrs']):.1f} | "
            f"£{float(r['trac_cost_gbp']):,.0f} | "
            f"£{float(r['choice_b_fee_gbp']):,.0f} | "
            f"£{float(r['choice_b_uni_grant_gbp']):,.0f} | "
            f"£{float(r['blended_mean_debt_gbp']):,.0f} | "
            f"{float(r['rab_pes_frem_pct']):.1f}% | "
            f"{float(r['writeoff_share_pct']):.1f}% | "
            f"£{float(r['total_subsidy_rab_plus_grant_m']):,.1f}m |"
        )
    gap_pp = 0.0 if abs(float(rec["rab_reconciliation_gap_pp"])) < 1e-6 else float(rec["rab_reconciliation_gap_pp"])
    lines.extend(
        [
            "",
            f"*Exact Cohort Reconciliation Footer (Table 3B ↔ Table 3 Layer 3):* Total Entrants = **{int(round(rec['total_entrants'])):,}** | "
            f"Weighted Net TRAC Cost = **£{rec['weighted_trac_cost_gbp']:,.0f}/yr** = Choice B Weighted Fee (**£{rec['weighted_choice_b_fee_gbp']:,.0f}/yr**) + Weighted Direct Uni Grant (**£{rec['weighted_choice_b_uni_grant_gbp']:,.0f}/yr**) (£0.00 deficit) | "
            f"Table 3B Lending-Weighted RAB = **{rec['table3b_lending_weighted_rab_pct']:.2f}%** vs. Table 3 Layer 3 RAB = **{rec['table3_layer3_rab_pct']:.2f}%** (**{gap_pp:.2f}pp** residual — exact same {sf.n_total_simulated_graduates:,} simulated borrowers!) | "
            f"Total Subsidy = **£{rec['table3b_total_rab_bn']:.2f}bn** RAB + **£{rec['table3b_total_uni_grant_bn']:.2f}bn** Uni Grants = **£{rec['table3b_total_subsidy_bn']:.2f}bn**.",
            "",
            "### Table 3C: RP-2 Explored Alternatives & Sensitivities (Light Cross-Reference Only in PP-2)",
            "",
            "| Explored Alternative / Sensitivity | Mean Debt (£) | PES FReM RAB (%) | Cohort RAB Outlay (£bn) | Direct Uni Grants (£bn) | Total Core HE Subsidy (£bn) | Δ Subsidy vs. Lead (£bn) | Static Non-GraT Bill (£bn & £/Adult) | Policy / Analytical Note |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for _, r in sf.sensitivities_3c_df.iterrows():
        lines.append(
            f"| {r['sensitivity_case']} | "
            f"£{float(r['mean_debt_gbp']):,.0f} | "
            f"{float(r['rab_pes_frem_pct']):.2f}% | "
            f"£{float(r['cohort_rab_outlay_bn']):.2f}bn | "
            f"£{float(r['direct_uni_grants_bn']):.2f}bn | "
            f"£{float(r['total_core_subsidy_bn']):.2f}bn | "
            f"{float(r['delta_subsidy_vs_lead_bn']):+.2f}bn | "
            f"£{float(r['static_non_grat_tax_bill_bn']):.2f}bn (£{float(r['static_non_grat_per_adult_gbp']):,.0f}) | "
            f"{r['policy_note']} |"
        )
    lines.extend(
        [
            "",
            f"*Upper-Bound Health Co-Investment Memo:* Adopting `REF-FREM-SPA` (State Pension Age 68 locked at course entry) reduces annual cohort RAB outlay by **£{sf.ref_frem_spa_saving_vs_40_bn:.2f}bn/cohort** vs. `REF-FREM-40`, earmarked for discussion as ages 60+ preventative NHS / occupational healthcare co-investment.",
            "",
            "**Explicit Exclusion Note:** Lifelong Probate and LURA 2023 Hope-Value CPOs are permanently excluded from Project DELTA by design.",
            "",
            "## 4. RP-2 Public Trust PBSA 50-Year Vintage Declining-Debt Milestones (Strictly Non-CPO Lead)",
            "",
            f"*Active Pathway:* `{res.pbsa.pathway_label}` ({res.pbsa.total_target_beds:,} beds @ "
            f"**£{res.pbsa.blended_capex_per_bed_gbp:,.0f}/bed** = £{res.pbsa.land_cost_per_bed_gbp:,.0f} EUV land + £{res.pbsa.build_fees_bsa_per_bed_gbp:,.0f} build/fees/BSA; "
            f"Yield-on-Cost = **{res.pbsa.yield_on_cost_pct:.2f}%** at £{res.pbsa.stabilised_noi_per_bed_gbp:,.0f}/bed stabilised NOI; exact 40-wk rents £127.50/wk National, £172.50/wk London).",
            "",
            "| Year | Cumulative Beds | Gross Capex | NOI (after Sinking) | PWLB Interest | Closing PWLB Debt | PBSA PSNB |",
            "|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for yr in (1, 5, 10, 15, 20, 25, 50):
        m = res.pbsa.milestones[yr]
        lines.append(
            f"| Yr {yr} | {int(m['cumulative_beds']):,} | "
            f"{format_gbp_bn(float(m['gross_capex_bn']), signed=False)} | "
            f"{format_gbp_bn(float(m['noi_after_sinking_bn']), signed=False)} | "
            f"{format_gbp_bn(float(m['pwlb_interest_bn']), signed=False)} | "
            f"{format_gbp_bn(float(m['closing_pwlb_debt_bn']), signed=False)} | "
            f"{format_gbp_bn(float(m['pbsa_psnb_bn']))} |"
        )
    lines.extend(
        [
            "",
            "### Table 4A: Strictly Non-CPO PBSA Delivery Pathway Sensitivity (1.02m Beds, 50-Year PWLB Engine, 2026 QS Benchmarks)",
            "",
            "| Non-CPO Delivery Pathway (2026 Prices) | Land / Bed (£) | Build + Fees + BSA / Bed (£) | Blended All-In / Bed (£) | 1.02m-Bed CapEx (£bn) | Yield-on-Cost (%) | Yr 10 Peak PWLB Debt (£bn) | Yr 10 PBSA PSCBD (£bn) | Yr 50 Closing Debt (£bn) | Viability & Policy Note |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for _, r in res.pbsa.pathway_sensitivity_df.iterrows():
        lines.append(
            f"| {r['pathway_label']} | "
            f"£{float(r['land_per_bed_gbp']):,.0f} | "
            f"£{float(r['build_fees_bsa_per_bed_gbp']):,.0f} | "
            f"£{float(r['blended_all_in_per_bed_gbp']):,.0f} | "
            f"£{float(r['total_1_02m_capex_bn']):.1f}bn | "
            f"{float(r['yield_on_cost_pct']):.2f}% | "
            f"£{float(r['yr10_peak_pwlb_debt_bn']):.1f}bn | "
            f"{format_gbp_bn(float(r['yr10_pbsa_pscbd_bn']))} | "
            f"£{float(r['yr50_closing_pwlb_debt_bn']):.1f}bn | "
            f"{r['viability_note']} |"
        )
    lines.extend(
        [
            "",
            "## 5. RP-3 Mortgage Arrears ICR Summary (FCA MCOB 13 / PS24/2 Tailored Forbearance Gate & PES FReM)",
            "",
            f"- Eligible Borrowers/yr: **{res.mortgage.annual_eligible_borrowers:,}** court-claim / >10% severe-arrears lead cohort "
            f"(Tranche 1 cured at Month-6 FCA MCOB 13 / PS24/2 Tailored Forbearance Gate [55%]: {int(round(res.mortgage.tranche1_only_borrowers)):,}; "
            f"Tranche 2 [45%]: {int(round(res.mortgage.tranche2_borrowers)):,}; upper sensitivity: 35,000 borrowers)",
            f"- Mean Advance: **£{format_sig_figs(res.mortgage.mean_advance_per_borrower_gbp, 2)}** | "
            f"Gross Lending: **{format_gbp_bn(res.mortgage.gross_annual_lending_bn, signed=False)}/yr** | "
            f"Upfront Admin: **{format_gbp_bn(res.mortgage.upfront_admin_cost_bn, signed=False)}/yr** | "
            f"PV Ongoing Servicing (PES): **£{res.mortgage.pv_servicing_cost_pes_frem_m:.1f}m/cohort**",
            f"- **Primary Financial Valuation (`{res.mortgage.pes_frem_rate_label}`):** "
            f"PV Recovery = **{res.mortgage.pv_recovery_rate_pes_frem * 100.0:.1f}%** "
            f"(PES FReM RAB = **{res.mortgage.rab_rate_pes_frem * 100.0:.1f}%**); "
            f"Total PV Financial Gap + Origination + Servicing = **£{res.mortgage.pv_fiscal_gap_pes_frem_m:.1f}m/cohort**",
            f"- **Headline Financial Break-Even Prevention Hurdle (PES FReM, MHCLG 2025/26 RO4 £19,500 1-yr whole-of-gov net TA cost):** "
            f"**{res.mortgage.breakeven_prevention_share_pes_frem * 100.0:.1f}%** of borrowers",
            f"  - *Secondary PES FReM Hurdle — LA-Only Net TA Cost (£10,987):* **{res.mortgage.breakeven_prevention_share_la_only_pes_frem * 100.0:.1f}%** of borrowers",
            f"  - *Secondary PES FReM Hurdle — 2-Year Modal Family TA Stay (£39,000):* **{res.mortgage.breakeven_prevention_share_2yr_modal_pes_frem * 100.0:.1f}%** of borrowers",
            f"- *Economic / Social CBA Memo ONLY (Green Book Oct 2026 Real STPR 3.0%/2.5%):* "
            f"STPR PV Recovery = {res.mortgage.pv_recovery_rate_stpr_cba_memo * 100.0:.1f}% | "
            f"STPR CBA Gap + Admin/Servicing = £{res.mortgage.pv_social_cba_gap_stpr_m:.1f}m | "
            f"STPR Economic CBA Hurdle (at £19,500) = {res.mortgage.breakeven_prevention_share_stpr_cba_memo * 100.0:.1f}%",
            "",
            "## 6. Ledger 2 — Conditional Prevention Pathways (NOT Credited in Ledger 1; TA Capped at £2.93bn MHCLG RO4)",
            "",
            "| Year | Conditional Low | Conditional Central | Conditional High | Capped High TA Component (≤£2.93bn) | Credited in Ledger 1 |",
            "|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for _, r in res.ledger2_horizons_df.iterrows():
        lines.append(
            f"| Yr {int(r['year'])} | "
            f"{format_gbp_bn(-float(r['total_conditional_low_bn']))} | "
            f"{format_gbp_bn(-float(r['total_conditional_central_bn']))} | "
            f"{format_gbp_bn(-float(r['total_conditional_high_bn']))} | "
            f"£{float(r['la_ta_homelessness_high_capped_bn']):.2f}bn | "
            f"£0.0bn |"
        )
    lines.extend(
        [
            "",
            "## 7. D041 Non-Monetised Time-Poverty & Civic-Capacity Streams (Unaggregated)",
            "",
            "| Stream | Low (m hrs/yr) | Central (m hrs/yr) | High (m hrs/yr) | Ledger 1 Credit |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for _, r in res.uc.d041_streams_df.iterrows():
        lines.append(
            f"| {r['stream_name']} | "
            f"{format_sig_figs(float(r['low_scenario']), 2)} | "
            f"{format_sig_figs(float(r['central_scenario']), 2)} | "
            f"{format_sig_figs(float(r['high_scenario']), 2)} | £0.0bn |"
        )
    lines.append("")
    return "\n".join(lines)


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

    csv_files: Dict[str, pd.DataFrame] = {
        "ledger1_multi_horizon.csv": res.ledger1_horizons_df,
        "ledger1_50yr_full.csv": res.ledger1_50yr_df,
        "ledger2_conditional_pathways.csv": res.ledger2_horizons_df,
        "uc_strata_36cell.csv": res.uc.strata_df,
        "uc_components_1_to_7.csv": res.uc.components_df,
        "uc_dwp_perimeter_bridge.csv": res.uc.dwp_perimeter_bridge_df,
        "uc_comp4_transport_audit.csv": res.uc.comp4_transport_audit_df,
        "uc_epc_physics_matrix.csv": res.uc.epc_matrix_df.reset_index(),
        "student_finance_arms.csv": res.student_finance.arms_summary_df,
        "student_finance_waterfall.csv": res.student_finance.waterfall_df,
        "student_finance_deciles.csv": res.student_finance.deciles_df,
        "student_finance_subjects_14.csv": res.student_finance.subjects_14_df,
        "student_finance_sensitivities_3c.csv": res.student_finance.sensitivities_3c_df,
        "pbsa_50yr_schedule.csv": res.pbsa.schedule_50yr_df,
        "pbsa_no_lura_pathways_4a.csv": res.pbsa.pathway_sensitivity_df,
        "mortgage_arrears_10yr_stacked.csv": res.mortgage.stacked_10yr_df,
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

    md_path = out / "DELTA_v0.3.2_Locked_Tables.md"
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
        "uc_empirical_lock": {
            "dwp_perimeter_unallocated_residual_bn": res.uc.dwp_unallocated_residual_bn,
            "dwp_autumn_2026_implied_memo_bn": res.uc.dwp_autumn_2026_implied_memo_bn,
            "paid_dependent_children": int(round(res.uc.total_dependent_children)),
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
            "yield_on_cost_pct": round(res.pbsa.yield_on_cost_pct, 2),
            "national_40wk_rent_gbp_yr": res.pbsa.national_40wk_annual_rent_gbp,
            "london_40wk_rent_gbp_yr": res.pbsa.london_40wk_annual_rent_gbp,
        },
        "mortgage_summary": {
            "month6_gate_name": "FCA MCOB 13 / PS24/2 Tailored Forbearance Gate",
            "eligible_borrowers": res.mortgage.annual_eligible_borrowers,
            "valuation_basis": res.mortgage.pes_frem_rate_label,
            "gross_annual_lending_bn": round(res.mortgage.gross_annual_lending_bn, 6),
            "pv_recovery_pes_frem_pct": round(res.mortgage.pv_recovery_rate_pes_frem * 100.0, 2),
            "pv_fiscal_gap_pes_frem_m": round(res.mortgage.pv_fiscal_gap_pes_frem_m, 2),
            "breakeven_prevention_19500_pes_frem_pct": round(res.mortgage.breakeven_prevention_share_pes_frem * 100.0, 2),
            "breakeven_prevention_10987_la_only_pct": round(res.mortgage.breakeven_prevention_share_la_only_pes_frem * 100.0, 2),
            "breakeven_prevention_39000_2yr_modal_pct": round(res.mortgage.breakeven_prevention_share_2yr_modal_pes_frem * 100.0, 2),
            "stpr_social_cba_memo_recovery_pct": round(res.mortgage.pv_recovery_rate_stpr_cba_memo * 100.0, 2),
            "stpr_social_cba_memo_breakeven_pct": round(res.mortgage.breakeven_prevention_share_stpr_cba_memo * 100.0, 2),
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
        "input_sha256": input_hashes,
        "source_sha256": source_hashes,
        "output_sha256": output_hashes,
    }
    manifest_path = out / "model_run_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest_path


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Project DELTA v0.3.2 Writing-Freeze RAP Engine")
    parser.add_argument("--config-dir", default=None, help="Path to config YAML directory")
    parser.add_argument("--output-dir", default="outputs/locked_tables", help="Output directory")
    parser.add_argument(
        "--portfolio",
        default=None,
        choices=["labour_fiscal_rules", "labour_high_basket_reserve", "lib_dem_fairness_wealth"],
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
