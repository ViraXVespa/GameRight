"""The sweep's excision and its verification (issue #676).

The cutting half of ``sweepcore``'s classification: given
the line ranges a plan condemns, produce the edited text,
and — the half that matters — judge a finished excision
independently of the plan that made it. The seam rule is
the whole subtlety: an excision removes its ranges and,
where a range stood between two blank lines, one of those
blanks, so a removal never leaves a doubled blank gap
behind; where a range ran to the very start or end of the
text, the blank it stood against goes. The verification
holds an edit to exactly that and nothing else.
"""
from __future__ import annotations


def _seam_drops(lines: list[str], removed: list[tuple[int, int]]) -> set[int]:
    """The blank lines an excision takes at its seams, so
    a removal never leaves a doubled blank gap behind:
    where a removed range stood between two blank lines,
    one of them goes; where a range ran to the very start
    or end of the text, the blank line it stood against
    goes. Each seam drops at most the blanks the rule
    names — the verification walk below holds the
    excision to exactly this."""
    drops: set[int] = set()
    gone = set()
    for first, end in removed:
        gone.update(range(first, end))
    for first, end in removed:
        before = first - 1
        after = end
        if before >= 0 and after < len(lines):
            if not lines[before].strip() and not lines[after].strip():
                drops.add(after)
        elif after >= len(lines) and before >= 0 and not lines[before].strip():
            drops.add(before)
        elif before < 0 and after < len(lines) and not lines[after].strip():
            drops.add(after)
    return drops - gone


def excised_lines(lines: list[str], removed: list[tuple[int, int]]) -> list[str]:
    gone = set()
    for first, end in removed:
        gone.update(range(first, end))
    gone |= _seam_drops(lines, removed)
    return [line for i, line in enumerate(lines) if i not in gone]


def verify_excision(old_text: str, new_text: str, removed: list[tuple[int, int]]) -> str:
    """Judge a finished excision independently of the
    plan that made it. The old text's lines outside the
    removed ranges must stand in the new text unchanged
    and in order: the non-blank lines must be identical
    as a sequence, and in every blank gap between them
    the new text must carry exactly the old gap's blanks
    minus the seam blanks the seam rule drops there —
    no more, no fewer. Returns "" for a verified
    excision, else a plain-words problem. This is the
    byte-identity check outside the excised spans: a
    single altered character anywhere else fails it."""
    old_lines = old_text.split("\n")
    new_lines = new_text.split("\n")
    gone = set()
    for first, end in removed:
        gone.update(range(first, end))
    droppable = _seam_drops(old_lines, removed)

    def gaps(
        lines: list[str], skip: set[int], drops: set[int]
    ) -> tuple[list[str], list[tuple[int, int]]]:
        """(nonblank lines, gaps) for one text: the
        content lines in order, and one (blank count,
        seam-drop count) per blank gap — the head gap,
        the gap after each content line, the tail gap."""
        nonblank: list[str] = []
        spans: list[tuple[int, int]] = []
        blanks = seam = 0
        for i, line in enumerate(lines):
            if i in skip:
                continue
            if line.strip():
                nonblank.append(line)
                spans.append((blanks, seam))
                blanks = seam = 0
            else:
                blanks += 1
                if i in drops:
                    seam += 1
        spans.append((blanks, seam))
        return nonblank, spans

    old_nonblank, old_gaps = gaps(old_lines, gone, droppable)
    new_nonblank, new_gaps = gaps(new_lines, set(), set())
    if old_nonblank != new_nonblank:
        for i, (want, got) in enumerate(zip(old_nonblank, new_nonblank)):
            if want != got:
                return (
                    f"content line {i + 1} outside the excised spans stands "
                    f"altered: {want!r} became {got!r}"
                )
        return (
            f"the edited text carries {abs(len(old_nonblank) - len(new_nonblank))} "
            "content line(s) too many or too few outside the excised spans"
        )
    for i, ((old_blanks, seam), (new_blanks, _)) in enumerate(zip(old_gaps, new_gaps)):
        if new_blanks != old_blanks - seam:
            return (
                f"blank gap {i + 1} carries {new_blanks} blank line(s); the "
                f"excision allows exactly {old_blanks - seam} there"
            )
    return ""
