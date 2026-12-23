"""Compare the expected contribution of acting today and waiting, one currency at a time."""
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP, localcontext
import re

from ops_io import Stop, parse, read, require
from ops_map import units
from seller import money

HEADERS = ("deal_id currency margin_pct win_now_pct win_later_pct cost_now cost_later "
           "wait_days confidence basis").split()


def scale(currency):
    return next((n for n in (2, 0, 3) if units(currency, f"major-{n}")), None)


def figure(value, places=2):
    require(re.fullmatch(r"[0-9]{1,14}(?:\.[0-9]{1,4})?", value), "Use unsigned decimal values without separators.")
    number = Decimal(value)
    require(number.as_tuple().exponent >= -places, "Check the precision of the scenario inputs.")
    return number


def amount(value, places):
    return format(value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP), "f")


def scenario(row, deal):
    currency = row["currency"]
    digits = scale(currency)
    require(digits is not None and currency == deal["currency"], "Scenario currency differs from the deal.")
    margin, now, later = (figure(row[k], 4) / 100 for k in ("margin_pct", "win_now_pct", "win_later_pct"))
    require(max(margin, now, later) <= 1, "Percentages must fall between 0 and 100.")
    cost, deferred = (figure(row[k], digits) for k in ("cost_now", "cost_later"))
    require(row["confidence"] in ("low", "medium", "high") and re.fullmatch(r"[\w.-]{1,96}", row["basis"]),
            "Use low, medium or high confidence and an evidence reference.")
    require(row["wait_days"].isdigit() and 0 < int(row["wait_days"]) <= 365, "Choose a horizon of 1 to 365 days.")
    gross = Decimal(deal["amount_minor"]).scaleb(-digits) * margin
    act, wait = gross * now - cost, gross * later - deferred
    # Reconcile the displayed alternatives at the deal's own precision.
    act, wait = Decimal(amount(act, digits)), Decimal(amount(wait, digits))
    return dict(now=amount(act, digits), later=amount(wait, digits), advantage=amount(act - wait, digits),
                break_even_pp=amount((cost - deferred) * 100 / gross, 2) if gross else None,
                wait_days=int(row["wait_days"]), confidence=row["confidence"], basis=row["basis"],
                inputs={k: row[k] for k in HEADERS[2:7]})


def evaluate(graph, path, owner, slots):
    require(1 <= slots <= 10000, "Choose a positive capacity per currency, up to 10000.")
    deals = graph["records"]["deals"]
    assumptions = {}
    if path:
        headers, rows, _ = parse(read(path))
        require(headers == HEADERS and rows, "Use the scenario template with at least one row.")
        for n, values in enumerate(rows, 2):
            row = dict(zip(headers, values))
            key = row["deal_id"]
            require(key in deals and key not in assumptions, f"Unknown or repeated deal at scenario row {n}.")
            assumptions[key] = (n, row)
    output, pools = [], defaultdict(list)
    for key, deal in sorted(deals.items()):
        if deal["finished"] or owner and deal.get("owner") != owner:
            continue
        item = dict(deal=key, account=deal.get("account_id"), owner=deal.get("owner"),
                    currency=deal.get("currency"), value=money(deal), stage=deal.get("stage"),
                    close=deal.get("close_date"), source=deal["source"], decision="HOLD")
        output.append(item)
        if not item["value"]:
            item["reason"] = "Check deal value and currency."
        elif key not in assumptions:
            item["reason"] = "Supply assumptions for this deal."
        else:
            n, row = assumptions[key]
            try:
                with localcontext() as ctx:
                    ctx.prec = 48
                    item.update(scenario(row, deal))
            except ValueError as exc:
                raise Stop(f"Check probabilities, costs, currency and evidence at scenario row {n}.") from None
            item["assumption_row"] = n
            if graph["issues"] or not deal.get("owner"):
                item["reason"] = "Reconcile coverage and ownership before allocating a slot."
            elif deal.get("contact_restriction") == "true":
                item["reason"] = "Review the contact restriction internally."
            elif deal.get("approval_review"):
                item["reason"] = deal["approval_review"]
            elif max(Decimal(item["now"]), Decimal(item["later"])) <= 0:
                item["reason"] = "Neither alternative has positive expected contribution."
            elif Decimal(item["advantage"]) <= 0:
                item.update(decision="WAIT", reason="Acting now offers no modeled advantage.")
            else:
                pools[deal["currency"]].append(item)
    allocation = []
    for currency, candidates in sorted(pools.items()):
        require(len({r["wait_days"] for r in candidates}) == 1,
                "Use one delay horizon per currency to compare eligible deals.")
        candidates.sort(key=lambda t: (-Decimal(t["advantage"]), t["deal"]))
        chosen = candidates[:slots]
        reserve = candidates[slots:]
        tie = bool(reserve and reserve[0]["advantage"] == chosen[-1]["advantage"])
        for i, item in enumerate(candidates, 1):
            item.update(rank=i, decision="PRIORITIZE" if i <= slots else "RESERVE",
                        reason="Ranked by expected contribution gained from acting now." if i <= slots
                        else "Outside the current review capacity.")
            if reserve and not tie:
                other = reserve[0] if i <= slots else chosen[-1]
                difference = Decimal(item["advantage"]) - Decimal(other["advantage"])
                item.update(alternative=other["deal"], swap_gap=amount(difference, scale(currency)))
            if tie and item["advantage"] == chosen[-1]["advantage"]:
                item.update(decision="HOLD", reason="Equal advantage at the capacity boundary. Resolve the tie.")
        picks = [x for x in chosen if x["decision"] == "PRIORITIZE"]
        allocation.append(dict(currency=currency, used=len(picks), capacity=slots, cutoff_tie=tie,
                               advantage=amount(sum((Decimal(x["advantage"]) for x in picks), Decimal(0)), scale(currency)),
                               next_in_line=reserve[0]["deal"] if reserve and not tie else None))
    return dict(state="HOLD" if graph["issues"] or any(r["decision"] == "HOLD" for r in output) else "REVIEW",
                cut=graph["at"], authority="none", owner=owner, slots_per_currency=slots,
                allocation=allocation, deals=output, basis="Operator assumptions. No causal lift or forecast guarantee.")
