# Frontier versus established evidence

**Status date: 2026-11-28**

This log separates reproduced software behavior from open modeling work and physical or biological claims. The observations below are agent-run software checks, not independent scientific or engineering review.

## Established software observations reproduced here

- `python3 -B -m unittest -v` completed with **27 passing tests**.
- All six original 30-day autonomy baseline summaries were regenerated and checked against their corresponding archived cycle-study cases.
- The cycle study produced **ten cases at both 30 and 365 simulated days**. Both regenerated JSON reports were byte-identical to the archived planning-packet reports.
- Focused checks reproduced delayed water-recovery and harvest credits, pending-resource distinctions between otherwise identical states, repeat classification, and opening-reserve sensitivity.
- Without shipments, the lunar water shortage moved from hour 168 to 324 with a full opening tank, and the Martian food shortage moved from hour 120 to 168 with a full opening pantry. The invented recurring-input cases had no modeled shortages under their stated assumptions.

These are reproducible observations about the checked-in deterministic software and synthetic fixtures. They do not make the fixtures measured or representative of a real site.

**Post-merge recheck (2026-11-27):** After merging `origin/main` at `33f3f67638c22c1148073f905e02ee048baa0b60`, the full suite expanded to **40 passing tests**, including all 27 above. The default 30- and 365-day studies retained identical non-`sha256` fields and all ten case payloads. Whole-file `cmp` now differs only because the reports record updated SHA-256 digests for `cycle_study.py` and `habitat.py`; both new digests were verified against the merged sources.

**Occupancy-subsystem modules (2026-11-27, agent-run):** Added `air.py`, `thermal.py` and `maintenance.py` with Earth/Moon/Mars fixtures, standard-library tests and docs. The full suite grew from 40 to 61 passing tests; CLI runs are byte-deterministic and each module emits both shipment modes. Recorded agent-run outcomes: without makeup oxygen the Earth and Moon atmosphere fixtures first breach their oxygen floor at hours 84 and 48, and the Mars fixture's stuck scrubber crosses its carbon-dioxide ceiling at hour 60 in both modes; the thermal fixtures hold 21 °C (Earth), pass the 26 °C ceiling at hour 144 (Moon) and cool to the 18 °C floor (Mars), with a one-day Earth rejection outage peaking at 26.3 °C; without spare-part deliveries the scrubber, treatment and rejection subsystems first lose service at hours 60, 72 and 36 in the Earth, Moon and Mars maintenance fixtures. All inputs are invented; the site-conditions page records the boundary assumptions, and the spacecraft variant is deferred.

**Maintenance-aware occupancy replay (2026-11-27, agent-run):** Applied the prepared continuation and ran:

```sh
python3 -B -m unittest
python3 -B occupancy_study.py examples/maintenance-profiles.json examples/atmosphere-profiles.json examples/thermal-profiles.json examples/wastewater-recycling.json --cycles 30
python3 -B farm_water.py examples/indoor-grow-aggregate.json examples/farm-water-handoff.json examples/wastewater-recycling.json --scenario moon-subsurface --days 30 --maintenance-profiles examples/maintenance-profiles.json --without-spare-deliveries
python3 -B -m unittest -v test_autonomy test_cycle_study
```

The full suite passed **69 tests**; the focused autonomy/cycle regressions
passed **11 tests**. The occupancy report contains six runs (three scenario
IDs times two spare-shipment modes), with 60 twelve-hour intervals and 720
hours in every ledger. With spares, all resource ledgers matched their
standalone results and no maintenance service was lost. Without spares,
Earth scrubber service began failing at hour 60 (55 intervals; first CO2
ceiling breach at hour 132), lunar treatment at hour 72 (54 intervals;
30 L rather than 354 L reclaimed), and Martian heat rejection at hour 36
(57 intervals; first temperature breach at hour 60). The farm replay
reduced lunar reclaimed production from 354 L to 30 L and eligible farm
receipts from 348 L to 30 L. Farm delivery and internal hydroponics remain
alternative recipients, and all subsystem electricity budgets remain
separate.

