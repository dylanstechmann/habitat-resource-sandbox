# Lower-priority spacecraft and underwater exploration

Earth underground, Moon subsurface and Mars subsurface remain the priority
integrated deployments for this AI-assisted hobby project. Underwater and
spacecraft concepts are lower-priority. They can be explored independently
with open-source software and published, editable inputs.

The underwater fixture explores the effects of a surface utility interruption.
The orbital example tracks an invented resource budget for a station-like or
satellite platform concept. Its four six-hour intervals alternate averaged
power-supply windows. They do not represent an orbital period. Bulk water
resupply is represented as one scheduled addition. The recovery fraction,
power demand and storage capacities are illustrative. The model omits
trajectory, pressure, crew physiology, and spacecraft engineering.

```sh
python3 -B habitat.py scenarios.json --scenario underwater --reserve
python3 -B habitat.py examples/orbital-resource-exploration.json --scenario orbital-resource-exploration --reserve
```

For the example's inputs, the expected shortfalls are 12 kWh and 87 L, with
the first shortfall at hour 6. Those values follow from the invented supply and
demand ledger and are useful for checking the replay.

## Orbital-family standalone ledgers

Three further fixtures extend the same standalone invented-ledger pattern:

- `examples/iss-like-station-resource-exploration.json` (`iss-like-station`):
  six four-hour intervals with invented external power windows, two
  interrupted intervals and two scheduled water resupply increments.
- `examples/satellite-platform-resource-exploration.json` (`satellite-platform`):
  six two-hour invented sun/eclipse windows with no resupply; the battery is
  drawn down across four eclipse intervals.
- `examples/sky-island-resource-exploration.json` (`sky-island`): six
  four-hour invented wind-generation windows with an interruption and
  condensation imports.

These are synthetic bookkeeping exercises only. They do not model orbital
mechanics, eclipse geometry, altitude, buoyancy, lift, station-keeping,
weather, pressure, radiation or crew physiology, and no real orbital,
atmospheric or platform parameters are claimed.

```sh
python3 -B habitat.py examples/iss-like-station-resource-exploration.json --scenario iss-like-station --reserve
python3 -B habitat.py examples/satellite-platform-resource-exploration.json --scenario satellite-platform --reserve
python3 -B habitat.py examples/sky-island-resource-exploration.json --scenario sky-island --reserve
```

`test_low_priority_scenarios.py` replays the four standalone scenarios through
the CLI, checks the expected unmet values and conservation, and pins the
SHA-256 of each stdout report (byte-exact replay discipline):

| scenario | stdout SHA-256 |
| --- | --- |
| `orbital-resource-exploration` | `20e37447947bf7d6127e3a7913441da2495270b69ab1ff82c5cb51e7d9766a29` |
| `iss-like-station` | `0194b08822576c1ef149651f377187ac87399b6ddc767cfdbfa4f3b5f4bdd3aa` |
| `satellite-platform` | `af95f27c63578e9703d8a2c7f024619ebfc4fcafef8a33e088f5401b948557fe` |
| `sky-island` | `b2a9a1d43b1119619e92243a1feaf34cad90d98b8f656facb815c437115ae16b` |

The invented unmet values for the new fixtures are 12 kWh and 3.6 L for
`iss-like-station` (first shortfall at hour 12), 4 kWh and 8.8 L for
`satellite-platform` (hour 8), and 4 kWh and 21 L for `sky-island` (hour 12).
They follow from each fixture's supply and demand arithmetic.

`examples/low-priority-variant-scope.json`
(`synthetic-habitat-low-priority-scope/1`) lists all four variants with
`simulation_ready: true` for their standalone replay only
(`simulation_scope: standalone_ledger_replay_only`) and
`may_enter_site_comparison`, `may_enter_shared_bus_dispatch` and
`may_export_support_interface` all false. It references
`examples/spaceship-concept-boundary.json` for the deferred `ship-deep-space`
variant.

