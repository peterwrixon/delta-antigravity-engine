"""Anti-Defect Rule #2: Mandatory Parameter Transmission & Monotonicity Perturbation Tests.

Perturbs policy levers across RP-1, RP-2, RP-3, and RP-4 and asserts that every
lever actively drives downstream fiscal tables in the economically expected direction.
"""

from __future__ import annotations

import copy

from delta_engine.fiscal_reconciler import run_full_delta_pipeline
from delta_engine.mortgage_arrears import run_mortgage_arrears_engine
from delta_engine.pbsa_capital import run_pbsa_capital_engine
from delta_engine.schemas import DeltaConfigBundle, load_config_bundle
from delta_engine.student_finance import run_student_finance_engine
from delta_engine.uc_living_standards import run_uc_living_standards


def _clone_cfg(cfg: DeltaConfigBundle, path: tuple[str, ...], value: object) -> DeltaConfigBundle:
    scenarios = copy.deepcopy(cfg.scenarios)
    node = scenarios
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return cfg.model_copy(update={"scenarios": scenarios})


def test_uc_levers_transmit_monotonically_to_scorecard() -> None:
    base_cfg = load_config_bundle()
    base_uc = run_uc_living_standards(base_cfg, n_appliance_sim=1500)

    # 1. Basket £60 -> £66 must increase Comp 1 & net marginal PSCBD
    cfg_66 = _clone_cfg(base_cfg, ("uc_levers", "comp1_weekly_single_basket_gbp"), 66.00)
    uc_66 = run_uc_living_standards(cfg_66, n_appliance_sim=1500)
    assert uc_66.net_marginal_recurrent_pscbd_bn > base_uc.net_marginal_recurrent_pscbd_bn + 2.5

    # 2. Including nil-award households (6.7m -> 7.2m) must increase gross outlay
    cfg_nil = _clone_cfg(base_cfg, ("uc_levers", "include_nil_award_households"), True)
    uc_nil = run_uc_living_standards(cfg_nil, n_appliance_sim=1500)
    assert uc_nil.total_households == 7_200_000
    assert uc_nil.gross_reformed_recurrent_bn > base_uc.gross_reformed_recurrent_bn

    # 3. +20% energy tariff shock must raise Comp 2 & net PSCBD
    cfg_energy = _clone_cfg(base_cfg, ("uc_levers", "comp2_tariff_multiplier"), 1.20)
    uc_energy = run_uc_living_standards(cfg_energy, n_appliance_sim=1500)
    assert uc_energy.net_marginal_recurrent_pscbd_bn > base_uc.net_marginal_recurrent_pscbd_bn + 1.5

    # 4. Higher Hub session reward (£15 -> £18), higher monthly cap when binding, and higher fare must raise Comp 7 & D037 travel
    cfg_hub = _clone_cfg(base_cfg, ("uc_levers", "comp7_hub_session_reward_gbp"), 18.00)
    uc_hub = run_uc_living_standards(cfg_hub, n_appliance_sim=1500)
    assert uc_hub.net_marginal_recurrent_pscbd_bn > base_uc.net_marginal_recurrent_pscbd_bn

    cfg_cap_low = _clone_cfg(base_cfg, ("uc_levers", "comp7_hub_monthly_reward_cap_gbp"), 100.00)
    uc_cap_low = run_uc_living_standards(cfg_cap_low, n_appliance_sim=1500)
    assert uc_cap_low.net_marginal_recurrent_pscbd_bn < base_uc.net_marginal_recurrent_pscbd_bn

    cfg_fare = _clone_cfg(base_cfg, ("uc_levers", "comp7_hub_gross_fare_per_session_gbp"), 8.00)
    uc_fare = run_uc_living_standards(cfg_fare, n_appliance_sim=1500)
    assert uc_fare.hub_d037_residual_travel_bn > base_uc.hub_d037_residual_travel_bn


