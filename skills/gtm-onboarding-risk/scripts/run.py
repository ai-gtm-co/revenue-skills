"""Implementation dependency review. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, require, defaultdict


def evaluate(t, p, cut):
    nodes = index(t["milestones"])
    prior = defaultdict(set)
    children = defaultdict(list)
    for edge in t["edges"]:
        a, b = edge["prior"], edge["later"]
        require(a in nodes and b in nodes and nodes[a]["account"] == nodes[b]["account"], "DEPENDENCY_SCOPE")
        require(a not in prior[b], "DUPLICATE_EDGE")
        prior[b].add(a)
        children[a].append(b)
    remaining = {k: len(prior[k]) for k in nodes}
    ready = [k for k in nodes if not remaining[k]]
    root, rows, blocked, late = {}, [], 0, 0
    while ready:
        key = ready.pop()
        m = nodes[key]
        require(not m["done"] or m["done"] <= cut, "COMPLETION_DATE")
        waiting = [root[a] for a in prior[key] if root[a] is not None]
        issues = []
        if waiting:
            blocked += 1
            issues.append("PREREQUISITE")
        if not m["owner"] and not m["done"]:
            issues.append("MISSING_OWNER")
        if not m["done"] and m["due"] < cut:
            late += 1
            issues.append("OVERDUE")
        if m["done"] and any(not nodes[a]["done"] or nodes[a]["done"] > m["done"] for a in prior[key]):
            issues.append("EARLY_COMPLETION")
        root[key] = min(waiting, key=lambda i: (nodes[i]["due"], i)) if waiting else (
            key if not m["done"] or issues else None)
        rows.append(finding(key, issues, first_open=root[key],
                            owner=nodes[root[key]]["owner"] if root[key] else None))
        for child in children[key]:
            remaining[child] -= 1
            if not remaining[child]:
                ready.append(child)
    require(len(rows) == len(nodes), "CYCLE")
    return rows, dict(blocked=blocked, overdue=late, roots=len({v for v in root.values() if v}))


OWNER = 'implementation operations'
NEXT = 'Verify the first open dependency with its owner and rerun the downstream readiness check.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
