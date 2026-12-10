"""Permanent Presentation Standards & Markdown Table Formatter (`config/presentation_standards.yaml`).

Enforces hardened v1.2 formatting across all F0-F3 and locked analytical Markdown tables:
  - Borrowing-impact sign convention (+ increases deficit/debt; - reduces deficit/debt)
    with a mandatory bold 1-line Sign convention banner above every impact table.
  - Exact structural zero ("0.0") vs non-zero negligible ("neg" when 0 < |x| < 0.05bn).
  - Strictly one datum per numeric cell (banning parenthetical pairs or slash-joined numbers).
  - Right-aligned numeric columns (`---:`) and left-aligned text columns (`---`).
  - Units stated once in table title or column headers (never repeated inside numeric cells).
  - CBG 2026-27 control labels (RDEL, CDEL, RAME, CAME; banning legacy "RF RDEL").
  - No "&" conjunctions or word slashes ("Fee/Grant") in table headers (compound units exempt).
  - Indented "  of which: " sub-rows.
  - Dynamic PROSE & TABLE DRAFTING CONTRACT header auto-prepended to locked Markdown outputs.
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

import yaml

DEFAULT_STANDARDS_PATH = Path(__file__).resolve().parents[2] / "config" / "presentation_standards.yaml"

# Compound unit patterns allowed to contain "/" in headers (e.g. £/bed, kWh/m²/yr, 2026/27, %/yr)
_ALLOWED_SLASH_TOKEN_RE = re.compile(
    r"^(?:£|GBP|%|kWh|m²|m2|hrs|m|bn|wk|yr|bed|adult|student|FTE|flat|1,000|20\d{2})"
    r"(?:/(?:bed|yr|wk|week|m²|m2|adult|student|FTE|flat|cohort|1,000|\d{2}|20\d{2}|GDP|capita|day|hr|kWh|unit))+$",
    re.IGNORECASE,
)

# Detects banned word slashes such as "Fee/Grant", "RAB/D.99", "GraT/Non-GraT", "PSNB/PSNFL"
_WORD_SLASH_RE = re.compile(r"[A-Za-z0-9£%²\.]+\s*/\s*[A-Za-z0-9£%²\.]+")


def load_presentation_standards(config_path: Path | str | None = None) -> Dict[str, Any]:
    """Load and return `config/presentation_standards.yaml`."""
    path = Path(config_path) if config_path is not None else DEFAULT_STANDARDS_PATH
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def format_bn_cell(
    val: float,
    is_impact: bool,
    is_structural_zero: bool = False,
    standards: Optional[Dict[str, Any]] = None,
) -> str:
    """Format a £bn macro value according to `config/presentation_standards.yaml`.

    Rules:
      - Returns "0.0" if `is_structural_zero` or `val == 0.0` (exact zero).
      - Returns "neg" if `0 < abs(val) < 0.05` (non-zero negligible flow).
      - When `is_impact=True`: returns explicit leading sign (`+1.6`, `-0.2`, `0.0`).
      - When `is_impact=False`: returns unsigned positive (`71.2`, `0.0`) or signed negative (`-5.4`).
    """
    ft = (standards or load_presentation_standards())["fiscal_tables"]
    dp = int(ft.get("macro_bn_decimal_places", 1))
    thresh = float(ft.get("nonzero_negligible_threshold_abs_bn", 0.05))
    exact_zero = str(ft.get("exact_zero_display", "0.0"))
    neg_disp = str(ft.get("nonzero_negligible_display", "neg"))

    if not math.isfinite(val):
        return "n/a"
    if is_structural_zero or val == 0.0:
        return exact_zero
    if abs(val) < thresh:
        return neg_disp
    if abs(round(val, dp)) == 0.0:
        return exact_zero

    if is_impact:
        return f"+{val:.{dp}f}" if val > 0.0 else f"-{abs(val):.{dp}f}"
    return f"{val:.{dp}f}" if val >= 0.0 else f"-{abs(val):.{dp}f}"


def format_signed_cell(val: float, dp: int = 2) -> str:
    """Format a signed decimal cell, strictly stripping '+' or '-' on zero (never '+0.00')."""
    if not math.isfinite(val):
        return "n/a"
    if abs(round(val, dp)) == 0.0:
        return f"{0.0:.{dp}f}"
    return f"+{val:.{dp}f}" if val > 0.0 else f"-{abs(val):.{dp}f}"


def format_int_cell(val: float | int) -> str:
    """Format an integer count or whole-pound level cell without repeated currency symbols."""
    return f"{int(round(float(val))):,}"


def format_pct_cell(
    val_pct: float,
    dp: int = 1,
    is_impact: bool = False,
    is_structural_zero: bool = False,
) -> str:
    """Format a percentage cell (unit stated in header, e.g. '(%)', no repeated '%' inside cell)."""
    if is_structural_zero or abs(round(val_pct, dp)) == 0.0:
        return f"{0.0:.{dp}f}"
    if is_impact:
        return f"+{val_pct:.{dp}f}" if val_pct > 0.0 else f"-{abs(val_pct):.{dp}f}"
    return f"{val_pct:.{dp}f}"


def _validate_header_text(header: str, standards: Dict[str, Any]) -> None:
    """Enforce banned header conjunctions ('&'), CBG 2026-27 labels, and word-slash bans."""
    ft = standards["fiscal_tables"]
    if "RF RDEL" in header:
        raise ValueError(f"Legacy 'RF RDEL' label banned by CBG_2026_27 in header: {header!r}")
    for banned in ft.get("banned_header_conjunctions", ["&"]):
        if banned in header:
            raise ValueError(f"Banned conjunction {banned!r} in table header: {header!r}")
    if ft.get("ban_word_slashes_in_headers", True):
        for tok in _WORD_SLASH_RE.findall(header):
            clean = tok.replace(" ", "")
            # Allow parenthetical/bracketed compound units such as (£/bed), (£/yr), (kWh/m²/yr), (2026/27), (% GDP)
            stripped = clean.strip("()[]")
            if not _ALLOWED_SLASH_TOKEN_RE.match(stripped):
                raise ValueError(
                    f"Banned word slash {tok!r} in table header {header!r}; "
                    f"use 'or'/'and' instead (only compound units such as '£/bed', 'kWh/m²/yr', '2026/27' are exempt)."
                )


def _validate_numeric_cell(cell: str, col_header: str) -> None:
    """Assert strictly one datum per numeric cell and no repeated £/bn clutter."""
    s = cell.strip()
    if s in ("—", "-", "n/a", "neg", ""):
        return
    if "RF RDEL" in s:
        raise ValueError(f"Legacy 'RF RDEL' label banned in cell: {s!r}")
    if "(" in s or ")" in s:
        raise ValueError(
            f"Multiple data / parenthetical pair detected in numeric cell {s!r} (column {col_header!r}). "
            "Enforce strictly one datum per cell."
        )
    if "/" in s:
        raise ValueError(
            f"Slash-joined values detected in numeric cell {s!r} (column {col_header!r}). "
            "Enforce strictly one datum per cell."
        )
    if "£" in s or "bn" in s.lower():
        raise ValueError(
            f"Repeated unit ('£' or 'bn') inside numeric cell {s!r} (column {col_header!r}). "
            "Place units once in the table title or column header."
        )
    if re.match(r"^[+-]0(?:\.0+)?$", s):
        raise ValueError(
            f"Signed zero {s!r} banned in numeric cell (column {col_header!r}); strip leading '+' or '-' on zero."
        )


def render_sign_convention_banner(
    unit_note: str | None = None,
    standards: Optional[Dict[str, Any]] = None,
) -> str:
    """Return the mandatory bold 1-line Sign convention banner for borrowing-impact tables."""
    std = standards or load_presentation_standards()
    unit = unit_note or std["fiscal_tables"]["macro_currency_unit"]
    return (
        f"**Sign convention:** Positive (+) increases public sector borrowing or debt; "
        f"negative (-) reduces borrowing or debt (surplus or saving). "
        f"All figures in {unit} unless stated."
    )


def render_markdown_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    numeric_cols: Iterable[int],
    is_impact_table: bool = False,
    title: Optional[str] = None,
    unit_note: Optional[str] = None,
    footnote: Optional[str] = None,
    standards: Optional[Dict[str, Any]] = None,
) -> str:
    """Render a fully validated Markdown table obeying `config/presentation_standards.yaml`.

    Parameters
    ----------
    headers:
        Column headers (must contain no '&', no word slashes, and no legacy 'RF RDEL').
    rows:
        Table rows; each row has `len(headers)` string cells. Use `"  of which: ..."` for indented sub-rows.
    numeric_cols:
        Zero-based column indices that hold numeric data (right-aligned `---:`, validated for 1 datum/cell).
    is_impact_table:
        If True, automatically emits the mandatory bold **Sign convention** banner above the table.
    title:
        Optional Markdown heading line (e.g. `### Table F1: ...`) rendered above the banner/table.
    unit_note:
        Optional custom unit string for the sign banner (defaults to `£ billion, constant 2026 prices`).
    footnote:
        Optional italicised source/provenance line rendered below the table.
    """
    std = standards or load_presentation_standards()
    num_set = set(numeric_cols)
    n_cols = len(headers)

    for h in headers:
        _validate_header_text(h, std)

    for r_idx, row in enumerate(rows):
        if len(row) != n_cols:
            raise ValueError(f"Row {r_idx} has {len(row)} cells, expected {n_cols}.")
        for c_idx, cell in enumerate(row):
            if "RF RDEL" in cell:
                raise ValueError(f"Legacy 'RF RDEL' label banned in row {r_idx} cell {c_idx}: {cell!r}")
            if c_idx in num_set:
                _validate_numeric_cell(cell, headers[c_idx])

    lines: List[str] = []
    if title:
        lines.append(title)
        lines.append("")
    if is_impact_table and std["fiscal_tables"].get("require_sign_banner_above_impact_tables", True):
        lines.append(render_sign_convention_banner(unit_note=unit_note, standards=std))
        lines.append("")

    header_line = "| " + " | ".join(headers) + " |"
    align_cells = ["---:" if i in num_set else "---" for i in range(n_cols)]
    sep_line = "|" + "|".join(align_cells) + "|"
    lines.append(header_line)
    lines.append(sep_line)

    for row in rows:
        # Preserve leading indentation ("  of which: ") while keeping clean pipe padding
        formatted_cells = [c if c.startswith("  ") else c.strip() for c in row]
        lines.append("| " + " | ".join(formatted_cells) + " |")

    if footnote:
        lines.append("")
        lines.append(footnote)

    return "\n".join(lines)


def render_prose_contract_header(config_path: Path | str | None = None) -> str:
    """Generate the auto-prepended PROSE & TABLE DRAFTING CONTRACT block from YAML (v1.2+)."""
    std = load_presentation_standards(config_path)
    ft = std["fiscal_tables"]
    pc = std["prose_contract"]
    ppr = pc["policy_paper_rounding"]
    voice = pc["authorial_voice"]
    charts = std.get("charts", {})
    anchors = "; ".join(ppr["keep_exact_statutory_anchors"])
    aliases = pc.get("display_aliases", {})
    alias_summary = ", ".join(f"{k} -> {v}" for k, v in aliases.items()) if aliases else "Portfolio A+, Portfolio B, Portfolio A"
    banned_shorthand = ", ".join(f'"{s}"' for s in pc.get("banned_shorthand_in_policy_papers", ["per yr", "/yr", "Yrs "]))

    lines = [
        "## PROSE AND TABLE DRAFTING CONTRACT (Auto-Generated from `config/presentation_standards.yaml` v"
        + str(std["version"])
        + ")",
        "",
        "> **Mandatory Drafting and Verification Rules for All Downstream Research Papers (RP) and Policy Papers (PP):**",
        f"> 1. **Fiscal Table Sign Convention (`{ft['sign_convention']}`):** Positive (`+`) increases public sector borrowing or debt; negative (`-`) reduces borrowing or debt (surplus or saving). Every borrowing-impact table (`F1`, `F2`) carries an explicit bold **Sign convention** banner. Units ({ft['macro_currency_unit']}) appear once in titles or column headers, never repeated inside numeric cells.",
        f"> 2. **Zero vs. Negligible, Subset Discipline and Cell Hygiene:** Exact structural zeros display as `{ft['exact_zero_display']}` (signed zeros `+0.0`, `+0.00`, `-0.0`, `-0.00` are banned); non-zero flows with `0 < |x| < {ft['nonzero_negligible_threshold_abs_bn']}bn` display as `{ft['nonzero_negligible_display']}`. Strictly one datum per cell; all numeric columns right-aligned (`---:`); reserve indented `{ft['of_which_row_prefix'].strip()}` strictly for additive subsets and use `Memo:` for excluded or sensitivity lines; zero `&` or word slashes in headers.",
        f"> 3. **CBG 2026-27 Budgeting Standard (`{ft['cbg_control_standard']}`):** Classify departmental budgets strictly under `RDEL`, `CDEL`, `RAME` (student-loan impairments and depreciation), and `CAME`. Legacy `RF RDEL` terminology is prohibited.",
        f"> 4. **Prose Numeracy, Complementary Rounding and Zero Inline Monospace (RP Mode vs. PP Mode):** Maximum **{pc['max_distinct_numerical_figures_per_sentence']} distinct numerical figures per sentence** across prose. Leading `+` or `-` signs are banned in prose (write \"reduces borrowing by £1.6 billion\" or \"surplus of £0.2 billion\"). Use `{pc['numeric_range_connector_in_prose']}` for numeric ranges and `{pc['replace_ampersand_in_prose']}` instead of `&`. Complementary `.5%` shares must sum cleanly to 100% (retain 1 d.p., e.g. 53.5% and 46.5%, never 54% and 47%). In **Policy Papers (`PP-*`)**, inline monospace backticks are banned (use plain-English display aliases: {alias_summary}) and shorthand ({banned_shorthand}) is prohibited; round prose macro £bn to {ppr['macro_bn']}, modelled percentages to {ppr['modelled_percentages']}, and per-person or per-bed figures to {ppr['per_person_or_bed']}, while preserving exact statutory anchors ({anchors}) and keeping all PP tables at exact locked model values for 1:1 CTRL-F reconciliation into RPs.",
        f"> 5. **Mandatory Cross-Basis Footnotes, OBR Headroom Anchors and Verbatim Notice:** Whenever both DfE FReM RAB and ONS D.99 capital transfer appear, or pre-tax standalone PSNW and consolidated post-tax PSNW appear, add an explicit reconciliation footnote. Whenever fiscal-rule headroom is cited, anchor explicitly to the OBR October 2026 £15.0 billion Stability Rule headroom and £24.0 billion Investment Rule headroom. Every RP and PP must include the verbatim Independent Commission Notice.",
        f"> 6. **Authorial Voice, Non-Partisan Guardrail and Dual-Ledger Firewall (`{voice['mode']}`):** Prefer \"{voice['preferred_framing']}\"; avoid \"{voice['avoid_framing']}\". Political-party attribution tables are prohibited (`ban_political_party_attribution_tables: true`); map scrutiny strictly to neutral analytical lenses. Enforce **{pc['dual_ledger_firewall']}** across all primary funding scorecards.",
        f"> 7. **Dual-Output Visuals Standard:** Produce every chart in dual mode—exact locked JSON specs (`ppX_charts_spec.json` for Astro/MDX Chart.js) plus {charts.get('dpi', 300)} DPI static PNGs on plain `{charts.get('background_hex', '#FFFFFF')}` backgrounds with strictly single-axis panels (zero dual-axis charts) using the UK Government Analysis Function accessible palette.",
        "",
    ]
    return "\n".join(lines)
