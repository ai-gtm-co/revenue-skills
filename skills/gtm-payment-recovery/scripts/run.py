"""Separate settled cash, pending attempts and disputed balances."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import days, finding, group, index, main, require

OWNER = "billing operations"
NEXT = "Resolve every unknown attempt against its original key before considering the residual balance."


def evaluate(t, p, cut):
    invoices = index(t["invoices"])
    attempts = group(t["attempts"], "invoice", invoices)
    totals = Counter()
    rows = []
    for key, invoice in invoices.items():
        log = sorted(attempts[key], key=lambda r: r["sequence"])
        require(all(r["sequence"] == i+1 and r["day"] <= cut and
                    (i == 0 or log[i-1]["day"] <= r["day"]) for i, r in enumerate(log)), "HISTORY_GAP")
        cash = sum(r["amount_minor"] for r in log if r["result"] == "settled")
        remaining = invoice["invoiced_minor"]-invoice["credit_minor"]-cash
        uncertain = [r["id"] for r in log if r["result"] == "unknown"]
        last = log[-1] if log else None
        issues = []
        if remaining < 0:
            issues.append("OVERAPPLIED")
        if uncertain:
            issues.append("UNKNOWN_ATTEMPT")
            action = "LOOKUP"
        elif remaining < 0:
            action = "RECONCILE"
        elif invoice["disputed"]:
            action = "DISPUTED"
        elif not remaining:
            action = "SETTLED"
        elif invoice["due"] > cut:
            action = "NOT_DUE"
        elif any(r["result"] == "hard" for r in log):
            action = "HARD_STOP"
        elif not last or last["result"] == "settled":
            action = "RECONCILE"
        elif last["amount_minor"] != remaining:
            action = "RECONCILE"
            issues.append("BALANCE_CHANGED")
        elif len(log) >= p["attempt_cap"]:
            action = "LIMIT"
        elif days(last["day"], cut) < p["cooldown_days"]:
            action = "WAIT"
        else:
            action = "MANUAL_REVIEW"
        totals[action] += max(0, remaining)
        totals["OPEN"] += max(0, remaining)
        totals["CASH"] += cash
        rows.append(finding(key, issues, queue=action, lookup=uncertain, open_minor=max(0, remaining),
                            overapplied_minor=max(0, -remaining), cash_minor=cash, disputed=invoice["disputed"]))
    return rows, dict(lookup_minor=totals["LOOKUP"], open_minor=totals["OPEN"], cash_minor=totals["CASH"],
                      disputed_minor=totals["DISPUTED"], manual_review_minor=totals["MANUAL_REVIEW"],
                      reconcile_minor=totals["RECONCILE"], waiting_minor=totals["WAIT"]+totals["NOT_DUE"],
                      stopped_minor=totals["HARD_STOP"]+totals["LIMIT"])


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
