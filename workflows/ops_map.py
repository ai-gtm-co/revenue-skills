"""Discover contracts from column names and convert with a reviewed, reusable map."""
from collections import Counter
import lifecycle
from population import Coverage
from datetime import date, datetime, timedelta
from decimal import Decimal
import re

from ops_io import ROOT, Stop, csv_bytes, decode, digest, normalized, parse, read, require, write

# Native input headers, one record type per target. Companion inputs still apply.
NATIVE = {
    "weekly-close": "deal_id stage amount_minor currency close_date",
    "pipeline-review": "deal_id owner stage amount_minor currency close_date",
    "contacts": "contact_id account_id email owner",
    "accounts": "account_id name domain owner",
    "leads": "lead_ref email owner arrived",
    "lead-routing": "lead_ref received_ms",
    "crm-diff/accounts": "Id ParentId Name Website OwnerId BillingPostalCode",
    "crm-diff/contacts": "Id AccountId",
    "crm-diff/deals": "Id AccountId PrimaryContactId Amount CurrencyIsoCode StageName CreatedDate",
    "forecast-backtest": "cut deal segment latest_input scored_at baseline candidate deadline outcome recorded tie_order",
    "deal-desk": "id job pool minor capacity eligible prior locked terms duty issuer until",
    "reply-desk/events": "event_id case_id account contact thread source edition occurred_at received_at field value replaces base_rev",
    "ranking": "window id scored_at agent baseline",
    "outcomes": "window id observed_at outcome",
}
ADDITIONAL = {
    "weekly-close": ["other cut", "policy.json", "control.json"],
    "lead-routing": ["territory.json"], "crm-diff": ["other exports", "crosswalk.json", "registry.json"],
    "forecast-backtest": ["design.json"], "reply-desk": ["cases", "control", "plans", "register"],
    "ranking": ["outcomes"], "outcomes": ["ranking"],
}
GROUPS = {
    "id": "id recordid hsobjectid",
    "deal_id": "dealid opportunityid dealrecordid",
    "account_id": "accountid companyid organizationid orgid associatedcompanyid parentaccountidvalue",
    "parent": "parentid parentaccountid parentcompanyid",
    "contact_id": "personid contactid primarycontactid associatedcontactid",
    "lead_ref": "leadid leadref prospectid",
    "owner": "ownerid owneridvalue companyownerid accountownerid leadownerid dealownerid contactownerid assigneduserid",
    "stage": "stage dealstage stagename stageid salesstage salesstagecode pipelinephase stepname",
    "close_date": "closedate closingdate expectedclosedate estimatedclosedate dealexpectedclosedate dealclosedate",
    "amount": "amount dealamount value dealvalue estimatedvalue estimatedrevenue opportunityamount",
    "amount_minor": "amountminor dealvalueminor amountcents",
    "currency": "currency currencyisocode dealcurrency dealcurrencycode isocurrencycode currencycode transactioncurrencyidisocurrencycode",
    "opened": "createddate createdate createdtime createdon datecreated createdat addtime dealcreated",
    "updated": "updatedate lastmodifieddate lastmodifiedtime hsLastmodifieddate modifiedtime modifiedon updatedat updatetime",
    "external": "externalid externalkey",
    "postal": "postalcode billingpostalcode zipcode zip",
    "area": "territory region salesregion",
    "arrived": "arrivedat receivedat",
    "next_step": "nextstepdate nextactivitydate",
    "received_ms": "receivedms arrivalms",
    "email": "emailaddress emailaddress1 primaryemail workemail personemail contactemail",
    "domain": "domain companydomain companydomainname accountdomain",
    "name": "accountname companyname organizationname",
    "deal_owner": "dealowner opportunityowner ownername opportunityownerfullname",
}
GROUPS = {k: set(v.lower().split()) for k, v in GROUPS.items()}
ROLES = {"close": "close_date", "account": "account_id", "contact": "contact_id", "deal": "deal_id",
         "lead": "lead_ref", "ownerid": "owner", "stagename": "stage", "createddate": "opened",
         "primarycontactid": "contact_id", "accountid": "account_id", "currencyisocode": "currency",
         "billingpostalcode": "postal", "parentid": "parent"}
ENTITY = {"accounts": "account_id", "targets": "account_id", "contacts": "contact_id",
          "people": "contact_id", "deals": "deal_id", "leads": "lead_ref"}

