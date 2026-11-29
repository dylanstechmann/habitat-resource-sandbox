# Site conditions and boundary provenance

The atmosphere, heat-rejection and maintenance fixtures share one
invented 24-hour operating cycle and settings block. Their per-site
differences live entirely in the step schedules. This page records, per
site, what each boundary condition is and what evidence would be
required to replace it.

| Boundary | Earth | Moon | Mars | Spacecraft (deferred) |
| --- | --- | --- | --- | --- |
| Electricity source | 11 kWh solar per lit interval | 10 kWh solar plus 0.5 kWh other per interval | 7.5/1 kWh solar plus 0.5 kWh other | array output per transit; not modeled |
| Scrubber availability | assumed available | assumed available | assumed unavailable from the first interval (maintenance backlog) | assumed available; not modeled |
| Heat sink | subsurface conduction matching generation | radiators sized below generation | sink above generation, cooling to the band floor | radiators facing deep space; deferred |
| Crew | 24 person-hours per interval | 30 person-hours per interval | 24 person-hours per interval | not modeled |
| Makeup oxygen | 0.7 kg per interval | 0.8 kg per interval | 0.45 kg per interval | tanked reserve; not modeled |
| Spares shipments | declared per step | declared per step | declared per step | resupply at docking; not modeled |

Every value is invented for arithmetic comparison, not a measured site.
Real site work needs, per site: measured illumination or generation time
series; sink characterization (rock conduction on Earth, radiator sizing
and dust on the Moon and Mars); groundwater or ice availability;
dust-storm and eclipse schedules; and resupply windows — each recorded
with provenance and uncertainty rather than a single number.

The spacecraft variant is deliberately deferred. A `ship-deep-space`
thermal fixture would differ only in its sink assumptions (radiators
facing deep space, no conduction term), and atmosphere and maintenance
ship fixtures would need tanked-reserve and resupply-docking inputs that
no current module models. Earth, Moon and Mars remain the priority.
