# Settlement-001 Cross-Repository Scenario Contract

> **AI-assisted hobby and learning prototype.** All quantities, zones, service links,
> and resource ledgers in `settlement-001` are synthetic and illustrative.
> `BG-001..015` remain **UNRESOLVED** (human authority required;
> `constructionBlocked=true`, `nonHabitable=true`), and `sustainability` remains
> **`not_assessed`**. Nothing here claims physical, habitation, life-support,
> clinical, biological, agronomic, or construction readiness.

## Purpose

`settlement-001` is a shared cross-repository integration contract hosted in
`habitat-resource-sandbox`. Fourteen personal hobby/learning repositories map
their existing domain models, schedules, and evidence desks onto a common
30-day, 24-resident reference settlement (`default_site: earth-subsurface`,
with comparative site labels `moon-subsurface`, `mars-subsurface`,
`earth-underwater`, and `orbital-station`).

Each participating repository vendors the canonical scenario byte-exact, emits a
deterministic `settlement-contribution/1` JSON document from its own models and
fixtures (leaving unmodeled resources explicitly `not_assessed` rather than
imputing them), and pins its digest in tests. `settlement.py` validates every
contribution and computes a deterministic settlement-wide resource and service
balance.

## Canonical encoding

Every JSON artifact in the `settlement-001` contract uses UTF-8 with LF line
endings and canonical sorted-key formatting:

```python
json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
```

## Scenario schema (`settlement-scenario/1`)

Canonical file: `examples/settlement-001/scenario.json`

- **SHA-256:** `7f0afd3e4553a3ba2560fba8256aba6ba68c4c8fb0c75b495e51cb2317f73e00`
- **Size:** `6432` bytes
- **Horizon:** `30` synthetic days (`population.residents = 24`)
- **Sites:** `earth-subsurface` (default), `moon-subsurface`, `mars-subsurface`,
  `earth-underwater`, `orbital-station`

### Fixed resource vocabulary (9 keys, units in names)

1. `electricity_kwh_per_day`
2. `water_l_per_day`
3. `floor_area_m2`
4. `crew_hours_per_day`
5. `robot_hours_per_day`
6. `drone_flight_minutes_per_day`
7. `oxygen_kg_per_day`
8. `consumables_kg_per_day`
9. `food_kcal_per_day`

### Zones and participating repositories (10 zones, 14 repos)

| Zone ID | Title | Participating repositories |
| --- | --- | --- |
| `life-support` | Life Support & Utilities | `habitat-resource-sandbox` |
| `farm` | Controlled-Environment Farm | `rural-florida-agriculture` |
| `fabrication-yard` | Fabrication & Construction Yard | `open-construction-equipment` |
| `robotics-bay` | Humanoid Robotics Bay | `humanoid-robotics` |
| `drone-ops` | Aerial & Drone Operations | `follow-me-drone-agent`, `aerial-workload-study` |
| `bio-lab` | Biofabrication & Organoid Lab | `bioprinting-workbench`, `organoid-oxygen-lab`, `organoid-phenotyping` |
| `gene-editing-evidence` | Gene-Editing Evidence Desk | `base-editing-evidence` |
| `medical-research` | Medical & Regenerative Research | `regen-workbench`, `iris-color-without-contacts` |
| `neonatal-support-research` | Neonatal & Perfusion Support Research | `artificial-womb-models` |
| `training-center` | STEM Training & Simulation Center | `uniStemCourseSimulators` |

### Canonical service catalog (17 services)

