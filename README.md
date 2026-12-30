# Project DELTA — Open-Source UK Public Finance & Multi-Pillar Policy RAP (`delta-antigravity-engine` v0.6.0)

**Website:** [https://deltapolicy.org.uk](https://deltapolicy.org.uk) | **Contact:** `contact@deltapolicy.org.uk` | **Zenodo Archival DOI:** [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25107772.svg)](https://doi.org/10.5281/zenodo.25107772)  
**Document Suite:** `v1.1` *(Public Release v1.1, December 2026)* | **Engine Tag:** `Model v0.6.0` | **Presentation Standards:** [`v1.3`](config/presentation_standards.yaml) | **Assurance Suite:** `79/79 pytest checks passing` *(51/51 consolidated Model v0.6.0 invariants + 18/18 Pillar 3 Model v0.5.0 checks + 4/4 Ready-Reckoner checks + 6/6 Plan 2 Threshold Freeze checks)*

> **Independent Commission Notice:** Project DELTA is an independent analytical research and policy-design workstream. No UK political party, government department, statutory regulator, or external research institute has commissioned, reviewed, or endorsed these papers. All comparisons against HM Treasury, OBR, ONS, or regulatory appraisal standards—and against published party manifestos or think-tank frameworks—reflect the author's independent analysis of publicly available documents as of December 2026. All underlying code, configurations, and automated verification tests are published openly for independent audit.

---

## Welcome for HM Treasury, DWP, DfE, MHCLG, OBR, ONS, OfS, FCA/PRA, and IFS Analysts

`delta-antigravity-engine` is an open-source **central reference** Python Reproducible Analytical Pipeline (RAP) evaluating comparative **worked design alternatives** across UK welfare, higher education, mortgage protection, and public finance. It **aims to align with** the **UK Government Analysis Function "Duck Book"**, **HM Treasury AQuA Book (2025)**, **Consolidated Budgeting Guidance (CBG 2026–27)**, **HM Treasury `PES (2025) 09` FReM (effective 31 March 2026)**, **HM Treasury Green Book (October 2026)**, **Basel 3.1 / PRA PS9/24**, and **ONS ESA 2010 / MGDD 2022** analytical frameworks.

Every scorecard across all four Project DELTA pillars reconciles deterministically from single-source YAML parameters (`config/`) and Python simulation modules (`src/delta_engine/`) directly to three locked Markdown output packs:

- **Active UK Lead (`portfolio_a_plus`, £33.0bn mature):** [`outputs/locked_tables/DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md`](outputs/locked_tables/DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md)
- **Co-Lead (`portfolio_b`, £32.7bn mature):** [`outputs/portfolio_b/DELTA_v0.6.0_PortfolioB_Locked_Tables.md`](outputs/portfolio_b/DELTA_v0.6.0_PortfolioB_Locked_Tables.md)
- **Pillar 3 Option 2B Scorecard (`Tables 5–5F`):** [`outputs/locked_tables/DELTA_v0.5.0_RP3_Tables.md`](outputs/locked_tables/DELTA_v0.5.0_RP3_Tables.md)

---

## Four-Pillar Publication Suite (32 Release PDFs in `outputs/release_pdfs/`)

### Pillar 1 — Universal Credit & Essential Living Standards (`11` Release PDFs)

| Document | Audience and Focus | Canonical Markdown | Release PDF |
|---|---|---|---|
| **RP-1** | Technical Research Paper — zero-residual `£87.65bn` DWP perimeter reconciliation, Components 1–7, `19°C` dwelling physics, Green Book OB, and Dual-Ledger firewall | [`RP-1.md`](manuscripts/RP-1/RP-1.md) | [`RP-1_Universal_Credit_Subsistence_Floor_Research_Paper.pdf`](outputs/release_pdfs/RP-1_Universal_Credit_Subsistence_Floor_Research_Paper.pdf) |
| **PP-1** | Core Policy Paper (23 pages) — Essential Living Standards floor, Explicit Stopping Point, Four-Group Impact Walkthrough, personas, and 6 native charts | [`PP-1.md`](manuscripts/PP-1/PP-1.md) | [`PP-1_Universal_Credit_Subsistence_Floor_Policy_Paper.pdf`](outputs/release_pdfs/PP-1_Universal_Credit_Subsistence_Floor_Policy_Paper.pdf) |
| **PB-1A** | Parliamentary, Constituency and Local Government Brief (4 pages) | [`PB-1A`](manuscripts/PB-1/pb_1a_parliamentary_constituency_and_local_government_briefing.md) | [`PB-1A_Parliamentary_Constituency_and_Local_Government_Briefing.pdf`](outputs/release_pdfs/PB-1A_Parliamentary_Constituency_and_Local_Government_Briefing.pdf) |
| **PB-1B** | Delivery, Local Government and Third Sector Brief (4 pages) | [`PB-1B`](manuscripts/PB-1/pb_1b_delivery_local_government_and_third_sector_briefing.md) | [`PB-1B_Delivery_Local_Government_and_Third_Sector_Briefing.pdf`](outputs/release_pdfs/PB-1B_Delivery_Local_Government_and_Third_Sector_Briefing.pdf) |
| **PB-1C** | HM Treasury, OBR and Fiscal Governance Brief (4 pages) | [`PB-1C`](manuscripts/PB-1/pb_1c_hm_treasury_obr_and_fiscal_governance_briefing.md) | [`PB-1C_HMT_OBR_and_Fiscal_Governance_Briefing.pdf`](outputs/release_pdfs/PB-1C_HMT_OBR_and_Fiscal_Governance_Briefing.pdf) |
| **PB-1D** | Public, Working Family and Household Overview Brief (4 pages) | [`PB-1D`](manuscripts/PB-1/pb_1d_public_working_family_and_household_overview.md) | [`PB-1D_Public_Working_Family_and_Household_Overview.pdf`](outputs/release_pdfs/PB-1D_Public_Working_Family_and_Household_Overview.pdf) |
| **EX-1-1** | Visual Explainer (3 pages) — The Physical Floor and Strict Delivery Neutrality | [`EX-1-1`](manuscripts/EX-1/project_delta_visual_explainer_ex_1_1.md) | [`EX-1-1_The_Physical_Floor_and_Delivery_Neutrality.pdf`](outputs/release_pdfs/EX-1-1_The_Physical_Floor_and_Delivery_Neutrality.pdf) |
| **EX-1-2** | Visual Explainer (3 pages) — `19°C` Warm Homes, Meter Matching and Fair Landlords | [`EX-1-2`](manuscripts/EX-1/project_delta_visual_explainer_ex_1_2.md) | [`EX-1-2_19C_Warm_Homes_Meter_Matching_and_Fair_Landlords.pdf`](outputs/release_pdfs/EX-1-2_19C_Warm_Homes_Meter_Matching_and_Fair_Landlords.pdf) |
| **EX-1-3** | Visual Explainer (3 pages) — 48-Hour Entry, Smooth Pay and Ending the Debt Trap | [`EX-1-3`](manuscripts/EX-1/project_delta_visual_explainer_ex_1_3.md) | [`EX-1-3_48_Hour_Entry_Smooth_Pay_and_Ending_the_Debt_Trap.pdf`](outputs/release_pdfs/EX-1-3_48_Hour_Entry_Smooth_Pay_and_Ending_the_Debt_Trap.pdf) |
| **EX-1-4** | Visual Explainer (3 pages) — 48-Hour Right-to-Repair and Circular Appliances | [`EX-1-4`](manuscripts/EX-1/project_delta_visual_explainer_ex_1_4.md) | [`EX-1-4_48_Hour_Right_to_Repair_and_Circular_Appliances.pdf`](outputs/release_pdfs/EX-1-4_48_Hour_Right_to_Repair_and_Circular_Appliances.pdf) |
| **EX-1-5** | Visual Explainer (3 pages) — Cognitive Headspace, Voluntary Library Hubs and Reclaimed Time | [`EX-1-5`](manuscripts/EX-1/project_delta_visual_explainer_ex_1_5.md) | [`EX-1-5_Cognitive_Headspace_Voluntary_Library_Hubs_and_Reclaimed_Time.pdf`](outputs/release_pdfs/EX-1-5_Cognitive_Headspace_Voluntary_Library_Hubs_and_Reclaimed_Time.pdf) |

### Pillar 2 — Higher Education, Student Living & Public Trust Housing (`11` Release PDFs)

| Document | Audience and Focus | Canonical Markdown | Release PDF |
|---|---|---|---|
| **RP-2** | Technical Research Paper — 75,000-borrower 14-subject DfE LEO cohort, Net TRAC tables, `S.11001` SPTSA engineering/encumbrance audit, legal draft parts | [`RP-2.md`](manuscripts/RP-2/RP-2.md) | [`RP-2_Higher_Education_Research_Paper.pdf`](outputs/release_pdfs/RP-2_Higher_Education_Research_Paper.pdf) |
| **PP-2** | Core Policy Paper — Two-Pockets HE settlement, Living-Essentials Rails 1 and 2, `OfS 2026.63` Annex, and 7 publication charts | [`PP-2.md`](manuscripts/PP-2/PP-2.md) | [`PP-2_Higher_Education_Policy_Paper.pdf`](outputs/release_pdfs/PP-2_Higher_Education_Policy_Paper.pdf) |
| **PB-2A** | Parliamentary and Constituency Briefing (4 pages) — local relief, non-graduate fairness, and personas | [`PB-2A`](manuscripts/PB-2/policy_brief_2a_parliamentary_and_constituency_briefing.md) | [`PB-2A_Parliamentary_and_Constituency_Briefing.pdf`](outputs/release_pdfs/PB-2A_Parliamentary_and_Constituency_Briefing.pdf) |
| **PB-2B** | Universities and `OfS 2026.63` Consultation Brief (4 pages) — Choice B Net TRAC solvency, Table 3D lifetime split, credit portability | [`PB-2B`](manuscripts/PB-2/policy_brief_2b_sector_solvency_and_ofs_2026_63_consultation.md) | [`PB-2B_Sector_Solvency_and_OfS_2026_63_Consultation.pdf`](outputs/release_pdfs/PB-2B_Sector_Solvency_and_OfS_2026_63_Consultation.pdf) |
| **PB-2C** | HM Treasury, OBR and ONS Technical Brief (4 pages) — `PES (2025) 09` unity, ESA 2010 two-track reform, `S.11001` PIM consolidation | [`PB-2C`](manuscripts/PB-2/policy_brief_2c_fiscal_rules_public_accounting_and_s_11001_capital_delivery.md) | [`PB-2C_Fiscal_Rules_Public_Accounting_and_S11001_Capital_Delivery.pdf`](outputs/release_pdfs/PB-2C_Fiscal_Rules_Public_Accounting_and_S11001_Capital_Delivery.pdf) |
| **PB-2D** | Public, Student and Family Overview Brief (4 pages) — plain-English guide for applicants, parents, and graduates | [`PB-2D`](manuscripts/PB-2/policy_brief_2d_public_student_and_family_overview.md) | [`PB-2D_Public_Student_and_Family_Overview.pdf`](outputs/release_pdfs/PB-2D_Public_Student_and_Family_Overview.pdf) |
| **EX-2-1** | Visual Explainer (3 pages) — Why Public Trust Student Housing? | [`EX-2-1`](manuscripts/EX-2/EX-2-1%20why_public_trust_student_housing_two_page_explainer.md) | [`EX-2-1_Why_Public_Trust_Student_Housing_Explainer.pdf`](outputs/release_pdfs/EX-2-1_Why_Public_Trust_Student_Housing_Explainer.pdf) |
| **EX-2-2** | Visual Explainer (3 pages) — Why Maintenance Grants Beat Living-Cost Loans | [`EX-2-2`](manuscripts/EX-2/EX-2-2%20why_maintenance_grants_beat_living_cost_loans_two_page_explainer.md) | [`EX-2-2_Why_Maintenance_Grants_Beat_Living_Cost_Loans_Explainer.pdf`](outputs/release_pdfs/EX-2-2_Why_Maintenance_Grants_Beat_Living_Cost_Loans_Explainer.pdf) |
| **EX-2-3** | Visual Explainer (3 pages) — Why Tuition Fees Should Track True Teaching Costs | [`EX-2-3`](manuscripts/EX-2/EX-2-3%20why_tuition_fees_should_track_true_teaching_costs_two_page_explainer.md) | [`EX-2-3_Why_Tuition_Fees_Should_Track_True_Teaching_Costs_Explainer.pdf`](outputs/release_pdfs/EX-2-3_Why_Tuition_Fees_Should_Track_True_Teaching_Costs_Explainer.pdf) |
| **EX-2-4** | Visual Explainer (3 pages) — Why Student Loan Interest Should Track HM Treasury's PES Rate | [`EX-2-4`](manuscripts/EX-2/EX-2-4%20why_student_loan_interest_should_track_hm_treasury_s_pes_rate_two_page_explainer.md) | [`EX-2-4_Why_Student_Loan_Interest_Should_Track_PES_Rate_Explainer.pdf`](outputs/release_pdfs/EX-2-4_Why_Student_Loan_Interest_Should_Track_PES_Rate_Explainer.pdf) |
| **MN-2** | Open Methodological Note (2 pages) — ESA 2010 / MGDD partitioned student loan classification peer-review note | [`MN-2`](manuscripts/MN-2/MN-2_Open_Methodological_Note_ESA2010_Student_Loans.md) | [`MN-2_Open_Methodological_Note_ESA2010_Student_Loans.pdf`](outputs/release_pdfs/MN-2_Open_Methodological_Note_ESA2010_Student_Loans.pdf) |

### Pillar 3 — Preventative Two-Tier Mortgage Protection (`6` Release PDFs)

| Document | Audience and Focus | Canonical Markdown | Release PDF |
|---|---|---|---|
| **RP-3** | Technical Research Paper — 10-decile Monte Carlo (`N=40,000`), Option 2B full 18-month C&I bridge, Basel 3.1/PRA PS9/24 risk weights, Joint Recession stress test, Transitional Legacy Arrears Window | [`RP-3.md`](manuscripts/RP-3/RP-3.md) | [`RP-3_Mortgage_Protection_Research_Paper.pdf`](outputs/release_pdfs/RP-3_Mortgage_Protection_Research_Paper.pdf) |
| **PP-3** | Core Policy Paper — plain-English architecture, 3-way sign discipline (`PSNB`/`PSNFL`/`PSND`), 8 publication charts, statutory cure vs. bank forbearance | [`PP-3.md`](manuscripts/PP-3/PP-3.md) | [`PP-3_Mortgage_Protection_Policy_Paper.pdf`](outputs/release_pdfs/PP-3_Mortgage_Protection_Policy_Paper.pdf) |
| **PB-3A** | Parliamentary, Constituency and Local Government Brief (4 pages) | [`PB-3A`](manuscripts/PB-3/policy_brief_3a_parliamentary_constituency_and_local_government_briefing.md) | [`PB-3A_Parliamentary_Constituency_and_Local_Government_Briefing.pdf`](outputs/release_pdfs/PB-3A_Parliamentary_Constituency_and_Local_Government_Briefing.pdf) |
| **PB-3B** | Prudential Lending and Regulatory Clearance Brief (4 pages) | [`PB-3B`](manuscripts/PB-3/policy_brief_3b_prudential_lending_and_regulatory_clearance_briefing.md) | [`PB-3B_Prudential_Lending_and_Regulatory_Clearance_Briefing.pdf`](outputs/release_pdfs/PB-3B_Prudential_Lending_and_Regulatory_Clearance_Briefing.pdf) |
| **PB-3C** | HM Treasury, OBR and ONS Fiscal and Green Book Brief (4 pages) | [`PB-3C`](manuscripts/PB-3/policy_brief_3c_hm_treasury_obr_and_ons_fiscal_actuarial_and_budgeting_briefing.md) | [`PB-3C_Fiscal_Rules_Public_Accounting_and_Green_Book_Delivery.pdf`](outputs/release_pdfs/PB-3C_Fiscal_Rules_Public_Accounting_and_Green_Book_Delivery.pdf) |
| **PB-3D** | Homeowner Plain-English Safety Net Brief (4 pages) | [`PB-3D`](manuscripts/PB-3/policy_brief_3d_a_better_mortgage_safety_net.md) | [`PB-3D_A_Better_Mortgage_Safety_Net_Homeowner_Brief.pdf`](outputs/release_pdfs/PB-3D_A_Better_Mortgage_Safety_Net_Homeowner_Brief.pdf) |

### Pillar 4 — Unified UK Fiscal Envelope & Tax Portfolios (`4` Release PDFs)

| Document | Audience and Focus | Canonical Markdown | Release PDF |
|---|---|---|---|
| **RP-4** | Capstone Fiscal Envelope Research Paper — 50-year consolidated OBR/CBG scorecards (`Portfolio A+`, `Portfolio B`, `Portfolio A`), Barnett symmetry, Two-Track borrowing, and stress tests | [`RP-4.md`](manuscripts/RP-4/RP-4.md) | [`RP-4_Unified_Fiscal_Envelope_Research_Paper.pdf`](outputs/release_pdfs/RP-4_Unified_Fiscal_Envelope_Research_Paper.pdf) |
| **PB-4A** | Parliamentary and Political Economy Brief (4 pages) — who pays, modular HE vs. full three-pillar trade-offs | [`PB-4A`](manuscripts/PB-4/pb_4a_parliamentary_and_political_economy_brief.md) | [`PB-4A_Parliamentary_and_Political_Economy_Brief.pdf`](outputs/release_pdfs/PB-4A_Parliamentary_and_Political_Economy_Brief.pdf) |
| **PB-4B** | HMT, OBR, HMRC and DMO Technical Brief (4 pages) — gilt issuance share, anti-forestalling ramps, and tax-gap realism | [`PB-4B`](manuscripts/PB-4/pb_4b_hmt_obr_hmrc_and_dmo_technical_brief.md) | [`PB-4B_HMT_OBR_HMRC_and_DMO_Technical_Brief.pdf`](outputs/release_pdfs/PB-4B_HMT_OBR_HMRC_and_DMO_Technical_Brief.pdf) |
| **EX-4-1** | Visual Explainer (3 pages) — Who Pays and How the Books Balance | [`EX-4-1`](manuscripts/EX-4/ex_4_1_who_pays_and_how_the_books_balance_explainer.md) | [`EX-4-1_Who_Pays_and_How_the_Books_Balance_Explainer.pdf`](outputs/release_pdfs/EX-4-1_Who_Pays_and_How_the_Books_Balance_Explainer.pdf) |

---

## Core Accounting & Anti-Defect Checks (Model v0.6.0)

1. **Zero Hard-Coded Scorecards or Plugs:** Every cell across Years 1, 5, 10, 15, 20, 25, and 50 is computed dynamically from YAML configuration (`config/`) and Python modules (`src/delta_engine/`), asserting `PSCBD + PSNI == PSNB` across all 50 years.
2. **Pillar 1 — Physical Adequacy Floor (`£87.65bn` Zero-Residual DWP Reconciliation):** Replaces `£42.80bn` of ordinary UC allowances with `£62.7bn` in gross modular essentials (`£60.00/wk` single adult + **Lifecycle Child Consumables Schedule** across 5.35m children totalling `£31.9bn` Comp 1, `19°C` UPRN-matched utilities with automated Band D–G landlord penalty, hybrid circular clothing, RUC21 transport + deduplicated 5–18 passes), encodes the **Two-Tier Work Allowance** (`£450/mo` Standard / `£710/mo` Protected Higher Non-Housing), carries `£26.20bn` housing symmetrically inside Component 5 (`+£3.3bn` net), keeps `£18.65bn` of disability/carer/childcare/transitional protections 100% untouched, replaces 5-week advances via `T+48h` onboarding, funds 48h Right-to-Repair, and shifts Jobcentres to sanction-free Voluntary Employment Hubs (`+£26.4bn/yr` steady-state net day-to-day investment; `+£0.4bn/yr` Years 1–4 capital).
3. **Pillar 2 — DfE–ONS Accounting Unity (`0.00pp` Gap) & Zero-CPO `S.11001` SPTSA:** Binding prospective student loan interest to HM Treasury's floating **2.45% nominal `PES (2025) 09`** rate collapses the DfE RAB vs. ONS `D.99` wedge to **0.00 percentage points** (`29.50%` unified Layer 3 RAB; `0.00%` surviving full-repayer RAB). Alongside Living-Essentials Rails 1 and 2 (`£350` Entry Starter Pack + optional `£1,000/yr` Study/Personal-Extras ICR loan cleanly deduplicated from the `£1,080/yr` commuter transport base), **1,020,000 non-profit SPTSA beds** (`£84.72bn` / `£83,059` per bed) self-amortise from `£75.2bn` Year 10 peak PWLB debt to **£0.0bn by Year 50** with zero compulsory purchase orders and zero lifelong probate.
4. **Pillar 3 — Preventative Two-Tier Mortgage Bridge (`Option 2B`):** Modelled across a stratified 10-decile Monte Carlo simulation (`N = 40,000`, CRN seed `20261211`, `8.70m` UK mortgaged households): an 18-month full C&I bridge (`116,797` Gate 1 claims, `£599.8m` gross outlay, `5.57%` ex-admin RAB, `£90.7m` Gate 1 Managed OBC), floating `2.45%` PES capped at stochastic UK CPI, cliff-free `£16k–£50k` liquid savings gate, 36-month SPV bank clawback, and a Day-1 Urgent Interim Bridge plus 12-month Transitional Legacy Arrears Cure Window.
5. **Dual-Ledger Firewall & Modular Funding Transparency (`Pillar 4`):** Ledger 1 credits **£0.0 billion** of unverified prevention or HMO-release offsets (Ledger 2 Temporary Accommodation savings strictly capped `<= £2.93bn` MHCLG RO4). Standalone Higher Education (`£5.3bn` Year 5 PSCBD incl. `£1.0bn` UK Barnett) can be funded independently via three fast-ramping RP-4 measures totalling **£6.1bn** (8% bank surcharge, LLP Employer NICs, 4% share-buyback levy — leaving >98% of UK households untouched) or inside the full programme under **Portfolio A+** (`£33.0bn`; `-£0.83bn` / `-£0.8bn` Year 5 current surplus; adds `£2.3bn` **IHT Lifetime Gifting and Surplus-Income Loophole Closure** preserving 100% RNRB/APR/BPR) or **Portfolio B** (`£32.7bn`; `-£0.57bn` / `-£0.6bn` surplus), keeping `~80%–84%` of UK households at `£0` extra direct tax.

---

## Quick Start & Independent Audit Commands

### 1. Create Environment & Install Editable Package
```bash
python3 -m venv venv
venv/bin/pip install -e ".[dev]"
```

### 2. Run Full Automated Verification Suite (`pytest`)
```bash
# Run all 79 automated checks (51 consolidated Model v0.6.0 invariants + 18 Pillar 3 Model v0.5.0 + 4 Ready-Reckoner + 6 Plan 2 Threshold Freeze)
MPLCONFIGDIR=/tmp/mpl_cache venv/bin/pytest -q
```

### 3. Regenerate Locked Tables, Charts, Manuscripts & PDFs from Scratch
```bash
# 1. Regenerate locked tables & SHA-256 manifests (Active UK Lead: Portfolio A+ & Co-Lead: Portfolio B)
venv/bin/python -m delta_engine.exporter --output-dir outputs/locked_tables
venv/bin/python -m delta_engine.exporter --portfolio portfolio_b --output-dir outputs/portfolio_b

# 2. Regenerate all publication PNGs & Chart.js v4 JSON specs (Pillars 1, 2, 3, and 4)
MPLCONFIGDIR=/tmp/mpl_cache PYTHONPATH=src venv/bin/python scripts/generate_p1_charts.py
MPLCONFIGDIR=/tmp/mpl_cache PYTHONPATH=src venv/bin/python scripts/generate_ex1_charts.py
venv/bin/python -m delta_engine.chart_generator
MPLCONFIGDIR=/tmp/mpl_cache PYTHONPATH=src venv/bin/python scripts/generate_p4_charts.py

# 3. Recompile manuscripts deterministically from canonical source batches & verify v1.3 polish
venv/bin/python scripts/compile_manuscripts.py
venv/bin/python scripts/verify_manuscript_polish.py \
  manuscripts/RP-1/RP-1.md manuscripts/PP-1/PP-1.md \
  manuscripts/EX-1/project_delta_visual_explainer_ex_1_*.md \
  manuscripts/RP-2/RP-2.md manuscripts/PP-2/PP-2.md \
  manuscripts/RP-3/RP-3.md manuscripts/PP-3/PP-3.md \
  manuscripts/RP-4/RP-4.md

# 4. Rebuild Policy Brief, Explainer, Policy Paper, and Research Paper PDFs into outputs/release_pdfs/
venv/bin/python scripts/build_policy_brief_pdfs.py --chart-mode a4
venv/bin/python scripts/build_explainer_pdfs.py
venv/bin/python scripts/build_release_pdfs.py --only EX-1 PP-1 RP-1 EX-2 MN-2 PB-2 PP-2 RP-2 PB-3 PP-3 RP-3 EX-4 PB-4 RP-4
```

---

## Repository Structure

```text
├── config/                     # Single-source YAML parameters (baselines, policy levers, RP-3 v0.5.0, tax packages, presentation_standards v1.3)
├── data/                       # Assumptions register (assumptions_register.csv), external benchmark summaries & T19 assurance fixtures
├── docs/                       # Plain-English model specifications (docs/models/README.md) & prompt task registry (PROMPT_TASKS.md)
├── src/delta_engine/           # Core Python microsimulation (UC, HE, PBSA, mortgage_arrears, plan2_freeze, tax, fiscal_reconciler, exporter, table_formatter, chart_generator)
├── tests/                      # 79 automated pytest verification checks (calibration, accounting identities, parameter transmission, Plan 2 freeze, layout/formatting)
├── scripts/                    # Deterministic manuscript compiler, sanitiser, polish verifier, chart builders (P1/EX-1/P4), and PDF builders
├── templates/                  # Print CSS stylesheets (UK Parliament / GOV.UK accessible typography)
├── manuscripts/                # Canonical source batches & compiled/explainer editions (EX-1, EX-2, EX-4, MN-2, PB-1..4, PP-1..3, RP-1..4)
└── outputs/                    # Locked tables (DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md, DELTA_v0.6.0_PortfolioB_Locked_Tables.md, DELTA_v0.5.0_RP3_Tables.md), 300/400 DPI charts, Chart.js specs & 32 release_pdfs/
```

---

## Licence & Citation

- **Dual Licence ([`LICENSE`](LICENSE)):** **MIT License** for all code, configuration, stylesheets, and scripts; **Creative Commons Attribution 4.0 International (CC BY 4.0)** for all policy briefs, explainers, research papers, charts, and locked tables.
- **Citation ([`CITATION.cff`](CITATION.cff)):** Machine-readable CFF v1.2.0 metadata linked to Zenodo archival DOI [`10.5281/zenodo.25107772`](https://doi.org/10.5281/zenodo.25107772).
