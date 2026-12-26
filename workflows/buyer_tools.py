"""Offline adapters for the locked Reply Desk and Sales Claim Checker implementations."""
import csv
from datetime import datetime, timedelta
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import connect
from route_evidence import digest, pin
from setup_routes import runtime
from workflows.buyer_evidence import FIELDS, OFFLINE, exact, token
from workflows.ops_io import csv_bytes, decode, read, require, write

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ("reply-desk", "sales-claim-checker")
UNITS = ["seat", "seats", "license", "licenses"]
BATCH = """
import {readFileSync} from 'node:fs'
import {extract} from './reply-evidence.mjs'
const {texts,units} = JSON.parse(readFileSync(0,'utf8'))
console.log(JSON.stringify(texts.map(text=>extract(text,units))))
"""


def versions(base):
    lock = decode(read(ROOT / "tools/routes.lock.json"))
    runtime(TOOLS, lock)
    return pin(base, ROOT, TOOLS, connect.MODULES)


def run(folder, command, payload=None):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("NODE_")}
    proc = subprocess.run(command, cwd=folder, input=payload or b"", capture_output=True,
                          timeout=30, env=env)
    require(proc.returncode in (0, 3), "Check the pinned local tools and supported reply size.")
    return decode(proc.stdout)


def extract(base, messages):
    data = dict(texts=[m["text"] for m in messages], units=[dict(field="seats", unit=u) for u in UNITS])
    return run(connect.checkout(base, "reply-desk"), [shutil.which("node"), "--input-type=module", "-e", BATCH],
               json.dumps(data).encode())


def decisions(item, reviewer, choices):
    return dict(schema="buyer-decisions/1", proposal_sha256=digest(item), reviewer=reviewer, fields=choices)


def accepted(item, fields, review):
    if review is None:
        return {}
    exact(review, "schema proposal_sha256 reviewer fields")
    exact(review["fields"], "seats sso quote")
    require(review["schema"] == "buyer-decisions/1" and token(review["reviewer"])
            and review["proposal_sha256"] == digest(item), "Decisions require the exact current proposal.")
    result = {}
    for k, action in review["fields"].items():
        require(action == "withhold" or (action == "accept" and fields[k]["value"] is not None),
                "Only accept a verified value. Withhold every abstention.")
        if action == "accept":
            result[k] = fields[k]
    return result


def template(folder, name, **updates):
    rows = list(csv.DictReader(io.StringIO(read(folder / name).decode())))
    row, = rows
    require(updates.keys() <= row.keys(), "Check the pinned example columns.")
    row.update(updates)
    return csv_bytes(row.keys(), [row.values()])


def receipt(base, folder, case, selected, reviewer, stop):
    """Confirm only exact matches to the reviewed fields in the untouched latest message."""
    tool = connect.checkout(base, "reply-desk")
    example = tool / "example/reply"
    msg, at = case["messages"][-1], case["as_of"]
    first = datetime.fromisoformat(at) - timedelta(seconds=1)
    write(folder / "source.csv", template(example, "source.csv", case_id=case["case_id"],
          first_cut=first.strftime("%Y-%m-%dT%H:%M:%SZ"), as_of=at, sha256=digest(msg["text"].encode()),
          **{k: msg[k] for k in ("source", "edition", "occurred_at", "received_at", "expires_at")}))
    write(folder / "cases.csv", template(example, "cases.csv", case_id=case["case_id"], block=stop))
    write(folder / "plans.csv", read(example / "plans.csv"))
    write(folder / "fields.csv", csv_bytes(["field", "unit"], [["seats", unit] for unit in UNITS]))
    write(folder / "message.txt", msg["text"].encode())
    command = [shutil.which("node"), "reply-evidence.mjs", str(folder)]
    result = run(tool, command)
    if result["issues"] != ["CONFIRMATION_REQUIRED"] or result["stop"] != stop:
        return None
    found, rows = set(), []
    for row in result["findings"]:
        if row["superseded"]:
            continue
        key = row["field"]
        if key == "intent" and row["value"] == "stop_campaign" and stop == "marketing":
            pass  # Carry a source restriction. There is no opt-in candidate.
        else:
            if key == "intent":
                key = "quote"
            if key not in selected or key in found:
                return None
            field = selected[key]
            expected = dict(seats=str(field["value"]), sso="yes" if field["value"] else "no", quote="quote")[key]
            if row["value"] != expected or any(field["span"][k] != v for k, v in row["span"].items()):
                return None
            found.add(key)
        rows.append([result["basis"], reviewer, at, row["id"], "confirm"])
    if found != set(FIELDS):
        return None
    confirmation = folder / "confirmation.csv"
    write(confirmation, csv_bytes(["basis", "reviewer", "at", "candidate", "decision"], rows))
    checked = run(tool, [*command, "--confirm", str(confirmation)])
    if checked["state"] != "REVIEW" or checked["issues"] or checked["stop"] != stop:
        return None
    write(folder / "receipt.json", checked)
    return checked


def claims(base, case, selected, review, stop):
    """Rebuild every claim review. No saved reports or caller-supplied desk receipts are trusted."""
    tool = connect.checkout(base, "sales-claim-checker")
    latest, at = case["messages"][-1], case["as_of"]
    current = digest([case["case_id"], case["messages"]])
    reports = []
    if not case["drafts"]:
        return reports
    with TemporaryDirectory(prefix="buyer-review-") as tmp:
        folder = Path(tmp).resolve()
        checked = None
        if selected.keys() == set(FIELDS) and stop in ("clear", "marketing"):
            checked = receipt(base, folder, case, selected, review["reviewer"], stop)
        for index, draft in enumerate(case["drafts"]):
            reasons = []
            if draft["evidence_sha256"] != current:
                reasons.append("STALE_EVIDENCE")
            if at >= draft["expires_at"]:
                reasons.append("DRAFT_EXPIRED")
            if stop in ("all", "unknown") or (stop == "marketing" and draft["purpose"] == "marketing"):
                reasons.append("CONTACT_RESTRICTION")
            native = None
            if checked:
                card = dict(schema="buyer-claim-card/1", workspace=checked["workspace"], case_id=case["case_id"],
                            source=latest["source"], edition=latest["edition"],
                            receipt_sha256=digest(read(folder / "receipt.json")), scope="renewals", draft="onboarding",
                            purpose=draft["purpose"], facts=dict(seats=str(draft["seats"]),
                            sso="yes" if draft["sso"] else "no"), claims=["reviewer"])
                path = folder / f"card-{index}.json"
                write(path, card)
                native = run(tool, [sys.executable, "-I", "-B", "-S", "buyer_claims.py", str(path),
                                    str(folder / "receipt.json"), str(folder / "message.txt"),
                                    "examples/editor", "--at", at, "--tick", "24"])
                require(native["schema"] == "buyer-claim-review/1" and native["state"] in ("HOLD", "REVIEW")
                        and native["stop"] == stop and native["receipt_sha256"] == card["receipt_sha256"]
                        and all(native[k] == v for k, v in OFFLINE.items()), "Check native claim review.")
                reasons.extend(native["reasons"])
                if native["state"] != "REVIEW" and not reasons:
                    reasons.append("EDITOR_HOLD")
            else:
                reasons.append("NO_CONFIRMED_RECEIPT")
            reports.append(dict(id=draft["id"], draft_sha256=digest(draft), evidence_sha256=current,
                                expires_at=min(draft["expires_at"], *(m["expires_at"] for m in case["messages"])),
                                checked_at=at,
                                state="HOLD" if reasons else "REVIEW", reasons=reasons, native=native, **OFFLINE))
    return reports
