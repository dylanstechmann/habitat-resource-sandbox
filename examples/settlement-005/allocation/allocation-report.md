# Settlement-005 Operations, Longevity, Counterfactual CAP-INC & Energy/Thermal Report — `settlement-005`

> **AI-assisted personal hobby and learning prototype (agent-run analysis; owner review pending).**
> All weekly task hours, performer capacities, humanoid skill gaps, counterfactual `CAP-INC` replays,
> dual `settlement-002` crosschecks, energy/thermal overlays, deep-space Ledger 1/2/4 sensitivity deltas,
> and longevity `evidence_depth` / `owner_review_status` annotations are synthetic and illustrative.
> `BG-001..015` remain **UNRESOLVED**, `sustainability` remains **`not_assessed`**,
> `physical_flight_ready` remains **`false`**, `habitability_assessed` remains **`false`**,
> `sterile_fluid_path` remains **`false`**, and all hardware remains **R0 / simulation-only**
> (`physical_operation_authorized=false`). No flight, clinical, wet-lab protocol, therapeutic,
> habitation, life-support, agronomic, electrical, fabrication, or construction readiness is claimed.

## Scenario & Input Provenance

- **Schema:** `settlement-operations-allocation/3`
- **Scenario ID:** `settlement-005` (`horizon: week`)
- **Scenario SHA-256:** `0be359efe13d7fd471f9e825d8a384507638dda0080895e984ff94ad61611217`
- **Base scenario (`settlement-004`) SHA-256:** `a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b` (allocation: `2ac77b6595e4fc3edaa0bf9a10736ccd14cf9977479bf31e48377c2fe329f90f`)
- **Base balance (`settlement-002`) SHA-256:** `4fe6768685526a8d5005e8c58a54e7e8ad267840a3a6e5f7844d7a89258eb736` (read-only, unmodified)
- **Frozen deep-space ledgers (`deep-space-ship-ledgers/2`) SHA-256:** `a454387f3a9640b0a123eab80d4943db8b4a233a339245838b4953b2645945d9` (read-only, unmodified)
- **Active contributions validated:** 14 (retired repos pinned read-only: 6; live dependencies: 83; dangling retired-repo dependencies: 0)
- **Sites:** 9 | **Task definitions:** 75 | **Expanded `(task, site)` units:** 270
- **Capabilities:** 31 | **Longevity links:** 38
- **Total weekly demand:** `718.152354` h/wk (automated: `347.652354` h/wk, crew: `370.5` h/wk [`<= S2`: `219.5`, `S3` floor: `151`], unallocated: `0` h/wk, automation fraction: `0.484093`)

## Per-Site Baseline Allocation Summary (`baseline_r0`)

| Site | Tier | Units | Demand (h/wk) | Automated (h/wk) | Crew (h/wk) | `<= S2` Crew | `S3` Floor | Unalloc | Auto Frac | Frozen `s002` | Adjusted 14-Repo `s002` |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `earth-subsurface` | `priority_integrated` | 41 | 120.198568 | 59.198568 | 61 | 39.5 | 21.5 | 0 | 0.492506 | `exceeds_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `moon-subsurface` | `priority_integrated` | 31 | 91.486927 | 34.986927 | 56.5 | 36 | 20.5 | 0 | 0.382425 | `within_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `mars-subsurface` | `priority_integrated` | 33 | 95.299548 | 38.299548 | 57 | 36 | 21 | 0 | 0.401886 | `within_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `earth-underwater` | `comparative_exploration` | 31 | 81.7512 | 34.2512 | 47.5 | 27 | 20.5 | 0 | 0.418969 | `within_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `orbital-station` | `comparative_exploration` | 35 | 81.814275 | 38.314275 | 43.5 | 22.5 | 21 | 0 | 0.468308 | `exceeds_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `satellite-platform` | `comparative_exploration` | 2 | 4 | 4 | 0 | 0 | 0 | 0 | 1 | `within_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `sky-island` | `comparative_exploration` | 38 | 95.132218 | 47.632218 | 47.5 | 26 | 21.5 | 0 | 0.500695 | `within_settlement_002_surplus` | `within_active_14_repo_adjusted_surplus` |
| `earth-surface-rural-florida` | `terrestrial_field_site` | 29 | 89.769618 | 61.769618 | 28 | 17.5 | 10.5 | 0 | 0.68809 | `no_baseline` | `no_baseline` |
| `deep-space-ship` | `comparative_transit_ledger` | 30 | 58.7 | 29.2 | 29.5 | 15 | 14.5 | 0 | 0.497445 | `no_baseline` | `no_baseline` |

