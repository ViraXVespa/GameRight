---
id: simulated-runs
date: 2026-12-19
kind: played-runs-record
sources:
  - GameRight desk record: gameright-chat/demo-runs-2026-12-19.md
  - GitHub issue GR #1358 (played and closed)
---

# Simulated runs in the demo repo, played not read — GR #1358

Played 2026-12-19 by the GameRight desk's seat, in scratch worktrees of the demo clone
(`~/workspace/clones/WhatDwellsBelow-demo` @ 68a80160). Nothing in the live repos, the
laptop, or the boards was touched. Where a run reached an act that belongs to the User
or to a real Grok session (the launch itself, the week branch's existence), the run
stopped at that edge and the record says so — the simulation is named, never passed
off as the real act.

**The task-load weighing (the brief requires it stated):** the slice carried a real
task, not a walkthrough — an audit of the demo's default bind table against the
kb/mouse job doc's blanket rule that every gamepad action MUST have a keyboard/mouse
equivalent, fixing what the audit found. A trivial task would have taught the forms
only; this one was chosen because it is small, real, verifiable from the repo's own
artefacts, and it forces the loop's verbs (promote, add-func, approach, expand) to do
actual work. Its size is also its limit, named here so the findings are not over-read:
one doc edit is the whole change surface, so the loop's behaviour under a large,
multi-system change is not something these runs exercised.

---

## Run 1 — a fresh-instance boot on the demo's own protocol

**Played:** opened the demo's `AGENTS.md` as a new instance would, took the path the
table assigns (I can write the checkout → the Grok Build path), and followed it into
`design/grok-build.md` and the repository pc-offload skill.

**What the playing taught that the documents never said:**

- **The boot is message-driven, not repo-driven.** Both AGENTS.md and grok-build.md
  make the session's first move depend on what the *first message* says: if it says a
  gather already refined the packet, the first read is the task file and one packet
  lookup; otherwise the first command is the `slice.py start` the message names —
  "before any memory topic or file read." A fresh instance does not orient itself
  from the repo; it is aimed by the commissioning message, and the repo's own files
  are read second. No inventory of the demo's files conveys this, because it lives in
  the relationship between the launcher and the booted session, not in any file.
- **The path table routes on a capability recognition, not an identity.** "You can
  write the checkout" → Build; "You cannot write the repo" → web/chat; a named Bot
  sweep → BOT.md. The same human could be any of the three on different days. The
  carry must preserve routing-by-recognized-situation; a protocol keyed on *who* the
  agent is would not be the same system.
- **Two traps stand at the door that a reader skims past.** "A new week is not a
  slice" (no `slice.py start`; `build-week-start.md` on clean main only) and "Never
  open `notes/`" / "`See also:` is forbidden" / navigation is *only* routes.yaml.
  Playing the boot, these read as load-bearing: they are the difference between the
  intended first hour and a plausible wrong one.

## Run 2 — the slice lifecycle whole (open, start, plan, adjust, expand, commit)

**Played:** `slice.py open input.kb_mouse` (dry-run, then for real at the edge),
`slice.py start --job input.kb_mouse` in a hand-made slice worktree, the seeded
`session-plan.md` read whole, the index worked with `adjust` (promote, add-file,
add-func, approach), the packet built and re-built with `expand`, the task carried
through to an edit, the docs proof run, and the commit gate faced.

**What the playing taught:**

- **The launcher refuses twice before it helps, and both refusals are the system
  working.** From inside a worktree: `RESULT FAIL route=in-worktree` — the launcher
  runs from the main checkout only, and grok-build.md names this exact failure
  ("means this is not a slice; do not create a replacement checkout"). From the main
  checkout with no week branch: `RESULT FAIL route=no-week-branch` — "main is never
  the fallback." The frozen demo has no `grok-build-w*` branch, so the demo's living
  rhythm is absent from the artefact and *only the refusal makes the absence
  visible*. A documents-only read of open_slice.py shows two checks; playing them
  shows a system that would rather stop dead than improvise a base — that refusal
  posture is a property of the whole design, and the carry must keep it: tools that
  refuse with a named route beat tools that fall back silently.
- **`open` does not do the work; it composes the handoff.** Even with `--seed-only`,
  open printed the commands (`grok worktree create …`, then `slice.py start --job …`),
  composed the new session's first message (1,829 chars, sha256 recorded in the
  summary), named the addons junction step and the gate-setup step — and then failed
  `route=no-grok` because grok is not on this machine's PATH. The launcher's product
  is a *prompt and a worktree*, not a running session; the session is launched by
  grok, an actor outside the repo. Any carry that models `open` as "creates a
  worktree and starts work" has already misunderstood it.
