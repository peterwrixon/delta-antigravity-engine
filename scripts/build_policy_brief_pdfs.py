#!/usr/bin/env python3
"""Build Publication-Grade A4 PDFs for Project DELTA Policy Briefs 2A, 2B, and 2C.

Converts the canonical Markdown briefs in `manuscripts/PB-2/` into styled HTML5
with CSS Paged Media (`@page { size: A4; }`) and prints them to vector A4 PDFs
via headless Chrome. Supports switching between the default landscape/web PNGs
and A4-print-optimised vertically stacked chart variants (`--chart-mode a4`).

CLI Usage:
    venv/bin/python scripts/build_policy_brief_pdfs.py
    venv/bin/python scripts/build_policy_brief_pdfs.py --chart-mode web
"""

from __future__ import annotations

import argparse
import base64
import html
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
PB2_DIR = ROOT / "manuscripts" / "PB-2"
PB3_DIR = ROOT / "manuscripts" / "PB-3"
CHARTS_DIR = ROOT / "outputs" / "locked_tables" / "charts"
A4_CHARTS_DIR = CHARTS_DIR / "a4_print"
POLICY_BRIEF_CSS_PATH = ROOT / "templates" / "policy_brief.css"
CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

BRIEF_SPECS: List[Tuple[str, str, str]] = [
    (
        "policy_brief_2a_parliamentary_and_constituency_briefing.md",
        "PB-2A_Parliamentary_and_Constituency_Briefing.pdf",
        "Project DELTA Policy Brief 2A — Parliamentary and Constituency Briefing (Model v0.6.0)",
    ),
    (
        "policy_brief_2b_sector_solvency_and_ofs_2026_63_consultation.md",
        "PB-2B_Sector_Solvency_and_OfS_2026_63_Consultation.pdf",
        "Project DELTA Policy Brief 2B — Sector Solvency and OfS 2026.63 Consultation (Model v0.6.0)",
    ),
    (
        "policy_brief_2c_fiscal_rules_public_accounting_and_s_11001_capital_delivery.md",
        "PB-2C_Fiscal_Rules_Public_Accounting_and_S11001_Capital_Delivery.pdf",
        "Project DELTA Policy Brief 2C — Fiscal Rules, Public Accounting and S.11001 Capital Delivery (Model v0.6.0)",
    ),
    (
        "policy_brief_2d_public_student_and_family_overview.md",
        "PB-2D_Public_Student_and_Family_Overview.pdf",
        "Project DELTA Policy Brief 2D — A Fairer Deal for Students, Families, and Universities (Model v0.6.0)",
    ),
]

PB3_BRIEF_SPECS: List[Tuple[str, str, str]] = [
    (
        "policy_brief_3a_parliamentary_constituency_and_local_government_briefing.md",
        "PB-3A_Parliamentary_Constituency_and_Local_Government_Briefing.pdf",
        "Project DELTA Policy Brief 3A — Parliamentary and Constituency Briefing (Model v0.6.0; Pillar 3 Engine v0.5.0 Unchanged)",
    ),
    (
        "policy_brief_3b_prudential_lending_and_regulatory_clearance_briefing.md",
        "PB-3B_Prudential_Lending_and_Regulatory_Clearance_Briefing.pdf",
        "Project DELTA Policy Brief 3B — Prudential, Lending and Regulatory Clearance Briefing (Model v0.6.0; Pillar 3 Engine v0.5.0 Unchanged)",
    ),
    (
        "policy_brief_3c_hm_treasury_obr_and_ons_fiscal_actuarial_and_budgeting_briefing.md",
        "PB-3C_Fiscal_Rules_Public_Accounting_and_Green_Book_Delivery.pdf",
        "Project DELTA Policy Brief 3C — Fiscal Rules, Public Accounting and Green Book Delivery Briefing (Model v0.6.0; Pillar 3 Engine v0.5.0 Unchanged)",
    ),
    (
        "policy_brief_3d_a_better_mortgage_safety_net.md",
        "PB-3D_A_Better_Mortgage_Safety_Net_Homeowner_Brief.pdf",
        "Project DELTA Policy Brief 3D — A Better Mortgage Safety Net (Homeowner Proposal Brief, Model v0.6.0; Pillar 3 Engine v0.5.0 Unchanged)",
    ),
]

