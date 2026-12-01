# Multi-Site Settlement Balance Report — `settlement-002`

> **AI-assisted, synthetic hobby/learning artifact.** Sustainability is `not_assessed`,
> `BG-001..015` remain UNRESOLVED, and integrated `deep-space-ship` remains deferred.
> Unassessed resources are counted explicitly per site and never imputed.
> No physical, habitation, life-support, clinical, biological, agronomic, or construction readiness is claimed.

## Scenario summary

- **Scenario ID:** `settlement-002`
- **Scenario SHA-256:** `6ea84242c01b3dfdb44ce62723e6de99651c0ccab531f7f120cfd0ea1b35e9ea`
- **Horizon:** 30 synthetic days
- **Reference population:** 24 residents
- **Sites modeled:** 7 (3 priority subsurface + 4 comparative exploration)
- **Contributions included:** 14
- **Zones covered (10/10):** `bio-lab`, `drone-ops`, `fabrication-yard`, `farm`, `gene-editing-evidence`, `life-support`, `medical-research`, `neonatal-support-research`, `robotics-bay`, `training-center`
- **Zones without contribution:** none
- **Repos without contribution:** none
- **Sustainability:** `not_assessed`

## Participation classes

- **Operational (11):** `aerial-workload-study`, `bioprinting-workbench`, `follow-me-drone-agent`, `habitat-resource-sandbox`, `humanoid-robotics`, `open-construction-equipment`, `organoid-oxygen-lab`, `organoid-phenotyping`, `regen-workbench`, `rural-florida-agriculture`, `uniStemCourseSimulators`
- **Evidence or dimensionless only (3):** `artificial-womb-models`, `base-editing-evidence`, `iris-color-without-contacts`

> Evidence-only or dimensionless-model repositories emit every physical resource as not_assessed across all 7 sites by design; their not_assessed entries are not operational data gaps.

## 7-site comparative summary

| Site | Tier | App / Lim / N/A | Deficits | Electricity net (kWh/d) | Water net (L/d) | Crew net (h/d) | Robot net (h/d) | Drone net (min/d) | Food net (kcal/d) | Primary bottleneck |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `earth-subsurface` | `priority_integrated` | 14 / 0 / 0 | 6 | -844.650014 | -168.8884 | 93.400476 | 3.511674 | -60 | -40536.706849 | `floor_area_m2` |
| `moon-subsurface` | `priority_integrated` | 2 / 10 / 2 | 5 | -835.379466 | -168.3692 | 98.918809 | 2.087418 | 0 | -41382.706849 | `floor_area_m2` |
| `mars-subsurface` | `priority_integrated` | 2 / 12 / 0 | 7 | -835.206642 | -168.3692 | 98.376666 | 2.902219 | -28.5 | -41382.706849 | `floor_area_m2` |
| `earth-underwater` | `comparative_exploration` | 0 / 12 / 2 | 6 | -485.267786 | -156.4442 | 106.376667 | 3.998598 | 0 | -47091.353425 | `floor_area_m2` |
| `orbital-station` | `comparative_exploration` | 0 / 14 / 0 | 7 | -214.036569 | -56.8817 | 108.726667 | 1.888496 | -20 | -49945.676712 | `floor_area_m2` |
| `satellite-platform` | `comparative_exploration` | 0 / 3 / 11 | 2 | -6.24 | -50.4 | 0 | 1 | 0 | 0 | `water_l_per_day` |
| `sky-island` | `comparative_exploration` | 2 / 12 / 0 | 7 | -240.253151 | -72.4817 | 103.776667 | 4.123598 | -30 | -49945.676712 | `floor_area_m2` |

## Diagnostic module scaling (ceil(demand / single-module supply))

| Site | Electricity modules | Water modules | Floor modules |
| --- | ---: | ---: | ---: |
| `earth-subsurface` | 7 | 5 | 93 |
| `moon-subsurface` | 8 | 5 | 49 |
| `mars-subsurface` | 8 | 5 | 52 |
| `earth-underwater` | 5 | 2 | n/a |
| `orbital-station` | 4 | 2 | n/a |
| `satellite-platform` | 2 | 4 | 0 |
| `sky-island` | 6 | 2 | n/a |

## Per-site resource breakdowns

### `earth-subsurface` (Earth Subsurface Bunker — `priority_integrated`, 1.0 g)

