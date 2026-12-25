## Step 5 (simple): shot configuration for an existing Godot project

The shot group splits cleanly into what works before your
game knows the protocol and what needs the game to speak it.

**Works now, no game-side code.** The gates from step 2.
The survey and coverage commands over data files you author
by hand in `tools/data/`:

```
gameright shot flows --root .   # survey the flow files; INFO while there are none
gameright shot gaps --root .    # coverage report; INFO while there is no states.json
```

A flow file (`tools/data/shot-flows/<name>.json`) is a JSON
object of scripted steps:

```json
{
  "about": "Boot to the main scene and shoot it.",
  "covers": ["ui:DRIFT"],
  "steps": [
    {"op": "assert", "target": "ui.mode", "equals": "DRIFT"},
    {"op": "shot", "name": "main"}
  ]
}
```

`tools/data/shot-flows/states.json` enumerates your UI states
by regexing your own sources — each source is a `glob`, a
`regex` with one capture group, and a `prefix` for the state
ids it mints:

```json
{
  "sources": [
    {"glob": "scripts/*.gd", "regex": "MODE_([A-Z]+)", "prefix": "ui:"}
  ]
}
```

`shot gaps` then reports every state no flow covers (`INFO`
by default; `--strict` fails on them) and **fails** on real
problems: a flow whose `covers` names a state the sources
don't produce, or a flow with no `assert` step — both
verified. The remaining `tools/data/` files follow the same
pattern — authored by hand, `INFO` while absent:
`movies.json` (`gameright shot movie`), `tutorial_shots.json`
(`gameright shot tutorial`), `text-size.json` (`gameright shot
textsize`, over measurement runs the game records). One
generator differs: `gameright media sfx` **fails** in plain
words without its cue spec at `tools/data/sfx-cues.json`.
The post-capture image commands (`shot diff`, `crop`,
`inspect`, `zoom`, `ocr`) work on any PNGs you already have.

**Needs the game to speak the protocol.** `shot capture`,
`shot flow`, `shot movie`, and `shot fullmap` launch Godot
with `--gameright-shot-*` user args; the game's own shot
driver must parse them, pose the game, write the PNG to the
`--gameright-shot-out=` path, print `SHOT:` mark lines, and
exit 0. The full flag family and the return contract are in
[godot-shot.md](../godot-shot.md) and the toolset's package
README. **An existing project does not implement any of this
until it adds that handler**, and the failure mode is plain:
verified on a project with no handler, the game launches,
ignores the user args, and runs as normal — so the tool waits
out the timeout (180 s by default; `--timeout` shortens it)
and fails with `png: … bytes=0 … band=fail` and `godot did not
finish inside the timeout; the run was stopped.` No PNG is
produced. The run log still lands in `_logs/shots/`, readable
with `gameright look summary shots --root .`.

One more seam, so it isn't discovered the hard way: the
postcard command's scenes are the project's own declaration.
A project names its scenes in `tools/data/scenes.json` (each
a `name`, plus an optional `flag` for the protocol flag its
driver knows the scene by); `shot capture --scene` accepts
exactly those and refuses any other name in plain words,
listing the declared ones. A tree with no scenes file keeps
the standing behaviour — any name is accepted and passed to
the project's driver verbatim, which resolves its own names —
and a project's scenes
can always also be shot through `shot flow` with its own
flow files (or `shot capture --steps <file>`), where the
steps are the project's to write.

**Payoff:** flow/state bookkeeping and gap coverage now;
screenshot evidence as soon as the handler lands.
**Cost:** a few JSON files now; the handler is a game-side
work item, sized like a small debug tool.
