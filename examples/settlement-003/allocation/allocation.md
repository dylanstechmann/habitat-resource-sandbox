# Settlement-003 Operations & Longevity Allocation — `settlement-003`

> **AI-assisted personal hobby and learning prototype.** All weekly task hours,
> performer capacities, humanoid skill gaps, `settlement-002` crosschecks, and
> longevity hallmark links are synthetic and illustrative. `BG-001..015` remain
> **UNRESOLVED**, `sustainability` remains **`not_assessed`**, `deep-space-ship`
> remains **`exploratory_deferred`**, and all hardware remains **R0 / simulation-only**.
> No clinical, wet-lab protocol, therapeutic, habitation, life-support, agronomic,
> fabrication, or construction readiness is claimed.

## Scenario & Input Provenance

- **Schema:** `settlement-operations-allocation/1`
- **Scenario ID:** `settlement-003` (`horizon: week`)
- **Scenario SHA-256:** `c5ec0463af9f6ed752ff8cb39713ca837bd8c80b98f7d0114fa46f3c4c8219c6`
- **Base balance (`settlement-002`) SHA-256:** `4fe6768685526a8d5005e8c58a54e7e8ad267840a3a6e5f7844d7a89258eb736`
- **Contributions validated:** 15
- **Sites:** 9 | **Task definitions:** 62 | **Expanded `(task, site)` units:** 235
- **Capabilities:** 30 | **Longevity links:** 19
- **Total weekly demand:** `740.501` h/wk (automated: `292.8135` h/wk, crew: `447.6875` h/wk, unallocated: `0` h/wk, automation fraction: `0.395426`)
- **Sustainability:** `not_assessed`

## Per-Site Allocation Summary

| Site | Tier | Units | Demand (h/wk) | Automated (h/wk) | Crew (h/wk) | Unallocated (h/wk) | Auto Fraction | `settlement-002` Crosscheck |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `earth-subsurface` | `priority_integrated` | 40 | 139.37395 | 53.49895 | 85.875 | 0 | 0.383852 | `exceeds_settlement_002_surplus` |
| `moon-subsurface` | `priority_integrated` | 32 | 106.369427 | 33.306927 | 73.0625 | 0 | 0.313125 | `within_settlement_002_surplus` |
| `mars-subsurface` | `priority_integrated` | 33 | 109.682048 | 36.619548 | 73.0625 | 0 | 0.33387 | `within_settlement_002_surplus` |
| `earth-underwater` | `comparative_exploration` | 32 | 96.6337 | 32.5712 | 64.0625 | 0 | 0.337058 | `within_settlement_002_surplus` |
| `orbital-station` | `comparative_exploration` | 33 | 93.696775 | 34.134275 | 59.5625 | 0 | 0.364306 | `exceeds_settlement_002_surplus` |
| `satellite-platform` | `comparative_exploration` | 2 | 4 | 4 | 0 | 0 | 1 | `within_settlement_002_surplus` |
| `sky-island` | `comparative_exploration` | 37 | 105.9951 | 41.9326 | 64.0625 | 0 | 0.395609 | `within_settlement_002_surplus` |
| `earth-surface-rural-florida` | `terrestrial_field_site` | 26 | 84.75 | 56.75 | 28 | 0 | 0.669617 | `no_baseline` |
| `deep-space-ship` | `exploratory_deferred` | 0 | 0 | 0 | 0 | 0 | 0 | `no_baseline` |

### Weekly Hours by Performer Class

| Site | `crew` | `humanoid` | `drone` | `construction_equipment` | `fabrication_bay` | `software_agent` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `earth-subsurface` | 85.875 | 27.25 | 3 | 0 | 5.74895 | 17.5 |
| `moon-subsurface` | 73.0625 | 12.5 | 0 | 0 | 6.806927 | 14 |
| `mars-subsurface` | 73.0625 | 12.5 | 0 | 0 | 6.619548 | 17.5 |
| `earth-underwater` | 64.0625 | 15.5 | 0 | 0 | 3.0712 | 14 |
| `orbital-station` | 59.5625 | 15.5 | 0 | 0 | 4.634275 | 14 |
| `satellite-platform` | 0 | 4 | 0 | 0 | 0 | 0 |
| `sky-island` | 64.0625 | 15.5 | 3 | 0 | 5.9326 | 17.5 |
| `earth-surface-rural-florida` | 28 | 6 | 5 | 23 | 11.25 | 11.5 |
| `deep-space-ship` | 0 | 0 | 0 | 0 | 0 | 0 |
| **Total** | **447.6875** | **108.75** | **11** | **23** | **44.0635** | **106** |

