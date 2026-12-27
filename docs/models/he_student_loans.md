# Higher Education Student Finance Model Specification

This document records the design, data, methods, and implementation state of the Higher Education (HE) student finance model in `delta-antigravity-engine` at `Model v0.6.0`. It is written so a future maintainer or an independent analyst working in Python, R, or Excel can understand what the model calculates, verify how the current code works, and build a broadly equivalent model from scratch.

---

## 1. Overview and build state

| Field | Current build state |
|---|---|
| Model domain | Higher Education Student Finance (English-domiciled full-time undergraduate loans, direct teaching grants, and student living/utility grants) |
| Current version | `Model v0.6.0` / `Document Suite v1.1` |
| Date | December 2026 |
| Price base | Constant 2026 prices (GBP), with explicit nominal cash-flow schedules used inside the loan repayment and discounting stages |
| Cohort scale | 450,000 annual English full-time undergraduate entrants; 75,000 simulated borrowers; 14 subject groups; 43-year baseline post-graduation working horizon (extended to 58 years for State Pension Age 68 runs) |
| Primary source files | `src/delta_engine/student_finance.py`, `src/delta_engine/icr_core.py`, `src/delta_engine/accounting.py`, `src/delta_engine/ready_reckoner.py`, `scripts/export_student_loans_ready_reckoner.py`, `config/baselines_2026.yaml`, `config/policy_scenarios.yaml` |
| Scheduled review triggers | April 2027 statutory fee (£10,050) and Plan 5 threshold (£26,025) uprating; next annual DfE LEO and OfS TRAC publications; annual HM Treasury PES discount-rate circulars; February 2030 statutory RPI-to-CPIH alignment |

### Out of scope in the current build

- Macroeconomic business cycles, recessions, and time-varying unemployment shocks.
- Behavioural changes in university application volumes, subject choice, or drop-out rates when tuition fees, rents, or interest rules change.
- Postgraduate Master's loans, doctoral loans, part-time learners, further education loans, and international students.
- Monthly Student Loans Company (SLC) / HMRC PAYE collection mechanics, mid-year threshold transitions, overpayments, and refund timing lags.
- Overseas borrower repayment compliance, country-specific thresholds, and cross-border default enforcement.
- Voluntary early repayments by graduates ahead of statutory PAYE schedules.
- Individual-level career earnings prediction (the model produces synthetic cohort distributions calibrated to published national statistics, not personal financial projections).

---

## 2. How the stages connect

The student finance model runs as a five-stage sequential pipeline on a single synthetic cohort of 75,000 borrowers. External empirical datasets and the separate student accommodation model (`src/delta_engine/pbsa_capital.py`) supply fixed inputs before Stage 1 begins; the student accommodation model calculates its own 50-year capital, rent, and debt-amortisation schedule outside the student loan calculation and passes only regulated rent levels, bed-rollout profiles, and unplaced student-year counts across the boundary.

```mermaid
flowchart LR
    EXT["External data + Student accommodation model"] --> S1["1. Cohort and starting debt"]
    S1 --> S2["2. Earnings and survival"]
    S2 --> S3["3. Loan repayment cash flows"]
    S3 --> S4["4. Public accounts valuation"]
    S4 --> S5["5. Summary tables"]
```

---

## 3. Sub-model specifications

### Sub-model 1: Cohort and starting debt

#### Purpose

Build a stratified sample of 75,000 synthetic borrowers representing one annual cohort of 450,000 English-domiciled full-time undergraduate entrants across 14 subject groups, and calculate each borrower's starting loan balance at entry into repayment under each policy structure.

#### Inputs

- **Fixed empirical inputs:**
  - Annual English full-time undergraduate entrants: `450,000` students/year.
  - 14 subject groups with entrant shares summing to `1.000`, mean study durations (`3.0`, `3.1`, `4.0`, or `5.0` years), and audited 2026–27 Net TRAC teaching costs (`£10,090` to `£21,285`/year).
  - Living-away vs. living-at-home commuter shares: `68%` living away, `32%` living at home.
  - Status-quo private maintenance borrowing benchmarks: `£9,800`/year (living away) and `£6,700`/year (living at home).
  - Empirical take-up and completion factor: `0.785`, with borrower-level normal noise (`mean = 1.0`, `sd = 0.15`, clipped to `[0.55, 1.35]` and re-normalised to mean `1.0`).
  - Official DfE target weighted mean starting borrowing: `£45,190` (Plan 5) and `£52,000` (Plan 2).
  - Statutory 2026–27 maximum tuition fee cap: `£9,790`/year.
- **Changeable policy parameters:**
  - Simulated cohort size `total_n` (production default `75,000`; smaller values used in fast tests).
  - Subject tuition fees and direct university teaching grants under Choice B (priority, clinical, and STEM grants) and Choice A / C (capped non-priority fees), where `fee + direct university grant = Net TRAC` in Choice B and Choice A.
  - Regulated SPTSA living-away annual rent (`£5,391.60`/year blended 40-week rate) and commuter transport base (`£1,080.00`/year).
  - Optional Rail 2 study and personal-essentials loan cap (`£1,000`/year lead, `£750`/year comparator, or `£0`/year excluded) and optional take-up share (`60%`).
  - Sensitivity shift `student_principal_shift_gbp` (default `£0.00`).

#### Outputs

- Population weight vector `weights` (length `75,000`, summing to `1.0`), subject index `subject_idx` (`0` to `13`), living-away indicator `is_away`, and Rail 2 opt-in indicator `is_rail2_optin`.
- Parallel starting principal vectors (GBP, constant 2026 prices, length `75,000`, floored at `£5,000`) for:
  - `plan5_principals` (Layer 0 / Current Law Plan 5)
  - `plan2_principals` (Live Plan 2 comparator)
  - `layer1_pbsa_principals` (SPTSA housing + `£9,790` capped fee)
  - `layer2_choice_b_principals` (SPTSA housing + Choice B Net TRAC fees + Rail 2 `£1,000` cap)
  - `layer2_choice_b_rail2_sens_principals` (Rail 2 `£750` cap) and `layer2_choice_b_no_rail2_principals` (`£0` Rail 2)
  - `choice_a_principals` (SPTSA housing + capped non-priority fees, shared by Choice A and Choice C)
  - `rail2_principal_increment` (marginal borrowing from Rail 2 alone).

#### Method

1. Allocate `total_n` simulated borrowers across the 14 subjects proportionally to entrant shares using largest-remainder integer rounding so counts sum exactly to `total_n`. Assign each borrower in subject `s` weight `w_i = share_s / n_s`.
2. For each borrower, draw accommodation status (`is_away = True` with probability `0.68`) and a multiplicative take-up/completion factor:
   $$\text{eff\_takeup}_i = 0.785 \times \frac{\text{clip}(\mathcal{N}(1.0, 0.15),\, 0.55,\, 1.35)}{\text{mean}(\text{clipped draw})}$$
3. Draw optional Rail 2 participation (`is_rail2_optin = True` with probability `0.60`) from a separate random number stream (`rng_seed + 399`) so changing Rail 2 never alters baseline Plan 5 or Plan 2 draws.
4. Build raw Plan 5 starting debt over course length $D_s$:
   $$P^{\text{raw}}_{0,i} = D_s \times \left(£9,790 + \text{non\_tuition}^{\text{SQ}}_i\right) \times \text{eff\_takeup}_i$$
   Then scale all Plan 5 principals by a single uniform ratio so the weighted cohort mean equals `£45,190` exactly, and scale Plan 2 principals by `52,000 / 45,190` so its weighted mean equals `£52,000`.
5. Build reformed starting debt directly from regulated annual borrowing without re-scaling to Plan 5:
   $$P^{\text{reformed}}_i = \max\!\left(£5,000,\; D_s \times \left(\text{fee}_s + \text{base\_non\_tuition}_i + \text{rail2\_annual}_i\right) \times \text{eff\_takeup}_i + \Delta P\right)$$
   where `base_non_tuition` is `£5,391.60` (living away) or `£1,080.00` (living at home), and `rail2_annual` is the Rail 2 cap if opted in and `£0` otherwise.

#### Out of scope in this build

