"""Check permission for a specific story, market, audience and channel."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, days

OWNER = "customer advocacy"
NEXT = "Ask the advocacy owner to check the current grant, explicit opt-outs, audience and planned use date."


def evaluate(t, p, cut):
    grants = index(t["grants"])
    output = []
    for r in t["proposals"]:
        require(r["grant"] in grants, "MISSING_GRANT")
        g = grants[r["grant"]]
        issues = []
        if not g["verified"]:
            issues.append("VERIFY_RIGHTS")
        if g["start"] >= g["until"] or r["planned"] < cut:
            issues.append("INVALID_DATES")
        mismatch = g["advocate"] != r["id"] or any(r[k] != g[k] for k in
                                                     ("story", "edition", "market", "audience", "channel"))
        use = r["planned"]
        end = min(g["until"], g["withdrawn"] or g["until"])
        status = ("UNKNOWN" if issues else "DECLINED" if g["permission"] == "no" else
                  "MISMATCH" if mismatch else "WITHDRAWN" if g["withdrawn"] and g["withdrawn"] <= use else
                  "OUTSIDE" if not g["start"] <= use < end else
                  "SHORT" if days(use, end) <= p["buffer_days"] else "PERMITTED")
        output.append(finding(r["id"], issues, status=status, permitted=status == "PERMITTED"))
    states = [r["values"]["status"] for r in output]
    return output, dict(permitted=states.count("PERMITTED"), withdrawn=states.count("WITHDRAWN"),
                        declined=states.count("DECLINED"), mismatch=states.count("MISMATCH"),
                        unknown=states.count("UNKNOWN"))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
