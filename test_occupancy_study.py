import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import air
from occupancy_study import compare


EXAMPLES = Path(__file__).parent / "examples"
INPUTS = tuple(EXAMPLES / name for name in (
    "maintenance-profiles.json", "atmosphere-profiles.json",
    "thermal-profiles.json", "wastewater-recycling.json",
))


class OccupancyStudyTests(unittest.TestCase):
    def test_maintenance_service_loss_changes_all_three_ledgers(self):
        report = compare(*INPUTS, 5, trace=True)
        self.assertEqual(report["step_hours"], 12)
        self.assertEqual(list(report["input_sha256"].values()),
                         [hashlib.sha256(path.read_bytes()).hexdigest() for path in INPUTS])
        runs = {(row["scenario"], row["spare_deliveries_enabled"]): row for row in report["runs"]}
        self.assertEqual(len(runs), 6)

        earth = runs["earth-underground", False]
        self.assertFalse(earth["maintenance"]["intervals"][4]["scrubber"]["service_loss"])
        self.assertTrue(earth["maintenance"]["intervals"][5]["scrubber"]["service_loss"])
        self.assertTrue(earth["atmosphere"]["intervals"][4]["scrubber_available"])
        self.assertEqual(earth["atmosphere"]["intervals"][5]["start_hour"], 60)
        self.assertFalse(earth["atmosphere"]["intervals"][5]["scrubber_available"])
        self.assertEqual(earth["atmosphere"]["intervals"][5]["co2_scrubbed_kg"], 0)

        moon = runs["moon-subsurface", False]
        self.assertEqual(moon["recycling"]["intervals"][6]["start_hour"], 72)
        self.assertTrue(moon["maintenance"]["intervals"][6]["treatment"]["service_loss"])
        self.assertEqual(moon["recycling"]["intervals"][6]["processed_wastewater_l"], 0)
        moon_with_spares = runs["moon-subsurface", True]
        self.assertGreater(moon_with_spares["recycling"]["intervals"][6]["processed_wastewater_l"], 0)

        mars = runs["mars-subsurface", False]
        self.assertEqual(mars["thermal"]["intervals"][3]["start_hour"], 36)
        self.assertEqual(mars["thermal"]["intervals"][3]["rejection_capacity_kwh"], 0)
        self.assertEqual(mars["thermal"]["first_over_temperature_hour"], 60)
        self.assertIsNone(runs["mars-subsurface", True]["thermal"]["first_over_temperature_hour"])

    def test_normal_mode_matches_standalone_and_preserves_manual_restriction(self):
        atmosphere = json.loads(INPUTS[1].read_bytes())
        result = compare(*INPUTS, 2, scenario="mars-subsurface", makeup=False)
        with_deliveries, _ = result["runs"]
        baseline = air.audit(atmosphere["settings"], atmosphere["profiles"][2], 2, makeup=False)
        self.assertEqual(with_deliveries["atmosphere"], baseline)
        self.assertNotIn("intervals", with_deliveries["maintenance"])
        with self.assertRaisesRegex(ValueError, "one boolean per interval"):
            air.audit(atmosphere["settings"], atmosphere["profiles"][2], 1, availability=[True, 1])

    def test_mismatched_grids_are_rejected(self):
        recycling = json.loads(INPUTS[-1].read_bytes())
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "recycling.json"
            recycling["settings"]["step_hours"] = 6
            path.write_text(json.dumps(recycling), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "share a positive step_hours"):
                compare(*INPUTS[:-1], path, 1)
            recycling["settings"]["step_hours"] = 12
            recycling["profiles"][0]["steps"].pop()
            path.write_text(json.dumps(recycling), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "same number of intervals"):
                compare(*INPUTS[:-1], path, 1)


if __name__ == "__main__":
    unittest.main()
