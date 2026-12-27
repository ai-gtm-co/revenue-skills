"""Validate a pinned release manifest and paired decisions without launching any command."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
HUB = "ai-gtm-co/revenue-skills"
VERSION = "0.5.0-rc.2"
PREVIOUS = "0.4.0"
PREVIOUS_SCHEMA_SHA256 = "d1efdf4e48c1b911c16febb3b5ce7894f399a839c7cd60c56dfb09c8ed58cc05"
INDEX = "release-manifest-v1.json"
SCHEMA = "release-manifest-v1.schema.json"
PAIRS = "recovery-receipts-v1.json"
PRODUCTS = {
    "samuelgtm": ("crm-diff", "lead-routing", "sales-claim-checker"),
    "MotiveGraph": ("approval-graph", "deal-desk", "delivery-recovery"),
    "ai-gtm-co": ("forecast-backtest", "reply-desk", "revenue-skills", "weekly-close"),
}
REPOS = {name: f"{owner}/{name}" for owner, names in PRODUCTS.items() for name in names}
STATES = {"REVIEW": 0, "HOLD": 3, "UNVERIFIED": 4}
STAGES = ("before", "after")
CASES = ("slot-release", "renewal-terms", "terms", "correction", "inbound", "outbound", "pipeline", "quality")
PY = ["python", "-I", "-B", "-S"]
MAX = 96 * 1024 * 1024


def need(test, what):
    if not test:
        raise ValueError(what)


def pin(data):
    return sha256(data).hexdigest()


def unique(pairs):
    obj = dict(pairs)
    need(len(obj) == len(pairs), "Duplicate JSON key.")
    return obj


def decode(raw):
    def reject(value):
        raise ValueError("Nonfinite JSON value.")
    need(len(raw) <= 4_194_304, "Oversize JSON.")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject)


def local(folder, name):
    need(re.fullmatch("[a-z0-9][a-z0-9._-]{0,100}", name) and ".." not in name, "Unsafe artifact name.")
    p = folder / name
    need(p.is_file() and p.resolve() == p and p.stat().st_size <= MAX, "Check local artifact.")
    return p


def validate(value, spec, definitions):
    """Fail closed on any unsupported keyword in this release's JSON Schema subset."""
    supported = {"$schema", "$defs", "$ref", "type", "properties", "additionalProperties", "required",
                 "const", "items", "minItems", "maxItems", "enum", "pattern", "minLength", "maxLength"}
    need(spec.keys() <= supported, "Unsupported schema keyword.")
    if "$ref" in spec:
        return validate(value, definitions[spec["$ref"].removeprefix("#/$defs/")], definitions)
    types = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool}
    need(type(value) is types[spec["type"]], "Unexpected manifest field type.")
    if "const" in spec:
        need(value == spec["const"], "Unexpected manifest constant.")
    if "enum" in spec:
        need(value in spec["enum"], "Unsupported manifest value.")
    if type(value) is dict:
        need(set(spec["required"]) == value.keys() == spec["properties"].keys()
             and not spec["additionalProperties"], "Unexpected manifest fields.")
        for key, child in spec["properties"].items():
            validate(value[key], child, definitions)
    if type(value) is list:
        need(spec["minItems"] <= len(value) <= spec["maxItems"], "Unexpected list length.")
        for item in value:
            validate(item, spec["items"], definitions)
    if type(value) is str:
        need(spec.get("minLength", 1) <= len(value) <= spec.get("maxLength", 2048) and value.isprintable(),
             "Check string length.")
        if "pattern" in spec:
            need(re.fullmatch(spec["pattern"], value), "Malformed manifest field.")


def edition(repo, release=VERSION):
    # The distribution follows the hub. All nine pinned companions retain their published versions.
    return release if repo == HUB else PREVIOUS


def url(repo, name, release=VERSION):
    return f"https://github.com/{repo}/releases/download/v{edition(repo, release)}/{name}"


def entry(name):
    return ["node", "handoff.mjs", "--example"] if name in {"deal-desk", "reply-desk"} else PY + ["handoff.py", "--example"]


def safe_path(name):
    return bool(re.fullmatch(r"[a-zA-Z0-9_. /-]+", name) and all(part not in ("", ".", "..")
                for part in name.split("/")) and not PurePosixPath(name).is_absolute())


