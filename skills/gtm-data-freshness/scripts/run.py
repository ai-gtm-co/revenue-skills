"""Revenue data readiness. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, require, Hold


def evaluate(t, p, cut):
    from graphlib import CycleError, TopologicalSorter

    nodes = index(t["nodes"])
    parents = {k: set() for k in nodes}
    for e in t["edges"]:
        a, b = e["upstream"], e["downstream"]
        require(a in nodes and b in nodes and a not in parents[b], "DEPENDENCY_KEY")
        parents[b].add(a)
    try:
        order = list(TopologicalSorter(parents).static_order())
    except CycleError:
        raise Hold("CYCLE") from None
    rows, blockers, direct, inherited = [], {}, 0, 0
    for k in order:
        n = nodes[k]
        require(n["watermark"] <= n["loaded"] <= p["cut_minute"], "WATERMARK_ORDER")
        age = p["cut_minute"] - n["watermark"]
        delta = n["actual"] - n["expected"]
        issues = []
        if age > n["max_age"]:
            issues.append("STALE_DATA")
        if delta:
            issues.append("ROW_MISMATCH")
        if any(nodes[source]["loaded"] > n["loaded"] for source in parents[k]):
            issues.append("LOAD_ORDER")
        direct += int(bool(issues))
        sources = {block for source in parents[k] for block in blockers[source]}
        if sources:
            inherited += 1
            issues.append("UPSTREAM_HOLD")
        blockers[k] = sources or ({k} if issues else set())
        rows.append(finding(k, issues, age_minutes=age, row_delta=delta, blocking_roots=sorted(blockers[k])))
    return rows, dict(direct_exceptions=direct, downstream_holds=inherited, nodes=len(rows))


OWNER = 'data operations'
NEXT = 'Recover the earliest failing source watermark and verify the dependent aggregates after a fresh load.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
