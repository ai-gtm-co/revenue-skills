"""Compare two editions of a single cut. Examine all subsets of four evidence packets."""
import argparse
from fractions import Fraction
import json
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk
from library import rt

# Changes outside these fields require a new review. Keep inclusion, control assignment,
# economic basis, suppression, dispute and incident identities fixed across editions.
REVISIONS = {
    "receipt-lag": {"requests": "verified"},
    "business-clock": {"cases": "verified"},
    "owner-acceptance": {"offers": "verified"},
    "deadline-queue": {"jobs": "effort_min"},
    "conversion-receipts": {"callbacks": "amount_minor"},
    "touch-window": {"touches": "verified"},
    "conversion-revisions": {"changes": "verified"},
    "report-reopening": {"reports": "verified"},
    "crm-vintage": {"history": "verified"},
    "rate-vintage": {"rates": "verified"},
    "forecast-inclusion": {"lines": "verified"},
    "hindsight-check": {"reports": "verified"},
    "shipment-grain": {"allocations": "verified"},
    "settlement-links": {"ledger": "verified"},
    "queue-bridge": {"weeks": "verified"},
    "feed-closure": {"feeds": "verified"},
    "site-resolution": {"targets": "site"},
    "source-refresh": {"reads": "current_body result"},
    "signal-lineage": {"reports": "verified"},
    "research-queue": {"jobs": "minutes"},
    "feature-scope": {"releases": "verified"},
    "claim-math": {"measures": "unit"},
    "localization-parity": {"copies": "qualifier"},
    "content-lineage": {"uses": "revision"},
    "edition-selection": {"editions": "confirmed"},
    "quote-anchor": {"anchors": "start"},
    "reader-access": {"grants": "verified"},
    "answer-reuse": {"drafts": "confirmed"},
    "reference-rights": {"grants": "verified"},
    "outcome-basis": {"outcomes": "verified"},
    "reference-fit": {"candidates": "screened"},
    "advocate-load": {"advocates": "verified"},
    "demo-fit": {"slots": "start_min"},
    "slot-obligations": {"attempts": "receipt_revision status"},
    "demo-margin": {"routes": "valid_until"},
    "specialist-matching": {"routes": "prior_revision"},
    "flight-window": {"flights": "until"},
    "creative-clearance": {"approvals": "revision"},
    "audience-pressure": {"members": "valid_until"},
    "campaign-portfolio": {"packages": "confirmed"},
    "concession-policy": {"offers": "phase"},
    "renewal-uplift": {"renewals": "valid_until"},
    "renewal-exposure": {"forecast": "expiring_minor"},
    "retention-portfolio": {"offers": "confirmed"},
    "response-window": {"windows": "checked_min"},
    "purpose-permission": {"grants": "verified"},
    "clarification-value": {"cases": "silence"},
    "reply-evidence": {"outcomes": "reviewed_revision"},
    "effort-budget": {"jobs": "status touch_s wait_minutes"},
    "staffing-queue": {"shifts": "start_min end_min"},
    "rework-drivers": {"tickets": "open", "repairs": "confirmed"},
    "automation-payback": {"lanes": "repair_s verified"},
    "audience-transition": {"members": "fit synced"},
    "journey-collision": {"steps": "permission priority"},
    "holdout-integrity": {"assignments": "complete", "links": "confirmed", "events": "kind"},
    "campaign-margin": {"outcomes": "final_day gross_minor refund_minor service_minor"},
    "contract-ramp": {"subscriptions": "billed_minor"},
    "service-credits": {"subscriptions": "complete credit_minor"},
    "payment-recovery": {"invoices": "credit_minor invoiced_minor", "attempts": "result"},
    "cohort-payback": {"months": "complete"},
    "schema-impact": {"fields": "new_nullable new_type new_unit"},
    "partition-health": {"cuts": "loaded unique_valid null_keys"},
    "late-arrivals": {"partitions": "loaded_refunds_minor loaded_sales_minor"},
    "backfill-budget": {"jobs": "expected_revision receipt", "parameters": "budget window_min"},
}


def differences(names, original, revised):
    changes = {}
    for name in names:
        a, b = original[name], revised[name]
        rt.require(all(a[k] == b[k] for k in ("scope", "as_of", "currency")), "DIFFERENT_CUT")
        changes[name] = {}
        for key in ["parameters", *a["tables"]]:
            if key == "parameters":
                left, right = ({None: row[key]} for row in (a, b))
            else:
                left, right = (rt.index(row["tables"][key]) for row in (a, b))
            rt.require(left.keys() == right.keys(), "CHANGED_POPULATION")
            columns = REVISIONS[name].get(key, "").split()
            edits = [[k for k in row if row[k] != right[i][k]] for i, row in left.items()]
            fields = sorted({k for edit in edits for k in edit})
            rt.require(set(fields) <= set(columns), "CHANGED_BASIS")
            if fields:
                changes[name][key] = dict(fields=fields, rows=sum(bool(r) for r in edits))
    return changes


def smallest(names, series, condition):
    """Fewest changed input packets from the original. Keep every tie, including zero."""
    accepted = [mask for mask, v in enumerate(series) if v and condition(v)]
    if not accepted:
        return []
    count = min(i.bit_count() for i in accepted)
    return [[k for i, k in enumerate(names) if mask & (1 << i)]
            for mask in accepted if mask.bit_count() == count]


