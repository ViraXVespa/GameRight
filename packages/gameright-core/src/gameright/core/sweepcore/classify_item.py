from __future__ import annotations
from ..sweepcut import excised_lines
from .tags import Block, Hit, ItemPlan, Pattern, _HEADING_RE, _line_of, _line_starts, _paragraph_range, _residue_is_dressing, _section_range, find_hits


def classify_item(text: str, patterns: list[Pattern]) -> ItemPlan:
    """Classify one text's hits into blocks and plan the
    excision of the block-shaped ones. Queue-shaped hits
    never enter the new text's making: the planned text
    differs from the original only inside excised ranges."""
    lines = text.split("\n")
    starts = _line_starts(lines)
    hits = find_hits(text, patterns)
    blocks: list[Block] = []
    claimed: set[int] = set()  # line indexes already inside a block

    def hits_in(first: int, last: int) -> list[Hit]:
        lo, hi = starts[first], starts[last] + len(lines[last])
        return [h for h in hits if lo <= h.start and h.end <= hi]

    def judge(first: int, end: int) -> Block:
        """Judge the unit lines[first:end] by the hits it
        holds: a record hit queues the unit as a record;
        grant hits whose removal leaves only dressing
        make it a block; anything else is woven. A unit
        opening with a heading line is also a block when
        everything under the heading is block-shaped on
        its own — the heading is the banned block's own
        title, part of the block it titles."""
        inside = hits_in(first, end - 1)
        names = sorted({h.pattern.text for h in inside})
        if any(h.pattern.tag == "record" for h in inside):
            return Block(first, end, "record", names)
        block_text = "\n".join(lines[first:end])
        base = starts[first]
        spans = [(h.start - base, h.end - base) for h in inside if h.pattern.tag == "grant"]
        if spans and _residue_is_dressing(block_text, spans):
            return Block(first, end, "block", names)
        if _HEADING_RE.match(lines[first]) and first + 1 < end:
            body = judge(first + 1, end)
            if body.shape == "block":
                return Block(first, end, "block", names)
        return Block(first, end, "woven", names)

    # Heading hits first: a banned heading's unit is its
    # whole section, judged as one block.
    for hit in hits:
        line = _line_of(starts, hit.start)
        if line in claimed or not _HEADING_RE.match(lines[line]):
            continue
        first, end = _section_range(lines, line)
        block = judge(first, end)
        blocks.append(block)
        claimed.update(range(first, end))
    # Every remaining hit is judged over its paragraph.
    for hit in hits:
        line = _line_of(starts, hit.start)
        if line in claimed:
            continue
        last = _line_of(starts, max(hit.start, hit.end - 1))
        first, end = _paragraph_range(lines, line, last)
        block = judge(first, end)
        blocks.append(block)
        claimed.update(range(first, end))

    # A block-shaped paragraph that is a heading's whole
    # section — nothing between it and the heading but
    # blanks, nothing after it in the section but blanks
    # — takes the heading with it: the heading is that
    # block's title, and leaving it would strand a title
    # over nothing (the `## Authorization` sections).
    for block in blocks:
        if block.shape != "block":
            continue
        above = block.start_line - 1
        while above >= 0 and not lines[above].strip():
            above -= 1
        if above < 0 or not _HEADING_RE.match(lines[above]):
            continue
        _, section_end = _section_range(lines, above)
        if all(
            not lines[i].strip() or block.start_line <= i < block.end_line
            for i in range(above + 1, section_end)
        ):
            block.start_line = above

    blocks.sort(key=lambda b: b.start_line)
    removed = [(b.start_line, b.end_line) for b in blocks if b.shape == "block"]
    new_text = "\n".join(excised_lines(lines, removed)) if removed else text
    return ItemPlan(blocks=blocks, new_text=new_text, removed=removed)
