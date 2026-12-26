"""Resolve exact record links and prepare one seller's time-ordered agenda and ranked work."""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal

import lifecycle
from ops_map import units

from ops_io import require

IDS = {"accounts": "account_id", "contacts": "contact_id", "deals": "deal_id",
       "activities": "activity_id", "leads": "lead_ref"}
LINKS = {"account": "accounts", "contact": "contacts", "deal": "deals", "activity": "activities", "lead": "leads"}
DONE = {"done", "completed", "closed", "canceled", "cancelled", "converted", "disqualified", "resolved"}
OPEN = {"scheduled", "open", "new", "pending", "confirmed", "in progress", "not started", "overdue", "assigned"}
KINDS = {"meeting": "meeting", "demo": "meeting", "appointment": "meeting", "follow up": "follow-up",
         "task": "follow-up", "call": "follow-up", "email": "follow-up", "reply": "follow-up",
         "expansion": "expansion", "risk": "risk", "renewal": "renewal"}


def norm(value):
    return " ".join(value.lower().replace("_", " ").replace("-", " ").split())


def instant(value):
    moment = datetime.fromisoformat(value)
    require(moment.tzinfo is not None and "T" in value, "Use a timestamp with a UTC offset.")
    return moment


def due_time(value, at):
    if len(value) == 10:
        return datetime.combine(date.fromisoformat(value), datetime.max.time(), tzinfo=at.tzinfo)
    return instant(value).astimezone(at.tzinfo)


def build(tables, issues, at):
    """Resolve parents first. A missing or conflicted parent cannot be repaired by inference."""
    records = {k: {} for k in IDS}
    groups = defaultdict(lambda: defaultdict(list))
    for table, primary in IDS.items():
        counts = Counter(r.get(primary) for r in tables[table])
        for row in tables[table]:
            ref = row.get(primary)

            def reject(code, field=None):
                issues.append(dict(source=row["source"], table=table, issue=code, field=field))

            if not ref or counts[ref] != 1:
                reject("DUPLICATE_ID" if ref else "MISSING_ID", primary)
                continue
            if row.get("duration_minutes") and not 1 <= int(row["duration_minutes"]) <= 1440:
                reject("CHECK_DURATION", "duration_minutes")
                continue
            if row.get("policy_excluded"):
                continue
            if row.get("invalid"):
                reject("CHECK_FORMAT", row["invalid"])
                continue
            if table in ("activities", "leads"):
                status = norm(row.get("status", ""))
                if status not in OPEN | DONE:
                    reject("CHECK_STATUS", "status")
                    continue
                row["finished"] = status in DONE
                if table == "activities" and not row["finished"]:
                    kind = KINDS.get(norm(row.get("kind", "")))
                    if not kind:
                        reject("CHECK_ACTIVITY_TYPE", "kind")
                        continue
                    row["kind"] = kind
                if not row["finished"] and not row.get("due_at"):
                    reject("MISSING_DUE", "due_at")
                    continue
                if row.get("due_at"):
                    try:
                        due_time(row["due_at"], at)
                    except (ValueError, OverflowError):
                        reject("CHECK_DATE_OR_OFFSET", "due_at")
                        continue
            if table == "deals":
                if "lifecycle" not in row:
                    row["lifecycle"], row["lifecycle_evidence"] = lifecycle.classify(row)
                if row["lifecycle"] == "unresolved":
                    reject(row["lifecycle_evidence"].upper(), "stage")
                    row["policy_excluded"] = True
                    continue
                row["finished"] = row["lifecycle"] != "open"
            if table == "activities" and row.get("deal_id") and not tables["deals"]:
                reject("DEAL_EXPORT_MISSING", "deal_id")
                row["unlinked_deal"] = row.pop("deal_id")
            if table == "activities" and row.get("deal_id"):
                deal = records["deals"].get(row["deal_id"])
                if not deal:
                    reject("UNRESOLVED_DEAL", "deal_id")
                    continue
                if not row.get("owner") and deal.get("owner"):
                    row.update(owner=deal["owner"], owner_source="linked deal")
                if not row.get("contact_id") and deal.get("contact_id"):
                    row["contact_id"] = deal["contact_id"]
            else:
                deal = {}
            person = {}
            if table in ("activities", "leads", "deals") and row.get("contact_id"):
                person = records["contacts"].get(row["contact_id"], {})
                if not person:
                    if tables["contacts"]:
                        reject("UNRESOLVED_CONTACT", "contact_id")
                        continue
                    reject("CONTACT_EXPORT_MISSING", "contact_id")
                    row["unlinked_contact"] = row.pop("contact_id")
                row["contact_restriction"] = person.get("do_not_contact", "unknown")
            if row.get("do_not_contact") == "true":
                row["contact_restriction"] = "true"
            parents = {item["account_id"] for item in (row, deal, person) if item.get("account_id")}
            if len(parents) > 1:
                reject("CONFLICTING_ACCOUNT", "account_id")
                continue
            if parents:
                account = parents.pop()
                if table != "accounts" and tables["accounts"] and account not in records["accounts"]:
                    reject("UNRESOLVED_ACCOUNT", "account_id")
                    continue
                row["account_id"] = account
                groups[account][table].append(ref)
            elif table == "contacts":
                reject("MISSING_ACCOUNT", "account_id")
                continue
            if table != "contacts" and not row.get("owner") and not row.get("finished"):
                reject("UNASSIGNED", "owner")
            records[table][ref] = row
    # A positive restriction wins across exact contact links. Never use a shared
    # account, address or display name to infer that two people are identical.
    restricted = defaultdict(list)
    for table, rows in tables.items():
        for row in rows:
            person_id = row.get("contact_id") or row.get("unlinked_contact")
            if person_id and row.get("do_not_contact") == "true":
                restricted[person_id].append(dict(table=table, record=row.get(IDS[table], ""), source=row["source"]))
    for key, sources in restricted.items():
        contact = records["contacts"].get(key)
        if contact and contact.get("do_not_contact") != "true":
            contact["restriction_sources"] = sorted(sources, key=lambda x: (x["table"], x["record"]))
    for table in records.values():
        for row in table.values():
            if (row.get("contact_id") or row.get("unlinked_contact")) in restricted:
                row["contact_restriction"] = "true"
    for row in records["activities"].values():
        deal = records["deals"].get(row.get("deal_id"), {})
        if deal.get("contact_restriction") == "true":
            row["contact_restriction"] = "true"
    return dict(schema="revenue-context/1", at=at.isoformat(), records=records, accounts=groups,
                issues=len(issues), authority="none", population="UNVERIFIED")


