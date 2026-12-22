"""Flag a measurement break without inferring business causes or future outcomes."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from datetime import datetime
import re

from skillio import command, fields, integer, need, rows, unique


def review(x):
    fields(x,"schema unit complete count as_of basis evidence synthetic values")
    need(x["schema"] == "paired-series/1" and x["unit"] == "USD-cent" and
         type(x["complete"]) is type(x["synthetic"]) is bool,"Series contract")
    fields(x["as_of"], "previous current")
    for v in x["as_of"].values():
        need(type(v) is str and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ",v), "UTC")
        datetime.fromisoformat(v)
    a,b = (x["as_of"][k] for k in ("previous","current"))
    need(a < b,"Observation order")
    fields(x["basis"],"old new")
    for stages in x["basis"].values():
        need(all(type(s) is str and re.fullmatch("[a-z][a-z0-9_-]{0,39}",s) for s in rows(stages,64)),"Stage")
        unique(stages)
    need(set(x["basis"]["old"]) != set(x["basis"]["new"]), "Use the ordinary series")
    refs = rows(x["evidence"],2,0)
    need(all(type(k) is str and re.fullmatch("[a-f0-9]{64}",k) for k in refs), "Reference")
    count = integer(x["count"],0,100000)
    names = "previous_old previous_new current_old current_new"
    fields(x["values"],names)
    po,pn,co,cn = [integer(x["values"][k],0,10**15) for k in names.split()]
    if not x["complete"] or len(refs) != 2 or not count:
        return dict(schema="series-audit/1",state="HOLD",reason="INCOMPLETE",evidence=[],
                    handoff="Ask analytics for the complete paired population and both source references.")
    return dict(schema="series-audit/1",state="REVIEW",reason="MEASUREMENT_BREAK",evidence=refs,
                between=[a,b],unit=x["unit"],as_reported=cn-po,constant_old=co-po,constant_new=cn-pn,
                direction_changes=(co-po)*(cn-pn)<0,forecast=None,cause=None,
                handoff="Label the break between observations. Choose a fixed basis before scoring a forecast.")


if __name__ == "__main__":
    raise SystemExit(command(review,"review.json"))
