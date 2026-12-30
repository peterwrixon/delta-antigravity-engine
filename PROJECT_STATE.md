# Project DELTA — Master Project State & Active Order of Play

**Last Updated:** 30 December 2026  
**Active Engine & Standards:** `delta-antigravity-engine` Model **v0.6.0** (`release/v0.6.0`, Document Suite `v1.1` + `v0.5.0` Pillar 3) | `config/presentation_standards.yaml` **v1.3** | `venv/bin/pytest -q`: **79/79 passing** (51 Pillar 1/2/4 `v0.6.0` + 18 Pillar 3 `v0.5.0` + 4 Ready-Reckoner + 6 Plan 2 Threshold Freeze)  
**Single Source of Numeric Truth:** `outputs/locked_tables/DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md` (active UK lead `portfolio_a_plus`) and `outputs/portfolio_b/DELTA_v0.6.0_PortfolioB_Locked_Tables.md` (co-lead `portfolio_b`). Both files auto-prepend the full **v1.3 PROSE AND TABLE DRAFTING CONTRACT**.

---

## 1. Locked Core Architecture & Fiscal Anchors (Model v0.6.0)

* **UK Consolidated Tax Envelope (`Table 1` & `Table 1A`):**
  * **Active UK Lead — Portfolio A+ (£33.0bn mature):** Adds **IHT Lifetime Gifting and Surplus-Income Loophole Closure** (`+£2.30bn/yr`, deducted from the original `£5.00bn` Optional IHT Reserve; `£2.70bn` remaining quarantined) to fund the **Lifecycle Child Consumables Schedule** (`£31.913bn/yr` Comp 1). Clears Year 5 Stability Rule with **-£0.83bn (-£0.8bn rounded) Post-Tax PSCBD surplus** after explicit UK RDEL Barnett (+£1.01bn incl. Rail 1); Year 10 Post-Tax PSNB **-£3.3bn**; PSNFL/GDP **+2.05% (Yr 5) to +2.64% (Yr 10)**.
  * **Co-Lead — Portfolio B (£32.7bn mature):** Adds **IHT Lifetime Gifting and Surplus-Income Loophole Closure** (`+£2.30bn/yr`) and calibrates `TAX-CGT-GRADUATED-PB` (`+£0.80bn` to `£7.60bn`, zero RNRB/APR/BPR abolition). Clears Year 5 Stability Rule with **-£0.57bn (-£0.6bn rounded) Post-Tax PSCBD surplus**; Year 10 PSNB **-£3.0bn**; PSNFL/GDP **+2.00% to +2.63%**.
  * **England-Only Benchmark — Portfolio A (£27.5bn mature):** Unchanged benchmark showing **+£4.89bn (+£4.9bn) Year 5 PSCBD gap** incl. UK RDEL Barnett.
  * **OBR Oct 2026 Headroom Anchor:** **£15.0bn** Stability Rule / **£24.0bn** Investment Rule.
* **RP-1 Upgrades Locked in `v0.6.0`:**
  * **Lifecycle Child Consumables Schedule (`5,350,000` children, `365/7` wks/yr):** Ages 0–2 (`14.4%`, `£36/wk`, `£1.446bn`), Ages 3–10 (`45.6%`, `£27/wk`, `£3.435bn`), Ages 11–18 (`40.0%`, `£39/wk`, `£4.352bn`) → `£9.233bn` child + `£22.680bn` adult (`0.5` second-adult weight) = **`£31.913bn/yr`**. Modified OECD `oecd_eh` preserved in Component 2 utilities.
  * **Two-Tier Work Allowance (`£450 Standard / £710 Non-Housing`):** Standard `£450/mo` (`£5,400/yr`) for working households with housing costs and childless/non-disabled claimants; Protected Higher `£710/mo` (`£8,520/yr`) preserved identically to 2026/27 Regulation 22 (`£0.0bn` Ledger 1 impact).
  * **Locked Table 2C (Parts A & B):** Monthly cash vs. total package entitlement comparison across 11 out-of-work archetypes (incl. Benefit-Capped 3-child family) and 4 in-work archetypes.
