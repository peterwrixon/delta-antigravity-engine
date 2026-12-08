"""RP-2: Public Trust PBSA 50-Year Vintage Declining-Debt & Sinking-Fund Capital Engine (v0.3.2).

Strictly Non-CPO 2026 Quantity-Surveyor Delivery Pathways (zero commercial developer margin):
  - Pathway 1a (`low_rise_campus_floor`): £70,990/bed (£3,600 peppercorn land + £67,390 build/fees;
    <=6-storey <18m MMC floor; 5.52% Yield-on-Cost).
  - Pathway 1b (`surplus_public_land_central` — v0.3.2 LEAD): £81,800/bed (£6,200 book-value EUV
    public/NHS/university/LA land + £75,600 build/fees/BSA across 80% Regional <18m MMC + 20%
    London HRB >=18m with Gateway 2/3, 2nd staircase & 50% brownfield BSL; 4.79% Yield-on-Cost).
  - Pathway 4 (`voluntary_open_market_brownfield` — Mandatory Sensitivity): £103,000/bed
    (£20,800 voluntary open-market land + £82,200 build/fees/BSA across 80% Reg / 20% Lon; 3.81% YoC).
  - Pathway 3 (`london_open_market_hrb_memo` — Standalone London HRB Memo): £155,000/bed
    (£42,000 London brownfield BLV + £113,000 London BCIS HRB build + G2/3 + 2nd staircase + BSL;
    2.53% YoC — requires public/TfL land or GLA capital grant to clear PWLB amortisation).

Features:
  - Exact 40-week (£127.50/wk National = £5,100/yr; £172.50/wk London = £6,900/yr) and 52-week
    full-year (£6,000/yr National; £8,164.93/yr London) lease structure, plus 8-week summer ESL
    commercial revenue -> £3,922/bed stabilised NOI (after £1,980 opex + £420 sinking fund).
  - True 50-year vintage-by-vintage declining PWLB debt amortisation schedule (40-yr real annuity
    at 2.45% PWLB Certainty Rate) amortising to £0.0bn by Year 50.
  - Strict Ledger 1 / Ledger 2 boundary: £0.00 unverified HMO/Council Tax/TA savings credited.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from delta_engine.schemas import DeltaConfigBundle, PBSASpecMode


@dataclass(frozen=True)
class PBSACapitalResult:
    spec_mode: PBSASpecMode
    pathway_label: str
    total_target_beds: int
    land_cost_per_bed_gbp: float
    build_fees_bsa_per_bed_gbp: float
    blended_capex_per_bed_gbp: float
    total_capex_program_bn: float
    blended_annual_revenue_per_bed_gbp: float
    stabilised_noi_per_bed_gbp: float
    yield_on_cost_pct: float
    national_40wk_annual_rent_gbp: float
    london_40wk_annual_rent_gbp: float
    schedule_50yr_df: pd.DataFrame
    milestones: Dict[int, Dict[str, float]]
    pathway_sensitivity_df: pd.DataFrame


def _annual_build_profile(total_beds: int, rollout_years: int) -> List[int]:
    """Generate a smooth phased rollout profile summing identically to total_beds."""
    if rollout_years == 9 and total_beds == 1_020_000:
        return [80_000, 100_000, 115_000, 125_000, 130_000, 130_000, 120_000, 115_000, 105_000]
    weights = np.linspace(0.75, 1.15, rollout_years)
    weights = weights / np.sum(weights)
    raw = np.floor(weights * total_beds).astype(int)
    raw[-1] += int(total_beds - int(np.sum(raw)))
    return [int(x) for x in raw]


def _resolve_pathway_costs(
    levers: Dict[str, Any],
    spec_mode: PBSASpecMode,
) -> Tuple[str, float, float, str]:
    """Return (display_label, land_per_bed_gbp, build_fees_bsa_per_bed_gbp, viability_note)."""
    if spec_mode == "low_rise_campus_floor":
        return (
            "1a. Low-Rise (<18m) Campus MMC Floor",
            float(levers["pathway_1a_low_rise_floor_land_gbp"]),
            float(levers["pathway_1a_low_rise_floor_build_gbp"]),
            "Best-case peppercorn public land + <=6-storey (<18m) MMC avoiding HRB Gateway 2/3.",
        )
    if spec_mode == "surplus_public_land_central":
        return (
            "1b. Surplus Public/NHS/LA Land — 2026 QS Central (v0.3.2 Lead)",
            float(levers["pathway_1b_surplus_public_land_gbp"]),
            float(levers["pathway_1b_surplus_public_build_gbp"]),
            "Self-amortising (>3.95% 40-yr PWLB annuity); 80% Reg <18m MMC + 20% Lon HRB.",
        )
    if spec_mode == "voluntary_open_market_brownfield":
        return (
            "4. Voluntary Open-Market Brownfield (80% Reg / 20% Lon — Mandatory Sensitivity)",
            float(levers["pathway_4_open_market_land_gbp"]),
            float(levers["pathway_4_open_market_build_gbp"]),
            "Clears 2.45% PWLB interest comfortably; modest GLA grant or 45-50yr term closes principal gap.",
        )
    if spec_mode == "london_open_market_hrb_memo":
        return (
            "3. Standalone London Open-Market HRB Memo (>=18m, G2/3 + 2nd Staircase)",
            float(levers["pathway_3_london_hrb_land_gbp"]),
            float(levers["pathway_3_london_hrb_build_gbp"]),
            "YoC < 3.95% 40-yr PWLB annuity — requires public/TfL land transfer or GLA capital grant.",
        )
    raise ValueError(f"Unknown strictly non-CPO PBSA spec mode: {spec_mode}")


def _simulate_single_pbsa_pathway(
    cfg: DeltaConfigBundle,
    spec_mode: PBSASpecMode,
) -> Dict[str, Any]:
    """Run the 50-year vintage declining-debt & sinking-fund schedule for one non-CPO pathway."""
    levers = cfg.scenarios["pbsa_levers"]
    band_a_beds = int(levers["band_a_newbuild_beds"])
    band_b_beds = int(levers["band_b_retrofit_beds"])
    total_beds = band_a_beds + band_b_beds

    pathway_label, land_per_bed, build_per_bed, viability_note = _resolve_pathway_costs(levers, spec_mode)
    blended_capex_per_bed = land_per_bed + build_per_bed
    total_capex_bn = total_beds * blended_capex_per_bed / 1e9

    # Exact 40-week and 52-week lease pricing
    s40 = float(levers["lease_40wk_share"])
    s52 = float(levers["lease_52wk_share"])
    london_share = float(levers["london_bed_share"])
    nat_share = 1.0 - london_share

    nat_40wk_annual = 40.0 * float(levers["national_40wk_weekly_rent_gbp"])   # £5,100.00
    lon_40wk_annual = 40.0 * float(levers["london_40wk_weekly_rent_gbp"])     # £6,900.00
    nat_52wk_annual = float(levers["national_52wk_annual_rent_gbp"])          # £6,000.00
    lon_52wk_annual = float(levers["london_52wk_annual_rent_gbp"])            # £8,164.93

    summer_wks = float(levers["summer_esl_weeks"])
    summer_occ = float(levers["summer_esl_occupancy_rate"])
    summer_nat_rev = summer_wks * summer_occ * float(levers["summer_esl_weekly_net_rate_national_gbp"])
    summer_lon_rev = summer_wks * summer_occ * float(levers["summer_esl_weekly_net_rate_london_gbp"])

    rev_nat_per_bed = s40 * (nat_40wk_annual + summer_nat_rev) + s52 * nat_52wk_annual
    rev_lon_per_bed = s40 * (lon_40wk_annual + summer_lon_rev) + s52 * lon_52wk_annual
    blended_rev_per_bed = nat_share * rev_nat_per_bed + london_share * rev_lon_per_bed

    opex_per_bed = float(levers["annual_opex_per_bed_gbp"])
    sinking_per_bed = float(levers["annual_sinking_fund_per_bed_gbp"])
    stabilised_noi_per_bed = blended_rev_per_bed - opex_per_bed - sinking_per_bed
    yield_on_cost_pct = 100.0 * stabilised_noi_per_bed / blended_capex_per_bed

    pwlb_r = cfg.valuation_rates.pwlb_certainty_real_rate
    amort_yrs = int(levers["pwlb_amortisation_years"])
    rollout_yrs = int(levers["rollout_years"])
    annuity_factor = pwlb_r / (1.0 - (1.0 + pwlb_r) ** (-amort_yrs))

    builds = _annual_build_profile(total_beds, rollout_yrs)
    builds_50 = builds + [0] * max(0, 50 - len(builds))

    vintage_balances: List[float] = []
    vintage_annuities: List[float] = []
    vintage_ages: List[int] = []

    cum_beds = 0
    cum_sinking_balance_bn = 0.0
    cum_psnb_bn = 0.0
    rows: List[Dict[str, Any]] = []

    for yr in range(1, 51):
        new_beds = builds_50[yr - 1]
        gross_capex_bn = (new_beds * blended_capex_per_bed) / 1e9

        if new_beds > 0:
            vintage_balances.append(gross_capex_bn)
            vintage_annuities.append(gross_capex_bn * annuity_factor)
            vintage_ages.append(0)

        operational_beds = cum_beds + 0.5 * new_beds
        cum_beds += new_beds

        year_pwlb_interest_bn = 0.0
        year_pwlb_principal_bn = 0.0
        for v_idx in range(len(vintage_balances)):
            bal = vintage_balances[v_idx]
            if bal <= 1e-12:
                continue
            vintage_ages[v_idx] += 1
            interest_v = bal * pwlb_r
            if vintage_ages[v_idx] >= amort_yrs:
                prin_v = bal
            else:
                prin_v = min(bal, max(0.0, vintage_annuities[v_idx] - interest_v))
            vintage_balances[v_idx] = max(0.0, bal - prin_v)
            year_pwlb_interest_bn += interest_v
            year_pwlb_principal_bn += prin_v

        closing_pwlb_debt_bn = float(sum(vintage_balances))

        gross_rent_and_summer_bn = (operational_beds * blended_rev_per_bed) / 1e9
        opex_bn = (operational_beds * opex_per_bed) / 1e9
        sinking_contrib_bn = (operational_beds * sinking_per_bed) / 1e9
        lifecycle_capex_draw_bn = sinking_contrib_bn * (0.55 if yr >= 15 else 0.10)
        cum_sinking_balance_bn += sinking_contrib_bn - lifecycle_capex_draw_bn

        noi_after_sinking_bn = gross_rent_and_summer_bn - opex_bn - sinking_contrib_bn

        pbsa_pscbd_bn = year_pwlb_interest_bn - noi_after_sinking_bn
        pbsa_psni_bn = gross_capex_bn + lifecycle_capex_draw_bn - sinking_contrib_bn
        pbsa_psnb_bn = pbsa_pscbd_bn + pbsa_psni_bn
        cum_psnb_bn += pbsa_psnb_bn

        asset_book_value_bn = (cum_beds * blended_capex_per_bed) / 1e9
        net_worth_psnw_bn = asset_book_value_bn + cum_sinking_balance_bn - closing_pwlb_debt_bn
        memo_hmo_homes_released = cum_beds / 4.2

        rows.append(
            {
                "year": yr,
                "new_beds_built": new_beds,
                "cumulative_beds": cum_beds,
                "operational_beds": operational_beds,
                "gross_capex_bn": gross_capex_bn,
                "gross_revenue_bn": gross_rent_and_summer_bn,
                "opex_bn": opex_bn,
                "sinking_fund_contrib_bn": sinking_contrib_bn,
                "lifecycle_capex_draw_bn": lifecycle_capex_draw_bn,
                "sinking_fund_reserve_bn": cum_sinking_balance_bn,
                "noi_after_sinking_bn": noi_after_sinking_bn,
                "pwlb_interest_bn": year_pwlb_interest_bn,
                "pwlb_principal_amort_bn": year_pwlb_principal_bn,
                "closing_pwlb_debt_bn": closing_pwlb_debt_bn,
                "pbsa_pscbd_bn": pbsa_pscbd_bn,
                "pbsa_psni_bn": pbsa_psni_bn,
                "pbsa_psnb_bn": pbsa_psnb_bn,
                "cumulative_psnb_bn": cum_psnb_bn,
                "asset_book_value_bn": asset_book_value_bn,
                "net_worth_psnw_bn": net_worth_psnw_bn,
                "memo_hmo_homes_released": memo_hmo_homes_released,
            }
        )

    df = pd.DataFrame(rows)
    milestone_years = (1, 5, 10, 15, 20, 25, 50)
    milestones = {yr: df.loc[df["year"] == yr].iloc[0].to_dict() for yr in milestone_years}

    return {
        "spec_mode": spec_mode,
        "pathway_label": pathway_label,
        "viability_note": viability_note,
        "total_target_beds": total_beds,
        "land_cost_per_bed_gbp": land_per_bed,
        "build_fees_bsa_per_bed_gbp": build_per_bed,
        "blended_capex_per_bed_gbp": blended_capex_per_bed,
        "total_capex_program_bn": total_capex_bn,
        "blended_annual_revenue_per_bed_gbp": blended_rev_per_bed,
        "stabilised_noi_per_bed_gbp": stabilised_noi_per_bed,
        "yield_on_cost_pct": yield_on_cost_pct,
        "national_40wk_annual_rent_gbp": nat_40wk_annual,
        "london_40wk_annual_rent_gbp": lon_40wk_annual,
        "schedule_50yr_df": df,
        "milestones": milestones,
    }


def run_pbsa_capital_engine(
    cfg: DeltaConfigBundle,
    spec_override: Optional[PBSASpecMode] = None,
) -> PBSACapitalResult:
    """Execute the 50-year vintage declining-debt PBSA engine plus Table 4A pathway sensitivity."""
    active_spec: PBSASpecMode = (
        spec_override if spec_override is not None else cfg.scenarios["simulation_controls"]["active_pbsa_spec"]
    )

    all_modes: Tuple[PBSASpecMode, ...] = (
        "low_rise_campus_floor",
        "surplus_public_land_central",
        "voluntary_open_market_brownfield",
        "london_open_market_hrb_memo",
    )

    active_out: Optional[Dict[str, Any]] = None
    sens_rows: List[Dict[str, Any]] = []

    for mode in all_modes:
        sim = _simulate_single_pbsa_pathway(cfg, mode)
        if mode == active_spec:
            active_out = sim
        m10 = sim["milestones"][10]
        m25 = sim["milestones"][25]
        m50 = sim["milestones"][50]
        sens_rows.append(
            {
                "spec_mode": mode,
                "pathway_label": sim["pathway_label"],
                "land_per_bed_gbp": sim["land_cost_per_bed_gbp"],
                "build_fees_bsa_per_bed_gbp": sim["build_fees_bsa_per_bed_gbp"],
                "blended_all_in_per_bed_gbp": sim["blended_capex_per_bed_gbp"],
                "total_1_02m_capex_bn": sim["total_capex_program_bn"],
                "stabilised_noi_per_bed_gbp": sim["stabilised_noi_per_bed_gbp"],
                "yield_on_cost_pct": sim["yield_on_cost_pct"],
                "yr10_peak_pwlb_debt_bn": float(m10["closing_pwlb_debt_bn"]),
                "yr10_pbsa_pscbd_bn": float(m10["pbsa_pscbd_bn"]),
                "yr25_closing_pwlb_debt_bn": float(m25["closing_pwlb_debt_bn"]),
                "yr50_closing_pwlb_debt_bn": float(m50["closing_pwlb_debt_bn"]),
                "viability_note": sim["viability_note"],
            }
        )

    assert active_out is not None
    return PBSACapitalResult(
        spec_mode=active_spec,
        pathway_label=active_out["pathway_label"],
        total_target_beds=active_out["total_target_beds"],
        land_cost_per_bed_gbp=active_out["land_cost_per_bed_gbp"],
        build_fees_bsa_per_bed_gbp=active_out["build_fees_bsa_per_bed_gbp"],
        blended_capex_per_bed_gbp=active_out["blended_capex_per_bed_gbp"],
        total_capex_program_bn=active_out["total_capex_program_bn"],
        blended_annual_revenue_per_bed_gbp=active_out["blended_annual_revenue_per_bed_gbp"],
        stabilised_noi_per_bed_gbp=active_out["stabilised_noi_per_bed_gbp"],
        yield_on_cost_pct=active_out["yield_on_cost_pct"],
        national_40wk_annual_rent_gbp=active_out["national_40wk_annual_rent_gbp"],
        london_40wk_annual_rent_gbp=active_out["london_40wk_annual_rent_gbp"],
        schedule_50yr_df=active_out["schedule_50yr_df"],
        milestones=active_out["milestones"],
        pathway_sensitivity_df=pd.DataFrame(sens_rows),
    )
