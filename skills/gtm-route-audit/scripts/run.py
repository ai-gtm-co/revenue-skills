"""Maximum coverage, then maximum fit, via successive shortest augmenting paths."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from heapq import heappop, heappush
from skillio import command, fields, integer, need, rows, token, unique


def assign(eligible, room):
    # Nonnegative initial cost per match. At fixed flow 10,000*k is constant.
    source, sink, graph = 0, 1, [[], []]
    def vertex():
        graph.append([])
        return len(graph)-1
    def edge(a, b, cap, cost):
        fwd = [b, len(graph[b]), cap, cost]
        graph[b].append([a, len(graph[a]), 0, -cost])
        graph[a].append(fwd)
        return fwd
    reps = {k:vertex() for k in sorted(room)}
    for rep, v in reps.items():
        edge(v, sink, room[rep], 0)
    marked = {}
    for item, fit in sorted(eligible.items()):
        v = vertex()
        edge(source, v, 1, 0)
        for rep, score in sorted(fit.items()):
            marked[item, rep] = edge(v, reps[rep], 1, 10000-score)
    price = [0]*len(graph)
    while True:
        distance, path = {source:0}, {}
        queue = [(0, source)]
        while queue:
            n, a = heappop(queue)
            if n != distance[a]:
                continue
            for i, (b, _, cap, cost) in enumerate(graph[a]):
                if not cap:
                    continue
                alt = n + cost + price[a] - price[b]
                if b not in distance or alt < distance[b]:
                    distance[b], path[b] = alt, (a, i)
                    heappush(queue, (alt, b))
        if sink not in path:
            break
        for v, d in distance.items():
            price[v] += d
        b = sink
        while b != source:
            a, i = path[b]
            e = graph[a][i]
            e[2] -= 1
            graph[b][e[1]][2] += 1
            b = a
    return {a:r for (a,r), e in marked.items() if e[2] == 0}


def run(doc):
    fields(doc, "reps accounts")
    room, coverage, candidates, reasons = {}, {}, {}, {}
    for r in rows(doc["reps"], 32):
        fields(r, "id regions slots held")
        rep, slots = token(r["id"]), integer(r["slots"], 0, 10000)
        need(rep not in room, "Duplicate rep")
        room[rep] = slots - integer(r["held"], 0, slots)
        coverage[rep] = set(unique(token(x) for x in rows(r["regions"], 100)))
    for a in rows(doc["accounts"], 250):
        fields(a, "id region permission owner fit")
        k, region, owner = token(a["id"]), token(a["region"]), a["owner"]
        need(k not in candidates and k not in reasons, "Deduplicate canonical accounts")
        need(owner is None or token(owner) in room, "Unknown owner")
        need(a["permission"] in ["allow","hold","deny"], "Unknown permission")
        need(type(a["fit"]) is dict and a["fit"].keys() <= room.keys(), "Unknown rep in fit")
        fit = {r:integer(v, 0, 10000) for r,v in a["fit"].items()}
        fit = {r:v for r,v in fit.items() if region in coverage[r] and (not owner or owner == r)}
        if a["permission"] != "allow":
            reasons[k] = a["permission"]
        elif not fit:
            reasons[k] = "no-eligible-route"
        else:
            candidates[k] = fit
    available, greedy = room.copy(), {}
    for k, scores in candidates.items():
        for r in sorted(scores, key=lambda r:(-scores[r], r)):
            if available[r]:
                greedy[k] = r
                available[r] -= 1
                break
    best = assign(candidates, room)
    for key in candidates.keys() - best.keys():
        reasons[key] = "no-free-slot"
    def summary(routes):
        return {"count":len(routes), "totalFit":sum(candidates[k][r] for k,r in routes.items()),
                "assignment":routes}
    return {"firstFit":summary(greedy), "proposed":summary(best), "withheld":dict(sorted(reasons.items())),
            "changed":[k for k in sorted(candidates) if greedy.get(k) != best.get(k)],
            "remaining":{r:n-list(best.values()).count(r) for r,n in room.items()}}


if __name__ == "__main__":
    raise SystemExit(command(run, "routing.json"))
