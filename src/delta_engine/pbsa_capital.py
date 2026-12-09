"""RP-2: Public Trust PBSA (SPTSA) 50-Year Split-Spec S.11001 Capital Engine (v0.4.0).

Strictly Non-CPO 2026 Quantity-Surveyor Delivery Architecture (zero LURA 2023 hope-value CPOs;
zero commercial developer margin):
  - v0.4.0 Active Lead (`split_spec_s11001_v040`): 1,020,000 beds across three split-spec tiers
    totalling £84.72bn (£83,059/bed blended, constant 2026 prices):
      * Tier 2 New Build (800,000 beds, EPC Band A, 42 kWh/m²/yr, Layout A en-suite GRP pod,
        25.5 m² GIA / 18.67 m² net) @ £92,000/bed blended (£79k Nat / £120k Lon) = £73.60bn.
      * Tier 1A University Hall Voluntary Transfers & Retrofits (180,000 beds, EPC Band B,
        68 kWh/m²/yr, Layout B 2 lockable WCs + 2 lockable showers, 23.0 m² GIA / 17.20 m² net,
        incl. ~12k natural 2026-36 PFI handbacks & ~15k-20k voluntary debt-substitution waivers)
        @ £44,000/bed blended (£40k Nat / £62k Lon; £0 land transfer) = £7.92bn.
      * Tier 1B Option T3 Voluntary Turnkey Acquisitions (40,000 beds of non-core commercial PBSA,
        ~91% EPC A/B; rolling decant buffer for Tier 1A retrofits) @ £80,000/bed all-in
        (£72k purchase + £3k SDLT/legal + £5k SPTSA fit-out & 1:18 heat-pump laundry) = £3.20bn.
      * Separate Memo Capital Line: Model C2 Summer-Flex Campus Catering Hub (£561m / £0.6bn
        across 25% of off-campus precincts; self-financing at 113% DSCR).
  - Decoupled 9-Year Delivery Ramp (Years 1-9): separates immediate Tier 1A operational transfers
    from rolling EPC-B retrofits, yielding 150k -> 1,020k cumulative active beds and 3.792m
    unplaced living-away student-years feeding Option T1-B.
  - ONS Public Non-Financial Corporation (`S.11001`) Classification: consolidated into UK PSCBD,
    PSNI, PSNB, PSND, PSNFL, and PSNW (outside DfE CDEL and Maastricht GGGD), with explicit
    PIM P.51c depreciation (strictly PSNB-neutral: +P.51c in PSCBD, -P.51c in PSNI) and
    intra-sector PWLB consolidation crediting the 40 bps HRA NLF margin (+£0.339bn/yr peak;
    80 bps Certainty Rate memo +£0.678bn/yr) alongside recalibrated summer surplus (£209.5m/yr).
  - Retains all four v0.3.2 non-CPO sensitivities (`low_rise_campus_floor`,
    `surplus_public_land_central`, `voluntary_open_market_brownfield`,
    `london_open_market_hrb_memo`) in Table 4A for full audit comparison.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from delta_engine.schemas import DeltaConfigBundle, PBSASpecMode

# ==============================================================================
# v0.4.0 SPLIT-SPEC 1,020,000-BED PORTFOLIO CONSTANTS (£84.72bn, CONSTANT 2026)
# ==============================================================================

TIER2_NEW_BUILD_BEDS: int = 800_000
TIER2_NEW_BUILD_COST_PER_BED_GBP: float = 92_000.0        # £79k Nat / £120k Lon blended (Zero-CPO EUV land + build/BSA)
TIER2_NEW_BUILD_CAPEX_BN: float = TIER2_NEW_BUILD_BEDS * TIER2_NEW_BUILD_COST_PER_BED_GBP / 1e9  # £73.60bn

TIER1A_RETROFIT_BEDS: int = 180_000
TIER1A_RETROFIT_COST_PER_BED_GBP: float = 44_000.0        # £40k Nat / £62k Lon blended (£0 voluntary transfer land)
TIER1A_RETROFIT_CAPEX_BN: float = TIER1A_RETROFIT_BEDS * TIER1A_RETROFIT_COST_PER_BED_GBP / 1e9  # £7.92bn

TIER1B_T3_TURNKEY_BEDS: int = 40_000
TIER1B_T3_TURNKEY_COST_PER_BED_GBP: float = 80_000.0      # £72k purchase + £3k SDLT/legal + £5k SPTSA fit-out & laundry
TIER1B_T3_TURNKEY_CAPEX_BN: float = TIER1B_T3_TURNKEY_BEDS * TIER1B_T3_TURNKEY_COST_PER_BED_GBP / 1e9  # £3.20bn

SPLIT_SPEC_TOTAL_BEDS: int = TIER2_NEW_BUILD_BEDS + TIER1A_RETROFIT_BEDS + TIER1B_T3_TURNKEY_BEDS  # 1,020,000
SPLIT_SPEC_TOTAL_CAPEX_BN: float = TIER2_NEW_BUILD_CAPEX_BN + TIER1A_RETROFIT_CAPEX_BN + TIER1B_T3_TURNKEY_CAPEX_BN  # £84.72bn
SPLIT_SPEC_BLENDED_CAPEX_PER_BED_GBP: float = SPLIT_SPEC_TOTAL_CAPEX_BN * 1e9 / SPLIT_SPEC_TOTAL_BEDS  # £83,058.82

# Separate memo capital line: Model C2 Summer-Flex Campus Catering Hub
MODEL_C2_CATERING_HUB_MEMO: Dict[str, Any] = {
    "programme_name": "Model C2 Summer-Flex Campus Catering Hub (Memo)",
    "precinct_coverage_share": 0.25,
    "capex_m_gbp": 561.0,
    "capex_bn_gbp": 0.561,
    "annual_summer_full_board_margin_m_gbp": 22.4,
    "annual_pwlb_debt_service_m_gbp": 19.8,
    "dscr_pct": round(100.0 * 22.4 / 19.8, 1),  # 113.1% (~113% DSCR)
    "included_in_core_84_72bn_capex": False,
}

# ==============================================================================
# DECOUPLED 9-YEAR DELIVERY RAMP VECTORS (THOUSANDS OF BEDS / YEAR, YEARS 1-9)
# ==============================================================================

TIER1A_ACTIVE_TRANSFER_RAMP_Y1_Y9: List[int] = [120, 35, 13, 3, 2, 2, 2, 2, 1]       # Sum = 180k
TIER1A_RETROFIT_COMPLETION_RAMP_Y1_Y9: List[int] = [15, 25, 35, 35, 30, 20, 10, 5, 5] # Sum = 180k
TIER1B_T3_TURNKEY_ACQ_RAMP_Y1_Y9: List[int] = [15, 15, 10, 0, 0, 0, 0, 0, 0]          # Sum = 40k
TIER2_NEW_BUILD_RAMP_Y1_Y9: List[int] = [15, 45, 85, 115, 130, 130, 120, 95, 65]      # Sum = 800k

CUMULATIVE_ACTIVE_BEDS_Y1_Y9_K: List[int] = [
    int(sum(TIER1A_ACTIVE_TRANSFER_RAMP_Y1_Y9[:i]) + sum(TIER1B_T3_TURNKEY_ACQ_RAMP_Y1_Y9[:i]) + sum(TIER2_NEW_BUILD_RAMP_Y1_Y9[:i]))
    for i in range(1, 10)
]  # [150, 245, 353, 471, 603, 735, 857, 954, 1020]

UNPLACED_Y1_Y9_K: List[int] = [1020 - x for x in CUMULATIVE_ACTIVE_BEDS_Y1_Y9_K]  # [870, 775, 667, 549, 417, 285, 163, 66, 0]; sum = 3,792k

assert sum(TIER1A_ACTIVE_TRANSFER_RAMP_Y1_Y9) == 180
assert sum(TIER1A_RETROFIT_COMPLETION_RAMP_Y1_Y9) == 180
assert sum(TIER1B_T3_TURNKEY_ACQ_RAMP_Y1_Y9) == 40
assert sum(TIER2_NEW_BUILD_RAMP_Y1_Y9) == 800
assert CUMULATIVE_ACTIVE_BEDS_Y1_Y9_K == [150, 245, 353, 471, 603, 735, 857, 954, 1020]
assert UNPLACED_Y1_Y9_K == [870, 775, 667, 549, 417, 285, 163, 66, 0]
assert sum(UNPLACED_Y1_Y9_K) == 3_792

# ==============================================================================
# LOCKED ITEMISED 50-YEAR FF&E, SINKING FUND & BOTTOM-UP OPEX STAFFING SCHEDULES
# ==============================================================================

SPLIT_SPEC_TIERS_DETAIL: Tuple[Dict[str, Any], ...] = (
    {
        "tier_id": "Tier 2",
        "tier_label": "Tier 2 New Build (EPC Band A, Layout A En-Suite GRP Pod)",
        "beds": TIER2_NEW_BUILD_BEDS,
        "epc_band": "A",
        "thermal_kwh_m2_yr": 42.0,
        "gia_m2_per_bed": 25.5,
        "net_m2_per_bed": 18.67,
        "national_cost_gbp": 79_000.0,
        "london_cost_gbp": 120_000.0,
        "blended_cost_gbp": TIER2_NEW_BUILD_COST_PER_BED_GBP,
        "total_capex_bn": TIER2_NEW_BUILD_CAPEX_BN,
        "land_policy": "Zero-CPO EUV surplus public, NHS, university, and LA land",
    },
    {
        "tier_id": "Tier 1A",
        "tier_label": "Tier 1A University Hall Voluntary Transfers and Retrofits (EPC Band B, Layout B)",
        "beds": TIER1A_RETROFIT_BEDS,
        "epc_band": "B",
        "thermal_kwh_m2_yr": 68.0,
        "gia_m2_per_bed": 23.0,
        "net_m2_per_bed": 17.20,
        "national_cost_gbp": 40_000.0,
        "london_cost_gbp": 62_000.0,
        "blended_cost_gbp": TIER1A_RETROFIT_COST_PER_BED_GBP,
        "total_capex_bn": TIER1A_RETROFIT_CAPEX_BN,
        "land_policy": "£0 voluntary land transfer; incl. ~12k 2026-36 PFI handbacks & ~15k-20k debt-substitution waivers",
    },
    {
        "tier_id": "Tier 1B (T3)",
        "tier_label": "Tier 1B Option T3 Voluntary Turnkey Commercial PBSA Acquisitions (Decant Buffer)",
        "beds": TIER1B_T3_TURNKEY_BEDS,
        "epc_band": "A/B (~91%)",
        "thermal_kwh_m2_yr": 52.0,
        "gia_m2_per_bed": 24.0,
        "net_m2_per_bed": 18.00,
        "national_cost_gbp": 80_000.0,
        "london_cost_gbp": 80_000.0,
        "blended_cost_gbp": TIER1B_T3_TURNKEY_COST_PER_BED_GBP,
        "total_capex_bn": TIER1B_T3_TURNKEY_CAPEX_BN,
        "land_policy": "Voluntary non-core disposal pool (£72k purchase + £3k SDLT/legal + £5k fit-out & 1:18 laundry)",
    },
)

INITIAL_TURNKEY_FFE_SCHEDULE: Dict[str, Any] = {
    "total_per_bed_gbp": 3_200.0,
    "total_per_6bed_flat_gbp": 19_200.0,
    "bedroom_subtotal_per_bed_gbp": 1_850.0,
    "shared_kitchen_lounge_per_bed_gbp": 1_350.0,
    "shared_kitchen_lounge_per_6bed_flat_gbp": 8_100.0,
    "bedroom_items_per_bed_gbp": {
        "4ft_steel_fsc_bed_and_storage": 420.0,
        "bs7177_crib5_mattress": 260.0,
        "hpl_1_4m_desk_and_lockable_pedestal": 290.0,
        "bifma_ergonomic_chair": 160.0,
        "built_in_wardrobe_and_mirror": 340.0,
        "thermal_blackout_blind": 85.0,
        "fd30s_fire_acoustic_door_and_salto_rfid": 210.0,
        "wifi7_ap_usbc_pd_and_led_lamp": 85.0,
    },
    "shared_kitchen_lounge_items_per_6bed_flat_gbp": {
        "two_350l_a_fridges_and_two_280l_freezers": 2_600.0,
        "two_4zone_induction_hobs_and_two_fan_ovens_extractors": 1_900.0,
        "combi_microwave_wras_dishwasher_kettles_toasters": 1_270.0,
        "six_lockable_dry_food_cupboards_and_worktop": 780.0,
        "six_seat_dining_set_two_crib5_sofas_55in_screen": 1_550.0,
    },
}

assert abs(sum(INITIAL_TURNKEY_FFE_SCHEDULE["bedroom_items_per_bed_gbp"].values()) - 1_850.0) < 1e-9
assert abs(sum(INITIAL_TURNKEY_FFE_SCHEDULE["shared_kitchen_lounge_items_per_6bed_flat_gbp"].values()) - 8_100.0) < 1e-9
assert abs(1_850.0 + 8_100.0 / 6.0 - 3_200.0) < 1e-9

SINKING_FUND_LIFECYCLE_SPEC: Dict[str, Any] = {
    "annual_contribution_per_bed_exact_gbp": 863.78,
    "annual_contribution_per_bed_rounded_gbp": 860.0,
    "annual_contribution_full_estate_bn": SPLIT_SPEC_TOTAL_BEDS * 863.78 / 1e9,  # £0.8810556bn (~£0.881bn/yr)
    "fisher_real_discount_rate": 0.02451,
    "minor_interior_revamp_per_bed_gbp": 4_000.0,
    "minor_revamp_ages_years": (7, 14, 21, 28, 35, 42),
    "major_me_facade_overhaul_per_bed_gbp": 20_000.0,
    "major_overhaul_age_year": 25,
    "laundry_hub_fleet_ratio_beds_per_pair": 18,
    "laundry_hub_pairs_total": 56_667,
    "laundry_hub_replacement_per_bed_gbp": 180.0,
    "laundry_hub_replacement_total_m_gbp": 183.6,
    "reference_peak_cash_balance_yr24_real_bn": 8.5,
    "reference_peak_cash_balance_yr24_nominal_bn": 13.6,
    "reference_pwlb_revolving_bridge_yr36_real_bn": -5.4,
    "reference_pwlb_revolving_bridge_yr36_nominal_bn": -10.8,
    "reference_bridge_extinguish_year": 58,
}

BOTTOM_UP_OPEX_SCHEDULE: Tuple[Dict[str, Any], ...] = (
    {
        "line_id": "site_ops_payroll",
        "category": "Local Site Operations Payroll (~16.5 FTEs per 1,000 beds; ~16,800 FTEs)",
        "national_gbp_per_bed": 720.0,
        "london_gbp_per_bed": 880.0,
    },
    {
        "line_id": "hq_admin_payroll_and_audit",
        "category": "Central and Regional SPTSA HQ Admin Payroll, IT, Offices and NAO Audit (~2.1 FTEs per 1,000 beds; ~2,150 FTEs)",
        "national_gbp_per_bed": 150.0,
        "london_gbp_per_bed": 160.0,
    },
    {
        "line_id": "reactive_repairs_and_grounds",
        "category": "Reactive Day-to-Day Repairs and Grounds (ANUK and Unipol 24hr, 5d and 28d SLAs)",
        "national_gbp_per_bed": 320.0,
        "london_gbp_per_bed": 400.0,
    },
    {
        "line_id": "insurance",
        "category": "Building, Terrorism and Public Liability Insurance",
        "national_gbp_per_bed": 210.0,
        "london_gbp_per_bed": 280.0,
    },
    {
        "line_id": "statutory_safety_and_laundry",
        "category": "Statutory Fire, BSR, Lift, Legionella and EICR Testing plus £12 Laundry Servicing",
        "national_gbp_per_bed": 170.0,
        "london_gbp_per_bed": 220.0,
    },
    {
        "line_id": "waste_supplies_and_rfid",
        "category": "Commercial Waste, Communal Supplies and RFID Portal Licences",
        "national_gbp_per_bed": 110.0,
        "london_gbp_per_bed": 130.0,
    },
    {
        "line_id": "void_bad_debt_wage_buffer",
        "category": "5.0% Void, Bad-Debt and Real-Wage Contingency Buffer",
        "national_gbp_per_bed": 220.0,
        "london_gbp_per_bed": 330.0,
    },
)

OPEX_NATIONAL_TOTAL_GBP: float = sum(r["national_gbp_per_bed"] for r in BOTTOM_UP_OPEX_SCHEDULE)
OPEX_LONDON_TOTAL_GBP: float = sum(r["london_gbp_per_bed"] for r in BOTTOM_UP_OPEX_SCHEDULE)
assert abs(OPEX_NATIONAL_TOTAL_GBP - 1_900.0) < 1e-9
assert abs(OPEX_LONDON_TOTAL_GBP - 2_400.0) < 1e-9

OPEX_FTE_STAFFING_BREAKDOWN: Tuple[Dict[str, Any], ...] = (
    {"role": "Site Operations Manager", "tier": "Local Site", "ftes_per_1000_beds": 1.0, "national_salary_gbp": 44_000.0, "london_salary_gbp": 52_000.0},
    {"role": "Assistant Manager, Welfare and Allocations", "tier": "Local Site", "ftes_per_1000_beds": 2.5, "national_salary_gbp": 31_000.0, "london_salary_gbp": 37_000.0},
    {"role": "24/7 Pastoral, Reception and Security Cover", "tier": "Local Site", "ftes_per_1000_beds": 6.0, "national_salary_gbp": 28_000.0, "london_salary_gbp": 34_000.0},
    {"role": "In-House Maintenance Technicians", "tier": "Local Site", "ftes_per_1000_beds": 3.0, "national_salary_gbp": 34_000.0, "london_salary_gbp": 41_000.0},
    {"role": "Communal Cleaners and Turnaround Staff", "tier": "Local Site", "ftes_per_1000_beds": 4.0, "national_salary_gbp": 26_000.0, "london_salary_gbp": 31_000.0},
    {"role": "Central and Regional HQ (Board, Treasury, BSR, IT, CCS, Legal)", "tier": "HQ", "ftes_per_1000_beds": 2.1, "national_salary_gbp": 56_000.0, "london_salary_gbp": 64_000.0},
)

# Post-December 2026 Summer Revenue Recalibration (With Four-Limb SPTSA Act Override)
SUMMER_REVENUE_SCHEDULE: Dict[str, Any] = {
    "lease_40wk_share": 0.65,
    "lease_40wk_beds": 663_000,
    "lease_52wk_share": 0.35,
    "lease_52wk_beds": 357_000,
    "domestic_annuity_lockin_pct": 90.0,
    "summer_window_weeks": 8.0,
    "net_margin_per_bed_week_gbp": 143.0,
    "central_with_override": {
        "occupancy_pct": 27.6,
        "beds_k": 183.1,
        "bed_weeks_m": 1.465,
        "annual_net_margin_m_gbp": 209.5,
        "annual_net_margin_bn": 0.2095,
        "channels_beds_k": {
            "pre_sessional_eap": 15.0,
            "junior_elt": 25.0,
            "conferences": 35.0,
            "domestic_summer_schools": 8.1,
            "nhs_electives": 6.3,
            "managed_tourist_festival_lets": 93.8,
        },
    },
    "downside_no_override": {
        "occupancy_pct": 13.5,
        "beds_k": 89.4,
        "annual_net_margin_m_gbp": 102.2,
        "annual_net_margin_bn": 0.1022,
    },
}


def compute_s11001_consolidation_summary(
    total_capex_bn: float = SPLIT_SPEC_TOTAL_CAPEX_BN,
    sinking_fund_cash_bn: float = SINKING_FUND_LIFECYCLE_SPEC["annual_contribution_full_estate_bn"],
    summer_surplus_bn: float = SUMMER_REVENUE_SCHEDULE["central_with_override"]["annual_net_margin_bn"],
    pim_life_years: int = 50,
    pim_early_factor: float = 0.75,
    nlf_hra_spread_bps: float = 40.0,
    nlf_certainty_spread_bps: float = 80.0,
) -> Dict[str, Any]:
    """Compute exact ONS S.11001 PNFC PIM P.51c depreciation wedge & NLF margin consolidation."""
    steady_p51c_bn = total_capex_bn / float(pim_life_years)            # 84.72 / 50 = £1.6944bn/yr
    early_p51c_bn = steady_p51c_bn * pim_early_factor                  # 0.75 * 1.6944 = £1.2708bn/yr
    wedge_early_bn = early_p51c_bn - sinking_fund_cash_bn              # +£0.3897bn/yr (+£0.390bn)
    wedge_steady_bn = steady_p51c_bn - sinking_fund_cash_bn            # +£0.8133bn/yr (+£0.813bn)
    nlf_40bps_peak_bn = total_capex_bn * (nlf_hra_spread_bps / 10_000.0)        # £0.33888bn/yr (£0.339bn)
    nlf_80bps_memo_bn = total_capex_bn * (nlf_certainty_spread_bps / 10_000.0)  # £0.67776bn/yr (£0.678bn)
    consolidated_cover_40bps_bn = sinking_fund_cash_bn + nlf_40bps_peak_bn + summer_surplus_bn  # £1.4294bn (~£1.430bn)
    consolidated_cover_80bps_bn = sinking_fund_cash_bn + nlf_80bps_memo_bn + summer_surplus_bn  # £1.7683bn (~£1.768bn)

    return {
        "ons_sector_code": "S.11001",
        "ons_sector_name": "Public Non-Financial Corporation (PNFC)",
        "outside_dfe_cdel": True,
        "outside_maastricht_gggd": True,
        "consolidated_aggregates": ("PSCBD", "PSNI", "PSNB", "PSND", "PSNFL", "PSNW"),
        "an111_dwellings_capex_bn": total_capex_bn,
        "pim_life_years": pim_life_years,
        "pim_p51c_early_hyperbolic_bn": early_p51c_bn,
        "pim_p51c_steady_state_bn": steady_p51c_bn,
        "sinking_fund_cash_bn": sinking_fund_cash_bn,
        "p51c_pscbd_wedge_early_bn": wedge_early_bn,
        "p51c_pscbd_wedge_steady_bn": wedge_steady_bn,
        "p51c_psnb_net_impact_bn": 0.0,  # Exact +P.51c in PSCBD, -P.51c in PSNI -> £0.0bn on PSNB
        "nlf_40bps_hra_margin_peak_bn": nlf_40bps_peak_bn,
        "nlf_80bps_certainty_memo_bn": nlf_80bps_memo_bn,
        "summer_surplus_central_bn": summer_surplus_bn,
        "consolidated_current_cover_40bps_bn": consolidated_cover_40bps_bn,
        "consolidated_current_cover_80bps_bn": consolidated_cover_80bps_bn,
    }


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
    # v0.4.0 S.11001 PNFC, Split-Spec, Itemised FF&E/OPEX/Sinking & Summer Diagnostics
    s11001_summary: Dict[str, Any]
    split_spec_tiers: Tuple[Dict[str, Any], ...]
    ffe_schedule: Dict[str, Any]
    opex_schedule: Tuple[Dict[str, Any], ...]
    opex_fte_breakdown: Tuple[Dict[str, Any], ...]
    sinking_fund_spec: Dict[str, Any]
    summer_revenue_schedule: Dict[str, Any]
    catering_hub_memo: Dict[str, Any]
    sinking_fund_60yr_df: pd.DataFrame


def _annual_build_profile(total_beds: int, rollout_years: int) -> List[int]:
    """Generate a smooth phased rollout profile summing identically to total_beds (v0.3.2 pathways)."""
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
    if spec_mode == "split_spec_s11001_v040":
        # Blended land across 800k Tier 2 (£6.2k EUV) + 180k Tier 1A (£0) + 40k Tier 1B (~£10k implied)
        land_blended = (TIER2_NEW_BUILD_BEDS * 6_200.0 + TIER1B_T3_TURNKEY_BEDS * 10_000.0) / SPLIT_SPEC_TOTAL_BEDS
        build_blended = SPLIT_SPEC_BLENDED_CAPEX_PER_BED_GBP - land_blended
        return (
            "v0.4.0 Lead: Split-Spec S.11001 SPTSA (800k New + 180k Retrofit + 40k T3 Turnkey)",
            land_blended,
            build_blended,
            "S.11001 PNFC; decoupled 9-yr ramp; £863.78/bed sinking fund; amortises to £0.0bn by Year 50.",
        )
    if spec_mode == "low_rise_campus_floor":
        return (
            "1a. Low-Rise (<18m) Campus MMC Floor",
            float(levers["pathway_1a_low_rise_floor_land_gbp"]),
            float(levers["pathway_1a_low_rise_floor_build_gbp"]),
            "Best-case peppercorn public land + <=6-storey (<18m) MMC avoiding HRB Gateway 2/3.",
        )
    if spec_mode == "surplus_public_land_central":
        return (
            "1b. Surplus Public/NHS/LA Land — 2026 QS Central (v0.3.2 Reference)",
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


def _simulate_sinking_fund_60yr(
    vintages_beds_y1_y9: np.ndarray,
    annual_contrib_per_bed: float = SINKING_FUND_LIFECYCLE_SPEC["annual_contribution_per_bed_exact_gbp"],
    fisher_real_rate: float = SINKING_FUND_LIFECYCLE_SPEC["fisher_real_discount_rate"],
    cpih_rate: float = 0.020,
) -> pd.DataFrame:
    """Simulate the 60-year pooled CPIH-indexed sinking fund & Years 30-50 PWLB liquidity bridge."""
    bal_real = 0.0
    rows: List[Dict[str, Any]] = []
    for yr in range(1, 61):
        end_beds = float(np.sum(vintages_beds_y1_y9[: min(yr, 9)]))
        prev_beds = float(np.sum(vintages_beds_y1_y9[: min(yr - 1, 9)])) if yr > 1 else 0.0
        op_beds = 0.5 * (prev_beds + end_beds)
        contrib_bn = op_beds * annual_contrib_per_bed / 1e9

        draw_bn = 0.0
        for v_idx, v_beds in enumerate(vintages_beds_y1_y9):
            age = yr - (v_idx + 1)
            if age in SINKING_FUND_LIFECYCLE_SPEC["minor_revamp_ages_years"]:
                draw_bn += v_beds * SINKING_FUND_LIFECYCLE_SPEC["minor_interior_revamp_per_bed_gbp"] / 1e9
            if age == SINKING_FUND_LIFECYCLE_SPEC["major_overhaul_age_year"]:
                draw_bn += v_beds * SINKING_FUND_LIFECYCLE_SPEC["major_me_facade_overhaul_per_bed_gbp"] / 1e9
            if age in (10, 20, 30, 40, 50):
                draw_bn += v_beds * SINKING_FUND_LIFECYCLE_SPEC["laundry_hub_replacement_per_bed_gbp"] / 1e9

        bal_real = bal_real * (1.0 + fisher_real_rate) + contrib_bn - draw_bn
        bal_nom = bal_real * ((1.0 + cpih_rate) ** (yr - 1))
        rows.append(
            {
                "year": yr,
                "operational_beds": op_beds,
                "sinking_contrib_real_bn": contrib_bn,
                "lifecycle_capex_draw_real_bn": draw_bn,
                "pooled_sinking_balance_real_bn": bal_real,
                "pooled_sinking_balance_nominal_bn": bal_nom,
                "pwlb_revolving_bridge_drawn_real_bn": max(0.0, -bal_real),
            }
        )
    return pd.DataFrame(rows)


def _simulate_split_spec_s11001(
    cfg: DeltaConfigBundle,
) -> Dict[str, Any]:
    """Run the v0.4.0 Split-Spec S.11001 PNFC 50-year capital, PIM P.51c & NLF consolidation engine."""
    levers = cfg.scenarios["pbsa_levers"]
    mr = cfg.baselines["macro_and_rates"]
    pathway_label, land_per_bed, build_per_bed, viability_note = _resolve_pathway_costs(
        levers, "split_spec_s11001_v040"
    )

    total_beds = SPLIT_SPEC_TOTAL_BEDS
    blended_capex_per_bed = SPLIT_SPEC_BLENDED_CAPEX_PER_BED_GBP
    total_capex_bn = SPLIT_SPEC_TOTAL_CAPEX_BN

    s40 = float(levers["lease_40wk_share"])
    s52 = float(levers["lease_52wk_share"])
    london_share = float(levers.get("split_spec_london_bed_share", 0.20))
    nat_share = 1.0 - london_share

    nat_40wk_annual = 40.0 * float(levers["national_40wk_weekly_rent_gbp"])   # £5,100.00
    lon_40wk_annual = 40.0 * float(levers["london_40wk_weekly_rent_gbp"])     # £6,900.00
    nat_52wk_annual = float(levers["national_52wk_annual_rent_gbp"])          # £6,000.00
    lon_52wk_annual = float(levers["london_52wk_annual_rent_gbp"])            # £8,164.93

    # Recalibrated post-December 2026 summer net surplus (£209.5m/yr across 1.02m beds)
    summer_net_bn = float(levers.get("split_spec_summer_net_margin_central_m", 209.5)) / 1e3
    summer_per_bed = summer_net_bn * 1e9 / float(total_beds)

    rent_nat = s40 * nat_40wk_annual + s52 * nat_52wk_annual
    rent_lon = s40 * lon_40wk_annual + s52 * lon_52wk_annual
    blended_rev_per_bed = nat_share * rent_nat + london_share * rent_lon + summer_per_bed

    opex_per_bed = nat_share * OPEX_NATIONAL_TOTAL_GBP + london_share * OPEX_LONDON_TOTAL_GBP  # £2,000.00/bed at 20% Lon
    sinking_per_bed = float(levers.get("split_spec_sinking_fund_per_bed_gbp", 863.78))
    stabilised_noi_per_bed = blended_rev_per_bed - opex_per_bed - sinking_per_bed
    yield_on_cost_pct = 100.0 * stabilised_noi_per_bed / blended_capex_per_bed

    pwlb_r = cfg.valuation_rates.pwlb_certainty_real_rate  # 2.45% real PWLB HRA
    nlf_spread_bps = float(mr.get("pwlb_hra_nlf_spread_bps", {}).get("value", 40.0))
    nlf_certainty_bps = float(mr.get("pwlb_certainty_nlf_spread_bps", {}).get("value", 80.0))
    consolidated_gilt_r = max(0.0005, pwlb_r - nlf_spread_bps / 10_000.0)  # 2.05% real external gilt

    pim_life = int(levers.get("split_spec_pim_life_years", 50))
    pim_early_factor = float(levers.get("split_spec_pim_early_hyperbolic_factor", 0.75))
    pim_early_yrs = int(levers.get("split_spec_pim_early_years", 20))

    # Decoupled 9-year delivery vectors (exact integer beds)
    t1a_tr = np.array(TIER1A_ACTIVE_TRANSFER_RAMP_Y1_Y9, dtype=np.float64) * 1_000.0
    t1a_rf = np.array(TIER1A_RETROFIT_COMPLETION_RAMP_Y1_Y9, dtype=np.float64) * 1_000.0
    t1b_ac = np.array(TIER1B_T3_TURNKEY_ACQ_RAMP_Y1_Y9, dtype=np.float64) * 1_000.0
    t2_nb = np.array(TIER2_NEW_BUILD_RAMP_Y1_Y9, dtype=np.float64) * 1_000.0
    active_additions_y1_y9 = t1a_tr + t1b_ac + t2_nb

    sinking_60yr_df = _simulate_sinking_fund_60yr(
        vintages_beds_y1_y9=active_additions_y1_y9,
        annual_contrib_per_bed=sinking_per_bed,
        fisher_real_rate=SINKING_FUND_LIFECYCLE_SPEC["fisher_real_discount_rate"],
        cpih_rate=cfg.valuation_rates.cpi_inflation_steady,
    )

    s11001_summary = compute_s11001_consolidation_summary(
        total_capex_bn=total_capex_bn,
        sinking_fund_cash_bn=total_beds * sinking_per_bed / 1e9,
        summer_surplus_bn=summer_net_bn,
        pim_life_years=pim_life,
        pim_early_factor=pim_early_factor,
        nlf_hra_spread_bps=nlf_spread_bps,
        nlf_certainty_spread_bps=nlf_certainty_bps,
    )

    opening_debt_bn = 0.0
    cum_active_beds = 0.0
    cum_retrofitted_beds = 0.0
    cum_capex_bn = 0.0
    cum_psnb_bn = 0.0
    rows: List[Dict[str, Any]] = []

    for yr in range(1, 51):
        idx = yr - 1
        if yr <= 9:
            new_active = float(active_additions_y1_y9[idx])
            t1a_tr_yr = float(t1a_tr[idx])
            t1a_rf_yr = float(t1a_rf[idx])
            t1b_ac_yr = float(t1b_ac[idx])
            t2_nb_yr = float(t2_nb[idx])
            gross_capex_bn = (
                t1a_rf_yr * TIER1A_RETROFIT_COST_PER_BED_GBP
                + t1b_ac_yr * TIER1B_T3_TURNKEY_COST_PER_BED_GBP
                + t2_nb_yr * TIER2_NEW_BUILD_COST_PER_BED_GBP
            ) / 1e9
        else:
            new_active = 0.0
            t1a_tr_yr = 0.0
            t1a_rf_yr = 0.0
            t1b_ac_yr = 0.0
            t2_nb_yr = 0.0
            gross_capex_bn = 0.0

        operational_beds = cum_active_beds + 0.5 * new_active
        cum_active_beds += new_active
        cum_retrofitted_beds += t1a_rf_yr
        cum_capex_bn += gross_capex_bn
        unplaced_beds = max(0.0, float(total_beds) - cum_active_beds)

        gross_rev_bn = operational_beds * blended_rev_per_bed / 1e9
        opex_bn = operational_beds * opex_per_bed / 1e9
        ebitda_bn = gross_rev_bn - opex_bn

        sink_row = sinking_60yr_df.iloc[idx]
        sinking_contrib_bn = float(sink_row["sinking_contrib_real_bn"])
        lifecycle_capex_draw_bn = float(sink_row["lifecycle_capex_draw_real_bn"])
        sinking_real_bal_bn = float(sink_row["pooled_sinking_balance_real_bn"])
        sinking_nom_bal_bn = float(sink_row["pooled_sinking_balance_nominal_bn"])

        noi_after_sinking_bn = ebitda_bn - sinking_contrib_bn

        # Standalone SPTSA PWLB HRA debt evolution (2.45% real PWLB)
        pwlb_interest_bn = opening_debt_bn * pwlb_r
        closing_pwlb_debt_bn = max(
            0.0, opening_debt_bn + pwlb_interest_bn + gross_capex_bn - noi_after_sinking_bn
        )
        pwlb_principal_bn = max(0.0, opening_debt_bn + gross_capex_bn - closing_pwlb_debt_bn)

        # Consolidated UK Public Sector (S.13 + S.11001):
        # Intra-sector PWLB F.4 & D.41 eliminate to £0; external gilt yield charged on debt stock
        consolidated_gilt_interest_bn = opening_debt_bn * consolidated_gilt_r
        nlf_40bps_margin_yr_bn = pwlb_interest_bn - consolidated_gilt_interest_bn

        # ONS PIM P.51c depreciation on AN.111 Dwellings (strictly PSNB-neutral: +P.51c PSCBD, -P.51c PSNI)
        pim_factor = pim_early_factor if yr <= pim_early_yrs else 1.00
        pim_p51c_bn = (cum_capex_bn / float(pim_life)) * pim_factor
        p51c_pscbd_wedge_bn = pim_p51c_bn - sinking_contrib_bn

        # Consolidated S.11001 fiscal aggregates (borrowing-impact sign: + increases deficit, - surplus)
        s11001_pscbd_bn = consolidated_gilt_interest_bn + pim_p51c_bn - ebitda_bn
        s11001_psni_bn = gross_capex_bn + lifecycle_capex_draw_bn - pim_p51c_bn
        s11001_psnb_bn = s11001_pscbd_bn + s11001_psni_bn
        cum_psnb_bn += s11001_psnb_bn

        opening_debt_bn = closing_pwlb_debt_bn

        asset_book_value_bn = cum_capex_bn
        net_worth_psnw_bn = asset_book_value_bn + sinking_real_bal_bn - closing_pwlb_debt_bn
        memo_hmo_homes_released = cum_active_beds / 4.2

        rows.append(
            {
                "year": yr,
                "new_beds_built": int(round(new_active)),
                "cumulative_beds": int(round(cum_active_beds)),
                "operational_beds": operational_beds,
                "tier1a_transfer_beds_yr": int(round(t1a_tr_yr)),
                "tier1a_retrofit_beds_yr": int(round(t1a_rf_yr)),
                "tier1b_turnkey_beds_yr": int(round(t1b_ac_yr)),
                "tier2_newbuild_beds_yr": int(round(t2_nb_yr)),
                "unplaced_living_away_beds": int(round(unplaced_beds)),
                "gross_capex_bn": gross_capex_bn,
                "gross_revenue_bn": gross_rev_bn,
                "opex_bn": opex_bn,
                "ebitda_bn": ebitda_bn,
                "sinking_fund_contrib_bn": sinking_contrib_bn,
                "lifecycle_capex_draw_bn": lifecycle_capex_draw_bn,
                "sinking_fund_reserve_bn": sinking_real_bal_bn,
                "sinking_fund_nominal_balance_bn": sinking_nom_bal_bn,
                "noi_after_sinking_bn": noi_after_sinking_bn,
                "pwlb_interest_bn": pwlb_interest_bn,
                "consolidated_gilt_interest_bn": consolidated_gilt_interest_bn,
                "nlf_40bps_margin_bn": nlf_40bps_margin_yr_bn,
                "pim_p51c_depreciation_bn": pim_p51c_bn,
                "p51c_pscbd_wedge_bn": p51c_pscbd_wedge_bn,
                "pwlb_principal_amort_bn": pwlb_principal_bn,
                "closing_pwlb_debt_bn": closing_pwlb_debt_bn,
                "pbsa_pscbd_bn": s11001_pscbd_bn,
                "pbsa_psni_bn": s11001_psni_bn,
                "pbsa_psnb_bn": s11001_psnb_bn,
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
        "spec_mode": "split_spec_s11001_v040",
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
        "s11001_summary": s11001_summary,
        "sinking_fund_60yr_df": sinking_60yr_df,
    }


def _simulate_single_pbsa_pathway(
    cfg: DeltaConfigBundle,
    spec_mode: PBSASpecMode,
) -> Dict[str, Any]:
    """Run the 50-year vintage declining-debt & sinking-fund schedule for one non-CPO pathway."""
    if spec_mode == "split_spec_s11001_v040":
        return _simulate_split_spec_s11001(cfg)

    levers = cfg.scenarios["pbsa_levers"]
    band_a_beds = int(levers["band_a_newbuild_beds"])
    band_b_beds = int(levers["band_b_retrofit_beds"])
    total_beds = band_a_beds + band_b_beds

    pathway_label, land_per_bed, build_per_bed, viability_note = _resolve_pathway_costs(levers, spec_mode)
    blended_capex_per_bed = land_per_bed + build_per_bed
    total_capex_bn = total_beds * blended_capex_per_bed / 1e9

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
    rollout_yrs = int(levers["rollout_years"])

    builds = _annual_build_profile(total_beds, rollout_yrs)
    builds_50 = builds + [0] * max(0, 50 - len(builds))

    opening_debt_bn = 0.0
    cum_beds = 0
    cum_sinking_balance_bn = 0.0
    cum_psnb_bn = 0.0
    rows: List[Dict[str, Any]] = []

    for yr in range(1, 51):
        new_beds = builds_50[yr - 1]
        gross_capex_bn = (new_beds * blended_capex_per_bed) / 1e9

        operational_beds = cum_beds + 0.5 * new_beds
        cum_beds += new_beds

        gross_rent_and_summer_bn = (operational_beds * blended_rev_per_bed) / 1e9
        opex_bn = (operational_beds * opex_per_bed) / 1e9
        sinking_contrib_bn = (operational_beds * sinking_per_bed) / 1e9
        lifecycle_capex_draw_bn = sinking_contrib_bn * (0.55 if yr >= 15 else 0.10)
        cum_sinking_balance_bn += sinking_contrib_bn - lifecycle_capex_draw_bn

        noi_after_sinking_bn = gross_rent_and_summer_bn - opex_bn - sinking_contrib_bn

        year_pwlb_interest_bn = opening_debt_bn * pwlb_r
        closing_pwlb_debt_bn = max(
            0.0, opening_debt_bn + year_pwlb_interest_bn + gross_capex_bn - noi_after_sinking_bn
        )
        year_pwlb_principal_bn = max(0.0, opening_debt_bn + gross_capex_bn - closing_pwlb_debt_bn)
        opening_debt_bn = closing_pwlb_debt_bn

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
                "ebitda_bn": gross_rent_and_summer_bn - opex_bn,
                "sinking_fund_contrib_bn": sinking_contrib_bn,
                "lifecycle_capex_draw_bn": lifecycle_capex_draw_bn,
                "sinking_fund_reserve_bn": cum_sinking_balance_bn,
                "noi_after_sinking_bn": noi_after_sinking_bn,
                "pwlb_interest_bn": year_pwlb_interest_bn,
                "consolidated_gilt_interest_bn": year_pwlb_interest_bn,
                "nlf_40bps_margin_bn": 0.0,
                "pim_p51c_depreciation_bn": sinking_contrib_bn,
                "p51c_pscbd_wedge_bn": 0.0,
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
        "s11001_summary": compute_s11001_consolidation_summary(),
        "sinking_fund_60yr_df": _simulate_sinking_fund_60yr(
            np.array(TIER1A_ACTIVE_TRANSFER_RAMP_Y1_Y9, dtype=np.float64) * 1_000.0
            + np.array(TIER1B_T3_TURNKEY_ACQ_RAMP_Y1_Y9, dtype=np.float64) * 1_000.0
            + np.array(TIER2_NEW_BUILD_RAMP_Y1_Y9, dtype=np.float64) * 1_000.0
        ),
    }


def run_pbsa_capital_engine(
    cfg: DeltaConfigBundle,
    spec_override: Optional[PBSASpecMode] = None,
) -> PBSACapitalResult:
    """Execute the 50-year PBSA capital engine plus Table 4A non-CPO pathway sensitivity."""
    active_spec: PBSASpecMode = (
        spec_override if spec_override is not None else cfg.scenarios["simulation_controls"]["active_pbsa_spec"]
    )

    all_modes: Tuple[PBSASpecMode, ...] = (
        "split_spec_s11001_v040",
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
        s11001_summary=active_out["s11001_summary"],
        split_spec_tiers=SPLIT_SPEC_TIERS_DETAIL,
        ffe_schedule=INITIAL_TURNKEY_FFE_SCHEDULE,
        opex_schedule=BOTTOM_UP_OPEX_SCHEDULE,
        opex_fte_breakdown=OPEX_FTE_STAFFING_BREAKDOWN,
        sinking_fund_spec=SINKING_FUND_LIFECYCLE_SPEC,
        summer_revenue_schedule=SUMMER_REVENUE_SCHEDULE,
        catering_hub_memo=MODEL_C2_CATERING_HUB_MEMO,
        sinking_fund_60yr_df=active_out["sinking_fund_60yr_df"],
    )
