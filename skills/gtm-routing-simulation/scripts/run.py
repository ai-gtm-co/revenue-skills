"""Compare two territory plans with deadline-aware, priority-preserving slot matching."""
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, index, main, require

OWNER = "inbound operations"
NEXT = "Resolve uncovered territories and protected assignments. Compare the leads displaced by each change."


def plan(t, rows, accounts, minute, scenario):
    seats = index(t[scenario])
    coverage = defaultdict(set)
    for rule in t["coverage"]:
        if rule[scenario]:
            require(rule["rep"] in seats, "UNKNOWN_REP")
            coverage[rule["area"], rule["segment"]].add(rule["rep"])
    available = {}
    for rep, seat in seats.items():
        require(seat["opens"] < seat["closes"] and seat["reserved"] <= seat["slots"], "SEAT_PLAN")
        start = max(minute, seat["opens"])
        available[rep] = [(start + i * seat["minutes"], rep) for i in range(seat["reserved"], seat["slots"])
                          if start + (i + 1) * seat["minutes"] <= seat["closes"]]
    options, reasons = {}, {}
    for row in rows:
        key = row["id"]
        account = accounts[row["account"]]
        allowed = coverage[account["area"], account["segment"]]
        named = account["named"]
        if account["permission"] != "allow":
            reasons[key] = "EXCLUDED"
        elif named and named not in allowed:
            reasons[key] = "NAMED_OWNER_UNAVAILABLE"
        elif not allowed:
            reasons[key] = "TERRITORY_GAP"
        else:
            slots = [slot for rep in ([named] if named else allowed) for slot in available[rep]]
            options[key] = sorted(slot for slot in slots if slot[0] <= row["due"])
            if not options[key]:
                reasons[key] = "DEADLINE" if slots else "NO_CAPACITY"

    # Augmenting paths let a flexible earlier lead move without losing its place.
    # Process by policy order. Once matched, a lead can never be displaced into overflow.
    occupants = {}
    def place(key, seen):
        candidates = [s for s in options[key] if s not in seen]
        for slot in candidates:
            if slot not in occupants:
                occupants[slot] = key
                return True
        for slot in candidates:
            if slot in seen:
                continue
            seen.add(slot)
            if place(occupants[slot], seen):
                occupants[slot] = key
                return True
        return False

    for row in rows:
        key = row["id"]
        if key not in reasons and not place(key, set()):
            reasons[key] = "CONTENDED"
    placed = {key: (rep, when) for (when, rep), key in occupants.items()}
    require(len(placed) == len(occupants) and len(placed) + len(reasons) == len(rows), "ALLOCATION")
    return {row["id"]: dict(status=reasons.get(row["id"], "PLANNED"),
                            rep=placed.get(row["id"], (None, None))[0],
                            minute=placed.get(row["id"], (None, None))[1]) for row in rows}


def evaluate(t, p, cut):
    accounts, minute = index(t["accounts"]), p["minute"]
    rows = sorted(t["leads"], key=lambda r: (-r["priority"], r["due"], -r["value_minor"], r["arrived"], r["id"]))
    require(len({r["account"] for r in rows}) == len(rows), "MULTIPLE_OPEN_REQUESTS")
    require(all(r["account"] in accounts and r["arrived"] <= minute and r["due"] >= r["arrived"]
                for r in rows), "LEAD_SCOPE")
    baseline, proposal = [plan(t, rows, accounts, minute, scenario) for scenario in ("baseline", "proposal")]
    result = []
    added = lost = reassigned = excluded = risk = delta = 0
    for rank, row in enumerate(rows, 1):
        key = row["id"]
        first, last = baseline[key], proposal[key]
        had, has = first["rep"] is not None, last["rep"] is not None
        added += has and not had
        lost += had and not has
        reassigned += had and has and first["rep"] != last["rep"]
        excluded += last["status"] == "EXCLUDED"
        failed = last["status"] not in ("EXCLUDED", "PLANNED")
        risk += row["value_minor"] if failed else 0
        delta += (int(has) - int(had)) * row["value_minor"]
        result.append(finding(key, [last["status"]] if failed else [], rank=rank, account=row["account"],
                              baseline=first, proposal=last, slack=row["due"] - last["minute"] if has else None))
    return result, dict(baseline_placed=sum(x["rep"] is not None for x in baseline.values()),
                        proposed_placed=sum(x["rep"] is not None for x in proposal.values()),
                        newly_placed=added, displaced=lost, changed_reps=reassigned, excluded=excluded,
                        unplaced_minor=risk, coverage_delta_minor=delta)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
