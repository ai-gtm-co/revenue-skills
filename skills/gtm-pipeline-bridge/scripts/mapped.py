"""Optional column, value and stable-key maps for native opportunity exports."""
import csv
import lifecycle
from datetime import datetime, timezone
from io import StringIO
import re

from skillio import Input, day, fields, money, need, read, token, unique

TEMPLATES = {
    "object-fields": ["Id", "StageName", "Amount", "CurrencyIsoCode", "CloseDate"],
    "record-labels": ["Record ID", "Deal stage", "Amount", "Currency", "Close date"],
}
LABELS = "id status amount currency close"


def template(system):
    return {"schema": "pipeline-map/1", "revision": "map-1", "confirmed": False,
            "columns": dict(zip(LABELS.split(), TEMPLATES[system], strict=True)),
            "stages": {"Proposal Sent": "qualified", "Qualification": "qualified",
                       "Discovery": "discovery", "Closed Won": "won", "Closed Lost": "lost"},
            "grouping": ",", "decimal": ".", "aliases": {}, "time": "calendar-date"}


def mapping(raw):
    fields(raw, "schema revision confirmed columns stages grouping decimal aliases time")
    need(raw["schema"] == "pipeline-map/1" and raw["confirmed"] is True,
         "Inspect the columns, stage meanings, date convention and amounts. Then confirm the map.")
    need(type(raw["revision"]) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", raw["revision"]),
         "Map revision needs a short key using letters, digits, dots, hyphens or underscores.")
    fields(raw["columns"], LABELS)
    labels = unique(raw["columns"].values())
    need(all(type(v) is str and v.strip() for v in labels), "Use exact column headings")
    need(raw["decimal"] in (".", ",") and raw["grouping"] in ("", ",", ".", " ")
         and raw["decimal"] != raw["grouping"], "Check decimal and grouping marks")
    need(raw["time"] in ("calendar-date", "utc-date"), "Choose the close-date convention")
    need(type(raw["stages"]) is dict and raw["stages"]
         and all(k and token(v) for k, v in raw["stages"].items()), "Add a confirmed stage map")
    need(isinstance(raw["aliases"], dict) and
         all(token(k) and token(v) for k, v in raw["aliases"].items()), "Check stable aliases")
    return raw


def decimal_amount(text, spec):
    dec, group = spec["decimal"], spec["grouping"]
    whole, _, part = text.partition(dec)
    if group and group in whole:
        need(re.fullmatch(r"[0-9]{1,3}(?:" + re.escape(group) + r"[0-9]{3})+", whole), "Grouping")
        whole = whole.replace(group, "")
    need(whole.isascii() and whole.isdigit() and
         (dec not in text or re.fullmatch("[0-9]{1,2}", part)), "Decimal")
    cents = money(whole + ("." + part if part else ""))
    need(cents <= 9_999_999_999, "Check weekly amount limit")
    return f"{cents//100}.{cents%100:02d}"


def close_date(value, mode):
    if mode == "calendar-date":
        return day(value).isoformat()
    ts = datetime.fromisoformat(value.replace("Z", "+00:00"))
    need("T" in value and ts.tzinfo is not None, "Use a timestamp with an explicit UTC offset")
    return ts.astimezone(timezone.utc).date().isoformat()


def mapped(path, config):
    spec = mapping(config)
    stream = csv.reader(StringIO(read(path), newline=""), strict=True)
    header = unique(next(stream, []))
    try:
        outcome_columns = lifecycle.columns(header)
    except ValueError:
        raise Input("Resolve conflicting CRM outcome columns before mapping stages.") from None
    positions = {}
    for field, label in spec["columns"].items():
        need(label in header, f"Header for {field} is missing. Edit the saved map.")
        positions[field] = header.index(label)
    result = {}
    instructions = {"id": "Supply a unique, stable, pseudonymous key",
                    "status": "Confirm the stage meaning and extend the value map",
                    "amount": "Check the decimal mark, grouping and scale",
                    "currency": "Confirm a two-decimal currency",
                    "close": "Use ISO dates or confirm the UTC timestamp convention"}
    for n, row in enumerate(stream, 2):
        need(len(row) == len(header), f"Record {n} has a different column count")
        need(len(result) < 100000, "Choose a smaller, independently controlled scope")
        x = {field: row[i].strip() for field, i in positions.items()}
        try:
            field = "id"
            k = token(spec["aliases"].get(x[field], x[field]))
            need(k not in result and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", k), "Key")
            field = "status"
            stage = spec["stages"][x[field]]
            need(re.fullmatch("[a-z][a-z0-9_-]{0,63}", stage), "Stage")
            expected = stage if stage in ("won", "lost") else "open"
            status, _ = lifecycle.classify(dict(stage=expected, **lifecycle.evidence(row, outcome_columns)))
            need(stage != "closed" and status == expected, "Outcome flags disagree with mapped stage")
            field = "currency"
            currency = x[field].upper()
            need(currency in ("USD", "CAD", "EUR", "GBP"), "Currency")
            field = "amount"
            amount = decimal_amount(x[field], spec)
            field = "close"
            close = close_date(x[field], spec["time"])
        except (KeyError, ValueError, OverflowError, ArithmeticError):
            raise Input(f"Record {n}, {field}. {instructions[field]}.") from None
        result[k] = dict(id=k, stage=stage, status=status,
                         amount=amount, currency=currency, close=close)
    return result