# Optional per-brief print-layout CSS overrides (strictly parliamentary margin / 10.5pt target body /
# chart max-height tuning; never reduces body font below 10.0pt or table/footnote font below 8.0pt).
_PB3_BASE_CSS = """
@page {
  margin: 22mm 14mm 23mm 14mm;
}
body {
  font-size: 10.5pt;
  line-height: 1.38;
}
h1 { font-size: 14.4pt; margin-bottom: 4pt; }
h2 { font-size: 11.5pt; margin: 10pt 0 5pt 0; }
p { margin: 0 0 6pt 0; }
ul, ol { margin: 0 0 6pt 0; }
li { margin-bottom: 3pt; }
blockquote { font-size: 8.8pt; line-height: 1.34; padding: 5pt 9pt; margin: 5pt 0 6pt 0; }
table { font-size: 8.6pt; line-height: 1.30; margin: 5pt 0 6pt 0; }
th { padding: 4pt 5pt; hyphens: none; -webkit-hyphens: none; }
td { padding: 3.6pt 5pt; hyphens: none; -webkit-hyphens: none; }
figure { margin: 7pt 0 8pt 0; padding: 5pt 5pt 4pt 5pt; }
img { max-height: 132mm; }
"""

# Shared Page 1 Shared Spine vertical-fit tuning for PB-2A, PB-2B, and PB-2C (defects 2B-04 / 2C-03):
# Keeps body font at 10.0pt and all small text >= 8.0pt while ensuring the Transparency Routing box
# sits cleanly at the bottom of Page 1 without spilling onto Page 2.
_PB2_SPINE_FIT_CSS = """
@page {
  margin: 11mm 12.5mm 12.5mm 12.5mm;
}
body {
  font-size: 10.0pt;
  line-height: 1.24;
}
h1 { font-size: 13.8pt; line-height: 1.14; margin: 0 0 2pt 0; }
.meta-block { font-size: 8.2pt; line-height: 1.20; margin: 0 0 3pt 0; }
h2.spine-heading { margin: 4.5pt 0 3pt 0; padding-bottom: 1pt; }
h3 { margin: 4pt 0 2pt 0; }
p { margin: 0 0 3.2pt 0; }
ul, ol { margin: 0 0 3.2pt 0; }
li { margin-bottom: 1.4pt; }
blockquote { font-size: 8.4pt; line-height: 1.22; padding: 3pt 7pt; margin: 2.5pt 0 3.2pt 0; }
.redlines-box { font-size: 8.5pt; line-height: 1.22; padding: 3.2pt 7pt; margin: 3pt 0 3pt 0; }
.routing-note {
  font-size: 8.0pt;
  line-height: 1.20;
  margin: 2.5pt 0 2pt 0;
  padding-top: 2pt;
  break-after: page;
  page-break-after: always;
}
"""

