# Settlement Balance Report — `settlement-001`

> **AI-assisted, synthetic hobby/learning artifact.** Sustainability is `not_assessed` and
> `BG-001..015` remain UNRESOLVED. Unassessed resources are explicitly counted and never imputed.
> No physical, habitation, life-support, clinical, biological, agronomic, or construction readiness is claimed.

## Scenario summary

- **Scenario ID:** `settlement-001`
- **Scenario SHA-256:** `7f0afd3e4553a3ba2560fba8256aba6ba68c4c8fb0c75b495e51cb2317f73e00`
- **Horizon:** 30 synthetic days
- **Reference population:** 24 residents
- **Contributions included:** 14
- **Zones covered (10/10):** `bio-lab`, `drone-ops`, `fabrication-yard`, `farm`, `gene-editing-evidence`, `life-support`, `medical-research`, `neonatal-support-research`, `robotics-bay`, `training-center`
- **Zones without contribution:** none
- **Repos without contribution:** none
- **Sustainability:** `not_assessed`

## Participation classes

- **Operational (11):** `aerial-workload-study`, `bioprinting-workbench`, `follow-me-drone-agent`, `habitat-resource-sandbox`, `humanoid-robotics`, `open-construction-equipment`, `organoid-oxygen-lab`, `organoid-phenotyping`, `regen-workbench`, `rural-florida-agriculture`, `uniStemCourseSimulators`
- **Evidence or dimensionless only (3):** `artificial-womb-models`, `base-editing-evidence`, `iris-color-without-contacts`

> Evidence-only or dimensionless-model repositories emit every physical resource as not_assessed by design; their not_assessed entries are not operational data gaps.

## Resource balance

| Resource | Supply | Demand | Net | Derived | Assumed | `not_assessed` | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `electricity_kwh_per_day` | 144 | 982.747419 | -838.747419 | 5 | 6 | 4 | `deficit` |
| `water_l_per_day` | 48 | 216.8884 | -168.8884 | 3 | 1 | 11 | `deficit` |
| `floor_area_m2` | 9 | 812 | -803 | 3 | 0 | 11 | `deficit` |
| `crew_hours_per_day` | 0 | 42.791191 | -42.791191 | 5 | 4 | 5 | `deficit` |
| `robot_hours_per_day` | 7.671429 | 4.159755 | 3.511674 | 4 | 1 | 9 | `surplus_or_balanced` |
| `drone_flight_minutes_per_day` | 1.5 | 180 | -178.5 | 2 | 0 | 12 | `deficit` |
| `oxygen_kg_per_day` | 2.3 | 1.68001 | 0.61999 | 3 | 0 | 12 | `surplus_or_balanced` |
| `consumables_kg_per_day` | 0 | 0.023543 | -0.023543 | 1 | 0 | 13 | `deficit` |
| `food_kcal_per_day` | 0 | 0 | 0 | 0 | 0 | 14 | `no_assessed_values` |

## Net deficits

- **`electricity_kwh_per_day`**: supply `144`, demand `982.747419`, net **`-838.747419`** (suppliers: `habitat-resource-sandbox` (144, derived); demanders: `bioprinting-workbench` (4.701548, declared_assumption), `follow-me-drone-agent` (0.003134, declared_assumption), `habitat-resource-sandbox` (120, derived), `humanoid-robotics` (20.380952, derived), `open-construction-equipment` (8.380952, derived), `organoid-oxygen-lab` (10, declared_assumption), `organoid-phenotyping` (2.2475, declared_assumption), `regen-workbench` (1.41, declared_assumption), `rural-florida-agriculture` (811.933333, derived), `uniStemCourseSimulators` (3.69, declared_assumption)).
- **`water_l_per_day`**: supply `48`, demand `216.8884`, net **`-168.8884`** (suppliers: `habitat-resource-sandbox` (48, derived); demanders: `habitat-resource-sandbox` (48, derived), `organoid-oxygen-lab` (1.0384, declared_assumption), `rural-florida-agriculture` (167.85, derived)).
- **`floor_area_m2`**: supply `9`, demand `812`, net **`-803`** (suppliers: `habitat-resource-sandbox` (9, derived); demanders: `open-construction-equipment` (192, derived), `rural-florida-agriculture` (620, derived)).
- **`crew_hours_per_day`**: supply `0`, demand `42.791191`, net **`-42.791191`** (suppliers: none; demanders: `aerial-workload-study` (1.833333, derived), `bioprinting-workbench` (2, declared_assumption), `follow-me-drone-agent` (0.425, declared_assumption), `habitat-resource-sandbox` (2, derived), `humanoid-robotics` (7.671429, derived), `open-construction-equipment` (2.171429, derived), `organoid-phenotyping` (1.25, derived), `regen-workbench` (0.84, declared_assumption), `uniStemCourseSimulators` (24.6, declared_assumption)).
- **`drone_flight_minutes_per_day`**: supply `1.5`, demand `180`, net **`-178.5`** (suppliers: `follow-me-drone-agent` (1.5, derived); demanders: `aerial-workload-study` (180, derived)).
- **`consumables_kg_per_day`**: supply `0`, demand `0.023543`, net **`-0.023543`** (suppliers: none; demanders: `bioprinting-workbench` (0.023543, derived)).

