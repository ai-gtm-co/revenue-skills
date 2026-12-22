"""Write one operator memo or convert explicit timestamps to the route planner's minute scale."""
from copy import deepcopy
from datetime import datetime, timedelta
import re

from library import rt


def normalize(packet):
    if not isinstance(packet, dict) or packet.get("schema") != "gtm-routing-local/1":
        return packet
    item = deepcopy(packet)
    item["schema"] = "gtm-routing-simulation/1"

    def clock(value):
        rt.require(type(value) is str and re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(Z|[+-](?:0[0-9]|1[0-3]):[0-5][0-9]|[+-]14:00)",
            value) and not value.endswith("-00:00"), "EXPLICIT_CLOCK")
        return datetime.fromisoformat(value.replace("Z", "+00:00"))

    p = item["parameters"]
    rt.require(type(p) is dict and set(p) == {"midnight", "planning_at"}, "SERVICE_CLOCK")
    midnight = clock(p["midnight"])
    rt.require(midnight.date().isoformat() == item["as_of"] and midnight.hour == midnight.minute == 0,
               "SERVICE_DATE")

    def minute(value):
        stamp = clock(value)
        n = (stamp - midnight) // timedelta(minutes=1)
        rt.require(0 <= n <= 1440, "SPLIT_SERVICE_DAY")
        return n

    item["parameters"] = {"minute": minute(p["planning_at"])}
    for table, keys in (("leads", ("arrived", "due")), ("baseline", ("opens", "closes")),
                        ("proposal", ("opens", "closes"))):
        for row in item["tables"][table]:
            for key in keys:
                row[key] = minute(row[key])
    return item


def memo(x):
    if "error" in x:
        return f"{x['state']}   {x['error']}"
    name = x["skill"].removeprefix("gtm-")
    lines = [f"{x['state']}   {name}   {x['date']}   {x['scope']}" +
             ("   fictional" if x["synthetic"] else ""), f"Owner   {x['owner']}"]
    if x["state"] == "UNVERIFIED":
        return "\n".join([*lines, "Match a current, independently supplied roster before using any figures."])
    m, w, cur = x["metrics"], x["work"], x["currency"]

    def amount(n):
        if n is None:
            return "withheld"
        whole, cents = divmod(abs(n), 100)
        return f"{cur} {'-' if n < 0 else ''}{whole:,}.{cents:02d}"

    if name == "data-quality":
        lines.append(f"{w['distinct_rows']} distinct rows under review   {amount(m['at_risk_minor'])}")
        lines.extend(f"  {owner}   {amount(n)}" for owner, n in sorted(w["exposure_by_owner_minor"].items())[:6])
    elif name == "crm-migration":
        lines.append(f"Proposed {len(w['proposed'])}   Held {len(w['held'])}   Preserved {len(w['preserved'])}")
        lines.append("Dry run only. Check target versions again before staging.")
    elif name == "routing-simulation":
        lines.extend([f"Starts by deadline   {m['baseline_placed']} to {m['proposed_placed']}",
                      f"Gained {m['newly_placed']}   Displaced {m['displaced']}   Excluded {m['excluded']}",
                      f"Coverage exposure change   {amount(m['coverage_delta_minor'])}"])
        if not w["equal_slot_budget"]:
            lines.append("Different slot budgets. Equalize staffing before comparing coverage.")
        if x["absence_scenario"]:
            lines.append("Fully reserved   " + ", ".join(x["absence_scenario"]))
    elif name == "campaign-attribution":
        lines.append(f"Allocated {amount(m['allocated_minor'])}   Unattributed {amount(m['unattributed_minor'])}")
        lines.append("Accounting credit only. Test incrementality separately.")
    elif name == "conversion-revisions":
        lines.append(f"Net since publication   {amount(m['net_change_minor'])}")
        for r in w["entries"][:5]:
            if r["changes_after_freeze"]:
                lines.append(r["order"]+"   Later evidence   "+", ".join(e["change"] for e in r["changes_after_freeze"]))
    elif name == "forecast-backtest":
        lines.append(f"{m['paired']} mature pairs   {len(w['withheld'])} withheld")
        lines.append(f"Mean absolute error   {amount(m['baseline_mean_absolute_minor'])} to {amount(m['mean_absolute_minor'])}")
        lines.append("Compare the series separately before changing the policy.")
    elif name == "warehouse-grain":
        lines.append(f"Extra joined value {amount(m['inflation_minor'])}   Missing {amount(m['missing_minor'])}")
        lines.append("Read-only SQL agrees at fact level.")
    elif name == "event-delivery":
        lines.append(f"Checkpoint {w['checkpoint']}   First unconfirmed {w['first_unconfirmed']}")
        if w["blocked"]:
            lines.append(w["blocked"][0]["next"])
    if x.get("comparison"):
        c = x["comparison"]
        lines.append(f"Still held {len(c['still_held'])}   Absent from new cut {len(c['absent_from_new_review'])}")
        if "service_days" in c:
            lines.append(f"{c['service_days']} days   Displaced {c['displaced_total']}   Matched capacity {c['matched_capacity']}")
        for row in c.get("old_plan_readback", [])[:5]:
            lines.append(f"  {row['target']}   {row['state']}")
    lines.extend(f"  {r['id']}   {', '.join(r['reasons'])}" for r in x["records_due"][:5])
    if len(x["records_due"]) > 5:
        lines.append("Read the complete local review for all remaining references.")
    lines.append(x["next"])
    return "\n".join(lines)
