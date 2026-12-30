#!/usr/bin/env python3
"""Run the standalone Plan 2 threshold freeze analysis and export CSVs + compact JSON.

Outputs written to `outputs/plan2_freeze/`:
  1. plan2_freeze_headline.csv
  2. plan2_freeze_deciles.csv
  3. plan2_freeze_subjects_14.csv
  4. plan2_freeze_yearly_cash_squeeze.csv
  5. plan2_freeze_summary_v0.6.0.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from delta_engine.plan2_freeze import (  # noqa: E402
    Plan2FreezeAnalysisResult,
    run_plan2_freeze_analysis,
)
from delta_engine.schemas import load_config_bundle  # noqa: E402


def export_outputs(result: Plan2FreezeAnalysisResult, out_dir: Path) -> None:
    """Write the four CSV tables and compact JSON bundle cleanly to `out_dir`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    result.headline_df.to_csv(out_dir / "plan2_freeze_headline.csv", index=False)
    result.deciles_df.to_csv(out_dir / "plan2_freeze_deciles.csv", index=False)
    result.subjects_14_df.to_csv(out_dir / "plan2_freeze_subjects_14.csv", index=False)
    result.yearly_cash_squeeze_df.to_csv(out_dir / "plan2_freeze_yearly_cash_squeeze.csv", index=False)
    with (out_dir / "plan2_freeze_summary_v0.6.0.json").open("w", encoding="utf-8") as fh:
        json.dump(result.summary_json, fh, indent=2, allow_nan=False)
        fh.write("\n")


