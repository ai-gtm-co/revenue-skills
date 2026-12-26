"""Replay both sides of a local route comparison before reporting any work."""
from agent import Problem, decode, read, record
import connect
from route_evidence import digest, pin, snapshot

# Report explicit counts only on held steps. A count never decides the step's state.
HOLD_COUNTS = {
    "approval-graph": ("recheck", "must_wait"),
    "crm-diff": ("issues", "population_issues"),
    "deal-triage": ("waiting", "overdue", "overdue_without_reviewer"),
    "lead-routing": ("linked_cases_waiting", "unmatched_arrivals", "overdue_linked_without_reviewer"),
    "reply-desk": ("held", "overdue", "uncertain"),
    "revenue-skills": ("duplicate_groups", "distinct_affected", "total_issue_flags"),
    "weekly-close": ("open_items",),
}


def unverified(reason, remedy):
    error = Problem(reason, remedy)
    error.data["state"] = "UNVERIFIED"
    raise error


def index(rows, field="task_key"):
    result = {}
    if isinstance(rows, list):
        for row in rows:
            key = row.get(field) if isinstance(row, dict) else None
            if not isinstance(key, str) or not key or key in result:
                unverified("AMBIGUOUS_TASKS", "Use a complete route with distinct tools and stable task keys.")
            result[key] = row
    if not result:
        unverified("AMBIGUOUS_TASKS", "Supply every step of a scoped review.")
    return result


def canonical(document):
    """Only the keyed collections may be reordered. Validate the entire saved envelope too."""
    receipt = document.get("receipt", document)
    proof = dict(receipt, steps=index(receipt.get("steps")))
    if "receipt" not in document:
        return proof
    return dict(document, receipt=proof, actions=index(document.get("actions")),
                steps=index(document.get("steps"), "tool"))


class SavedReview:
    def __init__(self, pair, reference):
        self.path, self.folder = pair
        self.reference = reference
        self.raw = read(self.path)
        document = decode(self.raw)
        self.wrapped = isinstance(document, dict) and "receipt" in document
        receipt = document["receipt"] if self.wrapped else document
        if (not isinstance(receipt, dict) or receipt.get("schema") != "review-route/2"
                or not isinstance(receipt.get("route"), str) or receipt["route"] not in connect.ROUTES
                or (self.wrapped and document.get("schema") != "revenue-agent/1")):
            raise Problem("RECEIPT", "Use a review-route/2 receipt or the full result of run --save.")
        self.route = receipt["route"]
        self.inputs = receipt.get("inputs")
        self.evidence = receipt.get("evidence_sha256")
        self.expected = digest(canonical(document))

    def replay(self, base):
        current = connect.review(base, self.route, self.folder, self.reference)
        if current["state"] not in ("REVIEW", "HOLD"):
            unverified(current.get("reason") or "INCOMPLETE_ROUTE", "Resolve unverified steps and links first.")
        proof = current["receipt"]
        if self.evidence != proof["evidence_sha256"]:
            unverified("STALE_RECEIPT", "Restore the original packet, reference and tool revisions for each side.")
        if self.expected != digest(canonical(current if self.wrapped else proof)):
            unverified("RECEIPT_MISMATCH", "The saved review differs from its replay. Check the original receipt.")
        context = proof["context"]
        relationship = proof["relationship"]
        if not context or relationship["state"] == "UNVERIFIED":
            unverified("RELATIONSHIP_UNVERIFIED", "Supply a scoped review with verified route links.")
        if relationship["state"] == "SHARED_CONTEXT" and relationship["shared"]["reference"] != context["case_id"]:
            unverified("CASE_LINK", "The declared case must identify the shared branch reference.")
        return current

    def checked_scopes(self, sources, versions):
        # The first packet, reference or saved result can change while the second route runs.
        files = snapshot(self.folder, self.route, connect.ROUTES[self.route], connect.PAIRED.get(self.route),
                         sources, self.reference)
        inputs = {name: digest(data) for name, data in files.items()}
        if read(self.path) != self.raw or digest([self.route, inputs, versions]) != self.evidence:
            unverified("INPUT_CHANGED", "An input changed during comparison. Freeze both reviews and retry.")
        # Compare each source with itself. Independent tools can have different populations.
        scopes = {}
        for name, data in files.items():
            if "/" in name and name.endswith(".json"):
                source = decode(data)
                if isinstance(source, dict):
                    for field in ("scope", "case_id", "currency"):
                        if field in source:
                            scopes[name, field] = source[field]
        return scopes


def identity(result):
    proof = result["receipt"]
    context, shared = proof["context"], proof["relationship"]["shared"]
    binding = next((s["binding"] for s in result["steps"] if "binding" in s), {})
    population = shared.get("population", {})
    return (context["scope"], context["case_id"], shared.get("reference"), shared.get("event"),
            population.get("workspace"), population.get("source"), population.get("staged"),
            shared.get("approval_id"), binding.get("identity"), binding.get("clock"), binding.get("unit"))


def task_view(task, step):
    facts = step.get("decision", step)["facts"]
    blockers = {}
    if task["state"] == "HOLD":
        counts = {name: facts[name] for name in HOLD_COUNTS.get(task["tool"], ()) if name in facts}
        blockers = dict(codes=[task["reason"] or "HOLD", *facts.get("reasons", [])], counts=counts)
        if "population" in step:
            blockers["codes"] += step["population"]["reasons"]
    view = dict(state=task["state"], owner=task["owner"], blockers=blockers, next=task["next"])
    if task["tool"] == "deal-desk":
        view["requested_wait_minutes"] = facts.get("requested_wait_minutes")
    return view


