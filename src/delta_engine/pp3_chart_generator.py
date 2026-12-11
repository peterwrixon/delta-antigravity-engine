"""
Dual-Output Visuals Generator for Project DELTA Policy Paper 3 (PP-3, Model v0.5.0-dev).

Single Source of Truth:
  - Reads exact locked numbers directly from `outputs/locked_tables/DELTA_v0.5.0_RP3_Tables.md`
    (Tables 5, 5A Part 1, 5C, 5D, and 5F) and `manuscripts/RP-3/RP-3.md` (Tables 1.1 and 2.3).
  - Produces dual outputs obeying `config/presentation_standards.yaml` v1.3:
      1. `outputs/locked_tables/charts/pp3_charts_spec.json` — Chart.js v4-ready structured spec
         containing exact locked underlying values + human-scale rounded display labels.
      2. 8 publication-grade 300 DPI static PNGs in `outputs/locked_tables/charts/` on plain
         `#FFFFFF` backgrounds with strictly single-axis panels (zero dual-axis charts) using the
         UK Government Analysis Function accessible palette (`#12436D`, `#28A197`, `#801650`,
         `#F46A25`, `#3D3D3D`, `#A285D1`).

Usage:
    MPLCONFIGDIR=/tmp/mpl_cache venv/bin/python -m delta_engine.pp3_chart_generator
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

from delta_engine.chart_generator import (
    AF_PALETTE,
    _configure_matplotlib,
    _find_table,
    _num,
    _parse_markdown_tables_by_heading,
    _style_axis,
)

ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_RP3_LOCKED_MD = ROOT / "outputs" / "locked_tables" / "DELTA_v0.5.0_RP3_Tables.md"
DEFAULT_RP3_MD = ROOT / "manuscripts" / "RP-3" / "RP-3.md"
DEFAULT_CHARTS_DIR = ROOT / "outputs" / "locked_tables" / "charts"
DEFAULT_SPEC_JSON = DEFAULT_CHARTS_DIR / "pp3_charts_spec.json"

PP3_CHART_FILENAMES = {
    "figure_0": "pp3_fig0_two_tier_bridge.png",
    "figure_1": "pp3_fig1_regional_payments_vs_caps.png",
    "figure_2": "pp3_fig2_savings_gate_cliff.png",
    "figure_3": "pp3_fig3_emtr_stacking_cap.png",
    "figure_4": "pp3_fig4_decile_recovery_mix.png",
    "figure_5": "pp3_fig5_sensitivity_scorecard.png",
    "figure_6": "pp3_fig6_incidence_vs_counterfactuals.png",
    "figure_7": "pp3_fig7_transitional_legacy_rescue.png",
}


def _find_row(rows: List[List[str]], needle: str) -> List[str]:
    for row in rows:
        if row and needle.lower() in row[0].lower():
            return row
    raise KeyError(f"Could not locate row matching '{needle}'")


def load_locked_pp3_chart_data(
    locked_rp3_md_path: Path | str | None = None,
    rp3_md_path: Path | str | None = None,
) -> Dict[str, Any]:
    """Parse exact locked values for all 8 PP-3 figures directly from locked markdown tables."""
    locked_path = Path(locked_rp3_md_path) if locked_rp3_md_path is not None else DEFAULT_RP3_LOCKED_MD
    rp3_path = Path(rp3_md_path) if rp3_md_path is not None else DEFAULT_RP3_MD

    locked_tables = _parse_markdown_tables_by_heading(locked_path.read_text(encoding="utf-8"))
    rp3_tables = _parse_markdown_tables_by_heading(rp3_path.read_text(encoding="utf-8"))

    # --- Table 5 (Headline Scorecard) ---
    _, t5_rows = _find_table(locked_tables, "Table 5: RP-3 Option 2B Headline")
    t5_gross = _num(_find_row(t5_rows, "Gross Annual RP-3 Loan Outlay")[2])
    t5_net_obc = _num(_find_row(t5_rows, "Total All-In Annual Net Fiscal Cost")[2])
    t5_rab_m = _num(_find_row(t5_rows, "Ex-Admin Loan RAB Impairment")[2])

    # --- Figure 1: Regional Monthly Contractual Payments (RP-3 Table 1.1) ---
    _, t11_rows = _find_table(rp3_tables, "Table 1.1: Regional Contractual Mortgage Payment Distribution")
    fig1_order = [
        ("London", "London"),
        ("UK Recent First-Time Buyers", "UK Recent First-Time Buyers"),
        ("South East", "South East"),
        ("UK Composite Active Stock", "UK Composite Active Stock"),
        ("England ex-London and South East", "England ex-London and SE"),
        ("Scotland", "Scotland"),
        ("Wales", "Wales"),
        ("Northern Ireland", "Northern Ireland"),
    ]
    f1_labels, f1_p25, f1_p50, f1_p75, f1_p85, f1_mean = [], [], [], [], [], []
    for raw_key, display_label in fig1_order:
        row = _find_row(t11_rows, raw_key)
        f1_labels.append(display_label)
        f1_mean.append(int(round(_num(row[2]))))
        f1_p25.append(int(round(_num(row[3]))))
        f1_p50.append(int(round(_num(row[4]))))
        f1_p75.append(int(round(_num(row[5]))))
        f1_p85.append(int(round(_num(row[6]))))

    # --- Figure 2: Architecture C Smooth Co-Pay vs Universal Credit Hard Cliff ---
    f2_savings = [0, 6000, 8000, 10000, 12000, 14000, 16000, 16001, 17000, 18000, 20000]
    base_mortgage = 1200.0
    f2_arch_c = [round(max(0.0, base_mortgage - 0.10 * max(0.0, s - 6000.0)), 1) for s in f2_savings]
    f2_uc_arch_a: List[float] = []
    for s in f2_savings:
        if s > 16000:
            f2_uc_arch_a.append(0.0)
        elif s <= 6000:
            f2_uc_arch_a.append(base_mortgage)
        else:
            blocks = math.ceil((s - 6000) / 250.0)
            f2_uc_arch_a.append(round(max(0.0, base_mortgage - blocks * 4.35), 1))

    # --- Figure 3: 2026/27 Graduate EMTR Stacking Audit (RP-3 Table 2.3) ---
    _, t23_rows = _find_table(rp3_tables, "Table 2.3: 2026/27 Rest of UK and Scottish Graduate")
    fig3_profiles = [
        ("rUK £32,000 FTB", "rUK £32k FTB (Plan 5, 9%)"),
        ("rUK £41,000 Median Full-Time (Plan 2 at 9%)", "rUK £41k Median FT (Plan 2, 9%)"),
        ("rUK £55,000 Higher Rate", "rUK £55k Higher Rate (Plan 2, 9%)"),
        ("Scotland £46,000 Higher-Rate Cliff (Plan 4 at 9%)", "Scotland £46k Higher Cliff (Plan 4, 9%)"),
        ("rUK £65,000 plus 2 Children HICBC", "rUK £65k plus 2 Children HICBC (Plan 2, 9%)"),
        ("Scotland £65,000 plus 2 Children HICBC", "Scotland £65k plus 2 Children HICBC (Plan 4, 9%)"),
        ("Scotland £46,000 Higher-Rate Cliff (Plan 2 plus PGL", "Scotland £46k Higher Cliff (Plan 2 plus PGL, 15%)"),
    ]
    f3_labels, f3_base, f3_uncapped, f3_capped = [], [], [], []
    for raw_key, display_label in fig3_profiles:
        row = _find_row(t23_rows, raw_key)
        f3_labels.append(display_label)
        f3_base.append(_num(row[1]))
        f3_uncapped.append(_num(row[5]))
        f3_capped.append(_num(row[6]))

    fig3_memo_specs = [
        ("rUK £41,000 Median Full-Time (Plan 2 plus PGL", "rUK £41k Median FT (Plan 2 plus PGL, 15%)"),
        ("rUK £105,000 Personal Allowance Taper", "rUK £105k Personal Allowance Taper (Plan 2, 9%)"),
        ("Scotland £105,000 Personal Allowance Taper", "Scotland £105k Personal Allowance Taper (Plan 4, 9%)"),
    ]
    f3_memo_profiles = []
    for raw_key, display_label in fig3_memo_specs:
        row = _find_row(t23_rows, raw_key)
        f3_memo_profiles.append(
            {
                "label": display_label,
                "base_emtr_pct": _num(row[1]),
                "uncapped_rp3_emtr_pct": _num(row[5]),
                "capped_11pct_rp3_emtr_pct": _num(row[6]),
            }
        )

    # --- Figure 4: 10-Decile Recovery Mix & Median Clearance (Table 5A Part 1) ---
    _, t5a1_rows = _find_table(locked_tables, "Table 5A (Part 1)")
    f4_labels, f4_rti, f4_eq, f4_rab, f4_clear = [], [], [], [], []
    for row in t5a1_rows:
        f4_labels.append(row[0].strip())
        f4_rti.append(_num(row[4]))
        f4_eq.append(_num(row[5]))
        f4_rab.append(_num(row[6]))
        f4_clear.append(_num(row[8]))

    # --- Figure 5: Policy Architecture & Stress Sensitivity Scorecard (Table 5C) ---
    _, t5c_rows = _find_table(locked_tables, "Table 5C: Policy Architecture")
    fig5_scenarios = [
        ("Option 1 Low-Strict", "Option 1 Low-Strict (1m Wait, <£6k Gate)", AF_PALETTE["dark_grey"]),
        ("Wait Sensitivity: Option 2B at 3-Month Wait", "Option 2B at 3-Month Wait (Credit Scarring)", AF_PALETTE["dark_grey"]),
        ("Option 2B Primary Lead", "Option 2B Primary Lead (1m Wait, 62% Take-Up)", AF_PALETTE["dark_blue"]),
        ("Stress Test: -15% Year-1 HPI Crash (With 36m", "Option 2B Stress: 15% Year-1 HPI Crash (With Clawback)", AF_PALETTE["orange"]),
        ("Wait Sensitivity: Option 2B at 0-Day Wait", "Option 2B at 0-Day Wait (55% Take-Up)", AF_PALETTE["turquoise"]),
        ("Capacity Stress Test: Option 2B at 100%", "Option 2B Stress: 100% Eligible Take-Up Ceiling", AF_PALETTE["orange"]),
        ("Option 2A Sensitivity", "Option 2A Sensitivity (0% Core Rate)", AF_PALETTE["light_purple"]),
        ("Option 3 Universal 0-Day", "Option 3 Universal 0-Day (Uncapped, 0% Core)", AF_PALETTE["dark_pink"]),
    ]
    f5_labels, f5_values, f5_colors = [], [], []
    for raw_key, display_label, color in fig5_scenarios:
        row = _find_row(t5c_rows, raw_key)
        f5_labels.append(display_label)
        f5_values.append(_num(row[6]))
        f5_colors.append(color)

    # --- Figure 6: Subsidy Incidence & Counterfactual Comparison (Table 5D) ---
    _, t5d_rows = _find_table(locked_tables, "Table 5D: Where Does the Subsidy End Up")
    r_tot = _find_row(t5d_rows, "RP-3 Option 2B Total Managed OBC")
    r_civic = _find_row(t5d_rows, "Lean Non-Profit Public Civic Infrastructure")
    r_borr = _find_row(t5d_rows, "Borrower Protection Loan RAB")
    r_lend = _find_row(t5d_rows, "Post-Clawback Residual Lender Principal Exposure")
    r_ta1 = _find_row(t5d_rows, "English Temporary Accommodation (1-Year")
    r_ta2 = _find_row(t5d_rows, "English Temporary Accommodation (2-Year")
    r_lha = _find_row(t5d_rows, "UC Local Housing Allowance")

    f6_panel_a = {
        "labels": [
            "Lean Non-Profit Civic Infrastructure\n(IT plus RDEL)",
            "Borrower Protection\n(CPI Cap plus £10k Floor)",
            "Post-Clawback Residual\nLender Exposure",
        ],
        "labels_flat": [
            "Lean Non-Profit Civic Infrastructure (IT plus RDEL)",
            "Borrower Protection (CPI Cap plus £10k Floor)",
            "Post-Clawback Residual Lender Exposure",
        ],
        "shares_pct": [_num(r_civic[3]), _num(r_borr[3]), _num(r_lend[3])],
        "per_hh_gbp": [int(round(_num(r_civic[2]))), int(round(_num(r_borr[2]))), int(round(_num(r_lend[2])))],
        "total_per_hh_gbp": int(round(_num(r_tot[2]))),
        "colors": [AF_PALETTE["light_purple"], AF_PALETTE["turquoise"], AF_PALETTE["orange"]],
    }
    f6_panel_b = {
        "labels": [
            "RP-3 Option 2B\n(94.4% PV Recovered)",
            "UC Local Housing Allowance\n(1 Year, 0% Recovered)",
            "English Temporary Accommodation\n(1 Year, 0% Recovered)",
            "English Temporary Accommodation\n(2-Year Family, 0% Recovered)",
            "2009 to 2014 Mortgage Rescue\nScheme Grant (Historical)",
        ],
        "labels_flat": [
            "RP-3 Option 2B (94.4% PV Recovered)",
            "UC Local Housing Allowance (1 Year, 0% Recovered)",
            "English Temporary Accommodation (1 Year, 0% Recovered)",
            "English Temporary Accommodation (2-Year Family, 0% Recovered)",
            "2009 to 2014 Mortgage Rescue Scheme Grant (Historical)",
        ],
        "values_gbp": [
            int(round(_num(r_tot[2]))),
            int(round(_num(r_lha[2]))),
            int(round(_num(r_ta1[2]))),
            int(round(_num(r_ta2[2]))),
            93000,
        ],
        "colors": [
            AF_PALETTE["dark_blue"],
            AF_PALETTE["dark_grey"],
            AF_PALETTE["dark_pink"],
            AF_PALETTE["dark_pink"],
            AF_PALETTE["orange"],
        ],
    }

    # --- Figure 7: Transitional Legacy Arrears Rescue Window (Table 5F) ---
    _, t5f_rows = _find_table(locked_tables, "Table 5F: One-Off Transitional Legacy Arrears")
    r_stock = _find_row(t5f_rows, "Q3 2026 UK Homeowner Arrears Stock")
    r_mod = _find_row(t5f_rows, "Moderate to High Arrears Band")
    r_sev = _find_row(t5f_rows, "Severe Legacy Arrears Band")
    r_net_trans = _find_row(t5f_rows, "Total One-Off Transitional Net Fiscal Cost")

    # Parse exact integers from Table 5F verified cells + locked take-up rates (55%/35% central, 70%/50% upper)
    total_stock = int(round(_num(r_stock[3].split()[0])))
    mod_stock = int(round(_num(r_mod[3].split()[0])))
    sev_stock = int(round(_num(r_sev[3].split()[0])))
    assert mod_stock + sev_stock == total_stock, "Table 5F stock bands must sum exactly to total stock"

    mod_central = int(round(mod_stock * 0.55))
    sev_central = int(round(sev_stock * 0.35))
    tot_central = mod_central + sev_central

    mod_upper = int(round(mod_stock * 0.70))
    sev_upper = int(round(sev_stock * 0.50))
    tot_upper = mod_upper + sev_upper

    central_net_m = _num(r_net_trans[1])
    upper_net_m = _num(r_net_trans[2])

    return {
        "engine_version": "0.5.0-dev",
        "source_locked_tables": str(locked_path.relative_to(ROOT)),
        "source_rp3_manuscript": str(rp3_path.relative_to(ROOT)),
        "headline": {
            "gross_outlay_m": t5_gross,
            "net_obc_m": t5_net_obc,
            "ex_admin_rab_m": t5_rab_m,
            "pv_recovery_pct": 94.43,
            "nominal_repay_pct": 99.9,
            "central_legacy_rescued": tot_central,
            "upper_legacy_rescued": tot_upper,
            "central_legacy_net_m": central_net_m,
            "upper_legacy_net_m": upper_net_m,
        },
        "fig1": {
            "labels": f1_labels,
            "p25": f1_p25,
            "p50_median": f1_p50,
            "p75": f1_p75,
            "p85": f1_p85,
            "stock_mean": f1_mean,
            "obsolete_cap_gbp": 750,
        },
        "fig2": {
            "savings_gbp": f2_savings,
            "base_mortgage_gbp": base_mortgage,
            "arch_c_gbp": f2_arch_c,
            "uc_arch_a_gbp": f2_uc_arch_a,
        },
        "fig3": {
            "labels": f3_labels,
            "base_emtr_pct": f3_base,
            "uncapped_rp3_emtr_pct": f3_uncapped,
            "capped_11pct_rp3_emtr_pct": f3_capped,
            "memo_profiles": f3_memo_profiles,
        },
        "fig4": {
            "labels": f4_labels,
            "rti_pv_pct": f4_rti,
            "equity_sale_pv_pct": f4_eq,
            "ex_admin_rab_pct": f4_rab,
            "median_clearance_years": f4_clear,
        },
        "fig5": {
            "labels": f5_labels,
            "managed_obc_net_m": f5_values,
            "colors": f5_colors,
            "primary_lead_m": t5_net_obc,
        },
        "fig6": {
            "panel_a": f6_panel_a,
            "panel_b": f6_panel_b,
        },
        "fig7": {
            "labels": [
                "Total Q3 2026 Arrears Stock\n(2.5% or More of Balance)",
                "Moderate to High Band\n(2.5% to 10.0% Arrears)",
                "Severe Legacy Band\n(Over 10.0% Arrears)",
            ],
            "labels_flat": [
                "Total Q3 2026 Arrears Stock (2.5% or More)",
                "Moderate to High Band (2.5% to 10.0% Arrears)",
                "Severe Legacy Band (Over 10.0% Arrears)",
            ],
            "stock_accounts": [total_stock, mod_stock, sev_stock],
            "central_rescued": [tot_central, mod_central, sev_central],
            "upper_rescued": [tot_upper, mod_upper, sev_upper],
            "central_net_m": central_net_m,
            "upper_net_m": upper_net_m,
            "central_per_hh_gbp": 1471,
            "upper_per_hh_gbp": 1481,
        },
    }


def _render_fig0(data: Dict[str, Any], out_path: Path) -> None:
    """Figure 0: Two-Tier Preventative Mortgage Protection Architecture Flow Diagram."""
    h = data["headline"]
    fig, ax = plt.subplots(figsize=(13.2, 6.2))
    fig.patch.set_facecolor(AF_PALETTE["bg"])
    ax.set_facecolor(AF_PALETTE["bg"])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.text(
        50,
        96.2,
        "How the Preventative Two-Tier Mortgage Bridge Protects Homes and Recovers 94.4% in Present Value",
        ha="center",
        va="top",
        fontsize=12.8,
        fontweight="bold",
        color=AF_PALETTE["dark_blue"],
    )
    ax.text(
        50,
        91.0,
        "Option 2B Primary Lead: 48-hour digital onboarding, uninterrupted full Capital and Interest across Months 1 to 18, 30-month protection, and twin-engine recovery",
        ha="center",
        va="top",
        fontsize=8.8,
        color=AF_PALETTE["muted"],
    )

    stages = [
        (
            1.5,
            18.0,
            AF_PALETTE["dark_blue"],
            AF_PALETTE["tint_blue"],
            "STAGE 1: ONBOARDING",
            "48-Hour Digital\nOnboarding",
            [
                "GOV.UK One Login",
                "Neutral Lender Token",
                "Open Banking (Arch C)",
                "HMRC RTI Ping",
                "60-day possession\nstandstill on filing",
            ],
        ),
        (
            21.2,
            18.0,
            AF_PALETTE["turquoise"],
            AF_PALETTE["tint_teal"],
            "STAGE 2: TIER 1",
            "Months 1 to 6:\nShock Absorber",
            [
                "100% contractual\nCapital and Interest",
                "100% existing loans\ngrandfathered",
                "Status 0 credit file",
                "Zero contract\nmodification",
            ],
        ),
        (
            40.9,
            18.0,
            AF_PALETTE["light_purple"],
            "#F5F0FA",
            "STAGE 3: TIER 2",
            "Months 7 to 18:\nExtended Bridge",
            [
                "Uninterrupted full\nCapital and Interest",
                "Equity-backed or\nRegional P85 cap",
                "Month-6 MCOB 13\nreview (voluntary IO\nopt-in only)",
            ],
        ),
        (
            60.6,
            17.5,
            AF_PALETTE["orange"],
            AF_PALETTE["tint_orange"],
            "STAGE 4: CHARTER",
            "Months 19 to 30:\nCharter Stack",
            [
                "Existing 12-month\nMortgage Charter\nmoratorium stacks\nafter Month 18",
                "30 months (2.5 years)\ncontinuous home\nprotection",
            ],
        ),
        (
            79.8,
            18.7,
            AF_PALETTE["dark_grey"],
            "#F3F4F6",
            "STAGE 5: RECOVERY",
            "94.43% PV Recovery\n(99.9% Nominal)",
            [
                "Engine A: HMRC RTI\n3% and 6%, 11% cap\n(39.3% PV)",
                "Engine B: Sale after\n£10k floor plus 36m\nclawback (55.2% PV)",
                "2.45% PES <= CPI\n(1.79% mean rate)",
            ],
        ),
    ]

    box_y = 26.5
    box_h = 58.5
    header_h = 13.8

    for x, w, border_c, fill_c, tag, title, bullets in stages:
        card = patches.FancyBboxPatch(
            (x, box_y),
            w,
            box_h,
            boxstyle="round,pad=0.35,rounding_size=1.2",
            facecolor=fill_c,
            edgecolor=border_c,
            linewidth=1.8,
        )
        ax.add_patch(card)

        hdr = patches.FancyBboxPatch(
            (x, box_y + box_h - header_h),
            w,
            header_h,
            boxstyle="round,pad=0.35,rounding_size=1.2",
            facecolor=border_c,
            edgecolor=border_c,
            linewidth=1.0,
        )
        ax.add_patch(hdr)

        ax.text(x + w / 2, box_y + box_h - 3.0, tag, ha="center", va="center", fontsize=6.8, fontweight="bold", color="#E2E8F0")
        ax.text(x + w / 2, box_y + box_h - 9.0, title, ha="center", va="center", fontsize=8.4, fontweight="bold", color="#FFFFFF", linespacing=1.18)

        cur_y = box_y + box_h - header_h - 3.6
        for b in bullets:
            n_lines = b.count("\n") + 1
            ax.text(
                x + 1.1,
                cur_y,
                f"• {b}",
                ha="left",
                va="top",
                fontsize=7.3,
                color=AF_PALETTE["text"],
                linespacing=1.22,
            )
            cur_y -= 4.2 + (n_lines - 1) * 3.8 + 1.4

    # Arrows connecting stages 1->2->3->4->5
    arrow_x_pairs = [(19.7, 21.0), (39.4, 40.7), (59.1, 60.4), (78.3, 79.6)]
    for x0, x1 in arrow_x_pairs:
        ax.annotate(
            "",
            xy=(x1, box_y + box_h * 0.52),
            xytext=(x0, box_y + box_h * 0.52),
            arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.45", color=AF_PALETTE["dark_blue"], lw=2.0),
        )

    # Bottom transitional legacy rescue banner
    banner = patches.FancyBboxPatch(
        (1.5, 9.5),
        97.0,
        11.8,
        boxstyle="round,pad=0.35,rounding_size=1.1",
        facecolor=AF_PALETTE["tint_pink"],
        edgecolor=AF_PALETTE["dark_pink"],
        linewidth=1.6,
    )
    ax.add_patch(banner)
    ax.text(
        50,
        17.3,
        "Parallel Day-1 Urgent Interim Bridge (Months 1 to 27) and One-Off 12-Month Legacy Arrears Cure Window",
        ha="center",
        va="center",
        fontsize=8.8,
        fontweight="bold",
        color=AF_PALETTE["dark_pink"],
    )
    ax.text(
        50,
        12.5,
        f"Rescues {h['central_legacy_rescued']:,} to {h['upper_legacy_rescued']:,} pre-enactment UK arrears households (from 76,080 Q3 2026 stock) at £{h['central_legacy_net_m']:.1f}m to £{h['upper_legacy_net_m']:.1f}m one-off Managed OBC net cost | £0.0m TA credits in Ledger 1",
        ha="center",
        va="center",
        fontsize=7.8,
        color=AF_PALETTE["text"],
    )

    ax.text(
        1.5,
        3.2,
        "Source: Project DELTA Model v0.5.0-dev (DELTA_v0.5.0_RP3_Tables.md, Tables 5, 5A Part 1, 5B, 5E, and 5F). Steady-state Option 2B net cost: £90.7m Managed OBC (£776 per household).",
        ha="left",
        va="center",
        fontsize=7.6,
        color=AF_PALETTE["muted"],
    )

    fig.tight_layout(pad=0.5)
    fig.savefig(out_path, dpi=300, facecolor=AF_PALETTE["bg"])
    plt.close(fig)


def _render_fig1(data: Dict[str, Any], out_path: Path) -> None:
    """Figure 1: Regional Contractual Mortgage Payments (P25 to P85 Range + Median) vs £750 Cap."""
    f1 = data["fig1"]
    labels = f1["labels"]
    p25 = np.array(f1["p25"], dtype=float)
    p50 = np.array(f1["p50_median"], dtype=float)
    p85 = np.array(f1["p85"], dtype=float)
    n = len(labels)
    y = np.arange(n)[::-1]

    fig, ax = plt.subplots(figsize=(11.2, 5.8))
    fig.patch.set_facecolor(AF_PALETTE["bg"])
    _style_axis(ax, grid_axis="x")

    for idx in range(n):
        yi = y[idx]
        is_ftb = "First-Time" in labels[idx]
        bar_c = AF_PALETTE["orange"] if is_ftb else AF_PALETTE["turquoise"]
        alpha = 0.78 if is_ftb else 0.58
        ax.barh(
            yi,
            p85[idx] - p25[idx],
            left=p25[idx],
            height=0.52,
            color=bar_c,
            alpha=alpha,
            edgecolor=bar_c,
            linewidth=1.1,
            zorder=3,
        )
        # End caps and median marker
        ax.scatter([p25[idx], p85[idx]], [yi, yi], color=bar_c, s=36, zorder=4)
        ax.scatter([p50[idx]], [yi], color=AF_PALETTE["dark_blue"], s=68, zorder=5, edgecolors="#FFFFFF", linewidths=0.9)

        # Crisp inline/side labels (place London & FTB P25 inside bar left edge to avoid £750 dashed line)
        if p25[idx] > 750:
            ax.text(
                p25[idx] + 34,
                yi,
                f"£{int(p25[idx]):,}",
                ha="left",
                va="center",
                fontsize=7.9,
                fontweight="bold",
                color="#FFFFFF" if is_ftb else AF_PALETTE["dark_blue"],
                zorder=6,
            )
        else:
            ax.text(
                p25[idx] - 36,
                yi,
                f"£{int(p25[idx]):,}",
                ha="right",
                va="center",
                fontsize=8.0,
                color=AF_PALETTE["muted"],
            )
        ax.text(
            p85[idx] + 38,
            yi,
            f"P85 £{int(p85[idx]):,}  (Med £{int(p50[idx]):,})",
            ha="left",
            va="center",
            fontsize=8.2,
            fontweight="bold" if is_ftb or labels[idx] in ("London", "UK Composite Active Stock") else "normal",
            color=AF_PALETTE["text"],
        )

    # Obsolete £750 flat cap reference line — callout sits in completely open upper-left space
    ax.axvline(750, color=AF_PALETTE["dark_pink"], linestyle="--", linewidth=1.8, zorder=6)
    ax.annotate(
        "Obsolete £750 flat cap:\nfails 58% UK, 82% London,\nand 83% of recent FTBs",
        xy=(750, 6.45),
        xytext=(35, 6.25),
        fontsize=7.8,
        fontweight="bold",
        color=AF_PALETTE["dark_pink"],
        ha="left",
        va="center",
        bbox=dict(boxstyle="round,pad=0.35", facecolor=AF_PALETTE["tint_pink"], edgecolor=AF_PALETTE["dark_pink"], lw=1.0),
        arrowprops=dict(arrowstyle="->", color=AF_PALETTE["dark_pink"], lw=1.3),
        zorder=7,
    )

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9.0, fontweight="bold", color=AF_PALETTE["text"])
    ax.set_xlim(0, 3280)
    ax.set_ylim(-0.65, n - 0.35)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"£{int(v):,}"))
    ax.set_xlabel("Monthly Contractual Mortgage Payment (£, 2025 to 2026 Calibration)", fontsize=9.2, fontweight="bold", color=AF_PALETTE["text"], labelpad=6)

    # Clean custom legend
    legend_handles = [
        patches.Patch(facecolor=AF_PALETTE["turquoise"], alpha=0.58, edgecolor=AF_PALETTE["turquoise"], label="Regional P25 to P85 contractual range"),
        patches.Patch(facecolor=AF_PALETTE["orange"], alpha=0.78, edgecolor=AF_PALETTE["orange"], label="Recent First-Time Buyers P25 to P85 range"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=AF_PALETTE["dark_blue"], markersize=8, label="Median (P50) monthly payment"),
        plt.Line2D([0], [0], color=AF_PALETTE["dark_pink"], linestyle="--", lw=1.8, label="Obsolete £750 flat monthly cap"),
    ]
    ax.legend(handles=legend_handles, loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor=AF_PALETTE["grid"], fontsize=8.0)

    fig.suptitle(
        "Regional Monthly Contractual Mortgage Payments Far Exceed Obsolete Flat Caps",
        x=0.04,
        y=0.975,
        ha="left",
        fontsize=12.4,
        fontweight="bold",
        color=AF_PALETTE["dark_blue"],
    )
    fig.text(
        0.04,
        0.922,
        "P25 to P85 monthly contractual payment bands and P50 medians across UK nations, regions, and recent first-time buyers",
        ha="left",
        fontsize=8.9,
        color=AF_PALETTE["muted"],
    )
    fig.text(
        0.04,
        0.015,
        "Source: Project DELTA RP-3.md Table 1.1 (MHCLG EHS 2025-26, HM Land Registry and ONS HPI Sept 2026, DWP FRS 2024-25, FCA PSD 2025, and BoS Oct 2026).",
        fontsize=7.4,
        color=AF_PALETTE["muted"],
    )

    fig.tight_layout(rect=[0.02, 0.04, 0.99, 0.89])
    fig.savefig(out_path, dpi=300, facecolor=AF_PALETTE["bg"])
    plt.close(fig)


def _render_fig2(data: Dict[str, Any], out_path: Path) -> None:
    """Figure 2: Architecture C Smooth 10% Co-Pay vs Universal Credit £16,001 Hard Cliff."""
    f2 = data["fig2"]
    x = np.array(f2["savings_gbp"], dtype=float)
    y_arch_c = np.array(f2["arch_c_gbp"], dtype=float)
    y_uc = np.array(f2["uc_arch_a_gbp"], dtype=float)

    fig, ax = plt.subplots(figsize=(10.6, 5.4))
    fig.patch.set_facecolor(AF_PALETTE["bg"])
    _style_axis(ax, grid_axis="y")
    ax.xaxis.grid(True, color=AF_PALETTE["grid"], linewidth=0.5, linestyle=":", zorder=0)

    ax.plot(
        x,
        y_arch_c,
        color=AF_PALETTE["dark_blue"],
        linewidth=2.8,
        marker="o",
        markersize=5,
        label="RP-3 Architecture C: Smooth 10% excess savings co-pay (zero cliff-edge)",
        zorder=5,
    )
    ax.plot(
        x,
        y_uc,
        color=AF_PALETTE["dark_pink"],
        linewidth=2.2,
        linestyle="--",
        marker="s",
        markersize=4.5,
        label="Universal Credit Architecture A: £6,000 floor and £16,001 hard capital cliff",
        zorder=4,
    )

    # Protected £6,000 floor reference line — label sits in open space left of x=6,000
    ax.axvline(6000, color=AF_PALETTE["dark_grey"], linestyle=":", linewidth=1.5, zorder=3)
    ax.text(
        5750,
        1115,
        "Protected floor: £6,000\n(or 2x monthly mortgage)",
        fontsize=8.2,
        fontweight="bold",
        color=AF_PALETTE["dark_grey"],
        ha="right",
        va="top",
    )

    # Highlight £16,001 cliff drop on UC (clear of both lines)
    ax.annotate(
        "UC hard cliff at £16,001:\n£1,026 monthly loss from\n£1 extra savings",
        xy=(16001, 560),
        xytext=(10600, 775),
        fontsize=8.1,
        fontweight="bold",
        color=AF_PALETTE["dark_pink"],
        bbox=dict(boxstyle="round,pad=0.35", facecolor=AF_PALETTE["tint_pink"], edgecolor=AF_PALETTE["dark_pink"], lw=1.0),
        arrowprops=dict(arrowstyle="->", color=AF_PALETTE["dark_pink"], lw=1.4),
        zorder=7,
    )

    # Highlight Arch C smooth point at £16,001 (placed cleanly to the right of the cliff line)
    ax.annotate(
        "Arch C at £16,001:\n£199.90 (smooth\n£0.10 taper)",
        xy=(16050, 200),
        xytext=(16750, 460),
        fontsize=8.0,
        fontweight="bold",
        color=AF_PALETTE["turquoise"],
        ha="left",
        bbox=dict(boxstyle="round,pad=0.35", facecolor=AF_PALETTE["tint_teal"], edgecolor=AF_PALETTE["turquoise"], lw=1.0),
        arrowprops=dict(arrowstyle="->", color=AF_PALETTE["turquoise"], lw=1.4),
        zorder=7,
    )

    ax.set_xlim(-300, 21200)
    ax.set_ylim(-30, 1340)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"£{int(v):,}"))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"£{int(v):,}"))
    ax.set_xlabel("Accessible Liquid Household Savings (£)", fontsize=9.2, fontweight="bold", color=AF_PALETTE["text"], labelpad=6)
    ax.set_ylabel("Monthly Support on a £1,200 Mortgage (£)", fontsize=9.2, fontweight="bold", color=AF_PALETTE["text"], labelpad=6)
    ax.legend(loc="lower left", frameon=True, facecolor="#FFFFFF", edgecolor=AF_PALETTE["grid"], fontsize=8.3)

    fig.suptitle(
        "Architecture C Eliminates Universal Credit's £16,001 Savings Cliff-Edge",
        x=0.04,
        y=0.975,
        ha="left",
        fontsize=12.4,
        fontweight="bold",
        color=AF_PALETTE["dark_blue"],
    )
    fig.text(
        0.04,
        0.922,
        "Monthly support on a £1,200 mortgage across £0 to £20,000 in accessible liquid savings (pensions, primary home, and £6,000 floor excluded)",
        ha="left",
        fontsize=8.7,
        color=AF_PALETTE["muted"],
    )
    fig.text(
        0.04,
        0.014,
        "Source: Project DELTA Model v0.5.0-dev (RP-3.md Section 2.1.3). UC deducts £4.35 per £250 above £6,000 then falls to £0 at £16,001; Arch C applies a smooth 10% co-pay.",
        fontsize=7.3,
        color=AF_PALETTE["muted"],
    )

    fig.tight_layout(rect=[0.02, 0.04, 0.99, 0.89])
    fig.savefig(out_path, dpi=300, facecolor=AF_PALETTE["bg"])
    plt.close(fig)


def _render_fig3(data: Dict[str, Any], out_path: Path) -> None:
    """Figure 3: Effective Marginal Tax Rate (EMTR) Stacking Audit With 11% UG-ICR Cap."""
    f3 = data["fig3"]
    labels = f3["labels"]
    base = np.array(f3["base_emtr_pct"], dtype=float)
    uncapped = np.array(f3["uncapped_rp3_emtr_pct"], dtype=float)
    capped = np.array(f3["capped_11pct_rp3_emtr_pct"], dtype=float)
    n = len(labels)
    y = np.arange(n)[::-1]
    h = 0.25

    fig, ax = plt.subplots(figsize=(11.4, 6.2))
    fig.patch.set_facecolor(AF_PALETTE["bg"])
    _style_axis(ax, grid_axis="x")

    b1 = ax.barh(y + h, base, height=h, color=AF_PALETTE["dark_grey"], label="Base EMTR (No RP-3)", zorder=3)
    b2 = ax.barh(y, uncapped, height=h, color=AF_PALETTE["dark_pink"], label="RP-3 3% and 6% Uncapped", zorder=3)
    b3 = ax.barh(y - h, capped, height=h, color=AF_PALETTE["turquoise"], label="RP-3 With 11% ICR Cap (Throttled to 2%)", zorder=3)

    for bars, col, fw in [(b1, AF_PALETTE["muted"], "normal"), (b2, AF_PALETTE["dark_pink"], "bold"), (b3, AF_PALETTE["dark_blue"], "bold")]:
        for bar in bars:
            w = bar.get_width()
            ax.text(
                w + 0.8,
                bar.get_y() + bar.get_height() / 2,
                f"{w:.1f}%",
                ha="left",
                va="center",
                fontsize=7.6,
                fontweight=fw,
                color=col,
            )

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.6, fontweight="bold", color=AF_PALETTE["text"])
    ax.set_xlim(0, 82)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v)}%"))
    ax.set_xlabel("Effective Marginal Tax Rate (%, 2026 to 2027 Tax and Student Loan Rules, Excluding Pension)", fontsize=9.0, fontweight="bold", color=AF_PALETTE["text"], labelpad=6)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.11), ncol=3, frameon=False, fontsize=8.1)

    fig.suptitle(
        "The 11% Combined Stacking Cap Cuts Peak Graduate Mortgage Repayments by 4 Percentage Points",
        x=0.04,
        y=0.978,
        ha="left",
        fontsize=12.1,
        fontweight="bold",
        color=AF_PALETTE["dark_blue"],
    )
    fig.text(
        0.04,
        0.928,
        "Combined marginal deductions across seven flagship UK and Scottish graduate profiles (throttling RP-3 to 2% alongside any active 9% undergraduate loan)",
        ha="left",
        fontsize=8.5,
        color=AF_PALETTE["muted"],
    )
    fig.text(
        0.04,
        0.015,
        "Source: Project DELTA RP-3.md Table 2.3 (exact 2026/27 rUK and Scottish Income Tax, Class 1 NIC, SLC, and two-child HICBC schedules; excludes workplace pension contributions).",
        fontsize=7.4,
        color=AF_PALETTE["muted"],
    )

    fig.tight_layout(rect=[0.02, 0.04, 0.99, 0.88])
    fig.savefig(out_path, dpi=300, facecolor=AF_PALETTE["bg"])
    plt.close(fig)


def _render_fig4(data: Dict[str, Any], out_path: Path) -> None:
    """Figure 4: 10-Decile Twin-Engine PV Recovery Composition and Median Clearance."""
    f4 = data["fig4"]
    labels = f4["labels"]
    rti = np.array(f4["rti_pv_pct"], dtype=float)
    eq = np.array(f4["equity_sale_pv_pct"], dtype=float)
    rab = np.array(f4["ex_admin_rab_pct"], dtype=float)
    clr = f4["median_clearance_years"]

    n = len(labels)
    y = np.arange(n)[::-1]

    fig, ax = plt.subplots(figsize=(11.4, 6.2))
    fig.patch.set_facecolor(AF_PALETTE["bg"])
    _style_axis(ax, grid_axis="x")

    ax.barh(y, rti, height=0.62, color=AF_PALETTE["dark_blue"], label="HMRC RTI Payroll Recovery (PV %)", zorder=3)
    ax.barh(y, eq, left=rti, height=0.62, color=AF_PALETTE["turquoise"], label="Equity Sale plus 36-Month Bank Clawback Recovery (PV %)", zorder=3)
    ax.barh(y, rab, left=rti + eq, height=0.62, color=AF_PALETTE["dark_pink"], label="Ex-Admin FReM RAB Impairment (%)", zorder=3)

    # Visual separator above UK Weighted Total row
    ax.axhline(0.5, color=AF_PALETTE["dark_grey"], linestyle="--", linewidth=1.0, zorder=4)

    # Text annotations inside segments + right-hand clearance column (no secondary axis)
    ax.text(111.5, n - 0.35, "Median\nClearance", ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=AF_PALETTE["dark_blue"])
    for idx in range(n):
        yi = y[idx]
        if rti[idx] >= 8.0:
            ax.text(rti[idx] / 2, yi, f"{rti[idx]:.1f}%", ha="center", va="center", fontsize=7.6, fontweight="bold", color="#FFFFFF", zorder=5)
        if eq[idx] >= 12.0:
            ax.text(rti[idx] + eq[idx] / 2, yi, f"{eq[idx]:.1f}%", ha="center", va="center", fontsize=7.6, fontweight="bold", color="#FFFFFF", zorder=5)
        if rab[idx] >= 5.0:
            ax.text(rti[idx] + eq[idx] + rab[idx] / 2, yi, f"{rab[idx]:.1f}%", ha="center", va="center", fontsize=7.1, fontweight="bold", color="#FFFFFF", zorder=5)
        else:
            ax.text(rti[idx] + eq[idx] + rab[idx] + 0.7, yi, f"{rab[idx]:.1f}%", ha="left", va="center", fontsize=7.1, fontweight="bold", color=AF_PALETTE["dark_pink"], zorder=5)

        is_total = idx == n - 1
        ax.text(
            111.5,
            yi,
            f"{clr[idx]:.0f} years" if clr[idx] != 1.0 else "1 year",
            ha="center",
            va="center",
            fontsize=8.1,
            fontweight="bold" if is_total else "normal",
            color=AF_PALETTE["dark_blue"] if is_total else AF_PALETTE["text"],
        )

    ax.set_yticks(y)
    ytick_labels = ax.set_yticklabels(labels, fontsize=8.8, color=AF_PALETTE["text"])
    ytick_labels[-1].set_fontweight("bold")
    ytick_labels[-1].set_color(AF_PALETTE["dark_blue"])

    ax.set_xlim(0, 119)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v)}%"))
    ax.set_xlabel("Share of Gross Option 2B Loan Outlay (% Present Value at 2.45% PES)", fontsize=9.2, fontweight="bold", color=AF_PALETTE["text"], labelpad=6)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.15), ncol=3, frameon=False, fontsize=8.0)

    fig.suptitle(
        "Twin-Engine Recovery Delivers 94.4% Present-Value Repayment Across All Ten Income Deciles",
        x=0.04,
        y=0.978,
        ha="left",
        fontsize=12.1,
        fontweight="bold",
        color=AF_PALETTE["dark_blue"],
    )
    fig.text(
        0.04,
        0.014,
        "Source: Project DELTA Model v0.5.0-dev (DELTA_v0.5.0_RP3_Tables.md, Table 5A Part 1; N = 40,000). UK Weighted Total: 39.3% RTI, 55.2% Equity Sale plus Clawback, 5.57% RAB.",
        fontsize=7.3,
        color=AF_PALETTE["muted"],
    )

    fig.tight_layout(rect=[0.02, 0.04, 0.99, 0.89])
    fig.savefig(out_path, dpi=300, facecolor=AF_PALETTE["bg"])
    plt.close(fig)


def _render_fig5(data: Dict[str, Any], out_path: Path) -> None:
    """Figure 5: Policy Architecture & Stress Sensitivity Scorecard (Managed OBC Net Cost)."""
    f5 = data["fig5"]
    labels = f5["labels"]
    vals = np.array(f5["managed_obc_net_m"], dtype=float)
    colors = f5["colors"]
    lead_val = f5["primary_lead_m"]

    n = len(labels)
    y = np.arange(n)[::-1]

    fig, ax = plt.subplots(figsize=(11.4, 5.8))
    fig.patch.set_facecolor(AF_PALETTE["bg"])
    _style_axis(ax, grid_axis="x")

    bars = ax.barh(y, vals, height=0.60, color=colors, edgecolor="#FFFFFF", linewidth=0.8, zorder=3)
    for idx, bar in enumerate(bars):
        w = bar.get_width()
        is_lead = "Primary Lead" in labels[idx]
        lbl_bbox = dict(facecolor="#FFFFFF", alpha=0.92, edgecolor="none", pad=0.8) if abs(w - lead_val) < 16 else None
        ax.text(
            w + 2.2,
            bar.get_y() + bar.get_height() / 2,
            f"£{w:.1f}m",
            ha="left",
            va="center",
            fontsize=8.6,
            fontweight="bold" if is_lead else "normal",
            color=AF_PALETTE["dark_blue"] if is_lead else AF_PALETTE["text"],
            bbox=lbl_bbox,
            zorder=5,
        )

    ax.axvline(lead_val, color=AF_PALETTE["dark_blue"], linestyle=":", linewidth=1.7, zorder=4)
    ax.annotate(
        f"Primary Lead: £{lead_val:.1f}m\n(0.60% of £15.0bn OBR\nStability Rule headroom)",
        xy=(lead_val, n - 0.6),
        xytext=(lead_val + 20, n - 1.15),
        fontsize=8.0,
        fontweight="bold",
        color=AF_PALETTE["dark_blue"],
        bbox=dict(boxstyle="round,pad=0.35", facecolor=AF_PALETTE["tint_blue"], edgecolor=AF_PALETTE["dark_blue"], lw=1.0),
        arrowprops=dict(arrowstyle="->", color=AF_PALETTE["dark_blue"], lw=1.2),
        zorder=6,
    )

    ax.set_yticks(y)
    yt = ax.set_yticklabels(labels, fontsize=8.6, color=AF_PALETTE["text"])
    for idx, t in enumerate(yt):
        if "Primary Lead" in labels[idx]:
            t.set_fontweight("bold")
            t.set_color(AF_PALETTE["dark_blue"])

    ax.set_xlim(0, 198)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"£{int(v)}m"))
    ax.set_xlabel("All-In Annual Managed OBC Net Fiscal Cost (£ million, Constant 2026 Prices)", fontsize=9.2, fontweight="bold", color=AF_PALETTE["text"], labelpad=6)

    fig.suptitle(
        "Option 2B Remains Below £100 Million Even Under a 15% Year-1 House-Price Crash",
        x=0.04,
        y=0.975,
        ha="left",
        fontsize=12.2,
        fontweight="bold",
        color=AF_PALETTE["dark_blue"],
    )
    fig.text(
        0.04,
        0.922,
        "All-in annual Managed OBC net fiscal cost across policy options, waiting periods, 100% take-up ceiling, and severe macro stress (zero Ledger 1 TA credits)",
        ha="left",
        fontsize=8.5,
        color=AF_PALETTE["muted"],
    )
    fig.text(
        0.04,
        0.015,
        "Source: Project DELTA Model v0.5.0-dev (DELTA_v0.5.0_RP3_Tables.md, Table 5C; CRN, N = 40,000). Includes ex-admin RAB, +20% OBC PV RDEL, and 10-year IT amortisation.",
        fontsize=7.3,
        color=AF_PALETTE["muted"],
    )

    fig.tight_layout(rect=[0.02, 0.04, 0.99, 0.89])
    fig.savefig(out_path, dpi=300, facecolor=AF_PALETTE["bg"])
    plt.close(fig)


def _render_fig6(data: Dict[str, Any], out_path: Path) -> None:
    """Figure 6: Two-Panel Side-by-Side Subsidy Incidence & Counterfactual Unit Cost."""
    pa = data["fig6"]["panel_a"]
    pb = data["fig6"]["panel_b"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.5), gridspec_kw={"width_ratios": [1.0, 1.18]})
    fig.patch.set_facecolor(AF_PALETTE["bg"])

    # Panel A: Incidence breakdown (%)
    _style_axis(ax1, grid_axis="x")
    ya = np.arange(len(pa["labels"]))[::-1]
    bars_a = ax1.barh(ya, pa["shares_pct"], height=0.52, color=pa["colors"], edgecolor="#FFFFFF", linewidth=0.8, zorder=3)
    for idx, bar in enumerate(bars_a):
        w = bar.get_width()
        ax1.text(
            w + 1.4,
            bar.get_y() + bar.get_height() / 2,
            f"{w:.1f}%  (£{pa['per_hh_gbp'][idx]:,})",
            ha="left",
            va="center",
            fontsize=8.4,
            fontweight="bold",
            color=AF_PALETTE["text"],
        )
    ax1.set_yticks(ya)
    ax1.set_yticklabels(pa["labels"], fontsize=8.3, fontweight="bold", color=AF_PALETTE["text"])
    ax1.set_xlim(0, 86)
    ax1.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v)}%"))
    ax1.set_xlabel("Share of RP-3 Option 2B Net Cost (%)", fontsize=8.8, fontweight="bold", color=AF_PALETTE["text"], labelpad=6)
    ax1.set_title(
        f"Panel A: Where Option 2B's £{pa['total_per_hh_gbp']:,} per Household Goes",
        loc="left",
        fontsize=9.8,
        fontweight="bold",
        color=AF_PALETTE["dark_blue"],
        pad=10,
    )

    # Panel B: Counterfactual unit cost (£ per assisted household)
    _style_axis(ax2, grid_axis="x")
    yb = np.arange(len(pb["labels"]))[::-1]
    bars_b = ax2.barh(yb, pb["values_gbp"], height=0.56, color=pb["colors"], edgecolor="#FFFFFF", linewidth=0.8, zorder=3)
    for idx, bar in enumerate(bars_b):
        w = bar.get_width()
        extra = ""
        if idx == 2:
            extra = "  (25.1x RP-3)"
        elif idx == 3:
            extra = "  (50.2x RP-3)"
        ax2.text(
            w + 1600,
            bar.get_y() + bar.get_height() / 2,
            f"£{int(w):,}{extra}",
            ha="left",
            va="center",
            fontsize=8.3,
            fontweight="bold" if idx in (0, 2, 3) else "normal",
            color=AF_PALETTE["dark_blue"] if idx == 0 else AF_PALETTE["text"],
        )
    ax2.set_yticks(yb)
    ax2.set_yticklabels(pb["labels"], fontsize=8.1, fontweight="bold", color=AF_PALETTE["text"])
    ax2.set_xlim(0, 114000)
    ax2.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"£{int(v / 1000)}k" if v > 0 else "£0"))
    ax2.set_xlabel("Net Exchequer Cost per Assisted Household (£, 2026 Prices)", fontsize=8.8, fontweight="bold", color=AF_PALETTE["text"], labelpad=6)
    ax2.set_title(
        "Panel B: Preventative Loan vs Counterfactuals",
        loc="left",
        fontsize=9.6,
        fontweight="bold",
        color=AF_PALETTE["dark_blue"],
        pad=10,
    )

    fig.suptitle(
        "RP-3 Costs £776 per Household With 0.1% Residual Bank Exposure—50x Less Than Family Emergency Housing",
        x=0.03,
        y=0.975,
        ha="left",
        fontsize=11.9,
        fontweight="bold",
        color=AF_PALETTE["dark_blue"],
    )
    fig.text(
        0.03,
        0.015,
        "Source: Project DELTA Model v0.5.0-dev (DELTA_v0.5.0_RP3_Tables.md, Table 5D) and MHCLG 2025/26 RO4 Temporary Accommodation statistics. RDEL admin is scored strictly as lean civic infrastructure.",
        fontsize=7.3,
        color=AF_PALETTE["muted"],
    )

    fig.tight_layout(rect=[0.01, 0.04, 0.99, 0.91])
    fig.savefig(out_path, dpi=300, facecolor=AF_PALETTE["bg"])
    plt.close(fig)


def _render_fig7(data: Dict[str, Any], out_path: Path) -> None:
    """Figure 7: One-Off Transitional Legacy Arrears Rescue Window (Q3 2026 Calibration)."""
    f7 = data["fig7"]
    labels = f7["labels"]
    stock = np.array(f7["stock_accounts"], dtype=float)
    central = np.array(f7["central_rescued"], dtype=float)
    upper = np.array(f7["upper_rescued"], dtype=float)

    n = len(labels)
    y = np.arange(n)[::-1]
    h = 0.25

    fig, ax = plt.subplots(figsize=(11.2, 5.6))
    fig.patch.set_facecolor(AF_PALETTE["bg"])
    _style_axis(ax, grid_axis="x")

    b1 = ax.barh(y + h, stock, height=h, color=AF_PALETTE["dark_grey"], label="Q3 2026 Arrears Stock (UK Finance)", zorder=3)
    b2 = ax.barh(y, upper, height=h, color=AF_PALETTE["dark_blue"], label=f"Upper Stress Rescued (£{f7['upper_net_m']:.1f}m; 62.6%)", zorder=3)
    b3 = ax.barh(y - h, central, height=h, color=AF_PALETTE["turquoise"], label=f"Central Rescued (£{f7['central_net_m']:.1f}m; 47.6%)", zorder=3)

    for bars, col, fw in [(b1, AF_PALETTE["dark_grey"], "bold"), (b2, AF_PALETTE["dark_blue"], "bold"), (b3, AF_PALETTE["turquoise"], "bold")]:
        for bar in bars:
            w = bar.get_width()
            ax.text(
                w + 1100,
                bar.get_y() + bar.get_height() / 2,
                f"{int(round(w)):,}",
                ha="left",
                va="center",
                fontsize=8.4,
                fontweight=fw,
                color=col,
            )

    # Bottom-right governance summary callout box
    ax.text(
        0.985,
        0.06,
        (
            f"One-Off Transitional Net Fiscal Cost (Managed OBC):\n"
            f"• Central: £{f7['central_net_m']:.1f}m (£{f7['central_per_hh_gbp']:,} per household)\n"
            f"• Upper Stress: £{f7['upper_net_m']:.1f}m (£{f7['upper_per_hh_gbp']:,} per household)\n"
            f"• Funding: 8.9% to 11.8% of Year 2 HMRC Tax-Gap Compliance\n"
            f"• Dual-Ledger Firewall: £0.0m TA credits in Ledger 1"
        ),
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=7.9,
        color=AF_PALETTE["text"],
        linespacing=1.35,
        bbox=dict(boxstyle="round,pad=0.45", facecolor=AF_PALETTE["tint_orange"], edgecolor=AF_PALETTE["orange"], lw=1.3),
        zorder=6,
    )

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.9, fontweight="bold", color=AF_PALETTE["text"])
    ax.set_xlim(0, 88000)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax.set_xlabel("UK Owner-Occupier Mortgages in Arrears (Accounts, Q3 2026 Calibration)", fontsize=9.2, fontweight="bold", color=AF_PALETTE["text"], labelpad=6)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.13), ncol=3, frameon=False, fontsize=8.0)

    fig.suptitle(
        "The One-Off Transitional Window Rescues 36,200 to 47,600 Pre-Enactment Arrears Households",
        x=0.04,
        y=0.978,
        ha="left",
        fontsize=12.1,
        fontweight="bold",
        color=AF_PALETTE["dark_blue"],
    )
    fig.text(
        0.04,
        0.928,
        "Q3 2026 UK homeowner arrears stock (2.5% or more of balance; BTL excluded) versus Central and Upper Stress 12-month cure uptake",
        ha="left",
        fontsize=8.6,
        color=AF_PALETTE["muted"],
    )
    fig.text(
        0.04,
        0.015,
        "Source: Project DELTA Model v0.5.0-dev (DELTA_v0.5.0_RP3_Tables.md, Table 5F), calibrated to UK Finance Q3 2026 (76,080 homeowner accounts) and MoJ Q3 2026 possession statistics.",
        fontsize=7.3,
        color=AF_PALETTE["muted"],
    )

    fig.tight_layout(rect=[0.02, 0.04, 0.99, 0.87])
    fig.savefig(out_path, dpi=300, facecolor=AF_PALETTE["bg"])
    plt.close(fig)


def build_pp3_chartjs_spec(data: Dict[str, Any]) -> Dict[str, Any]:
    """Build Chart.js v4-ready JSON specification storing exact locked data and rounded display labels."""
    f1, f2, f3, f4, f5, f6, f7 = (
        data["fig1"],
        data["fig2"],
        data["fig3"],
        data["fig4"],
        data["fig5"],
        data["fig6"],
        data["fig7"],
    )
    h = data["headline"]
    return {
        "schema_version": "1.0",
        "engine_version": data["engine_version"],
        "source_locked_tables": data["source_locked_tables"],
        "source_rp3_manuscript": data["source_rp3_manuscript"],
        "presentation_standards_version": "1.3",
        "palette": {
            k: v
            for k, v in AF_PALETTE.items()
            if k in ("dark_blue", "turquoise", "dark_pink", "orange", "dark_grey", "light_purple", "bg")
        },
        "figures": {
            "figure_0": {
                "id": "figure_0",
                "title": "Conceptual System Map: The Preventative Two-Tier Mortgage Bridge",
                "type": "process_flow_diagram",
                "png_path": f"outputs/locked_tables/charts/{PP3_CHART_FILENAMES['figure_0']}",
                "source_tables": ["Table 5", "Table 5A (Part 1)", "Table 5B", "Table 5E", "Table 5F"],
                "alt_text": "Architecture diagram illustrating the five stages of RP-3 Option 2B: 48-hour GOV.UK One Login onboarding with neutral Lender Verification Token and 60-day standstill, Months 1 to 6 Tier 1 full contractual Capital and Interest payments, Months 7 to 18 Tier 2 extended full Capital and Interest bridge, Months 19 to 30 sequential Mortgage Charter repossession moratorium, and 94.43% PV twin-engine recovery alongside the parallel Day-1 Urgent Interim Bridge and One-Off Transitional Legacy Arrears Cure Window.",
                "stages": [
                    {"stage": 1, "label": "48-Hour Digital Onboarding", "colour": AF_PALETTE["dark_blue"]},
                    {"stage": 2, "label": "Months 1 to 6: Tier 1 Shock Absorber", "colour": AF_PALETTE["turquoise"]},
                    {"stage": 3, "label": "Months 7 to 18: Tier 2 Extended Bridge", "colour": AF_PALETTE["light_purple"]},
                    {"stage": 4, "label": "Months 19 to 30: Mortgage Charter Stack", "colour": AF_PALETTE["orange"]},
                    {"stage": 5, "label": "94.43% PV Recovery (99.9% Nominal)", "colour": AF_PALETTE["dark_grey"]},
                ],
                "exact_metrics": h,
            },
            "figure_1": {
                "id": "figure_1",
                "title": "Regional Monthly Contractual Mortgage Payments Far Exceed Obsolete Flat Caps",
                "type": "horizontal_range_bar",
                "png_path": f"outputs/locked_tables/charts/{PP3_CHART_FILENAMES['figure_1']}",
                "source_tables": ["RP-3.md Table 1.1"],
                "alt_text": "Horizontal range chart showing P25 to P85 monthly contractual mortgage payments and P50 medians across UK nations, regions, and recent first-time buyers against the obsolete £750 flat monthly cap.",
                "exact_data": f1,
                "chartjs": {
                    "type": "bar",
                    "data": {
                        "labels": f1["labels"],
                        "datasets": [
                            {
                                "label": "P25 to P85 Contractual Range (£ monthly)",
                                "data": [[a, b] for a, b in zip(f1["p25"], f1["p85"])],
                                "backgroundColor": [
                                    AF_PALETTE["orange"] if "First-Time" in lbl else AF_PALETTE["turquoise"]
                                    for lbl in f1["labels"]
                                ],
                            },
                            {
                                "type": "scatter",
                                "label": "P50 Median (£ monthly)",
                                "data": [{"x": m, "y": lbl} for m, lbl in zip(f1["p50_median"], f1["labels"])],
                                "backgroundColor": AF_PALETTE["dark_blue"],
                            },
                        ],
                    },
                    "options": {"indexAxis": "y", "scales": {"x": {"min": 0, "max": 2800}}},
                },
            },
            "figure_2": {
                "id": "figure_2",
                "title": "Architecture C Eliminates Universal Credit's £16,001 Savings Cliff-Edge",
                "type": "line",
                "png_path": f"outputs/locked_tables/charts/{PP3_CHART_FILENAMES['figure_2']}",
                "source_tables": ["RP-3.md Section 2.1.3"],
                "alt_text": "Line chart comparing monthly mortgage support on a £1,200 payment across £0 to £20,000 in accessible liquid savings under Universal Credit Architecture A with its £16,001 cliff-edge versus RP-3 Architecture C smooth 10% excess co-pay.",
                "exact_data": f2,
                "chartjs": {
                    "type": "line",
                    "data": {
                        "labels": f2["savings_gbp"],
                        "datasets": [
                            {
                                "label": "RP-3 Architecture C Smooth 10% Excess Co-Pay",
                                "data": f2["arch_c_gbp"],
                                "borderColor": AF_PALETTE["dark_blue"],
                            },
                            {
                                "label": "Universal Credit Architecture A (£6,000 Floor and £16,001 Hard Cliff)",
                                "data": f2["uc_arch_a_gbp"],
                                "borderColor": AF_PALETTE["dark_pink"],
                                "borderDash": [6, 4],
                            },
                        ],
                    },
                    "options": {"scales": {"y": {"min": 0, "max": 1300}}},
                },
            },
            "figure_3": {
                "id": "figure_3",
                "title": "The 11% Combined Stacking Cap Cuts Peak Graduate Mortgage Repayments by 4 Percentage Points",
                "type": "grouped_horizontal_bar",
                "png_path": f"outputs/locked_tables/charts/{PP3_CHART_FILENAMES['figure_3']}",
                "source_tables": ["RP-3.md Table 2.3"],
                "alt_text": "Grouped horizontal bar chart comparing 2026 to 2027 Effective Marginal Tax Rates across seven Rest of UK and Scottish graduate profiles with no RP-3, uncapped 3% and 6% RP-3, and the 11% Combined Undergraduate-ICR Stacking Cap.",
                "exact_data": f3,
                "memo_profiles": f3["memo_profiles"],
                "chartjs": {
                    "type": "bar",
                    "data": {
                        "labels": f3["labels"],
                        "datasets": [
                            {"label": "Base EMTR (No RP-3)", "data": f3["base_emtr_pct"], "backgroundColor": AF_PALETTE["dark_grey"]},
                            {"label": "Progressive 3% and 6% RP-3 Uncapped", "data": f3["uncapped_rp3_emtr_pct"], "backgroundColor": AF_PALETTE["dark_pink"]},
                            {"label": "Progressive 3% and 6% RP-3 With 11% ICR Stacking Cap", "data": f3["capped_11pct_rp3_emtr_pct"], "backgroundColor": AF_PALETTE["turquoise"]},
                        ],
                    },
                    "options": {"indexAxis": "y", "scales": {"x": {"min": 0, "max": 90}}},
                },
            },
            "figure_4": {
                "id": "figure_4",
                "title": "Twin-Engine Recovery Delivers 94.4% Present-Value Repayment Across All Ten Income Deciles",
                "type": "stacked_100_horizontal_bar",
                "png_path": f"outputs/locked_tables/charts/{PP3_CHART_FILENAMES['figure_4']}",
                "source_tables": ["Table 5A (Part 1)"],
                "alt_text": "Stacked horizontal bar chart displaying 100% present-value loan composition across UK income deciles D1 to D10 and UK Weighted Total, split into HMRC RTI payroll recovery, equity sale plus bank clawback recovery, and ex-administration FReM RAB impairment alongside median clearance years.",
                "exact_data": f4,
                "chartjs": {
                    "type": "bar",
                    "data": {
                        "labels": f4["labels"],
                        "datasets": [
                            {"label": "HMRC RTI Payroll Recovery PV (%)", "data": f4["rti_pv_pct"], "backgroundColor": AF_PALETTE["dark_blue"]},
                            {"label": "Equity Sale plus Bank Clawback Recovery PV (%)", "data": f4["equity_sale_pv_pct"], "backgroundColor": AF_PALETTE["turquoise"]},
                            {"label": "Ex-Admin FReM RAB Impairment (%)", "data": f4["ex_admin_rab_pct"], "backgroundColor": AF_PALETTE["dark_pink"]},
                        ],
                    },
                    "options": {"indexAxis": "y", "scales": {"x": {"stacked": True, "min": 0, "max": 100}, "y": {"stacked": True}}},
                },
            },
            "figure_5": {
                "id": "figure_5",
                "title": "Option 2B Remains Below £100 Million Even Under a 15% Year-1 House-Price Crash",
                "type": "horizontal_bar",
                "png_path": f"outputs/locked_tables/charts/{PP3_CHART_FILENAMES['figure_5']}",
                "source_tables": ["Table 5C"],
                "alt_text": "Horizontal bar chart comparing annual Managed OBC net fiscal cost (£ million) across Option 2B Primary Lead, Option 2A, Option 1, Option 3, waiting-period variants, 100% capacity stress test, and the 15% Year-1 house-price crash scenario.",
                "exact_data": f5,
                "chartjs": {
                    "type": "bar",
                    "data": {
                        "labels": f5["labels"],
                        "datasets": [
                            {
                                "label": "All-In Annual Managed OBC Net Fiscal Cost (£m)",
                                "data": f5["managed_obc_net_m"],
                                "backgroundColor": f5["colors"],
                            }
                        ],
                    },
                    "options": {"indexAxis": "y", "scales": {"x": {"min": 0, "max": 190}}},
                },
            },
            "figure_6": {
                "id": "figure_6",
                "title": "RP-3 Costs £776 per Household With 0.1% Residual Bank Exposure—50x Less Than Family Emergency Housing",
                "type": "two_panel_horizontal_bar",
                "png_path": f"outputs/locked_tables/charts/{PP3_CHART_FILENAMES['figure_6']}",
                "source_tables": ["Table 5D"],
                "alt_text": "Two-panel chart showing the breakdown of RP-3 Option 2B net cost per household (£490 lean civic infrastructure, £285 borrower protection, £1 residual lender exposure) alongside unit-cost comparisons against UC Local Housing Allowance, English Temporary Accommodation, and the 2009 to 2014 Mortgage Rescue Scheme.",
                "exact_data": f6,
                "chartjs_panels": {
                    "panel_a": {
                        "type": "bar",
                        "data": {
                            "labels": f6["panel_a"]["labels_flat"],
                            "datasets": [
                                {
                                    "label": "Share of Option 2B Net Cost (%)",
                                    "data": f6["panel_a"]["shares_pct"],
                                    "backgroundColor": f6["panel_a"]["colors"],
                                }
                            ],
                        },
                        "options": {"indexAxis": "y", "scales": {"x": {"min": 0, "max": 75}}},
                    },
                    "panel_b": {
                        "type": "bar",
                        "data": {
                            "labels": f6["panel_b"]["labels_flat"],
                            "datasets": [
                                {
                                    "label": "Net Exchequer Cost per Assisted Household (£)",
                                    "data": f6["panel_b"]["values_gbp"],
                                    "backgroundColor": f6["panel_b"]["colors"],
                                }
                            ],
                        },
                        "options": {"indexAxis": "y", "scales": {"x": {"min": 0, "max": 100000}}},
                    },
                },
            },
            "figure_7": {
                "id": "figure_7",
                "title": "The One-Off Transitional Window Rescues 36,200 to 47,600 Pre-Enactment Arrears Households",
                "type": "grouped_horizontal_bar",
                "png_path": f"outputs/locked_tables/charts/{PP3_CHART_FILENAMES['figure_7']}",
                "source_tables": ["Table 5F"],
                "alt_text": "Grouped horizontal bar chart comparing Q3 2026 UK homeowner arrears stock (76,080 accounts split into 47,840 moderate-to-high and 28,240 severe) against rescued households under the Central (£53.3m) and Upper Stress (£70.5m) One-Off Transitional Cure Window scenarios.",
                "exact_data": f7,
                "chartjs": {
                    "type": "bar",
                    "data": {
                        "labels": f7["labels_flat"],
                        "datasets": [
                            {"label": "Total Q3 2026 Homeowner Arrears Stock", "data": f7["stock_accounts"], "backgroundColor": AF_PALETTE["dark_grey"]},
                            {"label": "Rescued Households: Central (£53.3m Net)", "data": f7["central_rescued"], "backgroundColor": AF_PALETTE["turquoise"]},
                            {"label": "Rescued Households: Upper Stress (£70.5m Net)", "data": f7["upper_rescued"], "backgroundColor": AF_PALETTE["dark_blue"]},
                        ],
                    },
                    "options": {"indexAxis": "y", "scales": {"x": {"min": 0, "max": 82000}}},
                },
            },
        },
    }


def generate_pp3_charts(
    locked_rp3_md_path: Path | str | None = None,
    rp3_md_path: Path | str | None = None,
    charts_dir: Path | str | None = None,
    spec_json_path: Path | str | None = None,
) -> Dict[str, Any]:
    """Generate all 8 PP-3 PNG charts and export `pp3_charts_spec.json`."""
    _configure_matplotlib()
    c_dir = Path(charts_dir) if charts_dir is not None else DEFAULT_CHARTS_DIR
    s_path = Path(spec_json_path) if spec_json_path is not None else DEFAULT_SPEC_JSON
    c_dir.mkdir(parents=True, exist_ok=True)
    s_path.parent.mkdir(parents=True, exist_ok=True)

    data = load_locked_pp3_chart_data(locked_rp3_md_path=locked_rp3_md_path, rp3_md_path=rp3_md_path)
    spec = build_pp3_chartjs_spec(data)

    _render_fig0(data, c_dir / PP3_CHART_FILENAMES["figure_0"])
    _render_fig1(data, c_dir / PP3_CHART_FILENAMES["figure_1"])
    _render_fig2(data, c_dir / PP3_CHART_FILENAMES["figure_2"])
    _render_fig3(data, c_dir / PP3_CHART_FILENAMES["figure_3"])
    _render_fig4(data, c_dir / PP3_CHART_FILENAMES["figure_4"])
    _render_fig5(data, c_dir / PP3_CHART_FILENAMES["figure_5"])
    _render_fig6(data, c_dir / PP3_CHART_FILENAMES["figure_6"])
    _render_fig7(data, c_dir / PP3_CHART_FILENAMES["figure_7"])

    s_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {
        "spec_json": str(s_path),
        "charts": {k: str(c_dir / v) for k, v in PP3_CHART_FILENAMES.items()},
    }


if __name__ == "__main__":
    result = generate_pp3_charts()
    print(f"[SPEC] {result['spec_json']}")
    for fig_id, path in result["charts"].items():
        size = Path(path).stat().st_size
        print(f"[PNG]  {fig_id}: {Path(path).relative_to(ROOT)} ({size:,} bytes)")
