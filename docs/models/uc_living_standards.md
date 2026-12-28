# Working-Age Universal Credit, Essentials and Appliances ICR Model Specification

This document records the design, data, methods, and implementation state of the Pillar 1 Universal Credit and Essential Living Standards Framework (ELSF) model in `delta-antigravity-engine` at `Model v0.6.0`. It is written so a future maintainer or an independent analyst working in Python, R, or Excel can understand what the model calculates, verify how the current code works, and build a broadly equivalent model from scratch.

---

## 1. Overview and build state

| Field | Current build state |
|---|---|
| Model domain | Pillar 1 Working-Age Universal Credit (GB paid caseload), Essential Living Standards Floor (Components 1–5 and 7), Right-to-Repair Appliance Grants (Component 6A), and Essential Appliances ICR Micro-Loans (Component 6B) |
| Current version | `Model v0.6.0` / `Document Suite v1.1` |
| Date | December 2026 |
| Price base | Constant 2026 prices (GBP), with explicit 20-year nominal cash-flow schedules used inside the Component 6B appliance loan repayment and discounting stage |
| Cohort scale | 6,700,000 paid GB Universal Credit households (`7,200,000` including `500,000` nil-award households in sensitivity mode); 36 demographic/tenure/geography cells (`6` archetypes × `3` tenures × `2` urban/rural classes); `5,350,000` dependent children; `10,000` simulated Component 6B appliance borrowers |
| Primary source files | `src/delta_engine/uc_living_standards.py`, `src/delta_engine/icr_core.py`, `src/delta_engine/accounting.py`, `src/delta_engine/fiscal_reconciler.py`, `config/baselines_2026.yaml`, `config/policy_scenarios.yaml`, `outputs/locked_tables/DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md` |
| Scheduled review triggers | 1 January 2027 Ofgem Q1 2027 energy price cap (`£2,166/yr`, `+26%`); 6 April 2027 statutory UC standard allowance uprating (`£443.21/mo` single 25+); March 2027 annual DWP HBAI release; quarterly DWP UC, Deductions, and UCLI updates |

### Out of scope in the current build

- Person-level household income microsimulation across the GB working-age population (the macro fiscal engine evaluates a 36-cell aggregate household matrix rather than individual FRS/HBAI microdata).
- Endogenous labour-supply responses, hours adjustments, or voluntary Employment Hub re-employment feedback inside Ledger 1 (modelled only as external sensitivities or quarantined Ledger 2 pathways).
- Dynamic monthly HMRC RTI two-payday assessment-period volatility and in-year cash-flow timing of T+48h onboarding grants.
- Separate modelling of Northern Ireland's devolved Universal Credit caseload (the statutory DWP perimeter is Great Britain; devolved Barnett mechanics apply on England-only programmes in Pillar 2 rather than GB welfare).
- In-code simulation of Component 6B Designs `C1` (probate estate clawback) and `C2` (`£20,000` threshold, `2.5%`, 15-year term) or concurrent undergraduate student-loan / Pillar 3 mortgage-ICR stacking deferrals inside the appliance repayment loop.
- Heating Degree Day (HDD) regional weather variations or post-2026 thermal retrofit dynamics across EPC bands.

---

## 2. How the stages connect

The Pillar 1 model runs as a five-stage pipeline inside `run_uc_living_standards()`. Stage 1 builds the 36-cell paid-UC household matrix and locks the `£87.65bn` DWP spending perimeter. Stage 2 prices the physical essentials floor across Components 1–4 (food/care, 19°C utilities, clothing, and transport) plus Component 5 housing security and Component 7 voluntary hubs. Stage 3 evaluates statutory PAYE, Two-Tier Work Allowances (`£450`/`£710`), and `55%` tapers across 15 illustrative household archetypes (Locked Table 2C Parts A and B). Stage 4 runs a separate `10,000`-borrower cohort simulation via `icr_core.py` for Component 6B Appliance ICR micro-loans (strictly separated from non-repayable Component 6A Right-to-Repair and LCWRA grants). Stage 5 aggregates all recurrent (`PSCBD`), capital/lending (`PSNI` / `F.4`), administration, VAT memo, and quarantined Ledger 2 / D041 time-poverty streams.

```mermaid
flowchart LR
    EXT["DWP, EHS, RUC21 and Ofgem data"] --> S1["1. Caseload and household baselines"]
    S1 --> S2["2. Essential baskets and heating energy costs"]
    S2 --> S3["3. Benefit tapers, adequacy and household income changes"]
    S1 --> S4["4. Essential appliances ICR (Component 6B)"]
    S2 --> S5["5. Public accounts summary"]
    S3 --> S5
    S4 --> S5
```

---

## 3. Sub-model specifications

### Sub-model 1: Caseload and household baselines

#### Purpose

Construct the empirically anchored 36-cell Great Britain Universal Credit household matrix (`6` family archetypes × `3` housing tenures × `2` ONS RUC21 urban/rural classes), lock the zero-residual `£87.65bn` DWP `2026/27` spending perimeter bridge (`Table 2A`), and record statutory `2026/27` UC allowances and retained specialist disability, carer, childcare, and transitional protections.

#### Inputs

- **Fixed empirical inputs (`config/baselines_2026.yaml`):**
  - GB UC caseload (August 2026): `6,700,000` paid households (`paid_uc_households`, lead baseline) plus `500,000` nil-award households (`nil_award_uc_households`, `7,200,000` total sensitivity).
  - Paid family-type marginals: `52.0%` single no children, `3.9%` couple no children, `31.6%` lone parent with children (`15.5%` 1 child; `16.1%` 2+ children), `12.5%` couple with children (`5.5%` 1 child; `7.0%` 2+ children) → exact `44.1%` with children (`2,954,700` families) and `16.4%` couples (`1,098,800`).
  - Dependent children in paid UC households: `5,350,000` (`1.8107` per paid family with children), distributed across verified DWP age bands: `14.4%` ages `0–2` (`770,400`), `45.6%` ages `3–10` (`2,439,600`), and `40.0%` ages `11–18` (`2,140,000`).
  - Paid UC housing tenure shares (August 2026): `37.9%` Social Rented Sector (`SRS`), `24.4%` Private Rented Sector (`PRS`), and `37.7%` Owner/No Housing Element + Other (`35.8%` No-HE/Owner + `1.9%` Other).
  - ONS RUC21 geography shares: `88.0%` Urban, `12.0%` Rural.
  - Zero-residual `£87.65bn` DWP `2026/27` spending perimeter (`£87.95bn` OBR October 2026 memo): Replaceable Ordinary Allowances `£42.80bn` (Standard Allowance `£29.80bn` + Child Element `£13.00bn` incl. `£2.4bn` April 2026 two-child limit repeal), Status Quo UC Housing Element (`UCHE`) `£26.20bn`, Pure LCWRA `£12.60bn`, Carer Element `£1.90bn` (`£14.50bn` combined), Disabled Child Additions `£2.00bn`, UC Childcare Element `£0.80bn`, and Eroding Managed Migration Transitional Protection `£1.35bn` (exact residual `£0.00bn`).
  - Statutory `2026/27` monthly allowances: Single `<25` `£338.58`, Single `25+` `£424.90`, Couple `<25` `£528.34`, Couple `25+` `£666.97`, Child Element `£303.94`, Benefit Cap outside London `£22,020/yr` (May 2026 mean monthly cap loss `£346.00`), Fair Repayment deduction cap `15%`.
- **Changeable policy parameters (`config/policy_scenarios.yaml`):**
  - `include_nil_award_households` (`False` = `6.70m` paid lead; `True` = `7.20m` total sensitivity).

#### Outputs

- `strata_df` (`36` rows): household counts, adults per household, children per household, modified OECD weight (`oecd_eh`), and representative floor area (`50` to `96 m²`) for every cell, summing to `1.000000` cell share and `5,350,000` dependent children.
- `dwp_perimeter_bridge_df` (`Table 2A`): 8-row reconciliation asserting `dwp_unallocated_residual_bn == 0.0`.
- Symmetrically retained specialist tier total (`£18.65bn` at `6.70m` base), carried identically on both status-quo and reformed sides (`£0.0bn` net marginal cost).

#### Method

