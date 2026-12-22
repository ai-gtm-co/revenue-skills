"""Summarize the local review for crm reporting."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff_runtime import review, require


def decide(r):
    bridges = r["bridge"]
    require(all(c["residual"] == 0 and c["opening"] + sum(c["flows"].values()) == c["closing"] for c in bridges.values()))
    exceptions = [c for c in r["changes"] if c["reason"] in ("appeared", "disappeared")]
    by_currency = {k: {reason: c["flows"].get(reason, 0) for reason in ("appeared", "disappeared")}
                   for k, c in bridges.items()}
    return bool(exceptions), dict(unit=r["unit"], unexplained_legs=len(exceptions), currency_flows=by_currency)


if __name__ == "__main__":
    raise SystemExit(review(__file__, 'gtm-pipeline-bridge', 'CRM reporting',
                            'Check the missing deal IDs against the source history and the frozen filter definitions.', decide))
