"""Protect the published operator entry points and standalone skill contracts."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
entries = json.loads((ROOT/"catalog.json").read_bytes())["entries"]
assert len({e["id"] for e in entries}) == 121
assert Counter(e["mode"] for e in entries) == dict(csv=105, files=11, procedure=5)
contract = sorted([e[k] for k in ("id", "path", "mode", "entry", "input")] for e in entries)
assert sha256(json.dumps(contract).encode()).hexdigest() == (
    "633c8fd2f02fb03f693974ba5288d6ab8352a61b9f9b470f9dea04f857a653d3"
), "Review skill identity, entry points and required inputs before updating the compatibility snapshot."
for e in entries:
    assert (ROOT/e["path"]).is_file()
    if e["entry"]:
        assert (ROOT/e["entry"]).is_file()

py = [sys.executable, "-I", "-B", "-S"]
help_text = subprocess.check_output([*py, "ops.py", "--help"], cwd=ROOT).decode()
for cmd in "targets inspect triage convert review history evidence carry source evaluate pilot".split():
    assert cmd in help_text
sample = subprocess.run([*py, "ops.py", "triage", "examples/workspace/opportunities.csv",
                         "--as-of", "2026-12-01"], capture_output=True, cwd=ROOT)
r = json.loads(sample.stdout)
assert sample.returncode == 3 and r["state"] == "HOLD" and r["authority"] == "none"
assert r["issues"] == {"past_close": 1} and r["coverage"]["open_rows"] == 4
assert r["population"] == "UNVERIFIED" and not r["coverage"]["signoff"]
print("Standalone contracts and the original one-export command passed.")
