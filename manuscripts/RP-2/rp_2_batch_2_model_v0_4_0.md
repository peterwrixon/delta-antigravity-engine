# Section 3: Unified 14-Subject Microsimulation, DfE to ONS Convergence, Hybrid Option T1-B and T3 Transition Fairness, and GraT Incidence

<span class="para-num">3.1</span> Evaluating a structural overhaul of English higher education finance requires a microsimulation engine capable of replicating official Department for Education (DfE) statutory forecasts while isolating the exact fiscal, accounting, and distributional effects of floating nominal interest alignment, non-CPO Public Trust housing, and subject-tiered Net TRAC pricing. Deterministic models relying on average graduate salaries systematically understate Resource Accounting and Budgeting (RAB) write-offs because income-contingent repayment (ICR) payoffs are non-linear and concave in annual earnings. Accurate valuation therefore demands longitudinal, borrower-level stochastic simulation calibrated directly to linked administrative tax and educational records.

<span class="para-num">3.2</span> All student finance outputs in RP-2 `v0.6.0` are generated deterministically by the Project DELTA Fiscal Model `v0.6.0` (67 of 67 automated pytest verification checks passing), executing one unified bottom-up 75,000-borrower production Monte Carlo cohort stratified proportionally across 14 verified DfE Longitudinal Education Outcomes (LEO) 2023–24 subject buckets (representing England's 450,000 annual domestic full-time undergraduate entrants at an exact 1:6 sampling ratio). This unified architecture guarantees an exact 0.00 percentage point residual between subject-level Table 3B and headline Table 3 Layer 3. This section sets out the econometric and nominal accounting specification of the engine (Section 3.1), verifies out-of-sample calibration against DfE July 2026 Plan 5 and live Plan 2 forecasts alongside exact DfE to ONS convergence (Section 3.2), presents the full 4-layer cumulative waterfall, decile-by-decile incidence, and explored sensitivities (Section 3.3), audits the unified 14-subject Choice B matrix and Graduate versus Non-Graduate Taxpayer (GraT and Non-GraT) fairness scorecard (Section 3.4), and establishes the evidence-backed Years 1 to 9 living-away transition architecture under Hybrid `Option T1-B` plus `Option T3` (Section 3.5).

## 3.1 Econometric and Nominal Accounting Specification of the Project DELTA Fiscal Model v0.6.0

<span class="para-num">3.3</span> Within the Project DELTA Fiscal Model `v0.6.0`, every simulation is initialised from an immutable deterministic pseudo-random number generator seed, guaranteeing bit-for-bit analytical reproducibility under UK Government Analysis Function Reproducible Analytical Pipelines (RAP) and HM Treasury AQuA Book standards.

### 1. Disaggregating the 450,000-Entrant Cohort into 14 Verified DfE LEO 2023–24 Subject Buckets

<span class="para-num">3.4</span> The primary empirical earnings spine is the Department for Education's *Graduate labour market outcomes (LEO): 2023 to 2024* (published 25 June 2026), anchored to England-provider, UK-domiciled first-degree graduates. Official England first-degree benchmarks record a Year 1 median of £26,000, a Year 5 median of £33,300 (interquartile range £19,000; 88.3% sustained employment or further study), and a Year 10 median of £38,800 **[A]**. Disaggregating the 450,000-entrant cohort into 14 verified subject buckets—splitting 3-year BEng/BSc from 4-year MEng in Engineering and 3-year BSc Sciences/Biosciences from 4-year Integrated Master's in Physical, Mathematical and Natural Sciences—resolves four aggregation distortions present in coarser 3-tier models:

* **Isolating Standalone Economics from Business and Law:** At Year 5, Economics (£51,200 median; £32,900 IQR) out-earns Business and Management (£35,100) by £16,100 and Law (£33,300) by £17,900, and by Year 10 Economics (£71,400) overtakes Medicine (£66,200) **[A]**.

* **Capturing the Internal STEM Median Gap:** Within Bucket 4, quantitative Mathematical Sciences (£43,900) and Physics and Astronomy (£43,600) sit over £11,000 above Biosciences (£32,900) and Sport and Exercise Sciences (£30,700), requiring an explicit two-component mixture in Bucket 4A alongside 4-year quantitative Integrated Master's in Bucket 4B **[A, B]**.

* **Modelling NHS Agenda for Change Pay Compression:** Nursing and Midwifery starts second-highest in England at Year 1 (£34,000; 93.7% sustained work or study), yet advances by just £4,400 across the next nine years—falling below the England all-subject average by Year 10 (£38,400 versus £38,800) **[A]**. Allied Health Professions exhibit identical public-monopsony pay compression **[A]**.

* **Postgraduate Professional Truncation in Law and Incorporation in Dentistry:** Law's low Year 1 LEO median (£23,800) reflects heavy SQE, LPC, or BTC vocational study (44.8% enrolled in Year 1) before widening steeply by Year 10 (£43,900 median; P75 £66,600), while Dentistry adjusts smoothly for incorporated practice dividends excluded from PAYE **[A, B]**.

<span class="para-num">3.5</span> Entrant shares across the 14 buckets reconcile to 100.0% of England's 450,000 domestic full-time undergraduate cohort by triangulating HESA 2024/25 UK undergraduate statistics (SB273), UCAS End-of-Cycle 2025 acceptances, OfS English Price Group FTE weights, and DfE LEO graduating counts. As an external validation check, these 14 entrant weights reproduce KPMG RR1641's 2023–24 mean fEC (£12,310 modelled versus £12,317 published) and DfE LEO's Year 5 sustained work or study rate (88.1% modelled versus 88.3% published) **[A, B]**.

### 2. Augmented Subject-Specific Mincer Dynamics, Bimodal Attachment and Nominal Uprating

<span class="para-num">3.6</span> Within each subject bucket $g \in \{1, \dots, 14\}$, borrower $i$'s annual gross working earnings $Y^{\text{work}}_{i,g,t}$ in post-graduation year $t \in \{1, \dots, 73\}$ follow a subject-calibrated augmented Mincer panel specification:

$$
\ln\!\left(Y^{\text{work}}_{i,g,t}\right) = \alpha_{0,g} + \beta_{1,g}\,\tilde{t} + \beta_{2,g}\,\tilde{t}^2 + g_{\text{AWE}}(t - 1) + u_{i,g} + e_{i,g,t}
$$

<span class="para-num">3.7</span> where $\tilde{t} = \min(t,\, 46)$ caps working experience returns at 46 years, $\alpha_{0,g}$ and $(\beta_{1,g}, \beta_{2,g})$ match each bucket's empirical LEO 2023–24 Year 1, Year 5, and Year 10 trajectory uprated to 2026 prices, and $g_{\text{AWE}} = 1.2\%$ per year captures long-run real Average Weekly Earnings (AWE) growth **[B]**. Dispersion is driven by permanent unobserved individual ability $u_{i,g} \sim \mathcal{N}(-0.5\sigma_{u,g}^2,\, \sigma_{u,g}^2)$ calibrated to each bucket's empirical Year 5 IQR, persistent AR(1) career shocks $e_{i,g,t} = \rho e_{i,g,t-1} + \eta_{i,g,t}$ ($\rho = 0.78$, $\sigma_e = 0.20$), and a subject-weighted bimodal labour-market attachment mask calibrated to each bucket's verified Year 5 work or study rate **[B]**.

### 3. UCAS 2025 Entrant Ages, Retirement Transition and Shared ONS Mortality (Zero Estate Recovery)

<span class="para-num">3.8</span> Every simulated borrower draws a Statutory Repayment Due Date (SRDD) age anchored to UCAS 2025 UK-domiciled full-time undergraduate acceptances (57.5% entering at age 18, 21.4% at ages 19 to 20, and 21.1% mature entrants aged 21 and over), transitioning from Mincer working earnings to retirement pension income $Y^{\text{pen}}_i = \text{clip}(£11,900 + 0.35\bar{Y}^{\text{late}}_i,\, £11,900,\, £95,000)$ at State Pension Age 68 **[A, B]**. To guarantee zero stochastic mortality noise between policy layers, the engine pre-draws one shared 1-indexed borrower death-year vector $D_i \in \{1, \dots, 73\}$ across all 75,000 borrowers using Common Random Numbers governed by the ONS National Life Tables Gompertz-Makeham hazard $q(x)$:

$$
q(x) = \begin{cases} \text{clip}\!\left(0.00035 + 0.000018 \cdot \exp\!\left(0.094(x - 20)\right),\; 0.0003,\; 0.35\right) & \text{if } x < 95 \\ 1.0 & \text{if } x \ge 95 \end{cases}
$$

<span class="para-num">3.9</span> Across every policy layer and explored sensitivity in `v0.6.0`, UK statutory law governs death unconditionally: at $t = D_i$, any remaining unpaid student loan balance cancels immediately with **£0.00 estate recovery**, permanently excluding Lifelong Probate by design **[A, B]**.

### 4. Exact Nominal Cash-Flow Evolution and HM Treasury Indicative Inflation Path

<span class="para-num">3.10</span> The engine evaluates all student loan contracts, threshold upratings, and discounting kernels explicitly in nominal sterling anchored to HM Treasury PES (2025) 09's indicative nominal RPI path (3.00% nominal to February 2030 and 2.10% nominal thereafter) **[A]**. For borrower $i$ in repayment year $t \in \{1, \dots, T_i\}$ with nominal balance $B^{\text{nom}}_{i,t}$, nominal earnings $Y^{\text{nom}}_{i,t}$, statutory nominal repayment threshold $\theta^{\text{nom}}_t$, marginal rate $\tau = 9.0\%$, and contractual nominal interest rate $i^{\text{nom}}_{i,t}$, discrete-time amortisation obeys:

$$
R^{\text{nom}}_{i,t} = \begin{cases} \min\!\left(B^{\text{nom}}_{i,t-1}(1 + i^{\text{nom}}_{i,t}),\; \tau \cdot \max(0,\, Y^{\text{nom}}_{i,t} - \theta^{\text{nom}}_t)\right) & \text{if } t \le \min(T_i, D_i - 1) \\ 0 & \text{otherwise} \end{cases}
$$

$$
B^{\text{nom}}_{i,t} = \max\!\left(0,\; B^{\text{nom}}_{i,t-1}(1 + i^{\text{nom}}_{i,t}) - R^{\text{nom}}_{i,t}\right)
$$

<span class="para-num">3.11</span> Executing this recursion directly in nominal sterling enables exact side-by-side computation of both DfE FReM RAB (discounting $\{R^{\text{nom}}_{i,t}\}$ at $\max(\text{intrinsic IRR}, 2.45\%\text{ nominal PES})$) and ONS ESA 2010 `D.99` Capital Transfers (discounting the identical stream at contractual nominal interest $\{i^{\text{nom}}_{i,t}\}$) on every simulated borrower **[A, B]**.

### Table 3.1: Core Empirical, Demographic, Accounting and Simulation Parameters of the Project DELTA Fiscal Model v0.6.0

| Parameter Domain | Locked v0.6.0 Production Specification | Statutory, Administrative or Empirical Source | Badge |
|---|---|---|---|
| **Cohort Architecture and Scale** | One unified bottom-up 75,000-borrower cohort across 14 verified LEO subject buckets (450,000 English FT UG entrants; 1:6 proportional weighting). | Eliminates legacy reconciliation seams (0.00pp Table 3B to Table 3 residual); 67 of 67 pytest checks passing. | [B] |
| **Subject Earnings and Dispersion** | Subject-calibrated Mincer trajectories matching DfE LEO 2023–24 Yr 1, Yr 5 and Yr 10 medians, IQRs and work or study rates. | DfE *Graduate labour market outcomes (LEO): 2023 to 2024* (25 June 2026) and HESA SB273 2024/25 entrant weights. | [A, B] |
| **Entrant Ages and Mortality** | UCAS 2025 SRDD ages (57.5% age 18, 21.4% ages 19 to 20, 21.1% mature) plus one shared CRN ONS Gompertz-Makeham mortality vector (£0.00 estate recovery). | UCAS 2025 End-of-Cycle and ONS National Life Tables; Lifelong Probate permanently excluded by design. | [A, B] |
| **Primary Financial Valuation (DfE FReM)** | HM Treasury PES (2025) 09: 2.45% nominal across all years (anchored alongside 3.00% to Feb 2030 and 2.10% from Feb 2030 indicative nominal RPI). | HMT PES (2025) 09 (4 Dec 2025) and FReM 2025–26 Ch. 8 Table 8.2 IFRS 9 Interpretation 4. | [A] |
| **National Accounts Valuation (ONS)** | Partitioned Loan-Transfer approach discounting nominal repayments at contractual nominal interest (Layers 1 to 3: 2.45% nominal floating PES). | ONS Methodological Guide Sections 4 and 5.4; ESA 2010 paras 20.121 and 6.61; MGDD 2022 Ch. 4.8. | [A] |
| **Statutory Thresholds and Commuter Split** | Plan 5 and Reform default: £25,000 (rising to £26,025 on 6 Apr 2027, RPI-linked); Plan 2 frozen £29,385 and £52,885 to 5 Apr 2030; 32% home and 68% away. | DfE and SLC Nov 2026; 2026 (No. 2) Regulations; UCAS 2025 and domicile-adjusted HESA 2024/25 DT051 Table 57. | [A, B] |
| **Net TRAC Unit Costs and Clinical Isolation** | KPMG RR1641 2023–24 weighted fEC £12,317/FTE uprated 6.5% to £13,110/FTE (2026–27); Choice B = £11,240 fee plus £1,870 Uni grant (£2.77bn/cohort). | DfE and KPMG RR1641 (17 Sept 2026); OfS Annual TRAC 2024–25 (OfS 2026.40); NHS LSF (£0.68bn) and DHSC tariffs (£1.75bn) isolated outside Uni TRAC. | [A, B, C] |
| **Active Non-CPO SPTSA and Transition Bridge** | Split-Spec `S.11001` SPTSA: £83,059/bed (£84.72bn CapEx across 800k/180k/40k); Hybrid Option T1-B plus T3 Years 1 to 9 transition bridge. | Strictly zero LURA 2023 hope-value CPOs; decoupled 9-year ramp; £5.19bn 9-yr T1-B D.99 England lead (£0.130bn RDEL admin). | [A, B, C] |

*Source: Project DELTA Fiscal Model v0.6.0 (`DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md`).*

## 3.2 DfE July 2026 Calibration, Exact Nominal DfE to ONS Convergence and the ESA 2010 Maintenance-Loan Fiscal Illusion

<span class="para-num">3.12</span> Official English student loan benchmarks are locked in DfE's *Student loan forecasts for England: financial year 2025–26* (published 9 July 2026) and House of Commons Library Briefing SN01079 (30 November 2026) **[A]**. Running Layer 0 (Current Law Plan 5) and the Live Plan 2 Memo on the unified 14-subject cohort with statutory ONS mortality active reproduces every official DfE benchmark within tight validation tolerances:

* **Layer 0 — Plan 5 Baseline Calibration:** Simulated expected mean borrowing matches DfE's statutory target exactly at £45,190 (gross annual outlay £20.34 billion) **[B]**. Under HM Treasury PES (2025) 09 2.45% nominal discounting, simulated DfE FReM RAB reaches 32.33%—within 0.67 percentage points of DfE July 2026's 33% target—while the full repayment share reaches 52.5% (against DfE's 55% target) and Lifetime Earnings Decile 1 repays 6.8% (£3,252 in 2026 prices, matching DfE Table 9's benchmark) **[B]**. Simultaneously, discounting the identical Plan 5 repayments at contractual indicative nominal RPI yields an ONS `D.99` capital transfer share of 30.30%, exposing an active 2.03 percentage point DfE to ONS valuation gap **[B]**.

* **Live Plan 2 Baseline Calibration:** Simulated mean borrowing matches DfE's £52,000 target (gross outlay £23.40 billion), generating a DfE FReM RAB of 38.33% (within 0.67 percentage points of DfE July 2026's 39% target) and a 19.3% full repayment share (80.7% write-off rate) **[B]**. Because Plan 2's contractual nominal interest rate sits well above 2.45% nominal, ONS's contractual discounting produces a 52.80% ONS `D.99` transfer share, opening a 14.47 percentage point DfE to ONS accounting wedge **[B]**.

