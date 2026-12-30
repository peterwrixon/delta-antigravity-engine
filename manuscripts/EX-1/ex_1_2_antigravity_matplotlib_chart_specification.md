# Project DELTA — Antigravity Matplotlib Chart Specification (`EX-1-2`)

**Target Explainer:** `EX-1-2_19C_Warm_Homes_Meter_Matching_and_Fair_Landlords.md`  
**Provenance:** `Document Suite v1.1 | Model v0.6.0 (79 of 79 Automated Verification Checks Passing)`  
**Rendering Engine:** Python 3.11+ / Matplotlib 3.8+ (Agg backend, 300 DPI static PNGs on pure `#FFFFFF` background)

---

## Global House Style and Colour Palette (`presentation_standards.yaml` v1.3)

All charts in `EX-1-2` must strictly obey Project DELTA's accessible palette and typography rules:

```python
PALETTE = {
    "navy": "#1B365D",       # Primary structural headers, primary bars, core flow boxes
    "teal": "#008080",       # Positive tenant protection, Band A-C compliant tier, energy kWh
    "burgundy": "#8B1E3F",   # Landlord energy-efficiency charge, Band D-G thermal penalty
    "amber": "#D97706",      # Warning/callout accents, Band D-E transition highlights
    "slate": "#475569",      # Secondary text, axis labels, subtle connectors
    "light_bg": "#F8FAFC",   # Subtle box fills (canvas background remains #FFFFFF)
    "grid": "#E2E8F0",       # Subtle horizontal gridlines
    "white": "#FFFFFF",
}

FONT_CONFIG = {
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
}
```

**Global Anti-Overlap and Source-Line Rules:**
1. **Zero Dual-Axis Charts:** Never plot two different units on left/right y-axes of the same subplot. Use side-by-side panels (`1x2`) instead.
2. **Wrapped Source Lines:** Every `Source:` footer must be wrapped to `<= 110` characters per line, referencing `DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md`, `MHCLG EHS 2024-25`, and `RP-1 Table 2.2B` with **zero raw repository file paths**.
3. **Clean UTF-8:** Use `19°C`, `£`, `m²`, and `and` (never `&` or raw LaTeX `$...$`).
4. **Margins:** Reserve `top=0.84` for title/subtitle and `bottom=0.14` for wrapped source text; run `fig.savefig(..., dpi=300, facecolor="#FFFFFF")` without clipping annotations.

---

## Chart 1: `ex1_2_19c_landlord_loop.png` (Page 1 Primary Visual)

### 1. Purpose and Layout
A clean, publication-grade **4-step horizontal process flow diagram** illustrating Project DELTA's automated 19°C meter-matching and landlord energy-efficiency charge loop, with a bottom feedback arrow showing the commercial upgrade incentive to EPC Band C.

### 2. Dimensions and Resolution
- **Figure Size:** `12.0 x 4.6` inches (`3600 x 1380` px at **300 DPI**)
- **Coordinate System:** Single hidden-axis canvas (`ax.set_xlim(0, 12)`, `ax.set_ylim(0, 4.6)`, `ax.axis("off")`).

### 3. Exact Box Coordinates, Colours and Text Strings
Use `matplotlib.patches.FancyBboxPatch` (`boxstyle="round,pad=0.15,rounding_size=0.18"`, `linewidth=1.8`).

| Step | Box `(x, y, w, h)` | Border / Header Fill | Step Title (Bold 10.5pt) | Body Text (Regular 9.0pt, line-wrapped) |
|---|---|---|---|---|
| **Step 1** | `(0.35, 1.45, 2.45, 2.05)` | Navy `#1B365D` | `1. Address Lookup` | `12-digit OS UPRN` `\n` `identifies the exact` `\n` `dwelling and meter` `\n` `(MPAN and MPRN)` |
| **Step 2** | `(3.25, 1.45, 2.45, 2.05)` | Navy `#1B365D` | `2. Physics Engine` | `MHCLG EPC Register` `\n` `and Met Office 18-region` `\n` `weather compute exact` `\n` `19°C kWh quota` |
| **Step 3** | `(6.15, 1.45, 2.45, 2.05)` | Teal `#008080` | `3. Tenant Protected` | `100% direct meter` `\n` `payment sent upfront` `\n` `via Section 36` `\n` `(Digital Economy Act)` |
| **Step 4** | `(9.05, 1.45, 2.60, 2.05)` | Burgundy `#8B1E3F` | `4. Landlord Charge` | `Excess Band D to G` `\n` `cost (£230 to £1,200/yr)` `\n` `deducted from direct` `\n` `LHA rent transfer` |

### 4. Connectors and Feedback Loop
- **Forward Arrows:** `FancyArrowPatch` (`arrowstyle="-|>,head_width=0.35,head_length=0.5"`, `color="#475569"`, `linewidth=2.0`) connecting right-centre of Step 1 → left-centre of Step 2 (`x=2.95` to `3.10`), Step 2 → Step 3 (`x=5.85` to `6.00`), and Step 3 → Step 4 (`x=8.75` to `8.90`) at `y=2.48`.
- **Bottom Incentive Feedback Loop:** Curved or orthogonal dashed arrow (`linestyle="--"`, `color="#D97706"`, `linewidth=1.8`) running from bottom-centre of Step 4 (`x=10.35, y=1.30`) down to `y=0.72`, left to `x=4.48`, and up to bottom-centre of Step 2 (`y=1.30`).
- **Feedback Pill Label:** Centered at `(7.40, 0.72)` with white background box and amber border (`#D97706`, 9.0pt bold):
  `Commercial incentive: Insulate to EPC Band C (£7,040 mean PRS upgrade) -> Charge drops to £0/yr`

