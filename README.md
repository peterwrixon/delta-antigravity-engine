# Project DELTA — Open-Source UK Public Finance & Higher Education RAP (`delta-antigravity-engine` v0.5.1)

<!-- Release Links — replace placeholders once GitHub Release & Zenodo archive are published -->
**Live Launch Pad:** `[PLACEHOLDER: https://project-delta.org.uk]`  
**Zenodo Archival DOI:** `[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX)` *(placeholder — auto-minted upon GitHub release `v0.5.1`)*  
**Release:** `Release Edition v2.1` | **Model Tag:** `v0.5.1` | **Presentation Standards:** `v1.3` | **Assurance Suite:** `62/62 pytest checks passing` *(44/44 Pillar 2 Model v0.5.1 invariants + 18/18 Pillar 3 Model v0.5.0 checks)*

> **Independent Commission Notice:** Project DELTA is an independent analytical research and policy-design workstream. No UK political party, government department, statutory regulator, or external research institute has commissioned, reviewed, or endorsed these papers. All comparisons against HM Treasury, OBR, ONS, or regulatory appraisal standards—and against published party manifestos or think-tank frameworks—reflect the author's independent analysis of publicly available documents as of December 2026. All underlying code, configurations, and automated verification tests are published openly for independent audit.

---

## Welcome for HM Treasury, DfE, OBR, ONS, OfS, and IFS Analysts

`delta-antigravity-engine` is a **Single Source of Truth** Python Reproducible Analytical Pipeline (RAP) built to **UK Government Analysis Function "Duck Book"**, **HM Treasury AQuA Book (2025)**, **Consolidated Budgeting Guidance (CBG 2026–27)**, **HM Treasury `PES (2025) 09` FReM (effective 31 March 2026)**, **HM Treasury Green Book (October 2026)**, and **ONS ESA 2010 / MGDD 2022** standards.

Every figure in the Higher Education publication suite—from the 4-page Parliamentary and Treasury briefs to the 39,000-word technical paper—is generated deterministically from one unified 75,000-borrower, 14-subject Department for Education (DfE) LEO 2023–24 Monte Carlo cohort and reconciled with zero residual seam to [`outputs/locked_tables/DELTA_v0.5.1_Locked_Tables.md`](outputs/locked_tables/DELTA_v0.5.1_Locked_Tables.md) (active UK lead `portfolio_a_plus`) and [`outputs/portfolio_b/DELTA_v0.5.1_Locked_Tables.md`](outputs/portfolio_b/DELTA_v0.5.1_Locked_Tables.md) (co-lead `portfolio_b`).

---

## Higher Education Publication Suite (Release Edition v2.1, Model v0.5.1)

| Document | Audience & Focus | Canonical Markdown | Release PDF (`outputs/release_pdfs/`) |
|---|---|---|---|
| **PB-2A** (4 pages) | MPs, Peers, Select Committees & Devolved Legislators — constituency relief, personas, non-graduate fairness, and Q&A | [`policy_brief_2a_...md`](manuscripts/PB-2/policy_brief_2a_parliamentary_and_constituency_briefing.md) | [`PB-2A_Parliamentary_and_Constituency_Briefing.pdf`](outputs/release_pdfs/PB-2A_Parliamentary_and_Constituency_Briefing.pdf) |
| **PB-2B** (4 pages) | Universities, OfS 2026.63 Consultation (closes 4 Feb 2027), DfE & Unions — Choice B Net TRAC solvency, Table 3D lifetime split, guardrails, and credit portability | [`policy_brief_2b_...md`](manuscripts/PB-2/policy_brief_2b_sector_solvency_and_ofs_2026_63_consultation.md) | [`PB-2B_Sector_Solvency_and_OfS_2026_63_Consultation.pdf`](outputs/release_pdfs/PB-2B_Sector_Solvency_and_OfS_2026_63_Consultation.pdf) |
| **PB-2C** (4 pages) | HM Treasury, OBR, ONS, NAO, IFS & Resolution Foundation — `PES (2025) 09` unity, ESA 2010 two-track reform, `S.11001` SPTSA PIM consolidation, and CBG 2026–27 scorecard | [`policy_brief_2c_...md`](manuscripts/PB-2/policy_brief_2c_fiscal_rules_public_accounting_and_s_11001_capital_delivery.md) | [`PB-2C_Fiscal_Rules_Public_Accounting_and_S11001_Capital_Delivery.pdf`](outputs/release_pdfs/PB-2C_Fiscal_Rules_Public_Accounting_and_S11001_Capital_Delivery.pdf) |
| **PP-2** (~10,100 words) | Flagship Policy Paper — full Two-Pockets mechanism walkthrough, 7 publication charts, Four-Group Impact Walkthrough, personas, and OfS 2026.63 Annex | [`PP-2.md`](manuscripts/PP-2/PP-2.md) | [`PP-2_Higher_Education_Policy_Paper.pdf`](outputs/release_pdfs/PP-2_Higher_Education_Policy_Paper.pdf) |
| **RP-2** (~39,100 words) | Technical Research Paper — full microsimulation specification, 14-subject Net TRAC tables, `S.11001` engineering/encumbrance audit, legal draft parts, and risk register | [`RP-2.md`](manuscripts/RP-2/RP-2.md) | [`RP-2_Higher_Education_Research_Paper.pdf`](outputs/release_pdfs/RP-2_Higher_Education_Research_Paper.pdf) |

