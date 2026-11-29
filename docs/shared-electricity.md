# Shared-site electricity bus (opt-in)

This AI-assisted hobby study closes one documented gap: the atmosphere,
wastewater, heat-rejection and autonomy ledgers normally keep separate
electricity budgets. The shared bus replays the demand traces those ledgers
already compute under one invented generation and storage budget. It is a
synthetic dispatch sensitivity, not a power-system design, reliability study
or sustainability assessment.

```sh
python3 -B site_comparison.py --days 30 --shared-bus examples/shared-bus-profiles.json
```

Without `--shared-bus`, the site comparison is byte-identical to its earlier
independent-budget output. The flag is opt-in and adds one `shared_bus`
section per site.

## Model

The bus uses the same 720-hour, 60-interval common horizon as the 30-day site
comparison. Each 12-hour interval has a generation quantity, the storage
carried from the previous interval, and a priority-ordered list of subsystem
demands. Generation is declared in kW and multiplied by the step duration;
the profile's short generation series repeats across the horizon.

For each interval and each category, in the declared priority order:

```text
available = storage_start + generation_kwh
served_c = min(requested_c, available)
available = available - served_c
unserved_c = requested_c - served_c
storage_end = min(available, storage_capacity_kwh)
storage_overflow = available - storage_end
storage_start_next = storage_end
```

Every interval records requested, served and unserved kWh for each category,
plus the starting and ending storage and overflow. Totals repeat the same
fields over the horizon and record the first interval with any unserved
energy. Conservation is checked before a report is returned:

```text
served_c + unserved_c = requested_c
sum_c served_c + sum_c unserved_c = sum_c requested_c
```

Storage has no efficiency loss, self-discharge, degradation or ramp limit.
Excess generation above demand and capacity is overflow, not carried forward.

## Priority order

The profile declares the order, and the module rejects a missing, duplicate or
unknown category. The bundled example uses:

1. air scrubbing
2. water treatment
3. thermal rejection
4. base autonomy load
5. farm lighting
6. local water collection
7. maintenance/lift reserve

This is an illustrative dispatch policy for the exercise. It is **not** a
safety ranking, a recommended load-shedding scheme or an emergency procedure.
A real site would need validated criticality, protection, controls and
operator procedures.

## Demand mapping and avoiding double counting

The bus consumes interval traces from the existing modules rather than
recomputing them. The mapping is deliberately explicit because several
ledgers contain aggregate base loads that overlap.

| Bus category | Source trace | Treatment |
| --- | --- | --- |
| `air_scrubbing` | `atmosphere` interval `scrubber_kwh` | Incremental scrubber energy added. The atmosphere module's separate base load is not added; the autonomy aggregate is treated as the site base. |
| `water_treatment` | `recycling` interval `treatment_kwh` | Incremental treatment energy added. The recycling module's base load is not added on top of the autonomy aggregate. |
| `thermal_rejection` | `thermal` interval `rejected_kwh` × profile `thermal_kwh_per_rejected_kwh` | New invented electrical conversion. The thermal ledger has no electrical draw of its own. |
| `base_autonomy` | autonomy interval `energy_kwh.demand` minus collection `requested_kwh`, then minus farm lighting | The autonomy aggregate is the single site base and already includes its modeled recovery and agricultural utilities. |
| `farm_lighting` | `recycling` interval `base_load_kwh` | Carved out of the autonomy base, not added on top of it. If it exceeds the autonomy base, the excess becomes additional demand. |
| `collection` | autonomy `local_water_collection.requested_kwh` | Added separately after being subtracted from the autonomy aggregate. |
| `maintenance_lift` | profile `maintenance_lift_kw` × step hours | New profile assumption. No existing module computes this reserve. |

In words: the shared requested total is **not** the sum of every module's
`energy_kwh.demand`. Adding the atmosphere and recycling base loads to the
autonomy aggregate would count the same site base more than once. The bus
therefore uses the autonomy aggregate as the base, adds only the incremental
loads that the other ledgers compute after their own base, and carves the
recycling base out as the farm-lighting share.

The bus replays the demand traces that the standalone modules actually
produced. It does not reconstruct unserved potential scrubbing or treatment
demand, and it does not re-dispatch a module's internal base-versus-treatment
order. A standalone module that already had no spare energy contributes the
energy it actually allocated.

## Comparison with the independent-budget assumption

Each category also reports `independent_requested_kwh`,
`independent_served_kwh` and `independent_unserved_kwh` from its standalone
ledger or declared assumption:

- air scrubbing and water treatment: the incremental energy the standalone
  module served, which it already gave priority after its own base;
- thermal rejection: the full requested conversion, because the thermal
  ledger has no electrical budget;
- base autonomy: the autonomy base service, which still contains the farm
  lighting share;
