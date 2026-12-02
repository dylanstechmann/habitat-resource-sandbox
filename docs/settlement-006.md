# Settlement-006: Least-Displacement Allocator v4, 6-Habitat Bus & Deep-Space Closure Studies, 14-Repo Allocation & Godot Overlay Sidecar

> **AI-assisted personal hobby and learning prototype (agent-run analysis; owner
> review pending).** All weekly task hours, performer capacities, humanoid skill
> gaps, 4-scenario counterfactual `CAP-INC` replays, least-displacement vs
> legacy `standard` comparisons, 6-habitat electrical bus closure sizing,
> deep-space radiator and O₂ closure trades, Godot overlay summaries, and
> longevity `evidence_depth` / `owner_review_status` annotations in
> `settlement-006` are synthetic and illustrative.
> `BG-001..015` remain **UNRESOLVED**, `sustainability` remains
> **`not_assessed`**, `physical_flight_ready` remains **`false`**,
> `habitability_assessed` remains **`false`**, `non_habitable` remains
> **`true`**, `sterile_fluid_path` remains **`false`**, and all hardware
> remains **R0 / simulation-only** (`physical_operation_authorized=false`).
> Nothing here claims flight, spacecraft design, radiation-transport, clinical,
> wet-lab protocol, therapeutic, habitation, life-support, agronomic,
> electrical, nuclear, fabrication, or construction readiness.

---

## Part 1 — Phase-1 Contract & Closure Trade Studies (Frozen Upstream Inputs)

`settlement_006_contract.py` (`96,957` bytes, SHA-256
`334ecabac318a5b1de02e80c9c0de48862f680bea3ca8269428d02e5cadc6aca`) is the
pure-stdlib, vendorable contract module byte-frozen across all **14 active**
contributing repositories (with 6 pruned `settlement-004` repositories pinned
read-only in `scenario.retired_repos`, fail-closed `validate_allocation()`, and
anti-rubber-stamp `owner-s3-adjudication-worksheet/1` validation).

### Frozen Phase-1 Hub Scenario & Closure Study Artifacts

| File | Schema | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [`examples/settlement-006/scenario.json`](../examples/settlement-006/scenario.json) | `settlement-operations-scenario/4` | `16069` | `ede4fbba0218b1fc2a05c4cf329e0730f952c81094161a45395d13ed16e92ff8` |
| [`examples/settlement-006/contributions/habitat-resource-sandbox.json`](../examples/settlement-006/contributions/habitat-resource-sandbox.json) | `operations-contribution/4` | `18810` | `2d91f99ccf849bff33dcba8351d80ba6c111737079e3ae41f70778f05ef843d7` |
| [`examples/settlement-006/deep-space-radiator-o2-closure.json`](../examples/settlement-006/deep-space-radiator-o2-closure.json) | `deep-space-radiator-o2-closure/1` | `110129` | `b1bf34a7712a2a0507f8b34c53a48408ff60173cffa70f97eca0225ade607fa6` |
| [`examples/settlement-006/habitat-bus-closure-study.json`](../examples/settlement-006/habitat-bus-closure-study.json) | `habitat-bus-closure-study/1` | `35029` | `56b808f8bb82fdecefa9cb1d95e271379a0da8b214777a9e7b1ae2253742a9a6` |
| [`examples/settlement-006/habitat-bus-closure-womb-input.json`](../examples/settlement-006/habitat-bus-closure-womb-input.json) | `synthetic-habitat-support-interface-input/1` | `21522` | `65369136972a829e452bd9c7ebedd6944e25ca7f573c1a20d3eff4e41eb4cd55` |

### Phase-1 Closure Study Highlights

