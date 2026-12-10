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
CHARTS_DIR = ROOT / "outputs" / "locked_tables" / "charts"
A4_CHARTS_DIR = CHARTS_DIR / "a4_print"
CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

BRIEF_SPECS: List[Tuple[str, str, str]] = [
    (
        "policy_brief_2a_parliamentary_and_constituency_briefing.md",
        "PB-2A_Parliamentary_and_Constituency_Briefing.pdf",
        "Project DELTA Policy Brief 2A — Parliamentary and Constituency Briefing (Model v0.4.1)",
    ),
    (
        "policy_brief_2b_sector_solvency_and_ofs_2026_63_consultation.md",
        "PB-2B_Sector_Solvency_and_OfS_2026_63_Consultation.pdf",
        "Project DELTA Policy Brief 2B — Sector Solvency and OfS 2026.63 Consultation (Model v0.4.1)",
    ),
    (
        "policy_brief_2c_fiscal_rules_public_accounting_and_s_11001_capital_delivery.md",
        "PB-2C_Fiscal_Rules_Public_Accounting_and_S11001_Capital_Delivery.pdf",
        "Project DELTA Policy Brief 2C — Fiscal Rules, Public Accounting and S.11001 Capital Delivery (Model v0.4.1)",
    ),
]

A4_CHART_OVERRIDES: Dict[str, str] = {
    "pp2_fig0_two_pockets.png": "a4_pp2_fig0_two_pockets.png",
    "pb2a_fig2_fairness_and_family_relief.png": "a4_pb2a_fig2_fairness_and_family_relief.png",
    "pp2_fig1_waterfall_debt_and_rab.png": "a4_pp2_fig1_waterfall_debt_and_rab.png",
    "pp2_fig2_spts_ramp_and_queue.png": "a4_pp2_fig2_spts_ramp_and_queue.png",
    "pp2_fig3_choice_b_net_trac.png": "a4_pp2_fig3_choice_b_net_trac.png",
    "pp2_fig5_debt_and_fiscal.png": "a4_pp2_fig5_debt_and_fiscal.png",
}


def _inline_md(text: str) -> str:
    """Convert inline Markdown (**bold**, *italic*) to safe HTML."""
    escaped = html.escape(text, quote=False)
    # Bold first, then italic
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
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
    seen_first_hr = False
    seen_spine_end = False

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Horizontal rule
        if stripped == "---":
            if not seen_first_hr:
                seen_first_hr = True
                out.append('<hr class="header-rule" />')
            elif not seen_spine_end:
                seen_spine_end = True
                out.append('<div class="page-break"></div>')
            else:
                out.append('<hr class="section-rule" />')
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
                cls = "spine-heading" if "Page 1 Shared Spine" in stripped else "sec-heading"
                out.append(f'<h2 class="{cls}">{title_html}</h2>')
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
        joined_raw = "\n".join(para_lines)
        if not seen_first_hr and para_lines[0].strip().startswith("**Functional Brief"):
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


