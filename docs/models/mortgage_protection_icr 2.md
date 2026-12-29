# Mortgage Protection Income-Contingent Repayment (ICR) Model Specification

This document records the design, data, methods, and implementation state of the Mortgage Protection Income-Contingent Repayment (ICR) model in `delta-antigravity-engine` at `Model v0.6.0` (Pillar 3 engine `v0.5.0`). It is written so a future maintainer or an independent analyst working in Python, R, or Excel can understand what the model calculates, verify how the current code works, and build a broadly equivalent model from scratch.

---

## 1. Overview and build state

| Field | Current build state |
|---|---|
| Model domain | Preventative Two-Tier Mortgage Protection ICR (UK owner-occupier mortgages: Gate 1 income-shock bridge, Gate 2 refinancing-shock backstop memo, and One-Off Transitional Legacy Arrears Rescue Window) |
| Current version | `Model v0.6.0` / `Document Suite v1.1` (Pillar 3 standalone engine locked at `v0.5.0`) |
| Date | December 2026 |
| Price base | Constant 2026 prices (GBP) for reporting, with explicit 30-year nominal cash-flow schedules inside the recovery and discounting stages |
| Cohort scale | 8,700,000 UK mortgaged households in steady-state simulation (`8,710,000` UK Finance Q3 2026 stock in Table 5F); 40,000 stratified Monte Carlo paths (4,000 per income decile D1–D10); 30-year repayment horizon |
| Primary source files | `src/delta_engine/mortgage_arrears.py`, `src/delta_engine/icr_core.py`, `src/delta_engine/accounting.py`, `config/rp3_mortgage_v050.yaml`, `config/baselines_2026.yaml`, `config/policy_scenarios.yaml`, `outputs/locked_tables/DELTA_v0.5.0_RP3_Tables.md` |
| Scheduled review triggers | Next quarterly UK Finance arrears/possessions and MoJ possession releases (February 2027); next semi-annual DWP SMI release (March 2027); next MHCLG RO4 / Statutory Homelessness release; annual HM Treasury PES discount-rate circular; Bank Rate and gilt-yield repricing |

### Out of scope in the current build

- Endogenous behavioural lengthening of unemployment or claim duration caused by mortgage payment support (moral-hazard duration elasticity is not simulated inside the Weibull draw).
- Buy-to-let (BTL) landlords, second homes, equity-release lifetime mortgages, and unsecured second-charge loans.
- Regional house-price paths, local labour-market clusters, or London vs. Rest-of-UK negative-equity correlation (house-price innovations are national drift plus idiosyncratic log-normal noise).
- Explicit household-level dual-earner partner interactions, monthly PAYE intra-year earnings volatility, and HMRC Self-Assessment collection lags.
- Dynamic macroeconomic feedback from higher gilt yields rolling forward into HM Treasury's 10-year backward-looking PES discount rate (cash `D.41` carry is reported as a steady-state static memo).
- Direct cash-flow simulation of Gate 2 refinancing-shock households (scaled linearly per claim from Gate 1) or of the 12-month Mortgage Charter repossession moratorium after Month 18 (documented as a statutory sequencing boundary outside the cash-flow loop).

---

## 2. How the stages connect

The authoritative Pillar 3 engine (`v0.5.0`, Option 2B Primary Lead) runs as a four-stage sequential pipeline over one shared Common Random Number (CRN) panel of 40,000 simulated mortgaged households stratified equally across income deciles D1–D10. External UK housing, labour-market, and public-accounting parameters feed in from `config/rp3_mortgage_v050.yaml` before Stage 1 begins. Every policy variant, stress test, and interest-rate sensitivity reuses the exact same 40,000 household draws so differences between scenarios reflect policy rules rather than Monte Carlo noise.

```mermaid
flowchart LR
    EXT["External data and config/rp3_mortgage_v050.yaml"] --> S1["1. Inflows, mortgage payments and savings check"]
    S1 --> S2["2. Claim duration, earnings recovery and house prices"]
    S2 --> S3["3. Repayment and sale settlement"]
    S3 --> S4["4. Public accounts valuation, administration and break-even checks"]
```

Three smaller deterministic modules sit alongside the main 40,000-path pipeline inside `src/delta_engine/mortgage_arrears.py`: the **One-Off Transitional Legacy Arrears Rescue Window** (`Table 5F`), the **95% LTV First-Time Buyer Interest-Only vs. Full Capital-and-Interest Audit** (`Table 5E`), and the retained **legacy `v0.3.0` reconciler placeholder** (`run_mortgage_arrears_engine()`, `£0.04bn` in consolidated Table 1) plus audited `T19-04` single-case fixtures.

---

## 3. Sub-model specifications

### Sub-model 1: Inflows, mortgage payments and savings check

#### Purpose

Determine how many UK mortgaged households experience an involuntary income shock each year across income deciles D1–D10, assign each simulated household its contractual monthly mortgage payment, initial property value, senior loan-to-value (LTV) ratio, and liquid savings, and apply the waiting period, voluntary opt-in rate, and cliff-free Architecture C savings check to compute monthly advances across Months 1–18.

#### Inputs

- **Fixed empirical inputs (`config/rp3_mortgage_v050.yaml`):**
  - UK owner-occupier mortgaged stock: `8,700,000` households (`global_anchors.uk_mortgaged_households`).
  - 10-decile calibration table (`deciles` D1–D10): mortgaged-stock share (`mort_share`, summing to `1.0000`), annual involuntary income-shock hazard (`inflow_haz`, falling from `8.80%` in D1 to `3.20%` in D10; stock-weighted mean `4.60%` = `400,209` gross shocked households/year), median monthly mortgage payment (`pmt_med`, `£445` to `£1,440`) and log-normal dispersion (`pmt_sig`, `0.43` to `0.54`), median property value (`prop_val`, `£185,000` to `£680,000`), mean remaining LTV (`rem_ltv`, `0.52` to `0.63`), zero-savings share (`p_zero_sav`, `65.0%` in D1 to `7.0%` in D10), positive-savings median (`sav_pos_med`, `£1,200` to `£62,000`) with global log-normal dispersion `savings_lognorm_sigma = 1.25`, and decile Regional P75 cap (`p75_cap`, `£1,050` to `£1,750`/month).
  - Late-2026 senior mortgage interest-rate curve: `3.85%` base rate at or below `60%` LTV (`stock_mortgage_base_rate`) rising linearly by `+2.03pp` (`stock_mortgage_high_ltv_spread`) to `5.88%` at `95%` LTV.
  - Gate 2 refinancing-shock backstop memo inputs: `12,000` gross severe-arrears/possession-claim households × `55%` net eligible take-up = `6,600` annual claims.
- **Changeable policy parameters:**
  - Waiting period `wait_months` (`1` month in Option 2B lead; `0` days or `3` months in sensitivities) and linked voluntary opt-in take-up (`55%` at 0-day wait, `62%` at 1-month wait, `70%` at 3-month wait, or `100%` capacity stress).
  - Savings gate mode (`architecture_c` lead vs. `strict_6000` in Option 1), minimum savings floor (`£6,000` or `2 × monthly_mortgage`), monthly savings co-pay (`10%` of excess above floor), and statutory redundancy disregard (`£6,000` for Months 1–3 in the standalone Architecture C helper).
  - Tier 1 (`Months 1–6`: 100% contractual C&I) and Tier 2 (`Months 7–18`: `equity_backed_p85` soft cap at `1.15 × P75` unless net equity above the `£10,000` floor covers at least `110%` of cumulative advances; `m7_18_repayment_mode = full_ci` in lead vs. rejected `mandatory_io_gt85_ltv` and `blanket_io_all` sensitivities).
  - Joint Recession inflow stress multiplier (`inflow_multiplier = 1.50`).

#### Outputs

- Household sample weights `w_gross` (summing to `400,209` baseline gross shocked UK households) and post-take-up weights `w = w_gross × takeup_rate`.
- Per-path loan advance vectors: `core_adv` (up to Regional P75 per month), `upper_adv` (above Regional P75), `total_adv = core_adv + upper_adv`, `paid_months`, `is_claimant = (total_adv > 0)`.
- Senior mortgage amortisation adjustments over Months 1–18: `rp3_principal_paid` (used as the 36-month bank clawback cap and deducted from `senior_bal_0`) and `unpaid_m7_18_principal` (added to `senior_bal_0` in rejected Interest-Only sensitivities).

#### Method

1. **Stratified decile weighting:** Allocate `4,000` simulated paths to each decile `d = 1..10` (`N = 40,000`), setting each path's gross household weight to:
   $$w^{\text{gross}}_i = \frac{8,700,000 \times \text{mort\_share}_d \times \text{inflow\_haz}_d}{4,000}$$
