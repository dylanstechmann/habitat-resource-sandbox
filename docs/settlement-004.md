# Settlement-004: 5/5 Deep-Space Physical Ledgers & 20-Repo Operations Contract

> **AI-assisted personal hobby and learning prototype.** All physical ledger
> parameters, rocket-equation sensitivities, ventilation/phase-separation loads,
> radiation shielding masses, dose-budget rates, weekly task hours, performer
> capacities, and longevity links in `settlement-004` are synthetic and
> illustrative. Completing all 5 conceptual deep-space ledgers unlocks
> `deep-space-ship` for **comparative operations bookkeeping only**
> (`comparative_transit_ledger`): `BG-001..015` remain **UNRESOLVED**,
> `sustainability` remains **`not_assessed`**, `physical_flight_ready` remains
> **`false`**, and `habitability_assessed` remains **`false`**. Nothing here
> claims flight, spacecraft design, radiation-transport, clinical, wet-lab
> protocol, therapeutic, habitation, life-support, agronomic, fabrication, or
> construction readiness.

---

## Part 1 — Complete 5/5 Deep-Space Physical Ledgers (`deep_space_ledgers_v2.py`)

`deep_space_ledgers_v2.py` (pure Python standard library, deterministic
`Decimal` arithmetic) implements all **5/5** required spacecraft physical
ledgers declared in
[`examples/spaceship-concept-boundary.json`](../examples/spaceship-concept-boundary.json)
(`boundary_sha256 = 5ffe222f2f3343e3e4473f19df1f0007c89e319fa5b9a50ce6b675526c5e7cbb`),
extending and cross-checking the v1 2/5 artifact
[`examples/deep-space-ship-ledgers.json`](../examples/deep-space-ship-ledgers.json)
(`v1_ledgers_sha256 = 9135e5029572eea39c0cb2b5b277f8c2e96e4a3411ccfa0e0e36e0391ff54ce8`)
without modifying any prior-wave file.

### Pinned Artifacts

| File | Schema / Format | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [`examples/settlement-004/deep-space-ship-ledgers-v2.json`](../examples/settlement-004/deep-space-ship-ledgers-v2.json) | `deep-space-ship-ledgers/2` | `49884` | `a454387f3a9640b0a123eab80d4943db8b4a233a339245838b4953b2645945d9` |
| [`examples/settlement-004/deep-space-ship-ledgers-v2.csv`](../examples/settlement-004/deep-space-ship-ledgers-v2.csv) | UTF-8 LF summary CSV | `12886` | `d74f01ba36f5a07f094bfa60ea0c5212a9f37fa6e86b2c90c53f2304d7dad22a` |

- **Top-level status flags:** `ledgers_present = 5`, `ledgers_total_required = 5`,
  `still_missing = []`, `boundary_ledgers_complete = true`,
  `comparative_ledger_ready = true`, `physical_flight_ready = false`,
  `habitability_assessed = false`, `sustainability = "not_assessed"`.
- **Comparison boundary:** `may_enter_comparative_operations_scenario = true`;
  `may_enter_site_comparison = false`, `may_enter_shared_bus_dispatch = false`,
  `may_export_support_interface = false`.

### Ledgers 1 & 2 (Exact v1 Parity)

1. **`deep_space_radiator_sink`** — exact CODATA Stefan–Boltzmann
   $Q = \varepsilon \sigma A (T_r^4 - T_{\text{sink}}^4)$ with
   $\sigma = 5.670374419 \times 10^{-8}\ \text{W}/(\text{m}^2\cdot\text{K}^4)$,
   $\varepsilon = 0.85$, $T_r = 290\ \text{K}$, nominal $A = 50\ \text{m}^2$,
   zero planetary conduction (`planetary_conduction_w = 0`). Matches v1
   required areas (`45.91282`, `45.953428`, `59.335634`, `86.478916 m²` across
   `2.7 / 50 / 200 / 240 K` for `15.651524 kW`) and reports augmented area if
   Ledger 4's `3.009499 kW` microgravity ECLSS overhead is added on top
   (`54.789422 m²` at `50 K`, `70.74478 m²` at `200 K`).
2. **`zero_local_isru_collection`** — exact integer-zero invariants
   (`local_water_l_per_hour = 0`, `local_o2_kg_per_hour = 0`,
   `local_regolith_kg_per_hour = 0`), 24-resident water (`186.4817 L/day` total,
   `144.0 L/day` habitat-only) and O₂ (`20.16 kg/day`) demands, and tanked
   reserves (`12000 kg` water, `2400 kg` O₂) yielding `64.349478` days open-loop
   (water-limited) and `238.095238` days at `75%` H₂O / `50%` O₂ partial closure
   (O₂-limited).

