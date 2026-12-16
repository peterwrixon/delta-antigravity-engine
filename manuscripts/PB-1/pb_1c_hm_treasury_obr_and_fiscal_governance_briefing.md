# Project DELTA Policy Brief 1C: Zero-Residual Perimeter Accounting, Dual-Ledger Solvency, and Macro Stress Tests

**Functional Brief 1C of 4 (HM Treasury, Office for Budget Responsibility, Institute for Fiscal Studies, Resolution Foundation, Treasury Committee and PAC Clerks)**  
**Release Edition v2.1 | Open-Source Analytical Model v0.5.1 (62 of 62 Checks Passing) | Companion to Policy Paper 1 and Research Paper 1**

> **Independent Commission Notice:** Project DELTA is an independent analytical research and policy-design workstream. No UK political party, government department, statutory regulator, or external research institute has commissioned, reviewed, or endorsed these papers. All comparisons against HM Treasury, OBR, ONS, or regulatory appraisal standards—and against published party manifestos or think-tank frameworks—reflect the author's independent analysis of publicly available documents as of December 2026. All underlying code, configurations, and automated verification tests are published openly for independent audit.

## Zero-Residual Perimeter Accounting and CBG 2026 to 2027 Controls

Fiscal credibility in working-age welfare reform requires reconciling 100% of existing statutory expenditure before scoring a single pound of net marginal spend. Annualising DWP's August 2026 paid outturn (6.70 million paid households multiplied by £1,090 per month across 12 months) yields £87.64 billion, matching DWP's official **£87.65 billion** 2026 to 2027 Great Britain Universal Credit forecast within 0.015%. Model v0.5.1 decomposes this perimeter into £42.80 billion of mechanically replaced ordinary allowances, £26.20 billion of symmetrically carried Universal Credit Housing Element, and £18.65 billion of symmetrically retained specialist protections—leaving an exact **£0.00 billion unallocated residual** (noting OBR October 2026 Table 5.6's +£0.30 billion UC revisions imply an Autumn 2026 memo perimeter of £87.95 billion) (RP-1, para. 1.25–1.28).

Classified strictly under HM Treasury's Consolidated Budgeting Guidance 2026 to 2027 (`CBG_2026_27`), standalone Pillar 1 requires **+£23.1 billion per year** in steady-state net marginal current spending (**+£22.0 billion RAME** demand-led transfers plus **+£1.1 billion RDEL** for Component 6A appliance grants, Component 7A net Hub operations, £0.5 billion DHSC Pharmacy First passporting, and £0.3 billion delivery administration) alongside **+£0.4 billion per year** in investment during Years 1 to 4 (**+£0.1 billion CAME** for recoverable Component 6B appliance micro-loans plus **+£0.3 billion CDEL** for Component 7B Hub estate retrofits, sunsetting after Year 4) (RP-1, para. 6.13–6.14).

Funded inside Project DELTA's consolidated post-October 2026 revenue envelopes, the combined programme clears HM Treasury's Stability Rule alongside the OBR's October 2026 **£15.0 billion Stability Rule** and **£24.0 billion Investment Rule** headroom—delivering a Year 5 consolidated post-tax PSCBD surplus of **-£2.1 billion** (-£2.05 billion exact) under Active Lead Portfolio A+ and **-£0.9 billion** (-£0.95 billion exact) under Co-Lead Portfolio B, while crediting **£0.0 billion** in unverified prevention savings or mechanical VAT reflows on Ledger 1 (RP-1, para. 1.32–1.33, 6.2).

### Compact CBG Control and Zero-Residual Perimeter Summary Table

**Sign convention:** Positive (+) increases public sector borrowing (PSNB) or current budget deficit (PSCBD); negative (-) reduces borrowing (surplus or saving); exact structural zeros display as 0.0. All figures in £ billion per year, constant 2026 prices unless stated.

| CBG 2026 to 2027 Control or Perimeter Line | Baseline (£bn) | Reformed (£bn) | Net Marginal (£bn) | Aggregate / Note |
|---|---:|---:|---:|---|
| Official DWP 2026–27 GB UC Perimeter (6.70m HHs) | 87.65 | — | — | OBR Oct 2026 memo: £87.95bn |
|   of which: Replaced Ordinary Allowances (SA + Child) | 42.80 | 0.00 | -42.80 | Replaced by Comps 1–4 (£59.4bn) |
|   of which: Housing Element (UCHE) Rebased in Comp 5 | 26.20 | 29.50 | +3.30 | Live LHA, Bedroom Tax, 100% CTR |
|   of which: Retained Specialist and Eroding Protections | 18.65 | 18.65 | 0.0 | LCWRA, Carer, DC, Childcare, TP |
|   of which: Unallocated Perimeter Residual | 0.00 | — | 0.0 | 100% reconciled (£0.00bn) |
| **Resource AME (RAME — Comps 1–5, 7A Rewards/Travel)** | **87.65** | **109.7** | **+22.0** | **PSCBD** |
| **Resource DEL (RDEL — Comp 6A, 7A OpEx, DHSC, Admin)** | **0.00** | **1.1** | **+1.1** | **PSCBD** |
| **Subtotal: Standalone Pillar 1 Current Budget (PSCBD)** | **87.65** | **110.8** | **+23.1** | **Steady State (Yr 4+)** |
| **Capital AME + CDEL (Comp 6B £0.1bn + Comp 7B £0.3bn)** | **0.00** | **0.4** | **+0.4** | **PSNI (Comp 7B sunsets Yr 4)** |

*Source: Project DELTA Fiscal Model v0.5.1 locked tables (Tables 2 and 2A). Reconciles 1:1 with PP-1 Tables 1 and 2.*

## Accounting Integrity, Delivery Neutrality and Tax Funding Envelope

Four methodological guardrails protect the integrity of Pillar 1's national-accounts scoring:

* **Matched Counterfactual and Symmetrical Specialist Ringfence:** Subtracting exactly -£42.80 billion of replaced Standard Allowances (£29.80 billion) and Child Elements (£13.00 billion, embedding April 2026's £2.4 billion two-child limit repeal) while holding £18.65 billion of specialist elements strictly symmetric ensures internal DWP split variance cannot distort net marginal PSCBD (RP-1, para. 1.27–1.29).
* **ONS MGDD F.4 Recoverability Compliance (Component 6B):** Stochastic modelling confirms Component 6B's deferred post-employment appliance ICR micro-loan (£310 wholesale A-rated units; 3.0% PAYE above £24,500/yr) achieves **57% expected present-value recovery** (51% under severe recessionary stress), cleanly clearing the Eurostat and ONS Manual on Government Deficit and Debt (MGDD) 50% threshold for F.4 Financial Transaction classification (RP-1, para. 3.17–3.26, 4.9).
* **Delivery Neutrality and Disaggregated Indexation:** Every component is tested net of administrative overhead. Unrestricted cash wins on Component 1 because restricted grocery cards lose 3% to 4% to card-rail and SKU-policing drag; conversely, direct-to-meter Crown Commercial Service energy procurement breaks even against cash at just a 2.0% to 3.0% bulk discount (against a 10.5% hypothesis). Defining Component 2 in physical units (kWh and cubic metres) and uprating modules via disaggregated ONS/regulatory indices ends silent real-terms erosion between Budgets (RP-1, para. 1.34–1.35, 2.3–2.20).
* **Consolidated Funding Envelope, Track B Sunset and Isolated VAT Memo:** Inside Policy Paper 4's consolidated UK envelope (including explicit 19.86% RDEL Barnett consequentials of +£0.7 billion in Year 1 and +£1.0 billion from Year 5), **Portfolio A+** (£30.70 billion mature yield; £8.54 billion Year 1 cash) delivers **-£2.05 billion** Year 5 post-tax PSCBD and **-£4.7 billion** Year 10 PSNB (-£6.4 billion Year 50), while **Portfolio B** (£29.60 billion mature; £8.73 billion Year 1 cash) delivers **-£0.95 billion** Year 5 PSCBD and **-£3.4 billion** Year 10 PSNB (-£5.3 billion Year 50). Incremental consolidated PSNFL/GDP moves from +1.78% (Year 5) to +2.19% (Year 10) under Portfolio A+ (+1.82% to +2.40% under Portfolio B) before declining monotonically. Realistic Year 1 tax-collection lags are bridged via a temporary Track B gilt bridge (£10.4 billion Year 1 under Portfolio A+; £10.2 billion under Portfolio B) subject to a **hard statutory sunset to £0.0 billion from Year 4 onwards**. Mechanical first-round VAT net of financing drag (-£1.1 billion Year 1; **-£1.7 billion/yr** steady state) is isolated strictly as an unadded memo line (RP-1, para. 1.32–1.33, 6.11, 7.3).

[FIGURE_SLOT: pp1_fig1_perimeter_bridge.png]

*Figure 1: Zero-residual decomposition of DWP's £87.65 billion 2026 to 2027 Great Britain Universal Credit spending perimeter across 6.70 million paid households. Source: Project DELTA Fiscal Model v0.5.1 (Table 2A) and RP-1 Table 1.1.*

## Macroeconomic, Baseline and Optimism Bias Stress Tests

Transparent risk disclosure is essential for OBR and Treasury scrutiny. Model v0.5.1 stress-tests eight primary fiscal risk channels alongside HM Treasury Green Book Optimism Bias ceilings:

* **Frozen-2024 LHA Catch-Up and High-Basket Gating:** Full Day-1 catch-up from frozen April 2024 nominal LHA ceilings to live 2026 to 2027 34th-percentile rents represents an explicit upper sensitivity of **+£1.1 billion to +£1.6 billion/yr**, absorbed cleanly inside Portfolio A+'s -£2.05 billion Year 5 surplus. Upgrading Component 1 from £60.00/wk to the **£66.00/wk High-Basket** (+£2.86 billion central; range **+£2.8 billion to +£3.1 billion/yr**) is explicitly gated on Portfolio A+ (and the quarantined ~£4.9 billion to £5.0 billion Optional Inheritance Tax Reform Reserve if paired with simultaneous LHA catch-up) (RP-1, para. 2.6, 8.7, 8.10–8.11).
* **Macroeconomic, Caseload and Behavioural Shocks:** A ±20% Ofgem wholesale energy tariff shock shifts annual PSCBD by **±£2.0 billion** (mitigated via a 24-month DESNZ/CCS hedging corridor and PRS Band C clawbacks). A +100 bps unemployment and gilt-yield recession shock adds **+£1.8 billion/yr** (cushioned by the 25% Hub wave buffer and Policy Paper 3's mortgage bridge). Scaling nil-award partial-month taper absorption from 6.70 million to 7.20 million households adds **+£0.6 billion to +£1.4 billion/yr**; in-work labour supply variance spans **-£0.4 billion to +£0.5 billion/yr**; and a -11% behavioural shortfall in RP-4 tax yield (£27.3 billion vs £30.7 billion) adds **+£3.4 billion/yr** (cushioned by the -£2.05 billion surplus and Optional IHT Reserve) (RP-1, Table 8.1).
* **Green Book Optimism Bias Ceilings:** Operational delivery embeds explicit HM Treasury Green Book Optimism Bias contingencies—**200% IT Optimism Bias** (£140 million base to **£420 million** ceiling) and **51% building retrofit Optimism Bias** on Component 7B State Core Hubs (£1.1 billion base to **£1.7 billion** ceiling) (RP-1, para. 3.31, 9.9).

[FIGURE_SLOT: pp1_fig4_fiscal_and_sensitivities.png]

*Figure 2: Consolidated Ledger 1 Post-Tax PSCBD and PSNB trajectories across Years 1 to 50 under Portfolio A+ and Portfolio B (Panel A), paired with annual Ledger 1 borrowing sensitivities across key parameter and macroeconomic shocks (Panel B). Source: Project DELTA Fiscal Model v0.5.1 (Tables 1 and 1A) and RP-1 Table 8.1.*

## Compact Parameter and Macro Sensitivity Table

**Sign convention:** Positive (+) increases annual public sector borrowing relative to the central Model v0.5.1 baseline; negative (-) reduces borrowing (expands surplus); exact structural zeros display as 0.0. All figures in £ billion per year, constant 2026 prices.

| Sensitivity Channel | Perturbed Parameter Range | Low-Cost (£bn) | High-Cost (£bn) | Structural Mitigation / Governance Rule |
|---|---|---:|---:|---|
| LHA Frozen-2024 Catch-Up | Live 2026–27 34th-pct catch-up | 0.0 | +1.6 | Range +£1.1bn–£1.6bn; absorbed in Portfolio A+ (-£2.05bn) |
| Comp 1 High-Basket (£66/wk) | +10% dietary/rural (£31.5bn gross) | 0.0 | +3.1 | Central +£2.86bn; gated on Portfolio A+ / Optional IHT |
| Nil-Award Caseload Scaling | 7.20m vs 6.70m paid HHs | +0.6 | +1.4 | Accrual RTI smooths partial awards; bounded |
| CCS Energy Bulk Discount | 10.5% lead vs 0% cash parity | 0.0 | +1.15 | Breaks even vs cash at 2.0%–3.0% (5% adds +£0.6bn) |
| In-Work Labour Supply | +2.5% to -2.0% in-work hours | -0.4 | +0.5 | Unified 55% net taper (down from 75%–85% with CTR) |
| Macro Shock A: Energy Tariffs | ±20% Ofgem price cap | -2.0 | +2.0 | 24-month DESNZ/CCS hedging + PRS Band C clawback |
| Macro Shock B: Recession/Gilts | -50 bps to +100 bps shock | -0.9 | +1.8 | 25% Hub wave buffer + PP-3 mortgage bridge |
| RP-4 Tax Behavioural Yield | +10% (£33.8bn) to -11% (£27.3bn) | -3.1 | +3.4 | Cushioned by -£2.05bn Yr 5 surplus + Optional IHT Reserve |

*Source: Project DELTA Fiscal Model v0.5.1 and RP-1 Table 8.1. Component 6B Appliance ICR (51%–83% PV recovery) generates negligible (<£0.05bn) annual PSNB variance.*

## Dual-Ledger Quarantine and Reverse Break-Even Discipline

Project DELTA enforces a programmatic **Dual-Ledger Firewall** across all 62 automated `pytest` verification checks (UK Government Analysis Function "Duck Book" standards):

* **£0.0 Billion Ledger 1 Prevention Credit:** Conditional cross-departmental savings are strictly quarantined in **Ledger 2**, spanning **Low (-£0.6 billion Year 1 to -£6.0 billion Year 50)**, **Central (-£1.8 billion to -£17.1 billion)**, and **High (-£2.7 billion to -£26.5 billion)**, with the High Temporary Accommodation component asymptotically hard-capped strictly below MHCLG's **£2.93 billion** RO4 English gross outturn (£0.44 billion Year 1 to £2.87 billion Year 50) (RP-1, para. 6.2, 6.6).
* **Reverse Break-Even and Unaggregated Civic Hours:** Under DWP Working Paper 86 methodology, Component 7A Voluntary Hubs break even in societal terms at **1.3 weeks** (9 days) faster job entry and in narrow Exchequer cash terms at **5.8 weeks** (41 days)—tracked strictly as a post-rollout Ledger 2 evaluation hurdle. Unaggregated civic-capacity streams (980 million household hours, 3.5 million voluntary-sector hours, 1.2 million MP casework hours) carry **£0.0 billion** Ledger 1 credit and are never monetised (RP-1, para. 3.37, 5.9).

## Three-Question HMT and OBR Technical Q&A

**1. Why not raise the Universal Credit taper from 55% to 58% to part-fund LHA catch-up?**
Raising the taper to 58% would re-introduce work disincentives across low-paid working families and undermine the core labour-supply case for centralising 100% Council Tax Reduction. Portfolio A+'s -£2.05 billion Year 5 current-budget surplus already absorbs the +£1.1 billion to +£1.6 billion LHA catch-up sensitivity without eroding marginal work incentives (RP-1, para. 3.38, 8.7).

**2. Why exclude -£1.7 billion/yr of mechanical first-round VAT reflows from Stability Rule solvency?**
Excluding mechanical VAT net of financing drag (-£1.1 billion Year 1; -£1.7 billion steady state) prevents circular revenue scoring and mirrors conservative OBR treatment when welfare transfers shift household spending toward zero-rated groceries and 5%-rated domestic fuel (RP-1, para. 1.33, 6.2).

**3. How does the 65% to 100% Year 1 to Year 4 spending ramp align with Day-1 household protection?**
Phase 0 delivers immediate Day-1 protection to 100% of Great Britain's 6.70 million paid households on existing DWP payment rails (debt freeze, Bedroom Tax repeal, LHA, interim cash proxies). The 65% → 85% → 95% → 100% ramp tracks staged capital and supplier-pipe activation—Section 36 utility/ITSO cutovers, Component 6 repair scaling, and 180,000 State Core Hub spaces—not claimant rationing (RP-1, para. 1.30, 6.11, 9.11).