<span class="para-num">3.13</span> Binding reformed contractual nominal interest to HM Treasury's floating annual PES nominal discount rate ($i^{\text{nom}}_t \equiv d^{\text{PES}}_t = 2.45\%$ nominal) forces ONS's contractual discount factor and DfE's PES discount factor into exact mathematical identity across all periods. Automated pytest verification in `v0.6.0` confirms three properties: (i) an exact **0.00 percentage point DfE to ONS gap** across Layers 1 (31.29%), 2 (27.28%), and 3 (29.50%); (ii) an exact **0.00% RAB and 0.00% `D.99` transfer** for 100% of surviving full repayers; and (iii) **zero-PSNB balance-sheet revaluation treatment (`PSNFL` only)** for routine annual PES resets under ONS Methodological Guide Section 5.4 and ESA 2010 paragraph 6.61, mirroring CBG 2026–27 `RAME` ringfencing **[A, B]**.

<span class="para-num">3.14</span> While floating PES alignment unifies the magnitude of DfE RAB and ONS `D.99`, UK National Accounts still embed the ESA 2010 Maintenance-Loan Fiscal Illusion: 100% of expected write-offs on SLC's £11.75 billion of living-cost maintenance loans score as capital transfers (`D.99`) inside PSNI, whereas equivalent direct maintenance grants score as current transfers (`D.759`) inside PSCBD **[A]**. RP-2 scores every direct student living and utility grant transparently inside PSCBD—still achieving a consolidated Year 5 Post-Tax PSCBD surplus of £0.83 billion under `portfolio_a_plus`—while advancing a two-track institutional recommendation: an immediate domestic OBR Maintenance-Loan `D.99` PSCBD Memorandum Line and UK leadership in the IMF GFSM and post-2025 SNA/ESA/MGDD cycle to reclassify maintenance-loan write-offs as `D.75` Current transfers **[A]**.

