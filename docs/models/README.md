# Project DELTA Model Documentation Index

This directory holds the plain-English technical specifications for **Project DELTA `Model v0.6.0`** (`Document Suite v1.1`), expressed in constant 2026 GBP unless explicitly stated otherwise. All five pillar specifications follow the same eight-section structure: overview and build state, how the sub-models connect, sub-model specifications, specification vs. current code, data sources, key assumptions and sensitivities, checks and external benchmarks, and known gaps for `v0.7.0`.

## 1. Model suite directory

| Model specification | Domain | Primary Python module(s) | Price base and scale | External benchmarks script | Next review trigger |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [uc_living_standards.md](uc_living_standards.md) | Pillar 1: Working-age UC, essential baskets (Components 1–5, 7), Right-to-Repair grants (6A), Essential Appliances ICR (6B) | `uc_living_standards.py`, `icr_core.py`, `accounting.py` | Constant 2026 GBP; 6.70m paid GB UC households (7.20m sensitivity), 36 cells, 5.35m children, 10,000 Component 6B borrowers | [check_uc_model_fit.py](../../scripts/check_uc_model_fit.py) | 1 Jan 2027 Ofgem Q1 cap (£2,166/yr), 6 Apr 2027 UC uprating, Mar 2027 HBAI |
| [he_student_loans.md](he_student_loans.md) | Pillar 2: Higher Education student finance (Plan 5, Plan 2, REF-FREM-35/40/SPA, Direct Uni Grants, Living/Utility Grants, Rail 1/2, Option T1-B) | `student_finance.py`, `icr_core.py`, `accounting.py`, `ready_reckoner.py` | Constant 2026 GBP; 450,000 annual entrants, 75,000 simulated borrowers, 14 subjects, 43-yr / 58-yr horizon | [check_he_model_fit_and_backtest.py](../../scripts/check_he_model_fit_and_backtest.py), [check_he_earnings_vs_external.py](../../scripts/check_he_earnings_vs_external.py) | Apr 2027 fee (£10,050) and Plan 5 threshold (£26,025), annual LEO/TRAC, Feb 2030 RPI–CPIH alignment |
| [student_accommodation.md](student_accommodation.md) | Pillar 2: SPTSA (`S.11001` PNFC) 1.02m-bed capital, operating, sinking-fund and declining-debt engine | `pbsa_capital.py`, `fiscal_reconciler.py`, `student_finance.py` | Constant 2026 GBP (real 2.45% PWLB / 2.05% gilt); 1,020,000 beds, £84.72bn Split-Spec CapEx, 9-yr ramp, 50-yr / 60-yr schedules | [check_pbsa_model_fit.py](../../scripts/check_pbsa_model_fit.py) | Annual DMO PWLB/gilt yields, BCIS tender and BSR Gateway 2/3 reviews, post-Renters' Rights Act HMO tracking |
| [mortgage_protection_icr.md](mortgage_protection_icr.md) | Pillar 3: Preventative Two-Tier Mortgage Protection ICR (Option 2B `v0.5.0`: Gate 1, Gate 2 memo, Legacy Arrears Rescue Window) | `mortgage_arrears.py`, `icr_core.py`, `accounting.py` | Constant 2026 GBP; 8.70m / 8.71m UK mortgaged households, 40,000 Monte Carlo paths (4,000/decile), 30-yr horizon | [check_mortgage_model_fit.py](../../scripts/check_mortgage_model_fit.py) | Feb 2027 UK Finance/MoJ releases, Mar 2027 DWP SMI, MHCLG RO4/Homelessness, Bank Rate/gilt repricing |
| [consolidated_fiscal.md](consolidated_fiscal.md) | Pillar 4: Consolidated UK public finances, tax funding (`RP-4`), Dual-Ledger Firewall and HMT fiscal rules | `fiscal_reconciler.py`, `tax_funding.py`, `accounting.py`, `schemas.py` | Constant 2026 GBP; 50-yr horizon, Portfolio A+ (£33.0bn), Portfolio B (£32.7bn), Portfolio A (£27.5bn) | [check_fiscal_model_fit.py](../../scripts/check_fiscal_model_fit.py) | Spring 2027 OBR EFO, annual HMT CBG/PES circulars, ONS Mar 2027 Plan 2 balance-sheet booking |

