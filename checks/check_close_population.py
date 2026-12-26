"""Reconcile a fictional weekly cut and replay a correction against the pinned tools."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from agent import absolute, decode, read
from checks.check_route_history import history


def command(base, code, *args):
    proc = subprocess.run([sys.executable, "-I", "-B", "-S", "connect.py", *map(str, args),
                           "--tools-dir", base], cwd=ROOT, capture_output=True, timeout=180)
    assert proc.returncode == code, (proc.returncode, proc.stdout[:500], proc.stderr)
    result = decode(proc.stdout)
    assert result["external_actions"] == 0 and result["authority"] == "none"
    assert not any(value in proc.stdout for value in (b"FX900", b"SQ11", b"LOC01", b"PER002"))
    return result


def proof(review):
    relationship = review["receipt"]["relationship"]
    result = relationship["shared"]["population"]
    assert result == review["steps"][1]["population"]
    assert review["receipt"]["approval"] == "NOT_GRANTED"
    return result


def example(base, work):
    packet, saved = work / "week", work / "week.json"
    command(base, 0, "init", "pipeline", packet, "--strict")
    result = command(base, 3, "run", "pipeline", packet, "--strict", "--save", saved)
    assert [step["state"] for step in result["actions"]] == ["HOLD", "REVIEW", "HOLD"]
    assert result["receipt"]["relationship"]["independent"] == ["forecast-backtest"]
    check = proof(result)
    proposed = command(base, 0, "mapping", "pipeline", packet)
    assert proposed["approved"] is False and proposed["mapping"] == check["mapping"]
    assert check["state"] == "REVIEW" and not check["differences"]
    assert check["counts"] == {"source": 3, "staged": 3, "current": 3}
    assert len(set(check["ids_sha256"].values())) == 1
    assert check["membership_changes"][0]["reason"] == "scope_in"
    assert check["unknown_exposure"] == {"unbounded": False, "deals": 0}
    assert check["cutoff"] == "2026-11-30T12:00:00Z" and check["mapping_reviewed"]
    for unit, reported, closed in (("USD", 4650001, 22400), ("EUR", 1824, 0)):
        money = check["currency_minor"][unit]
        assert all(type(n) is int for n in money.values())
        assert money["source"] == money["staged"] == money["current"] == reported + closed
        assert money["reported"] == money["current_open"] == money["source_open"] == reported
        assert money["closed"] == closed
    print("Three canonical IDs matched. The site and ranking holds remain independent.", flush=True)
    return packet, saved


def failures(base, work, original):
    packet = work / "invalid"
    shutil.copytree(original, packet)
    current = packet / "weekly-close/current.csv"
    control = packet / "weekly-close/control.json"
    manifest = packet / "crm-diff/exports/staged/manifest.json"
    profile = packet / "weekly-close.columns.json"
    deals = packet / "crm-diff/exports/source/deals.csv"
    for path, old, new, reason in (
        (control, b"2026-11-30T12:00:00Z", b"2026-11-30T12:01:00Z", "CUTOFF_MISMATCH"),
        (manifest, b'"received": 1', b'"received": 0', "INCOMPLETE_PAGES"),
        (control, b'"pages_received": 1', b'"pages_received": 0', "INCOMPLETE_PAGES"),
        (current, b"FX9002", b"FX9001", "DUPLICATE_ID"),
        (deals, b"FX9002", b"FX9001", "DUPLICATE_ID"),
        (profile, b'"approved": true', b'"approved": true ', "MAPPING_DRIFT"),
        (packet / "crm-diff/map.json", b'"revision": 1', b'"revision": 2', "MAPPING_DRIFT"),
        (packet / "weekly-close/policy.json", b'"book-1"', b'"book-2"', "MAPPING_DRIFT"),
        (packet / "weekly-close/policy.json", b'"second"', b'"another"', "SOURCE_OR_CUT_MISMATCH"),
        (current, b"1824", b"", "WEEKLY_POPULATION_UNVERIFIED"),
    ):
        data = read(path)
        assert old in data
        path.write_bytes(data.replace(old, new, 1))
        result = command(base, 4, "run", "pipeline", packet)
        refusal = proof(result)
        assert refusal["state"] == "UNVERIFIED" and refusal["reasons"] == [reason], (reason, refusal)
        assert refusal["currency_minor"] is None and refusal["differences"] is None
        assert refusal["unknown_exposure"] == {"unbounded": True, "deals": None}
        assert result["actions"][1]["state"] == "UNVERIFIED"
        path.write_bytes(data)
    deals.unlink()
    missing = command(base, 4, "run", "pipeline", packet)
    assert missing["reason"] == "INPUT_FILE" and missing["unknown_exposure"]["unbounded"]
    assert "actions" not in missing
    print("Missing pages, duplicates, drift, source, cutoff and unknown amounts refused.", flush=True)


def differences(base, work, original):
    packet = work / "swapped"
    shutil.copytree(original, packet)
    current = packet / "weekly-close/current.csv"
    control = packet / "weekly-close/control.json"
    for path in (current, control):
        path.write_bytes(read(path).replace(b"FX9003", b"FX9999"))
    swapped = proof(command(base, 3, "run", "pipeline", packet))
    assert swapped["state"] == "HOLD" and swapped["unknown_exposure"]["deals"] == 2
    missing, extra = swapped["differences"]
    assert missing["reasons"] == ["MISSING_CURRENT"] and missing["current"] is None
    assert extra["reasons"] == ["MISSING_SOURCE", "MISSING_STAGED"] and extra["current"]["record"] == 4
    assert missing["reference"] != extra["reference"]
    usd = swapped["currency_minor"]["USD"]
    assert usd["current_minus_staged"] == 0 and usd["source_disputed"] == usd["current_disputed"] == 22400
    control.write_bytes(read(original / "weekly-close/control.json"))
    current.write_bytes(read(original / "weekly-close/current.csv").replace(b"1824,EUR", b"1824,CAD"))
    changed = proof(command(base, 3, "run", "pipeline", packet))
    assert changed["reasons"] == ["CURRENCY_MISMATCH"]
    assert changed["currency_minor"]["CAD"]["current_minus_staged"] == 1824
    assert changed["currency_minor"]["EUR"]["current_minus_staged"] == -1824
    print("Equal-total ID substitution and a currency change both held.", flush=True)


def reopen(base, work, packet, saved):
    first, prior, book = work / "prior", work / "prior.json", work / "history.json"
    shutil.copytree(packet, first)
    current = first / "weekly-close/current.csv"
    current.write_bytes(read(current).replace(b"4650001", b"4650002"))
    result = command(base, 3, "run", "pipeline", first, "--save", prior)
    assert proof(result)["reasons"] == ["AMOUNT_MISMATCH"]
    assert proof(result)["currency_minor"]["USD"]["current_minus_staged"] == 1
    assert result["actions"][1]["state"] == "HOLD"
    assert history(base, 0, "add", book, "first", prior, first)["new_tasks"] == 3
    assert history(base, 0, "add", book, "fixed", saved, packet)["new_tasks"] == 0
    change, = history(base, 3, "compare", book, "first", "fixed")["changes"]
    assert change["tool"] == "weekly-close" and change["state_changed"] and change["evidence_changed"]
    cuts = history(base, 0, "list", book)["cuts"]
    assert cuts[-1]["closed"] == [change["task_key"]]
    current.write_bytes(read(current) + b"\n")
    stale = history(base, 4, "list", book)
    assert stale["reason"] == "STALE_RECEIPT" and stale["file"] == "weekly-close/current.csv"
    print("Only the close hold cleared. Stale history withheld.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--tools-dir", default=ROOT.parent)
    base = absolute(parser.parse_args().tools_dir)
    with TemporaryDirectory() as folder:
        work = Path(folder)
        packet, saved = example(base, work)
        failures(base, work, packet)
        differences(base, work, packet)
        reopen(base, work, packet, saved)