PER_BRIEF_EXTRA_CSS: Dict[str, str] = {
    "PB-3A_Parliamentary_Constituency_and_Local_Government_Briefing.pdf": (
        _PB3_BASE_CSS
        + "body { line-height: 1.35; }\n"
        + "p { margin: 0 0 5.4pt 0; }\n"
        + "img { max-height: 118mm; }\n"
    ),
    "PB-3B_Prudential_Lending_and_Regulatory_Clearance_Briefing.pdf": (
        _PB3_BASE_CSS
        + "body { line-height: 1.37; }\n"
        + "h2 { margin: 10pt 0 5pt 0; }\n"
        + "p { margin: 0 0 5.8pt 0; }\n"
        + "td { padding: 4.6pt 4.8pt; }\n"
        + "figure { margin: 9pt 0 9pt 0; }\n"
        + "img { max-height: 132mm; }\n"
    ),
    "PB-3C_Fiscal_Rules_Public_Accounting_and_Green_Book_Delivery.pdf": (
        _PB3_BASE_CSS
        + "body { line-height: 1.35; }\n"
        + "p { margin: 0 0 5.4pt 0; }\n"
        + "img { max-height: 123mm; }\n"
        + ".sign-banner { font-size: 8.8pt; padding: 5.5pt 8pt; margin: 6pt 0 7pt 0; }\n"
        + "table { font-size: 9.0pt; line-height: 1.38; margin: 7pt 0 8pt 0; }\n"
        + "th { padding: 6pt 5.5pt; }\n"
        + "td { padding: 6.2pt 5.5pt; }\n"
        + ".table-footnote { font-size: 8.4pt; margin: 5pt 0 8pt 0; }\n"
    ),
    "PB-3D_A_Better_Mortgage_Safety_Net_Homeowner_Brief.pdf": _PB3_BASE_CSS + "img { max-height: 128mm; }\n",
    "PB-2A_Parliamentary_and_Constituency_Briefing.pdf": (
        _PB2_SPINE_FIT_CSS
        + "h2.sec-heading { margin: 6.5pt 0 3.5pt 0; }\n"
        + "figure { margin: 3.5pt 0 4pt 0; padding: 3pt; }\n"
        + "img { max-height: 100mm; }\n"
    ),
    "PB-2B_Sector_Solvency_and_OfS_2026_63_Consultation.pdf": (
        _PB2_SPINE_FIT_CSS
        + "h2.sec-heading { margin: 6.5pt 0 3.5pt 0; }\n"
        + "figure { margin: 4pt 0 4.5pt 0; padding: 3.5pt; }\n"
        + "img { max-height: 112mm; }\n"
    ),
    "PB-2C_Fiscal_Rules_Public_Accounting_and_S11001_Capital_Delivery.pdf": (
        _PB2_SPINE_FIT_CSS
        + "h2.sec-heading { margin: 5.5pt 0 3.0pt 0; }\n"
        + "table.compact-table td { padding: 1.7pt 3.5pt; }\n"
        + "figure { margin: 3pt 0 3.5pt 0; padding: 2.5pt; }\n"
        + "img { max-height: 98mm; }\n"
    ),
    "PB-2D_Public_Student_and_Family_Overview.pdf": (
        "body { font-size: 10.0pt; line-height: 1.31; }\n"
        "p { margin: 0 0 4.2pt 0; }\n"
        "ul, ol { margin: 0 0 4.0pt 0; }\n"
        "li { margin-bottom: 2.0pt; }\n"
        "blockquote { padding: 3.5pt 7.5pt; margin: 3.5pt 0 4.0pt 0; }\n"
        "figure { margin: 5.5pt 0 5.5pt 0; }\n"
        "img { max-height: 118mm; }\n"
    ),
}

A4_CHART_OVERRIDES: Dict[str, str] = {
    "pp2_fig0_two_pockets.png": "a4_pp2_fig0_two_pockets.png",
    "pb2a_fig1_two_pockets.png": "a4_pb2a_fig1_two_pockets.png",
    "pb2d_fig1_two_pockets.png": "a4_pb2d_fig1_two_pockets.png",
    "pb2a_fig2_fairness_and_family_relief.png": "a4_pb2a_fig2_fairness_and_family_relief.png",
    "pb2d_fig2_fairness_and_family_relief.png": "a4_pb2d_fig2_fairness_and_family_relief.png",
    "pp2_fig1_waterfall_debt_and_rab.png": "a4_pp2_fig1_waterfall_debt_and_rab.png",
    "pp2_fig2_spts_ramp_and_queue.png": "a4_pp2_fig2_spts_ramp_and_queue.png",
    "pp2_fig3_choice_b_net_trac.png": "a4_pp2_fig3_choice_b_net_trac.png",
    "pp2_fig5_debt_and_fiscal.png": "a4_pp2_fig5_debt_and_fiscal.png",
    "pb2_fig_course_funding_split.png": "a4_pb2_fig_course_funding_split.png",
    "fig_p4_who_pays.png": "a4_fig_p4_who_pays.png",
    "fig_p4_50yr_trajectory.png": "a4_fig_p4_50yr_trajectory.png",
    "fig_p4_stress_matrix.png": "a4_fig_p4_stress_matrix.png",
}


def _inline_md(text: str) -> str:
    """Convert inline Markdown (**bold**, *italic*) to safe HTML (supports nested *italic* inside **bold**)."""
    escaped = html.escape(text, quote=False)
    # Bold first (non-greedy so nested *italic* inside **bold** renders cleanly), then italic
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", escaped)
    return escaped


