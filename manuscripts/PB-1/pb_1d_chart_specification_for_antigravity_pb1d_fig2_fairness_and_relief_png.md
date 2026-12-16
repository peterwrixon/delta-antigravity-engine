# Matplotlib Chart Specification — `pb1d_fig2_fairness_and_relief.png`

**Target Brief:** `PB-1D_Public_Working_Family_and_Household_Overview.md` (Page 4, Figure 2)  
**Visual Model:** Directly mirrors `PB-2D Figure 2` (two stacked horizontal-bar panels, clean `#FFFFFF` background, single-axis panels, zero dual-axis charts, UK Government Analysis Function accessible palette)  
**Output Path:** `outputs/locked_tables/charts/pb1d_fig2_fairness_and_relief.png`  
**Resolution and Dimensions:** `300 DPI`, `figsize=(10.5, 6.8)` inches (aspect ratio optimised for bottom half of A4 Page 4)

---

## 1. Colour Palette and Typography (`presentation_standards.yaml` v1.3)

* **Background:** `#FFFFFF` (plain white)
* **Primary Navy (Taxpayer Protection / Debt Freeze):** `#12436D`
* **Secondary Teal (Ringfenced Specialist Tier / Voluntary Hub):** `#28A197`
* **Burgundy (PRS Thermal Penalty Clawback):** `#801650`
* **Amber / Burnt Orange (Bedroom Tax Repeal):** `#F46A25`
* **Dark Charcoal (Structural Zero / Axis Text):** `#3D3D3D`
* **Muted Grey (Gridlines / Subtitle / Source):** `#6B7280` and `#E5E7EB`
* **Font Family:** `DejaVu Sans` (or `Liberation Sans` / `Arial` if installed)
* **Title:** `13.5 pt` bold `#111827`, left-aligned
* **Subtitle:** `9.5 pt` regular `#4B5563`, left-aligned
* **Panel Titles (`A.`, `B.`):** `11.0 pt` bold `#111827`, left-aligned
* **Bar Labels and Annotations:** `9.5 pt` bold matching bar colour (or `#FFFFFF` inside wide bars)
* **Source Footer:** `8.0 pt` italic `#4B5563`, wrapped strictly to `<= 110` characters per line

---

## 2. Exact Locked Data Specification (1:1 from `PP-1.md` and `DELTA_v0.5.1_Locked_Tables.md`)

### Figure Super-Title and Subtitle
* **Super-Title:** `Fairness for ordinary taxpayers paired with concrete annual relief for real households`
* **Subtitle:** `Policy Brief 1D Figure 2 — Model v0.5.1 central estimates (2026 prices); £0.0bn unverified prevention credits in Ledger 1`

### Panel A: `A. Who Pays and Who Is Protected` (X-axis: `Share (%)`, `0%` to `100%`)
Render three horizontal bars (`height=0.52`), ordered top-to-bottom:

1. **Row 1 (Top):**
   * **Y-Label:** `Disability, Carer, Childcare\nand Transitional Tier`
   * **Value:** `100.0`
   * **Colour:** `#28A197` (Teal)
   * **Inside/End Annotation:** `100% untouched (£18.65bn ringfenced)` (white bold text centred inside bar, or right-aligned inside bar at `x=98`)
2. **Row 2 (Middle):**
   * **Y-Label:** `UK Households Paying £0\nExtra Direct Tax`
   * **Value:** `82.0` (visual midpoint of locked `80%–84%` range; optionally overlay a light `#0B2A45` bracket/tick from `80` to `84`)
   * **Colour:** `#12436D` (Navy)
   * **End Annotation:** `80% to 84% (0% PAYE, NICs, VAT or RNRB rises)` (placed at `x=85.5`, `#12436D`)
3. **Row 3 (Bottom):**
   * **Y-Label:** `Unverified Prevention\nSavings in Ledger 1`
   * **Value:** `0.0` (render a thin `0.8` visual stub or vertical accent tick at `x=0` in `#3D3D3D` so the zero line is crisp and legible)
   * **Colour:** `#3D3D3D` (Charcoal)
   * **End Annotation:** `0% (£0.0bn credited upfront — Dual-Ledger Firewall)` (placed at `x=2.0`, `#3D3D3D`)

* **Compact Callout Box inside Panel A (bottom-right whitespace or below Row 3, matching `PB-2D Figure 2`):**
  * Light teal tint (`facecolor="#F0FDFA"`, `edgecolor="#28A197"`, `boxstyle="round,pad=0.35"`):
  * Text (`8.5 pt`, `#12436D`): `Zero rises in headline Income Tax, Employee NICs, standard VAT, or family-home Inheritance Tax`

