"""Account identity exceptions. Use local reviewed exports only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding, index, require, defaultdict


def evaluate(t, p, cut):
    proof = index(t["register"])
    require(proof.keys() == index(t["records"]).keys(), "SITE_COVERAGE")
    require(len({(r["source"], r["external"]) for r in t["records"]}) == len(proof), "SOURCE_KEY")
    links, reverse = defaultdict(set), defaultdict(set)
    for r in t["records"]:
        v = proof[r["id"]]
        site = (v["entity"], v["site"])
        links[r["master"]].add(site)
        reverse[site].add(r["master"])
    conflicts = {m for m, sites in links.items() if len(sites) > 1}
    split = {m for masters in reverse.values() if len(masters) > 1 for m in masters}
    rows = []
    for r in t["records"]:
        master = r["master"]
        issues = ["MERGED_SITES"] if master in conflicts else []
        if master in split:
            issues.append("SPLIT_SITE")
        rows.append(finding(r["id"], issues, master=master))
    return rows, dict(ambiguous_masters=len(conflicts | split), source_records=len(rows),
                      distinct_sites=len(reverse))


OWNER = 'the CRM identity steward'
NEXT = 'Reconcile the source-to-site register and confirm the mapping with its independent owner.'


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
