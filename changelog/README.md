# Changelog mechanics

This repo uses the changelog scheme settled for the game repos
(`protocol/changelog-mechanics.md` in WhatDwellsBelow), on its own
independent semver. This file is the working summary; the tooling is
`gameright doc changelog`.

## Entries

Every change — code, docs, CI, anything; there are no exempt changes —
adds exactly **one entry file** to `changelog/unreleased/`, in the same
PR as the change:

- **Filename:** `M.m.p-<slug>.md`, where `M.m.p` is the version the
  entry will release as, derived when the PR is written under the
  repo's derivation mode (see "Derivation modes" below), and
  `<slug>` is a short distinguishing phrase. The name is a label,
  not a promise: if a larger bump lands first, the release takes the
  larger version anyway.
- **Format:** two header lines, a blank line, then a plain-words
  summary of the change:

  ```
  bump: minor
  ship: yes

  What changed, in plain words.
  ```

- **bump** is `major`, `minor`, or `patch`.
- **reset** (optional, rare) declares a version-line restart: an entry
  carrying `reset: M.m.p` makes its release take exactly that version
  instead of the derived one. It exists for renames and new lineages —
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
  to the stamped package version, the whole pending pool consumed)
  instead of by derivation.
- **Choosing a bump:** `patch` is the default. Routine work —
  fixes, docs, batch ports, incremental additions of the ordinary
  kind — declares `patch`. Minors and majors are incremented only
  on demand: a minor bump happens at a Grok Build week start; a
  major bump happens at release milestones. In a pooled repo the
  derived version takes the largest pending bump, so one stray
  minor pulls the whole release up with it; in a sequential repo
  each bump steps the chain once, from wherever it stands — the
  larger bumps are deliberate acts either way, not habits.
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

How a pool of entries becomes a version is a per-repo choice, with
a default that needs no configuring:

- **Sequential (the default).** Each entry names the chain's next
  step: the pending chain's end, raised by that entry's own bump.
  A pool reads as a sequence — `0.3.0`, `0.3.1`, `0.3.2` — and the
  release takes the last step. The increment rides in the PR with
  the entry, so nothing is written after a merge and the version
  comes out right however the PR was merged. The change check
  enforces the chain: a new entry whose name is not the next step
  is refused, with the expected name stated.
- **Pooled (opt-in).** Every entry names the one derived version —
  the base raised by the largest pending bump — and the release
  takes it. For repos that would rather the pool read as a single
  target version.

A repo opts into pooled with a declaration file, `changelog/mode`,
beside the changelog it governs, holding one line:

```
mode: pooled
```

**This repo declares pooled** (issue #391, per Vira's ruling that
GameRight itself is the pooled case): its release cadence is
deliberate pools cut as single releases, so its entries name the
one derived version — the current pool reads uniformly as the
0.2.4 line.

No file means sequential. A declaration that cannot be read is
reported as a problem wherever the mode is consulted — it never
quietly falls back to the default, because a switch that an
accidental edit could flip would change versions without anyone
deciding it.

Switching modes renames nothing: entry names are labels and a
release assembles by contents. A pool written under pooled
derivation has every label naming its one derived version, so a
repo that starts deriving sequentially chains from that version —
the first sequential entry raises it by its bump, and later
entries chain from there.

## The version is derived, not stamped

No tooling writes the current version into the tree between releases.
The next version is computed from the newest version heading in
`CHANGELOG.md` — the reviewed, ordered record of releases; the `v*`
tags are placed from it, and are the fallback only while the
changelog has no version heading yet — under the repo's derivation
mode (or set outright by a `reset:` declaration, above). Until the
GameRight restart the largest `v*` tag was the base; a restart
leaves the old lineage's tags in the tag set, so the largest tag
is no longer the current line and the changelog record governs.

The headings derivation recognizes are the common shapes —
`## 1.2.3`, `## v1.2.3`, `## [1.2.3]`, `## [v1.2.3]` — read as
written, never rewritten. A heading that looks like a version but
parses as none makes derivation refuse, naming it: the tag fallback
serves a changelog with no version headings, never one whose
headings it cannot read.

```
PYTHONPATH=src:packages/gameright-core/src python3 -m gameright doc changelog next
```

A derivation reads one pool, and says which. Run `next` with
`--base-ref origin/main` (after fetching) to derive against that
ref's pool — the same base the change check below judges a PR
against — instead of this tree's pool alone; the answer names
the pool it read either way, in its lines and its result. No
derivation can see entries standing on other unmerged branches:
in a sequential repo they renumber the chain when they land, so
a label derived before a concurrent entry lands can still be
renumbered by it. That rename is a planned step of the workflow,
named here and on the derivation's own output, so it is never
discovered per PR.

## Checking a change

CI runs the check on every PR; run it locally the same way:

```
git diff --name-status origin/main...HEAD > /tmp/change.diff
PYTHONPATH=src:packages/gameright-core/src python3 -m gameright doc changelog check \
    --diff /tmp/change.diff --base-ref origin/main
```

A change set fails if it adds no entry, adds more than one, or adds a
malformed one (missing bump, missing `ship`, empty summary, or a
filename that collides with an entry already pending) — and, in a
sequential repo, if the new entry's filename is not the chain's next
step; the failure states the expected filename. The same check
runs as an **audit on pushes to main that did not arrive through a
PR**: a push whose changes arrive without their entry fails CI on main
and opens a tracking issue naming the push; a follow-up PR adding the
entry is the remedy. A push whose head commit is a PR merge commit
skips the audit — the PR check above already ran the same check over
that change set as the merge gate.

## Releases

Cutting a release is a deliberate PR, assembled with the tool:

```
PYTHONPATH=src:packages/gameright-core/src python3 -m gameright doc changelog assemble
```

Assemble derives the version, writes the pending entries into
`CHANGELOG.md` under a `## M.m.p — YYYY-MM-DD` heading, stamps that
version into every version file in the tree — discovered, not listed:
the root and `packages/*/` pyprojects, and every `__init__.py` that
assigns `__version__` — and deletes the entry files. All of that rides in
the release PR, reviewed like any other change — the version enters
the tree *with* the release, never in a bot commit after it.

The release check scopes its pending-entries requirement to the
release's own version (issue #152): a release may leave pending
entries labelled for a later version — the labelled next pool,
which typically lands while the release PR sits in its gate — but
no entry deriving the release's version or an earlier one, where
an entry's version is the one it declares for itself (its `reset:`
target if it carries one, else its filename's label). A restart is
the exception: it redraws the version line, so no label reads as
"later" across it, and a restart release still consumes the whole
pool.

When a release PR merges, CI places the `v<version>` tag on the merge
commit and reports whether the release contains any `ship: yes`
entries. A release made only of `ship: no` entries is still versioned
and tagged; the report is how a reader knows nothing changed for the
tools' consumers.
