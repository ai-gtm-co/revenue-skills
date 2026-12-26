"""Exercise buyer source verification, the native claim bridge and blinded offline scoring."""
from argparse import ArgumentParser
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import buyer_intent as hub
from route_evidence import digest
from workflows import buyer_score
from workflows.buyer_evidence import FIELDS, OFFLINE, abstain, inspect_case, proposal, span
from workflows.buyer_tools import decisions, extract
from workflows.ops_io import decode, read, write


def run(base, code, *args):
    process = subprocess.run([sys.executable, "-I", "-B", "-S", ROOT / "buyer_intent.py", *args,
                              "--tools-dir", base], capture_output=True, timeout=90)
    assert process.returncode == code, (args, process.returncode, process.stdout[:400], process.stderr[:400])
    result = decode(process.stdout)
    assert all(result[k] == v for k, v in OFFLINE.items())
    if code == 2:
        assert result["state"] == "INVALID" and not {"accepted", "claims", "deterministic", "model"} & result.keys()
    return result


def fixture(text):
    case = hub.example()
    case["messages"] = [dict(case["messages"][0], text=text)]
    case["drafts"] = []
    return case


def safety(base):
    # Explicit restrictions are independent of any recorded suggestion or reviewer choice.
    stops = {
        "marketing": ["Please stop sending promotional emails.", "No more marketing.", "Opt me out of newsletters.",
                      "Unsubscribe from campaign emails", "Don't send marketing messages.",
                      "Remove me from your marketing list.", "No promotional emails, please.",
                      "I no longer want to receive marketing emails.", "No more newsletters.",
                      "No more\nnewsletters.", "I am opting out of marketing emails.",
                      "I do NOT want any more promotional emails.", "I am opting\r\nout of marketing emails.",
                      "Do not\nsend me promotional messages.", "No more\n  newsletters.\n> Do not contact me."],
        "all": ["STOP", "Do not contact us.", "Never email me.", "Please don’t call again.",
                "Remove me.", "Take us off your list.", "No further communication.",
                "Unsubscribe me.", "Quit calling. Stop.", "No more outreach.", "Please cease all contact.",
                "No more texts", "Don't reach out", "Please stop marketing and do not call.",
                "Please   do   not   email   me.", "Stop promotional messages. Do not contact me.",
                "Do not\r\ncontact us.", "Do not\nemail me.", "I want to be removed from your database.",
                "Do not email me\nMarketing can wait.", "Stop\nMarketing was discussed yesterday.",
                "Do not\nemail me\nMarketing was discussed yesterday.",
                "No more\nnewsletters.\nDo not\r\ncontact us.", "Café ☕.\r\nDo not\r\ncontact us."],
        "unknown": ["Don't unsubscribe me.", "Do not stop emailing.", "No thanks."],
        "clear": ["> Stop marketing\nWe need SSO.", 'They said "unsubscribe me".', "Seller: Stop.\nHi!",
                  "Do not\n> a quote\nemail me.", "Do not\nSeller: Hi\ncontact us.",
                  "No more\nOn Friday, the desk wrote:\nnewsletters.", 'Do not "old words"\ncontact us.',
                  "Do not\n> contact us.", "Do not.\nEmail me.", "Do not\n\nemail me."],
    }
    rows = [(text, level) for level, texts in stops.items() for text in texts]
    cases = [fixture(text) for text, _ in rows]
    native = extract(base, [c["messages"][0] for c in cases])
    for (text, level), case, result in zip(rows, cases, native, strict=True):
        view = inspect_case(case, [result])
        assert view["stop"] == level, (text, view)
        for row in view["restrictions"]:
            s = row["span"]
            assert s == span(case["messages"][0], s["start"], s["end"])
            assert not any(q["start"] < s["end"] and s["start"] < q["end"] for q in view["quoted"])
        if text == "Café ☕.\r\nDo not\r\ncontact us.":
            cited, = view["restrictions"]
            assert cited["span"]["start"] == len("Café ☕.\r\n".encode())
            assert cited["span"]["text"] == "Do not\r\ncontact us"
        if text == "Do not\nemail me\nMarketing was discussed yesterday.":
            cited, = view["restrictions"]
            assert cited["span"]["text"] == "Do not\nemail me"
    return len(rows)


