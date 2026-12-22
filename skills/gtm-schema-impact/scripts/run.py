"""Trace a field change to the affected revenue reports."""
from collections import defaultdict, deque
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, index, main, require

OWNER = "analytics engineering"
NEXT = "Review the source field, old units and every dependent owner before changing the contract."


def evaluate(t, p, cut):
    fields, outputs = index(t["fields"]), index(t["outputs"])
    require(fields and outputs and not fields.keys() & outputs.keys(), "NAMESPACE")
    require(len(index(t["fields"], "name")) == len(fields), "COLUMN")
    affected = {}
    unit_changes = removed = 0
    for key, f in fields.items():
        reasons = []
        if f["new_type"] == "missing":
            reasons.append("REMOVED")
            removed += 1
        else:
            if f["old_type"] != f["new_type"]:
                reasons.append("TYPE")
            if f["new_nullable"] and not f["old_nullable"]:
                reasons.append("NULLABLE")
            if f["new_unit"] != f["old_unit"]:
                reasons.append("UNIT")
                unit_changes += 1
        affected[key] = {key: reasons} if reasons else {}
    parents = defaultdict(set)
    children = defaultdict(set)
    for edge in t["dependencies"]:
        a, b = edge["parent"], edge["child"]
        require((a in fields or a in outputs) and b in outputs and a not in parents[b], "EDGE")
        parents[b].add(a)
        children[a].add(b)
    require(set(parents) == outputs.keys(), "UNBOUND_OUTPUT")
    queue = deque(fields)
    rows = []
    while queue:
        key = queue.popleft()
        for child in sorted(children[key]):
            causes = affected.setdefault(child, {})
            causes.update(affected[key])
            parents[child].remove(key)
            if not parents[child]:
                queue.append(child)
                issues = {issue for reasons in causes.values() for issue in reasons}
                rows.append(finding(child, issues, owner=outputs[child]["owner"], roots=causes))
    require(len(rows) == len(outputs), "DEPENDENCY_CYCLE")
    return rows, dict(affected_outputs=sum(bool(r["issues"]) for r in rows),
                      breaking_fields=sum(bool(affected[k]) for k in fields),
                      removed=removed, unit_changes=unit_changes)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
