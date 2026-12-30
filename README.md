# Habitat resource sandbox

An AI-assisted hobby and learning prototype inspired by the closed-loop living premise of *Silo*. The model compares power and water shortages during four synthetic disruptions. Each example covers 24 hours. Supply, demand, storage and recovery inputs are editable in `scenarios.json`.

## Simulation roadmap

Earth, Moon and Mars subsurface scenarios have first priority for integrated
simulations. The underwater and spacecraft scenarios are lower-priority,
independent experiments. Both run locally with Python's standard library and
editable JSON inputs.

```sh
python3 -B habitat.py scenarios.json --scenario underwater --reserve
python3 -B habitat.py examples/orbital-resource-exploration.json --scenario orbital-resource-exploration --reserve
```

The underwater scenario explores the loss of surface utility feeds. The
orbital example explores how invented power windows and a resupply increment
affect electricity and water stocks. See [the exploration and handoff notes](docs/spaceship-scope.md)
for the assumptions, how to vary them, and the evidence needed before
integrating a new scenario. ISS-like stations, satellite platforms, deep-space
ships and sky islands remain possible areas to explore.

Standalone invented ledgers now cover the rest of the orbital/sky-island
family: an ISS-like station (interrupted external power windows plus
resupply), a satellite platform (sun/eclipse windows) and a sky island
(wind-generation interruption plus condensation). They are lower-priority,
standalone replays with pinned outputs; the integrated deep-space variant
stays deferred pending the five physical ledgers recorded in
[the deep-space boundary fixture](examples/spaceship-concept-boundary.json).
`test_low_priority_scenarios.py` pins each stdout report, and
[the exploration notes](docs/spaceship-scope.md) record the digests.

```sh
python3 -B habitat.py examples/iss-like-station-resource-exploration.json --scenario iss-like-station --reserve
python3 -B habitat.py examples/satellite-platform-resource-exploration.json --scenario satellite-platform --reserve
python3 -B habitat.py examples/sky-island-resource-exploration.json --scenario sky-island --reserve
```

## Underground habitat autonomy

How long can a subsurface habitat meet demand if deliveries stop? Run the
Earth, Moon and Mars comparison for 30 synthetic days. It tracks stored
electricity, bulk water and dry food across days, including delayed recovery
and harvests.

```sh
python3 -B autonomy.py examples/subsurface-profiles.json --cycles 30
python3 -B autonomy.py examples/subsurface-profiles.json --scenario moon-subsurface --cycles 10 --trace
python3 -B cycle_study.py --cycles 365 --lunar-water-cost 4
```

With the sample assumptions and deliveries disabled, the Earth fixture served
all three loads over 720 hours. The lunar fixture first missed water demand at
hour 168. The Mars fixture first missed food demand at hour 120. The
[underground habitat study](docs/subsurface-autonomy.md) gives the inputs,
resource balances and the one-year comparison. It also shows how an assumed
power cost for collecting more lunar water can shift the bottleneck to
electricity. The study identifies what still needs to be modeled to assess
full sustainability.

