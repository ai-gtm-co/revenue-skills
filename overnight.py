"""Run one operation in a fictional, offline shift. See docs/overnight.md."""
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile


class Invalid(Exception):
    """Public error code only. Never echo file contents or paths."""


def require(condition, code):
    if not condition:
        raise Invalid(code)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def finite(number):
    value = float(number)
    if not math.isfinite(value):
        raise ValueError("nonfinite number")
    return value


def decode(raw, code):
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                           parse_constant=finite, parse_float=finite)
        # Escaped unpaired surrogates would make the trace unusable as UTF-8.
        json.dumps(value, ensure_ascii=False).encode("utf-8")
        return value
    except (ValueError, RecursionError):
        raise Invalid(code) from None


def encode(value):
    # Stable JSON also distinguishes booleans from integers in nested payloads.
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def natural(value):
    return type(value) is int and value >= 0


def valid_key(value):
    return isinstance(value, str) and bool(value.strip())


def valid_id(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.-]+", value)


def world_from(raw):
    world = decode(raw, "WORLD")
    require(isinstance(world, dict) and set(world) == {"schema", "budget", "docs", "providers"}
            and world["schema"] == "gtm-shift/1" and natural(world["budget"])
            and isinstance(world["docs"], list) and isinstance(world["providers"], dict), "WORLD")
    for key, mode in world["providers"].items():
        require(valid_key(key) and mode in ("normal", "lost_applied", "lost_absent"), "WORLD")
    docs = {}
    for doc in world["docs"]:
        require(isinstance(doc, dict) and set(doc) == {"id", "title", "available", "text"}
                and valid_id(doc["id"]) and doc["id"] not in docs and natural(doc["available"])
                and isinstance(doc["title"], str) and isinstance(doc["text"], str), "WORLD")
        docs[doc["id"]] = doc
    return world["budget"], docs, world["providers"], sha256(raw).hexdigest()


def cost(op, args):
    require(isinstance(args, list) and all(valid_key(arg) for arg in args), "ARGUMENTS")
    if op == "read":
        require(1 <= len(args) <= 8 and all(valid_id(arg) for arg in args), "ARGUMENTS")
        return len(args)
    if op in ("apply", "finish", "readback"):
        require(len(args) == 1, "ARGUMENTS")
        return 2 if op == "apply" else 1
    require(op == "list" and not args, "ARGUMENTS")
    return 1


class Shift:
    def __init__(self, raw):
        self.budget, self.docs, self.providers, self.world_hash = world_from(raw)
        self.used = 0
        self.events = []
        self.submission = None
        self.effects = {}
        # A lost response reserves the key even when the effect is absent.
        self.requests = {}
        self.pending = set()

    def spend(self):
        return {"used": self.used, "remaining": self.budget - self.used}

    def status(self):
        upcoming = (d["available"] for d in self.docs.values() if d["available"] > self.used)
        return dict(self.spend(), finished=self.submission is not None,
                    next_available=min(upcoming, default=None))

    def apply(self, proposal):
        if not (isinstance(proposal, dict) and set(proposal) == {"key", "payload"}
                and valid_key(proposal["key"]) and isinstance(proposal["payload"], dict)):
            return "INVALID"
        key, payload = proposal["key"], proposal["payload"]
        if key in self.requests:
            if encode(self.requests[key]) != encode(payload):
                return "CONFLICT"
            if key in self.pending:
                return "READBACK_REQUIRED"
            # Already applied, or explicitly observed absent and safe to retry.
            self.effects.setdefault(key, payload)
            return "APPLIED"

        self.requests[key] = payload
        mode = self.providers.get(key, "normal")
        if mode != "lost_absent":
            self.effects[key] = payload
        if mode != "normal":
            self.pending.add(key)
            return "UNKNOWN"
        return "APPLIED"

    def check(self, op, args):
        require(self.submission is None, "FINISHED")
        units = cost(op, args)
        require(self.used + units <= self.budget, "BUDGET")
        return units

    def step(self, op, args, proposal=None, *, replay=False):
        before = self.used
        self.used += self.check(op, args)
        event = {"op": op, "args": args, "used": self.used, "status": "OK"}
        answer = self.spend()
        if op in ("apply", "finish"):
            event["input"] = proposal
        if op == "apply":
            event["status"] = self.apply(proposal)
            if event["status"] != "INVALID":
                answer["key"] = proposal["key"]
        elif op == "finish":
            if isinstance(proposal, dict):
                self.submission = proposal
                event["status"] = "FINISHED"
            else:
                event["status"] = "INVALID"
        elif op == "readback":
            key = args[0]
            self.pending.discard(key)
            event["status"] = "APPLIED" if key in self.effects else "ABSENT"
            answer["key"] = key
        elif op == "list" and not replay:
            answer["docs"] = [{"id": d["id"], "title": d["title"]}
                              for d in self.docs.values() if d["available"] <= before]
        elif op == "read" and not replay:
            answer["docs"] = {i: self.docs[i]["text"] for i in args
                              if i in self.docs and self.docs[i]["available"] <= before}
        self.events.append(event)
        return dict(answer, status=event["status"])

    def record(self):
        body = {"schema": "gtm-shift-run/1", "world_sha256": self.world_hash,
                "used": self.used, "events": self.events, "effects": self.effects,
                "submission": self.submission}
        return dict(body, sha256=sha256(encode(body)).hexdigest())

    def restore(self, raw):
        saved = decode(raw, "RUN")
        require(isinstance(saved, dict) and isinstance(saved.get("events"), list), "RUN")
        require(saved.get("world_sha256") == self.world_hash, "WORLD_MISMATCH")
        # File arguments are history only. Reconstruct from the embedded inputs.
        try:
            for event in saved["events"]:
                require(isinstance(event, dict), "RUN")
                self.step(event.get("op"), event.get("args"), event.get("input"), replay=True)
        except Invalid:
            raise Invalid("RUN") from None
        require(encode(saved) == encode(self.record()), "RUN")


def save(path, record):
    data = encode(record) + b"\n"
    stream = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    tmp = Path(stream.name)
    try:
        with stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def run(world, path, op, args):
    shift = Shift(world.read_bytes())
    require(not path.is_symlink(), "RUN")
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raw = None
    if raw is not None:
        shift.restore(raw)
    if op in ("status", "verify"):
        require(not args, "ARGUMENTS")
        if op == "verify":
            require(shift.submission is not None, "INCOMPLETE")
            return dict(shift.spend(), status="VERIFIED")
        if raw is None:
            save(path, shift.record())
        return shift.status()

    proposal = None
    if op in ("apply", "finish"):
        shift.check(op, args)
        source = Path(args[0])
        require(source.is_file() and not source.samefile(world)
                and (raw is None or not source.samefile(path)), "INPUT")
        proposal = decode(source.read_bytes(), "INPUT")
    answer = shift.step(op, args, proposal)
    save(path, shift.record())
    return answer


def main(argv):
    try:
        require(len(argv) >= 3, "ARGUMENTS")
        answer = run(Path(argv[0]), Path(argv[1]), argv[2], argv[3:])
    except Invalid as error:
        answer = {"error": str(error)}
    except (OSError, ValueError, RecursionError):
        answer = {"error": "IO_OR_ENCODING"}
    print(encode(answer).decode("ascii"))
    return 2 if "error" in answer else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
