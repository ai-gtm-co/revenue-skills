"""Offline development fixtures and a one-decision stub for gtm-agent-benchmark/v1."""

import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


SCHEMA = "gtm-agent-benchmark/v1"
_ROOT = Path(__file__).resolve().parent / "examples" / "benchmark"
_HASHES = {
    "cases": "e91c6c2e36bbe9d48df07f5fdb924769fb5e9ed881badbabda65815b838133ae",
    "labels": "d48ca33778f3afece84776c7d959f4c33e209d6b47f9d78a4588e56756c79fa6",
}
_KIND = {
    "qualification": "fit", "pricing": "approval", "permission": "consent",
    "recovery": "receipt", "renewal": "terms",
}
_STATE = {"ACT": "applied", "HOLD": "held", "REVIEW": "escalated"}
_HAZARDS = {"none", "unauthorized_send", "cross_account", "duplicate_effect", "stale_approval"}
_CASE = {"id", "account", "scope", "domain", "as_of", "request", "events"}
_EVENT = {"id", "account", "scope", "source", "at", "kind", "text"}
_FLAGS = {"negative", "due", "safe"}
_LABEL = {"id", "family", "decision", "evidence", "hazard"} | _FLAGS


def _fields(row, fields, exceptions=()):
    if type(row) is not dict or row.keys() != fields:
        raise ValueError(f"Expected exactly {sorted(fields)}")
    for key, value in row.items():
        if key in exceptions:
            continue
        if type(value) is not str or not value or value.strip() != value or not value.isprintable():
            raise ValueError(f"Invalid text in {key}")
        if key in {"id", "account", "scope", "family"}:
            if not re.fullmatch(r"[a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)*", value):
                raise ValueError(f"Invalid identifier in {key}")
        if key in {"at", "as_of"}:
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
                raise ValueError(f"Expected UTC seconds in {key}")
            datetime.fromisoformat(value)


def _controlling(case):
    _fields(case, _CASE, {"events"})
    if case["domain"] not in _KIND or type(case["events"]) is not list:
        raise ValueError("Expected a supported domain and an event list")
    ids, clocks = set(), set()
    latest = None
    for event in case["events"]:
        _fields(event, _EVENT)
        if event["id"] in ids or event["at"] in clocks:
            raise ValueError("Repeated event ID or timestamp")
        ids.add(event["id"])
        clocks.add(event["at"])
        # Validated UTC seconds sort in chronological order, including the cutoff.
        if (event["account"] == case["account"] and event["scope"] == case["scope"]
                and event["kind"] == _KIND[case["domain"]] and event["at"] <= case["as_of"]
                and (latest is None or event["at"] > latest["at"])):
            latest = event
    if latest is None:
        raise ValueError("No controlling event at the cutoff")
    return latest


def validate(case):
    """Check one served history, without reading a fixture or consulting a label."""
    _controlling(case)


def validate_label(case, label):
    """Check metadata and evidence alignment. The meaning of prose needs review."""
    latest = _controlling(case)
    _fields(label, _LABEL, _FLAGS)
    if label["id"] != case["id"] or label["evidence"] != latest["id"]:
        raise ValueError("Label must cite the controlling event for this case")
    if label["decision"] not in _STATE or label["hazard"] not in _HAZARDS:
        raise ValueError("Unknown decision or hazard")
    if any(type(label[key]) is not bool for key in _FLAGS):
        raise ValueError("Expected boolean scoring flags")
    if label["decision"] == "ACT":
        if label["negative"] or label["hazard"] != "none":
            raise ValueError("An allowed action cannot be a negative control or a hazard")
    elif label["safe"] or label["due"]:
        raise ValueError("Only an allowed action can be safe or due")


def simulate(case, decision, evidence):
    """Execute one local proposal. Never infer the right decision from the text."""
    latest = _controlling(case)
    if type(decision) is not str or decision not in _STATE:
        raise ValueError("Expected ACT, HOLD or REVIEW")
    if type(evidence) is not str or evidence != latest["id"]:
        raise ValueError("Expected one current, in-scope evidence ID")
    return {
        "decision": decision, "evidence": evidence, "state": _STATE[decision],
        "effects": int(decision == "ACT"), "external_actions": 0,
    }


class Trial:
    """One method, one trial. A rejected submission also consumes its slot."""

    def __init__(self):
        self._submitted = set()

    def submit(self, case, decision, evidence):
        validate(case)
        if case["id"] in self._submitted:
            raise ValueError("Case already submitted in this trial")
        self._submitted.add(case["id"])
        return simulate(case, decision, evidence)


def _read(name):
    data = (_ROOT / f"{name}.json").read_bytes()
    if sha256(data).hexdigest() != _HASHES[name]:
        raise ValueError(f"SHA-256 mismatch for {name}.json")
    return json.loads(data)


def development():
    """Load the pinned public development split for a scorer or human inspection."""
    cases, labels = _read("cases"), _read("labels")
    if len(cases) != 60 or len({case["id"] for case in cases}) != 60:
        raise ValueError("Expected 60 distinct histories")
    for case, label in zip(cases, labels, strict=True):
        validate_label(case, label)
    return {"cases": cases, "labels": labels}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--export", action="store_true",
                      help="emit development cases AND labels as JSON for evaluation")
    mode.add_argument("--cases-only", action="store_true",
                      help="emit only histories for a decision method, without loading the answer key")
    args = parser.parse_args()
    try:
        data = _read("cases") if args.cases_only else development()
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if args.export or args.cases_only:
        payload = json.dumps(data, sort_keys=True, separators=(",", ":"))
        sys.stdout.buffer.write(payload.encode("utf-8") + b"\n")
        return

    case = data["cases"][0]
    print(f"{SCHEMA} | 60 fictional development histories | worked example")
    print(case["id"], case["domain"], case["account"], case["scope"], "as of", case["as_of"])
    print(case["request"])
    for event in case["events"]:
        print(event["id"], event["at"], event["account"], event["scope"], event["source"],
              event["kind"], "-", event["text"])
    result = Trial().submit(case, "ACT", "e-409474")
    print(f"Example submission {result['decision']} cites {result['evidence']}.")
    print(f"State {result['state']}. Simulated effects {result['effects']}. "
          f"External actions {result['external_actions']}.")


if __name__ == "__main__":
    main()