1. Compute `total_hhs = 6,700,000 + (500,000 if include_nil_award_households else 0)` and `caseload_scale = total_hhs / 6,700,000`.
2. Form the Cartesian product of the 6 household archetypes, 3 tenures, and 2 RUC21 categories assuming marginal independence (`cell_share = arch_share × tenure_share × ruc_share`), allocating `A4` (`lone_parent_2plus`) and `A6` (`couple_2plus`) mean child counts so total dependent children match `5,350,000` exactly.
3. Verify the zero-residual perimeter identity:
   $$\text{Residual} = £87.65\text{bn} - \left(£42.80 + £26.20 + £12.60 + £1.90 + £2.00 + £0.80 + £1.35\right)\text{bn} = £0.00\text{bn}$$

#### Out of scope in this build

- Empirical correlation between family size, tenure, and urban/rural geography (the 36-cell matrix multiplies marginal shares rather than reading a joint 3-way DWP cross-tabulation).
- Explicit splitting of the `LCWRA` caseload between protected pre-April 2026 (`£429.80/mo`) and newly assessed post-April 2026 (`£217.26/mo`) claimants inside the `£12.60bn` pure-LCWRA block.
- Conditionality-group splits (`51.4%` No Work Requirements vs. `37.6%` in employment) inside the 36 cells.

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/uc_living_standards.py`: `HOUSEHOLD_ARCHETYPES` (L75–128), `TENURE_SHARES` (L131), `RUC_SHARES` (L138), `build_uc_strata_matrix()` (L144–176), and Table 2A assembly (L1199–1268).
- **Duplicate hardcoded marginals:** `TENURE_SHARES`, `RUC_SHARES`, `HOUSEHOLD_ARCHETYPES`, and `_MEAN_CHILDREN_PER_FAMILY` (`5_350_000 / (6_700_000 * 0.441)`) are hardcoded at module level in Python even though `uc_tenure_shares_paid_aug_2026`, `uc_ruc21_shares`, and `paid_dependent_children_count` also exist in `config/baselines_2026.yaml`.

---

### Sub-model 2: Essential baskets and heating energy costs

#### Purpose

Calculate annual gross and net Exchequer expenditure across the four physical essentials pillars (**Component 1** food, personal care, and cleaning; **Component 2** 19°C domestic utilities, water, and digital connectivity net of the PRS landlord thermal penalty; **Component 3** hybrid circular clothing; **Component 4** urban/rural transport and filtered 5–18 child school bus passes), plus **Component 5** housing security and **Component 7** voluntary hubs.

#### Inputs

- `strata_df` from Sub-model 1.
- **Component 1 (`uc_levers`):** Single adult weekly basket `£60.00/wk` (`£66.00/wk` High-Basket sensitivity), exact `365 / 7 = 52.142857` weeks/year, second-adult weight `0.50`, delivery procurement discount `0.00`, Lifecycle Child Consumables Schedule (`Ages 0–2`: `£36.00/wk`, `£2.50` standard-rated VAT; `Ages 3–10`: `£27.00/wk`, `£5.50` standard-rated VAT; `Ages 11–18`: `£39.00/wk`, `£6.00` standard-rated VAT), and DHSC Pharmacy First / Maternity passporting (`£0.50bn/yr`).
- **Component 2 (`universal_credit_baseline` & `uc_levers`):** EPC thermal space-heating demand (`epc_thermal_kwh_per_m2`: `42` Band A, `68` B, `102` C, `148` D, `205` E, `275` F, `355` G kWh/m²/yr), EHS `2024–25` tenure-specific EPC distributions (`SRS`: `74%` A–C; `PRS`: `51%` A–C / `49%` D–G; `Owner/No-HE`: `53%` A–C), target temperature `19.0°C`, CCS bulk discount multiplier `0.895` (`10.5%` discount), tariff multiplier `1.00`, comfort rebound `0.00`, PRS landlord penalty active (`True`) with `50%` clawback realisation (`comp2_prs_landlord_clawback_realisation`), Ofgem unit rates (`£0.2450/kWh` elec, `£202.30/yr` elec SC, `£0.0620/kWh` gas, `£108.33/yr` gas SC), water `£490/yr`, and digital social tariff `£312/yr`.
- **Components 3, 4, 5, and 7 (`uc_levers`):** Clothing `£450/yr` adult and `£480/yr` child; transport `£1,080/yr` urban adult, `£1,680/yr` rural adult, `£320/yr` school bus pass (`76.0%` ages 5–18, `27.8%` existing free-bus exclusion covering London Zip `17.5%`, Scotland U22 `8.2%`, GM Our Pass `2.1%`; `66.3%` ages 5–15 sensitivity); Component 5 LHA 30th→34th uplift (`£2.35bn`), Bedroom Tax repeal (`14%` of SRS × `£680/yr`), central CTR net relief (`£0.72bn`; `£0.85bn` intra-public MHCLG→LA grant eliminated on consolidation), deposit guarantee (`£0.45bn` × `8%` call rate); Component 7 voluntary hubs (`1,350,000` participants × `96` sessions × `£15` capped at `£150/mo`, `60%` in-person × `£4.50` × `35%` residual non-pass share, `£0.2121bn` OPEX, `£0.274bn` Years 1–4 CapEx).

#### Outputs

- Annual steady-state component outlays (`£bn`, constant 2026 prices):
  - **Component 1:** `£31.913bn` (`£22.680bn` adults + `£9.233bn` Lifecycle children; legacy OECD comparator `£28.591bn`).
  - **Component 2:** `£15.287bn` gross − `£0.125bn` PRS landlord penalty clawback = **`£15.162bn`** net (`epc_matrix_df`: Band C blended net = `£2,173.65/yr`; PRS D–G penalties `£219` to `£1,206/yr`).
  - **Component 3:** `£6.077bn`.
  - **Component 4 (`Table 2B`):** `£9.481bn` (`2,935,652` filtered 5–18 passes = `£0.94bn`; 5–15 sensitivity `£9.361bn`).
  - **Component 5:** `£29.548bn` gross (`£26.200bn` UCHE + `£3.348bn` marginal: `£2.350bn` LHA + `£0.242bn` Bedroom Tax + `£0.720bn` CTR + `£0.036bn` deposit calls).
  - **Component 7:** `£2.279bn` recurrent (`£1.944bn` rewards + `£0.122bn` residual travel + `£0.212bn` estate OPEX) + `£0.274bn` Years 1–4 retrofit CapEx.

#### Method

1. **Component 1 Lifecycle Child Consumables:** Compute blended child weekly rate `0.144 × £36 + 0.456 × £27 + 0.400 × £39 = £33.096/wk`, scaled uniformly by `wk_basket / £60.00`. Multiply adults by `(1 + 0.50 × (adults - 1)) × £60.00 × 365/7` and children by `blended_child_wk × 365/7` across all 36 cells.
2. **Component 2 19°C Building Physics:** Compute caseload-weighted mean floor area (`mean_floor_m2 = 64.96 m²`). For each EPC band $b \in \{A \dots G\}$, calculate useful space-heating energy:
   $$Q_b = \text{mean\_floor\_m2} \times \text{kwh\_m2}_b \times 0.92 \times \max(0.5,\; 1 + 0.07(T - 19)) \times (1 + \text{rebound}_b)$$
   Evaluate dual-fuel (`82%` share: gas `Q_b / 0.86` + `2,850 kWh` baseload electricity + both standing charges) and electric-only (`18%` share: `Q_b / 1.45 + 2,850 kWh` + elec standing charge), multiply energy by `0.895` CCS bulk discount, and add `£490` water + `£312` digital. Map tenure-weighted EPC averages onto each cell and scale by `0.55 + 0.45 × (floor_area_m2 / mean_floor_m2)`. Claw back `50%` of PRS excess cost above Band C across Bands D–G.
3. **Components 3, 4, 5, and 7:** Sum adult/child clothing, RUC21 urban/rural adult transport (`1 + 0.65 × (adults - 1)`) plus `0.76 × (1 - 0.278) = 54.872%` eligible child bus passes, Component 5 housing additions (eliminating the `£0.85bn` central→LA CTR grant intra-publicly via `accounting.py`), and Component 7 hub rewards multiplied by `retention_factor` (`1.0` full disregard, `0.45` earnings taper, `0.0` pound-for-pound).

#### Out of scope in this build

- Regional Heating Degree Days (HDD) or Scottish/Northern winter climate uplifts inside Component 2 (building thermal demand uses uniform national SAP `kwh_per_m2` bands).
- Separate hot-water vs. space-heating disaggregation (captured inside `kwh_per_m2` and `2,850 kWh` baseload).
- Explicit modelling of local authority DHP offsets inside Component 5 (netted off-model in the `£2.35bn` LHA parameter).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/uc_living_standards.py` (`L686–1053`).
- **Docstring vs. code mismatch on `oecd_eh`:** The module docstring (L9) states that Component 2 preserves modified OECD household scaling (`oecd_eh`), whereas the actual code (L847–849) scales Component 2 by dwelling floor area `(0.55 + 0.45 × floor_area_m2 / mean_floor_m2)` and uses `oecd_eh` solely for the `comp1_legacy_oecd_bn` comparator (`£28.59bn`).
- **Energy tariff divergence from `student_finance.py`:** Component 2 reads Ofgem unit rates from `config/baselines_2026.yaml` (`£0.2450/kWh` elec, `£0.0620/kWh` gas), whereas `student_finance.py` (L715–718) hardcodes Ofgem Q4 2026 rates (`£0.2632/kWh` elec, `£0.0797/kWh` gas).
- **Hardcoded physics and policy constants:** `occupancy = 0.92`, `dual_fuel_share = 0.82`, `gas_eff = 0.86`, `elec_cop = 1.45`, `baseload_elec_kwh = 2_850.0`, `0.07/°C`, floor scaling `0.55`/`0.45`, second-adult transport weight `0.65`, and SRS Bedroom Tax share `0.14`.

