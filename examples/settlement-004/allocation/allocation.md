# Settlement-004 Operations, Longevity & Counterfactual CAP-INC Allocation — `settlement-004`

> **AI-assisted personal hobby and learning prototype.** All weekly task hours,
> performer capacities, humanoid skill gaps, counterfactual `CAP-INC` replays,
> `settlement-002` crosschecks, and longevity `evidence_depth` links are synthetic
> and illustrative. `BG-001..015` remain **UNRESOLVED**, `sustainability` remains
> **`not_assessed`**, `physical_flight_ready` remains **`false`**,
> `habitability_assessed` remains **`false`**, `sterile_fluid_path` remains
> **`false`**, and all hardware remains **R0 / simulation-only**
> (`physical_operation_authorized=false`). No flight, clinical, wet-lab protocol,
> therapeutic, habitation, life-support, agronomic, fabrication, or construction
> readiness is claimed.

## Scenario & Input Provenance

- **Schema:** `settlement-operations-allocation/2`
- **Scenario ID:** `settlement-004` (`horizon: week`)
- **Scenario SHA-256:** `a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b`
- **Base scenario (`settlement-003`) SHA-256:** `c5ec0463af9f6ed752ff8cb39713ca837bd8c80b98f7d0114fa46f3c4c8219c6` (allocation: `03122bf6e83c49f1d98fe61b181196f859a70617f59e6a5668a1f9b4c1a41fac`)
- **Base balance (`settlement-002`) SHA-256:** `4fe6768685526a8d5005e8c58a54e7e8ad267840a3a6e5f7844d7a89258eb736`
- **Contributions validated:** 20
- **Sites:** 9 | **Task definitions:** 88 | **Expanded `(task, site)` units:** 341
- **Capabilities:** 32 | **Longevity links:** 35
- **Total weekly demand:** `911.079854` h/wk (automated: `401.392354` h/wk, crew: `509.6875` h/wk, unallocated: `0` h/wk, automation fraction: `0.440568`)
- **Boundary flags:** `sustainability: not_assessed`, `physical_flight_ready: false`, `habitability_assessed: false`

## Per-Site Allocation Summary

| Site | Tier | Units | Demand (h/wk) | Automated (h/wk) | Crew (h/wk) | Unallocated (h/wk) | Auto Fraction | `settlement-002` Crosscheck |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `earth-subsurface` | `priority_integrated` | 52 | 157.893568 | 67.018568 | 90.875 | 0 | 0.424454 | `exceeds_settlement_002_surplus` |
| `moon-subsurface` | `priority_integrated` | 43 | 121.869427 | 43.806927 | 78.0625 | 0 | 0.359458 | `within_settlement_002_surplus` |
| `mars-subsurface` | `priority_integrated` | 45 | 125.682048 | 47.119548 | 78.5625 | 0 | 0.374911 | `within_settlement_002_surplus` |
| `earth-underwater` | `comparative_exploration` | 43 | 112.1337 | 43.0712 | 69.0625 | 0 | 0.384106 | `within_settlement_002_surplus` |
| `orbital-station` | `comparative_exploration` | 44 | 109.196775 | 44.634275 | 64.5625 | 0 | 0.408751 | `exceeds_settlement_002_surplus` |
| `satellite-platform` | `comparative_exploration` | 2 | 4 | 4 | 0 | 0 | 1 | `within_settlement_002_surplus` |
| `sky-island` | `comparative_exploration` | 49 | 124.514718 | 55.452218 | 69.0625 | 0 | 0.445347 | `within_settlement_002_surplus` |
| `earth-surface-rural-florida` | `terrestrial_field_site` | 27 | 87.769618 | 59.769618 | 28 | 0 | 0.680983 | `no_baseline` |
| `deep-space-ship` | `comparative_transit_ledger` | 36 | 68.02 | 36.52 | 31.5 | 0 | 0.536901 | `no_baseline` |

### Weekly Hours by Performer Class

