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
not the two agree. An entry in flight rides under the
versionless working name here too (issue #2128): the change
check judges it by its derived position — the version the
pool as it will stand derives — and the pool assignment (the
#857 shape, extended to this derivation) renames the standing
versionless pool with that derived version, byte-exact,
judged by the planner's recomputation. The derived version
is the machinery's to compute, never a copy an author makes
by hand.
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
a taken one mechanically. The working name began as
sequential's form; since issue #2128 it is every mode's — a
pooled pool's entries ride under it in flight and take the
derived version at the pool assignment, so a working name
standing in a pooled pool is an entry to derive from, like
any other.
"""
from __future__ import annotations
from .entries import (
    BUMPS,  # noqa: F401
    ENTRY_RE,  # noqa: F401
    Entry,  # noqa: F401
    EntryError,  # noqa: F401
    KINDS,  # noqa: F401
    Version,  # noqa: F401
    WORKING_RE,  # noqa: F401
    apply_bump,  # noqa: F401
    is_working_name,  # noqa: F401
    largest_bump,  # noqa: F401
    parse_version,  # noqa: F401
)
from .modes import (
    DEFAULT_ENTRIES,  # noqa: F401
    DEFAULT_MODE,  # noqa: F401
    ENTRIES_NAME,  # noqa: F401
    ENTRIES_VALUES,  # noqa: F401
    MODES,  # noqa: F401
    MODE_NAME,  # noqa: F401
    parse_entries_declaration,  # noqa: F401
    parse_mode_declaration,  # noqa: F401
    read_entries_toggle,  # noqa: F401
    read_mode,  # noqa: F401
)
from .weekly import (
    EPOCH_NAME,  # noqa: F401
    parse_epoch_declaration,  # noqa: F401
    read_epoch,  # noqa: F401
    week_number,  # noqa: F401
    weekly_label,  # noqa: F401
)
from .parse import (
    declared_reset,  # noqa: F401
    declared_version,  # noqa: F401
    load_entries,  # noqa: F401
    next_version,  # noqa: F401
    parse_entry,  # noqa: F401
)
