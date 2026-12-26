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
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import yaml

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


# ==============================================================================
# RP-3 MODEL v0.5.0: 10-DECILE PREVENTATIVE TWO-TIER ICR ENGINE
# ==============================================================================
# Option 2B Primary Lead: 1-Month Wait, Smooth Architecture C Savings Gate,
# Months 1-6 (100% C&I) + Months 7-18 (Equity-Backed / P85, Auto-IO if LTV>85%),
# Full Floating 2.45% PES (2025) 09 Capped at 2.5% CPI, 36-Month Bank Principal
# Clawback, 11% Combined UG-ICR Stacking Cap, Green Book Optimism Bias Schedule.

DEFAULT_RP3_V050_CONFIG_PATH = (
    Path(__file__).resolve().parents[2] / "config" / "rp3_mortgage_v050.yaml"
)
DEFAULT_RP3_V050_TABLES_PATH = (
    Path(__file__).resolve().parents[2] / "outputs" / "locked_tables" / "DELTA_v0.5.0_RP3_Tables.md"
)


def load_rp3_v050_config(config_path: Path | str | None = None) -> Dict[str, Any]:
    """Load `config/rp3_mortgage_v050.yaml` Single Source of Truth."""
    path = Path(config_path) if config_path is not None else DEFAULT_RP3_V050_CONFIG_PATH
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def compute_architecture_c_monthly_advance(
    monthly_mortgage_gbp: float,
    accessible_savings_gbp: float,
    redundancy_pay_gbp: float = 0.0,
    month_in_claim: int = 1,
    savings_floor_min_gbp: float = 6000.0,
    savings_floor_mortgage_mult: float = 2.0,
    savings_copay_monthly_frac: float = 0.10,
    redundancy_disregard_gbp: float = 6000.0,
    redundancy_disregard_months: int = 3,
    savings_gate_mode: str = "architecture_c",
) -> float:
    """Compute monthly RP-3 advance under Architecture C (cliff-free) or strict £6k gate.

    Architecture C:
      - floor = max(£6,000, 2 * monthly_mortgage)
      - First £6,000 of statutory redundancy pay disregarded for Months 1-3
      - Monthly co-pay = 10% of accessible savings above `floor`, deducted £-for-£
      - Smoothly eliminates the £16,001 UC savings cliff: |support(16000) - support(16001)| <= £0.10.
    """
    if monthly_mortgage_gbp <= 0.0:
        return 0.0
    counted_redundancy = (
        max(0.0, redundancy_pay_gbp - redundancy_disregard_gbp)
        if month_in_claim <= redundancy_disregard_months
        else max(0.0, redundancy_pay_gbp)
    )
    effective_savings = max(0.0, accessible_savings_gbp) + counted_redundancy
    if savings_gate_mode == "strict_6000":
        return float(monthly_mortgage_gbp) if effective_savings < savings_floor_min_gbp else 0.0
    floor = max(savings_floor_min_gbp, savings_floor_mortgage_mult * monthly_mortgage_gbp)
    excess = max(0.0, effective_savings - floor)
    monthly_copay = savings_copay_monthly_frac * excess
    return max(0.0, float(monthly_mortgage_gbp) - monthly_copay)


def compute_rp3_rti_repayment(
    annual_earnings_gbp: float,
    student_loan_active: bool = False,
    thr_base: float = 24500.0,
    thr_higher: float = 45000.0,
    thr_top: float = 60000.0,
    rate_band1: float = 0.03,
    rate_band2: float = 0.06,
    rate_band3: float = 0.06,
    combined_ug_cap: float = 0.11,
    ug_sl_rate: float = 0.09,
) -> float:
    """Compute annual HMRC RTI recovery with the 11% Combined UG-ICR Stacking Cap.

    Whenever an active Plan 1/2/4/5 undergraduate student loan (9%) runs concurrently,
    the RP-3 marginal deduction rate is strictly throttled to 2.0% (11% - 9%) across
    all earnings above `thr_base`.
    """
    if annual_earnings_gbp <= thr_base:
        return 0.0
    if student_loan_active:
        throttled_rate = max(0.0, combined_ug_cap - ug_sl_rate)
        return throttled_rate * (annual_earnings_gbp - thr_base)
    b1 = max(0.0, min(annual_earnings_gbp, thr_higher) - thr_base)
    b2 = max(0.0, min(annual_earnings_gbp, thr_top) - thr_higher)
    b3 = max(0.0, annual_earnings_gbp - thr_top)
    return rate_band1 * b1 + rate_band2 * b2 + rate_band3 * b3


@dataclass(frozen=True)
class _RP3CRNCohortDraws:
    """Immutable Common Random Number (CRN) draws shared across all v0.5.0 variants."""

    n_per_decile: int
    decile_ids: np.ndarray            # (N,) int 1..10
    gross_shocked_weights: np.ndarray # (N,) household weight per simulated path
    shock_duration_m: np.ndarray      # (N,) Weibull shock spell in months
    monthly_mortgage: np.ndarray      # (N,) contractual monthly C&I mortgage (£)
    prop_val_0: np.ndarray            # (N,) initial property value (£)
    senior_bal_0: np.ndarray          # (N,) initial first-charge mortgage balance (£)
    ltv_0: np.ndarray                 # (N,) initial LTV
    savings_0: np.ndarray             # (N,) pre-shock accessible liquid savings (£)
    p75_cap: np.ndarray               # (N,) decile Regional P75 cap (£/month)
    perm_inact: np.ndarray            # (N,) bool permanently economically inactive
    earn_y1: np.ndarray               # (N,) post-shock Year-1 annual individual earnings (£)
    has_sl_0: np.ndarray              # (N,) bool active undergraduate SL at Year 1
    sl_rem_years: np.ndarray          # (N,) int remaining SL duration (years)
    vol_sale_haz: np.ndarray          # (N,) annual voluntary sale probability
    z_hpi: np.ndarray                 # (N, 30) standard normal HPI innovations
    u_sale: np.ndarray                # (N, 30) uniform voluntary sale draws
    cpi_path: np.ndarray              # (N, 30) stochastic annual UK CPI (BoE/OBR 2.0% mean, 1.0% SD, >=0)


def _build_rp3_v050_crn_draws(cfg: Dict[str, Any]) -> _RP3CRNCohortDraws:
    """Generate stratified deterministic CRN draws (`N = 40,000`, 4,000/decile, seed 20261211)."""
    ga = cfg["global_anchors"]
    deciles = cfg["deciles"]
    rng = np.random.default_rng(int(ga["rng_seed"]))

    n_dec = len(deciles)
    n_total = int(ga["n_sim_total"])
    n_per = n_total // n_dec
    horizon = int(ga["max_repayment_horizon_years"])
    uk_hh = float(ga["uk_mortgaged_households"])
    k_weib = float(ga["weibull_shape_k"])
    sav_sig = float(ga["savings_lognorm_sigma"])

    decile_ids = np.empty(n_total, dtype=np.int32)
    weights = np.empty(n_total, dtype=np.float64)
    shock_dur = np.empty(n_total, dtype=np.float64)
    pmt = np.empty(n_total, dtype=np.float64)
    prop0 = np.empty(n_total, dtype=np.float64)
    ltv0 = np.empty(n_total, dtype=np.float64)
    sav0 = np.empty(n_total, dtype=np.float64)
    p75 = np.empty(n_total, dtype=np.float64)
    perm_inact = np.empty(n_total, dtype=bool)
    earn_y1 = np.empty(n_total, dtype=np.float64)
    has_sl = np.empty(n_total, dtype=bool)
    sl_yrs = np.empty(n_total, dtype=np.int32)
    sale_haz = np.empty(n_total, dtype=np.float64)

    for idx, row in enumerate(deciles):
        sl = slice(idx * n_per, (idx + 1) * n_per)
        decile_ids[sl] = int(row["d"])
        gross_shocked_d = uk_hh * float(row["mort_share"]) * float(row["inflow_haz"])
        weights[sl] = gross_shocked_d / float(n_per)

        # Weibull survival S(t) = exp(-(t / lam)^k)
        u_dur = np.clip(rng.random(n_per), 1e-12, 1.0 - 1e-12)
        shock_dur[sl] = float(row["weibull_lam"]) * ((-np.log(u_dur)) ** (1.0 / k_weib))

        # Correlated contractual mortgage & property value
        z_pmt = rng.standard_normal(n_per)
        z_prop_ind = rng.standard_normal(n_per)
        z_prop = 0.60 * z_pmt + 0.80 * z_prop_ind
        pmt[sl] = np.clip(float(row["pmt_med"]) * np.exp(float(row["pmt_sig"]) * z_pmt), 180.0, 10000.0)
        prop0[sl] = np.clip(float(row["prop_val"]) * np.exp(0.24 * z_prop), 75000.0, 3000000.0)

        # Initial LTV centred on decile rem_ltv with realistic FTB / high-LTV right tail
        z_ltv = rng.standard_normal(n_per)
        ltv0[sl] = np.clip(float(row["rem_ltv"]) + 0.17 * z_ltv, 0.15, 0.96)

        # Zero-inflated lognormal accessible liquid savings
        u_z = rng.random(n_per)
        z_sav = rng.standard_normal(n_per)
        pos_sav = float(row["sav_pos_med"]) * np.exp(sav_sig * z_sav)
        sav0[sl] = np.where(u_z < float(row["p_zero_sav"]), 0.0, pos_sav)

        p75[sl] = float(row["p75_cap"])

        # Post-shock labour market outcome & individual earnings
        perm_inact[sl] = rng.random(n_per) < float(row["perm_inact"])
        z_earn = rng.standard_normal(n_per)
        base_post_earn = float(row["shocked_earn"]) * (1.0 - float(row["wage_scar"]))
        earn_y1[sl] = np.where(
            perm_inact[sl],
            0.0,
            base_post_earn * np.exp(0.22 * z_earn - 0.5 * 0.22 * 0.22),
        )

        # Active undergraduate student loan prevalence & remaining years
        has_sl[sl] = rng.random(n_per) < float(row["sl_prev"])
        sl_yrs[sl] = rng.integers(6, 19, size=n_per, dtype=np.int32)
        sale_haz[sl] = float(row["vol_sale_haz"])

    senior0 = prop0 * ltv0
    z_hpi = rng.standard_normal((n_total, horizon))
    u_sale = rng.random((n_total, horizon))

    # Isolated deterministic CRN stream for stochastic annual UK CPI (BoE/OBR 2.0% target, 1.0% SD, >=0)
    rng_cpi = np.random.default_rng(int(ga["rng_seed"]) + 501)
    cpi_mean = float(ga.get("cpi_target_mean", 0.020))
    cpi_sd = float(ga.get("cpi_annual_sd", 0.010))
    cpi_floor = float(ga.get("cpi_floor", 0.000))
    cpi_path = np.maximum(cpi_floor, rng_cpi.normal(cpi_mean, cpi_sd, size=(n_total, horizon)))

    return _RP3CRNCohortDraws(
        n_per_decile=n_per,
        decile_ids=decile_ids,
        gross_shocked_weights=weights,
        shock_duration_m=shock_dur,
        monthly_mortgage=pmt,
        prop_val_0=prop0,
        senior_bal_0=senior0,
        ltv_0=ltv0,
        savings_0=sav0,
        p75_cap=p75,
        perm_inact=perm_inact,
        earn_y1=earn_y1,
        has_sl_0=has_sl,
        sl_rem_years=sl_yrs,
        vol_sale_haz=sale_haz,
        z_hpi=z_hpi,
        u_sale=u_sale,
        cpi_path=cpi_path,
    )


@dataclass
class RP3DecileRow:
    decile: int
    gross_shocked: float
    annual_claims: float
    mean_advance_gbp: float
    gross_outlay_m: float
    rti_pv_pct: float
    equity_pv_pct: float
    clawback_pv_pct: float
    total_pv_pct: float
    frem_rab_pct: float
    full_nominal_repay_pct: float
    median_clearance_years: float
    mean_active_loan_years: float


@dataclass
class RP3PolicySimResult:
    policy_key: str
    label: str
    wait_months: int
    takeup_rate: float
    m7_18_repayment_mode: str
    interest_core_rate: float
    interest_upper_rate: float
    mean_effective_core_rate: float
    discount_rate_label: str
    discount_rate_nominal: float
    clawback_enabled: bool
    hpi_crash_yr1: float
    gross_shocked_uk: float
    annual_claims: float
    mean_advance_gbp: float
    mean_paid_months: float
    gross_outlay_m: float
    pv_rti_m: float
    pv_equity_m: float
    pv_clawback_m: float
    pv_total_recovery_m: float
    rti_pv_pct: float
    equity_pv_pct: float
    clawback_pv_pct: float
    total_pv_pct: float
    frem_rab_pct: float
    ex_admin_rab_cost_m: float
    full_nominal_repay_pct: float
    median_clearance_years: float
    mean_active_loan_years: float
    steady_state_active_loans: float
    pv_active_loan_years_weighted: float
    # Decomposition of non-recovered ex-admin RAB (£m)
    pv_writeoff_year30_m: float
    pv_writeoff_negeq_post_clawback_m: float
    pv_interest_subsidy_m: float
    pv_clawback_saved_m: float
    # Alternate discount-curve evaluations on the exact same nominal cashflows
    rab_pct_prov_st_364: float
    rab_pct_prov_mt_422: float
    rab_pct_stpr_cba: float
    # Per-decile breakdown
    decile_rows: List[RP3DecileRow]
    # Annual nominal cashflow profiles (£m)
    annual_rti_m: np.ndarray
    annual_equity_m: np.ndarray
    annual_clawback_m: np.ndarray
    annual_active_loans: np.ndarray
    annual_active_balance_m: np.ndarray
    inflow_multiplier: float = 1.0


@dataclass
class RP3SteadyStateStockAndGiltCarry:
    """Deterministic steady-state active loan stock, F.4 asset, and live-gilt D.41 carry memo."""

    steady_state_active_loans: float
    steady_state_gross_loan_stock_bn: float
    mean_active_loan_balance_gbp: float
    steady_state_recoverable_f4_stock_bn: float
    live_gilt_range_low_pct: float
    live_gilt_range_high_pct: float
    live_gilt_midpoint_pct: float
    mean_borrower_accrual_pct: float
    cash_carry_spread_pp: float
    indicative_annual_d41_carry_m: float
    pes_nominal_rate_pct: float


def compute_steady_state_stock_and_gilt_carry(
    sim: RP3PolicySimResult,
    cfg: Dict[str, Any],
    *,
    live_gilt_low: float = 0.045,
    live_gilt_high: float = 0.053,
    live_gilt_midpoint: float = 0.0475,
) -> RP3SteadyStateStockAndGiltCarry:
    """Compute exact steady-state gross active loan stock, F.4 asset, and indicative D.41 gilt carry."""
    ga = cfg["global_anchors"]
    gross_stock_m = float(np.sum(sim.annual_active_balance_m))
    gross_stock_bn = gross_stock_m / 1000.0
    ss_loans = float(sim.steady_state_active_loans)
    mean_bal_gbp = (gross_stock_m * 1e6 / ss_loans) if ss_loans > 0.0 else 0.0
    f4_stock_bn = gross_stock_bn * (float(sim.total_pv_pct) / 100.0)
    mean_borr_rate = float(sim.mean_effective_core_rate)
    carry_spread = max(0.0, float(live_gilt_midpoint) - mean_borr_rate)
    d41_carry_m = gross_stock_m * carry_spread
    return RP3SteadyStateStockAndGiltCarry(
        steady_state_active_loans=ss_loans,
        steady_state_gross_loan_stock_bn=gross_stock_bn,
        mean_active_loan_balance_gbp=mean_bal_gbp,
        steady_state_recoverable_f4_stock_bn=f4_stock_bn,
        live_gilt_range_low_pct=100.0 * live_gilt_low,
        live_gilt_range_high_pct=100.0 * live_gilt_high,
        live_gilt_midpoint_pct=100.0 * live_gilt_midpoint,
        mean_borrower_accrual_pct=100.0 * mean_borr_rate,
        cash_carry_spread_pp=100.0 * carry_spread,
        indicative_annual_d41_carry_m=d41_carry_m,
        pes_nominal_rate_pct=100.0 * float(ga["pes_2025_09_nominal_discount_rate"]),
    )