The occupancy report binds these exact source SHA-256 values:
`maintenance-profiles.json` `5b44f49be63ac31c4ae35ba1a42b4c9bd8a00b7dfd77c277484ba6755ef66aee`,
`atmosphere-profiles.json` `39324d20edfd92911bdeccd3e84b272a72e1bf3bc19de583de34ec4ba86d72c6`,
`thermal-profiles.json` `5218e4bdf1fa0a8ed60fc74c00b4542b54b65accdb66c5b781ff2dd21c1441ec`, and
`wastewater-recycling.json` `2d5699a1d3330d92466cdaf146fff9ae0e48ec047a25aad5134ebf6bfede0f6c`.
Two scratch runs of each candidate CLI were byte-identical; output SHA-256
was `143df82cc7b0d400b017f044bbcaca656148e1ee45bbb87eb9695905b20b7218`
for occupancy and `58679332471db7fb894367990688543d77fea71963e1ee2f92d287ab6a4e7c45`
for farm water.

Two runs each of `cycle_study.py --cycles 30`, `cycle_study.py --cycles
365`, and `autonomy.py examples/subsurface-profiles.json --cycles 30` were
also byte-identical (SHA-256 `c9a3221e54700b542f4ba892a9b9c0e80587853da63985c711cc6bc38a9d3846`,
`1391234976e2b506223c0a0052fd146f6f2608be6d45151ee1f17bfd903aaa44`, and
`9430871c68cf6be5551ba544ddc7a48f1bedcdbec33ea2e7397822230a86318e`). Both
cycle reports retained all ten cases and matched the archived reports after
excluding source-hash metadata; all six autonomy baseline summaries matched
their archived cycle cases. Current source hashes were independently
recomputed. The `habitat.py` hash changed to
`e10489dab0370709750b8d23279a8aa7558297b949d1787a4d6a445d123e7b0d`
when the optional service validator was added; no archived case payload
changed.

These are deterministic synthetic bookkeeping observations only. They do
not establish occupancy, full sustainability, a validated shared-site
resource ledger, measured reliability, safe temperatures or breathable air.
Spacecraft remains deferred.

## Frontier and open modeling work

- Assign explicit energy, labor, equipment, source, timing, loss, and unknown-value accounting to local water collection, treatment, agriculture, and harvest.
- The opt-in shared electricity bus now aggregates modeled subsystem demand traces under one invented generation/storage budget. Its generation, storage, thermal conversion, collection cost and priority order remain invented sensitivity inputs.
- Close resource balances over intervals and complete cycles, including waste, storage losses, growing inputs, and power interruptions without double-counting energy.
- Extend the new aggregate air, heat and maintenance ledgers with humidity, water-quality observations, measured failure and consumable data, and site-specific boundary time series; the current modules take invented schedules.
- Replace the common invented schedule with site-specific Earth, Moon, and Mars boundary conditions, provenance, extended interruptions, and uncertainty analysis.

## Not established: physical or biological claims

No result here establishes actual water availability or potability, crop productivity, nutritional adequacy, biological closure, component reliability, or human health outcomes. Dry-food mass and potential-harvest inputs are accounting quantities, not evidence of agricultural feasibility or an adequate diet.

**Passing resource ledgers do not establish sustainability, safe habitation, construction readiness, or physical or biological validation.** Atmospheric, thermal, nutritional, radiation, fire, structural, pressure, egress, rescue, maintenance, and replacement requirements remain open. Real habitat decisions require separately scoped engineering, scientific, medical, regulatory, and operational evidence.

## Log maintenance

**Update this log whenever evidence status changes.** Record the date, exact commands or evidence source, scope, and whether the result is a synthetic software rerun, independent review, or physical/biological observation; do not promote a software result into a real-world claim.

