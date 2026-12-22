"""Lead response clock. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, require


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
    rows, late, open_due, unanswered, oldest = [], 0, 0, 0, 0
    for lead in t["leads"]:
        key, start = lead["id"], lead["arrived"]
        windows = by_queue[lead["queue"]]
        require(windows and start <= now, "CALENDAR")
        require(all(start <= r["at"] <= now for r in replies[key]), "REPLY_TIME")
        first = min((r["at"] for r in replies[key] if r["kind"] == "human"), default=None)
        end = now if first is None else first
        wait = sum(max(0, min(end, w["end"]) - max(start, w["start"])) for w in windows)
        issues = []
        if first is None:
            unanswered += 1
            oldest = max(oldest, wait)
            if wait >= target:
                open_due += 1
                issues.append("OPEN_OVERDUE")
        elif wait > target:
            late += 1
            issues.append("REPLIED_LATE")
        rows.append(finding(key, issues, staffed_minutes=wait, human_at=first, censored=first is None,
                            remaining_minutes=max(target - wait, 0) if first is None else None))
    return rows, dict(replied_late=late, open_overdue=open_due, unanswered=unanswered, oldest_wait_minutes=oldest)


OWNER = 'inbound operations'
NEXT = 'Match the oldest overdue lead to its shift owner and verify the first human reply.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