2. **Correlated mortgage, property, LTV, and savings draws:** Draw standard normals `z_pmt`, `z_prop_ind`, `z_ltv`, `z_sav` and set `z_prop = 0.60 × z_pmt + 0.80 × z_prop_ind`. Compute clipped monthly mortgage payment `pmt` (`[£180, £10,000]`), property value `prop0` (`[£75,000, £3,000,000]`), initial LTV `clip(rem_ltv + 0.17 × z_ltv, 0.15, 0.96)`, senior balance `senior0 = prop0 × ltv0`, and zero-inflated log-normal savings `sav0`.
3. **Path-level C&I interest vs. principal split:** Compute the path senior mortgage rate `r_path = 0.0385 + 0.0203 × clip((ltv0 - 0.60) / 0.35, 0, 1)`, monthly interest `clip(senior0 × r_path / 12, 0.30 × pmt, 0.92 × pmt)`, and principal share `clip(1 - monthly_interest / pmt, 0.08, 0.70)`.
4. **Monthly waiting period and Architecture C co-pay loop (`m = 1..18`):** First reduce liquid savings by self-funding during the waiting period: `sav_rem = max(0, sav0 - wait_m × pmt)`. For each month `m` where the household's Weibull shock duration exceeds `wait_m + m - 1`:
   - Set gross monthly need `need_m = pmt` in Months 1–6; in Months 7–18, apply `equity_backed_p85` (full `pmt` if `net_eq_above_floor_0 >= 1.10 × (total_adv + pmt)`, else `min(pmt, 1.15 × p75)`).
   - Under `architecture_c`, compute `floor = max(£6,000, 2 × pmt)`, `copay_raw = 0.10 × max(0, sav_rem - floor)`, deduct `copay_m = min(need_m, copay_raw)` from `sav_rem`, and advance `adv_m = max(0, need_m - copay_raw)`.
   - Split `adv_m` into `core_m = min(adv_m, p75)` and `upper_m = max(0, adv_m - p75)`, and accumulate `rp3_principal_paid` on C&I months.

#### Out of scope in this build

- Separate household-level redundancy-pay vector inside the 40,000-path simulation (the `£6,000` 3-month redundancy disregard is implemented and unit-tested in `compute_architecture_c_monthly_advance()`, but `simulate_rp3_v050_policy()` starts `sav_rem` solely from `draws.savings_0`).
- Joint-borrower income pooling or dual-earner partial-shock modelling (represented in aggregate through the `62%` voluntary opt-in multiplier and decile-specific `shocked_earn`).
- Dedicated Monte Carlo simulation of Gate 2 refinancing-shock borrowers (scored as a per-claim linear memo in Sub-model 4).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/mortgage_arrears.py`: `compute_architecture_c_monthly_advance()` (L446–483), `_build_rp3_v050_crn_draws()` (L510–607), and Stage 1 of `simulate_rp3_v050_policy()` (L785–929).
- Uses NumPy `default_rng(20261211)` from `config/rp3_mortgage_v050.yaml`.
- **Hardcoded in Python rather than YAML:** Mortgage–property correlation (`0.60` / `0.80`), property log-normal SD (`0.24`), LTV SD (`0.17`), clipping limits (`pmt` `[180, 10000]`, `prop0` `[75000, 3000000]`, `ltv0` `[0.15, 0.96]`), LTV spread ramp `(ltv0 - 0.60) / 0.35`, and interest/principal share clips (`[0.30, 0.92]` / `[0.08, 0.70]`).

---

### Sub-model 2: Claim duration, earnings recovery and house prices

#### Purpose

Generate each simulated household's involuntary shock duration (in months), post-shock labour-market recovery path (including permanent economic inactivity and wage scarring), active undergraduate student-loan status, stochastic 30-year UK CPI path, annual property-value trajectory, and voluntary sale events.

#### Inputs

- **Fixed empirical inputs (`config/rp3_mortgage_v050.yaml`):**
  - Weibull duration shape `weibull_shape_k = 0.65` (decreasing hazard rate with spell length, reflecting long-term unemployment persistence) and decile scale parameters `weibull_lam` (`5.40` months in D1 down to `4.00` in D7 and `4.65` in D10).
  - Post-shock decile labour-market parameters: `shocked_earn` (`£15,449` in D1 to `£100,533` in D10), `wage_scar` (`6.0%` in D1 rising to `16.5%` in D10), and permanent economic inactivity share `perm_inact` (`18.0%` in D1 falling to `4.5%` in D10).
  - Undergraduate student-loan prevalence `sl_prev` (`8%` in D1 peaking at `32%` in D8, `26%` in D10) and annual voluntary property-sale hazard `vol_sale_haz` (`4.8%`/yr in D1 rising to `8.0%`/yr in D10).
  - Nominal macroeconomic evolution paths: wage growth `5.0%`/yr in Years 1–4 (`nominal_wage_growth_yr1_4`) and `3.5%`/yr from Year 5 onward (`nominal_wage_growth_yr5_plus`); annual nominal house-price drift `hpi_drift_mean = 3.0%`/yr with idiosyncratic log-normal volatility `hpi_idiosyncratic_sd = 6.5%`/yr; senior mortgage annual amortisation factor `first_charge_annual_amort_factor = 0.955` (`4.5%`/yr balance decline).
  - Stochastic annual UK CPI parameters: `cpi_target_mean = 2.0%`, `cpi_annual_sd = 1.0%`, `cpi_floor = 0.0%` (drawn from isolated RNG stream `rng_seed + 501`).
- **Changeable policy / stress parameters:**
  - Year-1 house-price crash stress `hpi_crash_yr1` (`0.00` baseline; `-0.15` in the `-15%` HPI Crash and Joint Recession stress tests).
  - Maximum repayment horizon `max_repayment_horizon_years = 30`.

#### Outputs

- Pre-drawn CRN vectors/matrices stored in `_RP3CRNCohortDraws`: `shock_duration_m` (`(40,000,)`), `perm_inact` (`(40,000,)`), `earn_y1` (`(40,000,)`), `has_sl_0` (`(40,000,)`), `sl_rem_years` (`(40,000,)`), `z_hpi` (`(40,000, 30)`), `u_sale` (`(40,000, 30)`), and `cpi_path` (`(40,000, 30)`).
- Evolved annual nominal earnings `earn`, property value `prop_val`, and senior mortgage balance `senior_bal` across Years `t = 1..30`.

#### Method

1. **Shock spell duration:** Draw uniform `u_dur` on `(0, 1)` and invert the Weibull survival function $S(t) = \exp(-(t / \lambda_d)^k)$:
   $$\text{shock\_dur}_i = \lambda_d \left(-\ln u_i\right)^{1 / 0.65}$$
2. **Post-shock earnings and student-loan status:** Mark `perm_inact[i] = True` with probability `perm_inact_d` (setting Year-1 and all subsequent earnings to `£0`). For returning earners, draw log-normal Year-1 earnings centred on `shocked_earn_d × (1 - wage_scar_d)` with mean-preserving SD `0.22`. From Year 2 onward, compound `earn` deterministically at `5.0%`/yr (Years 2–4) and `3.5%`/yr (Years 5–30). Draw active undergraduate student-loan status (`sl_prev_d`) with remaining term `sl_rem_years` drawn uniformly from integers `6..18`.
3. **House prices and senior debt evolution:** At each year `t = 1..30`, update property value via geometric Brownian motion with idiosyncratic shock:
   $$V_{i,t} = V_{i,t-1} \cdot \exp\!\left(\left(0.030 - \frac{0.065^2}{2}\right) + 0.065\,z^{\text{HPI}}_{i,t}\right)$$
   If `t == 1` and `hpi_crash_yr1 != 0`, multiply $V_{i,1}$ by `(1 + hpi_crash_yr1)`. Multiply the remaining senior first-charge mortgage balance by `0.955` each year (after subtracting `rp3_principal_paid` at entry).
4. **Stochastic UK CPI draw:** Independently draw `cpi_path[i, t] = max(0.0, Normal(0.020, 0.010))` across all `(40,000, 30)` path-years on stream `rng_seed + 501`.

#### Out of scope in this build

- Subsequent unemployment spells, second income shocks, or individual earnings volatility after Year 1 (once returned to work, individual earnings grow smoothly at the national nominal wage path).
- Age-specific mortality or retirement step-down inside the 30-year repayment horizon (unlike the HE student loan engine, surviving balances at Year 30 settle against property equity on eventual sale or estate transfer rather than cancelling on death).
- Serial correlation across years in house-price shocks (`z_hpi`) or macro-correlated CPI paths (each path draws independent annual CPI values around `2.0%`).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/mortgage_arrears.py` (`_build_rp3_v050_crn_draws()` at L510–607 and annual evolution block inside `simulate_rp3_v050_policy()` at L960–974).
- **Hardcoded in Python rather than YAML:** Post-shock Year-1 earnings log-normal SD (`0.22`), student-loan remaining years integer range (`rng.integers(6, 19)`), and CPI RNG seed offset (`+501`).
- Note that `cpi_path` is drawn independently per `(path, year)` rather than as a shared macro path across households; because every path is averaged over 40,000 draws, the cohort mean effective interest rate converges tightly to `1.79%` nominal (`mean(min(0.0245, max(0, Normal(0.020, 0.010))))`).

---

### Sub-model 3: Repayment and sale settlement

#### Purpose

Simulate year-by-year nominal interest accrual, progressive HMRC Real Time Information (RTI) income-contingent repayments (with the `11%` combined undergraduate-ICR stacking cap), voluntary property-sale equity recovery, `36-month` senior-bank principal clawback on negative-equity sales, non-recourse write-offs, and Year-30 registered second-charge terminal settlement across all 40,000 paths.

#### Inputs

