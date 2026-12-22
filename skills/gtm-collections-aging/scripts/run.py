"""Receivables and unapplied cash. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, require, days, Counter


def evaluate(t, p, cut):
    bills, cash = index(t["invoices"]), index(t["receipts"])
    applied, used = Counter(), Counter()
    for a in t["allocations"]:
        i, r = a["invoice"], a["receipt"]
        require(i in bills and r in cash and bills[i]["account"] == cash[r]["account"], "ALLOCATION_KEY")
        applied[i] += a["amount"]
        used[r] += a["amount"]
    rows, disputed, unused = [], 0, 0
    buckets = dict(current=0, days_1_30=0, days_31_60=0, days_61_90=0, days_91_plus=0)
    for key, bill in bills.items():
        require(bill["issued"] <= min(cut, bill["due"]) and applied[key] <= bill["amount"], "INVOICE")
        amount = bill["amount"] - applied[key]
        age = days(bill["due"], cut)
        bucket = next(k for k, limit in zip(buckets, (0, 30, 60, 90, 10**8)) if age <= limit)
        buckets[bucket] += amount
        flagged = bill["disputed"] and amount > 0
        disputed += amount if flagged else 0
        rows.append(finding("invoice." + key, ["DISPUTE"] if flagged else [], bucket=bucket, open_minor=amount))
    for key, receipt in cash.items():
        require(receipt["received"] <= cut and used[key] <= receipt["amount"], "RECEIPT")
        remainder = receipt["amount"] - used[key]
        unused += remainder
        rows.append(finding("cash." + key, ["UNAPPLIED"] if remainder else [], unapplied_minor=remainder))
    return rows, dict(open_minor=sum(buckets.values()), aging_minor=buckets,
                      unapplied_minor=unused, disputed_minor=disputed)


OWNER = 'receivables operations'
NEXT = 'Review disputed amounts and unapplied receipts with the cash application owner.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
