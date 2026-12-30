# Plan 2 Repayment and Interest Threshold Freeze Model Specification

This document records the design, data, methods, and outputs of the standalone Plan 2 threshold freeze analysis module (`src/delta_engine/plan2_freeze.py`) in `delta-antigravity-engine` at `Model v0.6.0`. It is a companion technical note to [he_student_loans.md](he_student_loans.md), written so a future maintainer or an independent analyst working in Python, R, or Excel can inspect how the 2027–30 Plan 2 threshold freeze affects borrower payslips, lifetime repayments, and public accounts, and reproduce the calculation from scratch.

---

## 1. Overview and build state

| Field | Current build state |
|---|---|
| Model domain | Plan 2 Repayment and Interest Threshold Freeze (English-domiciled Plan 2 undergraduate student loans) |
| Module | `src/delta_engine/plan2_freeze.py` (standalone extension; zero edits to locked `student_finance.py` or YAML configs) |
| Parent baseline | `Model v0.6.0` / `Document Suite v1.1` |
| Date | December 2026 |
| Price base | Constant 2026 prices (GBP), with explicit nominal cash-flow schedules inside the annual repayment and discounting loop |
| Base fiscal year | `2026–27` (`t = 1`, price index `= 1.000000`) |
| Cohort scale | `75,000` simulated borrowers (`rng_seed = 202601`); `450,000` annual cohort scaling; `14` subject groups; `30`-year fresh term and `22`-year mid-career sensitivity |
| Primary source files | `src/delta_engine/plan2_freeze.py`, `scripts/run_plan2_freeze_analysis.py`, `tests/test_plan2_freeze.py`, `config/baselines_2026.yaml`, `config/policy_scenarios.yaml` |
| Primary output files | `outputs/plan2_freeze/plan2_freeze_headline.csv`, `plan2_freeze_deciles.csv`, `plan2_freeze_subjects_14.csv`, `plan2_freeze_yearly_cash_squeeze.csv`, `plan2_freeze_summary_v0.6.0.json` |
| Scheduled review triggers | `6 April 2027` statutory freeze start; `6 April 2030` return to inflation uprating; February 2030 statutory RPI-to-CPIH alignment; annual DfE and SLC statistical releases |

### Summary of the statutory change and policy scenarios

Under enacted Plan 2 regulations effective from `6 April 2027` (`SI 2026/1175`), both the lower repayment threshold (`£29,385`) and the upper interest-taper threshold (`£52,885`) remain nominally flat across financial years `2027–28`, `2028–29`, and `2029–30`—four consecutive tax years at `£29,385` including the `2026–27` base year. When inflation uprating resumes on `6 April 2030`, thresholds rise by nominal RPI from the frozen nominal base without catch-up. At the model's `3.00%`/year pre-2030 RPI assumption, three years of nominal freeze reduce the real repayment threshold permanently by `-8.49%` (from `£29,385` to `£26,891` in constant 2026 prices) and the real upper interest threshold permanently from `£52,885` to `£48,397` from `2030–31` onward. This enacted freeze sits on top of earlier Plan 2 threshold freezes (`2016–18` and `2021–25`), and this module evaluates the policy strictly forward from the enacted `2026–27` `£29,385` starting point.

Because the primary reform benchmark for resolving repeated Plan 2 threshold freezes is a return to the original 2012 policy intent—annual uprating in line with average earnings—this specification evaluates three policy scenarios plus one diagnostic decomposition:

- **Baseline Scenario (AWE indexed increases):** Restores the original 2012 policy intent from FY `2027–28` onward, uprating both repayment and interest thresholds annually in line with nominal Average Weekly Earnings (specifically **ONS `EARN01` Whole Economy Regular Pay**, seasonally adjusted, excluding bonuses and arrears, year-on-year three-month average growth comparing January–March with the previous January–March — ONS series **`KAI9`**).
- **RPI indexed increases:** Uprates both repayment and interest thresholds annually by nominal **ONS Retail Prices Index (`RPI`, March-on-March `CZBH`)** from FY `2027–28` onward, reflecting the 2022 permanent switch away from earnings uprating without the `2027–30` nominal freeze.
- **Announced 2027–30 Freeze and RPI thereafter:** Current enacted law (`SI 2026/1175`), holding repayment and interest thresholds nominally frozen across `2027–28` to `2029–30` and resuming nominal `RPI` uprating (aligned with `CPIH` from February 2030) from `6 April 2030`.
- **Repayment-Threshold Freeze Only (Diagnostic):** Freezes only the `£29,385` repayment threshold across `2027–30` while uprating the `£29,385–£52,885` interest thresholds by nominal `RPI`, isolating how much of the pure freeze effect comes from the repayment threshold versus the simultaneous interest-taper freeze.

### Cross-party statutory record and indexation measures (`2010–2030`)

Plan 2 repayment and interest terms are governed by Section 22 of the *Teaching and Higher Education Act 1998* and *The Education (Student Loans) (Repayment) Regulations 2009* (`SI 2009/470`). Successive UK governments have amended thresholds for existing borrowers through negative-resolution Statutory Instruments, changing both nominal levels and the statutory uprating index:

- **ONS Average Weekly Earnings (`EARN01`, Whole Economy Regular Pay, series `KAI9`):** Enacted under `SI 2018/284` to track whole-economy nominal regular pay growth (Great Britain, seasonally adjusted, excluding bonuses and arrears; year-on-year percentage change comparing the January–March three-month average against the previous January–March; corresponding single-month level series **`KAI7`**, distinct from Total Pay level `KAB9` and growth `KAC3`). Because regular pay captures both price inflation and real wage growth, `KAI9` preserves the earnings percentile at which graduates start repaying.
- **ONS Retail Prices Index (`RPI`, March-on-March annual rate `CZBH`):** Tracks retail price inflation only; when real wages grow, `RPI` uprating lowers the threshold permanently relative to graduate earnings.
- **February 2030 ONS `RPI`–`CPIH` alignment:** From February 2030, the ONS aligns `RPI` methods with the Consumer Prices Index including owner occupiers' housing costs (`CPIH`), reducing expected post-April 2030 uprating rates relative to historical `RPI` (reflected in the `PES (2025) 09` step from `3.00%` to `2.10%`).

Across the `14` tax years from `2016–17` to `2029–30`, Plan 2 thresholds were nominally frozen in `8` years, uprated by ONS `EARN01` (`KAI9`) in `3` years (`2019–22`), uprated by `RPI` (`CZBH`) in `2` years (`2025–27`), and reset once (`2018–19`):