- Separate year-by-year in-study loan disbursement and in-study interest compounding prior to the April Statutory Repayment Due Date (SRDD).
- Means-tested parental income tapering on current-law Plan 5 maintenance loans (captured in aggregate through the `0.785` take-up factor and `£45,190` normalisation).
- Subject-specific differences in living-away shares or 52-week clinical housing rents inside the starting-debt loan vector (52-week clinical duration is applied to living and utility grants in Sub-model 5, while starting housing loan debt uses the blended 40-week `£5,391.60` figure across all 14 subjects).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/student_finance.py` (`UNIFIED_14_SUBJECTS` at L57, `_allocate_stratified_counts()` at L344, and `_generate_unified_14_subject_cohort()` at L458–634).
- `rng = np.random.default_rng(rng_seed + 302)` (`202903` when `rng_seed = 202601` from `config/policy_scenarios.yaml`) and `rng_rail2 = np.random.default_rng(rng_seed + 399)` (`203000`).
- **Hardcoded in Python rather than YAML:** `UNIFIED_14_SUBJECTS`, `LIVING_AWAY_SHARE = 0.68`, `LIVING_HOME_SHARE = 0.32`, `PBSA_LIVING_AWAY_NON_TUITION_ANNUAL_GBP = 5_391.60`, `EMPIRICAL_TAKEUP_COMPLETION_FACTOR = 0.785`, status-quo non-tuition figures (`9_800.0` / `6_700.0`), and the `£5,000` principal floor. Note that `5_391.60` reflects the `16.2%` London share (`0.838 × £5,100 + 0.162 × £6,900`), whereas `pbsa_capital.py`'s `v0.4.0` split-spec pathway uses `split_spec_london_bed_share = 0.20`.

---

### Sub-model 2: Earnings and survival

#### Purpose

Generate a deterministic 58-year real and nominal annual earnings path, graduation age (at SRDD), and year of death for every simulated borrower so all policy options are tested on the exact same life histories.

#### Inputs

- **Fixed empirical inputs:**
  - Subject-level DfE LEO 2023–24 sustained-employment median earnings at Years 1, 5, and 10 after graduation (`leo_yr1_gbp`, `leo_yr5_gbp`, `leo_yr10_gbp`), Year 5 interquartile range (`leo_yr5_iqr_gbp`), and Year 5 sustained employment/further study rate (`emp_rate`, cohort mean `0.881`).
  - Subject late-career dispersion adjustments (`late_sigma_boost`: `+0.10` Law, `+0.04` Economics, `+0.03` 4-yr Sciences, `+0.02` 4-yr Engineering and Computing, `-0.02` Nursing, `0.00` others).
  - UCAS 2025 UK-domiciled entry-age proportions: `57.5%` SRDD age 21–22, `21.4%` age 23–24, `21.1%` mature entrants aged 25–54 (shifted upward for courses longer than 3 years).
  - Uniform DfE July 2026 pool-calibration anchors: `LEO_2023_TO_2026_SCALAR = 0.860`, `BASE_LOW_ATTACH_SHARE = 0.285`, `LOW_ATTACH_MEAN_EMP = 0.132`, `DISPERSION_LIFECYCLE_SCALE = 1.00`.
  - ONS Gompertz–Makeham age-specific mortality hazard parameters (`a = 0.00035`, `b = 0.000018`, `c = 0.094` from age 20, capped at `0.35`, and `1.0` at age 95+).
  - Long-run real Average Weekly Earnings growth: `real_awe_growth = 0.012` (`1.2%`/year from `config/baselines_2026.yaml`).
  - Indicative nominal RPI path: `3.00%`/year in Years 1–4 (to February 2030) and `2.10%`/year from Year 5 onward (`config/baselines_2026.yaml`).
- **Changeable policy parameters:**
  - State Pension Age retirement boundary `spa_at_entry_cap_age` (`68`, minimum 10 working years).
  - Uniform earnings perturbation lever `student_earnings_shift_pct` (default `0.00`).

#### Outputs

- Real earnings matrix `earnings` (`75,000 × 58`, constant 2026 GBP) and nominal earnings matrix `earnings_nom_58 = earnings × price_idx_58` (nominal GBP).
- Cumulative RPI price index `price_idx_58` (`Year 1 = 1.000`) and annual nominal RPI vector `rpi_nom_58`.
- Graduation age vector `srdd_ages` (integer age at Year 1) and shared death-year vector `death_years` (1-indexed integer year `1` to `58`).

#### Method

1. **Graduation ages and shared mortality:** Draw `srdd_ages` from the 3-band UCAS 2025 distribution (with mature offset `floor(Exponential(mean = 7.5))`, clipped to `[25, 54]`). Step through years `t = 1..58`, computing annual mortality hazard:
   $$q_x = \text{clip}\!\left(0.00035 + 0.000018 \cdot e^{0.094(x - 20)},\; 0.0003,\; 0.35\right), \quad q_{x \ge 95} = 1.0$$
   Record the first year in which a uniform draw falls below $q_x$ as `death_years[i]` (defaulting to `58` if still alive).
2. **Subject log-earnings dispersion:** Convert empirical LEO Year 5 median $M_5$ and interquartile range $\text{IQR}_5$ into a log-normal standard deviation:
   $$\sigma_{\text{LEO}} = \frac{\operatorname{asinh}\!\left(\frac{\text{IQR}_5}{2 M_5}\right)}{0.67449}, \quad \sigma_{\text{total}} = \max(0.24,\; \sigma_{\text{LEO}})$$
   Split total variance into `82%` permanent individual heterogeneity ($u_i \sim \mathcal{N}(0, 0.82\,\sigma_{\text{total}}^2)$) and `18%` persistent AR(1) shocks ($e_{i,t} = 0.78\,e_{i,t-1} + \varepsilon_{i,t}$). Apply `late_sigma_boost` linearly between Years 5 and 13 (`ramp = clip((t_idx - 4) / 8, 0, 1)`).
3. **Subject career trajectory:** Build log-median real earnings anchored to `0.860 × LEO` at Years 1, 5, and 10:
   - Years 1–5: concave power curve with exponent `0.80` between $\ln(0.86\,Y_1)$ and $\ln(0.86\,Y_5)$.
   - Years 6–10: concave power curve with exponent `0.90` between $\ln(0.86\,Y_5)$ and $\ln(0.86\,Y_{10})$.
   - Years 11–58: saturating career experience $\text{base\_l}(t) = l_{10} + r_{\text{post10}} \cdot 14 \cdot (1 - e^{-\min(t-10, 32)/14})$, where $r_{\text{post10}} = \min(0.028,\; 0.55 \cdot \max(0.002, (l_{10}-l_5)/5))$.
   - Add economy-wide real earnings growth `+ 0.012 × (t - 1)` in every year.
4. **Two-regime employment attachment:** To represent part-year work, career breaks, caring, and non-PAYE spells across the full SLC borrower pool, assign a low-attachment probability scaled by subject non-employment:
   $$p_{\text{low},s} = \text{clip}\!\left(0.285 \times \left(0.70 + 0.30 \times \frac{1 - \text{emp}_s}{0.119}\right),\; 0.14,\; 0.33\right)$$
   Low-attachment borrowers draw an annual employment probability around `13.2%` (`sd = 0.055`, clipped to `[0.02, 0.30]`); high-attachment borrowers draw around `emp_s + 0.055 + 0.04 (u_i / sigma_u)` (clipped to `[0.78, 0.99]`). Annual work earnings are multiplied by an independent Bernoulli employment indicator each year.
5. **Retirement and nominal conversion:** Once `t > max(10, 68 - srdd_age)`, replace work earnings with retirement income `clip(£11,900 + 0.35 × mean(work_earn[Yrs 26..35]), £11,900, £95,000)`. Multiply real earnings by `price_idx_58` (compounded from `rpi_nom_58` starting at `1.000` in Year 1) to obtain nominal earnings.

#### Out of scope in this build

- Explicit gender splits, maternity/paternity career-break spells, or part-time vs. full-time hours modelling (represented in aggregate through the two-regime employment attachment draw).
- Separate self-employment vs. PAYE income volatility or overseas emigration dynamics.
- Socioeconomic or graduate-specific mortality adjustments relative to the general UK population life table.

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/student_finance.py`: `_sigma_from_leo_iqr()` (L355), `_subject_career_log_profile()` (L364), `ons_uk_mortality_hazard_for_age()` (L401), `_draw_ucas_2025_srdd_ages()` (L408), `_draw_shared_death_years()` (L436), `_generate_unified_14_subject_cohort()` (L458), and `_indicative_nominal_rpi_schedule()` (L659).
- All earnings calibration scalars (`LEO_2023_TO_2026_SCALAR`, `BASE_LOW_ATTACH_SHARE`, `LOW_ATTACH_MEAN_EMP`, `DISPERSION_LIFECYCLE_SCALE`), the AR(1) persistence (`rho = 0.78`), variance split (`0.82` / `0.18`), retirement formula (`11_900 + 0.35 × late_avg`), and Gompertz–Makeham constants are hardcoded in Python.
- `ready_reckoner.py` (`build_ready_reckoner_cohort_cache()`, L96) calls the exact same `_generate_unified_14_subject_cohort()` function with the identical seeds (`rng_seed + 302` and `rng_seed + 399`) so every ready-reckoner scenario shares the identical 75,000-borrower panel.

---

### Sub-model 3: Loan repayment cash flows

#### Purpose

Step each of the 75,000 borrowers year by year from graduation to loan clearance, death, or statutory write-off, generating dated annual nominal PAYE cash inflows and statutory write-off amounts without circular recovery assumptions.

#### Inputs

- **Fixed empirical inputs:**
  - Starting nominal principal vector `principals_gbp` from Sub-model 1.
  - Nominal annual earnings matrix and `death_years` from Sub-model 2.
  - Current-law Plan 5 parameters: `£25,000` 2026–27 threshold (RPI-indexed), `9%` rate, `40`-year write-off, nominal interest = `rpi_nom` (`3.00%` to Feb 2030, `2.10%` thereafter).
  - Current-law Plan 2 parameters: `£29,385` lower and `£52,885` upper thresholds frozen nominally for 4 years (to April 2030) then RPI-indexed, `9%` rate, `30`-year write-off, income-tapered interest `RPI + 0%..3%` capped at `6.00%` nominal.
- **Changeable policy parameters:**
  - Contractual nominal interest rail: `pes_245` (`2.45%` floating HM Treasury PES nominal, lead), `plan5_rpi`, or illustrative explorer rails `zero_nominal` (`0.00%`), `cpi_200` (`2.00%`), `boe_base_400` (`4.00%`).
  - Marginal repayment schedule: `flat_8` (`8%`), `flat_9` (`9%`, lead), `flat_10` (`10%`), or `prog_6_12` (`6%` on `£25,000` to `£50,270`, `12%` above `£50,270`, both thresholds indexed identically).
  - Write-off term: `35` years, `40` years (lead), or `spa_68` (`max(10, 68 - srdd_age)` per borrower, maximum `47` years).
  - Threshold indexation: `rpi` (flat real `£25,000`, lead) or `awe_real_12` (`+1.2%`/year real above RPI).

#### Outputs

- Annual nominal PAYE repayments `paye_cf` (or cumulative discounted sums directly in the cached ready-reckoner loop).
- Borrower-level write-off indicator `borrower_writeoff_flag` (`1` if total death + term write-off exceeds `£1.00`, else `0`).
- Borrower-level `cleared_year` (year balance reaches zero without write-off, `NaN` otherwise).

#### Method

For each borrower $i$ and each repayment year $t = 1, \dots, T$:

1. **Interest accrual:** If borrower $i$ is alive and opening balance $B_{i,t-1} > £10^{-6}$, apply annual nominal interest:
   $$B^{\text{acc}}_{i,t} = B_{i,t-1} \times (1 + r_{i,t})$$
2. **Scheduled PAYE deduction:** Compute scheduled repayment from nominal earnings $E_{i,t}$ and nominal threshold $\tau_t$ (for flat rate $m$, $S_{i,t} = m \cdot \max(0, E_{i,t} - \tau_t)$; for progressive `6%/12%`, $S_{i,t} = 0.06 \cdot \text{clip}(E_{i,t} - \tau_t, 0, \tau^{\text{hi}}_t - \tau_t) + 0.12 \cdot \max(0, E_{i,t} - \tau^{\text{hi}}_t)$). Cap actual payment at the accrued balance:
   $$\text{paid}_{i,t} = \min\!\left(B^{\text{acc}}_{i,t},\; S_{i,t}\right), \qquad B_{i,t} = \max\!\left(0,\; B^{\text{acc}}_{i,t} - \text{paid}_{i,t}\right)$$
3. **Statutory mortality cancellation:** If $t = \text{death\_year}_i$, cancel any remaining balance $B_{i,t}$ as a write-off with `£0` estate recovery and mark borrower $i$ inactive.
4. **Clearance check:** If borrower $i$ has not previously cleared, $B_{i,t} \le £10^{-6}$, and no mortality write-off occurred in year $t$, record `cleared_year[i] = t`.
5. **Statutory term write-off:** If borrower $i$ is still alive, $B_{i,t} > £10^{-6}$, and $t = \text{writeoff\_year}_i$, write off $B_{i,t}$ and set closing balance to `£0`.

