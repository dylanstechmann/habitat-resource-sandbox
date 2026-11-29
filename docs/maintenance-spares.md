# Maintenance and spares for an underground habitat

This study books deterministic, scheduled failures against a spares
inventory and a per-interval labor budget. Three subsystems are tracked
by name — the scrubber, the wastewater treatment plant and the heat
rejection loop — matching the modules of the [atmosphere](atmosphere.md),
[wastewater](wastewater-recycling.md) and [heat-rejection](thermal-rejection.md)
studies. Each profile runs twice: with spare-part deliveries and without
them.

```sh
python3 -B maintenance.py examples/maintenance-profiles.json --cycles 30
python3 -B maintenance.py examples/maintenance-profiles.json --scenario earth-underground --trace
```

Failures join a down pool; repairs are bounded by failed units, spare
parts in stock and the remaining labor budget, in fixed subsystem order.
A unit that cannot be repaired keeps its subsystem down. An interval is
a service loss when the subsystem entered it with unrepaired units;
spare deliveries are capacity-capped and overflow is recorded. There is
no probability model — the failure schedule is an input.

## Agent-run results (30 synthetic days)

| Fixture | With spares deliveries | Without deliveries |
| --- | --- | --- |
| Earth | Scrubber fails once per lit interval and is always repaired; no service loss. | Scrubber spares run out during day 3; first scrubber service loss at hour 60, ending with 28 units down. |
| Moon | Treatment failures are always repaired; no service loss. | Treatment spares run out during day 3; first treatment service loss at hour 72, ending with 28 units down. |
| Mars | Rejection failures are always repaired; no service loss. | Rejection spares run out during day 2; first rejection service loss at hour 36, ending with 29 units down. |

## Maintenance-aware resource replay

`occupancy_study.py` applies the interval-start service states to the
standalone atmosphere, heat-rejection and wastewater ledgers. It requires
matching scenario IDs, interval durations and steps per cycle, and records
SHA-256 digests for all four source profiles.

```sh
python3 -B occupancy_study.py examples/maintenance-profiles.json examples/atmosphere-profiles.json \
  examples/thermal-profiles.json examples/wastewater-recycling.json --cycles 30
```

The agent-run 30-day comparison produced six runs and 60 intervals per
ledger. With spare deliveries there were zero service-loss intervals and
each resource ledger was identical to its standalone result. Without
spare deliveries:

| Fixture | Coupled synthetic result |
| --- | --- |
| Earth | 55 scrubber-loss intervals beginning at hour 60; zero scrubbing in that interval and the first CO2-ceiling breach moved from none to hour 132. |
| Moon | 54 treatment-loss intervals beginning at hour 72; zero processing at hour 72 and 30 L reclaimed instead of 354 L. |
| Mars | 57 rejection-loss intervals beginning at hour 36; rejection capacity was zero in that interval and the first over-temperature moved from none to hour 60. |

Only service availability is coupled. Gas production, heat generation and
wastewater capture continue under their existing rules. Electrical budgets
remain independent by default and are not summed into a shared-site supply or
demand. The opt-in shared-electricity bus is a separate synthetic sensitivity
that replays the modeled demand traces under one invented generation/storage
budget; see [shared-electricity.md](shared-electricity.md). The internal
hydroponic credits in this study and the optional farm-water transfer are
alternative recipients, not additive water credits.

This is the occupancy-subsystem acceptance case from the portfolio plan:
a stuck subsystem removes service while bulk inventories elsewhere stay
positive. Pair it with the other studies. A treatment plant without
spares is a plausible cause of the treatment-disabled run in the
wastewater study (342 L of water and 143 g of fertilizer-equivalent
shortfalls over 30 days in the Earth fixture). A scrubber that cannot be
repaired is exactly the assumption of the Martian atmosphere fixture,
whose carbon dioxide crosses its ceiling at hour 60.

Unmet repair labor in the no-deliveries runs (1,624 hours for Earth) is
bookkeeping for repair demand that never received parts; it is not a
crew schedule. No failure physics, reliability statistics, part
lifetimes or maintenance policy is established. See the
[life-support scope statement](life-support-scope.md).
