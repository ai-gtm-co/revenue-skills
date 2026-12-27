"""Review a raw inbound export without assigning, merging or contacting anyone."""
from collections import Counter, defaultdict
from datetime import date, datetime
import re

from ops_io import digest, normalized, parse, read, require, write
from ops_map import GROUPS, key

SCHEMA = "inbound-standup/1"
FIELDS = {
    "id": GROUPS["lead_ref"] | GROUPS["id"] | {"lead", "leadrecordid"},
    "owner": {"owner", "leadowner", "ownername", "leadownername", "recordowner",
              "ownerid", "leadownerid", "assignedto", "assigneduserid", "hubspotownerid"},
    "email": GROUPS["email"] | {"email", "leademail"},
    "arrived": GROUPS["arrived"] | GROUPS["opened"] | {"arrived", "submittedat", "submissiontime",
                                                     "submitted", "received", "submitteddate", "arrivaltime"},
    "region": {"region", "state", "province", "stateprov", "stateprovince", "stateorprovince",
               "territory", "salesregion"},
    "request": {"request", "requesttype", "inquiry", "interest"},
}
# A new field could contain a second restriction. Only known context may be left out.
CONTEXT = set("company companyname account accountname name firstname lastname fullname jobtitle "
              "source leadsource channel country city phone phonenumber".split())
NEGATIVE = set("dnc donotcontact donotcall donotemail donottext donotsms optout optedout "
               "emailoptout emailoptedout hasoptedoutofemail hasoptedoutoffax unsubscribe "
               "unsubscribed unsubscribedfromallemail hsemailoptout suppressed suppression "
               "emailsuppressed blocked contactrestricted contactrestriction contactblocked "
               "isoptedout isunsubscribed issuppressed blacklist blacklisted hardbounce bounced "
               "optoutofemail optedoutofemail emailunsubscribe emailunsubscribed marketingoptout "
               "donotmail donotphone nocontact noemail donotmarket donotsolicit smsoptout "
               "phoneoptout contactoptout emaildonotcontact globaloptout restricted "
               "donotcontactc emailoptoutc donotemailc donotfax donotbulkemail".split())
POSITIVE = set("consent emailconsent marketingconsent contactconsent contactallowed allowedtocontact "
               "cancontact oktocontact permission contactpermission optin optedin subscribed emailoptin".split())
STATUS = {"contactstatus", "consentstatus", "permissionstatus", "subscriptionstatus", "marketingstatus"}
PLACEHOLDERS = set("unassigned unowned unallocated unknown none null na nil tbd pending vacant "
                   "unclaimed notassigned notset notavailable noowner notprovided empty blank "
                   "queue pool default undefined novalue noownerassigned unknownowner notspecified "
                   "unassignedqueue tba awaitingassignment".split())
YES = {"1", "true", "yes", "y"}
NO = {"0", "false", "no", "n"}
BLOCK = NEGATIVE | {"deny", "denied", "revoked", "withdrawn", "noconsent", "stop", "forbidden"}
STEPS = {
    "contact_restricted": "Keep blocked. Confirm the original restriction and its scope internally.",
    "check_contact": "Resolve blank or unfamiliar flags against the contact record.",
    "missing_contact": "Recover all contact fields from the original export.",
    "unmapped_columns": "Review extra headers for additional restrictions with the export owner.",
    "missing_id": "Recover the source ID before routing.",
    "check_id": "Check the exact ID in the source before matching.",
    "duplicate_id": "Reconcile every occurrence in the source. Do not choose a winner.",
    "id_conflict": "Resolve different source values for one ID before matching.",
    "owner_conflict": "Reconcile disputed labels against dated owner acceptance evidence.",
    "missing_owner": "Ask operations for the current accepted owner.",
    "check_email": "Check the address against the source record.",
    "email_collision": "Review identity and restrictions across repeated addresses. Keep requests separate.",
    "missing_region": "Verify the region before applying any territory rules.",
    "check_arrival": "Recover the original timestamp and UTC offset.",
    "future_arrival": "Verify the arrival and reporting cut.",
}
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?"
                   r"(?:Z|[+-](?:0[0-9]|1[0-3]):[0-5][0-9]|[+-]14:00)")