def simulate_rp3_v050_policy(
    cfg: Dict[str, Any],
    policy_key: str = "option_2b_full_pes",
    draws: Optional[_RP3CRNCohortDraws] = None,
    wait_months_override: Optional[int] = None,
    takeup_override: Optional[float] = None,
    interest_rate_override: Optional[float] = None,
    rti_enabled: bool = True,
    clawback_override: Optional[bool] = None,
    hpi_crash_yr1: float = 0.0,
    inflow_multiplier: float = 1.0,
    discount_rate_override: Optional[float] = None,
    discount_rate_label: str = "PES (2025) 09 FReM (2.45% nominal)",
    custom_label: Optional[str] = None,
) -> RP3PolicySimResult:
    """Run deterministic 10-decile Monte Carlo simulation (`N = 40,000`) for any RP-3 v0.5.0 variant."""
    if draws is None:
        draws = _build_rp3_v050_crn_draws(cfg)

    ga = cfg["global_anchors"]
    pol = cfg["policies"][policy_key]

    wait_m = int(pol["wait_months"] if wait_months_override is None else wait_months_override)
    if takeup_override is not None:
        takeup_rate = float(takeup_override)
    elif wait_m == 0:
        takeup_rate = float(ga.get("takeup_wait_0m", 0.55))
    elif wait_m == 1:
        takeup_rate = float(ga.get("takeup_wait_1m", 0.62))
    else:
        takeup_rate = float(ga.get("takeup_wait_3m", 0.70))

    t1_max = int(pol["tier1_months"])
    t2_max = int(pol["tier2_max_months"])
    gate_mode = str(pol["savings_gate_mode"])
    sav_floor_min = float(pol["savings_floor_min_gbp"])
    sav_floor_mult = float(pol["savings_floor_mortgage_mult"])
    sav_copay_frac = float(pol["savings_copay_monthly_frac"])
    cap_mode = str(pol["tier2_cap_mode"])
    eq_cov_ratio = float(pol["tier2_equity_coverage_ratio"])
    p85_mult = float(pol["tier2_p85_mult_of_p75"])
    io_ltv_thr = float(pol["tier2_io_ltv_threshold"])
    m7_18_mode = str(pol.get("m7_18_repayment_mode", "full_ci"))
    r_b1 = float(pol["rti_rate_band1"])
    r_b2 = float(pol["rti_rate_band2"])
    r_b3 = float(pol["rti_rate_band3"])
    clawback_on = bool(pol["clawback_enabled"] if clawback_override is None else clawback_override)

    # Binding stochastic CPI cap (`min(pes_cap, cpi_t)`) unless an explicit uncapped override rate is supplied
    use_stochastic_cpi_cap = interest_rate_override is None
    if interest_rate_override is not None:
        r_core_cap = float(interest_rate_override)
        r_upper_cap = float(interest_rate_override)
        mean_eff_core = r_core_cap
    else:
        r_core_cap = float(pol["interest_core_rate"])
        r_upper_cap = float(pol["interest_upper_rate"])
        mean_eff_core = float(np.mean(np.minimum(r_core_cap, draws.cpi_path))) if r_core_cap > 0.0 else 0.0

    sale_cost = float(ga["property_sale_cost_frac"])
    eq_floor = float(ga["borrower_equity_floor_gbp"])
    stock_base_rate = float(ga.get("stock_mortgage_base_rate", 0.0385))
    stock_high_ltv_spread = float(ga.get("stock_mortgage_high_ltv_spread", 0.0203))
    thr1_0 = float(ga["rti_base_threshold_gbp"])
    thr2_0 = float(ga["rti_higher_threshold_gbp"])
    thr3_0 = float(ga["rti_top_threshold_gbp"])
    ug_cap = float(ga["icr_combined_ug_stacking_cap"])
    ug_sl_rate = float(ga["ug_student_loan_rate"])
    throttled_rti_rate = max(0.0, ug_cap - ug_sl_rate)  # exact 0.02

    wg_1_4 = float(ga["nominal_wage_growth_yr1_4"])
    wg_5p = float(ga["nominal_wage_growth_yr5_plus"])
    thr_up = float(ga["threshold_uprating_rate"])
    hpi_mu = float(ga["hpi_drift_mean"])
    hpi_sd = float(ga["hpi_idiosyncratic_sd"])
    senior_amort = float(ga["first_charge_annual_amort_factor"])
    horizon = int(ga["max_repayment_horizon_years"])
    clawback_yrs = int(round(float(ga["clawback_window_months"]) / 12.0))

    d_frem = float(ga["pes_2025_09_nominal_discount_rate"])
    d_primary = d_frem if discount_rate_override is None else float(discount_rate_override)
    d_prov_st = float(ga["pes_2025_09_provisions_st_rate"])
    d_prov_mt = float(ga["pes_2025_09_provisions_mt_rate"])
    stpr_real = float(ga["green_book_stpr_yr1_30_real"])
    cpi_lr = float(ga["cpi_inflation_long_run"])
    d_stpr_nom = (1.0 + stpr_real) * (1.0 + cpi_lr) - 1.0  # Fisher nominal STPR (5.06%)

    n = draws.decile_ids.shape[0]
    pmt = draws.monthly_mortgage
    p75 = draws.p75_cap
    p85 = p75 * p85_mult

    # Path-level contractual interest & principal split derived from remaining senior balance & LTV-graded rate
    ltv_spread_weight = np.clip((draws.ltv_0 - 0.60) / 0.35, 0.0, 1.0)
    path_mortgage_rate = stock_base_rate + stock_high_ltv_spread * ltv_spread_weight
    monthly_interest_path = np.clip(draws.senior_bal_0 * (path_mortgage_rate / 12.0), 0.30 * pmt, 0.92 * pmt)
    monthly_prin_share_path = np.clip(1.0 - (monthly_interest_path / pmt), 0.08, 0.70)

    # ------------------------------------------------------------------
    # Stage 1: Monthly Shock Spell, Waiting Period & Architecture C Gate
    # ------------------------------------------------------------------
    # Households self-fund during the waiting period (`wait_m` months) from liquid savings.
    sav_rem = np.maximum(0.0, draws.savings_0 - float(wait_m) * pmt)
    floor_arr = np.maximum(sav_floor_min, sav_floor_mult * pmt)
    net_eq_above_floor_0 = np.maximum(0.0, draws.prop_val_0 * (1.0 - sale_cost) - draws.senior_bal_0 - eq_floor)

    core_adv = np.zeros(n, dtype=np.float64)
    upper_adv = np.zeros(n, dtype=np.float64)
    total_adv = np.zeros(n, dtype=np.float64)
    paid_months = np.zeros(n, dtype=np.float64)
    rp3_principal_paid = np.zeros(n, dtype=np.float64)
    unpaid_m7_18_principal = np.zeros(n, dtype=np.float64)

    # Under strict_6000, eligibility is tested at entry (after wait_m self-funding)
    strict_elig = sav_rem < sav_floor_min

    for m in range(1, t2_max + 1):
        # Active in month m if shock duration exceeds wait_m + (m - 1)
        in_shock = draws.shock_duration_m > float(wait_m + m - 1)
        if not np.any(in_shock):
            break

        if m <= t1_max:
            # Months 1-6: 100% contractual C&I (pre-enactment grandfathered)
            need_m = pmt
            is_io = np.zeros(n, dtype=bool)
        else:
            # Months 7-18 (or 7-12): uninterrupted full C&I in primary lead; IO strictly in rejected sensitivities
            if m7_18_mode == "full_ci":
                is_io = np.zeros(n, dtype=bool)
            elif m7_18_mode == "mandatory_io_gt85_ltv":
                is_io = draws.ltv_0 > io_ltv_thr
            elif m7_18_mode == "blanket_io_all":
                is_io = np.ones(n, dtype=bool)
            else:
                raise ValueError(f"Unsupported m7_18_repayment_mode: {m7_18_mode!r}")

            base_m = np.where(is_io, monthly_interest_path, pmt)
            if cap_mode == "regional_p75":
                need_m = np.minimum(base_m, p75)
            elif cap_mode == "equity_backed_p85":
                has_eq_cover = net_eq_above_floor_0 >= eq_cov_ratio * (total_adv + base_m)
                need_m = np.where(has_eq_cover, base_m, np.minimum(base_m, p85))
            else:
                # uncapped_equity
                need_m = base_m

        if gate_mode == "strict_6000":
            adv_m = np.where(in_shock & strict_elig, need_m, 0.0)
            copay_m = np.where(in_shock & (~strict_elig), np.minimum(sav_rem, need_m), 0.0)
        else:
            excess = np.maximum(0.0, sav_rem - floor_arr)
            copay_raw = sav_copay_frac * excess
            copay_m = np.where(in_shock, np.minimum(need_m, copay_raw), 0.0)
            adv_m = np.where(in_shock, np.maximum(0.0, need_m - copay_raw), 0.0)

        sav_rem = np.maximum(0.0, sav_rem - copay_m)
        core_m = np.minimum(adv_m, p75)
        upper_m = np.maximum(0.0, adv_m - p75)

        core_adv += core_m
        upper_adv += upper_m
        total_adv += adv_m
        paid_months += (adv_m > 0.0).astype(np.float64)
        # RP-3-funded senior principal amortisation across Months 1-18 (0% during IO months)
        rp3_principal_paid += np.where(is_io, 0.0, adv_m * monthly_prin_share_path)
        # Under an IO switch, senior mortgage balance fails to amortise by (pmt - monthly_interest_path)
        unpaid_m7_18_principal += np.where(in_shock & is_io & (adv_m > 0.0), np.maximum(0.0, pmt - monthly_interest_path), 0.0)

    is_claimant = total_adv > 0.0

    # ------------------------------------------------------------------
    # Stage 2: 30-Year Annual Recovery Loop (RTI + Sale Waterfall + Clawback)
    # ------------------------------------------------------------------
    bal_core = core_adv.copy()
    bal_upper = upper_adv.copy()
    prop_val = draws.prop_val_0.copy()
    # Under C&I, senior mortgage amortises during Months 1-18; under IO, unpaid M7-18 principal stays on the senior balance
    senior_bal = np.maximum(0.0, draws.senior_bal_0 - rp3_principal_paid + unpaid_m7_18_principal)
    earn = draws.earn_y1.copy()

    sold = np.zeros(n, dtype=bool)
    clearance_yr = np.full(n, horizon, dtype=np.float64)
    cleared_flag = np.zeros(n, dtype=bool)
    active_years = np.zeros(n, dtype=np.float64)
    pv_active_years_frem = np.zeros(n, dtype=np.float64)

    # Track per-path discounted cashflows (at d_primary) & shortfalls
    pv_rti_path = np.zeros(n, dtype=np.float64)
    pv_eq_path = np.zeros(n, dtype=np.float64)
    pv_cb_path = np.zeros(n, dtype=np.float64)
    pv_negeq_wo_path = np.zeros(n, dtype=np.float64)
    pv_cb_saved_path = np.zeros(n, dtype=np.float64)
    had_writeoff = np.zeros(n, dtype=bool)

    annual_rti_m = np.zeros(horizon, dtype=np.float64)
    annual_equity_m = np.zeros(horizon, dtype=np.float64)
    annual_clawback_m = np.zeros(horizon, dtype=np.float64)
    annual_active_loans = np.zeros(horizon, dtype=np.float64)
    annual_active_balance_m = np.zeros(horizon, dtype=np.float64)

    # Year-1 RTI proration if spell extended beyond 12 months
    y1_work_frac = np.clip(1.0 - np.maximum(0.0, paid_months - 12.0) / 12.0, 0.0, 1.0)

    w_gross = draws.gross_shocked_weights * float(inflow_multiplier)
    w = w_gross * takeup_rate

    for t in range(1, horizon + 1):
        bal_start = bal_core + bal_upper
        alive = is_claimant & (bal_start > 1e-6)
        if not np.any(alive):
            break

        df_p = (1.0 + d_primary) ** (-t)
        df_f = (1.0 + d_frem) ** (-t)

        active_years += alive.astype(np.float64)
        pv_active_years_frem += alive.astype(np.float64) * df_f
        annual_active_loans[t - 1] = float(np.sum(w[alive]))
        annual_active_balance_m[t - 1] = float(np.sum(w[alive] * bal_start[alive])) / 1e6

        # Evolve earnings (t=1 uses earn_y1 directly; t>=2 compounds)
        if t >= 2:
            wg = wg_1_4 if t <= 4 else wg_5p
            earn = earn * (1.0 + wg)

        # Evolve property value and senior first-charge balance
        hpi_step = np.exp((hpi_mu - 0.5 * hpi_sd * hpi_sd) + hpi_sd * draws.z_hpi[:, t - 1])
        prop_val = prop_val * hpi_step
        if t == 1 and hpi_crash_yr1 != 0.0:
            prop_val = prop_val * (1.0 + hpi_crash_yr1)
        senior_bal = senior_bal * senior_amort

        # 1. Interest accrual on active balances (binding stochastic CPI cap when enabled)
        if use_stochastic_cpi_cap:
            cpi_t = draws.cpi_path[:, t - 1]
            r_core_t = np.minimum(r_core_cap, cpi_t) if r_core_cap > 0.0 else 0.0
            r_upper_t = np.minimum(r_upper_cap, cpi_t) if r_upper_cap > 0.0 else 0.0
        else:
            r_core_t = r_core_cap
            r_upper_t = r_upper_cap
        bal_core = np.where(alive, bal_core * (1.0 + r_core_t), 0.0)
        bal_upper = np.where(alive, bal_upper * (1.0 + r_upper_t), 0.0)
        bal_tot = bal_core + bal_upper

        # 2. HMRC RTI recovery (with 11% combined UG-ICR stacking cap)
        if rti_enabled:
            thr_mult = (1.0 + thr_up) ** (t - 1)
            t1 = thr1_0 * thr_mult
            t2 = thr2_0 * thr_mult
            t3 = thr3_0 * thr_mult

            sl_active = draws.has_sl_0 & (t <= draws.sl_rem_years)
            b1 = np.maximum(0.0, np.minimum(earn, t2) - t1)
            b2 = np.maximum(0.0, np.minimum(earn, t3) - t2)
            b3 = np.maximum(0.0, earn - t3)
            rti_prog = r_b1 * b1 + r_b2 * b2 + r_b3 * b3
            rti_throttled = throttled_rti_rate * np.maximum(0.0, earn - t1)
            rti_due = np.where(sl_active, rti_throttled, rti_prog)
            if t == 1:
                rti_due = rti_due * y1_work_frac
            rti_paid = np.where(alive, np.minimum(bal_tot, rti_due), 0.0)
        else:
            rti_paid = np.zeros(n, dtype=np.float64)

        # Pro-rata balance reduction from RTI payment
        safe_tot = np.where(bal_tot > 1e-9, bal_tot, 1.0)
        core_share = bal_core / safe_tot
        bal_core = np.maximum(0.0, bal_core - rti_paid * core_share)
        bal_upper = np.maximum(0.0, bal_upper - rti_paid * (1.0 - core_share))
        bal_after_rti = bal_core + bal_upper

        # Mark borrowers fully cleared by RTI this year
        just_cleared_rti = alive & (bal_after_rti <= 1e-6) & (~cleared_flag)
        clearance_yr = np.where(just_cleared_rti, float(t), clearance_yr)
        cleared_flag = cleared_flag | just_cleared_rti

        # 3. Voluntary property sale equity waterfall + 36-month principal clawback
        sale_trigger = alive & (bal_after_rti > 1e-6) & (~sold) & (draws.u_sale[:, t - 1] < draws.vol_sale_haz)
        avail_eq = np.maximum(0.0, prop_val * (1.0 - sale_cost) - senior_bal - eq_floor)
        eq_paid = np.where(sale_trigger, np.minimum(bal_after_rti, avail_eq), 0.0)
        raw_shortfall = np.where(sale_trigger, np.maximum(0.0, bal_after_rti - eq_paid), 0.0)

        if clawback_on and t <= clawback_yrs:
            cb_paid = np.where(sale_trigger & (raw_shortfall > 0.0), np.minimum(raw_shortfall, rp3_principal_paid), 0.0)
        else:
            cb_paid = np.zeros(n, dtype=np.float64)

        negeq_wo = np.maximum(0.0, raw_shortfall - cb_paid)

        # Close accounts upon voluntary sale (non-recourse write-off if shortfall > 0)
        bal_core = np.where(sale_trigger, 0.0, bal_core)
        bal_upper = np.where(sale_trigger, 0.0, bal_upper)
        sold = sold | sale_trigger
        had_writeoff = had_writeoff | (negeq_wo > 1e-4)

        just_cleared_sale = sale_trigger & (~cleared_flag)
        clearance_yr = np.where(just_cleared_sale, float(t), clearance_yr)
        cleared_flag = cleared_flag | just_cleared_sale

        # Accumulate PV and annual nominal series (£m)
        pv_rti_path += rti_paid * df_p
        pv_eq_path += eq_paid * df_p
        pv_cb_path += cb_paid * df_p
        pv_negeq_wo_path += negeq_wo * df_p
        pv_cb_saved_path += cb_paid * df_p

        annual_rti_m[t - 1] = float(np.sum(w * rti_paid)) / 1e6
        annual_equity_m[t - 1] = float(np.sum(w * eq_paid)) / 1e6
        annual_clawback_m[t - 1] = float(np.sum(w * cb_paid)) / 1e6

    # Year 30 terminal settlement of surviving registered HM Land Registry second charges:
    # A registered second legal charge is never arbitrarily forgiven on a high-equity property
    # at Year 30; it settles upon eventual sale, remortgage, or estate transfer (zero forced
    # sales during occupation), subject to 3.0% sale costs and the inviolable £10,000 borrower
    # equity floor, with any insufficient-equity shortfall statutorily non-recourse.
    rem_y30 = bal_core + bal_upper
    surv_y30 = is_claimant & (rem_y30 > 1e-4)
    avail_eq_30 = np.maximum(0.0, prop_val * (1.0 - sale_cost) - senior_bal - eq_floor)
    term_eq_paid = np.where(surv_y30, np.minimum(rem_y30, avail_eq_30), 0.0)
    term_wo_30 = np.where(surv_y30, np.maximum(0.0, rem_y30 - term_eq_paid), 0.0)

    df_30 = (1.0 + d_primary) ** (-horizon)
    pv_eq_path += term_eq_paid * df_30
    annual_equity_m[horizon - 1] += float(np.sum(w * term_eq_paid)) / 1e6
    had_writeoff = had_writeoff | (term_wo_30 > 1e-4)
    pv_wo_y30_path = term_wo_30 * df_30

    # Aggregate UK metrics (gross_shocked_uk reflects total pre-take-up UK shocked households)
    gross_shocked_uk = float(np.sum(w_gross))
    annual_claims = float(np.sum(w[is_claimant]))
    gross_outlay_m = float(np.sum(w * total_adv)) / 1e6
    mean_adv = (gross_outlay_m * 1e6 / annual_claims) if annual_claims > 0 else 0.0
    mean_paid_m = (
        float(np.sum(w[is_claimant] * paid_months[is_claimant])) / annual_claims
        if annual_claims > 0
        else 0.0
    )

    pv_rti_m = float(np.sum(w * pv_rti_path)) / 1e6
    pv_eq_m = float(np.sum(w * pv_eq_path)) / 1e6
    pv_cb_m = float(np.sum(w * pv_cb_path)) / 1e6
    pv_total_m = pv_rti_m + pv_eq_m + pv_cb_m

    rti_pv_pct = (100.0 * pv_rti_m / gross_outlay_m) if gross_outlay_m > 0 else 0.0
    eq_pv_pct = (100.0 * pv_eq_m / gross_outlay_m) if gross_outlay_m > 0 else 0.0
    cb_pv_pct = (100.0 * pv_cb_m / gross_outlay_m) if gross_outlay_m > 0 else 0.0
    tot_pv_pct = rti_pv_pct + eq_pv_pct + cb_pv_pct
    frem_rab_pct = 100.0 - tot_pv_pct
    ex_admin_rab_cost_m = gross_outlay_m - pv_total_m

    pv_wo_y30_m = float(np.sum(w * pv_wo_y30_path)) / 1e6
    pv_negeq_wo_m = float(np.sum(w * pv_negeq_wo_path)) / 1e6
    pv_cb_saved_m = float(np.sum(w * pv_cb_saved_path)) / 1e6
    # Interest rate concession residual (0.0m when r_core == r_upper == d_primary)
    pv_int_sub_m = ex_admin_rab_cost_m - pv_wo_y30_m - pv_negeq_wo_m

    full_repay_mask = is_claimant & (~had_writeoff)
    full_repay_pct = (100.0 * float(np.sum(w[full_repay_mask])) / annual_claims) if annual_claims > 0 else 0.0

    # Weighted median clearance horizon among claimants
    median_clr = _weighted_median(clearance_yr[is_claimant], w[is_claimant]) if annual_claims > 0 else 0.0
    mean_act_yrs = (
        float(np.sum(w[is_claimant] * active_years[is_claimant])) / annual_claims
        if annual_claims > 0
        else 0.0
    )
    ss_active_loans = float(np.sum(w[is_claimant] * active_years[is_claimant]))
    pv_act_yrs_weighted = float(np.sum(w[is_claimant] * pv_active_years_frem[is_claimant]))

    # Alternate discount-curve evaluations on identical nominal cashflows
    tot_nom_cf = annual_rti_m + annual_equity_m + annual_clawback_m
    yrs_arr = np.arange(1, horizon + 1, dtype=np.float64)
    rab_364 = 100.0 * (1.0 - float(np.sum(tot_nom_cf / ((1.0 + d_prov_st) ** yrs_arr))) / gross_outlay_m) if gross_outlay_m > 0 else 0.0
    rab_422 = 100.0 * (1.0 - float(np.sum(tot_nom_cf / ((1.0 + d_prov_mt) ** yrs_arr))) / gross_outlay_m) if gross_outlay_m > 0 else 0.0
    rab_stpr = 100.0 * (1.0 - float(np.sum(tot_nom_cf / ((1.0 + d_stpr_nom) ** yrs_arr))) / gross_outlay_m) if gross_outlay_m > 0 else 0.0

    # Per-decile breakdown
    dec_rows: List[RP3DecileRow] = []
    for d_idx in range(1, 11):
        dm = draws.decile_ids == d_idx
        dc = dm & is_claimant
        gs_d = float(np.sum(w_gross[dm]))
        cl_d = float(np.sum(w[dc]))
        out_d = float(np.sum(w[dm] * total_adv[dm])) / 1e6
        mean_d = (out_d * 1e6 / cl_d) if cl_d > 0 else 0.0
        rti_d = (100.0 * float(np.sum(w[dm] * pv_rti_path[dm])) / 1e6 / out_d) if out_d > 0 else 0.0
        eq_d = (100.0 * float(np.sum(w[dm] * pv_eq_path[dm])) / 1e6 / out_d) if out_d > 0 else 0.0
        cb_d = (100.0 * float(np.sum(w[dm] * pv_cb_path[dm])) / 1e6 / out_d) if out_d > 0 else 0.0
        tot_d = rti_d + eq_d + cb_d
        rab_d = 100.0 - tot_d
        fr_d = (100.0 * float(np.sum(w[dc & (~had_writeoff)])) / cl_d) if cl_d > 0 else 0.0
        med_d = _weighted_median(clearance_yr[dc], w[dc]) if cl_d > 0 else 0.0
        act_d = (float(np.sum(w[dc] * active_years[dc])) / cl_d) if cl_d > 0 else 0.0
        dec_rows.append(
            RP3DecileRow(
                decile=d_idx,
                gross_shocked=gs_d,
                annual_claims=cl_d,
                mean_advance_gbp=mean_d,
                gross_outlay_m=out_d,
                rti_pv_pct=rti_d,
                equity_pv_pct=eq_d,
                clawback_pv_pct=cb_d,
                total_pv_pct=tot_d,
                frem_rab_pct=rab_d,
                full_nominal_repay_pct=fr_d,
                median_clearance_years=med_d,
                mean_active_loan_years=act_d,
            )
        )

    return RP3PolicySimResult(
        policy_key=policy_key,
        label=custom_label or str(pol["label"]),
        wait_months=wait_m,
        takeup_rate=takeup_rate,
        m7_18_repayment_mode=m7_18_mode,
        interest_core_rate=r_core_cap,
        interest_upper_rate=r_upper_cap,
        mean_effective_core_rate=mean_eff_core,
        discount_rate_label=discount_rate_label,
        discount_rate_nominal=d_primary,
        clawback_enabled=clawback_on,
        hpi_crash_yr1=hpi_crash_yr1,
        gross_shocked_uk=gross_shocked_uk,
        annual_claims=annual_claims,
        mean_advance_gbp=mean_adv,
        mean_paid_months=mean_paid_m,
        gross_outlay_m=gross_outlay_m,
        pv_rti_m=pv_rti_m,
        pv_equity_m=pv_eq_m,
        pv_clawback_m=pv_cb_m,
        pv_total_recovery_m=pv_total_m,
        rti_pv_pct=rti_pv_pct,
        equity_pv_pct=eq_pv_pct,
        clawback_pv_pct=cb_pv_pct,
        total_pv_pct=tot_pv_pct,
        frem_rab_pct=frem_rab_pct,
        ex_admin_rab_cost_m=ex_admin_rab_cost_m,
        full_nominal_repay_pct=full_repay_pct,
        median_clearance_years=median_clr,
        mean_active_loan_years=mean_act_yrs,
        steady_state_active_loans=ss_active_loans,
        pv_active_loan_years_weighted=pv_act_yrs_weighted,
        pv_writeoff_year30_m=pv_wo_y30_m,
        pv_writeoff_negeq_post_clawback_m=pv_negeq_wo_m,
        pv_interest_subsidy_m=pv_int_sub_m,
        pv_clawback_saved_m=pv_cb_saved_m,
        rab_pct_prov_st_364=rab_364,
        rab_pct_prov_mt_422=rab_422,
        rab_pct_stpr_cba=rab_stpr,
        decile_rows=dec_rows,
        annual_rti_m=annual_rti_m,
        annual_equity_m=annual_equity_m,
        annual_clawback_m=annual_clawback_m,
        annual_active_loans=annual_active_loans,
        annual_active_balance_m=annual_active_balance_m,
        inflow_multiplier=float(inflow_multiplier),
    )


