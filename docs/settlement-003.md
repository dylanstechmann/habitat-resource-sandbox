# Settlement-003 Operations & Longevity Contract

> **AI-assisted personal hobby and learning prototype.** All quantities, weekly
> task hours, performer capacities, and longevity links in `settlement-003` are
> synthetic and illustrative. `BG-001..015` remain **UNRESOLVED**,
> `sustainability` remains **`not_assessed`**, and integrated `deep-space-ship`
> remains **`exploratory_deferred`**. Nothing here claims clinical, wet-lab
> protocol, therapeutic, habitation, life-support, agronomic, fabrication, or
> construction readiness.

## Overview

`settlement-003` builds additively on top of `settlement-002` (pinned via
`base_scenario.sha256 = 6ea84242c01b3dfdb44ce62723e6de99651c0ccab531f7f120cfd0ea1b35e9ea`)
without modifying any `settlement-001`, `settlement-002`, or `fabrication-001`
files. It introduces a weekly operations task-and-capability contract paired
with structured longevity-hallmark provenance across **9 sites** and **15
repositories**, implemented in the single-file, pure-stdlib, vendorable module
`settlement_operations.py`.

### Canonical Scenario (`examples/settlement-003/scenario.json`)

- **Schema:** `settlement-operations-scenario/1`
- **Horizon:** `week`
- **SHA-256:** `c5ec0463af9f6ed752ff8cb39713ca837bd8c80b98f7d0114fa46f3c4c8219c6`
- **Size:** `11221` bytes (canonical UTF-8 LF JSON, sorted keys, 2-space indent)
- **Hallmarks citation:** López-Otín et al. (2023), *Hallmarks of aging: An
  expanding universe*, Cell 186(2):243–278,
  `doi:10.1016/j.cell.2022.11.001`

### 9 Sites

Copies the 7 `settlement-002` sites verbatim and adds two sites:

| Site ID | Tier | Gravity (g) | Source fixture |
| --- | --- | ---: | --- |
| `earth-subsurface` | `priority_integrated` | `1.0` | `examples/subsurface-profiles.json` |
| `moon-subsurface` | `priority_integrated` | `0.165` | `examples/subsurface-profiles.json` |
| `mars-subsurface` | `priority_integrated` | `0.38` | `examples/subsurface-profiles.json` |
| `earth-underwater` | `comparative_exploration` | `1.0` | `scenarios.json` |
| `orbital-station` | `comparative_exploration` | `0.0` | `examples/iss-like-station-resource-exploration.json` |
| `satellite-platform` | `comparative_exploration` | `0.0` | `examples/satellite-platform-resource-exploration.json` |
| `sky-island` | `comparative_exploration` | `1.0` | `examples/sky-island-resource-exploration.json` |
| `earth-surface-rural-florida` | `terrestrial_field_site` | `1.0` | `rural-florida-agriculture/examples/settlement-003/farm-operations-tasks.json` |
| `deep-space-ship` | `exploratory_deferred` | `0.0` | `examples/spaceship-concept-boundary.json` (`boundary_ref` pinned) |

### 10 Zones & 15 Contributing Repositories

Retains the 10 zones from `settlement-002` and adds `open-perfusion-rig` to
`bio-lab`, covering 15 sorted `contributing_repos`:
`aerial-workload-study`, `artificial-womb-models`, `base-editing-evidence`,
`bioprinting-workbench`, `follow-me-drone-agent`, `habitat-resource-sandbox`,
`humanoid-robotics`, `iris-color-without-contacts`,
`open-construction-equipment`, `open-perfusion-rig`, `organoid-oxygen-lab`,
`organoid-phenotyping`, `regen-workbench`, `rural-florida-agriculture`, and
`uniStemCourseSimulators`.

### Controlled Vocabularies

- **`performer_classes` (6):** `crew`, `humanoid`, `drone`,
  `construction_equipment`, `fabrication_bay`, `software_agent`.
- **`skills` (22):** `earthmoving_bulk`, `grading`, `trenching`,
  `lifting_heavy`, `material_transport`, `manipulation_general`,
  `fine_manipulation_bench`, `liquid_handling`, `sterile_technique`,
  `instrument_operation`, `aerial_survey`, `aerial_spot_inspection`,
  `crop_scouting`, `planting_harvesting`, `irrigation_maintenance`,
  `machine_maintenance`, `additive_fabrication`, `machining_welding`,
  `eva_microgravity_servicing`, `data_review_evidence`, `scheduling_planning`,
  `teaching_training`.
- **`safety_classes` (4, lowest → highest):** `S0_software_only`,
  `S1_supervised_low_risk`, `S2_human_in_loop`, `S3_crew_judgement_only`.