For a handoff, give the next reader the Git revision, scenario JSON, command,
units and resulting JSON. Describe the change to one assumption, such as
storage capacity or supply timing, and compare unmet electricity and water,
first shortfall, and ending stocks. Verify each stock balance and preserve
unknowns separately from zero supply or demand. See
[the interval equations](model.md) and [the underwater scenario inputs](../scenarios.json).

## Integrated deep-space concept

The archived [deep-space boundary fixture](../examples/spaceship-concept-boundary.json)
records `ship-deep-space` as deferred in the existing cross-project comparison.
That record describes the evidence available for the integrated matrix. The
standalone ledger exercises use their own inputs and scope.

## Sky-island and airborne concept scenarios

Sky-island or airborne habitat settings are concept scenarios only. Any
resource comparison for them needs its own explicit support (buoyancy or
lift), station-keeping, altitude-control and weather assumptions, recorded
with provenance before comparison. They cannot inherit an Earth result as
validation. The standalone `sky-island` fixture above is an invented
bookkeeping exercise for wind-generation interruption and condensation
imports; it adds no buoyancy, lift, station-keeping, altitude-control or
weather model, and it stays outside every integrated comparison (see
`examples/low-priority-variant-scope.json`). The ISS-like station and
satellite platform fixtures are likewise standalone invented ledgers only.

## Why Earth, Moon and Mars remain priority

The three active subsurface fixtures share a common stationary-site bookkeeping structure:

- **Planetary surface/subsurface boundary ledgers:** local water or ice collection
  (`local_water_l_per_hour` / `collection_kwh_per_l`), planetary rock conduction or
  surface-mounted radiators, and construction-resource imports from
  `open-construction-equipment`.
- **Cross-repo alignment:** the active shared-bus, agriculture (`rural-florida-agriculture`),
  construction (`open-construction-equipment`), support-interface (`artificial-womb-models`),
  and task-dispatch (`humanoid-robotics`) fixtures all anchor on the Earth, Moon, and Mars
  site IDs.
- **No silent relabeling:** running a planetary fixture under a spacecraft label would
  hide missing spaceflight physics behind familiar numbers without adding a valid
  consumer contract.

## Evidence needed for an integrated deep-space scenario

The deferred fixture records the following gaps for an integrated case.
Resolve each gap or document its exclusion and effect before folding
deep-space results into a cross-project comparison:

1. **Deep-space radiator sink (`deep_space_radiator_sink`):** radiative heat rejection to
   deep space with zero planetary regolith or rock conduction, including radiator area,
   loop temperature, view factor, and solar/albedo exposure bounds. `thermal.py` currently
   tracks only a lumped heat capacity against a fixed `rejection_capacity_kwh`.
2. **Zero local ISRU collection (`zero_local_isru_collection`):** explicit zero in-situ
   water, oxygen, or regolith collection during transit (`local_water_l_per_hour = 0`),
   replacing the planetary local-collection comparison in `autonomy.py`.
3. **Tanked propellant and consumable resupply mass
   (`tanked_propellant_and_consumable_resupply_mass`):** wet/dry mass accounting linking
   tanked O2, water, food, spares, and propellant reserves to delta-v budgets and discrete
   docking resupply windows rather than continuous ground/surface deliveries.
4. **Microgravity fluid and ventilation separation
   (`microgravity_fluid_and_ventilation_separation`):** two-phase condensate/wastewater
   separation, forced cabin mixing to avoid CO2 pocketing, and microgravity hydroponic
   root-zone delivery. `air.py`, `recycling.py`, and `farm_water.py` currently assume
   well-mixed scalar stocks and gravity-assisted bulk liquid handling.
5. **Radiation shielding and dose budget (`radiation_shielding_and_dose_budget`):**
   galactic cosmic ray and solar particle event shielding mass without planetary rock or
   regolith overburden, storm-shelter bounds, and cumulative dose limits.

## Comparison boundary and reuse

See [site-conditions.md](site-conditions.md), [multi-level-bunker.md](multi-level-bunker.md),
and [life-support-scope.md](life-support-scope.md) for the broader exclusions. This
document and fixture define a scope boundary only; they are not a spacecraft design,
mission study, safety case, or habitability assessment.
