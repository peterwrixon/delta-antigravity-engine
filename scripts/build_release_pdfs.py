#!/usr/bin/env python3
"""Build Publication-Grade A4 Release PDFs for Project DELTA Pillar 2 (PP-2, RP-2) and Stage All 5 Release PDFs.

Compiles:
  - manuscripts/PP-2/PP-2.md -> outputs/release_pdfs/PP-2_Higher_Education_Policy_Paper.pdf
  - manuscripts/RP-2/RP-2.md -> outputs/release_pdfs/RP-2_Higher_Education_Research_Paper.pdf
And copies the verified 4-page Policy Brief PDFs from manuscripts/PB-2/ into outputs/release_pdfs/:
  - PB-2A_Parliamentary_and_Constituency_Briefing.pdf
  - PB-2B_Sector_Solvency_and_OfS_2026_63_Consultation.pdf
  - PB-2C_Fiscal_Rules_Public_Accounting_and_S11001_Capital_Delivery.pdf

Uses CSS Paged Media (`@page { size: A4 portrait; }`) via WeasyPrint when installed, falling back
cleanly to headless Google Chrome with zero external network dependencies.
"""

from __future__ import annotations

import argparse
import base64
import html
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent.parent
PB1_DIR = ROOT / "manuscripts" / "PB-1"
PB2_DIR = ROOT / "manuscripts" / "PB-2"
PB3_DIR = ROOT / "manuscripts" / "PB-3"
PB4_DIR = ROOT / "manuscripts" / "PB-4"
EX1_DIR = ROOT / "manuscripts" / "EX-1"
EX4_DIR = ROOT / "manuscripts" / "EX-4"
MN2_MD = ROOT / "manuscripts" / "MN-2" / "MN-2_Open_Methodological_Note_ESA2010_Student_Loans.md"
PP1_MD = ROOT / "manuscripts" / "PP-1" / "PP-1.md"
RP1_MD = ROOT / "manuscripts" / "RP-1" / "RP-1.md"
PP2_MD = ROOT / "manuscripts" / "PP-2" / "PP-2.md"
RP2_MD = ROOT / "manuscripts" / "RP-2" / "RP-2.md"
PP3_MD = ROOT / "manuscripts" / "PP-3" / "PP-3.md"
RP3_MD = ROOT / "manuscripts" / "RP-3" / "RP-3.md"
RP4_MD = ROOT / "manuscripts" / "RP-4" / "RP-4.md"
RELEASE_DIR = ROOT / "outputs" / "release_pdfs"
CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

PB1_SPECS = [
    (
        "pb_1a_parliamentary_constituency_and_local_government_briefing.md",
        "PB-1A_Parliamentary_Constituency_and_Local_Government_Briefing.pdf",
        "Project DELTA Policy Brief 1A — Parliamentary, Constituency and Local Government Briefing (Model v0.6.0)",
        "Project DELTA Policy Brief 1A — Parliamentary and Constituency Briefing (Document Suite v1.1; Model v0.6.0)",
    ),
    (
        "pb_1b_delivery_local_government_and_third_sector_briefing.md",
        "PB-1B_Delivery_Local_Government_and_Third_Sector_Briefing.pdf",
        "Project DELTA Policy Brief 1B — Delivery, Local Government and Third Sector Briefing (Model v0.6.0)",
        "Project DELTA Policy Brief 1B — Delivery, Local Government and Third Sector (Document Suite v1.1; Model v0.6.0)",
    ),
    (
        "pb_1c_hm_treasury_obr_and_fiscal_governance_briefing.md",
        "PB-1C_HMT_OBR_and_Fiscal_Governance_Briefing.pdf",
        "Project DELTA Policy Brief 1C — HM Treasury, OBR and Fiscal Governance Briefing (Model v0.6.0)",
        "Project DELTA Policy Brief 1C — HMT, OBR and Fiscal Governance Briefing (Document Suite v1.1; Model v0.6.0)",
    ),
    (
        "pb_1d_public_working_family_and_household_overview.md",
        "PB-1D_Public_Working_Family_and_Household_Overview.pdf",
        "Project DELTA Policy Brief 1D — Public, Working Family and Household Overview (Model v0.6.0)",
        "Project DELTA Policy Brief 1D — Public, Working Family and Household Overview (Document Suite v1.1; Model v0.6.0)",
    ),
]
PB_FILES = [
    "PB-2A_Parliamentary_and_Constituency_Briefing.pdf",
    "PB-2B_Sector_Solvency_and_OfS_2026_63_Consultation.pdf",
    "PB-2C_Fiscal_Rules_Public_Accounting_and_S11001_Capital_Delivery.pdf",
    "PB-2D_Public_Student_and_Family_Overview.pdf",
]
PB3_FILES = [
    "PB-3A_Parliamentary_Constituency_and_Local_Government_Briefing.pdf",
    "PB-3B_Prudential_Lending_and_Regulatory_Clearance_Briefing.pdf",
    "PB-3C_Fiscal_Rules_Public_Accounting_and_Green_Book_Delivery.pdf",
    "PB-3D_A_Better_Mortgage_Safety_Net_Homeowner_Brief.pdf",
]
PB4_SPECS = [
    (
        "pb_4a_parliamentary_and_political_economy_brief.md",
        "PB-4A_Parliamentary_and_Political_Economy_Brief.pdf",
        "Project DELTA Policy Brief 4A — Parliamentary and Political Economy Brief (Model v0.6.0)",
        "Project DELTA Policy Brief 4A — Parliamentary and Political Economy (Document Suite v1.1; Model v0.6.0)",
    ),
    (
        "pb_4b_hmt_obr_hmrc_and_dmo_technical_brief.md",
        "PB-4B_HMT_OBR_HMRC_and_DMO_Technical_Brief.pdf",
        "Project DELTA Policy Brief 4B — HMT, OBR, HMRC and DMO Technical Brief (Model v0.6.0)",
        "Project DELTA Policy Brief 4B — HMT, OBR, HMRC and DMO Technical Brief (Document Suite v1.1; Model v0.6.0)",
    ),
]
EX1_SPECS = [
    (
        "project_delta_visual_explainer_ex_1_1.md",
        "EX-1-1_The_Physical_Floor_and_Delivery_Neutrality.pdf",
        "Project DELTA Visual Explainer EX-1-1 — The Physical Floor and Delivery Neutrality (Model v0.6.0)",
        "Project DELTA Visual Explainer EX-1-1 — The Physical Floor and Delivery Neutrality (Document Suite v1.1; Model v0.6.0)",
    ),
    (
        "project_delta_visual_explainer_ex_1_2.md",
        "EX-1-2_19C_Warm_Homes_Meter_Matching_and_Fair_Landlords.pdf",
        "Project DELTA Visual Explainer EX-1-2 — 19°C Warm Homes, Meter Matching and Fair Landlords (Model v0.6.0)",
        "Project DELTA Visual Explainer EX-1-2 — 19°C Warm Homes and Fair Landlords (Document Suite v1.1; Model v0.6.0)",
    ),
    (
        "project_delta_visual_explainer_ex_1_3.md",
        "EX-1-3_48_Hour_Entry_Smooth_Pay_and_Ending_the_Debt_Trap.pdf",
        "Project DELTA Visual Explainer EX-1-3 — 48-Hour Entry, Smooth Pay and Ending the Debt Trap (Model v0.6.0)",
        "Project DELTA Visual Explainer EX-1-3 — 48-Hour Entry and Ending the Debt Trap (Document Suite v1.1; Model v0.6.0)",
    ),
    (
        "project_delta_visual_explainer_ex_1_4.md",
        "EX-1-4_48_Hour_Right_to_Repair_and_Circular_Appliances.pdf",
        "Project DELTA Visual Explainer EX-1-4 — 48-Hour Right-to-Repair and Circular Appliances (Model v0.6.0)",
        "Project DELTA Visual Explainer EX-1-4 — 48-Hour Right-to-Repair and Circular Appliances (Document Suite v1.1; Model v0.6.0)",
    ),
    (
        "project_delta_visual_explainer_ex_1_5.md",
        "EX-1-5_Cognitive_Headspace_Voluntary_Library_Hubs_and_Reclaimed_Time.pdf",
        "Project DELTA Visual Explainer EX-1-5 — Cognitive Headspace, Voluntary Library Hubs and Reclaimed Time (Model v0.6.0)",
        "Project DELTA Visual Explainer EX-1-5 — Voluntary Library Hubs and Reclaimed Time (Document Suite v1.1; Model v0.6.0)",
    ),
]
EX4_SPEC = (
    "ex_4_1_who_pays_and_how_the_books_balance_explainer.md",
    "EX-4-1_Who_Pays_and_How_the_Books_Balance_Explainer.pdf",
    "Project DELTA Visual Explainer EX-4-1 — Who Pays and How the Books Balance (Model v0.6.0)",
    "Project DELTA Visual Explainer EX-4-1 — Who Pays and How the Books Balance (Document Suite v1.1; Model v0.6.0)",
)


