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

### Summary of the statutory change

Under enacted Plan 2 regulations effective from `6 April 2027`, both the lower repayment threshold (`£29,385`) and the upper interest-taper threshold (`£52,885`) remain nominally flat across financial years `2027–28`, `2028–29`, and `2029–30`—four consecutive tax years at `£29,385` including the `2026–27` base year. When inflation uprating resumes on `6 April 2030`, thresholds rise by nominal RPI from the frozen nominal base without catch-up. At the model's `3.00%`/year pre-2030 RPI assumption, three years of nominal freeze reduce the real repayment threshold permanently by `-8.49%` (from `£29,385` to `£26,891` in constant 2026 prices) and the real upper interest threshold permanently from `£52,885` to `£48,397` from `2030–31` onward. This enacted freeze sits on top of earlier Plan 2 threshold freezes (`2021–25` at `£27,295`), and this module evaluates the policy strictly forward from the enacted `2026–27` `£29,385` starting point.

### Out of scope in the current build

- Retrospective losses accumulated from earlier Plan 2 threshold freezes prior to FY `2026–27` (`2021–25` at `£27,295`).
- Monthly HMRC PAYE intra-year earnings volatility, bonus spikes, mid-year threshold changes, and Student Loans Company (SLC) refund timing lags.
- Macroeconomic recessions, business cycles, or time-varying inflation paths beyond the two-step `PES (2025) 09` RPI schedule (`3.00%` to February 2030, `2.10%` thereafter).
- Overseas borrower repayment thresholds, country-band adjustments, and cross-border collection compliance.
- Voluntary early repayments ahead of statutory PAYE deductions and behavioural labour-supply responses to higher effective marginal tax rates.
- Individual borrower-specific historical debt-accrual paths reconstructed across all 11 historical Plan 2 entry cohorts (`2012–2022`).

---

## 2. How the stages connect

`plan2_freeze.py` reuses the exact deterministic `75,000`-borrower earnings, survival, and starting-debt panel from Sub-models 1 and 2 of [he_student_loans.md](he_student_loans.md) (generated with identical random seeds `rng_seed + 302` and `rng_seed + 399`). It applies four parallel Plan 2 threshold schedules (`S1_enacted_freeze`, `S2_unfrozen_rpi`, `S3_awe_2010`, and `D1_repay_freeze_only`) across three cohort definitions (`fresh_30yr`, `midcareer_22yr_45k`, and `midcareer_22yr_52k`), steps each borrower through an annual PAYE and interest-accrual loop, and aggregates immediate cash hits, permanent lifetime repayment differences, and public-account valuations (`DfE FReM RAB` and `ONS D.99`).

