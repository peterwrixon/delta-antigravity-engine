"""Public sector accounting, IFRS 9, ONS ESA 2010 / MGDD classification,
intra-public consolidation, and HMT Fiscal Rule (Stability & PSNFL) controls.

Reproduces audited Codex T19-05 accounting controls to exact GBP penny precision
and enforces Anti-Defect Rules #1, #4, #5, and #6 across Project DELTA.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

from delta_engine.schemas import (
    IFRS9MeasurementMode,
    ONSClassificationMode,
    PESIndexationBasis,
    ValuationRates,
    decimal_pence,
)


# ==============================================================================
# STRICT VALUATION-RATE DISCOUNT FACTOR GENERATORS (ANTI-DEFECT RULE #4)
# ==============================================================================

def green_book_stpr_discount_factors(
    horizon_years: int,
    rates: ValuationRates,
    shift_bps: float = 0.0,
) -> np.ndarray:
    """Compute HM Treasury Green Book (Oct 2026) real STPR discount factors.

    STRICTLY FOR ECONOMIC / SOCIAL COST-BENEFIT APPRAISAL (NPV / BCR) ONLY.
    Never used for financial-instrument RAB, IFRS 9 carrying value, or financial
    lending break-even calculations. Uses 3.0% (Yrs 1-30), 2.5% (Yrs 31-75),
    2.25% (Yrs 76+) in REAL terms — never deflated by inflation.
    """
    shift = shift_bps / 10_000.0
    annual_rates = np.array(
        [max(0.0005, rates.stpr_rate_for_year(t) + shift) for t in range(1, horizon_years + 1)],
        dtype=np.float64,
    )
    return np.cumprod(1.0 / (1.0 + annual_rates))


def pes_frem_rate_schedule(
    horizon_years: int,
    rates: ValuationRates,
    indexation_basis: PESIndexationBasis = "rpi_real",
    intrinsic_contractual_rate: float | np.ndarray | None = None,
    shift_bps: float = 0.0,
) -> np.ndarray:
    """Compute HM Treasury PES (2025) 09 FReM effective financial-instrument discount rates.

    Official PES (2025) 09 rates (effective 31 March 2026):
      - `rpi_real`:     -0.55% real until Feb 2030 (Yrs 1-4); +0.35% real from Feb 2030 (Yrs 5+).
      - `nominal_0pct`: 2.45% nominal for non-indexed nominal financial instruments.

    Enforces the mandatory FReM fair-value rule:
      `effective_discount_rate[t] = max(intrinsic_contractual_rate[t], pes_frem_rate[t])`
    so contractual interest above the PES rate never produces artificial negative RAB charges.
    """
    shift = shift_bps / 10_000.0
    if indexation_basis == "rpi_real":
        pes_rates = np.array(
            [rates.ifrs9_real_rate_for_year(t) + shift for t in range(1, horizon_years + 1)],
            dtype=np.float64,
        )
    elif indexation_basis == "nominal_0pct":
        pes_rates = np.full(horizon_years, rates.pes_frem_nominal_rate + shift, dtype=np.float64)
    else:
        raise ValueError(f"Unsupported PES indexation basis: {indexation_basis}")

    if intrinsic_contractual_rate is None:
        return pes_rates

    if np.ndim(intrinsic_contractual_rate) == 0:
        intr = np.full(horizon_years, float(intrinsic_contractual_rate), dtype=np.float64)
    else:
        intr = np.asarray(intrinsic_contractual_rate, dtype=np.float64)[:horizon_years]
    return np.maximum(intr, pes_rates)


def pes_frem_discount_factors(
    horizon_years: int,
    rates: ValuationRates,
    indexation_basis: PESIndexationBasis = "rpi_real",
    intrinsic_contractual_rate: float | np.ndarray | None = None,
    shift_bps: float = 0.0,
) -> np.ndarray:
    """Compute cumulative HMT PES (2025) 09 FReM financial-instrument discount factors."""
    eff_rates = pes_frem_rate_schedule(
        horizon_years=horizon_years,
        rates=rates,
        indexation_basis=indexation_basis,
        intrinsic_contractual_rate=intrinsic_contractual_rate,
        shift_bps=shift_bps,
    )
    return np.cumprod(1.0 / (1.0 + eff_rates))


def ifrs9_hmt_discount_factors(
    horizon_years: int,
    rates: ValuationRates,
    intrinsic_contractual_rate: float | np.ndarray | None = None,
    shift_bps: float = 0.0,
) -> np.ndarray:
    """RPI-linked HMT PES (2025) 09 / IFRS 9 real discount factors (with FReM max-rate rule)."""
    return pes_frem_discount_factors(
        horizon_years=horizon_years,
        rates=rates,
        indexation_basis="rpi_real",
        intrinsic_contractual_rate=intrinsic_contractual_rate,
        shift_bps=shift_bps,
    )


def gilt_financing_discount_factors(
    horizon_years: int,
    rates: ValuationRates,
    shift_bps: float = 0.0,
) -> np.ndarray:
    """Compute real sovereign gilt financing discount factors."""
    r = max(0.0005, rates.gilt_real_yield_10yr + shift_bps / 10_000.0)
    return (1.0 + r) ** (-np.arange(1, horizon_years + 1, dtype=np.float64))


# ==============================================================================
# IFRS 9 FINANCIAL REPORTING MEASUREMENT CONTROL (T19-05 PARITY)
# ==============================================================================

@dataclass(frozen=True)
class IFRS9RemissionResult:
    """Exact penny-level IFRS 9 remission / expiry control (Amortised Cost vs FVTPL)."""

    measurement_mode: IFRS9MeasurementMode
    carrying_amount_before_remission: Decimal
    derecognition_loss: Decimal
    derecognition_cash: Decimal
    closing_carrying_amount: Decimal
    incremental_ecl: Optional[Decimal]
    subsequent_fair_value_loss: Optional[Decimal]


def evaluate_ifrs9_remission_control(
    mode: IFRS9MeasurementMode,
    opening_carrying_gbp: Decimal = Decimal("80.00"),
    period_loss_gbp: Decimal = Decimal("5.00"),
    derecognition_cash_gbp: Decimal = Decimal("0.00"),
) -> IFRS9RemissionResult:
    """Compute IFRS 9 carrying amount, impairment/FV loss, and derecognition on expiry.

    Reproduces T19-05 synthetic control exactly:
      - Opening carrying £80.00, period loss £5.00 -> £75.00 before remission
      - Amortised cost: incremental_ecl = £5.00, subsequent_fair_value_loss = None
      - FVTPL: incremental_ecl = None, subsequent_fair_value_loss = £5.00
      - Same-day expiry with £0.00 cash -> derecognition_loss = £75.00, closing = £0.00.
    """
    opening = decimal_pence(opening_carrying_gbp)
    loss = decimal_pence(period_loss_gbp)
    cash = decimal_pence(derecognition_cash_gbp)
    before_remission = decimal_pence(opening - loss)
    derecognition_loss = decimal_pence(before_remission - cash)
    closing = Decimal("0.00")

    if mode == "amortised_cost":
        return IFRS9RemissionResult(
            measurement_mode=mode,
            carrying_amount_before_remission=before_remission,
            derecognition_loss=derecognition_loss,
            derecognition_cash=cash,
            closing_carrying_amount=closing,
            incremental_ecl=loss,
            subsequent_fair_value_loss=None,
        )
    if mode == "FVTPL":
        return IFRS9RemissionResult(
            measurement_mode=mode,
            carrying_amount_before_remission=before_remission,
            derecognition_loss=derecognition_loss,
            derecognition_cash=cash,
            closing_carrying_amount=closing,
            incremental_ecl=None,
            subsequent_fair_value_loss=loss,
        )
    raise ValueError(f"Unsupported IFRS 9 mode: {mode}")


# ==============================================================================
# ONS NATIONAL ACCOUNTS 3-WAY F.4 / D.99 / EXPENDITURE SWITCH (T19-05 PARITY)
# ==============================================================================

@dataclass(frozen=True)
class ONSLoanPartitionResult:
    """ONS National Accounts statistical classification of a loan advance."""

    mode: ONSClassificationMode
    posted_public_cash: Decimal
    f4_origination: Decimal
    nonfinancial_expenditure_d99: Decimal


def classify_ons_loan_advance(
    advance_amount_gbp: Decimal | float,
    mode: ONSClassificationMode,
    partition_f4_share: float = 0.60,
) -> ONSLoanPartitionResult:
    """Partition a public loan origination into F.4 financial asset vs D.99 expenditure.

    Sign convention: cash outflow is negative (-amount); F.4 and nonfinancial
    expenditure stocks/flows are nonnegative and sum identically to abs(cash).
    """
    if not (0.0 <= partition_f4_share <= 1.0):
        raise ValueError(f"partition_f4_share must be in [0, 1], got {partition_f4_share}")
    gross = decimal_pence(abs(Decimal(str(advance_amount_gbp))))
    posted_cash = decimal_pence(-gross)

    if mode == "full_loan":
        f4 = gross
        d99 = Decimal("0.00")
    elif mode == "partitioned":
        f4 = decimal_pence(gross * Decimal(str(partition_f4_share)))
        d99 = decimal_pence(gross - f4)
    elif mode == "full_expenditure":
        f4 = Decimal("0.00")
        d99 = gross
    else:
        raise ValueError(f"Unknown ONS classification mode: {mode}")

    assert f4 + d99 == gross, "ONS partition must conserve gross advance identically."
    return ONSLoanPartitionResult(
        mode=mode,
        posted_public_cash=posted_cash,
        f4_origination=f4,
        nonfinancial_expenditure_d99=d99,
    )


def partition_loan_outlay_float(
    gross_outlay_bn: float,
    mode: ONSClassificationMode,
    expected_pv_recovery_rate: float,
) -> Tuple[float, float]:
    """Float64 macro version returning (f4_financial_asset_bn, d99_psnb_transfer_bn)."""
    if mode == "full_loan":
        return gross_outlay_bn, 0.0
    if mode == "partitioned":
        f4_share = float(np.clip(expected_pv_recovery_rate, 0.0, 1.0))
        f4 = gross_outlay_bn * f4_share
        return f4, gross_outlay_bn - f4
    if mode == "full_expenditure":
        return 0.0, gross_outlay_bn
    raise ValueError(f"Unknown ONS classification mode: {mode}")


# ==============================================================================
# INTRA-PUBLIC CONSOLIDATION & GUARANTEE / ZERO-OFFSET CONTROLS (T19-05 PARITY)
# ==============================================================================

@dataclass(frozen=True)
class PublicEntityLeg:
    entity: str
    cash_gbp: Decimal
    is_intra_public: bool = True


def consolidate_intra_public_transfers(
    legs: Sequence[PublicEntityLeg],
) -> Dict[str, Decimal]:
    """Consolidate public-sector entity legs, eliminating internal transfers once."""
    entity_totals: Dict[str, Decimal] = {}
    intra_sum = Decimal("0.00")
    external_sum = Decimal("0.00")

    for leg in legs:
        amt = decimal_pence(leg.cash_gbp)
        entity_totals[leg.entity] = decimal_pence(entity_totals.get(leg.entity, Decimal("0.00")) + amt)
        if leg.is_intra_public:
            intra_sum = decimal_pence(intra_sum + amt)
        else:
            external_sum = decimal_pence(external_sum + amt)

    if intra_sum != Decimal("0.00"):
        raise ValueError(
            f"Intra-public transfer legs failed to eliminate to £0.00 (residual={intra_sum})."
        )
    entity_totals["consolidated_public_bodies"] = external_sum
    return entity_totals


def evaluate_guarantee_cash_flow(
    commitment_gbp: Decimal | float,
    called_gbp: Decimal | float = Decimal("0.00"),
) -> Dict[str, Decimal]:
    """Uncalled guarantees book £0.00 cash; called guarantees book capped cash outflow."""
    comm = decimal_pence(commitment_gbp)
    called = decimal_pence(called_gbp)
    if called < Decimal("0.00") or called > comm:
        raise ValueError(f"Called guarantee amount {called} must lie in [0, {comm}].")
    return {
        "commitment_gbp": comm,
        "cash_paid_gbp": decimal_pence(-called) if called > Decimal("0.00") else Decimal("0.00"),
        "remaining_contingent_gbp": decimal_pence(comm - called),
    }


def ledger1_unverified_offset_credit() -> Decimal:
    """Enforce Anti-Defect Rule #5 / T19-05: Ledger 1 credits strictly £0.00 unverified offsets."""
    return Decimal("0.00")


