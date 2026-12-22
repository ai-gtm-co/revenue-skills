"""Exact, small-window investment frontier for declined requests."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
import re

from skillio import command, day, fields, integer, need, rows, token, unique


@dataclass(frozen=True, slots=True)
class Line:
    base: int                 # active, uncommitted contribution
    slope: int                # revived contribution at full realization
    spend: int = 0            # shared changes charged once
    units: int = 0
    mask: int = 0
    plan: tuple = ()

    @property
    def intercept(self):
        return self.base - self.spend

    def score(self, x):
        return self.intercept + self.slope * x

    def tie(self):
        # At a crossing prefer less dependence on recovered demand.
        return self.slope, self.spend, self.units, len(self.plan), self.plan


def envelope(lines):
    """Upper envelope on [0,1]. At an exact crossing the lower slope wins."""
    ranked = sorted(lines, key=lambda p: (p.slope, -p.intercept, p.tie()))
    hull = []
    for p in ranked:
        if hull and p.slope == hull[-1][1].slope:
            continue
        while hull:
            start, last = hull[-1]
            cross = Fraction(last.intercept - p.intercept, p.slope - last.slope)
            if start is None or cross > start:
                break
            hull.pop()  # no point where this intermediate slope wins
        hull.append((cross if hull else None, p))
    for i, (start, p) in enumerate(hull):
        end = hull[i+1][0] if i+1 < len(hull) else Fraction(1)
        if end >= 0 and (start is None or start < 1):
            yield max(Fraction(0), start or Fraction(0)), min(Fraction(1), end), p


def evaluate(doc):
    fields(doc, "version as_of currency capacity committed setup_budget realization_bps changes requests")
    now = day(doc["as_of"])
    need(doc["version"] == "gtm.reopen/1" and re.fullmatch("[A-Z]{3}", doc["currency"]),
         "Expected gtm.reopen/1 and one three-letter uppercase currency")
    free = integer(doc["capacity"], 0, 200) - integer(doc["committed"], 0, doc["capacity"])
    budget = integer(doc["setup_budget"])
    chosen = Fraction(integer(doc["realization_bps"], 0, 10000), 10000)
    changes = rows(doc["changes"], 10, 0)
    unique(token(c["id"]) for c in changes)
    index, charges, clear = {}, [], set()
    for i, c in enumerate(sorted(changes, key=lambda c: c["id"])):
        fields(c, "id cost clearance until")
        index[c["id"]] = 1 << i
        charges.append(integer(c["cost"]))
        need(c["clearance"] in ("cleared", "blocked", "unknown"), "Check change clearance")
        fresh = now < day(c["until"])
        if c["clearance"] == "cleared" and fresh:
            clear.add(c["id"])
    prices = [sum(c for j, c in enumerate(charges) if mask & (1 << j))
              for mask in range(1 << len(index))]
    requests = rows(doc["requests"], 100)
    unique(token(r["id"]) for r in requests)
    excluded, groups, kind = [], [], {}
    for r in sorted(requests, key=lambda r: r["id"]):
        fields(r, "id kind permission until evidence paths")
        key = r["id"]
        kind[key] = r["kind"]
        need(kind[key] in ("open", "declined"), "Unknown request kind")
        need(r["permission"] in ("permitted", "suppressed", "unknown"), "Check internal review permission")
        reasons = []
        if r["permission"] != "permitted":
            reasons.append("restricted")
        if now >= day(r["until"]):
            reasons.append("expired")
        if r["evidence"] is None:
            reasons.append("unverified")
        else:
            token(r["evidence"])
        paths = rows(r["paths"], 8)
        unique(token(a["id"]) for a in paths)
        valid = []
        for a in sorted(paths, key=lambda a: a["id"]):
            fields(a, "id units contribution requires")
            units = integer(a["units"], 1, 200)
            contribution = integer(a["contribution"], 1, 10**10)
            ids = unique(token(i) for i in rows(a["requires"], 10, 0))
            need(set(ids) <= index.keys(), "Unknown change")
            need((kind[key] == "declined") == bool(ids), "Only declined requests require a change")
            mask = sum(index[i] for i in ids)
            if reasons:
                continue
            why = []
            if set(ids) - clear:
                why.append("uncleared-change")
            if prices[mask] > budget:
                why.append("setup-budget")
            if units > free:
                why.append("capacity")
            if why:
                excluded.append({"request": key, "path": a["id"], "reasons": why})
            else:
                valid.append((key, a["id"], units, contribution, mask))
        if reasons:
            excluded.append({"request": key, "reasons": reasons})
        if valid:
            groups.append(valid)

    # One layer per request. The state signature includes all activated changes.
    states = {(0, 0): [Line(0, 0)]}
    transitions = 0
    for group in groups:
        nxt = defaultdict(list)
        for (used, mask), prior in states.items():
            nxt[used, mask].extend(prior)
            transitions += len(prior) * (len(group) + 1)
            need(transitions <= 600000, "Split into smaller independent windows")
            for request, path, w, value, change in group:
                union = mask | change
                if w + used > free or prices[union] > budget:
                    continue
                add, recovery = (0, value) if change else (value, 0)
                nxt[used + w, union].extend(
                    Line(p.base + add, p.slope + recovery, prices[union], used + w, union,
                         p.plan + ((request, path),)) for p in prior)
        states = {s: [p for _, _, p in envelope(lines)] for s, lines in nxt.items()}

    frontier = list(envelope([p for lines in states.values() for p in lines]))
    base = frontier[0][2]
    selected = next(p for _, end, p in frontier if chosen <= end)

    def label(p):
        return {"paths": [{"request": k, "path": a} for k, a in p.plan],
                "changes": [k for k, bit in index.items() if p.mask & bit],
                "spent": p.spend, "units": p.units, "retained": p.base,
                "recoveredAtFull": p.slope}

    def ratio(f):
        return {"numerator": f.numerator, "denominator": f.denominator}

    def thresholds():
        for i, (start, end, p) in enumerate(frontier):
            yield {"from": ratio(start), "includeFrom": i == 0, "through": ratio(end), **label(p)}

    displaced = sorted({k for k, _ in base.plan} - {k for k, _ in selected.plan})
    need(base.slope == 0 and base.spend == 0, "Baseline check")
    required = Fraction(base.base - selected.intercept, selected.slope) if selected.slope else None
    # At 0, baseline wins even if there is a tie. Every later segment has
    # positive slope and strictly beats the baseline in its open interior.
    return {
        "currency": doc["currency"], "unit": "whole", "asOf": doc["as_of"],
        "freeUnits": free, "committed": doc["committed"], "excluded": excluded,
        "baseline": label(base), "selected": label(selected), "displaced": displaced,
        "at": ratio(chosen), "value": ratio(selected.score(chosen)),
        "gain": ratio(selected.score(chosen) - base.base),
        "lockedGainIfZero": selected.intercept - base.base,
        "breakEvenLocked": ratio(required) if required is not None else None,
        "firstStrictGainAbove": ratio(frontier[0][1]) if len(frontier) > 1 else None,
        "frontier": list(thresholds()),
    }


if __name__ == "__main__":
    raise SystemExit(command(evaluate, "window.json"))
