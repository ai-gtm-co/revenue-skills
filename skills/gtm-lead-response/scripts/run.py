"""Count staffed minutes to the first human response and order the private queue."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, require


def deadline(start, windows, target):
    """First instant at which the staffed duration reaches target, including a shift end."""
    left = target
    for window in windows:
        begin = max(start, window["start"])
        available = max(0, window["end"] - begin)
        if available >= left:
            return begin + left
        left -= available
    return None  # No inference about tomorrow's shifts.


def evaluate(t, p, cut):
    by_queue = group(t["shifts"], "queue")
    replies = group(t["replies"], "lead", index(t["leads"]))
    now, target = p["cut_minute"], p["target_minutes"]
    require(now < 1440, "CUT_MINUTE")
    for windows in by_queue.values():
        windows.sort(key=lambda r: r["start"])
        previous = 0
        for r in windows:
            require(previous <= r["start"] < r["end"] <= 1440, "SHIFT_OVERLAP")
            previous = r["end"]
    rows, late, overdue, due_now, unanswered, oldest = [], 0, 0, 0, 0, 0
    for lead in t["leads"]:
        key, start = lead["id"], lead["arrived"]
        windows = by_queue[lead["queue"]]
        require(windows and start <= now, "CALENDAR")
        require(all(start <= r["at"] <= now for r in replies[key]), "REPLY_TIME")
        reply = min((r for r in replies[key] if r["kind"] == "human"),
                    key=lambda r: (r["at"], r["id"]), default=None)
        first = reply["at"] if reply else None
        end = now if first is None else first
        wait = sum(max(0, min(end, w["end"]) - max(start, w["start"])) for w in windows)
        shift = next((w["id"] for w in windows if w["start"] <= now < w["end"]), None)
        due = deadline(start, windows, target)
        issues = ["COVERAGE_GAP"] if due is None and first is None else []
        if first is None:
            unanswered += 1
            oldest = max(oldest, wait)
            if wait > target:
                overdue += 1
                issues.append("OPEN_OVERDUE")
            elif wait == target:
                due_now += 1
                issues.append("DUE_NOW")
        elif wait > target:
            late += 1
            issues.append("REPLIED_LATE")
        rows.append(finding(key, issues, queue=lead["queue"], shift_at_cut=shift,
                            due_at=due, minutes_late=max(0, wait - target),
                            staffed_minutes=wait, human_at=first, human_event=reply["id"] if reply else None,
                            censored=first is None, remaining_minutes=max(target - wait, 0) if first is None else None))
    queue = sorted((r for r in rows if r["issues"]),
                   key=lambda r: (not r["values"]["censored"], -r["values"]["staffed_minutes"], r["id"]))
    for rank, record in enumerate(queue, 1):
        record["values"]["rank"] = rank
    return rows, dict(replied_late=late, open_overdue=overdue, due_now=due_now, unanswered=unanswered,
                      oldest_wait_minutes=oldest)


OWNER = 'inbound operations'
NEXT = 'Check unanswered leads first with the current shift owner. Verify delayed human replies separately.'


if __name__ == "__main__":
    if "--clock" in sys.argv[1:]:
        from staffed import main as staffed_main
        raise SystemExit(staffed_main())
    main(__file__, evaluate, OWNER, NEXT)