| Service ID | Provider zone | Scope |
| --- | --- | --- |
| `power_and_water_utilities` | `life-support` | Shared electrical bus and bulk/recycled water utility distribution |
| `air_revitalization` | `life-support` | Oxygen replenishment, CO2 scrubbing, and air quality monitoring |
| `food_supply` | `farm` | Controlled-environment crop production and caloric food supply |
| `excavation_and_earthworks` | `fabrication-yard` | Subsurface/site excavation, grading, trenching, and bulk earthmoving |
| `equipment_maintenance` | `fabrication-yard` | Inspection and repair for heavy machinery, robots, and utility rigs |
| `fabrication_bay_time` | `fabrication-yard` | Shared workshop machining/welding, including humanoid and drone part fabrication |
| `robot_labor` | `robotics-bay` | Supervised humanoid/articulated robot operations across zones |
| `aerial_inspection` | `drone-ops` | Autonomous follow-me and perimeter/screenhouse optical/telemetry flights |
| `aerial_task_scheduling` | `drone-ops` | Aerial survey workload auditing, dispatch scheduling, and coverage-gap review |
| `crop_trait_evidence` | `gene-editing-evidence` | Curated plant/crop base-editing evidence rollups (evidence only) |
| `tissue_model_research` | `bio-lab` | Bioprinting geometry and Krogh/slab vascular supply boundary artifacts |
| `oxygen_transport_modeling` | `bio-lab` | Diffusion-reaction oxygen transport and perfusion boundary modeling |
| `organoid_phenotype_readout` | `bio-lab` | Organoid phenotyping metrics and operations-context planning readouts |
| `evidence_desk` | `medical-research` | Cross-study reproducible evidence catalog and byte verification |
| `ocular_pharmacology_evidence` | `medical-research` | Non-clinical ocular pharmacology and iris-pigmentation evidence auditing |
| `perfusion_life_support_modeling` | `neonatal-support-research` | Dimensionless perfusion and habitat-occupancy support interface modeling |
| `crew_training` | `training-center` | Interactive STEM, habitat, agriculture, construction, and robotics simulation courses |

Custom extension service IDs are permitted when prefixed with `x_` and formatted
as lowercase `snake_case` (`^x_[a-z0-9]+(?:_[a-z0-9]+)*$`).

## Contribution schema (`settlement-contribution/1`)

Required exact top-level keys:

- `schema`: `"settlement-contribution/1"`
- `scenario_id`: `"settlement-001"`
- `scenario_sha256`: 64-character lowercase hex SHA-256 of the vendored `scenario.json` bytes
- `repo`: repository directory name listed under `zone_id` in `scenario.json`
- `zone_id`: declared zone ID in `scenario.json`
- `site`: one of `scenario.sites`
- `synthetic`: boolean `true`
- `resources`: list of `{resource, direction, value, status, basis, source_ref}`
  - `direction`: `"demand"` or `"supply"` (no duplicate `(resource, direction)` pairs)
  - `status`: `"derived"`, `"declared_assumption"`, or `"not_assessed"`
  - `value`: `null` **if and only if** `status == "not_assessed"`; otherwise a finite non-negative number
  - **Coverage rule:** all 9 canonical resources must appear at least once so gaps stay explicit; never impute missing values
- `services`: list of `{service_id, direction, counterpart_zone, status, description}`
  - `direction`: `"provides"` or `"needs"`
  - `counterpart_zone`: declared `zone_id` or `null`
  - `status`: one of `"derived"`, `"declared_assumption"`, `"not_assessed"`, `"evidence_only"`, `"planned"`
- `dependencies`: list of `{on_repo, reason}`
- `gates`: list of non-empty strings describing open validation gates
- `generated_by`: exact command used to emit the file

## CLI commands

```sh
# Emit habitat-resource-sandbox's own contribution from local fixtures
python3 -B settlement.py emit-habitat \
  --out examples/settlement-001/contributions/habitat-resource-sandbox.json

# Validate one contribution against examples/settlement-001/scenario.json
python3 -B settlement.py validate-contribution \
  examples/settlement-001/contributions/habitat-resource-sandbox.json

# Compute deterministic balance-report.json, balance-report.md, and balance.csv
python3 -B settlement.py balance \
  examples/settlement-001/scenario.json \
  examples/settlement-001/contributions \
  --out examples/settlement-001/balance
```

## Contribution provenance

| Repository | Zone | Commit | Contribution SHA-256 | Bytes |
| --- | --- | --- | --- | ---: |
| `habitat-resource-sandbox` | `life-support` | local branch `agy/settlement-001` | `b8803899267bc7228a7383fed7626eb8e0ee61ce07899972cf74b059059e3e81` | 7598 |

*(Cross-repository contributions from sibling repositories will be appended in the hub balance pass once validated.)*