```mermaid
flowchart LR
    P0["Locked v0.6.0 CRN panel (75,000 borrowers)"] --> S1["1. Cohorts and starting balances"]
    S1 --> S2["2. Threshold and interest-taper schedules"]
    S2 --> S3["3. Annual cash-flow loop and loss accounting"]
    S3 --> S4["4. Decile, subject, and public-accounts tables"]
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
- Post-2023 Plan 5 borrowers (Plan 5 is unaffected by the Plan 2 threshold freeze and is modelled in `he_student_loans.md`).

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
  - Real Average Weekly Earnings growth: `+1.20%`/year (`real_awe_growth = 0.012`).

#### Outputs

- Nominal threshold vectors (`repay_lower_nom`, `int_lower_nom`, `int_upper_nom`, length `H`) and constant-2026-price equivalents (`repay_lower_real`, `int_upper_real`) for each of the four arms:
  - `S1_enacted_freeze`
  - `S2_unfrozen_rpi`
  - `S3_awe_2010`
  - `D1_repay_freeze_only`
- Borrower-by-year nominal interest rate matrix (`N × H`).

#### Method

1. **Price index and step inflation:** Set `price_idx[0] = 1.000` (FY `2026–27`) and compound `price_idx[k] = price_idx[k - 1] × (1 + rpi_nom[k - 1])` for `k >= 1`. The step inflation rate moving from year `k - 1` to year `k` is therefore `rpi_nom[k - 1]` (`3.00%` for steps into FY `2027–28`, `2028–29`, `2029–30`, and `2030–31`, and `2.10%` from `2031–32` onward).
2. **Threshold index schedules (`idx[0] = 1.000`):**
   - **`S1_enacted_freeze`:** `idx[k] = 1.000` for `k = 0, 1, 2, 3` (`2026–27` to `2029–30`); for `k >= 4` (`2030–31` onward), `idx[k] = idx[k - 1] × (1 + rpi_nom[k - 1])`. Applied to both repayment and interest thresholds.
   - **`S2_unfrozen_rpi`:** `idx[k] = idx[k - 1] × (1 + rpi_nom[k - 1])` for all `k >= 1` (`idx == price_idx` identically, holding real thresholds strictly flat at `£29,385` and `£52,885`). Applied to both repayment and interest thresholds.
   - **`S3_awe_2010`:** `idx[k] = idx[k - 1] × (1 + rpi_nom[k - 1]) × (1 + 0.012)` for all `k >= 1`, raising real thresholds by `+1.20%`/year from FY `2027–28` onward. Applied to both repayment and interest thresholds.
   - **`D1_repay_freeze_only`:** Uses the `S1` frozen index for `repay_lower_nom`, and the `S2` unfrozen RPI index for `int_lower_nom` and `int_upper_nom`.
3. **Variable Plan 2 nominal interest rate:** For borrower $i$ in year $k$ with nominal earnings $E_{i,k}$:
   $$f_{i,k} = \text{clip}\!\left(\frac{E_{i,k} - \tau^{\text{int,low}}_k}{\tau^{\text{int,high}}_k - \tau^{\text{int,low}}_k},\; 0,\; 1\right), \qquad r_{i,k} = \min\!\left(0.0600,\; \text{RPI}_k + 0.0300 \cdot f_{i,k}\right)$$

#### Out of scope in this build

- Prevailing Market Rate (PMR) temporary interest caps triggered when commercial personal loan rates fall below `RPI + 3%`.
- In-study interest accrual prior to SRDD (`RPI + 3%` during study is absorbed into the `£52,000` starting balance anchor).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/plan2_freeze.py :: build_threshold_indices()` (L144–179) and `_run_cohort_arms()` (L459–531), reusing `_plan2_tapered_nominal_interest()` from `student_finance.py`.
- **Year-5 indexing alignment vs. `student_finance.py` (L1219–1221):** In `student_finance.py`, the legacy Plan 2 memo used `rpi_nom[k]` rather than `rpi_nom[k - 1]` at `k = 4` (FY `2030–31`), introducing a small extra `-0.87%` real drop at Year 5 (`1.021 / 1.030`). `plan2_freeze.py` applies `rpi_nom[k - 1]` consistently across all arms so `S2` is strictly flat in real terms and `S1` reflects an exact 3-year real erosion (`-8.49%` to `£26,891`) with no Year-5 kink. The separate helper `verify_live_plan2_parity()` (L406–456) sets `legacy_student_finance_indexing=True` to verify exact parity with locked `live_plan2` (`38.33%` DfE RAB and `52.80%` ONS `D.99`).

---

### Stage 3: Cash-flow loop and immediate vs. lifetime loss accounting

#### Purpose

Simulate dated annual nominal and real repayments for every borrower across each arm, isolate immediate 2027–30 payslip losses and newly dragged-in borrowers, and decompose the total freeze impact cleanly into its repayment-threshold and interest-taper channels.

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
   - **Pure 2027–30 freeze lifetime penalty:** $\Delta L_{\text{freeze}} = R^{\text{real}}_{S1} - R^{\text{real}}_{S2}$.
   - **Combined freeze + AWE abandonment lifetime penalty:** $\Delta L_{\text{AWE}} = R^{\text{real}}_{S1} - R^{\text{real}}_{S3}$.
   - **Exact additive mechanism decomposition:**
     $$\underbrace{(R_{S1} - R_{S2})}_{\text{Total pure freeze}} \equiv \underbrace{(R_{D1} - R_{S2})}_{\text{Repayment-threshold freeze}} + \underbrace{(R_{S1} - R_{D1})}_{\text{Interest-taper freeze}}$$
   - **Cumulative 3-year cash hit (`2027–30`):** Sum of real repayment differences across `k = 1, 2, 3` (`2027–28` + `2028–29` + `2029–30`).
   - **Steady-state Year-4 post-baseline hit (`2030–31`):** Real repayment difference at `k = 4` (first year after the freeze ends).
   - **Newly dragged into repayment (`%`):** Weighted share of borrowers paying `> £0` under `S1` while paying `£0` under `S2` (or `S3`), computed both at the `2029–30` freeze peak (`k = 3`) and across any freeze year (`2027–30`, `k = 1..3`).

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
4. **Exact penny additivity in rounded tables:** Round `mean_real_repaid` for `S1`, `S2`, `S3`, and `D1` to `£0.01` before taking differences in decile and subject tables so `(S1 − S2) == (D1 − S2) + (S1 − D1)` holds to floating-point tolerance (`< 1e-9`) even in exported CSVs.

#### Out of scope in this build

- Multi-cohort stock-level HMRC cash scoring across all ~6 million active historical Plan 2 accounts (illustrative `450k`-cohort RAB outlay shows per-cohort fiscal scale only).
- Consolidated PSNFL or HMT fiscal-rule headroom tables (these remain anchored to locked `Model v0.6.0` in `fiscal_model.py`).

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