def _resolve_chart_path(md_path: Path, rel_img: str, chart_mode: str) -> Path:
    base_path = (md_path.parent / rel_img).resolve()
    if chart_mode == "a4":
        override_name = A4_CHART_OVERRIDES.get(base_path.name)
        if override_name:
            cand = A4_CHARTS_DIR / override_name
            if cand.exists():
                return cand
    return base_path


def _img_to_data_uri(img_path: Path) -> str:
    raw = img_path.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _parse_pipe_row(line: str) -> List[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def markdown_to_html_body(md_path: Path, chart_mode: str = "a4") -> str:
    """Parse Project DELTA Policy Brief Markdown cleanly into semantic HTML."""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    out: List[str] = []
    i = 0
    n = len(lines)
    seen_spine_heading = False

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Horizontal rule: before spine heading = decorative rule; after spine heading = explicit page break (<hr />)
        if stripped == "---":
            if not seen_spine_heading:
                out.append('<div class="header-rule"></div>')
            else:
                out.append("<hr />")
            i += 1
            continue

        # Headings
        m_h = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if m_h:
            level = len(m_h.group(1))
            title_html = _inline_md(m_h.group(2).strip())
            if level == 1:
                out.append(f'<h1 class="doc-title">{title_html}</h1>')
            elif level == 2:
                if "Page 1 Shared Spine" in stripped:
                    seen_spine_heading = True
                    out.append(f'<h2 class="spine-heading">{title_html}</h2>')
                else:
                    out.append(f'<h2 class="sec-heading">{title_html}</h2>')
            else:
                out.append(f'<h3 class="sub-heading">{title_html}</h3>')
            i += 1
            continue

        # Blockquote (Independent Commission Notice)
        if stripped.startswith("> "):
            bq_lines: List[str] = []
            while i < n and lines[i].strip().startswith("> "):
                bq_lines.append(lines[i].strip()[2:])
                i += 1
            bq_text = " ".join(bq_lines)
            out.append(f'<blockquote class="commission-notice">{_inline_md(bq_text)}</blockquote>')
            continue

        # Figure embed + optional immediately following italic caption
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if m_img:
            alt_text = html.escape(m_img.group(1), quote=True)
            rel_img = m_img.group(2).strip()
            img_path = _resolve_chart_path(md_path, rel_img, chart_mode=chart_mode)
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
            fig_cls = "chart-figure a4-chart" if (chart_mode == "a4" and img_path.parent == A4_CHARTS_DIR) else "chart-figure"
            out.append(
                f'<figure class="{fig_cls}">'
                f'<img src="{data_uri}" alt="{alt_text}" />'
                f"{caption_html}</figure>"
            )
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
                # Preserve leading "  of which:" indentation check from raw first cell
                first_raw = raw_line.strip().lstrip("|").split("|")[0]
                is_of_which = first_raw.startswith("  of which:") or first_raw.lstrip().startswith("of which:")
                cells = _parse_pipe_row(raw_line)
                is_subtotal = cells[0].startswith("**") and cells[0].endswith("**")
                is_memo = cells[0].startswith("Memo:")
                body_rows.append((cells, is_of_which, is_subtotal, is_memo))
                i += 1

            # Check if immediately followed by italic source footnote
            table_note_html = ""
            j = i
            while j < n and not lines[j].strip():
                j += 1
            if j < n and lines[j].strip().startswith("*Source:") and lines[j].strip().endswith("*"):
                table_note_html = f'<p class="table-footnote">{_inline_md(lines[j].strip()[1:-1])}</p>'
                i = j + 1

            dense_cls = " compact-table" if len(headers) >= 6 else ""
            tbl_html = [f'<div class="table-wrap"><table class="data-table{dense_cls}"><thead><tr>']
            for h_idx, h_cell in enumerate(headers):
                al = aligns[h_idx] if h_idx < len(aligns) else "left"
                tbl_html.append(f'<th class="align-{al}">{_inline_md(h_cell)}</th>')
            tbl_html.append("</tr></thead><tbody>")
            for cells, is_of_which, is_subtotal, is_memo in body_rows:
                row_cls_parts: List[str] = []
                if is_of_which:
                    row_cls_parts.append("row-of-which")
                if is_subtotal:
                    row_cls_parts.append("row-subtotal")
                if is_memo:
                    row_cls_parts.append("row-memo")
                cls_attr = f' class="{" ".join(row_cls_parts)}"' if row_cls_parts else ""
                tbl_html.append(f"<tr{cls_attr}>")
                for c_idx, cell in enumerate(cells):
                    al = aligns[c_idx] if c_idx < len(aligns) else "left"
                    tbl_html.append(f'<td class="align-{al}">{_inline_md(cell)}</td>')
                tbl_html.append("</tr>")
            tbl_html.append("</tbody></table>")
            if table_note_html:
                tbl_html.append(table_note_html)
            tbl_html.append("</div>")
            out.append("".join(tbl_html))
            continue

        # Unordered list
        if stripped.startswith("* ") or stripped.startswith("- "):
            items: List[str] = []
            while i < n and (lines[i].strip().startswith("* ") or lines[i].strip().startswith("- ")):
                items.append(f"<li>{_inline_md(lines[i].strip()[2:])}</li>")
                i += 1
            out.append(f'<ul>{"".join(items)}</ul>')
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_txt = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f"<li>{_inline_md(item_txt)}</li>")
                i += 1
            out.append(f'<ol>{"".join(items)}</ol>')
            continue

        # Paragraph (including metadata lines with trailing double spaces)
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
                or re.match(r"^\d+\.\s+", cur_s)
                or re.match(r"^!\[", cur_s)
            ):
                break
            para_lines.append(cur)
            i += 1

        # Handle metadata block immediately after H1
        if not seen_spine_heading and para_lines[0].strip().startswith("**Functional Brief"):
            meta_html = "<br />".join(_inline_md(pl.strip()) for pl in para_lines)
            out.append(f'<p class="meta-block">{meta_html}</p>')
        elif len(para_lines) == 1 and para_lines[0].strip().startswith("*Transparency Routing:") and para_lines[0].strip().endswith("*"):
            out.append(f'<p class="routing-note">{_inline_md(para_lines[0].strip()[1:-1])}</p>')
        elif len(para_lines) == 1 and para_lines[0].strip().startswith("**Sign convention:**"):
            out.append(f'<p class="sign-banner">{_inline_md(para_lines[0].strip())}</p>')
        elif len(para_lines) == 1 and para_lines[0].strip().startswith("**Four Hard Red Lines:**"):
            out.append(f'<div class="redlines-box">{_inline_md(para_lines[0].strip())}</div>')
        else:
            para_html = " ".join(_inline_md(pl.strip()) for pl in para_lines)
            out.append(f"<p>{para_html}</p>")

    return "\n".join(out)


