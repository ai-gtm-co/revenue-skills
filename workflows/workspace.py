"""Prepare a private, reusable workspace from a folder of revenue exports."""
from collections import Counter
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile
from datetime import datetime
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import export_receipt
import lifecycle
import packet_profiles
from local_paths import local_path
from ops_io import ROOT, Stop, csv_bytes, decode, digest, parse, private, read, require, write
from ops_map import GROUPS, NATIVE, contracts, format_hints, key, proposed, suggest, transform, units
from seller import LINKS, build, brief, context, instant

INPUTS = decode(read(ROOT / "workflows/workspace_inputs.json"))
PACKET_PATHS = {tool + "/" + dest: (tool, dest) for tool, fields in INPUTS.items() for dest in fields}
SUFFIXES = {".csv", ".tsv", ".psv", ".xlsx", ".json", ".jsonl", ".ndjson"}
FIELDS = {
    "accounts": "account_id owner renewal_date risk expansion notice_days account_name owner_name",
    "contacts": "contact_id account_id do_not_contact",
    "deals": "deal_id account_id contact_id owner stage is_closed is_won is_lost pipeline amount_minor currency close_date next_step_date last_activity do_not_contact deal_name owner_name duration_minutes",
    "activities": "activity_id account_id contact_id deal_id owner kind due_at status do_not_contact owner_name duration_minutes",
    "leads": "lead_ref account_id contact_id owner due_at status received_ms do_not_contact territory arrived_at queue owner_name duration_minutes",
}
EXTRA = {
    "deal_name": "opportunityname dealname",
    "account_name": "companyname organizationname",
    "owner_name": "salesrepname assignedtoname opportunityownername dealownername",
    "duration_minutes": "estimatedminutes durationinminutes meetingminutes effortminutes",
    "queue": "queueid queuename inboundqueue responsequeue",
    "notice_days": "noticeperioddays renewalnoticedays cancellationnoticedays",
    "territory": "territoryid territoryname salesregion",
    "arrived_at": "receivedat createdat createddate createdtime datecreated",
    "activity_id": "taskid eventid engagementid meetingid",
    "kind": "activitytype tasktype eventtype type",
    "due_at": "due duedate duedatetime starttime startsat meetingstart activitydate activitydatetime scheduledat followupdue",
    "next_step_date": "nextactivitydate nextfollowupdate nexttaskdate",
    "last_activity": "lastactivitydate lastcontacted lastactivityat",
    "do_not_contact": "optout optedout emailoptout hasoptedoutofemail donotemail unsubscribed",
    "risk": "atrisk renewalrisk churnrisk",
    "expansion": "expansionsignal upsellopportunity",
    "status": "activitystatus taskstatus leadstatus",
    "owner": "assignedto assignedtoid repid sellerid dealowner opportunityowner recordowner",
    "renewal_date": "contractenddate nextrenewaldate",
    **{name: " ".join(aliases) for name, aliases in lifecycle.ALIASES.items()},
}
PRIMARY = {role: value.split()[0] for role, value in FIELDS.items()}


# Each tool keeps its own ID namespace. Only an explicit crosswalk may connect it.
REFERENCES = {
    "crm-diff": ("exports/source/deals.csv", "Record ID"),
    "weekly-close": ("current.csv", "deal_id"),
    "forecast-backtest": ("history.csv", "deal"),
    "lead-routing": ("arrivals.csv", "lead_ref"),
    "revenue-skills": ("tables/accounts.csv", "id"),
    "deal-desk": ("approvals.csv", "id"),
    "reply-desk": ("cases.csv", "case_id"),
    "approval-graph": ("queue.json", "items.reference"),
    "delivery-recovery": ("correction.json", "receipt.reference"),
    "sales-claim-checker": ("delta.json", "claims.claim"),
}


