"""Pair reversals to receipts without mixing currencies."""
from pathlib import Path
import sys
import re

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, group

OWNER = "Revenue accounting"
NEXT = "Obtain the original receipt, currency and reversal reference and tie the lane back to the signed closing balance."


def evaluate(t, p, cut):
    require(p["close_min"] <= p["cut_min"], "REVERSED_CUTS")
    lanes = index(t["balances"])
    index(t["balances"], "hub")
    ledger = group(t["ledger"], "lane", lanes)
    out = []
    for lane, r in lanes.items():
        require(re.fullmatch("[A-Z]{3}", r["currency"]), "CURRENCY")
        rows = [x for x in ledger[lane] if x["effective_min"] < p["close_min"] and x["known_min"] <= p["cut_min"]]
        charges = index([x for x in rows if x["kind"] == "receipt"])
        remaining = {k: x["amount_minor"] for k, x in charges.items()}
        issues = []
        for x in rows:
            if x["currency"] != r["currency"] or not x["verified"] or x["effective_min"] > x["known_min"]:
                issues.append("CHECK_ENTRY")
            key = x["parent"]
            if x["kind"] == "receipt":
                if key is not None:
                    issues.append("RECEIPT_PARENT")
            elif key not in charges or charges[key]["effective_min"] > x["effective_min"]:
                issues.append("MISSING_RECEIPT")
            else:
                remaining[key] -= x["amount_minor"]
                if remaining[key] < 0:
                    issues.append("OVER_REVERSED")
        net = sum(remaining.values())
        if net != r["net_minor"]:
            issues.append("BALANCE_DISAGREES")
        out.append(finding(lane, issues, currency=r["currency"], net_minor=None if issues else net,
                           reversals=len(rows)-len(charges)))
    return out, dict(mismatched=sum(bool(x["issues"]) for x in out),
                     currencies=len({r["currency"] for r in lanes.values()}),
                     reversals=sum(x["values"]["reversals"] for x in out))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
