"""RP-4: Unified Non-Double-Counted Tax & Funding Strategy Engine.

Implements:
  - Single unified registry of UK tax measures with strict `tax_base_id` uniqueness
    validation (Anti-Defect Rule #6: zero double-counting of any tax base).
  - Switchable fiscal-rules-compliant portfolios:
      * `portfolio_a`: Fiscal-Rules Lean Option (£27.5bn; zero Basic/Higher/Additional IT, Employee NICs or VAT rises).
      * `portfolio_a_plus`: Headroom and High-Basket Reserve (£33.0bn; adds DST/Aviation and IHT Lifetime Gifting and Surplus-Income Loophole Closure).
      * `portfolio_b`: Broad-Base Wealth and Fairness Option (£32.7bn; zero Basic IT rise or RNRB abolition; includes IHT Lifetime Gifting and Surplus-Income Loophole Closure).
  - 10-year phased rollout ledger pooling net outlays across RP-1, RP-2, and RP-3
    into one Exchequer ledger.
  - Two-track sovereign financing:
      * Track A: PSNFL asset-backed gilts matching PBSA capital & recoverable F.4 lending.
      * Track B: Hard-sunsetting 3-year transition gilt bridge (Years 1-3 ONLY;
        strictly £0.00 from Year 4 onwards) with explicit gilt interest service in PSCBD.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

from delta_engine.accounting import (
    FiscalRuleAssessment,
    assess_hmt_fiscal_rules,
    verify_psnb_identity,
)
from delta_engine.schemas import (
    DeltaConfigBundle,
    TaxMeasureSpec,
    TaxPortfolioId,
    TaxPortfolioSpec,
)


def parse_tax_measures(cfg: DeltaConfigBundle) -> Dict[str, TaxMeasureSpec]:
    """Validate and index all tax measures from config/tax_packages_2026.yaml."""
    measures: Dict[str, TaxMeasureSpec] = {}
    for raw in cfg.tax_packages["tax_measures"]:
        spec = TaxMeasureSpec(**raw)
        if spec.measure_id in measures:
            raise ValueError(f"Duplicate measure_id detected: {spec.measure_id}")
        measures[spec.measure_id] = spec
    return measures


def validate_portfolio_no_double_counting(
    portfolio_id: str,
    measure_ids: Sequence[str],
    all_measures: Dict[str, TaxMeasureSpec],
) -> List[TaxMeasureSpec]:
    """Enforce Anti-Defect Rule #6: no tax_base_id may appear twice in a portfolio."""
    seen_measure_ids = set()
    seen_tax_bases: Dict[str, str] = {}
    selected: List[TaxMeasureSpec] = []

    for mid in measure_ids:
        if mid not in all_measures:
            raise KeyError(f"Portfolio '{portfolio_id}' references unknown tax measure '{mid}'.")
        if mid in seen_measure_ids:
            raise ValueError(f"Portfolio '{portfolio_id}' includes duplicate measure_id '{mid}'.")
        spec = all_measures[mid]
        if spec.tax_base_id in seen_tax_bases:
            raise ValueError(
                f"Anti-Defect Rule #6 violation in portfolio '{portfolio_id}': "
                f"tax_base_id '{spec.tax_base_id}' double-counted by "
                f"'{seen_tax_bases[spec.tax_base_id]}' and '{mid}'."
            )
        seen_measure_ids.add(mid)
        seen_tax_bases[spec.tax_base_id] = mid
        selected.append(spec)
    return selected


@dataclass(frozen=True)
class TaxFundingResult:
    portfolio_id: TaxPortfolioId
    portfolio_display_name: str
    selected_measures: List[TaxMeasureSpec]
    measures_table_df: pd.DataFrame
    rollout_10yr_df: pd.DataFrame
    mature_annual_tax_yield_bn: float
    year1_tax_yield_bn: float
    year5_tax_yield_bn: float
    track_b_hard_sunset_year: int
    track_b_total_bridge_issued_bn: float
    track_b_year4_plus_max_issuance_bn: float
    fiscal_rules: FiscalRuleAssessment


