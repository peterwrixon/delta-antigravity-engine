# 5. Macroeconomic Shock & Stress-Testing Suite: Behavioural Tax Haircuts, Sovereign Yield Convergence & Structural Parameter Sensitivities

A fiscal framework that balances only under benign central assumptions is not a governance plan; it is a single-point forecast waiting to fracture on contact with the business cycle. In the live post-Autumn Budget 2026 environment — where baseline Stability Rule headroom stands at **£15bn (56% probability)**, baseline Investment Rule headroom stands at **£24bn (54% probability)**, 10-year nominal UK gilt yields trade near **~5.20% nominal**, and HMRC formally deferred its Ready Reckoner on **7 July 2026** pending an elasticity review — HM Treasury and OBR reviewers will inevitably test Project DELTA against severe downside shocks.

This section subjects the locked Project DELTA Fiscal Model v0.4.1 Ledger 1 envelope to a three-part stress-testing suite: (i) **behavioural tax-revenue shortfalls** and single-measure CGT concentration shocks; (ii) **+100bps to +250bps sovereign financing-rate and PES (2025) 09 convergence shocks** across Track B debt service, PBSA PWLB amortisation, and RP-2/RP-3 loan valuations; and (iii) **pillar-level parameter, cost-overrun, and policy-option sensitivities** spanning RP-1 caseload/age-band boundaries, RP-2 explored alternatives, strictly non-CPO PBSA brownfield costs, and RP-3 severe-arrears volume scaling.

---

## 5.1 Behavioural Tax Yield Shocks, Break-Even Margins & Single-Measure Concentration Risk

Every tax portfolio in the 2026 Tax Registry already absorbs substantial ex-ante behavioural discounting before reaching Ledger 1: **Portfolio A** discounts **£35.375bn** of static revenue by **£7.875bn** (**22.3%** blended haircut) to reach **£27.500bn** mature net; **Portfolio B** discounts **£37.125bn** static by **£7.525bn** (**20.3%** blended haircut) to reach **£29.600bn** mature net; and **Portfolio A+** discounts **£39.375bn** static by **£8.675bn** (**22.0%** blended haircut) to reach **£30.700bn** mature net.

To stress-test the Ledger 1 Year 5 Stability Rule against an environment in which HMRC's deferred Ready Reckoner review or an acute post-2026 asset-price downturn pushes real-world behavioural leakage materially *above* those already conservative 20%–25% haircuts, the tax model parameterises a uniform revenue stress scalar $\theta \in (0, 1]$ across all active measures. Applying a **-5% uniform shock** ($\theta = 0.95$) or a **-10% uniform shock** ($\theta = 0.90$) atop the central baseline equates to a severe cumulative **28.3% to 30.1% total haircut off static yields**.

### 5.1.1 Portfolio-by-Portfolio Stability Rule Resilience Under Uniform Yield Shocks

Evaluating Year 5 Post-Tax PSCBD against exact locked v0.4.1 Pre-Tax PSCBD outturns including +£1.01bn explicit UK RDEL Barnett (**£28.65bn** under Portfolio A+ and Portfolio B, where £30.70bn tax yields **-£2.05bn** and £29.60bn yields **-£0.95bn**; and **£28.84bn** under England-only benchmark Portfolio A, where £27.50bn tax leaves a **+£1.34bn** gap) exposes a clear hierarchy of UK-wide fiscal resilience:

- **Portfolio A+ — Active UK Consolidated Lead (Robust Shock Absorption; 93.3% Break-Even Yield):** Clearing Year 5 UK consolidated current balance by **-£2.05bn** after explicit UK RDEL Barnett, Portfolio A+ withstands up to a **7.3%** uniform revenue shortfall across all eight measures before breaching Year 5 current balance. Under a **-5% uniform shock** ($\theta = 0.95$, reducing mature receipts by **-£1.535bn** to **£29.165bn**), direct Year 5 Post-Tax PSCBD remains firmly in surplus at **-£0.72bn**, passing the Stability Rule with zero reliance on baseline headroom or memo offsets. Under an extreme **-10% uniform shock** ($\theta = 0.90$, cutting mature receipts by **-£3.070bn** to **£27.630bn**, equivalent to a **29.8%** cumulative haircut off static yields), direct Year 5 Post-Tax PSCBD tips modestly to **+£0.81bn** — well under half of RP-1's uncredited -£1.7bn/yr Mechanical VAT memo and easily covered by the quarantined Optional IHT Reserve.
- **Portfolio B — Co-Lead (Broad-Base Wealth and Fairness Option; 96.8% Break-Even Yield):** Carrying a **-£0.95bn** Year 5 current-budget buffer after explicit UK RDEL Barnett, Portfolio B withstands up to a **3.9%** uniform shortfall across all eight measures (and survives an isolated +10pp CGT elasticity shock in surplus at **-£0.31bn**). Under a **-5% uniform shock** ($\theta = 0.95$, cutting receipts by **-£1.480bn** to **£28.120bn**), direct Year 5 Post-Tax PSCBD sits marginally positive at **+£0.32bn** (+£1.80bn at -10%).
- **Portfolio A — England-Only Lean Benchmark (104.9% UK Break-Even Threshold):** Sitting at +£0.1bn excluding UK Barnett and **+£1.34bn** including +£1.01bn explicit UK RDEL Barnett, England-only Portfolio A requires a £1.1bn revenue top-up before absorbing any adverse behavioural shock (+£2.52bn at -5%; +£3.89bn at -10%) — confirming why v0.4.1 promotes **Portfolio A+** and **Portfolio B** as the two UK-wide Stability Rule leads.

### 5.1.2 Single-Measure CGT Elasticity Stress Test (+10pp Haircut Shock)

In practice, revenue disappointments rarely strike all tax bases uniformly; they cluster in the highest-elasticity capital taxes. Because **CGT Equalisation with RRA** accounts for **34.2%** of Portfolio A+ (£10.50bn / £30.70bn) and **38.2%** of England-only Portfolio A (£10.50bn / £27.50bn) compared with **23.0%** for **Graduated CGT Reform** inside Portfolio B (£6.80bn / £29.60bn), RP-4 tests an isolated **+10 percentage point deterioration in CGT behavioural leakage** — raising the CGT haircut from **25% to 35%** under Portfolio A+ / Portfolio A (removing **-£1.40bn/yr** off the £14.00bn static base, cutting net CGT yield to **£9.10bn**) and from **20% to 30%** under Portfolio B (removing **-£0.85bn/yr** off the £8.50bn static base, cutting net CGT yield to **£5.95bn**).

The divergence in outcomes confirms the value of v0.4.1's UK consolidated lead promotion:

- Under active UK lead **Portfolio A+**, the +10pp CGT elasticity miss trims Year 5 Post-Tax PSCBD from -£2.05bn to **-£0.65bn** — preserving a full **£0.65bn current-budget surplus** without a single mid-Parliament legislative amendment.
- Under co-lead **Portfolio B**, the +10pp CGT elasticity miss trims Year 5 Post-Tax PSCBD from -£0.95bn to **-£0.10bn** — likewise staying cleanly in surplus.
- Under England-only benchmark **Portfolio A**, the same +10pp CGT elasticity miss widens the UK-consolidated Year 5 gap from +£1.34bn to **+£2.74bn**.

