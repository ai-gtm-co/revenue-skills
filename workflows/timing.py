"""Reconstruct decisions at the declared reporting cut and grain."""
from capacity import decision, shared, source
from library import rt, skill

DESKS = {
    "intake": ("receipt-lag", "business-clock", "owner-acceptance", "deadline-queue"),
    "adjustments": ("conversion-receipts", "touch-window", "conversion-revisions", "report-reopening"),
    "vintages": ("crm-vintage", "rate-vintage", "forecast-inclusion", "hindsight-check"),
    "dispatches": ("shipment-grain", "settlement-links", "queue-bridge", "feed-closure"),
}


def agree(keys, rows, code):
    for field in keys.split():
        rt.require(len({r[field] for r in rows}) == 1, code)


def linked(data, detail, name, tables, clocks, keys):
    """Join a complete set of four rosters. A missing or mismatched key invalidates the cut."""
    names = DESKS[name]
    agree(clocks, [data[k]["parameters"] for k in names], "DIFFERENT_CLOCKS")
    sources = [source(data, k, t) for k, t in zip(names, tables.split(), strict=True)]
    for key in shared(*sources, *detail.values()):
        rows = [s[key] for s in sources]
        agree(keys, rows, "WRONG_IDENTITY")
        facts = [detail[n][key] for n in names]
        yield key, rows, [x["values"] for x in facts], [code for x in facts for code in x["issues"]]


def intake(data, checks, detail):
    """One shared service lane in staffed minutes. Keep the current owner during an open offer."""
    rows = linked(data, detail, "intake", "requests cases accounts jobs", "cut_min", "site")
    agree("calendar", data["business-clock"]["tables"]["cases"], "MIXED_SERVICE_CALENDARS")
    ready, trace = [], []
    for key, (origin, case, account, job), (receipt, clock, ownership, effort), issues in rows:
        agree("submitted_min", (origin, case), "WRONG_SUBMISSION")
        if clock["remaining_min"] is not None and clock["remaining_min"] != job["remaining_min"]:
            issues.append("SLA_MISMATCH")
        if ownership["owner"] and job["owner"] != ownership["owner"]:
            issues.append("WRONG_OWNER")
        action = ("SUPPRESSED" if job["suppressed"] else "CHECK" if issues else
                  "UNSEEN" if receipt["received_min"] is None else
                  "EXHAUSTED" if not clock["remaining_min"] else
                  "TOO_LONG" if job["effort_min"] > clock["remaining_min"] else "WAIT")
        if action == "WAIT":
            ready.append(job)
        trace.append(decision(key, action, issues, dict(
            selected=False, rank=None, finish_work_min=None, delayed=receipt["slow"],
            due_min=clock["due_min"], remaining_min=clock["remaining_min"],
            pending=ownership["pending"], owner=ownership["owner"] if action == "WAIT" else None)))
    budget = data["deadline-queue"]["parameters"]["budget_min"]
    plan = skill("gtm-deadline-queue")[0].choose(ready, budget)
    records, work, elapsed = rt.index(trace), rt.index(ready), 0
    for n, key in enumerate(plan["ids"], 1):
        elapsed += work[key]["effort_min"]
        rt.require(elapsed <= min(work[key]["remaining_min"], budget), "OVER_DEADLINE")
        records[key]["action"] = "PREPARE"
        records[key]["values"].update(selected=True, rank=n, finish_work_min=elapsed)
    return trace, dict(prepared=len(plan["ids"]), points=plan["points"], used_min=elapsed,
                       unused_min=budget-elapsed, waiting=len(ready)-len(plan["ids"]),
                       delayed=checks["receipt-lag"]["metrics"]["delayed"],
                       unseen=sum(x["action"] == "UNSEEN" for x in trace))


def adjustments(data, checks, detail):
    """One source event per order line. Preserve counts when the cash value becomes zero."""
    rows = linked(data, detail, "adjustments", "orders conversions orders reports", "cut_min", "source event")
    trace = []
    for key, (order, touch, ledger, report), (receipt, credit, revision, close), issues in rows:
        agree("occurred_min", (order, touch, ledger), "WRONG_CONVERSION_TIME")
        agree("original_minor", (order, ledger), "WRONG_ORIGINAL")
        agree("freeze_min", (ledger, report), "DIFFERENT_CLOSE")
        rt.require(touch["evidence_min"] == report["freeze_min"], "TOUCH_CUTOFF")
        if receipt["first_min"] is not None and receipt["first_min"] != ledger["first_min"]:
            issues.append("ORIGINAL_RECEIPT")
        if revision["active"] is not None:
            prior = revision["active"] - revision["count_change"]
            if (revision["frozen_minor"], prior, revision["current_minor"], revision["active"]) != (
                    report["frozen_minor"], report["original_count"], report["current_minor"], report["current_count"]):
                issues.append("WRONG_REVISION_TOTAL")
        if receipt["first_min"] is None and ledger["first_min"] <= data["conversion-revisions"]["parameters"]["cut_min"]:
            issues.append("MISSING_DELIVERY")
        action = ("CHECK" if issues else "UNSEEN" if receipt["first_min"] is None else
                  "NO_CREDIT" if credit["campaign"] is None else close["status"])
        countable = action not in ("CHECK", "UNSEEN", "NO_CREDIT")
        trace.append(decision(key, action, issues, dict(
            selected=action == "REOPEN", retries=receipt["retries"], attributed=countable,
            frozen_minor=revision["frozen_minor"] if countable else None,
            revised_minor=revision["current_minor"] if countable else None,
            delta_minor=revision["delta_minor"] if countable else None,
            count_change=revision["count_change"] if countable else None)))
    eligible = [x["values"] for x in trace if x["values"]["attributed"]]
    proposed = [x for x in eligible if x["selected"]]
    return trace, dict(proposed=len(proposed), proposed_minor=sum(x["delta_minor"] for x in proposed),
                       attributed=len(eligible), net_minor=sum(x["delta_minor"] for x in eligible),
                       count_change=sum(x["count_change"] for x in eligible),
                       count_corrections=sum(x["count_change"] != 0 for x in eligible),
                       exceptions=sum(x["action"] == "ESCALATE" for x in trace))


