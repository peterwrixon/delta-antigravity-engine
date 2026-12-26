## Section 4: Who Benefits, What It Costs and How It Is Funded

### How Repayment and Protection Spread Across Income Groups

A national mortgage safety net must work fairly across every rung of the earnings ladder. To test how RP-3 Option 2B behaves across Britain's 8.7 million mortgaged households, Model v0.5.0 simulates 40,000 individual borrower paths split evenly across all ten UK household income deciles.

Claim volumes peak among middle-income working families in Deciles 4 to 7, where roughly 13,400 to 14,500 households draw support each year in each band. By contrast, claims drop sharply in the highest income band, Decile 10, down to around 8,800 households. That self-filtering happens automatically because Architecture C screens out cash-liquid households without imposing arbitrary retrospective rules on existing family homes.

Crucially, Option 2B's twin-engine recovery rail adapts naturally to each family's post-shock income. Across the whole UK cohort, modelling indicates 94% of gross advances are recovered in present value, rising to 99.9% in nominal terms. Present-value recovery splits cleanly between 39% collected through HMRC Real Time Information (RTI) earnings deductions and 55% settled through eventual voluntary property sales.

The division of labour between those two engines delivers strong distributional fairness:

* **Lower-income households (Deciles 1 to 3):** Borrowers returning to work below the £24,500 earnings threshold pay £0 per month through payroll. Almost all of their balance clears calmly over a median 11 to 15 years through eventual property sale, keeping monthly household budgets protected.
* **Middle-income working families (Deciles 4 to 7):** Recovery balances evenly between gradual payroll deductions and long-term property equity, clearing over a median 5 to 10 years.
* **Higher earners (Deciles 8 to 10):** Households returning to well-paid roles clear their balance swiftly over a median 2 to 4 years, repaying 52% to 70% through progressive payroll deductions.
* **Progressive taxpayer support:** Because the 2.45% HM Treasury Public Expenditure System (PES) interest rate is capped stochastically at UK Consumer Prices Index (CPI) inflation, the modest 66 basis point average discount wedge compounds strictly over repayment length. Ex-administration loan write-offs therefore slope progressively from around 9% in Decile 1 down to just 3% in Decile 10, averaging 6% nationwide.

### Table 2: 10-Decile Distributional Recovery Profile — Option 2B Primary Lead (Locked Model v0.5.0)

| Income Decile | Annual Claims | Mean Advance (£) | Gross Outlay (£m) | RTI PV (%) | Equity Sale PV (%) | FReM RAB (%) | Full Nominal Repay (%) | Median Clearance (Years) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| D1 | 5,964 | 3,544 | 21.1 | 0.8 | 89.7 | 9.48 | 99.9 | 15.0 |
| D2 | 8,840 | 3,746 | 33.1 | 3.8 | 86.9 | 9.34 | 100.0 | 14.0 |
| D3 | 12,326 | 3,943 | 48.6 | 9.6 | 81.8 | 8.61 | 99.9 | 11.0 |
| D4 | 13,803 | 4,262 | 58.8 | 19.3 | 73.2 | 7.50 | 99.9 | 10.0 |
| D5 | 14,068 | 4,349 | 61.2 | 28.8 | 64.9 | 6.38 | 99.8 | 8.0 |
| D6 | 13,412 | 4,845 | 65.0 | 37.8 | 56.6 | 5.59 | 99.8 | 6.0 |
| D7 | 14,484 | 5,220 | 75.6 | 46.9 | 48.0 | 5.17 | 99.7 | 5.0 |
| D8 | 13,420 | 5,456 | 73.2 | 51.8 | 43.8 | 4.42 | 99.9 | 4.0 |
| D9 | 11,684 | 6,757 | 78.9 | 55.3 | 41.3 | 3.35 | 100.0 | 3.0 |
| D10 | 8,795 | 9,576 | 84.2 | 70.0 | 27.1 | 2.83 | 100.0 | 2.0 |
| UK Weighted Total | 116,797 | 5,136 | 599.8 | 39.3 | 55.2 | 5.57 | 99.9 | 6.0 |

*Source: Project DELTA Model v0.5.0 locked tables (Table 5A Part 1; N = 40,000, 4,000 paths per decile). Reconciles 1:1 with RP-3.md. Equity Sale PV includes 36-month bank principal clawback recovery. FReM RAB is ex-administration loan impairment discounted at 2.45% nominal HM Treasury PES (2025) 09. Under the Option 2A sensitivity (Table 5A Part 2, charging 0.00% on core advances up to Regional P75), UK weighted ex-administration FReM RAB rises to 17.08% (29.66% in Decile 1 to 7.99% in Decile 10) with identical 99.9% full nominal repayment.*

![Stacked horizontal bar chart across UK income deciles 1 to 10 showing Option 2B present-value recovery split between HMRC RTI payroll deductions, voluntary equity sale plus clawback, and ex-administration FReM RAB impairment.](../../outputs/locked_tables/charts/pp3_fig4_decile_recovery_mix.png)

*Figure 4: Present-value recovery composition across UK household income deciles 1 to 10 under RP-3 Option 2B, illustrating how lower-income households clear primarily via long-term property equity while higher earners repay rapidly through payroll. Source: Project DELTA Model v0.5.0 locked tables (Table 5A Part 1).*

### HM Treasury Green Book Costing and Lean Civic Infrastructure

Public-sector digital projects routinely overrun initial budgets if contingencies are hidden. To prevent optimistic costing, RP-3 budgets every capital and running cost strictly under HM Treasury's October 2026 Green Book Optimism Bias Guidance and Consolidated Budgeting Guidance (CBG 2026 to 2027).

By reusing existing national civic rails—GOV.UK One Login, Crown Commercial Service Open Banking gateways, HMRC RTI, and digital Land Registry interfaces—base IT build capital sits at £40 million. Applying the Green Book's 100% Managed Outline Business Case (OBC) equipment contingency doubles capital budgeting to £80 million, with an unmitigated upper bound of £120 million. Spread linearly across a 10-year software lifecycle, IT amortisation equals £4 million Base and £8 million Managed OBC each year.

Ongoing operational servicing is benchmarked directly to audited public loan infrastructure rather than bespoke private estimates. The Student Loans Company's 2025 to 2026 accounts report a total Departmental Expenditure Limit (DEL) unit cost of £38.30 per active borrower. Applying £38 per active loan across roughly 1.1 million active accounts—plus £60 per new claim for digital onboarding and assisted-digital support—produces £49 million in annual present-value running costs under Managed OBC, incorporating a 20% operational buffer.

Consistent with HM Treasury rules, this Resource Departmental Expenditure Limit (RDEL) budget is framed strictly as **lean non-profit public civic infrastructure** needed to operate repayable household liquidity, mirroring Department for Education funding of the Student Loans Company. Administrative spending is never presented as job creation or an employment stimulus. Equally, even though Option 2B supersedes the working-age role of Support for Mortgage Interest (SMI), the primary fiscal scorecard enforces a hard firewall crediting exactly £0.0 million in unverified DWP SMI administrative savings.

### Table 3: HM Treasury Green Book IT Capital, Operational Administration and Optimism Bias Schedule (Locked Model v0.5.0)

| Cost Component (CBG 2026-27 Control) | Base Estimate (£m) | Managed OBC (£m) | Unmitigated Upper (£m) | Green Book Basis or Benchmark |
|---|---:|---:|---:|---|
| IT Build Capital Years 0 to 2 (One-Off CDEL) | 40.0 | 80.0 | 120.0 | +100% Managed OBC; +200% Equipment Upper |
| Memo: 10-Year Software Lifecycle Amortisation | 4.0 | 8.0 | 12.0 | Linear 10-year IT lifecycle equivalent per year |
| Annual Claim Origination Admin (RDEL, £60 per claim) | 7.0 | 8.4 | 9.9 | One Login, AISP, Token API, Land Reg, Hub |
| Annual Steady-State RTI Servicing Admin (RDEL, £38 per loan) | 41.9 | 50.3 | 59.1 | SLC ARA 2025-26: £35.26 cash / £38.30 DEL |
| Total Steady-State Annual Admin (RDEL Cash) | 48.9 | 58.7 | 69.0 | +20% Managed OBC; +41% Outsourcing Upper |
| Cohort-PV Origination and Servicing Admin (RDEL at 2.45% PES) | 41.1 | 49.3 | 57.9 | 1,103,484 steady-state active loans |
| Ex-Admin Loan RAB Impairment (RAME D.99 PSNI) | 33.4 | 33.4 | 33.4 | 5.57% of £599.8m gross outlay |
| All-In Annual Net Fiscal Cost (Loan RAB plus PV Admin plus IT Amort) | 78.5 | 90.7 | 103.3 | 15.12% Managed OBC all-in RAB |
| Memo: IT Build Works-Duration Optimism Bias | — | — | — | +54% upper duration bound (24m to 37m) |
| Memo: DWP Live SMI Cash Outlay Comparator (2024-25 ARA) | 46.4 | 46.4 | 46.4 | ≈14,500 active loans; £0.0m offset credited |
| Memo: Unverified DWP SMI Admin Offset Credited in Ledger 1 | 0.0 | 0.0 | 0.0 | Hard Dual-Ledger Firewall |

