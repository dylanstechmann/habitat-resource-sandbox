# Model reference

## Scope and determinism

`habitat.py` is a deterministic, standard-library-only ledger for **synthetic** electrical-energy and bulk-water scenarios. It does not model people or certify occupancy or life support; see [life-support-scope.md](life-support-scope.md). The canonical fixtures in `scenarios.json` are illustrative inputs, not recommended designs.

Each run uses the scenario's fixed interval duration and preserves input order. JSON output uses two-space indentation and Python's JSON float representation; reported quantities are not rounded for presentation. Consequently, values such as `181.43999999999997` are the full-day floating-point result corresponding to the rounded **181.44 L** discussed in the README.

## Units and interval boundaries

A scenario has `N` steps of duration `d = step_hours`. Step `i` (zero-based) covers the half-open interval `[i*d, (i+1)*d)` hours after the scenario start. Rates are constant within a step. The final step's end hour is `N*d`, reported as `duration_hours`.

| Input or output field | Unit | Meaning |
| --- | --- | --- |
| `supply_kw` | kW | Incoming electrical power during the step |
| `load_kw` | kW | Aggregate electrical load, including recovery when scheduled |
| `initial_energy_kwh`, `energy_capacity_kwh` | kWh | Starting battery stock and storage capacity |
| `import_l_per_hour` | L/h | External bulk-water import rate |
| `demand_l_per_hour` | L/h | Aggregate bulk-water demand rate |
| `initial_water_l`, `water_capacity_l` | L | Starting water stock and storage capacity |
| `recovery_fraction` | L/L | Fraction of delivered water available as recovered water one step later |
| `import_l`, recovered-water fields | L | Water quantities within or carried across a step |
| `start_hour`, interruption hours | h | Time measured from the scenario start |

Multiplying kW or L/h by `d` hours gives kWh or L for that step. Incoming energy and imports can serve demand in the same step in which they arrive.

## Per-step accounting

For each resource, incoming supply is added to starting stock before delivery. For electricity:

```text
energy_supply_i = supply_kw_i * d
energy_demand_i = load_kw_i * d
energy_available_i = energy_start_i + energy_supply_i
energy_delivered_i = min(energy_available_i, energy_demand_i)
energy_remaining_i = energy_available_i - energy_delivered_i
energy_end_i = min(energy_remaining_i, energy_capacity_kwh)
energy_overflow_i = energy_remaining_i - energy_end_i
```

Water uses the same equations with these supplies and demands:

```text
water_supply_i = import_l_per_hour_i * d + recovered_from_previous_l_i
water_demand_i = demand_l_per_hour_i * d
water_available_i = water_start_i + water_supply_i
water_delivered_i = min(water_available_i, water_demand_i)
water_remaining_i = water_available_i - water_delivered_i
water_end_i = min(water_remaining_i, water_capacity_l)
water_overflow_i = water_remaining_i - water_end_i
```

Thus, apart from recorded unmet demand and overflow:

```text
start + supply = delivered + end + overflow
demand = delivered + unmet
```

Storage has no efficiency loss, self-discharge, leakage, or carry-over limit other than its capacity. Excess supply above demand and capacity is recorded as overflow, not saved for later. The next step starts with the previous step's ending stocks.

`unmet` is `demand - delivered`, except that it is reported as exactly zero when `math.isclose(demand, delivered, rel_tol=1e-12)` accepts the difference as roundoff. This uses the default absolute tolerance of zero.

## Delayed water recovery and power coupling

Recovered water is not reused in the step that produces it. At the beginning of a run, pending recovery is zero. At the end of step `i`:

```text
recovered_for_next_l_i = recovery_fraction * water_delivered_i
                         if energy_unmet_i == 0
recovered_for_next_l_i = 0
                         if energy_unmet_i > 0
recovered_from_previous_l_(i+1) = recovered_for_next_l_i
```

The electrical load is already assumed to include recovery when scheduled. Any reported electrical shortfall stops production of recovered water for the **following** step. It does not remove water recovered in an earlier step and already available in the current step. Recovery is based on water actually delivered, not on nominal demand. Conversely, fully served electricity permits recovery even when water demand is only partly met.

Interrupting incoming power therefore interrupts later recovery only when the resulting energy ledger has a shortfall; stored electricity can instead keep the aggregate load fully served. A water-only interruption changes no electrical inputs or electrical ledger results. Recovery produced by the final step cannot be used within the run and is reported separately as `water_pending_recovery_l`; it is not included in `final_water_l`.