## `not_assessed` gaps (never imputed)

- **`electricity_kwh_per_day`** (4 entries): operational: `aerial-workload-study`; evidence/dimensionless-only: `artificial-womb-models`, `base-editing-evidence`, `iris-color-without-contacts`
- **`water_l_per_day`** (11 entries): operational: `aerial-workload-study`, `bioprinting-workbench`, `follow-me-drone-agent`, `humanoid-robotics`, `open-construction-equipment`, `organoid-phenotyping`, `regen-workbench`, `uniStemCourseSimulators`; evidence/dimensionless-only: `artificial-womb-models`, `base-editing-evidence`, `iris-color-without-contacts`
- **`floor_area_m2`** (11 entries): operational: `aerial-workload-study`, `bioprinting-workbench`, `follow-me-drone-agent`, `humanoid-robotics`, `organoid-oxygen-lab`, `organoid-phenotyping`, `regen-workbench`, `uniStemCourseSimulators`; evidence/dimensionless-only: `artificial-womb-models`, `base-editing-evidence`, `iris-color-without-contacts`
- **`crew_hours_per_day`** (5 entries): operational: `organoid-oxygen-lab`, `rural-florida-agriculture`; evidence/dimensionless-only: `artificial-womb-models`, `base-editing-evidence`, `iris-color-without-contacts`
- **`robot_hours_per_day`** (9 entries): operational: `aerial-workload-study`, `follow-me-drone-agent`, `habitat-resource-sandbox`, `organoid-oxygen-lab`, `regen-workbench`, `uniStemCourseSimulators`; evidence/dimensionless-only: `artificial-womb-models`, `base-editing-evidence`, `iris-color-without-contacts`
- **`drone_flight_minutes_per_day`** (12 entries): operational: `bioprinting-workbench`, `habitat-resource-sandbox`, `humanoid-robotics`, `open-construction-equipment`, `organoid-oxygen-lab`, `organoid-phenotyping`, `regen-workbench`, `rural-florida-agriculture`, `uniStemCourseSimulators`; evidence/dimensionless-only: `artificial-womb-models`, `base-editing-evidence`, `iris-color-without-contacts`
- **`oxygen_kg_per_day`** (12 entries): operational: `aerial-workload-study`, `bioprinting-workbench`, `follow-me-drone-agent`, `humanoid-robotics`, `open-construction-equipment`, `organoid-phenotyping`, `regen-workbench`, `rural-florida-agriculture`, `uniStemCourseSimulators`; evidence/dimensionless-only: `artificial-womb-models`, `base-editing-evidence`, `iris-color-without-contacts`
- **`consumables_kg_per_day`** (13 entries): operational: `aerial-workload-study`, `follow-me-drone-agent`, `habitat-resource-sandbox`, `humanoid-robotics`, `open-construction-equipment`, `organoid-oxygen-lab`, `organoid-phenotyping`, `regen-workbench`, `rural-florida-agriculture`, `uniStemCourseSimulators`; evidence/dimensionless-only: `artificial-womb-models`, `base-editing-evidence`, `iris-color-without-contacts`
- **`food_kcal_per_day`** (14 entries): operational: `aerial-workload-study`, `bioprinting-workbench`, `follow-me-drone-agent`, `habitat-resource-sandbox`, `humanoid-robotics`, `open-construction-equipment`, `organoid-oxygen-lab`, `organoid-phenotyping`, `regen-workbench`, `rural-florida-agriculture`, `uniStemCourseSimulators`; evidence/dimensionless-only: `artificial-womb-models`, `base-editing-evidence`, `iris-color-without-contacts`

## Cross-zone service matrix

