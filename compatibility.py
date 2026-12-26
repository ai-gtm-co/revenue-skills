"""Rehearse an offline upgrade using trusted fictional editions and disposable copies."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from verify_release import (CASES, INDEX, PAIRS, PREVIOUS, SCHEMA, STAGES, STATES, VERSION,
                            decode, local, need, pin, tree, verify)

PACKS = "skill-packs-v1.json"
ROLES = ("billing", "campaigns", "cutover", "data-ops", "lead-desk", "pipeline", "renewals", "seller")
TEAMS = ("commercial", "data", "forecast", "growth", "inbound", "migration", "retention", "sales")
RESTORE = "Restore the original hub, nine companion ZIPs and matching receipts from the pinned edition."


def run(hub, *args, code=0):
    # Only local call sites choose programs and arguments. Index commands are inert.
    result = subprocess.run([sys.executable, "-I", "-B", "-S", *args], cwd=hub,
                            capture_output=True, stdin=subprocess.DEVNULL, timeout=180)
    need(result.returncode == code, f"{args[0]} exited {result.returncode}, expected {code}. " + RESTORE)
    return result.stdout


def files(folder):
    return {p.relative_to(folder).as_posix(): pin(p.read_bytes()) for p in folder.rglob("*") if p.is_file()}


def check_pack(folder, name, version):
    pack = decode((folder / "pack.json").read_bytes())
    need(pack["schema"] == "revenue-pack/1" and pack["team"] == name and pack["version"] == version
         and pack["authority"] == "none" and type(pack["external_actions"]) is int
         and pack["external_actions"] == 0, "Restore the matching revenue-pack/1 inventory.")
    hashes = files(folder)
    del hashes["pack.json"]
    need(hashes == pack["sha256"], "Restore the complete pack including guides, checks and notices.")
    return [row["id"] for row in pack["skills"]]


def make_packs(hub, dest, version, archives=None):
    dest.mkdir()
    for name in ROLES + TEAMS:
        folder = dest / name
        run(hub, "gtm.py", "pack", name, "--to", folder)
        skills = check_pack(folder, name, version)
        if archives is not None:
            row, raw = archives[name]
            prefix = row["artifact"].removesuffix(f"-{version}.zip")
            tree(BytesIO(raw), prefix)
            with ZipFile(BytesIO(raw)) as z:
                archived = {p.split("/", 1)[1]: pin(z.read(p)) for p in z.namelist()}
            need(row["skills"] == skills and archived == files(folder),
                 "Regenerate the pack from the matching pinned hub and compare its full inventory.")
    return dict(roles=len(ROLES), teams=len(TEAMS))


def distribution(spec, version, dest):
    location, manifest_pin, pack_pin = spec
    need(not location.startswith(("//", "\\\\")), "Choose a local distribution.")
    folder = Path(location).resolve()
    index = verify(folder, manifest_pin)
    need(index["version"] == version, "Choose the correct published or candidate manifest.")
    hashes = {INDEX: manifest_pin, PACKS: pack_pin, PAIRS: index["receipts_sha256"], SCHEMA: index["schema_sha256"]}

    def checked(name):
        data = local(folder, name).read_bytes()
        need(pin(data) == hashes[name], "Check the separately trusted index and archive digests.")
        return data

    packs = decode(checked(PACKS))
    need(packs["schema"] == "skill-packs/1" and packs["version"] == version
         and set(packs["packs"]) == set(ROLES + TEAMS), "Restore the matching skill-packs/1 index.")
    archives = {}
    for name in ROLES + TEAMS:
        row = packs["packs"][name]
        kind = "role" if name in ROLES else "team"
        prefix = "revenue-role-" if kind == "role" else "revenue-"
        filename = f"{prefix}{name}-{version}.zip"
        need(row["kind"] == kind and row["artifact"] == filename, "Wrong pack edition or kind.")
        hashes[filename] = row["sha256"]
        archives[name] = row, checked(filename)
    dest.mkdir()
    for product in index["products"]:
        item = product["artifact"]
        hashes[item["name"]] = item["sha256"]
        # verify() already checked each member's type, size, unique path and product root.
        with ZipFile(BytesIO(checked(item["name"]))) as z:
            z.extractall(dest)
    expected = decode(checked(PAIRS))
    hub = dest / "revenue-skills"
    need(decode(run(hub, "handoff.py", "--example", code=3)) ==
         decode((hub / "docs/example-decision.json").read_bytes()), RESTORE)
    counts = make_packs(hub, dest / "packs", version, archives)
    return expected, counts, (folder, hashes)


def replay(hub, expected, tools, preview=False):
    differences = []
    for case in CASES:
        for stage in STAGES:
            prior = expected[case][stage]
            result = decode(run(hub, "replay.py", case, "--stage", stage, "--tools-dir", tools,
                                code=STATES[prior["state"]]))
            need(result["schema"] == "decision-replay/1" and result["scenario"] == case
                 and result["stage"] == stage and result["authority"] == "none"
                 and result["external_actions"] == 0, RESTORE)
            if result != prior:
                differences.append(f"{case}/{stage}")
    need(preview or not differences, RESTORE)
    return dict(exact=len(CASES)*len(STAGES)-len(differences), different=differences,
                recovery=RESTORE if differences else None)


def supplied(hub, work, version):
    inputs, receipt = work / "inputs", work / "decision.json"
    run(hub, "handoff.py", "--init", inputs)
    decision = decode(run(hub, "handoff.py", "--folder", inputs, "--save", receipt, code=3))
    need(decision["schema"] == "revenue-decision/1" and decision["edition"] == version
         and decision == decode(receipt.read_bytes()), RESTORE)
    agenda(hub, receipt, 3)
    return receipt


def agenda(hub, receipt, code):
    raw = run(hub, "review_queue.py", "--files", receipt, "--expect", "revenue-skills", code=code)
    if code == 2:
        need(not raw, "A rejected edition must withhold the agenda.")
    else:
        need(decode(raw)["state"] == "HOLD", "Check the held decision.")


def preview_routes(work, tools):
    """Import an old saved route, then try a new source-only schema."""
    old = tools / "revenue-skills"
    packet, receipt, history = (work / p for p in ("offer", "prior.json", "history.json"))
    ref = tools / "deal-desk/examples/reviewed-offer.json"
    run(old, "connect.py", "init", "terms", packet, "--strict")
    result = decode(run(old, "connect.py", "run", "terms", packet, "--reference", ref, "--save", receipt, code=3))
    before = files(packet), receipt.read_bytes(), ref.read_bytes()
    run(ROOT, "route_history.py", "add", history, "first", receipt, packet, "--reference", ref, "--tools-dir", tools)
    listed = decode(run(ROOT, "route_history.py", "list", history, "--tools-dir", tools))
    need(listed["history"] == "review-route-history/1" and listed["cuts"][0]["evidence_sha256"]
         == result["receipt"]["evidence_sha256"] and listed["cuts"][0]["state"] == result["state"]
         and before == (files(packet), receipt.read_bytes(), ref.read_bytes()), RESTORE)
    broken = work / "unknown.json"
    broken.write_text(json.dumps(dict(decode(history.read_bytes()), schema="review-route-history/99")), "utf-8")
    refused = decode(run(ROOT, "route_history.py", "list", broken, "--tools-dir", tools, code=4))
    need(refused["state"] == "UNVERIFIED" and "cuts" not in refused, "Restore review-route-history/1.")
    close = decode(run(ROOT, "connect.py", "example", "pipeline", "--strict", "--tools-dir", tools, code=3))
    population, = [step["population"] for step in close["steps"] if "population" in step]
    need(population["schema"] == "close-population/1" and population["state"] == "REVIEW",
         "Restore the complete scoped close packet and reviewed population control.")
    return dict(history=listed["history"], prior=result["receipt"]["schema"], close=population["schema"],
                unknown_history="UNVERIFIED", recovery="Restore the original history and its matching source reader.")


def exercise(work, published=None, candidate=None):
    source = work / "source"
    source.mkdir()
    new = supplied(ROOT, source, VERSION)
    bad = source / "unknown.json"
    bad.write_text(json.dumps(dict(decode(new.read_bytes()), schema="revenue-decision/99")), "utf-8")
    agenda(ROOT, bad, 2)
    report = dict(source=dict(label="source preview", edition=VERSION,
                              packs=make_packs(ROOT, source / "packs", VERSION),
                              unknown_decision="REJECTED", recovery="Use the original revenue-decision/1 reader."))
    if not published:
        return report

    active = work / "active"
    expected, counts, originals = distribution(published, PREVIOUS, active)
    records = [originals]
    hub = active / "revenue-skills"
    prior = supplied(hub, active, PREVIOUS)
    baseline = files(active)
    report["published"] = dict(edition=PREVIOUS, packs=counts, replay=replay(hub, expected, active))
    agenda(ROOT, prior, 2)
    agenda(hub, new, 2)
    report["mixed_agenda"] = dict(state="REJECTED", recovery="Run review_queue.py with the decision's exact hub edition.")
    report["source"]["routes"] = preview_routes(work, active)
    report["source"]["against_published"] = replay(ROOT, expected, active, True)

    backup = work / "backup"
    active.rename(backup)
    try:
        if candidate:
            target, counts, originals = distribution(candidate, VERSION, active)
            records.append(originals)
            supplied(hub, active, VERSION)
            agenda(hub, backup / "decision.json", 2)
            report["candidate"] = dict(edition=VERSION, packs=counts, replay=replay(hub, target, active))
            report["source"]["against_candidate"] = replay(ROOT, target, active, True)
        else:
            source.rename(active)
        agenda(hub if candidate else ROOT, active / "decision.json", 3)
    finally:
        if active.exists():
            active.rename(work / "trial")
        backup.rename(active)
    need(files(active) == baseline, RESTORE)
    agenda(hub, prior, 3)
    restored = replay(hub, expected, active)
    need(files(active) == baseline and all(pin(local(folder, name).read_bytes()) == sha
         for folder, hashes in records for name, sha in hashes.items()), "Original bytes changed. Stop and restore from custody.")
    report["rollback"] = dict(edition=PREVIOUS, replay=restored, unchanged=True,
                              original_files=sum(len(hashes) for _, hashes in records))
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for flag in ("--published", "--candidate"):
        cli.add_argument(flag, nargs=3, metavar=("DIRECTORY", "MANIFEST_SHA256", "PACK_INDEX_SHA256"))
    args = cli.parse_args()
    if args.candidate and not args.published:
        cli.error("Supply the published baseline before the optional local candidate.")
    start = perf_counter()
    try:
        with TemporaryDirectory() as tmp:
            matrix = exercise(Path(tmp).resolve(), args.published, args.candidate)
        print(json.dumps(dict(schema="compatibility/1", matrix=matrix, seconds=perf_counter()-start,
                              authority="none", external_actions=0), indent=2))
        return 0
    except (ValueError, OSError, BadZipFile, RuntimeError, KeyError, IndexError, TypeError,
            AttributeError, RecursionError, subprocess.SubprocessError) as error:
        print(json.dumps(dict(state="UNVERIFIED", reason=str(error) if type(error) is ValueError else
                              type(error).__name__, next=RESTORE, authority="none", external_actions=0)))
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
