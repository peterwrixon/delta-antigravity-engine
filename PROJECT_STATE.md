# Project DELTA — Master Project State & Active Order of Play

**Last Updated:** 11 December 2026  
**Active Engine & Standards:** `delta-antigravity-engine` Model **v0.4.1** (`main`) / **v0.5.0-dev** (`feat/rp3-v0.5.0-overhaul`) | `config/presentation_standards.yaml` **v1.3** | `venv/bin/pytest -q`: **62/62 passing** (44 legacy `v0.4.1` + 18 Pillar 3 `v0.5.0-dev`)  
**Single Source of Numeric Truth:** `outputs/locked_tables/DELTA_v0.4.1_Locked_Tables.md` (active UK lead `portfolio_a_plus`) and `outputs/portfolio_b/DELTA_v0.4.1_Locked_Tables.md` (co-lead `portfolio_b`). Both files auto-prepend the full **v1.2 PROSE AND TABLE DRAFTING CONTRACT**.

---

## 1. Locked Core Architecture & Fiscal Anchors (Model v0.4.1)

* **UK Consolidated Tax Envelope (`Table 1` & `Table 1A`):**
  * **Active UK Lead — Portfolio A+ (£30.7bn mature):** Clears Year 5 Stability Rule with **-£2.05bn (-£2.1bn rounded) Post-Tax PSCBD surplus** after explicit UK RDEL Barnett (+£1.01bn incl. Rail 1); Year 10 Post-Tax PSNB **-£4.7bn**; PSNFL/GDP **+1.78% (Yr 5) to +2.19% (Yr 10)**.
  * **Co-Lead — Portfolio B (£29.6bn mature):** Clears Year 5 Stability Rule with **-£0.95bn (-£0.9bn rounded) Post-Tax PSCBD surplus**; Year 10 PSNB **-£3.4bn**; PSNFL/GDP **+1.82% to +2.40%**.
  * **England-Only Benchmark — Portfolio A (£27.5bn mature):** Shows **+£1.34bn (+£1.3bn) Year 5 PSCBD gap** once explicit UK RDEL Barnett is included; retained strictly as benchmark.
  * **OBR Oct 2026 Headroom Anchor:** **£15.0bn** Stability Rule / **£24.0bn** Investment Rule.
* **Devolved Barnett Boundaries (19.86% UK RDEL):**
  * **RP-2 (HE):** Explicit UK RDEL Barnett (+£1.01bn Yr 5; +£4.7bn 5-yr, including +£0.032bn/yr on Rail 1 Starter Pack) scored inside PSCBD. Loan savings (`RAME`), optional Rail 2 lending, and `S.11001` PWLB sit outside Barnett (**£0.00 negative clawback**; devolved PWLB opt-in + Legislative Consent Motions for summer clause).
  * **RP-3 (Mortgage Arrears ICR):** Pre-verified in `fiscal_reconciler.py`. Upfront RDEL admin (£5.0m/yr) triggers **£0.99m/yr (`neg`)** Barnett (£2.26m/yr incl. steady-state servicing, still `neg`). Annual ICR loan outlays (£0.126bn/yr: £0.097bn F.4 + £0.029bn D.99 RAME) sit strictly outside Barnett (£0.00 clawback; devolved opt-in).
* **Pillar 2 Locked Anchors (HE, Living-Essentials Rails & SPTSA):**
  * **Layer 3 Lead (`REF-FREM-40`, Choice B Net TRAC + Living-Essentials Rails):** Floating **2.45% nominal PES (2025) 09** lock; **£38,925** mean debt (£6,265 below Plan 5; £13,075 below Plan 2); **29.50%** unified DfE RAB & ONS D.99 (**0.00pp gap**; **0.00% surviving full-repayer RAB**); **£5.17bn** unified cohort RAB + **£2.77bn** Direct Uni Grants (**£13,110/FTE** Net TRAC; £0.00 domestic deficit) = **£7.94bn** Total Core HE Subsidy; Nursing **£4,500**, AHP **£5,500**; constant NHS LSF (£0.68bn) & DHSC tariffs (£1.75bn) isolated; **53.5% GraT / 46.5% Non-GraT** (81.8% grad-funded; **£101/adult** static Non-GraT, £6/adult above Plan 5).
  * **Two-Rail Living-Essentials Architecture (`v0.4.1`):**
    * **Rail 1 (Entry Starter Pack Voucher, `RDEL`):** Universal **£350** entry voucher across 450,000 English FT UG entrants + 1.5% delivery admin = **£0.160bn/yr England RDEL** + **£0.032bn/yr (19.86%) UK RDEL Barnett** = **£0.192bn/yr UK PSCBD**.
    * **Option A Commuter Deduplication & Rail 2 (Optional Study & Personal Essentials ICR Loan, `F.4` / `D.99 RAME`):** Splits legacy £1,685/yr commuter bundle into **£1,080/yr pure Commuter Transport** (matching RP-1 Component 4) and migrates £605/yr course equipment universally into **Rail 2 (£1,000/yr lead cap at 60% optional take-up; £750/yr comparator and £0/yr base in Table 3C)** on the floating 2.45% nominal PES rail (£0.660bn/yr gross lending = £0.364bn F.4 + £0.295bn marginal D.99 RAME; **£0.00 RDEL**, **£0.00 Barnett**, **0.00pp DfE–ONS gap**).
  * **Zero-CPO `S.11001` Split-Spec SPTSA:** **1,020,000 beds** at **£83,059/bed (£84.72bn CapEx)** = 800k Band A New Builds (£92k) + 180k Band B Hall Retrofits (£44k) + 40k `Option T3` Turnkey Buys (£80k). Decoupled 9-yr ramp (150k active Yr 1 -> 1.02m Yr 9). 40-wk inclusive rents **£127.50/wk National / £172.50/wk London**; £3,200 FF&E; £863.78/bed sinking fund + Yrs 30–50 liquidity bridge; £1,900 Nat / £2,400 Lon OPEX (~19k FTEs); 1:18 in-house heat-pump laundry hubs; Four-Limb Summer Clause (£209.5m/yr net surplus). Peak Yr 10 PWLB debt **£75.2bn** amortises to **£0.0bn Yr 50**.
  * **Years 1–9 Transition Bridge:** **Hybrid `Option T1-B` + `Option T3`** (sunsetted ex-post Plan 5 principal credit capped at VOA Student-BRMA 30th-pct £170 Nat / £265 Lon; £5.19bn 9-yr D.99 PSNI England lead; £0.130bn RDEL admin; 0%–5% landlord capture).
