"""Run a packaged review and emit only the fields selected by its decision rule."""
import json
import os
from pathlib import Path
import subprocess
import sys


def require(ok):
    if not ok:
        raise ValueError("Inconsistent review")


def review(file, slug, owner, check, decide):
    scripts = Path(file).resolve().parent
    args = sys.argv[1:]
    demo = args == ["--demo"]
    try:
        require(args and (demo or "--demo" not in args))
        if (scripts / "run.py").is_file():
            boot = ("import sys,runpy; from pathlib import Path; sys.argv=sys.argv[1:]; "
                    "sys.path.insert(0,str(Path(sys.argv[0]).parent)); "
                    "runpy.run_path(sys.argv[0],run_name='__main__')")
            command = [sys.executable, "-I", "-B", "-S", "-c", boot, str(scripts / "run.py")]
        else:
            command = ["node", str(scripts / "run.mjs")]
        env = {k: v for k, v in os.environ.items() if k.upper() in
               {"PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "TEMP", "TMP"}}
        child = subprocess.run([*command, *args], env=env, timeout=60, capture_output=True)
        require(child.returncode == 0 and not child.stderr)
        data = json.loads(child.stdout)
        require(data["authority"] == "none" and data["mode"] == ("synthetic" if demo else "local"))
        blocked, metrics = decide(data["result"])
        require(type(blocked) is bool and isinstance(metrics, dict))
        output = dict(schema="review-handoff/1", skill=slug, mode=data["mode"], owner=owner,
                      state="HOLD" if blocked else "REVIEW", authority="none", external_actions=0,
                      metrics=metrics, next=check if blocked else
                      "Check the scope and assumptions with the decision owner before using the result.")
        print(json.dumps(output, sort_keys=True, allow_nan=False, indent=2))
    except (ValueError, KeyError, IndexError, ArithmeticError, TypeError, RecursionError,
            OSError, subprocess.SubprocessError):
        print("Review the input contract and run the underlying check locally.", file=sys.stderr)
        return 2
    return 0
