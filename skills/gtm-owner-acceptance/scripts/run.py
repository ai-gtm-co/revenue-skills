"""Keep the prior owner until a handoff is acknowledged."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group

OWNER = "Revenue routing"
NEXT = "Ask routing operations for a dated acceptance receipt and reconcile the chain from the prior owner."


def evaluate(t, p, cut):
    accounts = index(t["accounts"])
    offers = group(t["offers"], "request", accounts)
    now, output = p["cut_min"], []
    for key, r in accounts.items():
        pending, owner, changes, issues = 0, r["initial"], [], []
        for row in offers[key]:
            sent, ack, known = (row[k + "_min"] for k in ("offered", "accepted", "known"))
            if (ack is None) != (known is None) or ack is not None and not sent <= ack <= known:
                issues.append("CHECK_ACK_CLOCK")
            elif sent <= now:
                if known is None or known > now:
                    pending += 1
                else:
                    changes.append(row)
        seen = set()
        for row in sorted(changes, key=lambda x: (x["accepted_min"], x["id"])):
            if row["accepted_min"] in seen or not row["verified"]:
                issues.append("CHECK_RECEIPT")
            if row["origin"] != owner or row["target"] == owner:
                issues.append("BROKEN_CHAIN")
            owner = row["target"]
            seen.add(row["accepted_min"])
        output.append(finding(key, issues, owner=None if issues else owner, pending=pending,
                              moved=not issues and owner != r["initial"]))
    return output, dict(pending=sum(x["values"]["pending"] for x in output),
                        moved=sum(x["values"]["moved"] for x in output),
                        disputed=sum(bool(x["issues"]) for x in output))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