### Weekly Hours by Performer Class (`baseline_r0`)

| Site | `crew` | `humanoid` | `drone` | `construction_equipment` | `fabrication_bay` | `software_agent` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `earth-subsurface` | 61 | 24.75 | 3 | 0 | 8.948568 | 22.5 |
| `moon-subsurface` | 56.5 | 11 | 0 | 0 | 5.986927 | 18 |
| `mars-subsurface` | 57 | 11 | 0 | 0 | 5.799548 | 21.5 |
| `earth-underwater` | 47.5 | 14 | 0 | 0 | 2.2512 | 18 |
| `orbital-station` | 43.5 | 14 | 0 | 0 | 3.814275 | 20.5 |
| `satellite-platform` | 0 | 4 | 0 | 0 | 0 | 0 |
| `sky-island` | 47.5 | 17 | 3 | 0 | 5.132218 | 22.5 |
| `earth-surface-rural-florida` | 28 | 5.25 | 5 | 23 | 15.019618 | 13.5 |
| `deep-space-ship` | 29.5 | 7.5 | 0 | 0 | 1.2 | 20.5 |
| **Total** | **370.5** | **108.5** | **11** | **23** | **48.152354** | **157** |

## Humanoid Skill Gaps (`<= S2_human_in_loop`)

> Evaluates every (task, site) unit with safety_rank[safety_class] <= safety_rank['S2_human_in_loop'] and (crew_hours + unallocated_hours) > 0 against the union of skills across active humanoid capabilities (initial hours_per_week > 0) at that site. Multi-skill tasks list each missing prerequisite skill, so per-skill crew_and_unallocated_hours_per_week values overlap for tasks missing multiple skills: both the non-disjoint sum across ranked skills and the unique <= S2_human_in_loop ceiling are reported explicitly. Automating a multi-skill task requires acquiring every missing prerequisite skill. S3_crew_judgement_only tasks are intentionally excluded because they are never automatable.

- **Unique `<= S2_human_in_loop` crew + unallocated ceiling:** `219.5` h/wk
- **Non-disjoint sum across ranked prerequisite skills:** `221.5` h/wk

| Rank | Skill | Crew + Unallocated (h/wk) | Sites | Tasks | Longevity-Linked Tasks |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | `instrument_operation` | 86.5 | 8 | 5 | 1 |
| 2 | `planting_harvesting` | 61 | 8 | 5 | 0 |
| 3 | `liquid_handling` | 44 | 7 | 3 | 0 |
| 4 | `irrigation_maintenance` | 30 | 8 | 5 | 0 |

## Dual `settlement-002` Baseline Crosscheck

Preserves frozen `settlement-002` net weekly surpluses (`robot_hours_per_day.net × 7` and `crew_hours_per_day.net × 7`) verbatim alongside `active_14_repo_adjusted_surplus` (adding back frozen `settlement-002` demand of pruned `organoid-phenotyping` without mutating `examples/settlement-002/*`).

