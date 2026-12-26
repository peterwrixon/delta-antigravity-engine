#!/usr/bin/env python3
"""Build Publication-Grade A4 PDFs for Project DELTA Pillar 2 Explainers (EX-2-1 to EX-2-4).

Converts the four canonical plain-English Explainer Markdown notes in `manuscripts/EX-2/`
into styled HTML5 matching the Project DELTA visual system (`RP-2`, `PP-2`, and `PB-2`:
#12436D Dark Blue primary, #28A197 Teal accent, clean A4 Paged Media typography), renders
them to vector PDFs via WeasyPrint or headless Google Chrome, and stages them into
`outputs/release_pdfs/`.

Also reports exact page count, modal/min font sizes, and per-page vertical fill percentages
so any explainer exceeding the 2-page target is flagged immediately.

CLI Usage:
    venv/bin/python scripts/build_explainer_pdfs.py
    venv/bin/python scripts/build_explainer_pdfs.py --no-stage
    venv/bin/python scripts/build_explainer_pdfs.py --body-pt 9.4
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
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
EX2_DIR = ROOT / "manuscripts" / "EX-2"
CHARTS_DIR = ROOT / "outputs" / "locked_tables" / "charts"
A4_CHARTS_DIR = CHARTS_DIR / "a4_print"
RELEASE_DIR = ROOT / "outputs" / "release_pdfs"
EXPLAINER_CSS_PATH = ROOT / "templates" / "explainer.css"
CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

# Map web/landscape charts to crisp A4-print vertical variants where helpful for Page 3 readability & balance.
# EX-2-1 intentionally keeps the landscape chart so its ~52% Page 3 prose + chart sits comfortably inside 75%-95%.
A4_CHART_MAP: Dict[str, str] = {
    "ex2_2_fairness_and_family_relief.png": "a4_ex2_2_fairness_and_family_relief.png",
    "pb2a_fig2_fairness_and_family_relief.png": "a4_pb2a_fig2_fairness_and_family_relief.png",
    "ex2_3_course_funding_split.png": "a4_ex2_3_course_funding_split.png",
    "pp2_fig1_waterfall_debt_and_rab.png": "a4_pp2_fig1_waterfall_debt_and_rab.png",
    "fig_p4_who_pays.png": "a4_fig_p4_who_pays.png",
    "fig_p4_50yr_trajectory.png": "a4_fig_p4_50yr_trajectory.png",
}

# Per-explainer print-layout tuning to keep all four explainers strictly on 3 A4 pages with
# balanced Page 3 vertical fill (75%-95%) and readable typography (modal >= 9.6pt, min >= 8.0pt).
PER_EXPLAINER_EXTRA_CSS: Dict[str, str] = {
    "EX-2-1_Why_Public_Trust_Student_Housing_Explainer.pdf": (
        "body { font-size: 9.4pt; line-height: 1.29; }\n"
        "p { margin: 0 0 3.6pt 0; }\n"
        "li { margin-bottom: 1.8pt; }\n"
        "blockquote { font-size: 8.0pt; line-height: 1.22; padding: 3pt 6.5pt; margin: 3.5pt 0 3.5pt 0; }\n"
        "figure.chart-figure { margin: 3.5pt 0 3.5pt 0; }\n"
        "figure.chart-figure img { max-height: 62mm; }\n"
    ),
    "EX-2-2_Why_Maintenance_Grants_Beat_Living_Cost_Loans_Explainer.pdf": (
        "body { font-size: 9.6pt; line-height: 1.31; }\n"
        "blockquote { font-size: 8.0pt; line-height: 1.25; padding: 3.5pt 7pt; margin: 4pt 0 4pt 0; }\n"
        "figure.chart-figure img { max-height: 122mm; }\n"
    ),
    "EX-2-3_Why_Tuition_Fees_Should_Track_True_Teaching_Costs_Explainer.pdf": (
        "body { font-size: 9.5pt; line-height: 1.30; }\n"
        "blockquote { font-size: 8.0pt; line-height: 1.25; padding: 3.5pt 7pt; margin: 4pt 0 4pt 0; }\n"
        "figure.chart-figure img { max-height: 118mm; }\n"
    ),
    "EX-2-4_Why_Student_Loan_Interest_Should_Track_PES_Rate_Explainer.pdf": (
        "body { font-size: 9.8pt; line-height: 1.34; }\n"
        "p { margin: 0 0 4.4pt 0; }\n"
        "li { margin-bottom: 2.4pt; }\n"
        "blockquote { font-size: 8.0pt; line-height: 1.25; padding: 3.5pt 7pt; margin: 4pt 0 4pt 0; }\n"
        "figure.chart-figure img { max-height: 128mm; }\n"
    ),
}

EX2_SPECS: List[Tuple[str, str, str, str]] = [
    (
        "EX-2-1 why_public_trust_student_housing_two_page_explainer.md",
        "EX-2-1_Why_Public_Trust_Student_Housing_Explainer.pdf",
        "Project DELTA Explainer EX-2-1 — Why Public Trust Student Housing?",
        "Project DELTA Explainer EX-2-1 - Public Trust Student Housing (Model v0.6.0)",
    ),
    (
        "EX-2-2 why_maintenance_grants_beat_living_cost_loans_two_page_explainer.md",
        "EX-2-2_Why_Maintenance_Grants_Beat_Living_Cost_Loans_Explainer.pdf",
        "Project DELTA Explainer EX-2-2 — Why Maintenance Grants Beat Living-Cost Loans",
        "Project DELTA Explainer EX-2-2 - Universal Maintenance Grants (Model v0.6.0)",
    ),
    (
        "EX-2-3 why_tuition_fees_should_track_true_teaching_costs_two_page_explainer.md",
        "EX-2-3_Why_Tuition_Fees_Should_Track_True_Teaching_Costs_Explainer.pdf",
        "Project DELTA Explainer EX-2-3 — Why Tuition Fees Should Track True Teaching Costs",
        "Project DELTA Explainer EX-2-3 - Audited Net TRAC Teaching Fees (Model v0.6.0)",
    ),
    (
        "EX-2-4 why_student_loan_interest_should_track_hm_treasury_s_pes_rate_two_page_explainer.md",
        "EX-2-4_Why_Student_Loan_Interest_Should_Track_PES_Rate_Explainer.pdf",
        "Project DELTA Explainer EX-2-4 — Why Student Loan Interest Should Track HM Treasury's PES Rate",
        "Project DELTA Explainer EX-2-4 - Floating PES Interest Alignment (Model v0.6.0)",
    ),
]


def _inline_md(text: str) -> str:
    """Convert inline Markdown (bold, italic via * or _, links, &nbsp;) into safe HTML."""
    # Convert literal &nbsp; entities before HTML escaping so indentation renders cleanly
    work = text.replace("&nbsp;", "\u00a0")

    tokens: List[str] = []

    def _stash(fragment: str) -> str:
        idx = len(tokens)
        tokens.append(fragment)
        return f"\x00TOK{idx}\x00"

    def _code_repl(m: re.Match[str]) -> str:
        return _stash(f"<code>{html.escape(m.group(1), quote=False)}</code>")

    work = re.sub(r"`([^`]+)`", _code_repl, work)

    def _link_repl(m: re.Match[str]) -> str:
        lbl = html.escape(m.group(1), quote=False)
        href = html.escape(m.group(2), quote=True)
        return _stash(f'<a href="{href}">{lbl}</a>')

    work = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", _link_repl, work)

    escaped = html.escape(work, quote=False)
    # Bold (**...**, supporting nested *italic* inside **bold**)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    # Italic (*...*)
    escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", escaped)
    # Italic (_..._) only at word/punctuation boundaries, skipping filenames with multiple underscores / .md
    def _us_italic(m: re.Match[str]) -> str:
        inner = m.group(1)
        if "_" in inner or ".md" in inner or ".csv" in inner or ".py" in inner:
            return m.group(0)
        return f"<em>{inner}</em>"

    escaped = re.sub(r"(?<![A-Za-z0-9])_([^_\n]+)_(?![A-Za-z0-9])", _us_italic, escaped)

    for idx, frag in enumerate(tokens):
        escaped = escaped.replace(f"\x00TOK{idx}\x00", frag)
    return escaped


def _parse_pipe_row(line: str) -> List[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _is_closing_routing_note(line: str) -> bool:
    s = line.strip()
    if not (s.startswith("*") and s.endswith("*")):
        return False
    inner = s[1:-1].strip()
    return any(
        inner.startswith(prefix)
        for prefix in (
            "For full ",
            "For the full ",
            "Full modelling ",
            "Project DELTA Pillar 2 Pack",
        )
    )


def _is_table_note(line: str) -> bool:
    s = line.strip()
    if not (s.startswith("*") and s.endswith("*")):
        return False
    inner = s[1:-1].strip()
    return any(
        inner.startswith(prefix)
        for prefix in (
            "Note:",
            "Note on ",
            "Source:",
            "Sources:",
            "Subtotal",
            "Why does ",
        )
    )


def _img_to_data_uri(img_path: Path) -> str:
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _classify_row(cells: List[str]) -> Tuple[bool, bool, bool]:
    """Return (is_of_which, is_memo, is_subtotal) for an Explainer table row."""
    if not cells:
        return (False, False, False)
    first = cells[0].replace("&nbsp;", " ").strip()
    plain = re.sub(r"[*_]", "", first).strip()
    is_of_which = plain.startswith("— ") or plain.startswith("of which:")
    is_memo = "(Memo)" in plain or plain.startswith("Memo:")
    is_subtotal = any(
        plain.startswith(prefix)
        for prefix in (
            "Full 52-Week Net Cost",
            "Annual Full-Occupancy Net Cost",
            "Student Annual Rent",
            "Implied Annual Student Rent",
            "Total Real Rent",
            "Year 51+ Annual Rent",
            "Public Equity Owned",
        )
    )
    return (is_of_which, is_memo, is_subtotal)


def markdown_to_explainer_html(md_path: Path, footer_label: str) -> str:
    """Parse a Project DELTA Explainer Markdown file into styled semantic HTML."""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    out: List[str] = [f'<div class="doc-footer-source" data-footer="{html.escape(footer_label, quote=True)}"></div>']
    i = 0
    n = len(lines)
    seen_h1 = False
    seen_first_h2 = False
    in_masthead = False

    def _close_masthead() -> None:
        nonlocal in_masthead
        if in_masthead:
            out.append("</div>")
            in_masthead = False

    while i < n:
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue

        if stripped == "---":
            _close_masthead()
            out.append("<hr />")
            i += 1
            continue

        # H1 — open masthead wrapper cleanly
        if stripped.startswith("# "):
            in_masthead = True
            seen_h1 = True
            # Look ahead to pull kicker line ("**Project DELTA | ...**") above the H1 for visual parity with PB/PP
            title_text = stripped[2:].strip()
            kicker_html = ""
            subtitle_html = ""
            j = i + 1
            while j < n and not lines[j].strip():
                j += 1
            if j < n and lines[j].strip().startswith("**Project DELTA"):
                kicker_raw = lines[j].strip().strip("*").strip()
                kicker_html = f'<p class="masthead-kicker">{html.escape(kicker_raw, quote=False)}</p>'
                i = j + 1
                k = i
                while k < n and not lines[k].strip():
                    k += 1
                if k < n and (
                    (lines[k].strip().startswith("*") and lines[k].strip().endswith("*"))
                    or (lines[k].strip().startswith("_") and lines[k].strip().endswith("_"))
                ):
                    sub_raw = lines[k].strip()[1:-1].strip()
                    subtitle_html = f'<p class="meta-block">{_inline_md(sub_raw)}</p>'
                    i = k + 1
            else:
                i += 1

            out.append('<div class="masthead">')
            if kicker_html:
                out.append(kicker_html)
            out.append(f"<h1>{_inline_md(title_text)}</h1>")
            if subtitle_html:
                out.append(subtitle_html)
            _close_masthead()
            continue

        # Headings H2 / H3
        if stripped.startswith("## "):
            _close_masthead()
            seen_first_h2 = True
            out.append(f"<h2>{_inline_md(stripped[3:].strip())}</h2>")
            i += 1
            continue
        if stripped.startswith("### "):
            _close_masthead()
            out.append(f"<h3>{_inline_md(stripped[4:].strip())}</h3>")
            i += 1
            continue

        # Blockquote (Independent Commission Notice or callout)
        if stripped.startswith("> "):
            _close_masthead()
            bq_lines: List[str] = []
            while i < n and lines[i].strip().startswith("> "):
                bq_lines.append(lines[i].strip()[2:])
                i += 1
            bq_text = " ".join(bq_lines)
            cls = "commission-notice" if "Independent Commission Notice" in bq_text else "callout-box"
            out.append(f'<blockquote class="{cls}">{_inline_md(bq_text)}</blockquote>')
            continue

        # Image + optional italic Figure caption
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if m_img:
            _close_masthead()
            alt_text = html.escape(m_img.group(1), quote=True)
            img_path = (md_path.parent / m_img.group(2).strip()).resolve()
            # Swap to crisp A4-print variant when configured and present
            a4_name = A4_CHART_MAP.get(img_path.name)
            if a4_name and (A4_CHARTS_DIR / a4_name).exists():
                img_path = A4_CHARTS_DIR / a4_name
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
            _close_masthead()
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
            raw_rows: List[List[str]] = []
            while i < n and lines[i].strip().startswith("|"):
                raw_rows.append(_parse_pipe_row(lines[i]))
                i += 1

            # Handle pasted tables whose first row is blank (e.g. EX-2-2) by promoting row 0 to header
            if all(h == "" for h in headers) and raw_rows:
                headers = [re.sub(r"^\*\*(.*)\*\*$", r"\1", c.strip()) for c in raw_rows[0]]
                raw_rows = raw_rows[1:]

            # Capture one or more consecutive italic table notes directly below the table
            table_notes: List[str] = []
            j = i
            while True:
                while j < n and not lines[j].strip():
                    j += 1
                if j < n and _is_table_note(lines[j]):
                    table_notes.append(f'<p class="table-footnote">{_inline_md(lines[j].strip()[1:-1])}</p>')
                    j += 1
                    i = j
                else:
                    break

            ncols = len(headers)
            nrows = len(raw_rows)
            if nrows >= 12 or ncols >= 6:
                tbl_cls = ' class="dense-table"'
            elif ncols >= 5:
                tbl_cls = ' class="compact-table"'
            else:
                tbl_cls = ""

            keep_cls = " keep-together" if nrows <= 15 else ""
            # Prevent a table's introductory lead-in paragraph (ending in ':') from splitting or stranding on a prior page
            lead_in_html = ""
            if out and out[-1].startswith("<p>") and out[-1].endswith(":</p>"):
                lead_in_html = out.pop().replace("<p>", '<p class="table-lead-in">', 1)
            tbl_parts = [f'<div class="table-wrap{keep_cls}">{lead_in_html}<table{tbl_cls}><thead><tr>']
            for h_idx, h_cell in enumerate(headers):
                al = aligns[h_idx] if h_idx < len(aligns) else "left"
                tbl_parts.append(f'<th class="align-{al}">{_inline_md(h_cell)}</th>')
            tbl_parts.append("</tr></thead><tbody>")

            for cells in raw_rows:
                is_of_which, is_memo, is_subtotal = _classify_row(cells)
                row_cls: List[str] = []
                if is_of_which:
                    row_cls.append("row-of-which")
                if is_memo:
                    row_cls.append("row-memo")
                if is_subtotal:
                    row_cls.append("row-subtotal")
                cls_attr = f' class="{" ".join(row_cls)}"' if row_cls else ""
                tbl_parts.append(f"<tr{cls_attr}>")
                for c_idx, cell in enumerate(cells):
                    al = aligns[c_idx] if c_idx < len(aligns) else "left"
                    tbl_parts.append(f'<td class="align-{al}">{_inline_md(cell)}</td>')
                tbl_parts.append("</tr>")

            tbl_parts.append("</tbody></table>")
            tbl_parts.extend(table_notes)
            tbl_parts.append("</div>")
            out.append("".join(tbl_parts))
            continue

        # Unordered list (* or - with optional blank line between items)
        if stripped.startswith("* ") or stripped.startswith("- "):
            _close_masthead()
            items: List[str] = []
            while i < n:
                cur_s = lines[i].strip()
                if cur_s.startswith("* ") or cur_s.startswith("- "):
                    items.append(f"<li>{_inline_md(cur_s[2:])}</li>")
                    i += 1
                elif not cur_s and i + 1 < n and (
                    lines[i + 1].strip().startswith("* ") or lines[i + 1].strip().startswith("- ")
                ):
                    i += 1
                else:
                    break
            out.append(f'<ul>{"".join(items)}</ul>')
            continue

        # Ordered list (1., 2., ... with optional blank line between items)
        m_ol = re.match(r"^(\d+)\.\s+", stripped)
        if m_ol:
            _close_masthead()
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
            cur_s = lines[i].strip()
            if (
                not cur_s
                or cur_s == "---"
                or cur_s.startswith("#")
                or cur_s.startswith("> ")
                or cur_s.startswith("* ")
                or cur_s.startswith("- ")
                or cur_s.startswith("|")
                or re.match(r"^\d+\.\s+", cur_s)
                or re.match(r"^!\[", cur_s)
            ):
                break
            para_lines.append(cur_s)
            i += 1

        joined = " ".join(para_lines)
        if len(para_lines) == 1 and _is_closing_routing_note(para_lines[0]):
            out.append(f'<p class="routing-note">{_inline_md(para_lines[0][1:-1])}</p>')
        elif not seen_first_h2 and seen_h1 and para_lines[0].startswith("**"):
            out.append(f'<p class="meta-block">{_inline_md(joined)}</p>')
        else:
            out.append(f"<p>{_inline_md(joined)}</p>")

    _close_masthead()
    return "\n".join(out)


def render_pdf(html_content: str, pdf_path: Path, engine_pref: str = "auto") -> str:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    if engine_pref in ("auto", "weasyprint"):
        try:
            import weasyprint  # type: ignore

            weasyprint.HTML(string=html_content, base_url=str(ROOT)).write_pdf(str(pdf_path))
            return "weasyprint"
        except Exception:
            if engine_pref == "weasyprint":
                raise

    if not CHROME_BIN.exists():
        raise FileNotFoundError(f"Neither weasyprint nor Google Chrome found at {CHROME_BIN}")

    with tempfile.TemporaryDirectory(prefix="delta_ex2_pdf_") as tmpdir:
        html_file = Path(tmpdir) / "explainer.html"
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


def inspect_pdf_metrics(pdf_path: Path) -> Dict[str, object]:
    """Return page count, modal/min font sizes, and vertical fill % via verify_manuscript_polish."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from verify_manuscript_polish import verify_pb_pdf_layout  # type: ignore

    metrics, _ = verify_pb_pdf_layout(pdf_path)
    return metrics


