# 5. Macroeconomic Shock & Stress-Testing Suite: Behavioural Tax Haircuts, Sovereign Yield Convergence & Structural Parameter Sensitivities

A fiscal framework that balances only under benign central assumptions is not a governance plan; it is a single-point forecast waiting to fracture on contact with the business cycle. In the live post-Autumn Budget 2026 environment — where baseline Stability Rule headroom stands at **£15bn (56% probability)**, baseline Investment Rule headroom stands at **£24bn (54% probability)**, 10-year nominal UK gilt yields trade near **~5.20% nominal**, and HMRC formally deferred its Ready Reckoner on **7 July 2026** pending an elasticity review — HM Treasury and OBR reviewers will inevitably test Project DELTA against severe downside shocks.

This section subjects the locked Project DELTA Fiscal Model v0.3.2 Ledger 1 envelope to a three-part stress-testing suite: (i) **behavioural tax-revenue shortfalls** and single-measure CGT concentration shocks; (ii) **+100bps to +250bps sovereign financing-rate and PES (2025) 09 convergence shocks** across Track B debt service, PBSA PWLB amortisation, and RP-2/RP-3 loan valuations; and (iii) **pillar-level parameter, cost-overrun, and policy-option sensitivities** spanning RP-1 caseload/age-band boundaries, RP-2 explored alternatives, strictly non-CPO PBSA brownfield costs, and RP-3 severe-arrears volume scaling.

---

## 5.1 Behavioural Tax Yield Shocks, Break-Even Margins & Single-Measure Concentration Risk

Every tax portfolio in the 2026 Tax Registry already absorbs substantial ex-ante behavioural discounting before reaching Ledger 1: **Portfolio A** discounts **£35.375bn** of static revenue by **£7.875bn** (**22.3%** blended haircut) to reach **£27.500bn** mature net; **Portfolio B** discounts **£37.125bn** static by **£7.525bn** (**20.3%** blended haircut) to reach **£29.600bn** mature net; and **Portfolio A+** discounts **£39.375bn** static by **£8.675bn** (**22.0%** blended haircut) to reach **£30.700bn** mature net.

To stress-test the Ledger 1 Year 5 Stability Rule against an environment in which HMRC's deferred Ready Reckoner review or an acute post-2026 asset-price downturn pushes real-world behavioural leakage materially *above* those already conservative 20%–25% haircuts, the tax model parameterises a uniform revenue stress scalar $\theta \in (0, 1]$ across all active measures. Applying a **-5% uniform shock** ($\theta = 0.95$) or a **-10% uniform shock** ($\theta = 0.90$) atop the central baseline equates to a severe cumulative **28.3% to 30.1% total haircut off static yields**.

### 5.1.1 Portfolio-by-Portfolio Stability Rule Resilience Under Uniform Yield Shocks

Evaluating Year 5 Post-Tax PSCBD against exact locked Pre-Tax PSCBD outturns (**£27.29bn** under Portfolio A, where £27.50bn tax yields -£0.21bn PSCBD; **£27.09bn** under Portfolio B, where £29.60bn tax yields -£2.51bn PSCBD, reflecting £0.20bn lower Track B gilt interest from faster Year 1–3 cash inflows) exposes a stark hierarchy of fiscal resilience:

- **Portfolio A (Zero Margin for Adverse Shocks; 99.2% Break-Even Yield):** Because the Fiscal-Rules Lean Option clears Year 5 current balance by exactly **-£0.21bn**, it requires **99.2%** of its modelled net yield to satisfy the Stability Rule without drawing on baseline headroom or memo offsets. Under a **-5% uniform yield shock** ($\theta = 0.95$, reducing mature receipts by **-£1.375bn** to **£26.125bn**), direct Year 5 Post-Tax PSCBD swings from -£0.21bn into a **+£1.17bn** current deficit (rising slightly further once higher Years 1–3 Track B bridge interest feeds back into PSCBD). Under a **-10% uniform shock** ($\theta = 0.90$, cutting mature receipts by **-£2.750bn** to **£24.750bn**), direct Year 5 Post-Tax PSCBD deteriorates to **+£2.54bn** (before secondary Track B interest feedback). Although RP-1's isolated Mechanical VAT Net Drag memo (**-£1.7bn/yr**) would cushion roughly two-thirds of a -10% shock in economic outturn, under Fiscal Integrity Rule #5 Ledger 1 refuses to count memo VAT toward Stability Rule compliance — proving that **Portfolio A operates at knife-edge tolerance**.
- **Portfolio B (Robust Shock Absorption; 91.5% Break-Even Yield):** Carrying a **-£2.51bn** Year 5 current-budget buffer, the Broad-Base Wealth & Fairness Option withstands up to an **8.5%** uniform revenue shortfall across all eight measures before breaching Year 5 current balance. Under a **-5% uniform shock** ($\theta = 0.95$, cutting receipts by **-£1.480bn** to **£28.120bn**), direct Year 5 Post-Tax PSCBD remains firmly in surplus at **-£1.03bn**, passing the Stability Rule with more than £1bn to spare. Only under an extreme **-10% uniform shock** ($\theta = 0.90$, cutting receipts by **-£2.960bn** to **£26.640bn**, equivalent to a **28.3%** cumulative haircut off static yields) does direct Year 5 Post-Tax PSCBD tip marginally positive at **+£0.45bn** — a modest gap that sits well inside a single quarter of cyclical noise and is dwarfed by the uncredited -£1.7bn/yr Mechanical VAT memo.
- **Portfolio A+ — Headroom & High-Basket Reserve (Full -10% Shock Immunity; 88.2% Break-Even Yield):** Appending **Portfolio A+ DST & Aviation Reserve** (+£3.20bn mature net; +£1.60bn Year 1 cash) lowers the Year 5 break-even threshold to **88.2%** and widens Year 5 Post-Tax PSCBD surplus to approximately **-£3.61bn**. Even under a full **-10% uniform behavioural yield shock** ($\theta = 0.90$, cutting mature receipts by **-£3.070bn** to **£27.630bn**, representing a **29.8%** cumulative haircut off £39.375bn static yields), Year 5 Post-Tax PSCBD remains in surplus at **-£0.54bn** — passing the Charter for Budget Responsibility Stability Rule cleanly with zero reliance on baseline headroom, Mechanical VAT memos, or Ledger 2 prevention offsets.

### 5.1.2 Single-Measure CGT Elasticity Stress Test (+10pp Haircut Shock)

In practice, revenue disappointments rarely strike all tax bases uniformly; they cluster in the highest-elasticity capital taxes. Because **CGT Equalisation with RRA** accounts for **38.2%** of Portfolio A (£10.50bn / £27.50bn) compared with **23.0%** for **Graduated CGT Reform** inside Portfolio B (£6.80bn / £29.60bn), RP-4 tests an isolated **+10 percentage point deterioration in CGT behavioural leakage** — raising the CGT haircut from **25% to 35%** under Labour (removing **-£1.40bn/yr** off the £14.00bn static base, cutting net CGT yield to **£9.10bn**) and from **20% to 30%** under Liberal Democrat (removing **-£0.85bn/yr** off the £8.50bn static base, cutting net CGT yield to **£5.95bn**).

