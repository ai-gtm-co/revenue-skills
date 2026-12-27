"""Campaign credit reconciliation. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, group, require, allocate, days


def evaluate(t, p, cut):
    require(all(e["at"] <= cut for e in t["touches"]), "FUTURE_TOUCH")
    touches = group(t["touches"], "account")
    rows, balance, missing, assigned = [], 0, 0, 0
    for deal in t["opportunities"]:
        require(deal["created"] <= cut, "FUTURE_OPPORTUNITY")
        campaigns = {e["campaign"] for e in touches[deal["account"]]
                     if e["eligible"] and 0 <= days(e["at"], deal["created"]) <= p["lookback_days"]}
        amount = deal["amount"]
        credit = allocate(amount, dict.fromkeys(sorted(campaigns), 1)) if campaigns else {}
        assigned += sum(credit.values())
        if not campaigns:
            missing += amount
        balance += amount
        rows.append(finding(deal["id"], [] if campaigns else ["NO_ELIGIBLE_TOUCH"],
                            amount_minor=amount, campaign_minor=credit))
    require(balance == assigned + missing, "CREDIT_IMBALANCE")
    return rows, dict(pipeline_minor=balance, allocated_minor=assigned,
                      unattributed_minor=missing, residual_minor=balance - assigned - missing)


OWNER = 'marketing operations'
NEXT = 'Trace unattributed opportunities to their account and event timestamps before considering a model change.'


if __name__ == "__main__":
    from agent import detail_main
    raise SystemExit(detail_main())
