"""Fictional source records, spreadsheet rule and staged reviewer observations."""
from datetime import date, timedelta
import json
import shutil

from workflows.ops_io import csv_bytes, decode, read, write

DATES = ("2027-02-12", "2027-02-19", "2027-02-26", "2027-03-05")
SCENARIOS = ("opening-check", "missing-row", "row-return", "final-handoff")
WEEKLY = "deal_id stage amount_minor currency close_date".split()
SHEET = "deal_id cutoff snapshot_sha256 flag".split()
PLAN = dict(schema="four-fridays-plan/1", fictional=True, workspace="cold-fork", scope="region1",
            reviewer="reviewer-c", selector="selector-d", sample=1, material_minor=1000000,
            seeds={day: "sample-" + day for day in DATES}, spreadsheet="whole-unit-or-outside-v1",
            task="inspect-and-record", operators=["operator-a", "operator-b"])


def clock(day, offset=0):
    return (date.fromisoformat(day) + timedelta(days=offset)).isoformat() + "T12:00:00Z"


def records(index):
    # ID, reporting stage, staged hundredths, currency, close date, weekly adjustment.
    return [
        ("FX9001", "qualified", 4650001, "USD", "2027-03-25", 0),
        ("FX9002", "discovery", 1824 + index, "EUR", "2027-03-11", 1),
        ("FX9003", "won", 22400, "USD", "2027-01-28", 0),
        ("FX9004", "qualified", 82000, "EUR", "2027-04-02", 0),
        ("FX9005", "qualified", 32300, "USD", "2027-03-19", 150 + index),
        ("FX9006", "qualified", 41000, "EUR", "2027-03-21", 300),
        ("FX9007", "discovery", 21200, "USD", "2027-03-25", 0),
        ("FX9008", "qualified", 60800, "EUR", "2027-03-24", 0),
        ("FX9009", "qualified", 9000, "USD", "2027-03-23", 0),
    ]


def current(index):
    return [[key, stage, amount + delta, unit, closes]
            for key, stage, amount, unit, closes, delta in records(index)
            if not (index == 1 and key == "FX9009")]


def fixture(template, folder, index):
    day = DATES[index]
    cutoff = clock(day)
    folder.mkdir(mode=0o700)
    packet = folder / "packet"
    shutil.copytree(template, packet)
    weekly, crm = packet / "weekly-close", packet / "crm-diff"
    ids = [r[0] for r in records(index)]

    def update(path, **values):
        obj = decode(read(path))
        obj.update(values)
        path.write_bytes((json.dumps(obj, indent=2) + "\n").encode())

    def coverage(rows, at):
        return dict(at=at, ids=[r[0] for r in rows], complete=True, pages_expected=1, pages_received=1)

    previous, closing = current(index - 1), current(index)
    for name, rows in (("previous", previous), ("current", closing)):
        (weekly / (name + ".csv")).write_bytes(csv_bytes(WEEKLY, rows))
    update(weekly / "policy.json", edition=day, previous=clock(day, -7), current=cutoff,
           start="2027-01-01", end="2027-03-31", due=clock(day, 3), old=["qualified", "discovery"])
    update(weekly / "control.json", edition=day, previous=coverage(previous, clock(day, -7)),
           current=coverage(closing, cutoff), events=[])
    update(packet / "context.json", revision=day)
    roster = decode(read(crm / "steward/roster.json"))
    for side in ("source", "staged"):
        meta = roster[side]
        meta["ids"]["deals"] = ids
        meta["aliases"]["deal_id"] = {}
        meta["primary"]["deals_branch"] = {}
        meta["batch"] = side + "-" + day
        export = crm / "exports" / side
        update(export / "manifest.json", cutoff=cutoff, batch=meta["batch"],
               counts=dict(accounts=2, contacts=2, deals=len(ids)))
        path = export / "deals.csv"
        headers = read(path).decode().splitlines()[0].split(",")
        lines = [[key, "LOC02", "PER009" if side == "source" else "CX2",
                  f"{n // 100}.{n % 100:02}", unit, "Closed Won" if stage == "won" else "Discovery",
                  "2026-11-07"] for key, stage, n, unit, _, _ in records(index)]
        path.write_bytes(csv_bytes(headers, lines))
    update(crm / "steward/roster.json", cutoff=cutoff, source=roster["source"], staged=roster["staged"])
    update(crm / "exports/registry.json", cutoff=cutoff)
    return packet


def spreadsheet(snapshot):
    """Evaluate the saved spreadsheet rule directly from the two frozen export tables."""
    from csv import DictReader
    from decimal import Decimal
    from io import StringIO

    def table(name):
        return DictReader(StringIO(snapshot[name].decode(), newline=""))

    rows = {r["deal_id"]: r for r in table("weekly-close/current.csv")}
    flags = {}
    for row in table("crm-diff/exports/staged/deals.csv"):
        key = row["Id"]
        actual = rows.get(key)
        flags[key] = int(actual is None or
                         abs(Decimal(row["Amount"]) * 100 - int(actual["amount_minor"])) >= 100 or
                         not "2027-01-01" <= actual["close_date"] <= "2027-03-31")
    return flags


def observations(folder, index, binding, selected):
    # Source adjudications are fixed by ID, independent of which rows made the sample.
    reference = {"FX9001": ("unsure", "missing-proof"), "FX9002": ("issue", "precision"),
                 "FX9003": ("issue", "stage"), "FX9004": ("clear", "window"),
                 "FX9005": ("issue", "amount"), "FX9006": ("clear", "approved-change"),
                 "FX9007": ("issue", "stage"), "FX9008": ("issue", "stage"),
                 "FX9009": ("issue", "membership" if index == 1 else "stage")}
    verdicts, findings = [], {}
    for case, key in selected.items():
        verdict, cause = reference[key]
        verdicts.append([case, verdict, binding])
        correction = "repair-" + case if key in ("FX9002", "FX9005") else None
        findings[case] = dict(reason=cause, proof="record-" + case, correction=correction)
    write(folder / "verdicts.csv", csv_bytes(["case_id", "verdict", "cut_sha256"], verdicts))
    times = {name: dict(task=PLAN["task"], cut_sha256=binding, minutes=minutes, first_answer_seconds=seconds)
             for name, minutes, seconds in (("baseline", 23 + index, 143), ("proposed", 24 - index, 150))}
    write(folder / "evidence.json", dict(fictional=True, reviewer=PLAN["reviewer"], cut_sha256=binding,
          findings=findings, timing=times, handoff=dict(operator=PLAN["operators"][index // 2],
          completed=True, assistance=index == 2, edited_input=False, other_systems=0)))
