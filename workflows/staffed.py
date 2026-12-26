"""Queue calendars and original-arrival response clocks. No network or external actions."""
import argparse
import bisect
from collections import Counter, defaultdict
from datetime import UTC, date, datetime, time, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DAY = timedelta(days=1)
ZERO = timedelta()
OFFSET = r"\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d(?:\.\d{1,6})?)?(?:Z|[+-]\d\d:\d\d)"


def check(valid, reason):
    if not valid:
        raise ValueError(reason)


def exact(value):
    return isinstance(value, str) and value.isprintable() and value == value.strip() and 0 < len(value) <= 120


def instant(value):
    check(isinstance(value, str) and re.fullmatch(OFFSET, value) and not value.endswith("-00:00"), "TIMESTAMP")
    return datetime.fromisoformat(value).astimezone(UTC)


def stamp(value):
    return value.isoformat().replace("+00:00", "Z") if value is not None else None


# The isolated Windows runtime may have no IANA database. Send only a zone and
# local shift boundaries to Intl. Never pass record data or executable input.
INTL = r"""
const {zone, points} = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const fmt = new Intl.DateTimeFormat('en-GB', {
  timeZone: zone, hourCycle:'h23', year:'numeric', month:'2-digit', day:'2-digit',
  hour:'2-digit', minute:'2-digit', second:'2-digit'
});
const wall = t => {
  const o = Object.fromEntries(fmt.formatToParts(new Date(t)).map(x => [x.type, +x.value]));
  return Date.UTC(o.year,o.month-1,o.day,o.hour,o.minute,o.second);
};
const times = points.map(p => {
  const center = Date.parse(p+'Z');
  const candidates = new Set();
  for (const t of [center-86400000,center,center+86400000]) {
    const instant = center-(wall(t)-t);
    if (wall(instant) === center) candidates.add(instant);
  }
  return candidates.size === 1 ? new Date([...candidates][0]).toISOString() : null;
});
process.stdout.write(JSON.stringify(times));
"""


def localize(zone, points):
    try:
        tz = ZoneInfo(zone)
    except ZoneInfoNotFoundError:
        node = shutil.which("node")
        check(node, "ZONE_DATA_MISSING")
        try:
            result = subprocess.run([node, "-e", INTL], text=True, capture_output=True, timeout=12,
                                    input=json.dumps(dict(zone=zone, points=[d.isoformat() for d in points])))
            check(result.returncode == 0, "ZONE_DATA_MISSING")
            values = json.loads(result.stdout)
            check(len(values) == len(points) and all(values), "AMBIGUOUS_OR_MISSING_BOUNDARY")
            return list(map(instant, values))
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError("ZONE_DATA_MISSING") from exc
    out = []
    for local in points:
        choices = {local.replace(tzinfo=tz, fold=n).astimezone(UTC) for n in (0, 1)}
        valid = [t for t in choices if t.astimezone(tz).replace(tzinfo=None) == local]
        check(len(valid) == 1, "AMBIGUOUS_OR_MISSING_BOUNDARY")
        out.extend(valid)
    return out


def shifts(spec, first, cut):
    check(isinstance(spec, dict) and type(spec.get("target_minutes")) is int
          and 1 <= spec["target_minutes"] <= 10080, "CHECK_TARGET")
    if set(spec) == {"target_minutes", "windows"}:
        windows = spec["windows"]
        check(isinstance(windows, list) and 1 <= len(windows) <= 10000, "CHECK_WINDOWS")
        return [(instant(a), instant(b)) for a, b in windows]
    check(set(spec) == {"target_minutes", "zone", "week", "holidays"} and exact(spec["zone"])
          and re.fullmatch(r"[\w+-]+(?:/[\w+-]+)*", spec["zone"], re.ASCII), "QUEUE_SHAPE")
    check(isinstance(spec["week"], list) and 0 < len(spec["week"]) <= 56
          and isinstance(spec["holidays"], list), "CHECK_WEEK")
    holidays = {date.fromisoformat(day) for day in spec["holidays"]}
    check(len(holidays) == len(spec["holidays"]), "CHECK_HOLIDAYS")
    week = defaultdict(list)
    for day, a, b in spec["week"]:
        check(type(day) is int and 1 <= day <= 7 and a != b
              and all(re.fullmatch(r"[0-2]\d:[0-5]\d", t) for t in (a, b)), "CHECK_WEEK")
        week[day].append((time.fromisoformat(a), time.fromisoformat(b)))
    check(first <= cut and cut - first <= 366 * DAY, "CHECK_CLOCK_RANGE")
    day = first.date() - 2 * DAY
    bounds = []
    while day <= cut.date() + 60 * DAY:
        for a, b in week[day.isoweekday()]:
            start, end = datetime.combine(day, a), datetime.combine(day, b)
            if a > b:
                end += DAY
            midnight = datetime.combine(day + DAY, time.min)
            if day not in holidays:
                bounds.extend((start, min(end, midnight)))
            if end > midnight and midnight.date() not in holidays:
                bounds.extend((midnight, end))
        day += DAY
    check(bounds and len(bounds) <= 16000, "CALENDAR_HORIZON")
    times = localize(spec["zone"], bounds)
    return list(zip(times[::2], times[1::2]))