**Companion documents:**
- [plan2_threshold_freeze.md](plan2_threshold_freeze.md) — standalone Plan 2 threshold-freeze specification (`2027–2030`, `SI 2026/1175`) extending `he_student_loans.md`, backed by [plan2_freeze.py](../../src/delta_engine/plan2_freeze.py) and [run_plan2_freeze_analysis.py](../../scripts/run_plan2_freeze_analysis.py).
- [rp2_appendix_benchmarking_draft.md](rp2_appendix_benchmarking_draft.md) — supporting RP-2 benchmarking appendix draft on this branch.

## 2. How the models connect

A single versioned YAML parameter spine (`config/*.yaml`) and two shared Python utilities (`icr_core.py` and `accounting.py`) feed the four domain pillars. Pillar 2's student accommodation engine (`pbsa_capital.py`) passes its nine-year vector of unplaced student-years (`UNPLACED_Y1_Y9_K` = 3.792m student-years) into the Higher Education model (`student_finance.py`) for the Option T1-B transition. All pillars then roll up into `consolidated_fiscal.md` (`fiscal_reconciler.py` and `tax_funding.py`), which enforces strict separation between Ledger 1 public budgeting and quarantined Ledger 2 wider economic appraisal, eliminates intra-public transfers, and tests HM Treasury fiscal rules.

```mermaid
flowchart LR
    subgraph Spine["Shared Inputs and Utilities"]
        CFG["config/*.yaml\n(baselines, policy scenarios,\ntax packages, RP-3 v0.5.0)"]
        CORE["Shared utilities\n(icr_core.py, accounting.py)"]
    end

    subgraph Pillars["Domain Pillar Models"]
        P1["Pillar 1: UC and Essentials\n(uc_living_standards.md)"]
        P2HE["Pillar 2: Higher Education\n(he_student_loans.md and\nplan2_threshold_freeze.md)"]
        P2SA["Pillar 2: SPTSA S.11001\n(student_accommodation.md)"]
        P3["Pillar 3: Mortgage Protection\n(mortgage_protection_icr.md)"]
    end

    subgraph Consol["Pillar 4: Consolidation"]
        P4["Consolidated Fiscal and Tax\n(consolidated_fiscal.md;\nfiscal_reconciler.py, tax_funding.py;\nLedger 1 vs quarantined Ledger 2;\nHMT fiscal rules)"]
    end

    CFG --> P1
    CFG --> P2HE
    CFG --> P2SA
    CFG --> P3
    CFG --> P4
    CORE --> P1
    CORE --> P2HE
    CORE --> P3
    CORE --> P4
    P2SA -- "UNPLACED_Y1_Y9_K (3.792m)" --> P2HE
    P1 --> P4
    P2HE --> P4
    P2SA --> P4
    P3 --> P4
```

## 3. Shared core utilities

The sections below document the three shared foundations once so individual pillar specifications do not repeat them.

### `src/delta_engine/icr_core.py` — Dated cohort ICR lending engine

File: [src/delta_engine/icr_core.py](../../src/delta_engine/icr_core.py)

