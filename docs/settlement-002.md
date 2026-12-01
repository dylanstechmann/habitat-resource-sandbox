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

## Contribution provenance (14 repositories, 7 sites each)

| Repository | Zone | Commit (`agy/settlement-002`) | Participation class | Contribution SHA-256 | Bytes |
| --- | --- | --- | --- | --- | ---: |
| `aerial-workload-study` | `drone-ops` | `36070144` | `operational` | `4897a48c44a1628d604bf675bd65a240abd220a4dddd601334ced1e8346f1a53` | 30857 |
| `artificial-womb-models` | `neonatal-support-research` | `adbae552` | `evidence_or_dimensionless_only` | `ca599c0b51f1be9db316274b100e9c0610dea3498519acfd41bed7e009f41996` | 62419 |
| `base-editing-evidence` | `gene-editing-evidence` | `2a91bd1d` | `evidence_or_dimensionless_only` | `059ea4c3df819c49b8dea0ad4937d35e80b44f1fe910693afa0e291dc87e72a9` | 37212 |
| `bioprinting-workbench` | `bio-lab` | `d92b2a35` | `operational` | `99ec404b70c1f9d4aaa83522f1fc1fab930e322ff9ce7e3559a2e97ec8bf8d57` | 46459 |
| `follow-me-drone-agent` | `drone-ops` | `ea910e7b` | `operational` | `701d939feafaa274924011662c7e326d4c5cbb4087e60ecf91479fa973f87f65` | 36330 |
| `habitat-resource-sandbox` | `life-support` | `fe3b4b26` | `operational` | `d35900e4fe968042f2ca6efd06676fd2b48c5eaee8fab1af08d1d7bf6c92c152` | 33611 |
| `humanoid-robotics` | `robotics-bay` | `b03652ab` | `operational` | `692db7ffabc3f8b3ebd01fa485d72b997a527f3aabf3c48f103105d66e888d45` | 42422 |
| `iris-color-without-contacts` | `medical-research` | `ed717d27` | `evidence_or_dimensionless_only` | `e7345fdce7a05b253054466976fcf54d5f97e452ec002ca9135699045fac0836` | 37454 |
| `open-construction-equipment` | `fabrication-yard` | `9d88ebc8` | `operational` | `0dced13845bb2ab6e3d73a5121e2389b63f18b218d29b7f632e909803867dbec` | 44573 |
| `organoid-oxygen-lab` | `bio-lab` | `aac786f3` | `operational` | `cd18801c08c619d31d43650f382bcbb0c4d9369ed43dde81d09e02a4075f85e1` | 38177 |
| `organoid-phenotyping` | `bio-lab` | `378fc09f` | `operational` | `4f1f20ac733e26b4502cd39f867454bafe621554ca848900582a1f6292d0b7ce` | 38819 |
| `regen-workbench` | `medical-research` | `1fd2b734` | `operational` | `3faf18434a4f4f99cb564e738e40a53df59b9b258ffab2e0f8400a87162f41bf` | 38049 |
| `rural-florida-agriculture` | `farm` | `a18f2e21` | `operational` | `7f71409d6db8920073b971e4c7e652752be8c549a8bb0a2af99762bd6bf13d08` | 48515 |
| `uniStemCourseSimulators` | `training-center` | `91b07864` | `operational` | `b125d5c57b0f894b36237814be26483bff644e7755e4e29de0aeb0ccdb84ba8b` | 37712 |

## 14-repository 7-site balance outputs and summary

Deterministic outputs generated under `examples/settlement-002/balance/`:

| Artifact | SHA-256 | Bytes |
| --- | --- | ---: |
| `examples/settlement-002/balance/multisite-balance.json` | `4fe6768685526a8d5005e8c58a54e7e8ad267840a3a6e5f7844d7a89258eb736` | 720262 |
| `examples/settlement-002/balance/multisite-balance.md` | `d37b887a7867fa9a225ddf4fc8703bbc2eee6e3c7fe64c5af28afa94b78854d4` | 35362 |
| `examples/settlement-002/balance/multisite-balance.csv` | `69cc79ec72242a33ae59ce1be3ca4ec757ac9fb83f8facecf94d3d624debc133` | 6556 |
| `examples/settlement-002/balance/site-summary.csv` | `69d83fcdc2fd104a902ecb43b885813c4e6a98acb0128f0215e8840536a3f9e5` | 945 |

Key findings from `examples/settlement-002/balance/multisite-balance.md` (all synthetic/illustrative; `sustainability: not_assessed`; `BG-001..015` UNRESOLVED; `deep-space-ship` deferred):

- **Coverage:** 14/14 repositories, 10/10 zones, 7/7 sites; **0 unmet service needs** and **0 unused provides**.
- **Participation classes:** **11 `operational`** repos and **3 `evidence_or_dimensionless_only`** repos (`artificial-womb-models`, `base-editing-evidence`, `iris-color-without-contacts`).
- **Crew hours flipped to surplus on all 6 crewed sites** (`+93.40` to `+108.73` h/day; `0` on uncrewed `satellite-platform`) once 24-resident reference shift hours (`144` h/day) are accounted for.
- **Food caloric reference band assessed for the first time:** `rural-florida-agriculture`'s placeholder reference band supplies `12,263` kcal/day on `earth-subsurface` (`23.2%` of the `52,800` kcal/day 24-resident demand → `-40,537` kcal/day net) down to `2,854` kcal/day on `orbital-station` and `sky-island` (`-49,946` kcal/day net).
- **Cross-site physics shifts:** `oxygen_kg_per_day` is positive on `earth-subsurface` (`+0.62` kg/d) and `moon-subsurface` (`+0.20` kg/d) but flips to deficit on `mars-subsurface` (`-0.030005` kg/d). Open-air rotorcraft (`drone-ops`) narrow the Earth deficit to `-60` min/d (`120` vs `180`), drop to `0` (`not_applicable`) on vacuum `moon-subsurface`/`satellite-platform` and subsea `earth-underwater`, and leave `-28.5` / `-20` / `-30` min/d gaps on `mars-subsurface` / `orbital-station` / `sky-island`.
- **`robot_hours_per_day` remains in surplus across all 7 sites** (`+1.0` to `+4.12` h/day), while `humanoid-robotics` quantifies `fabrication_bay_time` spares demand (`0.28`–`2.99` h/week) aligned with `open-construction-equipment`'s `fab-schedule.json`.
- **Diagnostic module scaling:** single-module habitat fixtures need `7–8` electricity modules and `5` water modules on Earth/Moon/Mars (`4–6` electricity and `2` water modules on underwater/orbital/sky-island; `2` electricity and `4` water modules on `satellite-platform`).