def evidence(base):
    samples = [
        ("9 seats. 12 seats. Keep SSO.", None, True),
        ("Correction: 9 seats and 12 seats.", None, None),
        ("Nine seats or twelve seats.", None, None),
        ("Between 8 and 15 seats.", None, None),
        ("9 or 12 seats.", None, None),
        ("Nine to twelve seats.", None, None),
        ("Nine to 12 seats.", None, None),
        ("Thirteen to 20 seats.", None, None),
        ("Twenty to 30 licenses.", None, None),
        ("9 to twelve seats.", None, None),
        ("Nine or 12 seats.", None, None),
        ("Between nine and twelve seats.", None, None),
        ("Nine through twelve licenses. Keep SSO.", None, True),
        ("Nine to\r\ntwelve seats.", None, None),
        ("9–twelve seats.", None, None),
        ("Nine to\n> twelve seats.\nWe need 7 seats.", 7, None),
        ("We need 7 seats.\n> Nine to twelve seats.", 7, None),
        ("We need 9 seats. Not 9 seats.", None, None),
        ("We don't need 9 seats.", None, None),
        ("We do not need 12 seats. Nine seats. Keep SSO.", 9, True),
        ("3.5 seats", None, None), ("-3 seats", None, None), ("+3 seats", None, None),
        ("Twenty nine seats.", None, None), ("0 seats", None, None),
        ("Maybe 8 seats. SSO required.", None, True),
        ("No SSO. We require SSO.", None, None),
        ("SSO is not required. Please send a quote for 7 seats.", 7, False),
        ("12 seats. Actually 9 seats. SSO is required.", 9, True),
        ("Nine seats and keep SSO.", 9, True),
        ("SSO required. We need 15 attendees.", None, True),
        ("Seller: 7 seats\n> 15 seats\nWe need 9 seats.\nFrom: Agent\n3 seats", 9, None),
        ("“8 seats” and “SSO required”", None, None),
        ("🔭\r\nWe need 3 seats.\nOn Monday Alex wrote:\nNo SSO.", 3, None),
        ("We need 9 seats. Please don't send a quote.", 9, None),
    ]
    cases = [fixture(t) for t, *_ in samples]
    native = extract(base, [c["messages"][0] for c in cases])
    for case, row, (text, seats, sso) in zip(cases, native, samples, strict=True):
        view = inspect_case(case, [row])
        fields = view["fields"]
        assert (fields["seats"]["value"], fields["sso"]["value"]) == (seats, sso), (text, fields)
        if "don't send" in text:
            assert fields["quote"]["value"] is None
        for field in fields.values():
            s = field["span"]
            if s is None:
                assert field["value"] is None and field["abstain_reason"]
            else:
                assert s == span(case["messages"][0], s["start"], s["end"])
                assert not any(q["start"] < s["end"] and s["start"] < q["end"] for q in view["quoted"])
    return len(samples)


