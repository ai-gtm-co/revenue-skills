"""Owner changes do not release account restrictions."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from skillio import command, fields, integer, need, rows, token, unique


def review(x):
    fields(x,"schema account allowed now events")
    need(x["schema"] == "restrictions/1" and type(x["allowed"]) is bool,"Contract")
    if not x["allowed"]:
        return dict(schema="reopen-check/1",state="HOLD",reason="SCOPE",evidence=[],
                    handoff="Ask the restrictions owner for a permitted view.")
    token(x["account"])
    now = integer(x["now"])
    records = {}
    for row in rows(x["events"],4096,0):
        fields(row,"id tick kind issuer value")
        integer(row["tick"])
        need(row["kind"] in ("owner","suppress","release") and row["issuer"] in ("territory","rights"), "Event")
        if row["kind"] == "suppress":
            need(row["value"] is None and row["issuer"] == "rights","Restriction")
        else:
            token(row["value"])
        if row["kind"] == "owner":
            need(row["issuer"] == "territory", "Ownership")
        k = token(row["id"])
        need(records.setdefault(k,row) == row,"Changed duplicate")
    unique(r["tick"] for r in records.values())
    active, releases, ignored, owner = set(), [], [], None
    for row in sorted(records.values(), key=lambda r:r["tick"]):
        if row["tick"] > now:
            continue
        if row["kind"] == "owner":
            owner = row
        elif row["kind"] == "suppress":
            active.add(row["id"])
        elif row["issuer"] == "rights" and row["value"] in active:
            active.remove(row["value"])
            releases.append(row["id"])
        else:
            ignored.append(row["id"])
    reason = "SUPPRESSED" if active else "UNVERIFIED_RELEASE" if ignored else "NO_OWNER" if owner is None else "REASSESS"
    return dict(schema="reopen-check/1",state="REVIEW" if reason=="REASSESS" else "HOLD",reason=reason,
                owner=owner["value"] if owner else None, restrictions=sorted(active),ignored=ignored,
                evidence=([owner["id"]] if owner else [])+sorted(active)+releases+ignored,
                duplicates=sum(r["tick"] <= now for r in x["events"])-sum(r["tick"] <= now for r in records.values()),
                handoff="Ask for a separate interest and permissions review." if reason=="REASSESS" else
                        "Ask the rights owner to verify current restrictions before reassessment.")


if __name__ == "__main__":
    raise SystemExit(command(review,"review.json"))
