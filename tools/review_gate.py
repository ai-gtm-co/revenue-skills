"""Accept only complete, local marketing REVIEW receipts for human inspection."""
import argparse
from datetime import date
import json
import sys

SKILLS = ("gtm-creative-clearance", "gtm-campaign-attribution")
LIMIT = 8 * 1024 * 1024


def unique(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("Duplicate field")
    return value


def reject(_):
    raise ValueError("Unsupported number")


def ready(raw, *, skill, exit_code, as_of, review_date):
    """Validate raw stdout from one trusted, completed command. Never grant authority."""
    try:
        if (skill not in SKILLS or type(exit_code) is not int or exit_code != 0 or len(raw) > LIMIT
                or date.fromisoformat(as_of).isoformat() != as_of
                or date.fromisoformat(review_date).isoformat() != review_date or review_date < as_of):
            return False
        outer = json.loads(raw, object_pairs_hook=unique, parse_constant=reject, parse_float=reject)
        if outer["mode"] != "local" or outer["authority"] != "none":
            return False
        if outer.get("version") == "gtm.review/1":
            if set(outer) != {"version", "mode", "authority", "result"}:
                return False
            result = outer["result"]
            schema, count = "revenue-check/1", "total"
        else:
            if {"version", "result", "total"} & outer.keys():
                return False
            result = outer
            schema, count = "agent-review/1", "checked"
        if ({"exceptions", "next_offset", "page", "decision", "result", "version"} & result.keys()
                or result["schema"] != schema or result["skill"] != skill or result["authority"] != "none"
                or type(result["external_actions"]) is not int or result["external_actions"] != 0
                or result["state"] != "REVIEW" or result["population"] != "CHECKED" or result["issues"] != {}
                or result["as_of"] != as_of or result["review_date"] != review_date
                or date.fromisoformat(result["valid_through"]).isoformat() != result["valid_through"]
                or result["valid_through"] < review_date or {"error", "differences"} & result.keys()):
            return False
        total = result[count]
        if (any(type(result[k]) is not int for k in (count, "held", "reviewable"))
                or not 1 <= total <= 5000 or result["held"] != 0 or result["reviewable"] != total):
            return False
        # Agent automation uses aggregate stdout only. Never clear a sample page.
        if schema == "agent-review/1" and "records" in result:
            return False
        if schema == "revenue-check/1" and ({"mode", "checked"} & result.keys()
                                            or ("scope" in result) != ("records" in result)):
            return False
        if "records" in result:
            rows = result["records"]
            if (type(rows) is not list or len(rows) != total or len({r["id"] for r in rows}) != total
                    or any(r["issues"] != [] or type(r["id"]) is not str or not r["id"] for r in rows)):
                return False
        metrics = result["metrics"]
        if type(metrics) is not dict or any(type(n) is not int or n < 0 for n in metrics.values()):
            return False
        if skill == "gtm-creative-clearance":
            return (metrics == dict(blocked=0, mismatched=0, covered=total)
                    and all(r["values"]["covered"] is True and r["values"]["uncovered"] == []
                            and r["values"]["changed"] == [] for r in result.get("records", [])))
        fields = {"residual_minor", "unattributed_minor", "allocated_minor"}
        if schema == "revenue-check/1":
            fields.add("pipeline_minor")
            if "records" in result:
                amounts = []
                for row in result["records"]:
                    values = row["values"]
                    amount, shares = values["amount_minor"], values["campaign_minor"]
                    if (type(amount) is not int or amount < 0 or not shares
                            or any(type(n) is not int or n < 0 for n in shares.values())
                            or sum(shares.values()) != amount):
                        return False
                    amounts.append(amount)
                if sum(amounts) != metrics["pipeline_minor"]:
                    return False
        return (set(metrics) == fields and result["timing"] == "event dates only" and metrics["residual_minor"] == 0
                and metrics["unattributed_minor"] == 0 and metrics["allocated_minor"] >= 0
                and (schema == "agent-review/1" or metrics["pipeline_minor"] == metrics["allocated_minor"]))
    except (KeyError, ValueError, TypeError, AttributeError, RecursionError, OverflowError):
        return False


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--skill", choices=SKILLS, required=True)
    cli.add_argument("--exit-code", type=int, required=True)
    cli.add_argument("--as-of", required=True)
    cli.add_argument("--review-date", required=True)
    args = cli.parse_args()
    good = ready(sys.stdin.buffer.read(LIMIT + 1), **vars(args))
    print(json.dumps(dict(schema="marketing-gate/1", state="REVIEW" if good else "STOP",
                          authority="none", external_actions=0)))
    return 0 if good else 4


if __name__ == "__main__":
    raise SystemExit(main())
