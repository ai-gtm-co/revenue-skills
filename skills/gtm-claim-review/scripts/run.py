"""Strict passage review. Intentionally no fuzzy matching of regulated commitments."""
from pathlib import Path as _SkillPath
import sys as _local_sys
_local_sys.path.insert(0, str(_SkillPath(__file__).resolve().parent))
from skillio import command, day, fields, need, rows, token, unique


def scope(value):
    fields(value, "account product audience channel")
    return tuple(token(value[k]) for k in ("account","product","audience","channel"))


def passage(value):
    need(type(value) is str and 0 < len(value) <= 16000 and value.strip(), "Expected nonempty passage")
    return value


def run(doc):
    fields(doc, "as_of scope allowed copy evidence lines")
    cut, target = day(doc["as_of"]), scope(doc["scope"])
    need(type(doc["allowed"]) is bool, "Supply the current permission flag")
    catalog = {"copy":{}, "evidence":{}}
    for kind, extension in [("copy"," text evidence"), ("evidence"," state")]:
        for r in rows(doc[kind], 5000, 0):
            fields(r, "id scope valid until" + extension)
            key = token(r["id"])
            need(key not in catalog[kind], "Duplicate version")
            start, end = day(r["valid"]), day(r["until"])
            need(start < end, "Invalid interval")
            flags = []
            if scope(r["scope"]) != target:
                flags.append("scope")
            if not start <= cut < end:
                flags.append("window")
            if kind == "copy":
                passage(r["text"])
                unique(token(v) for v in rows(r["evidence"], 64))
            else:
                need(r["state"] in ("current","withdrawn","pending"), "Unknown evidence state")
                if r["state"] != "current":
                    flags.append(r["state"])
            catalog[kind][key] = r, flags
    output = []
    for index, line in enumerate(rows(doc["lines"], 500), 1):
        fields(line, "copy text")
        key, text = token(line["copy"]), passage(line["text"])
        reasons = [] if doc["allowed"] else ["contact-hold"]
        found = catalog["copy"].get(key)
        if not found:
            reasons.append("unregistered")
        else:
            r, flags = found
            reasons.extend("copy-" + f for f in flags)
            if r["text"] != text:
                reasons.append("wording-changed")
            for k in r["evidence"]:
                _, issues = catalog["evidence"].get(k, (None, ["missing"]))
                reasons.extend(k + "/" + x for x in issues)
        output.append({"line":index, "copy":key, "reasons":reasons})
    return {"state":"HOLD" if any(l["reasons"] for l in output) else "REVIEW", "checks":output}


if __name__ == "__main__":
    raise SystemExit(command(run, "proposal.json"))