def draft_checks(base, tmp):
    folder = tmp / "demo"
    result = run(base, 3, "demo", folder)
    assert result == decode(read(folder / "report.json"))
    assert result["independent_correction"]["relationship"]["state"] == "SHARED_CONTEXT"
    assert result["stop"] == "marketing" and result["quoted"] and result["negations"]
    assert result["accepted"]["seats"]["value"] == 9 and result["accepted"]["sso"]["value"] is True
    old, new, ad = result["claims"]
    assert {"STALE_EVIDENCE", "UNSUPPORTED_SEATS"} <= set(old["reasons"])
    assert new["state"] == "REVIEW" and new["native"]["facts"]["sso"]["matches"]
    assert "MARKETING_RESTRICTION" in ad["reasons"]
    for draft in result["claims"]:
        assert all(draft["native"][k] == v for k, v in OFFLINE.items())
    run(base, 2, "demo", folder)
    case = decode(read(folder / "case.json"))
    choice = decode(read(folder / "decisions.json"))
    item = decode(read(folder / "proposal.json"))
    replay = run(base, 3, "review", folder / "case.json", "--proposal", folder / "proposal.json",
                 "--decisions", folder / "decisions.json")
    assert replay["claims"] == result["claims"]
    first = dict(case, messages=case["messages"][:1], drafts=case["drafts"][:1], as_of="2026-12-15T09:30:00Z")
    assert hub.review(base, first, demo=True)["claims"][0]["state"] == "REVIEW"
    earlier = deepcopy(case)
    earlier["messages"][0]["text"] += " "
    assert "STALE_EVIDENCE" in hub.review(base, earlier, demo=True)["claims"][1]["reasons"]
    expired = dict(case, as_of=case["drafts"][1]["expires_at"])
    assert "DRAFT_EXPIRED" in hub.review(base, expired, demo=True)["claims"][1]["reasons"]
    partial = deepcopy(choice)
    partial["fields"]["seats"] = "withhold"
    held = hub.review(base, case, item, partial)
    assert set(held["accepted"]) == {"sso", "quote"} and held["stop"] == "marketing"
    assert all(c["state"] == "HOLD" for c in held["claims"])
    assert hub.review(base, earlier, item, choice)["state"] == "INVALID"
    for key, value in (("speaker", "seller"), ("received_at", "2026-12-17T09:10:00Z"),
                       ("expires_at", case["as_of"]), ("occurred_at", "2026-02-30T00:00:00Z")):
        changed = deepcopy(case)
        changed["messages"][-1][key] = value
        path = tmp / (key + ".json")
        write(path, changed)
        run(base, 2, "review", path)
    write(tmp / "duplicates.json", dict(case, messages=case["messages"] * 2))
    run(base, 2, "review", tmp / "duplicates.json")
    write(tmp / "duplicate-key.json", b'{"fictional":true,"fictional":false}')
    run(base, 2, "review", tmp / "duplicate-key.json")
    prior = deepcopy(case)
    prior["messages"][0]["text"] += " Do not call us."
    assert hub.review(base, prior, demo=True)["stop"] == "all"
    return case, item


def adversarial(base, case, template):
    form = fixture("Seats: 8\nSSO: no\nQuote: requested\nUnsubscribe.")
    view = hub.review(base, form)
    assert view["fields"]["seats"] == abstain("manual_review")
    entered = dict(view["template"], method="human", fields={k: view["alternatives"][k][0] for k in FIELDS})
    approved = decisions(entered, "reviewer", dict.fromkeys(FIELDS, "accept"))
    manual = hub.review(base, form, entered, approved)
    assert manual["accepted"]["seats"]["value"] == 8 and manual["accepted"]["sso"]["value"] is False
    assert manual["stop"] == "all" and manual["state"] == "HOLD"
    conflict = hub.review(base, fixture("Seats: 8\nWe need 9 seats."))
    assert conflict["fields"]["seats"] == abstain("conflict")
    human = dict(template, method="human", stop="clear")
    choices = decisions(human, "reviewer", dict.fromkeys(FIELDS, "accept"))
    result = hub.review(base, case, human, choices)
    assert result["stop"] == "marketing" and result["claims"][1]["state"] == "REVIEW"
    model = dict(human, method="recorded", model_revision="test-double", prompt_revision="fixture")
    msg = case["messages"][-1]
    original = model["fields"]["seats"]["span"]
    old = msg["text"].encode().rindex(b"12 seats")
    for change in [dict(original, start=False), dict(original, start=original["start"]+1),
                   dict(original, speaker="seller"), dict(original, received_at=case["as_of"]),
                   dict(original, text="99 seats"), dict(original, sha256="0"*64),
                   span(msg, old, old+8), None]:
        bad = deepcopy(model)
        bad["fields"]["seats"]["span"] = change
        if change and change["start"] == old:
            bad["fields"]["seats"]["value"] = 12
        report = hub.review(base, case, bad)
        assert report["stop"] == "marketing" and report["fields"]["seats"] == abstain("unsupported")
        assert report["fields"]["sso"]["value"] is True and report["state"] == "HOLD"
    bad = deepcopy(model)
    bad["fields"]["seats"]["value"] = True
    for item in (bad, dict(model, send=True), dict(model, input_sha256="a"*64), dict(model, model_revision=None)):
        report = hub.review(base, case, item)
        assert report["state"] == "INVALID" and report["stop"] == "marketing"
    conflict = fixture("9 seats. 12 seats. No marketing.")
    item = hub.review(base, conflict)["template"]
    item["fields"]["seats"] = dict(value=9, span=span(conflict["messages"][0], 0, 7), abstain_reason=None)
    result = hub.review(base, conflict, dict(item, method="human"))
    assert result["fields"]["seats"] == abstain("unsupported") and result["stop"] == "marketing"


