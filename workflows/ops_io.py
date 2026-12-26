"""Private files and bounded, value-preserving reads for revenue exports."""
import csv
import io
import json
import os
import posixpath
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 32 * 1024 * 1024
ROWS = 200_000


class Stop(ValueError):
    """Only pass fixed messages and coordinates here. No file or record contents."""


def require(ok, message):
    if not ok:
        raise Stop(message)


def private(path):
    require(path == path.resolve() and not path.is_relative_to(ROOT)
            and not any((p / ".git").exists() for p in [path, *path.parents]),
            "Choose a private destination outside repositories and links.")
    return path


def read(path):
    require(path == path.resolve() and path.is_file() and path.stat().st_size <= LIMIT,
            "Choose a regular local file up to 32 MiB.")
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    require(len(data) <= LIMIT, "Split the input file.")
    return data


def write(path, data):
    data = data if isinstance(data, bytes) else (json.dumps(data, indent=2, allow_nan=False) + "\n").encode()
    require(len(data) <= LIMIT, "Split the output into smaller files.")
    with os.fdopen(os.open(private(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY
                           | getattr(os, "O_BINARY", 0), 0o600), "wb") as handle:
        handle.write(data)


def digest(data):
    return sha256(data).hexdigest()


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON property.")
    return obj


def decode(data, strings=False):
    def invalid(_):
        raise Stop("Non-finite number.")
    return json.loads(data, object_pairs_hook=unique, parse_constant=invalid,
                      parse_float=str if strings else float, parse_int=str if strings else int)


def csv_bytes(headers, rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    for n, row in enumerate([headers, *rows]):
        require(all(not re.match(r"[=+@\-＝＋－＠]", str(v).lstrip()) and
                    not any(ord(c) < 32 for c in str(v)) for v in row),
                f"Unsafe spreadsheet cell in output row {n + 1}. Omit or correct the field.")
        writer.writerow(row)
    return out.getvalue().encode("utf-8")


def normalized(name):
    return unicodedata.normalize("NFKC", name).casefold().strip()


def table(headers, rows):
    require(0 < len(headers) <= 512 and all(0 < len(h.strip()) <= 240 and h.isprintable() for h in headers)
            and len(set(map(normalized, headers))) == len(headers),
            "Use one complete header row with unique labels. Check --header-row and --delimiter.")
    require(len(rows) <= ROWS and len(headers) * len(rows) <= 3_000_000, "Split the export into smaller batches.")
    for n, row in enumerate(rows, 2):
        require(len(row) == len(headers), f"Unexpected width at logical row {n}. Remove headings or subtotals.")
    return headers, rows


def flatten(row, prefix=""):
    require(isinstance(row, dict) and row, "Expected JSON objects.")
    for key, value in row.items():
        name = prefix + key
        if isinstance(value, dict) and value:
            yield from flatten(value, name + ".")
        else:
            if isinstance(value, (list, dict, bool)):
                value = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
            yield name, "" if value is None else value


def records(items):
    names, data = {}, []
    for item in items:
        row = unique(list(flatten(item)))
        names.update(dict.fromkeys(row))
        require(len(names) <= 512 and len(data) < ROWS and len(names) * (len(data) + 1) <= 3_000_000,
                "Split the export or select fewer properties.")
        data.append(row)
    return table(list(names), [[row.get(h, "") for h in names] for row in data])


def workbook(data, sheet, start):
    """Read stored values only. Never fetch external parts or run formulas."""
    with zipfile.ZipFile(io.BytesIO(data)) as book:
        require(len(book.filelist) <= 2000 and len(set(book.namelist())) == len(book.filelist)
                and sum(e.file_size for e in book.filelist) <= 64 * 1024 * 1024,
                "Use a smaller workbook with unique parts.")

        def xml(name):
            source = book.read(name)
            require(b"\x00" not in source and b"<!" not in source, "Use a plain workbook without declarations.")
            return ET.fromstring(source)

        root = xml("xl/workbook.xml")
        choices = root.findall("./{*}sheets/{*}sheet")
        require(1 <= sheet <= len(choices), f"Select --sheet from 1 to {len(choices)}.")
        chosen = choices[sheet - 1]
        require(chosen.get("state", "visible") == "visible", "Choose a visible sheet.")
        rel = next(v for k, v in chosen.items() if k.endswith("}id"))
        target = next(t for t in xml("xl/_rels/workbook.xml.rels") if t.get("Id") == rel)
        path = posixpath.normpath(posixpath.join("xl", target.get("Target"))).lstrip("/")
        require(path.startswith("xl/worksheets/") and "TargetMode" not in target.attrib, "Expected a local worksheet.")
        cells = xml(path)
        require(cells.find(".//{*}mergeCell") is None, "Unmerge cells or save a details-only export.")

        def words(e):
            return "".join(t.text or "" for t in e.iterfind(".//{*}t"))

        strings = [words(t) for t in xml("xl/sharedStrings.xml")] if "xl/sharedStrings.xml" in book.namelist() else []
        matrix = []
        for index, row in enumerate(cells.findall("./{*}sheetData/{*}row"), 1):
            if int(row.get("r", index)) < start:
                continue
            values = []
            for cell in row.findall("{*}c"):
                col = 0
                for c in re.fullmatch(r"([A-Z]{1,3})\d+", cell.get("r", "")).group(1):
                    col = col * 26 + ord(c) - 64
                require(len(values) < col <= 512, "Check worksheet column order or width.")
                kind = cell.get("t", "n")
                require(cell.find("{*}f") is None and kind != "e",
                        f"Replace formulas or errors with verified values on sheet row {index}.")
                val = cell.findtext("{*}v", "")
                if kind == "s":
                    require(val.isdigit(), "Invalid shared string.")
                    val = strings[int(val)]
                elif kind == "inlineStr":
                    val = words(cell)
                elif kind == "b":
                    val = {"0": "false", "1": "true"}[val]
                elif kind == "n":
                    require(len(re.sub(r"\D", "", val)) <= 15 and "e" not in val.casefold(),
                            "Potential precision loss. Export long identifiers as text.")
                values.extend([""] * (col - len(values) - 1) + [val])
            if any(values):
                if matrix:
                    require(len(matrix) <= ROWS and len(matrix) * len(matrix[0]) <= 3_000_000, "Split the sheet.")
                    values += [""] * (len(matrix[0]) - len(values))
                matrix.append(values)
        require(matrix, "No data on selected sheet.")
        prop = root.find("{*}workbookPr")
        epoch = "1904" if prop is not None and prop.get("date1904") in ("1", "true") else "1900"
        return (*table(matrix[0], matrix[1:]), {"format": "xlsx", "sheet": sheet, "sheets": len(choices),
                                                "header_row": start, "epoch": epoch})


def complete_page(obj, count):
    """Reject common partial-page indicators before flattening a record collection."""
    message = "Complete pagination and reconcile the record count before converting the export."
    extra = obj.get("additional_data") or {}
    require(isinstance(extra, dict), message)
    for group in (obj, obj.get("paging"), obj.get("pagination"), obj.get("info"), obj.get("meta"),
                  extra.get("pagination")):
        if not group:
            continue
        require(isinstance(group, dict), message)
        require(not any(group.get(k) for k in ("@odata.nextLink", "nextRecordsUrl", "next", "nextLink",
                                                "nextPageToken", "next_page_token", "next_cursor", "nextCursor")),
                message)
        for key in ("hasMore", "has_more", "more_records", "more_items_in_collection"):
            require(str(group.get(key, False)).casefold() in ("false", "0", "none"), message)
        if "done" in group:
            require(str(group["done"]).casefold() in ("true", "1"), message)
        for key in ("totalSize", "total_count", "totalCount", "@odata.count", "total"):
            if group.get(key) is not None:
                value = str(group[key])
                require(value.isascii() and value.isdigit() and int(value) == count, message)


def parse(data, *, header_row=1, sheet=1, encoding="auto", delimiter="auto", deal_report=False):
    try:
        return parse_table(data, header_row=header_row, sheet=sheet, encoding=encoding,
                           delimiter=delimiter, deal_report=deal_report)
    except csv.Error:
        raise Stop("Check CSV quoting, delimiter and field length. No partial rows were accepted.") from None


def parse_table(data, *, header_row, sheet, encoding, delimiter, deal_report=False):
    require(header_row >= 1 and sheet >= 1, "Sheet and header row numbers start at one.")
    if data.startswith(b"PK\x03\x04"):
        return workbook(data, sheet, header_row)
    require(not data.startswith(b"\xd0\xcf\x11\xe0"), "Save a legacy workbook as XLSX or UTF-8 CSV.")
    if encoding == "auto":
        encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    body = data.decode(encoding)
    require("\x00" not in body, "Check the export encoding.")
    if body.lstrip().startswith(("[", "{")):
        try:
            obj = decode(body, True)
        except json.JSONDecodeError:
            obj = [decode(line, True) for line in body.splitlines() if line.strip()]
        if isinstance(obj, dict):
            arrays = [obj[k] for k in ("records", "value", "results", "data", "items")
                      if isinstance(obj.get(k), list)]
            require(len(arrays) <= 1, "Select one record array.")
            if arrays:
                complete_page(obj, len(arrays[0]))
            obj = arrays[0] if arrays else [obj]
        return (*records(obj), {"format": "json"})
    lines = body.splitlines(keepends=True)
    require(header_row <= len(lines), "Check --header-row.")
    lines = lines[header_row - 1:]
    if delimiter == "auto":
        sep = re.fullmatch(r"sep=([,;|\t])", lines[0].rstrip("\r\n"), re.I)
        if sep:
            delimiter = sep[1]
            lines = lines[1:]
        else:
            scores = {c: len(next(csv.reader(lines[:1], delimiter=c), [])) for c in ",;\t|"}
            best = max(scores.values())
            require(best <= 1 or list(scores.values()).count(best) == 1, "Specify --delimiter.")
            delimiter = max(scores, key=scores.get)
    rows = []
    for row in csv.reader(lines, delimiter=delimiter, strict=True):
        if row:
            require(len(rows) <= ROWS and len(row) <= 512 and len(rows) * len(row) <= 3_000_000,
                    "Split the export into smaller batches.")
            rows.append(row)
    require(rows, "No header row.")
    layout = {"format": "delimited", "encoding": encoding, "delimiter": delimiter, "header_row": header_row}
    if deal_report and len(rows) > 2 and len(rows[0]) >= 4:
        # Only a trailing report total in a recognizable deal view. No generic "skip bad rows".
        names = [re.sub(r"[\W_]+", "", normalized(s)) for s in rows[0]]
        amounts = {i for i, k in enumerate(names) if k in ("amount", "dealamount", "amountminor", "opportunityamount")}
        last = rows[-1]
        populated = [i for i, v in enumerate(last) if v.strip()]
        if (amounts and set(names) & {"stage", "stagename", "dealstage"}
                and normalized(last[0]) in ("grand total", "grand totals")
                and len(populated) == 2 and populated[0] == 0
                and (len(last) == 2 or len(last) == len(names) and populated[1] in amounts)
                and re.fullmatch(r"\d+(?:[., ]\d+)*", last[populated[1]].strip())):
            rows.pop()
            layout["excluded_footer"] = "grand_total"
    return (*table(rows[0], rows[1:]), layout)
