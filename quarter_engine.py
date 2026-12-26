"""Run only inside the isolated source subset prepared by quarter.py."""
from dataclasses import asdict
from datetime import date, timedelta
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from crm_reconcile.inputs import headers
from sales_content_review.route import fingerprint, route
import consent
import process_events
import quarter_compare
import quarter_views
import renewal_evidence as evidence
import renewal_options as options
import renewal_review
import simulate
import simulator

HOME = Path(__file__).resolve().parent
ROOT = HOME.parents[1]
EXAMPLE = HOME / "examples/quarter"
CASE = "R-17"


def check(ok):
    if not ok:
        raise ValueError("Quarter evidence mismatch")


def reply(body):
    script = """import {extract} from './reply-evidence.mjs'
console.log(JSON.stringify(extract(process.argv[1], [{field:'seats',unit:'seats'}])))"""
    env = {k: v for k, v in os.environ.items() if k.upper() in ("PATH", "SYSTEMROOT", "WINDIR")}
    raw = subprocess.run(["node", "--input-type=module", "-e", script, body], env=env,
                         cwd=ROOT / "ai-gtm-co/reply-desk", capture_output=True, check=True, timeout=20)
    result = json.loads(raw.stdout)
    check(not result["issues"] and {r["value"] for r in result["findings"]} == {"stop_campaign", "quote", "10"})
    return dict(case_id=CASE, body=body, **result)


def commercial(marketing, controls, when):
    source = evidence.read(ROOT / "ai-gtm-co/reply-desk/example/renewal.json")
    policy = evidence.read(ROOT / "MotiveGraph/deal-desk/examples/renewal.json")
    transfer = evidence.read(ROOT / "MotiveGraph/approval-graph/examples/renewal.json")
    graph = renewal_review.replay(evidence, options, source, policy, transfer)
    check(graph["case_id"] == CASE and graph["owner"] == quarter_views.ROSTER[CASE][0]
          and graph["marketing"] == marketing and source["as_of"] <= when
          and graph["state"] == "HOLD" and graph["external_actions"] == 0)
    first, second, _, last = graph["events"]
    check(first["facts"]["quote"]["unit_minor"] == controls[CASE]
          and "pricing" in second["reopened"] and last["requests"])
    # Editorial tick 8 corresponds to the first cut containing both signed editions.
    def edition(event):
        return dict(id=event["document"], sha256=fingerprint(event["citations"]["quote"]))

    pair = dict(scope=graph["scope"], source=CASE, earlier=edition(first), later=edition(second))
    lines = [e["citations"]["quote"]["line"] for e in (first, second)]
    changed = first["facts"]["quote"] != second["facts"]["quote"]
    delta = dict(schema="claim-delta/1", authority="none", checked=8, until=9, **pair,
                 claims=[dict(claim="unit-price", before=[lines[0]]*2, after=[lines[1]]*2,
                              meaning="CHANGED" if changed else "SAME", wording_changed=changed,
                              action="REWRITE" if changed else "RELINK")])
    manifest = dict(schema="permitted-source/1", permitted=True, status="OBSERVED", observed=8,
                    retrieved=8, until=9, drafts={"renewal-R-17": ["unit-price"]},
                    delta_sha256=fingerprint(delta), **pair)
    editorial = route(manifest, delta, 8)
    check(editorial["work"][0]["action"] == "REWRITE")
    return dict(approval_graph=graph, sales_claim_checker=editorial, delta=delta,
                deal_desk=options.plan(evidence, source, policy)["cases"][CASE]["current"])


def staffing(link, when):
    packet = process_events.export(evidence.read(ROOT / "ai-gtm-co/weekly-close/cases/inbound.json"))
    check(packet["source"]["as_of"][:10] <= when and link["case_id"] == CASE and
          [r["opportunity"] for r in packet["source"]["cases"] if r["lead"] == link["lead"]]
          == [link["opportunity"]])
    result = {}
    for plan in ("stable", "unstable"):
        staff = evidence.read(ROOT / f"samuelgtm/lead-routing/examples/{plan}.json")
        report = simulate.simulate(packet, staff)
        def metrics(scenario):
            run = report["scenarios"][scenario]["matching"]
            return dict(minutes=run["available_minutes"],
                        assignment=next(r for r in run["outcomes"] if r["lead"] == link["lead"]),
                        breaches=sum(r["breached"] for r in run["outcomes"]))
        result[plan] = dict(sha256=fingerprint(report), base=metrics("base"), longer=metrics("minute_longer"))
    check(result["stable"]["base"]["minutes"] > result["unstable"]["base"]["minutes"])
    return dict(link=link, events_sha256=packet["evidence_digest"], plans=result)