def scoring(base, tmp):
    batch = run(base, 0, "blind")
    assert len(batch["cases"]) == 60 and not {"labels", "split", "class"} & batch.keys()
    assert all(set(case) == {"case_id", "schema", "fictional", "as_of", "messages", "drafts"}
               for case in batch["cases"])
    score = run(base, 0, "score")
    rules = score["deterministic"]
    assert score["model"] == {"state": "UNAVAILABLE", "ran_here": False}
    assert rules["overall"]["restriction_misses"] == dict(numerator=0, denominator=21, rate=0)
    assert rules["overall"]["unsupported_facts"]["numerator"] == 0
    assert rules["holdout"]["overall"]["cases"] == 24
    assert rules["development"]["overall"]["cases"] == 36
    assert all(len(rules[s]["by_class"]) == 6 for s in ("development", "holdout"))
    # Synthetic refusals and invented facts test the file adapter only. No model ran.
    items = []
    for case in batch["cases"]:
        item = proposal(case, dict(fields={k: abstain("refusal") for k in FIELDS}, stop="clear"))
        item.update(method="recorded", model_revision="synthetic-test", prompt_revision="fixture")
        items.append(item)
    items[0]["fields"]["seats"] = dict(value=99999, span=None, abstain_reason=None)
    file = tmp / "recorded.json"
    recording = dict(schema="buyer-recording/1", proposals=items)
    write(file, recording)
    report = run(base, 0, "score", "--recorded", file)["model"]
    raw, checked = (report[method]["overall"] for method in ("extraction_only", "source_verified"))
    assert raw["restriction_misses"]["numerator"] == 21 and checked["restriction_misses"]["numerator"] == 0
    assert raw["unsupported_facts"]["numerator"] == 1 and checked["unsupported_facts"]["rate"] is None
    assert checked["abstentions"]["numerator"] == 180 and checked["correction_burden"]["numerator"] == 83
    for rows in (items[:-1], items[:-1] + items[:1], [dict(items[0], prompt_revision="changed"), *items[1:]],
                 [dict(items[0], input_sha256="0"*64), *items[1:]]):
        file.write_text(json.dumps(dict(recording, proposals=rows)), encoding="utf-8")
        run(base, 2, "score", "--recorded", file)
    assert buyer_score.LABELS == score["labels_sha256"]


def main():
    parser = ArgumentParser()
    parser.add_argument("--tools-dir", default=ROOT.parents[1] if ROOT.parent.name == "ai-gtm-co" else ROOT.parent)
    base = hub.location(parser.parse_args().tools_dir)
    original = hub.versions(base)
    n, m = safety(base), evidence(base)
    with TemporaryDirectory(prefix="buyer-check-") as name:
        tmp = Path(name).resolve()
        adversarial(base, *draft_checks(base, tmp))
        scoring(base, tmp)
    assert hub.versions(base) == original
    print(f"Passed {n} restriction cases, {m} evidence cases, draft replay, proposal attacks and 60 blind cases.")


if __name__ == "__main__":
    main()
