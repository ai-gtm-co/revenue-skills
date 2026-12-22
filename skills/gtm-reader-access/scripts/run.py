"""Recheck a reader’s work, workspace and purpose at citation time."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, days

OWNER = "knowledge steward"
NEXT = "Reconcile the exact reader, membership and purpose with the current grant owner before sharing anything."


def evaluate(t, p, cut):
    grants = index(t["grants"])
    output = []
    for r in t["requests"]:
        require(r["grant"] in grants, "UNKNOWN_GRANT")
        g = grants[r["grant"]]
        issues = []
        if not g["verified"]:
            issues.append("CHECK_GRANT")
        if g["from_day"] >= g["until"]:
            issues.append("EMPTY_GRANT")
        mismatch = any(r[k] != g[k] for k in ("work", "workspace", "reader", "purpose"))
        status = ("UNKNOWN" if issues else "MISMATCH" if mismatch else
                  "INACTIVE" if not g["active"] else "REVOKED" if g["revoked"] and g["revoked"] <= cut else
                  "OUTSIDE" if not g["from_day"] <= cut < g["until"] else
                  "SHORT" if days(cut, min(g["until"], g["revoked"] or g["until"])) < p["minimum_days"]
                  else "ALLOWED")
        output.append(finding(r["id"], issues, status=status, allowed=status == "ALLOWED"))
    states = [r["values"]["status"] for r in output]
    return output, dict(denied=sum(s not in ("UNKNOWN", "ALLOWED") for s in states),
                        allowed=states.count("ALLOWED"), revoked=states.count("REVOKED"),
                        short=states.count("SHORT"), unknown=states.count("UNKNOWN"))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
