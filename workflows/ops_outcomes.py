"""Replay two capacity-constrained rankings on the same dated candidate sets."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from ops_io import digest, parse, read, require, write
from ops_map import NATIVE


def instant(raw):
    value = datetime.fromisoformat(raw)
    require("T" in raw and value.tzinfo is not None, "Use ISO timestamps with offsets.")
    return value.astimezone(timezone.utc)


def evaluate(args):
    require(1 <= args.days <= 3650 and args.capacity > 0, "Supply a positive capacity and horizon.")
    as_of = instant(args.as_of)
    windows = defaultdict(dict)
    cuts, labels, hashes = {}, {}, {}
    for kind, path in (("ranking", args.ranking), ("outcomes", args.outcomes)):
        data = read(path)
        hashes[kind] = digest(data)
        headers, rows, _ = parse(data)
        require(headers == NATIVE[kind].split(), "Use the ranking and outcomes target columns in order.")
        for window, ref, stamp, *values in rows:
            require(window.strip() == window and ref.strip() == ref and window and ref, "Use stable IDs and windows.")
            at = instant(stamp)
            if kind == "ranking":
                require(at <= as_of and cuts.setdefault(window, at) == at and ref not in windows[window],
                        "Use one historical scoring time and one prediction per ID per window.")
                pair = tuple(Decimal(v) for v in values)
                require(all(p.is_finite() and 0 <= p <= 1 for p in pair), "Use probabilities between zero and one.")
                windows[window][ref] = pair
            else:
                key = window, ref
                require(window in cuts and ref in windows[window] and key not in labels and values[0] in ("0", "1"),
                        "Outcomes need a unique matching prediction and a binary label.")
                require(at >= cuts[window] + timedelta(days=args.days),
                        "Use outcomes confirmed after the full horizon, without early or leaked labels.")
                labels[key] = int(values[0]) if at <= as_of else None
    require(windows, "Supply at least one candidate.")
    details, mature, unknown, total, slots, tied = [], 0, 0, 0, 0, 0
    hits, errors, missed = [0, 0], [Decimal(0), Decimal(0)], [0, 0]
    overlap = uncertain_both = 0
    for window, candidates in sorted(windows.items()):
        if cuts[window] + timedelta(days=args.days) > as_of:
            continue
        mature += 1
        size = min(args.capacity, len(candidates))
        selected = []
        for side in (0, 1):
            order = sorted(candidates, key=lambda key: (-candidates[key][side], key))
            if size < len(order) and candidates[order[size - 1]][side] == candidates[order[size]][side]:
                tied += 1
            selected.append(set(order[:size]))
        slots += size
        overlap += len(selected[0] & selected[1])
        for ref, probs in sorted(candidates.items()):
            label = labels.get((window, ref))
            total += 1
            unknown += label is None
            flags = [ref in group for group in selected]
            uncertain_both += int(label is None and all(flags))
            for i in (0, 1):
                if label is not None:
                    errors[i] += (probs[i] - label) ** 2
                    hits[i] += int(flags[i]) * label
                elif flags[i]:
                    missed[i] += 1
            if args.out:
                details.append(dict(window=window, id=ref, agent_selected=flags[0], baseline_selected=flags[1],
                                    outcome=label))
    known = total - unknown

    def report(i):
        return dict(confirmed_hits=hits[i], pending_picks=missed[i],
                    precision_range=[round(x / slots, 5) for x in (hits[i], hits[i] + missed[i])] if slots else None,
                    brier_known=round(float(errors[i] / known), 6) if known else None)

    delta = hits[0] - hits[1]
    result = dict(state="REVIEW" if mature and not unknown and not tied and mature == len(windows) else "HOLD",
                  mature_windows=mature, waiting_windows=len(windows) - mature, candidates=total,
                  labeled=known, unresolved=unknown, slots=slots, common_picks=overlap, cutoff_ties=tied,
                  agent=report(0), baseline=report(1),
                  additional_hits_range=[delta - missed[1] + uncertain_both, delta + missed[0] - uncertain_both]
                  if slots else None,
                  next="Review changed picks and missing labels. Historical performance does not establish causal lift.")
    if args.out:
        write(args.out, dict(schema="ranking-replay/1", inputs=hashes, cutoff=args.as_of, days=args.days,
                             capacity=args.capacity, result=result, candidates=details))
    return result
