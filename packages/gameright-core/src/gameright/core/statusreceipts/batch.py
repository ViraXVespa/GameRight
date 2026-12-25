from __future__ import annotations
import re


# A merge named in the checkable form: PR #512, or a list
# under one heading — PRs #499/#507/#509. The list runs on
# slashes only: a comma after a PR number opens prose
# again (``PR #512, merge `…`; #511 closed``), and a
# number in that prose is not a PR naming.
_PR_FORM_RE = re.compile(
    r"\bPRs?\s+#(\d+)((?:\s*/\s*#?\d+)*)", re.IGNORECASE
)


_NUM_RE = re.compile(r"#(\d+)")


# A line claims a merge in these words; with no PR named
# anywhere on it, the claim is uncheckable.
_CLAIM_RE = re.compile(r"\b(merged|merges|merging|landed)\b", re.IGNORECASE)


def parse_batch(text: str) -> dict:
    """One batch's namings: ``named`` — the PR numbers it
    names in the checkable form (PR #N, or a slash list
    under one PRs heading), each with its naming count;
    ``bare`` — the numbers it names only as bare #N,
    never inside a PR form; ``unnamed_claims`` — the
    lines that claim a merge in merge vocabulary and name
    no number at all, so the claim cannot be checked.
    The gloss is never judged: this reads coverage, not
    wording."""
    named: dict[int, int] = {}
    spans: list[tuple[int, int]] = []
    for match in _PR_FORM_RE.finditer(text):
        numbers = [int(match.group(1))]
        numbers.extend(
            int(digits) for digits in re.findall(r"\d+", match.group(2))
        )
        for number in numbers:
            named[number] = named.get(number, 0) + 1
        spans.append(match.span())
    bare: set[int] = set()
    for match in _NUM_RE.finditer(text):
        if any(start <= match.start() < end for start, end in spans):
            continue
        bare.add(int(match.group(1)))
    unnamed_claims: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and _CLAIM_RE.search(stripped) and not _NUM_RE.search(
            stripped
        ):
            unnamed_claims.append(stripped)
    return {"named": named, "bare": bare, "unnamed_claims": unnamed_claims}
