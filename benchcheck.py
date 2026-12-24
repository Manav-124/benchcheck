"""Deterministic measurement validation for a hardware test bench."""
import argparse
import csv
import json
import math
import sys
from pathlib import Path


def load_plan(path):
    plan = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(plan, dict) or not plan:
        raise ValueError("plan must be a non-empty object")
    for name, bounds in plan.items():
        if not isinstance(name, str) or not name or not isinstance(bounds, dict):
            raise ValueError("each test requires a name and a bounds object")
        lo, hi, unit = (bounds.get(k) for k in ("min", "max", "unit"))
        if (type(lo) not in (float, int) or type(hi) not in (float, int)
                or not math.isfinite(lo) or not math.isfinite(hi) or lo > hi
                or not isinstance(unit, str) or not unit.strip()):
            raise ValueError(f"invalid limits or unit for {name}")
    return plan


def read_measurements(path):
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        expected = {"device", "test", "value", "unit"}
        if not reader.fieldnames or set(reader.fieldnames) != expected or len(reader.fieldnames) != len(expected):
            raise ValueError("CSV must contain exactly device,test,value,unit")
        rows = list(reader)
        if not rows:
            raise ValueError("CSV contains no measurements")
        if any(None in row or any(v is None for v in row.values()) for row in rows):
            raise ValueError("CSV contains malformed rows")
        return rows


def validate(plan, rows):
    """Return a stable report. Missing, duplicate, unknown and invalid readings fail closed."""
    devices = {}
    for row in rows:
        device, test = row["device"].strip(), row["test"].strip()
        if not device or not test:
            raise ValueError("device and test names must not be empty")
        devices.setdefault(device, {}).setdefault(test, []).append(row)
    if not devices:
        raise ValueError("no devices to validate")
    result = []
    for device, measurements in sorted(devices.items()):
        checks = []
        for name in sorted(set(plan) | set(measurements)):
            records = measurements.get(name, [])
            spec = plan.get(name)
            value = None
            if spec is None:
                reason = "unknown_test"
            elif not records:
                reason = "missing"
            elif len(records) != 1:
                reason = "duplicate"
            elif records[0]["unit"].strip() != spec["unit"]:
                reason = "unit_mismatch"
            else:
                try:
                    value = float(records[0]["value"])
                    if not math.isfinite(value):
                        raise ValueError
                    reason = "pass" if spec["min"] <= value <= spec["max"] else "out_of_range"
                except (TypeError, ValueError, OverflowError):
                    reason, value = "invalid_number", None
            checks.append({"test": name, "value": value, "limits": spec,
                           "status": "PASS" if reason == "pass" else "FAIL",
                           "reason": reason})
        result.append({"device": device, "status": "PASS" if all(
            c["status"] == "PASS" for c in checks) else "FAIL", "checks": checks})
    passed = sum(d["status"] == "PASS" for d in result)
    return {"schema_version": 1, "summary": {"total": len(result), "passed": passed,
            "failed": len(result) - passed}, "devices": result}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, help="JSON file containing measurement limits")
    parser.add_argument("--measurements", required=True, help="CSV measurements")
    parser.add_argument("--report", help="Write JSON report to this file; default: stdout")
    args = parser.parse_args(argv)
    try:
        report = validate(load_plan(args.plan), read_measurements(args.measurements))
        payload = json.dumps(report, indent=2, allow_nan=False) + "\n"
        if args.report:
            destination = Path(args.report).resolve()
            if destination in {Path(args.plan).resolve(), Path(args.measurements).resolve()}:
                raise ValueError("report must not overwrite an input file")
            destination.write_text(payload, encoding="utf-8")
        else:
            print(payload, end="")
        print(f"{report['summary']['passed']}/{report['summary']['total']} devices passed", file=sys.stderr)
        return 1 if report["summary"]["failed"] else 0
    except (OSError, ValueError, csv.Error, OverflowError) as exc:
        print(f"benchcheck: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
