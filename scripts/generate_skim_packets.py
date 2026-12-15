#!/usr/bin/env python3
"""Zero-API Local F-Pattern Skim Slicer & Red-Team Packet Generator (Project DELTA Pillar 2).

Reads strictly from the frozen Pillar 2 Markdown sources and staged PDFs in
`outputs/release_pdfs/` without mutating any manuscript, chart, or release PDF.
Generates:
  1. 8 self-contained Turn 1 persona red-team packet Markdown files (`01_*.md` .. `08_*.md`)
     each containing R1, R2, and R3 deterministic F-pattern skims;
  2. 9 Page-1 PNG snapshots (~150 DPI) under `outputs/red_team_packets/page1_pngs/`;
  3. Reusable Stage B (`TURN2_FULL_READ_PROMPT.md`) and Chat #9 (`CHAT9_MASTER_SYNTHESIS_PROMPT.md`).

CLI Usage:
    venv/bin/python scripts/generate_skim_packets.py
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = ROOT / "outputs" / "red_team_packets"

SKIP_PROSE_MARKER = "[...text skipped while skimming...]"
SKIP_BULLET_MARKER = "[...skimmed past...]"
SKIP_TABLE_TEXT = "*(rows skipped while skimming)*"


@dataclass(frozen=True)
class DocAsset:
    doc_id: str
    md_path: Path
    pdf_path: Path


@dataclass(frozen=True)
class PersonaSpec:
    index: int
    filename: str
    title: str
    lens: str
    doc_ids: Tuple[str, ...]


PERSONAS: Tuple[PersonaSpec, ...] = (
    PersonaSpec(
        index=1,
        filename="01_sceptical_non_graduate.md",
        title="Sceptical Non-Graduate Taxpayer (Working-Class / No Degree)",
        lens=(
            "You never went to university, work a full-time non-graduate job, pay income tax and VAT every month, "
            "and instinctively suspect graduate subsidies transfer cash from tradespeople and retail workers to middle-class "
            "students. You distrust jargon, gloss over accounting theory, and flare up at anything that looks like free money "
            "or bloated state handouts."
        ),
        doc_ids=("PB-2D", "EX-2-2"),
    ),
    PersonaSpec(
        index=2,
        filename="02_constituency_mp.md",
        title="Time-Poor Constituency MP / Parliamentary Researcher",
        lens=(
            "You have 90 seconds between chamber votes or constituency surgery prep. You care about mailbag pressure, "
            "local universities going bust, parents complaining about frozen thresholds, political attack lines from opposition MPs, "
            "and whether the funding story survives a hostile broadcast interview without raising headline tax rates."
        ),
        doc_ids=("PB-2A",),
    ),
    PersonaSpec(
        index=3,
        filename="03_hostile_treasury_analyst.md",
        title="Hostile Treasury / Fiscal-Rule Analyst (HMT / OBR / Centre-Right Think Tank)",
        lens=(
            "You scrutinise every fiscal loophole, off-balance-sheet SPV risk, gilts-vs-PES spread, PSNFL/PSND score, "
            "and ESA 2010 classification argument for disguised current spending or optimistic recovery assumptions. "
            "You default to assuming policy advocates cherry-pick discount rates and understate Exchequer exposure."
        ),
        doc_ids=("PB-2C", "MN-2"),
    ),
    PersonaSpec(
        index=4,
        filename="04_post1992_vc_fd.md",
        title="Acute-Risk Post-1992 Vice-Chancellor & Finance Director",
        lens=(
            "Your institution faces immediate cash-flow stress, falling international recruitment, OfS monitoring, "
            "and legacy commercial or nomination-agreement hall liabilities. You scan fast for near-term fee relief, "
            "TRAC ceilings that do not become punitive, regulatory strings attached to grants, and cash timing over Years 1–3."
        ),
        doc_ids=("PB-2B", "EX-2-3"),
    ),
    PersonaSpec(
        index=5,
        filename="05_russell_group_pro_vc.md",
        title="Russell Group Pro-VC / Research Lead",
        lens=(
            "Your university depends on cross-subsidies across STEM labs, international fees, and high-tariff cohorts, "
            "and already owns substantial heritage or PFI accommodation stock. You look immediately for fee-cap erosion on "
            "Band A/B courses, QR/research cross-subsidy threats, admissions caps, and whether TRAC audits punish research overheads."
        ),
        doc_ids=("PB-2B", "EX-2-3"),
    ),
    PersonaSpec(
        index=6,
        filename="06_commercial_pbsa_analyst.md",
        title="Commercial PBSA REIT Analyst / Property Lobbyist",
        lens=(
            "You underwrite institutional student accommodation REITs at 4.5%–5.75% net initial yields and challenge "
            "public-sector build cost claims, land valuation assumptions, EPC compliance, construction inflation, planning risk, "
            "and whether a 1.02m-bed non-profit SPTSA crowds out private capital or under-prices lifecycle maintenance."
        ),
        doc_ids=("EX-2-1", "PB-2C"),
    ),
    PersonaSpec(
        index=7,
        filename="07_angry_plan2_graduate.md",
        title="Angry Legacy Plan 2 Graduate (£45k Earner, Growing Balance)",
        lens=(
            "You earn ~£45,000, see 9% deducted on every payslip while your Plan 2 balance still grows faster than you repay "
            "under RPI+3% compounding and frozen £29,385 thresholds, and resent generous settlements designed solely for future "
            "18-year-olds while existing Plan 2 borrowers are fobbed off with caveats."
        ),
        doc_ids=("EX-2-4", "PB-2D"),
    ),
    PersonaSpec(
        index=8,
        filename="08_squeezed_middle_parent.md",
        title="Anxious Squeezed-Middle Parent (£55k–£65k) & Sixth-Form Applicant",
        lens=(
            "Your household earns £55,000–£65,000 pre-tax with mortgage and energy bills squeezing take-home pay; you fear "
            "higher sticker tuition fees, hidden catches in means-test abolition, whether affordable non-profit halls will actually "
            "exist by next September, and whether your teenager will graduate drowning in debt."
        ),
        doc_ids=("PB-2D", "EX-2-2"),
    ),
)

RESPONDENTS: Tuple[Tuple[str, str, int], ...] = (
    (
        "R1",
        "Time-Poor Pragmatist — skims fast for headline credibility, practical delivery risks, and whether the core trade-off holds together.",
        101,
    ),
    (
        "R2",
        "Hostile / Tribal Sceptic — assumes political spin, hunts for hidden losers, accounting tricks, or 'too good to be true' claims.",
        202,
    ),
    (
        "R3",
        "Self-Interested Literal Reader — checks exact pound figures, dates, thresholds, and fine print for how this hits their own wallet or remit.",
        303,
    ),
)


def discover_pillar2_docs(root: Path) -> Dict[str, DocAsset]:
    """Dynamically locate the 9 Pillar 2 Markdown sources and release PDFs."""
    md_patterns: Dict[str, Tuple[str, str]] = {
        "PB-2A": ("manuscripts/PB-2", "policy_brief_2a_*.md"),
        "PB-2B": ("manuscripts/PB-2", "policy_brief_2b_*.md"),
        "PB-2C": ("manuscripts/PB-2", "policy_brief_2c_*.md"),
        "PB-2D": ("manuscripts/PB-2", "policy_brief_2d_*.md"),
        "EX-2-1": ("manuscripts/EX-2", "EX-2-1*.md"),
        "EX-2-2": ("manuscripts/EX-2", "EX-2-2*.md"),
        "EX-2-3": ("manuscripts/EX-2", "EX-2-3*.md"),
        "EX-2-4": ("manuscripts/EX-2", "EX-2-4*.md"),
        "MN-2": ("manuscripts/MN-2", "MN-2_*.md"),
    }
    pdf_patterns: Dict[str, str] = {
        "PB-2A": "PB-2A_*.pdf",
        "PB-2B": "PB-2B_*.pdf",
        "PB-2C": "PB-2C_*.pdf",
        "PB-2D": "PB-2D_*.pdf",
        "EX-2-1": "EX-2-1_*.pdf",
        "EX-2-2": "EX-2-2_*.pdf",
        "EX-2-3": "EX-2-3_*.pdf",
        "EX-2-4": "EX-2-4_*.pdf",
        "MN-2": "MN-2_*.pdf",
    }

    release_dir = root / "outputs" / "release_pdfs"
    assets: Dict[str, DocAsset] = {}
    for doc_id, (rel_dir, md_glob) in md_patterns.items():
        md_matches = sorted((root / rel_dir).glob(md_glob))
        if len(md_matches) != 1:
            raise FileNotFoundError(f"Expected 1 Markdown source for {doc_id} in {rel_dir}/{md_glob}, got {md_matches}")
        pdf_matches = sorted(release_dir.glob(pdf_patterns[doc_id]))
        if len(pdf_matches) != 1:
            raise FileNotFoundError(
                f"Expected 1 PDF for {doc_id} in {release_dir}/{pdf_patterns[doc_id]}, got {pdf_matches}"
            )
        assets[doc_id] = DocAsset(doc_id=doc_id, md_path=md_matches[0], pdf_path=pdf_matches[0])
    return assets


def _strip_frontmatter_and_comments(text: str) -> str:
    """Strip YAML frontmatter, HTML comments, and para-num HTML wrapper tags."""
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            text = text[end + 5 :]
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    text = re.sub(r'<span class="para-num">([^<]+)</span>\s*', r"\1 ", text)
    return text.strip()


def _count_source_words(lines_or_text: Sequence[str] | str) -> int:
    """Count clean source words (ignoring pure markdown separators and synthetic skim markers)."""
    text = lines_or_text if isinstance(lines_or_text, str) else "\n".join(lines_or_text)
    cleaned = text.replace(SKIP_PROSE_MARKER, " ").replace(SKIP_BULLET_MARKER, " ").replace(SKIP_TABLE_TEXT, " ")
    # Remove markdown image embeds before counting
    cleaned = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", cleaned)
    tokens = [
        tok
        for tok in cleaned.split()
        if not re.fullmatch(r"[-|:]+", tok) and tok != "..."
    ]
    return len(tokens)


# Abbreviations/patterns whose periods must NOT trigger sentence splits
_PROTECTED_DOT_RE = re.compile(
    r"(?:"
    r"\b(?:Mr|Mrs|Ms|Dr|Prof|Rev|No|St|Fig|Ref|Ch|Vol|Ed|al|etc|vs|approx)\."
    r"|\b[a-zA-Z]\.[a-zA-Z]\."  # e.g. e.g., i.e., U.K.
    r"|\b[DFPS]\.\d+(?:[a-z])?"  # ESA / HMT codes: D.99, D.759, F.4, P.51c, S.11001
    r"|§\d+(?:\.\d+)*"           # ESA §4.138, §4.165
    r"|\bv?\d+(?:\.\d+)+"        # version numbers and decimals: v0.5.1, 2.45%, 2026.63
    r")"
)


def _split_sentences(paragraph: str) -> List[str]:
    """Split prose paragraph into sentences without breaking decimals, ESA codes, or e.g./i.e."""
    placeholder_map: Dict[str, str] = {}

    def _protect(match: re.Match[str]) -> str:
        key = f"__DOTPROT{len(placeholder_map)}__"
        placeholder_map[key] = match.group(0)
        return key

    safe = _PROTECTED_DOT_RE.sub(_protect, paragraph.strip())
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9£*(“\"'‘])", safe)
    restored: List[str] = []
    for part in parts:
        for key, val in placeholder_map.items():
            part = part.replace(key, val)
        if part.strip():
            restored.append(part.strip())
    return restored


def _truncate_blockquote(lines: List[str], is_commission_notice: bool) -> Tuple[str, int]:
    """Keep every blockquote as a visual landmark; truncate verbose callouts safely."""
    raw_body = " ".join(re.sub(r"^>\s*", "", ln).strip() for ln in lines).strip()
    words = raw_body.split()
    if len(words) <= 28:
        kept_text = "\n".join(lines)
        return kept_text, _count_source_words(raw_body)

    # Keep bold lead-in + first sentence (capped cleanly so visual landmark stays intact)
    sents = _split_sentences(raw_body)
    lead = sents[0] if sents else " ".join(words[:22])
    if is_commission_notice and len(sents) > 1:
        lead = f"{sents[0]} {sents[1]}"
    lead_words = lead.split()
    max_words = 26 if not is_commission_notice else 28
    if len(lead_words) > max_words:
        lead = " ".join(lead_words[:max_words])
    out = f"> {lead} {SKIP_BULLET_MARKER}"
    return out, _count_source_words(lead)


def _truncate_list_item(raw_line: str, rng: random.Random, force_truncate: bool = False) -> Tuple[str, int, bool]:
    """Left-stem truncate bullet/numbered item: bold prefix + 8-12 words (or 25% full retain)."""
    m_marker = re.match(r"^(\s*(?:[*-]|\d+\.)\s+)(.*)$", raw_line)
    if not m_marker:
        return raw_line, _count_source_words(raw_line), False
    marker, body = m_marker.group(1), m_marker.group(2).strip()
    words_all = body.split()

    if not force_truncate and rng.random() < 0.25:
        return f"{marker}{body}", _count_source_words(body), True

    # Detect bold prefix e.g. **Label:** or **Label**
    m_bold = re.match(r"^(\*\*[^*]+\*\*:?\s*)(.*)$", body)
    n_stem = rng.randint(6, 9) if force_truncate else rng.randint(8, 12)
    if m_bold:
        prefix = m_bold.group(1).strip()
        rest_words = m_bold.group(2).strip().split()
        if len(rest_words) <= n_stem:
            kept_body = f"{prefix} {' '.join(rest_words)}".strip()
            return f"{marker}{kept_body}", _count_source_words(kept_body), False
        kept_words = f"{prefix} {' '.join(rest_words[:n_stem])}".strip()
        return f"{marker}{kept_words} {SKIP_BULLET_MARKER}", _count_source_words(kept_words), False

    if len(words_all) <= n_stem:
        return f"{marker}{body}", _count_source_words(body), False
    kept_words = " ".join(words_all[:n_stem])
    return f"{marker}{kept_words} {SKIP_BULLET_MARKER}", _count_source_words(kept_words), False


def _skim_table(table_lines: List[str], rng: random.Random) -> Tuple[str, int]:
    """Keep header + separator, randomly retain 45%-55% of data rows, insert skip marker."""
    if len(table_lines) <= 2:
        return "\n".join(table_lines), _count_source_words(table_lines)

    header = table_lines[0]
    sep = table_lines[1]
    data_rows = table_lines[2:]
    n_cols = max(2, len([c for c in header.strip().strip("|").split("|")]))

    keep_ratio = rng.uniform(0.45, 0.55)
    k = max(1, min(len(data_rows), round(len(data_rows) * keep_ratio)))
    kept_idx = set(rng.sample(range(len(data_rows)), k))

    skip_cells = ["..." if i == 0 else (SKIP_TABLE_TEXT if i == 1 else "...") for i in range(n_cols)]
    skip_row = "| " + " | ".join(skip_cells) + " |"

    out_rows = [header, sep]
    in_skip = False
    kept_words = _count_source_words([header])
    for i, row in enumerate(data_rows):
        if i in kept_idx:
            in_skip = False
            out_rows.append(row)
            kept_words += _count_source_words(row)
        else:
            if not in_skip:
                out_rows.append(skip_row)
                in_skip = True

    return "\n".join(out_rows), kept_words


def skim_markdown(text: str, seed: int, prose_keep_rate: float = 0.25) -> Tuple[str, Dict[str, object]]:
    """Apply deterministic F-pattern skim masking to a Markdown manuscript."""
    rng = random.Random(seed)
    cleaned = _strip_frontmatter_and_comments(text)

    # Strip raw image embeds ![alt](path) (captions below are retained as visual landmarks)
    raw_lines = [ln for ln in cleaned.splitlines() if not ln.strip().startswith("![")]
    orig_words = _count_source_words(raw_lines)

    # Parse into typed structural blocks while preserving order
    blocks: List[Dict[str, object]] = []
    i = 0
    seen_first_heading = False
    opening_para_captured = False

    while i < len(raw_lines):
        line = raw_lines[i]
        stripped = line.strip()

        if not stripped:
            blocks.append({"kind": "blank", "text": "", "words": 0, "fixed": True})
            i += 1
            continue

        if stripped == "---":
            blocks.append({"kind": "rule", "text": "---", "words": 0, "fixed": True})
            i += 1
            continue

        # Headings (#, ##, ###)
        if re.match(r"^#{1,3}\s+", stripped):
            seen_first_heading = True
            blocks.append({"kind": "heading", "text": stripped, "words": _count_source_words(stripped), "fixed": True})
            i += 1
            continue

        # Blockquote callout boxes
        if stripped.startswith(">"):
            bq_lines = []
            while i < len(raw_lines) and raw_lines[i].strip().startswith(">"):
                bq_lines.append(raw_lines[i].rstrip())
                i += 1
            is_notice = "Independent Commission Notice" in " ".join(bq_lines)
            out_bq, w_bq = _truncate_blockquote(bq_lines, is_commission_notice=is_notice)
            blocks.append({"kind": "blockquote", "text": out_bq, "words": w_bq, "fixed": True})
            continue

        # Tables
        if stripped.startswith("|"):
            tbl_lines = []
            while i < len(raw_lines) and raw_lines[i].strip().startswith("|"):
                tbl_lines.append(raw_lines[i].rstrip())
                i += 1
            out_tbl, w_tbl = _skim_table(tbl_lines, rng)
            blocks.append({"kind": "table", "text": out_tbl, "words": w_tbl, "fixed": True})
            continue

        # Bullet / numbered list items
        if re.match(r"^\s*(?:[*-]|\d+\.)\s+", line):
            out_li, w_li, was_full = _truncate_list_item(line, rng, force_truncate=False)
            blocks.append(
                {
                    "kind": "list_item",
                    "raw": line,
                    "text": out_li,
                    "words": w_li,
                    "full_kept": was_full,
                    "fixed": not was_full,
                }
            )
            i += 1
            continue

        # Subtitle / masthead lines right after # H1 (before first body paragraph)
        if seen_first_heading and not opening_para_captured and (
            stripped.startswith("**") or (stripped.startswith("*") and stripped.endswith("*"))
        ) and len(stripped.split()) <= 35:
            blocks.append({"kind": "subtitle", "text": stripped, "words": _count_source_words(stripped), "fixed": True})
            i += 1
            continue

        # Figure captions (*Figure X:...*) — always retain as visual landmarks
        if re.match(r"^\*Figure\s+\d+:", stripped):
            blocks.append({"kind": "caption", "text": stripped, "words": _count_source_words(stripped), "fixed": True})
            i += 1
            continue

        # Italic source / sign-off footnotes
        if stripped.startswith("*") and stripped.endswith("*") and len(stripped.split()) <= 45:
            # Keep compactly or skim prose-like footnotes
            if stripped.startswith("*Project DELTA Pillar") or stripped.startswith("*Source"):
                words_fn = stripped.split()
                if len(words_fn) > 16:
                    kept_fn = " ".join(words_fn[:14]) + f" {SKIP_BULLET_MARKER}*"
                    blocks.append({"kind": "footnote", "text": kept_fn, "words": _count_source_words(kept_fn), "fixed": True})
                else:
                    blocks.append({"kind": "footnote", "text": stripped, "words": _count_source_words(stripped), "fixed": True})
                i += 1
                continue

        # Regular prose paragraph (collect wrapped lines until blank/structural line)
        para_lines = [stripped]
        i += 1
        while i < len(raw_lines):
            nxt = raw_lines[i]
            ns = nxt.strip()
            if (
                not ns
                or ns == "---"
                or re.match(r"^#{1,3}\s+", ns)
                or ns.startswith((">", "|", "!["))
                or re.match(r"^\s*(?:[*-]|\d+\.)\s+", nxt)
            ):
                break
            para_lines.append(ns)
            i += 1

        para_text = " ".join(para_lines)
        sents = _split_sentences(para_text)

        # Opening body paragraph: always keep first 2 sentences (F-pattern top bar)
        is_opening = not opening_para_captured
        if is_opening:
            opening_para_captured = True

        kept_sents: List[Tuple[str, bool]] = []  # (sentence, fixed)
        out_tokens: List[str] = []
        in_skip = False
        kept_words_p = 0
        for s_idx, sent in enumerate(sents):
            if is_opening and s_idx < 2:
                out_tokens.append(sent)
                kept_sents.append((sent, True))
                kept_words_p += _count_source_words(sent)
                in_skip = False
                continue

            has_num = ("£" in sent) or ("%" in sent)
            p_keep = 0.45 if has_num else prose_keep_rate
            if rng.random() < p_keep:
                out_tokens.append(sent)
                kept_sents.append((sent, False))
                kept_words_p += _count_source_words(sent)
                in_skip = False
            else:
                if not in_skip:
                    out_tokens.append(SKIP_PROSE_MARKER)
                    in_skip = True

        blocks.append(
            {
                "kind": "prose",
                "sents": sents,
                "kept_mask": [True if (is_opening and idx < 2) or (s in [k[0] for k in kept_sents]) else False for idx, s in enumerate(sents)],
                "fixed_mask": [bool(is_opening and idx < 2) for idx in range(len(sents))],
                "text": " ".join(out_tokens),
                "words": kept_words_p,
                "is_opening": is_opening,
            }
        )

    # Compute current retention and apply F-pattern vertical decay if > 34.5%
    def total_retained() -> int:
        return sum(int(b["words"]) for b in blocks)

    # Pass A (if > 34.5%): progressively left-stem truncate full-kept bullets from bottom upward
    if orig_words > 0 and (100.0 * total_retained() / orig_words) > 34.5:
        for idx in range(len(blocks) - 1, -1, -1):
            b = blocks[idx]
            if b["kind"] == "list_item" and b.get("full_kept"):
                out_li, w_li, _ = _truncate_list_item(str(b["raw"]), rng, force_truncate=True)
                b["text"] = out_li
                b["words"] = w_li
                b["full_kept"] = False
                if (100.0 * total_retained() / orig_words) <= 34.0:
                    break

    # Pass B (still > 34.5%): trim non-opening retained prose sentences from bottom-half upward
    if orig_words > 0 and (100.0 * total_retained() / orig_words) > 34.5:
        for idx in range(len(blocks) - 1, -1, -1):
            b = blocks[idx]
            if b["kind"] == "prose":
                sents = b["sents"]  # type: ignore[assignment]
                kept_mask = list(b["kept_mask"])  # type: ignore[arg-type]
                fixed_mask = b["fixed_mask"]  # type: ignore[index]
                changed = False
                for s_idx in range(len(sents) - 1, -1, -1):
                    if kept_mask[s_idx] and not fixed_mask[s_idx]:
                        kept_mask[s_idx] = False
                        changed = True
                        rebuilt: List[str] = []
                        in_skip = False
                        w_new = 0
                        for k_i, k_on in enumerate(kept_mask):
                            if k_on:
                                rebuilt.append(sents[k_i])
                                w_new += _count_source_words(sents[k_i])
                                in_skip = False
                            elif not in_skip:
                                rebuilt.append(SKIP_PROSE_MARKER)
                                in_skip = True
                        b["kept_mask"] = kept_mask
                        b["text"] = " ".join(rebuilt)
                        b["words"] = w_new
                        if (100.0 * total_retained() / orig_words) <= 33.5:
                            break
                if changed and (100.0 * total_retained() / orig_words) <= 33.5:
                    break

    # Pass C (if < 20.0%): restore a few top-half prose sentences to stay comfortably in 20%-35%
    if orig_words > 0 and (100.0 * total_retained() / orig_words) < 20.0:
        for idx in range(len(blocks)):
            b = blocks[idx]
            if b["kind"] == "prose":
                sents = b["sents"]  # type: ignore[assignment]
                kept_mask = list(b["kept_mask"])  # type: ignore[arg-type]
                for s_idx in range(len(sents)):
                    if not kept_mask[s_idx]:
                        kept_mask[s_idx] = True
                        rebuilt = []
                        in_skip = False
                        w_new = 0
                        for k_i, k_on in enumerate(kept_mask):
                            if k_on:
                                rebuilt.append(sents[k_i])
                                w_new += _count_source_words(sents[k_i])
                                in_skip = False
                            elif not in_skip:
                                rebuilt.append(SKIP_PROSE_MARKER)
                                in_skip = True
                        b["kept_mask"] = kept_mask
                        b["text"] = " ".join(rebuilt)
                        b["words"] = w_new
                        if (100.0 * total_retained() / orig_words) >= 21.5:
                            break
            if (100.0 * total_retained() / orig_words) >= 21.5:
                break

    retained_words = total_retained()
    retention_pct = round(100.0 * retained_words / max(1, orig_words), 1)

    # Collapse redundant blank lines when assembling skimmed markdown
    out_lines: List[str] = []
    for b in blocks:
        txt = str(b["text"])
        if not txt:
            if out_lines and out_lines[-1] != "":
                out_lines.append("")
        else:
            out_lines.append(txt)
    while out_lines and out_lines[-1] == "":
        out_lines.pop()

    meta = {
        "seed": seed,
        "original_words": orig_words,
        "retained_words": retained_words,
        "retention_pct": retention_pct,
    }
    return "\n".join(out_lines), meta


def _render_with_pypdfium2(pdf_path: Path, out_png: Path, dpi: int) -> bool:
    try:
        import pypdfium2 as pdfium  # type: ignore
    except Exception:
        return False
    doc = pdfium.PdfDocument(str(pdf_path))
    try:
        page = doc[0]
        bitmap = page.render(scale=dpi / 72.0)
        pil_img = bitmap.to_pil()
        if pil_img.mode in ("RGBA", "LA"):
            bg = pil_img.convert("RGBA")
            from PIL import Image  # type: ignore

            white = Image.new("RGBA", bg.size, (255, 255, 255, 255))
            pil_img = Image.alpha_composite(white, bg).convert("RGB")
        pil_img.save(str(out_png), format="PNG")
    finally:
        doc.close()
    return out_png.exists() and out_png.stat().st_size > 0


def _render_with_pdftoppm(pdf_path: Path, out_png: Path, dpi: int) -> bool:
    bin_path = shutil.which("pdftoppm")
    if not bin_path:
        return False
    prefix = out_png.with_suffix("")
    res = subprocess.run(
        [bin_path, "-png", "-f", "1", "-l", "1", "-r", str(dpi), "-singlefile", str(pdf_path), str(prefix)],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode == 0 and out_png.exists() and out_png.stat().st_size > 0


def _flatten_alpha_if_pil(png_path: Path) -> None:
    try:
        from PIL import Image  # type: ignore

        with Image.open(png_path) as im:
            if im.mode in ("RGBA", "LA") or "transparency" in im.info:
                rgba = im.convert("RGBA")
                white = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                Image.alpha_composite(white, rgba).convert("RGB").save(png_path, format="PNG")
    except Exception:
        pass


def _render_with_sips(pdf_path: Path, out_png: Path, dpi: int) -> bool:
    sips_bin = shutil.which("sips")
    if not sips_bin:
        return False
    # A4 height = 11.6929 inches -> 150 DPI ~ 1754 px long edge
    max_px = int(round(11.6929 * dpi))
    res = subprocess.run(
        [sips_bin, "-s", "format", "png", "-Z", str(max_px), str(pdf_path), "--out", str(out_png)],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode == 0 and out_png.exists() and out_png.stat().st_size > 0:
        _flatten_alpha_if_pil(out_png)
        return True
    return False


def _render_with_qlmanage(pdf_path: Path, out_png: Path, dpi: int) -> bool:
    ql_bin = shutil.which("qlmanage")
    if not ql_bin:
        return False
    max_px = int(round(11.6929 * dpi))
    with tempfile.TemporaryDirectory(prefix="ql_p1_") as tmpdir:
        res = subprocess.run(
            [ql_bin, "-t", "-s", str(max_px), "-o", tmpdir, str(pdf_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        cand = Path(tmpdir) / f"{pdf_path.name}.png"
        if res.returncode == 0 and cand.exists():
            shutil.copy2(cand, out_png)
            _flatten_alpha_if_pil(out_png)
            return out_png.exists() and out_png.stat().st_size > 0
    return False


def render_page1_png(pdf_path: Path, out_png: Path, dpi: int = 150) -> str:
    """Render Page 1 of `pdf_path` at ~`dpi` DPI using pypdfium2 -> pdftoppm -> sips -> qlmanage."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    for name, fn in (
        ("pypdfium2", _render_with_pypdfium2),
        ("pdftoppm", _render_with_pdftoppm),
        ("sips", _render_with_sips),
        ("qlmanage", _render_with_qlmanage),
    ):
        if fn(pdf_path, out_png, dpi):
            return name
    raise RuntimeError(f"Failed to render Page 1 PNG for {pdf_path}")