---

### Sub-model 3: Benefit tapers, adequacy and household income changes

#### Purpose

Compare monthly cash and total-package entitlements under late-2026 statutory Universal Credit against RP-1 across 11 out-of-work household archetypes (`Table 2C Part A`, including delivery-neutral Arm 3B vs. Arm 3C cash splits, urban vs. rural, Benefit-Capped families, and 10 voluntary Hub shifts) and 4 in-work household archetypes (`Table 2C Part B`) under `2026/27` PAYE, the Two-Tier Work Allowance (`£450` Standard / `£710` Non-Housing), and the unified `55%` net earnings taper.

#### Inputs

- `epc_matrix_df` (Band C annual utility cost `£2,173.65/yr`), `mean_floor_m2`, and Component 1–4 parameters from Sub-model 2.
- **Tax, taper, and work-allowance parameters (`config/baselines_2026.yaml` & `uc_levers`):**
  - `2026/27` PAYE: Personal Allowance `£12,570/yr`, Basic Rate Income Tax `20%`, Class 1 Employee NICs `8%`.
  - Statutory UC taper `55%`; status-quo Work Allowances `£427/mo` (with housing) and `£710/mo` (no housing); childless non-disabled single status-quo Work Allowance `£0/mo`.
  - RP-1 Two-Tier Work Allowance: `£450/mo` Standard (`work_allowance_standard_monthly_gbp`, extended to childless/non-disabled working claimants and working households with housing) and `£710/mo` Protected Higher (`work_allowance_protected_higher_monthly_gbp`, preserved identically to Regulation 22 for non-housing families and LCW/LCWRA).
  - Benefit Cap mean monthly loss `£346/mo` (DWP May 2026).

#### Outputs

- `table_2c_part_a_df` (`11` out-of-work archetypes, `£/mo` excluding housing and specialist tiers): Current UC cash, RP-1 Urban Cash (Arm 3B circular split vs. Arm 3C seasonal cash parity), Urban Direct Bills/Card/Pass, Urban Total Value and Delta (`+£212/mo` single `<25`; `+£126/mo` single `25+`; `-£20/mo` couple + 2 children ages 7 and 12; `+£229/mo` Benefit-Capped 3-child family), Rural Raw Cash and Total Value, and Urban Cash/Total with 10 Voluntary Hub Shifts (`+£150/mo`).
- `table_2c_part_b_df` (`4` in-work archetypes, `£/mo`): Net PAYE pay (`£1,763/mo` at `£24,500` NLW; `£2,213/mo` at `£32,000`), Status Quo vs. RP-1 Work Allowance, legacy local CTR (`£0/mo` across all 4 rows after `80%` cap and `20%` municipal taper) vs. RP-1 Central 100% Band C CTR (`£120`/`£160`), Status Quo UC award, RP-1 Net Entitlement, Net Monthly Gain (`+£517/mo` single FT NLW; `+£177/mo` couple+2 PRS at `£24.5k` and `£32k`; `+£140/mo` couple+2 homeowner), and Total Monthly Income.
- `evaluate_hub_reward_interaction()` standalone check (`PUB-003` Alex test: `£60` full disregard vs. `£27` earnings taper vs. `£0` pound-for-pound).

#### Method

1. **Exact period conversions (Part A):** Convert weekly Component 1 rates to monthly via `× 365 / 84`, annual Component 3/4 rates via `/ 12`, and Band C utilities via `band_c_annual × (0.55 + 0.45 × floor_m2 / mean_floor_m2) / 12`. Under Arm 3B, allocate `£200/yr/person` (`£16.67/mo`) of clothing as unrestricted circular cash and the remainder to the clothing card; under Arm 3C, pay 100% of clothing in cash (identical Total Value).
2. **In-work PAYE and unified taper (Part B):** Compute monthly net PAYE pay `net_pay = (gross - max(0, gross - £12,570) × 0.28) / 12`. Under Status Quo:
   $$\text{SQ\_UC} = \max\!\left(0,\; (\text{SQ\_core} + \text{SQ\_housing}) - 0.55 \max(0, \text{net\_pay} - \text{WA}_{\text{SQ}})\right)$$
   $$\text{SQ\_CTR} = \max\!\left(0,\; 0.80 \cdot \text{CTR} - 0.20 \max(0, \text{net\_pay} + \text{SQ\_UC} - \text{SQ\_core})\right)$$
   Under RP-1, integrate Band C Central CTR (`£120`/`£160`) and the `+£24/mo` caseload-mean 34th-percentile LHA uplift inside one `55%` taper above the Two-Tier Work Allowance (`£450`/`£710`) with zero stacking municipal taper:
   $$\text{RP1\_Ent} = \max\!\left(0,\; (\text{RP1\_core} + \text{RP1\_housing} + \text{CTR}) - 0.55 \max(0, \text{net\_pay} - \text{WA}_{\text{RP1}})\right)$$

#### Out of scope in this build

