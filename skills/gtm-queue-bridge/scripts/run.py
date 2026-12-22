"""Separate a measurement change from a smaller queue."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, bps

OWNER = "Service analytics"
NEXT = "Check both historical counts with the metric owner and confirm which obligations the weekly display included."


def evaluate(t, p, cut):
    require(p["close_min"] <= p["cut_min"], "REVERSED_CUTS")
    index(t["weeks"], "hub")
    out = []
    for r in t["weeks"]:
        valid = r["verified"] and all(r[k+"_primary"] <= r[k+"_all"] for k in ("prior", "current"))
        old, new = r["prior_rule"], r["current_rule"]
        base, reported, now = r["prior_"+new], r["prior_"+old], r["current_"+new]
        common, effect = now - base, base - reported
        require(common + effect == now - reported, "BRIDGE")
        values = dict(headline=now-reported, basis_effect=effect, same_basis=common, changed=old != new,
                      improvement_bps=bps(-common, base) if old == new else None)
        out.append(finding(r["id"], [] if valid else ["CHECK_PARALLEL_COUNTS"],
                           **(values if valid else {k: None for k in values})))
    return out, dict(breaks=sum(x["values"]["changed"] is True for x in out),
                     withheld=sum(x["values"]["improvement_bps"] is None for x in out),
                     comparable=sum(x["values"]["improvement_bps"] is not None for x in out))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
