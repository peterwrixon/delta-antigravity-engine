"""RP-3: Mortgage Arrears Income-Contingent Repayment (ICR) Engine (v0.3.0).

Implements:
  - Primary-residence >= 3-month arrears / imminent shortfall trigger (court-claim /
    >10% severe-arrears lead cohort = 20,000 borrowers/yr aligned with MoJ 20,489
    claims & UK Finance 28,240 >10% arrears; 35,000 retained as upper sensitivity).
  - Two-tranche gate architecture:
      * Tranche 1 (Months 1-6): 6-month verified shortfall/arrears advance direct to lender.
      * Month-6 FCA MCOB 13 / PS24/2 Tailored Forbearance Gate (0.55 cure rate, Badge D).
      * Tranche 2 (Months 7-12): second 6-month tranche up to 12m spell / 18-24m lifetime cap.
  - Subordinated voluntary-sale equity waterfall with borrower equity-protection floor
    and zero scheme-initiated forced sales.
  - Post-April 2023 Support for Mortgage Interest (SMI) comparator (SI 2023/226) &
    exact T19-04 parity for HH-02 and HH-01.
  - Primary Financial Valuation: HM Treasury PES (2025) 09 FReM financial-instruments
    discounting (`2.45%` nominal when 0%-nominal; `-0.55% / +0.35%` real when RPI-indexed)
    with mandatory FReM rule `effective_rate = max(intrinsic_rate, pes_frem_rate)`.
  - Headline Break-Even Prevention Hurdle computed strictly on **PES FReM** discounted
    lending + origination + servicing gap against verified MHCLG 2025/26 RO4 £19,500
    whole-of-gov net marginal TA cost (with secondary hurdles for £10,987 LA-only &
    £39,000 2-yr modal family stay); Green Book Oct 2026 real STPR (`3.0%/2.5%`)
    reported strictly as a separate Economic / Social CBA memo line.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from delta_engine.accounting import (
    gilt_financing_discount_factors,
    green_book_stpr_discount_factors,
    partition_loan_outlay_float,
    pes_frem_discount_factors,
)
from delta_engine.icr_core import (
    CohortICRResult,
    DatedCashEvent,
    PropertyWaterfallSpec,
    SingleCaseLedgerResult,
    compute_voluntary_sale_equity_recovery,
    run_single_case_dated_ledger,
    simulate_icr_cohort,
)
from delta_engine.schemas import DeltaConfigBundle, PESIndexationBasis, decimal_pence


# ==============================================================================
# T19-04 EXACT PARITY CONTROLS (HH-02 ARREARS & HH-01 POST-APRIL 2023 SMI)
# ==============================================================================

def reproduce_t19_04_hh02_fixture() -> Dict[str, Any]:
    """Reproduce audited T19-04 HH-02 zero-interest arrears advance & voluntary sale fixture."""
    advance = Decimal("5500.00")
    income_receipt = Decimal("137.50")
    debt_before_sale = decimal_pence(advance - income_receipt)

    sale_waterfall = compute_voluntary_sale_equity_recovery(
        outstanding_public_debt_gbp=debt_before_sale,
        sale_proceeds_gbp=Decimal("172000.00"),
        permitted_sale_costs_gbp=Decimal("5000.00"),
        prior_senior_debt_gbp=Decimal("165000.00"),
        equity_protection_floor_gbp=Decimal("0.00"),
        remit_residual_on_sale=False,
    )
    assert sale_waterfall["sale_recovery_gbp"] == Decimal("2000.00")

    ledger: SingleCaseLedgerResult = run_single_case_dated_ledger(
        case_id="HH-02",
        events=[
            DatedCashEvent(
                event_date=date(2026, 11, 23),
                event_type="advance",
                public_cash_gbp=-advance,
                debt_delta_gbp=advance,
                note="Public advance to mortgage lender",
            ),
            DatedCashEvent(
                event_date=date(2027, 12, 31),
                event_type="income_collection",
                public_cash_gbp=income_receipt,
                debt_delta_gbp=-income_receipt,
                note="2.5% PAYE on £30,000 earnings above £24,500",
            ),
            DatedCashEvent(
                event_date=date(2027, 12, 31),
                event_type="sale_recovery",
                public_cash_gbp=sale_waterfall["sale_recovery_gbp"],
                debt_delta_gbp=-sale_waterfall["sale_recovery_gbp"],
                note="Subordinated voluntary sale free-equity recovery",
            ),
        ],
    )
    return {
        "ledger": ledger,
        "sale_waterfall": sale_waterfall,
    }


def evaluate_post_april_2023_smi_comparator(
    eligible_mortgage_balance_gbp: Decimal = Decimal("150000.00"),
    smi_calc_rate: Decimal = Decimal("0.0366"),
    smi_loan_rate: Decimal = Decimal("0.0450"),
    eligible_capital_limit_gbp: Decimal = Decimal("200000.00"),
) -> Dict[str, Any]:
    """Post-April 2023 SMI comparator (SI 2023/226) + exact T19-04 HH-01 parity."""
    capped_balance = min(decimal_pence(eligible_mortgage_balance_gbp), decimal_pence(eligible_capital_limit_gbp))
    annual_smi = decimal_pence(capped_balance * smi_calc_rate)
    monthly_smi = decimal_pence(annual_smi / Decimal("12"))

    return {
        "smi_uc_waiting_months": 3,
        "smi_zero_earnings_rule_active": False,
        "capped_eligible_balance_gbp": capped_balance,
        "smi_calc_rate": smi_calc_rate,
        "smi_loan_interest_rate": smi_loan_rate,
        "annual_smi_payment_gbp": annual_smi,
        "monthly_equivalent_payment_public_cash_gbp": -monthly_smi,
        "last_observed_contractual_balance_gbp": monthly_smi,
        "observation_date": "2026-11-23",
        "fy_end_closing_stock_gbp": None,
        "fy_end_closing_principal_gbp": None,
        "fy_end_closing_interest_gbp": None,
        "fy_end_collectible_gbp": None,
        "later_net_recovery_gbp": None,
    }


# ==============================================================================
# FIRST-PRINCIPLES RP-3 MORTGAGE ARREARS COHORT ENGINE (PES (2025) 09 FReM)
# ==============================================================================

@dataclass(frozen=True)
class MortgageArrearsResult:
    cohort: CohortICRResult
    smi_comparator: Dict[str, Any]
    hh02_t19_fixture: Dict[str, Any]
    indexation_basis: PESIndexationBasis
    pes_frem_rate_label: str
    annual_eligible_borrowers: int
    tranche1_only_borrowers: float
    tranche2_borrowers: float
    mean_advance_per_borrower_gbp: float
    gross_annual_lending_bn: float
    upfront_admin_cost_bn: float
    steady_state_servicing_cost_bn: float
    pv_servicing_cost_pes_frem_m: float
    f4_financial_asset_bn: float
    d99_psni_transfer_bn: float
    pscbd_admin_and_servicing_bn: float
    net_annual_psnb_bn: float
    # Primary financial valuation: HMT PES (2025) 09 FReM
    pv_recovery_rate_pes_frem: float
    rab_rate_pes_frem: float
    pv_fiscal_gap_pes_frem_m: float
    breakeven_prevention_share_pes_frem: float
    breakeven_prevention_share_la_only_pes_frem: float
    breakeven_prevention_share_2yr_modal_pes_frem: float
    # Separate Economic / Social CBA Memo (Green Book Oct 2026 real STPR)
    pv_recovery_rate_stpr_cba_memo: float
    pv_social_cba_gap_stpr_m: float
    breakeven_prevention_share_stpr_cba_memo: float
    stacked_10yr_df: pd.DataFrame


def run_mortgage_arrears_engine(
    cfg: DeltaConfigBundle,
    n_sim: Optional[int] = None,
) -> MortgageArrearsResult:
    """Simulate RP-3 Mortgage Arrears ICR lending under PES (2025) 09 FReM valuation."""
    levers = cfg.scenarios["mortgage_levers"]
    m_base = cfg.baselines["mortgage_arrears_baseline"]
    sim_ctrl = cfg.scenarios["simulation_controls"]
    ons_mode = sim_ctrl["ons_loan_classification_mode"]

    n_borrowers_sim = n_sim if n_sim is not None else int(sim_ctrl["n_mortgage_borrowers_sim"])
    annual_borrowers = int(levers["annual_eligible_borrowers"])
    horizon_t = int(levers["max_repayment_horizon_years"])
    real_awe = float(cfg.baselines["macro_and_rates"]["real_awe_growth"]["value"])
    cpi = cfg.valuation_rates.cpi_inflation_steady
    indexation_basis: PESIndexationBasis = levers.get("indexation_basis", "nominal_0pct")

    t1_months = int(levers["tranche1_months"])
    t1_monthly = float(levers["tranche1_monthly_advance_gbp"])
    cure_rate = float(levers["month6_fca_restructuring_cure_rate"])
    t2_months = int(levers["tranche2_months"])
    t2_monthly = float(levers["tranche2_monthly_advance_gbp"])
    lifetime_cap_m = int(levers["lifetime_cap_months"])
    effective_t2_months = min(t2_months, max(0, lifetime_cap_m - t1_months))

    rng = np.random.default_rng(int(sim_ctrl["rng_seed"]) + 303)

    needs_t2 = rng.uniform(0.0, 1.0, size=n_borrowers_sim) >= cure_rate
    shortfall_mult = np.clip(rng.normal(1.0, 0.20, size=n_borrowers_sim), 0.45, 1.75)
    t1_adv = t1_months * t1_monthly * shortfall_mult
    t2_adv = np.where(needs_t2, effective_t2_months * t2_monthly * shortfall_mult, 0.0)
    principals = t1_adv + t2_adv

    years = np.arange(1, horizon_t + 1, dtype=np.float64)
    earn_shock = float(levers["recession_stress_earnings_shock"])
    hp_shock = float(levers["recession_stress_house_price_shock"])

    u_i = rng.normal(-0.5 * 0.36**2, 0.36, size=(n_borrowers_sim, 1))
    e_it = np.zeros((n_borrowers_sim, horizon_t), dtype=np.float64)
    rho = 0.78
    sigma_e = 0.16
    e_it[:, 0] = rng.normal(0.0, sigma_e, size=n_borrowers_sim)
    innov_sd = sigma_e * np.sqrt(1.0 - rho**2)
    for t in range(1, horizon_t):
        e_it[:, t] = rho * e_it[:, t - 1] + rng.normal(0.0, innov_sd, size=n_borrowers_sim)

    base_earn_real = 31_500.0 * ((1.0 + real_awe) ** (years - 1.0)) * (1.0 + earn_shock)
    raw_earnings_real = base_earn_real.reshape(1, horizon_t) * np.exp(u_i + e_it)

    shock_drag = np.where(needs_t2.reshape(-1, 1), 0.88, 1.00)
    base_emp_curve = np.minimum(0.84, 0.46 + 0.13 * years) * (1.0 + 0.5 * earn_shock)
    emp_probs = np.clip(
        base_emp_curve.reshape(1, horizon_t) * shock_drag * np.exp(0.25 * u_i),
        0.15,
        0.95,
    )
    employed = rng.uniform(0.0, 1.0, size=(n_borrowers_sim, horizon_t)) < emp_probs
    earnings_real = raw_earnings_real * employed

    prop_values = np.clip(
        265_000.0 * np.exp(0.40 * u_i.ravel() + rng.normal(0.0, 0.22, size=n_borrowers_sim)),
        110_000.0,
        750_000.0,
    )
    mean_ltv = float(levers["initial_mean_ltv"])
    ltv = np.clip(rng.normal(mean_ltv, 0.14, size=n_borrowers_sim), 0.30, 0.98)
    senior_balances = prop_values * ltv

    contractual_rate = float(levers["contractual_real_interest_rate"])
    thresholds_real = float(levers["icr_threshold_gbp"]) * ((1.0 + real_awe) ** (years - 1.0))

    if indexation_basis == "nominal_0pct":
        # Non-indexed 0%-nominal contract: express cash flows in nominal GBP & discount at PES 2.45% nominal
        cpi_vec = (1.0 + cpi) ** years
        earnings_sim = earnings_real * cpi_vec.reshape(1, horizon_t)
        thresholds_sim = thresholds_real * cpi_vec
        hp_growth_sim = (1.0 + 0.005) * (1.0 + cpi) - 1.0
        senior_rate_sim = (1.0 + 0.025) * (1.0 + cpi) - 1.0
        pes_disc = pes_frem_discount_factors(
            horizon_t, cfg.valuation_rates, indexation_basis="nominal_0pct", intrinsic_contractual_rate=contractual_rate
        )
        # Economic / Social CBA Memo: deflate nominal flows to real 2026 GBP, then apply real STPR
        stpr_cba_disc = green_book_stpr_discount_factors(horizon_t, cfg.valuation_rates) / cpi_vec
        gilt_disc = gilt_financing_discount_factors(horizon_t, cfg.valuation_rates) / cpi_vec
        rate_label = "PES (2025) 09 Nominal 2.45%"
    else:
        # RPI-indexed real contract: real cash flows discounted at PES -0.55% / +0.35% real
        earnings_sim = earnings_real
        thresholds_sim = thresholds_real
        hp_growth_sim = 0.005
        senior_rate_sim = 0.025
        pes_disc = pes_frem_discount_factors(
            horizon_t, cfg.valuation_rates, indexation_basis="rpi_real", intrinsic_contractual_rate=contractual_rate
        )
        stpr_cba_disc = green_book_stpr_discount_factors(horizon_t, cfg.valuation_rates)
        gilt_disc = gilt_financing_discount_factors(horizon_t, cfg.valuation_rates)
        rate_label = "PES (2025) 09 Real (-0.55% to Feb 2030; +0.35% thereafter)"

    prop_spec = PropertyWaterfallSpec(
        initial_property_values=prop_values,
        initial_senior_balances=senior_balances,
        annual_sale_hazard=float(levers["annual_voluntary_sale_hazard"]),
        senior_mortgage_real_rate=senior_rate_sim,
        senior_remaining_term_years=20,
        real_house_price_growth=hp_growth_sim,
        year1_house_price_shock=hp_shock,
        permitted_sale_cost_pct=float(levers["permitted_sale_cost_pct"]),
        equity_protection_floor_gbp=float(levers["equity_protection_floor_gbp"]),
        remit_residual_after_sale=False,
    )

    disc_map = {
        "pes_frem_budgeting": pes_disc,
        "social_cba_stpr_memo": stpr_cba_disc,
        "gilt_financing": gilt_disc,
    }

    cohort = simulate_icr_cohort(
        principals_gbp=principals,
        earnings_matrix_gbp=earnings_sim,
        thresholds_by_year_gbp=thresholds_sim,
        icr_marginal_rate=float(levers["icr_paye_rate"]),
        contractual_real_interest=contractual_rate,
        discount_factors_by_basis=disc_map,
        writeoff_after_year=horizon_t,
        rng=rng,
        property_waterfall=prop_spec,
    )

    mean_adv = cohort.mean_principal_gbp
    gross_lending_bn = annual_borrowers * mean_adv / 1e9
    upfront_admin_bn = annual_borrowers * float(levers["admin_cost_per_loan_gbp"]) / 1e9

    scale_factor = annual_borrowers / float(n_borrowers_sim)
    active_ratio_by_yr = cohort.annual_closing_debt_gbp / max(1.0, cohort.total_principal_gbp)
    servicing_per_loan = float(levers["annual_servicing_cost_per_active_loan_gbp"])
    cohort_annual_servicing_m = (annual_borrowers * active_ratio_by_yr * servicing_per_loan) / 1e6
    steady_state_servicing_bn = float(np.sum(cohort_annual_servicing_m)) / 1_000.0

    # Discount ongoing servicing costs on matching basis (real PES for real servicing cost; real STPR for CBA memo)
    real_pes_disc = pes_frem_discount_factors(horizon_t, cfg.valuation_rates, indexation_basis="rpi_real")
    real_stpr_disc = green_book_stpr_discount_factors(horizon_t, cfg.valuation_rates)
    pv_servicing_pes_m = float(cohort_annual_servicing_m @ real_pes_disc)
    pv_servicing_stpr_m = float(cohort_annual_servicing_m @ real_stpr_disc)

    pv_rec_pes = cohort.pv_recovery_rate_by_basis["pes_frem_budgeting"]
    rab_pes = cohort.rab_charge_by_basis["pes_frem_budgeting"]
    pv_rec_stpr_cba = cohort.pv_recovery_rate_by_basis["social_cba_stpr_memo"]
    gap_rate_stpr_cba = cohort.rab_charge_by_basis["social_cba_stpr_memo"]

    # Primary ONS partition strictly on PES FReM expected PV recovery
    f4_bn, d99_bn = partition_loan_outlay_float(
        gross_outlay_bn=gross_lending_bn,
        mode=ons_mode,
        expected_pv_recovery_rate=pv_rec_pes,
    )
    pscbd_bn = upfront_admin_bn + steady_state_servicing_bn
    psnb_bn = pscbd_bn + d99_bn

    # Headline Break-Even Prevention Hurdle: strictly PES FReM lending + origination + PV servicing gap
    avoidable_ta = float(levers["avoidable_ta_cost_per_prevented_loss_gbp"])
    avoidable_ta_la = float(levers.get("avoidable_ta_la_only_gbp", 10987.0))
    avoidable_ta_2yr = float(levers.get("avoidable_ta_2yr_family_modal_gbp", 39000.0))
    pv_gap_pes_m = (gross_lending_bn * rab_pes + upfront_admin_bn) * 1_000.0 + pv_servicing_pes_m
    breakeven_pes = (
        (pv_gap_pes_m * 1e6) / (annual_borrowers * avoidable_ta)
        if (annual_borrowers > 0 and avoidable_ta > 0)
        else 1.0
    )
    breakeven_la_only_pes = (
        (pv_gap_pes_m * 1e6) / (annual_borrowers * avoidable_ta_la)
        if (annual_borrowers > 0 and avoidable_ta_la > 0)
        else 1.0
    )
    breakeven_2yr_modal_pes = (
        (pv_gap_pes_m * 1e6) / (annual_borrowers * avoidable_ta_2yr)
        if (annual_borrowers > 0 and avoidable_ta_2yr > 0)
        else 1.0
    )

    # Separate Economic / Social CBA Memo Hurdle (Green Book real STPR)
    pv_gap_stpr_m = (gross_lending_bn * gap_rate_stpr_cba + upfront_admin_bn) * 1_000.0 + pv_servicing_stpr_m
    breakeven_stpr = (
        (pv_gap_stpr_m * 1e6) / (annual_borrowers * avoidable_ta)
        if (annual_borrowers > 0 and avoidable_ta > 0)
        else 1.0
    )

    # Stacked 10-year cohort cash-flow schedule (in constant 2026 £bn)
    if indexation_basis == "nominal_0pct":
        inflows_real_gbp = cohort.annual_total_inflows_gbp / ((1.0 + cpi) ** years)
    else:
        inflows_real_gbp = cohort.annual_total_inflows_gbp
    per_cohort_inflows_bn = inflows_real_gbp * scale_factor / 1e9

    stacked_rows = []
    cum_net_cash_bn = 0.0
    for yr in range(1, 11):
        receipts_yr_bn = float(np.sum(per_cohort_inflows_bn[:yr]))
        serv_yr_bn = float(np.sum(cohort_annual_servicing_m[:yr])) / 1_000.0
        outflow_yr_bn = gross_lending_bn + upfront_admin_bn + serv_yr_bn
        net_cash_yr_bn = receipts_yr_bn - outflow_yr_bn
        cum_net_cash_bn += net_cash_yr_bn
        stacked_rows.append(
            {
                "year": yr,
                "gross_advances_bn": gross_lending_bn,
                "admin_and_servicing_bn": upfront_admin_bn + serv_yr_bn,
                "stacked_cohort_receipts_bn": receipts_yr_bn,
                "net_annual_public_cash_bn": net_cash_yr_bn,
                "cumulative_net_public_cash_bn": cum_net_cash_bn,
            }
        )
    stacked_df = pd.DataFrame(stacked_rows)

    smi_comp = evaluate_post_april_2023_smi_comparator(
        eligible_mortgage_balance_gbp=Decimal("150000.00"),
        smi_calc_rate=Decimal(str(m_base["smi_standard_interest_calc_rate"]["value"])),
        smi_loan_rate=Decimal(str(m_base["smi_loan_interest_rate"]["value"])),
        eligible_capital_limit_gbp=Decimal(str(m_base["smi_eligible_capital_limit_gbp"]["value"])),
    )

    return MortgageArrearsResult(
        cohort=cohort,
        smi_comparator=smi_comp,
        hh02_t19_fixture=reproduce_t19_04_hh02_fixture(),
        indexation_basis=indexation_basis,
        pes_frem_rate_label=rate_label,
        annual_eligible_borrowers=annual_borrowers,
        tranche1_only_borrowers=annual_borrowers * cure_rate,
        tranche2_borrowers=annual_borrowers * (1.0 - cure_rate),
        mean_advance_per_borrower_gbp=mean_adv,
        gross_annual_lending_bn=gross_lending_bn,
        upfront_admin_cost_bn=upfront_admin_bn,
        steady_state_servicing_cost_bn=steady_state_servicing_bn,
        pv_servicing_cost_pes_frem_m=pv_servicing_pes_m,
        f4_financial_asset_bn=f4_bn,
        d99_psni_transfer_bn=d99_bn,
        pscbd_admin_and_servicing_bn=pscbd_bn,
        net_annual_psnb_bn=psnb_bn,
        pv_recovery_rate_pes_frem=pv_rec_pes,
        rab_rate_pes_frem=rab_pes,
        pv_fiscal_gap_pes_frem_m=pv_gap_pes_m,
        breakeven_prevention_share_pes_frem=breakeven_pes,
        breakeven_prevention_share_la_only_pes_frem=breakeven_la_only_pes,
        breakeven_prevention_share_2yr_modal_pes_frem=breakeven_2yr_modal_pes,
        pv_recovery_rate_stpr_cba_memo=pv_rec_stpr_cba,
        pv_social_cba_gap_stpr_m=pv_gap_stpr_m,
        breakeven_prevention_share_stpr_cba_memo=breakeven_stpr,
        stacked_10yr_df=stacked_df,
    )
