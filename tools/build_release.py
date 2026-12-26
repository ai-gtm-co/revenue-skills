"""Build the offline distribution from clean pinned Git checkouts. No GitHub writes."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_release import (CASES, HUB, INDEX, PAIRS, REPOS, ROOT, SCHEMA, STAGES, STATES, VERSION,
                            PY, decode, edition, entry, need, pin, rights, safe_path, tree, url, verify)

BIN = [sys.executable, "-I", "-B", "-S"]


def write(path, data):
    with path.open("xb") as out:
        out.write(data if isinstance(data, bytes) else (json.dumps(data, indent=2, sort_keys=True) + "\n").encode())


def run(root, argv, accepted=(0,), timeout=240):
    out = subprocess.run(argv, cwd=root, env=dict(os.environ, GIT_ALLOW_PROTOCOL="file",
                         GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1"),
                         stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
    need(out.returncode in accepted, f"Check {root.name} {Path(argv[0]).name} {argv[-1]} exit {out.returncode}.")
    return out.stdout, out.returncode


def git(repo, *args):
    return run(repo, ["git","--no-optional-locks","-c","core.fsmonitor=false",*args])[0].decode("utf8").strip()


def snapshot(repo):
    need(repo.resolve() == repo and (repo / ".git").is_dir(), "Use ordinary clean checkouts.")
    need(not git(repo, "status", "--porcelain", "--untracked-files=normal"), "Commit or set aside changes first.")
    revision = git(repo, "rev-parse", "HEAD")
    members = git(repo, "ls-files").splitlines()
    need(members and all(safe_path(p) for p in members), "Unexpected member path.")
    return revision, members


def package(root, names, target, prefix):
    with zipfile.ZipFile(target, "x") as z:
        for name in sorted(names):
            src = root / name
            need(src.resolve() == src and src.is_file() and safe_path(name), "Check archive path.")
            item = zipfile.ZipInfo(prefix + "/" + name)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            z.writestr(item, src.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return pin(target.read_bytes())


def product(name, repo, staging, dest, lock):
    revision, members = snapshot(repo)
    target = dest / f"{name}-{edition(REPOS[name])}.zip"
    digest = package(repo, members, target, name)
    tree_hash, total = tree(target, name)
    need(snapshot(repo) == (revision, members), "Checkout changed while packaging.")
    if name in lock:
        expected = lock[name]
        need((expected["repository"], expected["revision"], expected["sha256"], expected["files"]) ==
             (REPOS[name], revision, tree_hash,total), "Update and review companion pins first.")
    with zipfile.ZipFile(target) as z:
        z.extractall(staging)  # Only archives just created and checked by tree().
    return dict(repository=REPOS[name], revision=revision, artifact=dict(name=target.name,
                sha256=digest,files=total,tree_sha256=tree_hash,url=url(REPOS[name], target.name)))


def probe(item, staging):
    repo, revision = item["repository"], item["revision"]
    name = repo.split("/")[-1]
    root = staging / name
    # These commands are defined in source. No instruction is read from a manifest or a receipt.
    run(root, BIN + ["tools/check_archive.py"])
    contract = decode((root / "workflow.json").read_bytes())
    result = decode((root / "docs/example-decision.json").read_bytes())
    return dict(item, runtime_floor=contract["runtime"], argv=entry(name), agent_argv=PY + ["agent.py", "example"],
                agent_python_floor="3.12", command_in_artifact=True, examples=sorted(contract["inputs"].values()),
                state=result["state"],expected_exit=STATES[result["state"]],output_schema=contract["output"],
                owner=result["owner"], next_action=result["next"], source_url=f"https://github.com/{repo}/tree/{revision}",
                guide_url=f"https://github.com/{repo}/blob/{revision}/docs/bring-your-data.md",license=rights(name))


def replay(case, hub):
    pair, receipts, depends = {"scenario":case}, {}, set()
    for stage in STAGES:
        args = ["replay.py",case,"--stage",stage]
        raw, code = run(hub, BIN + args, (0,3,4))
        brief, _ = run(hub, BIN + args + ["--brief"], (code,))
        result = decode(raw)
        need(result.get("scenario")==case and result["state"].encode() in brief and
             STATES[result["state"]] == code and not brief.lstrip().startswith(b"{"), "Example did not complete.")
        receipts[stage] = result
        pair[stage] = dict(argv=PY + args, state=result["state"],expected_exit=code,
                           url=url(HUB, PAIRS) + "#/" + case + "/" + stage)
        for task in result["tasks"]:
            key = {"deal-triage":"lead-routing","wait-or-act":"deal-desk"}.get(task["tool"], task["tool"])
            if key in REPOS and REPOS[key] != HUB:
                depends.add(REPOS[key])
    pair["requires"] = sorted(depends)
    return pair, receipts


def packs(hub, dest, work):
    membership = {}
    for label in ("teams","roles"):
        for name in sorted(decode((hub / "workflows" / (label+".json")).read_bytes())):
            root = work / name
            run(hub, BIN + ["gtm.py", "pack", name, "--to", root])
            pack = decode((root / "pack.json").read_bytes())
            selected = [r["id"] for r in pack["skills"]]
            need(pack["version"] == VERSION and pack["team"] == name and len(selected)==len(set(selected)),
                 "Unexpected pack membership.")
            files = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
            prefix = "revenue-" + ("role-" if label=="roles" else "") + name
            target = dest / f"{prefix}-{VERSION}.zip"
            digest = package(root, files, target, prefix)
            tree(target, prefix)
            membership[name] = dict(kind=label[:-1],artifact=target.name,sha256=digest,skills=selected)
    return dict(schema="skill-packs/1", version=VERSION, packs=membership)


def build(dest, by_owner=False):
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.no_site, "Use Python -I -B -S.")
    sources = {n: (ROOT.parent.parent / slug if by_owner else ROOT.parent / n) for n, slug in REPOS.items()}
    need(sources["revenue-skills"] == ROOT, "Check the hub name and chosen source layout.")
    need(not dest.exists() and dest.parent.is_dir()
         and dest.resolve()==dest and not any(dest.is_relative_to(path) for path in sources.values()),
         "Use a new destination outside every source checkout.")
    lock = decode((ROOT / "tools/routes.lock.json").read_bytes())
    need(sys.version_info >= (3,12), "Python 3.12 or newer is required.")
    need(lock.keys() == REPOS.keys() - {"revenue-skills"}, "Missing pins.")
    with TemporaryDirectory(prefix="release verification ",dir=dest.parent) as tmp:
        base = Path(tmp)
        assets, staging = base / "artifacts", base / "sources"
        assets.mkdir()
        staging.mkdir()
        products = [product(name, sources[name], staging, assets, lock) for name in sorted(REPOS)]
        hub = staging / "revenue-skills"
        print("Checking ten extracted artifacts", flush=True)
        with ThreadPoolExecutor(3) as pool:
            entries = list(pool.map(lambda item:probe(item,staging), products))
        for check in ("check_import.py", "check_staffed.py"):
            run(hub, BIN + ["checks/" + check, "--connected"])
        run(hub, BIN + ["checks/check_routes.py"])
        print("Comparing six routes from extracted artifacts", flush=True)
        run(hub, BIN + ["checks/check_route_compare.py"], timeout=900)
        print("Reopening four saved reviews from extracted artifacts", flush=True)
        run(hub, BIN + ["checks/check_route_history.py"], timeout=900)
        print("Reconciling weekly populations from extracted artifacts", flush=True)
        run(hub, BIN + ["checks/check_close_population.py"], timeout=900)
        run(staging/"sales-claim-checker", BIN + ["check_buyer.py","--connected"])
        event = decode(run(staging/"crm-diff", BIN + ["commercial.py", "examples/commercial",
                       "--review","examples/commercial-review.json"])[0])
        need(event == decode((staging/"approval-graph/examples/commercial/event.json").read_bytes()), "Event parity.")
        print("Replaying eight repairs in machine and operator formats", flush=True)
        with ThreadPoolExecutor(3) as pool:
            joined = list(pool.map(lambda case:replay(case,hub), CASES))
        receipts = {pair["scenario"]:doc for pair,doc in joined}
        write(assets / PAIRS, receipts)
        schema = (hub / "docs" / SCHEMA).read_bytes()
        write(assets / SCHEMA,schema)
        write(assets / INDEX, dict(schema="gtm-release/1", version=VERSION, authority="none", products=entries,
            companion_pins=[lock[n] for n in sorted(lock)], pairs=[pair for pair,doc in joined],
            receipts_url=url(HUB, PAIRS), receipts_sha256=pin((assets/PAIRS).read_bytes()),schema_sha256=pin(schema)))
        digest = pin((assets/INDEX).read_bytes())
        verify(assets, digest)
        run(hub, BIN + ["checks/check_release_editions.py", str(assets)])
        print("Checking team and role packs", flush=True)
        write(assets / "skill-packs-v1.json",packs(hub,assets,base))
        checksums = "".join(pin(f.read_bytes())+"  "+f.name+"\n" for f in sorted(assets.iterdir()))
        write(assets / "SHA256SUMS.txt", checksums.encode())
        need(not dest.exists(), "Destination appeared during build.")
        assets.rename(dest)
    print(INDEX, digest)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("destination", metavar="NEW_LOCAL_FOLDER")
    parser.add_argument("--by-owner", action="store_true", help="Use OWNER/REPO checkouts under one parent")
    args = parser.parse_args()
    build(Path(os.path.abspath(args.destination)), args.by_owner)
