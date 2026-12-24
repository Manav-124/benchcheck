# BenchCheck

**Turn electronic measurements into repeatable pass/fail decisions.**

A Python 3.10+ hardware-validation portfolio lab. It evaluates CSV measurements against a versioned JSON test plan and produces structured, traceable results without requiring physical instruments or external Python libraries.

```mermaid
flowchart LR
    A["JSON limit plan"] --> C["Validation engine"]
    B["Measurement CSV"] --> C
    C --> D["Per-device verdict"]
    C --> E["JSON report"]
```

## Quick start

```bash
python3 benchcheck.py --plan examples/plan.json --measurements examples/measurements.csv --report report.json
python3 -m unittest discover -s tests -v
```

The included fixture is deliberately simulated: one passing device, one undervoltage fault, and one missing reading.

| Device | Expected verdict | Diagnostic |
| :--- | :--- | :--- |
| SIM-001 | PASS | All three readings within limits |
| SIM-002 | FAIL | 3.3 V rail below its lower limit |
| SIM-003 | FAIL | Temperature reading missing |

## Engineering decisions

- Inclusive min/max thresholds and explicit engineering units.
- Missing readings, duplicate tests, unknown names, non-finite values and mismatched units fail closed.
- A repeatable, machine-readable report, with per-device and per-test reasons.
- Exit codes: 0 for all passing devices, 1 for failed checks, 2 for invalid inputs or I/O errors.
- Input files cannot be overwritten by the report.

**Test plan:** map each measurement name to numeric `min` and `max` limits and a case-sensitive `unit`.

**CSV format:** `device,test,value,unit`. Every device represented in the capture must have all planned measurements; a device with no rows cannot be inferred.

## Extending it

Export a CSV capture from your DMM, bench script or instrument-control software and create a plan for your device under test. Validate limits and units against the applicable specification before relying on the report.

```text
benchcheck.py           CLI + parsing + validation
examples/               Synthetic plan and fault-injection fixture
tests/                  Unit and integration coverage
```

This is a personal, AI-assisted demonstration project, not production-certified instrumentation or employer-owned test software. No real customer or company data is included; instrument integration is not implemented.
