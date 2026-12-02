# Settlement-006 Operations, Least-Displacement Allocator v4, Closure Trade & Longevity Report — `settlement-006`

> **AI-assisted personal hobby and learning prototype (agent-run analysis; owner review pending).**
> All weekly task hours, performer capacities, humanoid skill gaps, counterfactual `CAP-INC` replays,
> dual `settlement-002` crosschecks, energy/thermal overlays, 6-habitat electrical bus closure,
> deep-space radiator & O2 closure trades, and longevity `evidence_depth` / `owner_review_status`
> annotations are synthetic and illustrative.
> `BG-001..015` remain **UNRESOLVED**, `sustainability` remains **`not_assessed`**,
> `physical_flight_ready` remains **`false`**, `habitability_assessed` remains **`false`**,
> `sterile_fluid_path` remains **`false`**, and all hardware remains **R0 / simulation-only**
> (`physical_operation_authorized=false`). No flight, clinical, wet-lab protocol, therapeutic,
> habitation, life-support, agronomic, electrical, nuclear, fabrication, or construction readiness is claimed.

## Scenario & Input Provenance

- **Schema:** `settlement-operations-allocation/4`
- **Scenario ID:** `settlement-006` (`horizon: week`)
- **Primary tie-break policy:** `prefer_non_humanoid_stationary_first` (legacy comparison: `standard`)
- **Scenario SHA-256:** `ede4fbba0218b1fc2a05c4cf329e0730f952c81094161a45395d13ed16e92ff8`
- **Base scenario (`settlement-005`) SHA-256:** `0be359efe13d7fd471f9e825d8a384507638dda0080895e984ff94ad61611217` (allocation: `9fb0aadcd290c60f155ef4da096dcb9b797b63fb6bf743c3ead6e6d26f18d178`)
- **Base balance (`settlement-002`) SHA-256:** `4fe6768685526a8d5005e8c58a54e7e8ad267840a3a6e5f7844d7a89258eb736` (read-only, unmodified)
- **Frozen deep-space ledgers (`deep-space-ship-ledgers/2`) SHA-256:** `a454387f3a9640b0a123eab80d4943db8b4a233a339245838b4953b2645945d9` (read-only, unmodified)
- **Phase-1 deep-space closure (`deep-space-radiator-o2-closure/1`) SHA-256:** `b1bf34a7712a2a0507f8b34c53a48408ff60173cffa70f97eca0225ade607fa6` (110129 bytes, read-only)
- **Phase-1 habitat bus closure (`habitat-bus-closure-study/1`) SHA-256:** `56b808f8bb82fdecefa9cb1d95e271379a0da8b214777a9e7b1ae2253742a9a6` (35029 bytes, read-only)
- **Active contributions validated:** 14 (retired repos pinned read-only: 6; live dependencies: 83; dangling retired-repo dependencies: 0)
- **Sites:** 9 | **Task definitions:** 77 | **Expanded `(task, site)` units:** 283
- **Capabilities:** 31 | **Longevity links:** 39
- **Total weekly demand:** `722.902354` h/wk (automated: `352.402354` h/wk, crew: `370.5` h/wk [`<= S2`: `219.5`, `S3` floor: `151`], unallocated: `0` h/wk, automation fraction: `0.487483`)

## Per-Site Baseline Allocation Summary (`baseline_r0`, `prefer_non_humanoid_stationary_first`)

