"""Operational details for the eight first-use checks. Never issue a CRM or provider write."""
from collections import Counter, defaultdict
from contextlib import closing
import sqlite3

from library import ROOT, rt


def quality(data, result):
    accounts = rt.index(data["tables"]["accounts"])
    groups, amounts, counted = {}, Counter(), set()
    for row in result["records"]:
        if not row["issues"] or row["id"] in counted:
            continue
        values = row["values"]
        ids = sorted(values["duplicate_group"] or [row["id"]])
        rt.require(not counted.intersection(ids), "GROUP_OVERLAP")
        counted.update(ids)
        split = Counter()
        for member in ids:
            account = accounts[member]
            split[account["owner"] or "unassigned"] += account["amount_minor"]
        amounts.update(split)
        groups[ids[0]] = dict(members=ids, owner_minor=dict(split),
                              group_minor=sum(split.values()), first_check=values["first_repair"])
    rt.require(sum(amounts.values()) == result["metrics"]["at_risk_minor"], "REVIEW_BALANCE")
    return dict(groups=list(groups.values()), exposure_by_owner_minor=dict(amounts),
                distinct_rows=len(counted), basis="source rows, each counted once")


def migrate(data, result):
    changes, held, preserved = [], [], []
    for row in result["records"]:
        plan = row["values"]["plan"]
        action = row["values"]["action"]
        if row["issues"] or action == "QUARANTINE":
            held.append(dict(source=row["id"], target=row["values"]["target"], reasons=row["issues"]))
        elif action in ("UPDATE", "CREATE"):
            rt.require(plan is not None, "MISSING_PLAN")
            changes.append(dict(source=row["id"], target=row["values"]["target"],
                                action=action, **plan))
        else:
            preserved.append(row["id"])
    return dict(dry_run=True, proposed=changes, held=held, preserved=preserved)


def recheck(before, current):
    """Rehearse the old plan against the newly controlled target edition."""
    targets = rt.index(current["tables"]["targets"])
    cases = []
    for change in before["proposed"]:
        existing = targets.get(change["target"])
        if existing == change["proposed"]:
            state = "ALREADY_PRESENT"
        elif existing == change["expect"]:
            state = "STILL_PROPOSED"
        else:
            state = "CONCURRENT_EDIT"
        cases.append(dict(source=change["source"], target=change["target"], state=state))
    return cases


