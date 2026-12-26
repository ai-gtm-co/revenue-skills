"""Reconcile a Weekly Close against a frozen CRM Diff import. No live lookups."""
from collections import Counter
import csv
import json
import runpy
import sys

from agent import decode, read, write
from route_evidence import digest

CRM = "crm-diff"
WEEK = "weekly-close"
PROFILE = "weekly-close.columns.json"
SIDES = ("source", "staged", "current")


def mapping(files):
    roster = decode(files["crm-diff/steward/roster.json"])
    if type(roster["map_revision"]) is not int or roster["map_revision"] < 1:
        raise ValueError("MAP_REVISION")
    identities = {side: {name: roster[side][name] for name in ("aliases", "primary")}
                  for side in ("source", "staged")}
    policy = decode(files["weekly-close/policy.json"])
    rules = {key: policy[key] for key in ("revision", "stages", "old", "new")}
    return dict(map_revision=roster["map_revision"], crm_map_sha256=digest(files["crm-diff/map.json"]),
                crosswalk_sha256=digest(files["crm-diff/exports/crosswalk.json"]),
                identities_sha256=digest(identities), weekly_columns_sha256=digest(files[PROFILE]),
                weekly_rules_sha256=digest(rules))


def proposed_mapping(folder):
    names = ("crm-diff/map.json", "crm-diff/exports/crosswalk.json", "crm-diff/steward/roster.json",
             "weekly-close/policy.json", PROFILE)
    return mapping({name: read(folder / name) for name in names})


def example(folder, controls, context):
    """Only the fictional starter supplies its own reviewed controls."""
    cutoff, previous = "2026-11-30T12:00:00Z", "2026-11-23T12:00:00Z"
    context.update(scope="region1", case_id="cold-fork", revision="nov-30")
    week = folder / WEEK
    week.mkdir(mode=0o700)

    def save(path, value):
        write(path, (json.dumps(value, indent=2) + "\n").encode(), ".json")

    def roster(at, ids):
        return dict(at=at, ids=ids, complete=True, pages_expected=1, pages_received=1)

    ids = ["FX9001", "FX9002", "FX9003"]
    common = dict(scope=context["scope"], edition=context["revision"])
    save(week / "policy.json", dict(schema="weekly-cut/2", **common, follows=None, restates=None,
         reason=None, previous=previous, current=cutoff, start="2026-10-01", end="2026-12-31",
         owner="sales-ops", due="2026-12-02T12:00:00Z", source="second", revision="book-1",
         stages=["discovery", "qualified", "won", "lost"], old=["qualified"],
         new=["qualified", "discovery"], synthetic=True))
    save(week / "control.json", dict(schema="close-control/1", **common, steward="finance",
         previous=roster(previous, ids[:2]), current=roster(cutoff, ids),
         events=[dict(deal="FX9003", kind="scope_in", effective=cutoff, proof="scope-31")], decisions=[]))
    fields = "deal_id,stage,amount_minor,currency,close_date"
    opening = fields + "\nFX9001,qualified,4650000,USD,2026-12-01\nFX9002,discovery,1824,EUR,2026-12-11\n"
    current = opening.replace("4650000", "4650001") + "FX9003,won,22400,USD,2026-11-28\n"
    write(week / "previous.csv", opening.encode(), ".csv")
    write(week / "current.csv", current.encode(), ".csv")
    table = dict(fields={k: k for k in fields.split(",")}, ignore=[])
    save(folder / PROFILE, dict(schema="revenue-columns/1", tool=WEEK, approved=True,
                                tables={"previous.csv": table, "current.csv": table}))
    controls[WEEK]["population"] = dict(schema="close-population-control/1", approved=True,
        workspace="cold-fork", source="first", staged="second", scope="region1", cutoff=cutoff,
        population="full", currency_scale=2, close_revision="book-1", mapping=proposed_mapping(folder))


def withheld(reason):
    # An incomplete export has no known upper bound, including on the number of missing IDs.
    return dict(schema="close-population/1", state="UNVERIFIED", reasons=[reason],
                differences=None, currency_minor=None, unknown_exposure=dict(unbounded=True, deals=None))