- **Uniform `£45k` and `£52k` mid-career balances instead of 11 historical Plan 2 cohorts:** Reconstructing individual starting balances across 2012–2022 entry cohorts would require historical earnings, RPI, and PMR-cap series outside `config/baselines_2026.yaml`. Running two clean representative balances (`£45,000` typical SLC balance and `£52,000` higher balance) on Career Years `9–30` captures immediate `2027–30` payslip hits on established earners cleanly without expanding the locked config schema.
- **Fixing Year-5 indexing consistently while keeping a separate parity helper:** Using `rpi_nom[k - 1]` across `S1`, `S2`, `S3`, and `D1` eliminates the accidental `-0.87%` Year-5 step present in `student_finance.py` (L1219) so that `S2` stays strictly flat at `£29,385` real and `S1 − S2` measures an uncontaminated 3-year freeze (`-8.49%`). Keeping `verify_live_plan2_parity()` with `legacy_student_finance_indexing=True` proves the standalone engine reproduces locked `Model v0.6.0` (`38.33%` DfE RAB / `52.80%` ONS `D.99`) identically without altering `student_finance.py`.
- **Reusing the locked 75,000-borrower CRN panel verbatim:** Generating the identical panel from `student_finance.py` guarantees zero Monte Carlo noise between arms and allows direct comparison between Plan 2 freeze results and the Plan 5 / SPTSA reforms documented in [he_student_loans.md](he_student_loans.md).

---

## 5. Data sources

| Dataset or Publication | Publisher | Vintage | Used in stage(s) | Notes and caveats |
|---|---|---|---|---|
| Statutory Student Loan Repayment Thresholds (`2026–27` and `2027–28`) | DfE / SLC | November 2026 | 2, 3 | Confirms Plan 2 lower threshold `£29,385`, upper interest threshold `£52,885`, 3-year nominal freeze (`2027–28` to `2029–30`), `9%` rate, `30`-year write-off, and `6.00%` nominal interest cap. |
| `PES (2025) 09` Financial Instruments Discount Rates & `FReM 2025–26` Ch. 8 | HM Treasury | Effective 31 March 2026 | 2, 4 | Supplies `2.45%` nominal financial-instrument discount rate and indicative nominal RPI schedule (`3.00%` to Feb 2030, `2.10%` from Feb 2030). |
| Economic and Fiscal Outlook | OBR | October 2026 | 1, 2 | Supplies long-run real Average Weekly Earnings growth (`+1.20%`/year) governing career earnings growth and `S3_awe_2010` threshold uprating. |
| Graduate Labour Market Outcomes (LEO), UCAS Acceptances, HESA `SB273`, ONS Life Tables | DfE / UCAS / HESA / ONS | 2023–24 to 2026 | 1, 3, 4 | Inherited verbatim via `student_finance.py` (see Section 5 of [he_student_loans.md](he_student_loans.md) for full provenance and caveats). |
| Plan 2 Student Loan Threshold Freeze Analysis | Institute for Fiscal Studies (IFS) | February 2026 | 4 (Benchmarking only) | External calibration reference points: `~£8,000` cohort mean lifetime penalty vs. AWE, `~£14,000` peak in Deciles 3–4, and `~£210`/year cash hit by `2029–30` for earners above threshold. |
| Student Loan Threshold Freeze and Repayment Terms Inquiry | House of Commons Treasury Committee | July 2026 | 4 (Context only) | Parliamentary scrutiny context on freezing Plan 2 thresholds alongside high nominal RPI interest accrual and post-2021 cumulative fiscal drag. |

---

## 6. Key assumptions and sensitivities

| Assumption | Stage | Approximate effect | Basis (`[A]`–`[E]`) | Notes and when to revisit |
|---|---|---|---|---|
| Constant `3.00%` nominal RPI through Feb 2030 and `2.10%` thereafter | 2, 3, 4 | High: each `+1.0pp`/yr of higher realised `2027–30` RPI deepens the permanent real threshold cut by `~2.7pp` (`~£800` lower threshold, `+£72`/yr permanent extra PAYE for above-threshold earners) | `[B]` | Mirrors `PES (2025) 09` indicative RPI. Revisit after each OBR forecast and after February 2030 RPI–CPIH alignment. |
| Long-run real AWE growth (`+1.20%`/yr) governing `S3_awe_2010` | 1, 2 | High on `S1 − S3` (`£9,019` fresh mean): raising or lowering real AWE shifts the 30-year threshold gap between RPI and AWE substantially | `[B]` | Does not affect `S1 − S2` (`£2,557` pure freeze vs. RPI) directly except via earnings level. Revisit if OBR revises productivity growth. |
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
- **Exact mechanism additivity:** `(S1 − S2) == (D1 − S2) + (S1 − D1)` holds to `< 1e-9` across all 30 decile rows (`3` cohorts × `10` deciles) and all 14 subject groups.
- **Directional and threshold invariants:** `S1 > S2 > S3` on mean real lifetime repayment and `S1 < S2 < S3` on DfE RAB across all three cohorts; strictly positive `S1 − S2` and `S1 − S3` lifetime penalties in `D3–D6`; strictly flat `£29,385.00` real threshold under `S2`; exact `-8.49%` real drop (`£29,385 → £26,891`) then flat real path under `S1`; strictly rising real threshold under `S3`; `£0.00` base-year (`2026–27`) difference.
- **Surviving-only clearance-year regression check:** Verifies on both synthetic dying borrowers and all 30 production decile rows that mortality-cancelled borrowers never receive a clearance year and that every `0.0%` full-repayment slice outputs `NaN` (CSV) and `null` (JSON).

