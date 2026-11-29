# Spaceship concept boundary (deferred scope)

This repository models an AI-assisted hobby comparison inspired by the closed-loop
premise of *Silo*. **Earth underground**, **Moon subsurface**, and **Mars subsurface**
deployments remain the active priority. A **spaceship** (`ship-deep-space`) habitat
variant is explicitly deferred and is not eligible for `site_comparison.py`,
`shared_bus.py`, or `synthetic-habitat-support-interface-input/1` runs.

The machine-readable boundary declaration is stored in
[`examples/spaceship-concept-boundary.json`](../examples/spaceship-concept-boundary.json)
(`schema: synthetic-habitat-spaceship-scope/1`), with:

- `deferred_variant.simulation_ready: false`
- `deferred_variant.habitability_assessed: false`
- `deferred_variant.sustainability: "not_assessed"`
- `comparison_boundary.may_enter_site_comparison: false`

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

## Missing physical ledgers required before simulation

Before any spaceship habitat variant can enter simulation or site comparison, explicit
ledgers must be defined and bounded for each of the following gaps (recorded in
`examples/spaceship-concept-boundary.json`):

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
