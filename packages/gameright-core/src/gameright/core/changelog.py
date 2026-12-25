"""``gameright doc changelog``: the repo's changelog mechanics, as one command.

This repo adopts the changelog scheme settled for the game repos
(``protocol/changelog-mechanics.md`` in WhatDwellsBelow), on its own
independent semver:

- Every change carries exactly one **entry file** in
  ``changelog/unreleased/``, named ``M.m.p-<slug>.md`` for the version it
  will release as. The entry declares a **bump** (major / minor / patch)
  and whether it **ships** — whether it changes the tools' behavior for
  the game repos that consume them (``ship: yes``) or is repo-internal
  (``ship: no``). There are no exempt changes — in a tree whose own
  declaration requires entries: ``changelog/entries`` (issue #1216)
  records the per-repo choice, ``entries: off`` for a tree whose
  changes carry no entries, and the change check reads it at run
  time and idles its entry requirement there; no declaration
  stands ``on``, the standing form.
- The version is **named, never derived** (the Author's ruling,
  2026-12-18 — issue #1192): the releaser names the version a
  release takes, stated as ``assemble``'s input, and the entry
  files only feed the changelog — their declared bumps sum into
  no version decision. The pool's arithmetic survives in two
  places, neither of which names a release: the entry-naming
  modes (``gameright.core.changelogpool``), which govern what an
  entry file is called while it stands in the pool —
  **sequential** by default, each entry naming the pending
  chain's next step so the pool reads as a sequence; **pooled**,
  declared in ``changelog/mode``, where every entry names the
  one version the pool currently expects, read against the
  newest heading in ``CHANGELOG.md`` (the reviewed, ordered
  record of releases; the ``v*`` tags are placed from it, and
  are the fallback while the changelog has no version heading
  yet); **labelled**, also declared in ``changelog/mode``,
  where the repo's standing convention names every entry for a
  version label, its own landing position in the version line,
  but the label is the landing step's assignment, never the
  author's claim (issue #761); or **weekly**, also declared,
  where an entry's label reads the calendar — ``0.<week>.
  <count>``, the week incrementing weekly from the repo's
  declared epoch (``changelog/epoch``) and the count its
  landing's order within the week, the landing step's
  assignment as under labelled (issue #1994) — and the
  ``next`` suggestion,
  which prints what the pool's arithmetic would propose, as
  advice the releaser may read: it names nothing and gates
  nothing. An entry's filename is a label, not a promise: the
  release takes the name its releaser states, whether or not
  the pool's labels expected it.
  Headings are recognized in the common shapes — ``## 1.2.3``,
  ``## v1.2.3``, ``## [1.2.3]``, ``## [v1.2.3]`` — read as written,
  never rewritten; a heading that looks like a version but parses as
  none makes the reading surfaces refuse, naming it, instead of falling back
  to the tags in silence.
- A **release** assembles the pending entries into ``CHANGELOG.md``
  under the version heading the releaser names, writes that version
  into the package version files, and deletes the entry files. CI
  places the ``v<version>`` tag on the release PR's merge commit.
- A version may stand **reserved** (issue #1327):
  ``changelog/reservations`` declares it as data — the version, the
  reason, the board conditions that lift it, and the issue a lift by
  the Author's word stands on. ``assemble`` naming a reserved version
  reads the conditions' state from the board itself at the act —
  never from the tree, never from the caller — and refuses while
  they stand unmet, naming each one; a board it cannot read refuses
  the reserved version with the unreadability named. A version the
  record does not name is never the guard's business: no board read,
  nothing changes.
- A version-line **restart** (a rename / new lineage) is a name
  below the standing line, chosen like any other name: the
  releaser states it at ``assemble``, and an entry carrying a
  ``reset: M.m.p`` header is the pool-carried declaration of the
  same name — the two must agree, and all reset declarations in
  a pool must agree with each other. The release check honors a
  declaration it can see (the entry was pending at the base); a
  restart whose entry was created and consumed by the release
  change itself is recognized by its shape — a new top version
  below the base, which no bump can produce — and validated for
  internal consistency instead. (GameRight's 0.1.0 restart of
  2026-12-07 is the first use, of the second kind: the tag set
  still carries the former lineage's tags, which is why the
  reading base is the changelog's newest heading, not the
  largest tag.)

Four actions:

- ``check`` — validate the pending entries, or (with ``--diff`` /
  ``--range`` and ``--base-ref``, as CI runs it) one change set: exactly
  one well-formed new entry, or a well-formed release. A sequential
  change set's new entry may carry the versionless working name
  (``next-<slug>.md``): it claims no number, so the check judges it
  by its position-to-be — the step the landing step assigns if the
  chain stands as read — and prints that position. A labelled
  change set's new entry is judged the same way whatever name it
  carries — the working name or a provisional label — because in
  that mode no authoring label is a claim; the mode's labels are
  judged instead on a landed tree (the local check, no change
  set), against the chain the standing entries themselves form.
- ``next`` — print the suggested next version and whether it ships:
  the pool arithmetic's proposal, presented as advice — the
  releaser names the version a release takes, and the suggestion
  names nothing and gates nothing. The suggestion is anchored to the base the change check judges
  a change set against: with ``--base-ref``, that ref; without
  one, the base ref discovered for this tree — the remote's
  default branch (``origin/HEAD``, else ``origin/main``) — read
  through the same batched base read the check uses, so the two
  commands cannot disagree on a tree where both can read. A
  tree with a remote but no discoverable base ref refuses in
  plain words, naming the failure, instead of stating a
  version from this tree's partial pool; a tree with no remote
  stands alone, and its own pool is the whole chain there is to
  read. Every derivation names its scope at the point of use:
  the pool it read, and that entries standing on other
  in-flight branches are in no pool it can read, so under the
  sequential mode they renumber the chain when they land
  (issues #564, #783).
- ``land`` — the landing step (``gameright.core.changelogland``):
  on a branch about to merge into a sequential repo, assign each
  versionless entry its chain number from the live chain at the
  base ref, and verify-and-correct any claimed label the chain's
  movement has taken — mechanically, as one commit — then the
  merge proceeds (issue #655). In a labelled repo the same step
  assigns each entry the next label in the repo's own line,
  derived from the standing entries at the base ref: a working
  entry is named, a provisional label is replaced by the
  assignment — the rename is the landing's act, never a
  correction of an author's claim (issue #761).
- ``assemble`` — build a release in the tree under the version the
  releaser names (``--version``, required; ``--dry-run`` previews).

The pure functions (entry parsing, version arithmetic, change-set
validation, section rendering) take plain data so they are testable
without git; the thin git/file gathering lives in the handler helpers.
"""
from __future__ import annotations

import re
import subprocess
import tomllib
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from .changelogpool import (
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
    read_epoch,
    read_mode,
    week_number,
    weekly_label,
)
from .found import _gh_json, _git, _root, git_stand_down
from .doclayout import tree_path


# The version-heading shapes derivation recognizes in a CHANGELOG.md:
# the historical ``## 1.2.3`` (with any suffix, e.g. `` — 2026-01-01``),
# the ``v``-prefixed ``## v1.2.3``, and Keep-a-Changelog's bracketed
# ``## [1.2.3]`` / ``## [v1.2.3]`` — the bracketed form is the one the
# assembler emits since issue #850. Recognition is read-only: a foreign
# heading is read as the version it names, never rewritten.
_HEADING_SHAPE_RES = (
    re.compile(r"^## (\d+)\.(\d+)\.(\d+)\b"),
    re.compile(r"^## v(\d+)\.(\d+)\.(\d+)\b"),
    re.compile(r"^## \[v?(\d+)\.(\d+)\.(\d+)\]"),
)
# A heading that *looks* like a version heading — its text starts with
# a digit, ``v`` + digit, or ``[`` + digit / ``[v`` — but matches no
# recognized shape. When a changelog carries such headings and no
# recognized one, derivation refuses (see base_from) rather than
# silently falling back to the git tags.
_VERSION_LIKE_HEADING_RE = re.compile(r"^## (?:\d|v\d|\[\d|\[v)")

CHANGELOG_REL = "CHANGELOG.md"
UNRELEASED_REL = "changelog/unreleased"
PYPROJECT_REL = "pyproject.toml"

_PYPROJECT_VERSION_RE = re.compile(r'(?m)^(version\s*=\s*")(\d+\.\d+\.\d+)(")')
_INIT_VERSION_RE = re.compile(r'(__version__\s*=\s*")(\d+\.\d+\.\d+)(")')
# The root metapackage's exact pins on the toolset distributions
# ("gameright-core==0.1.0"): part of the unified version line, so the
# stamper rewrites them with the release version and the lockstep
# check holds them to it. Matched only in the root pyproject.
_PIN_RE = re.compile(r'("(gameright(?:-[a-z0-9]+)*)==)(\d+\.\d+\.\d+)(")')