def _weighted_median(values: np.ndarray, weights: np.ndarray) -> float:
    """Compute exact weighted median for non-empty positive-weight arrays."""
    if values.size == 0:
        return 0.0
    order = np.argsort(values)
    v = values[order]
    w = weights[order]
    cum = np.cumsum(w)
    cutoff = 0.5 * cum[-1]
    idx = int(np.searchsorted(cum, cutoff))
    return float(v[min(idx, v.size - 1)])


@dataclass
class RP3GreenBookOBSchedule:
    """HM Treasury Green Book (October 2026) IT CapEx, Admin & Optimism Bias Schedule."""

    # IT CapEx CDEL (Years 0-2 one-off) and 10-year software lifecycle amortisation memo
    it_capex_base_m: float
    it_capex_managed_m: float
    it_capex_upper_m: float
    it_amort_base_m_yr: float
    it_amort_managed_m_yr: float
    it_amort_upper_m_yr: float
    it_duration_ob_upper_pct: float

    # Annual Operational Admin RDEL (Steady-state cash & Cohort PV at 2.45% PES)
    origination_base_m: float
    servicing_ss_base_m: float
    servicing_pv_base_m: float
    admin_ss_base_m: float
    admin_ss_managed_m: float
    admin_ss_upper_m: float
    admin_pv_base_m: float
    admin_pv_managed_m: float
    admin_pv_upper_m: float

    # All-in annual net fiscal cost (Loan RAB + RDEL Admin + 10-yr IT amortisation memo)
    loan_rab_m: float
    all_in_base_m: float
    all_in_managed_m: float
    all_in_upper_m: float
    all_in_managed_rab_pct: float

    # Dual-Ledger Firewall & Comparator Memos
    ledger_1_ta_credit_m: float
    smi_comparator_cash_m: float
    smi_unverified_admin_offset_m: float

    # Ledger 2 Break-Even Prevention Hurdles (Managed OBC All-In Cost)
    breakeven_cases_1yr_wog: float
    breakeven_pct_1yr_wog: float
    breakeven_cases_1yr_la: float
    breakeven_pct_1yr_la: float
    breakeven_cases_2yr_modal: float
    breakeven_pct_2yr_modal: float

    # Gate 2 Refinancing-Shock Backstop Memo
    gate2_net_claims: float
    gate2_gross_outlay_m: float
    gate2_rab_cost_m: float
    gate2_managed_admin_m: float
    gate2_all_in_managed_m: float


def compute_green_book_ob_schedule(
    sim: RP3PolicySimResult,
    cfg: Dict[str, Any],
) -> RP3GreenBookOBSchedule:
    """Compute exact Base, Managed OBC, and Unmitigated Upper Green Book cost schedules."""
    gb = cfg["green_book_costs"]
    ga = cfg["global_anchors"]

    it_base = float(gb["it_capex_base_gbp_m"])
    it_man = it_base * (1.0 + float(gb["it_capex_ob_managed"]))
    it_upp = it_base * (1.0 + float(gb["it_capex_ob_upper"]))
    amort_yrs = float(gb["it_software_amort_years"])

    orig_base_m = (sim.annual_claims * float(gb["origination_admin_per_claim_gbp"])) / 1e6
    serv_ss_base_m = (sim.steady_state_active_loans * float(gb["annual_servicing_admin_gbp"])) / 1e6
    serv_pv_base_m = (sim.pv_active_loan_years_weighted * float(gb["annual_servicing_admin_gbp"])) / 1e6

    admin_ss_base = orig_base_m + serv_ss_base_m
    admin_ss_man = admin_ss_base * (1.0 + float(gb["admin_ob_managed"]))
    admin_ss_upp = admin_ss_base * (1.0 + float(gb["admin_ob_upper"]))

    admin_pv_base = orig_base_m + serv_pv_base_m
    admin_pv_man = admin_pv_base * (1.0 + float(gb["admin_ob_managed"]))
    admin_pv_upp = admin_pv_base * (1.0 + float(gb["admin_ob_upper"]))

    loan_rab = sim.ex_admin_rab_cost_m
    all_in_base = loan_rab + admin_pv_base + (it_base / amort_yrs)
    all_in_man = loan_rab + admin_pv_man + (it_man / amort_yrs)
    all_in_upp = loan_rab + admin_pv_upp + (it_upp / amort_yrs)
    all_in_man_pct = (100.0 * all_in_man / sim.gross_outlay_m) if sim.gross_outlay_m > 0 else 0.0

    # Ledger 2 Break-Even Hurdles against MHCLG RO4 TA costs (using Managed OBC All-In Cost)
    ta_wog = float(gb["ta_1yr_whole_of_gov_gbp"])
    ta_la = float(gb["ta_1yr_la_only_gbp"])
    ta_2yr = float(gb["ta_2yr_modal_family_gbp"])

    be_cases_wog = (all_in_man * 1e6) / ta_wog
    be_cases_la = (all_in_man * 1e6) / ta_la
    be_cases_2yr = (all_in_man * 1e6) / ta_2yr
    be_pct_wog = (100.0 * be_cases_wog / sim.annual_claims) if sim.annual_claims > 0 else 0.0
    be_pct_la = (100.0 * be_cases_la / sim.annual_claims) if sim.annual_claims > 0 else 0.0
    be_pct_2yr = (100.0 * be_cases_2yr / sim.annual_claims) if sim.annual_claims > 0 else 0.0

    # Gate 2 Refinancing-Shock Backstop Memo (conservative UK-weighted per-claim scaling)
    g2_claims = float(ga["gate2_refinancing_backstop_gross_households"]) * float(
        ga["gate2_refinancing_backstop_takeup_share"]
    )
    scale_g2 = (g2_claims / sim.annual_claims) if sim.annual_claims > 0 else 0.0
    g2_outlay = sim.gross_outlay_m * scale_g2
    g2_rab = sim.ex_admin_rab_cost_m * scale_g2
    g2_admin_man = admin_pv_man * scale_g2
    g2_all_in = g2_rab + g2_admin_man

    return RP3GreenBookOBSchedule(
        it_capex_base_m=it_base,
        it_capex_managed_m=it_man,
        it_capex_upper_m=it_upp,
        it_amort_base_m_yr=it_base / amort_yrs,
        it_amort_managed_m_yr=it_man / amort_yrs,
        it_amort_upper_m_yr=it_upp / amort_yrs,
        it_duration_ob_upper_pct=100.0 * float(gb["it_duration_ob_upper"]),
        origination_base_m=orig_base_m,
        servicing_ss_base_m=serv_ss_base_m,
        servicing_pv_base_m=serv_pv_base_m,
        admin_ss_base_m=admin_ss_base,
        admin_ss_managed_m=admin_ss_man,
        admin_ss_upper_m=admin_ss_upp,
        admin_pv_base_m=admin_pv_base,
        admin_pv_managed_m=admin_pv_man,
        admin_pv_upper_m=admin_pv_upp,
        loan_rab_m=loan_rab,
        all_in_base_m=all_in_base,
        all_in_managed_m=all_in_man,
        all_in_upper_m=all_in_upp,
        all_in_managed_rab_pct=all_in_man_pct,
        ledger_1_ta_credit_m=float(gb["ledger_1_unverified_ta_credit_gbp_m"]),
        smi_comparator_cash_m=float(gb["smi_comparator_cash_outlay_gbp_m"]),
        smi_unverified_admin_offset_m=float(gb["smi_unverified_admin_offset_gbp_m"]),
        breakeven_cases_1yr_wog=be_cases_wog,
        breakeven_pct_1yr_wog=be_pct_wog,
        breakeven_cases_1yr_la=be_cases_la,
        breakeven_pct_1yr_la=be_pct_la,
        breakeven_cases_2yr_modal=be_cases_2yr,
        breakeven_pct_2yr_modal=be_pct_2yr,
        gate2_net_claims=g2_claims,
        gate2_gross_outlay_m=g2_outlay,
        gate2_rab_cost_m=g2_rab,
        gate2_managed_admin_m=g2_admin_man,
        gate2_all_in_managed_m=g2_all_in,
    )