def build_html_document(title: str, footer_label: str, body_html: str) -> str:
    """Wrap HTML body in publication-grade A4 CSS Paged Media template."""
    css_footer = footer_label.replace("\\", "\\\\").replace('"', '\\"')
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{html.escape(title)}</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 9.5mm 12mm 11.5mm 12mm;
    @bottom-left {{
      content: "{css_footer}";
      font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      font-size: 7.2pt;
      color: #64748B;
    }}
    @bottom-right {{
      content: "Page " counter(page) " of " counter(pages);
      font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      font-size: 7.2pt;
      font-weight: 600;
      color: #475569;
    }}
  }}

  * {{
    box-sizing: border-box;
  }}

  html, body {{
    margin: 0;
    padding: 0;
    background: #FFFFFF;
    color: #0F172A;
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", "Segoe UI", Arial, sans-serif;
    font-size: 8.2pt;
    line-height: 1.31;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}

  .doc-title {{
    font-size: 14.2pt;
    line-height: 1.14;
    font-weight: 800;
    color: #12436D;
    margin: 0 0 3px 0;
    letter-spacing: -0.015em;
  }}

  .meta-block {{
    font-size: 7.7pt;
    line-height: 1.28;
    color: #334155;
    margin: 0 0 5px 0;
  }}

  .header-rule {{
    border: none;
    border-top: 1.8pt solid #12436D;
    margin: 0 0 6px 0;
  }}

  .section-rule {{
    border: none;
    border-top: 0.7pt solid #CBD5E1;
    margin: 6px 0;
  }}

  .page-break {{
    page-break-before: always;
    break-before: page;
  }}

  h2.spine-heading, h2.sec-heading {{
    font-size: 10.8pt;
    font-weight: 800;
    color: #12436D;
    margin: 6px 0 4px 0;
    padding-bottom: 2px;
    border-bottom: 1.3pt solid #28A197;
    page-break-after: avoid;
    break-after: avoid;
  }}

  h2.spine-heading {{
    margin-top: 0;
  }}

  h3.sub-heading {{
    font-size: 9.2pt;
    font-weight: 700;
    color: #12436D;
    margin: 4.5px 0 2.5px 0;
    page-break-after: avoid;
    break-after: avoid;
  }}

  p {{
    margin: 0 0 4px 0;
    text-align: left;
  }}

  ul, ol {{
    margin: 0 0 4.5px 0;
    padding-left: 14px;
  }}

  li {{
    margin: 0 0 2.2px 0;
  }}

  .commission-notice {{
    margin: 3px 0 5px 0;
    padding: 4.5px 8px;
    background: #F1F5F9;
    border-left: 2.8pt solid #12436D;
    font-size: 7.35pt;
    line-height: 1.27;
    color: #1E293B;
    break-inside: avoid;
  }}

  .redlines-box {{
    margin: 4px 0 4px 0;
    padding: 4.5px 8px;
    background: #FEF2EB;
    border-left: 2.8pt solid #F46A25;
    font-size: 7.8pt;
    line-height: 1.29;
    color: #1E293B;
    break-inside: avoid;
  }}

  .routing-note {{
    font-size: 7.25pt;
    line-height: 1.26;
    font-style: italic;
    color: #475569;
    margin: 3px 0 0 0;
    padding-top: 3.5px;
    border-top: 0.6pt solid #CBD5E1;
  }}

  .sign-banner {{
    font-size: 7.6pt;
    background: #EDF4FA;
    border-left: 2.5pt solid #12436D;
    padding: 3.5px 7px;
    margin: 3px 0 4px 0;
    color: #0F172A;
    page-break-after: avoid;
    break-after: avoid;
  }}

  .chart-figure {{
    margin: 5px 0 6px 0;
    padding: 5px 5px 4px 5px;
    background: #FFFFFF;
    border: 0.7pt solid #E2E8F0;
    border-radius: 3px;
    break-inside: avoid;
    page-break-inside: avoid;
  }}

  .chart-figure img {{
    display: block;
    width: 100%;
    height: auto;
    max-height: 168mm;
    object-fit: contain;
    margin: 0 auto;
  }}

  .chart-figure figcaption {{
    margin-top: 4px;
    font-size: 7.4pt;
    line-height: 1.28;
    font-style: italic;
    color: #334155;
  }}

  .table-wrap {{
    margin: 4px 0 6px 0;
    break-inside: avoid;
    page-break-inside: avoid;
  }}

  table.data-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 7.7pt;
    line-height: 1.28;
  }}

  table.data-table.compact-table {{
    font-size: 6.9pt;
    line-height: 1.20;
  }}

  table.data-table thead th {{
    background: #12436D;
    color: #FFFFFF;
    font-weight: 700;
    padding: 3.5px 4.5px;
    border: 0.5pt solid #12436D;
    vertical-align: bottom;
  }}

  table.data-table tbody td {{
    padding: 2.8px 4.5px;
    border-bottom: 0.5pt solid #CBD5E1;
    vertical-align: top;
  }}

  table.data-table.compact-table thead th,
  table.data-table.compact-table tbody td {{
    padding: 2.3px 3.5px;
  }}

  table.data-table tbody tr:nth-child(even) {{
    background: #F8FAFC;
  }}

  table.data-table tbody tr.row-of-which td:first-child {{
    padding-left: 14px;
    font-style: italic;
    color: #334155;
  }}

  table.data-table tbody tr.row-subtotal {{
    background: #EDF4FA !important;
    border-top: 1pt solid #12436D;
    border-bottom: 1pt solid #12436D;
  }}

  table.data-table tbody tr.row-memo {{
    background: #FEF2EB !important;
    font-style: italic;
  }}

  .align-left {{ text-align: left; }}
  .align-right {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .align-center {{ text-align: center; }}

  .table-footnote {{
    margin: 3.5px 0 0 0;
    font-size: 6.95pt;
    line-height: 1.26;
    font-style: italic;
    color: #475569;
  }}
</style>
</head>
<body>
{body_html}
</body>
</html>
"""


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


def build_all_pdfs(chart_mode: str = "a4") -> List[Path]:
    outputs: List[Path] = []
    for md_name, pdf_name, footer_label in BRIEF_SPECS:
        md_path = PB2_DIR / md_name
        pdf_path = PB2_DIR / pdf_name
        body_html = markdown_to_html_body(md_path, chart_mode=chart_mode)
        doc_html = build_html_document(title=footer_label, footer_label=footer_label, body_html=body_html)
        render_pdf_with_chrome(doc_html, pdf_path)
        outputs.append(pdf_path)
        print(f"[PDF] {pdf_path.relative_to(ROOT)} ({pdf_path.stat().st_size:,} bytes; mode={chart_mode})")
    return outputs


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build A4 PDFs for Project DELTA Policy Briefs 2A, 2B, and 2C.")
    parser.add_argument(
        "--chart-mode",
        choices=("web", "a4"),
        default="a4",
        help="Use 'web' for existing landscape charts or 'a4' for A4-print-optimised vertical charts (default: a4).",
    )
    args = parser.parse_args(argv)
    build_all_pdfs(chart_mode=args.chart_mode)
    return 0


if __name__ == "__main__":
    sys.exit(main())
