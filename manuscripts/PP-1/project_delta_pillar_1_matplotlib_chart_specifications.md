# Project DELTA Policy Paper 1 (`PP-1`) — Developer-Ready Matplotlib Chart Specifications for Antigravity

## Global Visual House Style (`presentation_standards.yaml` v1.3)

* **Resolution and Background:** 300 DPI static PNGs on plain `#FFFFFF` background; zero grid clutter (light horizontal or vertical major gridlines only at `#E5E7EB`, alpha `0.7`, `zorder=0`); top and right spines removed (`ax.spines['top'].set_visible(False)`, `ax.spines['right'].set_visible(False)`).
* **Single-Axis Mandate:** Strictly single-axis panels (zero dual-axis charts). Use side-by-side subplots (`1x2`) where two distinct units or scales are compared.
* **Typography:** Sans-serif (`DejaVu Sans` or `Arial`). Title 13 pt bold `#111827`; Subtitle 10 pt regular `#4B5563`; Axis labels 10 pt bold `#1F2937`; Tick labels 9 pt `#374151`; Data labels 8.5–9 pt bold; Source footer 8 pt italic `#6B7280` wrapped cleanly at `<= 110` characters per line with zero raw repository directory prefixes.
* **UK Government Analysis Function Accessible Palette:**
  * Primary Dark Blue: `#12436D`
  * Teal / Turquoise: `#28A197`
  * Dark Pink / Magenta (Risk / Stress / Penalty): `#801650`
  * Orange (Highlight / Sensitivity / Cap): `#F46A25`
  * Dark Grey (Baseline / Neutral / Offset): `#3D3D3D`
  * Light Purple (Secondary / Co-Lead): `#A285D1`
  * Soft Slate Fill (Band / Box): `#F3F4F6`

---

## Figure 0: `pp1_fig0_subsistence_architecture.png`

* **Chart Type and Layout:** Conceptual horizontal flow / architecture diagram (`1x1` canvas, `12.0 x 6.2` inches at 300 DPI, axes turned off).
* **Title:** `Reconciled Universal Credit Subsistence Floor: End-to-End Architecture`
* **Subtitle:** `Zero-residual reconciliation of DWP's £87.65bn 2026–27 GB UC perimeter into Components 1 to 7 (6.70m paid households)`
* **Visual Hierarchy (3 Left-to-Right Columns Connected by Crisp Arrows):**
  * **Column 1 (Left, x=0.04 to 0.28): Statutory 2026–27 Baseline (`#12436D` header box):**
    * Top Box: `DWP 2026–27 GB UC Perimeter` / `£87.65bn` / `6.70m paid HHs | £0.00bn residual`.
    * Three stacked sub-boxes beneath:
      1. `Replaced Ordinary Allowances` (`#801650` tint): `-£42.80bn` (`SA £29.80bn + Child £13.00bn`)
      2. `Status Quo Housing (UCHE)` (`#3D3D3D` tint): `£26.20bn` (`Carried symmetrically in Comp 5`)
      3. `Ringfenced Specialist Tier` (`#28A197` tint): `£18.65bn` (`LCWRA, Carer, DC, CC, TP — £0.0bn net`)
  * **Column 2 (Centre, x=0.36 to 0.68): Modular Essential Living Standards (Components 1 to 7):**
    * Stacked horizontal bars/boxes (`#12436D` for PSCBD, `#F46A25` for PSNI):
      * `Comp 1: Food, Care and Cleaning (£60/wk lead) — £28.6bn`
      * `Comp 2: 19°C EHS Tenure-EPC Utilities (net PRS) — £15.2bn`
      * `Comp 3: Hybrid Circular Clothing (£450/£480) — £6.1bn`
      * `Comp 4: RUC21 Transport and 5–18 Bus Passes — £9.5bn`
      * `Comp 5: Housing Security (LHA 34th + 100% CTR) — +£3.3bn net`
      * `Comp 6: 48-Hr Appliance Repair (6A £0.1bn; 6B £0.1bn PSNI)`
      * `Comp 7: Voluntary Hubs + Travel (7A £2.3bn; 7B £0.3bn PSNI)`
      * `DHSC Passporting (£0.5bn) + Delivery Admin (£0.3bn)`
  * **Column 3 (Right, x=0.76 to 0.97): Dual-Ledger Fiscal Guardrails:**
    * Box 1 (`#12436D`): `Steady-State Net Marginal PSCBD` / `+£23.1bn/yr` (`+£0.4bn PSNI Yrs 1–4`)
    * Box 2 (`#28A197`): `Ledger 1 Funding (Portfolio A+)` / `Yr 5 Post-Tax PSCBD: -£2.1bn` (`£0.0bn prevention credited`)
    * Box 3 (`#F46A25`): `Four Hard Red Lines` / `£0.00bn residual | £18.65bn untouched | £0.0bn L2 in L1 | £0.0bn time monetised`