### Table 7A — Real threshold erosion and statutory annual payslip hit (`2026–27` to `2035–36`)

*Basis:* Constant 2026 prices (GBP). Statutory annual extra PAYE shows the exact payslip hit for any Plan 2 borrower earning above the unfrozen threshold throughout the year (`9% × [unfrozen threshold − frozen threshold]`). Cohort-average hits (`Fresh 30-Yr ALL`) are lower because they include zero-earners and borrowers below threshold.

| Fiscal Year | Price Index | S1 Lower Real (£) | S2 Lower Real (£) | S3 Lower Real (£) | S1 Upper Real (£) | S3 Upper Real (£) | Statutory Extra PAYE vs. S2 (£/yr) | Statutory Extra PAYE vs. S3 (£/yr) | Fresh Cohort Mean Hit vs. S2 (£/yr) | Fresh Cohort Mean Hit vs. S3 (£/yr) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026–27 | 1.0000 | 29,385 | 29,385 | 29,385 | 52,885 | 52,885 | 0 | 0 | 0 | 0 |
| 2027–28 | 1.0300 | 28,529 | 29,385 | 29,738 | 51,345 | 53,520 | +77 | +109 | +21 | +29 |
| 2028–29 | 1.0609 | 27,698 | 29,385 | 30,094 | 49,849 | 54,162 | +152 | +216 | +50 | +69 |
| 2029–30 | 1.0927 | 26,891 | 29,385 | 30,456 | 48,397 | 54,812 | +224 | +321 | +87 | +121 |
| **3-Yr Freeze Total (2027–30)** | — | — | — | — | — | — | **+453** | **+645** | **+158** | **+219** |
| 2030–31 | 1.1255 | 26,891 | 29,385 | 30,821 | 48,397 | 55,470 | +224 | +354 | +98 | +149 |
| 2031–32 | 1.1491 | 26,891 | 29,385 | 31,191 | 48,397 | 56,135 | +224 | +387 | +105 | +174 |
| 2032–33 | 1.1733 | 26,891 | 29,385 | 31,565 | 48,397 | 56,809 | +224 | +421 | +110 | +197 |
| 2033–34 | 1.1979 | 26,891 | 29,385 | 31,944 | 48,397 | 57,491 | +224 | +455 | +115 | +221 |
| 2034–35 | 1.2231 | 26,891 | 29,385 | 32,327 | 48,397 | 58,180 | +224 | +489 | +119 | +246 |
| 2035–36 | 1.2488 | 26,891 | 29,385 | 32,715 | 48,397 | 58,879 | +224 | +524 | +121 | +269 |

### Table 7B — Headline cohort impact (`fresh_30yr`, `midcareer_22yr_45k`, `midcareer_22yr_52k`)

*Basis:* Constant 2026 prices (GBP), weighted across the `75,000`-borrower panel; `450k` Cohort DfE RAB Outlay scales mean starting debt by `450,000` borrowers.

| Cohort | Scenario | Mean Real Repaid (£) | Extra vs. S2 (£) | Extra vs. S3 (£) | 3-Yr Hit 2027–30 vs. S2 (£) | 2030–31 Hit vs. S2 (£) | Full Repay (%) | DfE RAB (%) | ONS D.99 (%) | 450k Cohort RAB (£bn) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Fresh 30-yr (£52k mean) | `S1_enacted_freeze` | 33,380 | +2,557 | +9,019 | +158 | +98 | 19.1 | 38.76 | 53.08 | 9.07 |
| Fresh 30-yr (£52k mean) | `S2_unfrozen_rpi` | 30,823 | 0 | +6,462 | 0 | 0 | 17.4 | 43.50 | 56.10 | 10.18 |
| Fresh 30-yr (£52k mean) | `S3_awe_2010` | 24,361 | -6,462 | 0 | -61 | -51 | 13.3 | 55.26 | 64.61 | 12.93 |
| Fresh 30-yr (£52k mean) | `D1_repay_freeze_only` | 33,083 | +2,260 | +8,722 | +158 | +98 | 20.2 | 39.29 | 51.99 | 9.19 |
| Mid-career 22-yr (£45k) | `S1_enacted_freeze` | 24,961 | +1,924 | +5,308 | +236 | +122 | 17.2 | 46.12 | 56.69 | 9.34 |
| Mid-career 22-yr (£45k) | `S2_unfrozen_rpi` | 23,037 | 0 | +3,383 | 0 | 0 | 15.6 | 50.29 | 59.71 | 10.18 |
| Mid-career 22-yr (£45k) | `S3_awe_2010` | 19,654 | -3,383 | 0 | -95 | -65 | 13.2 | 57.54 | 65.24 | 11.65 |
| Mid-career 22-yr (£45k) | `D1_repay_freeze_only` | 24,914 | +1,877 | +5,261 | +236 | +122 | 17.5 | 46.22 | 55.95 | 9.36 |
| Mid-career 22-yr (£52k) | `S1_enacted_freeze` | 26,651 | +2,080 | +5,710 | +236 | +122 | 13.4 | 50.25 | 60.48 | 11.76 |
| Mid-career 22-yr (£52k) | `S2_unfrozen_rpi` | 24,571 | 0 | +3,631 | 0 | 0 | 12.1 | 54.15 | 63.28 | 12.67 |
| Mid-career 22-yr (£52k) | `S3_awe_2010` | 20,940 | -3,631 | 0 | -95 | -66 | 10.2 | 60.88 | 68.36 | 14.25 |
| Mid-career 22-yr (£52k) | `D1_repay_freeze_only` | 26,628 | +2,057 | +5,688 | +236 | +122 | 13.5 | 50.29 | 59.80 | 11.77 |

