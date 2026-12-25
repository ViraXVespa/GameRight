from __future__ import annotations
from .constants import STARTING_VERSION


def _changelog_readme() -> str:
    """changelog/README.md as the starter lays it down: the
    scheme's local record (docs/adopting.md step 3) — the entry
    scheme and the version anchor, in the folder a reader of
    `changelog/` opens first. Create-once: the anchor moves at
    the project's own releases, by the project's own hand, so
    the text tells the adopter how the anchor is picked up and
    that keeping the record true is theirs."""
    return f"""# Changelog

This repo's release record, kept on GameRight's changelog
scheme. The tooling is `gameright doc changelog`; the full
mechanics spec is GameRight's own `changelog/README.md`.
This file is the scheme as this repo runs it — the local
record a reader of this folder finds first. Nothing reads
it: the commands work from the folder and `CHANGELOG.md`
alone, so this record is for the humans and agents who open
the folder.

## The scheme

- Every change lands as one entry file in
  `changelog/unreleased/`, named for the version it will
  release as (`<version>-<slug>.md`), carrying three header
  lines — `bump:` (the compatibility the change declares:
  `major` breaking, `minor` additive, `patch` a fix),
  `ship:` (whether the change affects the project's
  consumers), and `kind:` (its Keep a Changelog category —
  added, changed, deprecated, removed, fixed, or security,
  the group its summary stands under when a release assembles
  it) — a blank line, and a plain-words summary of the change.
- A release assembles the pending entries into
  `CHANGELOG.md` as one new version section, under the
  version the releaser names
  (`gameright doc changelog assemble --version M.m.p`),
  stamps the version
  files it discovers, and deletes the entry files.

## The version anchor

This project's version line starts at **{STARTING_VERSION}**
— the anchor the line starts from. The base the suggestion
reads stands in the newest version heading in
`CHANGELOG.md`, or, while the changelog has no version
heading yet, in the largest `v*` tag. This tree was laid
down before its first release, so the anchor is picked up
like this: give the tree its `CHANGELOG.md` (a title line is
enough — the first assembled section is appended to it), tag
the tree `v{STARTING_VERSION}` when the first release is
cut, and let the first entry carry `reset: {STARTING_VERSION}`
— the releaser then names exactly {STARTING_VERSION} at the
first assembly (`doc changelog assemble --version
{STARTING_VERSION}`), the entry's declaration agreeing with
the name, and every later release is named the same way,
against the newest heading the last one left. An entry's header is its first lines, one
declaration per line, then a blank line and the summary;
the first entry's header reads:

```
bump: patch
ship: yes
kind: added
reset: {STARTING_VERSION}
```

The anchor moves only when the line restarts. A restart is
declared by a `reset:` entry; when one is declared, update
this record in the same change, so the record and the line
never disagree. This file is create-once: the starter wrote
it at lay-down and never compares or replaces it — keeping
it true is the project's, like the record it describes.
"""
