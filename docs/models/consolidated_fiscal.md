# Consolidated Fiscal and Tax Aggregation Model Specification

This document records the design, data, methods, and implementation state of the consolidated UK fiscal aggregation, tax-funding, and public-sector balance-sheet engine (`src/delta_engine/fiscal_reconciler.py`, `src/delta_engine/tax_funding.py`, `src/delta_engine/accounting.py`, and `src/delta_engine/schemas.py`) in `delta-antigravity-engine` at `Model v0.6.0`. Note that the repository does not contain a single `fiscal_model.py` file; cross-pillar reconciliation, tax portfolio validation, and fiscal-rule assessment are split across those four modules. This note is written so a future maintainer or an independent analyst working in Python, R, or Excel can trace how Pillars 1–3 combine into one UK Exchequer ledger, verify every accounting identity, and build a broadly equivalent model from scratch.

---

## 1. Overview and build state

| Field | Current build state |
|---|---|
| Model domain | Consolidated UK Public Finances, Tax Funding Portfolios (`RP-4`), Dual-Ledger Firewall, and HM Treasury Fiscal Rules (`Stability` and `Investment` / `PSNFL`) |
| Current version | `Model v0.6.0` / `Document Suite v1.1` |
| Date | December 2026 |
| Price base | Constant 2026 prices (GBP), with real sovereign gilt interest (`2.2%` real on Track B transition gilts; `2.05%` real consolidated gilt on SPTSA `S.11001`) |
| Forecast horizon | `50` annual periods (Years `1–50`), summarised at scorecard horizons `(1, 5, 10, 15, 20, 25, 50)` plus Standalone HE 5-year (`F1`) and 50-year (`F2`) scorecards |
| Active funding lead | `portfolio_a_plus` (`Portfolio A+`: `£33.00bn`/yr mature yield; `£8.54bn` Year 1; zero Basic/Higher/Additional IT, Employee NICs, or VAT rises); co-lead `portfolio_b` (`£32.70bn`); England-only lean benchmark `portfolio_a` (`£27.50bn`) |
| Primary source files | `src/delta_engine/fiscal_reconciler.py`, `src/delta_engine/tax_funding.py`, `src/delta_engine/accounting.py`, `src/delta_engine/schemas.py`, `config/baselines_2026.yaml`, `config/policy_scenarios.yaml`, `config/tax_packages_2026.yaml` |
| Scheduled review triggers | Spring 2027 OBR Economic and Fiscal Outlook; annual HM Treasury Consolidated Budgeting Guidance (`CBG`) and `PES` circulars; annual HMRC Ready Reckoner and Tax Gap statistics; ONS March 2027 balance-sheet incorporation of the `SI 2026/1175` Plan 2 loan revaluation |

### Out of scope in the current build

- Full baseline UK public-finances forecasting (Project DELTA models **incremental policy deltas** relative to the enacted 2026 baseline rather than projecting total UK receipts, spending, or debt levels from scratch).
- Dynamic macroeconomic general-equilibrium feedback (GDP multipliers, inflation feedback, Bank Rate responses, or endogenous labour-supply shifts from higher marginal tax or benefit-taper rates).
- Explicit cash `D.41` sovereign gilt debt-interest carry on non-SPTSA `PSNI` and `D.99` capital transfers (only Track B transition gilts, `S.11001` SPTSA debt, and Option T1-B trailing `D.41` drag accrue interest inside `PSCBD`).
- Consolidated UK-wide `PSND` and `PSNW` stock trajectories across all pillars combined (currently computed explicitly inside `he_standalone_50yr_df`, whereas `ledger1_50yr_df` tracks cumulative post-tax `PSNB` / `PSNFL` delta).
- Individual household microsimulation of tax incidence across all 9 measures in `Portfolio A+` (tax incidence is tracked at portfolio-level statutory rules, e.g. `basic_rate_it_impact == False`, plus the static `GraT`/`Non-GraT` split in Pillar 2).
- Crediting unverified preventative savings or HMO-release gains inside primary fiscal headroom (strictly quarantined in Ledger 2 with `£0.0bn` credited in Ledger 1).

---

## 2. How the stages connect

`run_full_delta_pipeline()` in `src/delta_engine/fiscal_reconciler.py` executes the four upstream pillar engines (`uc_living_standards.py`, `pbsa_capital.py`, `student_finance.py`, and `mortgage_arrears.py`), applies mechanical cross-pillar synergies and explicit `+19.86%` devolved RDEL Barnett consequentials to produce 50-year pre-tax `PSCBD` and `PSNI` vectors, passes those vectors into `run_tax_funding_engine()` (`tax_funding.py`) to apply one non-overlapping tax portfolio and Track A/B gilt financing rules, and evaluates HM Treasury's Stability and Investment fiscal rules via `assess_hmt_fiscal_rules()` (`accounting.py`).

```mermaid
flowchart LR
    P1["Pillar 1: UC, Essentials and Appliances (RP-1)"] --> S1["1. Cross-pillar budget aggregation"]
    P2HE["Pillar 2: HE Loans, Grants and T1-B (RP-2)"] --> S1
    P2PBSA["Pillar 2: SPTSA S.11001 Capital (RP-2)"] --> S1
    P3["Pillar 3: Mortgage Protection ICR (RP-3)"] --> S1
    S1 --> S2["2. Funding options and tax-base incidence"]
    S2 --> S3["3. Fiscal rules and public-sector balance sheet"]
    S1 -. "Quarantined (£0.0bn in Ledger 1)" .-> L2["Ledger 2: Conditional prevention pathways"]
```

---

## 3. Sub-model specifications

### Sub-model 1: Cross-pillar budget aggregation

#### Purpose

Aggregate annual incremental recurrent (`PSCBD`), net capital (`PSNI`), and financial-asset (`F.4`) flows across Pillar 1 (`RP-1`), Pillar 2 Higher Education and SPTSA (`RP-2`), and Pillar 3 Mortgage Protection (`RP-3`) into one UK-consolidated pre-tax Exchequer ledger without double-counting, while keeping Ledger 1 fiscal budgeting strictly quarantined from Ledger 2 prevention pathways and Green Book STPR economic CBA memos.

#### Inputs

