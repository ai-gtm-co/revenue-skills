"""Bridge recurring exposure to the current renewal book."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import bps, finding, index, require, main

OWNER = "forecast lead"
NEXT = "Reconcile the contract date, expiring balance and terminal outcome with the forecast owner."


def evaluate(t, p, cut):
    book = index(t["forecast"])
    require(book.keys() == index(t["base"]).keys() and cut <= p["through"], "COHORT")
    out = []
    base = kept = possible = exposure = expansion = 0
    for row in t["base"]:
        key, start = row["id"], row["starting_minor"]
        f = book[key]
        status, new = f["status"], f["replacement_minor"]
        difference = f["expiring_minor"] - start
        issues = []
        if f["renews"] != row["renews"] or not cut <= row["renews"] <= p["through"]:
            issues.append("COHORT_DATE")
        if f["observed"] > cut:
            issues.append("FUTURE_READBACK")
        if difference:
            issues.append("EXPIRING_AMOUNT")
        valid = {"open": new is None, "renewed": new is not None and new > 0, "churned": new == 0}
        if not valid[status]:
            issues.append("OUTCOME_SHAPE")
        base += start
        if not issues:
            if status == "open":
                exposure += start
                possible += min(start, row["standard_minor"])
            else:
                kept += min(start, new)
                expansion += max(0, new-start)
        out.append(finding(key, issues, gap_minor=difference, status=status if not issues else None))
    clear = not any(r["issues"] for r in out)
    return out, dict(starting_minor=base, open_minor=exposure if clear else None,
                     net_gap_minor=sum(r["values"]["gap_minor"] for r in out),
                     gross_gap_minor=sum(abs(r["values"]["gap_minor"]) for r in out),
                     minimum_bps=bps(kept, base) if clear else None,
                     maximum_bps=bps(kept+possible, base) if clear else None,
                     expansion_minor=expansion if clear else None)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