def attach(graph, bridges, tools, paths, inventory, issues, profiles):
    """Bind one unambiguous source reference per reviewed link. No claim about its validity."""
    counts = Counter((r[0], r[1]) for r in bridges)
    requested = {tool for tool, *_ in bridges if tool in REFERENCES}
    evidence = {}
    for tool in requested:
        dest, field = REFERENCES[tool]
        name = tools[tool]["sources"].get(dest)
        if not name:
            continue
        data = read(paths[name])
        require(digest(data) == inventory[name]["sha256"], "Evidence changed. Rebuild the workspace.")
        if dest.endswith(".csv"):
            headers, rows, _ = parse(data)
            if tool in profiles:
                if tool == "crm-diff":
                    field = decode(read(paths["crm-diff/map.json"]))["source"]["columns"]["deals"]["deal_id"]
                elif tool == "revenue-skills":
                    field = decode(read(paths["revenue-skills/tables/columns.json"]))["tables"]["accounts"]["id"]
                field = profiles[tool]["tables"][dest]["fields"][field]
            index = headers.index(field)
            values = [(r[index], {"row": n}) for n, r in enumerate(rows, 2)]
        else:
            parent, attr = field.split(".")
            obj = decode(data).get(parent, [])
            items = [obj] if isinstance(obj, dict) else obj
            values = [(r.get(attr), {"field": f"{parent}.{attr}" if isinstance(obj, dict)
                                    else f"{parent}[{n}].{attr}"}) for n, r in enumerate(items) if isinstance(r, dict)]
        for ref, location in values:
            evidence.setdefault((tool, ref), []).append(dict(file=name, **location))
    for n, (tool, ref, entity, identifier) in enumerate(bridges, 2):
        match = graph["records"].get(LINKS.get(entity), {}).get(identifier)
        sources = evidence.get((tool, ref), [])
        if not match or not ref or counts[tool, ref] != 1 or len(sources) != 1:
            issues.append(dict(file="links.csv", row=n, issue="UNRESOLVED_WORKFLOW_LINK"))
            continue
        match.setdefault("workflow_links", []).append(dict(tool=tool, reference=ref, source=sources[0], link_row=n))
    graph["issues"] = len(issues)


def role_of(path, codes):
    """Use table-specific evidence ahead of foreign keys on the same row."""
    stem = key(path.stem)
    known = {"opportunities": "deals", "companies": "accounts", "people": "contacts",
             "tasks": "activities", "meetings": "activities", "events": "activities"}
    hint = known.get(stem, stem)
    if hint in FIELDS:
        return hint
    if codes & {"activityid", "taskid", "meetingid", "eventid", "engagementid"} and codes & (
            {"dueat", "kind", "activitytype"} | set(EXTRA["due_at"].split())):
        return "activities"
    if codes & GROUPS["stage"] and codes & (GROUPS["deal_id"] | GROUPS["close_date"] | GROUPS["amount"] | GROUPS["amount_minor"]):
        return "deals"
    if codes & GROUPS["lead_ref"]:
        return "leads"
    if codes & (GROUPS["contact_id"] | {"email", "emailaddress", "donotcontact", "optedout"}):
        return "contacts"
    if codes & (GROUPS["name"] | GROUPS["domain"] | {"renewaldate", "expansionsignal", "atrisk"}):
        return "accounts"
    return None


def draft(headers, role):
    if not role or role == "ignore":
        return {}, {}
    codes = {h: key(h) for h in headers}
    fields, _, _ = suggest(codes, "pipeline-review" if role == "deals" else role, FIELDS[role].split())
    uncertain = {}
    for name, spec in fields.items():
        aliases = {key(name)} | GROUPS.get(name, set()) | set(EXTRA.get(name, "").split())
        if (role, name) in (("accounts", "account_name"), ("deals", "deal_name")):
            aliases.add("name")
        if name == PRIMARY[role]:
            aliases |= GROUPS["id"]
        if name == "amount_minor":
            aliases |= GROUPS["amount"]
        hits = [h for h, v in codes.items() if v in aliases or h == spec["from"]]
        if len(hits) > 1:
            uncertain[name] = hits
        spec["from"] = hits[0] if len(hits) == 1 else None
        if name in ("renewal_date", "next_step_date", "last_activity"):
            spec["format"] = "iso-calendar"
        if name in ("risk", "expansion", "do_not_contact", *lifecycle.FLAGS):
            spec["format"] = "yes-no"
        if name in ("received_ms", "notice_days", "duration_minutes"):
            spec["format"] = "integer"
    return fields, uncertain


