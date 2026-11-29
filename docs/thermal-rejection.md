# Heat rejection for an underground habitat

This study tracks a lumped cabin heat content against a declared
comfort band. Heat arrives from crew metabolism, equipment and grow
lighting; the site rejects it up to a per-interval capacity. The three
fixtures show what this idealized sink does on Earth, the Moon and
Mars, and `--interrupt` shows what a rejection outage costs.

```sh
python3 -B thermal.py examples/thermal-profiles.json --cycles 30
python3 -B thermal.py examples/thermal-profiles.json --scenario earth-underground --interrupt 0 24
```

Temperature is derived: `content = temperature_c × heat_capacity_kwh_per_c`.
Rejection is capped by the step's `rejection_capacity_kwh` and by the band
floor — this ledger cannot cool the cabin below `temperature_min_c`. Heat
above the ceiling that cannot be rejected is reported as unmet rejection.
The rejection machinery's electric draw is assumed to sit inside the
site's base electrical budget elsewhere; humidity and condensation stay
unmodeled. The Python API's optional `availability` sequence requires one
boolean per replayed interval and sets rejection capacity to zero during
an outage. The [maintenance-aware study](maintenance-spares.md#maintenance-aware-resource-replay)
supplies that sequence; omitting it preserves the standalone ledger.

## Agent-run results (30 synthetic days)

| Fixture | Band events | Final / min / max temperature |
| --- | --- | --- |
| Earth | none | steady 21 °C |
| Moon | first over-temperature at hour 144 (48 intervals) | final 45 °C |
| Mars | none; cools to the 18 °C floor and holds | final 18 °C |

The Earth fixture's sink exactly matches its generation, so temperature
holds. The lunar fixture's radiators reject less than the cabin
generates, so temperature rises without bound — this ledger has no other
sink. The Martian fixture rejects more than it generates and cools until
the band-floor rule throttles rejection, holding exactly 18 °C.

In the 30-day maintenance-aware Mars run without spare deliveries,
rejection service was lost for 57 intervals from hour 36 and the first
synthetic over-temperature occurred at hour 60. With deliveries there was
no service loss or over-temperature, and the ledger matched standalone.

Disabling Earth's rejection for the first day (`--interrupt 0 24`) peaks
at **26.3 °C**, above the 26 °C ceiling at hour 12, and leaves the cabin
**5.3 °C** warmer than baseline with **35.4 kWh** of unmet rejection.
Because the sink only matches generation, the one-day excess never
drains: the run settles at 26.3 °C with 0.6 kWh of unmet rejection in
every following interval. Recovery would need more rejection capacity or
lower generation; neither is modeled.

These are synthetic arithmetic results. No humidity, condensation,
equipment derating, thermal mass beyond the declared heat capacity, or
safe-occupancy temperature band is established. See the
[life-support scope statement](life-support-scope.md).
