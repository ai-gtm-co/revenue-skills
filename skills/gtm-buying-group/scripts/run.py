"""Bipartite assignment with explicit Hall obstructions and removal stress tests."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from itertools import combinations

from skillio import command, day, fields, need, rows, token, unique


def match(eligible, without=None):
    held = {}
    def augment(role, seen):
        for person in sorted(eligible[role]):
            if person == without or person in seen:
                continue
            seen.add(person)
            if person not in held or augment(held[person], seen):
                held[person] = role
                return True
        return False
    for role in sorted(eligible):
        augment(role, set())
    return {r:p for p, r in sorted(held.items())}


def barriers(eligible):
    roles = sorted(eligible)
    found = []
    for n in range(1, len(roles)+1):
        for group in combinations(roles, n):
            group = frozenset(group)
            if any(s <= group for s, _ in found):
                continue
            people = set().union(*(eligible[k] for k in group))
            if len(people) < n:
                found.append((group, people))
    return [{"roles":sorted(s), "people":sorted(p), "deficit":len(s)-len(p)} for s, p in found]


def run(doc):
    fields(doc, "as_of roles mandates")
    when = day(doc["as_of"])
    roles = unique(token(k) for k in rows(doc["roles"], 14))
    eligible = {r:set() for r in roles}
    seen, evidence, omitted = set(), {}, []
    for m in rows(doc["mandates"], 500, 0):
        fields(m, "person role state valid until evidence")
        person, role, link = (token(m[x]) for x in ("person", "role", "evidence"))
        pair = (person, role)
        need(role in eligible and pair not in seen, "Unknown role or duplicate mandate")
        seen.add(pair)
        start, end = day(m["valid"]), day(m["until"])
        need(start < end and m["state"] in ("verified","unknown","revoked"), "Check status and dates")
        reason = (m["state"] if m["state"] != "verified" else "future" if when < start else
                  "expired" if when >= end else None)
        if reason:
            omitted.append({"person":person, "role":role, "reason":reason})
        else:
            eligible[role].add(person)
            evidence[pair] = link
    winner = match(eligible)
    critical = [p for p in sorted(winner.values()) if len(match(eligible, p)) < len(winner)]
    return {"covered":len(winner), "required":len(roles), "critical":critical,
            "example":[{"role":r, "person":p, "evidence":evidence[p,r]} for r,p in sorted(winner.items())],
            "obstructions":barriers(eligible) if len(winner) < len(roles) else [], "excluded":omitted}


if __name__ == "__main__":
    raise SystemExit(command(run, "committee.json"))
