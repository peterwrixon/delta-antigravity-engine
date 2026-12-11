# Project DELTA Model v0.5.0-dev — Locked RP-3 Mortgage Protection Tables

> **Provenance:** Auto-generated deterministically by `src/delta_engine/mortgage_arrears.py` from `config/rp3_mortgage_v050.yaml` (`N = 40,000` stratified 10-decile paths, NumPy CRN seed `20261211`, UK mortgaged stock `8,700,000`). Formatted via `src/delta_engine/table_formatter.py` under `config/presentation_standards.yaml` v1.3. Zero hand-edited figures. `RP-1`, `RP-2`, `RP-4`, and `v0.4.1` locked outputs remain strictly isolated.

## PROSE AND TABLE DRAFTING CONTRACT (Auto-Generated from `config/presentation_standards.yaml` v1.3)

> **Mandatory Drafting and Verification Rules for All Downstream Research Papers (RP) and Policy Papers (PP):**
> 1. **Fiscal Table Sign Convention (`borrowing_impact`):** Positive (`+`) increases public sector borrowing or debt; negative (`-`) reduces borrowing or debt (surplus or saving). Every borrowing-impact table (`F1`, `F2`) carries an explicit bold **Sign convention** banner. Units (£ billion, constant 2026 prices) appear once in titles or column headers, never repeated inside numeric cells.
> 2. **Zero vs. Negligible, Subset Discipline and Cell Hygiene:** Exact structural zeros display as `0.0` (signed zeros `+0.0`, `+0.00`, `-0.0`, `-0.00` are banned); non-zero flows with `0 < |x| < 0.05bn` display as `neg`. Strictly one datum per cell; all numeric columns right-aligned (`---:`); reserve indented `of which:` strictly for additive subsets and use `Memo:` for excluded or sensitivity lines; zero `&` or word slashes in headers.
> 3. **CBG 2026-27 Budgeting Standard (`CBG_2026_27`):** Classify departmental budgets strictly under `RDEL`, `CDEL`, `RAME` (student-loan impairments and depreciation), and `CAME`. Legacy `RF RDEL` terminology is prohibited.
> 4. **Prose Numeracy, Complementary Rounding and Zero Inline Monospace (RP Mode vs. PP Mode):** Maximum **3 distinct numerical figures per sentence** across prose. Leading `+` or `-` signs are banned in prose (write "reduces borrowing by £1.6 billion" or "surplus of £0.2 billion"). Use `to` for numeric ranges and `and` instead of `&`. Complementary `.5%` shares must sum cleanly to 100% (retain 1 d.p., e.g. 53.5% and 46.5%, never 54% and 47%). In **Policy Papers (`PP-*`)**, inline monospace backticks are banned (use plain-English display aliases: portfolio_a_plus -> Portfolio A+, portfolio_b -> Portfolio B, portfolio_a -> Portfolio A, split_spec_s11001_v040 -> Split-Spec S.11001 SPTSA) and shorthand ("per yr", "/yr", "Yrs ") is prohibited; round prose macro £bn to nearest £0.1 billion or £1 billion, modelled percentages to whole numbers (except complementary .5% pairs), and per-person or per-bed figures to 2 significant figures or nearest £100/£500, while preserving exact statutory anchors (statutory tuition fee caps and thresholds (£9,790, £25,000, £4,500, £5,500); fixed SPTSA weekly rents (£127.50/week, £172.50/week); HM Treasury PES nominal rate (2.45%); official provider counts (136 deficit, 73 at-risk, 15 acute)) and keeping all PP tables at exact locked model values for 1:1 CTRL-F reconciliation into RPs.
> 5. **Mandatory Cross-Basis Footnotes, OBR Headroom Anchors and Verbatim Notice:** Whenever both DfE FReM RAB and ONS D.99 capital transfer appear, or pre-tax standalone PSNW and consolidated post-tax PSNW appear, add an explicit reconciliation footnote. Whenever fiscal-rule headroom is cited, anchor explicitly to the OBR October 2026 £15.0 billion Stability Rule headroom and £24.0 billion Investment Rule headroom. Every RP and PP must include the verbatim Independent Commission Notice.
> 6. **Authorial Voice, Non-Partisan Guardrail and Dual-Ledger Firewall (`independent_analyst`):** Prefer "this paper proposes / modelling indicates / is designed to"; avoid "Project DELTA fixes / PP-2 legislates / guarantees". Political-party attribution tables are prohibited (`ban_political_party_attribution_tables: true`); map scrutiny strictly to neutral analytical lenses. Enforce **£0.0 billion unverified prevention or HMO-release credits in Ledger 1** across all primary funding scorecards.
> 7. **Dual-Output Visuals Standard:** Produce every chart in dual mode—exact locked JSON specs (`ppX_charts_spec.json` for Astro/MDX Chart.js) plus 300 DPI static PNGs on plain `#FFFFFF` backgrounds with strictly single-axis panels (zero dual-axis charts) using the UK Government Analysis Function accessible palette.