* **Anti-Overlap Notes:** Use `FancyBboxPatch` with `boxstyle="round,pad=0.015"` and explicit vertical spacing (`dy >= 0.095` in figure coordinates). Keep arrows horizontal or gently curved (`rad=0.08`) between column edges so zero text overlaps lines.
* **Source Footer:** `Source: Project DELTA Fiscal Model v0.5.2 locked tables (Tables 2 and 2A) and RP-1 Section 1.4. Constant 2026 prices.`

---

## Figure 1: `pp1_fig1_perimeter_bridge.png`

* **Chart Type and Layout:** Vertical waterfall bridge chart (`1x1` panel, `10.5 x 5.5` inches at 300 DPI).
* **Title:** `Zero-Residual Decomposition of DWP's £87.65bn 2026–27 GB UC Perimeter`
* **Subtitle:** `100% of statutory spending accounted for across 6.70 million paid households (£0.00bn unallocated residual)`
* **Exact Data Arrays:**
  * `labels = ["DWP 2026–27\nGB UC Forecast", "Replaced Ordinary\nAllowances (SA+Child)", "Status Quo Housing\nElement (UCHE)", "LCWRA and\nCarer Element", "Disabled Child,\nChildcare and TP", "Unallocated\nResidual"]`
  * `values = [87.65, -42.80, -26.20, -14.50, -4.15, 0.00]` *(Note: `Disabled Child £2.00bn + Childcare £0.80bn + Transitional Protection £1.35bn = £4.15bn`; total retained specialist = `£18.65bn`)*
  * `bottoms = [0.00, 44.85, 18.65, 4.15, 0.00, 0.00]`
  * `heights = [87.65, 42.80, 26.20, 14.50, 4.15, 0.00]`
  * `colors = ["#12436D", "#801650", "#3D3D3D", "#28A197", "#28A197", "#F46A25"]`
* **Axis Labels:** Y-axis: `£ billion (constant 2026 prices)`, `ylim=(0, 100)`.
* **Callouts and Anti-Overlap Notes:** Place exact value labels (`£87.65bn`, `-£42.80bn`, `-£26.20bn`, `-£14.50bn`, `-£4.15bn`, `£0.00bn`) 2.0 units above the top of each bar. Add a subtle dashed connector line (`#9CA3AF`, `lw=0.8`) between consecutive step levels. Add a bracket or text callout above bars 4–5: `Ringfenced Specialist Tier: £18.65bn (£0.0bn net marginal)` at `y=26`, well clear of bar tops.
* **Source Footer:** `Source: Project DELTA Fiscal Model v0.5.2 locked tables (Table 2A) and RP-1 Table 1.1. OBR Oct 2026 memo: £87.95bn.`

---

## Figure 2: `pp1_fig2_components_breakdown.png`