* **Devolved Barnett Boundaries (19.86% UK RDEL):**
  * **RP-2 (HE):** Explicit UK RDEL Barnett (+£1.01bn Yr 5; +£4.7bn 5-yr, including +£0.032bn/yr on Rail 1 Starter Pack) scored inside PSCBD. Loan savings (`RAME`), optional Rail 2 lending, and `S.11001` PWLB sit outside Barnett (**£0.00 negative clawback**; devolved PWLB opt-in + Legislative Consent Motions for summer clause).
  * **RP-3 (Mortgage Arrears ICR):** Pre-verified in `fiscal_reconciler.py`. Upfront RDEL admin (£5.0m/yr) triggers **£0.99m/yr (`neg`)** Barnett (£2.26m/yr incl. steady-state servicing, still `neg`). Annual ICR loan outlays (£0.126bn/yr: £0.097bn F.4 + £0.029bn D.99 RAME) sit strictly outside Barnett (£0.00 clawback; devolved opt-in).
* **Pillar 2 Locked Anchors (HE, Living-Essentials Rails & SPTSA):**
  * **Layer 3 Lead (`REF-FREM-40`, Choice B Net TRAC + Living-Essentials Rails):** Floating **2.45% nominal PES (2025) 09** lock; **£38,925** mean debt (£6,265 below Plan 5; £13,075 below Plan 2); **29.50%** unified DfE RAB & ONS D.99 (**0.00pp gap**; **0.00% surviving full-repayer RAB**); **£5.17bn** unified cohort RAB + **£2.77bn** Direct Uni Grants (**£13,110/FTE** Net TRAC; £0.00 domestic deficit) = **£7.94bn** Total Core HE Subsidy; Nursing **£4,500**, AHP **£5,500**; constant NHS LSF (£0.68bn) & DHSC tariffs (£1.75bn) isolated; **53.5% GraT / 46.5% Non-GraT** (81.8% grad-funded; **£101/adult** static Non-GraT, £6/adult above Plan 5).
  * **Two-Rail Living-Essentials Architecture (`Model v0.6.0`):**
    * **Rail 1 (Entry Starter Pack Voucher, `RDEL`):** Universal **£350** entry voucher across 450,000 English FT UG entrants + 1.5% delivery admin = **£0.160bn/yr England RDEL** + **£0.032bn/yr (19.86%) UK RDEL Barnett** = **£0.192bn/yr UK PSCBD**.
    * **Option A Commuter Deduplication & Rail 2 (Optional Study & Personal Essentials ICR Loan, `F.4` / `D.99 RAME`):** Splits legacy £1,685/yr commuter bundle into **£1,080/yr pure Commuter Transport** (matching RP-1 Component 4) and migrates £605/yr course equipment universally into **Rail 2 (£1,000/yr lead cap at 60% optional take-up; £750/yr comparator and £0/yr base in Table 3C)** on the floating 2.45% nominal PES rail (£0.660bn/yr gross lending = £0.364bn F.4 + £0.295bn marginal D.99 RAME; **£0.00 RDEL**, **£0.00 Barnett**, **0.00pp DfE–ONS gap**).
  * **Zero-CPO `S.11001` Split-Spec SPTSA:** **1,020,000 beds** at **£83,059/bed (£84.72bn CapEx)** = 800k Band A New Builds (£92k) + 180k Band B Hall Retrofits (£44k) + 40k `Option T3` Turnkey Buys (£80k). Decoupled 9-yr ramp (150k active Yr 1 -> 1.02m Yr 9). 40-wk inclusive rents **£127.50/wk National / £172.50/wk London**; £3,200 FF&E; £863.78/bed sinking fund + Yrs 30–50 liquidity bridge; £1,900 Nat / £2,400 Lon OPEX (~19k FTEs); 1:18 in-house heat-pump laundry hubs; Four-Limb Summer Clause (£209.5m/yr net surplus). Peak Yr 10 PWLB debt **£75.2bn** amortises to **£0.0bn Yr 50**.
  * **Years 1–9 Transition Bridge:** **Hybrid `Option T1-B` + `Option T3`** (sunsetted ex-post Plan 5 principal credit capped at VOA Student-BRMA 30th-pct £170 Nat / £265 Lon; £5.19bn 9-yr D.99 PSNI England lead; £0.130bn RDEL admin; 0%–5% landlord capture).
* **Hard Red Lines (Series-Wide):** Zero Lifelong Probate; Zero LURA 2023 CPOs; Dual-Ledger Firewall (**£0.0bn** unverified prevention/HMO credits in Ledger 1; Ledger 2 High TA capped <= **£2.93bn** MHCLG RO4); Zero political-party attribution tables (neutral 6-Lens Scrutiny Matrix only); Zero inline monospace backticks or `"shelter"` in Policy Papers and Policy Briefs.