- Starting tiered balances `bal_core` and `bal_upper`, `rp3_principal_paid`, and `paid_months` from Sub-model 1.
- Annual `earn`, `prop_val`, `senior_bal`, `has_sl_0`, `sl_rem_years`, `u_sale`, and `cpi_path` from Sub-model 2.
- **Changeable policy parameters (`config/rp3_mortgage_v050.yaml`):**
  - Interest-rate rules: Option 2B charges `min(2.45% PES, cpi_t)` on both core and upper balances (mean effective rate `1.79%`); Option 2A and Option 3 charge `0.00%` on core (`<= P75`) and `min(2.45%, cpi_t)` on upper (`> P75`). Passing `interest_rate_override` disables the stochastic CPI cap (used by the Self-Financing Spread solver and the `4.50%` Live SMI comparator).
  - Progressive HMRC RTI schedule: `0%` up to `£24,500` (`rti_base_threshold_gbp`), `3%` on `£24,500` to `£45,000` (`rti_rate_band1`), `6%` above `£45,000` (`rti_rate_band2 = rti_rate_band3 = 0.06` in Option 2B; `8%` above `£60,000` in Option 3; `4%` flat in Option 1), with all three thresholds uprated annually at `threshold_uprating_rate = 2.5%`.
  - Combined undergraduate-ICR stacking cap: `icr_combined_ug_stacking_cap = 11%` minus `ug_student_loan_rate = 9%`, strictly throttling RP-3 RTI deductions to `2.0%` on all earnings above the base threshold whenever an active undergraduate student loan is present (`t <= sl_rem_years`).
  - Property-sale waterfall parameters: `property_sale_cost_frac = 3.0%` (`2.5%` logged as sensitivity), inviolable `borrower_equity_floor_gbp = £10,000`, and `clawback_window_months = 36` (`clawback_enabled = True` in lead; toggled `False` in stress comparisons).

#### Outputs

- Annual nominal cohort inflow schedules (`£m`, length `30`): `annual_rti_m`, `annual_equity_m`, `annual_clawback_m`, plus active-book schedules `annual_active_loans` and `annual_active_balance_m`.
- Per-path present values (`pv_rti_path`, `pv_eq_path`, `pv_cb_path`, `pv_negeq_wo_path`, `pv_cb_saved_path`, `pv_wo_y30_path`), clearance year `clearance_yr`, active years `active_years`, and write-off indicator `had_writeoff`.

#### Method

For each year $t = 1, \dots, 30$ over active claimants (`bal_core + bal_upper > £10^{-6}`):

1. **Interest accrual:** Apply `r_core_t = min(r_core_cap, cpi_t)` to `bal_core` and `r_upper_t = min(r_upper_cap, cpi_t)` to `bal_upper` (or constant override rate when `interest_rate_override` is set).
2. **HMRC RTI deduction:** Uprate thresholds by `(1 + 0.025)^(t - 1)`. If `has_sl_0` and `t <= sl_rem_years`, compute throttled repayment `0.02 × max(0, earn - t1)`; otherwise apply progressive bands `r_b1`, `r_b2`, `r_b3`. In Year 1 only, prorate RTI due by `y1_work_frac = clip(1 - max(0, paid_months - 12) / 12, 0, 1)` for spells extending beyond 12 months. Cap payment at total accrued balance and reduce `bal_core` and `bal_upper` pro rata.
3. **Voluntary sale equity waterfall and 36-month clawback:** For remaining balances not yet sold where `u_sale[:, t - 1] < vol_sale_haz`:
   $$\text{avail\_eq}_{i,t} = \max\!\left(0,\; V_{i,t}(1 - 0.030) - S_{i,t} - £10,000\right), \qquad \text{eq\_paid}_{i,t} = \min\!\left(B_{i,t},\; \text{avail\_eq}_{i,t}\right)$$
   If `raw_shortfall = max(0, B - eq_paid) > 0`, `clawback_on` is `True`, and `t <= 3`, recover `cb_paid = min(raw_shortfall, rp3_principal_paid)` from the senior lender. Write off any remaining `negeq_wo = max(0, raw_shortfall - cb_paid)` on a non-recourse basis and close the account.
4. **Year-30 registered second-charge settlement:** For any claimant still carrying a balance after Year 30, settle against Year-30 available equity above `3.0%` sale costs and the `£10,000` borrower equity floor (`term_eq_paid`), writing off only the insufficient-equity shortfall (`term_wo_30`). No forced sale occurs during occupation; Year 30 acts as the terminal valuation horizon for eventual sale, remortgage, or estate transfer.

#### Out of scope in this build

- Monthly compounding and monthly HMRC RTI Variable Direct Debit collection timing (modelled at annual discrete steps).
- Separate modelling of the DWP Direct Earnings Attachment (DEA) enforcement backstop or borrower non-compliance/arrears on RTI repayments.
- Voluntary lump-sum early overpayments by borrowers outside property sales, or remortgage refinancing events separated from the combined `vol_sale_haz` hazard.

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/mortgage_arrears.py` (`compute_rp3_rti_repayment()` at L486–507 and Stage 2 of `simulate_rp3_v050_policy()` at L931–1044).
- **Separate loop from `icr_core.py`:** Unlike the legacy `v0.3.0` placeholder (`run_mortgage_arrears_engine()`), the authoritative `v0.5.0` engine does not call `icr_core.py :: simulate_icr_cohort()` because `icr_core.py` accepts only a single scalar `icr_marginal_rate`, has no Core/Upper balance split, and has no 36-month senior-bank clawback.
- **No FReM par cap on high-interest sensitivities:** `simulate_rp3_v050_policy()` computes `frem_rab_pct = 100.0 - tot_pv_pct` directly without capping present value at par (`min(outlay, pv)`). On Option 2B (`1.79% < 2.45%`) this is non-binding (`5.57%` RAB), but on sensitivities where borrower interest exceeds `2.45%` (`Self-Financing Spread` at `3.45%` and `Live SMI` comparator at `4.50%`), it reports negative ex-admin RAB (`-9.66%` and `-32.88%`) in Table 5C.

---

### Sub-model 4: Public accounts valuation, administration and break-even checks

#### Purpose

Discount dated nominal recoveries under HM Treasury `PES (2025) 09` FReM (plus provisions and Green Book STPR sensitivities), partition gross lending into ONS `F.4` financial assets and `D.99` capital transfers, price IT capital and operational administration under HM Treasury Green Book (October 2026) Optimism Bias, compute steady-state loan stock and indicative live-gilt `D.41` carry, and evaluate quarantined Ledger 2 Temporary Accommodation break-even hurdles while enforcing `£0.0m` unverified credits in Ledger 1.

#### Inputs

- Cohort cash-flow totals, active loan years (`steady_state_active_loans` and `pv_active_loan_years_weighted`), and `annual_active_balance_m` from Sub-model 3.
- **Discount curves (`config/rp3_mortgage_v050.yaml`):**
  - Primary FReM budgeting rate: `2.45%` nominal (`pes_2025_09_nominal_discount_rate`).
  - General-provisions sensitivities: `3.64%` nominal short-term (`pes_2025_09_provisions_st_rate`) and `4.22%` nominal medium-term (`pes_2025_09_provisions_mt_rate`).
  - Economic / Social CBA memo only: Green Book (Oct 2026) real STPR `3.0%` converted to nominal Fisher rate `(1.030 × 1.020) - 1 = 5.06%`.
- **Green Book IT CapEx, administration, and TA benchmarks (`green_book_costs`):**
  - Years 0–2 one-off IT CapEx (`CDEL`): `£40.0m` Base, `+100%` Managed OBC (`£80.0m`), `+200%` Unmitigated Upper (`£120.0m`), linear `10`-year software lifecycle amortisation memo (`£4.0m` / `£8.0m` / `£12.0m` per year); `+54%` works-duration upper memo (`24` to `37` months).
  - Operational RDEL admin: `£60.00`/claim origination and `£38.00`/active-loan-year servicing (benchmarked to SLC ARA 2025–26 `£35.26` cash RDEL / `£38.30` total DEL), uplifted by `+20%` Managed OBC and `+41%` Unmitigated Upper.
  - Hard Dual-Ledger Firewall: `ledger_1_unverified_ta_credit_gbp_m = 0.0` and `smi_unverified_admin_offset_gbp_m = 0.0`.
  - MHCLG 2025/26 RO4 TA cost hurdles (Ledger 2 memo only): `£19,500` 1-year whole-of-government net marginal TA cost (`£2,609.0m` / `~133,800` average TA households), `£10,987` 1-year LA-only net cost, and `£39,000` 2-year modal family stay.
  - Indicative late-2026 live gilt yield memo defaults (hardcoded in Python): `4.5%` to `5.3%`, midpoint `4.75%`.

#### Outputs

- **Table 5 (`RP3PolicySimResult` + `RP3GreenBookOBSchedule` + `RP3SteadyStateStockAndGiltCarry`):** Gross outlay (`£599.8m`), `F.4` asset (`£566.4m`, `94.43%`), ex-admin `D.99` `RAME` impairment (`£33.4m`, `5.57%`), PV RDEL admin (`£41.1m` Base / `£49.3m` Managed OBC), 10-year IT amortisation memo (`£4.0m` / `£8.0m`), Gate 1 all-in net fiscal cost (`£78.5m` Base / `£90.7m` Managed OBC), Gate 2 memo (`£4.7m` Managed OBC across `6,600` claims), Dual-Gate total (`£95.3m` Managed OBC), steady-state active stock (`1,103,484` loans, `£6.28bn` gross, `£5.93bn` `F.4`), indicative `D.41` carry (`£185.6m/yr`), and Ledger 2 TA break-even counts/shares (`4,650` / `3.98%` 1-yr WoG; `8,252` / `7.07%` LA-only; `2,325` / `1.99%` 2-yr modal).
- **Tables 5A–5D:** 10-decile distributional matrices (Option 2B and Option 2A), Green Book OB schedule, 17-row policy/stress sensitivity matrix (including Self-Financing Spread solver `3.45%` / `+100 bps`), and economic incidence decomposition (`63.2%` civic infrastructure, `36.7%` borrower protection RAB, `0.1%` post-clawback residual lender exposure).

#### Method

1. **Present-value recovery and ex-admin RAB:** Discount annual nominal RTI, voluntary-sale equity, and bank-clawback inflows by $(1 + d)^{-t}$ at `d = 0.0245` (or sensitivity rate):
   $$\text{PV\_Recovery\_\%} = 100 \times \frac{\text{PV}_{\text{RTI}} + \text{PV}_{\text{Equity}} + \text{PV}_{\text{Clawback}}}{\text{Gross Outlay}}, \qquad \text{FReM RAB\_\%} = 100 - \text{PV\_Recovery\_\%}$$
   In `partitioned` ONS mode, `F.4 = Gross Outlay × (PV_Recovery_% / 100)` and `D.99 = Gross Outlay − F.4`.
2. **All-in cohort fiscal cost:** Combine ex-admin loan RAB, cohort-PV origination and servicing admin (where servicing is discounted at `2.45%` PES over active loan-years, then multiplied by `1.20` for Managed OBC or `1.41` for Upper), and `1/10th` of one-off IT CapEx:
   $$\text{All-In Managed OBC} = \text{Loan RAB} + 1.20 \times \left(\text{Orig}_{\text{base}} + \text{Serv}_{\text{PV,base}}\right) + \frac{2.00 \times \text{IT}_{\text{base}}}{10}$$
3. **Steady-state loan stock and live-gilt `D.41` carry memo:** Sum `annual_active_balance_m` across Years `1..30` to obtain steady-state gross active stock (`£6.28bn`), multiply by `total_pv_pct / 100` for `F.4` balance-sheet stock (`£5.93bn`), and multiply gross stock by `max(0, 0.0475 - mean_effective_core_rate)` (`2.96pp`) for indicative cash `D.41` carry (`£185.6m/yr`).
4. **Gate 2 memo and Ledger 2 TA break-even:** Scale Gate 1 outlay, RAB, and Managed PV admin by `6,600 / annual_claims` (excluding IT CapEx) for Gate 2. Divide Gate 1 Managed OBC all-in cost (`£90.7m`) by each RO4 TA unit cost (`£19,500`, `£10,987`, `£39,000`) to derive break-even prevented placements and shares of Gate 1 claims.

#### Out of scope in this build

- Multi-year transition ramp of the steady-state loan stock from Year 1 (`£0.60bn`) to Year 30 (`£6.28bn`) inside the `v0.5.0` tables (a 10-year stacked cash-flow schedule exists only in the legacy `v0.3.0` engine).
- Devolved Barnett consequentials calculation inside `mortgage_arrears.py` (computed separately in `src/delta_engine/fiscal_reconciler.py` on the legacy `v0.3.0` placeholder, confirming `< £2.3m/yr` (`neg`) even if scored England-only, with `£0.00` loan `RAME` clawback).
- Explicit IFRS 9 annual revaluation gains/losses when PES rates change from year to year.

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/mortgage_arrears.py`: `compute_steady_state_stock_and_gilt_carry()` (L744–782), `compute_green_book_ob_schedule()` (L1234–1330), `solve_self_financing_spread()` (L1343–1396), `compute_subsidy_incidence()` (L1415–1451), and `export_rp3_v050_locked_tables()` (L2147–2842).
- **Cohort-PV vs. steady-state cash admin:** `all_in_managed_m` (`£90.7m`) uses cohort-PV admin (`£49.3m` Managed OBC) rather than steady-state cash RDEL admin (`£58.7m` Managed OBC), a `£9.4m/yr` timing difference disclosed explicitly in Table 5B.
- **Hardcoded defaults and table literals:** `live_gilt_low = 0.045`, `live_gilt_high = 0.053`, `live_gilt_midpoint = 0.0475` (L749–751); Table 5B row multipliers `1.20` and `1.41` (L2302–2308); and Table 5D UC LHA counterfactual `£11,400` (L2528).