# Keep opportunity conventions out of contact, lead and other object contracts.
PIPELINE_ALIASES = {
    "deal_id": {"opportunityrecordid", "opportunityid18digit", "opportunityid18", "dealidc", "opportunityidc"},
    "owner": {"opportunityownerid", "hubspotownerid", "assignedtoid", "sellerid", "salesrepid"},
    "stage": {"opportunitystage", "opportunitystagename", "dealstagename", "salesstagec"},
    "close_date": {"opportunityclosedate", "expectedclosedatec", "forecastclosedate", "targetclosedate"},
    "currency": {"opportunitycurrency", "amountcurrency", "dealcurrencyisocode", "hscurrencycode"},
    "amount": {"amountindealcurrency", "amountinoriginalcurrency"},
}


def key(s):
    return "".join(c for c in normalized(s).removeprefix("properties.") if c.isalnum())


def contracts():
    for name, fields in NATIVE.items():
        yield name, fields.split(), ADDITIONAL.get(name.split("/")[0], [])
    for path in sorted((ROOT / "skills").glob("gtm-*/references/input.schema.json")):
        tables = decode(read(path))["properties"]["tables"]["properties"]
        for table, rule in tables.items():
            yield path.parents[1].name + "/" + table, list(rule["items"]["properties"]), [
                *[k for k in tables if k != table], "columns.json", "independent register"]


def candidates(headers, name, field):
    role = ROLES.get(field.lower(), field.lower())
    entity = ENTITY.get(name.split("/")[-1])
    aliases = GROUPS.get(role, set()) | {key(field)}
    if name == "pipeline-review":
        aliases |= PIPELINE_ALIASES.get("amount" if role == "amount_minor" else role, set())
    if role == "id":
        aliases |= GROUPS.get(entity, set())
    if role == entity or (role == "deal_id" and name in ("weekly-close", "pipeline-review")) or (
            role == "lead_ref" and name == "lead-routing"):
        aliases |= GROUPS["id"]
    if role == "owner":
        aliases |= {code for h, code in headers.items() if normalized(h).endswith("_owner_id")}
        if name == "pipeline-review" and not any(v in aliases for v in headers.values()):
            aliases |= GROUPS["deal_owner"] | {"owner", "assignedto", "recordowner", "dealownername",
                                               "opportunityownername", "salesrepname"}
    if role == "amount_minor":
        aliases |= GROUPS["amount"]
    return [h for h, code in headers.items() if code in aliases]


def suggest(headers, target, fields):
    options = {f: candidates(headers, target, f) for f in fields}
    used = Counter(h for matches in options.values() if len(matches) == 1 for h in matches)
    mapping, missing, ambiguous = {}, [], {}
    for f, matches in options.items():
        if len(matches) == 1 and used[matches[0]] == 1:
            source = matches[0]
        else:
            source = None
            if matches:
                ambiguous[f] = matches
            else:
                missing.append(f)
        fmt = "text"
        if f.endswith("_minor"):
            fmt = "integer" if source and key(source) in (GROUPS["amount_minor"] | {key(f)}) else "major-2"
        elif f == "stage" and target in ("weekly-close", "pipeline-review"):
            fmt = "stage"
        elif f.lower() in ("currency", "currencyisocode"):
            fmt = "currency"
        elif f in ("close_date", "CreatedDate") or f in ("close", "opened", "updated") and source and key(source) != key(f):
            fmt = "iso-calendar"
        mapping[f] = {"from": source, "format": fmt}
    return mapping, missing, ambiguous


def call_fields(headers):
    """Optional call evidence stays separate from the six-field conversion contract."""
    mapping, alternatives = {}, {}
    for field, aliases, fmt in (
        ("next_step", {"nextstep", "nextsteps", "hsnextstep", "dealnextstep", "opportunitynextstep"}, "text"),
        ("next_step_date", {"nextstepdate", "nextactivitydate", "nextfollowupdate", "nexttaskdate",
                            "nextstepdue", "nextstepduedate", "nextstepdatec", "hsnextactivitydate"}, "iso-calendar"),
    ):
        matches = [h for h in headers if key(h) in aliases]
        mapping[field] = {"from": matches[0] if len(matches) == 1 else None, "format": fmt}
        if len(matches) > 1:
            alternatives[field] = matches
    return mapping, alternatives


