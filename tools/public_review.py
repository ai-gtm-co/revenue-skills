"""Review one local publication candidate as data. Standard library only."""
import io
import os
from pathlib import Path
import re
import stat
import struct
import sys
import zipfile
import zlib


MIB = 1024 * 1024
MAX_FILE, MAX_TOTAL, MAX_ENTRIES = 4 * MIB, 32 * MIB, 5000
DEVICE = re.compile(r"(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\.|$)")
ARCHIVE = re.compile(r"\.(?:zip|zipx|jar|whl|apk|docx|xlsx|pptx|tar|tgz|tbz2?|txz|gz|bz2|xz|7z|rar|zst|cab)$")
MAGIC = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08", b"\x1f\x8b", b"BZh", b"7z\xbc\xaf",
         b"\xfd7zXZ", b"Rar!\x1a", b"\x28\xb5\x2f\xfd", b"MSCF")
CREDENTIAL = re.compile(
    r"-----begin (?:[\w -]+ )?private key-----|\b(?:gh[pousr]_|github_pat_|xox[baprs]-|sk-(?:proj-)?|"
    r"sk_live_|rk_live_|akia|asia|aiza)[a-z0-9_-]{16,}|\beyj[\w-]{8,}\.[\w-]{8,}\.[\w-]{8,}|"
    r"\bbearer\s+[a-z0-9_.~+/-]{8,}|://[^/:\s]+:[^/@\s]+@|"
    r"(?:\b|_)(?:api[_-]?key|(?:access|refresh|auth|api|github|session|bot)[_-]?token|password|passwd|"
    r"client[_-]?secret|secret(?:[_-]?(?:access[_-]?)?key)?)['\"]?\s*[:=]\s*['\"]?[^\s'\"<>{},;]{4,}|"
    r"(?:\b|_)token['\"]?\s*[:=]\s*['\"]?[a-z0-9_.-]{16,}")
LOCAL = re.compile(
    r"file:/{2}|(?:^|[\s'\"(=:])(?:~[/\\]|[a-z]:[/\\][\w .-]*[/\\.]|\\\\[\w.-]+\\[\w$]+|"
    r"/(?:home|users|root|tmp|mnt|volumes|var|opt|srv|etc|private/(?:tmp|var))/)|"
    r"(?:%userprofile%|\$home|\$\{home\})[/\\]")
EMAIL = re.compile(r"[\w.+-]@([a-z0-9.-]{1,253}\.[a-z]{2,63})\b")
PRIVATE = re.compile(
    r"\b(?:private|confidential|production|is[_-]?private|internal[_-]?only)['\"]?\s*[:=]\s*['\"]?(?:true|1|yes)\b|"
    r"\b(?:env(?:ironment)?|mode|visibility|classification|sensitivity|dataset|source|stage)['\"]?\s*[:=]\s*"
    r"['\"]?(?:prod(?:uction)?|live|private|internal|confidential|restricted)(?![\w(-])|"
    r"\b(?:private[_-]examples?|confidential[_-]config|private[_-]config|holdout[_-](?:ids|cases|set|data)|"
    r"hidden[_-](?:cases|tests)|operator[_-](?:id|email|records?)|customer[_-](?:email|id)|"
    r"tenant[_-]id|receipt[_-]id)['\"]?\s*[:=]|"
    r"\b(?:retained_blocks|holdouts|operator_state|operator_history|operator_receipts?|production_data)['\"]?\s*:")
STATE = re.compile(
    r"\bschema['\"]?\s*[:=]\s*['\"]?(?:[\w.-]+[-_](?:receipt|state|route-history|operator-history)|"
    r"operator-(?:record|log|book|receipts)|recurring-(?:review|summary|owner)|operations-(?:review|store)|workspace(?:-map|-run)?|"
    r"route-evidence|review-route|operator-view|pipeline-(?:call|owner|week)|"
    r"inbound-standup|revenue-context|decisions|action-proposals|audience-report)/\d+")
SENSITIVE = re.compile(
    r"(?:^|[._ -])(?:private|prod|production|confidential|secrets?|credentials?|internal|"
    r"holdouts?|hidden|real|live|exports?[._-]local|local[._-]config|config[._-]local)(?:[._ -]|$)")
RECORD = re.compile(
    r"(?:^|[._ -])(?:customers?|operators?|receipts?|history|state|records?|raw|ledger|"
    r"backups?|snapshots?|dumps?|evaluations?|logs?|transcripts?|runtime|sessions?)(?:[._ -]|$)")
DATA = re.compile(r"\.(?:jsonl?|ndjson|csv|tsv|txt|ya?ml|toml|ini|xml|conf)$")
CRM = re.compile(r"(?:^|[._ -])(?:accounts?|opportunities|leads?|contacts?|deals?|crm|exports?)(?:[._ -]|$)")
FICTION = re.compile(r"\b(?:synthetic|fictional)['\"]?\s*[:=]\s*true\b|"
                     r'"mode"\s*:\s*"(?:synthetic|example)"|"(?:scope|schema)"\s*:\s*"fictional-')
