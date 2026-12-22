"""Check the plan, market and rollout bucket behind a feature claim."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding

OWNER = "product operations"
NEXT = "Ask the release owner to confirm the dated rule, rollout key and covered audience."


def evaluate(t, p, cut):
    output = []
    for r in t["releases"]:
        issues = [] if r["verified"] else ["UNVERIFIED_RELEASE"]
        share = min(r["share_bps"], p["ceiling_bps"])
        match = r["plan"] == r["required_plan"] and r["market"] == r["required_market"]
        reason = ("UNKNOWN" if issues else "PAUSED" if not r["running"] else
                  "SCHEDULED" if r["start"] > cut else "AUDIENCE" if not match else
                  "BUCKET" if r["bucket"] >= share else "FULL" if share == 10000 else "PILOT")
        output.append(finding(r["id"], issues, status=reason, eligible=reason in ("PILOT", "FULL"),
                              share_bps=None if issues else share))
    states = [r["values"]["status"] for r in output]
    return output, dict(limited=states.count("PILOT"), full=states.count("FULL"),
                        unavailable=sum(s not in ("FULL", "PILOT", "UNKNOWN") for s in states),
                        unknown=states.count("UNKNOWN"))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