@dataclass
class RP3SelfFinancingSolution:
    nominal_interest_rate: float
    spread_above_pes_bps: float
    sim_result: RP3PolicySimResult
    ob_schedule: RP3GreenBookOBSchedule
    admin_inclusive_net_cost_m: float
    exceeds_cpi_cap: bool


def solve_self_financing_spread(
    cfg: Dict[str, Any],
    draws: Optional[_RP3CRNCohortDraws] = None,
    policy_key: str = "option_2b_full_pes",
    tol_m: float = 0.05,
    max_iter: int = 30,
) -> RP3SelfFinancingSolution:
    """Solve for the exact nominal interest rate `r*` where admin-inclusive net fiscal cost = £0.0m.

    Uses Managed OBC admin (PV at 2.45% PES) plus 10-year annualised Managed OBC IT CapEx.
    Confirms quantitatively that full self-financing requires charging above the 2.5% CPI cap.
    """
    if draws is None:
        draws = _build_rp3_v050_crn_draws(cfg)
    d_pes = float(cfg["global_anchors"]["pes_2025_09_nominal_discount_rate"])
    cpi_cap = float(cfg["global_anchors"]["cpi_interest_cap"])

    lo = d_pes
    hi = 0.0800

    best_sim: Optional[RP3PolicySimResult] = None
    best_ob: Optional[RP3GreenBookOBSchedule] = None
    best_r = lo

    for _ in range(max_iter):
        mid = 0.5 * (lo + hi)
        sim = simulate_rp3_v050_policy(
            cfg,
            policy_key=policy_key,
            draws=draws,
            interest_rate_override=mid,
            custom_label=f"Self-Financing Spread ({100.0 * mid:.2f}% nominal)",
        )
        ob = compute_green_book_ob_schedule(sim, cfg)
        net_cost = ob.all_in_managed_m
        best_sim, best_ob, best_r = sim, ob, mid
        if abs(net_cost) <= tol_m:
            break
        # Higher interest rate reduces net_cost (monotonically decreasing around root)
        if net_cost > 0.0:
            lo = mid
        else:
            hi = mid

    assert best_sim is not None and best_ob is not None
    return RP3SelfFinancingSolution(
        nominal_interest_rate=best_r,
        spread_above_pes_bps=(best_r - d_pes) * 10_000.0,
        sim_result=best_sim,
        ob_schedule=best_ob,
        admin_inclusive_net_cost_m=best_ob.all_in_managed_m,
        exceeds_cpi_cap=best_r > cpi_cap,
    )


@dataclass
class RP3SubsidyIncidenceSummary:
    """Economic incidence decomposition of RP-3 Option 2B net fiscal cost."""

    civic_infrastructure_m: float
    civic_infrastructure_pct: float
    borrower_protection_rab_m: float
    borrower_protection_rab_pct: float
    residual_lender_exposure_m: float
    residual_lender_exposure_pct: float
    total_managed_net_cost_m: float
    net_cost_per_claim_gbp: float
    ta_1yr_wog_gbp: float
    ta_2yr_modal_gbp: float
    ta_cost_multiple_1yr: float
    ta_cost_multiple_2yr: float


def compute_subsidy_incidence(
    sim: RP3PolicySimResult,
    ob: RP3GreenBookOBSchedule,
    cfg: Dict[str, Any],
) -> RP3SubsidyIncidenceSummary:
    """Decompose Option 2B net fiscal cost into civic infrastructure, borrower protection, and lender residual."""
    gb = cfg["green_book_costs"]
    civic_m = ob.admin_pv_managed_m + ob.it_amort_managed_m_yr
    # Borrower protection = Year-30 statutory write-off + non-recourse £10k equity floor protection + any interest concession
    # Residual lender exposure = any post-clawback negative-equity bank principal share (strictly capped by 36m clawback)
    # After 36-month 100% principal clawback, any remaining negative-equity shortfall occurs strictly after Month 36
    # or protects the borrower's £10k equity floor; isolate the post-Month-36 bank-principal slice conservatively:
    prin_share = float(cfg["global_anchors"]["principal_amort_share_of_ci_payment"])
    residual_lender_m = max(0.0, sim.pv_writeoff_negeq_post_clawback_m * prin_share)
    borrower_prot_m = max(0.0, sim.ex_admin_rab_cost_m - residual_lender_m)

    total_m = civic_m + borrower_prot_m + residual_lender_m
    per_claim = (total_m * 1e6 / sim.annual_claims) if sim.annual_claims > 0 else 0.0
    ta_1yr = float(gb["ta_1yr_whole_of_gov_gbp"])
    ta_2yr = float(gb["ta_2yr_modal_family_gbp"])

    return RP3SubsidyIncidenceSummary(
        civic_infrastructure_m=civic_m,
        civic_infrastructure_pct=100.0 * civic_m / total_m if total_m > 0 else 0.0,
        borrower_protection_rab_m=borrower_prot_m,
        borrower_protection_rab_pct=100.0 * borrower_prot_m / total_m if total_m > 0 else 0.0,
        residual_lender_exposure_m=residual_lender_m,
        residual_lender_exposure_pct=100.0 * residual_lender_m / total_m if total_m > 0 else 0.0,
        total_managed_net_cost_m=total_m,
        net_cost_per_claim_gbp=per_claim,
        ta_1yr_wog_gbp=ta_1yr,
        ta_2yr_modal_gbp=ta_2yr,
        ta_cost_multiple_1yr=ta_1yr / per_claim if per_claim > 0 else 0.0,
        ta_cost_multiple_2yr=ta_2yr / per_claim if per_claim > 0 else 0.0,
    )


@dataclass(frozen=True)
class RP3FTBAmortisationCase:
    """Exact penny-accurate Months 1-360 FTB amortisation audit (Uninterrupted C&I vs Forced M7-18 IO)."""

    label: str
    property_value_gbp: float
    initial_loan_gbp: float
    ltv: float
    bank_rate: float
    term_years: int
    contractual_monthly_ci_gbp: float
    monthly_io_m7_18_gbp: float
    m1_6_advance_gbp: float
    m1_6_principal_gbp: float
    m1_6_interest_gbp: float
    bal_m6_gbp: float
    m7_18_advance_ci_gbp: float
    m7_18_interest_ci_gbp: float
    m7_18_principal_ci_gbp: float
    bal_m18_ci_gbp: float
    m7_18_advance_io_gbp: float
    m7_18_interest_io_gbp: float
    bal_m18_io_gbp: float
    m1_18_total_principal_clawback_gbp: float
    extra_bank_interest_during_m7_18_gbp: float
    combined_m18_debt_ci_gbp: float
    combined_m18_debt_io_gbp: float
    m19_post_io_monthly_payment_gbp: float
    m19_monthly_payment_hike_gbp: float
    extra_m19_360_bank_payments_gbp: float
    extra_m19_360_bank_interest_gbp: float
    total_extra_lifetime_bank_interest_gbp: float
    total_extra_lifetime_bank_cash_gbp: float


def compute_io_vs_ci_borrower_audit(
    cfg: Optional[Dict[str, Any]] = None,
) -> Dict[str, RP3FTBAmortisationCase]:
    """Compute exact penny-accurate UK (£280k) and London (£466k) 95% LTV FTB C&I vs Forced IO audits."""
    if cfg is None:
        cfg = load_rp3_v050_config()
    ga = cfg["global_anchors"]
    ltv = float(ga.get("ftb_audit_ltv", 0.95))
    bank_rate = float(ga.get("ftb_audit_bank_rate", 0.0588))
    term_years = int(ga.get("ftb_audit_term_years", 30))

    def _run_case(label: str, prop_val: float) -> RP3FTBAmortisationCase:
        p0 = prop_val * ltv
        r_m = bank_rate / 12.0
        n_m = term_years * 12
        pmt_ci = p0 * (r_m * ((1.0 + r_m) ** n_m)) / (((1.0 + r_m) ** n_m) - 1.0)

        bal = p0
        p1_6 = 0.0
        i1_6 = 0.0
        for _ in range(6):
            im = bal * r_m
            pm = pmt_ci - im
            bal -= pm
            p1_6 += pm
            i1_6 += im
        bal_m6 = bal

        p7_18_ci = 0.0
        i7_18_ci = 0.0
        for _ in range(12):
            im = bal * r_m
            pm = pmt_ci - im
            bal -= pm
            p7_18_ci += pm
            i7_18_ci += im
        bal_m18_ci = bal

        io_m = bal_m6 * r_m
        i7_18_io = 12.0 * io_m
        bal_m18_io = bal_m6
        extra_int_m7_18 = i7_18_io - i7_18_ci

        n_rem = n_m - 18
        pmt_post_io = bal_m18_io * (r_m * ((1.0 + r_m) ** n_rem)) / (((1.0 + r_m) ** n_rem) - 1.0)
        hike_mo = pmt_post_io - pmt_ci

        extra_m19_360_pmts = n_rem * hike_mo
        tot_int_m19_360_ci = n_rem * pmt_ci - bal_m18_ci
        tot_int_m19_360_io = n_rem * pmt_post_io - bal_m18_io
        extra_m19_360_int = tot_int_m19_360_io - tot_int_m19_360_ci
        tot_extra_int = extra_int_m7_18 + extra_m19_360_int
        tot_extra_cash = extra_int_m7_18 + extra_m19_360_pmts

        return RP3FTBAmortisationCase(
            label=label,
            property_value_gbp=prop_val,
            initial_loan_gbp=p0,
            ltv=ltv,
            bank_rate=bank_rate,
            term_years=term_years,
            contractual_monthly_ci_gbp=pmt_ci,
            monthly_io_m7_18_gbp=io_m,
            m1_6_advance_gbp=6.0 * pmt_ci,
            m1_6_principal_gbp=p1_6,
            m1_6_interest_gbp=i1_6,
            bal_m6_gbp=bal_m6,
            m7_18_advance_ci_gbp=12.0 * pmt_ci,
            m7_18_interest_ci_gbp=i7_18_ci,
            m7_18_principal_ci_gbp=p7_18_ci,
            bal_m18_ci_gbp=bal_m18_ci,
            m7_18_advance_io_gbp=i7_18_io,
            m7_18_interest_io_gbp=i7_18_io,
            bal_m18_io_gbp=bal_m18_io,
            m1_18_total_principal_clawback_gbp=p1_6 + p7_18_ci,
            extra_bank_interest_during_m7_18_gbp=extra_int_m7_18,
            combined_m18_debt_ci_gbp=bal_m18_ci + 18.0 * pmt_ci,
            combined_m18_debt_io_gbp=bal_m18_io + 6.0 * pmt_ci + i7_18_io,
            m19_post_io_monthly_payment_gbp=pmt_post_io,
            m19_monthly_payment_hike_gbp=hike_mo,
            extra_m19_360_bank_payments_gbp=extra_m19_360_pmts,
            extra_m19_360_bank_interest_gbp=extra_m19_360_int,
            total_extra_lifetime_bank_interest_gbp=tot_extra_int,
            total_extra_lifetime_bank_cash_gbp=tot_extra_cash,
        )

    return {
        "uk_ftb": _run_case(
            "UK 95% LTV FTB (£280k Home, £266k Loan, 5.88%, 30y)",
            float(ga.get("ftb_audit_uk_property_value_gbp", 280000.0)),
        ),
        "london_ftb": _run_case(
            "London 95% LTV FTB (£466k Home, £442.7k Loan, 5.88%, 30y)",
            float(ga.get("ftb_audit_london_property_value_gbp", 466000.0)),
        ),
    }


@dataclass(frozen=True)
class RP3TransitionalScenarioResult:
    """Deterministic fiscal and Ledger 2 outputs for one transitional legacy arrears scenario."""

    label: str
    rescued_band_2_5_to_10_0: int
    rescued_band_gt_10_0: int
    total_rescued_households: int
    share_of_q3_2026_stock_pct: float
    mean_advance_gbp: float
    gross_outlay_m: float
    f4_recoverable_asset_m: float
    d99_rame_rab_m: float
    stressed_rab_pct: float
    admin_base_m: float
    admin_managed_obc_m: float
    ledger_1_ta_credit_m: float
    total_one_off_net_fiscal_cost_m: float
    net_cost_per_household_gbp: float
    breakeven_1yr_ta_cases: float
    breakeven_1yr_ta_pct: float
    breakeven_2yr_modal_ta_cases: float
    breakeven_2yr_modal_ta_pct: float
    share_of_yr2_hmrc_tax_gap_pct: float
    share_of_obr_stability_headroom_pct: float


@dataclass(frozen=True)
class RP3TransitionalLegacyResult:
    """Complete Q3 2026 legacy arrears baseline, Central & Upper Stress scenarios, and Day-1 Bridge memo."""

    uk_homeowner_stock: int
    arrears_band_2_5_to_5_0: int
    arrears_band_5_0_to_7_5: int
    arrears_band_7_5_to_10_0: int
    arrears_band_2_5_to_10_0: int
    arrears_band_gt_10_0: int
    total_arrears_stock: int
    arrears_share_of_stock_pct: float
    uk_possessions_quarterly: int
    uk_possessions_annualised: int
    moj_ew_claims_q3: int
    moj_ew_orders_q3: int
    moj_ew_warrants_q3: int
    moj_ew_repossessions_q3: int
    moj_median_weeks: float
    admin_per_claim_base_gbp: float
    admin_per_claim_obc_gbp: float
    central: RP3TransitionalScenarioResult
    upper_stress: RP3TransitionalScenarioResult