def build_persona_packet(
    persona: PersonaSpec,
    docs: Dict[str, DocAsset],
    prose_keep_rate: float,
) -> Tuple[str, Dict[str, float]]:
    """Render a self-contained Turn 1 red-team packet Markdown file for `persona`."""
    pdf_names = ", ".join(docs[d].pdf_path.name for d in persona.doc_ids)
    doc_list_str = " + ".join(persona.doc_ids)
    lines: List[str] = [
        f"# RED-TEAM PERSONA PACKET {persona.index:02d}: {persona.title}",
        "",
        f"**Target Frozen Documents:** {doc_list_str}  ",
        f"**Stage B Full PDF(s) (do NOT request until after Stage A):** `{pdf_names}`",
        "",
        "## INSTRUCTIONS FOR GEMINI (TURN 1 — STAGE A BLIND SKIM TEST ONLY)",
        "",
        f"**Persona Profile ({persona.title}):** {persona.lens}",
        "",
        "**Strict Anti-Sycophancy & Blind-Isolation Rules (Mandatory):**",
        "1. Simulate **three completely independent respondents (`R1`, `R2`, `R3`)** sharing this persona's background.",
        "2. `R1`, `R2`, and `R3` **have NOT met and have NOT heard each other speak**. Do not blend their tone or let them converge.",
        "3. **Strict Isolation Rule:** Each respondent may react **ONLY** to the text inside their own assigned `SKIM PACKET`. Wherever text was lost to `[...text skipped while skimming...]`, `[...skimmed past...]`, or `*(rows skipped while skimming)*`, you MUST treat that gap as genuinely unread—do **NOT** guess, infer, or back-fill missing caveats from general knowledge or from another respondent's packet.",
        "4. Do **NOT** flatter the author, assume charitable intent, or soften objections. If a respondent is bored, confused, or furious after skimming Page 1–2, say so bluntly.",
        "",
        "### Mandatory Stage A Output Schema (Repeat Exactly for `R1`, then `R2`, then `R3`)",
        "For **each** of `R1`, `R2`, and `R3` separately, output exactly these five fields:",
        "1. **Gut Summary:** *(2 sentences max capturing what they think this proposal actually does after a 30-second skim)*",
        "2. **Instant Scepticism / 'Too Good to Be True' Trigger:** *(quote one exact phrase or number from their assigned skim that triggers immediate disbelief or anger, and explain why in 1 sentence)*",
        "3. **Comprehension Trap:** *(what concrete misunderstanding did the gaps / skipped text cause, or what technical phrase confused them?)*",
        "4. **Drop-Off Verdict:** *(`KEEP READING` or `BIN IT` — plus 1 sentence explaining the exact breaking point or hook)*",
        "5. **10-Word Hostile Headline:** *(exactly <= 10 words written like a hostile tabloid, select-committee, or social-media attack line)*",
        "",
        "> **STOP HERE IN TURN 1:** Stop after Stage A and wait for me to upload the full frozen PDF(s) for Stage B.",
        "",
        "---",
        "",
    ]

    retention_summary: Dict[str, float] = {}
    for resp_id, resp_desc, base_seed in RESPONDENTS:
        seed = base_seed + persona.index
        lines.append(f"### SKIM PACKET FOR {resp_id} (Seed {seed})")
        lines.append(f"*Respondent Sub-Type ({resp_id}): {resp_desc}*")
        lines.append("")

        total_orig = 0
        total_ret = 0
        doc_blocks: List[str] = []
        meta_parts: List[str] = []

        for d_idx, doc_id in enumerate(persona.doc_ids):
            doc_seed = seed + (d_idx * 1000)
            raw_md = docs[doc_id].md_path.read_text(encoding="utf-8")
            skimmed_md, meta = skim_markdown(raw_md, seed=doc_seed, prose_keep_rate=prose_keep_rate)
            total_orig += int(meta["original_words"])
            total_ret += int(meta["retained_words"])
            meta_parts.append(
                f"{doc_id}: {meta['retained_words']}/{meta['original_words']} words ({meta['retention_pct']}%)"
            )
            doc_blocks.append(
                "\n".join(
                    [
                        f"#### Skimmed Source: {doc_id} (`{docs[doc_id].md_path.name}` | Seed {doc_seed} | "
                        f"Retention {meta['retention_pct']}% — {meta['retained_words']}/{meta['original_words']} words)",
                        "",
                        skimmed_md,
                    ]
                )
            )

        combined_pct = round(100.0 * total_ret / max(1, total_orig), 1)
        retention_summary[resp_id] = combined_pct
        lines.append(
            f"**Skim Metadata ({resp_id} Combined):** {total_ret}/{total_orig} source words retained (**{combined_pct}%**) "
            + (f"[{'; '.join(meta_parts)}]" if len(meta_parts) > 1 else "")
        )
        lines.append("")
        lines.extend(doc_blocks)
        lines.append("")
        lines.append("---")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n", retention_summary


