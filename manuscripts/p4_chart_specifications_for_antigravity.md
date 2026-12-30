# Project DELTA Pillar 4: Deterministic Matplotlib Chart Specifications for Antigravity

**Pipeline Target:** `delta-antigravity-engine` (Model v0.6.0; Document Suite v1.1; `presentation_standards.yaml` v1.3)  
**Deliverables:** `fig_p4_who_pays.png`, `fig_p4_50yr_trajectory.png`, and `fig_p4_stress_matrix.png`  
**Global Rendering Contract:** Plain `#FFFFFF` background; 300 DPI PNG output; strictly single-axis panels (zero dual-axis charts); UK English with `and` instead of `&` throughout; wrapped `Source:` lines strictly `<= 110` characters per line referencing `DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md` (zero raw directory prefixes).

---

## Global Design System and Colour Palette (WCAG AA/AAA Compliant)

All three figures share the Project DELTA Pillar 4 visual family:

| Colour Role | Hex Code | Usage Across Pillar 4 Charts |
|---|---|---|
| **Slate-Navy (Primary)** | `#1B365D` | Active UK Lead (`Portfolio A+`), primary bars, main titles, zero-extra-direct-tax majority bars |
| **Deep-Teal (Secondary)** | `#007377` | Co-Lead (`Portfolio B`), Standalone Pillar 2 highlight, surplus regions, SPTSA self-amortising debt curve |
| **Burgundy (Alert / Risk)** | `#8C1D40` | Deficit / Stability Rule breach markers, England-Only `Portfolio A` benchmark, Track B transition bridge |
| **Warm-Bronze (Accent)** | `#B46A28` | 30% Pension Relief Cap segment, secondary callouts, +10pp CGT stress highlight |
| **Steel-Blue (Supporting)** | `#4A777A` | Secondary tax-base segments (High-Value Property, Bank Surcharge) |
| **Soft-Slate (Neutral)** | `#6B7C93` | Minor tax-base segments (LLP NICs, Share Buybacks, HMRC Compliance), subtitles, source footers |
| **Light-Grid / Divider** | `#D9E2EC` | Subtle horizontal/vertical gridlines (`linewidth=0.7`, `alpha=0.8`), panel dividers |
| **Canvas Background** | `#FFFFFF` | Pure white figure and axes background (`facecolor="#FFFFFF"`) |

**Typography:** Sans-serif (`DejaVu Sans` or `Arial`, fallback `Helvetica`). Title: 13pt bold `#1B365D`; Subtitle: 9.5pt regular `#334E68`; Panel Titles: 10.5pt bold `#1B365D`; Axis Labels: 9pt bold `#334E68`; Tick Labels: 8.5pt `#334E68`; Data Labels and Callouts: 8pt bold; Source Footer: 7.5pt italic `#6B7C93`. Spines: remove `top` and `right` spines on all panels; retain subtle `left` and `bottom` spines (`#9FB3C8`, `linewidth=0.8`).

---

## Chart 1: `fig_p4_who_pays.png`

**Used In:** `PB-4A` (Page 2) and `EX-4-1` (Page 1, Visual-First Lead)

### 1.1 Layout and Geometry
* **Chart Type:** Two-panel side-by-side horizontal bar chart (strictly single-axis per panel).
* **Figure Size:** `11.5 × 5.2` inches at `300 DPI` (`3450 × 1560` px).
* **GridSpec:** `ncols=2, width_ratios=[1.0, 1.35], wspace=0.32`.
* **Margins:** `left=0.16, right=0.97, top=0.80, bottom=0.18`.

### 1.2 Titles, Labels and Source Line
* **Suptitle (left-aligned, `x=0.04, y=0.95`):** `Who Pays: Modular Household Reach and Mature Tax Portfolio Mix`
* **Subtitle (left-aligned, `x=0.04, y=0.89`):** `Standalone Higher Education leaves over 98% of UK households paying £0 extra direct tax; Full 3-Pillar DELTA leaves 80% to 84% untouched.`
* **Panel A Title:** `Panel A: UK Households Paying £0 Extra Direct Tax`
* **Panel A X-Axis:** `Share of UK Households (%)` | Limits: `[0, 108]` | Ticks: `[0, 20, 40, 60, 80, 100]` formatted as `0%` to `100%`.
* **Panel B Title:** `Panel B: Mature Annual Tax Yield by Measure (£bn, Year 5+)`
* **Panel B X-Axis:** `Mature Net Annual Revenue (£ billion, 2026 prices)` | Limits: `[0, 36.0]` | Ticks: `[0, 5, 10, 15, 20, 25, 30, 35]` formatted as `£0bn` to `£35bn`.
* **Wrapped Source Line (`x=0.04, y=0.03`, `<= 110` chars/line):**
  ```text
  Source: Project DELTA Fiscal Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md, Tables 1, 1A and F1; RP-4 Tables 2.2
  and 3.1) and HMRC Table 2.1 (July 2026). Full DELTA range reflects the 30% pension relief cap (~4.3m to 4.6m HHs).
  ```