class Clock:
    def __init__(self, spec, first, cut):
        self.starts, self.ends, self.totals = [], [], [ZERO]
        for a, b in sorted(shifts(spec, first, cut)):
            check(a < b and (not self.ends or self.ends[-1] <= a), "SHIFT_OVERLAP")
            self.starts.append(a)
            self.ends.append(b)
            self.totals.append(self.totals[-1] + (b - a))
        self.target = timedelta(minutes=spec["target_minutes"])

    def elapsed(self, t):
        i = bisect.bisect_right(self.ends, t)
        if i == len(self.ends):
            return self.totals[i]
        return self.totals[i] + max(ZERO, t - self.starts[i])

    def due(self, arrival):
        target = self.elapsed(arrival) + self.target
        i = bisect.bisect_left(self.totals, target)
        return self.ends[i-1] - (self.totals[i] - target) if i < len(self.totals) else None


def calendars(queues, rows, cut):
    check(isinstance(queues, dict) and 0 < len(queues) <= 64 and all(map(exact, queues)), "CHECK_QUEUES")
    starts = {}
    for row in rows:
        try:
            key, start = row["queue"], instant(row["arrived_at"])
            if exact(key) and start <= cut:
                starts[key] = min(starts.get(key, start), start)
        except (ValueError, KeyError, TypeError, OverflowError):
            continue
    clocks, errors = {}, {}
    for key, first in starts.items():
        try:
            check(key in queues, "MISSING_QUEUE")
            clocks[key] = Clock(queues[key], first, cut)
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            reason = str(exc)
            errors[key] = reason if re.fullmatch("[A-Z_]+", reason) else "CHECK_CALENDAR"
    return clocks, errors