* **Chart Type and Layout:** Horizontal bar chart showing Net Marginal PSCBD impacts (`1x1` panel, `11.0 x 6.5` inches at 300 DPI).
* **Title:** `Steady-State RP-1 Net Marginal Current Budget (PSCBD) by Component`
* **Subtitle:** `Gross components minus £42.8bn replaced ordinary allowances yield +£23.1bn/yr Net Marginal PSCBD (constant 2026 prices)`
* **Exact Data Arrays (ordered top-to-bottom):**
  * `labels = ["Comp 1: Food, Care and Cleaning (£60/wk)", "Comp 2: 19°C Tenure-EPC Utilities (net PRS)", "Comp 4: RUC21 Transport and 5–18 Passes", "Comp 3: Hybrid Circular Clothing", "Comp 5: Housing Security (net of £26.2bn UCHE)", "Comp 7A: Voluntary Hubs and Residual Travel", "DHSC Pharmacy First and Maternity", "Delivery Administration Overhead", "Comp 6A: Essential Appliance Grants", "Retained Specialist Tier (£18.7bn symmetric)", "Less: Replaced Ordinary UC Allowances", "TOTAL Net Marginal PSCBD"]`
  * `net_values = [28.6, 15.2, 9.5, 6.1, 3.3, 2.3, 0.5, 0.3, 0.1, 0.0, -42.8, 23.1]`
  * `colors = ["#12436D"]*9 + ["#9CA3AF", "#801650", "#28A197"]`
* **Axis Labels:** X-axis: `Net Marginal PSCBD Impact (£ billion per year)`, `xlim=(-48, 35)`. Vertical zero line at `x=0` (`#1F2937`, `lw=1.0`).
* **Callouts and Anti-Overlap Notes:** Place value labels `0.6` units right of positive bars (`+£28.6bn`, etc.) and `0.6` units left of the negative bar (`-£42.8bn`, `ha='right'`). Add a small footer note box inside bottom-right whitespace: `Excluded PSNI (Years 1–4): Comp 6B £0.1bn + Comp 7B £0.3bn = +£0.4bn/yr`.
* **Source Footer:** `Source: Project DELTA Fiscal Model v0.5.2 locked tables (Table 2) and RP-1 Table 1.2. 6.70 million paid UC households.`

---

## Figure 3: `pp1_fig3_transport_and_epc.png`

* **Chart Type and Layout:** Side-by-side `1x2` subplot (`12.5 x 5.5` inches at 300 DPI).
* **Overall Suptitle:** `Empirical Anchors for Utilities (Component 2) and Mobility (Component 4)`
* **Panel A (Left): Stacked Horizontal Bar Chart — EHS 2024–25 Tenure EPC Distributions (%)**
  * **Panel Title:** `A. Tenure EPC Band Shares (EHS 2024–25)`
  * **Exact Data Arrays:**
    * `tenures = ["Social Rented\n(37.9% paid UC)", "Owner-Occupied\n(35.8% No-HE)", "Private Rented\n(24.4% paid UC)"]`
    * `epc_ac = [74.0, 53.0, 51.0]` (`#28A197`)
    * `epc_d = [24.0, 37.0, 37.0]` (`#F46A25`)
    * `epc_eg = [2.0, 10.0, 12.0]` (`#801650`) *(PRS: 9% E + 3% F–G; Owner: 7% E + 3% F–G; SRS: 2% E + ~0% F–G)*
  * **Axis:** X-axis `Share of Dwellings (%)`, `xlim=(0, 100)`.
  * **Callout:** Below PRS bar, concise annotation: `PRS Band D–G (49%) triggers £230–£1,200/yr landlord LHA clawback`.
