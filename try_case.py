"""Reproduce one decision, an unsafe input and its repair with local fictional data."""
import json
from pathlib import Path
from shutil import copytree
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def need(ok, message):
    if not ok:
        raise ValueError(message)


def call(entry, *args, code=0):
    cmd = [sys.executable, "-I", "-B", "-S"]
    if entry.endswith(".py"):
        cmd.append(entry)
    else:
        cmd.extend(["-c", "import runpy,sys;sys.path.insert(0,'.');"
                    "runpy.run_module(sys.argv.pop(1),run_name='__main__',alter_sys=True)", entry])
    step = subprocess.run([*cmd, *map(str, args)], cwd=ROOT, stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=45)
    need(step.returncode == code, f"Check the {entry} example. Expected exit {code}, got {step.returncode}.")
    result = json.loads(step.stdout)
    for row in result if isinstance(result, list) else [result]:
        need(row.get("external_actions", 0) == 0 and row.get("authority", "none") == "none", "Unexpected scope")
    return result


def output(facts, *lines):
    facts["effectCount"] = 0
    print(json.dumps(facts, sort_keys=True) if "--json" in sys.argv else "\n".join(lines))


# The bridge and the identity review use separate books. No transaction joins them.
bridge = call("skills/gtm-pipeline-bridge/scripts/prepare.py", "--demo", code=3)
queue = {r["id"]:r for r in bridge["queue"]}
need(queue["Q-15"]["change"] == 550000 and queue["Q-15"]["currency"] == "USD"
     and queue["E-9"]["change"] == -7519 and queue["E-9"]["currency"] == "EUR", "Bridge changes")

def quality(*args, code=3):
    return call("workflows/operate.py", "data-quality", *args, code=code)

with TemporaryDirectory() as work:
    tmp = Path(work)
    folder, roster = tmp / "input", tmp / "roster.json"
    subprocess.run([sys.executable, "-I", "-B", "-S", "workflows/exports.py", "--skill",
                    "gtm-data-quality", "--templates", str(folder)], cwd=ROOT, check=True,
                   stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    call("workflows/steward.py", "data-quality", "--scope", "workflows/examples/steward/scope.json",
         "--members", "workflows/examples/steward/members.csv", "--out", roster)
    args = ("--tables", folder, "--register", roster)
    exported = folder / "accounts.csv"
    full = exported.read_bytes()
    exported.write_bytes(b"".join(full.splitlines(keepends=True)[:-1]))
    partial = quality(*args, code=4)
    need(partial["state"] == "UNVERIFIED", "Missing account")
    exported.write_bytes(full)
    original = quality(*args)
    group, = original["work"]["groups"]
    need(group["group_minor"] == 47000 and group["members"] == ["A4", "A5"], "Group exposure")
    newer = quality("--demo", "--repaired", "--prior", "skills/gtm-data-quality/examples/input.json", code=0)
    detail = newer["comparison"]
    need(not detail["absent_from_new_review"] and detail["no_longer_flagged"] == group["members"],
         "Distinguish a repair from a missing record")

output({"unit":"USD cents", "group":group["group_minor"], "members":group["owner_minor"],
        "appearedUSD":queue["Q-15"]["change"], "missingEUR":queue["E-9"]["change"],
        "missingRow":partial["state"], "restored":original["state"], "fixed":newer["state"]},
       "Two exports · $5,500 appeared and EUR 75.19 disappeared. Review both changes.",
       "Separate quality check · removing one account stops the comparison.",
       "Complete input · A4 and A5 form one $470 group. Resolve identity before merging.",
       "Repaired sample · both IDs still present. Neither still triggers the rule.")
