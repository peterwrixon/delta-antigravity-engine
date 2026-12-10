# Project DELTA — Master Project State & Active Order of Play

**Last Updated:** 10 December 2026  
**Active Engine & Standards:** `delta-antigravity-engine` Model **v0.4.0** | `config/presentation_standards.yaml` **v1.2** | `venv/bin/pytest -q`: **42/42 passing**  
**Single Source of Numeric Truth:** `outputs/locked_tables/DELTA_v0.4.0_Locked_Tables.md` (active UK lead `portfolio_a_plus`) and `outputs/portfolio_b/DELTA_v0.4.0_Locked_Tables.md` (co-lead `portfolio_b`). Both files auto-prepend the full **v1.2 PROSE AND TABLE DRAFTING CONTRACT**.

---

## 1. Locked Core Architecture & Fiscal Anchors (Model v0.4.0)

* **UK Consolidated Tax Envelope (`Table 1` & `Table 1A`):**
  * **Active UK Lead — Portfolio A+ (£30.7bn mature):** Clears Year 5 Stability Rule with **-£2.26bn (-£2.3bn rounded) Post-Tax PSCBD surplus** after explicit UK RDEL Barnett; Year 10 Post-Tax PSNB **-£5.1bn**; PSNFL/GDP **+1.72% (Yr 5) to +2.08% (Yr 10)**.
  * **Co-Lead — Portfolio B (£29.6bn mature):** Clears Year 5 Stability Rule with **-£1.16bn (-£1.2bn rounded) Post-Tax PSCBD surplus**; Year 10 PSNB **-£3.9bn**; PSNFL/GDP **+1.76% to +2.28%**.
  * **England-Only Benchmark — Portfolio A (£27.5bn mature):** Shows **+£1.14bn (+£1.1bn) Year 5 PSCBD gap** once explicit UK RDEL Barnett is included; retained strictly as benchmark.
  * **OBR Oct 2026 Headroom Anchor:** **£15.0bn** Stability Rule / **£24.0bn** Investment Rule.
* **Devolved Barnett Boundaries (19.86% UK RDEL):**
  * **RP-2 (HE):** Explicit UK RDEL Barnett (+£0.98bn Yr 5; +£4.5bn 5-yr) scored inside PSCBD. Loan savings (`RAME`) and `S.11001` PWLB sit outside Barnett (**£0.00 negative clawback**; devolved PWLB opt-in + Legislative Consent Motions for summer clause).
  * **RP-3 (Mortgage Arrears ICR):** Pre-verified in `fiscal_reconciler.py`. Upfront RDEL admin (£5.0m/yr) triggers **£0.99m/yr (`neg`)** Barnett (£2.26m/yr incl. steady-state servicing, still `neg`). Annual ICR loan outlays (£0.126bn/yr: £0.097bn F.4 + £0.029bn D.99 RAME) sit strictly outside Barnett (£0.00 clawback; devolved opt-in).
* **Pillar 2 Locked Anchors (HE & SPTSA):**
  * **Layer 3 Lead (`REF-FREM-40`, Choice B Net TRAC):** Floating **2.45% nominal PES (2025) 09** lock; **£37,932** mean debt; **29.04%** unified DfE RAB & ONS D.99 (**0.00pp gap**; **0.00% surviving full-repayer RAB**); **£13,110/FTE** Net TRAC (£2.77bn Direct Uni Grants; £0.00 domestic deficit); Nursing **£4,500**, AHP **£5,500**; constant NHS LSF (£0.68bn) & DHSC tariffs (£1.75bn) isolated; **53.5% GraT / 46.5% Non-GraT** (81.9% grad-funded; **£98/adult** static Non-GraT).
  * **Zero-CPO `S.11001` Split-Spec SPTSA:** **1,020,000 beds** at **£83,059/bed (£84.72bn CapEx)** = 800k Band A New Builds (£92k) + 180k Band B Hall Retrofits (£44k) + 40k `Option T3` Turnkey Buys (£80k). Decoupled 9-yr ramp (150k active Yr 1 -> 1.02m Yr 9). 40-wk inclusive rents **£127.50/wk National / £172.50/wk London**; £3,200 FF&E; £863.78/bed sinking fund + Yrs 30–50 liquidity bridge; £1,900 Nat / £2,400 Lon OPEX (~19k FTEs); 1:18 in-house heat-pump laundry hubs; Four-Limb Summer Clause (£209.5m/yr net surplus). Peak Yr 10 PWLB debt **£75.2bn** amortises to **£0.0bn Yr 50**.
  * **Years 1–9 Transition Bridge:** **Hybrid `Option T1-B` + `Option T3`** (sunsetted ex-post Plan 5 principal credit capped at VOA Student-BRMA 30th-pct £170 Nat / £265 Lon; £5.19bn 9-yr D.99 PSNI England lead; £0.130bn RDEL admin; 0%–5% landlord capture).