| Resource | Supply | Demand | Net | Derived | Assumed | `not_assessed` | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `electricity_kwh_per_day` | 144 | 988.650014 | -844.650014 | 4 | 7 | 4 | `deficit` |
| `water_l_per_day` | 48 | 216.8884 | -168.8884 | 3 | 1 | 11 | `deficit` |
| `floor_area_m2` | 9 | 836 | -827 | 2 | 1 | 11 | `deficit` |
| `crew_hours_per_day` | 144 | 50.599524 | 93.400476 | 4 | 6 | 5 | `surplus_or_balanced` |
| `robot_hours_per_day` | 7.671429 | 4.159755 | 3.511674 | 4 | 1 | 9 | `surplus_or_balanced` |
| `drone_flight_minutes_per_day` | 120 | 180 | -60 | 1 | 1 | 12 | `deficit` |
| `oxygen_kg_per_day` | 2.3 | 1.68001 | 0.61999 | 3 | 0 | 12 | `surplus_or_balanced` |
| `consumables_kg_per_day` | 0 | 0.03689 | -0.03689 | 1 | 1 | 12 | `deficit` |
| `food_kcal_per_day` | 12263.293151 | 52800 | -40536.706849 | 0 | 2 | 12 | `deficit` |
- **Operational `not_assessed` entries:** `electricity_kwh_per_day` (1 op), `water_l_per_day` (8 op), `floor_area_m2` (8 op), `crew_hours_per_day` (2 op), `robot_hours_per_day` (6 op), `drone_flight_minutes_per_day` (9 op), `oxygen_kg_per_day` (9 op), `consumables_kg_per_day` (9 op), `food_kcal_per_day` (9 op)

### `moon-subsurface` (Moon Subsurface Habitat — `priority_integrated`, 0.165 g)

| Resource | Supply | Demand | Net | Derived | Assumed | `not_assessed` | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `electricity_kwh_per_day` | 120 | 955.379466 | -835.379466 | 3 | 8 | 4 | `deficit` |
| `water_l_per_day` | 48 | 216.3692 | -168.3692 | 3 | 1 | 11 | `deficit` |
| `floor_area_m2` | 9 | 440 | -431 | 2 | 1 | 11 | `deficit` |
| `crew_hours_per_day` | 144 | 45.081191 | 98.918809 | 2 | 8 | 5 | `surplus_or_balanced` |
| `robot_hours_per_day` | 5.886429 | 3.799011 | 2.087418 | 2 | 3 | 9 | `surplus_or_balanced` |
| `drone_flight_minutes_per_day` | 0 | 0 | 0 | 0 | 2 | 12 | `surplus_or_balanced` |
| `oxygen_kg_per_day` | 2.3 | 2.100005 | 0.199995 | 3 | 0 | 12 | `surplus_or_balanced` |
| `consumables_kg_per_day` | 0 | 0.016323 | -0.016323 | 1 | 1 | 12 | `deficit` |
| `food_kcal_per_day` | 11417.293151 | 52800 | -41382.706849 | 0 | 2 | 12 | `deficit` |

- **Repositories marked `not_applicable` at this site:** `aerial-workload-study`, `follow-me-drone-agent`
- **Operational `not_assessed` entries:** `electricity_kwh_per_day` (1 op), `water_l_per_day` (8 op), `floor_area_m2` (8 op), `crew_hours_per_day` (2 op), `robot_hours_per_day` (6 op), `drone_flight_minutes_per_day` (9 op), `oxygen_kg_per_day` (9 op), `consumables_kg_per_day` (9 op), `food_kcal_per_day` (9 op)

### `mars-subsurface` (Mars Subsurface Habitat — `priority_integrated`, 0.38 g)

| Resource | Supply | Demand | Net | Derived | Assumed | `not_assessed` | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `electricity_kwh_per_day` | 120 | 955.206642 | -835.206642 | 3 | 8 | 4 | `deficit` |
| `water_l_per_day` | 48 | 216.3692 | -168.3692 | 3 | 1 | 11 | `deficit` |
| `floor_area_m2` | 9 | 464 | -455 | 2 | 1 | 11 | `deficit` |
| `crew_hours_per_day` | 144 | 45.623334 | 98.376666 | 2 | 8 | 5 | `surplus_or_balanced` |
| `robot_hours_per_day` | 6.353572 | 3.451353 | 2.902219 | 2 | 3 | 9 | `surplus_or_balanced` |
| `drone_flight_minutes_per_day` | 1.5 | 30 | -28.5 | 1 | 1 | 12 | `deficit` |
| `oxygen_kg_per_day` | 1.65 | 1.680005 | -0.030005 | 3 | 0 | 12 | `deficit` |
| `consumables_kg_per_day` | 0 | 0.029419 | -0.029419 | 1 | 1 | 12 | `deficit` |
| `food_kcal_per_day` | 11417.293151 | 52800 | -41382.706849 | 0 | 2 | 12 | `deficit` |
- **Operational `not_assessed` entries:** `electricity_kwh_per_day` (1 op), `water_l_per_day` (8 op), `floor_area_m2` (8 op), `crew_hours_per_day` (2 op), `robot_hours_per_day` (6 op), `drone_flight_minutes_per_day` (9 op), `oxygen_kg_per_day` (9 op), `consumables_kg_per_day` (9 op), `food_kcal_per_day` (9 op)

### `earth-underwater` (Earth Underwater Habitat — `comparative_exploration`, 1.0 g)

