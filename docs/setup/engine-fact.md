## The engine fact: a declared fact beside the scenario

Beside the scenario, a tree may declare its engine. The
starter takes it as a plan input — `gameright setup
starter --engine <engine>` — and records it in
`SETUP_NOTES.md` as data (a machine-kept block between
the `gameright-engine` markers, the platform fact's
form), where the surfaces whose behaviour differs by
engine read it back. The stated values are `godot`
(the tree is a Godot project), `other` (an engine that
is not Godot — declaration only; no tree content
states it) and `none` (the tree serves no engine).
The fact carries no module set and changes no defaults:
it is the tree's declaration of which engine it serves,
so a surface that branches on the engine can say which
one it took — the recorded fact when one stands, the
tree's own content (a `project.godot` at the root) when
none does. A Godot surface refusing a tree that declares
another engine names the declaration as its reason. A
tree with no engine block behaves exactly as it did
before the record existed, and an engine block naming
no stated value is refused in plain words, on the
scenario block's discipline.
### The posture: source control and read-only

The same block carries the tree's posture (issue #944),
recorded and changed the same way, by a starter run
naming `--source-control` or `--read-only`:

- `source_control: github | local-git | none` — where
  the tree's board lives. `github` (the default when no
  state is recorded) is the ordinary shape: board
  surfaces read and write GitHub. Under `local-git`,
  git works and the board lives outside GitHub: every
  GitHub surface stands down by name — a plain-words
  statement of the posture and what it disables, never a
  failure or a fabricated local answer — local surfaces
  keep working, the changelog states why its compare
  links are absent when the origin is not github.com,
  and the status packet's repo pool accepts path-only
  entries (a path naming a local tree, whose
  board-derived sections read unmeasured-by-posture and
  whose gauges read from the tree at the path). Under
  `none`, source control is off: the git-purpose
  surfaces stand down by name too, and git plumbing
  degrades exactly as it does on an unversioned tree.
- `read_only: true | false` — the evaluation posture
  (default `false`). Under it, every acting surface
  takes its read form where one stands (a sweep's dry
  run, the packet's dry run) or stands down by name.

The read-only classification stands whole (issue
#1123): every command in the registry stands in one
of three classes under the posture. **Reads** are
unaffected — the class is mechanical, exactly the
set the MCP front door's classification rules a
read, read from that table and never restated.
**Acts with a read form** run their read form, and
the run says so on its face: a writer's `--dry-run`,
a baseline saver's check without the save, a
checker's `--check` — the form the surface itself
states. **Acts with no read form** stand down
by name, in the posture's standing words. The
acting classes are stated per command in
`gameright.core.readonly`, beside the MCP
classification they must agree with — and the
agreement is a standing check, not a hope: a call
the MCP classification rules writing never runs
untouched under the posture, and the specimen grid
proves it per argument-decided command. The wiring
is a gate at dispatch — the one layer both the CLI
and the MCP server pass through — which forces a
read form's arguments and re-judges the call (a
call the form cannot bring to a read stands down
instead), so no acting surface writes on a
read-only tree by accident of never having been
asked. Surfaces wired in their handlers before the
classification stood (the claims family, the
packet, the roadmap, the sweeps) keep their own
words; the gate defers to them. The starter is the
posture's change act: its classify and check forms
read, a run naming a posture state records the
change and proceeds, and any other lay-down on a
read-only tree stands down. A completeness read
pins the classification against the registry: a new
acting command unclassified under the posture is a
named failure, the way the MCP classification's own
pin guards it.

The posture's state is readable from the surfaces
themselves: `status gauges-check` names it on its face,
the packet carries it in its `posture` field and names
it on its first lines, and a stood-down surface's own
statement names it. The generated CI is GitHub Actions
only; on any other CI host, the same headless commands
the workflows run are wired by hand — and the
GitHub-API surfaces (the claims sweep, the issue
sorter) read their API host from `GITHUB_API_URL`,
default `https://api.github.com`, while the `gh`-seam
surfaces inherit the host `gh` is configured for.

### A setting in the same block: the Understand web search

The block also carries the tree's settings (issue
#1439) — named true/false values that govern bundled
texts rather than commands, recorded and changed the
same way, by a starter run naming the setting's flag.
The first is `understand_web_search` (default `false`,
changed by `--understand-web-search true|false`): it
governs the Understand step's language. On, an
Understand facing ground it is uncertain of — a
mechanism or failure class not yet solved, a cause not
established, an approach with no named precedent —
searches the web for prior art as part of the step,
before any design hardens; the search's returns join
the step's inputs as collection, and the weighing
stays in the step. Off, the step's text carries no
such move. The setting shapes the text by rendering
it: every serve of a governed text under the tree
reads the one form the recorded value shapes, with no
conditional branch and no second file — the mechanism
stands in [the skills manual](../skills/settings.md#settings-a-text-that-renders-from-the-trees-record).
A tree recording nothing behaves under the stated
default, and a value outside true/false is refused in
plain words, on the block's discipline.
