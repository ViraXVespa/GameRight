"""The lost-waits census (plan §9, §3.11): the reconciler's
standing measurement.

A wait is **lost** when it exists anywhere except the issue's own
face — on a sibling or parent issue's face, in a comment thread, in
a chat routing — because triage reads faces. The baseline census
(2026-12-16, taken before this system existed) found:
WhatDwellsBelow 12 lost of 27 open, DepthDriver 5 of 206, GameRight
0 of 6. The target is a census that finds zero, and the census keeps
re-running so the number is tracked, not remembered.

The mechanical read, per open issue:

- A wait is **carried** when the issue's face holds it: one of the
  §4.0 wait labels (``blocked``, ``needs-design-decision``,
  ``awaiting-verdict``, ``waiting-external``) — and for ``blocked``,
  the blocking issue referenced on the face.
- A wait is **lost** when wait evidence exists but the face does
  not carry it: the issue's own comments declare a wait its labels
  don't; another issue's face names this issue as waiting or as
  blocked-by something; or the issue is labeled ``blocked`` with no
  blocker referenced anywhere on its face (the wait's object is
  what is lost).

Wait evidence in text is read from the house's own forms:
``blocked by #N``, ``waiting on/for``, ``waits on``, ``held for``,
``gated by``, ``awaiting verdict``, ``needs a design decision``.
"""

from __future__ import annotations

import re

from .conventions import WAIT_LABELS

_WAIT_PATTERNS = (
    (re.compile(r"(?i)blocked\s+by\s+#(\d+)"), "blocked"),
    (re.compile(r"(?i)\bwaiting\s+(on|for)\b"), "waiting-external"),
    (re.compile(r"(?i)\bwaits\s+on\b"), "waiting-external"),
    (re.compile(r"(?i)\bheld\s+for\b"), "blocked"),
    (re.compile(r"(?i)\bgated\s+by\b"), "blocked"),
    (re.compile(r"(?i)\bawaiting\s+(a\s+)?verdict\b"), "awaiting-verdict"),
    (re.compile(r"(?i)\bneeds\s+a\s+design\s+decision\b"), "needs-design-decision"),
    (re.compile(r"(?i)\bdesign\s+decision\s+(is\s+)?(owed|needed|pending)\b"), "needs-design-decision"),
)

_REF_RE = re.compile(r"#(\d+)")


def _waits_in_text(text: str) -> set[str]:
    found = set()
    for pattern, label in _WAIT_PATTERNS:
        if pattern.search(text or ""):
            found.add(label)
    return found


def _face_text(issue) -> str:
    return (issue.body or "") + "\n" + "\n".join(c.body for c in issue.comments)


def _elsewhere_spans(text: str, own_number: int, known: set[int]) -> list[tuple[int, int]]:
    """Spans of ``text`` that declare a wait about ANOTHER issue —
    the umbrella narration shape ("step #7 is waiting on the
    vendor"). Those spans are evidence about the other issue (the
    census's third lost shape), not about this one."""
    spans: list[tuple[int, int]] = []
    for match in re.finditer(r"(?i)#(\d+)[^\n.]{0,80}?\b(blocked\s+by|waiting\s+on|waits\s+on|held\s+for)\b", text or ""):
        target = int(match.group(1))
        if target != own_number and target in known:
            spans.append(match.span())
    for match in re.finditer(r"(?i)\b(blocked\s+by|waiting\s+on|waits\s+on|held\s+for)\b[^\n.]{0,80}?#(\d+)", text or ""):
        target = int(match.group(2))
        if target != own_number and target in known:
            spans.append(match.span())
    return spans


def _self_waits(text: str, own_number: int, known: set[int]) -> set[str]:
    """Wait evidence in a body that is about the body's own issue:
    the elsewhere-declaring spans blanked out first."""
    if not text:
        return set()
    chars = list(text)
    for start, end in _elsewhere_spans(text, own_number, known):
        for idx in range(start, end):
            if chars[idx] != "\n":
                chars[idx] = " "
    return _waits_in_text("".join(chars))


def run_census(github, repos: list[str]) -> dict:
    """Count lost waits per repo. Returns, per repo: open issues,
    lost waits (issue numbers), and the carried-wait count — with
    the method on the record (this module's docstring)."""
    results: dict[str, dict] = {}
    for repo in repos:
        issues = [i for i in github.issues(repo) if i.state == "open"]
        by_number = {i.number: i for i in issues}
        lost: dict[int, str] = {}
        carried = 0
        # Waits declared on OTHER issues' faces about this one:
        # "step 3 waits on X" written on the parent, not on step 3.
        declared_elsewhere: dict[int, str] = {}
        for issue in issues:
            for match in re.finditer(r"(?i)#(\d+)[^\n.]{0,80}?\b(blocked\s+by|waiting\s+on|waits\s+on|held\s+for)\b", issue.body or ""):
                target = int(match.group(1))
                if target != issue.number and target in by_number:
                    declared_elsewhere.setdefault(target, f"declared on #{issue.number}'s face")
            for match in re.finditer(r"(?i)\b(blocked\s+by|waiting\s+on|waits\s+on|held\s+for)\b[^\n.]{0,80}?#(\d+)", issue.body or ""):
                target = int(match.group(2))
                if target != issue.number and target in by_number:
                    pass  # this issue declares its own wait on its own face — carried, checked below
        for issue in issues:
            face_waits = {lbl for lbl in issue.labels if lbl in WAIT_LABELS}
            body_waits = _self_waits(issue.body or "", issue.number, set(by_number))
            comment_waits = set()
            for comment in issue.comments:
                comment_waits |= _waits_in_text(comment.body)
            if face_waits:
                if "blocked" in face_waits and not _REF_RE.search(_face_text(issue)):
                    # The label is on the face but the wait's object
                    # is not: the wait is lost, not carried — a face
                    # carries a blocked wait only with its blocker
                    # referenced (this module's own definition).
                    lost[issue.number] = "labeled blocked, no blocker referenced on its face"
                else:
                    carried += 1
                continue
            # No wait on the face. Is a wait evidenced anywhere?
            if body_waits:
                lost[issue.number] = f"wait declared in its body ({', '.join(sorted(body_waits))}) but not carried on its face"
            elif comment_waits:
                lost[issue.number] = f"wait declared in its comments ({', '.join(sorted(comment_waits))}) but not carried on its face"
            elif issue.number in declared_elsewhere:
                lost[issue.number] = declared_elsewhere[issue.number] + ", not carried on its own face"
        results[repo] = {
            "open": len(issues),
            "lost": len(lost),
            "lost_issues": sorted(lost),
            "lost_detail": {str(k): v for k, v in sorted(lost.items())},
            "carried": carried,
        }
    return results