| Resource | Supply | Demand | Net | Derived | Assumed | `not_assessed` | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `electricity_kwh_per_day` | 132 | 617.267786 | -485.267786 | 3 | 8 | 4 | `deficit` |
| `water_l_per_day` | 288 | 444.4442 | -156.4442 | 2 | 2 | 11 | `deficit` |
| `floor_area_m2` | 0 | 138 | -138 | 0 | 2 | 12 | `deficit` |
| `crew_hours_per_day` | 144 | 37.623333 | 106.376667 | 2 | 7 | 5 | `surplus_or_balanced` |
| `robot_hours_per_day` | 6 | 2.001402 | 3.998598 | 2 | 3 | 9 | `surplus_or_balanced` |
| `drone_flight_minutes_per_day` | 0 | 0 | 0 | 0 | 2 | 12 | `surplus_or_balanced` |
| `oxygen_kg_per_day` | 0 | 0.000005 | -0.000005 | 1 | 0 | 13 | `deficit` |
| `consumables_kg_per_day` | 0 | 0.011771 | -0.011771 | 1 | 1 | 12 | `deficit` |
| `food_kcal_per_day` | 5708.646575 | 52800 | -47091.353425 | 0 | 2 | 12 | `deficit` |

- **Repositories marked `not_applicable` at this site:** `aerial-workload-study`, `follow-me-drone-agent`
- **Operational `not_assessed` entries:** `electricity_kwh_per_day` (1 op), `water_l_per_day` (8 op), `floor_area_m2` (9 op), `crew_hours_per_day` (2 op), `robot_hours_per_day` (6 op), `drone_flight_minutes_per_day` (9 op), `oxygen_kg_per_day` (10 op), `consumables_kg_per_day` (9 op), `food_kcal_per_day` (9 op)

### `orbital-station` (ISS-Like Orbital Station — `comparative_exploration`, 0.0 g)

| Resource | Supply | Demand | Net | Derived | Assumed | `not_assessed` | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `electricity_kwh_per_day` | 104 | 318.036569 | -214.036569 | 2 | 9 | 4 | `deficit` |
| `water_l_per_day` | 129.6 | 186.4817 | -56.8817 | 2 | 2 | 11 | `deficit` |
| `floor_area_m2` | 0 | 72 | -72 | 0 | 2 | 12 | `deficit` |
| `crew_hours_per_day` | 144 | 35.273333 | 108.726667 | 1 | 8 | 5 | `surplus_or_balanced` |
| `robot_hours_per_day` | 3 | 1.111504 | 1.888496 | 1 | 4 | 9 | `surplus_or_balanced` |
| `drone_flight_minutes_per_day` | 0 | 20 | -20 | 0 | 2 | 12 | `deficit` |
| `oxygen_kg_per_day` | 0 | 0.000005 | -0.000005 | 1 | 0 | 13 | `deficit` |
| `consumables_kg_per_day` | 0 | 0.008475 | -0.008475 | 1 | 0 | 13 | `deficit` |
| `food_kcal_per_day` | 2854.323288 | 52800 | -49945.676712 | 0 | 2 | 12 | `deficit` |
- **Operational `not_assessed` entries:** `electricity_kwh_per_day` (1 op), `water_l_per_day` (8 op), `floor_area_m2` (9 op), `crew_hours_per_day` (2 op), `robot_hours_per_day` (6 op), `drone_flight_minutes_per_day` (9 op), `oxygen_kg_per_day` (10 op), `consumables_kg_per_day` (10 op), `food_kcal_per_day` (9 op)

### `satellite-platform` (Uncrewed / Tended Satellite Platform — `comparative_exploration`, 0.0 g)

| Resource | Supply | Demand | Net | Derived | Assumed | `not_assessed` | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `electricity_kwh_per_day` | 44 | 50.24 | -6.24 | 2 | 8 | 5 | `deficit` |
| `water_l_per_day` | 21.6 | 72 | -50.4 | 2 | 1 | 12 | `deficit` |
| `floor_area_m2` | 0 | 0 | 0 | 0 | 2 | 12 | `surplus_or_balanced` |
| `crew_hours_per_day` | 0 | 0 | 0 | 1 | 8 | 5 | `surplus_or_balanced` |
| `robot_hours_per_day` | 1 | 0 | 1 | 1 | 4 | 9 | `surplus_or_balanced` |
| `drone_flight_minutes_per_day` | 0 | 0 | 0 | 0 | 2 | 12 | `surplus_or_balanced` |
| `oxygen_kg_per_day` | 0 | 0 | 0 | 0 | 0 | 14 | `no_assessed_values` |
| `consumables_kg_per_day` | 0 | 0 | 0 | 1 | 1 | 12 | `surplus_or_balanced` |
| `food_kcal_per_day` | 0 | 0 | 0 | 0 | 2 | 12 | `surplus_or_balanced` |