- **Two-layer architecture:** Provides an exact GBP penny-level single-case dated ledger (`run_single_case_dated_ledger`, L53–79, and `compute_voluntary_sale_equity_recovery`, L82–109) alongside a vectorised cohort simulation engine (`simulate_icr_cohort`, L172–379, with optional `PropertyWaterfallSpec`, L117–131).
- **Shared annual loop mechanics:** Every pound recovered emerges from dated cash flows rather than circular target-recovery draws:
  1. Interest accrual on active balances (`active = alive & (bal > 1e-6)`).
  2. Annual PAYE deduction: `min(bal, icr_marginal_rate * max(0, earnings - threshold))`.
  3. Optional voluntary property sale and subordinated equity waterfall (`sale_costs`, `prior_senior_debt`, `equity_protection_floor_gbp`).
  4. Shared pre-drawn mortality cancellation (`death_year_by_borrower`, statutory £0 estate recovery).
  5. Statutory term write-off or per-borrower State Pension Age (SPA) write-off.
  6. Separate multi-basis discounting of the resulting annual cash-flow vectors.
- **Clearance-year edge case (L325):** The line `just_cleared = np.isnan(cleared_year) & (bal <= 1e-6) & (writeoff_cf[:, t] <= 1e-6)` lacks an `active & alive` guard. Borrowers who die with a zero balance, or in years after a mortality write-off where `writeoff_cf` is zero, can be wrongly recorded as having cleared their loan. This issue was identified and patched in [plan2_freeze.py](../../src/delta_engine/plan2_freeze.py) (using an `active & alive & (bal <= 1e-6)` guard) and is queued for `icr_core.py` in `v0.7.0`.
- **Current caller divergences:**
  - `student_finance.py`, `uc_living_standards.py` (Component 6B), and legacy `mortgage_arrears.py` Option 2A / stress helpers call `simulate_icr_cohort` directly.
  - `ready_reckoner.py` uses a bespoke annual loop because it needs precomputed progressive `6%/12%` PAYE deduction matrices not supported by `icr_core.py`'s single scalar `icr_marginal_rate`.
  - [plan2_freeze.py](../../src/delta_engine/plan2_freeze.py) uses a bespoke loop to retain the full `(N, T)` borrower-by-year cash-flow matrix for year-by-year cash-squeeze and newly-dragged shares, and applies the fixed `active & alive` clearance guard.
  - `mortgage_arrears.py`'s headline `Option 2B` (`v0.5.0`) runs a specialised 30-year simulation with `3%/6%` progressive RTI deductions, an `11%` combined undergraduate-ICR stacking cap, and a 36-month senior-bank principal clawback.

### `src/delta_engine/accounting.py` — Valuation rates, ONS partitioning and fiscal rules

File: [src/delta_engine/accounting.py](../../src/delta_engine/accounting.py)

- **Strict valuation-rate separation:**
  - `pes_frem_rate_schedule` (L49–83), `pes_frem_discount_factors` (L86–101), and `ifrs9_hmt_discount_factors` (L104–117): implement HM Treasury `PES (2025) 09` (effective 31 March 2026) — `2.45%` nominal (`nominal_0pct`) and `-0.55%` real to Feb 2030 / `+0.35%` real from Feb 2030 (`rpi_real`), enforcing the FReM max-rate rule `max(intrinsic_contractual_rate[t], pes_frem_rate[t])`.
  - `classify_ons_loan_advance` (L201–232) and `partition_loan_outlay_float` (L235–249): three-way ONS ESA 2010 / MGDD switch (`partitioned` into `F.4` financial asset plus `D.99` capital transfer, `full_loan`, or `full_expenditure`) asserting `F.4 + D.99 == gross_outlay`.
  - `green_book_stpr_discount_factors` (L29–46): quarantined HM Treasury Green Book (Oct 2026) real Social Time Preference Rate (`3.0%` Years 1–30, `2.5%` Years 31–75, `2.25%` Years 76+), used strictly for Ledger 2 social cost-benefit appraisal and never for RAB or IFRS 9 valuation.
  - `gilt_financing_discount_factors` (L120–127): real sovereign gilt financing curve.
