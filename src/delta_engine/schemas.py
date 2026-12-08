"""Pydantic v2 schemas enforcing evidence badges (A-E), units, price basis,
and presentation formatting rules for Project DELTA.

Internal calculations always run at full float64 / Decimal precision.
Display formatting helpers (format_gbp_bn, format_sig_figs) are applied strictly
at the presentation layer and NEVER obscure non-zero sub-£0.05bn flows as zero.
"""

from __future__ import annotations

import math
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

EvidenceBadge = Literal["A", "B", "C", "D", "E"]
ONSClassificationMode = Literal["full_loan", "partitioned", "full_expenditure"]
IFRS9MeasurementMode = Literal["amortised_cost", "FVTPL"]
StudentReformArm = Literal["REF-FREM-35", "REF-FREM-40", "REF-FREM-SPA"]
PBSASpecMode = Literal[
    "surplus_public_land_central",
    "low_rise_campus_floor",
    "voluntary_open_market_brownfield",
    "london_open_market_hrb_memo",
]
TaxPortfolioId = Literal["labour_fiscal_rules", "labour_high_basket_reserve", "lib_dem_fairness_wealth"]
PESIndexationBasis = Literal["rpi_real", "nominal_0pct"]
ThresholdIndexationMode = Literal["rpi", "awe"]


class ProvenancedParameter(BaseModel):
    """A single locked baseline parameter with mandatory evidence provenance."""

    model_config = ConfigDict(frozen=True)

    value: float | int | bool
    unit: str = Field(..., min_length=1)
    price_year: int = Field(..., ge=2020, le=2035)
    geography: str = Field(..., min_length=2)
    source_url: str = Field(..., min_length=4)
    badge: EvidenceBadge
    notes: str = ""


class ValuationRates(BaseModel):
    """Strictly separated discount/valuation rates (Anti-Defect Rule #4).

    Never deflates a real Green Book STPR as if it were nominal.
    """

    model_config = ConfigDict(frozen=True)

    # Economic / Social Appraisal ONLY (NPV/BCR): HMT Green Book (Oct 2026) real STPR
    stpr_real_yrs_1_30: float = Field(0.030, gt=0.0, lt=0.10)
    stpr_real_yrs_31_75: float = Field(0.025, gt=0.0, lt=0.10)
    stpr_real_yrs_76_plus: float = Field(0.0225, gt=0.0, lt=0.10)

    # Financial Instruments Valuation: HMT PES (2025) 09 FReM (effective 31 March 2026)
    ifrs9_real_to_2029_30: float = Field(-0.0055, gt=-0.05, lt=0.10)
    ifrs9_real_from_2030_31: float = Field(0.0035, gt=-0.05, lt=0.10)
    ifrs9_switch_after_year: int = Field(4, ge=1, le=10)  # 2026/27..2029/30 = 4 years (until Feb 2030)
    pes_frem_nominal_rate: float = Field(0.0245, ge=0.0, lt=0.15)  # Non-indexed nominal rate (2.45%)

    # Macro inflation & sovereign financing rates
    cpi_inflation_steady: float = Field(0.020, ge=0.0, lt=0.15)
    gilt_real_yield_10yr: float = Field(0.022, ge=0.0, lt=0.15)
    pwlb_certainty_real_rate: float = Field(0.0245, ge=0.0, lt=0.15)

    def stpr_rate_for_year(self, year_1indexed: int) -> float:
        """Return HMT Green Book (Oct 2026) real STPR for economic/social CBA ONLY."""
        if year_1indexed <= 30:
            return self.stpr_real_yrs_1_30
        if year_1indexed <= 75:
            return self.stpr_real_yrs_31_75
        return self.stpr_real_yrs_76_plus

    def ifrs9_real_rate_for_year(self, year_1indexed: int) -> float:
        """Return HMT PES (2025) 09 FReM RPI-linked real discount rate (-0.55% then +0.35%)."""
        if year_1indexed <= self.ifrs9_switch_after_year:
            return self.ifrs9_real_to_2029_30
        return self.ifrs9_real_from_2030_31


class TaxMeasureSpec(BaseModel):
    """Single non-overlapping tax measure with mandatory unique tax_base_id."""

    model_config = ConfigDict(frozen=True)

    measure_id: str
    tax_base_id: str
    name: str
    static_yield_bn: float = Field(..., ge=0.0)
    behavioural_haircut: float = Field(..., ge=0.0, lt=1.0)
    ramp_profile_10yr: List[float] = Field(..., min_length=10, max_length=10)
    basic_rate_it_impact: bool = False
    source_url: str
    badge: EvidenceBadge
    notes: str = ""

    @property
    def mature_net_yield_bn(self) -> float:
        return self.static_yield_bn * (1.0 - self.behavioural_haircut)

    @field_validator("ramp_profile_10yr")
    @classmethod
    def _validate_ramp(cls, v: List[float]) -> List[float]:
        for x in v:
            if x < 0.0 or x > 1.0:
                raise ValueError(f"Ramp multiplier {x} outside [0, 1]")
        return v


class TaxPortfolioSpec(BaseModel):
    """Named political tax portfolio referencing unique measures."""

    model_config = ConfigDict(frozen=True)

    display_name: str
    description: str
    measures: List[str] = Field(..., min_length=1)