def compute_transitional_legacy_arrears_cohort(
    cfg: Optional[Dict[str, Any]] = None,
) -> RP3TransitionalLegacyResult:
    """Compute exact deterministic One-Off Transitional Legacy Arrears Cure Window & Day-1 Bridge outputs."""
    if cfg is None:
        cfg = load_rp3_v050_config()
    tla = cfg["transitional_legacy_arrears"]
    gb = cfg["green_book_costs"]

    stock = int(tla["uk_finance_q3_2026_homeowner_stock"])
    b1 = int(tla["arrears_band_2_5_to_5_0"])
    b2 = int(tla["arrears_band_5_0_to_7_5"])
    b3 = int(tla["arrears_band_7_5_to_10_0"])
    b_mod = b1 + b2 + b3
    b_sev = int(tla["arrears_band_gt_10_0"])
    tot_arr = b_mod + b_sev
    arr_pct = 100.0 * tot_arr / float(stock)

    adv_mod = float(tla["mean_advance_band_2_5_to_10_0_gbp"])
    adv_sev = float(tla["mean_advance_band_gt_10_0_gbp"])
    rab_rate = float(tla["legacy_stressed_ex_admin_rab"])
    admin_base_unit = float(tla["legacy_origination_admin_gbp"]) + float(tla["legacy_pv_servicing_admin_gbp"])
    admin_obc_unit = admin_base_unit * float(tla["legacy_admin_obc_uplift"])
    l1_ta_credit = float(tla["ledger_1_unverified_ta_credit_gbp_m"])
    hmrc_yr2_m = float(tla["hmrc_tax_gap_yr2_capacity_gbp_m"])
    obr_stab_m = float(tla["obr_oct_2026_stability_headroom_gbp_m"])
    ta_1yr = float(gb["ta_1yr_whole_of_gov_gbp"])
    ta_2yr = float(gb["ta_2yr_modal_family_gbp"])

    def _eval(label: str, takeup_mod: float, takeup_sev: float) -> RP3TransitionalScenarioResult:
        n_mod = int(round(b_mod * takeup_mod))
        n_sev = int(round(b_sev * takeup_sev))
        n_tot = n_mod + n_sev
        gross_gbp = n_mod * adv_mod + n_sev * adv_sev
        gross_m = gross_gbp / 1e6
        mean_adv = gross_gbp / float(n_tot)
        f4_m = gross_m * (1.0 - rab_rate)
        d99_m = gross_m * rab_rate
        adm_base_m = (n_tot * admin_base_unit) / 1e6
        adm_obc_m = (n_tot * admin_obc_unit) / 1e6
        net_m = d99_m + adm_obc_m - l1_ta_credit
        unit_net = (net_m * 1e6) / float(n_tot)
        be_1yr = (net_m * 1e6) / ta_1yr
        be_2yr = (net_m * 1e6) / ta_2yr
        return RP3TransitionalScenarioResult(
            label=label,
            rescued_band_2_5_to_10_0=n_mod,
            rescued_band_gt_10_0=n_sev,
            total_rescued_households=n_tot,
            share_of_q3_2026_stock_pct=100.0 * n_tot / float(tot_arr),
            mean_advance_gbp=mean_adv,
            gross_outlay_m=gross_m,
            f4_recoverable_asset_m=f4_m,
            d99_rame_rab_m=d99_m,
            stressed_rab_pct=100.0 * rab_rate,
            admin_base_m=adm_base_m,
            admin_managed_obc_m=adm_obc_m,
            ledger_1_ta_credit_m=l1_ta_credit,
            total_one_off_net_fiscal_cost_m=net_m,
            net_cost_per_household_gbp=unit_net,
            breakeven_1yr_ta_cases=be_1yr,
            breakeven_1yr_ta_pct=100.0 * be_1yr / float(n_tot),
            breakeven_2yr_modal_ta_cases=be_2yr,
            breakeven_2yr_modal_ta_pct=100.0 * be_2yr / float(n_tot),
            share_of_yr2_hmrc_tax_gap_pct=100.0 * net_m / hmrc_yr2_m,
            share_of_obr_stability_headroom_pct=100.0 * net_m / obr_stab_m,
        )

    poss_q = int(tla["uk_finance_q3_2026_homeowner_possessions_quarterly"])
    return RP3TransitionalLegacyResult(
        uk_homeowner_stock=stock,
        arrears_band_2_5_to_5_0=b1,
        arrears_band_5_0_to_7_5=b2,
        arrears_band_7_5_to_10_0=b3,
        arrears_band_2_5_to_10_0=b_mod,
        arrears_band_gt_10_0=b_sev,
        total_arrears_stock=tot_arr,
        arrears_share_of_stock_pct=arr_pct,
        uk_possessions_quarterly=poss_q,
        uk_possessions_annualised=poss_q * 4,
        moj_ew_claims_q3=int(tla["moj_q3_2026_ew_claims"]),
        moj_ew_orders_q3=int(tla["moj_q3_2026_ew_orders"]),
        moj_ew_warrants_q3=int(tla["moj_q3_2026_ew_warrants"]),
        moj_ew_repossessions_q3=int(tla["moj_q3_2026_ew_repossessions"]),
        moj_median_weeks=float(tla["moj_q3_2026_median_weeks"]),
        admin_per_claim_base_gbp=admin_base_unit,
        admin_per_claim_obc_gbp=admin_obc_unit,
        central=_eval(
            "Central Transitional Stock (55% / 35% Take-Up)",
            float(tla["central_takeup_band_2_5_to_10_0"]),
            float(tla["central_takeup_band_gt_10_0"]),
        ),
        upper_stress=_eval(
            "Upper Stress Transitional Stock (70% / 50% Take-Up)",
            float(tla["upper_takeup_band_2_5_to_10_0"]),
            float(tla["upper_takeup_band_gt_10_0"]),
        ),
    )


import functools

@functools.lru_cache(maxsize=1)
def get_cached_rp3_v050_suite() -> Dict[str, Any]:
    """Cached authoritative RP-3 Option 2B (Model v0.5.0) simulation suite."""
    return run_rp3_v050_suite()


def run_rp3_v050_suite(config_path: Path | str | None = None) -> Dict[str, Any]:
    """Run the complete RP-3 v0.5.0 primary lead, policy variants, sensitivities & incidence suite."""
    cfg = load_rp3_v050_config(config_path)
    draws = _build_rp3_v050_crn_draws(cfg)
    ga = cfg["global_anchors"]

    # Primary lead & core policy variants
    opt_2b = simulate_rp3_v050_policy(cfg, "option_2b_full_pes", draws=draws)
    opt_2a = simulate_rp3_v050_policy(cfg, "option_2a_tiered", draws=draws)
    opt_1 = simulate_rp3_v050_policy(cfg, "option_1_low_strict", draws=draws)
    opt_3 = simulate_rp3_v050_policy(cfg, "option_3_universal_0d", draws=draws)

    # Waiting-period sensitivities & 100% take-up capacity stress on Option 2B
    opt_2b_0d = simulate_rp3_v050_policy(
        cfg,
        "option_2b_full_pes",
        draws=draws,
        wait_months_override=0,
        custom_label="Option 2B Wait Sensitivity: 0-Day Wait (55% Take-Up)",
    )
    opt_2b_3m = simulate_rp3_v050_policy(
        cfg,
        "option_2b_full_pes",
        draws=draws,
        wait_months_override=3,
        custom_label="Option 2B Wait Sensitivity: 3-Month Wait (70% Take-Up)",
    )
    opt_2b_100pct = simulate_rp3_v050_policy(
        cfg,
        "option_2b_full_pes",
        draws=draws,
        takeup_override=1.0,
        custom_label="Capacity Stress Test: Option 2B at 100% Eligible Take-Up",
    )

    # Rejected Month 7-18 Interest-Only Switch Sensitivities (exact CRN comparison)
    rejected_io_gt85 = simulate_rp3_v050_policy(
        cfg,
        "sensitivity_rejected_io_gt85_ltv",
        draws=draws,
    )
    rejected_io_blanket = simulate_rp3_v050_policy(
        cfg,
        "sensitivity_rejected_io_blanket_all",
        draws=draws,
    )

    # Self-financing interest spread solver
    self_fin = solve_self_financing_spread(cfg, draws=draws, policy_key="option_2b_full_pes")

    # Live SMI comparator (post-April 2023 SI 2023/226: 3-month UC wait, 4.50% compounding, 0% RTI)
    smi_sim = simulate_rp3_v050_policy(
        cfg,
        "option_1_low_strict",
        draws=draws,
        wait_months_override=3,
        interest_rate_override=float(ga["smi_loan_compounding_rate"]),
        rti_enabled=False,
        clawback_override=False,
        custom_label="Memo: Live SMI Structural Comparator (3m UC Wait, 4.50%, 0% RTI)",
    )

    # -15% Year-1 HPI crash stress tests (with and without 36-month clawback)
    opt_2b_crash_cb = simulate_rp3_v050_policy(
        cfg,
        "option_2b_full_pes",
        draws=draws,
        hpi_crash_yr1=-0.15,
        clawback_override=True,
        custom_label="Option 2B Stress: -15% Year-1 HPI Crash (With 36m Bank Clawback)",
    )
    opt_2b_crash_nocb = simulate_rp3_v050_policy(
        cfg,
        "option_2b_full_pes",
        draws=draws,
        hpi_crash_yr1=-0.15,
        clawback_override=False,
        custom_label="Option 2B Stress: -15% Year-1 HPI Crash (Without Bank Clawback)",
    )
    opt_2b_joint_recession = simulate_rp3_v050_policy(
        cfg,
        "option_2b_full_pes",
        draws=draws,
        hpi_crash_yr1=-0.15,
        inflow_multiplier=1.50,
        clawback_override=True,
        custom_label="Stress Test: Joint Recession (1.5x Shock Inflow plus -15% Year-1 HPI Crash)",
    )

    # Discount-curve sensitivities on Option 2B
    opt_2b_prov_st = simulate_rp3_v050_policy(
        cfg,
        "option_2b_full_pes",
        draws=draws,
        discount_rate_override=float(ga["pes_2025_09_provisions_st_rate"]),
        discount_rate_label="PES (2025) 09 Provisions ST (3.64% nominal)",
        custom_label="Option 2B Discount Sensitivity: 3.64% PES Provisions ST",
    )
    opt_2b_prov_mt = simulate_rp3_v050_policy(
        cfg,
        "option_2b_full_pes",
        draws=draws,
        discount_rate_override=float(ga["pes_2025_09_provisions_mt_rate"]),
        discount_rate_label="PES (2025) 09 Provisions MT (4.22% nominal)",
        custom_label="Option 2B Discount Sensitivity: 4.22% PES Provisions MT",
    )
    stpr_nom = (1.0 + float(ga["green_book_stpr_yr1_30_real"])) * (1.0 + float(ga["cpi_inflation_long_run"])) - 1.0
    opt_2b_stpr = simulate_rp3_v050_policy(
        cfg,
        "option_2b_full_pes",
        draws=draws,
        discount_rate_override=stpr_nom,
        discount_rate_label="Green Book STPR CBA Memo (3.0% real / 5.06% nominal)",
        custom_label="Option 2B CBA Memo: Green Book Oct 2026 STPR (3.0% real)",
    )

    # Green Book OB schedules for key variants
    ob_2b = compute_green_book_ob_schedule(opt_2b, cfg)
    ob_2a = compute_green_book_ob_schedule(opt_2a, cfg)
    ob_1 = compute_green_book_ob_schedule(opt_1, cfg)
    ob_3 = compute_green_book_ob_schedule(opt_3, cfg)
    ob_2b_0d = compute_green_book_ob_schedule(opt_2b_0d, cfg)
    ob_2b_3m = compute_green_book_ob_schedule(opt_2b_3m, cfg)
    ob_2b_100pct = compute_green_book_ob_schedule(opt_2b_100pct, cfg)
    ob_rejected_io_gt85 = compute_green_book_ob_schedule(rejected_io_gt85, cfg)
    ob_rejected_io_blanket = compute_green_book_ob_schedule(rejected_io_blanket, cfg)
    ob_2b_crash_cb = compute_green_book_ob_schedule(opt_2b_crash_cb, cfg)
    ob_2b_crash_nocb = compute_green_book_ob_schedule(opt_2b_crash_nocb, cfg)
    ob_2b_joint_recession = compute_green_book_ob_schedule(opt_2b_joint_recession, cfg)
    ob_2b_prov_st = compute_green_book_ob_schedule(opt_2b_prov_st, cfg)
    ob_2b_prov_mt = compute_green_book_ob_schedule(opt_2b_prov_mt, cfg)
    ob_2b_stpr = compute_green_book_ob_schedule(opt_2b_stpr, cfg)

    incidence_2b = compute_subsidy_incidence(opt_2b, ob_2b, cfg)
    incidence_2a = compute_subsidy_incidence(opt_2a, ob_2a, cfg)
    ftb_audit = compute_io_vs_ci_borrower_audit(cfg)
    transitional_legacy = compute_transitional_legacy_arrears_cohort(cfg)
    stock_gilt_carry = compute_steady_state_stock_and_gilt_carry(opt_2b, cfg)

    return {
        "config": cfg,
        "option_2b": opt_2b,
        "option_2a": opt_2a,
        "option_1": opt_1,
        "option_3": opt_3,
        "option_2b_0d": opt_2b_0d,
        "option_2b_3m": opt_2b_3m,
        "option_2b_100pct": opt_2b_100pct,
        "rejected_io_gt85": rejected_io_gt85,
        "rejected_io_blanket": rejected_io_blanket,
        "self_financing": self_fin,
        "smi_comparator": smi_sim,
        "option_2b_crash_cb": opt_2b_crash_cb,
        "option_2b_crash_nocb": opt_2b_crash_nocb,
        "option_2b_joint_recession": opt_2b_joint_recession,
        "option_2b_prov_st": opt_2b_prov_st,
        "option_2b_prov_mt": opt_2b_prov_mt,
        "option_2b_stpr": opt_2b_stpr,
        "ob_2b": ob_2b,
        "ob_2a": ob_2a,
        "ob_1": ob_1,
        "ob_3": ob_3,
        "ob_2b_0d": ob_2b_0d,
        "ob_2b_3m": ob_2b_3m,
        "ob_2b_100pct": ob_2b_100pct,
        "ob_rejected_io_gt85": ob_rejected_io_gt85,
        "ob_rejected_io_blanket": ob_rejected_io_blanket,
        "ob_2b_crash_cb": ob_2b_crash_cb,
        "ob_2b_crash_nocb": ob_2b_crash_nocb,
        "ob_2b_joint_recession": ob_2b_joint_recession,
        "ob_2b_prov_st": ob_2b_prov_st,
        "ob_2b_prov_mt": ob_2b_prov_mt,
        "ob_2b_stpr": ob_2b_stpr,
        "incidence_2b": incidence_2b,
        "incidence_2a": incidence_2a,
        "ftb_audit": ftb_audit,
        "transitional_legacy": transitional_legacy,
        "stock_gilt_carry": stock_gilt_carry,
    }


def _fmt_m_impact(val_m: float, dp: int = 1, is_structural_zero: bool = False) -> str:
    """Format a £m borrowing-impact cell (explicit +/- sign, exact '0.0' for zero)."""
    if is_structural_zero or abs(round(val_m, dp)) == 0.0:
        return f"{0.0:.{dp}f}"
    return f"+{val_m:,.{dp}f}" if val_m > 0.0 else f"-{abs(val_m):,.{dp}f}"


def _fmt_m_level(val_m: float, dp: int = 1, is_structural_zero: bool = False) -> str:
    """Format a £m level/stock cell (unsigned positive, exact '0.0' for zero)."""
    if is_structural_zero or abs(round(val_m, dp)) == 0.0:
        return f"{0.0:.{dp}f}"
    return f"{val_m:,.{dp}f}" if val_m >= 0.0 else f"-{abs(val_m):,.{dp}f}"


