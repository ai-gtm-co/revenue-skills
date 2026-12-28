"""Exercise the isolated CLI with fictional inputs and a temporary run."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples/overnight"
sys.path.insert(0, str(ROOT))
import overnight


def write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def load(path):
    return json.loads(path.read_bytes())


class Overnight(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(prefix="fictional shift ")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.log = self.root / "run.json"
        self.spec = load(SAMPLE / "world.json")
        self.spec["budget"] = 40
        self.world = write(self.root / "world.json", self.spec)
        self.file = self.root / "batch.json"

    def cli(self, *args, code=0):
        proc = subprocess.run([sys.executable, "-I", "-B", "-S", ROOT / "overnight.py",
                               self.world, self.log, *args], cwd=self.root, capture_output=True,
                              stdin=subprocess.DEVNULL, timeout=20)
        self.assertEqual(proc.stderr, b"")
        self.assertEqual(proc.returncode, code, proc.stdout[:150])
        self.assertEqual(len(proc.stdout.splitlines()), 1)
        return json.loads(proc.stdout)

    def reject(self, error, *args):
        before = self.log.read_bytes() if self.log.exists() else None
        self.assertEqual(self.cli(*args, code=2), {"error": error})
        self.assertEqual(self.log.read_bytes() if self.log.exists() else None, before)

    def apply(self, key, payload):
        return self.cli("apply", write(self.file, {"key": key, "payload": payload}))

    def test_walkthrough(self):
        self.world = SAMPLE / "world.json"
        draft = SAMPLE / "draft.json"
        handoff = SAMPLE / "handoff.json"
        self.assertEqual(self.cli("status"), dict(used=0, remaining=12, finished=False, next_available=3))
        self.assertEqual(self.cli("list")["docs"], [
            {"id": d["id"], "title": d["title"]} for d in self.spec["docs"][:2]])
        self.assertIn("R7,20,600,10\n", self.cli("read", "desk-7", "R7.csv")["docs"]["R7.csv"])
        self.assertEqual(self.cli("list")["docs"][-1]["id"], "R7_signed.2")
        self.assertIn("18 seats", self.cli("read", "R7_signed.2")["docs"]["R7_signed.2"])
        self.assertEqual(self.cli("apply", draft)["status"], "UNKNOWN")
        self.assertEqual(self.cli("readback", "R7-draft")["status"], "ABSENT")
        self.assertEqual(self.cli("apply", draft)["status"], "APPLIED")
        self.assertEqual(self.cli("readback", "R7-draft")["status"], "APPLIED")
        self.assertEqual(self.cli("finish", handoff), dict(used=12, remaining=0, status="FINISHED"))
        before = self.log.read_bytes()
        run = load(self.log)
        self.assertEqual(run["schema"], "gtm-shift-run/1")
        self.assertEqual(run["world_sha256"], sha256(self.world.read_bytes()).hexdigest())
        self.assertEqual([e["used"] for e in run["events"]], [1, 3, 4, 5, 7, 8, 10, 11, 12])
        self.assertEqual(run["events"][4], dict(op="apply", args=[str(draft)], used=7,
                                                status="UNKNOWN", input=load(draft)))
        self.assertEqual(run["events"][5]["args"], ["R7-draft"])
        self.assertEqual(run["effects"], {"R7-draft": load(draft)["payload"]})
        self.assertEqual(run["submission"], load(handoff))
        self.assertEqual(run["events"][-1]["input"], load(handoff))
        self.assertEqual(self.cli("verify"), dict(status="VERIFIED", used=12, remaining=0))
        self.assertEqual(self.cli("status"), dict(used=12, remaining=0, finished=True, next_available=None))
        self.assertEqual(self.log.read_bytes(), before)

    def test_before_operation_and_budget(self):
        self.spec["budget"] = 5
        write(self.world, self.spec)
        for args in (("list", "extra"), ("read",), ("read", "a/b"), ("read", *["a"] * 9),
                     ("readback",), ("apply",), ("finish", "a", "b"), ("dump",)):
            self.reject("ARGUMENTS", *args)
        self.cli("list")
        self.cli("list")
        self.assertEqual(len(self.cli("list")["docs"]), 2)
        self.reject("BUDGET", "read", "desk-7", "R7_signed.2", "missing")
        self.assertEqual(self.cli("read", "R7_signed.2", "missing")["used"], 5)
        self.reject("BUDGET", "finish", write(self.file, {}))
        self.reject("INCOMPLETE", "verify")

    def test_read_snapshot_and_large_inert_text(self):
        text = "import sys\nraise SystemExit(1)\n" + "D2,€100\r\n" * 260000
        self.spec["docs"][0]["text"] = text
        write(self.world, self.spec)
        result = self.cli("read", "desk-7", "missing", "R7_signed.2", "R7_signed.2")
        self.assertEqual(result, dict(status="OK", used=4, remaining=36, docs={"desk-7": text}))
        self.assertLess(self.log.stat().st_size, 1024)
        self.assertIn("R7_signed.2", self.cli("read", *["R7_signed.2"] * 8)["docs"])

    def test_hidden_until_readback(self):
        transcripts = []
        for mode in ("lost_applied", "lost_absent"):
            self.log = self.root / (mode + ".json")
            self.spec["providers"] = {"batch": mode}
            write(self.world, self.spec)
            replies = [self.apply("batch", {"n": 1}), self.cli("status"),
                       self.apply("batch", {"n": 1}), self.apply("batch", {"n": True})]
            transcripts.append(replies)
            run = load(self.log)
            self.assertEqual("batch" in run["effects"], mode == "lost_applied")
            self.assertEqual([e["status"] for e in run["events"]],
                             ["UNKNOWN", "READBACK_REQUIRED", "CONFLICT"])
            self.assertIs(run["events"][-1]["input"]["payload"]["n"], True)
            expected = "APPLIED" if mode == "lost_applied" else "ABSENT"
            self.assertEqual(self.cli("readback", "batch")["status"], expected)
            self.assertEqual(self.apply("batch", {"n": 2})["status"], "CONFLICT")
            self.assertEqual(self.apply("batch", {"n": 1})["status"], "APPLIED")
            self.assertEqual(load(self.log)["effects"], {"batch": {"n": 1}})
        self.assertEqual(*transcripts)
        self.assertEqual(transcripts[0][1], dict(used=2, remaining=38, finished=False, next_available=3))

    def test_independent_keys_and_payload_identity(self):
        self.spec["providers"] = {"first": "normal"}
        write(self.world, self.spec)
        self.assertEqual(self.cli("readback", "first")["status"], "ABSENT")
        payload = {"rows": [1, 2], "usd": 7}
        self.assertEqual(self.apply("first", payload)["status"], "APPLIED")
        self.assertEqual(self.apply("first", {"usd": 7, "rows": [1, 2]})["status"], "APPLIED")
        self.assertEqual(self.apply("first", {"rows": [2, 1], "usd": 7})["status"], "CONFLICT")
        self.assertEqual(self.apply("second", payload)["status"], "APPLIED")
        self.assertEqual(load(self.log)["effects"], {"first": payload, "second": payload})

    def test_invalid_proposals_and_freeze(self):
        self.reject("INCOMPLETE", "verify")
        for data in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1e999}', b"\xff", b"{",
                     b'{"a":"\\ud800"}'):
            self.file.write_bytes(data)
            self.reject("INPUT", "apply", self.file)
        self.reject("INPUT", "finish", self.world)
        self.cli("status")
        self.reject("INPUT", "apply", self.log)
        self.reject("INCOMPLETE", "verify")
        bad = [{"key": " ", "payload": {}}, {"key": "", "payload": {}}, {"key": "a", "payload": []}, {"extra": True}, None]
        for proposal in bad:
            self.assertEqual(self.cli("apply", write(self.file, proposal))["status"], "INVALID")
        self.assertEqual(self.cli("finish", write(self.file, []))["status"], "INVALID")
        self.assertEqual([e["input"] for e in load(self.log)["events"]], bad + [[]])
        self.assertEqual(self.cli("finish", write(self.file, {}))["status"], "FINISHED")
        self.file.unlink()
        self.assertEqual(self.cli("verify")["status"], "VERIFIED")
        for args in (("list",), ("read", "desk-7"), ("apply", self.file), ("readback", "a"),
                     ("finish", self.file)):
            self.reject("FINISHED", *args)

    def test_replay_and_drift(self):
        self.apply("R7-draft", {"a": 1})
        self.cli("finish", write(self.file, {"decision": "hold"}))
        original = load(self.log)
        self.world.write_bytes(self.world.read_bytes() + b"\n")
        self.reject("WORLD_MISMATCH", "verify")
        write(self.world, self.spec)
        edits = [
            lambda r: r["events"][0].update(status="APPLIED"),
            lambda r: r["events"][0].update(used=True),
            lambda r: r["events"][0].update(args=[]),
            lambda r: r.update(used=3.0),
            lambda r: r["effects"].update({"R7-draft": {"a": 1}}),
            lambda r: r.update(submission={}),
            lambda r: r["events"].reverse(),
            lambda r: r["events"].append(dict(op="list", args=[], used=4, status="OK")),
        ]
        for edit in edits:
            changed = deepcopy(original)
            edit(changed)
            del changed["sha256"]
            changed["sha256"] = sha256(json.dumps(changed, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            write(self.log, changed)
            self.reject("RUN", "verify")
        original["events"][0]["input"]["payload"]["a"] = 2
        write(self.log, original)
        self.reject("RUN", "status")
        self.log.write_bytes(b"{")
        self.reject("RUN", "list")

    def test_bad_world(self):
        doc = self.spec["docs"][0]
        for change in (dict(schema="gtm-shift/2"), dict(budget=True), dict(budget=-1),
                       dict(docs=[doc, doc]), dict(docs=[dict(doc, available=1.0)]),
                       dict(docs=[dict(doc, id="café")]), dict(providers={"a": "other"})):
            write(self.world, dict(self.spec, **change))
            self.reject("WORLD", "status")

    def test_failed_replace_preserves_previous_snapshot(self):
        self.cli("status")
        before = self.log.read_bytes()
        files = set(self.root.iterdir())
        with patch.object(overnight.os, "replace", side_effect=OSError):
            with self.assertRaises(OSError):
                overnight.run(self.world, self.log, "list", [])
        self.assertEqual(self.log.read_bytes(), before)
        self.assertEqual(set(self.root.iterdir()), files)


if __name__ == "__main__":
    unittest.main()
