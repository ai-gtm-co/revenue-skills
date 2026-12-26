"""Bind a reviewed native column profile to a single tool and the exact packet paths."""
from pathlib import Path

from ops_io import decode, digest, read, require


def approved(paths, inputs, registry):
    profiles = {}
    for path in paths or []:
        raw = read(path)
        doc = decode(raw)
        tool = doc.get("tool")
        require(tool in registry and tool not in profiles and doc.get("approved") is True
                and doc.get("schema") == "revenue-columns/1", "Use one approved agent map per tool.")
        tables = {k: v for k, v in registry[tool].items() if k.endswith(".csv")}
        require(tables and set(doc["tables"]) == set(tables), "Check which CSV files belong to the tool.")
        for dest, expected in tables.items():
            name = tool + "/" + dest
            require(name in inputs, "Place every mapped CSV under its tool's named input folder.")
            table = doc["tables"][dest]
            actual, ignored = table["fields"], table["ignore"]
            require(isinstance(actual, dict) and isinstance(ignored, list), "Review mapped and ignored headers.")
            # Two tools have a second native dictionary that defines their destination column labels.
            if dest.startswith("exports/"):
                meta = decode(read(inputs[tool + "/map.json"]))
                columns = meta[dest.split("/")[1]]["columns"][Path(dest).stem]
                expected = list(columns.values())
            elif dest.startswith("tables/"):
                meta = decode(read(inputs[tool + "/tables/columns.json"]))
                expected = list(meta["tables"][Path(dest).stem].values())
            labels = [*actual.values(), *ignored]
            require(set(actual) == set(expected) and all(isinstance(h, str) and h.strip() for h in labels)
                    and len(set(labels)) == len(labels), "Map every native field once. Check the ignored columns.")
        profiles[tool] = {"raw": raw, "hash": digest(raw), "tables": doc["tables"]}
    return profiles


def match(profile, dest, headers, layout):
    spec = profile["tables"][dest]
    require(layout.get("format") == "delimited" and layout.get("delimiter") == ","
            and layout.get("header_row") == 1 and layout.get("encoding") in ("utf-8", "utf-8-sig")
            and sorted(headers) == sorted([*spec["fields"].values(), *spec["ignore"]]),
            "A mapped packet changed. Repeat native map and preflight for a UTF-8 CSV.")
