"""RP-1: Universal Credit & Essential Living Standards Framework (ELSF) Engine (v0.6.0).

Empirical Lock:
  - Component 1 Lifecycle Child Consumables Schedule (replaces legacy OECD child weights outright):
      * 5,350,000 paid-UC dependent children across verified DWP age bands:
        Ages 0-2 (14.4%, 770,400) @ £36.00/wk; Ages 3-10 (45.6%, 2,439,600) @ £27.00/wk;
        Ages 11-18 (40.0%, 2,140,000) @ £39.00/wk (365/7 weeks/yr = 52.142857).
      * Keeps ONS LCFS-verified 0.5 second-adult weight in Component 1 and modified OECD
        household scaling (oecd_eh) in Component 2 (19°C utilities and hot water).
  - Two-Tier Work Allowance (£450 Standard / £710 Non-Housing Protected Higher).
  - DWP £87.65bn Zero-Residual Perimeter Bridge (Table 2A):
      * Replaceable Ordinary Allowances: £42.80bn (SA £29.80bn + Child £13.00bn incl. £2.4bn 2CL abolition)
      * Status Quo Housing Element (UCHE): £26.20bn (Comp 5 Reformed Gross rebased symmetrically)
      * Retained Specialist & Eroding Protection: £18.65bn (Pure LCWRA £12.60bn + Carer £1.90bn = £14.50bn,
        Disabled Child £2.00bn, Childcare £0.80bn, Transitional Protection £1.35bn)
      * Unallocated Residual: £0.00bn (OBR Oct 2026 +£0.30bn -> £87.95bn documented memo)
  - August 2026 Empirical 36-Cell Strata Matrix (6 archetypes x 3 tenures x 2 RUC21):
      * Paid family-type shares: Single no children 52.0%, Couple no children 3.9%,
        Single with children 31.6%, Couple with children 12.5% (exact 44.1% with children, 16.4% couples).
      * Dependent children in paid UC households: 5,350,000 (1.81 per paid family with children).
      * Tenure shares: SRS 37.9%, PRS 24.4%, No-HE/Owner + Other 37.7% (35.8% No-HE + 1.9% Other).
      * ONS RUC21 Geography: 88.0% Urban / 12.0% Rural.
  - MHCLG EHS 2024-25 Ch. 2 Tenure-Specific EPC Vectors (SRS / PRS / Owner-NoHE) driving Comp 2.
  - Comp 4 Filtered Child School Bus Passes (Table 2B): 5-18 share 0.76, existing free bus exclusion
    0.278 -> 2,935,652 eligible passes (£0.94bn) & £9.48bn total Comp 4 (+ 5-15 sensitivity £9.36bn).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from delta_engine.accounting import (
    PublicEntityLeg,
    consolidate_intra_public_transfers,
    evaluate_guarantee_cash_flow,
    gilt_financing_discount_factors,
    green_book_stpr_discount_factors,
    ledger1_unverified_offset_credit,
    partition_loan_outlay_float,
    pes_frem_discount_factors,
)
from delta_engine.icr_core import (
    CohortICRResult,
    DatedCashEvent,
    SingleCaseLedgerResult,
    run_single_case_dated_ledger,
    simulate_icr_cohort,
)
from delta_engine.schemas import DeltaConfigBundle, PESIndexationBasis, decimal_pence


# ==============================================================================
# AUGUST 2026 EMPIRICAL 36-CELL STRATA MATRIX (6 ARCHETYPES x 3 TENURES x 2 RUC)
# ==============================================================================
# Exact empirical marginals across 6.70m paid UC households:
#   Single no children:   52.0%  (A1)
#   Couple no children:    3.9%  (A2)
#   Single with children: 31.6%  (A3 15.5% + A4 16.1%)
#   Couple with children: 12.5%  (A5  5.5% + A6  7.0%)
#   -> With children = 44.1% exact; Couples = 16.4% exact
#   -> Total dependent children = 5,350,000 exact (1.8106745 per paid family with children)

_MEAN_CHILDREN_PER_FAMILY = 5_350_000.0 / (6_700_000.0 * 0.441)
_A4_CHILDREN = (_MEAN_CHILDREN_PER_FAMILY * 0.316 - 0.155 * 1.0) / 0.161
_A6_CHILDREN = (_MEAN_CHILDREN_PER_FAMILY * 0.125 - 0.055 * 1.0) / 0.070

HOUSEHOLD_ARCHETYPES: Tuple[Dict[str, Any], ...] = (
    {
        "archetype_id": "A1_single_no_child",
        "label": "1. Single Adult, No Children",
        "share": 0.520,
        "adults": 1,
        "children_count": 0.0,
        "oecd_eh": 1.00,
        "floor_area_m2": 50.0,
    },
    {
        "archetype_id": "A2_couple_no_child",
        "label": "2. Couple, No Children",
        "share": 0.039,
        "adults": 2,
        "children_count": 0.0,
        "oecd_eh": 1.50,
        "floor_area_m2": 62.0,
    },
    {
        "archetype_id": "A3_lone_parent_1c",
        "label": "3. Lone Parent, 1 Child",
        "share": 0.155,
        "adults": 1,
        "children_count": 1.0,
        "oecd_eh": 1.30,
        "floor_area_m2": 72.0,
    },
    {
        "archetype_id": "A4_lone_parent_2plus",
        "label": "4. Lone Parent, 2+ Children",
        "share": 0.161,
        "adults": 1,
        "children_count": _A4_CHILDREN,
        "oecd_eh": 1.00 + 0.30 * (_A4_CHILDREN - 1.0) + 0.50 * 1.0,
        "floor_area_m2": 86.0,
    },
    {
        "archetype_id": "A5_couple_1c",
        "label": "5. Couple, 1 Child",
        "share": 0.055,
        "adults": 2,
        "children_count": 1.0,
        "oecd_eh": 1.80,
        "floor_area_m2": 82.0,
    },
    {
        "archetype_id": "A6_couple_2plus",
        "label": "6. Couple, 2+ Children",
        "share": 0.070,
        "adults": 2,
        "children_count": _A6_CHILDREN,
        "oecd_eh": 1.50 + 0.30 * (_A6_CHILDREN - 1.0) + 0.50 * 1.0,
        "floor_area_m2": 96.0,
    },
)

# Verified August 2026 DWP Paid UC Tenure Shares (SRS 37.9%, PRS 24.4%, No-HE/Owner 35.8% + Other 1.9% = 37.7%)
TENURE_SHARES: Dict[str, float] = {
    "Social_Rent": 0.379,
    "Private_Rent_PRS": 0.244,
    "Owner_NoHE_And_Other": 0.377,
}

# Verified ONS RUC21 Geography Shares (88.0% Urban / 12.0% Rural)
RUC_SHARES: Dict[str, float] = {
    "Urban": 0.880,
    "Rural": 0.120,
}


def build_uc_strata_matrix(total_households: int) -> pd.DataFrame:
    """Build the empirically anchored 36-cell (6 archetypes x 3 tenures x 2 RUC21) matrix."""
    rows: List[Dict[str, Any]] = []
    for arch in HOUSEHOLD_ARCHETYPES:
        for tenure, t_share in TENURE_SHARES.items():
            for ruc, r_share in RUC_SHARES.items():
                cell_share = float(arch["share"]) * t_share * r_share
                hhs = total_households * cell_share
                n_children = float(arch["children_count"])
                rows.append(
                    {
                        "cell_id": f"{arch['archetype_id']}__{tenure}__{ruc}",
                        "archetype_id": arch["archetype_id"],
                        "archetype_label": arch["label"],
                        "tenure": tenure,
                        "ruc": ruc,
                        "cell_share": cell_share,
                        "households": hhs,
                        "adults_per_hh": int(arch["adults"]),
                        "is_couple": int(arch["adults"]) == 2,
                        "children_per_hh": n_children,
                        "has_children": n_children > 0.0,
                        "oecd_eh": float(arch["oecd_eh"]),
                        "floor_area_m2": float(arch["floor_area_m2"]),
                        "evidence_badge": "C",
                    }
                )
    df = pd.DataFrame(rows)
    assert len(df) == 36, f"Expected 36 strata cells, got {len(df)}"
    assert abs(df["cell_share"].sum() - 1.0) < 1e-12
    return df


# ==============================================================================
# T19-01, T19-02, T19-03 EXACT PARITY HELPERS
# ==============================================================================

def reproduce_t19_01_historical_reconciliation() -> Dict[str, Decimal]:
    """Reproduce audited T19-01 historical UC reconciliation arithmetic exactly."""
    earlier_core = Decimal("30.9") + Decimal("16.9") + Decimal("6.4") + Decimal("8.8")
    earlier_ord_marginal = earlier_core - Decimal("34.0")
    earlier_ann_marginal = earlier_ord_marginal + Decimal("3.7") + Decimal("0.2") + Decimal("3.1")
    earlier_gross_less_comp = Decimal("106.7") - Decimal("70.7")
    earlier_specialist_net = Decimal("18.2") - Decimal("18.2")
    earlier_yr1_identified = Decimal("36.0") + Decimal("0.5") + Decimal("0.3")
    earlier_yr1_residual = Decimal("36.9") - earlier_yr1_identified

    revised_core = Decimal("34.0") + Decimal("16.9") + Decimal("6.4") + Decimal("8.8")
    revised_core_derivation = Decimal("34.03") + Decimal("16.86") + Decimal("6.36") + Decimal("8.83")
    revised_ord_marginal = revised_core - Decimal("34.0")
    revised_ann_marginal = revised_ord_marginal + Decimal("3.7") + Decimal("0.2") + Decimal("3.1")
    revised_gross_less_comp = Decimal("109.8") - Decimal("70.7")
    revised_yr1_identified = Decimal("39.1") + Decimal("0.5") + Decimal("0.4")

    basket_uplift = (
        Decimal("6") * Decimal("52") * Decimal("7200000") * Decimal("1.377")
        / Decimal("1000000000")
    )
    return {
        "earlier_core_subtotal": earlier_core,
        "earlier_ord_marginal": earlier_ord_marginal,
        "earlier_ann_marginal": earlier_ann_marginal,
        "earlier_gross_less_comp": earlier_gross_less_comp,
        "earlier_specialist_net": earlier_specialist_net,
        "earlier_yr1_identified": earlier_yr1_identified,
        "earlier_yr1_residual": earlier_yr1_residual,
        "revised_core_subtotal": revised_core,
        "revised_core_derivation": revised_core_derivation,
        "revised_ord_marginal": revised_ord_marginal,
        "revised_ann_marginal": revised_ann_marginal,
        "revised_gross_less_comp": revised_gross_less_comp,
        "revised_yr1_identified": revised_yr1_identified,
        "cross_vintage_basket_uplift": basket_uplift,
        "cross_vintage_revised_core": Decimal("63.0") + basket_uplift,
        "cross_vintage_revised_gross": Decimal("106.7") + basket_uplift,
        "cross_vintage_revised_marginal": Decimal("36.0") + basket_uplift,
    }


def evaluate_hh04_asset_finance_arms(
    installer_cost_gbp: Decimal = Decimal("300.00"),
    mixed_grant_gbp: Decimal = Decimal("200.00"),
    mixed_advance_gbp: Decimal = Decimal("100.00"),
    later_income_receipt_gbp: Decimal = Decimal("30.00"),
) -> Dict[str, Any]:
    """Reproduce T19-02 HH-04 two-arm household asset finance fixture via shared icr_core."""
    grant_arm: SingleCaseLedgerResult = run_single_case_dated_ledger(
        case_id="HH-04-grant",
        events=[
            DatedCashEvent(
                event_date=date(2026, 10, 5),
                event_type="grant",
                public_cash_gbp=-decimal_pence(installer_cost_gbp),
                debt_delta_gbp=Decimal("0.00"),
                note="All-grant installer payment",
            )
        ],
    )
    mixed_arm: SingleCaseLedgerResult = run_single_case_dated_ledger(
        case_id="HH-04-mixed",
        events=[
            DatedCashEvent(
                event_date=date(2026, 10, 5),
                event_type="grant",
                public_cash_gbp=-decimal_pence(mixed_grant_gbp),
                debt_delta_gbp=Decimal("0.00"),
                note="Mixed-finance grant leg",
            ),
            DatedCashEvent(
                event_date=date(2026, 10, 5),
                event_type="advance",
                public_cash_gbp=-decimal_pence(mixed_advance_gbp),
                debt_delta_gbp=decimal_pence(mixed_advance_gbp),
                note="Mixed-finance ICR advance leg",
            ),
            DatedCashEvent(
                event_date=date(2027, 12, 31),
                event_type="income_collection",
                public_cash_gbp=decimal_pence(later_income_receipt_gbp),
                debt_delta_gbp=-decimal_pence(later_income_receipt_gbp),
                note="Later income receipt",
            ),
        ],
    )
    cash_diff = decimal_pence(
        mixed_arm.cumulative_net_public_cash_gbp - grant_arm.cumulative_net_public_cash_gbp
    )
    return {
        "grant_arm": grant_arm,
        "mixed_arm": mixed_arm,
        "mixed_less_grant_net_cash_gbp": cash_diff,
    }


def evaluate_repair_sensitivity_t19_03(
    callout_gbp: float = 109.00,
    parts_on_success_gbp: float = 50.00,
    direct_replacement_gbp: float = 250.00,
    success_prob: float = 0.40,
) -> Dict[str, Decimal]:
    """Compute T19-03 right-to-repair route-cost sensitivity (books £0.00 cash)."""
    c = Decimal(str(callout_gbp))
    p_cost = Decimal(str(parts_on_success_gbp))
    r_cost = Decimal(str(direct_replacement_gbp))
    p = Decimal(str(success_prob))

    expected_immediate = decimal_pence(c + p * p_cost + (Decimal("1") - p) * r_cost)
    breakeven_prob = c / (r_cost - p_cost) if r_cost > p_cost else Decimal("1")
    return {
        "success_percent": (p * Decimal("100")).quantize(Decimal("1")),
        "expected_immediate_gbp": expected_immediate,
        "direct_invoice_gbp": decimal_pence(r_cost),
        "booked_cash_gbp": Decimal("0.00"),
        "breakeven_success_prob": breakeven_prob,
    }


def evaluate_hub_reward_interaction(
    ordinary_uc_monthly_gbp: Decimal = Decimal("424.90"),
    hub_reward_gbp: Decimal = Decimal("60.00"),
    taper_rate: Decimal = Decimal("0.55"),
    mode: str = "full_disregard",
) -> Dict[str, Decimal]:
    """Evaluate Employment Hub reward UC interaction (PUB-003 Alex test: £60 / £27 / £0)."""
    uc = decimal_pence(ordinary_uc_monthly_gbp)
    rew = decimal_pence(hub_reward_gbp)
    if mode == "full_disregard":
        uc_after = uc
    elif mode == "earnings_taper":
        uc_after = max(Decimal("0.00"), decimal_pence(uc - decimal_pence(rew * taper_rate)))
    elif mode == "pound_for_pound":
        uc_after = max(Decimal("0.00"), decimal_pence(uc - rew))
    else:
        raise ValueError(f"Unknown hub disregard mode: {mode}")
    total_avail = decimal_pence(uc_after + rew)
    net_gain = decimal_pence(total_avail - uc)
    return {
        "ordinary_uc_gbp": uc_after,
        "hub_cash_gbp": rew,
        "total_available_gbp": total_avail,
        "net_household_gain_gbp": net_gain,
    }


# ==============================================================================
# FIRST-PRINCIPLES APPLIANCE ICR COHORT (D018 NON-GRADUATE POPULATION)
# ==============================================================================

def simulate_appliance_icr_cohort(
    cfg: DeltaConfigBundle,
    n_sim: Optional[int] = None,
) -> CohortICRResult:
    """Simulate Component 6 Appliance ICR micro-loans via shared icr_core under PES (2025) 09 FReM."""
    levers = cfg.scenarios["uc_levers"]
    sim_ctrl = cfg.scenarios["simulation_controls"]
    n_borrowers = n_sim if n_sim is not None else int(sim_ctrl["n_appliance_borrowers_sim"])
    term_years = int(levers["comp6_appliance_icr_term_years"])
    mean_prin = float(levers["comp6_appliance_loan_mean_principal_gbp"])
    paye_rate = float(levers["comp6_appliance_icr_paye_rate"])
    threshold_2026 = float(levers["comp6_appliance_icr_threshold_gbp"])
    real_awe = float(cfg.baselines["macro_and_rates"]["real_awe_growth"]["value"])

    rng = np.random.default_rng(int(sim_ctrl["rng_seed"]) + 101)
    principals = np.clip(rng.normal(mean_prin, 45.0, size=n_borrowers), 150.0, 600.0)

    years = np.arange(1, term_years + 1, dtype=np.float64)
    u_i = rng.normal(-0.5 * 0.34**2, 0.34, size=(n_borrowers, 1))
    e_it = np.zeros((n_borrowers, term_years), dtype=np.float64)
    rho = 0.72
    sigma_e = 0.18
    e_it[:, 0] = rng.normal(0.0, sigma_e, size=n_borrowers)
    innov_sd = sigma_e * np.sqrt(1.0 - rho**2)
    for t in range(1, term_years):
        e_it[:, t] = rho * e_it[:, t - 1] + rng.normal(0.0, innov_sd, size=n_borrowers)

    base_wage = 22_800.0 * ((1.0 + 0.008) ** (years - 1.0))
    raw_earnings = base_wage.reshape(1, term_years) * np.exp(u_i + e_it)

    emp_prob_by_year = np.minimum(0.76, 0.38 + 0.11 * years)
    indiv_emp_scale = np.clip(np.exp(0.35 * u_i), 0.45, 1.25)
    emp_probs = np.clip(emp_prob_by_year.reshape(1, term_years) * indiv_emp_scale, 0.08, 0.92)
    employed = rng.uniform(0.0, 1.0, size=(n_borrowers, term_years)) < emp_probs
    earnings_matrix = raw_earnings * employed

    thresholds_real = threshold_2026 * ((1.0 + real_awe) ** (years - 1.0))
    indexation_basis: PESIndexationBasis = levers.get("comp6_appliance_indexation_basis", "nominal_0pct")
    cpi = cfg.valuation_rates.cpi_inflation_steady

    if indexation_basis == "nominal_0pct":
        cpi_vec = (1.0 + cpi) ** years
        earnings_sim = earnings_matrix * cpi_vec.reshape(1, term_years)
        thresholds_sim = thresholds_real * cpi_vec
        pes_disc = pes_frem_discount_factors(
            term_years, cfg.valuation_rates, indexation_basis="nominal_0pct", intrinsic_contractual_rate=0.0
        )
        stpr_disc = green_book_stpr_discount_factors(term_years, cfg.valuation_rates) / cpi_vec
        gilt_disc = gilt_financing_discount_factors(term_years, cfg.valuation_rates) / cpi_vec
    else:
        earnings_sim = earnings_matrix
        thresholds_sim = thresholds_real
        pes_disc = pes_frem_discount_factors(
            term_years, cfg.valuation_rates, indexation_basis="rpi_real", intrinsic_contractual_rate=0.0
        )
        stpr_disc = green_book_stpr_discount_factors(term_years, cfg.valuation_rates)
        gilt_disc = gilt_financing_discount_factors(term_years, cfg.valuation_rates)

    disc_map = {
        "pes_frem_budgeting": pes_disc,
        "social_cba_stpr_memo": stpr_disc,
        "gilt_financing": gilt_disc,
    }

    return simulate_icr_cohort(
        principals_gbp=principals,
        earnings_matrix_gbp=earnings_sim,
        thresholds_by_year_gbp=thresholds_sim,
        icr_marginal_rate=paye_rate,
        contractual_real_interest=0.0,
        discount_factors_by_basis=disc_map,
        writeoff_after_year=term_years,
        rng=rng,
    )


# ==============================================================================
# D041 NON-MONETISED TIME-POVERTY & CIVIC-CAPACITY STREAMS
# ==============================================================================

def compute_d041_time_streams(total_uc_households: float) -> pd.DataFrame:
    """Return the three D041 non-monetised, unaggregated civic/time-poverty streams."""
    scale = total_uc_households / 6_700_000.0
    rows = [
        {
            "stream_id": "D041-1_household_coping_hours",
            "stream_name": "Household Coping, Budgeting & Welfare Administration Time",
            "unit": "million_hours_per_year",
            "low_scenario": 420.0 * scale,
            "central_scenario": 980.0 * scale,
            "high_scenario": 1_650.0 * scale,
            "monetised_ledger1_credit_gbp_bn": 0.0,
            "evidence_badge": "E",
            "caveat": "Separate unaggregated series; subjective cognitive load tracked separately; no IQ claim.",
        },
        {
            "stream_id": "D041-2_charity_foodbank_hours",
            "stream_name": "Food Bank & Voluntary Sector Volunteer / Paid Staff Effort",
            "unit": "million_hours_per_year",
            "low_scenario": 1.2 * scale,
            "central_scenario": 3.5 * scale,
            "high_scenario": 6.8 * scale,
            "monetised_ledger1_credit_gbp_bn": 0.0,
            "evidence_badge": "E",
            "caveat": "Anchored to Trussell >7m volunteer-hour network benchmark; released hours redeploy to befriending/advice, not cash.",
        },
        {
            "stream_id": "D041-3_mp_constituency_casework_hours",
            "stream_name": "MPs & Constituency Office Welfare/Housing Casework Hours",
            "unit": "million_hours_per_year",
            "low_scenario": 0.45 * scale,
            "central_scenario": 1.15 * scale,
            "high_scenario": 2.10 * scale,
            "monetised_ledger1_credit_gbp_bn": 0.0,
            "evidence_badge": "E",
            "caveat": "Disaggregated MPs vs constituency staff hours; parliamentary capacity release is non-cashable.",
        },
    ]
    return pd.DataFrame(rows)


# ==============================================================================
# MASTER RP-1 UNIVERSAL CREDIT & ELSF SIMULATION ENGINE (v0.6.0)
# ==============================================================================

def _build_monthly_entitlement_table_2c(
    cfg: DeltaConfigBundle,
    epc_df: pd.DataFrame,
    mean_floor_m2: float,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Build Locked Table 2C (Parts A and B): Monthly Cash vs. Total Package Entitlement Comparison.

    Uses exact conversion factors: weekly x 365/84; annual / 12.
    Band C blended net utility cost is scaled dynamically by archetype floor area:
      (0.55 + 0.45 * floor_area_m2 / mean_floor_m2) / 12.
    """
    uc_base = cfg.baselines["universal_credit_baseline"]
    levers = cfg.scenarios["uc_levers"]

    wk_to_mo = 365.0 / 84.0
    wk_basket = float(levers["comp1_weekly_single_basket_gbp"])
    base_wk_basket = float(levers["comp1_weekly_single_basket_base_gbp"])
    basket_scale = wk_basket / base_wk_basket
    proc_disc = float(levers["comp1_delivery_procurement_discount"])
    second_adult_w = float(levers["comp1_second_adult_weight"])

    lc_bands = levers["comp1_lifecycle_child_bands"]
    rate_0_2 = float(lc_bands["ages_0_2"]["weekly_rate_gbp"]) * basket_scale
    rate_3_10 = float(lc_bands["ages_3_10"]["weekly_rate_gbp"]) * basket_scale
    rate_11_18 = float(lc_bands["ages_11_18"]["weekly_rate_gbp"]) * basket_scale

    def _child_comp1_mo(ages: Sequence[int]) -> float:
        total_wk = 0.0
        for age in ages:
            if age <= 2:
                total_wk += rate_0_2
            elif age <= 10:
                total_wk += rate_3_10
            else:
                total_wk += rate_11_18
        return total_wk * wk_to_mo * (1.0 - proc_disc)

    band_c_annual = float(epc_df.loc["C", "blended_total_net_gbp"])
    cloth_adult_annual = float(levers["comp3_clothing_adult_annual_gbp"])
    cloth_child_annual = float(levers["comp3_clothing_child_annual_gbp"])
    cloth_adult_mo = cloth_adult_annual / 12.0
    cloth_child_mo = cloth_child_annual / 12.0
    cloth_circular_cash_pp_mo = 200.0 / 12.0
    cloth_card_adult_mo = (cloth_adult_annual - 200.0) / 12.0
    cloth_card_child_mo = (cloth_child_annual - 200.0) / 12.0
    t_urban_mo = float(levers["comp4_transport_urban_annual_gbp"]) / 12.0
    t_rural_mo = float(levers["comp4_transport_rural_annual_gbp"]) / 12.0
    school_bus_mo = float(levers["comp4_school_bus_pass_child_annual_gbp"]) / 12.0
    hub_10_shifts_mo = min(
        float(levers["comp7_hub_monthly_reward_cap_gbp"]),
        10.0 * float(levers["comp7_hub_session_reward_gbp"]),
    )

    sa_single_u25 = float(uc_base["single_under25_standard_allowance_monthly"]["value"])
    sa_single_25p = float(uc_base["single_25plus_standard_allowance_monthly"]["value"])
    sa_couple_u25 = float(uc_base["couple_under25_standard_allowance_monthly"]["value"])
    sa_couple_25p = float(uc_base["couple_25plus_standard_allowance_monthly"]["value"])
    child_el = float(uc_base["child_element_monthly"]["value"])
    cap_loss = float(uc_base["benefit_cap_mean_monthly_loss_gbp"]["value"])

    archetypes_part_a = [
        ("Single adult, under 25", 1, (), 50.0, sa_single_u25),
        ("Single adult, 25+", 1, (), 50.0, sa_single_25p),
        ("Couple, both under 25", 2, (), 62.0, sa_couple_u25),
        ("Couple, 25+", 2, (), 62.0, sa_couple_25p),
        ("Single + 1 infant (age 0-2)", 1, (1,), 72.0, sa_single_25p + child_el),
        ("Single + 2 children (ages 1 and 7)", 1, (1, 7), 86.0, sa_single_25p + 2 * child_el),
        ("Single + 2 children (ages 7 and 12)", 1, (7, 12), 86.0, sa_single_25p + 2 * child_el),
        ("Single + 2 teens (ages 12 and 15)", 1, (12, 15), 86.0, sa_single_25p + 2 * child_el),
        ("Couple + 2 children (ages 7 and 12)", 2, (7, 12), 96.0, sa_couple_25p + 2 * child_el),
        ("Couple + 3 children (ages 2, 7 and 12, uncapped)", 2, (2, 7, 12), 104.0, sa_couple_25p + 3 * child_el),
        ("Couple + 3 children (ages 2, 7 and 12, Benefit-Capped)", 2, (2, 7, 12), 104.0, sa_couple_25p + 3 * child_el - cap_loss),
    ]

    rows_a: List[Dict[str, Any]] = []
    for label, adults, child_ages, floor_m2, cur_uc_mo in archetypes_part_a:
        n_ch = len(child_ages)
        n_school = sum(1 for a in child_ages if 5 <= a <= 18)
        adult_comp1_mo = wk_basket * (1.0 + second_adult_w * (adults - 1)) * wk_to_mo * (1.0 - proc_disc)
        comp1_mo = adult_comp1_mo + _child_comp1_mo(child_ages)
        comp2_mo = band_c_annual * (0.55 + 0.45 * (floor_m2 / mean_floor_m2)) / 12.0
        comp3_mo = adults * cloth_adult_mo + n_ch * cloth_child_mo
        comp3_circular_cash_mo = (adults + n_ch) * cloth_circular_cash_pp_mo
        comp3_card_mo = adults * cloth_card_adult_mo + n_ch * cloth_card_child_mo
        adult_trans_mult = 1.0 + 0.65 * (adults - 1)
        c4_urban_adult_mo = t_urban_mo * adult_trans_mult
        c4_rural_adult_mo = t_rural_mo * adult_trans_mult
        c4_child_pass_mo = n_school * school_bus_mo
        c4_urban_mo = c4_urban_adult_mo + c4_child_pass_mo
        c4_rural_mo = c4_rural_adult_mo + c4_child_pass_mo

        urb_cash_3b = comp1_mo + comp3_circular_cash_mo
        urb_cash_3c = comp1_mo + comp3_mo
        urb_direct_3b = comp2_mo + comp3_card_mo + c4_urban_mo
        urb_total = comp1_mo + comp2_mo + comp3_mo + c4_urban_mo
        rur_raw_cash = comp1_mo + comp3_circular_cash_mo + c4_rural_adult_mo
        rur_total = comp1_mo + comp2_mo + comp3_mo + c4_rural_mo

        rows_a.append(
            {
                "archetype": label,
                "current_uc_cash_mo": cur_uc_mo,
                "rp1_urban_cash_3b_mo": urb_cash_3b,
                "rp1_urban_cash_3c_mo": urb_cash_3c,
                "rp1_urban_direct_bills_card_pass_mo": urb_direct_3b,
                "rp1_urban_total_mo": urb_total,
                "rp1_urban_delta_mo": urb_total - cur_uc_mo,
                "rp1_rural_raw_cash_mo": rur_raw_cash,
                "rp1_rural_total_mo": rur_total,
                "rp1_rural_delta_mo": rur_total - cur_uc_mo,
                "rp1_urban_cash_10_hub_shifts_mo": urb_cash_3b + hub_10_shifts_mo,
                "rp1_urban_total_10_hub_shifts_mo": urb_total + hub_10_shifts_mo,
            }
        )
    part_a_df = pd.DataFrame(rows_a)

    # Part B: In-Work Archetypes @ 2026/27 PAYE & 55% Sequential Taper
    pa_gbp = float(uc_base["paye_personal_allowance_2026_gbp"]["value"])
    it_rate = float(uc_base["paye_basic_it_rate"]["value"])
    nic_rate = float(uc_base["paye_employee_nic_rate"]["value"])
    taper = float(uc_base["taper_rate"]["value"])
    sq_wa_with_he = float(uc_base["work_allowance_with_housing_monthly"]["value"])
    sq_wa_no_he = float(uc_base["work_allowance_no_housing_monthly"]["value"])
    rp1_wa_std = float(levers["work_allowance_standard_monthly_gbp"])
    rp1_wa_high = float(levers["work_allowance_protected_higher_monthly_gbp"])

    def _net_pay_mo(gross_yr: float) -> float:
        taxable = max(0.0, gross_yr - pa_gbp)
        return (gross_yr - taxable * (it_rate + nic_rate)) / 12.0

    # Lookup corresponding out-of-work Urban Total Mandatory Values from Part A
    single_25_rp1_mo = float(part_a_df.loc[part_a_df["archetype"] == "Single adult, 25+", "rp1_urban_total_mo"].iloc[0])
    c2_7_12_rp1_mo = float(part_a_df.loc[part_a_df["archetype"] == "Couple + 2 children (ages 7 and 12)", "rp1_urban_total_mo"].iloc[0])

    # Component 5 Central CTR (English Band C: £120/mo single 25% discount; £160/mo couple/family)
    # and GB caseload-mean live 34th-percentile LHA uplift (+£24/mo on PRS rows)
    prs_lha_uplift_mo = 24.0
    archetypes_part_b = [
        ("Single 25+, FT NLW (£24,500/yr, PRS £750 to £774/mo LHA)", 24_500.0, sa_single_25p, single_25_rp1_mo, 750.0, 750.0 + prs_lha_uplift_mo, 120.0, 0.0, rp1_wa_std),
        ("Couple + 2 children (7 and 12), FT NLW (£24,500/yr, PRS £950 to £974/mo LHA)", 24_500.0, sa_couple_25p + 2 * child_el, c2_7_12_rp1_mo, 950.0, 950.0 + prs_lha_uplift_mo, 160.0, sq_wa_with_he, rp1_wa_std),
        ("Couple + 2 children (7 and 12), £32,000/yr (PRS Profile 5, £950 to £974/mo LHA)", 32_000.0, sa_couple_25p + 2 * child_el, c2_7_12_rp1_mo, 950.0, 950.0 + prs_lha_uplift_mo, 160.0, sq_wa_with_he, rp1_wa_std),
        ("Couple + 2 children (7 and 12), FT NLW (£24,500/yr, Homeowner No Housing Element)", 24_500.0, sa_couple_25p + 2 * child_el, c2_7_12_rp1_mo, 0.0, 0.0, 160.0, sq_wa_no_he, rp1_wa_high),
    ]

    rows_b: List[Dict[str, Any]] = []
    for label, gross_yr, sq_core_mo, rp1_core_mo, sq_housing_mo, rp1_housing_mo, ctr_mo, sq_wa, rp1_wa in archetypes_part_b:
        net_pay = _net_pay_mo(gross_yr)
        sq_ded = max(0.0, net_pay - sq_wa) * taper
        rp1_ded = max(0.0, net_pay - rp1_wa) * taper
        sq_uc = max(0.0, (sq_core_mo + sq_housing_mo) - sq_ded)
        # Legacy English local CTR benchmark: 20% minimum-payment floor (max 80% of Band C)
        # less 20% municipal taper on total assessed net income (net pay + UC) above applicable threshold.
        sq_local_ctr = max(0.0, 0.80 * ctr_mo - 0.20 * max(0.0, (net_pay + sq_uc) - sq_core_mo))
        sq_award = sq_uc + sq_local_ctr
        # RP-1 unified assessment integrates 100% Band C Central CTR + live 34th-pct LHA under single 55% taper
        rp1_ent = max(0.0, (rp1_core_mo + rp1_housing_mo + ctr_mo) - rp1_ded)
        rows_b.append(
            {
                "archetype": label,
                "net_pay_mo": net_pay,
                "sq_work_allowance_mo": sq_wa,
                "rp1_work_allowance_mo": rp1_wa,
                "sq_local_ctr_mo": sq_local_ctr,
                "rp1_central_ctr_mo": ctr_mo,
                "sq_uc_award_mo": sq_award,
                "rp1_net_entitlement_mo": rp1_ent,
                "net_monthly_gain_mo": rp1_ent - sq_award,
                "sq_total_income_mo": net_pay + sq_award,
                "rp1_total_income_mo": net_pay + rp1_ent,
            }
        )
    part_b_df = pd.DataFrame(rows_b)
    return part_a_df, part_b_df


