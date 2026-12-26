"""Evidence for a local route. Only explicit links can relate two otherwise separate findings."""
import csv
from hashlib import sha256
import io
import json
import re

from agent import Problem, decode, read

KEY = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}")


def digest(data):
    return sha256(data if isinstance(data, bytes) else json.dumps(
        data, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()).hexdigest()


def pin(base, root, names, modules, linked=False):
    """Validate companions before running them. Pin the hub by the bytes of its own entry points."""
    import setup_routes
    from connect import checkout
    lock = decode(read(root / "tools/routes.lock.json"))
    pins = {}
    for name in names:
        tool = modules.get(name, name)
        if tool == "revenue-skills":
            files = ("agent.py", "handoff.py", "connect.py", "route_evidence.py", "setup_routes.py", "tools/routes.lock.json")
            revision = digest({k: digest(read(root / k)) for k in files})
            path = root
        else:
            path = checkout(base, tool)
            try:
                setup_routes.verify(path, lock[tool])
            except (OSError, ValueError, KeyError):
                raise Problem("PIN_DRIFT", "Restore the pinned companion sources before review.", tool_required=tool)
            revision = lock[tool]["revision"]
        spec = path / name / "workflow.json" if name in modules else path / "workflow.json"
        pins[name] = dict(edition=decode(read(spec))["version"], revision=revision)
    if linked:
        pins["weekly-close"]["population_revision"] = digest({
            k: digest(read(root / k)) for k in ("close_population.py", "connect.py", "route_evidence.py")})
    return pins


def snapshot(folder, route, tools, paired, sources, reference):
    paths = {"controls.json"}
    if (folder / "context.json").exists():
        paths.add("context.json")
    for tool in tools:
        if route != "correction" or tool == "approval-graph":
            paths.update(tool + "/" + name for name in sources[tool])
        if (folder / (tool + ".columns.json")).exists():
            paths.add(tool + ".columns.json")
    if paired == "deal-desk" and (folder / "deal-desk/offer.json").exists():
        paths.add("deal-desk/offer.json")
    files = {n: read(folder / n) for n in sorted(paths)}
    if reference:
        if reference.is_relative_to(folder):
            raise Problem("REFERENCE_PATH", "Supply a separately maintained offer reference outside the route.")
        files["@reference"] = read(reference)
    if sum(map(len, files.values())) > 128 * 1024**2:
        raise Problem("SIZE", "Use a smaller, complete scope.")
    return files


def scope(files, tools):
    if "context.json" not in files:
        return None
    item = decode(files["context.json"])
    def valid(value):
        return isinstance(value, str) and KEY.fullmatch(value)

    if (not isinstance(item, dict) or set(item) != {"schema", "scope", "case_id", "revision", "assignments"}
            or item["schema"] != "route-scope/1" or not all(valid(item[k]) for k in ("scope", "case_id", "revision"))
            or not isinstance(item["assignments"], dict) or not set(item["assignments"]) <= set(tools)
            or not all(valid(s) for s in item["assignments"].values())):
        raise Problem("CONTEXT", "Check the stable scope, case ID, revision and reviewer assignments.")
    return item


def relationship(route, files, paired, steps, context):
    """Business approvals remain independent even where an object and revision are shared."""
    if route == "pipeline" and "population" in steps["weekly-close"]:
        proof = steps["weekly-close"]["population"]
        verified = proof["state"] != "UNVERIFIED"
        return dict(state="SHARED_CONTEXT" if verified else "UNVERIFIED",
                    checked=["close_population"] if verified else [],
                    shared=dict(reference=context["case_id"] if context else None, population=proof),
                    independent=["forecast-backtest"] if verified else list(steps))
    if route in ("pipeline", "quality", "outbound"):
        return dict(state="INDEPENDENT", checked=[], shared={}, independent=list(steps))
    failure = dict(state="UNVERIFIED", checked=[], shared={}, independent=list(steps))
    if any(s["state"] in ("UNVERIFIED", "INVALID") for s in steps.values()):
        return failure
    try:
        queue, register, event = (decode(files["approval-graph/" + name + ".json"])
                                  for name in ("queue", "register", "readback"))
        receipt = event["receipt"]
        key, snap = receipt["reference"], receipt["snapshot"]
        if (snap != register["snapshot"] or snap != queue["snapshot"]
                or key not in {row["reference"] for row in queue["items"]}):
            return failure
        shared = dict(reference=key, snapshot=snap, event=receipt["event"])
        claims = ["approval_queue_snapshot", "readback_reference"]
        if route == "correction":
            claims += ["identical_queue_bytes", "identical_correction_readback"]
        elif route == "inbound" and paired:
            if files["lead-routing/branch-queue.json"] != files["approval-graph/queue.json"]:
                return failure
            rows = csv.DictReader(io.StringIO(files["lead-routing/review-links.csv"].decode("utf-8-sig"), newline=""))
            if not any(row["snapshot"] == snap and row["reference"] == key for row in rows):
                return failure
            claims += ["identical_queue_bytes", "explicit_fallback_reference"]
        elif route == "terms" and paired:
            binding = steps["deal-desk"]["binding"]
            link = decode(files["@reference"])["context"]
            if binding["state"] != "BOUND" or link["schema"] != "offer-approval-context/1":
                return failure
            identity = binding["identity"]
            if (not context or context["scope"] != identity["scope"] or context["case_id"] != identity["object"]
                    or any(link[k] != identity[k] for k in ("quote", "scope", "object"))
                    or link["object"] != key or link["quote_revision"] != binding["quote_revision"]
                    or link["snapshot"] != snap or not any(a["reference"] == key and a["id"] == link["approval_id"]
                                                          for a in register["approvals"])):
                return failure
            shared.update(quote=identity["quote"], quote_revision=link["quote_revision"],
                          review_revision=binding["reviewed_revision"], approval_id=link["approval_id"])
            claims += ["offer_register_identity", "explicit_branch_context_only"]
        else:
            return failure
        return dict(state="SHARED_CONTEXT", shared=shared, checked=claims,
                    independent=["offer_approval_not_established"] if route == "terms" else [])
    except (KeyError, TypeError, ValueError, csv.Error):
        return failure


def make(route, files, paired, versions, steps):
    context = scope(files, steps)
    relation = relationship(route, files, paired, steps, context)
    pins = {name: digest(data) for name, data in sorted(files.items())}
    controls = decode(files["controls.json"])
    tasks = []
    for tool, step in steps.items():
        # Do not derive work identity from a reviewer, amount, mutable evidence hash or filename.
        key = [route, tool, context["scope"], context["case_id"]] if context else None
        if not context and relation["state"] == "SHARED_CONTEXT":
            key = [route, tool, relation["shared"]["reference"], relation["shared"].get("quote")]
        task = ("task-" + digest(key)[:24]) if key else None
        owner = context["assignments"].get(tool) if context else None
        tasks.append(dict(tool=tool, state=step["state"], task_key=task, owner=owner or step.get("owner"),
                          next=step["next"], reason=step.get("reason"),
                          receipt_sha256=digest(step), contract=step.get("review", step["schema"]),
                          control_sha256=digest(controls[tool]), **versions[tool]))
    return dict(schema="review-route/2", route=route, evidence_sha256=digest([route, pins, versions]),
                inputs=pins, steps=tasks, context=context, relationship=relation, approval="NOT_GRANTED",
                authority="none", external_actions=0)
