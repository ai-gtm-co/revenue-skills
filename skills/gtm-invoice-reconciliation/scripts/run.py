"""Billing schedule reconciliation. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, require, Counter


def evaluate(t, p, cut):
    schedule = index(t["schedule"])
    posted = group(t["postings"], "schedule", schedule)
    rows, under, over, early = [], 0, 0, 0
    for key, line in schedule.items():
        invoices = {r["id"]: r for r in posted[key] if r["kind"] == "invoice"}
        credits = Counter()
        for r in posted[key]:
            require(r["account"] == line["account"] and r["issued"] <= cut, "POSTING_SCOPE")
            parent = r["invoice"]
            if r["kind"] == "credit":
                require(parent in invoices and invoices[parent]["issued"] <= r["issued"], "CREDIT_REFERENCE")
                credits[parent] += r["amount"]
                require(credits[parent] <= invoices[parent]["amount"], "EXCESS_CREDIT")
            else:
                require(parent is None, "INVOICE_REFERENCE")
        billed = sum(v["amount"] for v in invoices.values()) - sum(credits.values())
        future = line["due"] > cut
        expected = 0 if future else line["amount"]
        gap = expected - billed
        issues = []
        if gap > 0:
            issues.append("UNBILLED")
            under += gap
        elif gap < 0 and future:
            issues.append("EARLY")
            early += -gap
        elif gap < 0:
            issues.append("EXCESS")
            over += -gap
        rows.append(finding(key, issues, expected_minor=expected, billed_minor=billed, gap_minor=gap))
    return rows, dict(unbilled_minor=under, excess_minor=over, early_minor=early,
                      net_gap_minor=under-over-early, gross_gap_minor=under+over+early)


OWNER = 'billing operations'
NEXT = 'Reconcile each held schedule line against its invoice and credit references.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
