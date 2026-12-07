"""Shared D018 Dated Cohort Income-Contingent Repayment (ICR) Lending Engine.

Implements Decision D018: separates generic contractual loan mechanics from
population-specific earnings, employment, voluntary sale, and mortality inputs.
Reusable across:
  - RP-2 Student Finance (Plan 5, Plan 2, REF-STPR-35/40, Lifelong + 20% Probate)
  - RP-3 Mortgage Arrears ICR Loans (PAYE + subordinated voluntary sale equity waterfall)
  - RP-1 Component 6 Essential Appliance ICR Micro-Loans

Anti-Defect Rule #3 strictly enforced:
  ZERO circular recovery draws (no `clear_mask < 0.902`), ZERO subtracted fixed
  probate constants (`1.5pp`/`2.5pp`/`3.5pp`). Every pound recovered emerges from
  dated cash-flow schedules: earnings -> PAYE deduction -> interest accrual ->
  voluntary sale equity waterfall OR mortality/estate probate waterfall -> discounting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from delta_engine.schemas import decimal_pence


# ==============================================================================
# PART 1: EXACT PENNY-LEVEL SINGLE-CASE DATED LEDGER (T19-02 & T19-04 PARITY)
# ==============================================================================

@dataclass(frozen=True)
class DatedCashEvent:
    """Single dated cash event on a household or public lending contract."""

    event_date: date
    event_type: str  # grant | advance | income_collection | sale_recovery | voluntary_repay | remission
    public_cash_gbp: Decimal  # Receipts positive (+), public payments negative (-)
    debt_delta_gbp: Decimal   # Positive increases borrower contractual debt, negative reduces it
    note: str = ""


@dataclass(frozen=True)
class SingleCaseLedgerResult:
    case_id: str
    gross_public_out_gbp: Decimal
    total_public_receipts_gbp: Decimal
    cumulative_net_public_cash_gbp: Decimal
    closing_contractual_debt_gbp: Decimal
    events: Tuple[DatedCashEvent, ...]


def run_single_case_dated_ledger(
    case_id: str,
    events: Sequence[DatedCashEvent],
) -> SingleCaseLedgerResult:
    """Replay dated cash and debt events at exact GBP penny precision."""
    gross_out = Decimal("0.00")
    receipts = Decimal("0.00")
    debt = Decimal("0.00")

    ordered = tuple(sorted(events, key=lambda e: e.event_date))
    for ev in ordered:
        cash = decimal_pence(ev.public_cash_gbp)
        d_delta = decimal_pence(ev.debt_delta_gbp)
        if cash < Decimal("0.00"):
            gross_out = decimal_pence(gross_out + cash)
        elif cash > Decimal("0.00"):
            receipts = decimal_pence(receipts + cash)
        debt = max(Decimal("0.00"), decimal_pence(debt + d_delta))

    net_cash = decimal_pence(gross_out + receipts)
    return SingleCaseLedgerResult(
        case_id=case_id,
        gross_public_out_gbp=gross_out,
        total_public_receipts_gbp=receipts,
        cumulative_net_public_cash_gbp=net_cash,
        closing_contractual_debt_gbp=debt,
        events=ordered,
    )


def compute_voluntary_sale_equity_recovery(
    outstanding_public_debt_gbp: Decimal,
    sale_proceeds_gbp: Decimal,
    permitted_sale_costs_gbp: Decimal,
    prior_senior_debt_gbp: Decimal,
    equity_protection_floor_gbp: Decimal = Decimal("0.00"),
    remit_residual_on_sale: bool = False,
) -> Dict[str, Decimal]:
    """Exact equity waterfall on voluntary property sale (reproduces PUB-005 & T19-04 HH-02)."""
    debt = decimal_pence(outstanding_public_debt_gbp)
    gross_free_equity = max(
        Decimal("0.00"),
        decimal_pence(sale_proceeds_gbp - permitted_sale_costs_gbp - prior_senior_debt_gbp),
    )
    collectible_equity = max(
        Decimal("0.00"),
        decimal_pence(gross_free_equity - decimal_pence(equity_protection_floor_gbp)),
    )
    sale_recovery = min(debt, collectible_equity)
    residual_after_sale = decimal_pence(debt - sale_recovery)
    remitted = residual_after_sale if remit_residual_on_sale else Decimal("0.00")
    closing_debt = Decimal("0.00") if remit_residual_on_sale else residual_after_sale

    return {
        "gross_free_equity_gbp": gross_free_equity,
        "collectible_equity_gbp": collectible_equity,
        "sale_recovery_gbp": sale_recovery,
        "remitted_debt_gbp": remitted,
        "closing_debt_gbp": closing_debt,
        "household_retained_equity_gbp": decimal_pence(gross_free_equity - sale_recovery),
    }


# ==============================================================================
# PART 2: VECTORISED DATED COHORT ICR ENGINE (FIRST-PRINCIPLES CASH FLOWS)
# ==============================================================================

@dataclass(frozen=True)
class PropertyWaterfallSpec:
    """Optional property-sale & equity-protection waterfall for secured ICR loans."""

    initial_property_values: np.ndarray        # (N,) GBP
    initial_senior_balances: np.ndarray        # (N,) GBP
    annual_sale_hazard: np.ndarray | float     # scalar or (N, T) probability of voluntary sale in year t
    senior_mortgage_real_rate: float = 0.025
    senior_remaining_term_years: int = 20
    real_house_price_growth: float = 0.005
    year1_house_price_shock: float = 0.00      # Stress lever (e.g. -0.15)
    permitted_sale_cost_pct: float = 0.03
    equity_protection_floor_gbp: float = 10_000.0
    remit_residual_after_sale: bool = False    # False = remaining balance continues as unsecured ICR


@dataclass(frozen=True)
class ProbateWaterfallSpec:
    """Optional first-principles mortality & estate-recovery waterfall (Lifelong + 20% Probate)."""

    annual_mortality_hazard: np.ndarray        # (T,) ONS age-specific probability of death q_{age+t}
    net_estate_values_by_year: np.ndarray      # (N, T) correlated net real estate value at year t
    exempt_ringfence_gbp: float = 15_000.0     # First £15,000 of net estate strictly protected
    marginal_recovery_cap: float = 0.20        # Max 20% of estate above exempt ring-fence


@dataclass(frozen=True)
class CohortICRResult:
    """Full dated cash-flow, valuation, and distributional output of one ICR origination cohort."""

    n_borrowers: int
    horizon_years: int
    total_principal_gbp: float
    mean_principal_gbp: float

    # Annual aggregate cash-flow schedules (length T)
    annual_paye_inflows_gbp: np.ndarray
    annual_sale_inflows_gbp: np.ndarray
    annual_probate_inflows_gbp: np.ndarray
    annual_total_inflows_gbp: np.ndarray
    annual_closing_debt_gbp: np.ndarray
    annual_writeoffs_gbp: np.ndarray

    # Multi-basis valuations (strictly separated discount rates)
    pv_repayments_by_basis_gbp: Dict[str, float]
    pv_recovery_rate_by_basis: Dict[str, float]
    rab_charge_by_basis: Dict[str, float]

    # Borrower-level arrays for decile / distributional analysis
    borrower_principals_gbp: np.ndarray
    borrower_pv_by_basis_gbp: Dict[str, np.ndarray]
    borrower_total_nominal_repaid_gbp: np.ndarray
    borrower_writeoff_flag: np.ndarray
    borrower_years_to_clear: np.ndarray

    # Summary diagnostics
    writeoff_share: float
    share_paying_zero: float
    median_years_to_clear_paid: float
    mean_lifetime_nominal_recovery_ratio: float


def simulate_icr_cohort(
    principals_gbp: np.ndarray,
    earnings_matrix_gbp: np.ndarray,
    thresholds_by_year_gbp: np.ndarray,
    icr_marginal_rate: float,
    contractual_real_interest: float | np.ndarray,
    discount_factors_by_basis: Dict[str, np.ndarray],
    writeoff_after_year: Optional[int | np.ndarray],
    rng: np.random.Generator,
    property_waterfall: Optional[PropertyWaterfallSpec] = None,
    probate_waterfall: Optional[ProbateWaterfallSpec] = None,
    death_year_by_borrower: Optional[np.ndarray] = None,
) -> CohortICRResult:
    """Simulate a dated origination cohort of N borrowers over T years.

    Every repayment pound is generated strictly from:
      1) Annual PAYE deductions: min(balance_grown, icr_rate * max(0, earnings - threshold))
      2) Optional dated voluntary sale & subordinated equity waterfall (mortgage ICR)
      3) Shared pre-drawn mortality (`death_year_by_borrower`) OR mortality hazard:
         - When `probate_waterfall` is provided: triggers 20%-above-£15k estate recovery waterfall.
         - When `probate_waterfall` is None and `death_year_by_borrower` is provided: statutory UK
           SLC mortality cancellation (£0 estate recovery, remaining debt written off at death).
      4) Statutory write-off at `writeoff_after_year` (scalar int or per-borrower 1D array for SPA).
    Then every dated annual cash flow is discounted separately under each named discount basis.
    """
    principals = np.asarray(principals_gbp, dtype=np.float64)
    earnings = np.asarray(earnings_matrix_gbp, dtype=np.float64)
    thresholds = np.asarray(thresholds_by_year_gbp, dtype=np.float64)

    n_borrowers, horizon_t = earnings.shape
    if principals.shape != (n_borrowers,):
        raise ValueError(f"principals shape {principals.shape} != ({n_borrowers},)")
    if thresholds.shape != (horizon_t,):
        raise ValueError(f"thresholds shape {thresholds.shape} != ({horizon_t},)")

    # Normalise writeoff_after_year to None or 1D int array (N,)
    if writeoff_after_year is None:
        writeoff_vec: Optional[np.ndarray] = None
    elif np.ndim(writeoff_after_year) == 0:
        writeoff_vec = np.full(n_borrowers, int(writeoff_after_year), dtype=np.int32)
    else:
        writeoff_vec = np.asarray(writeoff_after_year, dtype=np.int32)
        if writeoff_vec.shape != (n_borrowers,):
            raise ValueError(f"writeoff_after_year shape {writeoff_vec.shape} != ({n_borrowers},)")

    # Normalise shared pre-drawn mortality vector if provided
    death_vec: Optional[np.ndarray] = None
    if death_year_by_borrower is not None:
        death_vec = np.asarray(death_year_by_borrower, dtype=np.int32)
        if death_vec.shape != (n_borrowers,):
            raise ValueError(f"death_year_by_borrower shape {death_vec.shape} != ({n_borrowers},)")

    # Normalise contractual interest rate to (N, T)
    if np.ndim(contractual_real_interest) == 0:
        interest_mat = np.full((n_borrowers, horizon_t), float(contractual_real_interest), dtype=np.float64)
    else:
        arr = np.asarray(contractual_real_interest, dtype=np.float64)
        if arr.shape == (horizon_t,):
            interest_mat = np.broadcast_to(arr.reshape(1, horizon_t), (n_borrowers, horizon_t))
        elif arr.shape == (n_borrowers, horizon_t):
            interest_mat = arr
        else:
            raise ValueError(f"Unsupported interest matrix shape {arr.shape}")

    bal = principals.copy()
    alive = np.ones(n_borrowers, dtype=bool)
    owns_home = np.ones(n_borrowers, dtype=bool) if property_waterfall is not None else np.zeros(n_borrowers, dtype=bool)
    cleared_year = np.full(n_borrowers, np.nan, dtype=np.float64)

    paye_cf = np.zeros((n_borrowers, horizon_t), dtype=np.float64)
    sale_cf = np.zeros((n_borrowers, horizon_t), dtype=np.float64)
    probate_cf = np.zeros((n_borrowers, horizon_t), dtype=np.float64)
    writeoff_cf = np.zeros((n_borrowers, horizon_t), dtype=np.float64)
    closing_bal_hist = np.zeros((n_borrowers, horizon_t), dtype=np.float64)

    # Precompute senior mortgage amortisation path if property waterfall active
    if property_waterfall is not None:
        prop_val = property_waterfall.initial_property_values.astype(np.float64).copy()
        prop_val *= (1.0 + property_waterfall.year1_house_price_shock)
        senior_bal = property_waterfall.initial_senior_balances.astype(np.float64).copy()
        r_s = property_waterfall.senior_mortgage_real_rate
        n_s = max(1, property_waterfall.senior_remaining_term_years)
        if r_s > 1e-9:
            ann_factor = r_s / (1.0 - (1.0 + r_s) ** (-n_s))
        else:
            ann_factor = 1.0 / n_s
        senior_ann_payment = senior_bal * ann_factor
        if np.ndim(property_waterfall.annual_sale_hazard) == 0:
            sale_hazard_mat = np.full((n_borrowers, horizon_t), float(property_waterfall.annual_sale_hazard))
        else:
            sale_hazard_mat = np.asarray(property_waterfall.annual_sale_hazard, dtype=np.float64)
    else:
        prop_val = senior_bal = senior_ann_payment = sale_hazard_mat = None

    for t in range(horizon_t):
        year_num = t + 1
        active = alive & (bal > 1e-6)

        # 1. Interest accrual on active balances
        bal = np.where(active, bal * (1.0 + interest_mat[:, t]), bal)

        # 2. Annual PAYE income-contingent deduction
        excess_earn = np.maximum(0.0, earnings[:, t] - thresholds[t])
        scheduled_paye = icr_marginal_rate * excess_earn
        actual_paye = np.where(active, np.minimum(bal, scheduled_paye), 0.0)
        paye_cf[:, t] = actual_paye
        bal = np.maximum(0.0, bal - actual_paye)

        # 3. Optional voluntary property sale & subordinated equity waterfall
        if property_waterfall is not None and prop_val is not None and senior_bal is not None:
            if t > 0:
                prop_val = prop_val * (1.0 + property_waterfall.real_house_price_growth)
            # Senior mortgage amortisation
            senior_int = senior_bal * property_waterfall.senior_mortgage_real_rate
            senior_prin_paid = np.minimum(senior_bal, np.maximum(0.0, senior_ann_payment - senior_int))
            senior_bal = np.maximum(0.0, senior_bal - senior_prin_paid)

            sale_draws = rng.uniform(0.0, 1.0, size=n_borrowers)
            selling = owns_home & alive & (bal > 1e-6) & (sale_draws < sale_hazard_mat[:, t])
            if np.any(selling):
                sale_costs = prop_val * property_waterfall.permitted_sale_cost_pct
                free_equity = np.maximum(0.0, prop_val - sale_costs - senior_bal)
                collectible = np.maximum(0.0, free_equity - property_waterfall.equity_protection_floor_gbp)
                sale_rec = np.where(selling, np.minimum(bal, collectible), 0.0)
                sale_cf[:, t] = sale_rec
                bal = np.maximum(0.0, bal - sale_rec)
                if property_waterfall.remit_residual_after_sale:
                    remitted = np.where(selling, bal, 0.0)
                    writeoff_cf[:, t] += remitted
                    bal = np.where(selling, 0.0, bal)
                owns_home = owns_home & (~selling)

        # 4. Shared pre-drawn mortality (CRN) or hazard draw -> statutory cancellation OR probate waterfall
        if death_vec is not None or probate_waterfall is not None:
            if death_vec is not None:
                dying = alive & (death_vec == year_num)
            else:
                q_t = float(probate_waterfall.annual_mortality_hazard[t])  # type: ignore[union-attr]
                death_draws = rng.uniform(0.0, 1.0, size=n_borrowers)
                dying = alive & (death_draws < q_t)

            if np.any(dying):
                if probate_waterfall is not None:
                    estate_t = probate_waterfall.net_estate_values_by_year[:, t]
                    excess_estate = np.maximum(0.0, estate_t - probate_waterfall.exempt_ringfence_gbp)
                    max_probate_claim = probate_waterfall.marginal_recovery_cap * excess_estate
                    probate_rec = np.where(dying & (bal > 1e-6), np.minimum(bal, max_probate_claim), 0.0)
                    probate_cf[:, t] = probate_rec
                    bal_after_probate = np.where(dying, np.maximum(0.0, bal - probate_rec), bal)
                    writeoff_cf[:, t] += np.where(dying, bal_after_probate, 0.0)
                else:
                    # Statutory UK SLC mortality cancellation: £0 estate recovery, remaining balance cancelled
                    writeoff_cf[:, t] += np.where(dying & (bal > 1e-6), bal, 0.0)
                bal = np.where(dying, 0.0, bal)
                alive = alive & (~dying)

        # Record clearance year for borrowers who fully paid off without write-off
        just_cleared = np.isnan(cleared_year) & (bal <= 1e-6) & (writeoff_cf[:, t] <= 1e-6)
        cleared_year = np.where(just_cleared, float(year_num), cleared_year)

        # 5. Term-end statutory write-off (scalar term OR per-borrower SPA term)
        if writeoff_vec is not None:
            hitting_writeoff = alive & (bal > 1e-6) & (year_num == writeoff_vec)
            if np.any(hitting_writeoff):
                writeoff_cf[:, t] += np.where(hitting_writeoff, bal, 0.0)
                bal = np.where(hitting_writeoff, 0.0, bal)

        closing_bal_hist[:, t] = bal

    total_cf = paye_cf + sale_cf + probate_cf
    total_principal = float(np.sum(principals))

    pv_by_basis_borrower: Dict[str, np.ndarray] = {}
    pv_by_basis_total: Dict[str, float] = {}
    recovery_rate_by_basis: Dict[str, float] = {}
    rab_by_basis: Dict[str, float] = {}

    for basis_name, disc_vec in discount_factors_by_basis.items():
        if len(disc_vec) < horizon_t:
            raise ValueError(f"Discount vector '{basis_name}' length {len(disc_vec)} < horizon {horizon_t}")
        d_slice = np.asarray(disc_vec[:horizon_t], dtype=np.float64)
        b_pv = total_cf @ d_slice
        tot_pv = float(np.sum(b_pv))
        rec_rate = tot_pv / total_principal if total_principal > 0 else 0.0
        pv_by_basis_borrower[basis_name] = b_pv
        pv_by_basis_total[basis_name] = tot_pv
        recovery_rate_by_basis[basis_name] = rec_rate
        rab_by_basis[basis_name] = 1.0 - rec_rate

    borrower_nom_repaid = np.sum(total_cf, axis=1)
    borrower_writeoff_flag = (np.sum(writeoff_cf, axis=1) > 1.0).astype(np.float64)
    paid_mask = ~np.isnan(cleared_year)
    median_years = float(np.median(cleared_year[paid_mask])) if np.any(paid_mask) else float(horizon_t)

    return CohortICRResult(
        n_borrowers=n_borrowers,
        horizon_years=horizon_t,
        total_principal_gbp=total_principal,
        mean_principal_gbp=total_principal / n_borrowers,
        annual_paye_inflows_gbp=np.sum(paye_cf, axis=0),
        annual_sale_inflows_gbp=np.sum(sale_cf, axis=0),
        annual_probate_inflows_gbp=np.sum(probate_cf, axis=0),
        annual_total_inflows_gbp=np.sum(total_cf, axis=0),
        annual_closing_debt_gbp=np.sum(closing_bal_hist, axis=0),
        annual_writeoffs_gbp=np.sum(writeoff_cf, axis=0),
        pv_repayments_by_basis_gbp=pv_by_basis_total,
        pv_recovery_rate_by_basis=recovery_rate_by_basis,
        rab_charge_by_basis=rab_by_basis,
        borrower_principals_gbp=principals,
        borrower_pv_by_basis_gbp=pv_by_basis_borrower,
        borrower_total_nominal_repaid_gbp=borrower_nom_repaid,
        borrower_writeoff_flag=borrower_writeoff_flag,
        borrower_years_to_clear=cleared_year,
        writeoff_share=float(np.mean(borrower_writeoff_flag)),
        share_paying_zero=float(np.mean(borrower_nom_repaid <= 1e-6)),
        median_years_to_clear_paid=median_years,
        mean_lifetime_nominal_recovery_ratio=float(np.sum(borrower_nom_repaid) / total_principal)
        if total_principal > 0
        else 0.0,
    )