---

**Separate linked modules in `src/delta_engine/mortgage_arrears.py`**

- **One-Off Transitional Legacy Arrears Rescue Window (`compute_transitional_legacy_arrears_cohort()`, L1663–1759, Table 5F):** Deterministic stock module anchored directly to UK Finance Q3 2026 (`76,080` homeowner arrears across `8.71m` stock) and MoJ Q3 2026 (`5,637` E&W claims). Applies `55%`/`35%` Central (`36,196` households, `£426.8m` gross, `£53.3m` Managed OBC) and `70%`/`50%` Upper Stress (`47,608` households, `£567.1m` gross, `£70.5m` Managed OBC) take-up with a conservative `8.00%` stressed ex-admin RAB and `£528.00`/claim Managed OBC admin (`+20%` on `£120` origination + `£320` PV servicing).
- **95% LTV First-Time Buyer Amortisation Audit (`compute_io_vs_ci_borrower_audit()`, L1536–1629, Table 5E):** Exact 360-month amortisation calculation at `5.88%` comparing uninterrupted full C&I against forced Months 7–18 IO on UK (`£280k` home, `£266k` loan) and London (`£466k` home, `£442.7k` loan) 95% LTV FTBs (`£3,750` UK / `£6,242` London pure extra lifetime bank interest; `+£20.76/mo` UK / `+£34.54/mo` London permanent Month 19–360 payment hike).
- **Legacy `v0.3.0` Reconciler Placeholder & `T19-04` Fixtures (`L57–426`):** `run_mortgage_arrears_engine()` (`config/policy_scenarios.yaml :: mortgage_levers`: `20,000` court-claim cohort, `N = 10,000` via `icr_core.py`, `£125.7m` gross outlay, `£40.3m` / `£0.04bn` net PSNB) remains wired into `src/delta_engine/fiscal_reconciler.py` (L85, L178–180) so consolidated Table 1 preserves exact parity with `RP-3` Table 4.2's modular funding pathways (`£90.7m − £40.3m = +£50.4m` / `+£0.05bn` incremental difference noted in `DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md` §5). Meanwhile, `fiscal_reconciler.py` (L418–420) pulls Ledger 2 break-even percentages (`3.98%` PES, `8.44%` STPR) directly from `get_cached_rp3_v050_suite()`.

---

## 4. Specification vs. current code (`v0.6.0`)

| Sub-model | Clean specification boundary | Current code layout (`v0.6.0`) | Hardcoded constants currently in Python (not YAML) |
|---|---|---|---|
| 1. Inflows, mortgage payments and savings check | Standalone cohort intake and Architecture C gate builder reading all distributions from YAML | `_build_rp3_v050_crn_draws()` (L510–607), `compute_architecture_c_monthly_advance()` (L446–483), and Stage 1 of `simulate_rp3_v050_policy()` (L785–929) in `mortgage_arrears.py` | Mortgage–property correlation (`0.60`/`0.80`), property SD (`0.24`), LTV SD (`0.17`), clipping bounds (`pmt` `[180, 10000]`, `prop0` `[75000, 3000000]`, `ltv0` `[0.15, 0.96]`), LTV spread ramp `(ltv0 - 0.60) / 0.35`, interest/principal share clips (`[0.30, 0.92]` / `[0.08, 0.70]`), fallback take-up defaults (`0.55`/`0.62`/`0.70`) |
| 2. Claim duration, earnings recovery and house prices | Standalone shock-spell, labour-recovery, HPI, and CPI panel generator | Second half of `_build_rp3_v050_crn_draws()` (L549–607) plus annual evolution lines (L960–974) in `mortgage_arrears.py` | Year-1 post-shock earnings log-normal SD (`0.22`), student-loan remaining years integer draw `rng.integers(6, 19)`, CPI RNG stream offset (`rng_seed + 501`), Year-1 RTI proration formula `clip(1 - max(0, paid_months - 12)/12, 0, 1)` |
| 3. Repayment and sale settlement | Single shared ICR repayment and secured-waterfall loop across pillars | Standalone 30-year loop inside `simulate_rp3_v050_policy()` (L931–1044) plus helper `compute_rp3_rti_repayment()` (L486–507); legacy `v0.3.0` engine calls `icr_core.py :: simulate_icr_cohort()` separately | Balance tolerance (`1e-6`, `1e-9`), write-off flag threshold (`1e-4`), `compute_rp3_rti_repayment()` default thresholds/rates (`24500`, `45000`, `60000`, `0.03`/`0.06`/`0.11`/`0.09`), uncapped `100.0 - tot_pv_pct` RAB formula |
| 4. Public accounts valuation, administration and break-even checks | Separate valuation, Green Book OB, stock/carry, and table exporter modules | Valuation block inside `simulate_rp3_v050_policy()` (L1046–1195) plus `compute_steady_state_stock_and_gilt_carry()` (L744), `compute_green_book_ob_schedule()` (L1234), `solve_self_financing_spread()` (L1343), `compute_subsidy_incidence()` (L1415), `export_rp3_v050_locked_tables()` (L2147) | Live-gilt carry defaults (`0.045`, `0.053`, `0.0475`), bisection bracket (`hi = 0.0800`, `tol_m = 0.05`, `max_iter = 30`), Table 5B literal OB multipliers (`1.20`, `1.41`), Table 5D UC LHA counterfactual (`£11,400`), residual-lender scalar `principal_amort_share_of_ci_payment` (`0.185` in YAML) instead of path-level `monthly_prin_share_path` |
| Linked modules & reconciler bridge | Single authoritative Pillar 3 feed into `fiscal_reconciler.py` | Transitional legacy (`L1663–1759`), FTB audit (`L1536–1629`), and legacy `v0.3.0` engine (`L154–426`) all live inside `mortgage_arrears.py`; `fiscal_reconciler.py` mixes `v0.3.0` (`£0.04bn` PSNB) with `v0.5.0` Ledger 2 break-even hurdles | Legacy `v0.3.0` earnings (`31_500`), AR(1) (`rho = 0.78`, `sigma_e = 0.16`, `u_i` SD `0.36`), property (`265_000`, `[110k, 750k]`), employment curve (`0.46 + 0.13*t`, cap `0.84`), and `15%` shared-ICR admin synergy in `fiscal_reconciler.py` (L88) |