- **`readiness` (7):** `R0`, `R1`, `R2`, `R3`, `R4`, `R5`, `software`.
- **`statuses` (3):** `declared_assumption`, `derived`, `evidence_only`.
- **`hallmarks` (12, López-Otín et al. 2023):** `genomic_instability`,
  `telomere_attrition`, `epigenetic_alterations`, `loss_of_proteostasis`,
  `disabled_macroautophagy`, `deregulated_nutrient_sensing`,
  `mitochondrial_dysfunction`, `cellular_senescence`, `stem_cell_exhaustion`,
  `altered_intercellular_communication`, `chronic_inflammation`, `dysbiosis`.
- **`approaches` (7):** `gene_editing`, `cell_replacement`,
  `tissue_engineering`, `organ_replacement_or_perfusion`, `in_vitro_models`,
  `pharmacological`, `education_training`.
- **`evidence_levels` (3):** `literature_evidence_only`, `in_silico_model`,
  `synthetic_fixture`.

## Contribution Schema (`operations-contribution/1`)

Unknown keys are rejected at every object level.

- **Top-level exact keys (13):** `schema` (`"operations-contribution/1"`),
  `scenario_id`, `scenario_sha256`, `repo`, `zone_id`, `generated_by`,
  `disclaimer`, `tasks`, `capabilities`, `longevity_links`, `longevity_note`,
  `gates`, `dependencies`.
- **Task exact keys (10):** `task_id` (`"<repo>:..."`, unique), `title`,
  `zone_id`, `site_ids`, `required_skills`, `safety_class`, `hours_per_week`
  (non-negative decimal string, ≤ 6 fractional digits, no exponent), `status`,
  `source_ref` (safe repo-relative POSIX path), `longevity_hallmarks`.
- **Capability exact keys (9):** `capability_id` (`"<repo>:..."`, unique),
  `performer_class`, `skills`, `site_ids`, `max_safety_class`,
  `hours_per_week`, `readiness`, `status`, `source_ref`.
- **Longevity link exact keys (6):** `link_id` (`"<repo>:..."`, unique),
  `hallmarks`, `approach`, `evidence_level`, `description`, `source_ref`.
- **`longevity_note`:** required non-empty string when `longevity_links` is
  empty; otherwise `null` or a non-empty string.
- **Dependency exact keys (2):** `on_repo`, `reason`.

## Habitat Contribution (`examples/settlement-003/contributions/habitat-resource-sandbox.json`)

- **SHA-256:** `e1995eae0262c9ad4d633e68af816b200ccbd68abfb4661f55ba6e3eb1802ef1`
- **Size:** `15406` bytes
- **Crew capabilities (9, all 22 skills, `S3_crew_judgement_only`, `R0`,
  `declared_assumption`):**
  - 6 crewed `settlement-002` sites derived as `net_crew_h_per_day × 7` from
    `examples/settlement-002/balance/multisite-balance.json` (`653.803332` to
    `761.086669` h/wk).
  - `satellite-platform`: `0` h/wk (uncrewed in `settlement-002`).
  - `earth-surface-rural-florida`: `80` h/wk (2 people × 40 h/wk).
  - `deep-space-ship`: `0` h/wk (`exploratory_deferred`).
- **Life-support tasks (5):** scrubber filter swap (`air.py`, 6 h/wk,
  `S1_supervised_low_risk`), atmosphere leak inspection (`air.py`, 4 h/wk,
  `S2_human_in_loop`), water-loop maintenance (`recycling.py`, 6 h/wk,
  `S2_human_in_loop`), thermal-loop servicing (`thermal.py`, 4 h/wk,
  `S2_human_in_loop`), and orbital/satellite EVA utility inspection
  (`maintenance.py`, 3 h/wk, `S2_human_in_loop`).
- **Longevity links:** empty (`[]`) with explicit `longevity_note` explaining
  that `habitat-resource-sandbox` models synthetic life-support utilities rather
  than biological aging hallmarks.

## Phase 3 Allocation Engine (`settlement_operations_allocator.py`)

To keep the vendorable contract validator `settlement_operations.py` completely
byte-identical across all 15 contributing repositories (SHA-256
`fb45a5010c0db2917913efa9fc7dfab8d63b81b9a0612ff7718751b9122ec402`), the Phase 3
hub allocation engine lives in the pure-stdlib sibling module
`settlement_operations_allocator.py`. The `allocate` subcommand in
`settlement_operations.py` intentionally remains a Phase 1 stub (exits `2`).

