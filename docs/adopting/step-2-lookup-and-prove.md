## Step 2 (simple): lookup and prove, on the repo as it stands

This is the minimum viable adoption, and it needs **zero**
GameRight state in the repo — no files created, nothing
renamed. Point the read-only commands at the tree:

```
gameright look xref add_score --root .
gameright look func reset_run --root .
gameright look context score --root .
```

The names in these examples (`add_score`, `reset_run`,
`score`) are the guide's worked example's own. On a repo with
no code yet — a fresh starter tree — the two lookups answer
INFO with no hits, which is the correct result there; once
your project has a function of its own, run the same commands
with its name and expect PASS with the hit listed.

`xref` and `func` answer from the code as it lies. `context`
assembles a packet from the sources the tree has and **names
the ones it lacks** in the packet header — on a repo with no
GameRight surfaces that reads `sources missing:
design/routes.yaml, design/codemap.md or design/code-map.md,
generated/catalog.md, CONVENTIONS.md, design/*.md`, and the
packet still carries the matching commands and whatever your
`README.md` says. Two of those names stand apart:
`generated/catalog.md` exists only in trees that vendor
GameRight's own generated surfaces, and `CONVENTIONS.md` is
a file a project authors itself when it has conventions to
state — no setup step creates either, so on a correct
starter tree both stand missing permanently. That is the
packet naming what it did not read, not a defect in the
setup. Nothing is created in the tree by these
commands (a result too long for stdout is written in full to a
detail file under `_logs/` and the output names it — that is
the only write the read-only surface ever makes).

The static checks behave the same way — each checks the
surface it owns and degrades to `INFO` when the tree doesn't
carry that surface yet:

```
gameright prove catalogs --root .    # PASS: no generated/ folder — the check does not apply
gameright prove load-graph --root .  # INFO: no design/routes.yaml yet (step 4)
gameright prove docs-size --root .   # INFO listing of any oversize docs
gameright prove prove --root .       # the umbrella: picks checks from your working-tree diff
```

The umbrella has one precondition the others don't: it
selects from a **git** working tree's diff, so on a tree
that is not a git repo it answers INFO — `not a git working
tree` — and runs nothing. Git is not a prerequisite for
adoption (a brand-new project may not have a repo yet); on
such a tree the individual checks above are the
verification until the project takes one.

For a Godot project, the Godot checks also work with no
GameRight state at all — they need a `project.godot` and a
Godot binary, nothing else:

```
gameright prove script-cap --root .      # duplicate basenames, oversize scripts, strays
gameright prove gd-load --all --root .   # every script loads in the real project
gameright prove dupes --root .           # duplicate-code sweep (godot-qa kit)
gameright prove unused --root .          # dead-code report (godot-qa kit)
```

Two honest notes. The runtime gates run Godot in your project,
so Godot's own files appear: the `.godot/` import cache and
`.uid` sidecars (that is what a gate is — GameRight writes
none of it). And the Godot checkers read live GDScript under
the tree's **code roots** — `scripts/` and `tools/data/` by
default, so `script-cap` reports a `.gd` file anywhere else
(outside `tools/` and `addons/`) as a stray and fails on it.
If your code lives somewhere else — a `src/` tree, say —
declare the roots instead of moving the code: a top-level
`code_roots` list in `design/routes.yaml` (step 4's file;
creating it early just for this is fine), and `script-cap`,
`doc code-map check`, and the lint group all read the same
declaration. A checker whose code roots hold no scripts at
all says so in its result (INFO) rather than passing over an
empty universe. The godot-qa checkers'
allow/hold files (`tools/data/dupes_allow.json`,
`tools/data/unused_hold.json`) are optional: absent, they are
read as empty.

**Payoff:** targeted lookup and real verification from the
first minute, before any adoption work. **Cost:** none — no
files, no layout change.
