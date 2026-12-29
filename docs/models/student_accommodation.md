# Student Accommodation (SPTSA) Model Specification

This document records the design, data, methods, and implementation state of the Statutory Public Trust Student Accommodation (SPTSA) capital and operating model (`src/delta_engine/pbsa_capital.py`) in `delta-antigravity-engine` at `Model v0.6.0`. It is written so a future maintainer or an independent analyst working in Python, R, or Excel can understand how the 1.02-million-bed accommodation programme is costed and financed, trace its exact interfaces with the student loans model ([he_student_loans.md](he_student_loans.md)) and consolidated UK public accounts, and build a broadly equivalent model from scratch.

---

## 1. Overview and build state

| Field | Current build state |
|---|---|
| Model domain | Public Trust Purpose-Built Student Accommodation (`SPTSA`, ONS sector `S.11001` Public Non-Financial Corporation) |
| Current version | `Model v0.6.0` / `Document Suite v1.1` (Split-Spec `v0.4.0` capital engine) |
| Date | December 2026 |
| Price base | Constant 2026 prices (GBP), with real Public Works Loan Board (PWLB) and sovereign gilt interest rates |
| Portfolio scale | `1,020,000` active beds across England (`800,000` Tier 2 new build, `180,000` Tier 1A university hall transfers and retrofits, `40,000` Tier 1B turnkey acquisitions); `£84.72bn` Split-Spec CapEx (`£83,059`/bed blended); `9`-year decoupled rollout; `50`-year debt schedule (`60`-year pooled sinking-fund check) |
| Primary source files | `src/delta_engine/pbsa_capital.py`, `src/delta_engine/fiscal_reconciler.py`, `src/delta_engine/student_finance.py`, `config/baselines_2026.yaml`, `config/policy_scenarios.yaml` |
| Scheduled review triggers | Annual DMO PWLB HRA and gilt yield updates; annual construction tender-price index (BCIS) and Building Safety Regulator (BSR) Gateway 2/3 cost reviews; post-Renters' Rights Act private HMO supply monitoring; annual HEPI, Unipol, and StuRents student housing releases |

### Out of scope in the current build

- Compulsory Purchase Orders (CPOs) or Land Compensation Act / LURA 2023 hope-value land discounts (all five pathways are strictly voluntary or surplus public land transfers).
- City-by-city spatial supply allocation, site-level planning timelines, or local construction labour-capacity bottlenecks.
- Explicit stochastic occupancy shocks, international-student visa volatility, or dynamic student demand switching between SPTSA, private halls, HMOs, and living at home.
- Regional construction cost dispersion outside the two-tier National vs. London split (e.g. Oxford, Cambridge, Bristol, or Edinburgh vs. northern regional cities).
- Direct inclusion of the separate Model C2 Summer-Flex Campus Catering Hub (`£561m` CapEx, `113.1%` DSCR) inside the core `£84.72bn` programme (carried strictly as an isolated memo).
- Commercial developer profit margins, private equity yield compression, or private-sector HMO rent spillovers credited inside Ledger 1 (the `242,857` implied HMO homes released at `4.2` beds/home is strictly a non-fiscal memo).

---

## 2. How the stages connect

The student accommodation model runs as a self-contained four-stage annual time-series engine over `50` years (`60` years for the pooled lifecycle sinking fund) with zero Monte Carlo randomness. Unlike the student loans model, which uses nominal cash flows and a `2.45%` *nominal* HM Treasury PES discount rate, the accommodation model works in constant 2026 real terms financed at **`2.45%` real** PWLB HRA (standalone) and **`2.05%` real** external gilts (consolidated UK public sector).

`pbsa_capital.py` passes only three clean outputs across module boundaries:
1. Regulated 40-week annual rents (`£5,100` national / `£6,900` London) and the 9-year unplaced student-year vector (`UNPLACED_Y1_Y9_K`, totalling `3.792m` student-years) into `student_finance.py` (where the latter scores the sunsetted Hybrid Option T1-B transition credit).
2. Annual cumulative active beds (`150k` to `1,020k`) into `fiscal_reconciler.py` to scale the thermal energy utility-grant synergy (`£417.52`/bed/yr difference between PRS `£863.10` and SPTSA Band A/B `£445.57`).
3. Annual consolidated `S.11001` `PSCBD`, `PSNI`, `PSNB`, `AN.111` asset additions, and sinking-fund balances into `fiscal_reconciler.py` for the UK-wide fiscal scorecards.

```mermaid
flowchart LR
    EXT["2026 QS costings, DMO PWLB rates and YAML levers"] --> S1["1. Bed rollout and capital costs"]
    S1 --> S2["2. Regulated rents, occupancy and operating costs"]
    S2 --> S3["3. Debt and interest schedule"]
    S3 --> S4["4. Transition unplaced years and balance sheet"]
    S4 --> SF["student_finance.py (Option T1-B & rents)"]
    S4 --> FR["fiscal_reconciler.py (UK S.11001 accounts & utility synergy)"]
```

---

## 3. Sub-model specifications

### Sub-model 1: Bed rollout and capital costs

#### Purpose

Define the `1,020,000`-bed SPTSA physical estate across three delivery tiers, schedule bed transfers, retrofits, turnkey purchases, and new builds over Years `1–9`, and calculate annual gross capital expenditure (`£84.72bn` total in the active Split-Spec lead, plus four non-CPO sensitivity pathways).

#### Inputs

- **Active Split-Spec tier constants (`pbsa_capital.py`, constant 2026 GBP):**
  - **Tier 2 New Build:** `800,000` beds (`EPC Band A`, `42 kWh/m²/yr`, `25.5 m²` GIA / `18.67 m²` net, en-suite GRP pod) at `£92,000`/bed blended (`£79,000` National / `£120,000` London; zero-CPO EUV surplus public, NHS, university, and LA land) = `£73.60bn`.
  - **Tier 1A University Hall Voluntary Transfers and Retrofits:** `180,000` beds (`EPC Band B`, `68 kWh/m²/yr`, `23.0 m²` GIA / `17.20 m²` net, Layout B 2 lockable WCs + 2 lockable showers; includes `~12k` 2026–36 PFI handbacks and `~15k–20k` voluntary debt-substitution waivers) at `£44,000`/bed blended (`£40,000` National / `£62,000` London; `£0` land transfer) = `£7.92bn`.
  - **Tier 1B (Option T3) Voluntary Turnkey Acquisitions:** `40,000` beds of non-core commercial PBSA (`~91%` EPC A/B, decant buffer for Tier 1A retrofits) at `£80,000`/bed all-in (`£72k` purchase + `£3k` SDLT/legal + `£5k` SPTSA fit-out and `1:18` heat-pump laundry) = `£3.20bn`.
  - **Initial Turnkey FF&E schedule:** `£3,200`/bed (`£1,850` bedroom items + `£8,100 / 6 = £1,350` shared kitchen/lounge per 6-bed flat), embedded inside the per-bed capital rates.