- Feeding the `55%` taper or Two-Tier Work Allowance (`£450`/`£710`) back into the macro 36-cell fiscal cost calculation (Sub-model 2 prices Components 1–4 at full out-of-work face value across all `6.70m` paid households and subtracts the already-tapered `£42.80bn` DWP ordinary allowance block).
- Continuous EMTR curves across earnings deciles or Scottish Income Tax bands (Part B uses England/Wales/NI `20%` basic rate PAYE).
- Household-level AHC poverty headcount microsimulation against UCLI/HBAI thresholds.

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/uc_living_standards.py`: `_build_monthly_entitlement_table_2c()` (L431–626) and `evaluate_hub_reward_interaction()` (L302–324).
- **Hardcoded Part A/B archetype constants:** `£200/yr/person` circular clothing cash split (L475), `prs_lha_uplift_mo = 24.0` (L578), illustrative PRS rents (`£750`/`£950`), Band C CTR bills (`£120`/`£160`), legacy CTR `80%` floor and `20%` taper, and archetype floor areas (`50` to `104 m²`).

---

### Sub-model 4: Essential appliances ICR (Component 6B)

#### Purpose

Separate non-repayable **Component 6A** Stage 1 48-hour Right-to-Repair technician call-outs and LCWRA/carer outright grants (`50%` of incidents, `PSCBD`) from **Component 6B** wholesale A-rated replacement white-goods Income-Contingent Repayment micro-loans (`50%` of incidents, `PSNI` / `F.4` financial asset), and simulate 20-year post-unemployment earnings transitions and `3.0%` HMRC RTI repayments above `£24,500` to determine expected PV recovery and cohort RAB charges for ONS ESA 2010 / MGDD (`>50%` `F.4`) classification.

#### Inputs

- **Policy levers (`config/policy_scenarios.yaml :: uc_levers`):**
  - Annual essential appliance failure/furnishing incidents: `754,560`/yr (`comp6_annual_appliance_incidents`, scaled by `caseload_scale`), split `50%` outright grant (`comp6_grant_share = 0.50`, `377,280` grants in Component 6A) and `50%` mixed ICR micro-loan (`377,280` loans in Component 6B).
  - Component 6A repair-vs-replace cost (`T19-03`): call-out `£109.00`, parts on success `£50.00`, direct installed replacement `£250.00`, repair success probability `40%` (break-even `54.5%`).
  - Component 6B loan terms: mean principal `£310.00` (`comp6_appliance_loan_mean_principal_gbp`), marginal PAYE rate `3.0%` (`comp6_appliance_icr_paye_rate`), 2026 threshold `£24,500` (`comp6_appliance_icr_threshold_gbp`, uprated by `real_awe_growth = 1.2%`/yr + `cpi = 2.0%`/yr), `20`-year write-off term (`comp6_appliance_icr_term_years`), `0.0%` nominal interest (`nominal_0pct` basis), `n_appliance_borrowers_sim = 10,000`.
- **Valuation discount curves (`src/delta_engine/accounting.py`):** HM Treasury `PES (2025) 09` `2.45%` nominal (primary budgeting), Green Book real STPR `3.0%` deflated by `2.0%` CPI (Economic CBA memo), and `2.2%` real gilt yield (memo).

#### Outputs

- **Component 6A (`PSCBD`):** `£0.094bn/yr` (`£94.3m`, displayed as `£0.1bn` in Table 2), computed from `377,280 × min(£279.00, £250.00) = £94.32m`.
- **Component 6B (`simulate_appliance_icr_cohort()`, `CohortICRResult`):**
  - Gross annual lending: `377,280 × £310 = £116.96m` (`£0.117bn`, displayed as `£0.1bn` in Table 2).
  - **Live Python (`N = 10,000`) valuation outputs:** Mean principal `£309.84`; `PES (2025) 09` PV recovery = **`44.42%`** (**`55.58%` RAB** → `£51.95m` `F.4` financial asset + `£65.01m` `D.99` PSNI transfer); Green Book STPR CBA memo PV recovery = `39.72%` (`60.28%` gap); gilt-financing PV recovery = `41.07%`; `40.35%` paying `£0`; `55.87%` write-off share; median clearance among full repayers = `4.0` years.
- Audited `T19-02` (`HH-04` grant vs. mixed arms) and `T19-03` (`HH-03` repair sensitivity) exact penny fixtures.

#### Method

1. **Component 6A repair-or-replace floor:** Evaluate `expected_immediate = £109 + 0.40 × £50 + 0.60 × £250 = £279.00`, take `min(£279.00, £250.00) = £250.00`, and multiply by `377,280` grant cases.
2. **Component 6B synthetic non-graduate earnings panel (`N = 10,000`, `rng_seed + 101 = 202702`):** Draw principals `clip(Normal(£310, £45), £150, £600)`. Generate permanent heterogeneity $u_i \sim \mathcal{N}(-0.5 \times 0.34^2, 0.34^2)$ and AR(1) shocks $e_{i,t} = 0.72 e_{i,t-1} + \varepsilon_{i,t}$ (`sigma_e = 0.18`). Set real annual earnings:
   $$E^{\text{real}}_{i,t} = £22,800 \cdot (1.008)^{t-1} \cdot \exp(u_i + e_{i,t}) \cdot \mathbb{1}\!\left[U_{i,t} < \text{clip}\!\left(\min(0.76, 0.38 + 0.11 t) \cdot \text{clip}(e^{0.35 u_i}, 0.45, 1.25),\; 0.08,\; 0.92\right)\right]$$
3. **Repayment and discounting via `icr_core.py :: simulate_icr_cohort()`:** Under `nominal_0pct`, inflate earnings and `£24,500 × (1.012)^(t-1)` thresholds by `(1.02)^t`, apply `3.0%` marginal PAYE deductions and `0.0%` nominal interest over `20` years with statutory write-off at Year 20, discount dated inflows at `2.45%` nominal PES, and partition `£116.96m` gross lending via `partition_loan_outlay_float()`.

#### Out of scope in this build

- In-code implementation of `RP-1` Table 4.1 Designs **`C1`** (`83%` PV / `17%` RAB with solvent probate estate recovery `>£10,000`) and **`C2`** (`72%` PV / `28%` RAB at `£20,000` 30-hour NLW threshold, `2.5%`, 15-year term), or an explicit recession-stress toggle (`-8pp` 5-year re-employment) inside `simulate_appliance_icr_cohort()`.
- Automatic ONS MGDD `<50%` reclassification trigger (turning `partitioned` into `full_expenditure` `D.9` when simulated PV recovery falls below `50%`).
- Sequencing deferrals when a Component 6B borrower simultaneously holds an undergraduate student loan or Pillar 3 mortgage bridge.

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/uc_living_standards.py`: `evaluate_hh04_asset_finance_arms()` (L224–275), `evaluate_repair_sensitivity_t19_03()` (L278–299), `simulate_appliance_icr_cohort()` (L332–395), and Component 6 aggregation (L994–1016); calls shared `icr_core.py :: simulate_icr_cohort()`.
- **Critical code-vs-manuscript discrepancy (MGDD `50%` threshold):** `RP-1` Table 4.1 (`§4.2`, `§8.5`) reports `57%` central PV recovery (`43%` RAB; `51%` stress floor) for Design `C3` across `N = 50,000` draws—strictly above the `50%` MGDD `F.4` boundary. Live `simulate_appliance_icr_cohort()` (`N = 10,000`), however, yields **`44.42%` PES PV recovery (`55.58%` RAB)**—`5.58pp` *below* the `50%` threshold—chiefly because hardcoded `base_wage` grows at `+0.8%/yr` real while the `£24,500` threshold uprates faster at `+1.2%/yr` real AWE (`real_awe_growth`), eroding real taxable excess earnings over the 20-year horizon. `partition_loan_outlay_float()` still partitions the `£116.96m` outlay into `£51.95m` `F.4` + `£65.01m` `D.99` without triggering `D.9` reclassification.

---

### Sub-model 5: Public accounts summary

#### Purpose

Assemble the steady-state Pillar 1 fiscal scorecard (`Table 2`), classify every flow under HM Treasury `CBG 2026–27` (`RDEL`, `CDEL`, `RAME`/`CAME`) and ONS ESA 2010 (`PSCBD`, `PSNI`, `F.4`, `D.99`), compute delivery administration overhead and the unbooked mechanical VAT memo line, enforce the Dual-Ledger Firewall (`£0.0bn` unverified credits in Ledger 1), and pass Pillar 1 arrays into `fiscal_reconciler.py` for 50-year UK consolidation alongside Pillars 2–4.

#### Inputs

- Component 1–7 gross and net totals, retained specialist tier (`£18.65bn`), `£42.80bn` replaced ordinary allowances, and `£26.20bn` UCHE from Sub-models 1, 2, and 4.
- Administration overhead rate `uc_admin_delivery_overhead_rate = 1.2%` applied strictly to pre-admin net marginal recurrent outlays (`£26.054bn × 0.012 = £0.313bn`).
- Mechanical VAT memo parameters (`vat_first_round_effective_rate = 11.5%`, `vat_financing_drag_haircut = 35%`, plus exact statutory VAT mix `2.65%` on the Lifecycle Child Consumables delta `£3.321bn`).
- Phasing profile in `fiscal_reconciler.py`: `uc_phase = [0.65, 0.85, 0.95, 1.00, ...]` across Years 1–50; Hub retrofit CapEx masked strictly to Years 1–4 (`£0.274bn/yr`, `£0.0bn` Year 5+).

#### Outputs

- **Steady-state Pillar 1 Totals (`UCLivingStandardsResult`, `Table 2`):**
  - Gross reformed recurrent outlay: **`£114.016bn`** vs. Status Quo matched comparator **`£87.650bn`** → **Net Marginal `PSCBD` = `+£26.366bn/yr`** (`+£26.4bn`).
  - **Net Marginal `PSNI` = `+£0.339bn/yr`** (`£0.274bn` Years 1–4 Hub CapEx + `£0.065bn` Component 6B `D.99` transfer; drops to `+£0.065bn` from Year 5 once Hub CapEx ends).
  - **`F.4` Financial Assets:** `£0.052bn/yr` (`£51.9m` Component 6B recoverable asset, PSNFL-neutral).
  - **Net Marginal `PSNB` (Years 1–4 steady equivalent):** **`+£26.705bn/yr`** (`PSCBD + PSNI`).
  - **Memo lines (never credited in Ledger 1):** Mechanical first-round VAT net of 35% financing drag = `-£1.780bn/yr` (`-£1.8bn`); Ledger 1 unverified prevention/HMO credit = **`£0.00bn`**; D041 three unaggregated non-monetised time-poverty streams (`d041_streams_df`).

#### Method

