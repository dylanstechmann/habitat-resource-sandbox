#!/usr/bin/env python3
"""Zero-dependency offline bundle & GitHub Pages workflow verifier for Habitat Resource Sandbox."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any

ROOT = Path(__file__).resolve().parent.parent

EXTERNAL_URL_ATTR_RE = re.compile(
    r"""<(?:script|link|img|iframe)[^>]+(?:src|href)\s*=\s*["'](https?://|//)([^"']+)["']""",
    re.IGNORECASE,
)
CSS_EXTERNAL_URL_RE = re.compile(
    r"""(?:url\(\s*["']?|@import\s+["']?)(https?://|//)""",
    re.IGNORECASE,
)
LOCAL_ASSET_ATTR_RE = re.compile(
    r"""<(?:script|link|img)[^>]+(?:src|href)\s*=\s*["']([^"']+)["']""",
    re.IGNORECASE,
)
HOST_PATH_RE = re.compile(
    r"""(?:/workspace/|/home/[A-Za-z0-9_.-]+/|[A-Za-z]:\\Users\\|/Users/[A-Za-z0-9_.-]+/)"""
)
USES_ACTION_RE = re.compile(r"""^\s*(?:-\s*)?uses:\s*([^\s#]+)""", re.MULTILINE)
SHA_PIN_RE = re.compile(r"""^[^@]+@[0-9a-f]{40}$""")


def _loads_strict_json(raw: str, *, source: str) -> Any:
    def _reject(val: str) -> Any:
        raise ValueError(f"{source}: forbidden JSON constant {val!r}")

    return json.loads(raw, parse_constant=_reject)


def _check_no_host_paths(obj: Any, *, source: str) -> None:
    text = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)
    hit = HOST_PATH_RE.search(text)
    if hit:
        raise ValueError(f"{source}: leaked host path fragment {hit.group(0)!r}")


def verify_workflow_sha_pinning(workflow_paths: list[Path]) -> list[str]:
    checked: list[str] = []
    for wf in workflow_paths:
        if not wf.is_file():
            raise FileNotFoundError(f"Missing required workflow file: {wf}")
        text = wf.read_text(encoding="utf-8")
        matches = USES_ACTION_RE.findall(text)
        if not matches:
            raise ValueError(f"{wf.name}: no 'uses:' actions found")
        for ref in matches:
            if ref.startswith("./"):
                continue
            if not SHA_PIN_RE.match(ref):
                raise ValueError(f"{wf.name}: GitHub Action {ref!r} is not pinned to a 40-char commit SHA")
            checked.append(f"{wf.name}:{ref}")
    return checked


def verify_web_bundle(
    *,
    root: Path | None = None,
    site_dir: Path | None = None,
    strict_assets: bool = False,
    check_workflows: bool = True,
) -> dict[str, Any]:
    base_root = root or ROOT
    sdir = site_dir or (base_root / "web")

    index_path = sdir / "index.html"
    data_path = sdir / "explorer-data.json"
    nojekyll_path = sdir / ".nojekyll"

    for req in (index_path, data_path):
        if not req.is_file() or req.stat().st_size == 0:
            raise FileNotFoundError(f"Missing or empty required static web file: {req}")
    if not nojekyll_path.is_file():
        raise FileNotFoundError(f"Missing required GitHub Pages marker: {nojekyll_path}")

    # 1. Inspect index.html for zero external CDN URLs, zero host paths, valid local refs
    html = index_path.read_text(encoding="utf-8")
    ext_hits = EXTERNAL_URL_ATTR_RE.findall(html)
    if ext_hits:
        raise ValueError(f"index.html contains forbidden external asset URLs: {ext_hits[:3]}")
    css_ext_hits = CSS_EXTERNAL_URL_RE.findall(html)
    if css_ext_hits:
        raise ValueError(f"index.html contains forbidden external CSS URLs: {css_ext_hits[:3]}")
    _check_no_host_paths(html, source="web/index.html")

    sdir_resolved = sdir.resolve()
    for ref in LOCAL_ASSET_ATTR_RE.findall(html):
        if not ref or ref.startswith(("#", "mailto:")) or "${" in ref:
            continue
        if ref.lower().startswith(("javascript:", "vbscript:")):
            raise ValueError(f"index.html contains forbidden URI scheme: {ref!r}")
        if ref.lower().startswith("data:"):
            if ref.strip() == "data:,":
                continue
            raise ValueError(f"index.html contains disallowed data URI: {ref[:40]!r}")
        clean_ref = ref.split("?", 1)[0].split("#", 1)[0]
        if not clean_ref:
            continue
        target = (sdir_resolved / clean_ref).resolve()
        if not target.is_relative_to(sdir_resolved) or not target.is_file():
            raise FileNotFoundError(f"index.html references missing or out-of-root local file: {ref!r}")

    # 2. Validate explorer-data.json honesty boundaries & completeness
    data = _loads_strict_json(data_path.read_text(encoding="utf-8"), source="explorer-data.json")
    _check_no_host_paths(data, source="explorer-data.json")

    if data.get("sustainability") != "not_assessed":
        raise ValueError(f"sustainability must remain 'not_assessed', got {data.get('sustainability')!r}")
    if data.get("habitability_assessed") is not False:
        raise ValueError("habitability_assessed must remain False")
    if data.get("physical_operation_authorized") is not False:
        raise ValueError("physical_operation_authorized must remain False")
    if data.get("construction_blocked") is not True:
        raise ValueError("construction_blocked must remain True")
    if int(data.get("bunker_gates_resolved", -1)) != 0 or int(data.get("bunker_gates_unresolved", -1)) != 15:
        raise ValueError("BG-001..015 must remain 0/15 unresolved")

    wt = data.get("walkthrough") or {}
    if len(wt.get("sites", [])) != 7 or len(wt.get("zones", [])) != 10:
        raise ValueError("Expected 7 modeled sites and 10 radial zones in walkthrough")
    deferred = [d.get("site_id") if isinstance(d, dict) else d for d in wt.get("deferred_sites", [])]
    if "deep-space-ship" not in deferred:
        raise ValueError("deep-space-ship must remain explicitly deferred")

    pyro = data.get("pyrolysis_bosch_trade") or {}
    if len(pyro.get("regimes", [])) != 6:
        raise ValueError(f"Expected 6 O2 pyrolysis/Bosch regimes, got {len(pyro.get('regimes', []))}")

    tbus = data.get("transient_bus_study") or {}
    if len(tbus.get("sites", [])) != 2:
        raise ValueError(f"Expected 2 transient bus sites (Moon/Mars), got {len(tbus.get('sites', []))}")

    h24 = data.get("habitat_24h") or {}
    if len(h24.get("scenarios", [])) != 4:
        raise ValueError(f"Expected 4 habitat.py 24h scenarios, got {len(h24.get('scenarios', []))}")

    # 3. Verify staged single-threaded Godot WASM bundle when strict_assets is set
    wt_dir = sdir / "walkthrough"
    godot_verified = False
    if strict_assets:
        for req in ("index.html", "index.js", "index.wasm", "index.pck", "index.png"):
            p = wt_dir / req
            if not p.is_file() or p.stat().st_size == 0:
                raise FileNotFoundError(f"Strict check failed: missing or empty Godot export file {p}")
        workers = list(wt_dir.glob("*.worker.js"))
        if workers:
            raise ValueError(f"Unexpected .worker.js in single-threaded Godot export: {[w.name for w in workers]}")
        wt_html = (wt_dir / "index.html").read_text(encoding="utf-8")
        if "GODOT_THREADS_ENABLED = false" not in wt_html:
            raise ValueError("Godot walkthrough/index.html must keep GODOT_THREADS_ENABLED = false for plain-HTTP GitHub Pages")
        godot_verified = True

    pinned_actions: list[str] = []
    if check_workflows:
        wf_dir = base_root / ".github" / "workflows"
        pinned_actions = verify_workflow_sha_pinning([wf_dir / "pages-web-explorer.yml"])

    return {
        "status": "verified",
        "strict_assets": bool(strict_assets),
        "sites": len(wt["sites"]),
        "zones": len(wt["zones"]),
        "pyrolysis_regimes": len(pyro["regimes"]),
        "transient_bus_sites": len(tbus["sites"]),
        "scenarios_24h": len(h24["scenarios"]),
        "godot_st_verified": godot_verified,
        "pinned_workflow_actions": len(pinned_actions),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify Habitat Resource Sandbox static web explorer bundle.")
    parser.add_argument("--site-dir", type=Path, default=None, help="Directory to verify (default: <repo>/web)")
    parser.add_argument(
        "--strict-assets",
        action="store_true",
        help="Require staged single-threaded Godot 4.7.2 WebAssembly bundle under <site-dir>/walkthrough/.",
    )
    parser.add_argument("--skip-workflows", action="store_true", help="Skip GitHub Actions SHA-pinning check.")
    args = parser.parse_args(argv)
    res = verify_web_bundle(
        root=ROOT,
        site_dir=args.site_dir,
        strict_assets=args.strict_assets,
        check_workflows=not args.skip_workflows,
    )
    print(
        f"[verify_web_bundle] status={res['status']} strict={res['strict_assets']} "
        f"sites={res['sites']} zones={res['zones']} pyro={res['pyrolysis_regimes']} "
        f"tbus={res['transient_bus_sites']} h24={res['scenarios_24h']} "
        f"godot_st={res['godot_st_verified']} pinned_actions={res['pinned_workflow_actions']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