*Public-accounts takeaway:* On a 450,000-borrower fresh cohort, the pure 3-year freeze (`S1 − S2`) cuts DfE FReM RAB by `-4.74pp` (`-£1.11bn` per cohort) and ONS `D.99` by `-3.02pp`. Retaining RPI rather than restoring the original 2010 AWE commitment (`S1 − S3`) cuts DfE RAB by `-16.50pp` (`-£3.86bn` per cohort).

### Table 7C — Cross-decile income loss (`D1–D10`, Fresh 30-Yr Cohort)

*Basis:* Borrowers ranked into 10 equal-weight deciles by 30-year constant-2026-price lifetime earnings. Clearance years are computed strictly over surviving full repayers; `—` denotes zero full repayers (`NaN` in CSV, `null` in JSON). Small-sample caveat: in `D3–D6`, fewer than `1%` of borrowers clear in full (`0.01%–0.63%`), so clearance-year means reflect a handful of outlier paths rather than typical decile experience.

| Decile | Mean 30-Yr Earnings (£) | S1 Real Repaid (£) | S2 Real Repaid (£) | S3 Real Repaid (£) | Extra S1 − S2 (£ and % Earn) | Repay Freeze D1 − S2 (£) | Interest Taper S1 − D1 (£) | Extra S1 − S3 (£ and % Earn) | 3-Yr Hit 2027–30 vs. S2 (£) | Newly Dragged 2029–30 vs. S2 (%) | Full Repay S1 (%) | Mean Clear Yrs S1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| D1 | 58,793 | 1,352 | 1,138 | 691 | +214 (0.36%) | +214 | 0 | +662 (1.13%) | +7 | 0.5 | 0.0 | — |
| D2 | 171,656 | 5,489 | 4,819 | 3,263 | +670 (0.39%) | +670 | 0 | +2,225 (1.30%) | +22 | 1.2 | 0.0 | — |
| D3 | 376,862 | 11,677 | 10,703 | 8,440 | +974 (0.26%) | +974 | 0 | +3,237 (0.86%) | +41 | 1.4 | 0.01 | 29.0 |
| D4 | 691,949 | 8,997 | 6,752 | 2,992 | +2,245 (0.32%) | +2,245 | 0 | +6,005 (0.87%) | +9 | 0.9 | 0.3 | 26.5 |
| D5 | 894,659 | 18,223 | 14,127 | 4,882 | +4,096 (0.46%) | +4,096 | 0 | +13,341 (1.49%) | +29 | 7.9 | 0.6 | 26.2 |
| D6 | 1,069,481 | 30,270 | 25,227 | 12,646 | +5,043 (0.47%) | +5,041 | +2 | +17,623 (1.65%) | +102 | 17.3 | 0.5 | 26.0 |
| D7 | 1,253,748 | 44,591 | 39,133 | 25,197 | +5,458 (0.44%) | +5,386 | +72 | +19,394 (1.55%) | +211 | 17.5 | 2.5 | 28.1 |
| D8 | 1,480,298 | 61,256 | 56,381 | 42,933 | +4,874 (0.33%) | +4,201 | +674 | +18,323 (1.24%) | +321 | 9.9 | 22.0 | 27.6 |
| D9 | 1,814,163 | 74,399 | 72,368 | 65,372 | +2,031 (0.11%) | +522 | +1,509 | +9,026 (0.50%) | +399 | 3.2 | 70.6 | 25.2 |
| D10 | 2,731,026 | 77,544 | 77,585 | 77,195 | -41 (-0.00%) | -754 | +713 | +349 (0.01%) | +437 | 0.3 | 94.9 | 18.9 |