def context(graph, args):
    entity, ref = next((k, getattr(args, k)) for k in LINKS if getattr(args, k))
    table = LINKS[entity]
    records = graph["records"]
    row = records[table].get(ref)
    group = ref if entity == "account" else row.get("account_id") if row else None
    require(row or entity == "account" and group in graph["accounts"],
            "No unique matching record. Check issues.json and source IDs.")
    links = graph["accounts"].get(group, {table: [ref]})
    return dict(state="HOLD" if graph["issues"] else "REVIEW", authority="none", at=graph["at"],
                focus={entity: ref}, account_id=group, account_export_present=group in records["accounts"],
                records={name: [records[name][key] for key in refs] for name, refs in links.items()},
                issues=graph["issues"], population="UNVERIFIED")


def money(deal):
    currency = deal.get("currency")
    amount = deal.get("amount_minor", "")
    if not currency or not amount.isascii() or not amount.isdigit() or len(amount) > 18:
        return None
    for scale in (2, 0, 3):
        if units(currency, "major-" + str(scale)):
            value = Decimal(amount).scaleb(-scale)
            return f"{currency} {value:,.{scale}f}"
    return None


def notice_date(row):
    """Subtract contractual calendar days. Absent terms never imply same-day notice."""
    if not row.get("renewal_date") or row.get("notice_days") is None:
        return None
    try:
        return date.fromisoformat(row["renewal_date"]) - timedelta(days=int(row["notice_days"]))
    except (OverflowError, ValueError):
        return None