## 3.3 Full 4-Layer Cumulative Waterfall, Decile-by-Decile Incidence (Table 3A) and Explored Sensitivities (Table 3C)

<span class="para-num">3.15</span> Evaluating RP-2 across its four cumulative policy layers (locked Table 3 in Section 1.1) isolates the marginal contribution of accounting alignment (Layer 1), `S.11001` Split-Spec SPTSA housing and cost-anchored maintenance (Layer 2), and Choice B 14-subject Net TRAC tuition and Priority, Clinical and STEM grants (Layer 3). Moving from Layer 0 to Layer 1 collapses the DfE to ONS gap to 0.00 percentage points and trims unified RAB outlay from £6.57 billion to £6.36 billion **[B]**. Moving from Layer 1 to Layer 2 compresses cohort mean debt by £9,951 (22.0%) to £35,239, lowers unified RAB to 27.28% (£4.33 billion outlay), lifts full repayment to 57.2%, and drops the static Non-GraT tax bill to £2.41 billion (£66 per adult) **[B, C]**. Moving from Layer 2 to Layer 3 reinvests that fiscal headroom into £2.77 billion of Direct University Teaching Grants (£13,110 per FTE weighted Net TRAC; £0.00 domestic teaching deficit), settling final mean debt at £38,925 (£6,265 below Plan 5), unified RAB at 29.50% (£5.17 billion outlay), Total Core HE Subsidy at £7.94 billion (81.8% graduate-funded), and the static Non-GraT bill at £3.69 billion (£101 per adult—just £6 per adult per year above Plan 5) **[B, C]**.