def _latex_to_html(expr: str) -> str:
    """Convert common inline/display LaTeX expressions into clean, readable HTML+Unicode math."""
    s = expr.strip()
    # Clean degree Celsius and blackboard-bold E before general stripping
    s = re.sub(r"\^?\{\s*\\circ\s*\}\s*(?:\\text\{C\}|C)", "°C", s)
    s = re.sub(r"\^\\circ\s*(?:\\text\{C\}|C)", "°C", s)
    s = re.sub(r"\\mathbb\{E\}", "𝔼", s)
    # Strip \text{...}, \mathrm{...}, \mathbf{...}, \mathcal{...} BEFORE \frac (run twice to clear nested braces)
    for _ in range(2):
        for cmd in (r"\\text", r"\\mathrm", r"\\mathbf", r"\\mathcal", r"\\operatorname"):
            s = re.sub(cmd + r"\{([^{}]+)\}", r"\1", s)
    s = re.sub(r"\\tilde\{([^{}]+)\}", lambda m: m.group(1) + "\u0303", s)
    s = re.sub(r"\\bar\{([^{}]+)\}", lambda m: m.group(1) + "\u0304", s)

    def _extract_brace_group(text: str, open_idx: int) -> Tuple[str, int] | None:
        if open_idx >= len(text) or text[open_idx] != "{":
            return None
        depth = 0
        for idx in range(open_idx, len(text)):
            if text[idx] == "{":
                depth += 1
            elif text[idx] == "}":
                depth -= 1
                if depth == 0:
                    return text[open_idx + 1 : idx], idx + 1
        return None

    # Replace \frac{a}{b} iteratively with balanced-brace extraction (supports nested ^{...} / _{...})
    for _ in range(8):
        pos = s.find("\\frac{")
        if pos == -1:
            break
        num_parsed = _extract_brace_group(s, pos + len("\\frac"))
        if num_parsed is None:
            break
        num, next_idx = num_parsed
        den_parsed = _extract_brace_group(s, next_idx)
        if den_parsed is None:
            break
        den, end_idx = den_parsed
        s = s[:pos] + f"({num}) / ({den})" + s[end_idx:]

    # Handle \begin{cases} ... \end{cases} cleanly as stacked piecewise clauses
    def _cases_repl(m: re.Match[str]) -> str:
        inner = m.group(1).strip()
        rows = [r.strip() for r in re.split(r"\\\\", inner) if r.strip()]
        formatted = " ;  ".join(r.replace("&", " ") for r in rows)
        return "{ " + formatted + " }"

    s = re.sub(r"\\begin\{cases\}(.*?)\\end\{cases\}", _cases_repl, s, flags=re.DOTALL)

    # Common LaTeX symbols -> crisp Unicode
    replacements = [
        (r"\\qquad", "    "),
        (r"\\quad", "  "),
        (r"\\!", ""),
        (r"\\,", " "),
        (r"\\;", " "),
        (r"\\:", " "),
        (r"\\left", ""),
        (r"\\right", ""),
        (r"\\big[lrm]?\b", ""),
        (r"\\Big[lrm]?\b", ""),
        (r"\\forall\b", "∀"),
        (r"\\ne\b", "≠"),
        (r"\\circ", "°"),
        (r"\\\{", "{"),
        (r"\\\}", "}"),
        (r"\\lvert", "|"),
        (r"\\rvert", "|"),
        (r"\\vert\b", "|"),
        (r"\\dots", "…"),
        (r"\\cdots", "⋯"),
        (r"\\sim\b", "≈"),
        (r"\\eta", "η"),
        (r"\\sum", "∑"),
        (r"\\prod", "∏"),
        (r"\\cdot", "·"),
        (r"\\times", "×"),
        (r"\\equiv", "≡"),
        (r"\\approx", "≈"),
        (r"\\leq", "≤"),
        (r"\\le\b", "≤"),
        (r"\\geq", "≥"),
        (r"\\ge\b", "≥"),
        (r"\\neq", "≠"),
        (r"\\pm", "±"),
        (r"\\to\b", "→"),
        (r"\\rightarrow", "→"),
        (r"\\in\b", "∈"),
        (r"\\max\b", "max"),
        (r"\\min\b", "min"),
        (r"\\ln\b", "ln"),
        (r"\\exp\b", "exp"),
        (r"\\sigma", "σ"),
        (r"\\rho", "ρ"),
        (r"\\mu", "μ"),
        (r"\\alpha", "α"),
        (r"\\beta", "β"),
        (r"\\gamma", "γ"),
        (r"\\delta", "δ"),
        (r"\\Delta", "Δ"),
        (r"\\varepsilon", "ε"),
        (r"\\epsilon", "ε"),
        (r"\\theta", "θ"),
        (r"\\lambda", "λ"),
        (r"\\pi", "π"),
        (r"\\tau", "τ"),
        (r"\\phi", "φ"),
        (r"\\Phi", "Φ"),
        (r"\\psi", "ψ"),
        (r"\\omega", "ω"),
        (r"\\Omega", "Ω"),
        (r"\\infty", "∞"),
        (r"\\%", "%"),
        (r"\\_", "_"),
        (r"\\&", "&"),
    ]
    for pat, rep in replacements:
        s = re.sub(pat, rep, s)

    escaped = html.escape(s, quote=False)
    # Superscripts and subscripts: ^{...}, _{...}, ^x, _x
    escaped = re.sub(r"\^\{([^{}]+)\}", r"<sup>\1</sup>", escaped)
    escaped = re.sub(r"_\{([^{}]+)\}", r"<sub>\1</sub>", escaped)
    escaped = re.sub(r"\^([A-Za-z0-9+\-]+)", r"<sup>\1</sup>", escaped)
    escaped = re.sub(r"_([A-Za-z0-9]+)", r"<sub>\1</sub>", escaped)
    # Clean any stray LaTeX braces that are NOT set braces around commas/ellipses
    escaped = re.sub(r"\{([A-Za-z0-9_]+)\}", r"\1", escaped)
    return f'<span class="math-expr">{escaped}</span>'


def _inline_md(text: str) -> str:
    """Convert inline Markdown (code, math, bold, italic, links) to safe HTML."""
    tokens: List[str] = []

    def _stash(fragment: str) -> str:
        idx = len(tokens)
        tokens.append(fragment)
        return f"\x00TOK{idx}\x00"

    # 1. Stash inline code (`...`)
    def _code_repl(m: re.Match[str]) -> str:
        return _stash(f"<code>{html.escape(m.group(1), quote=False)}</code>")

    work = re.sub(r"`([^`]+)`", _code_repl, text)

    # 2. Stash inline LaTeX math ($...$) where not currency (£ or digits immediately after $)
    def _math_repl(m: re.Match[str]) -> str:
        return _stash(_latex_to_html(m.group(1)))

    work = re.sub(r"(?<!\\)\$(?!\s)([^$\n]+?)(?<!\s)\$", _math_repl, work)

    # 3. Stash Markdown links [label](url)
    def _link_repl(m: re.Match[str]) -> str:
        lbl = html.escape(m.group(1), quote=False)
        href = html.escape(m.group(2), quote=True)
        return _stash(f'<a href="{href}">{lbl}</a>')

    work = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", _link_repl, work)

    # 3b. Stash safe inline <sub>...</sub> and <sup>...</sup> tags
    def _sub_sup_repl(m: re.Match[str]) -> str:
        tag = m.group(1).lower()
        inner = html.escape(m.group(2), quote=False)
        return _stash(f"<{tag}>{inner}</{tag}>")

    work = re.sub(r"<(sub|sup)>([^<]+)</\1>", _sub_sup_repl, work, flags=re.I)

    # 3c. Stash safe <span class="para-num">...</span> anchors
    def _para_num_repl(m: re.Match[str]) -> str:
        inner = html.escape(m.group(1), quote=False)
        return _stash(f'<span class="para-num">{inner}</span>')

    work = re.sub(r'<span class="para-num">([^<]+)</span>', _para_num_repl, work)

    # 4. Escape remaining HTML and apply bold / italic
    escaped = html.escape(work, quote=False)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", escaped)

    # 5. Restore stashed HTML fragments
    for idx, frag in enumerate(tokens):
        escaped = escaped.replace(f"\x00TOK{idx}\x00", frag)
    return escaped


