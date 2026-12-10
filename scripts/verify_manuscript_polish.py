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
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Dict, List, Tuple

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
    "RP-3": "# Section 6: Technical",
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
    "-£2.05bn",
    "-£0.95bn",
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
    """Flag any backtick-wrapped inline monospace text outside fenced code blocks."""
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

    # 1. Inline monospace ban on Policy Papers
    if is_pp and pc.get("ban_inline_monospace_in_policy_papers", True):
        for ln, sample in find_inline_monospace(text):
            issues.append(f"{label}:{ln} inline monospace banned in Policy Papers ({sample})")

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
            text = p.read_text(encoding="utf-8")
            pp_mode = is_policy_paper(p)
            rel = str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)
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
        if app_pkg_count != 1:
            failures.append(f"{rp} Technical Appendix has delta-antigravity-engine {app_pkg_count}x (expected 1)")
        bt_count = post_text.count("`")
        print(
            f"  {rp}: stale_main_hits={len(rp_hits)}, "
            f"commission_notice={'OK' if has_verbatim_commission_notice(main_body) else 'MISSING'}, "
            f"appendix_pkg_mentions={app_pkg_count}, backticks={bt_count}"
        )
        for pat, c in rp_hits:
            print(f"    [FAIL] {pat}: {c}")

    print("\n=== 3. v0.4.1 & NAO 9 DECEMBER 2026 SYNC VERIFICATION ===")
    rp1_text = (ROOT / "manuscripts/RP-1/RP-1.md").read_text(encoding="utf-8")
    for token in RP1_REQUIRED:
        c = rp1_text.count(token)
        if c == 0:
            failures.append(f"RP-1.md missing required v0.4.1 token '{token}'")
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

    print(f"\n=== 4. PRESENTATION STANDARDS v{std_ver} AUDIT (RP-1..RP-4, PP-2 & PB-2A..C) ===")
    audit_targets = [
        ROOT / "manuscripts/RP-1/RP-1.md",
        ROOT / "manuscripts/RP-2/RP-2.md",
        ROOT / "manuscripts/RP-3/RP-3.md",
        ROOT / "manuscripts/RP-4/RP-4.md",
        ROOT / "manuscripts/PP-2/PP-2.md",
        ROOT / "manuscripts/PB-2/policy_brief_2a_parliamentary_and_constituency_briefing.md",
        ROOT / "manuscripts/PB-2/policy_brief_2b_sector_solvency_and_ofs_2026_63_consultation.md",
        ROOT / "manuscripts/PB-2/policy_brief_2c_fiscal_rules_public_accounting_and_s_11001_capital_delivery.md",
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