### Table 3A: Student Finance Distributional DfE FReM RABs Across Lifetime Earnings Deciles 1 to 10 (2.45% Nominal PES)

| Lifetime Earnings Decile | Mean 43-Yr Earnings (£) | Plan5_Baseline RAB (%) | REF-FREM-35 RAB (%) | REF-FREM-40 Lead RAB (%) | REF-FREM-SPA Upper RAB (%) |
|---|---:|---:|---:|---:|---:|
| Decile 1 | 116,136 | 93.2 | 93.6 | 92.2 | 89.7 |
| Decile 2 | 293,651 | 78.7 | 79.9 | 75.4 | 69.7 |
| Decile 3 | 612,669 | 59.8 | 63.3 | 55.5 | 48.6 |
| Decile 4 | 1,120,442 | 58.1 | 63.6 | 53.1 | 41.7 |
| Decile 5 | 1,447,544 | 23.0 | 29.6 | 15.7 | 8.5 |
| Decile 6 | 1,726,694 | 6.6 | 7.7 | 2.2 | 1.8 |
| Decile 7 | 2,024,447 | 3.6 | 1.2 | 0.7 | 0.8 |
| Decile 8 | 2,399,112 | 2.5 | 0.6 | 0.5 | 0.6 |
| Decile 9 | 2,956,654 | 1.5 | 0.5 | 0.5 | 0.5 |
| Decile 10 | 4,498,430 | 0.2 | 0.3 | 0.3 | 0.3 |

