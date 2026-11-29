# Multi-level bunker concept (synthetic)

This page describes an AI-assisted hobby exercise, not a habitat design. It
combines two independent synthetic pieces already in the repository:

- a three-level stacked construction-resource export from
  `open-construction-equipment` (one-time quantities and a separate
  vertical-transport allowance), and
- the opt-in shared electricity bus (`shared_bus.py`) that replays existing
  subsystem demand traces under one invented generation/storage budget.

The concept is inspired by the vertical-habitat premise of the TV show
*Silo*. The show is fiction. Nothing here is a recommendation, a construction
release, an occupancy authorization or evidence that a multi-level habitat
could be made sustainable.

## Invented level zoning

The three levels are **illustrative bookkeeping labels only**:

| Level | Invented label | What the label is not |
| --- | --- | --- |
| 1 | farm and lighting | Not a crop plan, lighting design, thermal model or food-closure analysis. |
| 2 | life-support and machinery | Not an ECLSS design, machinery layout, maintenance plan or reliability model. |
| 3 | reserves and storage | Not a stockpile design, logistics plan, radiation shield or emergency reserve analysis. |

The zoning does not change any ledger arithmetic. It is a reading aid for the
exercise. The construction adapter still sees one stacked envelope with
stacked slabs, shells, a lift shaft and an egress stair. It does not allocate
quantities, energy, water, food or maintenance to a named level, and the
shared bus does not know that levels exist. Any statement that level 1
"produces food" or level 2 "closes life support" would be invented
bookkeeping, not a modeled result.

## Earth, Moon and Mars first; spaceship deferred

The exercise keeps the repository's existing Earth, Moon and Mars site IDs.
Those are synthetic site labels with invented boundary conditions, not real
locations or resource assessments.

A spaceship variant is deliberately deferred:

- the repository has no spacecraft mass, propulsion, radiation, microgravity,
  attitude, thermal-vacuum or docking model;
- the shared bus has no closed-loop life-support physics, so a spacecraft
  label would add fiction without adding a testable consumer contract;
- importing a spacecraft profile would imply integration and operational
  evidence that does not exist here.

The Earth/Moon/Mars comparison is already enough to exercise the adapter,
the shared bus and the support-interface export without inventing another
boundary model.

## Multi-level construction adapter

`multilevel_import.py` consumes one explicit regular local JSON file and
requires the producer's `SYNTHETIC_MULTILEVEL_CONSTRUCTION_RESOURCE_EXPORT`
identity. It independently recomputes:

- the stacked external envelope, excavation prism, enclosure displacement,
  drainage, backfill and waterproofing areas;
- stacked floor slabs, wall shells, lift-shaft wall segments, egress-stair
  flights and landings, circulation concrete, gross concrete and the
  theoretical waste-adjusted volume;
- every per-level concrete row and the level totals;
- the construction-energy package/fleet subtotals, modeled-only subtotal,
  modeled/unknown ID lists and unknown counts;
- the separate vertical-transport allowance and its exclusion from the
  construction-energy subtotal.

It rejects unknown or missing fields, duplicate JSON keys, non-finite values,
wrong scope/status constants, `habitable: true`, `nonHabitable: false`,
`constructionBlocked: false`, mismatched level counts, tampered per-level
rows, tampered totals, unknown energy serialized as zero and a vertical
transport total that does not equal the declared per-level value multiplied
by the served-level count. Unresolved human gates are listed and never
resolved. The report keeps `sustainability: not_assessed`.

`planRevision` and the `sources[].revision` values are producer-declared
labels. The adapter checks their shape and their internal agreement, but it
does not recompute them and does not treat them as verified content hashes.
The verified binding is the optional full-file SHA-256 pin
(`--expect-sha256`). When a pin is supplied and matches, the report records
`revision_verification.status = "label_only"` with
`verified_binding = "full_file_sha256"`; when no pin is supplied, it records
`status = "not_performed"`. A consistently changed revision label therefore
passes schema and internal-agreement validation without a pin, but it changes
the file bytes and is rejected by a pin computed from the original file.

