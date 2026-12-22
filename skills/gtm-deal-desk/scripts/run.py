"""Quote margin and approval review. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, bps, require


def evaluate(t, p, cut):
    quotes = index(t["quotes"])
    lines = group(t["lines"], "quote", quotes)
    approvals = group(t["approvals"], "quote", quotes)
    rows, held, ready = [], 0, 0
    for key, quote in quotes.items():
        listed, net, cost = (sum(r[k] for r in lines[key]) for k in ("list", "net", "cost"))
        require(all(a["issued"] <= min(a["through"], cut) for a in approvals[key]), "APPROVAL_CLOCK")
        covered = {a["exception"] for a in approvals[key]
                   if a["revision"] == quote["revision"] and a["issued"] <= cut <= a["through"]}
        issues, needed = [], set()
        if quote["valid_through"] < cut:
            issues.append("QUOTE_EXPIRED")
        if not listed or not net:
            issues.append("PRICE_BASIS")
        if (listed - net) * 10000 > listed * p["max_discount_bps"]:
            needed.add("discount")
        if (net - cost) * 10000 < net * p["min_margin_bps"]:
            needed.add("margin")
        issues.extend("MISSING_" + k.upper() + "_APPROVAL" for k in needed - covered)
        if issues:
            held += net
        else:
            ready += net
        rows.append(finding(key, issues, net_minor=net, discount_bps=bps(listed-net, listed),
                            margin_bps=bps(net-cost, net), exceptions=sorted(needed)))
    return rows, dict(held_net_minor=held, reviewable_net_minor=ready)


OWNER = 'the deal desk'
NEXT = 'Verify the revised quote with the named approval owner and check the exception scope.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