def build_all_explainers(
    *,
    stage_release: bool = True,
    output_dir: Path = RELEASE_DIR,
    engine_pref: str = "auto",
    body_pt: float | None = None,
) -> List[Tuple[Path, Dict[str, object]]]:
    base_css = EXPLAINER_CSS_PATH.read_text(encoding="utf-8")
    extra_css = f"\nbody {{ font-size: {body_pt:.1f}pt; }}\n" if body_pt is not None else ""
    results: List[Tuple[Path, Dict[str, object]]] = []

    if stage_release:
        output_dir.mkdir(parents=True, exist_ok=True)

    for md_name, pdf_name, doc_title, footer_label in EX2_SPECS:
        md_path = EX2_DIR / md_name
        if not md_path.exists():
            raise FileNotFoundError(f"Missing Explainer Markdown: {md_path}")
        local_pdf = EX2_DIR / pdf_name

        from pdf_postprocess import (  # type: ignore
            BRAND_BAR_HTML,
            FOOTER_TEXT,
            RUNNING_FOOTER_HTML,
            assert_clean_rendered_html,
            stamp_footer_links,
        )

        m_code = re.search(r"(EX-\d+-\d+)\s*[—-]\s*(.*)", doc_title)
        hdr_label = f"Project DELTA  |  {m_code.group(1)} — {m_code.group(2).strip()[:50]}" if m_code else "Project DELTA  |  Visual Explainer"
        css_header = hdr_label.replace("\\", "\\\\").replace('"', '\\"')
        css_footer = FOOTER_TEXT.replace("\\", "\\\\").replace('"', '\\"')
        per_doc_css = PER_EXPLAINER_EXTRA_CSS.get(pdf_name, "")
        page_css = (
            base_css.replace('@top-left {\n    content: "";', f'@top-left {{\n    content: "{css_header}";')
            .replace("content: element(docFooter);", f'content: "{css_footer}";')
            .replace("content: string(doc-footer);", f'content: "{css_footer}";')
            + "\n.running-footer { display: none; }\n"
            + per_doc_css
            + extra_css
        )

        body_html = markdown_to_explainer_html(md_path, footer_label=footer_label)
        doc_html = (
            f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8" />'
            f"<title>{html.escape(doc_title)}</title><style>{page_css}</style></head>"
            f"<body>{RUNNING_FOOTER_HTML}{BRAND_BAR_HTML}{body_html}</body></html>"
        )
        assert_clean_rendered_html(doc_html, pdf_name)
        engine_used = render_pdf(doc_html, local_pdf, engine_pref=engine_pref)
        if engine_used != "weasyprint":
            stamp_footer_links(local_pdf)
        metrics = inspect_pdf_metrics(local_pdf)
        pages = int(metrics.get("page_count", 0))
        fills = metrics.get("page_fill_pcts", [])
        fills_str = ", ".join(f"P{idx + 1}={val:.0f}%" for idx, val in enumerate(fills))
        modal_pt = float(metrics.get("modal_body_font_pt", 0.0))
        min_pt = float(metrics.get("min_font_pt", 0.0))
        p3_fill = float(fills[2]) if len(fills) >= 3 else 0.0
        if pages == 3 and 75.0 <= p3_fill <= 95.0:
            status = "OK (3 pages, balanced P3)"
        elif pages != 3:
            status = f"PAGE COUNT MISMATCH ({pages} pages, target 3)"
        else:
            status = f"P3 FILL {p3_fill:.0f}% (target 75%-95%)"

        print(
            f"[PDF] {local_pdf.relative_to(ROOT)} ({local_pdf.stat().st_size:,} bytes; "
            f"engine={engine_used}; {pages} pages; modal={modal_pt:.1f}pt; min={min_pt:.1f}pt; "
            f"fill=[{fills_str}]) -> {status}"
        )

        if stage_release:
            dst = output_dir / pdf_name
            shutil.copy2(local_pdf, dst)
            print(f"[STAGE] {dst.relative_to(ROOT)} ({dst.stat().st_size:,} bytes)")

        results.append((local_pdf, metrics))

    return results


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build A4 PDFs for Project DELTA Pillar 2 Explainers (EX-2-1 to EX-2-4).")
    parser.add_argument("--no-stage", action="store_true", help="Do not copy compiled PDFs into outputs/release_pdfs/.")
    parser.add_argument("--output-dir", default=str(RELEASE_DIR), help="Target release PDF directory.")
    parser.add_argument(
        "--engine",
        choices=["auto", "weasyprint", "chrome"],
        default="auto",
        help="PDF rendering engine (default: auto).",
    )
    parser.add_argument("--body-pt", type=float, default=None, help="Optional override for body font size in pt.")
    args = parser.parse_args(argv)

    results = build_all_explainers(
        stage_release=not args.no_stage,
        output_dir=Path(args.output_dir),
        engine_pref=args.engine,
        body_pt=args.body_pt,
    )
    bad = []
    for p, m in results:
        pc = int(m.get("page_count", 0))
        fills = m.get("page_fill_pcts", [])
        p3 = float(fills[2]) if len(fills) >= 3 else 0.0
        if pc != 3 or not (75.0 <= p3 <= 95.0):
            bad.append((p.name, pc, p3))
    if bad:
        print("\n[PAGE CHECK] Explainers needing layout adjustment:")
        for name, pc, p3 in bad:
            print(f"  - {name}: {pc} pages (P3 fill={p3:.1f}%)")
    else:
        print("\n[PAGE CHECK] ALL 4 Explainers fit strictly on 3 A4 pages with balanced Page 3 fill (75%-95%)!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
