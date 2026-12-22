"""Compare the mean, guaranteed floor and no-question option."""
from math import gcd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import finding, rounded, main

OWNER = "sales strategy"
NEXT = "Check all three scenario weights or leave the complete distribution unspecified."


def evaluate(t, p, cut):
    out = []
    for x in t["cases"]:
        now = x["start_min"]
        due = now + x["delay_min"]
        now_value = x["standard_minor"] if now < x["standard_until"] else 0
        standard = x["standard_minor"] if due < x["standard_until"] else 0
        premium = x["premium_minor"] if due < x["premium_until"] else 0
        yes = max(standard, premium)-x["fee_minor"]
        silence = standard-x["fee_minor"]
        top, bottom = now_value-silence, yes-silence
        divisor = gcd(top, bottom)
        weights = [x[k] for k in ("yes", "no", "silence")]
        supplied = sum(n is not None for n in weights)
        issues = ["PARTIAL_WEIGHTS"] if supplied in (1, 2) else []
        average = None
        draft = False
        if supplied == 3:
            mass = sum(weights)
            numerator = yes*x["yes"] + silence*(x["no"]+x["silence"])
            average = rounded(numerator, mass)
            draft = numerator > now_value*mass and silence >= x["minimum_minor"]
        out.append(finding(x["id"], issues, due_min=due, immediate_minor=now_value, yes_minor=yes,
                           no_minor=silence, silence_minor=silence, floor_minor=silence, mean_minor=average,
                           threshold_n=top//divisor if bottom else None,
                           threshold_d=bottom//divisor if bottom else None, consider=draft,
                           guarantee_met=max(now_value, silence) >= x["minimum_minor"]))
    return out, dict(consider=sum(r["values"]["consider"] for r in out),
                     unweighted=sum(not r["issues"] and r["values"]["mean_minor"] is None for r in out),
                     unreachable=sum(not r["values"]["guarantee_met"] for r in out),
                     incomplete=sum(bool(r["issues"]) for r in out))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
