## Step 4 (simple): the code map, tasks, tunables and the protocol folder

**The code map — `design/code-map.md`.** One table, one row
per system, live files as backtick-ticked paths (a bare
basename inherits the folder of the last full path before
it):

```markdown
| System | Live files |
| --- | --- |
| Core loop | `scripts/main.gd` |
| Player | `scripts/player.gd` |
```

`gameright doc code-map check --root .` diffs the map against
the live code files — `.gd` and `.py` — under the code roots
(`scripts/` and `tools/data/` unless the tree declares its
own, above): UNMAPPED, MISSING, DUPLICATE. The tick coverage
is derived from the tree, so UNMAPPED and MISSING are named
as regeneration notes — the landing sync's input — and the
check fails only on a DUPLICATE, whose owner is a decision.
A Python codebase maps its modules the same way —
the rows name `.py` files and the diff covers them. If the
roots hold no live code at all, the result is INFO
saying so — never a PASS over an empty universe.
Remember rule 3: with no map at all, this command **fails**
(`error=missing-code-map`) rather than degrading — that
failure is the signal to author the first table, which for
most projects is a few rows. Upkeep is the commit-time
sync's (`gameright doc code-map sync --root .` reconciles
the ticks mechanically, and the pre-commit hook runs it in
the commits that touch the map's inputs); `gameright doc code-map patch --system
Player --add scripts/ui.gd --root .` is for placing a file
in a row other than its folder's owner — patch maintains
rows that exist; it cannot create the first one, which is
authored by hand like the table above — and `look context`
reads the map once it exists.

A *system* is one part of the project with a job of its
own — the files that work together on one capability. A
new file joins the row of the system whose job it does; it
earns a new row only when it starts a job no existing row
owns. A file stands in exactly one row — the check's
DUPLICATE finding is that rule, enforced.

The map's unit is the file: a row says which files a system
owns, and the check diffs file membership — nothing inside a
file is the map's business. Moving a function between two
listed files, or changing its signature, leaves every row
true, so the check reports nothing about either change and
both files stay mapped. Verify function-level changes with
`gameright look func <name>` (the definition, where it now
lives) and `gameright look xref <name>` (its callers)
instead — the map workflow alone verifies neither.

**Tasks — `design/tasks/`.** Shared task files, one per open
task. You don't create the folder; the command does:

```
gameright doc task new --id cockpit-polish --owner gameplay \
  --title "Polish the cockpit view" \
  --done-when "The cockpit view is in and shot." \
  --resume "Start from the HUD scene." --root .
```

(`--title`, `--done-when`, and `--resume` are all required —
the command refuses without them.) It writes
`design/tasks/cockpit-polish.md` and the folder's README
index; `gameright doc task list --root .` reads them back.

The owner is your project's own name for whoever the task
belongs to — any lowercase kebab name (`gameplay`, `library`,
`docs`, …). Nothing ships a vocabulary for you. If you want
the tools to hold the names to a declared set, declare them
in `design/routes.yaml`:

```
task_owners: [gameplay, ui, audio]
```

and `new` refuses any other owner while `check` flags task
files naming one. Undeclared, any well-shaped name passes.

**Tunables — `design/tunables*.md`.** The numbers layer:
Markdown tables with a `Key` column and a `Live` column,
which `gameright doc tunable get/set/add/list/diff` read and
patch row-precisely (`set`'s new value goes in `--set`):

```
gameright doc tunable get --key DRIFT_SPEED --root .
gameright doc tunable set --key DRIFT_SPEED --set 240.0 --root .
```

**The other folder — `protocol/`.** The four surfaces above
are all `design/`: they describe what the project *is*. The
prescribed system has a second folder for the other half of
a project's knowledge — **`protocol/`**, how agents work in
and around the repo: operating procedures, machine
protocols, checklists, standing working rules. (The
`protocol/` prescription is carried in GameRight 0.1.6 and
later; older releases prescribe `design/` only.) The two never
mix in one file; the test for any doc is whether it describes
the project or how work on it is done. `protocol/` is
à la carte like the rest of this step — no command reads its
contents (the load-graph check existence-checks the protocol
docs a routes file names, nothing more), and nothing in
steps 1–3 waits on it — but a project whose
working rules currently live inside its design docs (the
demo kept them all in the one folder, and they dissolved
into it) gets the split the moment the rules deserve a home
of their own. Stand the two indexes up first —
`design/README.md` and `protocol/README.md`, in the shapes
[doc.md](../doc/design-documentation-system.md#the-design-documentation-system) specifies —
before migrating anything into either folder (or let
`gameright setup starter` stand the whole system up, above;
on a tree that already has a corpus it will refuse and point
you at its `--classify` worksheet instead). Guidance from
the first two adopters (the WhatDwellsBelow game repo, then
DepthDriver), recorded because a guide can't invent it:

- **The index says what does NOT belong, by name.** Don't
  restructure your legacy doc systems (an existing `docs/`
  tree, a decisions log) to adopt the split; name each in
  the design index's "What does not live here" section, say
  what it is for, and give legacy notes a promotion path
  into `design/` for when they earn one.
- **Status vocabulary is adapted, not copied.** DepthDriver
  uses "settled / in build / open" because its docs are
  settled designs for a shipping tool; the game repo's words
  differ. Pick words matching your docs' lifecycle — and
  keep the set closed, declared in the index's status key.
  Free-text statuses drift; that is measured, not suspected.
- **Decide whether your indexes double as a queue.** The
  adopters' indexes list only documents that exist, because
  their queues live in their roadmap machinery. Listing
  planned-but-unwritten docs is a legitimate other choice —
  but it is a choice; make it on purpose.
- **Name machine locations descriptively, never as absolute
  paths — and decide that up front.** Protocol docs are
  precisely the docs that want to cite exact paths, and a
  repo's release or hygiene checks may ban absolute paths in
  repo files (DepthDriver's does; the ban is what forced the
  convention there). Decide before the first protocol doc is
  written, not after the check fires.
- **Run the full check suite on the first migration PR.**
  Your repo's own hygiene gates — path bans, generated-file
  staleness, word lists — will have opinions about protocol
  docs, and on DepthDriver they changed a writing convention.
  Find that out in the first PR, not the fifth.

**Payoff:** context packets and checks that know your
project's shape; docs that can't silently drift from the code
map or the routes. **Cost:** a few small files, authored once
and patched as the project moves.