Table 5.1 summarises the complete behavioural yield and CGT concentration stress-test matrix across all three switchable portfolios.

### Table 5.1: Uniform Behavioural Yield Shock & Single-Measure CGT Elasticity Stress-Test Matrix (Year 5 Post-Tax PSCBD incl. UK Barnett Stability Rule Audit)

| Stress-Test Scenario (Applied Atop Locked 20%–25% Baseline Haircuts) | Portfolio A+ UK Lead (£30.70bn Baseline) | Portfolio B Co-Lead (£29.60bn Baseline) | Portfolio A England-Only (£27.50bn Baseline) | Policy Governance Implication |
|---|---:|---:|---:|---|
| **Central Locked Baseline ($\theta = 1.00$)** | **-£2.05bn** (Met; 22.0% haircut) | **-£0.95bn** (Met; 20.3% haircut) | **+£1.34bn** (UK gap; +£0.3bn excl. Barnett) | Both UK leads satisfy Year 5 Stability Rule after +£1.01bn Barnett & Rail 1 with £0.00 unverified offsets. |
| **Year 5 Break-Even Revenue Threshold** | **93.3%** (6.7% / £2.05bn margin) | **96.8%** (3.2% / £0.95bn margin) | **104.9%** (Requires £1.3bn UK top-up) | Quantifies exact behavioural buffer before Stability Rule breach. |
| **Moderate Uniform Shock ($\theta = 0.95$; -5% Yield)** | **-£0.43bn** (Met; 25.9% cum. haircut) | **+£0.61bn** (Marginal breach; 24.3% cum. haircut) | **+£2.77bn** (Breach; 26.2% cum. haircut) | Active UK lead Portfolio A+ remains cleanly in surplus under a -5% uniform shock. |
| **Severe Uniform Shock ($\theta = 0.90$; -10% Yield)** | **+£1.17bn** (29.8% cum. haircut) | **+£2.15bn** (28.3% cum. haircut) | **+£4.20bn** (30.1% cum. haircut) | Portfolio A+ gap sits comfortably below uncredited -£1.7bn VAT memo & £5.0bn IHT reserve. |
| **Isolated CGT Elasticity Shock (+10pp CGT Haircut)** | **-£0.65bn** (-£1.40bn; 35% CGT haircut; Met) | **-£0.10bn** (-£0.85bn; 30% CGT haircut; Met) | **+£2.74bn** (-£1.40bn; 35% CGT haircut; Breach) | Both Portfolio A+ and Portfolio B absorb a +10pp CGT shock strictly inside surplus. |
| **Secondary Track B Interest Feedback Direction** | Smaller Yr 1–3 bridge dampens secondary interest feedback | Smaller Yr 1–3 bridge dampens secondary interest feedback | Larger Yr 1–3 bridge adds upward drift to Yr 5 Pre-Tax PSCBD | Reinforces advantage of faster Year 1 cash collection (£8.54bn–£8.73bn vs. £6.94bn). |

*Source & Provenance [C]: Exact analytical stress propagation computed directly from locked Project DELTA Fiscal Model v0.4.1 Year 5 PSCBD incl. UK Barnett outturns (-£2.05bn Portfolio A+; -£0.95bn Portfolio B; +£1.34bn Portfolio A) and the 2026 Tax Registry static/net measure yields. Direct Year 5 PSCBD figures under $\theta = 0.95$, $\theta = 0.90$, and +10pp CGT shocks report first-order revenue swings (secondary endogenous Year 1–3 Track B bridge interest adjustments are minor and move strictly in the same direction, as flagged in the final row).*

---

## 5.2 Sovereign Gilt-Yield (+100bps to +250bps), PES (2025) 09 Convergence & Real-vs.-Nominal Carry Stress Tests

As openly disclosed in Section 4.4.2, HM Treasury's official **PES (2025) 09** financial instruments discount rate (**2.45% nominal**) sits more than 200 basis points below live November 2026 10-year nominal UK gilt yields (**~5.20% nominal**, versus **4.50%–5.30% nominal** in OBR March 2026 projections and **3.64%–5.32% nominal** on HM Treasury's IAS 37 general provisions curve). Rather than hiding behind backward-looking 10-year averages, RP-4 evaluates sovereign rate risk across **four distinct transmission channels** under **+100bps**, **+150bps**, and **+250bps** sustained interest-rate shocks.

### 5.2.1 Channel 1 — Track B Transition Gilt Bridge Debt Service (Years 1–10 PSCBD)

Inside the tax model, interest on the outstanding Track B bridge stock $B_{t-1}$ is charged directly to Pre-Tax PSCBD each year ($r_{\text{gilt}} B_{t-1}$). Because Track B issuance is hard-capped at Years 1–3 (starting at **£10.4bn** in Year 1 under active UK lead Portfolio A+ and **£10.2bn** under co-lead Portfolio B, tapering down rapidly in Years 2–3 as taxes ramp, and hard-sunsetting strictly to **£0.00** from Year 4 onwards), the cumulative peak Track B stock is tightly bounded.

Every **+100bps (+1.00pp)** permanent rise in sovereign financing rates adds exactly **£0.10bn/yr per £10bn of outstanding Track B stock** to Pre-Tax PSCBD until post-Year-4 current budget surpluses extinguish the bridge — an exposure of ~+£0.15bn to +£0.45bn/yr under +100bps to +250bps shocks that both **Portfolio A+** (-£2.05bn Year 5 surplus) and **Portfolio B** (-£0.95bn Year 5 surplus) absorb comfortably while accelerating bridge retirement.

### 5.2.2 Channel 2 — Zero-CPO S.11001 Split-Spec SPTSA 40-Year & 50-Year PWLB Annuity Resilience (Real vs. Nominal Financing)

The single most consequential interest-rate sensitivity across the 50-year horizon is the amortisation threshold of RP-2's **£84.72bn** S.11001 Split-Spec SPTSA capital build (**£83,059/bed** blended across 1.02 million beds, **£3.2bn/yr** stabilised NOI after £863.78/bed sinking fund = **3.78% Yield-on-Cost** plus £209.5m/yr summer surplus and 40 bps NLF consolidation margin, peaking at **£75.2bn** PWLB debt in Year 10 and amortising to **£0.0bn** by Year 50). For a level-payment self-amortising PWLB loan over tenor $N$ years at effective interest rate $r$, the minimum Yield-on-Cost required to pay both interest and 100% of principal to **£0.0bn** by year $N$ is $A(r, N) = r / (1 - (1 + r)^{-N})$:

1. **Baseline Locked Real Rail ($r = 2.45\%$, $N = 40\text{--}50$ years):** At $r = 2.45\%$, $A(2.45\%, 40) = \mathbf{3.95\%}$ and $A(2.45\%, 50) = \mathbf{3.49\%}$. Combining Split-Spec SPTSA's **3.78%** core rental NOI with £209.5m/yr summer surplus (+0.25% YoC) and 40 bps NLF consolidation margin clears full 40-to-50-year self-amortisation cleanly, retiring all £75.2bn of Year 10 peak debt to **£0.0bn** by Year 50.
2. **+100bps to +150bps Real Rate Shocks & Real-vs.-Nominal Matching:** Because SPTSA rents (£127.50/wk National; £172.50/wk London) are CPIH-indexed in constant 2026 real prices, matching Track A SPTSA borrowing to **CPI-linked Index-Linked Gilts** or 50-year PWLB maturities preserves full self-amortisation across live ~2.5%–3.0% real sovereign yields (even when live November 2026 10-year nominal gilt yields sit near ~5.20% nominal). Only under an unhedged fixed-nominal-rent stress test against unindexed nominal debt would refinancing spread risk bind — reinforcing RP-4's mandate to pair inflation-linked student housing cash flows with real/index-linked DMO funding rails.

