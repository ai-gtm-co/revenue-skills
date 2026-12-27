"""One local opportunity export, independent checks and private call questions."""
from collections import Counter, defaultdict
from datetime import date
import re

import lifecycle
from ops_io import decode, digest, normalized, read, require, write
from ops_map import NATIVE, call_fields, format_hints, key, pipeline_source, suggest, transform, units
from population import Coverage, scale
from standup import NEGATIVE, POSITIVE, STATUS, contact_check, usable

DATES = {"iso-date", "iso-calendar", "iso-day-of-timestamp", "sheet-date", "mdy", "dmy",
         "dmy-dot", "dmy-dash", "mdy-dash", "ymd-slash"}
FORMATS = {
    "deal_id": {"text"}, "owner": {"text"}, "stage": {"stage", "text"},
    "amount_minor": {"integer", "major-0", "major-2", "major-2-comma", "major-2-grouped",
                     "major-2-space", "major-3"},
    "currency": {"currency"}, "close_date": DATES, "next_step_date": DATES, "next_step": {"text"},
}
MISSING_IDS = {"", "-", "--", "(blank)", "(none)", "none", "null", "unknown", "n/a", "unassigned"}
CONTACT_FIELDS = {**dict.fromkeys(NEGATIVE | {"donotcontactc", "emailoptoutc"}, "restriction"),
                  **dict.fromkeys(POSITIVE | {"emailoptin"}, "permission"), **dict.fromkeys(STATUS, "status")}
QUESTIONS = {
    "past_close": "What evidence supports the current stage and a revised close date?",
    "missing_close_date": "What decision date can you substantiate?",
    "check_close_date": "Which calendar date does the source support?",
    "missing_next_step": "What next step is documented?",
    "missing_next_step_date": "When is the recorded step due?",
    "stale_next_step": "Was the scheduled step completed or rescheduled?",
    "check_next_step_date": "What date was recorded for the next step?",
    "contact_restricted": "Review the recorded restriction internally. Do not initiate contact.",
    "check_restriction": "Reconcile contact restrictions internally. Do not initiate contact.",
}
REPAIRS = {
    "identity": "Recover the exact opportunity ID. Reconcile every occurrence before counting the deal.",
    "owner": "Verify the accountable owner in a separate roster before preparing a private question list.",
    "lifecycle": "Review the pipeline's stage definition and the original CRM outcome flags.",
    "money": "Confirm native amount, currency and scale from the source. Re-export missing fields.",
    "calendar": "Confirm the date and next commitment internally against the original opportunity.",
    "restriction": "Preserve the original restrictions and resolve conflicts internally. No outreach.",
}
REQUIREMENTS = {
    "identity": "A source ID, unique across the export.",
    "ownership": "An explicit, unambiguous owner label.",
    "lifecycle": "Consistent stage or CRM outcome evidence.",
    "overdue": "Unique open opportunity with a usable close date.",
    "next_step": "Unique open opportunity with a mapped step or scheduled date column.",
    "staleness": "Unique open opportunity with a usable scheduled step date.",
    "financial": "Unique open opportunity with valid amount and currency scale.",
    "overdue_exposure": "Overdue check and financial check both possible.",
    "restrictions": "A recognized restriction or explicit, readable flags.",
    "owner_review": "Unique open opportunity and a usable owner label.",
}


def register(cmd, local_path):
    p = cmd("pipeline", "Prepare a provisional meeting brief from one local opportunity export.")
    p.add_argument("file", type=local_path)
    p.add_argument("--as-of", required=True, help="Reporting calendar date, YYYY-MM-DD.")
    p.add_argument("--plan", type=local_path, help="Reviewed pipeline-review export map.")
    p.add_argument("--owner", help="Exact owner label for a private internal question list. Requires --out.")
    p.add_argument("--out", type=local_path, help="New private JSON file outside repositories.")


