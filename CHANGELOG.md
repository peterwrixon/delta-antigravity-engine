# Changelog

All notable changes to the `delta-antigravity-engine` microsimulation pipeline and accompanying Project DELTA Document Suite releases are recorded in this file.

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