Companion technical papers covering the wider three-pillar Project DELTA framework are also included in `manuscripts/`: **RP-1** (Universal Credit & Subsistence Floor), **RP-3** (Mortgage Arrears ICR Liquidity), and **RP-4** (UK Tax Portfolios & Consolidated Fiscal Rules).

---

## Core Accounting & Anti-Defect Guarantees (Model v0.5.1)

1. **Zero Hard-Coded Scorecards or Plugs:** Every cell across Years 1, 5, 10, 15, 20, 25, and 50 is computed dynamically from YAML configuration (`config/`) and Python modules (`src/delta_engine/`), asserting `PSCBD + PSNI == PSNB` across all 50 years.
2. **DfE–ONS Accounting Unity (`0.00pp` Gap):** Binding prospective student loan interest to HM Treasury's floating **2.45% nominal `PES (2025) 09`** discount rate enforces FReM 2025–26 Chapter 8 Table 8.2 IFRS 9 Interpretation 4, collapsing the DfE RAB vs. ONS `D.99` wedge to **0.00 percentage points** across Layers 1–3 (`29.50%` unified Layer 3 RAB; `0.00%` surviving full-repayer RAB) with zero-PSNB balance-sheet revaluations (`ONS Section 5.4`, `ESA 2010 §6.61`). Green Book real STPR (`3.0% / 2.5%`) stays quarantined inside Economic CBA memos (`Table F3`).
3. **Zero-CPO `S.11001` Split-Spec SPTSA & Hybrid `Option T1-B + T3` Bridge:** 1,020,000 non-profit public beds (**£84.72bn / £83,059 per bed** across 800k EPC Band A new builds, 180k Band B hall retrofits, and 40k voluntary turnkey `Option T3` buys) self-amortise via student Housing Loans from £75.2bn Year 10 peak PWLB debt to **£0.0bn by Year 50** (zero LURA 2023 compulsory purchase orders; zero lifelong probate).
4. **Living-Essentials Rails 1 & 2 (`v0.5.1`):** Universal £350 Entry Starter Pack (`RDEL` + `19.86%` explicit UK Barnett = £0.192bn/yr PSCBD) paired with an optional £1,000/yr Study & Personal-Extras ICR loan (`F.4` / `D.99 RAME`; £0.00 `RDEL`, £0.00 Barnett, cleanly deduplicated against the £1,080/yr commuter transport base).
5. **Dual-Ledger Firewall & Modular Funding Transparency:** Ledger 1 credits **£0.0 billion** of unverified prevention or HMO-release offsets (Ledger 2 Temporary Accommodation savings capped `<= £2.93bn` MHCLG RO4). Standalone Higher Education (`£5.3bn` Year 5 PSCBD incl. £1.0bn UK Barnett) can be funded independently via three fast-ramping RP-4 measures totalling **£6.1bn** (permanent 8% bank surcharge, LLP Employer NICs, and 4% share-buyback levy — leaving pensions, CGT, DST, and >98% of households untouched) or inside the full three-pillar Project DELTA envelope under **Portfolio A+** (£30.7bn; `£2.1bn` Year 5 surplus) or **Portfolio B** (£29.6bn; `£0.9bn` surplus).

