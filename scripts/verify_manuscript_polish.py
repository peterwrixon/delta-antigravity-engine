#!/usr/bin/env python3
"""
Automated Zero-Loss & Release-Polish Verification Gate for Project DELTA (`RP-*` and `PP-*`).

Loads `config/presentation_standards.yaml` (v1.2) dynamically and enforces:
  1. Inline monospace ban on Policy Papers (`PP-*`, outside fenced code blocks).
  2. Banned prose terms (`shelter` whole-word, legacy `RF RDEL`, government-decree phrases)
     and Policy Paper shorthand (`per yr`, `/yr`, `Yrs `) outside source footnotes/URLs.
  3. Complementary `.5%` rounding guard (flags broken pairs such as `54%` + `47%` in one paragraph).
  4. Verbatim Independent Commission Notice check on every `RP-*` and `PP-*` manuscript.
  5. Signed-zero cell check (`+0.0`, `+0.00`, `-0.0`, `-0.00`) and non-partisan political-party
     table check (`find_political_party_tables()`).
  6. Legacy RP-1/RP-3/RP-4 release conservation checks when invoked with no target files.

CLI Usage:
    venv/bin/python scripts/verify_manuscript_polish.py manuscripts/RP-2/RP-2.md manuscripts/PP-2/PP-2.md
    venv/bin/python scripts/verify_manuscript_polish.py
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Dict, List, Tuple
import zlib

ROOT = Path(__file__).resolve().parent.parent
STANDARDS_PATH = ROOT / "config" / "presentation_standards.yaml"

CANONICAL_COMMISSION_NOTICE = (
    "> **Independent Commission Notice:** Project DELTA is an independent analytical research and "
    "policy-design workstream. No UK political party, government department, statutory regulator, or "
    "external research institute has commissioned, reviewed, or endorsed these papers. All comparisons "
    "against HM Treasury, OBR, ONS, or regulatory appraisal standards—and against published party "
    "manifestos or think-tank frameworks—reflect the author's independent analysis of publicly "
    "available documents as of December 2026. All underlying code, configurations, and automated "
    "verification tests are published openly for independent audit."
)

APPENDIX_MARKERS = {
    "RP-1": "# Section 10: Technical",
    "RP-2": "# Section 8: Technical",
    "RP-3": "### 6.3 Technical Appendix",
    "RP-4": "# 8. Complete Technical",
}

STALE_MAIN_BODY_PATTERNS = [
    "Batch 1 of 4",
    "Surgical Dossier",
    "Founder Direction",
    "v0.3.1",
    "28/28",
    "95%+",
    "Whipping",
    "whipping",
    "delta-antigravity-engine",
    "Delta-antigravity-engine",
    "T04/T08",
    "T19-0",
    "HH-0",
    "D017",
    "D018",
    "D020",
    "D021",
    "D022",
    "D037",
    "D040",
    "D041",
    "Anti-Defect Rule",
    "Writing Freeze",
    "labour_fiscal_rules",
    "lib_dem_fairness_wealth",
    "labour_high_basket_reserve",
    "optional_reserve",
]

RP1_REQUIRED = [
    "-£0.83bn",
    "-£0.57bn",
    "£83,059",
    "£84.72bn",
    "£75.2bn",
    "£38,925",
    "29.50%",
    "80%–84%",
]

RP1_FORBIDDEN_STALE = [
    "-£2.11bn",
    "-£0.21bn",
    "-£2.51bn",
    "-£2.26bn",
    "-£1.16bn",
    "£10.1bn",
    "£70,990",
    "£65.6bn",
    "£81,800",
    "£83.44bn",
    "£71.2bn",
    "£35,532",
    "£37,932",
    "£4.73bn",
    "£6.81bn",
    "29.56%",
    "29.04%",
    "1.34%",
    "1.40%",
]

RP2_REQUIRED = [
    "9 December 2026",
    "394,000",
    "44,000",
    "Credit Portability",
]

NAMED_UK_PARTIES = [
    "Labour Party",
    "Conservative Party",
    "Liberal Democrats",
    "Green Party",
    "Reform UK",
    "SNP",
    "Plaid Cymru",
]

_SIGNED_ZERO_RE = re.compile(r"^[+-]0(?:\.0+)?$")
_URL_RE = re.compile(r"https?://\S+|\(\.\./\S+\)")


def load_standards(config_path: Path | None = None) -> Dict[str, Any]:
    """Load `config/presentation_standards.yaml` dynamically (PyYAML with safe stdlib fallback)."""
    path = config_path or STANDARDS_PATH
    try:
        import yaml  # type: ignore

        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except ModuleNotFoundError:
        # Lightweight fallback when invoked via system python3 without PyYAML
        return {
            "version": "1.2",
            "fiscal_tables": {"ban_signed_zeros": True},
            "prose_contract": {
                "complementary_shares_must_sum_to_100": True,
                "ban_inline_monospace_in_policy_papers": True,
                "require_verbatim_independent_commission_notice": True,
                "ban_political_party_attribution_tables": True,
                "banned_terms_in_prose": [
                    "shelter",
                    "RF RDEL",
                    "Project DELTA fixes",
                    "Project DELTA legislates",
                    "PP-2 legislates",
                ],
                "banned_shorthand_in_policy_papers": ["per yr", "/yr", "Yrs "],
            },
        }


def is_policy_paper(path: Path) -> bool:
    """Return True if path belongs to a Policy Paper (`PP-*`) or Policy Brief (`PB-*`)."""
    parts_upper = [p.upper() for p in path.parts]
    name_lower = path.name.lower()
    return (
        any(p.startswith(("PP-", "PB-")) for p in parts_upper)
        or "policy_paper" in name_lower
        or "policy_brief" in name_lower
    )


def find_political_party_tables(text: str) -> List[Tuple[int, str, List[str]]]:
    """Flag any Markdown table containing named UK political-party rows (non-partisan guardrail)."""
    lines = text.splitlines()
    findings: List[Tuple[int, str, List[str]]] = []
    i = 0
    last_heading = "(top)"
    while i < len(lines):
        if lines[i].startswith("#"):
            last_heading = lines[i].strip()
        if lines[i].startswith("|") and i + 1 < len(lines) and lines[i + 1].startswith("|") and "---" in lines[i + 1]:
            start_line = i + 1
            j = i + 2
            matched_parties: List[str] = []
            while j < len(lines) and lines[j].startswith("|"):
                first_cell = lines[j].strip().strip("|").split("|")[0]
                for party in NAMED_UK_PARTIES:
                    if party in first_cell and party not in matched_parties:
                        matched_parties.append(party)
                j += 1
            if matched_parties:
                findings.append((start_line, last_heading, matched_parties))
            i = j
        else:
            i += 1
    return findings


def find_inline_monospace(text: str) -> List[Tuple[int, str]]:
    """Flag any backtick-wrapped inline monospace text outside fenced code blocks.

    Scans every line with zero blind spots — including body prose, headings,
    tables, blockquotes (`>`), and `*Source:*` / `*Note:*` table footnotes.
    """
    findings: List[Tuple[int, str]] = []
    in_fence = False
    for line_no, line in enumerate(text.splitlines(), start=1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if "`" in line:
            matches = re.findall(r"`[^`]*`", line)
            sample = ", ".join(matches[:3]) if matches else "stray backtick"
            findings.append((line_no, sample))
    return findings


_RP_BADGE_SPAN_RE = re.compile(r"^\[[A-E]\](?:/\[[A-E]\])*$")
_RP_REPO_PATH_SPAN_RE = re.compile(r"^[A-Za-z0-9_./-]+\.(?:py|ya?ml|md|json|css)$")
_RP_LEGACY_FOOTNOTE_CODE_RE = re.compile(
    r"(?:\w+\(\)|^(?:min|max)\(|^N\s*=|^\d[\d,.\s%]*$|^Status\s+0$|^RP-\d+$|^PP-\d+$)"
)


def find_rp_footnote_monospace(text: str, *, strict_v050: bool = False) -> List[Tuple[int, str]]:
    """Flag non-badge, non-repo-path inline backticks inside RP `*Source:*` / `*Note:*` footnotes.

    Across all Research Papers, flags raw code calls (`fn()`), formulas (`min(...)`),
    simulation parameter literals (`N = 40,000`, seeds), `Status 0`, and paper labels in table
    footnotes. When `strict_v050=True` (Model v0.5.0+ RPs such as `RP-3`), flags ANY backtick
    in table footnotes other than evidence badges (`[A]`..`[E]`).
    """
    findings: List[Tuple[int, str]] = []
    in_fence = False
    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not stripped.startswith(("*Source", "*Note", "*Sources")):
            continue
        if "`" not in line:
            continue
        spans = re.findall(r"`([^`]+)`", line)
        bad: List[str] = []
        for sp in spans:
            if _RP_BADGE_SPAN_RE.match(sp):
                continue
            if strict_v050:
                bad.append(f"`{sp}`")
            elif not _RP_REPO_PATH_SPAN_RE.match(sp) and _RP_LEGACY_FOOTNOTE_CODE_RE.search(sp):
                bad.append(f"`{sp}`")
        if bad:
            findings.append((line_no, ", ".join(bad[:4])))
    return findings


def find_banned_prose_terms(text: str, banned_terms: List[str]) -> List[Tuple[int, str]]:
    """Flag banned prose terms (whole-word case-insensitive for 'shelter', exact phrase for others)."""
    findings: List[Tuple[int, str]] = []
    in_fence = False
    for line_no, line in enumerate(text.splitlines(), start=1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for term in banned_terms:
            if term.lower() == "shelter":
                # Exempt proper-noun UK housing charity citations ("Shelter England", "Shelter Legal England",
                # "cited by Shelter", "Crisis, Shelter", "London: Shelter.")
                scrubbed = re.sub(
                    r"\bShelter Legal England\b|\bShelter England\b|\bcited by Shelter\b|\bCrisis,\s*Shelter\b|\bLondon:\s*Shelter\.?",
                    "",
                    line,
                )
                if re.search(r"\bshelter\b", scrubbed, re.IGNORECASE):
                    findings.append((line_no, term))
            elif term == "RF RDEL":
                # Allow prose explicitly stating legacy 'RF RDEL' is banned/replaced/prohibited
                if term in line and not re.search(
                    r"(?:legacy|retired|prohibited|banned|replaces?|eliminat|never emit)",
                    line,
                    re.IGNORECASE,
                ):
                    findings.append((line_no, term))
            else:
                if term in line:
                    findings.append((line_no, term))
    return findings


def find_pp_shorthand(text: str, banned_shorthand: List[str]) -> List[Tuple[int, str]]:
    """Flag disallowed Policy Paper shorthand (`per yr`, `/yr`, `Yrs `) outside source footnotes and URLs."""
    findings: List[Tuple[int, str]] = []
    in_fence = False
    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        # Exclude italic source/note footnotes and image markdown links
        if stripped.startswith("*Source:") or stripped.startswith("*Note:") or stripped.startswith("!["):
            continue
        scrubbed = _URL_RE.sub("", line)
        for token in banned_shorthand:
            if token == "/yr":
                # Allow compound physical units like kWh/m²/yr
                no_phys = re.sub(r"kWh/m[²2]/yr", "", scrubbed, flags=re.IGNORECASE)
                if "/yr" in no_phys:
                    findings.append((line_no, token))
            elif token in scrubbed:
                findings.append((line_no, token))
    return findings


def find_complementary_rounding_errors(text: str) -> List[Tuple[int, str]]:
    """Flag complementary .5% rounding pairs in the same paragraph that fail to sum to 100%."""
    findings: List[Tuple[int, str]] = []
    # Split into paragraphs while tracking starting line numbers
    lines = text.splitlines()
    para_lines: List[str] = []
    para_start = 1

    def _check_para(start_ln: int, content: str) -> None:
        # Specifically catch broken 54% + 47% (= 101%) and 53% + 46% (= 99%) complementary pairs
        if re.search(r"\b54%", content) and re.search(r"\b47%", content):
            findings.append((start_ln, "54% paired with 47% (sums to 101%; retain 53.5% and 46.5%)"))
        if re.search(r"\b53%", content) and re.search(r"\b46%", content):
            findings.append((start_ln, "53% paired with 46% (sums to 99%; retain 53.5% and 46.5%)"))

    for idx, line in enumerate(lines, start=1):
        if line.strip() == "":
            if para_lines:
                _check_para(para_start, " ".join(para_lines))
                para_lines = []
        else:
            if not para_lines:
                para_start = idx
            para_lines.append(line)
    if para_lines:
        _check_para(para_start, " ".join(para_lines))
    return findings


def has_verbatim_commission_notice(text: str) -> bool:
    """Return True iff the exact canonical Independent Commission Notice appears verbatim."""
    return CANONICAL_COMMISSION_NOTICE in text


def find_h1_headings(text: str) -> List[Tuple[int, str]]:
    """Return list of `(line_no, heading_text)` for every H1 (`# `) heading outside fenced code blocks."""
    findings: List[Tuple[int, str]] = []
    in_fence = False
    for line_no, line in enumerate(text.splitlines(), start=1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if re.match(r"^# [^#]", line):
            findings.append((line_no, line.strip()))
    return findings


def find_signed_zero_table_cells(text: str) -> List[Tuple[int, str, str]]:
    """Flag any `+0.0`, `+0.00`, `-0.0`, or `-0.00` cell inside Markdown pipe tables."""
    findings: List[Tuple[int, str, str]] = []
    lines = text.splitlines()
    i = 0
    last_heading = "(top)"
    while i < len(lines):
        if lines[i].startswith("#"):
            last_heading = lines[i].strip()
        if lines[i].startswith("|") and i + 1 < len(lines) and lines[i + 1].startswith("|") and "---" in lines[i + 1]:
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                cells = [c.strip() for c in lines[j].strip().strip("|").split("|")]
                for cell in cells:
                    unwrapped = cell.strip("*").strip()
                    if _SIGNED_ZERO_RE.match(unwrapped):
                        findings.append((j + 1, last_heading, cell))
                j += 1
            i = j
        else:
            i += 1
    return findings


def verify_manuscript_v12(
    text: str,
    *,
    is_pp: bool,
    label: str = "<string>",
    standards: Dict[str, Any] | None = None,
) -> List[str]:
    """Run all `presentation_standards.yaml` v1.2 checks on manuscript text. Returns list of failure messages."""
    std = standards or load_standards()
    ft = std.get("fiscal_tables", {})
    pc = std.get("prose_contract", {})
    issues: List[str] = []

    # 1. Inline monospace ban on Policy Papers (incl. table *Source:* footnotes & blockquotes)
    if is_pp and pc.get("ban_inline_monospace_in_policy_papers", True):
        for ln, sample in find_inline_monospace(text):
            issues.append(f"{label}:{ln} inline monospace banned in Policy Papers ({sample})")

    # 1a. Table footnote backtick hygiene on Research Papers (`RP-*`)
    if not is_pp:
        strict_rp_fn = ("rp-3" in label.lower()) or ("v0.5.0" in text[:800].lower())
        for ln, sample in find_rp_footnote_monospace(text, strict_v050=strict_rp_fn):
            issues.append(f"{label}:{ln} disallowed backtick in RP table footnote ({sample})")

    # 1b. Single-H1 document title guard for compiled Policy Papers (`PP-*`)
    if is_pp and "batch_" not in label.lower():
        h1s = find_h1_headings(text)
        if len(h1s) != 1:
            locs = ", ".join(f"L{ln}: {h}" for ln, h in h1s) if h1s else "none"
            issues.append(
                f"{label} expected strictly 1 H1 ('# ') document title in Policy Paper, found {len(h1s)} ({locs})"
            )

    # 2. Banned prose terms & PP shorthand
    banned_terms = list(pc.get("banned_terms_in_prose", []))
    for ln, term in find_banned_prose_terms(text, banned_terms):
        issues.append(f"{label}:{ln} contains banned prose term '{term}'")

    if is_pp:
        banned_sh = list(pc.get("banned_shorthand_in_policy_papers", []))
        for ln, tok in find_pp_shorthand(text, banned_sh):
            issues.append(f"{label}:{ln} contains disallowed Policy Paper shorthand '{tok}'")

    # 3. Complementary .5% rounding guard
    if pc.get("complementary_shares_must_sum_to_100", True):
        for ln, desc in find_complementary_rounding_errors(text):
            issues.append(f"{label}:{ln} complementary rounding error: {desc}")

    # 4. Verbatim Independent Commission Notice
    if pc.get("require_verbatim_independent_commission_notice", True):
        if not has_verbatim_commission_notice(text):
            issues.append(f"{label} missing verbatim canonical Independent Commission Notice")

    # 5. Signed-zero & Political-Party tables
    if ft.get("ban_signed_zeros", True):
        for ln, heading, cell in find_signed_zero_table_cells(text):
            issues.append(f"{label}:{ln} signed zero cell '{cell}' in table ({heading})")

    if pc.get("ban_political_party_attribution_tables", True):
        for ln, heading, parties in find_political_party_tables(text):
            issues.append(f"{label}:{ln} political-party attribution table ({heading}: {', '.join(parties)})")

    return issues


def _read_css_vertical_margins_pt() -> Tuple[float, float]:
    """Read @page top/bottom margins (pt) from `templates/policy_brief.css` (fallback 18mm)."""
    css_path = ROOT / "templates" / "policy_brief.css"
    default_pt = 18.0 * 72.0 / 25.4
    if not css_path.exists():
        return default_pt, default_pt
    text = css_path.read_text(encoding="utf-8")
    m = re.search(r"@page\s*\{[^}]*?margin\s*:\s*([^;]+);", text, re.S)
    if not m:
        return default_pt, default_pt
    toks = [float(x) for x in re.findall(r"([\d.]+)\s*mm", m.group(1))]
    if len(toks) == 1:
        v = toks[0] * 72.0 / 25.4
        return v, v
    if len(toks) == 2:
        v = toks[0] * 72.0 / 25.4
        return v, v
    if len(toks) >= 3:
        return toks[0] * 72.0 / 25.4, toks[2] * 72.0 / 25.4
    return default_pt, default_pt


def _inspect_pdf_pure_python(pdf_path: Path) -> Dict[str, Any]:
    """Zero-dependency pure-Python PDF layout inspector (fallback when pdfminer/fitz are absent).

    Extracts page count, per-page printable-box vertical fill %, modal body font size (pt),
    and minimum body/table/footnote font size (pt) directly from PDF page objects and FlateDecode
    content streams produced by WeasyPrint or headless Chrome.
    """
    raw = pdf_path.read_bytes()

    # Map PDF object number -> raw object body
    obj_map: Dict[int, bytes] = {}
    for m in re.finditer(rb"(\d+)\s+0\s+obj\b(.*?)endobj", raw, re.S):
        obj_map[int(m.group(1))] = m.group(2)

    def _get_stream_text(obj_num: int) -> bytes:
        body = obj_map.get(obj_num, b"")
        ms = re.search(rb"stream\r?\n(.*?)\r?\nendstream", body, re.S)
        if not ms:
            return b""
        data = ms.group(1)
        if b"/FlateDecode" in body:
            try:
                return zlib.decompress(data)
            except Exception:
                return b""
        return data

    # Locate Page objects (exclude /Type /Pages)
    page_objs: List[Tuple[int, bytes]] = []
    for num, body in sorted(obj_map.items()):
        if re.search(rb"/Type\s*/Page(?![a-zA-Z])", body):
            page_objs.append((num, body))

    # Default A4 MediaBox (595.28 x 841.89 pt) and active @page top/bottom margins
    default_h = 841.89
    top_margin_pt, bot_margin_pt = _read_css_vertical_margins_pt()
    font_weights: Counter[float] = Counter()
    all_content_fonts: List[float] = []
    page_fills: List[float] = []

    for _, pbody in page_objs:
        page_h = default_h
        mb = re.search(rb"/MediaBox\s*\[\s*([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s*\]", pbody)
        if mb:
            page_h = abs(float(mb.group(4)) - float(mb.group(2)))

        content_refs: List[int] = []
        m_arr = re.search(rb"/Contents\s*\[([^\]]+)\]", pbody)
        if m_arr:
            content_refs = [int(x) for x in re.findall(rb"(\d+)\s+0\s+R", m_arr.group(1))]
        else:
            m_one = re.search(rb"/Contents\s+(\d+)\s+0\s+R", pbody)
            if m_one:
                content_refs = [int(m_one.group(1))]

        stream_bytes = b"\n".join(_get_stream_text(ref) for ref in content_refs)
        txt = stream_bytes.decode("latin1", errors="ignore")

        # Track CTM (cm) stack + current font size + y positions of content (text + images)
        ctm_stack: List[Tuple[float, float, float, float, float, float]] = [(1.0, 0.0, 0.0, 1.0, 0.0, 0.0)]
        cur_tf = 0.0
        cur_tm = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
        ys: List[float] = []

        def _mul(m1: Tuple[float, ...], m2: Tuple[float, ...]) -> Tuple[float, float, float, float, float, float]:
            a1, b1, c1, d1, e1, f1 = m1
            a2, b2, c2, d2, e2, f2 = m2
            return (
                a1 * a2 + b1 * c2,
                a1 * b2 + b1 * d2,
                c1 * a2 + d1 * c2,
                c1 * b2 + d1 * d2,
                e1 * a2 + f1 * c2 + e2,
                e1 * b2 + f1 * d2 + f2,
            )

        def _y_in_page(x_local: float, y_local: float, mat: Tuple[float, ...]) -> float:
            return mat[1] * x_local + mat[3] * y_local + mat[5]

        # Tokenise line by line (Chrome & WeasyPrint emit one operator per line or whitespace-delimited)
        for line in txt.splitlines():
            s = line.strip()
            if not s:
                continue
            if s == "q":
                ctm_stack.append(ctm_stack[-1])
                continue
            if s == "Q":
                if len(ctm_stack) > 1:
                    ctm_stack.pop()
                continue
            m_cm = re.match(r"^([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+cm$", s)
            if m_cm:
                vals = tuple(float(m_cm.group(k)) for k in range(1, 7))
                ctm_stack[-1] = _mul(vals, ctm_stack[-1])
                continue
            if s == "BT":
                cur_tm = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
                continue
            m_tf = re.search(r"/\S+\s+([\d.\-]+)\s+Tf\b", s)
            if m_tf:
                cur_tf = abs(float(m_tf.group(1)))
            m_tm = re.search(r"([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+Tm\b", s)
            if m_tm:
                cur_tm = tuple(float(m_tm.group(k)) for k in range(1, 7))
            m_td = re.search(r"([\d.\-]+)\s+([\d.\-]+)\s+T[dD]\b", s)
            if m_td:
                tx, ty = float(m_td.group(1)), float(m_td.group(2))
                cur_tm = _mul((1.0, 0.0, 0.0, 1.0, tx, ty), cur_tm)

            # Image placement (Do)
            if re.search(r"/\S+\s+Do\b", s):
                c = ctm_stack[-1]
                y0 = _y_in_page(0.0, 0.0, c)
                y1 = _y_in_page(0.0, 1.0, c)
                if 20.0 <= min(y0, y1) and max(y0, y1) <= page_h - 10.0:
                    ys.extend([y0, y1])

            # Text show operator (Tj / TJ)
            if ("Tj" in s or "TJ" in s) and cur_tf > 0.0:
                eff_mat = _mul(cur_tm, ctm_stack[-1])
                eff_pt = round(cur_tf * (eff_mat[3] ** 2 + eff_mat[2] ** 2) ** 0.5, 1)
                y_pos = eff_mat[5]
                # Estimate character count from parentheses/hex strings
                n_chars = sum(len(g) for g in re.findall(r"\(([^)]*)\)", s))
                if n_chars == 0:
                    n_chars = sum(max(1, len(g) // 4) for g in re.findall(r"<([0-9A-Fa-f]+)>", s))
                n_chars = max(1, n_chars)
                # Exclude @page running margin boxes (footer/header outside printable margin box)
                if bot_margin_pt - 6.0 <= y_pos <= page_h - top_margin_pt + 6.0:
                    ys.append(y_pos)
                    ys.append(y_pos + eff_pt)
                    if eff_pt >= 5.0:
                        font_weights[eff_pt] += n_chars
                        all_content_fonts.append(eff_pt)

        printable_h = max(1.0, page_h - top_margin_pt - bot_margin_pt)
        if ys:
            y_top = min(page_h - top_margin_pt, max(ys))
            y_bot = max(bot_margin_pt, min(ys))
            span = max(0.0, y_top - y_bot)
            fill_pct = min(100.0, 100.0 * span / printable_h)
        else:
            fill_pct = 0.0
        page_fills.append(round(fill_pct, 1))

    modal_body_pt = font_weights.most_common(1)[0][0] if font_weights else 0.0
    min_font_pt = min(all_content_fonts) if all_content_fonts else 0.0
    return {
        "page_count": len(page_objs),
        "modal_body_font_pt": modal_body_pt,
        "min_font_pt": min_font_pt,
        "page_fill_pcts": page_fills,
        "font_histogram": dict(font_weights.most_common(8)),
    }


def verify_pb_pdf_layout(
    pdf_path: Path | str,
    standards: Dict[str, Any] | None = None,
) -> Tuple[Dict[str, Any], List[str]]:
    """Verify a compiled Policy Brief PDF against `config/presentation_standards.yaml` (`policy_brief` profile).

    Asserts:
      - Exact page count == `target_pages` (4)
      - Modal body font size >= `body_font_pt_min` (10.0pt)
      - Minimum table/footnote font size >= `table_font_pt_min` (8.0pt)
      - Vertical fill on each page within `page_vertical_fill_pct` ([65%, 93%])
    """
    p = Path(pdf_path)
    if not p.exists():
        return {}, [f"{p}: PDF file not found"]

    std = standards or load_standards()
    pb = std.get("policy_brief", {})
    target_pages = int(pb.get("target_pages", 4))
    body_min = float(pb.get("body_font_pt_min", 10.0))
    table_min = float(pb.get("table_font_pt_min", 8.0))
    fill_bounds = pb.get("page_vertical_fill_pct", [65, 93])
    fill_lo, fill_hi = float(fill_bounds[0]), float(fill_bounds[1])

    # Prefer pdfminer.six if installed; fall back cleanly to zero-dependency pure-Python PDF parser
    metrics: Dict[str, Any]
    try:
        from pdfminer.high_level import extract_pages  # type: ignore
        from pdfminer.layout import LTChar, LTFigure, LTImage, LTTextContainer  # type: ignore

        font_weights: Counter[float] = Counter()
        all_fonts: List[float] = []
        page_fills: List[float] = []
        margin_pt = 18.0 * 72.0 / 25.4
        pages_list = list(extract_pages(str(p)))
        for layout in pages_list:
            page_h = float(layout.height)
            ys: List[float] = []
            for el in layout:
                if isinstance(el, (LTImage, LTFigure)):
                    if margin_pt - 6.0 <= el.y0 and el.y1 <= page_h - margin_pt + 6.0:
                        ys.extend([el.y0, el.y1])
                elif isinstance(el, LTTextContainer):
                    if margin_pt - 6.0 <= el.y0 and el.y1 <= page_h - margin_pt + 6.0:
                        ys.extend([el.y0, el.y1])
                        for line_el in el:
                            for ch in line_el:
                                if isinstance(ch, LTChar):
                                    sz = round(float(ch.size), 1)
                                    if sz >= 5.0:
                                        font_weights[sz] += 1
                                        all_fonts.append(sz)
            printable_h = max(1.0, page_h - 2.0 * margin_pt)
            fill = min(100.0, 100.0 * max(0.0, min(page_h - margin_pt, max(ys)) - max(margin_pt, min(ys))) / printable_h) if ys else 0.0
            page_fills.append(round(fill, 1))
        metrics = {
            "page_count": len(pages_list),
            "modal_body_font_pt": font_weights.most_common(1)[0][0] if font_weights else 0.0,
            "min_font_pt": min(all_fonts) if all_fonts else 0.0,
            "page_fill_pcts": page_fills,
            "font_histogram": dict(font_weights.most_common(8)),
        }
    except ModuleNotFoundError:
        metrics = _inspect_pdf_pure_python(p)

    issues: List[str] = []
    label = str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)
    if metrics["page_count"] != target_pages:
        issues.append(f"{label}: expected exactly {target_pages} pages, got {metrics['page_count']}")
    if metrics["modal_body_font_pt"] < body_min:
        issues.append(
            f"{label}: modal body font size {metrics['modal_body_font_pt']:.1f}pt below minimum {body_min:.1f}pt"
        )
    if metrics["min_font_pt"] < table_min:
        issues.append(
            f"{label}: minimum table/footnote font size {metrics['min_font_pt']:.1f}pt below minimum {table_min:.1f}pt"
        )
    for idx, fill in enumerate(metrics["page_fill_pcts"], start=1):
        if not (fill_lo <= fill <= fill_hi):
            issues.append(
                f"{label} Page {idx}: vertical fill {fill:.1f}% outside target [{fill_lo:.0f}%, {fill_hi:.0f}%]"
            )
    return metrics, issues


def get_git_baseline(rel_path: str) -> str:
    res = subprocess.run(
        ["git", "show", f"main:{rel_path}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout


def count_metrics(text: str) -> dict:
    lines = text.splitlines()
    h1 = sum(1 for l in lines if re.match(r"^# [^#]", l))
    h2 = sum(1 for l in lines if re.match(r"^## [^#]", l))
    h3 = sum(1 for l in lines if re.match(r"^### [^#]", l))
    return {
        "words": len(text.split()),
        "lines": len(lines),
        "h1": h1,
        "h2": h2,
        "h3": h3,
    }


def split_appendix(text: str, marker: str) -> tuple[str, str]:
    lines = text.splitlines(keepends=True)
    for idx, line in enumerate(lines):
        if line.startswith(marker):
            return "".join(lines[:idx]), "".join(lines[idx:])
    return text, ""


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Project DELTA v1.2 Manuscript Polish & Presentation Standards Verification Gate."
    )
    parser.add_argument(
        "targets",
        nargs="*",
        type=Path,
        help="Optional target manuscript file(s) to run the v1.2 presentation standards audit on.",
    )
    args = parser.parse_args(argv)
    standards = load_standards()
    std_ver = standards.get("version", "1.2")

    # Targeted v1.2 audit mode (e.g. `verify_manuscript_polish.py manuscripts/RP-2/RP-2.md manuscripts/PP-2/PP-2.md`)
    if args.targets:
        print(f"=== PRESENTATION STANDARDS v{std_ver} MANUSCRIPT POLISH AUDIT ===")
        all_issues: List[str] = []
        for target in args.targets:
            p = target if target.is_absolute() else (ROOT / target)
            if not p.exists():
                print(f"  [ERROR] File not found: {target}")
                return 2
            rel = str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)
            if p.suffix.lower() == ".pdf":
                metrics, issues = verify_pb_pdf_layout(p, standards=standards)
                fills_str = ", ".join(f"P{i+1}={f:.0f}%" for i, f in enumerate(metrics.get("page_fill_pcts", [])))
                summary = (
                    f"{metrics.get('page_count', 0)} pages, modal={metrics.get('modal_body_font_pt', 0):.1f}pt, "
                    f"min={metrics.get('min_font_pt', 0):.1f}pt, fill=[{fills_str}]"
                )
                if issues:
                    print(f"  [FAIL] {rel} (PDF layout: {summary}) — {len(issues)} issue(s):")
                    for iss in issues:
                        print(f"    - {iss}")
                    all_issues.extend(issues)
                else:
                    print(f"  [PASS] {rel} (PDF layout: {summary}) — 0 issues (100% v{std_ver} compliant)")
                continue
            text = p.read_text(encoding="utf-8")
            pp_mode = is_policy_paper(p)
            issues = verify_manuscript_v12(text, is_pp=pp_mode, label=rel, standards=standards)
            words = len(text.split())
            mode_str = "PP" if pp_mode else "RP"
            if issues:
                print(f"  [FAIL] {rel} ({mode_str} mode, {words:,} words) — {len(issues)} issue(s):")
                for iss in issues:
                    print(f"    - {iss}")
                all_issues.extend(issues)
            else:
                print(f"  [PASS] {rel} ({mode_str} mode, {words:,} words) — 0 issues (100% v{std_ver} compliant)")
        print("\n=== VERIFICATION GATE SUMMARY ===")
        if all_issues:
            print(f"FAILED ({len(all_issues)} issues)")
            return 1
        print(f"ALL v{std_ver} POLISH CHECKS PASSED (0 failures)!")
        return 0

    # Full-repository verification mode
    failures: List[str] = []

    print("=== 1. WORD-COUNT & STRUCTURE CONSERVATION CHECK ===")
    print(f"{'Manuscript':<10} {'Base Words':>11} {'Post Words':>11} {'Delta %':>9} {'Lines (B->P)':>16} {'H1/H2/H3 (B->P)':>24} {'Status':>8}")
    print("-" * 96)

    for rp in ["RP-1", "RP-2", "RP-3", "RP-4"]:
        rel = f"manuscripts/{rp}/{rp}.md"
        base_text = get_git_baseline(rel)
        post_text = (ROOT / rel).read_text(encoding="utf-8")

        b = count_metrics(base_text)
        p = count_metrics(post_text)
        delta_pct = (p["words"] - b["words"]) / b["words"] * 100.0

        ok = True
        if rp in ("RP-1", "RP-3", "RP-4"):
            if not (-3.0 <= delta_pct <= 3.0):
                ok = False
                failures.append(f"{rp}: word count delta {delta_pct:+.2f}% outside ±3.0%")
        else:
            if not (-1.0 <= delta_pct <= 4.5):
                ok = False
                failures.append(f"{rp}: word count delta {delta_pct:+.2f}% outside -1.0% to +4.5%")

        for level in ("h1", "h2", "h3"):
            if p[level] < b[level]:
                ok = False
                failures.append(f"{rp}: {level.upper()} heading count dropped ({b[level]} -> {p[level]})")

        status = "PASS" if ok else "FAIL"
        h_str = f"{b['h1']}/{b['h2']}/{b['h3']} -> {p['h1']}/{p['h2']}/{p['h3']}"
        l_str = f"{b['lines']}->{p['lines']}"
        print(f"{rp:<10} {b['words']:>11,} {p['words']:>11,} {delta_pct:>+8.2f}% {l_str:>16} {h_str:>24} {status:>8}")

    print("\n=== 2. STALE-ARTEFACT GREP CHECK (MAIN BODY OUTSIDE TECHNICAL APPENDICES) ===")
    for rp in ["RP-1", "RP-2", "RP-3", "RP-4"]:
        post_text = (ROOT / f"manuscripts/{rp}/{rp}.md").read_text(encoding="utf-8")
        main_body, app_body = split_appendix(post_text, APPENDIX_MARKERS[rp])
        rp_hits = []
        for pat in STALE_MAIN_BODY_PATTERNS:
            c = main_body.count(pat)
            if c > 0:
                rp_hits.append((pat, c))
                failures.append(f"{rp} main body still contains '{pat}' ({c}x)")
        if not has_verbatim_commission_notice(main_body):
            failures.append(f"{rp} missing verbatim Independent Commission Notice")
        app_pkg_count = app_body.lower().count("delta-antigravity-engine")
        if app_pkg_count > 1:
            failures.append(f"{rp} Technical Appendix has delta-antigravity-engine {app_pkg_count}x (expected <= 1)")
        bt_count = post_text.count("`")
        print(
            f"  {rp}: stale_main_hits={len(rp_hits)}, "
            f"commission_notice={'OK' if has_verbatim_commission_notice(main_body) else 'MISSING'}, "
            f"appendix_pkg_mentions={app_pkg_count}, backticks={bt_count}"
        )
        for pat, c in rp_hits:
            print(f"    [FAIL] {pat}: {c}")

    print("\n=== 3. v0.6.0 & NAO 9 DECEMBER 2026 SYNC VERIFICATION ===")
    rp1_text = (ROOT / "manuscripts/RP-1/RP-1.md").read_text(encoding="utf-8")
    for token in RP1_REQUIRED:
        c = rp1_text.count(token)
        if c == 0:
            failures.append(f"RP-1.md missing required v0.6.0 token '{token}'")
        print(f"  RP-1 required '{token}': {c} hits -> {'PASS' if c > 0 else 'FAIL'}")

    for token in RP1_FORBIDDEN_STALE:
        c = rp1_text.count(token)
        if c > 0:
            failures.append(f"RP-1.md still contains stale pre-v0.4.1 token '{token}' ({c}x)")
        print(f"  RP-1 forbidden '{token}': {c} hits -> {'PASS' if c == 0 else 'FAIL'}")

    rp2_text = (ROOT / "manuscripts/RP-2/RP-2.md").read_text(encoding="utf-8")
    for token in RP2_REQUIRED:
        c = rp2_text.count(token)
        if c == 0:
            failures.append(f"RP-2.md missing required NAO Dec 2026 token '{token}'")
        print(f"  RP-2 required '{token}': {c} hits -> {'PASS' if c > 0 else 'FAIL'}")

    print(f"\n=== 4. PRESENTATION STANDARDS v{std_ver} AUDIT (RP-1..RP-4, PP-2/PP-3 & PB-2/PB-3) ===")
    audit_targets = [
        ROOT / "manuscripts/RP-1/RP-1.md",
        ROOT / "manuscripts/RP-2/RP-2.md",
        ROOT / "manuscripts/RP-3/RP-3.md",
        ROOT / "manuscripts/RP-4/RP-4.md",
        ROOT / "manuscripts/PP-2/PP-2.md",
        ROOT / "manuscripts/PP-3/PP-3.md",
        ROOT / "manuscripts/PB-2/policy_brief_2a_parliamentary_and_constituency_briefing.md",
        ROOT / "manuscripts/PB-2/policy_brief_2b_sector_solvency_and_ofs_2026_63_consultation.md",
        ROOT / "manuscripts/PB-2/policy_brief_2c_fiscal_rules_public_accounting_and_s_11001_capital_delivery.md",
        ROOT / "manuscripts/PB-3/policy_brief_3a_parliamentary_constituency_and_local_government_briefing.md",
        ROOT / "manuscripts/PB-3/policy_brief_3b_prudential_lending_and_regulatory_clearance_briefing.md",
        ROOT / "manuscripts/PB-3/policy_brief_3c_hm_treasury_obr_and_ons_fiscal_actuarial_and_budgeting_briefing.md",
        ROOT / "manuscripts/PB-3/policy_brief_3d_a_better_mortgage_safety_net.md",
    ]
    for p in audit_targets:
        if not p.exists():
            continue
        rel = str(p.relative_to(ROOT))
        issues = verify_manuscript_v12(
            p.read_text(encoding="utf-8"),
            is_pp=is_policy_paper(p),
            label=rel,
            standards=standards,
        )
        if issues:
            print(f"  [FLAG] {rel}: {len(issues)} v{std_ver} issue(s)")
            for iss in issues:
                print(f"    - {iss}")
            failures.extend(issues)
        else:
            print(f"  {rel}: 0 v{std_ver} issues -> PASS")

    print("\n=== VERIFICATION GATE SUMMARY ===")
    if failures:
        print(f"FAILED ({len(failures)} issues):")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("ALL VERIFICATION GATES PASSED (0 failures)!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