### Table 5: RP-3 Option 2B Headline Dual-Ledger Scorecard (Primary Lead)

**Sign convention:** Positive (+) increases public sector borrowing or debt; negative (-) reduces borrowing or debt (surplus or saving). All figures in £ million per year, constant 2026 prices (HM Treasury PES (2025) 09 FReM 2.45% nominal) unless stated.

| Scorecard Line Item (CBG 2026-27 Control) | Ledger 1 Base (£m) | Ledger 1 Managed OBC (£m) | Memo or Rate |
|---|---:|---:|---|
| Gross Annual Shocked UK Mortgaged Households (Gate 1) | — | — | 400,209 households |
| Annual RP-3 Claims (1-Month Wait, Arch C, 62% Voluntary Take-Up) | — | — | 116,725 claims (100% cap: 188,265) |
| Mean Loan Advance per Claimant (Mean Paid Spell) | — | — | £5,107 over 6.6 months |
| Gross Annual RP-3 Loan Outlay (F.4 Financial Asset plus D.99) | 596.1 | 596.1 | 100.0% of cohort advance |
|   of which: Recoverable F.4 Financial Asset (PES 2.45% PV) | 563.0 | 563.0 | 94.44% PV recovery |
|   of which: Ex-Admin Loan RAB Impairment (RAME D.99 PSNI) | +33.1 | +33.1 | 5.56% ex-admin FReM RAB |
| Operational Origination and RTI Servicing Admin (RDEL PV) | +41.0 | +49.2 | +20% Managed OBC uplift |
| IT Platform Capital Amortisation Memo (10-Year CDEL Equivalent) | +4.0 | +8.0 | £40.0m Base to £80.0m OBC |
| Unverified Temporary Accommodation Savings Credit (Ledger 1) | 0.0 | 0.0 | Hard Dual-Ledger Firewall |
| Unverified DWP SMI Admin Offset Credit (Ledger 1) | 0.0 | 0.0 | Hard Dual-Ledger Firewall |
| Total All-In Annual Net Fiscal Cost (PSNB Impact, Gate 1) | +78.1 | +90.3 | 15.15% all-in Managed OBC RAB |
| Memo: Gate 2 Refinancing-Shock Backstop (6,600 Annual Claims) | +4.2 | +4.7 | £33.7m gross outlay |
| Memo: Combined Dual-Gate All-In Annual Net Fiscal Cost | +82.3 | +95.0 | 123,325 combined claims |
| Memo: Ledger 2 Break-Even vs 1-Year Whole-of-Gov TA (£19,500) | — | — | 4,633 cases (3.97% of claims) |
| Memo: Ledger 2 Break-Even vs 1-Year LA-Only TA (£10,987) | — | — | 8,223 cases (7.04% of claims) |
| Memo: Ledger 2 Break-Even vs 2-Year Modal Family TA (£39,000) | — | — | 2,317 cases (1.98% of claims) |