---

## 2. Deliverable & Pipeline Status Matrix

| Workstream / Deliverable | Status | Notes / Immediate Action |
|---|---|---|
| Engine v0.6.0 & Locked Tables | **LOCKED** | `79/79` repo-wide pytest checks passing (`51` Pillar 1/2/4 + `18` Pillar 3 + `4` Ready-Reckoner + `6` Plan 2 Threshold Freeze); Lifecycle Child Consumables Schedule (`£31.913bn/yr`), IHT Lifetime Gifting and Surplus-Income Loophole Closure (`£2.30bn/yr`, `£2.70bn` remaining reserve), Two-Tier Work Allowance (`£450 / £710`), and **Locked Table 2C** locked in uniquely named `DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md` and `DELTA_v0.6.0_PortfolioB_Locked_Tables.md` packs; Pillar 2 & 3 standalone unchanged. |
| Model Specifications & External Fit Suite (`docs/models/`) | **LOCKED** | Complete plain-English 8-section model specifications and external 2026 benchmark checks across all pillars (`uc_living_standards.md`, `he_student_loans.md`, `plan2_threshold_freeze.md`, `student_accommodation.md`, `mortgage_protection_icr.md`, `consolidated_fiscal.md`, and master index `docs/models/README.md`); `RP-2` Section 8.4 external benchmarking appendix integrated; pre-`v1.1` tone/claim calibration and `v0.5.2` sweep complete (`ENG-01`–`ENG-08` done; awaiting explicit user sign-off to tag `v1.1`). |
| Standards & QA Harness (`v1.3`) | **LOCKED** | `presentation_standards.yaml` v1.3 (adds `policy_brief` 10.5pt / 4-page profile), `templates/policy_brief.css` (UK Parliament / GOV.UK 10.5pt print CSS), `clean_manuscript_markdown.py`, `verify_manuscript_polish.py` (with `verify_pb_pdf_layout()` gate), dynamic `chart_generator.py` (8 web PNGs + 7 A4 print PNGs incl. `pb2_fig_course_funding_split.png`), updated `AGENTS.md`. |
| **RP-2** (Model v0.6.0, 41,520 words) | **LOCKED** | Passes `verify_manuscript_polish.py` (0 issues; `73/73` repo checks, paragraph-numbered `RP-2` + `MN-2` synced across all 5 canonical batches; 100% v1.3 compliant). |
| **PP-2** (Model v0.6.0, 12,317 words) + Charts | **LOCKED** | Passes `verify_manuscript_polish.py` (0 issues; Single-H1 verified; all PNG charts & `pp2_charts_spec.json` regenerated from `v0.6.0` locked tables). |
| **RP-1, RP-3, RP-4** (Model v0.6.0 Synced) | **LOCKED** | All 3 canonical batch sets synced to locked tables (`Portfolio A+` `-£2.05bn` UK lead, `Portfolio B` `-£0.95bn` co-lead, `Portfolio A` `+£1.34bn` benchmark, verbatim `Table 1` & `Table 1A`, Rail 1 + Rail 2 + `S.11001` SPTSA), recompiled via `compile_manuscripts.py`, passing `verify_manuscript_polish.py` (0 issues). |
| **PB-2A..2D, EX-2-1..4 & MN-2** (Model v0.6.0 PDFs) | **LOCKED** | All 4 Policy Briefs (`PB-2A`–`PB-2D`, 4 A4 pages each), 4 Explainers (`EX-2-1`–`EX-2-4`, 3 A4 pages each), and peer-review note `MN-2` (2 A4 pages) harmonised to `Model v0.6.0`, passing `v1.3` polish and red-team layout audits (0 issues). |
| **RP-3 v3.0, PP-3 & PB-3A..3D Pillar 3 Suite** (Pillar 3 Engine `v0.5.0` inside `v0.6.0`) | **LOCKED** | Complete release-hardened Pillar 3 suite: 10-decile preventative Two-Tier ICR Mortgage Protection engine (`config/rp3_mortgage_v050.yaml`, `src/delta_engine/mortgage_arrears.py`, `outputs/locked_tables/DELTA_v0.5.0_RP3_Tables.md` Tables 5–5F incl. Joint Recession stress test & exact F.4 loan stock / live-gilt D.41 carry memo), `RP-3.md` (34,193 words, 115/115 locked table parity, 0 `v1.3` issues), `PP-3.md` (14,653 words, 3-way sign conventions, Single-H1, 0 `v1.3` issues), 8 native-A4 dual-output 300-DPI PNGs + `outputs/locked_tables/charts/pp3_charts_spec.json`, release PDFs (`RP-3` & `PP-3`), plus all four 4-page 10.5pt Policy Briefs (`PB-3A`, `PB-3B`, `PB-3C`, `PB-3D` — byte-identical 324-word Shared Spine, 0 Markdown issues, 0 PDF layout issues across all 16 pages). Passing **73/73** pytest checks (51 consolidated `v0.6.0` + 18 Pillar 3 `v0.5.0` + 4 Ready-Reckoner) with Pillar 3 standalone unchanged. |
| **PP-1 + PB-1**, **PP-4 + PB-4** | **QUEUED** | Merge/release Pillar 3 `v0.5.0`, then draft Pillar 1 (`PP-1` + `PB-1`) and Pillar 4 (`PP-4` + `PB-4`). |

