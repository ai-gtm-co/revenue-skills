"""Local, fixed skill adapters shared by the revenue workflows."""
from functools import lru_cache
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import revenue_runtime as rt

CATALOG = {r["id"]: r for r in rt.load(ROOT / "skills.json")}
INVENTORY = rt.load(ROOT / "checks/materials.json")


def plain(path):
    path = path.absolute()
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError("Choose a regular local file")
    return path


def checked(path, files):
    key = path.relative_to(ROOT).as_posix()
    digest = sha256(plain(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    if digest != files[key]:
        raise ValueError("Review local package changes before running")


@lru_cache(maxsize=128)
def skill(name):
    if name not in CATALOG:
        raise ValueError("Unknown check")
    checked(ROOT / "tools/revenue_runtime.py", INVENTORY["common"])
    base = ROOT / "skills" / name
    files = INVENTORY["units"][name]["files"]
    script = base / "scripts/run.py"
    contract = base / "references/input.schema.json"
    checked(script, files)
    checked(contract, files)
    code = spec_from_file_location(name, script)
    module = module_from_spec(code)
    previous = sys.path[:]
    try:
        code.loader.exec_module(module)
    finally:
        sys.path[:] = previous
    return module, rt.load(contract)


def evaluate(name, data, *, aggregate=False):
    module, schema = skill(name)
    return rt.run(data, schema, module.evaluate, module.OWNER, module.NEXT, aggregate=aggregate)