*Source: Project DELTA Model v0.5.0-dev (`config/rp3_mortgage_v050.yaml`, `N = 40,000`, seed `20261211`). Option 2B applies a 1-month waiting period (62% voluntary opt-in take-up; 100% eligible ceiling = 188,265 claims / £961.5m), cliff-free Architecture C savings gate, Months 1 to 6 full contractual C&I support, Months 7 to 18 equity-backed support (auto-IO if LTV > 85%), full floating 2.45% PES interest capped stochastically at UK CPI (BoE/OBR 2.00% mean, 1.00pp SD, floored at 0.00%; mean effective rate 1.79%), 11% combined UG-ICR stacking cap, £10,000 borrower equity floor, and 36-month bank principal clawback. Property sale costs retained at 3.0% for T19 parity (2.5% conveyancing sensitivity logged in config).*

> **Statutory Sequencing Design Note (30-Month Mortgage Charter Stacking — Outside Cash-Flow Model):** Because RP-3 maintains 100% on-time contractual servicing (`Status 0`) for up to 18 months, a borrower's first missed contractual mortgage payment cannot occur before Month 19. Consequently, the existing voluntary **12-month HM Treasury Mortgage Charter repossession moratorium** (~97% UK market coverage, reinforced by binding FCA MCOB 13 rules and the statutory Pre-Action Protocol, with optional primary-Act codification for the remaining ~3% non-signatory lenders) stacks sequentially on top of RP-3 to deliver **30 months (2.5 years)** of continuous housing protection before forced repossession.

### Table 5A (Part 1): 10-Decile Distributional Matrix — Option 2B Primary Lead (Full 2.45% PES Capped at CPI)

| Income Decile | Annual Claims | Mean Advance (£) | Gross Outlay (£m) | RTI PV (%) | Equity Sale PV (%) | FReM RAB (%) | Full Nominal Repay (%) | Median Clearance (Years) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| D1 | 5,964 | 3,535 | 21.1 | 0.8 | 89.7 | 9.47 | 99.9 | 15.0 |
| D2 | 8,837 | 3,735 | 33.0 | 3.8 | 86.8 | 9.34 | 100.0 | 14.0 |
| D3 | 12,326 | 3,924 | 48.4 | 9.6 | 81.8 | 8.60 | 99.9 | 11.0 |
| D4 | 13,798 | 4,229 | 58.3 | 19.4 | 73.1 | 7.49 | 99.9 | 10.0 |
| D5 | 14,068 | 4,323 | 60.8 | 28.8 | 64.8 | 6.35 | 99.8 | 8.0 |
| D6 | 13,406 | 4,802 | 64.4 | 38.0 | 56.5 | 5.56 | 99.8 | 6.0 |
| D7 | 14,476 | 5,185 | 75.1 | 47.0 | 47.9 | 5.14 | 99.7 | 5.0 |
| D8 | 13,380 | 5,428 | 72.6 | 52.0 | 43.6 | 4.40 | 99.9 | 4.0 |
| D9 | 11,675 | 6,722 | 78.5 | 55.5 | 41.2 | 3.35 | 100.0 | 3.0 |
| D10 | 8,795 | 9,550 | 84.0 | 70.1 | 27.1 | 2.83 | 100.0 | 2.0 |
| UK Weighted Total | 116,725 | 5,107 | 596.1 | 39.4 | 55.1 | 5.56 | 99.9 | 6.0 |

*Source: Project DELTA Model v0.5.0-dev (`N = 40,000`, 4,000 paths per decile). Equity Sale PV (%) includes 36-month bank principal clawback recovery. FReM RAB (%) is ex-admin loan impairment discounted at 2.45% nominal PES (2025) 09.*

### Table 5A (Part 2): 10-Decile Distributional Matrix — Option 2A Sensitivity (Tiered 0.00% Core and 2.45% Upper)

