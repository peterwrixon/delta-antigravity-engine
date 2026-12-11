#!/usr/bin/env python3
"""
Deterministic Markdown Batch Sanitiser for Project DELTA Manuscripts (`RP-*` and `PP-*`).

Cleans rich-text chat-export artefacts without altering prose wording or locked numerical values:
  1. Strips escaped square brackets (`\\[` -> `[`, `\\]` -> `]`) across the document.
  2. Strips escaped minus signs (`\\-` -> `-`) and escaped underscores (`\\_` -> `_`) inside
     Markdown table cells/labels.
  3. Restores right-alignment (`---:`) on all numeric Markdown table columns and left-alignment
     (`---`) on text columns, complying with `config/presentation_standards.yaml` v1.2.
  4. Preserves exact leading indentation on `  of which: ` child rows.

CLI Usage:
    python3 scripts/clean_manuscript_markdown.py manuscripts/RP-2/RP-2.md
    python3 scripts/clean_manuscript_markdown.py --check manuscripts/PP-2/PP-2.md
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import List, Tuple

# Numeric-like cell matcher (handles optional bold/italic wrappers, currency, signs, %, pp, bn, neg, em-dash)
_NUMERIC_CELL_RE = re.compile(
    r"^(?:"
    r"[+-]?£?\d[\d,]*(?:\.\d+)?(?:\s*(?:%|pp|bn|m|k|x|bps))?"
    r"|£[+-]?\d[\d,]*(?:\.\d+)?(?:\s*(?:bn|m|k))?"
    r"|neg|—|-|n/a|distorted"
    r")$",
    re.IGNORECASE,
)

# Matches at least one digit or "neg" so an all-dash placeholder column is not mistaken for numeric
_HAS_NUMERIC_TOKEN_RE = re.compile(r"\d|\bneg\b", re.IGNORECASE)

# Separator row detector (e.g. `|---|---|---:|` or `| ----- | :---: |`)
_TABLE_SEP_RE = re.compile(r"^\|\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)+\|?\s*$")


def _split_pipe_row(line: str) -> List[str]:
    """Split a Markdown pipe-table row into raw cells while preserving leading `  of which:` indentation."""
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    raw_cells = stripped.split("|")
    out: List[str] = []
    for cell in raw_cells:
        # Remove the single Markdown padding space around pipes, preserving intentional `  of which:` indent
        if cell.startswith("   of which:") or cell.startswith("  of which:"):
            c = cell[1:].rstrip() if cell.startswith("   of which:") else cell.rstrip()
        elif cell.startswith(" &nbsp;&nbsp;") or cell.startswith("&nbsp;&nbsp;"):
            c = cell.strip()
        else:
            c = cell.strip()
        out.append(c)
    return out


def _is_numeric_cell(cell: str) -> bool:
    """Return True if a table cell represents a single numeric datum, 'neg', or em-dash."""
    cleaned = cell.strip()
    # Strip Markdown bold/italic wrappers around numbers (e.g. **+1.2**, *0.0*)
    while len(cleaned) >= 2 and (
        (cleaned.startswith("**") and cleaned.endswith("**"))
        or (cleaned.startswith("*") and cleaned.endswith("*"))
    ):
        if cleaned.startswith("**") and cleaned.endswith("**"):
            cleaned = cleaned[2:-2].strip()
        else:
            cleaned = cleaned[1:-1].strip()
    if not cleaned:
        return True
    return bool(_NUMERIC_CELL_RE.match(cleaned))


def _clean_table_block(block_lines: List[str]) -> Tuple[List[str], int]:
    """Clean escapes inside table cells and restore numeric right-alignment (`---:`)."""
    fixes = 0
    header_line = block_lines[0]
    sep_line = block_lines[1]
    data_lines = block_lines[2:]

    # Clean escaped minus signs and underscores inside all table lines
    cleaned_header = header_line.replace(r"\-", "-").replace(r"\_", "_")
    if cleaned_header != header_line:
        fixes += 1

    cleaned_data: List[str] = []
    for dl in data_lines:
        cd = dl.replace(r"\-", "-").replace(r"\_", "_")
        if cd != dl:
            fixes += 1
        cleaned_data.append(cd)

    header_cells = _split_pipe_row(cleaned_header)
    n_cols = len(header_cells)
    parsed_rows = [_split_pipe_row(dl) for dl in cleaned_data]

    # Determine column alignment from data cells
    align_tokens: List[str] = []
    for c_idx in range(n_cols):
        col_vals = [r[c_idx] for r in parsed_rows if c_idx < len(r)]
        non_empty = [v for v in col_vals if v.strip()]
        has_num = any(_HAS_NUMERIC_TOKEN_RE.search(v) for v in non_empty)
        all_num = bool(non_empty) and all(_is_numeric_cell(v) for v in non_empty)
        # Never right-align column 0 unless every entry is a bare numeric index/value (still default text left)
        if c_idx > 0 and has_num and all_num:
            align_tokens.append("---:")
        else:
            align_tokens.append("---")

    new_sep = "|" + "|".join(align_tokens) + "|"
    if new_sep != sep_line.strip():
        fixes += 1

    # Preserve exact row formatting (including `  of which: ` indentation)
    out_lines = [cleaned_header, new_sep] + cleaned_data
    return out_lines, fixes


def clean_markdown_text(text: str) -> Tuple[str, int]:
    """Deterministically sanitise Markdown export escapes and table alignments.

    Returns ``(cleaned_text, change_count)``.
    """
    had_trailing_nl = text.endswith("\n")
    changes = 0

    # 1. Strip escaped square brackets across prose and tables (e.g. \[A\] -> [A], \[2026\] -> [2026])
    step1 = text.replace(r"\[", "[").replace(r"\]", "]")
    if step1 != text:
        changes += text.count(r"\[") + text.count(r"\]")

    # 2. Scan tables line-by-line (skipping fenced code blocks)
    lines = step1.splitlines()
    out_lines: List[str] = []
    in_fence = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            in_fence = not in_fence
            out_lines.append(line)
            i += 1
            continue

        if (
            not in_fence
            and line.lstrip().startswith("|")
            and i + 1 < len(lines)
            and _TABLE_SEP_RE.match(lines[i + 1].strip())
        ):
            j = i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                j += 1
            block = lines[i:j]
            cleaned_block, block_fixes = _clean_table_block(block)
            changes += block_fixes
            out_lines.extend(cleaned_block)
            i = j
        else:
            out_lines.append(line)
            i += 1

    result = "\n".join(out_lines) + ("\n" if had_trailing_nl else "")
    return result, changes


def clean_markdown_file(path: Path, check_only: bool = False) -> int:
    """Sanitise a Markdown file in place (unless ``check_only=True``). Returns change count."""
    original = path.read_text(encoding="utf-8")
    cleaned, changes = clean_markdown_text(original)
    if changes > 0 and not check_only:
        path.write_text(cleaned, encoding="utf-8")
    return changes


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic Markdown export-escape and table-alignment sanitiser."
    )
    parser.add_argument("files", nargs="+", type=Path, help="Markdown file(s) to sanitise.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Dry-run mode: exit non-zero if any file requires sanitisation.",
    )
    args = parser.parse_args(argv)

    total_changes = 0
    for fpath in args.files:
        if not fpath.exists():
            print(f"[ERROR] File not found: {fpath}", file=sys.stderr)
            return 2
        n_changes = clean_markdown_file(fpath, check_only=args.check)
        total_changes += n_changes
        mode_tag = "NEEDS CLEAN" if args.check else "CLEANED"
        if n_changes > 0:
            print(f"[{mode_tag}] {fpath}: {n_changes} artefact fix(es)")
        else:
            print(f"[OK] {fpath}: 0 artefacts found")

    if args.check and total_changes > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
