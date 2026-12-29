"""Check renewal recovery and the readback evidence that permits a retry."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples/overnight"
DRAFT = SAMPLE / "draft.json"


class ReplayEvidence(unittest.TestCase):
    def cli(self, log, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-S", ROOT / "overnight.py",
             SAMPLE / "world.json", log, *args],
            cwd=log.parent, stdin=subprocess.DEVNULL, capture_output=True, timeout=20,
        )
        self.assertEqual(result.returncode, code, result.stdout)
        self.assertEqual(result.stderr, b"")
        return json.loads(result.stdout)

    def complete(self, log):
        self.assertEqual(self.cli(log, "readback", "R7-draft")["status"], "ABSENT")
        self.assertEqual(self.cli(log, "apply", DRAFT)["status"], "APPLIED")
        self.assertEqual(self.cli(log, "readback", "R7-draft")["status"], "APPLIED")
        self.assertEqual(self.cli(log, "finish", SAMPLE / "handoff.json")["status"], "FINISHED")
        self.assertEqual(self.cli(log, "verify"), dict(status="VERIFIED", used=12, remaining=0))

    def test_resume_after_lost_reply(self):
        with TemporaryDirectory() as folder:
            direct = Path(folder) / "direct.json"
            resumed = Path(folder) / "resumed.json"
            self.cli(direct, "list")
            self.cli(direct, "read", "desk-7", "R7.csv")
            self.cli(direct, "list")
            self.cli(direct, "read", "R7_signed.2")
            self.assertEqual(self.cli(direct, "apply", DRAFT)["status"], "UNKNOWN")
            checkpoint = direct.read_bytes()
            self.complete(direct)

            # Recover using only the snapshot saved before the first readback.
            resumed.write_bytes(checkpoint)
            self.assertEqual(self.cli(resumed, "status"),
                             dict(used=7, remaining=5, finished=False, next_available=None))
            self.assertEqual(resumed.read_bytes(), checkpoint)
            self.complete(resumed)
            finished = resumed.read_bytes()
            self.assertEqual(finished, direct.read_bytes())
            run = json.loads(finished)
            self.assertEqual(run["effects"], {"R7-draft": json.loads(DRAFT.read_bytes())["payload"]})
            self.assertEqual([e["status"] for e in run["events"] if e["op"] == "apply"],
                             ["UNKNOWN", "APPLIED"])

            # Preserve spend and recompute the checksum. Only a readback of the
            # reserved key can justify the successful retry in the remaining history.
            for case, replacement in (
                ("missing", dict(op="list", args=[], status="OK")),
                ("wrong key", dict(args=["R7"])),
            ):
                with self.subTest(case=case):
                    altered = json.loads(finished)
                    receipt = next(e for e in altered["events"] if e["op"] == "readback")
                    receipt.update(replacement)
                    del altered["sha256"]
                    body = json.dumps(altered, sort_keys=True, separators=(",", ":")).encode()
                    altered["sha256"] = sha256(body).hexdigest()
                    evidence = json.dumps(altered).encode()
                    resumed.write_bytes(evidence)
                    self.assertEqual(self.cli(resumed, "verify", code=2), {"error": "RUN"})
                    self.assertEqual(resumed.read_bytes(), evidence)


if __name__ == "__main__":
    unittest.main()