- **Repositories marked `not_applicable` at this site:** `aerial-workload-study`, `artificial-womb-models`, `base-editing-evidence`, `bioprinting-workbench`, `follow-me-drone-agent`, `iris-color-without-contacts`, `open-construction-equipment`, `organoid-oxygen-lab`, `organoid-phenotyping`, `rural-florida-agriculture`, `uniStemCourseSimulators`
- **Operational `not_assessed` entries:** `electricity_kwh_per_day` (2 op), `water_l_per_day` (9 op), `floor_area_m2` (9 op), `crew_hours_per_day` (2 op), `robot_hours_per_day` (6 op), `drone_flight_minutes_per_day` (9 op), `oxygen_kg_per_day` (11 op), `consumables_kg_per_day` (9 op), `food_kcal_per_day` (9 op)

### `sky-island` (High-Altitude Sky Island — `comparative_exploration`, 1.0 g)

| Resource | Supply | Demand | Net | Derived | Assumed | `not_assessed` | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `electricity_kwh_per_day` | 60 | 300.253151 | -240.253151 | 3 | 8 | 4 | `deficit` |
| `water_l_per_day` | 90 | 162.4817 | -72.4817 | 2 | 2 | 11 | `deficit` |
| `floor_area_m2` | 0 | 76 | -76 | 0 | 2 | 12 | `deficit` |
| `crew_hours_per_day` | 144 | 40.223333 | 103.776667 | 2 | 7 | 5 | `surplus_or_balanced` |
| `robot_hours_per_day` | 6 | 1.876402 | 4.123598 | 2 | 3 | 9 | `surplus_or_balanced` |
| `drone_flight_minutes_per_day` | 60 | 90 | -30 | 0 | 2 | 12 | `deficit` |
| `oxygen_kg_per_day` | 0 | 0.000005 | -0.000005 | 1 | 0 | 13 | `deficit` |
| `consumables_kg_per_day` | 0 | 0.025118 | -0.025118 | 1 | 1 | 12 | `deficit` |
| `food_kcal_per_day` | 2854.323288 | 52800 | -49945.676712 | 0 | 2 | 12 | `deficit` |
- **Operational `not_assessed` entries:** `electricity_kwh_per_day` (1 op), `water_l_per_day` (8 op), `floor_area_m2` (9 op), `crew_hours_per_day` (2 op), `robot_hours_per_day` (6 op), `drone_flight_minutes_per_day` (9 op), `oxygen_kg_per_day` (10 op), `consumables_kg_per_day` (9 op), `food_kcal_per_day` (9 op)

## Deferred sites

- **`deep-space-ship`** (`deferred`): Integrated deep-space transit remains deferred pending the five physical ledgers recorded in examples/spaceship-concept-boundary.json. (`examples/spaceship-concept-boundary.json`)

## Cross-zone service matrix

| Service ID | Declared provider zone | Providers | Needers |
| --- | --- | --- | --- |
| `power_and_water_utilities` | `life-support` | `habitat-resource-sandbox` (derived) | `aerial-workload-study` (not_assessed), `artificial-womb-models` (planned), `bioprinting-workbench` (declared_assumption), `follow-me-drone-agent` (declared_assumption), `humanoid-robotics` (derived), `iris-color-without-contacts` (planned), `open-construction-equipment` (derived), `organoid-oxygen-lab` (declared_assumption), `organoid-phenotyping` (declared_assumption), `regen-workbench` (declared_assumption), `rural-florida-agriculture` (derived), `uniStemCourseSimulators` (declared_assumption) |
| `air_revitalization` | `life-support` | `habitat-resource-sandbox` (derived) | `artificial-womb-models` (planned), `organoid-oxygen-lab` (derived) |
| `food_supply` | `farm` | `rural-florida-agriculture` (declared_assumption) | `habitat-resource-sandbox` (declared_assumption) |
| `excavation_and_earthworks` | `fabrication-yard` | `open-construction-equipment` (planned) | `habitat-resource-sandbox` (derived), `rural-florida-agriculture` (derived) |
| `equipment_maintenance` | `fabrication-yard` | `open-construction-equipment` (derived) | `follow-me-drone-agent` (planned), `habitat-resource-sandbox` (derived), `humanoid-robotics` (planned), `rural-florida-agriculture` (planned) |
| `fabrication_bay_time` | `fabrication-yard` | `open-construction-equipment` (derived) | `follow-me-drone-agent` (declared_assumption), `humanoid-robotics` (derived), `rural-florida-agriculture` (planned) |
| `robot_labor` | `robotics-bay` | `humanoid-robotics` (derived) | `bioprinting-workbench` (declared_assumption), `open-construction-equipment` (derived), `organoid-phenotyping` (derived), `rural-florida-agriculture` (derived) |
| `aerial_inspection` | `drone-ops` | `follow-me-drone-agent` (derived) | `aerial-workload-study` (derived), `open-construction-equipment` (planned), `rural-florida-agriculture` (planned) |
| `aerial_task_scheduling` | `drone-ops` | `aerial-workload-study` (derived) | `follow-me-drone-agent` (derived) |
| `crop_trait_evidence` | `gene-editing-evidence` | `base-editing-evidence` (evidence_only) | `regen-workbench` (evidence_only), `rural-florida-agriculture` (evidence_only) |
| `tissue_model_research` | `bio-lab` | `bioprinting-workbench` (derived) | `organoid-oxygen-lab` (derived), `regen-workbench` (evidence_only) |
| `oxygen_transport_modeling` | `bio-lab` | `organoid-oxygen-lab` (derived) | `artificial-womb-models` (planned), `bioprinting-workbench` (derived), `organoid-phenotyping` (derived), `regen-workbench` (evidence_only) |
| `organoid_phenotype_readout` | `bio-lab` | `organoid-phenotyping` (derived) | `bioprinting-workbench` (planned), `organoid-oxygen-lab` (derived), `regen-workbench` (evidence_only) |
| `evidence_desk` | `medical-research` | `regen-workbench` (derived) | `artificial-womb-models` (evidence_only), `base-editing-evidence` (evidence_only), `bioprinting-workbench` (evidence_only), `iris-color-without-contacts` (evidence_only), `organoid-oxygen-lab` (evidence_only), `organoid-phenotyping` (derived), `uniStemCourseSimulators` (planned) |
| `ocular_pharmacology_evidence` | `medical-research` | `iris-color-without-contacts` (evidence_only) | `regen-workbench` (evidence_only) |
| `perfusion_life_support_modeling` | `neonatal-support-research` | `artificial-womb-models` (derived) | `regen-workbench` (evidence_only) |
| `crew_training` | `training-center` | `uniStemCourseSimulators` (derived) | `aerial-workload-study` (planned), `base-editing-evidence` (planned), `habitat-resource-sandbox` (planned), `humanoid-robotics` (derived), `open-construction-equipment` (planned) |

