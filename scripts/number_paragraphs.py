#!/usr/bin/env python3
"""Deterministic, Idempotent Section-Scoped Paragraph Numbering for Project DELTA (`RP-2` & `MN-2`).

Implements the OBR/NAO prose-block convention:
  - Strips any existing `<span class="para-num">¶?[^<]+</span>\\s*` prefixes first (idempotent) and emits font-safe `<span class="para-num">X.Y</span> `.
  - Tracks major numbered sections (`# Section 1:`..`# Section 7:` in RP-2; `## 1.`..`## 6.` in MN-2),
    resetting the paragraph counter to `.1` at each section (`1.1`, `1.2`, ..., `2.1`, ...).
  - Stops before `# Section 8: Technical` in `RP-2` and before the closing `---` sign-off in `MN-2`.
  - Numbers substantive prose paragraphs only (lead-in paragraph + immediately following bulleted/numbered
    list counts as a single numbered block anchored on the lead-in paragraph). Skips front matter,
    headings, tables, figure embeds, blockquotes, horizontal rules, HTML comments, fenced code blocks,
    display math (`$$...$$`), `**Sign convention:**` banners, and italic table/figure footnotes.
  - Exports `outputs/paragraph_index.json` mapping `"RP-2 ¶X.Y"` / `"MN-2 ¶X.Y"` -> metadata + preview.

CLI Usage:
    venv/bin/python scripts/number_paragraphs.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INDEX_PATH = ROOT / "outputs" / "paragraph_index.json"

RP1_BATCHES = [
    ROOT / "manuscripts" / "RP-1" / "rp_1_batch_1_front_matter_section_1_section_2.md",
    ROOT / "manuscripts" / "RP-1" / "rp_1_batch_2_section_3_section_4.md",
    ROOT / "manuscripts" / "RP-1" / "rp_1_batch_3_section_5_section_6.md",
    ROOT / "manuscripts" / "RP-1" / "rp_1_batch_4_sections_7_8_9_10.md",
]
RP2_BATCHES = [
    ROOT / "manuscripts" / "RP-2" / "rp_2_batch_1_model_v0_4_0.md",
    ROOT / "manuscripts" / "RP-2" / "rp_2_batch_2_model_v0_4_0.md",
    ROOT / "manuscripts" / "RP-2" / "rp_2_batch_3_model_v0_4_0.md",
    ROOT / "manuscripts" / "RP-2" / "rp_2_batch_4_model_v0_4_0.md",
    ROOT / "manuscripts" / "RP-2" / "rp_2_batch_5_model_v0_4_0.md",
]
RP4_BATCHES = [
    ROOT / "manuscripts" / "RP-4" / "project_delta_rp_4_batch_1_front_matter_sections_1_2.md",
    ROOT / "manuscripts" / "RP-4" / "project_delta_rp_4_batch_2_sections_3_4.md",
    ROOT / "manuscripts" / "RP-4" / "project_delta_rp_4_batch_3_sections_5_6.md",
    ROOT / "manuscripts" / "RP-4" / "project_delta_rp_4_batch_4_sections_7_8.md",
]
MN2_PATH = ROOT / "manuscripts" / "MN-2" / "MN-2_Open_Methodological_Note_ESA2010_Student_Loans.md"

_PARA_PREFIX_RE = re.compile(r'^(?:<span class="para-num">¶?[^<]+</span>\s*)+')
_RP1_SEC_RE = re.compile(r"^# Section (\d+):")
_RP1_STOP_RE = re.compile(r"^# Section 10:\s*Technical\b")
_RP2_SEC_RE = re.compile(r"^# Section (\d+):")
_RP2_STOP_RE = re.compile(r"^# Section 8:\s*Technical\b")
_RP4_SEC_RE = re.compile(r"^# (\d+)\.\s+")
_RP4_STOP_RE = re.compile(r"^# 8\.\s+Complete Technical\b")
_MN2_SEC_RE = re.compile(r"^## (\d+)\.\s+")


def _strip_md_for_preview(text: str) -> str:
    """Produce a clean plain-text preview (max 120 chars) for paragraph_index.json."""
    s = _PARA_PREFIX_RE.sub("", text).strip()
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:120]


def _is_non_prose_start(stripped: str) -> bool:
    """Return True if a line begins a structural/non-prose block that must not be numbered."""
    if not stripped:
        return True
    if stripped.startswith(("#", "|", "![", ">", "---", "```", "$$", "<!--")):
        return True
    if stripped.startswith(("* ", "- ")) or re.match(r"^\d+\.\s+", stripped):
        return True
    if stripped.startswith("**Sign convention:**"):
        return True
    # Single-asterisk table footnotes, figure captions, and table banners (e.g., *Source:*, *Active Pathway:*)
    if stripped.startswith("*") and not stripped.startswith("**"):
        if re.match(r"^\*(?:Source|Sources|Note|Barnett|Figure\s|Active\s|Why does)", stripped):
            return True
        if stripped.endswith("*") and len(stripped) > 2:
            return True
    return False


def number_doc_files(
    *,
    doc_label: str,
    files: List[Path],
    section_re: re.Pattern[str],
    stop_re: Optional[re.Pattern[str]] = None,
    stop_on_final_rule_in_last_section: bool = False,
) -> Dict[str, Dict[str, object]]:
    """Apply deterministic section-scoped paragraph numbering across `files` and return index entries."""
    index: Dict[str, Dict[str, object]] = {}
    cur_section: Optional[int] = None
    para_idx = 0
    stopped = False

    for file_path in files:
        orig_text = file_path.read_text(encoding="utf-8")
        raw_lines = orig_text.splitlines()
        out_lines: List[str] = []
        in_code_fence = False
        in_display_math = False
        in_html_comment = False
        in_table = False
        in_list_block = False
        in_prose_para = False

        rel_file = str(file_path.relative_to(ROOT))

        for line in raw_lines:
            clean_line = _PARA_PREFIX_RE.sub("", line)
            stripped = clean_line.strip()

            # Check hard stop condition (RP-2 Section 8 or MN-2 final sign-off rule)
            if not stopped:
                if stop_re is not None and stop_re.match(stripped):
                    stopped = True
                elif stop_on_final_rule_in_last_section and cur_section == 6 and stripped == "---":
                    stopped = True

            if stopped:
                out_lines.append(clean_line)
                continue

            # Track fenced code blocks
            if stripped.startswith("```"):
                in_code_fence = not in_code_fence
                in_prose_para = False
                in_list_block = False
                in_table = False
                out_lines.append(clean_line)
                continue
            if in_code_fence:
                out_lines.append(clean_line)
                continue

            # Track HTML comments
            if not in_html_comment and stripped.startswith("<!--"):
                in_prose_para = False
                in_list_block = False
                in_table = False
                if "-->" not in stripped[4:]:
                    in_html_comment = True
                out_lines.append(clean_line)
                continue
            if in_html_comment:
                if "-->" in stripped:
                    in_html_comment = False
                out_lines.append(clean_line)
                continue

            # Track display math ($$ ... $$)
            if stripped.startswith("$$"):
                in_prose_para = False
                in_list_block = False
                in_table = False
                if not (len(stripped) > 2 and stripped.endswith("$$")):
                    in_display_math = not in_display_math
                out_lines.append(clean_line)
                continue
            if in_display_math:
                out_lines.append(clean_line)
                continue

            # Major section header check (updates cur_section and resets paragraph counter)
            m_sec = section_re.match(stripped)
            if m_sec:
                cur_section = int(m_sec.group(1))
                para_idx = 0
                in_prose_para = False
                in_list_block = False
                in_table = False
                out_lines.append(clean_line)
                continue

            # Front matter before Section 1 remains untouched
            if cur_section is None:
                out_lines.append(clean_line)
                continue

            # Blank line closes any open prose paragraph / table / list block
            if not stripped:
                in_prose_para = False
                in_list_block = False
                in_table = False
                out_lines.append(clean_line)
                continue

            # Markdown tables
            if stripped.startswith("|"):
                in_table = True
                in_prose_para = False
                in_list_block = False
                out_lines.append(clean_line)
                continue
            if in_table:
                in_table = False

            # List items (or wrapped continuation lines inside an open list item)
            if stripped.startswith(("* ", "- ")) or re.match(r"^\d+\.\s+", stripped):
                in_list_block = True
                in_prose_para = False
                out_lines.append(clean_line)
                continue
            if in_list_block and not _is_non_prose_start(stripped):
                out_lines.append(clean_line)
                continue

            # Non-prose structural lines (headings, blockquotes, figures, rules, banners, footnotes)
            if _is_non_prose_start(stripped):
                in_prose_para = False
                in_list_block = False
                out_lines.append(clean_line)
                continue

            # Continuation line inside an already-numbered prose paragraph
            if in_prose_para:
                out_lines.append(clean_line)
                continue

            # New substantive prose paragraph block!
            para_idx += 1
            anchor_id = f"{para_idx}"
            key = f"{doc_label} ¶{cur_section}.{anchor_id}"
            prefix = f'<span class="para-num">{cur_section}.{anchor_id}</span> '
            out_lines.append(prefix + clean_line.lstrip())
            index[key] = {
                "doc": doc_label,
                "section": cur_section,
                "file": rel_file,
                "preview": _strip_md_for_preview(clean_line),
            }
            in_prose_para = True

        # Preserve trailing newline only if original file had one, and avoid touching unchanged files
        had_nl = orig_text.endswith("\n")
        new_text = "\n".join(out_lines) + ("\n" if had_nl else "")
        if new_text != orig_text:
            file_path.write_text(new_text, encoding="utf-8")

    return index


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Apply idempotent section-scoped paragraph numbering to RP-2 and MN-2.")
    parser.add_argument("--index-out", type=Path, default=DEFAULT_INDEX_PATH, help="Output JSON index path.")
    args = parser.parse_args(argv)

    rp1_index = number_doc_files(
        doc_label="RP-1",
        files=RP1_BATCHES,
        section_re=_RP1_SEC_RE,
        stop_re=_RP1_STOP_RE,
    )
    rp2_index = number_doc_files(
        doc_label="RP-2",
        files=RP2_BATCHES,
        section_re=_RP2_SEC_RE,
        stop_re=_RP2_STOP_RE,
    )
    rp4_index = number_doc_files(
        doc_label="RP-4",
        files=RP4_BATCHES,
        section_re=_RP4_SEC_RE,
        stop_re=_RP4_STOP_RE,
    )
    mn2_index = number_doc_files(
        doc_label="MN-2",
        files=[MN2_PATH],
        section_re=_MN2_SEC_RE,
        stop_on_final_rule_in_last_section=True,
    )

    combined = {**rp1_index, **rp2_index, **rp4_index, **mn2_index}
    args.index_out.parent.mkdir(parents=True, exist_ok=True)
    args.index_out.write_text(json.dumps(combined, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"[PARAGRAPHS] RP-1 indexed: {len(rp1_index)} paragraphs (Sections 1-9)")
    print(f"[PARAGRAPHS] RP-2 indexed: {len(rp2_index)} paragraphs (Sections 1-7)")
    print(f"[PARAGRAPHS] RP-4 indexed: {len(rp4_index)} paragraphs (Sections 1-7)")
    print(f"[PARAGRAPHS] MN-2 indexed: {len(mn2_index)} paragraphs (Sections 1-6)")
    print(f"[INDEX]      Wrote {len(combined)} total entries to {args.index_out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