| Site | Alloc Hum (h/wk) | Frozen Robot Surplus | Frozen Exceeds? | Pruned `s002` Robot Demand | Adjusted 14-Repo Robot Surplus | Adjusted Exceeds? | Alloc Crew | Frozen / Adjusted Crew Surplus |
| --- | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: |
| `earth-subsurface` | 24.75 | 24.581718 | `true` | 9.625 | 34.206718 | `false` | 61 | 653.803332 / 662.553332 |
| `moon-subsurface` | 11 | 14.611926 | `false` | 4.8125 | 19.424426 | `false` | 56.5 | 692.431663 / 697.681663 |
| `mars-subsurface` | 11 | 20.315533 | `false` | 4.8125 | 25.128033 | `false` | 57 | 688.636662 / 693.886662 |
| `earth-underwater` | 14 | 27.990186 | `false` | 4.8125 | 32.802686 | `false` | 47.5 | 744.636669 / 749.886669 |
| `orbital-station` | 14 | 13.219472 | `true` | 4.8125 | 18.031972 | `false` | 43.5 | 761.086669 / 766.336669 |
| `satellite-platform` | 4 | 7 | `false` | 0 | 7 | `false` | 0 | 0 / 0 |
| `sky-island` | 17 | 28.865186 | `false` | 4.8125 | 33.677686 | `false` | 47.5 | 726.436669 / 731.686669 |
| `earth-surface-rural-florida` | 5.25 | n/a | n/a | n/a | n/a | n/a | 28 | n/a |
| `deep-space-ship` | 7.5 | n/a | n/a | n/a | n/a | n/a | 29.5 | n/a |

## Counterfactual `CAP-INC` 4-Scenario Simulation (Simulation-Only / R0)

> **Boundary flags:** `counterfactual_simulation_only=true`, `readiness=R0`, `physical_operation_authorized=false`, `sterile_fluid_path=false`, `gates_status=BG-001..015 UNRESOLVED`.
> Counterfactual simulation only (readiness=R0, physical_operation_authorized=false, sterile_fluid_path=false, BG-001..015 UNRESOLVED). Re-runs the exact deterministic settlement-005 allocator engine in memory across four scenarios using the 4 active hardware skill gaps (instrument_operation, planting_harvesting, liquid_handling, irrigation_maintenance; retired organoid-phenotyping sterile_technique and CAP-INC-04 mask-QC triage split are excluded): (1) baseline_r0 (unmodified 14-repo R0 contributions, 300.38001 h/wk humanoid capacity); (2) post_cap_inc_same_fleet (adds the 4 active hardware skills to active humanoid capabilities excluding satellite-platform on unchanged baseline humanoid hour pools to expose exact saturated sites); (3) post_cap_inc_targeted_fleet_relief (adds +1 Pocket Pal unit ONLY on sites that saturated in post_cap_inc_same_fleet: +42 h/wk gravity/terrestrial, +21 h/wk microgravity); and (4) post_cap_inc_full_fleet_relief (8-site +294 h/wk / +588 kWh/wk comparison baseline matching settlement-004). Also quantifies cross-class performer displacement between fabrication_bay and humanoid under (-rem_cap, cap_id) tie-breaking and runs a read-only least_displacement_sensitivity check proving identical crew hours freed when fabrication_bay retains its baseline tasks.

### Portfolio Summary Across All 4 Scenarios

