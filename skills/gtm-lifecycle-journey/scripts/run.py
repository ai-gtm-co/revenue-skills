"""Rehearse one optional journey step per person across competing campaigns."""
from collections import Counter
from datetime import timedelta
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import days, day, finding, group, index, main, require

OWNER = "lifecycle operations"
NEXT = "Resolve missing subscription evidence and conflicting enrollments. Respect every exit and cooling period."


def evaluate(t, p, cut):
    journeys = index(t["journeys"])
    enrolled = group(t["entries"], "person")
    events = group(t["events"], "person", enrolled)
    statuses = Counter()
    rows, unavailable = [], 0
    for person, entries in enrolled.items():
        require(len({r["blocked"] for r in entries}) == 1, "GLOBAL_PREFERENCE")
        known = []
        for signal in events[person]:
            require(signal["occurred"] <= signal["recorded"], "EVENT_CLOCK")
            if signal["recorded"] <= cut:
                known.append(signal)
            else:
                unavailable += 1
        touches = sorted(e["occurred"] for e in known if e["kind"] == "contact"
                         and days(e["occurred"], cut) < p["window_days"])
        waiting = []
        for row in entries:
            flow = journeys.get(row["journey"])
            require(flow and row["entered"] <= cut, "ENROLLMENT")
            due = (day(row["entered"]) + timedelta(days=flow["wait_days"])).isoformat()
            local = [e for e in known if e["journey"] == row["journey"]]
            issues = []
            when = None
            if row["blocked"] or row["subscription"] == "off" or any(e["kind"] == "withdraw" for e in local):
                state = "SUPPRESS"
            elif any(e["kind"] == "goal" and e["occurred"] >= row["entered"] for e in local):
                state = "EXIT_GOAL"
            elif row["subscription"] != "confirmed":
                state = "PREFERENCE_REVIEW"
                issues.append("NO_CONFIRMATION")
            elif due > cut:
                state, when = "WAIT", due
            elif len(touches) >= p["max_contacts"]:
                state = "COOLDOWN"
                when = (day(touches[-p["max_contacts"]]) + timedelta(days=p["window_days"])).isoformat()
            else:
                state = "REVIEW_STEP"
            record = finding(row["id"], issues, state=state, review_on=when, recent_contacts=len(touches))
            if state == "REVIEW_STEP":
                waiting.append((flow["priority"], due, row["id"], record))
            rows.append(record)
        # Reserve one review slot per person. No messages are composed or sent.
        for _, _, _, record in sorted(waiting)[1:]:
            record["values"]["state"] = "CONFLICT"
            record["issues"].append("COMPETING_STEP")
    statuses.update(r["values"]["state"] for r in rows)
    return rows, dict(ready=statuses["REVIEW_STEP"], suppressed=statuses["SUPPRESS"],
                      complete=statuses["EXIT_GOAL"], waiting=statuses["WAIT"], unavailable=unavailable,
                      cooling=statuses["COOLDOWN"], conflicts=statuses["CONFLICT"])


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
