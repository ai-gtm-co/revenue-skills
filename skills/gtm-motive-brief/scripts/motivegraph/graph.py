"""Purpose-limited context views over a fixed, owner-approved edition."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from threading import Lock

from .contract import fields, identifier, require, tick, validate
from .lineage import Budget, explain


def mark(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class MotiveGraph:
    """Keep the object inside the trusted owner. Pass only the call interface to an agent."""

    def __init__(self, data):
        self._lock = Lock()
        self._install(data)

    def _install(self, data):
        graph = validate(deepcopy(data))
        self._nodes = {x["id"]: x["kind"] for x in graph["nodes"]}
        self._graph = graph
        self.workspace, self.edition = graph["workspace"], graph["edition"]

    def replace(self, data):
        with self._lock:
            require(type(data) is dict and data.get("workspace") == self.workspace, "SPACE")
            require(tick(data.get("edition")) > self.edition, "STALE")
            self._install(data)
            return self.edition

    def _project(self, case, purpose, known, effective):
        require(self._nodes.get(identifier(case)) == "Opportunity", "CASE")
        require(identifier(purpose) in self._graph["purposes"], "PURPOSE")
        known, effective = tick(known), tick(effective)
        def allowed(row):
            return row["case"] == case and purpose in row["purposes"]
        claims = {c["id"]: c for c in self._graph["claims"] if allowed(c)}
        latest = {}
        for o in self._graph["observations"]:
            if o["claim"] not in claims or o["known"] > known or o["valid"] > effective:
                continue
            k = (o["claim"], o["source"])
            earlier = latest.get(k)
            if not earlier or (o["valid"], o["known"]) > (earlier["valid"], earlier["known"]):
                latest[k] = o
        roots, evidence = defaultdict(set), defaultdict(list)
        for (claim, source), o in sorted(latest.items()):
            if o["op"] == "assert" and effective < o["until"]:
                roots[claim].add(source)
                evidence[claim].append({"source": source, "observation": o["id"], "until": o["until"]})
        facts = [{"claim": k, "from": claims[k]["subject"], "predicate": claims[k]["predicate"],
                  "to": claims[k]["object"], "evidence": evidence[k]} for k in sorted(evidence)]
        interpretations = []
        budget = Budget()
        for h in sorted(self._graph["explanations"], key=lambda x: x["id"]):
            if not allowed(h):
                continue
            pos = explain(h["for"], roots, budget)
            neg = explain(h["against"], roots, budget)
            status = { (True, True): "CONTESTED", (True, False): "SUPPORTED",
                       (False, True): "CHALLENGED", (False, False): "OPEN" }[pos["holds"], neg["holds"]]
            interpretations.append({k: h[k] for k in ("id", "actor", "perspective", "hypothesis", "question")}
                                   | {"status": status, "support": pos, "challenge": neg})
        # The register of visible propositions includes missing and unchosen alternatives.
        register = {k: [c["subject"], c["predicate"], c["object"]] for k, c in sorted(claims.items())}
        return {"version": "mg.projection/1", "workspace": self.workspace, "edition": self.edition,
                "case": case, "purpose": purpose, "known": known, "effective": effective,
                "register": register, "facts": facts, "explanations": interpretations, "authority": "none"}

    def project(self, case, purpose, known, effective):
        with self._lock:
            return self._project(case, purpose, known, effective)

    def changes(self, case, purpose, old, new):
        """Compare two (known, effective) pairs within the same catalog edition."""
        with self._lock:
            a, b = (self._project(case, purpose, *cut) for cut in (old, new))
        def different(field, key):
            left, right = [{r[key]: r for r in p[field]} for p in (a, b)]
            return sorted(k for k in left.keys() | right.keys() if left.get(k) != right.get(k))
        return {"facts": different("facts", "claim"), "explanations": different("explanations", "id")}

    def issue(self, case, purpose, known, effective, *, now, expires, calls=3):
        """Bind one capability to an owner-selected projection and trusted clock."""
        with self._lock:
            require(callable(now) and tick(now()) < tick(expires), "EXPIRED")
            require(1 <= tick(calls) <= 64, "BUDGET")
            view = self._project(case, purpose, known, effective)
            return Session(self, view, now, expires, calls)


class Session:
    def __init__(self, owner, view, now, expires, calls):
        self._owner = owner
        self._view = view
        self._now, self._expires, self._left = now, expires, calls
        self.audit = []

    def call(self, request):
        """A call returns scoped records. Surface only this method via a process boundary."""
        with self._owner._lock:
            require(self._view["edition"] == self._owner.edition, "STALE")
            require(tick(self._now()) < self._expires, "EXPIRED")
            require(self._left, "EXHAUSTED")
            self._left -= 1
            entry = {"sequence": len(self.audit) + 1, "result": "DENIED"}
            self.audit.append(entry)
            op = request.get("op") if type(request) is dict else None
            require(op in ("brief", "challenge", "trace"), "OP")
            fields(request, "op" if op == "brief" else "op id")
            view = self._view
            if op == "brief":
                payload = {"facts": [x["claim"] for x in view["facts"]],
                           "interpretations": [{k: x[k] for k in ("id", "perspective", "hypothesis",
                                                   "status", "question")} for x in view["explanations"]]}
            else:
                key, rows = ("claim", "facts") if op == "trace" else ("id", "explanations")
                payload = next((r for r in view[rows] if r[key] == request["id"]), None)
                require(payload is not None, "UNAVAILABLE")
            message = {k: view[k] for k in ("edition", "case", "purpose", "known", "effective", "authority")}
            message.update({"version": "mg.answer/1", "op": op, "data": deepcopy(payload)})
            entry.update({"result": "READ", "op": op, "fingerprint": mark(message)})
            return message
