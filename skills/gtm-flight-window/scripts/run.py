"""Check pacing limits after lead time and blackout days."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import day, days, finding, require, main

OWNER = "campaign operations"
NEXT = "Check the end date, remaining spend and applicable closures with the media owner."


def evaluate(t, p, cut):
    closed = {(x["channel"], x["market"], x["day"]) for x in t["closures"]}
    require(len(closed) == len(t["closures"]), "DUPLICATE_CLOSURE")
    out = []
    for row in t["flights"]:
        require(0 < days(row["first"], row["until"]) <= 366, "FLIGHT_INTERVAL")
        # Integer ordinals keep a late lead time outside the flight without date overflow.
        start = max(day(row["first"]).toordinal(), day(cut).toordinal() + row["lead_days"])
        end = day(row["until"]).toordinal()
        excluded = sum(ch == row["channel"] and m == row["market"] and start <= day(d).toordinal() < end
                       for ch, m, d in closed)
        count = max(0, end-start) - excluded
        short = max(0, row["spend_minor"] - count*row["cap_minor"])
        daily = (row["spend_minor"]+count-1)//count if count else None
        out.append(finding(row["id"], ["PACING_LIMIT"] if short else [], days=count,
                           minimum_daily_minor=daily, shortfall_minor=short))
    return out, dict(blocked=sum(bool(r["issues"]) for r in out),
                     shortfall_minor=sum(r["values"]["shortfall_minor"] for r in out),
                     available_days=sum(r["values"]["days"] for r in out))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
