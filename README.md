# Project DELTA — Unified Python RAP Codebase (`delta-antigravity-engine` v0.3.2 — Release Edition v1.0)

**Single Source of Truth** Reproducible Analytical Pipeline (RAP) for **Project DELTA** — covering UK Universal Credit & Essential Living Standards (**RP-1**), Student Finance & Public Trust PBSA (**RP-2**), Mortgage Arrears Income-Contingent Lending (**RP-3**), and a unified multi-portfolio Taxation & Funding Strategy (**RP-4**: Portfolio A, Portfolio B, Portfolio A+, and Optional IHT Reserve).

Built to **UK Government Analysis Function "Duck Book" (RAP)**, **HM Treasury AQuA Book (2025)**, **HM Treasury `PES (2025) 09` FReM (effective 31 March 2026)**, **HM Treasury Green Book (Oct 2026)**, and **ONS ESA 2010 / MGDD 2022** standards.

---

## Key Anti-Defect Guarantees

1. **Zero hard-coded scorecards or plugs:** Every cell across Years 1, 5, 10, 15, 20, 25, and 50 is computed dynamically from upstream config and engine functions (`PSCBD + PSNI == PSNB` asserted across all 50 years).
2. **Mandatory parameter transmission:** Perturbation tests (`tests/test_parameter_transmission.py`) verify every policy lever shifts downstream tables monotonically.
3. **Zero circular Monte Carlo recovery:** All ICR lending recoveries (Student Loans, Mortgage Arrears, Appliances) emerge strictly from dated cohort cash-flow schedules (`icr_core.py`) — earnings → PAYE → interest → voluntary sale equity waterfall (where secured) → statutory mortality cancellation (£0 estate recovery) / term write-off → discounting.
4. **Strict valuation-rate separation (`PES (2025) 09` FReM vs. Green Book STPR):**
   - **Financial Instruments Valuation (`PES (2025) 09` FReM — `2.45%` Nominal):** Primary basis across Student Loans (`REF-FREM-35`/`40`/`SPA`), Mortgage Arrears ICR, and Appliance ICR (`2.45%` nominal across all years under `PES (2025) 09`, corresponding to HMT's indicative nominal RPI path of `3.00%` nominal to Feb 2030 and `2.10%` nominal from Feb 2030), enforcing FReM 2025–26 Ch. 8 Table 8.2 IFRS 9 Interpretation 4 (`max(intrinsic IRR, 2.45% nominal PES)`). Setting reformed student loans' contractual nominal interest equal to HM Treasury's floating annual PES nominal rate (`2.45%` nominal) collapses the DfE FReM RAB vs. ONS ESA 2010 D.99 accounting gap to `0.00pp` and locks surviving full-repayer RAB at `0.00%`. ONE unified bottom-up `75,000`-borrower cohort stratified proportionally across 14 verified LEO 2023–24 subject buckets (`450,000` English FT UG entrants) shares a single pre-drawn CRN ONS mortality vector with statutory £0 estate recovery on death. Public Trust PBSA strictly excludes LURA 2023 CPOs (`£81,800/bed` 2026 QS Surplus Public Land lead; `£103,000/bed` open-market sensitivity; true cash-flow-only PWLB amortisation).
   - **Economic / Social Cost-Benefit Appraisal ONLY:** HMT Green Book (Oct 2026) real STPR (`3.0%` Yrs 1–30, `2.5%` Yrs 31–75, `2.25%` Yrs 76+) — strictly restricted to economic CBA memo lines, never financial RAB or financial break-even calculations.
   - **ONS National Accounts:** Explicit 3-way `full_loan` / `partitioned` (`F.4` vs `D.99`) / `full_expenditure` sensitivity switch.
5. **Dual-Ledger Fiscal Discipline:**
   - **Ledger 1 (Primary Funding Ledger):** 100% gross resource, capital, and administration outlays minus matched mechanically replaced statutory spending; **£0.00 unverified offsets credited**; mechanical first-round VAT (net of financing drag) reported strictly as a separate memo line.
   - **Ledger 2 (Conditional Prevention & Multi-Horizon Ledger):** Formula-driven Low / Central / High pathways, explicit break-even hurdles, and separate unaggregated **D041** non-monetised time-poverty streams.
6. **Zero tax-base double-counting:** Every tax measure carries a unique `tax_base_id` validated before scoring; Track B transition gilts enforce a mandatory **Year 4 hard sunset (£0.00)**.

---

## Quick Start & Reproduction

```bash
# Run full deterministic RAP pipeline and generate locked outputs + SHA-256 manifest
venv/bin/python -m delta_engine.exporter --output-dir outputs/locked_tables

# Switch tax portfolio (Portfolio A Lean vs Portfolio B Broad-Base Wealth vs Portfolio A+ Reserve)
venv/bin/python -m delta_engine.exporter --portfolio portfolio_b --output-dir outputs/portfolio_b
venv/bin/python -m delta_engine.exporter --portfolio portfolio_a_plus --basket-gbp 66.0 --output-dir outputs/basket_66_sensitivity

# Execute full pytest assurance suite
venv/bin/pytest
```

## Phase 1 Provisional Flags

Provisional Phase 1 joint strata splits (e.g., 36-cell Stat-Xplore UC joint archetype × tenure × RUC weights, EPC weights by tenure, Month-6 FCA bank-restructuring cure rate, and non-graduate borrower re-employment cohorts) are explicitly tagged with Evidence Badge `D` and `phase2_refinement_flag=true` in [`data/assumptions_register.csv`](data/assumptions_register.csv) for Phase 2 Stat-Xplore / FRS / LEO / WAS microdata replacement.