1. **6-Habitat Shared Electrical Bus Closure (`shared_bus_closure_study.py`):**
   - Across the three `1.0x` subsurface habitats (`earth-subsurface`,
     `moon-subsurface`, `mars-subsurface`), `360 kWh/d` CEA dehumidification
     represents `36.87004–37.965957%` of adjusted 14-repo demand
     (`28.934458–37.965957%` across all 6 scaled enclosed habitats at
     `0.25x–1.0x`), while CEA LEDs (`183.6 kWh/d` at `1.0x`) represent
     `18.803721–19.362638%` at `1.0x` (`14.756573–19.362638%` across all 6
     scaled enclosed habitats).
   - Upgrading LEDs alone from `2.4` to `3.5–4.0 µmol/J` closes only
     `6.03–8.87%` of the uncoupled electrical deficit (`7.52–8.77%` of the
     `+8%` thermally coupled deficit at `4.0 µmol/J`), proving site-matched
     generation closure is mandatory.
   - Including `+8%` thermal-rejection electrical coupling (`0.08 kWh/kWh`):
     - `earth-subsurface`: `910.514715 kWh/d` coupled deficit (`37.938113 kWe`
       inc; `34.633313 kWe` post-4.0 LED; `7,323 kg` 24h Li-ion)
     - `moon-subsurface`: `904.261973 kWh/d` (`37.677582 kWe` inc;
       `34.372782 kWe` post-4.0 LED; `104,916 kg` 354h Li-ion — `~36–38 kWe`
       surface fission strongly dominates PV + battery)
     - `mars-subsurface`: `904.075323 kWh/d` (`37.669805 kWe` inc;
       `34.365005 kWe` post-4.0 LED; `56,893 kg` 192h Li-ion — `~36–38 kWe`
       fission strongly dominates PV + battery)
     - `earth-underwater`: `527.101359 kWh/d` (`21.962557 kWe` inc; subsea
       umbilical + 48h backup)
     - `orbital-station`: `231.931645 kWh/d` (`9.663819 kWe` inc; LEO solar +
       eclipse battery)
     - `sky-island`: `256.725553 kWh/d` (`10.696898 kWe` inc; wind/PV hybrid +
       24h storage)
2. **Deep-Space Radiator & O₂ Closure Trade (`deep_space_closure_study.py`):**
   - **Passive 290 K radiator dominates vapor-compression heat pumps across all
     three sink temperatures (50 / 200 / 240 K):** expanding passive 290 K
     radiators to cover the `18.367228 kW` augmented `+L4` load (`53.93 / 69.63 /
     101.48 m²`) needs `0 kW` compressor power and adds `19.63–617.81 kg`
     (`0.014–0.442%` of `m_dry = 139,860 kg` across `5–12 kg/m²`), whereas
     lifting to `300 / 315 / 330 K` at `eta_Carnot = 0.45` adds `0.81 / 2.89 /
     4.97 kW` continuous compressor load and carries a net dry-mass penalty in
     every case (`passive_290k_dominates_all_cases=true`).
   - **O₂ stoichiometry & water-matched breakeven:** standard ISS-style OGA
     (`2 H₂O -> 2 H₂ + O₂`) + Sabatier (`CO₂ + 4 H₂ -> CH₄ + 2 H₂O`) with
     makeup water electrolysis (`2 H₂O + CO₂ -> 2 O₂ + CH₄`) recovers
     **`50%`** of crew metabolic O₂ (`min(50%, RQ) = 50% = 10.08 kg/d`,
     utilizing `60.171495%` of exhaled CO₂; with tanked O₂ and zero H₂/H₂O
     makeup, OGA returns only `2 mol H₂` per `4 mol H₂` needed by Sabatier so
     steady-state closure collapses to `0%`). Pure chemical CO₂ recovery up to
     its stoichiometric ceiling of **`83.095825%`** (`16.752118 kg/d` O₂ from
     `23.04 kg/d` CO₂) requires methane pyrolysis, Bosch, or carbon-formation
     H₂ recovery beyond `50%`, and `85%` physically requires `>= 0.383882 kg/d`
     non-CO₂ O₂. Water-matched breakeven occurs at **`53.878348%` O₂**
     (`258.116556 d` co-limited endurance, `+20.021318 d` over `50%` O₂). The
     tank-only alternative at `50%` O₂ adds `252.268603 kg` dry mass
     (`520.935343 kg` wet mass at `450 s / 3.2 km/s`).

---

