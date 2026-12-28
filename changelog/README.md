# Changelog mechanics

This repo uses the changelog scheme settled for the game repos
(`protocol/changelog-mechanics.md` in WhatDwellsBelow), on its own
independent semver. This file is the working summary; the tooling is
`gameright doc changelog`.

## Entries

Every change — code, docs, CI, anything; there are no exempt changes —
adds exactly **one entry file** to `changelog/unreleased/`, in the same
PR as the change:

- **Filename:** under the pooled mode, `M.m.p-<slug>.md`, where
  `M.m.p` is the version the entry is expected to release as,
  read off the pool when the PR is written (see "Derivation
  modes" below), and `<slug>` is a short distinguishing phrase.
  The name is a label, not a promise: the release takes the
  version its releaser names when it is cut (see "Releases"
  below), whether or not the pool's labels expected it. Under
  the sequential mode the entry
  carries the **versionless working name** `next-<slug>.md`: a
  sequential number is an auto-increment assignment only, given
  by the landing step when the change lands (see "Landing a
  change" below), never claimed when the entry is written — so
  two entries in flight have no number to collide over.
- **Format:** three header lines, a blank line, then a plain-words
  summary of the change:

  ```
  bump: minor
  ship: yes
  kind: added

  What changed, in plain words.
  ```

- **bump** is `major`, `minor`, or `patch` — the compatibility the
  change declares (see "Choosing a bump" below).
- **kind** is the entry's Keep a Changelog category — `added`,
  `changed`, `deprecated`, `removed`, `fixed`, or `security` —
  the group its summary stands under in the assembled file
  (issue #850). An entry without one cannot be assembled: the
  tooling names it wherever a pool is judged or a standing record
  is read. Entries written before the category existed gain one
  by classification — read the summary, name the kind of change
  it records, add the line; that classification pass is the
  category's whole migration.
- **reset** (optional, rare) declares a version-line restart: an entry
  carrying `reset: M.m.p` is the pool-carried declaration of the
  restart's name — the releaser names exactly that version when the
  release is assembled, and the two must agree. It exists for renames and new lineages —
  GameRight's 0.1.0 restart on the 2026-12-07 rename is the first
  use — and every reset declaration in a release must agree. A restart
  section may reuse a version number that already heads a section of
  the superseded lineage's record lower in `CHANGELOG.md`; the new
  section sits above it, and the restart entry's summary says why.
  The release check honors a declaration among the entries pending at
  the base; a restart whose entry was created and consumed by the
  release change itself (the GameRight case) is recognized by its
  shape — a new top version below the base, which no bump can
  produce — and validated for internal consistency (top heading equal
  to the stamped package version, the whole pending pool consumed).
- **Choosing a bump:** a bump declares the change's compatibility
  (issue #851): `major` for a breaking change, `minor` for an
  additive one (new capability, nothing existing changed in a way
  a consumer must answer), `patch` for a fix — a repair, a docs
  correction, an internal change with no consumer-facing surface.
  The suggestion's arithmetic applies SemVer's rules to the
  declarations: at 1.0 and beyond the
  declared bump steps its own position; below 1.0 it applies
  SemVer §4's reading — the 0.x line carries no stable-API
  contract, so the leftmost non-zero position carries the
  significance: on a 0.y.z line a breaking or additive declaration
  steps the minor position, and on a 0.0.z line every declaration
  steps the patch position. In a pooled repo the suggestion
  takes the largest pending bump; in a sequential repo each bump
  steps the chain once, from wherever it stands — the declaration
  is a compatibility claim either way, made per change, not a
  calendar habit, and it informs the releaser's name without
  ever being it.
- **ship** says whether the change affects the tools' behavior for the
  game repos that consume them: `ship: yes` for tool behavior,
  `ship: no` for repo-internal changes (docs, CI, release machinery).
  It never affects the version; it only decides what a release *does*
  (see below).

One bridge exists for the adoption itself: while a base tree still
keeps pending changes as bullets in a legacy `## Unreleased` section
of `CHANGELOG.md`, an added entry whose summary is one of those
bullets is recognized as that record *moving* into an entry file, not
as a new change's entry. Once the section is gone, the bridge can
never fire again.

## Derivation modes

How a pool of entries is named — and what the pool's arithmetic
proposes as the next version — is a per-repo choice, with
a default that needs no configuring. The modes govern entry
names and the suggestion; a release takes the version its
releaser names (see "The version is named, not derived" below).

- **Sequential (the default).** Each entry names the chain's next
  step: the pending chain's end, raised by that entry's own bump.
  A pool reads as a sequence — `0.3.0`, `0.3.1`, `0.3.2` — and the
  chain's end is the suggestion. The number is assigned at landing,
  not claimed at authoring: an entry in flight carries the
  versionless working name `next-<slug>.md`, and the landing step
  (see "Landing a change") gives it the chain's next number from
  the live chain at the moment it lands. The change check judges
  a working entry by its position-to-be — the step it will be
  assigned if the chain stands as read — and judges a claimed
  name (the transition's form, for entries written before the
  working name) against the chain outright: a claimed name that
  is not the next step is refused, with the expected name stated.
- **Pooled (opt-in).** Every entry names the one version the pool
  expects — the base raised by the largest pending bump — which
  is also the suggestion. For repos that would rather the pool
  read as a single target version.

A repo opts into pooled with a declaration file, `changelog/mode`,
beside the changelog it governs, holding one line:

```
mode: pooled
```

**This repo declares pooled** (issue #391, per Vira's ruling that
GameRight itself is the pooled case): its release cadence is
deliberate pools cut as single releases, so its entries name the
one expected version — the current pool's labels read uniformly
as the 0.3.5 line, a label the release's stated name may or may
not take.

No file means sequential. A declaration that cannot be read is
reported as a problem wherever the mode is consulted — it never
quietly falls back to the default, because a switch that an
accidental edit could flip would change versions without anyone
deciding it.

Switching modes renames nothing: entry names are labels and a
release assembles by contents. A pool written under pooled
has every label naming its one expected version, so a
repo that starts chaining sequentially chains from that version —
the first sequential entry raises it by its bump, and later
entries chain from there.

### The entries requirement

A second declaration file stands beside the mode's, in the same
folder and the same grammar: `changelog/entries` records whether
the scheme requires an entry of every change in this repo
(issue #1216):

```
entries: on
```

`on` is the standing form — a change set without its entry is
refused, as above. `off` is a tree's recorded choice that its
changes carry no entries: the change check reads the declaration
at run time and idles its entry requirement there — no entry is
required, and none of entry mode's own refusals (the missing
entry, the count, the label judgments) is raised. The toggle
governs that requirement only: the fragment grammar and the
assembly are untouched, the local landed-tree check judges the
tree as it always has, and a deliberate changelog act — a
release, a pool assignment — judges as itself in either state.
No file means `on`: every existing tree keeps today's behavior
until it records the other choice. A declaration that cannot be
read is a problem wherever the requirement is consulted — never
a silent fall back to either state, for the same reason as the
mode's.

## The version is named, not derived

The releaser names the version (Vira's ruling, 2026-12-18 —
issue #1192): when a release is assembled, the version is stated
as the assemble command's input (`doc changelog assemble
--version M.m.p`), and no step of the procedure computes it from
the pooled fragments. The fragments only feed the changelog —
their bumps inform the name the way the demo's line moved, by
the releaser's judgment: patches landing as they came, a minor
step when the line moved, the one big step chosen at the moment
the thing changes state, never computed.

One name the releaser may not take while its reservation stands:
a version declared in `changelog/reservations` (issue #1327) —
the version, the reason, the board conditions that lift it, and
the issue a lift by the Author's word stands on, in the grammar
`gameright.core.changelog` states. Assembling under a reserved
version reads the conditions' state from the board in the act
and refuses while they stand unmet, naming each; the Author's
word lifts it as the line `Reservation-Lift: M.m.p` in a comment
by the repo's owner on the reservation's lift issue. This repo's
standing reservation is 0.4.0, for the Grok Build handover
(issue #820's conditions). The pool's arithmetic
still runs in one place, as advice: `doc changelog next` prints
the suggested next version, computed from the newest version
heading in `CHANGELOG.md` — the reviewed, ordered record of
releases; the `v*` tags are placed from it, and are the fallback
only while the changelog has no version heading yet — under the
repo's derivation mode. The suggestion names nothing and gates
nothing: a release cut under a different name proceeds, and the
assemble run states the suggestion on its face, as advice, when
the two differ. No tooling writes the current version into the
tree between releases. Until the
GameRight restart the largest `v*` tag was the base; a restart
leaves the old lineage's tags in the tag set, so the largest tag
is no longer the current line and the changelog record governs.

The headings the reading surfaces recognize are the common shapes —
`## 1.2.3`, `## v1.2.3`, `## [1.2.3]`, `## [v1.2.3]` — read as
written, never rewritten. A heading that looks like a version but
parses as none makes the commands refuse, naming it: the tag fallback
serves a changelog with no version headings, never one whose
headings it cannot read.

```
PYTHONPATH=src:packages/gameright-core/src python3 -m gameright doc changelog next
```

A suggestion reads one pool, and says which. Run `next` with
`--base-ref origin/main` (after fetching) to read the suggestion against that
ref's pool — the same base the change check below judges a PR
against — instead of this tree's pool alone; the answer names
the pool it read either way, in its lines and its result. No
reading can see entries standing on other unmerged branches:
in a sequential repo they move the chain a number is assigned
from when they land — which is why the number is assigned at
landing, from the live chain, and not claimed when the entry is
written. A claimed label read before a concurrent entry lands
can still be renumbered by it; the landing step corrects that
mechanically, so the renumber is never discovered per PR.

## Checking a change

CI runs the check on every PR; run it locally the same way:

```
git diff --name-status origin/main...HEAD > /tmp/change.diff
PYTHONPATH=src:packages/gameright-core/src python3 -m gameright doc changelog check \
    --diff /tmp/change.diff --base-ref origin/main
```

A change set fails if it adds no entry, adds more than one, or adds a
malformed one (missing bump, missing `ship`, missing or unknown
`kind`, empty summary, or a
filename that collides with an entry already pending). The
one-entry rule counts the change's own entries — the file it
adds, and corrections that change what a standing entry declares
or says; a correction verified against the base read to change
neither (a format migration's classification pass, which only
completes a header) is not the change's entry and rides beside
it, however many standing entries the migration touches — and, in a
sequential repo, if a new entry's claimed filename is not the chain's
next step; the failure states the expected filename. A sequential
entry under its versionless working name claims no step, so the
check judges it by its position-to-be and prints that position
instead.

**Witnessing a change to the judge.** The check's verdict depends
on the gather — the diff, the base ref's pool, the working tree's
pool — as much as on the check itself, so a change that touches
the gather (`gather_changeset`, the base pool read), the entry
parse rules (`parse_entry`, `load_entries`), or the check
(`check_changeset` and its shape judges) carries gather-level
witnesses for the shapes it moves: a real git repo, the shape
landed on a branch, the verdict read from `gather_changeset` +
`check_changeset` over the branch diff — never a hand-built
change set alone (issue #874; the seam where #860 and #859
landed without meeting, and their interaction shipped unseen as
#861 and #863). The witnesses stand in
`test_changelog_gather_witnesses.py` (the entry, release, and
correction shapes) and `test_changelog_landing.py` (the
assignment shape). A change that alters the parse rules
additionally runs the standing-pool shapes written under the
previous rules — the corpus the new strictness meets at its
first consumer read — which stand in the witnesses'
previous-rules corpus; a verdict there that moves is a decision
made in the open, in the change that moves it, never a surprise
in a consumer's CI.

The same check
runs as an **audit on pushes to main that did not arrive through a
PR**: a push whose changes arrive without their entry fails CI on main
and opens a tracking issue naming the push; a follow-up PR adding the
entry is the remedy. A push whose head commit is a PR merge commit
skips the audit — the PR check above already ran the same check over
that change set as the merge gate.

## Landing a change

In a sequential repo, the number is assigned when a change lands.
The landing step runs on the branch's clean checkout, just before
the merge:

```
gameright doc changelog land --base-ref origin/main
```

It reads the live chain from the base ref — the same base the
change check judges against — and, for each of the branch's own
entries, assigns a versionless working entry the chain's next
number, or corrects a claimed name the chain's movement has
taken. The renames are committed as one mechanical commit (an
entry filename is a unique-claim token with no content, so a
correction touches nothing but the name; the entry's prose and
bump are byte-identical after it), the step first re-judging its
own plan with the change check's naming verdict — then the merge
proceeds. `--dry-run` previews the assignments and writes
nothing. Landing is sequential's machinery: a pooled repo's
names cannot collide, so the step refuses there, naming why.

The step's second form runs as the **merge act**, on the merged
tree:

```
gameright doc changelog land --merged
```

It reads the merged chain from the tree itself — no base ref
stands with it, because the merged tree is the base — and assigns
every versionless entry standing in the merged pool its number,
in the pool's order, as one mechanical commit. This is the
weekly derivation's only landing form: a branch-side weekly
assignment reads a base that can move between the assignment and
the merge, and the count it took can be taken again by a landing
that slips in between, so the branch step refuses under the
weekly derivation and the assignment stands at the merge, where
no landing can slip between it and the merge. The change check
judges a weekly entry's form only, never its number; the merge
act performs the assignment and only the assignment.
The one head where the check does judge a weekly number is the
**landing head** (GR #2306): a head containing the base ref's
tip, where the merge act has already performed the assignment
on the head's own tree — the form a work change merged up to
its base and landed in its own course takes. There the carried
label is judged by recomputation, the pool assignment's own
standard: the landing planner re-run over the base chain must
produce exactly that label for the entry, its prose and bump
the working entry's own. A label the base chain's movement has
overtaken is refused with the expected assignment named — the
cure is the entry returned to its working name and the act
re-run on the landing head's tree. On every other head a
carried number keeps the standing refusal: an allocation made
in-branch against a moving base.
An entry that reaches the merged pool still versionless was
merged without its landing step; the release machinery names it
rather than releasing it under no number. Such a pool is numbered
afterwards by a **pool assignment**: an assignment-only change
set whose whole content is the renames of the standing working
entries to the numbers the planner computes over the merge-base's
chain. The change check judges that shape by recomputation — it
re-runs the planner over the base chain and requires the diff to
be that assignment whole, each entry's bytes unchanged, no other
file touched, CHANGELOG.md unchanged — and any deviation falls
back to the standing refusals. A stale-base assignment is refused
the same way and cured by re-running the planner on the moved
base, confined to an assignment-only PR.

Two correction renames stand beside the assignment, each the
cure for a standing record no other route could carry. A **pool
correction** is the assignment's form extended to the pooled
standing entries the derivation had not computed — an entry
standing under a hand-set label, or a copy of the derivation the
pool has since moved past: the correction renames every such
entry, with the versionless subjects, to the one derived
version, judged by the same recomputation, whole or none. And a
**standing-label correction** is the one rename the standing
judge itself prescribes for a hand-carried label in a labelled
or sequential pool — the entry renamed to the step the chain
makes it, the rename its whole content, its prose and bump
byte-identical — judged against the standing judge's own
prescription recomputed over the base pool.

## Releases

Cutting a release is a deliberate PR, assembled with the tool
under the version the releaser names:

```
PYTHONPATH=src:packages/gameright-core/src python3 -m gameright doc changelog assemble --version M.m.p
```

Assemble takes the named version as its input — no name, no
assembly — writes the pending entries into
`CHANGELOG.md` under a `## [M.m.p] - YYYY-MM-DD` heading for
exactly that name — the
assembled file stands in Keep a Changelog form (issue #850): a
`## [Unreleased]` section heads it (empty between releases; the
pending entries live in their files), each release's entries stand
grouped under their `kind` categories, and a compare-link block at
the file's foot defines every heading's link against the tree's
own origin remote — then stamps that
version into every version file in the tree — discovered, not listed:
the root and `packages/*/` pyprojects, and every `__init__.py` that
assigns `__version__` — and deletes the entry files. All of that rides in
the release PR, reviewed like any other change — the version enters
the tree *with* the release, never in a bot commit after it. The
release check judges the name's internal consistency — the
heading and the package stamps agree, the name is new to the
record — and never its agreement with the pool's arithmetic.

The release check scopes its pending-entries requirement to the
release's own version (issue #152): a release may leave pending
entries labelled for a later version — the labelled next pool,
which typically lands while the release PR sits in its gate — but
no entry declaring the release's version or an earlier one, where
an entry's version is the one it declares for itself (its `reset:`
target if it carries one, else its filename's label). A restart is
the exception: it redraws the version line, so no label reads as
"later" across it, and a restart release still consumes the whole
pool. A named release — a `reset:` naming a version at or above
the standing base, the form a releaser-named version takes —
steps the line forward without redrawing it, and there the
pending entries partition by their `ship:` flag (issue #1212):
an entry carrying `ship: no` is **held** — the release does not
take it, the check names it as held rather than pending, and it
stands in the pool under its flag until the release it belongs to
takes it — while an unshipped `ship: yes` entry still blocks.
The held partition lives in that branch alone: under a derived
release the scoping above judges `ship: no` leftovers like any
other, and across a restart the whole-pool rule stands.

When a release PR merges, CI places the `v<version>` tag on the merge
commit and reports whether the release contains any `ship: yes`
entries. A release made only of `ship: no` entries is still versioned
and tagged; the report is how a reader knows nothing changed for the
tools' consumers.
