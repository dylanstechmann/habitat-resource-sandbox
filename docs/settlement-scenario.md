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

## Contribution provenance (14 repositories)

| Repository | Zone | Commit (`agy/settlement-001`) | Participation class | Contribution SHA-256 | Bytes |
| --- | --- | --- | --- | --- | ---: |
| `aerial-workload-study` | `drone-ops` | `e8d26e55` | `operational` | `a3739f8d3668e39cf8e2f393772cc5158e0959f2aee1b7cd921ddefd9734af5b` | 7408 |
| `artificial-womb-models` | `neonatal-support-research` | `a091c3ac` | `evidence_or_dimensionless_only` | `ceb2d955c49c32d6a346d26715bfd22744e2947ce6799ed0f86464675a0eab14` | 10752 |
| `base-editing-evidence` | `gene-editing-evidence` | `d7355371` | `evidence_or_dimensionless_only` | `39baae989ebdc2617e89de03667bbea865b2cdc29aa22edc8e953013c1a98031` | 8484 |
| `bioprinting-workbench` | `bio-lab` | `19f416d6` | `operational` | `386c15016ca5c5c75fc56021ab6cf10c99fe2c5b30675c04ccb9985c12bccbe8` | 10026 |
| `follow-me-drone-agent` | `drone-ops` | `474f67a3` | `operational` | `f4084af57268009d4eb9cc74be972e99b291c9b9a6c780da657b5e4225f45f2b` | 8404 |
| `habitat-resource-sandbox` | `life-support` | `2424fc3` | `operational` | `b8803899267bc7228a7383fed7626eb8e0ee61ce07899972cf74b059059e3e81` | 7598 |
| `humanoid-robotics` | `robotics-bay` | `0fcd51e5` | `operational` | `1cc00f5c613f776061736ba26a16925565142b673b617b6878c73fb8436d3e61` | 9305 |
| `iris-color-without-contacts` | `medical-research` | `741bc90e` | `evidence_or_dimensionless_only` | `f23e60018ba012f42a732e27c2ae696347ec5ee9264747f6f732c360fd4de793` | 7594 |
| `open-construction-equipment` | `fabrication-yard` | `0dca4645` | `operational` | `12ecab632b3105eb03a3e8ae3d1952c0a1f88811522ba7bb356bd9d53c7c939d` | 10197 |
| `organoid-oxygen-lab` | `bio-lab` | `6f4355de` | `operational` | `ee0a1e9b5aab2c6e8302c6554d0819276bbcd5d9d8efb17473789939a56ad2b3` | 8038 |
| `organoid-phenotyping` | `bio-lab` | `8756ea4b` | `operational` | `7b62d3f03cce337d95a2cbecb16f27cbdfe628090af308c2156f8532c1a5b172` | 8366 |
| `regen-workbench` | `medical-research` | `7a3c8cb9` | `operational` | `d44da09bf3ebc6291b437c8daa4632021b94ddb799e4478367f9882a0bc33435` | 10057 |
| `rural-florida-agriculture` | `farm` | `a1ba0927` | `operational` | `d410f7d9ae16c4f06f499b00e09a5e3ea6a214766dcae6cf7287bd357be8208c` | 10908 |
| `uniStemCourseSimulators` | `training-center` | `6ff314f1` | `operational` | `1bdfdeba1080934a0c42df7090ee28809a0f5496128a38c64aadd08d0cec53f3` | 7931 |

## 14-repository balance outputs and summary

Deterministic outputs generated under `examples/settlement-001/balance/`:

| Artifact | SHA-256 | Bytes |
| --- | --- | ---: |
| `examples/settlement-001/balance/balance-report.json` | `738b3e269be66335c4808309abc289da21cbb8b15ed03d208cdf08b0543756e8` | 138831 |
| `examples/settlement-001/balance/balance-report.md` | `b7966ef19718fcc2232c57a8f5d60a287810037f0356ff60141e67fe1dd9ce8d` | 24684 |
| `examples/settlement-001/balance/balance.csv` | `1f316d2cb7da83cb782042406801cd2b065cad6a9f2cc16baf88fc4cb5bbc594` | 690 |

Key findings from `examples/settlement-001/balance/balance-report.md` (all synthetic/illustrative; `sustainability: not_assessed`; `BG-001..015` UNRESOLVED):

- **Coverage:** 14/14 repositories and 10/10 zones covered; `zones_without_contribution` and `repos_without_contribution` are both empty.
- **Participation classes:** 11 `operational` repositories (`aerial-workload-study`, `bioprinting-workbench`, `follow-me-drone-agent`, `habitat-resource-sandbox`, `humanoid-robotics`, `open-construction-equipment`, `organoid-oxygen-lab`, `organoid-phenotyping`, `regen-workbench`, `rural-florida-agriculture`, `uniStemCourseSimulators`) and 3 `evidence_or_dimensionless_only` repositories (`artificial-womb-models`, `base-editing-evidence`, `iris-color-without-contacts`), whose all-`not_assessed` physical entries are by design and not operational data gaps.
- **Net deficits (6 assessed resources):**
  - `electricity_kwh_per_day`: supply `144`, demand `982.747419`, net `-838.747419`
  - `water_l_per_day`: supply `48`, demand `216.8884`, net `-168.8884`
  - `floor_area_m2`: supply `9`, demand `812`, net `-803`
  - `crew_hours_per_day`: supply `0`, demand `42.791191`, net `-42.791191`
  - `drone_flight_minutes_per_day`: supply `1.5`, demand `180`, net `-178.5`
  - `consumables_kg_per_day`: supply `0`, demand `0.023543`, net `-0.023543`
- **Assessed surpluses (with explicit `not_assessed` gaps):** `robot_hours_per_day` (`7.671429` supply vs `4.159755` demand, net `+3.511674`) and `oxygen_kg_per_day` (`2.3` supply vs `1.68001` demand, net `+0.61999`).
- **Fully unassessed resource:** `food_kcal_per_day` (`0` supply / `0` demand / `14` `not_assessed` entries; `no_assessed_values`, never imputed).
- **Services:** **Unmet service needs:** none — every needed service has at least one declared provider. **Unused provides:** none — every provided service has at least one declared consumer.