* **Panel B (Right): Horizontal Bar Chart — Component 4 Transport Breakdown (£bn)**
  * **Panel Title:** `B. Comp 4 Transport Outlay (£9.48bn Lead)`
  * **Exact Data Arrays:**
    * `sub_comps = ["Urban Primary Adult\n(5.90m @ £1,080)", "Rural Primary Adult\n(0.80m @ £1,680)", "Filtered 5–18 Passes\n(2.94m @ £320)", "Urban Second Adult\n(0.97m @ £702)", "Rural Second Adult\n(0.13m @ £1,092)"]`
    * `outlays = [6.37, 1.35, 0.94, 0.68, 0.14]`
    * `colors = ["#12436D", "#28A197", "#F46A25", "#5B84B1", "#7FC8C2"]`
  * **Axis:** X-axis `Annual Outlay (£ billion)`, `xlim=(0, 7.6)`.
  * **Anti-Overlap Notes:** Label each bar cleanly to the right (`£6.37bn (67.2%)`, etc.). Add compact note in bottom-right: `5–15 age sensitivity: £9.36bn (-£0.12bn)`.
* **Source Footer:** `Source: MHCLG EHS 2024–25 Ch. 2, Project DELTA Fiscal Model v0.5.2 (Table 2B) and RP-1 Tables 2.2A, 2.2B and 2.3.`

---

## Figure 4: `pp1_fig4_fiscal_and_sensitivities.png`

* **Chart Type and Layout:** Side-by-side `1x2` subplot (`13.0 x 5.8` inches at 300 DPI).
* **Overall Suptitle:** `Consolidated Ledger 1 Trajectory and RP-1 Borrowing Sensitivities`
* **Panel A (Left): Multi-Line Chart — Consolidated Post-Tax PSCBD and PSNB (Years 1 to 50)**
  * **Panel Title:** `A. Consolidated Ledger 1 Balance (Years 1 to 50)`
  * **Exact Data Arrays:**
    * `years = [1, 5, 10, 15, 20, 25, 50]`
    * `pa_pscbd = [10.4, -2.1, -2.9, -3.1, -3.3, -3.0, -4.1]` (`#12436D`, solid, circle markers, label `Portfolio A+ Post-Tax PSCBD`)
    * `pa_psnb = [14.4, 10.2, -4.7, -4.3, -4.9, -5.1, -6.4]` (`#28A197`, dashed, square markers, label `Portfolio A+ Post-Tax PSNB`)
    * `pb_pscbd = [10.2, -0.9, -1.7, -2.0, -2.2, -1.9, -3.0]` (`#A285D1`, dotted, triangle markers, label `Portfolio B Post-Tax PSCBD`)
  * **Axis:** X-axis `Programme Horizon Year`, Y-axis `Borrowing (+) / Surplus (-) (£ billion)`, `ylim=(-8, 17)`. Horizontal zero line (`#1F2937`, `lw=1.0`).
  * **Callouts:** Annotate Year 5 Stability Rule clearance (`Yr 5 PSCBD: -£2.1bn`) and Year 10 PSNB flip (`Yr 10 PSNB: -£4.7bn`).
* **Panel B (Right): Horizontal Tornado Chart — Annual Ledger 1 Borrowing Deltas (£bn)**
  * **Panel Title:** `B. Annual Ledger 1 Sensitivity Bounds (£bn)`
  * **Exact Data Arrays:**
    * `channels = ["RP-4 Tax Yield (±10–11%)", "Comp 1 High Basket (£66/wk)", "Macro Shock A (±20% Energy)", "Macro Shock B (+100bps)", "LHA 2024 Catch-Up", "Nil-Award Caseload (7.20m)", "CCS Energy Discount (0%)", "Comp 7A Voluntary Hubs", "In-Work Labour Supply", "Comp 4 Passes (5–15 vs 5–18)"]`
    * `low_deltas = [-3.1, 0.0, -2.0, -0.9, 0.0, 0.6, 0.0, -0.6, -0.4, -0.12]` (`#28A197`)
    * `high_deltas = [3.4, 3.1, 2.0, 1.8, 1.6, 1.4, 1.15, 0.9, 0.5, 0.0]` (`#801650`)
  * **Axis:** X-axis `Delta vs Central Baseline (£ billion/yr)`, `xlim=(-4.0, 4.2)`. Vertical zero line at `x=0`.
  * **Anti-Overlap Notes:** Place exact end-labels outside each bar (`+£3.1bn`, `-£3.1bn`, etc.) with `0.12` horizontal padding.