def load_policy_brief_css(footer_label: str, *, for_chrome: bool = False, header_label: str = "") -> str:
    """Load canonical UK Parliament / GOV.UK stylesheet from `templates/policy_brief.css`."""
    css_text = POLICY_BRIEF_CSS_PATH.read_text(encoding="utf-8")
    if header_label:
        css_header = header_label.replace("\\", "\\\\").replace('"', '\\"')
        css_text = css_text.replace('@top-left {\n    content: "";', f'@top-left {{\n    content: "{css_header}";')
    if for_chrome:
        from pdf_postprocess import FOOTER_TEXT  # type: ignore

        css_footer = FOOTER_TEXT.replace("\\", "\\\\").replace('"', '\\"')
        css_text = css_text.replace("content: element(docFooter);", f'content: "{css_footer}";')
        css_text = css_text.replace("content: string(doc-footer);", f'content: "{css_footer}";')
        css_text = css_text + "\n.running-footer { display: none; }\n"
    return css_text


def _derive_pb_header(title: str) -> str:
    m = re.search(r"Policy Brief\s+([1-4][A-D])\s*[—-]\s*(.*?)(?:\s*\(|$)", title)
    if m:
        code, short = m.group(1), m.group(2).strip()
        if len(short) > 54:
            short = short[:51].rstrip() + "…"
        return f"Project DELTA  |  PB-{code} — {short}"
    return "Project DELTA  |  Policy Brief"