### Ledger 3: `tanked_propellant_and_consumable_resupply_mass`

Applies the exact Tsiolkovsky rocket equation with BIPM/ISO 80000-3 standard
gravity $g_0 = 9.80665\ \text{m/s}^2$:

$$
\frac{m_{\text{wet}}}{m_{\text{dry}}} = \exp\!\left(\frac{\Delta v}{I_{\text{sp}}\,g_0}\right), \qquad m_{\text{prop}} = m_{\text{wet}} - m_{\text{dry}}
$$

- **Itemized dry + initial 180-day consumable manifest (`m_dry = 139,860 kg`):**
  - Dry hardware subtotal (`120,600 kg`): pressure hull/structure (`60,000 kg`),
    ECLSS/power/thermal/avionics (`25,000 kg`), 24-resident outfitting
    (`12,000 kg`), storm-shelter allowance (`20,000 kg`), fluid tankage &
    plumbing (`3,600 kg`, 25% of water+O₂ stock).
  - Initial consumables & spares subtotal (`19,260 kg`): tanked water
    (`12,000 kg`, linked to Ledger 2), tanked O₂ (`2,400 kg`, linked to
    Ledger 2), dry food (`2,700 kg` at `0.625 kg/(resident·day) × 24 × 180 d`),
    and maintenance spares/filters (`2,160 kg` at `0.50 kg/(resident·day) × 24 × 180 d`).

| Propulsion Mode ($I_{\text{sp}}$) | $\Delta v = 1.0\ \text{km/s}$ Wet / Prop (kg) | $\Delta v = 3.2\ \text{km/s}$ Wet / Prop (kg) | $\Delta v = 4.5\ \text{km/s}$ Wet / Prop (kg) |
| --- | ---: | ---: | ---: |
| `storable_chemical_320s` (`320 s`) | `192,347.42` / `52,487.42` | `387,748.97` / `247,888.97` | `586,761.16` / `446,901.16` |
| `cryo_hydrolox_450s` (`450 s`) | `175,430.95` / `35,570.95` | `288,811.28` / `148,951.28` | `387,748.97` / `247,888.97` |
| `nuclear_thermal_ref_900s` (`900 s`) | `156,638.99` / `16,778.99` | `200,980.46` / `61,120.46` | `232,874.58` / `93,014.58` |

- **Discrete docking cargo resupply manifests** (including `15%` packaging /
  transfer-container tare):
  - Nominal partial closure (`75%` H₂O, `50%` O₂): **`8,662.99 kg`** per 90-day
    docking window and **`17,325.99 kg`** per 180-day window.
  - Conservative open-loop (`0%` recovery): **`24,181.92 kg`** per 90 days and
    **`48,363.83 kg`** per 180 days.

### Ledger 4: `microgravity_fluid_and_ventilation_separation`

Enforces `natural_convection_buoyancy_g = 0` inside the `1206.371579 m³`
cylindrical habitable volume ($r = 4\ \text{m}, L = 24\ \text{m}$) with 24
residents generating `23.04 kg/day` CO₂ (`examples/atmosphere-profiles.json`):

- **Forced cabin air circulation (`6–12 ACH`, $\Delta p = 350\ \text{Pa}$, $\eta = 0.55$):**
  - `6 ACH`: `5.026548 m³/(min·resident)`, `1.279485 kW` (`30.71 kWh/day`)
  - `8 ACH` (primary): `6.702064 m³/(min·resident)`, `1.705980 kW` (`40.94 kWh/day`)
  - `10 ACH`: `8.377580 m³/(min·resident)`, `2.132475 kW` (`51.18 kWh/day`)
  - `12 ACH`: `10.053096 m³/(min·resident)`, `2.558970 kW` (`61.42 kWh/day`)
- **Rotary / centrifugal two-phase separator:** matches 24-resident water load
  exactly (`186.4817 L/day` = `144.0` habitat + `41.9625` hydroponics + `0.5192`
  bio-lab; `1.5×` peak design = `279.72255 L/day`), `0.25 kW` continuous slurper
  base + `0.12 kWh/L` rotary distillation = **`1.182408 kW`** (`28.377804 kWh/day`),
  with a `0.12 m` / `1200 rpm` drum delivering `193.23 g` centripetal separation.
- **Porous-tube / capillary microgravity hydroponic root-zone delivery:**
  `41.9625 L/day` makeup (`20×` recirculation = `839.25 L/day`), matric suction
  bounded `0 < 0.5 < 1.5 < 3.0 < 15.0 kPa` (bubble-point margin), hydraulic
  pumping `1.11 W` + control/degasser `120 W` = **`0.121110 kW`** (`2.91 kWh/day`).
