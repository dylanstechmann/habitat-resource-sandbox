# Settlement-007 Operations, Least-Displacement Allocator v5, Deep-Physics Trade, Virtual-Cell Readiness & Longevity Report — `settlement-007`

> **AI-assisted personal hobby and learning prototype (agent-run analysis; owner review pending).**
> All weekly task hours, performer capacities, humanoid skill gaps, counterfactual `CAP-INC` replays,
> dual `settlement-002` crosschecks, energy/thermal overlays, deep-space `>50%` O2 pyrolysis/PPA/Bosch trades,
> Moon (708 h) & Mars (720 h) hourly transient bus storage simulations, virtual-cell adapter dry-run hooks,
> and longevity `evidence_depth` / `owner_review_status` annotations are synthetic and illustrative.
> `BG-001..015` remain **UNRESOLVED**, `sustainability` remains **`not_assessed`**,
> `physical_flight_ready` remains **`false`**, `habitability_assessed` remains **`false`**,
> `sterile_fluid_path` remains **`false`**, all virtual-cell hooks remain capped at **`in_silico_or_synthetic_only`**
> with `wet_lab_validation_required=true` and `clinical_or_therapeutic_authorized=false`, and all hardware remains
> **R0 / simulation-only** (`physical_operation_authorized=false`). No flight, clinical, wet-lab protocol,
> therapeutic, habitation, life-support, agronomic, electrical, nuclear, fabrication, or construction readiness is claimed.

## Scenario & Input Provenance

- **Schema:** `settlement-operations-allocation/5`
- **Scenario ID:** `settlement-007` (`horizon: week`)
- **Primary tie-break policy:** `prefer_non_humanoid_stationary_first` (legacy comparison: `standard`)
- **Scenario SHA-256:** `c116fd948ed6bd31aa4b4f4145330ab20ae06b77cb656273a021050c145ab475`
- **Base scenario (`settlement-006`) SHA-256:** `ede4fbba0218b1fc2a05c4cf329e0730f952c81094161a45395d13ed16e92ff8` (allocation: `c0ba3a89a0501267e5c3a54ebf138d2a6adfd78c59292f9a857c6e4ace77c7c9`)
- **Base balance (`settlement-002`) SHA-256:** `4fe6768685526a8d5005e8c58a54e7e8ad267840a3a6e5f7844d7a89258eb736` (read-only, unmodified)
- **Frozen deep-space ledgers (`deep-space-ship-ledgers/2`) SHA-256:** `a454387f3a9640b0a123eab80d4943db8b4a233a339245838b4953b2645945d9` (read-only, unmodified)
- **Phase-1A deep-space `>50%` O2 pyrolysis/Bosch trade (`deep-space-o2-pyrolysis-bosch-trade/1`) SHA-256:** `c7044a0a40e5946a1acf4f17b19bf0d85c8da8d058649a1ee42bad5d3d64a8ec` (163944 bytes, read-only)
- **Phase-1A transient Moon/Mars bus storage study (`transient-bus-storage-study/1`) SHA-256:** `2e7e06dd901ac2b4972e8a9ca5dfe1a20b97c11fa08adcfc6154f9bf55c8058b` (90831 bytes, read-only)
- **Pinned `settlement-006` deep-space closure (`deep-space-radiator-o2-closure/1`) SHA-256:** `b1bf34a7712a2a0507f8b34c53a48408ff60173cffa70f97eca0225ade607fa6` (110129 bytes, read-only)
- **Pinned `settlement-006` habitat bus closure (`habitat-bus-closure-study/1`) SHA-256:** `56b808f8bb82fdecefa9cb1d95e271379a0da8b214777a9e7b1ae2253742a9a6` (35029 bytes, read-only)
- **Active contributions validated:** 14 (retired repos pinned read-only: 6; live dependencies: 83; dangling retired-repo dependencies: 0)
- **Sites:** 9 | **Task definitions:** 77 | **Expanded `(task, site)` units:** 283
- **Capabilities:** 31 | **Empirical longevity links:** 39 | **Virtual-cell tool hooks (excluded from empirical links):** 35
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