| Site | Tier | Units | Demand (h/wk) | Automated (h/wk) | Crew (h/wk) | `<= S2` Crew | `S3` Floor | Unalloc | Auto Frac | Frozen `s002` | Adjusted 14-Repo `s002` |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `earth-subsurface` | `priority_integrated` | 43 | 120.948568 | 59.948568 | 61 | 39.5 | 21.5 | 0 | 0.495653 | `within_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `moon-subsurface` | `priority_integrated` | 33 | 92.236927 | 35.736927 | 56.5 | 36 | 20.5 | 0 | 0.387447 | `within_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `mars-subsurface` | `priority_integrated` | 35 | 96.049548 | 39.049548 | 57 | 36 | 21 | 0 | 0.406556 | `within_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `earth-underwater` | `comparative_exploration` | 33 | 82.5012 | 35.0012 | 47.5 | 27 | 20.5 | 0 | 0.424251 | `within_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `orbital-station` | `comparative_exploration` | 37 | 82.564275 | 39.064275 | 43.5 | 22.5 | 21 | 0 | 0.473138 | `exceeds_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `satellite-platform` | `comparative_exploration` | 2 | 4 | 4 | 0 | 0 | 0 | 0 | 1 | `within_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `sky-island` | `comparative_exploration` | 40 | 95.882218 | 48.382218 | 47.5 | 26 | 21.5 | 0 | 0.504601 | `within_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `earth-surface-rural-florida` | `terrestrial_field_site` | 29 | 89.769618 | 61.769618 | 28 | 17.5 | 10.5 | 0 | 0.68809 | `no_baseline` | `no_baseline` |
| `deep-space-ship` | `comparative_transit_ledger` | 31 | 58.95 | 29.45 | 29.5 | 15 | 14.5 | 0 | 0.499576 | `no_baseline` | `no_baseline` |

### Weekly Hours by Performer Class (`baseline_r0`, Stationary-First Primary)

| Site | `crew` | `humanoid` | `drone` | `construction_equipment` | `fabrication_bay` | `software_agent` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `earth-subsurface` | 61 | 11 | 3 | 0 | 22.698568 | 23.25 |
| `moon-subsurface` | 56.5 | 11 | 0 | 0 | 5.986927 | 18.75 |
| `mars-subsurface` | 57 | 11 | 0 | 0 | 5.799548 | 22.25 |
| `earth-underwater` | 47.5 | 11 | 0 | 0 | 5.2512 | 18.75 |
| `orbital-station` | 43.5 | 14 | 0 | 0 | 3.814275 | 21.25 |
| `satellite-platform` | 0 | 4 | 0 | 0 | 0 | 0 |
| `sky-island` | 47.5 | 11 | 3 | 0 | 11.132218 | 23.25 |
| `earth-surface-rural-florida` | 28 | 0 | 5 | 23 | 20.269618 | 13.5 |
| `deep-space-ship` | 29.5 | 3 | 0 | 0 | 5.7 | 20.75 |
| **Total** | **370.5** | **76** | **11** | **23** | **80.652354** | **161.75** |

## Primary Stationary-First Policy vs Legacy `standard` Comparison (Wave Traceability)

- **Identical portfolio & per-site crew hours across all 4 scenarios:** `true` / `true`
- **Zero `fabrication_bay -> humanoid` displacement in primary:** `true` (`fabrication_bay` invariant at `80.652354` h/wk across all 4 scenarios; `humanoid` invariant at `295.5` h/wk across targeted and full relief)

| Scenario | Crew (Prim / Std) | Crew Delta | Humanoid (Prim / Std) | Fab Bay (Prim / Std) | Pocket Pal Alloc (Prim / Std, kWh/wk) | Charging Saved vs Std (kWh/wk) | Fab->Hum Displaced (Prim / Std) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline_r0` | 370.5 / 370.5 | 0 | 76 / 108.5 | 80.652354 / 48.152354 | 152 / 217 | **65** | 0 / 0 |
| `post_cap_inc_same_fleet` | 174.819993 / 174.819993 | 0 | 271.680007 / 271.680007 | 80.652354 / 80.652354 | 543.360014 / 543.360014 | **0** | 0 / 0 |
| `post_cap_inc_targeted_fleet_relief` | 151 / 151 | 0 | 295.5 / 298.5 | 80.652354 / 77.652354 | 591 / 597 | **6** | 0 / 3 |
| `post_cap_inc_full_fleet_relief` | 151 / 151 | 0 | 295.5 / 346.5 | 80.652354 / 29.652354 | 591 / 693 | **102** | 0 / 18.5 |

