"""Verify a complete sentence against a specific source and Unicode range."""
from pathlib import Path
import sys
from hashlib import sha256

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revenue_runtime import main, finding

OWNER = "knowledge operations"
NEXT = "Ask the editor to verify the sentence in context, its exact range and both independent digests."


def digest(value):
    return sha256(value.encode("utf8")).hexdigest()


def evaluate(t, p, cut):
    output = []
    for r in t["anchors"]:
        text, first, last = r["body"], r["start"], r["end"]
        issues = []
        if digest(text) != r["body_hash"]:
            issues.append("BODY_DRIFT")
        if not 0 <= first < last <= len(text):
            issues.append("BAD_RANGE")
        else:
            quote = text[first:last]
            marks = ".?!"
            left = first == 0 or (first >= 2 and text[first - 2] in marks and text[first - 1] == " ")
            right = last == len(text) or text[last] == " "
            if (not left or not right or quote[-1] not in marks or quote != quote.strip()
                    or len(quote) < 2 or any(m in quote[:-1] for m in marks)):
                issues.append("PARTIAL_SENTENCE")
            if digest(quote) != r["quote_hash"]:
                issues.append("QUOTE_DRIFT")
            if text.find(quote) != text.rfind(quote):
                issues.append("REPEATED_TEXT")
        if not r["context_ok"]:
            issues.append("REVIEW_CONTEXT")
        output.append(finding(r["id"], issues, anchored=not issues))
    return output, dict(anchored=sum(not r["issues"] for r in output),
                        drift=sum("BODY_DRIFT" in r["issues"] for r in output),
                        range_errors=sum(bool({"BAD_RANGE", "PARTIAL_SENTENCE"} & set(r["issues"])) for r in output),
                        repeated=sum("REPEATED_TEXT" in r["issues"] for r in output))


if __name__ == "__main__":
    main(__file__, evaluate, OWNER, NEXT)