def compare(case, book, trace, summary, control):
    """Use canonical identities after CRM alias resolution. Count the full book before exclusions."""
    rows = {}
    for side in ("source", "staged"):
        rows[side] = {k: (v.currency, v.cents, v.stage) for k, v in getattr(case, side).deals.items()}
    rows["current"] = {k: (unit, amount, stage if stage in ("won", "lost") else "open")
                       for k, (stage, amount, unit, _) in book["current"].items()}
    # Both native readers preserve input order. Counts start at 2 for the first record after a header.
    positions = {name: {key: n for n, key in enumerate(records, 2)} for name, records in rows.items()}
    totals = {}
    for side, records in rows.items():
        for unit, amount, status in records.values():
            money = totals.setdefault(unit, Counter())
            money[side] += amount
            if status == "open":
                money[side + "_open"] += amount

    def reference(deal):
        return "deal-" + digest([control["workspace"], control["scope"], deal])[:24]

    differences, reasons = [], set()
    unknown = 0
    for deal in sorted(set().union(*rows.values())):
        legs = {side: records.get(deal) for side, records in rows.items()}
        missing = [side for side, row in legs.items() if row is None]
        observed = [row for row in legs.values() if row is not None]
        codes = ["MISSING_" + name.upper() for name in missing]
        for i, field in enumerate(("CURRENCY", "AMOUNT", "STATUS")):
            if len({row[i] for row in observed}) > 1:
                codes.append(field + "_MISMATCH")
        if not codes:
            continue
        unknown += bool(missing)
        reasons.update(codes)
        differences.append(dict(reference=reference(deal), reasons=codes, **{
            name: dict(record=positions[name][deal], currency=row[0], amount_minor=row[1], status=row[2]) if row else None
            for name, row in legs.items()}))
        for name, row in legs.items():
            if row:
                totals[row[0]][name + "_disputed"] += row[1]

    movement = [dict(reference=reference(row["deal"]), reason=row["reason"], currency=row["currency"],
                     reported_minor=row["reported"]) for row in trace
                if row["deal"] not in book["previous"] or row["deal"] not in book["current"]]
    currency = {}
    for unit, t in sorted(totals.items()):
        reported = summary[unit]["current_new"] if unit in summary else 0
        currency[unit] = dict(
            **{key: t[key] for name in SIDES for key in (name, name + "_open", name + "_disputed")},
            staged_minus_source=t["staged"] - t["source"], current_minus_staged=t["current"] - t["staged"],
            closed=t["current"] - t["current_open"], outside_rule_or_window=t["current_open"] - reported,
            reported=reported)
    return dict(schema="close-population/1", state="HOLD" if differences else "REVIEW",
                **{k: v for k, v in control.items() if k not in ("schema", "approved")}, mapping_reviewed=True,
                counts={name: len(items) for name, items in rows.items()},
                ids_sha256={name: digest(sorted(items)) for name, items in rows.items()},
                reasons=sorted(reasons), differences=differences, membership_changes=movement,
                currency_minor=currency, unknown_exposure=dict(unbounded=False, deals=unknown))


def check(staging, files, results, context, crm, weekly):
    # Import only after connect has verified both complete companion trees. Never import packet code.
    sys.path.extend([str(crm), str(weekly)])
    try:
        from crm_reconcile.prepare import prepare, Case
        from cases.weekly.movement import read_week, movement
    finally:
        del sys.path[-2:]
    control = decode(files["controls.json"])[WEEK]["population"]
    if PROFILE not in files or "crm-diff.columns.json" in files:
        return withheld("MAPPING_DRIFT")
    reviewed = mapping(files)
    if (not isinstance(control, dict)
            or control.get("approved") is not True or decode(files[PROFILE]).get("approved") is not True
            or digest(control.get("mapping")) != digest(reviewed)):
        return withheld("MAPPING_DRIFT")
    source = staging / CRM
    prepared = staging / "prepared"
    report, code = prepare(source / "exports", source / "map.json", source / "steward/roster.json", prepared)
    if code not in (0, 3):
        issues = {item["code"] for item in report["issues"]}
        if "duplicate_identity" in issues:
            return withheld("DUPLICATE_ID")
        if "incomplete_pages" in issues:
            return withheld("INCOMPLETE_PAGES")
        return withheld("CRM_POPULATION_UNVERIFIED")
    case = Case.load(prepared)
    left, right = case.source.manifest, case.staged.manifest
    if left.mapping_revision != control["mapping"]["map_revision"]:
        return withheld("MAPPING_DRIFT")

    # Use the same approved column projection as the weekly agent, then its roster and movement checks.
    agent = runpy.run_path(str(weekly / "agent.py"))
    raw = {k.split("/", 1)[1]: v for k, v in files.items() if k.startswith(WEEK + "/")}
    try:
        normalized = agent["project"](raw, decode(files[PROFILE]), WEEK)
    except agent["Problem"]:
        return withheld("MAPPING_DRIFT")
    folder = staging / "normalized"
    folder.mkdir(mode=0o700)
    for name, data in normalized.items():
        (folder / name).write_bytes(data)
    roster, policy = decode(raw["control.json"]), decode(raw["policy.json"])
    if (any(roster[side]["at"] != policy[side] for side in ("previous", "current"))
            or policy["current"] != left.cutoff or control.get("cutoff") != left.cutoff):
        return withheld("CUTOFF_MISMATCH")
    try:
        book = read_week(folder)
    except ValueError as exc:
        if str(exc).endswith("_DUPLICATE") or str(exc) == "UNIQUE_IDS":
            return withheld("DUPLICATE_ID")
        if str(exc) in ("INCOMPLETE_PREVIOUS", "INCOMPLETE_CURRENT"):
            return withheld("INCOMPLETE_PAGES")
        return withheld("WEEKLY_POPULATION_UNVERIFIED")
    expected = dict(schema="close-population-control/1", approved=True, workspace=left.workspace,
                    source=left.source, staged=right.source, scope=left.scope, cutoff=left.cutoff,
                    population="full", currency_scale=2, close_revision=policy["revision"], mapping=reviewed)
    if (not context or context["case_id"] != left.workspace or context["scope"] != left.scope
            or left.scope != policy["scope"]
            or right.source != policy["source"]
            or digest(expected) != digest(control)):
        return withheld("SOURCE_OR_CUT_MISMATCH")
    if any(results[tool]["state"] not in ("HOLD", "REVIEW") for tool in (CRM, WEEK)):
        return withheld("INCOMPLETE_REVIEW")
    summary, trace, _ = movement(book)
    return compare(case, book, trace, summary, expected)


def reconcile(staging, files, results, context, crm, weekly):
    try:
        proof = check(staging, files, results, context, crm, weekly)
    except (ValueError, KeyError, TypeError, AttributeError, csv.Error):
        proof = withheld("POPULATION_UNVERIFIED")
    step = results[WEEK]
    step["population"] = proof
    if proof["state"] != "REVIEW":
        step.update(state=proof["state"], reason="CLOSE_POPULATION",
                    next="Check the population evidence and restore the reviewed export, roster and mapping.")
