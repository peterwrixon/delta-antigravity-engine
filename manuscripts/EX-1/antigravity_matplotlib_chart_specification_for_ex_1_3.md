# Project DELTA — Antigravity Matplotlib Chart Specification (`EX-1-3`)

**Target Explainer:** `EX-1-3_48_Hour_Entry_Smooth_Pay_and_Ending_the_Debt_Trap.md`  
**Provenance:** Document Suite v1.1 | Model v0.6.0 (79 of 79 Automated Verification Checks Passing)  
**Output Format:** 300 DPI static PNGs on plain `#FFFFFF` background, single-axis panels, strict anti-overlap text placement, UK Government Analysis Function accessible palette alignment.

---

## Shared Brand Palette and Typography Standards

* **Canvas Background:** `#FFFFFF` (plain white; zero tinted backgrounds)
* **Primary Palette (Project DELTA Accessible Set):**
  * **Deep Navy (`#12436D`):** Primary structural elements, Stage 1/2 boxes, primary bars
  * **Teal (`#28A197`):** Positive solution / T+48h disbursal / Day-1 relief highlights
  * **Burgundy (`#801650`):** Problem / state-engineered debt highlight (32% UC Advances)
  * **Amber (`#F46A25`):** Caution / 30-second fallback safety net / secondary debt highlight
  * **Slate Grey (`#3D3D3D`):** Primary body text, axis labels, connector arrows
  * **Light Neutral Fill (`#F3F5F7`):** Subtle box fill for secondary cards and callout panels
  * **Mid Grey (`#B1B4B6`):** Gridlines, borders, "Other / Combined" bar
* **Typography:** `DejaVu Sans` or `Arial` (clean sans-serif); Title `13pt Bold` (`#12436D`); Subtitle `9.5pt Regular` (`#3D3D3D`); Labels `8.5pt–9pt`; Source footer `7.5pt Italic` (`#505A5F`).
* **Source Footer Rule:** Every chart must include a wrapped `Source:` line strictly `<= 110` characters per line, with zero raw repository file paths.

---

## Chart 1: `ex1_3_48hr_onboarding_and_fallback.png`

### 1. Purpose and Layout
A clean, publication-grade **4-stage horizontal process-and-fallback architecture diagram** rendered in Matplotlib (`FancyBboxPatch` + `FancyArrowPatch`) illustrating how Project DELTA achieves T+48h onboarding while mitigating large-scale IT delivery risk.

* **Figure Dimensions:** `11.5 in × 4.8 in` at `300 DPI` (`3450 × 1440 px`)
* **Coordinate System:** Single hidden axis (`ax.set_xlim(0, 100)`, `ax.set_ylim(0, 44)`, `ax.axis('off')`)
* **Margins:** `left=0.02, right=0.98, top=0.84, bottom=0.10`

### 2. Title, Subtitle and Source Footer
* **Title (top-left, `x=2, y=42`):** `Project DELTA T+48h Automated Onboarding and 30-Second Fallback Pipeline`
* **Subtitle (`x=2, y=39`):** `Live statutory data gateways replace the five-week wait — with automatic zero-clawback cash proxies if any API lags`
* **Source Footer (bottom-left, `x=2, y=1.5`, wrapped <= 110 chars):**
  `Source: Project DELTA Research Paper 1 (RP-1, Section 2.1); Digital Economy Act 2017 Part 5 (s.35 and s.36).`

### 3. Exact 4-Stage Geometry and Content (Anti-Overlap Coordinates)

| Stage | Box Coordinates `(x, y, w, h)` | Header Fill and Text | Body Bullet Lines (`8.2pt`, left-aligned, `pad=1.2`) |
|---|---|---|---|
| **Stage 1: Universal Access** | `(2, 11, 21, 24)` | Deep Navy `#12436D`, white bold: `1. Identity Verification` | • **GOV.UK One Login** (<2 min NFC biometric scan)<br>• **OR Walk-In Assisted-Digital Hub** (Jobcentres, Post Offices, libraries)<br>• Covers **6% offline cohort** via DWP CIS + smart card |
| **Stage 2: Single Consent Handshake** | `(27, 11, 23, 24)` | Deep Navy `#12436D`, white bold: `2. Live Statutory APIs` | • **Digital Economy Act Part 5** single consent token<br>• **HMRC Accrual RTI:** apportions wages to days worked<br>• **DWP CIS + NHS Spine:** auto-enrols Pharmacy First<br>• **60-sec Open Banking** + **OS 12-digit UPRN** |
| **Stage 3: 30-Sec Fallback Gate** | `(54, 11, 21, 24)` | Amber `#F46A25`, white bold: `3. 30-Sec Safety Net` | • Hard **30-second API timeout** rule<br>• If any API lags or EPC missing: payment **never pauses**<br>• Auto-triggers **Provisional Median Cash Proxy**<br>• 14-day background queue + **zero claimant clawback** |
| **Stage 4: T+48h Relief** | `(79, 11, 19, 24)` | Teal `#28A197`, white bold: `4. T+48h Disbursal` | • **Non-repayable 14-day grant** via Faster Payments<br>• **0% in-benefit debt freeze** on Components 1–5<br>• **7-day Mandatory Review** + free **HMCTS Adjudicator** |

### 4. Connectors and Bottom Safeguard Strip
* **Primary Arrows:** Horizontal `FancyArrowPatch` (`mutation_scale=16`, `lw=2.0`, `#12436D`) connecting:
  * Stage 1 → Stage 2: `(23.3, 23)` to `(26.7, 23)`
  * Stage 2 → Stage 3: `(50.3, 23)` to `(53.7, 23)`
  * Stage 3 → Stage 4: `(75.3, 23)` to `(78.7, 23)`
