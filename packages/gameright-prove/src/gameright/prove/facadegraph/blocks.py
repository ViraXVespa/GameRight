from __future__ import annotations
from collections import defaultdict
from hashlib import sha1
from .module import _Module


def _duplicated_blocks(
    files: list[tuple[str, list[tuple[str, int]]]],
    *,
    min_block: int,
    min_score: int,
) -> tuple[int, list[tuple[tuple[str, int], ...]]]:
    """Repeated code blocks across one unit's files.

    ``files`` is (rel path, normalized lines) per file. Returns
    (duplicated line total, block locations): each block is the
    tuple of (rel, first line) it stands at, copies beyond the
    first counting (copies-1) x block length into the total,
    judged at the gate score. A seed window with very many
    occurrences is reported at the window's own length rather
    than extended pairwise, so a boilerplate-dense unit stays
    bounded.
    """
    seq: list[tuple[str, str, int]] = []  # (norm, rel, lineno)
    for rel, lines in files:
        seq.extend((norm, rel, lineno) for norm, lineno in lines)
    norms = [row[0] for row in seq]
    seeds: dict[str, list[int]] = defaultdict(list)
    for i in range(len(norms) - min_block + 1):
        digest = sha1("\n".join(norms[i : i + min_block]).encode()).hexdigest()
        seeds[digest].append(i)
    blocks: dict[tuple[str, ...], set[int]] = defaultdict(set)
    for starts in seeds.values():
        if len(starts) < 2:
            continue
        if len(starts) > 20:
            for start in starts:
                blocks[tuple(norms[start : start + min_block])].add(start)
            continue
        for a in range(len(starts)):
            for b in range(a + 1, len(starts)):
                i, j = starts[a], starts[b]
                length = min_block
                while (
                    i + length < len(norms)
                    and j + length < len(norms)
                    and norms[i + length] == norms[j + length]
                ):
                    length += 1
                back = 0
                while (
                    i - back - 1 >= 0
                    and j - back - 1 >= 0
                    and norms[i - back - 1] == norms[j - back - 1]
                ):
                    back += 1
                content = tuple(norms[i - back : i + length])
                blocks[content].add(i - back)
                blocks[content].add(j - back)
    total = 0
    locations: list[tuple[tuple[str, int], ...]] = []
    for content, starts in blocks.items():
        score = (len(starts) - 1) * len(content)
        if score < min_score:
            continue
        total += score
        locations.append(
            tuple(sorted((seq[s][1], seq[s][2]) for s in starts))
        )
    locations.sort()
    return total, locations


def _parallel_families(
    modules: dict[str, _Module], members: frozenset[str]
) -> list[tuple[str, list[tuple[str, str, int, int]], int]]:
    """Function families implemented in parallel inside a unit.

    Functions are grouped by the longest name suffix (at least
    two underscore-separated tokens) they share across differing
    prefixes — the ``_baseline_lines`` / ``_dupe_baseline_lines``
    / ``_component_baseline_lines`` shape. A group reports when
    it carries at least three members spanning at least thirty
    lines; its figure is the lines standing beyond the first
    (largest) implementation — the unification mass, stated
    beside the verbatim repeated-block figure, never merged
    with it.
    """
    funcs: list[tuple[str, str, int, int]] = []  # (name, module, lineno, span)
    for name in sorted(members):
        for fname, lineno, span in modules[name].functions:
            funcs.append((fname, name, lineno, span))
    by_suffix: dict[str, list[tuple[str, str, int, int]]] = defaultdict(list)
    for entry in funcs:
        tokens = entry[0].split("_")
        for cut in range(1, len(tokens) - 1):
            suffix = "_".join(tokens[cut:])
            if len(suffix.split("_")) >= 2:
                by_suffix[suffix].append(entry)
    groups: list[tuple[str, list[tuple[str, str, int, int]]]] = []
    for suffix, entries in by_suffix.items():
        prefixes = {entry[0][: len(entry[0]) - len(suffix)] for entry in entries}
        if len(entries) >= 3 and len(prefixes) >= 3:
            groups.append((suffix, entries))
    groups.sort(key=lambda row: (-len(row[0]), row[0]))
    claimed: set[tuple[str, str, int]] = set()
    report: list[tuple[str, list[tuple[str, str, int, int]], int]] = []
    for suffix, entries in groups:
        members_left = [
            entry
            for entry in entries
            if (entry[0], entry[1], entry[2]) not in claimed
        ]
        if len(members_left) < 3:
            continue
        total_span = sum(entry[3] for entry in members_left)
        if total_span < 30:
            continue
        excess = total_span - max(entry[3] for entry in members_left)
        if excess <= 0:
            continue
        claimed.update((e[0], e[1], e[2]) for e in members_left)
        report.append((suffix, sorted(members_left), excess))
    return report