*Mechanism insight across deciles:* In `D1–D6`, borrowers almost never clear their balance before Year 30, so nearly `100%` of the freeze cost (`D1 − S2`) comes from freezing the `£29,385` repayment threshold—extra interest accrued from freezing the interest taper (`S1 − D1`) is simply written off at Year 30. In `D9` (`70.6%` full repayment), the pattern reverses: freezing the interest-taper thresholds (`S1 − D1 = +£1,509`) accounts for `74%` of `D9`'s total `+£2,031` freeze penalty. In `D10` (`94.9%` full repayment), faster early principal amortisation from the lower repayment threshold (`D1 − S2 = -£754`) trims `RPI + 3%` interest compounding by more than the interest-taper freeze adds (`S1 − D1 = +£713`), producing a small net lifetime saving (`-£41`) under `S1 − S2`.

### Table 7D — Cross-decile income loss (`D1–D10`, Mid-Career 22-Yr `£45k` Cohort)

*Basis:* Same `D1–D10` borrower membership as Table 7C, entering FY `2026–27` at Career Year 9 (`22` years remaining, `£45,000` starting balance). Note the ~50% heavier immediate `2027–30` cash squeeze (`£236` cohort average vs. `£158` fresh; `£328–£441` across `D6–D10`) because established earners sit above `£29,385` from day one. In `D5`, `19.4%` of borrowers are newly dragged into repayment in `2029–30` alone (`31.9%` in at least one year during `2027–30`; `40.8%` vs. `S3`). In `D10` (`99.5%` full clearance, clearing in `12.8` yrs under `S1` vs. `13.8` yrs under `S3`), faster amortisation produces an unambiguous negative net lifetime impact under both counterfactuals (`-£366` vs. RPI and `-£709` vs. AWE).

| Decile | S1 Real Repaid (£) | S2 Real Repaid (£) | S3 Real Repaid (£) | Extra S1 − S2 (£ and % Earn) | Repay Freeze D1 − S2 (£) | Interest Taper S1 − D1 (£) | Extra S1 − S3 (£ and % Earn) | 3-Yr Hit 2027–30 vs. S2 (£) | Newly Dragged 2029–30 vs. S2 (%) | Newly Dragged Any 2027–30 vs. S2 (%) | Full Repay S1 (%) | Mean Clear Yrs S1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| D1 | 905 | 757 | 538 | +148 (0.25%) | +148 | 0 | +367 (0.62%) | +11 | 0.4 | 1.0 | 0.0 | — |
| D2 | 3,925 | 3,433 | 2,637 | +492 (0.29%) | +492 | 0 | +1,288 (0.75%) | +41 | 1.4 | 2.7 | 0.0 | — |
| D3 | 8,732 | 8,036 | 6,873 | +697 (0.18%) | +697 | 0 | +1,860 (0.49%) | +61 | 0.6 | 1.4 | 0.0 | — |
| D4 | 5,720 | 4,220 | 2,483 | +1,500 (0.22%) | +1,500 | 0 | +3,237 (0.47%) | +37 | 7.1 | 10.2 | 0.1 | 19.6 |
| D5 | 12,190 | 9,039 | 4,270 | +3,152 (0.35%) | +3,152 | 0 | +7,920 (0.89%) | +167 | 19.4 | 31.9 | 0.3 | 19.6 |
| D6 | 21,474 | 17,553 | 10,927 | +3,920 (0.37%) | +3,920 | 0 | +10,546 (0.99%) | +328 | 13.8 | 26.4 | 0.4 | 18.4 |
| D7 | 32,755 | 28,578 | 21,267 | +4,177 (0.33%) | +4,177 | 0 | +11,488 (0.92%) | +407 | 3.9 | 9.2 | 0.2 | 16.6 |
| D8 | 47,300 | 43,058 | 35,538 | +4,242 (0.29%) | +4,226 | +17 | +11,763 (0.79%) | +430 | 0.3 | 1.3 | 1.5 | 21.3 |
| D9 | 60,417 | 59,134 | 55,102 | +1,283 (0.07%) | +882 | +402 | +5,315 (0.29%) | +437 | 0.0 | 0.1 | 69.6 | 19.6 |
| D10 | 56,222 | 56,588 | 56,931 | -366 (-0.01%) | -420 | +53 | -709 (-0.03%) | +441 | 0.0 | 0.0 | 99.5 | 12.8 |

### Table 7E — By-subject income loss across all 14 subject groups

*Basis:* Sorted descending by fresh 30-year `S1 − S3` lifetime penalty (constant 2026 GBP). Nursing and Midwifery suffers the single largest permanent lifetime penalty under both counterfactuals (`+£3,525` pure freeze; `+£11,807` vs. AWE) because compressed NHS Agenda for Change salaries sit steadily above `£29,385` for 30 years without clearing the `£50k` loan balance. Standalone Economics suffers the smallest lifetime penalty (`+£1,009` / `+£3,748`) because `57.3%` of Economics graduates clear their loan in full, offsetting higher early payments with lower compounded interest.

