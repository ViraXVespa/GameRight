## Step 3 (simple): the changelog discipline, from your next change

The one piece of GameRight state with a discipline attached.
The mechanics in full are specified in
[changelog/README.md](../../changelog/README.md); what an
existing repo needs to know is how they meet a changelog that
already exists.

**The state:** a `changelog/unreleased/` folder in your repo
holding one entry file per change, plus your existing
`CHANGELOG.md`, which stays the release record. An entry is a
small file named for the version it will release as:

```
changelog/unreleased/0.3.1-cockpit-view.md
```
```markdown
bump: patch
ship: yes
kind: added

Added the cockpit view.
```

`bump` declares the change's compatibility (`major` breaking,
`minor` additive, `patch` a fix — the rules are in the
mechanics spec); `ship` says whether the change affects the
project's consumers; `kind` is its Keep a Changelog category,
the group its summary stands under in the assembled file.

**The scheme's local record: `changelog/README.md`.** The
folder gets one more file, written once at this step: a
short `changelog/README.md` in your repo recording the
entry scheme and the version anchor for your repo — that
every change lands as one entry file under
`changelog/unreleased/` carrying the three header lines
above, that `gameright doc changelog` assembles the
entries into `CHANGELOG.md` at release time, and the
version the derivation starts from (your current release;
where the tooling reads it from is the next section).
GameRight's own [changelog/README.md](../../changelog/README.md)
is the full mechanics spec; yours is the scheme as your
repo runs it, in the place the next reader of the folder
looks first. Nothing reads it — the commands work from the
folder and `CHANGELOG.md` alone — so a tree that skips it
still works; the scheme then lives only in GameRight's
docs, and whoever opens `changelog/` next has to leave
the repo to learn the rules of the folder they are
standing in.

**Where the version comes from.** The tooling derives the
current version from the newest version heading in
`CHANGELOG.md`. The recognized shapes are `## M.m.p`,
`## vM.m.p`, and Keep-a-Changelog's bracketed `## [M.m.p]` /
`## [vM.m.p]` — read as written, never rewritten. Two
consequences for an existing changelog, both verified:

- A file with no version-looking heading at all falls back to
  your largest `v*` git tag — with a `v0.3.0` tag present,
  `gameright doc changelog next --root .` reports
  `base: 0.3.0 (from tag v0.3.0 (no changelog version yet))`
  with `base_from=tag` in its RESULT line, and the first
  entry is named from there.
- A heading that *looks* like a version but parses as none
  (`## 1.2`, say) makes the changelog commands refuse in
  plain words, naming the heading — the tag fallback never
  silently steps around a record that means to name its
  versions. The remedy is to fix the heading into a
  recognized shape. With no version-looking heading and no
  `v*` tag, the commands fail as `no base version: no v*
  tags and no version in CHANGELOG.md`; the remedy is one
  line: give `CHANGELOG.md` a version heading for your
  current release, or tag it `vM.m.p`.

**The old file's fate under simple adoption: it stays.**
Nothing rewrites your history. The entry discipline starts
with the next change; when you cut a release,
`gameright doc changelog assemble --version M.m.p --root .` — the
version stated by whoever cuts it; the entries feed the changelog
and derive nothing — writes the pending
entries into `CHANGELOG.md` as one new `## M.m.p — YYYY-MM-DD`
section, deletes the entry files, and stamps any version files
it discovers (a `pyproject.toml` version, a `__version__` in an
`__init__.py` under `src/`) — a Godot project normally has
none, so only the changelog moves. Check a change set the way
CI does before merging it:

```
gameright doc changelog check --range main...HEAD --base-ref main --root .
```

Two placement facts, verified on a bracketed-heading
changelog, so the first release doesn't surprise you:

- `assemble` inserts the new section **before the newest
  recognized version heading** — on a bracketed file, before
  the newest `## [M.m.p]` heading — so sections stack at the
  top, newest first, from the first release on. Only a file
  with no version heading at all gets its first assembled
  section **appended at the end of the file**, below your old
  sections.
- Your old `## [Unreleased]` section is never touched by the
  tooling, and its bullets are not entries. Move any bullet
  that is still live into an entry file (the check recognizes
  an entry whose summary matches a legacy `Unreleased` bullet
  as that record *moving*, not a new change), then delete the
  section when it is empty. The rest of the file — every old
  release — stays exactly as written.

**Payoff:** every change carries its release note with it;
releases assemble instead of being reconstructed. **Cost:**
one small file per change.