* **Hard Red Lines (Series-Wide):** Zero Lifelong Probate; Zero LURA 2023 CPOs; Dual-Ledger Firewall (**£0.0bn** unverified prevention/HMO credits in Ledger 1; Ledger 2 High TA capped <= **£2.93bn** MHCLG RO4); Zero political-party attribution tables (neutral 6-Lens Scrutiny Matrix only); Zero inline monospace backticks or `"shelter"` in Policy Papers and Policy Briefs.

---

## 2. Deliverable & Pipeline Status Matrix

| Workstream / Deliverable | Status | Notes / Immediate Action |
|---|---|---|
| Engine v0.4.1 & Locked Tables | **LOCKED** | `44/44` pytest passing; Rail 1 (`£350` Starter Pack), Option A (`£1,080` commuter transport), Rail 2 (`£1,000/yr` optional Essentials ICR), and **Table 3D** (14-subject per-course-completer lifetime funding decomposition) locked; `v1.3` Drafting Contract auto-stamped in both `DELTA_v0.4.1_Locked_Tables.md` packs. |
| Standards & QA Harness (`v1.3`) | **LOCKED** | `presentation_standards.yaml` v1.3 (adds `policy_brief` 10.5pt / 4-page profile), `templates/policy_brief.css` (UK Parliament / GOV.UK 10.5pt print CSS), `clean_manuscript_markdown.py`, `verify_manuscript_polish.py` (with `verify_pb_pdf_layout()` gate), dynamic `chart_generator.py` (8 web PNGs + 7 A4 print PNGs incl. `pb2_fig_course_funding_split.png`), updated `AGENTS.md`. |
| **RP-2** (v0.4.1, 39,025 words) | **LOCKED** | Passes `verify_manuscript_polish.py` (0 issues; 43/43 pytest & `v0.4.1` Rail 1/Rail 2 synced across all 5 canonical batches; 100% v1.2 compliant). |
| **PP-2** (v0.4.1, 9,562 words) + 6 Charts | **LOCKED** | Passes `verify_manuscript_polish.py` (0 issues; Single-H1 verified; all 6 PNG charts & `pp2_charts_spec.json` regenerated from `v0.4.1` locked tables). |
| **RP-1, RP-3, RP-4** (v0.4.1 Synced) | **LOCKED** | All 3 canonical batch sets synced to `DELTA_v0.4.1_Locked_Tables.md` (`Portfolio A+` `-£2.05bn` UK lead, `Portfolio B` `-£0.95bn` co-lead, `Portfolio A` `+£1.34bn` benchmark, verbatim `Table 1` & `Table 1A`, Rail 1 + Rail 2 + `S.11001` SPTSA), recompiled via `compile_manuscripts.py`, passing `verify_manuscript_polish.py` (0 issues). |
| **PB-2A, PB-2B, PB-2C** (v0.4.1 Briefs & 4-Page 10.0pt PDFs) | **LOCKED** | All 3 briefs pass `v1.3` Markdown polish (0 issues), embed all updated full-width A4 charts (incl. `pb2a_fig2` £7,500 bar & `pb2_fig_course_funding_split.png`), and render cleanly to **exact 4-page A4 portrait PDFs** via continuous flow (`templates/policy_brief.css`: `10.0pt` Arial body, `8.0–8.2pt` tables, `12mm/13mm/13.5mm/13mm` margins, printed chart labels `~7.5–9.0pt`). All 12/12 pages visually verified with zero overlaps or truncation. |
| **RP-3 v3.0, PP-3 & PB-3A..3D Pillar 3 Suite** (`feat/rp3-v0.5.0-overhaul`) | **LOCKED (DEV BRANCH)** | Complete release-hardened Pillar 3 suite: 10-decile preventative Two-Tier ICR Mortgage Protection engine (`config/rp3_mortgage_v050.yaml`, `src/delta_engine/mortgage_arrears.py`, `outputs/locked_tables/DELTA_v0.5.0_RP3_Tables.md` Tables 5–5F incl. Joint Recession stress test & exact F.4 loan stock / live-gilt D.41 carry memo), `RP-3.md` (34,193 words, 115/115 locked table parity, 0 `v1.3` issues), `PP-3.md` (14,653 words, 3-way sign conventions, Single-H1, 0 `v1.3` issues), 8 native-A4 dual-output 300-DPI PNGs + `outputs/locked_tables/charts/pp3_charts_spec.json`, release PDFs (`RP-3` & `PP-3`), plus all four 4-page 10.5pt Policy Briefs (`PB-3A`, `PB-3B`, `PB-3C`, `PB-3D` — byte-identical 324-word Shared Spine, 0 Markdown issues, 0 PDF layout issues across all 16 pages). Passing **62/62** pytest checks (44 legacy `v0.4.1` + 18 Pillar 3 `v0.5.0-dev`) with `RP-1`/`RP-2`/`PP-2`/`PB-2*`/`RP-4`/`v0.4.1` strictly isolated. |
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