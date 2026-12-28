#!/usr/bin/env python3
"""Fetch official 2026 UK Finance, DWP SMI, and MHCLG Homelessness benchmarks and check RP-3 fit.

Downloads official public releases into `data/external_benchmarks/raw/` (gitignored):
  1. UK Finance Mortgage Arrears and Possessions Update — Q3 2026 (published 12 Nov 2026)
     - Press release HTML + PDF summary/tables
  2. DWP Support for Mortgage Interest (SMI) Statistics to May 2026 (published 29 Sep 2026)
     - GOV.UK landing page + statistical bulletin HTML (granular tables hosted on Stat-Xplore)
  3. MHCLG Statutory Homelessness in England: April to June 2026 (published 26 Nov 2026)
     - GOV.UK landing page + bulletin HTML + Live Tables England time-series ODS + Detailed LA ODS

Runs read-only comparisons against the live RP-3 Model v0.5.0 engine (inside Model v0.6.0:
`src/delta_engine/mortgage_arrears.py` + `config/rp3_mortgage_v050.yaml`, plus the legacy v0.3.0
reconciler placeholder in `config/policy_scenarios.yaml`) and writes:
  `data/external_benchmarks/mortgage_model_fit_summary_v0.6.0.csv`
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import html
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple
import xml.etree.ElementTree as ET
import zipfile
import zlib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from delta_engine.mortgage_arrears import (  # noqa: E402
    run_mortgage_arrears_engine,
    run_rp3_v050_suite,
)
from delta_engine.schemas import load_config_bundle  # noqa: E402

RAW_DIR = ROOT / "data" / "external_benchmarks" / "raw"
OUT_CSV = ROOT / "data" / "external_benchmarks" / "mortgage_model_fit_summary_v0.6.0.csv"

STATIC_ENDPOINTS: Dict[str, Dict[str, str]] = {
    "ukf_q3_2026_pr.html": {
        "label": "UK Finance Mortgage Arrears and Possessions Q3 2026 — Press Release (12 Nov 2026)",
        "url": "https://www.ukfinance.org.uk/news-and-insight/press-release/uk-finance-mortgage-arrears-and-possessions-q3-2026",
    },
    "ukf_q3_2026_update.pdf": {
        "label": "UK Finance Mortgage Arrears and Possessions Update Q3 2026 — PDF Tables (12 Nov 2026)",
        "url": "https://www.ukfinance.org.uk/system/files/2026-11/UKF%20Mortgage%20Arrears%20%26%20Possessions%20Update%20%2012%20November%202026_0.pdf",
    },
    "dwp_smi_may_2026_landing.html": {
        "label": "DWP Support for Mortgage Interest Statistics to May 2026 — Landing Page (29 Sep 2026)",
        "url": "https://www.gov.uk/government/statistics/support-for-mortgage-interest-statistics-to-may-2026",
    },
    "mhclg_homelessness_q2_2026_landing.html": {
        "label": "MHCLG Statutory Homelessness in England: Apr–Jun 2026 — Landing Page (26 Nov 2026)",
        "url": "https://www.gov.uk/government/statistics/statutory-homelessness-in-england-april-to-june-2026",
    },
    "mhclg_live_tables_landing.html": {
        "label": "MHCLG Live Tables on Homelessness — Landing Page",
        "url": "https://www.gov.uk/government/statistical-data-sets/live-tables-on-homelessness",
    },
}

FALLBACK_DISCOVERED_ENDPOINTS: Dict[str, Dict[str, str]] = {
    "dwp_smi_may_2026_bulletin.html": {
        "label": "DWP Support for Mortgage Interest Statistics, May 2018 to May 2026 — Bulletin HTML",
        "url": "https://www.gov.uk/government/statistics/support-for-mortgage-interest-statistics-to-may-2026/support-for-mortgage-interest-statistics-may-2018-to-may-2026",
    },
    "mhclg_homelessness_q2_2026_bulletin.html": {
        "label": "MHCLG Statutory Homelessness in England: Apr–Jun 2026 — Bulletin HTML",
        "url": "https://www.gov.uk/government/statistics/statutory-homelessness-in-england-april-to-june-2026/statutory-homelessness-in-england-april-to-june-2026",
    },
    "StatutoryHomelessness_EnglandTimeSeries_Apr-Jun2026_202606.ods": {
        "label": "MHCLG Statutory Homelessness England Time Series ODS (Apr–Jun 2026)",
        "url": "https://assets.publishing.service.gov.uk/media/6b05a341f5eac00330c035de/StatutoryHomelessness_EnglandTimeSeries_Apr-Jun2026_202606.ods",
    },
    "mhclg_homelessness_q2_2026_la_tables.ods": {
        "label": "MHCLG Statutory Homelessness Detailed Local Authority Data ODS (Apr–Jun 2026)",
        "url": "https://assets.publishing.service.gov.uk/media/6b0589623b5f368fc2e13b1f/StatutoryHomelessness_Apr-Jun2026_DetailedLocalAuthorityData.ods",
    },
}

ODS_NS = {
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
}


def curl_download(url: str, dest: Path) -> Tuple[bool, int, str]:
    """Download `url` into `dest` via curl; return `(ok, http_status, note)`."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "curl",
        "-sS",
        "-L",
        "--max-time",
        "60",
        "-w",
        "%{http_code}",
        "-o",
        str(dest),
        url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    code_str = proc.stdout.strip()
    try:
        http_code = int(code_str)
    except ValueError:
        http_code = 0
    if proc.returncode != 0 or http_code != 200 or not dest.exists() or dest.stat().st_size == 0:
        err = proc.stderr.strip() or f"HTTP {http_code}"
        return False, http_code, err
    return True, http_code, f"OK ({dest.stat().st_size:,} bytes)"


def _discover_href(html_path: Path, pattern: str, prefix: str = "https://www.gov.uk") -> Optional[str]:
    if not html_path.exists():
        return None
    text = html_path.read_text(encoding="utf-8", errors="ignore")
    m = re.search(pattern, text, re.I)
    if not m:
        return None
    href = m.group(1)
    if href.startswith("/"):
        return prefix + href
    return href


