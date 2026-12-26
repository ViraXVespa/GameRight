"""The changelog scheme's pending pool: entries and derivation.

The foundation ``gameright.core.changelog`` builds on, split out
so the change-set machinery stays within its size baseline: what
an entry file is, the version arithmetic, and what a pending
pool derives as.

Derivation has three modes (Vira's ruling, 2026-12-11 — #390;
the third shape is issue #761's).
**Sequential** (the default): each entry names the chain's next
step — the pending chain's end raised by its own bump — so a
pool reads as a sequence (0.3.0, 0.3.1, 0.3.2…) and the chain's
end is the version the pool's arithmetic proposes; the increment
rides in the PR, so no bot commit follows a merge. A release
takes the version its releaser names at assemble (the Author's
ruling, 2026-12-18 — issue #1192): the modes govern entry
naming and the ``next`` suggestion, and neither names a release.
**Pooled** (a per-repo opt-in): every entry names the one
version the pool expects — the base raised by the largest
pending bump; the expectation is the suggestion's arithmetic,
and the release takes the releaser's named version whether or
not the two agree.
**Labelled** (a per-repo opt-in): the repo's standing convention
names every entry for a version label — its pool is the standing
record of the version line itself, each entry's label its own
landing position — but the label is the machinery's assignment,
not the author's claim: in flight an entry's label is provisional
(or it carries the sequential working name), the change check
judges it by its position-to-be, and the landing step assigns
the true label from the standing chain when the entry lands.
What a labelled pool derives as is its chain's end, as a
sequential pool's is; what differs is where a label is judged —
never in flight, and on a landed tree against the chain the
standing entries themselves form.
**Weekly** (a per-repo opt-in; the Author's ruling, 2026-12-25
— issue #1994): an entry's label reads the calendar, not the
bump chain — ``0.<week>.<count>``, the second number the week,
incrementing weekly, the third the count of landings within
that week. Week 1 is the seven-day span beginning on the
repo's declared epoch (``changelog/epoch`` — see below); an
entry landing in week *w* takes the count one past the highest
standing in that week, read from the live chain at landing as
the sequential assignment is. In flight an entry claims no
number, as under labelled; on a landed tree the standing labels
are judged against the scheme itself — each week's counts
contiguous from 1, no gap, no duplicate. Bumps stay declared
on entries (they speak at assembly, as the record of what each
change was); under this mode they never move a label. What a
weekly pool derives as is its chain's end, as a sequential
pool's is.

The mode is declared in ``changelog/mode`` beside the changelog
(one ``mode: pooled`` line); no declaration means sequential. An
unreadable declaration is a problem to name, never a silent fall
back. Migration keeps existing pools' names (the chain starts
from a pooled pool's derived version — see ``chain_head``).

The scheme's other per-repo declaration stands beside it:
``changelog/entries`` (issue #1216) records whether the tree
requires an entry of every change — ``entries: on``, the standing
form, or ``entries: off``, the recorded choice of a tree whose
changes carry no entries, under which the change check idles its
entry requirement. No declaration means on, so a tree stands in
the standing form until it records the other choice. The file is
its own (never a second line in ``changelog/mode``, which every
standing reader of the scheme reads whole); the grammar and the
discipline are the mode declaration's — an unreadable declaration
is a problem to name, never a silent fall back to either state.

A derivation reads one pool, and a pool read from one tree
cannot see entries standing on other in-flight branches: under
the sequential mode those entries renumber the chain when they
land, so a label derived from a stale pool is wrong by
construction (issue #564). The surfaces that derive therefore
name the pool they read: ``next`` and the change check anchor
to a base ref's pool with ``--base-ref`` — the base the check
judges a change set against — and every derivation states its
scope where it prints its answer.

The sequential label is an auto-increment assignment only
(the Author's ruling, 2026-12-14 — issue #655): the number is
the machinery's to give at landing, not a claim an authoring
desk makes. A sequential entry in flight therefore carries a
**versionless working name**, ``next-<slug>.md`` — its bump and
prose under no number at all — and the landing step
(``gameright.core.changelogland``) assigns the chain's next
number from the live chain at the moment the entry lands.
Authoring never claims a number, so there is never anything
to collide. Names already claimed are the transition's: the
landing step verifies them against the live chain and corrects
a taken one mechanically. The working name is sequential's
form; a pooled pool's entries name the derived version, so a
working name standing in a pooled pool is a problem to name,
never an entry to derive from.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

BUMPS = ("patch", "minor", "major")  # in rising order of weight
_BUMP_WEIGHT = {name: i for i, name in enumerate(BUMPS)}

# The Keep-a-Changelog categories an entry's ``kind:`` header
# declares — exactly the six the assembled file groups under
# (issue #850, audit R5). The header value is the lowercase
# name; the assembled section heads each group with the
# capitalized form.
KINDS = ("added", "changed", "deprecated", "removed", "fixed", "security")

ENTRY_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)-([a-z0-9]+(?:-[a-z0-9]+)*)\.md$")
WORKING_RE = re.compile(r"^next-([a-z0-9]+(?:-[a-z0-9]+)*)\.md$")
_VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")


def is_working_name(name: str) -> bool:
    """True when a filename is a versionless working name
    (``next-<slug>.md``): an entry in flight whose chain number
    the landing step has not yet assigned (#655)."""
    return WORKING_RE.match(name) is not None

class EntryError(ValueError):
    """An entry file (or the pending pool) is malformed."""


@dataclass(frozen=True)
class Version:
    major: int
    minor: int
    patch: int

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"


@dataclass(frozen=True)
class Entry:
    """One parsed entry file."""

    name: str  # filename, e.g. "0.2.0-context-command.md"
    label: Version | None  # the version in the filename — a label, not a
    # promise; None under a versionless working name, whose number the
    # landing step assigns (#655)
    slug: str
    bump: str  # major | minor | patch — the compatibility the change
    # declares: major = breaking, minor = additive, patch = fix (#851)
    ship: bool
    summary: str
    reset: Version | None = None  # declared version-line restart target
    kind: str | None = None  # the entry's Keep-a-Changelog category
    # (added | changed | deprecated | removed | fixed | security);
    # None only for an entry read under the category's migration
    # tolerance — see parse_entry

    @property
    def unlabelled(self) -> bool:
        """True when the entry carries no chain number: it stands
        under a versionless working name, awaiting the landing
        step's assignment."""
        return self.label is None


def parse_version(text: str) -> Version:
    match = _VERSION_RE.match(text.strip())
    if not match:
        raise EntryError(f"not a version: {text!r}")
    return Version(*(int(part) for part in match.groups()))


def apply_bump(version: Version, bump: str) -> Version:
    """Raise a version by one declared bump.

    A bump declares compatibility (issue #851, audit R6): major
    is a breaking change, minor an additive one, patch a fix.
    At 1.0 and beyond the deriver applies SemVer's arithmetic
    outright. Below 1.0 it applies SemVer §4's reading: the
    0.x line carries no stable-API contract, so the leftmost
    non-zero position carries the significance a major bump
    carries later — on a 0.y.z line a breaking or additive
    declaration steps the minor position, and on a 0.0.z line
    every declaration steps the patch position.
    """
    if bump not in BUMPS:
        raise EntryError(f"unknown bump {bump!r}; expected one of {BUMPS}")
    if version.major == 0:
        if version.minor == 0:
            return Version(0, 0, version.patch + 1)
        if bump == "patch":
            return Version(0, version.minor, version.patch + 1)
        return Version(0, version.minor + 1, 0)
    if bump == "major":
        return Version(version.major + 1, 0, 0)
    if bump == "minor":
        return Version(version.major, version.minor + 1, 0)
    return Version(version.major, version.minor, version.patch + 1)


def largest_bump(bumps: list[str]) -> str | None:
    if not bumps:
        return None
    return max(bumps, key=lambda b: _BUMP_WEIGHT[b])


def parse_entry(name: str, text: str, *, require_kind: bool = True) -> Entry:
    """Parse one entry file's contents. Raises EntryError if malformed.

    Format: ``key: value`` header lines (``bump``, ``ship`` and
    ``kind`` required; ``reset`` optional), a blank line, then the
    plain-words summary. ``kind`` is the entry's Keep-a-Changelog
    category (issue #850): the assembled file groups under it, so
    an entry that declares none cannot be assembled honestly.
    The one tolerance is the migration's: a reader judging a
    standing record written before the category existed (the
    base side of a change check, a landed pool's labels) passes
    ``require_kind=False`` and gets the entry with ``kind``
    None — the absence is named where the record is judged as
    a pool (see load_entries), never silently filled in.
    """
    match = ENTRY_RE.match(name)
    if match:
        label: Version | None = Version(*(int(part) for part in match.groups()[:3]))
        slug = match.group(4)
    else:
        working = WORKING_RE.match(name)
        if not working:
            raise EntryError(
                f"{name}: filename must be M.m.p-<slug>.md "
                "(e.g. 0.2.0-my-change.md), or the versionless working "
                "name next-<slug>.md an entry in flight carries until "
                "the landing step assigns its number"
            )
        label = None
        slug = working.group(1)
    lines = text.splitlines()
    header: dict[str, str] = {}
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            break
        key, sep, value = line.partition(":")
        if not sep or key.strip() not in ("bump", "ship", "reset", "kind"):
            break
        header[key.strip()] = value.strip()
        index += 1
    summary = "\n".join(lines[index:]).strip()
    bump = header.get("bump", "")
    if bump not in BUMPS:
        raise EntryError(f"{name}: header needs 'bump: major|minor|patch'")
    ship_raw = header.get("ship", "")
    if ship_raw not in ("yes", "no"):
        raise EntryError(f"{name}: header needs 'ship: yes|no'")
    kind = header.get("kind", "")
    if kind not in KINDS:
        if kind or require_kind:
            raise EntryError(
                f"{name}: header needs 'kind: added|changed|deprecated|"
                "removed|fixed|security' — the entry's Keep-a-Changelog "
                "category, the group its summary stands under in the "
                "assembled file. Entries written before the category "
                "existed gain one by classification: read the summary, "
                "name the kind of change it records, add the line"
            )
        kind = None
    reset = None
    if "reset" in header:
        try:
            reset = parse_version(header["reset"])
        except EntryError:
            raise EntryError(
                f"{name}: header 'reset' must be a version (e.g. reset: 0.1.0)"
            ) from None
    if not summary:
        raise EntryError(f"{name}: summary is empty")
    return Entry(
        name=name,
        label=label,
        slug=slug,
        bump=bump,
        ship=ship_raw == "yes",
        summary=summary,
        reset=reset,
        kind=kind,
    )


def load_entries(
    unreleased: Path, mode: str = "sequential", *, require_kind: bool = True
) -> tuple[list[Entry], list[str]]:
    """Parse every entry file in the unreleased folder.

    Returns (entries, problems): files that are not entries (README,
    .gitkeep) are skipped; files that look like entries but do not parse
    come back as problem strings, never an exception. A versionless
    working name is an entry only under the sequential, labelled
    and weekly modes — the default, declared above the mode section because this
    signature is evaluated before it; in a pooled pool, whose entries
    name the derived version, a working name comes back as a problem
    instead.

    ``require_kind`` is the category's migration tolerance (issue
    #850): a pool read to be judged or assembled requires every
    entry's ``kind:``; a pool read as a standing record (a base
    ref's pool, a landed pool's labels) tolerates the absence —
    the entry parses with ``kind`` None, and the absence is
    named by the surfaces that judge standing records
    (``standing_label_problems``) and refused by the ones that
    would render from the pool (assemble), never silently
    filled in.
    """
    entries: list[Entry] = []
    problems: list[str] = []
    if not unreleased.is_dir():
        return entries, problems
    for path in sorted(unreleased.iterdir()):
        if path.suffix != ".md" or path.name == "README.md":
            continue
        try:
            entry = parse_entry(
                path.name,
                path.read_text(encoding="utf-8"),
                require_kind=require_kind,
            )
        except EntryError as exc:
            problems.append(str(exc))
            continue
        except UnicodeDecodeError as exc:
            problems.append(f"{path.name}: not readable as UTF-8 ({exc})")
            continue
        except OSError as exc:
            problems.append(f"{path.name}: unreadable ({exc})")
            continue
        if entry.unlabelled and mode == "pooled":
            problems.append(
                f"{entry.name}: a versionless working name in a pooled "
                "pool — pooled entries name the derived version; the "
                "working name is the sequential mode's form, whose "
                "number the landing step assigns"
            )
            continue
        entries.append(entry)
    return entries, problems
def declared_version(entry: Entry) -> Version | None:
    """The version one entry declares for itself: its ``reset:``
    target when it carries one — a declaration wins outright, as
    it does in derivation — else the version its filename labels
    it for. A versionless working entry declares none (None): its
    number is the landing step's to assign, so no release's scope
    can be read off it. The release check scopes a release's
    leftover entries by this declaration (issue #152)."""
    return entry.reset if entry.reset is not None else entry.label


def declared_reset(entries: list[Entry]) -> Version | None:
    """The version-line restart target declared by a pool, if any.

    An entry carrying a ``reset: M.m.p`` header declares that its
    release restarts the version line at exactly that version instead
    of deriving one. Every declaration in the pool must agree.
    """
    targets = {entry.reset for entry in entries if entry.reset is not None}
    if len(targets) > 1:
        raise EntryError(
            "conflicting reset declarations: "
            + ", ".join(sorted(str(target) for target in targets))
        )
    return targets.pop() if targets else None


def next_version(base: Version, entries: list[Entry]) -> Version | None:
    """The version a pool releases as; None when nothing pends.

    A declared reset wins outright; otherwise the base raised by the
    largest pending bump.
    """
    bump = largest_bump([entry.bump for entry in entries])
    if bump is None:
        return None
    reset = declared_reset(entries)
    if reset is not None:
        return reset
    return apply_bump(base, bump)


# --- derivation modes -------------------------------------------------

MODES = ("sequential", "pooled", "labelled", "weekly")
DEFAULT_MODE = "sequential"
MODE_NAME = "mode"  # the declaration file, in the changelog folder
_MODE_SHAPE = (
    "'mode: sequential', 'mode: pooled', 'mode: labelled' "
    "or 'mode: weekly'"
)


def parse_mode_declaration(text: str) -> str:
    """The mode a ``changelog/mode`` declaration names.

    ``key: value`` lines in the entry-header shape: blank lines
    and ``#`` comments are free, exactly one line declares
    ``mode``. Anything else raises EntryError — an unreadable
    declaration refuses plainly, never derives as the default.
    """
    declared: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep or key.strip() != "mode":
            raise EntryError(
                f"changelog/mode: cannot read the line {line!r} — the "
                f"file holds one declaration line, one of {_MODE_SHAPE}"
            )
        if declared is not None:
            raise EntryError("changelog/mode declares the mode twice")
        declared = value.strip()
    if declared is None:
        raise EntryError(
            f"changelog/mode declares no mode: it must hold {_MODE_SHAPE}"
        )
    if declared not in MODES:
        raise EntryError(
            f"changelog/mode: mode must be one of {_MODE_SHAPE}, "
            f"not {declared!r}"
        )
    return declared


def read_mode(changelog_dir: Path) -> tuple[str, str | None]:
    """The derivation mode a changelog folder declares, as
    (mode, problem): no declaration file means the default, no
    problem; a file present but unreadable or malformed comes
    back as a problem string, so callers surface it instead of
    deriving silently."""
    path = changelog_dir / MODE_NAME
    if not path.is_file():
        return DEFAULT_MODE, None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return DEFAULT_MODE, f"changelog/mode is not readable: {exc}"
    try:
        return parse_mode_declaration(text), None
    except EntryError as exc:
        return DEFAULT_MODE, str(exc)


# --- the weekly epoch (issue #1994) -------------------------------------

EPOCH_NAME = "epoch"  # the declaration file, in the changelog folder
_EPOCH_SHAPE = "'epoch: YYYY-MM-DD'"


def parse_epoch_declaration(text: str) -> date:
    """The epoch a ``changelog/epoch`` declaration names, in the
    mode declaration's grammar: ``key: value`` lines, blank lines
    and ``#`` comments free, exactly one line declaring ``epoch``,
    its value an ISO calendar date — the first day of week 1 in
    a weekly pool. Anything else raises EntryError — an unreadable
    declaration refuses plainly, never derives from a default."""
    declared: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep or key.strip() != "epoch":
            raise EntryError(
                f"changelog/epoch: cannot read the line {line!r} — "
                f"the file holds one declaration line, {_EPOCH_SHAPE}"
            )
        if declared is not None:
            raise EntryError("changelog/epoch declares the epoch twice")
        declared = value.strip()
    if declared is None:
        raise EntryError(
            f"changelog/epoch declares no epoch: it must hold "
            f"{_EPOCH_SHAPE}"
        )
    try:
        return date.fromisoformat(declared)
    except ValueError:
        raise EntryError(
            f"changelog/epoch: the epoch must be a calendar date "
            f"({_EPOCH_SHAPE}), not {declared!r}"
        ) from None


def read_epoch(changelog_dir: Path) -> tuple[date | None, str | None]:
    """The epoch a changelog folder declares, as (epoch, problem).

    Only the weekly mode reads it, and the weekly scheme has no
    epoch to fall back to: no declaration file, or one present
    but unreadable or malformed, comes back as a problem string,
    so callers surface it instead of deriving silently."""
    path = changelog_dir / EPOCH_NAME
    if not path.is_file():
        return None, (
            "changelog/epoch declares no epoch: the weekly mode "
            f"reads its week 1 from {_EPOCH_SHAPE} in that file, "
            "and there is no default to derive from"
        )
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return None, f"changelog/epoch is not readable: {exc}"
    try:
        return parse_epoch_declaration(text), None
    except EntryError as exc:
        return None, str(exc)


def week_number(epoch: date, day: date) -> int:
    """The weekly scheme's week containing ``day``: week 1 is the
    seven-day span beginning on the epoch, each later week the
    next span. A day before the epoch stands outside the scheme
    and raises EntryError — the scheme names no week for it."""
    delta = (day - epoch).days
    if delta < 0:
        raise EntryError(
            f"{day} stands before the weekly epoch {epoch} — the "
            "scheme names no week for a landing before its week 1"
        )
    return delta // 7 + 1


def weekly_label(epoch: date, day: date, pending: list[Entry]) -> Version:
    """The label a landing on ``day`` takes in a weekly pool:
    ``0.<week>.<count>``, the count one past the highest count
    standing in that week among ``pending`` (the chain as it
    stands when the entry lands), 1 when the week stands empty.
    Only scheme labels count — a standing label outside the
    scheme (a non-zero major) is the standing judgement's to
    name, never the assignment's to build on."""
    week = week_number(epoch, day)
    counts = [
        entry.label.patch
        for entry in pending
        if entry.label is not None
        and entry.label.major == 0
        and entry.label.minor == week
    ]
    return Version(0, week, max(counts, default=0) + 1)


# --- the entries requirement (issue #1216) ------------------------------

ENTRIES_NAME = "entries"  # the declaration file, in the changelog folder
ENTRIES_VALUES = ("on", "off")
DEFAULT_ENTRIES = "on"
_ENTRIES_SHAPE = "'entries: on' or 'entries: off'"


def parse_entries_declaration(text: str) -> str:
    """The entries requirement a ``changelog/entries`` declaration
    names, in the mode declaration's grammar: ``key: value`` lines,
    blank lines and ``#`` comments free, exactly one line declaring
    ``entries``. Anything else raises EntryError — an unreadable
    declaration refuses plainly, never idles or enforces silently."""
    declared: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep or key.strip() != "entries":
            raise EntryError(
                f"changelog/entries: cannot read the line {line!r} — the "
                f"file holds one declaration line, {_ENTRIES_SHAPE}"
            )
        if declared is not None:
            raise EntryError("changelog/entries declares the requirement twice")
        declared = value.strip()
    if declared is None:
        raise EntryError(
            f"changelog/entries declares no requirement: it must hold "
            f"{_ENTRIES_SHAPE}"
        )
    if declared not in ENTRIES_VALUES:
        raise EntryError(
            f"changelog/entries: the requirement must be 'on' or "
            f"'off', not {declared!r}"
        )
    return declared


def read_entries_toggle(changelog_dir: Path) -> tuple[bool, str | None]:
    """Whether the changelog folder's declaration requires an
    entry of every change, as (required, problem): no declaration
    file means required, no problem — the standing form is the
    default a tree stands in until it records the other choice;
    a file present but unreadable or malformed comes back as a
    problem string with the requirement standing, so callers
    surface it instead of idling the gate on a broken read."""
    path = changelog_dir / ENTRIES_NAME
    if not path.is_file():
        return True, None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return True, f"changelog/entries is not readable: {exc}"
    try:
        return parse_entries_declaration(text) == DEFAULT_ENTRIES, None
    except EntryError as exc:
        return True, str(exc)