1. Sum net marginal recurrent outlays (`pre_admin_marginal = (Comp1 + Comp2_net + Comp3 + Comp4 - £42.80bn) + Comp5_marginal + Comp6A + Comp7A + DHSC = £26.054bn`), multiply by `0.012` for `£0.313bn` delivery administration, and confirm `gross_reformed_recurrent - £87.650bn == £26.366bn`.
2. Compute `net_marginal_psni = Comp7B (£0.274bn) + Comp6B_D99 (£0.065bn) = £0.339bn` and assert `PSCBD + PSNI == PSNB` across all 50 years inside `fiscal_reconciler.py`.
3. Compute the VAT memo applying `2.65%` statutory VAT mix to the `+£3.321bn` Lifecycle Child delta (`£31.913bn − £28.591bn`) and `11.5%` to the remaining `£23.045bn`, then applying the `35%` financing-drag haircut (`(£23.045bn × 0.115 + £3.321bn × 0.0265) × 0.65 = £1.780bn`).
4. Route Ledger 2 conditional prevention pathways (NHS, justice, labour hubs, child poverty, and Temporary Accommodation strictly capped `<= £2.93bn` MHCLG RO4) separately in `fiscal_reconciler.py` (`credited_in_ledger1_bn == 0.0`).

#### Out of scope in this build

- Explicit HM Treasury Green Book Optimism Bias multipliers on Component 7B Hub CapEx (`£0.274bn/yr`) or Pillar 1 administration (`£0.313bn/yr`), unlike Pillar 3's Table 5B schedule.
- Dynamic multi-year erosion of Managed Migration Transitional Protection (`£1.35bn/yr` held constant symmetrically on both sides across all 50 years).

#### Code notes (`v0.6.0`)

- Implemented in `src/delta_engine/uc_living_standards.py` (`L1055–1317`, `compute_d041_time_streams()` at L402–424) and `src/delta_engine/fiscal_reconciler.py` (L95–190, L350–460).
- **Minor D041 rounding drift:** `compute_d041_time_streams()` (L407–422) stores `high_scenario = 1_650.0` (household coping hours) and `central_scenario = 1.15` (MP casework hours), whereas `exporter.py` / Locked Table 7 displays `1,600` and `1.2` (`RP-1` Table 5.1).

---

## 4. Specification vs. current code (`v0.6.0`)

| Sub-model | Clean specification boundary | Current code layout (`v0.6.0`) | Hardcoded constants currently in Python (not YAML) |
|---|---|---|---|
| 1. Caseload and household baselines | Single YAML-driven 36-cell strata builder and zero-residual perimeter bridge | `HOUSEHOLD_ARCHETYPES`, `TENURE_SHARES`, `RUC_SHARES`, `build_uc_strata_matrix()` (L75–176), and Table 2A block (L1199–1268) in `uc_living_standards.py` | Archetype shares (`0.520`/`0.039`/`0.155`/`0.161`/`0.055`/`0.070`), floor areas (`50`–`96 m²`), `oecd_eh`, literal `6_700_000.0` and `5_350_000.0` in `_MEAN_CHILDREN_PER_FAMILY`, duplicate `TENURE_SHARES` and `RUC_SHARES` |
| 2. Essential baskets and heating energy costs | Standalone physical essentials & 19°C thermal module sharing one Ofgem tariff table across pillars | Inline inside `run_uc_living_standards()` (L686–1053) in `uc_living_standards.py`; separate hardcoded Ofgem Q4 2026 tariffs in `student_finance.py` (L715–718) | `occupancy = 0.92`, `dual_fuel_share = 0.82`, `gas_eff = 0.86`, `elec_cop = 1.45`, `baseload_elec_kwh = 2_850.0`, `0.07/°C`, floor-area weights `0.55`/`0.45`, second-adult transport multiplier `0.65`, SRS Bedroom Tax affected share `0.14` |
| 3. Benefit tapers, adequacy and household income changes | Microsimulation taper module feeding both household tables and macro expenditure | Standalone `_build_monthly_entitlement_table_2c()` (L431–626) and `evaluate_hub_reward_interaction()` (L302–324) in `uc_living_standards.py` | Circular clothing cash split (`£200/yr/person`), `prs_lha_uplift_mo = 24.0`, PRS rents (`£750`/`£950`), Band C CTR (`£120`/`£160`), legacy CTR `80%` floor and `20%` taper, Part A archetype floor areas (`50`–`104 m²`) |
| 4. Essential appliances ICR (Component 6B) | Multi-design (`C1`–`C3`) ICR cohort module with explicit MGDD `50%` guard and stress toggle | `simulate_appliance_icr_cohort()` (L332–395), `evaluate_hh04_asset_finance_arms()` (L224), `evaluate_repair_sensitivity_t19_03()` (L278), calling `icr_core.py :: simulate_icr_cohort()` | Principal SD `45.0` clipped `[150, 600]`, `base_wage = 22_800`, wage growth `+0.8%/yr`, `u_i` SD `0.34`, AR(1) `rho = 0.72` / `sigma_e = 0.18`, `emp_prob = min(0.76, 0.38 + 0.11*t)`, `indiv_emp_scale` clips `[0.45, 1.25]`, RNG offset `+101` |
| 5. Public accounts summary | Separate Pillar 1 CBG/ONS aggregator and reconciler interface | End of `run_uc_living_standards()` (L1055–1317) + `compute_d041_time_streams()` (L402–424) + `fiscal_reconciler.py` (L95–190) | `uc_phase` (`0.65`, `0.85`, `0.95`, `1.00`) in `fiscal_reconciler.py` (L95); D041 time-stream constants (`420`/`980`/`1650`, `1.2`/`3.5`/`6.8`, `0.45`/`1.15`/`2.10`) |

### Why pragmatic build choices were made

- **36-cell aggregate matrix anchored to the `£87.65bn` DWP perimeter instead of FRS/HBAI microdata:** Restricted DWP Family Resources Survey microdata require UK Data Service licensing and cannot be bundled inside an open repository. Anchoring 36 cells to published August 2026 DWP UC marginals and EHS `2024–25` tenure-EPC vectors keeps the pipeline 100% open and reproducible with `£0.00bn` unallocated DWP perimeter residual, while Table 2C Parts A and B test exact statutory PAYE and `55%` taper arithmetic on worked archetypes.
- **Shared `icr_core.py` cash-flow loop for Component 6B:** Routing `simulate_appliance_icr_cohort()` through `icr_core.py :: simulate_icr_cohort()` enforces Project DELTA's zero-circular-recovery rule (no hardcoded recovery draws) and guarantees identical PES `2.45%` / Green Book STPR discounting logic across Pillars 1 and 2.

---

## 5. Data sources

| Dataset / Circular | Publisher | Vintage | Used in sub-model(s) | Notes and caveats |
|---|---|---|---|---|
| Universal Credit Quarterly Statistics (29 Apr 2013 to 13 Aug 2026) | DWP | 17 Nov 2026 | 1, Table 7A | GB caseload (`7.2m` total / `6.7m` paid, `93%`), `8.4m` people (`51.4%` No Work Requirements; `37.6%` in employment in Jul 2026), `44.1%` paid households with children, `£1,090/mo` mean payment (`£87.636bn` annualised). |
| Universal Credit Deductions Statistics (Sep 2025 to Aug 2026) | DWP | 17 Nov 2026 | 1, 4, Table 7A | `3.3m` households (`47%`) with active deductions, `£53/mo` mean, `21%` at `15%` Fair Repayment cap, `32%` repaying Advances (`£34/mo` mean), `23%` Government debts (`£42/mo`), `11%` third-party debts (`£38/mo`). |
| Universal Credit Low Income (UCLI) Statistics (May 2025 to May 2026) | DWP | 17 Nov 2026 | 3, Table 7B | Official Statistics in Development: `6,592,162` people (`48.1%`), `3,776,296` adults (`47.9%`), and `2,815,866` children (`48.3%`) in relative AHC low income post-April 2026 uprating & 2CL repeal; UK AHC lines `£400/wk` rel / `£395/wk` abs; AHC equivalisation `0.58` / `0.42` / `0.42` / `0.20`. |
| Benefit Expenditure and Caseload Tables (Spring Forecast 2026) & OBR Oct 2026 | DWP / OBR | Mar / Oct 2026 | 1, 5 | Locks the `£87.65bn` zero-residual GB UC perimeter across 6 statutory elements (`£42.80bn` ordinary, `£26.20bn` UCHE, `£18.65bn` specialist) and `£87.95bn` OBR Oct 2026 memo. |
| Benefit Cap Statistics to May 2026 | DWP | 22 Sep 2026 | 1, 3 | Frozen `£22,020/yr` outside-London cap and `£346/mo` mean monthly cap loss across `160,000` capped UC households (used in Table 2C Part A row 11). |
| English Housing Survey (`2024–25`, Ch. 2 Energy Efficiency) | MHCLG | 29 Jan 2026 | 2 | Tenure-specific EPC distributions (`SRS` `74%` A–C, `PRS` `51%` A–C / `49%` D–G, `Owner/No-HE` `53%` A–C); A–B split `10%/90%` and F–G split `70%/30%`. |
| Energy Price Cap Unit Rates and Standing Charges (Q4 2026 & Q1 2027) | Ofgem | Nov 2026 | 2, Table 7C | Direct Debit Q4 2026 (`26.32p/kWh` elec, `54.83p/day`; `7.97p/kWh` gas, `29.68p/day`) and Q1 2027 (`32.69p/kWh` elec, `54.77p/day`; `10.96p/kWh` gas, `29.65p/day`; `£2,166/yr` `+26%` cap; `0%` VAT on electricity Oct 2026–Jun 2027). |
| Rural Urban Classification (`RUC21`) & LCFS | ONS | 2024–2026 | 1, 2 | `88.0%` Urban / `12.0%` Rural geography split and `0.50` second-adult consumables weight in Component 1. |
| Minimum Income Standard (`MIS 2026`), Ofwat, Ofcom & DfT | JRF / CRSP / Regulators | 2026 | 2 | Benchmarks `£60/wk` single adult basket, Lifecycle child consumables bands, `£490/yr` water, `£312/yr` social broadband/mobile, and `£1,080`/`£1,680` transport packages. |
| `PES (2025) 09` Discount Rates, `CBG 2026–27`, Green Book & ESA 2010 / MGDD | HM Treasury / ONS / Eurostat | 2022–2026 | 4, 5 | `2.45%` nominal FReM financial discount rate, `3.0%`/`2.5%` real STPR CBA memo, `CBG 2026–27` controls, and MGDD Part II Ch. 2.4 `>50%` expected PV recovery rule for `F.4` financial assets. |

