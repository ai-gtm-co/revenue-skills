"""Triage material corrections against a frozen report."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding

OWNER = "Reporting controller"
NEXT = "Confirm the frozen version and amount with the controller, then review each count change and material variance."


def evaluate(t, p, cut):
    output = []
    for row in t["reports"]:
        issues = []
        if not row["verified"] or row["freeze_min"] > p["cut_min"]:
            issues.append("CHECK_CLOSED_VERSION")
        if (not row["original_count"] and row["frozen_minor"]) or (not row["current_count"] and row["current_minor"]):
            issues.append("VALUE_WITHOUT_COUNT")
        delta = row["current_minor"] - row["frozen_minor"]
        count = row["current_count"] - row["original_count"]
        status = ("CHECK" if issues else "MATCH" if not delta and not count else
                  "ESCALATE" if p["cut_min"] - row["freeze_min"] > p["window_min"] else
                  "REOPEN" if count or abs(delta) >= p["threshold_minor"] else "SMALL")
        output.append(finding(row["id"], issues, status=status, delta_minor=None if issues else delta,
                              count_change=None if issues else count))
    proposals = [x["values"] for x in output if x["values"]["status"] == "REOPEN"]
    return output, dict(proposed=len(proposals), proposed_minor=sum(x["delta_minor"] for x in proposals),
                        expired=sum(x["values"]["status"] == "ESCALATE" for x in output),
                        small=sum(x["values"]["status"] == "SMALL" for x in output))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
