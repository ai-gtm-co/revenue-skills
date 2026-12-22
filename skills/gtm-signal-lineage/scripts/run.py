"""Count evidence origins and surface conflicting reports."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, group

OWNER = "account intelligence"
NEXT = "Trace each current report back to its independent origin and review any denial before relying on the signal."


def evaluate(t, p, cut):
    out = []
    for key, rows in group(t["reports"], "case").items():
        require(len({(r["account"], r["event"], r["source"], r["site"], r["body"], r["rule"]) for r in rows}) == 1, "UNRELATED_EVENT")
        require(all(r["withdrawn"] is None or r["withdrawn"] >= r["observed"] for r in rows), "BAD_DATES")
        live = [r for r in rows if r["observed"] <= cut and (r["withdrawn"] is None or r["withdrawn"] > cut)]
        known = [r for r in live if r["verified"]]
        count = len({r["origin"] for r in known if r["position"] == "yes"})
        issues = ["UNVERIFIED_ORIGIN"] if len(live) != len(known) else []
        status = ("CHECK_ORIGIN" if issues else "DISPUTED" if any(r["position"] == "no" for r in known)
                  else "CONFIRMED" if count >= p["minimum_origins"] else "WATCH")
        out.append(finding(key, issues, reports=len(live), origins=count, status=status,
                           copies=len(known)-len({r["origin"] for r in known})))
    states = [r["values"]["status"] for r in out]
    return out, dict(uncertain=states.count("CHECK_ORIGIN"), confirmed=states.count("CONFIRMED"),
                     disputed=states.count("DISPUTED"), watch=states.count("WATCH"),
                     copies=sum(r["values"]["copies"] for r in out))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