def test_mortgage_levers_transmit_monotonically() -> None:
    base_cfg = load_config_bundle()
    base_m = run_mortgage_arrears_engine(base_cfg, n_sim=2500)

    # 1. Higher Month-6 FCA cure rate (0.65 -> 0.85) reduces Tranche 2 & gross lending
    cfg_cure = _clone_cfg(base_cfg, ("mortgage_levers", "month6_fca_restructuring_cure_rate"), 0.85)
    m_cure = run_mortgage_arrears_engine(cfg_cure, n_sim=2500)
    assert m_cure.gross_annual_lending_bn < base_m.gross_annual_lending_bn

    # 2. Higher equity protection floor (£10k -> £50k) reduces sale recoveries & PV recovery rate
    cfg_floor = _clone_cfg(base_cfg, ("mortgage_levers", "equity_protection_floor_gbp"), 50_000.0)
    m_floor = run_mortgage_arrears_engine(cfg_floor, n_sim=2500)
    assert m_floor.pv_recovery_rate_pes_frem < base_m.pv_recovery_rate_pes_frem

    # 3. Correlated recession stress (-15% earnings & -15% house prices) lowers PV recovery & raises RAB
    cfg_rec = _clone_cfg(base_cfg, ("mortgage_levers", "recession_stress_earnings_shock"), -0.15)
    cfg_rec = _clone_cfg(cfg_rec, ("mortgage_levers", "recession_stress_house_price_shock"), -0.15)
    m_rec = run_mortgage_arrears_engine(cfg_rec, n_sim=2500)
    assert m_rec.pv_recovery_rate_pes_frem < base_m.pv_recovery_rate_pes_frem
    assert m_rec.rab_rate_pes_frem > base_m.rab_rate_pes_frem
    assert m_rec.breakeven_prevention_share_pes_frem > base_m.breakeven_prevention_share_pes_frem


def test_student_finance_and_pbsa_levers_transmit_monotonically() -> None:
    base_cfg = load_config_bundle()
    base_sf = run_student_finance_engine(base_cfg, n_total=10_000)

    # 1. +5% graduate earnings shift lowers active arm RAB
    cfg_earn = _clone_cfg(base_cfg, ("student_finance_levers", "student_earnings_shift_pct"), 0.05)
    sf_earn = run_student_finance_engine(cfg_earn, n_total=10_000)
    assert sf_earn.active_arm_rab_ifrs9 < base_sf.active_arm_rab_ifrs9

    # 2. Higher repayment threshold (£25k -> £30k) increases RAB
    cfg_thr = _clone_cfg(base_cfg, ("student_finance_levers", "reformed_icr_threshold_2026_gbp"), 30_000.0)
    sf_thr = run_student_finance_engine(cfg_thr, n_total=10_000)
    assert sf_thr.active_arm_rab_ifrs9 > base_sf.active_arm_rab_ifrs9

    # 3. No-LURA PBSA pathways transmit monotonically (£70,990 floor < £81,800 lead < £103,000 open-market)
    pbsa_1a = run_pbsa_capital_engine(base_cfg, spec_override="low_rise_campus_floor")
    pbsa_1b = run_pbsa_capital_engine(base_cfg, spec_override="surplus_public_land_central")
    pbsa_4 = run_pbsa_capital_engine(base_cfg, spec_override="voluntary_open_market_brownfield")
    assert pbsa_1a.blended_capex_per_bed_gbp < pbsa_1b.blended_capex_per_bed_gbp < pbsa_4.blended_capex_per_bed_gbp
    assert pbsa_1a.total_capex_program_bn < pbsa_1b.total_capex_program_bn < pbsa_4.total_capex_program_bn
    assert abs(pbsa_1b.blended_capex_per_bed_gbp - 81_800.0) < 1e-6
    assert pbsa_1b.national_40wk_annual_rent_gbp == 5_100.0
    assert pbsa_1b.london_40wk_annual_rent_gbp == 6_900.0


def test_downstream_multi_horizon_scorecard_responds_to_upstream_changes() -> None:
    base_cfg = load_config_bundle()
    res_base = run_full_delta_pipeline(base_cfg, fast_mode=True)

    # Perturb UC basket £60 -> £66 and verify Year 1, 5, 10, 25, 50 Ledger 1 all shift upward
    cfg_hi = _clone_cfg(base_cfg, ("uc_levers", "comp1_weekly_single_basket_gbp"), 66.00)
    res_hi = run_full_delta_pipeline(cfg_hi, fast_mode=True)

    for yr in (1, 5, 10, 15, 20, 25, 50):
        base_psnb = float(res_base.ledger1_horizons_df.loc[res_base.ledger1_horizons_df["year"] == yr, "post_tax_psnb_bn"].iloc[0])
        hi_psnb = float(res_hi.ledger1_horizons_df.loc[res_hi.ledger1_horizons_df["year"] == yr, "post_tax_psnb_bn"].iloc[0])
        assert hi_psnb > base_psnb + 1.5, f"Year {yr} scorecard failed to respond to UC basket perturbation!"

    # Switching tax portfolio changes post-tax PSCBD dynamically
    res_ld = run_full_delta_pipeline(base_cfg, portfolio_override="lib_dem_fairness_wealth", fast_mode=True)
    assert res_ld.tax_funding.portfolio_id == "lib_dem_fairness_wealth"
    assert res_ld.tax_funding.mature_annual_tax_yield_bn != res_base.tax_funding.mature_annual_tax_yield_bn


