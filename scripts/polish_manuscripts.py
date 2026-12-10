#!/usr/bin/env python3
"""
Tier 1 deterministic polish script for Project DELTA Research Papers (RP-1 to RP-4).
Operates strictly on sibling batch files (Single Source of Truth), respecting
Technical Appendix boundaries where exact codebase identifiers are preserved.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MANUSCRIPTS = {
    "RP-1": [
        "rp_1_batch_1_front_matter_section_1_section_2.md",
        "rp_1_batch_2_section_3_section_4.md",
        "rp_1_batch_3_section_5_section_6.md",
        "rp_1_batch_4_sections_7_8_9_10.md",
    ],
    "RP-2": [
        "rp_2_batch_1_v0_3_2.md",
        "rp_2_batch_2_v0_3_2.md",
        "rp_2_batch_3_v0_3_2.md",
        "rp_2_batch_4_v0_3_2.md",
    ],
    "RP-3": [
        "rp_3_batch_1_front_matter_sections_1_2.md",
        "rp_3_batch_2_sections_3_4.md",
        "rp_3_batch_3_sections_5_6.md",
    ],
    "RP-4": [
        "project_delta_rp_4_batch_1_front_matter_sections_1_2.md",
        "project_delta_rp_4_batch_2_sections_3_4.md",
        "project_delta_rp_4_batch_3_sections_5_6.md",
        "project_delta_rp_4_batch_4_sections_7_8.md",
    ],
}

APPENDIX_MARKERS = {
    "RP-1": "# Section 10: Technical",
    "RP-2": "# Section 8: Technical",
    "RP-3": "# Section 6: Technical",
    "RP-4": "# 8. Complete Technical",
}


def split_appendix(text: str, marker: str):
    lines = text.splitlines(keepends=True)
    for idx, line in enumerate(lines):
        if line.startswith(marker):
            return "".join(lines[:idx]), "".join(lines[idx:])
    return text, ""


def apply_pairs(text: str, pairs: list[tuple[str, str]]) -> tuple[str, int]:
    total = 0
    for old, new in pairs:
        if old in text:
            c = text.count(old)
            text = text.replace(old, new)
            total += c
    return text, total


def polish_global(rp: str, text: str) -> tuple[str, int]:
    total = 0

    # 1. Writing Freeze -> Release Edition v1.0 (all 4 RPs, preserving v0.3.2 model tag)
    wf_pairs = [
        ("Writing Freeze Edition v0.3.2", "Release Edition v1.0 (Model v0.3.2)"),
        ("Writing Freeze **v0.3.1**", "Release Edition v1.0 (Model **v0.3.2**)"),
        ("Writing Freeze v0.3.2", "Release Edition v1.0 (Model v0.3.2)"),
        ("(v0.3.2 Writing Freeze)", "(Release Edition v1.0; Model v0.3.2)"),
        ("v0.3.2 Writing Freeze", "Release Edition v1.0 (Model v0.3.2)"),
        ("December 2026 Writing Freeze", "December 2026 Release Edition v1.0"),
        ("Codebase Provenance & Writing Freeze:", "Codebase Provenance & Release Edition:"),
        ("Writing Freeze", "Release Edition v1.0"),
    ]
    text, n = apply_pairs(text, wf_pairs)
    total += n

    # 2. RP-1 & RP-3 full provenance version sync (main + appendix)
    if rp in ("RP-1", "RP-3"):
        sync_pairs = [
            ("DELTA_v0.3.1_Locked_Tables.md", "DELTA_v0.3.2_Locked_Tables.md"),
            ("28/28", "29/29"),
            ("v0.3.1", "v0.3.2"),
        ]
        text, n = apply_pairs(text, sync_pairs)
        total += n

    # 3. RP-1 Batch 1 draft scope header & RP-3 Batch 1 routing map batch ref
    if rp == "RP-1":
        text, n = apply_pairs(text, [
            (
                "**Publication Scope:** Batch 1 of 4 — Front Matter, Section 1 & Section 2 (December 2026)",
                "**Publication Scope:** Complete Compiled Edition — Release v1.0 (Model v0.3.2, December 2026)",
            ),
            (
                "(appraised separately in T04/T08)",
                "(appraised alongside DfE funded childcare)",
            ),
        ])
        total += n
    if rp == "RP-3":
        text, n = apply_pairs(text, [
            ("(and Batch 2: Section 3)", "(and Section 3)"),
        ])
        total += n

    return text, total


def polish_main_body(rp: str, text: str) -> tuple[str, int]:
    total = 0

    # 1. Model Name in Main Body (outside Technical Appendices)
    model_pairs = [
        ("the **delta-antigravity-engine**", "**the Project DELTA Fiscal Model**"),
        ("the *delta-antigravity-engine*", "the Project DELTA Fiscal Model"),
        ("the delta-antigravity-engine", "the Project DELTA Fiscal Model"),
        ("The **delta-antigravity-engine**", "**The Project DELTA Fiscal Model**"),
        ("The *delta-antigravity-engine*", "The Project DELTA Fiscal Model"),
        ("The delta-antigravity-engine", "The Project DELTA Fiscal Model"),
        ("inside **delta-antigravity-engine**", "inside **the Project DELTA Fiscal Model**"),
        ("by **delta-antigravity-engine**", "by **the Project DELTA Fiscal Model**"),
        ("in **delta-antigravity-engine**", "in **the Project DELTA Fiscal Model**"),
        ("from **delta-antigravity-engine**", "from **the Project DELTA Fiscal Model**"),
        ("of **delta-antigravity-engine**", "of **the Project DELTA Fiscal Model**"),
        ("inside *delta-antigravity-engine*", "inside the Project DELTA Fiscal Model"),
        ("by *delta-antigravity-engine*", "by the Project DELTA Fiscal Model"),
        ("in *delta-antigravity-engine*", "in the Project DELTA Fiscal Model"),
        ("from *delta-antigravity-engine*", "from the Project DELTA Fiscal Model"),
        ("of *delta-antigravity-engine*", "of the Project DELTA Fiscal Model"),
        ("Under *delta-antigravity-engine*", "Under the Project DELTA Fiscal Model"),
        ("(*delta-antigravity-engine*", "(the Project DELTA Fiscal Model"),
        ("(delta-antigravity-engine", "(the Project DELTA Fiscal Model"),
        ("**delta-antigravity-engine**", "**the Project DELTA Fiscal Model**"),
        ("*delta-antigravity-engine*", "the Project DELTA Fiscal Model"),
        ("delta-antigravity-engine", "the Project DELTA Fiscal Model"),
    ]
    text, n = apply_pairs(text, model_pairs)
    total += n

    text, n = apply_pairs(text, [
        ("the the Project DELTA Fiscal Model", "the Project DELTA Fiscal Model"),
        ("The the Project DELTA Fiscal Model", "The Project DELTA Fiscal Model"),
        ("Codebase Provenance & Release Edition:** the Project DELTA Fiscal Model", "Codebase Provenance & Release Edition:** The Project DELTA Fiscal Model"),
        (". the Project DELTA Fiscal Model", ". The Project DELTA Fiscal Model"),
    ])
    total += n

    # 2. RP-4 Anti-Defect Rule -> Fiscal Integrity Rule
    if rp == "RP-4":
        text, n = apply_pairs(text, [
            ("Six Anti-Defect Engineering Controls", "Six Fiscal Integrity Engineering Controls"),
            ("Anti-Defect Rule", "Fiscal Integrity Rule"),
            ("Anti-Defect", "Fiscal Integrity"),
        ])
        total += n

    # 3. Internal Decision Codes (D017-D041) & Founder Directions in Main Body
    dcode_pairs = [
        ("Enacts Founder Directions D021 and D037 by", "Enacts the Sanction-Free Minimum Floor and Voluntary Activation Principles by"),
        ("Enacting Founder Directions **D021** and **D037**,", "Enacting the **Sanction-Free Minimum Floor** and **Voluntary Activation** Principles,"),
        ("Under Founder Directions D021 and D037,", "Under the Sanction-Free Minimum Floor and Voluntary Activation Principles,"),
        ("Under **Founder Direction D041**,", "Under the **Unaggregated Civic-Capacity Streams** discipline,"),
        ("In strict compliance with Founder Direction D041,", "In strict compliance with the Unaggregated Civic-Capacity Streams principle,"),
        ("In compliance with **Founder Direction D017**", "In compliance with the **Appraisal Scope Preservation Principle**"),
        ("In compliance with Founder Direction D017,", "In compliance with the Appraisal Scope Preservation Principle,"),
        ("Appraisal Scope Preservation (D017)", "Appraisal Scope Preservation Principle"),
        ("Modular Floor & Strict Delivery Neutrality (D020 / D022 / D040)", "Modular Floor & Delivery-Neutrality Principle"),
        ("Sanction-Free Floor & Voluntary Activation (D021 / D037)", "Sanction-Free Minimum Floor & Voluntary Activation Principles"),
        ("Unaggregated Civic Capacity (D041)", "Unaggregated Civic-Capacity Streams"),
        ("(D020 / D022 / D040)", "(Modular Floor & Delivery-Neutrality Principle)"),
        ("(D020 / D040)", "(Delivery-Neutrality Principle)"),
        ("(D020 / D022)", "(Modular Floor Principle)"),
        ("(D017 / D040)", "(Appraisal Scope Preservation & Delivery-Neutrality Principles)"),
        ("(D021 / D037)", "(Sanction-Free Minimum Floor & Voluntary Activation Principles)"),
        ("(Comp 7A; D021/D037)", "(Comp 7A; Sanction-Free Floor & Voluntary Activation)"),
        ("under D021/D037", "under the Sanction-Free Minimum Floor & Voluntary Activation Principles"),
        ("Under **D037**,", "Under the **Voluntary Activation & Residual Travel Principle**,"),
        ("Under **D041**,", "Under the **Unaggregated Civic-Capacity Streams** principle,"),
        ("Under D040 delivery neutrality,", "Under the Modular Floor & Delivery-Neutrality Principle,"),
        ("under D040 delivery neutrality", "under the Delivery-Neutrality Principle"),
        ("(D040 delivery-neutral parity)", "(Delivery-Neutrality Principle parity)"),
        ("strict delivery neutrality (D040)", "strict delivery neutrality (Modular Floor & Delivery-Neutrality Principle)"),
        ("enforce delivery neutrality (D040)", "enforce delivery neutrality (Modular Floor & Delivery-Neutrality Principle)"),
        ("D040 delivery mode (cash vs. card)", "Delivery-neutral mode selection (cash vs. card)"),
        ("(D017 Scope Preservation)", "(Appraisal Scope Preservation Principle)"),
        ("preserved under D017 appraisal scope", "preserved under the Appraisal Scope Preservation Principle"),
        ("Preserved Under D017", "Preserved Under the Appraisal Scope Preservation Principle"),
        ("Preserved under D017", "Preserved under the Appraisal Scope Preservation Principle"),
        ("under D017", "under the Appraisal Scope Preservation Principle"),
        ("sensitivity, D017)", "sensitivity under the Appraisal Scope Preservation Principle)"),
        ("(D017)", "(Appraisal Scope Preservation Principle)"),
        ("(D021)", "(Sanction-Free Minimum Floor Principle)"),
        ("(D037)", "(Voluntary Activation & Residual Travel Principle)"),
        ("(D041 — Unaggregated)", "(Unaggregated Civic-Capacity Streams)"),
        ("(D041 Stream 1: £0 L1)", "(Unaggregated Civic-Capacity Stream 1: £0 L1)"),
        ("(D041 Stream 1)", "(Unaggregated Civic-Capacity Stream 1)"),
        ("(D041)", "(Unaggregated Civic-Capacity Streams)"),
        ("D037 Separately Funded Residual Hub Travel", "Separately Funded Residual Hub Travel"),
        ("D037 Separately Funded Residual Travel", "Separately Funded Residual Travel"),
        ("D037 Residual Travel", "Residual Hub Travel"),
        ("D037 residual travel", "residual Hub travel"),
        ("D037 Travel", "Residual Hub Travel"),
        ("D037 travel", "residual Hub travel"),
        ("D037 funds a dedicated", "The Voluntary Activation & Residual Travel Principle funds a dedicated"),
        ("D041 Unaggregated, Non-Monetised", "Unaggregated, Non-Monetised"),
        ("D041 Unaggregated Civic-Capacity", "Unaggregated Civic-Capacity"),
        ("**D041 Non-Monetised Time-Poverty & Civic-Capacity Streams**", "**Unaggregated Non-Monetised Time-Poverty & Civic-Capacity Streams**"),
        ("D041 Non-Monetised Time-Poverty & Civic-Capacity Streams", "Unaggregated Non-Monetised Time-Poverty & Civic-Capacity Streams"),
        ("D041 Non-Monetised Time-Poverty Streams", "Unaggregated Non-Monetised Time-Poverty Streams"),
        ("**D041** non-monetised time-poverty streams", "**Unaggregated Civic-Capacity** non-monetised time-poverty streams"),
        ("D041 non-monetised time-poverty streams", "unaggregated non-monetised time-poverty streams"),
        ("D041 non-monetised civic-capacity streams", "unaggregated non-monetised civic-capacity streams"),
        ("D041 Civic / Time-Poverty Stream", "Unaggregated Civic / Time-Poverty Stream"),
        ("D041 Civic-Capacity Analysis", "Unaggregated Civic-Capacity Analysis"),
        ("D041 Civic-Capacity Evaluation", "Unaggregated Civic-Capacity Evaluation"),
        ("D041 Civic Streams", "Unaggregated Civic-Capacity Streams"),
        ("D041 civic-capacity streams", "unaggregated civic-capacity streams"),
        ("D041 time-poverty streams", "unaggregated time-poverty streams"),
        ("D041 physical-hours", "unaggregated civic-capacity physical-hours"),
        ("D041 MP casework transparency", "unaggregated MP casework transparency"),
        ("Quarantined in **D041 (Table 7)**", "Quarantined in **Unaggregated Civic-Capacity Streams (Table 7)**"),
        ("Separately, D041 tracks", "Separately, the Unaggregated Civic-Capacity Streams schedule tracks"),
        ("Separating D041 into physical hours", "Separating unaggregated civic-capacity streams into physical hours"),
        ("tracked under D041 as", "tracked as"),
        ("unaggregated D041 time-poverty streams", "unaggregated time-poverty streams"),
        ("unaggregated D041 physical-hours", "unaggregated civic-capacity physical-hours"),
        ("unaggregated D041 civic-capacity streams", "unaggregated civic-capacity streams"),
        ("non-monetised D041 time-poverty streams", "unaggregated non-monetised time-poverty streams"),
        ("Shared D018 ICR Collection & Administration Platform", "Shared ICR Collection & Administration Platform"),
        ("Shared D018 ICR Collection Hub", "Shared ICR Collection Hub"),
        ("Shared D018 ICR Platform", "Shared ICR Collection Platform"),
        ("shared D018 ICR platform", "Shared ICR Collection Platform"),
        ("shared D018 HMRC/SLC ICR rail", "Shared ICR Collection Platform (HMRC/SLC rail)"),
        ("**D018 HMRC/SLC ICR rail**", "**Shared ICR Collection Platform (HMRC/SLC rail)**"),
        ("**D018 ICR collection infrastructure**", "**Shared ICR Collection Platform infrastructure**"),
        ("shared D018 ICR collection rail", "Shared ICR Collection Platform rail"),
        ("shared D018 savings", "Shared ICR Collection Platform savings"),
        ("Shared D018 ICR collection/admin platform", "Shared ICR Collection Platform"),
    ]
    text, n = apply_pairs(text, dcode_pairs)
    total += n

    # 4. Neutralise Party-Named Portfolio Identifiers in Main Body
    portfolio_pairs = [
        ("**Portfolio 1 — labour_fiscal_rules (Lean Fiscal-Rules Default;", "**Portfolio A — Fiscal-Rules Lean Option (£27.5bn mature;"),
        ("**Portfolio 2 — lib_dem_fairness_wealth (Fairness & Wealth Default;", "**Portfolio B — Broad-Base Wealth & Fairness Option (£29.6bn mature;"),
        ("**Portfolio 3 — labour_high_basket_reserve", "**Portfolio A+ — Headroom & High-Basket Reserve (£30.7bn mature)"),
        ("**labour_fiscal_rules** (**£27.50bn**", "**Portfolio A (Fiscal-Rules Lean Option, £27.5bn)** (**£27.50bn**"),
        ("**lib_dem_fairness_wealth** (**£29.60bn**", "**Portfolio B (Broad-Base Wealth & Fairness Option, £29.6bn)** (**£29.60bn**"),
        ("**Lead Portfolio — *labour_fiscal_rules* (£27.50bn/yr Mature;", "**Lead Portfolio — Portfolio A (Fiscal-Rules Lean Option, £27.50bn/yr Mature;"),
        ("**Lead: *labour_fiscal_rules***", "**Lead: Portfolio A (Fiscal-Rules Lean Option)**"),
        ("**Comparator: *lib_dem_fairness_wealth***", "**Comparator: Portfolio B (Broad-Base Wealth & Fairness Option)**"),
        ("| labour_fiscal_rules |", "| Portfolio A |"),
        ("| lib_dem_fairness_wealth |", "| Portfolio B |"),
        ("**labour_fiscal_rules**", "**Portfolio A**"),
        ("*labour_fiscal_rules*", "Portfolio A"),
        ("labour_fiscal_rules", "Portfolio A"),
        ("**lib_dem_fairness_wealth**", "**Portfolio B**"),
        ("*lib_dem_fairness_wealth*", "Portfolio B"),
        ("lib_dem_fairness_wealth", "Portfolio B"),
        ("**labour_high_basket_reserve**", "**Portfolio A+**"),
        ("*labour_high_basket_reserve*", "Portfolio A+"),
        ("labour_high_basket_reserve", "Portfolio A+"),
        ("**optional_reserve**", "**Optional IHT Reserve**"),
        ("*optional_reserve*", "Optional IHT Reserve"),
        ("optional_reserve", "Optional IHT Reserve"),
    ]
    text, n = apply_pairs(text, portfolio_pairs)
    total += n

    text, n = apply_pairs(text, [
        ("Portfolio A+ — Headroom & High-Basket Reserve (£30.7bn mature) (", "Portfolio A+ — Headroom & High-Basket Reserve ("),
        ("Optional Optional IHT Reserve", "Optional IHT Reserve"),
    ])
    total += n

    # 5. RP-2 & RP-4 Headings: prefer full Graduate Taxpayers / Non-Graduate Taxpayers
    if rp in ("RP-2", "RP-4"):
        grat_heading_pairs = [
            ("Zero-Double-Counting Clinical & GraT/Non-GraT Memos,", "Zero-Double-Counting Clinical & Graduate/Non-Graduate Taxpayer Memos,"),
            ("#### Panel B: Zero-Double-Counting Clinical Ledgers, GraT / Non-GraT Incidence & Dynamic / FE Parity Anchors", "#### Panel B: Zero-Double-Counting Clinical Ledgers, Graduate / Non-Graduate Taxpayer Incidence & Dynamic / FE Parity Anchors"),
            ("Full 4-Layer Actuarial Evaluation & GraT vs. Non-GraT Fairness", "Full 4-Layer Actuarial Evaluation & Graduate vs. Non-Graduate Taxpayer Fairness"),
            ("and GraT vs. Non-GraT Fairness & FE Parity Diagnostics", "and Graduate vs. Non-Graduate Taxpayer Fairness & FE Parity Diagnostics"),
            ("($\\alpha_{\\text{gen}}$ = 53.5% GraT / 46.5% Non-GraT)", "($\\alpha_{\\text{gen}}$ = 53.5% Graduate / 46.5% Non-Graduate Taxpayers)"),
            ("Non-Graduate Taxpayers (Non-GraT), Legacy Borrowers", "Non-Graduate Taxpayers, Legacy Borrowers"),
        ]
        text, n = apply_pairs(text, grat_heading_pairs)
        total += n

    # 6. RP-4 Sections 1-7 narrative prose: remove raw .py/.yaml filenames and TAX-* codes
    #    Strictly preserves Table 2.1, Table 2.2, Table 3.1, and Section 8 Technical Appendix.
    if rp == "RP-4":
        lines = text.splitlines(keepends=True)
        in_preserved_table = False
        new_lines = []
        rp4_file_pairs = [
            ("(accounting.py, tax_funding.py, and fiscal_reconciler.py)", "(catalogued in Section 8 Technical Appendix)"),
            ("(fiscal_reconciler.py and tax_funding.py;", "(the integrated fiscal reconciliation and tax-financing modules;"),
            ("fiscal_reconciler.py executes all four upstream computational engines sequentially inside", "the fiscal reconciler executes all four upstream policy modules sequentially inside"),
            ("uc_living_standards.py, pbsa_capital.py, student_finance.py, mortgage_arrears.py, and tax_funding.py", "the RP-1 Universal Credit, RP-2 PBSA and student-finance, RP-3 mortgage-arrears, and RP-4 tax-financing modules"),
            ("Inside fiscal_reconciler.py,", "Inside the fiscal reconciler,"),
            ("inside fiscal_reconciler.py", "inside the fiscal reconciler"),
            ("fiscal_reconciler.py", "the fiscal reconciler"),
            ("Inside tax_funding.py, validate_portfolio_no_double_counting() parses every measure from tax_packages_2026.yaml", "Inside the tax-portfolio validation module, an automated non-double-counting check parses every measure from the 2026 Tax Registry"),
            ("hard-coded in tax_funding.py", "hard-coded in the tax model"),
            ("Inside tax_funding.py", "Inside the tax model"),
            ("inside tax_funding.py", "inside the tax model"),
            ("in tax_funding.py", "in the tax model"),
            ("tax_funding.py", "the tax model"),
            ("Inside accounting.py,", "Inside the accounting module,"),
            ("In accounting.py,", "In the accounting module,"),
            ("inside accounting.py", "inside the accounting module"),
            ("accounting.py", "the accounting module"),
            ("inside tax_packages_2026.yaml", "inside the 2026 Tax Registry"),
            ("from tax_packages_2026.yaml", "from the 2026 Tax Registry"),
            ("in tax_packages_2026.yaml", "in the 2026 Tax Registry"),
            ("Before locking tax_packages_2026.yaml", "Before locking the 2026 Tax Registry"),
            ("tax_packages_2026.yaml", "the 2026 Tax Registry"),
            ("uc_living_standards.py", "the RP-1 Universal Credit model"),
            ("pbsa_capital.py", "the RP-2 Public Trust PBSA capital model"),
            ("student_finance.py", "the RP-2 student finance model"),
            ("mortgage_arrears.py", "the RP-3 mortgage arrears model"),
        ]
        rp4_tax_pairs = [
            ("**TAX-PASSIVE-RENTAL-NICS**", "**Passive Rental Income NICs**"),
            ("TAX-PASSIVE-RENTAL-NICS", "Passive Rental Income NICs"),
            ("**TAX-CGT-EQ-RRA**", "**CGT Equalisation with RRA**"),
            ("TAX-CGT-EQ-RRA", "CGT Equalisation with RRA"),
            ("**TAX-CGT-LD-BANDS-PLUS**", "**Graduated CGT Reform**"),
            ("TAX-CGT-LD-BANDS-PLUS", "Graduated CGT Reform"),
            ("**TAX-PENSION-CAP-30**", "**30% Pension Relief Cap**"),
            ("TAX-PENSION-CAP-30", "30% Pension Relief Cap"),
            ("**TAX-HV-PROPERTY-LAB**", "**Portfolio A Property Surcharge**"),
            ("TAX-HV-PROPERTY-LAB", "Portfolio A Property Surcharge"),
            ("**TAX-HV-PROPERTY-LD**", "**Portfolio B Property Surcharge**"),
            ("TAX-HV-PROPERTY-LD", "Portfolio B Property Surcharge"),
            ("**TAX-HV-PROPERTY**", "**High-Value Property Surcharge**"),
            ("TAX-HV-PROPERTY", "High-Value Property Surcharge"),
            ("**TAX-DST-AVIATION-LAB**", "**Portfolio A+ DST & Aviation Reserve**"),
            ("TAX-DST-AVIATION-LAB", "Portfolio A+ DST & Aviation Reserve"),
            ("**TAX-DST-AVIATION-LD**", "**Portfolio B DST & Aviation Levy**"),
            ("TAX-DST-AVIATION-LD", "Portfolio B DST & Aviation Levy"),
            ("**TAX-DST-AVIATION**", "**DST & Aviation Levy**"),
            ("TAX-DST-AVIATION", "DST & Aviation Levy"),
            ("**TAX-BANK-SURCHARGE-LAB**", "**Portfolio A Bank Surcharge**"),
            ("TAX-BANK-SURCHARGE-LAB", "Portfolio A Bank Surcharge"),
            ("**TAX-BANK-SURCHARGE-LD**", "**Portfolio B Bank Surcharge**"),
            ("TAX-BANK-SURCHARGE-LD", "Portfolio B Bank Surcharge"),
            ("**TAX-BANK-SURCHARGE**", "**Bank Surcharge & Bank Levy**"),
            ("TAX-BANK-SURCHARGE", "Bank Surcharge & Bank Levy"),
            ("**TAX-LLP-NICS**", "**LLP Employer NICs**"),
            ("TAX-LLP-NICS", "LLP Employer NICs"),
            ("**TAX-SHARE-BUYBACK**", "**4% Share-Buyback Levy**"),
            ("TAX-SHARE-BUYBACK", "4% Share-Buyback Levy"),
            ("**TAX-HMRC-COMPLIANCE**", "**HMRC Compliance Package**"),
            ("TAX-HMRC-COMPLIANCE", "HMRC Compliance Package"),
            ("**TAX-IHT-REFORM**", "**Optional IHT Reform Reserve**"),
            ("TAX-IHT-REFORM", "Optional IHT Reform Reserve"),
        ]
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("### Table 2.1:") or stripped.startswith("### Table 2.2:") or stripped.startswith("### Table 3.1:"):
                in_preserved_table = True
                new_lines.append(line)
                continue
            if in_preserved_table:
                if stripped == "" or stripped.startswith("|"):
                    new_lines.append(line)
                    continue
                else:
                    in_preserved_table = False
            updated_line, n1 = apply_pairs(line, rp4_file_pairs)
            updated_line, n2 = apply_pairs(updated_line, rp4_tax_pairs)
            total += n1 + n2
            new_lines.append(updated_line)
        text = "".join(new_lines)

    return text, total


def main():
    grand_total = 0
    for rp, batches in MANUSCRIPTS.items():
        print(f"=== Polishing {rp} ===")
        marker = APPENDIX_MARKERS[rp]
        for b in batches:
            path = ROOT / "manuscripts" / rp / b
            orig = path.read_text(encoding="utf-8")
            updated, n_glob = polish_global(rp, orig)
            main_part, app_part = split_appendix(updated, marker)
            main_part, n_main = polish_main_body(rp, main_part)
            final = main_part + app_part
            if final != orig:
                path.write_text(final, encoding="utf-8")
            print(f"  {b}: global={n_glob}, main_body={n_main}, appendix_preserved={len(app_part) > 0}")
            grand_total += n_glob + n_main
    print(f"\nTier 1 deterministic polish complete: {grand_total} total replacements applied.")


if __name__ == "__main__":
    main()