| Subject Group | Mean Plan 2 Debt (£) | Fresh Extra S1 − S2 (£) | Fresh Extra S1 − S3 (£) | Fresh Repay Freeze D1 − S2 (£) | Fresh Interest Taper S1 − D1 (£) | Fresh 3-Yr Hit vs. S2 (£) | Fresh Full Repay S1 (%) | Mid-Career £45k Extra S1 − S2 (£) | Mid-Career £45k Extra S1 − S3 (£) | Mid-Career £45k 3-Yr Hit vs. S2 (£) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 11. Nursing and Midwifery | 50,092 | +3,525 | +11,807 | +3,368 | +158 | +224 | 9.4 | +2,701 | +7,111 | +253 |
| 1. Medicine and Dentistry | 83,399 | +2,764 | +10,573 | +2,589 | +175 | +323 | 25.8 | +692 | +2,470 | +338 |
| 8. Social Sciences and Psychology | 50,044 | +3,058 | +10,462 | +2,888 | +170 | +115 | 7.5 | +2,367 | +6,301 | +205 |
| 12. Allied Health Professions (ex-Nursing) | 49,956 | +2,924 | +10,190 | +2,672 | +252 | +185 | 15.7 | +2,290 | +6,240 | +248 |
| 9. Humanities, History and Languages | 51,739 | +2,813 | +10,024 | +2,543 | +270 | +122 | 13.4 | +2,213 | +6,095 | +227 |
| 4A. Sciences and Biosciences — 3-Yr BSc | 49,986 | +2,616 | +9,568 | +2,162 | +453 | +156 | 23.4 | +2,105 | +5,964 | +263 |
| 2B. Engineering and Tech — 4-Yr MEng | 66,374 | +2,385 | +8,882 | +1,936 | +449 | +272 | 33.7 | +1,194 | +3,726 | +327 |
| 2A. Engineering and Tech — 3-Yr BEng/BSc | 49,955 | +2,204 | +8,372 | +1,673 | +531 | +226 | 34.6 | +1,785 | +5,262 | +300 |
| 4B. Phys., Math and Nat. Sci. — 4-Yr Int. Master's | 66,856 | +2,271 | +8,361 | +1,789 | +482 | +251 | 35.7 | +1,215 | +3,708 | +323 |
| 10. Creative Arts, Design and Perf. Arts | 50,020 | +2,479 | +8,095 | +2,388 | +91 | +72 | 4.0 | +1,861 | +4,787 | +140 |
| 6. Business and Management | 50,064 | +2,234 | +8,047 | +1,897 | +336 | +155 | 22.9 | +1,775 | +4,983 | +232 |
| 3. Computing | 51,778 | +2,025 | +7,317 | +1,690 | +335 | +186 | 28.5 | +1,534 | +4,330 | +248 |
| 7. Law | 50,049 | +1,959 | +7,140 | +1,474 | +486 | +142 | 30.7 | +1,512 | +4,313 | +243 |
| 5. Economics (Standalone) | 50,245 | +1,009 | +3,748 | +479 | +530 | +230 | 57.3 | +716 | +2,204 | +299 |

### External benchmarking against IFS February 2026 and fit assessment

| Calibration Metric | DELTA `plan2_freeze.py` (`Model v0.6.0`) | IFS February 2026 Benchmark | Comparison Note |
|---|---:|---:|---|
| Cohort mean lifetime extra repaid (`S1 − S3` vs. AWE) | +£9,019 (fresh 30-yr) | ~£8,000 | Within ~13%; slightly higher in DELTA due to `3.00%` pre-2030 RPI and `£52,000` starting mean debt |
| Peak decile lifetime extra repaid (`S1 − S3` vs. AWE) | +£19,394 (`D7`; `D3–D4` mean +£4,621; `D5` +£13,341) | ~£14,000 (`D3–D4`) | Decile rank shift caused by DELTA's `28.5%` low-attachment pool clustering in `D1–D3` (see below) |
| FY `2029–30` annual cash hit (earners above threshold) | +£224/yr (vs. `S2` RPI) \| +£321/yr (vs. `S3` AWE) | ~£210/yr | Tracks IFS within `£14`/yr on the pure RPI freeze basis |
| Top-decile (`D10`) interest-compounding sign flip | -£41 (`S1 − S2` fresh); -£366 / -£709 (`S1 − S2` / `S1 − S3` mid-career £45k) | Negative under AWE for fast full-repayers | Mechanism reproduced cleanly; fresh 30-yr `D10` `S1 − S3` stays slightly positive (`+£349`) because `£83k` Medicine debt inside `D10` delays full clearance |

#### Fit assessment and like-for-like caveats