*Source: Project DELTA Model v0.5.0 locked tables (Table 5B), calibrated to HM Treasury Green Book (October 2026) Supplementary Optimism Bias Guidance, SLC Annual Report and Accounts 2025 to 2026, and DWP Annual Report and Accounts 2024 to 2025. Reconciles 1:1 with RP-3.md.*

### Stress Tests, Waiting Windows and Why Self-Financing Surcharges Fail

Every policy lever in Option 2B has been tested under identical simulated economic paths to verify fiscal stability under adverse conditions. Five key stress-test lessons stand out from Table 4:

* **Waiting-period balance:** Moving to a zero-day wait increases annual borrowing by £11 million to £102 million by pulling in brief job-to-job gaps. Extending to a three-month wait trims net cost by just £13 million to £78 million while re-introducing three consecutive missed payments and severe credit-file damage.
* **Bounded maximum demand:** Even if 100% of all 188,382 eligible shocked households claimed support with zero voluntary non-take-up, gross lending would sit at £968 million and Managed OBC net cost would cap cleanly at £141 million—less than 1% of the OBR's Stability Rule headroom.
* **Rejection of borrower admin surcharges:** A deterministic solver confirms that forcing borrowers to pay for public administration through a higher interest rate requires charging 3.45% nominal, 100 basis points above the 2.45% PES rate. That surcharge breaches the Bank of England's 2% inflation target, re-creates SMI-style compounding debt fear, and is therefore rejected in favour of transparent RDEL funding.
* **Resilience to a severe 15% house-price crash and correlated recession:** Subjecting the entire UK cohort to an immediate Year-1 15% property-price collapse leaves 99% of nominal principal repaid; with the 36-month bank principal clawback active, ex-administration impairment rises modestly to 6.4%, lifting Managed OBC net cost by £5 million to £96 million. Under a correlated **Joint Recession stress test** combining a 1.5 times surge in involuntary shocks with a simultaneous 15% Year-1 house-price crash, annual claims rise to 175,195 and Managed OBC net cost remains tightly bounded at £140 million (98.8% nominal repayment)—just 0.93% of OBR Stability Rule headroom—with cyclical impairment absorbed automatically inside demand-led RAME rather than squeezing departmental RDEL caps.
* **Exposing SMI's accounting illusion:** Modelling live SMI's compounding 4.50% structure across a comparable pool generates an apparent £68 million accounting surplus after administration. That paper surplus exists strictly because compounding debt extracts a 1.47 times real burden from distressed families—the exact design defect that caused 72% of eligible households to refuse SMI.

### Table 4: Policy Architecture, Waiting-Period, Interest-Rate and Stress-Test Sensitivity Matrix (Locked Model v0.5.0)

**Sign convention:** Positive (+) increases public sector borrowing (PSNB) or net financial liabilities (PSNFL); negative (-) reduces borrowing or net financial liabilities (surplus or saving); unsigned figures (no plus or minus sign) denote gross lending outlays, claim counts, or ratios with zero direct net impact on PSNB or PSNFL (gross outlays affect cash debt, PSND, only). All figures in £ million per year, constant 2026 prices (Common Random Numbers, N = 40,000) unless stated.