- **Controls and fiscal identities:**
  - `evaluate_ifrs9_remission_control` (L146–185): penny-level Amortised Cost vs. FVTPL remission and expiry control.
  - `consolidate_intra_public_transfers` (L263–284): eliminates internal public-sector transfer legs to `£0.00` once across consolidated bodies.
  - `evaluate_guarantee_cash_flow` (L287–300): uncalled guarantees book `£0.00` cash; called guarantees book capped outflows.
  - `ledger1_unverified_offset_credit` (L303–305): hardwires Ledger 1 unverified prevention or HMO-release credits to `£0.00`.
  - `verify_psnb_identity` (L312–324): asserts exact `PSCBD + PSNI == PSNB` conservation.
  - `assess_hmt_fiscal_rules` (L339–378): tests the Stability Rule (current balance) and Investment Rule (incremental `PSNFL/GDP` trajectory between Year 5 and Year 10).

### Versioned YAML parameter spine

- [config/baselines_2026.yaml](../../config/baselines_2026.yaml): shared `rng_seed = 202601`, macro assumptions (`uk_nominal_gdp_2026_bn`, `real_gdp_growth`, RPI/CPI/AWE schedules), `PES (2025) 09` and Green Book STPR rates, statutory 2026–27 UC and Plan 5 / Plan 2 thresholds, and energy and living-cost baselines.
- [config/policy_scenarios.yaml](../../config/policy_scenarios.yaml): Pillar 1–4 policy levers, `REF-FREM` variants, SPTSA parameters, and Portfolio A / A+ / B switches.
- Supporting configs: [config/tax_packages_2026.yaml](../../config/tax_packages_2026.yaml) (`RP-4` tax package yields and incidence), [config/rp3_mortgage_v050.yaml](../../config/rp3_mortgage_v050.yaml) (Option 2B Pillar 3 parameters), and [config/presentation_standards.yaml](../../config/presentation_standards.yaml) (`v1.2` table and CBG formatting contract).

## 4. Master `v0.7.0` cross-module alignment backlog

The table below deduplicates the cross-cutting code-vs-specification discrepancies surfaced across the five pillar specifications and `plan2_freeze.py`.

