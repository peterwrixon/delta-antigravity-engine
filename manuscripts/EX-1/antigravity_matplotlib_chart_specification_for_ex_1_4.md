# Antigravity Matplotlib Chart Specification — EX-1-4 (`48-Hour Right-to-Repair and Circular Appliances`)

**Target Explainer:** `EX-1-4_48_Hour_Right_to_Repair_and_Circular_Appliances.md`  
**Provenance:** `Document Suite v1.1 | Model v0.6.0 (79 of 79 Automated Verification Checks Passing)`  
**Data Sources:** `DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md`, `PP-1.md`, and `RP-1.md` (Sections 3.2 and 4.3; Table 4.1)

---

## Global Styling and Rendering Contract (Mandatory)

* **Output Format:** 300 DPI static PNGs (`dpi=300`, `bbox_inches='tight'`, `pad_inches=0.18`), plain `#FFFFFF` background, zero drop shadows, zero 3D effects, zero dual-axis charts.
* **Typography:** `DejaVu Sans` (or `Inter` / `Arial` fallback); crisp hierarchy: Figure Title `13pt Bold` (`#1B365D`), Subtitle `9.5pt Regular` (`#4A5568`), Panel Titles `11pt Bold` (`#1B365D`), Axis/Node Labels `9.5pt Bold/Regular` (`#1A202C`), Data Callouts `9.5pt Bold`, Source/Footer `8pt Italic` (`#4A5568`).
* **Project DELTA Colour Palette:**
  * Primary Navy: `#1B365D` (Core structure, Stage 1 / Comp 6A, headings)
  * Teal: `#008080` (Circular-economy wins, passing thresholds, Stage 2 / Comp 6B)
  * Burgundy / Crimson: `#8B1E3F` (Legacy failure, rejected baselines, retail cash grant waste)
  * Amber / Gold: `#D97706` (Stress tests, rural uplift, cryptographic gates)
  * Slate Grey: `#64748B` (Neutral dividers, secondary annotations, threshold lines)
  * Soft Tint Fills: Navy Tint `#EEF2F7`, Teal Tint `#E6F4F4`, Burgundy Tint `#F9ECEF`, Amber Tint `#FEF5E7`.
* **Anti-Overlap and Wrapping Rules:**
  * Every `Source:` line MUST wrap cleanly to **<= 110 characters per line**, referencing strictly `DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md` and `RP-1 Sections 3.2 and 4.3` (zero raw repo file paths).
  * Minimum `0.15` axes-fraction padding between text callouts and bar edges or threshold lines.
  * Clean UTF-8 symbols (`£`, `°C`, `–`, `→`) everywhere; zero raw LaTeX `$...$`.
  * Always use `and` instead of `&` across all titles, labels, legends, and footnotes.

---

## Chart 1: `ex1_4_three_stage_appliance_portal.png`

### Purpose and Layout
A clean, horizontal 3-stage process and circular-flow diagram for **Page 1** illustrating how Project DELTA Component 6 handles **800,000 to 860,000 annual appliance breakdowns and unfurnished-tenancy requests** (~12% of paid Universal Credit households).

* **Canvas Dimensions:** `figsize=(10.5, 4.8)` inches (`3150 × 1440 px` at 300 DPI).
* **Coordinate System:** Single clean `ax = fig.add_axes([0.02, 0.14, 0.96, 0.72])` with `ax.set_xlim(0, 100)`, `ax.set_ylim(0, 52)`, `ax.axis('off')`.

### Exact Elements and Anti-Overlap Coordinates

1. **Header Block (Figure-level):**
   * Title (`y=0.95`, `x=0.02`, left-aligned): `Project DELTA Component 6: Three-Stage Circular-Economy Appliance Portal`
   * Subtitle (`y=0.89`, `x=0.02`, left-aligned): `Handling 800,000 to 860,000 annual breakdowns and unfurnished-tenancy moves (~12% of paid UC households)`

