"""Compare localized proof points with the approved number, revision and audience."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require, index, group

OWNER = "localization operations"
NEXT = "Send only mismatched fields to a fluent reviewer and request a dated revision-specific readback."


def evaluate(t, p, cut):
    originals = index(t["claims"])
    localized = group(t["copies"], "claim", originals)
    require(localized.keys() == originals.keys(), "MISSING_LOCALE")
    output = []
    for r in t["copies"]:
        ref = originals[r["claim"]]
        issues = [k.upper() + "_DRIFT" for k in ref if k != "id" and r[k] != ref[k]]
        if not r["reviewed"]:
            issues.append("READBACK_DUE")
        output.append(finding(r["id"], issues, matched=not issues,
                              withhold=bool(issues) or ref["qualifier"] == "withhold"))
    return output, dict(matched=sum(not r["issues"] for r in output), copies=len(output),
                        affected_claims=len({r["claim"] for r, v in zip(t["copies"], output) if v["issues"]}),
                        withheld=sum(v["values"]["withhold"] for v in output))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
