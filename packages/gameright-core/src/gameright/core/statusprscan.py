"""The pr-verify body scan (issue #787): the PR
read's own text, scanned for the phrases GitHub's
auto-close parser would act on at merge.

Twice on the pack programme a landing closed the
programme issue it denominated as standing open
(PR #762, PR #781): each body carried a closing
keyword beside the issue's number inside a negation
("does not close #663"), and GitHub's parser reads
the keyword, not the sentence around it — the
negated phrase triggers exactly as the affirmative
does. Both were reopened same-act with the cause
named, and the diagnosis and the convention stand
on issue #663's face: non-closure is denominated
without a closing keyword adjacent to any issue
number — the standalone ``Refs #NNN`` line carries
the reference, and the prose states that the
programme continues in words the parser has no
keyword for.

The convention is a habit; habits lapse. This scan
is the machinery that catches the lapse before
merge: a section of the pr-verify verdict, over the
same canonical PR read the verdict already judges
(no second read route). It flags; it does not
block — a deliberate close is legitimate and
common, and the verdict's reader decides whether a
named close is the intended one.

The grammar is the parser's own, denominated
narrowly: a closing keyword (close, closes, closed,
fix, fixes, fixed, resolve, resolves, resolved)
beside a ``#N`` reference, in either order, with
nothing but whitespace between the two — that
adjacency is what the parser acts on. A keyword and
a reference separated by more than whitespace stand
beyond the denominated adjacency and do not flag;
a chain ("closes #1, #2") flags at its first
reference, the adjacency the parser's grammar
names. Word boundaries guard both sides, so a
keyword standing inside a longer word is no
keyword.

Where the read carries no body (and no comments),
the scan denominates itself unrun rather than
passing silently: an unread text is not certified
free of closing phrases.
"""
from __future__ import annotations

import re

_KEYWORD = (
    r"(?:closes|closed|close|fixes|fixed|fix"
    r"|resolves|resolved|resolve)"
)
_PATTERN = re.compile(
    rf"\b{_KEYWORD}\s+#\d+|#\d+\s+{_KEYWORD}\b",
    re.IGNORECASE,
)
_REF = re.compile(r"#(\d+)")


def scan_text(text: str) -> list[dict]:
    """The closing phrases in one text, in order:
    each hit names the matched text and the issue
    it would close on merge."""
    hits = []
    for match in _PATTERN.finditer(text):
        hits.append(
            {
                "text": match.group(0),
                "issue": int(_REF.search(match.group(0)).group(1)),
            }
        )
    return hits


def scan_payload(payload: object) -> dict:
    """The scan over the PR read's carried texts:
    the body, and the comments where the read
    carries them. ``ran`` stands False when the
    read carries no text at all — the scan then
    denominates itself unrun, never clean."""
    hits: list[dict] = []
    texts = 0
    if isinstance(payload, dict):
        body = payload.get("body")
        if isinstance(body, str):
            texts += 1
            hits.extend(
                {"surface": "body", **hit} for hit in scan_text(body)
            )
        comments = payload.get("comments")
        if isinstance(comments, list):
            for entry in comments:
                if isinstance(entry, dict) and isinstance(
                    entry.get("body"), str
                ):
                    texts += 1
                    hits.extend(
                        {"surface": "comment", **hit}
                        for hit in scan_text(entry["body"])
                    )
    return {"ran": texts > 0, "texts": texts, "hits": hits}


def scan_section(scan: dict) -> tuple[list[str], dict]:
    """(lines, fields) for the verdict's body-scan
    section. The scan never moves the verdict's
    status: flagged is a denomination the reader
    judges, not a colour the command derives."""
    fields: dict = {
        "body_scan_hits": [
            {
                "surface": hit["surface"],
                "text": hit["text"],
                "issue": hit["issue"],
            }
            for hit in scan["hits"]
        ]
    }
    if not scan["ran"]:
        fields["body_scan"] = "unrun"
        return (
            [
                "PR verify: the body scan stands unrun — the "
                "PR read carries no body (and no comments) for "
                "it to read; an unread text is not certified "
                "free of closing phrases."
            ],
            fields,
        )
    if not scan["hits"]:
        fields["body_scan"] = "clean"
        return (
            [
                "PR verify: the body scan read the PR read's "
                f"text ({scan['texts']} text(s)) and found no "
                "closing keyword beside an issue reference — "
                "nothing in it would close an issue on merge."
            ],
            fields,
        )
    fields["body_scan"] = "flagged"
    lines = [
        f"PR verify: BODY SCAN FLAG — the PR's {hit['surface']} "
        f"carries {hit['text']!r}: a closing keyword beside "
        f"issue #{hit['issue']}. GitHub's parser reads the "
        "keyword, not the sentence around it — this phrase "
        f"would close #{hit['issue']} on merge, negated or not."
        for hit in scan["hits"]
    ]
    lines.append(
        "PR verify: the body scan flags; it does not block. "
        "A deliberate close is legitimate, and the flag is "
        "its record; where the close is not intended, the "
        "convention's form is the remedy — the standalone "
        "Refs line carries the reference, and the prose "
        "states that the programme continues with no closing "
        "keyword beside any issue number."
    )
    return lines, fields
