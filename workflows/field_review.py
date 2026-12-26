"""Select a blinded review sample and tally adjudicated exceptions on the same records."""
from collections import Counter
from hashlib import sha256
import re

from ops_io import csv_bytes, digest, parse, read, require, write


def register(cmd, path):
    p = cmd("pilot", "Compare two exception lists without telling the reviewer which method flagged a record.")
    p.add_argument("file", type=path)
    p.add_argument("--seed", required=True, help="Key chosen before reviewing this cut.")
    p.add_argument("--sample", type=int, default=10, help="Number per agreement group.")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=path, help="Write the private blind review sheet.")
    mode.add_argument("--verdicts", type=path, help="Score a completed review sheet.")
    p.add_argument("--minutes", type=int, nargs=2, metavar=("BASELINE", "PROPOSED"))


def pilot(args):
    raw = read(args.file)
    fields, rows, _ = parse(raw)
    require(fields == ["case_id", "baseline", "proposed", "material"] and rows and args.seed.strip()
            and 1 <= args.sample <= 10000, "Supply a comparison file, a fixed seed and a sample size.")
    data, groups = {}, {"required": [], "both": [], "neither": []}

    def order(key):
        return sha256((args.seed + "\0" + key).encode()).digest()

    for i, (key, left, right, material) in enumerate(rows, 2):
        require(re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", key) and key not in data
                and {left, right, material} <= {"0", "1"}, f"Check key and flags on row {i}.")
        group = "required" if left != right or material == "1" else "both" if left == "1" else "neither"
        data[key] = left, right, group
        groups[group].append(key)
    chosen = list(groups["required"])
    for name in ("both", "neither"):
        chosen.extend(sorted(groups[name], key=order)[:args.sample])
    chosen.sort(key=order)
    # The form binds the source and sample, but reveals no method or stratum.
    binding = digest(raw + b"\0" + "\n".join(chosen).encode())
    headers = ["case_id", "verdict", "cut_sha256"]
    report = dict(population=len(rows), selected=len(chosen), by_group={k: len(v) for k, v in groups.items()},
                  cut_sha256=binding, external_actions=0)
    if args.out:
        write(args.out, csv_bytes(headers, [[key, "", binding] for key in chosen]))
        return dict(report, next="Review each opaque ID against independent evidence. Enter issue, clear or unsure.")
    names, decisions, _ = parse(read(args.verdicts))
    require(names == headers and len(decisions) == len(chosen) and {v[0] for v in decisions} == set(chosen),
            "Review exactly the original selection.")
    tallies = {"baseline": Counter(), "proposed": Counter()}
    seen = Counter()
    for key, verdict, original in decisions:
        require(original == binding and verdict in ("issue", "clear", "unsure"), "Check verdict and original cut.")
        left, right, group = data[key]
        seen[group] += 1
        for model, flagged in zip(tallies, (left, right)):
            if verdict == "unsure":
                result = "unresolved"
            elif flagged == "1":
                result = "confirmed" if verdict == "issue" else "false_alarm"
            else:
                result = "sampled_miss" if verdict == "issue" else "cleared"
            tallies[model][result] += 1
    if args.minutes:
        require(min(args.minutes) >= 0, "Review minutes must be nonnegative.")
        report["minutes"] = dict(zip(tallies, args.minutes))
    return dict(report, state="HOLD" if tallies["proposed"]["unresolved"] else "REVIEW",
                selected_by_group=dict(seen), reviewed_counts=tallies,
                basis="Counts in the reviewed sample only. Do not extrapolate targeted disagreements.")
