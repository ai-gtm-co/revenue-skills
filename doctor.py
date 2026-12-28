"""Verify the README's fictional source examples and replay them offline."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
MANIFEST = "tools/fictional-sources-v1.json"
# Check the inventory before trusting its paths or digests.
MANIFEST_SHA256 = "1be011ec70346fcb30a37efd9b6dff6ee18af65e758a009ce547524fc80390dc"
HUB = "ai-gtm-co/revenue-skills"
CRM = "samuelgtm/crm-diff"
GRAPH = "MotiveGraph/approval-graph"
DELIVERY = "MotiveGraph/delivery-recovery"


def verified(path, expected):
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError("expected a regular file without links")
    with path.open("rb") as stream:
        data = stream.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024:
        raise ValueError("file exceeds 1 MiB")
    actual = sha256(data).hexdigest()
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch (expected {expected}, got {actual})")
    return data


def inputs(jobs):
    try:
        sources = json.loads(verified(ROOT / MANIFEST, MANIFEST_SHA256))["sources"]
    except (ValueError, RuntimeError, OSError):
        raise ValueError(f"Missing or changed {MANIFEST}. Restore it with doctor.py from one source ZIP.") from None
    if set(jobs) != {"attendance"} and ROOT != ROOT.parent.parent / HUB:
        raise ValueError(f"Expected {HUB}/doctor.py under the shared parent. Remove ZIP suffixes and extra folders.")

    requests = {}
    if "attendance" in jobs:
        requests[HUB] = ["attendance.py", "examples/attendance.json"]
    if "correction" in jobs:
        requests[CRM] = sources[CRM]["files"]
    if "consent" in jobs:
        requests.setdefault(HUB, []).extend(["portable.py", "workflows/tool_stdio.py"])
        for repo in (GRAPH, DELIVERY):
            requests[repo] = sources[repo]["files"]

    errors, snapshot = [], {}
    for repo, files in requests.items():
        base = ROOT if repo == HUB else ROOT.parent.parent / repo
        revision = sources[repo].get("commit", "this Revenue Skills source")
        try:
            if not base.is_dir():
                suffixed = base.with_name(f"{base.name}-{revision}")
                if suffixed.is_dir() and not base.exists():
                    errors.append(f"Rename {repo}-{revision}/ to {repo}/.")
                else:
                    kind = "Expected directory" if base.exists() else "Missing directory"
                    errors.append(f"{kind} {repo}/. Extract {revision} here without the ZIP suffix.")
                continue
        except OSError:
            errors.append(f"Cannot inspect {repo}/. Check directory access for {revision}.")
            continue
        for name in files:
            try:
                snapshot[f"{repo}/{name}"] = verified(base / name, sources[repo]["files"][name])
            except FileNotFoundError:
                errors.append(f"Missing {repo}/{name}. Check for a nested ZIP folder or restore {revision}.")
            except (OSError, RuntimeError, ValueError) as exc:
                reason = str(exc) if isinstance(exc, ValueError) else "unreadable file or invalid layout"
                errors.append(f"{repo}/{name} - {reason}. Restore {revision}.")
    if errors:
        raise ValueError("\n".join(errors))
    return snapshot


def expect(ok, message):
    if not ok:
        raise ValueError(message)


def run(script, *args, code=0, request=None):
    proc = subprocess.run([sys.executable, "-I", "-B", "-S", script, *args], cwd=script.parent,
                          input=json.dumps(request).encode() if request else b"",
                          capture_output=True, timeout=20)
    expect(proc.returncode == code and not proc.stderr,
           f"{script.name} exited {proc.returncode}, expected {code} with no errors.")
    report = json.loads(proc.stdout)
    expect(report["authority"] == "none" and report["external_actions"] == 0, "Check simulation boundaries.")
    return report


def attendance(folder):
    hub = folder / HUB
    example = hub / "examples/attendance.json"
    data = json.loads(example.read_bytes())
    ledger = example
    for extra, cost in [(0, 23000), (1000, 24000)]:
        if extra:
            data["periods"][1]["spend_minor"] += extra
            ledger = folder / "ledger.json"
            ledger.write_text(json.dumps(data), encoding="utf-8")
        report = run(hub / "attendance.py", "--input", ledger, "--json")
        april, total = report["periods"][1], report["total"]
        expect(report["state"] == "REVIEW" and april["month"] == "2026-04" and april["events"] == 0
               and april["spend_minor"] == 4250 + extra and april["cost_per_attendee_minor"] is None
               and total["unique_attendees"] == 1
               and total["cost_per_attendee_minor"] == cost, "Unexpected attendance cost.")
        print(f"April spend USD {april['spend_minor']/100:.2f}, no events. "
              f"One attendee overall, USD {total['cost_per_attendee_minor']/100:.2f} per attendee.")


def correction(folder):
    crm = folder / CRM
    valid = "2027-04-05T00:00:00Z"
    for time, code, state, reason, seats, selected in [
        ("14:59:59", 3, "HOLD", "UNRESOLVED_LINK", None, None),
        ("15:00:00", 0, "REVIEW", "STEWARD_LINKED", 21, "line-72"),
    ]:
        known = f"2027-04-07T{time}Z"
        row = run(crm / "correction.py", crm / "examples/correction.json", "--valid-at", valid,
                  "--known-at", known, code=code)
        expect((row["state"], row["reason"], row["seats"], row["selected_id"]) == (state, reason, seats, selected)
               and row["valid_at"] == valid and row["known_at"] == known, "Unexpected correction evidence.")
        print(f"Pier at {valid}, known by {known} - {row['state']} ({code}) {row['reason']}, "
              f"seats={json.dumps(row['seats'])}, source={row['selected_id'] or 'unresolved'}")


def consent(folder):
    for case, code, state, reason, owner, count in [
        ("ordinary", 0, "verified", "MATCHED_READBACK", None, 1),
        ("revoked", 3, "hold", "NO_CONSENT", "branch-controller", 0),
    ]:
        row = run(folder / HUB / "portable.py", "call", "simulate", request={"case": case}, code=code)
        facts = row["facts"]
        expect(row["fictional"] is True and row["refused"] is bool(code)
               and (row["state"], row["reason"], row["next_owner"]) == (state, reason, owner)
               and (facts["case"], facts["deal"], facts["observed"], facts["proposed"]) == (case, "R-17", "north", "west")
               and facts["revision"] == facts["required_revision"] == "map-7"
               and facts["dispatches"] == facts["attempts"] == facts["effects"] == count
               and facts["ledger"] == ("confirmed" if count else "new"), "Unexpected consent decision.")
        print(f"R-17 north -> west, map-7, {case} - {row['state']} ({code}) {row['reason']}, "
              f"ledger={facts['ledger']}, dispatches={facts['dispatches']}, effects={facts['effects']}, "
              f"next_owner={row['next_owner'] or 'none'}")


JOBS = {"attendance": attendance, "correction": correction, "consent": consent}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("workflow", choices=["all", *JOBS], nargs="?", default="all")
    parser.add_argument("--check-only", action="store_true", help="verify bytes without executing examples")
    args = parser.parse_args()
    jobs = list(JOBS) if args.workflow == "all" else [args.workflow]
    try:
        snapshot = inputs(jobs)
    except ValueError as exc:
        print(f"CHECK_SOURCES (2)\n{exc}\nSee docs/first-run.md. No examples ran.", file=sys.stderr)
        return 2
    print(f"Verified {len(snapshot)} files for {', '.join(jobs)}.")
    if args.check_only:
        return 0
    # Run only the bytes just checked. Ignore adjacent modules and cached bytecode.
    try:
        with TemporaryDirectory() as temp:
            folder = Path(temp).resolve()
            for name, data in snapshot.items():
                target = folder / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            for job in jobs:
                JOBS[job](folder)
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.TimeoutExpired) as exc:
        print(f"CHECK_REPLAY (2) - {exc if isinstance(exc, ValueError) else type(exc).__name__}", file=sys.stderr)
        return 2
    print("PASS - fictional comparisons only, authority=none, external_actions=0.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