2. **Stage 1 Box (`x=2` to `x=30`, `y=14` to `y=46`):**
   * `FancyBboxPatch` fill `#EEF2F7`, border `#1B365D` (`lw=1.8`), header bar `#1B365D` (`y=40` to `46`) with white bold text: `STAGE 1: 48-HOUR REPAIR`
   * Body text (left-aligned at `x=3.5`, line spacing `4.2` units):
     * `• Local CCS engineer within 48h`
     * `• £95/job grant (+£35 rural uplift)`
     * `• Solves 55% of faults (~440k–480k/yr)`
     * `• 12-month warranty (+4–6 yrs life)`
   * Bottom Highlight Pill (`x=3.5` to `28.5`, `y=15.5` to `20.5`, fill `#008080`, white bold text): `Diverts 27k–29k tonnes e-waste/yr`

3. **Arrow 1→2 (`x=30.2` to `x=35.8`, `y=30`):**
   * Bold `#D97706` arrow (`FancyArrowPatch`, `mutation_scale=16`).
   * Label centred above arrow (`x=33`, `y=35.5`, `8pt Bold`, `#D97706`): `45% Unrepairable\n(BER Code)`

4. **Stage 2 Box (`x=36` to `x=64`, `y=14` to `y=46`):**
   * `FancyBboxPatch` fill `#E6F4F4`, border `#008080` (`lw=1.8`), header bar `#008080` (`y=40` to `46`) with white bold text: `STAGE 2: WHOLESALE A-RATED`
   * Body text (left-aligned at `x=37.5`):
     * `• Cryptographic BER code gate`
     * `• Or verified unfurnished move`
     * `  (~110k–120k moves/yr)`
     * `• £310/unit OEM (38% below £500)`
     * `• ~580k–630k units/yr installed`
   * Bottom Highlight Pill (`x=37.5` to `62.5`, `y=15.5` to `20.5`, fill `#1B365D`, white bold text): `Old unit WEEE-recycled + 180–260 kWh saved`

5. **Arrow 2→3 (Split Fork at `x=64.2` to `x=70.0`):**
   * Upper fork to `y=38` (`#1B365D`) and lower fork to `y=22` (`#008080`).

6. **Stage 3 Split Cards (`x=70` to `x=98`):**
   * **Top Card — Component 6A (`y=31.5` to `y=46`):**
     * Fill `#EEF2F7`, border `#1B365D` (`lw=1.8`), header `#1B365D`: `STAGE 3A: NON-REPAYABLE GRANT`
     * Body (`x=71.5`): `• Severely disabled (LCWRA) and carers (~40%)\n• 100% grant-funded (plus Stage 1 repairs)\n• Budget: £0.1bn/yr day-to-day spending`
   * **Bottom Card — Component 6B (`y=14` to `y=28.5`):**
     * Fill `#FEF5E7`, border `#D97706` (`lw=1.8`), header `#D97706`: `STAGE 3B: DEFERRED PAYE LOAN`
     * Body (`x=71.5`): `• Unemployed and working claimants (~60%)\n• £0 repaid below £24,500/yr; 3.0% PAYE above\n• Budget: £0.1bn/yr recoverable lending`

7. **Bottom Circular-Economy Banner (`x=2` to `x=98`, `y=3` to `y=10`):**
   * Light grey rounded strip (`#F8FAFC`, border `#CBD5E1`), centred `8.5pt Bold` (`#1B365D`):
     `Built on Live CCS Framework RM6213  |  Zero In-Benefit Debt Deductions  |  ~4,500–4,900 UK Technician and Logistics Roles`

8. **Wrapped Source Footer (`y=0.03`, `x=0.02`, <= 110 chars/line):**
   * Line 1: `Source: Project DELTA Fiscal Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md) and RP-1 Sections 3.2 and 4.3.`
   * Line 2: `Notes: Constant 2026 prices. BER = Beyond Economic Repair. WEEE = Waste Electrical and Electronic Equipment.`

---

## Chart 2: `ex1_4_appliance_economics_and_recovery.png`

### Purpose and Layout
A side-by-side two-panel analytical chart for **Page 2** proving (Panel A) delivery neutrality against unrestricted retail cash grants and (Panel B) compliance with international public accounting recoverability rules (>50% expected present-value recovery).