* **Hard Red Lines (Series-Wide):** Zero Lifelong Probate; Zero LURA 2023 CPOs; Dual-Ledger Firewall (**£0.0bn** unverified prevention/HMO credits in Ledger 1; Ledger 2 High TA capped <= **£2.93bn** MHCLG RO4); Zero political-party attribution tables (neutral 6-Lens Scrutiny Matrix only); Zero inline monospace backticks or `"shelter"` in Policy Papers.

---

## 2. Deliverable & Pipeline Status Matrix

| Workstream / Deliverable | Status | Notes / Immediate Action |
|---|---|---|
| Engine v0.4.0 & Locked Tables | **LOCKED** | `42/42` pytest passing; `v1.2` Drafting Contract auto-stamped in both locked Markdown packs. |
| Standards & QA Harness (`v1.2`) | **LOCKED** | `presentation_standards.yaml` v1.2, `clean_manuscript_markdown.py` (wired into `compile_manuscripts.py`), expanded `verify_manuscript_polish.py`, `chart_generator.py`, updated `AGENTS.md`. |
| **RP-2** (v0.4.0, 38,499 words) | **DONE** | Passes `verify_manuscript_polish.py` (0 issues). Update `37 of 37` -> final pytest count in provenance line during Step 1. |
| **PP-2** (v0.4.0, 9,179 words) + 6 Charts | **99% DONE** | Passes `verify_manuscript_polish.py` (0 issues). Needs 1 tiny 2-min patch (Step 1 below) before tagging `v0.4.0-rp2-pp2`. |
| **RP-1, RP-3, RP-4** | **PENDING SYNC** | Still on `v0.3.2` consolidated `Table 1` (`portfolio_a`). Need `v0.4.0` `Table 1` & `Table 1A` (`Portfolio A+`/`B` + Barnett) sync (Step 2). |
| **PB-2A, PB-2B, PB-2C** (2–3p Briefs) | **QUEUED** | 3 functional briefs (Parliamentary, Sector/`OfS 2026.63`, Fiscal/Capital) with identical Page 1 Shared Spine (Step 3). |
| **PP-3 + PB-3**, **PP-1 + PB-1**, **PP-4 + PB-4** | **QUEUED** | Follow proven 2-batch causal PP template (Mechanism-First + 4-Group Walkthrough + 4 Flagship Personas + dual-output Chart.js/300 DPI PNG charts) (Steps 5–7). |

---

## 3. Active Order of Play (Execute Strictly in Sequence)

### Step 1: Final 2-Minute `PP-2` Chart & Heading Micro-Patch -> Git Tag `v0.4.0-rp2-pp2`
1. `chart_generator.py` & `pp2_charts_spec.json`: Restore missing **Social Sciences and Psychology** bar (£11,660 exact; `£11,700 (100% fee, £0 grant)`) in **Figure 3** so all 12 bars cover all 14 subject groups (+ add pytest assertion).
2. `chart_generator.py`: In **Figure 0**, add `/wk` to `£127.50/wk Nat / £172.50/wk Lon`, align `£7,200` -> `£7,300` (exact £7,258) and `£2.4 billion` -> `£2.5 billion` (exact £2.45bn); in **Figure 4**, nudge Decile 1 arrow up to the `92%` bar shoulder. Regenerate PNGs.
3. `PP-2` Batch 2 & `verify_manuscript_polish.py`: Demote Batch 2 headings (`#` -> `##`) so `PP-2.md` has strictly one H1 title; add single-H1 guard to `verify_manuscript_polish.py`; align `£7,300` / `£2.5 billion` in `PP-2` prose; update `37 of 37` provenance lines in `RP-2` & `PP-2` to final passing `pytest` count. Recompile, verify, commit, and tag `v0.4.0-rp2-pp2`.