@dataclass(frozen=True)
class UCLivingStandardsResult:
    strata_df: pd.DataFrame
    epc_matrix_df: pd.DataFrame
    components_df: pd.DataFrame
    dwp_perimeter_bridge_df: pd.DataFrame
    comp4_transport_audit_df: pd.DataFrame
    lifecycle_child_schedule_df: pd.DataFrame
    table_2c_part_a_df: pd.DataFrame
    table_2c_part_b_df: pd.DataFrame
    d041_streams_df: pd.DataFrame
    appliance_icr: CohortICRResult
    repair_sensitivity: Dict[str, Decimal]
    hh04_arms: Dict[str, Any]
    ctr_consolidation: Dict[str, Decimal]
    deposit_guarantee: Dict[str, Decimal]
    total_households: int
    households_with_children: float
    total_dependent_children: float
    comp1_adult_subtotal_bn: float
    comp1_child_subtotal_bn: float
    comp1_total_bn: float
    comp1_legacy_oecd_comparator_bn: float
    comp1_child_effective_vat_rate: float
    work_allowance_standard_monthly_gbp: float
    work_allowance_protected_higher_monthly_gbp: float
    comp4_eligible_5_18_passes: float
    comp4_total_outlay_bn: float
    comp4_5_15_sensitivity_total_bn: float
    dwp_unallocated_residual_bn: float
    dwp_autumn_2026_implied_memo_bn: float
    gross_reformed_recurrent_bn: float
    status_quo_replaced_comparator_bn: float
    net_marginal_recurrent_pscbd_bn: float
    gross_capital_and_lending_bn: float
    net_marginal_psni_bn: float
    f4_financial_assets_bn: float
    net_marginal_psnb_bn: float
    unverified_offsets_credited_bn: float
    memo_mechanical_vat_net_drag_bn: float
    hub_d037_residual_travel_bn: float
    prs_landlord_penalty_clawback_bn: float


