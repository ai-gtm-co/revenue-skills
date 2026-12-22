"""Recompute the connected choice on the verified combinations of four skill inputs."""
from collections import Counter
from library import rt, skill

DESKS = {
    "presales": ("demo-fit", "slot-obligations", "demo-margin", "specialist-matching"),
    "placements": ("flight-window", "creative-clearance", "audience-pressure", "campaign-portfolio"),
    "concessions": ("concession-policy", "renewal-uplift", "renewal-exposure", "retention-portfolio"),
    "clarifications": ("response-window", "purpose-permission", "clarification-value", "reply-evidence"),
}


def shared(*lookups):
    ids = set(lookups[0])
    rt.require(ids and all(ids == x.keys() for x in lookups[1:]), "CROSSWALK")
    return sorted(ids)


def source(data, name, table):
    return rt.index(data[name]["tables"][table])


def decision(key, status, reasons, values):
    return dict(id=key, action=status, hold=bool(reasons), reasons=sorted(set(reasons)), values=values)


def presales(data, checks, detail):
    fit, inventory, cost, matching = DESKS["presales"]
    requests = source(data, fit, "requests")
    options = source(data, fit, "routes")
    terms = source(data, cost, "routes")
    routes = source(data, matching, "routes")
    slots = detail[inventory]
    shared(source(data, fit, "slots"), slots)
    blocked = {r["values"]["request"] for r in slots.values() if r["values"]["request"] is not None}
    issues = {key: [] for key in requests}
    claims = {r["values"]["request"]: k for k, r in slots.items() if r["values"]["request"] is not None}
    permitted = set()
    for key in shared(options, terms, routes):
        route = routes[key]
        job, slot = route["request"], route["slot"]
        rt.require(all(other[key]["request"] == job and other[key]["slot"] == slot
                       for other in (options, terms)), "ROUTE_MAP")
        problems = detail[cost][key]["issues"] + detail[fit][key]["issues"] + slots[slot]["issues"]
        if terms[key]["delivery_min"] != requests[job]["minutes"]:
            problems.append("DURATION_CONFLICT")
        value = detail[cost][key]["values"]["net_minor"]
        if value is not None and route["value_minor"] != value:
            problems.append("CONTRIBUTION_CONFLICT")
        if not problems and job not in blocked and slots[slot]["values"]["state"] == "OPEN":
            permitted.add(key)
        issues[job].extend(problems + detail[matching][key]["issues"])
    engine, _ = skill("gtm-" + matching)
    chosen, local, forced, amounts = engine.allocate_routes(list(routes.values()), permitted)
    trace = []
    for job in sorted(requests):
        actual = next((k for k in chosen if routes[k]["request"] == job), None)
        simple = next((k for k in local if routes[k]["request"] == job), None)
        claim = claims.get(job)
        if claim:
            issues[job].extend(slots[claim]["issues"])
        task = ("PROTECT_CLAIM" if claim else "REVIEW_ROSTER" if actual else
                "CHECK_ELIGIBILITY" if issues[job] else "WAIT")
        trace.append(decision(job, task, issues[job], dict(
            slot=claim or (routes[actual]["slot"] if actual else None),
            selected=actual, greedy=simple, value_minor=routes[actual]["value_minor"] if actual else None,
            force_greedy_cost_minor=amounts["best_minor"]-forced[simple] if simple else None,
            eligible_routes=sum(routes[k]["request"] == job for k in permitted))))
    return trace, dict(flexible_minor=amounts["best_minor"], greedy_gap_minor=amounts["greedy_gap_minor"],
                       prior_cost_minor=amounts["prior_cost_minor"], proposed=len(chosen),
                       protected_requests=len(set(requests) & blocked), tied_sets=amounts["tied_sets"])