def write_reusable_prompts(out_dir: Path) -> Tuple[Path, Path]:
    """Write Turn 2 Stage B full-read prompt and Chat #9 master synthesis prompt."""
    turn2_path = out_dir / "TURN2_FULL_READ_PROMPT.md"
    turn2_body = """# STAGE B PROMPT — TURN 2 FULL-PDF AUDIT (PASTE WITH FROZEN PDF ATTACHED)

Here is/are the full, unredacted frozen PDF document(s) (including the full Page 1 layout and every table, footnote, and chart). Keep the **same three independent respondents (`R1`, `R2`, `R3`)** in their strict persona roles from Stage A. Have each respondent read the full attached PDF(s) from start to finish and answer Stage B below without softening their Stage A scepticism.

### Mandatory Stage B Output Schema

1. **Per-Respondent Comprehension Delta (`R1`, `R2`, `R3` separately):**
   - For each respondent, compare what they misunderstood or distrusted during the Stage A F-pattern skim against what became clear (or remained muddled) upon reading the full PDF.
   - Explicitly flag **what layout feature on Page 1 helped or failed** (visual hierarchy, tables, callout boxes, chart captions, or reading order).

2. **Surviving Objections (Cannot Be Dismissed by Missing Context):**
   - List every substantive objection from `R1`, `R2`, or `R3` that **still survives** after reading the complete PDF, citing **exact verbatim quotes** and **page/section numbers**.
   - Tag each surviving objection: `[CRITICAL COMPREHENSION FAILURE]`, `[POLITICAL / SALIENCE RISK]`, `[FISCAL / ANALYTICAL CHALLENGE]`, or `[MINOR CLARITY NIGGLE]`.

3. **1–5 Trust & Persuasion Scorecard:**
   - Score each respondent (`R1`, `R2`, `R3`) from `1` (Hostile / Rejects Premise) to `5` (Convinced / Persuaded to Support) on both:
     - **Credibility & Evidence Trust (1–5)**
     - **Persuasiveness / Political or Practical Viability (1–5)**
   - Give 1 concrete sentence justifying every score change (up or down) relative to Stage A.

4. **Clustered Segment Friction Table (with 2-Sentence Comms Rebuttals):**
   - Group all surviving objections into 3–5 themed friction rows using this exact Markdown table:

| Friction Theme | Frequency (`R1`/`R2`/`R3`) | Severity (High / Med / Low) | Exact Trigger Phrase & Page/Section | Recommended 2-Sentence External Comms Rebuttal (No PDF Rewrite) |
|---|---|---|---|---|
"""
    turn2_path.write_text(turn2_body, encoding="utf-8")

    chat9_path = out_dir / "CHAT9_MASTER_SYNTHESIS_PROMPT.md"
    chat9_body = """# CHAT #9 MASTER RED-TEAM SYNTHESIS PROMPT (CROSS-PERSONA TRIAGE)

You are the **Chief External Affairs & Analytical Review Editor** for Project DELTA (Pillar 2 — Higher Education, Model v0.5.1). Attached or pasted below are the complete **Stage A + Stage B Red-Team outputs across all 8 independent stakeholder personas** (`01` Non-Graduate Taxpayer, `02` Constituency MP, `03` Hostile Treasury Analyst, `04` Post-1992 VC/FD, `05` Russell Group Pro-VC, `06` Commercial PBSA REIT Analyst, `07` Angry Plan 2 Graduate, `08` Squeezed-Middle Parent).

Synthesise all 24 simulated respondents (`8 personas × R1/R2/R3`) strictly objectively—do **not** cheerlead for the policy package or minimise severe objections. Produce all three sections below:

### 1. Ranked Cross-Persona Friction Register
Sort all recurring objections across the 8 personas by **cross-persona frequency (count out of 8 personas / 24 respondents)** and **political or institutional severity**:
- Include: Rank, Friction Theme, Affected Personas, Stage A vs. Stage B Survival Rate (did reading the full PDF resolve it or did it harden?), Trigger Phrase(s), and Classification (`[COMMS COVER-NOTE]`, `[FAQ / BRIEFING Q&A]`, or `[FROZEN-PDF AUDIT CANDIDATE]`).

### 2. One-Page Internal Rebuttal Matrix (Top 10 Hostile Headlines)
Select the **10 deadliest hostile headlines / attack lines** surfaced across the 24 respondents and provide a ready-to-use **2-sentence factual rebuttal** for each, strictly anchored to verified `RP-2` and `MN-2` paragraph numbers (`RP-2 ¶X.Y`, `MN-2 ¶X.Y`) and locked Model `v0.5.1` figures:

| # | Hostile Attack Line (<= 10 Words) | Primary Persona(s) | Two-Sentence Factual Rebuttal (Plain English) | Locked Anchor (`RP-2` / `MN-2` ¶) |
|---|---|---|---|---|

### 3. Zero-Rewrite Triage Verdict (Frozen PDF Lock Gate)
Explicitly rule whether **any** single defect qualifies as a **Critical Comprehension Failure** that causes serious, unavoidable factual misreading of the full frozen PDFs—and strictly justify whether to:
- **HOLD FROZEN (Zero PDF Re-Issue):** Keep all 9 Pillar 2 PDFs locked as published and resolve every surviving objection purely via launch cover notes, press FAQ, and parliamentary briefing lines; **OR**
- **TARGETED ERRATUM / MICRO-PATCH:** Name the strictly finite defect(s), exact page number(s), and minimal word-level fix required if—and only if—a critical comprehension failure cannot be mitigated outside the PDF.
"""
    chat9_path.write_text(chat9_body, encoding="utf-8")
    return turn2_path, chat9_path


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Generate zero-API F-pattern red-team skim packets and Page 1 PNGs.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory for red-team packets.")
    parser.add_argument("--prose-keep-rate", type=float, default=0.25, help="Base sentence keep probability for body prose.")
    args = parser.parse_args(argv)

    out_dir: Path = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    png_dir = out_dir / "page1_pngs"
    png_dir.mkdir(parents=True, exist_ok=True)

    docs = discover_pillar2_docs(ROOT)

    # 1. Generate 8 Turn 1 persona packets
    rows: List[Tuple[str, str, float, float, float]] = []
    for persona in PERSONAS:
        content, ret = build_persona_packet(persona, docs, prose_keep_rate=args.prose_keep_rate)
        pkt_path = out_dir / persona.filename
        pkt_path.write_text(content, encoding="utf-8")
        r1, r2, r3 = ret["R1"], ret["R2"], ret["R3"]
        rows.append((persona.filename, " + ".join(persona.doc_ids), r1, r2, r3))

    # 2. Render 9 Page 1 PNGs
    render_backends: Dict[str, Tuple[str, int]] = {}
    for doc_id, asset in docs.items():
        out_png = png_dir / f"{doc_id}_page1.png"
        backend = render_page1_png(asset.pdf_path, out_png, dpi=150)
        render_backends[doc_id] = (backend, out_png.stat().st_size)

    # 3. Export reusable Turn 2 & Chat #9 prompts
    turn2_path, chat9_path = write_reusable_prompts(out_dir)

    # 4. Print verification table & enforce hard assertions
    print("\n=== F-PATTERN SKIM PACKET VERIFICATION TABLE ===")
    print(f"{'Packet File':34s} | {'Target Docs':15s} | {'R1 %':>6s} | {'R2 %':>6s} | {'R3 %':>6s}")
    print("-" * 79)
    for fname, tdocs, r1, r2, r3 in rows:
        print(f"{fname:34s} | {tdocs:15s} | {r1:5.1f}% | {r2:5.1f}% | {r3:5.1f}%")
        for label, val in (("R1", r1), ("R2", r2), ("R3", r3)):
            if not (15.0 <= val <= 40.0):
                raise AssertionError(f"{fname} {label} retention {val}% outside required [15%, 40%] range")

    print("\n=== PAGE 1 PNG SNAPSHOTS (9/9) ===")
    for doc_id, (backend, size_bytes) in render_backends.items():
        print(f"  [PNG] {doc_id:6s} -> {doc_id}_page1.png ({size_bytes:,} bytes via {backend})")
        if size_bytes <= 10_000:
            raise AssertionError(f"{doc_id}_page1.png unexpectedly small: {size_bytes} bytes")

    print(f"\n[PROMPT] {turn2_path.relative_to(ROOT)} ({turn2_path.stat().st_size:,} bytes)")
    print(f"[PROMPT] {chat9_path.relative_to(ROOT)} ({chat9_path.stat().st_size:,} bytes)")
    print("\nALL 8 PACKETS, 9 PAGE-1 PNGS, AND 2 REUSABLE PROMPTS VERIFIED PASS.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