def step_evidence(task, step):
    # An assignment is part of the route edition, not a change to every step's inputs.
    return (task["control_sha256"], step.get("decision", step)["input_sha256"],
            step.get("mapping_sha256"), step.get("source_sha256"), step.get("population"))


def difference(before, after):
    old, new = index(before["actions"]), index(after["actions"])
    if old.keys() != new.keys() or any(old[k]["tool"] != new[k]["tool"] for k in old):
        unverified("AMBIGUOUS_TASKS", "Compare the same set of route tasks.")
    left, right = index(before["steps"], "tool"), index(after["steps"], "tool")
    changes, held = [], []
    for key, task in new.items():
        tool = task["tool"]
        previous, current = task_view(old[key], left[tool]), task_view(task, right[tool])
        evidence = step_evidence(old[key], left[tool]) != step_evidence(task, right[tool])
        if evidence or previous != current:
            changes.append(dict(task_key=key, tool=tool, before=previous, after=current,
                                reassigned=previous["owner"] != current["owner"], evidence_changed=evidence,
                                state_changed=previous["state"] != current["state"],
                                blockers_changed=previous["blockers"] != current["blockers"]))
        if current["state"] == "HOLD":
            held.append(dict(task_key=key, tool=tool, **current))
    # Use the replay's route priority for the next owner, never the supplied array order.
    first = next(task for task in new.values() if task["state"] == after["state"])
    a, b = before["receipt"], after["receipt"]
    names = a["inputs"].keys() | b["inputs"].keys()
    return record(comparison="review-route-comparison/1", route=b["route"], relationship=b["relationship"]["state"],
                  state=b["state"], before=a["state"], after=b["state"], approval="NOT_GRANTED",
                  evidence_changed=a["evidence_sha256"] != b["evidence_sha256"],
                  before_evidence_sha256=a["evidence_sha256"], after_evidence_sha256=b["evidence_sha256"],
                  changed_inputs=sorted(n for n in names if a["inputs"].get(n) != b["inputs"].get(n)),
                  changes=changes, held=held, next_owner=first["owner"], next_task_key=first["task_key"],
                  next=first["next"])


def replay_reviews(base, reviews):
    """Hold results until every cut has replayed and earlier files have been rechecked."""
    route = reviews[0].route
    if any(review.route != route for review in reviews):
        raise Problem("ROUTE", "Compare two reviews of the same route.")
    if route != "terms" and any(review.reference for review in reviews):
        raise Problem("ARGUMENTS", "Supply offer references only for terms.")
    if route == "terms" and not all(review.reference for review in reviews):
        unverified("REFERENCE_PATH", "Supply --before-reference and --after-reference for terms.")
    results = [review.replay(base) for review in reviews]
    tools = connect.ROUTES[route]
    linked = "population" in results[0]["receipt"]["relationship"]["shared"]
    versions = pin(base, connect.ROOT, tools, connect.MODULES, linked)
    sources = connect.sources_for(base, tools, connect.PAIRED.get(route))
    identities = [(identity(result), review.checked_scopes(sources, versions))
                  for result, review in zip(results, reviews)]
    if any(item != identities[0] for item in identities[1:]):
        raise Problem("SCOPE", "Compare the same case, source scopes, currencies and linked decision identities.")
    return results, versions


def compare(base, before, after, before_reference=None, after_reference=None):
    reviews = [SavedReview(before, before_reference), SavedReview(after, after_reference)]
    results, _ = replay_reviews(base, reviews)
    return difference(*results)


def blocker_text(blockers):
    if not blockers:
        return "none"
    return ", ".join([*blockers["codes"], *(f"{k}={v}" for k, v in blockers["counts"].items())])


def brief(result):
    if "comparison" not in result:
        yield f"{result['state']}  |  {result['reason']}  |  {result['next']}"
        return
    yield f"{result['route']}  {result['before']} -> {result['after']}  |  {result['relationship']}"
    if result["evidence_changed"]:
        yield "Route evidence changed  |  " + ", ".join(result["changed_inputs"])
    else:
        yield "Route evidence unchanged"
    if not result["changes"]:
        yield "No task changes. No new work."
    for change in result["changes"]:
        a, b = change["before"], change["after"]
        owner = f"{a['owner']} -> {b['owner']}" if change["reassigned"] else b["owner"]
        evidence = "step evidence changed" if change["evidence_changed"] else "step evidence unchanged"
        yield f"{change['tool']}  {a['state']} -> {b['state']}  |  {owner}  |  {evidence}  |  {change['task_key']}"
        wait, revised = a.get("requested_wait_minutes"), b.get("requested_wait_minutes")
        if wait is not None and revised is not None and wait != revised:
            yield f"  Requested wait  {wait} -> {revised} minutes"
        if change["blockers_changed"]:
            yield f"  Blockers  {blocker_text(a['blockers'])} -> {blocker_text(b['blockers'])}"
    for task in result["held"]:
        yield f"Held  {task['tool']}  |  {task['owner']}  |  {blocker_text(task['blockers'])}  |  {task['task_key']}"
    yield f"Next  {result['next_owner']}  |  {result['next']}"
    yield f"Approval  {result['approval']}. Review only. No external actions."