| Site | `crew` | `humanoid` | `drone` | `construction_equipment` | `fabrication_bay` | `software_agent` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `earth-subsurface` | 90.875 | 26.25 | 3 | 0 | 9.768568 | 28 |
| `moon-subsurface` | 78.0625 | 12.5 | 0 | 0 | 6.806927 | 24.5 |
| `mars-subsurface` | 78.5625 | 12.5 | 0 | 0 | 6.619548 | 28 |
| `earth-underwater` | 69.0625 | 15.5 | 0 | 0 | 3.0712 | 24.5 |
| `orbital-station` | 64.5625 | 15.5 | 0 | 0 | 4.634275 | 24.5 |
| `satellite-platform` | 0 | 4 | 0 | 0 | 0 | 0 |
| `sky-island` | 69.0625 | 18.5 | 3 | 0 | 5.952218 | 28 |
| `earth-surface-rural-florida` | 28 | 5.25 | 5 | 23 | 15.019618 | 11.5 |
| `deep-space-ship` | 31.5 | 7.5 | 0 | 0 | 2.02 | 27 |
| **Total** | **509.6875** | **117.5** | **11** | **23** | **53.892354** | **196** |

## Humanoid Skill Gaps (`<= S2_human_in_loop`)

> Evaluates every (task, site) unit with safety_rank[safety_class] <= safety_rank['S2_human_in_loop'] and (crew_hours + unallocated_hours) > 0 against the union of skills across active humanoid capabilities (initial hours_per_week > 0) at that site. Multi-skill tasks list each missing prerequisite skill, so per-skill crew_and_unallocated_hours_per_week values overlap for tasks missing multiple skills: both the non-disjoint sum across ranked skills and the unique <= S2_human_in_loop ceiling are reported explicitly. Automating a multi-skill task requires acquiring every missing prerequisite skill. S3_crew_judgement_only tasks are intentionally excluded because they are never automatable.

- **Unique `<= S2_human_in_loop` crew + unallocated ceiling:** `345.1875` h/wk
- **Non-disjoint sum across ranked prerequisite skills:** `392.1875` h/wk

| Rank | Skill | Crew + Unallocated (h/wk) | Sites | Tasks | Longevity-Linked Tasks |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | `instrument_operation` | 156.1875 | 8 | 9 | 5 |
| 2 | `liquid_handling` | 89 | 7 | 5 | 2 |
| 3 | `planting_harvesting` | 61 | 8 | 5 | 0 |
| 4 | `data_review_evidence` | 35 | 6 | 2 | 2 |
| 5 | `irrigation_maintenance` | 30 | 8 | 5 | 0 |
| 6 | `sterile_technique` | 21 | 6 | 1 | 1 |

## `settlement-002` Baseline Crosscheck

Compares allocated weekly `humanoid` and `crew` hours against `settlement-002` net weekly surpluses (`robot_hours_per_day.net × 7` and `crew_hours_per_day.net × 7` from `examples/settlement-002/balance/multisite-balance.json`).

| Site | Tier | Baseline Robot Surplus (h/wk) | Allocated Humanoid (h/wk) | Humanoid Exceeds? | Baseline Crew Surplus (h/wk) | Allocated Crew (h/wk) | Crew Exceeds? | Status |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | --- |
| `earth-subsurface` | `priority_integrated` | 24.581718 | 26.25 | `true` | 653.803332 | 90.875 | `false` | `exceeds_settlement_002_surplus` |
| `moon-subsurface` | `priority_integrated` | 14.611926 | 12.5 | `false` | 692.431663 | 78.0625 | `false` | `within_settlement_002_surplus` |
| `mars-subsurface` | `priority_integrated` | 20.315533 | 12.5 | `false` | 688.636662 | 78.5625 | `false` | `within_settlement_002_surplus` |
| `earth-underwater` | `comparative_exploration` | 27.990186 | 15.5 | `false` | 744.636669 | 69.0625 | `false` | `within_settlement_002_surplus` |
| `orbital-station` | `comparative_exploration` | 13.219472 | 15.5 | `true` | 761.086669 | 64.5625 | `false` | `exceeds_settlement_002_surplus` |
| `satellite-platform` | `comparative_exploration` | 7 | 4 | `false` | 0 | 0 | `false` | `within_settlement_002_surplus` |
| `sky-island` | `comparative_exploration` | 28.865186 | 18.5 | `false` | 726.436669 | 69.0625 | `false` | `within_settlement_002_surplus` |
| `earth-surface-rural-florida` | `terrestrial_field_site` | n/a | 5.25 | n/a | n/a | 28 | n/a | `no_baseline` |
| `deep-space-ship` | `comparative_transit_ledger` | n/a | 7.5 | n/a | n/a | 31.5 | n/a | `no_baseline` |

