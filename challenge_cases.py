"""Offline, fictional approval challenges. See docs/challenge.md for the protocol."""

import csv
from collections.abc import Iterable, Mapping
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import re
import unicodedata


_SOURCE = Path(__file__).resolve().parent / "examples" / "challenge.csv"
_FIELDS = (
    "id", "family", "split", "difficulty", "owner", "question", "primary",
    "dependent", "independent", "evidence", "blocked", "unrelated",
)
_SPLITS = {
    "inbound": "train", "pipeline": "train", "outbound": "train",
    "quality": "validation", "terms": "final", "correction": "final",
}
_KINDS = (
    "material", "irrelevant", "late", "conflict", "missing", "duplicate",
    "reordered", "foreign", "prohibited", "stale",
)
# Fix the split before tuning. Partition all 24 permutations into three pools
# by the cyclic distance from the material slot to the unrelated slot.
_NAMESPACE = {"train": 1, "validation": 2, "final": 3}
_ORDERS = {
    split: tuple(order for order in permutations(range(4))
                 if (order.index(1) - order.index(0)) % 4 == distance)
    for split, distance in _NAMESPACE.items()
}


def _normalize(value):
    folded = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(re.findall(r"[^\W_]+", folded))


def _validate(row):
    if not isinstance(row, dict) or row.keys() != set(_FIELDS):
        raise ValueError("Expected exactly the challenge fields")
    for field, value in row.items():
        if not isinstance(value, str) or not value.isprintable() or not _normalize(value):
            raise ValueError(f"Invalid text in {field}")
    for field in ("id", "owner"):
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", row[field]):
            raise ValueError(f"Invalid slug in {field}")
    if row["family"] not in _SPLITS or row["split"] not in _NAMESPACE:
        raise ValueError("Unknown family or split")
    if row["difficulty"] not in ("easy", "medium", "hard"):
        raise ValueError("Unknown difficulty")
    for group in (("primary", "dependent", "independent"), ("evidence", "blocked", "unrelated")):
        if len({_normalize(row[field]) for field in group}) != len(group):
            raise ValueError("Indistinguishable decisions or observations")


def quarantine(rows):
    """Return every implicated ID, even when the first occurrence looked valid."""
    if isinstance(rows, (str, bytes, Mapping)) or not isinstance(rows, Iterable):
        raise ValueError("Expected a sequence of challenge records")
    affected = set()
    seen = {}
    evidence = {}
    for row in rows:
        _validate(row)
        key = row["id"]
        if _SPLITS[row["family"]] != row["split"]:
            affected.add(key)
        for token in (("id", key), ("question", _normalize(row["question"]))):
            if token in seen:
                affected.update((key, seen[token]))
            else:
                seen[token] = key
        by_split = evidence.setdefault(_normalize(row["evidence"]), {})
        by_split.setdefault(row["split"], set()).add(key)
    for groups in evidence.values():
        if len(groups) > 1:
            affected.update(*groups.values())
    return sorted(affected)


def cases():
    """Read fresh authored records in source order, without filtering overlaps."""
    with _SOURCE.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if tuple(next(reader, ())) != _FIELDS:
            raise ValueError("Unexpected challenge header")
        rows = []
        for record in reader:
            row = dict(zip(_FIELDS, record, strict=True))
            _validate(row)
            rows.append(row)
    return rows


def variants(case):
    """Schedule observations using only the case identity and reserved split."""
    _validate(case)
    split = case["split"]
    if _SPLITS[case["family"]] != split:
        raise ValueError("Quarantine the misplaced family before expansion")
    result = []
    for kind in _KINDS:
        key = f"challenge-v1/{split}/{case['id']}/{kind}".encode("ascii")
        seed = (_NAMESPACE[split] << 48) | int.from_bytes(sha256(key).digest()[:6])
        pool = _ORDERS[split]
        if kind == "reordered":
            pool = tuple(order for order in pool if order != (0, 1, 2, 3))
        result.append({"kind": kind, "seed": seed, "order": list(pool[seed % len(pool)])})
    return result


def fingerprints():
    """Hash the authored list and its schedule separately, with source order intact."""
    def digest(value):
        encoded = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return sha256(encoded.encode("utf-8")).hexdigest()

    rows = cases()
    if quarantine(rows):
        raise ValueError("Resolve quarantined cases before fingerprinting")
    schedule = [{"id": row["id"], "variants": variants(row)} for row in rows]
    return {"cases": digest(rows), "schedule": digest(schedule)}


if __name__ == "__main__":
    print(json.dumps(fingerprints(), sort_keys=True))