- **Upstream pillar outputs (called dynamically inside `run_full_delta_pipeline()`):**
  - **Pillar 1 (`uc_living_standards.py`):** Steady-state marginal recurrent `PSCBD` (`£26.37bn`/yr), Hub retrofit CapEx (`£0.274bn`/yr in Years `1–4` only), Appliance ICR `D.99` PSNI (`£0.065bn`/yr) and `F.4` financial asset (`£0.052bn`/yr), plus mechanical first-round VAT memo (`-£1.8bn`/yr net of `35%` financing-drag haircut, never credited in Ledger 1).
  - **Pillar 2 HE (`student_finance.py`):** Net RDEL grants and utilities (`Choice B` incremental Direct Uni Grants `+£1.921bn`/yr, net living/utility grants, and Rail 1 Starter Pack Voucher `+£0.160bn`/yr), net student-loan `D.99` RAME saving (`-£0.99bn`/yr vs. Plan 5 ONS `D.99`), `F.4` loan origination, and Hybrid Option T1-B 9-year transition (`D.99` PSNI `£5.19bn` cumulative, `1.5%` RDEL admin `£0.130bn`, and trailing `D.41` modified interest drag).
  - **Pillar 2 SPTSA (`pbsa_capital.py`):** 50-year consolidated `S.11001` `pbsa_pscbd_bn` (incorporating `2.05%` consolidated gilt interest after eliminating the `40 bps` NLF margin and PIM `P.51c` depreciation), `pbsa_psni_bn` (`CapEx + LifecycleDraw − P.51c`), `gross_capex_bn`, and `cumulative_beds` (`150k` → `1,020k`).
  - **Pillar 3 Mortgage (`mortgage_arrears.py`):** Legacy reconciler placeholder (`run_mortgage_arrears_engine(cfg)`, `~£0.04bn`/yr PSNB: `£0.009bn` RDEL admin/servicing + `£0.031bn` `D.99` RAME) alongside `get_cached_rp3_v050_suite()["ob_2b"]` (`3.98%` PES / `8.44%` STPR Ledger 2 break-even hurdles).
- **Phase-in vectors and devolved boundary parameters:**
  - `uc_phase = [0.65, 0.85, 0.95, 1.00...]`, `sf_phase = [0.65, 0.85, 1.00...]`, `mort_phase = [0.60, 0.90, 1.00...]`.
  - Devolved Barnett comparability multiplier: `devolved_barnett_multiplier = 0.1986` (`19.86%`, `config/baselines_2026.yaml`), applied to England-only incremental HE RDEL grants (`include_rdel_barnett_in_pscbd = True`).
  - Ledger 2 MHCLG RO4 English Temporary Accommodation ceiling: `mhclg_ro4_english_ta_spend_cap_bn = £2.93bn`.

#### Outputs

- 50-year pre-tax Exchequer vectors (`pre_tax_pscbd_50`, `pre_tax_psni_50`, `f4_assets_50`, `pbsa_asset_add_50`).
- Standalone Higher Education ONS/OBR scorecards (`he_standalone_50yr_df`, 5-year `he_standalone_f1_df`, and 50-year `he_standalone_f2_df`).
- Year-10 cross-pillar interaction table (`interactions_df`) and full `barnett_reconciliation_audit` dictionary.
- Quarantined Ledger 2 multi-horizon table (`ledger2_horizons_df`, with `credited_in_ledger1_bn == 0.0` at every horizon).

#### Method

1. **Cross-pillar mechanical synergies (strictly negative = cost saving):**
   - **PBSA utility-grant synergy:** As SPTSA beds scale from `150k` (Year 1) to `1,020k` (Year 9+), each placed student moves from PRS 19°C utility grant (`£863.10`/yr) to SPTSA Band A/B utility grant (`£445.57`/yr), saving `£417.52`/bed/yr (`-£0.426bn`/yr at full estate).
   - **Shared ICR administrative platform synergy:** `15%` saving on RP-3 mortgage origination and servicing administration (`~-£0.0014bn`/yr).
2. **Explicit UK RDEL Barnett consequentials (`19.86%`):** Applied strictly to incremental England-only HE RDEL grants:
   $$\text{Barnett}_y = 0.1986 \times \left(\Delta\text{UniGrants}_y + \max\!\left(0,\; \text{LivingUtilRail1}_y - \text{PBSAUtilSynergy}_y\right) + \text{T1BAdmin}_y\right)$$
   At Year 5, this adds **`+£1.014bn`** (`£0.382bn` Choice B Uni Grants + `£0.630bn` net living/utility incl. `£0.032bn` Rail 1 Starter Pack + `£0.003bn` T1-B admin). Student loan `D.99`/`RAME` (including Rail 2) and `S.11001` SPTSA PWLB CapEx do not trigger RDEL Barnett.
3. **Zero double-counting and strict `PSCBD + PSNI == PSNB` verification:**
   - Intra-sector PWLB `F.4` and `40 bps` `D.41` NLF spread on SPTSA are eliminated inside `pbsa_capital.py` before consolidation (`-£0.306bn`/yr realised saving in Year 10).
   - PIM `P.51c` depreciation (`+P.51c` in `PSCBD`, `-P.51c` in `PSNI`) cancels identically to `£0.0bn` in `PSNB`.
   - `verify_psnb_identity()` asserts `|(PSCBD + PSNI) − PSNB| <= 1e-9` at every year `1..50`.
4. **Dual-Ledger Firewall (`ledger1_unverified_offset_credit() == Decimal("0.00")`):** Ledger 2 models five conditional pathways (NHS avoidable spend, Justice/HMCTS, LA Temporary Accommodation strictly capped at `<= £2.93bn` MHCLG RO4, Labour-hub exits, and child-poverty lifecycle gains) across Low (`0.35×`), Central (`1.00×`), and High (`1.55×`) multipliers, reaching `-£17.1bn` Central (`-£26.5bn` High, TA capped at `£2.87bn`) by Year 50 — with **`£0.0bn`** ever credited in Ledger 1.

#### Out of scope in this build

- Direct inclusion of Pillar 3's upgraded `Option 2B` (`116,797` claims, `£90.7m` Managed OBC all-in cost) inside the live `fiscal_reconciler.py` loop (the reconciler retains the legacy `£0.04bn` placeholder to preserve locked Table 1 parity; absorbing the `+£0.05bn` delta leaves Portfolio A+ at `-£0.79bn` in Year 5).
- Explicit devolved Barnett scoring on RP-1 UC (GB statutory perimeter) or RP-3 Mortgage Protection (GB SMI-equivalent perimeter; England-only upfront admin Barnett would be `~£1.0m`/yr = `neg`).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/fiscal_reconciler.py :: run_full_delta_pipeline()` (L66–582) and `src/delta_engine/accounting.py` (`consolidate_intra_public_transfers()` at L270, `ledger1_unverified_offset_credit()` at L310, `verify_psnb_identity()` at L319).
- **Hardcoded phase-in and Ledger 2 constants:** `uc_phase`, `sf_phase`, `mort_phase` (L105–107), `0.15` shared-ICR synergy (L97), and Ledger 2 exponential/logistic maturity rates (`8.0`, `7.0`, `6.0`, `5.5`, `0.22`, `16.0` at L398–402) are hardcoded in Python rather than YAML.

---

### Sub-model 2: Funding options and tax-base incidence

#### Purpose

Validate and score switchable UK tax portfolios from a single non-overlapping registry of 14 post-Autumn-Budget-2026 measures, enforce zero double-counting of any underlying tax base (`Anti-Defect Rule #6`), and compute phased annual net tax receipts after behavioural response haircuts.