---

## 3. Active Order of Play (Execute Strictly in Sequence)

### Step 1: Final 2-Minute `PP-2` Chart & Heading Micro-Patch (**COMPLETED**)
- Restored **Social Sciences and Psychology** bar in Figure 3 (12 bars covering all 14 subjects), polished Figure 0 and Figure 4, demoted `PP-2` Batch 2 headings for Single-H1 compliance, and added Single-H1 guard.

### Step 2: Sync Consolidated `Table 1` & `Table 1A` Across `RP-1`, `RP-3`, and `RP-4` (**COMPLETED**)
- Synced `RP-1`, `RP-3` (+ Devolved Barnett Boundary verification), and `RP-4` to `Portfolio A+` active UK lead, `Portfolio B` co-lead, and Zero-CPO `S.11001` Split-Spec SPTSA.

### Step 3: Model `v0.4.1` Living-Essentials Upgrade & Pillar 2 Functional Policy Briefs (`PB-2B`, `PB-2A`, `PB-2C`) (**COMPLETED**)
- Upgraded engine, configs, exporter, `chart_generator.py`, and tests to `v0.4.1` (`43/43` pytest passing), regenerated both `DELTA_v0.4.1_Locked_Tables.md` packs and all 7 `PP-2` / `PB-2A` 300 DPI charts (including `pb2a_fig2_fairness_and_family_relief.png`), synced `RP-1`–`RP-4` and `PP-2` canonical batches, and locked all three functional briefs in `manuscripts/PB-2/` (`policy_brief_2a_*`, `policy_brief_2b_*`, `policy_brief_2c_*`) with identical Page 1 Shared Spine and 0 `v1.2` issues across all 8 documents. Ready to commit and tag `v0.4.1-pillar2-complete`.

### Step 4 (NEXT ACTION): Communications & Calendar Gates (Live December 2026 – April 2027)
* **Wave 0 (10–18 Dec 2026):** Quiet technical pre-check with 5–10 high-trust readers (HEPI, Wonkhe, IFS HE team, House of Commons Library); pitch Jan Wonkhe/HEPI piece. No pre-Christmas Westminster blasts.
* **Wave 1 (6–30 Jan 2027):** Ride **1 Jan 2027 LLE launch**; submit formal `OfS 2026.63` consultation response (`PB-2B` + `PP-2` Annex) by 25–30 Jan ahead of **4 Feb 2027 hard deadline**; share with UUK, RCN, UCU, NUS, HE press.
* **Wave 2 (Feb 2027):** Targeted 4-line emails with `PB-2A` / `PB-2C` PDFs to Select Committee Clerks (Education, Treasury, PAC on 9 Dec NAO report, Housing), 25–35 MPs in at-risk provider / high-HMO seats, and cross-spectrum think tanks.
* **Wave 3 (Mar–Apr 2027):** Integrate full 4-pillar suite ahead of Spring Forecast and **24 Mar 2027 Future Homes Standard**.

### Steps 5 to 7: Remaining Policy Papers & Briefs
* **Step 5:** Complete Pillar 3 suite (`RP-3` v3.0 + `PP-3` + 8 dual-output charts + `PB-3A..3D` 4-page 10.5pt PDFs + release PDFs) **COMPLETED** on `feat/rp3-v0.5.0-overhaul`; ready to commit, PR into `main`, and tag `v0.5.0`.
* **Step 6:** Draft `PP-1` & `PB-1`.
* **Step 7:** Draft `PP-4` & `PB-4`.