- **Combined nominal 8 ACH microgravity electrical overhead:** **`3.009499 kW`**
  (`72.227967 kWh/day`).

### Ledger 5: `radiation_shielding_and_dose_budget`

- **Explicit non-transport boundary:** `is_radiation_transport_simulation = false`.
  Thin-shell geometric mass accounting (`1 g/cm² = 10 kg/m²`) and illustrative
  effective-dose bookkeeping ONLY — **NOT** a Monte Carlo (Geant4/FLUKA/MCNP),
  HZETRN, or OLTARIS radiation transport simulation.
- **Cylindrical geometries (`24` residents):**
  - Full habitable cylinder ($r = 4\ \text{m}, L = 24\ \text{m}$): volume
    `1206.371579 m³` (`50.27 m³/resident`), total surface area `703.716754 m²`.
  - Inner SPE storm shelter ($r = 2\ \text{m}, L = 12\ \text{m}$): volume
    `150.796447 m³` (`6.28 m³/resident`), total surface area `175.929189 m²`.
- **Areal-density shielding mass (`mass_kg = areal_g_cm2 × 10 × area_m2`):**

| Areal Density | Full Hull Mass (kg) | Storm Shelter Mass (kg) | Water Thickness (cm) | HDPE Thickness (cm) | Al Thickness (cm) | Illustrative GCR + 1 SPE / yr (mSv) | Years to NASA 600 mSv Benchmark |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `20 g/cm²` (`200 kg/m²`) | `140,743.35` | `35,185.84` | `20.00` | `21.05` | `7.41` | `450 + 50 = 500` | `1.200` |
| `40 g/cm²` (`400 kg/m²`) | `281,486.70` | `70,371.68` | `40.00` | `42.11` | `14.81` | `380 + 20 = 400` | `1.500` |
| `60 g/cm²` (`600 kg/m²`) | `422,230.05` | `105,557.51` | `60.00` | `63.16` | `22.22` | `330 + 10 = 340` | `1.765` |

Reference benchmark cited: NASA-STD-3001 (2022) `600 mSv` universal career
effective-dose limit (with ICRP Publication 103/123 `20 mSv/yr` terrestrial
occupational context).

---

## Part 2 — 20-Repo `settlement-004` Hub Contract (`settlement_004_contract.py`)

`settlement_004_contract.py` is the single-file, pure-stdlib, vendorable
contract module (`944` lines, `47100` bytes, SHA-256
`79caca0e4e5c874382bf08ba822a8ce6b73cd934e2cd99ef1244705afa416a47`) kept
byte-identical across all 20 repositories; the Phase 3 hub allocation engine
lives in the separate pure-stdlib sibling module `settlement_004_allocator.py`.

### Canonical Hub Artifacts

| File | Schema | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [`examples/settlement-004/scenario.json`](../examples/settlement-004/scenario.json) | `settlement-operations-scenario/2` | `12094` | `a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b` |
| [`examples/settlement-004/contributions/habitat-resource-sandbox.json`](../examples/settlement-004/contributions/habitat-resource-sandbox.json) | `operations-contribution/2` | `17412` | `f7f2ca009ce5b40fb945f9140586f6932a82c01a203154b07a0c4e5e03a9e50b` |

### Key Extensions Over `settlement-003`

1. **Pinned `base_scenario`:** pins both `settlement-003/scenario.json`
   (`c5ec0463af9f6ed752ff8cb39713ca837bd8c80b98f7d0114fa46f3c4c8219c6`) and
   `settlement-003/allocation/allocation.json`
   (`03122bf6e83c49f1d98fe61b181196f859a70617f59e6a5668a1f9b4c1a41fac`).
2. **Site tier upgrade (`deep-space-ship`):** retains all 8 active
   `settlement-003` sites and upgrades `deep-space-ship` to
   `tier: "comparative_transit_ledger"` pointing at
   `examples/settlement-004/deep-space-ship-ledgers-v2.json` while keeping
   `boundary_ref: "examples/spaceship-concept-boundary.json"` required.
3. **20 Contributing Repositories (10 Zones):** adds 5 sibling longevity
   repositories into `medical-research` (sorted: `anagen`,
   `geroscience-compound-atlas`, `iris-color-without-contacts`,
   `regen-benchmark-kit`, `regen-workbench`, `senescence-module-score`,
   `senolytic-likeness-screen`).
