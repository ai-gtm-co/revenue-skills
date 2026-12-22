"""Check whether contribution still covers acquisition after refunds."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, group, index, main, require

OWNER = "revenue finance"
NEXT = "Reconcile each original age, including later refunds and explicit zero periods."


def evaluate(t, p, cut):
    cohorts = index(t["cohorts"])
    flows = group(t["months"], "cohort", cohorts)
    rows = []
    excluded = gap = included = reversed_count = open_count = 0
    for key, r in cohorts.items():
        months = sorted(flows[key], key=lambda x: x["age"])
        issues = []
        if [m["age"] for m in months] != list(range(1, r["closed_months"]+1)):
            issues.append("MISSING_OR_DUPLICATE_MONTH")
        if any(not m["complete"] for m in months):
            issues.append("PARTIAL_MONTH")
        balances = []
        first = stable = common = None
        if not issues:
            value = -r["acquisition_minor"]
            for m in months:
                value += m["receipts_minor"]-m["refund_minor"]-m["variable_minor"]
                balances.append(value)
                if value >= 0:
                    first = first or m["age"]
                    stable = stable or m["age"]
                else:
                    stable = None
            reversed_count += first is not None and first != stable
            open_count += stable is None
            if len(months) >= p["comparison_month"]:
                common = balances[p["comparison_month"]-1]
                included += r["entrants"]
                gap += max(0, -common)
            else:
                issues.append("TOO_YOUNG")
        if issues:
            excluded += r["entrants"]
        rows.append(finding(key, issues, first_crossing=first, sustained_through_cut=stable,
                            balance_by_month_minor=balances, common_balance_minor=common))
    return rows, dict(excluded_entrants=excluded, included_entrants=included,
                      common_gap_minor=gap if included else None, reversed=reversed_count, unrecovered=open_count)


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
