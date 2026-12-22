"""Give supported local review reports one fail-closed status for downstream jobs."""
import argparse
import json
import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from library import rt

EXITS = {"REVIEW": 0, "HOLD": 3, "UNVERIFIED": 4, "UNAVAILABLE": 5, "INVALID": 2}


def pin(value):
    return type(value) is str and re.fullmatch("[a-f0-9]{64}", value) is not None


def classify(data):
    rt.require(type(data) is dict, "DOCUMENT")
    if data.get("state") in {"UNAVAILABLE", "UNVERIFIED", "INVALID"} and (
            "error" in data or "reason" in data) and data.get("external_actions", 0) == 0:
        return data["state"]
    if data.get("version") == "gtm.review/1":
        rt.require(data.get("authority") == "none", "AUTHORITY")
        data = data["result"]
    schema = data["schema"]
    if schema == "comparison/1":
        rt.require(data["status"] in ("CLEAN", "REVIEW") and isinstance(data["review"], list)
                   and isinstance(data["population_issues"], list) and type(data["blind_pass"]) is bool
                   and isinstance(data["totals_cents"], dict) and pin(data["snapshot"]), "COMPARISON")
        rt.require(all(x["residual"] == 0 and x["raw"] == x["eligible"] + x["held"]
                       for x in data["totals_cents"].values()), "BALANCE")
        return "HOLD" if data["status"] == "REVIEW" or data["review"] or data["population_issues"] or not data["blind_pass"] else "REVIEW"
    rt.require(data["authority"] == "none" and type(data["external_actions"]) is int
               and data["external_actions"] == 0 and data["state"] in ("REVIEW", "HOLD", "UNVERIFIED"),
               "NO_AUTHORITY")
    if schema in ("revenue-check/1", "operating-review/1", "linked-review/1"):
        if data["population"] == "UNVERIFIED":
            return "UNVERIFIED"
        rt.require(data["population"] == "CHECKED" and type(data["metrics"]) is dict, "POPULATION")
        if schema == "revenue-check/1":
            rt.require(type(data["held"]) is int and type(data["total"]) is int
                       and 0 <= data["held"] <= data["total"] and
                       data["total"] == data["held"] + data["reviewable"], "TALLY")
            if data["held"] or data["issues"]:
                return "HOLD"
        elif schema == "operating-review/1":
            if data["records_due"] or data["issues"]:
                return "HOLD"
        elif data["held_checks"] or data["linked_exceptions"]:
            return "HOLD"
    elif schema == "prepared-case/1":
        rt.require(data["output_created"] is True and data["independent_roster"] == "CHECKED"
                   and pin(data["snapshot"]) and isinstance(data["totals_cents"], dict)
                   and all(row["raw"] == row["eligible"] + row["held"] for row in data["totals_cents"].values()),
                   "PREPARED_CASE")
        if data["population_issues"] or data["issues"] or any(x["held"] for x in data["totals_cents"].values()):
            return "HOLD"
    elif schema == "weekly-close/2":
        rt.require(data["sql"] == "AGREES" and pin(data["fingerprint"])
                   and data["by_currency"] and isinstance(data["open"], list)
                   and all(v["residual"] == 0 for v in data["by_currency"].values()), "BALANCE")
        if data["open"]:
            return "HOLD"
    elif schema == "bridge-handoff/1":
        rt.require(pin(data["normalized_digest"]) and pin(data["map_digest"])
                   and data["unit"] == "hundredths" and data["bridge"] and isinstance(data["queue"], list)
                   and all(v["residual"] == 0 for v in data["bridge"].values()), "BALANCE")
        if data["queue"]:
            return "HOLD"
    elif schema == "branch-queue/1":
        rt.require(pin(data["snapshot"]) and type(data["items"]) is list and
                   data["admission"] in ("READY_FOR_REVIEW", "SITE_DISPUTE")
                   and type(data["grant_revision"]) is int and data["grant_revision"] > 0
                   and data["operator"] and data["as_of"], "QUEUE")
        if data["admission"] != "READY_FOR_REVIEW" or any(x["state"] != "ELIGIBLE" for x in data["items"]):
            return "HOLD"
    elif schema == "delivery-readback/1":
        rt.require(pin(data["snapshot"]) and data["event"] and data["reference"]
                   and type(data["local_effects"]) is int and data["local_effects"] in (0, 1)
                   and data["outcome"] in ("UNKNOWN", "REFUSED", "DISPUTED", "CONFIRMED"), "RECEIPT")
        if data["outcome"] != "CONFIRMED" or not data["provider_receipt"] or data["local_effects"] != 1:
            return "HOLD"
    else:
        raise ValueError("UNSUPPORTED")
    return data["state"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("report", nargs="?", type=Path, help="Read UTF-8 JSON from stdin if omitted")
    args = p.parse_args()
    try:
        if args.report:
            with args.report.open("rb") as f:
                raw = f.read(64*1024**2+1)
        else:
            raw = sys.stdin.buffer.read(64*1024**2+1)
        rt.require(len(raw) <= 64*1024**2, "SIZE")
        state = classify(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=rt.pairs, parse_constant=rt.invalid))
    except OSError:
        state = "UNAVAILABLE"
    except (ValueError, RecursionError, OverflowError, AttributeError, KeyError, TypeError):
        state = "INVALID"
    print(json.dumps(dict(schema="process-result/1", state=state, code=EXITS[state],
                          authority="none", external_actions=0, authorized=False)))
    return EXITS[state]


if __name__ == "__main__":
    raise SystemExit(main())
