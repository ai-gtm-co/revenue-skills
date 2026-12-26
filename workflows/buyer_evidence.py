"""Fictional buyer replies. All three proposal sources face the same evidence checks."""
from datetime import datetime
import re

from route_evidence import digest
from workflows.ops_io import require

FIELDS = ("seats", "sso", "quote")
LEVELS = ("clear", "marketing", "unknown", "all")
OFFLINE = dict(authority="none", external_actions=0, send=False, write=False)
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()
NUMBER = r"(?:[0-9]+|" + "|".join(WORDS) + ")"
COUNT = re.compile(rf"\b({NUMBER})\s+(?:seats?|licenses?)\b", re.I)
# Detect ranges even when one endpoint is outside the word-to-count vocabulary.
ENDPOINT = (rf"(?:{NUMBER}|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|"
            r"thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million)")
RANGE = re.compile(rf"\b{ENDPOINT}(?:\s+(?:seats?|licenses?))?(?:\s+(?:to|through|or|and)\s+|"
                   rf"\s*[-–—/]\s*){ENDPOINT}\s+(?:seats?|licenses?)\b", re.I)
SSO = re.compile(
    r"\b(?:(?P<no>no SSO|without SSO|(?:do not|don['’]?t|no longer) (?:need|require|want) SSO|"
    r"SSO (?:is )?(?:not|no longer) (?:needed|required))|"
    r"(?:keep|need|require|with|retain|preserve) SSO|SSO (?:is |remains )?(?:still )?(?:needed|required)|"
    r"SSO (?:stays|unchanged|remains mandatory))\b", re.I)
REQUEST = re.compile(
    r"\b(?:please (?:send|share|provide)(?: (?:us|me))?(?: a| the)?|need(?: a)?|request(?: a)?|"
    r"could you send(?: a)?) (?:quote|pricing|proposal)\b", re.I)
NEGATIVE = r"\b(?:not|never|no|no longer|don['’]?t|doesn['’]?t|cannot|can['’]?t|cancel|without|instead of|rather than)\b"
HISTORY = re.compile(r"^\s*(?:On .{1,300} wrote:|(?:-+\s*)?(?:Original Message|Forwarded message)|From:\s|--\s*$)", re.I)
QUOTED = re.compile(r'"[^"\r\n]*"|“[^”\r\n]*”|‘[^’\r\n]*’|(?<!\w)' + r"'[^'\r\n]+'(?!\w)")
# Scope restrictions are detected from source even if every candidate is withheld.
STOP = re.compile(
    r"\b(?:unsub(?:scribe)?|opt(?:ing)?(?:\s+|-)?(?:(?:me|us)\s+)?out|"
    r"(?:remove|take)\s+(?:me|us|my\s+address)|leave\s+me\s+alone|"
    r"(?:be|get)\s+(?:removed|deleted)\s+from\s+(?:(?:your|the)\s+)?(?:database|records?|list)|"
    r"stop|cease|suppress|end\s+(?:all\s+)?(?:contact|communications?|marketing)|"
    r"no\s+(?:(?:more|further)\s+)?(?:e-?mails?|calls?|messages?|contact|outreach|texts?|communications?|"
    r"marketing|newsletters?|promos?|promotions?|campaigns?|promotional|solicitations?)|"
    r"(?:do\s+not|don['’]?t|no\s+longer)\s+(?:want|wish|consent|agree)\s+(?:to\s+)?(?:receive\s+)?"
    r"(?:any\s+)?(?:(?:more|your)\s+)?(?:e-?mails?|messages?|marketing|newsletters?|promotions?|"
    r"promotional\s+(?:e-?mails?|messages?)|contact|calls?)|"
    r"(?:do\s+not|don['’]?t|never|quit|avoid)\s+(?:ever\s+)?(?:e-?mail|call|contact|text|send|"
    r"message|reach|write|phone|market|follow[\s-]?up|add|include|subscribe)|"
    r"(?:remove|delete)\s+(?:my|our)\s+(?:e-?mail|contact)|"
    r"(?:off|from)\s+(?:your|the)\s+(?:mailing|contact)\s+list)\b", re.I)
MARKETING = r"\b(?:marketing|newsletters?|campaigns?|promotional|promotions?|promos?|advertising|sales updates)\b"
BROAD = r"\b(?:contact|all|anything|anymore|ever|calls?|text|phone|other|further|reach|outreach|database|records?)\b"
FORM = re.compile(r"(?:seats:\s*([1-9][0-9]{0,6})|SSO:\s*(yes|no)|quote:\s*(requested))", re.I)