def inspect(args):
    data = read(args.file)
    options = dict(header_row=args.header_row, sheet=args.sheet, encoding=args.encoding,
                   delimiter="\t" if args.delimiter == "tab" else args.delimiter)
    if not args.fields and args.target in (None, "pipeline-review", "weekly-close"):
        options["deal_report"] = True
    headers, rows, layout = parse(data, **options)
    codes = {h: key(h) for h in headers}
    custom = args.fields.split(",") if args.fields else []
    require(not custom or (len(set(custom)) == len(custom) and all(re.fullmatch(r"[A-Za-z][\w.-]{0,79}", c)
                                                                   for c in custom)), "Check custom field names.")
    target = "custom" if custom else args.target
    choices = [("custom", custom, [])] if custom else list(contracts())
    ranked = []
    for name, fields, additional in choices:
        if target and target != name:
            continue
        mapping, missing, ambiguous = suggest(codes, name, fields)
        count = len(fields) - len(missing) - len(ambiguous)
        if target or count >= 2 and (count >= 3 or name in NATIVE or len(fields) > 2):
            ranked.append((count / len(fields), count, name, mapping, missing, ambiguous, additional))
    require(not target or ranked, "Unknown target. Use targets or --fields.")
    ranked.sort(key=lambda r: (-(r[0] * min(r[1], 4)), -r[1], r[2]))
    response = dict(layout=layout, rows=len(rows), columns=len(headers), contracts_considered=1 if target else len(choices),
                    matches=[dict(target=n, mapped=k, total=len(m), missing=x, ambiguous=list(y), also_need=z)
                             for _, k, n, m, x, y, z in ranked[:8]],
                    next="Review the mapping, units, time zone, population and companion inputs before use.")
    if args.headers:
        response["headers"] = headers
    if not ranked:
        response["next"] = "Specify --target or --fields and save --plan to map custom labels."
    if target:
        _, _, name, mapping, missing, ambiguous, _ = ranked[0]
        if name in ("pipeline-review", "weekly-close"):
            hints = format_hints(headers, rows, mapping, layout)
            response["column_review"] = hints
            mapping = proposed(mapping, hints)
        used = {v["from"] for v in mapping.values()}
        issues = {}
        for f, spec in mapping.items():
            if spec["from"]:
                i = headers.index(spec["from"])
                cells = [row[i] for row in rows]
                blanks = sum(not c.strip() for c in cells)
                bad = 0
                for c in cells:
                    try:
                        transform(c, spec, layout)
                    except (ValueError, ArithmeticError, KeyError, OverflowError):
                        bad += 1
                issue = dict(blank=blanks, check_format=bad)
                if key(f) in ("dealid", "id", "leadref"):
                    filled = [v for v in cells if v]
                    issue["duplicate_occurrences"] = len(filled) - len(set(filled))
                if any(issue.values()):
                    issues[f] = issue
        response.update(checks=issues, unused=len(headers) - len(used), fields=mapping if args.headers else list(mapping))
        if args.plan:
            plan = dict(schema="export-map/1", target=name, options=options, layout=layout,
                        headers=headers, fields=mapping, alternatives=ambiguous)
            if name in ("pipeline-review", "weekly-close"):
                plan["lifecycle"] = lifecycle.profile(headers, rows, mapping["stage"]["from"])
            if name == "pipeline-review":
                extra, plan["call_alternatives"] = call_fields(headers)
                plan["call_fields"] = proposed(extra, format_hints(headers, rows, extra, layout, ("next_step_date",)))
            write(args.plan, plan)
            response["next"] = "Review the plan. Fill null sources and confirm units, dates and stage codes. Run convert --approve."
    else:
        require(not args.plan, "Choose --target or --fields when saving a plan.")
    return response


