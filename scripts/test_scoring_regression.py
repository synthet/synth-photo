import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scoring_regression import calibrate, check, compare

EXAMPLES = Path(__file__).with_name("scoring_regression_examples")


def report(value: float | None = 0.5, rating=3, model="a"):
    return {
        "profile": "cpu",
        "manifest": "set1",
        "model": model,
        "preprocessing": "input1",
        "rows": [
            {"id": "a", "scores": {"eye": value}, "rating": rating, "label": None}
        ],
    }


class RegressionTest(unittest.TestCase):
    def test_limit_is_three_stdev_or_floor(self):
        # stdev(0.5, 0.51) = 0.00707, so the limit is 3 x 0.00707 = 0.0212.
        tolerance = calibrate([report(), report(0.51)], 0.001)
        self.assertAlmostEqual(tolerance["limits"]["eye"], 0.0212132, places=6)
        self.assertTrue(check(report(), report(0.52), tolerance)["passed"])
        for actual in [report(0.53), report(0.5, 4), report(None)]:
            self.assertFalse(check(report(), actual, tolerance)["passed"])
        # Identical repeats fall back to the floor instead of a zero limit.
        exact = calibrate([report(), report()], 0.001)
        self.assertEqual(exact["limits"]["eye"], 0.001)
        self.assertTrue(check(report(), report(0.5 + 1e-12), exact)["passed"])

    def test_provenance_is_recorded_and_enforced(self):
        tolerance = calibrate([report(), report(0.51)], 0.001)
        self.assertEqual(tolerance["provenance"]["model"], "a")
        self.assertEqual(tolerance["provenance"]["runs"], 2)
        with self.assertRaises(ValueError):
            check(report(model="b"), report(model="b"), tolerance)

    def test_all_null_metric_is_rejected_and_partial_null_reported(self):
        with self.assertRaises(ValueError):
            compare(report(None), report(None), {"eye": 0.1})
        two = dict(report(), rows=report()["rows"] + [
            {"id": "b", "scores": {"eye": None}, "rating": None, "label": None}
        ])
        self.assertEqual(compare(two, two, {"eye": 0.1})["not_checked"], {"eye": 1})

    def test_invalid(self):
        for actual in [
            report(float("nan")),
            dict(report(), rows=[]),
            dict(report(), manifest="other"),
            dict(report(), rows=report()["rows"] * 2),
        ]:
            with self.assertRaises(ValueError):
                compare(report(), actual, {"eye": 0.0})
        for runs in [[report(), dict(report(), model="other")], [report()]]:
            with self.assertRaises(ValueError):
                calibrate(runs, 0.001)
        with self.assertRaises(ValueError):
            calibrate([report(), report(0.51)], -1)


class CommandLineTest(unittest.TestCase):
    def run_cli(self, *args):
        script = Path(__file__).with_name("scoring_regression.py")
        return subprocess.run(
            [sys.executable, "-B", str(script), *map(str, args)],
            capture_output=True, text=True,
        )

    def test_exit_codes_on_published_examples(self):
        repeats = [EXAMPLES / f"repeat{i}.json" for i in (1, 2, 3)]
        with tempfile.TemporaryDirectory() as tmp:
            tolerances = Path(tmp) / "tolerances.json"
            calibrated = self.run_cli("calibrate", *repeats, "--floor", "0.001")
            self.assertEqual(calibrated.returncode, 0, calibrated.stderr)
            tolerances.write_text(calibrated.stdout, encoding="utf-8")
            holdout = self.run_cli("check", repeats[0], EXAMPLES / "holdout.json", tolerances)
            self.assertEqual(holdout.returncode, 0, holdout.stdout + holdout.stderr)
            self.assertEqual(json.loads(holdout.stdout)["not_checked"], {"focus": 1})
            drift = self.run_cli("check", repeats[0], EXAMPLES / "candidate.json", tolerances)
            self.assertEqual(drift.returncode, 1)
            self.assertEqual(self.run_cli("calibrate", *repeats).returncode, 2)
            self.assertEqual(self.run_cli("check", repeats[0], tolerances).returncode, 2)


if __name__ == "__main__":
    unittest.main()