*Source: Project DELTA Fiscal Model v0.6.0 (`DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md`, Table 3A). Surviving full-repayer RAB under `REF-FREM-40` is 0.00%; the 0.3% to 0.7% residual in Deciles 7 to 10 reflects strictly statutory premature-mortality cancellation at death with £0.00 estate recovery.*

<span class="para-num">3.16</span> Four distributional findings stand out from Table 3A: (i) middle-income graduates achieve the sharpest amortisation gains, with Decile 5 RAB falling by 7.3 percentage points (23.0% to 15.7%) and Decile 4 falling by 5.0 percentage points (58.1% to 53.1%) without any increase in monthly 9.0% payroll deductions; (ii) Decile 1 downside credit insurance remains fully protected at 92.2%; (iii) Deciles 7 to 10 collapse to pure premature-mortality residuals (0.3% to 0.7%), eliminating Plan 5's hidden post-2030 interest wedge; and (iv) `REF-FREM-SPA` (State Pension Age 68 locked at entry) grants mature entrants aged 29 and over shorter repayment horizons while saving £0.59 billion per cohort **[B]**.

### Table 3C: RP-2 Explored Alternatives and Sensitivities (Lifelong Probate and LURA CPOs Permanently Excluded)

| Explored Alternative or Sensitivity | Mean Debt (£) | PES FReM RAB (%) | Cohort RAB Outlay (£bn) | Direct Uni Grants (£bn) | Total Core HE Subsidy (£bn) | Delta Subsidy vs Lead (£bn) | Static Non-GraT Bill (£bn) | Static Non-GraT per Adult (£/adult) | Policy and Analytical Note |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| REF-FREM-SPA (Upper-Bound Sensitivity: SPA 68 Locked at Entry) | 38,925 | 26.14 | 4.58 | 2.77 | 7.35 | -0.59 | 3.42 | 94 | Saves £0.59bn/cohort vs REF-FREM-40 (earmarked for ages 60+ preventative NHS/occupational health) |
| REF-FREM-35 (Lower-Bound Sensitivity: 35-Yr Write-Off) | 38,925 | 33.85 | 5.93 | 2.77 | 8.70 | +0.76 | 4.05 | 111 | Shorter 35-year write-off tail |
| AWE Threshold Indexation (+1.2%/yr Real — End Fiscal Drag) | 38,925 | 39.82 | 6.97 | 2.77 | 9.75 | +1.81 | 4.53 | 124 | Ends real threshold drag on 40-yr arm |
| Choice A: Full 14-Subject Grants (£4.06bn Grants, Capped Non-Priority Fees) | 36,668 | 27.73 | 4.58 | 4.06 | 8.64 | +0.70 | 4.02 | 110 | £0.00 domestic TRAC deficit (+£1.29bn extra grant vs Choice B) |
| Choice C: Capped Non-Priority Fees w/o Non-Priority Grants (£2.77bn Grants) | 36,668 | 27.73 | 4.58 | 2.77 | 7.35 | -0.59 | 3.42 | 94 | Leaves -£1.29bn/cohort unpaid domestic TRAC deficit on universities |
| Rail 2 Essentials ICR Loan Comparator (£750/yr Cap at 60% Take-Up vs £1,000/yr Lead) | 38,558 | 29.35 | 5.09 | 2.77 | 7.86 | -0.07 | 3.66 | 100 | Lower Rail 2 cap; 0.00pp DfE-ONS gap; Option A commuter transport £1,080/yr deduplicated |
| Rail 2 Essentials ICR Loan Excluded (£0/yr — Pure Rent and £1,080 Commuter Transport Base) | 37,458 | 28.90 | 4.87 | 2.77 | 7.64 | -0.30 | 3.55 | 97 | Baseline without optional Rail 2 drawdown; isolates exact marginal Rail 2 D.99 cost |
| GraT/Non-GraT Tax-Mix Sensitivity — Low Non-GraT (42.9% Non-GraT / 57.1% GraT) | 38,925 | 29.50 | 5.17 | 2.77 | 7.94 | 0.00 | 3.41 | 93 | HMRC/LFS tax-incidence sensitivity on Layer 3 subsidy (£7.94bn) |
| GraT/Non-GraT Tax-Mix Sensitivity — Central (46.5% Non-GraT / 53.5% GraT) | 38,925 | 29.50 | 5.17 | 2.77 | 7.94 | 0.00 | 3.69 | 101 | HMRC/LFS tax-incidence sensitivity on Layer 3 subsidy (£7.94bn) |
| GraT/Non-GraT Tax-Mix Sensitivity — High Non-GraT (51.2% Non-GraT / 48.8% GraT) | 38,925 | 29.50 | 5.17 | 2.77 | 7.94 | 0.00 | 4.06 | 111 | HMRC/LFS tax-incidence sensitivity on Layer 3 subsidy (£7.94bn) |

