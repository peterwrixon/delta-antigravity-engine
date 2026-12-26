#!/usr/bin/env python3
"""Native-A4 (7.2 in @ 400 DPI) Matplotlib Chart Generator for Project DELTA Explainers (EX-1-1 to EX-1-5).

Designed specifically to print at ~1:1 physical A4 scale (7.05 in text column width),
ensuring every axis tick, bar label, and process card reads cleanly at caption scale
(~8.0-8.6pt on paper) with crisp 400 DPI anti-aliased detail.

Reads and verifies locked numerical series directly from:
  - `outputs/locked_tables/DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md` (Tables 2, 6, 7)
  - `manuscripts/RP-1/RP-1.md` (Tables 2.2B and 3.2)

Generates 10 PNGs in `outputs/locked_tables/charts/`:
  1. `ex1_1_delivery_neutrality_flow.png`
  2. `ex1_1_budget_waterfall.png`
  3. `ex1_2_19c_landlord_loop.png`
  4. `ex1_2_epc_heating_and_penalties.png`
  5. `ex1_3_48hr_onboarding_and_fallback.png`
  6. `ex1_3_debt_deduction_composition.png`
  7. `ex1_4_three_stage_appliance_portal.png`
  8. `ex1_4_appliance_economics_and_recovery.png`
  9. `ex1_5_ledger2_and_reclaimed_time.png`
 10. `ex1_5_hub_waves_and_estate_taper.png`
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import StrMethodFormatter

ROOT = Path(__file__).resolve().parent.parent
LOCKED_MD = ROOT / "outputs" / "locked_tables" / "DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md"
RP1_MD = ROOT / "manuscripts" / "RP-1" / "RP-1.md"
CHARTS_DIR = ROOT / "outputs" / "locked_tables" / "charts"

NAVY = "#12436D"
NAVY_ALT = "#1B365D"
TEAL = "#0E6B74"
TEAL_BRIGHT = "#28A197"
STEEL = "#2C5E8A"
BURGUNDY = "#8C2D41"
BURGUNDY_ALT = "#801650"
AMBER = "#C88A1E"
AMBER_BRIGHT = "#D97706"
ORANGE = "#F46A25"
PURPLE = "#A285D1"
SLATE = "#3D3D3D"
MUTED = "#4A5568"
GREY_BAR = "#B1B4B6"
BORDER = "#CBD5E0"
GRID = "#E2E8F0"


def _configure_matplotlib() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
            "savefig.facecolor": "#FFFFFF",
            "axes.edgecolor": "#94A3B8",
            "axes.linewidth": 0.9,
            "xtick.color": "#1F2937",
            "ytick.color": "#1F2937",
        }
    )


def _extract_markdown_table(text: str, heading_prefix: str) -> List[List[str]]:
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        if line.strip().startswith("#") and heading_prefix in line:
            j = idx + 1
            while j < len(lines) and not lines[j].strip().startswith("|"):
                j += 1
            if j + 2 >= len(lines):
                break
            rows: List[List[str]] = []
            k = j + 2
            while k < len(lines) and lines[k].strip().startswith("|"):
                rows.append([c.strip() for c in lines[k].strip().strip("|").split("|")])
                k += 1
            return rows
    raise ValueError(f"Table heading not found: {heading_prefix}")


def _num(cell: str) -> float:
    cleaned = cell.replace("*", "").replace("£", "").replace("%", "").replace(",", "").replace("+", "").strip()
    if cleaned in ("—", "-", "neg"):
        return 0.0
    return float(cleaned)


def _clean_int(cell: str) -> int:
    return int(re.sub(r"[£,*kWh\s]", "", cell))


def load_locked_data() -> Dict[str, object]:
    """Load and assert all locked series from DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md and RP-1.md."""
    locked_txt = LOCKED_MD.read_text(encoding="utf-8")
    rp1_txt = RP1_MD.read_text(encoding="utf-8")

    # Table 2: Pillar 1 Universal Credit Components 1 to 7
    t2_rows = _extract_markdown_table(locked_txt, "2. RP-1 Universal Credit Components 1 to 7")
    comp_net = {r[0].replace("**", "").strip(): _num(r[3]) for r in t2_rows}
    c1 = comp_net["Comp 1: Food, Care and Cleaning (Lifecycle Child Consumables Schedule)"]
    c2 = comp_net["Comp 2: 19°C EHS Tenure-EPC Utilities and Digital (net PRS penalty)"]
    c3 = comp_net["Comp 3: Hybrid Circular Clothing"]
    c4 = comp_net["Comp 4: Geographically Responsive RUC21 Transport and 5-18 Passes"]
    c_rep = comp_net["Less: Matched Status Quo Ordinary UC Allowances Replaced (SA £29.8bn + Child £13.0bn)"]
    c5 = comp_net["Comp 5: Housing Security (Rebased on £26.2bn UCHE), CTR and Deposit Calls"]
    c6a = comp_net["Comp 6A: Essential Appliance Grants"]
    c7a = comp_net["Comp 7A: Voluntary Employment Hubs + Residual Hub Travel"]
    dhsc = comp_net["DHSC Pharmacy First and Maternity Passporting"]
    admin = comp_net["Delivery Administration Overhead"]
    assert (c1, c2, c3, c4, c_rep) == (31.9, 15.2, 6.1, 9.5, -42.8)
    other_net = round(c5 + c7a + dhsc + admin + c6a, 1)
    assert other_net == 6.5
    total_net = round(c1 + c2 + c3 + c4 + c_rep + other_net, 1)
    assert total_net == 26.4

    # Table 6: Ledger 2 Conditional Pathways
    t6 = _extract_markdown_table(locked_txt, "6. Ledger 2")
    l2_low = [round(abs(_num(r[1])), 1) for r in t6]
    l2_central = [round(abs(_num(r[2])), 1) for r in t6]
    l2_high = [round(abs(_num(r[3])), 1) for r in t6]
    ta_capped = [round(_num(r[4]), 2) for r in t6]
    assert l2_low == [0.6, 2.2, 3.4, 4.4, 5.1, 5.6, 6.0]
    assert l2_central == [1.8, 6.3, 9.8, 12.5, 14.7, 16.1, 17.1]
    assert l2_high == [2.7, 9.8, 15.1, 19.3, 22.8, 24.9, 26.5]
    assert ta_capped == [0.44, 1.62, 2.33, 2.63, 2.77, 2.82, 2.87]

    # Table 7: Civic-capacity streams
    t7 = _extract_markdown_table(locked_txt, "7. Non-Monetised")
    low_hrs = [_num(r[1]) for r in t7]
    central_hrs = [_num(r[2]) for r in t7]
    high_hrs = [_num(r[3]) for r in t7]
    assert (low_hrs, central_hrs, high_hrs) == ([420.0, 1.2, 0.45], [980.0, 3.5, 1.2], [1600.0, 6.8, 2.1])

    # RP-1 Table 2.2B (EPC Bands A-G)
    t22b = _extract_markdown_table(rp1_txt, "Table 2.2B:")[:7]
    epc_kwh = [_clean_int(r[2]) for r in t22b]
    epc_net_cost = [_clean_int(r[4]) for r in t22b]
    epc_penalty = [_clean_int(r[5]) for r in t22b]
    assert epc_kwh == [5600, 7300, 9600, 13000, 16000, 21000, 26000]
    assert epc_net_cost == [1900, 2000, 2200, 2400, 2700, 3000, 3400]
    assert epc_penalty == [0, 0, 0, 230, 510, 850, 1200]

    # RP-1 Table 3.2 (Hub estate)
    t32 = _extract_markdown_table(rp1_txt, "Table 3.2:")
    assert len(t32) == 9 and "45,000" in t32[0][1] and "150,000" in t32[8][1] and "30,000" in t32[8][3]

    return {
        "c1": c1, "c2": c2, "c3": c3, "c4": c4, "c_rep": c_rep,
        "other_net": other_net, "total_net": total_net,
        "l2_low": l2_low, "l2_central": l2_central, "l2_high": l2_high, "ta_capped": ta_capped,
        "low_hrs": low_hrs, "central_hrs": central_hrs, "high_hrs": high_hrs,
        "epc_kwh": epc_kwh, "epc_net_cost": epc_net_cost, "epc_penalty": epc_penalty,
    }


def _save(fig: plt.Figure, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=400, bbox_inches="tight", pad_inches=0.12, facecolor="#FFFFFF")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 1. EX-1-1 Fig 1: Delivery Neutrality Flow + Bottom Stopping Point Banner
# ---------------------------------------------------------------------------
def render_ex1_1_flow(out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 4.45), dpi=400)
    fig.subplots_adjust(left=0.0, right=1.0, top=1.0, bottom=0.0)
    ax.set_xlim(0.0, 100.0)
    ax.set_ylim(0.0, 64.0)
    ax.axis("off")

    ax.text(
        1.0, 61.6,
        "Delivery Neutrality: Matching Five Physical Needs to the Lowest-Cost UK Mode",
        fontsize=9.4, fontweight="bold", color=NAVY_ALT, ha="left", va="top",
    )
    ax.text(
        1.0, 57.8,
        "Testing cash vs. bulk procurement strictly net of card and admin costs across 6.70m UC households",
        fontsize=7.8, color=MUTED, ha="left", va="top",
    )

    headers = [
        (1.0, 30.0, "1. Physical Need", NAVY_ALT),
        (34.0, 32.0, "2. Net-Cost Market Test", SLATE),
        (69.0, 30.0, "3. Winning UK Mode", TEAL),
    ]
    for hx, hw, htxt, hcol in headers:
        pill = mpatches.FancyBboxPatch(
            (hx, 51.0), hw, 3.8,
            boxstyle="round,pad=0.25,rounding_size=0.6",
            facecolor=hcol, edgecolor=hcol, zorder=3,
        )
        ax.add_patch(pill)
        ax.text(hx + hw / 2, 52.9, htxt, fontsize=8.6, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)

    rows = [
        (42.4, "Food, Care and Cleaning", "£60/wk + Lifecycle Child (£31.9bn)", "2.5%–3.5% grocer margins;\n3%–4% card fees cost more"),
        (34.8, "Rural Mobility (12%)", "£1,680/yr (804k rural HHs)", "No buses on rural routes;\nlocal motoring cash needed"),
        (27.2, "Clothing and Uniforms", "£450 adult / £480 child (£6.1bn)", "Full vouchers cost ~£7.8bn;\ncircular saves £1.7bn/yr"),
        (19.6, "Urban Transit (88%)", "£1,080/yr + 2.94m child passes", "High fixed city networks;\nITSO saves 20%–40% bulk"),
        (12.0, "19°C Energy and Digital", "£15.2bn/yr net (water + FTTP)", "~7% retail cap overheads;\n2%–3% discount breaks even"),
    ]
    rh = 6.2
    for ry, rtitle, rmetric, rtest in rows:
        c1 = mpatches.FancyBboxPatch((1.0, ry), 30.0, rh, boxstyle="round,pad=0.2,rounding_size=0.6", facecolor="#FFFFFF", edgecolor=BORDER, lw=1.0, zorder=2)
        ax.add_patch(c1)
        ax.add_patch(mpatches.Rectangle((1.0, ry), 0.9, rh, facecolor=NAVY_ALT, edgecolor="none", zorder=3))
        ax.text(2.6, ry + rh * 0.67, rtitle, fontsize=8.0, fontweight="bold", color=NAVY_ALT, ha="left", va="center", zorder=4)
        ax.text(2.6, ry + rh * 0.27, rmetric, fontsize=7.6, color=TEAL, fontweight="bold", ha="left", va="center", zorder=4)

        c2 = mpatches.FancyBboxPatch((34.0, ry), 32.0, rh, boxstyle="round,pad=0.2,rounding_size=0.6", facecolor="#F8FAFC", edgecolor=BORDER, lw=1.0, zorder=2)
        ax.add_patch(c2)
        ax.text(50.0, ry + rh / 2, rtest, fontsize=7.6, color="#1F2937", ha="center", va="center", linespacing=1.22, zorder=4)

        ax.annotate("", xy=(33.7, ry + rh / 2), xytext=(31.3, ry + rh / 2), arrowprops=dict(arrowstyle="-|>,head_width=0.3,head_length=0.45", lw=1.2, color="#64748B"))

    modes = [
        (34.8, 13.8, TEAL, "#E6F4F5", "MODE A: UNRESTRICTED CASH", "Faster Payments + CCS £0-fee\nrural/disabled delivery covenant.\nLowest cost, zero checkout stigma.", [42.4 + rh / 2, 34.8 + rh / 2]),
        (27.2, 6.2, AMBER, "#FDF6E7", "MODE B: HYBRID + CIRCULAR", "CCS 0%-fee essentials card + £200\nVinted/charity cash (2.5x–2.7x).", [27.2 + rh / 2]),
        (12.0, 13.8, STEEL, "#EBF3F9", "MODE C: DIRECT BULK PIPES", "ITSO smart passes (Oyster/Bee) +\nSec. 36 direct meter payments and\nBand D–G landlord efficiency charge.", [19.6 + rh / 2, 12.0 + rh / 2]),
    ]
    for my, mh, bcol, fcol, mtitle, mbody, ys in modes:
        ax.add_patch(mpatches.FancyBboxPatch((69.0, my), 30.0, mh, boxstyle="round,pad=0.2,rounding_size=0.7", facecolor=fcol, edgecolor=bcol, lw=1.4, zorder=2))
        hh = 2.6
        ax.add_patch(mpatches.FancyBboxPatch((69.0, my + mh - hh), 30.0, hh, boxstyle="round,pad=0.2,rounding_size=0.5", facecolor=bcol, edgecolor=bcol, zorder=3))
        ax.text(84.0, my + mh - hh / 2, mtitle, fontsize=7.9, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)
        ax.text(84.0, my + (mh - hh) / 2, mbody, fontsize=7.6, color="#1F2937", ha="center", va="center", linespacing=1.22, zorder=4)
        for sy in ys:
            ax.annotate("", xy=(68.7, sy), xytext=(66.3, sy), arrowprops=dict(arrowstyle="-|>,head_width=0.3,head_length=0.45", lw=1.4, color=bcol))

    # Full-Width Bottom Explicit Stopping Point Banner
    ax.add_patch(mpatches.FancyBboxPatch((1.0, 3.8), 98.0, 6.2, boxstyle="round,pad=0.2,rounding_size=0.6", facecolor="#F9ECEF", edgecolor=BURGUNDY, lw=1.6, zorder=2))
    ax.add_patch(mpatches.FancyBboxPatch((1.0, 3.8), 21.5, 6.2, boxstyle="round,pad=0.2,rounding_size=0.5", facecolor=BURGUNDY, edgecolor=BURGUNDY, zorder=3))
    ax.text(11.75, 6.9, "EXPLICIT\nSTOPPING POINT", fontsize=7.9, fontweight="bold", color="#FFFFFF", ha="center", va="center", linespacing=1.18, zorder=4)
    ax.text(
        24.2, 6.9,
        "Physical adequacy only (Comps 1–5); leisure, alcohol and luxury spending excluded.\nSingle 55% taper >£450/£710 Two-Tier WA; £0.00 future NHS/council gains upfront.",
        fontsize=7.3, fontweight="bold", color="#3F1D26", ha="left", va="center", linespacing=1.35, zorder=4,
    )

    ax.text(
        1.0, 0.8,
        "Source: Project DELTA Fiscal Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md) and Policy Paper 1. Constant 2026 prices.",
        fontsize=7.3, style="italic", color=MUTED, ha="left", va="bottom",
    )
    _save(fig, out_path)


# ---------------------------------------------------------------------------
# 2. EX-1-1 Fig 2: Left-to-Right Whole-Floor Budget Waterfall (£bn/yr)
# ---------------------------------------------------------------------------
def render_ex1_1_waterfall(d: Dict[str, object], out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 3.80), dpi=400)
    fig.subplots_adjust(left=0.095, right=0.985, top=0.78, bottom=0.20)

    fig.text(
        0.02, 0.96,
        "Whole-Floor Budget Reconciliation: From Gross Components to +£26.4bn Net",
        fontsize=9.4, fontweight="bold", color=NAVY_ALT, ha="left", va="top",
    )
    fig.text(
        0.02, 0.895,
        "Matched steady-state annual day-to-day bridge (£ billion, constant 2026 prices; zero hidden residual)",
        fontsize=7.8, color=MUTED, ha="left", va="top",
    )

    c1, c2, c4, c3 = d["c1"], d["c2"], d["c4"], d["c3"]  # type: ignore[assignment]
    c_rep, other_net, total_net = d["c_rep"], d["other_net"], d["total_net"]  # type: ignore[assignment]

    labels = [
        "Comp 1\nFood",
        "Comp 2\nEnergy",
        "Comp 4\nTransit",
        "Comp 3\nClothing",
        "Replaced\nOrd. UC",
        "Housing,\nHubs etc.",
        "TOTAL Net\nDay-to-Day",
    ]
    b1 = 0.0
    b2 = c1
    b3 = b2 + c2
    b4 = b3 + c4
    top_gross = b4 + c3        # 62.7
    after_rep = top_gross + c_rep  # 19.9
    final_tot = after_rep + other_net  # 26.4

    bottoms = [b1, b2, b3, b4, after_rep, after_rep, 0.0]
    heights = [c1, c2, c4, c3, abs(c_rep), other_net, total_net]
    bar_cols = [NAVY, NAVY, NAVY, NAVY, BURGUNDY, STEEL, TEAL]
    val_texts = [f"+£{c1:.1f}bn", f"+£{c2:.1f}bn", f"+£{c4:.1f}bn", f"+£{c3:.1f}bn", f"-£{abs(c_rep):.1f}bn", f"+£{other_net:.1f}bn", f"+£{total_net:.1f}bn"]

    x = np.arange(len(labels))
    w = 0.62
    ax.bar(x, heights, bottom=bottoms, width=w, color=bar_cols, zorder=3)

    # Connector plateaus
    plateaus = [b2, b3, b4, top_gross, after_rep, final_tot]
    for idx, py in enumerate(plateaus):
        ax.plot([idx + w / 2, idx + 1 - w / 2], [py, py], color="#64748B", linestyle=":", linewidth=1.0, zorder=2)

    ax.set_ylim(0, 72)
    ax.set_yticks([0, 15, 30, 45, 60])
    ax.set_yticklabels(["£0bn", "£15bn", "£30bn", "£45bn", "£60bn"], fontsize=8.2)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.0, fontweight="bold")
    ax.set_ylabel("Annual Budget (£bn)", fontsize=8.4, color=SLATE)
    ax.grid(axis="y", color=GRID, linewidth=0.7, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    for idx, (bot, h, txt, col) in enumerate(zip(bottoms, heights, val_texts, bar_cols)):
        if idx == 4:
            ax.text(idx, bot + h / 2, txt, ha="center", va="center", fontsize=8.2, fontweight="bold", color="#FFFFFF", zorder=4)
        else:
            ax.text(idx, bot + h + 1.4, txt, ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=col, zorder=4)

    # Callout positioned strictly right of Bar 5 (x >= 4.48, above Bars 6 & 7)
    callout = (
        "Untouched Baseline:\n"
        "• Specialist: £18.65bn\n"
        "• Housing: £26.20bn\n"
        "• CapEx (6B+7B): +£0.4bn\n"
        "Grouped +£6.5bn = Comp 5\n"
        "+3.3, 7A +2.3, NHS +0.5,\n"
        "Admin +0.3, 6A +0.1bn"
    )
    ax.text(
        6.44, 69.0, callout,
        ha="right", va="top", fontsize=7.1, color="#1F2937", linespacing=1.26,
        bbox=dict(boxstyle="round,pad=0.30", facecolor="#F8FAFC", edgecolor=BORDER, lw=1.0),
        zorder=4,
    )

    fig.text(
        0.02, 0.015,
        "Source: Project DELTA Fiscal Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md, Table 2) and RP-1 Table 1.2.",
        fontsize=7.3, style="italic", color=MUTED, ha="left", va="bottom",
    )
    _save(fig, out_path)


# ---------------------------------------------------------------------------
# 3. EX-1-2 Fig 1: 19C Meter Matching & Landlord Charge Loop (Native A4 7.2 in)
# ---------------------------------------------------------------------------
def render_ex1_2_loop(out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 3.10), dpi=400)
    fig.subplots_adjust(left=0.0, right=1.0, top=1.0, bottom=0.0)
    ax.set_xlim(0.0, 12.0)
    ax.set_ylim(0.0, 5.2)
    ax.axis("off")

    ax.text(0.15, 5.02, "How 19°C Direct Meter Payments and the Landlord Charge Work", fontsize=9.4, fontweight="bold", color=NAVY_ALT, ha="left", va="top")
    ax.text(0.15, 4.58, "Automated 4-step loop protecting tenants upfront while incentivising EPC Band C upgrades", fontsize=7.8, color=MUTED, ha="left", va="top")

    steps = [
        (0.15, 1.55, 2.65, 2.30, NAVY_ALT, "#EEF2F7", "1. Address Lookup", "12-digit OS UPRN\nidentifies exact\nhome and meter\n(MPAN and MPRN)"),
        (3.15, 1.55, 2.65, 2.30, NAVY_ALT, "#EEF2F7", "2. Physics Engine", "EPC Register plus\nMet Office 18-region\nweather sets exact\n19°C kWh quota"),
        (6.15, 1.55, 2.65, 2.30, TEAL, "#E6F4F4", "3. Meter Protected", "100% direct meter\npay sent upfront\nvia Section 36\n(DEA 2017 rail)"),
        (9.15, 1.55, 2.70, 2.30, BURGUNDY, "#F9ECEF", "4. Landlord Charge", "Band D–G excess\n(£230–£1,200/yr)\ndeducted from\ndirect LHA rent"),
    ]
    for sx, sy, sw, sh, col, fill, stitle, sbody in steps:
        ax.add_patch(mpatches.FancyBboxPatch((sx, sy), sw, sh, boxstyle="round,pad=0.08,rounding_size=0.14", facecolor=fill, edgecolor=col, lw=1.5, zorder=2))
        ax.add_patch(mpatches.FancyBboxPatch((sx, sy + sh - 0.50), sw, 0.50, boxstyle="round,pad=0.08,rounding_size=0.12", facecolor=col, edgecolor=col, zorder=3))
        ax.text(sx + sw / 2, sy + sh - 0.25, stitle, fontsize=8.4, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)
        ax.text(sx + sw / 2, sy + (sh - 0.50) / 2, sbody, fontsize=7.9, color="#1F2937", ha="center", va="center", linespacing=1.28, zorder=4)

    for x0, x1 in ((2.86, 3.09), (5.86, 6.09), (8.86, 9.09)):
        ax.annotate("", xy=(x1, 2.70), xytext=(x0, 2.70), arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.45", lw=1.7, color=SLATE))

    ax.plot([10.50, 10.50, 4.48], [1.45, 0.78, 0.78], linestyle="--", color=AMBER_BRIGHT, lw=1.6, zorder=2)
    ax.annotate("", xy=(4.48, 1.45), xytext=(4.48, 0.78), arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.45", linestyle="--", lw=1.6, color=AMBER_BRIGHT), zorder=3)
    ax.text(
        7.35, 0.78,
        "Commercial incentive: Upgrade to Band C (£7,040 mean) → Charge drops to £0/yr",
        fontsize=7.7, fontweight="bold", color="#92400E", ha="center", va="center",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#FEF5E7", edgecolor=AMBER_BRIGHT, lw=1.2), zorder=5,
    )

    ax.text(0.15, 0.14, "Source: Project DELTA Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md), MHCLG EHS 2024–25, and RP-1 Table 2.2B.", fontsize=7.2, style="italic", color=MUTED, ha="left", va="bottom")
    _save(fig, out_path)


# ---------------------------------------------------------------------------
# 4. EX-1-2 Fig 2: EPC Heating & Penalties (2x1 Vertical Stack, 7.2 in @ 400 DPI)
# ---------------------------------------------------------------------------
def render_ex1_2_epc(d: Dict[str, object], out_path: Path) -> None:
    bands = ["Band A", "Band B", "Band C\n(Target)", "Band D", "Band E", "Band F", "Band G"]
    kwh = d["epc_kwh"]  # type: ignore[assignment]
    net_cost = d["epc_net_cost"]  # type: ignore[assignment]
    penalty = d["epc_penalty"]  # type: ignore[assignment]

    fig = plt.figure(figsize=(7.2, 4.55), dpi=400)
    ax1 = fig.add_axes([0.115, 0.565, 0.86, 0.275])
    ax2 = fig.add_axes([0.115, 0.125, 0.86, 0.295])

    fig.text(0.02, 0.965, "Building Physics Drives a Fourfold Energy Gap and Landlord Energy-Efficiency Charge", fontsize=9.4, fontweight="bold", color=NAVY_ALT, ha="left", va="top")
    fig.text(0.02, 0.918, "Delivered 19°C heating demand, blended net utility cost (water and FTTP), and PRS charges", fontsize=7.8, color=MUTED, ha="left", va="top")

    x = np.arange(len(bands))
    w = 0.54

    # Panel A
    ax1.bar(x, kwh, width=w, color=[TEAL] * 3 + [NAVY_ALT] * 4, zorder=3)
    ax1.set_title("A. Delivered 19°C Heating Energy (kWh/yr) and Blended Net Utility Cost", fontsize=8.4, fontweight="bold", color=NAVY_ALT, loc="left", pad=6)
    ax1.set_ylim(0, 36000)
    ax1.set_xticks(x)
    ax1.set_xticklabels(bands, fontsize=8.0, fontweight="bold")
    ax1.set_ylabel("Energy (kWh/yr)", fontsize=8.2, color=SLATE)
    ax1.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax1.tick_params(axis="y", labelsize=8.0)
    ax1.grid(axis="y", color=GRID, lw=0.7, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    for idx, (val, cost) in enumerate(zip(kwh, net_cost)):
        col = TEAL if idx < 3 else NAVY_ALT
        ax1.text(idx, val + 650, f"{val:,}\n(£{cost:,})", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=col, linespacing=1.18)

    # Panel B
    ax2.bar(x, penalty, width=w, color=[TEAL] * 3 + [AMBER_BRIGHT, AMBER_BRIGHT, BURGUNDY, BURGUNDY], zorder=3)
    ax2.set_title("B. Automated PRS Landlord Energy-Efficiency Charge (£/yr)", fontsize=8.4, fontweight="bold", color=NAVY_ALT, loc="left", pad=6)
    ax2.set_ylim(0, 1500)
    ax2.set_xticks(x)
    ax2.set_xticklabels(bands, fontsize=8.0, fontweight="bold")
    ax2.set_ylabel("Charge (£/yr)", fontsize=8.2, color=SLATE)
    ax2.yaxis.set_major_formatter(StrMethodFormatter("£{x:,.0f}"))
    ax2.tick_params(axis="y", labelsize=8.0)
    ax2.grid(axis="y", color=GRID, lw=0.7, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.axvline(2.5, color="#94A3B8", linestyle="--", lw=1.2, zorder=2)
    ax2.text(
        2.65, 1320,
        "Bands D–G: excess heating cost\ndeducted automatically from LHA",
        fontsize=7.9, style="italic", color=SLATE, ha="left", va="center",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="#F8FAFC", edgecolor=BORDER),
    )
    for idx, val in enumerate(penalty):
        if val == 0:
            ax2.text(idx, 35, "£0", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=TEAL)
        else:
            col = "#B45309" if idx <= 4 else BURGUNDY
            ax2.text(idx, val + 42, f"£{val:,}", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=col)

    fig.text(
        0.02, 0.015,
        "Source: Project DELTA Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md), MHCLG EHS 2024–25, and RP-1 Table 2.2B.",
        fontsize=7.3, style="italic", color=MUTED, ha="left", va="bottom",
    )
    _save(fig, out_path)


# ---------------------------------------------------------------------------
# 5. EX-1-3 Fig 1: 2x2 Grid Onboarding & Fallback Pipeline (Native A4 7.2 in)
# ---------------------------------------------------------------------------
def render_ex1_3_onboarding(out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 4.05), dpi=400)
    fig.subplots_adjust(left=0.0, right=1.0, top=1.0, bottom=0.0)
    ax.set_xlim(0.0, 100.0)
    ax.set_ylim(0.0, 56.0)
    ax.axis("off")

    ax.text(1.5, 54.6, "Project DELTA T+48h Automated Onboarding and 30-Second Fallback", fontsize=9.4, fontweight="bold", color=NAVY, ha="left", va="top")
    ax.text(1.5, 51.2, "Live UK statutory gateways replace the five-week wait — with zero-clawback cash proxies if an API lags", fontsize=7.8, color=SLATE, ha="left", va="top")

    cards = [
        (1.5, 29.8, 45.0, 17.5, NAVY, "#EEF2F7", "1. Identity Verification",
         "• GOV.UK One Login (<2 min NFC passport scan)\n• OR Walk-In Assisted-Digital Hubs (Jobcentres,\n  Post Offices, libraries) for 6% offline cohort\n• Verifies identity via DWP CIS + activates card"),
        (53.5, 29.8, 45.0, 17.5, NAVY, "#EEF2F7", "2. Live Statutory APIs",
         "• Digital Economy Act Part 5 single consent token\n• HMRC Accrual RTI apportions pay to days worked\n• DWP CIS + NHS Spine auto-enrols Pharmacy First\n• 60-sec Open Banking + 12-digit OS UPRN lookup"),
        (1.5, 9.2, 45.0, 17.5, ORANGE, "#FEF2EB", "3. 30-Second Fallback Net",
         "• Hard 30-second upstream API timeout rule\n• If any database lags or EPC missing: pay never stops\n• Auto-pays Provisional Median Cash Proxy (T+48h)\n• 14-day background check; zero claimant clawback"),
        (53.5, 9.2, 45.0, 17.5, TEAL_BRIGHT, "#EAF6F5", "4. T+48h Disbursal",
         "• Non-repayable 14-day grant via Faster Payments\n• 0% in-benefit debt freeze on Components 1 to 5\n• Automated 7-day Mandatory Review at higher rate\n• Free appeal to independent HMCTS Adjudicator"),
    ]
    for sx, sy, sw, sh, hcol, fcol, stitle, sbody in cards:
        ax.add_patch(mpatches.FancyBboxPatch((sx, sy), sw, sh, boxstyle="round,pad=0.25,rounding_size=0.8", facecolor=fcol, edgecolor=hcol, lw=1.5, zorder=2))
        ax.add_patch(mpatches.FancyBboxPatch((sx, sy + sh - 3.6), sw, 3.6, boxstyle="round,pad=0.25,rounding_size=0.7", facecolor=hcol, edgecolor=hcol, zorder=3))
        ax.text(sx + sw / 2, sy + sh - 1.8, stitle, fontsize=8.6, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)
        ax.text(sx + 1.4, sy + sh - 4.7, sbody, fontsize=7.8, color="#1F2937", ha="left", va="top", linespacing=1.34, zorder=4)

    # Arrow 1 -> 2
    ax.annotate("", xy=(53.0, 38.5), xytext=(47.0, 38.5), arrowprops=dict(arrowstyle="-|>,head_width=0.45,head_length=0.6", lw=1.8, color=NAVY))
    # Stepped connector 2 -> 3 cleanly inside the y=26.9..29.6 corridor
    ax.plot([76.0, 76.0, 24.0], [29.5, 28.2, 28.2], color=NAVY, lw=1.6, zorder=3)
    ax.annotate("", xy=(24.0, 27.0), xytext=(24.0, 28.2), arrowprops=dict(arrowstyle="-|>,head_width=0.4,head_length=0.55", lw=1.6, color=NAVY), zorder=3)
    # Arrow 3 -> 4
    ax.annotate("", xy=(53.0, 17.9), xytext=(47.0, 17.9), arrowprops=dict(arrowstyle="-|>,head_width=0.45,head_length=0.6", lw=1.8, color=NAVY))

    # Bottom Safeguard Banner
    ax.add_patch(mpatches.FancyBboxPatch((1.5, 3.4), 97.0, 4.0, boxstyle="round,pad=0.2,rounding_size=0.5", facecolor="#F3F5F7", edgecolor=BORDER, lw=1.0, zorder=2))
    ax.add_patch(mpatches.Rectangle((1.5, 3.4), 1.0, 4.0, facecolor=NAVY, edgecolor="none", zorder=3))
    ax.text(
        50.8, 5.4,
        "Phase 0 (M1–6): Day-1 relief on DWP rails  |  200% Green Book IT Optimism Bias (£140m base → £420m ceiling)",
        fontsize=7.3, fontweight="bold", color=SLATE, ha="center", va="center", zorder=4,
    )

    ax.text(1.5, 0.7, "Source: Project DELTA Research Paper 1 (RP-1, Section 2.1); Digital Economy Act 2017 Part 5 (s.35 and s.36).", fontsize=7.2, style="italic", color=MUTED, ha="left", va="bottom")
    _save(fig, out_path)


# ---------------------------------------------------------------------------
# 6. EX-1-3 Fig 2: Debt Deduction Composition (Native A4 7.2 in @ 400 DPI)
# ---------------------------------------------------------------------------
def render_ex1_3_debt_trap(out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 3.65), dpi=400)
    fig.subplots_adjust(left=0.24, right=0.61, top=0.71, bottom=0.21)

    fig.text(0.02, 0.96, "What Drives the 47% Universal Credit Debt-Deduction Trap?", fontsize=9.4, fontweight="bold", color=NAVY, ha="left", va="top")
    fig.text(0.02, 0.902, "Share of active deductions (GB, Aug 2026) and Project DELTA root-cause fixes", fontsize=7.8, color=SLATE, ha="left", va="top")
    fig.text(
        0.02, 0.835,
        "47% of caseload (3.3m families)  |  £53/mo mean  |  £2.10bn/yr annualised",
        fontsize=7.9, fontweight="bold", color=BURGUNDY_ALT, ha="left", va="top",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="#F3F5F7", edgecolor=BURGUNDY_ALT, lw=1.0),
    )

    categories = [
        "Third-party arrears\n(Rent, utility, CT)",
        "Central govt debts\n(Crisis, Tax Credits)",
        "Waiting-period loans\n(UC Advances)",
    ]
    shares = [11, 23, 32]
    colors = [ORANGE, NAVY, BURGUNDY_ALT]
    fixes = [
        ("Comp 5 LHA + Comp 2", "100% CTR, LHA 34th + direct\n19°C meter pay"),
        ("Comp 6 + PAYE rail", "48h repair + £310 OEM;\n3% PAYE (>£24.5k/yr)"),
        ("T+48h Onboarding", "Non-repayable 14-day grant\nends 5-week wait"),
    ]
    y = np.arange(len(categories))
    ax.barh(y, shares, height=0.52, color=colors, zorder=3)
    ax.set_xlim(0, 44)
    ax.set_xticks([0, 10, 20, 30, 40])
    ax.set_xticklabels(["0%", "10%", "20%", "30%", "40%"], fontsize=8.0)
    ax.set_yticks(y)
    ax.set_yticklabels(categories, fontsize=8.0, fontweight="bold", color="#1F2937")
    ax.set_xlabel("Share of Deducting Households (%)", fontsize=8.2, color=SLATE)
    ax.grid(axis="x", color=GRID, lw=0.7, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)

    for idx, (val, (ftitle, fbody)) in enumerate(zip(shares, fixes)):
        ax.text(val + 1.0, idx, f"{val}%", ha="left", va="center", fontsize=8.4, fontweight="bold", color=NAVY)
        ax.plot([1.06, 1.06], [idx - 0.30, idx + 0.30], color=TEAL_BRIGHT, lw=2.6, transform=ax.get_yaxis_transform(), clip_on=False)
        ax.text(1.10, idx + 0.10, ftitle, transform=ax.get_yaxis_transform(), clip_on=False, fontsize=8.0, fontweight="bold", color=NAVY, ha="left", va="bottom")
        ax.text(1.10, idx + 0.05, fbody, transform=ax.get_yaxis_transform(), clip_on=False, fontsize=7.4, color=SLATE, ha="left", va="top", linespacing=1.18)

    fig.text(
        0.02, 0.065,
        "Note: Shares of deducting households; households may hold multiple deduction types. At April 2025's 15% cap, 21% sit at 15% (£63.74/mo) and 3% face >15%.",
        fontsize=7.0, color=SLATE, ha="left",
    )
    fig.text(0.02, 0.015, "Source: DWP Universal Credit Deductions Statistics (Nov 2026) and RP-1 Section 1.2.", fontsize=7.2, style="italic", color=MUTED, ha="left")
    _save(fig, out_path)


# ---------------------------------------------------------------------------
# 7. EX-1-4 Fig 1: Three-Stage Appliance Portal (Native A4 7.2 in @ 400 DPI)
# ---------------------------------------------------------------------------
def render_ex1_4_portal(out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 3.80), dpi=400)
    fig.subplots_adjust(left=0.0, right=1.0, top=1.0, bottom=0.0)
    ax.set_xlim(0.0, 100.0)
    ax.set_ylim(0.0, 54.0)
    ax.axis("off")

    ax.text(1.0, 52.6, "Component 6: Three-Stage Circular-Economy Appliance Portal", fontsize=9.4, fontweight="bold", color=NAVY_ALT, ha="left", va="top")
    ax.text(1.0, 49.2, "Handling 800,000–860,000 annual breakdowns and unfurnished moves (~12% of paid UC households)", fontsize=7.8, color=MUTED, ha="left", va="top")

    # Stage 1
    ax.add_patch(mpatches.FancyBboxPatch((1.0, 13.5), 26.2, 31.0, boxstyle="round,pad=0.25,rounding_size=0.8", facecolor="#EEF2F7", edgecolor=NAVY_ALT, lw=1.5, zorder=2))
    ax.add_patch(mpatches.FancyBboxPatch((1.0, 39.8), 26.2, 4.7, boxstyle="round,pad=0.25,rounding_size=0.7", facecolor=NAVY_ALT, edgecolor=NAVY_ALT, zorder=3))
    ax.text(14.1, 42.15, "STAGE 1: 48h REPAIR", fontsize=8.1, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)
    ax.text(2.0, 37.8, "• CCS engineer in 48h\n• £95 grant (+£35 rural)\n• Fixes 55% (440k–480k)\n• 12-mo warranty (+4–6y)", fontsize=7.6, color="#1A202C", ha="left", va="top", linespacing=1.35, zorder=4)
    ax.add_patch(mpatches.FancyBboxPatch((2.0, 15.0), 24.2, 4.5, boxstyle="round,pad=0.2,rounding_size=0.6", facecolor="#008080", edgecolor="#008080", zorder=3))
    ax.text(14.1, 17.25, "Diverts 27k–29k t e-waste", fontsize=7.4, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)

    # Arrow 1 -> 2 (wide 8.6-unit gap so 45% BER sits cleanly inside)
    ax.annotate("", xy=(35.6, 29.0), xytext=(27.7, 29.0), arrowprops=dict(arrowstyle="-|>,head_width=0.4,head_length=0.55", lw=1.8, color=AMBER_BRIGHT))
    ax.text(31.65, 31.8, "45%\nWrite-Off\n(BER)", fontsize=6.9, fontweight="bold", color="#B45309", ha="center", va="bottom", linespacing=1.18)

    # Stage 2
    ax.add_patch(mpatches.FancyBboxPatch((36.1, 13.5), 27.6, 31.0, boxstyle="round,pad=0.25,rounding_size=0.8", facecolor="#E6F4F4", edgecolor="#008080", lw=1.5, zorder=2))
    ax.add_patch(mpatches.FancyBboxPatch((36.1, 39.8), 27.6, 4.7, boxstyle="round,pad=0.25,rounding_size=0.7", facecolor="#008080", edgecolor="#008080", zorder=3))
    ax.text(49.9, 42.15, "STAGE 2: £310 A-RATED", fontsize=8.1, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)
    ax.text(37.2, 37.8, "• BER code or empty move\n  (~110k–120k moves/yr)\n• £310 OEM (38% off £500)\n• ~580k–630k units/yr", fontsize=7.6, color="#1A202C", ha="left", va="top", linespacing=1.35, zorder=4)
    ax.add_patch(mpatches.FancyBboxPatch((37.2, 15.0), 25.4, 4.5, boxstyle="round,pad=0.2,rounding_size=0.6", facecolor=NAVY_ALT, edgecolor=NAVY_ALT, zorder=3))
    ax.text(49.9, 17.25, "Recycled + 180–260 kWh cut", fontsize=7.3, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)

    # Split 2 -> 3A / 3B
    ax.annotate("", xy=(69.6, 37.2), xytext=(64.4, 31.0), arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.5", lw=1.6, color=NAVY_ALT, connectionstyle="arc3,rad=0.1"))
    ax.annotate("", xy=(69.6, 20.8), xytext=(64.4, 27.0), arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.5", lw=1.6, color=AMBER_BRIGHT, connectionstyle="arc3,rad=-0.1"))

    # Stage 3A
    ax.add_patch(mpatches.FancyBboxPatch((70.0, 30.2), 29.0, 14.3, boxstyle="round,pad=0.2,rounding_size=0.7", facecolor="#EEF2F7", edgecolor=NAVY_ALT, lw=1.5, zorder=2))
    ax.add_patch(mpatches.FancyBboxPatch((70.0, 40.2), 29.0, 4.3, boxstyle="round,pad=0.2,rounding_size=0.6", facecolor=NAVY_ALT, edgecolor=NAVY_ALT, zorder=3))
    ax.text(84.5, 42.35, "3A: 100% GRANT", fontsize=7.9, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)
    ax.text(71.2, 38.6, "• LCWRA and carers (~40%)\n• + all Stage 1 repairs\n• £0.1bn/yr day-to-day", fontsize=7.5, color="#1A202C", ha="left", va="top", linespacing=1.30, zorder=4)

    # Stage 3B
    ax.add_patch(mpatches.FancyBboxPatch((70.0, 13.5), 29.0, 14.3, boxstyle="round,pad=0.2,rounding_size=0.7", facecolor="#FEF5E7", edgecolor=AMBER_BRIGHT, lw=1.5, zorder=2))
    ax.add_patch(mpatches.FancyBboxPatch((70.0, 23.5), 29.0, 4.3, boxstyle="round,pad=0.2,rounding_size=0.6", facecolor=AMBER_BRIGHT, edgecolor=AMBER_BRIGHT, zorder=3))
    ax.text(84.5, 25.65, "3B: DEFERRED LOAN", fontsize=7.9, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)
    ax.text(71.2, 21.9, "• Other claimants (~60%)\n• £0 <£24.5k; 3% PAYE >£24.5k\n• £0.1bn/yr recoverable", fontsize=7.1, color="#1A202C", ha="left", va="top", linespacing=1.30, zorder=4)

    # Bottom Banner
    ax.add_patch(mpatches.FancyBboxPatch((1.0, 5.2), 98.0, 5.0, boxstyle="round,pad=0.2,rounding_size=0.6", facecolor="#F8FAFC", edgecolor=BORDER, lw=1.0, zorder=2))
    ax.text(50.0, 7.7, "Live CCS Framework RM6213   |   Zero In-Benefit Debt Deductions   |   ~4,500–4,900 UK Technician and Logistics Roles", fontsize=7.2, fontweight="bold", color=NAVY_ALT, ha="center", va="center", zorder=4)

    ax.text(1.0, 1.0, "Source: Project DELTA Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md) and RP-1 Sections 3.2 and 4.3. BER = Beyond Economic Repair.", fontsize=7.2, style="italic", color=MUTED, ha="left", va="bottom")
    _save(fig, out_path)


# ---------------------------------------------------------------------------
# 8. EX-1-4 Fig 2: Cost & 50% Recoverability (2x1 Vertical Stack, Concise Labels)
# ---------------------------------------------------------------------------
def render_ex1_4_recovery(out_path: Path) -> None:
    fig = plt.figure(figsize=(7.2, 4.25), dpi=400)
    ax1 = fig.add_axes([0.235, 0.595, 0.725, 0.235])
    ax2 = fig.add_axes([0.235, 0.135, 0.725, 0.305])

    fig.text(0.02, 0.965, "Component 6 Cost Proof and Public Balance-Sheet Recoverability", fontsize=9.4, fontweight="bold", color=NAVY_ALT, ha="left", va="top")
    fig.text(0.02, 0.912, "Constant 2026 prices; Panel B from 50,000 Monte Carlo draws (RP-1 Table 4.1)", fontsize=7.8, color=MUTED, ha="left", va="top")

    # Panel A: Concise Horizontal Cost Comparison
    ax1.barh([1], [0.40], height=0.55, color=BURGUNDY, zorder=3)
    ax1.barh([0], [0.10], height=0.55, color=NAVY_ALT, label="Comp 6A Grant (£0.1bn)", zorder=3)
    ax1.barh([0], [0.10], left=[0.10], height=0.55, color="#008080", label="Comp 6B Loan (£0.1bn)", zorder=3)
    ax1.set_title("A. Annual Public Cost: Retail Cash Grants vs. Component 6", fontsize=8.4, fontweight="bold", color=NAVY_ALT, loc="left", pad=6)
    ax1.set_xlim(0.0, 0.56)
    ax1.set_xticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5])
    ax1.set_xticklabels(["£0.0bn", "£0.1bn", "£0.2bn", "£0.3bn", "£0.4bn", "£0.5bn"], fontsize=8.0)
    ax1.set_yticks([0, 1])
    ax1.set_yticklabels(["DELTA Comp 6\n(6A Grant + 6B Loan)", "Unrestricted £500\nRetail Cash"], fontsize=8.1, fontweight="bold", color="#1A202C")
    ax1.grid(axis="x", color=GRID, linestyle="--", lw=0.7, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.text(0.20, 1, "4x grant cost; ~29k t e-waste", ha="center", va="center", fontsize=7.9, fontweight="bold", color="#FFFFFF", zorder=4)
    ax1.text(0.412, 1, "~£0.40bn/yr", ha="left", va="center", fontsize=8.3, fontweight="bold", color=BURGUNDY)
    ax1.text(0.05, 0, "6A £0.1bn", ha="center", va="center", fontsize=7.7, fontweight="bold", color="#FFFFFF", zorder=4)
    ax1.text(0.15, 0, "6B £0.1bn", ha="center", va="center", fontsize=7.7, fontweight="bold", color="#FFFFFF", zorder=4)
    ax1.text(0.212, 0, "£0.20bn/yr total", ha="left", va="center", fontsize=8.3, fontweight="bold", color=NAVY_ALT)
    ax1.legend(loc="lower right", frameon=False, fontsize=7.7)

    # Panel B: Concise Horizontal Recovery Bars
    labels_b = ["Rejected 10-Yr\n(2% PAYE)", "Recession Stress\n(-8pp Re-Emp)", "Comp 6B Central\n(20-Yr, 3% PAYE)"]
    vals_b = [34, 51, 57]
    cols_b = [BURGUNDY, AMBER_BRIGHT, "#008080"]
    notes_b = ["34% (Fails)", "51% (Passes)", "57% (Passes)"]
    yb = np.arange(3)
    ax2.barh(yb, vals_b, height=0.54, color=cols_b, zorder=3)
    ax2.axvline(50, color=NAVY_ALT, linestyle="--", lw=1.6, zorder=4)
    ax2.set_title("B. Expected Present-Value Loan Recovery vs. 50% Financial Asset Rule", fontsize=8.4, fontweight="bold", color=NAVY_ALT, loc="left", pad=6)
    ax2.set_xlim(0, 76)
    ax2.set_ylim(-0.55, 2.75)
    ax2.set_xticks([0, 10, 20, 30, 40, 50, 60, 70])
    ax2.set_xticklabels(["0%", "10%", "20%", "30%", "40%", "50%", "60%", "70%"], fontsize=8.0)
    ax2.set_yticks(yb)
    ax2.set_yticklabels(labels_b, fontsize=8.1, fontweight="bold", color="#1A202C")
    ax2.set_xlabel("Expected Present-Value Recovery (%)", fontsize=8.2, color=SLATE)
    ax2.grid(axis="x", color=GRID, linestyle="--", lw=0.7, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.text(50, 2.46, "50% Asset Rule", ha="center", va="center", fontsize=7.9, fontweight="bold", color=NAVY_ALT, bbox=dict(boxstyle="round,pad=0.22", facecolor="#FFFFFF", edgecolor=NAVY_ALT, lw=1.0), zorder=5)
    for idx, (v, c, txt) in enumerate(zip(vals_b, cols_b, notes_b)):
        tcol = "#B45309" if idx == 1 else c
        ax2.text(v + 1.5, idx, txt, ha="left", va="center", fontsize=8.3, fontweight="bold", color=tcol)

    fig.text(
        0.02, 0.015,
        "Source: Project DELTA Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md) and RP-1 Sections 3.2 and 4.3 (recoverable asset rule).",
        fontsize=7.3, style="italic", color=MUTED, ha="left", va="bottom",
    )
    _save(fig, out_path)


# ---------------------------------------------------------------------------
# 9. EX-1-5 Fig 1: Ledger 2 & Reclaimed Civic Time (2x1 Native A4 7.2 in @ 400 DPI)
# ---------------------------------------------------------------------------
def render_ex1_5_ledger2(d: Dict[str, object], out_path: Path) -> None:
    horizons = ["Yr 1", "Yr 5", "Yr 10", "Yr 15", "Yr 20", "Yr 25", "Yr 50"]
    l2_low = d["l2_low"]          # type: ignore[assignment]
    l2_central = d["l2_central"]  # type: ignore[assignment]
    l2_high = d["l2_high"]        # type: ignore[assignment]
    ta_capped = d["ta_capped"]    # type: ignore[assignment]
    low_hrs = d["low_hrs"]        # type: ignore[assignment]
    central_hrs = d["central_hrs"]  # type: ignore[assignment]
    high_hrs = d["high_hrs"]      # type: ignore[assignment]

    fig = plt.figure(figsize=(7.2, 4.30), dpi=400)
    ax1 = fig.add_axes([0.11, 0.59, 0.86, 0.25])

    fig.text(0.02, 0.97, "Quarantined Ledger 2 Pathways and Unaggregated Civic-Capacity Time", fontsize=9.4, fontweight="bold", color=NAVY_ALT, ha="left", va="top")
    fig.text(0.02, 0.920, "Conditional prevention remains strictly outside Ledger 1 (£0.0bn); reclaimed hours are never summed", fontsize=7.8, color=MUTED, ha="left", va="top")

    # Panel A
    xh = np.arange(len(horizons))
    ax1.fill_between(xh, l2_low, l2_high, color=NAVY, alpha=0.10, zorder=1)
    ax1.plot(xh, l2_high, linestyle="--", color=TEAL_BRIGHT, lw=1.7, label="Conditional High Pathway", zorder=3)
    ax1.plot(xh, l2_central, marker="o", ms=4.5, color=NAVY, lw=2.0, label="Conditional Central Pathway", zorder=4)
    ax1.plot(xh, l2_low, linestyle=":", color=SLATE, lw=1.5, label="Conditional Low Pathway", zorder=3)
    ax1.plot(xh, ta_capped, marker="s", ms=4.0, color=ORANGE, lw=1.7, label="Capped High TA (<= £2.93bn RO4 Cap)", zorder=4)
    ax1.axhline(2.93, color=ORANGE, linestyle=":", lw=1.1, zorder=2)
    ax1.set_title("A. Ledger 2 Pathways (£0.0bn Credited in Ledger 1)", fontsize=8.4, fontweight="bold", color=NAVY_ALT, loc="left", pad=6)
    ax1.set_ylim(0, 31)
    ax1.set_yticks([0, 5, 10, 15, 20, 25, 30])
    ax1.set_yticklabels(["£0bn", "£5bn", "£10bn", "£15bn", "£20bn", "£25bn", "£30bn"], fontsize=7.9)
    ax1.set_xticks(xh)
    ax1.set_xticklabels(horizons, fontsize=8.0, fontweight="bold")
    ax1.set_ylabel("Offset (£bn/yr)", fontsize=8.1, color=SLATE)
    ax1.grid(axis="y", color=GRID, lw=0.7, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", framealpha=0.94, edgecolor="none", fontsize=7.4, ncol=2)

    # Panel B: 3 Independent Linear Range Tracks (generously spaced so titles never touch ticks)
    fig.text(0.11, 0.495, "B. Unaggregated Reclaimed Time  |  Ledger 1 Credit: £0.0bn  (Independent Scales)", fontsize=8.4, fontweight="bold", color=NAVY_ALT, ha="left", va="bottom")
    streams = [
        ("Household Coping and Admin", 1800, [0, 500, 1000, 1500], ["0m", "500m", "1,000m", "1,500m"], "980m hrs/yr (420m–1,600m)"),
        ("Food Bank and Voluntary Staff", 8.5, [0, 2, 4, 6, 8], ["0m", "2m", "4m", "6m", "8m"], "3.5m hrs/yr (1.2m–6.8m)"),
        ("MPs and Constituency Casework", 2.7, [0, 0.5, 1.0, 1.5, 2.0, 2.5], ["0m", "0.5m", "1m", "1.5m", "2m", "2.5m"], "1.2m hrs/yr (0.45m–2.1m)"),
    ]
    bot_ys = [0.398, 0.264, 0.130]
    for row_idx, ((stitle, xmax, ticks, tlbls, val_txt), lo, ce, hi, by) in enumerate(zip(streams, low_hrs, central_hrs, high_hrs, bot_ys)):
        sub = fig.add_axes([0.11, by, 0.86, 0.042])
        sub.plot([lo, hi], [0.5, 0.5], color=PURPLE, lw=6.0, solid_capstyle="round", alpha=0.55, zorder=2)
        sub.scatter([ce], [0.5], marker="D", s=44, color=NAVY, zorder=4)
        sub.set_xlim(0, xmax)
        sub.set_ylim(0, 1.0)
        sub.set_xticks(ticks)
        sub.set_xticklabels(tlbls, fontsize=7.6)
        sub.set_yticks([])
        sub.set_title(stitle, fontsize=8.0, fontweight="bold", color="#1F2937", loc="left", pad=4)
        sub.text(1.0, 1.15, val_txt, transform=sub.transAxes, ha="right", va="bottom", fontsize=7.9, fontweight="bold", color=NAVY)
        sub.grid(axis="x", color=GRID, lw=0.6, zorder=0)
        sub.spines["top"].set_visible(False)
        sub.spines["right"].set_visible(False)
        sub.spines["left"].set_color(SLATE)

    fig.text(0.11, 0.045, "Annual Hours Reclaimed (millions — independent physical scales, never summed)", fontsize=7.6, color=SLATE, ha="left", va="bottom")
    fig.text(
        0.02, 0.010,
        "Source: Project DELTA Fiscal Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md, Tables 6 and 7) and RP-1 Tables 5.1 and 6.1.",
        fontsize=7.2, style="italic", color=MUTED, ha="left", va="bottom",
    )
    _save(fig, out_path)


# ---------------------------------------------------------------------------
# 10. EX-1-5 Fig 2: Hub Waves & Estate Taper (2x1 Vertical Stack, 7.2 in @ 400 DPI)
# ---------------------------------------------------------------------------
def render_ex1_5_hubs(out_path: Path) -> None:
    fig = plt.figure(figsize=(7.2, 4.15), dpi=400)
    ax1 = fig.add_axes([0.04, 0.585, 0.94, 0.255])
    ax2 = fig.add_axes([0.11, 0.115, 0.87, 0.325])

    fig.text(0.02, 0.972, "Voluntary Library-Standard Hubs: Daily Waves and 10-Year Estate Taper", fontsize=9.4, fontweight="bold", color=NAVY_ALT, ha="left", va="top")
    fig.text(0.02, 0.922, "Three 4-hour daily waves with Two-Tier booking (Panel A) and zero stranded buildings (Panel B)", fontsize=7.8, color=MUTED, ha="left", va="top")

    # Panel A
    ax1.set_title("A. Daily 4-Hour Waves (Mon–Sat) and Two-Tier Booking Engine", fontsize=8.4, fontweight="bold", color=NAVY_ALT, loc="left", pad=6)
    ax1.set_xlim(7.8, 22.2)
    ax1.set_ylim(0.0, 2.25)
    ax1.set_xticks([8.0, 12.5, 17.5, 22.0])
    ax1.set_xticklabels(["08:00", "12:00–13:00", "17:00–18:00", "22:00"], fontsize=8.0, fontweight="bold")
    ax1.set_yticks([])
    for sp in ("top", "right", "left"):
        ax1.spines[sp].set_visible(False)

    waves = [
        (8.0, 4.0, NAVY_ALT, "#FFFFFF", "Wave 1: Morning\n(4 hrs | £15)"),
        (12.0, 1.0, GRID, MUTED, "1h\nReset"),
        (13.0, 4.0, NAVY_ALT, "#FFFFFF", "Wave 2: Afternoon\n(4 hrs | £15)"),
        (17.0, 1.0, GRID, MUTED, "1h\nReset"),
        (18.0, 4.0, NAVY_ALT, "#FFFFFF", "Wave 3: Evening\n(4 hrs | £15)"),
    ]
    for wx, ww, bg, fg, wtxt in waves:
        ax1.add_patch(mpatches.FancyBboxPatch((wx + 0.06, 1.38), ww - 0.12, 0.68, boxstyle="round,pad=0.04,rounding_size=0.08", facecolor=bg, edgecolor=bg, zorder=3))
        ax1.text(wx + ww / 2, 1.72, wtxt, fontsize=7.6 if ww > 2 else 7.0, fontweight="bold", color=fg, ha="center", va="center", linespacing=1.22, zorder=4)

    ax1.add_patch(mpatches.FancyBboxPatch((8.0, 0.14), 6.75, 1.02, boxstyle="round,pad=0.05,rounding_size=0.08", facecolor="#FDF2F4", edgecolor=BURGUNDY, lw=1.3, zorder=2))
    ax1.text(8.18, 1.05, "Tier 1: £15 Rewarded Sessions (First 10/mo)", fontsize=7.5, fontweight="bold", color=BURGUNDY, ha="left", va="top", zorder=4)
    ax1.text(8.18, 0.77, "• Earn £15/shift (up to £150/mo); book T-14d to T-24h\n• + Cross-zone travel funded (£0.2bn/yr)", fontsize=7.0, color="#1A202C", ha="left", va="top", linespacing=1.30, zorder=4)

    ax1.add_patch(mpatches.FancyBboxPatch((15.25, 0.14), 6.75, 1.02, boxstyle="round,pad=0.05,rounding_size=0.08", facecolor="#F0FDFA", edgecolor="#008080", lw=1.3, zorder=2))
    ax1.text(15.43, 1.05, "Tier 2: Additional Free Study (Session 11+)", fontsize=7.5, fontweight="bold", color="#008080", ha="left", va="top", zorder=4)
    ax1.text(15.43, 0.77, "• Unlimited free drop-in study; T-24h standby\n• T+15m NFC auto-release (08:15/13:15/18:15)", fontsize=7.0, color="#1A202C", ha="left", va="top", linespacing=1.30, zorder=4)

    # Panel B
    years = ["Yr 1", "Yr 2", "Yr 3", "Yr 4", "Yr 5", "Yr 6", "Yr 7", "Yr 8", "Yr 9", "Yr 10"]
    state_core = np.array([45.0, 90.0, 135.0, 165.0, 180.0, 180.0, 170.0, 160.0, 155.0, 150.0])
    flex_lease = np.array([205.0, 162.5, 117.5, 72.5, 37.5, 15.0, 0.0, 0.0, 0.0, 0.0])
    civic_sme = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 10.0, 20.0, 25.0, 30.0])
    xb = np.arange(len(years))

    ax2.bar(xb, state_core, width=0.62, color=NAVY_ALT, label="State Core (4.2 m²)", zorder=3)
    ax2.bar(xb, flex_lease, bottom=state_core, width=0.62, color=AMBER_BRIGHT, label="Flex-Lease", zorder=3)
    ax2.bar(xb, civic_sme, bottom=state_core + flex_lease, width=0.62, color="#008080", label="Civic / FE Bays", zorder=3)

    ax2.set_title("B. 10-Year Core-and-Flex Estate Trajectory (000s Physical Study Spaces)", fontsize=8.4, fontweight="bold", color=NAVY_ALT, loc="left", pad=6)
    ax2.set_ylim(0, 340)
    ax2.set_yticks([0, 50, 100, 150, 200, 250])
    ax2.set_yticklabels(["0", "50", "100", "150", "200", "250"], fontsize=8.0)
    ax2.set_xticks(xb)
    ax2.set_xticklabels(years, fontsize=8.0, fontweight="bold")
    ax2.set_ylabel("Spaces (000s)", fontsize=8.1, color=SLATE)
    ax2.grid(axis="y", color=GRID, lw=0.7, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="upper left", frameon=False, fontsize=7.3, ncol=3, bbox_to_anchor=(0.425, 1.02), columnspacing=0.8, handletextpad=0.35)

    for idx in range(len(years)):
        sc, fl, cs = state_core[idx], flex_lease[idx], civic_sme[idx]
        if sc >= 25:
            ax2.text(idx, sc / 2, f"{int(sc + 0.5)}", ha="center", va="center", fontsize=7.6, fontweight="bold", color="#FFFFFF", zorder=4)
        if fl >= 25:
            ax2.text(idx, sc + fl / 2, f"{int(fl + 0.5)}", ha="center", va="center", fontsize=7.6, fontweight="bold", color="#FFFFFF", zorder=4)
        if cs >= 25:
            ax2.text(idx, sc + fl + cs / 2, f"{int(cs + 0.5)}", ha="center", va="center", fontsize=7.6, fontweight="bold", color="#FFFFFF", zorder=4)

    ax2.axvline(3.5, color="#64748B", linestyle="--", lw=1.1, zorder=2)
    ax2.text(3.40, 298, "Yr 4: Retrofit CapEx ends\n(180k Core = 756k m²)", fontsize=7.2, color=SLATE, ha="right", va="center")
    ax2.annotate("Yr 7: Flex £0", xy=(6, 182), xytext=(6.2, 216), ha="center", va="center", fontsize=7.8, fontweight="bold", color="#B45309", arrowprops=dict(arrowstyle="-|>,head_width=0.3,head_length=0.4", lw=1.2, color=AMBER_BRIGHT))
    ax2.annotate("Yr 10: 150k +\n30k Civic/FE", xy=(9, 182), xytext=(8.5, 228), ha="center", va="center", fontsize=7.8, fontweight="bold", color="#008080", arrowprops=dict(arrowstyle="-|>,head_width=0.3,head_length=0.4", lw=1.2, color="#008080"))

    fig.text(0.02, 0.012, "Source: Project DELTA Fiscal Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md) and RP-1 Section 3.3 and Table 3.2.", fontsize=7.2, style="italic", color=MUTED, ha="left", va="bottom")
    _save(fig, out_path)


def generate_ex1_charts() -> List[Path]:
    _configure_matplotlib()
    d = load_locked_data()
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    outputs: List[Path] = []
    targets = [
        ("ex1_1_delivery_neutrality_flow.png", lambda p: render_ex1_1_flow(p)),
        ("ex1_1_budget_waterfall.png", lambda p: render_ex1_1_waterfall(d, p)),
        ("ex1_2_19c_landlord_loop.png", lambda p: render_ex1_2_loop(p)),
        ("ex1_2_epc_heating_and_penalties.png", lambda p: render_ex1_2_epc(d, p)),
        ("ex1_3_48hr_onboarding_and_fallback.png", lambda p: render_ex1_3_onboarding(p)),
        ("ex1_3_debt_deduction_composition.png", lambda p: render_ex1_3_debt_trap(p)),
        ("ex1_4_three_stage_appliance_portal.png", lambda p: render_ex1_4_portal(p)),
        ("ex1_4_appliance_economics_and_recovery.png", lambda p: render_ex1_4_recovery(p)),
        ("ex1_5_ledger2_and_reclaimed_time.png", lambda p: render_ex1_5_ledger2(d, p)),
        ("ex1_5_hub_waves_and_estate_taper.png", lambda p: render_ex1_5_hubs(p)),
    ]
    for fname, fn in targets:
        out_p = CHARTS_DIR / fname
        fn(out_p)
        print(f"[EX1 CHART 400DPI] {fname}: {out_p.relative_to(ROOT)} ({out_p.stat().st_size:,} bytes)")
        outputs.append(out_p)
    return outputs


if __name__ == "__main__":
    generate_ex1_charts()
