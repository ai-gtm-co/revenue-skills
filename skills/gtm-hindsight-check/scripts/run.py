"""Find published figures that rely on later CRM evidence."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index

OWNER = "Revenue intelligence"
NEXT = "Check the exact cited version and freeze receipt against the forecast workbook before explaining any variance."


def evaluate(t, p, cut):
    require(p["freeze_min"] <= p["cut_min"], "REVERSED_CUTS")
    index(t["reports"], "opportunity")
    out = []
    for r in t["reports"]:
        valid = r["verified"] and r["known_min"] <= p["cut_min"]
        delta = r["published_minor"] - r["frozen_minor"]
        status = ("CHECK" if not valid else "LATER" if r["known_min"] > p["freeze_min"] else
                  "VERSION" if r["cited"] != r["version"] else
                  "VARIANCE" if abs(delta) > p["tolerance_minor"] else "EXPLAINED")
        out.append(finding(r["id"], [] if valid else ["CHECK_PUBLICATION"],
                           status=status, delta_minor=delta if valid else None))
    diffs = [x["values"]["delta_minor"] for x in out]
    statuses = [x["values"]["status"] for x in out]
    return out, dict(hindsight=statuses.count("LATER"), reproducible=statuses.count("EXPLAINED"),
                     signed_minor=None if None in diffs else sum(diffs),
                     gross_minor=None if None in diffs else sum(map(abs, diffs)))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