def register(cmd, local_path):
    p = cmd("inbound", "Check the original lead export for internal standup. No assignments or outreach.")
    p.add_argument("file", type=local_path, help="Raw leads with region and all contact restrictions.")
    p.add_argument("--as-of", required=True, help="Last included source calendar date, YYYY-MM-DD.")
    p.add_argument("--out", type=local_path, help="New private .json queue outside repositories.")
    p.add_argument("--owner", help="Exact listed owner for a separate private view. Requires --out.")


def columns(headers):
    codes = [key(h) for h in headers]
    fields = {}
    for field, aliases in FIELDS.items():
        hits = [i for i, code in enumerate(codes) if code in aliases]
        require(len(hits) <= 1, f"Resolve competing {field} columns in the original export.")
        if hits:
            fields[field] = hits[0]
    require("id" in fields and "email" in fields,
            "Use the original lead export with lead ID and email columns. Preserve all restriction fields.")
    contact, unknown = {}, []
    for i, code in enumerate(codes):
        if i in fields.values() or code in CONTEXT:
            continue
        if code in NEGATIVE:
            contact[i] = "restriction"
        elif code in POSITIVE:
            contact[i] = "permission"
        elif code in STATUS:
            contact[i] = "status"
        else:
            unknown.append(headers[i])
    return fields, contact, unknown


def contact_check(kind, value):
    token = normalized(value)
    if kind == "restriction":
        if token in NO:
            return None
        if token in YES:
            return "contact_restricted"
    else:
        if token in {"ok", "allowed", "opted in", "subscribed", "granted", "consented"} or (
                kind == "permission" and token in YES):
            return None
        if token in NO:
            return "contact_restricted"
    if key(token) in BLOCK:
        return "contact_restricted"
    return "check_contact"


def usable(value):
    token = normalized(value)
    code = key(token)
    return (value.isprintable() and not token.startswith(("=", "+", "-", "@"))
            and bool(code) and code not in PLACEHOLDERS)


def arrival_check(value, cut):
    if STAMP.fullmatch(value) and not value.endswith("-00:00"):
        try:
            return "future_arrival" if datetime.fromisoformat(value).date() > cut else None
        except ValueError:
            pass
    return "check_arrival"