The divergence in outcomes is instructive:

- Under **Portfolio A**, an isolated +10pp CGT elasticity miss flips Year 5 Post-Tax PSCBD from -£0.21bn into a **+£1.19bn** current deficit (forcing either activation of **Portfolio A+ DST & Aviation Reserve** from Portfolio A+, a partial drawdown of the Optional IHT Reform Reserve, or a slower RP-1 basket indexation phase).
- Under **Portfolio B**, the same +10pp CGT elasticity miss trims Year 5 Post-Tax PSCBD from -£2.51bn to **-£1.66bn** — preserving a full **£1.66bn current-budget surplus** without a single mid-Parliament legislative amendment.
- Under **Portfolio A+**, the +10pp CGT elasticity miss trims Year 5 Post-Tax PSCBD from ~-£3.61bn to **~-£2.21bn** — likewise leaving a comfortable **>£2bn surplus**.

Table 5.1 summarises the complete behavioural yield and CGT concentration stress-test matrix across all three switchable portfolios.

### Table 5.1: Uniform Behavioural Yield Shock & Single-Measure CGT Elasticity Stress-Test Matrix (Year 5 Post-Tax PSCBD Stability Rule Audit)

| Stress-Test Scenario (Applied Atop Locked 20%–25% Baseline Haircuts) | Portfolio A (£27.50bn Baseline) | Portfolio B (£29.60bn Baseline) | Portfolio A+ (£30.70bn Baseline) | Policy Governance Implication |
|---|---:|---:|---:|---|
| **Central Locked Baseline ($\theta = 1.00$)** | **-£0.21bn** (Met; 22.3% haircut) | **-£2.51bn** (Met; 20.3% haircut) | **~-£3.61bn** (Met; 22.0% haircut) | All 3 portfolios satisfy Year 5 Stability Rule with £0.00 unverified offsets. |
| **Year 5 Break-Even Revenue Threshold** | **99.2%** (0.8% / £0.21bn margin) | **91.5%** (8.5% / £2.51bn margin) | **88.2%** (11.8% / ~£3.61bn margin) | Quantifies exact behavioural buffer before Stability Rule breach. |
| **Moderate Uniform Shock ($\theta = 0.95$; -5% Yield)** | **+£1.17bn** (Breach; 26.2% cum. haircut) | **-£1.03bn** (Met; 24.3% cum. haircut) | **~-£2.08bn** (Met; 25.9% cum. haircut) | Lean Labour default requires reserve switch; Lib Dem & Reserve remain in surplus. |
| **Severe Uniform Shock ($\theta = 0.90$; -10% Yield)** | **+£2.54bn** (Breach; 30.1% cum. haircut) | **+£0.45bn** (Marginal breach; 28.3% cum. haircut) | **-£0.54bn** (Met; 29.8% cum. haircut) | Only Portfolio A+ survives a full -10% shock strictly inside Ledger 1. |
| **Isolated CGT Elasticity Shock (+10pp CGT Haircut)** | **+£1.19bn** (-£1.40bn; 35% CGT haircut; Breach) | **-£1.66bn** (-£0.85bn; 30% CGT haircut; Met) | **~-£2.21bn** (-£1.40bn; 35% CGT haircut; Met) | Exposes HHI = 2,309 CGT concentration in lean Labour portfolio vs. HHI = 1,586 Lib Dem diversification. |
| **Secondary Track B Interest Feedback Direction** | Adds modest upward drift to Yr 5 Pre-Tax PSCBD via larger Yr 1–3 bridge | Smaller Yr 1–3 bridge dampens secondary interest feedback | Smaller Yr 1–3 bridge dampens secondary interest feedback | Reinforces advantage of faster Year 1 cash collection (£8.54bn–£8.73bn vs. £6.94bn). |

*Source & Provenance [C]: Exact analytical stress propagation computed directly from locked Project DELTA Fiscal Model v0.3.2 Year 5 PSCBD outturns (-£0.21bn Portfolio A; -£2.51bn Portfolio B; ~-£3.61bn Portfolio A+) and the 2026 Tax Registry static/net measure yields. Direct Year 5 PSCBD figures under $\theta = 0.95$, $\theta = 0.90$, and +10pp CGT shocks report first-order revenue swings (secondary endogenous Year 1–3 Track B bridge interest adjustments are minor and move strictly in the same direction, as flagged in the final row).*

---

## 5.2 Sovereign Gilt-Yield (+100bps to +250bps), PES (2025) 09 Convergence & Real-vs.-Nominal Carry Stress Tests

As openly disclosed in Section 4.4.2, HM Treasury's official **PES (2025) 09** financial instruments discount rate (**2.45% nominal**) sits more than 200 basis points below live November 2026 10-year nominal UK gilt yields (**~5.20% nominal**, versus **4.50%–5.30% nominal** in OBR March 2026 projections and **3.64%–5.32% nominal** on HM Treasury's IAS 37 general provisions curve). Rather than hiding behind backward-looking 10-year averages, RP-4 evaluates sovereign rate risk across **four distinct transmission channels** under **+100bps**, **+150bps**, and **+250bps** sustained interest-rate shocks.

### 5.2.1 Channel 1 — Track B Transition Gilt Bridge Debt Service (Years 1–10 PSCBD)

Inside the tax model, interest on the outstanding Track B bridge stock $B_{t-1}$ is charged directly to Pre-Tax PSCBD each year ($r_{\text{gilt}} B_{t-1}$). Because Track B issuance is hard-capped at Years 1–3 (starting at **£11.2bn** in Year 1 under Portfolio A and **£9.4bn** under Portfolio B, tapering down rapidly in Years 2–3 as taxes ramp, and hard-sunsetting strictly to **£0.00** from Year 4 onwards), the cumulative peak Track B stock is tightly bounded.

Every **+100bps (+1.00pp)** permanent rise in sovereign financing rates adds exactly **£0.10bn/yr per £10bn of outstanding Track B stock** to Pre-Tax PSCBD until post-Year-4 current budget surpluses extinguish the bridge:

- Under **Portfolio A**, where Year 5 Post-Tax PSCBD headroom is just **-£0.21bn**, a sustained **+100bps** to **+250bps** sovereign yield shock adds roughly **+£0.15bn to +£0.45bn/yr** in temporary Year 4–6 bridge interest — sufficient by itself to push the lean Labour default marginally across the Year 5 Stability Rule line unless paired with reserve revenue.
- Under **Portfolio B** (-£2.51bn Year 5 surplus) and **Portfolio A+** (~-£3.61bn Year 5 surplus), the smaller Track B stock absorbs even a **+250bps** sovereign rate spike effortlessly while keeping Year 5 Post-Tax PSCBD deeply in surplus and accelerating full bridge retirement.

### 5.2.2 Channel 2 — Public Trust PBSA 40-Year & 50-Year PWLB Annuity Resilience (Real vs. Nominal Financing)

