"""Find cross-arm accounts and hidden campaign overlap."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import days, finding, group, index, main, require

OWNER = "growth measurement"
NEXT = "Audit the shared account links, journey source tags and end-of-window coverage in both arms."


def evaluate(t, p, cut):
    people = index(t["assignments"])
    events = group(t["events"], "person", people)
    parent = {k: k for k in people}

    def root(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    def connect(a, b):
        x, y = root(a), root(b)
        parent[max(x, y)] = min(x, y)

    for same in group(t["assignments"], "account").values():
        for person in same:
            connect(person["id"], same[0]["id"])
    for edge in t["links"]:
        a, b = edge["left"], edge["right"]
        require(a in people and b in people and a != b, "INVALID_LINK")
        if edge["confirmed"]:
            connect(a, b)
    arms = {}
    for k, member in people.items():
        arms.setdefault(root(k), set()).add(member["arm"])
    support = {name: sum(v == {name} for v in arms.values()) for name in ("treatment", "control")}
    results = []
    crossover = incomplete = overlap = 0
    for key, member in people.items():
        require(member["assigned"] <= cut, "NOT_ASSIGNED")
        issues = []
        seen = {e["kind"] for e in events[key] if e["occurred"] <= cut
                and 0 <= days(member["assigned"], e["occurred"]) < p["horizon_days"]}
        if len(arms[root(key)]) > 1:
            issues.append("MIXED_GROUP")
        if min(support.values()) < p["minimum_groups"]:
            issues.append("SPARSE_SUPPORT")
        if not member["complete"] or days(member["assigned"], cut) < p["horizon_days"]:
            issues.append("MISSING_FOLLOW_UP")
            incomplete += 1
        if "overlap" in seen:
            issues.append("OTHER_JOURNEY")
            overlap += 1
        if "target" in seen and member["arm"] == "control":
            issues.append("CONTROL_EXPOSED")
            crossover += 1
        results.append(finding(key, issues, component=root(key), assigned=member["arm"], exposed="target" in seen))
    return results, dict(mixed_groups=sum(len(v)>1 for v in arms.values()), groups=len(arms),
                         independent_control=support["control"], independent_treatment=support["treatment"],
                         crossover=crossover, overlap=overlap, incomplete=incomplete)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
