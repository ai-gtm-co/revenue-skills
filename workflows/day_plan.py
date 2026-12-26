"""A fixed calendar and two comparable queues for private, review-only work."""
from collections import defaultdict
from datetime import timedelta
import re
from urllib.parse import quote

from ops_io import require
from seller import IDS, due_time, instant, money

MIN = timedelta(minutes=1)
DEFAULTS = {"meeting": 30, "lead": 10, "follow-up": 15, "risk": 20, "renewal": 20, "expansion": 20}


def policy(spec):
    require(isinstance(spec, dict) and set(spec) <= {"minutes", "record_bases"}, "Check seller settings.")
    times = spec.get("minutes", {})
    links = spec.get("record_bases", {})
    require(isinstance(times, dict) and set(times) <= set(DEFAULTS)
            and all(type(v) is int and 1 <= v <= 480 for v in times.values()), "Choose 1 to 480 minutes per task.")
    require(isinstance(links, dict) and set(links) <= set(IDS), "Choose a record base for each table.")
    for base in links.values():
        require(isinstance(base, str) and len(base) <= 250 and re.fullmatch(
            r"https://(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}/(?:[-\w]+/)*",
            base, flags=re.ASCII), "Use a reviewed HTTPS host and path ending in a slash.")
    return {"minutes": {**DEFAULTS, **times}, "record_bases": links}


def detail(graph, item, user):
    records = graph["records"]
    row = records[item["table"]][item["record"]]
    account = records["accounts"].get(item["account"], {})
    deal = records["deals"].get(item["deal"], {})
    if deal.get("owner") != user:
        deal = {}
    spec = graph.get("seller", {"minutes": DEFAULTS, "record_bases": {}})
    base = spec["record_bases"].get(item["table"])
    if base and item["record"] not in (".", ".."):
        item["record_url"] = base + quote(item["record"], safe="")
    for field, source in (("account_name", account), ("deal_name", deal), ("owner_name", row)):
        if source.get(field):
            item[field] = source[field]
    duration = row.get("duration_minutes")
    item["duration_minutes"] = int(duration) if duration else spec["minutes"][item["type"]]
    item["duration_basis"] = "record" if duration else "policy" if "seller" in graph else "default"
    if money(deal) and not deal["finished"]:
        item.update(exposure=money(deal), exposure_minor=int(deal["amount_minor"]), currency=deal["currency"])
    item["review_only"] = True


def identity(item):
    return "/".join((item["table"], item["record"], item["type"]))


def boundary(item, at):
    hard = item["table"] in ("activities", "leads") or item["type"] in ("renewal", "follow-up")
    if hard and item["due"]:
        return due_time(item.get("exact_due", item["due"]), at)
    return None


def rank(rows, at, end):
    # Preserve hard dates. Exposure may only permute positions within one
    # currency, urgency, evidence tier and date. Never compare two FX amounts.
    protected, optional = [], []
    for row in rows:
        deadline = boundary(row, at)
        if deadline and deadline <= end:
            protected.append(dict(row, why="Commitment inside this window or already overdue", hard_due=deadline.isoformat()))
        else:
            optional.append(dict(row, why=row["reason"] + ". Sorted by urgency, date and linked evidence."))
    protected.sort(key=lambda x: (x["hard_due"], x["priority"], identity(x)))
    tier = lambda x: (x["priority"], x["due"] or "9999", 0 if "deal_source" in x else 1)
    optional.sort(key=lambda x: (*tier(x), identity(x)))
    positions = defaultdict(list)
    for i, item in enumerate(optional):
        if "currency" in item:
            positions[(*tier(item), item["currency"])].append(i)
    for indices in positions.values():
        if len(indices) < 2:
            continue
        ordered = sorted((optional[i] for i in indices), key=lambda x: (-x["exposure_minor"], identity(x)))
        for i, row in zip(indices, ordered):
            optional[i] = dict(row, why=row["why"] + f" {row['exposure']} compared only with other "
                               + row["currency"] + " deals in the same group.")
    return protected + optional


def free_slots(at, end, meetings):
    cursor, slots, conflicts = at, [], []
    for meeting in meetings:
        start = due_time(meeting.get("exact_due", meeting["due"]), at)
        finish = start + meeting["duration_minutes"] * MIN
        if len(meeting["due"]) == 10:
            return [], ["MISSING_MEETING_TIME"]
        if finish <= at or start >= end:
            continue
        if start < cursor and cursor > at:
            conflicts.append(identity(meeting))
        if cursor < start:
            slots.append([cursor, start])
        cursor = max(cursor, finish)
    if cursor < end:
        slots.append([cursor, end])
    return slots, conflicts


def fit(queue, slots, at, end, limit):
    remaining = [pair[:] for pair in slots]
    planned, skipped = [], []
    for row in queue:
        deadline = boundary(row, at)
        duration = row["duration_minutes"] * MIN
        reason = "NO_CONTIGUOUS_TIME"
        if len(planned) >= limit:
            reason = "TASK_LIMIT"
        else:
            for slot in remaining:
                begin = slot[0]
                finish = begin + duration
                if finish > slot[1]:
                    continue
                if deadline and at < deadline < finish:
                    reason = "MISSES_DEADLINE"
                    break
                planned.append(dict(row, start=begin.isoformat(), end=finish.isoformat()))
                slot[0] = finish
                reason = None
                break
        if reason:
            skipped.append(dict(key=identity(row), reason=reason, due=row["due"],
                                protected=bool(deadline and deadline <= end), minutes=row["duration_minutes"]))
    planned.sort(key=lambda x: x["start"])
    return planned, skipped


def plan(items, meetings, at, minutes, limit):
    require(type(minutes) is int and 1 <= minutes <= 720, "Choose a planning window from 1 through 720 minutes.")
    end = at + minutes * MIN
    require((end - timedelta(microseconds=1)).date() == at.date(), "Use a window ending by local midnight.")
    slots, conflicts = free_slots(at, end, meetings)
    blocked = [dict(key=identity(x), reason="CONTACT_RESTRICTION", action=x["action"])
               for x in items if x["contact_restriction"] == "true"]
    permitted = [x for x in items if x["contact_restriction"] != "true"]
    original, old_skips = fit(permitted, slots, at, end, limit)
    picks, skipped = fit(rank(permitted, at, end), slots, at, end, limit)
    prior, now = list(map(identity, original)), list(map(identity, picks))
    return picks, dict(window_minutes=minutes, task_limit=limit, end=end.isoformat(),
                       available_minutes=sum(int((b-a) / MIN) for a, b in slots),
                       used_minutes=sum(x["duration_minutes"] for x in picks),
                       baseline=prior, baseline_skipped=old_skips, proposed=now,
                       displaced=[x for x in prior if x not in now], added=[x for x in now if x not in prior],
                       blocked=blocked, skipped=skipped, meeting_conflicts=conflicts,
                       needs_review=bool(conflicts or blocked or any(x["protected"] for x in skipped)))
