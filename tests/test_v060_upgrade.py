"""Model v0.6.0 Upgrade Verification Suite.

Asserts:
  1. Lifecycle Child Consumables Schedule (age-band shares sum to 1.000, 5.35m children,
     exact band outlays, £9.233bn child subtotal, £22.680bn adult subtotal, £31.913bn total,
     uniform +10% High-Basket scaling, and statutory VAT mix below 4%).
  2. IHT Lifetime Gifting and Surplus-Income Loophole Closure (£2.30bn mature, £0.00bn Year 1,
     non-double-counted £5.00bn original Optional IHT Reserve, RNRB/APR/BPR untouched, and
     Year 5 Stability Rule compliance for both Portfolio A+ and Portfolio B).
  3. Two-Tier Work Allowance (£450 Standard / £710 Non-Housing Protected Higher).
  4. Locked Table 2C (Parts A and B) completeness, delivery neutrality, and Hub shift arithmetic.
  5. Zero forbidden chat-shorthand labels anywhere in configs, src/, tests/, or locked tables.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import re

import pytest

from delta_engine.exporter import locked_tables_filename
from delta_engine.fiscal_reconciler import run_full_delta_pipeline
from delta_engine.schemas import load_config_bundle
from delta_engine.tax_funding import parse_tax_measures
from delta_engine.uc_living_standards import run_uc_living_standards

ROOT = Path(__file__).resolve().parent.parent


def test_v060_lifecycle_child_consumables_schedule_and_high_basket() -> None:
    cfg = load_config_bundle()
    uc = run_uc_living_standards(cfg, n_appliance_sim=1500)

    lc = uc.lifecycle_child_schedule_df
    assert len(lc) == 3
    assert float(lc["share"].sum()) == pytest.approx(1.0, abs=1e-12)
    assert float(lc["children_count"].sum()) == pytest.approx(5_350_000.0, abs=1.0)

    by_band = {r["band_id"]: r for _, r in lc.iterrows()}
    assert by_band["ages_0_2"]["children_count"] == pytest.approx(770_400.0, abs=1.0)
    assert by_band["ages_3_10"]["children_count"] == pytest.approx(2_439_600.0, abs=1.0)
    assert by_band["ages_11_18"]["children_count"] == pytest.approx(2_140_000.0, abs=1.0)

    assert by_band["ages_0_2"]["weekly_rate_gbp"] == pytest.approx(36.00, abs=1e-9)
    assert by_band["ages_3_10"]["weekly_rate_gbp"] == pytest.approx(27.00, abs=1e-9)
    assert by_band["ages_11_18"]["weekly_rate_gbp"] == pytest.approx(39.00, abs=1e-9)

    assert by_band["ages_0_2"]["annual_outlay_bn"] == pytest.approx(1.446, abs=0.002)
    assert by_band["ages_3_10"]["annual_outlay_bn"] == pytest.approx(3.435, abs=0.002)
    assert by_band["ages_11_18"]["annual_outlay_bn"] == pytest.approx(4.352, abs=0.002)

    assert uc.comp1_child_subtotal_bn == pytest.approx(9.233, abs=0.002)
    assert uc.comp1_adult_subtotal_bn == pytest.approx(22.680, abs=0.002)
    assert uc.comp1_total_bn == pytest.approx(31.913, abs=0.002)
    assert uc.comp1_child_subtotal_bn + uc.comp1_adult_subtotal_bn == pytest.approx(uc.comp1_total_bn, abs=1e-12)

    # Statutory child VAT mix must be well below 11.5% (0% on food, formula, nappies, menstrual products)
    assert 0.0 < uc.comp1_child_effective_vat_rate < 0.04

    # High-Basket (+10%) uniformly scales adults (£66) and child bands (£39.60 / £29.70 / £42.90)
    sc_hi = copy.deepcopy(cfg.scenarios)
    sc_hi["uc_levers"]["comp1_weekly_single_basket_gbp"] = 66.00
    uc_hi = run_uc_living_standards(cfg.model_copy(update={"scenarios": sc_hi}), n_appliance_sim=1500)
    hi_by_band = {r["band_id"]: r for _, r in uc_hi.lifecycle_child_schedule_df.iterrows()}
    assert hi_by_band["ages_0_2"]["weekly_rate_gbp"] == pytest.approx(39.60, abs=1e-9)
    assert hi_by_band["ages_3_10"]["weekly_rate_gbp"] == pytest.approx(29.70, abs=1e-9)
    assert hi_by_band["ages_11_18"]["weekly_rate_gbp"] == pytest.approx(42.90, abs=1e-9)
    assert uc_hi.comp1_total_bn == pytest.approx(uc.comp1_total_bn * 1.10, abs=1e-9)
    assert uc_hi.comp1_total_bn - uc.comp1_total_bn == pytest.approx(3.191, abs=0.002)


def test_v060_iht_lifetime_gifting_reserve_non_double_counting_and_stability() -> None:
    cfg = load_config_bundle()
    measures = parse_tax_measures(cfg)

    assert "TAX-IHT-LIFETIME-GIFTING" in measures
    assert "TAX-IHT-REFORM" in measures
    gift = measures["TAX-IHT-LIFETIME-GIFTING"]
    reserve = measures["TAX-IHT-REFORM"]

    assert gift.mature_net_yield_bn == pytest.approx(2.30, abs=1e-9)
    assert gift.ramp_profile_10yr[0] == 0.0
    assert gift.ramp_profile_10yr[4] == 1.0
    assert gift.basic_rate_it_impact is False
    assert reserve.mature_net_yield_bn == pytest.approx(2.70, abs=1e-9)
    assert gift.mature_net_yield_bn + reserve.mature_net_yield_bn == pytest.approx(5.00, abs=1e-9)

    assert cfg.tax_packages["optional_iht_reserve"] == ["TAX-IHT-REFORM"]

    for port_id, expected_mature in (("portfolio_a_plus", 33.00), ("portfolio_b", 32.70)):
        res = run_full_delta_pipeline(cfg, portfolio_override=port_id, fast_mode=True)
        ids = {m.measure_id for m in res.tax_funding.selected_measures}
        assert "TAX-IHT-LIFETIME-GIFTING" in ids
        assert "TAX-IHT-REFORM" not in ids
        assert res.tax_funding.mature_annual_tax_yield_bn == pytest.approx(expected_mature, abs=1e-9)
        yr5_pscbd = float(res.ledger1_horizons_df.loc[res.ledger1_horizons_df["year"] == 5, "post_tax_pscbd_bn"].iloc[0])
        assert yr5_pscbd < 0.0, f"{port_id} failed Stability Rule: Yr 5 PSCBD = {yr5_pscbd}"
        assert res.tax_funding.track_b_year4_plus_max_issuance_bn == 0.0

    res_pa = run_full_delta_pipeline(cfg, portfolio_override="portfolio_a", fast_mode=True)
    assert res_pa.tax_funding.mature_annual_tax_yield_bn == pytest.approx(27.50, abs=1e-9)
    assert "TAX-IHT-LIFETIME-GIFTING" not in {m.measure_id for m in res_pa.tax_funding.selected_measures}


def test_v060_two_tier_work_allowance_and_locked_table_2c() -> None:
    cfg = load_config_bundle()
    uc = run_uc_living_standards(cfg, n_appliance_sim=1500)

    assert uc.work_allowance_standard_monthly_gbp == pytest.approx(450.0, abs=1e-9)
    assert uc.work_allowance_protected_higher_monthly_gbp == pytest.approx(710.0, abs=1e-9)

    part_a = uc.table_2c_part_a_df
    part_b = uc.table_2c_part_b_df
    assert len(part_a) == 11
    assert len(part_b) == 4

    # Delivery neutrality: Arm 3B cash + Direct Bills/Card/Pass == Urban Total Value
    for _, r in part_a.iterrows():
        assert r["rp1_urban_cash_3b_mo"] + r["rp1_urban_direct_bills_card_pass_mo"] == pytest.approx(
            r["rp1_urban_total_mo"], abs=1e-9
        )
        # 10 Voluntary Hub Shifts add exact +£150/mo
        assert r["rp1_urban_cash_10_hub_shifts_mo"] - r["rp1_urban_cash_3b_mo"] == pytest.approx(150.0, abs=1e-9)
        assert r["rp1_urban_total_10_hub_shifts_mo"] - r["rp1_urban_total_mo"] == pytest.approx(150.0, abs=1e-9)

    # Patch 1 exact Arm 3B Hybrid Circular Cash split checks (£200/yr/person circular cash)
    s25 = part_a.loc[part_a["archetype"] == "Single adult, 25+"].iloc[0]
    assert round(float(s25["rp1_urban_cash_3b_mo"])) == 277
    assert round(float(s25["rp1_urban_direct_bills_card_pass_mo"])) == 273  # £273.50 exact (£277.38 + £273.50 = £550.88 -> £551)
    assert round(float(s25["rp1_urban_total_mo"])) == 551
    assert round(float(s25["rp1_urban_cash_10_hub_shifts_mo"])) == 427
    c2_7_12 = part_a.loc[part_a["archetype"] == "Couple + 2 children (ages 7 and 12)"].iloc[0]
    assert round(float(c2_7_12["rp1_urban_cash_3b_mo"])) == 745

    # Benefit-Capped 3-child family gains substantially over frozen-cap statutory UC
    capped_row = part_a.loc[part_a["archetype"].str.contains("Benefit-Capped")].iloc[0]
    assert float(capped_row["rp1_urban_delta_mo"]) > 200.0

    # Part B: All 4 in-work rows deliver clear positive net monthly gains with Component 5 CTR + live 34th-pct LHA
    for _, r in part_b.iterrows():
        assert float(r["sq_local_ctr_mo"]) == pytest.approx(0.0, abs=1e-9)
        assert float(r["net_monthly_gain_mo"]) > 100.0, f"Expected >£100/mo gain on {r['archetype']}"

    single_row = part_b.loc[part_b["archetype"].str.contains("Single 25+")].iloc[0]
    assert single_row["sq_work_allowance_mo"] == pytest.approx(0.0, abs=1e-9)
    assert single_row["rp1_work_allowance_mo"] == pytest.approx(450.0, abs=1e-9)
    assert single_row["net_monthly_gain_mo"] > 500.0

    homeowner_row = part_b.loc[part_b["archetype"].str.contains("Homeowner")].iloc[0]
    assert homeowner_row["sq_work_allowance_mo"] == pytest.approx(710.0, abs=1e-9)
    assert homeowner_row["rp1_work_allowance_mo"] == pytest.approx(710.0, abs=1e-9)
    assert homeowner_row["net_monthly_gain_mo"] > 100.0

    # Patch 3 Table 2 hygiene checks (zero '&', uses '19°C', uses 'Residual Hub Travel')
    comp_labels = uc.components_df["component"].tolist()
    assert all("&" not in lbl for lbl in comp_labels)
    assert any("19°C" in lbl for lbl in comp_labels)
    assert all("19C" not in lbl for lbl in comp_labels)
    assert any("Residual Hub Travel" in lbl for lbl in comp_labels)
    assert all("D037 Residual Travel" not in lbl for lbl in comp_labels)

    # Locked Table 2C appears in both uniquely named Markdown locked table packs
    for rel in (
        "outputs/locked_tables/DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md",
        "outputs/portfolio_b/DELTA_v0.6.0_PortfolioB_Locked_Tables.md",
    ):
        txt = (ROOT / rel).read_text(encoding="utf-8")
        assert "### Table 2C (Part A):" in txt
        assert "### Table 2C (Part B):" in txt
        assert "Current 2026-27 UC Cash" in txt
        assert "Lifecycle Child Consumables Schedule" in txt


def test_v060_unique_portfolio_locked_table_filenames_and_manifests() -> None:
    fn_pa_plus = locked_tables_filename("portfolio_a_plus")
    fn_pb = locked_tables_filename("portfolio_b")
    fn_pa = locked_tables_filename("portfolio_a")
    assert len({fn_pa_plus, fn_pb, fn_pa}) == 3
    assert fn_pa_plus == "DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md"
    assert fn_pb == "DELTA_v0.6.0_PortfolioB_Locked_Tables.md"
    assert fn_pa == "DELTA_v0.6.0_PortfolioA_Locked_Tables.md"

    for out_dir, expected_fn in (
        (ROOT / "outputs" / "locked_tables", fn_pa_plus),
        (ROOT / "outputs" / "portfolio_b", fn_pb),
    ):
        target = out_dir / expected_fn
        assert target.exists(), f"Missing unique locked tables file: {target}"
        assert not (out_dir / "DELTA_v0.6.0_Locked_Tables.md").exists(), (
            f"Stale generic filename should not remain in {out_dir}"
        )
        manifest = json.loads((out_dir / "model_run_manifest.json").read_text(encoding="utf-8"))
        assert expected_fn in manifest["output_sha256"]
        assert "DELTA_v0.6.0_Locked_Tables.md" not in manifest["output_sha256"]
        actual_sha = hashlib.sha256(target.read_bytes()).hexdigest()
        assert manifest["output_sha256"][expected_fn] == actual_sha


def test_v060_zero_forbidden_chat_shorthand_in_code_configs_and_locked_tables() -> None:
    banned_re = re.compile(r"\b(?:Option D1|Option D2|Route 3)\b", re.IGNORECASE)
    scan_paths = [
        *sorted((ROOT / "config").glob("*.yaml")),
        *sorted((ROOT / "src" / "delta_engine").glob("*.py")),
        *sorted((ROOT / "tests").glob("*.py")),
        ROOT / "outputs" / "locked_tables" / "DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md",
        ROOT / "outputs" / "portfolio_b" / "DELTA_v0.6.0_PortfolioB_Locked_Tables.md",
    ]
    hits: list[str] = []
    this_file = Path(__file__).resolve()
    for p in scan_paths:
        if p.resolve() == this_file:
            continue
        text = p.read_text(encoding="utf-8")
        for m in banned_re.finditer(text):
            hits.append(f"{p.relative_to(ROOT)}: {m.group(0)!r}")
    assert not hits, f"Forbidden internal chat shorthand found: {hits}"


def test_v060_locked_tables_f3_and_section5_sync_rp3_option_2b() -> None:
    expected_tokens = (
        "116,797",
        "123,397",
        "599.8",
        "94.43%",
        "5.57%",
        "90.7",
        "95.3",
        "3.98",
        "7.07",
        "1.99",
        "8.44",
        "Lender Verification Token",
    )
    banned_tokens = (
        "Arrears Debt Code",
        "77.0%",
        "10.3%",
        "14.2%",
        "40.3m",
        "20,000",
    )
    for rel in (
        "outputs/locked_tables/DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md",
        "outputs/portfolio_b/DELTA_v0.6.0_PortfolioB_Locked_Tables.md",
    ):
        txt = (ROOT / rel).read_text(encoding="utf-8")
        # Extract Table F3 and Section 5 slices
        f3_start = txt.index("## Table F3:")
        f3_end = txt.index("## 1. Ledger 1")
        s5_start = txt.index("## 5. RP-3")
        s5_end = txt.index("## 6. Ledger 2")
        slice_txt = txt[f3_start:f3_end] + "\n" + txt[s5_start:s5_end]
        for tok in expected_tokens:
            assert tok in slice_txt, f"Missing RP-3 Option 2B token {tok!r} in {rel} Table F3 / Section 5"
        for tok in banned_tokens:
            assert tok not in slice_txt, f"Stale legacy RP-3 token {tok!r} found in {rel} Table F3 / Section 5"


def test_all_paragraph_citations_resolve() -> None:
    """Verify every (RP-X, para. ...) and RP-X ¶Y.Z citation across all 32 manuscripts resolves."""
    import json
    import re

    index_path = ROOT / "outputs" / "paragraph_index.json"
    idx = json.loads(index_path.read_text(encoding="utf-8"))
    indexed_docs = {k.split(" ")[0] for k in idx}

    canonical_files = sorted(
        list((ROOT / "manuscripts").glob("RP-*/RP-*.md"))
        + list((ROOT / "manuscripts").glob("PP-*/PP-*.md"))
        + list((ROOT / "manuscripts").glob("PB-1/pb_1*.md"))
        + list((ROOT / "manuscripts").glob("PB-2/policy_brief_2*.md"))
        + list((ROOT / "manuscripts").glob("PB-3/policy_brief_3*.md"))
        + list((ROOT / "manuscripts").glob("PB-4/pb_4*.md"))
        + list((ROOT / "manuscripts").glob("EX-1/project_delta_visual_explainer_ex_1_*.md"))
        + list((ROOT / "manuscripts").glob("EX-2/EX-2-*.md"))
        + list((ROOT / "manuscripts").glob("EX-4/ex_4_*.md"))
        + [ROOT / "manuscripts" / "MN-2" / "MN-2_Open_Methodological_Note_ESA2010_Student_Loans.md"]
    )
    assert len(canonical_files) == 32, f"Expected 32 canonical manuscripts, found {len(canonical_files)}"

    def _expand_refs(spec: str) -> list[str]:
        refs: list[str] = []
        for part in spec.split(","):
            part = part.strip()
            m_rng = re.fullmatch(r"(\d+)\.(\d+)\s*[–\-]\s*(\d+)\.(\d+)", part)
            if m_rng and m_rng.group(1) == m_rng.group(3):
                sec = m_rng.group(1)
                for pnum in range(int(m_rng.group(2)), int(m_rng.group(4)) + 1):
                    refs.append(f"{sec}.{pnum}")
                continue
            m_single = re.fullmatch(r"(\d+)\.(\d+)", part)
            if m_single:
                refs.append(f"{m_single.group(1)}.{m_single.group(2)}")
        return refs

    pat_para = re.compile(r"\b(RP-[1-4]|MN-2),?\s+para(?:s)?\.?\s+((?:\d+\.\d+(?:\s*[–\-]\s*\d+\.\d+)?)(?:\s*,\s*\d+\.\d+(?:\s*[–\-]\s*\d+\.\d+)?)*)")
    pat_pilcrow = re.compile(r"\b(RP-[1-4]|MN-2)\s+¶(\d+\.\d+)(?:\s*[–\-]\s*¶?(\d+\.\d+))?")

    broken: list[str] = []
    for fpath in canonical_files:
        txt = fpath.read_text(encoding="utf-8")
        rel = fpath.relative_to(ROOT)
        for m in pat_para.finditer(txt):
            doc = m.group(1)
            if doc not in indexed_docs:
                continue
            for ref in _expand_refs(m.group(2)):
                key = f"{doc} ¶{ref}"
                if key not in idx:
                    broken.append(f"{rel}: {key} (from {m.group(0)!r})")
        for m in pat_pilcrow.finditer(txt):
            doc = m.group(1)
            if doc not in indexed_docs:
                continue
            spec = m.group(2) if not m.group(3) else f"{m.group(2)}–{m.group(3)}"
            for ref in _expand_refs(spec):
                key = f"{doc} ¶{ref}"
                if key not in idx:
                    broken.append(f"{rel}: {key} (from {m.group(0)!r})")

    assert not broken, "Unresolved paragraph citations:\n" + "\n".join(broken)