def _read_changelog(path: Path) -> str:
    """Read a tree's CHANGELOG.md, refusing plainly when it cannot be
    read. The changelog is hand-edited, so a wrong-encoding or corrupt
    file is a user accident to name, never a traceback."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise EntryError(f"{CHANGELOG_REL} is not readable: {exc}") from None


def _heading_version(line: str) -> Version | None:
    """The version a single line names as a version heading, if it does."""
    for shape in _HEADING_SHAPE_RES:
        match = shape.match(line)
        if match:
            return Version(*(int(part) for part in match.groups()))
    return None


def changelog_versions(text: str) -> list[Version]:
    """Version headings in a CHANGELOG.md, newest first (file order)."""
    versions: list[Version] = []
    for line in text.splitlines():
        version = _heading_version(line)
        if version is not None:
            versions.append(version)
    return versions


def _unparseable_version_headings(text: str) -> list[str]:
    """Headings that look like version headings but parse as none.

    A ``## `` heading whose text starts with a digit, ``v`` + digit,
    or ``[`` + digit / ``[v`` announces a version; when it matches no
    recognized shape the changelog's intent is clear but unreadable,
    which derivation must name rather than step around.
    """
    return [
        line.strip()
        for line in text.splitlines()
        if _VERSION_LIKE_HEADING_RE.match(line) and _heading_version(line) is None
    ]


def _normalize(text: str) -> str:
    return " ".join(text.split())


def unreleased_bullets(text: str) -> list[str]:
    """The pending bullets of a legacy ``## Unreleased`` section.

    Older changelogs kept pending changes as bullets in the changelog
    itself. Those bullets are the records the entry files replace, so
    the change-set check can recognize one moving into an entry file.
    Returns whitespace-normalized bullet texts.
    """
    lines = text.splitlines()
    bullets: list[str] = []
    in_section = False
    current: list[str] | None = None
    for line in lines:
        if line.startswith("## "):
            if in_section:
                break
            in_section = line.strip().lower() == "## unreleased"
            continue
        if not in_section:
            continue
        if line.startswith("- "):
            if current is not None:
                bullets.append(_normalize(" ".join(current)))
            current = [line[2:]]
        elif current is not None and line.strip():
            current.append(line.strip())
        elif current is not None:
            bullets.append(_normalize(" ".join(current)))
            current = None
    if current is not None:
        bullets.append(_normalize(" ".join(current)))
    return [b for b in bullets if b]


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
    mode: pooled is ``next_version``; sequential, labelled and
    weekly are the chain's end — in a labelled pool each entry's
    label is its own landing position, and in a weekly pool its
    landing week and count, so the line the pool stands on ends
    at its highest label, as a sequential chain does. A declared
    reset wins in every mode but weekly, whose scheme carries
    none. The figure is the ``next``
    suggestion and the entry chain's own arithmetic — advice
    beside the name, never the name: a release takes the version
    its releaser states (issue #1192)."""
    if mode == "pooled":
        return next_version(base, entries)
    if mode == "weekly":
        labels = [
            entry.label for entry in entries if entry.label is not None
        ]
        if not labels:
            return None
        return max(labels, key=lambda v: (v.major, v.minor, v.patch))
    return sequential_version(entries)


def chain_head(base: Version, pending: list[Entry]) -> Version:
    """Where a sequential chain stands before a new entry joins:
    the pending pool's own chain end, or the base when nothing
    pends. A pooled pool's labels all name its derived version,
    so the head is that version — the migration starting point."""
    head = sequential_version(pending)
    return head if head is not None else base


def expected_label(
    base: Version,
    pending: list[Entry],
    entry: Entry,
    *,
    mode: str = "sequential",
    epoch: date | None = None,
    today: date | None = None,
) -> Version:
    """The label a new entry must carry: in a sequential changelog,
    the standing chain head raised by the entry's own bump — or
    its declared reset target, which a restart entry names. In a
    weekly changelog (issue #1994) the label reads the calendar
    instead: the landing date's week under the declared epoch,
    and the count one past the week's standing counts, computed
    over ``pending`` — the chain as it stands when the entry
    lands. A weekly derivation without its epoch is a refusal,
    never a default."""
    if mode == "weekly":
        if epoch is None:
            raise EntryError(
                "a weekly derivation needs the repo's declared "
                "epoch (changelog/epoch); there is no default "
                "to derive from"
            )
        return weekly_label(epoch, today or date.today(), pending)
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
    if mode == "weekly":
        consequence = (
            "take counts ahead of it in its landing week — a "
            "weekly label is assigned at landing, from the chain "
            "standing then, so no count derived here can be "
            "claimed"
        )
    else:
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


@dataclass
class ChangeSet:
    """Everything the change-set check needs, gathered by the caller."""

    touched: list[Entry] = field(default_factory=list)  # added/modified entries
    added_names: set[str] = field(default_factory=set)  # filenames new in this change
    migrated: list[Entry] = field(default_factory=list)  # legacy records moved, not new
    removed: list[Entry] = field(default_factory=list)  # entries deleted (release)
    pending: list[Entry] = field(default_factory=list)  # entries in the new tree
    base_entry_names: set[str] = field(default_factory=set)
    changelog_changed: bool = False
    new_versions: list[Version] = field(default_factory=list)
    base_versions: list[Version] = field(default_factory=list)
    base: Version = Version(0, 0, 0)
    version_file: Version | None = None  # root pyproject version in the new tree
    problems: list[str] = field(default_factory=list)  # parse problems, pre-gathered
    derivation: str = "sequential"  # the repo's declared derivation mode
    base_pending: list[Entry] = field(default_factory=list)  # entries pending at the base
    base_ref: str | None = None  # the ref base_pending was read from, if any
    entry_pairs: list[tuple[str, str]] = field(default_factory=list)  # the
    # diff's entry-path (status, path) pairs, renames already split into
    # delete + add — the raw accounting a pure rename change set (a pool
    # assignment) is judged against
    other_paths: list[str] = field(default_factory=list)  # diff paths that
    # are neither entry files nor CHANGELOG.md
    base_entry_texts: dict[str, str] = field(default_factory=dict)  # base
    # entries' raw texts by name, for the deleted entries — a rename's
    # byte-exactness is judged on these, never on the parsed projection
    banned_classes: tuple = ()  # the tree's declared banned classes
    # (design/word-ban.toml: needles, replacements), gathered at the
    # root — the census corrections' carve-out judges against them
    pending_entry_texts: dict[str, str] = field(default_factory=dict)  # the
    # new tree's raw texts by name, for the entry paths the diff adds or
    # modifies — read from the tree whether or not the entry parses
    standing_problems: list[str] = field(default_factory=list)  # the
    # standing pool's parse problems under the standing-record
    # tolerance, gathered with the pool (issue #872): findings about
    # the corpus, which the landed-tree surfaces judge — a change's
    # verdict never inherits them
    entries_required: bool = True  # the tree's recorded choice
    # (changelog/entries, issue #1216): False idles the change
    # check's per-change entry requirement — entry mode raises none
    # of its own problems — while deliberate changelog acts (a
    # release, a pool assignment) judge as themselves either way
    epoch: date | None = None  # the weekly scheme's declared epoch
    # (changelog/epoch, issue #1994), read from the new tree under
    # the weekly mode; None in every other mode
    today: date | None = None  # the date a derivation is computed
    # at, gathered with the change set: a weekly position-to-be is
    # the label the landing step would assign on this date
    base_derived: dict[str, str] = field(default_factory=dict)  # under
    # the weekly mode, each base entry's derived weekly name,
    # computed at gather from the base ref's own history (see
    # _weekly_derived_names): the re-form judge's recomputation,
    # standing beside the base pool it derives over


@dataclass
class Verdict:
    ok: bool
    mode: str  # "entry" | "release" | "assignment" | "invalid"
    problems: list[str]
    version: Version | None = None
    ships: bool | None = None
    migrated: int = 0
    tolerated: int = 0  # release leftovers labelled for a later version (#152)
    positions: dict[str, Version] = field(default_factory=dict)  # working
    # entries' positions-to-be: entry name -> the label the landing step
    # assigns if the chain stands as read (#655); a labelled repo's new
    # entries ride the same field, whatever name they carry (#761)
    assigned: int = 0  # standing entries a pool assignment numbered
    # (#857); standing Verdict constructions are positional through
    # positions, so the fields below declare after it
    held: int = 0  # ship: no entries a named release left standing
    # held (issue #1212)
    held_names: list[str] = field(default_factory=list)  # the held
    # entries' names, for the handler to name them as held


def _is_entry_path(path: str) -> bool:
    return path.startswith(UNRELEASED_REL + "/") and path.endswith(".md")


def _release_pending_scope(
    cs: ChangeSet, expected: Version | None, restart: Version | None,
    problems: list[str],
) -> tuple[int, list[str]]:
    """Judge a release's leftover entries against its version (#152).

    Vira's ruling (2026-12-13): a release requires only its own
    version's entries be clear — entries labelled for a later version
    are the labelled next pool and may sit in the pool during the
    release. A leftover entry's version is the one it declares for
    itself (``declared_version``: its reset target, else its label).
    An entry declaring the release's version or an earlier one blocks:
    it belongs to this release or to a pool already gone — in a
    sequential repo an earlier label is a step on the chain this
    release takes, in a pooled repo a stale label from an earlier
    pool — and either way it is named, never silently tolerated. Two
    exceptions keep the whole-pool rule: a restart, which redraws the
    version line so no label reads as "later" across it, and a
    release that names no version, where there is nothing to scope
    against. Leftover entries whose reset declarations conflict
    declare no single version at all; that fails plainly rather than
    passing as a next pool.

    A reset at or above the base is neither exception: it is a
    **named release** — the declaration by which a releaser-named
    version (issue #1192) reaches this check — and it steps the
    standing line forward without redrawing it, so the whole-pool
    rule's rationale does not reach it. There the pending entries
    partition by their ``ship`` flag (issue #1212): an entry
    carrying ``ship: no`` is **held** — it ships nothing to the
    tools' consumers, so a release is not obliged to take it; it
    stands in the pool under its flag until the release it belongs
    to takes it, and this judge returns its name as held rather
    than naming it pending. An unshipped ``ship: yes`` leftover
    still blocks, whole-pool: the release's substance may not be
    left behind. The scoping holds only in this branch — a release
    that names no version judges ``ship: no`` leftovers like any
    other, under the whole-pool rule above, and across a line
    restart the whole-pool rule stands for every leftover.

    Returns (tolerated, held_names): the count of tolerated
    (later-version) entries, and the names of the held ones.
    """
    if not cs.pending:
        return 0, []
    try:
        declared_reset(cs.pending)
    except EntryError as exc:
        problems.append(f"the pending entries' restart declarations conflict: {exc}")
        return 0, []
    if restart is not None and (
        (restart.major, restart.minor, restart.patch)
        >= (cs.base.major, cs.base.minor, cs.base.patch)
    ):
        held = [entry for entry in cs.pending if not entry.ship]
        rest = [entry for entry in cs.pending if entry.ship]
        if rest:
            names = ", ".join(entry.name for entry in rest)
            problems.append(
                f"a release leaves no entries pending, but found: {names}"
            )
        return 0, [entry.name for entry in held]
    if restart is not None or expected is None:
        names = ", ".join(entry.name for entry in cs.pending)
        problems.append(f"a release leaves no entries pending, but found: {names}")
        return 0, []

    unlabelled = [entry for entry in cs.pending if entry.unlabelled]
    if unlabelled:
        names = ", ".join(entry.name for entry in unlabelled)
        problems.append(
            f"a release assembles numbered entries, but found "
            f"versionless working entries pending: {names} — a "
            "working entry's number is assigned by its landing step "
            "(doc changelog land) before it merges; one standing in "
            "the pool was merged without it"
        )

    def at_or_before(entry: Entry) -> bool:
        declared = declared_version(entry)
        if declared is None:
            return False  # already named above; it scopes as no version
        return (declared.major, declared.minor, declared.patch) <= (
            expected.major, expected.minor, expected.patch,
        )

    blocking = [entry for entry in cs.pending if at_or_before(entry)]
    if blocking:
        names = ", ".join(entry.name for entry in blocking)
        problems.append(
            f"a release leaves no entries pending that declare {expected} "
            f"or an earlier version, but found: {names}"
        )
    return len(cs.pending) - len(blocking) - len(unlabelled), []


def _format_only_correction(base_entry: Entry, entry: Entry) -> bool:
    """True when a corrected entry differs from its base read only
    in header completeness: every declaration the base entry made
    — bump, ship, reset, label, summary — stands identical, and
    the category is either unchanged or newly declared against a
    base that carried none. A correction that re-declares the
    category, or moves any declaration or the summary, is a
    content change and counts as the change's own entry."""
    return (
        entry.bump == base_entry.bump
        and entry.ship == base_entry.ship
        and entry.reset == base_entry.reset
        and entry.label == base_entry.label
        and entry.summary == base_entry.summary
        and (base_entry.kind is None or entry.kind == base_entry.kind)
    )


#: One declared banned class, as the correction judgment
#: reads it: the class's needles (the banned family's
#: fragments, joined and lowered, as the census's own
#: loader assembles them) and its declared replacements
#: — the plain forms a census correction puts in a
#: banned word's place.
BannedClass = tuple[tuple[str, ...], tuple[str, ...]]


def _load_banned_classes(root: Path) -> tuple[BannedClass, ...]:
    """The tree's declared banned classes, read from
    ``design/word-ban.toml`` — the census's own
    declaration (issue #1900), read here for the one
    judgment this check borrows from it: whether a
    standing entry's correction is a census correction.
    A tree with no declaration, or one this read cannot
    parse, declares no classes and the judgment never
    applies: the census's own check owns the
    declaration's validity, and this read never refuses
    over it."""
    path = tree_path(root, 'design') / "word-ban.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return ()
    classes: list[BannedClass] = []
    for raw in data.get("class", []):
        if not isinstance(raw, dict):
            continue
        needles: list[str] = []
        for needle in raw.get("needles", []):
            if isinstance(needle, str):
                needles.append(needle.lower())
            elif isinstance(needle, list):
                needles.append(
                    "".join(str(part) for part in needle).lower())
        replacements = tuple(
            str(word).lower() for word in raw.get("replacements", []))
        if needles:
            classes.append((tuple(needles), replacements))
    return tuple(classes)


def _census_tokens(summary: str, classes: tuple[BannedClass, ...]) -> list[str]:
    """A summary's tokens under the census judgment:
    word tokens lowered, minus every token carrying a
    declared needle and every declared replacement —
    the vocabulary a census correction is allowed to
    move. What remains must stand identical between a
    base entry and its correction, token for token, or
    the correction moved more than the banned words."""
    needles = [n for needles_, _ in classes for n in needles_]
    replacements = {w for _, words in classes for w in words}
    tokens: list[str] = []
    for token in re.findall(r"[a-z0-9]+", summary.lower()):
        if any(needle in token for needle in needles):
            continue
        if token in replacements:
            continue
        tokens.append(token)
    return tokens


def _census_only_correction(
    base_entry: Entry, entry: Entry, classes: tuple[BannedClass, ...]
) -> bool:
    """True when a corrected entry differs from its base
    read only by a declared banned class's census: every
    declaration stands identical (the format-only test's
    field discipline, the summary apart), the corrected
    summary carries no needle, and the two summaries'
    remaining tokens stand identical — the correction
    replaced the banned words with the class's declared
    plain forms and moved nothing else. Verified against
    the base side's own parse and the tree's own
    declaration, never claimed — the same discipline as
    the format-only carve-out it stands beside (a
    tree-wide census, issue #1900, is the same species
    as the kind: classification's tree-wide migration:
    the record being brought under a standing ruling,
    not the change's own entry)."""
    if not classes:
        return False
    if not (
        entry.bump == base_entry.bump
        and entry.ship == base_entry.ship
        and entry.reset == base_entry.reset
        and entry.label == base_entry.label
        and (base_entry.kind is None or entry.kind == base_entry.kind)
    ):
        return False
    needles = [n for needles_, _ in classes for n in needles_]
    if any(needle in entry.summary.lower() for needle in needles):
        return False
    return _census_tokens(base_entry.summary, classes) == _census_tokens(
        entry.summary, classes
    )


def _pool_assignment_verdict(cs: ChangeSet) -> Verdict | None:
    """Judge a pure pool-assignment change set (issue #857).

    The third change-set shape, beside a change and a release: a repo
    whose entries merged under their versionless working names —
    their landing steps skipped — has no route to number the standing
    pool afterwards. The landing step plans only a branch's own added
    entries, and a rename of the standing pool reads to this check as
    deletions, refused before any name is judged. The assignment is
    therefore its own change set, confined to an assignment-only PR:
    every change a rename of a standing working entry to the numbered
    name the machinery's own planner computes over the merge-base's
    standing chain, contents byte-exact, no other file touched,
    CHANGELOG.md unchanged.

    The verdict is a recomputation, never a reading of the diff's own
    claims: the planner (``plan_landing``, the landing step's own
    derivation) runs over the base chain as gathered, and the diff
    must be that assignment whole — the same renames, each carrying
    its entry's bytes unchanged. A wrong number, an altered byte, a
    missing or extra rename is named against the recomputation. A
    change set outside the shape's outline at all — a labelled entry
    among the deleted, a modification among the entry pairs, any path
    outside the entry files, no base ref to recompute against —
    returns None, and the standing refusals speak for it: the learned
    shape certifies one exact diff, and everything else is judged as
    it always was. A stale-base assignment fails the same comparison
    (its numbers are no longer the planner's over the moved base) and
    is cured by re-running the planner on the moved base, inside an
    assignment-only PR.
    """
    if cs.base_ref is None or cs.derivation == "pooled" or cs.migrated:
        return None
    if cs.other_paths or not cs.removed:
        return None
    if any(not entry.unlabelled for entry in cs.removed):
        return None
    if any(status not in ("D", "A") for status, _path in cs.entry_pairs):
        return None
    deleted_names = {
        path.rsplit("/", 1)[-1]
        for status, path in cs.entry_pairs
        if status == "D"
    }
    added_names = {
        path.rsplit("/", 1)[-1]
        for status, path in cs.entry_pairs
        if status == "A"
    }
    if deleted_names != {entry.name for entry in cs.removed}:
        return None
    # The shape is judged on the diff's raw entry pairs alone, never on
    # the parsed pool's accounting (cs.added_names / cs.touched): a
    # standing entry written before a header existed drops out of the
    # parsed pool under the header rules of the day (issue #861), and
    # the assignment route exists exactly for pools that predate the
    # current rules. The pair set, the recomputation, and the raw
    # texts are the whole evidence.
    if len(cs.entry_pairs) != len(deleted_names) + len(added_names):
        return None

    from .changelogland import plan_landing

    # The verdict's problems are its own — the recomputation's, the
    # comparison's, the byte check's. The gather's parse problems are
    # NOT inherited: they judge the standing pool's health under the
    # header rules of the day (a pool written before the kind: header
    # carries one per entry, issue #861), which is the landed-tree
    # check's verdict to give, not a reason to refuse the assignment
    # that numbers the pool.
    problems: list[str] = []
    pool = sorted(
        (entry for entry in cs.base_pending if entry.unlabelled),
        key=lambda entry: entry.name,
    )
    plan = plan_landing(cs.base, cs.base_pending, pool, mode=cs.derivation)
    problems.extend(plan.problems)
    expected: set[tuple[str, str]] = set()
    for step in plan.steps:
        expected.add(("D", f"{UNRELEASED_REL}/{step.old_name}"))
        expected.add(("A", f"{UNRELEASED_REL}/{step.new_name}"))
    actual = set(cs.entry_pairs)
    for status, path in sorted(expected - actual):
        name = path.rsplit("/", 1)[-1]
        if status == "D":
            problems.append(
                f"{name}: the pool assignment the planner computes over "
                f"the base chain renames this standing entry, but this "
                "change does not carry the rename — a pool assignment "
                "numbers the whole standing pool or none of it"
            )
        else:
            step = next(s for s in plan.steps if s.new_name == name)
            problems.append(
                f"{step.old_name}: the pool assignment names it "
                f"{step.new_name}, but this change does not carry the "
                "rename under that name — a pool assignment numbers "
                "the whole standing pool or none of it"
            )
    for status, path in sorted(actual - expected):
        name = path.rsplit("/", 1)[-1]
        if status == "A":
            problems.append(
                f"{name}: this change renames an entry to a name the "
                "planner's assignment over the base chain does not "
                "compute — the assignment is the recomputation over "
                f"{cs.base_ref}, never the diff's own claim; re-run "
                "the planner on the moved base if the base has moved"
            )
        else:
            problems.append(
                f"{name}: this change deletes a standing entry the "
                "pool assignment does not rename — a pool assignment "
                "renames the standing pool, it deletes nothing else"
            )
    if not problems:
        for step in plan.steps:
            before = cs.base_entry_texts.get(step.old_name)
            after = cs.pending_entry_texts.get(step.new_name)
            if before is None or after is None:
                problems.append(
                    f"{step.old_name}: the rename to {step.new_name} "
                    "cannot be certified byte-exact — one side's text "
                    "could not be read; an assignment is certified on "
                    "the entries' bytes, never on their names alone"
                )
            elif before != after:
                problems.append(
                    f"{step.old_name}: its contents changed under the "
                    f"rename to {step.new_name} — an assignment "
                    "renames an entry, it never edits one; the prose "
                    "and bump stand byte-identical"
                )
    version = derive_version(cs.base, cs.pending, cs.derivation)
    ships = any(entry.ship for entry in cs.pending) if cs.pending else None
    return Verdict(
        ok=not problems,
        mode="assignment",
        problems=problems,
        version=version,
        ships=ships,
        assigned=len(plan.steps) if not problems else 0,
    )


# The declaration acts a weekly re-form carries beside its renames:
# the mode it leaves standing, the epoch it declares, and the
# scheme's statement in the changelog's own summary. Any other
# path outside the entry files takes the change out of the
# re-form's shape, and the standing refusals speak for it.
_WEEKLY_REFORM_PATHS = {
    "changelog/mode",
    "changelog/epoch",
    "changelog/README.md",
}


def _weekly_reform_verdict(cs: ChangeSet) -> Verdict | None:
    """Judge a weekly re-form: a standing pool renamed whole to
    the names the weekly derivation computes (issue #1994).

    A repo adopting the weekly mode renames its standing pool to
    the scheme in one act — each entry to the name its own
    landing record derives (see ``_weekly_derived_names``,
    gathered into ``cs.base_derived`` over the base ref). That
    act is neither an ordinary change (it deletes entries) nor
    a release (CHANGELOG.md stands unchanged), so it is judged
    as its own shape, in the pool assignment's form (issue
    #857): the verdict is a recomputation, never a reading of
    the diff's own claims — the diff must be that derivation
    whole, every standing entry whose derived name differs
    renamed to it, contents byte-exact, slugs unchanged, the
    whole pool or none of it, beside only the declaration acts
    (``_WEEKLY_REFORM_PATHS``). An entry the history cannot date
    derives its standing name, so no rename of it is required
    and none is certified. A change set outside the shape's
    outline at all — a modification among the entries, a path
    outside the entry files and the declarations, no base ref
    or no epoch to recompute against — returns None, and the
    standing refusals speak for it. A stale-base re-form fails
    the same comparison (its names are no longer the
    derivation's over the moved base) and is cured by
    re-deriving on the moved base, inside the re-form's own PR.
    """
    if cs.derivation != "weekly" or cs.base_ref is None:
        return None
    if cs.epoch is None or not cs.base_derived:
        return None
    if cs.changelog_changed or not cs.removed:
        return None
    if any(status not in ("D", "A") for status, _p in cs.entry_pairs):
        return None
    if any(path not in _WEEKLY_REFORM_PATHS for path in cs.other_paths):
        return None
    deleted_names = {
        path.rsplit("/", 1)[-1]
        for status, path in cs.entry_pairs
        if status == "D"
    }
    added_names = {
        path.rsplit("/", 1)[-1]
        for status, path in cs.entry_pairs
        if status == "A"
    }
    if deleted_names != {entry.name for entry in cs.removed}:
        return None
    if len(cs.entry_pairs) != len(deleted_names) + len(added_names):
        return None
    problems: list[str] = []
    expected = {
        old: new
        for old, new in cs.base_derived.items()
        if new != old
    }
    for old, new in sorted(expected.items()):
        if old not in deleted_names:
            problems.append(
                f"{old}: the weekly re-form the derivation computes "
                f"over the base ref renames this standing entry to "
                f"{new}, but this change does not carry the rename "
                "— a re-form renames the whole standing pool or "
                "none of it"
            )
        elif new not in added_names:
            problems.append(
                f"{old}: the re-form names it {new}, but this "
                "change does not carry the rename under that name "
                "— the re-form is the recomputation over "
                f"{cs.base_ref}, never the diff's own claim; "
                "re-derive on the moved base if the base has moved"
            )
    for name in sorted(deleted_names - set(expected)):
        problems.append(
            f"{name}: this change deletes a standing entry the "
            "weekly derivation does not rename — a re-form "
            "renames the standing pool, it deletes nothing else"
        )
    for name in sorted(added_names - set(expected.values())):
        problems.append(
            f"{name}: this change renames an entry to a name the "
            "weekly derivation over the base chain does not "
            "compute — the re-form is the recomputation over "
            f"{cs.base_ref}, never the diff's own claim"
        )
    if not problems:
        for old, new in sorted(expected.items()):
            before = cs.base_entry_texts.get(old)
            after = cs.pending_entry_texts.get(new)
            if before is None or after is None:
                problems.append(
                    f"{old}: the rename to {new} cannot be "
                    "certified byte-exact — one side's text could "
                    "not be read; a re-form is certified on the "
                    "entries' bytes, never on their names alone"
                )
            elif before != after:
                problems.append(
                    f"{old}: its contents changed under the rename "
                    f"to {new} — a re-form renames an entry, it "
                    "never edits one; the prose and bump stand "
                    "byte-identical"
                )
    version = derive_version(cs.base, cs.pending, cs.derivation)
    ships = any(entry.ship for entry in cs.pending) if cs.pending else None
    return Verdict(
        ok=not problems,
        mode="assignment",
        problems=problems,
        version=version,
        ships=ships,
        assigned=len(expected) if not problems else 0,
    )


def check_changeset(cs: ChangeSet) -> Verdict:
    """Validate one change set against the scheme's rules.

    A normal change set carries exactly one new (or corrected) entry and
    deletes none. Corrections that change nothing a standing entry
    declares or says — a format migration's classification pass —
    are not the change's entry and ride beside it (see the count
    in the body). A pool assignment deletes standing working entries
    and adds their numbered names — renames only, judged against the
    landing planner's recomputation over the base chain (see
    ``_pool_assignment_verdict``). A weekly re-form renames a
    standing pool whole to the names its landing history derives
    under the weekly scheme — renames only, judged against the
    derivation recomputed over the base ref's own history (see
    ``_weekly_reform_verdict``). A release change set deletes pending entries and
    changes CHANGELOG.md; it may leave pending only entries labelled
    for a later version — the labelled next pool (issue #152; a
    restart, which redraws the version line, still consumes the whole
    pool, and a reset naming the release's version on the standing
    line — a named release — leaves ``ship: no`` entries standing
    held (issue #1212) — see ``_release_pending_scope``). Its new top
    version is the version the releaser names — the heading the
    change set's CHANGELOG carries — and the package version file
    must match it; a ``reset:`` declaration among the consumed
    entries is the pool-carried form of the same name and must agree
    with it. The pool's derivation is never consulted for a release:
    it stands as the ``next`` suggestion, advice beside the name
    (issue #1192). A sequential entry carries the next-step
    label; a labelled entry is judged by its position-to-be,
    and standing labels are judged on landed trees.
    """
    problems = list(cs.problems)
    if cs.removed and cs.changelog_changed:
        mode = "release"
        if cs.touched:
            problems.append("a release adds no new entry, but this change adds one")
        for entry in cs.removed:
            if entry.unlabelled:
                problems.append(
                    f"{entry.name}: a release consumes numbered entries — "
                    "a versionless working entry has no number to release "
                    "as; its landing step (doc changelog land) assigns "
                    "one before it merges"
                )
        # The release's version is the name its releaser stated —
        # the newest heading the change set's CHANGELOG carries
        # (the Author's ruling, 2026-12-18 — issue #1192). The
        # pool's derivation is never consulted here: it stands as
        # the `next` suggestion, advice beside the name. The check
        # judges the name's internal consistency — the heading and
        # the package stamp agree, the name is new to the record,
        # and a restart declaration among the consumed entries,
        # the pool-carried form of the same name, agrees with it.
        named = cs.new_versions[0] if cs.new_versions else None
        declared = declared_reset(cs.removed)
        restart: Version | None = None
        if declared is not None:
            restart = declared
            if named is not None and declared != named:
                problems.append(
                    f"a consumed entry declares a restart to {declared}, "
                    f"but the release is named {named} — the release's "
                    "name is stated once: name the declared target, or "
                    "remove the declaration"
                )
        if (
            restart is None
            and named is not None
            and (named.major, named.minor, named.patch)
            < (cs.base.major, cs.base.minor, cs.base.patch)
        ):
            # A new top version below the base cannot come from any
            # bump, so the release is a version-line restart whose
            # declaring entry was created and consumed by this same
            # change — invisible among the consumed entries, which are
            # read from the base. The check validates the restart's
            # internal consistency instead (top heading against the
            # version file below; the whole pool consumed, in
            # _release_pending_scope).
            restart = named
        expected = named
        tolerated, held_names = _release_pending_scope(
            cs, expected, restart, problems
        )
        if expected is None:
            problems.append(
                "the release names no version: CHANGELOG.md gains no "
                "new version heading — a release is assembled under "
                "the version its releaser names (doc changelog "
                "assemble --version)"
            )
        else:
            # A restart restarts the version line, so its target may
            # already head a section of the superseded lineage's record
            # below the new one; any other name must be new.
            if restart is None and expected in cs.base_versions:
                problems.append(f"version {expected} is already in CHANGELOG.md")
            if cs.version_file is not None and cs.version_file != expected:
                problems.append(
                    f"package version is {cs.version_file}; the release is named {expected}"
                )
        ships = any(entry.ship for entry in cs.removed)
        return Verdict(
            not problems, mode, problems, expected, ships,
            len(cs.migrated), tolerated,
            held=len(held_names), held_names=held_names,
        )
    renames: dict[str, Entry] = {}
    if cs.removed:
        if cs.derivation == "weekly":
            reform = _weekly_reform_verdict(cs)
            if reform is not None:
                return reform
        assignment = _pool_assignment_verdict(cs)
        if assignment is not None:
            return assignment
        from .changelogland import labelled_slug_renames

        added = [e for e in cs.touched if e.name in cs.added_names]
        found = labelled_slug_renames(cs.removed, added)
        if found is None:
            problems.append(
                "entries were deleted but CHANGELOG.md did not change — "
                "that is neither a change nor a release"
            )
            return Verdict(False, "invalid", problems)
        renames = found
    mode = "entry"
    positions: dict[str, Version] = {}
    if cs.entries_required:
        # The tree's recorded choice stands on (changelog/entries,
        # issue #1216): entry mode judges the change's entry — its
        # presence, its count, its label. A tree standing off
        # skips this whole block: the verdict's problems are the
        # gather's alone.
        if len(cs.touched) == 0:
            problems.append("no changelog entry: every change adds exactly one "
                            f"entry file in {UNRELEASED_REL}/")
        else:
            # The one-entry rule counts the change's own entries: the
            # files it adds, and corrections that change what a standing
            # entry declares or says. A correction that changes neither
            # — a format migration's, whose only delta against the base
            # read is a header the entry lacked (the kind: category's
            # classification, issue #850) — is not the change's entry;
            # it is the record being brought to the current format, and
            # it rides beside the change's own entry however many
            # standing entries the migration touches. The comparison
            # runs against the base side's own parse, so the carve-out
            # is verified, never claimed. A census correction stands
            # in the same form (issue #1900): a correction whose whole
            # summary delta is a declared banned class's words replaced
            # by the class's declared plain forms, verified token for
            # token against the base read and the tree's declaration
            # in design/word-ban.toml, rides beside the change's own
            # entry the same way — the record brought under a standing
            # ruling, not the change's own entry.
            base_by_name = {entry.name: entry for entry in cs.base_pending}
            counted: list[Entry] = []
            for entry in cs.touched:
                if entry.name in cs.added_names:
                    counted.append(entry)
                    continue
                base_entry = base_by_name.get(entry.name)
                if base_entry is None or not (
                    _format_only_correction(base_entry, entry)
                    or _census_only_correction(
                        base_entry, entry, cs.banned_classes)
                ):
                    counted.append(entry)
            if len(counted) > 1:
                names = ", ".join(entry.name for entry in counted)
                problems.append(
                    f"more than one changelog entry in one change: {names}"
                )
        for entry in cs.touched:
            if entry.name in cs.added_names and entry.name in cs.base_entry_names:
                problems.append(
                    f"{entry.name}: filename collides with an entry already pending"
                )
        if cs.derivation == "sequential":
            for entry in cs.touched:
                if entry.name not in cs.added_names or entry.name in renames:
                    continue  # a correction keeps its standing chain step
                expected = expected_label(cs.base, cs.base_pending, entry)
                if entry.unlabelled:
                    # A versionless working entry claims no number, so
                    # there is nothing to refuse: the check judges it by
                    # its position-to-be — the step the landing step
                    # will assign from the live chain when it lands
                    # (#655) — and records that position on the verdict
                    # for the handler to print. A chain that moves
                    # before landing moves the position; the assignment
                    # is computed at landing, from the chain standing
                    # then, so no rename cycle can arise from it.
                    positions[entry.name] = expected
                    continue
                if entry.label != expected:
                    # The refusal names the pool the chain was read from
                    # (#564): a chain read from this tree cannot see
                    # entries on other branches, and one read from a ref
                    # cannot see entries on other unmerged branches —
                    # either way the reader learns the derivation's
                    # scope from the refusal itself, not per PR.
                    if cs.base_ref:
                        scope = (
                            f" The chain was read from {cs.base_ref}, the "
                            "base this change is measured against; entries "
                            "on other unmerged branches are not in it and "
                            "renumber the chain when they land."
                        )
                    else:
                        scope = (
                            " The chain was read from this tree's pool; "
                            "entries on other branches are not visible to "
                            "it — run the check with --base-ref <ref> to "
                            "judge against that ref's pool instead."
                        )
                    problems.append(
                        f"{entry.name}: this changelog derives sequentially — "
                        f"each entry names the chain's next step. The pending "
                        f"chain stands at {chain_head(cs.base, cs.base_pending)}; "
                        f"this entry's {entry.bump} bump makes {expected}, so "
                        f"the entry must be named {expected}-{entry.slug}.md."
                        + scope
                    )
        if cs.derivation == "labelled":
            for entry in cs.touched:
                if entry.name not in cs.added_names or entry.name in renames:
                    continue  # a standing entry keeps its landed label
                # A labelled repo's new entry claims no number, whatever
                # name it carries — the versionless working name or a
                # label the authoring hand set down provisionally — so
                # there is nothing to refuse: the check judges it by its
                # position-to-be, the label the landing step assigns
                # from the standing chain when it lands (issue #761),
                # and records that position on the verdict for the
                # handler to print. A chain that moves before landing
                # moves the position; the assignment is computed at
                # landing, from the chain standing then, so no rename
                # cycle can arise from it — the cycle was the tax this
                # mode exists to end.
                positions[entry.name] = expected_label(
                    cs.base, cs.base_pending, entry
                )
        if cs.derivation == "weekly":
            for entry in cs.touched:
                if entry.name not in cs.added_names or entry.name in renames:
                    continue  # a standing entry keeps its landed label
                # A weekly repo's new entry claims no number, as a
                # labelled repo's does: the check judges it by its
                # position-to-be — the label the landing step would
                # assign today against the standing chain — and
                # records that position on the verdict. The count
                # is computed at landing, from the chain standing
                # then, so a landing ahead of this one in the same
                # week moves the position and no rename cycle can
                # arise from it (issue #1994).
                if entry.reset is not None:
                    problems.append(
                        f"{entry.name}: the weekly scheme carries "
                        "no reset declarations — a version line "
                        "under it restarts by a new epoch declared "
                        "in changelog/epoch, never by an entry"
                    )
                    continue
                if cs.epoch is not None:
                    positions[entry.name] = expected_label(
                        cs.base, cs.base_pending, entry,
                        mode="weekly", epoch=cs.epoch, today=cs.today,
                    )
    version = derive_version(cs.base, cs.pending, cs.derivation)
    ships = any(entry.ship for entry in cs.pending) if cs.pending else None
    return Verdict(
        not problems, mode, problems, version, ships, len(cs.migrated),
        0, positions,
    )


def standing_label_problems(entries: list[Entry]) -> list[str]:
    """Judge a labelled pool's standing labels on a landed tree.

    The local check's half of the labelled mode (issue #761): in
    flight no label is judged, so the standing record is judged
    here, where it stands. The walk reads the labelled entries
    in label order and holds each distinct label against the
    chain the entries standing before it form: a label is lawful
    when some entry carrying it takes the step into it — its own
    bump raising the head the earlier entries stand at, or its
    declared ``reset:`` target, which a restart entry's label
    must equal. The pool's first standing label stands free: its
    provenance is the repo's own history (entries consumed
    before this scheme read them, a pool re-based), which no
    landed tree can re-derive. A label repeated at the head is
    the standing record of two landings authored against one
    head — history, judged as history; the machinery's own
    assignments never repeat one. A label no step reaches is a
    hand-carried number standing where an assignment belongs,
    and is named with the step the chain makes it. A versionless
    working entry standing in the pool was merged without its
    landing step, and is named the same way the release scope
    names one. An entry standing without a ``kind:`` header —
    written before the category existed — is named here too,
    with its migration path (classification), since this judge
    is where standing records are held to the current format.
    Pure: entries in, problem strings out.
    """
    problems: list[str] = []
    for entry in entries:
        if entry.unlabelled:
            problems.append(
                f"{entry.name}: a versionless working entry standing "
                "in the pool — its number is assigned by its landing "
                "step (doc changelog land) before it merges; one "
                "standing in the pool was merged without it"
            )
        if entry.kind is None:
            problems.append(
                f"{entry.name}: a standing entry without a 'kind:' "
                "header — written before the Keep-a-Changelog "
                "category existed. Classify it: read its summary, "
                "name the kind of change it records (added, changed, "
                "deprecated, removed, fixed, security), and add the "
                "line to its header; an unclassified entry cannot "
                "be assembled"
            )
    ordered = sorted(
        (entry for entry in entries if not entry.unlabelled),
        key=lambda e: (e.label.major, e.label.minor, e.label.patch, e.name),
    )
    # The head standing before each distinct label, and whether
    # the step into that label is one the machinery assigns.
    head_before: dict[Version, Version | None] = {}
    lawful: dict[Version, bool] = {}
    head: Version | None = None
    index = 0
    while index < len(ordered):
        label = ordered[index].label
        group: list[Entry] = []
        while index < len(ordered) and ordered[index].label == label:
            group.append(ordered[index])
            index += 1
        head_before[label] = head
        if head is None:
            lawful[label] = True
            head = label
            continue
        lawful[label] = any(
            entry.reset == label
            or (entry.reset is None and apply_bump(head, entry.bump) == label)
            for entry in group
        )
        if lawful[label]:
            head = label
    for entry in ordered:
        label = entry.label
        if entry.reset is not None and entry.reset != label:
            problems.append(
                f"{entry.name}: the entry declares reset: {entry.reset} "
                f"but is named for {label} — a restart entry's label "
                "is its declared target, the one label the machinery "
                "never assigns over"
            )
        elif not lawful[label]:
            before = head_before[label]
            expected = apply_bump(before, entry.bump)
            problems.append(
                f"{entry.name}: a landed entry's label is the landing "
                f"step's assignment, not a hand-carried number — the "
                f"standing chain before this entry stands at {before}, "
                f"and this entry's {entry.bump} bump makes {expected} "
                f"the step it takes, so the entry is named "
                f"{expected}-{entry.slug}.md. Rename it to its step: "
                "the rename is the correction's whole content, its "
                "prose and bump byte-identical"
            )
    return problems


def standing_weekly_problems(entries: list[Entry]) -> list[str]:
    """Judge a weekly pool's standing labels on a landed tree.

    The local check's half of the weekly mode (issue #1994): in
    flight no label is judged, so the standing record is judged
    here, where it stands. The scheme the labels are held against
    is the calendar's own arithmetic, readable from the pool
    alone: every label stands on the scheme's line (``0.<week>.
    <count>``, week from 1), and within each week the counts
    stand contiguous from 1 — no gap, no duplicate — because the
    landing step assigns each count exactly once, from the live
    chain. A label outside the scheme, a count taken twice, and
    a count no entry stands under are each a hand-carried number
    standing where an assignment belongs, and are named. A
    versionless working entry standing in the pool was merged
    without its landing step, and is named the same way the
    release scope names one; an entry carrying a ``reset:``
    declaration stands outside the scheme, which restarts its
    line by a new epoch, never by an entry; an entry standing
    without a ``kind:`` header is named here too, as the
    labelled judge names it. Pure: entries in, problem strings
    out.
    """
    problems: list[str] = []
    for entry in entries:
        if entry.unlabelled:
            problems.append(
                f"{entry.name}: a versionless working entry standing "
                "in the pool — its number is assigned by its landing "
                "step (doc changelog land) before it merges; one "
                "standing in the pool was merged without it"
            )
        if entry.kind is None:
            problems.append(
                f"{entry.name}: a standing entry without a 'kind:' "
                "header — written before the Keep-a-Changelog "
                "category existed. Classify it: read its summary, "
                "name the kind of change it records (added, changed, "
                "deprecated, removed, fixed, security), and add the "
                "line to its header; an unclassified entry cannot "
                "be assembled"
            )
        if entry.reset is not None:
            problems.append(
                f"{entry.name}: the entry declares reset: "
                f"{entry.reset} — the weekly scheme carries no "
                "reset declarations; its line restarts by a new "
                "epoch declared in changelog/epoch, never by an "
                "entry"
            )
    labelled = [entry for entry in entries if not entry.unlabelled]
    for entry in labelled:
        label = entry.label
        if label.major != 0 or label.minor < 1:
            problems.append(
                f"{entry.name}: the label {label} stands outside "
                "the weekly scheme — a weekly label reads "
                "0.<week>.<count>, its week from 1, assigned by "
                "the landing step from the entry's landing date; "
                "a number outside the scheme is a hand-carried "
                "number standing where an assignment belongs"
            )
    weeks: dict[int, list[Entry]] = {}
    for entry in labelled:
        if entry.label.major == 0 and entry.label.minor >= 1:
            weeks.setdefault(entry.label.minor, []).append(entry)
    for week, group in sorted(weeks.items()):
        ordered = sorted(
            group, key=lambda e: (e.label.patch, e.name)
        )
        expected = 1
        seen: set[int] = set()
        for entry in ordered:
            count = entry.label.patch
            if count in seen:
                problems.append(
                    f"{entry.name}: the count 0.{week}.{count} "
                    "stands taken by another entry in week "
                    f"{week} — the landing step assigns each "
                    "count in a week exactly once, from the live "
                    "chain; two entries under one count are a "
                    "collision no landing step computed"
                )
                continue
            seen.add(count)
            if count > expected:
                missing = ", ".join(
                    f"0.{week}.{c}" for c in range(expected, count)
                )
                problems.append(
                    f"{entry.name}: week {week}'s counts jump "
                    f"from 0.{week}.{expected - 1} to "
                    f"0.{week}.{count} — {missing} stand(s) "
                    "unassigned in the record; a weekly pool's "
                    "counts stand contiguous from 1, each the "
                    "landing step's assignment at its landing"
                )
            expected = max(expected, count + 1)
    return problems


UNRELEASED_HEADING = "## [Unreleased]"

# The link definitions a rendered changelog carries at its foot:
# one compare link per version heading (Keep-a-Changelog's form),
# plus the Unreleased link while the section stands. A definition
# line is `[<label>]: <url>`; the converter and the assembler
# keep the block current, in version order, Unreleased first.
_LINK_DEF_RE = re.compile(r"^\[([^\]]+)\]:\s*(\S+)\s*$")


def _repo_slug(root: Path) -> str | None:
    """The ``OWNER/REPO`` slug of the tree's origin remote, or None.

    Compare links are written against the tree's own remote: the
    URL is read from git's configuration of origin (an https or
    ssh github.com remote), never assumed. A tree whose remote
    cannot be read in that shape gets headings without links —
    the bracketed form stands either way.
    """
    url = _git_text(root, "remote", "get-url", "origin")
    if not url:
        return None
    match = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$", url.strip())
    if not match:
        return None
    return f"{match.group(1)}/{match.group(2)}"


def _compare_url(slug: str, base: Version | None, version: Version) -> str:
    """The compare link for one version heading: against the
    previous release's tag, or — for the line's first recorded
    release — against the tag itself (GitHub renders a lone tag's
    page for the compare path)."""
    if base is None:
        return f"https://github.com/{slug}/releases/tag/v{version}"
    return f"https://github.com/{slug}/compare/v{base}...v{version}"


RESERVATIONS_REL = "changelog/reservations"

# ---------------------------------------------------------------------------
# reserved versions (issue #1327): a version the releaser may not cut
# while its reservation stands. The declaration is data in the tree —
# which version, why, the board conditions that lift it, and the issue
# a lift by the Author's word stands on — beside ``changelog/mode``,
# so it travels with the scheme to every tree that carries one. The
# conditions' *state* is never read from the tree and never taken from
# the caller: at the cutting act the guard reads the board itself
# through the house's one gh seam, so the hand that cuts cannot edit
# the evidence in the same act.
# ---------------------------------------------------------------------------


@dataclass
class Reservation:
    """One reserved version: its reason, the board conditions that
    lift it (``(kind, issue number)`` pairs), and the issue a lift by
    the Author's word stands on (``None``: conditions are the only
    lift this reservation carries)."""

    version: Version
    reason: str
    conditions: list[tuple[str, int]]
    lift_issue: int | None


_RESERVATION_CONDITIONS = ("issue-closed", "board-clear-except")


def load_reservations(root: Path) -> tuple[list[Reservation], str | None]:
    """The tree's reserved versions, or a problem naming why the
    record cannot be read. No file: no reservations — the standing
    form for a tree that reserves nothing. A file that stands but
    cannot be parsed is a problem, never a silent empty set: a guard
    that cannot read its record cannot show any version unreserved.

    The grammar, one block per version::

        version: 0.4.0
        reason: <why the version stands reserved>
        condition: issue-closed 820
        condition: board-clear-except 820
        lift-issue: 1327

    A ``version:`` line opens a block; ``#`` lines and blank lines
    are ignored. Anything else refuses the whole record, by line.
    """
    path = root / RESERVATIONS_REL
    if not path.is_file():
        return [], None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [], f"{RESERVATIONS_REL} is not readable: {exc}"
    reservations: list[Reservation] = []
    block: dict | None = None

    def flush() -> str | None:
        nonlocal block
        if block is None:
            return None
        if not block["conditions"] and block["lift_issue"] is None:
            return (
                f"{RESERVATIONS_REL}: the reservation of "
                f"{block['version']} names no conditions and no lift "
                f"issue — a reservation nothing can lift is a ban, "
                f"not a reservation"
            )
        reservations.append(
            Reservation(
                version=block["version"],
                reason=block["reason"],
                conditions=block["conditions"],
                lift_issue=block["lift_issue"],
            )
        )
        block = None
        return None

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        key, value = key.strip(), value.strip()
        if not sep or not value:
            return [], f"{RESERVATIONS_REL}:{lineno}: not a 'key: value' line: {raw!r}"
        if key == "version":
            problem = flush()
            if problem:
                return [], problem
            try:
                version = parse_version(value)
            except EntryError:
                return [], f"{RESERVATIONS_REL}:{lineno}: {value!r} is not a version (M.m.p)"
            if any(r.version == version for r in reservations):
                return [], f"{RESERVATIONS_REL}:{lineno}: {version} is reserved twice"
            block = {"version": version, "reason": "", "conditions": [], "lift_issue": None}
            continue
        if block is None:
            return [], f"{RESERVATIONS_REL}:{lineno}: '{key}:' stands before any 'version:' block"
        if key == "reason":
            block["reason"] = value
        elif key == "condition":
            parts = value.split()
            if len(parts) != 2 or parts[0] not in _RESERVATION_CONDITIONS:
                return [], (
                    f"{RESERVATIONS_REL}:{lineno}: a condition is "
                    f"'condition: <kind> <issue>' with kind one of "
                    f"{', '.join(_RESERVATION_CONDITIONS)}; read {value!r}"
                )
            try:
                number = int(parts[1])
            except ValueError:
                return [], f"{RESERVATIONS_REL}:{lineno}: {parts[1]!r} is not an issue number"
            block["conditions"].append((parts[0], number))
        elif key == "lift-issue":
            try:
                block["lift_issue"] = int(value)
            except ValueError:
                return [], f"{RESERVATIONS_REL}:{lineno}: {value!r} is not an issue number"
        else:
            return [], f"{RESERVATIONS_REL}:{lineno}: unknown key {key!r}"
    problem = flush()
    if problem:
        return [], problem
    return reservations, None


def _reservation_board(slug: str, reservation: Reservation) -> dict | None:
    """The board's evidence for one reservation, read in the act
    through the gh seam, or ``None`` when any part of it cannot be
    read — the caller refuses on ``None``, naming the unreadability,
    and never waves a reserved version through on a partial read."""
    states: dict[int, str] = {}
    for number in sorted({n for _kind, n in reservation.conditions}):
        data = _gh_json("issue", "view", str(number), "-R", slug, "--json", "state")
        if not isinstance(data, dict) or not isinstance(data.get("state"), str):
            return None
        states[number] = data["state"]
    open_numbers: list[int] | None = None
    if any(kind == "board-clear-except" for kind, _n in reservation.conditions):
        data = _gh_json(
            "issue", "list", "-R", slug, "--state", "open",
            "--limit", "1000", "--json", "number",
        )
        if not isinstance(data, list) or any(
            not isinstance(d, dict) or not isinstance(d.get("number"), int) for d in data
        ):
            return None
        open_numbers = [d["number"] for d in data]
    lift = False
    if reservation.lift_issue is not None:
        data = _gh_json(
            "issue", "view", str(reservation.lift_issue), "-R", slug,
            "--json", "comments",
        )
        if not isinstance(data, dict) or not isinstance(data.get("comments"), list):
            return None
        owner = slug.split("/", 1)[0]
        marker = f"Reservation-Lift: {reservation.version}"
        for comment in data["comments"]:
            if not isinstance(comment, dict):
                continue
            author = comment.get("author")
            if not isinstance(author, dict) or author.get("login") != owner:
                continue
            lines = [ln.strip() for ln in str(comment.get("body") or "").splitlines()]
            if marker in lines:
                lift = True
    return {"states": states, "open": open_numbers, "lift": lift}


def _unmet_conditions(reservation: Reservation, board: dict) -> list[str]:
    """The reservation's conditions the board's evidence shows unmet,
    each in plain words."""
    unmet: list[str] = []
    for kind, number in reservation.conditions:
        if kind == "issue-closed":
            if board["states"].get(number) != "CLOSED":
                unmet.append(
                    f"issue #{number} stands open — the condition is "
                    f"that it stands closed"
                )
        elif kind == "board-clear-except":
            others = sorted(n for n in (board["open"] or []) if n != number)
            if others:
                named = ", ".join(f"#{n}" for n in others[:10])
                more = f" and {len(others) - 10} more" if len(others) > 10 else ""
                unmet.append(
                    f"the board carries open issues beyond #{number}: "
                    f"{named}{more} — the condition is that every "
                    f"other issue stands closed"
                )
    return unmet


def reservation_verdict(root: Path, version: Version) -> tuple[bool, list[str]]:
    """``(refused, lines)`` for naming ``version`` at assemble
    (issue #1327). A version the record does not name is not the
    guard's business: not refused, no lines, no board read. A
    reserved version is refused while its conditions stand unmet on
    the board, and refused — with the unreadability named — when the
    record or the board cannot be read at all; it proceeds only on
    evidence the act itself read: its conditions met on the board,
    or the Author's word standing on the record in the lift form.
    The two lifts are never confused: the line that lets a cut
    proceed names which form lifted it."""
    reservations, problem = load_reservations(root)
    if problem:
        return True, [
            f"assemble is refused: {problem} — no version can be "
            f"shown unreserved against a record the guard cannot "
            f"read, so nothing was assembled"
        ]
    match = next((r for r in reservations if r.version == version), None)
    if match is None:
        return False, []
    head = f"{version} stands reserved"
    if match.reason:
        head += f" — {match.reason}"
    slug = _repo_slug(root)
    if slug is None:
        return True, [
            f"assemble --version {version} is refused: {head}, and "
            f"the guard could not read its conditions: the tree's "
            f"origin is not a github.com remote whose board it can "
            f"read. Nothing was assembled"
        ]
    board = _reservation_board(slug, match)
    if board is None:
        return True, [
            f"assemble --version {version} is refused: {head}, and "
            f"the guard could not read its conditions from the "
            f"board ({slug}) in this act. Nothing was assembled"
        ]
    unmet = _unmet_conditions(match, board)
    if not unmet:
        return False, [
            f"reservation: {head} — its conditions read met on the "
            f"board ({slug}) in this act, and the reservation lifts "
            f"on that evidence"
        ]
    if board["lift"]:
        return False, [
            f"reservation: {head} — lifted by the Author's word on "
            f"the record: the line 'Reservation-Lift: {version}' "
            f"stands in a comment by the repo's owner on issue "
            f"#{match.lift_issue}"
        ]
    lines = [f"assemble --version {version} is refused: {head}"]
    lines.extend(f"unmet condition: {entry}" for entry in unmet)
    if match.lift_issue is not None:
        lines.append(
            f"the reservation lifts when its conditions read met "
            f"on the board ({slug}), or when the Author's word "
            f"lifts it on the record — the line 'Reservation-Lift: "
            f"{version}' in a comment by the repo's owner on issue "
            f"#{match.lift_issue}"
        )
    else:
        lines.append(
            f"the reservation lifts when its conditions read met "
            f"on the board ({slug})"
        )
    lines.append("nothing was assembled")
    return True, lines


def render_section(version: Version, entries: list[Entry], date_str: str) -> str:
    """The CHANGELOG.md section for a release, in Keep-a-Changelog
    form (issue #850): a bracketed, dated heading — its compare
    link is a reference, defined in the file's link block (see
    ``render_link_block``) — and the entries grouped under the
    six categories, in the categories' standing order, filename
    order within a group. An entry carrying no category cannot
    be rendered honestly and refuses: classification is its
    remedy.
    """
    for entry in entries:
        if entry.kind is None:
            raise EntryError(
                f"{entry.name}: the entry declares no 'kind:' — the "
                "assembled file groups entries under their Keep-a-"
                "Changelog category, so an unclassified entry cannot "
                "be assembled. Classify it (added, changed, "
                "deprecated, removed, fixed, security) and re-run"
            )
    lines = [f"## [{version}] - {date_str}", ""]
    for kind in KINDS:
        group = sorted(
            (entry for entry in entries if entry.kind == kind),
            key=lambda e: e.name,
        )
        if not group:
            continue
        lines.append(f"### {kind.capitalize()}")
        lines.append("")
        for entry in group:
            summary_lines = entry.summary.splitlines()
            lines.append(f"- {summary_lines[0]}")
            for extra in summary_lines[1:]:
                lines.append(f"  {extra}" if extra.strip() else "")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_link_block(
    versions: list[Version], slug: str, *, unreleased: bool = False
) -> str:
    """The compare-link definitions for a whole changelog, in
    standing order: the Unreleased link first (while the section
    stands), then each version against its predecessor, the
    oldest against its own tag. ``versions`` is newest-first,
    the order the file's headings stand in. A version heading
    repeated by a version-line restart (the superseded lineage's
    record lower in the file) defines once — the newest section
    carries the link; the older record's heading stands as
    history, unrewritten."""
    distinct: list[Version] = []
    for version in versions:
        if version not in distinct:
            distinct.append(version)
    lines: list[str] = []
    if unreleased and distinct:
        lines.append(
            f"[Unreleased]: https://github.com/{slug}"
            f"/compare/v{distinct[0]}...HEAD"
        )
    for index, version in enumerate(distinct):
        base = distinct[index + 1] if index + 1 < len(distinct) else None
        lines.append(f"[{version}]: {_compare_url(slug, base, version)}")
    return "\n".join(lines) + "\n" if lines else ""


def _split_link_block(text: str) -> tuple[str, dict[str, str]]:
    """Split a changelog into (body, link definitions): the
    trailing block of ``[label]: url`` lines at the file's foot
    is the link block; everything above it is the body. A file
    whose foot carries no definitions returns an empty mapping.
    """
    lines = text.rstrip().splitlines()
    defs: dict[str, str] = {}
    while lines:
        match = _LINK_DEF_RE.match(lines[-1])
        if not match:
            break
        defs[match.group(1)] = match.group(2)
        lines.pop()
    return "\n".join(lines).rstrip() + "\n", defs


def ensure_unreleased(changelog_text: str) -> str:
    """The changelog text carrying its ``## [Unreleased]`` section.

    The section stands above the newest version heading (or at
    the end of a changelog with no version heading yet), empty:
    pending changes live in the entry files, and the section is
    the assembled file's standing promise of where they land.
    A text already carrying the heading stands unchanged.
    """
    if any(
        line.strip() == UNRELEASED_HEADING
        for line in changelog_text.splitlines()
    ):
        return changelog_text
    offset = 0
    for line in changelog_text.splitlines(keepends=True):
        if _heading_version(line) is not None:
            head = changelog_text[:offset]
            tail = changelog_text[offset:]
            return head.rstrip() + "\n\n" + UNRELEASED_HEADING + "\n\n" + tail
        offset += len(line)
    return changelog_text.rstrip() + "\n\n" + UNRELEASED_HEADING + "\n"


def insert_section(changelog_text: str, section: str) -> str:
    """Insert a release section before the newest existing version section.

    The newest version section is the first heading any recognized
    shape parses — on a Keep-a-Changelog file that is the newest
    bracketed heading, so the new section lands above it rather than
    appended below the old record. The ``## [Unreleased]`` section
    stands above the insertion point and stays there: the new
    section lands under it. Only a changelog with no version
    heading at all gets its first section appended at the end.
    """
    offset = 0
    for line in changelog_text.splitlines(keepends=True):
        if _heading_version(line) is not None:
            head = changelog_text[:offset]
            tail = changelog_text[offset:]
            return head.rstrip() + "\n\n" + section + "\n" + tail
        offset += len(line)
    return changelog_text.rstrip() + "\n\n" + section


# --- gathering (git + files); the handler's side of the module -------------


def _git_text(root: Path, *args: str) -> str | None:
    """One git read's stdout, or None on any failure — the shared
    runner (found._git) under this module's historical contract,
    keeping its 30-second fuse via the runner's timeout parameter
    (issue #288)."""
    code, out, _err = _git(root, *args, timeout=30)
    return out if code == 0 else None


def git_tags(root: Path) -> list[str]:
    out = _git_text(root, "tag", "--list", "v*")
    return out.split() if out else []


def _git_show(root: Path, ref: str, rel: str) -> str | None:
    return _git_text(root, "show", f"{ref}:{rel}")


def _decode_git_bytes(raw: bytes) -> str | None:
    """Decode one git read's raw bytes as file content, under
    this module's own stated form: changelog content is UTF-8
    (the local read's law — a non-UTF-8 file is a hand-authoring
    accident, refused plainly there), with stored CRLF/CR line
    endings read as LF (universal newlines). A blob that does
    not decode is a text git cannot produce: None, on the
    batch's contract — never a traceback, and never a
    locale-mangled reading. (The shared runner's locale
    presentation governs command output — names and listings —
    not file content; on a cp1252-locale host it rewrote UTF-8
    summaries char by char, the #946 witness loop's fifth
    class.)"""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _git_show_batch(
    root: Path, ref: str, rels: list[str]
) -> dict[str, str | None]:
    """Read many files at one git ref in a single subprocess.

    ``git cat-file --batch`` answers every ``<ref>:<path>`` query in
    one process; the per-file ``git show`` loop this replaces priced
    the check's base read at ~3.5 minutes of CPU on a few hundred
    entries (issue #565). The contract mirrors ``_git_show`` per
    file — the text, or None when git cannot produce it — under the
    same 30-second fuse. A non-blob path (a tree) falls back to the
    per-file read: its output for a tree is git's own rendering.
    """
    texts: dict[str, str | None] = dict.fromkeys(rels)
    if not rels:
        return texts
    query = "".join(f"{ref}:{rel}\n" for rel in rels)
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "cat-file", "--batch"],
            input=query.encode(),
            capture_output=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return texts
    if proc.returncode != 0:
        return texts
    data, pos = proc.stdout, 0
    for rel in rels:
        end = data.find(b"\n", pos)
        if end < 0:
            break
        line = data[pos:end]
        pos = end + 1
        if line.endswith((b" missing", b" ambiguous")):
            continue  # git cannot produce this path: None stands.
        header = line.split(b" ")
        if len(header) != 3:
            break  # an answer shape this reader does not know.
        try:
            size = int(header[2])
        except ValueError:
            break
        raw, pos = data[pos:pos + size], pos + size + 1
        if len(raw) < size:
            break
        texts[rel] = (
            _decode_git_bytes(raw)
            if header[1] == b"blob"
            else _git_show(root, ref, rel)
        )
    return texts


def _require_base_ref(root: Path, base_ref: str) -> None:
    """Refuse an explicitly given base ref git cannot resolve.

    The check command verifies this in EVERY mode: in local mode
    (no --diff/--range) the ref is otherwise never consulted, so a
    garbage ref used to pass silently — the caller believed the
    check was anchored to that ref and nothing was (round-19
    audit F2)."""
    if _git_text(root, "rev-parse", "--verify", "--quiet", f"{base_ref}^{{commit}}") is None:
        raise EntryError(
            f"git could not read the base ref {base_ref!r} in {root}."
        )


def _base_pool(
    root: Path, base_ref: str
) -> tuple[set[str], list[Entry], str, list[str]]:
    """The base side of a derivation, read from one git ref: the
    pending entries standing at the ref (their names, and the ones
    that parse), the ref's CHANGELOG.md text, and the parse
    problems its entries carry — named as the gather names them.
    The batched read (#565) keeps the ref's whole pool at one git
    call. An unreadable ref raises EntryError: an empty base
    silently adopted would change every verdict derived from it.
    This is the anchored pool — the base the change check judges
    a change set against, and the pool ``next --base-ref`` derives
    from (#564)."""
    _require_base_ref(root, base_ref)
    problems: list[str] = []
    names: set[str] = set()
    listing = _git_text(
        root, "ls-tree", "--name-only", base_ref, UNRELEASED_REL + "/"
    )
    if listing:
        names = {
            line.strip().rsplit("/", 1)[-1]
            for line in listing.splitlines()
            if line.strip().endswith(".md") and "README" not in line
        }
    texts = _git_show_batch(
        root,
        base_ref,
        [f"{UNRELEASED_REL}/{name}" for name in sorted(names)] + [CHANGELOG_REL],
    )
    entries: list[Entry] = []
    for name in sorted(names):
        text = texts[f"{UNRELEASED_REL}/{name}"]
        if text is None:
            continue
        try:
            # The base is a standing record: an entry written before
            # the kind: category existed parses under the migration
            # tolerance (kind None) — the check judges the change
            # against it, and the new tree's own entries are held
            # to the current format by the working-side read.
            entries.append(parse_entry(name, text, require_kind=False))
        except EntryError as exc:
            problems.append(f"(at base) {exc}")
    return names, entries, texts[CHANGELOG_REL] or "", problems


def _package_version(root: Path) -> Version | None:
    pyproject = root / PYPROJECT_REL
    if not pyproject.is_file():
        return None
    return read_version_file(pyproject)


def _weekly_derived_names(
    root: Path, base_ref: str, base_entries: list[Entry], epoch: date
) -> dict[str, str]:
    """Each base entry's weekly name, derived from the base ref's
    own history (issue #1994): an entry's landing is the
    first-parent commit that added its file — an entry that
    arrived under another name is followed through the rename
    records to its original add — its date is that commit's date
    as the commit itself states it (the wall date in the offset
    it carries), its week the span that date falls in under the
    epoch, and its count its order among the week's landings
    (first-parent order; entries landing in one commit in
    filename order, the landing step's own convention). An entry
    whose landing the history cannot date maps to its standing
    name: the re-form judge requires no rename of it and refuses
    one, since a name it cannot recompute is not its to certify.
    A history git cannot read maps every entry the same way —
    the re-form shape then never certifies, and the standing
    refusals speak for the change."""
    by_name = {entry.name: entry for entry in base_entries}
    derived = {entry.name: entry.name for entry in base_entries}
    adds = _git_text(
        root, "log", base_ref, "--first-parent",
        "--diff-merges=first-parent", "--diff-filter=A",
        "--format=COMMIT%x09%cI", "--name-only", "--",
        UNRELEASED_REL + "/",
    )
    if adds is None:
        return derived
    commits: list[tuple[str, list[str]]] = []
    current: tuple[str, list[str]] | None = None
    for line in adds.splitlines():
        if line.startswith("COMMIT\t"):
            current = (line.split("\t", 1)[1], [])
            commits.append(current)
        elif line.strip() and current is not None:
            current[1].append(line.rsplit("/", 1)[-1])
    landing: dict[str, tuple[int, str]] = {}
    for index, (stamp, names) in enumerate(reversed(commits)):
        for name in sorted(names):
            if name not in landing:
                landing[name] = (index, stamp)
    renames_raw = _git_text(
        root, "log", base_ref, "--first-parent",
        "--diff-merges=first-parent", "--diff-filter=R", "-M",
        "--format=COMMIT%x09%cI", "--name-status", "--",
        UNRELEASED_REL + "/",
    )
    renames: dict[str, str] = {}
    if renames_raw is not None:
        for line in renames_raw.splitlines():
            if line.startswith("R"):
                parts = line.split("\t")
                if len(parts) == 3:
                    renames.setdefault(
                        parts[2].rsplit("/", 1)[-1],
                        parts[1].rsplit("/", 1)[-1],
                    )
    resolved: dict[str, tuple[int, str]] = {}
    for name in by_name:
        if name in landing:
            resolved[name] = landing[name]
            continue
        seen = name
        guard = 0
        while seen in renames and renames[seen] != seen and guard < 100:
            seen = renames[seen]
            guard += 1
            if seen in landing:
                resolved[name] = landing[seen]
                break
    counts: dict[int, int] = {}
    ordered = sorted(
        resolved.items(), key=lambda item: (item[1][0], item[0])
    )
    for name, (_index, stamp) in ordered:
        try:
            day = datetime.fromisoformat(stamp).date()
            week = week_number(epoch, day)
        except (ValueError, EntryError):
            continue
        counts[week] = counts.get(week, 0) + 1
        derived[name] = f"0.{week}.{counts[week]}-{by_name[name].slug}.md"
    return derived


def gather_changeset(
    root: Path, diff_text: str, base_ref: str | None
) -> ChangeSet:
    """Build a ChangeSet from a name-status diff plus the tree at root.

    With ``base_ref``, base-side data (pending entry names and contents,
    the base CHANGELOG.md) is read from that git ref; without it, the
    working tree stands in for the base, which still catches malformed
    entries and missing-entry changes on a plain checkout. A base_ref
    git cannot resolve raises EntryError: an unreadable ref must not
    silently stand in as an empty base.
    """
    pairs = parse_diff(diff_text)
    entry_pairs = [(status, path) for status, path in pairs if _is_entry_path(path)]
    other_paths = [
        path
        for _status, path in pairs
        if not _is_entry_path(path) and path != CHANGELOG_REL
    ]
    unreleased = root / UNRELEASED_REL
    # The mode is the new tree's declaration: a change that switches
    # the repo's mode is judged under the mode it leaves standing.
    # The pool is loaded under it, so a versionless working name is
    # an entry only where the mode gives it meaning (#655).
    derivation, mode_problem = read_mode(unreleased.parent)
    # The entries requirement is the new tree's declaration too
    # (issue #1216): the verdict judges the change under the
    # requirement the tree it lands in records.
    entries_required, entries_problem = read_entries_toggle(unreleased.parent)
    # The weekly scheme's epoch is the new tree's declaration too
    # (issue #1994): read under the weekly mode only — the other
    # modes never consult it, and a tree standing in one is not
    # held to a declaration it does not use.
    epoch: date | None = None
    epoch_problem: str | None = None
    if derivation == "weekly":
        epoch, epoch_problem = read_epoch(unreleased.parent)
    # The gather loads the pool under two jurisdictions (issue
    # #872). The corpus the verdict derives over is read under
    # the standing-record tolerance — the read _base_pool gives
    # the base side — so a standing entry written before a header
    # existed STANDS in the pool (kind None) instead of dropping
    # out of the parsed projection. The strict load is taken too,
    # for its problems alone: a problem the strict load names for
    # an entry the change itself writes seeds the verdict, as it
    # always has; a problem it names for any other entry is a
    # finding about the standing corpus, carried separately as
    # standing_problems — exactly what the landed-tree check (the
    # strict load, on the tree where the corpus stands) would
    # name, reported beside the verdict and never inherited into
    # it. A strictness change therefore binds the entries written
    # after it lands; the corpus it lands over is judged where it
    # stands, not retroactively in every open change.
    pending, _tolerant_problems = load_entries(
        unreleased, derivation, require_kind=False
    )
    strict_entries, strict_problems = load_entries(unreleased, derivation)
    own_names = {
        path.rsplit("/", 1)[-1]
        for status, path in entry_pairs
        if status in ("A", "M")
    } - {"README.md"}

    def _own_problem(problem: str) -> bool:
        return any(problem.startswith(f"{name}:") for name in own_names)

    problems = [p for p in strict_problems if _own_problem(p)]
    standing_problems = [p for p in strict_problems if not _own_problem(p)]
    if mode_problem:
        problems.append(mode_problem)
    if entries_problem:
        problems.append(entries_problem)
    if epoch_problem:
        problems.append(epoch_problem)
    if own_names:
        # The change's own entries stand in the pool as their
        # strict parses (the tolerant read of a kind-less own
        # entry must not soften what the verdict derives over),
        # and an own entry the strict load refused does not stand
        # at all — its problem above already speaks for it.
        strict_by_name = {entry.name: entry for entry in strict_entries}
        pending = [
            strict_by_name.get(entry.name, entry)
            for entry in pending
            if entry.name not in own_names or entry.name in strict_by_name
        ]
    diff_added = {
        path.rsplit("/", 1)[-1]
        for status, path in pairs
        if status == "A" and _is_entry_path(path)
    }

    base_names: set[str] = set()
    base_entries: list[Entry] = []
    base_changelog = ""
    if base_ref:
        # An unreadable base ref would silently empty the base
        # side (no base entries, no base changelog) and change the
        # verdict's inputs; refuse instead, like an unreadable
        # --range.
        base_names, base_entries, base_changelog, base_problems = _base_pool(
            root, base_ref
        )
        problems.extend(base_problems)
    else:
        # No base ref: the tree stands in for the base, minus what the
        # diff itself adds (those names cannot "collide" with themselves).
        base_names = {entry.name for entry in pending} - diff_added
        base_entries = [e for e in pending if e.name in base_names]
        changelog_path = root / CHANGELOG_REL
        if changelog_path.is_file():
            base_changelog = _read_changelog(changelog_path)

    base_derived: dict[str, str] = {}
    if derivation == "weekly" and base_ref and epoch is not None:
        # The re-form judge's recomputation, gathered with the
        # base pool it derives over (issue #1994): each base
        # entry's weekly name from the base ref's own history.
        base_derived = _weekly_derived_names(
            root, base_ref, base_entries, epoch
        )

    touched: list[Entry] = []
    added_names: set[str] = set()
    removed: list[Entry] = []
    changelog_changed = False
    pending_by_name = {entry.name: entry for entry in pending}
    base_by_name = {entry.name: entry for entry in base_entries}
    for status, path in pairs:
        if path == CHANGELOG_REL and status in ("A", "M", "D"):
            changelog_changed = True
        if not _is_entry_path(path):
            continue
        name = path.rsplit("/", 1)[-1]
        if status in ("A", "M") and name in pending_by_name:
            touched.append(pending_by_name[name])
            if status == "A":
                added_names.add(name)
        elif status == "D" and name in base_by_name:
            removed.append(base_by_name[name])
    # A name that is both at base and deleted was not also "touched".
    removed_names = {entry.name for entry in removed}
    touched = [entry for entry in touched if entry.name not in removed_names]

    # Migration bridge: an added entry whose summary is one of the base
    # changelog's own Unreleased bullets is an existing record moving
    # into an entry file, not a new change's entry. This can only fire
    # while a legacy Unreleased section exists at the base.
    legacy = set(unreleased_bullets(base_changelog))
    migrated: list[Entry] = []
    if legacy:
        kept: list[Entry] = []
        for entry in touched:
            if entry.name in added_names and _normalize(entry.summary) in legacy:
                migrated.append(entry)
            else:
                kept.append(entry)
        touched = kept

    # The raw texts a pool assignment's byte-exactness is judged on
    # (#857): the deleted entries' texts at the base (one batched read,
    # paid only when a change deletes entries at all) and the touched
    # entries' texts in the new tree. A text git or the disk cannot
    # produce is simply absent — the assignment judge reads an absent
    # text as an uncertifiable rename and refuses, never as a match.
    base_entry_texts: dict[str, str] = {}
    if base_ref and removed:
        removed_texts = _git_show_batch(
            root,
            base_ref,
            [f"{UNRELEASED_REL}/{entry.name}" for entry in removed],
        )
        base_entry_texts = {
            entry.name: removed_texts[f"{UNRELEASED_REL}/{entry.name}"]
            for entry in removed
            if removed_texts[f"{UNRELEASED_REL}/{entry.name}"] is not None
        }
    pending_entry_texts: dict[str, str] = {}
    # The texts are read for every entry path the diff adds or modifies,
    # straight from the tree — never only for the entries that parsed.
    # The pool-assignment judge (issue #857) weighs a rename target's
    # bytes whether or not the entry parses under the header rules of
    # the day: a standing entry written before a header existed (the
    # kind: category, issue #850) drops out of the parsed pool, and a
    # judge fed only the parsed projection would refuse the exact
    # assignment it exists to certify (issue #861).
    text_names = {entry.name for entry in touched} | {
        path.rsplit("/", 1)[-1]
        for status, path in entry_pairs
        if status in ("A", "M")
    }
    for name in text_names:
        try:
            pending_entry_texts[name] = (unreleased / name).read_text(
                encoding="utf-8"
            )
        except (OSError, UnicodeDecodeError):
            continue

    changelog_path = root / CHANGELOG_REL
    new_text = _read_changelog(changelog_path) if changelog_path.is_file() else ""
    base, _source = base_from(git_tags(root), base_changelog)
    return ChangeSet(
        touched=touched,
        added_names=added_names,
        migrated=migrated,
        removed=removed,
        pending=pending,
        base_entry_names=base_names,
        changelog_changed=changelog_changed,
        new_versions=changelog_versions(new_text),
        base_versions=changelog_versions(base_changelog),
        base=base,
        version_file=_package_version(root),
        problems=problems,
        derivation=derivation,
        base_pending=base_entries,
        banned_classes=_load_banned_classes(root),
        base_ref=base_ref,
        entry_pairs=entry_pairs,
        other_paths=other_paths,
        base_entry_texts=base_entry_texts,
        pending_entry_texts=pending_entry_texts,
        standing_problems=standing_problems,
        entries_required=entries_required,
        epoch=epoch,
        today=date.today(),
        base_derived=base_derived,
    )


def _check_assemble_date(date_str: str) -> None:
    """Refuse an assemble date that is not a real YYYY-MM-DD calendar
    date: it is written verbatim into the permanent release heading
    (the headings version derivation reads back) in the same pass that
    deletes the entry files, so a garbage date would be baked into the
    record with no undo. The round-trip through ``date.isoformat``
    also refuses the shapes ``fromisoformat`` parses leniently
    (``20260101``, week dates, unpadded fields)."""
    try:
        parsed = date.fromisoformat(date_str)
    except ValueError:
        parsed = None
    if parsed is None or parsed.isoformat() != date_str:
        raise EntryError(
            f"assemble --date {date_str!r} is not a YYYY-MM-DD calendar "
            "date; nothing was assembled"
        )


def assemble(
    root: Path, date_str: str, *, version: Version, dry_run: bool = False
) -> tuple[Version, bool, int, str]:
    """Assemble the pending entries into a release under the version
    the releaser names.

    The name is the caller's input, never a derivation (the Author's
    ruling, 2026-12-18 — issue #1192): the entries feed the
    changelog's section, and the named version heads it, stamps the
    version files, and names the release. A ``reset:`` declaration
    among the entries is the pool-carried form of the same name and
    must agree with it — the release's name is stated once, in one
    place, or the assembly refuses, naming the disagreement.
    Returns (version, ships, entry_count, section_text). Raises
    EntryError when there is nothing well-formed to release. With
    ``dry_run`` the tree is left untouched.
    """
    _check_assemble_date(date_str)
    unreleased = root / UNRELEASED_REL
    derivation, mode_problem = read_mode(unreleased.parent)
    if mode_problem:
        raise EntryError(mode_problem)
    entries, problems = load_entries(unreleased, derivation)
    if problems:
        raise EntryError("; ".join(problems))
    if not entries:
        raise EntryError(f"no pending entries in {UNRELEASED_REL}/")
    unlabelled = [entry.name for entry in entries if entry.unlabelled]
    if unlabelled:
        raise EntryError(
            "a release assembles numbered entries, but the pool holds "
            f"versionless working entries: {', '.join(unlabelled)} — a "
            "working entry's number is assigned by its landing step "
            "(doc changelog land) before it merges; one standing in "
            "the pool was merged without it"
        )
    changelog_path = root / CHANGELOG_REL
    changelog_text = _read_changelog(changelog_path)
    base, _source = base_from(git_tags(root), changelog_text)
    reset = declared_reset(entries)
    if reset is not None and reset != version:
        raise EntryError(
            f"the pool declares a restart to {reset}, but the release "
            f"is named {version} — the release's name is stated once: "
            "name the declared target, or remove the declaration"
        )
    # A restart — a name below the standing base, or the target a
    # reset declares — redraws the version line, so its number may
    # already head a section of the superseded lineage's record;
    # any other name must be one the changelog does not carry yet.
    restart = reset is not None or (version.major, version.minor, version.patch) < (
        base.major, base.minor, base.patch,
    )
    if not restart and version in changelog_versions(changelog_text):
        raise EntryError(f"version {version} is already in CHANGELOG.md")
    section = render_section(version, entries, date_str)
    ships = any(entry.ship for entry in entries)
    if not dry_run:
        # The assembled file stands in Keep-a-Changelog form: the
        # Unreleased section heads it, and the compare-link block
        # at its foot is re-rendered whole from the headings the
        # file now carries (issue #850) — a tree whose repo slug
        # cannot be read keeps bracketed headings without links.
        new_text = insert_section(ensure_unreleased(changelog_text), section)
        slug = _repo_slug(root)
        if slug is not None:
            body, _defs = _split_link_block(new_text)
            new_text = (
                body.rstrip()
                + "\n\n"
                + render_link_block(
                    changelog_versions(body), slug, unreleased=True
                )
            )
        changelog_path.write_text(new_text, encoding="utf-8")
        for entry in entries:
            (unreleased / entry.name).unlink()
        _stamp_version_files(root, version)
    return version, ships, len(entries), section


def discover_version_files(root: Path) -> list[Path]:
    """Every file in the tree that carries the unified version.

    Discovery-based, not a hard-coded list: the root ``pyproject.toml``
    and every ``packages/*/pyproject.toml`` with a static ``version``,
    plus every ``__init__.py`` under a ``src/`` tree that assigns
    ``__version__``. The unified version line is only real if the
    stamper's reach grows (and shrinks) with the tree — packages the
    split adds, renames, or folds away are covered automatically,
    with no path list to remember to update.
    """
    found: list[Path] = []
    pyprojects = [root / PYPROJECT_REL]
    packages = root / "packages"
    if packages.is_dir():
        pyprojects += sorted(packages.glob("*/pyproject.toml"))
    for pyproject in pyprojects:
        if pyproject.is_file() and _carries_version(pyproject, _PYPROJECT_VERSION_RE):
            found.append(pyproject)
    src_roots = [root / "src"]
    if packages.is_dir():
        src_roots += sorted(packages.glob("*/src"))
    for src in src_roots:
        if src.is_dir():
            for init in sorted(src.rglob("__init__.py")):
                if _carries_version(init, _INIT_VERSION_RE):
                    found.append(init)
    return found


def _carries_version(path: Path, pattern: re.Pattern) -> bool:
    """True when ``path`` reads as UTF-8 and matches the version pattern.

    A file that cannot be read as UTF-8 cannot be shown to carry the
    version, so discovery passes it by — the lockstep read reports it
    as carrying nothing, and the desync surfaces there instead of as
    a traceback mid-release."""
    try:
        return bool(pattern.search(path.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError):
        return False


def read_version_file(path: Path) -> Version | None:
    """The version a version file currently carries, if it carries one.

    A file that cannot be read as UTF-8 carries nothing readable, so
    it reports None — the lockstep posture: a desync surfaces as a
    disagreement, never as a traceback."""
    pattern = _INIT_VERSION_RE if path.name == "__init__.py" else _PYPROJECT_VERSION_RE
    try:
        match = pattern.search(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return None
    return parse_version(match.group(2)) if match else None


def metapackage_pins(root: Path) -> dict[str, Version | None]:
    """The root metapackage's exact pins: dist name -> pinned version.

    The metapackage is a pure dependency list over the toolset
    distributions at the unified version (exact ``==`` pins — matched
    versions are the supported configuration). The pins are part of
    the version line: the stamper rewrites them at release time, and
    the lockstep check below folds them in under
    ``pyproject.toml#<dist>`` keys.
    """
    pyproject = root / PYPROJECT_REL
    if not pyproject.is_file():
        return {}
    try:
        text = pyproject.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return {}
    return {
        match.group(2): parse_version(match.group(3))
        for match in _PIN_RE.finditer(text)
    }


def version_lockstep(root: Path) -> dict[str, Version | None]:
    """Every discovered version file (repo-relative) and its version.

    The lockstep test asserts the values all agree; a file the
    discovery finds but cannot read reports None, which disagrees
    with everything — a desync surfaces as a test failure, never as
    silent drift. The root metapackage's exact pins ride along under
    ``pyproject.toml#<dist>`` keys: a pin left behind by a release is
    the same desync as a stale version string.
    """
    lockstep = {
        path.relative_to(root).as_posix(): read_version_file(path)
        for path in discover_version_files(root)
    }
    for name, pinned in metapackage_pins(root).items():
        lockstep[f"{PYPROJECT_REL}#{name}"] = pinned
    return lockstep


def _stamp_version_files(root: Path, version: Version) -> None:
    """Write the released version into every discovered version file.

    This is the one place tooling writes a version, and it happens inside
    the release PR — reviewed like any other change — never after a merge.
    """
    for path in discover_version_files(root):
        pattern = (
            _INIT_VERSION_RE if path.name == "__init__.py" else _PYPROJECT_VERSION_RE
        )
        text = pattern.sub(rf"\g<1>{version}\g<3>", path.read_text(encoding="utf-8"))
        if path == root / PYPROJECT_REL:
            # The metapackage's exact pins are version carriers too:
            # a release that stamps the dists but not the pins would
            # publish an umbrella pointing at the previous line.
            text = _PIN_RE.sub(rf"\g<1>{version}\g<4>", text)
        path.write_text(text, encoding="utf-8")


# --- the handler ------------------------------------------------------------


def _resolve_root(ctx) -> Path:
    """The tree to work on: found._root's resolution, shared with
    every tree command — explicit --root, else the project tree the
    working directory stands in, else a plain refusal.

    This resolver used to keep a private copy of the old rule: walk
    up from this file to the changelog layout, else a counted
    parent. For a pip-installed package the counted parent is the
    venv's site-packages — the same invented root as found._root's
    (issue #137) — so the copy is gone: one resolver, one rule."""
    return _root(ctx)


def _diff_text(root: Path, ctx) -> str | None:
    diff_arg = getattr(ctx.args, "diff", None)
    if diff_arg:
        path = Path(str(diff_arg))
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise EntryError(f"diff file {path} is not readable: {exc}") from None
    range_arg = getattr(ctx.args, "range", None)
    if range_arg:
        diff = _git_text(root, "diff", "--name-status", str(range_arg))
        if diff is None:
            # An explicitly given range git cannot read must not be
            # folded into "no change set given": the caller would run
            # the weaker local check and could report PASS for a check
            # that never ran.
            raise EntryError(
                f"git could not read the range {str(range_arg)!r} in {root}."
            )
        return diff
    return None


def changelog(ctx) -> tuple[str, dict]:
    """Handler for ``gameright doc changelog``: check / next / assemble."""
    action = str(getattr(ctx.args, "action", "") or "")
    root = _resolve_root(ctx)
    unreleased = root / UNRELEASED_REL

    if action == "next":
        derivation, mode_problem = read_mode(unreleased.parent)
        entries, problems = load_entries(unreleased, derivation)
        if mode_problem:
            problems = [*problems, mode_problem]
        base_ref_arg = getattr(ctx.args, "base_ref", None)
        base_ref = str(base_ref_arg) if base_ref_arg else None
        standalone = False
        if base_ref is None:
            # No anchor named: discover the base the change check
            # judges against (#783) and derive from its pool, the
            # same batched base read — never from this tree's pool
            # alone while a chain stands at a remote this tree
            # only partially reads. A tree with no remote stands
            # alone and reads its own pool whole.
            base_ref, standalone, anchor_problem = _discover_base_ref(root)
            if anchor_problem:
                ctx.out.line(anchor_problem)
                return "FAIL", {"action": "next"}
        changelog_path = root / CHANGELOG_REL
        base_entries: list[Entry] = []
        own_entries: list[Entry] = []
        try:
            if base_ref:
                # Anchored derivation (#564): the pool and the base
                # are read from the ref — the same base the change
                # check judges a change set against — so a label
                # derived here is derived from the pool that will
                # judge it, not this tree's possibly stale copy.
                # This tree's own entries (an author's new one)
                # join the ref's pool by name.
                _names, base_entries, base_text, base_problems = _base_pool(
                    root, base_ref
                )
                problems = [*problems, *base_problems]
                base, source = base_from(git_tags(root), base_text)
                standing = {entry.name for entry in base_entries}
                own_entries = [e for e in entries if e.name not in standing]
                entries = [*base_entries, *own_entries]
            else:
                text = _read_changelog(changelog_path) if changelog_path.is_file() else ""
                base, source = base_from(git_tags(root), text)
        except EntryError as exc:
            ctx.out.line(str(exc))
            return "FAIL", {"action": "next"}
        # The base's origin rides in the RESULT fields, not only in
        # the body line above: a base taken from the git tags (the
        # fresh-repo fallback) must be visible to a caller reading
        # only the verdict. The derivation's anchor — or its
        # absence — rides the same way (base_ref, #564): whether
        # the answer was derived against a ref's pool is a fact a
        # caller reading only the verdict must see.
        base_from_field = "tag" if source.startswith("tag ") else "changelog"
        version = derive_version(base, entries, derivation)
        if base_ref:
            ctx.out.line(f"base: {base} (from {source} at {base_ref})")
        else:
            ctx.out.line(f"base: {base} (from {source})")
        ctx.out.line(f"derivation: {derivation}")
        if base_ref:
            ctx.out.line(
                f"pending entries: {len(entries)} "
                f"({len(base_entries)} at {base_ref}, "
                f"{len(own_entries)} in this tree only)"
            )
        else:
            ctx.out.line(f"pending entries: {len(entries)}")
        ctx.out.line(_derivation_scope(derivation, base_ref, standalone))
        for problem in problems:
            ctx.out.line(f"problem: {problem}")
        if version is None:
            ctx.out.line("suggested next version: none (nothing pending)")
            return ("FAIL" if problems else "INFO"), {
                "action": "next",
                "base": str(base),
                "base_from": base_from_field,
                "base_ref": base_ref if base_ref else "none",
                "derivation": derivation,
                "version": "none",
            }
        ships = any(entry.ship for entry in entries)
        ctx.out.line(f"suggested next version: {version}")
        ctx.out.line(
            "advice only: the releaser names the version a release "
            "takes (doc changelog assemble --version); this suggestion "
            "names nothing and gates nothing"
        )
        # A suggestion that lands on a reserved version says so
        # (issue #1327): the pool's arithmetic proposing a reserved
        # name with only this line between the derivation and a cut
        # was the specimen the guard answers. Advice still — the
        # guard itself judges at assemble, on the board's evidence.
        _reservations, _res_problem = load_reservations(root)
        if not _res_problem:
            _match = next(
                (r for r in _reservations if r.version == version), None
            )
            if _match is not None:
                ctx.out.line(
                    f"note: {version} stands reserved"
                    + (f" — {_match.reason}" if _match.reason else "")
                    + "; assemble will refuse it while its "
                    "conditions stand unmet on the board"
                )
        ctx.out.line(f"ships: {'yes' if ships else 'no'}")
        return ("FAIL" if problems else "INFO"), {
            "action": "next",
            "base": str(base),
            "base_from": base_from_field,
            "base_ref": base_ref if base_ref else "none",
            "derivation": derivation,
            "version": str(version),
            "ships": "yes" if ships else "no",
        }

    if action == "assemble":
        date_str = str(getattr(ctx.args, "date", "") or date.today().isoformat())
        dry_run = bool(getattr(ctx.args, "dry_run", False))
        # The version is the releaser's named input (issue #1192):
        # no name, no assembly — nothing is derived in its place.
        version_arg = str(getattr(ctx.args, "version", "") or "").strip()
        if not version_arg:
            ctx.out.line(
                "assemble names its version: --version M.m.p — the "
                "releaser names the version the release takes, and "
                "nothing is derived in its place (doc changelog next "
                "prints the pool's suggestion, as advice)"
            )
            return "FAIL", {"action": "assemble"}
        try:
            named_version = parse_version(version_arg)
        except EntryError:
            named_version = None
        if named_version is None:
            ctx.out.line(
                f"assemble --version {version_arg!r} is not a version "
                "(M.m.p); nothing was assembled"
            )
            return "FAIL", {"action": "assemble"}
        # The reserved-version guard (issue #1327): a reserved name
        # is judged before anything is computed or consumed — the
        # refusal leaves the pool and the changelog exactly as they
        # stood. An unreserved name passes with no lines and no
        # board read.
        refused, guard_lines = reservation_verdict(root, named_version)
        for guard_line in guard_lines:
            ctx.out.line(guard_line)
        if refused:
            return "FAIL", {
                "action": "assemble",
                "version": str(named_version),
                "reserved": "refused",
            }
        # The pool's suggestion, computed before the assembly
        # consumes the pool, so a name that departs from it can be
        # answered on the act's own face — as advice, never a stop.
        suggestion: Version | None = None
        try:
            _sugg_mode, _sugg_problem = read_mode(unreleased.parent)
            if not _sugg_problem:
                _sugg_entries, _sugg_problems = load_entries(
                    unreleased, _sugg_mode
                )
                if not _sugg_problems and _sugg_entries:
                    _sugg_text = (
                        _read_changelog(root / CHANGELOG_REL)
                        if (root / CHANGELOG_REL).is_file()
                        else ""
                    )
                    _sugg_base, _sugg_source = base_from(
                        git_tags(root), _sugg_text
                    )
                    suggestion = derive_version(
                        _sugg_base, _sugg_entries, _sugg_mode
                    )
        except EntryError:
            suggestion = None
        try:
            version, ships, count, section = assemble(
                root, date_str, version=named_version, dry_run=dry_run
            )
        except EntryError as exc:
            ctx.out.line(str(exc))
            return "FAIL", {"action": "assemble"}
        except OSError as exc:
            ctx.out.line(f"assemble failed: {exc}")
            return "FAIL", {"action": "assemble"}
        ctx.out.extend(section.rstrip().splitlines())
        if _repo_slug(root) is None:
            origin_url = _git_text(root, "remote", "get-url", "origin")
            if origin_url:
                # The absent compare links are stated, never
                # silent (issue #944, from #945's census): the
                # slug derivation reads a github.com origin
                # only, so any other host's changelog stands
                # with bracketed headings and no links — and
                # says so here, on the assembling run's face.
                ctx.out.line(
                    "compare links: none written — the tree's "
                    f"origin ({origin_url.strip()}) is not a "
                    "github.com remote, and compare links are a "
                    "GitHub form; the bracketed headings stand "
                    "without them."
                )
        if dry_run:
            ctx.out.line("(dry run — nothing written)")
        else:
            ctx.out.line(
                f"assembled {count} entr{'y' if count == 1 else 'ies'} into "
                f"CHANGELOG.md as {version}; entry files deleted"
            )
        ctx.out.line(f"version: {version} (named by the releaser)")
        if suggestion is not None and suggestion != version:
            ctx.out.line(
                f"suggestion: the pending pool's arithmetic proposes "
                f"{suggestion} — advice only; the release stands as named"
            )
        return "PASS", {
            "action": "assemble",
            "version": str(version),
            "ships": "yes" if ships else "no",
            "entries": count,
        }

    if action == "land":
        # The landing step (#655): its machinery lives in
        # changelogland — derivation's consumer at merge time —
        # and this branch is its surface: base ref required (the
        # assignment is only as sound as the live chain it reads),
        # steps printed as they were committed, dry run previewed.
        # Under the none posture it stands down by name (issue
        # #944): the landing reads the chain through git, and
        # there is no chain to read.
        down = git_stand_down(
            root, "The changelog landing",
            "the assignment of entry numbers from the chain at "
            "the base ref",
        )
        if down is not None:
            ctx.out.extend(down.lines)
            return down.status, {"action": "land", **down.fields}
        from .changelogland import land

        base_ref_arg = getattr(ctx.args, "base_ref", None)
        if not base_ref_arg:
            ctx.out.line(
                "land needs --base-ref <ref>: the assignment is computed "
                "from the live chain at that ref — the base the change "
                "check judges against (origin/main in the landing loop)"
            )
            return "FAIL", {"action": "land"}
        dry_run = bool(getattr(ctx.args, "dry_run", False))
        try:
            outcome = land(root, str(base_ref_arg), dry_run=dry_run)
        except EntryError as exc:
            ctx.out.line(str(exc))
            return "FAIL", {"action": "land"}
        plan = outcome.plan
        for step in plan.steps:
            verb = "assign" if step.kind == "assign" else "correct"
            ctx.out.line(f"{verb}: {step.old_name} -> {step.new_name}")
        if plan.standing:
            ctx.out.line(
                f"{plan.standing} entr"
                f"{'y' if plan.standing == 1 else 'ies'} already "
                "carrying the chain's step — no rename"
            )
        fields = {
            "action": "land",
            "base_ref": str(base_ref_arg),
            "assigned": sum(1 for s in plan.steps if s.kind == "assign"),
            "corrected": sum(1 for s in plan.steps if s.kind == "correct"),
            "standing": plan.standing,
        }
        if not plan.steps:
            ctx.out.line("nothing to land: no entry awaits a number")
            return "PASS", fields
        if outcome.dry_run:
            ctx.out.line("(dry run — nothing written)")
            return "PASS", {**fields, "committed": "no"}
        ctx.out.line(
            f"landed {len(plan.steps)} "
            f"entr{'y' if len(plan.steps) == 1 else 'ies'} as one "
            "mechanical commit; the merge proceeds"
        )
        return "PASS", {**fields, "committed": "yes"}

    # action == "check"
    try:
        diff_text = _diff_text(root, ctx)
        base_ref = getattr(ctx.args, "base_ref", None)
        if base_ref:
            # An explicitly given base ref must resolve in every
            # mode — in local mode nothing else ever looks at it.
            _require_base_ref(root, str(base_ref))
    except EntryError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"action": "check"}
    if diff_text is None:
        _derivation, mode_problem = read_mode(unreleased.parent)
        entries, problems = load_entries(unreleased, _derivation)
        if mode_problem:
            problems = [*problems, mode_problem]
        if _derivation == "labelled":
            # A landed tree is where a labelled repo's labels are
            # judged (issue #761): in flight they are provisional,
            # so the standing record answers for them here.
            problems = [*problems, *standing_label_problems(entries)]
        if _derivation == "weekly":
            # A landed tree is where a weekly repo's labels are
            # judged (issue #1994): in flight they are provisional,
            # so the standing record answers for them here.
            problems = [*problems, *standing_weekly_problems(entries)]
        for problem in problems:
            ctx.out.line(f"problem: {problem}")
        ctx.out.line(f"pending entries: {len(entries)} (all well-formed)"
                     if not problems else f"pending entries: {len(entries)}")
        return ("FAIL" if problems else "PASS"), {
            "action": "check",
            "mode": "local",
            "entries": len(entries),
        }
    try:
        cs = gather_changeset(root, diff_text, str(base_ref) if base_ref else None)
        verdict = check_changeset(cs)
    except EntryError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"action": "check"}
    if verdict.ok:
        ctx.out.line(f"change set ok ({verdict.mode})")
    if not cs.entries_required and verdict.mode == "entry":
        ctx.out.line(
            "note: this tree's changelog declaration stands "
            "entries: off — no entry is required of a change here "
            "(issue #1216)"
        )
    if verdict.migrated:
        ctx.out.line(
            f"note: {verdict.migrated} existing record(s) moved from the "
            "changelog's Unreleased section into entry files (migration, "
            "not new entries)"
        )
    if verdict.tolerated:
        ctx.out.line(
            f"note: {verdict.tolerated} pending "
            f"entr{'y is' if verdict.tolerated == 1 else 'ies are'} labelled "
            "for a later version — the next pool, which a release may "
            "leave pending (issue #152)"
        )
    if verdict.held:
        ctx.out.line(
            f"note: {verdict.held} pending "
            f"entr{'y is' if verdict.held == 1 else 'ies are'} held "
            "(ship: no) — the named release does not take them; they "
            "stand in the pool under their flag until the release "
            "they belong to takes them (issue #1212): "
            + ", ".join(verdict.held_names)
        )
    if verdict.assigned:
        ctx.out.line(
            f"note: {verdict.assigned} standing "
            f"entr{'y' if verdict.assigned == 1 else 'ies'} took the "
            "landing step's assignments — a pool assignment, judged "
            "against the planner's recomputation over the base chain "
            "(issue #857)"
        )
    for name, position in sorted(verdict.positions.items()):
        if is_working_name(name):
            ctx.out.line(
                f"{name}: versionless working entry — judged by its "
                f"position-to-be, {position}: the label the landing step "
                "assigns if the chain stands as read. The assignment is "
                "computed at landing, from the chain standing then."
            )
        else:
            ctx.out.line(
                f"{name}: provisional label — judged by its "
                f"position-to-be, {position}: the label the landing "
                "step assigns if the chain stands as read, whatever "
                "label the entry carries in flight. The assignment "
                "is computed at landing, from the chain standing then."
            )
    for problem in verdict.problems:
        ctx.out.line(f"problem: {problem}")
    for problem in cs.standing_problems:
        # The standing pool's health is a finding beside the
        # verdict, never a part of it (issue #872): the landed-tree
        # check (this command with no diff) is where it is judged.
        ctx.out.line(f"standing: {problem}")
    fields: dict = {"action": "check", "mode": verdict.mode, "derivation": cs.derivation}
    if cs.standing_problems:
        fields["standing_problems"] = len(cs.standing_problems)
    if verdict.positions:
        fields["positions"] = ",".join(
            f"{name}={position}"
            for name, position in sorted(verdict.positions.items())
        )
    if verdict.version is not None:
        fields["version"] = str(verdict.version)
    if verdict.ships is not None:
        fields["ships"] = "yes" if verdict.ships else "no"
    if verdict.tolerated:
        fields["tolerated"] = verdict.tolerated
    if verdict.held:
        fields["held"] = verdict.held
    if not cs.entries_required:
        fields["entries"] = "off"
    if verdict.assigned:
        fields["assigned"] = verdict.assigned
    return ("PASS" if verdict.ok else "FAIL"), fields
