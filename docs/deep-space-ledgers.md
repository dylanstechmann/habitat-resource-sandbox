# Deep-Space Physical Ledgers (Partial, Deferred)

> **AI-assisted personal hobby and learning prototype.** All radiator
> dimensions, coating assumptions, consumable tank stocks, and closure
> sensitivities in `examples/deep-space-ship-ledgers.json` are synthetic and
> illustrative. Three of the five required spacecraft physical ledgers remain
> unimplemented, so `ship-deep-space` / `deep-space-ship` stays explicitly
> **DEFERRED** (`simulation_ready: false`, `habitability_assessed: false`,
> `sustainability: "not_assessed"`). Nothing here is a spacecraft design,
> mission study, thermal-vacuum qualification, ECLSS sizing, or habitability
> assessment.

## Scope & Boundary Linkage

`deep_space_ledgers.py` (pure Python standard library, deterministic `Decimal`
arithmetic, canonical sorted-key JSON) implements **2 of the 5** required
physical ledgers listed in
[`examples/spaceship-concept-boundary.json`](../examples/spaceship-concept-boundary.json)
(`boundary_sha256 = 5ffe222f2f3343e3e4473f19df1f0007c89e319fa5b9a50ce6b675526c5e7cbb`)
without modifying that boundary fixture or any planetary/settlement fixtures.

- **Artifact:** [`examples/deep-space-ship-ledgers.json`](../examples/deep-space-ship-ledgers.json)
- **Schema:** `deep-space-ship-ledgers/1`
- **Size:** `18015` bytes
- **SHA-256:** `9135e5029572eea39c0cb2b5b277f8c2e96e4a3411ccfa0e0e36e0391ff54ce8`
- **Ledgers present:** `2 / 5`
  - Implemented: `deep_space_radiator_sink`, `zero_local_isru_collection`
  - Still missing:
    1. `tanked_propellant_and_consumable_resupply_mass`
    2. `microgravity_fluid_and_ventilation_separation`
    3. `radiation_shielding_and_dose_budget`
- **Comparison boundary:** `may_enter_site_comparison = false`,
  `may_enter_shared_bus_dispatch = false`,
  `may_export_support_interface = false`.

## Ledger 1: `deep_space_radiator_sink`

Replaces the lumped fixed-capacity rejection model in `thermal.py` with
steady-state Stefan–Boltzmann radiative heat rejection to space and zero
planetary regolith/rock conduction (`planetary_conduction_w = 0`):

$$
Q = \varepsilon \sigma A \left(T_r^4 - T_{\text{sink}}^4\right), \qquad
A_{\text{req}} = \frac{Q_{\text{load}}}{\varepsilon \sigma \left(T_r^4 - T_{\text{sink}}^4\right)}
$$

- **Stefan–Boltzmann constant:** CODATA 2018/2022 exact SI definition
  `σ = 5.670374419e-8 W/(m²·K⁴)`.
- **Declared radiator parameters (`declared_assumption`):**
  - Emissivity `ε = 0.85`
  - Radiator effective temperature `T_r = 290 K` (`16.85 °C`, rejecting from a
    ~21 °C cabin loop)
  - Nominal effective single-sided radiating area `A = 50 m²` (for an
    unobstructed double-sided panel, physical panel footprint is `A / 2`)
  - Primary deep-space cruise effective sink temperature `T_sink = 50 K`
- **Derived reference heat load (`Q_load`):**
  - `settlement-002` `orbital-station` total multi-zone electrical demand
    (`318.036569 kWh/day / 24 h = 13.251524 kW`) from
    `examples/settlement-002/balance/multisite-balance.json`
  - Plus 24-resident crew metabolic heat (`24 × 0.1 kW = 2.4 kW`) from
    `examples/thermal-profiles.json`
  - Primary heat load `Q_load = 15.651524 kW` (`15651.523708 W`); the
    habitat-base-only + 24-crew load (`4.0 + 2.4 = 6.4 kW`, anchored to
    `examples/iss-like-station-resource-exploration.json`) is reported alongside.

### Effective Sink Temperature Sensitivity (`ε = 0.85`, `T_r = 290 K`, `A = 50 m²`)

| Case | `T_sink` (K) | Net flux (W/m²) | Nominal `Q` (kW) | `A_req` for 15.65 kW (m²) | `A_req` for 6.40 kW (m²) | Margin vs 15.65 kW (kW) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `cmb_ideal_deep_space` | `2.7` | `340.896585` | `17.044829` | `45.912820` | `18.774022` | `+1.393306` |
| `deep_space_cruise_nominal` (primary) | `50.0` | `340.595349` | `17.029767` | `45.953428` | `18.790627` | `+1.378244` |
| `sunlit_near_planet_conservative` | `200.0` | `263.779496` | `13.188975` | `59.335634` | `24.262690` | `-2.462549` |
| `warm_planetary_high_beta_stress` | `240.0` | `180.986585` | `9.049329` | `86.478916` | `35.361737` | `-6.602194` |