## Selective supply interruptions

`compare_interruption(scenario, start_hour, end_hour, reserve=False, supply="both", reserve_end=None)` first simulates the unchanged scenario, then simulates a shallow-copied step list. The original scenario is not mutated. For every step wholly selected by `[start_hour, end_hour)`, the interruption sets:

| `supply` | Inputs set to zero | Inputs left unchanged |
| --- | --- | --- |
| `both` | `supply_kw`, `import_l_per_hour` | None of the other supply inputs |
| `power` | `supply_kw` | `import_l_per_hour` |
| `water` | `import_l_per_hour` | `supply_kw` |

Stored resources and previously recovered water remain available. Demand, event labels, capacities, recovery fraction, and all steps outside the window are unchanged. A selective result adds `"interrupted_supply": "power"` or `"water"`; omitted and explicit `both` results have identical structure and values and do not contain that key.

The start must be nonnegative and strictly before the end. Both hours must lie within the scenario and align with step boundaries. Boundary alignment uses `round(hour / d)` and `math.isclose(..., rel_tol=0, abs_tol=1e-9)`. Zero-length windows are rejected; the scenario's final end hour is a valid exclusive interruption end. The CLI applies these checks independently to every selected scenario.

For each resource, the comparison reports additional cumulative unmet demand and baseline/interrupted shortfall profiles. `first_hour` is the first affected step's start, `interval_count` counts affected steps, and `longest_hours` is the longest consecutive affected run. `restored_hour` is the start of the first fully served step immediately after the final shortfall. It is `null` when there were no shortfalls or when the scenario ends before a fully served subsequent step. The top-level run's `first_shortfall_hour` instead considers either resource.

## Reserve calculations and assumptions

`reserve=True` does not change the simulation. It adds a separate backward calculation to each baseline or interrupted run, with zero stock required after the final step. For each resource, define the interval deficit from demand and incoming supply:

```text
energy_deficit_i = energy_demand_i - energy_supply_i
water_deficit_i = water_demand_i - import_l_i - assumed_recovered_from_previous_l_i
```

Working backward from `required_stock_N = 0`:

```text
required_stock_i = max(0, required_stock_(i+1) + deficit_i)
minimum_initial_stock = required_stock_0
minimum_capacity = max(required_stock_i for i in 0..N-1)
additional_initial_stock = max(0, minimum_initial_stock - configured_initial_stock)
additional_capacity = max(0, minimum_capacity - configured_capacity)
```

This allows a later interval's required stock to be charged by earlier incoming supply. Surplus cannot create a negative stock requirement. The capacity result is the largest stock required at any interval boundary, which can exceed the minimum starting stock.

`reserve_end=(ENERGY_KWH, WATER_L)` and the CLI option `--reserve-end ENERGY_KWH WATER_L` instead require specified stocks after the final step, without requiring `reserve=True`. Each target must be a finite number in `[0, 1_000_000_000]`. The backward pass starts from `required_stock_N = minimum_final_stock` for each resource, and the target is included in the capacity maximum. Each reserve section then records `minimum_final_stock`. The targets apply to every selected run, including baseline and interrupted ledgers. Stored water alone counts toward the water target; pending recovery remains separate. `--reserve` without `--reserve-end` retains the zero-final-stock calculation above.

The water reserve calculation is deliberately idealized: it assumes the full electrical load is met throughout and the full water demand is delivered, so every step contributes `recovery_fraction * water_demand_i` to the next step. Assumed recovery before the first step is zero. These recovery assumptions are also used when calculating a reserve report for an interrupted run; actual simulated shortfalls do not alter them. In particular, a power-only outage can leave the water reserve calculation unchanged even though its forward simulation loses recovery. Reserve outputs are therefore not a guarantee of served loads during an actual power shortfall.

Final pending recovery is not credited as usable final stock. The calculation does not size equipment, select redundancy, or add a safety margin.

## Accepted input and direct validation

The project documents validation here rather than shipping a separate JSON Schema. Runtime validation uses only the Python standard library; no schema-validation dependency is needed. Unknown JSON fields are ignored.

