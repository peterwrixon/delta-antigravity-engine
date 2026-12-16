#!/usr/bin/env python3
"""Deterministic 300-DPI Matplotlib & Chart.js Spec Generator for Project DELTA Pillar 1 (PP-1).

Reads exact locked series from:
  - `outputs/locked_tables/DELTA_v0.5.1_Locked_Tables.md` (Tables 1, 1A, 2, 2A, 2B, 6, 7)
  - `outputs/portfolio_b/DELTA_v0.5.1_Locked_Tables.md` (Table 1)

Outputs 300-DPI `#FFFFFF` single-axis-per-panel PNGs following
`manuscripts/PP-1/project_delta_pillar_1_matplotlib_chart_specifications.md` and
`config/presentation_standards.yaml` v1.3:
  - `outputs/locked_tables/charts/pp1_fig0_subsistence_architecture.png`
  - `outputs/locked_tables/charts/pp1_fig1_perimeter_bridge.png`
  - `outputs/locked_tables/charts/pp1_fig2_components_breakdown.png`
  - `outputs/locked_tables/charts/pp1_fig3_transport_and_epc.png`
  - `outputs/locked_tables/charts/pp1_fig4_fiscal_and_sensitivities.png`
  - `outputs/locked_tables/charts/pp1_fig5_ledger2_prevention.png`
  - `outputs/locked_tables/pp1_charts_spec.json`
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any, Dict, List, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PA_PLUS_MD = ROOT / "outputs" / "locked_tables" / "DELTA_v0.5.1_Locked_Tables.md"
DEFAULT_PB_MD = ROOT / "outputs" / "portfolio_b" / "DELTA_v0.5.1_Locked_Tables.md"
DEFAULT_CHARTS_DIR = ROOT / "outputs" / "locked_tables" / "charts"
DEFAULT_SPEC_JSON = ROOT / "outputs" / "locked_tables" / "pp1_charts_spec.json"

AF_PALETTE: Dict[str, str] = {
    "dark_blue": "#12436D",
    "turquoise": "#28A197",
    "dark_pink": "#801650",
    "orange": "#F46A25",
    "dark_grey": "#3D3D3D",
    "light_purple": "#A285D1",
    "mid_blue": "#5B84B1",
    "soft_teal": "#7FC8C2",
    "light_grey": "#9CA3AF",
    "soft_slate": "#F3F4F6",
    "tint_blue": "#EDF4FA",
    "tint_teal": "#EAF6F5",
    "tint_pink": "#F9EDF3",
    "tint_orange": "#FEF2EB",
    "grid": "#E5E7EB",
    "title": "#111827",
    "subtitle": "#4B5563",
    "axis": "#1F2937",
    "tick": "#374151",
    "source": "#6B7280",
    "bg": "#FFFFFF",
}


def _configure_matplotlib() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
            "figure.facecolor": AF_PALETTE["bg"],
            "axes.facecolor": AF_PALETTE["bg"],
            "savefig.facecolor": AF_PALETTE["bg"],
            "axes.edgecolor": AF_PALETTE["axis"],
            "axes.linewidth": 0.9,
            "xtick.color": AF_PALETTE["tick"],
            "ytick.color": AF_PALETTE["tick"],
        }
    )


def _num(cell: str) -> float:
    cleaned = cell.replace("*", "").replace("£", "").replace("%", "").replace(",", "").replace("+", "").strip()
    if cleaned in ("—", "-", "neg"):
        return 0.0
    return float(cleaned)


def _parse_markdown_tables_by_heading(md_text: str) -> Dict[str, Tuple[List[str], List[List[str]]]]:
    tables: Dict[str, Tuple[List[str], List[List[str]]]] = {}
    lines = md_text.splitlines()
    cur_heading = ""
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith("#"):
            cur_heading = s
            i += 1
            continue
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s|:-]+\|$", lines[i + 1].strip()):
            headers = [c.strip() for c in s.strip().strip("|").split("|")]
            rows: List[List[str]] = []
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            tables[cur_heading] = (headers, rows)
            continue
        i += 1
    return tables


def _find_table(tables: Dict[str, Tuple[List[str], List[List[str]]]], needle: str) -> Tuple[List[str], List[List[str]]]:
    for h, tbl in tables.items():
        if needle.lower() in h.lower():
            return tbl
    raise KeyError(f"Table matching {needle!r} not found")


def _style_axis(ax: plt.Axes, grid_axis: str = "y") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(AF_PALETTE["tick"])
    ax.spines["bottom"].set_color(AF_PALETTE["tick"])
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.set_axisbelow(True)
    ax.grid(axis=grid_axis, color=AF_PALETTE["grid"], linewidth=0.75, alpha=0.85, zorder=0)


def load_p1_chart_data() -> Dict[str, Any]:
    """Load and cross-verify exact Pillar 1 datasets from locked v0.5.1 tables."""
    pa_tables = _parse_markdown_tables_by_heading(DEFAULT_PA_PLUS_MD.read_text(encoding="utf-8"))
    pb_tables = _parse_markdown_tables_by_heading(DEFAULT_PB_MD.read_text(encoding="utf-8"))

    # Table 2A: DWP £87.65bn Perimeter Bridge
    _, t2a = _find_table(pa_tables, "Table 2A:")
    t2a_vals = [_num(r[1]) for r in t2a]
    assert len(t2a_vals) == 8
    dwp_total, ord_rep, uche, lcwra_carer, dis_child, cc, tp, residual = t2a_vals
    ret_other = round(dis_child + cc + tp, 2)
    assert (dwp_total, ord_rep, uche, lcwra_carer, ret_other, residual) == (87.65, 42.80, 26.20, 14.50, 4.15, 0.00)

    # Table 2: RP-1 Components 1-7
    _, t2 = _find_table(pa_tables, "2. RP-1 Universal Credit Components 1 to 7")
    comp_map = {r[0]: _num(r[3]) for r in t2}
    c1 = comp_map["Comp 1: Food, Care & Cleaning"]
    c2 = comp_map["Comp 2: 19C EHS Tenure-EPC Utilities & Digital (net PRS penalty)"]
    c3 = comp_map["Comp 3: Hybrid Circular Clothing"]
    c4 = comp_map["Comp 4: Geographically Responsive RUC21 Transport & 5-18 Passes"]
    c_rep = comp_map["Less: Matched Status Quo Ordinary UC Allowances Replaced (SA £29.8bn + Child £13.0bn)"]
    c5 = comp_map["Comp 5: Housing Security (Rebased on £26.2bn UCHE), CTR & Deposit Calls"]
    c6a = comp_map["Comp 6A: Essential Appliance Grants"]
    c6b = comp_map["Comp 6B: Appliance ICR Micro-Loan (D.99 PSNI / F.4 Asset)"]
    c7a = comp_map["Comp 7A: Voluntary Employment Hubs + D037 Residual Travel"]
    c7b = comp_map["Comp 7B: Hub Estate Retrofit Capex (Years 1-4)"]
    dhsc = comp_map["DHSC Pharmacy First & Maternity Passporting"]
    ret_sp = comp_map["Retained Specialist & Eroding Protection (LCWRA/Carer £14.5bn + DC £2.0bn + CC £0.8bn + TP £1.35bn)"]
    admin = comp_map["Delivery Administration Overhead"]
    net_pscbd_total = round(c1 + c2 + c3 + c4 + c5 + c7a + dhsc + admin + c6a + ret_sp + c_rep, 1)
    assert net_pscbd_total == 23.1 and round(c6b + c7b, 1) == 0.4

    # Table 2B: Comp 4 Transport Breakdown
    _, t2b = _find_table(pa_tables, "Table 2B:")
    t2b_outlays = [_num(r[3]) for r in t2b[:5]]
    assert [round(v, 2) for v in t2b_outlays] == [6.37, 0.68, 1.35, 0.14, 0.94]

    # Table 1 (PA+ and PB): Multi-horizon Ledger 1
    _, t1_pa = _find_table(pa_tables, "1. Ledger 1")
    _, t1_pb = _find_table(pb_tables, "1. Ledger 1")
    horizons = ["Yr 1", "Yr 5", "Yr 10", "Yr 15", "Yr 20", "Yr 25", "Yr 50"]
    pa_pscbd = [round(_num(r[4]), 1) for r in t1_pa]
    pa_psnb = [round(_num(r[5]), 1) for r in t1_pa]
    pb_pscbd = [round(_num(r[4]), 1) for r in t1_pb]
    assert pa_pscbd == [10.4, -2.1, -2.9, -3.1, -3.3, -3.0, -4.1]
    assert pa_psnb == [14.4, 10.2, -4.7, -4.3, -4.9, -5.1, -6.4]
    assert pb_pscbd == [10.2, -0.9, -1.7, -2.0, -2.2, -1.9, -3.0]

    # Table 6: Ledger 2 Conditional Pathways
    _, t6 = _find_table(pa_tables, "6. Ledger 2")
    l2_low = [round(abs(_num(r[1])), 1) for r in t6]
    l2_central = [round(abs(_num(r[2])), 1) for r in t6]
    l2_high = [round(abs(_num(r[3])), 1) for r in t6]
    ta_capped = [round(_num(r[4]), 2) for r in t6]
    assert l2_low == [0.6, 2.2, 3.4, 4.4, 5.1, 5.6, 6.0]
    assert l2_central == [1.8, 6.3, 9.8, 12.5, 14.7, 16.1, 17.1]
    assert l2_high == [2.7, 9.8, 15.1, 19.3, 22.8, 24.9, 26.5]
    assert ta_capped == [0.44, 1.62, 2.33, 2.63, 2.77, 2.82, 2.87]

    # Table 7: Civic-capacity hours
    _, t7 = _find_table(pa_tables, "7. Non-Monetised")
    low_hrs = [_num(r[1]) for r in t7]
    central_hrs = [_num(r[2]) for r in t7]
    high_hrs = [_num(r[3]) for r in t7]
    assert (low_hrs, central_hrs, high_hrs) == ([420.0, 1.2, 0.45], [980.0, 3.5, 1.2], [1600.0, 6.8, 2.1])

    return {
        "fig0": {
            "dwp_total": dwp_total,
            "ord_rep": ord_rep,
            "uche": uche,
            "specialist": round(lcwra_carer + ret_other, 2),
            "net_pscbd": net_pscbd_total,
            "yr5_pscbd_pa_plus": pa_pscbd[1],
        },
        "fig1": {
            "labels": [
                "DWP 2026–27\nGB UC Forecast",
                "Replaced Ordinary\nAllowances (SA+Child)",
                "Status Quo Housing\nElement (UCHE)",
                "LCWRA and\nCarer Element",
                "Disabled Child,\nChildcare and TP",
                "Unallocated\nResidual",
            ],
            "values": [dwp_total, -ord_rep, -uche, -lcwra_carer, -ret_other, residual],
            "bottoms": [0.00, 44.85, 18.65, 4.15, 0.00, 0.00],
            "heights": [dwp_total, ord_rep, uche, lcwra_carer, ret_other, residual],
        },
        "fig2": {
            "labels": [
                "Comp 1: Food, Care and Cleaning (£60/wk)",
                "Comp 2: 19°C Tenure-EPC Utilities (net PRS)",
                "Comp 4: RUC21 Transport and 5–18 Passes",
                "Comp 3: Hybrid Circular Clothing",
                "Comp 5: Housing Security (net of £26.2bn UCHE)",
                "Comp 7A: Voluntary Hubs and Residual Travel",
                "DHSC Pharmacy First and Maternity",
                "Delivery Administration Overhead",
                "Comp 6A: Essential Appliance Grants",
                "Retained Specialist Tier (£18.7bn symmetric)",
                "Less: Replaced Ordinary UC Allowances",
                "TOTAL Net Marginal PSCBD",
            ],
            "net_values": [c1, c2, c4, c3, c5, c7a, dhsc, admin, c6a, ret_sp, c_rep, net_pscbd_total],
        },
        "fig3": {
            "tenures": ["Social Rented\n(37.9% paid UC)", "Owner-Occupied\n(35.8% No-HE)", "Private Rented\n(24.4% paid UC)"],
            "epc_ac": [74.0, 53.0, 51.0],
            "epc_d": [24.0, 37.0, 37.0],
            "epc_eg": [2.0, 10.0, 12.0],
            "sub_comps": [
                "Urban Primary Adult\n(5.90m @ £1,080)",
                "Rural Primary Adult\n(0.80m @ £1,680)",
                "Filtered 5–18 Passes\n(2.94m @ £320)",
                "Urban Second Adult\n(0.97m @ £702)",
                "Rural Second Adult\n(0.13m @ £1,092)",
            ],
            "outlays": [6.37, 1.35, 0.94, 0.68, 0.14],
            "shares": [67.2, 14.2, 9.9, 7.2, 1.5],
        },
        "fig4": {
            "horizons": horizons,
            "pa_pscbd": pa_pscbd,
            "pa_psnb": pa_psnb,
            "pb_pscbd": pb_pscbd,
            "channels": [
                "RP-4 Tax Yield (±10–11%)",
                "Comp 1 High Basket (£66/wk)",
                "Macro Shock A (±20% Energy)",
                "Macro Shock B (+100bps)",
                "LHA 2024 Catch-Up",
                "Nil-Award Caseload (7.20m)",
                "CCS Energy Discount (0%)",
                "Comp 7A Voluntary Hubs",
                "In-Work Labour Supply",
                "Comp 4 Passes (5–15 vs 5–18)",
            ],
            "low_deltas": [-3.1, 0.0, -2.0, -0.9, 0.0, 0.6, 0.0, -0.6, -0.4, -0.12],
            "high_deltas": [3.4, 3.1, 2.0, 1.8, 1.6, 1.4, 1.15, 0.9, 0.5, 0.0],
        },
        "fig5": {
            "horizons": horizons,
            "l2_low": l2_low,
            "l2_central": l2_central,
            "l2_high": l2_high,
            "ta_capped": ta_capped,
            "streams": [
                "Household Coping and\nWelfare Admin Time",
                "Food Bank and Voluntary\nSector Staff Effort",
                "MPs and Constituency\nOffice Casework Hours",
            ],
            "low_hrs": low_hrs,
            "central_hrs": central_hrs,
            "high_hrs": high_hrs,
        },
    }


def _draw_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    facecolor: str,
    edgecolor: str,
    title: str,
    body: str = "",
    title_color: str = "#111827",
    body_color: str = "#374151",
    title_fs: float = 9.0,
    body_fs: float = 8.0,
    header_bar: str | None = None,
) -> None:
    patch = mpatches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.012,rounding_size=0.015",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=1.2,
        zorder=2,
    )
    ax.add_patch(patch)
    if header_bar:
        hbar = mpatches.FancyBboxPatch(
            (x, y + h - 0.055),
            w,
            0.055,
            boxstyle="round,pad=0.012,rounding_size=0.015",
            facecolor=header_bar,
            edgecolor=edgecolor,
            linewidth=1.0,
            zorder=3,
        )
        ax.add_patch(hbar)
        ax.text(x + w / 2, y + h - 0.027, title, ha="center", va="center", fontsize=title_fs, fontweight="bold", color="#FFFFFF", zorder=4)
        if body:
            ax.text(x + w / 2, y + (h - 0.055) / 2, body, ha="center", va="center", fontsize=body_fs, color=body_color, linespacing=1.30, zorder=4)
    else:
        if body:
            ax.text(x + w / 2, y + h * 0.65, title, ha="center", va="center", fontsize=title_fs, fontweight="bold", color=title_color, zorder=4)
            ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center", fontsize=body_fs, color=body_color, linespacing=1.25, zorder=4)
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=title_fs, fontweight="bold", color=title_color, linespacing=1.22, zorder=4)


def render_fig0(d: Dict[str, Any], out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(12.0, 6.4), dpi=300)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    fig.suptitle(
        "Reconciled Universal Credit Subsistence Floor: End-to-End Architecture",
        fontsize=13.0, fontweight="bold", color=AF_PALETTE["title"], x=0.03, y=0.965, ha="left",
    )
    fig.text(
        0.03, 0.915,
        "Zero-residual reconciliation of DWP's £87.65bn 2026–27 GB UC perimeter into Components 1 to 7 (6.70m paid households)",
        fontsize=9.8, color=AF_PALETTE["subtitle"], ha="left",
    )

    # Column Headers
    for cx, cw, lbl, col in (
        (0.015, 0.24, "1. Statutory 2026–27 Baseline", AF_PALETTE["dark_blue"]),
        (0.295, 0.415, "2. Modular Essentials (Comp 1 to 7)", AF_PALETTE["dark_blue"]),
        (0.75, 0.235, "3. Dual-Ledger Fiscal Guardrails", AF_PALETTE["dark_grey"]),
    ):
        ax.text(cx + cw / 2, 0.875, lbl, ha="center", va="center", fontsize=9.8, fontweight="bold", color=col)

    # Column 1 Boxes
    _draw_box(
        ax, 0.015, 0.67, 0.24, 0.16,
        facecolor=AF_PALETTE["tint_blue"], edgecolor=AF_PALETTE["dark_blue"],
        header_bar=AF_PALETTE["dark_blue"],
        title="DWP 2026–27 GB UC Perimeter",
        body=f"£{d['dwp_total']:.2f}bn Forecast\n6.70m paid HHs | £0.00bn residual",
        title_fs=8.5, body_fs=8.0,
    )
    _draw_box(
        ax, 0.015, 0.46, 0.24, 0.16,
        facecolor=AF_PALETTE["tint_pink"], edgecolor=AF_PALETTE["dark_pink"],
        title=f"Replaced Ordinary: -£{d['ord_rep']:.2f}bn",
        body="SA £29.80bn + Child £13.00bn\n(Replaced by Comp 1 to 4)",
        title_color=AF_PALETTE["dark_pink"], title_fs=8.4, body_fs=7.8,
    )
    _draw_box(
        ax, 0.015, 0.25, 0.24, 0.16,
        facecolor=AF_PALETTE["soft_slate"], edgecolor=AF_PALETTE["dark_grey"],
        title=f"Status Quo Housing: £{d['uche']:.2f}bn",
        body="UCHE base carried symmetrically\ninside Component 5 (+£3.3bn net)",
        title_color=AF_PALETTE["dark_grey"], title_fs=8.4, body_fs=7.8,
    )
    _draw_box(
        ax, 0.015, 0.04, 0.24, 0.16,
        facecolor=AF_PALETTE["tint_teal"], edgecolor=AF_PALETTE["turquoise"],
        title=f"Ringfenced Specialist: £{d['specialist']:.2f}bn",
        body="LCWRA, Carer, DC, CC and TP\n(£0.0bn marginal — untouched)",
        title_color=AF_PALETTE["dark_blue"], title_fs=8.4, body_fs=7.8,
    )

    # Column 2 Stacked Components (8 crisp cards)
    comp_items = [
        ("Comp 1: Food, Care and Cleaning (£60/wk) — £28.6bn", AF_PALETTE["tint_blue"], AF_PALETTE["dark_blue"], AF_PALETTE["dark_blue"]),
        ("Comp 2: 19°C Tenure-EPC Utilities (net PRS) — £15.2bn", AF_PALETTE["tint_blue"], AF_PALETTE["dark_blue"], AF_PALETTE["dark_blue"]),
        ("Comp 3: Hybrid Circular Clothing (£450/£480) — £6.1bn", AF_PALETTE["tint_blue"], AF_PALETTE["dark_blue"], AF_PALETTE["dark_blue"]),
        ("Comp 4: RUC21 Transport and 5–18 Passes — £9.5bn", AF_PALETTE["tint_blue"], AF_PALETTE["dark_blue"], AF_PALETTE["dark_blue"]),
        ("Comp 5: Housing (LHA 34th + 100% CTR) — +£3.3bn net", AF_PALETTE["tint_teal"], AF_PALETTE["turquoise"], AF_PALETTE["dark_blue"]),
        ("Comp 6: 48-Hr Appliances (6A £0.1bn; 6B £0.1bn PSNI)", AF_PALETTE["tint_orange"], AF_PALETTE["orange"], AF_PALETTE["dark_grey"]),
        ("Comp 7: Voluntary Hubs (7A £2.3bn; 7B £0.3bn PSNI)", AF_PALETTE["tint_orange"], AF_PALETTE["orange"], AF_PALETTE["dark_grey"]),
        ("DHSC Passporting (£0.5bn) and Delivery Admin (£0.3bn)", AF_PALETTE["soft_slate"], AF_PALETTE["dark_grey"], AF_PALETTE["dark_grey"]),
    ]
    y_top = 0.775
    step_y = 0.104
    for idx, (label, fc, ec, tc) in enumerate(comp_items):
        yy = y_top - idx * step_y
        _draw_box(
            ax, 0.295, yy, 0.415, 0.068,
            facecolor=fc, edgecolor=ec, title=label, title_color=tc, title_fs=7.8,
        )

    # Column 3 Guardrails
    _draw_box(
        ax, 0.75, 0.59, 0.235, 0.24,
        facecolor=AF_PALETTE["tint_blue"], edgecolor=AF_PALETTE["dark_blue"],
        header_bar=AF_PALETTE["dark_blue"],
        title="Net Marginal PSCBD",
        body=f"+£{d['net_pscbd']:.1f}bn / yr Steady State\n+£0.4bn / yr PSNI (Years 1–4)\n£0.00bn perimeter residual",
        title_fs=8.6, body_fs=8.0,
    )
    _draw_box(
        ax, 0.75, 0.31, 0.235, 0.22,
        facecolor=AF_PALETTE["tint_teal"], edgecolor=AF_PALETTE["turquoise"],
        header_bar=AF_PALETTE["turquoise"],
        title="Ledger 1 Tax Funding",
        body=f"Portfolio A+ (£30.7bn) / B (£29.6bn)\nYr 5 Post-Tax PSCBD: -£{abs(d['yr5_pscbd_pa_plus']):.1f}bn\n0% IT, NIC or VAT rises",
        title_fs=8.6, body_fs=7.9,
    )
    _draw_box(
        ax, 0.75, 0.04, 0.235, 0.21,
        facecolor=AF_PALETTE["tint_orange"], edgecolor=AF_PALETTE["orange"],
        header_bar=AF_PALETTE["orange"],
        title="Four Hard Red Lines",
        body="£0.0bn Ledger 2 in Ledger 1\n£0.0bn time-poverty monetised\n£18.65bn specialist untouched\nExplicit stopping point at floor",
        title_fs=8.6, body_fs=7.8,
    )

    # Connecting Arrows (Col 1 -> Col 2 -> Col 3)
    arrow_kw = dict(arrowstyle="-|>,head_width=0.3,head_length=0.5", lw=1.3, color=AF_PALETTE["dark_blue"])
    ax.annotate("", xy=(0.285, 0.68), xytext=(0.265, 0.54), arrowprops={**arrow_kw, "color": AF_PALETTE["dark_pink"], "connectionstyle": "arc3,rad=-0.06"})
    ax.annotate("", xy=(0.285, 0.39), xytext=(0.265, 0.33), arrowprops={**arrow_kw, "color": AF_PALETTE["dark_grey"]})
    ax.annotate("", xy=(0.285, 0.12), xytext=(0.265, 0.12), arrowprops={**arrow_kw, "color": AF_PALETTE["turquoise"]})

    ax.annotate("", xy=(0.740, 0.71), xytext=(0.720, 0.62), arrowprops={**arrow_kw, "connectionstyle": "arc3,rad=0.06"})
    ax.annotate("", xy=(0.740, 0.42), xytext=(0.720, 0.42), arrowprops={**arrow_kw, "color": AF_PALETTE["turquoise"]})
    ax.annotate("", xy=(0.740, 0.15), xytext=(0.720, 0.20), arrowprops={**arrow_kw, "color": AF_PALETTE["orange"], "connectionstyle": "arc3,rad=-0.06"})

    fig.text(
        0.03, 0.012,
        "Source: Project DELTA Fiscal Model v0.5.1 locked tables (Tables 2 and 2A) and RP-1 Section 1.4. Constant 2026 prices.",
        fontsize=8.0, style="italic", color=AF_PALETTE["source"],
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.20)
    plt.close(fig)


def render_fig1(d: Dict[str, Any], out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(10.5, 5.5), dpi=300)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.82, bottom=0.18)
    _style_axis(ax, "y")

    fig.suptitle(
        "Zero-Residual Decomposition of DWP's £87.65bn 2026–27 GB UC Perimeter",
        fontsize=13.0, fontweight="bold", color=AF_PALETTE["title"], x=0.03, y=0.955, ha="left",
    )
    fig.text(
        0.03, 0.89,
        "100% of statutory spending accounted for across 6.70 million paid households (£0.00bn unallocated residual)",
        fontsize=9.8, color=AF_PALETTE["subtitle"], ha="left",
    )

    x = np.arange(len(d["labels"]))
    colors = [
        AF_PALETTE["dark_blue"],
        AF_PALETTE["dark_pink"],
        AF_PALETTE["dark_grey"],
        AF_PALETTE["turquoise"],
        AF_PALETTE["turquoise"],
        AF_PALETTE["orange"],
    ]
    heights = d["heights"]
    bottoms = d["bottoms"]
    values = d["values"]

    # Draw visible residual baseline sliver at height 0.6 only visually or exact 0.00 line
    ax.bar(x, heights, bottom=bottoms, width=0.56, color=colors, zorder=3)
    ax.axhline(0.0, color=AF_PALETTE["axis"], linewidth=1.0, zorder=2)

    # Connector lines across waterfall steps
    step_levels = [87.65, 44.85, 18.65, 4.15, 0.00]
    for idx, lvl in enumerate(step_levels):
        ax.plot([x[idx] + 0.28, x[idx + 1] - 0.28], [lvl, lvl], color=AF_PALETTE["light_grey"], linestyle="--", linewidth=0.9, zorder=2)

    for xi, val, bot, hgt in zip(x, values, bottoms, heights):
        top_y = bot + hgt
        lbl = f"-£{abs(val):.2f}bn" if val < 0 else f"£{val:.2f}bn"
        ax.text(xi, top_y + 1.8, lbl, ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=AF_PALETTE["title"])

    ax.annotate(
        "Ringfenced Specialist Tier: £18.65bn\n(£0.0bn net marginal change)",
        xy=(3.5, 19.5), xytext=(3.8, 33.5),
        ha="center", va="center", fontsize=8.5, fontweight="bold", color=AF_PALETTE["dark_blue"],
        bbox=dict(boxstyle="round,pad=0.35", facecolor=AF_PALETTE["tint_teal"], edgecolor=AF_PALETTE["turquoise"], lw=1.0),
        arrowprops=dict(arrowstyle="->", color=AF_PALETTE["turquoise"], lw=1.2),
    )

    ax.set_ylim(0, 102)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_yticklabels(["£0bn", "£20bn", "£40bn", "£60bn", "£80bn", "£100bn"], fontsize=9.0)
    ax.set_xticks(x)
    ax.set_xticklabels(d["labels"], fontsize=8.6, fontweight="bold")
    ax.set_ylabel("£ billion (constant 2026 prices)", fontsize=10.0, fontweight="bold", color=AF_PALETTE["axis"])

    fig.text(
        0.03, 0.018,
        "Source: Project DELTA Fiscal Model v0.5.1 locked tables (Table 2A) and RP-1 Table 1.1. OBR Oct 2026 memo: £87.95bn.",
        fontsize=8.0, style="italic", color=AF_PALETTE["source"],
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.20)
    plt.close(fig)


def render_fig2(d: Dict[str, Any], out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(11.0, 6.5), dpi=300)
    fig.subplots_adjust(left=0.35, right=0.96, top=0.84, bottom=0.14)
    _style_axis(ax, "x")

    fig.suptitle(
        "Steady-State RP-1 Net Marginal Current Budget (PSCBD) by Component",
        fontsize=13.0, fontweight="bold", color=AF_PALETTE["title"], x=0.03, y=0.96, ha="left",
    )
    fig.text(
        0.03, 0.90,
        "Gross components minus £42.8bn replaced ordinary allowances yield +£23.1bn/yr Net Marginal PSCBD (constant 2026 prices)",
        fontsize=9.6, color=AF_PALETTE["subtitle"], ha="left",
    )

    y = np.arange(len(d["labels"]))[::-1]
    vals = d["net_values"]
    colors = [AF_PALETTE["dark_blue"]] * 9 + [AF_PALETTE["light_grey"], AF_PALETTE["dark_pink"], AF_PALETTE["turquoise"]]

    ax.axvline(0.0, color=AF_PALETTE["axis"], linewidth=1.0, zorder=3)
    ax.barh(y, vals, height=0.60, color=colors, zorder=3)

    for yi, v in zip(y, vals):
        if v > 0:
            ax.text(v + 0.65, yi, f"+£{v:.1f}bn", va="center", ha="left", fontsize=8.6, fontweight="bold", color=AF_PALETTE["title"])
        elif v < 0:
            ax.text(v - 0.65, yi, f"-£{abs(v):.1f}bn", va="center", ha="right", fontsize=8.6, fontweight="bold", color=AF_PALETTE["dark_pink"])
        else:
            ax.text(0.65, yi, "£0.0bn", va="center", ha="left", fontsize=8.6, fontweight="bold", color=AF_PALETTE["dark_grey"])

    ax.text(
        -26.0, 5.5,
        "Excluded PSNI (Years 1–4):\nComp 6B £0.1bn + Comp 7B £0.3bn\n= +£0.4bn/yr",
        ha="center", va="center", fontsize=8.3, fontweight="bold", color=AF_PALETTE["axis"],
        bbox=dict(boxstyle="round,pad=0.35", facecolor=AF_PALETTE["soft_slate"], edgecolor=AF_PALETTE["light_grey"], lw=0.9),
    )

    ax.set_xlim(-52.0, 35.5)
    ax.set_xticks([-50, -40, -30, -20, -10, 0, 10, 20, 30])
    ax.set_xticklabels(["-£50bn", "-£40bn", "-£30bn", "-£20bn", "-£10bn", "£0bn", "+£10bn", "+£20bn", "+£30bn"], fontsize=8.8)
    ax.set_yticks(y)
    ax.set_yticklabels(d["labels"], fontsize=8.6, fontweight="bold")
    ax.set_xlabel("Net Marginal PSCBD Impact (£ billion per year)", fontsize=10.0, fontweight="bold", color=AF_PALETTE["axis"])

    fig.text(
        0.03, 0.015,
        "Source: Project DELTA Fiscal Model v0.5.1 locked tables (Table 2) and RP-1 Table 1.2. 6.70 million paid UC households.",
        fontsize=8.0, style="italic", color=AF_PALETTE["source"],
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.20)
    plt.close(fig)


def render_fig3(d: Dict[str, Any], out_path: Path) -> None:
    fig = plt.figure(figsize=(12.5, 5.6), dpi=300)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.08], wspace=0.42, left=0.14, right=0.97, top=0.80, bottom=0.20)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])

    fig.suptitle(
        "Empirical Anchors for Utilities (Component 2) and Mobility (Component 4)",
        fontsize=13.0, fontweight="bold", color=AF_PALETTE["title"], x=0.03, y=0.955, ha="left",
    )
    fig.text(
        0.03, 0.895,
        "EHS 2024–25 tenure EPC splits enforce landlord thermal accountability (Panel A); RUC21 geography and youth filters lock Comp 4 at £9.48bn (Panel B).",
        fontsize=9.3, color=AF_PALETTE["subtitle"], ha="left",
    )

    # Panel A
    _style_axis(ax1, "x")
    y_t = np.arange(len(d["tenures"]))[::-1]
    ac = np.array(d["epc_ac"])
    band_d = np.array(d["epc_d"])
    eg = np.array(d["epc_eg"])

    ax1.barh(y_t, ac, height=0.52, color=AF_PALETTE["turquoise"], label="EPC Bands A–C", zorder=3)
    ax1.barh(y_t, band_d, left=ac, height=0.52, color=AF_PALETTE["orange"], label="EPC Band D", zorder=3)
    ax1.barh(y_t, eg, left=ac + band_d, height=0.52, color=AF_PALETTE["dark_pink"], label="EPC Bands E–G", zorder=3)

    for yi, a, dv, ev in zip(y_t, ac, band_d, eg):
        ax1.text(a / 2, yi, f"{a:.0f}%", va="center", ha="center", fontsize=8.6, fontweight="bold", color="#FFFFFF")
        ax1.text(a + dv / 2, yi, f"{dv:.0f}%", va="center", ha="center", fontsize=8.6, fontweight="bold", color="#FFFFFF")
        if ev >= 5:
            ax1.text(a + dv + ev / 2, yi, f"{ev:.0f}%", va="center", ha="center", fontsize=8.2, fontweight="bold", color="#FFFFFF")

    ax1.text(
        50, -0.58,
        "PRS Band D–G (49%) triggers £230–£1,200/yr landlord LHA clawback",
        ha="center", va="center", fontsize=8.1, fontweight="bold", color=AF_PALETTE["dark_pink"],
        bbox=dict(boxstyle="round,pad=0.25", facecolor=AF_PALETTE["tint_pink"], edgecolor=AF_PALETTE["dark_pink"], lw=0.8),
    )
    ax1.set_title("A. Tenure EPC Band Shares (EHS 2024–25)", fontsize=10.5, fontweight="bold", color=AF_PALETTE["title"], loc="left", pad=10)
    ax1.set_xlim(0, 100)
    ax1.set_ylim(-0.85, 2.55)
    ax1.set_xticks([0, 20, 40, 60, 80, 100])
    ax1.set_xticklabels(["0%", "20%", "40%", "60%", "80%", "100%"], fontsize=8.8)
    ax1.set_yticks(y_t)
    ax1.set_yticklabels(d["tenures"], fontsize=8.6, fontweight="bold")
    ax1.set_xlabel("Share of Dwellings (%)", fontsize=9.5, fontweight="bold", color=AF_PALETTE["axis"])
    ax1.legend(bbox_to_anchor=(0.48, -0.21), loc="upper center", ncol=3, frameon=False, fontsize=8.2)

    # Panel B
    _style_axis(ax2, "x")
    y_c = np.arange(len(d["sub_comps"]))[::-1]
    c_cols = [AF_PALETTE["dark_blue"], AF_PALETTE["turquoise"], AF_PALETTE["orange"], AF_PALETTE["mid_blue"], AF_PALETTE["soft_teal"]]
    ax2.barh(y_c, d["outlays"], height=0.56, color=c_cols, zorder=3)
    for yi, val, sh in zip(y_c, d["outlays"], d["shares"]):
        ax2.text(val + 0.14, yi, f"£{val:.2f}bn ({sh:.1f}%)", va="center", ha="left", fontsize=8.4, fontweight="bold", color=AF_PALETTE["title"])

    ax2.text(
        5.15, 0.35,
        "5–15 age sensitivity:\n£9.36bn (-£0.12bn)",
        ha="center", va="center", fontsize=8.1, fontweight="bold", color=AF_PALETTE["axis"],
        bbox=dict(boxstyle="round,pad=0.28", facecolor=AF_PALETTE["soft_slate"], edgecolor=AF_PALETTE["light_grey"], lw=0.8),
    )
    ax2.set_title("B. Comp 4 Transport Outlay (£9.48bn Lead)", fontsize=10.5, fontweight="bold", color=AF_PALETTE["title"], loc="left", pad=10)
    ax2.set_xlim(0, 8.4)
    ax2.set_xticks([0, 2, 4, 6, 8])
    ax2.set_xticklabels(["£0bn", "£2bn", "£4bn", "£6bn", "£8bn"], fontsize=8.8)
    ax2.set_yticks(y_c)
    ax2.set_yticklabels(d["sub_comps"], fontsize=8.4, fontweight="bold")
    ax2.set_xlabel("Annual Outlay (£ billion)", fontsize=9.5, fontweight="bold", color=AF_PALETTE["axis"])

    fig.text(
        0.03, 0.015,
        "Source: MHCLG EHS 2024–25 Ch. 2, Project DELTA Fiscal Model v0.5.1 (Table 2B) and RP-1 Tables 2.2A, 2.2B and 2.3.",
        fontsize=8.0, style="italic", color=AF_PALETTE["source"],
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.20)
    plt.close(fig)


def render_fig4(d: Dict[str, Any], out_path: Path) -> None:
    fig = plt.figure(figsize=(13.2, 5.9), dpi=300)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.12], wspace=0.45, left=0.07, right=0.97, top=0.81, bottom=0.18)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])

    fig.suptitle(
        "Consolidated Ledger 1 Trajectory and RP-1 Borrowing Sensitivities",
        fontsize=13.0, fontweight="bold", color=AF_PALETTE["title"], x=0.03, y=0.955, ha="left",
    )
    fig.text(
        0.03, 0.895,
        "Portfolio A+ delivers a -£2.1bn Year 5 current surplus and permanent -£4.7bn to -£6.4bn borrowing surpluses from Year 10 (Panel A).",
        fontsize=9.4, color=AF_PALETTE["subtitle"], ha="left",
    )

    # Panel A
    _style_axis(ax1, "y")
    x_h = np.arange(len(d["horizons"]))
    ax1.axhline(0.0, color=AF_PALETTE["axis"], linewidth=1.0, zorder=2)
    ax1.plot(x_h, d["pa_pscbd"], color=AF_PALETTE["dark_blue"], lw=2.2, marker="o", ms=5.8, label="Portfolio A+ Post-Tax PSCBD", zorder=4)
    ax1.plot(x_h, d["pa_psnb"], color=AF_PALETTE["turquoise"], lw=1.9, ls="--", marker="s", ms=5.2, label="Portfolio A+ Post-Tax PSNB", zorder=4)
    ax1.plot(x_h, d["pb_pscbd"], color=AF_PALETTE["light_purple"], lw=1.9, ls=":", marker="^", ms=5.6, label="Portfolio B Post-Tax PSCBD", zorder=4)

    ax1.annotate(
        "Yr 5 PSCBD: -£2.1bn",
        xy=(1.0, -2.1), xytext=(0.15, -5.8),
        ha="left", va="center", fontsize=8.2, fontweight="bold", color=AF_PALETTE["dark_blue"],
        arrowprops=dict(arrowstyle="->", color=AF_PALETTE["dark_blue"], lw=1.1),
    )
    ax1.annotate(
        "Yr 10 PSNB: -£4.7bn",
        xy=(2.0, -4.7), xytext=(2.85, -7.1),
        ha="left", va="center", fontsize=8.2, fontweight="bold", color=AF_PALETTE["turquoise"],
        arrowprops=dict(arrowstyle="->", color=AF_PALETTE["turquoise"], lw=1.1),
    )
    ax1.set_title("A. Consolidated Ledger 1 Balance (Years 1 to 50)", fontsize=10.5, fontweight="bold", color=AF_PALETTE["title"], loc="left", pad=10)
    ax1.set_ylim(-8.5, 17.5)
    ax1.set_yticks([-8, -4, 0, 4, 8, 12, 16])
    ax1.set_yticklabels(["-£8bn", "-£4bn", "£0bn", "+£4bn", "+£8bn", "+£12bn", "+£16bn"], fontsize=8.8)
    ax1.set_xticks(x_h)
    ax1.set_xticklabels(d["horizons"], fontsize=8.8, fontweight="bold")
    ax1.set_ylabel("Borrowing (+) / Surplus (-) (£ billion)", fontsize=9.6, fontweight="bold", color=AF_PALETTE["axis"])
    ax1.set_xlabel("Programme Horizon Year", fontsize=9.5, fontweight="bold", color=AF_PALETTE["axis"])
    ax1.legend(loc="upper right", frameon=True, facecolor=AF_PALETTE["bg"], edgecolor=AF_PALETTE["grid"], fontsize=8.1)

    # Panel B
    _style_axis(ax2, "x")
    y_s = np.arange(len(d["channels"]))[::-1]
    ax2.axvline(0.0, color=AF_PALETTE["axis"], linewidth=1.0, zorder=3)

    for yi, lo, hi in zip(y_s, d["low_deltas"], d["high_deltas"]):
        if lo < 0.0:
            ax2.barh(yi, lo, left=0.0, height=0.56, color=AF_PALETTE["turquoise"], zorder=3)
            lo_str = f"-£{abs(lo):.2f}bn" if abs(lo) == 0.12 else f"-£{abs(lo):.1f}bn"
            ax2.text(lo - 0.12, yi, lo_str, va="center", ha="right", fontsize=8.0, fontweight="bold", color=AF_PALETTE["turquoise"])
        if lo > 0.0 and hi > lo:
            # Pure one-sided positive range (Nil-Award +0.6 to +1.4)
            ax2.barh(yi, hi - lo, left=lo, height=0.56, color=AF_PALETTE["dark_pink"], zorder=3)
            ax2.text(hi + 0.12, yi, f"+£{lo:.1f} to +£{hi:.1f}bn", va="center", ha="left", fontsize=7.9, fontweight="bold", color=AF_PALETTE["dark_pink"])
        elif hi > 0.0:
            ax2.barh(yi, hi, left=0.0, height=0.56, color=AF_PALETTE["dark_pink"], zorder=3)
            hi_str = "+£1.15bn" if hi == 1.15 else f"+£{hi:.1f}bn"
            ax2.text(hi + 0.12, yi, hi_str, va="center", ha="left", fontsize=8.0, fontweight="bold", color=AF_PALETTE["dark_pink"])

    ax2.set_title("B. Annual Ledger 1 Sensitivity Bounds (£bn)", fontsize=10.5, fontweight="bold", color=AF_PALETTE["title"], loc="left", pad=10)
    ax2.set_xlim(-4.35, 4.45)
    ax2.set_xticks([-4, -2, 0, 2, 4])
    ax2.set_xticklabels(["-£4bn", "-£2bn", "£0bn", "+£2bn", "+£4bn"], fontsize=8.8)
    ax2.set_yticks(y_s)
    ax2.set_yticklabels(d["channels"], fontsize=8.2, fontweight="bold")
    ax2.set_xlabel("Delta vs Central Baseline (£ billion/yr)", fontsize=9.5, fontweight="bold", color=AF_PALETTE["axis"])

    fig.text(
        0.03, 0.015,
        "Source: Project DELTA Fiscal Model v0.5.1 locked tables (Tables 1 and 1A) and RP-1 Table 8.1. Constant 2026 prices.",
        fontsize=8.0, style="italic", color=AF_PALETTE["source"],
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.20)
    plt.close(fig)


def render_fig5(d: Dict[str, Any], out_path: Path) -> None:
    fig = plt.figure(figsize=(12.8, 5.8), dpi=300)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.12, 1.0], wspace=0.34, left=0.06, right=0.97, top=0.80, bottom=0.18)
    ax1 = fig.add_subplot(gs[0, 0])

    fig.suptitle(
        "Quarantined Ledger 2 Prevention Pathways and Unaggregated Civic-Capacity Streams",
        fontsize=13.0, fontweight="bold", color=AF_PALETTE["title"], x=0.03, y=0.955, ha="left",
    )
    fig.text(
        0.03, 0.895,
        "Conditional prevention pathways remain strictly excluded from Ledger 1 (£0.0bn); civic-capacity hours are never summed or monetised.",
        fontsize=9.4, color=AF_PALETTE["subtitle"], ha="left",
    )

    # Panel A
    _style_axis(ax1, "y")
    x_h = np.arange(len(d["horizons"]))
    ax1.fill_between(x_h, d["l2_low"], d["l2_high"], color=AF_PALETTE["dark_blue"], alpha=0.10, zorder=2)
    ax1.plot(x_h, d["l2_high"], color=AF_PALETTE["turquoise"], lw=1.8, ls="--", label="Conditional High Pathway", zorder=3)
    ax1.plot(x_h, d["l2_central"], color=AF_PALETTE["dark_blue"], lw=2.3, marker="o", ms=5.0, label="Conditional Central Pathway", zorder=4)
    ax1.plot(x_h, d["l2_low"], color=AF_PALETTE["dark_grey"], lw=1.6, ls=":", label="Conditional Low Pathway", zorder=3)
    ax1.plot(x_h, d["ta_capped"], color=AF_PALETTE["orange"], lw=2.0, marker="s", ms=4.8, label="Capped High TA (<= £2.93bn RO4)", zorder=4)
    ax1.axhline(2.93, color=AF_PALETTE["orange"], lw=1.1, ls=":", zorder=2)
    ax1.text(4.85, 3.35, "MHCLG RO4 Hard TA Cap (£2.93bn)", fontsize=7.9, fontweight="bold", color=AF_PALETTE["orange"], ha="center")

    ax1.set_title("A. Ledger 2 Pathways (£0.0bn Credited in Ledger 1)", fontsize=10.4, fontweight="bold", color=AF_PALETTE["title"], loc="left", pad=10)
    ax1.set_ylim(0, 30.0)
    ax1.set_yticks([0, 5, 10, 15, 20, 25, 30])
    ax1.set_yticklabels(["£0bn", "£5bn", "£10bn", "£15bn", "£20bn", "£25bn", "£30bn"], fontsize=8.8)
    ax1.set_xticks(x_h)
    ax1.set_xticklabels(d["horizons"], fontsize=8.8, fontweight="bold")
    ax1.set_ylabel("Potential Annual Fiscal Offset (£ billion)", fontsize=9.5, fontweight="bold", color=AF_PALETTE["axis"])
    ax1.set_xlabel("Programme Horizon Year", fontsize=9.5, fontweight="bold", color=AF_PALETTE["axis"])
    ax1.legend(loc="upper left", frameon=True, facecolor=AF_PALETTE["bg"], edgecolor=AF_PALETTE["grid"], fontsize=8.0)

    # Panel B: 3 independent-axis small-multiples rows
    sub_gs = gs[0, 1].subgridspec(3, 1, hspace=0.68)
    stream_specs = [
        ("Household Coping and Admin Time", d["low_hrs"][0], d["central_hrs"][0], d["high_hrs"][0], 1950.0, [0, 500, 1000, 1500], "980m hrs/yr (420m–1,600m)"),
        ("Food Bank and Voluntary Staff Effort", d["low_hrs"][1], d["central_hrs"][1], d["high_hrs"][1], 8.6, [0, 2, 4, 6, 8], "3.5m hrs/yr (1.2m–6.8m)"),
        ("MPs and Constituency Casework Hours", d["low_hrs"][2], d["central_hrs"][2], d["high_hrs"][2], 2.7, [0, 0.5, 1.0, 1.5, 2.0, 2.5], "1.2m hrs/yr (0.45m–2.1m)"),
    ]
    for r_idx, (st_lbl, lo, mid, hi, xmax, xticks, ann_txt) in enumerate(stream_specs):
        sax = fig.add_subplot(sub_gs[r_idx, 0])
        _style_axis(sax, "x")
        sax.plot([lo, hi], [0.0, 0.0], color=AF_PALETTE["light_purple"], lw=7.0, solid_capstyle="round", alpha=0.55, zorder=3)
        sax.scatter([mid], [0.0], color=AF_PALETTE["dark_blue"], marker="D", s=62, zorder=4)
        sax.text(mid, 0.25, ann_txt, ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=AF_PALETTE["dark_blue"])
        sax.set_xlim(0.0, xmax)
        sax.set_ylim(-0.45, 0.65)
        sax.set_yticks([])
        sax.set_xticks(xticks)
        sax.set_xticklabels([f"{t:g}m" for t in xticks], fontsize=8.2)
        sax.set_title(st_lbl, fontsize=9.0, fontweight="bold", color=AF_PALETTE["axis"], loc="left", pad=3)
        if r_idx == 0:
            sax.text(
                0.98, 1.38, "B. Unaggregated Civic-Capacity Streams  |  Ledger 1 Fiscal Credit: £0.0bn",
                transform=sax.transAxes, ha="right", va="bottom", fontsize=9.8, fontweight="bold", color=AF_PALETTE["title"],
            )
        if r_idx == 2:
            sax.set_xlabel("Annual Hours Reclaimed (millions — independent scales, never summed)", fontsize=9.0, fontweight="bold", color=AF_PALETTE["axis"])

    fig.text(
        0.03, 0.015,
        "Source: Project DELTA Fiscal Model v0.5.1 locked tables (Tables 6 and 7) and RP-1 Tables 5.1 and 6.1. Strictly excluded from Ledger 1.",
        fontsize=8.0, style="italic", color=AF_PALETTE["source"],
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.20)
    plt.close(fig)


def generate_p1_charts(charts_dir: Path = DEFAULT_CHARTS_DIR, spec_path: Path = DEFAULT_SPEC_JSON) -> Dict[str, str]:
    _configure_matplotlib()
    data = load_p1_chart_data()
    out_files = {
        "pp1_fig0_subsistence_architecture": charts_dir / "pp1_fig0_subsistence_architecture.png",
        "pp1_fig1_perimeter_bridge": charts_dir / "pp1_fig1_perimeter_bridge.png",
        "pp1_fig2_components_breakdown": charts_dir / "pp1_fig2_components_breakdown.png",
        "pp1_fig3_transport_and_epc": charts_dir / "pp1_fig3_transport_and_epc.png",
        "pp1_fig4_fiscal_and_sensitivities": charts_dir / "pp1_fig4_fiscal_and_sensitivities.png",
        "pp1_fig5_ledger2_prevention": charts_dir / "pp1_fig5_ledger2_prevention.png",
    }
    render_fig0(data["fig0"], out_files["pp1_fig0_subsistence_architecture"])
    render_fig1(data["fig1"], out_files["pp1_fig1_perimeter_bridge"])
    render_fig2(data["fig2"], out_files["pp1_fig2_components_breakdown"])
    render_fig3(data["fig3"], out_files["pp1_fig3_transport_and_epc"])
    render_fig4(data["fig4"], out_files["pp1_fig4_fiscal_and_sensitivities"])
    render_fig5(data["fig5"], out_files["pp1_fig5_ledger2_prevention"])

    spec_payload = {
        "schema_version": "1.0",
        "engine_version": "0.5.1",
        "publication_tag": "v0.5.2",
        "palette": AF_PALETTE,
        "charts": {
            key: {"png": str(path.relative_to(ROOT)), "data": data[f"fig{idx}"]}
            for idx, (key, path) in enumerate(out_files.items())
        },
    }
    spec_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(json.dumps(spec_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, p in out_files.items():
        print(f"[P1 CHART] {k}: {p.relative_to(ROOT)} ({p.stat().st_size:,} bytes)")
    print(f"[P1 SPEC]  {spec_path.relative_to(ROOT)} ({spec_path.stat().st_size:,} bytes)")
    return {k: str(v) for k, v in out_files.items()}


if __name__ == "__main__":
    generate_p1_charts()
