"""Rehearse a terms review, a reviewer change and an unrelated branch packet offline."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import connect
from connect import init, review
from agent import Problem


def write(path, obj):
    path.write_text(json.dumps(obj), encoding="utf-8")


def check(base):
    # A relative parent must select the same pinned bytes as its absolute equivalent.
    relative = os.path.relpath(base, ROOT)
    result = subprocess.run([sys.executable, "-I", "-B", "-S", "replay.py", "terms", "--stage", "after",
                             "--tools-dir", relative], cwd=ROOT, capture_output=True, timeout=90)
    replay = json.loads(result.stdout)
    assert result.returncode == 3 and replay["state"] == "HOLD" and replay["focus_state"] == "REVIEW", replay
    assert replay["authority"] == "none" and replay["external_actions"] == 0
    with TemporaryDirectory() as work:
        tmp = Path(work)
        folder = tmp / "terms"
        init(base, "terms", folder, strict=True)
        ref = tmp / "independent.json"
        register = json.loads((connect.checkout(base, "deal-desk") / "examples/reviewed-offer.json").read_bytes())
        write(ref, register)

        def run(expected, prior=None):
            result = review(base, "terms", folder, ref, prior)
            assert result["state"] == expected, result
            for item in [result, *result["steps"]]:
                assert item["authority"] == "none" and item["external_actions"] == 0
            return result

        original = run("HOLD")
        proof = original["receipt"]
        assert proof["relationship"]["state"] == "SHARED_CONTEXT"
        assert [r["state"] for r in proof["steps"]] == ["REVIEW", "HOLD"]
        receipt = tmp / "receipt.json"
        write(receipt, original)
        assert run("HOLD", receipt) == original
        path = folder / "context.json"
        frozen_context = path.read_bytes()
        ctx = json.loads(frozen_context)
        # A malformed owner cannot leak into an agent task or trigger a companion call.
        for invalid in ({"deal-desk": ""}, {"deal-desk": 1}, {"wrong-tool": "reviewer-1"},
                        {"deal-desk": "a/b"}, {"deal-desk": ["reviewer-1"]}):
            write(path, dict(ctx, assignments=invalid))
            with patch.object(connect, "call", side_effect=AssertionError("reviewed an invalid assignment")):
                try:
                    review(base, "terms", folder, ref)
                except Problem as err:
                    assert err.data["reason"] == "CONTEXT" and "actions" not in err.data
                else:
                    raise AssertionError("Invalid assignment accepted")
        write(path, dict(ctx, revision="review-2"))
        expired = run("UNVERIFIED", receipt)
        assert expired["reason"] == "STALE_RECEIPT" and not expired["actions"] and not expired["steps"]
        path.write_bytes(frozen_context)
        edited = json.loads(receipt.read_bytes())
        edited["receipt"]["steps"][0]["owner"] = "reviewer-3"
        changed = tmp / "changed.json"
        write(changed, edited)
        altered = run("UNVERIFIED", changed)
        assert altered["reason"] == "RECEIPT_MISMATCH" and not altered["steps"] and "receipt" not in altered

        call = connect.call
        def revise_during_review(*args):
            outcome = call(*args)
            write(path, dict(ctx, revision="review-2"))
            return outcome

        with patch.object(connect, "call", side_effect=revise_during_review):
            unstable = run("UNVERIFIED")
        assert unstable["reason"] == "INPUT_CHANGED" and not unstable["actions"] and not unstable["steps"]
        assert unstable["pending"] == ["deal-desk", "approval-graph"] and "receipt" not in unstable
        ctx["assignments"]["deal-desk"] = "reviewer-2"
        write(path, ctx)
        assert run("UNVERIFIED", receipt)["reason"] == "STALE_RECEIPT"
        second = run("HOLD")["receipt"]
        assert second["evidence_sha256"] != proof["evidence_sha256"]
        assert second["steps"][0]["owner"] == "reviewer-2"
        assert second["steps"][0]["task_key"] == proof["steps"][0]["task_key"]
        # A valid offer for another deal cannot borrow this branch's approval.
        register["offer"]["object"] = register["context"]["object"] = ctx["case_id"] = "deal-0000000000000007"
        write(folder / "deal-desk/offer.json", register["offer"])
        write(path, ctx)
        write(ref, register)
        unrelated = run("UNVERIFIED")
        assert [s["state"] for s in unrelated["steps"]] == ["REVIEW", "HOLD"]
        assert unrelated["reason"] == "RELATIONSHIP_UNVERIFIED"
        assert unrelated["receipt"]["approval"] == "NOT_GRANTED"
        print("Replay, assignment, withheld results, revision, owner transfer and unrelated object checks passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--tools-dir", default=ROOT.parent)
    check(Path(os.path.abspath(parser.parse_args().tools_dir)))