*Source: Project DELTA Fiscal Model v0.6.0 (`DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md`, Table 3C). Upper-Bound Health Co-Investment Memo: `REF-FREM-SPA` saves £0.59 billion per cohort versus `REF-FREM-40` (earmarked for ages 60+ preventative NHS and occupational health).*

## 3.4 Unified 14-Subject LEO and Choice B Reconciliation, GraT Incidence and Post-16 FE Parity Diagnostics

<span class="para-num">3.17</span> Table 2.3 (locked Table 3B) reconciles every subject bucket cleanly to Layer 3's headline 29.50% unified RAB (0.00 percentage point residual). Standalone Economics carries the lowest Exchequer credit loss (12.0% RAB; £53.9 million cohort subsidy despite £0 upfront grant), while Engineering (18.1% BEng; 17.7% MEng), 4-year Integrated Master's Sciences (17.7%), and Medicine and Dentistry (19.3%) sustain low credit losses even on 4-to-5-year principals **[B, C]**. Nursing and Midwifery (21.9% RAB; £21,507 debt) and Allied Health (22.5% RAB; £23,729 debt) confirm that explicit £8,185 to £8,970 upfront university grants resolve NHS recruitment debt aversion cleanly, whereas Creative Arts (£14,485 Full Net TRAC fee; 52.2% RAB; £1,215.1 million cohort subsidy) preserves studio departments through transparent ICR downside insurance backed by Section 2.3.1's UCAS Value Box and High-RAB Circuit-Breaker **[B, C]**.

<span class="para-num">3.18</span> To ground taxpayer legitimacy empirically, RP-2 triangulates ONS Census 2021, DfE GLMS 2024, and HMRC July 2026 marginal Income Tax bands (Tables 2.4 and 2.5) across FY 2025–26 revenue anchors (£323 billion Income Tax, £70 billion Employee NICs, £175 billion VAT) **[A, C]**. Although graduates represent 32.9% of UK adults aged 16 and over, they pay an estimated 59.5% of Income Tax, 50.3% of Employee NICs, 43.6% of Household VAT, and **53.5% of Combined Core Household Taxes** (sensitivity 48.8% to 57.1%), placing the **Non-GraT share at 46.5%** (sensitivity 42.9% to 51.2%) across 36.5 million Non-GraT adults **[C]**. Applying this weight to Layer 3's £7.94 billion Total Core HE Public Subsidy confirms that graduates self-fund **81.8%** of core HE financing, leaving a static Non-GraT bill of **£3.69 billion (£101 per adult; corridor £93 to £111)**—just £6 per adult per year above broken Plan 5 (£95) and £24 below Plan 2 (£125) **[B, C]**. Paired with IFS June 2026's finding that 59% of degrees yield a net lifetime Exchequer surplus (mean £75,000; median £24,000) and a parallel recommendation to end HM Treasury's £700 million to £840 million Growth and Skills Levy top-slice and reinvest it into Further Education adult classroom restoration (currently 54% below 2010–11), RP-2 avoids the Headcount Fallacy while advancing genuine post-16 parity **[A, B]**.

## 3.5 Years 1 to 9 Living-Away Student Transition Fairness (Hybrid Option T1-B and Option T3)

<span class="para-num">3.19</span> A decisive operational upgrade in `v0.6.0` is resolving horizontal fairness during the 9-year SPTSA construction ramp. Under the decoupled ramp (Table F0A-2 in Section 4), 150,000 active SPTSA beds open in Year 1—leaving **870,000 unplaced living-away students in Year 1**, tapering across 775,000 in Year 2, 667,000 in Year 3, 549,000 in Year 4, and 417,000 in Year 5 to zero in Year 9 (**3.792 million cumulative unplaced student-years**) **[B, C]**. Without a disciplined transition bridge, unplaced students paying commercial private rents face thousands of pounds of higher graduation debt than peers allocated to £127.50 per week National or £172.50 per week London SPTSA flats.

### Why Frozen VOA 2026/27 LHA SAR Fails as a Transition Ceiling

