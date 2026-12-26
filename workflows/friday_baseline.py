"""Run the frozen pipeline and field protocol with the original companion lock."""
from io import BytesIO
import os
import shutil
import subprocess
import sys
from zipfile import ZipFile

import connect
from setup_routes import verify
from workflows.ops_io import decode, read, require

REVISION = "46e29aac38ef2bedfa2db571bf15c9478e1be50c"
FILES = ("agent.py", "connect.py", "route_compare.py", "route_evidence.py", "route_history.py",
         "close_population.py", "setup_routes.py", "tools/routes.lock.json", "ops.py",
         "workflows/ops_map.py", "workflows/ops_io.py", "workflows/field_review.py",
         "workflows/local_paths.py", "workflows/population.py", "workflows/lifecycle.py")


def install(base, temp):
    """Materialize only the required Git objects. Do not switch branches or execute packet code."""
    hub = temp / "revenue-skills"
    archive = subprocess.run(["git", "--no-replace-objects", "archive", "--format=zip", REVISION, "--", *FILES],
                             cwd=connect.ROOT, stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
                             env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL=""))
    require(archive.returncode == 0, "The local Revenue Skills history must include Build 29.")
    with ZipFile(BytesIO(archive.stdout)) as source:
        for name in FILES:
            path = hub / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path.write_bytes(source.read(name))
    lock = decode(read(hub / "tools/routes.lock.json"))
    for tool in ("weekly-close", "crm-diff", "forecast-backtest"):
        original = connect.checkout(base, tool)
        try:
            verify(original, lock[tool])
        except (ValueError, OSError):
            require(False, f"Restore the pinned {tool} files.")
        shutil.copytree(original, temp / tool, ignore=shutil.ignore_patterns(".git"))
        # The archived connect command also verifies every copied companion before execution.
    return hub


def call(hub, entry, *args):
    proc = subprocess.run([sys.executable, "-I", "-B", "-S", entry, *map(str, args)], cwd=hub,
                          stdin=subprocess.DEVNULL, capture_output=True, timeout=240)
    require(proc.returncode in (0, 3), "Check frozen workflow inputs, coverage, cutoff, pins and verdicts.")
    result = decode(proc.stdout)
    require(result["authority"] == "none" and result["external_actions"] == 0, "Unexpected authority.")
    return result


def pipeline(hub, action, packet):
    options = [] if action == "mapping" else ["--strict"]
    return call(hub, "connect.py", action, "pipeline", packet, *options)


def pilot(hub, folder, plan, day, *options):
    return call(hub, "ops.py", "pilot", folder / "candidates.csv", "--seed", plan["seeds"][day],
                "--sample", plan["sample"], *options)