| Service ID | Declared provider zone | Providers | Needers |
| --- | --- | --- | --- |
| `power_and_water_utilities` | `life-support` | `habitat-resource-sandbox` (derived) | `aerial-workload-study` (not_assessed), `artificial-womb-models` (planned), `bioprinting-workbench` (declared_assumption), `follow-me-drone-agent` (declared_assumption), `humanoid-robotics` (derived), `iris-color-without-contacts` (planned), `open-construction-equipment` (derived), `organoid-oxygen-lab` (declared_assumption), `organoid-phenotyping` (declared_assumption), `regen-workbench` (declared_assumption), `rural-florida-agriculture` (derived), `uniStemCourseSimulators` (declared_assumption) |
| `air_revitalization` | `life-support` | `habitat-resource-sandbox` (derived) | `artificial-womb-models` (planned), `organoid-oxygen-lab` (derived) |
| `food_supply` | `farm` | `rural-florida-agriculture` (derived) | `habitat-resource-sandbox` (derived) |
| `excavation_and_earthworks` | `fabrication-yard` | `open-construction-equipment` (planned) | `habitat-resource-sandbox` (derived), `rural-florida-agriculture` (derived) |
| `equipment_maintenance` | `fabrication-yard` | `open-construction-equipment` (derived) | `follow-me-drone-agent` (planned), `habitat-resource-sandbox` (derived), `humanoid-robotics` (planned), `rural-florida-agriculture` (planned) |
| `fabrication_bay_time` | `fabrication-yard` | `open-construction-equipment` (planned) | `follow-me-drone-agent` (planned), `humanoid-robotics` (planned) |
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

