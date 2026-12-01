"""Tests for settlement-003 operations & longevity contract, validator, and habitat emitter."""

from __future__ import annotations

import copy
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import settlement_operations as ops

REPO_ROOT = Path(__file__).resolve().parent
BASE_SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-002" / "scenario.json"
BASE_BALANCE_PATH = REPO_ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-003" / "scenario.json"
HABITAT_CONTRIB_PATH = (
    REPO_ROOT / "examples" / "settlement-003" / "contributions" / "habitat-resource-sandbox.json"
)

PINNED_SCENARIO_SHA256 = "c5ec0463af9f6ed752ff8cb39713ca837bd8c80b98f7d0114fa46f3c4c8219c6"
PINNED_SCENARIO_BYTES = 11221
PINNED_HABITAT_SHA256 = "e1995eae0262c9ad4d633e68af816b200ccbd68abfb4661f55ba6e3eb1802ef1"
PINNED_HABITAT_BYTES = 15406


def _sample_link(repo: str = "habitat-resource-sandbox") -> dict[str, object]:
    return {
        "link_id": f"{repo}:sample-link",
        "hallmarks": ["cellular_senescence", "mitochondrial_dysfunction"],
        "approach": "in_vitro_models",
        "evidence_level": "synthetic_fixture",
        "description": "Synthetic illustrative link for validator unit tests.",
        "source_ref": "air.py",
    }


class SettlementOperationsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario, cls.scenario_sha = ops.load_scenario(SCENARIO_PATH)
        cls.habitat_contrib, cls.habitat_raw = ops.load_strict_json(HABITAT_CONTRIB_PATH)

    def test_scenario_pin_reemit_and_vocab_counts(self) -> None:
        raw = SCENARIO_PATH.read_bytes()
        self.assertEqual(len(raw), PINNED_SCENARIO_BYTES)
        self.assertEqual(ops.sha256_bytes(raw), PINNED_SCENARIO_SHA256)
        rebuilt = ops.build_scenario(BASE_SCENARIO_PATH)
        self.assertEqual(ops.canonical_json_bytes(rebuilt), raw)
        self.assertEqual(ops.validate_scenario(rebuilt), [])

        self.assertEqual(self.scenario["schema"], ops.SCENARIO_SCHEMA)
        self.assertEqual(self.scenario["scenario_id"], "settlement-003")
        self.assertEqual(self.scenario["horizon"], "week")
        self.assertEqual(
            self.scenario["base_scenario"],
            {
                "scenario_id": "settlement-002",
                "sha256": "6ea84242c01b3dfdb44ce62723e6de99651c0ccab531f7f120cfd0ea1b35e9ea",
            },
        )
        self.assertIn("10.1016/j.cell.2022.11.001", self.scenario["hallmarks_citation"])
        self.assertEqual(len(self.scenario["sites"]), 9)
        self.assertEqual(len(self.scenario["zones"]), 10)
        self.assertEqual(len(self.scenario["contributing_repos"]), 15)
        self.assertEqual(len(self.scenario["performer_classes"]), 6)
        self.assertEqual(len(self.scenario["skills"]), 22)
        self.assertEqual(len(self.scenario["safety_classes"]), 4)
        self.assertEqual(len(self.scenario["readiness"]), 7)
        self.assertEqual(len(self.scenario["statuses"]), 3)
        self.assertEqual(len(self.scenario["hallmarks"]), 12)
        self.assertEqual(len(self.scenario["approaches"]), 7)
        self.assertEqual(len(self.scenario["evidence_levels"]), 3)

        by_site = {s["site_id"]: s for s in self.scenario["sites"]}
        self.assertEqual(by_site["earth-surface-rural-florida"]["tier"], "terrestrial_field_site")
        self.assertEqual(by_site["deep-space-ship"]["tier"], "exploratory_deferred")
        self.assertEqual(
            by_site["deep-space-ship"]["boundary_ref"], "examples/spaceship-concept-boundary.json"
        )
        bio_zone = next(z for z in self.scenario["zones"] if z["zone_id"] == "bio-lab")
        self.assertIn("open-perfusion-rig", bio_zone["repos"])
        self.assertEqual(bio_zone["repos"], sorted(bio_zone["repos"]))

    def test_habitat_contribution_pin_reemit_and_positive_validation(self) -> None:
        self.assertEqual(len(self.habitat_raw), PINNED_HABITAT_BYTES)
        self.assertEqual(ops.sha256_bytes(self.habitat_raw), PINNED_HABITAT_SHA256)
        rebuilt = ops.build_habitat_contribution(SCENARIO_PATH, BASE_BALANCE_PATH)
        self.assertEqual(ops.canonical_json_bytes(rebuilt), self.habitat_raw)
        self.assertEqual(
            ops.validate_contribution(
                self.habitat_contrib, self.scenario, self.scenario_sha, repo_root=REPO_ROOT
            ),
            [],
        )

        caps = {c["capability_id"]: c for c in self.habitat_contrib["capabilities"]}
        self.assertEqual(len(caps), 9)
        self.assertEqual(caps["habitat-resource-sandbox:crew-earth-subsurface"]["hours_per_week"], "653.803332")
        self.assertEqual(caps["habitat-resource-sandbox:crew-moon-subsurface"]["hours_per_week"], "692.431663")
        self.assertEqual(caps["habitat-resource-sandbox:crew-mars-subsurface"]["hours_per_week"], "688.636662")
        self.assertEqual(caps["habitat-resource-sandbox:crew-earth-underwater"]["hours_per_week"], "744.636669")
        self.assertEqual(caps["habitat-resource-sandbox:crew-orbital-station"]["hours_per_week"], "761.086669")
        self.assertEqual(caps["habitat-resource-sandbox:crew-sky-island"]["hours_per_week"], "726.436669")
        self.assertEqual(caps["habitat-resource-sandbox:crew-satellite-platform"]["hours_per_week"], "0")
        self.assertEqual(caps["habitat-resource-sandbox:crew-earth-surface-rural-florida"]["hours_per_week"], "80")
        self.assertEqual(caps["habitat-resource-sandbox:crew-deep-space-ship"]["hours_per_week"], "0")
        for cap in caps.values():
            self.assertEqual(len(cap["skills"]), 22)
            self.assertEqual(cap["performer_class"], "crew")
            self.assertEqual(cap["max_safety_class"], "S3_crew_judgement_only")

    def test_fmt_decimal_edge_cases(self) -> None:
        self.assertEqual(ops.fmt_decimal(0), "0")
        self.assertEqual(ops.fmt_decimal(-0.0), "0")
        self.assertEqual(ops.fmt_decimal(Decimal("-0.0")), "0")
        self.assertEqual(ops.fmt_decimal("-0.0000001"), "0")
        self.assertEqual(ops.fmt_decimal("0.0000005"), "0")
        self.assertEqual(ops.fmt_decimal("0.0000015"), "0.000002")
        self.assertEqual(ops.fmt_decimal("0.0000025"), "0.000002")
        self.assertEqual(ops.fmt_decimal("1.1234567"), "1.123457")
        self.assertEqual(ops.fmt_decimal("1e-6"), "0.000001")
        self.assertEqual(ops.fmt_decimal(Decimal("0.000001")), "0.000001")
        self.assertEqual(ops.fmt_decimal(Decimal("1E+6")), "1000000")
        self.assertEqual(ops.fmt_decimal(100), "100")
        self.assertEqual(ops.fmt_decimal("2.500000"), "2.5")
        for val in ("1e-6", "0.000001", "1000000", "0.0000015"):
            formatted = ops.fmt_decimal(val)
            self.assertNotIn("e", formatted.lower())
        for bad in (float("nan"), float("inf"), float("-inf"), Decimal("NaN"), Decimal("Infinity"), "NaN", True, ""):
            with self.assertRaises(ValueError, msg=f"expected ValueError for {bad!r}"):
                ops.fmt_decimal(bad)  # type: ignore[arg-type]

    def test_canonicalize_contribution_deep_sorts_without_mutation(self) -> None:
        sample = copy.deepcopy(self.habitat_contrib)
        sample["tasks"] = list(reversed(sample["tasks"]))
        sample["tasks"][0]["site_ids"] = list(reversed(sample["tasks"][0]["site_ids"]))
        sample["capabilities"] = list(reversed(sample["capabilities"]))
        sample["dependencies"] = list(reversed(sample["dependencies"]))
        link = _sample_link()
        link["hallmarks"] = ["mitochondrial_dysfunction", "cellular_senescence"]
        sample["longevity_links"] = [link]
        sample["longevity_note"] = None
        orig_first_task = sample["tasks"][0]["task_id"]

        canon = ops.canonicalize_contribution(sample)
        self.assertEqual(sample["tasks"][0]["task_id"], orig_first_task)
        self.assertEqual(
            [t["task_id"] for t in canon["tasks"]],
            sorted(t["task_id"] for t in sample["tasks"]),
        )
        self.assertEqual(
            [c["capability_id"] for c in canon["capabilities"]],
            sorted(c["capability_id"] for c in sample["capabilities"]),
        )
        self.assertEqual(
            canon["longevity_links"][0]["hallmarks"],
            ["cellular_senescence", "mitochondrial_dysfunction"],
        )
        self.assertEqual(
            ops.validate_contribution(canon, self.scenario, self.scenario_sha, repo_root=REPO_ROOT),
            [],
        )

    def test_validator_rejects_unknown_keys_at_every_level(self) -> None:
        c_top = copy.deepcopy(self.habitat_contrib)
        c_top["extra_top"] = True
        self.assertTrue(
            any("unexpected keys: extra_top" in e for e in ops.validate_contribution(c_top, self.scenario, self.scenario_sha))
        )

        c_task = copy.deepcopy(self.habitat_contrib)
        c_task["tasks"][0]["extra_task"] = 1
        self.assertTrue(
            any("unexpected keys: extra_task" in e for e in ops.validate_contribution(c_task, self.scenario, self.scenario_sha))
        )

        c_cap = copy.deepcopy(self.habitat_contrib)
        c_cap["capabilities"][0]["extra_cap"] = 1
        self.assertTrue(
            any("unexpected keys: extra_cap" in e for e in ops.validate_contribution(c_cap, self.scenario, self.scenario_sha))
        )

        c_link = copy.deepcopy(self.habitat_contrib)
        bad_link = _sample_link()
        bad_link["extra_link"] = "x"
        c_link["longevity_links"] = [bad_link]
        self.assertTrue(
            any("unexpected keys: extra_link" in e for e in ops.validate_contribution(c_link, self.scenario, self.scenario_sha))
        )

        c_dep = copy.deepcopy(self.habitat_contrib)
        c_dep["dependencies"][0]["extra_dep"] = "y"
        self.assertTrue(
            any("unexpected keys: extra_dep" in e for e in ops.validate_contribution(c_dep, self.scenario, self.scenario_sha))
        )

    def test_validator_rejects_invalid_vocab_prefix_hours_dupes_and_refs(self) -> None:
        def errs(mutator, repo_root: Path | None = None) -> list[str]:
            obj = copy.deepcopy(self.habitat_contrib)
            mutator(obj)
            return ops.validate_contribution(obj, self.scenario, self.scenario_sha, repo_root=repo_root)

        self.assertTrue(errs(lambda c: c["tasks"][0]["required_skills"].append("unknown_skill")))
        self.assertTrue(errs(lambda c: c["tasks"][0]["site_ids"].append("unknown-site")))
        self.assertTrue(errs(lambda c: c["tasks"][0].__setitem__("safety_class", "S9_invalid")))
        self.assertTrue(errs(lambda c: c["capabilities"][0].__setitem__("performer_class", "cyborg")))
        self.assertTrue(errs(lambda c: c["capabilities"][0].__setitem__("readiness", "R99")))
        self.assertTrue(errs(lambda c: c.__setitem__("longevity_note", None)))
        self.assertTrue(errs(lambda c: c.__setitem__("longevity_note", "   ")))
        self.assertTrue(errs(lambda c: c.__setitem__("scenario_sha256", "0" * 64)))
        self.assertTrue(errs(lambda c: c.__setitem__("zone_id", "bio-lab")))

        for field_bad in (
            lambda c: c["longevity_links"].append({**_sample_link(), "hallmarks": ["not_a_hallmark"]}),
            lambda c: c["longevity_links"].append({**_sample_link(), "approach": "magic"}),
            lambda c: c["longevity_links"].append({**_sample_link(), "evidence_level": "clinical_trial"}),
            lambda c: c["longevity_links"].append({**_sample_link(), "link_id": "wrong-repo:abc"}),
        ):
            self.assertTrue(errs(field_bad))

        self.assertTrue(errs(lambda c: c["tasks"][0].__setitem__("task_id", "other-repo:task")))
        self.assertTrue(errs(lambda c: c["tasks"][0].__setitem__("task_id", "habitat-resource-sandbox:")))
        self.assertTrue(errs(lambda c: c["capabilities"][0].__setitem__("capability_id", "bad:cap")))

        for bad_hours in ("-1", "-0", "1e2", "1E-3", "0.1234567", " 4", "4 ", 4, "1."):
            self.assertTrue(
                errs(lambda c, h=bad_hours: c["tasks"][0].__setitem__("hours_per_week", h)),
                f"expected hours_per_week={bad_hours!r} to fail",
            )
            self.assertTrue(
                errs(lambda c, h=bad_hours: c["capabilities"][0].__setitem__("hours_per_week", h)),
                f"expected cap hours_per_week={bad_hours!r} to fail",
            )

        self.assertTrue(errs(lambda c: c["tasks"].append(copy.deepcopy(c["tasks"][0]))))
        self.assertTrue(errs(lambda c: c["capabilities"].append(copy.deepcopy(c["capabilities"][0]))))

        for bad_ref in ("../air.py", "/etc/passwd", "a\\b.py", ""):
            self.assertTrue(errs(lambda c, r=bad_ref: c["tasks"][0].__setitem__("source_ref", r)))

        missing_ref_errs = errs(
            lambda c: c["tasks"][0].__setitem__("source_ref", "does-not-exist.py"),
            repo_root=REPO_ROOT,
        )
        self.assertTrue(any("does not exist under repo_root" in e for e in missing_ref_errs), missing_ref_errs)

    def test_validate_scenario_negative_cases(self) -> None:
        bad = copy.deepcopy(self.scenario)
        bad["unexpected"] = 1
        self.assertTrue(any("unexpected keys" in e for e in ops.validate_scenario(bad)))

        bad_horizon = copy.deepcopy(self.scenario)
        bad_horizon["horizon"] = "day"
        self.assertTrue(any("horizon" in e for e in ops.validate_scenario(bad_horizon)))

        bad_deferred = copy.deepcopy(self.scenario)
        for site in bad_deferred["sites"]:
            if site["site_id"] == "deep-space-ship":
                site.pop("boundary_ref", None)
        self.assertTrue(any("boundary_ref" in e for e in ops.validate_scenario(bad_deferred)))

    def test_cli_validate_check_emit_and_allocate_stub(self) -> None:
        script = str(REPO_ROOT / "settlement_operations.py")

        res_val = subprocess.run(
            [
                sys.executable, "-B", script, "validate-contribution",
                str(HABITAT_CONTRIB_PATH), "--scenario", str(SCENARIO_PATH),
                "--repo-root", str(REPO_ROOT),
            ],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res_val.returncode, 0, res_val.stderr)
        self.assertIn("OK:", res_val.stdout)

        res_chk = subprocess.run(
            [sys.executable, "-B", script, "check"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res_chk.returncode, 0, res_chk.stderr)
        self.assertIn("OK:", res_chk.stdout)

        res_alloc = subprocess.run(
            [
                sys.executable, "-B", script, "allocate",
                "--scenario", str(SCENARIO_PATH),
                "--contributions", str(HABITAT_CONTRIB_PATH.parent),
                "--base-balance", str(BASE_BALANCE_PATH),
                "--out-dir", "/tmp/unused-out",
            ],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res_alloc.returncode, 2)
        self.assertIn("Not implemented yet (scheduled for Phase 3)", res_alloc.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "habitat.json"
            res_emit = subprocess.run(
                [sys.executable, "-B", script, "emit-habitat", "--out", str(out_file)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_emit.returncode, 0, res_emit.stderr)
            self.assertEqual(out_file.read_bytes(), self.habitat_raw)

            # Mutated file fails validate-contribution and check
            mutated = copy.deepcopy(self.habitat_contrib)
            mutated["tasks"][0]["hours_per_week"] = "999"
            out_file.write_text(json.dumps(mutated), encoding="utf-8")
            res_drift = subprocess.run(
                [sys.executable, "-B", script, "check", "--habitat-out", str(out_file)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_drift.returncode, 2)
            self.assertIn("DRIFT:", res_drift.stderr)

            # Symlink guard on emit-habitat
            target = Path(tmp) / "real.json"
            target.write_text("{}", encoding="utf-8")
            link = Path(tmp) / "link.json"
            link.symlink_to(target)
            res_sym = subprocess.run(
                [sys.executable, "-B", script, "emit-habitat", "--out", str(link)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_sym.returncode, 2)
            self.assertIn("symlink", res_sym.stderr)


if __name__ == "__main__":
    unittest.main()
