"""Compare observations without treating a failed read as an explicit correction."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from skillio import command, fields, integer, need, rows, token, unique


def review(x):
    fields(x,"schema site allowed known observations drafts")
    need(x["schema"] == "claim-history/1" and type(x["allowed"]) is bool, "Contract")
    def report(state, reason, next_step, evidence=None, **details):
        return dict(schema="claim-change/1",state=state,reason=reason,evidence=evidence or [],
                    handoff=next_step,**details)
    if not x["allowed"]:
        return report("HOLD","SCOPE","Ask the evidence owner to review access.")
    known, site = integer(x["known"]), token(x["site"])
    obs = rows(x["observations"],2048,0)
    for o in obs:
        fields(o,"id site tick kind target source")
        token(o["id"])
        integer(o["tick"])
        need(o["site"] == site and o["kind"] in ("support","missing","timeout","withdraw"), "Scope or kind")
        if o["kind"] in ("support","withdraw"):
            s = o["source"]
            fields(s,"resource revision start end")
            token(s["resource"])
            integer(s["revision"],1)
            need(integer(s["start"]) < integer(s["end"]), "Span")
        else:
            need(o["source"] is None, "A failed read has no source span")
        if o["kind"] == "support":
            need(o["target"] is None, "Unexpected target")
        else:
            token(o["target"])
    unique(o["id"] for o in obs)
    unique(o["tick"] for o in obs)
    drafts = rows(x["drafts"],2048,0)
    for d in drafts:
        fields(d,"id depends")
        token(d["depends"])
    unique(token(d["id"]) for d in drafts)
    current = None
    by_ref, changed, failures = {}, {}, {}
    for o in sorted(obs,key=lambda r:r["tick"]):
        if o["tick"] > known:
            continue
        ref = o["target"]
        if o["kind"] == "support":
            current = o["id"]
            by_ref[current] = o
        else:
            need(ref in by_ref, "No earlier support for this target")
            if o["kind"] == "withdraw":
                need(o["source"]["resource"] == by_ref[ref]["source"]["resource"] and
                     o["source"]["revision"] > by_ref[ref]["source"]["revision"], "Correction lineage")
                changed[ref] = o
            else:
                failures[ref] = o
    stale = sorted(d["id"] for d in drafts if d["depends"] != current or current is None
                   or current in changed or current in failures)
    if current is None:
        return report("HOLD","NO_SUPPORT","Obtain a dated source.",affected=stale)
    prior = by_ref[current]["source"]
    if current in changed:
        event = changed[current]
        return report("HOLD","WITHDRAWN","Retire affected lines. Seek a reviewed replacement.",
                      [current,event["id"]],prior=prior,correction=event["source"],affected=stale)
    if current in failures:
        event = failures[current]
        return report("HOLD","UNAVAILABLE","Preserve the last citation. Retry only within the source budget.",
                      [current,event["id"]],prior=prior,failure=event["kind"],affected=stale)
    return report("REVIEW","SUPPORTED","Check the exact source and dependent drafts with the owner.",
                  [current],prior=prior,affected=stale)


if __name__ == "__main__":
    raise SystemExit(command(review,"review.json"))
