"""Join evidence at a declared grain. Return decision metadata without source text."""
from collections import Counter
from capacity import decision, shared, source
from library import rt, skill

DESKS = {
    "research": ("site-resolution", "source-refresh", "signal-lineage", "research-queue"),
    "positioning": ("feature-scope", "claim-math", "localization-parity", "content-lineage"),
    "enablement": ("edition-selection", "quote-anchor", "reader-access", "answer-reuse"),
    "references": ("reference-rights", "outcome-basis", "reference-fit", "advocate-load"),
}


def same(keys, *rows):
    return all(len({row[key] for row in rows}) == 1 for key in keys.split())


def issues(*records):
    return [code for row in records for code in row["issues"]]


def research(data, checks, detail):
    """One investigation per row. Spend the time budget only on confirmed, eligible signals."""
    sites, refresh, lineage, queue = DESKS["research"]
    targets = source(data, sites, "targets")
    reads = source(data, refresh, "reads")
    reports = rt.group(data[lineage]["tables"]["reports"], "case")
    jobs = source(data, queue, "jobs")
    ids = shared(targets, reads, reports, jobs, *detail.values())
    decisions, ready = [], []
    for key in ids:
        job, read, report = jobs[key], reads[key], reports[key][0]
        rt.require(same("account", targets[key], job, read, report) and same("source", read, report),
                   "SOURCE_MAP")
        lookup, receipt, signal = (detail[x][key]["values"] for x in (sites, refresh, lineage))
        reasons = issues(*(d[key] for d in detail.values()))
        if not same("site", read, report) or lookup["site"] and lookup["site"] != read["site"]:
            reasons.append("WRONG_SITE")
        if receipt["current"]:
            if (read["current_body"], read["rule"]) != (report["body"], report["rule"]):
                reasons.append("WRONG_EXTRACTION")
            if any(r["observed"] > read["checked"] for r in reports[key]):
                reasons.append("REPORT_AFTER_READ")
        status = ("RESTRICTED" if job["restricted"] else "CHECK" if reasons else
                  "REFRESH" if not receipt["current"] else signal["status"])
        if status == "CONFIRMED":
            ready.append(job)
        decisions.append(decision(key, status, reasons,
                                  dict(refresh=receipt["action"], origins=signal["origins"],
                                       selected=False, minutes=None)))
    budget = data[queue]["parameters"]["minutes"]
    choice = skill("gtm-" + queue)[0].choose(ready, budget)
    for row in decisions:
        if row["action"] == "CONFIRMED":
            chosen = row["id"] in choice["ids"]
            row["action"] = "INVESTIGATE" if chosen else "WAIT"
            row["values"].update(selected=chosen, minutes=jobs[row["id"]]["minutes"] if chosen else 0)
    return decisions, dict(prioritized=len(choice["ids"]), points=choice["points"], used_min=choice["used"],
                           remaining_min=choice["remaining"], confirmed=len(ready),
                           copies=checks[lineage]["metrics"]["copies"])


def positioning(data, checks, detail):
    """One placement per row. Carry scope and numeric qualifiers through the full chain."""
    feature, math, language, tree = DESKS["positioning"]
    releases = source(data, feature, "releases")
    measures = source(data, math, "measures")
    claims = source(data, language, "claims")
    roots = source(data, tree, "roots")
    copies = source(data, language, "copies")
    assets = source(data, tree, "uses")
    for key in shared(releases, measures, claims, roots, detail[feature], detail[math]):
        rt.require(same("revision", releases[key], measures[key], claims[key], roots[key])
                   and same("audience", releases[key], measures[key], claims[key]), "CLAIM_SCOPE")
    top = {k: r for k, r in assets.items() if r["parent"] is None}
    shared(copies, top, detail[language])
    output = []
    for key in shared(assets, detail[tree]):
        asset = assets[key]
        claim = asset["claim"]
        root = detail[tree][key]["values"]["root"]
        rt.require(copies[root]["claim"] == claim, "COPY_MAP")
        availability, measure, copy = detail[feature][claim], detail[math][claim], detail[language][root]
        reasons = issues(availability, measure, copy, detail[tree][key])
        original = claims[claim]
        if not same("unit direction stated", measures[claim], original):
            reasons.append("APPROVED_NUMBER_DRIFT")
        treatment = original["qualifier"]
        rollout = availability["values"]["status"]
        if reasons:
            action = "INSPECT"
        elif (not availability["values"]["eligible"] or not measure["values"]["supported"]
              or treatment == "withhold"):
            action = "WITHHOLD"
        elif rollout == "PILOT" and treatment != "pilot":
            action = "RESCOPE"
        elif treatment == "pilot":
            action = "PILOT_ONLY"
        else:
            action = "AUDIENCE_ONLY"
        output.append(decision(key, action, reasons,
                               dict(claim=claim, translation=root, live=asset["live"], rollout=rollout,
                                    selected=action in ("PILOT_ONLY", "AUDIENCE_ONLY"))))
    counts = Counter(row["action"] for row in output)
    return output, dict(audience=counts["AUDIENCE_ONLY"], limited=counts["PILOT_ONLY"],
                        suppressed=counts["WITHHOLD"], rescope=counts["RESCOPE"],
                        live_inspection=sum(r["values"]["live"] and not r["values"]["selected"] for r in output),
                        inspected=counts["INSPECT"])