def exact(obj, keys):
    require(type(obj) is dict and obj.keys() == set(keys.split()), "Check the exact JSON properties.")


def token(v):
    return type(v) is str and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}", v)


def clock(value):
    require(type(value) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value),
            "Use UTC timestamps with second precision.")
    datetime.fromisoformat(value)
    return value


def validate(case):
    exact(case, "schema fictional case_id as_of messages drafts")
    messages = case["messages"]
    require(case["schema"] == "buyer-case/1" and case["fictional"] is True and token(case["case_id"])
            and type(messages) is list and 1 <= len(messages) <= 16, "Use one bounded fictional case.")
    at, seen = clock(case["as_of"]), set()
    occurred = received = ""
    for msg in messages:
        exact(msg, "source edition speaker occurred_at received_at expires_at text")
        key = (msg["source"], msg["edition"])
        require(all(map(token, key)) and key not in seen and msg["speaker"] == "buyer"
                and type(msg["text"]) is str and msg["text"].strip() and "\0" not in msg["text"]
                and len(msg["text"].encode()) <= 16384, "Check unique sources, buyer and message bytes.")
        seen.add(key)
        require(occurred < clock(msg["occurred_at"]) <= clock(msg["received_at"]) <= at < clock(msg["expires_at"])
                and received < msg["received_at"], "Check both clocks, source order and exclusive access expiry.")
        occurred, received = msg["occurred_at"], msg["received_at"]
    drafts = case["drafts"]
    require(type(drafts) is list and len(drafts) <= 12, "Use up to twelve draft cards.")
    ids = set()
    for draft in drafts:
        exact(draft, "id evidence_sha256 expires_at purpose seats sso")
        require(token(draft["id"]) and draft["id"] not in ids and type(draft["seats"]) is int
                and 1 <= draft["seats"] <= 1000000 and type(draft["sso"]) is bool
                and re.fullmatch("[0-9a-f]{64}", draft["evidence_sha256"])
                and draft["purpose"] in ("marketing", "requested_quote"), "Check draft identity and typed facts.")
        clock(draft["expires_at"])
        ids.add(draft["id"])


def span(msg, start, end):
    raw = msg["text"].encode()[start:end]
    return dict(start=start, end=end, sha256=digest(raw), text=raw.decode(),
                **{k: v for k, v in msg.items() if k != "text"})


def sections(msg):
    """Exclude quoted lines and inline quotations without offset normalization."""
    text = msg["text"]
    parts, quoted = [], []
    for row in re.finditer(r"[^\r\n]+", text):
        line = row[0]
        if HISTORY.match(line):
            quoted.append((row.start(), len(text)))
            break
        if re.match(r"^\s*(?:[>|]|(?:seller|agent|rep|sales|support|vendor)\s*:)", line, re.I):
            quoted.append(row.span())
            continue
        start = row.start()
        for match in QUOTED.finditer(line):
            left, right = row.start() + match.start(), row.start() + match.end()
            parts.append((start, left))
            quoted.append((left, right))
            start = right
        parts.append((start, row.end()))
    offsets = [0]
    for char in text:
        offsets.append(offsets[-1] + len(char.encode()))
    history = [span(msg, offsets[a], offsets[b]) for a, b in quoted]
    return parts, history, offsets


def plain_runs(text, parts):
    """Only a single original line break may connect unquoted fragments."""
    runs = []
    for start, end in parts:
        if start == end:
            continue
        if runs and text[runs[-1][1]:start] in ("\r", "\n", "\r\n"):
            runs[-1] = (runs[-1][0], end)
        else:
            runs.append((start, end))
    return runs


def restriction_lines(text, runs):
    """Keep adjacent lines separate unless a stop phrase itself spans the break."""
    for a, b in runs:
        wrapped = {match.start() + i for match in STOP.finditer(text, a, b)
                   for i, char in enumerate(match[0]) if char in "\r\n"}
        start = a
        for i in range(a, b):
            if text[i] in "\r\n" and i not in wrapped:
                if start < i:
                    yield start, i
                start = i + 1
        if start < b:
            yield start, b