- **The addons junction line is load-bearing and lives only in the launcher's
  output.** I created the slice worktree by hand (the named simulation of
  `grok worktree create`) and skipped open's printed instruction to junction
  `addons/` to the main checkout's gitignored godot_ai install. Nine minutes into
  the build gate, the import check failed on the missing addon — the reason buried
  in `_logs/godot-import-check/…-import-err.log`, two levels below the gate's own
  FAIL line. No design document mentions the junction. The carry's lesson is
  general: steps that exist only in a tool's printed output are steps the system
  cannot afford to lose, and a reader of the docs would never know this one exists.
- **`start`'s printed card is the session's whole working law, and it is denser
  than the protocol doc that describes it.** One output carries ORDER, CYCLE,
  COMPACT, VERIFY, FINISH, NAMES, FILES, the ask discipline, the did-not-work
  discipline — including rules grok-build.md never states, e.g. "Do not write the
  plan for the first time at the stop" and the merge-back line adapting itself to
  the nonstandard base it found ("this worktree is on branch main (not a week
  branch)"). The card is not a summary of the protocol; in the lived session it
  *is* the protocol, and the doc is the commentary.
- **The mechanical seed is honest about its own gaps.** The seeded index lists
  `unresolved: scripts/input/, Pad, pad.gd, Binds, binds/, look_ctrl.gd, input` —
  names it could not resolve — instead of silently omitting them. It also seeds
  *shallow on purpose*: the job doc as a core body, every script as a names-only
  inventory, five related scripts as candidates with conditions ("when: the change
  reaches Input code"). Item IDs are stable identities across the gather space
  (the seed's numbering skips C2/K1; converting candidate K11 in place kept its ID;
  later add-func items took C14/C15). The index is a *budgeting* instrument: it
  spends context only where a name proves relevant.
- **GDScript bodies are per-function goods, and the packet withholds them by
  design.** Promoting the candidate gave names; `add-file` on a .gd file still
  gave names ("stores each covering func"); only `add-func PATH NAME` put a body
  in the packet. Three adjusts to reach a 10-line function body is friction a
  reader of session_plan.py's docstring would not predict — and it is deliberate
  friction: the packet's discipline is that a body is bought with a stated why
  (every adjust carries `--why`, and every change lands in
  `_logs/gather/delta.jsonl` with its argv and reason, replayable by
  `plan --refresh`).
- **The packet is small because the index is stingy.** The full packet for this
  slice: 97 lines, 7,067 chars — against the demo's expand budget default of
  2,000,000 chars. GR #1347's record measured `look context` at ≲12 KB and called
  the split genuine; playing expand shows the same hygiene from inside the demo's
  own tool: the budget is a ceiling the practice never approaches, because the
  index, not the budget, does the rationing.
- **The Approach discipline bit immediately and usefully.** `adjust approach`
  takes the edit "in the order to type it" (max 4,000 chars, no `##` lines) — and
  writing mine forced the audit's conclusion *before* the edit: the approach text
  is where the finding got stated precisely enough to execute. The card's kept
  heads (Outcome / Open questions / Changed files / Latest results) are written
  by hand above the marker in the turn a fact lands; the index and the Approach
  move only through `adjust`. Two write disciplines in one file, and the file's
  own header teaches them — the form is self-describing at the point of use.
- **The commit gate does not care that the change is one sentence.** `slice.py
  commit` refused twice in form (no commit message file; then no build-gate
  summary) and demands `gate.py build --batch` — the full Godot batch gate — or
  an explicitly dishonest-looking alternative that is actually an honesty form:
  `--red-gate LOGPATH` (it ran red; the commit is marked) or `--gate-skipped WHY`
  (never ran; the done notice must open with `Did not work: gate not run`). There
  is no quiet path around the gate; every bypass is a labelled confession. The
  proof battery for the doc edit itself (`check.py prove`'s chosen checks:
  load-graph PASS on 191 files, code-map-check PASS 593/593, tool-docs PASS,
  tunable-diff PASS) all passed — and none of that substitutes for the gate in
  the commit's eyes.
- **The gate, played twice, taught the environment's shape.** First run: FAIL,
  3 fail signals, all tracing to the missing godot_ai addon (the skipped
  junction, above). With the junction made, the second run's import check
  passed clean (errBytes=0) and exactly one signal remained: `gear sources
  exit=1`, printing nothing. Chased down, it is `media.py gear-icons --check`
  dying on a missing OpenCV in the system Python the gate ran under; with a
  cv2-carrying Python the same check passes on the pristine tree ("gear
  sources ok names=43"). The signal was an environment property of this VM's
  default Python, not the tree and not the edit — but the gate has no way to
  say that; its summary just counts 1. The slice therefore finished in the
  system's own honest form: `slice.py commit --red-gate <gate log>` produced
  commit `07f7f0d3` with the subject auto-stamped `RED GATE: docs(input): …`
  and the instruction to open the done notice with the red-gate line. The
  commit stands in the scratch clone, unpushed: the push belongs to a week
  branch that does not exist in the frozen demo, and the only remote in reach
  is the standing clone — that edge is named, not crossed. Two paths rode the
  commit: the doc edit, and one `.uid` file the Godot import generated, swept
  in by the commit tool's own form.

## Run 3 — work staged and read back through the pc-offload interface

**Played:** loaded the repository pc-offload skill once (as the protocol directs),
staged the audit's mechanical half as a one-off script in `_logs/agent-py/`, ran
it with `tools/session.py py`, and read the run back with
`tools/session.py summary agent-py`. The "PC" in this play is this VM standing in
for the User's PC — the interface's edge, named as the simulation it is; no job
was submitted to the real laptop queue.

**What the playing taught:**

- **The skill is a routing discipline, not a tool.** Loading pc-offload grants
  nothing and runs nothing; it binds the session to the repo's own instruments
  (find.py, docs.py, slice.py adjust, session.py summary, the wdb MCP wrappers
  when connected) and forbids the substitutes (tree dumps, raw `_logs/` reads,
  shell-reader workarounds, re-invented inventories). Its repeated sentence —
  "a symbol the packet lacks is one lookup plus `slice.py adjust` in the same
  turn" — is the same law the start card prints. Skill, card, and protocol doc
  are three printings of one discipline, which is why the system feels coherent
  from inside: wherever you enter, the same rules hand you onward.
- **The stage/run/read-back loop is genuinely one shape.** `session.py py`
  staged the script, ran it, deleted it (`cleaned=True` — only the stamped
  summary and the job's `index.txt` remain), and `session.py summary agent-py`
  read the run back capped ("…32 more lines (summary file has all)"), with the
  index showing the run's PASS and exit code before any detail. Work on this
  interface is *addressed by job folder and read through summaries*, never by
  opening raw logs — the hook enforces it, per pc-offload.md, and the summaries
  are good enough that the enforcement rarely hurts. The audit's output, read
  back this way: 41 bind rows; six pad-side-only rows (aim_left/right/up/down,
  fire, look_mode) — the set Run 2's reading then explained one by one.
- **`session.py summary` silently shows nothing for some job folders** (warnscan,
  smokes, godot-import-check returned empty in the summary form while their
  folders stood on disk; `--files` on godot-import-check did list its files).
  A small roughness, recorded as found: the read form's coverage is uneven, and
  a session trusting it alone would conclude those jobs never ran.

## Run 4 — the survey handoff, produced from the played session

**Played:** surveyed the input door by the protocol's own steps
(`find.py route --digest --door input`), ran `slice.py start --handoff --door input`
to write the skeleton, filled it from the played session's actual findings, and
ran `--handoff` again to validate.

**What the playing taught:**

- **The handoff is a task file with a confession built in.** The skeleton's
  Ledger section demands "Decisions I made that were yours", "Assumptions carried
  from memory or docs", "Also changed" — the survey session is structurally
  required to confess where it overstepped or assumed, in the artefact the next
  session reads first. My filled handoff records a disproved assumption (that
  `fire` was a violation) in exactly that section. No description of
  build-handoff.md conveys that the form *distrusts its own author by design*.
- **The survey session is stopped by the tool, not by its discipline.** The
  second `--handoff` run validated the filled skeleton, stashed the survey edits
  for the fresh session ("it puts them back"), printed the User's launcher
  command (`slice.py open input --prompt-file <handoff>` — the handoff file *is*
  the new session's first message), and declared "THIS SESSION STOPS HERE; it
  does not implement." The separation of surveyor and implementer is enforced
  by the tool's refusal to continue, not by a rule the surveyor could talk
  itself out of.
- **The handoff and the session plan are different species, and the system
  keeps them apart on purpose.** The handoff is a committed task file, the
  User's launcher, cross-session by design; `session-plan.md` is gitignored,
  same-worktree only, "not a task file and not a survey handoff" (its own
  header). The census graded the session layer as missed whole; playing both
  artefacts shows the layer is actually *two* continuity instruments with an
  enforced boundary between them — same-session continuity vs commissioned
  cross-session transfer — and a carry that merges them into one "session file"
  would lose the boundary that makes each trustworthy.

## The carried task's outcome (Run 2's load, stated plainly)

The audit's suspected violation dissolved under playing: of the six pad-side-only
rows, the four aim axes are replaced by the mouse in the kb/mouse scheme (the doc
says so), `look_mode`'s kb/mouse path is the mouse wheel (deliberately not an
InputMap action, the doc says so), and `fire` is aliased — in Bow mode Attack
still shoots (`scripts/world/bow_mode.gd`'s header), so keyboard/mouse fires.
A documents-only audit would have filed `fire` as a missing equivalent; the
repo's own checks (bow_mode_check.gd's planted cases) already guard the truth.
The one surviving finding was documentary: the kb/mouse doc that owns the
blanket MUST stated none of this for fire. The slice's edit adds one sentence
to `design/input-kb-mouse.md` stating the alias. It also taught a constraint at
edit time: routes.yaml forbids topic bodies naming `design/*.md` paths, so the
fix states the fact and cannot point at the bow doc — the system's navigation
law shapes even a one-sentence fix.

## Disagreements with the documents (stated, not smoothed)

1. **grok-build.md says the packet is read, not the file** — "do not page it or
   file-read `session-context.md`" — yet in a CLI-only environment (no wdb MCP
   connected, as here) the packet's only form *is* the file `expand --out`
   writes, and every tool summary points at files under `_logs/` while
   pc-offload.md forbids opening `_logs/` with a file read. The lived rule is
   narrower than the written one: read summaries through `session.py summary`,
   read the packet file freely, never read raw logs. The documents state the
   MCP form as if it were the only form; the CLI form is a full citizen and is
   documented mainly by the tools' own help.
2. **The census (#1334's Gather) describes the seed as "mechanically seeded
   from the map."** Playing it: the seed is seeded from *routes.yaml's door/job
   entry plus the code-map's declared names*, and it carries a Card section
   restating the route (gates, smokes, read/also lines) that no inventory
   itemized — the card inside the plan is a second, compressed routing
   artefact, and `start` prints a third copy of it to the terminal. The route
   exists in three printings (routes.yaml, the start card, the plan's Card
   section); the documents describe one.
3. **GR #1347's record says the improvisation's packet hygiene "strictly beats
   expand's 2,000,000-char budget."** Playing expand: the comparison misleads
   if read as like-for-like. The 2M budget never binds in practice because the
   *index* rations; `look context`'s ≲12 KB and this packet's 7 KB are the
   same phenomenon (a stingy index) reached by two tools. What the demo has
   that the improvisation lacks is not the budget or the packet — it is the
   *maintained index with a delta log* underneath the packet. The debt record's
   framing survives, but the carry should aim at the index, not the packet.

## The carry-preserve list (for GR #1334's seat, line by line)

1. **Refusal posture:** tools refuse with a named route (`route=in-worktree`,
   `route=no-week-branch`) and never fall back silently — main is never the
   fallback, a missing week branch stops the launch, a missing gate summary
   stops the commit.
2. **The launcher composes, it does not execute:** `open`'s product is a
   worktree plus a first message; the session's launch belongs to an actor
   outside the tool.
3. **Boot is message-driven:** the first message aims the session (task file +
   one whole packet read, or the start command it names) before any repo read.
4. **Routing by recognized situation** (can-write / cannot-write / named
   sweep), from one navigation source (routes.yaml), with `See also:`-style
   cross-references forbidden in topic bodies.
5. **The start card as the session's whole working law in one output** —
   denser than the protocol doc, self-adapting to the base it finds.
6. **The seeded index, shallow and honest:** core doc bodies, names-only
   script inventories, candidates carrying conditions, an explicit
   `unresolved:` list, stable item IDs across the gather space.
7. **Bodies are bought per-function with a stated why:** names → file →
   add-func escalation; every adjust logged with argv and reason in a delta
   log a refresh can replay.
8. **The Approach as the edit in the order to type it**, written only through
   the tool, with hard form limits (length cap, no headings) — the forcing
   that turns a conclusion into an executable statement before code moves.
9. **Two write disciplines in one plan file:** kept heads (Outcome, Open
   questions, Changed files, Latest results) written by hand as facts land;
   index and Approach only through the tool. The file teaches its own rules
   in its header.
10. **The packet built from the index** — small because the index is stingy;
    `--check` validates resolution without writing; `--only` opens a single
    candidate under its condition.
11. **Work addressed by job folder, read through capped summaries;** raw logs
    never opened; one-off scripts staged, run, and deleted by the runner,
    leaving a stamped summary and an index line.
12. **The commit gate with no quiet bypass:** a passing batch gate, or a
    labelled confession (`--red-gate`, `--gate-skipped`) that the done notice
    must repeat. Red and skipped gates are reported, never called passes.
13. **The survey/implementation separation, tool-enforced:** the handoff
    skeleton with its Ledger confession (decisions that were the User's,
    assumptions carried, also-changed), validation on the second run, the
    survey edits stashed for the fresh session, the launcher printed for the
    User, and the survey session stopped by the tool.
14. **Two continuity species kept apart:** the committed handoff (cross-session,
    the User's launcher) vs the gitignored session plan (same-worktree compact
    continuity) — never merged into one artefact.
15. **The printed-output steps are part of the system:** the addons junction
    exists only in `open`'s output; a carry that documents the tools but
    drops what their output instructs will break the gate nine minutes in,
    two levels below the FAIL line.
16. **A gate signal is a count, not a diagnosis:** the batch gate's summary
    reduces every stage to exit codes (`fail_signals=1`, no lines captured
    for the gear check). The system trusts its sessions to chase a red signal
    into the stage's own summary before acting on it — the carry should keep
    that division (cheap gate verdict, deep read on demand) rather than
    fattening the gate's own output.

*Record ends. Artefacts the playing produced and this record rests on: the
seeded `session-plan.md` and its delta log (`_logs/gather/delta.jsonl`), the
expanded packet (`session-context.md`, 97 lines / 7,067 chars), the staged
audit run's summary (`session.py summary agent-py`, 41 rows, six pad-side-only),
the two build-gate summaries (3 signals → 1 signal across the junction cure),
the filled handoff (`design/tasks/handoff.md` in the survey worktree,
validated `route=handoff-ready`), and commit `07f7f0d3` in the scratch clone.
All stood in `~/workspace/scratch/2026-12-19-demo-runs/`, swept after this
record was written; the demo clone's own tree was never modified.*