def tree(archive, product):
    """Hash exact members in path order, using the same convention as the route installer."""
    digest, seen, size = sha256(), set(), 0
    with zipfile.ZipFile(archive) as source:
        entries = source.infolist()
        need(0 < len(entries) <= 10000, "Unexpected archive size.")
        for item in sorted(entries, key=lambda x: x.filename):
            folder, _, path = item.filename.partition("/")
            size += item.file_size
            need(folder == product and safe_path(path) and size <= MAX and path.casefold() not in seen
                 and not item.is_dir() and (item.external_attr >> 16) & 0o170000 == 0o100000,
                 "Unexpected archive member.")
            seen.add(path.casefold())
            digest.update(path.encode("utf-8") + b"\0" + sha256(source.read(item)).digest())
    return digest.hexdigest(), len(seen)


def rights(name):
    return dict(spdx="Apache-2.0" if name == "deal-desk" else "MIT", file="LICENSE",
                scope="Original code, documentation and examples" +
                      (", including skill instructions" if name == "revenue-skills" else ""),
                exclusions=["Brand names and original brand artwork", "Third-party materials keep their own terms"],
                notices="wait-or-act/RIGHTS.md" if name == "deal-desk" else "NOTICE.md",
                modules=([{"file":"wait-or-act/LICENSE","spdx":"MIT"}] if name=="deal-desk" else
                         [{"file":"deal-triage/LICENSE","spdx":"MIT"}] if name=="lead-routing" else []))


def read_member(z, name, path):
    return z.read(name + "/" + path)


def verify_product(folder, name, product, pins, release, hub_revision):
    version = edition(REPOS[name], release)
    asset = product["artifact"]
    archive = local(folder, asset["name"])
    need(pin(archive.read_bytes()) == asset["sha256"], "Wrong artifact digest.")
    need(tree(archive, name) == (asset["tree_sha256"], asset["files"]), "Wrong source tree.")
    with zipfile.ZipFile(archive) as z:
        def member(path):
            return read_member(z, name, path)
        spec = decode(member("workflow.json"))
        expected = decode(member("docs/example-decision.json"))
        schema = decode(member(spec["output"]))
        need(spec["version"] == expected["edition"] == version and expected["authority"] == "none"
             and expected["external_actions"] == 0, "Example identity.")
        need(product["examples"] == sorted(spec["inputs"].values()) and
             product["runtime_floor"] == spec["runtime"] and " ".join(product["argv"]) in spec["commands"]
             and product["output_schema"] == spec["output"] and
             schema["properties"]["schema"]["const"] == expected["schema"] and
             schema["properties"]["edition"]["const"] == version, "Command or schema drift.")
        need(product["state"] == expected["state"] and product["owner"] == expected["owner"]
             and product["next_action"] == expected["next"], "Wrong expected result.")
        for path in [entry(name)[-2], "agent.py", "README.md", "llms.txt", "LICENSE",
                     product["license"]["notices"], *product["examples"]]:
            need(member(path), "Missing advertised file.")
        for module in product["license"]["modules"]:
            need(b"MIT License" in member(module["file"]), "Missing module terms.")
        need((b"Apache License" if name=="deal-desk" else b"MIT License") in member("LICENSE"), "Wrong terms.")
        if name == "revenue-skills":
            need(decode(member("tools/routes.lock.json")) == pins, "Companion lock mismatch.")
            # Reproduce route_evidence.pin from the archived entry points without importing them.
            files = ("agent.py", "handoff.py", "connect.py", "route_evidence.py", "setup_routes.py",
                     "tools/routes.lock.json")
            hashes = {path: pin(member(path)) for path in files}
            need(pin(json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()) == hub_revision,
                 "Stale hub in a receipt.")
            if release == VERSION:
                need(member("route_compare.py") and member("checks/check_route_compare.py"),
                     "Missing route comparison files.")