def print_summary(result: Plan2FreezeAnalysisResult) -> None:
    """Print concise verification summary and IFS Feb 2026 benchmark check."""
    p = result.parity_check
    print(
        f"Live Plan 2 Legacy Parity Check: "
        f"Mean Debt = £{p['mean_principal_gbp']:,.0f} | "
        f"DfE RAB = {p['dfe_frem_rab_pct']:.2f}% (target 38.33%) | "
        f"ONS D.99 = {p['ons_d99_pct']:.2f}% (target 52.80%) | "
        f"Full Repay = {p['full_repayment_share_pct']:.1f}% | "
        f"Cohort RAB = £{p['cohort_dfe_rab_outlay_bn']:.2f}bn"
    )
    print("\n--- HEADLINE SUMMARY ---")
    cols = [
        "cohort",
        "scenario",
        "mean_real_lifetime_repaid_gbp",
        "extra_lifetime_repaid_vs_s2_gbp",
        "extra_lifetime_repaid_vs_s3_gbp",
        "cum_3yr_real_cash_hit_2027_30_vs_s2_gbp",
        "cum_3yr_real_cash_hit_2027_30_vs_s3_gbp",
        "annual_yr4_2030_31_cash_hit_vs_s2_gbp",
        "annual_yr4_2030_31_cash_hit_vs_s3_gbp",
        "full_repayment_share_pct",
        "dfe_frem_rab_pct",
        "ons_d99_pct",
        "cohort_dfe_rab_outlay_450k_bn",
    ]
    print(result.headline_df[cols].to_string(index=False))

    print("\n--- DECILES 1-10 (FRESH 30-YR COHORT) ---")
    d_fresh = result.deciles_df[result.deciles_df["cohort"] == "fresh_30yr"]
    d_cols = [
        "decile",
        "mean_30yr_lifetime_earnings_gbp",
        "cash_hit_3yr_2027_30_vs_s2_gbp",
        "cash_hit_3yr_2027_30_vs_s3_gbp",
        "extra_lifetime_s1_minus_s2_gbp",
        "extra_lifetime_d1_minus_s2_gbp",
        "extra_lifetime_s1_minus_d1_gbp",
        "extra_lifetime_s1_minus_s3_gbp",
        "newly_dragged_2029_30_vs_s2_pct",
        "full_repay_s1_pct",
        "delta_full_repay_s1_minus_s3_pp",
    ]
    print(d_fresh[d_cols].to_string(index=False))

    print("\n--- DECILES 1-10 (MID-CAREER 22-YR, £45k BALANCE) ---")
    d_mid45 = result.deciles_df[result.deciles_df["cohort"] == "midcareer_22yr_45k"]
    print(d_mid45[d_cols].to_string(index=False))

    print("\n--- 14 SUBJECT GROUPS (SORTED BY EXTRA LIFETIME REPAID VS BASELINE AWE) ---")
    s_sorted = result.subjects_14_df.sort_values("extra_lifetime_s1_minus_s3_gbp", ascending=False)
    s_cols = [
        "code",
        "subject_group",
        "mean_plan2_principal_gbp",
        "extra_lifetime_s1_minus_s2_gbp",
        "extra_lifetime_s1_minus_s3_gbp",
        "cash_hit_3yr_2027_30_vs_s2_gbp",
        "cash_hit_3yr_2027_30_vs_s3_gbp",
        "midcareer_45k_extra_lifetime_s1_minus_s2_gbp",
        "midcareer_45k_extra_lifetime_s1_minus_s3_gbp",
    ]
    print(s_sorted[s_cols].to_string(index=False))

    ifs = result.ifs_comparison
    d10 = result.decile10_awe_sign_flip
    print("\n--- IFS FEB 2026 BENCHMARK & DECILE 10 CHECK ---")
    print(
        f"Cohort mean extra lifetime repaid vs Baseline (AWE): DELTA £{ifs['delta_fresh_30yr_mean_s1_minus_s3_gbp']:,.0f} "
        f"vs IFS ~£{ifs['ifs_benchmarks']['cohort_mean_lifetime_extra_s1_vs_s3_gbp']:,.0f}"
    )
    print(
        f"Deciles 3-4 mean extra lifetime repaid vs Baseline (AWE): DELTA £{ifs['delta_fresh_30yr_d3_d4_mean_s1_minus_s3_gbp']:,.0f} "
        f"(peak D{ifs['delta_fresh_30yr_peak_decile_s1_minus_s3']}: £{ifs['delta_fresh_30yr_peak_value_s1_minus_s3_gbp']:,.0f}) "
        f"vs IFS peak D3-D4 ~£{ifs['ifs_benchmarks']['peak_deciles_3_4_lifetime_extra_s1_vs_s3_gbp']:,.0f}"
    )
    print(
        f"FY 2029-30 above-threshold annual cash hit: DELTA £{ifs['delta_statutory_2029_30_hit_above_thresh_vs_s2_gbp']:,.0f}/yr (vs RPI indexed) "
        f"/ £{ifs['delta_statutory_2029_30_hit_above_thresh_vs_s3_gbp']:,.0f}/yr (vs Baseline AWE) "
        f"vs IFS ~£{ifs['ifs_benchmarks']['annual_cash_hit_2029_30_above_threshold_gbp']:,.0f}/yr"
    )
    print(
        f"Decile 10 sign flip vs Baseline (AWE): Fresh 30-yr D10 = £{d10['fresh_30yr_d10_s1_minus_s3_gbp']:+,.2f} "
        f"(negative={d10['fresh_30yr_d10_negative_under_s3']}); "
        f"Mid-career 22-yr (£45k) D10 = £{d10['midcareer_22yr_45k_d10_s1_minus_s3_gbp']:+,.2f} "
        f"(negative={d10['midcareer_22yr_45k_d10_negative_under_s3']})"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run standalone Plan 2 threshold freeze analysis.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "outputs" / "plan2_freeze",
        help="Directory for exported CSVs and JSON summary.",
    )
    args = parser.parse_args()

    cfg = load_config_bundle(ROOT / "config")
    result = run_plan2_freeze_analysis(cfg)
    export_outputs(result, args.out_dir)
    print_summary(result)
    print(f"\nExported 4 CSVs + JSON to {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