#### Inputs

- **Unified tax registry (`config/tax_packages_2026.yaml`, `14` measures across `10` distinct `tax_base_id` keys):**
  - Each measure specifies `static_yield_bn`, `behavioural_haircut` (`20%` or `25%`), a 10-year `ramp_profile_10yr`, `basic_rate_it_impact` (`False` for all 14 measures), and an evidence badge (`C`).
  - `TAX-PASSIVE-RENTAL-NICS` is permanently removed (following AB25+AB26 property/savings Income Tax increases).
  - `TAX-IHT-REFORM` (`£2.70bn`/yr net: RNRB abolition and APR/BPR cap) is held strictly inside `optional_iht_reserve` and excluded from all default portfolios.
- **Three switchable portfolios (`config/tax_packages_2026.yaml`):**
  - **`portfolio_a_plus` (Active UK Consolidated Lead — `£33.00bn` mature; `£8.54bn` Yr 1; `9` measures):** CGT equalisation with RRA & ROA-DDD exit tax (`£10.5bn` net after `25%` haircut), 30% higher/additional pension relief cap (`£6.2bn`), IHT lifetime gifting & surplus-income loophole closure (`£2.3bn`, preserving 100% RNRB/APR/BPR), high-value property surcharge (`£3.2bn`, `£0` Yr 1 pending autumn 2027 VOA roll), DST & frequent-flyer aviation levy (`£3.2bn`, gambling stripped), 8% bank surcharge & Bank Levy (`£2.8bn`, zero BoE reserve tax), LLP employer NICs (`£1.9bn`), 4% share buyback levy (`£1.4bn`), and incremental HMRC compliance closure (`£1.5bn` after `25%` haircut, net of `£12.2–£13.4bn` already booked against HMRC's `£59.2bn` tax gap).
  - **`portfolio_b` (Co-Lead — `£32.70bn` mature; `9` measures):** Swaps full CGT equalisation for graduated higher CGT bands (`£7.6bn`) and raises property (`£4.0bn`), DST/aviation (`£4.0bn`), and bank surcharge (`£3.8bn`).
  - **`portfolio_a` (England-Only Lean Benchmark — `£27.50bn` mature; `7` measures):** Omits DST/aviation and IHT lifetime gifting, leaving a `+£4.9bn` Year-5 UK-consolidated current-budget gap.
- **Optional global stress multiplier:** `tax_yield_scale` (default `1.0`).

#### Outputs

- Validated `selected_measures`, `measures_table_df`, annual 50-year net tax revenue vector (`compute_tax_yield_by_year()`), and 10-year rollout ledger (`rollout_10yr_df`).
- Cross-portfolio Barnett reconciliation comparing `portfolio_a_plus`, `portfolio_b`, and `portfolio_a` with and without explicit UK RDEL Barnett consequentials (`barnett_reconciliation_audit["portfolios"]`).

#### Method

1. **Strict `tax_base_id` uniqueness (`validate_portfolio_no_double_counting()`):** Iterates through the selected `measure_ids` and raises `ValueError` if any `tax_base_id` appears twice (preventing, for example, combining `TAX-CGT-EQ-RRA` and `TAX-CGT-GRADUATED-PB`, which share `capital_gains_rates_and_death_uplift`).
2. **Net-of-behavioural-haircut phased yield:** For each measure $m$ and year $y = 1..50$ (holding Year 10 maturity ramp constant for Years `11–50`):
   $$\text{Yield}_{m,y} = \text{StaticYield}_m \times (1 - h_m) \times \text{Ramp}_{m,\min(y,10)} \times \text{tax\_yield\_scale}$$
   Summing across selected measures yields `£8.54bn` (Yr 1), `£21.50bn` (Yr 2), `£29.28bn` (Yr 3), `£32.10bn` (Yr 4), and `£33.00bn` (Yr 5–50) under `portfolio_a_plus` (from `£42.25bn` static yield — an effective portfolio-weighted behavioural haircut of `21.9%`).
3. **Fiscal-neutrality balancing rule:** Tax portfolios are calibrated ex-ante in YAML so that Year-5 Post-Tax `PSCBD <= £0.0bn` (within the `[-£6.0bn, £0.0bn]` anti-over-taxation corridor tested in `tests/test_accounting_identities.py`), rather than solving endogenously for a balancing tax rate inside Python.
4. **Tax-base incidence discipline:** Every default measure asserts `basic_rate_it_impact == False` (zero Basic/Higher/Additional Rate Income Tax, Employee NICs, or headline VAT rises); cross-pillar HE incidence is reported separately via the static `53.5%` GraT / `46.5%` Non-GraT household-tax split in `student_finance.py`.

#### Out of scope in this build

- Endogenous tax-elasticity microsimulation (HMRC behavioural responses are represented via fixed per-measure `20%–25%` haircuts from CenTax, IFS, and IPPR costings rather than micro-level taxpayer behavioural models).
- Distributional decile incidence of corporate/wealth taxes across UK households (e.g. incidence of the 8% bank surcharge or 4% buyback levy on pension funds).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/tax_funding.py` (`parse_tax_measures()` L39, `validate_portfolio_no_double_counting()` L50, `compute_tax_yield_by_year()` L94, `run_tax_funding_engine()` L109) and `src/delta_engine/schemas.py :: TaxMeasureSpec` (L92–118).
- All 14 tax measures, behavioural haircuts, and 10-year ramp profiles live cleanly in `config/tax_packages_2026.yaml` with zero hardcoded tax yields in Python.

---

### Sub-model 3: Fiscal rules and public-sector balance sheet

#### Purpose

Operate the two-track sovereign gilt financing rules (`Track A` asset-backed gilts and hard-sunsetting `Track B` 3-year transition bridge), track cumulative post-tax `PSNB` and `PSNFL/GDP` stocks over `50` years, and test compliance against HM Treasury's Stability Rule (Current Budget balance) and Investment Rule (`PSNFL/GDP`).

#### Inputs

- Pooled 50-year `pre_tax_pscbd_50`, `pre_tax_psni_50`, `f4_assets_50`, `pbsa_asset_add_50`, and `tax_yield_yr` from Sub-models 1 and 2.
- Financing rules (`config/tax_packages_2026.yaml :: financing_rules`): `track_b_hard_sunset_year = 4`, `track_b_max_annual_cap_bn = 18.0`, `stability_rule_target_year = 5`.
- Macro baseline anchors (`config/baselines_2026.yaml :: macro_and_rates`): `uk_nominal_gdp_2026_bn = £2,980.0bn`, `gilt_real_yield_10yr = 0.022` (`2.2%` real), `obr_oct_2026_stability_headroom_bn = £15.0bn`, `obr_oct_2026_investment_headroom_bn = £24.0bn`, plus hardcoded `real_gdp_growth = 0.015` (`1.5%`/yr).

#### Outputs

- 50-year Ledger 1 consolidated table (`ledger1_50yr_df`) and 7-horizon scorecard (`ledger1_horizons_df`).
- Track B bridge metrics: Year 1 `£12.54bn`, Year 2 `£6.05bn`, Year 3 `£1.82bn` (`£20.41bn` cumulative), strictly **`£0.00bn` from Year 4 onward** (`assert yr4_plus_max == 0.0`), with explicit `2.2%` real gilt interest (`£0.45bn` peak in Years 4–5) retired smoothly out of post-Year-4 current budget surpluses.
- `FiscalRuleAssessment` dataclass (`stability_rule_met`, `pscbd_at_target_year_bn`, `psnfl_investment_rule_met`, `psnfl_delta_pct_gdp_yr5`, `psnfl_delta_pct_gdp_yr10`).

#### Method

1. **Track B hard-sunsetting transition bridge and interest feedback:** For each year $y = 1..50$:
   $$I^{\text{bridge}}_y = 0.022 \cdot B^{\text{bridge}}_{y-1}, \qquad \text{PSCBD}^{\text{post}}_y = \left(\text{PSCBD}^{\text{pre}}_y + I^{\text{bridge}}_y\right) - \text{TaxYield}_y$$
   $$\text{BridgeIss}_y = \begin{cases} \min\!\left(18.0,\; \max(0,\; \text{PSCBD}^{\text{post}}_y)\right) & y < 4 \\ 0.0 & y \ge 4 \end{cases}$$
   From Year 4 onward, any current-budget surplus ($\text{PSCBD}^{\text{post}}_y < 0$) retires $B^{\text{bridge}}$ dollar-for-dollar until extinguished.
2. **PSNB, `F.4` financial assets, and `PSNFL/GDP` stock accumulation:**
   - Under ONS `partitioned` loan classification (`classify_ons_loan_advance()` / `partition_loan_outlay_float()` in `accounting.py`), gross loan outlays split identically into `F.4` financial assets (`f4_share = expected_pv_recovery`) and `D.99` capital transfers (`1 − f4_share`), conserving `F.4 + D.99 == Outlay` to exact penny precision.
   - Because `F.4` loan originations create matching sovereign gilt liabilities and public financial assets, they enter `PSNCR` / `Track A` cash issuance (`max(0, PSNI) + max(0, F.4)`) but are **strictly PSNFL-neutral** (`delta_PSNFL_y = post_tax_PSNB_y`).
   - Cumulative incremental `PSNFL` as a share of GDP is:
     $$\Delta\text{PSNFL\_pct\_GDP}_y = 100 \times \frac{\sum_{k=1}^{y} \text{PSNB}^{\text{post}}_k}{2,980.0 \times (1.015)^{y - 1}}$$
   - Under `portfolio_a_plus`, incremental `PSNFL` rises from `+£16.62bn` (`+0.56%` GDP, Yr 1) to `+£64.98bn` (`+2.05%` GDP, Yr 5), peaks at **`+£93.18bn` (`+2.78%` GDP) in Year 9** as SPTSA's `£84.72bn` CapEx completes, and falls continuously from Year 10 onward (`+2.64%` Yr 10, `+2.50%` Yr 11, `+2.37%` Yr 12) as SPTSA debt amortises and current surpluses run.
3. **HM Treasury fiscal rule evaluation (`assess_hmt_fiscal_rules()`):**
   - **Stability Rule:** `pscbd_by_year[5] <= £0.05bn` → **`True`** for `portfolio_a_plus` (`-£0.83bn` surplus) and `portfolio_b` (`-£0.57bn`), **`False`** for `portfolio_a` (`+£4.90bn`).
   - **Investment Rule (`PSNFL/GDP` falling):** Coded as `psnfl_pct_yr10 <= psnfl_pct_yr5` or `psnfl_pct_yr10 <= 0.0`. Because SPTSA's 9-year build peaks in Years `5–9`, incremental `PSNFL/GDP` rises from `+2.05%` (Yr 5) to `+2.64%` (Yr 10) before falling from Year 10 onward — so **`psnfl_investment_rule_met` currently evaluates to `False`** inside `assess_hmt_fiscal_rules()`!

#### Out of scope in this build

- Consolidated 50-year `PSND` and `PSNW` stock schedules in `ledger1_50yr_df` (implemented in `he_standalone_50yr_df` only).
- Sovereign debt-interest carry (`D.41`) on non-SPTSA `PSNI` / `D.99` borrowing accumulated in `cum_psnb`.

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/tax_funding.py :: run_tax_funding_engine()` (L109–245), `src/delta_engine/fiscal_reconciler.py` (L313–385), and `src/delta_engine/accounting.py :: assess_hmt_fiscal_rules()` (L345–378).
- **Duplicated Track B loop:** `fiscal_reconciler.py` (L333–382) duplicates the Track B bridge and cumulative `PSNB`/`PSNFL` loop already executed inside `tax_funding.py` (L143–204).
- **Gross vs. net `F.4` in `Track A`:** `track_a_psnfl_gilts_bn` in `tax_funding.py` (L161) adds *gross* `sf_f4` (`f4_assets_50`), whereas `he_standalone_50yr_df` (`fiscal_reconciler.py` L156–158, L258) properly uses *net* `net_sf_f4_cash_steady = ref_f4 − base_p5_f4` for `he_psncr_bn`. Because `F.4` cancels out of `PSNFL`, this does not affect `PSNB` or `PSNFL`, only the `track_a_psnfl_gilts_bn` cash memo column.

---

## 4. Specification vs. current code (`v0.6.0`)

| Sub-model | Clean specification boundary | Current code layout (`v0.6.0`) | Hardcoded constants currently in Python (not YAML) |
|---|---|---|---|
| 1. Cross-pillar budget aggregation | Pillar runner, Barnett calculator, interaction engine, and Ledger 2 firewall | `fiscal_reconciler.py :: run_full_delta_pipeline()` (L66–311, L387–582); `accounting.py` (L270–331) | `SCORECARD_HORIZONS = (1,5,10,15,20,25,50)` (L45), `uc_phase` / `sf_phase` / `mort_phase` (L105–107), `0.15` shared-ICR synergy (L97), `pbsa_beds_active = 180_000.0` initial call (L94), Ledger 2 maturity constants (`8.0, 7.0, 6.0, 5.5, 0.22, 16.0` at L398–402), `6_700_000.0` caseload denominator (L389) |
| 2. Funding options and tax-base incidence | Tax-base uniqueness validator and phased net-yield aggregator | `tax_funding.py` (`parse_tax_measures` L39, `validate_portfolio_no_double_counting` L50, `compute_tax_yield_by_year` L94, `run_tax_funding_engine` L109); `schemas.py :: TaxMeasureSpec` (L92) | Zero hardcoded tax yields (all 14 measures, haircuts, and ramps live in `config/tax_packages_2026.yaml`); `portfolio_comparison` loop hardcodes `("portfolio_a", "portfolio_a_plus", "portfolio_b")` in `fiscal_reconciler.py` (L492) |
| 3. Fiscal rules and public-sector balance sheet | Track A/B gilt financing, ONS `F.4`/`D.99` switch, and HMT fiscal-rule test | `tax_funding.py` (L143–204), duplicated in `fiscal_reconciler.py` (L333–385); `accounting.py` (`classify_ons_loan_advance` L206, `partition_loan_outlay_float` L242, `assess_hmt_fiscal_rules` L345) | `real_gdp_growth = 0.015` hardcoded in both `fiscal_reconciler.py` (L116) and `accounting.py` (L354); `0.05` (£50m) Stability Rule tolerance band (`accounting.py` L358); Yr 5 vs. Yr 10 hardcoded Investment Rule window (`accounting.py` L361–365) |

### Why pragmatic build choices were made

- **Splitting consolidation across `fiscal_reconciler.py`, `tax_funding.py`, and `accounting.py`:** Separating accounting primitives (`accounting.py`), tax-base validation (`tax_funding.py`), and cross-pillar orchestration (`fiscal_reconciler.py`) keeps every unit test modular (e.g. testing `Anti-Defect Rule #6` and penny-level IFRS 9 / ESA 2010 rules without running the 75,000-borrower Monte Carlo cohorts).
- **Retaining the legacy RP-3 placeholder (`£0.04bn`) in `fiscal_reconciler.py`:** When `v0.5.0` upgraded Pillar 3 to the 116,797-claim Option 2B engine (`£90.7m` Managed OBC), keeping the reconciler's `run_mortgage_arrears_engine(cfg)` call preserved exact parity with `RP-3` Table 4.2's standalone modular funding options while documenting that absorbing the `+£0.05bn` increment still leaves `Portfolio A+` in Year-5 surplus (`-£0.79bn`).
- **Evaluating incremental deltas rather than a full UK fiscal macro model:** Modelling incremental policy deltas isolates Project DELTA's exact net fiscal impact cleanly without introducing endogenous baseline forecasting errors across unrelated departments (defence, pensions, NHS baseline).

---

## 5. Data sources

| Dataset or Publication | Publisher | Vintage | Used in sub-model(s) | Notes and caveats |
|---|---|---|---|---|
| *Budget 2026* Red Book (OBR October 2026 EFO Tables 2, 4, 27) | HM Treasury / OBR | 28 October 2026 | 1, 3 (Anchors & Benchmarking) | Official GOV.UK HTML (`HTTP 200`, 1.32 MB) mirrors OBR's October 2026 forecast (`obr.uk` direct URL returned `HTTP 403` Cloudflare; not bypassed). Supplies `£15.0bn` Stability and `£24.0bn` Investment headroom, `£133.2bn` (`4.2%` GDP) 2026–27 PSNB, `45.6% → 44.7%` TME, `41.4% → 42.9%` receipts, and `83.2% → 83.8% → 81.7%` PSNFL. |
| *Public sector finances, UK: November 2026* | ONS | 22 December 2026 | 3 (Benchmarking) | Official ONS HTML (`HTTP 200`, 174 KB). Supplies FY-to-Nov 2026 PSNB (`£117.1bn`, `3.7%` GDP), CBD (`£80.6bn`), PSND (`£3,063.5bn`, `95.8%` GDP), PSNFL (`£2,706.9bn`, `84.6%` GDP; `11.2pp` below PSND), Nov debt interest (`£8.1bn`), and `-£5.9bn` provisional Plan 2 threshold-freeze `D.99` capital transfer. |
| *Consolidated Budgeting Guidance 2026 to 2027* (`PU: 3620`) | HM Treasury | 12 March 2026 | 1, 3 | Official GOV.UK PDF (`HTTP 200`, 1.67 MB, 203 pp). Confirms removal of legacy `RDEL` ringfence, move of depreciation and impairments to `RAME` (p. 2), fiscal-rule mandate (`pp. 6–7`), and `Chapter 11 Public Corporations` (`S.11001`) boundary. |
| *Statement of Funding Policy* (Barnett Formula) | HM Treasury | 2026 | 1 | Supplies `19.86%` devolved RDEL Barnett comparability multiplier (`devolved_barnett_multiplier`). |
| *Measuring Tax Gaps* (June 2026) & HMRC Tax Receipts | HMRC | June 2026 | 2 | Anchors `£59.2bn` (`6.4%`) 2024–25 UK tax gap (`hmrc_uk_tax_gap_bn`), capping incremental compliance yield at `£1.50bn`/yr net after `£12.2–£13.4bn` already booked. |
| CenTax, IFS, and IPPR UK Tax Reform Costings | CenTax / IFS / IPPR | 2024–2026 | 2 | Basis (`[C]`) for post-AB26 static yields and `20%–25%` behavioural haircuts across the 14 tax measures in `config/tax_packages_2026.yaml`. |
| Local Authority Revenue Outturn (`RO4` 2025/26) | MHCLG | 2026 | 1 (Ledger 2 cap) | Sets the hard `£2.93bn` English Temporary Accommodation ceiling preventing Ledger 2 cross-pillar TA double-crediting. |

---

## 6. Key assumptions and sensitivities

| Assumption | Sub-model | Approximate effect | Basis (`[A]`–`[E]`) | Notes and when to revisit |
|---|---|---|---|---|
| Static yields and `20%–25%` behavioural haircuts on tax portfolios (`£42.25bn` static → `£33.00bn` net in `Portfolio A+`) | 2 | Very high: a `-10%` shortfall across all tax yields (`-£3.3bn`/yr) turns Year-5 Post-Tax `PSCBD` from `-£0.83bn` surplus into `+£2.47bn` deficit, breaching the Stability Rule without activating `optional_iht_reserve` (`£2.70bn`) | `[C]` | CGT equalisation (`£10.5bn`, `32%` of Portfolio A+) carries the widest behavioural uncertainty; `tax_yield_scale` tests uniform yield shocks directly. |
| ONS loan classification switch (`partitioned` default vs. `full_loan` / `full_expenditure`) | 1, 3 | High on `PSNB` and `PSNFL`: switching `full_loan → partitioned → full_expenditure` raises Year-1 and Year-5 `PSNB` strictly monotonically (verified in `test_ons_three_way_pipeline_switch_monotonicity`) while leaving gross cash lending unchanged | `[A]` / `[B]` | Reflects ONS ESA 2010 / MGDD student-loan partitioning; Appliance ICR (`Comp 6B`) sits close to the `50%` MGDD boundary (see `uc_living_standards.md`). |
| Real sovereign gilt yield (`2.2%` real on Track B; `2.05%` real consolidated on SPTSA) | 3 | Moderate on Track B (`+100 bps` adds `+£0.20bn`/yr in Years 4–5); high on SPTSA (`+100 bps` adds `+£0.75bn`/yr peak interest in `PSCBD` and leaves `£39.66bn` Year-50 SPTSA debt) | `[B]` | Does not yet apply `D.41` carry to non-SPTSA `PSNI` borrowing; revisit in `v0.7.0` with a full 15-year cash `D.41` carry schedule. |
| Dual-Ledger Firewall (`£0.0bn` Ledger 1 credit; `£2.93bn` RO4 TA cap in Ledger 2) | 1 | High on risk discipline: aims to protect fiscal-rule compliance by ensuring Ledger 1 never relies on unverified NHS, justice, labour, or homelessness savings (Central Ledger 2 reaches `-£6.3bn` Yr 5 / `-£17.1bn` Yr 50) | `[A]` (firewall) / `[E]` (L2) | Hard structural invariant enforced by `DeltaConfigBundle` validator and `test_ledger2_ta_homelessness_cross_pillar_non_duplication_cap`. |
| Baseline UK nominal GDP (`£2,980.0bn` in `baselines_2026.yaml` vs. `~£3,178–£3,198bn` live Oct/Nov 2026) | 3 | Moderate on GDP ratios: understates the GDP denominator by `6.2%–6.8%`, conservatively overstating Portfolio A+ incremental `PSNFL/GDP` by `+0.13pp` (Yr 5: `+2.05%` vs. `+1.93%`) to `+0.17pp` (Yr 10: `+2.64%` vs. `+2.47%`) | `[B]` | Refresh `uk_nominal_gdp_2026_bn` to OBR Spring 2027 EFO in `v0.7.0`. |
| Track B hard sunset in Year 4 (`£0.00bn` Year 4+, `£18.0bn`/yr cap in Years 1–3) | 3 | High on transition financing: caps transition current-budget bridge at `£20.41bn` cumulative (`£12.54bn` Yr 1, `£6.05bn` Yr 2, `£1.82bn` Yr 3) and forces `£0.24bn` residual Year-4 gap to be funded without Track B | `[A]` | Asserted hard inside `run_tax_funding_engine()` and `tests/test_accounting_identities.py`. |

---

## 7. Checks and reference outputs

Automated verification is maintained under `tests/` (`73/73` passing on `docs/model-specifications`):

- **Fiscal identities and zero plugs (`tests/test_accounting_identities.py`):** Verifies exact `PSCBD + PSNI == PSNB` (`< 1e-9`) across all 50 years (pre-tax, post-tax, and Standalone HE), strict `£0.0bn` unverified prevention offsets in Ledger 1, exact `£0.00bn` intra-public transfer elimination, and the `£2.93bn` MHCLG RO4 Ledger 2 TA cap even under extreme `£5.0bn` input perturbations.
- **Tax-base uniqueness, Track B sunset, and Stability Rule corridor (`tests/test_accounting_identities.py`, `tests/test_v060_upgrade.py`):** Confirms zero `tax_base_id` double-counting (`Anti-Defect Rule #6`, including negative test combining both CGT measures), `TAX-IHT-REFORM` quarantined in `optional_iht_reserve`, `basic_rate_it_impact == False` across all portfolios, Track B `== £0.0bn` from Year 4 onward, and Year-5 Post-Tax `PSCBD` inside `[-£6.0bn, £0.0bn]` for both `portfolio_a_plus` and `portfolio_b`.
- **ONS 3-way switch & valuation-rate separation (`tests/test_accounting_identities.py`, `tests/test_v040_upgrade.py`):** Verifies strict `full_loan < partitioned < full_expenditure` Year-1 and Year-5 PSNB monotonicity with invariant gross lending, exact separation of Green Book STPR (`3.0%`/`2.5%`/`2.25%` real) from `PES (2025) 09` (`2.45%` nominal / `-0.55%` to `+0.35%` real), and exact Barnett consequential sums.

### Reference outputs (`Model v0.6.0`, Active Lead `portfolio_a_plus`)

Taken directly from `outputs/locked_tables/DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md` (Tables 1 and 1A; constant 2026 prices; borrowing-impact sign: positive increases borrowing, negative reduces borrowing):

| Horizon | Pre-Tax PSCBD (£bn) | PSNI (£bn) | Tax Portfolio Yield (£bn) | Post-Tax PSCBD (£bn) | Post-Tax PSNB (£bn) | Track B Bridge (£bn) | Included RDEL Barnett (£bn) | Cumulative PSNFL Delta (% GDP) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Year 1 | +21.1 | +4.1 | -8.5 | +12.5 | +16.6 | 12.5 | +0.7 | +0.56 |
| Year 5 | +32.2 | +12.3 | -33.0 | -0.8 | +11.4 | 0.0 | +1.0 | +2.05 |
| Year 9 (Peak PSNFL) | +31.5 | +4.4 | -33.0 | -1.5 | +2.9 | 0.0 | +1.0 | +2.78 |
| Year 10 | +31.4 | -1.7 | -33.0 | -1.6 | -3.3 | 0.0 | +1.0 | +2.64 |
| Year 15 | +31.1 | -1.2 | -33.0 | -1.9 | -3.1 | 0.0 | +1.0 | +2.07 |
| Year 20 | +30.8 | -1.6 | -33.0 | -2.2 | -3.9 | 0.0 | +1.0 | +1.47 |
| Year 25 | +31.0 | -2.1 | -33.0 | -2.0 | -4.1 | 0.0 | +1.0 | +0.86 |
| Year 50 | +29.9 | -2.2 | -33.0 | -3.1 | -5.3 | 0.0 | +1.0 | -1.25 |

*Portfolio comparison (Year 5 / Year 10 incl. `+£1.01bn` UK RDEL Barnett):* `Portfolio A+` (`£33.0bn` yield) achieves `-£0.8bn` Year-5 `PSCBD` (`+£11.4bn` Yr-5 `PSNB`, `-£3.3bn` Yr-10 `PSNB`); `Portfolio B` (`£32.7bn` yield) achieves `-£0.6bn` Year-5 `PSCBD` (`+£11.7bn` Yr-5 `PSNB`, `-£3.0bn` Yr-10 `PSNB`); `Portfolio A` (`£27.5bn` England-only lean benchmark) leaves a `+£4.9bn` Year-5 `PSCBD` deficit.

### External benchmarking (`scripts/check_fiscal_model_fit.py`)

Raw official files were fetched into gitignored `data/external_benchmarks/raw/` and summarised in `data/external_benchmarks/fiscal_model_fit_summary_v0.6.0.csv` (`11` rows). **Download audit:** `HM Treasury Budget 2026 HTML` (`HTTP 200`, 1.32 MB — carrying verbatim OBR October 2026 Tables 2, 4, and 27), `ONS Public Sector Finances: November 2026` (`HTTP 200`, 174 KB), and `HM Treasury CBG 2026–27` (`HTTP 200` landing HTML + `HTTP 200` 1.67 MB 203-page PDF) all downloaded cleanly. Direct `curl` to `obr.uk/efo/economic-and-fiscal-outlook-october-2026/` returned **`HTTP 403` (Cloudflare)** and was not bypassed.

#### Table 7A — UK fiscal baseline and balance-sheet ratios vs. OBR October 2026 EFO and ONS November 2026

| Fiscal Aggregate or Anchor | Project DELTA `Model v0.6.0` | OBR October 2026 EFO (via Budget 2026 HTML) | ONS Public Sector Finances: November 2026 | Comparison and Alignment Note |
|---|---|---|---|---|
| UK Nominal GDP (`2026–27` denominator) | £2,980.0bn (`baselines_2026.yaml`) | ~£3,178.1bn implied (`£1,449.2bn / 45.6%`) | ~£3,197.8bn implied (`£3,063.5bn / 95.8%`) | Model GDP sits `-6.2%` to `-6.8%` below late-2026 actuals, conservatively overstating DELTA `PSNFL/GDP` by `+0.13pp` to `+0.17pp` |
| Public Sector Net Borrowing (`PSNB`) | Incremental delta: `+£16.6bn` (Yr 1), `+£11.4bn` (Yr 5), `-£3.3bn` (Yr 10) | `£133.2bn` (`4.2%` GDP) in `2026–27` → `£73.8bn` (`2.1%`) in `2029–30` → `£68.3bn` (`1.8%`) in `2031–32` | `£117.1bn` (`3.7%` GDP) FY to Nov 2026 (`£8.5bn` below OBR; Nov alone `£8.7bn`) | DELTA Year-10 steady state turns net borrowing-reducing (`-£3.3bn`/yr) |
| Current Budget Deficit (`PSCBD`) | Incremental delta: `-£0.83bn` Year-5 surplus (`Portfolio A+`) | `+1.3%` GDP (`2026–27`) → `-0.4%` surplus (`2029–30`) → `-0.5%` (`2031–32`) | `£80.6bn` FY to Nov 2026 (`£9.2bn` in Nov 2026) | `Portfolio A+` adds `+£0.83bn` to OBR's `£15.0bn` `2029–30` Stability Rule headroom |
| Public Sector Net Debt (`PSND`) | Not tracked in `ledger1_50yr_df` (SPTSA debt peaks `£76.5bn` Yr 9 → `£0.0bn` Yr 46) | `95.5%` GDP (`2026–27`) → `97.3%` (`2028–29`) → `95.6%` (`2031–32`) | `£3,063.5bn` (`£3.1tn`, **`95.8%`** GDP; crossed `£3tn` in Sep 2026) | Baseline debt sits at early-1960s highs; central government debt interest hit `£8.1bn` in Nov 2026 alone |
| Public Sector Net Financial Liabilities (`PSNFL`) | Incremental delta: `+2.05%` Yr 5 → `+2.78%` peak Yr 9 → `+2.64%` Yr 10 (`+1.93%` / `+2.47%` on live GDP) | **`83.2%`** (`2026–27`) → `83.8%` (`2027–29`) → `83.1%` (`2029–30`) → **`81.7%`** (`2031–32`) | `£2,706.9bn` (**`84.6%`** GDP; **`11.2pp`** below PSND) | Confirms `£356.6bn` (`11.2pp`) real-world financial-asset wedge (student loans & funded assets) offsetting PSND in PSNFL |
| Receipts and Total Managed Expenditure (`%` GDP) | `Portfolio A+` mature yield `£33.0bn` (`~1.04%` of live GDP; `2.28%` of `2026–27` TME) | Receipts `41.4%` (`2026–27`) → `42.9%` (`2031–32`); TME `45.6%` (`£1,449.2bn`) → `44.7%` (`£1,697.7bn`) | Included in FY-to-Nov `£117.1bn` PSNB outturn | `Portfolio A+` represents a ~1% of GDP revenue-and-redistribution shift |
| Fiscal-Rule Headroom Anchors (`2029–30`) | `£15.0bn` Stability Rule; `£24.0bn` Investment Rule (`baselines_2026.yaml`) | **`£15bn`** Stability (`£22bn` in `2030–31`); **`£24bn`** Investment (`2029–30`) | N/A (OBR forecast mandate) | Exact match on both OBR October 2026 headroom anchors |

#### Table 7B — Budget-control and ESA 2010 classification check vs. HM Treasury CBG 2026–27

| Control or ESA 2010 Rule | HM Treasury CBG 2026–27 (`PU: 3620`) and Budget 2026 Verification | Project DELTA `Model v0.6.0` Implementation | Alignment Status |
|---|---|---|---|
| Removal of `RDEL` ringfence and move of depreciation and impairments to `RAME` | CBG 2026–27 Foreword (p. 2): *"Removal of the now defunct RDEL ringfence and moving the scoring of depreciation and impairment to RAME."* `2026–27` totals: `RDEL £544.4bn`, `RAME £734.0bn`. | Enforced in `config/presentation_standards.yaml` (`v1.3`), `table_formatter.py`, and Table F1 (`RDEL` for grants/admin; `RAME` for student-loan `D.99` impairments; zero legacy `RF RDEL`). | **Aligned** |
| Capital budgets (`CDEL` and `CAME`) and financial transactions | CBG 2026–27 Ch. 6 & Ch. 8 (p. 2): financial transactions by public financial institutions generally managed in `AME`. `2026–27` totals: `CDEL £137.2bn`, `CAME £33.5bn`. | Hub CapEx (`£0.274bn` Yrs 1–4) and IT CapEx mapped to `CDEL`; `F.4`/`D.99` loan originations separated cleanly via `accounting.py`. | **Aligned** |
| Public Non-Financial Corporations (`S.11001`) | CBG 2026–27 Ch. 11 (p. 3, pp. 136–152): bodies passing ONS's market test sit in `S.11001` outside departmental DEL, consolidated into UK `PSNB`/`PSNFL`. | SPTSA scored in `S.11001` outside DfE `CDEL` and consolidated into UK `PSCBD`, `PSNI`, `PSNB`, and `PSNFL` with exact PSNB-neutral PIM `P.51c`. | **Aligned** |
| Live ESA 2010 student-loan `D.99` capital-transfer scoring (`SI 2026/1175`) | **ONS November 2026 Section 2 (verbatim):** Following `SI 2026/1175` (Plan 2 threshold frozen at `£29,385` for April 2027–April 2030), ONS booked a provisional **`-£5.9bn` capital transfer (`D.99`) from households to central government**, reducing `PSNB` by `£5.9bn` with **zero effect on `PSCBD`** and **zero immediate cash**. | DELTA books student-loan `D.99` write-off changes (`-£0.99bn`/yr reform saving; `+£5.19bn` 9-yr Option T1-B) strictly in `PSNI`/`RAME` (impacting `PSNB`/`PSNFL` with `£0.0bn` `PSCBD` effect and zero immediate cash distortion). | **Validated by live ONS outturn** |

#### Fit assessment and like-for-like caveats

- **Control-total, headroom, and ESA 2010 mechanics align closely:** Project DELTA matches OBR October 2026's `£15.0bn` Stability and `£24.0bn` Investment headroom anchors verbatim, complies fully with HM Treasury `CBG 2026–27`'s removal of `RF RDEL` and move of impairments to `RAME`, and is directly validated in its `D.99` loan-scoring structure by ONS's live `-£5.9bn` November 2026 Plan 2 capital transfer.
- **Two concrete model-to-baseline gaps surfaced:** (1) `uk_nominal_gdp_2026_bn = £2,980.0bn` lags late-2026 ONS/OBR nominal GDP (`~£3,178–£3,198bn`) by `~6.5%`, making DELTA's `PSNFL/GDP` ratios slightly conservative; and (2) `assess_hmt_fiscal_rules()` currently returns `psnfl_investment_rule_met = False` on `Portfolio A+` and `Portfolio B` because its hardcoded Year-5-to-Year-10 falling check (`+2.05% → +2.64%`) catches the peak of SPTSA's 9-year build (`+2.78%` in Year 9) rather than testing the post-build decline (`+2.78%` Yr 9 → `+2.64%` Yr 10 → `+2.50%` Yr 11) or evaluating against OBR's `£24.0bn` `2029–30` headroom.
- **Like-for-like caveats:** (i) DELTA outputs are incremental policy deltas in constant 2026 prices, whereas OBR Table 2/4/27 and ONS November 2026 report whole-economy totals in current nominal prices; (ii) `obr.uk` blocked direct `curl` (`HTTP 403` Cloudflare), so OBR October 2026 figures were parsed verbatim from HM Treasury's official GOV.UK Budget 2026 HTML tables; (iii) DELTA's `50`-year `PSNFL/GDP` trajectory assumes static `1.5%`/yr real GDP growth and omits `D.41` gilt interest on non-SPTSA `PSNI` borrowing.

---

## 8. Known gaps and where to pick this up

Work stopped at `Model v0.6.0` (December 2026) with all `73/73` `pytest` checks green. Recommended next steps are grouped by scope:

### Code organisation (`v0.7.0`)

- **De-duplicate the Track B / `PSNFL` loop and unify `F.4` cash accounting:** Remove the duplicated Track B bridge loop in `fiscal_reconciler.py` (L333–382) so `tax_funding.py` is the single source of truth, and pass *net* incremental `F.4` cash (`ref_f4 − base_p5_f4`) consistently into `track_a_psnfl_gilts_bn`.
- **Externalise hardcoded reconciler constants into YAML:** Move `uc_phase`, `sf_phase`, `mort_phase`, `real_gdp_growth = 0.015`, the `0.15` shared-ICR synergy, and Ledger 2 maturity constants into `config/policy_scenarios.yaml`, and wire `RP-3 Option 2B` (`£90.7m` Managed OBC) directly into `fiscal_reconciler.py` to retire the legacy `£0.04bn` placeholder.
- **Refine `assess_hmt_fiscal_rules()` Investment Rule diagnostics:** Report both the Year-5-to-Year-10 check AND the peak-year (`Year 9`) plus post-rollout declining check (`Year 10 → Year 15`) alongside the exact `£24.0bn` OBR Investment Rule headroom margin.

### Modelling additions (`v0.7.0`+)

- **Refresh macro baseline after Spring 2027 OBR EFO:** Update `uk_nominal_gdp_2026_bn` (`£2,980bn` → `~£3,180bn+` live nominal GDP), refresh ONS `PSND`/`PSNFL` baselines after March 2027's balance-sheet incorporation of `SI 2026/1175`, and align Pillar 1 energy tariffs to Ofgem Q1 2027 (`+£3.82bn` net PSCBD impact; see `uc_living_standards.md`).
- **Full 15-year cash `D.41` sovereign gilt-interest carry schedule:** Add explicit gilt debt-service feedback on all non-SPTSA `PSNI` borrowing (student-loan `D.99`, Option T1-B `D.99`, Hub CapEx, and Mortgage ICR `D.99`) plus live-gilt vs. `2.45%` PES carry memos across Pillars 2 and 3.
- **Consolidated UK `PSND` and `PSNW` 50-year stock module:** Extend `ledger1_50yr_df` with consolidated `PSNCR`, `PSND`, and post-tax `PSNW` (combining `AN.111` SPTSA dwellings, sinking-fund reserves, and `F.4` loan books net of gilt debt).
- **Dynamic macroeconomic feedback & unified cross-pillar EMTR module:** Add optional OBR-style labour-supply/demand multipliers on the `£33.0bn` tax package and link Pillar 1 UC tapers (`55%`), Pillar 2 student loans (`9%`), and Pillar 3 Mortgage ICR (`3%/6%`, `11%` combined cap) into one household effective marginal tax rate simulator.