### Step 2: Sync Consolidated `Table 1` & `Table 1A` Across `RP-1`, `RP-3`, and `RP-4`
1. Run read-only audit of `RP-1.md`, `RP-3.md`, and `RP-4.md` flagging every reference to `portfolio_a` as active lead, stale `v0.3.2` PBSA figures (£81.8k/£83.4bn/£71.2bn), or missing UK RDEL Barnett.
2. Sync `RP-1` and `RP-3` (including `RP-3`'s pre-verified Barnett note: `neg` on RDEL admin, £0.00 clawback on ICR RAME) cleanly to `DELTA_v0.4.0_Locked_Tables.md`.
3. Update `RP-4` fiscal-envelope narrative and tables so `Portfolio A+` (lead), `Portfolio B` (co-lead), and `Portfolio A` (England-only benchmark) reconcile end-to-end. Run `verify_manuscript_polish.py` across all four RPs.

### Step 3: Draft & Render Pillar 2 Functional Policy Briefs (`PB-2A`, `PB-2B`, `PB-2C`)
* **No party-specific briefs.** Build exactly 3 functional 2–3 page briefs (zero inline monospace; WeasyPrint-ready) sharing an identical **Page 1 Shared Spine** (same 4-bullet whole-package summary, honest trade-offs, Independent Commission Notice, and transparency routing line) and reusing `PP-2` charts:
  * **PB-2A (Parliamentary & Constituency):** MPs, Peers, SpAds, Devolved legislators, journalists (`Fig 0`, `Fig 4`, 4 Personas, £4,500 parental relief, rents/laundry, T1-B, Non-GraT £98/adult + FE Levy, positive Barnett).
  * **PB-2B (Sector & `OfS 2026.63` Consultation — PRIORITY FOR DEADLINE):** OfS portal, DfE, VCs, UUK, Russell Group, RCN/NHS, UCU, NUS (`Fig 3`, Table 2, Dec 2026 OfS/NAO crisis, £13,110 Net TRAC, Nursing £4,500 / AHP £5,500, 5 Guardrails + Credit Portability, Jan 2027 LLE modular pricing, 180k hall transfers, 1-page `OfS 2026.63` response map).
  * **PB-2C (Fiscal, Accounting & Capital Delivery):** HMT, OBR, ONS, NAO, IFS, Resolution Foundation, MHCLG, GLA (`Fig 1`, `Fig 5`, floating 2.45% PES / ONS Sec 5.4, Split-Spec £84.72bn / 4.4x Zero-CPO / encumbrance audit, why T1-B beats T2, `S.11001` `P.51c` + 40 bps NLF + summer clause, Table 4 CBG 2026–27 & £0.0bn L1 firewall).
* Serve students, parents, and general public via interactive tabbed website callouts ("The Fix") rather than a 4th simplified PDF.
* Tag `v0.4.0-pillar2-complete`.

### Step 4: Communications & Calendar Gates (Live December 2026 – April 2027)
* **Wave 0 (10–18 Dec 2026):** Quiet technical pre-check with 5–10 high-trust readers (HEPI, Wonkhe, IFS HE team, House of Commons Library); pitch Jan Wonkhe/HEPI piece. No pre-Christmas Westminster blasts.
* **Wave 1 (6–30 Jan 2027):** Ride **1 Jan 2027 LLE launch**; submit formal `OfS 2026.63` consultation response (`PB-2B` + `PP-2` Annex) by 25–30 Jan ahead of **4 Feb 2027 hard deadline**; share with UUK, RCN, UCU, NUS, HE press.
* **Wave 2 (Feb 2027):** Targeted 4-line emails with `PB-2A` / `PB-2C` PDFs to Select Committee Clerks (Education, Treasury, PAC on 9 Dec NAO report, Housing), 25–35 MPs in at-risk provider / high-HMO seats, and cross-spectrum think tanks.
* **Wave 3 (Mar–Apr 2027):** Integrate full 4-pillar suite ahead of Spring Forecast and **24 Mar 2027 Future Homes Standard**.

### Steps 5 to 7: Remaining Policy Papers & Briefs
* **Step 5:** Draft `PP-3` (2 batches, causal Mechanism-First + 4-Group Walkthrough + 4 Flagship Personas + Chart.js/PNG charts) & `PB-3`.
* **Step 6:** Draft `PP-1` & `PB-1`.
* **Step 7:** Draft `PP-4` & `PB-4`.