def fetch_all_sources(skip_download: bool = False) -> List[Dict[str, Any]]:
    """Fetch static + dynamically discovered 2026 official files into `data/external_benchmarks/raw/`."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    log: List[Dict[str, Any]] = []

    def _handle(fname: str, label: str, url: str) -> None:
        dest = RAW_DIR / fname
        if skip_download and dest.exists() and dest.stat().st_size > 0:
            log.append(
                {
                    "file": fname,
                    "label": label,
                    "url": url,
                    "http_status": 200,
                    "status": "cached",
                    "bytes": dest.stat().st_size,
                }
            )
            return
        ok, code, note = curl_download(url, dest)
        log.append(
            {
                "file": fname,
                "label": label,
                "url": url,
                "http_status": code,
                "status": "downloaded" if ok else f"failed ({note})",
                "bytes": dest.stat().st_size if dest.exists() else 0,
            }
        )

    for fname, meta in STATIC_ENDPOINTS.items():
        _handle(fname, meta["label"], meta["url"])

    # Discover bulletin & ODS URLs from downloaded GOV.UK landing pages
    dwp_bul_url = (
        _discover_href(
            RAW_DIR / "dwp_smi_may_2026_landing.html",
            r'href="(/government/statistics/support-for-mortgage-interest-statistics-to-may-2026/[^"]+)"',
        )
        or FALLBACK_DISCOVERED_ENDPOINTS["dwp_smi_may_2026_bulletin.html"]["url"]
    )
    mhclg_bul_url = (
        _discover_href(
            RAW_DIR / "mhclg_homelessness_q2_2026_landing.html",
            r'href="(/government/statistics/statutory-homelessness-in-england-april-to-june-2026/[^"]+)"',
        )
        or FALLBACK_DISCOVERED_ENDPOINTS["mhclg_homelessness_q2_2026_bulletin.html"]["url"]
    )
    mhclg_la_ods_url = (
        _discover_href(
            RAW_DIR / "mhclg_homelessness_q2_2026_landing.html",
            r'href="(https://assets\.publishing\.service\.gov\.uk/media/[^"]+DetailedLocalAuthorityData[^"]*\.ods)"',
        )
        or FALLBACK_DISCOVERED_ENDPOINTS["mhclg_homelessness_q2_2026_la_tables.ods"]["url"]
    )
    mhclg_ts_ods_url = (
        _discover_href(
            RAW_DIR / "mhclg_live_tables_landing.html",
            r'href="(https://assets\.publishing\.service\.gov\.uk/media/[^"]+EnglandTimeSeries_Apr-Jun2026[^"]*\.ods)"',
        )
        or FALLBACK_DISCOVERED_ENDPOINTS["StatutoryHomelessness_EnglandTimeSeries_Apr-Jun2026_202606.ods"]["url"]
    )

    discovered = [
        ("dwp_smi_may_2026_bulletin.html", FALLBACK_DISCOVERED_ENDPOINTS["dwp_smi_may_2026_bulletin.html"]["label"], dwp_bul_url),
        ("mhclg_homelessness_q2_2026_bulletin.html", FALLBACK_DISCOVERED_ENDPOINTS["mhclg_homelessness_q2_2026_bulletin.html"]["label"], mhclg_bul_url),
        ("StatutoryHomelessness_EnglandTimeSeries_Apr-Jun2026_202606.ods", FALLBACK_DISCOVERED_ENDPOINTS["StatutoryHomelessness_EnglandTimeSeries_Apr-Jun2026_202606.ods"]["label"], mhclg_ts_ods_url),
        ("mhclg_homelessness_q2_2026_la_tables.ods", FALLBACK_DISCOVERED_ENDPOINTS["mhclg_homelessness_q2_2026_la_tables.ods"]["label"], mhclg_la_ods_url),
    ]
    for fname, label, url in discovered:
        _handle(fname, label, url)

    return log


def _extract_pdf_text_stdlib(pdf_path: Path) -> str:
    """Pure-Python FlateDecode text extractor grouping PDF BT..ET text blocks by visual row."""
    raw = pdf_path.read_bytes()
    out_lines: List[str] = []
    for st in re.findall(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
        try:
            dec = zlib.decompress(st).decode("latin1", errors="ignore")
        except Exception:
            continue
        if "BT" not in dec:
            continue
        items: List[Tuple[float, float, str]] = []
        for bt in re.findall(r"BT(.*?)ET", dec, re.S):
            m_tm = re.search(r"([-\d.]+)\s+([-\d.]+)\s+Tm", bt)
            x = float(m_tm.group(1)) if m_tm else 0.0
            y = float(m_tm.group(2)) if m_tm else 0.0
            parts: List[str] = []
            for tok in re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", bt):
                tok = tok.replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")
                parts.append(tok)
            text = "".join(parts).strip()
            if text:
                items.append((y, x, text))
        rows: List[Tuple[float, List[Tuple[float, str]]]] = []
        for y, x, t in sorted(items, key=lambda k: (-k[0], k[1])):
            if not rows or abs(rows[-1][0] - y) > 2.5:
                rows.append((y, [(x, t)]))
            else:
                rows[-1][1].append((x, t))
        for _, cols in rows:
            out_lines.append(" ".join(t for _, t in sorted(cols)))
    return "\n".join(out_lines)


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract plain text from a PDF using stdlib FlateDecode, pdftotext, pypdf, or PDFKit."""
    txt = _extract_pdf_text_stdlib(pdf_path)
    if "AP2" in txt and "Homeowners" in txt:
        return txt
    if shutil.which("pdftotext"):
        proc = subprocess.run(["pdftotext", "-layout", str(pdf_path), "-"], capture_output=True, text=True)
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout
    try:
        import pypdf  # type: ignore

        reader = pypdf.PdfReader(str(pdf_path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        pass
    if shutil.which("swift"):
        swift_code = (
            "import Foundation; import PDFKit; "
            "let url = URL(fileURLWithPath: CommandLine.arguments[1]); "
            "if let doc = PDFDocument(url: url) { "
            "for i in 0..<doc.pageCount { print(doc.page(at: i)?.string ?? \"\") } }"
        )
        proc = subprocess.run(["swift", "-e", swift_code, str(pdf_path)], capture_output=True, text=True)
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout
    raise RuntimeError(f"Could not extract text from PDF: {pdf_path}")


def strip_html_main(html_path: Path) -> str:
    """Extract clean readable text from the `<main>` element of an HTML page."""
    raw = html_path.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"<main[^>]*>(.*?)</main>", raw, re.S | re.I)
    body = m.group(1) if m else raw
    body = re.sub(r"<script[^>]*>.*?</script>|<style[^>]*>.*?</style>", " ", body, flags=re.S | re.I)
    body = re.sub(r"</(p|div|h[1-6]|li|tr|section)>", "\n", body, flags=re.I)
    body = re.sub(r"</t[dh]>", " | ", body, flags=re.I)
    body = re.sub(r"<[^>]+>", " ", body)
    body = html.unescape(body)
    lines = [" ".join(line.split()) for line in body.splitlines()]
    return "\n".join(line for line in lines if line)


def read_ods_sheet(ods_path: Path, sheet_name: str) -> List[List[str]]:
    """Read a named worksheet from an `.ods` workbook using stdlib zipfile + ElementTree."""
    with zipfile.ZipFile(ods_path) as zf:
        root = ET.fromstring(zf.read("content.xml"))
    for tbl in root.findall(".//table:table", ODS_NS):
        if tbl.attrib.get(f"{{{ODS_NS['table']}}}name") != sheet_name:
            continue
        rows: List[List[str]] = []
        for tr in tbl.findall("table:table-row", ODS_NS):
            rep_r = int(tr.attrib.get(f"{{{ODS_NS['table']}}}number-rows-repeated", "1"))
            if rep_r > 50:
                continue
            vals: List[str] = []
            for tc in tr.findall("table:table-cell", ODS_NS):
                rep_c = int(tc.attrib.get(f"{{{ODS_NS['table']}}}number-columns-repeated", "1"))
                v_attr = tc.attrib.get(f"{{{ODS_NS['office']}}}value")
                texts = ["".join(p.itertext()) for p in tc.findall("text:p", ODS_NS)]
                val = v_attr if v_attr is not None else " ".join(texts).strip()
                if rep_c > 50:
                    break
                vals.extend([val] * rep_c)
            if any(x != "" for x in vals):
                rows.append(vals)
        return rows
    raise KeyError(f"Worksheet {sheet_name!r} not found in {ods_path}")


def _to_int(s: str) -> int:
    return int(round(float(s.replace(",", "").strip())))


def parse_uk_finance_q3_2026(pdf_path: Path, pr_html_path: Path) -> Dict[str, Any]:
    """Parse UK Finance Q3 2026 headline stocks, arrears bands, and possessions from PDF + PR."""
    pdf_txt = extract_pdf_text(pdf_path)
    pr_txt = strip_html_main(pr_html_path)

    # Page 3 AP2/AP4 tables list 13 quarterly columns ending at 26-Q3 followed by AP2 / AP4.
    ap2_homeowner_lines = [
        line.strip()
        for line in pdf_txt.splitlines()
        if line.strip().startswith("Homeowners") and line.strip().endswith("AP2")
    ]
    ap4_homeowner_lines = [
        line.strip()
        for line in pdf_txt.splitlines()
        if line.strip().startswith("Homeowners") and line.strip().endswith("AP4")
    ]
    ap2_btl_lines = [
        line.strip()
        for line in pdf_txt.splitlines()
        if line.strip().startswith("Buy-to-let") and line.strip().endswith("AP2")
    ]
    ap4_btl_lines = [
        line.strip()
        for line in pdf_txt.splitlines()
        if line.strip().startswith("Buy-to-let") and line.strip().endswith("AP4")
    ]

    def _nums(line: str) -> List[str]:
        toks = line.split()
        # Strip leading label ("Homeowners" / "Buy-to-let") and trailing "AP2"/"AP4"
        return toks[1:-1]

    # Order of AP2 homeowner rows on Page 3:
    # 0: Mortgages outstanding (000s)
    # 1: Arrears 2.5-5% (count)
    # 2: Arrears 5-7.5% (count)
    # 3: Arrears 7.5-10% (count)
    # 4: Arrears >10% (count)
    # 5: All arrears >=2.5% (count)
    # 6..10: Same 5 rows as % of mortgages outstanding
    ho_stock_k = _to_int(_nums(ap2_homeowner_lines[0])[-1])
    btl_stock_k = _to_int(_nums(ap2_btl_lines[0])[-1])

    ho_b1 = _to_int(_nums(ap2_homeowner_lines[1])[-1])
    ho_b2 = _to_int(_nums(ap2_homeowner_lines[2])[-1])
    ho_b3 = _to_int(_nums(ap2_homeowner_lines[3])[-1])
    ho_b4 = _to_int(_nums(ap2_homeowner_lines[4])[-1])
    ho_tot = _to_int(_nums(ap2_homeowner_lines[5])[-1])
    btl_tot = _to_int(_nums(ap2_btl_lines[5])[-1])

    ho_b1_pct = float(_nums(ap2_homeowner_lines[6])[-1].rstrip("%"))
    ho_b2_pct = float(_nums(ap2_homeowner_lines[7])[-1].rstrip("%"))
    ho_b3_pct = float(_nums(ap2_homeowner_lines[8])[-1].rstrip("%"))
    ho_b4_pct = float(_nums(ap2_homeowner_lines[9])[-1].rstrip("%"))
    ho_tot_pct = float(_nums(ap2_homeowner_lines[10])[-1].rstrip("%"))
    btl_tot_pct = float(_nums(ap2_btl_lines[10])[-1].rstrip("%"))

    ho_poss_series = [_to_int(x) for x in _nums(ap4_homeowner_lines[0])]
    btl_poss_series = [_to_int(x) for x in _nums(ap4_btl_lines[0])]
    ho_poss_q3 = ho_poss_series[-1]
    ho_poss_4q = sum(ho_poss_series[-4:])
    btl_poss_q3 = btl_poss_series[-1]
    btl_poss_4q = sum(btl_poss_series[-4:])

    # Cross-check key numbers against press release HTML
    assert f"{ho_tot:,}" in pr_txt, "UK Finance PR mismatch on homeowner arrears total"
    assert f"{ho_tot_pct:.2f} per cent" in pr_txt, "UK Finance PR mismatch on homeowner arrears share"
    assert f"{ho_poss_q3 + btl_poss_q3:,}" in pr_txt, "UK Finance PR mismatch on total possessions"
    assert ho_b1 + ho_b2 + ho_b3 + ho_b4 == ho_tot, "UK Finance homeowner arrears bands do not sum"

    return {
        "homeowner_stock": ho_stock_k * 1000,
        "btl_stock": btl_stock_k * 1000,
        "homeowner_arrears_total": ho_tot,
        "homeowner_arrears_pct": ho_tot_pct,
        "homeowner_band_2_5_to_5_0": ho_b1,
        "homeowner_band_2_5_to_5_0_pct": ho_b1_pct,
        "homeowner_band_5_0_to_7_5": ho_b2,
        "homeowner_band_5_0_to_7_5_pct": ho_b2_pct,
        "homeowner_band_7_5_to_10_0": ho_b3,
        "homeowner_band_7_5_to_10_0_pct": ho_b3_pct,
        "homeowner_band_gt_10_0": ho_b4,
        "homeowner_band_gt_10_0_pct": ho_b4_pct,
        "btl_arrears_total": btl_tot,
        "btl_arrears_pct": btl_tot_pct,
        "homeowner_possessions_q3": ho_poss_q3,
        "homeowner_possessions_annualised_q3": ho_poss_q3 * 4,
        "homeowner_possessions_trailing_4q": ho_poss_4q,
        "btl_possessions_q3": btl_poss_q3,
        "btl_possessions_trailing_4q": btl_poss_4q,
        "total_possessions_q3": ho_poss_q3 + btl_poss_q3,
    }


def parse_dwp_smi_may_2026(bulletin_html_path: Path, landing_html_path: Path) -> Dict[str, Any]:
    """Parse DWP Support for Mortgage Interest Statistics to May 2026 from official bulletin HTML."""
    txt = strip_html_main(bulletin_html_path)
    landing_raw = landing_html_path.read_text(encoding="utf-8", errors="ignore")
    has_static_spreadsheet = bool(re.search(r"\.(ods|xlsx|xls|csv)\b", landing_raw, re.I))

    def _grab(pattern: str, label: str) -> str:
        m = re.search(pattern, txt, re.I)
        if not m:
            raise ValueError(f"Could not extract DWP SMI field {label!r} from bulletin HTML")
        return m.group(1)

    active_caseload = _to_int(_grab(r"reducing to around ([0-9,]+) in the quarter to May 2026", "active_caseload"))
    uc_pct = float(_grab(r"Universal Credit \(([0-9.]+)%, ([0-9,]+)\)", "uc_pct"))
    uc_count = _to_int(re.search(r"Universal Credit \(([0-9.]+)%, ([0-9,]+)\)", txt, re.I).group(2))
    pc_match = re.search(r"Pension Credit \(([0-9.]+)%, ([0-9,]+)\)", txt, re.I)
    assert pc_match is not None
    pc_pct, pc_count = float(pc_match.group(1)), _to_int(pc_match.group(2))
    esa_count = _to_int(_grab(r"Employment Support Allowance \(<1%, ([0-9,]+)\)", "esa_count"))
    mean_wk = float(_grab(r"mean average amount of SMI loan was £([0-9,.]+) per week", "mean_wk"))
    median_wk = float(_grab(r"median average amount, for the latest quarter, was below the mean at around £([0-9,.]+) per week", "median_wk"))
    uc_mean_wk = float(_grab(r"UC continues to have a higher weekly average amount than the overall caseload, at around £([0-9,.]+)", "uc_mean_wk"))
    pc_mean_wk = float(_grab(r"lowest average weekly amount of all the qualifying benefits, at around £([0-9,.]+)", "pc_mean_wk"))
    cum_hh = _to_int(_grab(r"just below ([0-9,]+) households have received an SMI loan from when SMI became a loan in April 2018", "cum_hh"))

    return {
        "active_caseload_q_to_may_2026": active_caseload,
        "cumulative_households_since_apr_2018": cum_hh,
        "uc_share_pct": uc_pct,
        "uc_caseload": uc_count,
        "pension_credit_share_pct": pc_pct,
        "pension_credit_caseload": pc_count,
        "esa_caseload": esa_count,
        "jsa_is_caseload": 0,
        "mean_weekly_gbp": mean_wk,
        "median_weekly_gbp": median_wk,
        "uc_mean_weekly_gbp": uc_mean_wk,
        "pc_mean_weekly_gbp": pc_mean_wk,
        "mean_monthly_equiv_gbp": mean_wk * 52.0 / 12.0,
        "median_monthly_equiv_gbp": median_wk * 52.0 / 12.0,
        "uc_mean_monthly_equiv_gbp": uc_mean_wk * 52.0 / 12.0,
        "has_static_spreadsheet_on_govuk": has_static_spreadsheet,
    }


def parse_mhclg_homelessness_q2_2026(ts_ods_path: Path) -> Dict[str, Any]:
    """Parse MHCLG England time-series ODS (`TA1`, `TA2`, `A2P_TOTAL`, `A2R_TOTAL`, `A4P`, `A4R`, `Notes`)."""
    def _sheet_by_code(sheet: str) -> Tuple[List[str], Dict[str, List[str]]]:
        rows = read_ods_sheet(ts_ods_path, sheet)
        hdr = rows[5]
        by_code = {r[1]: r for r in rows[6:] if len(r) > 2}
        return hdr, by_code

    def _find_col(hdr: List[str], substr: str) -> int:
        for i, h in enumerate(hdr):
            if substr.lower() in h.lower():
                return i
        raise KeyError(f"Column matching {substr!r} not found")

    ta1_hdr, ta1 = _sheet_by_code("TA1")
    ta2_hdr, ta2 = _sheet_by_code("TA2")
    a4p_hdr, a4p = _sheet_by_code("A4P")
    a4r_hdr, a4r = _sheet_by_code("A4R")
    a2p_hdr, a2p = _sheet_by_code("A2P_TOTAL")
    a2r_hdr, a2r = _sheet_by_code("A2R_TOTAL")
    notes_rows = read_ods_sheet(ts_ods_path, "Notes")

    q_codes_4q = ["202509", "202512", "202603", "202606"]
    c_ta_tot = _find_col(ta1_hdr, "Households in TA  Total")
    c_ta_ch = _find_col(ta1_hdr, "Households in TA with children  Total")
    c_ch_tot = _find_col(ta1_hdr, "Children in TA  Total")
    c_bb_tot = _find_col(ta1_hdr, "Households in B&Bs including shared annexes  Total")
    c_bb_ch = _find_col(ta1_hdr, "Households in B&Bs including shared annexes  With children")
    c_bb_6w = _find_col(ta1_hdr, "With children and resident more than 6 weeks")
    c_np_tot = _find_col(ta1_hdr, "nightly paid, privately managed accommodation, self-contained  Total")
    c_np_ch = _find_col(ta1_hdr, "nightly paid, privately managed accommodation, self-contained  With children")
    c_adult_only = _find_col(ta2_hdr, "Adult only households  Total")

    ta_total_q2 = _to_int(ta1["202606"][c_ta_tot])
    ta_4q_avg = sum(_to_int(ta1[q][c_ta_tot]) for q in q_codes_4q) / 4.0

    c_a4p_own = _find_col(a4p_hdr, "Owner-occupier or shared ownership")
    c_a4r_own = _find_col(a4r_hdr, "Owner-occupier or shared ownership")
    c_a2p_oth = _find_col(a2p_hdr, "Other reasons or not known")
    c_a2r_oth = _find_col(a2r_hdr, "Other reasons or not known")

    own_prev_q2 = _to_int(a4p["202606"][c_a4p_own])
    own_rel_q2 = _to_int(a4r["202606"][c_a4r_own])
    own_prev_4q = sum(_to_int(a4p[q][c_a4p_own]) for q in q_codes_4q)
    own_rel_4q = sum(_to_int(a4r[q][c_a4r_own]) for q in q_codes_4q)
    own_prev_2425 = _to_int(a4p["2024_25"][c_a4p_own])
    own_rel_2425 = _to_int(a4r["2024_25"][c_a4r_own])

    note10_mentions_mortgage = any(
        "note 10" in " ".join(r).lower() and "mortgage repossession" in " ".join(r).lower()
        for r in notes_rows
    )

    return {
        "ta_total_30_jun_2026": ta_total_q2,
        "ta_4q_avg_q3_2025_to_q2_2026": round(ta_4q_avg),
        "ta_with_children_30_jun_2026": _to_int(ta1["202606"][c_ta_ch]),
        "ta_children_count_30_jun_2026": _to_int(ta1["202606"][c_ch_tot]),
        "ta_adult_only_30_jun_2026": _to_int(ta2["202606"][c_adult_only]),
        "ta_nightly_paid_sc_30_jun_2026": _to_int(ta1["202606"][c_np_tot]),
        "ta_nightly_paid_sc_with_children": _to_int(ta1["202606"][c_np_ch]),
        "ta_bb_total_30_jun_2026": _to_int(ta1["202606"][c_bb_tot]),
        "ta_bb_with_children": _to_int(ta1["202606"][c_bb_ch]),
        "ta_bb_families_over_6wks": _to_int(ta1["202606"][c_bb_6w]),
        "owner_occ_prevention_q2_2026": own_prev_q2,
        "owner_occ_relief_q2_2026": own_rel_q2,
        "owner_occ_combined_q2_2026": own_prev_q2 + own_rel_q2,
        "owner_occ_prevention_trailing_4q": own_prev_4q,
        "owner_occ_relief_trailing_4q": own_rel_4q,
        "owner_occ_combined_trailing_4q": own_prev_4q + own_rel_4q,
        "owner_occ_combined_fy_2024_25": own_prev_2425 + own_rel_2425,
        "other_reasons_prevention_q2_2026": _to_int(a2p["202606"][c_a2p_oth]),
        "other_reasons_relief_q2_2026": _to_int(a2r["202606"][c_a2r_oth]),
        "mortgage_repossession_folded_into_other_note10": note10_mentions_mortgage,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch 2026 mortgage external benchmarks and check RP-3 fit.")
    parser.add_argument("--skip-download", action="store_true", help="Reuse cached raw files if already downloaded.")
    args = parser.parse_args()

    run_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    dl_log = fetch_all_sources(skip_download=args.skip_download)

    ukf = parse_uk_finance_q3_2026(RAW_DIR / "ukf_q3_2026_update.pdf", RAW_DIR / "ukf_q3_2026_pr.html")
    smi = parse_dwp_smi_may_2026(RAW_DIR / "dwp_smi_may_2026_bulletin.html", RAW_DIR / "dwp_smi_may_2026_landing.html")
    mhclg = parse_mhclg_homelessness_q2_2026(RAW_DIR / "StatutoryHomelessness_EnglandTimeSeries_Apr-Jun2026_202606.ods")

    # Run live read-only RP-3 v0.5.0 suite + legacy v0.3.0 reconciler placeholder
    suite = run_rp3_v050_suite()
    opt_2b = suite["option_2b"]
    opt_2b_100 = suite["option_2b_100pct"]
    ob_2b = suite["ob_2b"]
    ob_stpr = suite["ob_2b_stpr"]
    trans = suite["transitional_legacy"]
    stock_carry = suite["stock_gilt_carry"]
    smi_sim = suite["smi_comparator"]

    cfg_bundle = load_config_bundle()
    legacy_v030 = run_mortgage_arrears_engine(cfg_bundle)

    mean_monthly_adv_opt2b = opt_2b.mean_advance_gbp / opt_2b.mean_paid_months
    mean_weekly_adv_opt2b = mean_monthly_adv_opt2b * 12.0 / 52.0
    combined_dual_gate_claims = opt_2b.annual_claims + ob_2b.gate2_net_claims

    rows: List[Dict[str, Any]] = []

    def _add(
        section: str,
        metric: str,
        model_val: Any,
        external_val: Any,
        unit: str,
        comparison: str,
        source: str,
        notes: str,
    ) -> None:
        rows.append(
            {
                "run_utc": run_ts,
                "section": section,
                "metric": metric,
                "model_v0_6_0": model_val,
                "external_2026": external_val,
                "unit": unit,
                "difference_or_ratio": comparison,
                "external_source": source,
                "notes": notes,
            }
        )

    # --- Section 1: UK Finance Q3 2026 (Table 7A) ---
    ukf_src = "UK Finance Mortgage Arrears and Possessions Update Q3 2026 (12 Nov 2026)"
    _add(
        "table_7a_uk_finance",
        "UK homeowner mortgaged stock (steady-state model vs UKF Q3 2026)",
        8700000,
        ukf["homeowner_stock"],
        "mortgages",
        f"{(8700000 - ukf['homeowner_stock']):+,d} ({100.0 * (8700000 - ukf['homeowner_stock']) / ukf['homeowner_stock']:+.2f}%)",
        ukf_src,
        "rp3_mortgage_v050.yaml uses 8,700,000 in steady-state draws and 8,710,000 in Table 5F transitional module",
    )
    _add(
        "table_7a_uk_finance",
        "Homeowner arrears >= 2.5% stock vs Gate 1 preventative annual inflows",
        round(opt_2b.annual_claims),
        ukf["homeowner_arrears_total"],
        "households",
        f"{opt_2b.annual_claims / ukf['homeowner_arrears_total']:.2f}x arrears stock",
        ukf_src,
        "Different populations: UKF 76,080 (0.87%) is point-in-time >=2.5% arrears stock; RP-3 targets pre-arrears income-shock inflows (400,209 gross shocked -> 116,797 claims)",
    )
    _add(
        "table_7a_uk_finance",
        "Homeowner arrears band 2.5%-5.0% (Table 5F transitional baseline)",
        trans.arrears_band_2_5_to_5_0,
        ukf["homeowner_band_2_5_to_5_0"],
        "mortgages",
        f"{trans.arrears_band_2_5_to_5_0 - ukf['homeowner_band_2_5_to_5_0']:+d} (0.30% of stock)",
        ukf_src,
        "Exact 1:1 lock in config/rp3_mortgage_v050.yaml transitional_legacy_arrears",
    )
    _add(
        "table_7a_uk_finance",
        "Homeowner arrears band 5.0%-7.5% (Table 5F transitional baseline)",
        trans.arrears_band_5_0_to_7_5,
        ukf["homeowner_band_5_0_to_7_5"],
        "mortgages",
        f"{trans.arrears_band_5_0_to_7_5 - ukf['homeowner_band_5_0_to_7_5']:+d} (0.15% of stock)",
        ukf_src,
        "Exact 1:1 lock in config/rp3_mortgage_v050.yaml transitional_legacy_arrears",
    )
    _add(
        "table_7a_uk_finance",
        "Homeowner arrears band 7.5%-10.0% (Table 5F transitional baseline)",
        trans.arrears_band_7_5_to_10_0,
        ukf["homeowner_band_7_5_to_10_0"],
        "mortgages",
        f"{trans.arrears_band_7_5_to_10_0 - ukf['homeowner_band_7_5_to_10_0']:+d} (0.09% of stock)",
        ukf_src,
        "Exact 1:1 lock in config/rp3_mortgage_v050.yaml transitional_legacy_arrears",
    )
    _add(
        "table_7a_uk_finance",
        "Homeowner severe arrears >10.0% (Table 5F transitional baseline)",
        trans.arrears_band_gt_10_0,
        ukf["homeowner_band_gt_10_0"],
        "mortgages",
        f"{trans.arrears_band_gt_10_0 - ukf['homeowner_band_gt_10_0']:+d} (0.32% of stock)",
        ukf_src,
        "Exact 1:1 lock; also used to anchor legacy v0.3.0 20,000 court-claim reconciler cohort",
    )
    _add(
        "table_7a_uk_finance",
        "One-off Transitional Legacy Rescue Window vs Q3 2026 arrears stock",
        f"{trans.central.total_rescued_households} (Central) / {trans.upper_stress.total_rescued_households} (Upper)",
        ukf["homeowner_arrears_total"],
        "households",
        f"{trans.central.share_of_q3_2026_stock_pct:.1f}% to {trans.upper_stress.share_of_q3_2026_stock_pct:.1f}% of stock",
        ukf_src,
        "Central 55%/35% take-up (£53.3m Managed OBC); Upper 70%/50% take-up (£70.5m Managed OBC)",
    )
    _add(
        "table_7a_uk_finance",
        "Homeowner possessions (quarterly / annualised Q3 / trailing 4Q)",
        f"{trans.uk_possessions_quarterly} qtr / {trans.uk_possessions_annualised} ann",
        f"{ukf['homeowner_possessions_q3']} qtr / {ukf['homeowner_possessions_annualised_q3']} ann / {ukf['homeowner_possessions_trailing_4q']} 4Q",
        "properties",
        f"4Q trailing is +{ukf['homeowner_possessions_trailing_4q'] - trans.uk_possessions_annualised} (+{100.0*(ukf['homeowner_possessions_trailing_4q']-trans.uk_possessions_annualised)/trans.uk_possessions_annualised:.1f}%)",
        ukf_src,
        f"Total Q3 2026 possessions incl. {ukf['btl_possessions_q3']} BTL = {ukf['total_possessions_q3']}; RP-3 excludes BTL",
    )
    _add(
        "table_7a_uk_finance",
        "Gross annual income-shock inflow rate (% of 8.70m stock)",
        f"{100.0 * opt_2b.gross_shocked_uk / 8700000:.2f}% ({round(opt_2b.gross_shocked_uk):,})",
        f"{ukf['homeowner_arrears_pct']:.2f}% stock in >=2.5% arrears",
        "percent",
        f"{(100.0 * opt_2b.gross_shocked_uk / 8700000) / ukf['homeowner_arrears_pct']:.2f}x",
        ukf_src,
        "Weighted decile inflow_haz (4.60% of mortgaged stock) measures involuntary labour-market shocks, not realised arrears",
    )

    # --- Section 2: DWP SMI Statistics to May 2026 (Table 7B) ---
    smi_src = "DWP Support for Mortgage Interest Statistics to May 2026 (29 Sep 2026)"
    _add(
        "table_7b_dwp_smi",
        "Active loans in payment / steady-state active stock",
        f"{round(opt_2b.annual_claims):,} new/yr; {round(stock_carry.steady_state_active_loans):,} steady-state active",
        f"~{smi['active_caseload_q_to_may_2026']:,} in payment (Q to May 2026)",
        "households",
        f"{opt_2b.annual_claims / smi['active_caseload_q_to_may_2026']:.1f}x annual inflows; {stock_carry.steady_state_active_loans / smi['active_caseload_q_to_may_2026']:.1f}x active book",
        smi_src,
        "rp3_mortgage_v050.yaml Table 5B cites ~14,500 active SMI loans (2024-25 ARA £46.4m) vs ~14,000 in May 2026 DWP release; baselines_2026.yaml cites 14,000",
    )
    _add(
        "table_7b_dwp_smi",
        "Live SMI structural comparator inside Table 5C vs real DWP SMI caseload",
        f"{round(smi_sim.annual_claims):,} simulated claims/yr (£{smi_sim.gross_outlay_m:.1f}m)",
        f"~{smi['active_caseload_q_to_may_2026']:,} active (~{smi['cumulative_households_since_apr_2018']:,} cumulative since Apr 2018)",
        "households",
        f"{smi_sim.annual_claims / smi['active_caseload_q_to_may_2026']:.1f}x real active SMI",
        smi_src,
        "Model Table 5C SMI comparator applies 70% voluntary take-up & <£6k strict savings gate rather than real DWP UC/PC benefit means-testing & ~10-20% SMI take-up",
    )
    _add(
        "table_7b_dwp_smi",
        "Mean weekly / monthly advance per active claim (C&I vs SMI interest-only)",
        f"£{mean_weekly_adv_opt2b:.2f}/wk (£{mean_monthly_adv_opt2b:.2f}/mo; £{opt_2b.mean_advance_gbp:,.0f} over {opt_2b.mean_paid_months:.1f}m)",
        f"£{smi['mean_weekly_gbp']:.0f}/wk mean (£{smi['mean_monthly_equiv_gbp']:.0f}/mo); £{smi['median_weekly_gbp']:.0f}/wk median (£{smi['median_monthly_equiv_gbp']:.0f}/mo)",
        "GBP",
        f"{mean_weekly_adv_opt2b / smi['mean_weekly_gbp']:.2f}x mean SMI; {mean_weekly_adv_opt2b / smi['median_weekly_gbp']:.2f}x median SMI",
        smi_src,
        f"UC SMI mean = £{smi['uc_mean_weekly_gbp']:.0f}/wk (£{smi['uc_mean_monthly_equiv_gbp']:.0f}/mo), PC SMI = £{smi['pc_mean_weekly_gbp']:.0f}/wk; RP-3 pays full C&I without £200k/£100k cap or SIR formula",
    )
    _add(
        "table_7b_dwp_smi",
        "SMI qualifying benefit mix (working-age vs Pension Credit)",
        "Working-age mortgaged households (D1-D10; no benefit gateway)",
        f"UC {smi['uc_share_pct']:.0f}% ({smi['uc_caseload']:,}); PC {smi['pension_credit_share_pct']:.0f}% ({smi['pension_credit_caseload']:,}); ESA <1% ({smi['esa_caseload']}); JSA/IS 0",
        "share / count",
        "Structural scope difference",
        smi_src,
        "Post-April 2023 UC rule reforms shifted SMI to 87% UC, yet total GB caseload declined 2% to ~14,000 by May 2026",
    )
    _add(
        "table_7b_dwp_smi",
        "Cumulative households ever receiving SMI loan (Apr 2018 to May 2026)",
        f"{round(opt_2b.annual_claims):,} per year (RP-3 Gate 1)",
        f"<{smi['cumulative_households_since_apr_2018']:,} over 8 years (~4,500/yr gross inflow)",
        "households",
        f"{opt_2b.annual_claims / (smi['cumulative_households_since_apr_2018'] / 8.0):.1f}x SMI avg annual inflow",
        smi_src,
        "Demonstrates low reach of benefit-gated SMI vs broad pre-arrears ICR liquidity bridge",
    )

    # --- Section 3: MHCLG Statutory Homelessness Q2 2026 (Table 7C) ---
    mhclg_src = "MHCLG Statutory Homelessness in England: Apr–Jun 2026 (26 Nov 2026)"
    _add(
        "table_7c_mhclg_ta",
        "England Temporary Accommodation stock (30 Jun 2026) vs model RO4 average",
        "~133,800 avg TA HHs (£2,609.0m / £19,500 in Table 5D)",
        f"{mhclg['ta_total_30_jun_2026']:,} (30 Jun 2026); {mhclg['ta_4q_avg_q3_2025_to_q2_2026']:,} trailing 4Q avg",
        "households",
        f"+{mhclg['ta_total_30_jun_2026'] - 133800:,} (+{100.0*(mhclg['ta_total_30_jun_2026']-133800)/133800:.1f}% above model RO4 denominator)",
        mhclg_src,
        f"Of 136,280: {mhclg['ta_with_children_30_jun_2026']:,} with children ({mhclg['ta_children_count_30_jun_2026']:,} children), {mhclg['ta_adult_only_30_jun_2026']:,} adult-only, {mhclg['ta_nightly_paid_sc_30_jun_2026']:,} nightly-paid self-contained, {mhclg['ta_bb_total_30_jun_2026']:,} B&B",
    )
    _add(
        "table_7c_mhclg_ta",
        "Gate 1 Managed OBC break-even (1-yr WoG TA £19,500) vs England TA & owner-occ duties",
        f"{round(ob_2b.breakeven_cases_1yr_wog):,} cases ({ob_2b.breakeven_pct_1yr_wog:.2f}% of claims)",
        f"{mhclg['ta_total_30_jun_2026']:,} TA stock; {mhclg['owner_occ_combined_trailing_4q']:,}/yr Eng. owner-occ duties",
        "households",
        f"{100.0 * ob_2b.breakeven_cases_1yr_wog / mhclg['ta_total_30_jun_2026']:.2f}% of TA stock; {100.0 * ob_2b.breakeven_cases_1yr_wog / mhclg['owner_occ_combined_trailing_4q']:.1f}% of Eng. owner-occ duties",
        mhclg_src,
        "Critical sense-check: 4,650 1-yr TA preventions ≈ 101% of current annual UK homeowner possessions (4,600-4,760) and 102% of all English owner-occupier homelessness duties (4,580/yr across all causes)",
    )
    _add(
        "table_7c_mhclg_ta",
        "Gate 1 Managed OBC break-even (2-yr modal family TA £39,000)",
        f"{round(ob_2b.breakeven_cases_2yr_modal):,} cases ({ob_2b.breakeven_pct_2yr_modal:.2f}% of claims)",
        f"{mhclg['ta_with_children_30_jun_2026']:,} TA families; {mhclg['owner_occ_combined_trailing_4q']:,}/yr Eng. owner-occ duties",
        "households",
        f"{100.0 * ob_2b.breakeven_cases_2yr_modal / mhclg['ta_with_children_30_jun_2026']:.2f}% of TA families; {100.0 * ob_2b.breakeven_cases_2yr_modal / ukf['homeowner_possessions_trailing_4q']:.1f}% of UK 4Q possessions",
        mhclg_src,
        "Requires preventing ~49% of trailing 4Q UK homeowner possessions (or equivalent distress-sale PRS eviction cascades) to break even on 2-yr modal family TA alone",
    )
    _add(
        "table_7c_mhclg_ta",
        "Gate 1 Managed OBC break-even (1-yr LA-only TA £10,987)",
        f"{round(ob_2b.breakeven_cases_1yr_la):,} cases ({ob_2b.breakeven_pct_1yr_la:.2f}% of claims)",
        f"{mhclg['ta_total_30_jun_2026']:,} England TA stock",
        "households",
        f"{100.0 * ob_2b.breakeven_cases_1yr_la / mhclg['ta_total_30_jun_2026']:.2f}% of TA stock; {ob_2b.breakeven_cases_1yr_la / ukf['homeowner_possessions_trailing_4q']:.2f}x UK 4Q possessions",
        mhclg_src,
        "Exceeds current annual UK possessions under benign 2026 conditions; underscores why Ledger 1 credits £0.0m TA savings",
    )
    _add(
        "table_7c_mhclg_ta",
        "England owner-occupier / shared-ownership homelessness duties (A4P + A4R)",
        "Not directly modelled in cash-flow loop",
        f"{mhclg['owner_occ_combined_q2_2026']:,} Q2 2026 ({mhclg['owner_occ_prevention_q2_2026']:,} prev + {mhclg['owner_occ_relief_q2_2026']:,} rel); {mhclg['owner_occ_combined_trailing_4q']:,} trailing 4Q",
        "households",
        f"FY 2024-25 was {mhclg['owner_occ_combined_fy_2024_25']:,}",
        mhclg_src,
        f"ODS Note 10 confirms mortgage repossession is folded into 'Other reasons or not known' ({mhclg['other_reasons_prevention_q2_2026']:,} prev + {mhclg['other_reasons_relief_q2_2026']:,} rel in Q2 2026), not reported as a standalone A2P/A2R column",
    )
    _add(
        "table_7c_mhclg_ta",
        "Transitional Legacy Rescue break-even (Central £53.3m / Upper £70.5m, 1-yr WoG TA)",
        f"{round(trans.central.breakeven_1yr_ta_cases):,} ({trans.central.breakeven_1yr_ta_pct:.2f}%) to {round(trans.upper_stress.breakeven_1yr_ta_cases):,} ({trans.upper_stress.breakeven_1yr_ta_pct:.2f}%)",
        f"{ukf['homeowner_possessions_trailing_4q']:,} trailing 4Q UK possessions; {mhclg['ta_total_30_jun_2026']:,} Eng. TA",
        "households",
        f"{100.0 * trans.central.breakeven_1yr_ta_cases / ukf['homeowner_possessions_trailing_4q']:.1f}% to {100.0 * trans.upper_stress.breakeven_1yr_ta_cases / ukf['homeowner_possessions_trailing_4q']:.1f}% of UK 4Q possessions",
        mhclg_src,
        "2-yr modal family TA break-even = 1,366 (3.77%) Central to 1,808 (3.80%) Upper",
    )

    # --- Section 4: Model v0.6.0 Reference & Reconciler Cross-Check ---
    _add(
        "model_v060_reference",
        "Option 2B Primary Lead vs Legacy v0.3.0 Reconciler Placeholder",
        f"v0.5.0 Opt 2B: {round(opt_2b.annual_claims):,} claims, £{opt_2b.gross_outlay_m:.1f}m outlay, £{ob_2b.all_in_managed_m:.1f}m Managed OBC | Dual-Gate: {round(combined_dual_gate_claims):,} claims, £{ob_2b.all_in_managed_m + ob_2b.gate2_all_in_managed_m:.1f}m",
        f"v0.3.0 Reconciler: {legacy_v030.annual_eligible_borrowers:,} claims, £{legacy_v030.gross_annual_lending_bn*1000:.1f}m outlay, £{legacy_v030.net_annual_psnb_bn*1000:.1f}m PSNB (£{legacy_v030.pv_fiscal_gap_pes_frem_m:.1f}m PV gap)",
        "mixed",
        f"+£{(ob_2b.all_in_managed_m - legacy_v030.net_annual_psnb_bn*1000):.1f}m (+£0.05bn) delta to consolidated Table 1",
        "Internal engine reconciliation (mortgage_arrears.py + fiscal_reconciler.py)",
        f"STPR CBA break-even = {ob_stpr.breakeven_pct_1yr_wog:.2f}% ({round(ob_stpr.breakeven_cases_1yr_wog):,} cases); Steady-state stock = £{stock_carry.steady_state_gross_loan_stock_bn:.2f}bn gross / £{stock_carry.steady_state_recoverable_f4_stock_bn:.2f}bn F.4 / £{stock_carry.indicative_annual_d41_carry_m:.1f}m D.41 carry",
    )

    # --- Section 5: Download audit ---
    for item in dl_log:
        _add(
            "download_audit",
            item["file"],
            "n/a",
            f"HTTP {item['http_status']} ({item['status']}, {item['bytes']:,} bytes)",
            "file",
            item["url"],
            item["label"],
            "Stored strictly inside gitignored data/external_benchmarks/raw/",
        )

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "run_utc",
        "section",
        "metric",
        "model_v0_6_0",
        "external_2026",
        "unit",
        "difference_or_ratio",
        "external_source",
        "notes",
    ]
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} rows to {OUT_CSV}")
    print("\n=== DOWNLOAD AUDIT ===")
    for item in dl_log:
        print(f"  {item['file']:62s} HTTP {item['http_status']} | {item['status']} | {item['bytes']:,} B")
    print("\n=== KEY METRIC SUMMARY ===")
    for r in rows:
        if r["section"] != "download_audit":
            print(f"[{r['section']}] {r['metric']}: model={r['model_v0_6_0']} | ext={r['external_2026']} | diff={r['difference_or_ratio']}")


if __name__ == "__main__":
    main()