For CLI input, the UTF-8 JSON document must have `"schema": "synthetic-habitat-resources/1"` and a `scenarios` list containing 1–32 entries. Every scenario needs a unique `id` matching `[a-z0-9][a-z0-9-]{0,39}`. `--scenario ID` selects only exact matches and errors if none exist.

Within each simulated scenario:

- `step_hours` is a number in `(0, 24]`.
- `initial_energy_kwh`, `energy_capacity_kwh`, `initial_water_l`, `water_capacity_l`, `supply_kw`, `load_kw`, `import_l_per_hour`, and `demand_l_per_hour` are numbers in `[0, 1_000_000_000]`.
- Each initial stock is no greater than its corresponding capacity.
- `recovery_fraction` is a number in `[0, 1]`.
- `steps` is a list containing 1–1000 steps.
- Each `event` is a printable string whose whitespace-stripped form contains 1–96 characters.

Here “number” means a Python `int` or `float` decoded from JSON, explicitly excluding booleans and numeric strings. NaN and infinities are rejected by the range checks. Missing required fields, wrong container types, invalid JSON, unreadable files, and invalid values produce CLI errors. Programmatic callers receive the underlying `KeyError`, `TypeError`, or `ValueError` as applicable.

The CLI option `--interrupt-supply` accepts exactly `both`, `power`, or `water` and requires `--interrupt START_HOUR END_HOUR`. The programmatic `supply` argument accepts the same case-sensitive strings and rejects other values with `ValueError`.

## Offline indoor-grow aggregate import

### Purpose and non-conversion boundary

`indoor_import.py` validates and normalizes the separate indoor-grow producer's interval output into report schema `synthetic-habitat-indoor-aggregate-comparison/1`. This is an **aggregate comparison/import report**, not a `synthetic-habitat-resources/1` scenario. It does not call `simulate`, calculate reserves, alter `scenarios.json`, or create `supply_kw`, `load_kw`, water-rate or capacity inputs.

For producer `schema_version` 1 or 2, direct scenario conversion is intentionally unsupported. The producer emits post-dispatch critical/noncritical load allocation, grid/solar/battery flows and battery charge after applying its own priorities and efficiencies. It does not emit both storage capacities or an exogenous aggregate supply series sufficient for Habitat's single ideal-storage ledger. Treating served energy as supply, discarding shed energy, or inferring missing capacities would fabricate a different model.

The water models also differ. Producer `water_recovered_l` and `water_makeup_l` are explicit independent agricultural-ledger inputs. Habitat derives recovery from delivered water, delays it one interval, and sets the next interval's recovery to zero after an energy shortfall. The report's `comparison.power_water_coupling.observed_conflicts` lists each interval with nonzero agricultural recovery immediately following nonzero total shed energy. This is a semantic comparison, not a recalculation or rejection of the producer's independent ledger.

Producer schema v2 is an explicit separate contract, not a coercion of v1. It adds top-level `water_power_coupling` and exactly one `water_recovery_coupling` object per interval. The supported model is `same-interval-recovery-service-fraction/1`; energy accounting must state that the named load already exists and no recovery energy is added. For each interval the adapter requires matching model/load metadata, nonnegative finite scheduled recovery and electrical quantities, and exact agreement with the named load's `requested_kwh` and `served_kwh`. It recomputes `service_fraction = served_kwh / requested_kwh` (zero when both are zero) and `water_recovered_l = scheduled_recovery_l * service_fraction`. Positive scheduled recovery with zero requested energy, service above one, unknown/missing fields, or any mismatch is rejected. The v1 conflict list remains specific to v1; v2 uses its declared same-interval reconciliation rather than silently adopting Habitat's delayed recurrence.

`farm_water.py` accepts only matching versioned report/handoff pairs. Handoff v1 retains its original fields and behavior. Handoff v2 adds `recovery_power_load` and `coupling_model`, which must match the report after `report_sha256` has pinned the exact bytes. Reservoir capacity and all mass-balance and alternative-recipient checks remain in force.

All imported water remains labelled `agricultural_water_l`. It is simulated agricultural withdrawal, stock, recovery and makeup, not potable water or human demand. No crop response, yield, food closure, water-quality, occupancy-safety or life-support conclusion is drawn.

### Invocation, provenance and determinism

```bash
python3 indoor_import.py INPUT.json
python3 indoor_import.py INPUT.json --expect-sha256 64_HEXADECIMAL_CHARACTERS
```

