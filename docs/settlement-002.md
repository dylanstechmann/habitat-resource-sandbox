# Settlement-002 Multi-Site Comparative Scenario Contract

> **AI-assisted personal hobby and learning prototype.** All quantities, 7-site
> profiles, service links, and balance ledgers in `settlement-002` are synthetic
> and illustrative. `BG-001..015` remain **UNRESOLVED**, integrated
> `deep-space-ship` remains **deferred**, and `sustainability` remains
> **`not_assessed`**. Nothing here claims physical, habitation, life-support,
> clinical, biological, agronomic, fabrication, or construction readiness.

## Overview

`settlement-002` extends the `settlement-001` earth-subsurface baseline into a
**7-site comparative contract** (`settlement-scenario/2`,
`settlement-contribution/2`, `settlement-multisite-balance/2`) across all 14
participating repositories without altering any `settlement-001` file or pin.

### Canonical scenario (`examples/settlement-002/scenario.json`)

- **SHA-256:** `6ea84242c01b3dfdb44ce62723e6de99651c0ccab531f7f120cfd0ea1b35e9ea`
- **Size:** `9129` bytes (canonical UTF-8 LF JSON, sorted keys, 2-space indent)
- **Horizon:** `30` synthetic days (`population.residents = 24`)

### 7 Modeled Sites + 1 Deferred Site

| Site ID | Tier | Gravity (g) | Source fixture |
| --- | --- | ---: | --- |
| `earth-subsurface` | `priority_integrated` | `1.0` | `examples/subsurface-profiles.json` |
| `moon-subsurface` | `priority_integrated` | `0.165` | `examples/subsurface-profiles.json` |
| `mars-subsurface` | `priority_integrated` | `0.38` | `examples/subsurface-profiles.json` |
| `earth-underwater` | `comparative_exploration` | `1.0` | `scenarios.json` |
| `orbital-station` | `comparative_exploration` | `0.0` | `examples/iss-like-station-resource-exploration.json` |
| `satellite-platform` | `comparative_exploration` | `0.0` | `examples/satellite-platform-resource-exploration.json` |
| `sky-island` | `comparative_exploration` | `1.0` | `examples/sky-island-resource-exploration.json` |
| `deep-space-ship` | `deferred` | — | `examples/spaceship-concept-boundary.json` |

## Contribution schema (`settlement-contribution/2`)

Required exact top-level keys: `schema` (`"settlement-contribution/2"`),
`scenario_id` (`"settlement-002"`), `scenario_sha256`, `repo`, `zone_id`,
`synthetic` (`true`), `site_profiles` (list of 7 objects covering all 7 site IDs,
each with `{site_id, applicability, applicability_note, resources}`), `services`,
`dependencies`, `gates`, and `generated_by`.

- `applicability` must be one of `"applicable"`, `"limited_envelope"`, or `"not_applicable"`.
- Every site profile must include all 9 canonical resources with `value: null` iff
  `status == "not_assessed"` (never impute).
- Repositories with zero numeric entries across all 7 sites are automatically
  classified as `evidence_or_dimensionless_only` in the balance report.

## CLI commands

```sh
# Emit habitat-resource-sandbox's 7-site contribution
python3 -B settlement_multisite.py emit-habitat \
  --out examples/settlement-002/contributions/habitat-resource-sandbox.json

# Validate one settlement-contribution/2 file
python3 -B settlement_multisite.py validate-contribution \
  examples/settlement-002/contributions/habitat-resource-sandbox.json

# Compute deterministic 7-site balance JSON, Markdown, and CSVs
python3 -B settlement_multisite.py balance-multisite \
  examples/settlement-002/scenario.json \
  examples/settlement-002/contributions \
  --out examples/settlement-002/balance
```

## Contribution provenance

| Repository | Zone | Commit (`agy/settlement-002`) | Participation class | Contribution SHA-256 | Bytes |
| --- | --- | --- | --- | --- | ---: |
| `habitat-resource-sandbox` | `life-support` | local branch `agy/settlement-002` | `operational` | `d35900e4fe968042f2ca6efd06676fd2b48c5eaee8fab1af08d1d7bf6c92c152` | 33611 |

*(Sibling repository contributions and 14-repo 7-site balance digests will be populated in Phase 3.)*