`settlement_operations_allocator.py` validates `examples/settlement-003/scenario.json`,
all **15** `operations-contribution/1` files in
`examples/settlement-003/contributions/`, and the `settlement-002` baseline
ledger (`examples/settlement-002/balance/multisite-balance.json`), then runs a
deterministic `Decimal` allocation across all **235** expanded `(task, site)`
units (`740.501` h/wk total synthetic demand: `292.8135` h/wk automated,
`447.6875` h/wk crew, `0` h/wk unallocated; overall automation fraction
`0.395426`) and emits 6 deterministic UTF-8 LF artifacts into
`examples/settlement-003/allocation/`:

- `allocation.json` (`settlement-operations-allocation/1`, canonical sorted JSON)
- `allocation.md` (summary report with per-site, humanoid-gap, crosscheck, and longevity tables)
- `task-assignments.csv` (235 `(site_id, task_id)` rows sorted by `site_id, task_id`)
- `site-summary.csv` (9 sites in `scenario.json` order)
- `humanoid-gaps.csv` (6 ranked missing humanoid prerequisite skills on `<= S2_human_in_loop` tasks)
- `longevity-coverage.csv` (12 López-Otín et al. 2023 hallmarks in canonical order)

### Key Synthetic Phase 3 Findings (Agent-Run; Owner Review Pending)

- **Per-site automation:** ranges from `0.313125` (`moon-subsurface`) to
  `0.669617` (`earth-surface-rural-florida`, where `construction_equipment`
  covers `23` of `24` h/wk) and `1` (`satellite-platform`, 2 uncrewed
  microgravity tasks totaling `4` h/wk handled by the R0 orbital humanoid
  concept). `deep-space-ship` remains `exploratory_deferred` (`0` tasks).
- **`settlement-002` baseline crosscheck:** allocated weekly `humanoid` hours
  exceed the `settlement-002` net robot surplus (`robot_hours_per_day.net × 7`)
  at **`earth-subsurface`** (`27.25` vs `24.581718` h/wk) and
  **`orbital-station`** (`15.5` vs `13.219472` h/wk); the other 5
  `settlement-002` sites stay `within_settlement_002_surplus`, while
  `earth-surface-rural-florida` and `deep-space-ship` carry `no_baseline`.
- **Ranked humanoid skill gaps (`<= S2_human_in_loop`, `330.1875` unique h/wk;
  multi-skill tasks list each missing prerequisite skill):**
  1. `instrument_operation` (`152.1875` h/wk, 7 sites, 8 tasks, 5 longevity-linked)
  2. `liquid_handling` (`81` h/wk, 6 sites, 3 tasks, 2 longevity-linked)
  3. `planting_harvesting` (`58` h/wk, 7 sites, 4 tasks, 0 longevity-linked)
  4. `data_review_evidence` (`35` h/wk, 6 sites, 2 tasks, 2 longevity-linked)
  5. `irrigation_maintenance` (`28` h/wk, 7 sites, 4 tasks, 0 longevity-linked)
  6. `sterile_technique` (`21` h/wk, 6 sites, 1 task, 1 longevity-linked)
- **Longevity hallmarks coverage (López-Otín et al. 2023):** `11/12` covered by
  at least one `longevity_link` (`uncovered_hallmarks`: `dysbiosis`); `7/12`
  covered by non-educational research/modeling repos
  (`research_uncovered_hallmarks`: `telomere_attrition`,
  `loss_of_proteostasis`, `disabled_macroautophagy`, `chronic_inflammation`,
  `dysbiosis`).

## CLI Commands

```sh
# Validate any operations-contribution/1 file (with optional on-disk source_ref check)
python3 -B settlement_operations.py validate-contribution \
  examples/settlement-003/contributions/habitat-resource-sandbox.json \
  --scenario examples/settlement-003/scenario.json \
  --repo-root .

# Re-emit habitat-resource-sandbox's operations contribution
python3 -B settlement_operations.py emit-habitat \
  --out examples/settlement-003/contributions/habitat-resource-sandbox.json

# Verify scenario validity, byte-exact habitat contribution, and source_refs
python3 -B settlement_operations.py check

# Run the Phase 3 allocation engine across all 15 contributions and emit all 6 outputs
python3 -B settlement_operations_allocator.py allocate \
  --scenario examples/settlement-003/scenario.json \
  --contributions examples/settlement-003/contributions \
  --base-balance examples/settlement-002/balance/multisite-balance.json \
  --out-dir examples/settlement-003/allocation

# Validate all 15 contributions, re-allocate into a temp dir, and verify byte-exact outputs
python3 -B settlement_operations_allocator.py check
```