def vintages(data, checks, detail):
    """Review gross reproducibility before weighting. Keep the won ledger separate."""
    rows = linked(data, detail, "vintages", "deals lines lines reports", "freeze_min cut_min", "opportunity")
    versions = source(data, "crm-vintage", "history")
    review = data["crm-vintage"]["parameters"]["cut_min"]
    trace = []
    for key, (origin, rate, inclusion, publication), (history, price, stage, audit), issues in rows:
        agree("version", (rate, inclusion, publication), "CROSS_VERSION")
        evidence = versions.get(publication["cited"])
        if (not evidence or evidence["deal"] != key or publication["known_min"] != evidence["known_min"]
                or publication["known_min"] > review or not evidence["verified"]):
            issues.append("CHECK_CITATION")
        if history["frozen"]:
            row = versions[history["frozen"]]
            if row["id"] != rate["version"]:
                issues.append("WRONG_VINTAGE")
            agree("currency local_minor", (rate, row), "SOURCE_AMOUNT")
            agree("stage probability_bps close", (inclusion, row), "FROZEN_TERMS")
        if price["converted_minor"] is not None and price["converted_minor"] != publication["frozen_minor"]:
            issues.append("WRONG_TRANSLATION")
        action = ("CHECK" if issues else "NO_VERSION" if not history["frozen"] else
                  "NO_RATE" if price["converted_minor"] is None else
                  audit["status"] if audit["status"] != "EXPLAINED" else stage["bucket"])
        selected = action in ("OPEN", "WON")
        weighted = rt.rounded(price["converted_minor"] * stage["weight_bps"], 10000) if selected else None
        trace.append(decision(key, action, issues, dict(
            selected=selected, weighted_minor=weighted, age_min=price["age_min"],
            backdated=None if issues else history["frozen"] != history["corrected"],
            variance_minor=audit["delta_minor"] if not issues and price["converted_minor"] is not None else None)))
    def subtotal(action):
        return sum(r["values"]["weighted_minor"] for r in trace if r["action"] == action)
    return trace, dict(included=sum(x["values"]["selected"] for x in trace),
                       open_weighted_minor=subtotal("OPEN"), won_minor=subtotal("WON"),
                       hindsight=sum(x["action"] == "LATER" for x in trace),
                       unpriced=sum(x["action"] == "NO_RATE" for x in trace),
                       disputes=sum(x["action"] in ("VARIANCE", "VERSION") for x in trace))


def dispatches(data, checks, detail):
    """A lane can have a balance without supporting an improvement claim."""
    rows = linked(data, detail, "dispatches", "lanes balances weeks lanes", "close_min cut_min", "hub")
    trace = []
    for key, (lane, money, week, feed), (units, cash, bridge, feeds), issues in rows:
        if feeds["closed"] and units["open_jobs"] is not None and units["open_jobs"] != week["current_all"]:
            issues.append("WRONG_OBLIGATION_COUNT")
        action = ("CHECK" if issues else "WAIT_FEED" if not feeds["closed"] else
                  "BRIDGE" if bridge["changed"] else "CHECK_FILL" if units["below"] else
                  "NO_BASE" if bridge["improvement_bps"] is None else "COMPARABLE")
        verified = not issues and feeds["closed"]
        trace.append(decision(key, action, issues, dict(
            selected=action == "COMPARABLE", currency=cash["currency"], net_minor=cash["net_minor"] if verified else None,
            shipments=units["shipments"] if verified else None, completed=units["completed"] if verified else None,
            open_jobs=units["open_jobs"] if verified else None, fill_bps=units["fill_bps"] if verified else None,
            same_basis=bridge["same_basis"] if verified else None, basis_effect=bridge["basis_effect"] if verified else None,
            improvement_bps=bridge["improvement_bps"] if action == "COMPARABLE" else None)))
    ready = [x["values"] for x in trace if x["values"]["open_jobs"] is not None]
    return trace, dict(comparable=sum(x["selected"] for x in ready),
                       shipments=sum(x["shipments"] for x in ready), completed=sum(x["completed"] for x in ready),
                       open_jobs=sum(x["open_jobs"] for x in ready),
                       bridges=sum(x["action"] == "BRIDGE" for x in trace),
                       waiting=sum(x["action"] == "WAIT_FEED" for x in trace),
                       currency_groups=len({x["currency"] for x in ready}))


JOIN = {"intake": intake, "adjustments": adjustments, "vintages": vintages, "dispatches": dispatches}
