import json
import tempfile
import unittest
from pathlib import Path

from benchcheck import load_plan, read_measurements, validate, main

PLAN = {"rail": {"min": 3.1, "max": 3.5, "unit": "V"}}


def row(value="3.3", unit="V", test="rail", device="D1"):
    return dict(device=device, test=test, value=value, unit=unit)


class ValidationTests(unittest.TestCase):
    def reason(self, rows, name="rail"):
        report = validate(PLAN, rows)
        return next(c["reason"] for c in report["devices"][0]["checks"] if c["test"] == name)

    def test_inclusive_limits(self):
        for value in ("3.1", "3.5"):
            self.assertEqual(self.reason([row(value)]), "pass")

    def test_out_of_range(self):
        self.assertEqual(self.reason([row("2.9")]), "out_of_range")

    def test_invalid_numbers(self):
        for value in ("NaN", "inf", "oops"):
            self.assertEqual(self.reason([row(value)]), "invalid_number")

    def test_duplicate(self):
        self.assertEqual(self.reason([row(), row()]), "duplicate")

    def test_unknown_and_missing(self):
        self.assertEqual(self.reason([row(test="other")]), "missing")
        self.assertEqual(self.reason([row(test="other")], "other"), "unknown_test")

    def test_unit_mismatch(self):
        self.assertEqual(self.reason([row(unit="mV")]), "unit_mismatch")

    def test_multiple_devices(self):
        report = validate(PLAN, [row(device="B"), row("0", device="A")])
        self.assertEqual(report["summary"], {"total": 2, "passed": 1, "failed": 1})
        self.assertEqual([d["device"] for d in report["devices"]], ["A", "B"])

    def test_plan_invalid_range(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "plan.json"
            path.write_text(json.dumps({"a": {"min": 2, "max": 1, "unit": "V"}}))
            with self.assertRaises(ValueError):
                load_plan(path)

    def test_bad_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.csv"
            path.write_text("device,test,value,unit\nD1,rail,3.3\n")
            with self.assertRaises(ValueError):
                read_measurements(path)

    def test_example_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "report.json"
            root = Path(__file__).resolve().parents[1]
            code = main(["--plan", str(root / "examples/plan.json"), "--measurements",
                         str(root / "examples/measurements.csv"), "--report", str(output)])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(output.read_text())["summary"]["failed"], 2)


if __name__ == "__main__":
    unittest.main()