def decompose(names, series, key):
    """Average adjacent differences over every packet order. Never impute a withheld value."""
    values = [None if not item else item["metrics"][key] for item in series]
    if not all(type(q) is int for q in values):
        return dict(available=False, unavailable_cuts=values.count(None))
    n = len(names)
    shares = {}
    for i, name in enumerate(names):
        bit = 1 << i
        # A predecessor set of size j occurs in j! (n-1-j)! orders out of n!.
        shares[name] = sum(Fraction(values[mask | bit] - start, n * comb(n-1, mask.bit_count()))
                           for mask, start in enumerate(values) if not mask & bit)
    change = values[-1] - values[0]
    rt.require(sum(shares.values()) == change, "CHANGE_MISMATCH")
    return dict(available=True, change=change, by_packet={k: str(v) for k, v in shares.items()})


def examine(name, original, revised, record=None, warehouse=None):
    names = desk.DESKS[name]
    ends = [desk.review(name, case) for case in (original, revised)]
    rt.require(all(r["population"] == "CHECKED" for r in ends), "UNVERIFIED_EDITION")
    changes = differences(names, original, revised)
    delta = desk.compare(*ends)
    series, rejected = [], []
    for mask in range(1 << len(names)):
        inputs = {k: (revised if mask & (1 << i) else original)[k] for i, k in enumerate(names)}
        row = desk.review(name, inputs)
        if row["population"] != "CHECKED":
            rejected.append(dict(revised=[k for k in names if inputs[k] is revised[k]], reason=row["reason"]))
            series.append(None)
            continue
        row["by_id"] = rt.index(row.pop("trace"))
        series.append(row)
    first, last = series[0], series[-1]
    ids = desk.shared(first["by_id"], last["by_id"])
    rt.require(record is None or record in ids, "UNKNOWN_RECORD")
    records = []
    for key in [record] if record else ids:
        before, after = [r["by_id"][key] for r in (first, last)]
        clear = smallest(names, series, lambda r: not r["by_id"][key]["hold"])
        actions = sorted({r["by_id"][key]["action"] for r in series if r})
        records.append(dict(id=key, original=before["action"], revised=after["action"],
                            held_before=before["hold"], held_after=after["hold"],
                            reasons_remaining=after["reasons"], actions_seen=actions,
                            fewest_to_clear_record=clear))
    result = dict(schema="evidence-comparison/1", desk=name, as_of=first["as_of"], currency=first["currency"],
                  authority="none", external_actions=0, causal=False, original=first["state"], revised=last["state"],
                  matched=delta["matched"], changed_fields=changes, combinations=len(series), rejected=rejected,
                  fewest_to_review_batch=smallest(names, series, lambda r: r["state"] == "REVIEW"),
                  metrics=delta["metrics"], explanation={k: decompose(names, series, k) for k in first["metrics"]},
                  records=records)
    if warehouse is not None:
        from review_store import store
        result["store"] = store(warehouse, ends[1], ends[0])
    return result


def memo(report):
    def label(paths):
        return " OR ".join(" + ".join(path) or "already clear" for path in paths) or "no supported set"
    lines = [f'{report["desk"]} | {report["as_of"]} | {report["original"]} -> {report["revised"]}',
             f'{report["combinations"]} combinations | {len(report["rejected"])} incompatible',
             "Whole review | " + label(report["fewest_to_review_batch"])]
    for row in report["records"]:
        lines.append(f'{row["id"]} | {row["original"]} -> {row["revised"]} | '
                     + label(row["fewest_to_clear_record"]))
    for key, change in report["explanation"].items():
        if change["available"] and change["change"]:
            shares = ", ".join(k+" "+v for k, v in change["by_packet"].items() if v != "0")
            lines.append(f'{key} | {change["change"]:+} | {shares}')
        elif not change["available"]:
            lines.append(key+" | withheld in one or more combinations")
    return "\n".join(lines + ["A clear record may still be suppressed, disputed or in a holdout.",
                              "Descriptive only. A corrected input needs independent proof. No action taken."])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("desk", choices=desk.DESKS)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--demo", action="store_true")
    inputs.add_argument("--folders", nargs=2, type=Path, metavar=("ORIGINAL", "REVISED"),
                        help="Two editions with tables and registers underneath each")
    parser.add_argument("--record", help="Show one trace after comparing the complete population")
    parser.add_argument("--memo", action="store_true")
    parser.add_argument("--warehouse", type=Path, help="Save both actual editions in a new SQLite file")
    args = parser.parse_args()
    if args.record and args.warehouse:
        parser.error("A database includes every row. Omit --record to export.")
    try:
        if args.demo:
            cases = [desk.demo(args.desk, rev) for rev in ([], desk.DESKS[args.desk])]
        else:
            cases = [desk.read(args.desk, base/"tables", base/"registers") for base in args.folders]
        report = examine(args.desk, *cases, args.record, args.warehouse)
        print(memo(report) if args.memo else json.dumps(report, indent=2, sort_keys=True))
    except rt.Hold as stop:
        parser.error("Comparison withheld | " + str(stop))
    except (KeyError, OSError, TypeError, ValueError, RecursionError):
        parser.error("Review both editions, their source controls and any new output path.")


if __name__ == "__main__":
    main()