* **Bottom Safeguard Banner:** Subtle `#F3F5F7` rounded box at `(2, 4.5, 96, 4.5)` with `#12436D` left accent bar:
  * Text (`8.2pt`, `#3D3D3D`): `Phase 0 (Months 1–6) delivers 100% Day-1 relief over existing DWP payment rails | Budgeted with 200% Green Book IT Optimism Bias (£140m base -> £420m ceiling).`

### 5. Anti-Overlap Rules
* Enforce `wrap=True` or explicit `\n` line breaks inside every box (max 34 characters per line).
* Minimum `4.0` coordinate-unit horizontal gap between stage boxes so arrow heads never touch box borders.
* Keep all text strictly inside `[y + 1.0, y + h - 4.5]` below the `4.0`-unit header band.

---

## Chart 2: `ex1_3_debt_deduction_composition.png`

### 1. Purpose and Layout
A clean **horizontal bar chart** decomposing Great Britain's August 2026 Universal Credit in-benefit debt deductions, paired with right-hand callout annotations showing which Project DELTA mechanism cuts off each root cause.

* **Figure Dimensions:** `10.5 in × 5.2 in` at `300 DPI` (`3150 × 1560 px`)
* **Axis Layout:** Single horizontal bar axis (`left=0.28, right=0.68, top=0.78, bottom=0.16`), leaving a dedicated right-hand annotation column (`x_fig=0.70 to 0.97`) for root-cause policy callouts so zero labels collide with bars.

### 2. Title, Subtitle and Headline KPI Strip
* **Title (`x=0.03, y=0.94`, figure coords):** `What Drives the 47% Universal Credit Debt-Deduction Trap?`
* **Subtitle (`x=0.03, y=0.88`, figure coords):** `Share of active in-benefit debt deductions by category (Great Britain, August 2026) and Project DELTA root-cause fixes`
* **KPI Callout Pill (top-right, `#F3F5F7` box with `#801650` border):**
  `47% of caseload (3.3m families) | £53/month mean | £2.10bn/year annualised`
* **Source Footer (bottom-left, `x=0.03, y=0.03`, wrapped <= 110 chars):**
  `Source: DWP Universal Credit Deductions Statistics (Nov 2026, Aug 2026 data) and Project DELTA RP-1 Section 1.2.`

### 3. Exact Verified Data Table (August 2026 DWP Outturn)

| Bar Order (Top to Bottom) | Y-Axis Category Label | Share (%) | Bar Colour | Right-Hand Policy Fix Annotation (`x_data` offset or aligned column) |
|---|---|---:|---|---|
| 1 (Top) | `Repayable waiting-period loans` (`UC Advances`) | **32%** | Burgundy `#801650` | **Cut off by T+48h Onboarding** (non-repayable 14-day grant) |
| 2 | `Central government debts` (`Crisis loans & Tax Credits`) | **23%** | Deep Navy `#12436D` | **Cut off by Comp 6 Appliances** + deferred PAYE (>£24.5k/yr) |
| 3 | `Third-party arrears` (`Rent, utility & council tax`) | **11%** | Amber `#F46A25` | **Cut off by Comp 5 Housing/CTR** + Comp 2 direct meter pay |
| 4 (Bottom) | `Other and combined categories` (`Multiple / residual`) | **34%** | Mid Grey `#B1B4B6` | **Frozen at 0%** during receipt on protected Components 1–5 |

*(Note: In code, replace `&` with `and` inside all rendered chart strings to obey House Style: e.g., `Crisis loans and Tax Credits`, `Rent, utility and council tax`.)*

### 4. Axes, Gridlines and Anti-Overlap Rules
* **X-Axis:** `0%` to `42%` (`xticks=[0, 10, 20, 30, 40]`), subtle vertical gridlines (`#E5E7EB`, `lw=0.8`, `zorder=0`). Remove top, right, and bottom spines; keep clean left spine (`#3D3D3D`).
* **Direct Value Labels:** Place bold percentage labels (`32%`, `23%`, `11%`, `34%`) directly outside each bar end at `x = value + 0.8`, vertically centred (`va='center'`, `ha='left'`, `9.5pt Bold`, `#12436D`).
* **Right-Hand Annotation Column:** Render the four policy-fix callouts in a vertically aligned right-hand panel (`x_ax_frac = 1.05` in axes coordinates) at the exact `y` centre of each bar, with a thin `#28A197` vertical accent bar to visually link each deduction category to its Project DELTA fix.
* **Bottom Note (inside figure margin above Source, `y=0.08`):**
  `Note: Even after April 2025's 15% Fair Repayment Rate limit, 21% of deducting households sit at the 15% ceiling (up to £63.74/mo) and 3% are deducted above 15%.`

---

## Developer Verification Checklist (Antigravity Pipeline)
1. Confirm `300 DPI`, `#FFFFFF` background, and zero overlapping text or clipped margins via `fig.savefig(..., dpi=300, facecolor='#FFFFFF')`.
2. Confirm zero `&` characters anywhere in rendered titles, labels, or annotations.
3. Confirm every `Source:` line is `<= 110` characters and contains zero raw repository paths.
4. Confirm exact data parity: `47%`, `3.3m`, `£53/month`, `£2.10bn/year`, `32%`, `23%`, `11%`, `34%`, `21%` at ceiling, `3%` above 15%, `£63.74/mo`.