### Why pragmatic build choices were made

- **Dedicated `v0.5.0` loop alongside retained `v0.3.0` engine:** Upgrading Pillar 3 from a 20,000-household post-arrears court-claim cohort (`v0.3.0`) to a 10-decile preventative 40,000-path engine (`v0.5.0`) required tiered Core/Upper balances, stochastic CPI interest caps, progressive 3%/6% RTI with an 11% student-loan stacking cap, and a 36-month bank principal clawback—features not supported by `icr_core.py`. Retaining `run_mortgage_arrears_engine()` in the same file preserved backward compatibility with `T19-04` fixtures and avoided unreviewed drift in Pillars 1, 2, and 4 locked tables.
- **Common Random Numbers (`_RP3CRNCohortDraws`) built once per suite:** Generating all 40,000 household paths and 30-year HPI/sale/CPI matrices once allows `run_rp3_v050_suite()` to evaluate 17 policy variants, stress tests, and the 30-iteration Self-Financing Spread solver in a few seconds with zero Monte Carlo jitter between arms.
- **Standalone deterministic modules for Table 5E and Table 5F:** The 95% LTV FTB amortisation audit requires exact 360-month penny-accurate annuity schedules, and the One-Off Transitional Legacy Arrears Rescue Window applies directly to UK Finance Q3 2026 published band counts (`76,080` accounts); keeping both deterministic makes every line of Tables 5E and 5F auditable in a spreadsheet.

---

## 5. Data sources

| Dataset / Circular | Publisher | Vintage | Used in sub-model(s) | Notes and caveats |
|---|---|---|---|---|
| Mortgage Arrears and Possessions Update (Q3 2026) | UK Finance | 12 Nov 2026 | 1, Table 5F, Table 7A | Anchors UK homeowner mortgaged stock (`8.71m`; `8.70m` in steady-state draws), homeowner arrears `>= 2.5%` (`76,080`, `0.87%`) across all four severity bands (`26,560` / `13,220` / `8,060` / `28,240`), and quarterly homeowner possessions (`1,150`; `690` BTL excluded). |
| Mortgage and Landlord Possession Statistics (Q3 2026) | Ministry of Justice | Nov 2026 | 1 (Gate 2), Table 5F | Anchors England & Wales quarterly possession funnel (`5,637` claims, `4,096` orders, `3,459` warrants, `1,122` bailiff repossessions, `52.0` weeks median) and `12,000` gross Gate 2 refinancing-shock backstop. |
| Support for Mortgage Interest Statistics to May 2026 | DWP | 29 Sep 2026 | 4, Table 7B | GB active SMI caseload (`~14,000` in quarter to May 2026; `87%` UC, `11%` PC, `<1%` ESA), `<36,000` cumulative households since April 2018, `£73/wk` mean / `£68/wk` median loan. Granular tables hosted on Stat-Xplore rather than static GOV.UK spreadsheets. |
| DWP Annual Report and Accounts 2024–25 & `SI 2023/226` | DWP / Legislation | 2025 / 2023 | 1, 3, 4 | SMI cash outlay comparator (`£46.4m` across `~14,500` active loans in 2024–25 ARA), `3`-month UC waiting rule, abolition of zero-earnings rule, `3.66%` SIR calculation rate, and `4.50%` compounding loan rate. |
| Statutory Homelessness in England: April to June 2026 | MHCLG | 26 Nov 2026 | 4, Table 7C | England TA stock (`136,280` total; `86,840` with children; `49,440` adult-only; `51,920` nightly-paid self-contained; `11,640` B&B) and owner-occupier/shared-ownership homelessness duties (`A4P` + `A4R`: `1,200` Q2 2026; `4,580` trailing 4Q). Note 10 folds mortgage repossession into `Other reasons or not known`. |
| Revenue Outturn (`RO4`) Housing Services | MHCLG | 2025–26 | 4 | Unit TA costs for quarantined Ledger 2 break-even checks: `£19,500` 1-yr whole-of-gov net (`£2,609.0m` across `~133,800` avg TA households; `£2,930m` gross incl. `£1.78bn` nightly-paid/B&B; `£1,470m` LA net), `£10,987` LA-only net, and `£39,000` 2-yr modal family stay. |
| English Housing Survey (`2025–26`), ASHE, HBAI & Wealth and Assets Survey (Round 8) / FCA Financial Lives | MHCLG / ONS / DWP / FCA | 2025–26 | 1, 2 | Calibrates the 10-decile registry (`mort_share`, `pmt_med`, `prop_val`, `rem_ltv`, `p_zero_sav`, `sav_pos_med`, `shocked_earn`, `vol_sale_haz`, `p75_cap`) in `config/rp3_mortgage_v050.yaml`. |
| Labour Force Survey (`UNEM01 SA`, Oct 2026) & DWP UC Survival | ONS / DWP | Oct 2026 | 1, 2 | Calibrates decile `inflow_haz` (`8.80%` to `3.20%`), Weibull shape `k = 0.65` and scales (`4.00` to `5.40` months), `wage_scar`, and `perm_inact`. |
| Bank of England Effective Interest Rates & Gilt Yields | Bank of England / DMO | Late 2026 | 1, 4, Table 5E | Effective stock mortgage rate (`3.85%` at `<=60%` LTV rising to `5.88%` at `95%` LTV), `2.00%` BoE/OBR CPI target (`1.00pp` annual SD), and `4.5%–5.3%` (`4.75%` midpoint) indicative gilt yields. |
| `PES (2025) 09` Discount Rates, `CBG 2026–27` & Green Book | HM Treasury | Effective Mar / Oct 2026 | 3, 4 | Financial-instrument discount rate (`2.45%` nominal), provisions sensitivities (`3.64%` / `4.22%`), real STPR (`3.0%` / `2.5%`), and Optimism Bias uplifts (`+100%`/`+200%` IT CapEx; `+20%`/`+41%` operational admin; `+54%` works duration). |
| Student Loans Company Annual Report and Accounts `2025–26` | SLC | 2026 | 4 | Operational servicing benchmark (`£35.26` cash RDEL / `£38.30` total DEL per active borrower), anchoring RP-3's `£38.00`/active-loan-year base servicing cost. |
| HM Treasury Mortgage Charter & FCA `MCOB 13` / `PS24/2` | HM Treasury / FCA | 2023–2026 | 1, Sequencing Note | 12-month voluntary repossession moratorium (`~97%` UK market coverage) stacking after Month 18 (`30` months total) and 48-hour Lender Verification Token / tailored forbearance framework. |

---

## 6. Key assumptions and sensitivities