def transform(cell, spec, layout):
    fmt = spec["format"]
    if not cell:
        return ""
    if "lookup" in spec:
        cell = spec["lookup"][cell]
        require(isinstance(cell, str) and cell.strip(), "Invalid lookup result.")
    if fmt == "stage":
        require(not cell.strip().isdigit() or "lookup" in spec, "Translate numeric stage codes using a lookup.")
        return cell
    if fmt == "text":
        return cell
    s = cell.strip()
    if fmt == "integer":
        require(re.fullmatch(r"[0-9]+", s), "Expected a nonnegative integer.")
        return str(int(s))
    if fmt == "currency":
        require(re.fullmatch("[A-Za-z]{3}", s), "Use currency codes.")
        return s.upper()
    if fmt == "yes-no":
        return {"yes": "true", "no": "false", "1": "true", "0": "false",
                "true": "true", "false": "false"}[s.casefold()]
    if fmt in ("major-0", "major-3"):
        digits = int(fmt[-1])
        pattern = r"[0-9]{1,16}" + (r"(?:\.[0-9]{1,3})?" if digits else "")
        require(re.fullmatch(pattern, s), "Check declared currency scale.")
        return str(int(Decimal(s) * 10 ** digits))
    if fmt in ("major-2", "major-2-comma", "major-2-grouped", "major-2-space"):
        if fmt == "major-2-space":
            require(re.fullmatch(r"(?:[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3})+|[0-9]+)(?:\.[0-9]{1,2})?", s),
                    "Check space-grouped thousands.")
            s = re.sub(r"[ \u00a0\u202f]", "", s)
        if fmt == "major-2-comma":
            require(re.fullmatch(r"(?:[0-9]{1,3}(?:[. \u00a0\u202f][0-9]{3})+|[0-9]+)(?:,[0-9]{1,2})?", s),
                    "Check decimal comma.")
            s = re.sub(r"[. \u00a0\u202f]", "", s).replace(",", ".")
        if fmt == "major-2-grouped":
            require(re.fullmatch(r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]{1,2})?", s),
                    "Check thousands separator.")
            s = s.replace(",", "")
        require(re.fullmatch(r"[0-9]{1,16}(?:\.[0-9]{1,2})?", s), "Check amount and scale.")
        return str(int(Decimal(s) * 100))
    if fmt == "sheet-date":
        require(layout.get("epoch") in ("1900", "1904") and s.isdigit(), "Check date system.")
        number = int(s)
        if layout["epoch"] == "1904":
            return (date(1904, 1, 1) + timedelta(days=number)).isoformat()
        require(number > 0 and number != 60, "Invalid serial date.")
        return (date(1899, 12, 31) + timedelta(days=number - (number > 60))).isoformat()
    if fmt == "iso-day-of-timestamp":
        require("T" in s, "Expected an ISO timestamp.")
        return datetime.fromisoformat(s).date().isoformat()
    if fmt in ("iso-date", "iso-calendar"):
        if fmt == "iso-calendar" and re.fullmatch(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:\.\d{1,6})?)?(?:Z|[+-]\d\d:\d\d)?", s):
            # A date field uses the calendar date as exported. Never shift it to the host timezone.
            return datetime.fromisoformat(s).date().isoformat()
        require(re.fullmatch(r"\d{4}-\d\d-\d\d", s), "Check date order.")
        return date.fromisoformat(s).isoformat()
    calendars = {"mdy": "%m/%d/%Y", "dmy": "%d/%m/%Y", "dmy-dot": "%d.%m.%Y",
                 "dmy-dash": "%d-%m-%Y", "mdy-dash": "%m-%d-%Y", "ymd-slash": "%Y/%m/%d"}
    if fmt in calendars:
        return datetime.strptime(s, calendars[fmt]).date().isoformat()
    raise Stop("Unsupported format.")


def format_hints(headers, rows, mapping, layout, fields=("close_date", "amount_minor")):
    """Propose a single common interpretation. Never decide an ambiguous date by voting."""
    result = {}
    for name in fields:
        spec = mapping.get(name, {})
        if spec.get("from") not in headers or "lookup" in spec:
            continue
        i = headers.index(spec["from"])
        formats = (("iso-calendar", "mdy", "dmy", "dmy-dot", "mdy-dash", "dmy-dash", "ymd-slash")
                   if name != "amount_minor" else ("major-2", "major-2-grouped", "major-2-comma", "major-2-space"))
        if spec["format"] not in formats:
            continue
        possible, count = set(formats), 0
        for row in rows:
            cell = row[i].strip()
            if not cell:
                continue
            count += 1
            for fmt in list(possible):
                try:
                    transform(cell, {"format": fmt}, layout)
                except (ValueError, KeyError, ArithmeticError, OverflowError):
                    possible.remove(fmt)
            if not possible:
                break
        if not count:
            continue
        if name == "amount_minor" and "major-2" in possible:
            continue
        if len(possible) == 1:
            choice = next(iter(possible))
            if choice != spec["format"]:
                result[name] = {"suggested": choice, "matching_rows": count}
        elif not possible:
            result[name] = {"review": "mixed_or_invalid"}
        else:
            result[name] = {"review": "ambiguous", "choose": sorted(possible)}
    return result


def proposed(mapping, hints):
    return {k: dict(v, format=hints.get(k, {}).get("suggested", v["format"])) for k, v in mapping.items()}


