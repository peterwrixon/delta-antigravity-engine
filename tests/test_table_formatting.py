"""Automated Table Formatting & Presentation Standards Tests (`config/presentation_standards.yaml` v1.1).

Parses every Markdown table inside `DELTA_v0.4.0_Locked_Tables.md` (freshly generated into
tmp_path and verified against exported outputs) and enforces all Part 4.1 invariants:
  1. Auto-generated `PROSE AND TABLE DRAFTING CONTRACT` header present.
  2. Bold **Sign convention** banner immediately above every F1 and F2 table.
  3. Right-alignment (`---:`) on all numeric columns.
  4. Strictly one datum per numeric cell (no parenthetical pairs or slash-joined values).
  5. Zero legacy "RF RDEL" strings (CBG 2026-27 `RAME` enforced).
  6. Zero "&" conjunctions in table headers.
  7. Exact structural zero "0.0" preserved on Year 50 debt and Ledger 1 unverified prevention
     rows (never mislabelled "neg").
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import pytest

from delta_engine import __version__
from delta_engine.chart_generator import CHART_FILENAMES, load_locked_chart_data
from delta_engine.exporter import export_locked_outputs
from delta_engine.fiscal_reconciler import run_full_delta_pipeline
from delta_engine.schemas import load_config_bundle
from delta_engine.table_formatter import (
    format_bn_cell,
    format_signed_cell,
    load_presentation_standards,
    render_markdown_table,
    render_prose_contract_header,
)

_SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from clean_manuscript_markdown import clean_markdown_text
from verify_manuscript_polish import CANONICAL_COMMISSION_NOTICE, verify_manuscript_v12


def _extract_markdown_tables(md_text: str) -> List[Dict[str, object]]:
    """Extract every Markdown pipe table along with its preceding heading and 3 context lines."""
    lines = md_text.splitlines()
    tables: List[Dict[str, object]] = []
    i = 0
    last_heading = ""
    while i < len(lines):
        if lines[i].startswith("#"):
            last_heading = lines[i].strip()
        if lines[i].startswith("|") and i + 1 < len(lines) and lines[i + 1].startswith("|") and "---" in lines[i + 1]:
            start_idx = i
            header_cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            align_cells = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            data_rows: List[List[str]] = []
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                data_rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                j += 1
            preceding = "\n".join(lines[max(0, start_idx - 4) : start_idx])
            tables.append(
                {
                    "heading": last_heading,
                    "preceding": preceding,
                    "headers": header_cells,
                    "alignments": align_cells,
                    "rows": data_rows,
                }
            )
            i = j
        else:
            i += 1
    return tables


def test_format_bn_cell_exact_zero_vs_negligible_and_sign_rules() -> None:
    std = load_presentation_standards()
    # Structural zero -> always "0.0"
    assert format_bn_cell(0.0, is_impact=True, is_structural_zero=True, standards=std) == "0.0"
    assert format_bn_cell(0.0, is_impact=False, is_structural_zero=True, standards=std) == "0.0"
    assert format_bn_cell(0.0, is_impact=True, standards=std) == "0.0"
    # Non-zero sub-50m -> "neg"
    assert format_bn_cell(0.014, is_impact=True, standards=std) == "neg"
    assert format_bn_cell(-0.023, is_impact=True, standards=std) == "neg"
    # Impact tables carry explicit "+" / "-"; level tables omit "+"
    assert format_bn_cell(1.62, is_impact=True, standards=std) == "+1.6"
    assert format_bn_cell(-0.21, is_impact=True, standards=std) == "-0.2"
    assert format_bn_cell(71.24, is_impact=False, standards=std) == "71.2"


def test_table_formatter_rejects_banned_headers_and_multi_datum_cells() -> None:
    with pytest.raises(ValueError, match="Banned conjunction"):
        render_markdown_table(
            headers=["Item", "Cost & Tax (£bn)"],
            rows=[["Row 1", "1.2"]],
            numeric_cols=(1,),
        )
    with pytest.raises(ValueError, match="Banned word slash"):
        render_markdown_table(
            headers=["Item", "Fee/Grant (£bn)"],
            rows=[["Row 1", "1.2"]],
            numeric_cols=(1,),
        )
    with pytest.raises(ValueError, match="RF RDEL"):
        render_markdown_table(
            headers=["Item", "RF RDEL (£bn)"],
            rows=[["Row 1", "1.2"]],
            numeric_cols=(1,),
        )
    with pytest.raises(ValueError, match="strictly one datum"):
        render_markdown_table(
            headers=["Item", "Subsidy (£bn)"],
            rows=[["Row 1", "7.73 (4.96 + 2.77)"]],
            numeric_cols=(1,),
        )
    with pytest.raises(ValueError, match="Signed zero"):
        render_markdown_table(
            headers=["Item", "Delta (£bn)"],
            rows=[["Row 1", "+0.00"]],
            numeric_cols=(1,),
        )
    assert format_signed_cell(0.0, dp=2) == "0.00"
    assert format_signed_cell(-0.0001, dp=2) == "0.00"
    assert format_signed_cell(0.71, dp=2) == "+0.71"


def test_locked_tables_v040_markdown_passes_all_presentation_standards(tmp_path: Path) -> None:
    cfg = load_config_bundle()
    res = run_full_delta_pipeline(cfg, fast_mode=True)
    export_locked_outputs(cfg, res, tmp_path)

    md_path = tmp_path / f"DELTA_v{__version__}_Locked_Tables.md"
    assert md_path.exists(), f"Expected DELTA_v{__version__}_Locked_Tables.md to be generated."
    text = md_path.read_text(encoding="utf-8")

    # 1. Auto-generated PROSE AND TABLE DRAFTING CONTRACT header present
    assert "PROSE AND TABLE DRAFTING CONTRACT" in text
    assert "config/presentation_standards.yaml" in text

    # 5. Zero legacy "RF RDEL" strings anywhere in document (outside quoting the ban inside the contract)
    body_after_contract = text.split("## Table F0A:", 1)[1]
    assert "RF RDEL" not in body_after_contract, "Legacy 'RF RDEL' label found in locked tables body!"

    tables = _extract_markdown_tables(text)
    assert len(tables) >= 14, f"Expected at least 14 formatted Markdown tables, found {len(tables)}"

    found_f1 = False
    found_f2 = False
    found_yr50_debt_zero = False
    found_l1_prevention_zero = False

    numeric_like_re = re.compile(r"^[+-]?\d[\d,]*(?:\.\d+)?$|^neg$|^—$")

    for tbl in tables:
        heading = str(tbl["heading"])
        preceding = str(tbl["preceding"])
        headers: List[str] = tbl["headers"]  # type: ignore[assignment]
        alignments: List[str] = tbl["alignments"]  # type: ignore[assignment]
        rows: List[List[str]] = tbl["rows"]  # type: ignore[assignment]

        # 2. Bold Sign convention banner immediately above every F1 and F2 table
        if "Table F1:" in heading:
            found_f1 = True
            assert "**Sign convention:**" in preceding, f"Missing bold Sign convention banner above {heading}"
        if "Table F2:" in heading:
            found_f2 = True
            assert "**Sign convention:**" in preceding, f"Missing bold Sign convention banner above {heading}"

        # 6. Zero "&" conjunctions in table headers
        for h in headers:
            assert "&" not in h, f"Banned '&' conjunction in header {h!r} of table {heading}"

        # 6b. Regression check: zero '+0.0', '+0.00', '-0.0', or '-0.00' in ANY rendered table cell
        signed_zero_re = re.compile(r"^[+-]0(?:\.0+)?$")
        for r in rows:
            for c_idx, cell in enumerate(r):
                assert not signed_zero_re.match(cell.strip()), (
                    f"Signed zero {cell!r} found in table {heading} column {headers[c_idx]!r}"
                )

        # 3 & 4. Right-alignment on all numeric columns + strictly one datum per numeric cell
        for c_idx, align in enumerate(alignments):
            col_vals = [r[c_idx] for r in rows]
            # Check if column is numeric (either right-aligned OR every non-empty value is numeric-like)
            is_right_aligned = align.endswith(":") and not align.startswith(":")
            all_numeric_like = all(numeric_like_re.match(v) for v in col_vals if v)
            if all_numeric_like and c_idx > 0:
                assert is_right_aligned, (
                    f"Numeric column {headers[c_idx]!r} in {heading} must be right-aligned ('---:'), got {align!r}"
                )
            if is_right_aligned:
                for val in col_vals:
                    assert "(" not in val and ")" not in val, (
                        f"Multi-datum parenthetical value {val!r} in numeric column {headers[c_idx]!r} of {heading}"
                    )
                    assert "/" not in val, (
                        f"Slash-joined value {val!r} in numeric column {headers[c_idx]!r} of {heading}"
                    )
                    assert "£" not in val and "bn" not in val.lower(), (
                        f"Repeated unit in numeric cell {val!r} of column {headers[c_idx]!r} in {heading}"
                    )

        # 7. Exact structural zero "0.0" preserved on Year 50 debt & Ledger 1 unverified prevention rows
        if "Table F2:" in heading:
            for r in rows:
                if "Closing Standalone PWLB Debt" in r[0]:
                    assert r[-1] == "0.0", f"Year 50 PWLB debt must display exact '0.0', got {r[-1]!r}"
                    found_yr50_debt_zero = True
                if "Ledger 1 Unverified Prevention" in r[0]:
                    assert all(c == "0.0" for c in r[1:]), (
                        f"Ledger 1 unverified prevention row must display exact '0.0' across all horizons, got {r[1:]}"
                    )
                    found_l1_prevention_zero = True

        if "Table 4:" in heading or "## 4. RP-2 SPTSA 50-Year" in heading:
            for r in rows:
                if r[0] == "Year 50":
                    # Closing PWLB Debt column (index 6)
                    assert r[6] == "0.0", f"Table 4 Year 50 Closing PWLB Debt must be '0.0', got {r[6]!r}"

        if "## 6. Ledger 2" in heading:
            for r in rows:
                assert r[-1] == "0.0", f"Table 6 Credited in Ledger 1 must be exact '0.0', got {r[-1]!r}"

    assert found_f1, f"Table F1 not found in DELTA_v{__version__}_Locked_Tables.md"
    assert found_f2, f"Table F2 not found in DELTA_v{__version__}_Locked_Tables.md"
    assert found_yr50_debt_zero, "Year 50 closing PWLB debt structural zero check not hit in Table F2"
    assert found_l1_prevention_zero, "Ledger 1 unverified prevention structural zero check not hit in Table F2"


def test_pp2_charts_spec_pngs_and_manuscript_embeds_match_locked_tables() -> None:
    root = Path(__file__).resolve().parent.parent
    spec_path = root / "outputs" / "locked_tables" / "pp2_charts_spec.json"
    charts_dir = root / "outputs" / "locked_tables" / "charts"
    pp2_path = root / "manuscripts" / "PP-2" / "PP-2.md"

    assert spec_path.exists(), f"Missing Chart.js spec: {spec_path}"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    assert spec["presentation_standards_version"] == "1.3"
    assert spec["palette"]["bg"] == "#FFFFFF"
    assert spec["palette"]["dark_blue"] == "#12436D"
    assert spec["palette"]["turquoise"] == "#28A197"

    # Verify all 6 PNGs exist, are non-empty, and carry valid PNG headers
    png_magic = b"\x89PNG\r\n\x1a\n"
    for fig_key, filename in CHART_FILENAMES.items():
        assert fig_key in spec["figures"], f"Missing {fig_key} in pp2_charts_spec.json"
        png_path = charts_dir / filename
        assert png_path.exists(), f"Missing rendered chart PNG: {png_path}"
        raw = png_path.read_bytes()
        assert len(raw) > 20_000, f"Chart PNG {png_path} unexpectedly small ({len(raw)} bytes)"
        assert raw.startswith(png_magic), f"Chart PNG {png_path} is not a valid PNG file"

    # Reconcile exact locked values stored in JSON against live parse of DELTA_v{__version__}_Locked_Tables.md
    locked = load_locked_chart_data()
    figs = spec["figures"]

    assert figs["figure_1"]["exact_data"] == locked["fig1"]
    assert locked["fig1"]["mean_debt_gbp"] == [45190, 45190, 35239, 38925, 52000]
    assert locked["fig1"]["dfe_rab_pct"][3] == pytest.approx(29.50, abs=1e-6)
    assert locked["fig1"]["ons_d99_pct"][3] == pytest.approx(29.50, abs=1e-6)

    assert figs["figure_2"]["exact_data"] == locked["fig2"]
    assert locked["fig2"]["cumulative_active_k"][-1] == 1020
    assert locked["fig2"]["total_unplaced_student_years_k"] == 3792
    assert locked["fig2"]["unplaced_queue_k"][-1] == 0

    assert figs["figure_3"]["exact_data"] == locked["fig3"]
    fig3_subjs = locked["fig3"]["subjects"]
    assert len(fig3_subjs) == 12, (
        f"Expected 12 subject bars in Figure 3 (covering all 14 Table 3B subject groups), got {len(fig3_subjs)}"
    )
    assert len(figs["figure_3"]["chartjs_panels"]["main"]["data"]["labels"]) == 12
    subj_by_name = {s["label"]: s for s in fig3_subjs}
    assert subj_by_name["Medicine and Dentistry"]["trac"] == 21285
    assert subj_by_name["Nursing and Midwifery"]["fee"] == 4500
    assert subj_by_name["Allied Health"]["fee"] == 5500
    assert "Social Sciences and Psychology" in subj_by_name
    assert subj_by_name["Social Sciences and Psychology"]["trac"] == 11660
    assert subj_by_name["Social Sciences and Psychology"]["fee"] == 11660
    assert subj_by_name["Social Sciences and Psychology"]["grant"] == 0
    ordered_names = [s["label"] for s in fig3_subjs]
    assert ordered_names.index("Business") < ordered_names.index("Social Sciences and Psychology") < ordered_names.index("Economics")

    assert figs["figure_4"]["exact_data"] == locked["fig4"]
    assert locked["fig4"]["plan5_rab_pct"][0] == pytest.approx(93.2, abs=1e-6)
    assert locked["fig4"]["layer3_rab_pct"][0] == pytest.approx(92.2, abs=1e-6)
    assert locked["fig4"]["plan5_rab_pct"][4] == pytest.approx(23.0, abs=1e-6)
    assert locked["fig4"]["layer3_rab_pct"][4] == pytest.approx(15.7, abs=1e-6)

    assert figs["figure_5"]["exact_data"] == locked["fig5"]
    assert locked["fig5"]["pwlb_debt_bn"][2] == pytest.approx(75.2, abs=1e-6)
    assert locked["fig5"]["pwlb_debt_bn"][-1] == pytest.approx(0.0, abs=1e-6)
    assert locked["fig5"]["yr5_pscbd_incl_barnett_exact_bn"][0] == pytest.approx(-2.05, abs=1e-2)
    assert locked["fig5"]["yr5_pscbd_incl_barnett_exact_bn"][1] == pytest.approx(-0.95, abs=1e-2)

    # Reconcile PB-2A Figure 2 exact data against live parse of DELTA_v{__version__}_Locked_Tables.md
    assert figs["pb2a_figure_2"]["exact_data"] == locked["pb2a_fig2"]
    assert locked["pb2a_fig2"]["grat_core_tax_share_pct"] == pytest.approx(53.5, abs=1e-6)
    assert locked["pb2a_fig2"]["non_grat_core_tax_share_pct"] == pytest.approx(46.5, abs=1e-6)
    assert locked["pb2a_fig2"]["grad_self_funding_share_pct"] == pytest.approx(81.8, abs=1e-6)
    assert locked["pb2a_fig2"]["nursing_debt_cut_gbp"] == 45190 - 21507
    assert locked["pb2a_fig2"]["away_housing_3yr_saving_gbp"] == 7500
    assert locked["pb2a_fig2"]["typical_student_debt_cut_gbp"] == 45190 - 38925

    # Reconcile PB-2B Table 3D lifetime funding decomposition chart data
    assert figs["pb2_course_funding_split"]["exact_data"] == locked["pb2_course_funding_split"]
    t3d_subjs = locked["pb2_course_funding_split"]["subjects"]
    assert len(t3d_subjs) == 14, f"Expected 14 subject rows in Table 3D chart, got {len(t3d_subjs)}"
    assert t3d_subjs[0]["total_course_funding_gbp"] > t3d_subjs[-1]["total_course_funding_gbp"]
    assert "Medicine" in t3d_subjs[0]["label"]
    assert "Law" in t3d_subjs[-1]["label"]

    # Verify PP-2.md embeds all 6 PP-2 PNGs cleanly and preserves zero-backtick / zero-shelter discipline
    pp2_text = pp2_path.read_text(encoding="utf-8")
    for fig_key, filename in CHART_FILENAMES.items():
        if not fig_key.startswith("figure_"):
            continue
        expected_rel = f"../../outputs/locked_tables/charts/{filename}"
        assert expected_rel in pp2_text, f"Missing image link {expected_rel} in manuscripts/PP-2/PP-2.md"
    assert "> **Figure " not in pp2_text, "Unreplaced Figure placeholder blockquote left in manuscripts/PP-2/PP-2.md"
    assert "`" not in pp2_text, "Inline monospace backtick found in manuscripts/PP-2/PP-2.md"
    assert "shelter" not in pp2_text.lower(), "Disallowed term 'shelter' found in manuscripts/PP-2/PP-2.md"
    h1_lines = [ln for ln in pp2_text.splitlines() if re.match(r"^# [^#]", ln)]
    assert len(h1_lines) == 1, f"Expected strictly 1 H1 document title in PP-2.md, found {len(h1_lines)}: {h1_lines}"

    # Verify Step 3 functional Policy Briefs (2A, 2B, 2C) exist, pass strict v1.2 PP checks,
    # carry an identical Page 1 Shared Spine, and resolve every embedded chart PNG on disk
    import importlib.util

    vmp_spec = importlib.util.spec_from_file_location("verify_manuscript_polish", root / "scripts" / "verify_manuscript_polish.py")
    assert vmp_spec is not None and vmp_spec.loader is not None
    vmp = importlib.util.module_from_spec(vmp_spec)
    vmp_spec.loader.exec_module(vmp)

    pb_dir = root / "manuscripts" / "PB-2"
    pb_expected_charts = {
        "policy_brief_2a_parliamentary_and_constituency_briefing.md": [
            "pb2a_fig1_two_pockets.png",
            "pb2a_fig2_fairness_and_family_relief.png",
        ],
        "policy_brief_2b_sector_solvency_and_ofs_2026_63_consultation.md": [
            "pp2_fig3_choice_b_net_trac.png",
            "pb2_fig_course_funding_split.png",
        ],
        "policy_brief_2c_fiscal_rules_public_accounting_and_s_11001_capital_delivery.md": [
            "pp2_fig1_waterfall_debt_and_rab.png",
            "pp2_fig2_spts_ramp_and_queue.png",
            "pp2_fig5_debt_and_fiscal.png",
        ],
    }
    spines = []
    for pb_name, expected_pngs in pb_expected_charts.items():
        pb_path = pb_dir / pb_name
        assert pb_path.exists(), f"Missing Policy Brief: {pb_path}"
        pb_text = pb_path.read_text(encoding="utf-8")
        assert vmp.is_policy_paper(pb_path), f"is_policy_paper() must return True for {pb_path}"
        issues = vmp.verify_manuscript_v12(pb_text, is_pp=True, label=pb_name)
        assert issues == [], f"{pb_name} failed v1.2 verification: {issues}"
        for png_name in expected_pngs:
            rel_link = f"../../outputs/locked_tables/charts/{png_name}"
            assert rel_link in pb_text, f"Missing chart link {rel_link} in {pb_name}"
            assert (pb_path.parent / rel_link).resolve().exists(), f"Broken chart link {rel_link} in {pb_name}"
        # Ensure zero broken markdown image links anywhere in the brief
        for img_rel in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", pb_text):
            assert (pb_path.parent / img_rel).resolve().exists(), f"Broken image link {img_rel} in {pb_name}"
        start_idx = pb_text.index("## Page 1 Shared Spine:")
        m_next_h2 = re.search(r"\n## (?!Page 1 Shared Spine:)", pb_text[start_idx + 1 :])
        assert m_next_h2 is not None, f"Could not find section heading after Page 1 Shared Spine in {pb_name}"
        end_idx = start_idx + 1 + m_next_h2.start()
        spines.append(pb_text[start_idx:end_idx].strip())
    assert spines[0] == spines[1] == spines[2], "Policy Briefs 2A, 2B, and 2C must carry an identical Page 1 Shared Spine"


def test_presentation_standards_v12_schema_and_contract_header() -> None:
    std = load_presentation_standards()
    assert str(std["version"]) == "1.3"
    ft = std["fiscal_tables"]
    pc = std["prose_contract"]
    ch = std["charts"]
    pb = std["policy_brief"]

    assert pb["target_pages"] == 4
    assert pb["body_font_pt_min"] == pytest.approx(10.0, abs=1e-6)
    assert pb["body_font_pt_target"] == pytest.approx(10.5, abs=1e-6)
    assert pb["table_font_pt_min"] == pytest.approx(8.0, abs=1e-6)
    assert pb["page_1_shared_spine_words"] == [310, 380]
    assert pb["total_words"] == [1350, 1700]
    assert pb["page_vertical_fill_pct"] == [65, 93]

    assert ft["ban_signed_zeros"] is True
    assert ft["enforce_of_which_subset_only"] is True
    assert pc["complementary_shares_must_sum_to_100"] is True
    assert pc["ban_inline_monospace_in_policy_papers"] is True
    assert pc["require_verbatim_independent_commission_notice"] is True
    assert pc["require_cross_basis_reconciliation_footnote"] is True
    assert pc["require_explicit_obr_headroom_anchor"] is True
    assert pc["display_aliases"]["portfolio_a_plus"] == "Portfolio A+"
    assert "shelter" in pc["banned_terms_in_prose"]
    assert "per yr" in pc["banned_shorthand_in_policy_papers"]
    assert ch["dual_output_mode"] is True
    assert ch["background_hex"] == "#FFFFFF"
    assert ch["dpi"] == 300
    assert ch["strictly_single_axis_per_panel"] is True

    header = render_prose_contract_header()
    assert "config/presentation_standards.yaml` v1.3" in header
    assert "Memo:" in header
    assert "53.5% and 46.5%" in header
    assert "£15.0 billion" in header
    assert "ppX_charts_spec.json" in header


def test_table_3d_course_funding_conservation_across_all_14_subjects() -> None:
    """Assert Table 3D Loan Write-Off RAB + Expected Student Repaid == Blended Mean Debt within £1 across all 14 subjects."""
    cfg = load_config_bundle()
    res = run_full_delta_pipeline(cfg, fast_mode=True)
    df = res.student_finance.course_funding_3d_df
    assert len(df) == 14, f"Expected 14 subject groups in Table 3D, got {len(df)}"
    for _, row in df.iterrows():
        debt = float(row["blended_mean_debt_gbp"])
        rab_sub = float(row["Loan_WriteOff_RAB_Subsidy_GBP"])
        repaid = float(row["Expected_Student_Repaid_GBP"])
        grants = float(row["Non_Repayable_Grants_GBP"])
        total = float(row["Total_Course_Funding_GBP"])
        assert abs((rab_sub + repaid) - debt) <= 1.0, (
            f"Table 3D conservation violated for {row['subject_group']}: "
            f"RAB ({rab_sub:.2f}) + Repaid ({repaid:.2f}) != Debt ({debt:.2f})"
        )
        assert abs((grants + rab_sub + repaid) - total) <= 1.0
        assert float(row["starter_pack_gbp"]) == pytest.approx(350.0, abs=1e-6)
        if str(row["code"]) in ("1", "11", "12"):
            assert int(row["lease_weeks"]) == 52
        else:
            assert int(row["lease_weeks"]) == 40


def test_clean_manuscript_markdown_strips_escapes_and_restores_alignment() -> None:
    dirty = (
        "Evidence badge \\[A\\] cites Statutory Instrument \\[2026\\].\n\n"
        "| Policy Line | Year 1 (£bn) | Year 5 (£bn) | Status |\n"
        "| ----- | ----- | ----- | ----- |\n"
        "| Plan5\\_Baseline | \\-0.57 | +1.2 | Active |\n"
        "|   of which: Sub\\_Line | \\-0.20 | neg | Active |\n"
    )
    cleaned, fixes = clean_markdown_text(dirty)
    assert fixes > 0
    assert r"\[" not in cleaned and r"\]" not in cleaned
    assert r"\-" not in cleaned and r"\_" not in cleaned
    assert "[A]" in cleaned and "[2026]" in cleaned
    assert "| Plan5_Baseline | -0.57 | +1.2 | Active |" in cleaned
    assert "|   of which: Sub_Line | -0.20 | neg | Active |" in cleaned
    assert "|---|---:|---:|---|" in cleaned
    # Idempotence check: second pass produces 0 changes
    cleaned2, fixes2 = clean_markdown_text(cleaned)
    assert cleaned2 == cleaned and fixes2 == 0


def test_verify_manuscript_polish_catches_v12_violations() -> None:
    dirty_pp = (
        "# Test Policy Paper\n\n"
        "This paper uses `portfolio_a_plus` and offers emergency shelter at £100 per yr.\n\n"
        "# Section 4: Accidental Extra H1 Heading\n\n"
        "Graduates pay 54% of taxes, leaving 47% to non-graduates.\n\n"
        "| Metric | Delta |\n"
        "|---|---:|\n"
        "| Zero Row | +0.00 |\n"
    )
    issues = verify_manuscript_v12(dirty_pp, is_pp=True, label="PP-TEST.md")
    joined = "\n".join(issues)
    assert "inline monospace banned" in joined
    assert "expected strictly 1 H1" in joined
    assert "banned prose term 'shelter'" in joined
    assert "Policy Paper shorthand 'per yr'" in joined
    assert "54% paired with 47%" in joined
    assert "missing verbatim canonical Independent Commission Notice" in joined
    assert "signed zero cell '+0.00'" in joined

    clean_pp = (
        "# Clean Policy Paper\n\n"
        f"{CANONICAL_COMMISSION_NOTICE}\n\n"
        "Portfolio A+ funds 100% of audited costs. Graduates pay 53.5% of taxes, leaving 46.5%.\n\n"
        "| Metric | Delta |\n"
        "|---|---:|\n"
        "| Zero Row | 0.0 |\n"
    )
    assert verify_manuscript_v12(clean_pp, is_pp=True, label="PP-CLEAN.md") == []


def test_rp3_barnett_boundary_negligible_admin_and_rame_outside_barnett() -> None:
    cfg = load_config_bundle()
    res = run_full_delta_pipeline(cfg, fast_mode=True)
    rp3 = res.barnett_reconciliation_audit["rp3_barnett_boundary"]

    # Upfront RDEL admin (£5.0m/yr) -> ~£1.0m/yr implied Barnett (< £0.05bn -> "neg")
    assert rp3["upfront_rdel_admin_bn"] == pytest.approx(0.005, abs=1e-6)
    assert 0.0 < rp3["implied_england_only_upfront_admin_barnett_bn"] < 0.05
    assert 0.0 < rp3["implied_england_only_total_admin_barnett_bn"] < 0.05
    assert format_bn_cell(rp3["implied_england_only_upfront_admin_barnett_bn"], is_impact=True) == "neg"
    assert format_bn_cell(rp3["implied_england_only_total_admin_barnett_bn"], is_impact=True) == "neg"

    # ICR loan outlays (~£0.1bn/yr F.4 + D.99 RAME) sit strictly outside Barnett (£0.00 clawback)
    assert rp3["icr_gross_lending_bn"] > 0.05
    assert rp3["icr_d99_rame_bn"] > 0.0
    assert rp3["icr_loan_rame_barnett_clawback_bn"] == 0.0
    assert rp3["devolved_mirror_opt_in_available"] is True
