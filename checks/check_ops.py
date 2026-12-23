"""Small offline replay of representative export layouts. No accounts or network."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ops
from ops_io import Stop, decode, parse, read
from ops_sources import remote

EXAMPLES = ROOT / "examples/ops"


def run(*args):
    return ops.run(ops.parser().parse_args([str(v) for v in args]))


def check():
    layouts = [
        "Record ID,Deal stage,Amount,Deal currency,Close date",
        "Id,StageName,Amount,CurrencyIsoCode,CloseDate",
        "Deal - ID,Deal - Stage,Deal - Value,Deal - Currency,Deal - Expected close date",
        "Record Id,Stage,Amount,Currency,Closing Date",
        "opportunityid,salesstagecode,estimatedvalue,isocurrencycode,estimatedclosedate",
    ]
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        source = folder / "input.csv"
        for i, header in enumerate(layouts):
            plan, out = folder / f"{i}.json", folder / f"{i}.csv"
            source.write_bytes((header + "\n0007,qualified,1320.45,EUR,2026-12-11\n").encode())
            run("inspect", source, "--target", "weekly-close", "--plan", plan)
            run("convert", source, "--plan", plan, "--approve", "--out", out)
            assert parse(read(out))[1] == [["0007", "qualified", "132045", "EUR", "2026-12-11"]]
        source.write_bytes(b"Id,Record ID,StageName,Amount\nD1,D2,open,10\n")
        matches = run("inspect", source, "--target", "weekly-close")["matches"][0]
        assert "deal_id" in matches["ambiguous"] and "currency" in matches["missing"]
        assert run("triage", EXAMPLES / "open-deals.csv", "--as-of", "2026-12-01")["flagged_rows"] == 4
        for mode, change in (("input", "NEW"), ("repaired", "CLEARED"), ("input", "REOPENED")):
            result = run("review", "data-quality", "--demo", mode, "--book", folder / "book")
            assert result["changes"] == {change: 2}
        result = run("evaluate", EXAMPLES / "ranking.csv", EXAMPLES / "outcomes.csv",
                     "--as-of", "2026-11-30T00:00:00Z", "--days", "30", "--capacity", "2")
        assert result["additional_hits_range"] == [1, 1] and result["common_picks"] == 3
    args = SimpleNamespace(source="odata", host="tenant.example", table="opportunities", live=True, limit=3)
    pages = iter([{"value": [{"id": "1"}], "@odata.nextLink": "/api/data/v9.2/opportunities?$skiptoken=two"},
                  {"value": [{"id": "2"}]}])
    assert remote(args, ["id"], lambda *_: next(pages)) == [["1"], ["2"]]
    try:
        remote(args, ["id"], lambda *_: {"value": [], "@odata.nextLink": "https://elsewhere.example/path"})
    except Stop as error:
        assert "cursor" in str(error)
    else:
        raise AssertionError("Cross-origin cursor accepted")
    print("Passed export layouts, ambiguity, queues, outcomes and cursor checks.")


if __name__ == "__main__":
    check()
