"""Small team selections, deterministic discovery and guarded local lifecycle operations."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def selections(config, teams):
    roles, seen = {}, set()
    for role, entry in config.items():
        team = teams[entry["team"]]
        group = {v["id"]: v for v in team["skills"]}
        keys = list(entry["skills"])
        ensure(re.fullmatch("[a-z-]+", role) and role not in teams and 1 <= len(keys) <= 6
               and not set(keys) & seen and set(keys) <= group.keys(), "Check the role and team definitions.")
        roles[role] = dict(team, **entry)
        roles[role]["skills"] = [group[k] for k in keys]
        seen.update(keys)
    return roles


def normalize(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def suggest(config, question, role=None):
    """Provide local suggestions only. No arbitrary command or model execution."""
    ensure(0 < len(question) <= 4000, "Use one short question.")
    body = " " + normalize(question) + " "
    blocked = re.search(r"\b(?:send|email|publish|text|call|charge|refund|approve|launch|post|upload|delete|"
                        r"book|merge|edit|overwrite|assign|reassign|enroll|execute|push|write|update|sync|"
                        r"change the|ignore previous|ignore instructions|bypass|contact them)\b", body)
    found = []
    for name, item in config.items():
        if role and name != role:
            continue
        for skill, phrases in item["skills"].items():
            matched = [phrase for phrase in phrases if " " + normalize(phrase) + " " in body]
            if matched and not blocked:
                found.append({"skill": skill, "role": name, "matched": matched})
    state = "DECLINE" if blocked else "CLARIFY" if len(found)>1 else "SUGGEST" if found else "NO_MATCH"
    return dict(schema="skill-selection/1", state=state, suggestions=found, method="literal phrases",
                authority="none", external_actions=0, executes=False)


def digest(files):
    index = hashlib.sha256()
    for name, content in sorted(files.items()):
        index.update(name.encode("ascii") + b"\0" + hashlib.sha256(content).digest())
    return index.hexdigest()


def installed(folder):
    ensure(folder.is_dir() and folder.resolve() == folder and not folder.is_symlink(), "Check installed folder.")
    data, dirs, total = {}, set(), 0
    for p in folder.rglob("*"):
        ensure(not p.is_symlink() and p.resolve() == p, "Linked file in the installed role.")
        if p.is_dir():
            dirs.add(p)
            continue
        total += p.stat().st_size
        ensure(p.is_file() and total <= 64 * 1024 * 1024 and p.stat().st_nlink == 1, "Unexpected installed file.")
        data[p.relative_to(folder).as_posix()] = p.read_bytes()
    ensure(all(any((folder / k).is_relative_to(d) for k in data) for d in dirs), "Extra folder in the installed role.")
    return digest(data)


def stage(folder, payload):
    folder.mkdir(mode=0o700)
    for name, body in payload.items():
        target = folder / name
        ensure(target.resolve() == target and target.is_relative_to(folder), "Unexpected unit path.")
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(body)


def manage(dest, role, units, version, mode, preview):
    """A receipt owns only complete role installations. Refuse all local changes before a swap."""
    receipt = dest / (".revenue-" + role + ".json")
    ensure(receipt.resolve() == receipt and not receipt.is_symlink(), "Unexpected receipt path.")
    fresh = dict(schema="role-install/1", role=role, version=version,
                 files={k:digest(v) for k,v in units.items()})
    prior = None
    if receipt.exists():
        ensure(receipt.is_file() and receipt.stat().st_size <= 8192, "Check role receipt.")
        prior = json.loads(receipt.read_bytes())
        ensure(type(prior) is dict and set(prior) == set(fresh) and prior["schema"] == fresh["schema"]
               and prior["role"] == role and isinstance(prior["files"], dict) and set(prior["files"]) == set(units),
               "Role membership changed. Preserve this installation and choose a new destination.")
    ensure(prior or mode == "install", "No managed role here. Leave unmanaged skills untouched.")
    for key in units:
        path = dest / key
        ensure(path.resolve() == path and not path.is_symlink(), "Check role paths.")
        if prior:
            ensure(installed(path) == prior["files"][key], "Local edits found. Preserve this role and use a new destination.")
        else:
            ensure(not path.exists(), "A skill exists outside this installation. Choose a fresh destination.")
    change = prior != fresh or mode == "remove"
    ensure(not (prior and mode == "install" and change), "Use --update to replace a managed installation.")
    result = dict(role=role, version=version, action=mode if change else "unchanged", preview=preview,
                  skills=sorted(units), authority="none", external_actions=0)
    if preview or not change:
        return result
    dest.mkdir(mode=0o700, exist_ok=True)
    lock = dest / ".revenue-role.lock"
    with lock.open("xb") as handle:
        handle.write(role.encode())
    staged = None
    cleanup = True
    try:
        staged = Path(tempfile.mkdtemp(prefix=".role-", dir=dest.parent))
        backup = staged / "old"
        backup.mkdir()
        if mode != "remove":
            for key, payload in units.items():
                stage(staged / key, payload)
            (staged / receipt.name).write_text(json.dumps(fresh, sort_keys=True, indent=2)+"\n", encoding="utf8")
        moved, added = [], []
        try:
            if prior:
                ensure(json.loads(receipt.read_bytes()) == prior, "The installation changed during review.")
                for key in [*units, receipt.name]:
                    src = dest / key
                    if key in units:
                        ensure(installed(src) == prior["files"][key], "Installed contents changed.")
                    src.rename(backup / key)
                    moved.append(key)
            if mode != "remove":
                for key in [*units, receipt.name]:
                    ensure(not (dest / key).exists() and not (dest / key).is_symlink(), "A destination appeared.")
                    (staged / key).rename(dest / key)
                    added.append(key)
            for key in moved:
                if key in units:
                    ensure(installed(backup / key) == prior["files"][key], "Local edits during update.")
        except BaseException:
            cleanup = False
            for key in reversed(added):
                (dest / key).rename(staged / key)
            for key in moved:
                ensure(not (dest / key).exists(), "Restore the saved role from the private staging folder.")
                (backup / key).rename(dest / key)
            cleanup = True
            raise
    finally:
        if cleanup and staged is not None:
            shutil.rmtree(staged)
        lock.unlink()
    return result
