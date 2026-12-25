## `gameright doc drift`: the restated-fact drift guard

A fact stated in more than one place is a fact that can drift: one
document's truth becomes another's stale claim, and nothing notices
until a reader trips over the disagreement. DepthDriver guarded its
own copies with a hand-built local script, one bespoke check per
fact; the guard here is that census rebuilt as one mechanism, in
coupled form. The adopter declares the restatement classes in
`design/drift.toml`, and the check extracts every declared statement
and fails when the statements of one fact disagree — naming both
statements and their homes.

```
gameright doc drift --root ~/path/to/game-repo
gameright doc drift --root ~/path/to/game-repo --file design/drift.toml
```

Four kinds, one per shape the census found:

- **`value`** — a scalar (a version, a count, a name, a date)
  restated across documents. Each source is a file plus a regex
  whose first group is the statement, or a `count` glob whose
  statement is how many files it matches — the way a folder of
  templates owns a count the prose restates. Every statement must
  be identical; one source may be marked `owner`, and a
  disagreement names the owner's statement first.
- **`set`** — a membership restated across homes: each source
  extracts a set (a regex's first group over a file, or the files a
  glob matches, by path or by stem) and the sets must be equal. A
  member held by only some homes is named with the homes that hold
  it and the homes that do not.
- **`copy`** — two files that are one fact (a shipped file and the
  fixture the tests judge against): their bytes must be identical.
- **`links`** — relative Markdown links in the named files must
  resolve to tracked files, or folders holding tracked files — the
  set a reader on GitHub can actually land on.

A source may name a `section` (a heading line) to extract from only
that heading's section, and a class may declare
`normalize = "casefold"` when its statements are names whose case
is not part of the fact. Two rules keep the guard honest: a source
that extracts nothing **fails** rather than passing vacuously (a
home that silently stops stating the fact would otherwise unguard
it), and a class with fewer than two homes is refused at
declaration time — one statement cannot drift. A tree that declares
no classes has nothing guarded and degrades to a plain-words INFO
result with exit 0, like the rest of the group; a declaration file
that does not parse fails, never reads as a pass. The command only
reads.
