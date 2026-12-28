"""Exercise first use from minimal source ZIPs, without Git metadata or installed tools."""
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import doctor


def extract(parent, repo, files, suffix):
    # Like an extracted source archive, with one outer directory to rename.
    destination = parent / repo
    wrapper = f"{destination.name}-{suffix}"
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr(f"{wrapper}/{name}", data)
    with ZipFile(buffer) as archive:
        archive.extractall(destination.parent)
    return destination.with_name(wrapper)


def check(parent):
    hub = parent / doctor.HUB
    sources = json.loads((ROOT / doctor.MANIFEST).read_bytes())["sources"]
    snapshot = doctor.inputs(list(doctor.JOBS))
    env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ}
    env.update(PATH="", TMP=str(parent), TEMP=str(parent), TMPDIR=str(parent))

    def run(*args, code=0, root=hub):
        before = {p: p.read_bytes() for p in parent.rglob("*") if p.is_file()}
        proc = subprocess.run([sys.executable, "-I", "-B", "-S", root / "doctor.py", *args],
                              cwd=parent, env=env, capture_output=True, timeout=30)
        assert proc.returncode == code, proc
        assert before == {p: p.read_bytes() for p in parent.rglob("*") if p.is_file()}
        if code:
            assert not proc.stdout and b"No examples ran" in proc.stderr, proc
            assert b"Traceback" not in proc.stderr and b"DO_NOT_RUN" not in proc.stderr
            return proc.stderr.decode()
        assert not proc.stderr, proc
        return proc.stdout.decode()

    def unpack(repo):
        files = {name: snapshot[f"{repo}/{name}"] for name in sources[repo]["files"]}
        if repo == doctor.HUB:
            for name in ("doctor.py", doctor.MANIFEST):
                files[name] = (ROOT / name).read_bytes()
        return extract(parent, repo, files, sources[repo].get("commit", "main"))

    wrapped = unpack(doctor.HUB)
    assert "USD 240.00" in run("attendance", root=wrapped)
    assert "Expected ai-gtm-co/revenue-skills/doctor.py" in run(root=wrapped, code=2)
    wrapped.rename(hub)
    missing = run(code=2)
    for repo in (doctor.CRM, doctor.GRAPH, doctor.DELIVERY):
        assert f"Missing directory {repo}/" in missing and sources[repo]["commit"] in missing
    wrapped = unpack(doctor.CRM)
    assert f"Rename {doctor.CRM}-" in run("correction", code=2)
    wrapped.rename(parent / doctor.CRM)
    assert "seats=21" in run("correction")
    unpack(doctor.GRAPH).rename(parent / doctor.GRAPH)
    assert f"Missing directory {doctor.DELIVERY}/" in run("consent", code=2)
    delivery = parent / doctor.DELIVERY
    delivery.touch()
    assert f"Expected directory {doctor.DELIVERY}/" in run("consent", code=2)
    delivery.unlink()
    unpack(doctor.DELIVERY).rename(delivery)

    assert run("--check-only").splitlines() == ["Verified 17 files for attendance, correction, consent."]
    expected = run()
    for text in ("USD 230.00", "USD 240.00", "14:59:59Z - HOLD (3) UNRESOLVED_LINK, seats=null",
                 "15:00:00Z - REVIEW (0) STEWARD_LINKED, seats=21, source=line-72",
                 "ordinary - verified (0) MATCHED_READBACK, ledger=confirmed, dispatches=1, effects=1",
                 "revoked - hold (3) NO_CONSENT, ledger=new, dispatches=0, effects=0, next_owner=branch-controller",
                 "authority=none, external_actions=0"):
        assert text in expected, expected

    # Compare the underlying snapshots, including fields omitted from the CLI's summary.
    sys.path.insert(0, str(hub))
    import portable
    ordinary, revoked = [portable.flow.compile_plan(case).snapshot() for case in ("ordinary", "revoked")]
    assert ordinary["current"]["revoked"] is False
    ordinary["current"]["revoked"] = True
    assert ordinary == revoked

    sentinel = parent / "DO_NOT_RUN"
    poison = f"from pathlib import Path\nPath({str(sentinel)!r}).touch()\n".encode()
    (parent / doctor.DELIVERY / "consent.py").write_bytes(poison)
    assert run() == expected  # Extra modules cannot shadow a pinned dependency.
    for name in [f"{doctor.HUB}/attendance.py", f"{doctor.CRM}/crm_reconcile/inputs.py",
                 f"{doctor.GRAPH}/examples/consent.json", f"{doctor.DELIVERY}/simulator.py"]:
        file = parent / name
        file.unlink()
        assert f"Missing {name}" in run(code=2)
        file.write_bytes(poison)
        assert f"{name} - SHA-256 mismatch" in run(code=2)
        file.write_bytes(snapshot[name])
    manifest = hub / doctor.MANIFEST
    manifest.unlink()
    assert doctor.MANIFEST in run(code=2)
    manifest.write_bytes(b'{"sources":{}}')
    assert doctor.MANIFEST in run(code=2)
    assert not sentinel.exists()


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        check(Path(temp).resolve() / "first use")
    print("Doctor checks passed. Clean ZIPs, isolated replay, consent-only change and source failures.")
