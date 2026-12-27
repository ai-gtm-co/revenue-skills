"""Check separately supplied export evidence without exposing its values in audience reports."""
from collections import Counter
from datetime import datetime, timedelta
import re

from ops_io import decode, digest, read, require


FIELDS = {"schema", "basis", "job", "scope", "cut", "captured_at", "expected_pages",
          "received_pages", "files", "deal_ids"}
SHA256 = re.compile("[0-9a-f]{64}")
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?"
                   r"(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")


def token(value):
    return isinstance(value, str) and 0 < len(value) <= 160 and value.isprintable() and value == value.strip()


def instant(value):
    require(isinstance(value, str) and STAMP.fullmatch(value) and not value.endswith("-00:00"),
            "Use an ISO date and time with an explicit offset for the cut and capture.")
    return datetime.fromisoformat(value)


def receipt(raw):
    doc = decode(raw)
    require(isinstance(doc, dict) and doc.keys() == FIELDS and doc["schema"] == "export-receipt/1"
            and doc["basis"] == "independent_export" and token(doc["job"]) and token(doc["scope"]),
            "Use an independent export-receipt/1 with the exact job and scope.")
    require(type(doc["expected_pages"]) is int and doc["expected_pages"] > 0
            and isinstance(doc["received_pages"], list) and all(type(i) is int for i in doc["received_pages"]),
            "Provide a positive page count and an array of integer page numbers.")
    require(isinstance(doc["files"], dict) and all(isinstance(v, str) and SHA256.fullmatch(v)
                                                  for v in doc["files"].values()),
            "Provide the file inventory with raw lowercase SHA-256 digests.")
    require(isinstance(doc["deal_ids"], list) and all(map(token, doc["deal_ids"])),
            "Use an array of exact nonblank deal ID strings.")
    instant(doc["cut"])
    instant(doc["captured_at"])
    return doc


def reconcile(expected, observed):
    """Use the original row occurrences, including keys discarded by graph construction."""
    wanted, found = Counter(expected), Counter(observed)
    blank = found.pop(None, 0)
    missing, extra = wanted - found, found - wanted
    repeated = {k: n for k, n in found.items() if n > 1}
    conflicts = {k: n for k, n in wanted.items() if n > 1}
    counts = dict(expected=len(expected), observed=len(observed), blank=blank,
                  missing=missing.total(), extra=extra.total(), duplicate_ids=len(repeated),
                  duplicate_rows=sum(repeated.values()), duplicate_expected_ids=len(conflicts))
    details = dict(missing=missing, extra=extra, duplicates=repeated, duplicate_expected=conflicts)
    return counts, details


def evaluate(doc, job, scope, at, files, ids, records):
    reasons = []
    if doc["job"] != job:
        reasons.append("JOB_MISMATCH")
    if doc["scope"] != scope:
        reasons.append("SCOPE_MISMATCH")
    if instant(doc["cut"]).isoformat() != at.isoformat():
        reasons.append("CUT_MISMATCH")
    age = at - instant(doc["captured_at"])
    if age < timedelta(0):
        reasons.append("CAPTURE_AFTER_CUT")
    elif age > timedelta(hours=1):
        reasons.append("STALE_CAPTURE")
    pages = doc["received_pages"]
    if len(pages) != doc["expected_pages"] or any(i != p for i, p in enumerate(sorted(pages), 1)):
        reasons.append("INCOMPLETE_PAGES")
    if doc["files"].keys() != files.keys():
        reasons.append("FILE_SET_MISMATCH")
    if any(doc["files"][k] != files[k]["sha256"] for k in files.keys() & doc["files"].keys()):
        reasons.append("FILE_HASH_MISMATCH")
    counts, details = reconcile(doc["deal_ids"], ids)
    if not doc["deal_ids"]:
        reasons.append("EMPTY_ROSTER")
    if counts["blank"] or sum(f["rows"] for f in files.values() if f.get("role") == "deals") != len(ids):
        reasons.append("UNREADABLE_DEAL_IDS")
    if counts["missing"]:
        reasons.append("MISSING_IDS")
    if counts["extra"]:
        reasons.append("EXTRA_IDS")
    if counts["duplicate_ids"]:
        reasons.append("DUPLICATE_IDS")
    if counts["duplicate_expected_ids"]:
        reasons.append("DUPLICATE_ROSTER_IDS")
    if set(ids) != records.keys():
        reasons.append("DEALS_EXCLUDED_FROM_WORKSPACE")
    return dict(state="UNVERIFIED" if reasons else "CHECKED", reasons=reasons, counts=counts), details