The positional path is mandatory and is the only input opened. There is no sibling-path default, producer-repository import, network access, environment lookup, clock, random source or output file side effect. Output is JSON on stdout with two-space indentation and a final newline. For the same source bytes, supplied path string and checksum-option state, output is deterministic. `source.path` preserves the supplied path rather than resolving it.

The report records source byte length, SHA-256, producer schema version, scenario name/version/status/source label, and `import_mode: offline_explicit_path_no_network`. `source.expected_sha256_verified` records whether a pin was supplied. A pin must contain exactly 64 hexadecimal characters; mismatching source bytes fail with `source SHA-256 mismatch` before schema interpretation. Without a pin, the report records the new digest but cannot detect substitution. SHA-256 is neither a digital signature nor evidence that the source is measured, authoritative or safe.

### Bounds, schema and units

- Input is read in binary as at most **4,194,304 bytes (4 MiB)**; the reader requests one additional byte and rejects larger files before decoding. Empty input, invalid UTF-8, malformed JSON and excessive parser nesting are errors.
- Duplicate keys are rejected in every JSON object. NaN, positive/negative infinity and overflowed non-finite decoded numbers are rejected. Booleans are not numbers or integers.
- `schema_version` must be integer `1` or `2`; a missing, boolean, string or other version is incompatible. Version-specific top-level and interval fields are exact, so schema mixing fails closed. `dispatch_policy` must exactly equal `solar first; critical before noncritical; grid-down noncritical shedding; battery for critical loads only; proportional same-class shortfall allocation`.
- The top level accepts exactly `schema_version`, `scenario`, `interval_count`, `interval_minutes`, `dispatch_policy`, `lighting_profiles`, `timer_audits`, `energy_summary`, `load_totals`, `water_summary`, `chemical_inventory`, `intervals`, and `limitations`. The scenario, energy/water summaries, intervals, interval loads and load totals also have exact field whitelists. Unknown or missing fields in these interpreted objects are errors. Ancillary profile/audit/inventory arrays are count/type checked but their contents are not imported or semantically validated.
- There are 1–96 intervals and at most 128 load-total rows or loads per interval. `interval_count` must divide 1440; `interval_minutes` must equal `1440 / interval_count`. Interval indices and half-open minute boundaries must be ordered and contiguous from 0 through 1440, with `duration_hours = interval_minutes / 60`.
- Energy fields use kWh, water fields use L, boundaries/active durations use whole minutes, and duration uses hours. Renaming a recognized field to another unit is an unknown/missing-field error, not an implicit conversion. Nonnegative numeric inputs must be finite JSON numbers no greater than `1e12`; the signed `final_stock_minus_reserve_l` has lower bound `-1e12`. Counts, indices and active minutes must be integers within their stated ranges, and flags must be JSON booleans.

### Arithmetic comparison

For v2 it additionally performs the same-interval coupling checks above. For every interval the adapter checks requested = served + shed by criticality, source-to-load = served, solar availability allocation, grid/conservation behavior, battery and water-stock continuity, requested withdrawal = served + shortfall, and the complete water balance. It checks each `water_below_reserve` flag against the declared reserve and verifies that every interval contains every declared load exactly once with matching kind, criticality and source label. Load requested/served/shed values must sum to the corresponding criticality totals.

Across intervals it recomputes energy and agricultural-water summaries, load totals, battery initial/final/minimum charge, outage/conservation counts, water initial/final/minimum stock and below-reserve counts. Comparisons use `math.fsum` and `math.isclose(rel_tol=1e-9, abs_tol=1e-8)` to accommodate serialized decimal arithmetic. `declared_summaries_match_interval_sums` and `load_totals_match_interval_loads` are emitted only after all checks pass.

The normalized report retains per-interval aggregate requested/served/shed energy and agricultural stock/recovery/makeup/withdrawal/shortfall/overflow. It appends source limitations to explicit adapter exclusions. Invalid input or CLI usage exits through `argparse` with status 2 and an error on stderr; valid output exits 0.

### Offline construction-resource arithmetic

See [construction-resources.md](construction-resources.md) for the explicit-path strict input contract, quantity equations' consumer behavior, energy subtotal and unknown-coverage reconciliation, tolerances, hash pinning and non-conversion boundary. The optional site-comparison input requires both the resource path and expected digest and adds no recurring demand.