- **Targeted relief (`moon-subsurface, mars-subsurface, orbital-station`):** adds `105` h/wk (`210` kWh/wk) vs full `294` h/wk (`588` kWh/wk), saving **`189` h/wk (`378` kWh/wk = `54` kWh/d; fraction `0.642857`)** with `0` remaining `<= S2` overflow and exact `151` h/wk `S3` floor.

## Integrated Phase-1A Settlement-007 Deep-Physics Trade Studies (Read-Only Pinned)

### 1. Deep-Space `> 50%` O2 Methane Pyrolysis / PPA / Bosch Trade (`deep-space-o2-pyrolysis-bosch-trade/1`, `physical_flight_ready=false`)

> Under exact IUPAC stoichiometry (r_O2 = 1 / (2 - alpha)), partial Plasma Pyrolysis Assembly (f_PPA = 19.195581% of Sabatier CH4) closes the water-matched 53.878348% O2 break-even (10.861875 kg/d O2) with ZERO solid carbon (0.848278 kg/d C2H2 vented) and 217.110784 kg declared incremental hardware mass at 50 K sink—narrowly beating the +252.268603 kg tank-only alternative over 258.116556 d while full CH4 pyrolysis deposits 105.651205 kg/180d solid C. Full PPA reaches 80.0% O2 closure (16.128 kg/d, 6.561641 kg/d C2H2, 0 kg C), above which PPA is stoichiometrically INFEASIBLE. Reaching the 83.095825% pure chemical CO2 ceiling (16.752118 kg/d, 100% CO2 util) forces solid carbon disposal: 901.572941 kg/180d under Mode A Sabatier+pyrolysis or 1131.818699 kg/180d under Mode B standalone Bosch. Reaching 85.0% (17.136 kg/d) additionally requires >= 0.383882 kg/d non-CO2 O2 (0.432250 kg/d H2O eq), yet coupled transit endurance remains capped at 258.116556 d unless water recovery exceeds 75%.

- **Cases audited:** 6 O2 closure regimes, 16 architecture combinations (14 stoichiometrically feasible, 2 stoichiometrically infeasible PPA cases above 80.0% O2).