def check(args, at, inventory, plan, tables, graph):
    path = getattr(args, "receipt", None)
    job, scope = getattr(args, "job", None), getattr(args, "scope", None)
    pin = getattr(args, "receipt_sha256", None)
    if not path:
        require(job is None and scope is None and pin is None, "Supply --receipt with export controls.")
        return dict(state="UNAUTHENTICATED", reasons=["NO_RECEIPT"]), {}
    require(token(job) and token(scope) and args.at and not path.is_relative_to(args.folder),
            "Use --at, --job and --scope with a separate --receipt outside the export folder.")
    instant(args.at)
    raw = read(path)
    require(pin is None or digest(raw) == pin, "Receipt digest mismatch. Check the independent pin.")
    doc = receipt(raw)
    for entry in plan["files"].values():
        if entry["role"] == "deals":
            mapping = entry["fields"].get("deal_id", {})
            require(mapping.get("format") == "text" and "lookup" not in mapping,
                    "Map deal IDs as exact text without a lookup for receipt checks.")
    ids = [row.get("deal_id") for row in tables["deals"]]
    result, details = evaluate(doc, job, scope, at, inventory, ids, graph["records"]["deals"])
    evidence = {"receipt.json": raw}
    if any(details.values()):
        evidence["intake-exceptions.json"] = details
    return result, evidence


def verified(folder, label, notes):
    """Recheck the frozen receipt against the bound inventory and the deals available for reporting."""
    from workspace import load
    graph = load(folder)
    report = decode(read(folder / "report.json"))
    hashes = sorted(f["sha256"] for f in report["files"].values() if f.get("role") == "deals")
    control = report.get("intake", {})
    if control.get("state") in (None, "UNAUTHENTICATED"):
        notes.append(label + " cut lacks an independent export receipt. Verify the job, scope and roster.")
        return None, hashes
    if control["state"] != "CHECKED":
        notes.append(label + " export did not reconcile. Review the private intake counts and exceptions.")
        if {"CUT_MISMATCH", "STALE_CAPTURE", "CAPTURE_AFTER_CUT"}.intersection(control["reasons"]):
            notes.append(label + " capture or receipt cutoff does not match the requested review window.")
        counts = control["counts"]
        for key, description in (("missing", "missing occurrences"), ("extra", "extra occurrences"),
                                 ("duplicate_ids", "duplicated IDs")):
            if type(counts[key]) is int and counts[key] > 0:
                notes.append(f"{label} export {description} · {counts[key]}.")
        return None, hashes
    manifest = decode(read(folder / "manifest.json"))
    raw = read(folder / "receipt.json")
    binding = report["receipt"]
    require(digest(raw) == manifest["files"]["receipt.json"] == binding["sha256"], "Receipt changed.")
    doc = receipt(raw)
    records = graph["records"]["deals"]
    result, _ = evaluate(doc, binding["job"], binding["scope"], instant(graph["at"]), report["files"],
                         list(records), records)
    require(result["state"] == "CHECKED" and result == control, "Receipt no longer matches the cut.")
    return doc, hashes


def comparison(folder, prior):
    """Return only fixed, audience-safe warnings. An empty list means both intake checks passed."""
    notes = []
    try:
        new, current_hashes = verified(folder, "Current", notes)
        old, earlier_hashes = verified(prior, "Earlier", notes)
        if new and old:
            if new["scope"] != old["scope"]:
                notes.append("Export scopes differ. Rebuild both cuts for the same population.")
            if new["job"] == old["job"]:
                notes.append("The export job was reused. Obtain a fresh independent receipt.")
            if instant(new["captured_at"]) <= instant(old["cut"]):
                notes.append("The current capture must follow the earlier cutoff.")
        elif current_hashes and current_hashes == earlier_hashes:
            notes.append("The deal files are identical. A later cutoff alone cannot establish a fresh export.")
    except (ValueError, TypeError, KeyError, AttributeError, OSError, OverflowError, RecursionError):
        notes.append("Export evidence is missing, changed or invalid. Rebuild both cuts before comparing.")
    return notes