| Income Decile | Annual Claims | Mean Advance (£) | Gross Outlay (£m) | RTI PV (%) | Equity Sale PV (%) | FReM RAB (%) | Full Nominal Repay (%) | Median Clearance (Years) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| D1 | 5,964 | 3,535 | 21.1 | 0.8 | 69.6 | 29.65 | 99.9 | 15.0 |
| D2 | 8,837 | 3,735 | 33.0 | 3.5 | 67.6 | 28.88 | 100.0 | 14.0 |
| D3 | 12,326 | 3,924 | 48.4 | 8.9 | 64.5 | 26.58 | 99.9 | 11.0 |
| D4 | 13,798 | 4,229 | 58.3 | 17.9 | 59.1 | 23.01 | 99.9 | 9.0 |
| D5 | 14,068 | 4,323 | 60.8 | 26.8 | 53.3 | 19.91 | 99.8 | 8.0 |
| D6 | 13,406 | 4,802 | 64.4 | 35.3 | 47.2 | 17.48 | 99.8 | 6.0 |
| D7 | 14,476 | 5,185 | 75.1 | 44.0 | 40.5 | 15.56 | 99.7 | 5.0 |
| D8 | 13,380 | 5,428 | 72.6 | 48.9 | 37.9 | 13.22 | 99.9 | 4.0 |
| D9 | 11,675 | 6,722 | 78.5 | 53.0 | 36.5 | 10.58 | 100.0 | 3.0 |
| D10 | 8,795 | 9,550 | 84.0 | 67.4 | 24.6 | 7.99 | 100.0 | 2.0 |
| UK Weighted Total | 116,725 | 5,107 | 596.1 | 37.2 | 45.7 | 17.06 | 99.9 | 6.0 |

*Source: Project DELTA Model v0.5.0-dev (exact Common Random Numbers against Part 1). Option 2A charges 0.00% nominal on advances up to the decile Regional P75 cap and 2.45% PES above P75; higher FReM RAB reflects the 2.45% real-time interest concession on core advances.*

### Table 5B: HM Treasury Green Book IT Capital, Operational Administration and Optimism Bias Schedule

| Cost Component (CBG 2026-27 Control) | Base Estimate (£m) | Managed OBC (£m) | Unmitigated Upper (£m) | Green Book Basis or Benchmark |
|---|---:|---:|---:|---|
| IT Build Capital Years 0 to 2 (One-Off CDEL) | 40.0 | 80.0 | 120.0 | +100% Managed OBC; +200% Equipment Upper |
| Memo: 10-Year Software Lifecycle Amortisation | 4.0 | 8.0 | 12.0 | Linear 10-year IT lifecycle equivalent per year |
| Annual Claim Origination Admin (RDEL, £60 per claim) | 7.0 | 8.4 | 9.9 | One Login, AISP, Token API, Land Reg, Hub |
| Annual Steady-State RTI Servicing Admin (RDEL, £38 per loan) | 41.9 | 50.3 | 59.1 | SLC ARA 2025-26: £35.26 cash / £38.30 DEL |
| Total Steady-State Annual Admin (RDEL Cash) | 48.9 | 58.7 | 68.9 | +20% Managed OBC; +41% Outsourcing Upper |
| Cohort-PV Origination and Servicing Admin (RDEL at 2.45% PES) | 41.0 | 49.2 | 57.8 | 1,102,505 steady-state active loans |
| Ex-Admin Loan RAB Impairment (RAME D.99 PSNI) | 33.1 | 33.1 | 33.1 | 5.56% of £596.1m gross outlay |
| All-In Annual Net Fiscal Cost (Loan RAB plus PV Admin plus IT Amort) | 78.1 | 90.3 | 103.0 | 15.15% Managed OBC all-in RAB |
| Memo: IT Build Works-Duration Optimism Bias | — | — | — | +54% upper duration bound (24m to 37m) |
| Memo: DWP Live SMI Cash Outlay Comparator (2024-25 ARA) | 46.4 | 46.4 | 46.4 | ~14,500 active loans; £0.0m offset credited |
| Memo: Unverified DWP SMI Admin Offset Credited in Ledger 1 | 0.0 | 0.0 | 0.0 | Hard Dual-Ledger Firewall |

