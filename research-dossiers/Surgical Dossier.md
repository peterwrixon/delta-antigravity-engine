# Surgical Empirical Verification Dossier for Project DELTA v0.3.0 Baseline Lock (December 2026)

This verification dossier independently audits every provisional parameter (`badge_A_to_E = C/D` or `phase2_refinement_flag = true`) across Project DELTA's three target workstreams against primary UK official statistics, HM Treasury Budget 2024–2026 policy costings, OBR Economic and Fiscal Outlooks through October 2026, and independent microsimulation analyses as of December 2026. Five empirical findings require immediate patching before locking `v0.3.0`. First, DWP's August 2026 Universal Credit (UC) outturn run-rate (`6.7 million` paid Great Britain households at `£1,090/month`, annualising to `£87.64bn`) reconciles the `£87.65bn` 2026/27 Spring Forecast anchor to within `£0.01bn`, eliminating Table 2A's unallocated `£5.5bn` residual. Bottom-up triangulation against official DWP housing, childcare, carer, and health benchmarks further indicates that `v0.2.0` understated both status-quo UC Housing Element (`~£26.2bn` vs. `£18.5bn`) and Replaceable Ordinary Allowances (`~£42.8bn` vs. `£34.0bn`) while substantially overstating UC Childcare (`£0.8bn` vs. `£2.6bn`) and eroding Managed Migration Transitional Protection (`~£1.35bn` vs. `£4.8bn`). Second, Table 2B's Comp 4 transport outlay (`£10.80bn`) overstates eligible costs by `£1.32bn/yr` (`£9.48bn` for age 5–18 passes; `£9.36bn` for age 5–15) due to three compounding errors: an unsupported `28.0%` couple share (versus `16.4%` implied by DWP's `8.36m` adult claimants across `7.2m` households), an overstated `18.0%` rural share (versus `~12.0%` calibrated to DEFRA's November 2026 RUC21 demography and deprivation gradients), and unfiltered child passes that ignore `~24%` preschool children (ages 0–4) and `~27.8%` living in universal free-bus jurisdictions (London, Scotland, and Greater Manchester 11–18s).  

Third, auditing all 11 measures in `tax_packages_2026.yaml` against measures already enacted across Autumn Budget 2024, Spring Statement 2025, Autumn Budget 2025, Finance Act 2026, and Autumn Budget 2026 (28 October 2026) uncovers severe double-counting and one major structural costing error. Enacted overlaps eliminate `~90%` of `TAX-IHT-REFORM` as drafted (APR/BPR cap, AIM 50% cut, and April 2027 pension inclusion are law), `~60%` of `TAX-PASSIVE-RENTAL-NICS` (property and savings Income Tax already rose `+4pp` to `24%/44%/49%`), all gambling-duty headroom inside `TAX-DST-AVIATION-GAMBLING` (Remote Gaming Duty hit `40%`, Remote Betting `25%`, Machine Games Duty `25%`), and most of `TAX-HMRC-COMPLIANCE` (`~£12.2–£13.4bn/yr` is already booked against the revised `£59.2bn` 2024–25 tax gap), while IFS modelling confirms a uniform `30%` flat pension relief yields only `~£3.0bn/yr` rather than `£6.97bn` because raising basic-rate relief costs `£5–£6bn/yr`. Unreformed, the portfolios collapse from `£42.3bn` to `£30.4bn` (Labour, or `£26.4bn` without IHT redesign) and from `£40.1bn` to `£25.0bn` (Liberal Democrats, or `£21.0bn` without IHT redesign). Executing five targeted redesigns — dropping Passive Rental NICs, capping higher/additional-rate pension relief at `30%` only (`£6.2bn`), pivoting IHT to Residence Nil-Rate Band and gift reform (`£5.0bn`), stripping gambling from DST/Aviation, and restoring permanent banking taxation — locks strictly incremental mature yields cleanly inside the **`£34–£36bn/yr`** target band at **`£35.7bn/yr`** (Labour) and **`£34.6bn/yr`** (Liberal Democrats), though realistic Self-Assessment and valuation lags lower Year 1 cash receipts to **`£9.0–£9.2bn`**.  

Fourth, on RP-3 mortgage arrears rescue, neither the FCA nor UK Finance publishes longitudinal 6-month or 12-month cure rates for Mortgage Charter switches, and borrowers already in arrears are legally excluded from automatic Charter switches (falling instead under tailored MCOB 13 / PS24/2 forbearance), warranting a cautious downward revision of `mortgage_month6_fca_restructuring_cure_rate` from `0.65` to **`0.55`** (`0.45–0.65`, retaining Badge `D`). Meanwhile, UK Finance Q3 2026 (`76,080` homeowner arrears `≥2.5%`; `~4,750/yr` UK homeowner possessions) and MoJ England & Wales court data (`20,489` claims → `4,369` bailiff repossessions over Q4 2025–Q3 2026) show Table 5's `35,000` annual intake implies an unattainable `6,650` prevented repossessions at a `19.0%` hurdle. However, MHCLG's 2025/26 Revenue Outturn (`RO4`) reveals English councils spent **`£2.93bn` gross** (`£1.47bn` council net plus `£1.46bn` DWP Housing Benefit subsidy and resident contributions) across `~133,800` average Temporary Accommodation (TA) households — putting true whole-of-government 1-year net marginal TA cost at **`~£19,500/household-year`** (gross `£21,898`; nightly-paid/B&B blended `£27,825`), cutting the RP-3 break-even hurdle to **`9.7%`** (`8.7%` gross; `4.3%–4.9%` over a modal 2-year family stay). All remaining Phase 2 microdata gaps — direct DWP Autumn 2026 `.xlsx` element cells, Stat-Xplore LSOA rural/family cross-tabs, EHS 2025–26 energy efficiency (due January 2027), H-CLIC mortgage-specific homelessness conversions, and paused Scottish repossession statistics — are explicitly flagged.  

## 1. DWP Universal Credit 2026/27 Spending Bridge, Joint Caseload Strata & Transport Eligibility (GB)

### 1.1 Reconciling the DWP £87.65bn 2026/27 UC Forecast and Eliminating Table 2A's £5.5bn Residual

DWP's official publication hub _Benefit expenditure and caseload tables 2026_ (updated **24 November 2026**, Great Britain, nominal cash terms; `https://www.gov.uk/government/publications/benefit-expenditure-and-caseload-tables-2026`) hosts both the Spring 2026 release (_Outturn and forecast tables: Spring Forecast 2026_, `https://assets.publishing.service.gov.uk/media/69dcdc8c6b695d635c34dcc4/outturn-and-forecast-tables-spring-forecast-2026.xlsx`, the source of DELTA's `£87.6494bn` anchor) and the updated Autumn 2026 workbook (_Benefit expenditure and caseloads tables: autumn 2026_, `https://assets.publishing.service.gov.uk/media/6b00617707e86cba56db9779/Benefit-Expenditure-and-Caseloads-Tables-Autumn-2026..xlsx`), aligned to the OBR's _Economic and fiscal outlook – October 2026_ (published **28 October 2026**; `https://obr.uk/efo/economic-and-fiscal-outlook-october-2026/`). Direct cell-level parsing of the two `.xlsx` files was unavailable, so the exact `£87.6494bn` Spring 2026 cell could not be re-read directly from the spreadsheet. However, two independent primary checks validate the macro perimeter closely. First, OBR's _Economic and fiscal outlook – October 2026_, **Table 5.6** (_Total welfare spending: changes since March_, UK, 2026/27 nominal; `https://www.gov.uk/government/publications/october-2026-economic-and-fiscal-outlook/economic-and-fiscal-outlook-october-2026`) holds total 2026/27 UK welfare spending at **`£352.7bn`** (up from `£333.8bn` in 2025/26) and records explicit 2026/27 upward UC revisions of **`+£0.2bn`** from UC health-related caseloads and **`+£0.1bn`** from UC fraud and error assumptions, implying an Autumn 2026 GB UC 2026/27 forecast of roughly **`~£87.95bn`** (range `£87.65–£88.10bn`, subject to any unshown macro-uprating adjustments in the Autumn `.xlsx`). Second, care is required not to conflate DWP's GB UC-only forecast (`£87.65–£87.95bn`) with the OBR's broader UK _Universal Credit and legacy equivalents_ aggregate — reported at **`£96.9bn`** for 2026/27 (`£92.8bn` in 2025/26, rising to `£110.7bn` by 2031/32) — which adds Northern Ireland expenditure and residual working-age legacy ESA, Housing Benefit, Income Support, and JSA.  

Crucially, DWP's _Universal Credit quarterly statistics, 29 April 2013 to 13 August 2026_ (published **17 November 2026**, Great Britain; `https://www.gov.uk/government/statistics/universal-credit-statistics-29-april-2013-to-13-august-2026/universal-credit-quarterly-statistics-29-april-2013-to-13-august-2026`) demonstrates that Table 2A's `-£5.5bn` "taper/capital/timing variance" is a modelling artefact rather than an unallocated slice of DWP expenditure. In August 2026 — capturing post-April 2026 uprating and two-child limit abolition — **`6.7 million` paid GB UC households** (`93%` of `7.2 million` total households) received a mean monthly payment of **`£1,090`** (up from `£1,040` in August 2025, per DWP's 17 November 2026 release as tabulated in Universal Credit Calculator's statistical summary). Annualising that outturn (`6.7 million × £1,090 × 12`) equals **`£87.636 billion`**, matching the `£87.6494bn` 2026/27 forecast to within `£0.013bn` (`0.015%`). The gap between `8.4 million` people on UC and `6.7 million` paid households simply reflects joint couple claims (`~1.2m` second adults) plus `0.5m` nil-award households (`£0` paid), not unallocated expenditure. Moreover, DWP's Autumn 2026 Workbook Notes (Notes 41–51, 94, 103, 121) explain that because UC is paid as a single tapered award, DWP applies analytical eligibility assumptions to apportion _net-of-taper_ expenditure exhaustively across statutory elements so the elements sum exactly to total UC spend. Separately, DWP's _Universal Credit deductions statistics, September 2025 to August 2026_ (published 17 November 2026, GB; `https://www.gov.uk/government/statistics/universal-credit-statistics-29-april-2013-to-13-august-2026/universal-credit-deductions-statistics-september-2025-to-august-2026`) shows `3.3m` households (`47%`) had an average `£53/month` deducted (`£2.10bn/yr` annualised — `32%` advance repayments, `23%` government debts, `11%` third-party debts, governed since April 2025 by the `15%` Fair Repayment Rate cap, with `21%` at the cap and `3%` above for last-resort arrears). Because advances and debt recoveries are balance-sheet transactions rather than entitlement reductions, total UC expenditure reflects awards net of the `55%` earnings taper, capital tariff (`£4.35/£250` between `£6,000` and `£16,000`), sanctions (`5.3%` sanction rate in Aug 2026), and the Benefit Cap (`160,000` capped UC households × `£346/month` = `£0.66bn/yr` in May 2026).  

Two enacted April 2026 statutory reforms fundamentally shift the 2026/27 UC element weights and must be locked into DELTA's matched counterfactual. First, the **Universal Credit (Removal of Two Child Limit) Act 2026** received Royal Assent on **18 March 2026** and abolished the two-child limit from **6 April 2026** across Great Britain (with separate Northern Ireland adoption), paying `£303.94/month` (`£3,647.28/yr`) for every eligible child (`£351.88/month` for an eldest child born before 6 April 2017). HM Treasury's _Budget 2025_ (`https://www.gov.uk/government/publications/budget-2025-document/budget-2025-html`) and House of Commons Library Research Briefing CBP-10474 (23 January 2026; `https://commonslibrary.parliament.uk/research-briefings/cbp-10474/`) score its net Exchequer cost at **`£2.4bn` in 2026/27**, rising to `£2.6bn` (2027/28), `£2.8bn` (2028/29), `£3.1bn` (2029/30), and `£3.2bn` (2030/31). DWP's initial outturn evaluation (_Statistics on the impact of removing the 2-child limit from Universal Credit, May 2026_, published 17 November 2026, GB; `https://www.gov.uk/government/statistics/statistics-on-the-impact-of-removing-the-2-child-limit-from-universal-credit-may-2026`) confirms **`1,568,480` children** lived in GB UC families whose awards rose in May 2026, lifting **`301,720` children** out of relative AHC low income immediately (`450,000` UK children projected by FYE 2030). However, because the Benefit Cap remained frozen (`£22,020/yr` outside London; `£25,323/yr` in London), DWP's _Benefit Cap statistics to May 2026_ (published 22 September 2026; `https://www.gov.uk/government/statistics/benefit-cap-number-of-households-capped-to-may-2026/benefit-cap-number-of-households-capped-to-may-2026`) recorded a **`+48%` quarterly jump** in capped UC households (from `107,000` to `160,000`, `81%` with children and `70%` lone parents; three-child capped families surged from `26,000` to `48,000`), clawing back part of the child-element gain for high-rent non-working families. Second, the **Universal Credit Act 2025** rebalanced UC from **6 April 2026**: Standard Allowances rose **`+6.2%`** (`3.8%` CPI plus `2.3%` real statutory uplift) to `£424.90/mo` (single 25+), `£338.58/mo` (single <25), `£666.97/mo` (couple 25+), and `£528.34/mo` (couple both <25) — rising again in April 2027 to `£443.21` / `£353.87` / `£695.71` / `£551.11` — while the LCWRA (health) element split into **`£429.80/mo`** for protected pre-April 2026, Severe Conditions Criteria, and terminally ill claimants versus **`£217.26/mo`** (frozen through 2029/30) for new post-April 2026 LCWRA claimants.  

Because direct `.xlsx` tab reads of DWP's `Universal Credit` breakdown were unavailable, the element-level decomposition in Table 1 triangulates every published official anchor (housing support totals, childcare outturns, carer expenditure, standard allowance baseline, two-child limit costings, and May/August 2026 caseload shares) into a fully closed, zero-residual bridge summing to `£87.65bn`. Three structural corrections to Table 2A are firmly anchored by primary publications even ahead of Phase 2 `.xlsx` cell verification. First, **UC Housing Element (`UCHE`) was understated by roughly `£7.7bn`**: DWP's _Guidance and methodology: Benefit expenditure and caseload tables_ (updated 24 November 2026; `https://www.gov.uk/government/publications/benefit-expenditure-and-caseload-tables-guidance-and-methodology/benefit-expenditure-and-caseload-tables-information-and-guidance`) confirms 2026/27 GB total housing benefits expenditure (Housing Benefit plus UCHE) is **`£38.7bn`** (Spring 2026: `£38.8bn`). With OBR October 2026 Detailed Expenditure Tables showing non-JSA Housing Benefit at `£12.2bn` in 2025/26 and ordinary working-age Housing Benefit legally closed on **1 July 2026** (leaving `~1.1m` pension-age claims plus residual supported/temporary accommodation HB totalling `~£11.5–£12.5bn` in 2026/27), net 2026/27 GB UCHE sits cleanly at **`£26.2bn`** (range `£25.5–£27.2bn`), cross-checked by UK Housing Review 2026 Table 111a's `4.48m` assessed housing-element households (`~£32bn` gross prior to average earnings taper apportionment). Rebasing Comp 5's status-quo counterfactual from `£18.5bn` to `£26.2bn` requires raising Comp 5 Reformed Gross symmetrically by `£7.7bn` (preserving the `+£3.4bn` marginal spend covering LHA 30th-percentile relinking — independently costed at `£2.0bn/yr` by the Resolution Foundation in 2026 — alongside Council Tax Reduction and deposit calls).  

