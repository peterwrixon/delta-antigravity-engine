"""Automated Parity, Monotonicity & Hygiene Tests for Student Loans Ready-Reckoner (Model v0.6.0)."""

from __future__ import annotations

import json
import math
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]
MACRO_PATH = ROOT / "outputs" / "web_tools" / "student_loans_macro_matrix_v0.6.0.json"
SUBJECT_PATH = ROOT / "outputs" / "web_tools" / "student_loans_subject_matrix_v0.6.0.json"


@pytest.fixture(scope="module")
def macro_data() -> dict:
    assert MACRO_PATH.exists(), f"Missing exporter output: {MACRO_PATH}"
    return json.loads(MACRO_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def subject_data() -> dict:
    assert SUBJECT_PATH.exists(), f"Missing exporter output: {SUBJECT_PATH}"
    return json.loads(SUBJECT_PATH.read_text(encoding="utf-8"))


def _assert_no_nonfinite(obj: object, path: str = "$") -> None:
    if isinstance(obj, float):
        assert math.isfinite(obj), f"Non-finite float at {path}: {obj!r}"
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _assert_no_nonfinite(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            _assert_no_nonfinite(v, f"{path}[{idx}]")


def test_matrix_structure_keys_and_hygiene(macro_data: dict, subject_data: dict) -> None:
    assert macro_data["model_version"] == "0.6.0"
    assert macro_data["document_suite"] == "v1.1"
    assert macro_data["cohort_size"] == 75_000
    assert macro_data["entrants"] == 450_000
    assert macro_data["scenario_count"] == len(macro_data["scenarios"])
    assert len(macro_data["scenarios"]) == 521
    assert set(macro_data["scenarios"].keys()) == set(subject_data["scenarios"].keys())

    _assert_no_nonfinite(macro_data)
    _assert_no_nonfinite(subject_data)

    # Zero raw internal chat labels ("Choice A", "Choice B", "Choice C") in UI metadata
    meta_only = {k: v for k, v in macro_data.items() if k != "scenarios"}
    meta_str = json.dumps(meta_only)
    assert not re.search(r"\bChoice [ABC]\b", meta_str), "Internal 'Choice A/B/C' jargon leaked into UI metadata"
    assert "Audited Net TRAC + Priority Grants" in meta_str
    assert "Illustrative Rate-Dynamics Explorer Rails" in meta_str

    # Subject reference uses plain-English "and" instead of "&"
    assert len(subject_data["subjects"]) == 14
    for subj in subject_data["subjects"]:
        assert "&" not in subj["name"], f"Ampersand in subject name: {subj['name']!r}"


def test_table3_waterfall_exact_parity(macro_data: dict) -> None:
    presets = macro_data["presets"]
    sc = macro_data["scenarios"]

    # Layer 0 — Plan 5 Baseline
    p5 = sc[presets["plan5_baseline"]]
    assert p5["mean_debt_gbp"] == 45_190
    assert p5["dfe_frem_rab_pct"] == pytest.approx(32.33, abs=0.01)
    assert p5["ons_d99_pct"] == pytest.approx(30.30, abs=0.01)
    assert p5["dfe_ons_gap_pp"] == pytest.approx(-2.03, abs=0.01)
    assert p5["full_repay_pct"] == pytest.approx(52.5, abs=0.1)
    assert p5["cohort_rab_outlay_bn"] == pytest.approx(6.57, abs=0.01)
    assert p5["total_core_he_subsidy_bn"] == pytest.approx(7.42, abs=0.01)

    # Layer 1 — PES Alignment
    l1 = sc[presets["layer1_pes"]]
    assert l1["mean_debt_gbp"] == 45_190
    assert l1["dfe_frem_rab_pct"] == pytest.approx(31.29, abs=0.01)
    assert l1["ons_d99_pct"] == pytest.approx(31.29, abs=0.01)
    assert l1["dfe_ons_gap_pp"] == pytest.approx(0.00, abs=0.01)
    assert l1["full_repay_pct"] == pytest.approx(51.0, abs=0.1)
    assert l1["surviving_full_repayer_rab_pct"] == pytest.approx(0.00, abs=0.01)

    # Layer 2 — + Split-Spec S.11001 SPTSA
    l2 = sc[presets["layer2_spts"]]
    assert l2["mean_debt_gbp"] == 35_239
    assert l2["dfe_frem_rab_pct"] == pytest.approx(27.28, abs=0.01)
    assert l2["ons_d99_pct"] == pytest.approx(27.28, abs=0.01)
    assert l2["full_repay_pct"] == pytest.approx(57.2, abs=0.1)
    assert l2["total_core_he_subsidy_bn"] == pytest.approx(5.18, abs=0.01)

    # Layer 3 — DELTA Lead
    lead = sc[presets["delta_lead"]]
    assert lead["mean_debt_gbp"] == 38_925
    assert lead["dfe_frem_rab_pct"] == pytest.approx(29.50, abs=0.01)
    assert lead["ons_d99_pct"] == pytest.approx(29.50, abs=0.01)
    assert lead["dfe_ons_gap_pp"] == pytest.approx(0.00, abs=0.01)
    assert lead["full_repay_pct"] == pytest.approx(55.2, abs=0.1)
    assert lead["cohort_rab_outlay_bn"] == pytest.approx(5.17, abs=0.01)
    assert lead["direct_uni_grants_bn"] == pytest.approx(2.77, abs=0.01)
    assert lead["total_core_he_subsidy_bn"] == pytest.approx(7.94, abs=0.01)
    assert lead["non_grat_per_adult_central_gbp"] == 101
    assert lead["surviving_full_repayer_rab_pct"] == pytest.approx(0.00, abs=0.01)

    # Memo — Live Plan 2
    p2 = sc[presets["live_plan2"]]
    assert p2["mean_debt_gbp"] == 52_000
    assert p2["dfe_frem_rab_pct"] == pytest.approx(38.33, abs=0.01)
    assert p2["ons_d99_pct"] == pytest.approx(52.80, abs=0.01)
    assert p2["dfe_ons_gap_pp"] == pytest.approx(14.47, abs=0.01)
    assert p2["full_repay_pct"] == pytest.approx(19.3, abs=0.1)
    assert p2["cohort_rab_outlay_bn"] == pytest.approx(8.97, abs=0.01)
    assert p2["total_core_he_subsidy_bn"] == pytest.approx(9.82, abs=0.01)


def test_table3a_3b_3c_3d_exact_parity(macro_data: dict, subject_data: dict) -> None:
    presets = macro_data["presets"]
    sc = macro_data["scenarios"]
    lead = sc[presets["delta_lead"]]

    # Table 3A Deciles 1-10 (REF-FREM-40 Lead RAB %)
    expected_deciles = [92.2, 75.4, 55.5, 53.1, 15.7, 2.2, 0.7, 0.5, 0.5, 0.3]
    assert lead["decile_rab_pct"] == pytest.approx(expected_deciles, abs=0.1)

    # Table 3B & 3D 14-Subject reconciliation on DELTA Lead
    cols = subject_data["columns"]
    assert cols == [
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
    lead_subjs = subject_data["scenarios"][presets["delta_lead"]]
    assert len(lead_subjs) == 14
    by_code = {ref["code"]: dict(zip(cols, row)) for ref, row in zip(subject_data["subjects"], lead_subjs)}

    # Medicine & Dentistry (code "1")
    med = by_code["1"]
    assert med["mean_debt"] == 72_155
    assert med["rab_pct"] == pytest.approx(19.3, abs=0.1)
    assert med["write_off_pct"] == pytest.approx(29.1, abs=0.1)
    assert med["total_course_funding_gbp"] == pytest.approx(136_708, abs=2)
    assert med["cohort_rab_and_grant_m"] == pytest.approx(603.6, abs=0.2)

    # Creative Arts (code "10")
    art = by_code["10"]
    assert art["mean_debt"] == 44_942
    assert art["rab_pct"] == pytest.approx(52.2, abs=0.1)
    assert art["write_off_pct"] == pytest.approx(73.6, abs=0.1)
    assert art["total_course_funding_gbp"] == pytest.approx(58_168, abs=2)
    assert art["cohort_rab_and_grant_m"] == pytest.approx(1215.1, abs=0.2)

    # Check exact cohort sum of Table 3B matches Table 3 Layer 3 £7.94bn
    assert sum(r[8] for r in lead_subjs) / 1000.0 == pytest.approx(lead["total_core_he_subsidy_bn"], abs=0.01)

    # Table 3C Sensitivities
    s35 = sc[presets["delta_35yr"]]
    assert s35["dfe_frem_rab_pct"] == pytest.approx(33.85, abs=0.01)
    assert s35["total_core_he_subsidy_bn"] == pytest.approx(8.70, abs=0.01)

    sspa = sc[presets["delta_spa68"]]
    assert sspa["dfe_frem_rab_pct"] == pytest.approx(26.14, abs=0.01)
    assert sspa["total_core_he_subsidy_bn"] == pytest.approx(7.35, abs=0.01)

    sawe = sc[presets["delta_awe"]]
    assert sawe["dfe_frem_rab_pct"] == pytest.approx(39.82, abs=0.01)
    assert sawe["total_core_he_subsidy_bn"] == pytest.approx(9.75, abs=0.01)

    full_g = sc[presets["full_14_subject_grants"]]
    assert full_g["mean_debt_gbp"] == 36_668
    assert full_g["dfe_frem_rab_pct"] == pytest.approx(27.73, abs=0.01)
    assert full_g["total_core_he_subsidy_bn"] == pytest.approx(8.64, abs=0.01)
    toggle = macro_data["statutory_anchors"]["capped_non_priority_grant_toggle"]
    assert toggle["capped_fees_only"]["direct_uni_grants_bn"] == pytest.approx(2.77, abs=0.01)
    assert toggle["capped_fees_only"]["unpaid_trac_deficit_bn"] == pytest.approx(-1.29, abs=0.01)

    r750 = sc[presets["delta_rail2_750"]]
    assert r750["mean_debt_gbp"] == 38_558
    assert r750["dfe_frem_rab_pct"] == pytest.approx(29.35, abs=0.01)

    r0 = sc[presets["delta_rail2_0"]]
    assert r0["mean_debt_gbp"] == 37_458
    assert r0["dfe_frem_rab_pct"] == pytest.approx(28.90, abs=0.01)


def test_explorer_monotonicity_and_progressive_schedule(macro_data: dict) -> None:
    sc = macro_data["scenarios"]
    base = "40|rpi|spts_net_trac|1000"

    # Strict interest-rail monotonicity on DfE FReM RAB %
    r_zero = sc[f"zero_nominal|flat_9|{base}"]["dfe_frem_rab_pct"]
    r_cpi = sc[f"cpi_200|flat_9|{base}"]["dfe_frem_rab_pct"]
    r_pes = sc[f"pes_245|flat_9|{base}"]["dfe_frem_rab_pct"]
    r_boe = sc[f"boe_base_400|flat_9|{base}"]["dfe_frem_rab_pct"]
    assert r_zero > r_cpi > r_pes > r_boe, (r_zero, r_cpi, r_pes, r_boe)

    # Strict repayment-rate monotonicity on DfE FReM RAB %
    f8 = sc[f"pes_245|flat_8|{base}"]["dfe_frem_rab_pct"]
    f9 = sc[f"pes_245|flat_9|{base}"]["dfe_frem_rab_pct"]
    f10 = sc[f"pes_245|flat_10|{base}"]["dfe_frem_rab_pct"]
    assert f8 > f9 > f10, (f8, f9, f10)

    # Progressive 6%/12% reduces Deciles 3-5 lifetime repayments relative to flat 9%
    flat9 = sc[f"pes_245|flat_9|{base}"]
    prog = sc[f"pes_245|prog_6_12|{base}"]
    for dec_idx in (2, 3, 4):  # Deciles 3, 4, 5
        assert prog["decile_mean_lifetime_repaid_gbp"][dec_idx] < flat9["decile_mean_lifetime_repaid_gbp"][dec_idx]
    # And Deciles 8-10 pay at least as fast (higher/equal full repayment & shorter/equal clearance overall or higher upper-decile repayments)
    assert prog["decile_full_repay_pct"][9] >= flat9["decile_full_repay_pct"][9]