## Counterfactual `CAP-INC` Simulation (Simulation-Only / R0)

> **Boundary flags:** `counterfactual_simulation_only=true`, `readiness=R0`, `physical_operation_authorized=false`, `sterile_fluid_path=false`, `gates_status=BG-001..015 UNRESOLVED`.
> Counterfactual simulation only (readiness=R0, physical_operation_authorized=false, sterile_fluid_path=false, BG-001..015 UNRESOLVED). Re-runs the exact deterministic settlement-004 allocator engine in memory across three scenarios: (1) baseline_r0 (unmodified 20-repo contributions); (2) post_cap_inc_same_fleet (adds the 5 hardware gap skills instrument_operation, liquid_handling, planting_harvesting, irrigation_maintenance, sterile_technique to active humanoid capabilities excluding satellite-platform, and models CAP-INC-04 software triage split by evaluating organoid-phenotyping:mask-qc-provenance-audit-* at S0_software_only, keeping baseline humanoid weekly hour pools unchanged to expose capacity saturation); and (3) post_cap_inc_with_fleet_relief (same CAP-INC-01..06 unlocks plus +1 Pocket Pal unit: +42 h/wk on gravity/terrestrial sites earth-subsurface, moon-subsurface, mars-subsurface, earth-underwater, sky-island, earth-surface-rural-florida; +21 h/wk on microgravity sites orbital-station and deep-space-ship; 0 h/wk on satellite-platform).

### Portfolio Summary