* **Canvas Dimensions:** `figsize=(10.5, 4.6)` inches (`3150 × 1380 px` at 300 DPI).
* **Grid Specification:** `fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.6), gridspec_kw={'width_ratios': [1.0, 1.15], 'wspace': 0.28})`, with `fig.subplots_adjust(top=0.80, bottom=0.22, left=0.07, right=0.97)`.
* **Header Block (Figure-level):**
  * Title (`y=0.94`, `x=0.07`): `Component 6 Delivery-Neutrality Cost Proof and Public Balance-Sheet Recoverability`
  * Subtitle (`y=0.88`, `x=0.07`): `Constant 2026 prices; Panel B derived from 50,000 stochastic Monte Carlo draws (RP-1 Table 4.1)`

### Panel A: Annual Public Outlay — Cash Grants vs. Component 6 (`ax1`)
* **Panel Title:** `A. Annual Public Cost: Retail Cash vs. Component 6`
* **Chart Type:** Vertical bar / stacked bar chart (strictly single y-axis: `Annual Outlay (£ billion)` from `0.0` to `0.50`, ticks every `0.10`).
* **Bars (2 categories, `width=0.52`):**
  1. `Unrestricted £500\nRetail Cash Grants`: Single bar height `0.40`, fill `#8B1E3F` (Burgundy).
     * Value label above bar (`y=0.415`, bold `#8B1E3F`): `~£0.40bn/yr\n(Day-to-day deficit)`
     * Internal annotation (`y=0.18`, white `8.5pt`): `4x grant cost;\n~29k t e-waste`
  2. `Project DELTA\nComponent 6 (6A + 6B)`: Stacked bar:
     * Bottom segment (`0.00` to `0.10`): `#1B365D` (Navy) — `Comp 6A Grant: £0.1bn`
     * Top segment (`0.10` to `0.20`): `#008080` (Teal) — `Comp 6B Loan: £0.1bn`
     * Value label above bar (`y=0.215`, bold `#1B365D`): `£0.20bn/yr total\n(£0.1bn grant + £0.1bn loan)`
* **Spines and Grid:** Remove top and right spines; light horizontal gridlines (`#E2E8F0`, `ls='--'`, `lw=0.7`, `zorder=0`); bars at `zorder=3`.
* **Legend:** Compact 2-item legend at top right of Panel A (`Comp 6A: Day-to-Day Grant`, `Comp 6B: Recoverable Lending`), `frameon=False`, `fontsize=8`.

### Panel B: Component 6B Expected Present-Value Recovery (`ax2`)
* **Panel Title:** `B. Component 6B Present-Value Recovery vs. 50% Rule`
* **Chart Type:** Horizontal bar chart (strictly single x-axis: `Expected Present-Value Recovery (%)` from `0` to `72`, ticks every `10`).
* **Bars (3 categories, bottom to top, `height=0.52`):**
  1. `Rejected 10-Yr Baseline\n(2.0% PAYE, Legacy Re-Emp)`: `34%`, fill `#8B1E3F` (Burgundy).
     * Label at `x=35.5`: `34% (Fails: Grant)` in bold `#8B1E3F`.
  2. `Comp 6B Recession Stress\n(Severe -8pp Re-Emp Shock)`: `51%`, fill `#D97706` (Amber).
     * Label at `x=52.5`: `51% (Passes)` in bold `#D97706`.
  3. `Comp 6B Central Design\n(20-Yr, 3.0% PAYE >£24.5k)`: `57%`, fill `#008080` (Teal).
     * Label at `x=58.5`: `57% (Passes)` in bold `#008080`.
* **Threshold Reference Line:**
  * Vertical dashed line at `x=50` (`color='#1B365D'`, `ls='--'`, `lw=1.6`, `zorder=4`).
  * Callout box positioned cleanly above the top bar at `x=50`, `y=2.45` (ha=`center`, `8.5pt Bold`, `#1B365D`, white bbox with `#1B365D` edge): `50% International Asset Threshold`
* **Spines and Grid:** Remove top and right spines; light vertical gridlines (`#E2E8F0`, `ls='--'`, `lw=0.7`, `zorder=0`); `ax2.set_ylim(-0.55, 2.75)` to guarantee zero overlap with the threshold callout.

### Wrapped Source Footer (Figure-level, `y=0.03`, `x=0.07`, <= 110 chars/line)
* Line 1: `Source: Project DELTA Fiscal Model v0.6.0 (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md) and RP-1 Sections 3.2 and 4.3.`
* Line 2: `Notes: International public accounting recoverability rules require >50% expected PV recovery for F.4 assets.`