<span class="para-num">3.20</span> Auditing the Valuation Office Agency's (VOA) official 2026/27 Local Housing Allowance (LHA) Shared Accommodation Rates (SAR)—frozen at April 2024 levels derived from September 2023 rents under S.I. 2026/5—exposes an immediate design failure if raw LHA SAR were used as a transition ceiling **[A]**. Because SAR reflects unfurnished, bills-excluded room lets across mixed Broad Rental Market Areas (BRMAs), 2026/27 weekly VOA SAR sits at £78.61 in Birmingham, £79.25 in Greater Liverpool, £80.00 in Leeds, £80.55 in Sheffield, £87.45 in Nottingham, £94.72 in Central Greater Manchester, £117.68 in Bristol, £121.13 in Cambridge, £124.27 in Bath, £129.18 in Outer East London, and £149.59 in Inner South East London **[A]**. Raw VOA SAR sits £3 to £49 per week *below* SPTSA's own £127.50 National and £172.50 London inclusive rents in 10 of 12 major university cities (exceeding SPTSA only in Brighton and Hove at £135.00 and Central London at £190.97) **[A, B]**. Any viable transition mechanism must therefore legislate a dedicated **VOA Student-BRMA 30th-Percentile Bills-Inclusive Benchmark**, calibrated centrally at **£170 per week National** (ex-London) and **£265 per week London** (Low HMO-anchored £155 and £245; High Median £185 and £295) **[B, C]**.

### Why Option T2 Cash Grants and Option T1-A Top-Up Loans Fail Fiscal and Rent-Capture Tests

<span class="para-num">3.21</span> Evaluating alternative transition designs against OBR's October 2026 Economic and Fiscal Outlook headroom—**£15.0 billion** against the Stability Rule (current budget in 2029–30) and **£24.0 billion** against the Investment Rule (`PSNFL` falling in 2029–30)—and live May 2026 tenancy law rules out two superficially attractive options **[A]**:

1. **Rejection of Option T2 (Direct Cash Rent-Equalisation Grant):** Scoring 100% as current transfer expenditure (`D.75` or `D.62`), Option T2 increases PSCBD by **£236.0 million per year per 100,000 unplaced students** (incorporating 3.5% modelled verification overhead), hitting Year 1 PSCBD by **£1.82 billion to £2.05 billion**—consuming 12.1% to 13.7% of the Chancellor's entire £15.0 billion Stability Rule headroom—and totalling £8.95 billion over 9 years (£6.80 billion on a 76% UK-domiciled basis) **[A, B, C]**. Worse, econometric evidence (Gibbons and Manning, 2006; Fack, 2006; Brewer et al., 2019; Resolution Foundation, 2026) indicates that injecting universal earmarked rent cash into spatially captive, 80% to 100% student-occupied HMO and PBSA submarkets risks **33% to 65% private landlord rent capture** (£75.3 million to £143.7 million deadweight leakage per 100,000 students) **[C]**. The Renters' Rights Act 2025 Section 13 mechanism cannot suppress this capture because revised Housing Act 1988 s.14 caps rents strictly at *open-market comparables* (which rise circularly when all students receive cash grants), permits unconstrained inter-tenancy resets every summer under Ground 4A, and completely exempts roughly 450,000 code-accredited commercial PBSA beds under S.I. 2026/327 **[A]**.

2. **Rejection of Option T1-A (Top-Up Loan plus Automatic 100% Annual Write-Off):** Advancing a new cash top-up loan solely to pay private landlords while pre-committing to cancel 100% of that tranche annually violates ESA 2010's substance-over-form rule (MGDD 2022), exposing the scheme to ONS Economic Statistics Classifications Committee (ESCC) look-through reclassification as a `D.75` current grant hitting PSCBD in full **[A]**.

### How Hybrid Option T1-B plus Option T3 Achieves Debt Parity Cleanly

<span class="para-num">3.22</span> To achieve graduate debt parity without injecting inflationary cash into private landlords' hands or breaching the Stability Rule, RP-2 adopts **Hybrid `Option T1-B` plus `Option T3`**:

* **Option T1-B (Sunsetted Ex-Post Plan 5 Principal Equalisation Credit):** Advances zero extra cash during the academic year. After academic-year completion and tenancy verification via the live PRS Database, SLC applies a statutory, sunsetted (Years 1 to 9 only) ex-post principal reduction to the student's existing Plan 5 loan balance equal to $\max(0, \min(\text{Verified Rent}_i, \text{Cap}_{\text{BRMA, 30th}}) - \text{Rent}_{\text{SPTSA}}) \times \text{Eligible Weeks}_i$, capped at £170 per week National and £265 per week London (£2,280 per student per year blended across 44.2 weighted contract weeks, or £228.0 million gross debt relief per 100,000 students) **[B, C]**. Because roughly 45% of Plan 5 borrowers never repay their top slice in full, applying a central **60% marginal present-value factor** (range 55% to 67%) scores `Option T1-B` under ONS partitioned loan accounting as a **`D.99` capital transfer in PSNI (`RAME`) of £136.8 million per year per 100,000 students**—totalling **£5.19 billion** over 9 years on the 100% England-domiciled lead basis (or **£3.94 billion** on a 76% UK all-student SLC-eligible sensitivity memo) **[A, B, C]**. Direct `RDEL` administration stands at just **£3.4 million per 100,000 students** (£0.130 billion over 9 years; 1.5% modelled overhead), alongside minor trailing `D.41` modified interest drag of roughly £3.4 million to £4.1 million per year per 100,000 cohort-years **[B, C]**. Because zero upfront cash enters the rental market and every pound above the 30th-percentile ceiling falls 100% on student cash, estimated landlord rent capture drops to **0% to 5%** **[C]**. Pre-legislative ONS/ESCC confirmation is secured by anchoring `Option T1-B` to a hard statutory 9-year sunset and verifiable SPTSA capital-delivery triggers **[A]**.

