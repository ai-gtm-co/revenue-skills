"""Classify opportunity evidence without guessing from parts of a stage label."""
from collections import Counter

ALIASES = {
    "is_closed": ("isclosed", "closed", "isclosedwonlost", "hsisclosed"),
    "is_won": ("iswon", "isclosedwon", "hsisclosedwon"),
    "is_lost": ("islost", "isclosedlost", "hsisclosedlost"),
    "pipeline": ("pipeline", "pipelineid", "dealpipeline", "pipelinekey"),
}
FLAGS = ("is_closed", "is_won", "is_lost")
STANDARD = {
    "closed won": "won", "closedwon": "won", "closed/won": "won", "won": "won",
    "closed lost": "lost", "closedlost": "lost", "closed/lost": "lost", "lost": "lost",
    "closed": "closed",
    **{name: "open" for name in ("open", "new", "qualified", "qualification", "discovery",
                                  "prospecting", "proposal", "negotiation", "evaluation")},
}


def code(text):
    return "".join(c for c in text.strip().casefold().removeprefix("properties.") if c.isalnum())


def flag(text):
    if not text or not text.strip():
        return None
    return {"yes": True, "true": True, "1": True, "no": False, "false": False, "0": False}[text.strip().casefold()]


def columns(headers):
    """Ambiguous CRM evidence must be resolved rather than silently ignored."""
    result = {}
    for field, aliases in ALIASES.items():
        matches = [h for h in headers if code(h) in aliases]
        if len(matches) > 1:
            raise ValueError("Ambiguous lifecycle columns")
        if matches:
            result[field] = headers.index(matches[0])
    return result


def evidence(row, indices):
    return {k: row[i].strip() for k, i in indices.items()}


def standard(label):
    return STANDARD.get(" ".join(label.casefold().replace("_", " ").replace("-", " ").split()))


def classify(row, rules=None):
    """Return status and evidence. Nonterminal outcomes do not imply one another."""
    label, pipeline = row.get("stage", "").strip(), row.get("pipeline", "").strip()
    mapped = None
    if rules is not None:
        if rules.get("schema") != "deal-stages/1" or not isinstance(rules.get("pipelines"), dict):
            raise ValueError("Review the stage map")
        if pipeline not in rules["pipelines"]:
            return "unresolved", "unmapped_pipeline"
        mapped = rules["pipelines"][pipeline].get(label)
        if mapped not in (None, "open", "won", "lost", "closed"):
            raise ValueError("Select open, won, lost, closed or null")
    stage = mapped or standard(label)
    try:
        closed, won, lost = (flag(row.get(field)) for field in FLAGS)
    except KeyError:
        return "unresolved", "invalid_outcome_flag"
    possible = {"open", "won", "lost", "closed"}
    if closed is True:
        possible.discard("open")
    elif closed is False:
        possible &= {"open"}
    for value, outcome in ((won, "won"), (lost, "lost")):
        if value is True:
            possible &= {outcome}
        if value is False:
            possible.discard(outcome)
    if won is False and lost is False and closed is None:
        possible &= {"open"}
    if stage:
        possible &= ({"won", "lost", "closed"} if stage == "closed" else {stage})
    if not possible:
        return "unresolved", "conflicting_stage"
    if len(possible) == 1:
        status = next(iter(possible))
    elif "open" not in possible:
        status = "closed"
    else:
        return "unresolved", "unmapped_stage"
    return status, "crm_flags" if any(v is not None for v in (closed, won, lost)) else (
        "stage_map" if mapped else "standard_stage")


def profile(headers, rows, stage_source):
    """Only the private mapping file contains original stage labels."""
    indices = columns(headers)
    stage = headers.index(stage_source) if stage_source in headers else None
    counts = Counter()
    for row in rows:
        pipeline = row[indices["pipeline"]].strip() if "pipeline" in indices else ""
        label = row[stage].strip() if stage is not None else ""
        if len(label) > 160 or len(pipeline) > 160 or not (label + pipeline).isprintable():
            raise ValueError("Check stage and pipeline labels.")
        counts[pipeline, label] += 1
        if len(counts) > 4096:
            raise ValueError("Check stage cardinality.")
    pipelines, volumes = {}, {}
    for (pipeline, label), count in sorted(counts.items()):
        pipelines.setdefault(pipeline, {})[label] = standard(label)
        volumes.setdefault(pipeline, {})[label] = count
    return {"schema": "deal-stages/1", "pipelines": pipelines, "row_counts": volumes}