def compute_tax_yield_by_year(
    selected_measures: Sequence[TaxMeasureSpec],
    horizon_years: int = 50,
    yield_scale: float = 1.0,
) -> np.ndarray:
    """Compute annual net-of-behavioural-haircut tax revenue across Years 1..horizon."""
    annual = np.zeros(horizon_years, dtype=np.float64)
    for m in selected_measures:
        mature = m.mature_net_yield_bn * yield_scale
        for yr_idx in range(horizon_years):
            ramp = m.ramp_profile_10yr[yr_idx] if yr_idx < 10 else m.ramp_profile_10yr[-1]
            annual[yr_idx] += mature * ramp
    return annual


def run_tax_funding_engine(
    cfg: DeltaConfigBundle,
    pre_tax_pscbd_50yr_bn: np.ndarray,
    pre_tax_psni_50yr_bn: np.ndarray,
    f4_financial_assets_50yr_bn: np.ndarray,
    pbsa_asset_additions_50yr_bn: np.ndarray,
    portfolio_override: Optional[TaxPortfolioId] = None,
    tax_yield_scale: float = 1.0,
) -> TaxFundingResult:
    """Run RP-4 unified tax & Track A/B gilt financing ledger across a single Exchequer."""
    all_measures = parse_tax_measures(cfg)
    portfolio_id: TaxPortfolioId = (
        portfolio_override
        if portfolio_override is not None
        else cfg.scenarios["simulation_controls"]["active_tax_portfolio"]
    )
    port_raw = cfg.tax_packages["portfolios"][portfolio_id]
    port_spec = TaxPortfolioSpec(**port_raw)
    selected = validate_portfolio_no_double_counting(portfolio_id, port_spec.measures, all_measures)

    fin_rules = cfg.tax_packages["financing_rules"]
    sunset_year = int(fin_rules["track_b_hard_sunset_year"])  # Hard sunset Year 4
    track_b_cap = float(fin_rules["track_b_max_annual_cap_bn"])
    stability_yr = int(fin_rules["stability_rule_target_year"])
    gilt_r = cfg.valuation_rates.gilt_real_yield_10yr
    gdp_2026 = float(cfg.baselines["macro_and_rates"]["uk_nominal_gdp_2026_bn"]["value"])

    horizon = len(pre_tax_pscbd_50yr_bn)
    tax_yield_yr = compute_tax_yield_by_year(selected, horizon_years=horizon, yield_scale=tax_yield_scale)

    # Track A (PSNFL capital & F.4 gilts) and Track B (hard-sunsetting 3-yr transition bridge)
    track_b_stock = 0.0
    cum_psnfl_delta = 0.0
    rows: List[Dict[str, Any]] = []
    pscbd_by_yr: Dict[int, float] = {}
    psnfl_by_yr: Dict[int, float] = {}

    for yr_idx in range(horizon):
        yr = yr_idx + 1
        # Interest service on outstanding Track B transition gilts is charged directly to PSCBD
        track_b_interest_bn = track_b_stock * gilt_r
        pre_tax_pscbd = float(pre_tax_pscbd_50yr_bn[yr_idx]) + track_b_interest_bn
        tax_rev = float(tax_yield_yr[yr_idx])
        post_tax_pscbd = pre_tax_pscbd - tax_rev

        psni = float(pre_tax_psni_50yr_bn[yr_idx])
        post_tax_psnb = post_tax_pscbd + psni
        verify_psnb_identity(post_tax_pscbd, psni, post_tax_psnb)

        # Track A: Asset-backed PSNFL gilt issuance (capital formation + recoverable F.4 loan originations)
        f4_yr = float(f4_financial_assets_50yr_bn[yr_idx])
        track_a_issuance = max(0.0, psni) + max(0.0, f4_yr)

        # Track B: Hard-sunsetting 3-year transition gilt bridge (STRICTLY £0.00 from Year 4+)
        if yr < sunset_year:
            track_b_issuance = min(track_b_cap, max(0.0, post_tax_pscbd))
        else:
            track_b_issuance = 0.0
            # Retire Track B bridge stock smoothly out of post-Year-4 current budget surpluses
            if post_tax_pscbd < 0.0 and track_b_stock > 0.0:
                repay_b = min(track_b_stock, -post_tax_pscbd)
                track_b_stock -= repay_b

        track_b_stock += track_b_issuance

        # Incremental PSNFL = total debt issued (post_tax_psnb + F.4) minus financial assets (F.4)
        # Note: PBSA physical capital increases PSNB/PSNFL until amortised by rents; F.4 loans are PSNFL-neutral!
        pbsa_asset_add = float(pbsa_asset_additions_50yr_bn[yr_idx])
        # Under PSNFL, financial assets (F.4) offset gilts pound-for-pound; physical assets appear in PSNW
        psnfl_flow_delta = post_tax_psnb
        cum_psnfl_delta += psnfl_flow_delta

        pscbd_by_yr[yr] = post_tax_pscbd
        psnfl_by_yr[yr] = cum_psnfl_delta

        if yr <= 10:
            rows.append(
                {
                    "year": yr,
                    "pre_tax_pscbd_incl_bridge_int_bn": pre_tax_pscbd,
                    "tax_portfolio_yield_bn": tax_rev,
                    "post_tax_pscbd_bn": post_tax_pscbd,
                    "psni_bn": psni,
                    "post_tax_psnb_bn": post_tax_psnb,
                    "track_a_psnfl_gilts_bn": track_a_issuance,
                    "track_b_transition_bridge_bn": track_b_issuance,
                    "track_b_closing_stock_bn": track_b_stock,
                    "track_b_interest_bn": track_b_interest_bn,
                    "f4_financial_assets_bn": f4_yr,
                    "pbsa_physical_asset_add_bn": pbsa_asset_add,
                    "cumulative_psnfl_delta_bn": cum_psnfl_delta,
                }
            )

    rollout_10yr_df = pd.DataFrame(rows)

    # Assert hard sunset invariant in Year 4+
    yr4_plus_max = float(rollout_10yr_df.loc[rollout_10yr_df["year"] >= sunset_year, "track_b_transition_bridge_bn"].max())
    assert yr4_plus_max == 0.0, f"Track B hard sunset violated at Year {sunset_year}+: {yr4_plus_max}"

    measures_rows = [
        {
            "measure_id": m.measure_id,
            "tax_base_id": m.tax_base_id,
            "name": m.name,
            "static_yield_bn": m.static_yield_bn,
            "behavioural_haircut": m.behavioural_haircut,
            "mature_net_yield_bn": m.mature_net_yield_bn * tax_yield_scale,
            "year1_yield_bn": m.mature_net_yield_bn * m.ramp_profile_10yr[0] * tax_yield_scale,
            "basic_rate_it_impact": m.basic_rate_it_impact,
            "badge": m.badge,
        }
        for m in selected
    ]
    measures_df = pd.DataFrame(measures_rows)

    fiscal_rules = assess_hmt_fiscal_rules(
        pscbd_by_year=pscbd_by_yr,
        psnfl_stock_delta_by_year=psnfl_by_yr,
        nominal_gdp_2026_bn=gdp_2026,
        stability_target_year=stability_yr,
    )

    return TaxFundingResult(
        portfolio_id=portfolio_id,
        portfolio_display_name=port_spec.display_name,
        selected_measures=selected,
        measures_table_df=measures_df,
        rollout_10yr_df=rollout_10yr_df,
        mature_annual_tax_yield_bn=float(tax_yield_yr[-1]),
        year1_tax_yield_bn=float(tax_yield_yr[0]),
        year5_tax_yield_bn=float(tax_yield_yr[4]),
        track_b_hard_sunset_year=sunset_year,
        track_b_total_bridge_issued_bn=float(rollout_10yr_df["track_b_transition_bridge_bn"].sum()),
        track_b_year4_plus_max_issuance_bn=yr4_plus_max,
        fiscal_rules=fiscal_rules,
    )
