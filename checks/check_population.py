"""Confirm that matching money never counts as independent identity evidence."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ops


def check():
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        source, control = base / "deals.csv", base / "report.json"
        source.write_bytes((ROOT / "examples/ops/open-deals.csv").read_bytes())
        evidence = dict(schema="report-counts/1", basis="separate_report", scope="north", as_of="2026-12-01",
                        rows=5, expected_pages=1, received_pages=1, totals={"USD": "25900.00", "EUR": "26601.00"})

        def run(*extra):
            control.write_text(json.dumps(evidence), encoding="utf-8")
            args = ["triage", str(source), "--as-of", "2026-12-01", "--scope", "north", "--control", str(control)]
            return ops.run(ops.parser().parse_args([*args, *extra]))

        preview = run()
        c = preview["coverage"]
        assert c["control"]["state"] == "COUNTS_AND_AMOUNTS_MATCH" and not c["signoff"]
        assert c["duplicate_rows"] == 2 and c["open_rows"] == 2 and c["excluded_rows"] == 3
        assert c["row_amounts"]["open"] == {"EUR": "12,200.00", "USD": "8,500.00"}
        assert run("--strict")["state"] == "UNVERIFIED"
        evidence["expected_pages"] = 2
        assert run()["coverage"]["control"]["reasons"] == ["page_count"]
        evidence.update(expected_pages=1, basis="copied_export")
        assert run()["state"] == "UNVERIFIED"
        source.write_bytes(source.read_bytes().replace(b"8500.00", b"unavailable").replace(b"D-03", b"=NO"))
        out = base / "repairs.csv"
        assert run("--out", str(out))["coverage"]["unknown_amount_rows"] == 1
        assert b"=NO" not in out.read_bytes() and b"check_amount_minor" in out.read_bytes()


if __name__ == "__main__":
    check()
    print("Currency, duplicate, scope and missing-value checks passed.")