### 5.2.3 Channel 3 — RP-2 Floating PES (2025) 09 Convergence & ONS Section 5.4 Insulation

As ultra-low 2016–2021 UK gilt years roll out of HM Treasury's backward-looking 10-year rolling average, the statutory PES nominal financial-instruments discount rate will inevitably migrate upward from **2.45% nominal** toward **3.50%–4.50% nominal** over the next decade. Under legacy Plan 2 or Plan 5 loans, that convergence triggers violent accounting revaluations and widens DfE–ONS RAB divergence. Under RP-2 Layer 3 (**REF-FREM-40**), because contractual loan interest floats automatically at the annual HM Treasury PES nominal rate, two structural protections hold simultaneously:

- **Existing Loan Book (Zero PSNB Shock):** Under **ONS *Student loans in the public sector finances: a methodological guide* Section 5.4** and **ESA 2010 para 6.61** (OBR October 2026), routine annual PES nominal resets on existing floating-rate loans score strictly as **balance-sheet revaluations (PSNFL only; £0.0bn PSNB impact)**, mirroring HM Treasury CBG 2026–27 RAME ringfencing (zero RDEL hit) while keeping DfE FReM fair value and ONS Modified Loan Balance locked at an exact **0.00pp gap**.
- **New Entrant Cohorts & Sovereign Carry Spread:** For surviving full repayers (predominantly lifetime earnings Deciles 6–10), floating interest equal to the PES discount rate keeps RAB exactly at **0.00%** at every PES rate level. For lower- and middle-decile borrowers who hit the 40-year write-off before repaying in full, higher floating nominal interest increases nominal write-offs modestly without changing annual 9% income-contingent repayments — while reducing the economic carry spread between HM Treasury's live gilt issuance cost (~5.20% nominal) and student loan interest receipts as PES converges upward.

### 5.2.4 Channel 4 — RP-3 Mortgage Arrears ICR Discount-Rate Sensitivity

