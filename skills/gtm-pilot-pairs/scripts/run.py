"""Exact one-dimensional matching in strata. No treatment assignment."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from collections import defaultdict

from skillio import command, fields, integer, need, rows, token


def pair(block, gap):
    v = sorted(block)
    best, link = [(0,0)], [None]
    for i in range(1, len(v)+1):
        score, matched = best[-1], False
        if i >= 2:
            d = v[i-1][0] - v[i-2][0]
            n, neg = best[i-2]
            if d <= gap and (n+1, neg-d) > score:
                score, matched = (n+1, neg-d), True
        best.append(score)
        link.append(matched)
    i, pairs, rest = len(v), [], []
    while i:
        if link[i]:
            pairs.append({"left":v[i-2][1], "right":v[i-1][1], "gap":v[i-1][0]-v[i-2][0]})
            i -= 2
        else:
            rest.append(v[i-1][1])
            i -= 1
    return list(reversed(pairs)), rest


def run(doc):
    fields(doc, "max_gap units")
    gap = integer(doc["max_gap"])
    seen, blocks, excluded = set(), defaultdict(list), []
    for row in rows(doc["units"]):
        fields(row, "id baseline eligible stratum")
        k, stratum, x = token(row["id"]), token(row["stratum"]), integer(row["baseline"])
        need(type(row["eligible"]) is bool and k not in seen, "Expected one eligibility flag per unit")
        seen.add(k)
        if row["eligible"]:
            blocks[stratum].append((x, k))
        else:
            excluded.append(k)
    result, unmatched = [], []
    for s, values in sorted(blocks.items()):
        pairs, rest = pair(values, gap)
        result.extend({"stratum":s, **p} for p in pairs)
        unmatched.extend(rest)
    return {"pairs":result, "eligible":len(seen)-len(excluded), "paired":2*len(result),
            "unmatched":sorted(unmatched), "excluded":sorted(excluded),
            "totalGap":sum(p["gap"] for p in result), "assigned":False}


if __name__ == "__main__":
    raise SystemExit(command(run, "pilot.json"))