def territory(data, result):
    t = data["tables"]
    leads, accounts = rt.index(t["leads"]), rt.index(t["accounts"])
    areas = defaultdict(Counter)
    lost, gained, moved, capacity = [], [], [], {}
    for plan in ("baseline", "proposal"):
        now = data["parameters"]["minute"]
        capacity[plan] = sum(max(0, min(person["slots"],
                              (person["closes"] - max(person["opens"], now)) // person["minutes"])
                              - person["reserved"]) for person in t[plan])
    for row in result["records"]:
        value = row["values"]
        lead = leads[row["id"]]
        account = accounts[lead["account"]]
        team = areas[account["area"]]
        left, right = value["baseline"], value["proposal"]
        if left["status"] == "EXCLUDED":
            team["excluded"] += 1
            continue
        team["eligible"] += 1
        for side in ("baseline", "proposal"):
            assignment = value[side]
            scheduled = assignment["status"] == "PLANNED"
            team[side + "_misses"] += int(not scheduled)
            if scheduled:
                rt.require(lead["arrived"] <= assignment["minute"] <= lead["due"], "SLOT_CLOCK")
                team[side + "_wait_minutes"] += assignment["minute"] - lead["arrived"]
                team[side + "_placed"] += 1
        if left["rep"] != right["rep"]:
            item = dict(lead=lead["id"], before=left["rep"], after=right["rep"],
                        named=account["named"], exposure_minor=lead["value_minor"], reason=right["status"])
            (lost if not right["rep"] else gained if not left["rep"] else moved).append(item)
    return dict(by_area={a: dict(v) for a, v in areas.items()}, displaced=lost, new=gained, moved=moved,
                capacity=capacity, equal_slot_budget=capacity["baseline"] == capacity["proposal"],
                basis="planned starts by deadline in the supplied local service clock")


def campaigns(data, result):
    t = data["tables"]
    opportunities = rt.index(t["opportunities"])
    touches = rt.group(t["touches"], "account")
    reviews, totals, unknown = [], Counter(), 0
    for row in result["records"]:
        deal = opportunities[row["id"]]
        seen, reasons = set(), defaultdict(list)
        for touch in sorted(touches[deal["account"]], key=lambda r: (r["at"], r["id"])):
            age = rt.days(touch["at"], deal["created"])
            reason = ("ineligible" if not touch["eligible"] else "after_creation" if age < 0
                      else "outside_window" if age > data["parameters"]["lookback_days"]
                      else "repeat_campaign" if touch["campaign"] in seen else "counted_campaign")
            if reason == "counted_campaign":
                seen.add(touch["campaign"])
            reasons[reason].append(touch["id"])
        credit = row["values"]["campaign_minor"]
        totals.update(credit)
        rt.require(set(credit) == seen, "CREDIT_MEMBERSHIP")
        missing = deal["amount"] if not seen else 0
        unknown += missing
        reviews.append(dict(opportunity=row["id"], by_campaign_minor=credit, unattributed_minor=missing,
                            why=dict(reasons) or {"no_touch": []}))
    rt.require(sum(totals.values()) + unknown == result["metrics"]["pipeline_minor"], "BALANCE")
    return dict(by_campaign_minor=dict(totals), unattributed_minor=unknown, opportunities=reviews,
                basis="accounting credit only, no causal lift estimate")


def revisions(data, result):
    t, cut = data["tables"], data["parameters"]["cut_min"]
    orders = rt.index(t["orders"])
    changes = rt.group(t["changes"], "conversion")
    rows = []
    for record in result["records"]:
        order = orders[record["id"]]
        late = [dict(change=e["id"], version=e["version"], effective=e["effective_min"],
                     known=e["known_min"], kind=e["kind"])
                for e in sorted(changes[order["id"]], key=lambda x: x["version"])
                if order["freeze_min"] < e["known_min"] <= cut]
        rows.append(dict(order=order["id"], event=order["event"], source=order["source"],
                         freeze=order["freeze_min"], changes_after_freeze=late,
                         issues=record["issues"], **record["values"]))
    return dict(entries=rows, net_minor=result["metrics"]["net_change_minor"],
                basis="preserve frozen edition and trace revisions by knowledge time")


def forecast(data, result):
    windows = rt.index(data["tables"]["windows"])
    segments, withheld = defaultdict(Counter), []
    for row in result["records"]:
        r = windows[row["id"]]
        values = row["values"]
        if not values["scored"]:
            withheld.append(dict(window=r["id"], issues=row["issues"]))
            continue
        key = r["series"]
        rt.require(r["latest_input"] <= r["origin"] < r["end"] <= r["recorded"] <= data["as_of"],
                   "UNMATURED")
        bucket = segments[key]
        bucket["windows"] += 1
        bucket["baseline_absolute_minor"] += abs(r["baseline_minor"] - r["actual_minor"])
        bucket["model_absolute_minor"] += abs(r["estimate_minor"] - r["actual_minor"])
        bucket["actual_minor"] += r["actual_minor"]
    output = {}
    for name, bucket in segments.items():
        n = bucket["windows"]
        output[name] = dict(**bucket, minimum_met=n >= data["parameters"]["min_windows"],
                            baseline_mae_minor=rt.rounded(bucket["baseline_absolute_minor"], n),
                            model_mae_minor=rt.rounded(bucket["model_absolute_minor"], n))
    return dict(by_series=output, withheld=withheld, basis="matched matured windows only")


def grain(data, result):
    sql = (ROOT / "warehouse/fact_review.sql").read_text("utf8")
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
          CREATE TABLE facts(id TEXT PRIMARY KEY, account TEXT, effective TEXT, recorded TEXT,
                             amount_minor INTEGER);
          CREATE TABLE versions(id TEXT PRIMARY KEY, account TEXT, valid_from TEXT, valid_to TEXT,
                                recorded TEXT, area TEXT);
        """)
        db.executemany("INSERT INTO facts VALUES(:id,:account,:effective,:recorded,:amount_minor)",
                       data["tables"]["facts"])
        db.executemany("INSERT INTO versions VALUES(:id,:account,:valid_from,:valid_to,:recorded,:area)",
                       data["tables"]["versions"])
        db.execute("PRAGMA query_only=ON")
        db.row_factory = sqlite3.Row
        rows = [dict(r) for r in db.execute(sql, dict(as_of=data["as_of"]))]
    expected = rt.index(result["records"])
    for row in rows:
        values = expected[row["id"]]["values"]
        rt.require(len(values["versions"]) == row["matches"]
                   and values["joined_minor"] == row["joined_minor"], "SQL_DISAGREES")
    for field in ("inflation_minor", "missing_minor", "source_minor", "joined_minor"):
        rt.require(sum(row[field] for row in rows) == result["metrics"][field], "SQL_BALANCE")
    return dict(sql="AGREES", grain="one row per visible fact", facts=rows)


def delivery(data, result):
    metrics = result["metrics"]
    outbox = rt.index(data["tables"]["outbox"])
    evidence = rt.group(data["tables"]["evidence"], "key")
    holds = []
    for r in result["records"]:
        if not r["issues"]:
            continue
        item, v = outbox[r["id"]], r["values"]
        instructions = {"LOOKUP": "Read the authoritative outcome under the original business key.",
                        "BLOCKED": "Wait for the first unconfirmed offset.",
                        "RETRY": "Recheck idempotency retention and the earliest retry time.",
                        "DEAD_LETTER": "Escalate to the owner. Keep the checkpoint."}
        holds.append(dict(offset=item["offset"], business_key=item["key"], owner=result["owner"],
                          state=v["state"], evidence=[e["id"] for e in evidence[item["key"]]],
                          earliest=v["earliest"], next=instructions.get(v["state"], "Review conflicting evidence.")))
    return dict(checkpoint=metrics["safe_through"], first_unconfirmed=metrics["blocked_at"],
                blocked=sorted(holds, key=lambda x: x["offset"]), retry_authorized=False)


DETAILS = {"data-quality": quality, "crm-migration": migrate, "routing-simulation": territory,
           "campaign-attribution": campaigns, "conversion-revisions": revisions, "forecast-backtest": forecast,
           "warehouse-grain": grain, "event-delivery": delivery}
