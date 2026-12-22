"""Check which CRM site a source actually supports."""
from pathlib import Path
import sys
import re

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, require

OWNER = "CRM data stewardship"
NEXT = "Ask the CRM steward for the operating site and confirm the proposed account against its active branch."


def domain(text):
    host = text.removesuffix(".").lower()
    require("." in host and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", x)
                                for x in host.split(".")), "INVALID_DOMAIN")
    return host


def evaluate(t, p, cut):
    sites = {}
    for row in t["directory"]:
        key = domain(row["domain"]), row["region"], row["site"]
        require(key not in sites, "REPEATED_SITE")
        sites[key] = row
    output = []
    for r in t["targets"]:
        host = domain(r["domain"])
        options = [row for (net, area, site), row in sites.items() if row["active"] and net == host
                   and area == r["region"] and (r["site"] is None or r["site"] == site)]
        issues = []
        if len(options) != 1:
            issues.append("AMBIGUOUS" if options else "NO_SITE")
        elif options[0]["account"] != r["account"]:
            issues.append("WRONG_ACCOUNT")
        output.append(finding(r["id"], issues, matches=len(options),
                              site=None if issues else options[0]["site"]))
    bad = sum(bool(x["issues"]) for x in output)
    return output, dict(unresolved=bad, resolved=len(output)-bad,
                        collisions=sum("AMBIGUOUS" in x["issues"] for x in output))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