To test how a limited power supply changes local water collection, run
`python3 -B site_comparison.py --days 30 --collection-kwh-per-l 2`.
The autonomy model serves the existing electrical load first and uses the
remaining electricity to collect water. In this agent-run example, Earth
collects 360 of 360 L, the Moon 99 of 180 L, and Mars 186 of 360 L.
The cost of 2 kWh/L is an invented sensitivity input. The
[collection study](docs/subsurface-autonomy.md#power-limited-local-water-collection)
explains how the water and electricity balances interact.

To follow the shared bus allocation through the autonomy water tank and pantry,
run the four-day replay for Earth, the Moon and Mars.

```sh
python3 -B site_comparison.py --days 4 --shared-bus examples/shared-bus-profiles.json \
  --power-coupled-autonomy --power-coupled-treatment
```

The autonomy replay collects local water with the electricity served to
collection. The original base load includes part of farm lighting. The
replay credits the overlapping lighting demand first when calculating base
service. Full base service enables water recovery for the following interval.
Full base service and a met water demand also credit the next interval's
harvest. Each interval records both opening and pending flows. The autonomy
replay also reports uncollected water, withheld recovery and withheld harvest.
Withheld harvest is grouped by unmet base power, water demand, or both in the
same interval, so simultaneous blockers are counted once. These amounts use
the replay's frozen input potentials and do not estimate additional production.
The farm withdrawal comparison has a separate tank. Air and heat retain independent
ledgers. With the example bus and spare deliveries enabled, the synthetic
autonomy water deficits over four days are 112.5 L on Earth, 111 L on the
Moon and 132 L on Mars.

## Wastewater recovery and hydroponics

The site comparison can recompute treatment output and downstream farm receipts
from each interval's allocated treatment electricity.

```sh
python3 -B site_comparison.py --days 4 \
  --shared-bus examples/treatment-power-shortfall.json --power-coupled-treatment
```

The invented 30 W stress profile produces 0, 0 and 15.12 L of reclaimed water
for Earth, Moon and Mars with spare deliveries enabled. Their independent
treatment ledgers each produce 42 L. Mars transfers 12.96 L within the farm
horizon and retains 2.16 L for the next opening. These are agent-run software
results from synthetic inputs.

Treatment retains unprocessed feed and recomputes reservoir stock, spill and
farm shortfalls. Each run reports allocated, consumed and unused treatment
energy. Dispatch requests stay frozen. Unused allocation stays reserved and
other subsystem states retain their independent calculations. The default
reports keep their existing behavior.

Compare treating captured wastewater with bypassing treatment in the Earth,
Moon and Mars fixtures. The treatment ledger tracks reclaimed water,
fertilizer-equivalent nutrients, residual waste and electricity. Reclaimed
water and nutrients enter the simulated hydroponic reservoirs.

```sh
python3 -B recycling.py examples/wastewater-recycling.json --cycles 30
python3 -B recycling.py examples/wastewater-recycling.json --scenario moon-subsurface --no-exercise --trace
```

Solar generation and exercise generation are separate electricity inputs.
Grow lighting is part of the base electrical load. The
[wastewater model](docs/wastewater-recycling.md) describes the assumptions
and the boundary between these resource budgets and water or fertilizer quality.

## Occupancy subsystems: atmosphere, heat and maintenance

Three additive studies extend the subsurface comparison to distinct
occupancy subsystems, in the same fixture style as the recycling study.

```sh
python3 -B air.py examples/atmosphere-profiles.json --cycles 30
python3 -B thermal.py examples/thermal-profiles.json --cycles 30
python3 -B thermal.py examples/thermal-profiles.json --scenario earth-underground --interrupt 0 24
python3 -B maintenance.py examples/maintenance-profiles.json --cycles 30
```

The [atmosphere study](docs/atmosphere.md) tracks oxygen and carbon
dioxide with an energy-limited scrubber. Without makeup-oxygen
shipments the Earth fixture first breaches its oxygen floor at hour 84
and the Moon fixture at hour 48; the Mars fixture's stuck scrubber
crosses its carbon-dioxide ceiling at hour 60 in both shipment modes.

The [heat-rejection study](docs/thermal-rejection.md) holds the Earth
fixture at 21 °C, warms the lunar fixture past its 26 °C ceiling at
hour 144 on undersized radiators, and cools the Martian fixture to its
18 °C floor, where the band-floor rule throttles rejection. A one-day
rejection outage on Earth peaks at 26.3 °C and, because the sink only
matches generation, never drains.

The [maintenance study](docs/maintenance-spares.md) books scheduled
failures against spares and labor. With spare-part deliveries every
failure is repaired and no subsystem loses service; without them the
scrubber, treatment and rejection loops first lose service at hours 60,
72 and 36 in the Earth, Moon and Mars fixtures. The comparison below
applies outages at their simulated start times.

The [site-conditions page](docs/site-conditions.md) records each
fixture's boundary assumptions and provenance. A spacecraft variant is
documented there and deferred; Earth, Moon and Mars are the priority.

## Maintenance-aware occupancy comparison

Replay Earth, Moon and Mars with scheduled spare deliveries enabled and
disabled. During each interval that starts with unrepaired units, the
associated scrubber, heat rejection or wastewater treatment loses service.
Gas production, heat generation and wastewater capture continue through
their existing ledgers. A repair restores availability in the next
interval if it clears the down pool.

```sh
python3 -B occupancy_study.py examples/maintenance-profiles.json examples/atmosphere-profiles.json \
  examples/thermal-profiles.json examples/wastewater-recycling.json --cycles 30
```

Add `--trace` for individual intervals or `--no-oxygen-makeup` to
disable oxygen deliveries in both spare shipment cases. Each report pins
the four input files. The simulations share the maintenance schedule and
retain separate power, water and inventory budgets.

The 30-day agent run emitted six runs with 60 twelve-hour intervals (720
hours) in every subsystem ledger. With deliveries enabled, no subsystem
lost service and all three resource ledgers matched their standalone runs.
Without deliveries, Earth's scrubber lost service at hour 60 and first
crossed its synthetic CO2 ceiling at hour 132; lunar treatment lost
service for 54 intervals from hour 72 and reclaimed 30 L rather than
354 L; and Mars first crossed its synthetic temperature ceiling at hour
60 after rejection service began failing at hour 36. These are coupled
bookkeeping results, not an occupancy or full-sustainability assessment.

The farm-water comparison also accepts `--maintenance-profiles
examples/maintenance-profiles.json` and `--without-spare-deliveries`.
It estimates how treatment outages change reclaimed-water receipts using
the pinned indoor-grow report. This alternative sends that recovered water
to the farm, so its water deliveries must be assessed separately from the
internal hydroponic ledger in the occupancy comparison.

```sh
python3 -B farm_water.py examples/indoor-grow-aggregate.json examples/farm-water-handoff.json \
  examples/wastewater-recycling.json --scenario moon-subsurface --days 30 \
  --maintenance-profiles examples/maintenance-profiles.json --without-spare-deliveries
```

In this 30-day miniature-farm replay, treatment outages reduced reclaimed
production from 354 L to 30 L and eligible farm receipts from 348 L to
30 L. The farm and internal hydroponics are alternative recipients of the
same reclaimed stream; their deliveries must never be added as two credits.
Atmosphere, thermal, treatment and farm electricity budgets remain separate
by default. The opt-in shared-site electricity bus can replay their modeled
demand traces under one invented generation and storage budget.

## Earth, Moon and Mars comparison

```sh
python3 -B site_comparison.py --days 30 > /tmp/habitat-site-comparison.json
```

Each site report shows the first bulk-resource shortfall under the two
autonomy shipment modes and the first modeled limits under the two
occupancy spare-delivery modes. The farm replay uses the same treatment
schedule. Its receipts and pending transfers account for the treated
stream in that alternative. The internal hydroponic case uses the same
stream as its supply.

Supply a Florida agriculture export with `--farm-report` and
`--farm-handoff`. Both explicit schema-v1 and schema-v2 report/handoff pairs
are supported without mixing versions. Schema v2 additionally binds the named
recovery load, same-interval service-fraction model and exact report digest.
Include an Open Construction Equipment export with
`--equipment-manifest` and optionally verify its bytes with
`--expect-equipment-sha256`. Optionally add a construction-resource export
with `--construction-resources` and `--expect-construction-sha256`; those two
options are required together. Its independently recomputed one-time quantities,
modeled-only energy subtotal and unknown coverage appear once at top level and
never enter recurring site demand. See
[construction resources](docs/construction-resources.md). The bundled examples
are miniature synthetic files. Construction coverage and unknown energy IDs
appear once for the manifest. The report retains input hashes, uses `null` for a threshold
unreached during the modeled horizon, and records the sustainability
assessment as `not_assessed`.

## Shared-site electricity bus (opt-in)

The independent ledgers keep separate electricity budgets by default. Add
`--shared-bus examples/shared-bus-profiles.json` to dispatch the per-interval
demands they already compute under one invented generation and storage budget.
A declared priority order serves air scrubbing, water treatment, thermal
rejection, base autonomy, farm lighting, collection and a maintenance/lift
reserve in turn. Each interval and subsystem records requested, served and
unserved kWh, storage carryover and overflow, and the report compares the
shared result with the independent-budget service. The comparison reports
both raw standalone values and a deduplicated set that removes the farm
lighting share already contained in the autonomy base, so the carved demand
is not counted twice.

```sh
python3 -B site_comparison.py --days 30 --shared-bus examples/shared-bus-profiles.json
```

In the agent-run 30-day example, air scrubbing, water treatment and thermal
rejection are fully served, base autonomy is partly served, and farm lighting,
collection and the maintenance/lift reserve are fully shed once the base has
used the remaining interval budget. The
[shared-electricity study](docs/shared-electricity.md) gives the mapping that
avoids counting the same base load twice, the invented generation/storage
assumptions and the explicit exclusions. The default command without the flag
remains byte-identical. No reliability, power-system, occupancy or
sustainability conclusion is drawn; the report keeps
`sustainability: not_assessed`.

Add `--power-coupled-occupancy` (requiring `--shared-bus`) to replay cabin
atmosphere scrubbing and active heat rejection interval-by-interval against the
shared bus's delivered electricity (`served_kwh / requested_kwh` whenever
`requested_kwh > 0`, while preserving stuck/zero-request failure states such as
the Mars hour-60 CO2 ceiling crossing). Each run records CO2/O2 and temperature
crossings, peak values, `unscrubbed_co2_kg_from_power` and
`unrejected_heat_kwh_from_power` without altering the independent ledgers or
default output.

