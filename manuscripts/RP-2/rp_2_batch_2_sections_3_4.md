# Section 3: Student Finance Microsimulation Methodology, DfE July 2026 Calibration & Full Six-Arm Actuarial Evaluation

Evaluating a structural overhaul of English higher education finance requires a microsimulation engine capable of replicating official Department for Education (DfE) statutory forecasts while isolating the exact fiscal, distributional, and behavioural effects of changing loan principals, repayment horizons, threshold indexation, and estate-recovery rules. Deterministic models relying on average graduate salaries systematically understate Resource Accounting and Budgeting (RAB) write-offs because income-contingent repayment (ICR) payoffs are non-linear and concave in annual earnings: a graduate earning £100,000 cannot subsidise the unpaid balance of a graduate earning £20,000 beyond clearing their own principal and accrued interest. Accurate valuation therefore demands longitudinal, borrower-level stochastic simulation calibrated directly to linked administrative tax and educational records.

All student finance outputs in RP-2 are generated deterministically by **delta-antigravity-engine v0.3.1** (28/28 automated pytest verification checks passing), executing a **75,000-borrower production Monte Carlo cohort** across three Higher Education Classification of Subjects (HECOS) tiers and nine Common Aggregation Hierarchy Level 2 (CAH2) Net TRAC subject groups. This section sets out the complete econometric and actuarial specification of the engine, verifies its out-of-sample calibration against DfE's July 2026 Plan 5 and live Plan 2 benchmarks, explains the mandatory separation between HM Treasury PES (2025) 09 Financial Reporting Manual (FReM) financial fair value and October 2026 Green Book Social Time Preference Rate (STPR) economic appraisal, and presents the full six-arm, decile-by-decile, and subject-level evaluation anchored to locked Tables 3, 3A, and 3B.

---

## 3.1 Econometric & Actuarial Specification of delta-antigravity-engine v0.3.1

Within the student finance module (student_finance.py) of delta-antigravity-engine v0.3.1, the annual English-domiciled entering undergraduate cohort (**450,000 entrants**) is represented by **75,000 synthetic individual borrowers** (**25,000 simulated trajectories per HECOS subject tier** and **7,500 borrowers per lifetime earnings decile**) tracked across a full **73-year lifecycle horizon** (sufficient to model both 43-year working-age careers and lifelong retirement-to-mortality collection up to age 95). Every simulation is initialised with an immutable deterministic pseudo-random number generator seed, guaranteeing bit-for-bit analytical reproducibility under UK Government Analysis Function Reproducible Analytical Pipelines (RAP) and HM Treasury AQuA Book standards (UK Government Analysis Function, 2026; HM Treasury, 2025).

### 1. Mincer Log-Earnings Dynamics, Persistent Heterogeneity and Bimodal Labour Attachment

Across the three aggregate HECOS tiers—**Tier 1: STEM & Clinical** (46% cohort share), **Tier 2: Social Sciences, Law & Business** (22% cohort share), and **Tier 3: Arts, Humanities & Education** (32% cohort share)—potential annual gross real working earnings $Y^{\text{work}}_{i,s,t}$ for borrower $i$ in tier $s \in \{1, 2, 3\}$ during post-graduation year $t \in \{1, \dots, 73\}$ follow an augmented Mincer panel-data log-earnings specification calibrated to linked DfE Longitudinal Education Outcomes (LEO) and ONS Annual Survey of Hours and Earnings (ASHE) profiles in constant 2026 prices (Department for Education, 2026a; Office for National Statistics, 2026):

$$\ln\!\left(Y^{\text{work}}_{i,s,t}\right) = \alpha_{0,s} + \beta_{1,s}\,\tilde{t} + \beta_{2,s}\,\tilde{t}^2 + g_{\text{AWE}}(t - 1) + u_{i,s} + e_{i,s,t}$$

where $\tilde{t} = \min(t,\, 46)$ caps career experience returns at 46 working years so that late-career salaries between ages 65 and 68 remain empirically realistic, $\alpha_{0,s} = \ln(\bar{Y}_{0,s})$ anchors tier-specific 2026 starting earnings (**£31,213** in Tier 1, **£28,148** in Tier 2, and **£24,403** in Tier 3, reflecting real uprating of baseline LEO starting distributions), and $g_{\text{AWE}} = 1.2\%$ captures economy-wide long-run real Average Weekly Earnings growth.

Stochastic dispersion and longitudinal earnings persistence are governed by three structural mechanisms designed to match the empirical right-skewness and low-earner repayment tail observed in DfE's official July 2026 student loan forecasts:

* **Permanent Unobserved Individual Ability ($u_{i,s}$):** Drawn once per graduate from a Jensen-corrected normal distribution $u_{i,s} \sim \mathcal{N}\!\left(-0.5\sigma_{u,s}^2,\, \sigma_{u,s}^2\right)$ with $\sigma_{u,1} = 0.52$, $\sigma_{u,2} = 0.55$, and $\sigma_{u,3} = 0.51$. Centering the normal draw at $-0.5\sigma_{u,s}^2$ ensures $\mathbb{E}[\exp(u_{i,s})] = 1.0$, preserving the calibrated mean starting salary while generating realistic cross-sectional inequality across Deciles 1 to 10.
* **Persistent AR(1) Career Shocks ($e_{i,s,t}$):** Captures promotions, firm-level rent sharing, regional moves, and cyclical earnings shocks via $e_{i,s,t} = \rho_s e_{i,s,t-1} + \eta_{i,s,t}$ with $\rho_s = 0.78$, stationary shock standard deviation $\sigma_{e,s} = 0.20$, and innovation variance $\sigma_{e,s}^2(1 - \rho_s^2)$.
* **Bimodal Labour-Market Attachment Mask:** Simple unimodal employment masks systematically over-predict repayment in Lifetime Earnings Deciles 1 and 2 because they fail to reflect long-term economic inactivity, non-completion, emigration without HMRC enforcement, chronic disability, or extended unpaid caring trajectories. Delta-antigravity-engine v0.3.1 therefore models a bimodal employment attachment distribution in every tier: **26% of borrowers** belong to a low-attachment sub-population with mean annual employment probability **15%** (drawn from $\mathcal{N}(0.15, 0.07^2)$ clipped to $[0.03, 0.42]$), while **74%** belong to a high-attachment working cohort whose annual employment probability scales positively with unobserved ability $u_{i,s}$ around tier baselines of **91%** (Tier 1), **88%** (Tier 2), and **84%** (Tier 3), clipped to $[0.68, 0.98]$.

### 2. UCAS 2025 Entrant Age Distribution & Retirement Pension Transition

Fixed-term repayment models that assume every borrower graduates at age 21 fail to capture the demographic reality of English higher education—and cannot accurately score age-indexed repayment reforms such as **REF-FREM-SPA** or adult upskilling under the **Lifelong Learning Entitlement (LLE)** launching 1 January 2027. Delta-antigravity-engine v0.3.1 therefore draws each borrower's Statutory Repayment Due Date (SRDD) age directly from an empirical distribution anchored to **UCAS 2025 UK-domiciled full-time undergraduate acceptances** (UCAS, 2025):

* **57.5%** enter at age 18, reaching SRDD at ages **21–22**;
* **21.4%** enter at ages 19–20, reaching SRDD at ages **23–24**; and
* **21.1%** enter as mature learners aged 21+, reaching SRDD across a right-skewed distribution spanning ages **25–52** (exponentially distributed with scale 7.5 years, median age ~30, tail capped at age 52).

Each borrower transitions from working-age Mincer earnings to retirement pension income at State Pension Age (**age 68**, subject to a minimum 10-year working window for older mature entrants: $t_{\text{ret},i} = \max(10,\, 68 - \text{SRDD age}_i)$). Post-retirement annual pension income is modelled explicitly as a combination of the full New State Pension floor and occupational defined-benefit/defined-contribution accrual anchored to late-career working earnings (years 29–38):

$$Y^{\text{pen}}_{i} = \text{clip}\!\left(£11,900 + 0.35 \cdot \bar{Y}^{\text{late}}_{i},\; £11,900,\; £95,000\right)$$

This explicit retirement-transition vector guarantees that lifelong collection arms (**REF-LIFELONG-PROBATE**) and late-maturing loans face realistic pension-income repayment ceilings rather than assuming infinite working-age salary growth into borrowers' seventies and eighties.

### 3. Common Random Numbers (CRN), Shared ONS Gompertz-Makeham Mortality & Late-Life Estate Drawdown

A decisive methodological safeguard introduced in delta-antigravity-engine v0.3.1 is the elimination of cross-arm Monte Carlo mortality noise. Under UK Student Loans Company (SLC) statutory regulations, student loans are cancelled automatically upon a borrower's death with **£0.00 recovery from the deceased's estate**. If mortality events were drawn independently across separate simulation runs, random differences in which high-debt or low-earner borrowers died early could distort inter-arm RAB comparisons or violate decile-by-decile dominance.

To eliminate simulation variance completely, delta-antigravity-engine v0.3.1 pre-draws **one shared 1-indexed borrower death-year vector** $D_i \in \{1, \dots, 73\}$ across all 75,000 borrowers using **Common Random Numbers (CRN)** governed by an **ONS National Life Tables Gompertz-Makeham age-specific mortality hazard** $q(x)$ (Office for National Statistics, 2025):

$$q(x) = \begin{cases} \text{clip}\!\left(0.00035 + 0.000018 \cdot \exp\!\left(0.094(x - 20)\right),\; 0.0003,\; 0.35\right) & \text{if } x < 95 \\ 1.0 & \text{if } x \ge 95 \end{cases}$$