### 1.3 Exact Verified Data Arrays

**Panel A — Zero-Extra-Direct-Tax Household Share (%):**
```python
panel_a_labels = [
    "Standalone Pillar 2\n(HE Only; 3 Levies)",
    "Portfolio A\n(England-Only Benchmark)",
    "Portfolio B\n(Full DELTA Co-Lead)",
    "Portfolio A+\n(Full DELTA UK Lead)",
]
# Bar heights use locked lower bound (98.0) and locked range midpoints (83.0, 81.0, 81.0)
# Direct text labels display the exact locked ranges verbatim.
panel_a_values = [98.0, 83.0, 81.0, 81.0]
panel_a_text_labels = [">98%", "~82% to 84%", "~80% to 82%", "~80% to 82%"]
panel_a_colors = ["#007377", "#8C1D40", "#4A777A", "#1B365D"]
```

**Panel B — Stacked Horizontal Bar of Mature Net Annual Yield (£bn, Year 5+):**
```python
panel_b_portfolios = [
    "Standalone Pillar 2\n(£6.1bn)",
    "Portfolio B Co-Lead\n(£29.6bn)",
    "Portfolio A+ UK Lead\n(£30.7bn)",
]

panel_b_components = {
    "CGT Reform (RRA or Graduated)": [0.00, 6.80, 10.50],       # #1B365D
    "30% Pension Relief Cap":        [0.00, 6.20,  6.20],       # #B46A28
    "High-Value Property (>£2m)":    [0.00, 4.00,  3.20],       # #007377
    "DST and Aviation Levy":         [0.00, 4.00,  3.20],       # #8C1D40
    "Permanent 8% Bank Surcharge":   [2.80, 3.80,  2.80],       # #4A777A
    "LLP NICs, Buybacks and HMRC":   [3.30, 4.80,  4.80],       # #6B7C93
    # Note: Combined minor block = LLP NICs (1.90) + Share Buybacks (1.40) + HMRC Compliance (0.00 Standalone; 1.50 Full)
}
panel_b_totals = [6.10, 29.60, 30.70]
```

### 1.4 Annotations, Anti-Overlap and Legend Placement
* **Panel A Data Labels:** Place right-aligned *outside* each bar (`x = val + 1.5`, `va="center"`, `ha="left"`, 8.5pt bold) so labels never collide with bar edges.
* **Panel A Callout Box:** Place a clean light-tinted note box (`facecolor="#F0F4F8"`, `edgecolor="#D9E2EC"`) in the lower-right open space below the `Portfolio A+` bar (`x=4, y=-0.85` in data coords or via `fig.text` below Panel A): `0% rise in PAYE Income Tax, Employee NICs, standard VAT, or family-home RNRB.`
* **Panel B Segment Labels:** Print value labels inside segments only when width `>= 3.0` (£bn) in white bold 7.5pt text; print total yield (`£6.1bn`, `£29.6bn`, `£30.7bn`) at `x = total + 0.6` in `#1B365D` bold 8.5pt.
* **Legend Placement:** Horizontal 3-column legend centred directly beneath Panel B (`bbox_to_anchor=(0.5, -0.22)`, `loc="upper center"`, `ncol=3`, `frameon=False`, 7.5pt).

---

## Chart 2: `fig_p4_50yr_trajectory.png`

**Used In:** `PB-4A` (Page 3), `PB-4B` (Page 4), and `EX-4-1` (Page 3)

### 2.1 Layout and Geometry
* **Chart Type:** Two-panel side-by-side line and bar chart (strictly single-axis per panel).
* **Figure Size:** `11.5 × 5.0` inches at `300 DPI` (`3450 × 1500` px).
* **GridSpec:** `ncols=2, width_ratios=[1.25, 1.0], wspace=0.26`.
* **Margins:** `left=0.08, right=0.97, top=0.80, bottom=0.20`.