`examples/site-boundary-shared-bus.json` is an opt-in synthetic sensitivity
profile (`synthetic-shared-electricity-bus-profiles/1`) with site-differentiated
illustrative power regimes—diurnal solar plus backup microgrid with spill
windows on Earth, prolonged lunar-night battery drawdown after high-solar peaks
on the Moon, and multi-day dust-storm attenuation on Mars (not measured site
telemetry):

```sh
python3 -B site_comparison.py --days 30   --shared-bus examples/site-boundary-shared-bus.json   --power-coupled-autonomy --power-coupled-treatment --power-coupled-occupancy
```

## Single-day disruptions

```bash
python3 habitat.py scenarios.json
python3 habitat.py scenarios.json --scenario moon
python3 habitat.py scenarios.json --interrupt 6 18
python3 habitat.py scenarios.json --interrupt 6 18 --reserve
python3 habitat.py scenarios.json --scenario desert-underground --interrupt 0 6 --interrupt-supply power
python3 habitat.py scenarios.json --scenario desert-underground --interrupt 0 6 --interrupt-supply water
```

Each interval draws from stored and incoming resources to meet demand, then records the remaining inventory, overflow and unmet demand. Recovery uses delivered water and becomes available the following interval. The stated electrical load includes recovery, which stops if that aggregate load has a shortfall. The report gives the start hour of the first interval with unmet demand and lists final pending recovery separately from storage. Relative differences up to 1e-12 between demand and delivery are treated as floating-point roundoff when reporting shortfalls.

The agent-run fixture produced these cumulative shortfalls over 24 hours.

| Scenario | Unmet energy (kWh) | Unmet water (L) |
| --- | ---: | ---: |
| Desert underground | 0.00 | 7.16 |
| Moon | 20.00 | 49.32 |
| Mars | 10.00 | 42.20 |
| Underwater | 31.00 | 0.00 |

`--interrupt START_HOUR END_HOUR` removes incoming power and water imports during the selected window. Stored resources and previously recovered water remain available. Both boundaries must match interval edges in every selected scenario, and the end hour is excluded. The report nests the original and interrupted ledgers under each scenario and compares how much additional demand goes unmet. For each resource it also gives the first shortfall interval, the number of affected intervals, the length in hours of the longest run of affected intervals, and the first fully served interval after the final shortfall. The restoration hour is `null` if there were no shortfalls or service had yet to recover when the run ended.

Removing both supplies from hour 6 to 18 added **34 kWh** and **73.64 L** of unmet demand in the desert fixture. The Mars fixture added **24 kWh** of unmet electricity demand with the same water shortage. The Moon and underwater fixtures already had zero incoming power and water for that window and produced identical ledgers for both runs.

