"""Map one controlled set of local exports to eight standalone reviews."""
import csv
import hashlib
import json
from pathlib import Path

from library import ROOT, plain, rt, skill
from tabular import csv_rows

QUALITY, MIGRATE, DELIVER, PARITY, ROUTE, MOMENTUM, GRAIN, FORECAST = NAMES = (
    "data-quality", "crm-migration", "event-delivery", "migration-parity",
    "routing-simulation", "deal-momentum", "warehouse-grain", "forecast-scenarios",
)
VERSION = "revenue-operations/1"
HEADER = ("scope", "as_of", "currency")
DIGEST = "^[a-f0-9]{64}$"


def fingerprint(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf8")).hexdigest()


def schema_for(key):
    return skill("gtm-" + key)[1]["properties"]


def shape(props):
    return dict(type="object", additionalProperties=False, required=list(props), properties=props)


def definitions():
    definitions = {}
    for name in NAMES:
        for table, rule in schema_for(name)["tables"]["properties"].items():
            if (name, table) in ((ROUTE, "accounts"), (GRAIN, "facts")):
                continue
            if table in definitions and definitions[table] != rule:
                raise ValueError("Conflicting table contracts")
            definitions[table] = rule
    identity = schema_for(MIGRATE)["scope"]
    ref = dict(identity, type=["string", "null"])
    definitions["named"] = dict(type="array", items=shape(dict(id=identity, named=ref)), maxItems=500)
    definitions["bodies"] = dict(type="array", items=shape(dict(id=identity, digest=dict(
        type="string", pattern=DIGEST))), maxItems=2000)
    return definitions


def validate(batch):
    ref = schema_for(QUALITY)
    tables = definitions()
    expected = {k: dict(type="array", items=ref["scope"], uniqueItems=True, maxItems=r["maxItems"])
                for k, r in tables.items()}
    controls = dict(ref["control"]["properties"], expected_ids=shape(expected))
    props = {k: ref[k] for k in HEADER}
    rt.validate(batch, shape(dict(schema=dict(type="string", const=VERSION), **props,
                                  control=shape(controls), tables=shape(tables),
                                  parameters=shape({k: schema_for(k)["parameters"] for k in NAMES}))))
    rt.coverage(batch)
    rt.require(len(json.dumps(batch, separators=(",", ":")).encode()) <= rt.LIMIT, "BATCH_SIZE")
    return batch


def example(repaired=False):
    """Only fictional examples derive their manifest from the bundled fixtures."""
    sources = {name: rt.load(ROOT / "skills" / ("gtm-" + name) / "examples" /
                             ("repaired.json" if repaired else "input.json")) for name in NAMES}
    tables = {}
    for name, source in sources.items():
        rt.coverage(source)
        for table, rows in source["tables"].items():
            if (name, table) in ((ROUTE, "accounts"), (GRAIN, "facts")):
                continue
            if table in tables and tables[table] != rows:
                raise ValueError("Example sources differ")
            tables[table] = rows
    tables["named"] = [{k: row[k] for k in ("id", "named")} for row in sources[ROUTE]["tables"]["accounts"]]
    wanted = rt.index(tables["planned"])
    tables["bodies"] = [dict(id=key, digest=fingerprint(wanted[entity])) for key, entity in
                       sorted({(r["body"], r["entity"]) for r in tables["outbox"]})]
    example = sources[QUALITY]
    ids = {k: sorted(row["id"] for row in rows) for k, rows in tables.items()}
    return validate(dict(schema=VERSION, **{k: example[k] for k in HEADER},
                         control=dict(example["control"], expected_ids=ids), tables=tables,
                         parameters={k: v["parameters"] for k,v in sources.items()}))


def fixture(folder, repaired=False):
    """Write synthetic templates only. An existing directory is never reused."""
    data = example(repaired)
    if folder.parent.resolve(strict=True) != folder.parent.absolute() or folder.is_symlink():
        raise ValueError("Choose a plain new directory")
    folder.mkdir(mode=0o700, exist_ok=False)
    columns = {}
    for table, rule in definitions().items():
        fields = rule["items"]["properties"]
        columns[table] = {k: k for k in fields}
        with (folder / (table + ".csv")).open("x", encoding="utf8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(fields)
            for row in data["tables"][table]:
                writer.writerow(json.dumps(row[k]) if type(row[k]) is bool else row[k] for k in fields)
    control = data.pop("control")
    data["tables"] = columns
    for name, content in (("columns.json", data), ("register.json", control)):
        with (folder / name).open("x", encoding="utf8", newline="\n") as handle:
            handle.write(json.dumps(content, indent=2) + "\n")
    rt.require(read_batch(folder, folder / "register.json") == example(repaired), "ROUND_TRIP")
    return len(columns)


def read_batch(folder, control):
    if folder.resolve(strict=True) != folder.absolute() or not folder.is_dir():
        raise ValueError("Choose a plain directory")
    config = rt.load(plain(folder / "columns.json"))
    specs = definitions()
    if (type(config) != dict or config.keys() != {"schema", *HEADER, "tables", "parameters"}
            or type(config["tables"]) != dict or config["tables"].keys() != specs.keys()):
        raise ValueError("Review columns.json")
    tables = {}
    for table, rule in specs.items():
        try:
            tables[table] = csv_rows(folder, table, config["tables"][table], rule)
        except (OSError, csv.Error, KeyError, ValueError, TypeError, OverflowError):
            raise ValueError("Review table " + table) from None
    return validate(dict(config, control=rt.load(plain(control)), tables=tables))


def packets(batch):
    validate(batch)
    ref, tables = batch["control"], batch["tables"]
    ids = ref["expected_ids"]
    names = rt.index(tables["named"])
    planned = rt.index(tables["planned"])
    rt.require(names.keys() == planned.keys(), "NAMED_SCOPE")
    rt.require(all(r["account"] in planned for k in ("deals", "wins", "leads") for r in tables[k]),
               "ACCOUNT_SCOPE")
    rt.require({r["body"] for r in tables["outbox"]} == set(ids["bodies"]), "BODY_SCOPE")
    permissions = {k: v["permission"] for k, v in planned.items()}
    order = ["allow", "unknown", "deny"]
    source = rt.index(tables["accounts"])
    supplied = [(r["id"], r["permission"]) for k in ("targets", "readback") for r in tables[k]]
    supplied += [(x["target"], source[x["id"]]["permission"]) for x in tables["links"] if x["id"] in source]
    for key, value in supplied:
        if key in permissions and order.index(value) > order.index(permissions[key]):
            permissions[key] = value
    for name in NAMES:
        keys = schema_for(name)["tables"]["properties"]
        selected = {k: tables[k] for k in keys if k in tables}
        expected = {k: ids[k] for k in selected}
        if name == ROUTE:
            # These are prospective territories. Source readiness remains an independent gate.
            selected["accounts"] = [dict(id=key, area=row["area"], segment=row["segment"],
                                         permission=permissions[key], named=names[key]["named"])
                                    for key, row in planned.items()]
            expected["accounts"] = ids["planned"]
        if name == GRAIN:
            selected["facts"] = [dict(id=r["id"], account=r["account"], effective=r["won"],
                                      recorded=r["recorded"], amount_minor=r["amount_minor"])
                                 for r in tables["wins"]]
            expected["facts"] = ids["wins"]
        yield name, dict(schema="gtm-" + name + "/1", **{k: batch[k] for k in HEADER},
                         control=dict(ref, expected_ids=expected), tables=selected,
                         parameters=batch["parameters"][name])
