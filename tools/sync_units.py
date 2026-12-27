"""Compare or regenerate the small, vendored runtime files in offline skill folders."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def local(rel):
    p = ROOT / rel
    if p.resolve() != p or not p.is_relative_to(ROOT) or not p.is_file() or p.stat().st_nlink != 1:
        raise ValueError("Expected a regular checkout file.")
    return p


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Update only the generated runtime copies and their checksums.")
    args = parser.parse_args()
    manifest = local("checks/materials.json")
    docs = json.loads(manifest.read_bytes())
    generated = {}
    for name, unit in docs["units"].items():
        if not re.fullmatch("gtm-[a-z0-9-]+", name):
            raise ValueError("Check skill ID.")
        prefix = f"skills/{name}/scripts/"
        native = prefix + "revenue_runtime.py" in unit["files"]
        if prefix + "agent.py" in unit["files"]:
            generated[prefix + "agent.py"] = "tools/agent_csv.py" if native else "tools/agent_files.py"
        if name in {"gtm-campaign-attribution", "gtm-creative-clearance"}:
            generated[prefix + "agent_csv.py"] = "tools/agent_csv.py"
            generated[prefix + "agent.py"] = "tools/agent_marketing.py"
        if native:
            generated[prefix + "revenue_runtime.py"] = "tools/revenue_runtime.py"
        if name == "gtm-lead-response":
            generated[prefix + "staffed.py"] = "workflows/staffed.py"
        if name == "gtm-pipeline-bridge":
            generated[prefix + "lifecycle.py"] = "workflows/lifecycle.py"
    changes = []
    for target, source in sorted(generated.items()):
        src, dest = local(source), local(target)
        content = src.read_bytes().replace(b"\r\n", b"\n")
        digest = hashlib.sha256(content).hexdigest()
        files = docs["units"][target.split("/")[1]]["files"]
        if source in docs["common"]:
            docs["common"][source] = digest
        if dest.read_bytes().replace(b"\r\n", b"\n") != content or files.get(target) != digest:
            changes.append((dest, content))
            files[target] = digest
    rendered = (json.dumps(docs, sort_keys=True, indent=2) + "\n").encode()
    stale = manifest.read_bytes().replace(b"\r\n", b"\n") != rendered
    if (changes or stale) and not args.write:
        raise SystemExit("Generated files differ. Review canonical sources and run with --write.")
    if args.write:
        for path, content in changes:
            path.write_bytes(content)
        if stale:
            manifest.write_bytes(rendered)
    print(f"Checked {len(generated)} standalone files. Updated {len(changes)}.")


if __name__ == "__main__":
    main()