* **Source Footer:** `Source: Project DELTA Fiscal Model v0.5.2 locked tables (Tables 1 and 1A) and RP-1 Table 8.1. Constant 2026 prices.`

---

## Figure 5: `pp1_fig5_ledger2_prevention.png`

* **Chart Type and Layout:** Side-by-side `1x2` subplot (`12.5 x 5.4` inches at 300 DPI).
* **Overall Suptitle:** `Quarantined Ledger 2 Prevention Pathways and Unaggregated Civic-Capacity Streams`
* **Panel A (Left): Line and Shaded Band Chart — Ledger 2 Conditional Pathways (Years 1 to 50)**
  * **Panel Title:** `A. Ledger 2 Pathways (£0.0bn Credited in Ledger 1)`
  * **Exact Data Arrays:**
    * `years = [1, 5, 10, 15, 20, 25, 50]`
    * `l2_low = [0.6, 2.2, 3.4, 4.4, 5.1, 5.6, 6.0]` *(plotted as magnitude of potential fiscal offset in £bn/yr for clean upward visual readability, clearly labelled `Potential Annual Fiscal Offset (£ billion)`)*
    * `l2_central = [1.8, 6.3, 9.8, 12.5, 14.7, 16.1, 17.1]` (`#12436D`, solid, bold)
    * `l2_high = [2.7, 9.8, 15.1, 19.3, 22.8, 24.9, 26.5]` (`#28A197`, dashed)
    * `ta_capped = [0.44, 1.62, 2.33, 2.63, 2.77, 2.82, 2.87]` (`#F46A25`, solid, circle markers, label `Capped High TA (<= £2.93bn RO4)`)
  * **Axis:** X-axis `Programme Horizon Year`, Y-axis `Potential Annual Fiscal Offset (£ billion)`, `ylim=(0, 30)`. Shaded fan between `l2_low` and `l2_high` (`#12436D`, `alpha=0.10`). Horizontal dotted line at `y=2.93` labelled `MHCLG RO4 Hard TA Cap (£2.93bn)`.
* **Panel B (Right): Horizontal Range-and-Marker Chart — Unaggregated Civic-Capacity Streams**
  * **Panel Title:** `B. Unaggregated Civic-Capacity Streams (£0.0bn L1)`
  * **Exact Data Arrays (use log X-axis or clean broken/labelled bars because scales span 0.45m to 1,600m; recommend log10 X-axis with explicit plain-English tick labels `1m`, `10m`, `100m`, `1,000m`):**
    * `streams = ["Household Coping and\nWelfare Admin Time", "Food Bank and Voluntary\nSector Staff Effort", "MPs and Constituency\nOffice Casework Hours"]`
    * `low_hrs = [420.0, 1.2, 0.45]`
    * `central_hrs = [980.0, 3.5, 1.2]`
    * `high_hrs = [1600.0, 6.8, 2.1]`
  * **Visual:** Horizontal range bars (`#A285D1`, `lw=6`, `alpha=0.45`) from `low_hrs` to `high_hrs`, with solid `#12436D` diamond marker at `central_hrs` and crisp label above each marker (`980m hrs/yr`, `3.5m hrs/yr`, `1.2m hrs/yr`).
  * **Axis:** X-axis `Annual Hours Reclaimed (log scale, millions — never summed)`, `xlim=(0.2, 3500)`.
* **Source Footer:** `Source: Project DELTA Fiscal Model v0.5.2 locked tables (Tables 6 and 7) and RP-1 Tables 5.1 and 6.1. Strictly excluded from Ledger 1.`