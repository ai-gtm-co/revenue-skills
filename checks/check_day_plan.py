"""Verify agenda constraints and same-capacity displacement against the visible CSV example."""
from argparse import Namespace
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "workflows"))
from day_plan import policy
from ops_io import Stop
from seller import brief
from workspace import load, workspace


with TemporaryDirectory() as tmp:
    target = Path(tmp) / "day"
    workspace(Namespace(folder=ROOT / "examples/seller-day", out=target, at="2026-12-01T08:00:00-06:00",
                        policy=ROOT / "examples/seller-policy.json", plan=None, prepare=None))
    graph = load(target)
    assert not graph["issues"]
    view = brief(graph, "S1", 8, True, minutes=55)
    c = view["capacity"]
    assert c["available_minutes"] == c["used_minutes"] == 25 and view["state"] == "HOLD"
    assert c["baseline"] == ["leads/L5/lead", "deals/D1/follow-up"]
    assert c["proposed"] == ["leads/L5/lead", "deals/D3/follow-up"]
    assert c["displaced"] == ["deals/D1/follow-up"] and c["blocked"][0]["key"] == "deals/D4/follow-up"
    lead, deal = view["priorities"]
    assert lead["end"] == "2026-12-01T08:10:00-06:00" and deal["start"] == "2026-12-01T08:40:00-06:00"
    assert deal["record_url"] == "https://crm.example/opportunities/D3" and deal["deal_name"] == "Region expansion"
    assert deal["exposure"] == "USD 28,000.00" and "120,000" not in deal["why"]
    graph["records"]["leads"]["L5"]["due_at"] = "2026-12-01T08:09:59-06:00"
    c = brief(graph, "S1", 8, True, minutes=55)["capacity"]
    assert c["skipped"][0]["reason"] == "MISSES_DEADLINE" and c["skipped"][0]["protected"]
    graph["records"]["activities"]["M1"]["due_at"] = "2026-12-01T07:50:00-06:00"
    c = brief(graph, "S1", 8, True, minutes=55)["capacity"]
    assert c["available_minutes"] == 35
    for base in ("http://crm.example/", "https://host.example/../", "https://other@crm.example/"):
        try:
            policy({"record_bases": {"deals": base}})
        except Stop:
            continue
        raise AssertionError("unreviewable base")
print("Passed equal-capacity comparison, same-currency exposure, held contact, deadline and meeting checks.")