---

## 6. Key assumptions and sensitivities

| Assumption | Sub-model | Approximate effect | Basis (`[A]`–`[E]`) | Notes / when to revisit |
|---|---|---|---|---|
| Ofgem domestic energy tariffs (`£0.2450/kWh` elec, `£0.0620/kWh` gas in `baselines_2026.yaml`) | 2 | Very large: repricing to **Ofgem Q4 2026** adds **`+£1.12bn`** to Comp 2 Net (`+£1.14bn` Net PSCBD); repricing to **Ofgem Q1 2027** adds **`+£3.78bn`** (`+£3.82bn` Net PSCBD, `1.9×` RP-1's `+20%` stress test) | `[B]` | Highest-priority refresh for `v0.7.0` (`student_finance.py` already uses Q4 2026). Revisit once Q2 2027 Ofgem cap and DESNZ/CCS 24-month wholesale hedging corridor are known. |
| Component 1 weekly basket (`£60.00/wk` adult + Lifecycle Child Schedule `£36`/`£27`/`£39`) | 2 | High: `+10%` High-Basket sensitivity (`£66.00/wk` adult) adds `+£3.19bn/yr` (`£35.10bn` Comp 1) | `[D]` | Tested explicitly in `tests/test_v060_upgrade.py`; gated on the remaining `£2.70bn` Optional IHT Reserve. |
| Static face-value pricing of Components 1–4 across `6.70m` paid households (no macro taper haircut) | 1, 2, 3 | Moderate to high (conservative bias on out-of-work cost vs. uncertain in-work taper absorption across `500k` nil-award households: `+£0.6bn` to `+£1.4bn`) | `[C]` | Macro expenditure replaces `£42.80bn` DWP ordinary allowances directly; `include_nil_award_households = True` (`7.20m`) provides an upper-bound scale test. |
| CCS bulk-procurement energy discount (`10.5%`, multiplier `0.895`) and PRS landlord clawback (`50%` realisation = `£0.13bn`) | 2 | Moderate: `5.0%` CCS discount adds `+£0.6bn/yr`; `0%` (retail cash parity) adds `+£1.15bn/yr`; disabling PRS penalty adds `+£0.13bn/yr` | `[C]` / `[D]` | Breaks even against unrestricted retail cash at `2.0%–3.0%` net discount. |
| Component 6B non-graduate earnings growth (`+0.8%/yr` real) vs. threshold uprating (`+1.2%/yr` real AWE) | 4 | Decisive for ONS classification: live Python gives **`44.42%` PES PV recovery** (failing the `50%` MGDD `F.4` boundary), whereas `RP-1` Table 4.1 Design `C3` reports `57%` central / `51%` recession stress (only `1pp` margin above `50%`) | `[C]` / `[D]` | Even if reclassified as `D.9` grant, incremental PSNI impact is small (`+£52m/yr`), but the code-vs-manuscript discrepancy must be reconciled in `v0.7.0`. |
| Component 6A repair success probability (`40%` vs. `54.5%` break-even) | 4 | Low (`£0.094bn` total Comp 6A; `min(£279, £250)` caps unit cost at `£250`) | `[C]` | Evaluated verbatim via `T19-03` repair sensitivity helper. |
| Component 7A voluntary Hub take-up (`1.35m` participants × `96` sessions/yr) & full UC disregard | 2, 3 | Moderate (`£1.94bn` rewards; `-25%` to `+35%` shifts PSCBD by `-£0.6bn` to `+£0.9bn`; switching to `earnings_taper` cuts net cost by `55%`) | `[D]` | Full disregard is tested explicitly in `test_parameter_transmission.py`. |
| Delivery administration overhead (`1.2%` of pre-admin marginal recurrent = `£0.313bn/yr`) | 5 | Low on headline total (`1.2%`), but carries no Green Book `+20%`/`+41%` Optimism Bias schedule | `[C]` | Consider adding explicit Green Book OB bands matching Pillar 3 Table 5B in `v0.7.0`. |

---

## 7. Checks and reference outputs

Automated verification is maintained under `tests/` and run with `pytest` (`73/73` repo-wide checks passing at `Model v0.6.0`):

- **v0.6.0 Lifecycle Child Schedule, Work Allowance & Table 2C (`tests/test_v060_upgrade.py`):** Verifies child age-band shares sum to `1.000` across `5,350,000` children (`770,400` / `2,439,600` / `2,140,000`), exact band outlays (`£1.446bn` / `£3.435bn` / `£4.352bn` → `£9.233bn` child + `£22.680bn` adult = `£31.913bn`), uniform `+10%` High-Basket scaling (`+£3.191bn`), statutory child VAT rate `<4%` (`2.65%`), Two-Tier Work Allowance (`£450`/`£710`), and exact delivery neutrality across all 11 Part A and 4 Part B rows of Locked Table 2C.
- **Zero-residual perimeter, strata conservation & ONS 3-way switch (`tests/test_accounting_identities.py`):** Verifies the `£87.65bn` DWP perimeter bridge reconciles with `£0.00bn` residual (`Table 2A`), `Table 2B` Component 4 sums to `£9.48bn` (`2,935,652` passes; `£9.36bn` 5–15 sensitivity), all 36 strata cells and EHS tenure EPC vectors conserve unity, `PSCBD + PSNI == PSNB` across all 50 years, Component 6B PSNI rises strictly monotonically across `full_loan < partitioned < full_expenditure`, and Ledger 2 High TA stays strictly capped `<= £2.93bn`.
- **Parameter transmission & T19 penny parity (`tests/test_parameter_transmission.py`, `tests/test_t19_regression.py`):** Verifies monotonic transmission of basket size, nil-award toggle, `+20%` energy tariff shock, procurement discount, PRS penalty toggle, Hub reward/cap/disregard/fare levers, and exact penny parity on `T19-01` historical reconciliation, `T19-02` `HH-04` grant vs. mixed arms, and `T19-03` `HH-03` repair sensitivity (`54.5%` break-even).

### Reference outputs (`Model v0.6.0`)

All macro figures below come directly from `outputs/locked_tables/DELTA_v0.6.0_PortfolioAPlus_Locked_Tables.md` (`Table 2`) and live `run_uc_living_standards()` (`6.70m` paid GB UC households, constant 2026 prices).

| Pillar 1 Line Item (Steady-State Annual) | Reformed Gross (£bn) | Status Quo Matched (£bn) | Net Marginal (£bn) | Control / Aggregate |
|---|---:|---:|---:|---|
| Comp 1: Food, Care and Cleaning (Lifecycle Child Schedule) | 31.91 | 0.00 | +31.91 | PSCBD (RDEL/AME) |
| Comp 2: 19°C EHS Tenure-EPC Utilities and Digital (net £0.13bn PRS penalty) | 15.16 | 0.00 | +15.16 | PSCBD |
| Comp 3: Hybrid Circular Clothing | 6.08 | 0.00 | +6.08 | PSCBD |
| Comp 4: RUC21 Transport and Filtered 5–18 Bus Passes (2.94m passes) | 9.48 | 0.00 | +9.48 | PSCBD |
| Less: Matched Status Quo Ordinary UC Allowances Replaced | 0.00 | 42.80 | -42.80 | PSCBD |
| Comp 5: Housing Security (£26.20bn UCHE + £3.35bn LHA, Bedroom Tax, CTR, Deposits) | 29.55 | 26.20 | +3.35 | PSCBD |
| Comp 6A: Essential Appliance Grants (377k grants, Right-to-Repair / LCWRA) | 0.09 | 0.00 | +0.09 | PSCBD (RDEL) |
| Comp 6B: Appliance ICR Micro-Loan (377k loans, £0.117bn gross -> £0.052bn F.4 + £0.065bn D.99) | 0.12 | 0.00 | +0.07 | PSNI (CAME D.99) |
| Comp 7A: Voluntary Employment Hubs + Residual Hub Travel (£0.12bn) | 2.28 | 0.00 | +2.28 | PSCBD |
| Comp 7B: Hub Estate Retrofit CapEx (Years 1–4 only) | 0.27 | 0.00 | +0.27 | PSNI (CDEL) |
| DHSC Pharmacy First and Maternity Passporting | 0.50 | 0.00 | +0.50 | PSCBD |
| Retained Specialist and Eroding Protection (LCWRA, Carer, DC, CC, TP) | 18.65 | 18.65 | 0.00 | PSCBD |
| Delivery Administration Overhead (1.2% of pre-admin marginal recurrent) | 0.31 | 0.00 | +0.31 | PSCBD (RDEL) |
| **Total Pillar 1 Steady-State (PSCBD / PSNI / PSNB)** | **114.41** | **87.65** | **+26.37 / +0.34 / +26.71** | **+£26.7bn PSNB** |

*Component 6B actuarial audit (`uc_living_standards.py` vs. `RP-1` Table 4.1):*

| Component 6B Specification | Source | Mean Principal (£) | PES FReM PV Recovery (%) | Cohort RAB (%) | MGDD `>50%` F.4 Status |
|---|---|---:|---:|---:|---|
| Live Python `simulate_appliance_icr_cohort()` (`N = 10,000`, 20-yr, `3.0%` > `£24.5k`, `0%` nom.) | `uc_living_standards.py` (L332) | 310 | 44.42 | 55.58 | **Below 50% (-5.58pp)** *(partitioned in code without D.9 guard)* |
| `RP-1` Table 4.1 Design C3 Central (20-yr, `3.0%` > `£24.5k` NLW, `N = 50,000`) | `RP-1.md` §4.2 | 310 | 57.0 (51.0 stress) | 43.0 (49.0 stress) | Passes `>50%` F.4 (`+1pp` margin in stress) |
| `RP-1` Table 4.1 Design C2 Sensitivity (`£20k` 30h-NLW, `2.5%`, 15-yr) | `RP-1.md` §4.2 | 310 | 72.0 | 28.0 | Passes `>50%` F.4 *(not coded in Python)* |
| `RP-1` Table 4.1 Design C1 Sensitivity (`£24.5k`, `3.0%` + Probate `>£10k`) | `RP-1.md` §4.2 | 310 | 83.0 | 17.0 | Passes `>50%` F.4 *(not coded in Python)* |

### External 2026 empirical benchmarks

Official 2026 external benchmarks were fetched via `scripts/check_uc_model_fit.py` into `data/external_benchmarks/raw/` (gitignored, downloaded `2026-12-28`, all 9 official files returning `HTTP 200`), with the 23-row extracted summary saved to `data/external_benchmarks/uc_model_fit_summary_v0.6.0.csv`.

#### Table 7A — Caseload, household mix and deductions vs. DWP Universal Credit Statistics (Aug 2026, `17 Nov 2026`)

*Basis:* DWP *Universal Credit Quarterly Statistics (29 April 2013 to 13 August 2026)* and *Universal Credit Deductions Statistics (September 2025 to August 2026)* (`Table_1`–`Table_4` supplementary ODS, Great Britain).

| Benchmark Metric | Model v0.6.0 | DWP August 2026 Official | Difference or Context | Alignment Note |
|---|---:|---:|---:|---|
| GB UC Total Households / Paid Households | 7.20m / 6.70m (lead) | 7.2m / 6.7m (93% paid) | 0.0m | Exact match (`8.4m` people; `4.3m` / `51.4%` in No Work Requirements; `3.1m` / `37.6%` in employment in Jul 2026) |
| Paid UC Households With Dependent Children | 44.1% (2,954,700) | 44.1% | 0.0 pp | Exact match (`31.6%` lone parent + `12.5%` couple with children; `5,350,000` children) |
| Annualised GB UC Spending Perimeter | £87.65bn (`£87.95bn` OBR Oct memo) | £1,090/mo mean (`£87.636bn` run-rate) | +£0.014bn (+0.02%) | Exact zero-residual 6-element bridge in Table 2A |
| Households With Active Monthly Deductions | 0% under RP-1 (`15%` cap in baseline) | 3,300,000 (47%); mean £53/mo | 21% at 15% cap; ~£2.10bn/yr | Direct operational benchmark for RP-1's 0% in-benefit deduction freeze |
| Advance-Debt Deductions (incl. Budgeting Advances) | Replaced by T+48h grant & Comp 6B ICR | 32% of UC HHs; mean £34/mo | Gov debts 23% (£42); TPD 11% (£38) | Confirms advances are the single largest deduction source, motivating post-employment `>£24,500` Component 6B recovery |

#### Table 7B — Post-April 2026 low-income prevalence and equivalisation vs. DWP UCLI Statistics (May 2026, `17 Nov 2026`)

*Basis:* DWP *Universal Credit Low Income (UCLI) Statistics: May 2025 to May 2026* (`ucli-nov26-publication-tables-ods.ods` sheets `1`, `3`, `5`, `7`, `9` plus BIM HTML, Great Britain, after April 2026 uprating and two-child limit repeal).

| Benchmark Metric (Great Britain, May 2026) | Model v0.6.0 Context | DWP UCLI May 2026 (vs. Feb 2026) | Change Post-Apr 2026 | Equivalisation and Scope Note |
|---|---:|---:|---:|---|
| People in UC Families in Relative AHC Low Income | 36-cell macro model (no person-level poverty microsim) | 6,592,162 (48.1%) vs. 7,334,592 (53.6%) | -742,430 (-5.5 pp) | Absolute AHC low income = `6,423,077` (`46.9%`); UK AHC lines `£400/wk` (`£1,737/mo`) rel / `£395/wk` (`£1,715/mo`) abs |
| Adults in UC Families in Relative AHC Low Income | 7.80m paid adults in model strata | 3,776,296 (47.9%) vs. 4,044,250 (51.4%) | -267,954 (-3.5 pp) | UCLI covers all UC families (`7.2m` HHs incl. nil-award working families) |
| Children in UC Families in Relative AHC Low Income | 5,350,000 paid dependent children | 2,815,866 (48.3%) vs. 3,290,342 (56.6%) | -474,476 (-8.3 pp) | Under-16s: `2,082,193` (`44.5%` of UC under-16s; `17.5%` of all GB under-16s, down from `21.0%`) |
| AHC Equivalisation Scale vs. RP-1 Weights | Comp 1: `1.00` / `0.50` 2nd adult; Lifecycle children (`0.60`/`0.45`/`0.65` of `£60`) | HBAI/UCLI AHC: `0.58` 1st adult, `0.42` 2nd adult (`0.72×`), `0.42` child 14+ (`0.72×`), `0.20` child <14 (`0.34×`) | Higher under-14 child weight; lower 2nd-adult weight | May 2026 relative AHC line = `£1,007/mo` single (`0.58`) & `£2,432/mo` couple+2 under-14 (`1.40`): RP-1 FT NLW Table 2C Part B AHC incomes (`£1,712/mo` single; `£2,456/mo` couple+2) clear both lines (Status Quo couple+2 fell `£129/mo` short) |

#### Table 7C — Energy tariff and 19°C heating-cost sensitivity vs. Ofgem Q4 2026 and Q1 2027

*Basis:* Ofgem *Energy Price Cap Unit Rates and Standing Charges* (GB Direct Debit averages, `1 Oct – 31 Dec 2026` and `1 Jan – 31 Mar 2027`; `£2,166/yr` Q1 2027 typical cap, `+26%` vs. Q4 2026; `5%` VAT on gas and `0%` VAT on electricity from 1 Oct 2026 to 30 Jun 2027), tested live through `run_uc_living_standards()` holding all other parameters fixed.

| Tariff Regime | Elec Unit (£/kWh) | Elec SC (£/yr) | Gas Unit (£/kWh) | Gas SC (£/yr) | Band C Annual Bill (£/yr) | Comp 2 Net Outlay (£bn) | PRS Clawback (£m) | Pillar 1 Net PSCBD (£bn) | Delta vs. Model YAML (£bn) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Model v0.6.0 (`config/baselines_2026.yaml`) | 0.2450 | 202.30 | 0.0620 | 108.33 | 2,174 | 15.16 | 125.4 | 26.37 | 0.00 |
| Ofgem Q4 2026 (`= student_finance.py` L715–718) | 0.2632 | 200.13 | 0.0797 | 108.33 | 2,322 | 16.28 | 152.3 | 27.50 | +1.14 (+1.12 Comp 2) |
| Ofgem Q1 2027 (`1 Jan – 31 Mar 2027`, `+26%` cap) | 0.3269 | 199.91 | 0.1096 | 108.22 | 2,682 | 18.94 | 203.2 | 30.19 | +3.82 (+3.78 Comp 2) |

#### Fit assessment: what aligns closely and where the model diverges

- **DWP August 2026 caseload, family mix, and spending perimeter match with zero drift:** Paid households (`6.70m`), total households (`7.20m`), share with children (`44.1%`), and implied annualised UC expenditure (`£87.636bn` vs. `£87.65bn` DWP perimeter) align within `0.02%`. DWP Deductions (`47%` / `3.3m` households at `£53/mo`; `32%` repaying Advances at `£34/mo`) and UCLI May 2026 (`6.59m` / `48.1%` people and `2.82m` / `48.3%` children still in relative AHC low income even after the `-8.3pp` two-child limit repeal drop) closely corroborate the baseline diagnosis in `RP-1`.
- **Material energy-tariff exposure and cross-pillar rate mismatch:** `config/baselines_2026.yaml` prices Component 2 at earlier-2026 tariffs (`24.50p` elec / `6.20p` gas), whereas `student_finance.py` already hardcodes **Ofgem Q4 2026** (`26.32p` / `7.97p`). Simply updating Pillar 1 to Q4 2026 raises Pillar 1 Net PSCBD by **`+£1.14bn/yr`** (exceeding Portfolio A+'s `£0.83bn` Year 5 surplus by `£0.31bn`), and applying **Ofgem Q1 2027** (`32.69p` / `10.96p`) adds **`+£3.82bn/yr`**—nearly double `RP-1 Table 8.1`'s `+20%` (`+£2.0bn`) energy macro stress test—exceeding Portfolio A+'s `£0.83bn` surplus and the entire `£2.70bn` Optional IHT Reserve combined if Q1 2027 rates persisted across a full year without wholesale hedging or an energy cap.
- **Component 6B MGDD `50%` code-vs-manuscript divergence:** Live `simulate_appliance_icr_cohort()` outputs **`44.42%` PES PV recovery (`55.58%` RAB)**—below the `50%` Eurostat/ONS MGDD `F.4` threshold and `12.58pp` below `RP-1` Table 4.1's `57%` Design `C3` headline—because hardcoded `base_wage` grows slower (`+0.8%/yr`) than threshold uprating (`+1.2%/yr`), and Designs `C1`/`C2` are not coded in Python.
- **Macro work-allowance non-transmission and `oecd_eh` docstring mismatch:** Table 2C Part B models the Two-Tier Work Allowance (`£450`/`£710`) and unified `55%` taper cleanly on 4 worked archetypes, but the macro fiscal engine does not taper Components 1–4 across an earnings distribution; separately, Component 2 scales by dwelling floor area rather than `oecd_eh` as claimed in the module docstring.

#### Like-for-like caveats

- **UCLI is Official Statistics in Development with owner-occupier housing excluded:** DWP UCLI does not yet impute mortgage interest payments for owner-occupiers (`~36%` of UC households with no housing element), and uses all UC families (`7.2m` HHs) rather than paid households only (`6.7m`).
- **Ofgem Q1 2027 is a winter single-quarter price cap:** Applying Q1 2027's `32.69p`/`10.96p` rates across a full 12-month year tests a sustained peak-rate counterfactual; in practice, Ofgem resets quarterly, electricity carries `0%` VAT through June 2027, and DESNZ/CCS 24-month rolling wholesale hedging would smooth short-term spikes.
- **Deductions proportions use all UC households (`7.2m`) as denominator:** DWP's `47%` (`3.3m`) and `32%` Advance-deduction shares cover all UC households including nil-award claims, whereas `RP-1` Component 6B targets `~377k` annual non-LCWRA appliance replacement loans among `6.70m` paid households.

---

## 8. Known gaps and where to pick this up

Work stopped at `Model v0.6.0` (December 2026) once the Lifecycle Child Consumables Schedule, Two-Tier Work Allowance, Locked Table 2C, and `73/73` `pytest` checks were green. Recommended next steps are grouped by scope:

### Code organisation (`v0.7.0`)

- **Unify Ofgem energy tariffs into one YAML block shared across Pillars 1 and 2:** Remove the hardcoded Q4 2026 tariffs in `student_finance.py` (L715–718), add explicit quarterly/annual tariff profiles (`baseline_2026`, `ofgem_q4_2026`, `ofgem_q1_2027`) in `config/baselines_2026.yaml`, and add an automatic tariff-parity test across `uc_living_standards.py` and `student_finance.py`.
- **Reconcile Component 6B (`simulate_appliance_icr_cohort()`) with `RP-1` Table 4.1 (`C1`–`C3`) and add an MGDD `50%` guard:** Review whether `base_wage` real growth (`+0.8%/yr`) should align with `real_awe_growth` (`+1.2%/yr`), implement switchable Designs `C1` (probate `>£10k`), `C2` (`£20,000` / `2.5%` / 15-yr), and `C3` (`£24,500` / `3.0%` / 20-yr) with a recession-stress toggle (`-8pp` re-employment), and enforce an automatic MGDD `<50%` reclassification warning/switch to `D.9` expenditure whenever PES PV recovery drops below `50.0%`.
- **Externalise hardcoded constants in `uc_living_standards.py` into YAML:** Move `HOUSEHOLD_ARCHETYPES`, Component 2 physics scalars (`0.92`, `0.82`, `0.86`, `1.45`, `2_850 kWh`, `0.55`/`0.45`), Component 4 second-adult weight (`0.65`), Component 5 SRS Bedroom Tax share (`0.14`), Component 6B earnings parameters, and Table 2C archetype constants (`£200` clothing split, `£24` LHA uplift, Band C CTR `£120`/`£160`) into YAML; fix the stale `oecd_eh` Component 2 docstring note and the minor D041 `1,650`/`1,600` rounding drift.

### Modelling additions (`v0.7.0`+)

- **Q1 2027 energy tariff refresh and DESNZ/CCS hedging corridor:** Refresh the Pillar 1 baseline once Q2 2027 Ofgem rates publish and model an explicit multi-quarter CCS hedging / fiscal-stabiliser corridor for `±30%`–`+75%` gas price shocks.
- **In-work earnings distribution and cross-pillar EMTR integration:** Replace the static face-value Component 1–4 aggregation with an earnings-stratified in-work taper layer so `work_allowance_standard_monthly_gbp` (`£450`/`£710`) and `taper_rate` (`55%`) transmit dynamically to macro `PSCBD`, and link working UC earners directly with Pillar 2 student-loan (`9%`) and Pillar 3 mortgage-ICR (`2%`/`3%`/`6%`) repayments (including Component 6B deferral inside the `11%` combined ICR stacking cap).
- **Regional Heating Degree Days and HBAI March 2027 refresh:** Add regional climate/HDD bands to Component 2 and benchmark Pillar 1 post-reform AHC adequacy directly against DWP's March 2027 annual HBAI back-series and quarterly UCLI updates (including imputed owner-occupier housing costs once added by DWP).