def run_uc_living_standards(
    cfg: DeltaConfigBundle,
    n_appliance_sim: Optional[int] = None,
) -> UCLivingStandardsResult:
    """Run the full RP-1 Universal Credit & ELSF engine dynamically from config."""
    uc_base = cfg.baselines["universal_credit_baseline"]
    levers = cfg.scenarios["uc_levers"]
    ons_mode = cfg.scenarios["simulation_controls"]["ons_loan_classification_mode"]

    paid_hhs = int(uc_base["paid_uc_households"]["value"])
    nil_hhs = int(uc_base["nil_award_uc_households"]["value"])
    total_hhs = paid_hhs + (nil_hhs if bool(levers["include_nil_award_households"]) else 0)
    caseload_scale = total_hhs / float(paid_hhs)

    strata = build_uc_strata_matrix(total_hhs)

    # --- Component 1: Food, Personal Care and Cleaning (Lifecycle Child Consumables Schedule) ---
    # Replaces legacy v0.5.2 modified OECD child weights (0.3 / 0.5) outright as sole lead baseline.
    # Preserves ONS LCFS-verified 0.5 second-adult weight in Component 1 and modified OECD oecd_eh in Component 2.
    wk_basket = float(levers["comp1_weekly_single_basket_gbp"])
    base_wk_basket = float(levers["comp1_weekly_single_basket_base_gbp"])
    basket_scale = wk_basket / base_wk_basket
    weeks_per_yr = float(levers["comp1_weeks_per_year"])  # Exact 365 / 7 = 52.142857...
    second_adult_w = float(levers["comp1_second_adult_weight"])  # 0.50
    proc_disc = float(levers["comp1_delivery_procurement_discount"])

    age_shares = uc_base["child_age_band_shares_paid_uc"]
    s_0_2 = float(age_shares["ages_0_2"])
    s_3_10 = float(age_shares["ages_3_10"])
    s_11_18 = float(age_shares["ages_11_18"])
    assert abs((s_0_2 + s_3_10 + s_11_18) - 1.0) < 1e-12, "Child age-band shares must sum identically to 1.000"

    lc_bands = levers["comp1_lifecycle_child_bands"]
    band_specs = [
        ("ages_0_2", s_0_2),
        ("ages_3_10", s_3_10),
        ("ages_11_18", s_11_18),
    ]
    total_children_check = float((strata["households"] * strata["children_per_hh"]).sum())
    lc_rows: List[Dict[str, Any]] = []
    blended_child_wk_gbp = 0.0
    blended_child_vat_std_wk_gbp = 0.0
    for band_key, b_share in band_specs:
        b = lc_bands[band_key]
        b_wk = float(b["weekly_rate_gbp"]) * basket_scale
        b_vat_std_wk = float(b["vat_standard_rated_gbp"]) * basket_scale
        b_children = total_children_check * b_share
        b_outlay_bn = b_children * b_wk * weeks_per_yr * (1.0 - proc_disc) / 1e9
        blended_child_wk_gbp += b_share * b_wk
        blended_child_vat_std_wk_gbp += b_share * b_vat_std_wk
        lc_rows.append(
            {
                "band_id": band_key,
                "label": str(b["label"]),
                "share": b_share,
                "children_count": b_children,
                "weekly_rate_gbp": b_wk,
                "vat_standard_rated_wk_gbp": b_vat_std_wk,
                "annual_outlay_bn": b_outlay_bn,
            }
        )
    lifecycle_child_schedule_df = pd.DataFrame(lc_rows)
    # Exact VAT-inclusive effective VAT rate on Lifecycle Child Consumables (20/120 on standard-rated lines; 0% on food/formula/nappies/menstrual)
    child_eff_vat_rate = (20.0 / 120.0) * (blended_child_vat_std_wk_gbp / blended_child_wk_gbp) if blended_child_wk_gbp > 0 else 0.0

    strata["comp1_adult_per_hh_gbp"] = (
        wk_basket * weeks_per_yr * (1.0 + second_adult_w * (strata["adults_per_hh"] - 1)) * (1.0 - proc_disc)
    )
    strata["comp1_child_per_hh_gbp"] = (
        blended_child_wk_gbp * weeks_per_yr * strata["children_per_hh"] * (1.0 - proc_disc)
    )
    strata["comp1_annual_per_hh_gbp"] = strata["comp1_adult_per_hh_gbp"] + strata["comp1_child_per_hh_gbp"]
    strata["comp1_outlay_bn"] = strata["comp1_annual_per_hh_gbp"] * strata["households"] / 1e9
    comp1_adult_bn = float((strata["comp1_adult_per_hh_gbp"] * strata["households"]).sum() / 1e9)
    comp1_child_bn = float((strata["comp1_child_per_hh_gbp"] * strata["households"]).sum() / 1e9)
    comp1_core_bn = comp1_adult_bn + comp1_child_bn
    comp1_legacy_oecd_bn = float((wk_basket * 52.0 * strata["oecd_eh"] * (1.0 - proc_disc) * strata["households"]).sum() / 1e9)
    comp1_lifecycle_delta_bn = comp1_core_bn - comp1_legacy_oecd_bn
    dhsc_transfer_bn = float(levers["dhsc_pharmacy_maternity_transfer_bn"])

    # --- Component 2: 19°C EHS 2024-25 Tenure-Specific EPC Thermal Physics ---
    epc_kwh_m2 = uc_base["epc_thermal_kwh_per_m2"]
    tenure_epc_weights: Dict[str, Dict[str, float]] = uc_base["ehs_2024_25_tenure_epc_weights"]
    temp_c = float(levers["comp2_target_temp_c"])
    temp_factor = max(0.5, 1.0 + 0.07 * (temp_c - 19.0))
    tariff_mult = float(levers["comp2_tariff_multiplier"])
    ccs_mult = float(levers["comp2_ccs_energy_multiplier"])
    rebound = float(levers["comp2_comfort_rebound_epc_dg"])

    elec_rate = float(uc_base["ofgem_elec_unit_rate_gbp_kwh"]["value"]) * tariff_mult
    elec_sc = float(uc_base["ofgem_elec_standing_charge_gbp_yr"]["value"]) * tariff_mult
    gas_rate = float(uc_base["ofgem_gas_unit_rate_gbp_kwh"]["value"]) * tariff_mult
    gas_sc = float(uc_base["ofgem_gas_standing_charge_gbp_yr"]["value"]) * tariff_mult
    water_gbp = float(uc_base["water_annual_mean_gbp"]["value"])
    digital_gbp = float(uc_base["digital_social_tariff_annual_gbp"]["value"])

    mean_floor_m2 = float(np.sum(strata["cell_share"] * strata["floor_area_m2"]))
    occupancy = 0.92
    dual_fuel_share = 0.82
    gas_eff = 0.86
    elec_cop = 1.45
    baseload_elec_kwh = 2_850.0

    # Compute caseload-blended EPC stock weight from verified tenure-specific EHS 2024-25 vectors
    blended_epc_weights: Dict[str, float] = {}
    for band in ("A", "B", "C", "D", "E", "F", "G"):
        blended_epc_weights[band] = sum(
            TENURE_SHARES[t_name] * float(tenure_epc_weights[t_name][band])
            for t_name in TENURE_SHARES
        )

    epc_rows: List[Dict[str, Any]] = []
    for band in ("A", "B", "C", "D", "E", "F", "G"):
        kwh_m2 = float(epc_kwh_m2[band])
        reb_mult = (1.0 + rebound) if band in ("D", "E", "F", "G") else 1.0
        useful_heat = mean_floor_m2 * kwh_m2 * occupancy * temp_factor * reb_mult

        df_gas_kwh = useful_heat / gas_eff
        df_energy_gross = df_gas_kwh * gas_rate + baseload_elec_kwh * elec_rate + gas_sc + elec_sc
        df_net = df_energy_gross * ccs_mult + water_gbp + digital_gbp

        eo_heat_kwh = useful_heat / elec_cop
        eo_energy_gross = (eo_heat_kwh + baseload_elec_kwh) * elec_rate + elec_sc
        eo_net = eo_energy_gross * ccs_mult + water_gbp + digital_gbp

        blended_net = dual_fuel_share * df_net + (1.0 - dual_fuel_share) * eo_net
        blended_kwh = (
            dual_fuel_share * (df_gas_kwh + baseload_elec_kwh)
            + (1.0 - dual_fuel_share) * (eo_heat_kwh + baseload_elec_kwh)
        )
        epc_rows.append(
            {
                "epc_band": band,
                "srs_weight": float(tenure_epc_weights["Social_Rent"][band]),
                "prs_weight": float(tenure_epc_weights["Private_Rent_PRS"][band]),
                "owner_nohe_weight": float(tenure_epc_weights["Owner_NoHE_And_Other"][band]),
                "blended_stock_weight": blended_epc_weights[band],
                "thermal_kwh_per_m2": kwh_m2,
                "blended_meter_kwh": blended_kwh,
                "df_total_net_gbp": df_net,
                "eo_total_net_gbp": eo_net,
                "blended_total_net_gbp": blended_net,
            }
        )
    epc_df = pd.DataFrame(epc_rows).set_index("epc_band")
    band_c_net = float(epc_df.loc["C", "blended_total_net_gbp"])
    epc_df["prs_landlord_penalty_gbp"] = [
        max(0.0, float(epc_df.loc[b, "blended_total_net_gbp"]) - band_c_net)
        if b in ("D", "E", "F", "G")
        else 0.0
        for b in epc_df.index
    ]

    # Tenure-specific weighted utility cost per household (EHS 2024-25 Ch. 2)
    weighted_util_by_tenure: Dict[str, float] = {}
    for t_name, vec in tenure_epc_weights.items():
        weighted_util_by_tenure[t_name] = sum(
            float(vec[b]) * float(epc_df.loc[b, "blended_total_net_gbp"])
            for b in ("A", "B", "C", "D", "E", "F", "G")
        )
    prs_weighted_penalty_gbp = sum(
        float(tenure_epc_weights["Private_Rent_PRS"][b]) * float(epc_df.loc[b, "prs_landlord_penalty_gbp"])
        for b in ("A", "B", "C", "D", "E", "F", "G")
    )

    strata["tenure_epc_base_util_gbp"] = strata["tenure"].map(weighted_util_by_tenure)
    strata["comp2_annual_per_hh_gbp"] = strata["tenure_epc_base_util_gbp"] * (
        0.55 + 0.45 * (strata["floor_area_m2"] / mean_floor_m2)
    )
    strata["comp2_outlay_bn"] = strata["comp2_annual_per_hh_gbp"] * strata["households"] / 1e9
    comp2_gross_bn = float(strata["comp2_outlay_bn"].sum())

    prs_households = float(strata.loc[strata["tenure"] == "Private_Rent_PRS", "households"].sum())
    if bool(levers["comp2_prs_landlord_penalty_active"]):
        prs_clawback_bn = (
            prs_households
            * prs_weighted_penalty_gbp
            * float(levers["comp2_prs_landlord_clawback_realisation"])
            / 1e9
        )
    else:
        prs_clawback_bn = 0.0
    comp2_net_exchequer_bn = comp2_gross_bn - prs_clawback_bn

    # --- Component 3: Hybrid Circular Clothing ---
    cloth_adult = float(levers["comp3_clothing_adult_annual_gbp"])
    cloth_child = float(levers["comp3_clothing_child_annual_gbp"])
    strata["comp3_annual_per_hh_gbp"] = (
        strata["adults_per_hh"] * cloth_adult + strata["children_per_hh"] * cloth_child
    )
    strata["comp3_outlay_bn"] = strata["comp3_annual_per_hh_gbp"] * strata["households"] / 1e9
    comp3_bn = float(strata["comp3_outlay_bn"].sum())

    # --- Component 4: Geographically Responsive RUC21 Transport & Filtered Child School Bus Passes ---
    t_urban = float(levers["comp4_transport_urban_annual_gbp"])
    t_rural = float(levers["comp4_transport_rural_annual_gbp"])
    school_bus = float(levers["comp4_school_bus_pass_child_annual_gbp"])
    age_5_18_share = float(levers["comp4_child_school_age_5_18_share"])
    age_5_15_share = float(levers["comp4_child_school_age_5_15_share"])
    existing_free_excl = float(levers["comp4_child_existing_free_bus_exclusion_share"])
    eligible_pass_factor = age_5_18_share * (1.0 - existing_free_excl)

    adult_transport = np.where(strata["ruc"] == "Rural", t_rural, t_urban)
    adult_mult = 1.0 + 0.65 * (strata["adults_per_hh"] - 1)
    strata["comp4_adult_per_hh_gbp"] = adult_transport * adult_mult
    strata["comp4_child_per_hh_gbp"] = strata["children_per_hh"] * eligible_pass_factor * school_bus
    strata["comp4_annual_per_hh_gbp"] = strata["comp4_adult_per_hh_gbp"] + strata["comp4_child_per_hh_gbp"]
    strata["comp4_outlay_bn"] = strata["comp4_annual_per_hh_gbp"] * strata["households"] / 1e9
    comp4_bn = float(strata["comp4_outlay_bn"].sum())

    urb_mask = strata["ruc"] == "Urban"
    rur_mask = strata["ruc"] == "Rural"
    c4_urban_primary_bn = float((strata.loc[urb_mask, "households"] * t_urban).sum()) / 1e9
    c4_urban_second_adult_bn = float(
        (strata.loc[urb_mask, "households"] * 0.65 * (strata.loc[urb_mask, "adults_per_hh"] - 1) * t_urban).sum()
    ) / 1e9
    c4_rural_primary_bn = float((strata.loc[rur_mask, "households"] * t_rural).sum()) / 1e9
    c4_rural_second_adult_bn = float(
        (strata.loc[rur_mask, "households"] * 0.65 * (strata.loc[rur_mask, "adults_per_hh"] - 1) * t_rural).sum()
    ) / 1e9

    total_children = float((strata["households"] * strata["children_per_hh"]).sum())
    eligible_5_18_passes = total_children * eligible_pass_factor
    c4_school_bus_bn = eligible_5_18_passes * school_bus / 1e9

    eligible_5_15_passes = total_children * age_5_15_share * (1.0 - existing_free_excl)
    c4_5_15_total_bn = (
        c4_urban_primary_bn
        + c4_urban_second_adult_bn
        + c4_rural_primary_bn
        + c4_rural_second_adult_bn
        + (eligible_5_15_passes * school_bus / 1e9)
    )
    assert abs(
        (c4_urban_primary_bn + c4_urban_second_adult_bn + c4_rural_primary_bn + c4_rural_second_adult_bn + c4_school_bus_bn)
        - comp4_bn
    ) < 1e-9

    comp4_transport_audit_df = pd.DataFrame(
        [
            {
                "sub_component": "Urban Households — Primary Adult Multi-Modal Pass (£1,080/yr; 88% RUC21)",
                "households_or_children": float(strata.loc[urb_mask, "households"].sum()),
                "unit_rate_gbp_yr": t_urban,
                "outlay_bn": c4_urban_primary_bn,
                "share_of_comp4_pct": 100.0 * c4_urban_primary_bn / comp4_bn,
            },
            {
                "sub_component": "Urban Households — Second Adult Mobility Weighting (0.65x; 16.4% couples)",
                "households_or_children": float(
                    (strata.loc[urb_mask, "households"] * (strata.loc[urb_mask, "adults_per_hh"] - 1)).sum()
                ),
                "unit_rate_gbp_yr": t_urban * 0.65,
                "outlay_bn": c4_urban_second_adult_bn,
                "share_of_comp4_pct": 100.0 * c4_urban_second_adult_bn / comp4_bn,
            },
            {
                "sub_component": "Rural Households — Primary Adult Geographically Responsive Package (£1,680/yr; 12% RUC21)",
                "households_or_children": float(strata.loc[rur_mask, "households"].sum()),
                "unit_rate_gbp_yr": t_rural,
                "outlay_bn": c4_rural_primary_bn,
                "share_of_comp4_pct": 100.0 * c4_rural_primary_bn / comp4_bn,
            },
            {
                "sub_component": "Rural Households — Second Adult Mobility Weighting (0.65x; 16.4% couples)",
                "households_or_children": float(
                    (strata.loc[rur_mask, "households"] * (strata.loc[rur_mask, "adults_per_hh"] - 1)).sum()
                ),
                "unit_rate_gbp_yr": t_rural * 0.65,
                "outlay_bn": c4_rural_second_adult_bn,
                "share_of_comp4_pct": 100.0 * c4_rural_second_adult_bn / comp4_bn,
            },
            {
                "sub_component": "Filtered Child School Bus Passes Ages 5-18 (76% age x 72.2% net of Zip/U22/OurPass)",
                "households_or_children": eligible_5_18_passes,
                "unit_rate_gbp_yr": school_bus,
                "outlay_bn": c4_school_bus_bn,
                "share_of_comp4_pct": 100.0 * c4_school_bus_bn / comp4_bn,
            },
            {
                "sub_component": f"TOTAL Comp 4 Transport (5-18 lead = £{comp4_bn:.2f}bn; 5-15 sensitivity = £{c4_5_15_total_bn:.2f}bn)",
                "households_or_children": float(total_hhs),
                "unit_rate_gbp_yr": comp4_bn * 1e9 / float(total_hhs),
                "outlay_bn": comp4_bn,
                "share_of_comp4_pct": 100.0,
            },
        ]
    )

    # --- Component 5: Housing Security (Symmetrically rebased on £26.20bn UCHE), CTR & Deposits ---
    lha_uplift_bn = float(levers["comp5_lha_percentile_uplift_bn"]) * caseload_scale
    social_hhs = float(strata.loc[strata["tenure"] == "Social_Rent", "households"].sum())
    spare_room_bn = (
        (social_hhs * 0.14 * float(levers["comp5_spare_room_net_cost_per_affected_gbp"]) / 1e9)
        if bool(levers["comp5_remove_spare_room_subsidy"])
        else 0.0
    )
    ctr_grant_bn = float(levers["comp5_ctr_harmonisation_central_grant_bn"]) * caseload_scale
    ctr_consolidation = consolidate_intra_public_transfers(
        [
            PublicEntityLeg("central_government_mhclg", Decimal(f"{-ctr_grant_bn * 1000:.2f}"), is_intra_public=True),
            PublicEntityLeg("local_authorities_gb", Decimal(f"{ctr_grant_bn * 1000:.2f}"), is_intra_public=True),
        ]
    )
    ctr_net_relief_bn = float(levers["comp5_ctr_net_household_relief_bn"]) * caseload_scale

    dep_comm_bn = float(levers["comp5_deposit_guarantee_commitments_bn"]) * caseload_scale
    dep_call_rate = float(levers["comp5_deposit_guarantee_call_rate"])
    deposit_guarantee = evaluate_guarantee_cash_flow(
        commitment_gbp=Decimal(f"{dep_comm_bn * 1000:.2f}"),
        called_gbp=Decimal(f"{dep_comm_bn * dep_call_rate * 1000:.2f}"),
    )
    dep_called_cash_bn = dep_comm_bn * dep_call_rate

    housing_unchanged_base_bn = float(uc_base["status_quo_housing_element_bn"]["value"]) * caseload_scale
    comp5_marginal_bn = lha_uplift_bn + spare_room_bn + ctr_net_relief_bn + dep_called_cash_bn
    comp5_gross_bn = housing_unchanged_base_bn + comp5_marginal_bn

    # --- Component 6: Household Asset Resilience / Right-to-Repair & Appliance ICR ---
    repair_sens = evaluate_repair_sensitivity_t19_03(
        callout_gbp=float(levers["comp6_repair_callout_gbp"]),
        parts_on_success_gbp=float(levers["comp6_repair_parts_gbp"]),
        direct_replacement_gbp=float(levers["comp6_direct_replacement_gbp"]),
        success_prob=float(levers["comp6_repair_success_prob"]),
    )
    hh04_arms = evaluate_hh04_asset_finance_arms()
    appliance_icr = simulate_appliance_icr_cohort(cfg, n_sim=n_appliance_sim)

    incidents = float(levers["comp6_annual_appliance_incidents"]) * caseload_scale
    grant_share = float(levers["comp6_grant_share"])
    effective_unit_cost = min(float(repair_sens["expected_immediate_gbp"]), float(repair_sens["direct_invoice_gbp"]))
    comp6_grant_bn = incidents * grant_share * effective_unit_cost / 1e9
    comp6_icr_gross_bn = (
        incidents * (1.0 - grant_share) * float(levers["comp6_appliance_loan_mean_principal_gbp"]) / 1e9
    )
    app_f4_bn, app_d99_bn = partition_loan_outlay_float(
        gross_outlay_bn=comp6_icr_gross_bn,
        mode=ons_mode,
        expected_pv_recovery_rate=appliance_icr.pv_recovery_rate_by_basis["pes_frem_budgeting"],
    )

    # --- Component 7: Flexible Voluntary Employment Hubs + D037 Residual Travel ---
    hub_participants = float(levers["comp7_hub_annual_participants"]) * caseload_scale
    hub_reward = float(levers["comp7_hub_session_reward_gbp"])
    hub_monthly_cap = float(levers["comp7_hub_monthly_reward_cap_gbp"])
    hub_sessions = float(levers["comp7_hub_avg_sessions_per_year"])
    annual_reward_per_participant = min(12.0 * hub_monthly_cap, hub_sessions * hub_reward)
    gross_hub_rewards_bn = hub_participants * annual_reward_per_participant / 1e9

    # Apply UC disregard treatment so `comp7_hub_uc_disregard_mode` actively drives net Exchequer cost
    disregard_mode = str(levers["comp7_hub_uc_disregard_mode"])
    taper_rate = float(uc_base["taper_rate"]["value"])
    if disregard_mode == "full_disregard":
        retention_factor = 1.0
    elif disregard_mode == "earnings_taper":
        retention_factor = 1.0 - taper_rate  # 45% retained net Exchequer cost after 55% UC clawback
    elif disregard_mode == "pound_for_pound":
        retention_factor = 0.0
    else:
        raise ValueError(f"Unknown comp7_hub_uc_disregard_mode: {disregard_mode}")
    comp7_rewards_bn = gross_hub_rewards_bn * retention_factor

    residual_travel_share = 1.0 - float(levers["comp7_hub_existing_pass_coverage_share"])
    in_person_share = float(levers["comp7_hub_in_person_share"])
    fare_per_session = float(levers["comp7_hub_gross_fare_per_session_gbp"])
    comp7_d037_travel_bn = (
        hub_participants * hub_sessions * in_person_share * fare_per_session * residual_travel_share / 1e9
    )
    comp7_opex_bn = float(levers["comp7_hub_estate_opex_bn"])
    comp7_capex_yr1_4_bn = float(levers["comp7_hub_retrofit_capex_yr1_4_bn"])
    comp7_recurrent_bn = comp7_rewards_bn + comp7_d037_travel_bn + comp7_opex_bn

    # --- Specialist & Eroding Protection (Symmetrically Carried Outside Ordinary Base) ---
    pure_lcwra_bn = float(uc_base["status_quo_pure_lcwra_bn"]["value"]) * caseload_scale
    carer_bn = float(uc_base["status_quo_carer_element_bn"]["value"]) * caseload_scale
    specialist_lcwra_carer_bn = pure_lcwra_bn + carer_bn  # £14.50bn at 6.7m paid base
    disabled_child_bn = float(uc_base["status_quo_disabled_child_bn"]["value"]) * caseload_scale
    childcare_bn = float(uc_base["status_quo_childcare_element_bn"]["value"]) * caseload_scale
    trans_prot_bn = float(uc_base["status_quo_transitional_protection_bn"]["value"]) * caseload_scale
    retained_specialist_total_bn = specialist_lcwra_carer_bn + disabled_child_bn + childcare_bn + trans_prot_bn

    sq_ordinary_bn = float(uc_base["status_quo_replaceable_ordinary_allowances_bn"]["value"]) * caseload_scale
    status_quo_total_bn = sq_ordinary_bn + housing_unchanged_base_bn + retained_specialist_total_bn

    # --- Explicit Administration Overhead on Marginal Outlays ---
    core_c1_c4_bn = comp1_core_bn + comp2_net_exchequer_bn + comp3_bn + comp4_bn
    ordinary_marginal_bn = core_c1_c4_bn - sq_ordinary_bn
    pre_admin_marginal_bn = (
        ordinary_marginal_bn
        + comp5_marginal_bn
        + comp6_grant_bn
        + comp7_recurrent_bn
        + dhsc_transfer_bn
    )
    admin_overhead_bn = max(0.0, pre_admin_marginal_bn) * float(levers["uc_admin_delivery_overhead_rate"])

    gross_reformed_recurrent_bn = (
        core_c1_c4_bn
        + comp5_gross_bn
        + comp6_grant_bn
        + comp7_recurrent_bn
        + dhsc_transfer_bn
        + retained_specialist_total_bn
        + admin_overhead_bn
    )
    net_marginal_recurrent_pscbd_bn = gross_reformed_recurrent_bn - status_quo_total_bn

    net_marginal_psni_bn = comp7_capex_yr1_4_bn + app_d99_bn
    gross_cap_and_lending_bn = comp7_capex_yr1_4_bn + comp6_icr_gross_bn
    net_marginal_psnb_bn = net_marginal_recurrent_pscbd_bn + net_marginal_psni_bn

    # Mechanical First-Round Indirect Tax (VAT net of financing drag) — MEMO LINE ONLY
    # Applies statutory VAT mix on Lifecycle Child Consumables delta (0% food/formula/nappies/menstrual; 20% cleaning/non-exempt toiletries)
    vat_rate = float(levers["vat_first_round_effective_rate"])
    vat_drag = float(levers["vat_financing_drag_haircut"])
    base_vat_base_bn = max(0.0, net_marginal_recurrent_pscbd_bn - comp1_lifecycle_delta_bn)
    memo_vat_bn = (
        base_vat_base_bn * vat_rate + max(0.0, comp1_lifecycle_delta_bn) * child_eff_vat_rate
    ) * (1.0 - vat_drag)

    # Component Summary Table
    comp_rows = [
        {
            "component": "Comp 1: Food, Care and Cleaning (Lifecycle Child Consumables Schedule)",
            "reformed_gross_bn": comp1_core_bn,
            "status_quo_matched_bn": 0.0,
            "net_marginal_bn": comp1_core_bn,
            "fiscal_agg": "PSCBD",
            "badge": "D",
        },
        {
            "component": "Comp 2: 19°C EHS Tenure-EPC Utilities and Digital (net PRS penalty)",
            "reformed_gross_bn": comp2_net_exchequer_bn,
            "status_quo_matched_bn": 0.0,
            "net_marginal_bn": comp2_net_exchequer_bn,
            "fiscal_agg": "PSCBD",
            "badge": "B",
        },
        {
            "component": "Comp 3: Hybrid Circular Clothing",
            "reformed_gross_bn": comp3_bn,
            "status_quo_matched_bn": 0.0,
            "net_marginal_bn": comp3_bn,
            "fiscal_agg": "PSCBD",
            "badge": "D",
        },
        {
            "component": "Comp 4: Geographically Responsive RUC21 Transport and 5-18 Passes",
            "reformed_gross_bn": comp4_bn,
            "status_quo_matched_bn": 0.0,
            "net_marginal_bn": comp4_bn,
            "fiscal_agg": "PSCBD",
            "badge": "B",
        },
        {
            "component": "Less: Matched Status Quo Ordinary UC Allowances Replaced (SA £29.8bn + Child £13.0bn)",
            "reformed_gross_bn": 0.0,
            "status_quo_matched_bn": sq_ordinary_bn,
            "net_marginal_bn": -sq_ordinary_bn,
            "fiscal_agg": "PSCBD",
            "badge": "A",
        },
        {
            "component": "Comp 5: Housing Security (Rebased on £26.2bn UCHE), CTR and Deposit Calls",
            "reformed_gross_bn": comp5_gross_bn,
            "status_quo_matched_bn": housing_unchanged_base_bn,
            "net_marginal_bn": comp5_marginal_bn,
            "fiscal_agg": "PSCBD",
            "badge": "C",
        },
        {
            "component": "Comp 6A: Essential Appliance Grants",
            "reformed_gross_bn": comp6_grant_bn,
            "status_quo_matched_bn": 0.0,
            "net_marginal_bn": comp6_grant_bn,
            "fiscal_agg": "PSCBD",
            "badge": "C",
        },
        {
            "component": "Comp 6B: Appliance ICR Micro-Loan (D.99 PSNI / F.4 Asset)",
            "reformed_gross_bn": comp6_icr_gross_bn,
            "status_quo_matched_bn": 0.0,
            "net_marginal_bn": app_d99_bn,
            "fiscal_agg": "PSNI",
            "badge": "C",
        },
        {
            "component": "Comp 7A: Voluntary Employment Hubs + Residual Hub Travel",
            "reformed_gross_bn": comp7_recurrent_bn,
            "status_quo_matched_bn": 0.0,
            "net_marginal_bn": comp7_recurrent_bn,
            "fiscal_agg": "PSCBD",
            "badge": "D",
        },
        {
            "component": "Comp 7B: Hub Estate Retrofit Capex (Years 1-4)",
            "reformed_gross_bn": comp7_capex_yr1_4_bn,
            "status_quo_matched_bn": 0.0,
            "net_marginal_bn": comp7_capex_yr1_4_bn,
            "fiscal_agg": "PSNI",
            "badge": "C",
        },
        {
            "component": "DHSC Pharmacy First and Maternity Passporting",
            "reformed_gross_bn": dhsc_transfer_bn,
            "status_quo_matched_bn": 0.0,
            "net_marginal_bn": dhsc_transfer_bn,
            "fiscal_agg": "PSCBD",
            "badge": "C",
        },
        {
            "component": "Retained Specialist and Eroding Protection (LCWRA/Carer £14.5bn + DC £2.0bn + CC £0.8bn + TP £1.35bn)",
            "reformed_gross_bn": retained_specialist_total_bn,
            "status_quo_matched_bn": retained_specialist_total_bn,
            "net_marginal_bn": 0.0,
            "fiscal_agg": "PSCBD",
            "badge": "A",
        },
        {
            "component": "Delivery Administration Overhead",
            "reformed_gross_bn": admin_overhead_bn,
            "status_quo_matched_bn": 0.0,
            "net_marginal_bn": admin_overhead_bn,
            "fiscal_agg": "PSCBD",
            "badge": "C",
        },
    ]
    components_df = pd.DataFrame(comp_rows)

    # Table 2A: Zero-Residual DWP £87.65bn Perimeter Bridge (paid 6.7m base)
    dwp_total_bn = float(uc_base["dwp_gb_uc_total_forecast_2026_27_bn"]["value"])
    dwp_autumn_memo_bn = float(uc_base["dwp_gb_uc_autumn_2026_implied_bn"]["value"])
    ord_base = float(uc_base["status_quo_replaceable_ordinary_allowances_bn"]["value"])
    uche_base = float(uc_base["status_quo_housing_element_bn"]["value"])
    lcwra_base = float(uc_base["status_quo_pure_lcwra_bn"]["value"])
    carer_base = float(uc_base["status_quo_carer_element_bn"]["value"])
    dc_base = float(uc_base["status_quo_disabled_child_bn"]["value"])
    cc_base = float(uc_base["status_quo_childcare_element_bn"]["value"])
    tp_base = float(uc_base["status_quo_transitional_protection_bn"]["value"])
    reconciled_sum = ord_base + uche_base + lcwra_base + carer_base + dc_base + cc_base + tp_base
    unallocated_residual = dwp_total_bn - reconciled_sum
    assert abs(unallocated_residual) < 1e-9, f"Expected £0.00bn residual, got {unallocated_residual}"

    dwp_perimeter_bridge_df = pd.DataFrame(
        [
            {
                "bridge_line": "1. Official DWP 2026/27 GB UC Total Forecast (Aug 2026 run-rate 6.7m x £1,090 x 12 = £87.636bn)",
                "amount_bn": dwp_total_bn,
                "treatment_in_delta": "Official Statutory Perimeter Anchor (OBR Oct 2026 memo: £87.95bn)",
                "badge": "A",
            },
            {
                "bridge_line": "2a. Replaceable Ordinary Allowances (SA £29.80bn + Child £13.00bn incl. £2.4bn 2CL abolition)",
                "amount_bn": ord_base,
                "treatment_in_delta": "Mechanically replaced by RP-1 Components 1-4",
                "badge": "A",
            },
            {
                "bridge_line": "2b. Status Quo Housing Element (UCHE)",
                "amount_bn": uche_base,
                "treatment_in_delta": "Carried symmetrically in Comp 5 (£26.20bn base + LHA/CTR uplift)",
                "badge": "A",
            },
            {
                "bridge_line": "2c. Pure LCWRA (£12.60bn) + Carer Element (£1.90bn)",
                "amount_bn": lcwra_base + carer_base,
                "treatment_in_delta": "Retained symmetrically outside ordinary base",
                "badge": "A",
            },
            {
                "bridge_line": "2d. Disabled Child Additions",
                "amount_bn": dc_base,
                "treatment_in_delta": "Retained symmetrically outside ordinary base",
                "badge": "A",
            },
            {
                "bridge_line": "2e. UC Childcare Element (appraised separately in T04/T08)",
                "amount_bn": cc_base,
                "treatment_in_delta": "Retained symmetrically outside ordinary base",
                "badge": "A",
            },
            {
                "bridge_line": "2f. Eroding Managed Migration Transitional Protection",
                "amount_bn": tp_base,
                "treatment_in_delta": "Retained symmetrically outside ordinary base",
                "badge": "A",
            },
            {
                "bridge_line": "3. Unallocated Perimeter Residual (1 minus sum of 2a-2f)",
                "amount_bn": unallocated_residual,
                "treatment_in_delta": "ZERO RESIDUAL — 100% reconciled to DWP GB UC perimeter",
                "badge": "A",
            },
        ]
    )

    d041_df = compute_d041_time_streams(float(total_hhs))
    hhs_with_children = float(strata.loc[strata["has_children"], "households"].sum())
    table_2c_part_a_df, table_2c_part_b_df = _build_monthly_entitlement_table_2c(cfg, epc_df, mean_floor_m2)

    return UCLivingStandardsResult(
        strata_df=strata,
        epc_matrix_df=epc_df,
        components_df=components_df,
        dwp_perimeter_bridge_df=dwp_perimeter_bridge_df,
        comp4_transport_audit_df=comp4_transport_audit_df,
        lifecycle_child_schedule_df=lifecycle_child_schedule_df,
        table_2c_part_a_df=table_2c_part_a_df,
        table_2c_part_b_df=table_2c_part_b_df,
        d041_streams_df=d041_df,
        appliance_icr=appliance_icr,
        repair_sensitivity=repair_sens,
        hh04_arms=hh04_arms,
        ctr_consolidation=ctr_consolidation,
        deposit_guarantee=deposit_guarantee,
        total_households=total_hhs,
        households_with_children=hhs_with_children,
        total_dependent_children=total_children,
        comp1_adult_subtotal_bn=comp1_adult_bn,
        comp1_child_subtotal_bn=comp1_child_bn,
        comp1_total_bn=comp1_core_bn,
        comp1_legacy_oecd_comparator_bn=comp1_legacy_oecd_bn,
        comp1_child_effective_vat_rate=child_eff_vat_rate,
        work_allowance_standard_monthly_gbp=float(levers["work_allowance_standard_monthly_gbp"]),
        work_allowance_protected_higher_monthly_gbp=float(levers["work_allowance_protected_higher_monthly_gbp"]),
        comp4_eligible_5_18_passes=eligible_5_18_passes,
        comp4_total_outlay_bn=comp4_bn,
        comp4_5_15_sensitivity_total_bn=c4_5_15_total_bn,
        dwp_unallocated_residual_bn=unallocated_residual,
        dwp_autumn_2026_implied_memo_bn=dwp_autumn_memo_bn,
        gross_reformed_recurrent_bn=gross_reformed_recurrent_bn,
        status_quo_replaced_comparator_bn=status_quo_total_bn,
        net_marginal_recurrent_pscbd_bn=net_marginal_recurrent_pscbd_bn,
        gross_capital_and_lending_bn=gross_cap_and_lending_bn,
        net_marginal_psni_bn=net_marginal_psni_bn,
        f4_financial_assets_bn=app_f4_bn,
        net_marginal_psnb_bn=net_marginal_psnb_bn,
        unverified_offsets_credited_bn=float(ledger1_unverified_offset_credit()),
        memo_mechanical_vat_net_drag_bn=memo_vat_bn,
        hub_d037_residual_travel_bn=comp7_d037_travel_bn,
        prs_landlord_penalty_clawback_bn=prs_clawback_bn,
    )
