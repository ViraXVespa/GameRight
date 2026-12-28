"""The prove ruleset's per-check fragment composition (GR #2474).

A tree's prove ruleset (design/prove_rules.yaml) states its
checks under one ``checks:`` mapping; a landing that births a
check or retunes one re-keys that one mapping. The fragment
form: each check's entry stands in its own file under
``design/prove_rules.d/`` — one file per check, carrying that
check's entry (its settings mapping) as its top level — and
every reader of the ruleset composes the fragments into the
parsed file through the two helpers here: the prove package's
ruleset loader, and core's own cisetup readers, which read the
same file from below the prove package and so compose here
too, beside parse_routes, the subset-parse home both stand
on. A check declared in both forms, a fragment carrying no
entry or carrying a ``checks`` block of its own, and a
fragment the subset scan cannot use are each refused in
plain words — a declaration the composition dropped in
silence would read as a judgement the tree never made (the
cisetup readers' own stated refusal, carried to the form).
"""
from __future__ import annotations
from collections.abc import Iterable
from pathlib import Path
from .routes import (
    _clip,
    _subset_holds_entries,
    _subset_scan_problem,
    parse_routes,
)


#: The fragment folder's name (GR #2474): a tree's per-check
#: prove-rules entries stand as fragments — one file per
#: check, carrying that check's entry alone — in a folder of
#: this name beside prove_rules.yaml:
#: ``design/prove_rules.d/<check>.yaml``.
PROVE_RULES_FRAGMENT_DIR = "prove_rules.d"


def check_fragments_beside(
    rules_path: Path,
) -> tuple[list[tuple[str, str]], str]:
    """(fragments, problem) for the prove_rules.d folder beside
    a prove_rules.yaml path: (check name, fragment text) pairs
    in check-name order, read from the folder's ``*.yaml``
    files. No folder standing is ([], "") — the monolith form
    stands alone, as it always has. A fragment that cannot be
    read is a plain-words problem: the folder stands, so its
    declarations are part of the tree's ruleset, and a read
    that skipped one would compose a ruleset the tree did
    not declare."""
    folder = rules_path.parent / PROVE_RULES_FRAGMENT_DIR
    if not folder.is_dir():
        return [], ""
    fragments = []
    for fragment in sorted(folder.glob("*.yaml")):
        where = f"design/{PROVE_RULES_FRAGMENT_DIR}/{fragment.name}"
        try:
            raw = fragment.read_bytes()
        except OSError as exc:
            return [], f"{where} cannot be read: {exc.strerror or exc}"
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            return [], f"{where} is not readable UTF-8 text"
        fragments.append((fragment.stem, text))
    return fragments, ""


def compose_check_fragments(
    data: dict, fragments: Iterable[tuple[str, str]]
) -> tuple[dict, str]:
    """(data, problem) with the per-check fragments composed
    into data's ``checks`` mapping. Each fragment's text is
    one check's entry in the routes subset, parsed by the
    same parser; the checks compose beside the file's own in
    the order the fragments are given (check_fragments_beside
    gives check-name order). An empty fragment composes as
    the empty entry — the declaration the monolith's bare key
    carried: the check stands declared, with no settings.
    The refusal forms are compose_door_fragments' own,
    carried to this surface: a fragment the subset scan
    cannot use, a fragment carrying a ``checks`` block of
    its own, and a check declared both in the file and in a
    fragment (or by two fragments) are each refused with a
    plain-words problem — a check's entry stands in exactly
    one place."""
    checks = data.get("checks")
    if checks is None:
        checks = {}
    if not isinstance(checks, dict):
        return data, (
            "design/prove_rules.yaml declares 'checks' as "
            f"{checks!r}, not a mapping of check names to their "
            "settings — the fragments have no mapping to "
            "compose into"
        )
    composed = dict(checks)
    for name, text in fragments:
        where = f"design/{PROVE_RULES_FRAGMENT_DIR}/{name}.yaml"
        if not _subset_holds_entries(text):
            # The empty entry, in fragment form: the check
            # stands declared with no settings, as its bare
            # key stood in the monolith — the scan's empty
            # refusal is answered by the declaration itself.
            entry = {}
            if name in composed:
                return data, (
                    f"{where} declares check {name!r}, which already "
                    "stands declared — a check's entry stands in "
                    "exactly one place: under design/prove_rules.yaml's "
                    "'checks' mapping, or in its own fragment"
                )
            composed[name] = entry
            continue
        problem = _subset_scan_problem(
            text, "prove-rules", lambda line: _clip(line, 80)
        )
        if problem:
            return data, f"{where} is not readable prove rules: {problem}"
        entry = parse_routes(text)
        if "checks" in entry:
            return data, (
                f"{where} declares a 'checks' block — a fragment "
                "carries one check's entry as its top level, not "
                "the checks mapping"
            )
        if name in composed:
            return data, (
                f"{where} declares check {name!r}, which already "
                "stands declared — a check's entry stands in "
                "exactly one place: under design/prove_rules.yaml's "
                "'checks' mapping, or in its own fragment"
            )
        composed[name] = entry
    out = dict(data)
    out["checks"] = composed
    return out, ""