def restriction(row, flags):
    """A restriction on any recognized channel wins. No combination authorizes contact."""
    values = {contact_check(kind, row[i]) for i, kind in flags}
    if "contact_restricted" in values:
        return "restricted"
    return "not_flagged" if values == {None} else "unknown"


def repair_area(code):
    if code in ("check_restriction", "contact_restricted"):
        return "restriction"
    if code in QUESTIONS:
        return "calendar"
    if code.endswith("_id"):
        return "identity"
    if code.endswith("_owner"):
        return "owner"
    if code.endswith(("_currency", "_minor")):
        return "money"
    return "lifecycle"


def mapping_for(headers, mapping, plan):
    extra, conflicts = call_fields(headers)
    fields = NATIVE["pipeline-review"].split()
    _, _, alternatives = suggest({h: key(h) for h in headers}, "pipeline-review", fields)
    if plan is not None:
        require(set(plan.get("call_fields", {})) <= extra.keys(), "Check optional call fields.")
        extra.update(plan.get("call_fields", {}))
    elif mapping["owner"]["from"] and key(mapping["owner"]["from"]) in {
            "companyownerid", "accountownerid", "leadownerid", "contactownerid"}:
        mapping = dict(mapping, owner={"from": None, "format": "text"})
    specs = {**mapping, **extra}
    require(set(specs) == set(FORMATS), "Check optional call fields.")
    positions = {}
    for field, spec in specs.items():
        require(isinstance(spec, dict) and spec.get("format") in FORMATS[field],
                "Check pipeline field formats against the call guide.")
        if "constant" in spec:
            require(field == "currency" and set(spec) == {"constant", "format"}
                    and isinstance(spec["constant"], str) and spec["constant"].strip(),
                    "Only a documented currency can be constant.")
            continue
        require(set(spec) in ({"from", "format"}, {"from", "format", "lookup"})
                and (spec["from"] is None or spec["from"] in headers), "Check pipeline source headers.")
        if "lookup" in spec:
            require(field in ("currency", "stage") and isinstance(spec["lookup"], dict),
                    "Only stage and currency lookups are supported.")
        if spec["from"] is not None:
            positions[field] = headers.index(spec["from"])
    require(positions and len(set(positions.values())) == len(positions), "Map distinct source columns.")
    absent = [f for f in specs if f not in positions and "constant" not in specs[f]]
    ambiguous = [f for f in absent if f in alternatives or f in conflicts]
    return specs, positions, absent, ambiguous


def parse_row(row, positions, specs, layout, reviewed):
    values, errors = {}, {}
    for field, spec in specs.items():
        cell = row[positions[field]] if field in positions else spec.get("constant", "")
        if not cell.strip():
            errors[field] = "missing_" + field
            continue
        try:
            if field in ("close_date", "next_step_date") and not reviewed:
                require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", cell.strip()),
                        "Confirm the calendar in a reviewed map.")
            values[field] = transform(cell, spec, layout)
        except (ValueError, ArithmeticError, KeyError):
            errors[field] = "check_" + field
    if len(values.get("amount_minor", "")) > 19:
        errors["amount_minor"] = "check_amount_minor"
    code = values.get("currency")
    if code and (code in {"XXX", "XTS", "UNK", "NAN"} or scale(code) is None
                 or not units(code, specs["amount_minor"]["format"])):
        errors["currency"] = "check_currency"
    return values, errors


def identities(rows, positions):
    counts, first, conflicts = Counter(), {}, set()
    variants = defaultdict(set)
    for row in rows:
        if "owner" in positions:
            owner = row[positions["owner"]]
            variants[normalized(owner)].add(owner)
        if "deal_id" in positions:
            ref = row[positions["deal_id"]].strip()
            if normalized(ref) not in MISSING_IDS:
                counts[ref] += 1
                if first.setdefault(ref, row) != row:
                    conflicts.add(ref)
    return counts, conflicts, {name for name in variants if len(variants[name]) > 1}