While unobstructed deep space has a ~2.7 K cosmic microwave background,
finite structural view factors (`F < 1`) and absorbed solar/planetary albedo
flux raise the effective sink temperature `T_sink`. Because net flux scales as
`T_r⁴ − T_sink⁴`, a `50 m²` radiator that satisfies `15.65 kW` in `50 K`
deep-space cruise (`A_req = 45.95 m²`) falls short by `2.46 kW` at `T_sink = 200 K`
(`A_req = 59.34 m²`).

## Ledger 2: `zero_local_isru_collection`

Enforces the transit boundary invariant that all in-situ resource collection is
identically zero:

- `local_water_l_per_hour = 0` (vs `0.5` L/h on Earth/Mars and `0.25` L/h on
  the Moon in `examples/subsurface-profiles.json`)
- `local_o2_kg_per_hour = 0`
- `local_regolith_kg_per_hour = 0`

### Reference 24-Resident Demands & Declared Tank Reserves

- **Population:** `24` residents (`examples/settlement-002/balance/multisite-balance.json`)
- **Water demand:**
  - `settlement-002` `orbital-station` multi-zone total: `186.4817 L/day`
    (`7.770071 L/(resident·day)` = `144.0` habitat + `41.9625` compact orbital
    hydroponics + `0.5192` bio-lab)
  - Habitat-only subset (`examples/iss-like-station-resource-exploration.json`):
    `144.0 L/day` (`6.0 L/(resident·day)`)
  - `earth-subsurface` reference retained for context: `216.8884 L/day`
    (`9.037017 L/(resident·day)`)
- **Oxygen demand:**
  - `0.035 kg/(person·h) × 24 h = 0.84 kg/(resident·day)` from
    `examples/atmosphere-profiles.json` (reconciling with `1.68 kg/day` for the
    2-crew single-module `earth-subsurface` fixture)
  - Scaled to 24 residents: `20.16 kg/day`
- **Declared tank reserves (`declared_assumption`, consumable mass only):**
  - Tanked water: `12000 L` (`12000 kg` at `1.0 kg/L`)
  - Tanked O₂: `2400 kg`

### Reserve-Day Sensitivity (Zero Local ISRU)

| Consumable & Recovery Case | Recovery | Net daily drawdown | Reserve days (total) | Habitat-only reserve days |
| --- | ---: | ---: | ---: | ---: |
| Water — `zero_recovery_conservative` | `0%` | `186.4817 L/day` | `64.349478` | `83.333333` |
| Water — `orbital_fixture_40pct_recovery` | `40%` | `111.889020 L/day` | `107.249130` | `138.888889` |
| Water — `subsurface_fixture_75pct_recovery` | `75%` | `46.620425 L/day` | `257.397911` | `333.333333` |
| Water — `high_closure_90pct_sensitivity` | `90%` | `18.648170 L/day` | `643.494777` | `833.333333` |
| O₂ — `zero_recovery_open_loop` | `0%` | `20.160000 kg/day` | `119.047619` | — |
| O₂ — `partial_sabatier_50pct` | `50%` | `10.080000 kg/day` | `238.095238` | — |
| O₂ — `high_closure_85pct_sensitivity` | `85%` | `3.024000 kg/day` | `793.650794` | — |

With zero recovery on both loops, water limits transit endurance to
**`64.349478` days** (vs `119.047619` days for O₂). Introducing `75%` water
recovery extends water to `257.397911` days and shifts the limiting consumable
to oxygen (`119.047619` days open-loop, or `238.095238` days with `50%`
illustrative Sabatier/electrolysis O₂ recovery).

## CLI Usage

```sh
# Emit canonical deep-space-ship-ledgers/1 JSON
python3 -B deep_space_ledgers.py emit --out examples/deep-space-ship-ledgers.json

# Verify byte-exact reproducibility, physics invariants, and optional SHA-256 pin
python3 -B deep_space_ledgers.py check
python3 -B deep_space_ledgers.py check \
  --expect-sha256 9135e5029572eea39c0cb2b5b277f8c2e96e4a3411ccfa0e0e36e0391ff54ce8

# Validate any deep-space-ship-ledgers/1 file against the boundary fixture
python3 -B deep_space_ledgers.py validate examples/deep-space-ship-ledgers.json
```