4. **Structured `evidence_depth` on `longevity_links`:** adds
   `evidence_depth_grades` (ordered strongest → lightest:
   `E4_human_or_lifespan`, `E3_in_vivo_model`, `E2_target_engagement`,
   `E1_in_vitro_or_correlative`, `E0_hypothesis_or_slogan`,
   `in_silico_or_synthetic_only`, `curriculum_only`) as a required 7th key on
   every `operations-contribution/2` longevity link.
5. **Habitat Contribution (`habitat-resource-sandbox.json`):** retains all 8
   non-ship crew capacities and 5 life-support tasks from `settlement-003`,
   unlocks `deep-space-ship` comparative transit crew capacity (`144` h/wk, `R0`,
   `declared_assumption`), and adds 3 dedicated `deep-space-ship` life-support
   tasks (`13` h/wk total) referencing `deep-space-ship-ledgers-v2.json`.

---

## Part 3 — 20-Repo Hub Allocation Engine, Counterfactual `CAP-INC` & Evidence-Depth Matrix (`settlement_004_allocator.py`)

`settlement_004_allocator.py` (pure Python standard library, deterministic
`Decimal` arithmetic) imports contract helpers from `settlement_004_contract.py`
without altering it, validates all **20** `operations-contribution/2` files in
`examples/settlement-004/contributions/` plus the `settlement-002` baseline
ledger, allocates all **341** expanded `(task, site)` units across **9 sites**
(including unlocked `comparative_transit_ledger` `deep-space-ship`), computes
the 12-hallmark `evidence_depth` matrix, re-runs the exact allocator in memory
for 3 counterfactual `CAP-INC` scenarios, and emits **7** deterministic UTF-8
LF artifacts under `examples/settlement-004/allocation/`:

| File | Schema / Format | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [`examples/settlement-004/allocation/allocation.json`](../examples/settlement-004/allocation/allocation.json) | `settlement-operations-allocation/2` | `475173` | `2ac77b6595e4fc3edaa0bf9a10736ccd14cf9977479bf31e48377c2fe329f90f` |
| [`examples/settlement-004/allocation/allocation.md`](../examples/settlement-004/allocation/allocation.md) | Markdown summary report | `16356` | `e17fe4fc691127dc51a6b0f32a1f698d7c0e10d88adcd2eb72afb9befc87dd2d` |
| [`examples/settlement-004/allocation/task-assignments.csv`](../examples/settlement-004/allocation/task-assignments.csv) | 341 `(site_id, task_id)` rows | `88578` | `43599731aef179761a8af668b6924bee0e7ea557a8e42153152b929889f9e22e` |
| [`examples/settlement-004/allocation/site-summary.csv`](../examples/settlement-004/allocation/site-summary.csv) | 9 sites in canonical order | `1432` | `14bfa63719dc28f845a0505269a60aeffb91675e274f39c168cc789db6f5aac2` |
| [`examples/settlement-004/allocation/humanoid-gaps.csv`](../examples/settlement-004/allocation/humanoid-gaps.csv) | 6 ranked `<= S2` skill gaps | `3226` | `defe90eb3ca043705a3e7e70615d07c49797d7683213d4c200d59b37da5a3624` |
| [`examples/settlement-004/allocation/longevity-coverage.csv`](../examples/settlement-004/allocation/longevity-coverage.csv) | 12 hallmarks + `evidence_depth` | `13876` | `50fe6c5a7379c5803c39717cc62bdc82ba320baa7fa91c711a2320b43b892a86` |
| [`examples/settlement-004/allocation/counterfactual-cap-inc.csv`](../examples/settlement-004/allocation/counterfactual-cap-inc.csv) | 3 scenarios × (9 sites + total) | `6279` | `dda2488f7ee05d3e9878482934e469fc5c8245400f486cda65e166008ebf0776` |

### Key Synthetic Phase 3 Findings (Agent-Run; Owner Review Pending)

- **Baseline 9-site portfolio (`baseline_r0`):** `341` expanded units (`88` task
  definitions, `32` capabilities, `35` longevity links) totaling
  **`911.079854` h/wk** (`401.392354` automated, `509.6875` crew, `0`
  unallocated; overall automation fraction **`0.440568`**). Unlocked
  `deep-space-ship` (`comparative_transit_ledger`) receives `36` units
  (`68.02` h/wk demand: `36.52` automated, `31.5` crew, automation fraction
  `0.536901`, `7.5` h/wk humanoid, `no_baseline` in `settlement-002` crosscheck).
- **`settlement-002` baseline crosscheck:** `earth-subsurface` (`26.25` vs
  `24.581718` h/wk) and `orbital-station` (`15.5` vs `13.219472` h/wk) remain
  `exceeds_settlement_002_surplus`; the other 5 `settlement-002` sites stay
  `within_settlement_002_surplus`; `earth-surface-rural-florida` and
  `deep-space-ship` carry `no_baseline`.