def project(headers, rows, layout, plan):
    role, fields = plan["role"], plan["fields"]
    require(role in FIELDS and set(fields) <= set(FIELDS[role].split()), "Check table role and mapped fields.")
    selected = {k: v for k, v in fields.items() if v.get("from") is not None}
    cols = [v["from"] for v in selected.values()]
    require(len(set(cols)) == len(cols) and set(cols) <= set(headers), "Select distinct existing source columns.")
    indices = {f: headers.index(v["from"]) for f, v in selected.items()}
    for n, row in enumerate(rows, 2):
        record = {}
        for f, spec in selected.items():
            value = row[indices[f]]
            if not value.strip():
                continue
            try:
                result = transform(value, spec, layout)
                require(result == result.strip() and result.isprintable() and len(result) <= 160,
                        "Use short, printable fields without surrounding spaces.")
                record[f] = result
            except (ValueError, KeyError, ArithmeticError, TypeError, OverflowError):
                record.setdefault("invalid", []).append(f)
        if "amount_minor" in record and "currency" in record and not units(
                record["currency"], fields["amount_minor"]["format"]):
            record.pop("amount_minor")
            record.setdefault("invalid", []).append("amount_minor")
        yield n, record


def skill_matches(headers, definitions):
    codes = {h: key(h) for h in headers}
    matches = []
    for name, columns, extra in definitions:
        _, missing, ambiguous = suggest(codes, name, columns)
        count = len(columns) - len(missing) - len(ambiguous)
        if count >= 2 and count * 2 >= len(columns):
            matches.append((count == len(columns), count, name, missing + list(ambiguous), extra))
    return [dict(target=n, mapped=k, needs_mapping=m, companion_inputs=e)
            for _, k, n, m, e in sorted(matches, reverse=True)[:6]]


def packet_matches(name, headers, obj):
    """Match original files without renaming a source cut into a staged cut."""
    parts = Path(name).parts
    for tool, inputs in INPUTS.items():
        if len(parts) > 1 and parts[0] in INPUTS and parts[0] != tool:
            continue
        for dest, expected in inputs.items():
            if name in PACKET_PATHS and PACKET_PATHS[name] != (tool, dest):
                continue
            # A readback is intentionally shared only by the explicit correction route.
            if dest in ("readback.json", "correction.json") and parts[-1] != dest:
                continue
            if tool == "crm-diff":
                if dest == "map.json" and (not isinstance(obj, dict) or not {"source", "staged"} <= obj.keys()):
                    continue
                if dest.startswith(("exports/source/", "exports/staged/")) and parts[-2:] != Path(dest).parts[-2:]:
                    continue
            if dest.endswith(".json"):
                if not isinstance(obj, dict):
                    continue
                if isinstance(expected, dict):
                    if obj.get("schema") != expected["schema"]:
                        continue
                elif sorted(obj) != expected:
                    continue
            elif headers != expected or not name.lower().endswith(".csv"):
                continue
            if dest.startswith("exports/") and dest.endswith("manifest.json") and not name.endswith(dest[8:]):
                continue
            if tool == "weekly-close" and dest.endswith(".csv") and Path(name).name != dest:
                continue
            yield tool, dest