**Component-manifest import (2026-11-27, agent-run):** Added
`equipment_import.py`, an offline explicit-path comparison adapter for the
equipment repository's BUNKER-01 component manifest, plus an invented
miniature fixture. The full suite is 65 passing tests. An agent-run check
accepted the real export (30 components, 22 work packages, 8 fleet entries,
15 unknown-energy IDs) through an explicit path with a verified
`--expect-sha256` pin; pinned and unpinned runs differ only in the
verification field. The adapter deliberately emits no maintenance scenario.
The current real OCE export was regenerated into habitat-local scratch
without editing OCE and validated through an explicit path with SHA-256 pin
`e295a1fd6c7e1519a96bbef4bf86736b5f6d16b393f0f9151eaa8df93b44c736`;
two pinned imports were byte-identical and confirmed 30 components, 22 work
packages, 8 fleet entries and 15 unknown-energy IDs.


**Coordinated consumer increment (2026-11-28, agent-run):** Added explicit rural agriculture report/handoff v2 support without changing v1 fixture replay, and added strict one-time construction-resource arithmetic comparison with an invented miniature fixture. The site comparison accepts construction resources only with a matching SHA-256 pin and records them once, outside every site's recurring demand. Farm and internal hydroponic recipients remain alternatives.

The final full discovery command `python3 -B -m unittest` passed **86 tests**. Focused `python3 -B -m unittest -v test_construction_import test_indoor_import test_farm_water test_site_comparison` passed **32 tests**. Fresh producer artifacts were generated only under `/tmp`: rural report SHA-256 `8dacc6cab27189ecfac324c34d0cb638706b1752c35ca7e87acae60eff168685`, handoff SHA-256 `cef23782e8d8de52ccba512461f8f303c11bfe676fe4eb0068c6881a4b26ad32`, OCE construction-resource SHA-256 `412a6bea0ca27b56fb70c8e7e6d8c8e621f544dac57de5fdcc4b2a25cf694c95`, and component-manifest SHA-256 `e295a1fd6c7e1519a96bbef4bf86736b5f6d16b393f0f9151eaa8df93b44c736`. Standalone imports accepted these exact pins; OCE arithmetic reproduced 246 kWh modeled-only energy with 14 unknown work packages and one unknown fleet entry.

Repeated standalone v2 indoor, farm-water and construction imports and the fully integrated 30-day site comparison were byte-identical. Integrated output SHA-256 was `1c7cd1ff1f58bf9932464b02f6e8a1308de9b18e41495cd0418aa8e6a9d0fef4`; standalone output SHA-256 values were `5264d383359ce233cf1930115837b506a67769458f638c0d011ea50cfc5210b4` (indoor v2; supersedes pre-fix `604761e59f166611ff4977e1dfdcba76009a035e8758607a6009c9210eee23a4`), `1be9bbed2e82aa5fb55810e20c088a2413ad6fa27de57a3617fade691451ef13` (farm v2), and `30ab01c0ffa76b19e537f296f292f9d30aeb3707e910654dd84eccecf8cc56ef` (construction). The legacy v1 farm and occupancy replays remained byte-identical to pre-increment outputs (`c7fc81d5e3a93affd8ada8380f67181cdb321c2113c63207eb881bc73af2ffa0` and `143df82cc7b0d400b017f044bbcaca656148e1ee45bbb87eb9695905b20b7218`). The legacy 30-day cycle report retained archived SHA-256 `c9a3221e54700b542f4ba892a9b9c0e80587853da63985c711cc6bc38a9d3846`. Default site results retained every prior outcome after removing only the three additive construction-resource fields. All results remain synthetic software arithmetic; SHA-256 is pinning, not authenticity or engineering review.


**Shared-site electricity bus (2026-11-28, agent-run):** Added the opt-in
`shared_bus.py` dispatch model, `examples/shared-bus-profiles.json`, focused
tests and [shared-electricity.md](shared-electricity.md). The bus replays the
per-interval demand traces from the autonomy, atmosphere, wastewater and
heat-rejection ledgers under one invented generation/storage budget and a
declared priority order. The mapping uses the autonomy aggregate as the single
site base, adds the incremental scrubber and treatment energies, carves the
recycling base out as farm lighting, subtracts collection from the autonomy
aggregate, and adds an invented thermal-rejection conversion and a
maintenance/lift reserve. It records per-subsystem shedding, storage carryover
and an independent-budget comparison.