# Public topic names overlap with file labels. Only the name match is ambiguous.
TOPICS = {"gtm-conversion-receipts", "gtm-receipt-lag", "gtm-holdout-integrity"}


class Invalid(Exception):
    """Messages are fixed categories, never input values."""


def require(condition, category):
    if not condition:
        raise Invalid(category)


def warnings(name, data):
    require(not ARCHIVE.search(name) and not data.startswith(MAGIC) and data[257:262] != b"ustar",
            "nested archive")
    text = data.decode("utf-8-sig").lower()
    require(not re.search(r"[\x00-\x08\x0b\x0e-\x1f\x7f]", text), "binary content")
    if CREDENTIAL.search(text) or CREDENTIAL.search(name):
        yield "possible credential"
    if LOCAL.search(text):
        yield "local path"
    if any(not domain.endswith((".example", ".invalid", ".test", ".localhost"))
           and domain not in {"example.com", "example.net", "example.org"}
           for domain in (match[1] for match in EMAIL.finditer(text))):
        yield "contact address"
    if PRIVATE.search(text):
        yield "private data marker"

    *parents, leaf = name.split("/")
    stem = leaf.rsplit(".", 1)[0]
    if (any(p in {".ssh", ".aws", ".netrc", ".npmrc", ".pypirc", "id_rsa", "id_ed25519"}
            or p in {".env", ".envrc"} or p.startswith(".env.") for p in [*parents, leaf])
            or re.search(r"\.(?:key|pem|p12|pfx|log|db|sqlite3?|bak|dump|tfstate|kdbx)$", leaf)):
        yield "private file"
    if any(p not in TOPICS and SENSITIVE.search(p) for p in [*parents, stem]):
        yield "private material"
    if any(p not in TOPICS and RECORD.search(p) for p in parents):
        yield "private folder"

    if DATA.search(leaf) or text.lstrip().startswith(("{", "[")):
        if (STATE.search(text) or re.search(r'"fictional"\s*:\s*false\b|"scope"\s*:\s*"private"', text)
                or ('"export-map/' in text and '"layout"' in text)):
            yield "saved review"
        if leaf.endswith((".csv", ".tsv")) and re.search(
                r"\b(?:customer|operator|tenant|receipt)[_ ](?:id|email)\b", text[:1024]):
            yield "operational identifier"
        # Generic table labels alone are weak evidence in examples or blank templates.
        example = "examples" in parents or "fixtures" in parents or FICTION.search(text)
        header = leaf.endswith(".csv") and "\n" not in text.rstrip("\r\n") and "," in text
        if stem not in TOPICS and RECORD.search(stem) and not (example and stem == "history" and header):
            yield "private record"
        if not example and not (header and "templates" in parents) and (
            CRM.search(stem) or stem in {"book", "report", "review", "plan", "config", "settings", "register"}
            or any(p in {"exports", "reports", "outputs", "books"} for p in parents)
            or '"recurring-config/' in text
            or re.search(r"\b(?:account|lead|contact|opportunity|deal)[_ ]id\b", text[:1024])
        ):
            yield "possible operational data"


class Review:
    def __init__(self):
        self.paths = {}
        self.entries = self.files = self.total = 0
        self.findings = []

    def add(self, name, folder, size):
        self.entries += 1
        self.total += size
        require(self.entries <= MAX_ENTRIES and 0 <= size <= MAX_FILE and self.total <= MAX_TOTAL,
                "size or count limit")
        parts = name.split("/")
        require(len(name) <= 240 and len(parts) <= 16 and re.fullmatch(r"[a-zA-Z0-9_. /-]+", name),
                "unsafe path")
        require(".git" not in name.lower().split("/"), "version control metadata")
        for index, part in enumerate(parts, 1):
            require(part and part == part.strip() and not part.endswith(".") and not DEVICE.match(part.lower()),
                    "unsafe path")
            prefix = "/".join(parts[:index])
            key = prefix.lower()
            directory = index < len(parts) or folder
            explicit = index == len(parts)
            # Account for parents that ZIP writers omit, including case and file/folder conflicts.
            if key in self.paths:
                old, was_dir, listed = self.paths[key]
                require(old == prefix and was_dir and directory and not (listed and explicit), "ambiguous path")
                explicit |= listed
            self.paths[key] = prefix, directory, explicit
        if folder:
            require(size == 0, "directory payload")
        else:
            self.files += 1

    def scan(self, name, data):
        for reason in warnings(name.lower(), data):
            self.findings.append((self.entries, reason))


def metadata(path):
    info = path.lstat()
    reparse = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    require(not stat.S_ISLNK(info.st_mode) and not reparse, "link or reparse point")
    require(stat.S_ISDIR(info.st_mode) or (stat.S_ISREG(info.st_mode) and info.st_nlink == 1), "special file")
    return info


