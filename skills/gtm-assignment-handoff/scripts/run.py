"""Reconcile routing decisions, CRM work items and commercial ownership."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, group, index, main, require

OWNER = "sales operations"
NEXT = "Resolve duplicate work, reinstate named ownership and confirm temporary coverage without changing quota."


def evaluate(t, p, cut):
    requests = index(t["requests"])
    tasks = group(t["tasks"], "request", requests)
    accounts = index(t["accounts"])
    result = []
    duplicates = diverted = held = temporary = 0
    for key, request in requests.items():
        account = accounts.get(request["account"])
        require(account and request["created"] <= cut and request["due"] >= request["created"], "REQUEST_CLOCK")
        owner, rep = account["owner"], request["assignee"]
        permitted = account["permission"] == "allow"
        active = []
        for task in tasks[key]:
            require(request["created"] <= task["opened"] <= cut and
                    ((task["status"] == "open" and task["closed"] is None) or
                     (task["status"] != "open" and task["closed"] and task["opened"] <= task["closed"] <= cut)),
                    "TASK_CLOCK")
            if task["status"] != "cancelled":
                active.append(task)
        reasons = []
        if not permitted:
            if active or rep:
                reasons.append("RESTRICTED_ASSIGNMENT")
        else:
            if not rep:
                reasons.append("UNASSIGNED")
            if owner and rep != owner and (account["cover"] != rep or not account["through"]
                                           or account["through"] < cut):
                reasons.append("OWNER_BYPASS")
            if not active:
                reasons.append("MISSING_TASK")
            if len(active) > 1:
                reasons.append("DUPLICATE_TASK")
                duplicates += len(active) - 1
            if any(r["rep"] != rep for r in active):
                reasons.append("TASK_MISMATCH")
            if any((r["closed"] or cut) > request["due"] for r in active):
                reasons.append("OVERDUE")
        if request["credited"] != account["credit_owner"]:
            diverted += 1
            reasons.append("CREDIT_CHANGE")
        covering = bool(permitted and rep and rep != owner)
        temporary += covering
        held += request["value_minor"] if reasons else 0
        result.append(finding(key, reasons, owner=owner, proposed=rep, temporary=covering,
                              credit_owner=account["credit_owner"], task_ids=[r["id"] for r in active]))
    return result, dict(extra_tasks=duplicates, credit_changes=diverted,
                        proposed_temporary=temporary, held_minor=held)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
