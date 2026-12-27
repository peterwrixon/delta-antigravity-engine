#!/usr/bin/env python3
"""Fetch official UK graduate earnings benchmarks via curl and compare against Model v0.6.0.

Downloads raw official archives into `data/external_benchmarks/raw/` (gitignored):
  1. DfE Graduate Labour Market Outcomes (LEO) 2023-24 (EES release ZIP)
  2. DfE Graduate Labour Market Statistics (GLMS) 2024 (EES release ZIP)
  3. ONS Average Weekly Earnings Total Pay (KAB9) & CPI All Items (D7BT) for transparent 2023-24 -> 2026 uprating
  4. Optional secondary check: HESA Graduate Outcomes 2023/24 (SB275) (logged cleanly if blocked)

Reads `student_finance.py`'s deterministic 75,000-borrower CRN panel in read-only mode
and writes a compact comparison table to:
  `data/external_benchmarks/he_earnings_fit_summary_v0.6.0.csv`
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import io
from pathlib import Path
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from delta_engine.schemas import load_config_bundle  # noqa: E402
from delta_engine.student_finance import (  # noqa: E402
    COMMUTER_TRANSPORT_ONLY_ANNUAL_GBP,
    LEO_2023_TO_2026_SCALAR,
    UNIFIED_14_SUBJECTS,
    _generate_unified_14_subject_cohort,
)

RAW_DIR = ROOT / "data" / "external_benchmarks" / "raw"
OUT_CSV = ROOT / "data" / "external_benchmarks" / "he_earnings_fit_summary_v0.6.0.csv"

ENDPOINTS: Dict[str, Dict[str, str]] = {
    "leo_2023_24.zip": {
        "label": "DfE LEO 2023-24 (full release ZIP)",
        "url": "https://content.explore-education-statistics.service.gov.uk/api/releases/b018e5c2-81fd-4640-b3f8-cb63633cf3a0/files?fromPage=ReleaseDownloads",
    },
    "glms_2024.zip": {
        "label": "DfE GLMS 2024 (full release ZIP)",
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
    "hesa_sb275_salary.html": {
        "label": "HESA Graduate Outcomes 2023/24 (SB275 salary page — optional)",
        "url": "https://www.hesa.ac.uk/news/04-06-2026/sb275-higher-education-graduate-outcomes-statistics/salary",
    },
}

# Transparent mapping from Model v0.6.0's 14 subject groups to DfE LEO 2023-24 CAH2 subject_name(s)
SUBJECT_LEO_MAPPING: Dict[str, Dict[str, Any]] = {
    "1": {
        "mapping_type": "Direct (1:1)",
        "leo_subjects": ["Medicine and dentistry"],
        "leo_label": "Medicine and dentistry",
    },
    "2A": {
        "mapping_type": "Proxy (no course-length split)",
        "leo_subjects": ["Engineering"],
        "leo_label": "Engineering (combined 3-yr & 4-yr)",
    },
    "2B": {
        "mapping_type": "Proxy (no course-length split)",
        "leo_subjects": ["Engineering"],
        "leo_label": "Engineering (combined 3-yr & 4-yr)",
    },
    "3": {
        "mapping_type": "Direct (1:1)",
        "leo_subjects": ["Computing"],
        "leo_label": "Computing",
    },
    "4A": {
        "mapping_type": "Composite (weighted/range)",
        "leo_subjects": [
            "Biosciences",
            "Chemistry",
            "Geography, earth and environmental studies",
            "General, applied and forensic sciences",
            "Sport and exercise sciences",
            "Agriculture, food and related studies",
            "Veterinary sciences",
        ],
        "leo_label": "Biosciences, Chemistry, Geography, Gen. Sci., Sport, Agri., Vet. (weighted)",
    },
    "4B": {
        "mapping_type": "Proxy (no course-length split)",
        "leo_subjects": ["Physics and astronomy", "Mathematical sciences", "Chemistry"],
        "leo_label": "Physics, Mathematical sciences & Chemistry (no 4-yr split in LEO)",
    },
    "5": {
        "mapping_type": "Direct (1:1)",
        "leo_subjects": ["Economics"],
        "leo_label": "Economics",
    },
    "6": {
        "mapping_type": "Direct (1:1)",
        "leo_subjects": ["Business and management"],
        "leo_label": "Business and management",
    },
    "7": {
        "mapping_type": "Direct (1:1)",
        "leo_subjects": ["Law"],
        "leo_label": "Law",
    },
    "8": {
        "mapping_type": "Composite (weighted/range)",
        "leo_subjects": [
            "Psychology",
            "Sociology, social policy and anthropology",
            "Politics",
            "Education and teaching",
        ],
        "leo_label": "Psychology, Sociology, Politics & Education (weighted)",
    },
    "9": {
        "mapping_type": "Composite (weighted/range)",
        "leo_subjects": [
            "History and archaeology",
            "English studies",
            "Languages and area studies",
            "Philosophy and religious studies",
            "Media, journalism and communications",
        ],
        "leo_label": "History, English, Languages, Philosophy & Media (weighted)",
    },
    "10": {
        "mapping_type": "Composite (weighted/range)",
        "leo_subjects": ["Creative arts and design", "Performing arts"],
        "leo_label": "Creative arts and design + Performing arts (weighted)",
    },
    "11": {
        "mapping_type": "Direct (1:1)",
        "leo_subjects": ["Nursing and midwifery"],
        "leo_label": "Nursing and midwifery",
    },
    "12": {
        "mapping_type": "Composite (weighted/range)",
        "leo_subjects": [
            "Allied health",
            "Medical sciences",
            "Pharmacology, toxicology and pharmacy",
            "Health and social care",
        ],
        "leo_label": "Allied health, Medical sci., Pharmacy & Health/soc. care (weighted)",
    },
    "ALL": {
        "mapping_type": "Direct (1:1)",
        "leo_subjects": ["Total"],
        "leo_label": "Total (all first-degree subjects)",
    },
}

LEO_TOTAL_FILTER_COLS: Tuple[str, ...] = (
    "region_code_current",
    "nation_of_domicile",
    "ethnicity_major",
    "ethnicity_minor",
    "inst_type",
    "study_mode",
    "age_band",
    "POLAR4",
    "prior_attainment",
    "FSM",
    "IDACI",
    "region_name_origin",
    "residence",
)


def _curl_download(url: str, dest: Path, refresh: bool = False) -> Tuple[int, str]:
    """Download URL to dest via curl -sL; return (http_status, note)."""
    if dest.exists() and dest.stat().st_size > 100 and not refresh:
        return 200, f"cached ({dest.stat().st_size:,} bytes)"
    dest.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        ["curl", "-sL", "-w", "%{http_code}", "-o", str(dest), url],
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    code_str = proc.stdout.strip()
    http_code = int(code_str) if code_str.isdigit() else 0
    if http_code != 200:
        if dest.exists():
            dest.unlink()
        return http_code, f"HTTP {http_code} (not downloaded)"
    return http_code, f"downloaded ({dest.stat().st_size:,} bytes)"


def _parse_ons_monthly_factor(csv_path: Path) -> Dict[str, Any]:
    """Compute exact 2023-24 tax-year (Apr 2023-Mar 2024) to 2026 (available 2026 months) ratio."""
    tax_2324_months = {
        "2023 APR", "2023 MAY", "2023 JUN", "2023 JUL", "2023 AUG", "2023 SEP",
        "2023 OCT", "2023 NOV", "2023 DEC", "2024 JAN", "2024 FEB", "2024 MAR",
    }
    vals_2324: List[float] = []
    vals_2026: List[float] = []
    latest_label = ""
    with csv_path.open("r", encoding="utf-8-sig") as f:
        for row in csv.reader(f):
            if len(row) < 2:
                continue
            period, raw_v = row[0].strip(), row[1].strip()
            try:
                v = float(raw_v)
            except ValueError:
                continue
            if period in tax_2324_months:
                vals_2324.append(v)
            elif period.startswith("2026 ") and len(period) == 8:
                vals_2026.append(v)
                latest_label = period
    mean_2324 = float(np.mean(vals_2324))
    mean_2026 = float(np.mean(vals_2026))
    return {
        "mean_2023_24": mean_2324,
        "mean_2026": mean_2026,
        "n_months_2026": len(vals_2026),
        "latest_2026_month": latest_label,
        "factor": mean_2026 / mean_2324,
    }


def _to_float(val: str) -> Optional[float]:
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _extract_leo_2023_24(zip_path: Path) -> Dict[str, Dict[int, Dict[str, float]]]:
    """Extract England First-Degree UK-domiciled All-Sexes LEO 2023-24 by subject and YAG."""
    yag_map = {"1 YAG": 1, "3 YAG": 3, "5 YAG": 5, "10 YAG": 10}
    out: Dict[str, Dict[int, Dict[str, float]]] = {}
    with zipfile.ZipFile(zip_path) as zf:
        with zf.open("data/underlying_data.csv") as f:
            reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))
            for row in reader:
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
                    med = _to_float(row["earnings_median"])
                    lq = _to_float(row["earnings_LQ"])
                    uq = _to_float(row["earnings_UQ"])
                    n_inc = _to_float(row["earnings_include"])
                    grads = _to_float(row["grads"])
                    emp = _to_float(row["sust_emp_fs_or_both"])
                    if med is None or lq is None or uq is None or n_inc is None:
                        continue
                    out.setdefault(row["subject_name"], {})[yag_map[row["YAG"]]] = {
                        "p25": lq,
                        "median": med,
                        "p75": uq,
                        "iqr": uq - lq,
                        "n_earnings": n_inc,
                        "grads": grads or n_inc,
                        "sust_emp_pct": emp if emp is not None else float("nan"),
                    }
    return out


def _aggregate_leo_subjects(
    leo_data: Dict[str, Dict[int, Dict[str, float]]],
    subject_names: List[str],
    yag: int,
) -> Dict[str, float]:
    """Return direct or earnings_include-weighted composite LEO statistics for one YAG."""
    rows = [leo_data[s][yag] for s in subject_names if s in leo_data and yag in leo_data[s]]
    weights = np.array([r["n_earnings"] for r in rows], dtype=np.float64)
    w_sum = float(np.sum(weights))
    w_norm = weights / w_sum
    p25 = float(np.sum(w_norm * np.array([r["p25"] for r in rows])))
    med = float(np.sum(w_norm * np.array([r["median"] for r in rows])))
    p75 = float(np.sum(w_norm * np.array([r["p75"] for r in rows])))
    iqr = p75 - p25
    emp = float(np.sum(w_norm * np.array([r["sust_emp_pct"] for r in rows])))
    meds = [r["median"] for r in rows]
    return {
        "p25": p25,
        "median": med,
        "p75": p75,
        "iqr": iqr,
        "n_earnings": w_sum,
        "sust_emp_pct": emp,
        "min_component_median": min(meds),
        "max_component_median": max(meds),
    }


def _extract_glms_2024(zip_path: Path) -> Dict[str, Dict[str, float]]:
    """Extract published England Graduate median salaries from DfE GLMS 2024."""
    out: Dict[str, Dict[str, float]] = {}
    with zipfile.ZipFile(zip_path) as zf:
        with zf.open("data/yearly_salaries_by_sex3_200724.csv") as f:
            reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))
            for row in reader:
                if (
                    row["time_period"] == "2024"
                    and row["country_name"] == "England"
                    and row["graduate_type"] == "Graduate"
                    and row["sex"] == "Total"
                ):
                    out[row["age_band"]] = {
                        "median_nominal_2024": float(row["median"]),
                        "median_real_2007": float(row["median_real"]),
                    }
    return out


def _weighted_quantiles(values: np.ndarray, weights: np.ndarray, qs: Tuple[float, ...]) -> Tuple[float, ...]:
    order = np.argsort(values)
    v = values[order]
    cw = np.cumsum(weights[order])
    cw = cw / cw[-1]
    return tuple(float(np.interp(q, cw, v)) for q in qs)


def _run_model_v060_cohort() -> Dict[str, Any]:
    """Call Model v0.6.0's deterministic 75,000-borrower CRN panel in read-only mode."""
    cfg = load_config_bundle(ROOT / "config")
    sf_base = cfg.baselines["student_finance_baseline"]
    sf_levers = cfg.scenarios["student_finance_levers"]
    sim_ctrl = cfg.scenarios["simulation_controls"]
    real_awe = float(cfg.baselines["macro_and_rates"]["real_awe_growth"]["value"])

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
    cohort["real_awe_growth"] = real_awe
    return cohort


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare Model v0.6.0 HE earnings against official DfE LEO/GLMS data.")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw benchmark files even if cached.")
    args = parser.parse_args()

    download_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    print(f"=== External Benchmark Download Status ({download_date}) ===")
    for fname, meta in ENDPOINTS.items():
        code, note = _curl_download(meta["url"], RAW_DIR / fname, refresh=args.refresh)
        print(f"  [{code}] {fname:26s} | {note} | {meta['url']}")

    awe_info = _parse_ons_monthly_factor(RAW_DIR / "ons_kab9_awe.csv")
    cpi_info = _parse_ons_monthly_factor(RAW_DIR / "ons_d7bt_cpi.csv")
    awe_factor = awe_info["factor"]
    cpi_factor = cpi_info["factor"]
    print(
        f"\nONS Uprating Factors (Tax Year 2023-24 -> 2026 YTD): "
        f"AWE (KAB9, to {awe_info['latest_2026_month']}) = {awe_factor:.4f} (+{(awe_factor-1)*100:.1f}%) | "
        f"CPI (D7BT, to {cpi_info['latest_2026_month']}) = {cpi_factor:.4f} (+{(cpi_factor-1)*100:.1f}%) | "
        f"Model LEO_2023_TO_2026_SCALAR = {LEO_2023_TO_2026_SCALAR:.3f}"
    )

    leo_data = _extract_leo_2023_24(RAW_DIR / "leo_2023_24.zip")
    glms_data = _extract_glms_2024(RAW_DIR / "glms_2024.zip")
    cohort = _run_model_v060_cohort()

    earn = cohort["earnings"][:, :43]
    weights = cohort["weights"]
    subj_idx = cohort["subject_idx"]
    real_awe = float(cohort["real_awe_growth"])

    # Build subject-by-year comparison rows
    csv_rows: List[Dict[str, Any]] = []
    subject_entries: List[Tuple[str, str, Optional[int]]] = [
        (str(spec["code"]), str(spec["subject_group"]), i) for i, spec in enumerate(UNIFIED_14_SUBJECTS)
    ]
    subject_entries.append(("ALL", "All-Graduate Aggregate", None))

    for code, name, s_i in subject_entries:
        mask_s = np.ones(len(weights), dtype=bool) if s_i is None else (subj_idx == s_i)
        w_s = weights[mask_s]
        m_info = SUBJECT_LEO_MAPPING[code]
        for yag in (1, 3, 5, 10):
            e_y = earn[mask_s, yag - 1]
            pos_mask = e_y > 0.0
            all_p25, all_med, all_p75 = _weighted_quantiles(e_y, w_s, (0.25, 0.50, 0.75))
            pos_p25, pos_med, pos_p75 = _weighted_quantiles(e_y[pos_mask], w_s[pos_mask], (0.25, 0.50, 0.75))
            pos_share_pct = 100.0 * float(np.sum(w_s[pos_mask]) / np.sum(w_s))

            leo = _aggregate_leo_subjects(leo_data, m_info["leo_subjects"], yag)
            leo_med_raw = leo["median"]
            leo_med_cpi26 = leo_med_raw * cpi_factor
            leo_med_awe26 = leo_med_raw * awe_factor
            leo_iqr_raw = leo["iqr"]
            leo_iqr_awe26 = leo_iqr_raw * awe_factor

            diff_pos_vs_raw_pct = 100.0 * (pos_med - leo_med_raw) / leo_med_raw
            diff_pos_vs_awe26_pct = 100.0 * (pos_med - leo_med_awe26) / leo_med_awe26
            diff_all_vs_raw_pct = 100.0 * (all_med - leo_med_raw) / leo_med_raw

            csv_rows.append(
                {
                    "record_type": "subject_yag",
                    "code": code,
                    "model_subject": name,
                    "leo_matched_subject": m_info["leo_label"],
                    "mapping_type": m_info["mapping_type"],
                    "yag_or_age_band": f"{yag} YAG",
                    "model_pos_p25_2026": round(pos_p25),
                    "model_pos_median_2026": round(pos_med),
                    "model_pos_p75_2026": round(pos_p75),
                    "model_pos_iqr_2026": round(pos_p75 - pos_p25),
                    "model_pos_detrended_median_2026": round(pos_med / float(np.exp(real_awe * (yag - 1)))),
                    "model_all_p25_2026": round(all_p25),
                    "model_all_median_2026": round(all_med),
                    "model_all_p75_2026": round(all_p75),
                    "model_pos_share_pct": round(pos_share_pct, 1),
                    "external_raw_p25": round(leo["p25"]),
                    "external_raw_median": round(leo_med_raw),
                    "external_raw_p75": round(leo["p75"]),
                    "external_raw_iqr": round(leo_iqr_raw),
                    "external_cpi26_median": round(leo_med_cpi26),
                    "external_awe26_median": round(leo_med_awe26),
                    "external_awe26_iqr": round(leo_iqr_awe26),
                    "external_sust_emp_pct": round(leo["sust_emp_pct"], 1),
                    "external_n_earnings": round(leo["n_earnings"]),
                    "model_pos_vs_raw_pct": round(diff_pos_vs_raw_pct, 1),
                    "model_pos_vs_awe26_pct": round(diff_pos_vs_awe26_pct, 1),
                    "model_all_vs_raw_pct": round(diff_all_vs_raw_pct, 1),
                }
            )

    # Age-band lifecycle shape rows (Model v0.6.0 longitudinal & cross-sectional de-trended vs GLMS 2024)
    ages = cohort["srdd_ages"].reshape(-1, 1) + np.arange(43).reshape(1, -1)
    death = cohort["death_years"].reshape(-1, 1)
    alive = np.arange(1, 44).reshape(1, -1) <= death
    ww = np.broadcast_to(weights.reshape(-1, 1), earn.shape)
    awe_deflator = np.exp(-real_awe * np.arange(43, dtype=np.float64)).reshape(1, -1)
    earn_detrended = earn * awe_deflator

    age_summary: Dict[str, Dict[str, float]] = {}
    for band, lo, hi in (("21-30", 21, 30), ("31-40", 31, 40), ("41-50", 41, 50), ("51-60", 51, 60), ("16-64", 16, 64)):
        m_all = alive & (ages >= lo) & (ages <= hi)
        m_pos = m_all & (earn > 0.0)
        a_p25, a_med, a_p75 = _weighted_quantiles(earn[m_all], ww[m_all], (0.25, 0.50, 0.75))
        p_p25, p_med, p_p75 = _weighted_quantiles(earn[m_pos], ww[m_pos], (0.25, 0.50, 0.75))
        _, p_med_det, _ = _weighted_quantiles(earn_detrended[m_pos], ww[m_pos], (0.25, 0.50, 0.75))
        pos_sh = 100.0 * float(np.sum(ww[m_pos]) / np.sum(ww[m_all]))
        glms_nom = glms_data.get(band, {}).get("median_nominal_2024")
        age_summary[band] = {
            "all_med": a_med,
            "pos_med": p_med,
            "pos_med_det": p_med_det,
            "glms_nom": glms_nom if glms_nom is not None else float("nan"),
        }
        csv_rows.append(
            {
                "record_type": "lifecycle_age_band",
                "code": "AGE",
                "model_subject": "All-Graduate Aggregate (Longitudinal & De-trended)",
                "leo_matched_subject": "DfE GLMS 2024 England Graduates (21-30 & 16-64 published)",
                "mapping_type": "Direct (1:1)" if glms_nom is not None else "Not published in GLMS 2024 salary CSV",
                "yag_or_age_band": band,
                "model_pos_p25_2026": round(p_p25),
                "model_pos_median_2026": round(p_med),
                "model_pos_p75_2026": round(p_p75),
                "model_pos_iqr_2026": round(p_p75 - p_p25),
                "model_pos_detrended_median_2026": round(p_med_det),
                "model_all_p25_2026": round(a_p25),
                "model_all_median_2026": round(a_med),
                "model_all_p75_2026": round(a_p75),
                "model_pos_share_pct": round(pos_sh, 1),
                "external_raw_p25": "",
                "external_raw_median": round(glms_nom) if glms_nom is not None else "",
                "external_raw_p75": "",
                "external_raw_iqr": "",
                "external_cpi26_median": "",
                "external_awe26_median": "",
                "external_awe26_iqr": "",
                "external_sust_emp_pct": "",
                "external_n_earnings": "",
                "model_pos_vs_raw_pct": round(100.0 * (p_med - glms_nom) / glms_nom, 1) if glms_nom is not None else "",
                "model_pos_vs_awe26_pct": "",
                "model_all_vs_raw_pct": round(100.0 * (a_med - glms_nom) / glms_nom, 1) if glms_nom is not None else "",
            }
        )

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(csv_rows[0].keys())
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)

    print(f"\nWrote {len(csv_rows)} rows to {OUT_CSV.relative_to(ROOT)} ({OUT_CSV.stat().st_size:,} bytes)")

    # Print Year 1 / 5 / 10 slope & fit table
    print("\n=== BY-SUBJECT FIT CHECK (Positive-Earning Model 2026 vs Raw LEO 2023-24 & AWE-Uprated 2026) ===")
    y5_by_code = {r["code"]: r for r in csv_rows if r["record_type"] == "subject_yag" and r["yag_or_age_band"] == "5 YAG"}
    y1_by_code = {r["code"]: r for r in csv_rows if r["record_type"] == "subject_yag" and r["yag_or_age_band"] == "1 YAG"}
    y10_by_code = {r["code"]: r for r in csv_rows if r["record_type"] == "subject_yag" and r["yag_or_age_band"] == "10 YAG"}

    slope_diffs: List[Tuple[float, str, str, float, float, float]] = []
    for code, name, _ in subject_entries:
        r1, r5, r10 = y1_by_code[code], y5_by_code[code], y10_by_code[code]
        m_ratio = r10["model_pos_median_2026"] / r1["model_pos_median_2026"]
        l_ratio = r10["external_raw_median"] / r1["external_raw_median"]
        # Pure de-trended slope strips exp(0.012*9)=1.11405 calendar AWE growth
        m_ratio_det = m_ratio / float(np.exp(real_awe * 9.0))
        avg_abs_raw_gap = (
            abs(r1["model_pos_vs_raw_pct"]) + abs(r5["model_pos_vs_raw_pct"]) + abs(r10["model_pos_vs_raw_pct"])
        ) / 3.0
        if code != "ALL":
            slope_diffs.append((avg_abs_raw_gap, code, name, r5["model_pos_vs_raw_pct"], m_ratio_det, l_ratio))
        print(
            f"{code:3s} | Y1: £{r1['model_pos_median_2026']:6,} vs £{r1['external_raw_median']:6,} ({r1['model_pos_vs_raw_pct']:+5.1f}%) | "
            f"Y5: £{r5['model_pos_median_2026']:6,} vs £{r5['external_raw_median']:6,} ({r5['model_pos_vs_raw_pct']:+5.1f}%) "
            f"[IQR £{r5['model_pos_iqr_2026']:6,} vs £{r5['external_raw_iqr']:6,}] | "
            f"Y10: £{r10['model_pos_median_2026']:6,} vs £{r10['external_raw_median']:6,} ({r10['model_pos_vs_raw_pct']:+5.1f}%) | "
            f"Y10/Y1 det={m_ratio_det:.2f} vs LEO={l_ratio:.2f}"
        )

    slope_diffs.sort()
    print("\nClosest-fitting 3 subjects (by mean |% gap| vs raw LEO Y1/Y5/Y10):")
    for row in slope_diffs[:3]:
        print(f"  {row[1]} {row[2]}: mean |gap|={row[0]:.1f}%, Y5={row[3]:+.1f}%, det Y10/Y1={row[4]:.2f} vs LEO {row[5]:.2f}")
    print("Widest-diverging 3 subjects (by mean |% gap| vs raw LEO Y1/Y5/Y10):")
    for row in slope_diffs[-3:]:
        print(f"  {row[1]} {row[2]}: mean |gap|={row[0]:.1f}%, Y5={row[3]:+.1f}%, det Y10/Y1={row[4]:.2f} vs LEO {row[5]:.2f}")

    print("\n=== LIFECYCLE AGE-BAND SHAPE (Indexed to 21-30 = 1.00) ===")
    base_pos = age_summary["21-30"]["pos_med"]
    base_det = age_summary["21-30"]["pos_med_det"]
    base_all = age_summary["21-30"]["all_med"]
    base_glms = age_summary["21-30"]["glms_nom"]
    for band in ("21-30", "31-40", "41-50", "51-60", "16-64"):
        s = age_summary[band]
        glms_str = f"£{s['glms_nom']:6,.0f} ({s['glms_nom']/base_glms:.2f}x)" if not np.isnan(s["glms_nom"]) else "Not published"
        print(
            f"  {band:5s} | Model Longit Pos: £{s['pos_med']:6,.0f} ({s['pos_med']/base_pos:.2f}x) | "
            f"Model De-trended Pos: £{s['pos_med_det']:6,.0f} ({s['pos_med_det']/base_det:.2f}x) | "
            f"Model All: £{s['all_med']:6,.0f} ({s['all_med']/base_all:.2f}x) | GLMS 2024: {glms_str}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
