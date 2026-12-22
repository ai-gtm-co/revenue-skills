"""Protect held slots until a matching release arrives."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, index, require, main

OWNER = "scheduling lead"
NEXT = "Look up the original attempt and confirm its outcome against the matching revision."


def evaluate(t, p, cut):
    slots = index(t["slots"])
    active = {}
    requests = set()
    for row in t["attempts"]:
        require(row["slot"] in slots, "UNKNOWN_SLOT")
        matches = row["revision"] == row["receipt_revision"]
        if matches and row["status"] in ("released", "failed"):
            continue
        require(row["slot"] not in active and row["request"] not in requests, "MULTIPLE_OBLIGATIONS")
        requests.add(row["request"])
        active[row["slot"]] = row
    out = []
    for key, record in slots.items():
        claim = active.get(key)
        reasons = []
        state = "OPEN" if record["available"] else "CLOSED"
        if claim:
            if claim["receipt_revision"] != claim["revision"] or claim["status"] == "pending":
                reasons.append("UNKNOWN_RECEIPT")
            if claim["status"] == "held" and p["minute"] >= claim["until_min"]:
                reasons.append("RELEASE_UNCONFIRMED")
            state = "UNCERTAIN" if reasons else claim["status"].upper()
            if record["available"]:
                reasons.append("CALENDAR_CONFLICT")
        out.append(finding(key, reasons, state=state, request=claim and claim["request"]))
    return out, dict(open_slots=sum(r["values"]["state"] == "OPEN" for r in out),
                     protected_slots=len(active), uncertain=sum(r["values"]["state"] == "UNCERTAIN" for r in out),
                     calendar_conflicts=sum("CALENDAR_CONFLICT" in r["issues"] for r in out))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