def units(currency, fmt):
    """Catch common scale errors. A plan still needs independent currency review."""
    if not fmt.startswith("major-"):
        return True
    zero = "BIF CLP DJF GNF ISK JPY KMF KRW PYG RWF UGX VND VUV XAF XOF XPF".split()
    three = "BHD IQD JOD KWD LYD OMR TND".split()
    scale = 0 if currency in zero else 3 if currency in three else 2
    return currency not in ("CLF", "UYW") and fmt[6] == str(scale)


def convert(args):
    require(args.approve, "Review the saved plan first, then supply --approve.")
    plan = decode(read(args.plan))
    require(plan["schema"] == "export-map/1", "Check map version.")
    fields = plan["fields"]
    if plan["target"] != "custom":
        contract = next((cols for name, cols, _ in contracts() if name == plan["target"]), None)
        require(contract and set(fields) == set(contract), "Check target columns.")
    else:
        contract = list(fields)
    data = read(args.file)
    headers, rows, layout = parse(data, **plan["options"])
    require(layout == plan["layout"] and set(headers) == set(plan["headers"]), "Layout changed. Inspect again.")
    require(rows and fields, "No data to convert.")
    positions = {}
    for n, f in enumerate(contract, 1):
        spec = fields[f]
        require(set(spec) in ({"from", "format"}, {"from", "format", "lookup"}, {"constant", "format"})
                and ("from" in spec and spec["from"] in headers or "constant" in spec and
                     isinstance(spec["constant"], str) and spec["constant"].strip()),
                f"Map target column {n} to an exact header or explicit constant.")
        if "from" in spec:
            positions[f] = headers.index(spec["from"])
    require(len(set(positions.values())) == len(positions), "Each selected source must have one destination.")
    output = []
    for index, row in enumerate(rows, 2):
        values = []
        for col, f in enumerate(contract, 1):
            spec = fields[f]
            try:
                value = transform(row[positions[f]] if f in positions else spec["constant"], spec, layout)
                if plan["target"] == "weekly-close":
                    require(value.strip(), "Missing deal field.")
                values.append(value)
            except (ValueError, ArithmeticError, OverflowError, KeyError, TypeError):
                raise Stop(f"Check logical row {index}, target column {col}, format and lookup.") from None
        if "currency" in contract and "amount_minor" in contract:
            require(units(values[contract.index("currency")], fields["amount_minor"]["format"]),
                    f"Check currency scale at logical row {index}. Split mixed scales.")
        output.append(values)
    if plan["target"] == "weekly-close":
        require(len(set(row[0] for row in output)) == len(output), "Resolve duplicate deal IDs before conversion.")
    result = csv_bytes(contract, output)
    write(args.out, result)
    guidance = "Reconcile the row count and totals against the source, then run the native review."
    if plan["target"] == "leads":
        guidance = ("Staging only. This table omits contact restrictions. Run ops.py inbound on the "
                    "original export before standup. Never infer permission from owner or email.")
    return dict(rows=len(output), columns=len(contract), input_sha256=digest(data), output_sha256=digest(result),
                next=guidance)


def pipeline_source(data, plan):
    """Share reader, saved-layout checks and lifecycle evidence across pipeline commands."""
    target = "pipeline-review"
    fields = NATIVE[target].split()
    if plan is not None:
        require(plan["schema"] == "export-map/1" and plan["target"] == target and set(plan["fields"]) == set(fields),
                "Use a pipeline-review plan.")
        headers, rows, layout = parse(data, **plan["options"])
        require(layout == plan["layout"] and set(headers) == set(plan["headers"]), "Layout changed. Inspect again.")
        mapping = plan["fields"]
    else:
        headers, rows, layout = parse(data, deal_report=True)
        mapping, _, _ = suggest({h: key(h) for h in headers}, target, fields)
    require(rows, "Supply a deal export.")
    try:
        outcome_columns = lifecycle.columns(headers)
    except ValueError:
        raise Stop("Resolve competing closed, won, lost or pipeline columns before triage.") from None
    return headers, rows, layout, mapping, outcome_columns