## Part 2 — Phase-3 Least-Displacement Allocator v4 (`settlement_006_allocator.py`)

[`settlement_006_allocator.py`](../settlement_006_allocator.py) validates all
**14** active `operations-contribution/4` files under
`examples/settlement-006/contributions/` alongside frozen read-only
`settlement-002` balance, frozen `deep-space-ship-ledgers-v2.json`, and both
frozen Phase-1 closure studies, validates `allocation.json` fail-closed via
`settlement_006_contract.validate_allocation()`, and emits **10** deterministic
UTF-8 LF artifacts under `examples/settlement-006/allocation/`:

| File | Description | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [`allocation.json`](../examples/settlement-006/allocation/allocation.json) | `settlement-operations-allocation/4` master report | `1592555` | `c0ba3a89a0501267e5c3a54ebf138d2a6adfd78c59292f9a857c6e4ace77c7c9` |
| [`task-assignments.csv`](../examples/settlement-006/allocation/task-assignments.csv) | 283 baseline `(site_id, task_id)` rows | `76071` | `3d7a84c5bf3f34e7f85f8b9bcfa8073255366a6bdcdb1528b795efbdc8535936` |
| [`site-summary.csv`](../examples/settlement-006/allocation/site-summary.csv) | 9 sites + dual `s002` crosscheck | `2203` | `1b05b34a101a60f4ce982014cd9f19d3675774213e8256dca9b7b25a39923a34` |
| [`humanoid-skill-gaps.csv`](../examples/settlement-006/allocation/humanoid-skill-gaps.csv) | 4 active ranked `<= S2` skill gaps | `1972` | `9b7fb1d1f3ff490c8da1d4c50ba555e72c2c9fb7c65058e142b2d1213d8d1019` |
| [`longevity-coverage.csv`](../examples/settlement-006/allocation/longevity-coverage.csv) | 12 hallmarks + `evidence_depth` + review status | `13079` | `7df1952b27ee1e6623a5ac17c5002b920808d7d28c0dd65e2ad851b358a15e9a` |
| [`counterfactual-cap-inc.csv`](../examples/settlement-006/allocation/counterfactual-cap-inc.csv) | 4 scenarios × (9 sites + total) + legacy delta | `11704` | `bc39b6f51908caf6dbcbe7c8473b204e8fa582f126d1e1a22d8274f9923d794f` |
| [`counterfactual-task-assignments.csv`](../examples/settlement-006/allocation/counterfactual-task-assignments.csv) | 1,132 per-task `(scenario, site, task)` rows | `357776` | `785d21db1e35f1c907917fc5304212c91fd5c5d36f149415870b38f57a2bd8fa` |
| [`energy-thermal-overlay.csv`](../examples/settlement-006/allocation/energy-thermal-overlay.csv) | 9 sites + `PORTFOLIO_TOTAL` + closure columns | `5981` | `91258a6c29a733860122159c8f7932dad87f58c2677cd7331429af1a7cfe512c` |
| [`closure-trade-summary.csv`](../examples/settlement-006/allocation/closure-trade-summary.csv) | 20-row unified bus + deep-space trade summary | `8409` | `35b575569169488e8d92e5d7fadd0c59c5988b72dbea6f9f9d8eb27b41210338` |
| [`allocation-report.md`](../examples/settlement-006/allocation/allocation-report.md) | Markdown summary report | `18777` | `4444ad6db8f21fb89f8c77d553da0765031553cd706ac5a986102019b3f96d07` |

### Key Phase-3 Allocator v4 & Longevity Findings

- **Portfolio totals (`baseline_r0`):** `14` active contributions, `6` retired
  repos read-only, `83` live dependencies (`0` dangling), `9` sites, **`77`**
  task definitions expanded to **`283`** `(task, site)` units (`+13` new
  Phase-2 `S0_software_only` `data_review_evidence` audit units from
  `artificial-womb-models` and `iris-color-without-contacts`, adding `+4.75 h/wk`
  `software_agent`), `31` capabilities, **`0`** unallocated hours.