### 5. Title, Subtitle and Source Footer
- **Title (top-left, `x=0.35, y=4.25`, 13.5pt bold, Navy `#1B365D`):**  
  `How Project DELTA's 19°C Direct Meter Payment and Landlord Efficiency Charge Work`
- **Subtitle (`x=0.35, y=3.92`, 9.5pt regular, Slate `#475569`):**  
  `Automated four-step loop protecting tenants upfront while disciplining cold Band D to G private rentals`
- **Source Footer (`x=0.35, y=0.12`, 8.0pt italic, Slate `#475569`, <= 110 chars):**  
  `Source: Project DELTA Fiscal Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md), MHCLG EHS 2024-25, and RP-1 Table 2.2B.`

---

## Chart 2: `ex1_2_epc_heating_and_penalties.png` (Page 2 Data Visual)

### 1. Purpose and Layout
A clean **1x2 side-by-side panel chart** (strictly single-axis per panel) showing how building physics drives heating demand and net utility costs across EPC Bands A through G (Panel A), alongside the exact automated landlord energy-efficiency charge (Panel B).

### 2. Dimensions and Resolution
- **Figure Size:** `12.0 x 5.2` inches (`3600 x 1560` px at **300 DPI**)
- **Subplots:** `fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 5.2), gridspec_kw={"wspace": 0.24})`

### 3. Verified Locked Data Arrays (From `RP-1` Table 2.2B)

```python
epc_bands = ["Band A", "Band B", "Band C\n(Target)", "Band D", "Band E", "Band F", "Band G"]

# Panel A: Delivered 19°C Heating Energy (kWh/yr) and Blended Net Utility Cost (£/yr)
delivered_kwh = [5600, 7300, 9600, 13000, 16000, 21000, 26000]
blended_net_cost_gbp = [1900, 2000, 2200, 2400, 2700, 3000, 3400]

# Panel B: Automated PRS Landlord Energy-Efficiency Charge (£/yr)
landlord_charge_gbp = [0, 0, 0, 230, 510, 850, 1200]
```

### 4. Panel-by-Panel Specification

#### Panel A (Left): `Delivered 19°C Energy Demand (kWh/yr) and Blended Net Cost`
- **Chart Type:** Vertical bar chart of `delivered_kwh` (`bar_width=0.58`).
- **Bar Colours:** Bands A–C in Teal (`#008080`); Bands D–G in Navy (`#1B365D`).
- **Y-Axis:** `0` to `31,000` kWh/yr (`yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))`), label `Delivered Energy (kWh/year)` in 9.5pt Slate.
- **Direct Data Labels (Anti-Overlap Rule):** Above each bar (`y = val + 650`), place a two-line centred label (8.5pt bold):
  - Line 1 (Navy/Teal): `f"{kwh:,} kWh"`
  - Line 2 (Slate `#475569`, 8.0pt regular): `f"(£{cost:,}/yr)"`
- **Gridlines:** Subtle horizontal gridlines (`#E2E8F0`, `axis="y"`, `zorder=0`); remove top and right spines.

#### Panel B (Right): `Automated PRS Landlord Energy-Efficiency Charge (£/yr)`
- **Chart Type:** Vertical bar chart of `landlord_charge_gbp` (`bar_width=0.58`).
- **Bar Colours:** Bands A–C (`£0`) show a crisp baseline marker; Bands D–E in Amber (`#D97706`); Bands F–G in Burgundy (`#8B1E3F`).
- **Y-Axis:** `0` to `1,450` £/yr (`yaxis.set_major_formatter(StrMethodFormatter("£{x:,.0f}"))`), label `Annual Landlord Charge (£/year)` in 9.5pt Slate.
- **Direct Data Labels (Anti-Overlap Rule):**
  - For Bands A, B, C (`val == 0`): place `£0` in Teal (`#008080`, 8.5pt bold) at `y = 35` above the x-axis baseline.
  - For Bands D–G (`val > 0`): place `f"£{val:,}"` in Burgundy/Amber (9.0pt bold) at `y = val + 35`.
- **Benchmark Callout:** Add a clean vertical dashed divider between `Band C` and `Band D` (`x=2.5`, `color="#94A3B8"`, `linestyle="--"`) with a small non-overlapping annotation at `(2.62, 1320)` (8.2pt italic Slate): `Band D-G: excess cost deducted from LHA`.
- **Gridlines:** Subtle horizontal gridlines (`#E2E8F0`, `axis="y"`, `zorder=0`); remove top and right spines.

### 5. Title, Subtitle and Source Footer
- **Figure Suptitle (`x=0.06, y=0.95`, ha=`left`, 13.5pt bold, Navy `#1B365D`):**  
  `Building Physics Drives a Fourfold Energy Gap — and Sets the Automated Landlord Charge`
- **Figure Subtitle (`x=0.06, y=0.895`, ha=`left`, 9.5pt regular, Slate `#475569`):**  
  `Delivered 19°C heating demand, blended net utility cost (including water and broadband), and PRS Band D to G charges`
- **Source Footer (`x=0.06, y=0.03`, ha=`left`, 8.0pt italic, Slate `#475569`, wrapped <= 110 chars):**  
  `Source: Project DELTA Fiscal Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md), MHCLG EHS 2024-25, and RP-1 Table 2.2B.` `\n` `Notes: Blended net utility cost reflects 82% dual-fuel and 18% electric-only homes, 67 m² mean floor area, water, and broadband.`