### 2.2 Titles, Labels and Source Line
* **Suptitle (`x=0.04, y=0.95`):** `50-Year Consolidated Fiscal Trajectory and Self-Amortising Public Student Housing`
* **Subtitle (`x=0.04, y=0.89`):** `Track B borrowing stops dead at Year 4; consolidated borrowing flips into permanent surplus from Year 10 as SPTSA debt retires to £0.0bn.`
* **Panel A Title:** `Panel A: Consolidated Borrowing and Current Balance (£bn)`
* **Panel A Y-Axis:** `Borrowing (+) or Surplus (-) (£bn, 2026 prices)` | Limits: `[-9.0, 18.0]` | Ticks: `[-8, -4, 0, 4, 8, 12, 16]`. Add bold horizontal zero line (`y=0`, `color="#334E68"`, `linewidth=1.1`).
* **Panel B Title:** `Panel B: SPTSA Initial Construction PWLB Debt Stock (£bn)`
* **Panel B Y-Axis:** `Closing PWLB Debt Stock (£bn, 2026 prices)` | Limits: `[0, 88.0]` | Ticks: `[0, 20, 40, 60, 80]`.
* **Shared X-Axis (Categorical Milestone Spacing):** `["Yr 1", "Yr 5", "Yr 10", "Yr 15", "Yr 20", "Yr 25", "Yr 50"]` (`x = [0, 1, 2, 3, 4, 5, 6]`).
* **Wrapped Source Line (`x=0.04, y=0.03`, `<= 110` chars/line):**
  ```text
  Source: Project DELTA Fiscal Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md, Tables 1 and 4; Portfolio B from RP-4
  Table 1.1). Sign convention: (+) increases borrowing; (-) reduces borrowing (surplus). £0.0bn Ledger 1 offsets.
  ```

### 2.3 Exact Verified Data Arrays

**Panel A — Consolidated Post-Tax PSCBD, Post-Tax PSNB and Track B Bridge (£bn):**
```python
horizons = ["Yr 1", "Yr 5", "Yr 10", "Yr 15", "Yr 20", "Yr 25", "Yr 50"]
x_idx = [0, 1, 2, 3, 4, 5, 6]

# Lines
pa_plus_psnb  = [14.4, 10.2, -4.7, -4.3, -4.9, -5.1, -6.4]   # Solid #1B365D, marker="o", lw=2.2
pb_psnb       = [14.2, 11.3, -3.4, -3.2, -3.8, -4.0, -5.3]   # Dashed #007377, marker="s", lw=1.8
pa_plus_pscbd = [10.4, -2.1, -2.9, -3.1, -3.3, -3.0, -4.1]   # Dotted #B46A28, marker="^", lw=1.8

# Background bar at Yr 1 only (hard sunset Yr 4+ = 0.0)
track_b_bridge_pa_plus = [10.4, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0] # Bar #8C1D40, alpha=0.25, width=0.35
```

**Panel B — S.11001 Split-Spec SPTSA Initial Construction PWLB Debt (£bn):**
```python
spts_pwlb_debt = [3.0, 41.9, 75.2, 68.0, 60.0, 50.8, 0.0]     # Area + line #007377, fill alpha=0.18, marker="o"
```

### 2.4 Annotations, Anti-Overlap and Legend Placement
* **Panel A Annotations:**
  * Label `Yr 1` Track B bar (`x=0.0, y=5.2`): `Track B: £10.4bn\n(£0.0bn from Yr 4)` in `#8C1D40` 7.5pt.
  * Label `Yr 5` Portfolio A+ PSCBD (`x=1.0, y=-2.1` → `xytext=(1.15, -6.2)` with arrow): `Yr 5 Stability Rule met\n(-£2.1bn A+ / -£0.9bn B)` in `#B46A28` 7.5pt.
  * Label `Yr 10` Portfolio A+ PSNB (`x=2.0, y=-4.7` → `xytext=(2.3, -7.8)` with arrow): `Permanent surplus Yr 10+\n(-£4.7bn to -£6.4bn A+)` in `#1B365D` 7.5pt.
* **Panel B Annotations:**
  * Peak at `Yr 10` (`x=2.0, y=75.2` → `xytext=(2.35, 79.5)`): `Peak: £75.2bn (Yr 10)\n1.02m active beds` in `#1B365D` bold 8pt.
  * Extinction at `Yr 50` (`x=6.0, y=0.0` → `xytext=(4.2, 16.0)` with curved arrow): `£0.0bn initial debt by Yr 50\n(Yr-25 refurb bridge clears Yr 58)` in `#007377` bold 7.5pt.
* **Legend Placement:** Panel A legend placed in upper-right open space (`loc="upper right"`, `frameon=True`, `facecolor="#FFFFFF"`, `edgecolor="#D9E2EC"`, 7.5pt); Panel B needs no legend (single series).

---

## Chart 3: `fig_p4_stress_matrix.png`