| Assumption | Sub-model | Approximate effect | Basis (`[A]`–`[E]`) | Notes / when to revisit |
|---|---|---|---|---|
| Voluntary opt-in take-up (`62%` at 1-month wait; `55%` at 0-day; `70%` at 3-month) | 1 | High on gross outlay and admin: `100%` eligible take-up lifts claims from `116,797` to `188,382` (`£599.8m` to `£967.5m` outlay; `£90.7m` to `£141.3m` Managed OBC) while keeping ex-admin RAB unchanged (`5.57%`) | `[D]` | Represents dual-earner self-absorption and opt-in friction without benefit-stigma deterrence. Revisit after pilot enrolment data or if automatic lender referrals raise take-up. |
| Exogenous Weibull spell durations (`k = 0.65`, `λ = 4.00–5.40` months) | 1, 2 | Moderate to high: longer average spells raise mean advance above `£5,136` (`6.6` months), lifting outlay and steady-state active stock | `[C]` / `[D]` | Assumes zero endogenous claim lengthening (moral hazard). Revisit in `v0.7.0` with a `+15%` / `+25%` spell-duration sensitivity. |
| Stochastic annual UK CPI cap (`min(2.45% PES, max(0, N(2.0%, 1.0%)))`) averaging `1.79%` nominal | 2, 3, 4 | Large on ex-admin RAB: drives `~5.5pp` of Option 2B's `5.57%` ex-admin RAB (dropping the core rate to `0.00%` in Option 2A triples ex-admin RAB to `17.08%`, `£102.5m`; uncapping to `3.45%` eliminates net cost) | `[B]` / `[C]` | Captures asymmetry of the CPI cap below `2.45%`. Revisit when HM Treasury updates `PES` nominal rates as post-2022 gilt yields roll into the 10-year average. |
| Year-30 terminal settlement against property equity (`3.0%` sale cost, `£10,000` floor) | 3 | Very high on recovery: keeps Option 2B full nominal repayment at `99.9%` (`98.8%` even under `-15%` HPI crash) because `55.2%` of total PV recovery comes via property equity rather than RTI (`39.3%`) | `[B]` / `[C]` | Reflects a registered HM Land Registry second charge settling on eventual sale or estate transfer without forced occupation sales. Revisit if a statutory 30-year debt cancellation (like student loans) were substituted. |
| National house-price drift (`+3.0%/yr`, `6.5%` idiosyncratic SD) and senior amortisation (`4.5%/yr`) | 2, 3 | Low in benign baseline; moderate in crashes: a `-15%` Year-1 HPI crash lifts ex-admin RAB from `5.57%` to `6.40%` (`+£5.0m` Managed OBC), or `6.52%` without the 36-month bank clawback | `[C]` | Tested via `-15%` HPI crash and Joint Recession (`1.5×` inflow + `-15%` HPI -> `£139.5m` Managed OBC). Revisit with regional/high-LTV correlated crashes in `v0.7.0`. |
| SLC-benchmarked operational servicing (`£38`/active loan/yr) + Green Book OB (`+20%` Managed / `+41%` Upper) | 4 | High: civic infrastructure (`£49.3m` PV RDEL + `£8.0m` IT amort = `£57.3m`) accounts for `63.2%` of Option 2B's `£90.7m` Managed OBC net fiscal cost | `[B]` | Unmitigated Upper OB lifts all-in net cost from `£90.7m` to `£103.3m`. Revisit once HMRC RTI Variable Direct Debit and HM Land Registry API build tenders are priced. |
| Primary discount rate `2.45%` nominal PES (`2025`) `09` vs. provisions / STPR curves | 4 | Very large on headline RAB: switching discount rate on identical Option 2B cash flows lifts ex-admin RAB from `5.57%` (`2.45%` PES) to `14.14%` (`3.64%`), `17.77%` (`4.22%`), and `22.51%` (`5.06%` nominal STPR CBA memo) | `[A]` | Statutory FReM requires `2.45%` for financial instruments; STPR is strictly a separate Economic CBA memo. |
| Gate 2 refinancing-shock linear scaling (`6,600` claims from `12,000` gross) | 1, 4 | Small (`£33.9m` outlay; `£4.7m` Managed OBC) | `[D]` | Scales Gate 1 per-claim outcomes linearly without modelling higher LTVs or older arrears among refinancing-shock borrowers. |
| Hard Dual-Ledger Firewall (`£0.0m` Ledger 1 TA and SMI admin credits) | 4 | Conservative protection: keeps all `£90.7m` Managed OBC fully funded in Ledger 1 regardless of how many TA placements are actually prevented | `[A]` | External MHCLG/UK Finance checks in Section 7 confirm why unverified TA credits must stay strictly quarantined in Ledger 2. |

---

## 7. Checks and reference outputs

Automated verification is maintained under `tests/` and run with `pytest` (`73/73` repo-wide checks passing at `Model v0.6.0`, including `18/18` dedicated Pillar 3 checks in `tests/test_rp3_v050.py` and `T19-04`/`T19-05` penny-level controls in `tests/test_t19_regression.py`):

- **Calibration & gate invariants (`tests/test_rp3_v050.py`, Tests 1–3):** Verifies decile `mort_share` and `ftb_share` each sum to `1.0000 ± 1e-9`; verifies Architecture C eliminates the `£16,001` UC savings cliff (`<= £0.20` step across `£650`–`£2,000`/mo mortgages) and applies the `£6,000` 3-month redundancy disregard in Months 1–3; verifies the `11%` combined UG-ICR stacking cap throttles RP-3 strictly to `2.0%` whenever a `9%` student loan is active.
- **Valuation, Green Book OB, Dual-Ledger Firewall & stress invariants (`tests/test_rp3_v050.py`, Tests 4–12, 17–18):** Verifies Option 2B ex-admin RAB (`5.57%`) sits strictly below Option 2A (`17.08%`); verifies the Self-Financing Spread solver converges within `£0.5m` of `£0.0m` at `3.45%` (`+100 bps`, breaching the `2.00%` CPI target); reconciles IT CapEx (`£40m`/`£80m`/`£120m`) and RDEL admin OB (`+20%`/`+41%`) to `£0.1m`; asserts `ledger_1_ta_credit_m == 0.0` and `smi_unverified_admin_offset_m == 0.0`; verifies 36-month bank clawback reduces `-15%` HPI crash RAB (`6.52% → 6.40%`), Joint Recession stays bounded (`175,195` claims, `£139.5m` Managed OBC, `98.8%` full repay), Table 5E FTB amortisation identities hold to `£0.02`, Table 5F UK Finance bands sum to `76,080`, and steady-state stock (`1,103,484 × £5,690 = £6.28bn`, `F.4 = £5.93bn`, `D.41 = £185.6m/yr`) reconciles exactly.
- **Publication parity & T19 regression (`tests/test_rp3_v050.py` Tests 13–16; `tests/test_t19_regression.py`):** Verifies byte-for-bit CRN determinism, `DELTA_v0.5.0_RP3_Tables.md` v1.3 formatting hygiene, 8 dual-output PP-3 charts and JSON specs, `RP-3`/`PP-3`/`PB-3A`–`PB-3D` parity, and exact penny parity on `HH-02` voluntary-sale waterfall (`£2,000.00` recovery), `HH-01` post-April 2023 SMI comparator, and IFRS 9 / ONS 3-way controls.

### Reference outputs (`Model v0.6.0` / Pillar 3 `v0.5.0`)

All figures below are taken verbatim from `outputs/locked_tables/DELTA_v0.5.0_RP3_Tables.md` (`N = 40,000`, CRN seed `20261211`, constant 2026 prices, `2.45%` nominal `PES (2025) 09` primary discount rate unless stated).