* **Option T3 (40,000 Voluntary Turnkey Commercial PBSA Acquisitions):** Exploiting 2026 commercial PBSA repricing—where CBRE's September 2026 Index recorded prime regional capital values falling 11.4% and Unite Group earmarked 15,000 to 20,000 non-core beds across 9 city exits (91% already rated EPC A or B)—SPTSA voluntarily acquires **40,000 operational commercial beds across Years 1 to 3** (15,000 in Year 1, 15,000 in Year 2, 10,000 in Year 3) at **£80,000 per bed all-in** (£72,000 purchase price plus £3,000 SDLT and legal plus £5,000 standardisation and 1:18 laundry fit-out = £3.20 billion CapEx) **[B, C, D]**. These beds immediately shrink the unplaced queue, exert disinflationary pressure on local rents, and serve as the rolling decant buffer for Gateway-2-compliant legacy hall retrofits **[B, C]**.

### Table F0C: Hybrid Option T1-B Transition and ONS S.11001 PIM P.51c Consolidation Build-Up Card

| Transition, Living-Essentials Rails and S.11001 Parameter | Locked Value | Analytical Basis and Statutory Scope |
|---|---:|---|
| Option T1-B Gross Credit per 100k Unplaced Students (£m/yr) | 228.0 | 170 National and 265 London VOA BRMA 30th-pct caps |
| Option T1-B D.99 Capital Transfer per 100k Students (£m/yr) | 136.8 | 0.60 marginal PV factor (range 0.55 to 0.67) |
| Option T1-B RDEL Administration per 100k Students (£m/yr) | 3.4 | 1.5% modelled operational administration |
| Option T1-B 9-Year Cumulative D.99 PSNI (100% England Lead, £bn) | 5.19 | 3.792m unplaced student-years (Years 1 to 9 sunset) |
| Option T1-B 9-Year Cumulative RDEL Admin (100% England Lead, £bn) | 0.130 | Strictly separated from steady-state Layer 3 RAB |
| Memo: UK 76% All-Student Sensitivity 9-Year D.99 PSNI (£bn) | 3.94 | 76% SLC-eligible sensitivity memo (admin £0.099bn) |
| S.11001 PIM P.51c Early Hyperbolic Depreciation (Yrs 10 to 20, £bn/yr) | 1.271 | 0.75x hyperbolic on £84.72bn AN.111 over 50-yr life |
| S.11001 PIM P.51c Steady-State Depreciation (Yr 21+, £bn/yr) | 1.694 | Strictly PSNB-neutral (+P.51c PSCBD, -P.51c PSNI) |
| S.11001 Raw Statistical PSCBD Wedge Early vs Sinking Fund (£bn/yr) | 0.390 | Early P.51c (£1.271bn) minus cash sinking (£0.881bn) |
| S.11001 Raw Statistical PSCBD Wedge Steady-State (£bn/yr) | 0.813 | Steady P.51c (£1.694bn) minus cash sinking (£0.881bn) |
| Consolidated NLF 40 bps HRA Margin at Peak (£bn/yr) | 0.339 | Intra-sector PWLB D.41 eliminated (80 bps memo £0.678bn) |
| Recalibrated Summer Net Margin with Override (£bn/yr) | 0.209 | 27.6% occupancy (183.1k beds); downside no override £0.102bn |
| Total Consolidated Current-Account Cover at 40 bps (£bn/yr) | 1.429 | Sinking (£0.881bn) + 40 bps NLF (£0.339bn) + Summer (£0.210bn) |
| Rail 1 Entry Starter Pack Card (£ per entering student, RDEL) | 350 | Universal preloaded retail card across 450,000 entrants + 1.5% admin |
| Rail 1 Annual England RDEL Outlay incl. Admin (£bn/yr) | 0.160 | Direct £0.158bn + admin £0.002bn (triggers 19.86% UK RDEL Barnett) |
| Option A Commuter Transport Base (£/yr; zero equipment overlap) | 1,080 | Splits legacy £1,685/yr bundle; £605/yr migrated to Rail 2 |
| Rail 2 Optional Study and Essentials ICR Cap (£/yr at 60% take-up) | 1,000 | Universal opt-in on floating 2.45% PES rail (£750/yr comparator in Table 3C) |
| Rail 2 Cohort Gross Lending (£bn/yr, F.4 + D.99 RAME) | 0.660 | Mean increment £1,466/borrower (marginal D.99 RAB £0.295bn; £0 RDEL Barnett) |

*Source: Project DELTA Fiscal Model v0.6.0 (`student_finance.py` and `pbsa_capital.py`).*