def enablement(data, checks, detail):
    """One answer request per row. Reject mismatched readers even on a cache hit."""
    edition, quote, access, reuse = DESKS["enablement"]
    requests = source(data, edition, "requests")
    anchors = source(data, quote, "anchors")
    readers = source(data, access, "requests")
    current = source(data, reuse, "current")
    output = []
    for key in shared(requests, anchors, readers, current, *detail.values()):
        note = current[key]
        rt.require(same("work", requests[key], readers[key], anchors[key], note)
                   and same("workspace reader purpose", readers[key], note), "READER_MAP")
        selected, grant, answer = (detail[x][key]["values"] for x in (edition, access, reuse))
        reasons = issues(*(d[key] for d in detail.values()))
        if not same("edition body_hash quote_hash", anchors[key], note):
            reasons.append("CITATION_MISMATCH")
        if selected["edition"] and note["edition"] != selected["edition"]:
            reasons.append("SUPERSEDED_SOURCE")
        if not grant["allowed"]:
            action = "CHECK_GRANT" if grant["status"] == "UNKNOWN" else "DENY"
        elif not selected["edition"]:
            action = "CHECK_EDITION" if selected["state"] == "UNKNOWN" else "NO_EDITION"
        else:
            action = "VERIFY" if reasons else answer["action"]
        # A denied or unverifiable request never carries a quotation, identifier or revision of the work.
        eligible = action in ("REUSE", "RECITE", "REWRITE", "REPARSE")
        output.append(decision(key, action, reasons, dict(selected=eligible,
                                                          edition=note["edition"] if eligible else None,
                                                          work=note["work"] if eligible else None)))
    counts = Counter(r["action"] for r in output)
    return output, dict(reuse=counts["REUSE"], recite=counts["RECITE"], reparse=counts["REPARSE"],
                        rewrite=counts["REWRITE"], denied=counts["DENY"], unavailable=counts["NO_EDITION"])


def references(data, checks, detail):
    """One buyer need per row. Re-solve after removing restricted or exhausted advocates."""
    rights, outcome, matching, load = DESKS["references"]
    proposals = source(data, rights, "proposals")
    outcomes = source(data, outcome, "outcomes")
    stories = source(data, matching, "stories")
    requests = source(data, matching, "requests")
    candidates = source(data, matching, "candidates")
    for key in shared(proposals, outcomes, stories, detail[rights], detail[outcome], detail[load]):
        rt.require(same("story edition", proposals[key], outcomes[key], stories[key])
                   and same("market audience channel planned", proposals[key], stories[key]), "ADVOCATE_MAP")
    possible = {key: [] for key in requests}
    errors = {key: [] for key in requests}
    excluded = {key: Counter() for key in requests}
    for key in shared(candidates, detail[matching]):
        r = candidates[key]
        advocate, buyer = r["advocate"], r["request"]
        grant, result, room = (detail[x][advocate] for x in (rights, outcome, load))
        fit = detail[matching][key]
        reasons = issues(grant, result, fit, room)
        errors[buyer].extend(reasons)
        reason = ("VERIFY" if reasons else "FIT" if not fit["values"]["fit"] else
                  "RIGHTS" if not grant["values"]["permitted"] else
                  "OUTCOME" if not result["values"]["comparable"] else
                  "CAPACITY" if not room["values"]["available"] else None)
        if reason:
            excluded[buyer][reason] += 1
        else:
            possible[buyer].append(r)
    matches, points = skill("gtm-" + matching)[0].choose(requests, possible)
    output = []
    for key in sorted(requests):
        chosen = matches.get(key)
        action = "MATCH" if chosen else "WAITLIST" if possible[key] else "NO_FIT"
        output.append(decision(key, action, errors[key],
                               dict(selected=chosen, options=len(possible[key]),
                                    excluded=dict(sorted(excluded[key].items())))))
    return output, dict(matched=len(matches), open=len(requests) - len(matches), points=points,
                        feasible=sum(map(len, possible.values())),
                        rights_exclusions=sum(v["RIGHTS"] for v in excluded.values()),
                        load_exclusions=sum(v["CAPACITY"] for v in excluded.values()))


JOIN = {"research": research, "positioning": positioning, "enablement": enablement, "references": references}