For RP-3 (**20,000 severe-arrears borrowers/yr**, £6,300 mean advance, £0.1bn/yr gross lending), the Project DELTA Fiscal Model v0.4.1 already locks a direct dual-rate comparison quantifying valuation sensitivity. Shifting discount valuation from **2.45% nominal PES (2025) 09** (which yields **77.0% PV Recovery**, **23.0% PES FReM RAB**, **£40.3m/cohort** total PV financial gap plus admin/servicing, and a **10.3%** break-even TA prevention hurdle against MHCLG RO4's £19,500 1-year whole-of-government net TA cost) upward to the steeper **Green Book October 2026 real STPR curve (3.00% / 2.50% real)** lowers PV Recovery by 13.0pp to **64.0%**, increases the PV gap plus admin/servicing by **+£14.9m/cohort** to **£55.2m**, and raises the break-even TA prevention hurdle by 3.9pp to **14.2%**. Because gross RP-3 lending is only **£0.1bn/yr**, even a +250bps sovereign rate shift alters consolidated national PSCBD/PSNI by less than **£0.02bn/yr** — making RP-3 virtually immune to macro yield shocks while retaining a remarkably low (<15%) homelessness prevention break-even bar.

Table 5.2 consolidates all four sovereign financing-rate and valuation-convergence stress channels.

### Table 5.2: Sovereign Financing-Rate & Valuation-Curve Stress-Test Matrix (+100bps to +250bps and Real vs. Nominal Carry Audit)

| Transmission Channel | Locked v0.4.1 Baseline Anchor | +100bps Rate Shock | +150bps Rate Shock | +250bps / Live ~5.20% Nominal Benchmark | Structural Mitigation & Governance Control |
|---|---|---|---|---|---|
| **Track B Bridge Debt Service (PSCBD)** | £10.4bn Yr 1 (Portfolio A+) / £10.2bn (Portfolio B); hard sunset **£0.00 Yr 4+** | +£0.10bn/yr per £10bn bridge stock (~+£0.15bn–£0.25bn Yr 5) | +£0.15bn/yr per £10bn bridge stock | ~+£0.38bn–£0.63bn Yr 5 (absorbed cleanly inside Portfolio A+ -£2.05bn & Portfolio B -£0.95bn surpluses) | Automatic Track B retirement from Yr 4+ surpluses; UK leads insulate against full +250bps rate spikes. |
| **SPTSA PWLB Self-Amortisation (Split-Spec S.11001: £83,059/bed)** | 2.45% PWLB → **3.49%** 50-yr / **3.95%** 40-yr annuity (**£0.0bn** Yr 50 debt) | 3.78% core YoC + £209.5m summer surplus + 40 bps NLF cover holds across real curve | 50-yr PWLB / CPI-linked Index-Linked Gilts preserve full amortisation | Live ~5.20% **nominal** gilt implies ~2.5%–3.0% **real** yield vs. real CPIH-indexed SPTSA NOI (real rail stays self-amortising) | Match Track A SPTSA borrowing to CPI-linked Index-Linked Gilts or 50-yr PWLB maturity; never freeze SPTSA rents in nominal terms against nominal debt. |
| **RP-2 Student Loans (Floating PES Rail)** | **2.45% nominal PES (2025) 09**; **0.00pp** DfE–ONS gap; **29.50%** RAB | Routine PES reset scores **£0.0bn PSNB** (ONS Sec. 5.4 / ESA 2010 para 6.61); **0.00pp** gap preserved | Same zero-PSNB revaluation rule; full-repayer RAB remains **0.00%** | Narrowing PES–gilt spread reduces sovereign economic carry cost as 10-yr rolling PES drifts toward live gilts | Floating PES lock eliminates arbitrary Plan 2/5 RAME whiplash while preserving permanent DfE–ONS alignment. |
| **RP-3 Mortgage Arrears ICR (£0.1bn/yr Gross)** | **2.45% nominal PES**: **77.0%** PV Rec. / **£40.3m** gap / **10.3%** TA hurdle | Negligible macro budget impact (<£0.01bn/yr) | Quarantined STPR (3.0%/2.5% real) proxy: **64.0%** PV Rec. / **£55.2m** gap / **14.2%** TA hurdle | Macro fiscal impact remains <£0.02bn/yr; break-even prevention hurdle stays below 15% | Small gross lending footprint (£0.1bn/yr) insulates Exchequer completely from sovereign rate volatility. |

*Source & Provenance [A/B/C]: Exact annuity hurdles calculated from standard level-payment formula $A(r,N) = r / (1 - (1+r)^{-N})$ applied to locked v0.4.1 Split-Spec S.11001 SPTSA (£83,059/bed; £84.72bn) and locked v0.4.1 RP-2/RP-3 outputs.*

---

## 5.3 Pillar-Level Scope, Cost-Overrun & Policy-Option Sensitivities (RP-1, RP-2 & RP-3)

Beyond macro tax and interest shocks, HM Treasury spending teams routinely test each policy pillar against operational cost overruns, legislative scope choices, and caseload drift. Project DELTA v0.4.1 locks an audited cross-pillar sensitivity register directly from its upstream engines so Chancellors can quantify every trade-off in advance without altering core accounting identities.

### 5.3.1 RP-1 Universal Credit Perimeter & Scope Sensitivities

- **OBR October 2026 UC Revisions Memo (+£0.30bn):** While RP-1's baseline reconciles with **£0.00bn unallocated residual** to DWP's **£87.65bn** 2026/27 GB UC forecast (6.7m paid households × £1,090/month × 12 = £87.636bn), OBR October 2026 Table 5.6 includes a **+£0.30bn** UC revisions memo implying **£87.95bn**. Because RP-1's net marginal spending subtracts replaced statutory allowances symmetrically, modest baseline forecast revisions that move both gross needs and replaced allowances together have minimal net marginal PSCBD impact; however, an unmitigated caseload surge scales net marginal RP-1 PSCBD proportionally to total paid households relative to the 6.70 million baseline (scaling Ledger 2 prevention pathways symmetrically).
- **Component 4 Filtered Child School Bus Pass Age-Band Sensitivity (Ages 5–15 vs. 5–18 Lead):** Under RP-1's lead specification covering ages 5–18 (76% age share × 72.2% net of existing Zip, Scottish U22, and Greater Manchester OurPass schemes = **2,935,652** eligible passes at £320/yr = **£0.94bn**), total Component 4 Transport stands at **£9.48bn** (displayed as £9.5bn). Narrowing child bus passes to statutory compulsory school age **5–15** reduces Component 4 modestly by **-£0.12bn/yr** to **£9.36bn** — confirming that post-16 educational mobility for UC families costs just £120m/yr across Great Britain.
- **High-Basket Upside Option (£66/wk vs. £60.00/wk Active Basket):** Raising RP-1's active subsistence basket from the locked **£60.00/wk** lead tier toward a **£66/wk** upper tier is explicitly gated in the 2026 Tax Registry on activating **Portfolio A+** (**+£3.20bn/yr** mature net via Portfolio A+ DST & Aviation Reserve, lifting mature revenue to **£30.70bn**), preventing any unfinanced basket creep.

### 5.3.2 RP-2 Higher Education Alternatives & Strictly Non-CPO PBSA Cost Sensitivities

RP-2's locked Table 3C and Table 4A quantify seven major policy-design and construction-cost sensitivities directly inside the unified 75,000-borrower, 14-subject LEO 2023–24 cohort and 50-year PWLB engine:

1. **Loan Term & Threshold Indexation Alternatives (vs. Layer 3 REF-FREM-40 Lead: £7.94bn Total Subsidy, 29.50% RAB):**
   - *REF-FREM-SPA (Upper-Bound Sensitivity: State Pension Age 68 Locked at Course Entry):* Reduces unified PES FReM RAB to **25.71%** and cohort RAB outlay to **£4.39bn** (Total Core HE Subsidy **£7.16bn**, Non-GraT tax bill **£3.33bn / £91/adult**), saving **-£0.59bn/cohort** relative to REF-FREM-40 — explicitly earmarked for discussion as ages 60+ preventative NHS and occupational healthcare co-investment.
   - *REF-FREM-35 (Lower-Bound Sensitivity: 35-Year Write-Off Tail):* Raises unified PES FReM RAB to **33.35%** and cohort RAB outlay to **£5.69bn** (Total Subsidy **£8.46bn**, **+£0.74bn/cohort** vs. lead; Non-GraT **£3.94bn / £108/adult**).
   - *AWE Threshold Indexation (+1.2%/yr Real — Ending Real Fiscal Drag on 40-Yr Arm):* Raises unified PES FReM RAB by +10.32pp to **39.82%** and cohort RAB outlay to **£6.97bn** (Total Subsidy **£9.75bn**, **+£1.81bn/cohort** vs. lead; Non-GraT **£4.53bn / £124/adult**) — demonstrating transparently why ending real threshold fiscal drag requires £1.8bn/cohort in additional Exchequer funding.
2. **University Teaching Grant Architecture (Choice A vs. Choice B Lead vs. Choice C):**
   - *Choice A (Full 14-Subject Grants — £4.06bn Direct Grants, Capped Non-Priority Fees):* Lowers mean debt to **£36,668** and RAB to **27.73%** (£4.58bn RAB outlay), closing 100% of universities' domestic TRAC deficit (£0.00 residual) at a Total Core HE Subsidy of **£8.64bn** (**+£0.70bn/cohort** net cost vs. Choice B; requires **+£1.29bn** extra upfront PSCBD Direct Uni Grants, partially offset by -£0.59bn lower D.99 RAB).
   - *Choice C (Capped Non-Priority Fees Without Non-Priority Grants — £2.77bn Grants):* Cuts Total Core HE Subsidy by **-£0.59bn/cohort** to **£7.35bn**, but leaves an unsustainable **-£1.29bn/cohort** unpaid domestic TRAC deficit on English universities — explaining why RP-2 rejects Choice C in favour of Choice B's full TRAC solvency.
3. **GraT / Non-GraT Taxpayer Incidence Sensitivity (Badge [C]):** Holding Layer 3 Core HE Subsidy fixed at **£7.94bn** across **36.5m UK Non-GraT adults** (32.9% of UK adults 16+ hold RQF Level 6+ qualifications; constructed central core household tax share $\alpha_{\text{gen}}$ = 53.5% GraT [Income Tax 59.5%, Emp NICs 50.3%, VAT 43.6%] / 46.5% Non-GraT), varying the Non-GraT tax share across its empirical HMRC/LFS confidence band (**42.9% Low** → **46.5% Central** → **51.2% High**) moves the static Non-GraT tax bill narrowly from **£3.41bn (£93/adult)** to **£3.69bn (£101/adult)** and **£4.06bn (£111/adult)**.
4. **Strictly Non-CPO SPTSA Land & Construction Cost Overruns (Table 4A):** If zero surplus public/NHS/LA land is available and the Public Trust purchases private sites on the open market (**Pathway 4: Voluntary Open-Market Brownfield @ £103,000/bed**, **+24.0%** above the v0.4.1 Split-Spec SPTSA lead of £83,059/bed), 1.02m-bed CapEx rises by **+£20.3bn** (from £84.72bn to **£105.06bn**), Year 10 peak PWLB debt climbs by **+£20.3bn** (from £75.2bn to **£95.5bn**), yet closing debt still retires to **£0.0bn by Year 50** via a modest GLA grant or 45–50-year tenor. Conversely, achieving **Pathway 1a (Low-Rise <18m Campus MMC Floor @ £70,990/bed)** trims CapEx by **-£12.3bn** to **£72.41bn** and cuts peak Year 10 PWLB debt to **£58.8bn** (Year 10 PBSA PSCBD **-£2.5bn**).

### 5.3.3 RP-3 Mortgage Arrears Severe-Recession Caseload Sensitivity

Under a severe housing-market downturn or mortgage-refinancing shock that expands severe arrears (>10% / court-claim threshold) by **+75%** from RP-3's **20,000-borrower/yr** lead cohort to the locked **35,000-borrower/yr upper sensitivity**, annual gross lending scales linearly from ~£126m (**£0.1bn/yr**) to **~£220.5m** (~£0.2bn/yr), and total PV financial gap plus origination and servicing (at 2.45% nominal PES) scales from **£40.3m/cohort** to roughly **£70.5m/cohort** — an incremental fiscal exposure of just **~£0.03bn/yr**, confirming that RP-3 acts as a high-leverage automatic stabiliser with negligible Exchequer downside risk.

Table 5.3 compiles the complete cross-pillar sensitivity register across RP-1, RP-2, and RP-3.

### Table 5.3: Cross-Pillar Policy-Option, Cost-Overrun & Caseload Sensitivity Register (RP-1, RP-2 & RP-3 Locked v0.4.1 Bounds)

| Pillar | Sensitivity / Explored Alternative | Parameter Shift vs. Lead v0.4.1 | Key Fiscal Impact vs. Lead | Balance-Sheet / Policy Verdict | Badge |
|---|---|---|---|---|:---:|
| **RP-1** | **OBR Oct 2026 UC Revisions Memo** | Official UC baseline **£87.95bn** (+£0.30bn vs. DWP £87.65bn) | £0.00bn perimeter residual preserved; minimal net marginal shift | Matched subtraction insulates Ledger 1 from baseline level revisions. | [A] |
| **RP-1** | **Comp 4 School Bus Passes (Ages 5–15 vs. 5–18)** | Restrict passes to ages 5–15 (vs. 2,935,652 ages 5–18 lead) | **-£0.12bn/yr** PSCBD (Comp 4 £9.36bn vs. £9.48bn) | Retaining ages 16–18 mobility costs just £120m/yr across GB. | [B] |
| **RP-2** | **REF-FREM-SPA (Upper-Bound Write-Off)** | Lock write-off at SPA 68 at entry (vs. 40-yr write-off) | **-£0.59bn/cohort** D.99 PSNI (RAB 26.14% vs. 29.50%; Subsidy £7.35bn) | Earmarked for discussion as ages 60+ preventative NHS/occupational health co-investment. | [C] |
| **RP-2** | **REF-FREM-35 (Lower-Bound Write-Off)** | Shorten write-off tail to 35 years (vs. 40-yr lead) | **+£0.76bn/cohort** D.99 PSNI (RAB 33.85%; Subsidy £8.70bn) | Moderate fiscal cost; raises Non-GraT bill from £101 to £111/adult. | [C] |
| **RP-2** | **AWE Threshold Indexation (+1.2%/yr Real)** | Index repayment threshold to AWE rather than RPI | **+£1.81bn/cohort** D.99 PSNI (RAB 39.82%; Subsidy £9.75bn) | Quantifies true fiscal cost of eliminating real graduate fiscal drag. | [C] |
| **RP-2** | **Choice A (Full 14-Subject Uni Grants)** | £4.06bn Direct Uni Grants + capped non-priority fees | **+£0.70bn/cohort** net (+£1.29bn PSCBD grants; -£0.59bn D.99 RAB) | £0.00 domestic TRAC deficit; shifts £1.29bn upfront onto PSCBD Stability Rule. | [B/C] |
| **RP-2** | **Choice C (Capped Fees w/o Grants)** | £2.77bn Grants + capped non-priority fees | **-£0.59bn/cohort** Exchequer (Total Subsidy £7.35bn) | Rejected: leaves **-£1.29bn/cohort** unpaid domestic TRAC deficit on universities. | [B/C] |
| **RP-2** | **PBSA Pathway 4 (Voluntary Open-Market Brownfield)** | **£103,000/bed** (+24.0% vs. £83,059/bed Split-Spec lead; zero public land) | **+£20.3bn** CapEx (£105.06bn); **+£20.3bn** Yr 10 debt (£95.5bn); Yr 10 PSCBD -£1.6bn | Still clears 2.45% PWLB interest (3.79% YoC) and hits **£0.0bn** Yr 50 debt via modest GLA grant / 45–50yr tenor. | [B/C] |
| **RP-2** | **PBSA Pathway 1a (Campus <18m MMC Floor)** | **£70,990/bed** (-14.5% vs. £83,059/bed Split-Spec lead; peppercorn land) | **-£12.3bn** CapEx (£72.41bn); **-£16.4bn** Yr 10 debt (£58.8bn); Yr 10 PSCBD -£2.5bn | 5.50% YoC; accelerates debt paydown well ahead of Year 50. | [B/C] |
| **RP-3** | **Upper Severe-Arrears Recession Cohort** | **35,000** borrowers/yr (+75% vs. 20,000 lead; £6,300 advance) | Gross lending **~£0.2bn/yr** (+£0.1bn); PV gap **~£70.5m/cohort** (+£30.2m) | High-leverage recession stabiliser with negligible (~£0.03bn/yr) Exchequer downside. | [B/C] |

*Source & Provenance: Compiled directly from locked Project DELTA Fiscal Model v0.4.1 Tables 2A, 2B, 3C, 4A, and 5.*

---

# 6. Cross-Pillar Synergy Audit, Quarantined Ledger 2 Conditional Prevention Pathways & Unaggregated Civic-Capacity Analysis

## 6.1 Mechanical Cross-Pillar Interactions, Mechanical VAT Net Drag & Devolved Barnett Consequential Governance

Most multi-department reform agendas either commit the fallacy of **additive blindness** (ignoring genuine operational interactions across co-deployed programmes) or succumb to **synergy inflation** (inventing multi-billion-pound "joined-up government savings" to close budget gaps). Project DELTA steers cleanly between both traps inside the fiscal reconciler by distinguishing strictly between: (a) **two verified mechanical cross-pillar interactions** scored inside Ledger 1; (b) **two isolated Exchequer memos** (Mechanical VAT Net Drag and Devolved Barnett Consequentials) kept strictly off the Stability Rule balance line; and (c) **conditional downstream prevention pathways** quarantined entirely inside Ledger 2.

### 6.1.1 The Standalone vs. Joint DELTA Programme Reconciliation

Inside the fiscal reconciler, the Cross-Pillar Interaction Engine compares the naive sum of standalone Year 10 pre-tax PSNB outlays ($\text{PSNB}_{10}^{\text{RP1}} + \text{PSNB}_{10}^{\text{RP2}} + \text{PSNB}_{10}^{\text{RP3}}$) against the joint Project DELTA Exchequer requirement ($\text{PSNB}_{10}^{\text{Joint}} = \sum_{k=1}^{3} \text{PSNB}_{10}^{\text{RP}k} + I_{10}^{\text{mech}}$), where the mechanical cross-pillar interaction term $I_t^{\text{mech}} \le 0$ at every year $t \in \{1, \dots, 50\}$ captures strictly two non-speculative engineering links:

$$I_t^{\text{mech}} = -\left[\frac{B_t^{\text{PBSA}} \cdot \max\!\left(0,\; u_{\text{T1,PRS}} - u_{\text{T3,PBSA}}\right)}{10^9} \cdot \phi_t^{\text{SF}} + 0.15 \cdot \left(A_{\text{upfront}}^{\text{RP3}} + S_{\text{steady}}^{\text{RP3}}\right) \cdot \phi_t^{\text{Mort}}\right]$$

1. **Mechanical Interaction A — Dynamic S.11001 SPTSA Utility-Grant Synergy (RP-2 SPTSA × RP-2 Student Utilities):** In Project DELTA, student utility grants are calibrated to physical dwelling energy efficiency (Tenure-EPC thermal bands). As cumulative active S.11001 SPTSA beds $B_t^{\text{PBSA}}$ roll out from **150,000 beds** in Year 1 to **603,000 beds** in Year 5 and **1,020,000 beds** in Years 9–50, students transition physically out of poorly insulated Tenure 1 Private Rented Sector (PRS) HMOs (predominantly EPC Bands D/E) into modern, high-efficiency Tenure 3 Band A/B SPTSA halls. Because unit heating and utility requirements per bed are mechanically lower in Band A/B SPTSA than in EPC D/E PRS HMOs ($u_{\text{T1,PRS}} - u_{\text{T3,PBSA}} > 0$), annual student utility grant outlays in PSCBD decline mechanically in direct proportion to active SPTSA bed stock. Unlike behavioural prevention forecasts, this saving depends solely on building physics and statutory grant schedules — zero behavioural assumptions required.
2. **Mechanical Interaction B — Shared ICR Collection & Administration Platform (RP-1/RP-2 × RP-3):** Rather than commissioning an isolated IT and payroll-collection rail for RP-3's 20,000 annual mortgage-arrears borrowers, RP-3 shares Project DELTA's unified HMRC/SLC Income-Contingent Repayment (ICR) platform alongside RP-2 student loans and RP-1 Component 6B appliance micro-loans. This shared fixed infrastructure saves strictly **15%** of RP-3's upfront administration (**£5.0m/yr** base → **£0.75m/yr** upfront saving) and steady-state ongoing servicing overhead (**£6.4m/cohort** PV base). Quantitatively, this interaction is modest (measured in single-digit £millions rather than £billions) — illustrating Project DELTA's deliberate refusal to pad Ledger 1 with inflated "shared-services efficiency" claims.

### 6.1.2 Isolated Exchequer Memo 1: Mechanical VAT Net of Financing Drag (-£1.1bn → -£1.7bn/yr)

When £23.1bn/yr of net marginal subsistence, energy, circular clothing, and mobility transfers are paid to 6.7 million low-income UC households with near-100% marginal propensity to consume domestic essentials — funded by £29.6bn–£30.7bn of taxes drawn from top-quintile capital gains, pension tax relief, >£2m property, banking profits, and corporate share buybacks (which carry substantially lower short-run marginal propensities to consume domestic standard-rated goods) — the composition shift mechanically generates higher net VAT receipts.

Inside the RP-1 Universal Credit model and the fiscal reconciler, this **Mechanical VAT Net of Financing Drag** is calculated explicitly net of the consumption drag imposed by upper-quintile tax funding, scaling along RP-1's operational phase-in curve ([0.65, 0.85, 0.95, 1.00...]) from **-£1.1bn** in Year 1 to **-£1.7bn/yr** across Years 5 through 50. Even though the OBR routinely scores indirect-tax VAT feedback on major welfare and fiscal packages, Project DELTA enforces a stricter standard under **Fiscal Integrity Rule #5**: Mechanical VAT Net Drag is **never subtracted from Pre-Tax PSCBD** and **never counted toward Stability Rule compliance**. Instead, it sits quarantined in the rightmost memo column of Table 1.1 as an explicit uncredited upside buffer — capable, in real-world outturns, of offsetting more than half of even an extreme -10% behavioural tax yield shock.

### 6.1.3 Explicit UK RDEL Barnett Consequentials Scored Inside Ledger 1 PSCBD (Model v0.4.1)

Constitutional fiscal accuracy requires scoring devolved Statement of Funding Policy consequentials directly inside the UK current budget rather than relegating RDEL consequentials to an unfinanced footnote. Across Project DELTA's three pillars in v0.4.1:

- **RP-1 (Universal Credit & Subsistence Floor):** Operates across Great Britain (6.7m paid GB households; Northern Ireland parity governed via standard UK–NI welfare funding arrangements).
- **RP-2 (Higher Education Finance & S.11001 SPTSA):** Higher education RDEL grants are devolved; v0.4.1 scores **+19.86% explicit UK RDEL Barnett consequentials** directly inside consolidated Ledger 1 PSCBD (**+£0.7bn Yr 1; +£1.01bn / +£1.0bn Yr 5; +£1.0bn Yr 10–50** across Choice B Direct University Grants +£0.382bn, net student living, utility, and Rail 1 Starter Pack grants +£0.630bn [including +£0.032bn on Rail 1], and Option T1-B admin +£0.003bn). By contrast, England's student-loan RAME savings and S.11001 PWLB capital outlays sit strictly outside Barnett (**£0.00 negative clawback**; Scotland, Wales, and Northern Ireland gain statutory opt-in PWLB access alongside Legislative Consent Motions for the summer planning clause).
- **RP-3 (Mortgage Arrears ICR Liquidity):** Pre-verified inside the fiscal reconciler, RP-3's £5.0m/yr upfront RDEL origination admin generates a negligible £0.99m/yr (neg, or £2.26m/yr / neg including steady-state servicing) Barnett consequential even on an England-only basis, while its £0.126bn/yr ICR loan outlays (£0.097bn F.4 + £0.029bn D.99 RAME) sit strictly outside Barnett (£0.00 clawback; devolved opt-in available).

Table 6.1 summarises all four mechanical interaction, Barnett, and isolated Exchequer memo channels.

### Table 6.1: Mechanical Cross-Pillar Interactions, Explicit UK RDEL Barnett & Isolated Exchequer Memo Architecture (Consolidated Fiscal Model)

| Channel / Memo | Pillar Link | Mathematical Mechanism / Locked Magnitude | Ledger 1 Stability Rule Treatment | Governance Purpose | Badge |
|---|---|---|---|---|:---:|
| **Mechanical Interaction A: Dynamic SPTSA Utility Synergy** | RP-2 SPTSA × RP-2 Student Utilities | $B_t^{\text{PBSA}} \cdot (u_{\text{T1,PRS}} - u_{\text{T3,PBSA}}) \cdot \phi_t^{\text{SF}}$; scales dynamically across 150k (Yr 1) → 603k (Yr 5) → 1.02m beds (Yr 9–50) | **Scored inside Ledger 1 PSCBD** (pure building-physics & statutory-grant identity) | Captures real EPC D/E HMO → Band A/B SPTSA thermal utility reduction without behavioural speculation. | [B/C] |
| **Mechanical Interaction B: Shared ICR Collection Platform** | RP-1/RP-2 × RP-3 Mortgage Arrears | **15%** saving on RP-3 upfront admin (£5.0m/yr base → £0.75m/yr) and steady-state ongoing servicing (£6.4m/cohort PV base) | **Scored inside Ledger 1 PSCBD** (shared HMRC/SLC fixed IT rail) | Avoids duplicate ICR collection architecture while refusing to inflate macro synergy claims. | [C] |
| **Explicit UK RDEL Barnett Consequentials (19.86%)** | RP-2 England RDEL Grants (+ RP-3 neg check) | **+£0.7bn** (Yr 1) → **+£1.01bn (+1.0)** (Yr 5) → **+£1.0bn** (Yr 10–50); RP-3 admin Barnett = £0.99m/yr (neg); £0.00 clawback on RAME | **Scored directly inside Ledger 1 PSCBD** (Table 1 & Table 1A) | Full UK-wide Statement of Funding Policy compliance; drives promotion of Portfolio A+ & Portfolio B. | [A/C] |
| **Isolated Memo: Mechanical VAT Net of Financing Drag** | RP-1 UC Consumption × RP-4 Tax Funding | **-£1.1bn** (Yr 1) scaling to **-£1.7bn/yr** (Yrs 5–50), strictly net of upper-quintile tax consumption drag | **STRICTLY EXCLUDED from Ledger 1 Stability Rule** (isolated on Table 1.1 memo column) | Preserves conservative OBR-ready funding floor while documenting true uncredited indirect-tax cushion. | [C] |

*Source & Provenance: Direct audit of the fiscal reconciler and locked Project DELTA Fiscal Model v0.4.1 outputs.*

---

## 6.2 Quarantined Ledger 2: Conditional Prevention Pathways, MHCLG RO4 £2.93bn Ceiling & Empirical Break-Even Hurdles

One of the sharpest institutional debates in contemporary UK public finance concerns **preventative public spending**. Ending deep material destitution among 6.7 million UC households (RP-1), eliminating sub-standard student PRS crowding and university teaching insolvency (RP-2), and preventing severe-arrears home repossessions (RP-3) unambiguously lower downstream demand on emergency NHS wards, HMCTS courts and policing, Local Authority Temporary Accommodation, and long-term unemployment benefits. Yet HM Treasury and the OBR rightly refuse to certify speculative downstream savings as upfront cash funding because causal attribution lags are long, departmental savings are frequently absorbed by unmet latent demand ("woodwork effects"), and overlapping pillars risk double-crediting the same avoided crisis.

Project DELTA resolves this institutional deadlock permanently via **Ledger 2**: every conditional prevention pathway is modelled transparently using explicit maturity curves and hard empirical ceilings, reported alongside Ledger 1 to inform multi-year Spending Reviews and Green Book social value appraisal, and assigned an immutable **£0.0bn Ledger 1 funding credit**.

### 6.2.1 Formula-Driven Maturity Curves & the Hard MHCLG RO4 £2.93bn TA Non-Duplication Ceiling

Inside the fiscal reconciler, Ledger 2 models five distinct downstream fiscal channels across Years 1, 5, 10, 15, 20, 25, and 50 using explicit exponential saturation curves (for near-to-medium-term health, justice, homelessness, and labour-market effects) and a delayed logistic curve (for intergenerational child-poverty lifecycle returns maturing as children reach adult employment):

- **NHS Avoidable Spending:** Exponential saturation $m_{\text{NHS}}(t) = 1 - e^{-t/8.0}$ (reaching 46% of mature impact by Year 5, 71% by Year 10, and 92% by Year 20).
- **HMCTS Justice & Policing:** Exponential saturation $m_{\text{just}}(t) = 1 - e^{-t/7.0}$ (reaching 51% by Year 5 and 76% by Year 10).
- **Local Authority Temporary Accommodation (TA) Homelessness:** Exponential saturation $m_{\text{TA}}(t) = 1 - e^{-t/6.0}$, subject to a **hard cross-pillar statutory cap** preventing combined RP-1 (housing security) and RP-3 (mortgage arrears ICR) TA savings from ever exceeding **MHCLG's RO4 £2.93bn** national English TA spending perimeter across *any* scenario $s \in \{\text{Low}, \text{Central}, \text{High}\}$:
  $$\text{TA}_{\text{saved},t}^{(s)} = \min\!\left(£2.93\text{bn},\; \mu^{(s)} \cdot \text{TA}_{\text{raw},t}\right)$$
- **Voluntary Employment Hub Re-Employment (Tax & DWP Flows):** Exponential saturation $m_{\text{lab}}(t) = 1 - e^{-t/5.5}$ (the fastest-maturing channel, reaching 60% by Year 5 and 84% by Year 10 as RP-1 Component 7A voluntary hubs reduce friction into work).
- **Child-Poverty Intergenerational Lifecycle Returns:** Logistic maturity curve $m_{\text{child}}(t) = \frac{1}{1 + e^{-0.22(t - 16.0)}}$, deliberately near-zero during Years 1–5 (inflection point at **Year 16** as cohorts lifted out of destitution enter adult productivity and taxpaying years).

### 6.2.2 Locked Ledger 2 Multi-Horizon Trajectory (Uncredited Fiscal Upside)

Table 6.2 reproduces the exact locked Ledger 2 outputs verbatim from *DELTA_v0.4.1_Locked_Tables.md* Table 6 alongside their implied ratio to Pre-Tax PSCBD under active UK lead Portfolio A+ — demonstrating the scale of potential *uncredited* long-term fiscal upside without ever treating a single pound of it as a funding assumption.

### Table 6.2: Quarantined Ledger 2 Conditional Prevention Pathways Across Years 1–50 (Low, Central & High; Capped <= £2.93bn MHCLG RO4 TA Ceiling; £0.0bn Ledger 1 Credit)

**Sign convention:** Positive (+) increases public sector borrowing or debt; negative (-) reduces borrowing or debt (surplus or saving). All figures in £ billion, constant 2026 prices unless stated.

| Horizon Year | Conditional Low (£bn) | Conditional Central (£bn) | Conditional High (£bn) | Capped High TA Component (£bn) | Central Share of Pre-Tax PSCBD (%) | Credited in Ledger 1 (£bn) | Badge |
|---|---:|---:|---:|---:|---:|---:|:---:|
| Year 1 | -0.6 | -1.8 | -2.7 | 0.44 | 9.6 | 0.0 | [E] |
| Year 5 | -2.2 | -6.3 | -9.8 | 1.62 | 22.2 | 0.0 | [E] |
| Year 10 | -3.4 | -9.8 | -15.1 | 2.33 | 35.5 | 0.0 | [E] |
| Year 15 | -4.4 | -12.5 | -19.3 | 2.63 | 45.6 | 0.0 | [E] |
| Year 20 | -5.1 | -14.7 | -22.8 | 2.77 | 54.0 | 0.0 | [E] |
| Year 25 | -5.6 | -16.1 | -24.9 | 2.82 | 58.5 | 0.0 | [E] |
| Year 50 | -6.0 | -17.1 | -26.5 | 2.87 | 64.8 | 0.0 | [E] |

*Source & Provenance: Exact locked outputs from *DELTA_v0.4.1_Locked_Tables.md* Table 6 (Consolidated Fiscal Model). Central Pathway Share of Pre-Tax PSCBD computed directly against locked Portfolio A+ Pre-Tax PSCBD (+18.9 Yr 1; +28.6 Yr 5; +27.8 Yr 10; +27.6 Yr 15; +27.4 Yr 20; +27.7 Yr 25; +26.6 Yr 50). High TA component reaches 2.87 (£bn) at Year 50, strictly obeying the MHCLG RO4 £2.93bn English TA spending cap.*

Three fiscal-governance insights emerge from Table 6.2:

1. **Zero Solvency Dependence:** Project DELTA achieves full Year 5 Stability Rule compliance (-£2.05bn Portfolio A+; -£0.95bn Portfolio B) and permanent Year 10–50 PSNB surpluses (-£4.7bn to -£6.4bn under Portfolio A+; -£3.4bn to -£5.3bn under Portfolio B) even if **100% of Ledger 2 fails to materialise** (£0.0bn credited).
2. **Enormous Conditional Spending-Review Dividend:** Even under the conservative **Low pathway**, conditional downstream savings grow from **-£2.2bn/yr** in Year 5 to **-£3.4bn/yr** in Year 10 and **-£6.0bn/yr** by Year 50. Under the **Central pathway**, conditional savings reach **-£6.3bn/yr** in Year 5 (22.2% of Pre-Tax PSCBD), **-£9.8bn/yr** in Year 10 (35.5%), and **-£17.1bn/yr** by Year 50 (64.8%) — representing real future fiscal capacity that, once empirically verified in NHS, MHCLG, and HMRC outturn data at subsequent Spending Reviews, can be deployed to retire debt faster, expand adult FE funding, or trim marginal tax rates.
3. **Strict Cap Integrity:** Even under the most optimistic **High pathway** (-£26.5bn/yr at Year 50), the Temporary Accommodation savings sub-component asymptotes cleanly to **£2.87bn** — never breaching MHCLG RO4's **£2.93bn** ceiling.

### 6.2.3 Empirical Break-Even Hurdles & Dynamic Lifecycle Benchmarks (RP-3 & RP-2)

Rather than asking decision-makers to accept point-estimate prevention forecasts on faith, RP-4 pairs Ledger 2 with **reverse-engineered break-even prevention hurdles** and external empirical benchmarks:

- **RP-3 Mortgage Arrears ICR Break-Even Hurdles:** Because RP-3's total PV financial gap plus origination and ongoing servicing under **2.45% nominal PES (2025) 09** is just **£40.3m/cohort** across 20,000 severe-arrears households, RP-3 breaks even financially for the whole Exchequer if it prevents just **10.3%** of assisted households from entering a single year of Local Authority Temporary Accommodation (anchored to MHCLG 2025/26 RO4's **£19,500** 1-year whole-of-government net TA cost). Tested against stricter and longer-stay bounds, the PES financial break-even hurdle is **18.3%** against Local-Authority-only net TA cost (**£10,987**) and just **5.2%** against a modal 2-year family TA stay (**£39,000**). Under the quarantined Green Book October 2026 real STPR (3.00% / 2.50% real) economic CBA memo (£55.2m PV gap), the economic break-even hurdle is **14.2%**. Every one of these hurdles sits far below observed repossession-prevention rates for distressed borrowers entering court proceedings.
- **RP-2 Dynamic Lifetime Exchequer & Post-16 Parity Benchmarks:** While RP-2's static Ledger 1 Core HE Subsidy is **£7.94bn/cohort** (81.8% Graduate-Funded; £3.69bn or £101/adult static Non-GraT tax bill), **IFS June 2026 (RR1642)** demonstrates that on a dynamic lifetime basis **59%** of UK degrees generate a net Exchequer tax surplus (**+£75k** mean / **+£24k** median) versus **41%** net Exchequer loss — even before counting non-market NHS clinical, teaching, and R&D spillovers. Simultaneously, RP-4 preserves complete candour on **Upfront Post-16 Parity (IFS January 2026)**: upfront public investment stands at **£16,000** for FE-only learners and **£23,700** for FE plus average apprenticeships versus **£30,863** Plan 5 gross direct support (against a **-54%** real fall in adult classroom funding since 2010–11 and an unspent **£700m–£840m** Growth & Skills Levy surplus). Quarantining Ledger 2 upside creates a disciplined fiscal mechanism for future Spending Reviews to channel verified prevention dividends directly into closing that adult FE parity gap without unbalancing Ledger 1.

