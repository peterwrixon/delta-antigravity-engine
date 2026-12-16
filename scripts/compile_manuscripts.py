#!/usr/bin/env python3
"""
Deterministic manuscript compiler for Project DELTA Research & Policy Papers (RP-1 to RP-4, PP-2, PP-3).
Stitches sibling batch files (Single Source of Truth) in exact numerical order
into manuscripts/<DOC>/<DOC>.md with lossless SHA-256 verification.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from clean_manuscript_markdown import clean_markdown_text

MANUSCRIPTS = {
    "RP-1": [
        "rp_1_batch_1_front_matter_section_1_section_2.md",
        "rp_1_batch_2_section_3_section_4.md",
        "rp_1_batch_3_section_5_section_6.md",
        "rp_1_batch_4_sections_7_8_9_10.md",
    ],
    "RP-2": [
        "rp_2_batch_1_model_v0_4_0.md",
        "rp_2_batch_2_model_v0_4_0.md",
        "rp_2_batch_3_model_v0_4_0.md",
        "rp_2_batch_4_model_v0_4_0.md",
        "rp_2_batch_5_model_v0_4_0.md",
    ],
    "RP-3": [
        "project_delta_rp_3_v3_0_batch_1_front_matter_sections_1_and_2.md",
        "project_delta_rp_3_v3_0_batch_2_sections_3_and_4.md",
        "project_delta_rp_3_v3_0_batch_3_sections_5_6_glossary_and_bibliography.md",
    ],
    "RP-4": [
        "project_delta_rp_4_batch_1_front_matter_sections_1_2.md",
        "project_delta_rp_4_batch_2_sections_3_4.md",
        "project_delta_rp_4_batch_3_sections_5_6.md",
        "project_delta_rp_4_batch_4_sections_7_8.md",
    ],
    "PP-1": [
        "project_delta_policy_paper_1_batch_1_of_2.md",
        "project_delta_policy_paper_1_batch_2_of_2.md",
    ],
    "PP-2": [
        "project_delta_policy_paper_2_batch_1.md",
        "project_delta_policy_paper_2_batch_2.md",
    ],
    "PP-3": [
        "project_delta_policy_paper_3_batch_1_executive_brief_and_sections_1_to_3.md",
        "project_delta_policy_paper_3_batch_2_sections_4_to_6_and_annex.md",
    ],
}

# Match internal top-level section boundary across all manuscripts
SEPARATOR = "\n\n---\n\n"
_CHART_SPEC_COMMENT_RE = re.compile(
    r"\n*<!--\s*ANTIGRAVITY CHART DATA SPECS:.*?-->\s*",
    re.DOTALL,
)


def compile_all(only: list[str] | None = None, clean: bool = True) -> None:
    targets = {k: v for k, v in MANUSCRIPTS.items() if only is None or k in only}
    for rp, batches in targets.items():
        folder = ROOT / "manuscripts" / rp
        out_path = folder / f"{rp}.md"

        parts: list[str] = []
        hashes: list[str] = []
        for batch in batches:
            bp = folder / batch
            content = bp.read_text(encoding="utf-8").rstrip("\n")
            parts.append(content)
            hashes.append(hashlib.sha256(content.encode("utf-8")).hexdigest())

        stitched = SEPARATOR.join(parts) + "\n"

        # Lossless batch-stitch round-trip verification before post-stitch sanitisation
        pos = 0
        for idx, (part, expected_hash) in enumerate(zip(parts, hashes)):
            chunk = stitched[pos : pos + len(part)]
            actual_hash = hashlib.sha256(chunk.encode("utf-8")).hexdigest()
            assert actual_hash == expected_hash, f"Chunk hash mismatch in {rp} batch {idx + 1}"
            pos += len(part)
            if idx < len(parts) - 1:
                assert stitched[pos : pos + len(SEPARATOR)] == SEPARATOR
                pos += len(SEPARATOR)
        assert stitched[pos:] == "\n"

        # Strip embedded chart-spec HTML comment blocks cleanly after SHA-256 verification
        stripped_comments = 0
        if "<!-- ANTIGRAVITY CHART DATA SPECS:" in stitched:
            stitched, stripped_comments = _CHART_SPEC_COMMENT_RE.subn("\n\n", stitched)
            stitched = re.sub(r"\n{3,}", "\n\n", stitched).rstrip("\n") + "\n"

        sanitised_fixes = 0
        if clean:
            compiled, sanitised_fixes = clean_markdown_text(stitched)
        else:
            compiled = stitched

        out_path.write_text(compiled, encoding="utf-8")
        written = out_path.read_text(encoding="utf-8")
        assert written == compiled, f"Write verification failed for {out_path}"

        words = len(written.split())
        lines = len(written.splitlines())
        notes: list[str] = []
        if clean:
            notes.append(f"sanitiser_fixes={sanitised_fixes}")
        if stripped_comments:
            notes.append(f"stripped_spec_comments={stripped_comments}")
        extra_note = f", {', '.join(notes)}" if notes else ""
        print(
            f"[COMPILED] {out_path.relative_to(ROOT)}: "
            f"{len(written.encode('utf-8')):,} bytes | {lines:,} lines | {words:,} words "
            f"({len(batches)} batches verified 100% lossless{extra_note})"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Deterministic Project DELTA manuscript compiler")
    parser.add_argument("--only", nargs="+", choices=list(MANUSCRIPTS.keys()), default=None)
    parser.add_argument("--no-clean", action="store_true", help="Skip automatic post-stitch Markdown sanitisation.")
    args = parser.parse_args()
    compile_all(only=args.only, clean=not args.no_clean)