def export_rp3_v050_locked_tables(
    output_path: Path | str | None = None,
    suite: Optional[Dict[str, Any]] = None,
) -> Path:
    """Generate `outputs/locked_tables/DELTA_v0.5.0_RP3_Tables.md` deterministically via `table_formatter.py`."""
    from delta_engine.table_formatter import (
        format_int_cell,
        format_pct_cell,
        render_markdown_table,
        render_prose_contract_header,
    )

    if suite is None:
        suite = run_rp3_v050_suite()

    cfg = suite["config"]
    ga = cfg["global_anchors"]
    gb = cfg["green_book_costs"]
    opt_2b: RP3PolicySimResult = suite["option_2b"]
    opt_2a: RP3PolicySimResult = suite["option_2a"]
    opt_1: RP3PolicySimResult = suite["option_1"]
    opt_3: RP3PolicySimResult = suite["option_3"]
    opt_2b_0d: RP3PolicySimResult = suite["option_2b_0d"]
    opt_2b_3m: RP3PolicySimResult = suite["option_2b_3m"]
    opt_2b_100pct: RP3PolicySimResult = suite["option_2b_100pct"]
    rej_io_gt85: RP3PolicySimResult = suite["rejected_io_gt85"]
    rej_io_all: RP3PolicySimResult = suite["rejected_io_blanket"]
    sf: RP3SelfFinancingSolution = suite["self_financing"]
    smi_sim: RP3PolicySimResult = suite["smi_comparator"]
    c_cb: RP3PolicySimResult = suite["option_2b_crash_cb"]
    c_nocb: RP3PolicySimResult = suite["option_2b_crash_nocb"]
    c_joint: RP3PolicySimResult = suite["option_2b_joint_recession"]
    p_st: RP3PolicySimResult = suite["option_2b_prov_st"]
    p_mt: RP3PolicySimResult = suite["option_2b_prov_mt"]
    p_stpr: RP3PolicySimResult = suite["option_2b_stpr"]

    ob_2b: RP3GreenBookOBSchedule = suite["ob_2b"]
    ob_2a: RP3GreenBookOBSchedule = suite["ob_2a"]
    ob_1: RP3GreenBookOBSchedule = suite["ob_1"]
    ob_3: RP3GreenBookOBSchedule = suite["ob_3"]
    ob_0d: RP3GreenBookOBSchedule = suite["ob_2b_0d"]
    ob_3m: RP3GreenBookOBSchedule = suite["ob_2b_3m"]
    ob_100pct: RP3GreenBookOBSchedule = suite["ob_2b_100pct"]
    ob_rej_gt85: RP3GreenBookOBSchedule = suite["ob_rejected_io_gt85"]
    ob_rej_all: RP3GreenBookOBSchedule = suite["ob_rejected_io_blanket"]
    ob_c_cb: RP3GreenBookOBSchedule = suite["ob_2b_crash_cb"]
    ob_c_nocb: RP3GreenBookOBSchedule = suite["ob_2b_crash_nocb"]
    ob_c_joint: RP3GreenBookOBSchedule = suite["ob_2b_joint_recession"]
    ob_p_st: RP3GreenBookOBSchedule = suite["ob_2b_prov_st"]
    ob_p_mt: RP3GreenBookOBSchedule = suite["ob_2b_prov_mt"]
    ob_stpr: RP3GreenBookOBSchedule = suite["ob_2b_stpr"]
    ob_smi = compute_green_book_ob_schedule(smi_sim, cfg)

    inc_2b: RP3SubsidyIncidenceSummary = suite["incidence_2b"]
    inc_2a: RP3SubsidyIncidenceSummary = suite["incidence_2a"]
    ftb_audit: Dict[str, RP3FTBAmortisationCase] = suite["ftb_audit"]
    uk_ftb = ftb_audit["uk_ftb"]
    lon_ftb = ftb_audit["london_ftb"]
    trans: RP3TransitionalLegacyResult = suite["transitional_legacy"]
    stock_carry: RP3SteadyStateStockAndGiltCarry = suite["stock_gilt_carry"]

    sections: List[str] = []
    sections.append("# Project DELTA Model v0.5.0 — Locked RP-3 Mortgage Protection Tables")
    sections.append("")
    sections.append(
        "> **Provenance:** Auto-generated deterministically by `src/delta_engine/mortgage_arrears.py` "
        f"from `config/rp3_mortgage_v050.yaml` (`N = {int(ga['n_sim_total']):,}` stratified 10-decile paths, "
        f"NumPy CRN seed `{int(ga['rng_seed'])}`, UK mortgaged stock `{int(ga['uk_mortgaged_households']):,}`). "
        "Formatted via `src/delta_engine/table_formatter.py` under `config/presentation_standards.yaml` v1.3. "
        "Zero hand-edited figures. `RP-1`, `RP-2`, `RP-4`, and `v0.4.1` locked outputs remain strictly isolated."
    )
    sections.append("")
    sections.append(render_prose_contract_header())

    # ------------------------------------------------------------------
    # TABLE 5: Option 2B Headline Dual-Ledger Scorecard
    # ------------------------------------------------------------------
    t5_headers = [
        "Scorecard Line Item (CBG 2026-27 Control)",
        "Ledger 1 Base (£m)",
        "Ledger 1 Managed OBC (£m)",
        "Memo or Rate",
    ]
    t5_rows = [
        [
            "Gross Annual Shocked UK Mortgaged Households (Gate 1)",
            "—",
            "—",
            f"{format_int_cell(opt_2b.gross_shocked_uk)} households",
        ],
        [
            "Annual RP-3 Claims (1-Month Wait, Arch C, 62% Voluntary Take-Up)",
            "—",
            "—",
            f"{format_int_cell(opt_2b.annual_claims)} claims (100% cap: {format_int_cell(opt_2b_100pct.annual_claims)})",
        ],
        [
            "Mean Loan Advance per Claimant (Mean Paid Spell)",
            "—",
            "—",
            f"£{format_int_cell(opt_2b.mean_advance_gbp)} over {opt_2b.mean_paid_months:.1f} months",
        ],
        [
            "Gross Annual RP-3 Loan Outlay (F.4 Financial Asset plus D.99)",
            _fmt_m_level(opt_2b.gross_outlay_m),
            _fmt_m_level(opt_2b.gross_outlay_m),
            "100.0% of cohort advance",
        ],
        [
            "  of which: Recoverable F.4 Financial Asset (PES 2.45% PV)",
            _fmt_m_level(opt_2b.pv_total_recovery_m),
            _fmt_m_level(opt_2b.pv_total_recovery_m),
            f"{opt_2b.total_pv_pct:.2f}% PV recovery",
        ],
        [
            "  of which: Ex-Admin Loan RAB Impairment (RAME D.99 PSNI)",
            _fmt_m_impact(opt_2b.ex_admin_rab_cost_m),
            _fmt_m_impact(opt_2b.ex_admin_rab_cost_m),
            f"{opt_2b.frem_rab_pct:.2f}% ex-admin FReM RAB",
        ],
        [
            "Operational Origination and RTI Servicing Admin (RDEL PV)",
            _fmt_m_impact(ob_2b.admin_pv_base_m),
            _fmt_m_impact(ob_2b.admin_pv_managed_m),
            "+20% Managed OBC uplift",
        ],
        [
            "IT Platform Capital Amortisation Memo (10-Year CDEL Equivalent)",
            _fmt_m_impact(ob_2b.it_amort_base_m_yr),
            _fmt_m_impact(ob_2b.it_amort_managed_m_yr),
            f"£{ob_2b.it_capex_base_m:.1f}m Base to £{ob_2b.it_capex_managed_m:.1f}m OBC",
        ],
        [
            "Unverified Temporary Accommodation Savings Credit (Ledger 1)",
            _fmt_m_impact(ob_2b.ledger_1_ta_credit_m, is_structural_zero=True),
            _fmt_m_impact(ob_2b.ledger_1_ta_credit_m, is_structural_zero=True),
            "Hard Dual-Ledger Firewall",
        ],
        [
            "Unverified DWP SMI Admin Offset Credit (Ledger 1)",
            _fmt_m_impact(ob_2b.smi_unverified_admin_offset_m, is_structural_zero=True),
            _fmt_m_impact(ob_2b.smi_unverified_admin_offset_m, is_structural_zero=True),
            "Hard Dual-Ledger Firewall",
        ],
        [
            "Total All-In Annual Net Fiscal Cost (PSNB Impact, Gate 1)",
            _fmt_m_impact(ob_2b.all_in_base_m),
            _fmt_m_impact(ob_2b.all_in_managed_m),
            f"{ob_2b.all_in_managed_rab_pct:.2f}% all-in Managed OBC RAB",
        ],
        [
            "Memo: Gate 2 Refinancing-Shock Backstop (6,600 Annual Claims)",
            _fmt_m_impact(ob_2b.gate2_rab_cost_m + ob_2b.gate2_managed_admin_m / 1.20),
            _fmt_m_impact(ob_2b.gate2_all_in_managed_m),
            f"£{ob_2b.gate2_gross_outlay_m:.1f}m gross outlay",
        ],
        [
            "Memo: Combined Dual-Gate All-In Annual Net Fiscal Cost",
            _fmt_m_impact(ob_2b.all_in_base_m + ob_2b.gate2_rab_cost_m + ob_2b.gate2_managed_admin_m / 1.20),
            _fmt_m_impact(ob_2b.all_in_managed_m + ob_2b.gate2_all_in_managed_m),
            f"{format_int_cell(opt_2b.annual_claims + ob_2b.gate2_net_claims)} combined claims",
        ],
        [
            "Memo: Ledger 2 Break-Even vs 1-Year Whole-of-Gov TA (£19,500)",
            "—",
            "—",
            f"{format_int_cell(ob_2b.breakeven_cases_1yr_wog)} cases ({ob_2b.breakeven_pct_1yr_wog:.2f}% of claims)",
        ],
        [
            "Memo: Ledger 2 Break-Even vs 1-Year LA-Only TA (£10,987)",
            "—",
            "—",
            f"{format_int_cell(ob_2b.breakeven_cases_1yr_la)} cases ({ob_2b.breakeven_pct_1yr_la:.2f}% of claims)",
        ],
        [
            "Memo: Ledger 2 Break-Even vs 2-Year Modal Family TA (£39,000)",
            "—",
            "—",
            f"{format_int_cell(ob_2b.breakeven_cases_2yr_modal)} cases ({ob_2b.breakeven_pct_2yr_modal:.2f}% of claims)",
        ],
    ]
    sections.append(
        render_markdown_table(
            headers=t5_headers,
            rows=t5_rows,
            numeric_cols=[1, 2],
            is_impact_table=True,
            title="### Table 5: RP-3 Option 2B Headline Dual-Ledger Scorecard (Primary Lead)",
            unit_note="£ million per year, constant 2026 prices (HM Treasury PES (2025) 09 FReM 2.45% nominal)",
            footnote=(
                "*Source: Project DELTA Model v0.5.0 (RP-3 parameter registry, N = 40,000, seed 20261211). "
                f"Option 2B applies a 1-month waiting period ({100.0 * opt_2b.takeup_rate:.0f}% voluntary opt-in take-up; "
                f"100% eligible ceiling = {format_int_cell(opt_2b_100pct.annual_claims)} claims / £{opt_2b_100pct.gross_outlay_m:.1f}m), "
                "cliff-free Architecture C savings gate, Months 1 to 6 full contractual C&I support, Months 7 to 18 equity-backed "
                f"full C&I support with voluntary borrower-elected IO at Month 6, full floating 2.45% PES interest capped stochastically at UK CPI "
                f"(BoE/OBR 2.00% mean, 1.00pp SD, floored at 0.00%; mean effective rate {100.0 * opt_2b.mean_effective_core_rate:.2f}%), "
                "11% combined UG-ICR stacking cap, £10,000 borrower equity floor, and 36-month bank principal clawback covering Months 1 to 18 principal. "
                "Property sale costs retained at 3.0% for T19 parity (2.5% conveyancing sensitivity logged in config). "
                f"Steady-State Stock & Live-Gilt D.41 Carry Memo: across {format_int_cell(stock_carry.steady_state_active_loans)} active steady-state loans "
                f"(mean active balance £{format_int_cell(stock_carry.mean_active_loan_balance_gbp)}), gross active loan stock stabilises at "
                f"£{stock_carry.steady_state_gross_loan_stock_bn:.2f}bn (recoverable F.4 balance-sheet asset £{stock_carry.steady_state_recoverable_f4_stock_bn:.2f}bn "
                f"matched pound-for-pound in PSNFL/PSNW). Against live late-2026 gilt yields ({stock_carry.live_gilt_range_low_pct:.1f}% to "
                f"{stock_carry.live_gilt_range_high_pct:.1f}%, {stock_carry.live_gilt_midpoint_pct:.2f}% midpoint minus {stock_carry.mean_borrower_accrual_pct:.2f}% "
                f"mean borrower accrual = {stock_carry.cash_carry_spread_pp:.2f}pp spread), indicative steady-state cash D.41 debt-interest carry is "
                f"£{stock_carry.indicative_annual_d41_carry_m:.1f} million per year before higher recent gilt yields roll into HM Treasury's 10-year backward-looking PES average "
                "(lifting floating borrower interest smoothly up to the UK CPI cap).*"
            ),
        )
    )
    sections.append("")
    sections.append(
        "> **Statutory Sequencing Design Note (30-Month Mortgage Charter Stacking — Outside Cash-Flow Model):** "
        "Because RP-3 maintains 100% on-time contractual servicing (Status 0) for up to 18 months, a borrower's "
        "first missed contractual mortgage payment cannot occur before Month 19. Consequently, the existing voluntary "
        "**12-month HM Treasury Mortgage Charter repossession moratorium** (~97% UK market coverage, reinforced by binding "
        "FCA MCOB 13 rules and the statutory Pre-Action Protocol, with optional primary-Act codification for the remaining "
        "~3% non-signatory lenders) stacks sequentially on top of RP-3 to deliver **30 months (2.5 years)** of continuous "
        "housing protection before forced repossession."
    )
    sections.append("")

    # ------------------------------------------------------------------
    # TABLE 5A: 10-Decile Distributional Matrices (Option 2B & Option 2A)
    # ------------------------------------------------------------------
    def _render_decile_table(sim: RP3PolicySimResult, title: str, footnote: str) -> str:
        headers = [
            "Income Decile",
            "Annual Claims",
            "Mean Advance (£)",
            "Gross Outlay (£m)",
            "RTI PV (%)",
            "Equity Sale PV (%)",
            "FReM RAB (%)",
            "Full Nominal Repay (%)",
            "Median Clearance (Years)",
        ]
        rows: List[List[str]] = []
        for r in sim.decile_rows:
            rows.append(
                [
                    f"D{r.decile}",
                    format_int_cell(r.annual_claims),
                    format_int_cell(r.mean_advance_gbp),
                    _fmt_m_level(r.gross_outlay_m),
                    format_pct_cell(r.rti_pv_pct, dp=1),
                    format_pct_cell(r.equity_pv_pct + r.clawback_pv_pct, dp=1),
                    format_pct_cell(r.frem_rab_pct, dp=2),
                    format_pct_cell(r.full_nominal_repay_pct, dp=1),
                    f"{r.median_clearance_years:.1f}",
                ]
            )
        rows.append(
            [
                "UK Weighted Total",
                format_int_cell(sim.annual_claims),
                format_int_cell(sim.mean_advance_gbp),
                _fmt_m_level(sim.gross_outlay_m),
                format_pct_cell(sim.rti_pv_pct, dp=1),
                format_pct_cell(sim.equity_pv_pct + sim.clawback_pv_pct, dp=1),
                format_pct_cell(sim.frem_rab_pct, dp=2),
                format_pct_cell(sim.full_nominal_repay_pct, dp=1),
                f"{sim.median_clearance_years:.1f}",
            ]
        )
        return render_markdown_table(
            headers=headers,
            rows=rows,
            numeric_cols=[1, 2, 3, 4, 5, 6, 7, 8],
            is_impact_table=False,
            title=title,
            footnote=footnote,
        )

    sections.append(
        _render_decile_table(
            opt_2b,
            "### Table 5A (Part 1): 10-Decile Distributional Matrix — Option 2B Primary Lead (Full 2.45% PES Capped at CPI)",
            "*Source: Project DELTA Model v0.5.0 (N = 40,000, 4,000 paths per decile). Equity Sale PV (%) includes "
            "36-month bank principal clawback recovery. FReM RAB (%) is ex-admin loan impairment discounted at 2.45% nominal PES (2025) 09.*",
        )
    )
    sections.append("")
    sections.append(
        _render_decile_table(
            opt_2a,
            "### Table 5A (Part 2): 10-Decile Distributional Matrix — Option 2A Sensitivity (Tiered 0.00% Core and 2.45% Upper)",
            "*Source: Project DELTA Model v0.5.0 (exact Common Random Numbers against Part 1). Option 2A charges 0.00% nominal "
            "on advances up to the decile Regional P75 cap and 2.45% PES above P75; higher FReM RAB reflects the 2.45% real-time interest concession on core advances.*",
        )
    )
    sections.append("")

    # ------------------------------------------------------------------
    # TABLE 5B: Green Book IT Capital, Admin & Optimism Bias Schedule
    # ------------------------------------------------------------------
    t5b_headers = [
        "Cost Component (CBG 2026-27 Control)",
        "Base Estimate (£m)",
        "Managed OBC (£m)",
        "Unmitigated Upper (£m)",
        "Green Book Basis or Benchmark",
    ]
    t5b_rows = [
        [
            "IT Build Capital Years 0 to 2 (One-Off CDEL)",
            _fmt_m_level(ob_2b.it_capex_base_m),
            _fmt_m_level(ob_2b.it_capex_managed_m),
            _fmt_m_level(ob_2b.it_capex_upper_m),
            "+100% Managed OBC; +200% Equipment Upper",
        ],
        [
            "Memo: 10-Year Software Lifecycle Amortisation",
            _fmt_m_level(ob_2b.it_amort_base_m_yr),
            _fmt_m_level(ob_2b.it_amort_managed_m_yr),
            _fmt_m_level(ob_2b.it_amort_upper_m_yr),
            "Linear 10-year IT lifecycle equivalent per year",
        ],
        [
            "Annual Claim Origination Admin (RDEL, £60 per claim)",
            _fmt_m_level(ob_2b.origination_base_m),
            _fmt_m_level(ob_2b.origination_base_m * 1.20),
            _fmt_m_level(ob_2b.origination_base_m * 1.41),
            "One Login, AISP, Token API, Land Reg, Hub",
        ],
        [
            "Annual Steady-State RTI Servicing Admin (RDEL, £38 per loan)",
            _fmt_m_level(ob_2b.servicing_ss_base_m),
            _fmt_m_level(ob_2b.servicing_ss_base_m * 1.20),
            _fmt_m_level(ob_2b.servicing_ss_base_m * 1.41),
            f"SLC ARA 2025-26: £{gb['slc_benchmark_cash_rdel_gbp']:.2f} cash / £{gb['slc_benchmark_total_del_gbp']:.2f} DEL",
        ],
        [
            "Total Steady-State Annual Admin (RDEL Cash)",
            _fmt_m_level(ob_2b.admin_ss_base_m),
            _fmt_m_level(ob_2b.admin_ss_managed_m),
            _fmt_m_level(ob_2b.admin_ss_upper_m),
            "+20% Managed OBC; +41% Outsourcing Upper",
        ],
        [
            "Cohort-PV Origination and Servicing Admin (RDEL at 2.45% PES)",
            _fmt_m_level(ob_2b.admin_pv_base_m),
            _fmt_m_level(ob_2b.admin_pv_managed_m),
            _fmt_m_level(ob_2b.admin_pv_upper_m),
            f"{format_int_cell(opt_2b.steady_state_active_loans)} steady-state active loans",
        ],
        [
            "Ex-Admin Loan RAB Impairment (RAME D.99 PSNI)",
            _fmt_m_level(ob_2b.loan_rab_m),
            _fmt_m_level(ob_2b.loan_rab_m),
            _fmt_m_level(ob_2b.loan_rab_m),
            f"{opt_2b.frem_rab_pct:.2f}% of £{opt_2b.gross_outlay_m:.1f}m gross outlay",
        ],
        [
            "All-In Annual Net Fiscal Cost (Loan RAB plus PV Admin plus IT Amort)",
            _fmt_m_level(ob_2b.all_in_base_m),
            _fmt_m_level(ob_2b.all_in_managed_m),
            _fmt_m_level(ob_2b.all_in_upper_m),
            f"{ob_2b.all_in_managed_rab_pct:.2f}% Managed OBC all-in RAB",
        ],
        [
            "Memo: IT Build Works-Duration Optimism Bias",
            "—",
            "—",
            "—",
            f"+{ob_2b.it_duration_ob_upper_pct:.0f}% upper duration bound (24m to 37m)",
        ],
        [
            "Memo: DWP Live SMI Cash Outlay Comparator (2024-25 ARA)",
            _fmt_m_level(ob_2b.smi_comparator_cash_m),
            _fmt_m_level(ob_2b.smi_comparator_cash_m),
            _fmt_m_level(ob_2b.smi_comparator_cash_m),
            f"≈{int(gb['smi_comparator_active_loans']):,} active loans; £0.0m offset credited",
        ],
        [
            "Memo: Unverified DWP SMI Admin Offset Credited in Ledger 1",
            _fmt_m_level(ob_2b.smi_unverified_admin_offset_m, is_structural_zero=True),
            _fmt_m_level(ob_2b.smi_unverified_admin_offset_m, is_structural_zero=True),
            _fmt_m_level(ob_2b.smi_unverified_admin_offset_m, is_structural_zero=True),
            "Hard Dual-Ledger Firewall",
        ],
    ]
    sections.append(
        render_markdown_table(
            headers=t5b_headers,
            rows=t5b_rows,
            numeric_cols=[1, 2, 3],
            is_impact_table=False,
            title="### Table 5B: HM Treasury Green Book IT Capital, Operational Administration and Optimism Bias Schedule",
            footnote=(
                "*Source: HM Treasury Green Book (October 2026) Supplementary Optimism Bias Guidance (Equipment and Development "
                "+200% upper / +100% Managed OBC; Outsourcing and Operational +41% upper / +20% Managed OBC; Works Duration +54%); "
                "SLC Annual Report and Accounts 2025-26 (£35.26 cash RDEL / £38.30 total DEL per borrower); DWP ARA 2024-25 (£46.4m SMI cash outlay).*"
            ),
        )
    )
    sections.append("")

    # ------------------------------------------------------------------
    # TABLE 5C: Policy, Waiting-Period, Interest-Rate & Discount Sensitivity Matrix
    # ------------------------------------------------------------------
    t5c_headers = [
        "Scenario or Sensitivity",
        "Annual Claims",
        "Gross Outlay (£m)",
        "Nominal Rate (%)",
        "Ex-Admin RAB (%)",
        "Ex-Admin RAB (£m)",
        "Managed All-In Cost (£m)",
        "Full Repay (%)",
    ]

    def _t5c_row(
        name: str,
        sim: RP3PolicySimResult,
        ob: RP3GreenBookOBSchedule,
        rate_str: str,
    ) -> List[str]:
        return [
            name,
            format_int_cell(sim.annual_claims),
            _fmt_m_level(sim.gross_outlay_m),
            rate_str,
            format_pct_cell(sim.frem_rab_pct, dp=2),
            _fmt_m_impact(sim.ex_admin_rab_cost_m),
            _fmt_m_impact(ob.all_in_managed_m),
            format_pct_cell(sim.full_nominal_repay_pct, dp=1),
        ]

    t5c_rows = [
        _t5c_row("Option 2B Primary Lead (1m Wait, 62% Take-Up, 2.45% PES <= CPI)", opt_2b, ob_2b, f"{100.0 * opt_2b.mean_effective_core_rate:.2f}"),
        _t5c_row("Option 2A Sensitivity (1m Wait, 62% Take-Up, 0% Core and 2.45% Upper)", opt_2a, ob_2a, "0.00"),
        _t5c_row("Option 1 Low-Strict (1m Wait, 62% Take-Up, <£6k Gate, M7-12 P75, 4%)", opt_1, ob_1, f"{100.0 * opt_1.mean_effective_core_rate:.2f}"),
        _t5c_row("Option 3 Universal 0-Day (0d Wait, 55% Take-Up, Uncapped, 3/6/8%)", opt_3, ob_3, "0.00"),
        _t5c_row("Wait Sensitivity: Option 2B at 0-Day Wait (55% Take-Up)", opt_2b_0d, ob_0d, f"{100.0 * opt_2b_0d.mean_effective_core_rate:.2f}"),
        _t5c_row("Wait Sensitivity: Option 2B at 3-Month Wait (70% Take-Up)", opt_2b_3m, ob_3m, f"{100.0 * opt_2b_3m.mean_effective_core_rate:.2f}"),
        _t5c_row("Capacity Stress Test: Option 2B at 100% Eligible Take-Up", opt_2b_100pct, ob_100pct, f"{100.0 * opt_2b_100pct.mean_effective_core_rate:.2f}"),
        _t5c_row(
            f"Self-Financing Spread Sensitivity (PES +{sf.spread_above_pes_bps:.0f} bps, Exceeds 2.0% CPI Target)",
            sf.sim_result,
            sf.ob_schedule,
            f"{100.0 * sf.nominal_interest_rate:.2f}",
        ),
        _t5c_row("Discount Sensitivity: Option 2B at 3.64% PES Provisions ST", p_st, ob_p_st, f"{100.0 * p_st.mean_effective_core_rate:.2f}"),
        _t5c_row("Discount Sensitivity: Option 2B at 4.22% PES Provisions MT", p_mt, ob_p_mt, f"{100.0 * p_mt.mean_effective_core_rate:.2f}"),
        _t5c_row("CBA Memo: Option 2B at Green Book STPR (3.0% Real, 5.06% Nom)", p_stpr, ob_stpr, f"{100.0 * p_stpr.mean_effective_core_rate:.2f}"),
        _t5c_row("Stress Test: -15% Year-1 HPI Crash (With 36m Bank Clawback)", c_cb, ob_c_cb, f"{100.0 * c_cb.mean_effective_core_rate:.2f}"),
        _t5c_row("Stress Test: -15% Year-1 HPI Crash (Without Bank Clawback)", c_nocb, ob_c_nocb, f"{100.0 * c_nocb.mean_effective_core_rate:.2f}"),
        _t5c_row("Stress Test: Joint Recession (1.5x Shock Inflow plus -15% Year-1 HPI Crash)", c_joint, ob_c_joint, f"{100.0 * c_joint.mean_effective_core_rate:.2f}"),
        _t5c_row("Rejected Sensitivity: Mandatory M7-18 IO Switch (LTV > 85% Only)", rej_io_gt85, ob_rej_gt85, f"{100.0 * rej_io_gt85.mean_effective_core_rate:.2f}"),
        _t5c_row("Rejected Sensitivity: Blanket M7-18 IO Switch (All Claimants, SMI-Style)", rej_io_all, ob_rej_all, f"{100.0 * rej_io_all.mean_effective_core_rate:.2f}"),
        _t5c_row("Memo: Live SMI Structural Comparator (3m UC Wait, 4.50%, 0% RTI)", smi_sim, ob_smi, "4.50"),
    ]
    sections.append(
        render_markdown_table(
            headers=t5c_headers,
            rows=t5c_rows,
            numeric_cols=[1, 2, 3, 4, 5, 6, 7],
            is_impact_table=True,
            title="### Table 5C: Policy Architecture, Waiting-Period, Interest-Rate and Discount-Curve Sensitivity Matrix",
            unit_note="£ million per year, constant 2026 prices (Common Random Numbers, N = 40,000)",
            footnote=(
                f"*Source: Project DELTA Model v0.5.0. Nominal Rate (%) reports the mean effective core-tier accrual rate "
                f"(under Option 2B, the lower of 2.45% PES and annual UK CPI with stochastic UK CPI anchored to BoE/OBR 2.00% mean and 1.00pp SD "
                f"averages {100.0 * opt_2b.mean_effective_core_rate:.2f}% nominal; Option 2A and Option 3 charge 0.00% on core "
                f"advances up to P75 and the lower of 2.45% and annual UK CPI above P75). Voluntary opt-in take-up is calibrated to 55% (0-day wait), "
                f"62% (1-month wait lead), and 70% (3-month wait), with the 100% Capacity Stress Test showing full statutory eligibility "
                f"({format_int_cell(opt_2b_100pct.annual_claims)} claims, £{opt_2b_100pct.gross_outlay_m:.1f}m gross outlay). "
                f"The Self-Financing Spread solver converges at {100.0 * sf.nominal_interest_rate:.2f}% nominal "
                f"(+{sf.spread_above_pes_bps:.0f} bps above 2.45% PES; Managed All-In Cost = {'-' if sf.admin_inclusive_net_cost_m < 0 else '+'}£{abs(sf.admin_inclusive_net_cost_m):.2f}m), "
                f"breaching the 2.00% BoE/OBR CPI target and confirming why Option 2B funds lean RDEL civic infrastructure directly. "
                f"Under the -15% Year-1 HPI crash, the 36-month bank principal clawback recovers £{c_cb.pv_clawback_saved_m:.1f}m "
                f"of PV write-offs (cutting ex-admin RAB from {c_nocb.frem_rab_pct:.2f}% to {c_cb.frem_rab_pct:.2f}%). "
                f"Under the Joint Recession stress test (1.5x involuntary shock inflow coinciding with -15% Year-1 HPI crash and active clawback), "
                f"annual claims scale to {format_int_cell(c_joint.annual_claims)} (£{c_joint.gross_outlay_m:.1f}m gross outlay), full nominal repayment holds at "
                f"{c_joint.full_nominal_repay_pct:.1f}%, and Managed All-In Cost remains tightly bounded at £{ob_c_joint.all_in_managed_m:.1f}m "
                f"(ex-admin RAB £{c_joint.ex_admin_rab_cost_m:.1f}m absorbing cleanly inside demand-led RAME without squeezing RDEL caps). "
                f"Steady-state gross active loan stock stabilises at £{stock_carry.steady_state_gross_loan_stock_bn:.2f}bn "
                f"(recoverable F.4 asset £{stock_carry.steady_state_recoverable_f4_stock_bn:.2f}bn; indicative live-gilt D.41 carry "
                f"£{stock_carry.indicative_annual_d41_carry_m:.1f} million per year at {stock_carry.live_gilt_midpoint_pct:.2f}% gilt midpoint).*"
            ),
        )
    )
    sections.append("")

    # ------------------------------------------------------------------
    # TABLE 5D: Economic Incidence & Counterfactual Comparison
    # ------------------------------------------------------------------
    t5d_headers = [
        "Programme or Subsidy Incidence Component",
        "Annual Fiscal Cost (£m)",
        "Cost per Household (£)",
        "Share of RP-3 Option 2B (%)",
        "Economic Destination and Recoverability",
    ]
    t5d_rows = [
        [
            "RP-3 Option 2B Total Managed OBC Net Fiscal Cost",
            _fmt_m_level(inc_2b.total_managed_net_cost_m),
            format_int_cell(inc_2b.net_cost_per_claim_gbp),
            "100.0",
            f"{opt_2b.total_pv_pct:.1f}% of gross loan outlay recovered in PV",
        ],
        [
            "  of which: Lean Non-Profit Public Civic Infrastructure (IT plus RDEL)",
            _fmt_m_level(inc_2b.civic_infrastructure_m),
            format_int_cell(inc_2b.civic_infrastructure_m * 1e6 / opt_2b.annual_claims),
            format_pct_cell(inc_2b.civic_infrastructure_pct, dp=1),
            "Digital verification, Land Reg, HMRC RTI servicing",
        ],
        [
            "  of which: Borrower Protection Loan RAB (CPI Cap and £10k Equity Floor)",
            _fmt_m_level(inc_2b.borrower_protection_rab_m),
            format_int_cell(inc_2b.borrower_protection_rab_m * 1e6 / opt_2b.annual_claims),
            format_pct_cell(inc_2b.borrower_protection_rab_pct, dp=1),
            "Non-recourse equity shield and CPI cap protection",
        ],
        [
            "  of which: Post-Clawback Residual Lender Principal Exposure",
            _fmt_m_level(inc_2b.residual_lender_exposure_m),
            format_int_cell(inc_2b.residual_lender_exposure_m * 1e6 / opt_2b.annual_claims),
            format_pct_cell(inc_2b.residual_lender_exposure_pct, dp=1),
            "Capped by 36-month 100% bank principal clawback",
        ],
        [
            "Memo: RP-3 Option 2A (Tiered 0.00% Core and 2.45% Upper)",
            _fmt_m_level(inc_2a.total_managed_net_cost_m),
            format_int_cell(inc_2a.net_cost_per_claim_gbp),
            "—",
            "Higher borrower interest subsidy; 0% core rate",
        ],
        [
            "Counterfactual: English Temporary Accommodation (1-Year Whole-of-Gov)",
            _fmt_m_level(float(gb["ta_whole_of_gov_annual_spend_gbp_m"])),
            format_int_cell(inc_2b.ta_1yr_wog_gbp),
            "—",
            "£2,930m gross, of which £1,780m nightly-paid and B&B; £1,470m council General Fund net; 0.0% recovered",
        ],
        [
            "Counterfactual: English Temporary Accommodation (2-Year Modal Family)",
            "—",
            format_int_cell(inc_2b.ta_2yr_modal_gbp),
            "—",
            f"0.0% recovered; {inc_2b.ta_cost_multiple_2yr:.1f}x RP-3 unit cost; private B&B landlords",
        ],
        [
            "Counterfactual: UC Local Housing Allowance (Private-Landlord Grant)",
            "—",
            format_int_cell(11400.0),
            "—",
            "0.0% recovered; permanent non-repayable landlord transfer",
        ],
    ]
    sections.append(
        render_markdown_table(
            headers=t5d_headers,
            rows=t5d_rows,
            numeric_cols=[1, 2, 3],
            is_impact_table=False,
            title="### Table 5D: Where Does the Subsidy End Up? — Economic Incidence and Counterfactual Comparison",
            footnote=(
                "*Source: Project DELTA Model v0.5.0 and MHCLG 2025/26 RO4 Temporary Accommodation statistics. "
                "RDEL administration is scored strictly as lean non-profit public civic infrastructure required to operate "
                "repayable household liquidity (never framed as an employment or job-creation stimulus). Under Option 2B, "
                f"per-household Exchequer net fiscal cost is {inc_2b.ta_cost_multiple_1yr:.1f}x lower than 1 year in English "
                f"Temporary Accommodation and {inc_2b.ta_cost_multiple_2yr:.1f}x lower than a 2-year modal family TA stay. "
                "English TA whole-of-government net spend (£2,609.0m, matching £19,500 per household-year across ~133,800 average TA households) "
                "reflects £2,930m gross expenditure (of which £1,780m nightly-paid and B&B) and £1,470m council General Fund net, with 0.0% recovered. "
                "Component shares are rounded independently to 1 d.p.*"
            ),
        )
    )
    sections.append("")

    # ------------------------------------------------------------------
    # TABLE 5E: Rejected Interest-Only Switch Audit (Borrower & Macro Trade-Off)
    # ------------------------------------------------------------------
    delta_gt85_m = ob_rej_gt85.all_in_managed_m - ob_2b.all_in_managed_m
    delta_all_m = ob_rej_all.all_in_managed_m - ob_2b.all_in_managed_m
    delta_outlay_gt85_m = rej_io_gt85.gross_outlay_m - opt_2b.gross_outlay_m
    delta_outlay_all_m = rej_io_all.gross_outlay_m - opt_2b.gross_outlay_m

    t5e_headers = [
        "Borrower Amortisation Audit or Macro Fiscal Metric",
        "UK 95% LTV FTB (£280k Home)",
        "London 95% LTV FTB (£466k Home)",
        "Analytical Interpretation",
    ]
    t5e_rows = [
        [
            "Initial Senior Mortgage Loan at 5.88% over 30 Years (£)",
            format_int_cell(uk_ftb.initial_loan_gbp),
            format_int_cell(lon_ftb.initial_loan_gbp),
            "95% LTV late-2026 2-year fixed FTB benchmark",
        ],
        [
            "Contractual Monthly C&I Payment vs M7 to 18 IO Payment (£)",
            f"{uk_ftb.contractual_monthly_ci_gbp:,.2f}",
            f"{lon_ftb.contractual_monthly_ci_gbp:,.2f}",
            f"Forced IO drops monthly flow to £{uk_ftb.monthly_io_m7_18_gbp:,.2f} UK and £{lon_ftb.monthly_io_m7_18_gbp:,.2f} London",
        ],
        [
            "Months 7 to 18 RP-3 Advance: Uninterrupted Full C&I (£)",
            format_int_cell(uk_ftb.m7_18_advance_ci_gbp),
            format_int_cell(lon_ftb.m7_18_advance_ci_gbp),
            "100% contractual servicing; zero contract modification",
        ],
        [
            "Months 7 to 18 RP-3 Advance: Forced Interest-Only Switch (£)",
            format_int_cell(uk_ftb.m7_18_advance_io_gbp),
            format_int_cell(lon_ftb.m7_18_advance_io_gbp),
            "Halts equity paydown completely across Months 7 to 18",
        ],
        [
            "Months 7 to 18 Senior Principal Swapped Under Full C&I (£)",
            format_int_cell(uk_ftb.m7_18_principal_ci_gbp),
            format_int_cell(lon_ftb.m7_18_principal_ci_gbp),
            "1-for-1 swap from 5.88% bank debt into 1.79%-mean ICR debt",
        ],
        [
            "Extra Commercial Bank Interest Paid During Months 7 to 18 (£)",
            format_int_cell(uk_ftb.extra_bank_interest_during_m7_18_gbp),
            format_int_cell(lon_ftb.extra_bank_interest_during_m7_18_gbp),
            "Immediate deadweight interest from frozen Month-6 balance",
        ],
        [
            "Combined Month-18 Household Debt Under Full C&I (£)",
            format_int_cell(uk_ftb.combined_m18_debt_ci_gbp),
            format_int_cell(lon_ftb.combined_m18_debt_ci_gbp),
            "Senior bank plus RP-3 principal; lower than IO by extra M7-18 interest",
        ],
        [
            "Combined Month-18 Household Debt Under Forced M7 to 18 IO (£)",
            format_int_cell(uk_ftb.combined_m18_debt_io_gbp),
            format_int_cell(lon_ftb.combined_m18_debt_io_gbp),
            "Identical principal burden plus frozen-balance bank interest",
        ],
        [
            "Permanent Month 19 to 360 Monthly Bank Payment Hike (£)",
            f"+{uk_ftb.m19_monthly_payment_hike_gbp:.2f}",
            f"+{lon_ftb.m19_monthly_payment_hike_gbp:.2f}",
            "Re-amortised across remaining 342 months at 5.88%",
        ],
        [
            "Total Extra Month 19 to 360 Commercial Bank Payments (£)",
            format_int_cell(uk_ftb.extra_m19_360_bank_payments_gbp),
            format_int_cell(lon_ftb.extra_m19_360_bank_payments_gbp),
            "342-month payment hike transferred to commercial lender",
        ],
        [
            "  of which: Deferred M7 to 18 Senior Principal Repaid Late (£)",
            format_int_cell(uk_ftb.m7_18_principal_ci_gbp),
            format_int_cell(lon_ftb.m7_18_principal_ci_gbp),
            "Principal left on 5.88% senior loan instead of swapped",
        ],
        [
            "  of which: Pure Extra M19 to 360 Commercial Bank Interest (£)",
            format_int_cell(uk_ftb.extra_m19_360_bank_interest_gbp),
            format_int_cell(lon_ftb.extra_m19_360_bank_interest_gbp),
            "Compounded commercial interest surcharge on frozen balance",
        ],
        [
            "Total Pure Extra Lifetime Commercial Bank Interest M7 to 360 (£)",
            format_int_cell(uk_ftb.total_extra_lifetime_bank_interest_gbp),
            format_int_cell(lon_ftb.total_extra_lifetime_bank_interest_gbp),
            "Pure extra interest paid to bank (M7-18 plus M19-360)",
        ],
        [
            "Total Extra Lifetime Cash Paid to Commercial Bank M7 to 360 (£)",
            format_int_cell(uk_ftb.total_extra_lifetime_bank_cash_gbp),
            format_int_cell(lon_ftb.total_extra_lifetime_bank_cash_gbp),
            "Combined M7-18 extra interest plus M19-360 payment hike",
        ],
        [
            "Months 1 to 18 RP-3-Funded Principal Clawback Base (£)",
            format_int_cell(uk_ftb.m1_18_total_principal_clawback_gbp),
            format_int_cell(lon_ftb.m1_18_total_principal_clawback_gbp),
            "100% rebated by bank on negative-equity write-off within 36m",
        ],
        [
            "Memo: Macro Managed OBC Delta — Mandatory M7 to 18 IO Above 85% LTV (£m)",
            _fmt_m_impact(delta_gt85_m),
            "—",
            f"Outlay delta {'-' if delta_outlay_gt85_m < 0 else '+'}£{abs(delta_outlay_gt85_m):.1f}m; negligible Exchequer saving vs FTB penalty",
        ],
        [
            "Memo: Macro Managed OBC Delta — Blanket M7 to 18 IO All Claimants (£m)",
            _fmt_m_impact(delta_all_m),
            "—",
            f"Outlay delta {'-' if delta_outlay_all_m < 0 else '+'}£{abs(delta_outlay_all_m):.1f}m; halts equity paydown and forces contract modification",
        ],
    ]
    sections.append(
        render_markdown_table(
            headers=t5e_headers,
            rows=t5e_rows,
            numeric_cols=[1, 2],
            is_impact_table=False,
            title="### Table 5E: Rejected Interest-Only Switch Audit — Borrower Lifetime Bank-Interest Penalty and Macro Fiscal Trade-Off",
            footnote=(
                "*Source: Project DELTA Model v0.5.0 (Model v0.5.0 borrower amortisation audit and Table 5C Common Random Numbers, "
                "N = 40,000, seed 20261211). Compares Option 2B Primary Lead (uninterrupted full C&I across Months 1 to 18) against "
                "a 12-month forced Interest-Only switch in Months 7 to 18 on 95% LTV First-Time Buyer mortgages at 5.88% over 30 years. "
                "Row 2 reports exact contractual monthly C&I payments (£1,574.34 UK / £2,620.15 London). Under forced IO, the borrower "
                "incurs £7,098 UK (£11,814 London) in extra Month 19 to 360 bank payments (£3,440 UK / £5,725 London deferred principal "
                "plus £3,659 UK / £6,089 London extra M19 to 360 bank interest) and £92 UK (£153 London) in extra M7 to 18 bank interest, "
                "equalling £3,750 UK (£6,242 London) in pure extra lifetime interest transferred to commercial banks for a macro Managed OBC "
                f"Exchequer difference of just {'-' if delta_gt85_m < 0 else '+'}£{abs(delta_gt85_m):.1f}m per year (Mandatory >85% LTV IO) or {'-' if delta_all_m < 0 else '+'}£{abs(delta_all_m):.1f}m "
                "per year (Blanket SMI-style IO).*"
            ),
        )
    )
    sections.append("")

    # ------------------------------------------------------------------
    # TABLE 5F: One-Off Transitional Legacy Arrears Rescue Window & Day-1 Bridge
    # ------------------------------------------------------------------
    tc = trans.central
    tu = trans.upper_stress
    t5f_headers = [
        "Transitional Legacy Rescue Line Item (CBG 2026-27 Control)",
        "Central Transitional Stock (£m)",
        "Upper Stress Stock (£m)",
        "Stock Count, Rate or Governance Memo",
    ]
    t5f_rows = [
        [
            "Q3 2026 UK Homeowner Arrears Stock (2.5% or More of Balance)",
            "—",
            "—",
            f"{format_int_cell(trans.total_arrears_stock)} mortgages ({trans.arrears_share_of_stock_pct:.2f}% of {trans.uk_homeowner_stock / 1e6:.2f}m stock)",
        ],
        [
            "  of which: Moderate to High Arrears Band (2.5% to 10.0%)",
            "—",
            "—",
            f"{format_int_cell(trans.arrears_band_2_5_to_10_0)} accounts (26,560 in 2.5-5%; 13,220 in 5-7.5%; 8,060 in 7.5-10%)",
        ],
        [
            "  of which: Severe Legacy Arrears Band (Over 10.0%)",
            "—",
            "—",
            f"{format_int_cell(trans.arrears_band_gt_10_0)} accounts (690 quarterly BTL possessions excluded)",
        ],
        [
            "Rescued Legacy Households in One-Off 12-Month Cure Window",
            "—",
            "—",
            f"{format_int_cell(tc.total_rescued_households)} Central ({tc.share_of_q3_2026_stock_pct:.1f}%) to {format_int_cell(tu.total_rescued_households)} Upper ({tu.share_of_q3_2026_stock_pct:.1f}%)",
        ],
        [
            "Mean Cure plus Ongoing Bridge Advance (Within 18-Month Cap)",
            "—",
            "—",
            f"£{format_int_cell(tc.mean_advance_gbp)} Central to £{format_int_cell(tu.mean_advance_gbp)} Upper (£10,400 mod; £15,500 severe)",
        ],
        [
            "Gross One-Off Transitional Loan Outlay (F.4 Asset plus D.99)",
            _fmt_m_level(tc.gross_outlay_m),
            _fmt_m_level(tu.gross_outlay_m),
            "100.0% of one-off legacy cure and bridge outlay",
        ],
        [
            "  of which: Recoverable F.4 Financial Asset (92.00% Stressed PV)",
            _fmt_m_level(tc.f4_recoverable_asset_m),
            _fmt_m_level(tu.f4_recoverable_asset_m),
            "Secured via subordinated charge; £0.0m PSNB impact",
        ],
        [
            "  of which: Stressed Ex-Admin Loan RAB Impairment (RAME D.99 PSNI)",
            _fmt_m_impact(tc.d99_rame_rab_m),
            _fmt_m_impact(tu.d99_rame_rab_m),
            f"{tc.stressed_rab_pct:.2f}% stressed FReM RAB (vs 5.57% steady-state)",
        ],
        [
            "Assisted-Digital Origination and PV Servicing Admin (RDEL Managed OBC)",
            _fmt_m_impact(tc.admin_managed_obc_m),
            _fmt_m_impact(tu.admin_managed_obc_m),
            f"£{trans.admin_per_claim_obc_gbp:.2f} per claim (+20% OBC on £120 orig plus £320 PV serv)",
        ],
        [
            "Unverified Temporary Accommodation Savings Credit (Ledger 1)",
            _fmt_m_impact(tc.ledger_1_ta_credit_m, is_structural_zero=True),
            _fmt_m_impact(tu.ledger_1_ta_credit_m, is_structural_zero=True),
            "Hard Dual-Ledger Firewall",
        ],
        [
            "Total One-Off Transitional Net Fiscal Cost (PSNB Impact, Managed OBC)",
            _fmt_m_impact(tc.total_one_off_net_fiscal_cost_m),
            _fmt_m_impact(tu.total_one_off_net_fiscal_cost_m),
            f"£{format_int_cell(tc.net_cost_per_household_gbp)} Central to £{format_int_cell(tu.net_cost_per_household_gbp)} Upper per rescued household",
        ],
        [
            "Memo: Share of Year 2 Incremental HMRC Tax-Gap Compliance (£600.0m)",
            "—",
            "—",
            f"{tc.share_of_yr2_hmrc_tax_gap_pct:.1f}% Central to {tu.share_of_yr2_hmrc_tax_gap_pct:.1f}% Upper (zero PP-2 overlap)",
        ],
        [
            "Memo: Share of OBR October 2026 Stability Rule Headroom (£15.0bn)",
            "—",
            "—",
            f"{tc.share_of_obr_stability_headroom_pct:.2f}% Central to {tu.share_of_obr_stability_headroom_pct:.2f}% Upper (Investment headroom £24.0bn)",
        ],
        [
            "Memo: Ledger 2 Break-Even vs 1-Year Whole-of-Gov TA (£19,500)",
            "—",
            "—",
            f"{format_int_cell(tc.breakeven_1yr_ta_cases)} cases ({tc.breakeven_1yr_ta_pct:.2f}%) Central; {format_int_cell(tu.breakeven_1yr_ta_cases)} cases ({tu.breakeven_1yr_ta_pct:.2f}%) Upper",
        ],
        [
            "Memo: Ledger 2 Break-Even vs 2-Year Modal Family TA (£39,000)",
            "—",
            "—",
            f"{format_int_cell(tc.breakeven_2yr_modal_ta_cases)} cases ({tc.breakeven_2yr_modal_ta_pct:.2f}%) Central; {format_int_cell(tu.breakeven_2yr_modal_ta_cases)} cases ({tu.breakeven_2yr_modal_ta_pct:.2f}%) Upper",
        ],
        [
            "Memo: Day-1 Urgent Interim Bridge Scope (Months 1 to 27)",
            "—",
            "—",
            f"{format_int_cell(trans.moj_ew_claims_q3)} quarterly E&W claims; ≈{format_int_cell(trans.uk_possessions_annualised)} annual UK possessions via manual tokens",
        ],
    ]
    sections.append(
        render_markdown_table(
            headers=t5f_headers,
            rows=t5f_rows,
            numeric_cols=[1, 2],
            is_impact_table=True,
            title="### Table 5F: One-Off Transitional Legacy Arrears Rescue Window and Day-1 Interim Bridge (Q3 2026 Stock Calibration)",
            unit_note="£ million one-off cohort cost, constant 2026 prices (HM Treasury PES (2025) 09 FReM 2.45% nominal)",
            footnote=(
                "*Source: Project DELTA Model v0.5.0 (transitional legacy arrears cohort module), calibrated to "
                "UK Finance Mortgage Arrears and Possessions Update Q3 2026 (12 November 2026: 76,080 homeowner mortgages in 2.5% or "
                "more arrears across 8.71m stock; 1,150 quarterly homeowner possessions; 690 BTL possessions excluded) and MoJ Mortgage "
                "and Landlord Possession Statistics Q3 2026 (5,637 E&W claims, 4,096 orders, 3,459 warrants, 1,122 bailiff repossessions, "
                "52.0 weeks median). Central scenario assumes 55% take-up in 2.5% to 10.0% arrears (26,312 households) and 35% in over-10% "
                "arrears (9,884 households); Upper Stress assumes 70% (33,488 households) and 50% (14,120 households). All steady-state Tables 5 to 5E "
                "remain strictly isolated and unchanged.*"
            ),
        )
    )
    sections.append("")

    out_path = Path(output_path) if output_path is not None else DEFAULT_RP3_V050_TABLES_PATH
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(sections), encoding="utf-8")
    return out_path


if __name__ == "__main__":
    written = export_rp3_v050_locked_tables()
    print(f"Wrote locked RP-3 v0.5.0 tables to: {written}")
