#!/usr/bin/env python3
"""Fetch official 2026 DfE/SLC/ONS benchmarks via curl and run HE Model v0.6.0 fit & backtest checks.

Downloads official public releases into `data/external_benchmarks/raw/` (gitignored):
  1. DfE Student loan forecasts for England: 2025-26 (published 9 July 2026)
  2. DfE Student loan forecasts - earnings: 2025-26 (published 27 August 2026)
  3. SLC Student loans in England: 2025 to 2026 (published 18 June 2026; updated 2 July 2026)
  4. DfE Graduate labour market outcomes (LEO): 2023-24 (published 25 June 2026)
  5. DfE Graduate labour market statistics (GLMS): 2024
  6. ONS KAB9 (Whole Economy AWE Total Pay) & D7BT (CPI All Items) for 2023-24 -> 2026 uprating

Runs read-only comparisons against Model v0.6.0 (`student_finance.py` 75,000-borrower CRN panel
and `outputs/web_tools/student_loans_macro_matrix_v0.6.0.json`) and exports:
  `data/external_benchmarks/he_model_fit_summary_v0.6.0.csv`
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple
import xml.etree.ElementTree as ET
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from delta_engine.accounting import gilt_financing_discount_factors, green_book_stpr_discount_factors  # noqa: E402
from delta_engine.icr_core import simulate_icr_cohort  # noqa: E402
from delta_engine.schemas import load_config_bundle  # noqa: E402
from delta_engine.student_finance import (  # noqa: E402
    COMMUTER_TRANSPORT_ONLY_ANNUAL_GBP,
    LEO_2023_TO_2026_SCALAR,
    UNIFIED_14_SUBJECTS,
    _generate_unified_14_subject_cohort,
    _indicative_nominal_rpi_schedule,
    _plan2_tapered_nominal_interest,
)

RAW_DIR = ROOT / "data" / "external_benchmarks" / "raw"
OUT_CSV = ROOT / "data" / "external_benchmarks" / "he_model_fit_summary_v0.6.0.csv"
MACRO_JSON = ROOT / "outputs" / "web_tools" / "student_loans_macro_matrix_v0.6.0.json"

ENDPOINTS: Dict[str, Dict[str, str]] = {
    "dfe_forecasts_2025_26.zip": {
        "label": "DfE Student loan forecasts for England: 2025-26 (9 Jul 2026)",
        "url": "https://content.explore-education-statistics.service.gov.uk/api/releases/d2c1e9ca-c6db-47c4-920d-a76ae3acc2cd/files?fromPage=ReleaseDownloads",
    },
    "dfe_forecasts_earnings_2025_26.zip": {
        "label": "DfE Student loan forecasts - earnings: 2025-26 (27 Aug 2026)",
        "url": "https://content.explore-education-statistics.service.gov.uk/api/releases/8c10c707-944e-4f50-f2cb-08dec864e930/files?fromPage=ReleaseDownloads",
    },
    "slcsp012026.xlsx": {
        "label": "SLC Student loans in England: 2025 to 2026 (18 Jun / 2 Jul 2026)",
        "url": "https://assets.publishing.service.gov.uk/media/6a44d1241a04d4dae8b8155e/slcsp012026.xlsx",
    },
    "leo_2023_24.zip": {
        "label": "DfE Graduate labour market outcomes (LEO): 2023-24 (25 Jun 2026)",
        "url": "https://content.explore-education-statistics.service.gov.uk/api/releases/b018e5c2-81fd-4640-b3f8-cb63633cf3a0/files?fromPage=ReleaseDownloads",
    },
    "glms_2024.zip": {
        "label": "DfE Graduate labour market statistics (GLMS): 2024",
        "url": "https://content.explore-education-statistics.service.gov.uk/api/releases/947eb47c-7115-444a-be5a-6c689d183687/files?fromPage=ReleaseDownloads",
    },
    "ons_kab9_awe.csv": {
        "label": "ONS KAB9 Whole Economy AWE Total Pay",
        "url": "https://www.ons.gov.uk/generator?format=csv&uri=/employmentandlabourmarket/peopleinwork/earningsandworkinghours/timeseries/kab9/emp",
    },
    "ons_d7bt_cpi.csv": {
        "label": "ONS D7BT CPI All Items Index",
        "url": "https://www.ons.gov.uk/generator?format=csv&uri=/economy/inflationandpriceindices/timeseries/d7bt/mm23",
    },
}

SUBJECT_LEO_MAPPING: Dict[str, Dict[str, Any]] = {
    "1": {"mapping_type": "Direct (1:1)", "leo_subjects": ["Medicine and dentistry"], "leo_label": "Medicine and dentistry"},
    "2A": {"mapping_type": "Proxy (no course-length split)", "leo_subjects": ["Engineering"], "leo_label": "Engineering (combined 3-yr and 4-yr)"},
    "2B": {"mapping_type": "Proxy (no course-length split)", "leo_subjects": ["Engineering"], "leo_label": "Engineering (combined 3-yr and 4-yr)"},
    "3": {"mapping_type": "Direct (1:1)", "leo_subjects": ["Computing"], "leo_label": "Computing"},
    "4A": {
        "mapping_type": "Composite (weighted/range)",
        "leo_subjects": [
            "Biosciences", "Chemistry", "Geography, earth and environmental studies",
            "General, applied and forensic sciences", "Sport and exercise sciences",
            "Agriculture, food and related studies", "Veterinary sciences",
        ],
        "leo_label": "Biosciences, Chemistry, Geography, Gen. Sci., Sport, Agri., Vet. (weighted)",
    },
    "4B": {
        "mapping_type": "Proxy (no course-length split)",
        "leo_subjects": ["Physics and astronomy", "Mathematical sciences", "Chemistry"],
        "leo_label": "Physics, Mathematical sciences and Chemistry (no 4-yr split in LEO)",
    },
    "5": {"mapping_type": "Direct (1:1)", "leo_subjects": ["Economics"], "leo_label": "Economics"},
    "6": {"mapping_type": "Direct (1:1)", "leo_subjects": ["Business and management"], "leo_label": "Business and management"},
    "7": {"mapping_type": "Direct (1:1)", "leo_subjects": ["Law"], "leo_label": "Law"},
    "8": {
        "mapping_type": "Composite (weighted/range)",
        "leo_subjects": ["Psychology", "Sociology, social policy and anthropology", "Politics", "Education and teaching"],
        "leo_label": "Psychology, Sociology, Politics and Education (weighted)",
    },
    "9": {
        "mapping_type": "Composite (weighted/range)",
        "leo_subjects": [
            "History and archaeology", "English studies", "Languages and area studies",
            "Philosophy and religious studies", "Media, journalism and communications",
        ],
        "leo_label": "History, English, Languages, Philosophy and Media (weighted)",
    },
    "10": {
        "mapping_type": "Composite (weighted/range)",
        "leo_subjects": ["Creative arts and design", "Performing arts"],
        "leo_label": "Creative arts and design + Performing arts (weighted)",
    },
    "11": {"mapping_type": "Direct (1:1)", "leo_subjects": ["Nursing and midwifery"], "leo_label": "Nursing and midwifery"},
    "12": {
        "mapping_type": "Composite (weighted/range)",
        "leo_subjects": ["Allied health", "Medical sciences", "Pharmacology, toxicology and pharmacy", "Health and social care"],
        "leo_label": "Allied health, Medical sci., Pharmacy and Health/soc. care (weighted)",
    },
    "ALL": {"mapping_type": "Direct (1:1)", "leo_subjects": ["Total"], "leo_label": "Total (all first-degree subjects)"},
}

LEO_TOTAL_FILTER_COLS: Tuple[str, ...] = (
    "region_code_current", "nation_of_domicile", "ethnicity_major", "ethnicity_minor",
    "inst_type", "study_mode", "age_band", "POLAR4", "prior_attainment", "FSM",
    "IDACI", "region_name_origin", "residence",
)

EARNINGS_BANDS: Tuple[Tuple[str, float, float], ...] = (
    ("£0-£10,000", 0.0, 10_000.0),
    ("£10,000-£20,000", 10_000.0, 20_000.0),
    ("£20,000-£25,000", 20_000.0, 25_000.0),
    ("£25,000-£30,000", 25_000.0, 30_000.0),
    ("£30,000-£35,000", 30_000.0, 35_000.0),
    ("£35,000-£40,000", 35_000.0, 40_000.0),
    ("£40,000-£45,000", 40_000.0, 45_000.0),
    ("£45,000-£50,000", 45_000.0, 50_000.0),
    ("£50,000-£60,000", 50_000.0, 60_000.0),
    ("£60,000-£80,000", 60_000.0, 80_000.0),
    ("£80,000+", 80_000.0, 1e12),
)


def _curl_download(url: str, dest: Path, refresh: bool = False) -> Tuple[int, str]:
    if dest.exists() and dest.stat().st_size > 100 and not refresh:
        return 200, f"cached ({dest.stat().st_size:,} bytes)"
    dest.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        ["curl", "-sL", "-w", "%{http_code}", "-o", str(dest), url],
        capture_output=True, text=True, timeout=90, check=False,
    )
    code_str = proc.stdout.strip()
    http_code = int(code_str) if code_str.isdigit() else 0
    if http_code != 200:
        if dest.exists():
            dest.unlink()
        return http_code, f"HTTP {http_code} (not downloaded)"
    return http_code, f"downloaded ({dest.stat().st_size:,} bytes)"


def _to_float(val: Any) -> Optional[float]:
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _weighted_quantiles(values: np.ndarray, weights: np.ndarray, qs: Tuple[float, ...]) -> Tuple[float, ...]:
    order = np.argsort(values)
    v = values[order]
    cw = np.cumsum(weights[order])
    cw = cw / cw[-1]
    return tuple(float(np.interp(q, cw, v)) for q in qs)


def _parse_ons_monthly_factor(csv_path: Path) -> Dict[str, Any]:
    tax_2324 = {
        "2023 APR", "2023 MAY", "2023 JUN", "2023 JUL", "2023 AUG", "2023 SEP",
        "2023 OCT", "2023 NOV", "2023 DEC", "2024 JAN", "2024 FEB", "2024 MAR",
    }
    v2324, v2026 = [], []
    latest = ""
    with csv_path.open("r", encoding="utf-8-sig") as f:
        for row in csv.reader(f):
            if len(row) < 2:
                continue
            p, raw = row[0].strip(), row[1].strip()
            val = _to_float(raw)
            if val is None:
                continue
            if p in tax_2324:
                v2324.append(val)
            elif p.startswith("2026 ") and len(p) == 8:
                v2026.append(val)
                latest = p
    return {"factor": float(np.mean(v2026) / np.mean(v2324)), "latest": latest}


def _extract_leo_2023_24(zip_path: Path) -> Dict[str, Dict[int, Dict[str, float]]]:
    yag_map = {"1 YAG": 1, "3 YAG": 3, "5 YAG": 5, "10 YAG": 10}
    out: Dict[str, Dict[int, Dict[str, float]]] = {}
    with zipfile.ZipFile(zip_path) as zf:
        with zf.open("data/underlying_data.csv") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                if (
                    row["time_period"] == "202324"
                    and row["geographic_level"] == "National"
                    and row["provider_nation"] == "England"
                    and row["qualification_level"] == "First-degree"
                    and row["country_of_domicile_grouped"] == "UK"
                    and row["sex"] == "Total"
                    and row["YAG"] in yag_map
                    and all(row[c] == "Total" for c in LEO_TOTAL_FILTER_COLS)
                ):
                    med, lq, uq, n_inc = (
                        _to_float(row["earnings_median"]),
                        _to_float(row["earnings_LQ"]),
                        _to_float(row["earnings_UQ"]),
                        _to_float(row["earnings_include"]),
                    )
                    if None in (med, lq, uq, n_inc):
                        continue
                    out.setdefault(row["subject_name"], {})[yag_map[row["YAG"]]] = {
                        "p25": float(lq), "median": float(med), "p75": float(uq),
                        "iqr": float(uq) - float(lq), "n_earnings": float(n_inc),
                        "sust_emp_pct": _to_float(row["sust_emp_fs_or_both"]) or float("nan"),
                    }
    return out


def _agg_leo(leo: Dict[str, Dict[int, Dict[str, float]]], names: List[str], yag: int) -> Dict[str, float]:
    rows = [leo[s][yag] for s in names if s in leo and yag in leo[s]]
    w = np.array([r["n_earnings"] for r in rows], dtype=np.float64)
    wn = w / np.sum(w)
    p25 = float(np.sum(wn * np.array([r["p25"] for r in rows])))
    med = float(np.sum(wn * np.array([r["median"] for r in rows])))
    p75 = float(np.sum(wn * np.array([r["p75"] for r in rows])))
    emp = float(np.sum(wn * np.array([r["sust_emp_pct"] for r in rows])))
    return {"p25": p25, "median": med, "p75": p75, "iqr": p75 - p25, "n_earnings": float(np.sum(w)), "sust_emp_pct": emp}


def _extract_glms_2024(zip_path: Path) -> Dict[str, float]:
    out: Dict[str, float] = {}
    with zipfile.ZipFile(zip_path) as zf:
        with zf.open("data/yearly_salaries_by_sex3_200724.csv") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                if row["time_period"] == "2024" and row["country_name"] == "England" and row["graduate_type"] == "Graduate" and row["sex"] == "Total":
                    out[row["age_band"]] = float(row["median"])
    return out


def _extract_dfe_forecasts_jul2026(zip_path: Path) -> Dict[str, Any]:
    res: Dict[str, Any] = {"headline": {}, "table9_total": {}, "table9_ftug": {}, "sensitivities": {}}
    with zipfile.ZipFile(zip_path) as zf:
        with zf.open("data/key_statistics_ay.csv") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                if row["plan_type"] == "Plan 5" and row["loan_type"] == "Higher education full time":
                    res["headline"]["plan5_mean_borrowing_gbp"] = float(row["average_total_outlay_per_borrower_per_start_year"])
                    res["headline"]["plan5_full_repay_pct"] = float(row["proportion_expected_to_fully_repay"])
                if row["plan_type"] == "Plan 5" and row["median_repayment_term"] not in ("", "z"):
                    res["headline"]["plan5_median_term_yrs"] = float(row["median_repayment_term"])
        with zf.open("data/long_4b.csv") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                if row["time_period"] == "202526" and row["loan_type"] == "Higher education full time":
                    if row["plan_type"] == "Plan 5":
                        res["headline"]["plan5_rab_pct"] = float(row["rab_charge"])
                    elif row["plan_type"] == "Plan 2":
                        res["headline"]["plan2_rab_pct"] = float(row["rab_charge"])
        with zf.open("data/long_4c.csv") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                if row["time_period"] == "202526" and row["loan_type"] == "Higher education full time":
                    if row["plan_type"] == "Plan 5":
                        res["headline"]["plan5_ons_transfer_pct"] = float(row["transfer_proportion"])
                    elif row["plan_type"] == "Plan 2":
                        res["headline"]["plan2_ons_transfer_pct"] = float(row["transfer_proportion"])
        with zf.open("data/long_5.csv") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                if row["loan_type"] == "Higher education full time" and row["plan_type"] == "Plan 2" and row["time_period"] == "202223":
                    res["headline"]["plan2_full_repay_202223_pct"] = float(row["proportion_expected_to_fully_repay"])
        with zf.open("data/long_7a.csv") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                if row["plan_type"] == "Plan 5" and row["loan_type"] == "Higher education full time" and row["stock_rab"] == "RAB":
                    res["sensitivities"]["plan5_rpi_plus1pp"] = float(row["rpi_and_rpix_+1pp"])
                    res["sensitivities"]["plan5_rpi_minus1pp"] = float(row["rpi_and_rpix_-1pp"])
        with zf.open("data/long_7b.csv") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                if row["plan_type"] == "Plan 5" and row["loan_type"] == "Higher education full time" and row["stock_rab"] == "RAB":
                    res["sensitivities"]["plan5_thresh_plus1000"] = float(row["repayment_threshold_+£1000"])
                    res["sensitivities"]["plan5_thresh_minus1000"] = float(row["repayment_threshold_-£1000"])
        with zf.open("data/long_9.csv") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                if row["sex"] == "Total" and row["age_at_srdd"] == "Total" and row["study_type"] in ("Total", "Higher education full time"):
                    target = res["table9_total"] if row["study_type"] == "Total" else res["table9_ftug"]
                    target[row["lifetime_earning_decile"]] = {
                        "srdd_nom_gbp": float(row["average_loan_balance_at_srdd_nominal"]),
                        "srdd_real_gbp": float(row["average_loan_balance_at_srdd_real_terms"]),
                        "repaid_real_gbp": float(row["average_lifetime_repayments_real_terms"]),
                        "pct_outlay_repaid": float(row["proportion_of_outlay_repaid_real_terms"]),
                        "median_term_yrs": float(row["median_length_of_repayment"]),
                    }
    return res


def _extract_dfe_earnings_aug2026(zip_path: Path) -> Dict[str, Dict[str, float]]:
    """Extract DfE August 2026 proportion forecast to fully repay by Year-5 earnings band."""
    out: Dict[str, Dict[str, float]] = {"Plan 5": {}, "Plan 2": {}}
    with zipfile.ZipFile(zip_path) as zf:
        with zf.open("data/20260804_perc_repaying_newbands.csv") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                if row["years_post_srdd"] == "5 years" and row["plan_type"] in out:
                    out[row["plan_type"]][row["earn_band"]] = float(row["perc_repaying"])
    return out


def _read_xlsx_sheet(zf: zipfile.ZipFile, target: str, ss: List[str]) -> List[Tuple[int, Dict[str, str]]]:
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    root = ET.fromstring(zf.read(target))
    rows = []
    for row in root.findall(".//m:sheetData/m:row", ns):
        rvals: Dict[str, str] = {}
        for c in row.findall("m:c", ns):
            ref = c.attrib.get("r", "")
            col = re.sub(r"[0-9]+", "", ref)
            t = c.attrib.get("t")
            v = c.find("m:v", ns)
            if v is None or v.text is None:
                continue
            rvals[col] = ss[int(v.text)] if t == "s" else v.text
        if rvals:
            rows.append((int(row.attrib.get("r", 0)), rvals))
    return rows


def _extract_slc_plan2_outturns(xlsx_path: Path) -> Dict[int, Dict[str, Any]]:
    """Extract SLC Plan 2 repayment-cohort outturns (2017-2025 SRDD cohorts, complete years to 2024-25)."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    fy_cols = [
        ("N", "2016-17"), ("O", "2017-18"), ("P", "2018-19"), ("Q", "2019-20"),
        ("R", "2020-21"), ("S", "2021-22"), ("T", "2022-23"), ("U", "2023-24"),
        ("V", "2024-25"), ("W", "2025-26"),
    ]
    with zipfile.ZipFile(xlsx_path) as zf:
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rid_map = {el.attrib["Id"]: el.attrib["Target"] for el in rels}
        ss = [
            "".join(t.text or "" for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t"))
            for si in ET.fromstring(zf.read("xl/sharedStrings.xml")).findall("m:si", ns)
        ]
        smap = {
            sh.attrib["name"]: "xl/" + rid_map[sh.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]].lstrip("/")
            for sh in wb.findall(".//m:sheet", ns)
        }

        def parse_block(sheet_name: str, row_lo: int, row_hi: int) -> Dict[int, Dict[str, float]]:
            out: Dict[int, Dict[str, float]] = {}
            for rnum, rv in _read_xlsx_sheet(zf, smap[sheet_name], ss):
                if not (row_lo <= rnum <= row_hi):
                    continue
                lbl = rv.get("B", "").strip() or rv.get("C", "").strip()
                if lbl.isdigit() and 2016 <= int(lbl) <= 2026:
                    yr = int(lbl)
                    vals = {}
                    for col, fy in fy_cols:
                        fv = _to_float(rv.get(col))
                        if fv is not None:
                            vals[fy] = fv
                    out[yr] = vals
            return out

        t5_borrowers_k = parse_block("Table 5A (i)(ii)(iii)", 11, 32)
        t5_balance_m = parse_block("Table 5A (i)(ii)(iii)", 40, 61)
        t5_avg_bal = parse_block("Table 5A (i)(ii)(iii)", 69, 90)

        t4a_payers_k = parse_block("Table 4A (i)(ii)(iii)", 14, 35)
        t4a_repaid_m = parse_block("Table 4A (i)(ii)(iii)", 46, 67)
        t4a_avg_repaid = parse_block("Table 4A (i)(ii)(iii)", 78, 99)

        # Direct scheduled (Table 4C ii) & voluntary (Table 4E ii) repayments (£m)
        t4c_repaid_m = parse_block("Table 4C (i)(ii)(iii)", 40, 70)
        t4e_repaid_m = parse_block("Table 4E (i)(ii)(iii)", 40, 70)

    fy_order = [fy for _, fy in fy_cols]
    cohorts: Dict[int, Dict[str, Any]] = {}
    for cohort_yr in range(2017, 2026):
        entry_fy = f"{cohort_yr - 1}-{str(cohort_yr)[2:]}"
        start_k = t5_borrowers_k.get(cohort_yr, {}).get(entry_fy)
        start_bal_m = t5_balance_m.get(cohort_yr, {}).get(entry_fy)
        start_avg = t5_avg_bal.get(cohort_yr, {}).get(entry_fy)
        if not start_k or not start_bal_m:
            continue
        # Complete HMRC tax years from cohort_yr (Yr 1) through 2024-25 (exclude provisional 2025-26)
        complete_fys = [fy for fy in fy_order if fy >= f"{cohort_yr}-{str(cohort_yr + 1)[2:]}" and fy <= "2024-25"]
        hmrc_by_yr: List[Dict[str, float]] = []
        cum_hmrc_m = 0.0
        cum_all_m = 0.0
        for idx, fy in enumerate(complete_fys, 1):
            p_k = t4a_payers_k.get(cohort_yr, {}).get(fy, 0.0)
            rep_m = t4a_repaid_m.get(cohort_yr, {}).get(fy, 0.0)
            c_m = t4c_repaid_m.get(cohort_yr, {}).get(fy, 0.0)
            e_m = t4e_repaid_m.get(cohort_yr, {}).get(fy, 0.0)
            avg_rep = t4a_avg_repaid.get(cohort_yr, {}).get(fy, 0.0)
            cum_hmrc_m += rep_m
            cum_all_m += rep_m + c_m + e_m
            hmrc_by_yr.append({
                "repay_year": idx,
                "fy": fy,
                "hmrc_payers_pct": 100.0 * p_k / start_k,
                "hmrc_repaid_m": rep_m,
                "avg_hmrc_repaid_gbp": avg_rep,
                "cum_hmrc_pct_of_start_bal": 100.0 * cum_hmrc_m / start_bal_m,
                "cum_total_cash_pct_of_start_bal": 100.0 * cum_all_m / start_bal_m,
            })
        cohorts[cohort_yr] = {
            "cohort_yr": cohort_yr,
            "entry_fy": entry_fy,
            "start_borrowers_k": start_k,
            "start_balance_m": start_bal_m,
            "start_avg_balance_gbp": start_avg or (start_bal_m * 1000.0 / start_k),
            "n_complete_years": len(complete_fys),
            "annual": hmrc_by_yr,
        }
    return cohorts