#### Out of scope in this build

- Monthly interest compounding and monthly PAYE deductions (annual discrete time steps are used).
- Mid-year income changes, second-job threshold interactions, or HMRC Self-Assessment balancing payments.
- Post-graduation study deferments, voluntary lump-sum overpayments, or Postgraduate Loan stacking inside the cash-flow loop.

#### Code notes (`v0.6.0`)

- Core pipeline uses `src/delta_engine/icr_core.py :: simulate_icr_cohort()` (L172–379), called by `run_student_finance_engine()` in `src/delta_engine/student_finance.py` (L1075–1385).
- Ready-reckoner matrix uses a dedicated fast loop in `src/delta_engine/ready_reckoner.py` (`simulate_ready_reckoner_scenario()` at L490 and `simulate_live_plan2_anchor()` at L584) that precomputes scheduled PAYE matrices (`sched_paye_by_key`, L215) and accumulates 1D present-value vectors directly without storing `(75,000, 58)` cash-flow arrays. This is also the only place supporting the progressive `6%/12%` schedule (`HIGHER_RATE_BASE_THRESHOLD_GBP = 50_270.0` at L64), as `icr_core.py` takes a scalar `icr_marginal_rate`.
- **Minor indexing quirk in Plan 2:** In `student_finance.py` (L1219) and `ready_reckoner.py` (L302), after the 4-year nominal freeze, `p2_idx[t] = p2_idx[t - 1] * (1.0 + rpi_nom[t])` uses `rpi_nom[t]` rather than `rpi_nom[t - 1]` used in `_indicative_nominal_rpi_schedule()` (L671). Because `rpi_nom` switches from `3.00%` to `2.10%` after Year 4 (`t = 4`), Plan 2 thresholds begin rising at `2.10%` in Year 5 immediately.

---

### Sub-model 4: Public accounts valuation

#### Purpose

Convert dated nominal PAYE repayments into present values under three distinct UK public-sector valuation bases—departmental budgeting (DfE FReM / IFRS 9), National Accounts (ONS ESA 2010 `F.4` vs. `D.99`), and economic appraisal (HM Treasury Green Book STPR)—and calculate cohort RAB charges, subsidy outlays, and non-repayable grant costs.

#### Inputs

- **Fixed empirical inputs:**
  - HM Treasury `PES (2025) 09` nominal financial-instrument discount rate: `2.45%` nominal across all years (`hmt_pes_frem_nominal_discount_rate` in `config/baselines_2026.yaml`).
  - HM Treasury Green Book (October 2026) real Social Time Preference Rate (STPR): `3.0%` real (Years 1–30), `2.5%` real (Years 31–75), `2.25%` real (Years 76+).
  - 10-year real sovereign gilt financing yield (`2.2%` real, used for memo discount curve).
  - Status-quo OfS Strategic Priorities Grant (SPG): `£0.85bn`/cohort (`£599`/FTE/year) and status-quo England/NI domestic TRAC teaching deficit (`-£1.67bn`).
  - Non-overlapping clinical ledgers held constant outside Core HE Subsidy: NHS Learning Support Fund (`£0.68bn`/cohort) and DHSC clinical placement tariffs (`£1.75bn`/cohort).
  - Active full-time student stock (`1,500,000`) and existing maintenance/living grants replaced (`£3.72bn` hardcoded in `compute_student_utilities_and_grants()`).
- **Changeable policy parameters:**
  - ONS loan classification mode (`ons_loan_classification_mode`: `partitioned` default, `full_loan`, or `full_expenditure`).
  - Choice B vs. Choice A vs. Choice C direct university teaching grants (`£2.771bn` Choice B, `£4.060bn` Choice A).
  - Student living grant components (`£2,948.40` food/care, `£520.00` clothing, `£522.22` targeted/clinical average), utility CCS multiplier (`0.90`), and Rail 1 Entry Starter Pack voucher (`£350` × `100%` take-up + `1.5%` admin = `£0.160bn`/yr RDEL).

#### Outputs

- Cohort and borrower-level present values on each valuation basis:
  - `DfE FReM RAB (%)` and cohort RAB outlay (`£bn`)
  - `ONS D.99 Transfer (%)`, `F.4` recoverable loan asset (`£bn`), and `D.99` capital transfer (`£bn`)
  - `DfE–ONS Valuation Gap (pp) = ONS D.99 (%) − DfE FReM RAB (%)`
  - `Surviving Full-Repayer RAB (%)` (PES FReM RAB over borrowers with `writeoff_flag == 0`)
  - `Social CBA STPR Memo (%)` (strictly quarantined from fiscal budgeting)
- Total Core HE Subsidy (`£bn/cohort`) = Cohort RAB Outlay + Direct University Teaching Grants.
- Separate annual RDEL living, 19°C utility, and Rail 1 Starter Pack grant outlays (`compute_student_utilities_and_grants()`), plus the separate 9-year Hybrid Option T1-B transition schedule (`compute_option_t1b_transition()`).

#### Method

1. **Discount factor schedules:** For each year $t = 1, \dots, T$:
   - **HM Treasury PES (2025) 09 (DfE FReM):** $DF^{\text{PES}}_t = (1 + 0.0245)^{-t}$.
   - **ONS ESA 2010 Contractual (`D.99`):** $DF^{\text{ONS}}_{i,t} = \prod_{k=1}^{t} (1 + r_{i,k})^{-1}$, discounting each borrower's repayments at their contractual nominal interest rate $r_{i,k}$.
   - **Green Book STPR (Economic CBA memo only):** $DF^{\text{STPR}}_t = \left[\prod_{k=1}^{t} (1 + \text{STPR}_k)^{-1}\right] / \text{price\_idx}_t$.
   - **Real 2026 undiscounted repayments:** $DF^{\text{real}}_t = 1 / \text{price\_idx}_t$.
2. **Present values and RAB charges:** Multiply dated nominal repayments $\text{paid}_{i,t}$ by each discount factor and sum across $t$ to obtain borrower present values $\text{PV}^{\text{basis}}_i$.
   - **DfE FReM RAB (with par cap):**
     $$\text{FV}_{\text{DfE}} = \min\!\left(\sum_i w_i P_i,\; \sum_i w_i \text{PV}^{\text{PES}}_i\right), \qquad \text{RAB}_{\text{DfE}} = 1 - \frac{\text{FV}_{\text{DfE}}}{\sum_i w_i P_i}$$
   - **ONS `D.99` transfer share:**
     $$\text{D.99}_{\text{ONS}} = 1 - \frac{\sum_i w_i \text{PV}^{\text{ONS}}_i}{\sum_i w_i P_i}$$
   - **Accounting convergence property:** Whenever $r_{i,t} = 2.45\%$ nominal in every year (floating PES alignment), $DF^{\text{ONS}}_t \equiv DF^{\text{PES}}_t$, so $\text{DfE FReM RAB} = \text{ONS D.99}$ identically (`0.00pp` gap) and every surviving borrower who clears their balance has $\text{PV}^{\text{PES}}_i = P_i$ (`0.00%` surviving full-repayer RAB).
3. **Cohort outlays and ONS partition:** Multiply weighted mean debt by `450,000 / 10^9` to get annual cohort loan outlay (`£bn`). Partition into `F.4 = outlay × (1 - D.99)` and `D.99 = outlay × D.99` under `partitioned` mode. Add cohort Direct University Teaching Grants (`sum(share_s × 450,000 × study_yrs_s × grant_s) / 10^9`) to cohort RAB outlay for Total Core HE Subsidy.

#### Out of scope in this build

