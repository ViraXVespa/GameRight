"""catalogs — generated surfaces and doc references (demo: tool-docs).

Split out of ``prove.py`` along the check boundaries (issue
#307); semantics unchanged.
"""
from __future__ import annotations

import re
from pathlib import Path

from gameright.core import generate as _generate
from gameright.core.found import Found, _missing_root, _rel, _walk
from gameright.core.registry import Registry, load_registry


# --------------------------------------------------------------------------
# catalogs — generated surfaces and doc references (demo: tool-docs)
# --------------------------------------------------------------------------


def _ref_re(registry: Registry) -> re.Pattern:
    """The ``gameright <group> <command>`` doc-reference pattern.

    The group set is derived from the registry itself: the hardcoded
    list this replaces (look|prove|shot|ship|doc) silently stopped
    covering the media, lint and img groups, so references to those
    commands were never checked."""
    groups = sorted({c.group for c in registry.commands()})
    return re.compile(
        r"gameright\s+(" + "|".join(map(re.escape, groups)) + r")\s+([a-z][a-z0-9-]*)"
    )


_RELEASE_HEADING_RE = re.compile(r"## \[?\d")


def _changelog_current(text: str) -> str:
    """A CHANGELOG.md's current surface: everything above the first
    release heading (``## M.m.p`` / ``## [M.m.p]``). Below that heading
    the file is assembled history, not live documentation."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if _RELEASE_HEADING_RE.match(line):
            return "\n".join(lines[:i])
    return text


def catalogs_check(root: Path, registry: Registry | None = None) -> Found:
    """A tree's generated surfaces match the registry; its docs' ``gameright``
    command references name real commands. A CHANGELOG.md is scanned
    only down to its first release heading — the assembled history
    below it legitimately names retired commands."""
    if not root.is_dir():
        return _missing_root(root, "catalogs")
    registry = registry if registry is not None else load_registry()
    problems: list[str] = []
    notes: list[str] = []

    stale: list[str] = []
    if (root / "generated").is_dir():
        stale = _generate.stale_files(root, registry)
        for name in stale:
            problems.append(
                f"generated/{name} is stale against the registry (regenerate it)"
            )
    else:
        notes.append(
            "no generated/ folder in this tree — the generated-surface "
            "check does not apply here"
        )

    ref_re = _ref_re(registry)
    known = {(c.group, c.name) for c in registry.commands()}
    refs = 0
    bad_refs: set[str] = set()
    for dirpath, filenames in _walk(root):
        for name in filenames:
            if not name.endswith(".md"):
                continue
            text = (dirpath / name).read_text(encoding="utf-8-sig", errors="replace")
            if name.lower() == "changelog.md":
                # A changelog's assembled release sections are history:
                # they record commands that have since been retired or
                # renamed (this repo's own 0.1.1 section records the
                # retirement of `gameright ship hash`). Only the current
                # surface — the preamble and any unreleased section
                # above the first release heading — is live material
                # whose references must name real commands.
                text = _changelog_current(text)
            for match in ref_re.finditer(text):
                refs += 1
                if (match.group(1), match.group(2)) not in known:
                    bad_refs.add(
                        f"{_rel(root, dirpath / name)}: `gameright {match.group(1)} "
                        f"{match.group(2)}` is not a registered command"
                    )
    problems += sorted(bad_refs)

    lines = [
        f"catalogs: {refs} gameright command references in docs, "
        f"{len(stale)} stale generated files"
    ]
    lines += notes
    lines += [f"FAIL\t{problem}" for problem in problems]
    if not problems:
        lines.append(
            "generated surfaces are current and every gameright reference "
            "names a real command"
        )
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={"refs": refs, "stale": len(stale), "problems": len(problems)},
    )