def inputs(folder):
    require(folder.is_dir(), "Select a local folder containing exports.")
    paths = []
    total = 0
    for path in folder.rglob("*"):
        if any(p.startswith(".") for p in path.relative_to(folder).parts):
            continue
        require(path.resolve() == path and not path.is_symlink(), "Remove links from the export folder.")
        if path.is_file() and path.suffix.lower() in SUFFIXES:
            paths.append(path)
            total += path.stat().st_size
            require(len(paths) <= 100 and total <= 96 * 1024 * 1024, "Split the folder into smaller review scopes.")
    require(paths, "Add a supported spreadsheet, delimited file or JSON export.")
    return {p.relative_to(folder).as_posix(): p for p in sorted(paths)}


def scan(args, paths, rules, profiles):
    rules = rules or {}
    prior = decode(read(args.plan)) if args.plan else None
    bindings = {tool: p["hash"] for tool, p in profiles.items()}
    if prior is not None:
        require(prior.get("packet_maps", {}) == bindings,
                "Repeat the same --packet-map options or inspect a new workspace.")
        require(prior.get("policy") == rules.get("identity"), "Policy changed. Inspect a fresh workspace first.")
        require(prior["schema"] == "workspace-map/1" and prior["files"].keys() == paths.keys(),
                "The file set changed. Inspect a new workspace before reusing the plan.")
    tables = {role: [] for role in FIELDS}
    available, plans, inventory, issues = {}, {}, {}, []
    definitions = [spec for spec in contracts() if spec[0].startswith("gtm-")]
    cache, bridges = {}, []
    for name, path in paths.items():
        data = read(path)
        file = inventory[name] = dict(sha256=digest(data))
        old = prior["files"][name] if prior else None
        if old and old["role"] == "ignore":
            file["role"] = "ignore"
            plans[name] = old
            continue
        obj = None
        if path.suffix.lower() == ".json":
            try:
                obj = decode(data)
            except ValueError:
                pass
        options = old["options"] if old else {"deal_report": name not in PACKET_PATHS}
        native = list(packet_matches(name, None, obj))
        if native:
            headers, rows, layout = [], [], {"format": "control"}
        else:
            try:
                headers, rows, layout = parse(data, **options)
            except (ValueError, KeyError, TypeError, OSError, ArithmeticError, IndexError, BadZipFile, ParseError,
                    StopIteration, AttributeError) as error:
                if prior:
                    raise Stop("A mapped input is unreadable. Check reader settings.") from None
                issues.append(dict(file=name, issue="UNREADABLE", hint=str(error) if type(error) is Stop
                                   else "Check file type, worksheet, encoding and header row."))
                plans[name] = dict(options={}, layout=None, headers=[], role=None, fields={})
                continue
            native = list(packet_matches(name, headers, obj))
            tool, dest = PACKET_PATHS.get(name, (None, None))
            if tool in profiles and dest in profiles[tool]["tables"]:
                packet_profiles.match(profiles[tool], dest, headers, layout)
                native = [(tool, dest)]
        if name in PACKET_PATHS and PACKET_PATHS[name] not in native:
            issues.append(dict(file=name, issue="PACKET_MISMATCH"))
            plans[name] = dict(options=options, layout=layout, headers=headers, role=None, fields={})
            file["role"] = None
            continue
        if name == "links.csv":
            require(headers == ["tool", "reference", "entity", "id"], "Use links.csv columns tool,reference,entity,id.")
            bridges = rows
        for tool, dst in native:
            available.setdefault((tool, dst), []).append(name)
        file["rows"] = len(rows)
        if layout.get("excluded_footer"):
            file["excluded_footer"] = layout["excluded_footer"]
        if headers:
            if tuple(headers) not in cache:
                cache[tuple(headers)] = skill_matches(headers, definitions)
            file["suggestions"] = cache[tuple(headers)]
        if old and old["layout"] is not None:
            require(old["layout"] == layout and set(old["headers"]) == set(headers),
                    "Header or layout drift. Inspect a new workspace.")
            plan = old
        else:
            role = None if not headers or native or name == "links.csv" else role_of(path, set(map(key, headers)))
            if not native and Path(name).stem.lower() in ("previous", "history"):
                role = "ignore"
            fields, alternatives = draft(headers, role)
            plan = dict(options=options, layout=layout, headers=headers, role=role, fields=fields, alternatives=alternatives)
        plans[name] = plan
        role = file["role"] = plan["role"]
        if role == "ignore":
            continue
        if role:
            require(role in FIELDS, "Check the table role in the plan.")
            if not plan["fields"]:
                plan["fields"], plan["alternatives"] = draft(headers, role)
            unresolved = set()
            for field in plan.get("alternatives", {}):
                if not plan["fields"].get(field, {}).get("from"):
                    issues.append(dict(file=name, field=field, issue="AMBIGUOUS_COLUMN"))
                    unresolved.add(field)
            if unresolved & {"account_id", "contact_id", "deal_id", "owner", "do_not_contact", "pipeline", *lifecycle.FLAGS}:
                continue
            if not plan["fields"].get(PRIMARY[role], {}).get("from"):
                issues.append(dict(file=name, issue="MAP_PRIMARY_ID"))
                continue
            mapping = plan
            if role == "deals" and "stage_aliases" in rules and "stage" in plan["fields"]:
                stage = plan["fields"]["stage"]
                require("lookup" not in stage, "Choose a single source of stage definitions.")
                fields = dict(plan["fields"], stage=dict(stage, lookup=rules["stage_aliases"]))
                mapping = dict(plan, fields=fields)
            if role == "deals" and "lifecycle" not in plan:
                plan["lifecycle"] = lifecycle.profile(headers, rows, mapping["fields"].get("stage", {}).get("from"))
            if role == "deals" and not old:
                hints = format_hints(headers, rows, mapping["fields"], layout)
                if hints:
                    file["column_review"] = hints
                    # Save a proposed interpretation, but make the first preview reflect raw defaults.
                    mapping = dict(mapping)
                    plan["fields"] = proposed(plan["fields"], hints)
            for n, record in project(headers, rows, layout, mapping):
                if role == "deals":
                    status, reason = lifecycle.classify(record, plan["lifecycle"])
                    record.update(lifecycle=status, lifecycle_evidence=reason)
                tables[role].append(dict(record, source=dict(file=name, row=n)))
        elif not native and name != "links.csv":
            issues.append(dict(file=name, issue="UNASSIGNED_TABLE"))
    return tables, available, dict(schema="workspace-map/1", files=plans, packet_maps=bindings), inventory, issues, bridges


