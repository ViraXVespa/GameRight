from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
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
from .headings import UNRELEASED_REL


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
    base_landing: dict[str, int] = field(default_factory=dict)  # under
    # the weekly mode, each datable base entry's landing position
    # (see _weekly_landing_indices): the first-parent commit index
    # of its landing, gathered with base_derived — an entry the
    # history cannot date is absent, which the derived map alone
    # cannot state (a dated entry standing at its derived position
    # reads the same there)
    head_contains_base: bool = False  # whether HEAD contains the
    # base ref's tip (see _base_is_ancestor): the landing head's
    # mark, gathered with the base side when a base ref stands —
    # the one head whose carried weekly label the judge reads by
    # recomputation (GR #2306); False without a base ref, where
    # no landing head can stand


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
    assigned_note: str | None = None  # the assigning shape's own
    # account of its judgement, when it is not the pool
    # assignment's (issue #2069): the handler prints it in place
    # of the assignment note, so a verdict never wears another
    # shape's story


def _is_entry_path(path: str) -> bool:
    return path.startswith(UNRELEASED_REL + "/") and path.endswith(".md")


def _own_problem(problem: str, own_names) -> bool:
    return any(problem.startswith(f"{name}:") for name in own_names)
