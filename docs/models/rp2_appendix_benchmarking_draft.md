# Appendix Draft (RP-2): External Benchmarking and Early-Career Backtesting (`Model v0.6.0`)

*Status: Integrated into Research Paper 2 (`RP-2`) as Section 8.4 (`manuscripts/RP-2/RP-2.md`) ahead of the `v1.1` release tag. Retained here as the standalone benchmarking digest; full CSV-backed tables, data download scripts, and sub-model equations are maintained in `docs/models/he_student_loans.md`, `scripts/check_he_model_fit_and_backtest.py`, and `data/external_benchmarks/he_model_fit_summary_v0.6.0.csv`.*

---

## A.1 Scope: Model-to-Model Benchmarks vs. Administrative Outturns

Before evaluating worked design alternatives (such as `2.45%` floating HM Treasury PES alignment, non-profit public student housing, or audited Net TRAC fees), `Model v0.6.0` is checked against four official 2026 UK statistical releases. Two of these are **model-to-model benchmarks** against the Department for Education's (DfE) own 40-year microsimulation forecasts (published 9 July 2026 and 27 August 2026), and two are **administrative outturn checks** against HMRC-linked graduate earnings (DfE LEO `2023–24`, published 25 June 2026) and realised Plan 2 cash repayments (Student Loans Company, published 18 June 2026). Plan 5 cannot yet be backtested against realised full-year cash outturns because its first entering cohort reached Statutory Repayment Due Date (SRDD) in April 2026.

---

## A.2 Plan 5 and Plan 2 Headline and Decile Benchmark (vs. DfE July 2026)

On headline current-law Plan 5 and Plan 2 valuations, `Model v0.6.0` broadly tracks DfE's July 2026 forecast (`long_4b.csv`, `long_4c.csv`, `long_5.csv`, and `key_statistics_ay.csv`):

| Headline Metric (Full-Time Undergraduate) | Model v0.6.0 | DfE Jul 2026 | Difference | Basis |
|---|---:|---:|---:|---|
| Plan 5 Mean Borrowing (£) | 45,190 | 45,190 | 0 | Exact anchor (2025–26 FT UG) |
| Plan 5 DfE FReM RAB (%) | 32.33 | 33 | -0.67 pp | Financial budgeting basis |
| Plan 5 ONS Transfer Proportion (%) | 30.30 | 34 | -3.70 pp | National Accounts `D.99` basis |
| Plan 5 Forecast Full Repayment (%) | 52.5 | 55 | -2.5 pp | 40-year write-off term |
| Plan 2 DfE FReM RAB (%) | 38.33 | 39 | -0.67 pp | Financial budgeting basis |
| Plan 2 ONS Transfer Proportion (%) | 52.80 | 56 | -3.20 pp | Both show large ONS > DfE wedge |

Across DfE Table 9's 10 lifetime earnings deciles (`long_9.csv`, real terms), the model aligns closely at the bottom and top of the distribution but repays a higher share in middle deciles:

| Lifetime Earnings Decile | Model v0.6.0 Real Repaid (£ / % Starting Debt) | DfE Table 9 Total (£ / % Outlay) | Gap (pp) |
|---|---:|---:|---:|
| Decile 1 (Lowest 10%) | £3,252 (7.3%) | £3,300 (8%) | -0.7 pp |
| Decile 2 | £10,247 (22.9%) | £7,100 (18%) | +4.9 pp |
| Decile 3 | £19,580 (43.2%) | £13,800 (34%) | +9.2 pp |
| Decile 4 | £19,995 (45.4%) | £20,000 (49%) | -3.6 pp |
| Decile 5 | £36,655 (83.2%) | £26,600 (67%) | +16.2 pp |
| Decile 6 | £44,179 (99.7%) | £33,500 (83%) | +16.7 pp |
| Decile 7 | £45,058 (101.5%) | £37,000 (93%) | +8.5 pp |
| Decile 8 | £45,844 (101.6%) | £40,600 (99%) | +2.6 pp |
| Decile 9 | £47,332 (101.6%) | £41,600 (101%) | +0.6 pp |
| Decile 10 (Top 10%) | £49,605 (101.9%) | £42,600 (102%) | -0.1 pp |

A parallel check against DfE's August 2026 release (*Proportion forecast to fully repay by Year-5 earnings band*) diagnoses why Deciles 5 and 6 diverge by up to `+16.7pp`. In `Model v0.6.0`, `82%` of individual earnings variance is permanent and the `28.5%` low-attachment group remains permanently in the low-attachment regime. As a result, the model's Year-5 full-repayment curve is steeper than DfE's: lower below `£20,000` (`9.5%–13.1%` vs. `39%–47%`, where DfE allows temporary low earners to move up later in life) and higher between `£25,000` and `£45,000` (`70.7%–94.8%` vs. `56%–79%`, where DfE allows more mid-career part-time spells). While aggregate cohort RAB aligns within `0.7pp`, `v0.7.0` will introduce Markov regime switching to smooth middle-decile mobility.

---

## A.3 By-Subject Earnings Fit (vs. DfE LEO 2023–24) and Lifecycle Shape

Comparing the 75,000-borrower panel's positive-earning medians (`earnings > 0`, constant 2026 prices) against DfE LEO `2023–24` England First-Degree HMRC outturns confirms that relative subject slopes track empirical progression closely across direct `1:1` subjects once longitudinal `+1.2%/yr` real AWE growth is stripped out:

| Selected Subject (Mapping Type) | Yr 1 Median (Model vs. LEO) | Yr 5 Median (Model vs. LEO) | Yr 10 Median (Model vs. LEO) | De-Trended Y10/Y1 Ratio |
|---|---:|---:|---:|---:|
| 5. Economics (`Direct 1:1`) | £26,964 vs. £30,700 | £47,160 vs. £51,200 | £70,444 vs. £71,400 | 2.35 vs. 2.33 |
| 6. Business and Management (`Direct 1:1`) | £22,916 vs. £26,000 | £32,317 vs. £35,100 | £41,384 vs. £42,100 | 1.62 vs. 1.62 |
| 9. Humanities, History and Languages (`Composite`) | £20,024 vs. £23,099 | £29,762 vs. £31,373 | £37,446 vs. £37,292 | 1.68 vs. 1.61 |
| 11. Nursing and Midwifery (`Direct 1:1`) | £29,473 vs. £34,000 | £33,777 vs. £37,300 | £36,938 vs. £38,400 | 1.12 vs. 1.13 |
| 12. Allied Health ex-Nursing (`Composite`) | £23,684 vs. £27,799 | £34,149 vs. £34,778 | £39,214 vs. £37,085 | 1.49 vs. 1.33 |
| **All-Graduate Aggregate (`Direct 1:1`)** | **£22,780 vs. £26,000** | **£31,934 vs. £33,300** | **£39,531 vs. £38,800** | **1.56 vs. 1.49** |

Three transparent limitations stand out from the subject and lifecycle checks:
1. **Level gap against AWE-uprated 2026 LEO:** Official ONS `KAB9` nominal wages rose `+12.8%` (`×1.1285`) from tax year `2023–24` to `2026` YTD (`+8.2%` CPI). Because `LEO_2023_TO_2026_SCALAR = 0.860` acts as a downward SLC-pool calibration scalar rather than an inflation uprater, positive-earning simulated medians sit `22.4%` below AWE-uprated LEO at Year 1, narrowing to `9.7%` below by Year 10.
2. **Narrower Year-10 dispersion:** LEO Year 10 interquartile ranges widen sharply from Year 5 (`£19.0k → £28.2k` overall; `£20.0k → £41.0k` in Medicine), whereas `Model v0.6.0` fixes `late_sigma_boost = 0.00` on 9 of 14 subjects and understates Year 10 IQR (`£23.3k` overall; `£21.6k` in Medicine).
3. **Post-50 lifecycle shape:** Against DfE GLMS `2024` (`£42,000` for ages `16–64` vs. `£34,000` for ages `21–30`, ratio `1.24`), `Model v0.6.0`'s de-trended ratio is `1.30` (`1.59` longitudinal) and continues rising through ages `51–60` (`1.45` de-trended) without a late-career earnings plateau or part-time dip.

---

## A.4 Plan 2 Early-Career Administrative Outturn Backtest (vs. SLC June 2026)

Comparing `Model v0.6.0`'s simulated Plan 2 cohort (`£52,000` starting balance, `£29,385` threshold) against realised SLC HMRC repayments across complete tax years through FY `2024–25` (`slcsp012026.xlsx`, Tables `4A`, `4C`, `4E`, `5A`) shows close cumulative cash alignment on recent cohorts and predictable structural divergence on older cohorts:

| Plan 2 SRDD Cohort | SLC Starting Avg Balance (£) | Complete Yrs (to 2024–25) | SLC HMRC Payers % (Final Yr) | Model Same-Horizon Payers % | SLC Cum. HMRC Repaid (% Start Bal) | Model Cum. Repaid (% Start Bal) |
|---|---:|---:|---:|---:|---:|---:|
| 2017 (8 yrs) | 32,330 | 8 | 70.8% | 54.4% | 14.3% (17.1% incl. direct/vol.) | 10.0% |
| 2019 (6 yrs) | 35,670 | 6 | 69.9% | 50.2% | 8.1% (10.1% incl. direct/vol.) | 5.9% |
| 2021 (4 yrs) | 44,720 | 4 | 67.8% | 42.0% | 3.6% (4.5% incl. direct/vol.) | 2.8% |
| 2023 (2 yrs) | 44,380 | 2 | 58.1% | 27.6% | 1.3% (1.9% incl. direct/vol.) | 0.9% |
| 2024 (1 yr) | 48,250 | 1 | 50.0% | 19.2% | 0.5% (0.8% incl. direct/vol.) | 0.3% |

On recent `2021–2024` cohorts (`£44k–£48k` starting balances), simulated cumulative cash repayments track realised HMRC cash within `0.2–0.8pp`. On older `2017–2019` cohorts (`£32k–£36k` starting balances), cumulative SLC percentages are `2.2–4.3pp` higher because earlier cohorts entered on smaller nominal debts and lower early thresholds (`£21,000` in `2017–18`, `£25,000` in `2018–19`), while real-world monthly PAYE collects small amounts from short-term earnings spikes (`45.8%` paying an average `£410` in Year 1 vs. `19.2%` paying `£870` in an annual PAYE model). Voluntary and direct overseas repayments (`~2.8pp` over 8 years on the `2017` cohort) are also out of scope in `Model v0.6.0`.

---

## A.5 Summary of Interpretation Caveats

Results from `Model v0.6.0` are best read as **comparative policy estimates across worked design alternatives** holding one 75,000-borrower population constant (Common Random Numbers), rather than exact predictions of individual borrower repayment dates or single-year cash collections. In particular: (1) Table A.2 compares two models rather than 40-year outturns; (2) open subject-level HMRC data stops at Year 10; (3) the current build uses annual PAYE steps and omits voluntary early repayments and overseas enforcement; and (4) historical Plan 2 cohorts faced changing thresholds, `2022–25` Prevailing Market Rate interest caps, and the `2020–21` pandemic earnings shock not present in a steady-state 2026 baseline.