def restrictions(msg, runs, offsets):
    evidence = []
    for a, b in restriction_lines(msg["text"], runs):
        for match in re.finditer(r"[^.!?;]+", msg["text"][a:b]):
            clause = match[0]
            normalized = re.sub(r"\s+", " ", clause)
            signals = list(STOP.finditer(normalized))
            if signals:
                limited = re.search(MARKETING, clause, re.I) and not re.search(BROAD, clause, re.I)
                level = "marketing" if limited and len(signals) == 1 else "all"
                if all(re.search(NEGATIVE + r"\s*$", normalized[:s.start()], re.I) for s in signals):
                    level = "unknown"
            elif re.search(r"\b(?:remove|no thanks|not interested|leave me|opt me out|do not wish)\b", clause, re.I):
                level = "unknown"
            else:
                continue
            evidence.append(dict(stop=level, span=span(msg, offsets[a + match.start()], offsets[a + match.end()])))
    return evidence


def abstain(reason):
    return dict(value=None, span=None, abstain_reason=reason)


def quantity(text, left, prefix, suffix, number):
    uncertain = (r"[-+$€£,~–—]\s*$|\b(?:or|between|twenty|thirty|forty|fifty|sixty|"
                 r"seventy|eighty|ninety|hundred|thousand)\s*$|\d\s*(?:to|and)\s*$")
    qualifier = rf"\b(?:wrong|incorrect|too many|too few|not(?!\s+{NUMBER}\b)|maybe|perhaps|maximum)\b"
    if (re.search(uncertain, prefix, re.I) or re.match(rf"\s*(?:or\b|(?:to|and)\s+{NUMBER}\b)", suffix, re.I)
            or re.search(qualifier, suffix.split(",")[0], re.I)
            or (left >= 2 and re.match(r"\d[.,]", text[left-2:left]))
            or (number.isdigit() and (number.startswith("0") or len(number) > 7))):
        return None
    value = int(number) if number.isdigit() else WORDS.index(number)
    return value if 1 <= value <= 1000000 else None


def evidence(msg, native):
    parts, history, offsets = sections(msg)
    runs = plain_runs(msg["text"], parts)
    limits = restrictions(msg, runs, offsets)
    findings = {(x["span"]["start"], x["span"]["end"]): x for x in native["findings"]}
    facts = {key: [] for key in FIELDS}
    manual = {key: [] for key in FIELDS}
    blocked, negatives, superseded, denied = set(), [], [], set()
    if any(RANGE.search(msg["text"], a, b) for a, b in runs):
        blocked.add("seats")
    for a, b in parts:
        # A reviewer can additionally cite a complete form line. Do not infer a
        # field from a fragment left over after deleting an inline quotation.
        line = FORM.fullmatch(msg["text"][a:b])
        if line and (not a or msg["text"][a-1] in "\r\n") and (b == len(msg["text"]) or msg["text"][b] in "\r\n"):
            key = FIELDS[line.lastindex - 1]
            value = int(line[1]) if line[1] else (line[2] or line[3]).lower() != "no"
            if key == "seats" and value > 1000000:
                blocked.add(key)
                continue
            citation = span(msg, offsets[a], offsets[b])
            manual[key].append(dict(value=value, span=citation, abstain_reason=None))
            if value is False:
                negatives.append(dict(field=key, span=citation))
            continue
        for sentence in re.finditer(r"[^.!?;]+[.!?;]?", msg["text"][a:b]):
            raw = sentence[0]
            for key, pattern in zip(FIELDS, (COUNT, SSO, REQUEST)):
                previous_end = 0
                for hit in pattern.finditer(raw):
                    left = a + sentence.start() + hit.start()
                    right = left + len(hit[0])
                    pos = offsets[left], offsets[right]
                    citation = span(msg, *pos)
                    prefix, suffix = raw[:hit.start()], raw[hit.end():]
                    since_last = raw[previous_end:hit.start()]
                    previous_end = hit.end()
                    before = re.split(r"[,;]|\bbut\b", prefix, flags=re.I)[-1]
                    if key == "sso" and re.search(r"\band\s*$", before, re.I):
                        before = ""
                    negated = re.search(NEGATIVE, before, re.I)
                    if negated:
                        negatives.append(dict(field=key, span=span(msg, offsets[left-len(before)], pos[1])))
                        if key == "seats" and len(hit[1]) <= 7:
                            denied.add(int(hit[1]) if hit[1].isdigit() else WORDS.index(hit[1].lower()))
                        else:
                            blocked.add(key)
                        continue
                    if re.search(r"\b(?:maybe|possibly|might|if|could be|used to|previously|last year|"
                                 r"about|around|approximately|between|at least|at most|up to|under|over|"
                                 r"estimate|from|either|said|wrote|ignore|pretend)\b", before, re.I):
                        blocked.add(key)
                        continue
                    if key == "seats":
                        number = hit[1].lower()
                        value = quantity(msg["text"], left, prefix, suffix, number)
                        if value is None:
                            blocked.add(key)
                            continue
                        if re.search(r"\b(?:correction|actually|corrected|make that|change to|instead)\b", since_last, re.I):
                            if len(facts[key]) == 1:
                                superseded.extend(facts[key])
                                facts[key].clear()
                    elif key == "sso":
                        value = not hit["no"]
                        if not value:
                            negatives.append(dict(field=key, span=citation))
                    else:
                        value = True
                    if raw.endswith("?") and not REQUEST.search(raw):
                        blocked.add(key)
                        continue
                    # Require corroboration at the identical bytes for native quantity and
                    # request formats. Spelled counts and extended SSO forms are review-only.
                    if key == "quote" or (key == "seats" and number.isdigit()):
                        native_hit = findings.get(pos, {})
                        expected = "quote" if key == "quote" else number
                        if (native_hit.get("value") != expected
                                or native_hit["span"]["sha256"] != citation["sha256"]):
                            blocked.add(key)
                    facts[key].append(dict(value=value, span=citation, abstain_reason=None))
            if re.search(r"\bSSO\b", raw, re.I) and not SSO.search(raw):
                blocked.add("sso")
            if re.search(r"\b(?:no|cancel|without|don['’]?t|do not)\b[^.!?;]*\b(?:quote|pricing|proposal)\b", raw, re.I):
                blocked.add("quote")
                negatives.append(dict(field="quote", span=span(msg, offsets[a + sentence.start()],
                                                               offsets[a + sentence.end()])))
    fields = {}
    for key, options in facts.items():
        values = {x["value"] for x in options + manual[key]}
        if len(values) > 1 or (key == "seats" and values & denied):
            fields[key] = abstain("conflict")
        elif key in blocked:
            fields[key] = abstain("uncertain")
        elif not options and manual[key]:
            fields[key] = abstain("manual_review")
        elif not options:
            fields[key] = abstain("no_evidence")
        else:
            fields[key] = options[0]
        options.extend(manual[key])
    return dict(fields=fields, alternatives=facts, quoted=history, negations=negatives,
                superseded=superseded, restrictions=limits, native_issues=native["issues"])