| Scenario | Automated (h/wk) | Crew (h/wk) | `<= S2` Rem | Auto Frac | Humanoid Alloc / Cap (h/wk) | Fab Bay (h/wk) | Crew Freed (h/wk) | Sat Sites | Pocket Pal Cap / Alloc (kWh/wk) | Unique Longevity Auto Frac |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline_r0` | 347.652354 | 370.5 | 219.5 | 0.484093 | 108.5 / 300.38001 | 48.152354 | 0 | 0 | 600.76002 / 217 | 0.484375 |
| `post_cap_inc_same_fleet` | 543.332361 | 174.819993 | 23.819993 | 0.75657 | 271.680007 / 300.38001 | 80.652354 | 195.680007 | 3 | 600.76002 / 543.360014 | 0.552734 |
| `post_cap_inc_targeted_fleet_relief` | 567.152354 | 151 | 0 | 0.789738 | 298.5 / 405.38001 | 77.652354 | 219.5 | 0 | 810.76002 / 597 | 0.578125 |
| `post_cap_inc_full_fleet_relief` | 567.152354 | 151 | 0 | 0.789738 | 346.5 / 594.38001 | 29.652354 | 219.5 | 0 | 1188.76002 / 693 | 0.578125 |

### Per-Site Counterfactual Comparison (All 4 Scenarios)

| Site | Demand (h/wk) | Baseline Auto Frac | Same-Fleet (`<=S2` rem, Hum Alloc/Cap, Sat?) | Targeted Relief (`<=S2` rem, Hum Alloc/Cap, Sat?) | Full Relief (`<=S2` rem, Hum Alloc/Cap, Sat?) | Crew Freed Same / Targeted / Full |
| --- | ---: | ---: | --- | --- | --- | ---: |
| `earth-subsurface` | 120.198568 | 0.492506 | `0`, `50.5/53.700003`, ok | `0`, `50.5/53.700003`, ok | `0`, `67.75/95.700003`, ok | 39.5 / 39.5 / 39.5 |
| `moon-subsurface` | 91.486927 | 0.382425 | `5.794997`, `41.205003/41.205003`, SAT | `0`, `47/83.205003`, ok | `0`, `47/83.205003`, ok | 30.205003 / 36 / 36 |
| `mars-subsurface` | 95.299548 | 0.401886 | `2.524996`, `44.475004/44.475004`, SAT | `0`, `50/86.475004`, ok | `0`, `50/86.475004`, ok | 33.475004 / 36 / 36 |
| `earth-underwater` | 81.7512 | 0.418969 | `0`, `38/42`, ok | `0`, `38/42`, ok | `0`, `41/84`, ok | 27 / 27 / 27 |
| `orbital-station` | 81.814275 | 0.468308 | `15.5`, `21/21`, SAT | `0`, `36.5/42`, ok | `0`, `36.5/42`, ok | 7 / 22.5 / 22.5 |
| `satellite-platform` | 4 | 1 | `0`, `4/7`, ok | `0`, `4/7`, ok | `0`, `4/7`, ok | 0 / 0 / 0 |
| `sky-island` | 95.132218 | 0.500695 | `0`, `37/42`, ok | `0`, `37/42`, ok | `0`, `43/84`, ok | 26 / 26 / 26 |
| `earth-surface-rural-florida` | 89.769618 | 0.68809 | `0`, `17.5/28`, ok | `0`, `17.5/28`, ok | `0`, `34.75/70`, ok | 17.5 / 17.5 / 17.5 |
| `deep-space-ship` | 58.7 | 0.497445 | `0`, `18/21`, ok | `0`, `18/21`, ok | `0`, `22.5/42`, ok | 15 / 15 / 15 |

### Targeted 3-Site Relief vs Full 8-Site Relief

- **Saturated sites in `post_cap_inc_same_fleet`:** `moon-subsurface`, `mars-subsurface`, `orbital-station`
- **Added Pocket Pal capacity:** targeted `105` h/wk (`210` kWh/wk) vs full `294` h/wk (`588` kWh/wk) -> **saves `189` h/wk (`378` kWh/wk = `54` kWh/d; fraction `0.642857`)**.
- **Allocated Pocket Pal charging:** targeted `597` kWh/wk vs full `693` kWh/wk -> **saves `96` kWh/wk (`13.714286` kWh/d)** with **0 additional crew hours freed** (`219.5` vs `219.5` h/wk; `<= S2` cleared: `true`; exact `S3` floor: `true`; saturated sites: `0`).

### Cross-Class Performer Displacement & Read-Only Least-Displacement Sensitivity

- **`post_cap_inc_targeted_fleet_relief` vs `post_cap_inc_same_fleet`:** `3` h/wk shifts `fabrication_bay -> humanoid` (`+0` additional crew hours freed; `+6` kWh/wk charging).
- **`post_cap_inc_full_fleet_relief` vs `baseline_r0`:** `18.5` h/wk of baseline `fabrication_bay` work shifts to `humanoid` (`+0` additional crew hours freed).
- **`post_cap_inc_full_fleet_relief` vs `post_cap_inc_targeted_fleet_relief`:** `48` h/wk shifts `fabrication_bay -> humanoid` (`+0` additional crew hours freed; `+96` kWh/wk charging).
- **Read-only `least_displacement_sensitivity` (`retain_baseline_non_humanoid`):** `identical_portfolio_crew_hours_freed_all_scenarios=true`, `identical_per_site_crew_hours_all_scenarios=true`.

| Sensitivity Mode / Scenario | Crew Freed (h/wk) | Matches Standard? | Humanoid Alloc (Sens / Std) | Fab Bay Alloc (Sens / Std) | Baseline Non-Hum -> Hum Displaced | Charging Saved vs Std (kWh/wk) |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| `retain_baseline:baseline_r0` | 0 | `true` | 108.5 / 108.5 | 48.152354 / 48.152354 | 0 | 0 |
| `retain_baseline:post_cap_inc_same_fleet` | 195.680007 | `true` | 271.680007 / 271.680007 | 80.652354 / 80.652354 | 0 | 0 |
| `retain_baseline:post_cap_inc_targeted_fleet_relief` | 219.5 | `true` | 295.5 / 298.5 | 80.652354 / 77.652354 | 0 | 6 |
| `retain_baseline:post_cap_inc_full_fleet_relief` | 219.5 | `true` | 328 / 346.5 | 48.152354 / 29.652354 | 0 | 37 |

## Energy & Thermal Overlay + 14-Repo Deep-Space Ledger Sensitivity Delta

- **Florida seasonal solar / curtailed solar:** `444` / `355.2` / `488.4` kWh/d solar; `170.2` / `78` / `217.4` kWh/d curtailed.
- **Florida 5-repo compound campus midday load:** `31.351548` kWh/d base (`40.194292%` of wet-season `78` kWh/d curtailed; headroom `46.648452` kWh/d) vs `43.351548` kWh/d `+1` Pocket Pal (`55.578908%`, headroom `34.648452` kWh/d); continuous 24h `bioprinting-workbench` adds `+0.783591` kWh during the 4h storm outage.
- **OCE terrestrial workshop reference:** `5.65` kWh/d (`3.6` fab + `2.05` maint).
- **`deep-space-ship` 14-repo Ledger 1/2/4 sensitivity delta (frozen `deep-space-ship-ledgers-v2.json` unmodified, `physical_flight_ready=false`, `habitability_assessed=false`):**
  - Electrical ref: `318.036569` -> `311.047819` kWh/d (`-6.98875` kWh/d)
  - Primary heat load: `15.651524` -> `15.360326` kW (`-0.291198` kW)
  - Ledger 4 microgravity ECLSS overhead: `3.009499` -> `3.006903` kW; augmented heat load: `18.661022` -> `18.367228` kW
  - Water throughput: `186.4817` -> `185.9625` L/d (`-0.5192` L/d); At nominal 75% H2O / 50% O2 partial closure, tanked water endurance rises from 257.397911 to 258.116556 days (+0.718645 d), while transit endurance remains O2-limited at 238.095238 days (unchanged because crew O2 = 20.16 kg/d).

| `T_sink` (K) | `Q_rej` at 50 m² (kW) | Primary `A_req` v2 -> 14-repo (m²) | Primary Margin v2 -> 14-repo (kW) | +L4 `A_req` v2 -> 14-repo (m²) | +L4 Margin v2 -> 14-repo (kW) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 50 | 17.029767 | 45.953428 -> 45.09846 | 1.378244 -> 1.669442 | 54.789422 -> 53.926833 | -1.631255 -> -1.337461 |
| 200 | 13.188975 | 59.335634 -> 58.23169 | -2.462549 -> -2.171351 | 70.74478 -> 69.630994 | -5.472048 -> -5.178254 |
| 240 | 9.049329 | 86.478916 -> 84.869968 | -6.602194 -> -6.310997 | 103.107213 -> 101.483921 | -9.611693 -> -9.317899 |

## 12-Hallmark Longevity Evidence-Depth & Owner-Review Audit

- **Citation:** López-Otín et al. (2023), Hallmarks of aging: An expanding universe, Cell 186(2):243-278, doi:10.1016/j.cell.2022.11.001
- **Covered / research-covered hallmarks:** 12/12 covered, 12/12 research-covered (uncovered: none)
- **Thin-evidence hallmarks (5/12, `settlement-004` predicate preserved):** `telomere_attrition`, `epigenetic_alterations`, `loss_of_proteostasis`, `disabled_macroautophagy`, `dysbiosis`
- **Key evidence-depth invariants:** `E0`-only hallmarks: 0/12 (none) | single-repo hallmarks: 0/12 (none) | `E4_human_or_lifespan` claimed: 0/12 (none)
- **Unique longevity links (38 total) by `owner_review_status`:** `pending=33`, `reviewed_with_claim_limits=0`, `not_applicable_synthetic_or_curriculum=5`
- **Unique longevity-linked task hours:** `256` h/wk (automated: `124`, crew: `132`, `<= S2` crew: `24`)

| Hallmark | Non-Ed Links | Non-Ed Repos | Highest Research Depth | Thin? | Pending / Reviewed | Lab (h/wk) | Auto (h/wk) | Crew (h/wk) |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |
| `genomic_instability` | 4 | 3 | `E3_in_vivo_model` | `false` | 4 / 0 | 84 | 40 | 44 |
| `telomere_attrition` | 2 | 2 | `E3_in_vivo_model` | `true` | 2 / 0 | 87.5 | 41.5 | 46 |
| `epigenetic_alterations` | 3 | 3 | `E1_in_vitro_or_correlative` | `true` | 3 / 0 | 87.5 | 41.5 | 46 |
| `loss_of_proteostasis` | 2 | 2 | `E3_in_vivo_model` | `true` | 2 / 0 | 87.5 | 41.5 | 46 |
| `disabled_macroautophagy` | 2 | 2 | `E3_in_vivo_model` | `true` | 2 / 0 | 101.5 | 55.5 | 46 |
| `deregulated_nutrient_sensing` | 3 | 3 | `E3_in_vivo_model` | `false` | 3 / 0 | 101.5 | 55.5 | 46 |
| `mitochondrial_dysfunction` | 4 | 3 | `E3_in_vivo_model` | `false` | 3 / 0 | 87.5 | 41.5 | 46 |
| `cellular_senescence` | 4 | 3 | `E3_in_vivo_model` | `false` | 4 / 0 | 87.5 | 41.5 | 46 |
| `stem_cell_exhaustion` | 4 | 3 | `E3_in_vivo_model` | `false` | 3 / 0 | 153 | 56 | 97 |
| `altered_intercellular_communication` | 5 | 4 | `E3_in_vivo_model` | `false` | 3 / 0 | 122.5 | 62.5 | 60 |
| `chronic_inflammation` | 3 | 2 | `E3_in_vivo_model` | `false` | 3 / 0 | 87.5 | 41.5 | 46 |
| `dysbiosis` | 2 | 2 | `E3_in_vivo_model` | `true` | 2 / 0 | 87.5 | 41.5 | 46 |

## Standing Gates & Non-Readiness Boundaries

- BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, nonHabitable=true).
- Sustainability remains not_assessed across all 9 settlement-005 sites.
- deep-space-ship remains in comparative_transit_ledger operations bookkeeping via frozen 5/5 synthetic ledgers in examples/settlement-004/deep-space-ship-ledgers-v2.json (unmodified; 14-repo Ledger 1/2/4 sensitivity delta is read-only overlay bookkeeping), with physical_flight_ready=false and habitability_assessed=false.
- All 6 pruned settlement-004 repositories are retained read-only in scenario.retired_repos; live dependencies are restricted strictly to the 14 active contributing_repos (0 dangling retired-repo dependencies).
- All hardware performers (humanoid, drone, construction_equipment, fabrication_bay) remain R0 / simulation-only; physical_operation_authorized=false and no physical operation is authorized.
- Counterfactual CAP-INC scenarios are simulation-only sensitivity replays (readiness=R0, physical_operation_authorized=false, sterile_fluid_path=false, BG-001..015 UNRESOLVED) and do not authorize wet-lab, sterile fluid-path, agronomic, electrical, or hardware deployment.
- All longevity links, evidence_depth grades, and owner_review_status annotations are literature-evidence-only, in-silico, or synthetic fixtures with zero E4_human_or_lifespan claims; no clinical, wet-lab protocol, therapeutic, or anti-aging readiness is claimed.
- Owner review and approval of synthetic settlement-005 weekly operations allocation, energy/thermal overlay, and empirical longevity links pending (AI-assisted personal hobby and learning prototype).
- Full deduplicated gate registry (103 entries across standing and all 14 active contributing repositories) is preserved in `allocation.json`.