The full discovery command `python3 -B -m unittest` passed **102 tests**.
Focused `python3 -B -m unittest -v test_shared_bus test_site_comparison`
passed **17 tests**. The default 30-day site comparison without the flag was
byte-identical to the post-patch baseline (SHA-256
`d7b19acc9398bb675c3eccd6fac182cffa4085b83279fe2c7c1ad7f7a6023a22`). Two
30-day shared-bus runs were byte-identical with SHA-256
`a64ee659bfff39badc8acfc87d217b7f167ffe358ed7c0a7547015846c3f16b6`.

In that invented example, generation is 2,520 kWh on Earth and 2,160 kWh on
the Moon and Mars over 720 hours. Requested energy is 4,577.49, 4,220.85 and
4,544.08 kWh with spare deliveries enabled; served is 2,556, 2,196 and 2,196
kWh. Air scrubbing, water treatment and thermal rejection are fully served,
base autonomy is partly served, and farm lighting, collection and the
maintenance/lift reserve are fully shed after the base consumes the remaining
interval budget. These are synthetic dispatch results only: there is no
thermal bus coupling, reliability or protection physics, and no
sustainability, occupancy or power-availability claim. The site report keeps
`sustainability: not_assessed`.

**Multi-level construction, Silo-style scenario and support-interface export (2026-11-29, agent-run):** Added `multilevel_import.py`, a strict offline consumer for the `open-construction-equipment` multi-level construction-resource export, plus a newly invented miniature fixture. The adapter recomputes stacked geometry, excavation, concrete, lift-shaft and egress-stair volumes, per-level rows and level totals, the construction-energy subtotals and the separate vertical-transport allowance. It rejects habitability/release flags, level-count or arithmetic mismatches, unknown energy serialized as zero and unknown transport serialized as zero, lists unresolved gates without resolving them, and adds no recurring demand. The optional site-comparison flags are `--multilevel-construction` and `--expect-multilevel-sha256`, required together.

Added `examples/multilevel-bunker-profiles.json` and [multi-level-bunker.md](multi-level-bunker.md) for a three-level concept inspired by *Silo* fiction. The level labels are invented bookkeeping, not architecture. Earth, Moon and Mars remain the priority sites; a spaceship variant is deferred because no spacecraft, propulsion, radiation, microgravity or thermal-vacuum model exists. The combined replay uses the existing shared bus and the new adapter:

```sh
python3 -B site_comparison.py --days 30 \
  --shared-bus examples/multilevel-bunker-profiles.json \
  --multilevel-construction examples/multilevel-construction-resources.json \
  --expect-multilevel-sha256 SHA256_HEX
```

