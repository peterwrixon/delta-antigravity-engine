#!/usr/bin/env python3
"""Export Student Loans Ready-Reckoner Matrix JSONs (~521 Scenarios, Model v0.6.0).

Outputs two compact, minified, web-ready JSON files into `outputs/web_tools/`:
  1. `student_loans_macro_matrix_v0.6.0.json`
  2. `student_loans_subject_matrix_v0.6.0.json`

Leaves all locked Model v0.6.0 configs, tables, manuscripts, and PDFs untouched.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path
import time
from typing import Any, Dict, List

from delta_engine.ready_reckoner import (
    BORROWING_STRUCTURES,
    INTEREST_RAILS,
    REPAYMENT_SCHEDULES,
    THRESHOLD_INDEXATIONS,
    WRITE_OFF_TERMS,
    ReadyReckonerParams,
    build_ready_reckoner_cohort_cache,
    scenario_key,
    simulate_live_plan2_anchor,
    simulate_ready_reckoner_scenario,
)
from delta_engine.schemas import load_config_bundle
from delta_engine.student_finance import CLINICAL_52WK_SUBJECT_CODES, UNIFIED_14_SUBJECTS

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "outputs" / "web_tools"

SUBJECT_COLUMNS: List[str] = [
    "mean_debt",
    "rab_pct",
    "write_off_pct",
    "direct_uni_grant",
    "living_utility_starter_grants",
    "rab_subsidy_gbp",
    "expected_repaid_gbp",
    "total_course_funding_gbp",
    "cohort_rab_and_grant_m",
]


def _plain_subject_name(name: str) -> str:
    return name.replace("&", "and")


def _build_metadata(cohort_cache: Dict[str, Any], total_scenarios: int) -> Dict[str, Any]:
    grat = cohort_cache["grat_box"]
    sf_base = cohort_cache["sf_base"]
    lead_uni_bn = round(float(cohort_cache["choice_b_uni_grants_bn"]), 3)
    full_uni_bn = round(float(cohort_cache["choice_a_uni_grants_bn"]), 3)
    deficit_diff_bn = round(lead_uni_bn - full_uni_bn, 2)

    return {
        "schema_version": "1.0.0",
        "model_version": "0.6.0",
        "document_suite": "v1.1",
        "cohort_size": int(cohort_cache["total_n"]),
        "entrants": int(cohort_cache["entering_cohort"]),
        "scenario_count": int(total_scenarios),
        "statutory_anchors": {
            "plan5_threshold_2026_27_gbp": int(sf_base["plan5_threshold_2026_gbp"]["value"]),
            "plan5_threshold_april_2027_confirmed_gbp": int(
                sf_base["plan5_threshold_april_2027_confirmed_gbp"]["value"]
            ),
            "plan2_threshold_2026_27_frozen_to_apr_2030_gbp": int(sf_base["plan2_threshold_2026_gbp"]["value"]),
            "plan2_upper_interest_threshold_2026_27_gbp": int(
                sf_base["plan2_upper_interest_threshold_gbp"]["value"]
            ),
            "pgl_threshold_2026_27_gbp": 21_000,
            "higher_rate_step_threshold_2026_27_gbp": 50_270,
            "spot_rpi_2026_27_note_pct": 4.1,
            "obr_long_run_rpi_to_feb_2030_pct": 3.00,
            "obr_long_run_rpi_from_feb_2030_pct": 2.10,
            "boe_bank_rate_nov_2026_pct": 4.00,
            "hmt_pes_2025_09_nominal_pct": 2.45,
            "uk_non_graduate_adults": int(cohort_cache["non_grat_adults"]),
            "grat_tax_share_central_pct": round(float(grat["alpha_gen_grat_central"]) * 100.0, 1),
            "non_grat_tax_shares_pct": {
                "low": round(float(grat["non_grat_low"]) * 100.0, 1),
                "central": round(float(grat["non_grat_central"]) * 100.0, 1),
                "high": round(float(grat["non_grat_high"]) * 100.0, 1),
            },
            "nhs_lsf_constant_cohort_bn": round(float(sf_base["nhs_lsf_student_grants_cohort_bn"]["value"]), 2),
            "dhsc_clinical_tariffs_constant_cohort_bn": round(
                float(sf_base["dhsc_clinical_placement_tariffs_cohort_bn"]["value"]), 2
            ),
            "capped_non_priority_grant_toggle": {
                "full_14_subject_grants": {
                    "label": "Full 14-Subject Direct Grants",
                    "direct_uni_grants_bn": full_uni_bn,
                    "unpaid_trac_deficit_bn": 0.0,
                    "delta_grants_vs_lead_bn": round(full_uni_bn - lead_uni_bn, 2),
                },
                "capped_fees_only": {
                    "label": "Capped Non-Priority Fees Only (No Extra Grants)",
                    "direct_uni_grants_bn": lead_uni_bn,
                    "unpaid_trac_deficit_bn": deficit_diff_bn,
                    "delta_grants_vs_lead_bn": 0.0,
                },
            },
        },
        "levers": {
            "interest_rail": {
                "label": "Interest Rate Rail",
                "explorer_group_label": "Illustrative Rate-Dynamics Explorer Rails",
                "options": [
                    {
                        "id": "pes_245",
                        "label": "2.45% Floating HM Treasury PES (2025) 09",
                        "short_label": "2.45% PES",
                        "tooltip": "Project DELTA Lead: matches the nominal discount rate used in public accounts, eliminating the DfE-to-ONS valuation gap (0.00 percentage points).",
                        "is_explorer_rail": False,
                        "is_delta_lead": True,
                    },
                    {
                        "id": "plan5_rpi",
                        "label": "Plan 5 Long-Run RPI Path (3.00% to 2.10%)",
                        "short_label": "Plan 5 RPI",
                        "tooltip": "Current-law Plan 5 interest rule tracking OBR long-run RPI convergence (3.00% nominal to February 2030, then 2.10% post-CPIH alignment).",
                        "is_explorer_rail": False,
                        "is_delta_lead": False,
                    },
                    {
                        "id": "zero_nominal",
                        "label": "0.00% Nominal Interest",
                        "short_label": "0.00% Nom.",
                        "tooltip": "Illustrative Rate-Dynamics Explorer Rail: zero interest accrued across all study and repayment years (not Project DELTA's lead proposal).",
                        "is_explorer_rail": True,
                        "is_delta_lead": False,
                    },
                    {
                        "id": "cpi_200",
                        "label": "2.00% Constant CPI Target",
                        "short_label": "2.00% CPI",
                        "tooltip": "Illustrative Rate-Dynamics Explorer Rail: holds nominal interest constant at the Bank of England 2.00% CPI target (not Project DELTA's lead proposal).",
                        "is_explorer_rail": True,
                        "is_delta_lead": False,
                    },
                    {
                        "id": "boe_base_400",
                        "label": "4.00% Constant Bank Rate (Nov 2026)",
                        "short_label": "4.00% BoE",
                        "tooltip": "Illustrative Rate-Dynamics Explorer Rail: holds the 5 November 2026 Bank of England Bank Rate (4.00%) constant over the loan term (not Project DELTA's lead proposal).",
                        "is_explorer_rail": True,
                        "is_delta_lead": False,
                    },
                ],
            },
            "repayment_schedule": {
                "label": "Graduate Repayment Schedule",
                "options": [
                    {
                        "id": "flat_8",
                        "label": "8.0% Flat Above Threshold",
                        "short_label": "8% Flat",
                        "tooltip": "Lower monthly repayment rate on earnings above the £25,000 real base threshold.",
                    },
                    {
                        "id": "flat_9",
                        "label": "9.0% Flat Above Threshold",
                        "short_label": "9% Flat",
                        "tooltip": "Current-law and Project DELTA Lead marginal repayment rate above the threshold.",
                    },
                    {
                        "id": "flat_10",
                        "label": "10.0% Flat Above Threshold",
                        "short_label": "10% Flat",
                        "tooltip": "Higher flat repayment rate accelerating balance clearance for middle and higher earners.",
                    },
                    {
                        "id": "prog_6_12",
                        "label": "6.0% then 12.0% Progressive Step",
                        "short_label": "6%/12% Prog.",
                        "tooltip": "6.0% from the £25,000 base threshold up to £50,270 (indexed identically), then 12.0% above £50,270 to reduce early-career pressure while higher earners clear faster.",
                    },
                ],
            },
            "write_off_term": {
                "label": "Write-Off Term",
                "options": [
                    {
                        "id": "35",
                        "label": "35 Years Post-Graduation",
                        "short_label": "35 Yrs",
                        "tooltip": "Shorter write-off tail reducing lifetime exposure for lower-earning graduates at higher Exchequer subsidy.",
                    },
                    {
                        "id": "40",
                        "label": "40 Years Post-Graduation",
                        "short_label": "40 Yrs",
                        "tooltip": "Current-law Plan 5 and Project DELTA Lead write-off period.",
                    },
                    {
                        "id": "spa_68",
                        "label": "State Pension Age 68 (Locked at Entry)",
                        "short_label": "SPA 68",
                        "tooltip": "Upper-bound sensitivity extending repayment to age 68 (minimum 10-year term; savings earmarked for ages 60+ preventative health in Research Paper 2).",
                    },
                ],
            },
            "threshold_indexation": {
                "label": "Repayment Threshold Indexation",
                "options": [
                    {
                        "id": "rpi",
                        "label": "RPI-Indexed (£25,000 Real Base)",
                        "short_label": "RPI",
                        "tooltip": "Current-law Plan 5 and Project DELTA Lead indexation holding the £25,000 threshold flat in real terms.",
                    },
                    {
                        "id": "awe_real_12",
                        "label": "Earnings-Indexed (+1.2% per Year Real)",
                        "short_label": "AWE +1.2%",
                        "tooltip": "Uprates the repayment threshold with average earnings growth (+1.2% per year real), ending real fiscal drag.",
                    },
                ],
            },
            "borrowing_structure": {
                "label": "Tuition Fee and Living Support Structure",
                "options": [
                    {
                        "id": "plan5_private",
                        "label": "Current Law £9,790 Fees and Private Maintenance Loans",
                        "short_label": "Plan 5 / Private",
                        "tooltip": "Status-quo fee cap (£9,790) and private-rent maintenance borrowing with £0.85 billion existing OfS grants (leaves -£1.67 billion domestic TRAC deficit).",
                    },
                    {
                        "id": "spts_cap_fee",
                        "label": "£9,790 Fees and Public Trust Student Housing",
                        "short_label": "SPTSA + £9,790 Fee",
                        "tooltip": "Splits off non-profit S.11001 student housing rents, 19°C utility grants, and £350 Starter Pack grants while holding fees at £9,790.",
                    },
                    {
                        "id": "spts_net_trac",
                        "label": "Audited Net TRAC + Priority Grants",
                        "short_label": "Net TRAC + Priority",
                        "tooltip": "Project DELTA Lead: pairs Public Trust Student Housing with £2.77 billion priority, clinical, and STEM teaching grants and Audited Net TRAC fees (£0.00 domestic deficit).",
                    },
                    {
                        "id": "spts_capped_non_priority",
                        "label": "Capped Non-Priority Fees + Public Trust Housing",
                        "short_label": "Capped Non-Priority",
                        "tooltip": "Shared loan book supporting either Full 14-Subject Direct Grants (£4.06 billion grants, £0.00 deficit) or Capped Fees Only (£2.77 billion grants, -£1.29 billion unpaid university deficit).",
                    },
                ],
            },
            "rail2_cap": {
                "label": "Optional Essentials Loan Cap (Rail 2)",
                "options": [
                    {
                        "id": 1000,
                        "label": "£1,000 per Year (Lead Cap, 60% Take-Up)",
                        "short_label": "£1,000/yr",
                        "tooltip": "Default optional study and personal-essentials loan cap across the core 480-scenario grid.",
                    },
                    {
                        "id": 750,
                        "label": "£750 per Year (Sensitivity, 60% Take-Up)",
                        "short_label": "£750/yr",
                        "tooltip": "Lower optional essentials cap sensitivity (available on Audited Net TRAC + Priority Grants, 40-year, RPI).",
                    },
                    {
                        "id": 0,
                        "label": "£0 per Year (Excluded)",
                        "short_label": "£0/yr",
                        "tooltip": "Pure Public Trust housing rent and £1,080 commuter transport base with zero Rail 2 essentials borrowing.",
                    },
                ],
            },
        },
        "presets": {
            "plan5_baseline": "plan5_rpi|flat_9|40|rpi|plan5_private|1000",
            "layer1_pes": "pes_245|flat_9|40|rpi|plan5_private|1000",
            "layer2_spts": "pes_245|flat_9|40|rpi|spts_cap_fee|1000",
            "delta_lead": "pes_245|flat_9|40|rpi|spts_net_trac|1000",
            "live_plan2": "live_plan2",
            "delta_35yr": "pes_245|flat_9|35|rpi|spts_net_trac|1000",
            "delta_spa68": "pes_245|flat_9|spa_68|rpi|spts_net_trac|1000",
            "delta_awe": "pes_245|flat_9|40|awe_real_12|spts_net_trac|1000",
            "full_14_subject_grants": "pes_245|flat_9|40|rpi|spts_capped_non_priority|1000",
            "capped_fees_only": "pes_245|flat_9|40|rpi|spts_capped_non_priority|1000",
            "delta_rail2_750": "pes_245|flat_9|40|rpi|spts_net_trac|750",
            "delta_rail2_0": "pes_245|flat_9|40|rpi|spts_net_trac|0",
        },
        "decile_mean_43yr_earnings_gbp": cohort_cache["decile_mean_43yr_earnings_gbp"],
    }


def _build_subjects_reference() -> List[Dict[str, Any]]:
    refs: List[Dict[str, Any]] = []
    for spec in UNIFIED_14_SUBJECTS:
        code = str(spec["code"])
        refs.append(
            {
                "code": code,
                "name": _plain_subject_name(str(spec["subject_group"])),
                "funding_tier": str(spec["funding_tier"]),
                "entrants": int(spec["entrants"]),
                "study_yrs": float(spec["study_yrs"]),
                "lease_weeks": 52 if code in CLINICAL_52WK_SUBJECT_CODES else 40,
                "trac_cost_gbp": int(round(float(spec["trac_cost_gbp"]))),
                "lead_fee_gbp": int(round(float(spec["choice_b_fee_gbp"]))),
                "lead_uni_grant_gbp": int(round(float(spec["choice_b_uni_grant_gbp"]))),
                "full_grant_fee_gbp": int(round(float(spec["choice_a_fee_gbp"]))),
                "full_grant_uni_grant_gbp": int(round(float(spec["choice_a_uni_grant_gbp"]))),
            }
        )
    return refs


def main() -> int:
    t0 = time.perf_counter()
    cfg = load_config_bundle()
    cohort_cache = build_ready_reckoner_cohort_cache(cfg)

    macro_scenarios: Dict[str, Dict[str, Any]] = {}
    subject_scenarios: Dict[str, List[List[float | int]]] = {}

    # 1. Core 480-scenario grid (rail2_cap = 1000)
    for ir in INTEREST_RAILS:
        for rs in REPAYMENT_SCHEDULES:
            for wt in WRITE_OFF_TERMS:
                for ti in THRESHOLD_INDEXATIONS:
                    for bs in BORROWING_STRUCTURES:
                        params = ReadyReckonerParams(
                            interest_rail=ir,
                            repayment_schedule=rs,
                            write_off_term=wt,
                            threshold_indexation=ti,
                            borrowing_structure=bs,
                            rail2_cap=1000,
                        )
                        key = scenario_key(params)
                        m_entry, s_rows = simulate_ready_reckoner_scenario(cohort_cache, params)
                        macro_scenarios[key] = m_entry
                        subject_scenarios[key] = s_rows

    # 2. Targeted Rail 2 add-on sensitivities (5 interest rails x 4 repayment schedules x {750, 0})
    for ir in INTEREST_RAILS:
        for rs in REPAYMENT_SCHEDULES:
            for r2 in (750, 0):
                params = ReadyReckonerParams(
                    interest_rail=ir,
                    repayment_schedule=rs,
                    write_off_term="40",
                    threshold_indexation="rpi",
                    borrowing_structure="spts_net_trac",
                    rail2_cap=r2,
                )
                key = scenario_key(params)
                m_entry, s_rows = simulate_ready_reckoner_scenario(cohort_cache, params)
                macro_scenarios[key] = m_entry
                subject_scenarios[key] = s_rows

    # 3. Fixed statutory comparator anchor: Live Plan 2
    p2_macro, p2_subj = simulate_live_plan2_anchor(cohort_cache)
    macro_scenarios["live_plan2"] = p2_macro
    subject_scenarios["live_plan2"] = p2_subj

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    macro_payload = _build_metadata(cohort_cache, len(macro_scenarios))
    macro_payload["scenarios"] = macro_scenarios

    subject_payload = {
        "schema_version": "1.0.0",
        "model_version": "0.6.0",
        "document_suite": "v1.1",
        "columns": SUBJECT_COLUMNS,
        "subjects": _build_subjects_reference(),
        "scenarios": subject_scenarios,
    }

    macro_path = OUT_DIR / "student_loans_macro_matrix_v0.6.0.json"
    subject_path = OUT_DIR / "student_loans_subject_matrix_v0.6.0.json"

    macro_bytes = json.dumps(macro_payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
    subject_bytes = json.dumps(subject_payload, separators=(",", ":"), allow_nan=False).encode("utf-8")

    macro_path.write_bytes(macro_bytes)
    subject_path.write_bytes(subject_bytes)

    elapsed = time.perf_counter() - t0
    macro_gz_kb = len(gzip.compress(macro_bytes, compresslevel=9)) / 1024.0
    subject_gz_kb = len(gzip.compress(subject_bytes, compresslevel=9)) / 1024.0

    print(f"Exported {len(macro_scenarios)} scenarios in {elapsed:.2f}s")
    print(f"Macro JSON:   {macro_path.name} — {len(macro_bytes)/1024.0:.1f} KB raw | {macro_gz_kb:.1f} KB gzip")
    print(f"Subject JSON: {subject_path.name} — {len(subject_bytes)/1024.0:.1f} KB raw | {subject_gz_kb:.1f} KB gzip")

    print("\n=== 5 Interest Rails (DELTA Lead baseline: 9% Flat, 40-Yr, RPI, Net TRAC + Priority, Rail 2 £1,000) ===")
    print("| Interest Rail | Mean Debt | DfE RAB % | ONS D.99 % | Gap pp | Full Repay % | Total Subsidy £bn | Non-GraT £/adult |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for ir in INTEREST_RAILS:
        row = macro_scenarios[f"{ir}|flat_9|40|rpi|spts_net_trac|1000"]
        print(
            f"| {ir} | £{row['mean_debt_gbp']:,} | {row['dfe_frem_rab_pct']:.2f}% | "
            f"{row['ons_d99_pct']:.2f}% | {row['dfe_ons_gap_pp']:+.2f} | "
            f"{row['full_repay_pct']:.1f}% | £{row['total_core_he_subsidy_bn']:.2f}bn | £{row['non_grat_per_adult_central_gbp']} |"
        )

    print("\n=== 4 Repayment Schedules (DELTA Lead baseline: 2.45% PES, 40-Yr, RPI, Net TRAC + Priority, Rail 2 £1,000) ===")
    print("| Repayment Schedule | Mean Debt | DfE RAB % | ONS D.99 % | Gap pp | Full Repay % | Total Subsidy £bn | Non-GraT £/adult |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for rs in REPAYMENT_SCHEDULES:
        row = macro_scenarios[f"pes_245|{rs}|40|rpi|spts_net_trac|1000"]
        print(
            f"| {rs} | £{row['mean_debt_gbp']:,} | {row['dfe_frem_rab_pct']:.2f}% | "
            f"{row['ons_d99_pct']:.2f}% | {row['dfe_ons_gap_pp']:+.2f} | "
            f"{row['full_repay_pct']:.1f}% | £{row['total_core_he_subsidy_bn']:.2f}bn | £{row['non_grat_per_adult_central_gbp']} |"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