Second, **UC Childcare Element was overstated by `~£1.8bn`**: DWP's _Universal Credit childcare element statistics to August 2026_ (published 17 November 2026, GB; `https://www.gov.uk/government/statistics/universal-credit-statistics-29-april-2013-to-13-august-2026/universal-credit-childcare-element-statistics-to-august-2026`) records just **`143,000` households** (`116,000` single, `26,000` couple, covering `197,000` children; down `13%` YoY) receiving a mean **`£420/month`** (`£0.72bn/yr` annualised), falling from `164,000` households at `£400/month` (`£0.79bn/yr`) in May 2026 following DfE's September 2025 rollout of 30 funded childcare hours from age 9 months. Accounting for autumn term peaks and late reporting bounds FY 2026/27 GB spend at **`£0.80bn`** (`£0.72–£0.90bn`) — confirming `v0.2.0`'s `£2.6bn` likely conflated UC Childcare with Tax-Free Childcare and employer vouchers (`£1.8bn` combined in IFS's 2025/26 early-years breakdown). Third, **Managed Migration Transitional Protection (`TP`) and specialist disability/carer lines were overstated by `~£9.0bn` combined**: managed migration peaked in December 2025 (`1.7m` people) and declined to `1.6m` households (`19.8%` of claimants) by August 2026, with April 2026's `+6.2%` Standard Allowance rise and two-child limit abolition eroding TP pound-for-pound to an estimated **`~£1.35bn`** (`£1.0–£1.8bn`). Meanwhile, DWP's _Annex B: DWP Evidence Pack_ (Deposited Paper `DEP2026-0466`, p. 14, Spring 2026 estimates for 2025/26; `https://data.parliament.uk/DepositedPapers/Files/DEP2026-0466/Annex_B__DWP_Evidence_Pack.pdf`) verifies UC Carer Element at **`£1.7bn`** (`1,035,000` people) in 2025/26 — scaling to **`~£1.9bn`** (`£1.8–£2.1bn`) in 2026/27 (`£209.34/mo`, `>1.2m` households in May 2026 per CSJ) — and notes that its `£24.5bn` _Universal Credit (health)_ figure covers _total_ awards (including Standard Allowance and Housing) paid to `3.1m` health-condition claimants. Isolating the _pure_ LCWRA statutory element (`39%` of households, post-April 2026 split rates) implies **`~£12.6bn`** net (`£12.0–£13.8bn`), while Disabled Child Additions (`9%` / almost `620,000` households in May 2026 per CSJ, where DWP's Evidence Pack Footnote 3 notes no standalone estimate was tabulated) imply **`~£2.0bn`** net (`£1.8–£2.4bn`). Finally, CSJ's _State of Dependency_ (October 2026, p. 47–49, Figure 2.3 citing DWP _Benefit expenditure and caseload tables 2026_) confirms the Standard Allowance consumed **`£29bn`** in 2025/26 expressed in **2026/27 prices**; adding the `+2.3%` real April 2026 uplift and final migration growth places 2026/27 Standard Allowance at **`~£29.8bn`** (`£29.0–£31.5bn`), leaving **`~£13.0bn`** (`£12.5–£14.5bn`) for the Child Element net of working-family earnings taper and Benefit Cap (explicitly embedding the `£2.4bn` two-child limit abolition).  

|Statutory UC Element (GB, 2026/27 Nominal)|v0.2.0 Table 2A (£bn)|Triangulated Dec 2026 Allocation (£bn)|Uncertainty Range (£bn)|DELTA Perimeter Treatment|Primary Verification Anchor & Vintage|
|---|---|---|---|---|---|
|**Standard Allowance**|_(in £34.0bn)_|**£29.80bn**|£29.0–£31.5bn|Replaceable Ordinary (Comps 1–4)|CSJ Fig. 2.3 citing DWP Tables 2026 (`£29bn` 25/26 in 26/27 prices) + `+2.3%` real Apr 2026 uplift|
|**Child Element** _(incl. £2.4bn 2CL abolition)_|_(in £34.0bn)_|**£13.00bn**|£12.5–£14.5bn|Replaceable Ordinary (Comps 1–4)|Budget 2025 Table 4.1 (`£2.4bn` 2CL removal) + `~5.35m` paid-HH children net of taper & Benefit Cap|
|**Subtotal: Replaceable Ordinary Allowances**|**£34.0bn**|**£42.80bn**|**£41.5–£44.5bn**|**Replaces Status Quo Comps 1–4 (`+£8.8bn` credit)**|Exhaustive net-of-taper allocation (pending Phase 2 `.xlsx` tab lock)|
|**Housing Element (`UCHE`)**|**£18.5bn**|**£26.20bn**|**£25.5–£27.2bn**|**Comp 5 Counterfactual (`+£7.7bn` rebase)**|DWP Guidance (24 Nov 2026: `£38.7bn` total GB housing) minus OBR Oct 2026 HB (`~£12.5bn`); UKHR Table 111a|
|**LCWRA / Health Element** _(pure element)_|_(in £18.2bn)_|**£12.60bn**|£12.0–£13.8bn|Retained Specialist (Symmetrical Carry)|CSJ May 2026 (`39%` HHs); DWP Evidence Pack (`£24.5bn` all-element health spend 25/26); Apr 2026 split rates|
|**Carer Element**|_(in £18.2bn)_|**£1.90bn**|£1.8–£2.1bn|Retained Specialist (Symmetrical Carry)|DWP Evidence Pack `DEP2026-0466` p.14 (`£1.7bn` 25/26, `1,035k` people); CSJ May 2026 (`>1.2m` HHs)|
|**Disabled Child Additions**|£3.9bn|**£2.00bn**|£1.8–£2.4bn|Retained Specialist (Symmetrical Carry)|CSJ May 2026 (`9%` / `~620k` HHs) at `£164.79` / `£514.71/mo`|
|**Childcare Element**|£2.6bn|**£0.80bn**|£0.72–£0.90bn|Retained Specialist (Outside Comps 1–4)|DWP Childcare Stats Aug 2026 (`143k × £420 = £0.72bn`) & May 2026 (`164k × £400 = £0.79bn`)|
|**Managed Migration Transitional Protection**|£4.8bn|**£1.35bn**|£1.0–£1.8bn|Retained Eroding Protection|DWP Aug 2026 (`1.6m` migrated HHs, peaking Dec 2025); eroded by Apr 2026 SA & 2CL increases|
|**Subtotal: Retained Specialist & Transitional**|**£29.5bn**|**£18.65bn**|**£17.5–£20.5bn**|**Carried Symmetrically (`-£10.85bn` vs v0.2.0)**|Sum of verified/triangulated specialist & eroding elements|
|**Unallocated Taper / Timing Residual**|**£5.5bn**|**£0.00bn**|**£0.00bn**|**Eliminated**|Verified by Aug 2026 run-rate (`6.7m × £1,090 × 12 = £87.64bn`) & DWP Workbook Notes 41–51|
|**TOTAL 2026/27 GB UC EXPENDITURE**|**£87.65bn**|**£87.65bn**|**£87.65–£88.1bn**|**Spring 2026 Anchor (Autumn 2026: `~£87.95bn`)**|DWP Spring 2026 Tables (`£87.6494bn`); OBR Oct 2026 Table 5.6 (`+£0.3bn` listed UC revisions)|

 

### 1.2 August 2026 Joint Caseload Strata & English Housing Survey Tenure-EPC Calibration

**Family Type, Nil-Award Composition & Dependent Children (August 2026, GB):** DWP's _Universal Credit quarterly statistics to 13 August 2026_ (published 17 November 2026, GB; `https://www.gov.uk/government/statistics/universal-credit-statistics-29-april-2013-to-13-august-2026/universal-credit-quarterly-statistics-29-april-2013-to-13-august-2026`) verifies **`7.2 million` total UC households** (`8,362,513` adult claimants, `19.7%` of GB working-age residents aged 16–64), divided into **`6.7 million` paid households (`93%`)** and **`0.5 million` nil-award households (`7%`)**. Among paid households, exactly **`44.1%`** have dependent children (**`2,954,700` paid families with children**, leaving `3,745,300` without children), with mean August 2026 payments spanning **`£830/month`** (_Single, no children_) to **`£1,470/month`** (_Couple, with children_). Because DWP's quarterly bulletin omits exact headcounts for each of the four family types (published inside Stat-Xplore series `22230–22235`) and excludes nil-award households from demographic cuts, Table 2 triangulates the four-way split from secondary 2026 Stat-Xplore extracts — MacroDataHub (`3.76–3.79m` _Single, no children_) and PolicyEngine UK's Stat-Xplore targets (`2.23m` _Single, with children_, `0.28m` _Couple, no children_, `0.90m` _Couple, with children_) — constrained to DWP's exact August 2026 identities. Notably, those four all-household counts sum to `7.18m` households and `8.36m` adult claimants (`3.77 + 2.23 + 2 × [0.28 + 0.90] = 8.36m`), matching DWP's `8,362,513` claimant count and locking the couple share at **`16.4%`** (falsifying `v0.2.0` Table 2B's `28.0%` couple assumption). Per DWP guidance, the **`0.5m` nil-award households** consist primarily of in-work claimants whose assessment-period earnings (including two-payday months) tapered UC to `£0`, plus pending new claims, sanctions, or capital `>£16,000`; exact nil-award family/tenure strata require Phase 2 Stat-Xplore access.  

To verify dependent children independently, DWP's _Universal Credit Low Income (UCLI) statistics: May 2025 to May 2026_ (published **17 November 2026**, GB; `https://www.gov.uk/government/statistics/universal-credit-low-income-ucli-statistics-may-2026/universal-credit-low-income-statistics-may-2025-to-may-2026--2`) reports **`2.8 million` children** in UC families in relative AHC low income representing **`48.3%`** of all children in UC families (alongside `3.8m` adults at `47.9%` and `6.6m` total individuals at `48.1%`). Inverting that official ratio (`2.8m ÷ 0.483`) implies **`5.80 million` dependent children** (`5.69–5.90m` accounting for `0.1m` rounding) across UCLI-scoped UC families (`~7.93m` adults). Scaling conservatively to the `6.7m` paid-household cohort yields a central estimate of **`~5.35 million` dependent children** (range **`5.20m–5.80m`** depending on whether UCLI excludes nil-award families entirely), equating to a **mean of `1.81` dependent children per paid family with children** (range `1.76–1.96`; `1.85` across `3.13m` total UC families with children). This confirms `v0.2.0` Table 2B's `4,361,700` child count (`1.48`/family) understated post-migration GB UC children by roughly `1.0 million`.  

**Housing Tenure & Rural–Urban Strata (2026, GB):** Primary DWP Stat-Xplore tenure counts reproduced in the _UK Housing Review 2026_, **Table 111a** (`https://www.ukhousingreview.org.uk/ukhr26/tables-figures/pdf/26-111.pdf`) — corroborated by DWP's _Annual DWP Benefits Statistics Compendium 2026_ (March 2026: `4.5m` assessed, **`4.3m` in payment**; `https://www.gov.uk/government/statistics/annual-dwp-benefits-statistics-compendium-2026/annual-dwp-benefits-statistics-compendium-2026`) and CSJ's May 2026 extraction (`63%` of `7.16m` households) — establish **`4,479,090` GB UC households assessed for the housing costs element** in 2026: **`2,646,191` (`59.1%`) in the Social Rented Sector (`SRS`)**, **`1,702,174` (`38.0%`) in the Private Rented Sector (`PRS`)**, and **`130,734` (`2.9%`) in Other/Unknown tenures**. Table 111b further verifies that **`57.8%`** of GB PRS UC households (`57.9%` England, `68.3%` Wales, `46.2%` Scotland, `48.1%` London) paid rents above frozen LHA rates in 2026 (corroborated by Resolution Foundation and Citizens Advice at `58%`). Deducting `4.30m` paid housing-element units from `6.70m` paid UC households leaves **`~2.40m` (`35.8%`) with No Housing Element** (owner-occupiers, adults living with relatives, and supported/TA claimants on residual HB; `~2.72m` / `37.8%` across all `7.2m` households); disaggregating owner-occupiers inside No-Housing-Element requires Phase 2 FRS/EHS microdata. On geography, DWP does not publish an official ONS RUC21 split for UC households. However, DEFRA's _Statistical Digest of Rural England: Key Findings_ (updated **11 November 2026**, England, RUC21, mid-2024 population; `https://www.gov.uk/government/statistics/key-findings-statistical-digest-of-rural-england/key-findings-statistical-digest-of-rural-england`) reports that only **`17.0%`** of England's _total_ population lives in rural settlements — of whom **`27%`** are aged 65+ (reducing rural working-age population share to `~15%`). Combined with DEFRA's _Communities and Households Statistics_ (11 November 2026, MHCLG IMD 2025: only **`1%`** of rural residents live in England's most deprived decile vs. **`12%`** urban, and `9%` vs. `35%` in the most deprived `30%`; `https://assets.publishing.service.gov.uk/media/6af33a80d6f102e67326eb46/4_Communities_and_Households__11_11_26.pdf`), DEFRA's _Rural Economic Bulletin_ (14 October 2026, Table DB/DD: `2.2%` rural Q4 2025 claimant count), and Cumbria's `15.9%` August 2026 UC rate versus `19.7%` GB, the empirically bounded GB rural UC share is **`~12.0%`** (range **`11%–13%`**) — decisively lower than `v0.2.0` Table 2B's `18.0%` (`1.21m` households).  

|Caseload Stratum (GB, Aug 2026 Vintage)|Paid UC Households (`6.70m`)|Share of Paid (%)|All UC Households (`7.20m`)|Share of All (%)|Key Auxiliary Metric & Official / Secondary Source|
|---|---|---|---|---|---|
|**Family Type: Single, no children**|~3,484,000|52.0%|~3,770,000|52.4%|Aug 2026 mean payment **`£830/mo`** (DWP Aug 2026; MacroDataHub Stat-Xplore extract)|
|**Family Type: Single, with children**|~2,117,200|31.6%|~2,230,000|31.0%|`70%` of Benefit-Capped UC HHs (DWP May 2026; PolicyEngine Stat-Xplore extract)|
|**Family Type: Couple, no children**|~261,300|3.9%|~280,000|3.9%|Highest Carer Element share (DWP Aug 2026; PolicyEngine Stat-Xplore extract)|
|**Family Type: Couple, with children**|~837,500|12.5%|~900,000|12.5%|Aug 2026 mean payment **`£1,470/mo`** (DWP Aug 2026; PolicyEngine Stat-Xplore extract)|
|_Memo: All Households with Children_|**_2,954,700_**|**_44.1%_**|_~3,130,000_|_43.5%_|**`~5.35m` paid-HH children** (`5.2–5.8m`; mean `1.81`/paid family; UCLI May 2026: `5.80m`)|
|**Tenure: Social Rented Sector (SRS)**|~2,540,000|37.9%|2,646,191|36.8%|Exact assessed count from _UK Housing Review 2026_ Table 111a (DWP Stat-Xplore)|
|**Tenure: Private Rented Sector (PRS)**|~1,634,000|24.4%|1,702,174|23.6%|**`57.8%`** face LHA rent shortfall (_UKHR 2026_ Table 111b)|
|**Tenure: Other / Unknown HE**|~126,000|1.9%|130,734|1.8%|Shared ownership / non-standard tenures (_UKHR 2026_ Table 111a)|
|**Tenure: No Housing Element / Owner-Occ.**|~2,400,000|35.8%|~2,721,000|37.8%|Derived from DWP Compendium Mar 2026 (`4.3m` paid HE / `4.5m` assessed)|
|**Geography: Urban (ONS RUC21)**|~5,896,000|~88.0%|~6,336,000|~88.0%|Calibrated from DEFRA Digest Nov 2026 & RUC21 claimant gradients (range `87%–89%`)|
|**Geography: Rural (ONS RUC21)**|~804,000|~12.0%|~864,000|~12.0%|**Replaces v0.2.0 `18.0%`** (range `11%–13%`; Phase 2 LSOA-RUC21 lock)|

 

**English Housing Survey (EHS) EPC Band A–G Distribution by Tenure for Low-Income Households:** MHCLG published the _English Housing Survey 2025 to 2026: headline findings on demographics and household resilience_ on **26 November 2026** (`https://www.gov.uk/government/collections/english-housing-survey-2025-to-2026-headline-findings-on-demographics-and-household-resilience`), confirming that the **2025–26 Housing Quality and Energy Efficiency chapters will not be released until January 2027** (with UKDS microdata due late 2027). As of December 2026, the latest official energy efficiency dataset is therefore **EHS 2024 to 2025: Headline findings on housing quality and energy efficiency, Chapter 2: Energy efficiency** (published **29 January 2026**, 2024 stock data, England; `https://www.gov.uk/government/collections/english-housing-survey-2024-to-2025-headline-findings-on-housing-quality-and-energy-efficiency`, Annex Tables 2.1–2.4), supplemented by the **EHS 2024–25 Housing and Place Fact Sheet** (published 9 July 2026, Annex Tables 13–14; `https://www.gov.uk/government/statistics/english-housing-survey-2024-to-2025-housing-and-place-fact-sheet/english-housing-survey-2024-to-2025-housing-and-place-fact-sheet`) and DESNZ's **Annual Fuel Poverty Statistics in England, 2026 (2025 projected data)** (published March 2026; `https://assets.publishing.service.gov.uk/media/6a733816201b38b4dc3c2854/2026-fuel-poverty-statistics-report.pdf` and House of Commons Library CBP-8730, 16 November 2026). Importantly, neither MHCLG nor DESNZ publishes a standalone cross-tabulation of EPC Bands A–G disaggregated simultaneously by tenure _and_ UC/benefit receipt (nor separate Band F vs. Band G splits within each tenure); locking that exact joint matrix requires Phase 2 UKDS microdata. Weighting the verified EHS 2024–25 tenure vectors by UC paid-household tenure shares yields `61% A–C / 32% D / 5.5% E / 1.8% F–G`, tracking DESNZ's all-tenure low-income FPEER distribution (`65.2% A–C / 27.8% D / 5.2% E / 1.8% F–G`) once the Warm Home Discount's `+3.3` FPEER uplift is accounted for. For Comp 2 thermal modelling, PRS low-income homes bear the sharpest penalty: `17.2%` of English PRS households were fuel poor in 2025 versus `6.5%–6.6%` of owner-occupiers, and rural Band F–G homes faced an average fuel poverty gap of `£1,900/yr` against `£311/yr` for urban fuel-poor homes.  

|Tenure / Low-Income Cohort (England, 2024–2025 Vintage)|Mean SAP|EPC A–B|EPC C|**Total A–C**|EPC D|EPC E|EPC F–G|Mean Upgrade Cost to C|Primary Source & Table Ref|
|---|---|---|---|---|---|---|---|---|---|
|**Social Rented Sector (`SRS`)**|**71** _(LA 71, HA 72)_|**5%**|**69%**|**74%**|**24%**|**2%**|**~0%**|£5,655 _(LA £5,050, HA £6,082)_|EHS 2024–25 Ch. 2, Annex Tables 2.1–2.3|
|**Private Rented Sector (`PRS`)**|**66**|**3%**|**48%**|**51%**|**37%**|**9%**|**3%**|£7,040|EHS 2024–25 Ch. 2, Annex Tables 2.1–2.3|
|**Owner-Occupied**|**67**|**4%**|**49%**|**53%**|**37%**|**7%**|**3%**|£7,869|EHS 2024–25 Ch. 2, Annex Tables 2.1–2.3|
|**All English Dwellings**|**67.6**|**4%**|**52%**|**56.2%**|**35%**|_(9% E–G)_|_(incl. in E–G)_|£7,480|EHS 2024–25 Ch. 2, Annex Tables 2.2–2.3; CBP-9889|
|**Low-Income Households (All Tenures, FPEER 2025)**|—|_(65.2% A–C)_|_(incl. A–C)_|**65.2%**|**27.8%**|**5.2%**|**1.8%**|—|DESNZ Fuel Poverty Stats 2026 (2025 data); CBP-8730|
|**EHS _Low Income Living_ ACORN Group (2024–25)**|—|_(71% A–C)_|_(incl. A–C)_|**71%**|_(29% D–G)_|_(incl. D–G)_|_(incl. D–G)_|—|EHS 2024–25 Housing & Place Fact Sheet, Annex Tables 13–14|

 

### 1.3 Comp 4 Child & Adult Transport Eligibility Audit (Fixing Table 2B)

Auditing Table 2B (`£10.80bn` exact sum across `£10.8bn` rounded headline; `£1.40bn` child passes for `4,361,700` children at `£320/yr`) uncovers three compounding distortions. On the child-age split, DWP Stat-Xplore data extracted for England (Bremner & Co., _Too young to count_, October 2025) records **`911,565` children aged 0–4 in English UC households** (`29.74%` of all English 0–4s); scaling from England (`~86%` of GB children) and 2025–2026 migration growth yields `~1.2–1.3m` preschool children, or **`~24%`** (range `22%–25%`) of the `5.35 million` paid-HH dependent children — consistent with Scottish Stat-Xplore data showing `31%` of UC families with children have a _youngest_ child aged 0–4 (`6%` age 0, `7%` age 1, `6%` age 2, `6%` age 3, `6%` age 4). Because under-5s already travel free on local buses across GB, excluding `24%` leaves **`~76%`** (`~4.07m`) in school and non-advanced post-16 ages **5–18** (`~66%` / `~3.53m` in compulsory school ages **5–15**, and `~10%` / `~0.54m` in ages **16–18**).  