- farm lighting: the recycling base service;
- collection: the autonomy collection service;
- maintenance/lift: full service, because no existing ledger computes it.

The farm-lighting share is already inside the autonomy base, so the raw
standalone values overlap. Each category therefore also reports
`deduplicated_requested_kwh`, `deduplicated_served_kwh` and
`deduplicated_unserved_kwh`: the base-autonomy values are reduced by the
carved farm demand and by the farm energy that the recycling ledger served.
The deduplicated series describe one non-overlapping demand set and are what
the comparison uses. The top-level `independent_budget` reports the
deduplicated `requested_kwh`, `served_kwh` and `unserved_kwh`, the raw
`raw_requested_kwh`, `raw_served_kwh` and `raw_unserved_kwh` provenance
totals, `carved_out_kwh` (the amount of base demand moved into the
farm-lighting category instead of being added twice), and
`additional_unserved_kwh` (shared unserved minus deduplicated independent
unserved). A negative additional value means the shared budget served more of
that category than its standalone ledger did.

## Bundled profile assumptions

`examples/shared-bus-profiles.json` is a newly invented sensitivity fixture.
It does not reuse measured generation, storage or load data.

| Site | Generation (kW per 12 h interval) | Initial / capacity storage | Maintenance/lift |
| --- | --- | ---: | ---: |
| Earth | 7, 0 | 36 / 72 kWh | 0.2 kW |
| Moon | 5, 1 | 36 / 72 kWh | 0.2 kW |
| Mars | 4, 2 | 36 / 72 kWh | 0.2 kW |

All sites use 2 kWh per collected litre and 0.08 kWh per kWh of rejected heat.
The generation series is deliberately below the combined modeled demand so
that the example exercises priority and shedding. It is not a site resource
assessment.

## Agent-run example

The 30-day run below uses no autonomy deliveries (`autonomy_mode:
no_deliveries`) and both occupancy spare-delivery modes. `Spares` is the
`spare_deliveries_enabled` value. Generation is the sum of the repeated
series; served equals generation plus opening storage because no interval
overflows in this fixture.

| Site | Spares | Generation kWh | Requested kWh | Served kWh | Unserved kWh | First unserved hour |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Earth | yes | 2,520 | 4,577.49 | 2,556 | 2,021.49 | 12 |
| Earth | no | 2,520 | 4,551.09 | 2,556 | 1,995.09 | 12 |
| Moon | yes | 2,160 | 4,220.85 | 2,196 | 2,024.85 | 12 |
| Moon | no | 2,160 | 4,166.85 | 2,196 | 1,970.85 | 12 |
| Mars | yes | 2,160 | 4,544.08 | 2,196 | 2,348.08 | 12 |
| Mars | no | 2,160 | 4,523.264 | 2,196 | 2,327.264 | 12 |

In the spares-enabled runs, air scrubbing, water treatment and thermal
rejection are fully served because they are the first three priorities. Base
autonomy is partly served; farm lighting, collection and the maintenance/lift
reserve are fully shed after the base has consumed the remaining interval
budget. Unserved base autonomy is 1,469.49 kWh on Earth, 1,351.25 kWh on the
Moon and 1,262.48 kWh on Mars over the 30 days.

The exact output is deterministic. The agent-run SHA-256 of the full site
comparison with this profile was
`da0ab712f7068dce6d51aafe300eb698e518ea5c5ff3800309a4e6ab51e341aa`.
The default 30-day report without the flag retained SHA-256
`d7b19acc9398bb675c3eccd6fac182cffa4085b83279fe2c7c1ad7f7a6023a22`.

## Explicit exclusions

- **No thermal bus coupling yet.** Thermal rejection is an exogenous
  electricity demand through an invented kWh-per-kWh factor. There is no
  heat-to-electricity feedback, temperature-dependent generator or storage
  capacity, or coupled thermal/electrical state.
- **No reliability physics.** The model has no failure probabilities,
  common-cause events, redundancy, protection coordination, islanding,
  black-start, distribution or transmission losses, voltage or frequency
  dynamics, storage efficiency or degradation, or control time constants.
  Maintenance availability only gates the demand traces that the other
  ledgers already produced.
- **Not sustainability evidence.** The report keeps
  `sustainability: not_assessed`. It does not establish power availability,
  safe habitation, life-support closure, equipment sizing, code compliance or
  an emergency load-shedding policy.
- **No new physical validation.** Generation, storage, thermal conversion,
  collection cost and maintenance/lift reserve are invented inputs. The
  priority order is a synthetic policy choice, not a safety analysis.
- **No economics, emissions, water quality, air quality, weather, site
  geometry or measured demand.** Those remain outside the model.

## Reproduce

```sh
python3 -B site_comparison.py --days 30 --shared-bus examples/shared-bus-profiles.json
python3 -B -m unittest -v test_shared_bus test_site_comparison
python3 -B -m unittest -v
```