### Offline multi-level construction arithmetic

`multilevel_import.py` consumes the producer's
`SYNTHETIC_MULTILEVEL_CONSTRUCTION_RESOURCE_EXPORT` with the same explicit-path,
bounded-read, duplicate-key, non-finite and SHA-256 pinning discipline. It
recomputes the stacked external envelope, excavation, enclosure displacement,
drainage, backfill, waterproofing, stacked floor slabs, wall shells, lift-shaft
wall segments, egress-stair flights and landings, circulation concrete, gross
concrete and the waste-adjusted theoretical volume. It reconciles every
per-level row, every level total and the top-level concrete section, then
validates the separate vertical-transport allowance.

The producer's `constructionBlocked`, `nonHabitable` and `habitable` flags are
required to be `true`, `true` and `false`; `constructionAuthorized`,
`physicalValidationPerformed` and `habitatDailyOperatingDemandIncluded` must be
false. Unknown construction energy must remain `null`; an unknown
vertical-transport allowance must also remain `null`. A modeled vertical
transport total must equal the declared per-level value multiplied by the
served-level count, and it is explicitly excluded from the construction-energy
package/fleet subtotal. Unresolved gates are copied to the report, never
resolved. The report adds no recurring demand and makes no occupancy or
habitability claim.

`examples/multilevel-construction-resources.json` is a newly invented
miniature fixture. The real sibling export can be checked through an explicit
path and its SHA-256 pin; see
[multi-level-bunker.md](multi-level-bunker.md).

### Example and current producer comparison

`examples/indoor-grow-aggregate.json` uses two 12-hour intervals with newly invented values. Its `scenario.source_label` explicitly references `rural-florida-agriculture/docs/indoor-simulation.json` schema v1 as the schema origin and states that the smaller fixture is not copied measurement or third-party data. Its second interval deliberately demonstrates agricultural recovery after prior shed energy.

The current 24-interval producer output was accepted through an explicitly supplied path in an offline agent run. Source SHA-256 was `82981f9df5227450aa41d4b4620494564cc56c90f05fe6198d4ba0d3ffc78ba5`. The comparison found one coupling-conflict interval: interval 3 retains 15 L of agricultural recovery after interval 2 sheds 26 kWh. This does not make either model wrong; it prevents silently substituting one model's recovery semantics for the other's.

## Shared-site electricity bus (opt-in)

`site_comparison.py --shared-bus PROFILE.json` adds a common-horizon dispatch
of the per-interval demand traces that the autonomy, atmosphere, wastewater
and heat-rejection ledgers already compute. Without the flag the site report
is unchanged. The full model, demand mapping and exclusions are in
[shared-electricity.md](shared-electricity.md).

For each interval `i` and each category `c`, in the profile's priority order:

```text
available_i = storage_start_i + generation_kwh_i
served_(i,c) = min(requested_(i,c), available_i)
available_i = available_i - served_(i,c)
unserved_(i,c) = requested_(i,c) - served_(i,c)
storage_end_i = min(available_i, storage_capacity_kwh)
storage_overflow_i = available_i - storage_end_i
storage_start_(i+1) = storage_end_i
```

The module checks `served + unserved = requested` for every category, every
interval and the horizon total. The report records per-interval storage start,
generation, storage end and overflow; per-category requested, served and
unserved totals; the first unserved hour; and an independent-budget comparison
for each category. The comparison reports both the raw standalone values and a
deduplicated set that removes the farm-lighting share already contained in the
autonomy base, so the carved farm demand is not counted twice.

Demand mapping avoids double counting:

- `base_autonomy` is the autonomy aggregate minus collection energy and minus
  the farm-lighting carve-out.
- `air_scrubbing` and `water_treatment` are the incremental energies the
  atmosphere and recycling ledgers compute after their own base loads. Their
  base loads are not added again.
- `farm_lighting` is the recycling base load, carved out of the autonomy
  aggregate rather than added on top.
- `collection` is the autonomy collection request, subtracted from the
  aggregate before being added as its own category.
- `thermal_rejection` is rejected heat multiplied by the profile's invented
  kWh-per-kWh factor; the thermal ledger has no electrical draw.
- `maintenance_lift` is a profile-declared reserve with no existing trace.

