# Browser 3D Walkthrough (Godot 4.7.2 WebAssembly)

> **AI-assisted personal hobby and learning prototype.** The 3D walkthrough
> renders synthetic, illustrative `settlement-002` outputs and a non-metric
> cutaway diorama of the `BUNKER-01` miniature consumer fixture.
> `BG-001..015` remain **UNRESOLVED** (`0/15`), `sustainability` remains
> **`not_assessed`**, and integrated `deep-space-ship` remains **deferred**.
> Nothing in this walkthrough claims physical, habitation, life-support,
> clinical, biological, agronomic, fabrication, or construction readiness.

## Overview

`godot/` is a pure-text Godot `4.7.2-stable` project targeting the
`gl_compatibility` (WebGL 2.0) renderer and single-threaded WebAssembly
(`variant/thread_support=false`) so exported static files boot directly over
plain HTTP (including GitHub Pages) without requiring `COOP`/`COEP` isolation
headers.

The 3D scene reads a single deterministic JSON bundle,
[`godot/data/walkthrough-scene.json`](../godot/data/walkthrough-scene.json),
generated from frozen `settlement-002` and `multilevel-construction-resources.json`
inputs by [`godot_export.py`](../godot_export.py).

## What the 3D Scene Represents

1. **Central 3-Level Cutaway Bunker Core (Non-Metric Miniature Diorama):**
   - Stacked illustrative bookkeeping tiers from
     [the multi-level bunker study](multi-level-bunker.md):
     1. `farm and lighting` (not a crop plan, lighting design, thermal model, or food-closure analysis)
     2. `life-support and machinery` (not an ECLSS design, machinery layout, maintenance plan, or reliability model)
     3. `reserves and storage` (not a stockpile design, logistics plan, radiation shield, or emergency reserve analysis)
   - Includes a vertical lift shaft, egress stair steps, and a persistent
     metadata popover (`M`) showing the miniature `2.0 m x 1.5 m x 1.8 m`
     arithmetic fixture, `habitable=false`, `construction_blocked=true`, and
     all 15 `UNRESOLVED` human authority gates (`BG-001..015`).
2. **10 Radial Zone Bays (Deterministic Radial Coordinates):**
   - `life-support`, `farm`, `fabrication-yard`, `robotics-bay`, `drone-ops`,
     `bio-lab`, `gene-editing-evidence`, `medical-research`,
     `neonatal-support-research`, and `training-center`.
   - Status bezels and labels update dynamically per site (`surplus`,
     `deficit_or_limited`, `evidence_only`, `not_applicable`).
3. **7-Site Switcher + Deferred `deep-space-ship`:**
   - Priority sites: `earth-subsurface`, `moon-subsurface`, `mars-subsurface`.
   - Comparative sites: `earth-underwater`, `orbital-station`,
     `satellite-platform`, `sky-island`.
   - `deep-space-ship` appears as a disabled deferred indicator referencing
     [`examples/spaceship-concept-boundary.json`](../examples/spaceship-concept-boundary.json).

## Controls & Inspection Bridge

- **`1`–`7` or Site dropdown:** Switch among the 7 modeled sites (updates sky,
  fog, lighting, 9-resource net balance table, and zone statuses).
- **Click bay (3D) or Left Panel button:** Select a zone and inspect its
  applicability, repos, supplied/demanded resources, and cross-zone services.
- **Left-drag / Wheel (Orbit mode, default):** Orbit camera and zoom around
  the diorama (`Shift+Drag` or right/middle-drag to pan).
- **`Tab`:** Toggle between **Orbit** and **Walk** mode (`WASD` / arrow keys
  move along the exterior plaza deck and radial walkways with bounds clamping;
  drag to look).
- **`R`:** Reset camera position and orientation.
- **`M`:** Toggle the `BUNKER-01` miniature fixture & gate status popover.
- **Web Bridge (`window.__HABITAT_WALKTHROUGH__`):** When running in a browser
  (`OS.has_feature("web")`), exposes state (`ready`, `activeSite`,
  `selectedZone`, `cameraMode`, `siteCount`, `zoneCount`, `deferredSites`) and
  helpers (`selectSite`, `selectZone`, `setCameraMode`, `resetView`,
  `toggleMetadata`).

## Local Verification, Download & Export

Offline unit tests and JSON checks require only Python's standard library:

```sh
python3 -B godot_export.py --check
python3 -B -m unittest discover -v
bash tools/install_godot.sh --dry-run
```

To download the pinned `4.7.2-stable` Linux editor and extract only the
`web_nothreads` export templates (verifying exact SHA-256 digests from
[`godot/tools.lock.json`](../godot/tools.lock.json) and pruning the raw `.tpz`
to save disk space), export to `builds/godot-web/`, and run headless Chromium
WebGL2 verification over plain HTTP:

```sh
bash tools/install_godot.sh
bash tools/export_web.sh
node tools/verify_godot_web.cjs --dist builds/godot-web --shots-dir /tmp/godot-shots
```
