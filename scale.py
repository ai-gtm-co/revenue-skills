"""Exercise the two CRM export routes against trusted, pinned offline companions."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import connect
from agent import Problem, decode
from tools.verify_release import need


def peak_bytes():
    """Process lifetime high water mark. Run one size per interpreter."""
    if sys.platform == "win32":
        import ctypes as ct

        class Counters(ct.Structure):
            _fields_ = [("size", ct.c_ulong), ("faults", ct.c_ulong),
                        ("peak", ct.c_size_t), ("other", ct.c_size_t * 7)]

        counters = Counters()
        if not ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(-1), ct.byref(counters), ct.sizeof(counters)):
            raise OSError("Memory measurement unavailable")
        return counters.peak
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)


def machine():
    return dict(system=platform.system(), architecture=platform.machine(),
                python=platform.python_version(), logical_cpus=os.cpu_count())


def extend(folder, ids, linked):
    crm = folder / "crm-diff"
    roster = crm / "steward/roster.json"
    control = decode(roster.read_bytes())
    for side, contact in (("source", "PER009"), ("staged", "CX2")):
        export = crm / "exports" / side
        manifest = export / "manifest.json"
        batch = decode(manifest.read_bytes())
        batch["counts"]["deals"] += len(ids)
        manifest.write_text(json.dumps(batch), "utf-8")
        control[side]["ids"]["deals"].extend(ids)
        with (export / "deals.csv").open("a", encoding="utf-8", newline="") as out:
            for key in ids:
                out.write(f"{key},LOC02,{contact},18.24,EUR,Discovery,2026-11-07\n")
    roster.write_text(json.dumps(control), "utf-8")
    if linked:
        week = folder / "weekly-close"
        path = week / "control.json"
        book = decode(path.read_bytes())
        for side in ("previous", "current"):
            book[side]["ids"].extend(ids)
            with (week / (side + ".csv")).open("a", encoding="utf-8", newline="") as out:
                for key in ids:
                    out.write(f"{key},discovery,1824,EUR,2026-12-11\n")
        path.write_text(json.dumps(book), "utf-8")


def exercise(base, route, size, folder):
    linked = route == "pipeline"
    start = perf_counter()
    connect.init(base, route, folder, strict=linked)
    extend(folder, [f"F{i:06}" for i in range(size - 3)], linked)
    ready = perf_counter()
    result = connect.review(base, route, folder, strict=linked)
    steps = {s["tool"]: s for s in result["steps"]}
    states = {name: row["state"] for name, row in steps.items()}
    report = dict(state=result["state"], steps=states, prepare_seconds=ready-start,
                  review_seconds=perf_counter()-ready)
    if result["state"] in ("UNVERIFIED", "INVALID"):
        report["failures"] = {k: v.get("reason") for k, v in steps.items() if v["state"] in ("UNVERIFIED", "INVALID")}
        if linked:
            report["population"] = steps["weekly-close"]["population"]["reasons"]
        return report
    need(result["state"] == states["crm-diff"] == "HOLD" and set(steps) == set(connect.ROUTES[route]),
         "Unexpected route result.")
    if linked:
        proof = steps["weekly-close"]["population"]
        need(proof["state"] == "REVIEW" and proof["counts"] == dict(source=size, staged=size, current=size)
             and proof["differences"] == [] and len(set(proof["ids_sha256"].values())) == 1
             and all(proof["currency_minor"]["EUR"][k] == 1824 * (size - 2)
                     for k in ("source", "staged", "current")), "Population mismatch.")
        report["population"] = proof["counts"]
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tools-dir", type=Path, required=True)
    cli.add_argument("--size", type=int, choices=(1000, 10000, 100000), default=1000)
    args = cli.parse_args()
    results = {}
    start = perf_counter()
    with TemporaryDirectory() as tmp:
        for route in ("quality", "pipeline"):
            try:
                results[route] = exercise(args.tools_dir.resolve(), route, args.size, Path(tmp).resolve() / route)
            except (Problem, ValueError, KeyError, TypeError, OSError, MemoryError, subprocess.SubprocessError) as exc:
                reason = exc.data["reason"] if isinstance(exc, Problem) else type(exc).__name__
                results[route] = dict(state="UNVERIFIED", reason=reason)
    print(json.dumps(dict(schema="route-scale/1", rows=args.size, routes=results, machine=machine(),
                          seconds=perf_counter()-start, parent_peak_bytes=peak_bytes(),
                          authority="none", external_actions=0), indent=2))
    return 0 if all(r["state"] == "HOLD" for r in results.values()) else 4


if __name__ == "__main__":
    raise SystemExit(main())
