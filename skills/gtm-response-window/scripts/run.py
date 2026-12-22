"""Find which options survive a clarification delay."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, main

OWNER = "sales operations"
NEXT = "Confirm the effective deadlines and end-to-end delay at the proposed start."


def evaluate(t, p, cut):
    out = []
    for r in t["windows"]:
        now, delay = r["start_min"], r["delay_min"]
        due = now+delay
        if not 0 <= now-r["checked_min"] <= p["max_age_min"]:
            out.append(finding(r["id"], ["CLOCK_EVIDENCE"], due_min=None))
            continue
        standard, premium = r["standard_until"], r["premium_until"]
        last = lambda end: end-delay-1 if end > delay else None
        out.append(finding(r["id"], [], due_min=due, fallback_now=now < standard,
                           fallback_at_reply=due < standard, premium_at_reply=due < premium,
                           last_safe_start=last(standard), last_premium_start=last(premium),
                           cliff=now < standard <= due))
    active = [r["values"] for r in out if not r["issues"]]
    return out, dict(cliffs=sum(r["cliff"] for r in active), stale=len(out)-len(active),
                     expired=sum(not r["fallback_at_reply"] and not r["premium_at_reply"] for r in active))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
