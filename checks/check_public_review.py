"""Offline checks with invented inputs. No Git checkout or companion tools required."""
from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import public_review as review


def packed(items, method=zipfile.ZIP_DEFLATED):
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", method) as archive:
        for name, data in items:
            archive.writestr(name, data)
    return buffer.getvalue()


class PublicReview(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        self.folder = self.root / "UnprintedCandidate"
        self.folder.mkdir()
        self.file = self.root / "UnprintedCandidate.zip"

    def result(self, path, code):
        out = StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            actual = review.main([str(path)])
        self.assertEqual(actual, code, out.getvalue())
        self.assertNotIn("unprinted", out.getvalue().lower())
        self.assertNotIn(str(self.root), out.getvalue())
        return out.getvalue()

    def zipped(self, items, code=2):
        self.file.write_bytes(packed(items))
        return self.result(self.file, code)

    def test_fictional_directory_and_archive(self):
        examples = [
            ("guide.md", "Use a private folder. Review the holdout method."),
            ("examples/leads.csv", "lead_id,email\nL7,desk@orbit.example\n"),
            ("examples/settings.json", '{"scope":"fictional-desk"}'),
            ("records-demo.py", 'raise SystemExit("UnprintedPayload")'),
            ("accounts.json", '{"fictional":true,"account_id":"demo"}'),
            ("templates/accounts.csv", "account_id,owner\n"),
        ]
        for name, data in examples:
            target = self.folder / name
            target.parent.mkdir(exist_ok=True)
            target.write_text(data, encoding="utf-8")
        self.assertIn("6 files", self.result(self.folder, 0))
        self.zipped([("package/", "")] + [("package/" + k, v) for k, v in examples], 0)
        self.assertEqual(set(self.root.iterdir()), {self.folder, self.file})

    def test_sensitive_names(self):
        for name in (".env.staging", ".ssh/config", "sample.pem", "cache.sqlite", "operator-notes.json",
                     "exports-local/table.csv", "records/part.txt", "review-history.jsonl", "state.json",
                     "receipts/001.json", "customer-export.csv", "examples/private/sample.md",
                     "config.production.toml", "confidential.yaml", "holdouts/items.csv", "hidden-cases.json",
                     "private-examples/one.txt", "leads.csv", "exports/snapshot.csv", "config.local.json"):
            with self.subTest(name=name):
                self.zipped([("UnprintedFolder/" + name, "UnprintedPayload")], 1)

    def test_strong_markers_even_in_examples(self):
        value = "UnprintedPayload" * 2

        def record(field, item):
            return json.dumps({field: item})

        for data in (
            "ghp_" + value, "sk-" + value, "AKIA" + value, "Bearer " + value,
            "-----BEGIN " + "OPENSSH PRIVATE KEY-----", "api_key=" + value,
            record("AWS_SECRET_ACCESS_KEY", value), record("password", value), "https://" + "reader:" + value + "@host.example",
            "D:" + "\\Users\\UnprintedUser\\work", "/" + "home/UnprintedUser/run", "~" + "/UnprintedUser",
            "file:" + "///UnprintedUser", value + "@" + "unprinted.tld",
            record("environment", "production"),
            record("private", True), record("visibility", "confidential"),
            record("operator_id", value), record("customer_id", value),
            record("private_examples", [value]), record("holdout_ids", [value]),
            *(json.dumps({"schema": schema, "fictional": True}) for schema in
              ("review-route-history/1", "export-receipt/1", "recurring-review/1", "operator-view/1",
               "workspace/1", "operations-store/1", "pipeline-call/1")),
        ):
            with self.subTest(index=len(data)):
                self.zipped([("examples/UnprintedFile.json", data)], 1)
        self.zipped([("examples/UnprintedFile.csv", "operator_id,name\nX,UnprintedPayload")], 1)

    def test_cli_redaction_and_explicit_input(self):
        (self.folder / "UnprintedName.md").write_text("password=" + "UnprintedValue", encoding="utf-8")
        for args, code in (([], 2), ([self.folder], 1), ([self.folder, self.file], 2), ([self.file], 2)):
            p = subprocess.run([sys.executable, "-I", "-B", "-S", TOOLS / "public_review.py", *args],
                               cwd=self.root, capture_output=True, timeout=15)
            self.assertEqual((p.returncode, p.stderr), (code, b""))
            self.assertNotIn(b"Unprinted", p.stdout)
        self.result("https://unprinted.invalid/example.zip", 2)
        self.result("//unprinted/share", 2)

    def test_unsafe_paths_and_collisions(self):
        for name in ("../outside", "a/../outside", "a//b", "./b", "a/./b", "/rooted", "C:/rooted",
                     "name:stream", "COM1.csv", "AUX", "end. ", "dir./x", "a/\n", ".git/config",
                     "x" * 241, "a/" * 16 + "x"):
            with self.subTest(name=name):
                self.zipped([(name, "UnprintedPayload")])
        for a, b in (("A", "a"), ("A/one", "a/two"), ("a", "a/child"), ("a/b", "a"), ("a/", "a")):
            self.zipped([(a, ""), (b, "")])
        self.zipped([("dir/", "unexpected")])
        self.file.write_bytes(packed([("ab", "1"), ("cd", "2")]).replace(b"cd", b"ab"))
        self.result(self.file, 2)
        # ZipFile normalizes separators on Windows. Put the raw bytes in both headers.
        for name in (b"a\x00bb", b"a\\bb"):
            self.file.write_bytes(packed([("aabb", "x")]).replace(b"aabb", name))
            self.result(self.file, 2)

    def test_special_entries(self):
        for mode in (stat.S_IFLNK, stat.S_IFIFO, stat.S_IFSOCK, stat.S_IFDIR):
            member = zipfile.ZipInfo("UnprintedName")
            member.external_attr = (mode | 0o644) << 16
            self.zipped([(member, "UnprintedPayload")])
        member = zipfile.ZipInfo("UnprintedName")
        member.external_attr = stat.FILE_ATTRIBUTE_REPARSE_POINT
        self.zipped([(member, "payload")])

    def test_linked_files(self):
        target = self.root / "outside"
        target.write_text("UnprintedPayload", encoding="utf-8")
        try:
            os.link(target, self.folder / "hard")
        except OSError:
            self.skipTest("Hard links unavailable")
        self.result(self.folder, 2)

    def test_reparse_point(self):
        with patch.object(Path, "lstat") as info:
            info.return_value.st_mode = stat.S_IFLNK
            info.return_value.st_file_attributes = 0
            with self.assertRaises(review.Invalid):
                review.metadata(self.folder)
            info.return_value.st_mode = stat.S_IFDIR
            info.return_value.st_file_attributes = stat.FILE_ATTRIBUTE_REPARSE_POINT
            with self.assertRaises(review.Invalid):
                review.metadata(self.folder)

    def test_symlink(self):
        try:
            (self.folder / "cycle").symlink_to(self.folder, target_is_directory=True)
        except OSError:
            self.skipTest("Symbolic links unavailable")
        self.result(self.folder, 2)
        self.result(self.folder / "cycle", 2)

    def test_nested_archive_and_opaque_content(self):
        for name, payload in (("nested.ZIP", "text"), ("notes", packed([("one", "text")])),
                              ("data.tgz", "text"), ("notes", b"\x1f\x8b"), ("archive", b" " * 257 + b"ustar"),
                              ("data", b"\xff"), ("text", b"a\x00b")):
            self.zipped([(name, payload)])
        (self.folder / "hidden").write_bytes(packed([("one", "text")]))
        self.result(self.folder, 2)

    def test_bounds_and_invalid_archives(self):
        self.result(self.folder, 2)
        self.zipped([])
        self.zipped([("empty/", "")])
        self.zipped([("big", b"a" * (review.MAX_FILE + 1))])
        with patch.object(review, "MAX_ENTRIES", 1):
            self.zipped([("one", "a"), ("two", "b")])
        with patch.object(review, "MAX_TOTAL", 1024):
            self.zipped([("one", "a" * 600), ("two", "b" * 600)])
            (self.folder / "big").write_bytes(b"a" * 1025)
            self.result(self.folder, 2)
        raw = packed([("file", "UnprintedPayload")], zipfile.ZIP_STORED)
        for bad in (raw[:-1], raw + b"junk", b"junk" + raw, raw.replace(b"Payload", b"Changed"),
                    packed([("test", "")], zipfile.ZIP_BZIP2), b"UnprintedPayload"):
            self.file.write_bytes(bad)
            self.result(self.file, 2)
        for field, local, central, value in (("H", 6, 8, 1), ("I", 22, 24, 1)):
            bad = bytearray(packed([("file", "UnprintedPayload")]))
            struct.pack_into("<" + field, bad, local, value)
            struct.pack_into("<" + field, bad, bad.index(b"PK\x01\x02") + central, value)
            self.file.write_bytes(bad)
            self.result(self.file, 2)


if __name__ == "__main__":
    unittest.main()
