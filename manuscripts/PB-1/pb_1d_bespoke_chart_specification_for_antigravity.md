# Matplotlib Chart Specification: `pb1d_fig2_fairness_and_relief.png`

**Target Brief:** `PB-1D_Public_Working_Family_and_Household_Overview.md` (Page 4, bottom slot)  
**Visual Model:** Directly modelled on `PB-2D Figure 2` (2 stacked horizontal-bar panels, clean single-axis layout, zero dual axes, zero clipped or overlapping labels)  
**Output File:** `pb1d_fig2_fairness_and_relief.png`  
**Resolution and Canvas:** 300 DPI, plain `#FFFFFF` background, `figsize=(9.2, 6.2)` inches, `bbox_inches='tight'`, `pad_inches=0.18`

---

## 1. Typography and Project DELTA Palette (`presentation_standards.yaml` v1.3)

* **Font Family:** Sans-serif (`DejaVu Sans` / `Arial` fallback)
* **Main Title:** 13.5 pt bold, `#0F2942` (Project DELTA Navy), left-aligned at `x=0.0`, `y=0.98`
  * Text: `Fairness, fiscal discipline, and concrete annual relief for local households`
* **Subtitle:** 9.5 pt regular, `#4A5568` (Slate Grey), left-aligned directly below title
  * Text: `Policy Brief 1D Figure 2 — Model v0.5.2 central estimates (constant 2026 prices); unified £/year household scale`
* **Panel Titles:** 10.5 pt bold, `#0F2942`, left-aligned (`loc='left'`, `pad=8`)
* **Y-Axis Category Labels:** 9.2 pt bold, `#1A202C`, right-aligned with clean two-line wrapping (<= 28 chars/line)
* **Data Value Annotations:** 9.2 pt bold, placed strictly to the right of each bar (`x + offset`, `va='center'`, `ha='left'`) with generous `xlim` headroom so no label ever clips the right border
* **Colour Palette (UK Government Analysis Function / Project DELTA Accessible):**
  * Navy: `#12436D`
  * Teal: `#28A197`
  * Burgundy / Plum: `#801650`
  * Amber / Orange: `#F46A25`
  * Charcoal (0% / structural zero marker): `#3D3D3D`
  * Light Gridlines: `#E2E8F0` (`linestyle='-'`, `linewidth=0.6`, x-axis only, `zorder=0`)
  * Spines: Hide `top` and `right`; `left` and `bottom` in `#A0AEC0` (`linewidth=0.8`)

---

## 2. Panel-by-Panel Data and Layout Specification

Use `gridspec_kw={'height_ratios': [1.0, 1.35], 'hspace': 0.52}` via `plt.subplots(2, 1, figsize=(9.2, 6.2), ...)`.

### Panel A — `A. Fairness and Strict Fiscal Discipline (%)`
* **X-Axis:** `Share (%)`, range `0` to `118` (ticks at `0%, 20%, 40%, 60%, 80%, 100%`; extra headroom to `118` prevents right-edge label clipping).
* **Bars (top to bottom, `height=0.52`):**
  1. **Label:** `Disability, Carer, Childcare\nand Transitional Tier`  
     **Value:** `100.0` | **Colour:** `#28A197` (Teal)  
     **Right Annotation:** `100% ringfenced untouched (£18.65bn)` (Teal `#1D7A72` bold)
  2. **Label:** `UK Households Paying\n£0 Extra Direct Tax`  
     **Value:** `82.0` (with subtle shaded range marker or bracket from `80` to `84`) | **Colour:** `#12436D` (Navy)  
     **Right Annotation:** `80% to 84% (0% PAYE, NICs, VAT or IHT rise)` (Navy `#12436D` bold)
  3. **Label:** `Unverified NHS or Council\nSavings Counted in Ledger 1`  
     **Value:** `0.0` (render a crisp 1.2%-wide vertical tick stub in `#3D3D3D` at `x=0` so the zero bar is visibly anchored) | **Colour:** `#3D3D3D`  
     **Right Annotation:** `0% (£0.0bn counted upfront in Ledger 1)` (Charcoal `#3D3D3D` bold, placed at `x=2.2`)