def _img_to_data_uri(img_path: Path) -> str:
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _parse_pipe_row(line: str) -> List[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def markdown_to_html_body(md_path: Path) -> str:
    """Parse long-form Project DELTA Policy/Research Paper Markdown into semantic HTML."""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    out: List[str] = []
    i = 0
    n = len(lines)
    seen_first_h2 = False

    while i < n:
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue

        # Horizontal rule
        if stripped == "---":
            out.append('<hr class="section-rule" />')
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            code_lines: List[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            out.append(f'<pre class="code-block"><code>{html.escape(chr(10).join(code_lines), quote=False)}</code></pre>')
            continue

        # Display math block ($$...$$ single-line or multi-line)
        if stripped.startswith("$$"):
            if stripped.endswith("$$") and len(stripped) > 4:
                expr = stripped[2:-2].strip()
                i += 1
            else:
                math_lines: List[str] = []
                if len(stripped) > 2:
                    math_lines.append(stripped[2:])
                i += 1
                while i < n and not lines[i].strip().endswith("$$"):
                    math_lines.append(lines[i].strip())
                    i += 1
                if i < n:
                    end_part = lines[i].strip()[:-2].strip()
                    if end_part:
                        math_lines.append(end_part)
                    i += 1
                expr = " ".join(math_lines).strip()
            out.append(f'<div class="math-block">{_latex_to_html(expr)}</div>')
            continue

        # Headings H1–H4
        m_h = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m_h:
            level = len(m_h.group(1))
            title_html = _inline_md(m_h.group(2).strip())
            if level == 2:
                seen_first_h2 = True
            cls = {1: "doc-title", 2: "sec-heading", 3: "sub-heading", 4: "subsub-heading"}[level]
            out.append(f'<h{level} class="{cls}">{title_html}</h{level}>')
            i += 1
            continue

        # Blockquote
        if stripped.startswith("> ") or stripped == ">":
            bq_lines: List[str] = []
            while i < n and (lines[i].strip().startswith("> ") or lines[i].strip() == ">"):
                raw_bq = lines[i].rstrip()
                bq_lines.append(raw_bq[2:] if raw_bq.startswith("> ") else raw_bq[1:])
                i += 1
            # Preserve explicit Markdown line breaks ('  ') and blank '>' paragraph breaks inside blockquotes
            parts: List[str] = []
            for bl in bq_lines:
                if bl.strip() == "":
                    if parts and not parts[-1].endswith("<br /><br />"):
                        parts.append("<br /><br />")
                elif bl.endswith("  "):
                    sep = "" if (not parts or parts[-1].endswith("<br />")) else " "
                    parts.append(sep + _inline_md(bl.strip()) + "<br />")
                else:
                    sep = "" if (not parts or parts[-1].endswith("<br />")) else " "
                    parts.append(sep + _inline_md(bl.strip()))
            bq_html = "".join(parts)
            cls = "commission-notice" if "Independent Commission Notice" in bq_html else "callout-box"
            out.append(f'<blockquote class="{cls}">{bq_html}</blockquote>')
            continue

        # Image + optional italic caption
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if m_img:
            alt_text = html.escape(m_img.group(1), quote=True)
            img_path = (md_path.parent / m_img.group(2).strip()).resolve()
            if not img_path.exists():
                raise FileNotFoundError(f"Chart image not found for {md_path.name}: {img_path}")
            data_uri = _img_to_data_uri(img_path)
            caption_html = ""
            j = i + 1
            while j < n and not lines[j].strip():
                j += 1
            if j < n and lines[j].strip().startswith("*Figure ") and lines[j].strip().endswith("*"):
                caption_html = f'<figcaption>{_inline_md(lines[j].strip()[1:-1])}</figcaption>'
                i = j + 1
            else:
                i += 1
            out.append(f'<figure class="chart-figure"><img src="{data_uri}" alt="{alt_text}" />{caption_html}</figure>')
            continue

        # Markdown pipe table
        if stripped.startswith("|") and i + 1 < n and lines[i + 1].strip().startswith("|") and "---" in lines[i + 1]:
            headers = _parse_pipe_row(lines[i])
            align_cells = _parse_pipe_row(lines[i + 1])
            aligns: List[str] = []
            for ac in align_cells:
                if ac.endswith(":") and not ac.startswith(":"):
                    aligns.append("right")
                elif ac.startswith(":") and ac.endswith(":"):
                    aligns.append("center")
                else:
                    aligns.append("left")
            i += 2
            body_rows: List[Tuple[List[str], bool, bool, bool]] = []
            while i < n and lines[i].strip().startswith("|"):
                raw_line = lines[i]
                first_raw = raw_line.strip().lstrip("|").split("|")[0]
                is_of_which = first_raw.startswith("  of which:") or first_raw.lstrip().startswith("of which:")
                cells = _parse_pipe_row(raw_line)
                is_subtotal = bool(cells) and cells[0].startswith("**") and cells[0].endswith("**")
                is_memo = bool(cells) and cells[0].startswith("Memo:")
                body_rows.append((cells, is_of_which, is_subtotal, is_memo))
                i += 1

            table_note_html = ""
            j = i
            while j < n and not lines[j].strip():
                j += 1
            if j < n and (
                lines[j].strip().startswith("*Source:")
                or lines[j].strip().startswith("*Sources:")
                or lines[j].strip().startswith("*Note:")
                or lines[j].strip().startswith("*Barnett")
            ) and lines[j].strip().endswith("*"):
                table_note_html = f'<p class="table-footnote">{_inline_md(lines[j].strip()[1:-1])}</p>'
                i = j + 1

            ncols = len(headers)
            max_cell_len = max((len(c) for row_t in body_rows for c in row_t[0]), default=0)
            if ncols >= 9 and max_cell_len <= 22:
                dense_cls = " numeric-matrix-table"
            elif ncols >= 9:
                dense_cls = " ultra-compact-table"
            elif ncols >= 6:
                dense_cls = " compact-table"
            else:
                dense_cls = ""

            keep_cls = " keep-together" if len(body_rows) <= 17 else ""
            # Group short tables cleanly with their immediately preceding Table heading (+ optional sign banner)
            prefix_nodes: List[str] = []
            if keep_cls and out:
                if out[-1].startswith('<p class="sign-banner">'):
                    prefix_nodes.insert(0, out.pop())
                if out and re.match(r'^<h[34] class="sub(?:sub)?-heading">Table\s+', out[-1]):
                    prefix_nodes.insert(0, out.pop())

            tbl = [f'<div class="table-wrap{keep_cls}">']
            tbl.extend(prefix_nodes)
            tbl.append(f'<table class="data-table{dense_cls}"><thead><tr>')
            for h_idx, h_cell in enumerate(headers):
                al = aligns[h_idx] if h_idx < len(aligns) else "left"
                tbl.append(f'<th class="align-{al}">{_inline_md(h_cell)}</th>')
            tbl.append("</tr></thead><tbody>")
            for cells, is_of_which, is_subtotal, is_memo in body_rows:
                row_cls: List[str] = []
                if is_of_which:
                    row_cls.append("row-of-which")
                if is_subtotal:
                    row_cls.append("row-subtotal")
                if is_memo:
                    row_cls.append("row-memo")
                cls_attr = f' class="{" ".join(row_cls)}"' if row_cls else ""
                tbl.append(f"<tr{cls_attr}>")
                for c_idx, cell in enumerate(cells):
                    al = aligns[c_idx] if c_idx < len(aligns) else "left"
                    tbl.append(f'<td class="align-{al}">{_inline_md(cell)}</td>')
                tbl.append("</tr>")
            tbl.append("</tbody></table>")
            if table_note_html:
                tbl.append(table_note_html)
            tbl.append("</div>")
            out.append("".join(tbl))
            continue

        # Unordered list (allow single blank line between list items)
        if stripped.startswith("* ") or stripped.startswith("- "):
            items: List[str] = []
            while i < n:
                cur_s = lines[i].strip()
                if cur_s.startswith("* ") or cur_s.startswith("- "):
                    items.append(f"<li>{_inline_md(cur_s[2:])}</li>")
                    i += 1
                elif not cur_s and i + 1 < n and (lines[i + 1].strip().startswith("* ") or lines[i + 1].strip().startswith("- ")):
                    i += 1
                else:
                    break
            out.append(f'<ul>{"".join(items)}</ul>')
            continue

        # Ordered list (preserve start number and allow single blank line between items)
        m_ol = re.match(r"^(\d+)\.\s+", stripped)
        if m_ol:
            start_num = int(m_ol.group(1))
            items = []
            while i < n:
                cur_s = lines[i].strip()
                if re.match(r"^\d+\.\s+", cur_s):
                    item_txt = re.sub(r"^\d+\.\s+", "", cur_s)
                    items.append(f"<li>{_inline_md(item_txt)}</li>")
                    i += 1
                elif not cur_s and i + 1 < n and re.match(r"^\d+\.\s+", lines[i + 1].strip()):
                    i += 1
                else:
                    break
            start_attr = f' start="{start_num}"' if start_num != 1 else ""
            out.append(f'<ol{start_attr}>{"".join(items)}</ol>')
            continue

        # Paragraph
        para_lines: List[str] = []
        while i < n:
            cur = lines[i]
            cur_s = cur.strip()
            if (
                not cur_s
                or cur_s == "---"
                or cur_s.startswith("#")
                or cur_s.startswith("> ")
                or cur_s.startswith("* ")
                or cur_s.startswith("- ")
                or cur_s.startswith("|")
                or cur_s.startswith("```")
                or cur_s.startswith("$$")
                or re.match(r"^\d+\.\s+", cur_s)
                or re.match(r"^!\[", cur_s)
            ):
                break
            para_lines.append(cur)
            i += 1

        if not seen_first_h2 and len(para_lines) >= 2 and para_lines[0].strip().startswith("**"):
            meta_html = "<br />".join(_inline_md(pl.strip()) for pl in para_lines)
            out.append(f'<p class="meta-block">{meta_html}</p>')
        elif len(para_lines) == 1 and para_lines[0].strip().startswith("**Sign convention:**"):
            out.append(f'<p class="sign-banner">{_inline_md(para_lines[0].strip())}</p>')
        else:
            para_html = " ".join(_inline_md(pl.strip()) for pl in para_lines)
            out.append(f"<p>{para_html}</p>")

    return "\n".join(out)


def build_paper_css(footer_label: str, body_pt: float = 10.2, header_label: str = "") -> str:
    from pdf_postprocess import FOOTER_TEXT  # type: ignore

    css_footer = FOOTER_TEXT.replace("\\", "\\\\").replace('"', '\\"')
    css_header = (header_label or "Project DELTA").replace("\\", "\\\\").replace('"', '\\"')
    return f"""
@page {{
  size: A4 portrait;
  margin: 16mm 15mm 17mm 15mm;
  @top-left {{
    content: "{css_header}";
    font-family: "Arial", "Liberation Sans", "Helvetica Neue", sans-serif;
    font-size: 8.0pt;
    color: #505A5F;
  }}
  @bottom-left {{
    content: "{css_footer}";
    font-family: "Arial", "Liberation Sans", "Helvetica Neue", sans-serif;
    font-size: 8.0pt;
    color: #505A5F;
  }}
  @bottom-right {{
    content: "Page " counter(page) " of " counter(pages);
    font-family: "Arial", "Liberation Sans", "Helvetica Neue", sans-serif;
    font-size: 8.0pt;
    color: #505A5F;
  }}
}}
@page :first {{
  @top-left {{ content: none; }}
  @top-right {{ content: none; }}
}}
.running-footer {{
  display: none;
  font-family: "Arial", "Liberation Sans", "Helvetica Neue", sans-serif;
  font-size: 8.0pt;
  color: #505A5F;
}}
.brand-bar {{
  font-family: "Arial", "Liberation Sans", "Helvetica Neue", sans-serif;
  font-size: 8.0pt;
  line-height: 1.15;
  color: #334155;
  border-bottom: 0.75px solid #CBD5E1;
  padding-bottom: 2.5pt;
  margin: 0 0 6pt 0;
}}
.brand-bar a {{ color: #12436D; text-decoration: none; }}
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  padding: 0;
  background: #FFFFFF;
  font-family: "Arial", "Liberation Sans", "Helvetica Neue", sans-serif;
  font-size: {body_pt:.1f}pt;
  line-height: 1.38;
  color: #1A1F24;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}}
h1.doc-title {{
  font-size: 16.5pt;
  line-height: 1.20;
  color: #12436D;
  margin: 0 0 6pt 0;
}}
h2.sec-heading {{
  font-size: 12.6pt;
  line-height: 1.24;
  color: #12436D;
  border-bottom: 1.5px solid #12436D;
  padding-bottom: 2pt;
  margin: 14pt 0 6pt 0;
  break-after: avoid;
  page-break-after: avoid;
}}
h3.sub-heading {{
  font-size: 10.8pt;
  line-height: 1.26;
  color: #12436D;
  margin: 10pt 0 4pt 0;
  break-after: avoid;
  page-break-after: avoid;
}}
h4.subsub-heading {{
  font-size: 10.0pt;
  line-height: 1.26;
  color: #284B63;
  margin: 8pt 0 3pt 0;
  break-after: avoid;
  page-break-after: avoid;
}}
p {{ margin: 0 0 6pt 0; orphans: 2; widows: 2; }}
ul, ol {{ margin: 0 0 6pt 0; padding-left: 16pt; }}
li {{ margin-bottom: 3.2pt; }}
.meta-block {{
  font-size: 8.8pt;
  line-height: 1.35;
  color: #334155;
  background: #F8FAFC;
  border: 0.75px solid #CBD5E1;
  border-radius: 3pt;
  padding: 6pt 8pt;
  margin: 0 0 8pt 0;
}}
blockquote.commission-notice, blockquote.callout-box {{
  background: #F4F7FA;
  border-left: 3.5px solid #12436D;
  padding: 6pt 9pt;
  margin: 6pt 0 8pt 0;
  font-size: 9.0pt;
  line-height: 1.34;
  break-inside: avoid;
  page-break-inside: avoid;
}}
blockquote.callout-box {{
  background: #F1F8F7;
  border-left-color: #28A197;
}}
hr.section-rule {{
  border: 0;
  border-top: 0.75px solid #CBD5E1;
  margin: 10pt 0;
}}
code {{
  font-family: "Menlo", "Consolas", monospace;
  font-size: 8.6pt;
  background: #F1F5F9;
  padding: 0.5pt 2.5pt;
  border-radius: 2pt;
}}
pre.code-block {{
  background: #F8FAFC;
  border: 0.75px solid #CBD5E1;
  padding: 6pt 8pt;
  font-size: 8.2pt;
  line-height: 1.32;
  white-space: pre-wrap;
  break-inside: avoid;
}}
.math-block {{
  background: #F8FAFC;
  border-left: 2.5px solid #28A197;
  padding: 5pt 9pt;
  margin: 6pt 0 8pt 0;
  font-family: "Georgia", "Times New Roman", serif;
  font-size: 9.5pt;
  text-align: center;
  break-inside: avoid;
}}
.math-expr {{
  font-family: "Georgia", "Times New Roman", serif;
}}
.sign-banner {{
  background: #EDF4F8;
  border-left: 3px solid #12436D;
  padding: 4pt 7pt;
  margin: 4pt 0 4pt 0;
  font-size: 8.5pt;
  break-inside: avoid;
  page-break-inside: avoid;
  break-after: avoid;
  page-break-after: avoid;
}}
.table-wrap {{
  margin: 5pt 0 8pt 0;
}}
.table-wrap.keep-together {{
  break-inside: avoid;
  page-break-inside: avoid;
}}
table.data-table {{
  width: 100%;
  border-collapse: collapse;
  font-size: 8.4pt;
  line-height: 1.24;
  table-layout: auto;
}}
table.data-table.compact-table {{
  font-size: 7.9pt;
  line-height: 1.22;
}}
table.data-table.numeric-matrix-table {{
  font-size: 8.3pt;
  line-height: 1.32;
}}
table.data-table.numeric-matrix-table th {{
  padding: 4.5pt 4pt;
}}
table.data-table.numeric-matrix-table td {{
  padding: 4.2pt 4pt;
}}
table.data-table.ultra-compact-table {{
  font-size: 7.0pt;
  line-height: 1.18;
}}
table.data-table thead {{ display: table-header-group; }}
table.data-table tr {{ break-inside: avoid; page-break-inside: avoid; }}
table.data-table th {{
  background: #12436D;
  color: #FFFFFF;
  font-weight: 700;
  padding: 3.5pt 4pt;
  border-bottom: 1.2px solid #0B2E4D;
  vertical-align: bottom;
  hyphens: none;
  -webkit-hyphens: none;
}}
table.data-table th code {{
  background: rgba(255, 255, 255, 0.18);
  color: #FFFFFF;
}}
table.data-table td {{
  padding: 3pt 4pt;
  border-bottom: 0.5px solid #D5DCE0;
  vertical-align: top;
  overflow-wrap: break-word;
  hyphens: none;
  -webkit-hyphens: none;
}}
table.data-table tbody tr:nth-child(even) {{ background: #F8FAFC; }}
table.data-table tr.row-subtotal td {{
  background: #E8F1F6;
  font-weight: 700;
  border-top: 0.9px solid #12436D;
  border-bottom: 0.9px solid #12436D;
}}
table.data-table tr.row-of-which td:first-child {{
  padding-left: 12pt;
  font-style: italic;
  color: #334155;
}}
table.data-table tr.row-memo td {{
  background: #FEF9F3;
  font-style: italic;
  color: #475569;
}}
th.align-left, td.align-left {{ text-align: left; }}
th.align-right, td.align-right {{ text-align: right; font-variant-numeric: tabular-nums; }}
th.align-center, td.align-center {{ text-align: center; }}
.table-footnote {{
  font-size: 7.8pt;
  line-height: 1.28;
  color: #505A5F;
  font-style: italic;
  margin: 3.5pt 0 0 0;
}}
figure.chart-figure {{
  margin: 7pt 0 9pt 0;
  padding: 4pt;
  border: 0.5px solid #E2E8F0;
  background: #FFFFFF;
  break-inside: avoid;
  page-break-inside: avoid;
  text-align: center;
}}
figure.chart-figure img {{
  display: block;
  width: 100%;
  max-height: 220mm;
  height: auto;
  margin: 0 auto;
  object-fit: contain;
}}
figure.chart-figure figcaption {{
  font-size: 8.2pt;
  line-height: 1.28;
  color: #475569;
  font-style: italic;
  text-align: left;
  margin-top: 4pt;
}}
a {{ color: #12436D; text-decoration: none; }}
.para-num {{
  display: inline-block;
  color: #64748b;
  font-size: 7.8pt;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  margin-right: 4.5pt;
  vertical-align: baseline;
}}
"""


def render_pdf(html_content: str, pdf_path: Path) -> str:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    from pdf_postprocess import assert_clean_rendered_html  # type: ignore

    assert_clean_rendered_html(html_content, pdf_path.name)
    try:
        import weasyprint  # type: ignore

        weasyprint.HTML(string=html_content, base_url=str(ROOT)).write_pdf(str(pdf_path))
        return "weasyprint"
    except Exception:
        pass

    if not CHROME_BIN.exists():
        raise FileNotFoundError(f"Neither weasyprint nor Google Chrome found at {CHROME_BIN}")
    with tempfile.TemporaryDirectory(prefix="delta_paper_pdf_") as tmpdir:
        html_file = Path(tmpdir) / "paper.html"
        profile_dir = Path(tmpdir) / "chrome_profile"
        profile_dir.mkdir(parents=True, exist_ok=True)
        html_file.write_text(html_content, encoding="utf-8")
        cmd = [
            str(CHROME_BIN),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-crash-reporter",
            f"--user-data-dir={profile_dir}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_file.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0 or not pdf_path.exists():
            raise RuntimeError(f"Chrome PDF print failed ({res.returncode}): {res.stderr.strip()}")
    return "chrome"


def _derive_doc_header(title: str) -> str:
    m = re.search(r"(Research Paper|Policy Paper|Methodological Note)\s+([A-Z0-9-]+)\s*[—-]\s*(.*?)(?:\s*\(|$)", title)
    if m:
        kind, code, short = m.group(1), m.group(2), m.group(3).strip()
        prefix = {"Research Paper": "RP", "Policy Paper": "PP", "Methodological Note": "MN"}[kind]
        doc_code = code if code.startswith(("RP-", "PP-", "MN-")) else f"{prefix}-{code}"
        if len(short) > 54:
            short = short[:51].rstrip() + "…"
        return f"Project DELTA  |  {doc_code} — {short}"
    return "Project DELTA"


def build_paper_pdf(
    md_path: Path,
    pdf_path: Path,
    title: str,
    footer_label: str,
    body_pt: float,
    extra_css: str = "",
) -> None:
    from pdf_postprocess import (  # type: ignore
        BRAND_BAR_HTML,
        RUNNING_FOOTER_HTML,
        assert_clean_rendered_html,
        stamp_footer_links,
    )

    body_html = markdown_to_html_body(md_path)
    header_label = _derive_doc_header(title)
    css_text = build_paper_css(footer_label, body_pt=body_pt, header_label=header_label) + ("\n" + extra_css if extra_css else "")
    doc_html = (
        f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8" />'
        f"<title>{html.escape(title)}</title><style>{css_text}</style></head>"
        f"<body>{RUNNING_FOOTER_HTML}{BRAND_BAR_HTML}{body_html}</body></html>"
    )
    assert_clean_rendered_html(doc_html, pdf_path.name)
    engine = render_pdf(doc_html, pdf_path)
    if engine != "weasyprint":
        add_pg_nums = pdf_path.name.startswith(("RP-", "PP-"))
        stamp_footer_links(pdf_path, add_page_numbers=add_pg_nums)
    print(f"[PDF] {pdf_path.relative_to(ROOT)} ({pdf_path.stat().st_size:,} bytes; engine={engine})")


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile Project DELTA Release PDFs (Pillars 2, 3 and 4).")
    parser.add_argument("--output-dir", default=str(RELEASE_DIR), help="Target release PDF directory.")
    parser.add_argument(
        "--only",
        nargs="+",
        choices=["EX-1", "PB-1", "RP-1", "PP-1", "EX-2", "MN-2", "PB-2", "PP-2", "RP-2", "PB-3", "PP-3", "RP-3", "EX-4", "PB-4", "RP-4"],
        default=["EX-2", "MN-2", "PB-2", "PP-2", "RP-2"],
        help="Targets to build/stage (default: Pillar 2 EX-2, MN-2, PB-2, PP-2, RP-2).",
    )
    args = parser.parse_args(argv)
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    targets = set(args.only)

    # 0. Pillar 1: Build and stage EX-1-1 to EX-1-5 Explainer PDFs (strictly 3 A4 pages each; primary visual on Page 1)
    if "EX-1" in targets:
        from build_explainer_pdfs import (  # type: ignore
            EXPLAINER_CSS_PATH,
            inspect_pdf_metrics,
            markdown_to_explainer_html,
            render_pdf as render_explainer_pdf,
        )

        base_css = EXPLAINER_CSS_PATH.read_text(encoding="utf-8")
        ex1_extra_css_by_file: Dict[str, str] = {
            "EX-1-1_The_Physical_Floor_and_Delivery_Neutrality.pdf": (
                "@page { margin: 10mm 12.5mm 11.5mm 12.5mm; }\n"
                "body { font-size: 8.9pt; line-height: 1.20; }\n"
                "h1 { font-size: 13.6pt; margin-bottom: 2pt; }\n"
                "h2 { font-size: 10.4pt; margin: 4.5pt 0 2.5pt 0; }\n"
                "h3 { font-size: 9.4pt; margin: 3.5pt 0 1.8pt 0; }\n"
                "p { margin: 0 0 2.8pt 0; }\n"
                "ul, ol { margin: 0 0 2.8pt 0; }\n"
                "li { margin-bottom: 1.2pt; }\n"
                "hr { margin: 3pt 0; }\n"
                "figure.chart-figure { margin: 3pt 0 3.5pt 0; padding: 3pt; }\n"
                "figure.chart-figure img { width: 100%; max-height: 122mm; height: auto; }\n"
                "blockquote.commission-notice { font-size: 7.6pt; line-height: 1.18; padding: 3pt 6pt; margin: 3.5pt 0 1pt 0; }\n"
            ),
            "EX-1-2_19C_Warm_Homes_Meter_Matching_and_Fair_Landlords.pdf": (
                "@page { margin: 10.5mm 12.5mm 12mm 12.5mm; }\n"
                "body { font-size: 9.2pt; line-height: 1.24; }\n"
                "h1 { font-size: 13.8pt; margin-bottom: 2pt; }\n"
                "h2 { font-size: 10.6pt; margin: 5.5pt 0 3pt 0; }\n"
                "h3 { font-size: 9.6pt; margin: 4.2pt 0 2pt 0; }\n"
                "p { margin: 0 0 3.5pt 0; }\n"
                "ul, ol { margin: 0 0 3.5pt 0; }\n"
                "li { margin-bottom: 1.6pt; }\n"
                "ol { margin: 10pt 0 12pt 0; }\n"
                "ol li { margin-bottom: 9.0pt; }\n"
                "hr { margin: 3.5pt 0; }\n"
                "figure.chart-figure { margin: 3.5pt 0 4pt 0; padding: 3pt; }\n"
                "figure.chart-figure img { width: 100%; max-height: 122mm; height: auto; }\n"
                "blockquote.commission-notice { font-size: 8.5pt; line-height: 1.32; padding: 8pt 10pt; margin: 14pt 0 2pt 0; }\n"
            ),
            "EX-1-3_48_Hour_Entry_Smooth_Pay_and_Ending_the_Debt_Trap.pdf": (
                "@page { margin: 10.5mm 12.5mm 12mm 12.5mm; }\n"
                "body { font-size: 9.0pt; line-height: 1.21; }\n"
                "h1 { font-size: 13.6pt; margin-bottom: 2pt; }\n"
                "h2 { font-size: 10.4pt; margin: 5pt 0 2.8pt 0; }\n"
                "h3 { font-size: 9.4pt; margin: 3.8pt 0 1.8pt 0; }\n"
                "p { margin: 0 0 3.0pt 0; }\n"
                "ul, ol { margin: 0 0 3.0pt 0; }\n"
                "li { margin-bottom: 1.3pt; }\n"
                "hr { margin: 3pt 0; }\n"
                "figure.chart-figure { margin: 3pt 0 3.5pt 0; padding: 3pt; }\n"
                "figure.chart-figure img { width: 100%; max-height: 122mm; height: auto; }\n"
                ".table-wrap { margin: 9pt 0 11pt 0; }\n"
                "table { font-size: 9.0pt; line-height: 1.34; }\n"
                "th, td { padding: 6.5pt 6.5pt; }\n"
                "blockquote.commission-notice { font-size: 8.2pt; line-height: 1.28; padding: 6.5pt 8.5pt; margin: 10pt 0 2pt 0; }\n"
            ),
            "EX-1-4_48_Hour_Right_to_Repair_and_Circular_Appliances.pdf": (
                "@page { margin: 10.5mm 12.5mm 12mm 12.5mm; }\n"
                "body { font-size: 9.3pt; line-height: 1.25; }\n"
                "h1 { font-size: 13.8pt; margin-bottom: 2pt; }\n"
                "h2 { font-size: 10.6pt; margin: 5.8pt 0 3.2pt 0; }\n"
                "h3 { font-size: 9.6pt; margin: 4.5pt 0 2pt 0; }\n"
                "p { margin: 0 0 3.6pt 0; }\n"
                "ul, ol { margin: 0 0 3.6pt 0; }\n"
                "li { margin-bottom: 1.6pt; }\n"
                "hr { margin: 3.5pt 0; }\n"
                "figure.chart-figure { margin: 3.5pt 0 4pt 0; padding: 3pt; }\n"
                "figure.chart-figure img { width: 100%; max-height: 122mm; height: auto; }\n"
                ".table-wrap { margin: 10pt 0 12pt 0; }\n"
                "table { font-size: 9.1pt; line-height: 1.36; }\n"
                "th, td { padding: 7.5pt 6.5pt; }\n"
                "blockquote.commission-notice { font-size: 8.4pt; line-height: 1.30; padding: 7pt 9pt; margin: 12pt 0 2pt 0; }\n"
            ),
            "EX-1-5_Cognitive_Headspace_Voluntary_Library_Hubs_and_Reclaimed_Time.pdf": (
                "@page { margin: 10mm 12mm 11mm 12mm; }\n"
                "body { font-size: 8.9pt; line-height: 1.19; }\n"
                "h1 { font-size: 13.2pt; margin-bottom: 1.5pt; }\n"
                "h2 { font-size: 10.2pt; margin: 4pt 0 2.2pt 0; }\n"
                "h3 { font-size: 9.3pt; margin: 3.2pt 0 1.5pt 0; }\n"
                "p { margin: 0 0 2.6pt 0; }\n"
                "ul, ol { margin: 0 0 2.6pt 0; }\n"
                "li { margin-bottom: 1.1pt; }\n"
                "hr { margin: 2.5pt 0; }\n"
                "figure.chart-figure { margin: 2.5pt 0 3pt 0; padding: 2.5pt; }\n"
                "figure.chart-figure img { width: 100%; max-height: 122mm; height: auto; }\n"
                ".table-wrap { margin: 14pt 0 16pt 0; }\n"
                "table { font-size: 9.2pt; line-height: 1.42; }\n"
                "th, td { padding: 9pt 8pt; }\n"
                "blockquote.commission-notice { font-size: 8.4pt; line-height: 1.34; padding: 8pt 10pt; margin: 14pt 0 2pt 0; }\n"
            ),
        }
        ex1_common_css = "hr:has(+ h2) { display: none; }\n"
        from pdf_postprocess import BRAND_BAR_HTML, FOOTER_TEXT, RUNNING_FOOTER_HTML, stamp_footer_links  # type: ignore

        for md_name, pdf_name, doc_title, footer_label in EX1_SPECS:
            md_path = EX1_DIR / md_name
            local_pdf = EX1_DIR / pdf_name
            m_ex = re.search(r"(EX-\d+-\d+)\s*[—-]\s*(.*?)(?:\s*\(|$)", doc_title)
            hdr_label = f"Project DELTA  |  {m_ex.group(1)} — {m_ex.group(2).strip()[:50]}" if m_ex else "Project DELTA  |  Visual Explainer"
            css_header = hdr_label.replace("\\", "\\\\").replace('"', '\\"')
            css_footer = FOOTER_TEXT.replace("\\", "\\\\").replace('"', '\\"')
            page_css = (
                base_css.replace('@top-left {\n    content: "";', f'@top-left {{\n    content: "{css_header}";')
                .replace("content: element(docFooter);", f'content: "{css_footer}";')
                .replace("content: string(doc-footer);", f'content: "{css_footer}";')
                + "\n.running-footer { display: none; }\n"
                + ex1_common_css
                + ex1_extra_css_by_file[pdf_name]
            )
            body_html = markdown_to_explainer_html(md_path, footer_label=footer_label)
            doc_html = (
                f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8" />'
                f"<title>{html.escape(doc_title)}</title><style>{page_css}</style></head>"
                f"<body>{RUNNING_FOOTER_HTML}{BRAND_BAR_HTML}{body_html}</body></html>"
            )
            engine_used = render_explainer_pdf(doc_html, local_pdf, engine_pref="auto")
            if engine_used != "weasyprint":
                stamp_footer_links(local_pdf)
            dst = out_dir / pdf_name
            shutil.copy2(local_pdf, dst)
            metrics = inspect_pdf_metrics(dst)
            fills = ", ".join(f"P{idx + 1}={val:.0f}%" for idx, val in enumerate(metrics.get("page_fill_pcts", [])))
            print(
                f"[STAGE] {dst.relative_to(ROOT)} ({dst.stat().st_size:,} bytes; engine={engine_used}; "
                f"{metrics.get('page_count')} pages; modal={metrics.get('modal_body_font_pt', 0.0):.1f}pt; "
                f"min={metrics.get('min_font_pt', 0.0):.1f}pt; fill=[{fills}])"
            )

    # 0a. Pillar 1: Build and stage PB-1A to PB-1D Policy Brief PDFs (strictly 4 balanced A4 pages each)
    if "PB-1" in targets:
        from build_policy_brief_pdfs import (  # type: ignore
            _weasyprint_available,
            build_html_document,
            markdown_to_html_body as pb_markdown_to_html_body,
            render_pdf_with_chrome,
            render_pdf_with_weasyprint,
        )
        from build_explainer_pdfs import inspect_pdf_metrics  # type: ignore

        pb1_common_css = (
            ".header-rule { display: none; }\n"
            "hr { display: none; }\n"
            ".meta-block { font-size: 8.1pt; line-height: 1.24; padding: 3.5pt 6.5pt; margin: 0 0 4.5pt 0; background: #F8FAFC; border: 0.75px solid #CBD5E1; border-radius: 2.5pt; }\n"
            "blockquote { font-size: 8.0pt; line-height: 1.22; padding: 4pt 7.5pt; margin: 3pt 0 5.5pt 0; }\n"
            "h2 { font-size: 11.2pt; line-height: 1.20; margin: 7.5pt 0 3.5pt 0; padding-bottom: 1.5pt; }\n"
            "h3 { font-size: 10.0pt; line-height: 1.22; margin: 6pt 0 2.5pt 0; }\n"
            "figure { margin: 5pt 0 5pt 0; padding: 3pt; }\n"
            "figcaption { font-size: 8.0pt; line-height: 1.22; margin-top: 2.5pt; }\n"
            ".table-wrap { break-inside: auto; page-break-inside: auto; margin: 3.5pt 0 4.5pt 0; }\n"
            "thead { display: table-header-group; }\n"
            "tr { break-inside: avoid; page-break-inside: avoid; }\n"
            ".sign-banner { font-size: 8.1pt; line-height: 1.22; padding: 3pt 6pt; margin: 3pt 0 3.5pt 0; }\n"
            ".table-footnote { font-size: 8.0pt; line-height: 1.22; margin: 2.5pt 0 4pt 0; }\n"
        )
        pb1_extra_css_by_file: Dict[str, str] = {
            "PB-1A_Parliamentary_Constituency_and_Local_Government_Briefing.pdf": (
                "@page { margin: 13.5mm 13mm 14.5mm 13mm; }\n"
                "body { font-size: 10.0pt; line-height: 1.27; }\n"
                "h1 { font-size: 13.9pt; line-height: 1.15; margin-bottom: 2.8pt; }\n"
                "p { margin: 0 0 3.9pt 0; }\n"
                "ul, ol { margin: 0 0 3.9pt 0; }\n"
                "li { margin-bottom: 2.1pt; }\n"
                "table { font-size: 8.2pt; line-height: 1.23; margin: 3pt 0 4pt 0; }\n"
                "th, td { padding: 2.6pt 4.2pt; }\n"
                "img { max-height: 108mm; }\n"
                + pb1_common_css
            ),
            "PB-1B_Delivery_Local_Government_and_Third_Sector_Briefing.pdf": (
                "@page { margin: 14mm 13.5mm 15mm 13.5mm; }\n"
                "body { font-size: 10.0pt; line-height: 1.30; }\n"
                "h1 { font-size: 13.9pt; line-height: 1.15; margin-bottom: 3pt; }\n"
                "p { margin: 0 0 4.4pt 0; }\n"
                "ul, ol { margin: 0 0 4.4pt 0; }\n"
                "li { margin-bottom: 2.5pt; }\n"
                "table { font-size: 8.2pt; line-height: 1.24; margin: 4pt 0 4.5pt 0; }\n"
                "th, td { padding: 3.0pt 4.2pt; }\n"
                "img { max-height: 114mm; }\n"
                + pb1_common_css
            ),
            "PB-1C_HMT_OBR_and_Fiscal_Governance_Briefing.pdf": (
                "@page { margin: 14mm 13mm 15mm 13mm; }\n"
                "body { font-size: 10.0pt; line-height: 1.26; }\n"
                "h1 { font-size: 13.7pt; line-height: 1.15; margin-bottom: 2.6pt; }\n"
                "p { margin: 0 0 3.7pt 0; }\n"
                "ul, ol { margin: 0 0 3.7pt 0; }\n"
                "li { margin-bottom: 1.9pt; }\n"
                "table { font-size: 8.0pt; line-height: 1.21; margin: 3pt 0 3.5pt 0; }\n"
                "th, td { padding: 2.4pt 3.6pt; }\n"
                "img { max-height: 108mm; }\n"
                + pb1_common_css
            ),
            "PB-1D_Public_Working_Family_and_Household_Overview.pdf": (
                "@page { margin: 14mm 13mm 15mm 13mm; }\n"
                "body { font-size: 10.0pt; line-height: 1.30; }\n"
                "h1 { font-size: 14.0pt; line-height: 1.16; margin-bottom: 3pt; }\n"
                "p { margin: 0 0 4.4pt 0; }\n"
                "ul, ol { margin: 0 0 4.4pt 0; }\n"
                "li { margin-bottom: 2.4pt; }\n"
                "blockquote { font-size: 8.4pt; line-height: 1.26; }\n"
                "table { font-size: 8.3pt; line-height: 1.24; margin: 3.5pt 0 4.5pt 0; }\n"
                "th, td { padding: 2.9pt 4.2pt; }\n"
                "img { max-height: 112mm; }\n"
                + pb1_common_css
            ),
        }
        for md_name, pdf_name, doc_title, footer_label in PB1_SPECS:
            md_path = PB1_DIR / md_name
            local_pdf = PB1_DIR / pdf_name
            pb1_extra_css = pb1_extra_css_by_file[pdf_name]
            body_html = pb_markdown_to_html_body(md_path, chart_mode="a4")
            if _weasyprint_available():
                html_doc = build_html_document(doc_title, footer_label, body_html, for_chrome=False, extra_css=pb1_extra_css)
                render_pdf_with_weasyprint(html_doc, local_pdf)
            else:
                html_doc = build_html_document(doc_title, footer_label, body_html, for_chrome=True, extra_css=pb1_extra_css)
                render_pdf_with_chrome(html_doc, local_pdf)
            dst = out_dir / pdf_name
            shutil.copy2(local_pdf, dst)
            metrics = inspect_pdf_metrics(dst)
            fills = ", ".join(f"P{idx + 1}={val:.0f}%" for idx, val in enumerate(metrics.get("page_fill_pcts", [])))
            print(
                f"[STAGE] {dst.relative_to(ROOT)} ({dst.stat().st_size:,} bytes; "
                f"{metrics.get('page_count')} pages; modal={metrics.get('modal_body_font_pt', 0.0):.1f}pt; "
                f"min={metrics.get('min_font_pt', 0.0):.1f}pt; fill=[{fills}])"
            )

    # 0. Pillar 2: Build and stage EX-2-1 to EX-2-4 Explainer PDFs
    if "EX-2" in targets:
        from build_explainer_pdfs import build_all_explainers  # type: ignore

        build_all_explainers(stage_release=True, output_dir=out_dir)

    # 0b. Pillar 2: Build and stage MN-2 Open Methodological Note PDF
    if "MN-2" in targets:
        mn2_pdf = out_dir / "MN-2_Open_Methodological_Note_ESA2010_Student_Loans.pdf"
        mn2_extra_css = (
            "@page { margin: 10.5mm 12mm 11.5mm 12mm; }\n"
            "body { line-height: 1.23; }\n"
            "h1.doc-title { font-size: 13.8pt; margin-bottom: 3.5pt; }\n"
            "h2.sec-heading { font-size: 10.8pt; margin: 7.5pt 0 3.2pt 0; }\n"
            "h3.sub-heading { font-size: 9.6pt; margin: 6pt 0 2.5pt 0; }\n"
            "p { margin: 0 0 3.4pt 0; }\n"
            "ul, ol { margin: 0 0 3.4pt 0; }\n"
            "li { margin-bottom: 1.8pt; }\n"
            "blockquote.commission-notice, blockquote.callout-box { font-size: 8.2pt; line-height: 1.23; padding: 4pt 7pt; margin: 3.5pt 0 4.5pt 0; }\n"
            "table.data-table { font-size: 8.0pt; }\n"
        )
        build_paper_pdf(
            MN2_MD,
            mn2_pdf,
            title="Project DELTA Methodological Note MN-2 — ESA 2010 Classification of Partitioned Student Maintenance Loans",
            footer_label="Project DELTA Methodological Note MN-2 — ESA 2010 Classification Inquiry (Document Suite v1.1; Model v0.6.0)",
            body_pt=8.9,
            extra_css=mn2_extra_css,
        )
        local_mn2 = MN2_MD.parent / mn2_pdf.name
        shutil.copy2(mn2_pdf, local_mn2)
        print(f"[COPY] {local_mn2.relative_to(ROOT)} ({local_mn2.stat().st_size:,} bytes)")

    # 1. Pillar 2: Copy verified 4-page PB-2A, PB-2B, PB-2C PDFs
    if "PB-2" in targets:
        for pb_name in PB_FILES:
            src = PB2_DIR / pb_name
            if not src.exists():
                raise FileNotFoundError(f"Missing Policy Brief PDF: {src}. Run scripts/build_policy_brief_pdfs.py first.")
            dst = out_dir / pb_name
            shutil.copy2(src, dst)
            print(f"[STAGE] {dst.relative_to(ROOT)} ({dst.stat().st_size:,} bytes)")

    # 2. Pillar 2: Build PP-2 Policy Paper PDF
    if "PP-2" in targets:
        build_paper_pdf(
            PP2_MD,
            out_dir / "PP-2_Higher_Education_Policy_Paper.pdf",
            title="Project DELTA Policy Paper 2 — Higher Education Reform (Model v0.6.0)",
            footer_label="Project DELTA Policy Paper 2 — Higher Education Reform (Document Suite v1.1; Model v0.6.0)",
            body_pt=10.2,
        )

    # 3. Pillar 2: Build RP-2 Research Paper PDF
    if "RP-2" in targets:
        build_paper_pdf(
            RP2_MD,
            out_dir / "RP-2_Higher_Education_Research_Paper.pdf",
            title="Project DELTA Research Paper 2 — Higher Education Technical Paper (Model v0.6.0)",
            footer_label="Project DELTA Research Paper 2 — Technical Specification (Document Suite v1.1; Model v0.6.0)",
            body_pt=9.6,
        )

    # 4. Pillar 3: Copy verified 4-page PB-3A, PB-3B, PB-3C, PB-3D PDFs
    if "PB-3" in targets:
        for pb_name in PB3_FILES:
            src = PB3_DIR / pb_name
            if not src.exists():
                raise FileNotFoundError(
                    f"Missing Policy Brief PDF: {src}. Run scripts/build_policy_brief_pdfs.py --pillar 3 first."
                )
            dst = out_dir / pb_name
            shutil.copy2(src, dst)
            print(f"[STAGE] {dst.relative_to(ROOT)} ({dst.stat().st_size:,} bytes)")

    # 5. Pillar 3: Build PP-3 Policy Paper PDF
    if "PP-3" in targets:
        build_paper_pdf(
            PP3_MD,
            out_dir / "PP-3_Mortgage_Protection_Policy_Paper.pdf",
            title="Project DELTA Policy Paper 3 — Preventative Two-Tier Mortgage Protection (Model v0.5.0)",
            footer_label="Project DELTA Policy Paper 3 — Preventative Two-Tier Mortgage Protection (Release v3.0; Model v0.5.0)",
            body_pt=10.2,
        )

    # 5. Pillar 3: Build RP-3 Research Paper PDF
    if "RP-3" in targets:
        build_paper_pdf(
            RP3_MD,
            out_dir / "RP-3_Mortgage_Protection_Research_Paper.pdf",
            title="Project DELTA Research Paper 3 — Preventative Two-Tier Mortgage Protection Technical Paper (Model v0.5.0)",
            footer_label="Project DELTA Research Paper 3 — Technical Specification (Release v3.0; Model v0.5.0)",
            body_pt=9.6,
        )

    # 6. Pillar 4: Build EX-4-1 Visual Explainer PDF (strictly 3 A4 pages; Figure 1 on Page 1)
    if "EX-4" in targets:
        from build_explainer_pdfs import (  # type: ignore
            EXPLAINER_CSS_PATH,
            markdown_to_explainer_html,
            render_pdf as render_explainer_pdf,
        )

        from pdf_postprocess import BRAND_BAR_HTML, FOOTER_TEXT, RUNNING_FOOTER_HTML, stamp_footer_links  # type: ignore

        md_name, pdf_name, doc_title, footer_label = EX4_SPEC
        md_path = EX4_DIR / md_name
        local_pdf = EX4_DIR / pdf_name
        base_css = EXPLAINER_CSS_PATH.read_text(encoding="utf-8")
        css_header = "Project DELTA  |  EX-4-1 — Who Pays and How the Books Balance"
        css_footer = FOOTER_TEXT.replace("\\", "\\\\").replace('"', '\\"')
        ex4_extra_css = (
            "@page { margin: 15.5mm 12.5mm 19.5mm 12.5mm; }\n"
            "body { font-size: 9.4pt; line-height: 1.21; }\n"
            "h2.sec-heading { margin: 3.5pt 0 2pt 0; }\n"
            "p { margin: 0 0 2.6pt 0; }\n"
            "figure.chart-figure { margin: 2.5pt 0 3pt 0; padding: 2.5pt; }\n"
            "figure.chart-figure img { max-height: 98mm; }\n"
        )
        page_css = (
            base_css.replace('@top-left {\n    content: "";', f'@top-left {{\n    content: "{css_header}";')
            .replace("content: element(docFooter);", f'content: "{css_footer}";')
            .replace("content: string(doc-footer);", f'content: "{css_footer}";')
            + "\n.running-footer { display: none; }\n"
            + ex4_extra_css
        )
        body_html = markdown_to_explainer_html(md_path, footer_label=footer_label)
        doc_html = (
            f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8" />'
            f"<title>{html.escape(doc_title)}</title><style>{page_css}</style></head>"
            f"<body>{RUNNING_FOOTER_HTML}{BRAND_BAR_HTML}{body_html}</body></html>"
        )
        engine_used = render_explainer_pdf(doc_html, local_pdf, engine_pref="auto")
        if engine_used != "weasyprint":
            stamp_footer_links(local_pdf)
        dst = out_dir / pdf_name
        shutil.copy2(local_pdf, dst)
        print(f"[STAGE] {dst.relative_to(ROOT)} ({dst.stat().st_size:,} bytes; engine={engine_used})")

    # 7. Pillar 4: Build PB-4A and PB-4B Policy Brief PDFs (strictly 4 A4 pages each)
    if "PB-4" in targets:
        from build_policy_brief_pdfs import (  # type: ignore
            _weasyprint_available,
            build_html_document,
            markdown_to_html_body,
            render_pdf_with_chrome,
            render_pdf_with_weasyprint,
        )

        pb4_extra_css_by_file: Dict[str, str] = {
            "PB-4A_Parliamentary_and_Political_Economy_Brief.pdf": (
                "@page { margin: 19mm 12mm 21.5mm 12mm; }\n"
                "body { font-size: 10.0pt; line-height: 1.21; }\n"
                "h1.doc-title { font-size: 13.5pt; margin-bottom: 2pt; }\n"
                "h2.sec-heading { font-size: 10.5pt; margin: 4pt 0 2pt 0; }\n"
                "h3.sub-heading { font-size: 9.5pt; margin: 3pt 0 1.4pt 0; }\n"
                "p { margin: 0 0 2.5pt 0; }\n"
                "ul, ol { margin: 0 0 2.5pt 0; }\n"
                "li { margin-bottom: 0.9pt; }\n"
                "blockquote.commission-notice { font-size: 8.0pt; line-height: 1.16; padding: 2.2pt 6pt; margin: 1.8pt 0 2.5pt 0; }\n"
                "table.data-table { font-size: 8.0pt; line-height: 1.16; margin: 2pt 0 2.5pt 0; }\n"
                "figure.chart-figure { margin: 2.2pt 0 2.8pt 0; padding: 2.5pt; }\n"
                "figure.chart-figure img { max-height: 98mm; }\n"
            ),
            "PB-4B_HMT_OBR_HMRC_and_DMO_Technical_Brief.pdf": (
                "@page { margin: 19.5mm 11.5mm 22mm 11.5mm; }\n"
                "body { font-size: 10.0pt; line-height: 1.15; }\n"
                "h1.doc-title { font-size: 13.3pt; margin-bottom: 1.6pt; }\n"
                "h2.sec-heading { font-size: 10.4pt; margin: 3pt 0 1.5pt 0; }\n"
                "h3.sub-heading { font-size: 9.4pt; margin: 2.2pt 0 1.1pt 0; }\n"
                "p { margin: 0 0 1.7pt 0; }\n"
                "ul, ol { margin: 0 0 1.7pt 0; }\n"
                "li { margin-bottom: 0.6pt; }\n"
                "blockquote.commission-notice { font-size: 8.0pt; line-height: 1.14; padding: 2.2pt 5.5pt; margin: 1.6pt 0 2pt 0; }\n"
                ".table-wrap { break-inside: auto; page-break-inside: auto; }\n"
                "thead { display: table-header-group; }\n"
                "tr { break-inside: avoid; page-break-inside: avoid; }\n"
                "table.data-table { font-size: 8.0pt; line-height: 1.12; margin: 1.5pt 0 2pt 0; }\n"
                "table.data-table th, table.data-table td { padding: 1.2pt 3.0pt; }\n"
                "figure.chart-figure { margin: 1.8pt 0 2pt 0; padding: 2pt; }\n"
                "figure.chart-figure img { max-height: 89mm; }\n"
            ),
        }
        for md_name, pdf_name, doc_title, footer_label in PB4_SPECS:
            md_path = PB4_DIR / md_name
            local_pdf = PB4_DIR / pdf_name
            pb4_extra_css = pb4_extra_css_by_file[pdf_name]
            body_html = markdown_to_html_body(md_path, chart_mode="a4")
            if _weasyprint_available():
                html_doc = build_html_document(doc_title, footer_label, body_html, for_chrome=False, extra_css=pb4_extra_css)
                render_pdf_with_weasyprint(html_doc, local_pdf)
            else:
                html_doc = build_html_document(doc_title, footer_label, body_html, for_chrome=True, extra_css=pb4_extra_css)
                render_pdf_with_chrome(html_doc, local_pdf)
            dst = out_dir / pdf_name
            shutil.copy2(local_pdf, dst)
            print(f"[STAGE] {dst.relative_to(ROOT)} ({dst.stat().st_size:,} bytes)")

    # 8. Pillar 4: Build RP-4 Research Paper PDF
    if "RP-4" in targets:
        build_paper_pdf(
            RP4_MD,
            out_dir / "RP-4_Unified_Fiscal_Envelope_Research_Paper.pdf",
            title="Project DELTA Research Paper 4 — Unified Fiscal Envelope and Portfolio Stress Technical Paper (Model v0.6.0)",
            footer_label="Project DELTA Research Paper 4 — Unified Fiscal Envelope (Document Suite v1.1; Model v0.6.0)",
            body_pt=9.6,
        )

    # 9. Pillar 1: Build PP-1 Policy Paper PDF
    if "PP-1" in targets:
        build_paper_pdf(
            PP1_MD,
            out_dir / "PP-1_Universal_Credit_Subsistence_Floor_Policy_Paper.pdf",
            title="Project DELTA Policy Paper 1 — Ending Deep Material Destitution (Model v0.6.0)",
            footer_label="Project DELTA Policy Paper 1 — Universal Credit Subsistence Floor (Document Suite v1.1; Model v0.6.0)",
            body_pt=10.2,
        )

    # 10. Pillar 1: Build RP-1 Research Paper PDF
    if "RP-1" in targets:
        build_paper_pdf(
            RP1_MD,
            out_dir / "RP-1_Universal_Credit_Subsistence_Floor_Research_Paper.pdf",
            title="Project DELTA Research Paper 1 — Universal Credit and Essential Living Standards Technical Paper (Model v0.6.0)",
            footer_label="Project DELTA Research Paper 1 — Universal Credit Subsistence Floor (Document Suite v1.1; Model v0.6.0)",
            body_pt=9.6,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