- **Decoupled 9-year delivery vectors (thousands of beds/year, Years `1–9`):**
  - Tier 1A operational transfers: `[120, 35, 13, 3, 2, 2, 2, 2, 1]` (sum `180k`).
  - Tier 1A retrofit completions (CapEx timing): `[15, 25, 35, 35, 30, 20, 10, 5, 5]` (sum `180k`).
  - Tier 1B turnkey acquisitions: `[15, 15, 10, 0, 0, 0, 0, 0, 0]` (sum `40k`).
  - Tier 2 new builds: `[15, 45, 85, 115, 130, 130, 120, 95, 65]` (sum `800k`).
- **Four legacy `v0.3.2` non-CPO sensitivity pathways (`config/policy_scenarios.yaml :: pbsa_levers`):**
  - `1a. Low-Rise (<18m) Campus MMC Floor`: `£3,600` land + `£67,390` build = `£70,990`/bed (`£72.41bn`).
  - `1b. Surplus Public/NHS/LA Land — 2026 QS Central`: `£6,200` land + `£75,600` build = `£81,800`/bed (`£83.44bn`).
  - `4. Voluntary Open-Market Brownfield (80% Reg / 20% Lon)`: `£20,800` land + `£82,200` build = `£103,000`/bed (`£105.06bn`).
  - `3. Standalone London Open-Market HRB Memo (>=18m)`: `£42,000` land + `£113,000` build = `£155,000`/bed (`£158.10bn`).

#### Outputs

- Annual active bed additions (`new_beds_built`), year-end `cumulative_beds` (`[150k, 245k, 353k, 471k, 603k, 735k, 857k, 954k, 1,020k]`), mid-year `operational_beds`, and annual `gross_capex_bn` (summing to `£84.72bn` across Years `1–9`, `£0.00bn` in Years `10–50`).
- Blended capital cost `£83,058.82`/bed (`£5,255` implied land + `£77,804` build, fees, and BSA compliance).

#### Method

1. **Decoupled transfers vs. retrofits:** In Years `1–9`, new active beds entering operation in year $y$ equal the sum of Tier 1A transfers, Tier 1B turnkey purchases, and Tier 2 new builds:
   $$\Delta B_y = B^{\text{T1A,trans}}_y + B^{\text{T1B}}_y + B^{\text{T2}}_y, \qquad B^{\text{op}}_y = B^{\text{cum}}_{y-1} + 0.5\,\Delta B_y$$
2. **Annual CapEx timing:** Capital expenditure is booked when Tier 1A retrofits complete, Tier 1B assets are acquired, and Tier 2 new builds complete:
   $$\text{CapEx}_y = \frac{B^{\text{T1A,retro}}_y \cdot £44,000 + B^{\text{T1B}}_y \cdot £80,000 + B^{\text{T2}}_y \cdot £92,000}{10^9}$$
3. **London bed-share reconciliation across modules:** `split_spec_s11001_v040` reads `split_spec_london_bed_share = 0.20` (`20.0%` London / `80.0%` National) from `config/policy_scenarios.yaml`, which implies a 40-week blended rent of `£5,460.00`/yr (`0.80 × £5,100 + 0.20 × £6,900`). By contrast, `student_finance.py` hardcodes `PBSA_LIVING_AWAY_NON_TUITION_ANNUAL_GBP = £5,391.60` (`16.2%` London, matching the legacy `london_bed_share = 0.162` still used by the four `v0.3.2` sensitivity pathways), and `compute_option_t1b_transition()` hardcodes `T1B_LONDON_SHARE = 0.1818` (`18.18%` London, `£5,427.24` blended). This `3.8pp` (`£68.40`/yr) cross-module mismatch is documented directly in Sections 4 and 8.

#### Out of scope in this build