**Used In:** `PB-4B` (Page 3)

### 3.1 Layout and Geometry
* **Chart Type:** Two-panel side-by-side grouped bar chart (Panel A) and horizontal bar chart (Panel B) (strictly single-axis per panel).
* **Figure Size:** `11.5 × 5.0` inches at `300 DPI` (`3450 × 1500` px).
* **GridSpec:** `ncols=2, width_ratios=[1.35, 1.0], wspace=0.28`.
* **Margins:** `left=0.08, right=0.97, top=0.80, bottom=0.20`.

### 3.2 Titles, Labels and Source Line
* **Suptitle (`x=0.04, y=0.95`):** `Year 5 Stability Rule Stress Matrix and Revenue Concentration Audit`
* **Subtitle (`x=0.04, y=0.89`):** `Portfolio A+ stays in Year 5 current surplus under both a -5% uniform shock and a +10pp CGT shock; Portfolio B delivers the lowest HHI.`
* **Panel A Title:** `Panel A: Year 5 Post-Tax PSCBD Under Revenue Shocks (£bn)`
* **Panel A Y-Axis:** `Year 5 Current Balance: (+) Deficit / (-) Surplus (£bn)` | Limits: `[-3.0, 5.2]` | Ticks: `[-3, -2, -1, 0, 1, 2, 3, 4, 5]`. Add bold horizontal zero line (`y=0`, `color="#334E68"`, `linewidth=1.2`) with light green/teal tint below zero (`axhspan(-3.0, 0.0, color="#007377", alpha=0.06)`).
* **Panel B Title:** `Panel B: Revenue Concentration (HHI Score; Lower = More Diversified)`
* **Panel B X-Axis:** `Herfindahl-Hirschman Index (HHI)` | Limits: `[0, 2900]` | Ticks: `[0, 500, 1000, 1500, 2000, 2500]`.
* **Wrapped Source Line (`x=0.04, y=0.03`, `<= 110` chars/line):**
  ```text
  Source: Project DELTA Fiscal Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md, Table 1A; RP-4 ¶3.6 and Table 5.1).
  Uniform shocks report full endogenous runs incl. Track B interest; +10pp CGT shock reports first-order swing.
  ```

### 3.3 Exact Verified Data Arrays

**Panel A — Grouped Vertical Bars (Year 5 Post-Tax PSCBD incl. UK RDEL Barnett, £bn):**
```python
scenarios = [
    "Central\nBaseline",
    "-5% Uniform\nShock",
    "+10pp CGT\nShock",
    "-10% Uniform\nShock",
]
x_scen = [0, 1, 2, 3]
bar_width = 0.25

pa_plus_stress = [-2.05, -0.43, -0.65, 1.17]  # #1B365D (x - bar_width)
pb_stress      = [-0.95,  0.61, -0.10, 2.15]  # #007377 (x)
pa_stress      = [ 1.34,  2.77,  2.74, 4.20]  # #8C1D40 (x + bar_width)
```

**Panel B — Horizontal Bars (HHI Concentration Diagnostic):**
```python
hhi_labels = [
    "Portfolio B\n(Co-Lead)",
    "Portfolio A+\n(UK Lead)",
    "Portfolio A\n(England-Only)",
]
hhi_values = [1586, 1978, 2309]
hhi_colors = ["#007377", "#1B365D", "#8C1D40"]
hhi_annotations = [
    "1,586\nCGT 23.0% | BE 96.8%",
    "1,978\nCGT 34.2% | BE 93.3%",
    "2,309\nCGT 38.2% | BE 104.9%",
]
```

### 3.4 Annotations, Anti-Overlap and Legend Placement
* **Panel A Data Labels:** Place numeric labels (`-2.05`, `-0.43`, etc.) strictly *above* positive bars (`y + 0.12`, `va="bottom"`) and *below* negative bars (`y - 0.14`, `va="top"`) in 7.5pt bold, preventing any overlap with the `y=0` line.
* **Panel A Zone Label:** Place `Stability Rule Met (Surplus)` in `#007377` italic 7.5pt at `x=2.7, y=-2.65` (lower-right open space below zero).
* **Panel B Data Labels:** Place two-line annotations (`hhi_annotations`) right-aligned *outside* each bar (`x = val + 45`, `va="center"`, `ha="left"`, 7.5pt bold `#334E68`) so all text fits cleanly inside `xlim=(0, 2900)`.
* **Legend Placement:** Panel A horizontal 3-item legend centred beneath the x-axis (`bbox_to_anchor=(0.5, -0.22)`, `loc="upper center"`, `ncol=3`, `frameon=False`, 8pt).