| Scenario or Sensitivity | Annual Claims | Gross Outlay (£m) | Nominal Rate (%) | Ex-Admin RAB (%) | Ex-Admin RAB (£m) | Managed All-In Cost (£m) | Full Repay (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Option 2B Primary Lead (1m Wait, 62% Take-Up, 2.45% PES <= CPI) | 116,797 | 599.8 | 1.79 | 5.57 | +33.4 | +90.7 | 99.9 |
| Option 2A Sensitivity (1m Wait, 62% Take-Up, 0% Core and 2.45% Upper) | 116,797 | 599.8 | 0.00 | 17.08 | +102.5 | +159.1 | 99.9 |
| Option 1 Low-Strict (1m Wait, 62% Take-Up, <£6k Gate, M7-12 P75, 4%) | 85,326 | 374.6 | 1.79 | 5.62 | +21.1 | +67.4 | 99.9 |
| Option 3 Universal 0-Day (0d Wait, 55% Take-Up, Uncapped, 3/6/8%) | 147,841 | 620.5 | 0.00 | 16.79 | +104.2 | +171.5 | 99.9 |
| Wait Sensitivity: Option 2B at 0-Day Wait (55% Take-Up) | 147,841 | 619.8 | 1.79 | 5.48 | +33.9 | +102.1 | 99.9 |
| Wait Sensitivity: Option 2B at 3-Month Wait (70% Take-Up) | 90,732 | 540.6 | 1.79 | 5.62 | +30.4 | +77.7 | 99.9 |
| Capacity Stress Test: Option 2B at 100% Eligible Take-Up | 188,382 | 967.5 | 1.79 | 5.57 | +53.9 | +141.3 | 99.9 |
| Self-Financing Spread Sensitivity (PES +100 bps, Exceeds 2.0% CPI Target) | 116,797 | 599.8 | 3.45 | -9.66 | -57.9 | 0.0 | 99.9 |
| Discount Sensitivity: Option 2B at 3.64% PES Provisions ST | 116,797 | 599.8 | 1.79 | 14.14 | +84.8 | +142.1 | 99.9 |
| Discount Sensitivity: Option 2B at 4.22% PES Provisions MT | 116,797 | 599.8 | 1.79 | 17.77 | +106.6 | +163.9 | 99.9 |
| CBA Memo: Option 2B at Green Book STPR (3.0% Real, 5.06% Nom) | 116,797 | 599.8 | 1.79 | 22.51 | +135.0 | +192.3 | 99.9 |
| Stress Test: -15% Year-1 HPI Crash (With 36m Bank Clawback) | 116,797 | 599.8 | 1.79 | 6.40 | +38.4 | +95.7 | 98.8 |
| Stress Test: -15% Year-1 HPI Crash (Without Bank Clawback) | 116,797 | 599.8 | 1.79 | 6.52 | +39.1 | +96.3 | 98.8 |
| Stress Test: Joint Recession (1.5x Shock Inflow plus -15% Year-1 HPI Crash) | 175,195 | 899.8 | 1.79 | 6.40 | +57.6 | +139.5 | 98.8 |
| Rejected Sensitivity: Mandatory M7-18 IO Switch (LTV > 85% Only) | 116,749 | 598.1 | 1.79 | 5.57 | +33.3 | +90.6 | 99.9 |
| Rejected Sensitivity: Blanket M7-18 IO Switch (All Claimants, SMI-Style) | 115,541 | 510.3 | 1.79 | 5.40 | +27.6 | +84.0 | 99.9 |
| Memo: Live SMI Structural Comparator (3m UC Wait, 4.50%, 0% RTI) | 69,017 | 348.7 | 4.50 | -32.88 | -114.6 | -68.0 | 99.9 |

*Source: Project DELTA Model v0.5.0 locked tables (Table 5C; Common Random Numbers, N = 40,000, seed 20261211). Reconciles 1:1 with RP-3.md. Under Option 2B, floating 2.45% PES capped stochastically at UK CPI averages 1.79% nominal. The Joint Recession stress test combines 1.5x shock inflow with an immediate 15% Year-1 house-price fall while the 36-month bank clawback remains active; cyclical impairment absorbs cleanly inside demand-led RAME without squeezing RDEL budgets. Discounting sensitivities at 3.64% and 4.22% PES general-provisions curves and the 3.0% real Green Book Social Time Preference Rate (STPR) Cost-Benefit Analysis memorandum are disclosed transparently alongside primary 2.45% PES scoring.*

![Horizontal bar chart comparing annual Managed OBC net fiscal cost (£ million) across Option 2B Primary Lead, Option 2A, Option 1, Option 3, waiting-period variants, a 15% Year-1 house-price crash, the Joint Recession stress test (£139.5m), and the 100% capacity ceiling.](../../outputs/locked_tables/charts/pp3_fig5_sensitivity_scorecard.png)

*Figure 5: Managed OBC annual net fiscal cost (£ million, constant 2026 prices) across core policy variants, waiting windows, a 15% Year-1 house-price crash, the Joint Recession stress test (£139.5 million), and the 100% statutory eligibility ceiling. Source: Project DELTA Model v0.5.0 locked tables (Table 5C).*

### National Accounts Partitioning and Zero-Tax-Rise Modular Funding

Under Office for National Statistics (ONS) European System of Accounts (ESA 2010) rules, repayable sovereign loans are split transparently at origination. Of Option 2B's £600 million in gross annual advances, 94% (£566 million) classifies as a recoverable F.4 financial asset. While that asset increases gross cash financing temporarily, it is matched pound for pound on the public balance sheet and adds £0 to Public Sector Net Borrowing. Only the remaining 6% (£33 million) scores upfront as a non-recoverable D.99 capital transfer hitting annual borrowing immediately.

> **Cross-Basis Accounting Reconciliation:** Departmental Resource Accounting and Budgeting (RAB) loan impairment (5.57%, increasing borrowing by £33.4 million per year) matches the ONS ESA 2010 upfront D.99 capital transfer 1:1 because both evaluate expected cash recovery at HM Treasury's published PES (2025) 09 nominal financial instrument discount rate of 2.45%. The HM Treasury Green Book real Social Time Preference Rate (3.0% real, or 5.06% nominal equivalent, shown as £135.0 million in Table 4) is quarantined strictly for economic Cost-Benefit Analysis and never enters National Accounts borrowing totals.

**Steady-State Balance-Sheet Stock and Live-Gilt Cash-Interest Carry:** Across 1.10 million active steady-state loans (carrying a mean balance of £5,690), exact simulation shows gross active loan stock stabilising at **£6.28 billion**, of which **£5.93 billion** sits on the public balance sheet as a recoverable F.4 financial asset matched pound for pound inside Public Sector Net Financial Liabilities (PSNFL) and Public Sector Net Worth (PSNW). Fiscal candour also requires noting the temporary financing carry: because HM Treasury's 2.45% PES rate reflects a backward-looking 10-year gilt average, it currently lags live late-2026 gilt yields of 4.5% to 5.3%. Evaluated at the 4.75% yield midpoint against Option 2B's 1.79% mean borrower accrual, indicative steady-state annual cash debt-interest (D.41) carry is £185.6 million per year—a temporary spread that narrows naturally as recent higher gilt yields roll into the 10-year PES curve and lift floating borrower interest smoothly up to the UK CPI cap.

Because RP-3 operates as a single UK-wide, HMRC-collected statutory liquidity rail covering England, Wales, Scotland, and Northern Ireland equally, £0 in Barnett clawback applies to the £566 million F.4 loan asset or the £33 million D.99 loan impairment. Even if local assisted-digital hubs triggered minor devolved comparability, resulting Barnett consequentials would stay well below £10 million per year.

Crucially, funding Option 2B requires zero double-counting of any tax measure already allocated to Policy Paper 2's Higher Education package. Policy Paper 2 already uses three fast-ramping corporate and financial levies raising £6.1 billion against £5.3 billion in Year 5 Higher Education current deficit, leaving an unallocated surplus of £800 million per year. Parliament can therefore finance RP-3 Option 2B's £91 million Gate 1 Managed OBC cost (£95 million including Gate 2) cleanly through three wholly independent modular pathways:

1. **Pathway 1 — Standalone Lead (Incremental HMRC Tax-Gap Compliance):** Uses £91 million (£95 million Dual-Gate) from incremental tax-gap compliance receipts—conservatively discounted by 25% to £225 million in Year 1, £600 million in Year 2, and £1.5 billion at maturity, strictly on top of compliance yields already booked in Autumn Budgets 2024 to 2026. At maturity, RP-3 absorbs just 6% of compliance yield while imposing **£0 in extra direct tax on 100% of compliant UK households and businesses**.
2. **Pathway 2 — Paired Inside Policy Paper 2's £800 Million Surplus:** Enacted alongside Higher Education reform, RP-3 uses 11% of Policy Paper 2's Year 5 unallocated surplus (12% Dual-Gate) with zero additional tax legislation.
3. **Pathway 3 — Existing OBR Fiscal Headroom or Consolidated Portfolios:** Absorbed within existing fiscal rules, Option 2B consumes just 0.6% of the OBR October 2026 £15.0 billion Stability Rule headroom (alongside £24.0 billion in Investment Rule headroom). Inside the full Project DELTA fiscal envelope, both active lead Portfolio A+ (£830 million Year 5 surplus) and co-lead Portfolio B (£570 million Year 5 surplus) cover RP-3 effortlessly while keeping £0.0 billion in unverified prevention credits inside Ledger 1.

### Table 5: Non-Double-Counted Modular Funding Pathways for RP-3 Option 2B (Constant 2026 Prices)

| Modular Funding Pathway (Zero Double-Counting with PP-2) | Available Annual Fiscal Capacity (£m) | Gate 1 Managed OBC Cost (£m) | Gate 1 Share of Capacity (%) | Dual-Gate Managed OBC Cost (£m) | Dual-Gate Share of Capacity (%) | Direct Tax Impact on Compliant Households and Firms |
|---|---:|---:|---:|---:|---:|---|
| Pathway 1: Standalone Incremental HMRC Tax-Gap Compliance (Year 1) | 225.0 | 90.7 | 40.3 | 95.3 | 42.4 | £0 extra direct tax on 100% of compliant taxpayers |
| Pathway 1: Standalone Incremental HMRC Tax-Gap Compliance (Year 2) | 600.0 | 90.7 | 15.1 | 95.3 | 15.9 | £0 extra direct tax on 100% of compliant taxpayers |
| Pathway 1: Standalone Incremental HMRC Tax-Gap Compliance (Mature) | 1,500.0 | 90.7 | 6.0 | 95.3 | 6.4 | £0 extra direct tax on 100% of compliant taxpayers |
| Pathway 2: Paired Inside Standalone PP-2 Higher Education Surplus (Year 5) | 800.0 | 90.7 | 11.3 | 95.3 | 11.9 | Zero additional tax legislation beyond PP-2 package |
| Pathway 3A: Existing OBR October 2026 Stability Rule Headroom | 15,000.0 | 90.7 | 0.60 | 95.3 | 0.64 | Funded inside existing fiscal envelope (Investment headroom £24.0bn) |
| Pathway 3B: Consolidated Project DELTA Active Lead Portfolio A+ Surplus (Year 5) | 830.0 | 90.7 | 10.9 | 95.3 | 11.5 | Absorbed inside £33.0bn mature envelope after £1.01bn UK Barnett |
| Pathway 3C: Consolidated Project DELTA Co-Lead Portfolio B Surplus (Year 5) | 570.0 | 90.7 | 15.9 | 95.3 | 16.7 | Absorbed inside £32.7bn mature envelope with £0.0bn Ledger 1 credits |

*Source: Project DELTA Model v0.5.0 locked tables (Table 5) reconciled against RP-3.md Table 4.2, RP-4 Table 3.1 revenue schedules, Model v0.6.0 Portfolio A+ and Portfolio B Locked Tables (Tables 1 and 1A), and OBR October 2026 fiscal-rule headroom (£15.0 billion Stability Rule; £24.0 billion Investment Rule). Pathway 1 (Incremental HMRC Tax-Gap Compliance, £1.50 billion per year) applies strictly when Pillar 3 is enacted standalone; under integrated three-pillar Project DELTA, 100% of HMRC Tax-Gap Compliance is already committed inside RP-4 Portfolios A, A+, and B, and Pillar 3 is absorbed inside Pathway 3B/3C Year 5 surpluses (£830 million Portfolio A+ or £570 million Portfolio B) with zero double-counting. All pathways enforce £0.0 million unverified Temporary Accommodation or DWP SMI offsets in Ledger 1.*

---

## Section 5: Where Does the Subsidy End Up? — Real Families, Homelessness Economics and Fair Boundaries

### Tracing Every Pound of Taxpayer Support

Housing subsidies often fail because taxpayer cash leaks into private hotel margins, buy-to-let rents, or commercial bank profits. Auditing the exact economic destination of Option 2B's £91 million annual net cost (£776 per assisted family) shows a completely different pattern:

* **Lean non-profit public civic infrastructure (63%):** Exactly £57 million (£490 per assisted household) pays for GOV.UK One Login onboarding, Open Banking verification, digital land registration, and lifetime HMRC RTI servicing—scored strictly as lean civic infrastructure rather than job creation.
* **Direct household protection shield (37%):** Exactly £33 million (£285 per assisted household) finances the UK CPI interest cap that halts debt compounding and the £10,000 non-recourse equity floor protecting distressed sellers.
* **Near-zero commercial lender leakage (0.1%):** Because the 36-month negative-equity clawback recaptures 100% of RP-3-funded senior principal across Months 1 to 18 during any forced downturn sale, residual bank principal exposure shrinks to just £0.1 million nationwide—or £1 per assisted household.

Compare that £776 repayable unit cost against what taxpayers currently spend when mortgage protection breaks down. In 2025 to 2026, English councils spent £2.9 billion gross on Temporary Accommodation, channelling £1.8 billion directly into private nightly-paid landlords and bed-and-breakfast hotels. Whole-of-government net spending reached £2.6 billion across roughly 133,800 average households, with caseloads climbing to 136,280 households including 178,690 dependent children by June 2026. At £19,500 per household each year, a single year in Temporary Accommodation costs 25 times more than RP-3, while a typical two-year family stay costs £39,000—over 50 times RP-3's unit cost—with 0% ever recovered. Even where a displaced family avoids emergency council accommodation and enters private renting, Universal Credit Local Housing Allowance transfers cost around £11,400 each year in permanent, non-repayable payments to private landlords.

### Table 6: Where Does the Subsidy End Up? — Economic Incidence and Counterfactual Comparison (Locked Model v0.5.0)

| Programme or Subsidy Incidence Component | Annual Fiscal Cost (£m) | Cost per Household (£) | Share of RP-3 Option 2B (%) | Economic Destination and Recoverability |
|---|---:|---:|---:|---|
| RP-3 Option 2B Total Managed OBC Net Fiscal Cost | 90.7 | 776 | 100.0 | 94.4% of gross loan outlay recovered in PV |
|   of which: Lean Non-Profit Public Civic Infrastructure (IT plus RDEL) | 57.3 | 490 | 63.2 | Digital verification, Land Reg, HMRC RTI servicing |
|   of which: Borrower Protection Loan RAB (CPI Cap and £10k Equity Floor) | 33.3 | 285 | 36.7 | Non-recourse equity shield and CPI cap protection |
|   of which: Post-Clawback Residual Lender Principal Exposure | 0.1 | 1 | 0.1 | Capped by 36-month 100% bank principal clawback |
| Memo: RP-3 Option 2A (Tiered 0.00% Core and 2.45% Upper) | 159.1 | 1,362 | — | Higher borrower interest subsidy; 0% core rate |
| Counterfactual: English Temporary Accommodation (1-Year Whole-of-Gov) | 2,609.0 | 19,500 | — | £2,930m gross, of which £1,780m nightly-paid and B&B; £1,470m council General Fund net; 0.0% recovered |
| Counterfactual: English Temporary Accommodation (2-Year Modal Family) | — | 39,000 | — | 0.0% recovered; 50.2x RP-3 unit cost; private B&B landlords |
| Counterfactual: UC Local Housing Allowance (Private-Landlord Grant) | — | 11,400 | — | 0.0% recovered; permanent non-repayable landlord transfer |

*Source: Project DELTA Model v0.5.0 locked tables (Table 5D) and MHCLG 2025 to 2026 RO4 Temporary Accommodation statistics. Reconciles 1:1 with RP-3.md. RDEL administration is scored strictly as lean non-profit public civic infrastructure, never as job creation. Component shares are rounded independently to 1 d.p.*

![Two-panel stacked horizontal bar comparison showing (Panel A) the percentage split of RP-3 Option 2B's £776 net cost per household across civic infrastructure, borrower protection, and residual lender exposure, and (Panel B) per-household annual net Exchequer cost against UC Local Housing Allowance, 1-year and 2-year English Temporary Accommodation, and the 2009 Mortgage Rescue Scheme.](../../outputs/locked_tables/charts/pp3_fig6_incidence_vs_counterfactuals.png)

*Figure 6: Economic incidence of RP-3 Option 2B's £776 net cost per assisted household (Panel A) contrasted against per-household taxpayer costs for permanent private-landlord rent grants, English Temporary Accommodation, and the 2009 Mortgage Rescue Scheme (Panel B). Source: Project DELTA Model v0.5.0 locked tables (Table 5D) and RP-3.md Section 5.2.*

### Homelessness Break-Even Hurdles and Lessons From Past Recessions

Keeping Ledger 1 completely pure means crediting £0.0 million in unverified homelessness savings upfront. Instead, Ledger 2 applies strict reverse stress-testing to measure how few homelessness placements need to be avoided for RP-3 to pay for itself across the wider public sector:

* **One-year whole-of-government Temporary Accommodation (£19,500):** Preventing just 4,650 placements—around 4% of Gate 1 claims—offsets the entire £91 million annual Managed OBC net cost.
* **Local council General Fund budgets alone (£10,987):** Even ignoring central DWP Housing Benefit savings, avoiding 8,252 placements—roughly 7% of claims—breaks even for councils.
* **Two-year modal family Temporary Accommodation stay (£39,000):** Preventing just 2,325 families with children—under 2% of claims—from entering a two-year placement recovers 100% of Option 2B's annual net cost.

Britain's post-2008 housing rescues confirm why preventative liquidity outperforms late-stage crisis grants by orders of magnitude. England's 2009 to 2014 Mortgage Rescue Scheme cost taxpayers £93,000 per household—120 times Option 2B's unit cost—assisted only 2,600 families against a target of 6,000, and converted 99% of rescued owners into tenants. Scotland's Home Owners' Support Fund averaged £63,400 per completed rescue, while the UK's 2009 Homeowners Mortgage Support scheme reached just 62 families nationwide before closing quietly.

Beyond budgets, preventing avoidable evictions relieves county court dockets—where over 20,000 annual possession claims currently take a median of 52 weeks—protects an estimated £15,000 to £40,000 in household equity lost in distressed sales, keeps children in their existing schools, and preserves parents' mental bandwidth to return to work faster.

### Four Real-World Household Examples

Four illustrative modelled household scenarios show how Option 2B's cash-flow rules operate in practice:

* **Persona 1 — Solo First-Time Buyer in Outer London (Redundancy and Plan 5 Student Loan):** A 31-year-old solo buyer owns a Croydon flat with an £890 monthly mortgage and £8,500 in savings before facing a five-month redundancy. Under Architecture C, her £6,000 floor stays untouched while a 10% excess co-pay means she contributes £250 in her first supported month and receives £640 from RP-3, scaling up to the full £890 as her cash reaches £6,000. Her credit file stays clean at Status 0 throughout. Upon returning to a £38,000 salary, her 9% Plan 5 student loan triggers the 11% stacking cap automatically, holding her monthly RP-3 repayment to just £22.50 (2% above £24,500).
* **Persona 2 — Dual-Earner Regional Family (High-LTV Acute Sickness):** A Midlands family with two children pays £1,250 monthly on a 90% LTV mortgage when the main earner requires ten months off work for orthopaedic surgery, dropping onto Statutory Sick Pay with £4,200 in savings. After the one-month wait, RP-3 pays the full £1,250 contractual capital and interest directly to the lender across Months 1 to 10. At the Month-6 review, the family declines optional interest-only to keep paying down their home equity and avoid a permanent post-recovery payment hike. When their fixed rate later expires, £0 Automatic Statutory Postponement lets their conveyancer switch smoothly to a cheaper rival bank.
* **Persona 3 — Low-Equity Bereaved Household (30-Month Landing Strip):** A Northern England couple on a 92% LTV mortgage suffers the sudden death of the higher earner, leaving the surviving partner unable to afford the mortgage long-term after a 6% local price dip. RP-3 maintains full contractual payments across all 18 months in Status 0, after which the 12-month Mortgage Charter moratorium stacks sequentially to provide 30 months of stability so the children can finish their school year. Selling voluntarily avoids repossession discounts: the bank is repaid, 3% conveyancing fees are covered, and the surviving partner keeps the protected £10,000 cash floor to relocate. Any unpaid RP-3 shortfall is written off non-recourse, while the bank rebates Months 1 to 18 principal under the 36-month clawback.
* **Persona 4 — Employed Refinancing-Shock Household (Gate 2 Backstop):** A working South East couple rolling off a 1.9% five-year fix into a 5.6% renewal faces a monthly jump above £500 and slips into 10% arrears despite remaining in full-time work. Qualifying through Gate 2 activates an immediate 60-day statutory repossession standstill, bridges contractual instalments across Months 1 to 6, and creates structured space at Month 6 to complete a permanent term adjustment or calm downsizing without eviction.

### Why Uninterrupted Capital and Interest Beats Forced Interest-Only

Section 2 highlighted why Option 2B rejects mandatory interest-only switches during Months 7 to 18. Table 7 reproduces the exact 30-year First-Time Buyer amortisation audit proving that forcing a 95% LTV buyer onto interest-only transfers £3,750 in pure extra lifetime bank interest on a £280,000 UK home—and £6,242 on a £466,000 London home—to save taxpayers just £0.1 million per year nationwide.

### Table 7: Rejected Interest-Only Switch Audit — Borrower Lifetime Bank-Interest Penalty and Macro Fiscal Trade-Off (Locked Model v0.5.0)

| Borrower Amortisation Audit or Macro Fiscal Metric | UK 95% LTV FTB (£280k Home) | London 95% LTV FTB (£466k Home) | Analytical Interpretation |
|---|---:|---:|---|
| Initial Senior Mortgage Loan at 5.88% over 30 Years (£) | 266,000 | 442,700 | 95% LTV late-2026 2-year fixed FTB benchmark |
| Contractual Monthly Capital and Interest vs M7 to 18 IO (£) | 1,574.34 | 2,620.15 | Forced IO drops monthly flow to £1,295.34 UK and £2,155.81 London |
| Months 7 to 18 RP-3 Advance: Uninterrupted Full Cover (£) | 18,892 | 31,442 | 100% contractual servicing; zero contract modification |
| Months 7 to 18 RP-3 Advance: Forced Interest-Only Switch (£) | 15,544 | 25,870 | Halts equity paydown completely across Months 7 to 18 |
| Months 7 to 18 Senior Principal Swapped Under Full Cover (£) | 3,440 | 5,725 | 1-for-1 swap from 5.88% bank debt into 1.79%-mean ICR debt |
| Extra Commercial Bank Interest Paid During Months 7 to 18 (£) | 92 | 153 | Immediate deadweight interest from frozen Month-6 balance |
| Combined Month-18 Household Debt Under Full Cover (£) | 289,253 | 481,399 | Senior bank plus RP-3 principal; lower than IO by extra M7-18 interest |
| Combined Month-18 Household Debt Under Forced M7 to 18 IO (£) | 289,344 | 481,552 | Identical principal burden plus frozen-balance bank interest |
| Permanent Month 19 to 360 Monthly Bank Payment Hike (£) | +20.76 | +34.54 | Re-amortised across remaining 342 months at 5.88% |
| Total Extra Month 19 to 360 Commercial Bank Payments (£) | 7,098 | 11,814 | 342-month payment hike transferred to commercial lender |
|   of which: Deferred M7 to 18 Senior Principal Repaid Late (£) | 3,440 | 5,725 | Principal left on 5.88% senior loan instead of swapped |
|   of which: Pure Extra M19 to 360 Commercial Bank Interest (£) | 3,659 | 6,089 | Compounded commercial interest surcharge on frozen balance |
| Total Pure Extra Lifetime Commercial Bank Interest M7 to 360 (£) | 3,750 | 6,242 | Pure extra interest paid to bank (M7-18 plus M19-360) |
| Total Extra Lifetime Cash Paid to Commercial Bank M7 to 360 (£) | 7,190 | 11,966 | Combined M7-18 extra interest plus M19-360 payment hike |
| Months 1 to 18 RP-3-Funded Principal Clawback Base (£) | 5,085 | 8,464 | 100% rebated by bank on negative-equity write-off within 36m |
| Memo: Macro Managed OBC Delta — Mandatory M7 to 18 IO Above 85% LTV (£m) | -0.1 | — | Outlay delta -£1.8m; negligible Exchequer saving vs FTB penalty |
| Memo: Macro Managed OBC Delta — Blanket M7 to 18 IO All Claimants (£m) | -6.6 | — | Outlay delta -£89.5m; halts equity paydown and forces contract modification |

*Source: Project DELTA Model v0.5.0 locked tables (Table 5E; Common Random Numbers, N = 40,000, seed 20261211). Reconciles 1:1 with RP-3.md. Voluntary temporary Mortgage Charter interest-only remains available strictly at the borrower's election during the Month-6 MCOB 13 review.*

### Fair Boundaries: Who Is Excluded or Faces Trade-Offs

Honest policy design states plainly who does not qualify and what trade-offs remain:

* **Buy-to-let landlords and second-home investors:** Commercial rental portfolios—including 8,170 buy-to-let arrears accounts and 690 quarterly repossessions—are 100% excluded. RP-3 protects primary family homes exclusively.
* **Cash-liquid households:** Architecture C screens out roughly 32% to 36% of shocked mortgagors—including around 80% of Decile 10 households—who hold substantial cash or investment buffers to self-fund temporary income dips.
* **Sub-month job gaps:** Roughly 32% of shocked workers re-enter employment within 30 days, relying on final paychecks or notice pay without creating administrative churn.
* **Voluntary resignations and asset deprivation:** Workers quitting voluntarily without constructive dismissal or medical cause are excluded, alongside applicants transferring assets deliberately within 12 months to qualify—while genuine debt repayment remains statutorily protected.
* **Future buyers of luxury jumbo homes:** Existing mortgages are 100% grandfathered, but post-enactment buyers choosing newly originated loans above the Regional P85 to P90 (or 1.5 times regional house-price) soft boundary receive clear advance notice to self-insure top slices.
* **Permanently unviable mortgages past Month 18:** RP-3 is a time-limited bridge, not a permanent state subsidy. Households still unable to sustain repayments after 18 months enter the 12-month Mortgage Charter landing strip (30 months total) for an orderly sale protected by the £10,000 floor.
* **Real stability rather than inflation erosion:** Choosing Option 2B's floating 2.45% PES rate capped at CPI over Option 2A's 0% core rate saves £69 million a year in loan write-offs, keeping real balances flat over 20 years instead of letting inflation erode real debt by 39%.
* **Higher-earning non-graduates above £45,000:** Borrowers without active undergraduate student loans repay at 6% above £45,000, paying £0 extra lifetime principal while clearing their loan rapidly in two to four years.

---

## Section 6: Day-1 Protection for Existing Arrears, Delivery Roadmap and Governance

### Protecting Existing Arrears Households From Day 1

A responsible public digital platform cannot be rushed into live national deployment overnight. Yet Britain's 76,080 existing homeowner mortgages already in arrears equal to 2.5% or more of their balance cannot be told to wait 27 months while IT systems are built. UK Finance Q3 2026 data split that existing arrears stock into 47,840 moderate-to-high accounts (2.5% to 10% arrears) and 28,240 severe accounts (over 10% arrears), alongside roughly 4,600 annualised UK homeowner possessions and 5,637 quarterly England and Wales county court possession claims.

To make sure no distressed family is left behind during platform construction, the proposed Act embeds a sequenced two-stage transitional rescue alongside the permanent steady-state scheme:

1. **Stage 1 — Day-1 Urgent Interim Bridge (Months 1 to 27):** Taking legal effect immediately upon Royal Assent, primary statute activates an automatic possession standstill for qualifying owner-occupiers facing active court claims, **Suspended Possession Orders (SPOs)** where a fresh shock triggers an imminent enforcement warrant, or scheduled bailiff evictions. While the automated GOV.UK One Login rail builds and completes Phase 2 sandbox testing, a dedicated assisted-digital casework team processes urgent cases using manual Lender Verification Tokens and digital Land Registry charge filing.
2. **Stage 2 — One-Off 12-Month Transitional Legacy Arrears Cure Window (Phase 3):** Once the national platform goes live at Month 28, a strictly time-limited 12-month window opens for pre-enactment arrears accounts. Eligible families use the same single 18-month Option 2B envelope to cure qualifying historic arrears directly back to £0—reversing SMI's destructive arrears-clearance ban—and bridge ongoing contractual capital and interest payments. Severe accounts that prove permanently unviable at the Month-6 MCOB 13 review transition smoothly onto the voluntary-sale waterfall with the £10,000 equity floor and non-recourse write-off.

Two explicit statutory clarity provisions govern these legacy cures:

* **Transitional Statutory Clock-Reset Clause:** Primary legislation confirms that once qualifying pre-enactment arrears are cured back to £0 via RP-3—or via lender-approved arrears capitalisation paired with RP-3 ongoing servicing—any future missed payment starts a fresh 12-month Mortgage Charter repossession moratorium.
* **Honest Six-Year Credit Reference Agency Caveat:** Curing arrears immediately restores the borrower's current monthly reporting code to Status 0 (Up to Date), halting ongoing damage. However, in line with FCA data-integrity standards, genuine missed payments incurred prior to enactment remain accurately recorded on credit files under standard six-year retention rules rather than being wiped retroactively.

Modelling prices this one-off transitional cohort conservatively at a stressed 8% ex-administration write-off rate—reflecting lower average incomes among long-term arrears accounts—plus £528 per claim in assisted-digital Managed OBC administration. Rescuing 36,196 legacy households in the Central scenario (47,608 under Upper Stress) requires a one-off net fiscal cost of just £53 million (£71 million Upper Stress), or roughly £1,470 to £1,480 per rescued family. Financed with zero overlap against Policy Paper 2, this one-off rescue takes just 9% to 12% of Year 2 Incremental HMRC Tax-Gap Compliance receipts (£600 million), or 0.36% to 0.47% of the OBR's £15.0 billion Stability Rule headroom. Ledger 1 credits £0.0 million in unverified Temporary Accommodation savings; strictly inside Ledger 2, preventing just 4% of rescued families from a two-year council homelessness stay offsets the entire one-off rescue cost.

### Table 8: One-Off Transitional Legacy Arrears Rescue Window and Day-1 Interim Bridge (Locked Model v0.5.0, Q3 2026 Stock Calibration)

**Sign convention:** Positive (+) increases public sector borrowing (PSNB) or net financial liabilities (PSNFL); negative (-) reduces borrowing or net financial liabilities (surplus or saving); unsigned figures (no plus or minus sign) denote gross lending or recoverable financial-asset flows with zero net impact on PSNB or PSNFL, affecting gross cash debt (PSND) only. All figures in £ million one-off cohort cost, constant 2026 prices (HM Treasury PES (2025) 09 FReM 2.45% nominal) unless stated.

| Transitional Legacy Rescue Line Item (CBG 2026-27 Control) | Central Transitional Stock (£m) | Upper Stress Stock (£m) | Stock Count, Rate or Governance Memo |
|---|---:|---:|---|
| Q3 2026 UK Homeowner Arrears Stock (2.5% or More of Balance) | — | — | 76,080 mortgages (0.87% of 8.71m stock) |
|   of which: Moderate to High Arrears Band (2.5% to 10.0%) | — | — | 47,840 accounts (26,560 in 2.5-5%; 13,220 in 5-7.5%; 8,060 in 7.5-10%) |
|   of which: Severe Legacy Arrears Band (Over 10.0%) | — | — | 28,240 accounts (690 quarterly BTL possessions excluded) |
| Rescued Legacy Households in One-Off 12-Month Cure Window | — | — | 36,196 Central (47.6%) to 47,608 Upper (62.6%) |
| Mean Cure plus Ongoing Bridge Advance (Within 18-Month Cap) | — | — | £11,793 Central to £11,913 Upper (£10,400 mod; £15,500 severe) |
| Gross One-Off Transitional Loan Outlay (F.4 Asset plus D.99) | 426.8 | 567.1 | 100.0% of one-off legacy cure and bridge outlay |
|   of which: Recoverable F.4 Financial Asset (92.00% Stressed PV) | 392.7 | 521.8 | Secured via subordinated charge; £0.0m PSNB impact |
|   of which: Stressed Ex-Admin Loan RAB Impairment (RAME D.99 PSNI) | +34.1 | +45.4 | 8.00% stressed FReM RAB (vs 5.57% steady-state) |
| Assisted-Digital Origination and PV Servicing Admin (RDEL Managed OBC) | +19.1 | +25.1 | £528.00 per claim (+20% OBC on £120 orig plus £320 PV serv) |
| Unverified Temporary Accommodation Savings Credit (Ledger 1) | 0.0 | 0.0 | Hard Dual-Ledger Firewall |
| Total One-Off Transitional Net Fiscal Cost (PSNB Impact, Managed OBC) | +53.3 | +70.5 | £1,471 Central to £1,481 Upper per rescued household |
| Memo: Share of Year 2 Incremental HMRC Tax-Gap Compliance (£600.0m) | — | — | 8.9% Central to 11.8% Upper (zero PP-2 overlap) |
| Memo: Share of OBR October 2026 Stability Rule Headroom (£15.0bn) | — | — | 0.36% Central to 0.47% Upper (Investment headroom £24.0bn) |
| Memo: Ledger 2 Break-Even vs 1-Year Whole-of-Gov TA (£19,500) | — | — | 2,731 cases (7.55%) Central; 3,616 cases (7.59%) Upper |
| Memo: Ledger 2 Break-Even vs 2-Year Modal Family TA (£39,000) | — | — | 1,366 cases (3.77%) Central; 1,808 cases (3.80%) Upper |
| Memo: Day-1 Urgent Interim Bridge Scope (Months 1 to 27) | — | — | 5,637 quarterly E&W claims; ≈4,600 annual UK possessions via manual tokens |

*Source: Project DELTA Model v0.5.0 locked tables (Table 5F), calibrated to UK Finance Mortgage Arrears and Possessions Update Q3 2026 (12 November 2026) and Ministry of Justice Possession Statistics Q3 2026. Reconciles 1:1 with RP-3.md. Steady-state Tables 1 to 7 remain strictly isolated and unchanged.*

![Grouped bar chart comparing Q3 2026 UK homeowner arrears stock bands (2.5% to 10% moderate-to-high versus over 10% severe) against rescued legacy households under the Central (36,196) and Upper Stress (47,608) one-off 12-month cure scenarios.](../../outputs/locked_tables/charts/pp3_fig7_transitional_legacy_rescue.png)

*Figure 7: Q3 2026 UK homeowner arrears stock (76,080 accounts) partitioned by severity band alongside rescued legacy households under the Central (36,196) and Upper Stress (47,608) one-off 12-month cure scenarios. Source: Project DELTA Model v0.5.0 locked tables (Table 5F).*

### Legislative Architecture and Four-Phase 36-Month Delivery Roadmap

Delivering RP-3 cleanly across all four nations centres on a concise primary **Homeowner Liquidity and Mortgage Protection Bill**, supported by Sewel Legislative Consent Motions in the Scottish Parliament and Northern Ireland Assembly covering devolved land registration. Beneath the Act, five targeted secondary and regulatory instruments complete the operational perimeter: a data-sharing and Schedule 3B binary threshold verification order; a DWP Direct Earnings Attachment backstop amendment; the Standard Breathing Space £500 credit-cap carve-out; the FCA Regulated Activities Order Article 61A(1) and Exemption Order listing; and co-ordinated FCA MCOB 13, MCOB 11.6, and PRA IFRS 9 Stage 2 Supervisory Statement releases.

Accounting transparently for HM Treasury Green Book's 54% upper works-duration optimism bias—which allows a 24-month baseline digital build to stretch safely to 37 months if needed—delivery runs across four gated phases under Infrastructure and Projects Authority (IPA) scrutiny.

### Table 9: Four-Phase 36-Month Statutory and Digital Delivery Roadmap

| Delivery Phase and Horizon | Primary Legislative, Regulatory and Technical Milestones | IPA and Green Book Governance Gate | Duration Stress Envelope (54% OB Bound) |
|---|---|---|---|
| Phase 0: Legislation, Prudential Clearance and Discovery (Months 1 to 9) | Introduce primary Bill; secure Scottish and NI Sewel LCMs; issue PRA Stage 2 Supervisory Statement; complete rating-agency RMBS confirmation; activate Day-1 Urgent Interim Bridge upon Royal Assent | Managed OBC (£80.0m CDEL) and IPA Gate 1 clearance | Months 1 to 12 if LCM or secondary SI timetabling extends |
| Phase 1: Core Civic Rail Build and Lender API Integration (Months 10 to 21) | Build GOV.UK One Login portal, FCA AISP Open Banking gateway, HMRC RTI APIs, Land Registry e-DRS integration, and top-20 lender Token APIs; operate Day-1 Urgent Interim Bridge via manual tokens | Full Business Case sign-off; penetration testing and privacy audit | Months 13 to 27 under Green Book 54% IT duration contingency |
| Phase 2: Controlled Multi-Region Live Sandbox (Months 22 to 27) | Launch controlled rollout across three representative markets (Outer London, Midlands or North, and Scotland or NI) covering 10,000 to 15,000 mortgagors; verify 48-hour SLA and assisted-digital hubs while maintaining Day-1 Bridge | Live readiness review; FCA MCOB 13 compliance audit; H-CLIC linkage check | Months 28 to 33 if specialist lender onboarding lags |
| Phase 3: UK-Wide National Rollout and Parliamentary Evaluation (Months 28 to 36) | Launch nationwide across all 8.70 million mortgaged households; open One-Off 12-Month Transitional Legacy Arrears Cure Window; start prospective luxury boundary notice; lay Month 31 to 36 Parliamentary evaluation | Post-Implementation Review laid before Parliament; permanent operations transfer | Months 34 to 37 upper Green Book duration bound |

*Source: RP-3.md Section 6.1 Table 6.1 aligned to HM Treasury Green Book (October 2026) Supplementary Optimism Bias Guidance.*

### Pre-Enactment Empirical Verification and Open Audit

Before any Bill reaches Second Reading, transparent governance requires verifying six bounded empirical and regulatory details directly with official custodians:

* **Microdata and administrative cross-checks:** Extracting regional payment quantiles from the late-2027 English Housing Survey microdata release, running a custom Family Resources Survey savings-by-income mortgagor cross-tabulation (replacing the suspended Wealth and Assets Survey), and linking HMRC RTI separation data to spell duration during Phase 0 Discovery.
* **Formal fiscal and prudential confirmations:** Securing formal HM Treasury and ONS confirmation of the 2.45% PES financial-instrument discount curve, completing pre-enactment technical engagement with Fitch, Moody's, and S&P confirming zero RMBS stressed-LTV penalty on £0-payment income-contingent repayment charges, and publishing the joint HM Treasury and PRA Stage 2 Supervisory Statement.

To support rigorous independent fiscal, prudential, and household-protection audit, every underlying assumption, Python simulation module, configuration file, and verification test in Model v0.5.0 is published openly with 69 of 69 automated checks passing.

---

## Annex: Plain-English Questions, Answers and Key Terms

### Frequently Asked Questions and Core Policy Challenges

**1. Does this bail out reckless banks or subsidise luxury mansions?**
No. Buy-to-let investors are 100% excluded, and Architecture C automatically filters out roughly 80% of top-decile households who hold ample cash buffers. Existing family mortgages are grandfathered cleanly, while future newly originated luxury jumbo loans face a prospective regional boundary. Crucially, if any home sells in negative equity within 36 months, the senior bank must rebate 100% of the mortgage principal funded by RP-3 across Months 1 to 18—cutting residual lender exposure to just £1 per assisted household.

**2. Why not force struggling borrowers onto interest-only payments after Month 6 to save money?**
Because exact 30-year modelling proves forced interest-only is a false economy that hurts young buyers to help commercial banks. Forcing a 95% LTV First-Time Buyer onto interest-only across Months 7 to 18 saves taxpayers just £0.1 million a year nationwide. Yet it modifies the mortgage contract, halts equity paydown, and transfers £3,750 in pure extra lifetime bank interest on a £280,000 UK home—or £6,242 on a £466,000 London home—straight to the commercial lender. Keeping full capital and interest swaps expensive 5.88% bank debt cleanly into 1.79%-mean earnings-linked sovereign debt, while voluntary interest-only remains strictly a personal borrower choice at Month 6.

**3. Will this trap families in compounding government debt like Support for Mortgage Interest?**
No. Legacy SMI charges roughly 4.50% compounding interest with no payroll repayment rail, causing balances to snowball to 1.47 times their real value over 20 years. Option 2B floats at HM Treasury's 2.45% PES rate and is capped each year at UK CPI inflation, averaging 1.79% nominal. Even if a low-income family pays £0 through payroll for 20 years, their real debt remains flat rather than growing, and any shortfall below the £10,000 equity floor upon voluntary sale is written off non-recourse.

**4. What happens to the 76,080 homeowner families already in arrears right now?**
They would be protected immediately from Royal Assent rather than waiting years for IT rollout. The proposed Day-1 Urgent Interim Bridge would activate an automatic statutory possession standstill and manual token casework team for active court claims across Months 1 to 27. Once the national portal launches, a One-Off 12-Month Transitional Legacy Arrears Cure Window would rescue an estimated 36,196 to 47,608 pre-enactment arrears households—clearing arrears back to £0 and resetting the 12-month Mortgage Charter clock—for a one-off net cost of £53 million to £71 million.

**5. Does this require higher Income Tax or National Insurance for working families?**
No. Funded standalone through Pathway 1—Incremental HMRC Tax-Gap Compliance strictly above existing Budget forecasts—RP-3 Option 2B imposes £0 in extra direct tax on 100% of compliant UK households and businesses. Alternatively, it fits easily inside 11% of Policy Paper 2's £800 million unallocated Higher Education surplus, or absorbs just 0.6% of the OBR's October 2026 £15.0 billion Stability Rule headroom.

**6. What if house prices crash by 15% immediately after the scheme launches—or hit alongside a wider recession?**
Model v0.5.0 stress-tests both an immediate Year-1 15% house-price collapse and a correlated Joint Recession combining a 1.5 times surge in involuntary shocks with a simultaneous 15% house-price fall across all 40,000 simulated paths. Under a standalone 15% crash, 99% of nominal principal is recovered and Managed OBC net cost rises by just £5 million to £96 million. Even under the Joint Recession stress test (175,195 claims), 98.8% of nominal principal is still repaid and Managed OBC net cost caps cleanly at £140 million—just 0.93% of OBR Stability Rule headroom—with cyclical impairment absorbed inside demand-led RAME without squeezing RDEL budgets.

### Plain-English Glossary of Key Terms

| Term or Acronym | Plain-English Explanation |
|---|---|
| Architecture C Savings Gate | RP-3's cliff-free liquid savings check protecting at least £6,000 or two months of mortgage payments, tapering support smoothly by 10% of excess savings so saving £1 extra never destroys £1,026 in monthly help. |
| Automatic Statutory Postponement | A UK-wide legal rule moving the government's subordinated second charge automatically behind a cheaper like-for-like rival remortgage for a £0 fee, eliminating Help to Buy mortgage-prisoner lock-in. |
| Basel 3.1 (PS1/26) and SDDT (PS4/26) | PRA bank and building-society capital rules live from 1 January 2027. Because RP-3 sits strictly behind the first mortgage, banks face zero extra capital risk weights when customers enrol. |
| CRA Status 0 | The clean Up-to-Date monthly payment code sent to credit bureaus. Paying 100% of contractual capital and interest on time keeps credit files factually clean throughout Months 1 to 18. |
| Dual-Ledger Firewall | A strict fiscal discipline rule crediting £0.0 million in unverified Temporary Accommodation or DWP SMI savings on the main Ledger 1 budget scorecard, reporting homelessness break-even figures separately in Ledger 2. |
| F.4 Asset versus D.99 Transfer | ONS National Accounts split separating recoverable government lending (F.4, 94.43% under Option 2B, £0 borrowing impact) from upfront expected write-offs (D.99, 5.57%, £33.4 million hitting borrowing). |
| HMRC RTI and 11% ICR Stacking Cap | Live employer payroll reporting used to collect 3% (£24,500 to £45,000) and 6% (above £45,000) repayments once back in work, throttled automatically to 2% whenever a 9% undergraduate student loan is running. |
| Lender Verification Token | A neutrally named, cryptographically signed digital confirmation issued by lenders within 48 hours verifying owner-occupier status, monthly contractual payment, estimated LTV, and payment account details. |
| Managed OBC (Optimism Bias) | HM Treasury Green Book cost contingencies baked directly into headline budgets—adding 100% to IT capital (£80 million) and 20% to operational running costs (£49 million present value). |
| Mortgage Charter 30-Month Stack | Because RP-3 keeps contractual payments 100% up to date for up to 18 months, the existing 12-month HM Treasury Mortgage Charter repossession moratorium stacks sequentially from Month 19 for 30 months of stability. |
| Negative-Equity Principal Clawback | A 36-month statutory rule requiring the senior bank to rebate 100% of mortgage principal funded by RP-3 across Months 1 to 18 if the home is repossessed or sold in negative equity, stopping taxpayer bank bailouts. |
| PES (2025) 09 Rate (2.45%) | HM Treasury's official 2.45% nominal sovereign discount rate for financial instruments, used both to price RP-3's floating borrower interest (capped at UK CPI) and to score exact loan impairments. |
| RAB Charge | Resource Accounting and Budgeting charge—the percentage of every £100 lent expected to be lost in present value. Option 2B achieves a 5.57% ex-administration RAB (15.12% all-in Managed OBC). |
| RDEL, CDEL and RAME | HM Treasury Consolidated Budgeting Guidance controls separating day-to-day running costs (RDEL), IT or capital investment (CDEL), and demand-led loan impairments (RAME). |
| Temporary Accommodation (TA) | Council-funded emergency housing including nightly-paid private rentals and bed-and-breakfast hotels—costing £19,500 per household each year in England (£39,000 over two years) with 0% recovery. |

*Source: Plain-English synthesis reconciled directly to RP-3.md Section 6.3A and Project DELTA Model v0.5.0 locked tables.*

<!-- ANTIGRAVITY CHART DATA SPECS: BATCH 2 (FIGURES 4, 5, 6, 7)
GLOBAL CHART GOVERNANCE:
- Background: #FFFFFF (plain white, zero dark-mode canvas)
- Resolution: 300 DPI static PNGs + exact JSON spec (pp3_charts_spec.json)
- Axes: Strictly single-axis per panel (zero dual-axis charts)
- UK Government Analysis Function Accessible Palette:
  - Dark Blue (Primary Lead / RTI): #12436D
  - Turquoise (Equity Sale / Recovery / Central): #28A197
  - Dark Pink / Burgundy (Impairment / Counterfactual / Stress): #801650
  - Orange (Highlight / Warning / Upper Stress): #F46A25
  - Dark Grey (Baseline / Reference / Stock): #3D3D3D
  - Light Purple (Civic Infrastructure / Secondary): #A285D1

FIGURE 4 (pp3_fig4_decile_recovery_mix.png):
- Type: 100% Stacked Horizontal Bar Chart (single X-axis: 0 to 100%)
- X-axis: "Share of Gross RP-3 Option 2B Loan Outlay (% Present Value at 2.45% PES)" | Range: 0 to 100
- Categories (from DELTA_v0.5.0_RP3_Tables.md Table 5A Part 1):
  - labels: ["D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "D10", "UK Weighted Total"]
- Series 1 — HMRC RTI Payroll Recovery PV (%) (#12436D): [0.8, 3.8, 9.6, 19.3, 28.8, 37.8, 46.9, 51.8, 55.3, 70.0, 39.3]
- Series 2 — Equity Sale plus Bank Clawback Recovery PV (%) (#28A197): [89.7, 86.9, 81.8, 73.2, 64.9, 56.6, 48.0, 43.8, 41.3, 27.1, 55.2]
- Series 3 — Ex-Admin FReM RAB Impairment (%) (#801650): [9.48, 9.34, 8.61, 7.50, 6.38, 5.59, 5.17, 4.42, 3.35, 2.83, 5.57]
- Side annotation (text callout column on right, no secondary axis): Median Clearance Years [15.0, 14.0, 11.0, 10.0, 8.0, 6.0, 5.0, 4.0, 3.0, 2.0, 6.0]

FIGURE 5 (pp3_fig5_sensitivity_scorecard.png):
- Type: Horizontal Bar Chart (single X-axis)
- X-axis: "All-In Annual Managed OBC Net Fiscal Cost (£ million, Constant 2026 Prices)" | Range: 0 to 190
- Categories & Exact Locked Values (from DELTA_v0.5.0_RP3_Tables.md Table 5C):
  - labels: [
      "Option 1 Low-Strict (1m Wait, <£6k Gate)",
      "Option 2B at 3-Month Wait (Credit Scarring)",
      "Option 2B Primary Lead (1m Wait, 62% Take-Up)",
      "Option 2B Stress: -15% Year-1 HPI Crash (With Clawback)",
      "Option 2B at 0-Day Wait (55% Take-Up)",
      "Option 2B Stress: 100% Eligible Take-Up Ceiling",
      "Option 2A Sensitivity (0% Core Rate)",
      "Option 3 Universal 0-Day (Uncapped, 0% Core)"
    ]
  - values: [67.4, 77.7, 90.7, 95.7, 102.1, 141.3, 159.1, 171.5]
  - bar_colors: ["#3D3D3D", "#3D3D3D", "#12436D", "#F46A25", "#28A197", "#F46A25", "#A285D1", "#801650"]
- Vertical Reference Callout: x = 90.7 (#12436D dotted line, "Primary Lead: £90.7m / 0.60% OBR Stability Headroom")

FIGURE 6 (pp3_fig6_incidence_vs_counterfactuals.png):
- Type: Two-Panel Side-by-Side Horizontal Bar Chart (strictly single X-axis per panel, #FFFFFF background)
- Panel A — "Where Does RP-3 Option 2B's £776 Net Cost per Household Go?" (X-axis: Share %, 0 to 75):
  - labels: ["Lean Non-Profit Civic Infrastructure (IT + RDEL)", "Borrower Protection (CPI Cap + £10k Floor)", "Post-Clawback Residual Lender Exposure"]
  - shares_pct: [63.2, 36.7, 0.1]
  - per_hh_gbp: [490, 285, 1]
  - colors: ["#A285D1", "#28A197", "#F46A25"]
- Panel B — "Net Exchequer Cost per Assisted Household (£, Constant 2026 Prices)" (X-axis: £, 0 to 100000):
  - labels: [
      "RP-3 Option 2B (94.4% PV Recovered)",
      "UC Local Housing Allowance (1 Yr, 0% Recovered)",
      "English Temporary Accommodation (1 Yr, 0% Recovered)",
      "English Temporary Accommodation (2-Yr Family, 0% Recovered)",
      "2009 to 2014 Mortgage Rescue Scheme Grant (Historical)"
    ]
  - values_gbp: [776, 11400, 19500, 39000, 93000]
  - colors: ["#12436D", "#3D3D3D", "#801650", "#801650", "#F46A25"]

FIGURE 7 (pp3_fig7_transitional_legacy_rescue.png):
- Type: Grouped Horizontal Bar Chart (single X-axis: Household Accounts)
- X-axis: "UK Owner-Occupier Mortgages in Arrears (Accounts, Q3 2026 Calibration)" | Range: 0 to 82000
- Categories (from DELTA_v0.5.0_RP3_Tables.md Table 5F):
  - labels: [
      "Total Q3 2026 Arrears Stock (2.5% or More)",
      "Moderate to High Band (2.5% to 10.0% Arrears)",
      "Severe Legacy Band (Over 10.0% Arrears)"
    ]
- Series 1 — Total Q3 2026 Homeowner Arrears Stock (#3D3D3D): [76080, 47840, 28240]
- Series 2 — Rescued Households: Central Transitional Scenario (£53.3m Net) (#28A197): [36196, 26312, 9884]
- Series 3 — Rescued Households: Upper Stress Scenario (£70.5m Net) (#12436D): [47608, 33488, 14120]
- Annotation Box (#F46A25 border): "One-Off Net Cost: £53.3m Central (£1,471/HH) to £70.5m Upper (£1,481/HH) | 8.9% to 11.8% of Year 2 HMRC Tax-Gap Compliance | £0.0m TA credits in Ledger 1"
-->