The shared profile is loaded with a strict local reader: explicit path,
symlink and special-file rejection, a regular-file check on the opened
descriptor, bounded size, duplicate-key rejection, non-finite number
rejection, exact field sets, unique site IDs, nonnegative finite values and
initial storage no greater than capacity. The priority list must contain each
category exactly once. Output is deterministic for the same input bytes and
options.

The bus is synthetic dispatch bookkeeping. It has no thermal coupling,
reliability physics, protection or distribution model and is not
sustainability or occupancy evidence. The site report keeps
`sustainability: not_assessed`.

## Synthetic support-interface export (opt-in)

`site_comparison.py --support-interface-out PATH` writes one bounded,
exclusive JSON document with schema
`synthetic-habitat-support-interface-input/1` and source schema
`synthetic-habitat-site-comparison/1`. The document copies each site's
`scenario`, `autonomy` and `occupancy` ledgers as shape context and adds a
six-field dimensionless `support_interface` block. It is intended for the
artificial-womb support-interface consumer; the consumer maps only the
declared support block and does not interpret the sibling ledgers.

Derivation uses the conservative case in each ledger:

| Field | Derivation |
| --- | --- |
| `service_fraction` | `1 - crossed / 3`, where `crossed` counts atmosphere, thermal and maintenance crossings in the `spare_deliveries_enabled: false` occupancy run. |
| `shortfall_ratio` | Number of `energy_kwh`, `water_l` and `food_kg` ledgers with positive `unmet` in the `no_deliveries` autonomy run, divided by 3. |
| `reserve_crossing` | `true` when that autonomy run has a first-shortfall hour or any positive unmet resource. |
| `atmosphere_crossing` | Scrubber service loss, oxygen-floor crossing or carbon-dioxide ceiling crossing in the no-spares run. |
| `thermal_crossing` | Rejection service loss, over-temperature or under-temperature crossing in the no-spares run. |
| `maintenance_crossing` | Any scrubber, treatment or rejection service loss under no spare deliveries. |

The crossing flags overlap by design: `maintenance_crossing` reports any
subsystem service loss, while the atmosphere and thermal flags include their
respective threshold crossings. `service_fraction` is a count fraction, not a
physical capacity fraction. `shortfall_ratio` is a resource-count fraction,
not a magnitude ratio, because the site report does not emit a common
denominator across kWh, L and kg.

The output path is created exclusively and is never overwritten. The export
adds a `support_interface_export` metadata block to the opt-in site report with
the output path, byte count, SHA-256 and the derivation text. It does not
change the default report. The handoff remains synthetic bookkeeping: it is
not life-support validation, a culture-chamber specification, occupancy
evidence or a sustainability assessment.

## Compound-stress profile set (opt-in)

`examples/compound-stress/` is a complete profile directory for
`site_comparison.py --profiles-dir` with three invented scenario IDs
(`earth-humid-heatwave`, `mars-dust-storm-sequel`, `moon-extended-night`).
It is internally consistent by construction:

- all four occupancy files (maintenance, atmosphere, thermal, wastewater
  recycling) and the autonomy file cover the same scenario IDs, and
  `occupancy_study._profiles` additionally requires that every scenario's
  profile steps exist in every file;
- every scenario uses two 12-hour steps per cycle, so the recycling grid spans
  `2 * 720 = 1440` whole minutes and the autonomy duration check
  (`step_hours * steps == 24`) holds;
- the shared-bus profile uses the exact `settings` and `sites` key sets with 12
  generation values per site (six modeled days at two intervals per day), so the
  documented `--days 6` run does not wrap the generation list;
- `mars-dust-storm-sequel` day totals decay strictly across consecutive days
  (7.0, 5.5, 4.0, 2.5, 1.0, 0.5 kW), `moon-extended-night` begins with 11
  consecutive dark intervals, and `earth-humid-heatwave` carries the largest
  modeled rejection demand.

Existing `examples/*.json` files, the pinned shared-bus digest and the default
30-day report are not modified; the compound set only feeds opt-in
`--profiles-dir` and `--shared-bus` runs.

## Equipment-support stress profile (opt-in)

`examples/compound-stress/equipment-support-stress.json` is an additive
`synthetic-shared-electricity-bus-profiles/1` variant of the compound set. It
keeps the pinned settings and the Moon and Mars site entries unchanged and
declares one equipment-support demand/failure case on the Earth site: the
maintenance/lift reserve, the bus category that carries equipment-support
loads, is raised from 0.2 kW to 4.0 kW to represent a stuck support/hoist
load drawing continuous recovery power. The file changes no occupancy,
autonomy or thermal input and adds no failure physics.