### Panel B — `B. Concrete Annual Relief for Local Households (£/year, 2026 prices)`
* **X-Axis:** `Annual Household Relief or Protection (£/year, constant 2026 prices)`, range `0` to `2450` (ticks at `£0, £500, £1,000, £1,500, £2,000`; extra headroom to `2450` ensures clean label fit).
* **Unified Denominator Rule:** Every bar and annotation uses **`£/year`** (`£/yr`) so readers never convert weekly/monthly/annual units mentally.
* **Bars (top to bottom, descending by upper annual value, `height=0.54`):**
  1. **Label:** `Voluntary Hub Reward\nCeiling (Optional)`  
     **Value:** `1800` | **Colour:** `#28A197` (Teal)  
     **Right Annotation:** `Up to £1,800/yr (£150/month max)`
  2. **Label:** `PRS Band D–G Landlord\nCharge Protecting Tenants`  
     **Visual Encoding:** Range bar from `230` to `1200` (solid `#801650` Burgundy from `230` to `1200`, with a light `#F3E1EC` lead-in from `0` to `230` or clean horizontal range bar with end-cap dots at `£230` and `£1,200`)  
     **Right Annotation:** `£230 to £1,200/yr (paid by landlord, not tenant)`
  3. **Label:** `Permanent Bedroom Tax\nRepeal (Social Renters)`  
     **Value:** `960` | **Colour:** `#12436D` (Navy)  
     **Right Annotation:** `£960/yr (£19/week avg across ~480k–520k homes)`
  4. **Label:** `0% In-Benefit Debt-Deduction\nFreeze (3.3m Families)`  
     **Value:** `636` | **Colour:** `#F46A25` (Amber)  
     **Right Annotation:** `£636/yr (£53/month average liquidity restored)`

---

## 3. Footer Source Line (Strictly <= 110 Characters Per Line, Zero Repo Paths)

Place at bottom-left (`fig.text(0.01, 0.01, ...)`), 8.0 pt italic `#4A5568`, wrapped cleanly across two lines:
```text
Source: Project DELTA Fiscal Model v0.5.2 (DELTA_v0.5.2_Locked_Tables.md, Tables 1, 1A, 2 and 2A; PP-1).
Constant 2026 prices; Panel B uses a single unified £/year denominator across all household measures.
```

---

## 4. Reference Python Implementation (Ready to Run)