def verify(folder, expected_sha, index_only=False):
    folder = Path(folder).resolve()
    raw = local(folder, INDEX).read_bytes()
    need(pin(raw) == expected_sha, "Wrong manifest digest.")
    index = decode(raw)
    release = index["version"]
    trusted = local(folder, SCHEMA).read_bytes()
    if release == PREVIOUS:
        need(pin(trusted) == PREVIOUS_SCHEMA_SHA256, "Wrong previous release schema.")
    else:
        need(release == VERSION and trusted == (ROOT / "docs" / SCHEMA).read_bytes(),
             "Unsupported release or schema.")
    schema = decode(trusted)
    validate(index, schema, schema["$defs"])
    need(index["schema_sha256"] == pin(trusted), "Schema digest.")
    rows = {p["repository"].split("/")[-1]:p for p in index["products"]}
    need(rows.keys() == REPOS.keys() and len(rows) == len(index["products"]), "Wrong repository roster.")
    pins = {}
    for name, p in rows.items():
        repo, rev, artifact = REPOS[name], p["revision"], p["artifact"]
        need(p["repository"] == repo and artifact["name"] == f"{name}-{edition(repo, release)}.zip" and
             artifact["url"] == url(repo, artifact["name"], release) and artifact["files"] > 0, "Wrong artifact identity.")
        need(p["source_url"] == f"https://github.com/{repo}/tree/{rev}" and
             p["guide_url"] == f"https://github.com/{repo}/blob/{rev}/docs/bring-your-data.md", "Wrong source link.")
        node = name in ("deal-desk", "reply-desk")
        need(p["argv"] == entry(name) and p["expected_exit"] == STATES[p["state"]] and
             p["runtime_floor"] == ("Node.js 22.18" if node else "Python 3.12") and
             p["agent_argv"] == PY + ["agent.py","example"] and p["license"] == rights(name)
             and all(map(safe_path, p["examples"])), "Check command, runtime or terms.")
        if name != "revenue-skills":
            pins[name] = dict(repository=repo, revision=rev, files=artifact["files"],
                              sha256=artifact["tree_sha256"], node=node)
    need(index["companion_pins"] == [pins[k] for k in sorted(pins)], "Wrong companion revision.")
    paired = local(folder, PAIRS).read_bytes()
    receipts_url = url(HUB, PAIRS, release)
    need(pin(paired) == index["receipts_sha256"] and index["receipts_url"] == receipts_url, "Receipt digest.")
    receipts = decode(paired)
    need(set(receipts) == set(CASES) and [x["scenario"] for x in index["pairs"]] == list(CASES), "Pair roster.")
    hub_revisions = set()
    for pair in index["pairs"]:
        case = pair["scenario"]
        both = receipts[case]
        need(set(both) == set(STAGES) and both["before"]["task_key"] == both["after"]["task_key"] and
             both["before"]["evidence_sha256"] != both["after"]["evidence_sha256"], "Inconsistent evidence pair.")
        dependencies = set()
        for stage in STAGES:
            row, ref = both[stage], pair[stage]
            need(row["schema"] == "decision-replay/1" and row["fictional"] is True and row["authority"] == "none"
                 and row["external_actions"] == 0 and row["scenario"] == case and row["stage"] == stage
                 and row["state"] == ref["state"] and ref["expected_exit"] == STATES[row["state"]]
                 and ref["url"] == receipts_url + "#/" + case + "/" + stage and
                 ref["argv"] == PY + ["replay.py",case,"--stage",stage], "Invalid receipt reference.")
            hub_steps = [step for step in row["tasks"] if step["tool"] == "revenue-skills"]
            need(len(hub_steps) == (1 if case == "quality" else 0), "Wrong hub receipt roster.")
            for step in row["tasks"]:
                companion = {"deal-triage":"lead-routing","wait-or-act":"deal-desk"}.get(step["tool"],step["tool"])
                if companion in pins:
                    need(step.get("edition") == PREVIOUS and step["revision"] == pins[companion]["revision"],
                         "Stale companion in a receipt.")
                    dependencies.add(pins[companion]["repository"])
                elif companion == "revenue-skills":
                    need(step.get("edition") == release and re.fullmatch("[0-9a-f]{64}", step.get("revision", "")),
                         "Wrong hub receipt edition or revision.")
                    hub_revisions.add(step["revision"])
                else:
                    need(companion in {"slot-obligations","renewal"}, "Unknown tool.")
        need(sorted(dependencies) == pair["requires"], "Incorrect companion list.")
    need(len(hub_revisions) == 1, "Mixed hub revisions in receipts.")
    if not index_only:
        hub_revision, = hub_revisions
        for name, product in rows.items():
            verify_product(folder, name, product, pins, release, hub_revision)
    return index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--sha256", required=True, help="Manifest SHA-256 from a separate trusted record")
    parser.add_argument("--index-only", action="store_true", help="Check the index and receipts without artifact bytes")
    args = parser.parse_args()
    try:
        result = verify(args.directory, args.sha256, args.index_only)
        print(json.dumps(dict(version=result["version"], products=len(result["products"]),
                              pairs=len(result["pairs"]), artifacts_checked=0 if args.index_only else len(result["products"]),
                              commands_executed=0)))
        return 0
    except (ValueError, TypeError, KeyError, IndexError, OSError, AttributeError, OverflowError,
            RecursionError, zipfile.BadZipFile, RuntimeError):
        print("Release verification failed. Check the trusted digest, files, edition and references.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