| Regime | O2 Rec (%) | `alpha` (%) | `f_PPA` (%) | Architecture | Feasible | Solid C (180d, kg) | C2H2 Vent (kg/d) | Inc Power @7 kWh/kg (kW) | Inc Dry Mass 50K / 258d (kg) | 50K Breakeven (d) |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `regime_a_sabatier_50pct` | 50 | 0 | 0 | `oga_sabatier_baseline` | `true` | 0 | 0 | 0 | 0 | 0 |
| `regime_b_water_matched_53p88pct` | 53.878348 | 14.396686 | 19.195581 | `sabatier_plus_ppa` | `true` | 0 | 0.848278 | 0.7507 | 217.110784 | 222.143728 |
| `regime_b_water_matched_53p88pct` | 53.878348 | 14.396686 | 19.195581 | `sabatier_plus_ch4_pyrolysis_mode_a` | `true` | 105.651205 | 0 | 0.489373 | 276.331137 | 289.289241 |
| `regime_b_water_matched_53p88pct` | 53.878348 | 14.396686 | 19.195581 | `standalone_bosch_mode_b` | `true` | 733.857831 | 0 | 2.406631 | 859.640976 | never |
| `regime_c1_high_closure_75pct` | 75 | 66.666667 | 88.888889 | `sabatier_plus_ppa` | `true` | 0 | 5.468034 | 4.839043 | 745.980307 | 118.409573 |
| `regime_c1_high_closure_75pct` | 75 | 66.666667 | 88.888889 | `sabatier_plus_ch4_pyrolysis_mode_a` | `true` | 681.032229 | 0 | 3.154521 | 909.875528 | 114.167242 |
| `regime_c1_high_closure_75pct` | 75 | 66.666667 | 88.888889 | `standalone_bosch_mode_b` | `true` | 1021.548343 | 0 | 4.502643 | 1275.171807 | 176.755758 |
| `regime_c_ppa_ceiling_80pct` | 80 | 75 | 100 | `sabatier_plus_ppa` | `true` | 0 | 6.561641 | 5.806852 | 871.176369 | 115.234969 |
| `regime_c_ppa_ceiling_80pct` | 80 | 75 | 100 | `sabatier_plus_ch4_pyrolysis_mode_a` | `true` | 817.238674 | 0 | 3.785426 | 1059.850634 | 108.807938 |
| `regime_c_ppa_ceiling_80pct` | 80 | 75 | 100 | `standalone_bosch_mode_b` | `true` | 1089.651566 | 0 | 4.99882 | 1373.53789 | 151.923113 |
| `regime_c2_co2_stoich_ceiling_83p10pct` | 83.095825 | 79.657011 | 106.209347 | `sabatier_plus_ppa` | `false` | — | — | — | — | infeasible |
| `regime_c2_co2_stoich_ceiling_83p10pct` | 83.095825 | 79.657011 | 106.209347 | `sabatier_plus_ch4_pyrolysis_mode_a` | `true` | 901.572941 | 0 | 4.17606 | 1152.709973 | 106.301358 |
| `regime_c2_co2_stoich_ceiling_83p10pct` | 83.095825 | 79.657011 | 106.209347 | `standalone_bosch_mode_b` | `true` | 1131.818699 | 0 | 5.306035 | 1434.442728 | 141.11998 |
| `regime_d_hybrid_85pct` | 85 | 79.657011 | 106.209347 | `sabatier_plus_ppa` | `false` | — | — | — | — | infeasible |
| `regime_d_hybrid_85pct` | 85 | 79.657011 | 106.209347 | `sabatier_plus_ch4_pyrolysis_mode_a` | `true` | 901.572941 | 0 | 4.288025 | 1247.193868 | 112.453237 |
| `regime_d_hybrid_85pct` | 85 | 79.657011 | 106.209347 | `standalone_bosch_mode_b` | `true` | 1131.818699 | 0 | 5.418 | 1528.926623 | 145.163824 |

### 2. Moon (708 h) & Mars (720 h) Hourly Transient Shared-Bus Storage Study (`transient-bus-storage-study/1`, `habitability_assessed=false`)

> Executing real hourly shared_bus.dispatch() across the 708 h lunar synodic cycle and 720 h Martian dust-storm cycle shows that twilight/ramp transitions increase pure PV + Li-ion storage mass above the settlement-006 static benchmarks (Moon 115636.58707 kg vs 104915.722958 kg, +10.218549%; Mars 64759.141961 kg vs 56893.07352 kg, +13.826056%). Upgrading LEDs to 4.0 umol/J plus dark-period LED shedding lowers pure-PV Li-ion to 95175.138933 kg (Moon) and 53459.378072 kg (Mars) at the cost of crop dark-stress. Hybrid 20-30 kWe base fission + daytime PV cuts Li-ion pack mass to 34350.407501-61445.800691 kg on Moon (41.433182-67.259047% below 104.9 t) and 19228.7194-34405.526921 kg on Mars (39.525983-66.202003% below 56.9 t), and 25 kWe base fission keeps air_scrubbing, water_treatment, and thermal_rejection 100% served even under a 50% battery deficit. Continuous 43 kWe N+1 fission (or single-reactor + 48 h scram failover battery at ~14.2 t Li-ion) remains the lowest-mass closure architecture.

- **Hourly dispatch cases audited:** 26 across 2 sites (8 intentional undersized/scram shortfall stress cases); dimensionless womb support-interface export: `examples/settlement-007/transient-bus-womb-input.json` (28 scenarios, `sha256=d96def36946ab360e9f4d91e2e9e3c64d39b2a0ef5257f050435f4c9f6529e3b`).