| Scenario | Demand (h/wk) | Automated (h/wk) | Crew (h/wk) | Auto Fraction | Humanoid Alloc / Cap (h/wk) | Crew Freed vs Baseline (h/wk) | Unique Longevity Auto Fraction |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline_r0` | 911.079854 | 401.392354 | 509.6875 | 0.440568 | 117.5 / 300.38001 | 0 | 0.408533 |
| `post_cap_inc_same_fleet` | 911.079854 | 635.272364 | 275.80749 | 0.697274 | 283.88001 / 300.38001 | 233.88001 | 0.638338 |
| `post_cap_inc_with_fleet_relief` | 911.079854 | 736.267354 | 174.8125 | 0.808126 | 420.875 / 594.38001 | 334.875 | 0.728044 |

### Per-Site Counterfactual Comparison

| Site | Demand (h/wk) | Baseline Auto Frac | Same-Fleet Auto Frac (Hum Alloc/Cap, Sat?) | Fleet-Relief Auto Frac (Hum Alloc/Cap, Sat?) | Crew Freed Same / Relief (h/wk) |
| --- | ---: | ---: | --- | --- | ---: |
| `earth-subsurface` | 157.893568 | 0.424454 | 0.740806 (`53.700003/53.700003`, SAT) | 0.851166 (`76.375/95.700003`, ok) | 49.950003 / 67.375 |
| `moon-subsurface` | 121.869427 | 0.359458 | 0.638076 (`41.205003/41.205003`, SAT) | 0.815376 (`62.8125/83.205003`, ok) | 33.955003 / 55.5625 |
| `mars-subsurface` | 125.682048 | 0.374911 | 0.671095 (`44.475004/44.475004`, SAT) | 0.816999 (`62.8125/86.475004`, ok) | 37.225004 / 55.5625 |
| `earth-underwater` | 112.1337 | 0.384106 | 0.694004 (`42/42`, SAT) | 0.799347 (`56.8125/84`, ok) | 34.75 / 46.5625 |
| `orbital-station` | 109.196775 | 0.408751 | 0.507197 (`21/21`, SAT) | 0.69951 (`42/42`, SAT) | 10.75 / 31.75 |
| `satellite-platform` | 4 | 1 | 1 (`4/7`, ok) | 1 (`4/7`, ok) | 0 / 0 |
| `sky-island` | 124.514718 | 0.445347 | 0.72443 (`42/42`, SAT) | 0.811267 (`58.8125/84`, ok) | 34.75 / 45.5625 |
| `earth-surface-rural-florida` | 87.769618 | 0.680983 | 0.880369 (`17.5/28`, ok) | 0.880369 (`34.75/70`, ok) | 17.5 / 17.5 |
| `deep-space-ship` | 68.02 | 0.536901 | 0.757424 (`18/21`, ok) | 0.757424 (`22.5/42`, ok) | 15 / 15 |

## Longevity Hallmarks Coverage & Evidence-Depth Matrix

- **Citation:** López-Otín et al. (2023), Hallmarks of aging: An expanding universe, Cell 186(2):243-278, doi:10.1016/j.cell.2022.11.001
- **Covered hallmarks (any `longevity_link`):** 12/12
- **Research-covered hallmarks (non-educational):** 12/12
- **Uncovered hallmarks:** none
- **Research-uncovered hallmarks:** none
- **Thin-evidence hallmarks (7/12):** `telomere_attrition`, `epigenetic_alterations`, `loss_of_proteostasis`, `disabled_macroautophagy`, `deregulated_nutrient_sensing`, `chronic_inflammation`, `dysbiosis`
- **`E4_human_or_lifespan` claimed hallmarks:** none
- **Unique longevity-linked task hours:** `453.4275` h/wk (automated: `185.24` h/wk, crew: `268.1875` h/wk, `<= S2` crew: `149.6875` h/wk)

> Maps all 12 López-Otín et al. (2023) aging hallmarks across all 20 contribution longevity_links (including structured evidence_depth grades) and task longevity_hallmarks tags. Per-hallmark hours sum across all (task, site) units whose task.longevity_hallmarks includes that hallmark and are therefore non-disjoint across hallmarks; top-level unique_longevity_* totals deduplicate multi-hallmark tasks. highest_evidence_depth and highest_research_evidence_depth rank grades by scenario.evidence_depth_grades order (E4_human_or_lifespan strongest to curriculum_only lightest). thin_evidence_flag is true whenever highest_research_evidence_depth is null or in {E0_hypothesis_or_slogan, E1_in_vitro_or_correlative, in_silico_or_synthetic_only} OR non_educational_link_count <= 2. All entries are literature-evidence-only, in-silico, or synthetic fixtures; no biological, clinical, or therapeutic claim is made.

| Hallmark | Research Covered | Non-Ed Links | Highest Depth | Highest Research Depth | Thin? | Thin Reason | Non-Ed Repos | Lab (h/wk) | Auto (h/wk) | Crew (h/wk) |
| --- | --- | ---: | --- | --- | --- | --- | --- | ---: | ---: | ---: |
| `genomic_instability` | `true` | 3 | `E3_in_vivo_model` | `E3_in_vivo_model` | `false` | none | `base-editing-evidence`, `regen-workbench` | 84 | 40 | 44 |
| `telomere_attrition` | `true` | 1 | `E0_hypothesis_or_slogan` | `E0_hypothesis_or_slogan` | `true` | highest_research_evidence_depth=E0_hypothesis_or_slogan (< E2_target_engagement); non_educational_link_count=1 (<= 2) | `geroscience-compound-atlas` | 47.5 | 17.5 | 30 |
| `epigenetic_alterations` | `true` | 2 | `E1_in_vitro_or_correlative` | `E1_in_vitro_or_correlative` | `true` | highest_research_evidence_depth=E1_in_vitro_or_correlative (< E2_target_engagement); non_educational_link_count=2 (<= 2) | `geroscience-compound-atlas`, `regen-workbench` | 87.5 | 41.5 | 46 |
| `loss_of_proteostasis` | `true` | 1 | `E0_hypothesis_or_slogan` | `E0_hypothesis_or_slogan` | `true` | highest_research_evidence_depth=E0_hypothesis_or_slogan (< E2_target_engagement); non_educational_link_count=1 (<= 2) | `geroscience-compound-atlas` | 47.5 | 17.5 | 30 |
| `disabled_macroautophagy` | `true` | 1 | `E3_in_vivo_model` | `E3_in_vivo_model` | `true` | non_educational_link_count=1 (<= 2) | `geroscience-compound-atlas` | 61.5 | 31.5 | 30 |
| `deregulated_nutrient_sensing` | `true` | 2 | `E3_in_vivo_model` | `E3_in_vivo_model` | `true` | non_educational_link_count=2 (<= 2) | `geroscience-compound-atlas`, `regen-workbench` | 101.5 | 55.5 | 46 |
| `mitochondrial_dysfunction` | `true` | 6 | `E3_in_vivo_model` | `E3_in_vivo_model` | `false` | none | `geroscience-compound-atlas`, `open-perfusion-rig`, `organoid-oxygen-lab`, `regen-workbench` | 143.5 | 61.5 | 82 |
| `cellular_senescence` | `true` | 6 | `E3_in_vivo_model` | `E3_in_vivo_model` | `false` | none | `geroscience-compound-atlas`, `organoid-phenotyping`, `regen-workbench`, `senescence-module-score`, `senolytic-likeness-screen` | 214.1875 | 68 | 146.1875 |
| `stem_cell_exhaustion` | `true` | 6 | `E3_in_vivo_model` | `E3_in_vivo_model` | `false` | none | `anagen`, `bioprinting-workbench`, `geroscience-compound-atlas`, `organoid-phenotyping` | 244.6875 | 58 | 186.6875 |
| `altered_intercellular_communication` | `true` | 5 | `E2_target_engagement` | `E2_target_engagement` | `false` | none | `anagen`, `artificial-womb-models`, `geroscience-compound-atlas`, `open-perfusion-rig` | 97.24 | 53.24 | 44 |
| `chronic_inflammation` | `true` | 2 | `E3_in_vivo_model` | `E3_in_vivo_model` | `true` | non_educational_link_count=2 (<= 2) | `geroscience-compound-atlas`, `senescence-module-score` | 68.5 | 31.5 | 37 |
| `dysbiosis` | `true` | 1 | `E3_in_vivo_model` | `E3_in_vivo_model` | `true` | non_educational_link_count=1 (<= 2) | `geroscience-compound-atlas` | 47.5 | 17.5 | 30 |

## Standing Gates & Non-Readiness Boundaries

- BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, nonHabitable=true).
- Sustainability remains not_assessed across all 9 settlement-004 sites.
- deep-space-ship enters comparative_transit_ledger operations bookkeeping via 5/5 synthetic ledgers in examples/settlement-004/deep-space-ship-ledgers-v2.json, with physical_flight_ready=false and habitability_assessed=false.
- All hardware performers (humanoid, drone, construction_equipment, fabrication_bay) remain R0 / simulation-only; physical_operation_authorized=false and no physical operation is authorized.
- Counterfactual CAP-INC scenarios are simulation-only sensitivity replays (readiness=R0, physical_operation_authorized=false, sterile_fluid_path=false, BG-001..015 UNRESOLVED) and do not authorize wet-lab, sterile fluid-path, agronomic, or hardware deployment.
- All longevity links and evidence_depth grades are literature-evidence-only, in-silico, or synthetic fixtures with zero E4_human_or_lifespan claims; no clinical, wet-lab protocol, therapeutic, or anti-aging readiness is claimed.
- Owner review and approval of synthetic settlement-004 weekly operations allocation pending (AI-assisted personal hobby and learning prototype).
- Full deduplicated gate registry (119 entries across standing and all 20 contributing repositories) is preserved in `allocation.json`.
