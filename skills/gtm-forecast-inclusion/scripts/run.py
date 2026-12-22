"""Check stage, confidence and fiscal boundaries at close."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index

OWNER = "Sales operations"
NEXT = "Ask sales operations to confirm the effective period and the frozen stage and probability for disputed lines."


def evaluate(t, p, cut):
    require(p["freeze_min"] <= p["cut_min"], "REVERSED_CUTS")
    require(len(t["calendar"]) == 1, "PERIOD")
    period = t["calendar"][0]
    require(period["start"] < period["end"], "PERIOD")
    index(t["lines"], "opportunity")
    out = []
    for row in t["lines"]:
        stage, chance = row["stage"], row["probability_bps"]
        valid = row["verified"] and (stage not in ("won", "lost") or chance == (10000 if stage == "won" else 0))
        action = ("CHECK" if not valid else
                  "OUTSIDE" if not period["start"] <= row["close"] < period["end"] else
                  stage.upper() if stage in ("won", "lost") else
                  "OPEN" if chance >= p["floor_bps"] else "BELOW")
        out.append(finding(row["id"], [] if valid else ["CHECK_STAGE"], bucket=action,
                           weight_bps=chance if action in ("OPEN", "WON") else 0))
    states = [x["values"]["bucket"] for x in out]
    return out, dict(open_lines=states.count("OPEN"), won=states.count("WON"),
                     below=states.count("BELOW"), outside=states.count("OUTSIDE"))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
