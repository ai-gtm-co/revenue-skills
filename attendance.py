"""Reconcile supplied monthly USD spend with unique confirmed attendees offline."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
from io import StringIO
import json
from pathlib import Path
import re
import sys

SCHEMA = "campaign-attendance/1"
DEMO = Path(__file__).resolve().parent / "examples/attendance.json"
LIMIT = 4 * 1024 * 1024
ROW_LIMIT = 5000
CSV_FILES = {
    "periods": ("Spend.csv", ("Month", "GL code", "Line memo", "Net USD")),
    "events": ("Events.csv", ("Session", "Title", "Starts UTC", "Ends UTC")),
    "registrations": ("Bookings.csv", ("Booking", "Session", "CRM Contact", "Cancelled UTC")),
    "contacts": ("Reviewed contacts.csv", ("CRM Contact", "Person", "Roster Ref")),
    "checkins": ("Entry.csv", ("Entry ID", "Booking", "First Scan UTC")),
}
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


def csv_paths(folder):
    paths = {key: folder / name for key, (name, _) in CSV_FILES.items()}
    for key, alternate in (("periods", "Ledger.csv"), ("events", "Sessions.csv")):
        if (folder / alternate).exists():
            require(not paths[key].exists(), f"Supply only one of {paths[key].name} and {alternate}.")
            paths[key] = folder / alternate
    return paths


def csv_rows(paths, table):
    path = paths[table]
    name, fields = path.name, CSV_FILES[table][1]
    try:
        require(path.is_file(), f"Supply {name} as a regular file in the --csv-dir folder.")
        with path.open("rb") as stream:
            raw = stream.read(LIMIT + 1)
        require(len(raw) <= LIMIT, f"Use at most 4 MiB for {name}.")
        reader = csv.reader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        header = next(reader, [])
        require(len(header) == len(fields) and set(header) == set(fields),
                f"Use these headers once each in {name}: {', '.join(fields)}.")
        for number, values in enumerate(reader, 1):
            where = f"{name} row {number}"
            require(number <= ROW_LIMIT, f"Supply up to {ROW_LIMIT} data rows in {name}.")
            require(len(values) == len(fields), f"Check the {len(fields)} columns and quoting in {where}.")
            require(all("\0" not in value for value in values), f"Remove null characters from {where}.")
            yield dict(zip(header, values)), where
    except OSError:
        raise Invalid(f"Check local read access to {name} in the --csv-dir folder.") from None
    except UnicodeDecodeError:
        raise Invalid(f"Save {name} as UTF-8 CSV.") from None
    except csv.Error:
        raise Invalid(f"Check CSV quoting and field lengths in {name} near line {reader.line_num}.") from None


def check_month(month, where):
    require(re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month) and month[:4] != "0000",
            f"Use YYYY-MM in {where}.")


def usd_cents(value, where):
    match = re.fullmatch(r"(-?)([0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.([0-9]{1,2}))?", value)
    require(match, f"Check Net USD in {where}. Use 1234.56 or quoted thousands.")
    sign, whole, fraction = match.groups()
    digits = whole.replace(",", "").lstrip("0") + (fraction or "").ljust(2, "0")
    require(len(digits) <= 13 and int(digits) <= 10**12, f"Limit Net USD in {where} to 10^12 cents either way.")
    cents = int(digits)
    return -cents if sign else cents


def load_csv(paths):
    spend = defaultdict(int)
    seen = set()
    for row, where in csv_rows(paths, "periods"):
        month = row["Month"]
        check_month(month, where)
        require(row["GL code"].strip(), f"Supply a GL code in {where}.")
        cents = usd_cents(row["Net USD"], where)
        line = month, row["GL code"], row["Line memo"], cents
        require(line not in seen, f"Check the repeated ledger line in {where}. Distinguish separate line memos.")
        seen.add(line)
        spend[month] += cents

    contacts, identities = {}, {}
    for row, where in csv_rows(paths, "contacts"):
        contact, person, ref = row["CRM Contact"], row["Person"], row["Roster Ref"]
        require(identifier(contact), f"Check CRM Contact in {where}.")
        require(contact not in contacts, f"Remove the repeated CRM Contact in {where}.")
        if person or ref:
            require(identifier(person) and identifier(ref), f"Supply both Person and Roster Ref or neither in {where}.")
            require(identities.setdefault(ref, person) == person, f"Conflicting Roster Ref in {where}.")
        contacts[contact] = person or None, ref or None

    registrations = []
    for row, where in csv_rows(paths, "registrations"):
        contact = row["CRM Contact"]
        require(not contact or identifier(contact), f"Check CRM Contact in {where}.")
        person, ref = contacts.get(contact, (None, None))
        registrations.append(dict(id=row["Booking"], event=row["Session"], person=person,
                                  identity_ref=ref, cancelled_at=row["Cancelled UTC"] or None))
    return dict(
        periods=[dict(id=month, spend_minor=cents) for month, cents in spend.items()],
        events=[dict(id=row["Session"], start=row["Starts UTC"], end=row["Ends UTC"])
                for row, _ in csv_rows(paths, "events")],
        registrations=registrations,
        checkins=[dict(id=row["Entry ID"], registration=row["Booking"], at=row["First Scan UTC"])
                  for row, _ in csv_rows(paths, "checkins")],
    )


def rows(data, table, paths):
    source = data[table]
    require(isinstance(source, list) and len(source) <= ROW_LIMIT, f"Supply up to {ROW_LIMIT} rows in {table}.")
    label = paths[table].name if paths else table
    seen = {}
    for number, row in enumerate(source, 1):
        where = f"{label} row {number}"
        require(isinstance(row, dict) and row.keys() == set(FIELDS[table].split()),
                f"{where} must match the documented fields ({FIELDS[table]}).")
        key = row["id"]
        require(identifier(key), f"Check the ID in {where}.")
        if key in seen:
            raise Invalid(f"{where} repeats the ID from row {seen[key]}. Repair the source export.")
        seen[key] = number
        yield row, where


def load_json(path):
    require(path.is_file(), "Choose a regular local JSON file or use --csv-dir FOLDER for CSV exports.")
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    require(len(raw) <= LIMIT, "Use a file of at most 4 MiB.")
    try:
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise Invalid("Check UTF-8 JSON syntax for --input. For CSV exports use --csv-dir FOLDER.") from None
    require(isinstance(data, dict) and data.keys() == {"schema", "currency", *FIELDS}
            and data["schema"] == SCHEMA and data["currency"] == "USD",
            "Use the campaign-attendance/1 fields and one USD ledger.")
    return data


def load(path, csv_input=False):
    paths = csv_paths(path) if csv_input else None
    data = load_csv(paths) if paths else load_json(path)
    prefix = paths["periods"].name + ": " if paths else ""
    spend = {}
    for row, where in rows(data, "periods", paths):
        month, cents = row["id"], row["spend_minor"]
        check_month(month, where)
        require(type(cents) is int and 0 <= cents <= 10**12,
                prefix + "Check monthly net totals. Use 0 through 10^12 USD cents per month."
                if csv_input else f"Check integer USD cents in {where}.")
        spend[month] = cents
    months = sorted(int(m[:4]) * 12 + int(m[5:]) for m in spend)
    require(months and months[-1] - months[0] + 1 == len(months),
            prefix + "Include every month in the range, even with zero events or spend.")

    events = {}
    for row, where in rows(data, "events", paths):
        start, end = (instant(row[k], f"{where} {k}") for k in ("start", "end"))
        month = row["start"][:7]
        require(start < end and month in spend, f"Check the event interval and spend month for {where}.")
        events[row["id"]] = month, start, end

    registrations, identities = {}, {}
    for row, where in rows(data, "registrations", paths):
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
    for row, where in rows(data, "checkins", paths):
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


def reconcile(path, private, csv_input=False, exceptions=False):
    require(not exceptions or private, "Use --exceptions with --private in a private workspace.")
    spend, events, registrations, checkins = load(path, csv_input)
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
    if exceptions:
        # Input dictionaries retain source order. Never derive row numbers from
        # the sorted trace, and never recompute the totals from this subset.
        booking_rows = {key: i for i, key in enumerate(registrations, 1)}
        entry_rows = {key: i for i, key in enumerate(checkins, 1)}
        result["exceptions"] = [
            dict(id=r["id"], event=r["event"], month=r["month"], decision=r["decision"],
                 registration_row=booking_rows[r["id"]], checkin_row=entry_rows.get(r["id"]))
            for r in trace if r["decision"] in ("IDENTITY_PENDING", "CANCELLATION_CONFLICT")
        ]
    elif private:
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
    if "exceptions" in report:
        lines.append("Held bookings (source rows start at 1, excluding headers)")
        if not report["exceptions"]:
            lines.append("None")
        for item in report["exceptions"]:
            lines.append(f'{item["id"]}  {item["event"]}  {item["decision"]}  '
                         f'Registration row {item["registration_row"]}  Check-in row {item["checkin_row"] or "-"}')
    elif report["state"] == "HOLD":
        lines.append("To isolate held bookings, rerun with --private --exceptions in a private workspace.")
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
    source.add_argument("--csv-dir", type=Path, metavar="FOLDER",
                        help="Local folder with Spend, Events, Bookings, Reviewed contacts and Entry CSV files")
    cli.add_argument("--private", action="store_true", help="Include registration decisions and evidence IDs")
    cli.add_argument("--exceptions", action="store_true",
                     help="Show only held booking IDs and source rows alongside full totals. Requires --private.")
    cli.add_argument("--json", action="store_true", help="Include all counts and costs")
    args = cli.parse_args()
    try:
        path = DEMO if args.demo else args.csv_dir or args.input
        result = reconcile(path, args.private, csv_input=args.csv_dir is not None, exceptions=args.exceptions)
    except Invalid as err:
        result = dict(state="INVALID", error=str(err))
    except (OSError, ValueError, RecursionError):
        result = dict(state="INVALID", error="Check file access and UTF-8 JSON syntax.")
    result.update(schema=SCHEMA, mode="synthetic" if args.demo else "local", authority="none", external_actions=0)
    print(json.dumps(result, indent=2) if args.json else brief(result))
    return {"REVIEW": 0, "HOLD": 3, "INVALID": 2}[result["state"]]


if __name__ == "__main__":
    raise SystemExit(main())
