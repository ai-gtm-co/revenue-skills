"""Named review sets, a contract-notice queue and compact findings for the desk."""
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal

from impact import scale
from ops_io import csv_bytes, write

RECIPES = {
    "inbound": ("lead-routing", "approval-graph"),
    "outbound": ("sales-claim-checker", "reply-desk", "delivery-recovery"),
    "forecast": ("weekly-close", "forecast-backtest"),
    "migration": ("revenue-skills", "crm-diff"),
    "renewal": ("renewal",),
}

METRICS = {
    "approval-graph": ("direct", "must_wait", "recheck", "unchanged"),
    "crm-diff": ("issues", "population_issues", "raw_totals_match"),
    "deal-desk": ("minutes_left", "alternatives", "minimum_releases"),
    "delivery-recovery": ("lost_reply", "readback", "submitted_again", "simulated_effects"),
    "forecast-backtest": ("weekly_slots", "selection_changes", "early_difference", "late_difference"),
    "lead-routing": ("total_arrivals", "usable_arrivals", "affected_arrivals", "longest_gap_ms"),
    "reply-desk": ("threads", "held", "known_stop_contacts", "overdue", "stop_coverage"),
    "revenue-skills": ("distinct_affected", "duplicate_groups", "total_issue_flags"),
    "sales-claim-checker": ("drafts", "multiple_claims", "next_action", "ticks_until_expiry"),
    "weekly-close": ("open_items",),
    "renewal": ("accounts", "missing_terms", "missing_owner", "past_notice", "due_soon", "at_risk"),
}


def findings(tool, facts):
    result = {key.replace("_", " ").capitalize(): str(facts[key]) for key in METRICS[tool] if key in facts}

    def amount(label, currency, value):
        digits = scale(currency)
        if digits is not None and type(value) is int:
            result[label] = f"{currency} {Decimal(value).scaleb(-digits):,.{digits}f}"

    if tool == "weekly-close":
        for code, value in sorted(facts.get("open_minor", {}).items()):
            amount("Unresolved " + code, code, value)
    if tool == "revenue-skills" and facts.get("currency"):
        amount("Exposure", facts["currency"], facts.get("exposed_minor"))
    if tool == "deal-desk" and facts.get("unit") == "USD-cent":
        amount("Cost of commitments", "USD", facts.get("cost_of_commitments"))
    return result


def renewals(graph):
    today = date.fromisoformat(graph["at"][:10])
    rows, counts = [], Counter()
    accounts = graph["records"]["accounts"]
    for key, row in accounts.items():
        renewal, days = row.get("renewal_date"), row.get("notice_days")
        cutoff = None
        if renewal and days is not None:
            try:
                cutoff = date.fromisoformat(renewal) - timedelta(days=int(days))
            except (OverflowError, ValueError):
                pass
        issues = []
        if not row.get("owner"):
            issues.append("missing_owner")
        if cutoff is None:
            issues.append("missing_terms")
        elif cutoff < today:
            issues.append("past_notice")
        elif cutoff <= today + timedelta(days=30):
            issues.append("due_soon")
        if row.get("risk") == "true":
            issues.append("at_risk")
        counts.update(issues)
        action = ("Verify owner and signed terms" if "missing_owner" in issues or cutoff is None else
                  "Check amendment and notice evidence" if "past_notice" in issues else
                  "Assign a recovery review" if "at_risk" in issues else
                  "Prepare renewal review" if issues else "Monitor")
        rows.append([key, row.get("owner", ""), renewal or "", days or "", cutoff.isoformat() if cutoff else "",
                     " ".join(issues), action, row["source"]["file"], row["source"]["row"]])
    rows.sort(key=lambda x: (not x[5], x[4], x[0]))
    state = "UNVERIFIED" if not rows or counts["missing_terms"] or counts["missing_owner"] else (
        "HOLD" if counts else "REVIEW")
    facts = {k: counts[k] for k in METRICS["renewal"]}
    facts["accounts"] = len(rows)
    receipt = dict(state=state, authority="none", external_actions=0, decision=dict(facts=facts))
    result = dict(state=state, owner="Renewal owner", reason="Contract notice review", receipt=receipt,
                  next="Check notice dates in renewals.csv against signed terms." if rows else
                       "Supply an accounts export with renewal dates, notice days and owners.")
    return result, rows


def write_queue(folder, rows):
    columns = ["account_id", "owner", "renewal_date", "notice_days", "notice_by", "flags", "next", "file", "row"]
    write(folder / "renewals.csv", csv_bytes(columns, rows))