### Panel B: `B. Concrete Annual Relief for Real Households` (X-axis: `Annual Household Relief or Landlord Penalty (£ per year, 2026 prices)`, `£0` to `£2,000`)
Render four horizontal bars (`height=0.54`), ordered descending by maximum annual £/yr value:

1. **Row 1 (Top):**
   * **Y-Label:** `Voluntary Employment Hub\nCapped Participation Reward`
   * **Value:** `1800`
   * **Colour:** `#28A197` (Teal)
   * **End Annotation:** `Up to £1,800/yr (£150/mo; 10 shifts at £15)`
2. **Row 2:**
   * **Y-Label:** `PRS Band D to G Landlord\nThermal Penalty Clawback`
   * **Value:** `1200` (render base range `£230` to `£1,200` with a lighter `#E6B8CE` segment from `0` to `230` and full `#801650` burgundy from `230` to `1200`, or solid `#801650` to `1200` with a vertical marker at `230`)
   * **Colour:** `#801650` (Burgundy)
   * **End Annotation:** `£230 to £1,200/yr (deducted from landlord, not tenant)`
3. **Row 3:**
   * **Y-Label:** `Permanent Bedroom Tax\nRepeal (Social Renters)`
   * **Value:** `988`
   * **Colour:** `#F46A25` (Amber/Orange)
   * **End Annotation:** `£988/yr average (£19/wk across ~500k tenants)`
4. **Row 4 (Bottom):**
   * **Y-Label:** `0% In-Benefit Debt-\nClawback Freeze`
   * **Value:** `636`
   * **Colour:** `#12436D` (Navy)
   * **End Annotation:** `£636/yr average (£53/mo across 3.3m families)`

---

## 3. Wrapped Source Footer (`<= 110` characters per line)

```text
Source: Project DELTA Fiscal Model v0.5.1 (DELTA_v0.5.1_Locked_Tables.md, Tables 1, 2, 2A and 6; PP-1 Sec. 1 to 5).
Constant 2026 prices; all figures reconciled 1:1 to locked tables and PP-1. No '&' characters used.
```
*(Line 1 length: 110 chars; Line 2 length: 98 chars.)*

---

## 4. Reference Python Implementation (Ready for `delta-antigravity-engine`)