- Multi-year work-in-progress construction cash draws before bed handover (each year's CapEx is booked in the completion year with a `0.5`-year mid-year operational convention).
- Explicit HM Treasury Green Book Optimism Bias percentage uplift on top of the 2026 QS rates (tested instead via the `+£20k`/bed Open-Market Brownfield pathway and external CapEx stress in Section 7).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/pbsa_capital.py`: constants at L45–194, `_resolve_pathway_costs()` (L368–411), `_simulate_split_spec_s11001()` (L455–659), and `_annual_build_profile()` (L357–365) for the four `v0.3.2` comparators.
- **Per-bed blending quirk:** At `20%` London, `0.80 × £79,000 + 0.20 × £120,000 = £87,200` (not `£92,000` hardcoded in `TIER2_NEW_BUILD_COST_PER_BED_GBP`), and `0.80 × £40,000 + 0.20 × £62,000 = £44,400` (vs. `£44,000` in `TIER1A_RETROFIT_COST_PER_BED_GBP`). The hardcoded `£92,000` Tier 2 rate embeds `£4,800`/bed of headroom relative to an exact `80/20` weighted average of its regional captions.

---

### Sub-model 2: Regulated rents, occupancy and operating costs

#### Purpose

Calculate annual SPTSA gross rental and summer-letting revenues, bottom-up operating expenses (including staffing and a `5.0%` contingency buffer), lifecycle sinking-fund contributions, and stabilised Net Operating Income (`NOI`) per bed and across the full estate.

#### Inputs

- **Regulated term-time rents (`config/policy_scenarios.yaml :: pbsa_levers`, excluding utility bills, which are funded separately via Pillar 2 utility grants):**
  - `40`-week contracts (`65%` of estate = `663,000` beds): `£127.50`/wk (`£5,100.00`/yr) National; `£172.50`/wk (`£6,900.00`/yr) London.
  - `52`-week clinical and year-round contracts (`35%` of estate = `357,000` beds): `£6,000.00`/yr (`£115.38`/wk) National; `£8,164.93`/yr (`£157.02`/wk) London.
- **Summer vacation revenue (`split_spec_summer_net_margin_central_m = £209.5m/yr` across `1.02m` beds = `£205.39`/bed/yr):**
  - Based on `27.6%` summer occupancy across the `663,000` 40-week beds (`183.1k` beds × `8` weeks = `1.465m` bed-weeks at `£143`/bed-week net margin: `93.8k` managed tourist/festival lets, `35.0k` conferences, `25.0k` junior ELT, `15.0k` pre-sessional EAP, `8.1k` domestic summer schools, `6.3k` NHS electives), assuming a four-limb SPTSA Act statutory planning override. Downside without override: `13.5%` occupancy (`£102.2m`/yr).
- **Bottom-up OPEX schedule (`BOTTOM_UP_OPEX_SCHEDULE`, `L195–241`, constant 2026 GBP):**
  - Total **`£1,900`/bed National** and **`£2,400`/bed London** → **`£2,000.00`/bed blended** at `20%` London (`£2.040bn`/yr at full `1.02m`-bed estate).
  - Covers local site payroll (`£720`/`£880`, `16.5` FTEs/1,000 beds), HQ admin/IT/NAO audit (`£150`/`£160`, `2.1` FTEs/1,000 beds), reactive repairs (`£320`/`£400`), insurance (`£210`/`£280`), statutory fire/BSR/lift/legionella/laundry servicing (`£170`/`£220`), waste/supplies/RFID (`£110`/`£130`), and a **`5.0%` void, bad-debt and real-wage contingency buffer (`£220`/`£330` = `£242`/bed blended)**.
- **Lifecycle sinking fund (`SINKING_FUND_LIFECYCLE_SPEC`, `L175–194`):**
  - Annual reserve charge: `£863.78`/bed/yr (`£0.881bn`/yr full estate), calibrated at a `2.451%` real Fisher discount rate to fund minor interior revamps (`£4,000`/bed at ages `7, 14, 21, 28, 35, 42`), Year-25 major M&E and facade overhaul (`£20,000`/bed), and `10`-yearly `1:18` heat-pump laundry fleet replacements (`£180`/bed).

#### Outputs

- Blended annual gross revenue: `£6,005.94`/bed/yr (`£5,800.55` term-time rent + `£205.39` summer net surplus; `£6.126bn`/yr full estate).
- Blended OPEX: `£2,000.00`/bed/yr (`£2.040bn`/yr); EBITDA: `£4,005.94`/bed/yr (`£4.086bn`/yr).
- Stabilised NOI after sinking fund (`£863.78`/bed): **`£3,142.16`/bed/yr** (`£3.205bn`/yr full estate), giving a **`3.783%` Yield-on-Cost** (`3,142.16 / 83,058.82`).
- `60`-year pooled sinking-fund balance trajectory (`sinking_fund_60yr_df`).

#### Method

1. **Blended revenue per operational bed:**
   $$R_{\text{nat}} = 0.65 \times £5,100 + 0.35 \times £6,000 = £5,415.00, \qquad R_{\text{lon}} = 0.65 \times £6,900 + 0.35 \times £8,164.93 = £7,342.73$$
   $$R_{\text{bed}} = 0.80\,R_{\text{nat}} + 0.20\,R_{\text{lon}} + \frac{£209.5\text{m}}{1,020,000} = £5,800.55 + £205.39 = £6,005.94$$
2. **Occupancy and void treatment:** Gross revenue is computed as `operational_beds × R_bed` (`100%` headline occupancy), while voids, arrears, and real-wage drift are absorbed inside OPEX via the fixed `£242`/bed (`4.17%` of blended term-time rent) contingency line. There is no separate term-time occupancy multiplier in `pbsa_levers`.
3. **Pooled 60-year sinking fund (`_simulate_sinking_fund_60yr()`):** Accumulates annual contributions at `2.451%` real and deducts vintage-dated lifecycle draws (`£4k` every 7 years, `£20k` at age 25, `£180` every 10 years). Because `800k` Tier 2 beds all reach age 25 during Years `26–34`, the real sinking-fund balance peaks at **`£10.92bn`** in Year 25, swings into a temporary revolving liquidity bridge troughing at **`-£6.26bn`** real in Year 36, and returns to positive balance in **Year 55**.

#### Out of scope in this build

- Separate utility-bill pass-through inside SPTSA accounts (student energy, water, and broadband are excluded from SPTSA rents and funded separately by Pillar 2 `compute_student_utilities_and_grants()` at `£445.57`/student/yr for 40-week SPTSA Band A/B beds).
- Dynamic rental voids responding to local university enrolment swings or private PBSA price discounting.

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/pbsa_capital.py`: `BOTTOM_UP_OPEX_SCHEDULE` (L195–241), `SUMMER_REVENUE_SCHEDULE` (L255–284), `_simulate_sinking_fund_60yr()` (L414–452), and `_simulate_split_spec_s11001()` (L455–659).
- **Sinking-fund reference-constant drift:** `SINKING_FUND_LIFECYCLE_SPEC` (L190–194) stores static documentation scalars (`reference_peak_cash_balance_yr24_real_bn = 8.5`, `reference_pwlb_revolving_bridge_yr36_real_bn = -5.4`, `reference_bridge_extinguish_year = 58`), whereas live `_simulate_sinking_fund_60yr()` produces peak **`£10.92bn`** (Year 25), trough **`-£6.26bn`** (Year 36), and extinguishment in **Year 55**.
- **Legacy vs. Split-Spec OPEX/summer split:** The four `v0.3.2` sensitivity pathways in `_simulate_single_pbsa_pathway()` (L662–803) still use legacy YAML values (`annual_opex_per_bed_gbp = 1,980.0`, `annual_sinking_fund_per_bed_gbp = 420.0`, and `summer_esl_occupancy_rate = 0.78`), which is why Pathway `1b` (`£81,800`/bed) shows a much higher `4.78%` Yield-on-Cost than Split-Spec (`£83,059`/bed, `3.78%` Yield-on-Cost) despite nearly identical per-bed CapEx.

---

### Sub-model 3: Debt and interest schedule

#### Purpose

Model the 50-year `S.11001` declining-debt amortisation of SPTSA capital borrowing and clearly separate **standalone PWLB HRA financing (`2.45%` real)** from **consolidated UK public-sector gilt financing (`2.05%` real)** after eliminating the intra-sector National Loans Fund (NLF) spread.

#### Inputs

- **Financing rates (`config/baselines_2026.yaml :: macro_and_rates`):**
  - Standalone SPTSA borrowing rate: `pwlb_certainty_real_rate = 0.0245` (**`2.45%` real** PWLB HRA rate).
  - Intra-sector PWLB HRA NLF margin: `pwlb_hra_nlf_spread_bps = 40.0` (`0.40%`; Certainty Rate memo = `80.0` bps).
  - Implied consolidated UK external gilt real yield: `2.45% − 0.40% = 2.05%` real.
- **Annual cash flows from Sub-models 1 and 2:** `gross_capex_bn` and `noi_after_sinking_bn`.

*Rate-basis distinction:* Both `2.45%` (PWLB HRA) and `2.05%` (consolidated gilt) in `pbsa_capital.py` are **real** interest rates applied to constant-2026-price debt balances. They are distinct from the **`2.45%` nominal** HM Treasury `PES (2025) 09` financial-instrument discount rate used in `student_finance.py` (see [he_student_loans.md](he_student_loans.md), Sub-model 4).

#### Outputs

- Annual `opening_debt_bn`, `pwlb_interest_bn` (`2.45%` real), `consolidated_gilt_interest_bn` (`2.05%` real), `nlf_40bps_margin_bn` (intra-sector interest elimination), `pwlb_principal_amort_bn`, and `closing_pwlb_debt_bn`.
- Exact debt milestones: peak closing PWLB debt **`£76.53bn` in Year 9** (`£75.20bn` in Year 10), declining to `£68.04bn` (Year 15), `£59.96bn` (Year 20), `£50.85bn` (Year 25), and **`£0.00bn` in Year 46** (remaining `£0.00bn` through Year 50).

#### Method

For each year $y = 1, \dots, 50$ starting from $D_0 = £0.0\text{bn}$:

1. **Standalone PWLB interest and debt evolution (`2.45%` real):**
   $$I^{\text{PWLB}}_y = 0.0245 \cdot D_{y-1}, \qquad D_y = \max\!\left(0,\; D_{y-1} + I^{\text{PWLB}}_y + \text{CapEx}_y - \text{NOI}_y\right)$$
   During Years `1–9`, CapEx exceeds NOI so debt rises to its peak of `£76.53bn` at the end of Year 9. From Year 10 onward (`CapEx = £0`), steady NOI (`£3.205bn`/yr) exceeds standalone interest (`£1.875bn` in Year 10, falling every year), paying down principal each year until $D_{46} = £0.00\text{bn}$.
2. **Consolidated UK public-sector interest (`2.05%` real):** Because PWLB lending from HM Treasury / NLF (`S.1311`) to SPTSA (`S.11001`) is an intra-public-sector transfer, consolidated external interest eliminates the `40 bps` NLF margin:
   $$I^{\text{gilt}}_y = 0.0205 \cdot D_{y-1}, \qquad \text{NLF\_margin}_y = I^{\text{PWLB}}_y - I^{\text{gilt}}_y = 0.0040 \cdot D_{y-1}$$
   In Year 10, this reduces consolidated debt interest from `£1.875bn` (standalone) to `£1.569bn` (consolidated), saving `£0.306bn`/yr (`£0.339bn`/yr in the static `£84.72bn`-CapEx summary calculation).

#### Out of scope in this build

- Separate debt-stock evolution at the lower `2.05%` consolidated gilt rate (consolidated interest is charged on the standalone `2.45%` PWLB debt stock rather than re-amortising a faster consolidated debt trajectory—a conservative choice that slightly overstates consolidated interest in Years 10–45).
- Feeding interest on the temporary Years 30–54 sinking-fund revolving liquidity bridge (`-£6.26bn` trough in Year 36) directly into `closing_pwlb_debt_bn` or `pbsa_pscbd_bn` (the `2.451%` real bridge interest is absorbed inside `_simulate_sinking_fund_60yr()` itself).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/pbsa_capital.py :: _simulate_split_spec_s11001()` (L577–586).
- **Peak-debt label note:** Locked Table 4A labels the Year-10 column `Yr 10 Peak Debt (£bn)` (`75.2`), whereas the true peak closing debt occurs one year earlier at **Year 9 (`£76.53bn`)** because Year 9 completes the final `£6.17bn` of CapEx before amortisation begins in Year 10.
- **Standalone vs. summary NLF margin:** `compute_s11001_consolidation_summary()` (L299) reports `nlf_40bps_hra_margin_peak_bn = 84.72 × 0.0040 = £0.339bn`, whereas the maximum annual realised `nlf_40bps_margin_bn` in `schedule_50yr_df` is `£0.306bn` in Year 10 (`76.525 × 0.0040`) because early NOI offsets part of the £84.72bn CapEx during rollout.

---

### Sub-model 4: Transition unplaced student-years and public-sector balance sheet

#### Purpose

Compute the 9-year unplaced living-away student-year vector feeding `student_finance.py`'s Hybrid Option T1-B transition credit, score SPTSA's ONS `S.11001` national accounts flows (`PSCBD`, `PSNI`, `PSNB`) with exact PIM `P.51c` depreciation neutrality, and track public-sector balance-sheet assets (`AN.111` dwellings, sinking-fund reserves, and `PSNW`).

#### Inputs

- Cumulative active bed trajectory `CUMULATIVE_ACTIVE_BEDS_Y1_Y9_K` (`[150, 245, 353, 471, 603, 735, 857, 954, 1,020]` thousand beds) against target `1,020,000` beds.
- ONS Perpetual Inventory Method (PIM) `P.51c` depreciation parameters (`config/policy_scenarios.yaml`): `split_spec_pim_life_years = 50`, `split_spec_pim_early_hyperbolic_factor = 0.75`, `split_spec_pim_early_years = 20`.
- Outputs from Sub-models 1–3 (`gross_capex_bn`, `ebitda_bn`, `lifecycle_capex_draw_bn`, `consolidated_gilt_interest_bn`, `closing_pwlb_debt_bn`, and `sinking_real_bal_bn`).

#### Outputs

- `UNPLACED_Y1_Y9_K = [870, 775, 667, 549, 417, 285, 163, 66, 0]` thousand student-years (`sum = 3,792k` = **`3.792m` student-years**), imported directly by `student_finance.py :: compute_option_t1b_transition()` (`£5.19bn` 9-year cumulative `D.99` PSNI and `£0.130bn` RDEL admin at `100%` England SLC eligibility; `£3.94bn` / `£0.099bn` at `76%` UK all-student memo).
- Consolidated `S.11001` borrowing flows (`borrowing_impact` sign: negative reduces deficit):
  - `pbsa_pscbd_bn`: `-£0.25bn` (Yr 1), `-£0.87bn` (Yr 5), `-£1.25bn` (Yr 10), `-£1.55bn` (Yr 20), `-£1.31bn` (Yr 25), `-£2.39bn` (Yr 50).
  - `pbsa_psni_bn`: `+£3.19bn` (Yr 1), `+£12.60bn` (Yr 5), `-£0.84bn` (Yr 10), `-£1.20bn` (Yr 25), `-£1.31bn` (Yr 50).
  - `pbsa_psnb_bn = pbsa_pscbd_bn + pbsa_psni_bn`: `+£2.94bn` (Yr 1), `+£11.74bn` (Yr 5), `-£2.09bn` (Yr 10), `-£2.51bn` (Yr 25), `-£3.70bn` (Yr 50).
- Balance-sheet stocks: `asset_book_value_bn` (`£84.72bn` undepreciated cost from Year 9), `sinking_fund_reserve_bn`, `net_worth_psnw_bn`, and `memo_hmo_homes_released` (`242,857` homes at `4.2` beds/home, zero Ledger 1 credit).

#### Method

1. **Transition unplaced student-years:** For each rollout year $y \in \{1..9\}$, $\text{Unplaced}_y = 1,020\text{k} - B^{\text{cum}}_y$, reaching `0` in Year 9 and sunsetting permanently from Year 10.
2. **ONS PIM `P.51c` depreciation (strictly PSNB-neutral):**
   $$P.51c_y = \frac{\text{CumCapEx}_y}{50} \times \begin{cases} 0.75 & y \le 20 \\ 1.00 & y > 20 \end{cases}$$
   At full `£84.72bn` CapEx, `P.51c` equals `£1.271bn`/yr in Years `9–20` and `£1.694bn`/yr in Years `21–50`. Because `P.51c` enters `PSCBD` positively and `PSNI` negatively, it cancels identically in `PSNB`:
   $$\text{PSCBD}_y = I^{\text{gilt}}_y + P.51c_y - \text{EBITDA}_y, \qquad \text{PSNI}_y = \text{CapEx}_y + \text{LifecycleDraw}_y - P.51c_y$$
   $$\text{PSNB}_y = \text{PSCBD}_y + \text{PSNI}_y = I^{\text{gilt}}_y - \text{EBITDA}_y + \text{CapEx}_y + \text{LifecycleDraw}_y$$
3. **ESA 2010 `S.11001` Market Test (`>50%` sales-to-production-cost):** Under Eurostat MGDD / ONS ESA 2010 rules, a public body qualifies as a market producer (`S.11001`, outside DfE CDEL and Maastricht GGGD, consolidated into UK PSNB/PSNFL) if sales cover more than `50%` of production costs (`OPEX + P.51c + interest`) on a sustained basis. On the active Split-Spec schedule, Year 10 sales (`£6.126bn`) cover **`125.5%`** of consolidated production costs (`£2.040bn + £1.271bn + £1.569bn = £4.880bn`) and **`118.1%`** on a standalone PWLB basis (`£5.186bn`), remaining above `121%` through Year 50 (`164.0%`).
4. **PSNFL vs. PSND balance-sheet treatment:** Because SPTSA is consolidated as a public corporation (`S.11001`), its PWLB borrowing increases UK `PSND` and `PSNFL` during Years `1–9` (peaking at `£76.53bn` debt), while the physical dwellings (`AN.111`, `£84.72bn` book cost) enter **Public Sector Net Worth (`PSNW`)** rather than `PSNFL` (since `PSNFL` counts financial assets such as the sinking-fund reserve `F.2`/`F.3`, not non-financial fixed assets `AN.111`).

#### Out of scope in this build

- Depreciated net-capital-stock revaluation inside `asset_book_value_bn` (the 50-year schedule records `asset_book_value_bn = cum_capex_bn` at historic constant-2026 cost on the assumption that the `£863.78`/bed sinking fund maintains real asset value over 50 years).
- Formal ONS Classification Committee legal-control scoring (beyond the quantitative `>50%` ESA 2010 market test).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/pbsa_capital.py`: `UNPLACED_Y1_Y9_K` (L87), `compute_s11001_consolidation_summary()` (L287–326), and `_simulate_split_spec_s11001()` (L588–636).
- **ESA 2010 Market Test not coded as an explicit assertion:** `pbsa_capital.py` assumes `S.11001` classification without computing `gross_revenue / (opex + p51c + interest)` inside the module; the ratio (`125.5%` consolidated / `118.1%` standalone at Year 10) is verified externally in `scripts/check_pbsa_model_fit.py`.
- **Handoff into `fiscal_reconciler.py`:** `fiscal_reconciler.py` (L93–270) passes `pbsa_beds_active = 180_000.0` into `run_student_finance_engine()` for static utility baselines, then scales the dynamic utility-grant synergy year by year from `pbsa_df["cumulative_beds"]` (`£417.52`/bed/yr × `cumulative_beds` × `sf_phase`).

---

## 4. Specification vs. current code (`v0.6.0`)

| Sub-model | Clean specification boundary | Current code layout (`pbsa_capital.py`) | Hardcoded constants currently in Python (not YAML) |
|---|---|---|---|
| 1. Bed rollout and capital costs | Config-driven tier matrix, regional shares, and 9-year ramp | Module constants (L45–173), `_resolve_pathway_costs()` (L368–411), `_annual_build_profile()` (L357–365) | `TIER2_NEW_BUILD_BEDS` (`800k`), `TIER2_NEW_BUILD_COST_PER_BED_GBP` (`£92k`), `TIER1A_RETROFIT_BEDS` (`180k`, `£44k`), `TIER1B_T3_TURNKEY_BEDS` (`40k`, `£80k`), all four `Y1_Y9` ramp vectors (L77–80), `SPLIT_SPEC_TIERS_DETAIL` (L101), `INITIAL_TURNKEY_FFE_SCHEDULE` (`£3,200`/bed, L146), `MODEL_C2_CATERING_HUB_MEMO` (`£561m`, L62), blended land shares (`£6.2k` / `£10k` at L374) |
| 2. Regulated rents, occupancy and operating costs | Rent, occupancy/void, OPEX, summer, and sinking-fund calculator | `BOTTOM_UP_OPEX_SCHEDULE` (L195–241), `SUMMER_REVENUE_SCHEDULE` (L255–284), `_simulate_sinking_fund_60yr()` (L414–452), `_simulate_split_spec_s11001()` (L468–518) | All 7 OPEX line items (`£1,900` Nat / `£2,400` Lon, incl. `£220`/`£330` `5%` buffer), `OPEX_FTE_STAFFING_BREAKDOWN` (L245), `SINKING_FUND_LIFECYCLE_SPEC` (`£4k` revamps at ages `7..42`, `£20k` Yr-25 overhaul, `£180` laundry, `2.451%` Fisher rate, L175–194), summer channel mix (`£143`/wk, `27.6%`/`13.5%` occ) |
| 3. Debt and interest schedule | Dual standalone PWLB vs. consolidated gilt amortisation loop | `_simulate_split_spec_s11001()` (L577–586); legacy loop in `_simulate_single_pbsa_pathway()` (L728–738) | `0.0005` floor on `consolidated_gilt_r` (L494); legacy pathways omit the `40 bps` NLF elimination (`nlf_40bps_margin_bn = 0.0` at L767) |
| 4. Transition unplaced years and balance sheet | Transition handoff, PIM `P.51c`, ESA market test, and balance sheet | `UNPLACED_Y1_Y9_K` (L87), `compute_s11001_consolidation_summary()` (L287–326), `_simulate_split_spec_s11001()` (L588–636) | `4.2` beds per released HMO home (L601); legacy pathways set `lifecycle_capex_draw = 0.55 / 0.10 × sinking_contrib` (L723) and `pim_p51c = sinking_contrib` (L768) |

### Why pragmatic build choices were made

- **Hardcoding the `v0.4.0` Split-Spec tables in `pbsa_capital.py`:** When `v0.4.0` replaced the single-tier `£81,800`/bed `v0.3.2` PBSA pathway with the three-tier Split-Spec `S.11001` architecture, keeping the legacy `pbsa_levers` keys untouched in `config/policy_scenarios.yaml` preserved backwards compatibility for Table 4A's four sensitivity pathways and `test_parameter_transmission.py`.
- **Charging consolidated `2.05%` gilt interest on the standalone `2.45%` PWLB debt stock:** This keeps SPTSA's standalone legal loan book (`closing_pwlb_debt_bn`) identical across standalone and consolidated views while transparently booking the `40 bps` NLF consolidation saving inside UK `PSCBD`, avoiding circular re-amortisation between `S.11001` and `S.1311`.
- **Treating `100%` term-time occupancy with a `£242`/bed OPEX contingency line:** Simplifies the annual loop into deterministic closed-form expressions, though it hides term-time occupancy sensitivity inside an OPEX cost line rather than an explicit revenue-occupancy parameter (flagged in Sections 6–8).

---

## 5. Data sources

| Dataset or Publication | Publisher | Vintage | Used in sub-model(s) | Notes and caveats |
|---|---|---|---|---|
| 2026 Quantity-Surveyor Non-CPO Costings & Building Safety Act (BSA) Gateways 2/3 | Project DELTA QS Costing / BCIS / BSR | 2026 | 1 | Anchors Tier 2 (`£79k` Nat / `£120k` Lon, `£92k` blended), Tier 1A (`£44k` blended), Tier 1B turnkey (`£80k`), and Table 4A pathways (`£70,990` to `£155,000`/bed). |
| Public Works Loan Board (PWLB) HRA & Certainty Rates | UK Debt Management Office (DMO) | 2026 | 3 | Anchors `2.45%` real PWLB HRA rate and `40 bps` HRA / `80 bps` Certainty spreads above external sovereign gilts (`config/baselines_2026.yaml`). |
| ESA 2010 / Manual on Government Deficit and Debt (`MGDD`) & ONS PIM `P.51c` | ONS / Eurostat | 2022 / 2026 | 4 | Governs `S.11001` PNFC market-producer classification (`>50%` sales-to-cost test), `AN.111` dwellings 50-year PIM depreciation (`0.75` early hyperbolic factor), and PSNB neutrality of `P.51c`. |
| ANUK / Unipol National Codes & Operational Staffing Benchmarks | ANUK / Unipol | 2025–26 | 2 | Anchors bottom-up OPEX staffing (`16.5` local + `2.1` HQ FTEs per 1,000 beds) and 24hr/5d/28d repair SLAs (`£1,900` Nat / `£2,400` Lon). |
| *Moving Away? The past and future of student accommodation* (Report 203) | HEPI / UPP Foundation | July 2026 | 1, 2 (Benchmarking) | Downloaded cleanly (`HTTP 200`, 533 KB PDF). Provides `<20,000` new PBSA beds in 2025 vs. `36,000` pre-pandemic (p. 8), `21%` parental-home share (p. 12), `33%–50%` HMO reliance (p. 32), `£4.3bn` 2025 PBSA investment (p. 15), and `>100,000` London bed shortfall (p. 24). |
| *Mispriced in the detail: DTRE's view on UK PBSA* (2026/27 Update) | DTRE / StuRents / Unite | December 2026 | 2 (Benchmarking) | Downloaded cleanly (`HTTP 200`, 765 KB HTML). Provides `85.3%` StuRents `2026/27` private direct-let occupancy, `95.6%` Unite occupancy (`-0.3%` avg rent, `+0.6%` LFL income), `+4.3%` university-owned vs. `-0.7%` private direct-let rent growth, and `695,740` UCAS applicants. |
| *National Student Accommodation Survey 2026* | Save the Student | March 2026 | 2 (Benchmarking) | Direct `curl` returned `HTTP 403` (Cloudflare anti-bot challenge; not bypassed). Secondary web-indexed 2026 survey citations report `£575`/mo national average rent, `£793`/mo London average rent, `61%` struggling with rent, and `61%` with bills included (non-included bills `£68–£83`/mo). |

---

## 6. Key assumptions and sensitivities

| Assumption | Sub-model | Approximate effect | Basis (`[A]`–`[E]`) | Notes and when to revisit |
|---|---|---|---|---|
| Term-time occupancy (`100%` headline revenue minus `£242`/bed `4.17%` OPEX void/wage buffer) | 2, 3 | High: an additional `-4.4%` void (Unite `95.6%` level on top of OPEX) cuts YoC to `3.46%` and leaves `£6.74bn` unamortised at Year 50; StuRents `85.3%` private direct-let occupancy cuts YoC to `2.72%` and leaves `£59.13bn` unamortised at Year 50 | `[C]` / `[D]` | Below-market SPTSA rents (`£127.50`/wk Nat) should command far higher occupancy than overpriced private direct-let halls, but explicit regional occupancy stress belongs in `v0.7.0`. |
| Blended Split-Spec CapEx (`£83,059`/bed; `£84.72bn` total; zero-CPO surplus land) | 1, 3 | High: `+15%` construction cost inflation (`£97.43bn`) lowers YoC from `3.78%` to `3.29%` and leaves `£21.93bn` debt at Year 50; Table 4A Open-Market Brownfield (`£103k`/bed, `£105.06bn`) peaks at `£95.5bn` debt (`3.79%` YoC under legacy OPEX) | `[C]` | Revisit against updated BCIS tender indices and BSR Gateway 2/3 approval timelines; Tier 2's `£92k` blended rate carries `£4.8k`/bed headroom over exact `80/20` regional captions. |
| Real PWLB HRA financing rate (`2.45%` real standalone; `2.05%` consolidated) | 3 | High: `+100 bps` higher real PWLB (`3.45%` real) raises peak debt to `£79.65bn` (Year 9) and leaves `£39.66bn` debt unamortised at Year 50 (`3.78%` YoC only `33 bps` above `3.45%` interest) | `[B]` | Directly tracks real 30–50yr gilt yields. Revisit at every OBR/DMO gilt-curve update. |
| 9-year physical delivery pace (`88.9k`/yr avg Tier 2 new builds; `130k`/yr peak in Years 5–6) | 1, 4 | Moderate on finance (slower build pushes peak debt later and enlarges Option T1-B transition cost); very high on delivery feasibility (`3.6×` pre-pandemic private PBSA peak of `36k`/yr) | `[D]` | Every `+1` year delay in rollout adds `~£0.6bn–£1.2bn` to Option T1-B transition `D.99` costs. Revisit with modular/MMC supply-chain audit. |
| Summer net surplus (`£209.5m`/yr at `27.6%` occupancy with 4-limb SPTSA Act override) | 2, 3 | Small to moderate: downside without override (`£102.2m`/yr, `-£107.3m`/yr) reduces NOI by `3.3%` (`-£105`/bed), extending debt payoff by `~2–3` years | `[C]` / `[D]` | Depends on statutory planning override for short-term summer lets across university cities. |
| ESA 2010 `S.11001` market-producer classification (`>50%` sales-to-cost test) | 4 | High on departmental budgets: reclassification to `S.13` central government would move `£84.72bn` CapEx into DfE CDEL (though UK consolidated `PSNB` and `PSNFL` are already fully consolidated!) | `[B]` | Quantitative sales-to-cost ratio is `125.5%` consolidated (`118.1%` standalone) at Year 10 — more than double the `50%` MGDD threshold — so risk lies in statutory rent-setting control rather than cost coverage. |

---

## 7. Checks and reference outputs

Automated verification is maintained under `tests/` and run with `pytest`:

- **Split-Spec and ramp identities (`tests/test_v040_upgrade.py`):** Asserts `800k + 180k + 40k == 1,020,000` beds, `£73.60bn + £7.92bn + £3.20bn == £84.72bn` CapEx, exact sums of all four `Y1–Y9` delivery ramps, `CUMULATIVE_ACTIVE_BEDS_Y1_Y9_K == [150..1,020]`, `sum(UNPLACED_Y1_Y9_K) == 3,792k`, bottom-up OPEX (`£1,900` Nat / `£2,400` Lon), FF&E (`£3,200`/bed), and `£863.78`/bed sinking fund (`£0.881bn`/yr).
- **ONS `S.11001` PIM `P.51c` neutrality & Option T1-B (`tests/test_v040_upgrade.py`):** Asserts exact year-by-year `pbsa_pscbd_bn + pbsa_psni_bn == pbsa_psnb_bn` matching the cash-basis identity (`P.51c` cancels to `£0.0bn` in `PSNB` in all 50 years), verifies `£5.19bn` (100%) / `£3.94bn` (76%) 9-year Option T1-B `D.99` totals with strict Year-10+ sunset, and verifies Year-50 closing debt `== £0.0bn`.
- **Declining-debt amortisation & pathway monotonicity (`tests/test_accounting_identities.py`, `tests/test_parameter_transmission.py`):** Confirms zero LURA CPOs, strict per-bed CapEx monotonicity (`£70,990 < £81,800 < £103,000`), and full Year-50 debt amortisation on all self-financing pathways (`1a`, `1b`, `4`, and Split-Spec Lead), while standalone London HRB (`£155k`/bed) leaves `£143.2bn` debt at Year 50.

### Reference outputs (`Model v0.6.0` Split-Spec `S.11001` Lead)

Taken directly from `outputs/locked_tables/DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md` (Tables 4 and 4A) and live `run_pbsa_capital_engine(cfg)` (`1,020,000` beds, `£84.72bn` CapEx, `£83,059`/bed, `3.78%` Yield-on-Cost, constant 2026 prices; borrowing-impact sign: negative reduces borrowing):

| Horizon | Cumulative Active Beds | Gross CapEx (£bn) | NOI After Sinking (£bn) | PIM P.51c (£bn) | Standalone PWLB Interest 2.45% (£bn) | Consolidated Gilt Interest 2.05% (£bn) | Closing PWLB Debt (£bn) | SPTSA PSCBD (£bn) | SPTSA PSNB (£bn) | ESA Sales to Cost Cons (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Year 1 | 150,000 | 3.20 | 0.24 | 0.05 | 0.00 | 0.00 | 3.00 | -0.25 | +2.94 | 226.8 |
| Year 5 | 603,000 | 13.34 | 1.69 | 0.68 | 0.73 | 0.61 | 41.93 | -0.87 | +11.74 | 136.7 |
| Year 9 (Peak Debt) | 1,020,000 | 6.17 | 3.10 | 1.27 | 1.76 | 1.47 | 76.53 | -1.21 | +4.10 | 125.7 |
| Year 10 | 1,020,000 | 0.00 | 3.21 | 1.27 | 1.88 | 1.57 | 75.20 | -1.25 | -2.09 | 125.5 |
| Year 15 | 1,020,000 | 0.00 | 3.21 | 1.27 | 1.70 | 1.43 | 68.04 | -1.39 | -1.65 | 129.3 |
| Year 20 | 1,020,000 | 0.00 | 3.21 | 1.27 | 1.51 | 1.26 | 59.96 | -1.55 | -2.29 | 133.9 |
| Year 25 | 1,020,000 | 0.00 | 3.21 | 1.69 | 1.29 | 1.08 | 50.85 | -1.31 | -2.51 | 127.2 |
| Year 46 (Debt Cleared) | 1,020,000 | 0.00 | 3.21 | 1.69 | 0.03 | 0.02 | 0.00 | -2.37 | -3.68 | 163.1 |
| Year 50 | 1,020,000 | 0.00 | 3.21 | 1.69 | 0.00 | 0.00 | 0.00 | -2.39 | -3.70 | 164.0 |

### External benchmarking (`scripts/check_pbsa_model_fit.py`)

Raw external files were fetched into gitignored `data/external_benchmarks/raw/` and summarised into `data/external_benchmarks/pbsa_model_fit_summary_v0.6.0.csv` (`17` rows). **Download audit:** `HEPI Report 203` (`HTTP 200`, 533 KB PDF) and `DTRE / StuRents 2026–27` (`HTTP 200`, 765 KB HTML) downloaded cleanly; `Save the Student 2026` returned **`HTTP 403` (Cloudflare anti-bot challenge)** and was not bypassed. Table 7A clearly tags Save the Student 2026 figures as secondary web-indexed citations rather than direct `curl` extracts.

#### Table 7A — Regulated SPTSA rents vs. Save the Student 2026 market rents

*Basis:* SPTSA regulated rents exclude utility bills because Pillar 2 separately funds a direct SPTSA Band A/B 19°C utility grant (`£445.57`/yr over 40 weeks = `£11.14`/wk; `£579.25`/yr over 52 weeks, vs. `£863.10`/yr for PRS houses). Save the Student 2026 secondary web citations report `£575`/mo national (`£132.69`/wk) and `£793`/mo London (`£183.00`/wk), with `61%` of respondents having bills included (and `39%` paying `£68–£83`/mo extra) and `61%` struggling with rent.

| Contract and Geography | SPTSA Student Rent Only (£/yr and £/wk) | SPTSA Rent Plus Pillar 2 Utility Grant (£/yr) | Save the Student 2026 Market Equivalent (£) | Student Cash Rent Saving vs. STS | Total Rent-Plus-Bills Gap vs. STS |
|---|---:|---:|---:|---:|---:|
| National — 40-week contract | £5,100 (£127.50/wk) | £5,546 (£138.64/wk) | £5,308 (40-wk equiv at £132.69/wk) | -£208 (-3.9%) | +£238 (+4.5%; excl. 39% STS extra bills) |
| National — 52-week contract | £6,000 (£115.38/wk) | £6,579 (£126.52/wk) | £6,900 (12 × £575/mo) | -£900 (-13.0%) | -£321 (-4.6%) |
| London — 40-week contract | £6,900 (£172.50/wk) | £7,346 (£183.64/wk) | £7,320 (40-wk equiv at £183.00/wk) | -£420 (-5.7%) | +£26 (+0.3%; excl. 39% STS extra bills) |
| London — 52-week contract | £8,165 (£157.02/wk) | £8,744 (£168.16/wk) | £9,516 (12 × £793/mo) | -£1,351 (-14.2%) | -£772 (-8.1%) |

*Note on annual student outlay:* Because many private tenancies run for 44–52 weeks (especially HMOs), moving a student from a 12-month `£575`/mo (`£6,900`/yr) or London `£793`/mo (`£9,516`/yr) market tenancy onto a 40-week SPTSA contract (`£5,100` / `£6,900` with `£0` student utility bills) cuts annual student housing cash outlay by **`£1,800`/yr (`-26.1%`)** nationally and **`£2,616`/yr (`-27.5%`)** in London.

#### Table 7B — Delivery pace, occupancy, and stress benchmarks vs. HEPI Report 203 (July 2026) and DTRE / StuRents (Dec 2026)

| Benchmark Dimension | Model v0.6.0 SPTSA Assumption | External 2026 Benchmark | Source (Direct Download) | Comparison and Model Stress Outcome |
|---|---|---|---|---|
| Annual new-build delivery pace | `88,889`/yr avg Tier 2 (`130,000`/yr peak in Years 5–6; `113,333`/yr avg incl. `220k` transfers/acquisitions) | `<20,000` new PBSA beds added in 2025 (`36,000` in 2019 pre-pandemic) | HEPI Report 203 (July 2026, p. 8, `HTTP 200`) | Model average new build is **`4.4×` 2025 delivery** (`2.5×` pre-COVID; peak `3.6×` pre-COVID) — major physical delivery-capacity stretch |
| Term-time occupancy vs. institutional halls | `100%` gross rent minus `£242`/bed (`4.17%`) OPEX void/wage buffer (`~95.8%` effective) | `95.6%` Unite Students `2026/27` (`-0.3%` avg rent, `+0.6%` LFL income; down from `97.5%` / `+8.2%` two years prior) | DTRE / Unite (Dec 2026, `HTTP 200`) | Aligns within `0.2pp` if OPEX buffer is dedicated to voids; if `4.4%` void hits *on top* of OPEX, YoC drops to `3.46%` leaving `£6.74bn` debt at Year 50 |
| Term-time occupancy vs. private direct-let | `~95.8%` effective (no explicit void lever) | `85.3%` StuRents `2026/27` private direct-let occupancy (flat YoY; private rents `-0.7%` vs. university-owned `+4.3%`) | DTRE / StuRents (Dec 2026, `HTTP 200`) | Severe stress: applying `85.3%` occupancy cuts NOI to `£2.30bn` (`2.72%` YoC) and leaves **`£59.13bn`** debt unamortised at Year 50 |
| Living-at-home / residential demand | `68%` living away / `32%` living at home (`1.02m` beds covers `68%` of `1.5m` English FT stock) | `21%` UK parental home (HESA `2024/25`); broad commuter `25%–50%`; `>100,000` London bed shortfall; `695,740` record UCAS applicants | HEPI Report 203 (pp. 12, 18, 24) and DTRE (`HTTP 200`) | Strong demand floor, especially in London (`204k` SPTSA London beds at `20%` share vs. `>100k` current shortfall) |
| HMO displacement and Renters' Rights Act | `242,857` implied HMO homes released (memo only, `£0` Ledger 1 credit) | `33%–50%` of students live in HMOs (`~1` in `10` English private tenancies); Renters' Rights Act 2025 risks landlord exits | HEPI Report 203 (pp. 9, 14, 32, `HTTP 200`) | Supports structural demand for regulated public PBSA as private student HMOs tighten, without relying on HMO-release credits in Ledger 1 |

#### Fit assessment and like-for-like caveats

- **Regulated rents sit cleanly below market, especially on 52-week and total annual outlay:** SPTSA's `£127.50`/wk National (`£6,000`/yr 52-week) and `£172.50`/wk London (`£8,165`/yr 52-week) rents undercut Save the Student 2026 market averages on both weekly and 12-month bases while removing utility-bill risk entirely from students via Pillar 2 grants.
- **Physical build pace is the single largest empirical stretch:** Delivering `800,000` Tier 2 new-build beds over `9` years (`88.9k`/yr average, `130k`/yr peak) exceeds the UK PBSA sector's 2025 output (`<20k`/yr) by more than `4×` and its 2019 pre-pandemic peak (`36k`/yr) by `2.5×–3.6×`. While `220,000` beds come from existing university hall transfers and turnkey commercial acquisitions, the new-build ramp assumes national industrialised MMC scaling far beyond historical private delivery.
- **Self-amortisation has narrow headroom against occupancy, gilt-yield, and CapEx shocks:** At `3.78%` Yield-on-Cost vs. `2.45%` real PWLB, the baseline clears debt in Year 46 (`4` years inside the 50-year horizon). Consequently, either `+100 bps` real PWLB (`£39.66bn` Year-50 debt), `+15%` CapEx (`£21.93bn`), or private-sector `85.3%` occupancy (`£59.13bn`) breaks 50-year self-amortisation unless rents, grants, or loan maturities adjust.
- **Like-for-like caveats:** (i) Save the Student 2026 could not be fetched directly via `curl` (`HTTP 403` Cloudflare); its `£575`/`£793` monthly figures mix 40-week halls, 52-week HMOs, and `61%` bills-inclusive / `39%` bills-excluded contracts; (ii) DTRE's `85.3%` StuRents occupancy reflects high-rent private direct-let PBSA priced well above SPTSA's regulated rents (whereas affordable university-owned halls grew rents `+4.3%` in `2026/27` and Unite achieved `95.6%`); (iii) `pbsa_capital.py`'s `20%` London share (`£5,460` 40-wk blended rent) does not yet reconcile exactly with `student_finance.py`'s `16.2%` (`£5,391.60`) or Option T1-B's `18.18%` (`£5,427.24`).

---

## 8. Known gaps and where to pick this up

Work stopped at `Model v0.6.0` (December 2026) with all `pbsa_capital.py` accounting, Split-Spec, and Option T1-B tests green. Recommended next steps are grouped by scope:

### Code organisation (`v0.7.0`)

- **Reconcile the three London bed shares (`20.0%` vs. `16.2%` vs. `18.18%`):** Unify `split_spec_london_bed_share` (`pbsa_capital.py`), `PBSA_LIVING_AWAY_NON_TUITION_ANNUAL_GBP` (`student_finance.py`, currently `16.2%`), and `T1B_LONDON_SHARE` (`student_finance.py`, `18.18%`) to a single YAML parameter so blended student loan rents and SPTSA revenue use the identical regional mix.
- **Externalise hardcoded `v0.4.0` Split-Spec constants into YAML:** Move `TIER2_*`, `TIER1A_*`, `TIER1B_*`, the four `Y1_Y9` ramp vectors, `BOTTOM_UP_OPEX_SCHEDULE`, `INITIAL_TURNKEY_FFE_SCHEDULE`, `SINKING_FUND_LIFECYCLE_SPEC`, and `SUMMER_REVENUE_SCHEDULE` out of `pbsa_capital.py` into `config/policy_scenarios.yaml`, and align the `£92k` Tier 2 / `£44k` Tier 1A blended CapEx figures with exact `80/20` regional arithmetic.
- **Fix internal reporting drifts:** Update `SINKING_FUND_LIFECYCLE_SPEC` reference scalars (`£8.5bn` / `-£5.4bn` / Yr 58) to match live `_simulate_sinking_fund_60yr()` outputs (`£10.92bn` Yr 25 / `-£6.26bn` Yr 36 / Yr 55), fix Table 4A's `Yr 10 Peak Debt` column header to report true Year-9 peak (`£76.53bn`), and add an explicit `esa_market_test_sales_to_cost_pct` column and test assertion.

### Modelling additions (`v0.7.0`+)

- **Explicit term-time occupancy parameter and regional build-cost dispersion:** Separate term-time occupancy (e.g. `95%` central, `88%` regional downside) from the OPEX bad-debt/wage buffer so void sensitivity is visible directly in `pbsa_levers`, and split National CapEx into high-cost South East / university cities vs. lower-cost northern regions.
- **Gilt-yield and consolidated-debt sensitivity suite:** Add an explicit real PWLB/gilt yield lever (`+50 bps` / `+100 bps` / `+150 bps`) and an optional consolidated-gilt debt-amortisation path (`2.05%` real) alongside the standalone `2.45%` PWLB schedule, plus explicit interest coupling for the Years 30–54 sinking-fund revolving liquidity bridge.
- **Post-Renters' Rights Act 2025 HMO supply interaction and longer-ramp delivery stress:** Model a `12–15`-year delivery ramp sensitivity (closer to historical UK construction capacity) showing the trade-off between slower Tier 2 delivery and larger Option T1-B transition `D.99` costs, alongside private HMO landlord exits under the Renters' Rights Act 2025.
- **Formal ONS `S.11001` classification sensitivity:** Add an explicit sensitivity showing the DfE CDEL and Maastricht GGGD impact if ONS classified SPTSA inside Central Government (`S.1311`) due to statutory rent regulation, while confirming zero change to already-consolidated UK `PSNB`, `PSND`, and `PSNFL`.
