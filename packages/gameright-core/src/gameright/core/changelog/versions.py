from __future__ import annotations
from pathlib import Path
from ..changelogpool import (
    BUMPS,
    ENTRY_RE,
    KINDS,
    Entry,
    EntryError,
    Version,
    apply_bump,
    declared_reset,
    declared_version,
    is_working_name,
    largest_bump,
    load_entries,
    next_version,
    parse_entry,
    parse_mode_declaration,
    parse_version,
    read_entries_toggle,
    read_mode,
)
from .gitread import _git_text
from .headings import _unparseable_version_headings, changelog_versions


def base_from(tags: list[str], changelog_text: str) -> tuple[Version, str]:
    """The base version a derivation starts from.

    The newest version heading in CHANGELOG.md wins: the changelog is
    the reviewed, ordered record of releases, and the release tags are
    placed from it. (Before 2026-12-07 the largest ``v*`` tag won; the
    GameRight restart inverted that — after a version-line restart the
    tag set still carries the superseded lineage's tags, so the largest
    tag is no longer the current line.) While the changelog has no
    version heading yet, the latest ``v*`` tag is the base — unless the
    changelog carries headings that look like version headings but
    parse as none: then the record means to name its versions and
    derivation refuses, naming the heading, instead of silently
    adopting the tag as the base.
    """
    versions = changelog_versions(changelog_text)
    if versions:
        return versions[0], "CHANGELOG.md"
    unparseable = _unparseable_version_headings(changelog_text)
    if unparseable:
        raise EntryError(
            "CHANGELOG.md has a heading that looks like a version "
            f"heading but does not parse as one: {unparseable[0]!r} "
            "(recognized shapes: ## 1.2.3, ## v1.2.3, ## [1.2.3], "
            "## [v1.2.3]); refusing to derive the base version from "
            "the git tags instead"
        )
    parsed: list[Version] = []
    for tag in tags:
        try:
            parsed.append(parse_version(tag))
        except EntryError:
            continue
    if parsed:
        latest = max(parsed, key=lambda v: (v.major, v.minor, v.patch))
        return latest, f"tag v{latest} (no changelog version yet)"
    raise EntryError("no base version: no v* tags and no version in CHANGELOG.md")


def sequential_version(entries: list[Entry]) -> Version | None:
    """The sequential chain's end; None when nothing pends. A
    declared reset wins outright; otherwise the highest entry
    label — the last step of the chain the names record. A
    versionless working entry records no step: it claims no
    number, so it moves no chain end (issue #655)."""
    if not entries:
        return None
    reset = declared_reset(entries)
    if reset is not None:
        return reset
    labels = [entry.label for entry in entries if entry.label is not None]
    if not labels:
        return None
    return max(labels, key=lambda v: (v.major, v.minor, v.patch))


def derive_version(
    base: Version, entries: list[Entry], mode: str
) -> Version | None:
    """The version a pool's arithmetic proposes, under a derivation
    mode: pooled is ``next_version``; sequential and labelled are
    the chain's end — in a labelled pool each entry's label is its
    own landing position, so the line the pool stands on ends
    at its highest label, as a sequential chain does. A declared
    reset wins in every mode. The figure is the ``next``
    suggestion and the entry chain's own arithmetic — advice
    beside the name, never the name: a release takes the version
    its releaser states (issue #1192)."""
    if mode == "pooled":
        return next_version(base, entries)
    return sequential_version(entries)


def chain_head(base: Version, pending: list[Entry]) -> Version:
    """Where a sequential chain stands before a new entry joins:
    the pending pool's own chain end, or the base when nothing
    pends. A pooled pool's labels all name its derived version,
    so the head is that version — the migration starting point."""
    head = sequential_version(pending)
    return head if head is not None else base


def expected_label(base: Version, pending: list[Entry], entry: Entry) -> Version:
    """The label a new entry must carry in a sequential changelog:
    the standing chain head raised by the entry's own bump — or
    its declared reset target, which a restart entry names."""
    if entry.reset is not None:
        return entry.reset
    return apply_bump(chain_head(base, pending), entry.bump)


def _derivation_scope(
    mode: str, base_ref: str | None, standalone: bool = False
) -> str:
    """The scope line a derivation prints at its point of use
    (#564): the pool the derivation read, and the blindness no
    single derivation escapes — entries standing on other
    in-flight branches are in no pool this command can read, and
    under the sequential mode they renumber the chain when they
    land. The line names the remedy for the part anchoring cures:
    derive against the base ref the change check judges."""
    consequence = (
        "renumber the chain — and a label derived here with it"
        if mode in ("sequential", "labelled")
        else "move the derived version"
    )
    if base_ref:
        return (
            f"scope: derived from the pool at {base_ref} plus this "
            f"tree's own entries — entries on other unmerged "
            f"branches are still not visible and {consequence} "
            "when they land"
        )
    if standalone:
        return (
            "scope: no base ref stands for this tree (no remote "
            "base could be discovered), so the derivation reads "
            "this tree's pool — the only pool there is to read "
            f"here; entries on other in-flight branches are not "
            f"visible here and {consequence} when they land; "
            "--base-ref <ref> names a base to derive against"
        )
    return (
        "scope: derived from this tree's pool only — entries on "
        f"other in-flight branches are not visible here and "
        f"{consequence} when they land; --base-ref <ref> derives "
        "against that ref's pool, the base the change check judges"
    )


def _ref_resolves(root: Path, ref: str) -> bool:
    return (
        _git_text(
            root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"
        )
        is not None
    )


def _discover_base_ref(root: Path) -> tuple[str | None, bool, str | None]:
    """The base ref ``next`` anchors to when none is given (#783):
    the base the change check judges against, discovered from the
    tree's own remote — ``origin/HEAD`` (the remote's default
    branch, the check's usual base) or, where the symref was
    never set, ``origin/main``.

    Returns (ref, standalone, problem). A tree with no remote at
    all stands alone: no base pool exists anywhere else, so its
    own pool is the whole chain and the local read is not a
    partial one. A tree WITH a remote but no discoverable base
    ref is the ambiguous state the witness hit — a chain stands
    at the remote that this tree's pool only partially reads —
    so the answer comes back as a problem to refuse with, never
    a silent fall back to the partial pool."""
    target = _git_text(root, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD")
    if target:
        ref = target.strip().removeprefix("refs/remotes/")
        if ref and _ref_resolves(root, ref):
            return ref, False, None
    if _ref_resolves(root, "origin/main"):
        return "origin/main", False, None
    remotes = _git_text(root, "remote")
    if remotes and remotes.split():
        names = ", ".join(sorted(remotes.split()))
        return None, False, (
            f"this tree has a remote ({names}) but no base ref "
            "could be discovered for it: neither origin/HEAD nor "
            "origin/main resolves, so the pending chain standing "
            "at the base cannot be read from here. Refusing to "
            "state a version from this tree's pool alone — "
            "it is a partial read of that chain. Fetch the base "
            "branch, or name the base with --base-ref <ref>."
        )
    return None, True, None


def parse_diff(text: str) -> list[tuple[str, str]]:
    """Parse ``git diff --name-status`` output into (status, path) pairs.

    Rename/copy lines (``R100 old new``) become a delete of the old path
    plus an add of the new one — the only shape the checks care about.
    """
    pairs: list[tuple[str, str]] = []
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status = parts[0].strip()
        if not status:
            continue
        if status[0] in ("R", "C") and len(parts) >= 3:
            pairs.append(("D", parts[1].strip()))
            pairs.append(("A", parts[2].strip()))
        else:
            pairs.append((status[0], parts[-1].strip()))
    return pairs