Added `site_comparison.py --support-interface-out PATH`, which writes one bounded, exclusive `synthetic-habitat-support-interface-input/1` document. The support fields are derived from the conservative no-spare-deliveries occupancy run and the no-deliveries autonomy run: `service_fraction` is one minus the crossed atmosphere/thermal/maintenance channel fraction; `shortfall_ratio` is the fraction of energy/water/food ledgers with positive unmet; `reserve_crossing` records an autonomy shortfall; and the three crossing flags record subsystem service loss and threshold crossings. The derivation is documented in [model.md](model.md#synthetic-support-interface-export-opt-in).

The full discovery command `python3 -B -m unittest` passed **117 tests**. Focused `python3 -B -m unittest -v test_multilevel_import test_site_comparison test_shared_bus` passed **32 tests**. The default 30-day site comparison remained byte-identical at SHA-256 `d7b19acc9398bb675c3eccd6fac182cffa4085b83279fe2c7c1ad7f7a6023a22`; the collection run remained `b735a2ba78f3980db2193a302210e5cc0961c8b5391d08c7e0904930022b1dbe`; the existing shared-bus run remained `a64ee659bfff39badc8acfc87d217b7f167ffe358ed7c0a7547015846c3f16b6`. The combined multi-level + shared-bus run was deterministic at `bcd4bf5bc7afe26aec20b4e2607d37d5940445bf510f0c8cdf1b97d2f051a7a4`.

The real sibling OCE multi-level export was read only through its explicit path and verified at SHA-256 `22771174f8ef9579cba1342fef72c12320a517ddf0de2d28fc430d0bf0eaacfc`. It reproduced 3 levels, 56.8695 m³ gross concrete, 12 kWh modeled-only vertical transport, 246 kWh modeled-only construction energy, 14 unknown work packages, one unknown fleet entry and 15 unresolved gates. The miniature adapter report was deterministic at `d3276d3573d3936d3bad12982ab1904ba577418c29de8a97886e7eb846f6abea`; the real-export adapter report was `77c702dc80c2f69e9c36e055eb3dd0fbe7a15235889c4e28d52e0b16f3de02bf`.

The support-interface export was accepted by the artificial-womb consumer in a read-only sibling run. The exported input SHA-256 was `73837c5223455ddabe10d529d04e39c3eeaa98e4da652424ea1613ba56c67ba3`; the consumer receipt SHA-256 was `1bf3aeedf60c09baefd55236e9af0408f53555e815ec64978ca8dab47a1f09fe`. These are synthetic bookkeeping results only. The multi-level quantities do not authorize occupancy or become habitat operating demand, the shared bus has no thermal or reliability coupling, and full sustainability, safe habitation and life-support closure remain unassessed.

**Independent-budget and revision-label review fixes (2026-11-29, agent-run):** The shared-bus comparison now keeps the raw standalone `independent_*` values but adds deduplicated `deduplicated_*` per-category values and top-level `independent_budget` totals. The carved farm-lighting demand and its served energy are removed from the base-autonomy independent totals, so the comparison uses one non-overlapping demand set and does not count a farm shortfall twice. `raw_requested_kwh`, `raw_served_kwh` and `raw_unserved_kwh` preserve the overlapping provenance values. The shared-profile reader now rejects symlinks and special files with an `lstat`/`O_NOFOLLOW`/`fstat` regular-file check before the bounded JSON read. The multi-level report marks `planRevision` and `sources[].revision` as producer labels: with a matching full-file pin the report records `revision_verification.status = "label_only"`, and without a pin it records `not_performed`; a changed revision label is rejected by a pin computed from the original bytes. The full suite passed **123 tests**; focused `test_multilevel_import test_site_comparison test_shared_bus` passed **38 tests**. The default 30-day comparison stayed at `d7b19acc9398bb675c3eccd6fac182cffa4085b83279fe2c7c1ad7f7a6023a22`, the collection run stayed at `b735a2ba78f3980db2193a302210e5cc0961c8b5391d08c7e0904930022b1dbe`, and the support-interface input stayed at `73837c5223455ddabe10d529d04e39c3eeaa98e4da652424ea1613ba56c67ba3`. The shared-bus run is now `da0ab712f7068dce6d51aafe300eb698e518ea5c5ff3800309a4e6ab51e341aa`; the combined fixture run is `88e4825be4f4c9c0917546cab1c66b63451431b993f530640848718c8923188e`; the combined real-OCE run is `710e360285f3295e197124e311a09cc421767504846e06c994e08d0a28de6a9f`; the standalone fixture and real-OCE multi-level reports are `2edbda57a1ebc0dac5e9417e076b864b053692356be6c0e988d0548aae7b8909` and `65fd6f897e97db05dc63734c48a01316ebb0c64e759e674e1ea7d6f3d5de8a51`. These remain synthetic bookkeeping results, not sustainability, occupancy, construction-readiness or physical-validation evidence.