*Source: HM Treasury Green Book (October 2026) Supplementary Optimism Bias Guidance (Equipment and Development +200% upper / +100% Managed OBC; Outsourcing and Operational +41% upper / +20% Managed OBC; Works Duration +54%); SLC Annual Report and Accounts 2025-26 (£35.26 cash RDEL / £38.30 total DEL per borrower); DWP ARA 2024-25 (£46.4m SMI cash outlay).*

### Table 5C: Policy Architecture, Waiting-Period, Interest-Rate and Discount-Curve Sensitivity Matrix

**Sign convention:** Positive (+) increases public sector borrowing or debt; negative (-) reduces borrowing or debt (surplus or saving). All figures in £ million per year, constant 2026 prices (Common Random Numbers, N = 40,000) unless stated.

| Scenario or Sensitivity | Annual Claims | Gross Outlay (£m) | Nominal Rate (%) | Ex-Admin RAB (%) | Ex-Admin RAB (£m) | Managed All-In Cost (£m) | Full Repay (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Option 2B Primary Lead (1m Wait, 62% Take-Up, 2.45% PES <= CPI) | 116,725 | 596.1 | 1.79 | 5.56 | +33.1 | +90.3 | 99.9 |
| Option 2A Sensitivity (1m Wait, 62% Take-Up, 0% Core and 2.45% Upper) | 116,725 | 596.1 | 0.00 | 17.06 | +101.7 | +158.3 | 99.9 |
| Option 1 Low-Strict (1m Wait, 62% Take-Up, <£6k Gate, M7-12 P75, 4%) | 85,326 | 373.2 | 1.79 | 5.61 | +20.9 | +67.3 | 99.9 |
| Option 3 Universal 0-Day (0d Wait, 55% Take-Up, Uncapped, 3/6/8%) | 147,778 | 616.4 | 0.00 | 16.78 | +103.4 | +170.7 | 99.9 |
| Wait Sensitivity: Option 2B at 0-Day Wait (55% Take-Up) | 147,778 | 616.2 | 1.79 | 5.46 | +33.7 | +101.8 | 99.9 |
| Wait Sensitivity: Option 2B at 3-Month Wait (70% Take-Up) | 90,648 | 537.1 | 1.79 | 5.61 | +30.1 | +77.4 | 99.9 |
| Capacity Stress Test: Option 2B at 100% Eligible Take-Up | 188,265 | 961.5 | 1.79 | 5.56 | +53.4 | +140.8 | 99.9 |
| Self-Financing Spread Sensitivity (PES +100 bps, Exceeds 2.0% CPI Target) | 116,725 | 596.1 | 3.45 | -9.71 | -57.9 | 0.0 | 99.9 |
| Discount Sensitivity: Option 2B at 3.64% PES Provisions ST | 116,725 | 596.1 | 1.79 | 14.12 | +84.2 | +141.4 | 99.9 |
| Discount Sensitivity: Option 2B at 4.22% PES Provisions MT | 116,725 | 596.1 | 1.79 | 17.75 | +105.8 | +163.0 | 99.9 |
| CBA Memo: Option 2B at Green Book STPR (3.0% Real, 5.06% Nom) | 116,725 | 596.1 | 1.79 | 22.47 | +134.0 | +191.2 | 99.9 |
| Stress Test: -15% Year-1 HPI Crash (With 36m Bank Clawback) | 116,725 | 596.1 | 1.79 | 6.33 | +37.8 | +95.0 | 98.8 |
| Stress Test: -15% Year-1 HPI Crash (Without Bank Clawback) | 116,725 | 596.1 | 1.79 | 6.50 | +38.7 | +96.0 | 98.8 |
| Memo: Live SMI Structural Comparator (3m UC Wait, 4.50%, 0% RTI) | 69,017 | 347.3 | 4.50 | -32.88 | -114.2 | -67.6 | 99.9 |

*Source: Project DELTA Model v0.5.0-dev. Nominal Rate (%) reports the mean effective core-tier accrual rate (under Option 2B, `min(2.45% PES, CPI_t)` with stochastic UK CPI anchored to BoE/OBR 2.00% mean and 1.00pp SD averages 1.79% nominal; Option 2A and Option 3 charge 0.00% on core advances up to P75 and `min(2.45%, CPI_t)` above P75). Voluntary opt-in take-up is calibrated to 55% (0-day wait), 62% (1-month wait lead), and 70% (3-month wait), with the 100% Capacity Stress Test showing full statutory eligibility (188,265 claims, £961.5m gross outlay). The Self-Financing Spread solver converges at 3.45% nominal (+100 bps above 2.45% PES; Managed All-In Cost = -0.02m), breaching the 2.00% BoE/OBR CPI target and confirming why Option 2B funds lean RDEL civic infrastructure directly. Under the -15% Year-1 HPI crash, the 36-month bank principal clawback recovers £1.0m of PV write-offs (cutting ex-admin RAB from 6.50% to 6.33%).*

### Table 5D: Where Does the Subsidy End Up? — Economic Incidence and Counterfactual Comparison

| Programme or Subsidy Incidence Component | Annual Fiscal Cost (£m) | Cost per Household (£) | Share of RP-3 Option 2B (%) | Economic Destination and Recoverability |
|---|---:|---:|---:|---|
| RP-3 Option 2B Total Managed OBC Net Fiscal Cost | 90.3 | 774 | 100.0 | 94.4% of gross loan outlay recovered in PV |
|   of which: Lean Non-Profit Public Civic Infrastructure (IT plus RDEL) | 57.2 | 490 | 63.3 | Digital verification, Land Reg, HMRC RTI servicing |
|   of which: Borrower Protection Loan RAB (CPI Cap and £10k Equity Floor) | 33.0 | 283 | 36.6 | Non-recourse equity shield and CPI cap protection |
|   of which: Post-Clawback Residual Lender Principal Exposure | 0.1 | 1 | 0.1 | Capped by 36-month 100% bank principal clawback |
| Memo: RP-3 Option 2A (Tiered 0.00% Core and 2.45% Upper) | 158.3 | 1,356 | — | Higher borrower interest subsidy; 0% core rate |
| Counterfactual: English Temporary Accommodation (1-Year Whole-of-Gov) | 2,609.0 | 19,500 | — | £2,930m gross, of which £1,780m nightly-paid and B&B; £1,470m council General Fund net; 0.0% recovered |
| Counterfactual: English Temporary Accommodation (2-Year Modal Family) | — | 39,000 | — | 0.0% recovered; 50.4x RP-3 unit cost; private B&B landlords |
| Counterfactual: UC Local Housing Allowance (Private-Landlord Grant) | — | 11,400 | — | 0.0% recovered; permanent non-repayable landlord transfer |

*Source: Project DELTA Model v0.5.0-dev and MHCLG 2025/26 RO4 Temporary Accommodation statistics. RDEL administration is scored strictly as lean non-profit public civic infrastructure required to operate repayable household liquidity (never framed as an employment or job-creation stimulus). Under Option 2B, per-household Exchequer net fiscal cost is 25.2x lower than 1 year in English Temporary Accommodation and 50.4x lower than a 2-year modal family TA stay. English TA whole-of-government net spend (£2,609.0m, matching £19,500 per household-year across ~133,800 average TA households) reflects £2,930m gross expenditure (of which £1,780m nightly-paid and B&B) and £1,470m council General Fund net, with 0.0% recovered. Component shares are rounded independently to 1 d.p.*