```sh
python3 -B site_comparison.py --profiles-dir examples/compound-stress --days 6 \
  --shared-bus examples/compound-stress/equipment-support-stress.json \
  --power-coupled-autonomy --power-coupled-occupancy \
  --reserve-margin-out /tmp/equipment-support-reserve-margin.json
```

Time basis: six modeled days, 144 hours, twelve 12-hour intervals, the same
horizon as the pinned compound run. Units: kWh, kW and hours. Expected
agent-run results (synthetic bookkeeping):

- the equipment-support load is unserved from the first interval
  (`first_unserved_hour` 0 instead of the pinned 12), starting at 7.41 kWh in
  the first interval and 456.26 kWh of unserved maintenance/lift service over
  the horizon;
- Earth `unserved_kwh` rises from 240.315 to 787.515 and `served_fraction`
  falls from 0.735 to 0.458; the stuck load consumes the interval surplus
  that previously carried into storage, so no Earth interval ends with stored
  energy, `storage_headroom_at_worst_interval_kwh` becomes the full 72 kWh
  capacity and unserved base autonomy rises from 127.035 to 234.775 kWh;
- the no-spares occupancy service-loss hours (rejection from hour 36,
  treatment from hour 72) come from the pinned maintenance schedule and are
  unchanged; Moon and Mars site and reserve-margin entries are identical to
  the pinned run.

Interpretation limits: the 4.0 kW draw, the dispatch priority and the
generation and storage values are invented sensitivity inputs, not measured
site data. The load is modeled only as recurring habitat operating demand
inside the shared-bus dispatch: the farm backlog ledger and any one-time
construction allowance are never added to habitat supply. The reserve-margin
export keeps `sustainability: not_assessed`, `habitability_assessed: false`
and `physical_operation_authorized: false`, and it is descriptive bookkeeping,
not a reliability, life-support or occupancy analysis. Because the export
carries the stress profile's own SHA-256, the sibling `humanoid-robotics`
`audit-reserve-margin` consumer stays blocked by default against the canonical
`examples/compound-stress/shared-bus-profiles.json` pin
(`reserve_margin:shared_bus_profile_digest_mismatch`) and verifies the
equipment-support export only when `--shared-bus-profile
examples/compound-stress/equipment-support-stress.json` is explicitly supplied
(opt-in scenario selection, not a global re-pin or operational authorization;
agent-run pending owner review).

## Reserve-margin export (opt-in)

`site_comparison.py --reserve-margin-out PATH` writes one bounded, exclusive
JSON document with schema `synthetic-habitat-reserve-margin/1` and source
schema `synthetic-habitat-site-comparison/1`. It requires a shared-bus replay
and derives descriptive per-site margins from the no-spares replay cases:

| Field | Derivation |
| --- | --- |
| `shared_bus.storage_headroom_at_worst_interval_kwh` | Capacity minus the fullest interval's end storage in the no-spares shared-bus run. |
| `shared_bus.minimum_storage_end_kwh` | Lowest end storage over the same run (drawdown margin). |
| `shared_bus.unserved_kwh` / `first_unserved_hour` | No-spares dispatch totals. |
| `occupancy.first_thermal_ceiling_crossing_hour` and sibling fields | First crossing hours from the `spare_deliveries_enabled: false` occupancy case. |
| `power_coupled.*` | The same crossings and unmet amounts from the power-coupled replays when those opt-in flags are active. |
| `autonomy.unmet` / `first_shortfall_hour` | No-deliveries autonomy case. |
| `shortfall_ratio` | Count of `energy_kwh`, `water_l` and `food_kg` with positive unmet in the no-deliveries autonomy case, divided by 3. |

The document carries `sustainability: not_assessed`,
`habitability_assessed: false` and `physical_operation_authorized: false`.
Output uses sorted keys, two-space indentation, a final newline and the 4 MiB
bound; the path is created exclusively with `O_NOFOLLOW` and is never
overwritten. The export adds a `reserve_margin_export` metadata block to the
opt-in site report and does not change the default report. It is descriptive
bookkeeping, not a habitat, reliability, life-support, occupancy or
sustainability analysis.
