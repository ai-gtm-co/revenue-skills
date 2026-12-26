"""Check source behavior and optionally challenge a trusted index without executing its code."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import compatibility as matrix


def rejected(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("Unsupported edition or altered bytes accepted")


def source(work):
    result = matrix.exercise(work)
    assert result["source"]["packs"] == {"roles": 8, "teams": 8}
    assert result["source"]["unknown_decision"] == "REJECTED"
    folder = work / "source/packs/pipeline"
    path = folder / "pack.json"
    before = path.read_bytes()
    check = (matrix.check_pack, folder, "pipeline", matrix.VERSION)
    rejected(matrix.check_pack, folder, "pipeline", matrix.PREVIOUS)
    path.write_text(json.dumps(dict(matrix.decode(before), schema="revenue-pack/2")), "utf-8")
    rejected(*check)
    path.write_bytes(before)
    (folder / "README.md").write_bytes(b"edited copy")
    rejected(*check)
    receipt = work / "source/decision.json"
    original = receipt.read_bytes()
    other = work / "unknown-edition.json"
    other.write_text(json.dumps(dict(matrix.decode(original), edition="9.9.9")), "utf-8")
    matrix.agenda(matrix.ROOT, other, 2)
    assert receipt.read_bytes() == original


def index_challenges(work, location, digest):
    folder = Path(location).resolve()
    matrix.verify(folder, digest, index_only=True)
    for name in (matrix.SCHEMA, matrix.PAIRS):
        (work / name).write_bytes((folder / name).read_bytes())
    raw = (folder / matrix.INDEX).read_bytes()
    with patch.object(matrix.subprocess, "run", side_effect=AssertionError("Index command executed")):
        for case in ("edition", "schema", "shell", "program", "receipt"):
            index = matrix.decode(raw)
            if case == "edition":
                index["version"] = "9.9.9"
            elif case == "schema":
                index["schema"] = "gtm-release/99"
            elif case == "shell":
                index["products"][0]["argv"][-1] = "--example && echo unsafe"
            elif case == "program":
                index["pairs"][0]["before"]["argv"][0] = "other"
            else:
                pairs = matrix.decode((work / matrix.PAIRS).read_bytes())
                pairs["quality"]["before"]["schema"] = "decision-replay/99"
                changed = json.dumps(pairs).encode()
                (work / matrix.PAIRS).write_bytes(changed)
                index["receipts_sha256"] = matrix.pin(changed)
            data = json.dumps(index).encode()
            (work / matrix.INDEX).write_bytes(data)
            rejected(matrix.verify, work, matrix.pin(data), True)
    assert (folder / matrix.INDEX).read_bytes() == raw


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--index", action="append", nargs=2, metavar=("DIRECTORY", "SHA256"), default=[])
    args = cli.parse_args()
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        source(root)
        for i, spec in enumerate(args.index):
            work = root / str(i)
            work.mkdir()
            index_challenges(work, *spec)
    print(f"Verified local decisions, all packs, refusals and {len(args.index)} release indexes.")
