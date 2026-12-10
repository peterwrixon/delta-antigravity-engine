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
from pathlib import Path
from typing import Dict, List, Tuple

import pytest

from delta_engine.chart_generator import CHART_FILENAMES, load_locked_chart_data
from delta_engine.exporter import export_locked_outputs
from delta_engine.fiscal_reconciler import run_full_delta_pipeline
from delta_engine.schemas import load_config_bundle
from delta_engine.table_formatter import (
    format_bn_cell,
    format_signed_cell,
    load_presentation_standards,
    render_markdown_table,
)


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

    md_path = tmp_path / "DELTA_v0.4.0_Locked_Tables.md"
    assert md_path.exists(), "Expected DELTA_v0.4.0_Locked_Tables.md to be generated."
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

    assert found_f1, "Table F1 not found in DELTA_v0.4.0_Locked_Tables.md"
    assert found_f2, "Table F2 not found in DELTA_v0.4.0_Locked_Tables.md"
    assert found_yr50_debt_zero, "Year 50 closing PWLB debt structural zero check not hit in Table F2"
    assert found_l1_prevention_zero, "Ledger 1 unverified prevention structural zero check not hit in Table F2"


def test_pp2_charts_spec_pngs_and_manuscript_embeds_match_locked_tables() -> None:
    root = Path(__file__).resolve().parent.parent
    spec_path = root / "outputs" / "locked_tables" / "pp2_charts_spec.json"
    charts_dir = root / "outputs" / "locked_tables" / "charts"
    pp2_path = root / "manuscripts" / "PP-2" / "PP-2.md"

    assert spec_path.exists(), f"Missing Chart.js spec: {spec_path}"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    assert spec["presentation_standards_version"] == "1.1"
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

    # Reconcile exact locked values stored in JSON against live parse of DELTA_v0.4.0_Locked_Tables.md
    locked = load_locked_chart_data()
    figs = spec["figures"]

    assert figs["figure_1"]["exact_data"] == locked["fig1"]
    assert locked["fig1"]["mean_debt_gbp"] == [45190, 45190, 34247, 37932, 52000]
    assert locked["fig1"]["dfe_rab_pct"][3] == pytest.approx(29.04, abs=1e-6)
    assert locked["fig1"]["ons_d99_pct"][3] == pytest.approx(29.04, abs=1e-6)

    assert figs["figure_2"]["exact_data"] == locked["fig2"]
    assert locked["fig2"]["cumulative_active_k"][-1] == 1020
    assert locked["fig2"]["total_unplaced_student_years_k"] == 3792
    assert locked["fig2"]["unplaced_queue_k"][-1] == 0

    assert figs["figure_3"]["exact_data"] == locked["fig3"]
    subj_by_name = {s["label"]: s for s in locked["fig3"]["subjects"]}
    assert subj_by_name["Medicine and Dentistry"]["trac"] == 21285
    assert subj_by_name["Nursing and Midwifery"]["fee"] == 4500
    assert subj_by_name["Allied Health"]["fee"] == 5500

    assert figs["figure_4"]["exact_data"] == locked["fig4"]
    assert locked["fig4"]["plan5_rab_pct"][0] == pytest.approx(93.2, abs=1e-6)
    assert locked["fig4"]["layer3_rab_pct"][0] == pytest.approx(92.0, abs=1e-6)
    assert locked["fig4"]["plan5_rab_pct"][4] == pytest.approx(23.0, abs=1e-6)
    assert locked["fig4"]["layer3_rab_pct"][4] == pytest.approx(14.3, abs=1e-6)

    assert figs["figure_5"]["exact_data"] == locked["fig5"]
    assert locked["fig5"]["pwlb_debt_bn"][2] == pytest.approx(75.2, abs=1e-6)
    assert locked["fig5"]["pwlb_debt_bn"][-1] == pytest.approx(0.0, abs=1e-6)
    assert locked["fig5"]["yr5_pscbd_incl_barnett_exact_bn"][0] == pytest.approx(-2.26, abs=1e-2)
    assert locked["fig5"]["yr5_pscbd_incl_barnett_exact_bn"][1] == pytest.approx(-1.16, abs=1e-2)

    # Verify PP-2.md embeds all 6 PNGs cleanly and preserves zero-backtick / zero-shelter discipline
    pp2_text = pp2_path.read_text(encoding="utf-8")
    for filename in CHART_FILENAMES.values():
        expected_rel = f"../../outputs/locked_tables/charts/{filename}"
        assert expected_rel in pp2_text, f"Missing image link {expected_rel} in manuscripts/PP-2/PP-2.md"
    assert "> **Figure " not in pp2_text, "Unreplaced Figure placeholder blockquote left in manuscripts/PP-2/PP-2.md"
    assert "`" not in pp2_text, "Inline monospace backtick found in manuscripts/PP-2/PP-2.md"
    assert "shelter" not in pp2_text.lower(), "Disallowed term 'shelter' found in manuscripts/PP-2/PP-2.md"
