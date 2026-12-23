"""Read narrowly selected fields from a local table, warehouse, CRM or mailbox."""
from contextlib import closing
import http.client
import os
import re
import sqlite3
import subprocess
from urllib.parse import urlencode, urljoin, urlsplit

from ops_io import LIMIT, ROWS, Stop, csv_bytes, decode, digest, parse, read, require, write

IDENT = re.compile("[a-zA-Z_][a-zA-Z_0-9]{0,99}")
MAIL = {"id", "conversationId", "internetMessageId", "receivedDateTime", "sentDateTime",
        "createdDateTime", "isRead", "hasAttachments", "importance", "isDraft"}


def selected(names):
    fields = names.split(",")
    require(1 <= len(fields) <= 100 and len(set(f.lower() for f in fields)) == len(fields)
            and all(IDENT.fullmatch(f) for f in fields), "Select distinct field identifiers separated by commas.")
    return fields


def warehouse(args, fields):
    columns = ",".join(f'"{f}"' for f in fields)
    if args.source == "sqlite":
        require(args.database and args.database.resolve() == args.database and args.database.is_file()
                and IDENT.fullmatch(args.table), "Select a local database and a single table.")
        with closing(sqlite3.connect(args.database.as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("BEGIN")
            require(db.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name=? "
                               "AND sql NOT LIKE 'CREATE VIRTUAL TABLE%'", (args.table,)).fetchone(),
                    "Select an ordinary table.")
            actual = {r[1] for r in db.execute(f'PRAGMA table_info("{args.table}")')}
            require(set(fields) <= actual, "Check field names and case.")
            rows = db.execute(f'SELECT {columns} FROM "{args.table}" LIMIT ?', (args.limit + 1,)).fetchall()
            require(not any(isinstance(v, bytes) for row in rows for v in row), "Select scalar columns only.")
            return rows
    parts = args.table.split(".")
    require(args.live and len(parts) == 2 and all(IDENT.fullmatch(v) for v in parts)
            and args.client and args.client.is_file() and args.client.name in ("psql", "psql.exe")
            and os.getenv("PGSERVICE"), "Set a read-only service. Provide --live, --client and schema.table.")
    relation = ".".join(f'"{v}"' for v in parts)
    query = (f"BEGIN READ ONLY; COPY (SELECT {columns} FROM {relation} LIMIT {args.limit + 1}) "
             "TO STDOUT WITH (FORMAT CSV, HEADER, ENCODING 'UTF8'); ROLLBACK;")
    proc = subprocess.run([str(args.client), "-X", "-w", "-q", "-v", "ON_ERROR_STOP=1", "-c", query],
                          capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
    require(proc.returncode == 0 and len(proc.stdout) <= LIMIT, "Check the warehouse read or reduce its scope.")
    headers, rows, _ = parse(proc.stdout, delimiter=",")
    require(headers == fields, "Unexpected warehouse columns.")
    return rows


def https_get(host, path):
    token = os.getenv("REVENUE_READ_TOKEN")
    require(token and "\n" not in token and "\r" not in token, "Supply a scoped read token in the environment.")
    with closing(http.client.HTTPSConnection(host, timeout=30)) as conn:
        conn.request("GET", path, headers={"Authorization": "Bearer " + token, "Accept": "application/json"})
        response = conn.getresponse()
        require(response.status == 200, f"Read stopped at HTTP {response.status}. Check access or rate limits.")
        raw = response.read(LIMIT + 1)
        require(len(raw) <= LIMIT, "Reduce page size.")
        return decode(raw, strings=True)


def remote(args, fields, get=https_get):
    host, mode = args.host, args.source
    require(args.live and host and re.fullmatch(r"(?=.{1,253}$)(?:[a-z0-9-]+\.)+[a-z]{2,63}", host),
            "Provide --live and your approved HTTPS hostname only.")
    columns = ",".join(fields)
    if mode == "messages":
        require(set(fields) <= MAIL, "Select only message IDs, timestamps or status fields.")
        route, query = "/v1.0/me/messages", {"$select": columns, "$top": "100"}
    else:
        require(IDENT.fullmatch(args.table), "Select one object name.")
        if mode == "objects":
            route = "/crm/v3/objects/" + args.table
            query = {"properties": ",".join(f for f in fields if f != "id"), "limit": 100}
        elif mode == "query":
            require(args.version and re.fullmatch(r"\d{1,3}\.\d", args.version), "Supply an API version such as 60.0.")
            route = f"/services/data/v{args.version}/query"
            query = {"q": f"SELECT {columns} FROM {args.table}"}
        else:
            route, query = "/api/data/v9.2/" + args.table, {"$select": columns}
    path = route + "?" + urlencode(query, safe="$,")
    seen, rows, found = set(), [], set()
    expected = None
    while path:
        require(path not in seen and len(seen) < 250, "Paging loop or page limit. Narrow the export.")
        seen.add(path)
        page = get(host, path)
        if mode == "objects":
            records = [dict(row["properties"], id=row["id"]) for row in page["results"]]
            nxt = page.get("paging", {}).get("next")
            link = route + "?" + urlencode(dict(query, after=nxt["after"])) if nxt else None
        elif mode == "query":
            records, link = page["records"], page.get("nextRecordsUrl")
            require(page["done"] is (not bool(link)), "Incomplete query cursor.")
            if expected is None:
                expected = int(page["totalSize"])
        else:
            records, link = page["value"], page.get("@odata.nextLink")
        require(isinstance(records, list) and len(rows) + len(records) <= args.limit,
                "Too many rows. Narrow the view or increase --limit. No partial result saved.")
        for record in records:
            require(isinstance(record, dict), "Invalid record.")
            found.update(record.keys())
            row = [record.get(f) for f in fields]
            require(all(isinstance(v, (str, bool, int, float)) or v is None for v in row), "Select scalar fields.")
            rows.append(["" if v is None else str(v).lower() if isinstance(v, bool) else v for v in row])
        path = None
        if link:
            require("\\" not in link and all(32 < ord(c) < 127 for c in link), "Invalid paging URL.")
            dest = urlsplit(urljoin("https://" + host + route, link))
            require(dest.scheme == "https" and dest.netloc == host and not dest.fragment and
                    (dest.path == route or mode == "query" and re.fullmatch(re.escape(route) + r"/[\w-]+", dest.path)),
                    "Refused a cursor outside the selected host or collection.")
            path = dest.path + ("?" + dest.query if dest.query else "")
    require(not rows or set(fields) <= found, "Some requested fields were absent from every result.")
    require(expected is None or expected == len(rows), "Query row count changed.")
    return rows


def pull(args):
    fields = selected(args.fields)
    require(0 < args.limit <= ROWS and (args.table or args.source == "messages"), "Check table and row limit.")
    require(not args.out.exists() and args.out.parent.is_dir(), "Choose a new file under an existing directory.")
    rows = warehouse(args, fields) if args.source in ("warehouse", "sqlite") else remote(args, fields)
    require(len(rows) <= args.limit, "Increase the row limit or narrow the source. No partial result saved.")
    data = csv_bytes(fields, rows)
    write(args.out, data)
    return dict(read_only=True, rows=len(rows), columns=len(fields), output_sha256=digest(data),
                next="Reconcile against the source population, then inspect the saved export.")