- **Macro scale and statutory payslip hit align closely:** Both the cohort mean lifetime burden (`+£9,019` vs. IFS `~£8,000`) and the peak-freeze annual payslip deduction for above-threshold earners (`+£224`/yr vs. IFS `~£210`/yr) sit within expected tolerances given slightly different RPI assumptions (`3.00%` PES path vs. OBR spot RPI) and starting debt levels.
- **Why the lifetime peak sits in `D6–D8` (`D7 = £19,394`) rather than `D3–D4`:** As documented in Section 7 of [he_student_loans.md](he_student_loans.md), `student_finance.py`'s unified borrower panel assigns `28.5%` of borrowers to a permanent low-attachment regime (`~13.2%` annual employment probability), which concentrates intermittent earners in `D1–D3` (mean 30-year earnings `£59k–£377k`). Sustained middle earners averaging `£30k–£42k`/year therefore occupy `D5–D7` (`£895k–£1,254k` over 30 years), directly matching the income band that sits in `D3–D4` under IFS's higher-mobility longitudinal earnings model.
- **Why `D3` shows a slightly larger `2027–30` cash hit (`£41`) than `D4` (`£9`):** Low-attachment borrowers in `D3` work infrequently across 30 years, but in the isolated years they do work, their positive pay draws can exceed `£29,385`. By contrast, `D4` (`£692k` over 30 years, `~£23k`/yr average) consists mainly of continuously employed lower-paid graduates whose Year 2–4 salaries sit below `£26,891` initially before rising across the threshold later in mid-career (driving `D4`'s much larger permanent lifetime hit of `+£2,245` vs. `D3`'s `+£974`).
- **Mid-career sensitivity vs. fresh cohort:** Fresh Year-1 graduates earn less than established earners during `2027–30`, so the fresh 30-year cohort understates the immediate payslip impact (`+£158` 3-year average) relative to existing Plan 2 borrowers (`+£236` average and `+£328–£441` across `D6–D10` in `midcareer_22yr_45k`). Conversely, the 22-year mid-career cohort faces a shorter remaining write-off clock, reducing total remaining lifetime losses (`+£1,924` vs. `+£2,557` pure freeze) relative to a fresh 30-year exposure.

---

## 8. Known gaps and where to pick this up

This standalone module is frozen at `Model v0.6.0` parity (`feat/plan2-threshold-freeze`) with zero modifications to locked core files. Next steps are grouped into code hygiene and modelling extensions:

### Code organisation (`v0.7.0`)

- **Externalise module constants into YAML:** Move `MIDCAREER_START_YEAR_1IDX`, `MIDCAREER_REMAINING_YEARS`, `MIDCAREER_BALANCES_GBP`, `YEARLY_EXPORT_HORIZON`, and `IFS_FEB_2026_BENCHMARKS` into a dedicated `plan2_freeze` block in `config/policy_scenarios.yaml` once `v0.6.0` config freeze lifts.
- **Unify the Plan 2 Year-5 indexing step with `student_finance.py`:** Align `student_finance.py` (L1219) and `ready_reckoner.py` (L302) to use `rpi_nom[k - 1]` consistently at `k = 4`, retiring the `legacy_student_finance_indexing` parity flag once locked `v0.7.0` tables are regenerated.
- **Unify the cash-flow loop with `icr_core.py`:** Add an optional `return_cashflow_matrix=True` flag and `active & alive` clearance-year guard directly to `icr_core.simulate_icr_cohort()` (where the same mortality-clearance edge case should be audited in `v0.7.0`) so `plan2_freeze.py` does not maintain a parallel loop.

### Modelling additions (`v0.7.0`+)

- **Historical multi-cohort stock reconstruction (`2012–2022` entrants):** Add an optional multi-cohort stock mode calibrated to SLC's `2026` live Plan 2 balance-by-cohort tables (`slcsp012026.xlsx`) to estimate aggregate annual Exchequer cash receipts across all ~6 million active Plan 2 borrowers rather than a single `450k` cohort slice.
- **Higher-RPI sensitivity toggle (`2027–30` inflation stress):** Add a command-line or config sensitivity running `4.0%` and `5.0%` `2027–30` RPI paths alongside the `3.00%` `PES (2025) 09` baseline to quantify fiscal-drag sensitivity and `6.00%` nominal interest-cap binding.
- **Markov employment mobility (inherited from `he_student_loans.md` `v0.7.0`):** Replacing the permanent `28.5%` low-attachment regime with Markov transitions will smooth the `D3/D4` cash-hit inversion and shift the lifetime loss peak closer to `D4–D6`.
- **Cross-pillar effective marginal tax rate (EMTR) linkage:** Combine the Plan 2 `9%` threshold drag with Pillar 1 Universal Credit tapers (`55%`) and Pillar 3 Mortgage Protection ICR stacking (`11%` combined cap) for working graduates earning `£26,891–£35,000`.