### Unmet service needs

None — every needed service has at least one declared provider.

### Unused provides

None — every provided service has at least one declared consumer.

## Open validation gates (union)

- 7-site crop-stress trait evidence gap matrix pinned to examples/settlement-002/site-evidence-gaps.json (sha256=f96589029da8268b5194c7832ef22e56d59664493b4b89d8deb0b0adc675e225; applicable=1, limited_envelope=5, not_applicable=1, explicit_gaps=19): 0/3 cataloged terrestrial plant studies test enclosed-LED, subsea high-humidity, lunar 0.165 g/regolith, Martian 0.38 g/perchlorate, orbital microgravity/radiation, or high-altitude UV/wind stress envelopes; descriptive_only=true, confirmatory_claim_allowed=false, agronomic_or_field_efficacy_established=false, substitutes_for_environmental_control=false, guide_design_or_protocol_provided=false.
- AI-assisted personal hobby and learning prototype; all settlement-002 7-site entries, Research Desk handoff metadata, and iris washout/strata fixtures are synthetic and illustrative.
- All 14 operations in examples/robot-operations-registry.json keep simulation_only=true, physical_operation_authorized=false, and human_review_required=true; no autonomous or physical robot operation is claimed or authorized.
- All 33 course packages remain partial, unreviewed, and formative-only; no academic credit, accreditation, university equivalency, course completion, or operational competency is claimed.
- All 33 unmeasured course.json manifests declare workload.estimated_total_hours = null; synthetic crew_hours_per_day on crewed sites uses an explicitly declared planning allowance (1 h/lesson) rather than measured learner hours.
- All 4 OpenSCAD printable parts in cad/parts.json (flex_test_bars, fit_gauge, thrust_stand, tag_enclosure) remain status: unprinted and untested; no filament mass or print duration has been measured on hardware.
- All 9 canonical settlement physical and labor resources remain honestly not_assessed (null) across all 7 sites (63/63 entries) in gene-editing-evidence because base-editing-evidence is an evidence_or_dimensionless_only software auditing desk without physical wet-lab or labor-hour models.
- All owner wet-lab, facility-quote, optics-calibration, sourcing, and feasibility-verdict gates (G1-G5, G7; M1-M6) remain pending (owner_wet_lab_gates_pending=true; scientific_review=not_established_by_this_tool in desk receipts and unrecorded_in_catalog in Research Desk handoffs).
- BG-001..015 remain UNRESOLVED (human authority required) and sustainability remains not_assessed across all 7 modeled sites.
- BG-001..015 remain UNRESOLVED (human authority required); sustainability remains not_assessed across all 7 modeled sites; integrated deep-space-ship remains deferred pending examples/spaceship-concept-boundary.json.
- BG-001..015 remain UNRESOLVED (human authority required; constructionAuthorized=false, constructionBlocked=true, nonHabitable=true, acceptance_performed=false).
- BG-001..015 remain UNRESOLVED (human authority required; constructionAuthorized=false, physical_operation_authorized=false).
- BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, nonHabitable=true).
- BG-001..015 remain UNRESOLVED (human authority required; construction_authorized=false, physical_operation_authorized=false).
- BG-001..015 remain UNRESOLVED (human authority required; gateStatusChanged=false, resolvedGates=[], constructionAuthorized=false).
- BG-001..015 remain UNRESOLVED (human authority required; no fabrication or construction authorization).
- BG-001..015 remain UNRESOLVED (human authority required; no robotics, fabrication, or construction release authorized).
- BG-001..015 remain UNRESOLVED (human authority required; operations_context.human_review_required=true, operations_context.fabrication_release=false).
- BG-001..015 remain UNRESOLVED and sustainability remains not_assessed across settlement-002.
- Caloric food_kcal_per_day supply is emitted strictly as declared_assumption from illustrative USDA-FoodData-Central-style low/reference/high placeholder bands (examples/settlement-002/caloric-sensitivity.json) and is never derived or agronomically calibrated; specialty fresh crops alone do not satisfy full 24-resident staple caloric demand.
- Fail-closed non-authorization boundaries remain active: controls_robot=false, controls_flight=false, physical_operation_authorized=false, site_approved=false, resolves_human_gate=false, human_review_still_required=true.
- Four canonical resources (crew_hours_per_day, drone_flight_minutes_per_day, oxygen_kg_per_day, consumables_kg_per_day) remain not_assessed (null) across all 7 sites and are never imputed.
- Frozen biological-unit splits, explicit missing/failed/pending_annotation accounting, and accepted-mask review ledger gates remain required; no real Bonn masks have been accepted.
- Integrated deep-space-ship remains deferred in settlement-002 scenario metadata pending the five physical ledgers in examples/spaceship-concept-boundary.json.
- Integrated deep-space-ship remains deferred pending the five physical ledgers recorded in examples/spaceship-concept-boundary.json.
- Integrated deep-space-ship remains deferred pending the five physical ledgers recorded in habitat-resource-sandbox examples/spaceship-concept-boundary.json.
- Integrated deep-space-ship remains deferred per examples/settlement-002/scenario.json (examples/spaceship-concept-boundary.json).
- Integrated deep-space-ship remains explicitly deferred pending the five physical ledgers in examples/spaceship-concept-boundary.json.
- Integrated deep-space-ship remains explicitly deferred pending the five physical ledgers recorded in examples/spaceship-concept-boundary.json.
- Integrated deep-space-ship variant remains deferred pending the five physical ledgers in examples/spaceship-concept-boundary.json.
- Integrated deep-space-ship variant remains deferred pending the five physical ledgers in habitat-resource-sandbox examples/spaceship-concept-boundary.json.
- Mandatory isotope old/new readout (old_fraction) must be retained in every candidate design; strata and paired-washout counts remain descriptive per scenario only (no cross-scenario pooling, no Wilson intervals, missing strata never coerced to zero).
- Microscope and workstation power draws are synthetic declared_assumption parameters (no physical power measurements); unmodeled resources remain not_assessed and are never imputed.
- No agronomic, food-safety, yield, nutritional, nutrient-dosing, storm-certification, site-suitability, physical, construction, or habitation readiness claimed; synthetic/illustrative prototype only.
- No biological validation, tissue viability, sterility, transplant-readiness, or clinical claim is made; all bioprinting-workbench models and 7-site print-run schedules are synthetic and illustrative.
- No biological, diagnostic, viability, maturation, regenerative-potency, or clinical readiness is claimed; mask outputs describe supplied 2D geometry only.
- No biological, organoid-viability, hypoxia, potency, or clinical readiness claimed; all kinetic parameters and partial-gravity/microgravity convection boundaries are illustrative and uncalibrated.
- No clinical, biological, therapeutic, agronomic, or agricultural field-deployment readiness is claimed; no guide design, transformation protocol, or dosing instruction is provided.
- No clinical, therapeutic, regenerative, anti-aging, agronomic, biological, habitation, or physical actuation readiness is claimed; synthetic/illustrative personal hobby and learning prototype only.
- No flight code, autopilot adapter, PX4/ArduPilot SITL validation, bench thrust-stand power measurement, or hardware build exists; nothing has flown and no real-flight safety, regulatory approval, or hardware readiness is claimed.
- No physical, habitation, life-support, clinical, biological, agronomic, or construction readiness claimed; AI-assisted synthetic hobby/learning prototype only.
- No physical, life-support, habitation, or construction readiness claimed; synthetic/illustrative prototype only.
- No readiness percentage, biological safety score, cross-site summation, or imputed dimensional resource budget is emitted; missing support channels, undeclared ledger fields, declared per-channel uncertainties, and unlinked farm_water_handoff report_sha256 remain explicit gaps.
- No real habitat coupling, closed-loop hardware control, device specification, or live clinical protocol is established.
- No universal incubator %O2-to-dissolved-mol/m^3 conversion, no flow-to-oxygen mapping, and no pump specification are assumed or produced.
- Non-clinical ocular pharmacology evidence auditing only: no clinical, medical, ocular-delivery, or therapeutic claims; human_intervention_authorized=false; confirmatory_claim_allowed=false.
- One-time BUNKER-01 construction energy (246 kWh modeled subtotal; 14 work packages and BF-006 remain null/UNKNOWN) is strictly excluded from recurring daily operating and workshop demand.
- Orbital-station enclosed microgravity optical cassette handling and partial-gravity or subsea/sky-island compact-incubator adaptations are synthetic limited-envelope assumptions without hardware qualification.
- Owner review and approval of synthetic settlement-002 7-site Research Desk workload assumptions, mirror-only satellite profile, and coverage mapping pending.
- Owner review and approval of synthetic settlement-002 7-site bio-lab batch schedules and resource assumptions pending.
- Owner review and approval of synthetic settlement-002 7-site comparative scenario pending.
- Owner review and approval of synthetic settlement-002 7-site comparative scenario, batch oxygen-uptake parameters, buoyancy-convection sensitivity boundaries, and incubator utility assumptions pending.
- Owner review and approval of synthetic settlement-002 7-site contribution and aerial dispatch feasibility summary pending (AI-assisted, agent-run).
- Owner review and approval of synthetic settlement-002 7-site contribution and fabrication-spares request ledger pending (agent-run personal hobby/learning prototype).
- Owner review and approval of synthetic settlement-002 7-site contribution pending; AI-assisted personal hobby and learning artifact only.
- Owner review and approval of synthetic settlement-002 7-site curriculum mapping and workstation energy assumptions pending.
- Owner review and approval of synthetic settlement-002 7-site farm contribution and opt-in caloric-band sensitivity table pending.
- Owner review and approval of synthetic settlement-002 7-site imaging cadence derivations and desk handoff pending.
- Owner review and approval of synthetic settlement-002 7-site scenario, sensitivity matrix, and artificial-womb-models contribution pending.
- Owner review and approval of synthetic settlement-002 multi-site contribution and fabrication-bay work-order schedule pending (AI-assisted personal hobby/learning prototype; not owner-supplied requirements).
- Owner review and approval of synthetic settlement-002 multi-site contribution, fleet sortie scaling assumptions, battery-charge placeholders, and parts-fab-handoff.json estimates pending (no owner review recorded).
- Physical environment boundaries remain enforced: moon-subsurface, earth-underwater, and satellite-platform are not_applicable for open-air 4S multirotors; mars-subsurface is restricted to indoor pressurized corridors only; orbital-station requires a ducted Astrobee-style 6-DOF free-flyer redesign; deep-space-ship remains deferred.
- Plant trait evidence linkage (docs/plant-trait-evidence-linkage.md) is evidence-only with substitutes_for_environmental_control=false.
- Plant-agriculture evidence rollup provenance pinned to examples/plant-agriculture-rollup/report.json (sha256=33c218d1abbd2c7f30a800bf0a78c8cfe6cb5cb39ebc21b159fbdb97debf8e1e; outcomes_sha256=aaca627e4df181ced100fe5d3fd7e775390abbb48f182131829234ea2323729f; plant_addendum_sha256=bffc1c0e10a1daa4ee3d374d4dacef9c87bcde2fa93da81ac6663b0994917880; studies_sha256=1ab4ad29c47f7001cd88eddfed709a8286f6b9ed00764d05bd961486cd98fb58): descriptive_only=true, confirmatory_claim_allowed=false, agronomic_or_field_efficacy_established=false, substitutes_for_environmental_control=false, guide_design_or_protocol_provided=false.
- Plant-stage evidence counts remain abstract-only and denominator-limited: 3/3 observations in missing_count (0 reported_count, 0 reported_no_signal), 12 undocumented addendum denominator-gap count fields (null, never coerced to zero), full_text_review_performed=false, correction_text_fetched_locally=false (linked correction PMID 40275090 unfetched).
- Pocket Pal remains at digital_concept stage with checked_poses == 0, manufacturing_release=false, fabrication_release=false, eligible_for_fabrication=false, and all Stage 1-4 readiness gates blocked.
- Read-only provenance pins verified without mutation: research/evidence-gap-matrix.md (sha256=8ca4c4adc376c886256806d39aa78e94068d2d26353990b5fa484edd8d5ea9d7), analysis/washout-paired-design-simulation-run-2026-11-15/receipt.json (sha256=1d148ac8e49a084824f42fedce94dfd74e1d621ce5d569e12329999ada575082), analysis/strata-reporting-fixture.json (sha256=c4571e17852ba2775b478118ab6b42440d6c17e6c7a6cf7e5e3e01a59e2aa974), analysis/melanin-spectra/sarna_swartz_1988_eumelanin.csv (sha256=103a08947ae68d86fd013abbe5e7d443f2ab3fc45d8953110c340ddaec110e63), analysis/melanin-spectra/sarna_swartz_1988_pheomelanin.csv (sha256=7cbd64699fef8e319d1503fd8651f954ba6886ffe6e4d7d8623ab37726488df5), and examples/settlement-002/scenario.json (sha256=6ea84242c01b3dfdb44ce62723e6de99651c0ccab531f7f120cfd0ea1b35e9ea).
- Reduced-gravity (0.165 g Moon, 0.38 g Mars) and microgravity (0.0 g orbital-station, satellite-platform) fluid dynamics, multiphase transport, and developmental mechanics remain unmodeled; uncrewed satellite-platform is not_applicable.
- Research Desk byte verification and artifact availability do not establish scientific_review (always unrecorded_in_catalog / not_established_by_this_tool) or confirmatory claims (confirmatory_claim_allowed=false).
- Robot custody scope remains restricted to evidence_and_inert_barcode_logistics_only; all 9 physical settlement resources remain honestly not_assessed (null, never imputed) across all 7 sites (evidence_or_dimensionless_only by design).
- SIMULATION ONLY: physical_operation_authorized=false, physicalValidationPerformed=false, fabricationRelease=false; no physical, habitation, agronomic, or construction readiness claimed.
- Safety plan gates in docs/safety.md (SITL, autopilot-enforced geofence, bench-tested manual kill path, bystander clearance, rider consent, and human review of hardware changes) remain open.
- Settlement bio/medical evidence streams pending explicit human-reviewed curation into tools/data/research-progress.json (intake-ready via settlement-desk-handoff/1 validation): tissue_model_research, oxygen_transport_modeling, organoid_phenotype_readout, ocular_pharmacology_evidence.
- Site framing mismatch explicitly noted: rural-florida-agriculture fixtures model an elevated above-ground rural Florida campus (1.2 m raised floor, no below-grade rooms); above-ground solar PV and rainwater harvest are not credited as subsurface, underwater, orbital, or sky-island utility supply, and Moon/Mars/underwater/orbital/sky-island profiles omit site-specific gravity, vacuum/pressure-vessel, thermal-rejection, dust, and radiation physics.
- Site-specific ocular lighting, UV, and radiation evidence boundaries remain unmodeled across all 7 sites: artificial subsurface/subsea LED spectra deviate from CIE D65 (earth-subsurface, earth-underwater; optics gate G3 unevaluated), UV/cosmic-radiation ocular-melanin photophysics and altered-gravity kinetics are unmodeled on moon-subsurface, mars-subsurface, orbital-station, and sky-island, uncrewed satellite-platform is not_applicable, and integrated deep-space-ship remains deferred.
- Strictly non-clinical dimensionless software modeling only: complete human ectogenesis, surrogacy replacement, reduced congenital defects, physiological calibration, and biological/clinical readiness remain unassessed/undemonstrated.
- Sustainability remains not_assessed across all 7 modeled settlement sites and Research Desk artifacts.
- Sustainability remains not_assessed across all 7 modeled settlement sites.
- Sustainability remains not_assessed across all 7 modeled sites and aerial workload fixtures.
- Sustainability remains not_assessed across all 7 modeled sites and all courses.
- Sustainability remains not_assessed across all 7 modeled sites and all farm fixtures.
- Sustainability remains not_assessed across all 7 modeled sites and robotics bay operations.
- Sustainability remains not_assessed across all 7 modeled sites and work packages.
- Sustainability remains not_assessed across all 7 modeled sites.
- Sustainability remains not_assessed across all 7 modeled sites; integrated deep-space-ship remains deferred.
- Unconfirmed and overdue handoff jobs in handoffs.json (3 queued at minute 60) require human review and are never auto-confirmed; non-aerodynamic sites (moon-subsurface, earth-underwater, satellite-platform) require rover, ROV/AUV, or ground-link alternatives outside rotorcraft scope.
- Unlocated telemetry skips in gap survey fixtures remain unconfirmed; aggregate counts never localize missing coverage or authorize physical operation.
- Unmodeled resources (water_l_per_day, floor_area_m2, drone_flight_minutes_per_day, oxygen_kg_per_day, food_kcal_per_day) and single-use sterile plasticware unit masses remain not_assessed across all 7 sites and are never imputed.

## Next integration steps

1. Couple the diagnostic multi-module power and water scaling ratios to site-specific energy storage and outage ledgers across Earth, Moon, Mars, underwater, orbital, satellite, and sky-island profiles.
2. Reduce remaining `not_assessed` resource entries in operational repositories where grounded physical fixtures exist (evidence/dimensionless-only repositories remain `not_assessed` by design).
3. Keep `deep-space-ship` deferred until all five physical ledgers in `examples/spaceship-concept-boundary.json` are authored and verified.
4. Keep human-authority gates (`BG-001..015`, owner review, and `sustainability: not_assessed`) open until verified external engineering, agronomic, and clinical reviews occur.
