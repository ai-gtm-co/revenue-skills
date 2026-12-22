"""Match skills, regions and uninterrupted demo time."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, group, index, require, main

OWNER = "presales operations"
NEXT = "Confirm the required skill, routing region and first uninterrupted start with the rota owner."


def evaluate(t, p, cut):
    requests, slots = index(t["requests"]), index(t["slots"])
    for roster in group(t["slots"], "specialist").values():
        end = 0
        for s in sorted(roster, key=lambda x: x["start_min"]):
            require(end <= s["start_min"] < s["end_min"], "OVERLAPPING_ROTA")
            end = s["end_min"]
    seen, covered, output = set(), set(), []
    for route in t["routes"]:
        key = route["request"], route["slot"]
        require(key not in seen and key[0] in requests and key[1] in slots, "ROUTE_MAP")
        seen.add(key)
        r, s = requests[key[0]], slots[key[1]]
        require(r["ready_min"] < r["due_min"], "REQUEST_WINDOW")
        start = max(r["ready_min"], s["start_min"])
        finish = start + r["minutes"]
        slack = min(s["end_min"], r["due_min"]) - finish
        issues = [code for violation, code in (
            (r["need"] != s["skill"], "SKILL"), (r["region"] != s["region"], "REGION"),
            (finish > r["due_min"], "CUSTOMER_DEADLINE"), (finish > s["end_min"], "SLOT_END")) if violation]
        if not issues:
            covered.add(key[0])
        output.append(finding(route["id"], issues, start_min=start, finish_min=finish, slack_min=slack))
    require({k[0] for k in seen} == requests.keys() and output, "MISSING_ROUTE")
    blocked = sum(bool(row["issues"]) for row in output)
    return output, dict(eligible_routes=len(output)-blocked, blocked_routes=blocked,
                        uncovered_requests=len(requests)-len(covered),
                        worst_shortfall_min=max(0, -min(row["values"]["slack_min"] for row in output)))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