## Humanoid Skill Gaps (`<= S2_human_in_loop`)

> Evaluates every (task, site) unit with safety_class <= S2_human_in_loop and (crew_hours + unallocated_hours) > 0 against the union of skills across active humanoid capabilities (initial hours_per_week > 0) at that site. Multi-skill tasks list each missing prerequisite skill, so per-skill crew_and_unallocated_hours_per_week totals overlap for tasks missing multiple skills and must not be summed as disjoint hours; automating a multi-skill task requires acquiring every missing prerequisite skill. S3_crew_judgement_only tasks are intentionally excluded because they are never automatable.

- **Unique `<= S2_human_in_loop` crew + unallocated workload:** `330.1875` h/wk

| Rank | Skill | Crew + Unallocated (h/wk) | Sites | Tasks | Longevity-Linked Tasks |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | `instrument_operation` | 152.1875 | 7 | 8 | 5 |
| 2 | `liquid_handling` | 81 | 6 | 3 | 2 |
| 3 | `planting_harvesting` | 58 | 7 | 4 | 0 |
| 4 | `data_review_evidence` | 35 | 6 | 2 | 2 |
| 5 | `irrigation_maintenance` | 28 | 7 | 4 | 0 |
| 6 | `sterile_technique` | 21 | 6 | 1 | 1 |

## `settlement-002` Baseline Crosscheck

Compares allocated weekly `humanoid` and `crew` hours against `settlement-002` net weekly surpluses (`robot_hours_per_day.net × 7` and `crew_hours_per_day.net × 7` from `examples/settlement-002/balance/multisite-balance.json`).

| Site | Tier | Baseline Robot Surplus (h/wk) | Allocated Humanoid (h/wk) | Humanoid Exceeds? | Baseline Crew Surplus (h/wk) | Allocated Crew (h/wk) | Crew Exceeds? | Status |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | --- |
| `earth-subsurface` | `priority_integrated` | 24.581718 | 27.25 | `true` | 653.803332 | 85.875 | `false` | `exceeds_settlement_002_surplus` |
| `moon-subsurface` | `priority_integrated` | 14.611926 | 12.5 | `false` | 692.431663 | 73.0625 | `false` | `within_settlement_002_surplus` |
| `mars-subsurface` | `priority_integrated` | 20.315533 | 12.5 | `false` | 688.636662 | 73.0625 | `false` | `within_settlement_002_surplus` |
| `earth-underwater` | `comparative_exploration` | 27.990186 | 15.5 | `false` | 744.636669 | 64.0625 | `false` | `within_settlement_002_surplus` |
| `orbital-station` | `comparative_exploration` | 13.219472 | 15.5 | `true` | 761.086669 | 59.5625 | `false` | `exceeds_settlement_002_surplus` |
| `satellite-platform` | `comparative_exploration` | 7 | 4 | `false` | 0 | 0 | `false` | `within_settlement_002_surplus` |
| `sky-island` | `comparative_exploration` | 28.865186 | 15.5 | `false` | 726.436669 | 64.0625 | `false` | `within_settlement_002_surplus` |
| `earth-surface-rural-florida` | `terrestrial_field_site` | n/a | 6 | n/a | n/a | 28 | n/a | `no_baseline` |
| `deep-space-ship` | `exploratory_deferred` | n/a | 0 | n/a | n/a | 0 | n/a | `no_baseline` |

## Longevity Hallmarks Coverage Matrix

- **Citation:** López-Otín et al. (2023), Hallmarks of aging: An expanding universe, Cell 186(2):243-278, doi:10.1016/j.cell.2022.11.001
- **Covered hallmarks (any `longevity_link`):** 11/12
- **Research-covered hallmarks (non-`education_training`):** 7/12
- **Uncovered hallmarks:** `dysbiosis`
- **Research-uncovered hallmarks (uncovered or `education_training`-only):** `telomere_attrition`, `loss_of_proteostasis`, `disabled_macroautophagy`, `chronic_inflammation`, `dysbiosis`

> Maps all 12 López-Otín et al. (2023) aging hallmarks across all 15 contribution longevity_links and task longevity_hallmarks tags. Per-hallmark hours sum across all (task, site) units whose task.longevity_hallmarks includes that hallmark; multi-hallmark tasks contribute to every hallmark they tag and are therefore non-disjoint across rows. All entries are literature-evidence-only, in-silico, or synthetic fixtures; no biological, clinical, or therapeutic claim is made.

