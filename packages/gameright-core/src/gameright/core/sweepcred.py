"""The sweep's credential-shaped class (issue #999).

A shipped pattern class for the surfaces the surface
sweep already covers — issue and PR bodies and issue
comments — denominated on issue #999's face in the
fenced opt-in form:

- The class is **named and off by default**. It runs
  only where a corpus carries its enablement line
  (``class<TAB>credential-shaped``) — an authored act,
  recorded where the corpus is recorded, exactly as a
  corpus entry is. This module is never consulted
  without that line.
- It carries **its own matcher**, fenced from the prose
  corpus: the prose matcher (``sweepcore``) is untouched
  and literal; nothing from a corpus enters this
  module's shapes, and none of its shapes enter the
  corpus. The two matchers share no pattern.
- Its findings file **under the class's own
  denomination** — credential-*shaped*: a shape match
  is a lead for review, never a verdict that a secret
  stands there, and never an excision. A lead names the
  item, the shape and the line, and shows only a masked
  head of the match — the matched string may be a live
  secret, so the lead points at the item and the human
  reads it there; the sweep copies it nowhere.

The shapes are the established secret formats of the
prior art (gitleaks' anchored rules, trufflehog's
detectors), kept to the anchored forms: provider key
and token formats with their fixed prefixes, a private
key's header line, a JSON web token's three segments,
a keyword-anchored credential assignment whose value
carries a digit or symbol mix, and a high-entropy run
(long, mixed-case, digit-bearing, entropy at or above
4.5 bits per character — a bar a hex run, whose ceiling
is 4.0, can never clear, so commit SHAs and checksums
in prose are not leads).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

#: The class's name — the name its enablement line
#: carries and its findings file under.
CLASS_NAME = "credential-shaped"

#: The entropy bar for the high-entropy shape, in bits
#: per character. Hex's ceiling is 4.0; random base64
#: stands near 6.0.
_ENTROPY_BAR = 4.5

#: The anchored shapes, in the order they claim a span:
#: a named format claims its span before the generic
#: shapes read the same ground. Each is (name, regex).
_SHAPES: tuple[tuple[str, re.Pattern], ...] = (
    ("aws-access-key", re.compile(r"(?<![0-9A-Z])(?:AKIA|ASIA|ABIA|ACCA)[0-9A-Z]{16}(?![0-9A-Z])")),
    ("github-token", re.compile(r"(?<![A-Za-z0-9_])gh[pousr]_[A-Za-z0-9]{36,}(?![A-Za-z0-9])")),
    ("github-token", re.compile(r"(?<![A-Za-z0-9_])github_pat_[A-Za-z0-9_]{40,}(?![A-Za-z0-9_])")),
    ("slack-token", re.compile(r"(?<![A-Za-z0-9])xox[baprs]-[A-Za-z0-9-]{10,}(?![A-Za-z0-9-])")),
    ("private-key", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")),
    ("jwt", re.compile(r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}(?![A-Za-z0-9_-])")),
)

#: A credential assignment: a credential keyword, an
#: ``=`` or ``:``, and a value. The value is judged in
#: code (length, and a digit or symbol in it) so a prose
#: phrase after a colon is not a lead.
_ASSIGNMENT = re.compile(
    r"\b(?:api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token"
    r"|client[_-]?secret|password|passwd)\b\s*[:=]\s*[\"']?"
    r"([A-Za-z0-9+/=_.\-]{12,})",
    re.IGNORECASE,
)

#: A candidate high-entropy run: base64's alphabet, long.
_RUN = re.compile(r"[A-Za-z0-9+/]{40,}={0,2}")


@dataclass(frozen=True)
class Lead:
    """One credential-shaped match in one text: a lead
    for review, never a verdict."""

    shape: str
    start: int  # character offsets into the text
    end: int
    line: int  # 1-based line the match starts on
    masked: str  # the match's head and length, never the whole match


def _masked(text: str) -> str:
    return f"{text[:4]}… ({len(text)} chars)"


def _entropy(run: str) -> float:
    counts: dict[str, int] = {}
    for ch in run:
        counts[ch] = counts.get(ch, 0) + 1
    n = len(run)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def _is_high_entropy(run: str) -> bool:
    return (
        any(ch.islower() for ch in run)
        and any(ch.isupper() for ch in run)
        and any(ch.isdigit() for ch in run)
        and _entropy(run) >= _ENTROPY_BAR
    )


def _assignment_value_is_shaped(value: str) -> bool:
    return len(value) >= 12 and (
        any(ch.isdigit() for ch in value) or any(ch in "+/=_-" for ch in value)
    )


def find_leads(text: str) -> list[Lead]:
    """Every credential-shaped match in the text, in
    text order. The anchored shapes claim their spans
    first; the assignment and entropy shapes read only
    ground no anchored shape claimed, so one secret
    earns one lead, under its most specific name."""
    claimed: list[tuple[int, int]] = []
    found: list[tuple[int, int, str]] = []

    def claim(start: int, end: int, shape: str) -> bool:
        if any(start < c_end and c_start < end for c_start, c_end in claimed):
            return False
        claimed.append((start, end))
        found.append((start, end, shape))
        return True

    for shape, pattern in _SHAPES:
        for match in pattern.finditer(text):
            claim(match.start(), match.end(), shape)
    for match in _ASSIGNMENT.finditer(text):
        if _assignment_value_is_shaped(match.group(1)):
            claim(match.start(1), match.end(1), "credential-assignment")
    for match in _RUN.finditer(text):
        if _is_high_entropy(match.group(0)):
            claim(match.start(), match.end(), "high-entropy")

    found.sort()
    return [
        Lead(
            shape=shape,
            start=start,
            end=end,
            line=text.count("\n", 0, start) + 1,
            masked=_masked(text[start:end]),
        )
        for start, end, shape in found
    ]
