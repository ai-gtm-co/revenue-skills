"""Coverage evidence for a local preview. A matching report is never a sign-off."""
from collections import Counter
from decimal import Decimal
import re

from export_receipt import reconcile, token
from ops_io import decode, read, require


def scale(code):
    from ops_map import units
    return next((n for n in (2, 0, 3) if units(code, f"major-{n}")), None)


def display(totals):
    """Format currency in ordinary major units, independently for each currency."""
    return {k: f"{Decimal(n).scaleb(-scale(k)):,.{scale(k)}f}" for k, n in sorted(totals.items())}


def control(path, scope, cut, count, totals, unknown, ids):
    if not path:
        return {"state": "NO_CONTROL"}
    doc = decode(read(path))
    require(scope and doc.get("schema") == "report-counts/1" and isinstance(doc["totals"], dict)
            and type(doc["rows"]) is int and doc["rows"] >= 0
            and all(type(doc[k]) is int and doc[k] > 0 for k in ("expected_pages", "received_pages")),
            "Use report-counts/1 with a scope, page counts, row count and currency totals.")
    reasons = []
    if doc["scope"] != scope or doc["as_of"] != cut:
        reasons.append("scope_or_date")
    if doc.get("basis") != "separate_report":
        reasons.append("control_origin")
    if doc["expected_pages"] != doc["received_pages"]:
        reasons.append("page_count")
    if count != doc["rows"]:
        reasons.append("row_count")
    expected = {}
    for code, value in doc["totals"].items():
        digits = scale(code)
        require(re.fullmatch("[A-Z]{3}", code) and digits is not None and type(value) is str
                and re.fullmatch(r"[0-9]{1,22}" + (rf"(?:\.[0-9]{{1,{digits}}})?" if digits else ""), value),
                "Use plain decimal amounts in major currency units without separators.")
        expected[code] = int(Decimal(value).scaleb(digits))
    if unknown or expected != dict(totals):
        reasons.append("currency_totals")
    identity = "UNCHECKED"
    if "deal_ids" in doc:
        roster = doc["deal_ids"]
        require(isinstance(roster, list) and all(map(token, roster)), "Use an array of exact deal ID strings.")
        counts, details = reconcile(roster, ids)
        if counts["blank"] or any(details.values()):
            reasons.append("deal_ids")
            identity = "MISMATCH"
        else:
            identity = "MATCH"
    result = dict(state="MISMATCH" if reasons else "COUNTS_AND_AMOUNTS_MATCH", reasons=reasons,
                  independence="OPERATOR_ATTESTED" if "control_origin" not in reasons else "UNVERIFIED",
                  identity=identity)
    if identity != "UNCHECKED":
        result["counts"] = counts
    return result


class Coverage:
    def __init__(self):
        self.counts = Counter()
        self.amounts = {"open": Counter(), "closed": Counter(), "excluded": Counter()}
        self.unknown = 0
        self.duplicates = 0

    def observe(self, values, outcome, errors):
        amount = values.get("amount_minor", "")
        currency = values.get("currency")
        valid = (currency and scale(currency) is not None and amount.isascii() and amount.isdigit()
                 and len(amount) <= 19 and "check_currency" not in errors)
        if not valid:
            self.unknown += 1
        if "duplicate_id" in errors:
            self.duplicates += 1
        group = "excluded" if errors or not valid else "open" if outcome == "open" else "closed"
        self.counts[group] += 1
        if valid:
            self.amounts[group][currency] += int(amount)
        return group

    def report(self, control_path, scope, cut, ids):
        total = sum(self.counts.values())
        gross = Counter()
        for amounts in self.amounts.values():
            gross.update(amounts)
        return dict(open_rows=self.counts["open"], closed_rows=self.counts["closed"],
                    excluded_rows=self.counts["excluded"], duplicate_rows=self.duplicates,
                    excluded_percent=round(100 * self.counts["excluded"] / total, 2),
                    unknown_amount_rows=self.unknown,
                    row_amounts={key: display(value) for key, value in self.amounts.items()},
                    basis="Row amounts include duplicate rows in excluded. Unknown amounts are omitted.",
                    control=control(control_path, scope, cut, total, gross, self.unknown, ids),
                    signoff=False)