Second, DELTA must deduct jurisdictions that already provide universal free child bus travel so Comp 4 does not double-fund existing devolved or mayoral concessions. Combining UK Housing Review 2026 Table 111a regional UC shares (`London 17.1%`, `Scotland 9.2%`, `Wales 4.9%`, `England ex-London 68.8%`) with regional child-family intensity (`Scotland 38%` of UC HHs have children vs. `44.1%` GB) yields a combined **`27.8%`** (range `26%–29%`) exclusion for ages 5–18 (`27.2%` for ages 5–15): **London's TfL Zip Oyster** (free buses for all under-16s and 16–18s in full-time education) covers **`~17.5%`** (`17.0%–18.5%`) of GB UC school-age children; **Scotland's Under-22s Free Bus Travel Scheme** (universal free travel ages 5–21, _National Bus Travel Concession Schemes (Miscellaneous Amendment) (Scotland) Order 2026_) covers **`~8.2%`** (`7.8%–8.6%`); and **Greater Manchester's expanded `Our Pass 11–16`** (unlimited free bus travel from Year 7 onwards, applications opening **8 December 2026**, joining existing `Our Pass 16–18`) covers a further **`~2.1%`** of GB 5–18s (`~1.5%` of 5–15s). Crucially, **Wales (`4.9%` of GB UC)** must **not** be deducted as free: the Welsh Government's Children and Young Persons' Bus Travel Scheme for ages 5–21 (`https://www.gov.wales/1-bus-fares-young-people-extended-march-2027`, extended 11 September 2026 until **March 2027**, `>9m` journeys) caps fares at **`£1` single / `£3` day** rather than providing free passes (though a reduced top-up if extended permanently could trim `~£30m/yr`). Likewise, England's DfT free-bus offer for 5–15s ran for **August 2026 only**, and statutory Free Home-to-School Transport covers distance-qualified commutes (`>2 miles` primary / `>2–6 miles` secondary) rather than 7-day mobility. Applying both filters (`× 0.76 × [1 − 0.278]`) to `5.35m` paid-HH children yields **`2,935,652` net eligible 5–18 passes (`£0.94bn/yr` at `£320/yr`)** — saving **`-£0.46bn/yr`** versus Table 2B's `£1.40bn` (or **`2,570,568` passes / `£0.82bn/yr`** if restricted to ages 5–15, saving `-£0.57bn/yr`).  

Third, Table 2B contains a major adult-stratum error: it funded `1,538,320` urban plus `337,680` rural second-adult mobility passes (`1,876,000` couples = **`28.0%`** of `6.7m` paid households). Correcting the couple share to DWP's verified **`16.4%`** (`1,098,800` couples: `966,944` urban at `£702` + `131,856` rural at `£1,092` = `£0.82bn` vs. `£1.45bn`) saves **`-£0.60bn/yr`**, while lowering the rural share from `18.0% → 12.0%` (`5,896,000` urban primary at `£1,080` + `804,000` rural primary at `£1,680` = `£7.72bn` vs. `£7.96bn`, plus `£0.03bn` second-adult rural differential) saves **`-£0.27bn/yr`**. Combined with the `-£0.46bn/yr` child-pass adjustment, verified Comp 4 Transport outlay falls from **`£10.80bn`** to **`£9.48bn/yr`** (`5–18` passes) or **`£9.36bn/yr`** (`5–15` passes) — a **`-£1.32bn/yr`** (`-£1.44bn/yr` for 5–15s) Ledger 1 PSCBD reduction.  

## 2. Post-October 2026 UK Tax Baseline & Incremental Labour / Lib Dem Revenue Menu

### 2.1 Enacted 2024–2026 UK Tax Baseline (As of December 2026)

Four fiscal events across the Starmer–Reeves and Burnham–Healey Labour administrations — Autumn Budget 2024 (30 October 2024), Spring Statement 2025 (26 March 2025), Autumn Budget 2025 (26 November 2025, plus the 23 December 2025 IHT amendment enacted in Finance Act 2026), and Autumn Budget 2026 (28 October 2026, delivered by Chancellor John Healey under Prime Minister Andy Burnham) — have raised forecast UK tax-to-GDP to `38.3%–38.5%` by 2030/31 while preserving the 2024 manifesto commitment against raising headline earned Income Tax, Employee NICs, or VAT rates. Following Budget 2026, OBR's _Economic and fiscal outlook – October 2026_ scores the Stability Rule as met in 2029/30 with a `£15bn` margin (`56%` probability, down from `£22bn` at Budget 2025). Table 4 locks every enacted capital, wealth, property, banking, pension, excise, and compliance measure already scored in HM Treasury's _Budget 2026 Policy Costings_ (`https://assets.publishing.service.gov.uk/media/6ae1883fe4367e5c8b0467df/AB26_Policy_Costing.pdf`), _Budget 2025 Policy Costings_ (`https://assets.publishing.service.gov.uk/media/692872fd2a37784b16ecf676/Budget_2025-Policy_Costings.pdf`), and _Autumn Budget 2024 Policy Costings_ (`https://assets.publishing.service.gov.uk/media/6721d2c54da1c0d41942a8d2/Policy_Costing_Document_-_Autumn_Budget_2024.pdf`).  

|Tax Domain (UK unless stated)|Enacted / Officially Announced Changes (Oct 2024 – Oct 2026)|Current / Scheduled Statutory Rates & Effective Dates|Already-Booked OBR Yield & Official Source|
|---|---|---|---|
|**Capital Gains Tax (`CGT`)**|AB24: Main rates `10/20% → 18/24%`; BADR/IR `10% → 14% → 18%`; Carried interest `32%` then IT. AB25: EOT relief `100% → 50%`. AB26: BADR lifetime cap `£1m → £500k`; new `10%` Founders' Relief (`£10m` cap).|Main rates **`18% / 24%`**; AEA `£3,000`; BADR `18%` (`£500k` cap Apr 2027). **Death uplift & exit tax UNREFORMED.**|Baseline CGT `£26bn` in 2026–27 (OBR EFO Oct 2026 §4.32); AB26 BADR cap `£1.0bn` cum. 2026–32 (TPA analysis of Table 6.1)|
|**Inheritance Tax (`IHT`)**|AB24: Unused pensions into IHT (6 Apr 2027); AIM BPR `100% → 50%` (6 Apr 2026); NRB/RNRB frozen to 2030. AB25 + 23 Dec 2025 amendment (Finance Act 2026 s.65/Sch.12): Frozen to Apr 2031; **100% APR/BPR cap raised `£1m → £2.5m` (`£5m`/couple transferable)**.|NRB `£325k`, **RNRB `£175k` intact**; `40%` rate; APR/BPR `100%` up to `£2.5m` (`50%` excess); AIM `50%`; pensions in IHT Apr 2027; **7-yr PETs uncapped**.|Baseline IHT `£8.4bn` (24/25) → `£14.7bn` (30/31); APR/BPR yield cut from `£520m` to **`£300m` in 2029/30** (CBP-10181; HMRC Mar 2026)|
|**Employer NICs, LLPs & Thresholds**|AB24: Employer NICs `13.8% → 15.0%`, Secondary Threshold `£9.1k → £5k` (Apr 2025). AB25: IT, Employee & Employer NICs thresholds frozen to Apr 2031. **LLP Employer NICs NOT ENACTED.**|Employer NICs **`15.0%` >`£5k`**; Employee NICs `8%/2%`; IT thresholds `£12,570` / `£50,270` / `£125,140` frozen to Apr 2031.|Cumulative threshold freezes `£41bn` (26/27) → `£61bn` (31/32) (CBP-12252); `>£66bn` in 30/31 (CBP-10405)|
|**Pensions & Passive Income**|AB25: **Salary-sacrifice pension NICs exemption capped at `£2,000/yr`** (6 Apr 2029); Dividends `+2pp` (`10.75%/35.75%`, Apr 2026); Property & Savings IT `+2pp` (Apr 2027). AB26: **Property & Savings IT raised a FURTHER `+2pp`** (6 Apr 2027); Cash ISA kept at `£20k`.|**Property & Savings IT: `24% / 44% / 49%`** (6 Apr 2027); Dividends `10.75% / 35.75% / 39.35%`; Marginal pension IT relief (`20/40/45%`) & `25%` TFLS (`£268k`) **intact**.|Salary sacrifice cap: **`£4.7bn` (29/30), `£2.6bn` (30/31)** (CBP-10405); AB25+AB26 Property/Savings **`~£2.0bn/yr`** (`£3.98bn` cum. AB26)|
|**High-Value Property (England)**|AB25 & AB26 (Finance Bill 2026–27 cl. 97–115): **High Value Council Tax Surcharge (`HVCTS`)** confirmed from 1 Apr 2028 on English homes `≥£2m` (2026 VOA values; 5-yr revals; deferral `≤£35k` income / `≤£16k` savings / disability; `100%` empty premium).|`£2m–£2.5m`: `£2,500`; `£2.5m–£3.5m`: `£3,500`; `£3.5m–£5m`: `£5,000`; `£5m+`: `£7,500` (+CPI from 29/30). **Threshold NOT cut to `£1.5m`.**|**`£365m` in 2028/29 (`~£0.4bn/yr`)** on `~165,000` homes (CBP-10869; CBP-10405)|
|**Banking Sector**|AB26 (Policy Costings p. 66; Table 6.1 row 55): **Temporary** Bank Corporation Tax Surcharge hike `3% → 6%` for 15 months (**1 Jan 2027 – 31 Mar 2028**). **BoE reserve tiering NOT ENACTED.**|`25%` CT + `6%` temporary surcharge (`31%` Jan 2027–Mar 2028), reverting to **`3%` (`28%`)** 1 Apr 2028.|**`+£305m` (26/27), `+£950m` (27/28), `+£220m` (28/29)** = `£1.44–£1.48bn` one-off (AB26 Table 6.1; TPA Oct 2026)|
|**Gambling, Aviation, DST & Buybacks**|AB24: Private jet APD `+50%`. AB25: **Remote Gaming Duty `21% → 40%`** (Apr 2026); **Remote Betting Rate `25%`** (Apr 2027); Private jet APD `>5.7t`. AB26: **Machine Games Duty `20% → 25%`** (`>£1` stakes, Apr 2027). **DST (`2%`), FFL, Buybacks UNTOUCHED.**|RGD `40%`; RBD `25%`; MGD `25%`; DST **`2%`**; Share Buyback Levy **`0%`**.|AB25 Gambling: **`£1.1bn/yr` (`£1.2bn` in 30/31)**; AB26 MGD: **`+£145m/yr`** (`£671m` cum.)|
|**HMRC Tax Gap & Compliance**|AB24: `+5,000` staff (`£6.5bn/yr`). SS25: `+500` compliance / `+600` debt staff (`>£1.0bn/yr`). AB25: Whistleblower rewards (`15–30%`), 3rd-party data (`+£2.4bn/yr`). AB26: E-invoicing (Apr 2029), bank DRD (Jul 2029), `+670` staff, in-year ITSA, online marketplaces.|HMRC _Measuring tax gaps 2026_ (23 Jun 2026, 2024–25 data) revised UK tax gap to **`£59.2bn` (`6.4%`)** (`62%` small business; `35%` CT, `18.1%` CT gap rate).|**Cumulative ALREADY BOOKED**: `£6.5bn` (AB24) + `£1.0bn` (SS25) + `£2.4bn` (AB25) + **`£1.98bn` (29/30) → `£3.16bn` (31/32)** (AB26 Table 6.1) + `£0.27bn` marketplaces = **`~£12.2–£13.4bn/yr`**|

 

### 2.2 Measure-by-Measure Audit of All 11 Measures in `tax_packages_2026.yaml`

Testing all 11 measures in `tax_packages_2026.yaml` against CenTax (2024–2026), IFS Green Budget (2025–2026), NEF (October 2026), Liberal Democrat Manifesto Costings (June 2024), and OBR scorecards reveals that **7 of the 11 measures** are materially overstated or structurally double-counted post-October 2026 (Table 5). Four critical mechanism defects require explanation before portfolio assembly.  

First, **capital-gains yield depends entirely on base-closing legislation**: CenTax's October 2024 study (_Advani, Lonsdale & Summers_, `https://centax.org.uk/wp-content/uploads/2024/10/AdvaniLonsdaleSummers2024_CGTReform.pdf`) estimated `+£14.3bn/yr` (`+88%` above a `£16.2bn` baseline, central elasticity `1.0`; worst-case `£9.7bn`) _before_ AB24's `18%/24%` hike, AB25's EOT cut, and AB26's `£500k` BADR cap — and explicitly warned that without an exit tax (**Rebasing on Arrival and Deemed Disposal on Departure, `ROA-DDD`**) and removal of tax-free uplift at death, migration and lock-in erode yields below `£9.7bn`. Rebased to OBR's `£26bn` 2026–27 CGT forecast (and Demos/CenTax's September 2026 `£11.3bn` estimate net of AB26's BADR cut), `TAX-CGT-EQ-RRA` delivers **`£10.5bn/yr`** (`£8.0–£12.5bn`), with a slower Year 1 ramp (`0.15`) reflecting forestalling and Self-Assessment lags. By contrast, `TAX-CGT-LD-BANDS` was costed in the Liberal Democrat 2024 manifesto (_Funding a Fair Deal_, `https://www.libdems.org.uk/fileadmin/groups/2_Federal_Party/Documents/PolicyPapers/Manifesto_2024/Funding_a_Fair_Deal_-_Liberal_Democrat_Manifesto_Costings_2024.pdf`) at **`£5.21bn` in 2028/29** _before_ AB24 raised rates to `18%/24%` — leaving just **`£3.5bn/yr`** (`£2.5–£4.8bn`) incremental as drafted (given HMRC's ready reckoner scores pure `+10pp` rate rises at `-£3.7bn` due to lock-in). Only by pairing Lib Dem bands with death-uplift removal and `ROA-DDD` (`TAX-CGT-LD-BANDS-PLUS`) does incremental yield reach **`£6.8bn/yr`** (`£5.5–£8.0bn`).  

Second, **two flagship `v0.2.0` revenue pillars require structural redesign rather than mere haircuts**. As drafted, `TAX-IHT-REFORM` (`£4.988bn`) targets three reliefs already enacted in Finance Acts 2025–2026 (`APR/BPR`, AIM shares, and April 2027 pension inclusion), leaving only `~£0.5bn/yr` from reversing the December 2025 `£1m → £2.5m` farm/business cap U-turn (`£220m` in 2029/30) and scrapping remaining `50%` AIM relief. Pivoting `TAX-IHT-REFORM` to unreformed bases verified by the IFS (_Options for tax increases_, Green Budget October 2025; `https://ifs.org.uk/publications/options-tax-increases`) — **abolishing the `£175k` Residence Nil-Rate Band** (`£6.0bn` static in 2029/30; `~£4.2–£4.8bn` post-behavioural) plus tightening the APR/BPR cap to `£500k` and capping 7-year lifetime PET gifts — restores **`£5.0bn/yr`** (`£3.8–£6.2bn`). Similarly, `TAX-PENSION-FLAT-RELIEF` (`£6.97bn`) misprices a uniform `30%` flat rate: the IFS (_A blueprint for a better tax treatment of pensions_; `https://ifs.org.uk/publications/blueprint-better-tax-treatment-pensions`) demonstrates that lifting basic-rate relief from `20% → 30%` costs `£5–£6bn/yr`, leaving a **net long-run yield of only `~£3.0bn/yr`** (`£2.5–£4.0bn`). Redesigning the measure as **`TAX-PENSION-CAP-30`** — capping upfront relief at `30%` strictly for higher/additional-rate taxpayers (`40%/45% → 30%`) while keeping basic-rate relief at `20%` — recovers **`£6.2bn/yr`** (`£5.2–£7.5bn`) net of `~18%` behavioural responses and `~£0.5bn` overlap with AB25's April 2029 `£2,000` salary-sacrifice NICs cap.  

Third, **one measure (`TAX-PASSIVE-RENTAL-NICS`) should be dropped outright, and two others must be stripped of exhausted or decaying sub-bases**. Although Demos/CenTax (September 2026) originally costed dedicated rental NICs at `£3.2bn/yr`, AB25 and AB26 have already hiked property and savings Income Tax by `+4pp` to `24%/44%/49%` (`~£2.0bn/yr` booked), with OBR EFO October 2026 Table 3.3 rating property tax receipts **High Uncertainty** and warning further landlord tax rises are "more likely than not" to raise private rents — contradicting DELTA's Comp 5 housing security objectives. In `TAX-DST-AVIATION-GAMBLING`, AB25 (`£1.1–£1.2bn/yr`) and AB26 (`+£0.15bn/yr`) exhausted gambling-duty headroom, requiring gambling to be stripped so **`TAX-DST-AVIATION`** relies strictly on DST `2% → 6%` (`£2.09bn` Lib Dem manifesto → `£1.6–£1.8bn` net) plus a Frequent Flyer Levy (`£4.00bn` combined aviation/private jets in Lib Dem manifesto → `£1.6–£2.2bn` net of AB24/AB25 APD hikes). In `TAX-BANK-SURCHARGE`, NEF (_Interest Overdue_, 26 October 2026, Table 2; `https://neweconomics.org/2026/10/interest-overdue-why-the-time-is-right-for-a-tax-on-banks`) projects permanently restoring the surcharge to `8%` raises **`£1.8–£2.5bn/yr`** (central `£2.1bn/yr`, clipped in Year 1 by AB26's temporary `6%` rate through March 2028), whereas IPPR's BoE reserve-interest levy (`~£1.0bn/yr` initially) **automatically decays to `£0`** as Quantitative Tightening shrinks reserves (`£706.7bn` in Feb 2026) or Bank Rate approaches `2%`. Sustaining `£2.8bn/yr` (Labour) or `£3.8bn/yr` (Lib Dem, net of `~10%` haircut on the manifesto's `£4.25bn`) through Year 50 therefore requires permanent Bank Surcharge (`8%`) plus Bank Levy restoration rather than booking decaying QE-reserve interest in perpetuity.  