## Humanoid Skill Gaps (`<= S2_human_in_loop`)

- **Unique `<= S2_human_in_loop` crew + unallocated ceiling:** `219.5` h/wk
- **Non-disjoint sum across ranked prerequisite skills:** `221.5` h/wk

| Rank | Skill | Crew + Unallocated (h/wk) | Sites | Tasks | Longevity-Linked Tasks |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | `instrument_operation` | 86.5 | 8 | 5 | 1 |
| 2 | `planting_harvesting` | 61 | 8 | 5 | 0 |
| 3 | `liquid_handling` | 44 | 7 | 3 | 0 |
| 4 | `irrigation_maintenance` | 30 | 8 | 5 | 0 |

## Counterfactual `CAP-INC` 4-Scenario Simulation (Primary `prefer_non_humanoid_stationary_first`, R0)

> **Boundary flags:** `counterfactual_simulation_only=true`, `readiness=R0`, `physical_operation_authorized=false`, `sterile_fluid_path=false`, `gates_status=BG-001..015 UNRESOLVED`.

| Scenario | Automated (h/wk) | Crew (h/wk) | `<= S2` Rem | Auto Frac | Humanoid Alloc / Cap (h/wk) | Fab Bay (h/wk) | Crew Freed (h/wk) | Sat Sites | Pocket Pal Cap / Alloc (kWh/wk) | Unique Longevity Auto Frac |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline_r0` | 352.402354 | 370.5 | 219.5 | 0.487483 | 76 / 300.38001 | 80.652354 | 0 | 0 | 600.76002 / 152 | 0.484375 |
| `post_cap_inc_same_fleet` | 548.082361 | 174.819993 | 23.819993 | 0.758169 | 271.680007 / 300.38001 | 80.652354 | 195.680007 | 3 | 600.76002 / 543.360014 | 0.552734 |
| `post_cap_inc_targeted_fleet_relief` | 571.902354 | 151 | 0 | 0.79112 | 295.5 / 405.38001 | 80.652354 | 219.5 | 0 | 810.76002 / 591 | 0.578125 |
| `post_cap_inc_full_fleet_relief` | 571.902354 | 151 | 0 | 0.79112 | 295.5 / 594.38001 | 80.652354 | 219.5 | 0 | 1188.76002 / 591 | 0.578125 |

- **Targeted 3-site relief (`moon-subsurface, mars-subsurface, orbital-station`):** adds `105` h/wk (`210` kWh/wk) vs full `294` h/wk (`588` kWh/wk), saving **`189` h/wk (`378` kWh/wk = `54` kWh/d; fraction `0.642857`)** with `0` remaining `<= S2` overflow and exact `151` h/wk `S3` floor.

## Integrated Phase-1 Closure Trade Studies (Read-Only Pinned)

### 1. 6-Habitat Shared Electrical Bus Closure (`habitat-bus-closure-study/1`)

> Across the three 1.0x subsurface habitats, 360 kWh/d CEA dehumidification accounts for 36.87004-37.965957% of total 14-repo demand (28.934458-37.965957% across all 6 scaled enclosed habitats at 0.25x-1.0x), while CEA LEDs (183.6 kWh/d at 1.0x) account for 18.803721-19.362638% at 1.0x (14.756573-19.362638% across all 6 scaled enclosed habitats). Upgrading LEDs alone from 2.4 to 3.5-4.0 umol/J closes only 6.032342-8.867517% of the uncoupled electrical deficit, proving site-matched generation closure is mandatory. With +8% thermal-rejection electrical coupling (0.08 kWh/kWh), Moon (354h night) and Mars (192h dust storm) require ~37.7 kWe incremental continuous power (~34.4 kWe after 4.0 umol/J LEDs; ~42.7 kWe total gross), where ~36-38 kWe fission strongly dominates PV + 57-105 t battery banks.

The table below reports `+8%` thermally coupled deficit closure for the `4.0 µmol/J` LED case (`7.52–8.77%` across the 6 enclosed habitats, vs `6.03–8.87%` uncoupled deficit closure across `3.5–4.0 µmol/J`).

| Site | Archetype | Adj Demand (kWh/d) | Coupled Deficit (+8%, kWh/d) | Coupled Inc kWe | Post-4.0 LED Inc kWe | Coupled LED 4.0 Closed (%) | CEA Dehum Share (%) | Dark-Period Li-Ion (kg) | Primary Architecture |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `earth-subsurface` | `earth-bunker` | 976.402514 | 910.514715 | 37.938113 | 34.633313 | 8.711029 | 36.87004 | 7323.018855 | `terrestrial_grid_geothermal_or_microreactor_plus_24h_battery` |
| `moon-subsurface` | `lunar-lava-tube` | 948.390716 | 904.261973 | 37.677582 | 34.372782 | 8.771263 | 37.959039 | 104915.722958 | `continuous_surface_fission_36_to_38kwe_class_vs_pv_battery` |
| `mars-subsurface` | `mars-regolith-bunker` | 948.217892 | 904.075323 | 37.669805 | 34.365005 | 8.773074 | 37.965957 | 56893.07352 | `continuous_surface_fission_36_to_38kwe_class_vs_pv_battery` |
| `earth-underwater` | `underwater-habitat` | 610.279036 | 527.101359 | 21.962557 | 20.310157 | 7.523714 | 29.494705 | 9154.18554 | `subsea_surface_umbilical_cable_plus_48h_backup_battery` |
| `orbital-station` | `orbital-station` | 311.047819 | 231.931645 | 9.663819 | 8.837619 | 8.549416 | 28.934458 | 58.321466 | `leo_solar_array_expansion_plus_eclipse_battery` |
| `sky-island` | `sky-island` | 293.264401 | 256.725553 | 10.696898 | 9.870698 | 7.723734 | 30.68903 | 2199.483008 | `high_altitude_wind_pv_hybrid_plus_24h_lull_storage` |
| `satellite-platform` | `satellite-platform` | 50.24 | 10.2592 | 0.427467 | 0.427467 | 0 | 0 | 125.6 | `orbital_solar_array_trim_plus_eclipse_battery` |

### 2. Deep-Space Radiator & O2 Closure Trade (`deep-space-radiator-o2-closure/1`, `physical_flight_ready=false`)

- **Passive 290 K radiator expansion dominates vapor-compression heat pumps across all 3 sink temperatures (`passive_290k_dominates_all_cases=true`):** adds `19.634164` to `617.807057` kg (`0.014038`–`0.441732%` of `m_dry`) with `0` kW compressor power.
- **O2 closure stoichiometry & water-matched breakeven:** pure chemical CO2 stoichiometric ceiling is **`83.095825%`** (`16.752118` kg/d O2 from `23.04` kg/d CO2; standard ISS-style OGA+Sabatier with makeup water electrolysis recovers **`50%`** = `10.08` kg/d, utilizing `60.171495%` of exhaled CO2, with methane pyrolysis / Bosch / carbon formation required beyond `50%`); water-matched breakeven is **`53.878348%` O2** (`258.116556` d endurance, `+20.021318` d over 50% O2); tank-only alternative adds `252.268603` kg dry mass (`520.935343` kg wet mass at 450 s / 3.2 km/s).

| `T_sink` (K) | `Q_rej` 50 m² (kW) | Primary `A_req` (m²) | +L4 `A_req` (m²) | +L4 Margin 50 m² (kW) | +L4 Delta Mass @ 10 kg/m² (kg) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 50 | 17.029767 | 45.09846 | 53.926833 | -1.337461 | 39.268327 (0.028077%) |
| 200 | 13.188975 | 58.23169 | 69.630994 | -5.178254 | 196.309938 (0.140362%) |
| 240 | 9.049329 | 84.869968 | 101.483921 | -9.317899 | 514.839214 (0.36811%) |

| O2 Closure Case | O2 Rec (%) | Endurance (d) | Limiting Consumable | Exceeds CO2 Stoich? | OGA+Sab @ 7 / 9 kWh/kg (kW) | 180d Cargo + 15% Tare (kg) |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| `open_loop_0pct` | 0 | 119.047619 | `oxygen` | `false` | 0 / 0 | 19385.679375 |
| `nominal_sabatier_50pct` | 50 | 238.095238 | `oxygen` | `false` | 2.94 / 3.78 | 17299.119375 |
| `water_matched_breakeven` | 53.878348 | 258.116556 | `co_limited_water_and_oxygen` | `false` | 3.168047 / 4.073203 | 17137.27125 |
| `enhanced_closure_60pct` | 60 | 258.116556 | `water` | `false` | 3.528 / 4.536 | 16881.807375 |
| `high_closure_75pct` | 75 | 258.116556 | `water` | `false` | 4.41 / 5.67 | 16255.839375 |
| `above_co2_stoich_85pct` | 85 | 258.116556 | `water` | `true` | 4.998 / 6.426 | 15838.527375 |

### 3. Rural Florida & 14-Repo Deep-Space Overlay Reference

- **Florida seasonal solar / curtailed solar:** `444` / `355.2` / `488.4` kWh/d solar; `170.2` / `78` / `217.4` kWh/d curtailed; 5-repo compound midday load `31.351548` kWh/d base (`43.351548` kWh/d +1 Pocket Pal).
- **14-repo `deep-space-ship` Ledger 1/2/4 sensitivity delta:** electrical `318.036569 -> 311.047819` kWh/d; augmented heat `18.661022 -> 18.367228` kW; water `186.4817 -> 185.9625` L/d.

## 12-Hallmark Longevity Evidence-Depth & Owner-Review Audit

- **Citation:** López-Otín et al. (2023), Hallmarks of aging: An expanding universe, Cell 186(2):243-278, doi:10.1016/j.cell.2022.11.001
- **Covered / research-covered hallmarks:** 12/12 covered, 12/12 research-covered (uncovered: none)
- **Non-thin hallmarks (7/12):** `genomic_instability`, `deregulated_nutrient_sensing`, `mitochondrial_dysfunction`, `cellular_senescence`, `stem_cell_exhaustion`, `altered_intercellular_communication`, `chronic_inflammation`
- **Honestly thin hallmarks (5/12, exact `settlement-004/005` predicate):** `telomere_attrition`, `epigenetic_alterations`, `loss_of_proteostasis`, `disabled_macroautophagy`, `dysbiosis`
- **Invariants:** `E0`-only: 0/12 (none) | single-repo: 0/12 (none) | `E4_human_or_lifespan` claimed: 0/12 (none)
- **Unique longevity links (39 total) by `owner_review_status`:** `pending=34`, `reviewed_with_claim_limits=0`, `not_applicable_synthetic_or_curriculum=5`

| Hallmark | Non-Ed Links | Non-Ed Repos | Highest Research Depth | Thin? | Pending / Reviewed / NA | Lab (h/wk) | Auto (h/wk) | Crew (h/wk) |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |
| `genomic_instability` | 4 | 3 | `E3_in_vivo_model` | `false` | 4 / 0 / 1 | 84 | 40 | 44 |
| `telomere_attrition` | 2 | 2 | `E3_in_vivo_model` | `true` | 2 / 0 / 1 | 87.5 | 41.5 | 46 |
| `epigenetic_alterations` | 3 | 3 | `E1_in_vitro_or_correlative` | `true` | 3 / 0 / 1 | 87.5 | 41.5 | 46 |
| `loss_of_proteostasis` | 2 | 2 | `E3_in_vivo_model` | `true` | 2 / 0 / 1 | 87.5 | 41.5 | 46 |
| `disabled_macroautophagy` | 2 | 2 | `E3_in_vivo_model` | `true` | 2 / 0 / 1 | 101.5 | 55.5 | 46 |
| `deregulated_nutrient_sensing` | 3 | 3 | `E3_in_vivo_model` | `false` | 3 / 0 / 1 | 101.5 | 55.5 | 46 |
| `mitochondrial_dysfunction` | 5 | 3 | `E3_in_vivo_model` | `false` | 4 / 0 / 2 | 87.5 | 41.5 | 46 |
| `cellular_senescence` | 4 | 3 | `E3_in_vivo_model` | `false` | 4 / 0 / 1 | 87.5 | 41.5 | 46 |
| `stem_cell_exhaustion` | 4 | 3 | `E3_in_vivo_model` | `false` | 3 / 0 / 2 | 153 | 56 | 97 |
| `altered_intercellular_communication` | 5 | 4 | `E3_in_vivo_model` | `false` | 3 / 0 / 3 | 122.5 | 62.5 | 60 |
| `chronic_inflammation` | 3 | 2 | `E3_in_vivo_model` | `false` | 3 / 0 / 1 | 87.5 | 41.5 | 46 |
| `dysbiosis` | 2 | 2 | `E3_in_vivo_model` | `true` | 2 / 0 / 1 | 87.5 | 41.5 | 46 |

## Standing Gates & Non-Readiness Boundaries

- BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, nonHabitable=true).
- Sustainability remains not_assessed across all 9 settlement-006 sites.
- deep-space-ship remains in comparative_transit_ledger operations bookkeeping via frozen 5/5 synthetic ledgers in examples/settlement-004/deep-space-ship-ledgers-v2.json and frozen Phase-1 closure study examples/settlement-006/deep-space-radiator-o2-closure.json, with physical_flight_ready=false and habitability_assessed=false.
- 6-habitat electrical bus closure sizing in examples/settlement-006/habitat-bus-closure-study.json (and dimensionless womb handoff examples/settlement-006/habitat-bus-closure-womb-input.json) is synthetic illustrative bookkeeping only (habitability_assessed=false, physical_flight_ready=false, sustainability=not_assessed, BG-001..015 UNRESOLVED).
- All 6 pruned settlement-004 repositories are retained read-only in scenario.retired_repos; live dependencies are restricted strictly to the 14 active contributing_repos (0 dangling retired-repo dependencies).
- Primary allocation tie-break policy in settlement-006 is prefer_non_humanoid_stationary_first (eliminating 100% of fabrication_bay -> humanoid displacement with 0 crew hours lost) with legacy standard retained side-by-side for wave-to-wave traceability.
- All hardware performers (humanoid, drone, construction_equipment, fabrication_bay) remain R0 / simulation-only; physical_operation_authorized=false and no physical operation is authorized.
- Counterfactual CAP-INC scenarios are simulation-only sensitivity replays (readiness=R0, physical_operation_authorized=false, sterile_fluid_path=false, BG-001..015 UNRESOLVED) and do not authorize wet-lab, sterile fluid-path, agronomic, electrical, or hardware deployment.
- All longevity links, evidence_depth grades, and owner_review_status annotations are literature-evidence-only, in-silico, or synthetic fixtures with zero E4_human_or_lifespan claims and zero agent self-sign; no clinical, wet-lab protocol, therapeutic, or anti-aging readiness is claimed.
- Owner review and approval of synthetic settlement-006 weekly operations allocation, closure trade integration, and empirical longevity links pending (AI-assisted personal hobby and learning prototype).
- Full deduplicated gate registry (112 entries across standing and all 14 active contributing repositories) is preserved in `allocation.json`.