| Site | Cycle (h) | s006 Static Li-Ion (kg) | Transient Pure PV (kg) | Transient Penalty (%) | Hybrid 20–30 kWe Range (kg) | 43 kWe Fission 48h Failover (kg) | 43 kWe N+1 Fission (kg) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `moon-subsurface` | 708 | 104915.722958 | 115636.58707 | +10.218549% | 34350.407501..61445.800691 | 14225.861431 | 7112.931062 |
| `mars-subsurface` | 720 | 56893.07352 | 64759.141961 | +13.826056% | 19228.7194..34405.526921 | 14223.269069 | 7111.634882 |

### 3. Pinned `settlement-006` Baseline Closure, Rural Florida & 14-Repo Deep-Space Overlay Reference

- **6-Habitat steady-state bus closure (`habitat-bus-closure-study/1`):** Across the three 1.0x subsurface habitats, 360 kWh/d CEA dehumidification accounts for 36.87004-37.965957% of total 14-repo demand (28.934458-37.965957% across all 6 scaled enclosed habitats at 0.25x-1.0x), while CEA LEDs (183.6 kWh/d at 1.0x) account for 18.803721-19.362638% at 1.0x (14.756573-19.362638% across all 6 scaled enclosed habitats). Upgrading LEDs alone from 2.4 to 3.5-4.0 umol/J closes only 6.032342-8.867517% of the uncoupled electrical deficit, proving site-matched generation closure is mandatory. With +8% thermal-rejection electrical coupling (0.08 kWh/kWh), Moon (354h night) and Mars (192h dust storm) require ~37.7 kWe incremental continuous power (~34.4 kWe after 4.0 umol/J LEDs; ~42.7 kWe total gross), where ~36-38 kWe fission strongly dominates PV + 57-105 t battery banks.
- **Passive 290 K deep-space radiator (`deep-space-radiator-o2-closure/1`):** dominates vapor-compression heat pumps across all 3 sink temperatures (`passive_290k_dominates_all_cases=true`); augmented delta dry mass `19.634164`..`617.807057` kg.
- **Florida seasonal solar / curtailed solar:** `444` / `355.2` / `488.4` kWh/d solar; `170.2` / `78` / `217.4` kWh/d curtailed; 5-repo compound midday load `31.351548` kWh/d base (`43.351548` kWh/d +1 Pocket Pal).
- **14-repo `deep-space-ship` Ledger 1/2/4 sensitivity delta:** electrical `318.036569 -> 311.047819` kWh/d; augmented heat `18.661022 -> 18.367228` kW; water `186.4817 -> 185.9625` L/d.

## Virtual-Cell Adapter Readiness (`virtual_cell_tool_hooks`, Strictly Capped `in_silico_or_synthetic_only`)

- **Total hooks cataloged:** `35` across `6` populated repositories (`anagen, base-editing-evidence, bioprinting-workbench, geroscience-compound-atlas, iris-color-without-contacts, regen-workbench`) and **`9/9` canonical adapters** (`all_9_canonical_adapters_covered=true`).
- **Strict epistemic boundary invariants:** `all_capped_in_silico_or_synthetic_only=true`, `all_wet_lab_validation_required=true`, `clinical_or_therapeutic_authorized=false`, **`counted_toward_empirical_longevity_links=0`**.
- **Adapter status breakdown:** `offline_dry_run_fixture=35`, `schema_stub=0`, `cataloged_only=0`, `live_inference_disabled=0`.
- **Domain coverage (non-disjoint where `regen-workbench` spans regenerative/anti-aging and oral/dental/gingival mouth niches):** `regenerative_anti_aging` (3 repos, 17 hooks, 9/9 adapters), `bioprinting` (1 repo, 4 hooks, 4/9 adapters), `cosmetic_hair_iris_mouth` (3 repos [hair: `anagen`, iris: `iris-color-without-contacts`, mouth/oral: `regen-workbench`], 23 hooks, 9/9 adapters).

### Virtual-Cell Hooks by Repository