`examples/multilevel-construction-resources.json` is a newly invented
miniature consumer fixture. It is not a copy of the full OCE export. The
real sibling export can be checked explicitly:

```sh
python3 -B multilevel_import.py \
  /workspace/open-construction-equipment/builds/bunker01/construction-resources-multilevel.json \
  --expect-sha256 22771174f8ef9579cba1342fef72c12320a517ddf0de2d28fc430d0bf0eaacfc
```

That agent-run check reproduced 3 levels, 56.8695 m³ gross concrete,
12 kWh modeled-only vertical transport, 246 kWh modeled-only construction
energy, 14 unknown work packages, one unknown fleet entry and 15 unresolved
gates. The SHA-256 pin proves byte identity only; it is not engineering
review, construction authorization or physical validation.

## Shared-bus coupling and non-coupling

`examples/multilevel-bunker-profiles.json` is a valid
`synthetic-shared-electricity-bus-profiles/1` file for the combined replay.
The lift reserve remains the existing `maintenance_lift` bus category; no new
bus category was added.

```sh
python3 -B site_comparison.py \
  --shared-bus examples/multilevel-bunker-profiles.json \
  --multilevel-construction examples/multilevel-construction-resources.json \
  --expect-multilevel-sha256 SHA256_HEX
```

What the combined replay couples:

- the electricity demands already computed by the autonomy, atmosphere,
  wastewater, heat-rejection and farm ledgers, dispatched in one declared
  priority order over one invented generation/storage budget;
- the profile's invented `maintenance_lift_kw` reserve, which stands in for a
  vertical-transport/lift allowance but is not derived from the construction
  export's vertical-transport energy.

What it does **not** couple:

- no thermal bus: heat rejection is still an exogenous electricity demand
  through an invented kWh-per-kWh factor; there is no heat-to-electricity
  feedback or temperature-dependent generation/storage;
- no reliability physics: no failure probabilities, common-cause events,
  redundancy, protection, islanding, black-start, distribution losses,
  voltage/frequency dynamics, storage efficiency or degradation;
- no construction-to-operation link: the multilevel quantities and
  vertical-transport allowance are one-time stocks/allowances, not recurring
  habitat operating demand, and they are not added to any site's daily load;
- no occupancy, safe-habitation, life-support or sustainability conclusion.

In the bundled miniature combined run (30 synthetic days), generation is
2,880 kWh on Earth and 2,160 kWh on the Moon and Mars. Requested energy is
4,649.49, 4,292.85 and 4,616.08 kWh with spare deliveries enabled; served is
2,928, 2,208 and 2,208 kWh. Air scrubbing, water treatment and thermal
rejection are served first, base autonomy is partly served, and farm
lighting, collection and the 216 kWh maintenance/lift request are largely
shed. Those numbers are deterministic synthetic dispatch results, not an
energy availability assessment.

The exact combined replay SHA-256 with the miniature fixture is
`88e4825be4f4c9c0917546cab1c66b63451431b993f530640848718c8923188e`.
With the real OCE export and its pin, the combined replay SHA-256 is
`710e360285f3295e197124e311a09cc421767504846e06c994e08d0a28de6a9f`.

## Reproduce and test

```sh
python3 -B -m unittest -v test_multilevel_import test_site_comparison
python3 -B -m unittest -v
```

The default 30-day site comparison without any new flag remains byte-identical
to SHA-256
`d7b19acc9398bb675c3eccd6fac182cffa4085b83279fe2c7c1ad7f7a6023a22`.
The multi-level and shared-bus flags are opt-in. The report keeps
`sustainability: not_assessed`.

## Boundaries

- This is a personal hobby/learning prototype with visible AI assistance.
- The level names are fiction-inspired bookkeeping, not architecture.
- The construction export is synthetic, blocked, nonhabitable and
  unapproved; it is not a construction-ready design.
- The shared bus is an invented dispatch sensitivity, not a power-system or
  reliability study.
- Full sustainability, occupancy safety, life-support closure, egress,
  structural adequacy, radiation protection and emergency response remain
  unassessed.
