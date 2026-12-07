"""RP-2: Public Trust PBSA 50-Year Vintage Declining-Debt & Sinking-Fund Capital Engine.

Implements:
  - Lead specification `split_band_ab`: 800,000 new-build EPC Band A beds (£78k/bed)
    + 220,000 university-hall Band B retrofit beds (£45.5k/bed) = 1,020,000 beds
    at ~£71k/bed blended capex.
  - Sensitivity specification `passivhaus_a_plus`: 800,000 Passivhaus A+ new-build
    + 220,000 EnerPHit retrofit (~£78.5k/bed blended capex).
  - Exact 40-week (£127.50/wk National = £5,100/yr; £172.50/wk London = £6,900/yr)
    and 52-week full-year (£6,000/yr National; £8,164.93/yr London) lease structure,
    plus explicit 8-week summer ESL/conference/tourism commercial revenue with
    configurable occupancy rate.
  - True 50-year vintage-by-vintage declining PWLB debt amortisation schedule
    (interest falls dynamically each year as debt principal amortises to £0)
    plus an explicit annual lifecycle major-repairs sinking fund (£420/bed/yr).
  - Strict Ledger 1 / Ledger 2 boundary: Provider capital & operating flows appear
    in Ledger 1; HMO release / Council Tax / Local Authority TA spillovers are kept
    strictly in Ledger 2 memo columns (£0.00 credited in Ledger 1).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from delta_engine.schemas import DeltaConfigBundle, PBSASpecMode


@dataclass(frozen=True)
class PBSACapitalResult:
    spec_mode: PBSASpecMode
    total_target_beds: int
    blended_capex_per_bed_gbp: float
    total_capex_program_bn: float
    blended_annual_revenue_per_bed_gbp: float
    national_40wk_annual_rent_gbp: float
    london_40wk_annual_rent_gbp: float
    schedule_50yr_df: pd.DataFrame
    milestones: Dict[int, Dict[str, float]]


def _annual_build_profile(total_beds: int, rollout_years: int) -> List[int]:
    """Generate a smooth phased rollout profile summing identically to total_beds."""
    if rollout_years == 9 and total_beds == 1_020_000:
        # 800k Band A + 220k Band B = 1,020,000 beds over 9 construction vintages
        return [80_000, 100_000, 115_000, 125_000, 130_000, 130_000, 120_000, 115_000, 105_000]
    weights = np.linspace(0.75, 1.15, rollout_years)
    weights = weights / np.sum(weights)
    raw = np.floor(weights * total_beds).astype(int)
    raw[-1] += int(total_beds - int(np.sum(raw)))
    return [int(x) for x in raw]


def run_pbsa_capital_engine(
    cfg: DeltaConfigBundle,
    spec_override: Optional[PBSASpecMode] = None,
) -> PBSACapitalResult:
    """Execute the 50-year vintage declining-debt & sinking-fund PBSA schedule."""
    levers = cfg.scenarios["pbsa_levers"]
    spec_mode: PBSASpecMode = (
        spec_override if spec_override is not None else cfg.scenarios["simulation_controls"]["active_pbsa_spec"]
    )

    band_a_beds = int(levers["band_a_newbuild_beds"])
    band_b_beds = int(levers["band_b_retrofit_beds"])
    total_beds = band_a_beds + band_b_beds

    if spec_mode == "split_band_ab":
        capex_new = float(levers["band_a_capex_per_bed_gbp"])
        capex_retro = float(levers["band_b_capex_per_bed_gbp"])
    elif spec_mode == "passivhaus_a_plus":
        capex_new = float(levers["passivhaus_a_plus_capex_per_bed_gbp"])
        capex_retro = float(levers["passivhaus_retrofit_capex_per_bed_gbp"])
    else:
        raise ValueError(f"Unknown PBSA spec mode: {spec_mode}")

    blended_capex_per_bed = (band_a_beds * capex_new + band_b_beds * capex_retro) / float(total_beds)
    total_capex_bn = total_beds * blended_capex_per_bed / 1e9

    # Exact 40-week and 52-week lease pricing
    s40 = float(levers["lease_40wk_share"])
    s52 = float(levers["lease_52wk_share"])
    london_share = float(levers["london_bed_share"])
    nat_share = 1.0 - london_share

    nat_40wk_annual = 40.0 * float(levers["national_40wk_weekly_rent_gbp"])   # 40 * 127.50 = £5,100.00
    lon_40wk_annual = 40.0 * float(levers["london_40wk_weekly_rent_gbp"])     # 40 * 172.50 = £6,900.00
    nat_52wk_annual = float(levers["national_52wk_annual_rent_gbp"])          # £6,000.00
    lon_52wk_annual = float(levers["london_52wk_annual_rent_gbp"])            # £8,164.93

    summer_wks = float(levers["summer_esl_weeks"])
    summer_occ = float(levers["summer_esl_occupancy_rate"])
    summer_nat_rev = summer_wks * summer_occ * float(levers["summer_esl_weekly_net_rate_national_gbp"])
    summer_lon_rev = summer_wks * summer_occ * float(levers["summer_esl_weekly_net_rate_london_gbp"])

    # Weighted annual revenue per operational bed (student rent + summer ESL on 40-wk leases only)
    rev_nat_per_bed = s40 * (nat_40wk_annual + summer_nat_rev) + s52 * nat_52wk_annual
    rev_lon_per_bed = s40 * (lon_40wk_annual + summer_lon_rev) + s52 * lon_52wk_annual
    blended_rev_per_bed = nat_share * rev_nat_per_bed + london_share * rev_lon_per_bed

    opex_per_bed = float(levers["annual_opex_per_bed_gbp"])
    sinking_per_bed = float(levers["annual_sinking_fund_per_bed_gbp"])
    pwlb_r = cfg.valuation_rates.pwlb_certainty_real_rate
    amort_yrs = int(levers["pwlb_amortisation_years"])
    rollout_yrs = int(levers["rollout_years"])

    # Level real annuity factor for each vintage's PWLB borrowing
    annuity_factor = pwlb_r / (1.0 - (1.0 + pwlb_r) ** (-amort_yrs))

    builds = _annual_build_profile(total_beds, rollout_yrs)
    builds_50 = builds + [0] * max(0, 50 - len(builds))

    # Track each construction vintage's own declining PWLB debt balance independently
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

        # Beds built in year `yr` become operational at mid-year (0.5 operational factor in build year)
        operational_beds = cum_beds + 0.5 * new_beds
        cum_beds += new_beds

        # Aggregate vintage declining-balance interest and principal amortisation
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
        # Lifecycle major-repair renewal draws ramp smoothly after year 15 (~55% of ongoing sinking contrib)
        lifecycle_capex_draw_bn = sinking_contrib_bn * (0.55 if yr >= 15 else 0.10)
        cum_sinking_balance_bn += sinking_contrib_bn - lifecycle_capex_draw_bn

        # Net Operating Income (NOI) before financing, after opex and sinking-fund accrual
        noi_after_sinking_bn = gross_rent_and_summer_bn - opex_bn - sinking_contrib_bn

        # ONS Public Sector Accounting (Ledger 1: zero unverified TA/CT savings credited)
        # Current budget impact (PSCBD): negative = net surplus reducing current deficit
        pbsa_pscbd_bn = year_pwlb_interest_bn - noi_after_sinking_bn
        # Net investment (PSNI): gross build capex + lifecycle renewals minus retained debt-free depreciation/amort
        # Here gross capital formation = gross_capex_bn + lifecycle_capex_draw_bn, offset by sinking contribution reserve
        pbsa_psni_bn = gross_capex_bn + lifecycle_capex_draw_bn - sinking_contrib_bn
        pbsa_psnb_bn = pbsa_pscbd_bn + pbsa_psni_bn
        cum_psnb_bn += pbsa_psnb_bn

        # Physical asset value preserved by full lifecycle sinking fund
        asset_book_value_bn = (cum_beds * blended_capex_per_bed) / 1e9
        net_worth_psnw_bn = asset_book_value_bn + cum_sinking_balance_bn - closing_pwlb_debt_bn

        # Memo-only Ledger 2 spillover (NEVER credited in Ledger 1)
        memo_hmo_homes_released = cum_beds / 4.2  # ~4.2 beds per HMO family home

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
    milestones = {
        yr: df.loc[df["year"] == yr].iloc[0].to_dict()
        for yr in milestone_years
    }

    return PBSACapitalResult(
        spec_mode=spec_mode,
        total_target_beds=total_beds,
        blended_capex_per_bed_gbp=blended_capex_per_bed,
        total_capex_program_bn=total_capex_bn,
        blended_annual_revenue_per_bed_gbp=blended_rev_per_bed,
        national_40wk_annual_rent_gbp=nat_40wk_annual,
        london_40wk_annual_rent_gbp=lon_40wk_annual,
        schedule_50yr_df=df,
        milestones=milestones,
    )