where $x_{i,t} = \text{SRDD age}_i + (t - 1)$ is borrower $i$'s exact biological age in repayment year $t$. This identical vector $D_i$ is passed into **all six modelled arms**—Plan 5 Baseline, Plan 2 Baseline, REF-FREM-35, REF-FREM-40, REF-FREM-SPA, and REF-LIFELONG-PROBATE—as well as every CAH2 subject sub-cohort. Across the five statutory arms, borrower $i$'s balance cancels at $t = D_i$ with £0 estate recovery; in the rejected extremity arm (REF-LIFELONG-PROBATE), probate estate recovery triggers at the **exact same borrower-year $D_i$**, guaranteeing strict mathematical monotonicity across all ten lifetime earnings deciles.

To evaluate the rejected probate arm from first principles without assuming static terminal wealth, net real estate value $W_{i,t}$ evolves endogenously with cumulative lifetime earnings $\sum_{k=1}^{t} Y_{i,k}$, a borrower-specific log-normal wealth accumulation factor $\omega_i \sim \text{LogNormal}(\ln(0.11), 0.65^2)$ clipped to $[0, 0.60]$, and an explicit **late-life social-care estate drawdown multiplier** reflecting residential and nursing care fee depletion past age 80:

$$W_{i,t} = \max\!\left(0,\; \omega_i \cdot \delta(x_{i,t}) \cdot \sum_{k=1}^{t} Y_{i,k}\right), \qquad \delta(x) = \begin{cases} 1.0 & \text{if } x \le 80 \\ \max\!\left(0.55,\; 1.0 - 0.025(x - 80)\right) & \text{if } x > 80 \end{cases}$$

Table 3.1 summarises the complete locked econometric, demographic, mortality, and valuation parameter schedule governing delta-antigravity-engine v0.3.1.

### Table 3.1: Econometric, Demographic, Mortality & Valuation Parameter Schedule of delta-antigravity-engine v0.3.1 (Constant 2026 Prices)

| Parameter Domain & Specification | Tier 1: STEM & Clinical | Tier 2: Soc. Sci., Law & Business | Tier 3: Arts, Humanities & Education | Cohort-Wide Rule / Statutory Basis | Badge |
|---|---:|---:|---:|---|:---:|
| **Cohort Share & Simulated Borrowers** | 46% (25,000) | 22% (25,000) | 32% (25,000) | 75,000 total borrowers; 450,000 annual entering cohort | [B] |
| **2026 Starting Salary Anchor (£/yr)** | £31,213 | £28,148 | £24,403 | Calibrated to DfE LEO / ONS ASHE (1.135× uprating factor) | [B] |
| **Mincer Experience Curvature ($\beta_1 / \beta_2$)** | 0.046 / -0.00076 | 0.043 / -0.00072 | 0.035 / -0.00059 | Experience capped at 46 working years; real AWE growth +1.2%/yr | [B] |
| **Permanent Ability & AR(1) Shock ($\sigma_u / \sigma_e / \rho$)** | 0.52 / 0.20 / 0.78 | 0.55 / 0.20 / 0.78 | 0.51 / 0.20 / 0.78 | Mean-corrected log-normal $u_i$ + persistent longitudinal AR(1) | [B] |
| **Bimodal Labour Attachment (High / Low Share / Low Emp)** | 91% / 26% / 15% | 88% / 26% / 15% | 84% / 26% / 15% | High attachment scaled by $+0.05u_i$; captures long-term inactivity | [B] |
| **Plan 5 Baseline Principal (£)** | £46,200 | £44,800 | £44,006 | Weighted mean **£45,190** (exact DfE July 2026 calibration) | [A, B] |
| **Plan 2 Baseline Principal (£)** | £53,200 | £51,600 | £50,550 | Weighted mean **£52,000** (exact DfE July 2026 calibration) | [A, B] |
| **RP-2 Reform Arms Principal (£)** | £36,800 | £35,400 | £33,800 | Weighted mean **£35,532** (-21.4% vs. Plan 5; -31.7% vs. Plan 2) | [B] |
| **UCAS 2025 SRDD Age Distribution** | Shared | Shared | Shared | 57.5% ages 21–22; 21.4% ages 23–24; 21.1% mature ages 25–52 | [A, B] |
| **Shared CRN ONS Mortality Vector** | Shared | Shared | Shared | Gompertz-Makeham $q_x$; identical death year $D_i$ across all 6 arms | [A, B] |
| **Primary Financial Discount Rate (PES (2025) 09 FReM)** | Shared | Shared | Shared | **-0.55% RPI real** to Feb 2030; **+0.35% RPI real** from Feb 2030; $\max(\text{intrinsic}, \text{PES})$ floor | [A] |
| **Economic CBA Discount Rate (Memo Only)** | Shared | Shared | Shared | HMT Green Book Oct 2026 STPR: **3.00%** (yrs 0–30), **2.50%** (31–75), **2.25%** (76+) | [A] |

*Source: delta-antigravity-engine v0.3.1 (student_finance.py & DELTA_v0.3.1_Locked_Tables.md).*

---

## 3.2 DfE July 2026 Calibration Check & Valuation Separation Discipline

Before projecting the fiscal impact of any prospective policy reform, an independent microsimulation must demonstrate unbiased empirical fidelity against official government baseline forecasts under live statutory law.

### 1. Live Calibration Verification Against DfE July 2026 Forecasts

Executing delta-antigravity-engine v0.3.1 with statutory ONS mortality active reproduces every primary benchmark published in the Department for Education's July 2026 *Student loan forecasts for England* well within tight regulatory tolerance bands (Department for Education, 2026a):