Use `--interrupt-supply power` to interrupt only incoming electricity or `--interrupt-supply water` to interrupt only water imports. The option requires `--interrupt`; omitting it or choosing `both` runs the joint outage with identical output. Each targeted run records its choice under `interrupted_supply`, while omitted/`both` reports do not contain that field. Power shortfalls still stop water recovery for the following interval; a water-only interruption leaves the electricity ledger unchanged.

In the desert fixture's first six hours, a power-only outage stopped recovery of 75.6 L for the next interval while water imports continued. Over the full day, it added **36 kWh** and **181.44 L** of unmet demand relative to baseline. Interrupting only water imports over the same six hours added **51.196 L** of unmet water demand, with electricity demand still fully served.

## Offline indoor-grow aggregate import

To test whether the wastewater treatment study could replace a farm's
scheduled makeup water, run the bundled two-interval farm example:

```sh
python3 -B farm_water.py examples/indoor-grow-aggregate.json examples/farm-water-handoff.json examples/wastewater-recycling.json --scenario earth-underground --days 30
```

The same command accepts a full daily farm report and its reservoir handoff.
Add `--makeup-budget` to see the extra water needed to serve withdrawals or
maintain the farm reserve and restore its starting inventory.
[Farm water budget comparison](docs/wastewater-recycling.md#how-much-farm-makeup-water-can-treatment-replace)

`indoor_import.py` is a separate, standard-library-only **offline aggregate comparison/import adapter** for `rural-florida-agriculture` indoor interval output. It requires an explicit input path; it never discovers sibling repositories, reads a default producer path, accesses the network, or modifies `scenarios.json`.

```bash
python3 indoor_import.py examples/indoor-grow-aggregate.json
python3 indoor_import.py /explicit/path/to/indoor-simulation.json --expect-sha256 SHA256_HEX
```

The input must be producer `schema_version` 1 or explicitly supported 2, UTF-8 JSON no larger than 4 MiB, with 1–96 complete day intervals and fixed kWh/L/minute units. The adapter rejects duplicate or unknown fields in the objects it interprets, non-finite or incorrectly typed numbers, invalid/contiguousness-breaking intervals, inconsistent load identities, and summary/load/interval arithmetic mismatches. Output schema `synthetic-habitat-indoor-aggregate-comparison/1` records the supplied path, byte count, source SHA-256 and scenario source labels. `--expect-sha256` rejects changed bytes before import; this is change pinning, not a signature or proof of authenticity. Identical invocations produce identical JSON without timestamps.

Producer schemas v1 and v2 are deliberately **aggregate-only**: the adapter does not emit a Habitat scenario. Its post-dispatch critical/noncritical and lossy-battery flows do not supply the exogenous aggregate inputs and storage capacities required by Habitat's ideal-storage model. Its explicit agricultural water recovery/makeup ledger is independent of energy shortfalls, unlike Habitat's delayed, power-coupled recovery. The report names these differences and lists observed intervals where agricultural recovery follows shed energy. It never relabels agricultural withdrawal or recovery as potable/human water.
Explicit v2 reports instead require top-level coupling metadata and one coupling
record per interval. The adapter reconciles model/load identity, named-load
requested/served electricity, service fraction and actual recovered litres;
zero-request positive recovery, schema mixing and every arithmetic mismatch fail
closed. The v2 farm handoff must carry the same model/load metadata and exact
report SHA-256. Existing v1 bytes, handoffs and comparison behavior are unchanged.

`examples/indoor-grow-aggregate.json` is a new two-interval synthetic fixture derived by explicit reference to the producer schema; its source label says that its values were newly invented rather than silently copied from measurements or third-party data. An agent-run offline check of the current producer output (source SHA-256 `82981f9df5227450aa41d4b4620494564cc56c90f05fe6198d4ba0d3ffc78ba5`) validated 24 intervals and compared 643.2 kWh requested, 592.2 kWh served and 51.0 kWh shed, plus 480 L requested/served agricultural withdrawal, 315 L recovered and 210 L makeup. It reported one coupling-conflict interval. These are synthetic bookkeeping results only: no crop biology, yield, food closure, potability, occupancy-safety or life-support validation is claimed. See [the exact import contract](docs/model.md#offline-indoor-grow-aggregate-import).

## Offline construction component-manifest import

`equipment_import.py` is a standard-library-only **offline comparison
adapter** for the `open-construction-equipment` BUNKER-01 component
manifest. It requires an explicit input path and supports
`--expect-sha256` change pinning, mirroring `indoor_import.py`.

```bash
python3 equipment_import.py examples/component-manifest.json
python3 equipment_import.py /explicit/path/to/component-manifest.json --expect-sha256 SHA256_HEX
```

The adapter verifies identity, provenance, source records, component
IDs, unknown-energy coverage and counts against the manifest's export
contract. It does **not** emit a maintenance scenario: the register
supplies no failure rates, repair times or spares quantities, so the
maintenance fixtures keep declaring their own invented schedules.
`examples/component-manifest.json` is a newly invented miniature whose
values were not copied from the equipment register; an agent-run check
also accepted the real BUNKER-01 export through an explicit path with a
verified SHA-256 pin.

## Offline construction-resource import

`construction_import.py` strictly validates one-time synthetic quantities and
construction-energy coverage from an explicit regular local file. It recomputes
geometry, earthworks, concrete, waterproofing, work-package/fleet energy
subtotals and the modeled-only subtotal with documented floating-point
tolerances. Unknown energy remains `null`, never zero. The output is a
comparison report, not a habitat scenario. See the
[uniStem stocks-versus-flows exercise](docs/construction-resources.md).

## Offline multi-level construction import

`multilevel_import.py` extends that discipline to the producer's
`SYNTHETIC_MULTILEVEL_CONSTRUCTION_RESOURCE_EXPORT`. It recomputes the stacked
external envelope, excavation, concrete, lift-shaft and egress-stair volumes,
every per-level concrete row, level totals, the construction-energy subtotals
and the separate vertical-transport allowance. It rejects `habitable: true`,
`nonHabitable: false`, `constructionBlocked: false`, mismatched level counts,
tampered per-level rows or totals, unknown energy serialized as zero and a
vertical-transport total that does not match the declared per-level value
times the served-level count. Unresolved human gates are listed, never
resolved. `planRevision` and source revisions are producer labels, not
recomputed hashes: a matching full-file SHA-256 pin reports them as
`label_only`, while an unpinned run marks revision verification
`not_performed`.

```bash
python3 multilevel_import.py examples/multilevel-construction-resources.json
python3 multilevel_import.py /workspace/open-construction-equipment/builds/bunker01/construction-resources-multilevel.json \
  --expect-sha256 22771174f8ef9579cba1342fef72c12320a517ddf0de2d28fc430d0bf0eaacfc
python3 site_comparison.py --multilevel-construction examples/multilevel-construction-resources.json \
  --expect-multilevel-sha256 SHA256_HEX
```

`examples/multilevel-construction-resources.json` is a newly invented
miniature consumer fixture, not a copy of the full OCE export. The optional
site-comparison input appears once at top level beside the ordinary
construction-resource report. Its per-level quantities and vertical-transport
allowance never enter recurring site demand and do not authorize occupancy.

## Silo-style multi-level concept (synthetic)

`examples/multilevel-bunker-profiles.json` is a shared-bus profile for a
three-level concept inspired by *Silo* fiction. The level labels
(farm/lighting, life-support/machinery, reserves/storage) are invented
bookkeeping, not architecture. Earth, Moon and Mars remain the priority sites.
The integrated deep-space variant is deferred in the pinned
`examples/spaceship-concept-boundary.json` fixture. The standalone orbital
resource ledger is available for lower-priority experiments. See
[the exploration and handoff notes](docs/spaceship-scope.md).

```bash
python3 site_comparison.py --days 30 \
  --shared-bus examples/multilevel-bunker-profiles.json \
  --multilevel-construction examples/multilevel-construction-resources.json \
  --expect-multilevel-sha256 SHA256_HEX
```

The shared bus couples only the modeled electricity demand traces under one
invented generation/storage budget. It has no thermal bus, no reliability or
protection physics, and no construction-to-operation link. The lift reserve is
the existing `maintenance_lift` category, not a value derived from the
construction export. The [multi-level concept study](docs/multi-level-bunker.md)
records the zoning, the combined-run results and the explicit exclusions.

## Synthetic support-interface export

`--support-interface-out PATH` writes one bounded, exclusive synthetic input
document for the artificial-womb support-interface consumer. The document
matches the consumer's `synthetic-habitat-support-interface-input/1` shape and
copies the per-site autonomy and occupancy ledgers as shape context. The
derived support fields use the conservative cases:

- `service_fraction`: one minus the fraction of atmosphere, thermal and
  maintenance channels crossed in the no-spare-deliveries occupancy run;
- `shortfall_ratio`: the fraction of energy, water and food ledgers with
  positive unmet in the no-deliveries autonomy run;
- `reserve_crossing`: whether that autonomy run has a first shortfall or any
  positive unmet;
- `atmosphere_crossing`, `thermal_crossing`, `maintenance_crossing`: the
  corresponding service-loss and threshold crossings.

```bash
python3 site_comparison.py --support-interface-out /tmp/support-input.json
```

Pass `--support-interface-source shared_bus_coupled` (default `independent`,
requiring `--shared-bus --power-coupled-autonomy --power-coupled-occupancy`) to
derive the six `synthetic-habitat-support-interface-input/1` fields from the
no-spares shared-bus coupled stock and occupancy replay while preserving the
exact consumer schema.

The export is a dimensionless bookkeeping handoff, not life-support,
culture-chamber, occupancy or sustainability evidence. The file is written
with an exclusive create and is never overwritten. The consumer accepts it;
an agent-run round trip produced receipt SHA-256
`1bf3aeedf60c09baefd55236e9af0408f53555e815ec64978ca8dab47a1f09fe`.

## Compound-stress profile set and reserve-margin export

`examples/compound-stress/` is a complete, self-contained synthetic profile set
(`maintenance-profiles.json`, `atmosphere-profiles.json`, `thermal-profiles.json`,
`wastewater-recycling.json`, `subsurface-profiles.json` and
`shared-bus-profiles.json`) for three compound regimes. Everything is invented
and unmeasured:

- `earth-humid-heatwave`: elevated thermal rejection demand against a managed
  rejection plant;
- `mars-dust-storm-sequel`: multi-day global dust storm whose modeled
  shared-bus generation decays across six consecutive days, with a stuck
  scrubber;
- `moon-extended-night`: an extended lunar night spanning 11 consecutive dark
  intervals before a first weak solar margin.

```sh
python3 -B site_comparison.py --profiles-dir examples/compound-stress --days 6 \
  --shared-bus examples/compound-stress/shared-bus-profiles.json \
  --power-coupled-autonomy --power-coupled-occupancy
```

All profile files cover the same three scenario IDs with two 12-hour steps per
cycle, so the occupancy, autonomy and shared-bus ledgers stay aligned. Existing
`examples/*.json` files are not touched; their pinned digests and the default
report stay byte-identical. See [model](docs/model.md) for the internal
consistency rules.

`--reserve-margin-out PATH` (requiring `--shared-bus`) writes one bounded,
exclusive `synthetic-habitat-reserve-margin/1` document describing per-site
reserve margins: storage headroom at the fullest interval, the minimum storage
drawdown, first thermal/CO2/O2 crossing hours from the no-spares occupancy case
and the power-coupled replays, no-deliveries autonomy unmet amounts, shortfall
ratios and unserved shared-bus kWh. The document keeps
`sustainability: not_assessed`, `habitability_assessed: false` and
`physical_operation_authorized: false`; it is descriptive bookkeeping, not a
habitat, reliability, life-support or occupancy analysis, and it is never
overwritten.

```sh
python3 -B site_comparison.py --profiles-dir examples/compound-stress --days 6 \
  --shared-bus examples/compound-stress/shared-bus-profiles.json \
  --power-coupled-autonomy --power-coupled-occupancy \
  --reserve-margin-out /tmp/reserve-margin.json
```

`examples/compound-stress/equipment-support-stress.json` adds one
equipment-support stress case on the Earth site: the maintenance/lift reserve
is raised from 0.2 kW to 4.0 kW to represent a stuck support load drawing
recovery power, while the pinned settings and the Moon and Mars entries are
unchanged. In the agent-run 6-day replay the load is unserved from hour 0
(456.26 kWh of unserved maintenance/lift service), Earth's unserved energy
rises from 240.315 to 787.515 kWh, `served_fraction` falls to 0.458 and the
load consumes the surplus that previously carried into storage. Moon and Mars
outputs stay identical to the pinned run. The 4.0 kW value is an invented
sensitivity input. The sibling `humanoid-robotics` `audit-reserve-margin`
consumer stays blocked by default on the canonical `shared-bus-profiles.json`
pin and verifies the equipment-support export only when `--shared-bus-profile
examples/compound-stress/equipment-support-stress.json` is explicitly supplied
(opt-in scenario selection, not a global re-pin or operational authorization).
See [model](docs/model.md#equipment-support-stress-profile-opt-in)
for the command and interpretation limits.

## Minimum stocks and storage

`--reserve` adds the minimum starting stock and storage capacity that would meet both loads in every modeled interval, with zero stock required after the final interval. It adds a reserve report to each ledger, including both ledgers when paired with `--interrupt`. For each resource, the calculation works backward, allowing the next interval's stock to be charged from incoming supply. The largest required stock at any interval boundary sets the minimum storage capacity. The water calculation assumes the power load is met throughout, so the full served water demand contributes to recovery in the following interval.

The agent-run reserve calculation gave these minimum values for the hour 6–18 interruption.

| Scenario | Starting energy (kWh) | Energy capacity (kWh) | Starting water (L) | Water capacity (L) |
| --- | ---: | ---: | ---: | ---: |
| Desert underground | 48 | 84 | 145.20 | 145.20 |
| Moon | 24 | 60 | 132.48 | 132.48 |
| Mars | 54 | 72 | 136.80 | 136.80 |
| Underwater | 78 | 96 | 126.00 | 126.00 |

All four fixtures needed both more electricity in storage at the start and greater energy capacity. With continuous recovery, the desert fixture also needed 5.20 L more starting water. Each fixture's existing water capacity was sufficient for the modeled window.

Use `--reserve-end ENERGY_KWH WATER_L` to calculate reserves for meeting both loads and leaving specified stocks at the end. The targets apply to every selected run, including both sides of an interruption comparison. The water target counts stored water. The report tracks pending recovery separately. Each reserve section records its target as `minimum_final_stock`.

```bash
python3 habitat.py scenarios.json --scenario desert-underground --interrupt 6 18 --reserve-end 12 20
```

In the interrupted desert fixture, retaining 12 kWh requires 60 kWh of starting energy and 96 kWh of capacity. Retaining 20 L requires 165.20 L of starting water and the same capacity. These values describe the one modeled day. Use the original `--reserve` option to calculate reserves with zero required end stock.

## Settlement-001 cross-repository integration scenario

`settlement.py` and `examples/settlement-001/scenario.json` define a synthetic,
AI-assisted 30-day, 24-resident settlement contract (`settlement-scenario/1`,
`settlement-contribution/1`, and `settlement-balance-report/1`) linking 14
hobby/learning repositories across 10 zones, 9 fixed daily resource budgets, and
17 canonical cross-zone services. Unmodeled quantities stay explicitly
`not_assessed` and are never imputed; `sustainability` remains `not_assessed`
and `BG-001..015` remain UNRESOLVED.

```sh
python3 -B settlement.py emit-habitat \
  --out examples/settlement-001/contributions/habitat-resource-sandbox.json
python3 -B settlement.py validate-contribution \
  examples/settlement-001/contributions/habitat-resource-sandbox.json
python3 -B settlement.py balance \
  examples/settlement-001/scenario.json \
  examples/settlement-001/contributions \
  --out examples/settlement-001/balance
```

See [the settlement-001 contract and provenance notes](docs/settlement-scenario.md)
for the schema, fixed resource vocabulary, canonical services, and pinned digests.

`settlement_multisite.py` and `examples/settlement-002/scenario.json` extend this
contract additively to a 7-site comparative matrix (`earth-subsurface`,
`moon-subsurface`, `mars-subsurface`, `earth-underwater`, `orbital-station`,
`satellite-platform`, and `sky-island`, while keeping integrated `deep-space-ship`
deferred). See [the settlement-002 multi-site notes](docs/settlement-002.md).

`settlement_operations.py`, `settlement_operations_allocator.py`, and
`examples/settlement-003/scenario.json` add the weekly operations-and-longevity
contract (`settlement-operations-scenario/1`, `operations-contribution/1`, and
`settlement-operations-allocation/1`) across 9 sites (adding
`earth-surface-rural-florida` and `exploratory_deferred` `deep-space-ship`) and
15 repositories. Run the deterministic Phase 3 allocation engine and byte-exact
drift check with:

```sh
python3 -B settlement_operations_allocator.py allocate \
  --scenario examples/settlement-003/scenario.json \
  --contributions examples/settlement-003/contributions \
  --base-balance examples/settlement-002/balance/multisite-balance.json \
  --out-dir examples/settlement-003/allocation
python3 -B settlement_operations_allocator.py check
```

Outputs live under `examples/settlement-003/allocation/` (`allocation.json`,
`allocation.md`, `task-assignments.csv`, `site-summary.csv`,
`humanoid-gaps.csv`, `longevity-coverage.csv`). See
[the settlement-003 operations & longevity notes](docs/settlement-003.md).

- **Partial deep-space physical ledgers (`deep_space_ledgers.py`):** implements
  2 of the 5 missing physical ledgers from `examples/spaceship-concept-boundary.json`
  (`deep_space_radiator_sink` via exact CODATA Stefan–Boltzmann radiative heat
  rejection and `zero_local_isru_collection` with identically zero transit ISRU
  and tanked water/O₂ reserve-day sensitivities) in
  `examples/deep-space-ship-ledgers.json` (`deep-space-ship-ledgers/1`), while
  keeping `deep-space-ship` explicitly deferred (`simulation_ready: false`,
  `habitability_assessed: false`, `sustainability: "not_assessed"`). See
  [the deep-space physical ledgers notes](docs/deep-space-ledgers.md).

- **`settlement-004` 5/5 deep-space ledgers, 20-repo contract & Phase 3 hub
  allocator (`deep_space_ledgers_v2.py`, `settlement_004_contract.py`,
  `settlement_004_allocator.py`):** completes all 5/5 synthetic deep-space
  physical ledgers (`deep-space-ship-ledgers/2` in
  `examples/settlement-004/deep-space-ship-ledgers-v2.{json,csv}`, adding
  Tsiolkovsky propellant/resupply mass, microgravity ventilation/separation, and
  illustrative shielding/dose-budget bookkeeping with `physical_flight_ready:
  false`, `habitability_assessed: false`, `sustainability: "not_assessed"`),
  publishes the 20-repository `settlement-operations-scenario/2` /
  `operations-contribution/2` hub contract (`examples/settlement-004/scenario.json`),
  and runs the deterministic Phase 3 hub allocation, 12-hallmark
  `evidence_depth` matrix (`12/12` research-covered, `0` E4 claims, `7/12`
  thin-evidence flagged), and simulation-only counterfactual `CAP-INC` replay
  (`examples/settlement-004/allocation/`, 7 UTF-8 LF artifacts; `BG-001..015`
  remain UNRESOLVED). Run and byte-verify with:

```sh
python3 -B settlement_004_allocator.py allocate \
  --scenario examples/settlement-004/scenario.json \
  --contributions examples/settlement-004/contributions \
  --base-balance examples/settlement-002/balance/multisite-balance.json \
  --out-dir examples/settlement-004/allocation
python3 -B settlement_004_allocator.py check
```

  See [the settlement-004 notes](docs/settlement-004.md).

- **`settlement-005` 14-repo active portfolio contract & Phase 3 hub allocator
  (`settlement_005_contract.py`, `settlement_005_allocator.py`):** pins the 14
  active repositories across 10 zones and 9 sites (recording 6 pruned
  `settlement-004` repos read-only in `scenario.retired_repos` with 0 dangling
  live dependencies, strict non-overclaiming `evidence_depth`, and required
  `owner_review_status` on every longevity link) and runs the deterministic
  Phase 3 allocator (`examples/settlement-005/allocation/`, 9 UTF-8 LF
  artifacts: 4-scenario simulation-only counterfactual `CAP-INC` replay showing
  targeted 3-site Pocket Pal relief clears 100% of `<= S2` overflow at
  `+105` h/wk vs `+294` h/wk full relief, per-task counterfactual CSV/JSON,
  cross-class displacement + read-only least-displacement sensitivity, dual
  frozen + 14-repo adjusted `settlement-002` crosscheck, energy/thermal overlay
  with 14-repo `deep-space-ship` Ledger 1/2/4 sensitivity delta, and 12-hallmark
  audit with `0/12` `E0`-only, `0/12` single-repo, and `0/12` `E4` claims;
  `BG-001..015` remain UNRESOLVED). Run and byte-verify with:

```sh
python3 -B settlement_005_contract.py check
python3 -B settlement_005_allocator.py allocate \
  --scenario examples/settlement-005/scenario.json \
  --contributions examples/settlement-005/contributions \
  --base-balance examples/settlement-002/balance/multisite-balance.json \
  --deep-space-ledgers examples/settlement-004/deep-space-ship-ledgers-v2.json \
  --out-dir examples/settlement-005/allocation
python3 -B settlement_005_allocator.py check
```

  See [the settlement-005 notes](docs/settlement-005.md).

## Live Web Explorer & Browser 3D Walkthrough (GitHub Pages)

The repository publishes a zero-CDN static **Live Explorer** paired with the
single-threaded **Godot 4.7.2 WebAssembly 3D Walkthrough** (`web/index.html` +
`walkthrough/index.html`, deployed via
[`.github/workflows/pages-web-explorer.yml`](.github/workflows/pages-web-explorer.yml)):

- **Live Explorer (published on merge to `main`):** [`https://dylanstechmann.github.io/habitat-resource-sandbox/`](https://dylanstechmann.github.io/habitat-resource-sandbox/)
- **Instant Companion Trade Explorer (`web/index.html`):** Loads immediately on
  desktop and mobile without downloading the ~40 MB WebAssembly bundle upfront,
  combining an interactive 10-zone radial `BUNKER-01` SVG schematic, 7-site
  `settlement-002` balances & 9-site `settlement-007` weekly labor allocations,
  the exact IUPAC deep-space O₂ pyrolysis / Bosch / PPA stoichiometry trade
  explorer, Moon (708 h) & Mars (720 h) transient power-bus storage comparisons,
  and an interactive 24-hour `habitat.py` disruption & reserve calculator.
- **On-Demand Godot 4.7.2 3D Walkthrough (`godot/` -> `walkthrough/`):** Pure-text
  Godot `4.7.2-stable` (`gl_compatibility`, `variant/thread_support=false`) 3D
  diorama walkthrough reading `godot/data/walkthrough-scene.json` (generated by
  `godot_export.py`), running cleanly over plain HTTP / GitHub Pages with zero
  `COOP`/`COEP` headers required. Keeps `BG-001..015` UNRESOLVED (`0/15`),
  `sustainability: not_assessed`, and `deep-space-ship` deferred.

```sh
python3 -B godot_export.py --check
python3 -B godot_overlay_v2_export.py --check
python3 -B tools/build_web_explorer.py --check --stage-site builds/pages-site
python3 -B tools/verify_web_bundle.py --site-dir builds/pages-site --strict-assets
python3 -m http.server 8080 -d builds/pages-site
```

See [the Godot 3D walkthrough guide](docs/godot-walkthrough.md) for controls,
SHA-256 pinned download/export commands (`tools/install_godot.sh`,
`tools/export_web.sh`), and plain-HTTP headless browser verification
(`tools/verify_godot_web.cjs`).

The included 142 standard-library checks cover selective and joint interruption boundaries, maintenance-aware atmosphere, heat-rejection and wastewater ledgers, farm-water replay, offline aggregate import/provenance and validation, multi-level construction arithmetic and unknown-energy rejection, revision-label pinning, support-interface derivation and exclusive writing, CLI output, deterministic reporting, delayed recovery, resource balance, and forward simulation at the calculated reserves. Sibling-optional checks (the real OCE multi-level export, its combined replay and the artificial-womb round trip) skip when those repositories are absent. Run them with `python3 -B -m unittest -v` from this directory. See [the model reference](docs/model.md) for exact interval equations, units, reserve assumptions, and input validation, and [the life-support scope statement](docs/life-support-scope.md) for explicit exclusions. Input validation is implemented directly in `habitat.py`; no JSON Schema package is required.

The model borrows the interval-ledger approach from the Open Construction Equipment microgrid study. Its qualitative disruptions are motivated by documented lunar illumination, Martian dust, an underwater habitat’s dependence on surface utilities, and desert water constraints. All fixture quantities and outage lengths were selected for illustration. This conceptual model has ideal storage, anonymous resource loads and one simplified water loop. Real occupancy requires separate atmospheric, water-quality, thermal, structural, egress and safety analysis. [Source microgrid model](https://github.com/dylanstechmann/open-construction-equipment/blob/42783cadb5fcb72f2dbd9dd56986a3050d8e8595/docs/powertrain-microgrid.md)

- Water recovery and air systems within a larger life-support system. [NASA ECLSS](https://www.nasa.gov/reference/environmental-control-and-life-support-systems-eclss/)
- Location-dependent lunar illumination. [NASA Lunar South Pole](https://www.nasa.gov/reference/moonbase-environment/)
- Solar input disrupted by Martian dust. [NASA Opportunity mission](https://science.nasa.gov/mission/mer-opportunity/)
- Surface-provided utilities for an underwater habitat. [FIU Aquarius](https://environment.fiu.edu/aquarius/about/)
- Water constraints in arid regions. [USGS water availability](https://www.usgs.gov/special-topics/integrated-water-availability-assessments/news/when-surface-water-runs-low)
- Link-only crop-genetics reference boundary (strictly separate from ECLSS mass, water, power, and O₂ conservation ledgers): [`base-editing-hub`](https://github.com/dylanstechmann/base-editing-hub) ([`applications/crops-and-habitats.md`](https://github.com/dylanstechmann/base-editing-hub/blob/main/applications/crops-and-habitats.md)).