---

## 6.3 Unaggregated Non-Monetised Time-Poverty & Civic-Capacity Streams (Unaggregated Physical Hours)

Standard Treasury cost-benefit appraisals frequently succumb to **pseudo-monetisation**: multiplying saved household or volunteer hours by arbitrary shadow wage rates to manufacture billions of pounds in notional "welfare gains" that never appear in HMRC bank accounts. Project DELTA explicitly rejects pseudo-monetisation. Under **Fiscal Integrity Rule #5**, **Unaggregated Non-Monetised Time-Poverty & Civic-Capacity Streams** are measured strictly in **unaggregated physical hours per year**, never converted into GBP, and assigned **£0.0bn** Ledger 1 credit.

Table 6.3 locks the complete unaggregated civic-capacity physical-hours inventory from the Project DELTA Fiscal Model v0.4.1.

### Table 6.3: Unaggregated Non-Monetised Time-Poverty & Civic-Capacity Streams (Unaggregated Physical Hours; £0.0bn Ledger 1 Credit)

| Unaggregated Civic / Time-Poverty Stream | Low Bound (Million Hours / Yr) | Central Estimate (Million Hours / Yr) | High Bound (Million Hours / Yr) | Ledger 1 Fiscal Credit (£bn) | Operational Mechanism & Institutional Significance | Badge |
|---|---:|---:|---:|---:|---|:---:|
| **Household Coping, Budgeting & Welfare Administration Time** | **420** | **980** | **1,600** | **£0.0bn** | Eliminates constant crisis juggling across 6.7m UC households (food-bank queuing, utility prepayment top-up anxiety, LHA shortfall appeals, DWP sanction disputes), freeing cognitive bandwidth for parenting, health management, and voluntary re-employment. | [E] |
| **Food Bank & Voluntary Sector Volunteer / Paid Staff Effort** | **1.2** | **3.5** | **6.8** | **£0.0bn** | Releases millions of hours of charitable logistics, emergency parcel packing, and crisis triage back toward community-building, youth services, and specialist advocacy. | [E] |
| **MPs & Constituency Office Welfare / Housing Casework Hours** | **0.45** | **1.2** | **2.1** | **£0.0bn** | Relieves Parliamentary constituency offices of acute subsistence, UC error, and eviction-crisis fire-fighting — restoring legislative scrutiny and local economic development capacity across all 650 UK constituencies. | [E] |

*Source & Provenance: Exact locked outputs from the Project DELTA Fiscal Model v0.4.1 Table 7. Streams are strictly unaggregated across rows because household coping hours, voluntary-sector logistics hours, and parliamentary casework hours represent non-commensurable institutional capacities.*

Separating unaggregated civic-capacity streams into physical hours enforces intellectual discipline on both sides of the political divide: Treasury officials can verify immediately that zero shadow-wage hours are hiding inside the fiscal balance, while Parliamentarians and Select Committees can inspect directly the immense civic-capacity release — **980 million central household coping hours**, **3.5 million voluntary-sector hours**, and **1.2 million MP constituency casework hours** every year — generated by replacing crisis administration with a solvent, automated subsistence and housing floor.