def projection(tool, tables):
    role, target = {"weekly-close": ("deals", "weekly-close"), "lead-routing": ("leads", "lead-routing")}[tool]
    fields = NATIVE[target].split()
    rows = tables[role]
    if not rows or any(not all(row.get(k) for k in fields) or row.get("invalid") or row.get("policy_excluded") for row in rows):
        return None
    if len({r[fields[0]] for r in rows}) != len(rows):
        return None
    return csv_bytes(fields, [[row[f] for f in fields] for row in rows])


def packets(args, folder, sources, available, inventory, tables, *, blocked=False):
    report = {}
    for tool, contract in INPUTS.items():
        selected, missing, ambiguous, generated = {}, [], [], {}
        for dest in contract:
            choices = available.get((tool, dest), [])
            exact = [n for n in choices if n == tool + "/" + dest]
            if tool + "/" + dest in sources and not exact:
                # Never repair a malformed or ignored named file with an unrelated export.
                missing.append(dest)
                continue
            choices = exact or choices
            if len(choices) > 1:
                ambiguous.append(dest)
            elif choices:
                selected[dest] = choices[0]
            elif (tool, dest) in (("weekly-close", "current.csv"), ("lead-routing", "arrivals.csv")):
                data = projection(tool, tables)
                if data is None:
                    missing.append(dest)
                else:
                    generated[dest] = data
            else:
                missing.append(dest)
        materialize = not blocked and args.prepare and (tool == args.prepare or args.prepare == "all")
        result = report[tool] = dict(sources=selected, projected=list(generated), missing=missing,
                                     ambiguous=ambiguous, complete=not (missing or ambiguous), prepared=[])
        if materialize:
            for dest in [*selected, *generated]:
                data = generated.get(dest)
                if data is None:
                    source = selected[dest]
                    data = read(sources[source])
                    require(digest(data) == inventory[source]["sha256"], "An input changed. Repeat on a frozen export.")
                target = folder / "inputs" / tool / dest
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                write(target, data)
                result["prepared"].append(dest)
                result.setdefault("prepared_sha256", {})[dest] = digest(data)
    return report


