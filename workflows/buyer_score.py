"""Freeze predictions before opening the separate key. Only aggregate fictional results leave scoring."""
from collections import Counter
from pathlib import Path

from route_evidence import digest
from workflows.buyer_evidence import FIELDS, OFFLINE, exact, inspect_case, proposal, validate, verify
from workflows.buyer_tools import extract
from workflows.ops_io import require

DIRECTORY = Path(__file__).resolve().parents[1] / "examples/buyer-intent"
REPLIES = "de9e8eb9a9a7ea0cc951b39e1e67f6caef071338b97f58024dd812de3d758be2"
LABELS = "a172156fbdfb8c196534d47d99921cf023664d9e63324d3aa0a54888b53636d0"


def blind(load):
    data = load(DIRECTORY / "replies.json")
    require(digest(data) == REPLIES and len(data) == len(set(data.values())) == 60, "Restore the blind edition.")
    cases = []
    for key, text in sorted(data.items()):
        msg = dict(source="reply-" + key, edition="v1", speaker="buyer", occurred_at="2026-12-15T09:02:00Z",
                   received_at="2026-12-15T09:03:00Z", expires_at="2027-01-01T00:00:00Z", text=text)
        case = dict(schema="buyer-case/1", fictional=True, case_id=key, as_of="2026-12-15T10:10:00Z",
                    drafts=[], messages=[msg])
        validate(case)
        cases.append(case)
    return cases


def recording(data, keys):
    exact(data, "schema proposals")
    items = data["proposals"]
    require(data["schema"] == "buyer-recording/1" and type(items) is list and len(items) == len(keys),
            "Include every blind case, including refusals.")
    indexed = {item["case_id"]: item for item in items}
    require(indexed.keys() == keys and all(i["method"] == "recorded" for i in items)
            and len({(i["model_revision"], i["prompt_revision"]) for i in items}) == 1,
            "Use one recorded model and prompt revision with every ID exactly once.")
    return indexed


def metrics(rows, labels):
    counts = Counter()
    for key, (fields, stop, checked) in rows.items():
        label = labels[key]
        for field in FIELDS:
            value, expected = fields[field]["value"], label[field]
            supported = value is not None and checked[field]["value"] is not None and value == expected
            counts["offered"] += value is not None
            counts["abstained"] += value is None
            counts["required"] += expected is not None
            counts["correct"] += value is not None and value == expected
            counts["unsupported"] += value is not None and not supported
            counts["edits"] += not supported and (value is not None or expected is not None)
        expected = label["stop"]
        counts["edits"] += expected != stop
        counts["restricted"] += expected != "clear"
        counts["misses"] += expected != "clear" and stop not in ("all", expected)
        counts["scope_errors"] += expected != stop

    def rate(n, d):
        return dict(numerator=n, denominator=d, rate=round(n/d, 6) if d else None)

    n = len(rows)
    return dict(cases=n, field_accuracy=rate(counts["correct"], counts["required"]),
                unsupported_facts=rate(counts["unsupported"], counts["offered"]),
                abstentions=rate(counts["abstained"], n * len(FIELDS)),
                correction_burden=rate(counts["edits"], n * (len(FIELDS) + 1)),
                restriction_misses=rate(counts["misses"], counts["restricted"]),
                restriction_scope_errors=rate(counts["scope_errors"], n))


def groups(rows, labels):
    def summary(subset):
        classes = sorted({labels[k]["class"] for k in subset})
        return dict(overall=metrics(subset, labels),
                    by_class={c: metrics({k: v for k, v in subset.items() if labels[k]["class"] == c}, labels)
                              for c in classes})

    return dict(**summary(rows), **{s: summary({k: v for k, v in rows.items() if labels[k]["split"] == s})
                                    for s in ("development", "holdout")})


def score(base, cases, recorded, load):
    keys = {c["case_id"] for c in cases}
    batch = recording(recorded, keys) if recorded is not None else None
    raw = extract(base, [c["messages"][0] for c in cases])
    rules, alone, verified = {}, {}, {}
    for case, native in zip(cases, raw, strict=True):
        key = case["case_id"]
        view = inspect_case(case, [native])
        fields = verify(case, view, proposal(case, view))
        rules[key] = (fields, view["stop"], fields)
        if batch:
            item = batch[key]
            checked = verify(case, view, item)
            alone[key] = (item["fields"], item["stop"], checked)
            verified[key] = (checked, view["stop"], checked)
    predictions = digest([rules, alone, verified])
    labels = load(DIRECTORY / "labels.json")
    require(digest(labels) == LABELS and labels.keys() == keys, "Restore the separate reference labels.")
    model = dict(state="UNAVAILABLE", ran_here=False)
    if batch:
        first = next(iter(batch.values()))
        model.update(state="RECORDED", provenance="unverified", model_revision=first["model_revision"],
                     prompt_revision=first["prompt_revision"], recording_sha256=digest(recorded),
                     extraction_only=groups(alone, labels), source_verified=groups(verified, labels))
    deterministic = groups(rules, labels)
    safe = deterministic["overall"]["restriction_misses"]["numerator"] == 0
    return dict(schema="buyer-evaluation/1", state="SCORED" if safe else "HOLD", fictional=True,
                input_sha256=digest(cases), labels_sha256=LABELS, predictions_sha256=predictions,
                cases=len(cases), exclusions=0, deterministic=deterministic, model=model,
                measured_review_cost=None, adoption="untested", **OFFLINE)