- Multi-year cash debt-interest carry (`D.41`) comparing live gilt issuance yields against the backward-looking `2.45%` PES rate (identified as a `v0.7.0` addition).
- Individual-borrower IFRS 9 intrinsic-IRR floor (the par cap is currently applied at the cohort portfolio sum rather than borrower by borrower).
- Annual revaluation movements on the legacy pre-2026 SLC loan book.

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/accounting.py` (`green_book_stpr_discount_factors()` at L29, `pes_frem_discount_factors()` at L87, `partition_loan_outlay_float()` at L242) and `src/delta_engine/student_finance.py` (`_weighted_rab()` at L637, `_dfe_frem_rab_from_pes_pv()` at L676, `_surviving_full_repayer_rab()` at L686, `compute_student_utilities_and_grants()` at L704, `compute_option_t1b_transition()` at L842).
- **Portfolio-level par cap quirk:** `_dfe_frem_rab_from_pes_pv()` caps `min(tot_p, tot_pv)` at the portfolio sum, not per borrower. When contractual interest exceeds `2.45%` (such as `4.00% BoE` or `Plan 2`), full repayers generate individual PES present values above par that partially offset write-offs on lower earners in `DfE FReM RAB`, widening the positive `DfE–ONS` gap (`+20.83pp` at `4.00% BoE`; `+14.47pp` on `Live Plan 2`).
- **Hardcoded utility tariff quirk:** `compute_student_utilities_and_grants()` (L715–718) hardcodes `elec_rate = 0.2632`, `elec_sc = 200.13`, `gas_rate = 0.0797`, `gas_sc = 108.33`, and `existing_grants_replaced_bn = 3.72`, rather than reading the Ofgem unit rates (`0.2450` electricity / `0.0620` gas) stored under `universal_credit_baseline` in `config/baselines_2026.yaml`.

---

### Sub-model 5: Summary tables

#### Purpose

Aggregate borrower-level outputs from Sub-models 1–4 into the locked policy tables (Tables 3, 3A, 3B, 3C, and 3D), compute graduate vs. non-graduate tax-incidence metrics (GraT / Non-GraT), and export the 521-scenario web ready-reckoner JSON matrices.

#### Inputs

- **Fixed empirical inputs:**
  - Graduate share of combined UK household Income Tax, Employee NICs, and VAT (`alpha_gen_grat_central = 0.535`; sensitivity bounds `0.488` and `0.571`).
  - Complementary Non-GraT share (`non_grat_central = 0.465`; bounds `0.429` and `0.512`) and UK non-graduate adult count (`36,500,000` adults aged 16+, from `config/baselines_2026.yaml :: grat_incidence_box`).
  - Clinical 52-week lease subject codes (`CLINICAL_52WK_SUBJECT_CODES = ("1", "11", "12")`: Medicine & Dentistry, Nursing & Midwifery, Allied Health Professions).
- **Changeable policy parameters:**
  - Active reform arm passed into the wider consolidated fiscal model (`active_student_arm = "REF-FREM-40"`).
  - Ready-reckoner grid dimensions: `5` interest rails × `4` repayment schedules × `3` write-off terms × `2` threshold indexations × `4` borrowing structures (`480` core scenarios) + `40` targeted Rail 2 sensitivities (`5 × 4 × {£750, £0}` on `40-yr, RPI, Net TRAC`) + `1` fixed `Live Plan 2` comparator = `521` scenarios.

#### Outputs

- **Table 3 (`waterfall_df`):** 4-step cumulative policy ladder (Layers 0–3) plus Live Plan 2 memo, with debt, DfE RAB, ONS D.99, gap, full repayment, outlays, Core HE Subsidy, and GraT/Non-GraT incidence.
- **Table 3A (`deciles_df`):** 10 lifetime-earnings deciles ranked by 43-year constant-price earnings.
- **Table 3B (`subjects_14_df`):** 14-subject reconciliation sliced directly from the same Layer 3 borrowers (`0.00pp` residual to Table 3).
- **Table 3C (`sensitivities_3c_df`):** Sensitivities for SPA 68, 35-year write-off, AWE indexation, Choice A vs. Choice C, Rail 2 (`£750` / `£0`), and GraT/Non-GraT tax-mix bounds (`42.9%` / `46.5%` / `51.2%`).
- **Table 3D (`course_funding_3d_df`):** Per-course-completer lifetime funding split into direct university grants, living/utility/Starter Pack grants (with 52-week clinical uplift), loan write-off RAB subsidy, and expected student repayments.
- **Web JSON exports:** `outputs/web_tools/student_loans_macro_matrix_v0.6.0.json` (`521` scenarios) and `outputs/web_tools/student_loans_subject_matrix_v0.6.0.json` (`14 × 521` matrix).

#### Method

1. **Graduate vs. non-graduate funding share:** For any scenario with cohort loan outlay $L$, cohort RAB outlay $R$, and Direct University Grants $G$:
   $$\text{Core HE Subsidy} = R + G, \qquad \text{Graduate-Funded Share} = \frac{(L - R) + \alpha_{\text{GraT}}(R + G)}{L + G}$$
   $$\text{Static Non-GraT Bill} = (1 - \alpha_{\text{GraT}})(R + G), \qquad \text{Per Non-GraT Adult} = \frac{\text{Static Non-GraT Bill} \times 10^9}{36,500,000}$$
2. **Lifetime earnings deciles (Table 3A):** Sum each borrower's real earnings across Years 1–43, sort ascending, assign weighted decile bins `1..10`, and compute weighted RAB, real undiscounted repayments, and full repayment share within each decile.
3. **14-subject slice (Table 3B) and per-course decomposition (Table 3D):** Slice the exact Layer 3 borrower arrays by `subject_idx` so lending-weighted subject RAB reproduces cohort RAB to `0.00pp`. In Table 3D, apply `52/40` duration scaling to food/care living grants and steady-state 68/32 blended utilities for clinical codes `("1", "11", "12")`, while reducing the universal targeted-grant component so the cohort-weighted average living grant stays conserved identically.
4. **Choice A vs. Choice C handling:** Both policies share the identical `spts_capped_non_priority` loan book (`£36,668` mean debt, `27.73%` RAB, `£4.58bn` RAB outlay). Choice A books `£4.06bn` in Direct University Grants (`£0.00bn` deficit); Choice C books `£2.77bn` in Direct University Grants (`-£1.29bn` unpaid university TRAC deficit). In the web ready-reckoner, one scenario key stores the shared loan outcome and metadata supplies the `£1.29bn` grant/deficit toggle.

#### Out of scope in this build

- Dynamic general-equilibrium tax feedback from higher graduate earnings into future Income Tax or VAT revenues (GraT / Non-GraT incidence is a static cross-sectional allocation).
- Institution-level or regional (e.g. London vs. North East) university balance-sheet forecasting.
- Interactive client-side custom earnings trajectories beyond the 521 pre-computed scenarios.

#### Code notes (`v0.6.0`)

- Core table construction sits inside `src/delta_engine/student_finance.py` (`_score_waterfall_row()` at L1010 and Steps 6–11 of `run_student_finance_engine()` at L1387–1909).
- Ready-reckoner aggregation and export sit in `src/delta_engine/ready_reckoner.py` (`_aggregate_scenario_outputs()` at L365) and `scripts/export_student_loans_ready_reckoner.py` (`main()` at L297).
- **Clearance-time summary difference:** `student_finance.py` (`arms_summary_df`) reports `median_years_to_clear` (unweighted median from `icr_core.py`), whereas `ready_reckoner.py` (`macro_entry`) reports `mean_repayment_years_full_repayers` (population-weighted mean among borrowers who clear their loan).

---

**Separate linked model: Student accommodation model (`src/delta_engine/pbsa_capital.py`)**

The Statutory Public Trust Student Accommodation (SPTSA) model runs independently as a 50-year Public Non-Financial Corporation (`S.11001`) capital, operating-cost, sinking-fund, and declining-debt schedule across `1,020,000` beds (`£84.72bn` Split-Spec CapEx). Its financing assumptions are deliberately distinct from Sub-model 4: standalone SPTSA borrowing is financed at **`2.45%` real** PWLB HRA (`pwlb_certainty_real_rate = 0.0245` in `config/baselines_2026.yaml`) and consolidated across the UK public sector at **`2.05%` real** external gilt yield (after eliminating the `40 bps` intra-sector NLF spread)—whereas student loan valuation in Sub-model 4 uses **`2.45%` nominal** HM Treasury `PES (2025) 09`. The accommodation model interfaces with `student_finance.py` solely via the regulated 40-week weekly rents (`£127.50` national / `£172.50` London), the active bed count passed into `compute_student_utilities_and_grants()`, and the 9-year `UNPLACED_Y1_Y9_K` vector (`3.792m` unplaced student-years) imported to score the separate Hybrid Option T1-B transition schedule.

---

## 4. Specification vs. current code (`v0.6.0`)

| Sub-model | Clean specification boundary | Current code layout (`v0.6.0`) | Hardcoded constants currently in Python (not YAML) |
|---|---|---|---|
| 1. Cohort and starting debt | Standalone cohort builder reading all subject, tenure, rent, and take-up tables from YAML/CSV | First half of `_generate_unified_14_subject_cohort()` in `student_finance.py` (L458–634) | `UNIFIED_14_SUBJECTS` (L57), `LIVING_AWAY_SHARE` (`0.68`), `LIVING_HOME_SHARE` (`0.32`), `PBSA_LIVING_AWAY_NON_TUITION_ANNUAL_GBP` (`5_391.60`), `LEGACY_COMMUTER_COMBINED_ANNUAL_GBP` (`1_685.00`), `COMMUTER_TRANSPORT_ONLY_ANNUAL_GBP` (`1_080.00`), `EMPIRICAL_TAKEUP_COMPLETION_FACTOR` (`0.785`), status-quo maintenance (`9_800` / `6_700`), `£5,000` floor |
| 2. Earnings and survival | Standalone earnings and mortality panel builder | Second half of `_generate_unified_14_subject_cohort()` plus helpers at L355–457 and L659–675 in `student_finance.py` | `LEO_2023_TO_2026_SCALAR` (`0.860`), `BASE_LOW_ATTACH_SHARE` (`0.285`), `LOW_ATTACH_MEAN_EMP` (`0.132`), `DISPERSION_LIFECYCLE_SCALE` (`1.00`), AR(1) `rho = 0.78`, `0.82`/`0.18` variance split, power exponents (`0.80`/`0.90`), post-Yr-10 saturation (`0.55`, `0.028`, `14.0`), UCAS age shares (`0.575`/`0.214`/`0.211`), Gompertz–Makeham mortality constants, retirement pension (`11_900 + 0.35 × avg`) |
| 3. Loan repayment cash flows | Single shared annual repayment loop supporting both flat and progressive schedules | Split across `icr_core.py :: simulate_icr_cohort()` (core pipeline) and `ready_reckoner.py` (`simulate_ready_reckoner_scenario()`, `simulate_live_plan2_anchor()`) | `HIGHER_RATE_BASE_THRESHOLD_GBP = 50_270.0` and `0.06`/`0.12` step rates in `ready_reckoner.py`; constant explorer rates (`0.00`, `0.02`, `0.04`) in `ready_reckoner.py`; `£1.00` write-off flag threshold |
| 4. Public accounts valuation | Separate discounting, RAB/D.99 valuation, grants, and transition module | Split across `accounting.py` and `student_finance.py` (`_dfe_frem_rab_from_pes_pv`, `compute_student_utilities_and_grants`, `compute_option_t1b_transition`) | Utility tariffs in `compute_student_utilities_and_grants()` (`elec_rate = 0.2632`, `elec_sc = 200.13`, `gas_rate = 0.0797`, `gas_sc = 108.33`, `existing_grants_replaced_bn = 3.72`, PRS/parental EPC weight dicts); all `T1B_*` caps and factors (`L801–814`: `170`/`265`, `155`/`245`, `185`/`295`, `44.2` wks, `0.60` PV factor, `0.015` admin) |
| 5. Summary tables | Separate table aggregator and web exporter | Inline in `run_student_finance_engine()` (L1387–1909) for Tables 3–3D; duplicated in `ready_reckoner.py :: _aggregate_scenario_outputs()` (L365) and `scripts/export_student_loans_ready_reckoner.py` | `CLINICAL_52WK_SUBJECT_CODES = ("1", "11", "12")`, `1_020_000.0` steady-state beds call in Table 3D, rounding precision rules in `ready_reckoner.py` |

### Why pragmatic build choices were made

- **Published DfE LEO statistics instead of restricted ONS SRS microdata:** Individual-level HMRC–HESA linked microdata require accredited Secure Research Service access and cannot be published openly. Calibrating a parametric log-normal plus two-regime attachment panel to published LEO medians, IQRs, and employment rates keeps the entire codebase and data open and reproducible while matching DfE's official Plan 5 macro benchmarks.
- **Caching one deterministic 75,000-borrower panel in `ready_reckoner.py`:** Generating the 75,000 × 58 earnings panel and precomputing the 8 scheduled PAYE matrices once in memory allows `scripts/export_student_loans_ready_reckoner.py` to evaluate all 521 scenarios in roughly 21 seconds, while guaranteeing zero Monte Carlo noise between policy comparisons (Common Random Numbers).
- **Sharing one loan book for Choice A and Choice C:** Both policies impose identical capped fees on non-priority subjects, so borrower debt and repayments are identical. Storing one loan simulation (`spts_capped_non_priority`) and switching only the Direct University Grant line (`£4.06bn` vs. `£2.77bn`) avoids redundant computation and exposes the `-£1.29bn` unpaid university deficit cleanly.

---

## 5. Data sources

| Dataset / Circular | Publisher | Vintage | Used in sub-model(s) | Notes and caveats |
|---|---|---|---|---|
| Graduate Labour Market Outcomes (LEO) | DfE / HMRC | 2023–24 | 2 | Population HMRC PAYE medians (Yr 1/5/10), Yr 5 IQR, and sustained employment rates across subjects. Raw medians cover sustained UK earners only; bridged to full SLC pool via uniform `0.860` scalar and low-attachment regime. Engineering (2A/2B) and Sciences (4A/4B) 3-yr/4-yr splits use mean-preserving decompositions (`[C]`). |
| Student Loan Forecasts for England | DfE | July 2026 (2025–26) | 1, 2, 4, 5 | External calibration benchmarks for Plan 5 (`£45,190` mean borrowing, `~33%` RAB, `~55%` full repay, Decile 1 `~8%` / `~£3,300`) and Plan 2 (`£52,000` borrowing, `~39%` RAB). |
| Higher Education Student Statistics (`SB273`) | HESA | 2024–25 / 2026 | 1, 5 | Anchors `450,000` annual English full-time undergraduate entrants, `1,500,000` active full-time stock, and 14-subject entrant shares. |
| UK-Domiciled Undergraduate Acceptances | UCAS | 2025 | 2 | Anchors entry-age / SRDD graduation age bands (`57.5%` age 21–22, `21.4%` age 23–24, `21.1%` mature 25–54). |
| Annual TRAC 2024–25 (`OfS 2026.40`) & Cost of UG Provision (`RR1641`) | OfS / DfE–KPMG | 2024–25 / 2026 | 1, 4, 5 | Audited domestic teaching cost per subject (`RR1641` uprated `+6.5%` to 2026–27) and `-£1.67bn` England/NI domestic teaching deficit. |
| Recurrent Funding Decisions & Allocations (`2026–27`) | OfS | 2026–27 | 4, 5 | Status-quo High-Cost Strategic Priorities Grant (`£599`/FTE/year; `£0.85bn`/cohort). |
| HEPI Report 203 & OfS Commuter Student Report | HEPI / OfS | July 2026 | 1, 4, 5 | `68%` living-away / `32%` living-at-home commuter tenure shares. |
| UK National Life Tables | ONS | Latest 2026 | 2, 3 | Calibrates Gompertz–Makeham age-specific mortality hazard $q_x$ for statutory cancellation on death (`£0` estate recovery). |
| `PES (2025) 09` Discount Rates & `FReM 2025–26` Ch. 8 | HM Treasury | Effective 31 March 2026 | 2, 3, 4 | Statutory financial-instrument discount rate (`2.45%` nominal; `-0.55%` / `+0.35%` RPI real) and indicative nominal RPI path (`3.00%` to Feb 2030, `2.10%` thereafter). |
| Consolidated Budgeting Guidance (`CBG 2026–27`) & Green Book | HM Treasury | 2026 / Oct 2026 | 4 | Budget control mapping (`RDEL`, `RAME`, `S.11001`) and real STPR (`3.0%` / `2.5%` / `2.25%`) for Economic CBA memos only. |
| ESA 2010 / MGDD Student Loan Partitioning | ONS | 2022 / 2026 | 4 | Governs `F.4` financial asset vs. `D.99` capital transfer split in Public Sector Finances. |
| Economic and Fiscal Outlooks | OBR | Oct 2026 | 2, 4 | Long-run real AWE growth (`+1.2%`/year), steady-state CPI (`2.0%`), and fiscal-rule headroom benchmarks. |
| Income Tax Liabilities, NICs & VAT Statistics | HMRC / LFS | 2023–24 to 2026–27 | 5 | Constructs graduate (`53.5%`) vs. non-graduate (`46.5%`, range `42.9%`–`51.2%`) shares of general household taxes across `36.5m` non-graduate adults (`[C]`). |
| NHS LSF Guidance (`2026–27`) & Healthcare Training Tariffs (`2026–27`) | NHSBSA / DHSC | 2026–27 | 4, 5 | Ring-fenced Ledger 3 (`£0.68bn`) and Ledger 4 (`£1.75bn`) clinical budgets kept separate from Core HE Subsidy. |
| Statutory Fee & Threshold Announcements (`2026–27` & `2027–28`) | DfE / SLC | Nov 2026 | 1, 3 | `£9,790` fee cap (`£10,050` in 2027–28), Plan 5 `£25,000` (`£26,025` from April 2027), Plan 2 `£29,385`/`£52,885` frozen to April 2030, `6.00%` Plan 2 nominal interest cap, and `4.00%` Nov 2026 Bank Rate explorer rail. |

---

## 6. Key assumptions and sensitivities

| Assumption | Sub-model | Approximate effect | Basis (`[A]`–`[E]`) | Notes / when to revisit |
|---|---|---|---|---|
| Uniform LEO-to-SLC calibration (`0.860` scalar, `28.5%` base low-attachment share, `13.2%` active rate) | 2 | High: shifts cohort RAB directly by several percentage points and governs Decile 1–4 tail shape | `[C]` | Applied identically across all 14 subjects to match DfE's four Plan 5 benchmarks simultaneously. Revisit when new LEO vintages or SLC borrower microdata become available. |
| Post-Year-10 career saturation (`0.55 × g5_10`, `τ = 14 yrs`) + `+1.2%/yr` real AWE | 2 | Moderate: affects late-career repayments in Years 15–40; dampened by discounting | `[C]` | LEO currently extends to 10 years post-graduation. Revisit if DfE extends LEO to 15 years or OBR revises long-run productivity. |
| Empirical take-up and completion factor (`0.785`) and zero in-study compounding | 1 | Moderate: scales reformed starting balances uniformly across subjects | `[B]` / `[C]` | Plan 5 is normalised directly to `£45,190`; reformed arms depend directly on `0.785`. Revisit if maintenance grant reforms materially raise loan take-up or completion rates. |
| Static 40-year nominal RPI path (`3.00%` to Feb 2030, `2.10%` thereafter) and zero business cycles | 2, 3 | Moderate: alters real threshold erosion and Plan 5 / Plan 2 interest accrual | `[B]` | Mirrors `PES (2025) 09` indicative RPI. Revisit after February 2030 RPI–CPIH alignment or if statutory threshold indexation changes. |
| Zero behavioural fee-demand elasticity (fixed `450,000` entrants and subject mix) | 1 | Low on RAB %, moderate on subject grant totals if high-fee subjects shrink | `[D]` | Deliberately omitted in `v0.6.0` to isolate first-round accounting effects. |
| Constant illustrative explorer interest rails (`0.00%`, `2.00% CPI`, `4.00% BoE`) | 3, 4 | Large: shifts Lead DfE RAB from `46.58%` (`0%`) down to `15.79%` (`4% BoE`) and creates `-26.65pp` to `+20.83pp` DfE–ONS gaps | `[D]` | Held constant over the full term solely to illustrate rate-accounting dynamics in the web explorer, not as rate forecasts. |
| Central Non-GraT tax share `46.5%` (`42.9%`–`51.2%` bounds across `36.5m` non-graduate adults) | 5 | Low to moderate: shifts Lead Non-GraT bill from `£93` to `£111`/adult (central `£101`) | `[C]` | Static cross-sectional incidence built from HMRC IT/NICs/VAT. Revisit as graduate share of the adult population rises above `32.9%`. |
| Mean-preserving 3-yr/4-yr splits for Engineering (`65%/35%`) and Sciences (`80%/20%`) | 1, 2 | Low on macro cohort totals (exact weighted preservation); moderate on 2A/2B and 4A/4B subgroup debt | `[C]` | Flagged in `assumptions_register.csv` for refinement if DfE publishes separate BEng/MEng and BSc/MSci LEO cuts. |
| Rail 2 optional take-up (`60%` at `£1,000`/yr lead cap) | 1, 4 | Small: adds `+£1,466` mean debt (`+0.60pp` RAB, `+£0.295bn` cohort RAB vs. `£0` Rail 2) | `[D]` | Tested explicitly via `£750`/yr (`£38,558` debt, `29.35%` RAB) and `£0`/yr (`£37,458` debt, `28.90%` RAB) sensitivities. |

---

## 7. Checks and reference outputs

Automated verification is maintained under `tests/` and run with `pytest`:

- **External calibration (`tests/test_dfe_calibration.py`):** Checks that the unified 14-subject cohort simultaneously matches published DfE July 2026 benchmarks for Plan 5 (`£45,190 ± £100` mean borrowing, `33.0% ± 1.5pp` PES FReM RAB, `55.0% ± 3.0pp` full repayment share, `8.0% ± 3.0pp` Decile 1 repayment share) and Plan 2 (`£52,000 ± £100` mean borrowing, `39.0% ± 1.5pp` RAB), plus `>= 90%` real repayment in Plan 5 Deciles 8–10.
- **Accounting and reconciliation invariants (`tests/test_dfe_calibration.py`):** Verifies zero negative RAB under high contractual interest, exact `0.00pp` DfE–ONS convergence and `0.00%` surviving full-repayer RAB on all floating `2.45%` PES arms, exact `Fee + Direct Uni Grant == Net TRAC` across all 14 subjects, `0.00pp` gap between Table 3B lending-weighted RAB and Table 3 Layer 3 RAB, and `GraT + Non-GraT == 1.0`.
- **Ready-reckoner parity, monotonicity, and hygiene (`tests/test_ready_reckoner.py`):** Confirms all 521 scenarios contain zero `NaN` or infinite floats, match locked Tables 3, 3A, 3B, 3C, and 3D to rounding tolerances, satisfy strict RAB monotonicity across interest rails (`0% > 2% CPI > 2.45% PES > 4% BoE`) and flat repayment rates (`8% > 9% > 10%`), and verify that progressive `6%/12%` lowers Deciles 3–5 lifetime repayments relative to flat `9%`.
- **Determinism (`tests/test_reproducibility.py`):** Runs two independent seeded builds and asserts byte-for-byte identical SHA-256 hashes in `model_run_manifest.json`.

### Reference outputs (`Model v0.6.0`)

All figures below are taken directly from `outputs/locked_tables/DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md` and `outputs/web_tools/student_loans_macro_matrix_v0.6.0.json` (`75,000` simulated borrowers, `450,000` entrants, constant 2026 prices). Scenarios 6–9 vary one lever at a time from Layer 3 Lead (`40`-year term, `9%` flat, `RPI` threshold, `2.45%` PES, Audited Net TRAC + Priority Grants, Rail 2 `£1,000`).

| Scenario | Mean debt (£) | DfE RAB (%) | ONS D.99 (%) | Gap (pp) | Full repay (%) | Core HE subsidy (£bn) | Non-GraT (£/adult) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Current Law Plan 5 | 45,190 | 32.33 | 30.30 | -2.03 | 52.5 | 7.42 | 95 |
| Layer 1 PES | 45,190 | 31.29 | 31.29 | 0.00 | 51.0 | 7.21 | 92 |
| Layer 2 SPTSA | 35,239 | 27.28 | 27.28 | 0.00 | 57.2 | 5.18 | 66 |
| Layer 3 Lead (40-yr, 9%, RPI, 2.45% PES) | 38,925 | 29.50 | 29.50 | 0.00 | 55.2 | 7.94 | 101 |
| Live Plan 2 | 52,000 | 38.33 | 52.80 | +14.47 | 19.3 | 9.82 | 125 |
| 0% Nominal (on Lead) | 38,925 | 46.58 | 19.93 | -26.65 | 68.9 | 10.93 | 139 |
| 4.00% BoE (on Lead) | 38,925 | 15.79 | 36.62 | +20.83 | 45.2 | 5.54 | 71 |
| AWE Indexation (on Lead) | 38,925 | 39.82 | 39.82 | 0.00 | 44.4 | 9.75 | 124 |
| Progressive 6% / 12% (on Lead) | 38,925 | 34.26 | 34.26 | 0.00 | 48.5 | 8.77 | 112 |

*Rounding note:* Layer 2 SPTSA Core HE subsidy is `£5.175bn` at 3 decimal places in `student_loans_macro_matrix_v0.6.0.json` (`£5.17519bn` unrounded in `student_finance_waterfall.csv`) and displays as `5.18` at 2 decimal places in Locked Table 3.

### Empirical fit, DfE benchmarking, and SLC outturn backtesting

External validation of `Model v0.6.0` separates two distinct types of check: **model-to-model benchmarks** against DfE's July and August 2026 forecast releases, and **administrative outturn checks** against HMRC-linked DfE LEO `2023–24` earnings and SLC June 2026 Plan 2 repayment outturns. All raw official files are downloaded on demand into `data/external_benchmarks/raw/` (gitignored) by `scripts/check_he_model_fit_and_backtest.py` (downloaded `2026-12-27`), which writes the 98-row summary dataset to `data/external_benchmarks/he_model_fit_summary_v0.6.0.csv`.

**Price-base bridge and borrower definition (Table 7A):** `Model v0.6.0` is reported in constant 2026 prices, while LEO `2023–24` records nominal tax-year `2023–24` earnings. Between tax year `2023–24` (April 2023–March 2024 average) and `2026` year-to-date, ONS `KAB9` nominal earnings rose by `1.1285` (`+12.8%`, to October 2026) and ONS `D7BT` CPI rose by `1.0823` (`+8.2%`, to November 2026). Despite its variable name, `LEO_2023_TO_2026_SCALAR = 0.860` in `student_finance.py` is a net downward calibration factor (`-14.0%`) that bridges LEO's sustained-employment medians down to the broader SLC borrower pool rather than a `2023–24` to `2026` price uprater. Table 7A shows **positive-earning simulated borrowers** (`earnings > 0`, ~71% of the panel in any year) alongside raw `2023–24` LEO figures (with AWE-uprated `2026` LEO equivalents and all-borrower medians including zero-earning spells saved in `he_model_fit_summary_v0.6.0.csv`).

#### Table 7A — By-subject earnings fit (Years 1, 5, and 10 vs. DfE LEO 2023–24) and GLMS 2024 lifecycle shape

*Basis:* Model figures are positive-earning simulated medians and Year 5 IQRs (`earnings > 0`, constant 2026 GBP, including `+1.2%/yr` longitudinal real AWE growth). LEO figures are raw `2023–24` nominal England First-Degree UK-domiciled sustained-employment medians and Year 5 IQRs (multiply LEO by `1.1285` for ONS AWE `2026`-price equivalents, or `1.0823` for CPI).

| Model Subject (14 groups) | Matched LEO Subject and Mapping Type | Yr 1 Median (Model vs. LEO) | Yr 5 Median and IQR (Model vs. LEO) | Yr 10 Median (Model vs. LEO) | Fit Note |
|---|---|---:|---:|---:|---|
| 1. Medicine and Dentistry | Medicine and dentistry — `Direct (1:1)` | £37,226 vs. £42,800 (-13.0%) | £51,256 vs. £56,400 (-9.1%) \| IQR £17.8k vs. £20.0k | £63,640 vs. £64,800 (-1.8%) | Slope tracks closely (de-trended `1.53` vs. `1.51`); Yr 10 IQR understates LEO (`£21.6k` vs. `£41.0k`) |
| 2A. Engineering and Tech — 3-Yr BEng/BSc | Engineering (combined 3-yr and 4-yr) — `Proxy (no course-length split)` | £27,261 vs. £32,200 (-15.3%) | £38,773 vs. £44,300 (-12.5%) \| IQR £18.5k vs. £20.8k | £48,575 vs. £53,100 (-8.5%) | Below combined Engineering LEO by design (lower half of mean-preserving 3-yr/4-yr split) |
| 2B. Engineering and Tech — 4-Yr MEng | Engineering (combined 3-yr and 4-yr) — `Proxy (no course-length split)` | £29,631 vs. £32,200 (-8.0%) | £43,525 vs. £44,300 (-1.7%) \| IQR £20.1k vs. £20.8k | £55,491 vs. £53,100 (+4.5%) | Above 2A by design; tracks combined Engineering slope (de-trended `1.68` vs. `1.65`) |
| 3. Computing | Computing — `Direct (1:1)` | £25,782 vs. £29,300 (-12.0%) | £37,026 vs. £39,900 (-7.2%) \| IQR £24.7k vs. £27.1k | £46,135 vs. £46,800 (-1.4%) | Close slope and Yr 5 IQR alignment (de-trended `1.61` vs. `1.60`) |
| 4A. Sciences and Biosciences — 3-Yr BSc | Biosciences, Chemistry, Geography, Gen. Sci., Sport, Agri., Vet. — `Composite (weighted/range)` | £21,891 vs. £24,505 (-10.7%) | £31,724 vs. £33,160 (-4.3%) \| IQR £15.8k vs. £15.0k | £40,991 vs. £39,558 (+3.6%) | Slightly steeper than weighted LEO composite (de-trended `1.68` vs. `1.61`), which includes lower-earning Sport/Agri. |
| 4B. Phys., Math and Nat. Sci. — 4-Yr Int. Master's | Physics, Mathematical sciences and Chemistry — `Proxy (no course-length split)` | £27,873 vs. £29,111 (-4.3%) | £42,200 vs. £42,237 (-0.1%) \| IQR £22.6k vs. £24.5k | £56,323 vs. £51,674 (+9.0%) | Close Yr 5 level; Yr 10 sits above combined 3-yr/4-yr proxy because of 4-yr premium assumption |
| 5. Economics (Standalone) | Economics — `Direct (1:1)` | £26,964 vs. £30,700 (-12.2%) | £47,160 vs. £51,200 (-7.9%) \| IQR £30.3k vs. £32.9k | £70,444 vs. £71,400 (-1.3%) | Steep progression tracked closely (de-trended `2.35` vs. `2.33`); Yr 10 IQR narrower than LEO (`£46.4k` vs. `£62.0k`) |
| 6. Business and Management | Business and management — `Direct (1:1)` | £22,916 vs. £26,000 (-11.9%) | £32,317 vs. £35,100 (-7.9%) \| IQR £20.2k vs. £21.9k | £41,384 vs. £42,100 (-1.7%) | De-trended slope matches (`1.62` vs. `1.62`) |
| 7. Law | Law — `Direct (1:1)` | £21,224 vs. £23,800 (-10.8%) | £30,904 vs. £33,300 (-7.2%) \| IQR £19.2k vs. £20.1k | £43,072 vs. £43,900 (-1.9%) | Close slope (`1.82` vs. `1.84`); `+0.10` late dispersion boost captures most Yr 10 widening (`£30.0k` vs. `£37.0k`) |
| 8. Social Sciences and Psychology | Psychology, Sociology, Politics and Education — `Composite (weighted/range)` | £20,587 vs. £23,799 (-13.5%) | £28,535 vs. £30,464 (-6.3%) \| IQR £12.5k vs. £13.9k | £34,171 vs. £34,092 (+0.2%) | Slightly steeper than composite (de-trended `1.49` vs. `1.43`); Yr 10 IQR narrower (`£15.2k` vs. `£22.7k`) |
| 9. Humanities, History and Languages | History, English, Languages, Philosophy and Media — `Composite (weighted/range)` | £20,024 vs. £23,099 (-13.3%) | £29,762 vs. £31,373 (-5.1%) \| IQR £14.4k vs. £14.8k | £37,446 vs. £37,292 (+0.4%) | Close Yr 5 IQR and Yr 10 level; de-trended slope slightly steeper (`1.68` vs. `1.61`) than weighted composite incl. Media |
| 10. Creative Arts, Design and Perf. Arts | Creative arts and design + Performing arts — `Composite (weighted/range)` | £17,919 vs. £20,137 (-11.0%) | £24,208 vs. £26,528 (-8.7%) \| IQR £12.1k vs. £13.3k | £29,145 vs. £29,894 (-2.5%) | Close slope (`1.46` vs. `1.48`) and Yr 5 IQR alignment |
| 11. Nursing and Midwifery | Nursing and midwifery — `Direct (1:1)` | £29,473 vs. £34,000 (-13.3%) | £33,777 vs. £37,300 (-9.4%) \| IQR £14.4k vs. £16.2k | £36,938 vs. £38,400 (-3.8%) | Flat NHS Agenda for Change slope tracked (`1.12` vs. `1.13`); `-0.02` boost slightly over-compresses Yr 10 IQR (`£15.4k` vs. `£20.2k`) |
| 12. Allied Health Professions (ex-Nursing) | Allied health, Medical sci., Pharmacy and Health/soc. care — `Composite (weighted/range)` | £23,684 vs. £27,799 (-14.8%) | £34,149 vs. £34,778 (-1.8%) \| IQR £17.4k vs. £17.9k | £39,214 vs. £37,085 (+5.7%) | Widest slope divergence (`1.49` vs. `1.33`): model anchors weigh Pharmacy/Med. Sci. more heavily than raw composite |
| **All-Graduate Aggregate** | **Total (all first-degree subjects) — `Direct (1:1)`** | **£22,780 vs. £26,000 (-12.4%)** | **£31,934 vs. £33,300 (-4.1%) \| IQR £18.3k vs. £19.0k** | **£39,531 vs. £38,800 (+1.9%)** | **Against AWE-uprated 2026 LEO (`£29.3k` / `£37.6k` / `£43.8k`), positive-earning medians sit `-22.4%` / `-15.0%` / `-9.7%` lower; all-borrower medians sit `£18.1k` / `£25.5k` / `£31.4k`** |

*GLMS 2024 post-Year-10 age-band shape check (indexed to age `21–30 = 1.00`):* DfE GLMS `2024` (`yearly_salaries_by_sex3_200724.csv`) publishes England graduate medians only for `21–30` (`£34,000`) and all working-age `16–64` (`£42,000`, ratio `1.24`), not 10-year salary bands (`31–40`, `41–50`, `51–60`).

| Age Band | Model v0.6.0 Longitudinal Positive-Earning (Ratio to 21–30) | Model v0.6.0 De-Trended Age-Experience Only (Ratio to 21–30) | Model v0.6.0 All Borrowers incl. Zeros (Ratio to 21–30) | DfE GLMS 2024 England Graduates (Ratio to 21–30) |
|---|---:|---:|---:|---:|
| 21–30 | £30,395 (1.00) | £29,000 (1.00) | £23,827 (1.00) | £34,000 (1.00) |
| 31–40 | £42,402 (1.40) | £36,524 (1.26) | £33,344 (1.40) | Not published in GLMS 2024 salary CSV |
| 41–50 | £52,165 (1.72) | £40,131 (1.38) | £40,873 (1.72) | Not published in GLMS 2024 salary CSV |
| 51–60 | £61,542 (2.02) | £42,121 (1.45) | £48,219 (2.02) | Not published in GLMS 2024 salary CSV |
| 16–64 (Working-age summary) | £48,408 (1.59) | £37,705 (1.30) | £36,368 (1.53) | £42,000 (1.24) |

#### Table 7B — Plan 5 and Plan 2 forecast benchmark vs. DfE July 2026 (`Tables 4b, 4c, 5, 9`) and August 2026 earnings bands

*Type of check:* **Model-to-model benchmark** comparing `Model v0.6.0` against DfE's official *Student loan forecasts for England: 2025-26* (published 9 July 2026) and *Student loan forecasts - earnings: 2025-26* (published 27 August 2026).

| Headline Metric (Full-Time Undergraduate) | Model v0.6.0 | DfE Jul 2026 | Difference | Context / Scope Note |
|---|---:|---:|---:|---|
| Plan 5 Mean Borrowing on Entry (£) | 45,190 | 45,190 | 0 | Exact anchor (`key_statistics_ay.csv`, 2025–26 FT UG) |
| Plan 5 DfE FReM RAB Charge (%) | 32.33 | 33 | -0.67 pp | `long_4b.csv` FY 2025–26 FT UG |
| Plan 5 ONS Transfer Proportion (%) | 30.30 | 34 | -3.70 pp | `long_4c.csv` FY 2025–26 FT UG (higher near-term OBR RPI in DfE vs. `3.00%` PES path) |
| Plan 5 Forecast Full Repayment Share (%) | 52.5 | 55 | -2.5 pp | `long_5.csv` AY 2025–26 FT UG |
| Plan 2 Mean Borrowing Anchor (£) | 52,000 | 53,000 (SLC 2025) | -1,000 | Compared against SLC `2025` entering Plan 2 cohort average |
| Plan 2 DfE FReM RAB Charge (%) | 38.33 | 39 | -0.67 pp | `long_4b.csv` FY 2025–26 FT UG |
| Plan 2 ONS Transfer Proportion (%) | 52.80 | 56 | -3.20 pp | `long_4c.csv` FY 2025–26 FT UG (both show large positive ONS > DfE wedge: `+14.5pp` vs. `+17pp`) |
| Plan 2 Full Repayment Share (%) | 19.3 | 32 (AY 2022–23) | -12.7 pp | Not like-for-like: DfE `32%` is AY 2022–23 cohort pre-freeze; Model uses `£52k` + 2026–30 freeze |

*Plan 5 10-decile real lifetime repayment benchmark (`long_9.csv`, DfE Table 9 in FY 2025–26 prices vs. Model v0.6.0 in constant 2026 prices):*

| Lifetime Earnings Decile | Model v0.6.0 Real Repaid (£) | Model % of Starting Debt | DfE Table 9 Total Real Repaid (£) | DfE Table 9 Total % of Outlay | DfE Table 9 FT UG Real Repaid (£ / %) | Gap vs. DfE Total (pp) |
|---|---:|---:|---:|---:|---:|---:|
| Decile 1 (Lowest 10%) | 3,252 | 7.3% | 3,300 | 8% | 3,500 (8%) | -0.7 pp |
| Decile 2 | 10,247 | 22.9% | 7,100 | 18% | 7,500 (18%) | +4.9 pp |
| Decile 3 | 19,580 | 43.2% | 13,800 | 34% | 14,400 (34%) | +9.2 pp |
| Decile 4 | 19,995 | 45.4% | 20,000 | 49% | 20,900 (48%) | -3.6 pp |
| Decile 5 | 36,655 | 83.2% | 26,600 | 67% | 28,000 (66%) | +16.2 pp |
| Decile 6 | 44,179 | 99.7% | 33,500 | 83% | 35,000 (83%) | +16.7 pp |
| Decile 7 | 45,058 | 101.5% | 37,000 | 93% | 38,800 (93%) | +8.5 pp |
| Decile 8 | 45,844 | 101.6% | 40,600 | 99% | 42,200 (99%) | +2.6 pp |
| Decile 9 | 47,332 | 101.6% | 41,600 | 101% | 43,100 (101%) | +0.6 pp |
| Decile 10 (Top 10%) | 49,605 | 101.9% | 42,600 | 102% | 43,900 (102%) | -0.1 pp |

*Conditional full-repayment check by Year-5 earnings band (`20260804_perc_repaying_newbands.csv`, DfE August 2026 vs. Model v0.6.0 SRDD age 22–25 subpopulation):*

| Year-5 Earnings Band | Plan 5: Model (Age 22–25) | Plan 5: DfE Aug 2026 | Plan 5 Gap (pp) | Plan 2: Model (Age 22–25) | Plan 2: DfE Aug 2026 | Plan 2 Gap (pp) |
|---|---:|---:|---:|---:|---:|---:|
| £0–£10,000 | 13.1% | 39% | -25.9 pp | 2.6% | 16% | -13.4 pp |
| £10,000–£20,000 | 9.5% | 47% | -37.5 pp | 0.1% | 16% | -15.9 pp |
| £20,000–£25,000 | 38.6% | 47% | -8.4 pp | 0.8% | 17% | -16.2 pp |
| £25,000–£30,000 | 70.7% | 56% | +14.7 pp | 5.0% | 21% | -16.0 pp |
| £30,000–£35,000 | 87.1% | 66% | +21.1 pp | 13.9% | 25% | -11.1 pp |
| £35,000–£40,000 | 92.6% | 71% | +21.6 pp | 26.9% | 35% | -8.1 pp |
| £40,000–£45,000 | 94.8% | 79% | +15.8 pp | 45.5% | 42% | +3.5 pp |
| £45,000–£50,000 | 94.6% | 81% | +13.6 pp | 62.3% | 50% | +12.3 pp |
| £50,000–£60,000 | 95.2% | 91% | +4.2 pp | 77.0% | 63% | +14.0 pp |
| £60,000–£80,000 | 96.5% | 92% | +4.5 pp | 91.0% | 76% | +15.0 pp |
| £80,000+ | 98.7% | 95% | +3.7 pp | 97.0% | 89% | +8.0 pp |

#### Table 7C — Plan 2 early-career administrative outturn backtest vs. SLC June 2026 (`slcsp012026.xlsx`)

*Type of check:* **Administrative outturn backtest** against realised HMRC PAYE repayment cohorts in SLC *Student loans in England: 2025 to 2026* (`Table 4A`, `Table 4C`, `Table 4E`, `Table 5A`, effective 30 April 2026; complete tax years through FY `2024–25`, excluding provisional `2025–26` Self-Assessment data per SLC Footnote `[24]`). Plan 5 has **no full-year cash repayment outturns yet** because its first entering cohort reached SRDD in April 2026 (`2026` cohort: `463.1k` borrowers, `£47,730` average balance).

| Plan 2 SRDD Cohort | SLC Starting Avg Balance (£) | Complete Repayment Years (to 2024–25) | SLC HMRC Payers % (Yr 1 → Final Yr) | Model v0.6.0 Same-Horizon Payers % | SLC Cum. HMRC Repaid (% Start Bal) | SLC Cum. Total Cash incl. Direct/Vol. (%) | Model v0.6.0 Same-Horizon Cum. Repaid (%) | Gap vs. SLC HMRC (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2017 | 32,330 | 8 yrs | 45.8% → 70.8% | 19.2% → 54.4% | 14.3% | 17.1% | 10.0% | -4.3 pp |
| 2018 | 34,450 | 7 yrs | 36.1% → 71.3% | 19.2% → 52.5% | 10.7% | 12.8% | 7.8% | -2.9 pp |
| 2019 | 35,670 | 6 yrs | 37.7% → 69.9% | 19.2% → 50.2% | 8.1% | 10.1% | 5.9% | -2.2 pp |
| 2020 | 39,990 | 5 yrs | 34.8% → 69.3% | 19.2% → 47.3% | 5.5% | 6.8% | 4.2% | -1.3 pp |
| 2021 | 44,720 | 4 yrs | 38.8% → 67.8% | 19.2% → 42.0% | 3.6% | 4.5% | 2.8% | -0.8 pp |
| 2022 | 44,640 | 3 yrs | 45.7% → 63.9% | 19.2% → 35.0% | 2.3% | 3.1% | 1.7% | -0.6 pp |
| 2023 | 44,380 | 2 yrs | 47.5% → 58.1% | 19.2% → 27.6% | 1.3% | 1.9% | 0.9% | -0.4 pp |
| 2024 | 48,250 | 1 yr | 50.0% → 50.0% | 19.2% → 19.2% | 0.5% | 0.8% | 0.3% | -0.2 pp |

#### Fit assessment: what aligns closely and where the model diverges

- **Headline Plan 5 and Plan 2 valuations align within 0.7pp on DfE RAB:** `Model v0.6.0` reproduces DfE's July 2026 Plan 5 RAB (`32.33%` vs. `33%`), Plan 2 RAB (`38.33%` vs. `39%`), Plan 5 mean borrowing (`£45,190`), Plan 5 full repayment (`52.5%` vs. `55%`), and the bottom and top Plan 5 lifetime deciles (`Decile 1`: `7.3%` vs. `8%`; `Decile 9`: `101.6%` vs. `101%`; `Decile 10`: `101.9%` vs. `102%`). ONS transfer proportions sit `3.2–3.7pp` below DfE Table 4c (`30.30%` vs. `34%` on Plan 5; `52.80%` vs. `56%` on Plan 2) because DfE uses OBR's full near-term spot-to-long-run RPI path rather than `PES (2025) 09`'s simplified `3.00% → 2.10%` schedule.
- **Middle-decile jump and steeper Year-5 S-curve (structural persistence finding):** Across Plan 5 Deciles 1–10 (Table 7B), the largest gaps appear in **Decile 5 (`+16.2pp`) and Decile 6 (`+16.7pp`, max decile gap)**, accompanied by a much steeper S-curve in the Year-5 earnings-band check (`9.5%–13.1%` vs. DfE's `39%–47%` below `£20k`, and `70.7%–94.8%` vs. `56%–79%` between `£25k` and `£45k`). Both stem from the same design choice in Sub-model 2: `82%` of individual earnings variance is permanent (`u_i`) and the `28.5%` low-attachment group remains permanently in the low-attachment regime, producing less cross-decile lifetime earnings mobility than DfE's longitudinal HMRC microsimulation.
- **Subject-specific LEO slopes track closely on direct `1:1` subjects, but Year 10 IQR is narrower:** De-trended `Y10 / Y1` ratios match LEO within `0.02` across all seven direct `1:1` subjects (Business `1.62` vs. `1.62`, Computing `1.61` vs. `1.60`, Nursing `1.12` vs. `1.13`, Economics `2.35` vs. `2.33`, Law `1.82` vs. `1.84`). Divergences arise on composite/proxy groups (Allied Health `1.49` vs. `1.33` de-trended slope; Engineering `2A`/`2B` and `4B` Int. Master's lacking course-length splits in LEO), on the systematic downward level gap against AWE-uprated `2026` LEO (`-22.4%` to `-9.7%`, caused by `LEO_2023_TO_2026_SCALAR = 0.860`), and on Year 10 dispersion (`£23.3k` vs. `£28.2k` aggregate; `£21.6k` vs. `£41.0k` Medicine) because `late_sigma_boost = 0.00` for 9 of 14 subjects.
- **Plan 2 early-career SLC outturns show expected annual-vs-monthly PAYE and balance-scale differences:** On recent `2021–2024` Plan 2 cohorts whose starting balances (`£44k–£48k`) are closest to the model's `£52k` anchor, cumulative HMRC cash repaid tracks SLC outturns within `0.2–0.8pp`. On earlier `2017–2019` cohorts (`£32k–£36k` starting balances, lower `£21k–£25k` early thresholds), SLC cumulative HMRC repayments reach `14.3%` by Year 8 (`17.1%` including direct/voluntary cash) vs. `10.0%` in `Model v0.6.0`. SLC also records a higher share making at least one HMRC payment (`45.8% → 70.8%` vs. `19.2% → 54.4%`) at a smaller average payment (`£410 → £1,560` vs. `£870 → £2,068`) because monthly PAYE captures short-term earnings spikes above `1/12th` of the threshold that an annual PAYE step smooths away.
- **Monotonic late-career profile beyond age 50:** Even after removing `+1.2%/yr` real AWE growth, the model's de-trended `16–64 / 21–30` median ratio (`1.30`) sits above GLMS `2024` (`1.24`) and rises monotonically through ages `51–60` (`1.45` de-trended; `2.02` longitudinal) with no late-career plateau or post-50 part-time dip.

#### Like-for-like caveats

- **Model-to-model benchmarks vs. administrative outturns:** Table 7B compares `Model v0.6.0` against DfE's own 40-year microsimulation forecast (which relies on confidential HMRC/SLC microdata and OBR macro paths), not realised 40-year cash outturns. Only Table 7A (LEO `2023–24` earnings) and Table 7C (SLC `2017–2024` Plan 2 early-career cash) compare against realised administrative records.
- **Population definition:** LEO covers UK-domiciled English-provider graduates in sustained UK employment (excluding zero-earners, overseas workers, and further-study-only spells); DfE's August 2026 earnings-band release filters to a simplified single-course age 22–25 subpopulation; and `Model v0.6.0` simulates the full SLC borrower pool (~29% zero-earning borrower-years in any single year).
- **Price base:** LEO `2023–24` is nominal `2023–24` tax-year pay, DfE Table 9 is in FY `2025–26` constant prices, SLC outturns are historical nominal cash, and `Model v0.6.0` is in constant `2026` prices (`+12.8%` ONS `KAB9` AWE or `+8.2%` `D7BT` CPI from `2023–24` to `2026` YTD).
- **Cross-section vs. longitudinal cohort and historical regime shifts:** LEO Years 1–10 and GLMS `2024` compare different birth cohorts in one year, whereas `Model v0.6.0` follows one cohort with `+1.2%/yr` real AWE growth. Historical Plan 2 SLC cohorts (`2017–2024`) also experienced shifting thresholds (`£21,000` in `2017–18`, jumped to `£25,000` in `2018–19`, frozen at `£27,295` during `2021–24`), temporary `2022–25` Prevailing Market Rate interest caps, and the `2020–21` COVID-19 earnings dip—none of which appear in `Model v0.6.0`'s steady-state 2026 baseline.
- **Subject granularity and horizon limit:** Open subject-level admin data in LEO covers 35 CAH2 subjects (with no 3-year vs. 4-year course-length split) and stops at Year 10 (~age 31–32). Years 11–43 rely on concave saturation, aggregate GLMS age-band checks, and DfE forecast benchmarking rather than subject-level administrative outturns.

---

## 8. Known gaps and where to pick this up

Work stopped at `Model v0.6.0` (December 2026) once the locked tables, 521-scenario ready-reckoner JSONs, and automated parity tests were green. Recommended next steps are grouped by scope:

### Code organisation (`v0.7.0`)

- **Externalise hardcoded constants in `student_finance.py` into versioned YAML configs:** Move `UNIFIED_14_SUBJECTS`, `LEO_2023_TO_2026_SCALAR`, `BASE_LOW_ATTACH_SHARE`, `LOW_ATTACH_MEAN_EMP`, `EMPIRICAL_TAKEUP_COMPLETION_FACTOR`, `PBSA_LIVING_AWAY_NON_TUITION_ANNUAL_GBP`, `T1B_*` transition caps, and utility tariffs inside `compute_student_utilities_and_grants()` into structured YAML so no silent duplicates exist alongside `config/baselines_2026.yaml` and `config/policy_scenarios.yaml`.
- **Reconcile minor duplicated logic:** Align `student_finance.py`'s blended rent London share (`16.2%` giving `£5,391.60`) with `pbsa_capital.py`'s `split_spec_london_bed_share` (`20%`), unify the utility tariff source between `student_finance.py` and `uc_living_standards.py`, and reconcile `median_years_to_clear` (`student_finance.py`) vs. `mean_repayment_years_full_repayers` (`ready_reckoner.py`).
- **Modularise `student_finance.py` (1,909 lines) and unify the repayment loop:** Optionally split `student_finance.py` into five smaller modules matching Sub-models 1–5, and extend `icr_core.py` to accept scheduled PAYE matrices so `ready_reckoner.py` and the core pipeline share one cash-flow implementation.

### Modelling additions (`v0.7.0`+)

- **February 2030 statutory RPI-to-CPIH threshold convergence toggle:** Add an explicit switch testing threshold indexation changes once RPI aligns with CPIH in February 2030, alongside the April 2027 statutory fee (`£10,050`) and Plan 5 threshold (`£26,025`) updates.
- **15-year cash `D.41` debt-interest carry schedule:** Add an explicit cash-financing memo comparing live sovereign gilt yields against the backward-looking `2.45%` nominal HM Treasury PES rate over Years 1–15.
- **Cross-pillar graduate effective marginal tax rates (EMTRs):** Link Sub-model 3 repayment schedules with Pillar 1 Universal Credit tapers (`RP-1`) and Pillar 3 mortgage protection repayments (`RP-3`, including the 11% combined ICR stacking cap) for working graduates.
- **Borrower-level IFRS 9 intrinsic-IRR option and annual anchor refresh:** Evaluate whether a borrower-level FReM par cap materially alters high-interest explorer rails (`4.00% BoE`, `Plan 2`), and refresh `UNIFIED_14_SUBJECTS` when the next DfE LEO and OfS Annual TRAC releases publish.
- **Earnings-model refinements identified by the `v0.6.0` external fit check:**
  - Rename and separate `LEO_2023_TO_2026_SCALAR` (`0.860`) into an explicit `2023–24` to `2026` ONS AWE/CPI uprating factor (`×1.1285` / `×1.0823`) multiplied by a clearly named SLC-pool calibration factor so price-base uprating and sustained-to-all-borrower pooling are not conflated.
  - Calibrate `late_sigma_boost` (or add a Year 10 IQR anchor directly alongside Year 5 IQR) across all 14 subjects—particularly Medicine (`£21.6k` vs. `£41.0k` LEO Yr 10 IQR), Economics (`£46.4k` vs. `£62.0k`), Humanities (`£18.4k` vs. `£25.7k`), and Nursing (`£15.4k` vs. `£20.2k`)—to match empirical Year 5-to-Year 10 dispersion widening.
  - Re-weight the composite LEO anchors for Allied Health (`Code 12`, currently `1.49` vs. `1.33` de-trended `Y10/Y1` slope), Sciences `4A`, and Humanities `9` directly from `data/external_benchmarks/raw/leo_2023_24.zip` inside the config build.
  - Add an explicit age-50+ earnings plateau or part-time transition dip so de-trended ages `51–60` do not rise monotonically (`1.45×` age `21–30`) above cross-sectional GLMS benchmarks (`1.24×` for `16–64` vs. `21–30`).
  - **Increase cross-decile lifetime earnings mobility (`Deciles 5–6` and Year-5 S-curve):** Replacing the permanent binary low-attachment state with a Markov transition process (allowing low-attachment and high-attachment spells to switch over the 40-year career) and lowering the `82%` permanent variance share would smooth the Decile 4-to-5 jump (`+16.7pp` max gap in Decile 6 vs. DfE Table 9) and flatten the Year-5 earnings-band full-repayment curve toward DfE's August 2026 benchmarks.
  - **Optional monthly PAYE sub-step and historical Plan 2 regime backtest:** Adding a monthly earnings-volatility adjustment would close the early-career PAYE participation gap against SLC `Table 4A` outturns, and adding a historical threshold/interest mode (`£21k–£27,295` Plan 2 thresholds and `2022–25` PMR caps) would allow strict like-for-like backtesting against the `2017–2024` SLC cohorts.