| Period | Statutory instrument or announcement | Threshold and indexation change | Statutory effect |
|---|---|---|---|
| `2010–2012` | `SI 2012/1309` and 2011 Higher Education White Paper | Plan 2 launched at `£21,000` lower / `£41,000` upper with stated policy to uprate annually by average earnings from April 2016/2017 | Established earnings-linked policy intent (**Baseline Scenario (AWE indexed increases)**) |
| `Nov 2015` | Autumn Statement 2015 (Freeze #1) | Retrospectively froze `£21,000` / `£41,000` for 5 years (intended to April 2021) before the first cohort entered repayment | Suspended the original earnings-uprating commitment for `2016–17` and `2017–18` |
| `Feb–Apr 2018` | `SI 2018/284` | Reversed Freeze #1, reset thresholds to `£25,000` / `£45,000`, and legislated automatic annual ONS `EARN01` Whole Economy Regular Pay (`KAI9`, Jan–Mar 3-month average YoY) uprating | Delivered `3` earnings-linked rises (`£25,725` in `2019–20`, `£26,575` in `2020–21`, `£27,295` in `2021–22`) |
| `Mar & Dec 2022` | `SI 2022/301` and `SI 2022/1335` (Freeze #2 + index downgrade) | Froze `£27,295` / `£49,130` for 3 years (`2022–23` to `2024–25`, 4 tax years total at `£27,295`) and permanently replaced ONS `EARN01` (`KAI9`) with ONS `RPI` (`CZBH`) from April 2025 | Permanently abolished earnings uprating (**RPI indexed increases** regime); drawn to the special attention of the House of Lords Secondary Legislation Scrutiny Committee |
| `Nov 2025 / Nov 2026` | Autumn Budget 2025 and `SI 2026/1175` (Freeze #3) | Retained the 2022 `RPI`-only mechanism and froze `£29,385` repayment, `£29,385` lower interest, and `£52,885` upper interest thresholds across `2027–28` to `2029–30` (4 tax years total at `£29,385`) | Enacted **Announced 2027–30 Freeze and RPI thereafter** (resuming `RPI`, aligned with `CPIH` from Feb 2030, on `6 April 2030` without catch-up); drawn to the special attention of the Lords Secondary Legislation Scrutiny Committee (`26 Nov 2026`) |

### Out of scope in the current build

- Retrospective losses accumulated from earlier Plan 2 threshold freezes prior to FY `2026–27` (`2016–18` at `£21,000` and `2021–25` at `£27,295`).
- Monthly HMRC PAYE intra-year earnings volatility, bonus spikes, mid-year threshold changes, and Student Loans Company (SLC) refund timing lags.
- Macroeconomic recessions, business cycles, or time-varying inflation paths beyond the two-step `PES (2025) 09` RPI schedule (`3.00%` to February 2030, `2.10%` thereafter).
- Overseas borrower repayment thresholds, country-band adjustments, and cross-border collection compliance.
- Voluntary early repayments ahead of statutory PAYE deductions and behavioural labour-supply responses to higher effective marginal tax rates.
- Individual borrower-specific historical debt-accrual paths reconstructed across all 11 historical Plan 2 entry cohorts (`2012–2022`).

---

## 2. How the stages connect

`plan2_freeze.py` reuses the exact deterministic `75,000`-borrower earnings, survival, and starting-debt panel from Sub-models 1 and 2 of [he_student_loans.md](he_student_loans.md) (generated with identical random seeds `rng_seed + 302` and `rng_seed + 399`). It applies four parallel Plan 2 threshold schedules (**Baseline Scenario (AWE indexed increases)**, **RPI indexed increases**, **Announced 2027–30 Freeze and RPI thereafter**, and **Repayment-Threshold Freeze Only (Diagnostic)**) across three cohort definitions (`fresh_30yr`, `midcareer_22yr_45k`, and `midcareer_22yr_52k`), steps each borrower through an annual PAYE and interest-accrual loop, and aggregates immediate cash hits, permanent lifetime repayment differences, and public-account valuations (`DfE FReM RAB` and `ONS D.99`).

```mermaid
flowchart LR
    P0["Locked v0.6.0 CRN panel (75,000 borrowers)"] --> St1["1. Cohorts and starting balances"]
    St1 --> St2["2. Threshold and interest-taper schedules"]
    St2 --> St3["3. Annual cash-flow loop and loss accounting"]
    St3 --> St4["4. Decile, subject, and public-accounts tables"]
```

---

## 3. Sub-model specifications

### Stage 1: Cohort definitions and starting balances

#### Purpose

Define three borrower cohorts on the shared `75,000`-borrower Common Random Numbers (CRN) panel so the 2027–30 freeze can be measured both over a full 30-year Plan 2 repayment lifecycle and immediately on established mid-career earners.

#### Inputs

- **Inherited empirical panel (from `student_finance.py`):**
  - Real annual earnings matrix (`75,000 × 58`, constant 2026 GBP), subject indices (`0` to `13`), population weights summing to `1.0`, graduation ages (`srdd_ages`), and shared ONS Gompertz–Makeham death years (`death_years`).
  - Subject- and duration-stratified Plan 2 starting balances (`plan2_principals`, weighted mean `£52,000.00`, floored at `£5,000`).
- **Cohort slice parameters:**
  - Fresh cohort horizon: `30` years (`t = 1..30`, FY `2026–27` to FY `2055–56`).
  - Mid-career slice: Career Years `9–30` (`22` years remaining; `MIDCAREER_START_YEAR_1IDX = 9`, representing an established `~2018` SRDD borrower entering FY `2026–27` with 8 years already elapsed).
  - Representative mid-career starting balances: `£45,000` (typical mid-career balance) and `£52,000` (higher balance).
  - Long-run real AWE growth rate (`real_awe_growth = 0.012`) used to rebase sliced mid-career earnings back to FY `2026–27` economy-wide wage levels.

#### Outputs

- Three parallel cohort specifications (`fresh_30yr`, `midcareer_22yr_45k`, `midcareer_22yr_52k`), each supplying starting principals (`N,`), real earnings (`N × H`), normalised borrower weights (`N,`), and conditional death-year vectors (`N,`).

#### Method

1. **Fresh 30-year cohort (`fresh_30yr`):** Take columns `0..29` (`30` years) of the real earnings panel, the full population weights, `death_years`, and `plan2_principals` (`£52,000` weighted mean).
2. **Mid-career 22-year sensitivities (`midcareer_22yr_45k` and `midcareer_22yr_52k`):**
   - Slice real earnings columns `8..29` (Career Years `9–30`, `22` years remaining).
   - Remove the 8 years of *future* economy-wide real AWE growth embedded in columns `8..29` by multiplying by $\exp(-0.012 \times 8) \approx 0.9085$, so FY `2026–27` sits at `2026–27` cross-sectional Career Year 9 wage levels while preserving the full Career Year 9–30 progression and future `+1.2%`/year real AWE growth from `2026–27` onward.
   - Condition population weights strictly on borrowers alive at Career Year 9 (`death_years > 8`, ~99.4% of the panel), re-normalise survivor weights to `1.0`, and shift remaining death years by `-8`.
   - Assign uniform starting balances of `£45,000` (`midcareer_22yr_45k`) and `£52,000` (`midcareer_22yr_52k`).

#### Out of scope in this build

- Reconstructing individual borrower balances across 2012–2021 entry cohorts using historical RPI spikes, Prevailing Market Rate caps, and prior repayment histories.
- Post-2023 Plan 5 borrowers (Plan 5 is unaffected by the Plan 2 threshold freeze and is modelled in [he_student_loans.md](he_student_loans.md)).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/plan2_freeze.py :: _generate_shared_plan2_panel()` (L323–403) and cohort assembly in `run_plan2_freeze_analysis()` (L581–650).
- Calls `_generate_unified_14_subject_cohort()` with `horizon_years = 58`, `rng_seed + 302`, and `rng_seed + 399` so every borrower draw matches `student_finance.py` bit for bit.

---

### Stage 2: Threshold and interest-taper schedules

#### Purpose

Construct consistent nominal and constant-2026-price schedules for the lower repayment threshold (`£29,385`), lower interest threshold (`£29,385`), and upper interest threshold (`£52,885`), together with each borrower's annual nominal Plan 2 interest rate across all four policy arms.

#### Inputs

- **Statutory FY `2026–27` anchors (`config/baselines_2026.yaml`):**
  - Base lower repayment and lower interest threshold: `£29,385`.
  - Base upper interest threshold: `£52,885`.
  - Plan 2 interest spread: `0.00%` at or below lower interest threshold, sliding linearly to `+3.00%` at or above upper interest threshold, subject to a `6.00%` statutory nominal interest cap.
  - Indicative nominal RPI path (`PES (2025) 09`): `3.00%` in Years 1–4 (`2026–27` to `2029–30`) and `2.10%` from Year 5 (`2030–31`) onward.
  - Long-run real Average Weekly Earnings growth: `+1.20%`/year (`real_awe_growth = 0.012`), projecting the statutory **ONS `EARN01` Whole Economy Regular Pay (`KAI9`)** uprating basis in real terms above `RPI`.

#### Outputs

- Nominal threshold vectors (`repay_lower_nom`, `int_lower_nom`, `int_upper_nom`, length `H`) and constant-2026-price equivalents (`repay_lower_real`, `int_upper_real`) for each of the four arms:
  - **Baseline Scenario (AWE indexed increases)**
  - **RPI indexed increases**
  - **Announced 2027–30 Freeze and RPI thereafter**
  - **Repayment-Threshold Freeze Only (Diagnostic)**
- Borrower-by-year nominal interest rate matrix (`N × H`).

#### Method

1. **Price index and step inflation:** Set `price_idx[0] = 1.000` (FY `2026–27`) and compound `price_idx[k] = price_idx[k - 1] × (1 + rpi_nom[k - 1])` for `k >= 1`. The step inflation rate moving from year `k - 1` to year `k` is therefore `rpi_nom[k - 1]` (`3.00%` for steps into FY `2027–28`, `2028–29`, `2029–30`, and `2030–31`, and `2.10%` from `2031–32` onward).
2. **Threshold index schedules (`idx[0] = 1.000`):**
   - **Baseline Scenario (AWE indexed increases):** `idx[k] = idx[k - 1] × (1 + rpi_nom[k - 1]) × (1 + 0.012)` for all `k >= 1`, raising real thresholds by `+1.20%`/year from FY `2027–28` onward in line with projected nominal ONS `EARN01` (`KAI9`) earnings growth. Applied to both repayment and interest thresholds.
   - **RPI indexed increases:** `idx[k] = idx[k - 1] × (1 + rpi_nom[k - 1])` for all `k >= 1` (`idx == price_idx` identically, holding real thresholds strictly flat at `£29,385` and `£52,885`). Applied to both repayment and interest thresholds.
   - **Announced 2027–30 Freeze and RPI thereafter:** `idx[k] = 1.000` for `k = 0, 1, 2, 3` (`2026–27` to `2029–30`); for `k >= 4` (`2030–31` onward), `idx[k] = idx[k - 1] × (1 + rpi_nom[k - 1])`. Applied to both repayment and interest thresholds.
   - **Repayment-Threshold Freeze Only (Diagnostic):** Uses the **Announced 2027–30 Freeze and RPI thereafter** index for `repay_lower_nom`, and the **RPI indexed increases** index for `int_lower_nom` and `int_upper_nom`.
3. **Variable Plan 2 nominal interest rate:** For borrower $i$ in year $k$ with nominal earnings $E_{i,k}$:
   $$f_{i,k} = \text{clip}\!\left(\frac{E_{i,k} - \tau^{\text{int,low}}_k}{\tau^{\text{int,high}}_k - \tau^{\text{int,low}}_k},\; 0,\; 1\right), \qquad r_{i,k} = \min\!\left(0.0600,\; \text{RPI}_k + 0.0300 \cdot f_{i,k}\right)$$

#### Out of scope in this build

- Prevailing Market Rate (PMR) temporary interest caps triggered when commercial personal loan rates fall below `RPI + 3%`.
- In-study interest accrual prior to SRDD (`RPI + 3%` during study is absorbed into the `£52,000` starting balance anchor).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/plan2_freeze.py :: build_threshold_indices()` (L144–179) and `_run_cohort_arms()` (L459–531), reusing `_plan2_tapered_nominal_interest()` from `student_finance.py`.
- **Year-5 indexing alignment vs. `student_finance.py` (L1219–1221):** In `student_finance.py`, the legacy Plan 2 memo used `rpi_nom[k]` rather than `rpi_nom[k - 1]` at `k = 4` (FY `2030–31`), introducing a small extra `-0.87%` real drop at Year 5 (`1.021 / 1.030`). `plan2_freeze.py` applies `rpi_nom[k - 1]` consistently across all arms so **RPI indexed increases** is strictly flat in real terms and **Announced 2027–30 Freeze and RPI thereafter** reflects an exact 3-year real erosion (`-8.49%` to `£26,891`) with no Year-5 kink. The separate helper `verify_live_plan2_parity()` (L406–456) sets `legacy_student_finance_indexing=True` to verify exact parity with locked `live_plan2` (`38.33%` DfE RAB and `52.80%` ONS `D.99`).

---

### Stage 3: Cash-flow loop and immediate vs. lifetime loss accounting

#### Purpose

Simulate dated annual nominal and real repayments for every borrower across each arm, isolate immediate 2027–30 payslip losses and newly dragged-in borrowers, and decompose the pure freeze impact cleanly into its repayment-threshold and interest-taper channels.

#### Inputs

- Cohort starting principals, nominal earnings (`earnings_real × price_idx`), death years, nominal threshold schedules, and borrower-year nominal interest matrices from Stages 1 and 2.
- Statutory Plan 2 repayment rate (`9.0%` above `repay_lower_nom`) and term (`30` years fresh; `22` years mid-career).

#### Outputs

- Full `(N × H)` nominal (`paye_nom_cf`) and constant-2026-price (`paye_real_cf = paye_nom_cf / price_idx`) annual repayment matrices.
- Borrower-level lifetime real repayments, write-off flags (`1.0` if death or term write-off `> £1.00`, else `0.0`), and surviving-only clearance years (`NaN` if not cleared in full while alive).
- Exact immediate cash-hit and newly dragged-in indicators for FY `2027–28` through FY `2035–36`.

#### Method

1. **Annual PAYE loop (`t = 1..H`):**
   - Identify active borrowers (`active = alive & (bal > £10^-6)`).
   - Accrue annual interest: `bal = bal × (1 + r[i, t])` on active balances.
   - Collect PAYE deduction: `actual_paye = min(bal, 0.09 × max(0, E[i, t] - repay_lower_nom[t]))` on active balances, then reduce `bal`.
   - Apply statutory mortality cancellation (`death_year == t`): write off remaining `bal` (`£0` estate recovery), set `bal = 0`, and set `alive = False`.
   - Record full clearance year strictly for surviving borrowers who cleared their balance via PAYE in year `t`: `just_cleared = active & alive & isnan(cleared_year) & (bal <= £10^-6) & (writeoff_t <= £10^-6)`.
   - At `t == term_years`, write off any remaining balance on surviving borrowers.
2. **Immediate vs. lifetime loss definitions (constant 2026 prices):**
   - **Total extra lifetime repayment vs. Baseline Scenario (AWE indexed increases):**
     $$\Delta L_{\text{vs AWE}} = R^{\text{real}}_{\text{Freeze+RPI}} - R^{\text{real}}_{\text{AWE Baseline}}$$
     Captures the combined cost of the `2027–30` freeze plus continuing to uprate by `RPI` rather than restoring original 2012 `AWE` uprating.
   - **Pure `2027–30` freeze lifetime penalty (vs. RPI indexed increases):**
     $$\Delta L_{\text{vs RPI}} = R^{\text{real}}_{\text{Freeze+RPI}} - R^{\text{real}}_{\text{RPI}}$$
   - **Exact additive mechanism decomposition of the pure freeze:**
     $$\underbrace{(R_{\text{Freeze+RPI}} - R_{\text{RPI}})}_{\text{Total pure freeze}} \equiv \underbrace{(R_{\text{Repay-Only Freeze}} - R_{\text{RPI}})}_{\text{Repayment-threshold freeze}} + \underbrace{(R_{\text{Freeze+RPI}} - R_{\text{Repay-Only Freeze}})}_{\text{Interest-taper freeze}}$$
   - **Cumulative 3-year cash hit (`2027–30`):** Sum of real repayment differences across `k = 1, 2, 3` (`2027–28` + `2028–29` + `2029–30`).
   - **Steady-state Year-4 post-baseline hit (`2030–31`):** Real repayment difference at `k = 4` (first year after the freeze ends).
   - **Newly dragged into repayment (`%`):** Weighted share of borrowers paying `> £0` under **Announced 2027–30 Freeze and RPI thereafter** while paying `£0` under **RPI indexed increases** (or **Baseline Scenario (AWE indexed increases)**), computed both at the `2029–30` freeze peak (`k = 3`) and across any freeze year (`2027–30`, `k = 1..3`).

#### Out of scope in this build

- Discounting borrower-level lifetime income losses by a personal rate of time preference (borrower income losses are reported in undiscounted constant 2026 prices, while public accounts use HM Treasury PES and ONS discount rates in Stage 4).
- Tax-benefit interactions with Universal Credit (Plan 2 PAYE repayments do not reduce UC net earnings, so working UC borrowers face combined marginal deductions).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/plan2_freeze.py :: _simulate_plan2_panel()` (L208–320) and `_newly_dragged_share_pct()` (L553–565).
- Directly cross-checked against `icr_core.simulate_icr_cohort()` in `tests/test_plan2_freeze.py` to `< 1e-8` across all `75,000` borrowers.
- An early draft omitted `active & alive` from the `just_cleared` condition, causing mortality write-offs to register as clearances in the subsequent year (`19.0` yrs in Deciles 1–2 despite `0.0%` full repayment). Patched in `v0.6.0` by gating `just_cleared` on `active & alive` and filtering `_clearance_stats()` explicitly on `(writeoff_flag < 0.5) & (~isnan(years_to_clear))`.

---

### Stage 4: Decile, subject, and public-accounts aggregation

#### Purpose

Aggregate borrower-level repayments and present values into headline cohort summaries, Deciles 1–10, all 14 subject groups, 10-year cash/threshold trajectories, and public-sector accounting metrics (`DfE FReM RAB` and `ONS D.99`).

#### Inputs

- `Plan2ScenarioPanelResult` objects from Stage 3 across all cohorts and arms.
- HM Treasury `PES (2025) 09` nominal discount vector (`2.45%` nominal) and borrower-specific ONS contractual discount matrices $\prod_{j=1}^{t} (1 + r_{i,j})^{-1}$.
- Annual entering cohort scale (`450,000` borrowers) for illustrative cohort RAB outlay (`£bn`).

#### Outputs

- `plan2_freeze_headline.csv` (`12` rows: 3 cohorts × 4 arms).
- `plan2_freeze_deciles.csv` (`30` rows: 3 cohorts × 10 deciles).
- `plan2_freeze_subjects_14.csv` (`14` rows: all 14 subjects, carrying both fresh 30-yr and mid-career `£45k` metrics).
- `plan2_freeze_yearly_cash_squeeze.csv` (`330` rows: 3 cohorts × 10 fiscal years `2026–27` to `2035–36` × 11 groups `ALL` and `D1–D10`).
- `plan2_freeze_summary_v0.6.0.json` (compact web-ready bundle containing all tables plus legacy parity check, Decile 10 sign-flip check, and IFS February 2026 calibration comparison).

#### Method

1. **Shared decile ranking:** Sum each borrower's constant-2026-price earnings over Years `1–30`, sort ascending, and assign weighted deciles `D1–D10` (`7,500` borrowers per decile). Use the exact same decile membership for both fresh 30-year and mid-career 22-year cohorts so cross-cohort comparisons follow identical individuals.
2. **Surviving-only clearance years:** Compute weighted median and weighted mean `years_to_clear` strictly over borrowers with `writeoff_flag < 0.5` and finite `years_to_clear`. Emit `NaN` in CSVs and `null` in JSON whenever zero borrowers in a decile clear in full.
3. **Public-accounts valuation:** Compute `DfE FReM RAB` via `_dfe_frem_rab_from_pes_pv()` (portfolio-level par cap at `2.45%` nominal PES) and `ONS D.99` via `_weighted_rab()` (discounted at each borrower's contractual Plan 2 interest path). Scale `cohort_dfe_rab_outlay_450k_bn = (mean_principal × 450,000 / 10^9) × dfe_rab`.
4. **Exact penny additivity in rounded tables:** Round `mean_real_repaid` for all four arms to `£0.01` before taking differences in decile and subject tables so the pure freeze total equals the sum of the repayment-threshold freeze channel plus the interest-taper freeze channel to floating-point tolerance (`< 1e-9`) even in exported CSVs.

#### Out of scope in this build

- Multi-cohort stock-level HMRC cash scoring across all ~6 million active historical Plan 2 accounts (illustrative `450k`-cohort RAB outlay shows per-cohort fiscal scale only).
- Consolidated PSNFL or HMT fiscal-rule headroom tables (these remain anchored to locked `Model v0.6.0` in `fiscal_reconciler.py`).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/plan2_freeze.py :: _clearance_stats()` (L534–550) and `run_plan2_freeze_analysis()` (L581–1085), exported by `scripts/run_plan2_freeze_analysis.py`.
- JSON export converts `NaN` clearance cells to `None` (`null`) via `_df_records_json_safe()` (L112–119) while keeping `json.dump(..., allow_nan=False)` enforced so no unintended `NaN` or `Infinity` can ever leak into JSON outputs.

---

## 4. Specification vs. current code (`v0.6.0`)

| Stage | Clean specification boundary | Current code location (`plan2_freeze.py`) | Hardcoded constants currently in Python (not YAML) |
|---|---|---|---|
| 1. Cohort definitions and starting balances | Load shared CRN panel and construct fresh 30-yr + mid-career 22-yr cohort views | `_generate_shared_plan2_panel()` (L323–403); mid-career slice in `run_plan2_freeze_analysis()` (L596–650) | `MIDCAREER_START_YEAR_1IDX = 9` (L65), `MIDCAREER_REMAINING_YEARS = 22` (L66), `MIDCAREER_BALANCES_GBP = (45_000.0, 52_000.0)` (L67), `spa_horizon_years = 58` (L330), `£5,000` principal floor (L360) |
| 2. Threshold and interest-taper schedules | Consistent annual uprating index builder and tapered Plan 2 interest schedule | `build_threshold_indices()` (L144–179); `_run_cohort_arms()` (L459–531) | `BASE_FISCAL_YEAR_START = 2026` (L63), `PLAN2_FREEZE_END_YEAR_1IDX = 4` (L64), `SCENARIO_ORDER` / `SCENARIO_LABELS` (L70–82) |
| 3. Cash-flow loop and loss accounting | Annual PAYE, mortality cancellation, surviving-only clearance, and decomposition | `_simulate_plan2_panel()` (L208–320); `verify_live_plan2_parity()` (L406–456); `_newly_dragged_share_pct()` (L553–565) | `£1e-6` balance/payment epsilon (L239, L263), `£1.00` write-off flag threshold (L279), `999` sentinel death year for zero-weight non-survivors in mid-career slice (L608) |
| 4. Decile, subject, and public-accounts aggregation | Decile/subject/yearly DataFrames, JSON export, and IFS calibration check | `_clearance_stats()` (L534–550); `run_plan2_freeze_analysis()` (L652–1085); `scripts/run_plan2_freeze_analysis.py` | `YEARLY_EXPORT_HORIZON = 10` (L68), `IFS_FEB_2026_BENCHMARKS` (`£8,000`, `£14,000`, `£210/yr` at L85–90), 2-decimal currency rounding |

### Why pragmatic build choices were made

- **Preserving internal `v0.6.0` JSON/CSV machine keys while updating display labels:** Human-readable `SCENARIO_LABELS` and all documentation use **Baseline Scenario (AWE indexed increases)**, **RPI indexed increases**, **Announced 2027–30 Freeze and RPI thereafter**, and **Repayment-Threshold Freeze Only (Diagnostic)**. Internal `v0.6.0` machine keys (`S3_awe_2010`, `S2_unfrozen_rpi`, `S1_enacted_freeze`, `D1_repay_freeze_only`) are preserved in the exported JSON/CSV schema so downstream web consumers in `project-delta` continue parsing cleanly until a coordinated `v0.7.0` schema release.
- **Uniform `£45k` and `£52k` mid-career balances instead of 11 historical Plan 2 cohorts:** Reconstructing individual starting balances across 2012–2022 entry cohorts would require historical earnings, RPI, and PMR-cap series outside `config/baselines_2026.yaml`. Running two clean representative balances (`£45,000` typical SLC balance and `£52,000` higher balance) on Career Years `9–30` captures immediate `2027–30` payslip hits on established earners cleanly without expanding the locked config schema.
- **Fixing Year-5 indexing consistently while keeping a separate parity helper:** Using `rpi_nom[k - 1]` across all four arms eliminates the accidental `-0.87%` Year-5 step present in `student_finance.py` (L1219) so that **RPI indexed increases** stays strictly flat at `£29,385` real and **Announced 2027–30 Freeze and RPI thereafter** vs. **RPI indexed increases** measures an uncontaminated 3-year freeze (`-8.49%`). Keeping `verify_live_plan2_parity()` with `legacy_student_finance_indexing=True` proves the standalone engine reproduces locked `Model v0.6.0` (`38.33%` DfE RAB / `52.80%` ONS `D.99`) identically without altering `student_finance.py`.
- **Reusing the locked 75,000-borrower CRN panel verbatim:** Generating the identical panel from `student_finance.py` guarantees zero Monte Carlo noise between arms and allows direct comparison between Plan 2 freeze results and the Plan 5 / SPTSA reforms documented in [he_student_loans.md](he_student_loans.md).

---

## 5. Data sources

| Dataset or Publication | Publisher | Vintage | Used in stage(s) | Notes and caveats |
|---|---|---|---|---|
| Statutory Student Loan Repayment Regulations (`SI 2009/470`, `SI 2012/1309`, `SI 2018/284`, `SI 2022/301`, `SI 2022/1335`, `SI 2026/1175`) | UK Parliament / DfE / SLC | 2009 to November 2026 | 1, 2, 3 | Establishes the cross-party statutory threshold history and confirms the FY `2026–27` base (`£29,385` / `£52,885`), 3-year nominal freeze (`2027–28` to `2029–30`), `9%` rate, `30`-year write-off, and `6.00%` nominal interest cap. |
| ONS Average Weekly Earnings (`EARN01`: Whole Economy Regular Pay, Great Britain, seasonally adjusted, Jan–Mar 3-month average YoY growth **`KAI9`**; level **`KAI7`**) and Retail Prices Index (`RPI` March-on-March **`CZBH`**, Feb 2030 `CPIH` alignment) | Office for National Statistics (ONS) | 2018–2026 (2030 reform) | 1, 2 | Defines the statutory earnings uprating measure enacted in `SI 2018/284` (**Baseline Scenario (AWE indexed increases)**), the 2022 `RPI CZBH` uprating basis (**RPI indexed increases**), and the scheduled February 2030 alignment of `RPI` with `CPIH`. |
| `PES (2025) 09` Financial Instruments Discount Rates and `FReM 2025–26` Ch. 8 | HM Treasury | Effective 31 March 2026 | 2, 4 | Supplies `2.45%` nominal financial-instrument discount rate and indicative nominal RPI schedule (`3.00%` to Feb 2030, `2.10%` from Feb 2030). |
| Economic and Fiscal Outlook | OBR | October 2026 | 1, 2 | Supplies long-run real Average Weekly Earnings growth (`+1.20%`/year) governing career earnings growth and **Baseline Scenario (AWE indexed increases)** threshold uprating. |
| Graduate Labour Market Outcomes (LEO), UCAS Acceptances, HESA `SB273`, ONS Life Tables | DfE / UCAS / HESA / ONS | 2023–24 to 2026 | 1, 3, 4 | Inherited verbatim via `student_finance.py` (see Section 5 of [he_student_loans.md](he_student_loans.md) for full provenance and caveats). |
| Plan 2 Student Loan Threshold Freeze Analysis | Institute for Fiscal Studies (IFS) | February 2026 | 4 (Benchmarking only) | External calibration reference points: `~£8,000` cohort mean lifetime penalty vs. AWE, `~£14,000` peak in Deciles 3–4, and `~£210`/year cash hit by `2029–30` for earners above threshold. |
| Student Loan Threshold Freeze and Repayment Terms Inquiry | House of Commons Treasury Committee | July 2026 | 4 (Context only) | Parliamentary scrutiny context on freezing Plan 2 thresholds alongside high nominal RPI interest accrual and post-2021 cumulative fiscal drag. |

---

## 6. Key assumptions and sensitivities

| Assumption | Stage | Approximate effect | Basis (`[A]`–`[E]`) | Notes and when to revisit |
|---|---|---|---|---|
| Constant `3.00%` nominal RPI through Feb 2030 and `2.10%` thereafter | 2, 3, 4 | High: each `+1.0pp`/yr of higher realised `2027–30` RPI deepens the permanent real threshold cut by `~2.7pp` (`~£800` lower threshold, `+£72`/yr permanent extra PAYE for above-threshold earners) | `[B]` | Mirrors `PES (2025) 09` indicative RPI. Revisit after each OBR forecast and after February 2030 RPI–CPIH alignment. |
| Long-run real AWE growth (`+1.20%`/yr) governing **Baseline Scenario (AWE indexed increases)** | 1, 2 | High on extra lifetime repayments vs. **Baseline Scenario (AWE indexed increases)** (`+£9,019` fresh mean): raising or lowering real AWE shifts the 30-year threshold gap between `RPI` and `AWE` substantially | `[B]` | Does not affect the pure freeze gap vs. **RPI indexed increases** (`+£2,557`) directly except via earnings level. Revisit if OBR revises productivity growth or ONS `KAI9` regular-pay growth diverges from whole-economy total pay. |
| Permanent `28.5%` low-attachment regime and `82%` permanent earnings variance (inherited from Sub-model 2) | 1, 4 | High on decile profile: clusters intermittent earners in `D1–D3`, shifts peak lifetime loss from `D3–D4` (IFS) to `D6–D8` (`D7 = £19,394`), and gives `D3` a slightly higher Year 2–4 cash hit (`£41`) than `D4` (`£9`) | `[C]` | Documented structural property of `Model v0.6.0` (see Section 7 of [he_student_loans.md](he_student_loans.md)). Revisit when Markov employment mobility is added in `v0.7.0`. |
| Annual discrete PAYE collection step vs. monthly HMRC collection | 3 | Moderate on early-career newly dragged-in shares: smooths out within-year bonus or overtime spikes that trigger monthly PAYE deductions | `[C]` | Lifetime totals for steady earners are close; early-career participation counts are slightly lower than monthly SLC outturns. |
| Uniform `£45k` and `£52k` mid-career starting balances vs. true historical balance dispersion | 1, 4 | Low on `2027–30` cash squeeze (`£236.07` vs. `£236.25` across `£45k`/`£52k`); moderate on `D9–D10` full-repayment shares (`69.6%` vs. `33.5%` in `D9`) and `D10` interest-compounding savings | `[D]` | Immediate payslip hits depend almost entirely on earnings above `£29,385`, not balance size, until high earners approach clearance. |
| Statutory `6.00%` nominal Plan 2 interest cap | 2, 3 | Zero in central path (max `RPI + 3%` = `6.00%` in Years 1–4 and `5.10%` in Years 5+); would bind if realised RPI exceeded `3.00%` during `2027–30` | `[A]` | Revisit if realised RPI rises above `3.00%` during the freeze window. |

---

## 7. Checks, loss of income results, and external benchmarking

### Automated checks (`tests/test_plan2_freeze.py`)

All six test suites in `tests/test_plan2_freeze.py` run alongside the existing 73 repository tests (`79/79` passing):

- **Exact legacy `live_plan2` parity:** Running `_simulate_plan2_panel()` with `legacy_student_finance_indexing=True` reproduces locked `Model v0.6.0` `live_plan2` identically (`£52,000` mean principal, `38.33%` DfE FReM RAB, `52.80%` ONS `D.99`, `+14.47pp` gap, `19.3%` full repayment, `£8.97bn` cohort RAB) and matches `icr_core.simulate_icr_cohort()` across all `75,000` borrowers to `< 1e-8`.
- **Numerical hygiene:** Zero `NaN` or infinite floats across all monetary, percentage, threshold, and cash-flow columns in all four exported CSVs and `plan2_freeze_summary_v0.6.0.json`; `NaN` in CSV / `null` in JSON appears strictly in clearance-year fields where zero borrowers repay in full.
- **Exact mechanism additivity:** The total pure freeze effect (`Announced 2027–30 Freeze and RPI thereafter` minus `RPI indexed increases`) equals the repayment-threshold freeze effect plus the interest-taper freeze effect to `< 1e-9` across all 30 decile rows (`3` cohorts × `10` deciles) and all 14 subject groups.
- **Directional and threshold invariants:** Mean real lifetime repayments rank strictly `Announced 2027–30 Freeze and RPI thereafter > RPI indexed increases > Baseline Scenario (AWE indexed increases)` and DfE RAB ranks inversely across all three cohorts; strictly positive lifetime penalties in `D3–D6`; strictly rising real threshold under **Baseline Scenario (AWE indexed increases)**; strictly flat `£29,385.00` real threshold under **RPI indexed increases**; exact `-8.49%` real drop (`£29,385 → £26,891`) then flat real path under **Announced 2027–30 Freeze and RPI thereafter**; `£0.00` base-year (`2026–27`) difference.
- **Surviving-only clearance-year regression check:** Verifies on both synthetic dying borrowers and all 30 production decile rows that mortality-cancelled borrowers never receive a clearance year and that every `0.0%` full-repayment slice outputs `NaN` (CSV) and `null` (JSON).

### Table 7A — Real threshold erosion and statutory annual payslip hit (`2026–27` to `2035–36`)

*Basis:* Constant 2026 prices (GBP). Statutory annual extra PAYE shows the exact payslip hit under **Announced 2027–30 Freeze and RPI thereafter** for any Plan 2 borrower earning above the unfrozen threshold throughout the year (`9% × [comparison threshold − frozen threshold]`). Cohort-average hits (`Fresh 30-Yr ALL`) are lower because they include zero-earners and borrowers below threshold.

| Fiscal Year | Price Index | Baseline (AWE) Lower Real (£) | RPI Indexed Lower Real (£) | Freeze + RPI Lower Real (£) | Baseline (AWE) Upper Real (£) | Freeze + RPI Upper Real (£) | Statutory Extra PAYE vs. Baseline AWE (£/yr) | Statutory Extra PAYE vs. RPI Indexed (£/yr) | Fresh Cohort Mean Hit vs. Baseline AWE (£/yr) | Fresh Cohort Mean Hit vs. RPI Indexed (£/yr) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026–27 | 1.0000 | 29,385 | 29,385 | 29,385 | 52,885 | 52,885 | 0 | 0 | 0 | 0 |
| 2027–28 | 1.0300 | 29,738 | 29,385 | 28,529 | 53,520 | 51,345 | +109 | +77 | +29 | +21 |
| 2028–29 | 1.0609 | 30,094 | 29,385 | 27,698 | 54,162 | 49,849 | +216 | +152 | +69 | +50 |
| 2029–30 | 1.0927 | 30,456 | 29,385 | 26,891 | 54,812 | 48,397 | +321 | +224 | +121 | +87 |
| **3-Yr Freeze Total (2027–30)** | — | — | — | — | — | — | **+645** | **+453** | **+219** | **+158** |
| 2030–31 | 1.1255 | 30,821 | 29,385 | 26,891 | 55,470 | 48,397 | +354 | +224 | +149 | +98 |
| 2031–32 | 1.1491 | 31,191 | 29,385 | 26,891 | 56,135 | 48,397 | +387 | +224 | +174 | +105 |
| 2032–33 | 1.1733 | 31,565 | 29,385 | 26,891 | 56,809 | 48,397 | +421 | +224 | +197 | +110 |
| 2033–34 | 1.1979 | 31,944 | 29,385 | 26,891 | 57,491 | 48,397 | +455 | +224 | +221 | +115 |
| 2034–35 | 1.2231 | 32,327 | 29,385 | 26,891 | 58,180 | 48,397 | +489 | +224 | +246 | +119 |
| 2035–36 | 1.2488 | 32,715 | 29,385 | 26,891 | 58,879 | 48,397 | +524 | +224 | +269 | +121 |

### Table 7B — Headline cohort impact (`fresh_30yr`, `midcareer_22yr_45k`, `midcareer_22yr_52k`)

*Basis:* Constant 2026 prices (GBP), weighted across the `75,000`-borrower panel; `450k` Cohort DfE RAB Outlay scales mean starting debt by `450,000` borrowers. **Baseline Scenario (AWE indexed increases)** is listed first as the policy baseline; positive differences show extra borrower repayments relative to each comparison scenario.

| Cohort | Scenario | Mean Real Repaid (£) | Extra vs. Baseline AWE (£) | Extra vs. RPI Indexed (£) | 3-Yr Hit 2027–30 vs. Baseline AWE (£) | 3-Yr Hit 2027–30 vs. RPI Indexed (£) | Full Repay (%) | DfE RAB (%) | ONS D.99 (%) | 450k Cohort RAB (£bn) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Fresh 30-yr (£52k mean) | Baseline Scenario (AWE indexed increases) | 24,361 | 0 | -6,462 | 0 | -61 | 13.3 | 55.26 | 64.61 | 12.93 |
| Fresh 30-yr (£52k mean) | RPI indexed increases | 30,823 | +6,462 | 0 | +61 | 0 | 17.4 | 43.50 | 56.10 | 10.18 |
| Fresh 30-yr (£52k mean) | Announced 2027–30 Freeze and RPI thereafter | 33,380 | +9,019 | +2,557 | +219 | +158 | 19.1 | 38.76 | 53.08 | 9.07 |
| Fresh 30-yr (£52k mean) | Repayment-Threshold Freeze Only (Diagnostic) | 33,083 | +8,722 | +2,260 | +219 | +158 | 20.2 | 39.29 | 51.99 | 9.19 |
| Mid-career 22-yr (£45k) | Baseline Scenario (AWE indexed increases) | 19,654 | 0 | -3,383 | 0 | -95 | 13.2 | 57.54 | 65.24 | 11.65 |
| Mid-career 22-yr (£45k) | RPI indexed increases | 23,037 | +3,383 | 0 | +95 | 0 | 15.6 | 50.29 | 59.71 | 10.18 |
| Mid-career 22-yr (£45k) | Announced 2027–30 Freeze and RPI thereafter | 24,961 | +5,308 | +1,924 | +331 | +236 | 17.2 | 46.12 | 56.69 | 9.34 |
| Mid-career 22-yr (£45k) | Repayment-Threshold Freeze Only (Diagnostic) | 24,914 | +5,261 | +1,877 | +331 | +236 | 17.5 | 46.22 | 55.95 | 9.36 |
| Mid-career 22-yr (£52k) | Baseline Scenario (AWE indexed increases) | 20,940 | 0 | -3,631 | 0 | -95 | 10.2 | 60.88 | 68.36 | 14.25 |
| Mid-career 22-yr (£52k) | RPI indexed increases | 24,571 | +3,631 | 0 | +95 | 0 | 12.1 | 54.15 | 63.28 | 12.67 |
| Mid-career 22-yr (£52k) | Announced 2027–30 Freeze and RPI thereafter | 26,651 | +5,710 | +2,080 | +331 | +236 | 13.4 | 50.25 | 60.48 | 11.76 |
| Mid-career 22-yr (£52k) | Repayment-Threshold Freeze Only (Diagnostic) | 26,628 | +5,688 | +2,057 | +331 | +236 | 13.5 | 50.29 | 59.80 | 11.77 |

*Public-accounts takeaway:* On a 450,000-borrower fresh cohort, moving from **Baseline Scenario (AWE indexed increases)** to **Announced 2027–30 Freeze and RPI thereafter** cuts DfE FReM RAB by `-16.50pp` (`-£3.86bn` per cohort) and ONS `D.99` by `-11.53pp`. Isolating the pure `2027–30` freeze against **RPI indexed increases** accounts for `-4.74pp` of that DfE RAB reduction (`-£1.11bn` per cohort) and `-3.02pp` on ONS `D.99`.

### Table 7C — Cross-decile income loss (`D1–D10`, Fresh 30-Yr Cohort)

*Basis:* Borrowers ranked into 10 equal-weight deciles by 30-year constant-2026-price lifetime earnings. Clearance years are computed strictly over surviving full repayers under **Announced 2027–30 Freeze and RPI thereafter**; `—` denotes zero full repayers (`NaN` in CSV, `null` in JSON). Small-sample caveat: in `D3–D6`, fewer than `1%` of borrowers clear in full (`0.01%–0.63%`), so clearance-year means reflect a handful of outlier paths rather than typical decile experience.

| Decile | Mean 30-Yr Earnings (£) | Baseline (AWE) Repaid (£) | RPI Indexed Repaid (£) | Freeze + RPI Repaid (£) | Extra vs. Baseline AWE (£ and % Earn) | Extra vs. RPI Indexed (£ and % Earn) | Pure Freeze: Repay Channel (£) | Pure Freeze: Interest Channel (£) | 3-Yr Hit 2027–30 vs. RPI (£) | Newly Dragged 2029–30 vs. RPI (%) | Full Repay Freeze + RPI (%) | Mean Clear Yrs Freeze + RPI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| D1 | 58,793 | 691 | 1,138 | 1,352 | +662 (1.13%) | +214 (0.36%) | +214 | 0 | +7 | 0.5 | 0.0 | — |
| D2 | 171,656 | 3,263 | 4,819 | 5,489 | +2,225 (1.30%) | +670 (0.39%) | +670 | 0 | +22 | 1.2 | 0.0 | — |
| D3 | 376,862 | 8,440 | 10,703 | 11,677 | +3,237 (0.86%) | +974 (0.26%) | +974 | 0 | +41 | 1.4 | 0.01 | 29.0 |
| D4 | 691,949 | 2,992 | 6,752 | 8,997 | +6,005 (0.87%) | +2,245 (0.32%) | +2,245 | 0 | +9 | 0.9 | 0.3 | 26.5 |
| D5 | 894,659 | 4,882 | 14,127 | 18,223 | +13,341 (1.49%) | +4,096 (0.46%) | +4,096 | 0 | +29 | 7.9 | 0.6 | 26.2 |
| D6 | 1,069,481 | 12,646 | 25,227 | 30,270 | +17,623 (1.65%) | +5,043 (0.47%) | +5,041 | +2 | +102 | 17.3 | 0.5 | 26.0 |
| D7 | 1,253,748 | 25,197 | 39,133 | 44,591 | +19,394 (1.55%) | +5,458 (0.44%) | +5,386 | +72 | +211 | 17.5 | 2.5 | 28.1 |
| D8 | 1,480,298 | 42,933 | 56,381 | 61,256 | +18,323 (1.24%) | +4,874 (0.33%) | +4,201 | +674 | +321 | 9.9 | 22.0 | 27.6 |
| D9 | 1,814,163 | 65,372 | 72,368 | 74,399 | +9,026 (0.50%) | +2,031 (0.11%) | +522 | +1,509 | +399 | 3.2 | 70.6 | 25.2 |
| D10 | 2,731,026 | 77,195 | 77,585 | 77,544 | +349 (0.01%) | -41 (-0.00%) | -754 | +713 | +437 | 0.3 | 94.9 | 18.9 |

*Mechanism insight across deciles:* In `D1–D6`, borrowers almost never clear their balance before Year 30, so nearly `100%` of the pure freeze cost comes from freezing the `£29,385` repayment threshold—extra interest accrued from freezing the interest taper is simply written off at Year 30. In `D9` (`70.6%` full repayment), the pattern reverses: freezing the interest-taper thresholds (`+£1,509`) accounts for `74%` of `D9`'s total `+£2,031` pure freeze penalty. In `D10` (`94.9%` full repayment), faster early principal amortisation from the lower repayment threshold (`-£754`) trims `RPI + 3%` interest compounding by more than the interest-taper freeze adds (`+£713`), producing a small net lifetime saving (`-£41`) relative to **RPI indexed increases**.

### Table 7D — Cross-decile income loss (`D1–D10`, Mid-Career 22-Yr `£45k` Cohort)

*Basis:* Same `D1–D10` borrower membership as Table 7C, entering FY `2026–27` at Career Year 9 (`22` years remaining, `£45,000` starting balance). Note the ~50% heavier immediate `2027–30` cash squeeze (`£236` cohort average vs. **RPI indexed increases** and `£331` vs. **Baseline Scenario (AWE indexed increases)**, compared with `£158` and `£219` fresh; `£328–£441` vs. RPI across `D6–D10`) because established earners sit above `£29,385` from day one. In `D5`, `19.4%` of borrowers are newly dragged into repayment in `2029–30` alone (`31.9%` in at least one year during `2027–30` vs. **RPI indexed increases**; `40.8%` vs. **Baseline Scenario (AWE indexed increases)**). In `D10` (`99.5%` full clearance, clearing in `12.8` yrs under **Announced 2027–30 Freeze and RPI thereafter** vs. `13.8` yrs under **Baseline Scenario (AWE indexed increases)**), faster amortisation produces an unambiguous negative net lifetime impact against both comparison arms (`-£366` vs. **RPI indexed increases** and `-£709` vs. **Baseline Scenario (AWE indexed increases)**).

| Decile | Baseline (AWE) Repaid (£) | RPI Indexed Repaid (£) | Freeze + RPI Repaid (£) | Extra vs. Baseline AWE (£ and % Earn) | Extra vs. RPI Indexed (£ and % Earn) | Pure Freeze: Repay Channel (£) | Pure Freeze: Interest Channel (£) | 3-Yr Hit 2027–30 vs. RPI (£) | Newly Dragged 2029–30 vs. RPI (%) | Newly Dragged Any 2027–30 vs. RPI (%) | Full Repay Freeze + RPI (%) | Mean Clear Yrs Freeze + RPI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| D1 | 538 | 757 | 905 | +367 (0.62%) | +148 (0.25%) | +148 | 0 | +11 | 0.4 | 1.0 | 0.0 | — |
| D2 | 2,637 | 3,433 | 3,925 | +1,288 (0.75%) | +492 (0.29%) | +492 | 0 | +41 | 1.4 | 2.7 | 0.0 | — |
| D3 | 6,873 | 8,036 | 8,732 | +1,860 (0.49%) | +697 (0.18%) | +697 | 0 | +61 | 0.6 | 1.4 | 0.0 | — |
| D4 | 2,483 | 4,220 | 5,720 | +3,237 (0.47%) | +1,500 (0.22%) | +1,500 | 0 | +37 | 7.1 | 10.2 | 0.1 | 19.6 |
| D5 | 4,270 | 9,039 | 12,190 | +7,920 (0.89%) | +3,152 (0.35%) | +3,152 | 0 | +167 | 19.4 | 31.9 | 0.3 | 19.6 |
| D6 | 10,927 | 17,553 | 21,474 | +10,546 (0.99%) | +3,920 (0.37%) | +3,920 | 0 | +328 | 13.8 | 26.4 | 0.4 | 18.4 |
| D7 | 21,267 | 28,578 | 32,755 | +11,488 (0.92%) | +4,177 (0.33%) | +4,177 | 0 | +407 | 3.9 | 9.2 | 0.2 | 16.6 |
| D8 | 35,538 | 43,058 | 47,300 | +11,763 (0.79%) | +4,242 (0.29%) | +4,226 | +17 | +430 | 0.3 | 1.3 | 1.5 | 21.3 |
| D9 | 55,102 | 59,134 | 60,417 | +5,315 (0.29%) | +1,283 (0.07%) | +882 | +402 | +437 | 0.0 | 0.1 | 69.6 | 19.6 |
| D10 | 56,931 | 56,588 | 56,222 | -709 (-0.03%) | -366 (-0.01%) | -420 | +53 | +441 | 0.0 | 0.0 | 99.5 | 12.8 |

### Table 7E — By-subject income loss across all 14 subject groups

*Basis:* Sorted descending by fresh 30-year extra lifetime repayment under **Announced 2027–30 Freeze and RPI thereafter** relative to **Baseline Scenario (AWE indexed increases)** (constant 2026 GBP). Nursing and Midwifery suffers the single largest permanent lifetime penalty against both comparison arms (`+£11,807` vs. **Baseline Scenario (AWE indexed increases)**; `+£3,525` pure freeze vs. **RPI indexed increases**) because compressed NHS Agenda for Change salaries sit steadily above `£29,385` for 30 years without clearing the `£50k` loan balance. Standalone Economics suffers the smallest lifetime penalty (`+£3,748` / `+£1,009`) because `57.3%` of Economics graduates clear their loan in full, offsetting higher early payments with lower compounded interest.

| Subject Group | Mean Plan 2 Debt (£) | Fresh Extra vs. Baseline AWE (£) | Fresh Extra vs. RPI Indexed (£) | Fresh Pure Freeze: Repay Channel (£) | Fresh Pure Freeze: Interest Channel (£) | Fresh 3-Yr Hit vs. RPI (£) | Fresh Full Repay Freeze + RPI (%) | Mid-Career £45k Extra vs. Baseline AWE (£) | Mid-Career £45k Extra vs. RPI Indexed (£) | Mid-Career £45k 3-Yr Hit vs. RPI (£) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 11. Nursing and Midwifery | 50,092 | +11,807 | +3,525 | +3,368 | +158 | +224 | 9.4 | +7,111 | +2,701 | +253 |
| 1. Medicine and Dentistry | 83,399 | +10,573 | +2,764 | +2,589 | +175 | +323 | 25.8 | +2,470 | +692 | +338 |
| 8. Social Sciences and Psychology | 50,044 | +10,462 | +3,058 | +2,888 | +170 | +115 | 7.5 | +6,301 | +2,367 | +205 |
| 12. Allied Health Professions (ex-Nursing) | 49,956 | +10,190 | +2,924 | +2,672 | +252 | +185 | 15.7 | +6,240 | +2,290 | +248 |
| 9. Humanities, History and Languages | 51,739 | +10,024 | +2,813 | +2,543 | +270 | +122 | 13.4 | +6,095 | +2,213 | +227 |
| 4A. Sciences and Biosciences — 3-Yr BSc | 49,986 | +9,568 | +2,616 | +2,162 | +453 | +156 | 23.4 | +5,964 | +2,105 | +263 |
| 2B. Engineering and Tech — 4-Yr MEng | 66,374 | +8,882 | +2,385 | +1,936 | +449 | +272 | 33.7 | +3,726 | +1,194 | +327 |
| 2A. Engineering and Tech — 3-Yr BEng/BSc | 49,955 | +8,372 | +2,204 | +1,673 | +531 | +226 | 34.6 | +5,262 | +1,785 | +300 |
| 4B. Phys., Math and Nat. Sci. — 4-Yr Int. Master's | 66,856 | +8,361 | +2,271 | +1,789 | +482 | +251 | 35.7 | +3,708 | +1,215 | +323 |
| 10. Creative Arts, Design and Perf. Arts | 50,020 | +8,095 | +2,479 | +2,388 | +91 | +72 | 4.0 | +4,787 | +1,861 | +140 |
| 6. Business and Management | 50,064 | +8,047 | +2,234 | +1,897 | +336 | +155 | 22.9 | +4,983 | +1,775 | +232 |
| 3. Computing | 51,778 | +7,317 | +2,025 | +1,690 | +335 | +186 | 28.5 | +4,330 | +1,534 | +248 |
| 7. Law | 50,049 | +7,140 | +1,959 | +1,474 | +486 | +142 | 30.7 | +4,313 | +1,512 | +243 |
| 5. Economics (Standalone) | 50,245 | +3,748 | +1,009 | +479 | +530 | +230 | 57.3 | +2,204 | +716 | +299 |

### External benchmarking against IFS February 2026 and fit assessment

| Calibration Metric | DELTA `plan2_freeze.py` (`Model v0.6.0`) | IFS February 2026 Benchmark | Comparison Note |
|---|---:|---:|---|
| Cohort mean extra lifetime repaid vs. **Baseline Scenario (AWE indexed increases)** | +£9,019 (fresh 30-yr) | ~£8,000 | Within ~13%; slightly higher in DELTA due to `3.00%` pre-2030 RPI and `£52,000` starting mean debt |
| Peak decile extra lifetime repaid vs. **Baseline Scenario (AWE indexed increases)** | +£19,394 (`D7`; `D3–D4` mean +£4,621; `D5` +£13,341) | ~£14,000 (`D3–D4`) | Decile rank shift caused by DELTA's `28.5%` low-attachment pool clustering in `D1–D3` (see below) |
| FY `2029–30` annual cash hit (earners above threshold) | +£224/yr (vs. **RPI indexed increases**) \| +£321/yr (vs. **Baseline Scenario (AWE indexed increases)**) | ~£210/yr | Tracks IFS within `£14`/yr on the pure RPI freeze basis |
| Top-decile (`D10`) interest-compounding sign flip | -£41 (vs. **RPI indexed increases**, fresh); -£366 / -£709 (vs. **RPI indexed increases** / **Baseline Scenario (AWE indexed increases)**, mid-career £45k) | Negative under AWE for fast full-repayers | Mechanism reproduced cleanly; fresh 30-yr `D10` vs. **Baseline Scenario (AWE indexed increases)** stays slightly positive (`+£349`) because `£83k` Medicine debt inside `D10` delays full clearance |

#### Fit assessment and like-for-like caveats

- **Macro scale and statutory payslip hit align closely:** Both the cohort mean lifetime burden against **Baseline Scenario (AWE indexed increases)** (`+£9,019` vs. IFS `~£8,000`) and the peak-freeze annual payslip deduction for above-threshold earners (`+£224`/yr vs. IFS `~£210`/yr) sit within expected tolerances given slightly different RPI assumptions (`3.00%` PES path vs. OBR spot RPI) and starting debt levels.
- **Why the lifetime peak sits in `D6–D8` (`D7 = £19,394`) rather than `D3–D4`:** As documented in Section 7 of [he_student_loans.md](he_student_loans.md), `student_finance.py`'s unified borrower panel assigns `28.5%` of borrowers to a permanent low-attachment regime (`~13.2%` annual employment probability), which concentrates intermittent earners in `D1–D3` (mean 30-year earnings `£59k–£377k`). Sustained middle earners averaging `£30k–£42k`/year therefore occupy `D5–D7` (`£895k–£1,254k` over 30 years), directly matching the income band that sits in `D3–D4` under IFS's higher-mobility longitudinal earnings model.
- **Why `D3` shows a slightly larger `2027–30` cash hit (`£41`) than `D4` (`£9`):** Low-attachment borrowers in `D3` work infrequently across 30 years, but in the isolated years they do work, their positive pay draws can exceed `£29,385`. By contrast, `D4` (`£692k` over 30 years, `~£23k`/yr average) consists mainly of continuously employed lower-paid graduates whose Year 2–4 salaries sit below `£26,891` initially before rising across the threshold later in mid-career (driving `D4`'s much larger permanent lifetime hit of `+£2,245` vs. `D3`'s `+£974` against **RPI indexed increases**).
- **Mid-career sensitivity vs. fresh cohort:** Fresh Year-1 graduates earn less than established earners during `2027–30`, so the fresh 30-year cohort understates the immediate payslip impact (`+£158` 3-year average vs. **RPI indexed increases**; `+£219` vs. **Baseline Scenario (AWE indexed increases)**) relative to existing Plan 2 borrowers (`+£236` vs. RPI and `+£331` vs. AWE in `midcareer_22yr_45k`, reaching `+£328–£441` vs. RPI across `D6–D10`). Conversely, the 22-year mid-career cohort faces a shorter remaining write-off clock, reducing total remaining lifetime losses (`+£1,924` vs. `+£2,557` pure freeze) relative to a fresh 30-year exposure.

---

## 8. Known gaps and where to pick this up

This standalone module is frozen at `Model v0.6.0` parity with zero modifications to locked core files. Next steps are grouped into code hygiene and modelling extensions:

### Code organisation (`v0.7.0`)

- **Coordinated `v0.7.0` JSON/CSV key cleanup:** Rename internal schema keys (`S3_awe_2010`, `S2_unfrozen_rpi`, `S1_enacted_freeze`, `D1_repay_freeze_only`) in lockstep with `project-delta` once `v0.7.0` opens so internal keys mirror the plain-English scenario names everywhere.
- **Externalise module constants into YAML:** Move `MIDCAREER_START_YEAR_1IDX`, `MIDCAREER_REMAINING_YEARS`, `MIDCAREER_BALANCES_GBP`, `YEARLY_EXPORT_HORIZON`, and `IFS_FEB_2026_BENCHMARKS` into a dedicated `plan2_freeze` block in `config/policy_scenarios.yaml` once `v0.6.0` config freeze lifts.
- **Unify the Plan 2 Year-5 indexing step with `student_finance.py`:** Align `student_finance.py` (L1219) and `ready_reckoner.py` (L302) to use `rpi_nom[k - 1]` consistently at `k = 4`, retiring the `legacy_student_finance_indexing` parity flag once locked `v0.7.0` tables are regenerated.
- **Unify the cash-flow loop with `icr_core.py`:** Add an optional `return_cashflow_matrix=True` flag and `active & alive` clearance-year guard directly to `icr_core.simulate_icr_cohort()` (where the same mortality-clearance edge case should be audited in `v0.7.0`) so `plan2_freeze.py` does not maintain a parallel loop.

### Modelling additions (`v0.7.0`+)

- **Historical multi-cohort stock reconstruction (`2012–2022` entrants):** Add an optional multi-cohort stock mode calibrated to SLC's `2026` live Plan 2 balance-by-cohort tables (`slcsp012026.xlsx`) to estimate aggregate annual Exchequer cash receipts across all ~6 million active Plan 2 borrowers rather than a single `450k` cohort slice.
- **Higher-RPI sensitivity toggle (`2027–30` inflation stress):** Add a command-line or config sensitivity running `4.0%` and `5.0%` `2027–30` RPI paths alongside the `3.00%` `PES (2025) 09` baseline to quantify fiscal-drag sensitivity and `6.00%` nominal interest-cap binding.
- **Markov employment mobility (inherited from `he_student_loans.md` `v0.7.0`):** Replacing the permanent `28.5%` low-attachment regime with Markov transitions will smooth the `D3/D4` cash-hit inversion and shift the lifetime loss peak closer to `D4–D6`.
- **Cross-pillar effective marginal tax rate (EMTR) linkage:** Combine the Plan 2 `9%` threshold drag with Pillar 1 Universal Credit tapers (`55%`) and Pillar 3 Mortgage Protection ICR stacking (`11%` combined cap) for working graduates earning `£26,891–£35,000`.
