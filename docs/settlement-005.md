# Settlement-005: 14-Repo Active Portfolio Operations, 4-Scenario Counterfactual CAP-INC, Dual Crosscheck & Energy/Thermal Overlay

> **AI-assisted personal hobby and learning prototype (agent-run analysis; owner
> review pending).** All weekly task hours, performer capacities, humanoid skill
> gaps, 4-scenario counterfactual `CAP-INC` replays, dual `settlement-002`
> crosschecks, energy/thermal overlays, 14-repo deep-space Ledger 1/2/4
> sensitivity deltas, and longevity `evidence_depth` / `owner_review_status`
> annotations in `settlement-005` are synthetic and illustrative.
> `BG-001..015` remain **UNRESOLVED**, `sustainability` remains
> **`not_assessed`**, `physical_flight_ready` remains **`false`**,
> `habitability_assessed` remains **`false`**, `sterile_fluid_path` remains
> **`false`**, and all hardware remains **R0 / simulation-only**
> (`physical_operation_authorized=false`). Nothing here claims flight,
> spacecraft design, radiation-transport, clinical, wet-lab protocol,
> therapeutic, habitation, life-support, agronomic, electrical, fabrication, or
> construction readiness.

---

## Part 1 — 14-Repo Active Portfolio Contract (`settlement_005_contract.py`)

`settlement_005_contract.py` (`66,976` bytes, SHA-256
`e7835fac2ac0c7d4af753f0c92c229546ca0ee2c5e6a015a1b4ac8db3dfd5607`) is the
pure-stdlib, vendorable contract module byte-frozen across all **14 active**
contributing repositories. The Phase 3 allocation engine lives in the sibling
pure-stdlib module [`settlement_005_allocator.py`](../settlement_005_allocator.py)
so the contract module stays byte-identical.

### Canonical Hub Scenario & Contract Artifacts

| File | Schema | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [`examples/settlement-005/scenario.json`](../examples/settlement-005/scenario.json) | `settlement-operations-scenario/3` | `15581` | `0be359efe13d7fd471f9e825d8a384507638dda0080895e984ff94ad61611217` |
| [`examples/settlement-005/contributions/habitat-resource-sandbox.json`](../examples/settlement-005/contributions/habitat-resource-sandbox.json) | `operations-contribution/3` | `17678` | `2061425b6bab1e81e3ef3b033dd9ea75f3d29b433d61aab6ef83e60695ae36df` |

### Key Extensions Over `settlement-004`

1. **Active 14-repo portfolio + read-only 6-repo retirement lineage:** prunes 6
   retired `settlement-004` repositories (`open-perfusion-rig`,
   `organoid-oxygen-lab`, `organoid-phenotyping`, `regen-benchmark-kit`,
   `senescence-module-score`, `senolytic-likeness-screen`) into read-only
   `scenario.retired_repos` (with byte-pinned frozen `settlement-004`
   contribution digests) while retaining all **10 zones** and **9 sites**
   (including `comparative_transit_ledger` `deep-space-ship` anchored to frozen
   [`examples/settlement-004/deep-space-ship-ledgers-v2.json`](../examples/settlement-004/deep-space-ship-ledgers-v2.json)).
2. **Strict live-dependency enforcement:** every `dependencies[].on_repo` must
   target an active repo in `scenario.contributing_repos` (verified **`83`**
   live dependencies across all 14 contributions and **`0`** dangling
   retired-repository dependencies).
3. **Required `owner_review_status` & strict non-overclaiming invariants:**
   every `operations-contribution/3` longevity link requires both
   `evidence_depth` (7-tier ladder, López-Otín et al., 2023, *Cell*
   186(2):243–278, `doi:10.1016/j.cell.2022.11.001`) and `owner_review_status`
   (`reviewed_with_claim_limits`, `pending`, or
   `not_applicable_synthetic_or_curriculum`).

---

## Part 2 — Phase 3 14-Repo Hub Allocator (`settlement_005_allocator.py`)

`settlement_005_allocator.py` (pure Python standard library, exact `Decimal`
arithmetic, deterministic canonical JSON and UTF-8 LF CSV/Markdown) validates
all **14** active `operations-contribution/3` files in
`examples/settlement-005/contributions/` alongside frozen read-only
[`examples/settlement-002/balance/multisite-balance.json`](../examples/settlement-002/balance/multisite-balance.json)
and frozen read-only
[`examples/settlement-004/deep-space-ship-ledgers-v2.json`](../examples/settlement-004/deep-space-ship-ledgers-v2.json),
and emits **9** deterministic UTF-8 LF artifacts under
`examples/settlement-005/allocation/`:

| File | Schema / Format | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [`examples/settlement-005/allocation/allocation.json`](../examples/settlement-005/allocation/allocation.json) | `settlement-operations-allocation/3` | `1468270` | `9fb0aadcd290c60f155ef4da096dcb9b797b63fb6bf743c3ead6e6d26f18d178` |
| [`examples/settlement-005/allocation/task-assignments.csv`](../examples/settlement-005/allocation/task-assignments.csv) | 270 baseline `(site_id, task_id)` rows | `72746` | `53bc0da4604d6d0ed819a8c43081c2b4ace4355119e4f27325ba81db85c9475f` |
| [`examples/settlement-005/allocation/site-summary.csv`](../examples/settlement-005/allocation/site-summary.csv) | 9 sites + dual `s002` crosscheck | `1841` | `e81a89b9531c046f522dccbdb310d5dde5e80d1d0f9692a23ff97f3fc81e0c98` |
| [`examples/settlement-005/allocation/humanoid-skill-gaps.csv`](../examples/settlement-005/allocation/humanoid-skill-gaps.csv) | 4 active ranked `<= S2` skill gaps | `1972` | `9b7fb1d1f3ff490c8da1d4c50ba555e72c2c9fb7c65058e142b2d1213d8d1019` |
| [`examples/settlement-005/allocation/longevity-coverage.csv`](../examples/settlement-005/allocation/longevity-coverage.csv) | 12 hallmarks + `evidence_depth` + review | `12990` | `1f3e23633b55df264e8c5c1dd777913d514c9b32d3394ad0c54a3a315c875bd6` |
| [`examples/settlement-005/allocation/counterfactual-cap-inc.csv`](../examples/settlement-005/allocation/counterfactual-cap-inc.csv) | 4 scenarios × (9 sites + total) | `9175` | `2bdaa2ff855fbb68b980bcdedbb961bbfa1a27d60372391f6ccf218fec711ba4` |
| [`examples/settlement-005/allocation/counterfactual-task-assignments.csv`](../examples/settlement-005/allocation/counterfactual-task-assignments.csv) | 1,080 per-task `(scenario, site, task)` rows | `300163` | `99fa4e219ee1f55dc247cfd14bce75d4d26db9f8589adf05a33bd4f29666e1f1` |
| [`examples/settlement-005/allocation/energy-thermal-overlay.csv`](../examples/settlement-005/allocation/energy-thermal-overlay.csv) | 9 sites + `PORTFOLIO_TOTAL` overlay | `4311` | `ddea3d440b0652ba734f93030590a1f3311d415f5f1f3940abb4d1ea7c190df3` |
| [`examples/settlement-005/allocation/allocation-report.md`](../examples/settlement-005/allocation/allocation-report.md) | Markdown summary report | `19705` | `dfbc1868194fd3916fecb85dd511616c66e9150613f5c128216d2145154b09f0` |

---

## Part 3 — Key Synthetic Phase 3 Findings (Agent-Run; Owner Review Pending)

### 1. Baseline 14-Repo 9-Site Allocation (`baseline_r0`)

- **Totals:** `75` task definitions expanded to **`270`** `(task, site)` units
  across `9` sites (`31` capabilities, `38` longevity links, `83` live
  dependencies, **`0`** dangling retired-repo dependencies, **`0`** unallocated
  hours).
- **Demand & split:** **`718.152354` h/wk** total (`347.652354` automated,
  `370.5` crew [`219.5` `<= S2_human_in_loop` + `151` irreducible
  `S3_crew_judgement_only` floor], overall automation fraction **`0.484093`**).
- **Performer class baseline totals:** `crew 370.5`, `software_agent 157`,
  `humanoid 108.5`, `fabrication_bay 48.152354`, `construction_equipment 23`,
  `drone 11` h/wk.
- **Active humanoid skill gaps (`<= S2_human_in_loop`):** unique ceiling
  **`219.5` h/wk** vs non-disjoint sum **`221.5` h/wk** across **4 active**
  hardware skills (retired `organoid-phenotyping` `sterile_technique` and
  `data_review_evidence` gaps drop to zero):
  1. `instrument_operation`: `86.5` h/wk (8 sites, 5 tasks)
  2. `planting_harvesting`: `61` h/wk (8 sites, 5 tasks)
  3. `liquid_handling`: `44` h/wk (7 sites, 3 tasks)
  4. `irrigation_maintenance`: `30` h/wk (8 sites, 5 tasks)

### 2. 4-Scenario Counterfactual `CAP-INC` Replay (Simulation-Only / R0)

Explicitly flagged `counterfactual_simulation_only=true`, `readiness="R0"`,
`physical_operation_authorized=false`, `sterile_fluid_path=false`, and
`BG-001..015 UNRESOLVED`. Unlocks the **4 active hardware skill gaps**
(`instrument_operation`, `planting_harvesting`, `liquid_handling`,
`irrigation_maintenance`) on active humanoid pools excluding
`satellite-platform`:

| Scenario | Automated (h/wk) | Crew (h/wk) | `<= S2` Rem | Auto Frac | Humanoid Alloc / Cap (h/wk) | Fab Bay (h/wk) | Crew Freed (h/wk) | Sat Sites | Pocket Pal Cap / Alloc (kWh/wk) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline_r0` | `347.652354` | `370.5` | `219.5` | `0.484093` | `108.5 / 300.38001` | `48.152354` | `0` | `0` | `600.76002 / 217` |
| `post_cap_inc_same_fleet` | `543.332361` | `174.819993` | `23.819993` | `0.75657` | `271.680007 / 300.38001` | `80.652354` | `195.680007` | `3` | `600.76002 / 543.360014` |
| `post_cap_inc_targeted_fleet_relief` | `567.152354` | `151` | `0` | `0.789738` | `298.5 / 405.38001` | `77.652354` | `219.5` | `0` | `810.76002 / 597` |
| `post_cap_inc_full_fleet_relief` | `567.152354` | `151` | `0` | `0.789738` | `346.5 / 594.38001` | `29.652354` | `219.5` | `0` | `1188.76002 / 693` |

- **Targeted 3-site relief beats full 8-site relief:** only 3 sites saturate in
  `post_cap_inc_same_fleet` (`moon-subsurface` `5.794997` h/wk overflow,
  `mars-subsurface` `2.524996` h/wk overflow, `orbital-station` `15.5` h/wk
  overflow). Adding `+1` Pocket Pal unit **only** on those 3 sites (`+42` Moon,
  `+42` Mars, `+21` Orbital = **`+105` h/wk / `+210` kWh/wk**) clears **100%**
  of `<= S2` overflow across all 9 sites (`0` h/wk remaining, `0` saturated
  sites, exact **`151` h/wk** `S3` crew floor, **`219.5` h/wk** crew freed),
  saving **`189` h/wk (`378` kWh/wk = `54` kWh/d; `64.2857%`)** in added
  capacity envelope AND **`96` kWh/wk (`13.714286` kWh/d)** in allocated
  Pocket Pal charging vs full 8-site relief (`+294` h/wk / `+588` kWh/wk),
  with **`0`** additional crew hours freed by full relief.
- **Cross-class performer displacement & read-only `least_displacement_sensitivity`:**
  under greedy `(-rem_cap, cap_id)` tie-breaking, expanding humanoid pools
  shifts already-automated `fabrication_bay` `machine_maintenance` work onto
  `humanoid` without freeing a single extra crew hour (`3` h/wk `same ->
  targeted` on `mars-subsurface`; `18.5` h/wk `baseline -> full`; `48` h/wk
  `targeted -> full`, adding `+96` kWh/wk charging). The read-only
  `least_displacement_sensitivity` check (`retain_baseline_non_humanoid` and
  `prefer_non_humanoid_stationary_first`) proves **identical per-site and
  portfolio crew hours freed** (`0`, `195.680007`, `219.5`, `219.5`) across all
  4 scenarios when `fabrication_bay` retains its baseline tasks (`0` h/wk
  baseline `fabrication_bay -> humanoid` displacement; `295.5` humanoid h/wk in
  targeted relief, saving `6` kWh/wk vs standard targeted and `37` kWh/wk vs
  standard full).

### 3. Dual `settlement-002` Baseline Crosscheck

Preserves frozen `examples/settlement-002/balance/multisite-balance.json`
unmodified while isolating retired `organoid-phenotyping`'s frozen robot demand
(`9.625` h/wk on `earth-subsurface`; `4.8125` h/wk on `moon-subsurface`,
`mars-subsurface`, `earth-underwater`, `orbital-station`, `sky-island`; `0` on
`satellite-platform`):

- **Against frozen `settlement-002` surplus:** `earth-subsurface` (`24.75` vs
  `24.581718`) and `orbital-station` (`14` vs `13.219472`) remain
  `exceeds_settlement_002_surplus`.
- **Against `active_14_repo_adjusted_surplus`:** `earth-subsurface` (`24.75` vs
  `34.206718`) and `orbital-station` (`14` vs `18.031972`) BOTH flip to
  **`within_active_14_repo_adjusted_surplus`** — all 7 `settlement-002` sites
  are within adjusted robot and crew surpluses (`earth-surface-rural-florida`
  and `deep-space-ship` carry `no_baseline`).

### 4. Energy & Thermal Overlay + 14-Repo Deep-Space Ledger Sensitivity Delta

- **Pruned `settlement-002` electrical demand (`organoid-oxygen-lab` +
  `organoid-phenotyping`):** `12.2475` kWh/d on `earth-subsurface`
  (`988.650014 -> 976.402514` kWh/d), `6.98875` kWh/d on `moon-subsurface`,
  `mars-subsurface`, `earth-underwater`, `orbital-station`, and `sky-island`,
  and `0` on `satellite-platform`.
- **Rural Florida solar & 5-repo compound campus midday coupling:** seasonal
  solar `444 / 355.2 / 488.4` kWh/d and curtailed solar `170.2 / 78 / 217.4`
  kWh/d (baseline / wet / dry); 5-repo compound midday load `31.351548` kWh/d
  base (`40.194292%` of wet-season `78` kWh/d curtailed; `46.648452` kWh/d
  headroom) vs `43.351548` kWh/d `+1` Pocket Pal (`55.578908%`; `34.648452`
  kWh/d headroom); OCE terrestrial workshop `5.65` kWh/d (`3.6` fab + `2.05`
  maint); continuous 24h `bioprinting-workbench` adds `+0.783591` kWh during
  the 4h 15:00–19:00 storm outage. Targeted relief requires **`0`** extra
  Pocket Pal units in Florida.
- **`deep-space-ship` 14-repo Ledger 1/2/4 sensitivity delta** (frozen
  `deep-space-ship-ledgers-v2.json` unmodified, `physical_flight_ready=false`,
  `habitability_assessed=false`):
  - Orbital electrical reference: **`318.036569 -> 311.047819` kWh/d** (`-6.98875` kWh/d)
  - Primary heat load: **`15.651524 -> 15.360326` kW** (`-0.291198` kW)
  - Water throughput: **`186.4817 -> 185.9625` L/d** (`-0.5192` L/d; Ledger 4
    microgravity ECLSS overhead `3.009499 -> 3.006903` kW; augmented heat load
    `18.661022 -> 18.367228` kW; 75% H₂O tanked reserve `257.397911 ->
    258.116556` d, transit still O₂-limited at `238.095238` d at 50% O₂ recovery)
  - CODATA Stefan–Boltzmann radiator margins (`eps=0.85`, `T_r=290 K`, `50 m²`):
    - `50 K` (`17.029767` kW): primary margin `+1.378244 -> +1.669442` kW
      (`A_req 45.953428 -> 45.09846 m²`); `+L4` margin `-1.631255 -> -1.337461` kW
      (`A_req 54.789422 -> 53.926833 m²`)
    - `200 K` (`13.188975` kW): primary `-2.462549 -> -2.171351` kW; `+L4` `-5.472048 -> -5.178254` kW
    - `240 K` (`9.049329` kW): primary `-6.602194 -> -6.310997` kW; `+L4` `-9.611693 -> -9.317899` kW

### 5. 12-Hallmark Evidence-Depth & `owner_review_status` Audit

- **Coverage:** `12/12` covered and **`12/12` research-covered** across 38
  unique longevity links (`33` `pending`, `0` `reviewed_with_claim_limits`, `5`
  `not_applicable_synthetic_or_curriculum`).
- **Invariants verified:** **`0/12` `E4_human_or_lifespan` claims**, **`0/12`
  `E0`-only hallmarks** (11/12 reach `E3_in_vivo_model`; `epigenetic_alterations`
  reaches `E1_in_vitro_or_correlative` across 3 repos), **`0/12` single-repo
  hallmarks** (every hallmark has `>= 2` non-educational repos).
- **Thin-evidence count (exact `settlement-004` predicate):** drops from `7/12`
  in `settlement-004` to **`5/12`** (`telomere_attrition`,
  `epigenetic_alterations`, `loss_of_proteostasis`, `disabled_macroautophagy`,
  `dysbiosis`), with `deregulated_nutrient_sensing` and `chronic_inflammation`
  graduating to `thin_evidence_flag=false`.

---

## CLI Verification Commands

```sh
# Verify byte-frozen settlement-005 scenario + habitat contribution
python3 -B settlement_005_contract.py check

# Run Phase 3 14-repo hub allocation, 4-scenario CAP-INC replay, overlay & emit all 9 artifacts
python3 -B settlement_005_allocator.py allocate \
  --scenario examples/settlement-005/scenario.json \
  --contributions examples/settlement-005/contributions \
  --base-balance examples/settlement-002/balance/multisite-balance.json \
  --deep-space-ledgers examples/settlement-004/deep-space-ship-ledgers-v2.json \
  --out-dir examples/settlement-005/allocation

# Verify byte-exact outputs for all 9 artifacts
python3 -B settlement_005_allocator.py check

# Run full repository test suite
python3 -B -m unittest discover -s . -p 'test_*.py' -v
```