def brief(graph, owner, limit, machine, *, full=False, minutes=None):
    from day_plan import detail, plan
    require(1 <= limit <= 100 and owner.strip() == owner and owner, "Choose a seller ID and a limit from 1 to 100.")
    at = instant(graph["at"])
    today = at.date()
    calendar, tasks = [], []
    data = graph["records"]
    require(any(row.get("owner") == owner for table in data.values() for row in table.values()),
            "No matching owner. Check assignments and issues.json.")
    planned = set()
    open_deals = defaultdict(list)
    for deal in data["deals"].values():
        if deal.get("owner") == owner and not deal["finished"] and deal.get("account_id"):
            open_deals[deal["account_id"]].append(deal["deal_id"])

    def add(table, row, priority, kind, when, reason, action, meeting=False):
        ref = row[IDS[table]]
        restriction = row.get("contact_restriction", "unknown")
        if restriction == "true":
            action = "Review the recorded contact restriction internally. Do not initiate outreach."
        item = dict(priority=priority, type=kind, record=ref, table=table, account=row.get("account_id"),
                    deal=row.get("deal_id"), due=when, reason=reason, action=action,
                    source=row["source"], owner_source=row.get("owner_source", "record"),
                    contact_restriction=restriction)
        related = data["deals"].get(row.get("deal_id"), {})
        detail(graph, item, owner)
        if row.get("due_at"):
            item["exact_due"] = row["due_at"]
        notes = [item[k] for k in ("account_name", "deal_name", "owner_name", "record_url") if item.get(k)]
        if related and related.get("owner") == owner:
            facts = [related["deal_id"], related.get("stage"), money(related)]
            if related.get("close_date"):
                facts.append("close " + related["close_date"])
            notes.append(" · ".join(f for f in facts if f))
            item["deal_source"] = related["source"]
        elif row.get("account_id") in open_deals:
            ids = sorted(open_deals[row["account_id"]])
            notes.append("Open deals " + ", ".join(ids[:3]) + (" and more" if len(ids) > 3 else ""))
        linked = list(row.get("workflow_links", []))
        if table != "deals" and related.get("owner") == owner:
            linked += related.get("workflow_links", [])
        if linked:
            item["workflow_links"] = linked
            notes.extend(link["tool"] + " " + link["reference"] for link in linked)
        item["context"] = notes
        if meeting:
            calendar.append(item)
        else:
            tasks.append(item)

    for table in ("activities", "leads"):
        for row in data[table].values():
            if row.get("owner") != owner or row["finished"]:
                continue
            due = due_time(row["due_at"], at)
            when = due.isoformat(timespec="minutes") if len(row["due_at"]) > 10 else due.date().isoformat()
            kind = row.get("kind", "lead")
            if due.date() > today:
                continue
            if row.get("deal_id"):
                planned.add(row["deal_id"])
            default = graph.get("seller", {}).get("minutes", {}).get("meeting", 30)
            length = int(row.get("duration_minutes") or default)
            if kind == "meeting" and (due >= at or (minutes is not None and due + timedelta(minutes=length) > at)):
                add(table, row, 0, "meeting", when, "On today's calendar",
                    "Review the account timeline and confirm the decision needed in the meeting.", True)
                continue
            overdue = due < at
            priority = 1 if overdue else 2 if kind in ("lead", "risk") else 3
            action = {"meeting": "Check whether the meeting happened and record the next commitment.",
                      "lead": "Confirm routing, ownership and response history before any follow-up.",
                      "follow-up": "Check the last reply and the outstanding commitment.",
                      "expansion": "Validate the expansion signal and identify the decision maker.",
                      "risk": "Review the blocker and identify the person responsible for resolving it.",
                      "renewal": "Check the notice window and renewal owner."}[kind]
            add(table, row, priority, kind, when, "Past due" if overdue else "Due today", action)

    for ref, row in data["deals"].items():
        if row.get("owner") != owner or row["finished"]:
            continue
        close = row.get("close_date")
        step = row.get("next_step_date")
        last = row.get("last_activity")
        if step and date.fromisoformat(step) <= today and ref not in planned:
            late = date.fromisoformat(step) < today
            add("deals", row, 1 if late else 3, "follow-up", step, "Overdue next step" if late else "Next step today",
                "Check the last conversation and confirm the agreed next step.")
        elif close and date.fromisoformat(close) < today:
            add("deals", row, 2, "risk", close, "Open deal past its close date",
                "Check the buyer's decision timeline before moving the forecast.")
        elif close and date.fromisoformat(close) <= today + timedelta(days=7) and (
                not step or step > close) and ref not in planned:
            add("deals", row, 3, "risk", close, "Closing within seven days without a timely next step",
                "Identify the missing buyer commitment and verify the close date.")
        elif last and date.fromisoformat(last) <= today - timedelta(days=14) and ref not in planned:
            add("deals", row, 4, "risk", last, "No recorded activity for at least 14 days",
                "Check for a newer conversation before treating the deal as stalled.")

    for row in data["accounts"].values():
        if row.get("owner") != owner:
            continue
        renewal = row.get("renewal_date")
        notice = notice_date(row)
        if notice and notice <= today + timedelta(days=30):
            add("accounts", row, 1 if notice < today else 2, "renewal", notice.isoformat(),
                ("Notice date passed" if notice < today else "Notice due within 30 days") +
                (" · account at risk" if row.get("risk") == "true" else ""),
                "Verify the signed terms, amendments and notice history with the renewal owner.")
        elif row.get("risk") == "true":
            add("accounts", row, 2, "risk", notice.isoformat() if notice else renewal, "Risk flag in the account export",
                "Check the risk evidence and name a recovery owner.")
        elif renewal and date.fromisoformat(renewal) <= today + timedelta(days=30):
            add("accounts", row, 3, "renewal", renewal, "Renewal due within 30 days or past due",
                "Confirm renewal status, notice dates and the decision owner.")
        if row.get("expansion") == "true" and row.get("risk") != "true":
            add("accounts", row, 5, "expansion", None, "Expansion signal in the account export",
                "Compare the signal with existing opportunities before opening another deal.")

    calendar.sort(key=lambda r: (due_time(r["exact_due"], at), r["record"]))
    tasks.sort(key=lambda r: (r["priority"], r["due"] or "9999", r["table"], r["record"]))
    if full:
        limit = len(tasks)
    result = dict(state="HOLD" if graph["issues"] else "REVIEW", at=graph["at"], owner=owner,
                  meetings=calendar, priorities=tasks[:limit], remaining=max(0, len(tasks) - limit),
                  issues=graph["issues"], authority="none", population="UNVERIFIED")
    if minutes is not None:
        tasks, comparison = plan(tasks, calendar, at, minutes, limit)
        if comparison["needs_review"]:
            result["state"] = "HOLD"
        result.update(priorities=tasks, capacity=comparison, remaining=0)
    if machine:
        return result
    lines = [f"Morning brief for {owner}  |  {graph['at']}", "Private review. Confirm identity and permission before contact."]
    if graph["issues"]:
        lines.append(f"Coverage warning. Review {graph['issues']} issues in issues.json before relying on this list.")
    if minutes is not None:
        c = result["capacity"]
        lines.append(f"{c['used_minutes']} of {c['available_minutes']} free minutes planned. "
                     f"Window ends at {c['end']}. Review meeting durations and permission.")
        lines.append("Previous order    " + (", ".join(c["baseline"]) or "none"))
        lines.append("Displaced    " + (", ".join(c["displaced"]) or "none"))
        if c["meeting_conflicts"]:
            lines.append("Check meeting times    " + ", ".join(c["meeting_conflicts"]))
        for held in c["blocked"]:
            lines.append(f"Blocked    {held['key']}    {held['action']}")
        for skip in c["skipped"]:
            lines.append(f"Deferred    {skip['key']}    {skip['reason']}    {skip['minutes']} minutes")
    for title, rows in (("Today's remaining meetings", calendar), ("Ranked work", tasks[:limit])):
        lines.extend(["", title])
        if not rows:
            lines.append("No matching items in the linked records.")
        for n, item in enumerate(rows, 1):
            where = item["source"]
            labels = [item.get("start"), item["type"], item["record"], item["account"] if item["table"] != "accounts" else None, item["due"]]
            lines.append(f"{n}. " + "  |  ".join(v for v in labels if v))
            if item["context"]:
                lines.append("   " + "  |  ".join(item["context"]))
            if minutes is not None:
                lines.append(f"   {item['duration_minutes']} minutes ({item['duration_basis']})")
            lines.append(f"   {item.get('why', item['reason']).rstrip('.')}. {item['action']}")
            lines.append(f"   {where['file']} · row {where['row']}")
    if result["remaining"]:
        lines.append(f"\n{result['remaining']} more items. Increase --limit to review them.")
    return "\n".join(lines) + "\n"