Fourth, **compliance and property-tax ramps must obey operational reality**. Although HMRC's _Measuring tax gaps 2026_ (23 June 2026; `https://www.mynewsdesk.com/uk/hm-revenue-customs-hmrc/pressreleases/tax-gap-2024-25-estimated-at-6-dot-4-percent-3455752`) raised the 2024–25 UK tax gap to **`£59.2bn` (`6.4%`)**, `~£12.2–£13.4bn/yr` is already booked across AB24–AB26; strictly incremental yield targeting the `18.1%` Corporation Tax gap (`40%` among small companies, `>£24bn` by 2029/30 per IFS) and wealthy offshore evasion must be pared to **`£1.5bn/yr`** (`£1.0–£2.5bn`) with OBR's back-loaded ramp (`0.15` Year 1). Similarly, `TAX-HV-PROPERTY` (`£3.2bn/yr` Labour / `£4.0bn/yr` Lib Dem, strictly incremental net of AB25/AB26's `£0.365–£0.4bn` HVCTS) must set **Year 1 = `0.00`** because VOA's draft 2026 high-value valuation roll will not be published until autumn 2027. Only `TAX-LLP-NICS` (`£1.9bn/yr` verified verbatim by CenTax, September 2025) and `TAX-SHARE-BUYBACK` (`£1.42bn` Lib Dem manifesto → `£1.4bn/yr`) suffer zero Budget 2024–2026 overlap.  

|`tax_packages_2026.yaml` Measure|`v0.2.0` Net (£bn)|Overlap / Costing Defect|Strictly Incremental As Drafted (£bn)|Redesigned `v0.3.0` Net & Range (£bn)|Verified Yr 1–5 Ramp|Labour & Lib Dem Feasibility / Red-Line Check|
|---|---|---|---|---|---|---|
|`TAX-CGT-EQ-RRA`|12.05|Partial (`~£1.5–2bn`: AB24 `18/24%`, AB25 EOT, AB26 BADR `£500k`)|10.50|**10.50** _(8.0–12.5; requires ROA-DDD exit tax)_|`[0.15, 0.50, 0.80, 0.95, 1.00]`|**Lab**: Med-High (RRA protects investment; fits Burnham capital-tax pitch) / **LD**: Mutually exclusive w/ LD bands.|
|`TAX-CGT-LD-BANDS`|8.40|Severe (Manifesto `£5.21bn` was _pre_-AB24 `18/24%`; no death-uplift closure)|3.50|**6.80** _(5.5–8.0; redesigned w/ death uplift + exit tax)_|`[0.15, 0.55, 0.85, 1.00, 1.00]`|**Lab**: Low (cliff-edges at `£50k`/`£100k`, no RRA) / **LD**: Very High (retains manifesto tiers + closes avoidance).|
|`TAX-IHT-REFORM`|4.99|Catastrophic `~90%` (APR/BPR `£2.5m`, AIM `50%`, Apr 2027 pensions enacted)|0.50|**5.00** _(3.8–6.2; pivot to RNRB abolition + APR `£500k` + PET cap)_|`[0.10, 0.40, 0.70, 0.90, 1.00]`|**Lab**: Med (Mirrlees reform; zero IT breach; Tory home-pledge attack) / **LD**: Med (protect small farms).|
|`TAX-LLP-NICS`|1.89|**Zero** (Never enacted; CenTax Sept 2025 = `£1.9bn` net)|1.90|**1.90** _(1.5–2.1)_|`[0.35, 0.85, 1.00, 1.00, 1.00]`|**Lab**: Very High (`98%` top decile, pro-neutrality) / **LD**: High (`66%` small partners exempt).|
|`TAX-PASSIVE-RENTAL-NICS`|2.91|Severe `~60%` (AB25+AB26 took property/savings IT to `24/44/49%`)|1.20|**0.00 — DROP** _(max 0.8–1.8)_|_Removed_|**Lab & LD**: **FAIL / DROP** — OBR Table 3.3 High Uncertainty & private rent inflation risk.|
|`TAX-HV-PROPERTY`|3.61|Minor (`£0.365–0.4bn` AB25/AB26 English HVCTS `≥£2m` Apr 2028)|3.20|**3.20** Lab / **4.00** LD _(2.5–4.0; proportional `>£1.5m` / top bands)_|`[0.00, 0.50, 0.85, 1.00, 1.00]`|**Lab & LD**: High (builds on VOA 2026 roll; fixes `£2m` cliff-edge; deferral for cash-poor).|
|`TAX-SHARE-BUYBACK`|1.96|**Zero** overlap, `£0.55bn` overstated (LD manifesto `£1.42bn`)|1.40|**1.40** _(1.1–1.8)_|`[0.50, 0.90, 1.00, 1.00, 1.00]`|**Lab**: Med (watch LSE competitiveness post-UK Listing Relief) / **LD**: Very High (manifesto pledge).|
|`TAX-BANK-SURCHARGE`|4.32|Yr 1 overlap (AB26 temp `6%` Jan 27–Mar 28) + QT reserve-levy decay|2.80|**2.80** Lab _(2.0–3.8)_ / **3.80** LD _(3.0–4.3; perm. `8%` + Bank Levy)_|`[0.35, 0.85, 1.00, 1.00, 1.00]`|**Lab**: High (builds on AB26 `6%` precedent; add to Labour menu) / **LD**: Very High (manifesto `£4.25bn`).|
|`TAX-PENSION-FLAT-RELIEF`|6.97|Major costing error (IFS: `30%` flat for ALL = `£3.0bn` net)|3.00|**6.20** _(5.2–7.5; `30%` cap on 40/45% ONLY; basic stays `20%`)_|`[0.45, 0.85, 1.00, 1.00, 1.00]`|**Lab & LD**: Med (zero headline IT rise; top-20% incidence; handle NHS/public DB pension charges carefully).|
|`TAX-DST-AVIATION-GAMBLING`|4.42|Severe (`~£1.3bn` gambling enacted: RGD `40%`, RBD `25%`, MGD `25%`)|3.20|**3.20** Lab / **4.00** LD _(2.5–4.2; strip gambling; DST `6%` + FFL)_|`[0.50, 0.85, 1.00, 1.00, 1.00]`|**Lab**: Med (US trade retaliation risk on `6%` DST) / **LD**: Very High (explicit manifesto pledges).|
|`TAX-HMRC-COMPLIANCE`|3.51|Severe (`~£12.2–13.4bn/yr` ALREADY booked across AB24–AB26)|1.50|**1.50** _(1.0–2.5; small-co CT gap `18.1%` & offshore wealthy)_|`[0.15, 0.40, 0.70, 0.90, 1.00]`|**Lab & LD**: Very High politically; OBR rates High Uncertainty.|

 

### 2.3 Calibrated `v0.3.0` Labour & Liberal Democrat Portfolios (£34–£36bn/yr Target Lock)

Without structural redesign, `v0.2.0`'s portfolios suffer severe revenue shortfalls rather than overshooting at `£42.3bn`: even crediting `£4.5bn` of rebased IHT reform, unreformed Labour falls by `£11.9bn` (`£42.3bn → £30.4bn`) and Liberal Democrats fall by `£15.1bn` (`£40.1bn → £25.0bn`); scoring `TAX-IHT-REFORM` strictly as drafted (`£0.5bn`) cuts unreformed totals further to `£26.4bn` (Labour) and `£21.0bn` (Liberal Democrats). Executing the five surgical patches above locks both portfolios cleanly inside the **`£34–£36bn/yr`** target window while strictly upholding Labour's Stability Rule / non-IT-NICs-VAT pledges and Liberal Democrat wealth/banking fairness priorities.

|Redesigned Measure ID (`v0.3.0`)|`v0.3.0` Labour (£bn)|`v0.3.0` Lib Dem (£bn)|Yr 1 Cash (£bn, Lab / LD)|Yr 2 Cash (£bn, Lab / LD)|Yr 3 Cash (£bn, Lab / LD)|Yr 4 Cash (£bn, Lab / LD)|
|---|---|---|---|---|---|---|
|`TAX-CGT-EQ-RRA` _(Lab)_ / `TAX-CGT-LD-BANDS-PLUS` _(LD)_|10.50|6.80|1.58 / 1.02|5.25 / 3.74|8.40 / 5.78|9.98 / 6.80|
|`TAX-PENSION-CAP-30` _(30% cap on 40/45% ONLY)_|6.20|6.20|2.79 / 2.79|5.27 / 5.27|6.20 / 6.20|6.20 / 6.20|
|`TAX-IHT-REFORM` _(RNRB Abolition + APR £500k + PET Cap)_|5.00|5.00|0.50 / 0.50|2.00 / 2.00|3.50 / 3.50|4.50 / 4.50|
|`TAX-HV-PROPERTY` _(Proportional >£1.5m / Top Bands, net HVCTS)_|3.20|4.00|0.00 / 0.00|1.60 / 2.00|2.72 / 3.40|3.20 / 4.00|
|`TAX-DST-AVIATION` _(DST 2→6% + FFL; Gambling stripped)_|3.20|4.00|1.60 / 2.00|2.72 / 3.40|3.20 / 4.00|3.20 / 4.00|
|`TAX-BANK-SURCHARGE` _(Perm. 8% + Bank Levy Restoration)_|2.80|3.80|0.98 / 1.33|2.38 / 3.23|2.80 / 3.80|2.80 / 3.80|
|`TAX-LLP-NICS` _(CenTax Partnership Employer NICs)_|1.90|1.90|0.67 / 0.67|1.62 / 1.62|1.90 / 1.90|1.90 / 1.90|
|`TAX-SHARE-BUYBACK` _(4% UK Listed Share Buyback Tax)_|1.40|1.40|0.70 / 0.70|1.26 / 1.26|1.40 / 1.40|1.40 / 1.40|
|`TAX-HMRC-COMPLIANCE` _(Small-Co CT Gap & Offshore Post-AB26)_|1.50|1.50|0.23 / 0.23|0.60 / 0.60|1.05 / 1.05|1.35 / 1.35|
|**TOTAL STRICTLY INCREMENTAL PORTFOLIO YIELD**|**£35.7bn**|**£34.6bn**|**£9.0bn / £9.2bn**|**£22.7bn / £23.1bn**|**£31.2bn / £31.0bn**|**£34.5bn / £34.0bn**|

For Ledger 1 cash-flow integrity, realistic collection lags reduce Year 1 receipts from `£16.8bn` to `£9.0–£9.2bn`, expanding Year 1 Track B bridge usage; however, Workstream 1's `+£8.8bn` Ordinary Allowance baseline credit and `-£1.32bn` Comp 4 transport saving reduce steady-state pre-tax PSCBD by `~£10.1bn/yr`, keeping Track B safely within its `£18.0bn` annual ceiling and achieving Stability Rule compliance well before Year 5.  

## 3. FCA Mortgage Charter Cure Rates, Arrears Transitions & Temporary Accommodation Unit Costs (RP-3)

### 3.1 FCA Mortgage Charter & Lender Forbearance (2025–2026) — Testing the `65%` Month-6 Cure Rate

The latest official regulatory dataset is the FCA's _Mortgage Charter uptake data – September 2026_ (published **8 September 2026**, covering July 2023 through **Q2 2026 / June 2026**, UK regulated residential mortgages; `https://www.fca.org.uk/data/mortgage-charter-uptake`), alongside HM Treasury's reaffirmed _Mortgage Charter_ (published **26 March 2026**, 47 signatories covering `~90%–97%` of the UK residential market; `https://www.gov.uk/government/publications/mortgage-charter-2026/mortgage-charter`). Between July 2023 and June 2026, monthly payments were reduced on approximately **`354,000` mortgages** (`~3.9%` of regulated contracts) via temporary 6-month interest-only switches or reversible term extensions, with quarterly flow ticking up from **`~20,100` in Q1 2026** to **`~22,400` in Q2 2026** (while early rate lock-ins totalled `499,271` in Q1 and `381,364` in Q2). Macro pressures persisted through late 2026: Bank Rate rose `+25bp` from `3.75%` to **`4.00%`** on 5 November 2026 (8–1 vote), quoted 2-year `75%` LTV mortgage rates climbed to `4.92%` in August 2026, and the Bank of England's July/November 2026 _Financial Stability Report_ projected `~6.5 million` borrowers refinancing onto higher payments between June 2026 and December 2029 (median `+£100/month`). Under the Charter's 12-month repossession moratorium, only **`376` properties** were repossessed within 12 months of first missed payment cumulatively across July 2023–June 2026 (primarily voluntary/customer-driven cases).  

Two critical empirical findings prevent validating `mortgage_month6_fca_restructuring_cure_rate = 0.65`. First, **no primary FCA or UK Finance publication reports observed 6-month or 12-month cure, stabilisation, or re-default rates for Mortgage Charter switches or MCOB 13 forbearance**. The FCA explicitly cautions that Charter returns are _"best-endeavours flow data rather than stock data"_ lacking routine regulatory quality assurance, and firms began decommissioning ad-hoc Charter reporting in 2026 as permanent **FCA MCOB 13 / Policy Statement PS24/2** forbearance rules (in force since 4 November 2024) govern ongoing arrears support. Second, there is a **legal eligibility mismatch**: the Mortgage Charter's automatic 6-month interest-only switch and reversible term extension are legally restricted to borrowers who are **up to date** with payments — borrowers already in arrears are excluded from Charter self-selection and receive tailored forbearance under MCOB 13 / PS24/2. The closest official UK FCA empirical benchmark — the FCA's _Coronavirus-linked forbearance: key findings_ multi-firm review (January 2021; `https://www.fca.org.uk/publications/multi-firm-reviews/coronavirus-linked-forbearance-key-findings`) — showed **`81%`** of `1.28m` expired deferrals at large deposit-takers resumed normal payments without further forbearance (`19%` needed further help; `9%` at smaller deposit-takers; **`28%` at non-bank specialist lenders**). Because RP-3 targets **distressed borrowers already in 3+ months arrears** — a markedly weaker credit pool facing a documented Month-7 payment snap-back shock as paused capital re-amortises (`FCA PS23/8`) and exhibiting a sticky `>10%` severe-arrears tail (`37.1%` of UK homeowner arrears) — **`v0.3.0` should cautiously revise `mortgage_month6_fca_restructuring_cure_rate` down to `0.55` (range `0.45–0.65`; retain Badge `D`, `phase2_refinement_flag = true`)** and re-label the Month-6 gate as **"FCA MCOB 13 / PS24/2 Tailored Forbearance Gate"** pending lender microdata.  

### 3.2 Arrears-to-Repossession Empirical Funnel (2025–2026) & Homelessness Conversion

Combining UK Finance's _Mortgage Arrears and Possessions Update: Q3 2026_ (published **12 November 2026**, UK; `https://www.ukfinance.org.uk/system/files/2026-11/UKF%20Mortgage%20Arrears%20%26%20Possessions%20Update%20%2012%20November%202026_0.pdf`) with four consecutive quarters of Ministry of Justice _Mortgage and Landlord Possession Statistics_ (England & Wales, Q4 2025 through **Q3 2026**, latest published **12 November 2026**; `https://www.gov.uk/government/statistics/mortgage-and-landlord-possession-statistics-july-to-september-2026/mortgage-and-landlord-possession-statistics-july-to-september-2026`) yields the exact arrears-to-repossession funnel in Table 7. Two geographic and statistical caveats apply: MoJ county court mortgage figures span homeowner, buy-to-let, and second-charge lenders in England & Wales (UK Finance separately counts `8,170` BTL arrears `≥2.5%` and `690` BTL possessions in Q3 2026), and because median claim-to-repossession duration has stretched to **`52.0 weeks`** (up from `46.3` in Q3 2025), contemporaneous 4-quarter ratios compare current repossessions against lower current claims rather than tracking a single cohort longitudinally. For the **Scotland comparator**, Crisis / Heriot-Watt's _The Homelessness Monitor: Scotland 2026_ (`https://www.scottishhousingnews.com/content/2026/The%20Homelessness%20Monitor%20Scotland%202026.pdf`) confirms that Scottish Government Civil Justice Statistics reporting mortgage repossessions have been **paused/on hold since 2022/23**, leaving no official 2025–2026 Scottish court-funnel data (though Scotland recorded `19,004` households in TA on 31 March 2026).  

|Funnel Stage|Geography & Vintage|Verified Volume|Conversion / Share Rate|Primary Official Source & Notes|
|---|---|---|---|---|
|**Early Arrears Stock (`>1.5%` balance)**|UK, Q1 2026|**165,227**|`-8.8%` YoY|FCA MLAR Q1 2026 (via The Money Charity Jul 2026)|
|**Homeowner Arrears Stock (`≥2.5%` / ~3+ mo)**|UK, Q3 2026|**76,080**|`0.87%` of homeowner loans (`-10%` YoY)|UK Finance Q3 2026 (12 Nov 2026) — independently verifies `assumptions_register.csv`|
|— _Lightest (`2.5%–5%`)_|UK, Q3 2026|26,560|`34.9%` of `≥2.5%` stock|UK Finance Q3 2026 (`-8%` YoY)|
|— _Mid (`5%–10%`)_|UK, Q3 2026|21,280|`28.0%` of `≥2.5%` stock|UK Finance Q3 2026 (`13,220` in `5–7.5%`; `8,060` in `7.5–10%`)|
|— **_Severe chronic (`>10%` balance)_**|UK, Q3 2026|**28,240**|**`37.1%` of `≥2.5%` stock**|UK Finance Q3 2026 (`0.32%` of all homeowner loans; `-10%` YoY)|
|**Court Possession Claims (Annualised 4Q)**|E&W, Q4 2025–Q3 2026|**20,489**|Q3 2026: `5,637` (`-9%` YoY)|MoJ Quarterly Tables (Q4: `4,439`; Q1: `5,181`; Q2: `5,232`; Q3: `5,637`)|
|**Possession Orders Granted (Annualised 4Q)**|E&W, Q4 2025–Q3 2026|**15,250**|**`74.4%` of claims** (Q3: `4,096`)|MoJ Quarterly Tables (Q4: `3,754`; Q1: `3,749`; Q2: `3,651`; Q3: `4,096`)|
|**Possession Warrants Issued (Annualised 4Q)**|E&W, Q4 2025–Q3 2026|**13,037**|**`63.6%` of claims** / `85.5%` of orders|MoJ Quarterly Tables (Q4: `3,057`; Q1: `3,420`; Q2: `3,101`; Q3: `3,459`)|
|**County Court Bailiff Repossessions (4Q)**|E&W, Q4 2025–Q3 2026|**4,369**|**`21.3%` of claims** / `33.5%` of warrants|MoJ Q3 2026: `1,122` (`-9%` YoY); **Median claim-to-repossession: `52.0 weeks`**|
|**UK Homeowner Possessions (Annualised)**|UK, 2025–2026|**~4,750/yr**|**`6.2%` of `≥2.5%` stock** / `16.8%` of `>10%`|UK Finance Q1 (`1,250`), Q2 (`1,150`), Q3 2026 (`1,150`, `-17%` YoY); incl. voluntary surrenders|

 

On **repossession-to-homelessness presentation**, no published 2025–2026 official UK dataset quantifies the share of repossessed homeowners subsequently entering statutory homelessness or TA: in MHCLG's H-CLIC _Statutory Homelessness Time Series_ (Tables `A2P`/`A2R`; `https://www.gov.uk/government/statistical-data-sets/live-tables-on-homelessness`), mortgage repossession is aggregated inside _"Other"_ alongside fire/flood and HM Forces discharge, and MHCLG confirmed on 19 November 2026 that annual 2025–26 statutory homelessness tables were not yet published. Because positive housing equity enables most distressed mortgagors to sell voluntarily and transition into private renting, statutory TA entries concentrate heavily among low- or negative-equity families with children or disabilities unable to pass PRS affordability checks. Critically, because UK-wide homeowner possessions total only **`~4,750/year`**, Table 5's `35,000` eligible borrowers/yr paired with a `19.0%` break-even hurdle (`6,650` prevented TA placements/yr) exceeds the entire national repossession count. Re-scoping RP-3 intake to **`15,000–20,000` severe-arrears (`>10%` balance) and court-claim borrowers/year** aligns eligibility with empirical repossession risk.  

### 3.3 Temporary Accommodation (TA) Unit Costs (MHCLG 2025/26 RO4 Outturns) — Testing Table 5's `£10,000` Benchmark

Primary 2025/26 English local authority revenue outturns demonstrate that **Table 5's `£10,000` avoidable TA cost assumption severely understates the marginal whole-of-government fiscal cost**. MHCLG's _Local Authority Revenue Expenditure and Financing England: 2025 to 2026 Outturn_ (`RO4` Housing Services, published **17 September 2026**, 2025/26 nominal, England) — as reported by the Local Government Association (`https://www.local.gov.uk/about/news/lga-response-new-figures-temporary-accommodation-spend`) and secondary analyses of `RO4` by Shelter, LocalGov, and Haverly Consulting — establishes **`£2.93 billion`** in gross English council TA expenditure (`£8.04m/day`, `+88%` over five years): **`£955 million`** on nightly-paid self-contained accommodation (`+348%` over five years), **`£823 million`** on B&B and commercial hotels, and **`£1,152 million`** (residual) on private-sector leased (`PSL`), council/HA stock, and hostels. Net council General Fund spend on TA reached **`£1.47 billion`** (LGA; Shelter's RO4 estimate: `£1.46bn`; `+5.5%` YoY and `+114%` over five years), within **`£2.30 billion`** of net council homelessness spending including prevention and support. Because central-government DWP Housing Benefit TA subsidy remains **frozen at `90%` of January 2011 LHA rates**, councils now absorb `>50%` of gross TA costs (`£740m/yr` subsidy shortfall in London alone), while the remaining **`£1.46 billion`** (`£2.93bn − £1.47bn`) reflects DWP Housing Benefit subsidy plus resident rent contributions.  

Pairing `RO4` outturns with MHCLG's _Statutory homelessness in England: January to March 2026_ and _April to June 2026_ (published **26 November 2026**; `https://www.gov.uk/government/statistics/statutory-homelessness-in-england-april-to-june-2026/statutory-homelessness-in-england-april-to-june-2026`) — where English TA stock rose from `134,760` (Sep 2025) and `134,210` (Dec 2025) to `135,580` (Mar 2026) and a record **`136,280` households** on 30 June 2026 (`86,840` families; **`178,690` children**; `51,920` [`38.1%`] nightly-paid; `11,640` [`8.5%`] B&B, down from `9.0%` / `12,220` in Mar 2026 and `~12%` in Mar 2025) — gives a FY 2025/26 average caseload of **`~133,800` households** (`~50,000` nightly-paid, `~13,900` B&B, `~69,900` leased/LA/HA/hostels). Crucially, for whole-of-government HM Treasury appraisal, **homeowners remaining in their home receive `£0` UC Housing Element** (SMI is a recoverable, interest-bearing loan). Preventing a homeowner TA placement therefore saves the public sector **both** the council net shortfall (`£10,987/HH-yr`) **and** the central-government DWP Housing Benefit TA subsidy (`~£8,500–£10,900/HH-yr`, netting out an estimated `~11%` resident rent contribution from working TA occupants), establishing a recommended 1-year whole-of-government net marginal cost of **`~£19,500/household-year`** (gross `£21,898/HH-yr`, consistent with CLES's December 2026 estimate of `£2,113/month` or `£25,356/yr` for 2024/25). Moreover, Parliamentary Select Committee evidence (February 2026) documents a **modal TA stay of 2–5 years for families with children** (`31.7%` in London stay `>5` years), raising multi-year avoidable fiscal cost to **`£39,000–£43,800`** over two years.  

|TA Cost Tier (England, 2025/26 Nominal Outturns)|Total FY25/26 Spend (£m)|Est. Avg Stock (HHs)|Implied Public Cost / HH-Yr|RP-3 Break-Even Hurdle _(at £66.3m / 35k)_|Primary Source & Methodological Note|
|---|---|---|---|---|---|
|**Local Authority Net General Fund ONLY** _(excl. DWP HB)_|£1,470m|133,800|**£10,987** _(£916/mo)_|17.2%|LGA (17 Sept 2026) / MHCLG RO4 2025/26 (Shelter: `£1.46bn`)|
|**Leased (PSL) / LA / HA / Hostels Gross Public**|£1,152m|~69,900|**£16,481** _(£1,373/mo)_|11.5%|Residual RO4 gross (`£2,930m − £955m − £823m`); LGA council shortfall `~£5,198/yr`|
|**All-TA Net Marginal Public Cost (Recommended 1-Yr Lock)**|~£2,609m|133,800|**~£19,500** _(range £18.5–£21.0k)_|**9.7%** _(10.7% @ 55% cure)_|RO4 Gross `£2.93bn` less `~11%` estimated non-benefit resident rent contributions|
|**All-TA Gross Public Outlay (1-Yr)**|£2,930m|133,800|**£21,898** _(£1,825/mo)_|8.7%|MHCLG RO4 2025/26 (`£2.93bn`) ÷ `133,800` avg HHs (CLES 24/25: `£2,113/mo`)|
|**Nightly-Paid Self-Contained Gross (1-Yr)**|£955m|~50,000|**£19,100** _(£52/night)_|9.9%|MHCLG RO4 (`£955m`) ÷ `~50k` avg (`51,390` Mar / `51,920` Jun 2026)|
|**B&B / Commercial Hotels Gross (1-Yr Bed-Yr Equiv.)**|£823m|~13,900|**£59,209** _(£162/night)_|3.2%|High-water flow/stock ratio reflecting spot hotel rates & rapid turnover (`12,220` Mar / `11,640` Jun)|
|**Combined Nightly-Paid & B&B Blended Gross (1-Yr)**|£1,778m|~63,900|**£27,825** _(£76/night)_|6.8%|Marginal emergency placement pool (`46.6%–46.9%` of stock)|
|**2-Year Modal Family Stay (All-TA Net / Gross)**|—|—|**£39,000–£43,796**|**4.3%–4.9%**|Parliamentary Select Committee (Feb 2026): modal family stay 2–5 yrs|

 

Even when tightening `mortgage_month6_fca_restructuring_cure_rate` simultaneously from `65% → 55%` (raising Tranche 2 uptake from `35% → 45%` and cohort PV cost by `~10%–15%` to `~£73–£76m`), the verified 1-year whole-of-government net marginal TA cost (`£19,500`) produces a break-even hurdle of **`10.7%–11.1%`** — falling to **`~5.4%`** for a 2-year family stay — strongly supporting RP-3 value-for-money once borrower eligibility is tightly targeted onto severe-arrears (`>10%`) and court-claim cohorts.  

## Direct Patch Table for `v0.3.0`

|Parameter / Measure|Current v0.2.0 Value|Verified Dec 2026 Value (with range)|Primary Source & Table Reference|
|---|---|---|---|
|**--- `baselines_2026.yaml` ---**||||
|`dwp_gb_uc_total_forecast_2026_27_bn`|`87.6494` _(Spring 2026)_|**`87.65`** Spring / **`~87.95`** Autumn (`87.65–88.10`) _(2026/27 nom., GB)_|DWP _Benefit expenditure and caseload tables 2026_ (updated 24 Nov 2026) & OBR _EFO Oct 2026_, Table 5.6 (`+£0.3bn` UC revisions)|
|`uc_table2a_replaceable_ordinary_bn`|`34.0` _(Badge C)_|**`42.80`** (`41.5–44.5`) _(SA £29.8bn + Child £13.0bn incl. £2.4bn 2CL)_|DWP Aug 2026 (`6.7m × £1,090 × 12 = £87.64bn`); Budget 2025 Table 4.1 (`£2.4bn` 2CL); CSJ Fig. 2.3 (`£29bn` 25/26 SA in 26/27 prices)|
|`uc_table2a_housing_element_bn`|`18.5` _(Badge C)_|**`26.20`** (`25.5–27.2`) _(2026/27 nom., GB)_|DWP _Benefit expenditure guidance_ (24 Nov 2026: `£38.7bn` total GB housing) minus OBR Oct 2026 HB (`~£12.5bn`); _UKHR 2026_ Table 111a|
|`uc_table2a_lcwra_carer_bn`|`18.2` _(Badge A)_|**`14.50`** (`13.8–15.9`) _(Pure LCWRA £12.6bn + Carer £1.9bn)_|DWP Evidence Pack `DEP2026-0466` p.14 (`£1.7bn` Carer 25/26); CSJ May 2026 (`39%` LCWRA, `17%` Carer); Apr 2026 split LCWRA rates|
|`uc_table2a_disabled_child_bn`|`3.9` _(Badge C)_|**`2.00`** (`1.8–2.4`) _(2026/27 nom., GB)_|CSJ _State of Dependency_ (Oct 2026, p.47 citing DWP May 2026: `~620k` HHs / `9%`) × `£164.79` / `£514.71/mo`|
|`uc_table2a_childcare_element_bn`|`2.6` _(Badge B)_|**`0.80`** (`0.72–0.90`) _(2026/27 nom., GB)_|DWP _UC childcare element statistics to Aug 2026_ (17 Nov 2026: `143k × £420 = £0.72bn`; May 2026: `164k × £400 = £0.79bn`)|
|`uc_table2a_transitional_protection_bn`|`4.8` _(Badge C)_|**`1.35`** (`1.0–1.8`) _(eroding rapidly post-Apr 2026)_|DWP _UC Quarterly Stats Aug 2026_ (`1.6m` migrated HHs, peaking Dec 2025) + pound-for-pound erosion via Apr 2026 SA & 2CL rises|
|`uc_table2a_unallocated_residual_bn`|`5.5` _(Badge D)_|**`0.00`** _(eliminated; re-badge B pending `.xlsx` cell lock)_|Reconciled against `£87.64bn` Aug 2026 run-rate & DWP Autumn 2026 Workbook Notes 41–51|
|`uc_paid_family_type_shares`|_Provisional 36-cell (`28%` couples in Table 2B)_|**S-no-ch `52.0%`, S-w-ch `31.6%`, C-no-ch `3.9%`, C-w-ch `12.5%`** _(Couples **`16.4%`**; Children `44.1%`)_|DWP _UC Quarterly Stats Aug 2026_ (`8.36m` adults / `7.2m` HHs; `44.1%` paid w/ children) + 2026 Stat-Xplore extracts|
|`uc_paid_hh_dependent_children`|`4,361,700` _(mean `1.48`/fam)_|**`5,350,000`** (`5.20m–5.80m`; **mean `1.81`/paid family**, range `1.76–1.96`)|DWP _UCLI Stats May 2026_ (17 Nov 2026: `2.8m ÷ 48.3% = 5.80m` UCLI-scoped children; scaled to `6.7m` paid HHs)|
|`uc_paid_housing_tenure_shares`|_Provisional 36-cell (Badge D)_|**SRS `37.9%`, PRS `24.4%`, Other `1.9%`, No-HE/Owner `35.8%`** _(All HHs: `2.65m` SRS / `1.70m` PRS / `2.72m` No-HE)_|_UK Housing Review 2026_ Table 111a (DWP Stat-Xplore: `4,479,090` HE) & DWP _Annual Compendium 2026_ (`4.3m` paid HE)|
|`uc_rural_household_share`|`0.180` _(18.0% in Table 2B)_|**`0.120`** (`0.11–0.13`) _(Urban `88.0%`; Phase 2 LSOA-RUC21 lock)_|DEFRA _Statistical Digest of Rural England_ (11 Nov 2026, RUC21: `17%` pop, `27%` 65+, `1%` vs `12%` IMD decile 1) & Rural Economic Bulletin Oct 2026|
|`uc_epc_stock_weights_by_tenure`|_Provisional (Badge D)_|**SRS: `5/69/24/2/0%`; PRS: `3/48/37/9/3%`; Owner: `4/49/37/7/3%`** _(A–B / C / D / E / F–G; Low-inc FPEER: `65.2%` A–C)_|MHCLG _EHS 2024–25 Ch. 2 Energy Efficiency_ (29 Jan 2026, Annex Tables 2.1–2.3) & DESNZ _Fuel Poverty Stats 2026_ (CBP-8730); _2025–26 due Jan 2027_|
|`hmrc_uk_tax_gap_bn`|`46.8` _(2023–24)_|**`59.2`** (`6.4%` of liabilities; `2024–25` vintage)|HMRC _Measuring tax gaps 2026 edition_ (published 23 Jun 2026)|
|`ta_net_marginal_public_cost_gbp_yr`|`10,000` _(Table 5)_|**`19,500`** (`18,500–21,900` 1-yr All-TA; **`10,987`** LA-only; **`27,825`** Nightly/B&B; **`39,000–43,800`** 2-yr family)|MHCLG _LA Revenue Outturn 2025/26 RO4_ (17 Sept 2026: `£2.93bn` gross, `£1.47bn` net LGA) ÷ `133,800` avg TA HHs (MHCLG _Statutory Homelessness Jun 2026_)|
|**--- `policy_scenarios.yaml` ---**||||
|`comp4_child_bus_pass_eligible_units`|`4,361,700` (`£1.40bn/yr`)|**`2,935,652`** (`2.80m–3.20m`, **`£0.94bn/yr`** for 5–18s; or `2.57m` / `£0.82bn` for 5–15s)|Excludes `24%` ages 0–4 (Stat-Xplore England `911.6k`) + `27.8%` universal free schemes (London `17.5%`, Scotland `8.2%`, GM 11–18 `2.1%`; Wales £1 cap retained)|
|`comp4_total_transport_outlay_bn`|`10.80` _(Table 2B)_|**`9.48`** (`9.36` for 5–15 child scope; `-£1.32bn/yr` vs v0.2.0)|Combines couple share `28.0%→16.4%` (`-£0.60bn`), rural share `18%→12%` (`-£0.27bn`), and child eligibility (`-£0.46bn`)|
|`comp5_reformed_gross_bn`|`21.9` _(vs £18.5bn SQ)_|**`29.6`** _(rebased to £26.2bn SQ UCHE + £3.4bn marginal uplift)_|Preserves `+£3.4bn` marginal spend (LHA 30th-pct relink `£2.0bn` per Resolution Foundation 2026 + CTR/deposits) on verified UCHE base|
|`mortgage_month6_fca_restructuring_cure_rate`|`0.65` _(Badge D)_|**`0.55`** (`0.45–0.65`; retain Badge D; rename to _MCOB 13 / PS24/2 Tailored Forbearance Gate_)|FCA _Mortgage Charter Uptake Sept 2026_ (no longitudinal cure data; arrears borrowers excluded); FCA Jan 2021 Deferral Review (`81%` up-to-date benchmark)|
|`rp3_eligible_borrowers_per_yr`|`35,000` _(Table 5)_|**`15,000–20,000`** _(target court-claim / `>10%` severe-arrears cohort)_|MoJ E&W Q4 2025–Q3 2026 (`20,489` claims, `4,369` bailiff repos); UK Finance Q3 2026 (`28,240` `>10%` arrears, `~4,750/yr` UK homeowner possessions)|
|**--- `tax_packages_2026.yaml` ---**||||
|`TAX-CGT-EQ-RRA`|`12.045` _(ramp `0.35` Yr1)_|**`10.50`** (`8.0–12.5`; ramp `[0.15, 0.50, 0.80, 0.95, 1.00]`; **requires ROA-DDD exit tax**)|CenTax Oct 2024 (`£14.3bn` pre-AB24) & Demos/CenTax Sept 2026 (`£11.3bn`), rebased net of AB24 `18/24%`, AB25 EOT, AB26 BADR `£500k`|
|`TAX-CGT-LD-BANDS` → `TAX-CGT-LD-BANDS-PLUS`|`8.400`|**`3.50`** as drafted (`2.5–4.8`); **`6.80`** (`5.5–8.0`) **redesigned w/ death uplift + exit tax**|Lib Dem Manifesto 2024 (`£5.21bn` _pre_-AB24 `18/24%` hike); IFS/HMRC ready reckoner lock-in warning|
|`TAX-IHT-REFORM` _(Redesign Mandatory)_|`4.988` _(APR/BPR/Pensions)_|**`0.50`** as drafted; **`5.00`** (`3.8–6.2`) **redesigned: RNRB abolition + APR/BPR £500k + PET cap**|Finance Act 2026 s.65/Sch.12 (pensions/AIM/APR-BPR `£2.5m` enacted); IFS Green Budget Oct 2025 (`£6.0bn` static RNRB abolition)|
|`TAX-LLP-NICS`|`1.892` _(ramp `0.50` Yr1)_|**`1.90`** (`1.5–2.1`; ramp `[0.35, 0.85, 1.00, 1.00, 1.00]`)|CenTax _Partnership NICs_ (Sept 2025: `£1.9bn` post-behavioural; never enacted in AB24–AB26)|
|`TAX-PASSIVE-RENTAL-NICS`|`2.905`|**`0.00` — DROP** _(strictly incremental max `£1.2bn`, range `0.8–1.8`)_|AB25 (`+2pp`) + AB26 (`+2pp`) raised property & savings IT to **`24%/44%/49%`** (`~£2.0bn/yr`); OBR Table 3.3 High Uncertainty & rent warning|
|`TAX-HV-PROPERTY`|`3.608` _(ramp `0.30` Yr1)_|**`3.20`** Lab / **`4.00`** LD (`2.5–4.0`; ramp **`[0.00, 0.50, 0.85, 1.00, 1.00]`**)|Net of AB25/AB26 English HVCTS (`£0.365–£0.4bn/yr` Apr 2028, CBP-10869); IFS top-band reval (`£4.4bn`); RF London underpayment (`£3.1bn`)|
|`TAX-SHARE-BUYBACK`|`1.955`|**`1.40`** (`1.1–1.8`; ramp `[0.50, 0.90, 1.00, 1.00, 1.00]`)|Lib Dem 2024 Manifesto Costings (`£1.42bn` in 2028/29 for 4% FTSE-100 buyback tax; not enacted)|
|`TAX-BANK-SURCHARGE` _(Add to Labour)_|`4.320` _(LD only)_|**`2.80`** Lab (`2.0–3.8`) / **`3.80`** LD (`3.0–4.3`; perm. `8%` + Bank Levy; ramp `[0.35, 0.85, 1.00, 1.00, 1.00]`)|AB26 temporary `3→6%` (Jan 27–Mar 28, `£1.48bn`, Table 6.1 row 55); NEF Oct 2026 Table 2 (`8%` perm. = `£1.8–£2.5bn`); IPPR reserve levy fades w/ QT|
|`TAX-PENSION-FLAT-RELIEF` → `TAX-PENSION-CAP-30`|`6.970` _(30% flat for ALL)_|**`3.00`** if flat 30% for all; **`6.20`** (`5.2–7.5`) **if 30% cap on 40/45% ONLY** _(basic stays 20%)_|IFS _Blueprint for Pensions Tax_ (`£3.0bn` long-run for 30% flat all-savers); net of AB25 `£2k` salary-sacrifice NICs cap (`£4.7bn` 29/30, CBP-10405)|
|`TAX-DST-AVIATION-GAMBLING` → `TAX-DST-AVIATION`|`4.420`|**`3.20`** Lab / **`4.00`** LD (`2.5–4.2`; **Gambling stripped**; ramp `[0.50, 0.85, 1.00, 1.00, 1.00]`)|AB25 RGD `40%`/RBD `25%` (`£1.1–£1.2bn`) + AB26 MGD `25%` (`+£0.15bn`) enacted; remaining DST `6%` (`£1.6–1.8bn`) + FFL (`£1.6–2.2bn`)|
|`TAX-HMRC-COMPLIANCE`|`3.510`|**`1.50`** (`1.0–2.5`; ramp `[0.15, 0.40, 0.70, 0.90, 1.00]`)|Net of `~£12.2–£13.4bn/yr` ALREADY booked across AB24 (`£6.5bn`), SS25 (`£1bn`), AB25 (`£2.4bn`), AB26 Table 6.1 (`£3.16bn` by 31/32); target small-co CT gap (`18.1%`)|
|**Calibrated Portfolio Totals (Year 5 Mature)**|`42.29` Lab / `40.06` LD|**`£35.7bn` Labour** / **`£34.6bn` Lib Dem** _(Year 1: `£9.0bn` Lab / `£9.2bn` LD)_|Strictly non-double-counted post-AB26 portfolios calibrated inside `£34–£36bn/yr` Stability-Rule band|

 

![](https://drive-thirdparty.googleusercontent.com/32/type/text/code)

DELTA_v0.2_Locked_Tables.md

[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Funiversal-credit-statistics-29-april-2013-to-13-august-2026%2Funiversal-credit-quarterly-statistics-29-april-2013-to-13-august-2026)

gov.uk

Universal Credit quarterly statistics, 29 April 2013 to 13 August 2026

Opens in a new window](https://www.gov.uk/government/statistics/universal-credit-statistics-29-april-2013-to-13-august-2026/universal-credit-quarterly-statistics-29-april-2013-to-13-august-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Funiversalcreditcalculator.co.uk%2Fguides%2Funiversal-credit-statistics)

universalcreditcalculator.co.uk

Universal Credit statistics: 8.4 million people in August 2026

Opens in a new window](https://universalcreditcalculator.co.uk/guides/universal-credit-statistics)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fpublications%2Fbenefit-expenditure-and-caseload-tables-guidance-and-methodology%2Fbenefit-expenditure-and-caseload-tables-information-and-guidance)

gov.uk

Guidance and methodology: Benefit expenditure and caseload tables

Opens in a new window](https://www.gov.uk/government/publications/benefit-expenditure-and-caseload-tables-guidance-and-methodology/benefit-expenditure-and-caseload-tables-information-and-guidance)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fdata.parliament.uk%2FDepositedPapers%2FFiles%2FDEP2026-0466%2FAnnex_B__DWP_Evidence_Pack.pdf)

data.parliament.uk

PIP evidence and analysis - Parliament

Opens in a new window](https://data.parliament.uk/DepositedPapers/Files/DEP2026-0466/Annex_B__DWP_Evidence_Pack.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Funiversal-credit-quarterly-statistics-29-april-2013-to-14-may-2026%2Funiversal-credit-childcare-element-statistics-to-may-2026)

gov.uk

Universal Credit childcare element statistics to May 2026 - GOV.UK

Opens in a new window](https://www.gov.uk/government/statistics/universal-credit-quarterly-statistics-29-april-2013-to-14-may-2026/universal-credit-childcare-element-statistics-to-may-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Funiversal-credit-statistics-29-april-2013-to-13-august-2026%2Funiversal-credit-childcare-element-statistics-to-august-2026)

gov.uk

Universal Credit childcare element statistics to August 2026 - GOV.UK

Opens in a new window](https://www.gov.uk/government/statistics/universal-credit-statistics-29-april-2013-to-13-august-2026/universal-credit-childcare-element-statistics-to-august-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.centreforsocialjustice.org.uk%2Fwp-content%2Fuploads%2F2026%2F10%2FCSJ-State_of_Dependency.pdf)

centreforsocialjustice.org.uk

Opens in a new window](https://www.centreforsocialjustice.org.uk/wp-content/uploads/2026/10/CSJ-State_of_Dependency.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fpublications%2Fbudget-2025-document%2Fbudget-2025-html)

gov.uk

Opens in a new window](https://www.gov.uk/government/publications/budget-2025-document/budget-2025-html)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.hubexpat.com%2Fsettle-in-the-united-kingdom)

hubexpat.com

Moving to the UK: Expat Checklist and Settle-in Guide 2026

Opens in a new window](https://www.hubexpat.com/settle-in-the-united-kingdom)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fstateofthenation.uk%2Fwelfare)

stateofthenation.uk

UK Welfare: Universal Credit and Benefit Spending

Opens in a new window](https://stateofthenation.uk/welfare)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.leighjournal.co.uk%2Fnews%2F26734433.children-benefit-free-bus-travel-new-scheme%2F)

leighjournal.co.uk

Children to benefit from free bus travel under new scheme | Leigh

Opens in a new window](https://www.leighjournal.co.uk/news/26734433.children-benefit-free-bus-travel-new-scheme/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fassets.publishing.service.gov.uk%2Fmedia%2F6af33a80d6f102e67326eb46%2F4_Communities_and_Households__11_11_26.pdf)

assets.publishing.service.gov.uk

Statistical Digest of Rural England: - 4 – Communities and Households

Opens in a new window](https://assets.publishing.service.gov.uk/media/6af33a80d6f102e67326eb46/4_Communities_and_Households__11_11_26.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Fkey-findings-statistical-digest-of-rural-england%2Fkey-findings-statistical-digest-of-rural-england)

gov.uk

Key findings, Statistical Digest of Rural England - GOV.UK

Opens in a new window](https://www.gov.uk/government/statistics/key-findings-statistical-digest-of-rural-england/key-findings-statistical-digest-of-rural-england)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.ukhousingreview.org.uk%2Fukhr26%2Ftables-figures%2Fpdf%2F26-111.pdf)

ukhousingreview.org.uk

Opens in a new window](https://www.ukhousingreview.org.uk/ukhr26/tables-figures/pdf/26-111.pdf)

![](https://drive-thirdparty.googleusercontent.com/32/type/text/code)

tax_packages_2026.yaml

[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fassets.publishing.service.gov.uk%2Fmedia%2F6ae1883fe4367e5c8b0467df%2FAB26_Policy_Costing.pdf)

assets.publishing.service.gov.uk

Opens in a new window](https://assets.publishing.service.gov.uk/media/6ae1883fe4367e5c8b0467df/AB26_Policy_Costing.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fassets.publishing.service.gov.uk%2Fmedia%2F6721d2c54da1c0d41942a8d2%2FPolicy_Costing_Document_-_Autumn_Budget_2024.pdf)

assets.publishing.service.gov.uk

Autumn Budget 2024 policy costings - GOV.UK

Opens in a new window](https://assets.publishing.service.gov.uk/media/6721d2c54da1c0d41942a8d2/Policy_Costing_Document_-_Autumn_Budget_2024.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fassets.publishing.service.gov.uk%2Fmedia%2F692872fd2a37784b16ecf676%2FBudget_2025-Policy_Costings.pdf)

assets.publishing.service.gov.uk

Budget 2025 - Policy Costings - GOV.UK

Opens in a new window](https://assets.publishing.service.gov.uk/media/692872fd2a37784b16ecf676/Budget_2025-Policy_Costings.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fcommonslibrary.parliament.uk%2Fresearch-briefings%2Fcbp-10181%2F)

commonslibrary.parliament.uk

Changes to agricultural and business property reliefs for inheritance

Opens in a new window](https://commonslibrary.parliament.uk/research-briefings/cbp-10181/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.fticonsulting.com%2Fuk%2Finsights%2Fperspectives%2Fautumn-budget-2025)

fticonsulting.com

Autumn Budget 2025 | FTI Consulting

Opens in a new window](https://www.fticonsulting.com/uk/insights/perspectives/autumn-budget-2025)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fpublications%2Fchanges-to-agricultural-property-relief-and-business-property-relief%2Fagricultural-property-relief-and-business-property-relief-changes)

gov.uk

Agricultural property relief and business property relief changes

Opens in a new window](https://www.gov.uk/government/publications/changes-to-agricultural-property-relief-and-business-property-relief/agricultural-property-relief-and-business-property-relief-changes)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fpublications%2Fbudget-2026-document%2Fbudget-2026-html)

gov.uk

Opens in a new window](https://www.gov.uk/government/publications/budget-2026-document/budget-2026-html)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Ftaxpolicy.org.uk%2F2026%2F10%2F28%2Fbudget-2026-what-it-means%2F)

taxpolicy.org.uk

Budget 2026 - what it means - Tax Policy Associates

Opens in a new window](https://taxpolicy.org.uk/2026/10/28/budget-2026-what-it-means/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.mynewsdesk.com%2Fuk%2Fhm-revenue-customs-hmrc%2Fpressreleases%2Ftax-gap-2024-25-estimated-at-6-dot-4-percent-3455752)

mynewsdesk.com

Tax Gap 2024-25 estimated at 6.4% - Mynewsdesk

Opens in a new window](https://www.mynewsdesk.com/uk/hm-revenue-customs-hmrc/pressreleases/tax-gap-2024-25-estimated-at-6-dot-4-percent-3455752)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fifs.org.uk%2Fpublications%2Fblueprint-better-tax-treatment-pensions)

ifs.org.uk

A blueprint for a better tax treatment of pensions - IFS

Opens in a new window](https://ifs.org.uk/publications/blueprint-better-tax-treatment-pensions)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.fca.org.uk%2Fdata%2Fmortgage-charter-uptake)

fca.org.uk

Mortgage Charter uptake data - September 2026 - FCA

Opens in a new window](https://www.fca.org.uk/data/mortgage-charter-uptake)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fpublications%2Fmortgage-charter-2026%2Fmortgage-charter)

gov.uk

Mortgage Charter - GOV.UK

Opens in a new window](https://www.gov.uk/government/publications/mortgage-charter-2026/mortgage-charter)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.ukfinance.org.uk%2Fnews-and-insight%2Fblog%2Fthere-link-between-forbearance-arrangements-credit-files-and-mortgage-lending)

ukfinance.org.uk

Is there a link between forbearance arrangements, credit files and

Opens in a new window](https://www.ukfinance.org.uk/news-and-insight/blog/there-link-between-forbearance-arrangements-credit-files-and-mortgage-lending)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.fca.org.uk%2Fpublications%2Fmulti-firm-reviews%2Fcoronavirus-linked-forbearance-key-findings)

fca.org.uk

Coronavirus linked forbearance: key findings - FCA

Opens in a new window](https://www.fca.org.uk/publications/multi-firm-reviews/coronavirus-linked-forbearance-key-findings)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.ukfinance.org.uk%2Fsystem%2Ffiles%2F2026-11%2FUKF%2520Mortgage%2520Arrears%2520%2526%2520Possessions%2520Update%2520%252012%2520November%25202026_0.pdf)

ukfinance.org.uk

Opens in a new window](https://www.ukfinance.org.uk/system/files/2026-11/UKF%20Mortgage%20Arrears%20%26%20Possessions%20Update%20%2012%20November%202026_0.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Fmortgage-and-landlord-possession-statistics-july-to-september-2026%2Fmortgage-and-landlord-possession-statistics-july-to-september-2026)

gov.uk

Mortgage and landlord possession statistics: July to September 2026

Opens in a new window](https://www.gov.uk/government/statistics/mortgage-and-landlord-possession-statistics-july-to-september-2026/mortgage-and-landlord-possession-statistics-july-to-september-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Fmortgage-and-landlord-possession-statistics-april-to-june-2026%2Fmortgage-and-landlord-possession-statistics-april-to-june-2026)

gov.uk

Mortgage and landlord possession statistics: April to June 2026

Opens in a new window](https://www.gov.uk/government/statistics/mortgage-and-landlord-possession-statistics-april-to-june-2026/mortgage-and-landlord-possession-statistics-april-to-june-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Fmortgage-and-landlord-possession-statistics-january-to-march-2026%2Fmortgage-and-landlord-possession-statistics-january-to-march-2026)

gov.uk

Mortgage and landlord possession statistics: January to March 2026

Opens in a new window](https://www.gov.uk/government/statistics/mortgage-and-landlord-possession-statistics-january-to-march-2026/mortgage-and-landlord-possession-statistics-january-to-march-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Fmortgage-and-landlord-possession-statistics-october-to-december-2025%2Fmortgage-and-landlord-possession-statistics-october-to-december-2025)

gov.uk

Mortgage and landlord possession statistics: October to December

Opens in a new window](https://www.gov.uk/government/statistics/mortgage-and-landlord-possession-statistics-october-to-december-2025/mortgage-and-landlord-possession-statistics-october-to-december-2025)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.local.gov.uk%2Fabout%2Fnews%2Flga-response-new-figures-temporary-accommodation-spend)

local.gov.uk

LGA response to new figures on temporary accommodation spend

Opens in a new window](https://www.local.gov.uk/about/news/lga-response-new-figures-temporary-accommodation-spend)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.haverlyconsulting.co.uk%2Ftemporary-accommodation-2027-28-finance-policy-statement-record-children)

haverlyconsulting.co.uk

Record Children in Temporary Accommodation, and a 2027-28

Opens in a new window](https://www.haverlyconsulting.co.uk/temporary-accommodation-2027-28-finance-policy-statement-record-children)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fcommittees.parliament.uk%2Fpublications%2F52715%2Fstandard%2Fpdf%2F)

committees.parliament.uk

Housing Conditions in Temporary Accommodation

Opens in a new window](https://committees.parliament.uk/publications/52715/standard/pdf/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Fstatutory-homelessness-in-england-april-to-june-2026%2Fstatutory-homelessness-in-england-april-to-june-2026)

gov.uk

Statutory homelessness in England: April to June 2026 - GOV.UK

Opens in a new window](https://www.gov.uk/government/statistics/statutory-homelessness-in-england-april-to-june-2026/statutory-homelessness-in-england-april-to-june-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fcollections%2Fenglish-housing-survey-2025-to-2026-headline-findings-on-demographics-and-household-resilience)

gov.uk

English Housing Survey 2025 to 2026: headline findings ... - GOV.UK

Opens in a new window](https://www.gov.uk/government/collections/english-housing-survey-2025-to-2026-headline-findings-on-demographics-and-household-resilience)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fpublications%2Fbenefit-expenditure-and-caseload-tables-2026)

gov.uk

Opens in a new window](https://www.gov.uk/government/publications/benefit-expenditure-and-caseload-tables-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fassets.publishing.service.gov.uk%2Fmedia%2F6a82eee63bd75b81e2329a7b%2FStatutory_Homelessness_England_Time_Series_202603.ods)

assets.publishing.service.gov.uk

Statutory homelessness - GOV.UK

Opens in a new window](https://assets.publishing.service.gov.uk/media/6a82eee63bd75b81e2329a7b/Statutory_Homelessness_England_Time_Series_202603.ods)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.scottishhousingnews.com%2Fcontent%2F2026%2FThe%2520Homelessness%2520Monitor%2520Scotland%25202026.pdf)

scottishhousingnews.com

The homelessness monitor: Scotland 2026 - Scottish Housing News

Opens in a new window](https://www.scottishhousingnews.com/content/2026/The%20Homelessness%20Monitor%20Scotland%202026.pdf)

![](https://drive-thirdparty.googleusercontent.com/32/type/text/csv)

assumptions_register.csv

[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fobr.uk%2Fefo%2Feconomic-and-fiscal-outlook-october-2026%2F)

obr.uk

Economic and fiscal outlook – October 2026

Opens in a new window](https://obr.uk/efo/economic-and-fiscal-outlook-october-2026/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fassets.publishing.service.gov.uk%2Fmedia%2F6b00617707e86cba56db9779%2FBenefit-Expenditure-and-Caseloads-Tables-Autumn-2026..xlsx)

assets.publishing.service.gov.uk

Benefit expenditure and caseloads table: autumn 2026 ... - GOV.UK

Opens in a new window](https://assets.publishing.service.gov.uk/media/6b00617707e86cba56db9779/Benefit-Expenditure-and-Caseloads-Tables-Autumn-2026..xlsx)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwhereyourmoneygoes.co.uk%2Fwelfare-spending-forecast%2F)

whereyourmoneygoes.co.uk

Welfare spending forecast: £431.3bn by 2031-32 (OBR, October 2026)

Opens in a new window](https://whereyourmoneygoes.co.uk/welfare-spending-forecast/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fpublications%2Foctober-2026-economic-and-fiscal-outlook%2Feconomic-and-fiscal-outlook-october-2026)

gov.uk

Economic and fiscal outlook – October 2026 - GOV.UK

Opens in a new window](https://www.gov.uk/government/publications/october-2026-economic-and-fiscal-outlook/economic-and-fiscal-outlook-october-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.independent.co.uk%2Fnews%2Fuk%2Fhome-news%2Fdata-office-for-budget-responsibility-government-conservative-department-for-work-and-pensions-b3080726.html)

independent.co.uk

Fact check: Data suggests working-age welfare bill is under £150bn

Opens in a new window](https://www.independent.co.uk/news/uk/home-news/data-office-for-budget-responsibility-government-conservative-department-for-work-and-pensions-b3080726.html)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.edp24.co.uk%2Fnews%2Fnational%2F26681223.uk-spend-welfare---much-will-rise%2F)

edp24.co.uk

What does the UK spend on welfare – and how much will it rise?

Opens in a new window](https://www.edp24.co.uk/news/national/26681223.uk-spend-welfare---much-will-rise/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fobr.uk%2Fforecasts-in-depth%2Ftax-by-tax-spend-by-spend%2Fwelfare-spending-universal-credit%2F)

obr.uk

Welfare spending: universal credit - Office for Budget Responsibility

Opens in a new window](https://obr.uk/forecasts-in-depth/tax-by-tax-spend-by-spend/welfare-spending-universal-credit/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Funiversal-credit-statistics-29-april-2013-to-13-august-2026%2Funiversal-credit-deductions-statistics-september-2025-to-august-2026)

gov.uk

Universal Credit deductions statistics September 2025 to August 2026

Opens in a new window](https://www.gov.uk/government/statistics/universal-credit-statistics-29-april-2013-to-13-august-2026/universal-credit-deductions-statistics-september-2025-to-august-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Funiversalcreditcalculator.co.uk%2Fguides%2Fbenefit-cap-statistics)

universalcreditcalculator.co.uk

Benefit cap statistics: 160,000 capped in May 2026

Opens in a new window](https://universalcreditcalculator.co.uk/guides/benefit-cap-statistics)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Fbenefit-cap-number-of-households-capped-to-may-2026%2Fbenefit-cap-number-of-households-capped-to-may-2026)

gov.uk

Benefit cap: number of households capped to May 2026 - GOV.UK

Opens in a new window](https://www.gov.uk/government/statistics/benefit-cap-number-of-households-capped-to-may-2026/benefit-cap-number-of-households-capped-to-may-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.savethechildren.org.uk%2Fblogs%2F2026%2Ftwo-child-limit-fact-sheet)

savethechildren.org.uk

Two-child limit scrapped: what it means for UK families in 2026

Opens in a new window](https://www.savethechildren.org.uk/blogs/2026/two-child-limit-fact-sheet)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.moneyhelper.org.uk%2Fen%2Fblog%2Fbenefits-entitlements%2Ftwo-child-benefit-limit-ends)

moneyhelper.org.uk

The two-child benefit limit has ended - MoneyHelper

Opens in a new window](https://www.moneyhelper.org.uk/en/blog/benefits-entitlements/two-child-benefit-limit-ends)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Funiversalcreditcalculator.co.uk%2Fguides%2Ftwo-child-limit-ended)

universalcreditcalculator.co.uk

The two-child limit has ended: what families get now

Opens in a new window](https://universalcreditcalculator.co.uk/guides/two-child-limit-ended)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fnews%2Ftwo-child-limit-scrapped-as-historic-bill-to-lift-450000-children-out-of-poverty-becomes-law)

gov.uk

Two-child limit scrapped as historic Bill to lift 450,000 children out of

Opens in a new window](https://www.gov.uk/government/news/two-child-limit-scrapped-as-historic-bill-to-lift-450000-children-out-of-poverty-becomes-law)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fcommonslibrary.parliament.uk%2Fresearch-briefings%2Fcbp-10474%2F)

commonslibrary.parliament.uk

Universal Credit (Removal of Two Child Limit) Bill

Opens in a new window](https://commonslibrary.parliament.uk/research-briefings/cbp-10474/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fpublications%2Fpoverty-impacts-of-social-security-changes-at-budget-2025%2Fremoving-the-two-child-limit-on-universal-credit-impact-on-low-income-poverty-levels-in-the-united-kingdom)

gov.uk

Removing the two-child limit on Universal Credit: Impact on low

Opens in a new window](https://www.gov.uk/government/publications/poverty-impacts-of-social-security-changes-at-budget-2025/removing-the-two-child-limit-on-universal-credit-impact-on-low-income-poverty-levels-in-the-united-kingdom)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Fstatistics-on-the-impact-of-removing-the-2-child-limit-from-universal-credit-may-2026)

gov.uk

Statistics on the impact of removing the 2-child limit from Universal

Opens in a new window](https://www.gov.uk/government/statistics/statistics-on-the-impact-of-removing-the-2-child-limit-from-universal-credit-may-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.mirror.co.uk%2Fmoney%2Fdwp-new-universal-credit-payment-36677107)

mirror.co.uk

DWP new Universal Credit payment rates from April 2026 - full list

Opens in a new window](https://www.mirror.co.uk/money/dwp-new-universal-credit-payment-36677107)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.oxfordmail.co.uk%2Fnews%2F26747163.dwp-confirms-major-benefit-changes-2027---full-list%2F)

oxfordmail.co.uk

DWP confirms major benefit changes for 2027 – full list - Oxford Mail

Opens in a new window](https://www.oxfordmail.co.uk/news/26747163.dwp-confirms-major-benefit-changes-2027---full-list/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.forestryjournal.co.uk%2Fnews%2F26725668.dwp-universal-credit-claimants-face-new-2027-payment-rates%2F)

forestryjournal.co.uk

DWP Universal Credit claimants face new 2027 payment rates

Opens in a new window](https://www.forestryjournal.co.uk/news/26725668.dwp-universal-credit-claimants-face-new-2027-payment-rates/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fresearchbriefings.files.parliament.uk%2Fdocuments%2FCBP-10358%2FCBP-10358.pdf)

researchbriefings.files.parliament.uk

Changes to Universal Credit rates from April 2026 - UK Parliament

Opens in a new window](https://researchbriefings.files.parliament.uk/documents/CBP-10358/CBP-10358.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Foneletter.uk%2Fletters%2Fdwp-benefits%2Funiversal-credit-rates-2026)

oneletter.uk

Universal Credit rates 2026/27: how much you get - OneLetter

Opens in a new window](https://oneletter.uk/letters/dwp-benefits/universal-credit-rates-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.citizensadvice.org.uk%2Fbenefits%2Funiversal-credit%2Fclaiming%2Fcheck-how-universal-credit-is-changing-in-2026%2F)

citizensadvice.org.uk

Check how Universal Credit has changed in 2026 - Citizens Advice

Opens in a new window](https://www.citizensadvice.org.uk/benefits/universal-credit/claiming/check-how-universal-credit-is-changing-in-2026/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fukonward.com%2Freports%2Fthrough-the-roof-how-to-reduce-housing-benefits-spending%2F)

ukonward.com

Through the Roof: How to reduce housing benefits spending - Onward

Opens in a new window](https://ukonward.com/reports/through-the-roof-how-to-reduce-housing-benefits-spending/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwhereyourmoneygoes.co.uk%2Fhousing%2F)

whereyourmoneygoes.co.uk

Housing: public spending, homelessness and help with rent

Opens in a new window](https://whereyourmoneygoes.co.uk/housing/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.welfare-benefits-unit.org.uk%2Fwp-content%2Fuploads%2F2026%2F07%2FWBU-Benefits-Bulletin-Summer-2026.pdf)

welfare-benefits-unit.org.uk

Benefits Bulletin

Opens in a new window](https://www.welfare-benefits-unit.org.uk/wp-content/uploads/2026/07/WBU-Benefits-Bulletin-Summer-2026.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Fannual-dwp-benefits-statistics-compendium-2026%2Fannual-dwp-benefits-statistics-compendium-2026)

gov.uk

Annual DWP Benefits Statistics Compendium: 2026 - GOV.UK

Opens in a new window](https://www.gov.uk/government/statistics/annual-dwp-benefits-statistics-compendium-2026/annual-dwp-benefits-statistics-compendium-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fvisionarynetwork.co.uk%2F2026%2F08%2F02%2Fhousing-benefit-closes-at-last-but-universal-credit-has-not-simplified-housing-support%2F)

visionarynetwork.co.uk

Housing Benefit closes at last, but Universal Credit has not

Opens in a new window](https://visionarynetwork.co.uk/2026/08/02/housing-benefit-closes-at-last-but-universal-credit-has-not-simplified-housing-support/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.resolutionfoundation.org%2Fpublications%2Fsaving-private-renters%2F)

resolutionfoundation.org

Saving private renters - Resolution Foundation

Opens in a new window](https://www.resolutionfoundation.org/publications/saving-private-renters/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fifs.org.uk%2Feducation-spending%2Fearly-years)

ifs.org.uk

Early years | Institute for Fiscal Studies - IFS

Opens in a new window](https://ifs.org.uk/education-spending/early-years)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fpaycalcuk.co.uk%2Finsights%2Ftwo-child-limit-removal-universal-credit-2026)

paycalcuk.co.uk

Two-child limit removal: who gets more Universal Credit?

Opens in a new window](https://paycalcuk.co.uk/insights/two-child-limit-removal-universal-credit-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fquestions-statements.parliament.uk%2Fwritten-questions%2Fdetail%2F2025-06-13%2F59841%2F)

questions-statements.parliament.uk

Universal Credit: Uprating - Written questions, answers and statements

Opens in a new window](https://questions-statements.parliament.uk/written-questions/detail/2025-06-13/59841/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fquestions-statements.parliament.uk%2Fwritten-questions%2Fdetail%2F2025-06-13%2F59839%2F)

questions-statements.parliament.uk

Universal Credit - Written questions, answers and statements

Opens in a new window](https://questions-statements.parliament.uk/written-questions/detail/2025-06-13/59839/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fcalendar.esd.org.uk%2F)

calendar.esd.org.uk

Metric updates calendar

Opens in a new window](https://calendar.esd.org.uk/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fmacrodatahub.com%2Fdata%2Fuk-universal-credit-claimants-households-2561)

macrodatahub.com

Universal Credit and Scottish benefits — Data Since 2013

Opens in a new window](https://macrodatahub.com/data/uk-universal-credit-claimants-households-2561)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fgithub.com%2FPolicyEngine%2Fpolicyengine-uk-data%2Fissues%2F452)

github.com

UC caseload runs ~40% below administrative counts, capping

Opens in a new window](https://github.com/PolicyEngine/policyengine-uk-data/issues/452)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fguidance%2Fcost-of-living-payment)

gov.uk

Cost of Living Payments - GOV.UK

Opens in a new window](https://www.gov.uk/guidance/cost-of-living-payment)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.moneysavingexpert.com%2Fnews%2F2023%2F03%2Ffirst-cost-of-living-payment-dates-2023-2024%2F)

moneysavingexpert.com

Cost of living payments paid to millions – here's who qualifies and

Opens in a new window](https://www.moneysavingexpert.com/news/2023/03/first-cost-of-living-payment-dates-2023-2024/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Funiversal-credit-low-income-ucli-statistics-may-2026%2Funiversal-credit-low-income-statistics-may-2025-to-may-2026--2)

gov.uk

Universal Credit Low Income statistics, May 2025 to May 2026

Opens in a new window](https://www.gov.uk/government/statistics/universal-credit-low-income-ucli-statistics-may-2026/universal-credit-low-income-statistics-may-2025-to-may-2026--2)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.haverlyconsulting.co.uk%2Frough-sleeping-funding-temporary-accommodation-subsidy-gap-budget-2026)

haverlyconsulting.co.uk

£874m for Rough Sleeping Is Welcome. Temporary Accommodation

Opens in a new window](https://www.haverlyconsulting.co.uk/rough-sleeping-funding-temporary-accommodation-subsidy-gap-budget-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fassets.publishing.service.gov.uk%2Fmedia%2F6ace40cca57ddfe32196abe7%2F7_Rural_Economic_Bulletin_supplementary_tables_14_10_2026.ods)

assets.publishing.service.gov.uk

Rural Economic Bulletin Supplementary Data Tables - GOV.UK

Opens in a new window](https://assets.publishing.service.gov.uk/media/6ace40cca57ddfe32196abe7/7_Rural_Economic_Bulletin_supplementary_tables_14_10_2026.ods)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fassets.publishing.service.gov.uk%2Fmedia%2F6ace409bf1ba855cc196abcd%2F7_Rural_Economic_Bulletin_14_10_2026.pdf)

assets.publishing.service.gov.uk

Statistical Digest of Rural England: - GOV.UK

Opens in a new window](https://assets.publishing.service.gov.uk/media/6ace409bf1ba855cc196abcd/7_Rural_Economic_Bulletin_14_10_2026.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.cumbriaobservatory.org.uk%2Fwp-content%2Fuploads%2F2026%2F11%2FLabour-Market-Briefing-Nov-2026.pdf)

cumbriaobservatory.org.uk

Cumbria Labour Market Briefing – Nov 2026

Opens in a new window](https://www.cumbriaobservatory.org.uk/wp-content/uploads/2026/11/Labour-Market-Briefing-Nov-2026.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fcasrai.org%2Fnews%2Fmhclg-english-housing-survey-2025-2026-headline-demographics-resilience)

casrai.org

English Housing Survey 2025-26 Headline Findings - CASRAI

Opens in a new window](https://casrai.org/news/mhclg-english-housing-survey-2025-2026-headline-demographics-resilience)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fcollections%2Fenglish-housing-survey-2024-to-2025-headline-findings-on-housing-quality-and-energy-efficiency)

gov.uk

English Housing Survey 2024 to 2025: headline findings on housing

Opens in a new window](https://www.gov.uk/government/collections/english-housing-survey-2024-to-2025-headline-findings-on-housing-quality-and-energy-efficiency)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.staging.publishing.service.gov.uk%2Fgovernment%2Fstatistics%2Fchapters-for-english-housing-survey-2024-to-2025-headline-findings-on-housing-quality-and-energy-efficiency%2Fchapter-2-energy-efficiency)

staging.publishing.service.gov.uk

Chapter 2: Energy efficiency - GOV.UK

Opens in a new window](https://www.staging.publishing.service.gov.uk/government/statistics/chapters-for-english-housing-survey-2024-to-2025-headline-findings-on-housing-quality-and-energy-efficiency/chapter-2-energy-efficiency)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Fenglish-housing-survey-2024-to-2025-housing-and-place-fact-sheet%2Fenglish-housing-survey-2024-to-2025-housing-and-place-fact-sheet)

gov.uk

Opens in a new window](https://www.gov.uk/government/statistics/english-housing-survey-2024-to-2025-housing-and-place-fact-sheet/english-housing-survey-2024-to-2025-housing-and-place-fact-sheet)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fassets.publishing.service.gov.uk%2Fmedia%2F6a733816201b38b4dc3c2854%2F2026-fuel-poverty-statistics-report.pdf)

assets.publishing.service.gov.uk

Annual Fuel Poverty Statistics in England, 2026 (2025 data) - GOV.UK

Opens in a new window](https://assets.publishing.service.gov.uk/media/6a733816201b38b4dc3c2854/2026-fuel-poverty-statistics-report.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fresearchbriefings.files.parliament.uk%2Fdocuments%2FCBP-8730%2FCBP-8730.pdf)

researchbriefings.files.parliament.uk

Fuel poverty - UK Parliament

Opens in a new window](https://researchbriefings.files.parliament.uk/documents/CBP-8730/CBP-8730.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fassets.publishing.service.gov.uk%2Fmedia%2F6a0dbb53faac4bc0b0e906a9%2F8_Energy_20_5_2026_v2.pdf)

assets.publishing.service.gov.uk

Statistical Digest of Rural England: - GOV.UK

Opens in a new window](https://assets.publishing.service.gov.uk/media/6a0dbb53faac4bc0b0e906a9/8_Energy_20_5_2026_v2.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fresearchbriefings.files.parliament.uk%2Fdocuments%2FCBP-9889%2FCBP-9889.pdf)

researchbriefings.files.parliament.uk

Energy efficiency of UK homes - UK Parliament

Opens in a new window](https://researchbriefings.files.parliament.uk/documents/CBP-9889/CBP-9889.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fbremnerco.com%2Fwp-content%2Fuploads%2F2025%2F10%2FToo-young-to-count_Why-most-disadvantaged-under-5s-miss-out-on-free-meals_Appendix-.pdf)

bremnerco.com

Too young to count? Why most disadvantaged under-5s miss out on

Opens in a new window](https://bremnerco.com/wp-content/uploads/2025/10/Too-young-to-count_Why-most-disadvantaged-under-5s-miss-out-on-free-meals_Appendix-.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.scotborders.gov.uk%2Fdownloads%2Ffile%2F14207%2Fchild-poverty-stats-for-the-scottish-borders)

scotborders.gov.uk

Child Poverty Stats for Scottish Borders

Opens in a new window](https://www.scotborders.gov.uk/downloads/file/14207/child-poverty-stats-for-the-scottish-borders)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Funiversal-credit%2Fwhat-youll-get)

gov.uk

Universal Credit: What you'll get - GOV.UK

Opens in a new window](https://www.gov.uk/universal-credit/what-youll-get)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.parliament.scot%2Fapi%2Fsitecore%2FCustomMedia%2FOfficialReport%3FmeetingId%3D20086)

parliament.scot

Net Zero, Energy and Transport Committee - Scottish Parliament

Opens in a new window](https://www.parliament.scot/api/sitecore/CustomMedia/OfficialReport?meetingId=20086)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Ftfw.wales%2Fways-to-travel%2Fbus%2Fyoung-persons-1-bus-fare)

tfw.wales

Children and Young persons £1 bus fare | Transport for Wales - TfW

Opens in a new window](https://tfw.wales/ways-to-travel/bus/young-persons-1-bus-fare)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.wales%2F1-bus-fares-young-people-extended-march-2027)

gov.wales

£1 bus fares for young people extended to March 2027 | GOV.WALES

Opens in a new window](https://www.gov.wales/1-bus-fares-young-people-extended-march-2027)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Ffree-school-transport)

gov.uk

Free school transport - GOV.UK

Opens in a new window](https://www.gov.uk/free-school-transport)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fnews%2Fsummer-holiday-savings-start-now-with-free-buses-for-kids)

gov.uk

Summer holiday savings start now with free buses for kids - GOV.UK

Opens in a new window](https://www.gov.uk/government/news/summer-holiday-savings-start-now-with-free-buses-for-kids)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fnews%2Fschools-out-free-bus-travel-for-kids-set-to-launch-in-summer-holiday-cost-of-living-boost)

gov.uk

School's out: Free bus travel for kids set to launch in summer holiday

Opens in a new window](https://www.gov.uk/government/news/schools-out-free-bus-travel-for-kids-set-to-launch-in-summer-holiday-cost-of-living-boost)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fobr.uk%2Fefo%2Feconomic-and-fiscal-outlook-november-2025%2F)

obr.uk

Economic and fiscal outlook – November 2025

Opens in a new window](https://obr.uk/efo/economic-and-fiscal-outlook-november-2025/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.baggette.co.uk%2Fpreparation%2Fautumn-budget-2026%2F)

baggette.co.uk

Autumn Budget 2026: What Changed for Your Finances

Opens in a new window](https://www.baggette.co.uk/preparation/autumn-budget-2026/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fresearchbriefings.files.parliament.uk%2Fdocuments%2FCBP-12245%2FCBP-12245.pdf)

researchbriefings.files.parliament.uk

Autumn Budget 2026: Background briefing - UK Parliament

Opens in a new window](https://researchbriefings.files.parliament.uk/documents/CBP-12245/CBP-12245.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.northeast-ca.gov.uk%2Fasset%2F0%2Fdocument%2F7424%2Fautumn-budget-2026.pdf)

northeast-ca.gov.uk

Autumn Budget, 28 October 2026

Opens in a new window](https://www.northeast-ca.gov.uk/asset/0/document/7424/autumn-budget-2026.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fgithub.com%2FPolicyEngine%2Fuk-autumn-budget-dashboard-2026%2Fissues%2F287)

github.com

Budget day: confirmed measures, what the dashboard models, and

Opens in a new window](https://github.com/PolicyEngine/uk-autumn-budget-dashboard-2026/issues/287)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fresearchbriefings.files.parliament.uk%2Fdocuments%2FSN00093%2FSN00093.pdf)

researchbriefings.files.parliament.uk

Inheritance tax: Current policy and debates - UK Parliament

Opens in a new window](https://researchbriefings.files.parliament.uk/documents/SN00093/SN00093.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fresearchbriefings.files.parliament.uk%2Fdocuments%2FCBP-10405%2FCBP-10405.pdf)

researchbriefings.files.parliament.uk

Autumn Budget 2025: A summary - UK Parliament

Opens in a new window](https://researchbriefings.files.parliament.uk/documents/CBP-10405/CBP-10405.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fadviser.royallondon.com%2Ftechnical-central%2Fpensions%2Fbudgets-and-acts%2Fautumn-budget-2025%2F)

adviser.royallondon.com

2025 Autumn Budget: Key tax, pension, trust and Inheritance Tax

Opens in a new window](https://adviser.royallondon.com/technical-central/pensions/budgets-and-acts/autumn-budget-2025/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fcommonslibrary.parliament.uk%2Fcontent%2Fuploads%2F2026%2F10%2FCBP-12252.pdf)

commonslibrary.parliament.uk

Autumn Budget 2026: A summary - The House of Commons Library

Opens in a new window](https://commonslibrary.parliament.uk/content/uploads/2026/10/CBP-12252.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Ftaxscape.deloitte.com%2Farticle%2Fautumn-budget-2025.aspx)

taxscape.deloitte.com

Autumn Budget 2025 - TaxScape | Deloitte

Opens in a new window](https://taxscape.deloitte.com/article/autumn-budget-2025.aspx)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fcommonslibrary.parliament.uk%2Fresearch-briefings%2Fcbp-10869%2F)

commonslibrary.parliament.uk

High Value Council Tax Surcharge (HVCTS)

Opens in a new window](https://commonslibrary.parliament.uk/research-briefings/cbp-10869/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.competex.co.uk%2Fthe-mansion-tax%2F)

competex.co.uk

The 'mansion tax': High Value Council Tax Surcharge - Competex

Opens in a new window](https://www.competex.co.uk/the-mansion-tax/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.traverssmith.com%2Fknowledge%2Fknowledge-container%2Fbudget-tracker-2026)

traverssmith.com

Budget Tracker (2026) - Travers Smith

Opens in a new window](https://www.traverssmith.com/knowledge/knowledge-container/budget-tracker-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwhereyourmoneygoes.co.uk%2Fannounced-tax-and-benefit-changes%2F)

whereyourmoneygoes.co.uk

Every announced tax and benefit change, and when it starts

Opens in a new window](https://whereyourmoneygoes.co.uk/announced-tax-and-benefit-changes/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fpublications%2Fautumn-budget-2024%2Fautumn-budget-2024-html)

gov.uk

Opens in a new window](https://www.gov.uk/government/publications/autumn-budget-2024/autumn-budget-2024-html)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fcorp-intl.com%2Fnews%2Fspring-statement-2025-tax-measures-tax-gap)

corp-intl.com

Spring Statement 2025 tax measures explained - Corporate INTL

Opens in a new window](https://corp-intl.com/news/spring-statement-2025-tax-measures-tax-gap)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Ftaxscape.deloitte.com%2Fmeasures-autumn-budget-2025%2Fclosing-the-tax-gap.aspx)

taxscape.deloitte.com

Closing the tax gap - TaxScape | Deloitte

Opens in a new window](https://taxscape.deloitte.com/measures-autumn-budget-2025/closing-the-tax-gap.aspx)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fcentax.org.uk%2Fwp-content%2Fuploads%2F2025%2F09%2FAdvaniGazmuribarkerLonsdaleSummers2025_PartnershipNICs.pdf)

centax.org.uk

Equalising National Insurance on Partnership Income - CenTax

Opens in a new window](https://centax.org.uk/wp-content/uploads/2025/09/AdvaniGazmuribarkerLonsdaleSummers2025_PartnershipNICs.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fifs.org.uk%2Fpublications%2Foptions-tax-increases)

ifs.org.uk

Options for tax increases | Institute for Fiscal Studies - IFS

Opens in a new window](https://ifs.org.uk/publications/options-tax-increases)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fneweconomics.org%2F2026%2F10%2Finterest-overdue-why-the-time-is-right-for-a-tax-on-banks)

neweconomics.org

Interest overdue: Why the time is right for a tax on banks

Opens in a new window](https://neweconomics.org/2026/10/interest-overdue-why-the-time-is-right-for-a-tax-on-banks)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.libdems.org.uk%2Ffileadmin%2Fgroups%2F2_Federal_Party%2FDocuments%2FPolicyPapers%2FManifesto_2024%2FFunding_a_Fair_Deal_-_Liberal_Democrat_Manifesto_Costings_2024.pdf)

libdems.org.uk

Opens in a new window](https://www.libdems.org.uk/fileadmin/groups/2_Federal_Party/Documents/PolicyPapers/Manifesto_2024/Funding_a_Fair_Deal_-_Liberal_Democrat_Manifesto_Costings_2024.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fcentax.org.uk%2Fwp-content%2Fuploads%2F2024%2F10%2FAdvaniLonsdaleSummers2024_CGTReform.pdf)

centax.org.uk

Opens in a new window](https://centax.org.uk/wp-content/uploads/2024/10/AdvaniLonsdaleSummers2024_CGTReform.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fdemos.co.uk%2Fwp-content%2Fuploads%2F2026%2F09%2FThe-Investor-Test_2026.pdf)

demos.co.uk

The Investor Test | Demos

Opens in a new window](https://demos.co.uk/wp-content/uploads/2026/09/The-Investor-Test_2026.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fifs.org.uk%2Fsites%2Fdefault%2Ffiles%2F2025-10%2FOptions_for_tax_increases_IFS_Green_Biudget_2025_0.pdf)

ifs.org.uk

Options for tax increases - IFS

Opens in a new window](https://ifs.org.uk/sites/default/files/2025-10/Options_for_tax_increases_IFS_Green_Biudget_2025_0.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.saltus.co.uk%2Fthe-financial-planning-blog%2Freducing-your-tax-burden%2F30-flat-pension-tax-relief-will-it-be-announced-in-the-autumn-budget)

saltus.co.uk

30% flat pension tax relief : Will it be announced in the Autumn

Opens in a new window](https://www.saltus.co.uk/the-financial-planning-blog/reducing-your-tax-burden/30-flat-pension-tax-relief-will-it-be-announced-in-the-autumn-budget)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.taxresearch.org.uk%2FBlog%2F2026%2F09%2F17%2Fpensions-some-data%2F)

taxresearch.org.uk

Pensions: some data - Richard Murphy

Opens in a new window](https://www.taxresearch.org.uk/Blog/2026/09/17/pensions-some-data/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fcommittees.parliament.uk%2Fwrittenevidence%2F167116%2Fhtml%2F)

committees.parliament.uk

Written evidence - TOU0095 - UK Parliament Committees

Opens in a new window](https://committees.parliament.uk/writtenevidence/167116/html/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Ftaxpolicy.org.uk%2F2026%2F10%2F22%2Fshould-bank-tax-go-up%2F)

taxpolicy.org.uk

Banks say they're overtaxed. The TUC disagrees. Who's right?

Opens in a new window](https://taxpolicy.org.uk/2026/10/22/should-bank-tax-go-up/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.bankofengland.co.uk%2Fsterling-monetary-framework%2Freport-2025-26)

bankofengland.co.uk

Report on the Bank's official market operations March 2025

Opens in a new window](https://www.bankofengland.co.uk/sterling-monetary-framework/report-2025-26)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.taxwatchuk.org%2Fhow-to-get-wealthy-taxpayers-to-pay-half-a-billion-more-due-taxes%2F)

taxwatchuk.org

How to get wealthy taxpayers to pay half a billion of their due taxes

Opens in a new window](https://www.taxwatchuk.org/how-to-get-wealthy-taxpayers-to-pay-half-a-billion-more-due-taxes/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fhoa.org.uk%2Fadvice%2Fguides-for-homeowners%2Ffor-owners%2Fmansion-tax-valuations%2F)

hoa.org.uk

Mansion Tax: How The High Value Property Surcharge Works And

Opens in a new window](https://hoa.org.uk/advice/guides-for-homeowners/for-owners/mansion-tax-valuations/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.diyinvestor.net%2Fautumn-budget-2026-when-is-the-budget-and-what-can-investors-expect%2F)

diyinvestor.net

Autumn Budget 2026 - DIY Investor - The Do-It-Yourself Investing Blog

Opens in a new window](https://www.diyinvestor.net/autumn-budget-2026-when-is-the-budget-and-what-can-investors-expect/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.londoninsidernews.co.uk%2Fkemi-badenoch-inheritance-tax-policy%2F)

londoninsidernews.co.uk

Kemi Badenoch Inheritance Tax Policy 2026 - London Insider News

Opens in a new window](https://www.londoninsidernews.co.uk/kemi-badenoch-inheritance-tax-policy/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.swgroup.com%2Finsights-events%2Finsights%2Fgeneral-election-2024-liberal-democrat-tax-policy%2F)

swgroup.com

General Election 2024: Liberal Democrat Tax Policy | S&W Group

Opens in a new window](https://www.swgroup.com/insights-events/insights/general-election-2024-liberal-democrat-tax-policy/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fifs.org.uk%2Fcollections%2Fautumn-budget-2025)

ifs.org.uk

Autumn Budget 2025 | Institute for Fiscal Studies - IFS

Opens in a new window](https://ifs.org.uk/collections/autumn-budget-2025)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fkpmg.com%2Fuk%2Fen%2Finsights%2Ftax%2Ftmd-tax-and-the-party-conferences-2026.html)

kpmg.com

Tax and the party conferences 2026 | KPMG UK

Opens in a new window](https://kpmg.com/uk/en/insights/tax/tmd-tax-and-the-party-conferences-2026.html)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.financialinstitutionsnews.com%2F2026%2F06%2F10%2Fregulators-publish-mortgage-lending-statistics%2F)

financialinstitutionsnews.com

Regulators publish mortgage lending statistics - FIN.

Opens in a new window](https://www.financialinstitutionsnews.com/2026/06/10/regulators-publish-mortgage-lending-statistics/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fbuiltplace.com%2Fweekly-summary-11th-september-2026%2F)

builtplace.com

Weekly Summary: 11th September 2026 - BuiltPlace

Opens in a new window](https://builtplace.com/weekly-summary-11th-september-2026/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fmortgagesoup.co.uk%2Fnearly-900000-borrowers-lock-in-mortgage-deals-early%2F)

mortgagesoup.co.uk

Nearly 900000 borrowers lock in mortgage deals early

Opens in a new window](https://mortgagesoup.co.uk/nearly-900000-borrowers-lock-in-mortgage-deals-early/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.albionfa.co.uk%2Fblog%2Fthe-coming-mortgage-crisis-a-grim-reality-for-uk-homeowners%2F)

albionfa.co.uk

The Coming Mortgage Crisis: A Grim Reality for UK Homeowners

Opens in a new window](https://www.albionfa.co.uk/blog/the-coming-mortgage-crisis-a-grim-reality-for-uk-homeowners/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fconsumerfinancelaw.co.uk%2Fwp%2Fcategory%2Fmortgages%2F)

consumerfinancelaw.co.uk

Mortgages - Consumer Finance Law

Opens in a new window](https://consumerfinancelaw.co.uk/wp/category/mortgages/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.freeths.co.uk%2Fhorizon-scanner%2Ffinancial-services-regulation%2F)

freeths.co.uk

Financial Services Regulation - Freeths

Opens in a new window](https://www.freeths.co.uk/horizon-scanner/financial-services-regulation/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Ftotalveteran.com%2Fjournal%2Fveteran-debt-mortgage-arrears-uk.html)

totalveteran.com

Debt and Mortgage Arrears After Leaving the Forces - Total Veteran

Opens in a new window](https://totalveteran.com/journal/veteran-debt-mortgage-arrears-uk.html)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.financial-ombudsman.org.uk%2Fdecision%2FDRN-4819313.pdf)

financial-ombudsman.org.uk

Decision Reference DRN-4819313 - Financial Ombudsman Service

Opens in a new window](https://www.financial-ombudsman.org.uk/decision/DRN-4819313.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.manormortgagesdirect.com%2Fswitch-repayment-to-interest-only)

manormortgagesdirect.com

Can You Switch Repayment to Interest-Only Mid-Term - 2026 Guide

Opens in a new window](https://www.manormortgagesdirect.com/switch-repayment-to-interest-only)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fexplained.datamap.uk%2Ftemporary-accommodation)

explained.datamap.uk

How many people are living in temporary accommodation

Opens in a new window](https://explained.datamap.uk/temporary-accommodation)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fthemoneycharity.org.uk%2Fwp-content%2Fuploads%2F2026%2F07%2FJuly-2026-Money-Statistics.pdf)

themoneycharity.org.uk

July 2026 Money Statistics.pptx

Opens in a new window](https://themoneycharity.org.uk/wp-content/uploads/2026/07/July-2026-Money-Statistics.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwoodhallmortgages.co.uk%2Fmortgage-arrears-fall-eighth-consecutive-quarter-q2-2026%2F)

woodhallmortgages.co.uk

Mortgage Arrears Fall Again In Q2 2026 | Woodhall

Opens in a new window](https://woodhallmortgages.co.uk/mortgage-arrears-fall-eighth-consecutive-quarter-q2-2026/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fdemocracy.slough.gov.uk%2FmgConvert2PDF.aspx%3FID%3D89970)

democracy.slough.gov.uk

Homelessness and Rough Sleeping Strategy – Evidence Review

Opens in a new window](https://democracy.slough.gov.uk/mgConvert2PDF.aspx?ID=89970)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fqna.files.parliament.uk%2Fqnadailyreports%2FWritten-Questions-Answers-Statements-Daily-Report-Commons-2026-11-19.pdf)

qna.files.parliament.uk

Daily Report Thursday, 19 November 2026 - UK Parliament

Opens in a new window](https://qna.files.parliament.uk/qnadailyreports/Written-Questions-Answers-Statements-Daily-Report-Commons-2026-11-19.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.housingexecutive.co.uk%2Fcouncils-spend-8m-per-day-on-temporary-accommodation%2F)

housingexecutive.co.uk

Councils Spend £8m Per Day on Temporary Accommodation

Opens in a new window](https://www.housingexecutive.co.uk/councils-spend-8m-per-day-on-temporary-accommodation/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.localgov.co.uk%2FCouncils-spend-8m-a-day-on-temporary-accommodation%2F64954)

localgov.co.uk

Councils spend £8m a day on temporary accommodation - LocalGov

Opens in a new window](https://www.localgov.co.uk/Councils-spend-8m-a-day-on-temporary-accommodation/64954)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fmorsinliving.com%2Fcouncil-partnerships)

morsinliving.com

Council Partnerships | Morsin Living London

Opens in a new window](https://morsinliving.com/council-partnerships)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.local.gov.uk%2Fpublications%2Flocal-housing-allowance-rate-and-temporary-accomodation-reimbursement-process)

local.gov.uk

The Local Housing Allowance rate and temporary accomodation

Opens in a new window](https://www.local.gov.uk/publications/local-housing-allowance-rate-and-temporary-accomodation-reimbursement-process)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.gov.uk%2Fgovernment%2Fstatistics%2Fstatutory-homelessness-in-england-january-to-march-2026%2Fstatutory-homelessness-in-england-january-to-march-2026)

gov.uk

Statutory homelessness in England: January to March 2026 - GOV.UK

Opens in a new window](https://www.gov.uk/government/statistics/statutory-homelessness-in-england-january-to-march-2026/statutory-homelessness-in-england-january-to-march-2026)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fbuiltplace.com%2Fweekly-summary-1st-may-2026%2F)

builtplace.com

Weekly Summary: 1st May 2026 - BuiltPlace

Opens in a new window](https://builtplace.com/weekly-summary-1st-may-2026/)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fcles.org.uk%2Fwp-content%2Fuploads%2FRORE-Homeless-Tycoons.pdf)

cles.org.uk

Opens in a new window](https://cles.org.uk/wp-content/uploads/RORE-Homeless-Tycoons.pdf)[

![](https://t0.gstatic.com/faviconV2?client=BARD&type=FAVICON&size=256&fallback_opts=TYPE,SIZE,URL&url=https%3A%2F%2Fwww.standard.co.uk%2Fnews%2Fpolitics%2Flondon-property-council-bill-increases-b1298255.html)

standard.co.uk

Londoners 'underpaying £3.1bn of property tax' as huge council bill





](https://www.standard.co.uk/news/politics/london-property-council-bill-increases-b1298255.html)