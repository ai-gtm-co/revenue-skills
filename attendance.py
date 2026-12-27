"""Reconcile supplied monthly USD spend with unique confirmed attendees offline."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import json
from pathlib import Path
import re
import sys

SCHEMA = "campaign-attendance/1"
DEMO = Path(__file__).resolve().parent / "examples/attendance.json"
LIMIT = 4 * 1024 * 1024
FIELDS = {
    "periods": "id spend_minor",
    "events": "id start end",
    "registrations": "id event person identity_ref cancelled_at",
    "checkins": "id registration at",
}


class Invalid(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Invalid(message)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Remove repeated JSON keys.")
    return obj


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", value)


def instant(value, where):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            pass
    raise Invalid(f"{where} needs a UTC timestamp in YYYY-MM-DDTHH:MM:SSZ form.")


def rows(data, table):
    source = data[table]
    require(isinstance(source, list) and len(source) <= 5000, f"Supply up to 5000 rows in {table}.")
    seen = {}
    for number, row in enumerate(source, 1):
        where = f"{table} row {number}"
        require(isinstance(row, dict) and row.keys() == set(FIELDS[table].split()),
                f"{where} must match the documented fields ({FIELDS[table]}).")
        key = row["id"]
        require(identifier(key), f"Check the ID in {where}.")
        if key in seen:
            raise Invalid(f"{where} repeats the ID from row {seen[key]}. Repair the source export.")
        seen[key] = number
        yield row, where


def load(path):
    require(path.is_file(), "Choose a regular local JSON file.")
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    require(len(raw) <= LIMIT, "Use a file of at most 4 MiB.")
    data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object)
    require(isinstance(data, dict) and data.keys() == {"schema", "currency", *FIELDS}
            and data["schema"] == SCHEMA and data["currency"] == "USD",
            "Use the campaign-attendance/1 fields and one USD ledger.")
    spend = {}
    for row, where in rows(data, "periods"):
        month, cents = row["id"], row["spend_minor"]
        require(re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month) and month[:4] != "0000",
                f"Use YYYY-MM in {where}.")
        require(type(cents) is int and 0 <= cents <= 10**12, f"Check integer USD cents in {where}.")
        spend[month] = cents
    months = sorted(int(m[:4]) * 12 + int(m[5:]) for m in spend)
    require(months and months[-1] - months[0] + 1 == len(months),
            "Include every month in the range, even with zero events or spend.")

    events = {}
    for row, where in rows(data, "events"):
        start, end = (instant(row[k], f"{where} {k}") for k in ("start", "end"))
        month = row["start"][:7]
        require(start < end and month in spend, f"Check the event interval and spend month for {where}.")
        events[row["id"]] = month, start, end

    registrations, identities = {}, {}
    for row, where in rows(data, "registrations"):
        event, person, ref = row["event"], row["person"], row["identity_ref"]
        require(identifier(event) and event in events, f"Check the event for {where}.")
        if person is not None or ref is not None:
            require(identifier(person) and identifier(ref), f"Supply both identity fields or two nulls in {where}.")
            require(identities.setdefault(ref, person) == person, f"Conflicting identity reference in {where}.")
        cancelled = row["cancelled_at"]
        if cancelled is not None:
            cancelled = instant(cancelled, f"{where} cancelled_at")
        registrations[row["id"]] = row, cancelled

    checkins = {}
    for row, where in rows(data, "checkins"):
        key = row["registration"]
        require(identifier(key) and key in registrations, f"Check the registration for {where}.")
        require(key not in checkins, f"Supply only the first confirmed check-in per registration in {where}.")
        registration, _ = registrations[key]
        _, start, end = events[registration["event"]]
        require(start <= instant(row["at"], f"{where} at") < end, f"Check the event window for {where}.")
        checkins[key] = row
    return spend, events, registrations, checkins


def per_person(cents, count):
    if not count:
        return None
    whole, remainder = divmod(cents, count)
    return whole + int(2 * remainder >= count)


def summarize(cents, event_count, records):
    counts = Counter(r["decision"] for r in records)
    eligible = [r for r in records if r["decision"] in ("ATTENDED", "NO_CHECKIN", "IDENTITY_PENDING")]
    registrants = {r["person"] for r in eligible if r["person"] is not None}
    attendees = {r["person"] for r in records if r["decision"] == "ATTENDED"}
    held = counts["IDENTITY_PENDING"] + counts["CANCELLATION_CONFLICT"]
    if held:
        action = "Hold costs. Resolve pending identities or conflicting scans with the event steward."
    elif not event_count:
        action = "Keep spend. Check the event calendar and ledger before reporting an empty period."
    elif not attendees:
        action = "Verify check-in coverage with the event owner. No attendee cost is available."
    else:
        action = "Reconcile the roster, scans and spend with their owners before using the cost."
    return dict(state="HOLD" if held else "REVIEW", spend_minor=cents, events=event_count,
                registrations=len(records), cancelled=counts["CANCELLED"] + counts["CANCELLATION_CONFLICT"],
                valid_registrations=len(eligible), late_cancellations=sum(r["late_cancellation"] for r in records),
                identity_pending=counts["IDENTITY_PENDING"], cancellation_conflicts=counts["CANCELLATION_CONFLICT"],
                checkins=sum(r["checkin"] is not None for r in records), attended_registrations=counts["ATTENDED"],
                unique_registrants=len(registrants), unique_attendees=len(attendees),
                cost_per_registrant_minor=None if held else per_person(cents, len(registrants)),
                cost_per_attendee_minor=None if held else per_person(cents, len(attendees)), next=action)


def reconcile(path, private):
    spend, events, registrations, checkins = load(path)
    trace = []
    by_month = defaultdict(list)
    for key, (row, cancelled) in sorted(registrations.items()):
        month, start, _ = events[row["event"]]
        scan = checkins.get(key)
        if cancelled is not None and cancelled <= start:
            decision = "CANCELLATION_CONFLICT" if scan else "CANCELLED"
        elif row["person"] is None:
            decision = "IDENTITY_PENDING"
        else:
            decision = "ATTENDED" if scan else "NO_CHECKIN"
        record = dict(row, month=month, decision=decision, checkin=scan,
                      late_cancellation=cancelled is not None and cancelled > start)
        trace.append(record)
        by_month[month].append(record)
    event_counts = Counter(month for month, _, _ in events.values())
    periods = [dict(month=m, **summarize(spend[m], event_counts[m], by_month[m])) for m in sorted(spend)]
    total = summarize(sum(spend.values()), len(events), trace)
    result = dict(state=total["state"], currency="USD", timezone="UTC", periods=periods, total=total,
                  limit="Supplied records only. Coverage and evidence are unauthenticated. No opportunity credit or lift.")
    if private:
        result["trace"] = trace
    return result


def dollars(cents):
    return f"USD {cents // 100}.{cents % 100:02}"


def brief(report):
    if "error" in report:
        return "INVALID  " + report["error"]
    lines = ["Fictional example" if report["mode"] == "synthetic" else "Local input"]
    for row in [*report["periods"], report["total"]]:
        cost = row["cost_per_attendee_minor"]
        display = "withheld" if row["state"] == "HOLD" else "undefined" if cost is None else dollars(cost)
        lines.append(f'{row.get("month", "Total")}  {row["state"]}  Spend {dollars(row["spend_minor"])}  '
                     f'Events {row["events"]}  Valid registrations {row["valid_registrations"]}/{row["registrations"]}  '
                     f'Unique attendees {row["unique_attendees"]}  Cost per attendee {display}')
        lines.append(row["next"])
    if report.get("trace"):
        lines.append("Registration  Decision  Person  Identity evidence  Check-in")
    for row in report.get("trace", []):
        lines.append(f'{row["id"]}  {row["decision"]}  {row["person"]}  {row["identity_ref"]}  '
                     f'{row["checkin"]["id"] if row["checkin"] else "-"}')
    return "\n".join([*lines, report["limit"]])


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path, help="Local campaign-attendance/1 JSON file")
    cli.add_argument("--private", action="store_true", help="Include registration decisions and evidence IDs")
    cli.add_argument("--json", action="store_true", help="Include all counts and costs")
    args = cli.parse_args()
    try:
        result = reconcile(DEMO if args.demo else args.input, args.private)
    except Invalid as err:
        result = dict(state="INVALID", error=str(err))
    except (OSError, ValueError, RecursionError):
        result = dict(state="INVALID", error="Check file access and UTF-8 JSON syntax.")
    result.update(schema=SCHEMA, mode="synthetic" if args.demo else "local", authority="none", external_actions=0)
    print(json.dumps(result, indent=2) if args.json else brief(result))
    return {"REVIEW": 0, "HOLD": 3, "INVALID": 2}[result["state"]]


if __name__ == "__main__":
    raise SystemExit(main())
