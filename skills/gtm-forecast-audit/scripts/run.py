"""Worst and best possible label completions, in fixed-point arithmetic."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from collections import defaultdict
from decimal import Decimal
import re

from skillio import command, day, fields, load, need, table, token

SCALE = 1_000_000


def summarize(records):
    n = len(records)
    certain = [x for x in records if x["y"] is not None]
    positive = sum(x["y"] for x in certain)
    pending = n - len(certain)
    expected = sum(x["p"] for x in records)
    lo, hi = positive, positive + pending
    loss_min = loss_max = 0
    for row in records:
        outcomes = [row["y"]] if row["y"] is not None else [0, 1]
        errors = [(row["p"] - y * SCALE)**2 for y in outcomes]
        loss_min += min(errors)
        loss_max += max(errors)
    return {"n":n, "resolved":len(certain), "forecastMean":expected / (SCALE*n),
            "winRate":[lo/n, hi/n], "brier":[loss_min / (SCALE**2*n), loss_max / (SCALE**2*n)],
            "direction": ("over" if expected > hi*SCALE else "under" if expected < lo*SCALE else
                          "equal" if pending == 0 else "undetermined")}


def run(forecast, cutoff, mapping=None):
    cfg = load(cutoff)
    fields(cfg, "freeze horizon as_of")
    freeze, horizon, now = [day(cfg[k]) for k in ("freeze", "horizon", "as_of")]
    need(freeze < horizon and now >= freeze, "Invalid dates for a frozen assessment")
    seen, data, bands, owners = set(), [], defaultdict(list), defaultdict(list)
    for row in table(forecast, "id owner issued probability label reported", mapping):
        key = token(row["id"])
        need(key not in seen, "Repeated forecast for one deal")
        seen.add(key)
        need(day(row["issued"]) <= freeze, "Post-freeze prediction")
        need(re.fullmatch(r"(0(\.[0-9]{1,6})?|1(\.0{1,6})?)", row["probability"]),
             "Use probabilities from zero through one")
        p = int(Decimal(row["probability"])*SCALE)
        need(row["label"] in ("", "0", "1") and bool(row["label"]) == bool(row["reported"]),
             "A final binary label requires a reporting date")
        reported = day(row["reported"]) if row["reported"] else None
        need(reported is None or reported > horizon, "Use final labels adjudicated after the horizon")
        y = int(row["label"]) if reported and reported <= now else None
        record = {"id":key, "p":p, "y":y}
        data.append(record)
        bands[min(4, p*5//SCALE)].append(record)
        owners[token(row["owner"])].append(record)
    need(data, "Empty forecast")
    return {"cut":cfg, "all":summarize(data),
            "bands": [{"from":k/5, "to":(k+1)/5, **summarize(v)} for k, v in sorted(bands.items())],
            "owners": {k:summarize(v) for k, v in sorted(owners.items())},
            "unresolved": sorted(x["id"] for x in data if x["y"] is None)}


if __name__ == "__main__":
    raise SystemExit(command(run, "forecast.csv", "cut.json", csv_mode=True))
