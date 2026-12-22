"""Inspect a weekly-review/1 receipt. Ordinary CSV bridging remains separate."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from datetime import datetime
import re

from skillio import command, day, fields, integer, need, rows, unique

CORNERS = "previous_old previous_new current_old current_new"
EFFECTS = "movement_under_old definition_effect_current definition_effect_previous movement_under_new interaction"
BASE = "schema source synthetic unit authority as_of result"
EXTRA = "population rule_stages period rows control snapshot_hash"


def check_amounts(row):
    po,pn,co,cn = (integer(row[k],0,10**15) for k in CORNERS.split())
    expected = (co-po,cn-co,pn-po,cn-pn,(cn-co)-(pn-po))
    actual = tuple(integer(row[k],-2*10**15,2*10**15) for k in EFFECTS.split())
    need(actual == expected, "Inconsistent paths")
    return cn-po


def review(x):
    need(x["schema"] == "weekly-review/1" and x["source"] == "weekly-definition-change-v1" and
         x["unit"] == "USD-cent" and x["authority"] == "none" and type(x["synthetic"]) is bool, "Contract")
    fields(x["as_of"], "previous current")
    for v in x["as_of"].values():
        need(type(v) is str and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ",v), "UTC")
        datetime.fromisoformat(v)
    need(x["as_of"]["previous"] < x["as_of"]["current"],"Cut order")
    r = x["result"]
    if r["status"] == "BLOCKED":
        fields(x,BASE)
        fields(r,"status reason repair decomposition")
        need(r["decomposition"] is None and type(r["repair"]) is str and
             r["reason"] == "INCOMPARABLE_EXPORT_SCOPE","Blocked input")
        return dict(schema="definition-review/1",state="HOLD",reason="INCOMPLETE",evidence=[],
                    handoff="Ask reporting for two complete all-stage exports.")
    fields(x,BASE+" "+EXTRA)
    need(r["status"] == "REVIEW" and r["reason"] == "DEFINITION_CHANGED" and
         x["control"] == "sqlite-agrees" and x["population"] == "paired-all-stages","Unverified receipt")
    fields(x["rule_stages"],"old new")
    for values in x["rule_stages"].values():
        need(all(type(s) is str and re.fullmatch("[a-z][a-z0-9_-]{0,39}",s) for s in rows(values,64)), "Stage")
        unique(values)
    need(set(x["rule_stages"]["old"]) != set(x["rule_stages"]["new"]), "No break")
    fields(x["snapshot_hash"],"previous current")
    refs = [x["snapshot_hash"][k] for k in ("previous","current")]
    need(all(type(k) is str and re.fullmatch("[a-f0-9]{64}",k) for k in refs), "Reference")
    lo,hi = rows(x["period"],2,2)
    need(day(lo) <= day(hi),"Period")
    names = CORNERS+" "+EFFECTS
    fields(r,names+" status reason headline_change primary_path_residual alternate_path_residual primary_path_details")
    delta = check_amounts(r)
    need(integer(r["headline_change"],-10**15,10**15) == delta and
         integer(r["primary_path_residual"]) == integer(r["alternate_path_residual"]) == 0,"Residual")
    detail = rows(r["primary_path_details"],100000)
    audit = rows(x["rows"],100000)
    need(len(detail)==len(audit),"Partial trace")
    ids = []
    for d,item in zip(detail,audit,strict=True):
        fields(item,"deal_id "+names)
        fields(d,"deal_id movement_under_old definition_effect_current")
        key = item["deal_id"]
        need(type(key) is str and re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}",key),"Key")
        ids.append(key)
        check_amounts(item)
        for k,v in d.items():
            need(type(v) is type(item[k]) and item[k]==v, "Detail mismatch")
    unique(ids)
    need(all(r[k] == sum(row[k] for row in audit) for k in names.split()), "Total mismatch")
    series = dict(schema="paired-series/1",unit=x["unit"],complete=True,count=len(ids),
                  as_of=x["as_of"],basis=x["rule_stages"],evidence=refs,synthetic=x["synthetic"],
                  values={k:r[k] for k in CORNERS.split()})
    return dict(schema="definition-review/1",state="REVIEW",reason="RULE_BREAK",evidence=refs,
                headline_minor=delta, move_first=[r["movement_under_old"],r["definition_effect_current"]],
                switch_first=[r["definition_effect_previous"],r["movement_under_new"]],
                interaction_included_minor=r["interaction"],series=series,
                handoff="Ask reporting to name the continuing basis. Do not add the interaction again.")


if __name__ == "__main__":
    raise SystemExit(command(review,"review.json"))
