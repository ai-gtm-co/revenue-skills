"""Static, printable close desk and meeting agenda. Input is the already scoped report."""
from html import escape

from ops_io import ROOT, read


def topic(row, oldest):
    missing = row["state"] == "MISSING"
    source = row["source"]
    owner = escape(row["owner"] or "Unassigned")
    if row.get("previous_owner"):
        owner = escape(row["previous_owner"]) + " → " + owner
    due = "Unavailable"
    if row["deadline"]:
        due = escape(row["deadline_kind"] + " · " + row["deadline"])
    label = {"change": "Check " + row["field"].replace("_", " "), "task": "Internal review",
             "approval": "Approval request", "suppress": "Restriction check"}[row["kind"]]
    slot = ""
    if "slot" in row:
        slot = f'Slot {row["slot"]} · ' if row["slot"] else "Outside slots · "
    age = ""
    if row["since"]:
        days = row["age_days"]
        age = f'{days} full day{"s" if days != 1 else ""} · Observed since {escape(row["since"])}'
    elif missing:
        age = "Last observed " + escape(row["observed"])
    state = row["state"]
    if row["decision"] and row["decision"] != state:
        state += " · Book status " + row["decision"]
    return f"""
<li class="{'first' if oldest else ''}">
<div class="line"><strong>{'Oldest open hold · ' if oldest else ''}{slot}{escape(state)}</strong>
<span>{age}</span></div>
<h3>{escape(row["record"])} <span>· {escape(label)}</span></h3>
<p>{escape(row["action"])}</p>
<dl><div><dt>{'Last owner' if missing else 'Current owner'}</dt><dd>{owner}</dd></div>
<div><dt>{'Last deadline' if missing else 'Deadline'}</dt><dd>{due}</dd></div>
<div><dt>{'Last source' if missing else 'Source'}</dt>
<dd>{escape(source["file"])} · row {source["row"]}</dd></div></dl>
<p class="change">{escape(" · ".join(row["changes"]))}</p>
<details><summary>Proposal ID</summary><code>{escape(row["proposal_id"])}</code></details></li>"""


def page(report):
    agenda = report["slots"] is not None
    title = "Close agenda" if agenda else "Close desk"
    scope = "Seller " + escape(report["owner"]) if report["owner"] else "Team review"
    topics = report["topics"]
    groups = [("Open holds", {"HOLD"}), ("Missing evidence", {"MISSING"}),
              ("For review", {"REVIEW"}), ("Recorded decisions", {"REJECTED", "COMPLETED"})]
    body, links = [], []
    for i, (heading, states) in enumerate(groups):
        rows = [r for r in topics if r["state"] in states]
        if rows:
            links.append(f'<a href="#group{i}">{heading} ({len(rows)})</a>')
            items = "".join(topic(row, i == 0 and n == 0) for n, row in enumerate(rows))
            body.append(f'<section id="group{i}"><h2>{heading}</h2><ol>{items}</ol></section>')
    summary = "No prior close supplied. Ages start at the first observation."
    if report["prior"]:
        transfers = sum("Transferred" in r["changes"] for r in topics)
        changed = sum(r["changes"] not in (["Unchanged"], ["Continuing hold"], ["Still missing"]) for r in topics)
        summary = f'Since {escape(report["prior"])} · {changed} changed proposals · {transfers} transfers'
    notes = []
    if report["coverage_warning"]:
        notes.append("Incomplete coverage. Reconcile workspace issues before relying on these rows.")
    if report["owner"]:
        notes.append("Current assignments only. The team desk retains missing holds and prior owners.")
    if not report["decisions"]:
        notes.append("Proposal checks only. Operator decisions are unavailable.")
    if not report["holds"]:
        notes.append("No current open holds observed. Check missing evidence and recorded decisions.")
    if agenda:
        notes.append(f'{report["slots"]} meeting slots. Items outside the slots remain listed.')
    design = ROOT / "docs/design"
    terms = "\n\n".join(read(p).decode() for p in sorted(design.glob("*-OFL.txt")))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; form-action 'none'; style-src 'unsafe-inline'; font-src data:">
<title>{title} · Private review</title><style>{read(design / "fonts.css").decode()}
*{{box-sizing:border-box}}body{{max-width:1020px;margin:auto;padding:clamp(16px,5vw,60px);color:#0e142a;
font:16px/1.45 Geist,Arial,sans-serif;overflow-wrap:anywhere}}header,.line,nav{{display:flex;flex-wrap:wrap;
justify-content:space-between;gap:6px 20px}}header{{border-top:4px solid #163fff;padding-top:12px}}
header,.line,dt,footer,summary{{font:500 14px/1.5 'IBM Plex Mono',monospace}}strong{{color:#96322e}}
h1,h2{{font:450 clamp(42px,6vw,68px)/1 Newsreader,Georgia,serif;letter-spacing:-.03em;margin:30px 0 10px}}
h2{{font-size:34px}}h3{{font-size:24px;line-height:1.2;margin:14px 0 4px}}h3 span{{font-weight:430}}
p,dd,ol{{margin:0}}nav{{justify-content:flex-start;margin:16px 0}}a,.change{{color:#123bc9}}a{{padding:4px 0}}
ol{{list-style:none;padding:0}}li,footer{{padding:20px 0;border-top:1px solid #cdd6d7;break-inside:avoid}}
.first{{background:#f1f5ff;border-top:3px solid #163fff;padding-inline:20px}}dl{{display:grid;
grid-template-columns:1fr 1.4fr 1fr;gap:10px 22px;margin:16px 0}}dd{{font-weight:580}}
dt,footer,.note,details{{color:#48556a}}.note,details{{font-size:14px;margin-top:6px}}summary{{cursor:pointer}}
@media(max-width:670px){{dl{{grid-template-columns:1fr}}.first{{padding-inline:14px}}}}
@media print{{nav{{display:none}}}}</style></head><body>
<header><span>Private · {scope}</span><span>{report["state"]} · As of {escape(report["as_of"])}</span></header>
<main><h1>{title}</h1><p>Current close {escape(report["at"])}</p><p>{summary}</p>
{''.join('<p class="note">' + note + '</p>' for note in notes)}
<nav aria-label="Jump to section">{''.join(links)}</nav>{''.join(body)}</main>
<footer>Ages cover consecutive observed holds. Confirm the source and restrictions before acting.
No approvals, messages or CRM writes.</footer><template>{escape(terms)}</template></body></html>"""