```python
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#A0AEC0"
plt.rcParams["axes.linewidth"] = 0.8

NAVY = "#12436D"
TEAL = "#28A197"
BURGUNDY = "#801650"
AMBER = "#F46A25"
CHARCOAL = "#3D3D3D"
GRID = "#E2E8F0"

fig, (ax1, ax2) = plt.subplots(
    2, 1, figsize=(9.2, 6.2), dpi=300,
    gridspec_kw={"height_ratios": [1.0, 1.35], "hspace": 0.55}
)
fig.patch.set_facecolor("#FFFFFF")

# Title & Subtitle
fig.text(
    0.02, 0.965,
    "Fairness, fiscal discipline, and concrete annual relief for local households",
    fontsize=13.5, fontweight="bold", color="#0F2942", ha="left", va="top"
)
fig.text(
    0.02, 0.925,
    "Policy Brief 1D Figure 2 — Model v0.5.2 central estimates (constant 2026 prices); unified £/year household scale",
    fontsize=9.3, color="#4A5568", ha="left", va="top"
)

# --- PANEL A ---
labels_a = [
    "Unverified NHS or Council\nSavings Counted in Ledger 1",
    "UK Households Paying\n£0 Extra Direct Tax",
    "Disability, Carer, Childcare\nand Transitional Tier",
]
vals_a = [0.0, 82.0, 100.0]
colors_a = [CHARCOAL, NAVY, TEAL]
y_a = np.arange(len(labels_a))

ax1.set_facecolor("#FFFFFF")
ax1.xaxis.grid(True, color=GRID, linewidth=0.6, zorder=0)
ax1.set_axisbelow(True)

bars_a = ax1.barh(y_a, vals_a, height=0.52, color=colors_a, zorder=3)
# Crisp stub for 0% bar
ax1.barh(0, 0.8, height=0.52, color=CHARCOAL, zorder=3)
# Subtle 80-84% range highlight on bar 1
ax1.plot([80, 84], [1, 1], color="#FFFFFF", linewidth=2.5, zorder=4)
ax1.plot([80, 84], [1, 1], color="#0F2942", linewidth=1.2, marker="|", markersize=8, zorder=5)

annots_a = [
    (2.5, "0% (£0.0bn counted upfront in Ledger 1)", CHARCOAL),
    (85.5, "80% to 84% (0% PAYE, NICs, VAT or IHT rise)", NAVY),
    (102.0, "100% ringfenced untouched (£18.65bn)", "#1D7A72"),
]
for idx, (xpos, txt, col) in enumerate(annots_a):
    ax1.text(xpos, idx, txt, va="center", ha="left", fontsize=8.8, fontweight="bold", color=col)

ax1.set_yticks(y_a)
ax1.set_yticklabels(labels_a, fontsize=8.8, fontweight="bold", color="#1A202C")
ax1.set_xlim(0, 152)
ax1.set_xticks([0, 20, 40, 60, 80, 100])
ax1.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
ax1.tick_params(axis="x", labelsize=8.5, colors="#4A5568")
ax1.set_xlabel("Share (%)", fontsize=9.0, fontweight="bold", color="#1A202C", labelpad=5)
ax1.set_title("A. Fairness and Strict Fiscal Discipline (%)", loc="left", fontsize=10.5, fontweight="bold", color="#0F2942", pad=8)
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)

# --- PANEL B ---
labels_b = [
    "0% In-Benefit Debt-Deduction\nFreeze (3.3m Families)",
    "Permanent Bedroom Tax\nRepeal (Social Renters)",
    "PRS Band D–G Landlord\nCharge Protecting Tenants",
    "Voluntary Hub Reward\nCeiling (Optional)",
]
y_b = np.arange(len(labels_b))

ax2.set_facecolor("#FFFFFF")
ax2.xaxis.grid(True, color=GRID, linewidth=0.6, zorder=0)
ax2.set_axisbelow(True)

# Standard bars for indices 0, 1, 3
ax2.barh(0, 636, height=0.54, color=AMBER, zorder=3)
ax2.barh(1, 960, height=0.54, color=NAVY, zorder=3)
ax2.barh(3, 1800, height=0.54, color=TEAL, zorder=3)
# Range bar for index 2 (£230 to £1,200/yr)
ax2.barh(2, 230, height=0.54, color="#F3E1EC", zorder=3)
ax2.barh(2, 1200 - 230, left=230, height=0.54, color=BURGUNDY, zorder=3)

annots_b = [
    (676, "£636/yr (£53/month average liquidity restored)", AMBER),
    (1000, "£960/yr (£19/week avg across ~480k–520k homes)", NAVY),
    (1240, "£230 to £1,200/yr (paid by landlord, not tenant)", BURGUNDY),
    (1840, "Up to £1,800/yr (£150/month max)", "#1D7A72"),
]
for idx, (xpos, txt, col) in enumerate(annots_b):
    ax2.text(xpos, idx, txt, va="center", ha="left", fontsize=8.8, fontweight="bold", color=col)

ax2.set_yticks(y_b)
ax2.set_yticklabels(labels_b, fontsize=8.8, fontweight="bold", color="#1A202C")
ax2.set_xlim(0, 2950)
ax2.set_xticks([0, 500, 1000, 1500, 2000])
ax2.xaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"£{int(x):,}"))
ax2.tick_params(axis="x", labelsize=8.5, colors="#4A5568")
ax2.set_xlabel("Annual Household Relief or Protection (£/year, constant 2026 prices)", fontsize=9.0, fontweight="bold", color="#1A202C", labelpad=5)
ax2.set_title("B. Concrete Annual Relief for Local Households (£/year, 2026 prices)", loc="left", fontsize=10.5, fontweight="bold", color="#0F2942", pad=8)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)

# Source footer
fig.text(
    0.02, 0.015,
    "Source: Project DELTA Fiscal Model v0.5.2 (DELTA_v0.5.2_Locked_Tables.md, Tables 1, 1A, 2 and 2A; PP-1).\n"
    "Constant 2026 prices; Panel B uses a single unified £/year denominator across all household measures.",
    fontsize=7.8, style="italic", color="#4A5568", ha="left", va="bottom"
)

plt.subplots_adjust(left=0.27, right=0.97, top=0.86, bottom=0.12)
plt.savefig("pb1d_fig2_fairness_and_relief.png", dpi=300, facecolor="#FFFFFF", bbox_inches="tight", pad_inches=0.18)
plt.close()
```

---

## 5. Automated QA Checklist Before Export
- [ ] Zero overlapping or clipped text annotations at 300 DPI.
- [ ] Plain `#FFFFFF` background, single-axis panels only, accessible Project DELTA palette.
- [ ] Panel B bars all strictly use `£/year` (`£/yr`) with exact locked `RP-1` figures (`£1,800/yr`, `£230–£1,200/yr`, `£960/yr`, `£636/yr`).
- [ ] Source footer lines are each `<= 110` characters and contain zero raw repository paths.