---

## Quick Start & Independent Audit Commands

### 1. Create Environment & Install Editable Package
```bash
python3 -m venv venv
venv/bin/pip install -e ".[dev]"
```

### 2. Run Full Automated Verification Suite (`pytest`)
```bash
# Run all 62 automated checks (44/44 Pillar 2 Model v0.5.1 invariants + 18/18 Pillar 3 Model v0.5.0 checks)
venv/bin/pytest -q
```
*(In restricted sandboxes where `~/.matplotlib` is read-only, prefix with `MPLCONFIGDIR=/tmp/mpl_cache venv/bin/pytest -q`.)*

### 3. Regenerate Locked Tables, Charts, Manuscripts & PDFs from Scratch
```bash
# 1. Regenerate locked tables & SHA-256 manifests (Active UK Lead: Portfolio A+ & Co-Lead: Portfolio B)
venv/bin/python -m delta_engine.exporter --output-dir outputs/locked_tables
venv/bin/python -m delta_engine.exporter --portfolio portfolio_b --output-dir outputs/portfolio_b

# 2. Regenerate all 300 DPI web & A4 print PNG charts + Chart.js v4 JSON spec
venv/bin/python -m delta_engine.chart_generator

# 3. Recompile manuscripts deterministically from canonical source batches & verify v1.3 polish
venv/bin/python scripts/compile_manuscripts.py
venv/bin/python scripts/verify_manuscript_polish.py \
  manuscripts/PB-2/policy_brief_2a_parliamentary_and_constituency_briefing.md \
  manuscripts/PB-2/policy_brief_2b_sector_solvency_and_ofs_2026_63_consultation.md \
  manuscripts/PB-2/policy_brief_2c_fiscal_rules_public_accounting_and_s_11001_capital_delivery.md \
  manuscripts/PP-2/PP-2.md \
  manuscripts/RP-2/RP-2.md

# 4. Rebuild all 5 Release Edition v2.1 PDFs (PB-2A, PB-2B, PB-2C, PP-2, RP-2) into outputs/release_pdfs/
venv/bin/python scripts/build_policy_brief_pdfs.py --chart-mode a4
venv/bin/python scripts/build_release_pdfs.py
```

---

## Repository Structure

```text
├── config/                     # Single-source YAML parameters (baselines, policy levers, tax packages, presentation_standards v1.3)
├── data/                       # Assumptions register (assumptions_register.csv) & T19 assurance fixtures
├── src/delta_engine/           # Core Python microsimulation, accounting, PBSA, tax, exporter, table_formatter & chart_generator
├── tests/                      # 44 automated pytest verification checks (calibration, accounting identities, parameter transmission, formatting)
├── scripts/                    # Deterministic manuscript compiler, sanitiser, polish verifier, and PDF builders
├── templates/                  # Print CSS stylesheets (UK Parliament / GOV.UK accessible typography)
├── manuscripts/                # Canonical Markdown source batches & compiled editions (PB-2, PP-2, RP-1 to RP-4)
└── outputs/                    # Locked tables (DELTA_v0.5.1_Locked_Tables.md), 300 DPI charts, Chart.js specs & release_pdfs/
```

---

## Licence & Citation

- **Dual Licence ([`LICENSE`](LICENSE)):** **MIT License** for all code, configuration, stylesheets, and scripts; **Creative Commons Attribution 4.0 International (CC BY 4.0)** for all policy briefs, research papers, charts, and locked tables.
- **Citation ([`CITATION.cff`](CITATION.cff)):** Machine-readable CFF v1.2.0 metadata ready for GitHub "Cite this repository" and Zenodo DOI archiving.
