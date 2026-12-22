"""Compare complete pre-cut weeks, with denominator change attributed explicitly."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from collections import Counter
from datetime import timedelta
from fractions import Fraction
import re

from skillio import command, day, fields, integer, load, money, need, rows, table, token


def run(renewals, usage, mapping=None):
    cfg = load(renewals)
    fields(cfg, "as_of days weeks drop_points currency contracts")
    now, n = day(cfg["as_of"]), integer(cfg["weeks"], 1, 26)
    days, points = integer(cfg["days"], 1, 730), integer(cfg["drop_points"], 1, 100)
    need(re.fullmatch("[A-Z]{3}", cfg["currency"]), "Check the currency code")
    first = now - timedelta(days=now.weekday() + 14*n)
    weeks = [first + timedelta(weeks=i) for i in range(2*n)]
    logs = {}
    for x in table(usage, "account week active eligible health", mapping):
        k = token(x["account"]), day(x["week"])
        need(k[1].weekday() == 0 and k not in logs, "Use one Monday row per account and week")
        need(x["health"] in ("ok","offline","unknown"), "Unknown health label")
        need(all(re.fullmatch("[0-9]{1,9}", x[f]) for f in ("active","eligible")), "Invalid count")
        a, b = int(x["active"]), int(x["eligible"])
        need(a <= b, "Active exceeds eligible")
        logs[k] = (a, b, x["health"])
    items, totals, seen = [], Counter(), set()
    for c in rows(cfg["contracts"]):
        fields(c, "account owner value due contact_allowed incidents")
        k, owner, value = token(c["account"]), token(c["owner"]), money(c["value"])
        need(k not in seen, "Multiple contracts for this account")
        seen.add(k)
        left, incidents = (day(c["due"]) - now).days, integer(c["incidents"])
        need(type(c["contact_allowed"]) is bool, "Review the contact flag")
        if not 0 <= left <= days:
            continue
        pairs = [logs.get((k,w)) for w in weeks]
        unreliable = [w.isoformat() for w, v in zip(weeks, pairs)
                      if not v or not v[1] or v[2] != "ok"]
        delta, metrics, issue = None, [], None
        if not unreliable:
            for segment in (pairs[:n], pairs[n:]):
                a, b = sum(x[0] for x in segment), sum(x[1] for x in segment)
                metrics.append({"active":a, "eligible":b, "rate":a/b})
            old, new = metrics
            delta = 100*(Fraction(new["active"], new["eligible"])-Fraction(old["active"], old["eligible"]))
            if delta <= -points:
                issue = "denominator" if new["active"] >= old["active"] else "adoption"
        queue = "service" if incidents else "instrumentation" if unreliable else issue or "routine"
        items.append({"account":k, "owner":owner, "daysLeft":left, "value":value, "queue":queue,
                      "contact":"verify-before-use" if c["contact_allowed"] else "hold",
                      "criticalIncidents": incidents, "badWeeks":unreliable, "windows":metrics,
                      "points":None if delta is None else float(delta)})
        totals[queue] += value
    return {"currency":cfg["currency"], "unit":"hundredths", "exposureByQueue":dict(totals),
            "firstWeek":first.isoformat(), "lastWeek":weeks[-1].isoformat(),
            "accounts":sorted(items, key=lambda x:(x["daysLeft"],-x["value"],x["account"]))}


if __name__ == "__main__":
    raise SystemExit(command(run, "renewals.json", "usage.csv", csv_mode=True))
