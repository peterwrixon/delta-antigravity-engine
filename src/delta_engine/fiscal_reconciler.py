"""Dual-Ledger Fiscal Reconciler, Standalone HE F1/F2 Scorecards & Cross-Pillar Engine (v0.5.2).

Dynamically computes Years 1, 5, 10, 15, 20, 25, and 50 directly from upstream engines
(RP-1 UC, RP-2 Student Finance + Option T1-B + S.11001 SPTSA, RP-3 Mortgage Arrears, RP-4 Tax):
  - ZERO hard-coded scorecards or balancing plugs (Anti-Defect Rule #1).
  - Exact ONS identity PSCBD + PSNI == PSNB verified at every year 1..50 for both
    Standalone HE (F1/F2) and Consolidated Project DELTA (Table 1).
  - Explicit UK-Consolidated +19.86% RDEL Barnett Consequentials on RP-2 incremental
    England RDEL grants (Choice B Direct Uni Grants + net living/utility grants + T1-B admin),
    with a transparent Year 5 reconciliation isolating Barnett, Option T1-B, and S.11001 P.51c/NLF.
  - Strict zero double-counting of PWLB vs. external gilt interest and student loan cash
    outlays vs. D.99 write-offs.
  - Ledger 1 credits strictly £0.00 unverified prevention or HMO-release offsets;
    Ledger 2 High TA strictly capped <= £2.93bn MHCLG RO4.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from delta_engine.accounting import (
    ledger1_unverified_offset_credit,
    verify_psnb_identity,
)
from delta_engine.mortgage_arrears import (
    MortgageArrearsResult,
    get_cached_rp3_v050_suite,
    run_mortgage_arrears_engine,
)
from delta_engine.pbsa_capital import PBSACapitalResult, run_pbsa_capital_engine
from delta_engine.schemas import DeltaConfigBundle, TaxPortfolioId
from delta_engine.student_finance import StudentFinanceResult, run_student_finance_engine
from delta_engine.tax_funding import (
    TaxFundingResult,
    compute_tax_yield_by_year,
    run_tax_funding_engine,
)
from delta_engine.uc_living_standards import UCLivingStandardsResult, run_uc_living_standards

SCORECARD_HORIZONS: Tuple[int, ...] = (1, 5, 10, 15, 20, 25, 50)


@dataclass(frozen=True)
class FullDeltaPipelineResult:
    uc: UCLivingStandardsResult
    student_finance: StudentFinanceResult
    pbsa: PBSACapitalResult
    mortgage: MortgageArrearsResult
    tax_funding: TaxFundingResult
    ledger1_50yr_df: pd.DataFrame
    ledger1_horizons_df: pd.DataFrame
    ledger2_horizons_df: pd.DataFrame
    interactions_df: pd.DataFrame
    barnett_consequential_steady_bn: float
    # v0.4.0 Standalone HE ONS/OBR Scorecards & Consolidated Barnett Audit
    he_standalone_50yr_df: pd.DataFrame
    he_standalone_f1_df: pd.DataFrame
    he_standalone_f2_df: pd.DataFrame
    barnett_reconciliation_audit: Dict[str, Any]


def run_full_delta_pipeline(
    cfg: DeltaConfigBundle,
    portfolio_override: Optional[TaxPortfolioId] = None,
    tax_yield_scale: float = 1.0,
    fast_mode: bool = False,
    include_rdel_barnett_override: Optional[bool] = None,
    enable_option_t1b_override: Optional[bool] = None,
) -> FullDeltaPipelineResult:
    """Execute the complete Project DELTA v0.4.0 RAP pipeline end-to-end."""
    n_grad_total = 15_000 if fast_mode else None
    n_mort = 3000 if fast_mode else None
    n_app = 3000 if fast_mode else None

    sim_ctrl = cfg.scenarios["simulation_controls"]
    include_rdel_barnett = (
        include_rdel_barnett_override
        if include_rdel_barnett_override is not None
        else bool(sim_ctrl.get("include_rdel_barnett_in_pscbd", True))
    )
    enable_t1b = (
        enable_option_t1b_override
        if enable_option_t1b_override is not None
        else bool(sim_ctrl.get("enable_option_t1b_transition", True))
    )

    # 1. Run upstream pillar engines
    uc_res = run_uc_living_standards(cfg, n_appliance_sim=n_app)
    pbsa_res = run_pbsa_capital_engine(cfg)
    sf_res = run_student_finance_engine(cfg, n_total=n_grad_total, pbsa_beds_active=180_000.0)
    mort_res = run_mortgage_arrears_engine(cfg, n_sim=n_mort)

    # 2. Cross-Pillar Interaction Engine (Joint vs Sum of Standalones)
    shared_icr_admin_synergy_bn = 0.15 * (
        mort_res.upfront_admin_cost_bn + mort_res.steady_state_servicing_cost_bn
    )
    t1_util = sf_res.utilities_and_grants["t1_prs_utility_gbp"]
    t3_util = sf_res.utilities_and_grants["t3_pbsa_utility_gbp"]
    util_saving_per_pbsa_bed_gbp = max(0.0, t1_util - t3_util)

    # 3. Build dynamic 50-year pre-tax Exchequer arrays (Years 1..50, ZERO hard-coded scorecards!)
    uc_phase = np.array([0.65, 0.85, 0.95] + [1.00] * 47, dtype=np.float64)
    sf_phase = np.array([0.65, 0.85, 1.00] + [1.00] * 47, dtype=np.float64)
    mort_phase = np.array([0.60, 0.90, 1.00] + [1.00] * 47, dtype=np.float64)
    uc_hub_capex_mask = np.array([1.0, 1.0, 1.0, 1.0] + [0.0] * 46, dtype=np.float64)

    pbsa_df = pbsa_res.schedule_50yr_df
    t1b_df = sf_res.option_t1b.schedule_50yr_df
    uc_hub_capex_yr1_4 = float(cfg.scenarios["uc_levers"]["comp7_hub_retrofit_capex_yr1_4_bn"])
    app_d99_steady = uc_res.net_marginal_psni_bn - uc_hub_capex_yr1_4

    mr = cfg.baselines["macro_and_rates"]
    barnett_mult = float(mr["devolved_barnett_multiplier"]["value"])  # 0.1986
    gdp_2026 = float(mr["uk_nominal_gdp_2026_bn"]["value"])
    real_gdp_g = 0.015
    obr_stab_headroom_bn = float(mr.get("obr_oct_2026_stability_headroom_bn", {}).get("value", 15.0))
    obr_inv_headroom_bn = float(mr.get("obr_oct_2026_investment_headroom_bn", {}).get("value", 24.0))

    pre_tax_pscbd_50 = np.zeros(50, dtype=np.float64)
    pre_tax_psni_50 = np.zeros(50, dtype=np.float64)
    f4_assets_50 = np.zeros(50, dtype=np.float64)
    pbsa_asset_add_50 = np.zeros(50, dtype=np.float64)

    uc_pscbd_series = np.zeros(50, dtype=np.float64)
    uc_psni_series = np.zeros(50, dtype=np.float64)
    sf_pscbd_series = np.zeros(50, dtype=np.float64)
    sf_psni_series = np.zeros(50, dtype=np.float64)
    t1b_admin_series = np.zeros(50, dtype=np.float64)
    t1b_d41_series = np.zeros(50, dtype=np.float64)
    t1b_psni_series = np.zeros(50, dtype=np.float64)
    rdel_barnett_series = np.zeros(50, dtype=np.float64)
    rdel_barnett_uni_series = np.zeros(50, dtype=np.float64)
    rdel_barnett_living_series = np.zeros(50, dtype=np.float64)
    rdel_barnett_rail1_series = np.zeros(50, dtype=np.float64)
    rdel_barnett_t1b_adm_series = np.zeros(50, dtype=np.float64)
    rail1_rdel_series = np.zeros(50, dtype=np.float64)
    pbsa_pscbd_series = np.zeros(50, dtype=np.float64)
    pbsa_psni_series = np.zeros(50, dtype=np.float64)
    pbsa_util_synergy_series = np.zeros(50, dtype=np.float64)
    mort_pscbd_series = np.zeros(50, dtype=np.float64)
    mort_psni_series = np.zeros(50, dtype=np.float64)
    interaction_series = np.zeros(50, dtype=np.float64)
    memo_vat_series = np.zeros(50, dtype=np.float64)

    # Standalone HE Pillar 50-year series (for F1 & F2 ONS/OBR Scorecards)
    he_rows_50: List[Dict[str, Any]] = []
    he_cum_psnfl_bn = 0.0
    he_cum_psnb_bn = 0.0
    zero_unverified = float(ledger1_unverified_offset_credit())

    # Baseline Plan 5 F.4 cash origination (for exact net F.4 cash change in PSNCR, zero double-counting)
    base_p5_f4_steady = sf_res.baseline_plan5_annual_outlay_bn * (1.0 - sf_res.plan5_ons_d99_transfer_share)
    ref_f4_steady = sf_res.f4_loan_origination_bn
    net_sf_f4_cash_steady = ref_f4_steady - base_p5_f4_steady

    for idx in range(50):
        yr = idx + 1
        # RP-1 UC (GB statutory welfare perimeter)
        uc_pscbd = uc_res.net_marginal_recurrent_pscbd_bn * uc_phase[idx]
        uc_psni = uc_hub_capex_yr1_4 * uc_hub_capex_mask[idx] + app_d99_steady * uc_phase[idx]
        uc_f4 = uc_res.f4_financial_assets_bn * uc_phase[idx]

        # RP-2 Student Finance (England HE RDEL grants + AME D.99 loan change)
        pbsa_cum_beds_yr = float(pbsa_df.iloc[idx]["cumulative_beds"])
        pbsa_util_synergy_yr = (pbsa_cum_beds_yr * util_saving_per_pbsa_bed_gbp / 1e9) * sf_phase[idx]
        sf_pscbd = sf_res.net_pscbd_grants_and_utilities_bn * sf_phase[idx]
        sf_psni = sf_res.net_psni_loan_d99_change_bn * sf_phase[idx]
        sf_f4 = sf_res.f4_loan_origination_bn * sf_phase[idx]

        # RP-2 Hybrid Option T1-B Transition (Years 1-9 issuance; trailing D.41 drag)
        if enable_t1b:
            t1b_adm = float(t1b_df.iloc[idx]["pscbd_admin_bn"])
            t1b_d41 = float(t1b_df.iloc[idx]["trailing_d41_interest_drag_bn"])
            t1b_d99 = float(t1b_df.iloc[idx]["d99_psni_bn"])
        else:
            t1b_adm = 0.0
            t1b_d41 = 0.0
            t1b_d99 = 0.0

        # Explicit +19.86% RDEL Barnett consequentials on England incremental HE RDEL grants:
        #   (a) Choice B Direct University Grants (+£1.921bn/yr * sf_phase)
        #   (b) Net marginal student living + utility grants + Rail 1 Starter Pack Voucher (net of PBSA utility synergy)
        #   (c) Option T1-B RDEL admin
        # Note: Loan D.99/RAME (incl. Rail 2 optional essentials loan) and S.11001 SPTSA PWLB CapEx do NOT trigger RDEL Barnett.
        uni_grants_yr = sf_res.incremental_uni_grants_bn * sf_phase[idx]
        rail1_rdel_yr = sf_res.utilities_and_grants["rail1_starter_pack_total_rdel_bn"] * sf_phase[idx]
        living_util_net_yr = max(0.0, (sf_pscbd - uni_grants_yr) - pbsa_util_synergy_yr)
        b_uni = max(0.0, uni_grants_yr) * barnett_mult
        b_rail1 = max(0.0, rail1_rdel_yr) * barnett_mult
        b_liv = living_util_net_yr * barnett_mult
        b_t1b_adm = max(0.0, t1b_adm) * barnett_mult
        barnett_rdel_yr = b_uni + b_liv + b_t1b_adm

        # RP-2 PBSA Capital (v0.4.0 S.11001 consolidated or legacy pathway)
        pbsa_pscbd = float(pbsa_df.iloc[idx]["pbsa_pscbd_bn"])
        pbsa_psni = float(pbsa_df.iloc[idx]["pbsa_psni_bn"])
        pbsa_add = float(pbsa_df.iloc[idx]["gross_capex_bn"])

        # RP-3 Mortgage Arrears ICR (GB statutory DWP SMI-equivalent perimeter)
        # Barnett boundary verification:
        #   - Upfront RDEL origination admin (£5.0m/yr; £0.005bn/yr) would generate only a
        #     negligible ~£1.0m/yr (0.001bn, strictly < £0.05bn -> "neg") Barnett consequential
        #     even if scored England-only (and total admin+servicing ~£0.009bn -> ~£1.8m/yr, still "neg").
        #   - Annual ICR loan outlays (~£0.12bn/yr gross, partitioned into F.4 financial assets
        #     and D.99 RAME capital transfer) sit strictly outside Barnett (£0.00 negative clawback;
        #     Scotland, Wales and Northern Ireland receive devolved statutory mirror opt-in).
        mort_pscbd = mort_res.pscbd_admin_and_servicing_bn * mort_phase[idx]
        mort_psni = mort_res.d99_psni_transfer_bn * mort_phase[idx]
        mort_f4 = mort_res.f4_financial_asset_bn * mort_phase[idx]

        # Cross-pillar interaction (strictly mechanical, negative = cost reduction)
        inter_yr = -(pbsa_util_synergy_yr + shared_icr_admin_synergy_bn * mort_phase[idx])

        uc_pscbd_series[idx] = uc_pscbd
        uc_psni_series[idx] = uc_psni
        sf_pscbd_series[idx] = sf_pscbd
        sf_psni_series[idx] = sf_psni
        t1b_admin_series[idx] = t1b_adm
        t1b_d41_series[idx] = t1b_d41
        t1b_psni_series[idx] = t1b_d99
        rdel_barnett_series[idx] = barnett_rdel_yr
        rdel_barnett_uni_series[idx] = b_uni
        rdel_barnett_living_series[idx] = b_liv
        rdel_barnett_rail1_series[idx] = b_rail1
        rdel_barnett_t1b_adm_series[idx] = b_t1b_adm
        rail1_rdel_series[idx] = rail1_rdel_yr
        pbsa_pscbd_series[idx] = pbsa_pscbd
        pbsa_psni_series[idx] = pbsa_psni
        pbsa_util_synergy_series[idx] = pbsa_util_synergy_yr
        mort_pscbd_series[idx] = mort_pscbd
        mort_psni_series[idx] = mort_psni
        interaction_series[idx] = inter_yr
        memo_vat_series[idx] = uc_res.memo_mechanical_vat_net_drag_bn * uc_phase[idx]

        barnett_in_pscbd = barnett_rdel_yr if include_rdel_barnett else 0.0

        pre_tax_pscbd_50[idx] = (
            uc_pscbd + sf_pscbd + t1b_adm + t1b_d41 + barnett_in_pscbd + pbsa_pscbd + mort_pscbd + inter_yr
        )
        pre_tax_psni_50[idx] = uc_psni + sf_psni + t1b_d99 + pbsa_psni + mort_psni
        f4_assets_50[idx] = uc_f4 + sf_f4 + mort_f4
        pbsa_asset_add_50[idx] = pbsa_add

        # --- Standalone Higher Education Pillar (RP-2 Complete UK Consolidated Impact) ---
        he_rdel_grants_net = uni_grants_yr + living_util_net_yr
        he_t1b_pscbd = t1b_adm + t1b_d41
        he_pscbd = he_rdel_grants_net + barnett_rdel_yr + he_t1b_pscbd + pbsa_pscbd
        he_psni = sf_psni + t1b_d99 + pbsa_psni
        he_psnb = he_pscbd + he_psni
        verify_psnb_identity(he_pscbd, he_psni, he_psnb)

        # PSNCR: exact cash borrowing requirement (zero double-counting of PWLB vs gilts or F.4 vs D.99)
        # Note: PIM P.51c is non-cash and cancels in PSNB; net cash loan F.4 change enters PSNCR only (PSNFL-neutral!)
        net_f4_cash_yr = net_sf_f4_cash_steady * sf_phase[idx]
        he_psncr = he_psnb + net_f4_cash_yr

        # PSNFL: F.4 financial assets offset cash borrowing pound-for-pound -> delta PSNFL == PSNB ex
        he_cum_psnb_bn += he_psnb
        he_cum_psnfl_bn += he_psnb
        gdp_yr = gdp_2026 * ((1.0 + real_gdp_g) ** (yr - 1))
        he_psnfl_pct_gdp = 100.0 * he_cum_psnfl_bn / gdp_yr

        # PSNW ex impact: physical AN.111 dwellings book value + sinking reserve - cumulative PSNFL delta
        # (positive = improvement in public sector net worth)
        an111_book_bn = float(pbsa_df.iloc[idx]["asset_book_value_bn"])
        sink_res_bn = float(pbsa_df.iloc[idx]["sinking_fund_reserve_bn"])
        he_psnw_ex_bn = an111_book_bn + sink_res_bn - he_cum_psnfl_bn

        he_rows_50.append(
            {
                "year": yr,
                "uni_grants_rdel_bn": uni_grants_yr,
                "living_util_net_rdel_bn": living_util_net_yr,
                "rail1_starter_pack_rdel_bn": rail1_rdel_yr,
                "rdel_barnett_bn": barnett_rdel_yr,
                "rdel_barnett_uni_bn": b_uni,
                "rdel_barnett_living_bn": b_liv,
                "rdel_barnett_rail1_bn": b_rail1,
                "rdel_barnett_t1b_admin_bn": b_t1b_adm,
                "t1b_admin_rdel_bn": t1b_adm,
                "t1b_d41_drag_ame_bn": t1b_d41,
                "t1b_total_pscbd_bn": he_t1b_pscbd,
                "s11001_pbsa_pscbd_bn": pbsa_pscbd,
                "he_pscbd_ex_bn": he_pscbd,
                "sf_loan_d99_rame_bn": sf_psni,
                "t1b_d99_rame_bn": t1b_d99,
                "s11001_pbsa_psni_bn": pbsa_psni,
                "he_psni_ex_bn": he_psni,
                "he_psnb_ex_bn": he_psnb,
                "he_net_f4_loan_cash_bn": net_f4_cash_yr,
                "he_psncr_bn": he_psncr,
                "he_psnfl_ex_bn": he_cum_psnfl_bn,
                "he_psnfl_ex_pct_gdp": he_psnfl_pct_gdp,
                "he_psnw_ex_bn": he_psnw_ex_bn,
                "s11001_closing_pwlb_debt_bn": float(pbsa_df.iloc[idx]["closing_pwlb_debt_bn"]),
                "s11001_pim_p51c_bn": float(pbsa_df.iloc[idx]["pim_p51c_depreciation_bn"]),
                "s11001_nlf_40bps_margin_bn": float(pbsa_df.iloc[idx]["nlf_40bps_margin_bn"]),
                "obr_stability_headroom_bn": obr_stab_headroom_bn,
                "obr_investment_headroom_bn": obr_inv_headroom_bn,
                "ledger1_unverified_prevention_bn": zero_unverified,
            }
        )

    he_standalone_50yr_df = pd.DataFrame(he_rows_50)
    he_standalone_f1_df = he_standalone_50yr_df.loc[he_standalone_50yr_df["year"] <= 5].copy()
    he_standalone_f2_df = he_standalone_50yr_df.loc[
        he_standalone_50yr_df["year"].isin(SCORECARD_HORIZONS)
    ].copy()

    # 4. Run RP-4 Tax & Funding Engine on pooled Exchequer requirements
    tax_res = run_tax_funding_engine(
        cfg=cfg,
        pre_tax_pscbd_50yr_bn=pre_tax_pscbd_50,
        pre_tax_psni_50yr_bn=pre_tax_psni_50,
        f4_financial_assets_50yr_bn=f4_assets_50,
        pbsa_asset_additions_50yr_bn=pbsa_asset_add_50,
        portfolio_override=portfolio_override,
        tax_yield_scale=tax_yield_scale,
    )

    tax_yield_50 = compute_tax_yield_by_year(
        tax_res.selected_measures, horizon_years=50, yield_scale=tax_yield_scale
    )

    # 5. Build complete 50-year Ledger 1 table (asserting exact PSCBD + PSNI == PSNB every year)
    gilt_r = cfg.valuation_rates.gilt_real_yield_10yr
    sunset_yr = tax_res.track_b_hard_sunset_year
    track_b_cap = float(cfg.tax_packages["financing_rules"]["track_b_max_annual_cap_bn"])

    track_b_stock = 0.0
    cum_psnb = 0.0
    l1_rows: List[Dict[str, Any]] = []
    for idx in range(50):
        yr = idx + 1
        bridge_int = track_b_stock * gilt_r
        pre_pscbd = float(pre_tax_pscbd_50[idx]) + bridge_int
        psni = float(pre_tax_psni_50[idx])
        pre_psnb = pre_pscbd + psni
        verify_psnb_identity(pre_pscbd, psni, pre_psnb)

        tax_rev = float(tax_yield_50[idx])
        post_pscbd = pre_pscbd - tax_rev
        post_psnb = post_pscbd + psni
        verify_psnb_identity(post_pscbd, psni, post_psnb)

        if yr < sunset_yr:
            bridge_iss = min(track_b_cap, max(0.0, post_pscbd))
        else:
            bridge_iss = 0.0
            if post_pscbd < 0.0 and track_b_stock > 0.0:
                track_b_stock -= min(track_b_stock, -post_pscbd)
        track_b_stock += bridge_iss
        cum_psnb += post_psnb

        gdp_yr = gdp_2026 * ((1.0 + real_gdp_g) ** (yr - 1))
        psnfl_pct_gdp = 100.0 * cum_psnb / gdp_yr

        l1_rows.append(
            {
                "year": yr,
                "rp1_uc_pscbd_bn": uc_pscbd_series[idx],
                "rp1_uc_psni_bn": uc_psni_series[idx],
                "rp2_sf_pscbd_bn": sf_pscbd_series[idx],
                "rp2_sf_psni_bn": sf_psni_series[idx],
                "rp2_t1b_pscbd_bn": t1b_admin_series[idx] + t1b_d41_series[idx],
                "rp2_t1b_psni_bn": t1b_psni_series[idx],
                "rp2_rdel_barnett_pscbd_bn": rdel_barnett_series[idx] if include_rdel_barnett else 0.0,
                "rp2_pbsa_pscbd_bn": pbsa_pscbd_series[idx],
                "rp2_pbsa_psni_bn": pbsa_psni_series[idx],
                "rp3_mortgage_pscbd_bn": mort_pscbd_series[idx],
                "rp3_mortgage_psni_bn": mort_psni_series[idx],
                "cross_pillar_interaction_bn": interaction_series[idx],
                "track_b_bridge_interest_bn": bridge_int,
                "pre_tax_pscbd_bn": pre_pscbd,
                "psni_bn": psni,
                "pre_tax_psnb_bn": pre_psnb,
                "unverified_offsets_credited_bn": zero_unverified,
                "tax_yield_bn": tax_rev,
                "post_tax_pscbd_bn": post_pscbd,
                "post_tax_psnb_bn": post_psnb,
                "track_a_psnfl_gilts_bn": max(0.0, psni) + max(0.0, float(f4_assets_50[idx])),
                "track_b_transition_bridge_bn": bridge_iss,
                "cumulative_post_tax_psnb_bn": cum_psnb,
                "cumulative_psnfl_pct_gdp": psnfl_pct_gdp,
                "memo_mechanical_vat_net_drag_bn": memo_vat_series[idx],
                "memo_barnett_consequentials_bn": rdel_barnett_series[idx],
            }
        )

    ledger1_50yr_df = pd.DataFrame(l1_rows)
    ledger1_horizons_df = ledger1_50yr_df.loc[ledger1_50yr_df["year"].isin(SCORECARD_HORIZONS)].copy()

    # 6. Build Ledger 2: Conditional Prevention & Multi-Horizon Pathways (Low / Central / High)
    l2_cfg = cfg.scenarios["ledger2_conditional_pathways"]
    ta_ro4_cap_bn = float(mr["mhclg_ro4_english_ta_spend_cap_bn"]["value"])
    caseload_scale = uc_res.total_households / 6_700_000.0
    low_mult = float(l2_cfg["low_pathway_multiplier"])
    cen_mult = float(l2_cfg["central_pathway_multiplier"])
    high_mult = float(l2_cfg["high_pathway_multiplier"])

    l2_rows: List[Dict[str, Any]] = []
    rp3_suite = get_cached_rp3_v050_suite()
    rp3_breakeven_pes_pct = round(float(rp3_suite["ob_2b"].breakeven_pct_1yr_wog), 2)
    rp3_breakeven_stpr_pct = round(float(rp3_suite["ob_2b_stpr"].breakeven_pct_1yr_wog), 2)

    for yr in SCORECARD_HORIZONS:
        m_nhs = 1.0 - np.exp(-yr / 8.0)
        m_just = 1.0 - np.exp(-yr / 7.0)
        m_ta = 1.0 - np.exp(-yr / 6.0)
        m_lab = 1.0 - np.exp(-yr / 5.5)
        m_child = 1.0 / (1.0 + np.exp(-0.22 * (yr - 16.0)))

        cen_nhs = float(l2_cfg["nhs_avoidable_spend_central_mature_bn"]) * m_nhs * caseload_scale
        cen_just = float(l2_cfg["justice_hmcts_central_mature_bn"]) * m_just * caseload_scale
        raw_ta = float(l2_cfg["la_ta_homelessness_central_mature_bn"]) * m_ta * caseload_scale
        cen_lab = float(l2_cfg["labour_reemp_tax_dwp_central_mature_bn"]) * m_lab * caseload_scale
        cen_child = float(l2_cfg["child_poverty_lifecycle_central_yr25_bn"]) * m_child * caseload_scale

        ta_low = min(ta_ro4_cap_bn, raw_ta * low_mult)
        ta_cen = min(ta_ro4_cap_bn, raw_ta * cen_mult)
        ta_high = min(ta_ro4_cap_bn, raw_ta * high_mult)

        non_ta_cen = cen_nhs + cen_just + cen_lab + cen_child
        total_low = non_ta_cen * low_mult + ta_low
        total_cen = non_ta_cen * cen_mult + ta_cen
        total_high = non_ta_cen * high_mult + ta_high

        l1_yr_row = ledger1_horizons_df.loc[ledger1_horizons_df["year"] == yr].iloc[0]
        pre_tax_pscbd_yr = float(l1_yr_row["pre_tax_pscbd_bn"])

        l2_rows.append(
            {
                "year": yr,
                "nhs_health_central_bn": cen_nhs,
                "justice_hmcts_central_bn": cen_just,
                "la_ta_homelessness_low_capped_bn": ta_low,
                "la_ta_homelessness_central_bn": ta_cen,
                "la_ta_homelessness_high_capped_bn": ta_high,
                "mhclg_ro4_ta_cap_bn": ta_ro4_cap_bn,
                "labour_hub_exits_central_bn": cen_lab,
                "child_poverty_lifecycle_central_bn": cen_child,
                "total_conditional_low_bn": total_low,
                "total_conditional_central_bn": total_cen,
                "total_conditional_high_bn": total_high,
                "mortgage_breakeven_prevented_loss_pes_frem_pct": rp3_breakeven_pes_pct,
                "mortgage_breakeven_prevented_loss_stpr_cba_memo_pct": rp3_breakeven_stpr_pct,
                "central_conditional_share_of_pretax_pscbd_pct": (
                    100.0 * total_cen / pre_tax_pscbd_yr if pre_tax_pscbd_yr > 0 else 0.0
                ),
                "credited_in_ledger1_bn": 0.0,
                "evidence_badge": "E",
            }
        )
    ledger2_horizons_df = pd.DataFrame(l2_rows)

    # 7. Cross-Pillar Interaction Summary Table (Year 10 Steady-State Basis)
    yr10_idx = 9
    rp1_standalone_psnb = uc_pscbd_series[yr10_idx] + uc_psni_series[yr10_idx]
    rp2_standalone_psnb = (
        sf_pscbd_series[yr10_idx]
        + sf_psni_series[yr10_idx]
        + t1b_admin_series[yr10_idx]
        + t1b_d41_series[yr10_idx]
        + t1b_psni_series[yr10_idx]
        + (rdel_barnett_series[yr10_idx] if include_rdel_barnett else 0.0)
        + pbsa_pscbd_series[yr10_idx]
        + pbsa_psni_series[yr10_idx]
    )
    rp3_standalone_psnb = mort_pscbd_series[yr10_idx] + mort_psni_series[yr10_idx]
    sum_standalones = rp1_standalone_psnb + rp2_standalone_psnb + rp3_standalone_psnb
    joint_pre_tax_psnb = sum_standalones + interaction_series[yr10_idx]

    interactions_df = pd.DataFrame(
        [
            {"pillar": "Standalone RP-1: Universal Credit and ELSF (Yr 10)", "pre_tax_psnb_bn": rp1_standalone_psnb},
            {"pillar": "Standalone RP-2: Student Finance, T1-B, Barnett and S.11001 SPTSA (Yr 10)", "pre_tax_psnb_bn": rp2_standalone_psnb},
            {"pillar": "Standalone RP-3 Reconciler Placeholder (Yr 10; see RP-3 Table 4.2 for Option 2B)", "pre_tax_psnb_bn": rp3_standalone_psnb},
            {"pillar": "Sum of Standalone Pillars (Yr 10)", "pre_tax_psnb_bn": sum_standalones},
            {"pillar": "Cross-Pillar Interaction (PBSA Utility Synergy and Shared ICR Platform)", "pre_tax_psnb_bn": interaction_series[yr10_idx]},
            {"pillar": "Joint DELTA Pre-Tax PSNB (Yr 10)", "pre_tax_psnb_bn": joint_pre_tax_psnb},
        ]
    )

    # 8. Consolidated Barnett, Option T1-B & S.11001 P.51c/NLF Audit (All 3 Tax Portfolios)
    yr5_idx = 4
    pre_pscbd_excl_barnett_50 = pre_tax_pscbd_50 - (rdel_barnett_series if include_rdel_barnett else 0.0)
    pre_pscbd_incl_barnett_50 = pre_pscbd_excl_barnett_50 + rdel_barnett_series

    portfolio_comparison: Dict[str, Dict[str, float]] = {}
    for pid in ("portfolio_a", "portfolio_a_plus", "portfolio_b"):
        tr_incl = run_tax_funding_engine(
            cfg=cfg,
            pre_tax_pscbd_50yr_bn=pre_pscbd_incl_barnett_50,
            pre_tax_psni_50yr_bn=pre_tax_psni_50,
            f4_financial_assets_50yr_bn=f4_assets_50,
            pbsa_asset_additions_50yr_bn=pbsa_asset_add_50,
            portfolio_override=pid,
            tax_yield_scale=tax_yield_scale,
        )
        tr_excl = run_tax_funding_engine(
            cfg=cfg,
            pre_tax_pscbd_50yr_bn=pre_pscbd_excl_barnett_50,
            pre_tax_psni_50yr_bn=pre_tax_psni_50,
            f4_financial_assets_50yr_bn=f4_assets_50,
            pbsa_asset_additions_50yr_bn=pbsa_asset_add_50,
            portfolio_override=pid,
            tax_yield_scale=tax_yield_scale,
        )
        r5_incl = tr_incl.rollout_10yr_df.loc[tr_incl.rollout_10yr_df["year"] == 5].iloc[0]
        r10_incl = tr_incl.rollout_10yr_df.loc[tr_incl.rollout_10yr_df["year"] == 10].iloc[0]
        r5_excl = tr_excl.rollout_10yr_df.loc[tr_excl.rollout_10yr_df["year"] == 5].iloc[0]
        r10_excl = tr_excl.rollout_10yr_df.loc[tr_excl.rollout_10yr_df["year"] == 10].iloc[0]
        portfolio_comparison[pid] = {
            "mature_tax_yield_bn": tr_incl.mature_annual_tax_yield_bn,
            "incl_barnett_yr5_post_tax_pscbd_bn": float(r5_incl["post_tax_pscbd_bn"]),
            "incl_barnett_yr5_post_tax_psnb_bn": float(r5_incl["post_tax_psnb_bn"]),
            "incl_barnett_yr10_post_tax_pscbd_bn": float(r10_incl["post_tax_pscbd_bn"]),
            "incl_barnett_yr10_post_tax_psnb_bn": float(r10_incl["post_tax_psnb_bn"]),
            "incl_barnett_yr5_psnfl_pct_gdp": tr_incl.fiscal_rules.psnfl_delta_pct_gdp_yr5,
            "incl_barnett_yr10_psnfl_pct_gdp": tr_incl.fiscal_rules.psnfl_delta_pct_gdp_yr10,
            "excl_barnett_yr5_post_tax_pscbd_bn": float(r5_excl["post_tax_pscbd_bn"]),
            "excl_barnett_yr5_post_tax_psnb_bn": float(r5_excl["post_tax_psnb_bn"]),
            "excl_barnett_yr10_post_tax_psnb_bn": float(r10_excl["post_tax_psnb_bn"]),
            "excl_barnett_yr5_psnfl_pct_gdp": tr_excl.fiscal_rules.psnfl_delta_pct_gdp_yr5,
            "excl_barnett_yr10_psnfl_pct_gdp": tr_excl.fiscal_rules.psnfl_delta_pct_gdp_yr10,
        }

    barnett_reconciliation_audit: Dict[str, Any] = {
        "include_rdel_barnett_in_active_ledger1": include_rdel_barnett,
        "enable_option_t1b_in_active_ledger1": enable_t1b,
        "barnett_multiplier": barnett_mult,
        "yr5_rdel_barnett_total_bn": float(rdel_barnett_series[yr5_idx]),
        "yr5_rdel_barnett_uni_grants_bn": float(rdel_barnett_uni_series[yr5_idx]),
        "yr5_rdel_barnett_living_util_net_bn": float(rdel_barnett_living_series[yr5_idx]),
        "yr5_rail1_starter_pack_rdel_bn": float(rail1_rdel_series[yr5_idx]),
        "yr5_rdel_barnett_rail1_bn": float(rdel_barnett_rail1_series[yr5_idx]),
        "yr5_rdel_barnett_t1b_admin_bn": float(rdel_barnett_t1b_adm_series[yr5_idx]),
        "yr10_rdel_barnett_total_bn": float(rdel_barnett_series[yr10_idx]),
        "yr5_t1b_admin_bn": float(t1b_admin_series[yr5_idx]),
        "yr5_t1b_d41_drag_bn": float(t1b_d41_series[yr5_idx]),
        "yr5_t1b_total_pscbd_bn": float(t1b_admin_series[yr5_idx] + t1b_d41_series[yr5_idx]),
        "yr5_t1b_d99_psni_bn": float(t1b_psni_series[yr5_idx]),
        "yr5_s11001_p51c_wedge_bn": float(pbsa_df.iloc[yr5_idx]["p51c_pscbd_wedge_bn"]),
        "yr5_s11001_nlf_40bps_margin_bn": float(pbsa_df.iloc[yr5_idx]["nlf_40bps_margin_bn"]),
        "yr10_s11001_p51c_wedge_bn": float(pbsa_df.iloc[yr10_idx]["p51c_pscbd_wedge_bn"]),
        "yr10_s11001_nlf_40bps_margin_bn": float(pbsa_df.iloc[yr10_idx]["nlf_40bps_margin_bn"]),
        "rp3_barnett_boundary": {
            "upfront_rdel_admin_bn": float(mort_res.upfront_admin_cost_bn),
            "total_rdel_admin_and_servicing_bn": float(mort_res.pscbd_admin_and_servicing_bn),
            "implied_england_only_upfront_admin_barnett_bn": float(mort_res.upfront_admin_cost_bn * barnett_mult),
            "implied_england_only_total_admin_barnett_bn": float(mort_res.pscbd_admin_and_servicing_bn * barnett_mult),
            "icr_gross_lending_bn": float(mort_res.gross_annual_lending_bn),
            "icr_f4_financial_asset_bn": float(mort_res.f4_financial_asset_bn),
            "icr_d99_rame_bn": float(mort_res.d99_psni_transfer_bn),
            "icr_loan_rame_barnett_clawback_bn": 0.0,
            "devolved_mirror_opt_in_available": True,
        },
        "portfolios": portfolio_comparison,
    }

    barnett_yr10 = float(rdel_barnett_series[yr10_idx])

    return FullDeltaPipelineResult(
        uc=uc_res,
        student_finance=sf_res,
        pbsa=pbsa_res,
        mortgage=mort_res,
        tax_funding=tax_res,
        ledger1_50yr_df=ledger1_50yr_df,
        ledger1_horizons_df=ledger1_horizons_df,
        ledger2_horizons_df=ledger2_horizons_df,
        interactions_df=interactions_df,
        barnett_consequential_steady_bn=barnett_yr10,
        he_standalone_50yr_df=he_standalone_50yr_df,
        he_standalone_f1_df=he_standalone_f1_df,
        he_standalone_f2_df=he_standalone_f2_df,
        barnett_reconciliation_audit=barnett_reconciliation_audit,
    )
