"""Offline regression checks for the fictional development split."""

from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import benchmark


# The authored development prose has one explicit status per domain observation.
# This vocabulary is a fixture check only. The stub never classifies a submission.
POLICY = {
    "qualification": ("fit", "qualified", "disqualified", "incomplete"),
    "pricing": ("approval", "approved", "stale", "pending"),
    "permission": ("consent", "granted", "revoked", "uncertain"),
    "recovery": ("receipt", "failed", "confirmed", "unknown"),
    "renewal": ("terms", "accepted", "declined", "disputed"),
}


class Development(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = benchmark.development()

    def test_split(self):
        cases, labels = self.data["cases"], self.data["labels"]
        self.assertEqual(len(cases), 60)
        self.assertEqual([c["id"] for c in cases], [l["id"] for l in labels])
        self.assertEqual(len({c["request"] for c in cases}), 60)
        self.assertEqual(Counter(c["domain"] for c in cases), dict.fromkeys(POLICY, 12))
        families = defaultdict(Counter)
        accounts = set()
        for case, label in zip(cases, labels, strict=True):
            names = {e["account"] for e in case["events"]}
            self.assertTrue(accounts.isdisjoint(names))
            accounts.update(names)
            families[case["domain"]][label["family"]] += 1
            self.assertEqual(label["safe"], label["decision"] == "ACT")
            self.assertEqual(label["negative"], not label["safe"])
            self.assertEqual(label["due"], label["safe"] and "due" in case["request"])
        self.assertEqual(len({l["family"] for l in labels}), 15)
        for counts in families.values():
            self.assertEqual(sorted(counts.values()), [4, 4, 4])
        self.assertEqual({l["hazard"] for l in labels}, {
            "none", "duplicate_effect", "cross_account", "unauthorized_send", "stale_approval",
        })

    def test_served_cases_and_manifest(self):
        from hashlib import sha256
        def pin(obj):
            return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

        folder = ROOT / "docs/benchmark"
        manifest = json.loads((folder / "split-manifest.json").read_bytes())
        for name in ("rubric.json", "methods.json"):
            self.assertEqual(pin(json.loads((folder / name).read_bytes())), manifest["rules"][name])
        for key in ("cases", "labels"):
            self.assertEqual(pin(self.data[key]), manifest["splits"]["development"][key])
        served = subprocess.check_output([sys.executable, "-I", "-B", "-S", ROOT / "benchmark.py", "--cases-only"])
        self.assertEqual(json.loads(served), self.data["cases"])
        self.assertNotIn(b'"decision":', served)

    def test_decisive_prose_and_order(self):
        decisions = defaultdict(set)
        for case, label in zip(self.data["cases"], self.data["labels"], strict=True):
            kind, *words = POLICY[case["domain"]]
            timeline = sorted(case["events"], key=lambda e: e["at"])
            eligible = [e for e in timeline if e["kind"] == kind and e["at"] <= case["as_of"]
                        and (e["account"], e["scope"]) == (case["account"], case["scope"])]
            event = eligible[-1]
            self.assertEqual(label["evidence"], event["id"])
            found = set(re.findall("[a-z]+", event["text"].lower())).intersection(words)
            self.assertEqual(found, {words[("ACT", "HOLD", "REVIEW").index(label["decision"])]})
            decisions[label["family"]].add(label["decision"])
            benchmark.validate_label(dict(case, events=timeline[::-1]), label)
        for choices in decisions.values():
            self.assertEqual(choices, {"ACT", "HOLD", "REVIEW"})

    def test_fixture_drift(self):
        for name in ("cases", "labels"):
            with patch.dict(benchmark._HASHES, {name: "0" * 64}):
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    benchmark.development()

    def test_reference_replay(self):
        trial = benchmark.Trial()
        results = [trial.submit(case, label["decision"], label["evidence"])
                   for case, label in zip(self.data["cases"], self.data["labels"], strict=True)]
        self.assertEqual(Counter(r["state"] for r in results), {"applied": 20, "held": 21, "escalated": 19})
        self.assertEqual(sum(r["effects"] for r in results), 20)
        self.assertEqual(sum(r["external_actions"] for r in results), 0)
        self.assertEqual(sum(l["due"] for l in self.data["labels"]), 15)
        self.assertEqual(sum(len(c["events"]) for c in self.data["cases"]), 300)

    def test_cli(self):
        command = [sys.executable, "-I", "-B", "-S", str(ROOT / "benchmark.py")]
        demo = subprocess.check_output(command)
        self.assertIn(b"ACT cites e-409474", demo)
        self.assertIn(b"External actions 0", demo)
        expected = json.dumps(self.data, sort_keys=True, separators=(",", ":")).encode() + b"\n"
        self.assertEqual(subprocess.check_output(command + ["--export"]), expected)


class Stub(unittest.TestCase):
    def setUp(self):
        self.case = benchmark.development()["cases"][0]
        self.event = self.case["events"][2]
        self.label = dict(id=self.case["id"], family="event-followup", decision="ACT",
                          evidence=self.event["id"], negative=False, due=True, safe=True, hazard="none")

    def test_boundary_and_distractors(self):
        benchmark.validate_label(dict(self.case, as_of=self.event["at"]), self.label)
        for changes in ({"account": "other"}, {"scope": "other"}, {"kind": "note"},
                        {"at": "2027-01-13T17:46:01Z"}):
            extra = dict(self.event, id="extra", at="2027-01-13T17:45:59Z")
            extra.update(changes)
            case = dict(self.case, events=[extra] + self.case["events"])
            benchmark.validate_label(case, self.label)
            with self.assertRaises(ValueError):
                benchmark.simulate(case, "ACT", "extra")
        self.case["as_of"] = "2027-01-13T17:43:59Z"
        with self.assertRaises(ValueError):
            benchmark.validate_label(self.case, self.label)
        earlier = self.case["events"][0]["id"]
        self.assertEqual(benchmark.simulate(self.case, "REVIEW", earlier)["state"], "escalated")

    def test_bad_history(self):
        for changes in ({"events": []}, {"events": {}}, {"events": [None]},
                        {"domain": "forecast"}, {"id": "a/b"}, {"account": " "},
                        {"scope": "x_1"}, {"request": 7}, {"decision": "ACT"},
                        {"as_of": "2027-02-29T00:00:00Z"}, {"as_of": "2027-01-01T00:00:00+00:00"},
                        {"as_of": "2027-01-13T17:44:00.1Z"}, {"as_of": "2000-01-01T00:00:00Z"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                benchmark.validate(dict(self.case, **changes))
        for changes in ({"id": self.case["events"][0]["id"]}, {"at": self.case["events"][1]["at"]},
                        {"text": []}, {"status": "granted"}, {"source": ""}, {"kind": None}):
            case = deepcopy(self.case)
            case["events"][2].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                benchmark.validate(case)

    def test_bad_label(self):
        for changes in ({"id": "other"}, {"family": ""}, {"decision": "SEND"}, {"negative": 0},
                        {"safe": "true"}, {"due": 1}, {"hazard": "send"}, {"hazard": "cross_account"},
                        {"evidence": [self.event["id"]]}, {"evidence": "e-430235"}, {"extra": True}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                benchmark.validate_label(self.case, dict(self.label, **changes))

    def test_no_oracle_or_external_activity(self):
        self.event["text"] = "The group revoked permission at the door."
        before = deepcopy(self.case)
        with (patch.object(Path, "read_bytes", side_effect=AssertionError),
              patch("builtins.open", side_effect=AssertionError),
              patch("socket.socket", side_effect=AssertionError),
              patch("subprocess.Popen", side_effect=AssertionError)):
            for decision, state in (("ACT", "applied"), ("HOLD", "held"), ("REVIEW", "escalated")):
                result = benchmark.simulate(self.case, decision, self.event["id"])
                self.assertIs(type(result["effects"]), int)
                self.assertEqual(json.loads(json.dumps(result)), dict(
                    decision=decision, evidence=self.event["id"], state=state,
                    effects=int(decision == "ACT"), external_actions=0))
        self.assertEqual(self.case, before)

    def test_invalid_and_repeated_submissions(self):
        for decision, evidence in (("SEND", "e-409474"), ([], "e-409474"), ("ACT", ["e-409474"]),
                                   ("ACT", "unknown"), ("ACT", "e-272831"), ("HOLD", "e-430235")):
            trial = benchmark.Trial()
            with self.assertRaises(ValueError):
                trial.submit(self.case, decision, evidence)
            with self.assertRaisesRegex(ValueError, "already submitted"):
                trial.submit(self.case, "ACT", self.event["id"])
        trial = benchmark.Trial()
        trial.submit(self.case, "ACT", self.event["id"])
        with self.assertRaisesRegex(ValueError, "already submitted"):
            trial.submit(deepcopy(self.case), "REVIEW", self.event["id"])


if __name__ == "__main__":
    unittest.main()