def triage(args):
    """Separate open-deal work from closed deals and unresolved evidence."""
    data = read(args.file)
    cut = date.fromisoformat(args.as_of)
    plan = decode(read(args.plan)) if args.plan else None
    headers, rows, layout, mapping, outcome_columns = pipeline_source(data, plan)
    fields = NATIVE["pipeline-review"].split()
    stage_map = plan.get("lifecycle") if args.plan else None
    statuses = Counter()
    hints = format_hints(headers, rows, mapping, layout)
    selected = [s["from"] for s in mapping.values() if s.get("from") is not None]
    require(len(set(selected)) == len(selected) and set(selected) <= set(headers), "Check the field map.")
    absent = [f for f in fields if mapping[f].get("from") is None and "constant" not in mapping[f]]
    require(len(absent) < len(fields), "Use inspect --target pipeline-review --plan to map these labels.")
    positions = {h: headers.index(h) for h in selected}

    def get(row, field):
        spec = mapping[field]
        if "constant" in spec:
            return spec["constant"]
        return row[positions[spec["from"]]] if spec.get("from") is not None else ""

    ids = Counter(get(row, "deal_id").strip() for row in rows)
    counts, queue = Counter(), []
    coverage = Coverage()
    for n, row in enumerate(rows, layout.get("header_row", 1) + 1):
        values, issues = {}, []
        for f in fields:
            if f in absent:
                continue
            cell = get(row, f)
            if not cell.strip():
                issues.append("missing_" + f)
                continue
            try:
                values[f] = transform(cell, mapping[f], layout)
            except (ValueError, ArithmeticError, KeyError, OverflowError):
                issues.append("check_" + f)
        if "currency" in values and "amount_minor" in values and not units(
                values["currency"], mapping["amount_minor"]["format"]):
            issues.append("check_currency")
        ref = get(row, "deal_id").strip()
        if ref and ids[ref] > 1:
            issues.append("duplicate_id")
        outcome, reason = lifecycle.classify(dict(values, **lifecycle.evidence(row, outcome_columns)), stage_map)
        statuses[outcome] += 1
        if outcome == "unresolved":
            issues.append(reason)
        if len(values.get("amount_minor", "")) > 19:
            issues.append("check_amount_minor")
        group = coverage.observe(values, outcome, [*issues, *absent])
        if group == "open" and "close_date" in values:
            try:
                if date.fromisoformat(values["close_date"]) < cut:
                    issues.append("past_close")
            except ValueError:
                issues.append("check_close_date")
        if issues:
            counts.update(issues)
            todo = []
            if outcome == "unresolved":
                todo.append("Review the stage in this pipeline and check the CRM outcome flags.")
            if any(k.endswith(("_id", "_owner")) for k in issues):
                todo.append("Verify the record ID and accountable owner in the source.")
            if any(k.endswith(("_minor", "_currency")) for k in issues):
                todo.append("Confirm the amount, currency and export format.")
            if any(k.endswith(("_stage", "_close_date")) or k == "past_close" for k in issues):
                todo.append("Confirm the current stage and next buyer commitment before moving the close date.")
            def label(value):
                unsafe = not value.isprintable() or re.match(r"[=+@\-＝＋－＠]", value.lstrip())
                return "[see source row]" if unsafe else value
            queue.append([n, label(ref), label(values.get("owner", "unassigned")),
                          (cut + timedelta(days=1)).isoformat(), " ".join(issues), " ".join(todo), group])
    # A constant in a conversion plan is never a source ID. Compare raw text including spaces.
    id_spec = mapping["deal_id"]
    id_column = id_spec.get("from") if "constant" not in id_spec else None
    raw_ids = [row[positions[id_column]] or None for row in rows] if id_column else [None] * len(rows)
    report = coverage.report(args.control, args.scope, args.as_of, raw_ids)
    mismatch = report["control"]["state"] == "MISMATCH"
    strict_hold = args.strict and (report["excluded_rows"] or report["control"].get("identity") != "MATCH")
    if args.out:
        write(args.out, csv_bytes(["row", "deal_id", "owner", "review_by", "issues", "action", "group"], queue))
    return dict(state="UNVERIFIED" if mismatch or strict_hold else "HOLD" if absent or queue else "REVIEW",
                population="UNVERIFIED", rows=len(rows), coverage=report, execution="COMPLETED",
                lifecycle=dict(statuses), column_review=hints, excluded_footer=layout.get("excluded_footer"),
                flagged_rows=len(queue), issues=dict(counts), unavailable_fields=absent, input_sha256=digest(data),
                next="Check independent deal_ids, scope, page coverage, totals and excluded rows before using this cut."
                if mismatch or strict_hold else "Map missing fields with inspect --target pipeline-review. "
                "For independent date checks on the original export use ops.py pipeline. "
                "Keep this coverage summary with the repair CSV."
                if absent else "Inspect the file with --target pipeline-review --plan and confirm column formats."
                if hints else "Review exceptions against the open pipeline and verify the source population.")
