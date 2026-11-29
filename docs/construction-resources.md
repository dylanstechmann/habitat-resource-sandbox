# One-time construction resources

## Consumer boundary

`construction_import.py` compares a synthetic BUNKER-01 construction-resource export without creating a habitat scenario. The export contains one-time geometric stocks (m, m² and m³) and a modeled-only construction electricity subtotal (kWh). These are not recurring habitat electricity, water, food or gas flows. `site_comparison.py` therefore places one optional `construction_resources` report beside `construction_inventory`; it never adds construction energy to a site's daily demand or repeats it per planet.

Construction remains synthetic, nonhabitable, blocked and unapproved. The importer requires `constructionAuthorized`, `physicalValidationPerformed` and `habitatDailyOperatingDemandIncluded` to be false, retains unresolved human gates, and makes no safe-habitation, construction-readiness or validated-life-support claim. Spacecraft integration and integration of the one-time construction energy into recurring or shared electricity remain open.

## Strict offline comparison

```sh
python3 -B construction_import.py examples/construction-resources.json   --expect-sha256 SHA256_HEX
python3 -B site_comparison.py   --construction-resources /explicit/path/construction-resources.json   --expect-construction-sha256 SHA256_HEX
```

The input must be an explicit regular local file, at most 4 MiB. Symlinks, special files, duplicate JSON keys, non-finite numbers, unknown/missing fields, wrong types and unsupported scope/status values fail closed. The expected SHA-256 is checked before JSON schema interpretation. The path and pin must be supplied together at the site-comparison CLI.

The adapter independently recomputes external geometry, excavation, enclosure displacement, concrete, backfill/spoil, mathematical soil deficit/excess and waterproofing from `quantityInputs`. It also reconciles each construction-energy assumption to work-package and fleet subtotals, both of those subtotals to `modeledOnlySubtotal_kWh`, and all modeled/unknown ID lists and counts. Sums use `math.fsum`; comparisons use `math.isclose(rel_tol=1e-9, abs_tol=1e-8)` for serialized decimal arithmetic. A reported subtotal covers modeled rows only and is not total project energy.

`examples/construction-resources.json` is a newly invented miniature consumer fixture, not a copy of the full OCE export.

## Multi-level extension

`multilevel_import.py` applies the same one-time-stock boundary to the
producer's `SYNTHETIC_MULTILEVEL_CONSTRUCTION_RESOURCE_EXPORT`. It recomputes
stacked geometry, excavation, concrete, lift-shaft and egress-stair volumes,
per-level rows and level totals, then reconciles the construction-energy
subtotals and the separate vertical-transport allowance.

```sh
python3 -B multilevel_import.py examples/multilevel-construction-resources.json
python3 -B multilevel_import.py \
  /workspace/open-construction-equipment/builds/bunker01/construction-resources-multilevel.json \
  --expect-sha256 22771174f8ef9579cba1342fef72c12320a517ddf0de2d28fc430d0bf0eaacfc
python3 -B site_comparison.py \
  --multilevel-construction examples/multilevel-construction-resources.json \
  --expect-multilevel-sha256 SHA256_HEX
```

The adapter requires `habitable: false`, `nonHabitable: true` and
`constructionBlocked: true`, retains unresolved gates and preserves unknown
energy as `null`. A modeled vertical-transport total must equal the declared
per-level value times the served-level count, and it remains outside the
construction-energy package/fleet subtotal. Multi-level quantities do not
authorize occupancy, do not become habitat operating demand and do not make
the concept habitable. The [multi-level concept study](multi-level-bunker.md)
describes the Silo-inspired three-level exercise and its combined shared-bus
replay.

`planRevision` and the `sources[].revision` values are producer-declared
labels, not recomputed hashes. The verified binding is the optional
full-file SHA-256 pin (`--expect-sha256`). With a matching pin the report
marks revision verification `label_only` and records the pin as the binding;
without a pin it marks revision verification `not_performed`. A consistently
changed revision label without a pin passes schema and internal-agreement
validation but changes the file bytes and is rejected by a pin computed from
the original file.

## uniStem learning exercise: stocks, flows, unknowns and pins

1. **Separate stocks from flows.** Change one internal dimension in a scratch copy and predict which one-time volumes and areas change. Run the adapter and explain why no site's recurring operating demand should change.
2. **Distinguish unknown from zero.** Replace an unknown row's `null` energy with `0`. The adapter must reject it. A zero would falsely claim that the work needs no energy; `null` instead says that its energy has not been modeled. The modeled subtotal remains a lower-coverage arithmetic result, not a complete estimate.
3. **Pin bytes, not trust.** Compute the fixture's SHA-256, run with the correct pin, then change whitespace in a scratch copy and rerun with the old pin. The digest mismatch detects changed bytes before interpretation. Then change only `planRevision` and its matching source revision: without a pin the adapter accepts the label as producer-declared, while the original pin still rejects the changed bytes. SHA-256 is change pinning only: it proves neither authenticity nor engineering review.

These exercises assess only deterministic software arithmetic and accounting boundaries. They do not authorize construction or establish habitability, sustainability or physical validation.