| Repository | Zone | Domains | Hooks | Canonical Adapters Covered |
| --- | --- | --- | ---: | --- |
| `anagen` | `medical-research` | `cosmetic_hair_iris_mouth` | 8 | 8 (`arc-stack`, `arc-state-se`, `arc-state-st`, `c2s-scale`, `cellgemma`, `luna`, `omtx`, `tahoe-x1`) |
| `base-editing-evidence` | `gene-editing-evidence` | `regenerative_anti_aging` | 4 | 3 (`arc-stack`, `arc-state-st`, `cellgemma`) |
| `bioprinting-workbench` | `bio-lab` | `bioprinting` | 4 | 4 (`arc-stack`, `arc-state-st`, `cellgemma`, `luna`) |
| `geroscience-compound-atlas` | `medical-research` | `regenerative_anti_aging` | 4 | 4 (`c2s-scale`, `cellgemma`, `omtx`, `tahoe-x1`) |
| `iris-color-without-contacts` | `medical-research` | `cosmetic_hair_iris_mouth` | 6 | 6 (`arc-state-se`, `arc-state-st`, `cellgemma`, `luna`, `omtx`, `tahoe-x1`) |
| `regen-workbench` | `medical-research` | `cosmetic_hair_iris_mouth`, `regenerative_anti_aging` | 9 | 9 (`arc-stack`, `arc-state-se`, `arc-state-st`, `bionemo-nim`, `c2s-scale`, `cellgemma`, `luna`, `omtx`, `tahoe-x1`) |

### Virtual-Cell Hooks by Canonical Adapter

| Canonical Adapter | Raw Slugs | Hooks | Repos | Domains |
| --- | --- | ---: | ---: | --- |
| `cellgemma` | `cellgemma` | 7 | 6 (`anagen`, `base-editing-evidence`, `bioprinting-workbench`, `geroscience-compound-atlas`, `iris-color-without-contacts`, `regen-workbench`) | `bioprinting`, `cosmetic_hair_iris_mouth`, `regenerative_anti_aging` |
| `arc-state-st` | `arc-state-st` | 5 | 5 (`anagen`, `base-editing-evidence`, `bioprinting-workbench`, `iris-color-without-contacts`, `regen-workbench`) | `bioprinting`, `cosmetic_hair_iris_mouth`, `regenerative_anti_aging` |
| `arc-state-se` | `arc-state-se` | 3 | 3 (`anagen`, `iris-color-without-contacts`, `regen-workbench`) | `cosmetic_hair_iris_mouth`, `regenerative_anti_aging` |
| `arc-stack` | `arc-stack` | 4 | 4 (`anagen`, `base-editing-evidence`, `bioprinting-workbench`, `regen-workbench`) | `bioprinting`, `cosmetic_hair_iris_mouth`, `regenerative_anti_aging` |
| `tahoe-x1` | `tahoe-x1` | 4 | 4 (`anagen`, `geroscience-compound-atlas`, `iris-color-without-contacts`, `regen-workbench`) | `cosmetic_hair_iris_mouth`, `regenerative_anti_aging` |
| `luna` | `luna`, `luna-epfl` | 4 | 4 (`anagen`, `bioprinting-workbench`, `iris-color-without-contacts`, `regen-workbench`) | `bioprinting`, `cosmetic_hair_iris_mouth`, `regenerative_anti_aging` |
| `c2s-scale` | `c2s-scale` | 3 | 3 (`anagen`, `geroscience-compound-atlas`, `regen-workbench`) | `cosmetic_hair_iris_mouth`, `regenerative_anti_aging` |
| `omtx` | `omtx`, `omtx-hosted-bio` | 4 | 4 (`anagen`, `geroscience-compound-atlas`, `iris-color-without-contacts`, `regen-workbench`) | `cosmetic_hair_iris_mouth`, `regenerative_anti_aging` |
| `bionemo-nim` | `bionemo-nim` | 1 | 1 (`regen-workbench`) | `cosmetic_hair_iris_mouth`, `regenerative_anti_aging` |

## 12-Hallmark Longevity Evidence-Depth & Owner-Review Audit (Strictly Uninflated by Virtual-Cell Hooks)

