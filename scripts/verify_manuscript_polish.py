#!/usr/bin/env python3
"""
Automated Zero-Loss & Release-Polish Verification Gate for Project DELTA (RP-1 to RP-4).
Compares compiled manuscripts against git `main` baselines and asserts all Workstream 1-5 invariants.
"""

from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent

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
    "-£0.21bn",
    "-£2.51bn",
    "£81,800",
    "£71.2bn",
    "£37,932",
    "29.04%",
    "80%–84%",
]

RP1_FORBIDDEN_STALE = [
    "-£2.11bn",
    "£10.1bn",
    "£70,990",
    "£65.6bn",
    "£35,532",
    "£4.73bn",
    "£6.81bn",
    "29.56%",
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


def find_political_party_tables(text: str) -> list[tuple[int, str, list[str]]]:
    """Flag any Markdown table containing named UK political-party rows (non-partisan guardrail)."""
    lines = text.splitlines()
    findings: list[tuple[int, str, list[str]]] = []
    i = 0
    last_heading = "(top)"
    while i < len(lines):
        if lines[i].startswith("#"):
            last_heading = lines[i].strip()
        if lines[i].startswith("|") and i + 1 < len(lines) and lines[i + 1].startswith("|") and "---" in lines[i + 1]:
            start_line = i + 1
            j = i + 2
            matched_parties: list[str] = []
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


def main() -> int:
    failures: list[str] = []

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
        # Also verify Independent Commission Notice & single appendix package mention
        if "Independent Commission Notice:" not in main_body:
            failures.append(f"{rp} missing Independent Commission Notice")
        app_pkg_count = app_body.lower().count("delta-antigravity-engine")
        if app_pkg_count != 1:
            failures.append(f"{rp} Technical Appendix has delta-antigravity-engine {app_pkg_count}x (expected 1)")
        # Verify zero inline backticks
        bt_count = post_text.count("`")
        if bt_count > 0:
            failures.append(f"{rp} contains {bt_count} backtick characters (zero-backtick rule)")
        print(
            f"  {rp}: stale_main_hits={len(rp_hits)}, "
            f"commission_notice={'OK' if 'Independent Commission Notice:' in main_body else 'MISSING'}, "
            f"appendix_pkg_mentions={app_pkg_count}, backticks={bt_count}"
        )
        for pat, c in rp_hits:
            print(f"    [FAIL] {pat}: {c}")

    print("\n=== 3. v0.3.2 & NAO 9 DECEMBER 2026 SYNC VERIFICATION ===")
    rp1_text = (ROOT / "manuscripts/RP-1/RP-1.md").read_text(encoding="utf-8")
    for token in RP1_REQUIRED:
        c = rp1_text.count(token)
        if c == 0:
            failures.append(f"RP-1.md missing required v0.3.2 token '{token}'")
        print(f"  RP-1 required '{token}': {c} hits -> {'PASS' if c > 0 else 'FAIL'}")

    for token in RP1_FORBIDDEN_STALE:
        c = rp1_text.count(token)
        if c > 0:
            failures.append(f"RP-1.md still contains stale v0.3.1 token '{token}' ({c}x)")
        print(f"  RP-1 forbidden '{token}': {c} hits -> {'PASS' if c == 0 else 'FAIL'}")

    rp2_text = (ROOT / "manuscripts/RP-2/RP-2.md").read_text(encoding="utf-8")
    for token in RP2_REQUIRED:
        c = rp2_text.count(token)
        if c == 0:
            failures.append(f"RP-2.md missing required NAO Dec 2026 token '{token}'")
        print(f"  RP-2 required '{token}': {c} hits -> {'PASS' if c > 0 else 'FAIL'}")

    print("\n=== 4. NON-PARTISAN POLITICAL-PARTY TABLE CHECK (config/presentation_standards.yaml) ===")
    audit_targets = [
        ROOT / "manuscripts/RP-1/RP-1.md",
        ROOT / "manuscripts/RP-2/RP-2.md",
        ROOT / "manuscripts/RP-3/RP-3.md",
        ROOT / "manuscripts/RP-4/RP-4.md",
    ] + sorted((ROOT / "manuscripts/PP-2").glob("*.md"))
    for p in audit_targets:
        if not p.exists():
            continue
        rel = str(p.relative_to(ROOT))
        party_tables = find_political_party_tables(p.read_text(encoding="utf-8"))
        if party_tables:
            for line_no, heading, parties in party_tables:
                print(f"  [FLAG] {rel}:{line_no} ({heading}) -> named party rows: {', '.join(parties)}")
                failures.append(f"{rel}:{line_no} contains political-party attribution table ({heading}: {', '.join(parties)})")
        else:
            print(f"  {rel}: 0 political-party attribution tables -> PASS")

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