- AI-assisted personal hobby and learning prototype; all settlement-001 entries and iris washout/strata fixtures are synthetic and illustrative.
- All 14 operations in examples/robot-operations-registry.json keep simulation_only=true, physical_operation_authorized=false, and human_review_required=true; no autonomous or physical robot operation is claimed or authorized.
- All 33 course packages remain partial, unreviewed, and formative-only; no academic credit, accreditation, university equivalency, course completion, or operational competency is claimed.
- All 33 unmeasured course.json manifests declare workload.estimated_total_hours = null; synthetic crew_hours_per_day uses an explicitly declared planning allowance (1 h/lesson) rather than measured learner hours.
- All 9 canonical settlement physical and labor resources remain honestly not_assessed (null) in gene-editing-evidence because base-editing-evidence is a software evidence-auditing desk without physical wet-lab or labor-hour models.
- All owner wet-lab, facility-quote, sourcing, and feasibility-verdict gates (G1-G5, G7; M1-M6) remain pending (owner_wet_lab_gates_pending=true; scientific_review=not_established_by_this_tool).
- BG-001..015 remain UNRESOLVED (human authority required) and sustainability remains not_assessed.
- BG-001..015 remain UNRESOLVED (human authority required); sustainability remains not_assessed across all sites.
- BG-001..015 remain UNRESOLVED (human authority required; constructionAuthorized=false, constructionBlocked=true, nonHabitable=true, acceptance_performed=false).
- BG-001..015 remain UNRESOLVED (human authority required; constructionAuthorized=false, physical_operation_authorized=false).
- BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, nonHabitable=true).
- BG-001..015 remain UNRESOLVED (human authority required; construction_authorized=false, physical_operation_authorized=false).
- BG-001..015 remain UNRESOLVED (human authority required; gateStatusChanged=false, resolvedGates=[], constructionAuthorized=false).
- BG-001..015 remain UNRESOLVED (human authority required; no fabrication or construction authorization).
- BG-001..015 remain UNRESOLVED (human authority required; no robotics, fabrication, or construction release authorized).
- BG-001..015 remain UNRESOLVED (human authority required; operations_context.human_review_required=true, operations_context.fabrication_release=false).
- BG-001..015 remain UNRESOLVED and sustainability remains not_assessed across settlement-001.
- Fail-closed non-authorization boundaries remain active: controls_robot=false, physical_operation_authorized=false, site_approved=false, resolves_human_gate=false, human_review_still_required=true.
- Five canonical resources (crew_hours_per_day, drone_flight_minutes_per_day, oxygen_kg_per_day, consumables_kg_per_day, food_kcal_per_day) remain not_assessed (null) and are never imputed; kcal/kg crop conversions, crew staffing, canopy gas exchange, and dosing rates require grounded external models or owner-supplied inputs.
- Frozen biological-unit splits, explicit missing/failed/pending_annotation accounting, and accepted-mask review ledger gates remain required; no real Bonn masks have been accepted.
- Mandatory isotope old/new readout (old_fraction) must be retained in every candidate design; strata and paired-washout counts remain descriptive per scenario only (no cross-scenario pooling, no Wilson intervals, missing strata never coerced to zero).
- Microscope and workstation power draws are synthetic declared_assumption parameters (no physical power measurements); unmodeled resources remain not_assessed and are never imputed.
- No agronomic, food-safety, yield, nutrient-dosing, storm-certification, site-suitability, physical, or habitation readiness claimed; synthetic/illustrative prototype only.
- No biological validation, tissue viability, sterility, transplant-readiness, or clinical claim is made; all bioprinting-workbench models and daily print-run estimates are synthetic and illustrative.
- No biological, diagnostic, viability, maturation, regenerative-potency, or clinical readiness is claimed; mask outputs describe supplied 2D geometry only.
- No biological, organoid-viability, hypoxia, potency, or clinical readiness claimed; all kinetic parameters are illustrative and uncalibrated.
- No clinical, biological, therapeutic, agronomic, or agricultural field-deployment readiness is claimed; no guide design, transformation protocol, or dosing instruction is provided.
- No clinical, therapeutic, regenerative, anti-aging, agronomic, biological, or physical actuation readiness is claimed; synthetic/illustrative personal hobby and learning prototype only.
- No flight code, autopilot adapter, PX4/ArduPilot SITL validation, bench thrust-stand power measurement, or hardware build exists; nothing has flown and no real-flight safety, regulatory approval, or hardware readiness is claimed.
- No physical, habitation, life-support, clinical, biological, agronomic, or construction readiness claimed; AI-assisted synthetic hobby/learning prototype only.
- No physical, life-support, habitation, or construction readiness claimed; synthetic/illustrative prototype only.
- No readiness percentage, biological safety score, or imputed dimensional resource budget is emitted; missing support channels, undeclared ledger fields, and unlinked farm_water_handoff report_sha256 remain explicit gaps.
- No real habitat coupling, closed-loop hardware control, device specification, or live clinical protocol is established.
- No universal incubator %O2-to-dissolved-mol/m^3 conversion, no flow-to-oxygen mapping, and no pump specification are assumed or produced.
- Non-clinical ocular pharmacology evidence auditing only: no clinical, medical, ocular-delivery, or therapeutic claims; human_intervention_authorized=false.
- One-time BUNKER-01 construction energy (246 kWh modeled subtotal; 14 work packages and BF-006 remain null/UNKNOWN) is strictly excluded from recurring daily operating demand.
- Owner review and approval of synthetic settlement-001 Research Desk workload assumptions and coverage mapping pending.
- Owner review and approval of synthetic settlement-001 bio-lab print-run estimates and resource assumptions pending.
- Owner review and approval of synthetic settlement-001 contribution and aerial-dispatch queue summary pending (AI-assisted, agent-run).
- Owner review and approval of synthetic settlement-001 contribution and fabrication-yard rollup pending (AI-assisted personal hobby/learning prototype; not owner-supplied requirements).
- Owner review and approval of synthetic settlement-001 contribution and per-zone robot_labor allocation view pending (agent-run hobby/learning prototype).
- Owner review and approval of synthetic settlement-001 contribution pending; AI-assisted personal hobby and learning artifact only.
- Owner review and approval of synthetic settlement-001 contribution, sortie cadence, and battery-charge assumptions pending (no owner review recorded).
- Owner review and approval of synthetic settlement-001 curriculum mapping and workstation energy assumptions pending.
- Owner review and approval of synthetic settlement-001 farm rollup and placeholder fixtures pending.
- Owner review and approval of synthetic settlement-001 scenario and artificial-womb-models contribution pending.
- Owner review and approval of synthetic settlement-001 scenario and fixture derivations pending.
- Owner review and approval of synthetic settlement-001 scenario and imaging cadence fixture derivations pending.
- Owner review and approval of synthetic settlement-001 scenario, batch oxygen-uptake parameters, and incubator utility assumptions pending.
- Plant trait evidence linkage (docs/plant-trait-evidence-linkage.md) is evidence-only with substitutes_for_environmental_control=false.
- Plant-agriculture evidence rollup provenance pinned to examples/plant-agriculture-rollup/report.json (sha256=33c218d1abbd2c7f30a800bf0a78c8cfe6cb5cb39ebc21b159fbdb97debf8e1e; outcomes_sha256=aaca627e4df181ced100fe5d3fd7e775390abbb48f182131829234ea2323729f; plant_addendum_sha256=bffc1c0e10a1daa4ee3d374d4dacef9c87bcde2fa93da81ac6663b0994917880; studies_sha256=1ab4ad29c47f7001cd88eddfed709a8286f6b9ed00764d05bd961486cd98fb58): descriptive_only=true, confirmatory_claim_allowed=false, agronomic_or_field_efficacy_established=false, substitutes_for_environmental_control=false, guide_design_or_protocol_provided=false.
- Plant-stage evidence counts remain abstract-only and denominator-limited: 3/3 observations in missing_count (0 reported_count, 0 reported_no_signal), 12 undocumented addendum denominator-gap count fields (null, never coerced to zero), full_text_review_performed=false, correction_text_fetched_locally=false (linked correction PMID 40275090 unfetched).
- Pocket Pal remains at digital_concept stage with checked_poses == 0, manufacturing_release=false, eligible_for_fabrication=false, and all Stage 1-4 readiness gates blocked.
- Read-only provenance pins verified without mutation: research/evidence-gap-matrix.md (sha256=8ca4c4adc376c886256806d39aa78e94068d2d26353990b5fa484edd8d5ea9d7), analysis/washout-paired-design-simulation-run-2026-11-15/receipt.json (sha256=1d148ac8e49a084824f42fedce94dfd74e1d621ce5d569e12329999ada575082), and analysis/strata-reporting-fixture.json (sha256=c4571e17852ba2775b478118ab6b42440d6c17e6c7a6cf7e5e3e01a59e2aa974).
- Research Desk byte verification and artifact availability do not establish scientific_review (always unrecorded_in_catalog / not_established_by_this_tool) or confirmatory claims.
- Robot custody scope remains restricted to evidence_and_inert_barcode_logistics_only; all 9 physical settlement resources remain honestly not_assessed (null, never imputed).
- SIMULATION ONLY: physical_operation_authorized=false, physicalValidationPerformed=false, fabricationRelease=false; no physical, habitation, agronomic, or construction readiness claimed.
- Safety plan gates in docs/safety.md (SITL, autopilot-enforced geofence, bench-tested manual kill path, bystander clearance, rider consent, and human review of hardware changes) remain open.
- Settlement bio/medical evidence streams pending explicit human-reviewed curation into tools/data/research-progress.json: tissue_model_research, oxygen_transport_modeling, organoid_phenotype_readout, ocular_pharmacology_evidence.
- Site framing mismatch explicitly noted: rural-florida-agriculture fixtures model an elevated above-ground rural Florida campus (1.2 m raised floor, no below-grade rooms), not an underground vault; above-ground solar PV and rainwater harvest are not credited as earth-subsurface utility supply.
- Strictly non-clinical dimensionless software modeling only: complete human ectogenesis, surrogacy replacement, reduced congenital defects, physiological calibration, and biological/clinical readiness remain unassessed/undemonstrated.
- Sustainability remains not_assessed across all farm and settlement fixtures.
- Sustainability remains not_assessed across all modeled settlement sites and Research Desk artifacts.
- Sustainability remains not_assessed across all modeled settlement sites.
- Sustainability remains not_assessed across all modeled sites and courses.
- Sustainability remains not_assessed across all modeled sites and robotics bay operations.
- Sustainability remains not_assessed across all modeled sites and work packages.
- Sustainability remains not_assessed across all modeled sites.
- Sustainability remains not_assessed across all settlement-001 sites and aerial workload fixtures.
- Unconfirmed and overdue handoff jobs in handoffs.json (3 queued at minute 60) and skipped-point survey receipts in examples/ (2 flagged in batch rollup) require human review and are never auto-confirmed.
- Unlocated telemetry skips in gap survey fixtures remain unconfirmed; aggregate counts never localize missing coverage or authorize physical operation.
- Unmodeled resources (water_l_per_day, floor_area_m2, drone_flight_minutes_per_day, oxygen_kg_per_day, food_kcal_per_day) and single-use sterile plasticware unit masses remain not_assessed and are never imputed.

## Next integration steps

1. Scale or reconcile assessed supply-vs-demand deficits (`electricity_kwh_per_day`, `water_l_per_day`, `floor_area_m2`, `crew_hours_per_day`, `drone_flight_minutes_per_day`, `consumables_kg_per_day`) by linking multi-module site capacity profiles to the 24-resident reference population.
2. Add first-pass quantitative fixtures in operational repositories for fully unassessed resources (`food_kcal_per_day`) or keep them explicitly gated pending owner-supplied conversion factors (evidence/dimensionless-only repositories remain `not_assessed` by design).
3. Extend per-site comparative balance runs from `earth-subsurface` to `moon-subsurface`, `mars-subsurface`, `earth-underwater`, and `orbital-station` once site-specific zone fixtures exist.
4. Keep human-authority gates (`BG-001..015`, owner review, and `sustainability: not_assessed`) explicitly open until verified external engineering, agronomic, and clinical reviews occur.
