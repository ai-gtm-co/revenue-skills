"""Test the extracted edition matrix against the newly assembled local index."""
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from verify_release import HUB, INDEX, PAIRS, SCHEMA, VERSION, PREVIOUS, decode, need, pin, verify


def check(folder):
    raw = (folder / INDEX).read_bytes()
    index = verify(folder, pin(raw), index_only=True)
    need(index["version"] == VERSION, "Wrong candidate.")
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in (PAIRS, SCHEMA):
            (work / name).write_bytes((folder / name).read_bytes())
        for i, product in enumerate(index["products"]):
            repo = product["repository"]
            name = repo.split("/")[-1]
            expected, wrong = (VERSION, PREVIOUS) if repo == HUB else (PREVIOUS, VERSION)
            asset = product["artifact"]
            need(asset["name"] == f"{name}-{expected}.zip" and
                 asset["url"].endswith(f"/v{expected}/{asset['name']}"), "Unexpected product edition.")
            for keys in (("url",), ("name", "url")):
                changed = decode(raw)
                for key in keys:
                    changed["products"][i]["artifact"][key] = asset[key].replace(expected, wrong)
                data = json.dumps(changed).encode()
                (work / INDEX).write_bytes(data)
                try:
                    verify(work, pin(data), index_only=True)
                except ValueError as exc:
                    if str(exc) != "Wrong artifact identity.":
                        raise
                else:
                    raise AssertionError("Accepted a different product edition.")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
