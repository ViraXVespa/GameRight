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
  yet) — in flight a pooled entry rides under the versionless
  working name like a sequential one, judged by the derived
  version the pool as it will stand proposes, and the pool
  assignment renames the standing versionless pool with that
  version (issue #2128); **labelled**, also declared in ``changelog/mode``,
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
  chain stands as read — and prints that position. A pooled change
  set's new entry may carry the working name the same way: the
  check judges it by its derived position — the one version the
  pool as it will stand derives — and prints that version; the
  pool assignment (the assignment change-set shape, judged
  against the planner's recomputation) later renames the
  standing versionless pool with it. A labelled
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
from ..changelogpool import BUMPS, ENTRY_RE, KINDS, Entry, EntryError, Version, apply_bump, declared_reset, declared_version, is_working_name, largest_bump, load_entries, next_version, parse_entry, parse_mode_declaration, parse_version, read_entries_toggle, read_epoch, read_mode, week_number, weekly_label  # noqa: F401
from .assemble import assemble  # noqa: F401
from .banned import BannedClass  # noqa: F401
from .changeset import ChangeSet, Verdict  # noqa: F401
from .check import check_changeset, standing_label_problems  # noqa: F401
from .weeklystanding import standing_weekly_problems  # noqa: F401
from .gather import gather_changeset  # noqa: F401
from .gitread import _base_pool, _git_show, _git_show_batch, _git_text, git_tags  # noqa: F401
from .handler import _resolve_root, changelog  # noqa: F401
from .headings import CHANGELOG_REL, PYPROJECT_REL, UNRELEASED_REL, changelog_versions, unreleased_bullets  # noqa: F401
from .links import UNRELEASED_HEADING  # noqa: F401
from .render import ensure_unreleased, insert_section, render_link_block, render_section  # noqa: F401
from .reservation_verdict import reservation_verdict  # noqa: F401
from .reservations import RESERVATIONS_REL, Reservation, load_reservations  # noqa: F401
from .versionfiles import _stamp_version_files, discover_version_files, metapackage_pins, read_version_file, version_lockstep  # noqa: F401
from .expectedlabel import chain_head, expected_label  # noqa: F401
from .versions import _derivation_scope, _discover_base_ref, base_from, derive_version, parse_diff, sequential_version  # noqa: F401

from .weeklyderived import _weekly_derived_names, _weekly_landing_indices, order_by_landing  # noqa: F401
from .weeklyreform import _weekly_reform_verdict  # noqa: F401
from .weeklyrenumber import _weekly_targeted_renumber_verdict  # noqa: F401

from ..found import _gh_json  # noqa: F401  # the gh seam tests patch on this facade