def evaluate(doc, route=None):
    check(set(doc) == {"schema", "as_of", "queues", "leads"} and doc["schema"] == "staffed-clock/1", "SCHEMA")
    cut, leads = instant(doc["as_of"]), doc["leads"]
    check(isinstance(leads, list) and 1 <= len(leads) <= 100000
          and all(isinstance(x, dict) and exact(x.get("id")) for x in leads), "CHECK_LEADS")
    counts = Counter(x["id"] for x in leads)
    clocks, gaps = calendars(doc["queues"], leads, cut)
    arrivals = {}
    if route is not None:
        check(route["schema"] == "arrival-evidence/1" and route["authority"] == "none"
              and route["external_actions"] == 0 and isinstance(route["arrivals"], list), "ROUTING")
        zero = instant(route["origin"])
        check(set(route["sources"]) == {"territory.json", "arrivals.csv"} and
              all(re.fullmatch("[a-f0-9]{64}", digest) for digest in route["sources"].values()), "ROUTING")
        for event in route["arrivals"]:
            check(type(event["received_ms"]) is int and event["received_ms"] >= 0 and
                  zero + timedelta(milliseconds=event["received_ms"]) == instant(event["arrived_at"]), "ORIGIN")
            check(exact(event["id"]) and event["id"] not in arrivals and exact(event["state"]), "ROUTING")
            arrivals[event["id"]] = (instant(event["arrived_at"]), event["state"])
    rows = []
    for lead in leads:
        key = lead["id"]
        row = dict(id=key, issues=[], routing="NOT_CHECKED")
        rows.append(row)
        issues = row["issues"]
        try:
            check(counts[key] == 1, "DUPLICATE_LEAD")
            check(set(lead) <= {"id", "queue", "owner", "arrived_at", "assigned_at", "replies"}
                  and exact(lead["queue"]) and exact(lead["owner"]), "LEAD_SHAPE")
            start, queue = instant(lead["arrived_at"]), lead["queue"]
            check(start <= cut, "FUTURE_ARRIVAL")
            row.update(queue=queue, owner=lead["owner"], arrived_at=stamp(start))
            if route is not None:
                if key not in arrivals or arrivals[key][0] != start:
                    issues.append("ARRIVAL_MISMATCH")
                    row["routing"] = "UNVERIFIED"
                else:
                    row["routing"] = arrivals[key][1]
                    if row["routing"] != "usable":
                        issues.append("CHECK_FALLBACK")
            assigned = instant(lead["assigned_at"]) if "assigned_at" in lead else None
            check(assigned is None or start <= assigned <= cut, "ASSIGNMENT_TIME")
            replies = lead["replies"]
            check(isinstance(replies, list), "CHECK_REPLIES")
            human = []
            for reply in replies:
                check(set(reply) == {"kind", "at"} and reply["kind"] in ("human", "automatic"), "REPLY_SHAPE")
                t = instant(reply["at"])
                check(start <= t <= cut, "REPLY_TIME")
                if reply["kind"] == "human":
                    human.append(t)
            first = min(human, default=None)
            end = first or cut
            row.update(first_human_at=stamp(first), assigned_at=stamp(assigned), unanswered=first is None,
                       elapsed_seconds=(end-start).total_seconds())
            check(queue in clocks, gaps.get(queue, "MISSING_QUEUE"))
            clock = clocks[queue]
            due = clock.due(start)
            row.update(due_at=stamp(due), staffed_seconds=(clock.elapsed(end)-clock.elapsed(start)).total_seconds())
            check(due is not None, "COVERAGE_GAP")
            if end > due:
                issues.append("REPLIED_LATE" if first else "OPEN_OVERDUE")
            elif first is None and end == due:
                issues.append("DUE_NOW")
        except (KeyError, ValueError, TypeError, OverflowError) as exc:
            reason = str(exc)
            issues.append(reason if re.fullmatch("[A-Z_]+", reason) else "CHECK_LEAD")
            row["unverified"] = True
    unverified = sum(bool(x.get("unverified")) or "ARRIVAL_MISMATCH" in x["issues"] for x in rows)
    state = "UNVERIFIED" if unverified else "HOLD" if any(x["issues"] for x in rows) else "REVIEW"
    return dict(schema="response-review/1", as_of=stamp(cut), state=state, rows=rows,
                total=len(rows), unverified=unverified, unused_arrivals=len(arrivals.keys() - counts.keys()),
                owner="inbound operations", authority="none", external_actions=0,
                next_action="Verify calendar gaps and fallback ownership. Review unanswered leads by deadline.")


def unique(pairs):
    data = dict(pairs)
    check(len(data) == len(pairs), "DUPLICATE_FIELD")
    return data


def load(path):
    check(path.is_file() and path.resolve() == Path(os.path.abspath(path)), "LOCAL_FILE")
    with path.open("rb") as f:
        data = f.read(16 * 1024 * 1024 + 1)
    check(len(data) <= 16 * 1024 * 1024, "SIZE")
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique), hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clock", type=Path, required=True)
    parser.add_argument("--routing", type=Path, help="Optional arrival-evidence/1 file from Lead Routing.")
    args = parser.parse_args()
    try:
        doc, digest = load(args.clock)
        route, evidence = load(args.routing) if args.routing else (None, None)
        result = evaluate(doc, route)
        result.update(clock_sha256=digest, routing_sha256=evidence)
        print(json.dumps(result, sort_keys=True))
        return {"REVIEW": 0, "HOLD": 3, "UNVERIFIED": 4}[result["state"]]
    except (KeyError, TypeError, AttributeError, ValueError, OSError, RecursionError, OverflowError):
        print(json.dumps(dict(state="INVALID", reason="Check the clock and routing inputs.", authority="none",
                              external_actions=0)))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