- **Humanoid skill gaps (`<= S2_human_in_loop`):** unique ceiling
  **`345.1875` h/wk** vs non-disjoint ranked sum **`392.1875` h/wk** across 6
  skills (`instrument_operation` `156.1875`, `liquid_handling` `89`,
  `planting_harvesting` `61`, `data_review_evidence` `35`,
  `irrigation_maintenance` `30`, `sterile_technique` `21`).
- **Counterfactual `CAP-INC` simulation (`counterfactual_simulation_only=true`,
  `readiness=R0`, `physical_operation_authorized=false`,
  `sterile_fluid_path=false`, `BG-001..015 UNRESOLVED`):**
  - `baseline_r0`: `401.392354` h/wk automated (`0.440568`), `509.6875` crew,
    `117.5 / 300.38001` humanoid h/wk, unique longevity automation `0.408533`.
  - `post_cap_inc_same_fleet` (adds 5 hardware gap skills excl.
    `satellite-platform` + `CAP-INC-04` `S0` triage split for
    `organoid-phenotyping:mask-qc-provenance-audit-*`, unchanged hour pools):
    `635.272364` h/wk automated (`0.697274`, `+233.88001` crew h/wk freed),
    `283.88001 / 300.38001` humanoid h/wk — saturates all 6 crewed habitat
    sites to 100%, unique longevity automation `0.638338`.
  - `post_cap_inc_with_fleet_relief` (+1 Pocket Pal unit: `+42` h/wk on
    gravity/terrestrial sites, `+21` h/wk on `orbital-station` and
    `deep-space-ship`, `0` on `satellite-platform`): `736.267354` h/wk
    automated (`0.808126`, `+334.875` crew h/wk freed), `420.875 / 594.38001`
    humanoid h/wk, unique longevity automation `0.728044` (clears `<= S2`
    saturation on 5 of 6 sites; only `orbital-station` stays saturated with
    `10.3125` h/wk residual `<= S2` crew overflow above the `164.5` h/wk
    irreducible `S3_crew_judgement_only` floor).
- **12-Hallmark Longevity Coverage & Evidence-Depth Matrix:**
  - `12/12` covered and **`12/12` research-covered** (`uncovered_hallmarks: []`,
    `research_uncovered_hallmarks: []`), up from `11/12` / `7/12` in
    `settlement-003`.
  - **`0/12` `E4_human_or_lifespan` claims** (`e4_claimed_hallmarks: []` —
    honest zero-E4 restraint).
  - **`7/12` flagged `thin_evidence_flag=true`:** `telomere_attrition` (`E0`,
    1 link), `epigenetic_alterations` (`E1`, 2 links), `loss_of_proteostasis`
    (`E0`, 1 link), `disabled_macroautophagy` (`E3`, 1 link),
    `deregulated_nutrient_sensing` (`E3`, 2 links), `chronic_inflammation`
    (`E3`, 2 links), and `dysbiosis` (`E3`, 1 link).
  - Unique longevity-linked task hours: `453.4275` h/wk (`185.24` automated,
    `268.1875` crew, `149.6875` `<= S2` crew at baseline).

---

## CLI Verification Commands

```sh
# Emit and byte-verify 5/5 deep-space physical ledgers (JSON + CSV)
python3 -B deep_space_ledgers_v2.py emit
python3 -B deep_space_ledgers_v2.py check

# Emit and byte-verify settlement-004 scenario + habitat contribution
python3 -B settlement_004_contract.py emit-scenario --out examples/settlement-004/scenario.json
python3 -B settlement_004_contract.py emit-habitat \
  --out examples/settlement-004/contributions/habitat-resource-sandbox.json
python3 -B settlement_004_contract.py check

# Validate any operations-contribution/2 file against settlement-004
python3 -B settlement_004_contract.py validate-contribution \
  examples/settlement-004/contributions/habitat-resource-sandbox.json \
  --scenario examples/settlement-004/scenario.json \
  --repo-root .

# Run Phase 3 20-repo hub allocation, counterfactual CAP-INC simulation, and emit all 7 outputs
python3 -B settlement_004_allocator.py allocate \
  --scenario examples/settlement-004/scenario.json \
  --contributions examples/settlement-004/contributions \
  --base-balance examples/settlement-002/balance/multisite-balance.json \
  --out-dir examples/settlement-004/allocation

# Validate all 20 contributions, re-allocate into a temp dir, and verify byte-exact outputs
python3 -B settlement_004_allocator.py check
```