| Scenario or Sensitivity (Tables 5, 5C and 5F) | Annual Claims | Gross Outlay (£m) | Mean Rate (%) | Ex-Admin RAB (%) | Ex-Admin RAB (£m) | Managed All-In Cost (£m) | Full Repay (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Option 2B Primary Lead (1m Wait, 62% Take-Up, 2.45% PES <= CPI) | 116,797 | 599.8 | 1.79 | 5.57 | +33.4 | +90.7 | 99.9 |
| Option 2B + Gate 2 Refinancing Backstop (Dual-Gate Combined) | 123,397 | 633.7 | 1.79 | 5.57 | +35.3 | +95.3 | 99.9 |
| Option 2A Sensitivity (Tiered 0.00% Core and 2.45% Upper) | 116,797 | 599.8 | 0.00 | 17.08 | +102.5 | +159.1 | 99.9 |
| Option 1 Low-Strict (<£6k Gate, M7–12 P75, 4% Flat) | 85,326 | 374.6 | 1.79 | 5.62 | +21.1 | +67.4 | 99.9 |
| Option 3 Universal 0-Day (55% Take-Up, Uncapped, 3/6/8%, Tiered) | 147,841 | 620.5 | 0.00 | 16.79 | +104.2 | +171.5 | 99.9 |
| Capacity Stress: Option 2B at 100% Eligible Take-Up | 188,382 | 967.5 | 1.79 | 5.57 | +53.9 | +141.3 | 99.9 |
| Self-Financing Spread (PES +100 bps, Uncapped) | 116,797 | 599.8 | 3.45 | -9.66 | -57.9 | 0.0 | 99.9 |
| CBA Memo: Option 2B at Green Book STPR (3.0% Real / 5.06% Nom) | 116,797 | 599.8 | 1.79 | 22.51 | +135.0 | +192.3 | 99.9 |
| Stress: -15% Year-1 HPI Crash (With / Without 36m Clawback) | 116,797 | 599.8 | 1.79 | 6.40 / 6.52 | +38.4 / +39.1 | +95.7 / +96.3 | 98.8 |
| Stress: Joint Recession (1.5x Inflow + -15% Year-1 HPI Crash) | 175,195 | 899.8 | 1.79 | 6.40 | +57.6 | +139.5 | 98.8 |
| Transitional Legacy Window: Central / Upper (One-Off 12m) | 36,196 / 47,608 | 426.8 / 567.1 | 1.79 | 8.00 | +34.1 / +45.4 | +53.3 / +70.5 | — |
| Memo: Live SMI Structural Comparator (3m Wait, 4.50%, 0% RTI) | 69,017 | 348.7 | 4.50 | -32.88 | -114.6 | -68.0 | 99.9 |

*Steady-state stock and reconciler note:* Option 2B stabilises at `1,103,484` active loans (`£5,690` mean active balance, `£6.28bn` gross active loan stock, `£5.93bn` `F.4` asset, indicative `D.41` carry `£185.6m/yr` at `4.75%` gilt midpoint minus `1.79%` mean accrual). Consolidated Table 1 retains the legacy `v0.3.0` reconciler placeholder (`20,000` claims, `£125.7m` gross outlay, `£40.3m` PSNB); absorbing the `+£50.4m` (`+£0.05bn`) incremental difference leaves `Portfolio A+` (`-£0.79bn`) and `Portfolio B` (`-£0.53bn`) firmly in Year 5 Stability Rule surplus.

### External 2026 empirical benchmarks

Official 2026 external benchmarks were fetched via `scripts/check_mortgage_model_fit.py` into `data/external_benchmarks/raw/` (gitignored, downloaded `2026-12-28`, all 9 raw files returning `HTTP 200`), with the 30-row extracted summary saved to `data/external_benchmarks/mortgage_model_fit_summary_v0.6.0.csv`.

#### Table 7A — Mortgaged stock, arrears bands and possessions vs. UK Finance Q3 2026 (`12 Nov 2026`)

*Basis:* UK Finance *Mortgage Arrears and Possessions Update — Q3 2026* (`AP2` and `AP4` tables, UK first-charge homeowner mortgages; buy-to-let stock `1.90m`, BTL arrears `8,170` / `0.43%`, and BTL possessions `690` are excluded from RP-3).

| Benchmark Metric | Model v0.6.0 (Pillar 3 v0.5.0) | UK Finance Q3 2026 | Difference or Ratio | Scope and Alignment Note |
|---|---:|---:|---:|---|
| UK Homeowner Mortgaged Stock | 8,700,000 (steady-state); 8,710,000 (Table 5F) | 8,710,000 | -10,000 (-0.11%) | Minor 10k vintage drift between steady-state draw and Table 5F |
| Gross Annual Shocked Households vs. Arrears >= 2.5% Share | 400,209 (4.60% of stock) | 76,080 (0.87% of stock) | 5.29x share | Different concepts: involuntary labour shocks vs. point-in-time >=2.5% arrears |
| Gate 1 Annual Preventative Claims vs. Arrears >= 2.5% Stock | 116,797 (100% cap: 188,382) | 76,080 | 1.54x arrears stock | RP-3 intervenes at Month 2 pre-arrears before accounts reach >=2.5% arrears |
| Arrears Band 2.5% to 5.0% (Table 5F Baseline) | 26,560 | 26,560 (0.30%) | 0 | Exact 1:1 lock in `rp3_mortgage_v050.yaml` |
| Arrears Band 5.0% to 7.5% (Table 5F Baseline) | 13,220 | 13,220 (0.15%) | 0 | Exact 1:1 lock in `rp3_mortgage_v050.yaml` |
| Arrears Band 7.5% to 10.0% (Table 5F Baseline) | 8,060 | 8,060 (0.09%) | 0 | Exact 1:1 lock in `rp3_mortgage_v050.yaml` |
| Severe Arrears Band Over 10.0% (Table 5F Baseline) | 28,240 | 28,240 (0.32%) | 0 | Exact 1:1 lock (also informs legacy v0.3.0 20,000 court-claim cohort) |
| One-Off Transitional Legacy Rescue (Table 5F) | 36,196 Central / 47,608 Upper | 76,080 stock | 47.6% to 62.6% of stock | Direct cure window targeted at the 76,080 existing arrears stock |
| UK Homeowner Possessions (Quarterly / Annualised / Trailing 4Q) | 1,150 qtr / 4,600 ann | 1,150 qtr / 4,600 ann / 4,760 trailing 4Q | Trailing 4Q +160 (+3.5%) | Total Q3 2026 possessions incl. 690 BTL = 1,840; Q3 homeowner level unchanged QoQ, -17% YoY |

*Why Gate 1 claims (`116,797`) exceed the `76,080` arrears stock:* UK Finance's `76,080` (`0.87%`) is a **point-in-time stock** of accounts that have already accumulated at least `2.5%` of total mortgage balance in unpaid arrears (roughly 5–8 missed payments on a typical mortgage). By contrast, RP-3 Gate 1 targets **preventative pre-arrears inflows** after a 1-month waiting period—catching households during Months 2–7 of an involuntary income shock who would otherwise drain credit cards, seek temporary lender forbearance, sell under distress, or accumulate arrears without ever crossing the `2.5%` balance threshold. The `76,080` arrears stock maps directly onto the separate **One-Off Transitional Legacy Arrears Rescue Window** (`Table 5F`: `36,196`–`47,608` rescued accounts) and informs Gate 2 (`12,000` gross / `6,600` net claims).

#### Table 7B — Active caseload, take-up and advance size vs. DWP SMI Statistics to May 2026 (`29 Sep 2026`)

*Basis:* DWP *Support for Mortgage Interest Statistics, May 2018 to May 2026* (GB: England, Scotland, Wales; DWP hosts granular tables on Stat-Xplore rather than static GOV.UK spreadsheets, so headline series are parsed directly from the official HTML statistical bulletin).

| Benchmark Metric | Model v0.6.0 (Option 2B Lead / Table 5C SMI) | DWP SMI to May 2026 | Ratio or Comparison | Structural Explanation |
|---|---:|---:|---:|---|
| Active Caseload / Steady-State Active Loans | 116,797 new/yr; 1,103,484 steady-state active | ~14,000 in payment (Q to May 2026; -2% vs Nov 2025) | 8.3x inflows; 78.8x active book | RP-3 has no UC/PC benefit gateway and pays full C&I; Table 5B cites 2024–25 ARA (~14,500 loans / £46.4m) vs. ~14,000 in May 2026 |
| Table 5C "Live SMI Structural Comparator" Volume | 69,017 simulated claims/yr (£348.7m outlay) | ~14,000 active (<36,000 cumulative Apr 2018–May 2026) | 4.9x real active SMI | Table 5C applies 70% voluntary opt-in and `<£6k` savings gate rather than real UC/PC benefit eligibility and historical low SMI take-up |
| Mean Weekly and Monthly Advance Size | £179.62/wk (£778.34/mo; £5,136 over 6.6m) | £73/wk mean (£316/mo); £68/wk median (£295/mo) | 2.46x mean; 2.64x median | UC SMI averages £77/wk (£334/mo) and PC SMI £45/wk (£195/mo); SMI pays interest-only at 3.66% SIR capped at £200k/£100k, whereas RP-3 pays full C&I |
| Qualifying Benefit Mix | Working-age mortgaged stock (D1–D10; no benefit gateway) | UC 87% (12,000); PC 11% (1,600); ESA <1% (60); JSA/IS 0 | Structural scope difference | Even after April 2023 UC reforms (3m wait, in-work access), total GB SMI caseload fell to ~14,000 |
| Cumulative Reach (8 Years Apr 2018 to May 2026) | 116,797/yr (RP-3 Gate 1) | <36,000 over 8 years (~4,500/yr gross inflow) | ~26x SMI avg annual inflow | Illustrates the gulf between narrow means-tested SMI and universal pre-arrears liquidity |

#### Table 7C — Quarantined Ledger 2 TA break-even hurdles vs. MHCLG Statutory Homelessness Q2 2026 (`26 Nov 2026`)

*Basis:* MHCLG *Statutory Homelessness in England: April to June 2026* (`StatutoryHomelessness_EnglandTimeSeries_Apr-Jun2026_202606.ods`, sheets `TA1`, `TA2`, `A2P_TOTAL`, `A2R_TOTAL`, `A4P`, `A4R`, and `Notes`). All TA savings remain strictly `£0.0m` in Ledger 1.

| Benchmark Metric | Model v0.6.0 (Gate 1 Managed OBC £90.7m / Table 5F) | MHCLG England Q2 2026 (30 Jun 2026 / Trailing 4Q) | Share or Ratio | Sense-Check Note |
|---|---:|---:|---:|---|
| England Temporary Accommodation Total Stock | ~133,800 avg TA HHs (£2,609m / £19,500 in Table 5D) | 136,280 (30 Jun 2026); 135,162 trailing 4Q avg | +2,480 (+1.9%) above RO4 avg | Record high: 86,840 with children (178,690 children), 49,440 adult-only |
| High-Cost TA Subsets (Nightly-Paid Self-Contained and B&B) | £1.78bn RO4 nightly-paid/B&B spend memo | 51,920 nightly-paid self-contained (38.1%); 11,640 B&B (8.5%) | 63,560 combined high-cost TA | 35,420 families in nightly-paid SC; 1,750 families in B&B (920 > 6 wks) |
| England Owner-Occupier / Shared-Ownership Duties (`A4P` + `A4R`) | Not directly modelled | 1,200 Q2 2026 (670 prev + 530 rel); 4,580 trailing 4Q | FY 2024–25 was 4,300 | All causes combined; ODS Note 10 folds `mortgage repossession` into `Other reasons or not known` (1,470 prev + 990 rel in Q2 2026) |
| Gate 1 Break-Even: 1-Yr Whole-of-Gov TA (£19,500) | 4,650 cases (3.98% of claims) | 136,280 TA stock; 4,580/yr Eng. owner-occ duties | 3.41% of TA stock; 101.5% of Eng. owner-occ duties | Equals ~98%–101% of current annual UK homeowner possessions (4,600–4,760/yr) |
| Gate 1 Break-Even: 2-Yr Modal Family TA (£39,000) | 2,325 cases (1.99% of claims) | 86,840 TA families; 4,760 trailing 4Q UK possessions | 2.68% of TA families; 48.8% of UK 4Q possessions | Much more achievable if prevented cases are families facing multi-year TA stays |
| Gate 1 Break-Even: 1-Yr LA-Only TA (£10,987) | 8,252 cases (7.07% of claims) | 136,280 TA stock; 4,760 trailing 4Q UK possessions | 6.06% of TA stock; 1.73x UK 4Q possessions | Exceeds current annual UK possessions under benign 2026 conditions |
| Transitional Legacy Rescue Break-Even (Central £53.3m / Upper £70.5m) | 2,731 (7.55%) to 3,616 (7.59%) at £19,500 | 4,760 trailing 4Q UK possessions | 57.4% to 76.0% of UK 4Q possessions | 2-yr modal family hurdle is 1,366 (3.77%) Central to 1,808 (3.80%) Upper |

#### Fit assessment: what aligns closely and where the model diverges

- **Exact UK Finance Q3 2026 stock calibration on Table 5F (with minor 10k steady-state offset):** Table 5F's four arrears bands (`26,560`, `13,220`, `8,060`, `28,240`, sum `76,080`), `8.71m` homeowner stock, and `1,150` quarterly homeowner possessions match the official 12 November 2026 UK Finance PDF with zero discrepancy. Steady-state `global_anchors.uk_mortgaged_households` sits `10,000` (`-0.11%`) lower at `8,700,000`, and trailing 4-quarter UK homeowner possessions (`4,760`) sit `3.5%` above the simple Q3 annualised figure (`4,600`).
- **Large—and structurally expected—gap between RP-3 and real DWP SMI, but Table 5C's SMI comparator overstates live SMI volume:** Option 2B's mean monthly advance (`£778.34/mo` / `£179.62/wk` full C&I) is `2.46×` DWP's May 2026 mean SMI payment (`£73/wk` / `£316/mo`) and `2.64×` the median (`£68/wk` / `£295/mo`), which is consistent with paying full capital-and-interest mortgages without a `£200k`/`£100k` cap or `3.66%` SIR ceiling. However, the **"Live SMI Structural Comparator"** row in Table 5C simulates `69,017` annual claims (`£348.7m` outlay)—nearly `5×` the actual `~14,000` active GB SMI caseload (`£46.4m` cash outlay in 2024–25 ARA)—because `run_rp3_v050_suite()` models it by overriding `option_1_low_strict` with a 3-month wait, `70%` opt-in, and `<£6k` savings gate rather than imposing UC/PC benefit means-testing and SMI's observed low take-up.
- **Ledger 2 TA break-even hurdles are demanding in benign 2026 conditions, validating the Dual-Ledger Firewall:** Although `4,650` prevented 1-year whole-of-government TA placements looks small as a share of RP-3 claims (`3.98%`) or England's `136,280` TA stock (`3.41%`), external 2026 benchmarks show that **current UK homeowner possessions are only `4,600`–`4,760/year`** and **total English owner-occupier/shared-ownership statutory homelessness duties from all causes combined are only `4,580/year`** (`A4P` + `A4R` trailing 4Q). Clearing the `£90.7m` Managed OBC cost via 1-year TA savings alone during a low-possession period is therefore unlikely unless prevented distress sales also avoid downstream private-rented evictions into TA or prevent 2-year modal family stays (`2,325` break-even cases, `48.8%` of UK 4Q possessions). This strongly reinforces why Ledger 1 credits strictly `£0.0m` in TA savings.
- **Unreconciled `v0.3.0` vs. `v0.5.0` feed into consolidated Table 1:** `fiscal_reconciler.py` still adds the legacy `v0.3.0` placeholder (`£40.3m` PSNB across `20,000` claims) into consolidated Table 1 rather than Option 2B (`£90.7m` Gate 1 / `£95.3m` Dual-Gate), while simultaneously reading `v0.5.0`'s `3.98%` / `8.44%` break-even percentages for Ledger 2.

#### Like-for-like caveats

- **Geography mismatch:** UK Finance and RP-3 Option 2B cover the **United Kingdom** (`8.71m` homeowner mortgages); DWP SMI covers **Great Britain** (excluding Northern Ireland); and MHCLG Statutory Homelessness and RO4 TA figures cover **England only** (~84% of UK population).
- **Flow vs. point-in-time stock:** RP-3 Gate 1 (`116,797`) is an **annual inflow of new preventative claims**, whereas UK Finance's `76,080` arrears, DWP's `~14,000` SMI loans in payment, and MHCLG's `136,280` TA households are **point-in-time stocks** (comparable to RP-3's `1,103,484` steady-state active loan book, not annual claims).
- **MHCLG reason-code aggregation:** MHCLG does not publish a standalone "mortgage repossession" column in `A2P_TOTAL` or `A2R_TOTAL` (Note 10 folds it into `Other reasons or not known`), so `A4P` + `A4R` owner-occupier/shared-ownership duties (`4,580/yr`) serve as an upper-bound all-cause proxy for owner-occupier homelessness presentations in England, while omitting former homeowners who sell under distress into the private rented sector before later entering homelessness.
- **DWP SMI data availability and vintage:** DWP's September 2026 release reports `~14,000` active SMI loans to May 2026 (rounded to nearest 1,000 in the HTML bulletin; granular breakdowns live on Stat-Xplore), whereas `rp3_mortgage_v050.yaml` Table 5B cites `~14,500` loans and `£46.4m` cash outlay from the earlier 2024–25 DWP Annual Report and Accounts.

