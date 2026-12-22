"""Expansion readiness. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, bps, days


def evaluate(t, p, cut):
    usage = group(t["usage"], "account", index(t["accounts"]))
    rows, signals, incidents = [], 0, 0
    for a in t["accounts"]:
        windows = sorted(usage[a["id"]], key=lambda x: x["end"])
        comparable = (len(windows) == 2 and windows[-1]["end"] == cut
                      and days(windows[0]["end"], windows[1]["start"]) == 1
                      and windows[0]["method"] == windows[1]["method"]
                      and all(r["complete"] and days(r["start"], r["end"])+1 == p["window_days"]
                              and r["active"] <= r["seats"] == a["purchased"] for r in windows))
        issues = [] if comparable else ["MEASUREMENT_BREAK"]
        if a["incident"]:
            incidents += 1
            issues.append("OPEN_INCIDENT")
        signal = not issues and all(r["active"] * 10000 >= r["seats"] * p["min_usage_bps"] for r in windows)
        signals += int(signal)
        rows.append(finding(a["id"], issues, signal=signal,
                            utilization_bps=[bps(r["active"], r["seats"]) for r in windows] if comparable else None,
                            remaining=a["purchased"]-windows[-1]["active"] if comparable else None))
    return rows, dict(signals=signals, incidents=incidents)


OWNER = 'customer growth operations'
NEXT = 'Verify seat entitlements and resolve open service incidents before an account review.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