def test_end_to_end_rp2_and_rp3_transmission_to_table1() -> None:
    """QA Test #6: Changing active_student_arm, active_pbsa_spec, and annual_eligible_borrowers shifts Table 1."""
    base_cfg = load_config_bundle()
    base = run_full_delta_pipeline(base_cfg, fast_mode=True)
    base_yr5_psni = float(base.ledger1_horizons_df.loc[base.ledger1_horizons_df["year"] == 5, "psni_bn"].iloc[0])
    base_yr5_psnb = float(base.ledger1_horizons_df.loc[base.ledger1_horizons_df["year"] == 5, "post_tax_psnb_bn"].iloc[0])

    # 1. Switching active_student_arm (REF-FREM-40 -> REF-FREM-SPA) lowers Table 1 PSNI/PSNB
    cfg_spa = _clone_cfg(base_cfg, ("simulation_controls", "active_student_arm"), "REF-FREM-SPA")
    res_spa = run_full_delta_pipeline(cfg_spa, fast_mode=True)
    spa_yr5_psni = float(res_spa.ledger1_horizons_df.loc[res_spa.ledger1_horizons_df["year"] == 5, "psni_bn"].iloc[0])
    assert spa_yr5_psni < base_yr5_psni

    # 2. Switching active_pbsa_spec (surplus_public_land_central -> voluntary_open_market_brownfield) raises Table 1 PSNI/PSNB
    cfg_om = _clone_cfg(base_cfg, ("simulation_controls", "active_pbsa_spec"), "voluntary_open_market_brownfield")
    res_om = run_full_delta_pipeline(cfg_om, fast_mode=True)
    om_yr5_psnb = float(res_om.ledger1_horizons_df.loc[res_om.ledger1_horizons_df["year"] == 5, "post_tax_psnb_bn"].iloc[0])
    assert om_yr5_psnb > base_yr5_psnb

    # 3. Increasing mortgage annual_eligible_borrowers (20,000 -> 35,000) raises Table 1 PSNI/PSNB
    cfg_m35 = _clone_cfg(base_cfg, ("mortgage_levers", "annual_eligible_borrowers"), 35_000)
    res_m35 = run_full_delta_pipeline(cfg_m35, fast_mode=True)
    m35_yr5_psnb = float(res_m35.ledger1_horizons_df.loc[res_m35.ledger1_horizons_df["year"] == 5, "post_tax_psnb_bn"].iloc[0])
    assert m35_yr5_psnb > base_yr5_psnb


def test_previously_untested_uc_levers_monotonic_transmission() -> None:
    """QA Test #7: Perturb procurement discount, PRS landlord penalty toggle & Hub disregard mode."""
    base_cfg = load_config_bundle()
    base_uc = run_uc_living_standards(base_cfg, n_appliance_sim=1500)

    # 1. Procurement discount 0.00 -> 0.05 reduces Comp 1 & net marginal PSCBD
    cfg_disc = _clone_cfg(base_cfg, ("uc_levers", "comp1_delivery_procurement_discount"), 0.05)
    uc_disc = run_uc_living_standards(cfg_disc, n_appliance_sim=1500)
    assert uc_disc.net_marginal_recurrent_pscbd_bn < base_uc.net_marginal_recurrent_pscbd_bn - 1.0

    # 2. Disabling PRS landlord EPC penalty (True -> False) raises net Comp 2 & PSCBD
    cfg_nopen = _clone_cfg(base_cfg, ("uc_levers", "comp2_prs_landlord_penalty_active"), False)
    uc_nopen = run_uc_living_standards(cfg_nopen, n_appliance_sim=1500)
    assert uc_nopen.prs_landlord_penalty_clawback_bn == 0.0
    assert uc_nopen.net_marginal_recurrent_pscbd_bn > base_uc.net_marginal_recurrent_pscbd_bn

    # 3. Switching Hub disregard mode full_disregard -> earnings_taper lowers net Exchequer Hub PSCBD
    cfg_taper = _clone_cfg(base_cfg, ("uc_levers", "comp7_hub_uc_disregard_mode"), "earnings_taper")
    uc_taper = run_uc_living_standards(cfg_taper, n_appliance_sim=1500)
    assert uc_taper.net_marginal_recurrent_pscbd_bn < base_uc.net_marginal_recurrent_pscbd_bn - 0.5