def workspace(args):
    dest = private(args.out or args.folder.with_name(args.folder.name + "-workspace"))
    require(not dest.exists() and dest.parent.is_dir() and not dest.is_relative_to(args.folder),
            "Choose a new folder outside the exports with an existing private parent.")
    require(not args.prepare or args.plan, "Inspect first. Provide a reviewed --plan before preparing tool inputs.")
    at = instant(args.at) if args.at else datetime.now().astimezone().replace(microsecond=0)
    paths = inputs(args.folder)
    import operating
    rules = operating.policy(getattr(args, "policy", None))
    profiles = packet_profiles.approved(getattr(args, "packet_map", None), paths, INPUTS)
    tables, available, plan, inventory, issues, bridges = scan(args, paths, rules, profiles)
    if rules:
        plan["policy"] = rules["identity"]
        operating.apply(tables, issues, at, rules)
    graph = build(tables, issues, at)
    if rules:
        operating.approvals(graph, rules)
    intake, evidence = export_receipt.check(args, at, inventory, plan, tables, graph)
    blocked = intake["state"] == "UNVERIFIED"
    if blocked:
        issues.extend(dict(issue=reason, table="deals") for reason in intake["reasons"])
    with TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp) / "workspace"
        folder.mkdir(mode=0o700)
        tools = packets(args, folder, paths, available, inventory, tables, blocked=blocked)
        for tool, profile in profiles.items():
            tools[tool]["mapping_sha256"] = profile["hash"]
            write(folder / (tool + ".columns.json"), profile["raw"])
        attach(graph, bridges, tools, paths, inventory, issues, profiles)
        write(folder / "plan.json", plan)
        write(folder / "context.json", graph)
        write(folder / "issues.json", issues)
        report = dict(files=inventory, tools=tools, intake=intake, authority="none")
        if evidence:
            report["receipt"] = dict(job=args.job, scope=args.scope, sha256=digest(evidence["receipt.json"]))
        write(folder / "report.json", report)
        for name, data in evidence.items():
            write(folder / name, data)
        sums = {name: digest(read(folder / name))
                for name in ("context.json", "issues.json", "report.json", "plan.json", *evidence)}
        write(folder / "manifest.json", dict(schema="workspace/1", files=sums))
        folder.rename(dest)
    return dict(state="UNVERIFIED" if blocked else "HOLD" if issues else "REVIEW",
                intake=intake, cut=at.isoformat(), files=len(paths), issues=len(issues),
                records={k: len(v) for k, v in graph["records"].items()},
                tools={tool: dict(found=len(info["sources"]) + len(info["projected"]), missing=info["missing"],
                                  ambiguous=info["ambiguous"], prepared=len(info["prepared"]))
                       for tool, info in tools.items() if info["sources"] or info["projected"] or info["ambiguous"]},
                next="Resolve export evidence in report.json before using this cut. No tool inputs were prepared."
                if blocked else "Check issues.json and report.json. Use morning with this workspace and a seller ID.")


