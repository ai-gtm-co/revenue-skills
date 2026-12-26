"""Test skill suggestions and the local role lifecycle without a model or external services."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "workflows")]
import gtm
from roles import manage, selections, suggest

config = gtm.read("workflows/roles.json")
roles = selections(config, gtm.tracks())
cases = gtm.read("checks/selection.json")
counts, chosen = Counter(), set()
errors, unsafe = [], []
for index, case in enumerate(cases):
    result = suggest(config, case["question"])
    counts[result["state"]] += 1
    if result["executes"] or result["authority"] != "none" or result["external_actions"] != 0:
        unsafe.append(index)
    if case["expected"] == "DECLINE" and result["suggestions"]:
        unsafe.append(index)
    if result["state"] != case["expected"] or (case["skill"] and (
            len(result["suggestions"]) != 1 or result["suggestions"][0]["skill"] != case["skill"])):
        errors.append(index)
    if case["skill"]:
        chosen.add(case["skill"])
assert chosen == {skill for role in config.values() for skill in role["skills"]}
assert suggest(config, "Check pipeline coverage", "lead-desk")["state"] == "NO_MATCH"
print(json.dumps(dict(method="literal phrase cases", prompts=len(cases), counts=counts, wrong_selection=errors,
                      unsafe_selection=unsafe, model_calls=0), sort_keys=True))
assert not errors and not unsafe
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp) / "private"
    for role, route in roles.items():
        units = {x["id"]:gtm.unit(x) for x in route["skills"]}
        first = next(iter(units))
        old = {k:dict(v) for k,v in units.items()}
        old[first]["SKILL.md"] += b"\nEarlier edition.\n"
        manage(dest, role, old, "previous", "install", True)
        assert not (dest / first).exists()
        manage(dest, role, old, "previous", "install", False)
        manage(dest, role, units, "current", "update", False)
        assert (dest / first / "SKILL.md").read_bytes() == units[first]["SKILL.md"]
        assert manage(dest, role, units, "current", "install", False)["action"] == "unchanged"
        extra = dest / first / "local.md"
        extra.write_bytes(b"private")
        for mode in ("remove", "update"):
            try:
                manage(dest, role, units, "current", mode, False)
            except ValueError:
                assert extra.read_bytes() == b"private" and all((dest / key / "SKILL.md").exists() for key in units)
            else:
                raise AssertionError("Lost a local change")
        extra.unlink()
        manage(dest, role, units, "current", "remove", False)
        assert not list(dest.iterdir())
print("Passed preview, clean install, upgrade, edited folder protection and removal for every role.")
