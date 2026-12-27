"""Run with Python 3.12 using -I -B -S from any directory."""

from collections import Counter, defaultdict
import csv
from io import StringIO
from itertools import permutations
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import challenge_cases as challenge


FAMILIES = {
    "inbound": "train", "pipeline": "train", "outbound": "train",
    "quality": "validation", "terms": "final", "correction": "final",
}
FIELDS = set("id family split difficulty owner question primary dependent independent evidence blocked unrelated".split())
KINDS = "material irrelevant late conflict missing duplicate reordered foreign prohibited stale".split()


class ChallengeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = challenge.cases()

    def test_authored_inputs(self):
        self.assertEqual(self.rows, challenge.cases())
        self.assertEqual(challenge.quarantine(self.rows), [])
        self.assertEqual(Counter(row["family"] for row in self.rows), dict.fromkeys(FAMILIES, 20))
        for family, split in FAMILIES.items():
            group = [row for row in self.rows if row["family"] == family]
            self.assertEqual({row["split"] for row in group}, {split})
            self.assertEqual({row["difficulty"] for row in group}, {"easy", "medium", "hard"})
        for row in self.rows:
            self.assertEqual(set(row), FIELDS)
            self.assertTrue(all(isinstance(v, str) and v.strip() == v and v for v in row.values()))
            self.assertTrue(row["question"].endswith("?"))
        for field in FIELDS - {"family", "split", "difficulty", "owner"}:
            self.assertEqual(len({row[field] for row in self.rows}), 120, field)

    def test_schedule(self):
        orders = defaultdict(set)
        seeds = set()
        for row in self.rows:
            variants = challenge.variants(row)
            self.assertEqual([v["kind"] for v in variants], KINDS)
            # A different fact, role, difficulty or approval cannot choose an easier order.
            other = dict(row, evidence=row["blocked"], blocked=row["evidence"],
                         primary="Accept the alternate record", owner="reserve-chair", difficulty="hard")
            self.assertEqual(challenge.variants(other), variants)
            for v in variants:
                self.assertEqual(set(v), {"kind", "seed", "order"})
                self.assertIs(type(v["seed"]), int)
                self.assertGreaterEqual(v["seed"], 0)
                self.assertLess(v["seed"], 2**53)
                self.assertEqual(v["seed"] >> 48, {"train": 1, "validation": 2, "final": 3}[row["split"]])
                seeds.add(v["seed"])
                self.assertIs(type(v["order"]), list)
                self.assertTrue(all(type(slot) is int for slot in v["order"]))
                self.assertEqual(sorted(v["order"]), list(range(4)))
                if v["kind"] == "reordered":
                    self.assertNotEqual(v["order"], list(range(4)))
                orders[row["split"]].add(tuple(v["order"]))
        self.assertEqual(len(seeds), 1200)
        self.assertEqual({split: len(pool) for split, pool in orders.items()},
                         {"train": 8, "validation": 8, "final": 8})
        self.assertEqual(set.union(*orders.values()), set(permutations(range(4))))

    def test_quarantine_all_participants(self):
        a, b, c, d, e = self.rows[:5]
        validation = next(r for r in self.rows if r["split"] == "validation")
        final = next(r for r in self.rows if r["split"] == "final")
        repeated = dict(b, evidence=a["evidence"])
        self.assertEqual(challenge.quarantine([a, repeated]), [])
        overlap = [a, repeated, dict(validation, evidence=a["evidence"].upper().rstrip(".")),
                   dict(final, evidence=a["evidence"]), c,
                   dict(d, question="  " + c["question"].upper().replace(" ", "   ").rstrip("?") + "!"),
                   dict(e, split="validation"), self.rows[5]]
        expected = sorted(r["id"] for r in overlap[:-1])
        self.assertEqual(challenge.quarantine(overlap), expected)
        self.assertEqual(challenge.quarantine(reversed(overlap)), expected)
        self.assertEqual(challenge.quarantine([a, dict(b, id=a["id"])]), [a["id"]])
        with self.assertRaises(ValueError):
            challenge.variants(dict(e, split="validation"))

    def test_bad_records(self):
        a = self.rows[0]
        for value in (None, "", {}, [None], [dict(a, extra=True)], [dict(a, id="bad id")],
                      [dict(a, family="shipping")], [dict(a, split="test")], [dict(a, difficulty="low")],
                      [dict(a, dependent=a["primary"].upper())], [dict(a, blocked=a["evidence"])],
                      [dict(a, question="   ")], [dict(a, owner=42)], [dict(a, unrelated="x\ny")],
                      [{k: v for k, v in a.items() if k != "evidence"}]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                challenge.quarantine(value)

    def test_loader_keeps_leaks_and_rejects_bad_widths(self):
        row = self.rows[0]
        for record in (list(row.values()), list(row.values())[:-1], [*row.values(), "extra"]):
            source = StringIO()
            csv.writer(source).writerows([row.keys(), row.values(), record])
            source.seek(0)
            with patch.object(Path, "open", return_value=source):
                if len(record) == len(row):
                    rows = challenge.cases()
                    self.assertEqual(rows, [row, row])
                    self.assertEqual(challenge.quarantine(rows), [row["id"]])
                else:
                    with self.assertRaises(ValueError):
                        challenge.cases()

    def test_input_fingerprints(self):
        self.assertEqual(challenge.fingerprints(), {
            "cases": "58c0ad54921a499c7f7df24409f111c8b280d9c149864b4a921379652fe87444",
            "schedule": "d43a4b535fe9b47ef7d19be7663867fdbc74935648d09a00d7a78e1c1aaf2622",
        })


if __name__ == "__main__":
    unittest.main()