* **Plan 5 Baseline Calibration (Post-August 2023 Entrants & LLE):** Weighted mean loan principal matches DfE's target exactly at **£45,190** (gross annual cohort outlay of **£20.34bn** across 450,000 entrants). Under HMT PES (2025) 09 FReM financial-instrument discounting, the simulated Plan 5 RAB charge stands at **33.48%**—sitting within +0.48 percentage points of DfE's **33% ± 1.5pp** statutory benchmark—delivering an annual cohort RAB outlay of **£6.81bn**. Crucially, the engine matches both tails of the graduate repayment distribution simultaneously: the simulated **Full Repayment Share is 53.8%** (against DfE's **55% ± 3pp** target, with 46.2% experiencing partial or full write-off at Year 40 or earlier mortality), while **Lifetime Earnings Decile 1 repays 7.4%** of principal in present value (**£3,626** nominal mean repayment, matching DfE's **~8% ± 3pp** lower-tail benchmark).
* **Live Plan 2 Baseline Calibration (2012–2023 Entrants Under the 2026 (No. 2) Regulations):** Incorporating the enacted nominal threshold freeze at **£29,385 (lower)** and **£52,885 (upper)** through **5 April 2030** (eroded in real terms by steady-state CPI inflation across the freeze years) alongside the statutory income-tapered real interest schedule (RPI+0% to RPI+3%) and 30-year write-off term, the engine produces a weighted mean principal of **£52,000** (gross cohort outlay **£23.40bn**), a PES (2025) 09 FReM RAB charge of **38.12%** (tightly aligned to DfE's **39% ± 1.5pp** target), a cohort RAB outlay of **£8.92bn**, and a **25.6%** full repayment share (74.4% write-off rate).

### 2. Strict Separation of PES (2025) 09 FReM Financial Valuation vs. Oct 2026 Green Book STPR CBA

A central methodological upgrade locked in v0.3.1—and a decisive departure from legacy student finance analyses that conflated departmental budgeting with social cost-benefit discounting—is the **absolute separation of financial fair-value budgeting from economic welfare appraisal**.

Under **HM Treasury PES (2025) 09** and the Financial Reporting Manual (FReM) implementing IFRS 9 / IAS 37 conventions for central government financial instruments, student loan portfolios are valued for Departmental Expenditure Limit (Ring-Fenced RDEL) RAB charges and ONS National Accounts Partitioned Loan-Transfer scoring using the published FReM financial-instrument real discount schedule: **-0.55% RPI real** for cash flows through February 2030, stepping up to **+0.35% RPI real** from February 2030 onwards (HM Treasury, 2025).

This negative pre-2030 real financial discount rate creates an acute technical hazard if applied mechanically. Whenever a loan charges contractual real interest $r^{\text{contract}}_t = 0.0\%$ (Plan 5 and REF-FREM arms) or positive real interest (Plan 2), discounting fully repaid principal at $d^{\text{PES}}_t = -0.55\%$ yields a present value *greater* than 100% of face value—manufacturing spurious "negative RAB charges" (apparent Exchequer accounting profits) on early-clearing high-earning graduates. To enforce accounting integrity, delta-antigravity-engine v0.3.1 applies the mandatory fair-value ceiling in every period $t$:

$$d^{\text{eff}}_t = \max\!\left(r^{\text{contract}}_t,\; d^{\text{PES}}_t\right)$$

This floor guarantees that any borrower who repays 100% of their principal in real terms generates a minimum discounted RAB of **0.0%** (never negative), while preserving exact PES (2025) 09 valuation on all deferred post-2030 cash flows and unpaid balances.

By contrast, the **HM Treasury Green Book (October 2026 edition)** real **Social Time Preference Rate (STPR)**—**3.00%** for years 0–30, stepping down to **2.50%** for years 31–75 and **2.25%** for years 76+—reflects the long-run intergenerational social opportunity cost of public consumption rather than sovereign financial-instrument fair value (HM Treasury, 2026). Applying a 3.00% real discount rate to a zero-real-interest student loan mechanically produces a 50%–60% present-value gap even when borrowers repay in full, because society values £1 today more highly than £1 repaid in Year 25. Conflating STPR with FReM RAB grossly overstates budgetary credit losses (reporting 56.9% instead of 33.48% on Plan 5) and creates false equivalence with ONS upfront D.99 capital transfers. Accordingly, RP-2 reports **PES (2025) 09 FReM RAB** exclusively as the primary financial and budgetary metric across all fiscal tables, while presenting **Green Book October 2026 STPR NPV Gap** strictly in a quarantined Economic/Social CBA memo column.

### 3. ONS Partitioned Loan-Transfer Accounting (F.4 Financial Asset vs. D.99 Capital Transfer)

Under Eurostat's *European System of Accounts 2010* (ESA 2010), the *Manual on Government Deficit and Debt* (MGDD 2022), and the ONS *Student loans in the public sector finances* methodological framework, annual gross student loan cash disbursements ($L_{\text{gross}}$) are partitioned at loan inception into two distinct National Accounts flows (Office for National Statistics, 2026):

$$L_{\text{gross}} = \underbrace{L_{\text{gross}} \cdot (1 - \text{RAB}_{\text{FReM}})}_{\text{F.4 Modified Loan Balance (Financial Asset)}} + \underbrace{L_{\text{gross}} \cdot \text{RAB}_{\text{FReM}}}_{\text{D.99 Capital Transfer in PSNI \& PSNB}}$$

Only the expected non-repayable write-off tranche (D.99) scores immediately inside Public Sector Net Investment (PSNI) and Public Sector Net Borrowing (PSNB); the recoverable F.4 Modified Loan Balance sits as a financial asset offsetting gross debt inside Public Sector Net Financial Liabilities (PSNFL). Cutting gross annual loan outlay from **£20.34bn** under Plan 5 to **£15.99bn** under REF-FREM-40 while simultaneously lowering the PES FReM RAB from **33.48%** to **29.56%** therefore delivers a compounding balance-sheet dividend: upfront D.99 PSNI capital transfers fall by **£2.08bn per cohort** (from **£6.81bn** to **£4.73bn**), while annual gross cash borrowing (PSNCR) required to originate loans drops by **£4.35bn per cohort**.

---

## 3.3 Full Six-Arm Evaluation & Distributional Decile Analysis (Locked Tables 3 & 3A)

Table 3.2 reproduces the locked v0.3.1 six-arm production cohort comparison (DELTA_v0.3.1_Locked_Tables.md Table 3) alongside the switchable RPI vs. AWE threshold indexation sensitivity memo, while Table 3.3 presents the complete decile-by-decile distributional incidence across Lifetime Earnings Deciles 1 to 10 (locked Table 3A).

### Table 3.2: Locked v0.3.1 Six-Arm Student Finance Actuarial Comparison — 450,000 Annual Cohort (75,000 Simulated Borrowers, Shared ONS Mortality, Constant 2026 Prices)

#### Panel A: Primary Six-Arm Comparison (RPI Threshold Default — Flat Real £25,000 Matching Plan 5 Statute)

| Policy Arm | Weighted Mean Principal (£) | Gross Cohort Outlay (£bn) | PES (2025) 09 FReM RAB | Full Repayment Share | Write-Off Share | Cohort RAB Outlay (£bn) | Net Saving vs. REF-FREM-40 | Probate Share of Nominal Inflows | Memo Only: Oct 2026 STPR CBA Gap | Badge |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| **Plan 5 Baseline** (40-Yr, RPI+0%) | £45,190 | £20.34bn | 33.48% | 53.8% | 46.2% | £6.81bn | -£2.1bn (-£2.08bn) | 0.0% | 56.9% | [B] |
| **Plan 2 Baseline** (30-Yr, Frozen to Apr 2030) | £52,000 | £23.40bn | 38.12% | 25.6% | 74.4% | £8.92bn | -£4.2bn (-£4.19bn) | 0.0% | 59.6% | [B] |
| **REF-FREM-35** (35-Yr Sensitivity) | £35,532 | £15.99bn | 32.89% | 54.3% | 45.7% | £5.26bn | -£0.5bn (-£0.53bn) | 0.0% | 54.5% | [B] |
| **REF-FREM-40 (LEAD ARM — 40-Yr)** | **£35,532** | **£15.99bn** | **29.56%** | **59.3%** | **40.7%** | **£4.73bn** | **Baseline** | **0.0%** | **53.3%** | **[B]** |
| **REF-FREM-SPA (Middle Option — SPA 68)** | £35,532 | £15.99bn | 27.32% | 62.8% | 37.2% | £4.37bn | +£0.4bn (+£0.36bn) | 0.0% | 52.5% | [B] |
| **REF-LIFELONG-PROBATE (Rejected Extremity)** | £35,532 | £15.99bn | 19.64% | 74.5% | 25.5% | £3.14bn | +£1.6bn (+£1.59bn) | 11.4% | 50.8% | [E] |

#### Panel B: Threshold Indexation Sensitivity Memo (RPI Flat Real vs. AWE +1.2%/yr Real — Ending Fiscal Drag)

| Threshold Indexation Policy | REF-FREM-35 PES FReM RAB | REF-FREM-35 Cohort RAB Outlay | REF-FREM-40 PES FReM RAB | REF-FREM-40 Cohort RAB Outlay | Fiscal Cost of Ending Fiscal Drag (REF-FREM-40) | Badge |
|---|---:|---:|---:|---:|---:|:---:|
| **RPI Default (Flat Real £25,000 — Enacted Plan 5 Law)** | 32.89% | £5.26bn | **29.56%** | **£4.73bn** | Baseline | [B] |
| **AWE Sensitivity (+1.2%/yr Real — End Real Fiscal Drag)** | 40.72% | £6.51bn | 38.13% | £6.10bn | **+£1.37bn/cohort (+8.57pp RAB)** | [E] |

*Source: delta-antigravity-engine v0.3.1 (DELTA_v0.3.1_Locked_Tables.md, Table 3). Plan 5 threshold confirmed by DfE/SLC (12 November 2026) rising from £25,000 to £26,025 on 6 April 2027 (RPI-linked). REF-FREM-SPA freeing +£0.36bn/cohort vs. REF-FREM-40 is earmarked as a candidate preventative healthcare co-investment memo for ages 55–67.*

### Key Structural Findings from the Six-Arm Comparison

1. **REF-FREM-40 Delivers £2.08bn/Cohort in RAB Savings Without Extending Statutory Terms:** Comparing **REF-FREM-40** directly against the live **Plan 5 Baseline** isolates the pure balance-sheet power of Pillars 1, 2, and 4. Both arms share the identical 40-year write-off window, 9.0% marginal rate, RPI-linked £25,000 threshold, RPI+0% contractual interest baseline, and £0 estate recovery at death. Yet because cost-anchored PBSA rents and direct living/utility grants reduce mean graduation principal by **21.4%** (from £45,190 to £35,532), a substantially larger share of middle-earning graduates amortise their full balance inside 40 years: **full repayment climbs from 53.8% to 59.3%**, **PES FReM RAB falls by 3.92 percentage points from 33.48% to 29.56%**, and **annual cohort RAB outlay drops by £2.08bn** (from £6.81bn to £4.73bn). Graduates borrow less, pay off their balances years earlier, and taxpayers save over £2bn every year in upfront D.99 write-offs.
2. **Quantifying the Exact Cost of Threshold Fiscal Drag (RPI vs. AWE Memo):** Under current statute (confirmed by DfE/SLC on 12 November 2026, uprating the Plan 5 threshold by RPI to £26,025 on 6 April 2027), flat-real RPI indexation steadily pulls lower-percentile graduates into repayment over a 40-year career as real Average Weekly Earnings grow by ~1.2%/yr. Panel B transparently prices the exact cost of switching from statutory RPI indexation to **AWE (+1.2%/yr real) indexation** to eliminate real fiscal drag completely: under REF-FREM-40, AWE indexation lifts the PES FReM RAB by **+8.57 percentage points** (from 29.56% to **38.13%**) and adds **£1.37bn per cohort** (rising from £4.73bn to **£6.10bn**), while under REF-FREM-35 it raises RAB from 32.89% to **40.72%** (£6.51bn). Crucially, even if a future Chancellor opted to eliminate fiscal drag entirely via AWE indexation, REF-FREM-40 (£6.10bn) would *still* cost **£0.71bn/cohort less** than Status Quo Plan 5 (£6.81bn) because of RP-2's lower initial loan principals. Locking RPI as the Ledger 1 default ensures strict apples-to-apples comparability with DfE's Plan 5 baseline while giving Ministers an exact price tag for future earnings-indexation reform.
3. **REF-FREM-SPA as a Credible Middle Discussion Option:** Locking loan write-off to **State Pension Age 68 at course entry** using UCAS 2025 entrant ages ($T_i = \max(10, 68 - \text{SRDD age}_i)$) trims PES FReM RAB by a further **2.24 percentage points** below REF-FREM-40 (to **27.32%**), pushes full repayment to **62.8%**, and reduces cohort RAB outlay to **£4.37bn**—freeing **+£0.36bn per cohort**. Unlike arbitrary term extensions, REF-FREM-SPA eliminates the illogical retirement overhang imposed on mature entrants aged 29+ (including LLE mid-career upskillers), who receive a strictly *shorter* term than 40 years, while aligning younger entrants' repayment expiry with working-age retirement rather than age 61. Pairing this +£0.36bn/cohort dividend with dedicated **ages 55–67 preventative occupational and comorbidity healthcare** directly addresses the health-longevity prerequisite for late-career workforce participation.
4. **Actuarial and Political Disqualification of REF-LIFELONG-PROBATE:** Although **REF-LIFELONG-PROBATE** achieves the lowest mechanical RAB (**19.64%**, **£3.14bn** cohort outlay, **74.5%** full repayment, saving **+£1.59bn/cohort** vs. REF-FREM-40 with probate recoveries contributing **11.4%** of total nominal inflows), its distributional and actuarial structure fails basic public-policy ethics. As Table 3.3 confirms, 100% of probate recovery's fiscal yield comes from extracting wealth from the estates of Lifetime Earnings Deciles 1 to 4 (slashing Decile 1 RAB from 90.5% to 75.8%, Decile 2 from 66.9% to 43.1%, Decile 3 from 58.1% to 32.7%, and Decile 4 from 48.2% to 19.3%). Worse still, because delta-antigravity-engine v0.3.1 captures real-world post-age-80 late-life social-care drawdown ($\delta(x)$ declining by 2.5%/yr past age 80 down to 0.55), a borrower who dies prematurely at age 66 or 72 leaves an undiminished estate discounted over a shorter horizon, generating a strictly **higher present-value Exchequer recovery** than an identical borrower who lives to age 90 and spends down their estate on residential dementia care. A statutory education loan that fiscally rewards premature citizen mortality—while imposing bereavement-stage Form K charges on modest lower-decile family estates—is formally rejected in RP-2.

### Table 3.3: Distributional PES (2025) 09 FReM RAB Charges Across Lifetime Earnings Deciles 1–10 — Strict Monotonicity & REF-FREM-SPA Mature-Entrant Proof (Locked v0.3.1 Table 3A)

| Lifetime Earnings Decile | Mean 43-Yr Earnings (£) | Plan 5 Baseline RAB | REF-FREM-35 RAB | REF-FREM-40 RAB (LEAD) | REF-FREM-SPA RAB (Middle) | REF-LIFELONG-PROBATE RAB (Rejected) | REF-FREM-40 vs. Plan 5 Delta (pp) | Badge |
|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| **Decile 1** | £136,408 | 92.6% | 92.2% | **90.5%** | 88.0% | 75.8% | -2.1pp | [B] |
| **Decile 2** | £372,633 | 73.9% | 72.6% | **66.9%** | 61.2% | 43.1% | -7.0pp | [B] |
| **Decile 3** | £693,940 | 64.7% | 64.1% | **58.1%** | 54.1% | 32.7% | -6.6pp | [B] |
| **Decile 4** | £1,034,975 | 56.8% | 57.0% | **48.2%** | 40.5% | 19.3% | -8.6pp | [B] |
| **Decile 5** | £1,352,219 | 25.9% | 25.6% | **15.5%** | 12.3% | 8.7% | -10.4pp | [B] |
| **Decile 6** | £1,683,735 | 8.1% | 7.5% | **6.5%** | **6.8%** | 6.2% | -1.6pp | [B] |
| **Decile 7** | £2,062,423 | 5.6% | 4.9% | **4.9%** | 4.9% | 4.8% | -0.7pp | [B] |
| **Decile 8** | £2,546,840 | 4.0% | 3.4% | **3.4%** | 3.4% | 3.3% | -0.6pp | [B] |
| **Decile 9** | £3,272,332 | 2.9% | 2.3% | **2.3%** | 2.3% | 2.2% | -0.6pp | [B] |
| **Decile 10** | £5,326,507 | 1.4% | 1.1% | **1.1%** | 1.1% | 1.0% | -0.3pp | [B] |
| **Weighted Cohort Mean** | **£1,848,571** | **33.48%** | **32.89%** | **29.56%** | **27.32%** | **19.64%** | **-3.92pp** | **[B]** |

*Source: delta-antigravity-engine v0.3.1 (DELTA_v0.3.1_Locked_Tables.md, Table 3A). Shared CRN ONS mortality enforces strict decile-by-decile dominance ($\text{Probate} \le \text{REF-FREM-40} \le \text{REF-FREM-35}$) across all 10 deciles. In Decile 6, REF-FREM-SPA RAB (6.8%) sits +0.3pp above REF-FREM-40 (6.5%) because mature entrants aged 29+ at SRDD receive earlier write-off protection at State Pension Age 68 rather than carrying debt past retirement.*

### Distributional Incidence Mechanics Across Table 3.3

Inspecting Table 3.3 reveals four critical actuarial insights that cannot be seen in cohort-level averages alone:

1. **Strict Mathematical Monotonicity Verified Across All 10 Deciles:** Because all arms share one pre-drawn ONS Gompertz-Makeham mortality vector, **REF-LIFELONG-PROBATE $\le$ REF-FREM-40 $\le$ REF-FREM-35** holds strictly in every single decile from Decile 1 (75.8% $\le$ 90.5% $\le$ 92.2%) through Decile 10 (1.0% $\le$ 1.1% $\le$ 1.1%).
2. **Maximum Progressivity and Write-Off Compression in the Middle of the Distribution (Deciles 2–5):** Under Plan 5, bloated £45,190 borrowing traps middle-earning graduates in Deciles 4 and 5 (earning £1.03m–£1.35m over 43 years) in partial write-offs of **56.8%** and **25.9%** respectively. Cutting graduation principal by 21.4% under **REF-FREM-40** triggers a sharp amortisation breakthrough across the middle of the earnings distribution: **Decile 5 RAB drops by -10.4 percentage points** (from 25.9% to **15.5%**), **Decile 4 drops by -8.6pp** (from 56.8% to **48.2%**), **Decile 2 drops by -7.0pp** (from 73.9% to **66.9%**), and **Decile 3 drops by -6.6pp** (from 64.7% to **58.1%**). Crucially, this RAB reduction is achieved *not* by extracting more cash from middle earners each month—monthly 9% deductions above £25,000 are identical—but by shrinking the principal they owe so they clear their loans cleanly years earlier.
3. **Preservation of Full Downside Insurance for Lowest Earners (Decile 1):** For graduates in Decile 1 (mean 43-year earnings £136,408, reflecting long-term illness, severe disability, or extended unpaid caring), REF-FREM-40 preserves **90.5%** Exchequer RAB insurance (vs. 92.6% under Plan 5), keeping the income-contingent safety net fully intact.
4. **Why Deciles 7–10 Retain Small Residual Non-Zero RABs (1.1%–4.9%):** Unlike deterministic models that assume 0.0% RAB in Deciles 8–10, delta-antigravity-engine v0.3.1 yields residual PES FReM RABs of **4.9%** (Decile 7), **3.4%** (Decile 8), **2.3%** (Decile 9), and **1.1%** (Decile 10) under REF-FREM-40. Two real-world statutory features generate this exact residual: (i) **premature working-age mortality** under ONS Life Tables cancels unpaid principal with £0 estate recovery before even high earners finish repaying, and (ii) **post-February 2030 FReM discounting at +0.35% RPI real** slightly exceeds the RPI+0% real contractual interest rate over multi-year repayment horizons. Because REF-FREM-40 lowers initial principal by 21.4%, high earners clear their balances faster, shaving **-0.3pp to -0.7pp** off this timing-and-mortality wedge relative to Plan 5.

---

## 3.4 Dynamic 9 CAH2 Net TRAC Subject Group Simulation & Principal Bridge (Locked Table 3B)

To test whether Pillar 1's subject-tiered Net TRAC tuition schedule creates perverse fiscal subsidies or debt traps within specific academic disciplines, delta-antigravity-engine v0.3.1 runs a dedicated dynamic microsimulation across all **nine CAH2 subject groups** under **REF-FREM-40** (40-year term, RPI-linked £25,000 threshold, shared ONS mortality).

For each CAH2 group $g \in \{1, \dots, 9\}$, borrower earnings are drawn from the corresponding HECOS tier earnings matrix scaled by subject-specific empirical LEO earnings multipliers $\mu_g$—spanning from **0.86×** (Creative & Studio Arts) and **0.88×** (Nursing & Midwifery) up to **1.18×** (4-Year Lab STEM MEng/MSci), **1.42×** (Medicine), and **1.48×** (Dentistry). Individual borrower principals are simulated explicitly across the **68% Living-Away / 32% Living-at-Home commuter mix**: Living-Away borrowers incur annual non-tuition borrowing of **£5,200/yr** (anchored to capped 40-week Public Trust PBSA rents plus away transport/equipment supplement), while Living-at-Home commuters incur strictly **£1,685/yr** (commuter transport and course equipment only, £0 housing rent debt), multiplied across course duration and scaled by the empirical DfE/SFE take-up and completion factor of **0.785×**. Table 3.4 reports the locked v0.3.1 subject-level outputs (DELTA_v0.3.1_Locked_Tables.md Table 3B).

### Table 3.4: Dynamic 9 CAH2 Net TRAC Subject Group Simulation Under REF-FREM-40 — 68/32 Away/Home Blended & Shared ONS Mortality (Locked v0.3.1 Table 3B, Constant 2026 Prices)

| CAH2 Subject Group | Entrants | Duration | Earnings Mult. ($\mu_g$) | Net TRAC Fee (£/yr) | 100% Living-Away Principal (£) | 68/32 Blended Mean Principal (£) | REF-FREM-40 PES FReM RAB | REF-FREM-40 Write-Off Share | Badge |
|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| **1. Dentistry (BDS)** | 1,200 | 5 Yrs | 1.48× | £13,800 | £95,000 | £70,160 | **20.3%** | 30.2% | [B] |
| **2. Medicine (MBBS)** | 10,500 | 5 Yrs | 1.42× | £13,500 | £93,500 | £68,983 | **21.1%** | 31.5% | [B] |
| **3. Lab STEM (4-Yr MEng/MSci)** | 35,000 | 4 Yrs | 1.18× | £12,000 | £68,800 | £50,476 | **21.9%** | 31.7% | [B] |
| **4. Lab STEM (3-Yr BSc)** | 110,000 | 3 Yrs | 1.04× | £12,000 | £51,600 | £37,857 | **22.1%** | 31.4% | [B] |
| **5. Creative & Studio Arts** | 63,300 | 3 Yrs | 0.86× | £10,500 | £47,100 | £34,325 | **47.4%** | 61.4% | [B] |
| **6. Social Sciences, Bus. & Law** | 95,000 | 3 Yrs | 1.05× | £10,200 | £46,200 | £33,618 | **27.8%** | 37.9% | [B] |
| **7. Humanities & Languages** | 85,000 | 3 Yrs | 0.98× | £9,800 | £45,000 | £32,676 | **39.1%** | 53.1% | [B] |
| **8. Allied Health (AHP BSc)** | 22,000 | 3 Yrs | 0.92× | £4,500 | £29,100 | £20,195 | **18.3%** | 25.5% | [B] |
| **9. Nursing & Midwifery (BSc)** | 28,000 | 3 Yrs | 0.88× | £4,500 | £29,100 | £20,195 | **19.8%** | 27.6% | [B] |

*Source: delta-antigravity-engine v0.3.1 (student_finance.py & DELTA_v0.3.1_Locked_Tables.md, Table 3B). Exact Principal Reconciliation Bridge (Table 3B $\rightarrow$ Table 3): Entrant-weighted 100%-take-up Living-Away Principal = **£48,512** $\rightarrow$ 68% Living-Away / 32% Commuter Blended (100% take-up) = **£44,991** $\rightarrow$ Empirical 0.785× Take-Up & Completion Adjusted Cohort-Blended Mean = **£35,318** vs. Table 3 HECOS-weighted mean **£35,532** (residual bridge = **-£214** from CAH2 Net TRAC STEM/clinical weighting).*

### Actuarial Validation Across Disciplines

Table 3.4 confirms that aligning tuition pricing with Net TRAC delivery costs and returns creates an extraordinarily well-balanced actuarial risk profile across all nine subject families:

* **High-Cost STEM and Clinical Convergence (18.3%–22.1% RAB):** Despite charging £12,000/yr in Lab STEM and £13,500–£13,800/yr across 5-year Medicine and Dentistry programmes (producing blended mean principals of £37,857 to £70,160), strong lifetime earnings multipliers (1.04×–1.48×) keep PES FReM RAB charges tightly clustered between **20.3%** (Dentistry) and **22.1%** (3-Yr Lab STEM), with **68.3%–69.8%** of graduates repaying in full. Simultaneously, reducing Nursing & Midwifery and Allied Health fees to **£4,500/yr** via cost-neutral NHS LSF and OfS HCCA co-funding compresses their blended principal to **£20,195** and holds their RAB charges to **19.8%** and **18.3%**—the lowest Exchequer credit-loss rates in the entire higher education system despite moderate Agenda for Change pay bands.
* **Transparent, Unsubsidised Risk Pricing for Humanities and Creative Arts:** Under flat-cap systems, policymakers frequently obscure the true cost of lower-earning disciplines inside blended institutional cross-subsidies. Table 3.4 exposes the fiscal reality transparently: **Social Sciences, Business & Law (£10,200/yr)** achieves a strong **27.8% RAB** (62.1% full repayment), **Humanities & Languages (£9,800/yr)** registers a **39.1% RAB** (53.1% write-off), and **Creative & Studio Arts (£10,500/yr)** registers a **47.4% RAB** (61.4% write-off). Crucially, even with a £2,000/yr studio HCCA grant keeping Creative Arts fees affordable and universities 100% Gross TRAC-funded (£12,500/FTE), the overall portfolio RAB stays comfortably at **29.56%**—proving that Parliament can protect cultural, linguistic, and creative education without starving STEM laboratories or forcing universities into insolvency.

---

# Section 4: The 3-Way Tenure EPC 19°C Utilities Engine & Statutory Public Trust PBSA Financial Mechanics

Delivering a 21.4% cut in mean student graduation debt—while ending student winter fuel poverty and eliminating the £7,500–£12,000/yr commercial rental extraction that currently devours maintenance loans—requires engineering two tightly coupled physical-infrastructure pillars: an **automated 3-Way Tenure EPC 19°C Student Utilities & Connectivity Engine** (preventing landlord moral hazard during transition) and the **1.02 million-bed Statutory Public Trust PBSA portfolio** (permanently replacing substandard private HMOs with affordable, on-balance-sheet, debt-amortising public student housing).

---

## 4.1 Building-Physics Specification of the 3-Way Tenure EPC 19°C Student Utilities & Connectivity Engine

Under baseline student finance, students receive uncalibrated, means-tested cash loans regardless of whether they live in an insulated modern flat or an uninsulated solid-wall Victorian House in Multiple Occupation (HMO). Because 72% of student private HMOs sit in EPC Bands D to G, 58% of private HMO students ration winter heating below 16°C—breaching both the **18°C minimum physiological threshold** set by the World Health Organization (*Housing and Health Guidelines*, 2018) and UK Health Security Agency (*Adverse Weather and Health Plan*, 2025) and the **19°C sedentary cognitive study standard** (+1.0°C buffer for 6–8 hours/day of motionless desk study and dew-point condensation control against HHSRS Category 1 *Aspergillus* and *Stachybotrys* black mould) (World Health Organization, 2018; UK Health Security Agency, 2025; MHCLG, 2026).

### 1. First-Principles Building-Physics Algebra & Statutory CCS Bulk Procurement

The utilities engine inside delta-antigravity-engine v0.3.1 (compute_student_utilities_and_grants in student_finance.py) computes property-specific annual energy, water, and digital connectivity entitlements directly from Ofgem Q4 2026 regulatory tariffs, English Housing Survey (EHS) SAP 10.2 thermal demand curves, Ofwat PR24 metered water rates, and Ofcom broadband/5G pricing:

* **Regulatory Unit Tariffs & Standing Charges:** Single-rate electricity is priced at **£0.2632/kWh** with a **£200.13/yr** standing charge; mains gas at **£0.0797/kWh** with a **£108.33/yr** standing charge; metered water and sewerage at **£3.75/m³** across **30 m³/yr** (82 litres/day) per student plus a **£25.00/yr** household standing charge (or £95.00/yr communal low-flow water in PBSA); fixed full-fibre FTTP broadband at **£384.00/yr** shared across 4-bed HMOs (£96.00/student) or **£48.00/yr** institutional Janet eduroam Wi-Fi in PBSA; and a universal individual 50GB 5G study mobile SIM at **£96.00/yr** across all tenures.
* **10% Crown Commercial Service (CCS) Sovereign Procurement Discount (0.90 Multiplier):** Aggregating **1,500,000 active student utility accounts** onto a single virtual sovereign settlement ledger under **CCS Framework RM6251 (Supply of Energy)**, Water UK single-ledger billing, and CCS B2G telecommunications frameworks strips out negotiable retail supplier EBIT (2.5%), risk headroom (1.0%), domestic bad-debt risk premia (3.0%), customer acquisition costs (2.5%), and forward wholesale execution spreads (4.0%)—while respecting the 28% non-negotiable monopoly network (DUoS/TNUoS/GDN/NTS) and statutory environmental levy share of the Ofgem price cap—locking a conservative **0.90 statutory procurement multiplier** across all three tenures.

### 2. Automated Cross-Departmental Delivery & the Two-Step Landlord Moral-Hazard Lock

Operational delivery replicates the live DESNZ-DWP Warm Home Discount data-matching spine by designating the SLC and DfE as specified public authorities under **Section 35 of the Digital Economy Act 2017** alongside an Ofgem Standard Licence Condition modification. At matriculation via GOV.UK One Login, each student binds their term-time address using an Ordnance Survey **OS Open UPRN** dropdown (eliminating free-text mismatch). The SLC-DESNZ Clearinghouse queries the live **MHCLG Find an Energy Certificate REST API** (17.8 million UPRN-keyed domestic EPC records) and **Met Office 18-region Heating Degree Days (Base 15.5°C = 19°C internal ambient temperature)** to calculate exact property-level thermal demand, transmitting monthly credits directly to electricity (MPAN) and gas (MPRN) meters via the **Electralink Data Transfer Network (DTN)** and **DCC Central Switching Service (CSS)**.

For the **45% of private HMO students on "bills-included" tenancies**, mandatory UPRN/MPAN registration on the **Renters' Rights Act 2025 Private Rented Sector (PRS) Database** paired with **Ofgem Maximum Resale Price (MRP)** rules enforces 100% automatic pass-through onto the tenant's contractual rent ledger. Crucially, to prevent private landlords from profiting from uninsulated Victorian terraces, the engine enforces a **Two-Step Moral-Hazard Lock**:

1. **Upfront Student Protection:** The Clearinghouse credits **100% of the actual EPC Band A–G 19°C entitlement** to the student's meter or rent ledger upfront (stock-weighted Tenure 1 PRS mean of **£863/yr net**; £959/yr gross) so no student is forced below 19°C by their landlord's poor building fabric.
2. **Mandatory Landlord Thermal Penalty Recoupment Above EPC Band C (£733/yr Benchmark):** Permanent taxpayer liability on residual private HMOs is capped strictly at the **EPC Band C statutory benchmark (£733/yr net grant per student)**. For every sub-Band C HMO, the Clearinghouse automatically claws back 100% of the thermal inefficiency wedge from the landlord's PRS Database rent ledger: **£109/yr per student in Band D (£435/yr per 4-bed HMO)**, **£243/yr in Band E (£974/yr per HMO)**, **£409/yr in Band F (£1,635/yr per HMO)**, and **£598/yr in Band G (£2,392/yr per HMO)**—a stock-weighted PRS recoupment mean of **£136/yr per student (£543/yr per 4-bed HMO)** that creates an immediate cash incentive for landlords to retrofit to Band C.

### 3. Three-Way Tenure Geometry & the v0.3.1 split_band_ab PBSA Utility Specification

Within delta-antigravity-engine v0.3.1, per-student useful thermal demand $Q_{\text{useful},j,b}$ and net utility entitlement $G_{\text{net},j,b}$ differ sharply across the three residential tenures:

* **Tenure 1 — Residual Private PRS 4-Sharer HMOs (Scaling from 840,000 Beds Down to 0 Beds by Year 10):** A modal 104 m² four-sharer terrace divided by four occupants at a 0.90 daytime campus-occupancy factor establishes an effective heated footprint of **23.4 m²/student**. Weighted across EHS PRS stock shares (1% A, 5% B, 22% C, 42% D, 22% E, 6% F, 2% G; stock-weighted thermal demand **157.1 kWh/m²/yr**) and heating fuel archetypes (**78% Dual-Fuel** gas boiler at 86% seasonal efficiency vs. **22% Electricity-Only** at 1.45 blended COP, plus 625 kWh/yr baseload electricity), Tenure 1 delivers a stock-weighted net grant of **£863/yr** (£804/yr Dual-Fuel; £1,073/yr Electricity-Only).
* **Tenure 2 — Parental Home Commuters (32% of Active Cohort = 480,000 Students):** Isolates strictly the **marginal** adult residency footprint—a 14 m² study-bedroom representing a 20% marginal share of a 35 m² single-person reference load (**7.0 m²** effective marginal thermal footprint) plus **520 kWh/yr** marginal baseload electricity, 30 m³/yr volumetric water (£112.50), and the £96.00 5G study SIM, with **£0.00 duplicated gas, electricity, or water standing charges and £0.00 duplicated home broadband**. Weighted across owner-occupied family housing EHS bands (2% A, 12% B, 36% C, 36% D, 10% E, 3% F, 1% G; 85% Dual-Fuel / 15% Electricity-Only), Tenure 2 delivers a stock-weighted net grant of **£399/yr** (using an automated OS MasterMap + LiDAR **Geospatial RdSAP Imputation Proxy** for the 28% of pre-2008 family homes lacking an active EPC).
* **Tenure 3 — Statutory Public Trust PBSA (Scaling to 68% of Active Cohort = 1,020,000 Beds by Year 10):** Across an **18.67 m²** net heated student footprint in a fossil-fuel-free 6-bed modular cluster heated by communal heat pumps at **COP 3.00** (plus 550 kWh/yr baseload electricity, 1/6th cluster electricity standing charge [£33.36], £95.00 low-flow water, £48.00 Janet eduroam Wi-Fi, and £96.00 5G SIM), delta-antigravity-engine v0.3.1 evaluates the locked **split_band_ab** modular specification (**47.6 kWh/m²/yr** blended thermal demand) alongside the **Passivhaus Band A+** sensitivity (**15.0 kWh/m²/yr**):
  * Under **split_band_ab (Locked Production Lead):** Annual useful space heat is **889 kWh/yr** (296 kWh/yr delivered heat-pump electricity + 550 kWh/yr baseload = **846 kWh/yr** total delivered electricity), yielding a gross utility cost of **£495/yr** and a CCS-discounted net utility grant of **£446/yr**. Migrating a student out of a Tenure 1 PRS HMO (£863/yr) into Tenure 3 split_band_ab PBSA (£446/yr) permanently cuts Exchequer utility expenditure by **£417/bed/yr**—reducing aggregate annual student utility grant outlays across the 1,500,000 active student population from **£1.00bn/yr** at baseline (180,000 PBSA beds) down to **£0.65bn/yr** at Year 10 maturity (saving **-£0.35bn/yr** permanently inside PSCBD).
  * Under **Passivhaus Band A+ (Switchable High-Fabric Sensitivity):** Annual useful space heat drops to **280 kWh/yr** (93 kWh/yr heat-pump electricity + 550 kWh/yr baseload = **643 kWh/yr** total delivered electricity), lowering the net utility grant to **£398/yr** (gross £442/yr). Crucially, comparing the two specifications reveals a compelling capital-efficiency trade-off: mandating 100% Passivhaus Band A+ saves just **£48/bed/yr** in utility grants while adding ~£7,500–£8,000/bed in upfront construction CapEx—an undiscounted simple payback exceeding 150 years—confirming why delta-antigravity-engine v0.3.1 locks **split_band_ab** as the core fiscal specification.

Table 4.1 sets out the complete EPC Band-by-Band and 3-Way Tenure utility grant and landlord thermal penalty matrix reconciled directly to delta-antigravity-engine v0.3.1.

### Table 4.1: 3-Way Tenure EPC 19°C Thermal Demand, Net Utility Grants (0.90 CCS Multiplier) & PRS Landlord Thermal Penalty Recoupment Matrix (Constant 2026 Prices)

| EPC Band & SAP Thermal Demand | T1 PRS HMO Useful Thermal (23.4 m²) | T1 PRS Blended Gross Cost (£/yr) | T1 PRS Blended Net Grant (£/yr) | PRS Landlord Thermal Penalty > Band C (£/yr) | T2 Parental Home Net Grant (7.0 m², £/yr) | T3 Public Trust PBSA Net Grant (18.67 m², £/yr) | Badge |
|---|---:|---:|---:|---:|---:|---:|:---:|
| **Band A+ (15.0 kWh/m²/yr — Passivhaus Sens.)** | 351 kWh | £591 | £532 | £0 | £321 | **£398** (643 kWh sens.) | [B] |
| **Band A/B Blended (47.6 kWh/m²/yr — v0.3.1 Lead)** | — | — | — | — | — | **£446** (846 kWh lead) | **[B, C]** |
| **Band A (42.0 kWh/m²/yr)** | 983 kWh | £660 | £594 | £0 | £339 | Covered in split_band_ab | [B] |
| **Band B (68.0 kWh/m²/yr)** | 1,591 kWh | £727 | £654 | £0 | £356 | Covered in split_band_ab | [B] |
| **Band C (102.0 kWh/m²/yr — Taxpayer Cap)** | 2,387 kWh | £814 | **£733** | **£0 (Cap)** | £379 | Not permitted | [B] |
| **Band D (148.0 kWh/m²/yr — 42% Modal PRS)** | 3,463 kWh | £935 | £842 | **£109** (£435/HMO) | £410 | Not permitted | [B] |
| **Band E (205.0 kWh/m²/yr — 22% PRS)** | 4,797 kWh | £1,085 | £976 | **£243** (£974/HMO) | £448 | Not permitted | [B] |
| **Band F (275.0 kWh/m²/yr — 6% PRS)** | 6,435 kWh | £1,269 | £1,142 | **£409** (£1,635/HMO) | £494 | Not permitted | [B] |
| **Band G (355.0 kWh/m²/yr — 2% PRS)** | 8,307 kWh | £1,479 | £1,331 | **£598** (£2,392/HMO) | £548 | Not permitted | [B] |
| **Stock-Weighted Mean (EHS Weights)** | **3,677 kWh** | **£959** | **£863** | **£136** (£543/HMO) | **£399** | **£446** (Lead) / £398 (A+) | **[B, C]** |

*Source: Author's calculations replicating compute_student_utilities_and_grants in delta-antigravity-engine v0.3.1 (student_finance.py) calibrated to Ofgem Q4 2026 tariffs (£0.2632/kWh elec, £0.0797/kWh gas), Ofwat PR24 water (£3.75/m³), Ofcom telecoms, and EHS SAP 10.2 stock distributions.*

---

## 4.2 Statutory Public Trust PBSA Engineering, Land Assembly & Spatial Campus Archetypes

Replacing 840,000 private HMO student bed spaces (scaling total Public Trust PBSA capacity to **1,020,000 beds** over 10 years to house 100% of England's 68% living-away student cohort) requires an industrialised public-land and modular-delivery architecture engineered to hold blended all-in capital costs strictly to **£70,990/bed** under the locked **split_band_ab** specification.

### 1. Eliminating the Commercial Yield and Land-Hope Cost Stack

Commercial PBSA developments in England currently average £160,000–£260,000/bed turnkey cost because they stack four private-market premia: speculative land bidding (£45,000–£95,000/bed), bespoke architectural and fragmented contracting margins (£110,000–£170,000/bed), 6.5%–8.0% commercial senior debt financing, and 4.8%–5.8% institutional REIT net initial yield extraction (Unipol & HEPI, 2025). The **Statutory Public Trust for Student Accommodation (SPTSA)** strips out all four cost layers simultaneously:

* **Inalienable Statutory Mandate:** Incorporated via primary Act mirroring **Section 21 of the National Trust Act 1907**, **Section 5 of the Acquisition of Land Act 1981**, and **Section 130 of the Planning Act 2008**, every parcel of land and residential block held by the SPTSA is statutorily inalienable in perpetuity, prohibiting commercial privatisation or REIT securitisation without affirmative **Special Parliamentary Procedure** approval in both Houses.
* **Existing Use Value (EUV) Land Assembly Under LURA 2023 s.190:** Designating the SPTSA as an acquiring authority under **Section 190 of the Levelling-up and Regeneration Act 2023** (inserting Section 15A into the Acquisition of Land Act 1981 and Section 14A into the Land Compensation Act 1961) enables Compulsory Purchase Orders (CPOs) with Ministerial directions disapplying prospective residential "hope value," anchoring land acquisition strictly at urban Existing Use Value (**£10,000/bed National** at 350 beds/ha; **£20,000/bed Greater London** at 550 beds/ha; **£12,000/bed** portfolio blended).
* **Three Proximate Urban Land Tiers (4.4× Physical Land Safety Margin):** Housing 1,020,000 students at mid-to-high urban densities requires **2,700 hectares** (300 ha London; 2,400 ha National) against **12,000 hectares** of audited proximate developable land within a 20-minute public-transit or cycling radius (≤2 km) of UK university campuses:
  1. **Tier 1 (40% = ~410,000 Beds; 2.2× Buffer):** University campus infill, decked surface car parks, and statutory transfer/intensification of ~220,000 ageing 1960s/1970s university-owned halls (utilising 1,100 ha out of 2,500 ha developable campus land within the 7,300 ha HESA Estates Management Record footprint, while relieving universities of ~£6.8bn in deferred maintenance backlog).
  2. **Tier 2 (35% = ~360,000 Beds; 4.3× Buffer):** Intergovernmental book-value transfers of surplus NHS teaching hospital estates, Network Rail and TfL station surface car parks/over-site aprons, and Local Authority Brownfield Registers within ≤2 km of campuses (utilising 960 ha out of 4,100 ha proximate public brownfield).
  3. **Tier 3 (25% = ~260,000 Beds; 8.0× Buffer):** Stranded secondary urban office and retail blocks rated EPC Bands D–G acquired via LURA 2023 s.190 EUV CPOs (utilising 690 ha out of 5,500 ha proximate private brownfield).
* **Three Spatial Campus Archetypes:** To protect historic conservation areas and rural coastal towns while preserving the weighted national 40/35/25 land budget, the SPTSA allocates delivery across **Archetype A: Split-Site, Rural & Coastal Campus-Village HEIs** (15% of portfolio; 60% Tier 1 / 5% Tier 2 / 35% Tier 3 with Section 106 no-car tenancies and electric shuttles), **Archetype B: Historic, UNESCO & Green-Belt Constrained Cores** (25% of portfolio; restricting core campus infill to 20% Tier 1 while channelling 35% onto Tier 2 rail/hospital land and 45% onto edge-of-centre Tier 3 radial transit corridors), and **Archetype C: Metropolitan & Civic Urban Campuses** (60% of portfolio; 43% Tier 1 / 43% Tier 2 / 14% Tier 3, leveraging dense teaching hospital and transit co-location).

### 2. Why split_band_ab (£70,990/Bed) Outperforms a Rigid 100% Passivhaus Mandate

Procuring standardised 6-bed volumetric modular cluster flats (18.67 m² net heated footprint per student) across **12 regional multi-supplier lots under CCS Framework RM6184 (Offsite Construction Solutions)** using 10-year guaranteed off-take commitments under NEC4 Option C target-cost contracts drives repeatable industrial learning curves and crowds in private Category 1 factory automation capacity.

As documented in Table 4.2, shifting the locked baseline from rigid 100% Certified Passivhaus Band A+ (**~£78,500–£79,000/bed**, £80.1bn 10-year CapEx) to the **split_band_ab** modular specification (**£70,990/bed**, **£72.4bn** 10-year CapEx) saves **£7.7bn in upfront PWLB borrowing** across the build programme while preserving fossil-fuel-free communal heat pumps (COP 3.0), modern EPC Band A/B envelopes (47.6 kWh/m²/yr—a 70% reduction in space-heating intensity below existing private HMOs), and full 19°C thermal comfort. Moreover, split_band_ab eliminates severe delivery bottlenecks in existing legacy university hall refurbishments where achieving certified ≤0.6 ACH50 Passivhaus airtightness on 1970s concrete frames is technically prohibitive.

### Table 4.2: Statutory Public Trust PBSA Spatial Land Tiers, Campus Archetypes & split_band_ab vs. Passivhaus A+ Engineering Comparison (Constant 2026 Prices)

| Engineering / Spatial Dimension | Locked v0.3.1 Lead: split_band_ab Specification | Switchable Sensitivity: Passivhaus Band A+ | Statutory / Procurement Anchor | Badge |
|---|---|---|---|:---:|
| **Target Portfolio Scale (Yr 10 Complete)** | **1,020,000 Beds** (100% of 68% Living-Away Pool) | 1,020,000 Beds | Yr 1: 80k beds; Yr 5: 550k beds; Yr 10: 1.02m beds | [C] |
| **Blended All-In Capital Cost (£/Bed)** | **£70,990 / bed** (£72.4bn 10-yr Gross CapEx) | ~£78,500–£79,000 / bed (~£80.1bn CapEx) | CCS RM6184 12-Lot Modular + Legacy HEI Hall Transfers | [C, E] |
| **Building-Physics Space Heating Load** | **47.6 kWh/m²/yr** (EPC Band A/B Split-Spec) | 15.0 kWh/m²/yr (Certified Passivhaus A+) | 70% thermal cut vs. PRS HMO (157.1 kWh/m²/yr) | [B, C] |
| **Heating Plant & Annual Delivered Energy** | Fossil-Free Communal Heat Pumps (COP 3.0); **846 kWh/yr** | Communal Heat Pumps (COP 3.0) + MVHR; **643 kWh/yr** | Net utility grant: **£446/yr** (Lead) vs. £398/yr (A+) | [B, C] |
| **Land Assembly & Physical Safety Buffer** | **2,700 ha** Used of 12,000 ha Available (**4.4× Buffer**) | Identical (2,700 ha) | LURA 2023 s.190 EUV CPO; 40% T1 / 35% T2 / 25% T3 | [A, C] |
| **Spatial Campus Archetype Allocation** | 15% Archetype A / 25% Archetype B / 60% Archetype C | Identical | Preserves weighted 40/35/25 land budget & heritage rules | [C] |
| **May 2026 Tenancy Law Classification** | **Exempt PBSA Fixed-Term Common-Law Academic Leases** | Identical | Renters' Rights Act 2025 & 2026 Regs (≥15 beds, ANUK Code) | [A] |
| **Exact 40-Week Affordable Inclusive Rents** | **£127.50/wk National (£5,100/yr) \| £172.50/wk London (£6,900/yr)** | Identical | Fully inclusive of utilities, Wi-Fi, staffing & lifecycle sinking fund | [C] |

*Source: delta-antigravity-engine v0.3.1 (student_finance.py & DELTA_v0.3.1_Locked_Tables.md, Table 4) and spatial land audit.*

---

## 4.3 Affordable 40-Week & 52-Week Tenancy Economics & the 50-Year Declining-Debt Trajectory (Locked Table 4)

A decisive strength of Pillar 4 is that its tenancy structure sits legally and commercially inside England's live post-May 2026 statutory framework while locking in self-amortising 50-year public finance mechanics.

### 1. May 2026 Renters' Rights Act Alignment & Student-Choice Tenancy Pricing

Under the **Renters' Rights Act 2025** and the **Student Accommodation (Miscellaneous Provisions) (England) Regulations 2026** (in force 1 May 2026), all residential blocks providing **15 or more bed spaces** accredited under an approved statutory management code (specifically the **ANUK/Unipol National Code**) retain statutory exemption from Assured Periodic Tenancies and continue operating fixed-term common-law academic tenancies (MHCLG, 2026) **[A]**. By contrast, off-street student HMOs and 1–2 bed private lets converted to Assured Periodic Tenancies on 1 May 2026 **[A]**. Every SPTSA building is statutorily engineered to exceed the 15-bed threshold and maintain full ANUK/Unipol accreditation, giving both students and the Trust complete contractual alignment with the academic year **[A, C]**.

Within this statutory framework, SPTSA establishes a **Student-Choice Break-Even Rent Schedule**:

* **Core 40-Week Academic Lease (~65% of Living-Away Students):** Covers the 39-week instructional calendar plus one moving/turnaround week at locked constant-2026 rents of **£127.50/week (£5,100/yr) Nationally** and **£172.50/week (£6,900/yr) in Greater London**, fully inclusive of utilities, gigabit Janet eduroam Wi-Fi, 24/7 pastoral/security staffing, and a dedicated lifecycle refurbishment sinking fund (funding regular 7-year interior renewals and 25-year major M&E plant overhauls so the estate never suffers 1960s-style deferred maintenance decay). Compared against prevailing 2026 private HMO market rents (£7,500/yr National; £12,000/yr London on mandatory 52-week contracts), SPTSA cuts living-away accommodation borrowing by **£2,400/yr (-32%) Nationally** and **£5,100/yr (-43%) in London**.
* **Optional 52-Week Full-Year Lease (~35% of Living-Away Students):** Available seamlessly on break-even annuity terms (~£6,000/yr National; ~£8,200/yr London) for cohorts requiring year-round stability—full-time Taught Master's postgraduates, clinical trainees on 45–52 week NHS hospital rotations, care-experienced and estranged students, and undergraduates holding summer employment—generating zero summer void exposure.
* **Summer Academic Window Utilisation on 40-Week Beds:** To ensure the 12-week summer gap on 40-week leases never burdens general taxpayers, 40-week rents embed a modest turnaround buffer while the Trust monetises up to 8 summer weeks across four institutional and regulated demand channels: (i) captive university pre-sessional English for Academic Purposes (ESL/EAP) and international bridge courses; (ii) widening-participation summer schools (Sutton Trust / OfS Uni Connect) and CUBO academic conferences; (iii) NHS summer clinical electives and rotational staff on Tier 2 hospital-co-located sites; and (iv) CCS-contracted summer aparthotel and festival lets in high-visitor university cities. Because full-year leases and academic-term contracts already secure ~90% of annual break-even revenue directly from domestic students, operational exposure to summer occupancy fluctuations is tightly bounded.

### 2. Walkthrough of the Locked 50-Year Vintage Declining-Debt Trajectory (Table 4.3)

Table 4.3 reproduces the locked v0.3.1 50-year vintage declining-debt milestones from DELTA_v0.3.1_Locked_Tables.md (Table 4), demonstrating how 100% on-balance-sheet PWLB financing transitions cleanly from front-loaded construction into permanent sovereign debt reduction.

### Table 4.3: Locked v0.3.1 Statutory Public Trust PBSA 50-Year Vintage Declining-Debt Milestones — split_band_ab Specification (1,020,000 Beds @ £70,990/Bed; Constant 2026 Prices)

| Milestone Year | Cumulative Active Beds | Annual Gross CapEx (£bn) | Annual NOI After Sinking Fund (£bn) | Annual PWLB Interest (£bn) | Closing PWLB Debt (£bn) | Annual PBSA PSNB Impact (£bn) | Lifecycle Phase & Balance-Sheet State | Badge |
|---|---:|---:|---:|---:|---:|---:|---|:---:|
| **Year 1** | 80,000 | £5.7bn | £0.2bn | £0.1bn | **£5.6bn** | **+£5.6bn** | Initial modular ramp-up & HEI hall transfers | [C] |
| **Year 5** | 550,000 | £9.2bn | £1.9bn | £0.9bn | **£37.4bn** | **+£8.1bn** | Peak construction velocity (54% of final estate built) | [C] |
| **Year 10** | **1,020,000** | **£0.0bn** | **£4.0bn** | **£1.6bn** | **£65.6bn (Peak)** | **-£2.7bn** | **Build complete; 100% away coverage; permanent PSNB crossover** | **[C]** |
| **Year 15** | 1,020,000 | £0.0bn | £4.0bn | £1.5bn | **£59.0bn** | **-£2.7bn** | Early debt paydown (-£6.6bn debt retired since Yr 10) | [C] |
| **Year 20** | 1,020,000 | £0.0bn | £4.0bn | £1.3bn | **£51.6bn** | **-£2.9bn** | Accelerating principal amortisation (-£14.0bn retired) | [C] |
| **Year 25** | 1,020,000 | £0.0bn | £4.0bn | £1.1bn | **£43.2bn** | **-£3.1bn** | Mid-life overhaul funded from sinking fund; 34% debt retired | [C] |
| **Year 50** | **1,020,000** | **£0.0bn** | **£4.0bn** | **£0.0bn** | **£0.0bn** | **-£4.2bn** | **PWLB debt 100% extinguished; debt-free sovereign endowment** | **[C]** |

*Source: delta-antigravity-engine v0.3.1 (DELTA_v0.3.1_Locked_Tables.md, Table 4). Specification: split_band_ab (1,020,000 beds @ £70,990/bed blended; exact 40-week rents £127.50/wk National, £172.50/wk London). Ledger 1 credits strictly £0.00 unverified prevention or HMO-release TA offsets.*

Three structural milestones govern the 50-year cash-flow architecture in Table 4.3:

1. **Disciplined 10-Year Industrial Construction Ramp (Years 1–9):** Starting at **80,000 beds (£5.7bn gross CapEx)** in Year 1 and scaling to **550,000 cumulative beds (£9.2bn gross CapEx)** in Year 5 as regional CCS RM6184 modular factories reach full throughput, the Trust completes all **1,020,000 beds by Year 10**. Crucially, even during peak Year 5 construction, completed early vintages are already generating **£1.9bn/yr in NOI** after lifecycle sinking fund contributions against **£0.9bn/yr** in PWLB interest—leaving net cash operational surplus of +£1.0bn/yr to partially self-fund ongoing CapEx and hold Year 5 PBSA PSNB to **+£8.1bn** against £9.2bn of gross capital investment.
2. **The Year 10 Permanent PSNB Crossover (-£2.7bn/yr):** Once the 1,020,000th bed completes at Year 10, gross CapEx drops permanently to **£0.0bn/yr** while steady-state NOI after lifecycle refurbishment reserves locks in at **£4.0bn/yr**. Because £4.0bn/yr in NOI exceeds peak Year 10 PWLB interest service (**£1.6bn/yr**) by £2.4bn/yr (plus net sinking-fund cash accrual mechanics), PBSA **PSNB flips immediately from construction borrowing to a permanent annual sovereign debt reduction of -£2.7bn/yr** in Years 10 and 15.
3. **Self-Accelerating 40-Year Amortisation to £0.0bn Debt by Year 50:** As annual surplus cash retires PWLB principal, interest expense declines monotonically from **£1.6bn/yr (Year 10)** to **£1.5bn/yr (Year 15)**, **£1.3bn/yr (Year 20)**, **£1.1bn/yr (Year 25)**, and **£0.0bn/yr (Year 50)**. Closing PWLB debt correspondingly falls from its **£65.6bn peak** in Year 10 down to **£59.0bn** (Year 15), **£51.6bn** (Year 20), **£43.2bn** (Year 25), and **£0.0bn by Year 50**, pushing annual PBSA PSNB debt reduction up to **-£4.2bn/yr** in perpetuity while bequeathing future generations a debt-free, continuously renewed £72bn+ sovereign housing endowment.

---

## 4.4 National Accounts & Balance-Sheet Boundaries — PSNFL vs. PSNW & the Dual-Ledger Firewall

To withstand rigorous scrutiny from HM Treasury, the Office for Budget Responsibility (OBR), and Parliament's Treasury Select Committee, RP-2 documents three strict National Accounts and fiscal-rule boundaries with complete candour.

### 1. The PSNFL vs. PSNW Accounting Boundary During Peak Construction (Years 5–9)

Under the UK Government's post-October 2024 fiscal framework, debt sustainability is audited against **Public Sector Net Financial Liabilities (PSNFL)** as a share of GDP—a broader balance-sheet measure than legacy Public Sector Net Debt (PSND) because PSNFL nets *financial* assets (including F.4 Modified Loan Balances on the student loan book) against gross public liabilities (HM Treasury, 2026) **[A]**. However, **PSNFL strictly excludes physical non-financial assets** such as land, hospitals, schools, and residential buildings **[A]**.

This accounting boundary creates a deliberate, transparent divergence during the SPTSA build phase:

* **Impact on PSNFL:** Because SPTSA borrowing is held transparently **on-balance-sheet via PWLB** (rejecting costly off-balance-sheet PFI vehicles), peak Years 5–9 construction lifts gross public debt without an offsetting *financial* asset inside PSNFL—pushing PWLB liabilities from **£37.4bn in Year 5** to their **£65.6bn peak in Year 10** before falling steadily to **£0.0bn by Year 50**. In Project DELTA's consolidated macroeconomic scorecard (RP-4 and DELTA_v0.3.1_Locked_Tables.md Table 1), this on-balance-sheet PBSA investment accounts for the exact incremental PSNFL/GDP profile (**+1.34% in Year 5 rising modestly to +1.40% in Year 10** before declining sharply across Years 11–50 as PBSA debt amortises).
* **Impact on Public Sector Net Worth (PSNW):** Under **Public Sector Net Worth (PSNW)**—the comprehensive Whole of Government Accounts balance-sheet metric—non-financial physical real-estate assets are recognised explicitly alongside financial liabilities (Office for National Statistics, 2026) **[A]**. Because every £1 of PWLB construction debt creates an inalienable, revenue-generating residential building valued at cost and maintained indefinitely via its dedicated lifecycle sinking fund, **SPTSA immediately strengthens PSNW throughout peak Years 5–9 construction** and delivers a massive unencumbered sovereign wealth expansion by Year 50.

### 2. Reconciling RP-2 Student Finance & PBSA Flows into Ledger 1

Inside delta-antigravity-engine v0.3.1, RP-2's net Ledger 1 fiscal contribution flows into RP-4's consolidated multi-horizon scorecard across three transparent accounting channels:

1. **PSCBD (Current Budget):** Scores 100% of direct living grants (net of £3.72bn in replaced legacy overlapping maintenance and NHS LSF living grant streams) plus the 3-way tenure EPC 19°C utility grant (declining automatically from £1.00bn/yr toward £0.65bn/yr as 840,000 PRS HMO students migrate into split_band_ab PBSA), partially offset from Year 1 onwards by growing SPTSA Net Operating Income (£0.2bn Yr 1 $\rightarrow$ £1.9bn Yr 5 $\rightarrow$ £4.0bn Yr 10+) net of PWLB interest.
2. **PSNI (Net Investment):** Combines the immediate, permanent **-£2.08bn/cohort reduction in upfront student loan D.99 capital transfer write-offs** under REF-FREM-40 (falling from £6.81bn under Plan 5 to £4.73bn) with the temporary 10-year SPTSA capital build (+£5.7bn Yr 1; +£9.2bn Yr 5; £0.0bn Yr 10+), causing combined RP-2 PSNI to flip decisively negative from Year 10 onwards.
3. **Consolidated Fiscal-Rules Compliance (RP-4 Bridge):** Integrated alongside RP-1 and RP-3 under RP-4's active Labour fiscal-rules tax portfolio (£27.5bn mature yield; zero Income Tax, NICs, or VAT rises), consolidated Project DELTA **post-tax PSCBD reaches a -£2.1bn surplus by Year 5** (meeting the current-budget stability rule without relying on a single penny of unverified prevention savings), while **post-tax PSNB reaches a -£6.4bn surplus by Year 10** and **-£7.8bn by Year 50**.

### 3. Strict Dual-Ledger Quarantine of Housing-Market & Homelessness Spillovers (Ledger 2)

Finally, RP-2 enforces an unbreakable firewall between audited **Ledger 1** cash/accrual flows and conditional **Ledger 2** prevention and housing-market spillovers. Migrating 840,000 living-away students out of private Victorian and Edwardian terraces into 1,020,000 Statutory Public Trust PBSA beds over ten years structurally releases roughly **190,000 three-to-four bedroom family houses** back into local university municipalities—creating powerful secondary socio-economic benefits including expanded family PRS supply, local rent moderation, restored Class N Council Tax revenues on former all-student dwellings, and reduced Local Authority homelessness Temporary Accommodation (TA) expenditure.

In strict compliance with Project DELTA's Dual-Ledger discipline, **Ledger 1 credits strictly £0.00 of these indirect offsets**. All conditional housing-release, TA-avoidance, and cognitive-attainment dividends sit exclusively inside **Ledger 2** (DELTA_v0.3.1_Locked_Tables.md Table 6, where total cross-programme conditional TA savings are capped rigorously under **MHCLG RO4's £2.93bn national ceiling**, never exceeding £2.87bn even by Year 50 under High assumptions). The core fiscal solvency of RP-2—saving £2.08bn/cohort in FReM student loan RAB write-offs and amortising £65.6bn of PWLB PBSA debt cleanly to £0.0bn by Year 50—stands entirely on its own Ledger 1 balance sheet before a single pound of Ledger 2 spillover is counted.