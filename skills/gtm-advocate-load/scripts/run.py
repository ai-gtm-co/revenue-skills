"""Protect advocates from overlapping requests and repeated contact."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, days

OWNER = "customer success"
NEXT = "Reconcile the complete cross-team request register with customer success before offering a match."


def evaluate(t, p, cut):
    customers = index(t["advocates"])
    history = group(t["contacts"], "advocate", customers)
    output = []
    for key, a in customers.items():
        rows = history[key]
        issues = [] if a["verified"] else ["CHECK_HISTORY"]
        if any(r["requested"] > cut for r in rows):
            issues.append("FUTURE_CONTACT")
        recent = sum(0 <= days(r["requested"], cut) < p["window_days"] for r in rows)
        pending = sum(r["state"] == "open" for r in rows)
        room = max(0, min(a["limit"], p["team_limit"]) - recent)
        status = ("UNKNOWN" if issues else "OPT_OUT" if a["opt_out"] else
                  "PAUSED" if a["pause_through"] and cut <= a["pause_through"] else
                  "PENDING" if pending else "FULL" if not room else "AVAILABLE")
        output.append(finding(key, issues, status=status, available=status == "AVAILABLE",
                              recent=None if issues else recent, remaining=room if status == "AVAILABLE" else 0))
    states = [r["values"]["status"] for r in output]
    return output, dict(available=states.count("AVAILABLE"), pending=states.count("PENDING"),
                        capped=states.count("FULL"), opted_out=states.count("OPT_OUT"),
                        paused=states.count("PAUSED"))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