class DeltaConfigBundle(BaseModel):
    """Complete validated configuration bundle loaded from config/*.yaml."""

    model_config = ConfigDict(frozen=True)

    baselines: Dict[str, Any]
    scenarios: Dict[str, Any]
    tax_packages: Dict[str, Any]
    valuation_rates: ValuationRates

    @model_validator(mode="after")
    def _check_founder_directions(self) -> "DeltaConfigBundle":
        dirs = self.scenarios.get("approved_founder_directions", {})
        if not dirs.get("ledger1_zero_unverified_offsets", False):
            raise ValueError("Anti-Defect Rule #5 violated: Ledger 1 must enforce zero unverified offsets.")
        return self


def load_config_bundle(config_dir: Path | str | None = None) -> DeltaConfigBundle:
    """Load and validate all three YAML configs from config_dir."""
    root = Path(config_dir) if config_dir is not None else Path(__file__).resolve().parents[2] / "config"
    with open(root / "baselines_2026.yaml", "r", encoding="utf-8") as f:
        baselines = yaml.safe_load(f)
    with open(root / "policy_scenarios.yaml", "r", encoding="utf-8") as f:
        scenarios = yaml.safe_load(f)
    with open(root / "tax_packages_2026.yaml", "r", encoding="utf-8") as f:
        tax_packages = yaml.safe_load(f)

    mr = baselines["macro_and_rates"]
    rates = ValuationRates(
        stpr_real_yrs_1_30=float(mr["green_book_stpr_real_yrs_1_30"]["value"]),
        stpr_real_yrs_31_75=float(mr["green_book_stpr_real_yrs_31_75"]["value"]),
        stpr_real_yrs_76_plus=float(mr["green_book_stpr_real_yrs_76_plus"]["value"]),
        ifrs9_real_to_2029_30=float(mr["hmt_ifrs9_real_discount_to_2029_30"]["value"]),
        ifrs9_real_from_2030_31=float(mr["hmt_ifrs9_real_discount_from_2030_31"]["value"]),
        pes_frem_nominal_rate=float(mr["hmt_pes_frem_nominal_discount_rate"]["value"]),
        cpi_inflation_steady=float(mr["cpi_inflation_steady"]["value"]),
        gilt_real_yield_10yr=float(mr["gilt_real_yield_10yr"]["value"]),
        pwlb_certainty_real_rate=float(mr["pwlb_certainty_real_rate"]["value"]),
    )
    return DeltaConfigBundle(
        baselines=baselines,
        scenarios=scenarios,
        tax_packages=tax_packages,
        valuation_rates=rates,
    )


# ==============================================================================
# PRESENTATION-LAYER FORMATTING HELPERS (DUCK BOOK / HMT AQuA BOOK)
# ==============================================================================

def round_sig(val: float, sig: int = 2) -> float:
    """Round a scalar to `sig` significant figures (presentation layer only)."""
    if val == 0.0 or not math.isfinite(val):
        return 0.0
    magnitude = math.floor(math.log10(abs(val)))
    factor = 10.0 ** (sig - 1 - magnitude)
    return round(val * factor) / factor


def format_sig_figs(val: float, sig: int = 2, prefix: str = "", suffix: str = "") -> str:
    """Format uncertain micro quantities to 2 significant figures."""
    if val == 0.0 or not math.isfinite(val):
        return f"{prefix}0{suffix}"
    rounded = round_sig(val, sig=sig)
    magnitude = math.floor(math.log10(abs(rounded)))
    sign_str = "-" if rounded < 0 else ""
    abs_val = abs(rounded)
    if magnitude >= sig - 1:
        return f"{sign_str}{prefix}{int(round(abs_val)):,}{suffix}"
    decimals = max(0, (sig - 1) - magnitude)
    return f"{sign_str}{prefix}{abs_val:,.{decimals}f}{suffix}"


def format_gbp_bn(val_bn: float, signed: bool = True) -> str:
    """Format fiscal aggregates to nearest £0.1bn WITHOUT obscuring sub-£0.05bn flows as zero.

    - Exact zero (|val| < 1e-9): '£0.0bn'
    - Non-zero sub-£0.05bn (1e-9 <= |val| < 0.05): formatted in £m (2 s.f.) so non-zero flows
      are never silently zeroed out (e.g. '+£32m' or '-£12m').
    - >= £0.05bn: formatted to nearest £0.1bn (e.g. '+£39.1bn' or '-£12.4bn').
    """
    if not math.isfinite(val_bn):
        return "n/a"
    if abs(val_bn) < 1e-9:
        return "£0.0bn"
    sign = "+" if (signed and val_bn > 0) else ("-" if val_bn < 0 else "")
    abs_bn = abs(val_bn)
    if abs_bn < 0.05:
        val_m = abs_bn * 1_000.0
        if val_m < 1.0:
            return f"{sign}£{val_m:.2f}m"
        return f"{sign}£{format_sig_figs(val_m, sig=2)}m"
    return f"{sign}£{abs_bn:.1f}bn"


def decimal_pence(val: Decimal | float | str | int) -> Decimal:
    """Quantise monetary amounts to exact GBP pence (HALF_UP)."""
    from decimal import ROUND_HALF_UP

    d = val if isinstance(val, Decimal) else Decimal(str(val))
    return d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