- **Demand split:** **`722.902354` h/wk** total (`352.402354` automated,
  `370.5` crew [`219.5` `<= S2` + `151` irreducible `S3` floor], automation
  fraction `0.487483`).
- **Least-displacement (`prefer_non_humanoid_stationary_first`) vs legacy
  `standard`:**
  - Eliminates **`100%`** of `fabrication_bay -> humanoid` displacement across
    all 4 counterfactual scenarios (`0` h/wk displaced across all 6 scenario
    pairs).
  - Keeps `fabrication_bay` invariant at **`80.652354` h/wk** across all 4
    scenarios and keeps `humanoid` invariant at **`295.5` h/wk** across both
    targeted 3-site relief and full 8-site relief.
  - Saves **`65 / 0 / 6 / 102` kWh/wk** of Pocket Pal charging across
    `baseline_r0 / same_fleet / targeted_relief / full_relief` with **`0` crew
    hours lost** at every site.
  - Targeted 3-site relief (`moon-subsurface`, `mars-subsurface`,
    `orbital-station`, `+105 h/wk`) still clears 100% of `<= S2` overflow
    (`0` remaining, exact `151` h/wk `S3` floor), saving `189 h/wk`
    (`378 kWh/wk`, `64.2857%`) in added capacity envelope vs full relief.
- **12-Hallmark longevity evidence-depth & `owner_review_status` audit:**
  - **`39`** unique `longevity_links`: **`34`** `pending` empirical links
    (`11` `geroscience-compound-atlas`, `13` `regen-workbench`, `6`
    `bioprinting-workbench`, `2` `base-editing-evidence`, `2` `anagen`),
    **`0`** `reviewed_with_claim_limits`, **`5`**
    `not_applicable_synthetic_or_curriculum` (`2` `bioprinting-workbench`, `2`
    `artificial-womb-models`, `1` `uniStemCourseSimulators`).
  - **`12/12`** covered & research-covered, **`0/12`** `E0`-only, **`0/12`**
    single-repo, **`7/12`** non-thin, **`5/12`** honestly thin
    (`telomere_attrition`, `loss_of_proteostasis`, `epigenetic_alterations`,
    `disabled_macroautophagy`, `dysbiosis`), **`0/12`** `E4_human_or_lifespan`.

---

## Part 3 — Zero-Breakage Godot 3D Overlay Sidecar (`godot_overlay_export.py`)

[`godot_overlay_export.py`](../godot_overlay_export.py) exports the optional
read-only sidecar
[`godot/data/settlement-006-overlay.json`](../godot/data/settlement-006-overlay.json)
(`45,870` bytes, SHA-256
`b395d3c1f0c19b53c4eedd22d9580ef87002f664a776acb3998073707f7e225d`) while leaving
`godot_export.py` and `godot/data/walkthrough-scene.json` (`728166fe…`)
100% byte-untouched.

- `godot/scripts/data_loader.gd` optionally loads
  `res://data/settlement-006-overlay.json` via `load_optional_overlay()`,
  gracefully returning `false` with zero errors if the sidecar is absent.
- `godot/scripts/walkthrough_hud.gd` adds a non-intrusive `"Trade Study [O]"`
  toolbar button and modal panel (hotkey `O`, close with `O` or `Esc`, guarded
  Web bridge `overlayAvailable` / `overlayOpen` / `toggleOverlay()`) displaying
  per-site 6-habitat electrical bus closure, deep-space radiator & O₂ closure
  trade points, least-displacement Allocator v4 savings, longevity coverage
  counts, and standing non-habitable / non-flight / `BG-001..015 UNRESOLVED`
  boundaries.

---

## CLI Verification Commands

```sh
python3 -B -m unittest discover -s . -p "test_*.py" -v
python3 -B settlement_006_contract.py check
python3 -B settlement_006_allocator.py check
python3 -B deep_space_closure_study.py check
python3 -B shared_bus_closure_study.py check
python3 -B godot_export.py --check
python3 -B godot_overlay_export.py --check
python3 -B settlement_005_contract.py check
python3 -B settlement_005_allocator.py check
```
