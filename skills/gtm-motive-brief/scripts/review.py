"""Compare two visible projections without exposing private premises or claiming intent."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from motivegraph import MotiveGraph
from skillio import command, fields, integer, need, token


def review(x):
    fields(x,"schema allowed case purpose premise before known effective graph")
    need(x["schema"] == "brief-change/1" and type(x["allowed"]) is bool, "Contract")
    unavailable = dict(schema="brief-review/1",state="HOLD",reason="SCOPE",evidence=[],
                       handoff="Ask the context owner for a permitted premise.")
    if not x["allowed"]:
        return unavailable
    key = token(x["premise"])
    need(integer(x["effective"]) <= integer(x["before"]) < integer(x["known"]), "Clock")
    owner = MotiveGraph(x["graph"])
    def snapshot(known):
        return owner.project(x["case"],x["purpose"],known,x["effective"])
    before, after = snapshot(x["before"]), snapshot(x["known"])
    if key not in after["register"]:
        return unavailable
    a,b = ({f["claim"]:f for f in v["facts"]} for v in (before,after))
    changed = sorted(k for k in a.keys()|b.keys() if a.get(k) != b.get(k))
    statements = [{k:f[k] for k in ("claim","from","predicate","to")} for f in b.values()]
    evidence = sorted({e["observation"] for f in b.values() for e in f["evidence"]})
    return dict(schema="brief-review/1",state="HOLD" if key not in b else "REVIEW",
                reason="SUPPORTED" if key in b else "PREMISE_LOST" if key in a else "UNRESOLVED",
                changed=changed, supported=statements,unknown=[] if key in b else [key],evidence=evidence,
                handoff="Review supported relationships only. Buyer intent remains unknown." if key in b else
                        "Wait for current evidence for the premise. Retain independently supported facts.")


if __name__ == "__main__":
    raise SystemExit(command(review,"review.json"))
