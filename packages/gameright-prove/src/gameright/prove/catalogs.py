"""catalogs — generated surfaces and doc references (demo: tool-docs).

Split out of ``prove.py`` along the check boundaries (issue
#307); semantics unchanged.

Since issue #732 the generated surfaces' freshness is
stated, not failed: the surfaces are derived content,
so their freshness is the landing regeneration's office
(the auto-render, the reconcile act — regeneration at
landing, from the landed tree's own code), and a stale
surface earns a regeneration note on this check's output,
never a problem. What still fails is authored: a doc whose
``gameright`` reference names no registered command. Since
GR #2027 the job index's agreement with the registry
(a command with no row, or a row that names no command;
issue #1811) is stated, not failed, in the same form: the
index renders at the publish — CI judges the registry
definitions as ordinary code, and the publish act renders
and reads the index back — so a branch's standing index
disagreeing with the branch's registry is the expected
state of an uncoupled landing, named here as the publish
act's office, never a problem in the branch. In the
publish form the index stands unversioned in a branch at
all — a materialization a seat made, or none — and the
same statement covers both. The shape follows the roadmap
check's regeneration note (issue #733).

The reference scan reads the documents the repository
carries (``trackedfiles.repo_files`` — tracked, plus new
files not yet added; never an ignored file), so a
standing render's references are never judged here (GR
#3037): the render is derived content, and its agreement
with the registry is the publish render's read-back,
stated by the freshness and index legs above. A tree git
cannot list is walked whole, as before.
"""
from __future__ import annotations

import re
from pathlib import Path

from gameright.core import generate as _generate
from gameright.core.found import Found, _missing_root, _rel, _walk
from gameright.core.registry import Registry, load_registry

from .trackedfiles import repo_files


# This check's default ruleset entry (GR #2474): the failure
# classes its failures carry by default, stated here — in the
# check's own module — and composed into DEFAULT_PROVE_RULES
# by the ruleset's vocabulary at load. A tree's ruleset
# (design/prove_rules.yaml, and its per-check fragments under
# design/prove_rules.d/) overrides it per check.
DEFAULT_RULE = {"classes": ("drift",)}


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


def _regen_note(name: str) -> str:
    """The regeneration note a stale generated surface earns
    (#732): the surface is derived content, so its freshness
    is the publish render's office — the note names the
    surface and states plainly that no regeneration is owed
    in the change being judged. The staleness is read against
    the registry this check runs on; the publish render
    renders from the landed tree's own code, which is the
    read that settles it."""
    return (
        f"generated/{name} is stale against the registry this "
        "check runs on — derived content: the publish render "
        "regenerates it from the landed tree's own code, so "
        "no regeneration is owed in this change"
    )


def _index_note(disagreements: list[str]) -> str:
    """The note a standing job index that disagrees with the
    registry earns (GR #2027): the index renders at the
    publish, and its agreement with the registry is the
    publish act's read-back, so the disagreement is stated
    as that act's office — the disagreements are counted,
    not itemized as failures."""
    return (
        f"generated/{_generate.JOBS_FILE} disagrees with the "
        f"registry this check runs on ({len(disagreements)} "
        "disagreement(s)): the index renders at the publish "
        "by `gameright setup merge-render`, whose read-back "
        "verifies the rendered index against the landed "
        "registry, so no agreement is owed in this change"
    )


def catalogs_check(root: Path, registry: Registry | None = None) -> Found:
    """Its docs' ``gameright`` command references name real commands;
    the generated surfaces' freshness is stated as a
    regeneration note, never a failure (#732). Where ``generated/``
    stands, the job index's agreement with the registry is
    stated in the same form (GR #2027): the index renders at
    the publish and the publish act's read-back verifies it,
    so a disagreement — or a missing index — is a note,
    never a failure. A CHANGELOG.md is scanned only down to its
    first release heading — the assembled history below it
    legitimately names retired commands."""
    if not root.is_dir():
        return _missing_root(root, "catalogs")
    registry = registry if registry is not None else load_registry()
    problems: list[str] = []
    notes: list[str] = []

    stale: list[str] = []
    if (root / "generated").is_dir():
        stale = _generate.stale_files(root, registry)
        for name in stale:
            notes.append(_regen_note(name))
        jobs_path = root / "generated" / _generate.JOBS_FILE
        if jobs_path.is_file():
            disagreements = _generate.jobs_disagreements(
                jobs_path.read_text(encoding="utf-8"), registry
            )
            if disagreements:
                notes.append(_index_note(disagreements))
        else:
            notes.append(
                "jobs index is absent: generated/jobs.md — the "
                "publish act renders it at the publish "
                "(`gameright setup merge-render`), so no index "
                "is owed in this change (GR #2027)"
            )
    else:
        notes.append(
            "no generated/ folder in this tree — the generated-surface "
            "check does not apply here"
        )

    ref_re = _ref_re(registry)
    known = {(c.group, c.name) for c in registry.commands()}
    carried = repo_files(root)
    refs = 0
    bad_refs: set[str] = set()
    for dirpath, filenames in _walk(root):
        for name in filenames:
            if not name.endswith(".md"):
                continue
            rel = _rel(root, dirpath / name)
            if carried is not None and rel not in carried:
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
                        f"{rel}: `gameright {match.group(1)} "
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
            "every gameright reference names a real command"
            + (
                " (the generated surfaces stand current)"
                if not stale
                else " (the stale surfaces carry their regeneration "
                "note above, not a failure)"
            )
        )
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={"refs": refs, "stale": len(stale), "problems": len(problems)},
    )