def owner_brief(records, owner, cut):
    require(any(r["owner"] == owner and "owner_review" in r["eligible"] for r in records),
            "Check the exact owner label and resolve identity or ownership exceptions privately.")
    questions = []
    for r in records:
        if r["owner"] != owner or "owner_review" not in r["eligible"]:
            continue
        issues = [code for code in r["issues"] if code in QUESTIONS]
        if issues:
            questions.append(dict(row=r["row"], id=r["id"], owner=owner, issues=issues,
                                  close_date=r["close_date"], next_step_date=r["next_step_date"],
                                  contact_restriction=r["contact_restriction"],
                                  questions=[QUESTIONS[code] for code in issues]))
    summary = dict(schema="pipeline-owner/1", as_of=cut, state="HOLD" if questions else "REVIEW",
                   authority="none", population="UNVERIFIED", rows=len(questions),
                   next="Internal questions only. Verify recipient access. No outreach or edits.")
    return summary, dict(summary, owner=owner, records=questions)


def pipeline(args):
    try:
        cut = date.fromisoformat(args.as_of).isoformat()
    except ValueError:
        cut = None
    require(cut and cut == args.as_of, "Use YYYY-MM-DD for --as-of.")
    require(not args.out or args.out.suffix.lower() == ".json", "Choose a new private .json destination.")
    require(args.owner is None or args.out, "Choose a new private --out file for owner questions.")
    data = read(args.file)
    plan_bytes = read(args.plan) if args.plan else None
    plan = decode(plan_bytes) if args.plan else None
    require(not args.plan or isinstance(plan, dict), "Use a pipeline-review plan.")
    headers, rows, layout, mapping, outcomes = pipeline_source(data, plan)
    specs, positions, absent, ambiguous = mapping_for(headers, mapping, plan)
    flags = [(i, CONTACT_FIELDS[key(h)]) for i, h in enumerate(headers) if key(h) in CONTACT_FIELDS]
    ids, conflicts, variants = identities(rows, positions)
    stages = plan.get("lifecycle") if plan else None
    records, repairs = [], []
    money, exposure = Coverage(), Counter()
    statuses, checks, issues = Counter(), Counter(), Counter()
    for n, row in enumerate(rows, layout.get("header_row", 1) + 1):
        values, errors = parse_row(row, positions, specs, layout, plan is not None)
        ref = row[positions["deal_id"]] if "deal_id" in positions else ""
        owner = row[positions["owner"]] if "owner" in positions else ""
        codes, eligible = [], []
        if normalized(ref) in MISSING_IDS:
            codes.append("missing_deal_id")
        elif ids[ref.strip()] > 1:
            codes.append("duplicate_id")
            if ref.strip() in conflicts:
                codes.append("conflicting_id")
        elif ref != ref.strip() or not usable(ref):
            codes.append("check_deal_id")
        else:
            eligible.append("identity")
        if not usable(owner) or owner == "0":
            codes.append("missing_owner")
        elif normalized(owner) in variants or owner != owner.strip():
            codes.append("check_owner")
        else:
            eligible.append("ownership")

        evidence = lifecycle.evidence(row, outcomes)
        status, basis = lifecycle.classify({**values, **evidence}, stages)
        statuses[status] += 1
        if status == "unresolved":
            codes.append(basis)
            if "stage" in errors:
                codes.append(errors["stage"])
        else:
            eligible.append("lifecycle")
        contact = restriction(row, flags)
        if contact != "unknown":
            eligible.append("restrictions")
        if contact == "restricted":
            codes.append("contact_restricted")
        elif flags and contact == "unknown":
            codes.append("check_restriction")

        if status == "open":
            for field in ("close_date", "amount_minor", "currency"):
                if field in errors:
                    codes.append(errors[field])
        if status == "open" and "identity" in eligible:
            if "next_step" in positions and "next_step" in errors:
                codes.append("missing_next_step")
            if "next_step_date" in positions and "next_step_date" in errors:
                codes.append(errors["next_step_date"])
            if "ownership" in eligible:
                eligible.append("owner_review")
            if "close_date" in values:
                eligible.append("overdue")
                if values["close_date"] < cut:
                    codes.append("past_close")
            if "next_step" in positions or "next_step_date" in positions:
                eligible.append("next_step")
            if "next_step_date" in values:
                eligible.append("staleness")
                if values["next_step_date"] < cut:
                    codes.append("stale_next_step")
            financial_errors = [errors[f] for f in ("currency", "amount_minor") if f in errors]
            if money.observe(values, status, financial_errors) == "open":
                eligible.append("financial")
                if "overdue" in eligible:
                    eligible.append("overdue_exposure")
                    if "past_close" in codes:
                        exposure[values["currency"]] += int(values["amount_minor"])

        checks.update(eligible)
        issues.update(codes)
        record = dict(row=n, id=ref, owner=owner, issues=codes, eligible=eligible,
                      lifecycle=status, lifecycle_basis=basis, close_date=values.get("close_date"),
                      next_step_date=values.get("next_step_date"), contact_restriction=contact)
        if flags:
            record["restriction_evidence"] = {headers[i]: row[i] for i, _ in flags}
        if "financial" in eligible:
            record.update(currency=values["currency"], amount_minor=int(values["amount_minor"]))
        records.append(record)
        repair = [c for c in codes if c not in QUESTIONS or "owner_review" not in eligible
                  or c in ("check_restriction", "contact_restricted")]
        if repair:
            repairs.append(dict(row=n, issues=repair, actions=sorted({repair_area(c) for c in repair})))

    if args.owner is not None:
        summary, report = owner_brief(records, args.owner, cut)
    else:
        coverage = {name: dict(eligible=checks[name], excluded=len(rows) - checks[name], requires=rule)
                    for name, rule in REQUIREMENTS.items()}
        hints = format_hints(headers, rows, specs, layout, ("close_date", "next_step_date", "amount_minor"))
        unavailable = [name for name in absent if name in mapping]
        guidance = ["Reconcile source rows, IDs and coverage before relying on totals."]
        if issues["missing_currency"] or issues["missing_amount_minor"]:
            guidance.append("Recover missing financial fields from the source. Keep date findings separate.")
        if ambiguous or hints or issues["check_close_date"] or issues["check_next_step_date"]:
            guidance.append("Review formats and alternatives with inspect --target pipeline-review --plan.")
        if not args.out:
            guidance.append("Use --out with a new private .json file for row evidence and repairs.")
        summary = dict(schema="pipeline-call/1", state="HOLD" if issues or unavailable or ambiguous else "REVIEW",
                       authority="none", population="UNVERIFIED", as_of=cut, rows=len(rows), distinct_ids=len(ids),
                       duplicate_ids=sum(n > 1 for n in ids.values()), conflicting_ids=len(conflicts),
                       lifecycle=dict(statuses), issues=dict(issues), coverage=coverage,
                       unavailable_fields=absent, ambiguous_fields=ambiguous, column_review=hints,
                       excluded_footer=layout.get("excluded_footer"), repair_rows=len(repairs),
                       open_minor=dict(money.amounts["open"]), overdue_minor=dict(exposure),
                       overdue_unpriced_rows=sum("past_close" in r["issues"] and "financial" not in r["eligible"]
                                                 for r in records),
                       next=" ".join(guidance))
        report = dict(summary, input_sha256=digest(data), plan_sha256=digest(plan_bytes) if plan_bytes else None,
                      fields={k: {f: True if f == "lookup" else v for f, v in s.items()} for k, s in specs.items()},
                      restrictions=[headers[i] for i, _ in flags], records=records, repair_queue=repairs,
                      questions=QUESTIONS, repair_actions=REPAIRS)
    if args.out:
        write(args.out, report)
    return summary
