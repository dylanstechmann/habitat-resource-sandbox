# Atmosphere revitalization for an underground habitat

This AI-assisted study tracks synthetic oxygen and carbon-dioxide
inventories alongside the electricity that runs the scrubber. Three
below-surface fixtures ask the *Silo* question for air: how long can the
cabin stay inside its declared oxygen floor and carbon-dioxide ceiling
once makeup-gas shipments stop?

```sh
python3 -B air.py examples/atmosphere-profiles.json --cycles 30
python3 -B air.py examples/atmosphere-profiles.json --scenario mars-subsurface --cycles 10 --trace
```

Each profile runs twice: once with the declared makeup-oxygen imports and
once without them. All quantities are invented; crew metabolic rates,
plant gas exchange, scrubber capacity and the thresholds are illustrative
inputs, not measured values.

## Model rules

1. Crew oxygen demand and carbon-dioxide production follow the declared
   per-person-hour rates and the step's person-hours.
2. The scrubber processes carbon dioxide present during the interval,
   limited by its hourly capacity, by the energy left over after the base
   electrical load, and by `scrubber_available`. It never causes a
   base-load shortfall. The Python API also accepts an `availability`
   sequence with exactly one boolean per replayed interval; the combined
   [maintenance-aware study](maintenance-spares.md#maintenance-aware-resource-replay)
   uses this to apply interval-start scrubber outages without changing the
   default standalone behavior.
3. Plant oxygen release and carbon-dioxide uptake are credited only in
   intervals whose electrical ledger is fully served, mirroring the
   harvest rule in the autonomy audit.
4. Oxygen uses the standard interval ledger; unmet crew demand is
   breathability bookkeeping only. Carbon dioxide accumulates and is
   reported against its ceiling.
5. `makeup_o2_kg` is zeroed in no-makeup runs. Threshold events name the
   interval whose **end** first violates the floor or ceiling.

## Agent-run results (30 synthetic days)

| Fixture | Makeup O2 | First O2 floor breach | First CO2 ceiling breach | Final O2 / CO2 |
| --- | --- | --- | --- | --- |
| Earth | On | none | none | 9.86 kg / ~0 kg |
| Earth | Off | hour 84 (53 intervals) | none | 0 kg |
| Moon | On | none | none | 9.75 kg / ~0 kg |
| Moon | Off | hour 48 (56 intervals) | none | 0 kg |
| Mars | On | none | hour 60 (55 intervals) | 4.1 kg / 31.1 kg |
| Mars | Off | hour 84 (53 intervals) | hour 60 | 0 kg / 31.1 kg |

In the 30-day maintenance-aware Earth run without spare deliveries, the
scrubber first lost service at hour 60, processed no CO2 in that interval,
and the first CO2-ceiling breach occurred at hour 132. With deliveries,
there was no service loss and the report matched the standalone ledger.

The Martian fixture assumes its scrubber is unavailable from the first
interval — the kind of unresolved maintenance backlog the
[maintenance audit](maintenance-spares.md) explains. Plant uptake alone
cannot absorb the crew's carbon dioxide, so it crosses the declared
ceiling at hour 60 in both shipment modes. The lunar fixture carries a
larger crew, so its oxygen floor is reached earliest once makeup oxygen
stops.

Unmet oxygen demand and the carbon-dioxide ceiling are accounting
results. No partial pressures, trace contaminants, ventilation, air
quality, health or occupancy safety is modeled here. See the
[life-support scope statement](life-support-scope.md).