| Priority | Issue | Affected files | Empirical or accounting impact | Target fix |
| :--- | :--- | :--- | :--- | :--- |
| `P0` | Unify Ofgem energy tariffs across Pillars 1 and 2 and refresh for Q1 2027 | `config/baselines_2026.yaml`, `uc_living_standards.py`, `student_finance.py` (L715–718) | `baselines_2026.yaml` (`24.50p` elec / `6.20p` gas) vs. hardcoded Q4 2026 rates in `student_finance.py` (`26.32p` / `7.97p`; `+£1.14bn` on Pillar 1) vs. Ofgem Q1 2027 cap (`32.69p` / `10.96p`; `+£3.82bn` on Pillar 1) | Move tariffs into one YAML block and add Q4 2026 / Q1 2027 tariff-scenario switch |
| `P0` | Reconcile Component 6B Appliances ICR MGDD 50% boundary | `uc_living_standards.py` (`simulate_appliance_icr_cohort`) | Live run returns `44.42%` PES PV (`5.58pp` below the `50%` MGDD `F.4` financial-asset threshold vs. `57%` in `RP-1` Table 4.1) with no `<50%` `D.9` reclassification guard and no `C1`/`C2` switch | Add explicit `C1`–`C3` parameter switch and automatic `<50%` `D.9` reclassification guard |
| `P0` | Wire Pillar 3 Option 2B (`v0.5.0`, `£90.7m`) into consolidated fiscal aggregation | `fiscal_reconciler.py`, `mortgage_arrears.py` | Consolidated Table 1 still carries the legacy `£0.04bn` `v0.3.0` Pillar 3 placeholder; replacing it leaves Portfolio A+ at `-£0.79bn` Yr-5 current surplus | Read live Option 2B output directly and regenerate locked consolidated tables |
| `P1` | Reconcile three-way London SPTSA bed share (`20.0%` vs. `16.2%` vs. `18.18%`) | `pbsa_capital.py`, `student_finance.py`, `config/policy_scenarios.yaml` | `pbsa_capital.py` (`20.0%`, `£5,460/yr`), `student_finance.py` (`16.2%`, `£5,391.60/yr`), and Option T1-B (`18.18%`, `£5,427.24/yr`), plus Tier 2 `£92k` vs. `£87.2k` `80/20` acquisition/new-build blend | Single YAML London bed-share and Tier 2 unit-cost definition consumed by all modules |
| `P1` | Unify `icr_core.py` loop and add `active & alive` clearance guard | `icr_core.py` (L325), `ready_reckoner.py` (L302), `student_finance.py` (L1219), `plan2_freeze.py` | Prevents mortality-cancelled borrowers being counted as cleared; removes duplicate loops across progressive `6%/12%` and `3%/6%` callers; aligns Plan 2 Year-5 `rpi_nom[k-1]` indexing | Add `active & alive` guard, support progressive PAYE matrices and optional `(N, T)` cash-flow export, align Year-5 indexing |
| `P1` | Refresh `uk_nominal_gdp_2026_bn` and fix `assess_hmt_fiscal_rules()` Investment Rule check | `config/baselines_2026.yaml`, `accounting.py`, `fiscal_reconciler.py`, `tax_funding.py` | Baseline `£2,980bn` lags OBR Oct 2026 `~£3,180–£3,198bn`; `psnfl_investment_rule_met` currently evaluates `False` because hardcoded Yr-5→Yr-10 spans SPTSA's Yr-9 peak; duplicated Track B loop; gross vs. net `F.4` in `track_a_psnfl_gilts_bn` | Refresh GDP baseline, evaluate falling window post-ramp peak, de-duplicate Track B loop, use net `F.4` |
| `P1` | Externalise hardcoded Python tables and constants into YAML | `student_finance.py`, `pbsa_capital.py`, `uc_living_standards.py`, `mortgage_arrears.py`, `fiscal_reconciler.py` | `UNIFIED_14_SUBJECTS` and calibration scalars; Split-Spec tiers/ramps/OPEX/sinking-fund and `£8.5bn`/`-£5.4bn`/Yr-58 vs. live `£10.92bn`/`-£6.26bn`/Yr-55 drift; UC 36-cell/physics/Comp 6B constants; RP-3 correlation/SDs/carry defaults; phasing and Ledger 2 maturity scalars | Move static tables and defaults into versioned YAML and reconcile stale docstrings/constants |
| `P2` | Next-version structural modelling upgrades (`v0.7.0`+) | `student_finance.py`, `pbsa_capital.py`, `fiscal_reconciler.py`, cross-pillar layer | Smooths Decile 5–6 `+16.7pp` jump vs. DfE Table 9 and Year-5 S-curve; captures combined UC/HE/RP-3/6B marginal tax rates; completes cash `D.41` interest and stock tracking | Add Markov earnings mobility, unified cross-pillar EMTR simulator, 15-yr `D.41` carry plus non-SPTSA `PSNI`, SPTSA occupancy/regional CapEx levers, and consolidated `PSND`/`PSNW` stocks |

## 5. How to re-run all external fit checks

```bash
venv/bin/pytest -q

# Re-run all external fit checks (raw downloads write strictly to gitignored data/external_benchmarks/raw/)
venv/bin/python scripts/check_uc_model_fit.py
venv/bin/python scripts/check_he_earnings_vs_external.py --refresh
venv/bin/python scripts/check_he_model_fit_and_backtest.py --refresh
venv/bin/python scripts/check_pbsa_model_fit.py
venv/bin/python scripts/check_mortgage_model_fit.py
venv/bin/python scripts/check_fiscal_model_fit.py
```

Raw downloaded PDFs, ODS/XLSX spreadsheets, and HTML snapshots write strictly to gitignored `data/external_benchmarks/raw/`. For offline or cached re-runs, omit `--refresh` on the two HE scripts (they reuse cached files by default) and pass `--skip-download` to `check_uc_model_fit.py`, `check_pbsa_model_fit.py`, `check_mortgage_model_fit.py`, and `check_fiscal_model_fit.py`.
