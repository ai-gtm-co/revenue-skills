"""Optional local policy for one business unit, currency set and staffed shifts."""
from datetime import date, datetime, time, timedelta
import re

import staffed

from impact import figure, scale
from ops_io import decode, digest, read, require
from seller import DONE, due_time, instant, money, norm


def name(value):
    return isinstance(value, str) and value.isprintable() and 0 < len(value) <= 120 and value == value.strip()


def policy(path):
    if not path:
        return {}
    data = read(path)
    doc = decode(data)
    require(doc["schema"] == "operating-policy/1" and name(doc["revision"]) and
            set(doc) <= {"schema", "revision", "territories", "stage_aliases", "sla_minutes", "calendar",
                         "approval_major", "queues", "seller"}, "Use a named operating-policy/1 revision with supported fields.")
    for field in ("territories", "stage_aliases", "approval_major"):
        if field in doc:
            require(isinstance(doc[field], dict) and doc[field] and all(map(name, doc[field])),
                    "Supply nonempty policy maps with exact keys.")
    for users in doc.get("territories", {}).values():
        require(isinstance(users, list) and users and all(map(name, users)) and len(set(users)) == len(users),
                "Supply distinct eligible owner IDs for each territory.")
    require(all(name(v) and not v.isdigit() for v in doc.get("stage_aliases", {}).values()),
            "Translate stage codes into named stages.")
    limits = {}
    for currency, value in doc.get("approval_major", {}).items():
        digits = scale(currency)
        require(digits is not None and isinstance(value, str), "Check approval currency and decimal string.")
        limits[currency] = int(figure(value, digits).scaleb(digits))
    if "seller" in doc:
        from day_plan import policy as seller_policy
        doc["seller"] = seller_policy(doc["seller"])
    if "queues" in doc:
        require(not ("calendar" in doc or "sla_minutes" in doc), "Choose queue shifts or one fixed calendar.")
    if "calendar" in doc or "sla_minutes" in doc:
        minutes, cal = doc["sla_minutes"], doc["calendar"]
        require(type(minutes) is int and 1 <= minutes <= 10080 and
                set(cal) == {"weekdays", "opens", "closes", "holidays"}, "Check SLA minutes and calendar.")
        days = cal["weekdays"]
        require(isinstance(days, list) and days and all(type(v) is int and 1 <= v <= 7 for v in days)
                and len(days) == len(set(days)), "Use ISO weekdays 1 through 7.")
        for field in ("opens", "closes"):
            require(re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", cal[field]), "Use 24-hour HH:MM.")
        require(cal["opens"] < cal["closes"] and isinstance(cal["holidays"], list) and
                all(date.fromisoformat(day).isoformat() == day for day in cal["holidays"]),
                "Choose one daytime opening interval and ISO holiday dates.")
    return dict(doc, limits=limits, identity=dict(revision=doc["revision"], sha256=digest(data)))


def deadline(arrival, at, rules):
    cal = rules["calendar"]
    start = instant(arrival).astimezone(at.tzinfo)
    remaining = timedelta(minutes=rules["sla_minutes"])
    holidays = set(cal["holidays"])
    for offset in range(367):
        day = start.date() + timedelta(days=offset)
        if day.isoweekday() not in cal["weekdays"] or day.isoformat() in holidays:
            continue
        begin = max(start, datetime.combine(day, time.fromisoformat(cal["opens"]), at.tzinfo))
        end = datetime.combine(day, time.fromisoformat(cal["closes"]), at.tzinfo)
        if begin < end:
            if remaining <= end - begin:
                return begin + remaining
            remaining -= end - begin
    raise ValueError("No deadline within one year.")


def apply(tables, issues, at, rules):
    def exception(table, row, code, field):
        issues.append(dict(source=row["source"], table=table, issue=code, field=field))
        row["policy_excluded"] = True

    if "queues" in rules:
        clocks, gaps = staffed.calendars(rules["queues"], [x for x in tables["leads"]
                                          if norm(x.get("status", "")) not in DONE], at.astimezone(staffed.UTC))
    for row in tables["leads"]:
        if norm(row.get("status", "")) in DONE:
            continue
        if "territories" in rules:
            eligible = rules["territories"].get(row.get("territory"), [])
            if row.get("owner") not in eligible:
                exception("leads", row, "INELIGIBLE_OWNER" if eligible else "UNKNOWN_TERRITORY", "territory")
        if "queues" in rules:
            key = row.get("queue")
            if key not in clocks:
                exception("leads", row, gaps.get(key, "MISSING_QUEUE"), "queue")
                continue
            try:
                origin = staffed.instant(row.get("arrived_at", ""))
                due = clocks[key].due(origin)
                if origin > at or due is None:
                    exception("leads", row, "COVERAGE_GAP", "arrived_at")
                    continue
                if row.get("due_at"):
                    due = min(due, due_time(row["due_at"], at))
                row["due_at"] = due.astimezone(at.tzinfo).isoformat()
            except (ValueError, TypeError, OverflowError):
                exception("leads", row, "CHECK_SLA_TIMES", "arrived_at")
        if "calendar" in rules:
            try:
                due = deadline(row.get("arrived_at", ""), at, rules)
                if row.get("due_at"):
                    due = min(due, due_time(row["due_at"], at))
                row["due_at"] = due.isoformat()
            except (ValueError, OverflowError):
                exception("leads", row, "CHECK_SLA_TIMES", "arrived_at")
    for row in tables["deals"]:
        if "stage_aliases" in rules and not row.get("stage"):
            exception("deals", row, "UNMAPPED_STAGE", "stage")


def approvals(graph, rules):
    graph["policy"] = rules["identity"]
    if "seller" in rules:
        graph["seller"] = rules["seller"]
    if not rules["limits"]:
        return
    for row in graph["records"]["deals"].values():
        if row["finished"]:
            continue
        currency = row.get("currency")
        if currency not in rules["limits"] or money(row) is None:
            row["approval_review"] = "Verify the amount and currency against the approval policy."
        elif int(row["amount_minor"]) >= rules["limits"][currency]:
            row["approval_review"] = "Review terms at or above the approval threshold."
        if "approval_review" in row:
            row["approval_policy"] = rules["identity"]