# ==============================================================================
# FISCAL IDENTITIES & HMT STABILITY RULE / PSNFL INVESTMENT RULE CHECKS
# ==============================================================================

def verify_psnb_identity(
    pscbd_bn: float,
    psni_bn: float,
    psnb_bn: float,
    tol: float = 1e-9,
) -> None:
    """Assert exact ONS fiscal identity: PSCBD + PSNI == PSNB (zero plugs)."""
    diff = abs((pscbd_bn + psni_bn) - psnb_bn)
    if diff > tol:
        raise AssertionError(
            f"Fiscal identity violated: PSCBD ({pscbd_bn}) + PSNI ({psni_bn}) != PSNB ({psnb_bn}), diff={diff}"
        )


@dataclass(frozen=True)
class FiscalRuleAssessment:
    stability_rule_met: bool
    stability_rule_year: int
    pscbd_at_target_year_bn: float
    psnfl_investment_rule_met: bool
    psnfl_delta_pct_gdp_yr5: float
    psnfl_delta_pct_gdp_yr10: float
    psnfl_ratio_falling_yr5_to_yr10: bool
    notes: str


def assess_hmt_fiscal_rules(
    pscbd_by_year: Dict[int, float],
    psnfl_stock_delta_by_year: Dict[int, float],
    nominal_gdp_2026_bn: float,
    real_gdp_growth: float = 0.015,
    stability_target_year: int = 5,
) -> FiscalRuleAssessment:
    """Evaluate HMT Stability Rule (current balance) and Investment Rule (PSNFL/GDP)."""
    pscbd_target = float(pscbd_by_year[stability_target_year])
    stability_met = pscbd_target <= 0.05  # <= £0.05bn (balanced within £0.1bn presentation band)

    gdp_yr5 = nominal_gdp_2026_bn * ((1.0 + real_gdp_growth) ** 4)
    gdp_yr10 = nominal_gdp_2026_bn * ((1.0 + real_gdp_growth) ** 9)

    psnfl_pct_yr5 = 100.0 * psnfl_stock_delta_by_year[5] / gdp_yr5
    psnfl_pct_yr10 = 100.0 * psnfl_stock_delta_by_year[10] / gdp_yr10
    falling = psnfl_pct_yr10 <= psnfl_pct_yr5 + 1e-9

    # Investment Rule: incremental PSNFL/GDP is bounded/falling as F.4 & PBSA assets amortise
    inv_met = falling or (psnfl_pct_yr10 <= 0.0)
    notes = (
        f"Year {stability_target_year} PSCBD = £{pscbd_target:+.2f}bn; "
        f"Incremental PSNFL/GDP: Yr5={psnfl_pct_yr5:+.2f}% -> Yr10={psnfl_pct_yr10:+.2f}%."
    )
    return FiscalRuleAssessment(
        stability_rule_met=stability_met,
        stability_rule_year=stability_target_year,
        pscbd_at_target_year_bn=pscbd_target,
        psnfl_investment_rule_met=inv_met,
        psnfl_delta_pct_gdp_yr5=psnfl_pct_yr5,
        psnfl_delta_pct_gdp_yr10=psnfl_pct_yr10,
        psnfl_ratio_falling_yr5_to_yr10=falling,
        notes=notes,
    )