| Hallmark | Covered | Research Covered | Repos | Non-Educational Repos | Approaches | Evidence Levels | Links | Tasks | Lab (h/wk) | Auto (h/wk) | Crew (h/wk) | Unalloc (h/wk) |
| --- | --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `genomic_instability` | `true` | `true` | `base-editing-evidence`, `regen-workbench`, `uniStemCourseSimulators` | `base-editing-evidence`, `regen-workbench` | `education_training`, `gene_editing` | `literature_evidence_only` | 4 | 5 | 73.5 | 35 | 38.5 | 0 |
| `telomere_attrition` | `true` | `false` | `uniStemCourseSimulators` | — | `education_training` | `literature_evidence_only` | 1 | 1 | 14 | 0 | 14 | 0 |
| `epigenetic_alterations` | `true` | `true` | `regen-workbench`, `uniStemCourseSimulators` | `regen-workbench` | `education_training`, `in_vitro_models` | `literature_evidence_only` | 2 | 3 | 49 | 21 | 28 | 0 |
| `loss_of_proteostasis` | `true` | `false` | `uniStemCourseSimulators` | — | `education_training` | `literature_evidence_only` | 1 | 1 | 14 | 0 | 14 | 0 |
| `disabled_macroautophagy` | `true` | `false` | `uniStemCourseSimulators` | — | `education_training` | `literature_evidence_only` | 1 | 1 | 14 | 0 | 14 | 0 |
| `deregulated_nutrient_sensing` | `true` | `true` | `regen-workbench`, `uniStemCourseSimulators` | `regen-workbench` | `education_training`, `pharmacological` | `literature_evidence_only` | 2 | 3 | 49 | 21 | 28 | 0 |
| `mitochondrial_dysfunction` | `true` | `true` | `open-perfusion-rig`, `organoid-oxygen-lab`, `regen-workbench`, `uniStemCourseSimulators` | `open-perfusion-rig`, `organoid-oxygen-lab`, `regen-workbench` | `education_training`, `in_vitro_models`, `pharmacological` | `in_silico_model`, `literature_evidence_only`, `synthetic_fixture` | 6 | 6 | 103 | 39 | 64 | 0 |
| `cellular_senescence` | `true` | `true` | `organoid-phenotyping`, `regen-workbench`, `uniStemCourseSimulators` | `organoid-phenotyping`, `regen-workbench` | `education_training`, `in_vitro_models` | `in_silico_model`, `literature_evidence_only`, `synthetic_fixture` | 4 | 8 | 138.6875 | 21 | 117.6875 | 0 |
| `stem_cell_exhaustion` | `true` | `true` | `bioprinting-workbench`, `organoid-phenotyping`, `uniStemCourseSimulators` | `bioprinting-workbench`, `organoid-phenotyping` | `education_training`, `in_vitro_models`, `tissue_engineering` | `in_silico_model`, `literature_evidence_only`, `synthetic_fixture` | 5 | 9 | 193.6875 | 30 | 163.6875 | 0 |
| `altered_intercellular_communication` | `true` | `true` | `artificial-womb-models`, `open-perfusion-rig`, `uniStemCourseSimulators` | `artificial-womb-models`, `open-perfusion-rig` | `education_training`, `organ_replacement_or_perfusion` | `in_silico_model`, `literature_evidence_only`, `synthetic_fixture` | 4 | 5 | 45.92 | 25.92 | 20 | 0 |
| `chronic_inflammation` | `true` | `false` | `uniStemCourseSimulators` | — | `education_training` | `literature_evidence_only` | 1 | 1 | 14 | 0 | 14 | 0 |
| `dysbiosis` | `false` | `false` | — | — | — | — | 0 | 0 | 0 | 0 | 0 | 0 |

## Standing Gates & Non-Readiness Boundaries

- BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, nonHabitable=true).
- Sustainability remains not_assessed across all 9 settlement-003 sites.
- Integrated deep-space-ship remains exploratory_deferred pending the five physical ledgers in examples/spaceship-concept-boundary.json.
- All hardware performers (humanoid, drone, construction_equipment, fabrication_bay) remain R0 / simulation-only; no physical operation is authorized.
- All longevity links and hallmark mappings are synthetic, in-silico, or literature-evidence-only; no clinical, wet-lab protocol, therapeutic, or anti-aging readiness is claimed.
- Owner review and approval of synthetic settlement-003 weekly operations allocation pending (AI-assisted personal hobby and learning prototype).
- Full deduplicated gate registry (83 entries across standing and all 15 contributing repositories) is preserved in `allocation.json`.