- **Citation:** López-Otín et al. (2023), Hallmarks of aging: An expanding universe, Cell 186(2):243-278, doi:10.1016/j.cell.2022.11.001
- **Covered / research-covered hallmarks:** 12/12 covered, 12/12 research-covered (uncovered: none)
- **Non-thin hallmarks (7/12):** `genomic_instability`, `deregulated_nutrient_sensing`, `mitochondrial_dysfunction`, `cellular_senescence`, `stem_cell_exhaustion`, `altered_intercellular_communication`, `chronic_inflammation`
- **Honestly thin hallmarks (5/12, exact `settlement-004/005/006` predicate):** `telomere_attrition`, `epigenetic_alterations`, `loss_of_proteostasis`, `disabled_macroautophagy`, `dysbiosis`
- **Invariants:** `E0`-only: 0/12 (none) | single-repo: 0/12 (none) | `E4_human_or_lifespan` claimed: 0/12 (none) | `epigenetic_alterations` locked at `E1_in_vitro_or_correlative`
- **Unique empirical longevity links (39 total; `0` virtual-cell hooks counted) by `owner_review_status`:** `pending=34`, `reviewed_with_claim_limits=0`, `not_applicable_synthetic_or_curriculum=5`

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
- Sustainability remains not_assessed across all 9 settlement-007 sites.
- deep-space-ship remains in comparative_transit_ledger operations bookkeeping via frozen 5/5 synthetic ledgers in examples/settlement-004/deep-space-ship-ledgers-v2.json, frozen settlement-006 closure study examples/settlement-006/deep-space-radiator-o2-closure.json, and Phase-1A >50% O2 pyrolysis/PPA/Bosch trade examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.json, with physical_flight_ready=false and habitability_assessed=false.
- Moon (708 h) and Mars (720 h) hourly transient bus dispatch simulations in examples/settlement-007/transient-bus-storage-study.json (and dimensionless handoff examples/settlement-007/transient-bus-womb-input.json) plus baseline 6-habitat closure examples/settlement-006/habitat-bus-closure-study.json are synthetic illustrative bookkeeping models only (habitability_assessed=false, physical_flight_ready=false, sustainability=not_assessed, BG-001..015 UNRESOLVED).
- All 6 pruned settlement-004 repositories are retained read-only in scenario.retired_repos; live dependencies are restricted strictly to the 14 active contributing_repos (0 dangling retired-repo dependencies).
- Primary allocation tie-break policy in settlement-007 is prefer_non_humanoid_stationary_first (eliminating 100% of fabrication_bay -> humanoid displacement with 0 crew hours lost) with legacy standard retained side-by-side for wave-to-wave traceability.
- All hardware performers (humanoid, drone, construction_equipment, fabrication_bay) remain R0 / simulation-only; physical_operation_authorized=false and no physical operation is authorized.
- Counterfactual CAP-INC scenarios are simulation-only sensitivity replays (readiness=R0, physical_operation_authorized=false, sterile_fluid_path=false, BG-001..015 UNRESOLVED) and do not authorize wet-lab, sterile fluid-path, agronomic, electrical, or hardware deployment.
- All virtual_cell_tool_hooks are strictly capped at in_silico_or_synthetic_only with wet_lab_validation_required=true and clinical_or_therapeutic_authorized=false, and contribute 0 links toward empirical E1-E4 longevity_links.
- All longevity links, evidence_depth grades, and owner_review_status annotations are literature-evidence-only, in-silico, or synthetic fixtures with zero E4_human_or_lifespan claims, epigenetic_alterations locked at E1_in_vitro_or_correlative, and zero agent self-sign; no clinical, wet-lab protocol, therapeutic, or anti-aging readiness is claimed.
- Owner review and approval of synthetic settlement-007 weekly operations allocation, deep-physics closure trades, virtual-cell adapter catalog, and empirical longevity links pending (AI-assisted personal hobby and learning prototype).
- Full deduplicated gate registry (112 entries across standing and all 14 active contributing repositories) is preserved in `allocation.json`.