---

## 8. Known gaps and where to pick this up

Work stopped at `Model v0.6.0` (Pillar 3 engine `v0.5.0`, December 2026) once `DELTA_v0.5.0_RP3_Tables.md`, all 8 PP-3 charts, the 6 Pillar 3 PDFs, and all `18/18` Pillar 3 `pytest` invariants were green. Recommended next steps are grouped by scope:

### Code organisation (`v0.7.0`)

- **Wire Option 2B (`v0.5.0`) directly into `fiscal_reconciler.py` and retire the `v0.3.0` placeholder:** Replace `run_mortgage_arrears_engine()`'s `£0.04bn` placeholder in consolidated Table 1 with `Option 2B` (`£0.091bn` Gate 1 / `£0.095bn` Dual-Gate Managed OBC, with an explicit 10-year stock/cash ramp and Barnett boundary check), keeping `reproduce_t19_04_hh02_fixture()` and `evaluate_post_april_2023_smi_comparator()` cleanly isolated as `T19-04` regression fixtures.
- **Externalise hardcoded constants in `mortgage_arrears.py` into `config/rp3_mortgage_v050.yaml`:** Move the mortgage–property correlation (`0.60`/`0.80`), property/LTV/earnings SDs (`0.24`, `0.17`, `0.22`), clipping ranges, student-loan remaining years (`6..18`), live-gilt carry defaults (`4.5%`–`5.3%`, `4.75%`), Table 5B OB multipliers (`1.20`, `1.41`), and Table 5D LHA counterfactual (`£11,400`) into YAML. Also reconcile `uk_mortgaged_households` (`8,700,000` vs. `8,710,000`) and Table 5B SMI caseload (`14,500` ARA vs. `14,000` May 2026).
- **Align FReM par-cap and stale comments:** Decide whether Table 5C's high-interest sensitivities (`Self-Financing Spread` `3.45%` and `Live SMI` `4.50%`) should enforce `accounting.py`'s FReM max-rate rule `effective_rate = max(intrinsic_rate, pes_frem_rate)` so they do not report negative RAB (`-9.66%` / `-32.88%`), and clean up stale `2.5% CPI` comment strings in `mortgage_arrears.py` (L433) and `tests/test_rp3_v050.py` (L12) where YAML actually uses `2.0%` BoE/OBR CPI.
- **Wire redundancy pay into the cohort loop and use path-level principal shares in incidence:** Draw household statutory redundancy pay inside `_build_rp3_v050_crn_draws()` so `redundancy_disregard_gbp` (`£6,000` for Months 1–3) operates inside the 40,000-path simulation as well as `compute_architecture_c_monthly_advance()`, and replace the global `0.185` scalar in `compute_subsidy_incidence()` with path-level `rp3_principal_paid / total_adv`.
- **Modularise `mortgage_arrears.py` (2,842 lines):** Split into focused modules (`rp3_cohort.py`, `rp3_repayment.py`, `rp3_valuation.py`, `rp3_tables.py`, and `rp3_legacy_t19.py`) matching Sub-models 1–4.

### Modelling additions (`v0.7.0`+)

- **Endogenous duration / moral-hazard sensitivity:** Add a `+15%` and `+25%` Weibull scale (`weibull_lam`) sensitivity testing how longer claim spells under 100% C&I support affect mean advance, steady-state loan stock, and Managed OBC net cost.
- **Regional house-price and negative-equity stress:** Replace uniform national HPI drift with regional / high-LTV first-time buyer strata (London, South East, North East, devolved nations) and correlated macro CPI/HPI paths so recession negative-equity tails and 36-month bank clawback savings are tested under realistic spatial clustering.
- **Dedicated Gate 2 refinancing-shock microsimulation and realistic SMI comparator:** Simulate Gate 2's `12,000` refinancing-shock households with their own LTV and arrears distribution instead of linear per-claim scaling from Gate 1, and add a benefit-gated UC/PC eligibility filter (plus empirical take-up rate) to Table 5C's `Live SMI` row so it calibrates to DWP's `~14,000` active caseload (`£46.4m` outlay) rather than `69,017` claims (`£348.7m`).
- **Dynamic live-gilt `D.41` roll-in schedule:** Model the multi-year transition of HM Treasury's 10-year backward-looking PES rate as higher 2023–2026 gilt yields roll in, showing how floating borrower accrual rises smoothly toward the UK CPI cap and how net cash `D.41` carry evolves over Years 1–15.
- **Cross-pillar EMTR and Ledger 2 distress-sale linkage:** Link Sub-model 3 RTI repayments with Pillar 1 Universal Credit tapers (`55%`) and Pillar 2 student loans (verifying the `11%` combined ICR cap across real graduate-homeowner deciles), and quantify distress-sale spillover pathways into private-rented evictions separately from direct mortgage-repossession TA entries.