def build_html_document(
    title: str,
    footer_label: str,
    body_html: str,
    *,
    for_chrome: bool = False,
    extra_css: str = "",
    header_label: str = "",
) -> str:
    """Wrap HTML body in publication-grade A4 CSS Paged Media template backed by `templates/policy_brief.css`."""
    from pdf_postprocess import BRAND_BAR_HTML, RUNNING_FOOTER_HTML  # type: ignore

    resolved_header = header_label or _derive_pb_header(title)
    css_text = load_policy_brief_css(footer_label, for_chrome=for_chrome, header_label=resolved_header)
    if extra_css:
        css_text = css_text + "\n" + extra_css
    footer_attr = html.escape(footer_label, quote=True)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{html.escape(title)}</title>
<style>
{css_text}
</style>
</head>
<body>
{RUNNING_FOOTER_HTML}
<div class="doc-footer-source" data-footer="{footer_attr}"></div>
{BRAND_BAR_HTML}
{body_html}
</body>
</html>
"""


def _weasyprint_available() -> bool:
    try:
        import weasyprint  # noqa: F401
        return True
    except Exception:
        return False


def render_pdf_with_weasyprint(html_content: str, pdf_path: Path) -> None:
    import weasyprint  # type: ignore

    weasyprint.HTML(string=html_content, base_url=str(ROOT)).write_pdf(str(pdf_path))


def render_pdf_with_chrome(html_content: str, pdf_path: Path) -> None:
    if not CHROME_BIN.exists():
        raise FileNotFoundError(f"Google Chrome not found at {CHROME_BIN}")
    with tempfile.TemporaryDirectory(prefix="delta_pb_pdf_") as tmpdir:
        html_file = Path(tmpdir) / "brief.html"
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
    from pdf_postprocess import stamp_footer_links  # type: ignore

    stamp_footer_links(pdf_path)


def build_all_pdfs(chart_mode: str = "a4", engine: str = "auto", pillar: int = 2) -> List[Path]:
    use_weasyprint = (engine == "weasyprint") or (engine == "auto" and _weasyprint_available())
    engine_label = "weasyprint" if use_weasyprint else "chrome"
    brief_dir = PB3_DIR if pillar == 3 else PB2_DIR
    specs = PB3_BRIEF_SPECS if pillar == 3 else BRIEF_SPECS
    outputs: List[Path] = []
    for md_name, pdf_name, footer_label in specs:
        md_path = brief_dir / md_name
        pdf_path = brief_dir / pdf_name
        body_html = markdown_to_html_body(md_path, chart_mode=chart_mode)
        extra_css = PER_BRIEF_EXTRA_CSS.get(pdf_name, "")
        doc_html = build_html_document(
            title=footer_label,
            footer_label=footer_label,
            body_html=body_html,
            for_chrome=not use_weasyprint,
            extra_css=extra_css,
        )
        if use_weasyprint:
            from pdf_postprocess import assert_clean_rendered_html  # type: ignore

            assert_clean_rendered_html(doc_html, pdf_name)
            render_pdf_with_weasyprint(doc_html, pdf_path)
        else:
            from pdf_postprocess import assert_clean_rendered_html  # type: ignore

            assert_clean_rendered_html(doc_html, pdf_name)
            render_pdf_with_chrome(doc_html, pdf_path)
        outputs.append(pdf_path)
        print(f"[PDF] {pdf_path.relative_to(ROOT)} ({pdf_path.stat().st_size:,} bytes; mode={chart_mode}; engine={engine_label})")
    return outputs


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build A4 PDFs for Project DELTA Policy Briefs (Pillar 2 or Pillar 3).")
    parser.add_argument(
        "--pillar",
        type=int,
        choices=(2, 3),
        default=2,
        help="Target Pillar brief set to build: 2 (PB-2A..C) or 3 (PB-3A..D) (default: 2).",
    )
    parser.add_argument(
        "--chart-mode",
        choices=("web", "a4"),
        default="a4",
        help="Use 'web' for existing landscape charts or 'a4' for A4-print-optimised vertical charts (default: a4).",
    )
    parser.add_argument(
        "--engine",
        choices=("auto", "weasyprint", "chrome"),
        default="auto",
        help="PDF rendering engine: WeasyPrint when available, falling back to headless Chrome (default: auto).",
    )
    args = parser.parse_args(argv)
    build_all_pdfs(chart_mode=args.chart_mode, engine=args.engine, pillar=args.pillar)
    return 0


if __name__ == "__main__":
    sys.exit(main())
