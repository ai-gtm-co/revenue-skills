"""Review a dated signal lineage. Never convert a stale alert into outreach."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from datetime import timedelta

from skillio import command, day, fields, integer, need, rows, token, unique


def review(x):
    fields(x,"schema allowed as_of renewal threshold_bps max_days signals coverage")
    need(x["schema"] == "signal-correction/1" and type(x["allowed"]) is bool, "Contract")
    if not x["allowed"]:
        return dict(schema="renewal-check/1",state="HOLD",reason="SCOPE",evidence=[],
                    handoff="Ask the renewal owner to confirm scope.")
    today, renewal = day(x["as_of"]), day(x["renewal"])
    need(today <= renewal,"Renewal passed")
    age, threshold = integer(x["max_days"],1,365), integer(x["threshold_bps"],1,10000)
    c = x["coverage"]
    fields(c,"from through ok id")
    start, stop = day(c["from"]), day(c["through"])
    need(start <= stop and type(c["ok"]) is bool, "Coverage")
    token(c["id"])
    signals = rows(x["signals"],256,0)
    for s in signals:
        fields(s,"id effective known drop_bps replaces")
        need(day(s["effective"]) <= day(s["known"]), "Observation order")
        integer(s["drop_bps"],-10000,10000)
        if s["replaces"] is not None:
            token(s["replaces"])
    unique(token(r["id"]) for r in signals)
    unique(r["known"] for r in signals)
    prior = None
    history = []
    for s in sorted(signals,key=lambda r:r["known"]):
        if day(s["known"]) > today:
            continue
        need(s["replaces"] == (prior["id"] if prior else None) and
             (prior is None or prior["effective"] == s["effective"]), "Broken correction chain")
        history.append(s)
        prior = s
    gaps = []
    if not history:
        gaps.append("usage")
    if not c["ok"] or not start <= today <= stop or (prior and not start <= day(prior["effective"]) <= stop):
        gaps.append("coverage")
    if prior and (today-day(prior["effective"])).days >= age:
        gaps.append("fresh_observation")
    def flag(row):
        return "FLAG" if row["drop_bps"] >= threshold else "BELOW_THRESHOLD"
    due = min(renewal,today+timedelta(days=1)) if gaps else min(
        renewal,day(prior["effective"])+timedelta(days=age),stop+timedelta(days=1),today+timedelta(days=7))
    return dict(schema="renewal-check/1",state="HOLD" if gaps else "REVIEW",
                reason="MISSING_EVIDENCE" if gaps else "CORRECTED" if len(history)>1 else "OBSERVED",
                earlier=flag(history[-2]) if len(history)>1 else None,
                current=flag(prior) if not gaps else None,
                delta_bps=history[-1]["drop_bps"]-history[-2]["drop_bps"] if len(history)>1 else None,
                known_through=x["as_of"],missing=gaps,next_review=due.isoformat(),
                evidence=[s["id"] for s in history]+[c["id"]],
                handoff="Ask operations to repair the missing window." if gaps else
                        "Review the corrected threshold with the renewal owner. No outreach.")


if __name__ == "__main__":
    raise SystemExit(command(review,"review.json"))