def recover(branch, scope, when):
    packet = evidence.read(ROOT / "MotiveGraph/approval-graph/examples/consent.json")
    args = packet["request"]["arguments"]
    check(args["deal"] == CASE and args["before"] == branch and packet["request"]["scope"] == scope
          and packet["current"]["now"][:10] <= when)
    with TemporaryDirectory() as store:
        start = simulator.step(store, consent, packet, "prepare")
        attempt = simulator.step(store, consent, packet, "dispatch", "after-effect")
        interrupted = simulator.inspect(store)[0]
        final = simulator.step(store, consent, packet, "readback")
        audit = simulator.inspect(store)[0]
    check(attempt["reason"] == "INTERRUPTED" and final["state"] == "confirmed"
          and audit["provider"]["attempts"] == audit["provider"]["effects"] == 1)
    return dict(prepared=start, attempted=attempt, interruption=interrupted,
                readback=final, audit=audit, branch=args["after"])


def replay():
    register = evidence.read(EXAMPLE / "register.json")
    forecast = evidence.read(EXAMPLE / "forecast.json")
    check(register["case_id"] == CASE and forecast["scope"] == "fictional-west"
          and len(register["cuts"]) == 13)
    pin = quarter_compare.freeze(forecast)
    labels = evidence.read(EXAMPLE / "labels.json")
    controls = register["controls_minor"].copy()
    missing, tasks, snapshots = {}, {}, []
    marketing, reviewer, branch = "unknown", "desk-a", register["branch"]
    prior, deadline = None, None
    for week, cut in enumerate(register["cuts"], 1):
        key, when = cut["id"], cut["date"]
        check(key == f"W{week:02}" and date.fromisoformat(when) ==
              date.fromisoformat(forecast["frozen_on"]) + timedelta(weeks=week-1))
        columns = headers(register["headers"][cut["format"]], ("deal_id", "amount"))
        pages = {}
        for number, row in enumerate(cut["pages"], 1):
            deal, price = (row[c.column-1] for c in columns)
            check(deal not in pages and quarter_views.ROSTER[deal][1] == number)
            pages[deal] = price
        results = dict(crm_diff=[asdict(c) for c in columns],
                       forecast=quarter_compare.score(forecast, labels, when))
        if week == 3:
            results["reply_desk"] = reply(register["week_03_reply"])
            marketing = "opt-out"
        if CASE not in pages:
            missing[key] = [controls[CASE], CASE]
            tasks.setdefault("missing-page", week)
        if week == 8:
            check(register["restored_at_W08"] == missing and CASE in pages)
            results["recovered_pages"] = missing.copy()
            tasks.pop("missing-page")
            results.update(commercial(marketing, controls, when))
            graph = results["approval_graph"]
            check(graph["scope"] == forecast["scope"] and graph["events"][0]["reviewer"] == reviewer)
            reviewer = graph["reviewer"]
            terms = graph["events"][-1]
            deadline = terms["notice_by"]
            controls[CASE] = terms["facts"]["quote"]["unit_minor"]
            tasks.update(notice=week, price=week)
        if deadline and when > deadline:
            tasks.setdefault("deadline", week)
            results["past_due"] = deadline
        if week == 11:
            results["lead_routing"] = staffing(register["inbound_link"], when)
            tasks["staffing"] = week
        if week == 12:
            results["delivery_recovery"] = recover(branch, forecast["scope"], when)
            branch = results["delivery_recovery"]["branch"]
        issues = [dict(case_id=CASE, kind=k, opened=v) for k, v in tasks.items()]
        restrictions = {CASE: marketing}
        views = {name: quarter_views.view(week, controls, pages, issues, name, restrictions=restrictions)
                 for name in ("manager", "controller")}
        for owner, _, _ in quarter_views.ROSTER.values():
            views[owner] = quarter_views.view(week, controls, pages, issues, "seller", owner,
                                              restrictions=restrictions)
        manager = views["manager"]
        snapshot = dict(case_id=CASE, cut=cut, previous_sha256=prior, results=results, views=views,
                        marketing=marketing, reviewer=reviewer, branch=branch, forecast_sha256=pin)
        prior = fingerprint(snapshot)
        oldest = manager["oldest"]
        summary = dict(id=key, date=when, event=cut["event"], state=manager["state"],
                       seller=quarter_views.ROSTER[CASE][0], reviewer=reviewer, operator=manager["operator"],
                       next_owner=oldest["owner"] if oldest else reviewer,
                       oldest=oldest["source"] if oldest else None, evidence_sha256=prior)
        snapshots.append(dict(summary=summary, **snapshot))
    comparison = quarter_compare.compare(forecast, labels, when, "2027-04-02")
    check(comparison["before"] == snapshots[-1]["results"]["forecast"])
    return dict(schema="quarter-replay/1", case_id=CASE, snapshots=snapshots, comparison=comparison,
                fictional=True, authority="none", external_actions=0, model=None, usability="unverified")
