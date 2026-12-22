"""Trial activation review. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, group, bps, require


def evaluate(t, p, cut):
    events = group(t["events"], "trial", index(t["trials"]))
    rows, mature, activated, disputed, early = [], 0, 0, 0, 0
    for trial in t["trials"]:
        start = trial["start"]
        end = start + p["horizon_minutes"]
        complete = end <= p["cut_minute"]
        observed = events[trial["id"]]
        require(start <= p["cut_minute"] and all(start <= e["at"] <= p["cut_minute"] for e in observed),
                "TRIAL_CLOCK")
        setup = min((e["at"] for e in observed if e["kind"] == "setup" and e["at"] < end), default=None)
        values = [e["at"] for e in observed if e["kind"] == "value" and e["at"] < end]
        bad = bool(values) and (setup is None or min(values) <= setup)
        active = bool(values) and not bad
        mature += int(complete)
        disputed += int(complete and bad)
        activated += int(complete and active)
        early += int(not complete and active)
        rows.append(finding(trial["id"], ["EVENT_ORDER"] if bad else [], mature=complete,
                            activated=active if not bad else None, time_to_value=min(values)-start if active else None))
    return rows, dict(mature=mature, immature=len(rows)-mature, activated=activated, early_activations=early,
                      activation_bps=None if disputed else bps(activated, mature))


OWNER = 'product growth analytics'
NEXT = 'Verify missing setup events with the instrumentation owner before interpreting activation.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
