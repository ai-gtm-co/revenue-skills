"""An owner correction is separate from permission for that exact assignment."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from skillio import command, fields, integer, need, rows, token, unique


def review(x):
    fields(x,"schema site unit amount_minor allowed now assignments rights")
    need(x["schema"] == "assignment-cut/1" and x["unit"] == "USD-cent" and type(x["allowed"]) is bool,"Contract")
    if not x["allowed"]:
        return dict(schema="route-change/1",state="HOLD",reason="SCOPE",evidence=[],
                    handoff="Ask the routing owner for the current permitted view.")
    now, site, value = integer(x["now"]), token(x["site"]), integer(x["amount_minor"])
    changes = rows(x["assignments"],2048,0)
    for a in changes:
        fields(a,"id site owner tick")
        need(a["site"] == site,"Site")
        token(a["owner"])
        integer(a["tick"])
    keys = unique(token(a["id"]) for a in changes)
    unique(a["tick"] for a in changes)
    rights = rows(x["rights"],2048,0)
    for g in rights:
        fields(g,"id assignment from until active")
        need(token(g["assignment"]) in keys and integer(g["from"]) < integer(g["until"]) and
             type(g["active"]) is bool, "Review")
    unique(token(g["id"]) for g in rights)
    unique(g["assignment"] for g in rights)
    valid = {g["assignment"]:g for g in rights if g["active"] and g["from"] <= now < g["until"]}
    current = sorted((a for a in changes if a["tick"] <= now),key=lambda a:-a["tick"])
    last = current[0] if current else None
    permitted = next((a for a in current if a["id"] in valid and valid[a["id"]]["from"] >= a["tick"]), None)
    ok = last is not None and last == permitted
    refs = [last["id"]] if last else []
    if permitted:
        refs.extend([permitted["id"],valid[permitted["id"]]["id"]])
    return dict(schema="route-change/1", state="REVIEW" if ok else "HOLD",
                reason="CURRENT_REVIEW" if ok else "OWNER_REVIEW_REQUIRED" if last else "NO_OWNER",
                newest=last["owner"] if last else None, latest_eligible=permitted["owner"] if permitted else None,
                dependency=None if ok else last["id"] if last else "assignment",
                held_minor=0 if ok else value, unit=x["unit"], evidence=list(dict.fromkeys(refs)),
                handoff="Verify capacity and suppression before review." if ok else
                        "Obtain current assignment authority. Do not revert to the previous owner.")


if __name__ == "__main__":
    raise SystemExit(command(review,"review.json"))
