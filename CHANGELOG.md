# Changelog

All notable changes to the `delta-antigravity-engine` microsimulation pipeline and accompanying Project DELTA Document Suite releases are recorded in this file.

## [0.6.0] — 2026-12-26

Upgrades RP-1 Component 1, RP-4 revenue portfolios, and RP-1 work-allowance architecture, and adds Locked Table 2C (monthly cash vs. total package entitlement comparison). Pillar 2 and Pillar 3 standalone parameters, the `£87.65bn` DWP zero-residual bridge, the `£18.65bn` specialist tier, the hard Track B sunset at Year 4+, and the Dual-Ledger Firewall (`£0.0bn` Ledger 2 credit in Ledger 1) remain 100% preserved.

- **Lifecycle Child Consumables Schedule (RP-1 Component 1):** Replaced the legacy `v0.5.2` modified OECD child weights (`0.3` / `0.5`) outright as the sole lead baseline for Component 1 children (`5,350,000` paid-UC dependent children across `365/7 = 52.142857` weeks/yr): Ages 0–2 (`14.4%`, `770,400`) at `£36.00/wk` (`£1.446bn/yr`); Ages 3–10 (`45.6%`, `2,439,600`) at `£27.00/wk` (`£3.435bn/yr`); Ages 11–18 (`40.0%`, `2,140,000`) at `£39.00/wk` (`£4.352bn/yr`). Child subtotal = `£9.233bn/yr`; adult subtotal (unchanged `0.5` second-adult weight) = `£22.680bn/yr`; Component 1 lead total = `£31.913bn/yr` (`+£3.28bn` vs. `v0.5.2`'s `£28.63bn`). Modified OECD scaling (`oecd_eh`) in Component 2 utilities remains untouched. High-Basket (`+10%`) scales adults and child bands uniformly (`£35.10bn`). Mechanical VAT memo now applies the statutory Component 1 child VAT mix (`0%` food/formula/nappies/menstrual products; `20%` cleaning and non-exempt toiletries). *(Historical provenance note: `v0.5.2` used modified OECD `0.3` / `0.5` child weights in Component 1.)*
- **IHT Lifetime Gifting and Surplus-Income Loophole Closure (RP-4):** Added `TAX-IHT-LIFETIME-GIFTING` (`£2.30bn/yr` mature net yield, `£0.00bn` Year 1 cash with Day-1 anti-forestalling, preserving 100% of primary-home RNRB, APR, and BPR) and deducted `£2.30bn/yr` cleanly from the quarantined Optional IHT Reform Reserve (`TAX-IHT-REFORM`: `£5.00bn` → `£2.70bn` remaining reserve; zero double-counting). Rebalanced `Portfolio A+` (`£30.7bn` → `£33.0bn`) and `Portfolio B` (`£29.6bn` → `£32.7bn`, adding `£2.30bn` gifting loophole closure and calibrating `TAX-CGT-GRADUATED-PB` by `+£0.80bn` to `£7.60bn`), keeping both strictly Stability-Rule compliant (`Year 5 Post-Tax PSCBD < 0.0`). `Portfolio A` (`£27.5bn`) remains unchanged as the England-only benchmark.
- **Two-Tier Work Allowance (`£450 Standard / £710 Non-Housing`):** Encoded `£450/mo` (`£5,400/yr`) Standard Work Allowance (working households with housing costs and childless/non-disabled working claimants) and `£710/mo` (`£8,520/yr`) Protected Higher Work Allowance (working families with children and LCW/LCWRA without a housing element; `£0.0bn` Ledger 1 impact vs. 2026/27 Regulation 22).
- **Locked Table 2C & Unique Portfolio Filenames:** Added deterministic `Table 2C (Part A)` (11 out-of-work archetypes including Benefit-Capped 3-child family) and `Table 2C (Part B)` (4 in-work archetypes under 2026/27 PAYE and 55% sequential taper), renamed active locked tables to unique short filenames (`DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md` and `DELTA_v0.6.0_PortfolioB_Locked_Tables.md`), added `"communities": [{"identifier": "project-delta"}]` to `.zenodo.json`, and expanded the `pytest` suite with `tests/test_v060_upgrade.py`.

## [0.5.2] — 2026-12-25

Patch release aligning engine metadata, locked table exports, branding, and all 32 publication PDFs under Option A versioning (`Document Suite v1.0 — First Public Release, December 2026`; `Engine: Model v0.5.2`), with **zero changes to underlying economic parameters, microsimulation equations, or locked numerical outputs**.

- **Locked Tables Alignment:** Renamed `DELTA_v0.5.1_Locked_Tables.md` to `DELTA_v0.5.2_Locked_Tables.md` in both `outputs/locked_tables/` (`portfolio_a_plus`) and `outputs/portfolio_b/` (`portfolio_b`), preserving Git history and verifying 1:1 numerical parity against `v0.5.1` (0 CSV bytes changed; 0 numeric cells changed). Removed the stray unreferenced duplicate `DELTA_v0.5.1_Locked_Tables_portfoliob copy.md`.
- **Clickable Branding & Running Footers:** Rebuilt all 32 release PDFs with minimal running headers (`Project DELTA | [DOC-CODE]`), active clickable `https://deltapolicy.org.uk` links in every page footer (`Project DELTA v1.0 • deltapolicy.org.uk • Model v0.5.2`), and Page-1 metadata bars displaying `Document Suite v1.0 — December 2026`, `Engine: Model v0.5.2`, `https://deltapolicy.org.uk`, and `contact@deltapolicy.org.uk`.
- **Contact & Citation Metadata:** Updated `CITATION.cff`, `.zenodo.json`, `pyproject.toml`, `README.md`, and `PROJECT_STATE.md` to `0.5.2` with canonical URL `https://deltapolicy.org.uk` and contact email `contact@deltapolicy.org.uk`.
- **Blind-Challenge Editorial Sweep:** Incorporated full-suite editorial cleanup removing speculative institutional attribution while keeping all published statistical citations and economic arguments intact.
- **Provenance & Verification:** All 62/62 `pytest` invariants and all `v1.3` manuscript polish gates pass cleanly with `DELTA_v0.5.2_Locked_Tables.md`.

## [0.5.1] — 2026-12-15

- Harmonised Pillar 1 (`RP-1`, `PP-1`, `PB-1A`–`PB-1D`, `EX-1-1`–`EX-1-5`), Pillar 2 (`RP-2`, `PP-2`, `PB-2A`–`PB-2D`, `EX-2-1`–`EX-2-4`, `MN-2`), and Pillar 4 (`RP-4`, `PB-4A`, `PB-4B`, `EX-4-1`) under `DELTA_v0.5.1_Locked_Tables.md` and `presentation_standards.yaml` `v1.3`.
- Completed paragraph numbering (`outputs/paragraph_index.json`) and full 32-document release PDF staging.

## [0.5.0] — 2026-12-11

- Introduced the 10-decile Preventative Two-Tier Mortgage Protection engine (`config/rp3_mortgage_v050.yaml`, `src/delta_engine/mortgage_arrears.py`, `DELTA_v0.5.0_RP3_Tables.md` Tables 5–5F), including Option 2B 18-month full C&I bridge, Joint Recession stress test, and Transitional Legacy Arrears Cure Window.
- Added Pillar 3 suite (`RP-3`, `PP-3`, `PB-3A`–`PB-3D`) and 18 Pillar 3 `pytest` invariants (62/62 repo-wide).

## [0.4.1] — 2026-12-10

- Added Pillar 2 Living-Essentials Rails 1 and 2 (`£350` Entry Starter Pack and optional `£1,000/yr` Study & Personal Essentials ICR Loan with Option A commuter transport deduplication) and Table 3D 14-subject lifetime funding decomposition.

## [0.4.0] — 2026-12-09

- Locked Zero-CPO `S.11001` Split-Spec SPTSA (`1,020,000` beds, `£84.72bn`), floating `2.45%` nominal `PES (2025) 09` student-loan interest alignment (`0.00pp` DfE–ONS gap), and consolidated `Portfolio A+` / `Portfolio B` tax envelopes.