def _run_model_v060_plan5_and_plan2() -> Dict[str, Any]:
    """Re-run Model v0.6.0 exact 75,000-borrower Plan 5 and Plan 2 cohorts in read-only mode."""
    cfg = load_config_bundle(ROOT / "config")
    sf_base = cfg.baselines["student_finance_baseline"]
    sf_levers = cfg.scenarios["student_finance_levers"]
    sim_ctrl = cfg.scenarios["simulation_controls"]
    real_awe = float(cfg.baselines["macro_and_rates"]["real_awe_growth"]["value"])
    working_years = int(sf_base["cohort_simulation_years"]["value"])  # 43

    rng = np.random.default_rng(int(sim_ctrl["rng_seed"]) + 302)
    rng_rail2 = np.random.default_rng(int(sim_ctrl["rng_seed"]) + 399)
    cohort = _generate_unified_14_subject_cohort(
        total_n=int(sim_ctrl.get("n_total_graduates", 75_000)),
        horizon_years=58,
        real_awe_growth=real_awe,
        earnings_shift_pct=float(sf_levers["student_earnings_shift_pct"]),
        spa_cap_age=int(sf_levers.get("spa_at_entry_cap_age", 68)),
        plan5_target_mean_principal=float(sf_base["dfe_plan5_expected_borrowing_gbp"]["value"]),
        plan2_target_mean_principal=float(sf_base["dfe_plan2_expected_borrowing_gbp"]["value"]),
        statutory_2026_fee=float(sf_base["statutory_tuition_fee_2026_27_gbp"]["value"]),
        rng=rng,
        commuter_transport_only_gbp=float(
            sf_levers.get("commuter_transport_only_annual_gbp", COMMUTER_TRANSPORT_ONLY_ANNUAL_GBP)
        ),
        rail2_annual_cap_gbp=float(sf_levers.get("rail2_essentials_loan_annual_cap_gbp", 1_000.0)),
        rail2_takeup_share=float(sf_levers.get("rail2_essentials_loan_takeup_share", 0.60)),
        rail2_sensitivity_cap_gbp=float(sf_levers.get("rail2_sensitivity_cap_gbp", 750.0)),
        rng_rail2=rng_rail2,
    )

    rpi_to_2030 = float(sf_base["indicative_nominal_rpi_to_feb_2030"]["value"])
    rpi_from_2030 = float(sf_base["indicative_nominal_rpi_from_feb_2030"]["value"])
    pes_nom = float(cfg.valuation_rates.pes_frem_nominal_rate)
    rpi_nom_43, price_idx_43 = _indicative_nominal_rpi_schedule(
        working_years, rpi_to_feb_2030=rpi_to_2030, rpi_from_feb_2030=rpi_from_2030, switch_after_year=4
    )
    earn_real_43 = cohort["earnings"][:, :working_years]
    earn_nom_43 = earn_real_43 * price_idx_43.reshape(1, -1)
    years_43 = np.arange(1, working_years + 1, dtype=np.float64)
    disc_pes_43 = (1.0 + pes_nom) ** (-years_43)
    disc_stpr_43 = green_book_stpr_discount_factors(working_years, cfg.valuation_rates) / price_idx_43
    disc_gilt_43 = gilt_financing_discount_factors(working_years, cfg.valuation_rates) / price_idx_43

    # Plan 5 simulation
    p5_int = rpi_nom_43 + float(sf_base["plan5_real_interest_rate"]["value"])
    p5_res = simulate_icr_cohort(
        principals_gbp=np.maximum(5_000.0, cohort["plan5_principals"]),
        earnings_matrix_gbp=earn_nom_43,
        thresholds_by_year_gbp=float(sf_base["plan5_threshold_2026_gbp"]["value"]) * price_idx_43,
        icr_marginal_rate=float(sf_base["icr_marginal_rate"]["value"]),
        contractual_real_interest=p5_int,
        discount_factors_by_basis={
            "pes_frem_budgeting": disc_pes_43,
            "ons_contractual_d99": np.cumprod(1.0 / (1.0 + p5_int)),
            "social_cba_stpr_memo": disc_stpr_43,
            "gilt_financing": disc_gilt_43,
            "real_2026_undiscounted": 1.0 / price_idx_43,
        },
        writeoff_after_year=int(sf_base["plan5_writeoff_years"]["value"]),
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 311),
        death_year_by_borrower=cohort["death_years"],
    )

    # Plan 2 simulation (tracking individual annual PAYE cash flows for Years 1-8 backtest)
    p2_freeze = int(sf_base["plan2_nominal_freeze_years"]["value"])
    p2_idx = np.ones(working_years, dtype=np.float64)
    for t in range(p2_freeze, working_years):
        p2_idx[t] = p2_idx[t - 1] * (1.0 + rpi_nom_43[t])
    p2_lower = float(sf_base["plan2_threshold_2026_gbp"]["value"]) * p2_idx
    p2_upper = float(sf_base["plan2_upper_interest_threshold_gbp"]["value"]) * p2_idx
    p2_int = _plan2_tapered_nominal_interest(
        earnings_nom=earn_nom_43,
        lower_thresholds_nom=p2_lower,
        upper_thresholds_nom=p2_upper,
        indicative_rpi_nom=rpi_nom_43,
        spread_min=float(sf_base["plan2_real_interest_min"]["value"]),
        spread_max=float(sf_base["plan2_real_interest_max"]["value"]),
        nominal_cap=float(sf_base["plan2_nominal_interest_cap"]["value"]),
    )
    p2_principals = np.maximum(5_000.0, cohort["plan2_principals"])
    p2_res = simulate_icr_cohort(
        principals_gbp=p2_principals,
        earnings_matrix_gbp=earn_nom_43,
        thresholds_by_year_gbp=p2_lower,
        icr_marginal_rate=float(sf_base["icr_marginal_rate"]["value"]),
        contractual_real_interest=p2_int,
        discount_factors_by_basis={
            "pes_frem_budgeting": disc_pes_43,
            "ons_contractual_d99": np.cumprod(1.0 / (1.0 + p2_int), axis=1),
            "social_cba_stpr_memo": disc_stpr_43,
            "gilt_financing": disc_gilt_43,
            "real_2026_undiscounted": 1.0 / price_idx_43,
        },
        writeoff_after_year=int(sf_base["plan2_writeoff_years"]["value"]),
        rng=np.random.default_rng(int(sim_ctrl["rng_seed"]) + 314),
        death_year_by_borrower=cohort["death_years"],
    )

    # Extract Plan 2 Years 1-8 weighted annual PAYE participation and cumulative % of starting balance
    icr_rate = float(sf_base["icr_marginal_rate"]["value"])
    weights = cohort["weights"]
    bal = p2_principals.copy()
    alive = np.ones(len(bal), dtype=bool)
    tot_start_bal = float(np.sum(weights * p2_principals))
    p2_early_years: Dict[int, Dict[str, float]] = {}
    cum_paid_w = 0.0
    for t in range(8):
        yr = t + 1
        active = alive & (bal > 1e-6)
        bal = np.where(active, bal * (1.0 + p2_int[:, t]), bal)
        sched = icr_rate * np.maximum(0.0, earn_nom_43[:, t] - p2_lower[t])
        paid = np.where(active, np.minimum(bal, sched), 0.0)
        bal = np.maximum(0.0, bal - paid)
        dying = alive & (cohort["death_years"] == yr)
        bal = np.where(dying, 0.0, bal)
        alive = alive & (~dying)

        paying_mask = paid > 1e-6
        payers_pct = 100.0 * float(np.sum(weights[paying_mask]))
        paid_w = float(np.sum(weights * paid))
        cum_paid_w += paid_w
        avg_paid_among_payers = paid_w / max(1e-12, float(np.sum(weights[paying_mask])))
        p2_early_years[yr] = {
            "payers_pct": payers_pct,
            "avg_repaid_gbp": avg_paid_among_payers,
            "cum_pct_of_start_bal": 100.0 * cum_paid_w / tot_start_bal,
        }

    return {
        "cohort": cohort,
        "earn_real_43": earn_real_43,
        "real_awe": real_awe,
        "p5_res": p5_res,
        "p2_res": p2_res,
        "p2_early_years": p2_early_years,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run full HE model fit & backtest verification against 2026 DfE/SLC data.")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw benchmark files even if cached.")
    args = parser.parse_args()

    dl_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    print(f"=== Download Status ({dl_date}) ===")
    for fname, meta in ENDPOINTS.items():
        code, note = _curl_download(meta["url"], RAW_DIR / fname, refresh=args.refresh)
        print(f"  [{code}] {fname:36s} | {note}")

    awe_factor = _parse_ons_monthly_factor(RAW_DIR / "ons_kab9_awe.csv")["factor"]
    cpi_factor = _parse_ons_monthly_factor(RAW_DIR / "ons_d7bt_cpi.csv")["factor"]

    leo = _extract_leo_2023_24(RAW_DIR / "leo_2023_24.zip")
    glms = _extract_glms_2024(RAW_DIR / "glms_2024.zip")
    dfe_jul = _extract_dfe_forecasts_jul2026(RAW_DIR / "dfe_forecasts_2025_26.zip")
    dfe_aug = _extract_dfe_earnings_aug2026(RAW_DIR / "dfe_forecasts_earnings_2025_26.zip")
    slc_p2 = _extract_slc_plan2_outturns(RAW_DIR / "slcsp012026.xlsx")
    macro = json.loads(MACRO_JSON.read_text(encoding="utf-8"))["scenarios"]

    sim = _run_model_v060_plan5_and_plan2()
    cohort = sim["cohort"]
    earn_real_43 = sim["earn_real_43"]
    weights = cohort["weights"]
    subj_idx = cohort["subject_idx"]
    srdd_ages = cohort["srdd_ages"]
    real_awe = sim["real_awe"]
    p5_res = sim["p5_res"]
    p2_res = sim["p2_res"]

    rows: List[Dict[str, Any]] = []

    # ------------------------------------------------------------------
    # CHECK A: LEO 2023-24 BY-SUBJECT FIT (YRS 1, 5, 10) + GLMS 2024
    # ------------------------------------------------------------------
    subj_list: List[Tuple[str, str, Optional[int]]] = [
        (str(s["code"]), str(s["subject_group"]), i) for i, s in enumerate(UNIFIED_14_SUBJECTS)
    ] + [("ALL", "All-Graduate Aggregate", None)]

    for code, name, s_i in subj_list:
        mask = np.ones(len(weights), dtype=bool) if s_i is None else (subj_idx == s_i)
        w_s = weights[mask]
        m_info = SUBJECT_LEO_MAPPING[code]
        for yag in (1, 5, 10):
            e_y = earn_real_43[mask, yag - 1]
            pos = e_y > 0.0
            _, all_med, _ = _weighted_quantiles(e_y, w_s, (0.25, 0.50, 0.75))
            p25, pos_med, p75 = _weighted_quantiles(e_y[pos], w_s[pos], (0.25, 0.50, 0.75))
            lv = _agg_leo(leo, m_info["leo_subjects"], yag)
            rows.append({
                "check_group": "A_leo_earnings",
                "sub_group": f"{code} | {name}",
                "slice_label": f"{yag} YAG",
                "mapping_or_basis": f"{m_info['mapping_type']} -> {m_info['leo_label']}",
                "model_value": round(pos_med),
                "model_secondary": round(all_med),
                "external_value": round(lv["median"]),
                "external_secondary": round(lv["median"] * awe_factor),
                "gap_or_diff": round(100.0 * (pos_med - lv["median"]) / lv["median"], 1),
                "unit": "GBP_median_vs_raw_pct",
                "notes": f"Model IQR £{round(p75-p25):,} vs LEO raw IQR £{round(lv['iqr']):,}; AWE26 factor {awe_factor:.4f}; CPI26 {cpi_factor:.4f}",
            })

    # GLMS 2024 age bands
    ages = srdd_ages.reshape(-1, 1) + np.arange(43).reshape(1, -1)
    alive = np.arange(1, 44).reshape(1, -1) <= cohort["death_years"].reshape(-1, 1)
    ww = np.broadcast_to(weights.reshape(-1, 1), earn_real_43.shape)
    earn_det = earn_real_43 * np.exp(-real_awe * np.arange(43, dtype=np.float64)).reshape(1, -1)
    base_pos_2130 = _weighted_quantiles(earn_real_43[alive & (ages >= 21) & (ages <= 30) & (earn_real_43 > 0)], ww[alive & (ages >= 21) & (ages <= 30) & (earn_real_43 > 0)], (0.5,))[0]
    base_det_2130 = _weighted_quantiles(earn_det[alive & (ages >= 21) & (ages <= 30) & (earn_real_43 > 0)], ww[alive & (ages >= 21) & (ages <= 30) & (earn_real_43 > 0)], (0.5,))[0]
    for band, lo, hi in (("21-30", 21, 30), ("31-40", 31, 40), ("41-50", 41, 50), ("51-60", 51, 60), ("16-64", 16, 64)):
        m_pos = alive & (ages >= lo) & (ages <= hi) & (earn_real_43 > 0)
        p_med = _weighted_quantiles(earn_real_43[m_pos], ww[m_pos], (0.5,))[0]
        d_med = _weighted_quantiles(earn_det[m_pos], ww[m_pos], (0.5,))[0]
        g_val = glms.get(band)
        rows.append({
            "check_group": "A_glms_lifecycle",
            "sub_group": "All-Graduate Aggregate",
            "slice_label": band,
            "mapping_or_basis": "Longitudinal vs De-trended Pos Median",
            "model_value": round(p_med / base_pos_2130, 2),
            "model_secondary": round(d_med / base_det_2130, 2),
            "external_value": round(g_val / glms["21-30"], 2) if g_val else "",
            "external_secondary": round(g_val) if g_val else "",
            "gap_or_diff": round((d_med / base_det_2130) - (g_val / glms["21-30"]), 2) if g_val else "",
            "unit": "ratio_to_21_30",
            "notes": f"Model Longit £{round(p_med):,}; De-trended £{round(d_med):,}",
        })

    # ------------------------------------------------------------------
    # CHECK B: DFE JULY 2026 HEADLINE + 10-DECILE FORECAST BENCHMARK
    # ------------------------------------------------------------------
    m_p5 = macro["plan5_rpi|flat_9|40|rpi|plan5_private|1000"]
    m_p2 = macro["live_plan2"]
    hl = dfe_jul["headline"]
    for label, mv, ev, unit, note in [
        ("Plan 5 Mean Borrowing", m_p5["mean_debt_gbp"], hl["plan5_mean_borrowing_gbp"], "GBP", "DfE Key Statistics AY 2025-26 FT UG"),
        ("Plan 5 DfE FReM RAB", m_p5["dfe_frem_rab_pct"], hl["plan5_rab_pct"], "pct", "DfE Table 4b FY 2025-26 FT UG"),
        ("Plan 5 ONS Transfer Share", m_p5["ons_d99_pct"], hl["plan5_ons_transfer_pct"], "pct", "DfE Table 4c FY 2025-26 FT UG (34% vs Model 30.30%)"),
        ("Plan 5 Full Repayment Share", m_p5["full_repay_pct"], hl["plan5_full_repay_pct"], "pct", "DfE Table 5 AY 2025-26 FT UG"),
        ("Plan 2 Mean Borrowing", m_p2["mean_debt_gbp"], 52000.0, "GBP", "Model anchor vs SLC 2025 cohort £53,000"),
        ("Plan 2 DfE FReM RAB", m_p2["dfe_frem_rab_pct"], hl["plan2_rab_pct"], "pct", "DfE Table 4b FY 2025-26 FT UG"),
        ("Plan 2 ONS Transfer Share", m_p2["ons_d99_pct"], hl["plan2_ons_transfer_pct"], "pct", "DfE Table 4c FY 2025-26 FT UG (56% vs Model 52.80%)"),
        ("Plan 2 Full Repayment Share", m_p2["full_repay_pct"], hl["plan2_full_repay_202223_pct"], "pct", "DfE Table 5 AY 2022-23 FT UG (32% pre-freeze vs Model 19.3% on £52k 2026-30 freeze)"),
    ]:
        rows.append({
            "check_group": "B_dfe_jul2026_headline",
            "sub_group": label,
            "slice_label": "Headline",
            "mapping_or_basis": "Model-to-Model Benchmark",
            "model_value": round(mv, 2),
            "model_secondary": "",
            "external_value": round(ev, 2),
            "external_secondary": "",
            "gap_or_diff": round(mv - ev, 2),
            "unit": unit,
            "notes": note,
        })

    # 10-decile Table 9 comparison (Model Plan 5 real 2026 repaid £ and % of starting principal vs DfE Table 9 Total & FT UG)
    life_earn = np.sum(earn_real_43, axis=1)
    order = np.argsort(life_earn)
    cum_w = np.cumsum(weights[order])
    dec_bins = np.clip(np.floor(cum_w * 10.0).astype(int) + 1, 1, 10)
    p5_p = p5_res.borrower_principals_gbp
    p5_real_rep = p5_res.borrower_pv_by_basis_gbp["real_2026_undiscounted"]

    decile_pct_gaps: List[Tuple[int, float, float, float, float, float]] = []
    print("\n=== CHECK B: PLAN 5 10-DECILE BENCHMARK vs DfE JULY 2026 TABLE 9 ===")
    print("Dec | Model Real £ (% prin) | DfE Total £ (% outlay) | DfE FT UG £ (% outlay) | Gap vs DfE Total (pp)")
    for d in range(1, 11):
        idx_d = order[dec_bins == d]
        w_d = weights[idx_d] / np.sum(weights[idx_d])
        m_prin = float(np.sum(w_d * p5_p[idx_d]))
        m_rep = float(np.sum(w_d * p5_real_rep[idx_d]))
        m_pct = 100.0 * m_rep / m_prin
        d_tot = dfe_jul["table9_total"][str(d)]
        d_ft = dfe_jul["table9_ftug"][str(d)]
        gap_pp = m_pct - d_tot["pct_outlay_repaid"]
        decile_pct_gaps.append((d, m_rep, m_pct, d_tot["repaid_real_gbp"], d_tot["pct_outlay_repaid"], gap_pp))
        print(
            f"D{d:2d} | £{m_rep:6,.0f} ({m_pct:5.1f}%)     | £{d_tot['repaid_real_gbp']:6,.0f} ({d_tot['pct_outlay_repaid']:5.1f}%)      | "
            f"£{d_ft['repaid_real_gbp']:6,.0f} ({d_ft['pct_outlay_repaid']:5.1f}%)       | {gap_pp:+5.1f} pp"
        )
        rows.append({
            "check_group": "B_dfe_table9_deciles",
            "sub_group": "Plan 5 Lifetime Earnings Decile",
            "slice_label": f"Decile {d}",
            "mapping_or_basis": "Model Real 2026 £ (% prin) vs DfE Table 9 FY25-26 Real £ (% outlay)",
            "model_value": round(m_pct, 1),
            "model_secondary": round(m_rep),
            "external_value": round(d_tot["pct_outlay_repaid"], 1),
            "external_secondary": round(d_tot["repaid_real_gbp"]),
            "gap_or_diff": round(gap_pp, 1),
            "unit": "pct_of_outlay_repaid",
            "notes": f"DfE FT UG £{round(d_ft['repaid_real_gbp']):,} ({d_ft['pct_outlay_repaid']:.0f}%); Model decile mean prin £{round(m_prin):,}",
        })

    # ------------------------------------------------------------------
    # CHECK C: DFE AUGUST 2026 CONDITIONAL FULL-REPAYMENT BY YR-5 EARNINGS BAND
    # ------------------------------------------------------------------
    subpop_22_25 = (srdd_ages >= 22) & (srdd_ages <= 25)
    e_y5 = earn_real_43[:, 4]
    p5_full = 1.0 - p5_res.borrower_writeoff_flag
    p2_full = 1.0 - p2_res.borrower_writeoff_flag

    print("\n=== CHECK C: % FORECAST TO FULLY REPAY BY YEAR-5 EARNINGS BAND (vs DfE AUG 2026) ===")
    print("Band             | Plan 5: Model(22-25) / All vs DfE | Plan 2: Model(22-25) / All vs DfE")
    for b_lbl, lo, hi in EARNINGS_BANDS:
        in_band = (e_y5 >= lo) & (e_y5 < hi)
        in_sub = in_band & subpop_22_25
        m5_sub = 100.0 * float(np.sum(weights[in_sub] * p5_full[in_sub]) / np.sum(weights[in_sub]))
        m5_all = 100.0 * float(np.sum(weights[in_band] * p5_full[in_band]) / np.sum(weights[in_band]))
        m2_sub = 100.0 * float(np.sum(weights[in_sub] * p2_full[in_sub]) / np.sum(weights[in_sub]))
        m2_all = 100.0 * float(np.sum(weights[in_band] * p2_full[in_band]) / np.sum(weights[in_band]))
        d5 = dfe_aug["Plan 5"][b_lbl]
        d2 = dfe_aug["Plan 2"][b_lbl]
        print(f"{b_lbl:16s} | {m5_sub:5.1f}% / {m5_all:5.1f}% vs {d5:4.0f}% ({m5_sub-d5:+5.1f}pp) | {m2_sub:5.1f}% / {m2_all:5.1f}% vs {d2:4.0f}% ({m2_sub-d2:+5.1f}pp)")
        for plan_lbl, msub, mall, dval in (("Plan 5", m5_sub, m5_all, d5), ("Plan 2", m2_sub, m2_all, d2)):
            rows.append({
                "check_group": "C_dfe_aug2026_yr5_bands",
                "sub_group": plan_lbl,
                "slice_label": b_lbl,
                "mapping_or_basis": "SRDD Age 22-25 Subpop vs DfE Aug 2026",
                "model_value": round(msub, 1),
                "model_secondary": round(mall, 1),
                "external_value": round(dval, 1),
                "external_secondary": "",
                "gap_or_diff": round(msub - dval, 1),
                "unit": "pct_full_repay",
                "notes": "Model secondary = full simulated cohort (all SRDD ages)",
            })

    # ------------------------------------------------------------------
    # CHECK D: SLC JUNE 2026 PLAN 2 EARLY-CAREER OUTTURN BACKTEST
    # ------------------------------------------------------------------
    print("\n=== CHECK D: PLAN 2 EARLY-CAREER OUTTURN BACKTEST (Model v0.6.0 vs SLC JUNE 2026) ===")
    print("Cohort | Start Bal | Complete Yrs | SLC Yr1/Final HMRC Payers % | SLC Cum HMRC % (Total Cash %) | Model Same-Horizon Payers % | Model Cum %")
    p2_early = sim["p2_early_years"]
    for cyr in range(2017, 2025):
        c = slc_p2[cyr]
        ny = c["n_complete_years"]
        y1 = c["annual"][0]
        yf = c["annual"][-1]
        m_y1 = p2_early[1]
        m_yf = p2_early[ny]
        print(
            f"{cyr:4d}   | £{c['start_avg_balance_gbp']:6,.0f}   | {ny:2d} yrs       | "
            f"{y1['hmrc_payers_pct']:4.1f}% -> {yf['hmrc_payers_pct']:4.1f}%           | "
            f"{yf['cum_hmrc_pct_of_start_bal']:5.1f}% ({yf['cum_total_cash_pct_of_start_bal']:5.1f}%)            | "
            f"{m_y1['payers_pct']:4.1f}% -> {m_yf['payers_pct']:4.1f}%             | {m_yf['cum_pct_of_start_bal']:5.1f}%"
        )
        rows.append({
            "check_group": "D_slc_jun2026_plan2_outturn",
            "sub_group": f"Plan 2 SRDD {cyr} Cohort",
            "slice_label": f"Years 1-{ny} (to FY 2024-25)",
            "mapping_or_basis": "Administrative Outturn Backtest (HMRC PAYE)",
            "model_value": round(m_yf["cum_pct_of_start_bal"], 1),
            "model_secondary": round(m_yf["payers_pct"], 1),
            "external_value": round(yf["cum_hmrc_pct_of_start_bal"], 1),
            "external_secondary": round(yf["hmrc_payers_pct"], 1),
            "gap_or_diff": round(m_yf["cum_pct_of_start_bal"] - yf["cum_hmrc_pct_of_start_bal"], 1),
            "unit": "cum_pct_of_start_bal",
            "notes": f"SLC start avg £{round(c['start_avg_balance_gbp']):,} ({c['start_borrowers_k']:.1f}k borrowers); SLC incl. direct/voluntary = {yf['cum_total_cash_pct_of_start_bal']:.1f}%; Yr1 HMRC payers SLC {y1['hmrc_payers_pct']:.1f}% vs Model {m_y1['payers_pct']:.1f}%",
        })

    # Also log 2017 cohort year-by-year trajectory (Years 1-8)
    c2017 = slc_p2[2017]
    print("\n--- Plan 2 Year-by-Year Trajectory: SLC 2017 SRDD Cohort (£32,330 start) vs Model v0.6.0 (£52,000 start) ---")
    for row_yr in c2017["annual"]:
        yr = int(row_yr["repay_year"])
        m_yr = p2_early[yr]
        print(
            f"  Yr {yr} ({row_yr['fy']}): SLC Payers {row_yr['hmrc_payers_pct']:4.1f}% vs Model {m_yr['payers_pct']:4.1f}% | "
            f"Avg Paid SLC £{row_yr['avg_hmrc_repaid_gbp']:4,.0f} vs Model £{m_yr['avg_repaid_gbp']:4,.0f} | "
            f"Cum % Start Bal SLC HMRC {row_yr['cum_hmrc_pct_of_start_bal']:4.1f}% (All {row_yr['cum_total_cash_pct_of_start_bal']:4.1f}%) vs Model {m_yr['cum_pct_of_start_bal']:4.1f}%"
        )

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nWrote {len(rows)} rows to {OUT_CSV.relative_to(ROOT)} ({OUT_CSV.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