def read(path, size):
    with path.open("rb") as source:
        data = source.read(size + 1)
    require(len(data) == size, "changed file")
    return data


def directory(root, review):
    def visit(folder):
        with os.scandir(folder) as children:
            names = []
            for entry in children:
                names.append(entry.name)
                require(len(names) + review.entries <= MAX_ENTRIES, "entry limit")
        for child in sorted(names):
            path = folder / child
            name = path.relative_to(root).as_posix()
            info = metadata(path)
            is_dir = stat.S_ISDIR(info.st_mode)
            review.add(name, is_dir, 0 if is_dir else info.st_size)
            if is_dir:
                visit(path)
            else:
                review.scan(name, read(path, info.st_size))
    visit(root)


def archive(raw, review):
    # Bound the central directory before ZipFile can allocate a list of members.
    end = raw.rfind(b"PK\x05\x06")
    require(end >= 0 and len(raw) >= end + 22, "invalid ZIP")
    disk, start, count, total, size, offset, comment = struct.unpack_from("<4H2IH", raw, end + 4)
    require(disk == start == 0 and count == total <= MAX_ENTRIES and size <= MIB and offset + size == end
            and end + 22 + comment == len(raw) and (not comment or re.fullmatch(b"[0-9a-f]{40}", raw[end+22:])),
            "unsupported ZIP directory")
    with zipfile.ZipFile(io.BytesIO(raw)) as source:
        require(len(source.infolist()) == count, "invalid ZIP count")
        cursor = 0
        for item in source.infolist():
            require(item.filename and item.orig_filename == item.filename, "unsafe path")
            folder = item.is_dir()
            name = item.orig_filename.removesuffix("/") if folder else item.orig_filename
            review.add(name, folder, item.file_size)
            mode = stat.S_IFMT(item.external_attr >> 16)
            forbidden = stat.FILE_ATTRIBUTE_REPARSE_POINT | 0x08  # DOS volume label
            if not folder:
                forbidden |= stat.FILE_ATTRIBUTE_DIRECTORY
            require(mode in (0, stat.S_IFDIR if folder else stat.S_IFREG)
                    and not item.external_attr & forbidden, "special ZIP member")
            require(item.header_offset == cursor and not item.flag_bits & ~0x800 and not item.comment
                    and (not item.extra or re.fullmatch(rb"UT\x05\x00\x01....", item.extra, re.S))
                    and item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED), "unsupported ZIP member")
            # Check local headers and the complete stream. A decoder capped at the
            # advertised size alone can silently return only a member's prefix.
            sig, _, flags, method, _, _, crc, packed, length, n, m = struct.unpack_from("<4s5H3I2H", raw, cursor)
            cursor += 30
            require(sig == b"PK\x03\x04" and (flags, method, crc, packed, length) == (
                item.flag_bits, item.compress_type, item.CRC, item.compress_size, item.file_size)
                and raw[cursor:cursor+n] == item.orig_filename.encode("ascii")
                and raw[cursor+n:cursor+n+m] == item.extra, "inconsistent ZIP header")
            cursor += n + m
            data = raw[cursor:cursor+packed]
            cursor += packed
            require(cursor <= offset, "invalid ZIP extent")
            if method == zipfile.ZIP_DEFLATED:
                decoder = zlib.decompressobj(-15)
                data = decoder.decompress(data, length + 1)
                require(decoder.eof and not decoder.unused_data, "invalid ZIP stream")
            require(len(data) == length and zlib.crc32(data) == crc, "invalid ZIP content")
            if not folder:
                review.scan(name, data)
        require(cursor == offset, "unlisted ZIP data")


def check(candidate):
    require(candidate and not candidate.replace("\\", "/").startswith("//") and "://" not in candidate,
            "local input required")
    path = Path(candidate).absolute()
    require(not path.drive.startswith("\\\\"), "local input required")
    for parent in reversed(path.parents):
        metadata(parent)
    info = metadata(path)
    review = Review()
    if stat.S_ISDIR(info.st_mode):
        directory(path, review)
    else:
        require(info.st_size <= MAX_TOTAL, "ZIP size limit")
        archive(read(path, info.st_size), review)
    require(review.files, "empty candidate")
    return review


def main(args):
    if len(args) != 1 or args[0].startswith("-"):
        print("Usage: python -I -B -S tools/public_review.py DIRECTORY_OR_ZIP")
        return 2
    try:
        review = check(args[0])
    except Invalid as error:
        print("INVALID:", error)
        return 2
    except (OSError, ValueError, OverflowError, NotImplementedError, zipfile.BadZipFile, struct.error, zlib.error):
        print("INVALID: unreadable input, unsupported ZIP or non-UTF-8 content")
        return 2
    print(f"Checked {review.files} files for selected patterns. Manual review required.")
    for index, reason in review.findings[:25]:
        print(f"WARNING entry {index}: {reason}")
    print(f"Warnings: {len(review.findings)}")
    return int(bool(review.findings))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
