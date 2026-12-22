"""Revalue a forecast with the last visible rate at close."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, group, rounded

OWNER = "Finance systems"
NEXT = "Verify the archived rate, its direction and first publication minute with the reporting owner before aggregating."


def evaluate(t, p, cut):
    freeze = p["freeze_min"]
    require(freeze <= p["cut_min"], "REVERSED_CUTS")
    index(t["lines"], "opportunity")
    rates = group(t["rates"], "currency")
    out = []
    for row in t["lines"]:
        quotes = [q for q in rates[row["currency"]] if q["published_min"] <= freeze]
        when = max((q["observation_min"] for q in quotes), default=None)
        best = [q for q in quotes if q["observation_min"] == when]
        issues, value, age, ref = [], None, None, None
        if best:
            age = freeze - when
            q = best[0]
            if len(best) > 1 or q["published_min"] < when or not q["verified"]:
                issues.append("CHECK_RATE")
            elif age < p["ttl_min"]:
                value = rounded(row["local_minor"] * q["numerator"], q["denominator"])
                ref = q["id"]
                require(value <= 10**12, "AMOUNT_RANGE")
        out.append(finding(row["id"], issues, age_min=age, quote=ref, converted_minor=value))
    values = [x["values"]["converted_minor"] for x in out]
    return out, dict(unpriced=values.count(None), converted=sum(x is not None for x in values),
                     priced_minor=sum(x for x in values if x is not None),
                     total_minor=None if None in values else sum(values))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
