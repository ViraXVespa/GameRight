# Changelog mechanics

This repo uses the changelog scheme settled for the game repos
(`protocol/changelog-mechanics.md` in WhatDwellsBelow), on its own
independent semver. This file is the working summary; the tooling is
`wdb doc changelog`.

## Entries

Every change — code, docs, CI, anything; there are no exempt changes —
adds exactly **one entry file** to `changelog/unreleased/`, in the same
PR as the change:

- **Filename:** `M.m.p-<slug>.md`, where `M.m.p` is the version the
  entry will release as, derived when the PR is written (the latest
  release raised by the largest pending bump, this entry's included),
  and `<slug>` is a short distinguishing phrase. The name is a label,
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
- **Choosing a bump:** `patch` is the default. Routine work —
  fixes, docs, batch ports, incremental additions of the ordinary
  kind — declares `patch`. Minors and majors are incremented only
  on demand: a minor bump happens at a Grok Build week start; a
  major bump happens at release milestones. Since the derived
  version takes the largest pending bump, one stray minor pulls
  the whole release up with it — the larger bumps are deliberate
  acts, not habits.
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

## The version is derived, not stamped

No tooling writes the current version into the tree between releases.
The next version is computed from the latest `v*` release tag — or,
while no tag exists, the newest version in `CHANGELOG.md` (this repo
released 0.1.0 in its changelog before any tag was placed) — raised by
the largest bump among the pending entries:

```
PYTHONPATH=src python3 -m wdbtools doc changelog next
```

## Checking a change

CI runs the check on every PR; run it locally the same way:

```
git diff --name-status origin/main...HEAD > /tmp/change.diff
PYTHONPATH=src python3 -m wdbtools doc changelog check \
    --diff /tmp/change.diff --base-ref origin/main
```

A change set fails if it adds no entry, adds more than one, or adds a
malformed one (missing bump, missing `ship`, empty summary, or a
filename that collides with an entry already pending). The same check
runs as an **audit on every push to main**: a push whose changes arrive
without their entry fails CI on main and opens a tracking issue naming
the push; a follow-up PR adding the entry is the remedy. PR merges pass
the audit naturally, because the entry rides in with the merge.

## Releases

Cutting a release is a deliberate PR, assembled with the tool:

```
PYTHONPATH=src python3 -m wdbtools doc changelog assemble
```

Assemble derives the version, writes the pending entries into
`CHANGELOG.md` under a `## M.m.p — YYYY-MM-DD` heading, stamps that
version into the package version files (`src/wdbtools/__init__.py` and
`pyproject.toml`), and deletes the entry files. All of that rides in
the release PR, reviewed like any other change — the version enters
the tree *with* the release, never in a bot commit after it.

When a release PR merges, CI places the `v<version>` tag on the merge
commit and reports whether the release contains any `ship: yes`
entries. A release made only of `ship: no` entries is still versioned
and tagged; the report is how a reader knows nothing changed for the
tools' consumers.
