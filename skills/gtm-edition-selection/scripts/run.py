"""Select the newest effective edition known at the review date."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, group

OWNER = "enablement operations"
NEXT = "Check the edition sequence, effective window and receipt date with the content owner."


def evaluate(t, p, cut):
    works = {r["work"] for r in t["requests"]}
    histories = group(t["editions"], "work", works)
    require(histories.keys() == works, "MISSING_HISTORY")
    for history in histories.values():
        index(history, "seq")
        index(history, "edition")
        require(all(not e["until"] or e["effective"] < e["until"] for e in history), "EMPTY_WINDOW")
    output = []
    for r in t["requests"]:
        versions = histories[r["work"]]
        known = [e for e in versions if max(e["known"], e["effective"]) <= cut]
        e = max(known, key=lambda row: row["seq"], default=None)
        issues = ["UNCONFIRMED_EDITION"] if e and not e["confirmed"] else []
        state = ("UNKNOWN" if issues else "PENDING" if not e else
                 "WITHDRAWN" if e["status"] == "withdrawn" else
                 "EXPIRED" if e["until"] and cut >= e["until"] else "CURRENT")
        output.append(finding(r["id"], issues, state=state, deferred=len(versions) - len(known),
                              edition=e["edition"] if state == "CURRENT" else None))
    states = [r["values"]["state"] for r in output]
    return output, dict(current=states.count("CURRENT"), withdrawn=states.count("WITHDRAWN"),
                        pending=states.count("PENDING"), expired=states.count("EXPIRED"),
                        unverified=states.count("UNKNOWN"))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
