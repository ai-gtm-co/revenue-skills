"""Signed order handoff. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group


def evaluate(t, p, cut):
    orders = group(t["orders"], "deal", index(t["deals"]))
    lines = group(t["lines"], "order", index(t["orders"]))
    rows, held, matched = [], 0, 0
    for d in t["deals"]:
        candidates = [o for o in orders[d["id"]] if o["revision"] == d["revision"]]
        issues, gap = [], None
        if len(candidates) != 1:
            issues.append("ORDER_REVISION")
        else:
            order = candidates[0]
            if order["account"] != d["account"]:
                issues.append("CUSTOMER_KEY")
            if not order["signed"] or order["signed"] > min(cut, order["start"]):
                issues.append("SIGNATURE")
            if not order["owner"]:
                issues.append("IMPLEMENTATION_OWNER")
            parts = lines[order["id"]]
            gap = d["amount"] - sum(r["amount"] for r in parts)
            if not parts or gap:
                issues.append("ORDER_VALUE")
        held += d["amount"] if issues else 0
        matched += 0 if issues else d["amount"]
        rows.append(finding(d["id"], issues, won_minor=d["amount"], gap_minor=gap))
    return rows, dict(held_minor=held, matched_minor=matched)


OWNER = 'the order operations lead'
NEXT = 'Compare the source order revision, customer ID and owner assignment with the signed record.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