def load(folder):
    meta = decode(read(folder / "manifest.json"))
    require(meta["schema"] == "workspace/1", "Unknown workspace version.")
    optional = {"receipt.json", "intake-exceptions.json"} & meta["files"].keys()
    for name in ("context.json", "issues.json", "report.json", "plan.json", *optional):
        require(digest(read(folder / name)) == meta["files"][name], "Workspace changed. Build a fresh cut.")
    return decode(read(folder / "context.json"))


def register(commands):
    make = commands.add_parser("workspace", allow_abbrev=False,
                               help="Match an export folder to reviews and connect records locally")
    make.add_argument("folder", type=local_path)
    make.add_argument("--out", type=local_path, help="New private folder. Defaults to a sibling ending in -workspace.")
    make.add_argument("--at", help="Cutoff instant with offset, default now in local time.")
    make.add_argument("--receipt", type=local_path, help="Independent export-receipt/1 outside the export folder.")
    make.add_argument("--job", help="Expected export job ID. Required with --receipt.")
    make.add_argument("--scope", help="Expected population scope. Required with --receipt.")
    make.add_argument("--receipt-sha256", help="Pin the exact receipt bytes using an independent SHA-256 digest.")
    make.add_argument("--policy", type=local_path, help="Reviewed operating-policy/1 file.")
    make.add_argument("--plan", type=local_path, help="Reviewed plan from a previous cut.")
    make.add_argument("--packet-map", type=local_path, action="append",
                      help="Approved agent.py map for a named packet. Repeat once per tool on each cut.")
    make.add_argument("--prepare", choices=[*INPUTS, "all"], help="Stage available inputs after reviewing the plan.")
    morning = commands.add_parser("morning", help="Rank one seller's work at the workspace cutoff")
    morning.add_argument("--owner", required=True)
    morning.add_argument("--limit", type=int, default=8)
    morning.add_argument("--minutes", type=int, help="Compare a private day plan in this many wall-clock minutes.")
    morning.add_argument("--json", action="store_true", help="Return the machine-readable brief.")
    trace = commands.add_parser("context", help="Trace a record through its account and source rows")
    focus = trace.add_mutually_exclusive_group(required=True)
    for field in ("account", "contact", "deal", "activity", "lead"):
        focus.add_argument("--" + field)
    for cmd in (morning, trace):
        cmd.add_argument("folder", type=local_path)
        cmd.add_argument("--out", type=local_path, help="New private output file.")


def dispatch(args):
    try:
        if args.command == "report":
            from audience import report
            result = report(args)
        elif args.command == "run-all":
            from suite import run
            result = run(args)
        elif args.command in ("dashboard", "proposals", "impact", "decisions"):
            from decision_desk import run
            result = run(args)
        elif args.command == "workspace":
            result = workspace(args)
        else:
            graph = load(args.folder)
            review_hold = bool(graph["issues"])
            if args.command == "context":
                result = context(graph, args)
            else:
                result = brief(graph, args.owner, args.limit, True, minutes=args.minutes)
                review_hold = result["state"] == "HOLD"
                if not args.json:
                    result = brief(graph, args.owner, args.limit, False, minutes=args.minutes)
            if args.out:
                write(args.out, result.encode() if isinstance(result, str) else result)
                print("Saved a private review. No external action taken.")
                return 3 if review_hold else 0
        print(result if isinstance(result, str) else json.dumps(result, indent=2, allow_nan=False))
        if isinstance(result, dict):
            return {"REVIEW": 0, "INVALID": 2, "HOLD": 3, "UNVERIFIED": 4}.get(result.get("state"), 2)
        return 3 if review_hold else 0
    except FileExistsError:
        print(json.dumps(dict(state="INVALID", next="The destination exists. Choose a new private output path.")))
    except Stop as exc:
        print(json.dumps(dict(state="INVALID", next=str(exc))))
    except (TypeError, KeyError, ValueError, OSError, IndexError, ArithmeticError, RecursionError, AttributeError):
        print(json.dumps(dict(state="INVALID", next="Check the inputs, cutoff, mapping and destination.")))
    return 2