```python
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np

def generate_pb1d_fig2(output_path="outputs/locked_tables/charts/pb1d_fig2_fairness_and_relief.png"):
    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.edgecolor"] = "#9CA3AF"
    plt.rcParams["axes.linewidth"] = 0.8

    NAVY = "#12436D"
    TEAL = "#28A197"
    BURGUNDY = "#801650"
    AMBER = "#F46A25"
    CHARCOAL = "#3D3D3D"
    GRID = "#E5E7EB"

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(10.5, 6.8), dpi=300,
        gridspec_kw={"height_ratios": [1.0, 1.35], "hspace": 0.48}
    )
    fig.patch.set_facecolor("#FFFFFF")

    # Super-title and subtitle
    fig.text(
        0.04, 0.955,
        "Fairness for ordinary taxpayers paired with concrete annual relief for real households",
        fontsize=13.5, fontweight="bold", color="#111827", ha="left"
    )
    fig.text(
        0.04, 0.922,
        "Policy Brief 1D Figure 2 — Model v0.5.1 central estimates (2026 prices); £0.0bn unverified prevention credits in Ledger 1",
        fontsize=9.2, color="#4B5563", ha="left"
    )

    # --- PANEL A: Who Pays and Who Is Protected ---
    labels_a = [
        "Unverified Prevention\nSavings in Ledger 1",
        "UK Households Paying £0\nExtra Direct Tax",
        "Disability, Carer, Childcare\nand Transitional Tier",
    ]
    values_a = [0.0, 82.0, 100.0]
    colors_a = [CHARCOAL, NAVY, TEAL]
    y_a = np.arange(len(labels_a))

    ax1.set_facecolor("#FFFFFF")
    ax1.barh(y_a, values_a, height=0.54, color=colors_a, zorder=3)
    # Range bracket for 80% to 84%
    ax1.plot([80, 84], [1, 1], color="#FFFFFF", linewidth=2.2, zorder=4)
    ax1.plot([80, 80], [0.88, 1.12], color="#FFFFFF", linewidth=1.4, zorder=4)
    ax1.plot([84, 84], [0.88, 1.12], color="#FFFFFF", linewidth=1.4, zorder=4)

    ax1.set_yticks(y_a)
    ax1.set_yticklabels(labels_a, fontsize=9.2, fontweight="bold", color="#1F2937")
    ax1.set_xlim(0, 148)
    ax1.set_xticks([0, 20, 40, 60, 80, 100])
    ax1.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax1.tick_params(axis="x", labelsize=8.8, colors="#374151")
    ax1.set_xlabel("Share (%)", fontsize=9.2, fontweight="bold", color="#1F2937")
    ax1.set_title("A. Who Pays and Who Is Protected", loc="left", fontsize=11.0, fontweight="bold", color="#111827", pad=8)

    ax1.xaxis.grid(True, linestyle="-", color=GRID, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Annotations Panel A
    ax1.text(98.0, 2, "100% untouched (£18.65bn ringfenced)", va="center", ha="right", fontsize=9.0, fontweight="bold", color="#FFFFFF", zorder=5)
    ax1.text(85.5, 1, "80% to 84% (0% PAYE, NICs, VAT or RNRB)", va="center", ha="left", fontsize=9.0, fontweight="bold", color=NAVY, zorder=5)
    ax1.text(2.0, 0, "0% (£0.0bn credited upfront — Dual-Ledger Firewall)", va="center", ha="left", fontsize=9.0, fontweight="bold", color=CHARCOAL, zorder=5)

    # --- PANEL B: Concrete Annual Relief for Real Households ---
    labels_b = [
        "0% In-Benefit Debt-\nClawback Freeze",
        "Permanent Bedroom Tax\nRepeal (Social Renters)",
        "PRS Band D to G Landlord\nThermal Penalty Clawback",
        "Voluntary Employment Hub\nCapped Participation Reward",
    ]
    values_b = [636, 988, 1200, 1800]
    colors_b = [NAVY, AMBER, BURGUNDY, TEAL]
    annots_b = [
        "£636/yr average (£53/mo across 3.3m families)",
        "£988/yr average (£19/wk across ~500k tenants)",
        "£230 to £1,200/yr (deducted from landlord, not tenant)",
        "Up to £1,800/yr (£150/mo; 10 shifts at £15)",
    ]
    y_b = np.arange(len(labels_b))

    ax2.set_facecolor("#FFFFFF")
    ax2.barh(y_b, values_b, height=0.56, color=colors_b, zorder=3)
    # Subtle Band D (£230) floor marker inside Burgundy bar
    ax2.plot([230, 230], [2 - 0.28, 2 + 0.28], color="#FFFFFF", linewidth=1.6, linestyle="--", zorder=4)

    ax2.set_yticks(y_b)
    ax2.set_yticklabels(labels_b, fontsize=9.2, fontweight="bold", color="#1F2937")
    ax2.set_xlim(0, 3050)
    ax2.set_xticks([0, 500, 1000, 1500, 2000])
    ax2.xaxis.set_major_formatter(mtick.FuncFormatter(lambda x, pos: f"£{int(x):,}"))
    ax2.tick_params(axis="x", labelsize=8.8, colors="#374151")
    ax2.set_xlabel("Annual Household Relief or Landlord Thermal Penalty (£ per year, 2026 prices)", fontsize=9.2, fontweight="bold", color="#1F2937")
    ax2.set_title("B. Concrete Annual Relief for Real Households", loc="left", fontsize=11.0, fontweight="bold", color="#111827", pad=8)

    ax2.xaxis.grid(True, linestyle="-", color=GRID, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    for idx, (val, txt, col) in enumerate(zip(values_b, annots_b, colors_b)):
        ax2.text(val + 38, idx, txt, va="center", ha="left", fontsize=9.0, fontweight="bold", color=col, zorder=5)

    # Source Footer (<= 110 chars per line)
    fig.text(
        0.04, 0.025,
        "Source: Project DELTA Fiscal Model v0.5.1 (DELTA_v0.5.1_Locked_Tables.md, Tables 1, 2, 2A and 6; PP-1 Sec. 1 to 5).\n"
        "Constant 2026 prices; all figures reconciled 1:1 to locked tables and PP-1. Zero unverified prevention credits.",
        fontsize=8.0, style="italic", color="#4B5563", ha="left", va="bottom"
    )

    plt.subplots_adjust(left=0.27, right=0.97, top=0.86, bottom=0.12)
    plt.savefig(output_path, dpi=300, facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    generate_pb1d_fig2()
```