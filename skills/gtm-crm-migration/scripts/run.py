"""Plan reversible CRM account changes with explicit identity and revision fences."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import days, finding, index, main, require

OWNER = "migration lead"
NEXT = "Resolve every collided identity with the steward and re-export stale target versions."
FIELDS = ("external", "area", "owner", "segment", "updated", "permission", "amount_minor")
RESTRICTION = {"allow": 0, "unknown": 1, "deny": 2}


def identity(row):
    return (row["external"] or "").casefold()


def evaluate(t, p, cut):
    accounts, targets, links = (index(t[k]) for k in ("accounts", "targets", "links"))
    require(links.keys() == accounts.keys(), "INCOMPLETE_CROSSWALK")
    names = Counter(map(identity, accounts.values()))
    existing = Counter(map(identity, targets.values()))
    used = Counter(link["target"].casefold() for link in links.values())
    destinations = Counter(k.casefold() for k in targets)
    owners = index(t["owners"])
    results, actions = [], Counter()
    protected = held = 0
    for key, row in accounts.items():
        link = links[key]
        dest, version = link["target"], link["version"]
        current = targets.get(dest)
        reasons = []
        if not all(row[k] for k in ("external", "owner", "area", "segment")):
            reasons.append("INCOMPLETE_FIELDS")
        if names[identity(row)] > 1 or used[dest.casefold()] > 1:
            reasons.append("COLLISION")
        if (destinations[dest.casefold()] != int(current is not None)
                or existing[identity(row)] != int(current is not None)
                or current and identity(current) != identity(row)):
            reasons.append("TARGET_IDENTITY")
        if (current["version"] if current else 0) != version:
            reasons.append("VERSION_CONFLICT")
        owner = owners.get(row["owner"])
        if not owner or not owner["active"] or owner["area"] != row["area"]:
            reasons.append("OWNER_SCOPE")
        if not 0 <= days(row["updated"], cut) <= p["max_age_days"]:
            reasons.append("SOURCE_AGE")
        after = {k: row[k] for k in FIELDS}
        kept = False
        if current:
            # A migration cannot grant a permission missing on either side.
            after["external"] = current["external"]
            if RESTRICTION[current["permission"]] > RESTRICTION[row["permission"]]:
                after["permission"] = current["permission"]
                kept = True
            if row["updated"] < current["updated"]:
                reasons.append("NEWER_TARGET")
        before = {k: current[k] for k in FIELDS} if current else None
        changes = [k for k in FIELDS if not current or current[k] != after[k]]
        if current and changes and current["updated"] == row["updated"]:
            reasons.append("CONCURRENT_CHANGE")
        if reasons:
            held += row["amount_minor"]
            results.append(finding(key, reasons, action="QUARANTINE", target=dest, plan=None))
            continue
        protected += kept
        action = "CREATE" if not current else "UPDATE" if changes else "KEEP"
        actions[action] += 1
        revision = version + int(bool(changes))
        post = dict(id=dest, version=revision, **after)
        pre = dict(id=dest, version=version, **before) if current else None
        plan = dict(expect=pre, proposed=post, changed_fields=changes,
                    undo=dict(expect=post, restore=pre) if changes else None)
        results.append(finding(key, [], action=action, target=dest, retained_restriction=kept, plan=plan))
    return results, dict(creates=actions["CREATE"], updates=actions["UPDATE"], unchanged=actions["KEEP"],
                         protected=protected, quarantined_minor=held,
                         untouched_targets=len(set(targets) - {r["target"] for r in links.values()}))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