def placements(data, checks, detail):
    calendar, creative, pressure, economy = DESKS["placements"]
    flights = source(data, calendar, "flights")
    assets = source(data, creative, "placements")
    channels = source(data, pressure, "campaigns")
    packages = source(data, economy, "packages")
    ids = shared(flights, assets, channels, packages)
    evidence = data[pressure]
    contact, _ = skill("gtm-" + pressure)
    balances, loads, _ = contact.audience(evidence["tables"], evidence["as_of"])
    rules, _ = skill("gtm-" + economy)
    ceiling = data[economy]["parameters"]["ceiling_minor"]
    issues = {}
    for key in ids:
        f, a, pkg = flights[key], assets[key], packages[key]
        rt.require(len({source[key]["channel"] for source in (flights, assets, channels, packages)}) == 1
                   and f["market"] == a["market"], "PLACEMENT_SUBJECT")
        reasons = [reason for step in DESKS["placements"] for reason in detail[step][key]["issues"]
                   if reason != "INFEASIBLE_PROPOSAL"]
        if f["spend_minor"] != pkg["spend_minor"]:
            reasons.append("SPEND_MISMATCH")
        if a["first"] > f["first"] or a["until"] < f["until"]:
            reasons.append("UNCOVERED_FLIGHT")
        issues[key] = reasons
    for member in evidence["tables"]["members"]:
        key = member["campaign"]
        if member["valid_until"] < flights[key]["until"]:
            issues[key].append("RECHECK_DURING_FLIGHT")
    allowed = {k for k in ids if not issues[k]}
    rows = list(packages.values())
    _, _, alone = rules.portfolios(rows, ceiling, allowed)
    selected, forced, metrics = rules.portfolios(rows, ceiling, allowed, loads, balances)
    total = Counter()
    for key in selected:
        total.update(loads[key])
    proposed = Counter()
    for key in ids:
        if packages[key]["proposed"]:
            proposed.update(loads[key])
    excess = {pid for pid in proposed if proposed[pid] > balances[pid]}
    trace = []
    for key in ids:
        added = sum(total[pid]+n > balances[pid] for pid, n in loads[key].items()) if key not in selected else 0
        collisions = len(excess & loads[key].keys()) if packages[key]["proposed"] else 0
        action = ("HOLD_PACKAGE" if issues[key] else "REVIEW_PACKAGE" if key in selected else
                  "REPLACE_PROPOSAL" if collisions else "CONTACT_LIMIT" if added else "OUTSIDE_MIX")
        trace.append(decision(key, action, issues[key], dict(
            selected=key in selected, proposed=packages[key]["proposed"],
            spend_minor=packages[key]["spend_minor"], days=detail[calendar][key]["values"]["days"],
            people=len(loads[key]), proposed_over_cap=collisions,
             over_cap_if_added=added, force_cost_minor=forced.get(key))))
    return trace, dict(net_minor=metrics["best_net_minor"], spend_minor=metrics["spend_minor"],
                       extra_budget_minor=metrics["extra_budget_minor"],
                       contact_limit_cost_minor=alone["best_net_minor"]-metrics["best_net_minor"],
                       proposed_gap_minor=metrics["proposed_gap_minor"],
                       proposed_over_cap=len(excess), reach=len(total), touches=sum(total.values()), selected=len(selected))


