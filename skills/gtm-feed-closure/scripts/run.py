"""Check each required partition before closing a week."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, group

OWNER = "Warehouse operations"
NEXT = "Ask the warehouse owner for dated coverage through the required boundary from every affected source."


def evaluate(t, p, cut):
    require(p["close_min"] <= p["cut_min"], "REVERSED_CUTS")
    lanes = index(t["lanes"])
    index(t["lanes"], "hub")
    feeds = group(t["feeds"], "lane", lanes)
    out = []
    for lane in lanes:
        required = index(feeds[lane], "feed")
        require(required.keys() == {"orders", "cash", "queue"}, "INCOMPLETE_FEEDS")
        issues, blocked = [], []
        for key, r in required.items():
            if r["checked_min"] > p["cut_min"]:
                blocked.append(key)
            elif not r["verified"] or r["through_min"] > r["checked_min"]:
                issues.append("CHECK_WATERMARK")
            elif (r["through_min"] < p["close_min"] + p["buffer_min"] or
                  p["cut_min"] - r["checked_min"] >= p["ttl_min"]):
                blocked.append(key)
        out.append(finding(lane, issues, closed=not issues and not blocked, pending=sorted(blocked)))
    done = sum(x["values"]["closed"] for x in out)
    return out, dict(waiting=len(out)-done, complete=done, disputed=sum(bool(x["issues"]) for x in out))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