def reconcile(headers, rows, cut):
    fields, contact, unknown = columns(headers)
    ids, emails, owners = Counter(), Counter(), defaultdict(set)
    first, conflicts = {}, set()
    records = []
    for number, row in enumerate(rows, 2):
        values = {field: row[i].strip() for field, i in fields.items()}
        ref, email = values["id"], normalized(values["email"])
        label = values.get("owner", "")
        owner = label if usable(label) and label != "0" else ""
        issues = []
        if not ref:
            issues.append("missing_id")
        elif not usable(ref) or ref != row[fields["id"]]:
            issues.append("check_id")
        if not owner:
            issues.append("missing_owner")
        if not re.fullmatch(r"[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]+", email):
            issues.append("check_email")
        if not usable(values.get("region", "")):
            issues.append("missing_region")
        time_issue = arrival_check(values.get("arrived", ""), cut)
        if time_issue:
            issues.append(time_issue)
        if not contact:
            issues.append("missing_contact")
        for i, kind in contact.items():
            issue = contact_check(kind, row[i])
            if issue and issue not in issues:
                issues.append(issue)
        if unknown:
            issues.append("unmapped_columns")
        if ref and first.setdefault(ref, row) != row:
            conflicts.add(ref)
        ids[ref] += 1
        owners[ref].add(owner)
        emails[email] += 1
        restriction = ("restricted" if "contact_restricted" in issues else
                       "unknown" if unknown or not contact or "check_contact" in issues else "not_flagged")
        records.append(dict(row=number, id=row[fields["id"]], owner=owner, issues=issues,
                            contact_restriction=restriction,
                            evidence={**{field: row[i] for field, i in fields.items()},
                                      "contact": {headers[i]: row[i] for i in contact}}))

    # Resolve identity across the whole file before selecting any owner.
    for record in records:
        ref, issues = record["id"].strip(), record["issues"]
        email = normalized(record["evidence"]["email"])
        if ref and ids[ref] > 1:
            issues.append("duplicate_id")
            if ref in conflicts:
                issues.append("id_conflict")
            if len(owners[ref]) > 1:
                issues.append("owner_conflict")
        if not ref or "check_id" in issues or ids[ref] > 1:
            record["owner"] = ""
        if email and emails[email] > 1:
            issues.append("email_collision")
        # A flag on another occurrence may apply. Never expose that occurrence in an owner view.
        if record["contact_restriction"] == "not_flagged" and (
                "duplicate_id" in issues or "email_collision" in issues):
            record["contact_restriction"] = "unknown"
        record["state"] = "HOLD" if issues else "REVIEW"
    mapping = {field: headers[i] for field, i in fields.items()}
    mapping["contact"] = {headers[i]: kind for i, kind in contact.items()}
    return records, mapping, unknown


def inbound(args):
    try:
        cut = date.fromisoformat(args.as_of)
    except ValueError:
        cut = None
    require(cut and cut.isoformat() == args.as_of, "Use a valid --as-of date in YYYY-MM-DD form.")
    require(not args.out or args.out.suffix.lower() == ".json", "Choose a new private .json destination.")
    if args.owner is not None:
        require(args.out and usable(args.owner) and args.owner == args.owner.strip(),
                "Choose an exact listed owner and a new private --out file.")
    data = read(args.file)
    headers, rows, _ = parse(data)
    require(rows, "Supply at least one lead row.")
    records, mapping, unknown = reconcile(headers, rows, cut)
    if args.owner is None:
        detail = dict(input_sha256=digest(data), fields=mapping, unmapped_columns=unknown)
        schema = SCHEMA
    else:
        records = [{k: record[k] for k in ("row", "id", "owner", "issues", "state", "contact_restriction")}
                   for record in records if record["owner"] == args.owner]
        require(records, "No rows for that exact usable owner. Check the full private queue.")
        detail = dict(owner=args.owner)
        schema = "inbound-owner/1"

    records.sort(key=lambda r: (r["state"], r["owner"], r["row"]))
    issues = Counter(issue for record in records for issue in record["issues"])
    checks = sum(bool(record["issues"]) for record in records)
    unowned = sum(not record["owner"] for record in records)
    coverage = dict(rows=len(records), clear_for_review=len(records) - checks, needs_check=checks,
                    without_owner=unowned, listed_with_checks=checks - unowned, new_assignments=0,
                    population="UNVERIFIED")
    summary = dict(schema=schema, as_of=args.as_of, authority="none", state="HOLD" if checks else "REVIEW",
                   population="UNVERIFIED", rows=len(records),
                   unavailable_fields=[k for k in ("owner", "region", "arrived", "contact") if not mapping.get(k)],
                   coverage=coverage, issues=dict(sorted(issues.items())),
                   next="Review the original restrictions and reconcile identity and ownership internally. "
                        "No assignment or contact authorized. See docs/standup.md.")
    if issues["missing_contact"] or issues["unmapped_columns"]:
        summary["next"] = ("Check the original export for missing or unrecognized contact fields. "
                           "Keep all restrictions. Do not use a staging table or initiate contact.")
    if args.out:
        write(args.out, dict(summary, **detail, records=records,
                             steps={k: v for k, v in STEPS.items() if issues[k]}))
    return summary