def concessions(data, checks, detail):
    guard, uplift, exposure, portfolio = DESKS["concessions"]
    contracts, proposals = (source(data, guard, k) for k in ("contracts", "offers"))
    assumptions = source(data, uplift, "renewals")
    book = source(data, exposure, "base")
    options = source(data, portfolio, "offers")
    ids = shared(contracts, proposals, assumptions, book, options)
    params = data[portfolio]["parameters"]
    rt.require(all(data[uplift]["parameters"][k] == params[k] for k in ("scenario_a", "scenario_b")),
               "SCENARIO_BASIS")
    issues = {}
    open_rows = set()
    for k in ids:
        contract, row, deal = contracts[k], assumptions[k], options[k]
        reasons = [issue for name in DESKS["concessions"] for issue in detail[name][k]["issues"]]
        if (book[k]["renews"] != contract["renews"] or book[k]["standard_minor"] != contract["standard_minor"]
                or row["standard_minor"] != contract["standard_minor"] or row["service_minor"] != contract["service_minor"]
                or len({row["concession_minor"], proposals[k]["concession_minor"], deal["concession_minor"]}) != 1):
            reasons.append("CONTRACT_MISMATCH")
        values = detail[uplift][k]["values"]
        if not detail[uplift][k]["issues"] and any(values[field] != deal[field]
                                                 for field in ("base_minor", "a_minor", "b_minor")):
            reasons.append("SCENARIO_AMOUNT_MISMATCH")
        if detail[exposure][k]["values"]["status"] == "open":
            open_rows.add(k)
        issues[k] = reasons
    engine, _ = skill("gtm-" + portfolio)
    chosen, mean, amounts = engine.alternatives(list(options.values()), params,
                                                {k for k in open_rows if not issues[k]})
    trace = []
    for k in ids:
        task = ("CHECK_EVIDENCE" if issues[k] else "LEAVE_CLOSED" if k not in open_rows else
                "BOTH_POLICIES" if k in chosen & mean else "DOWNSIDE_ONLY" if k in chosen else
                "MEAN_ONLY" if k in mean else "STANDARD_TERMS")
        review = detail[uplift][k]["values"]
        trace.append(decision(k, task, issues[k], dict(protected=k in chosen, weighted=k in mean,
                              concession_minor=options[k]["concession_minor"],
                              threshold_bps=review["threshold_bps"],
                              change_a_minor=review.get("delta_a_minor"), change_b_minor=review.get("delta_b_minor"))))
    def expected_discount(selected):
        weight = params["weight_a_bps"]
        units = sum(options[k]["concession_minor"] *
                    (weight*assumptions[k]["a_bps"] + (10000-weight)*assumptions[k]["b_bps"])
                    for k in selected)
        return rt.rounded(units, 10000**2)

    return trace, {**{k: amounts[k] for k in ("eligible", "protected_floor_minor", "weighted_floor_minor",
                                             "protected_mean_minor", "weighted_mean_minor",
                                             "protection_cost_minor", "protected_spend_minor")},
                   "open_minor": checks[exposure]["metrics"]["open_minor"],
                   "protected_expected_discount_minor": expected_discount(chosen),
                   "weighted_expected_discount_minor": expected_discount(mean),
                   "gross_ceiling_bps": checks[exposure]["metrics"]["maximum_bps"]}


def clarifications(data, checks, detail):
    clock, permission, economics, receipt = DESKS["clarifications"]
    windows, grants, cases, questions = [source(data, k, table) for k, table in
                                       zip(DESKS["clarifications"], ("windows", "checks", "cases", "questions"))]
    trace = []
    for key in shared(windows, grants, cases, questions):
        w, g, x, q = windows[key], grants[key], cases[key], questions[key]
        rt.require(g["start_min"] == w["start_min"] and g["due_min"] == q["due_min"] ==
                   w["start_min"] + w["delay_min"] and
                   all(w[c] == x[c] for c in ("start_min", "delay_min", "standard_until", "premium_until")),
                   "CLOCK_BASIS")
        rt.require(all(g[c] == q[c] for c in ("subject", "purpose", "channel")), "PURPOSE_BASIS")
        rights = detail[permission][key]["values"]
        value = detail[economics][key]["values"]
        outcome = detail[receipt][key]["values"]
        issues = [code for k in (permission, clock, economics) for code in detail[k][key]["issues"]]
        visible = rights["at_use"] and not issues
        fields = ("immediate_minor", "yes_minor", "mean_minor", "floor_minor", "silence_minor",
                  "threshold_n", "threshold_d", "guarantee_met")
        evidence = {k: value[k] if visible else None for k in fields}
        if issues:
            task = "CHECK_EVIDENCE"
        elif not rights["at_use"]:
            task = "DO_NOT_ASK"
        elif not value["consider"]:
            task = "KEEP_FALLBACK" if value["immediate_minor"] else "DECLINE"
        elif not rights["at_reply"]:
            task = "REPLY_CLOSED"
        elif detail[receipt][key]["issues"]:
            issues.extend(detail[receipt][key]["issues"])
            task = "RECHECK_TERMS"
        elif outcome["eligible_yes"]:
            task = "REVIEW_PREMIUM"
        else:
            task = "REVIEW_STANDARD" if detail[clock][key]["values"]["fallback_at_reply"] else "DECLINE"
        trace.append(decision(key, task, issues, evidence))
    actions = Counter(row["action"] for row in trace)
    return trace, dict(review_premium=actions["REVIEW_PREMIUM"], review_standard=actions["REVIEW_STANDARD"],
                       denied=actions["DO_NOT_ASK"], reply_closed=actions["REPLY_CLOSED"],
                       keep_now=actions["KEEP_FALLBACK"], decline=actions["DECLINE"],
                       unresolved=sum(row["hold"] for row in trace))


JOIN = {"presales": presales, "placements": placements, "concessions": concessions, "clarifications": clarifications}