The single most consequential interest-rate sensitivity across the 50-year horizon is the amortisation threshold of RP-2's **£83.4bn** Public Trust PBSA capital build (Pathway 1b Lead: **£81,800/bed**, **£3,908/bed** stabilised NOI after sinking fund, **4.78% Yield-on-Cost**, peaking at **£71.2bn** PWLB debt in Year 10). For a level-payment self-amortising PWLB loan over tenor $N$ years at effective interest rate $r$, the minimum Yield-on-Cost required to pay both interest and 100% of principal to **£0.0bn** by year $N$ is the standard capital-recovery annuity factor:

$$A(r, N) = \frac{r}{1 - (1 + r)^{-N}}$$

Applying this exact identity across escalating PWLB borrowing rates establishes the hard financial boundaries of non-CPO PBSA:

1. **Baseline Locked Rate ($r = 2.45\%$, $N = 40$ years):** $A(2.45\%, 40) = \mathbf{3.95\%}$. Pathway 1b's **4.78% YoC** clears this annuity hurdle by **+83bps**, retiring all £71.2bn of Year 10 peak debt cleanly to **£0.0bn** by Year 50.
2. **+100bps Shock ($r = 3.45\%$, $N = 40$ years):** $A(3.45\%, 40) = \mathbf{4.65\%}$. Crucially, **Pathway 1b's 4.78% YoC STILL clears the 40-year annuity hurdle by +13bps** and remains 100% self-amortising without raising student rents a single penny above £127.50/wk National / £172.50/wk London. By contrast, Pathway 4 (Voluntary Open-Market Brownfield, **3.79% YoC**) still covers interest-only service by +34bps ($3.79\% > 3.45\%$) but requires a modest GLA capital grant or longer tenor to retire principal.
3. **+150bps Shock ($r = 3.95\%$, $N = 40$ vs. $50$ years):** At $N = 40$, $A(3.95\%, 40) = \mathbf{5.02\%}$ (-24bps above Pathway 1b's 4.78% YoC). Simply extending PWLB maturity to **50 years** lowers the capital-recovery hurdle to $A(3.95\%, 50) = \mathbf{4.62\%}$ — restoring a **+16bps positive self-amortisation margin** for Pathway 1b with zero rent increases.
4. **+250bps Nominal Shock ($r = 4.95\%$ to $5.20\%$ nominal — The Real-vs.-Nominal Distinction):** Here, macroeconomic precision is vital. Live November 2026 10-year nominal gilt yields (**~5.20% nominal**) embed roughly 2.0%–2.5% expected UK CPI/RPI inflation over the gilt horizon, implying real sovereign borrowing costs closer to **~2.5%–3.0% real**. Meanwhile, Pathway 1b's **£3,908/bed** stabilised NOI (**4.78% YoC**) is measured strictly in **constant 2026 real prices** — meaning PBSA rents (£127.50/wk National, £172.50/wk London) uplift with inflation over the 50-year life of the asset. Financing inflation-indexed real PBSA rental streams via **CPI-linked Index-Linked Gilts** (or matching nominal fixed-rate PWLB debt against CPI-indexed nominal NOI growth) preserves self-amortisation across the full real yield curve. Only under a pathological **unindexed fixed-nominal-rent stress test** at 4.95%–5.20% nominal would Year 10 initial NOI (4.78%) fall 17–42bps below nominal interest-only service — a governance finding that mandates matching Track A PBSA borrowing to real/index-linked DMO funding rails rather than unhedged nominal debt with frozen nominal rents.

### 5.2.3 Channel 3 — RP-2 Floating PES (2025) 09 Convergence & ONS Section 5.4 Insulation

As ultra-low 2016–2021 UK gilt years roll out of HM Treasury's backward-looking 10-year rolling average, the statutory PES nominal financial-instruments discount rate will inevitably migrate upward from **2.45% nominal** toward **3.50%–4.50% nominal** over the next decade. Under legacy Plan 2 or Plan 5 loans, that convergence triggers violent accounting revaluations and widens DfE–ONS RAB divergence. Under RP-2 Layer 3 (**REF-FREM-40**), because contractual loan interest floats automatically at the annual HM Treasury PES nominal rate, two structural protections hold simultaneously:

- **Existing Loan Book (Zero PSNB Shock):** Under **ONS *Student loans in the public sector finances: a methodological guide* Section 5.4** and **ESA 2010 para 6.61** (OBR October 2026), routine annual PES nominal resets on existing floating-rate loans score strictly as **balance-sheet revaluations (PSNFL only; £0.0bn PSNB impact)**, mirroring HM Treasury CBG 2026–27 RAME ringfencing (zero RDEL hit) while keeping DfE FReM fair value and ONS Modified Loan Balance locked at an exact **0.00pp gap**.
- **New Entrant Cohorts & Sovereign Carry Spread:** For surviving full repayers (predominantly lifetime earnings Deciles 6–10), floating interest equal to the PES discount rate keeps RAB exactly at **0.00%** at every PES rate level. For lower- and middle-decile borrowers who hit the 40-year write-off before repaying in full, higher floating nominal interest increases nominal write-offs modestly without changing annual 9% income-contingent repayments — while reducing the economic carry spread between HM Treasury's live gilt issuance cost (~5.20% nominal) and student loan interest receipts as PES converges upward.

### 5.2.4 Channel 4 — RP-3 Mortgage Arrears ICR Discount-Rate Sensitivity

For RP-3 (**20,000 severe-arrears borrowers/yr**, £6,300 mean advance, £0.1bn/yr gross lending), the Project DELTA Fiscal Model v0.3.2 already locks a direct dual-rate comparison quantifying valuation sensitivity. Shifting discount valuation from **2.45% nominal PES (2025) 09** (which yields **77.0% PV Recovery**, **23.0% PES FReM RAB**, **£40.3m/cohort** total PV financial gap plus admin/servicing, and a **10.3%** break-even TA prevention hurdle against MHCLG RO4's £19,500 1-year whole-of-government net TA cost) upward to the steeper **Green Book October 2026 real STPR curve (3.00% / 2.50% real)** lowers PV Recovery by 13.0pp to **64.0%**, increases the PV gap plus admin/servicing by **+£14.9m/cohort** to **£55.2m**, and raises the break-even TA prevention hurdle by 3.9pp to **14.2%**. Because gross RP-3 lending is only **£0.1bn/yr**, even a +250bps sovereign rate shift alters consolidated national PSCBD/PSNI by less than **£0.02bn/yr** — making RP-3 virtually immune to macro yield shocks while retaining a remarkably low (<15%) homelessness prevention break-even bar.

Table 5.2 consolidates all four sovereign financing-rate and valuation-convergence stress channels.

### Table 5.2: Sovereign Financing-Rate & Valuation-Curve Stress-Test Matrix (+100bps to +250bps and Real vs. Nominal Carry Audit)

| Transmission Channel | Locked v0.3.2 Baseline Anchor | +100bps Rate Shock | +150bps Rate Shock | +250bps / Live ~5.20% Nominal Benchmark | Structural Mitigation & Governance Control |
|---|---|---|---|---|---|
| **Track B Bridge Debt Service (PSCBD)** | £11.2bn Yr 1 (Portfolio A) / £9.4bn (Portfolio B); hard sunset **£0.00 Yr 4+** | +£0.10bn/yr per £10bn bridge stock (~+£0.15bn–£0.25bn Yr 5) | +£0.15bn/yr per £10bn bridge stock | ~+£0.38bn–£0.63bn Yr 5 (erodes Portfolio A -£0.21bn margin; Portfolio B / A+ stay in surplus) | Automatic Track B retirement from Yr 4+ surpluses; pair with Portfolio B (-£2.51bn) or Portfolio A+ (~-£3.61bn) for full insulation. |
| **PBSA PWLB Self-Amortisation (Pathway 1b: 4.78% YoC)** | 2.45% PWLB → **3.95%** 40-yr annuity (**+83bps** margin; **£0.0bn** Yr 50 debt) | 3.45% → **4.65%** 40-yr annuity (**+13bps** margin; **still self-amortises in 40 yrs**) | 3.95% → **5.02%** 40-yr annuity (**4.62%** 50-yr annuity → **+16bps** margin over 50 yrs) | Live ~5.20% **nominal** gilt implies ~2.5%–3.0% **real** yield vs. **4.78% real** CPI-indexed NOI (real rail stays self-amortising) | Match Track A PBSA borrowing to CPI-linked Index-Linked Gilts or 50-yr PWLB maturity; never freeze PBSA rents in nominal terms against nominal debt. |
| **RP-2 Student Loans (Floating PES Rail)** | **2.45% nominal PES (2025) 09**; **0.00pp** DfE–ONS gap; **29.04%** RAB | Routine PES reset scores **£0.0bn PSNB** (ONS Sec. 5.4 / ESA 2010 para 6.61); **0.00pp** gap preserved | Same zero-PSNB revaluation rule; full-repayer RAB remains **0.00%** | Narrowing PES–gilt spread reduces sovereign economic carry cost as 10-yr rolling PES drifts toward live gilts | Floating PES lock eliminates arbitrary Plan 2/5 RAME whiplash while preserving permanent DfE–ONS alignment. |
| **RP-3 Mortgage Arrears ICR (£0.1bn/yr Gross)** | **2.45% nominal PES**: **77.0%** PV Rec. / **£40.3m** gap / **10.3%** TA hurdle | Negligible macro budget impact (<£0.01bn/yr) | Quarantined STPR (3.0%/2.5% real) proxy: **64.0%** PV Rec. / **£55.2m** gap / **14.2%** TA hurdle | Macro fiscal impact remains <£0.02bn/yr; break-even prevention hurdle stays below 15% | Small gross lending footprint (£0.1bn/yr) insulates Exchequer completely from sovereign rate volatility. |

*Source & Provenance [A/B/C]: Exact annuity hurdles calculated from standard level-payment formula $A(r,N) = r / (1 - (1+r)^{-N})$ applied to locked Pathway 1b YoC (4.78%, £3,908/bed NOI on £81,800/bed) and locked v0.3.2 RP-2/RP-3 outputs.*

---

## 5.3 Pillar-Level Scope, Cost-Overrun & Policy-Option Sensitivities (RP-1, RP-2 & RP-3)

Beyond macro tax and interest shocks, HM Treasury spending teams routinely test each policy pillar against operational cost overruns, legislative scope choices, and caseload drift. Project DELTA v0.3.2 locks an audited cross-pillar sensitivity register directly from its upstream engines so Chancellors can quantify every trade-off in advance without altering core accounting identities.

### 5.3.1 RP-1 Universal Credit Perimeter & Scope Sensitivities

- **OBR October 2026 UC Revisions Memo (+£0.30bn):** While RP-1's baseline reconciles with **£0.00bn unallocated residual** to DWP's **£87.65bn** 2026/27 GB UC forecast (6.7m paid households × £1,090/month × 12 = £87.636bn), OBR October 2026 Table 5.6 includes a **+£0.30bn** UC revisions memo implying **£87.95bn**. Because RP-1's net marginal spending subtracts replaced statutory allowances symmetrically, modest baseline forecast revisions that move both gross needs and replaced allowances together have minimal net marginal PSCBD impact; however, an unmitigated caseload surge scales net marginal RP-1 PSCBD proportionally to total paid households relative to the 6.70 million baseline (scaling Ledger 2 prevention pathways symmetrically).
- **Component 4 Filtered Child School Bus Pass Age-Band Sensitivity (Ages 5–15 vs. 5–18 Lead):** Under RP-1's lead specification covering ages 5–18 (76% age share × 72.2% net of existing Zip, Scottish U22, and Greater Manchester OurPass schemes = **2,935,652** eligible passes at £320/yr = **£0.94bn**), total Component 4 Transport stands at **£9.48bn** (displayed as £9.5bn). Narrowing child bus passes to statutory compulsory school age **5–15** reduces Component 4 modestly by **-£0.12bn/yr** to **£9.36bn** — confirming that post-16 educational mobility for UC families costs just £120m/yr across Great Britain.
- **High-Basket Upside Option (£66/wk vs. £60.00/wk Active Basket):** Raising RP-1's active subsistence basket from the locked **£60.00/wk** lead tier toward a **£66/wk** upper tier is explicitly gated in the 2026 Tax Registry on activating **Portfolio A+** (**+£3.20bn/yr** mature net via Portfolio A+ DST & Aviation Reserve, lifting mature revenue to **£30.70bn**), preventing any unfinanced basket creep.

### 5.3.2 RP-2 Higher Education Alternatives & Strictly Non-CPO PBSA Cost Sensitivities

RP-2's locked Table 3C and Table 4A quantify seven major policy-design and construction-cost sensitivities directly inside the unified 75,000-borrower, 14-subject LEO 2023–24 cohort and 50-year PWLB engine:

1. **Loan Term & Threshold Indexation Alternatives (vs. Layer 3 REF-FREM-40 Lead: £7.73bn Total Subsidy, 29.04% RAB):**
   - *REF-FREM-SPA (Upper-Bound Sensitivity: State Pension Age 68 Locked at Course Entry):* Reduces unified PES FReM RAB to **25.71%** and cohort RAB outlay to **£4.39bn** (Total Core HE Subsidy **£7.16bn**, Non-GraT tax bill **£3.33bn / £91/adult**), saving **-£0.57bn/cohort** relative to REF-FREM-40 — explicitly earmarked for discussion as ages 60+ preventative NHS and occupational healthcare co-investment.
   - *REF-FREM-35 (Lower-Bound Sensitivity: 35-Year Write-Off Tail):* Raises unified PES FReM RAB to **33.35%** and cohort RAB outlay to **£5.69bn** (Total Subsidy **£8.46bn**, **+£0.74bn/cohort** vs. lead; Non-GraT **£3.94bn / £108/adult**).
   - *AWE Threshold Indexation (+1.2%/yr Real — Ending Real Fiscal Drag on 40-Yr Arm):* Raises unified PES FReM RAB by +10.30pp to **39.34%** and cohort RAB outlay to **£6.72bn** (Total Subsidy **£9.49bn**, **+£1.76bn/cohort** vs. lead; Non-GraT **£4.41bn / £121/adult**) — demonstrating transparently why ending real threshold fiscal drag requires nearly £1.8bn/cohort in additional Exchequer funding.
2. **University Teaching Grant Architecture (Choice A vs. Choice B Lead vs. Choice C):**
   - *Choice A (Full 14-Subject Grants — £4.06bn Direct Grants, Capped Non-Priority Fees):* Lowers mean debt to **£35,676** and RAB to **27.23%** (£4.37bn RAB outlay), closing 100% of universities' domestic TRAC deficit (£0.00 residual) at a Total Core HE Subsidy of **£8.44bn** (**+£0.71bn/cohort** net cost vs. Choice B; requires **+£1.29bn** extra upfront PSCBD Direct Uni Grants, partially offset by -£0.59bn lower D.99 RAB).
   - *Choice C (Capped Non-Priority Fees Without Non-Priority Grants — £2.77bn Grants):* Cuts Total Core HE Subsidy by **-£0.58bn/cohort** to **£7.14bn**, but leaves an unsustainable **-£1.29bn/cohort** unpaid domestic TRAC deficit on English universities — explaining why RP-2 rejects Choice C in favour of Choice B's full TRAC solvency.
3. **GraT / Non-GraT Taxpayer Incidence Sensitivity (Badge [C]):** Holding Layer 3 Core HE Subsidy fixed at **£7.73bn** across **36.5m UK Non-GraT adults** (32.9% of UK adults 16+ hold RQF Level 6+ qualifications; constructed central core household tax share $\alpha_{\text{gen}}$ = 53.5% GraT [Income Tax 59.5%, Emp NICs 50.3%, VAT 43.6%] / 46.5% Non-GraT), varying the Non-GraT tax share across its empirical HMRC/LFS confidence band (**42.9% Low** → **46.5% Central** → **51.2% High**) moves the static Non-GraT tax bill narrowly from **£3.32bn (£91/adult)** to **£3.59bn (£98/adult)** and **£3.96bn (£108/adult)**.
4. **Strictly Non-CPO PBSA Land & Construction Cost Overruns (Table 4A):** If zero surplus public/NHS/LA land is available and the Public Trust purchases private sites on the open market (**Pathway 4: Voluntary Open-Market Brownfield @ £103,000/bed**, **+25.9%** unit cost overrun vs. Pathway 1b's £81,800/bed), 1.02m-bed CapEx rises by **+£21.7bn** (from £83.4bn to **£105.1bn**), Year 10 peak PWLB debt climbs by **+£24.3bn** (from £71.2bn to **£95.5bn**), and Year 10 PBSA PSCBD surplus narrows by **+£0.6bn** (from -£2.2bn to **-£1.6bn**), yet closing debt still retires to **£0.0bn by Year 50** via a modest GLA grant or 45–50-year tenor. Conversely, achieving **Pathway 1a (Low-Rise <18m Campus MMC Floor @ £70,990/bed)** trims CapEx by **-£11.0bn** to **£72.4bn** and cuts peak Year 10 PWLB debt by **-£12.4bn** to **£58.8bn** (Year 10 PBSA PSCBD **-£2.5bn**).

### 5.3.3 RP-3 Mortgage Arrears Severe-Recession Caseload Sensitivity

Under a severe housing-market downturn or mortgage-refinancing shock that expands severe arrears (>10% / court-claim threshold) by **+75%** from RP-3's **20,000-borrower/yr** lead cohort to the locked **35,000-borrower/yr upper sensitivity**, annual gross lending scales linearly from ~£126m (**£0.1bn/yr**) to **~£220.5m** (~£0.2bn/yr), and total PV financial gap plus origination and servicing (at 2.45% nominal PES) scales from **£40.3m/cohort** to roughly **£70.5m/cohort** — an incremental fiscal exposure of just **~£0.03bn/yr**, confirming that RP-3 acts as a high-leverage automatic stabiliser with negligible Exchequer downside risk.

Table 5.3 compiles the complete cross-pillar sensitivity register across RP-1, RP-2, and RP-3.

### Table 5.3: Cross-Pillar Policy-Option, Cost-Overrun & Caseload Sensitivity Register (RP-1, RP-2 & RP-3 Locked v0.3.2 Bounds)

| Pillar | Sensitivity / Explored Alternative | Parameter Shift vs. Lead v0.3.2 | Key Fiscal Impact vs. Lead | Balance-Sheet / Policy Verdict | Badge |
|---|---|---|---|---|:---:|
| **RP-1** | **OBR Oct 2026 UC Revisions Memo** | Official UC baseline **£87.95bn** (+£0.30bn vs. DWP £87.65bn) | £0.00bn perimeter residual preserved; minimal net marginal shift | Matched subtraction insulates Ledger 1 from baseline level revisions. | [A] |
| **RP-1** | **Comp 4 School Bus Passes (Ages 5–15 vs. 5–18)** | Restrict passes to ages 5–15 (vs. 2,935,652 ages 5–18 lead) | **-£0.12bn/yr** PSCBD (Comp 4 £9.36bn vs. £9.48bn) | Retaining ages 16–18 mobility costs just £120m/yr across GB. | [B] |
| **RP-2** | **REF-FREM-SPA (Upper-Bound Write-Off)** | Lock write-off at SPA 68 at entry (vs. 40-yr write-off) | **-£0.57bn/cohort** D.99 PSNI (RAB 25.71% vs. 29.04%; Subsidy £7.16bn) | Earmarked for discussion as ages 60+ preventative NHS/occupational health co-investment. | [C] |
| **RP-2** | **REF-FREM-35 (Lower-Bound Write-Off)** | Shorten write-off tail to 35 years (vs. 40-yr lead) | **+£0.74bn/cohort** D.99 PSNI (RAB 33.35%; Subsidy £8.46bn) | Moderate fiscal cost; raises Non-GraT bill from £98 to £108/adult. | [C] |
| **RP-2** | **AWE Threshold Indexation (+1.2%/yr Real)** | Index repayment threshold to AWE rather than RPI | **+£1.76bn/cohort** D.99 PSNI (RAB 39.34%; Subsidy £9.49bn) | Quantifies true fiscal cost of eliminating real graduate fiscal drag. | [C] |
| **RP-2** | **Choice A (Full 14-Subject Uni Grants)** | £4.06bn Direct Uni Grants + capped non-priority fees | **+£0.71bn/cohort** net (+£1.29bn PSCBD grants; -£0.59bn D.99 RAB) | £0.00 domestic TRAC deficit; shifts £1.29bn upfront onto PSCBD Stability Rule. | [B/C] |
| **RP-2** | **Choice C (Capped Fees w/o Grants)** | £2.77bn Grants + capped non-priority fees | **-£0.58bn/cohort** Exchequer (Total Subsidy £7.14bn) | Rejected: leaves **-£1.29bn/cohort** unpaid domestic TRAC deficit on universities. | [B/C] |
| **RP-2** | **PBSA Pathway 4 (Voluntary Open-Market Brownfield)** | **£103,000/bed** (+25.9% vs. £81,800/bed; zero public land) | **+£21.7bn** CapEx (£105.1bn); **+£24.3bn** Yr 10 debt (£95.5bn); Yr 10 PSCBD -£1.6bn | Still clears 2.45% PWLB interest (3.79% YoC) and hits **£0.0bn** Yr 50 debt via modest GLA grant / 45–50yr tenor. | [B/C] |
| **RP-2** | **PBSA Pathway 1a (Campus <18m MMC Floor)** | **£70,990/bed** (-13.2% vs. £81,800/bed; peppercorn land) | **-£11.0bn** CapEx (£72.4bn); **-£12.4bn** Yr 10 debt (£58.8bn); Yr 10 PSCBD -£2.5bn | 5.50% YoC; accelerates debt paydown well ahead of Year 50. | [B/C] |
| **RP-3** | **Upper Severe-Arrears Recession Cohort** | **35,000** borrowers/yr (+75% vs. 20,000 lead; £6,300 advance) | Gross lending **~£0.2bn/yr** (+£0.1bn); PV gap **~£70.5m/cohort** (+£30.2m) | High-leverage recession stabiliser with negligible (~£0.03bn/yr) Exchequer downside. | [B/C] |

*Source & Provenance: Compiled directly from locked Project DELTA Fiscal Model v0.3.2 Tables 2A, 2B, 3C, 4A, and 5.*

---

# 6. Cross-Pillar Synergy Audit, Quarantined Ledger 2 Conditional Prevention Pathways & Unaggregated Civic-Capacity Analysis

## 6.1 Mechanical Cross-Pillar Interactions, Mechanical VAT Net Drag & Devolved Barnett Consequential Governance

Most multi-department reform agendas either commit the fallacy of **additive blindness** (ignoring genuine operational interactions across co-deployed programmes) or succumb to **synergy inflation** (inventing multi-billion-pound "joined-up government savings" to close budget gaps). Project DELTA steers cleanly between both traps inside the fiscal reconciler by distinguishing strictly between: (a) **two verified mechanical cross-pillar interactions** scored inside Ledger 1; (b) **two isolated Exchequer memos** (Mechanical VAT Net Drag and Devolved Barnett Consequentials) kept strictly off the Stability Rule balance line; and (c) **conditional downstream prevention pathways** quarantined entirely inside Ledger 2.

### 6.1.1 The Standalone vs. Joint DELTA Programme Reconciliation

Inside the fiscal reconciler, the Cross-Pillar Interaction Engine compares the naive sum of standalone Year 10 pre-tax PSNB outlays ($\text{PSNB}_{10}^{\text{RP1}} + \text{PSNB}_{10}^{\text{RP2}} + \text{PSNB}_{10}^{\text{RP3}}$) against the joint Project DELTA Exchequer requirement ($\text{PSNB}_{10}^{\text{Joint}} = \sum_{k=1}^{3} \text{PSNB}_{10}^{\text{RP}k} + I_{10}^{\text{mech}}$), where the mechanical cross-pillar interaction term $I_t^{\text{mech}} \le 0$ at every year $t \in \{1, \dots, 50\}$ captures strictly two non-speculative engineering links:

$$I_t^{\text{mech}} = -\left[\frac{B_t^{\text{PBSA}} \cdot \max\!\left(0,\; u_{\text{T1,PRS}} - u_{\text{T3,PBSA}}\right)}{10^9} \cdot \phi_t^{\text{SF}} + 0.15 \cdot \left(A_{\text{upfront}}^{\text{RP3}} + S_{\text{steady}}^{\text{RP3}}\right) \cdot \phi_t^{\text{Mort}}\right]$$

1. **Mechanical Interaction A — Dynamic Public Trust PBSA Utility-Grant Synergy (RP-2 PBSA × RP-2 Student Utilities):** In Project DELTA, student utility grants are calibrated to physical dwelling energy efficiency (Tenure-EPC thermal bands). As cumulative Public Trust PBSA beds $B_t^{\text{PBSA}}$ roll out from **80,000 beds** in Year 1 to **550,000 beds** in Year 5 and **1,020,000 beds** in Years 10–50, students transition physically out of poorly insulated Tenure 1 Private Rented Sector (PRS) HMOs (predominantly EPC Bands D/E) into modern, high-efficiency Tenure 3 Band A/B Public Trust PBSA. Because unit heating and utility requirements per bed are mechanically lower in Band A/B PBSA than in EPC D/E PRS HMOs ($u_{\text{T1,PRS}} - u_{\text{T3,PBSA}} > 0$), annual student utility grant outlays in PSCBD decline mechanically in direct proportion to completed PBSA bed stock. Unlike behavioural prevention forecasts, this saving depends solely on building physics and statutory grant schedules — zero behavioural assumptions required.
2. **Mechanical Interaction B — Shared ICR Collection & Administration Platform (RP-1/RP-2 × RP-3):** Rather than commissioning an isolated IT and payroll-collection rail for RP-3's 20,000 annual mortgage-arrears borrowers, RP-3 shares Project DELTA's unified HMRC/SLC Income-Contingent Repayment (ICR) platform alongside RP-2 student loans and RP-1 Component 6B appliance micro-loans. This shared fixed infrastructure saves strictly **15%** of RP-3's upfront administration (**£5.0m/yr** base → **£0.75m/yr** upfront saving) and steady-state ongoing servicing overhead (**£6.4m/cohort** PV base). Quantitatively, this interaction is modest (measured in single-digit £millions rather than £billions) — illustrating Project DELTA's deliberate refusal to pad Ledger 1 with inflated "shared-services efficiency" claims.

### 6.1.2 Isolated Exchequer Memo 1: Mechanical VAT Net of Financing Drag (-£1.1bn → -£1.7bn/yr)

When £23.1bn/yr of net marginal subsistence, energy, circular clothing, and mobility transfers are paid to 6.7 million low-income UC households with near-100% marginal propensity to consume domestic essentials — funded by £27.5bn–£29.6bn of taxes drawn from top-quintile capital gains, pension tax relief, >£2m property, banking profits, and corporate share buybacks (which carry substantially lower short-run marginal propensities to consume domestic standard-rated goods) — the composition shift mechanically generates higher net VAT receipts.

Inside the RP-1 Universal Credit model and the fiscal reconciler, this **Mechanical VAT Net of Financing Drag** is calculated explicitly net of the consumption drag imposed by upper-quintile tax funding, scaling along RP-1's operational phase-in curve ([0.65, 0.85, 0.95, 1.00...]) from **-£1.1bn** in Year 1 to **-£1.7bn/yr** across Years 5 through 50. Even though the OBR routinely scores indirect-tax VAT feedback on major welfare and fiscal packages, Project DELTA enforces a stricter standard under **Fiscal Integrity Rule #5**: Mechanical VAT Net Drag is **never subtracted from Pre-Tax PSCBD** and **never counted toward Stability Rule compliance**. Instead, it sits quarantined in the rightmost memo column of Table 1.1 as an explicit uncredited upside buffer — capable, in real-world outturns, of offsetting more than half of even an extreme -10% behavioural tax yield shock.

### 6.1.3 Isolated Exchequer Memo 2: Devolved Barnett Consequentials Governance

Constitutional fiscal accuracy requires separating UK/Great Britain reserved outlays from England-only devolved spending. Across Project DELTA's three pillars:

- **RP-1 (Universal Credit & Subsistence Floor):** Operates across Great Britain (6.7m paid GB households; Northern Ireland parity governed via standard UK-NI welfare funding arrangements).
- **RP-3 (Mortgage Arrears ICR Liquidity):** Operates within the UK-wide FCA MCOB 13 / PS24/2 mortgage-regulation perimeter (with Scottish Standard Securities and HM Land Registry second-charge statutory alignment detailed in Section 7).
- **RP-2 (Higher Education Finance & Public Trust PBSA):** Higher education funding and housing capital are devolved matters; RP-2's 450,000-entrant LEO cohort, +£1.92bn Choice B Direct Uni Teaching Grants, and 1.02m-bed Public Trust PBSA build apply strictly to **England**.

Inside the fiscal reconciler, every year 1 through 50 computes an explicit **Barnett Consequential Memo** applying the devolved Barnett multiplier strictly to **positive net England-only HE + PBSA outlays**:

$$\text{BarnettMemo}_t = \beta_{\text{Barnett}} \cdot \max\!\left(0,\; \text{PSCBD}_t^{\text{RP2,SF}} + \text{PSNI}_t^{\text{RP2,SF}} + \text{PSCBD}_t^{\text{RP2,PBSA}} + \text{PSNI}_t^{\text{RP2,PBSA}}\right)$$

Two constitutional governance properties follow directly from this formula. First, during **Years 1–9** when England's PBSA capital build-out (+£6.5bn to +£10.6bn/yr) and Choice B Direct Uni Grants (+£1.92bn/yr) generate net positive England-only outlays, HM Treasury has a transparent, line-item Barnett consequential memo ready for Scottish, Welsh, and Northern Ireland block-grant negotiations under the Statement of Funding Policy (noting that PWLB-financed commercial housing loans on a repayable basis are routinely subject to HM Treasury capital-loan / Financial Transactions Barnett classification rather than unrequited RDEL grants). Second, from **Year 10 onwards**, once England's PBSA estate turns strongly cash-positive (**-£2.6bn** in Year 10 reaching **-£4.2bn** in Year 50) alongside RP-2's **-£1.61bn/cohort** D.99 write-off reduction versus Plan 5, the $\max(0, \cdot)$ floor ensures **zero negative Barnett clawbacks** are imposed on devolved administrations.

Table 6.1 summarises all four mechanical interaction and isolated Exchequer memo channels.

### Table 6.1: Mechanical Cross-Pillar Interactions & Isolated Exchequer Memo Architecture (Consolidated Fiscal Model)

| Channel / Memo | Pillar Link | Mathematical Mechanism / Locked Magnitude | Ledger 1 Stability Rule Treatment | Governance Purpose | Badge |
|---|---|---|---|---|:---:|
| **Mechanical Interaction A: Dynamic PBSA Utility Synergy** | RP-2 PBSA × RP-2 Student Utilities | $B_t^{\text{PBSA}} \cdot (u_{\text{T1,PRS}} - u_{\text{T3,PBSA}}) \cdot \phi_t^{\text{SF}}$; scales dynamically across 80k (Yr 1) → 550k (Yr 5) → 1.02m beds (Yr 10–50) | **Scored inside Ledger 1 PSCBD** (pure building-physics & statutory-grant identity) | Captures real EPC D/E HMO → Band A/B PBSA thermal utility reduction without behavioural speculation. | [B/C] |
| **Mechanical Interaction B: Shared ICR Collection Platform** | RP-1/RP-2 × RP-3 Mortgage Arrears | **15%** saving on RP-3 upfront admin (£5.0m/yr base → £0.75m/yr) and steady-state ongoing servicing (£6.4m/cohort PV base) | **Scored inside Ledger 1 PSCBD** (shared HMRC/SLC fixed IT rail) | Avoids duplicate ICR collection architecture while refusing to inflate macro synergy claims. | [C] |
| **Isolated Memo 1: Mechanical VAT Net of Financing Drag** | RP-1 UC Consumption × RP-4 Tax Funding | **-£1.1bn** (Yr 1) scaling to **-£1.7bn/yr** (Yrs 5–50), strictly net of upper-quintile tax consumption drag | **STRICTLY EXCLUDED from Ledger 1 Stability Rule** (isolated on Table 1.1 memo column) | Preserves conservative OBR-ready funding floor while documenting true uncredited indirect-tax cushion. | [C] |
| **Isolated Memo 2: Devolved Barnett Consequentials** | RP-2 England-Only HE + PBSA | $\beta_{\text{Barnett}} \cdot \max(0, \text{Net England HE+PBSA}_t)$ across Years 1–50 | **Tracked strictly on separate constitutional memo column** | Flags devolved Statement of Funding Policy implications during Years 1–9 CapEx with zero Year 10+ clawback. | [A/C] |

*Source & Provenance: Direct audit of the fiscal reconciler and locked Project DELTA Fiscal Model v0.3.2 outputs.*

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

Table 6.2 reproduces the exact locked Ledger 2 outputs from the Project DELTA Fiscal Model v0.3.2 alongside their implied ratio to Pre-Tax PSCBD under Portfolio A — demonstrating the scale of potential *uncredited* long-term fiscal upside without ever treating a single pound of it as a funding assumption.

### Table 6.2: Quarantined Ledger 2 Conditional Prevention Pathways Across Years 1–50 (Low, Central & High; Capped <= £2.93bn MHCLG RO4 TA Ceiling; £0.0bn Ledger 1 Credit)

| Horizon Year | Conditional Low Pathway (£bn) | Conditional Central Pathway (£bn) | Conditional High Pathway (£bn) | Capped High TA Component (<= £2.93bn RO4) | Central Pathway Share of Pre-Tax PSCBD (Memo) | Credited in Ledger 1 (£bn) | Badge |
|---:|---:|---:|---:|---:|---:|---:|:---:|
| **Yr 1** | -£0.6bn | -£1.8bn | -£2.7bn | £0.44bn | 9.9% | **£0.0bn** | [E] |
| **Yr 5** | -£2.2bn | -£6.3bn | -£9.8bn | £1.62bn | 23.1% | **£0.0bn** | [E] |
| **Yr 10** | -£3.4bn | -£9.8bn | -£15.1bn | £2.33bn | 37.8% | **£0.0bn** | [E] |
| **Yr 15** | -£4.4bn | -£12.5bn | -£19.3bn | £2.63bn | 49.2% | **£0.0bn** | [E] |
| **Yr 20** | -£5.1bn | -£14.7bn | -£22.8bn | £2.77bn | 58.8% | **£0.0bn** | [E] |
| **Yr 25** | -£5.6bn | -£16.1bn | -£24.9bn | £2.82bn | 65.4% | **£0.0bn** | [E] |
| **Yr 50** | -£6.0bn | -£17.1bn | -£26.5bn | £2.87bn | 71.8% | **£0.0bn** | [E] |

*Source & Provenance: Exact locked outputs from the Project DELTA Fiscal Model v0.3.2 Table 6 (Consolidated Fiscal Model). Central Pathway Share of Pre-Tax PSCBD computed directly against locked Portfolio A Pre-Tax PSCBD (£18.2bn Yr 1; £27.3bn Yr 5; £25.9bn Yr 10; £25.4bn Yr 15; £25.0bn Yr 20; £24.6bn Yr 25; £23.8bn Yr 50). High TA component reaches £2.87bn at Year 50, strictly obeying the MHCLG RO4 £2.93bn English TA spending cap.*

Three fiscal-governance insights emerge from Table 6.2:

1. **Zero Solvency Dependence:** Project DELTA achieves full Year 5 Stability Rule compliance (-£0.21bn Portfolio A; -£2.51bn Portfolio B) and permanent Year 10–50 PSNB surpluses (-£3.1bn to -£7.1bn) even if **100% of Ledger 2 fails to materialise** (£0.0bn credited).
2. **Enormous Conditional Spending-Review Dividend:** Even under the conservative **Low pathway**, conditional downstream savings grow from **-£2.2bn/yr** in Year 5 to **-£3.4bn/yr** in Year 10 and **-£6.0bn/yr** by Year 50. Under the **Central pathway**, conditional savings reach **-£6.3bn/yr** in Year 5 (23.1% of Pre-Tax PSCBD), **-£9.8bn/yr** in Year 10 (37.8%), and **-£17.1bn/yr** by Year 50 (71.8%) — representing real future fiscal capacity that, once empirically verified in NHS, MHCLG, and HMRC outturn data at subsequent Spending Reviews, can be deployed to retire debt faster, expand adult FE funding, or trim marginal tax rates.
3. **Strict Cap Integrity:** Even under the most optimistic **High pathway** (-£26.5bn/yr at Year 50), the Temporary Accommodation savings sub-component asymptotes cleanly to **£2.87bn** — never breaching MHCLG RO4's **£2.93bn** ceiling.

### 6.2.3 Empirical Break-Even Hurdles & Dynamic Lifecycle Benchmarks (RP-3 & RP-2)

Rather than asking decision-makers to accept point-estimate prevention forecasts on faith, RP-4 pairs Ledger 2 with **reverse-engineered break-even prevention hurdles** and external empirical benchmarks:

- **RP-3 Mortgage Arrears ICR Break-Even Hurdles:** Because RP-3's total PV financial gap plus origination and ongoing servicing under **2.45% nominal PES (2025) 09** is just **£40.3m/cohort** across 20,000 severe-arrears households, RP-3 breaks even financially for the whole Exchequer if it prevents just **10.3%** of assisted households from entering a single year of Local Authority Temporary Accommodation (anchored to MHCLG 2025/26 RO4's **£19,500** 1-year whole-of-government net TA cost). Tested against stricter and longer-stay bounds, the PES financial break-even hurdle is **18.3%** against Local-Authority-only net TA cost (**£10,987**) and just **5.2%** against a modal 2-year family TA stay (**£39,000**). Under the quarantined Green Book October 2026 real STPR (3.00% / 2.50% real) economic CBA memo (£55.2m PV gap), the economic break-even hurdle is **14.2%**. Every one of these hurdles sits far below observed repossession-prevention rates for distressed borrowers entering court proceedings.
- **RP-2 Dynamic Lifetime Exchequer & Post-16 Parity Benchmarks:** While RP-2's static Ledger 1 Core HE Subsidy is **£7.73bn/cohort** (81.9% Graduate-Funded; £3.59bn or £98/adult static Non-GraT tax bill), **IFS June 2026 (RR1642)** demonstrates that on a dynamic lifetime basis **59%** of UK degrees generate a net Exchequer tax surplus (**+£75k** mean / **+£24k** median) versus **41%** net Exchequer loss — even before counting non-market NHS clinical, teaching, and R&D spillovers. Simultaneously, RP-4 preserves complete candour on **Upfront Post-16 Parity (IFS January 2026)**: upfront public investment stands at **£16,000** for FE-only learners and **£23,700** for FE plus average apprenticeships versus **£30,863** Plan 5 gross direct support (against a **-54%** real fall in adult classroom funding since 2010–11 and an unspent **£700m–£840m** Growth & Skills Levy surplus). Quarantining Ledger 2 upside creates a disciplined fiscal mechanism for future Spending Reviews to channel verified prevention dividends directly into closing that adult FE parity gap without unbalancing Ledger 1.

---

## 6.3 Unaggregated Non-Monetised Time-Poverty & Civic-Capacity Streams (Unaggregated Physical Hours)

Standard Treasury cost-benefit appraisals frequently succumb to **pseudo-monetisation**: multiplying saved household or volunteer hours by arbitrary shadow wage rates to manufacture billions of pounds in notional "welfare gains" that never appear in HMRC bank accounts. Project DELTA explicitly rejects pseudo-monetisation. Under **Fiscal Integrity Rule #5**, **Unaggregated Non-Monetised Time-Poverty & Civic-Capacity Streams** are measured strictly in **unaggregated physical hours per year**, never converted into GBP, and assigned **£0.0bn** Ledger 1 credit.

Table 6.3 locks the complete unaggregated civic-capacity physical-hours inventory from the Project DELTA Fiscal Model v0.3.2.

### Table 6.3: Unaggregated Non-Monetised Time-Poverty & Civic-Capacity Streams (Unaggregated Physical Hours; £0.0bn Ledger 1 Credit)

| Unaggregated Civic / Time-Poverty Stream | Low Bound (Million Hours / Yr) | Central Estimate (Million Hours / Yr) | High Bound (Million Hours / Yr) | Ledger 1 Fiscal Credit (£bn) | Operational Mechanism & Institutional Significance | Badge |
|---|---:|---:|---:|---:|---|:---:|
| **Household Coping, Budgeting & Welfare Administration Time** | **420** | **980** | **1,600** | **£0.0bn** | Eliminates constant crisis juggling across 6.7m UC households (food-bank queuing, utility prepayment top-up anxiety, LHA shortfall appeals, DWP sanction disputes), freeing cognitive bandwidth for parenting, health management, and voluntary re-employment. | [E] |
| **Food Bank & Voluntary Sector Volunteer / Paid Staff Effort** | **1.2** | **3.5** | **6.8** | **£0.0bn** | Releases millions of hours of charitable logistics, emergency parcel packing, and crisis triage back toward community-building, youth services, and specialist advocacy. | [E] |
| **MPs & Constituency Office Welfare / Housing Casework Hours** | **0.45** | **1.2** | **2.1** | **£0.0bn** | Relieves Parliamentary constituency offices of acute subsistence, UC error, and eviction-crisis fire-fighting — restoring legislative scrutiny and local economic development capacity across all 650 UK constituencies. | [E] |

*Source & Provenance: Exact locked outputs from the Project DELTA Fiscal Model v0.3.2 Table 7. Streams are strictly unaggregated across rows because household coping hours, voluntary-sector logistics hours, and parliamentary casework hours represent non-commensurable institutional capacities.*

Separating unaggregated civic-capacity streams into physical hours enforces intellectual discipline on both sides of the political divide: Treasury officials can verify immediately that zero shadow-wage hours are hiding inside the fiscal balance, while Parliamentarians and Select Committees can inspect directly the immense civic-capacity release — **980 million central household coping hours**, **3.5 million voluntary-sector hours**, and **1.2 million MP constituency casework hours** every year — generated by replacing crisis administration with a solvent, automated subsistence and housing floor.