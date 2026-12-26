#!/usr/bin/env python3
"""Generate Policy Brief 1D Figure 2 (`pb1d_fig2_fairness_and_relief.png`) at 300 DPI.

Strictly follows `manuscripts/PB-1/pb_1d_bespoke_chart_specification_for_antigravity.md`
and `config/presentation_standards.yaml` v1.3:
  - Plain #FFFFFF background, single-axis horizontal-bar panels, zero dual axes
  - UK Government Analysis Function / Project DELTA accessible palette
  - Panel B uses a single unified £/year denominator across all household measures
  - Wrapped Source footer (<= 110 chars/line, zero raw repository paths)
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "outputs" / "locked_tables" / "charts" / "pb1d_fig2_fairness_and_relief.png"

NAVY = "#12436D"
NAVY_TITLE = "#0F2942"
TEAL = "#28A197"
TEAL_TEXT = "#1D7A72"
BURGUNDY = "#801650"
AMBER = "#F46A25"
CHARCOAL = "#3D3D3D"
GRID = "#E2E8F0"


def generate_pb1d_fig2(out_path: Path = OUT_PATH) -> Path:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.edgecolor": "#A0AEC0",
            "axes.linewidth": 0.8,
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
            "savefig.facecolor": "#FFFFFF",
        }
    )

    fig, (ax1, ax2) = plt.subplots(
        2,
        1,
        figsize=(8.0, 5.4),
        dpi=300,
        gridspec_kw={"height_ratios": [1.0, 1.32], "hspace": 0.56},
    )
    fig.patch.set_facecolor("#FFFFFF")

    fig.text(
        0.02,
        0.975,
        "Fairness, fiscal discipline, and concrete annual relief for local households",
        fontsize=12.0,
        fontweight="bold",
        color=NAVY_TITLE,
        ha="left",
        va="top",
    )
    fig.text(
        0.02,
        0.928,
        "Policy Brief 1D Figure 2 — Model v0.6.0 central estimates (constant 2026 prices); unified £/year scale",
        fontsize=8.8,
        color="#4A5568",
        ha="left",
        va="top",
    )

    # --- Panel A: Fairness and Strict Fiscal Discipline (%) ---
    labels_a = [
        "Unverified NHS or Council\nSavings Counted in Ledger 1",
        "UK Households Paying\n£0 Extra Direct Tax",
        "Disability, Carer, Childcare\nand Transitional Tier",
    ]
    vals_a = [0.0, 82.0, 100.0]
    colors_a = [CHARCOAL, NAVY, TEAL]
    y_a = np.arange(len(labels_a))

    ax1.xaxis.grid(True, color=GRID, linewidth=0.6, zorder=0)
    ax1.set_axisbelow(True)
    ax1.barh(y_a, vals_a, height=0.52, color=colors_a, zorder=3)
    ax1.barh(0, 0.9, height=0.52, color=CHARCOAL, zorder=3)
    ax1.plot([80, 84], [1, 1], color="#FFFFFF", linewidth=2.6, zorder=4)
    ax1.plot([80, 84], [1, 1], color=NAVY_TITLE, linewidth=1.2, marker="|", markersize=8, zorder=5)

    annots_a = [
        (3.0, "0% (£0.0bn counted upfront in Ledger 1)", CHARCOAL),
        (86.2, "80% to 84% (0% PAYE, NICs, VAT or IHT rise)", NAVY),
        (102.5, "100% ringfenced untouched (£18.65bn)", TEAL_TEXT),
    ]
    for idx, (xpos, txt, col) in enumerate(annots_a):
        ax1.text(xpos, idx, txt, va="center", ha="left", fontsize=8.4, fontweight="bold", color=col)

    ax1.set_yticks(y_a)
    ax1.set_yticklabels(labels_a, fontsize=8.6, fontweight="bold", color="#1A202C")
    ax1.set_xlim(0, 178)
    ax1.set_xticks([0, 20, 40, 60, 80, 100])
    ax1.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax1.tick_params(axis="x", labelsize=8.4, colors="#4A5568")
    ax1.set_xlabel("Share (%)", fontsize=8.8, fontweight="bold", color="#1A202C", labelpad=4)
    ax1.set_title(
        "A. Fairness and Strict Fiscal Discipline (%)",
        loc="left",
        fontsize=10.0,
        fontweight="bold",
        color=NAVY_TITLE,
        pad=7,
    )
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # --- Panel B: Concrete Annual Relief (£/year, constant 2026 prices) ---
    labels_b = [
        "0% In-Benefit Debt-Deduction\nFreeze (3.3m Families)",
        "Permanent Bedroom Tax\nRepeal (Social Renters)",
        "PRS Band D–G Landlord\nCharge Protecting Tenants",
        "Voluntary Hub Reward\nCeiling (Optional)",
    ]
    y_b = np.arange(len(labels_b))

    ax2.xaxis.grid(True, color=GRID, linewidth=0.6, zorder=0)
    ax2.set_axisbelow(True)
    ax2.barh(0, 636, height=0.54, color=AMBER, zorder=3)
    ax2.barh(1, 960, height=0.54, color=NAVY, zorder=3)
    ax2.barh(2, 230, height=0.54, color="#F3E1EC", zorder=3)
    ax2.barh(2, 1200 - 230, left=230, height=0.54, color=BURGUNDY, zorder=3)
    ax2.barh(3, 1800, height=0.54, color=TEAL, zorder=3)

    annots_b = [
        (680, "£636/yr (£53/month average liquidity restored)", AMBER),
        (1005, "£960/yr (£19/week avg across ~480k–520k homes)", NAVY),
        (1245, "£230 to £1,200/yr (paid by landlord, not tenant)", BURGUNDY),
        (1845, "Up to £1,800/yr (£150/month max)", TEAL_TEXT),
    ]
    for idx, (xpos, txt, col) in enumerate(annots_b):
        ax2.text(xpos, idx, txt, va="center", ha="left", fontsize=8.4, fontweight="bold", color=col)

    ax2.set_yticks(y_b)
    ax2.set_yticklabels(labels_b, fontsize=8.6, fontweight="bold", color="#1A202C")
    ax2.set_xlim(0, 3320)
    ax2.set_xticks([0, 500, 1000, 1500, 2000])
    ax2.xaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"£{int(x):,}"))
    ax2.tick_params(axis="x", labelsize=8.4, colors="#4A5568")
    ax2.set_xlabel(
        "Annual Household Relief or Protection (£/year, constant 2026 prices)",
        fontsize=8.8,
        fontweight="bold",
        color="#1A202C",
        labelpad=4,
    )
    ax2.set_title(
        "B. Concrete Annual Relief for Local Households (£/year, 2026 prices)",
        loc="left",
        fontsize=10.0,
        fontweight="bold",
        color=NAVY_TITLE,
        pad=7,
    )
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.text(
        0.02,
        0.012,
        "Source: Project DELTA Fiscal Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md, Tables 1, 1A, 2 and 2A; PP-1).\n"
        "Constant 2026 prices; Panel B uses a single unified £/year denominator across all household measures.",
        fontsize=7.6,
        style="italic",
        color="#4A5568",
        ha="left",
        va="bottom",
    )

    plt.subplots_adjust(left=0.29, right=0.98, top=0.830, bottom=0.135)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor="#FFFFFF", bbox_inches="tight", pad_inches=0.20)
    plt.close(fig)
    print(f"[PB1D CHART 300DPI] {out_path.relative_to(ROOT)} ({out_path.stat().st_size:,} bytes)")
    return out_path


if __name__ == "__main__":
    generate_pb1d_fig2()
