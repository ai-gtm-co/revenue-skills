"""Check a stated percentage change against its numerator, base and unit."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, bps

OWNER = "marketing analytics"
NEXT = "Reconcile the unit, comparison periods, cohort and denominators with the analyst who owns the query."


def evaluate(t, p, cut):
    output = []
    for r in t["measures"]:
        a, b, x, y = r["prior"], r["base"], r["later"], r["population"]
        valid = a <= b and x <= y
        diff = x * b - a * y
        delta = bps(diff, b * y) if valid else None
        lift = bps(diff, a * y) if valid else None
        expected = delta if r["unit"] == "points" else lift
        direction = "fall" if diff < 0 else "rise" if diff > 0 else "flat"
        issues = []
        if not valid:
            issues.append("COUNT_EXCEEDS_BASE")
        elif expected is None:
            issues.append("ZERO_BASELINE")
        elif (abs(expected), direction) != (r["stated"], r["direction"]):
            issues.append("UNIT_OR_MAGNITUDE")
        large = min(b, y) >= p["minimum_base"]
        output.append(finding(r["id"], issues, difference_bps=delta, relative_bps=lift,
                              enough=large, comparable=r["comparable"],
                              supported=not issues and large and r["comparable"]))
    values = [r["values"] for r in output]
    return output, dict(supported=sum(v["supported"] for v in values),
                        too_small=sum(not v["enough"] for v in values),
                        changed_basis=sum(not v["comparable"] for v in values),
                        discrepancies=sum(bool(r["issues"]) for r in output))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