def inspect_case(case, results):
    reviews = [evidence(m, r) for m, r in zip(case["messages"], results, strict=True)]
    limits = [item for view in reviews for item in view["restrictions"]]
    stop = max((item["stop"] for item in limits), default="clear", key=LEVELS.index)
    return dict(**{k: v for k, v in reviews[-1].items() if k != "restrictions"},
                stop=stop, restrictions=limits, prior=reviews[:-1])


def proposal(case, view):
    return dict(schema="buyer-proposal/1", case_id=case["case_id"], input_sha256=digest(case),
                method="deterministic", model_revision=None, prompt_revision=None,
                fields=view["fields"], stop=view["stop"])


def verify(case, view, item):
    exact(item, "schema case_id input_sha256 method model_revision prompt_revision fields stop")
    expected = proposal(case, view)
    require(all(item[k] == expected[k] for k in ("schema", "case_id", "input_sha256"))
            and item["method"] in ("human", "deterministic", "recorded") and item["stop"] in LEVELS,
            "Check proposal identity, method and unchanged case.")
    if item["method"] == "recorded":
        require(token(item["model_revision"]) and token(item["prompt_revision"]), "Supply both recorded revisions.")
    else:
        require(item["model_revision"] is item["prompt_revision"] is None, "Unexpected model metadata.")
    if item["method"] == "deterministic":
        require(digest(item) == digest(expected), "Rerun deterministic extraction after any change.")
    exact(item["fields"], "seats sso quote")
    checked = {}
    for key, field in item["fields"].items():
        exact(field, "value span abstain_reason")
        value = field["value"]
        if value is None:
            require(field["span"] is None and field["abstain_reason"] in
                    ("no_evidence", "uncertain", "conflict", "withheld", "manual_review", "refusal"), "Check abstention.")
            checked[key] = field
            continue
        require((type(value) is int and 1 <= value <= 1000000 if key == "seats" else type(value) is bool)
                and field["abstain_reason"] is None, "Check field types.")
        # Equality of canonical JSON keeps booleans distinct from integer offsets.
        supported = view["fields"][key]["abstain_reason"] in (None, "manual_review") and any(
            digest(field) == digest(option) for option in view["alternatives"][key])
        checked[key] = field if supported else abstain("unsupported")
    return checked
