# Packet — restoring the demo protocols in GameRight

Audit-form packet: read-only on every repo; collection and
gap-naming only. Nothing here weighs, decides, or files.
Verbatim quotes are load-bearing; anything not read is marked
UNREAD. Prepared 2026-12-20 (evening, CST) for the Author's
commission: the Refactorer packet for the demo protocols —
the session-plan system, GUIP, and their satellites — of
which plan step 22's transcription debt (Q1) is one part.

## Reads taken

- The step-22 transcription packet
  (`~/workspace/coordination/plan-questions/step22-transcription-packet.md`)
  — built on, not redone; its §1–§5 stand as this packet's
  step-22 evidence.
- The demo, from the clone at `~/workspace/WhatDwellsBelow`
  (remote ViraXVespa/WhatDwellsBelow-demo, head fa127e99):
  `BOT.md`, `AGENTS.md`, `design/build-job-cycle.md`,
  `design/grok-build.md`, `design/web-session.md`,
  `design/build-handoff.md`, `design/build-simulation.md`,
  `design/build-week-start.md`, `design/web-plan.md`,
  `design/pc-offload.md`, `design/routes.yaml`, and the
  tools catalogue lines for `session.py`, `slice.py`,
  `check.py load-audit`. (The demo census of 2026-12-19 read
  the frozen clone at 68a80160; this packet's demo reads are
  from the working clone above — the protocol texts read are
  the standing forms in both.)
- GameRight, from the local clone at head ccacd8d6 (the
  #1637 merge; GR #1645's boot-chain landing postdates it and
  touched the boot read, not these docs): `docs/job-cycle.md`,
  `docs/slice.md`, `docs/flow.md` (head), `protocol/refactorer.md`
  (head), `design/routes.yaml` (the slice door), plus tree-wide
  searches for survey / simulation / load-audit / pc-offload
  surfaces.
- The board: GR #1334 (body, full comment index, the fusion
  input comment, the landing record's standing), GR #1466
  (via the step-22 packet), GR #1467 (body whole), GR #1391
  (body whole).
- The demo census (`~/workspace/gameright-chat/demo-census-2026-12-19.md`)
  — its grades (§A5, §A8, §C, §D6, §E8, §F7) are the round's
  standing instrument and are quoted where used.

UNREAD, named: the full text of GR #1334's Gather record and
landing record (the scope decision's own verbatim weighing).
The step-22 packet likewise did not read them; both packets
know the decision through GR #1466's statement of it and
#1334's comment index. The transcription act itself reads
them whole — that reading is its first step, not this
packet's. GameRight's tree at current origin/main (past
ccacd8d6) is UNREAD; nothing in the one landing since is
known to touch these surfaces.

## 1. The restoration, in one paragraph

"Restoring the demo protocols" concretely consists of three
things. First, the session-plan machinery's carry stands
landed in GameRight (GR #1334, `docs/slice.md`) but the
decision that fixes its scope — which of the demo's session
family GameRight carries, and which it deliberately does
not — stands written only inside a closed issue's record;
restoring means transcribing that decision, with its
weighing, into a routed design record and reducing #1334's
face to the card pointing at it (plan step 22, GR #1466).
Second, the satellites the scope decision carries in get
their builds: pc-offload's mechanism and teaching form
(step 24, GR #1467, already filed), and — as the scope
record's item (b) dispositions state — the survey handoff,
the session load-audit, and the Build-startup simulation,
none of which has any GameRight surface today. Third,
GUIP itself needs no restoration of substance: GameRight's
job cycle is the demo's cycle, migrated and renamed — what
remains is naming the places where the carried form's
machinery references (the flow's steps as data) and the
session family meet, so the cycle a seat reads and the
machinery it runs are one system on the page, not two
neighbouring ones.

## 2. GUIP — the job cycle

### The demo's operative form

The demo states the cycle in `design/build-job-cycle.md`
("Read when: Grok Build understands, changes, verifies or
finishes a task"). It does not use the acronym GUIP — the
word appears nowhere in the demo tree as read. The demo's
own phase names are its section heads:

> "## 1. Understand — One gather. A refined packet is one
> `wdb__lookup action=packet all=true` (core bodies,
> candidates; write the Approach if absent). … Do not
> re-read a core body."
>
> "## 2. Prepare and implement … Implement the named
> outcome, not a guessed cause."
>
> "## 3. Verify — Use the cheapest check that would fail
> if this outcome were wrong."
>
> "## 4. Finish … Close the task only when its acceptance
> is met (`docs.py task done ID`); otherwise save results
> and the exact remaining work."

The cycle's vocabulary inside the text is Gather / Change /
Prove: "A compact is safe before Prove, and before a
follow-up Gather or Change. Do not stop in the middle of
the first Gather or the Change that follows it." Its
context-break rule is "authoritative": "A planned compact
stop is mandatory. Stop and wait. … The User compacts, or
explicitly says continue."

### GameRight's current form

`docs/job-cycle.md` — "# The job cycle — Gather, Understand,
Implement, Prove. The flow a piece of work follows in a
GameRight tree … **Gather, Understand, Implement, Prove**
(GUIP). One pass, in that order, with a kept record the
whole way." Its Source section states the lineage itself:

> "Migrated 2026-12-14 (issue #544) from the
> WhatDwellsBelow-demo harness: `design/build-job-cycle.md`,
> with the prove discipline of its `BOT.md`. … the rules
> above are stated in GameRight's terms."

Beside it, `docs/flow.md` declares the same cycle as data:
"`gameright flow` makes the pipeline itself data: a tree
declares its steps in `design/flow.yaml` … the shipped
pipeline, declared against the bundled language store"
(steps gather / understand / implement / prove, with needs
and produces). The signal system also carries the phase:
"An event may likewise carry a worker's **GUIP phase**"
(`docs/signal.md`).

### The gap list

- **The four-phase split and the acronym** — the demo merges
  the gather into Understand (§1, "One gather") and never
  names the acronym; GameRight splits Gather and Understand
  into separate phases and names the whole GUIP. Class (c):
  a deliberate difference on a record — the migration
  itself (GR #544, stated in the doc's Source) — not drift
  and not a defect. Restoration asks nothing here.
- **The cycle's machinery references** — the demo's cycle
  text operates the session machinery directly (the packet,
  `slice.py adjust`, `session.py summary`). GameRight's
  job-cycle text names its own surfaces generically
  ("`gameright look` packets and queries") and never names
  the slice machinery its own tree carries two docs away
  (`docs/slice.md`), nor the flow declaration. Class (b),
  drifted by omission: the cycle doc was migrated
  (2026-12-14) before the slice carry landed (2026-12-19),
  and no act since has joined them on the page. The cure
  is form work — the cycle doc naming the card, the packet,
  and the flow as its own machinery — under no change of
  meaning.
- **Q0 and door.job addressing inside the cycle** — the
  demo's cycle defines them in its head ("**Q0** means
  opening look, reference and bounds questions", "A route
  **door** owns a system, and `door.job` selects one
  part"). GameRight carries the addressing in the map and
  the slice door instead. Class (c): carried by relocation,
  on the map's record — nothing owed.

## 3. The session-plan system (the slice machinery)

### The demo's operative form

The demo's Build session runs on `session-plan.md`: a
gitignored index in the worktree, seeded by `slice.py`,
whose packet form is `session-context.md`. `design/grok-build.md`
("Read when: starting or resuming a Grok Build CLI task"):

> "`session-context.md` is the packet from the gitignored
> `session-plan.md` index. … A post-compact turn in this
> same worktree is one `action=packet all=true`, then
> continue. Do not re-run `slice.py start`."

`design/build-job-cycle.md` states the card's kept
sections and their discipline:

> "Outcome is one measurable line. Open questions lists
> only what is still unanswered. Changed files lists
> edited paths. Latest results is replaced, not appended:
> the decision, the next action, result or log paths, and
> a running job id when one is in flight. … When the
> working set moves, `slice.py adjust` changes the index
> below `<!-- gathered -->`."

The verbs, from the demo tree: `slice.py` open / start /
plan / adjust / expand / commit; `session.py` summary (run
results read through summaries, never raw logs) and
`session.py py` (one-off scripts staged under
`_logs/agent-py/`, deleted afterward unless kept). The
session is User-opened: "Only the User launches sessions
with `slice.py open`." A slice's programme around the core
is the week model: week branches (`grok-build-wN`), the
week-start routine (`design/build-week-start.md`), and the
commit ritual (`slice.py commit`, plain push, "The User's
main checkout pulls the week branch; there is no manual
merge-back step").

### GameRight's current form

The core stands carried and landed. GR #1334 ("Coverage
gap: the demo's slice system never carried — GameRight
carries the session-plan machinery, generalized on the
carried map", closed, PR #1366) built it; `docs/slice.md`
states the landed form:

> "A slice is one door.job's work, and its session-plan
> card is the session's working state: the kept heads
> (Outcome, Open questions, Changed files, Latest results,
> Approach) over a tool-maintained context index, with the
> context packet built from the index on demand."
>
> "The form is the WhatDwellsBelow demo's Build session
> machinery (`slice.py` over `session-plan.md`), carried
> into GameRight generalized on the carried map (issue
> #1334) … What stayed with the game repos is the demo's
> programme around the core — the week-branch model, its
> commit ritual, and the launcher's folder trust."

The commands stand as `gameright slice` open / start /
plan / adjust / expand, routed under the map's `slice`
door (`design/routes.yaml`), with the Approach carrying
the demo's forcing in strengthened form: "Writing it is
the forcing that turns a conclusion into an executable
statement before code moves", and a deciding slice's
Approach "must then carry its **weighing** … or it is
refused".

### The gap list

- **The scope decision itself** — what the carry includes
  and excludes, item by item, was settled inside #1334's
  record (its Gather record and landing record, per the
  step-22 packet) and stands nowhere in the design tree.
  Class (a), untranscribed. This is step 22 / GR #1466,
  §5 below — the restoration's first act.
- **The card–issue relationship (the fusion)** — #1334's
  record carries the Author's named input (2026-12-19
  06:36 CST, verbatim on the face): "I feel like it can be
  implemented even more gracefully than my old task system
  using Issues as the interface but keeping the
  spirit/discipline of the demo task system", refined
  "Probably some combination of issues, subissues, and
  tasks." Step 22's item (d) is this relationship's
  settlement in the scope decision. The settlement's
  transcription is class (a); any *build* of the fusion
  beyond the carried form is a programme the record has
  posed but not scoped — house-side, §6.
- **`session.py py`, the staged-script runner** — the demo:
  "A one-off script may run with `session.py py --script
  _logs/agent-py/FILE`; it is deleted afterward unless
  `--keep-script` is set." GameRight's census §C13 graded
  it "deliberately not carried" on the carrying module's
  text alone ("py and scratch-server are dropped", no
  reason, no ruling). GR #1391 (open, priority:high) poses
  the question to #1334's Gather, with the evidence that
  the played runs used exactly that loop (GR #1358's Run 3;
  preserve item 11). Per GR #1466, the Gather's settlement
  stands taken in #1334's record as item (f). Class: the
  grade on the census is (b) drifted — a disposition
  recorded without its reason; the settlement itself is
  class (a), untranscribed, and lands in the tree with
  the scope record. #1391's own acceptance (the settlement
  recorded; the §C13 grade corrected or confirmed with the
  record cited) closes against the transcription.
- **The User-opened launcher and the week model** —
  `slice.py open` as the User's act, week branches, the
  commit ritual. Class (c), deliberately not carried, on
  named records: the carrying module for the ship surface
  states "What is NOT ported, deliberately: week-start /
  week-pin / ci-archive — the Grok Build week system stays
  with the game repos (decision 16)"; `docs/slice.md`
  names the same remainder. GameRight's `slice open`
  creates its own worktree form instead. Nothing owed.
- **Unit queues** — the demo's `slice.py start --unit-done`
  and a task's `units:`/`done:` fields (`design/build-handoff.md`).
  GameRight carries the task lifecycle as `gameright doc
  task` (census §D11, carried) and the card's own
  continuity; the unit-queue verb as such has no GameRight
  surface found in these reads. Its disposition is one of
  the scope decision's satellite calls — class (a) until
  the transcription states it.

## 4. The satellites

Step 22's item (b) names the family: "the session family's
satellites, in or out with reasons". The census graded each;
the scope decision in #1334's record disposes each; until
the transcription lands, the tree states none of the
dispositions. Each satellite below: demo form, GameRight
form, gap.

### 4.1 The survey handoff

Demo, `design/build-handoff.md` ("Read when: surveying
several surfaces, saving a survey handoff or resuming a
unit queue"):

> "Use a survey handoff only when a broad survey has not
> begun implementation; it is not a retry or a compaction
> mechanism. … After the answers, run `slice.py start
> --handoff [--task ID]`. Fill the task skeleton with
> intent, decisions, selected surfaces/order, relevant
> baselines, files/functions, failed attempts and open
> questions. … Run `--handoff` again to validate/save the
> task … The tool prints the launch command for the User.
> Stop; do not launch it or implement from the survey
> session."

GameRight: no surface. The word survives only as the
contrast the carried docs draw — "`session-plan.md` …
**not a task file and not a survey handoff**" (`docs/slice.md`);
"a plan or a survey handoff does not replace it"
(`docs/job-cycle.md`). Census §A8: **MISSED** — "no surface
turns a survey into a resumable task artefact", with the
starter's handoff *doc* named as a topic, not the
machinery. Gap class (a): never carried, its disposition
resting in the scope decision (item (b)) — the
transcription states it; if the disposition is *in*, the
build is unfilled work (draft filing §7.1).

### 4.2 The session load-audit

Demo, from the tools catalogue (`design/tools-gates.md`):

> "`check.py load-audit` | Audit a Build session's reads
> before its first question. Bot/CI only; `--selftest`."

(implementation: `tools/lib/checks/bot_load_audit.py` —
"the opening-gather discipline made checkable", census §D6.)

GameRight: nothing — the census's searches and this
packet's return no load-audit surface in any package or
doc. Census §D6: **MISSED**, "No ruling or disposition
names it." Gap class (a): untranscribed and undisposed on
any tree record; its in/out is the scope decision's to
state (item (b)). Draft filing §7.2.

### 4.3 The Build-startup simulation

Demo, `design/build-simulation.md` ("Read when: the User
asks the Bot to simulate a Build task pickup"):

> "Use a disposable fixture/worktree and the Bot's
> branch/PR rules; do not modify a User's active checkout
> or launch a Build session. … Walk the printed start
> procedure against actual commands and available
> capabilities. … Flag misleading success, noisy output,
> dead paths and surprising defaults … Report
> fixes/commits, remaining usability issues and unverified
> steps."

GameRight: nothing — no startup-rehearsal surface in
packages or docs (census §F7: **MISSED**). Its nearest
relatives are the harness's test suites and benchmark
arms, which the census names as a different instrument:
"a rehearsal of an *agent session's startup as a session*
is a different instrument from a test suite". Gap class
(a), disposed by the same item (b). Draft filing §7.3.

### 4.4 pc-offload

Demo, `design/pc-offload.md` ("Build runner habits on the
User PC") plus the repository skill `.grok/skills/pc-offload`:

> "The existing repository `pc-offload` skill is the
> default for every Build task; load it once after startup
> and reuse it. … A named door or job opens with one
> `wdb__lookup action=packet all=true` … After a distinct
> planned run, read `python tools/session.py summary JOB`
> once … A one-off script may run with `session.py py
> --script _logs/agent-py/FILE` …"

GameRight: no pc-offload doc, skill, or surface stands in
the tree (searched at ccacd8d6: no file, no doc mention
outside the roadmap's lineage lines). Census §E8 graded
the skill **MISSED**: "the house operates exactly this
pattern today — the laptop queue, the heavy-job queue
with spill — but as house machinery around GameRight, not
as a carried skill an adopter's agent would find in the
box." Gap class (a) with its build already filed: plan
step 24 / GR #1467 ("GameRight carries pc-offload's
mechanism and teaching form"), open, labelled `blocked`,
its body stating "the scope record is plan step 22's
build (GR #1466); this step's scope is stated there, so
this carrier stands blocked by it". The runner question
(§3) rides it as GR #1391.

### 4.5 Carried satellites, for the record

Not gaps, named so the restoration's scope is whole:
the web/chat session flow (demo `design/web-session.md`
and its phase family) — census §A6 **CARRIED**,
generalized in the router's Web preset; the task system
(`docs.py task`) — §D11 **CARRIED** as `gameright doc
task`; the run-log form — §C14 **CARRIED**. The
Refactorer's own constitution (demo `BOT.md`) stands
carried as `protocol/refactorer.md` ("The demo harness
kept this constitution as its BOT.md, with the role named
Grok Bot, the Refactorer; the starter carries the operator
over with the instruments") — it is the neighbouring
packet's subject, named here only because the session
family's docs cite it.

## 5. The step-22 component

The step-22 transcription is this restoration's first
act, not a separate programme: it is the act that turns
the session family's scope from a decision inside a
closed issue into documentation the rest of the
restoration — and steps 23, 24, 56, and 65, whose texts
are measured against the scope statement — can stand on.
Its standing record is GR #1466 (open, priority:medium,
task:roadmap, milestone "Course-correction plan —
GameRight range", "Row: none — door:slice"), and its full
audit packet is
`~/workspace/coordination/plan-questions/step22-transcription-packet.md`:
the six items (a)–(f), the finished form (a design
document in the tree, routed in `design/routes.yaml`
under the `slice` door — placement between a `docs/slice.md`
companion section and a design doc under the door
undecided on both records), GR #1334's face shrunk to the
card, and the starting kit. GR #1467 stands blocked
behind it; step 23's landed build carries its chain
exception until it lands; steps 56 and 65's satellite
clauses are measured by it. Nothing in this packet
re-states that packet's evidence; the restoration adopts
it whole as its first component.

## 6. Proposed work order

### The Refactorer unweaves (form work, no change of meaning)

1. **The step-22 transcription** (GR #1466, as filed):
   read GR #1334's Gather and landing records whole;
   transcribe items (a)–(f) with the weighing into the
   scope record in the design tree, routed under the
   `slice` door; shrink #1334's face to the card; name
   any disagreement found between the record and the
   documents on #1466's face, unresolved-in-place. The
   placement choice (companion section vs. its own design
   doc) is taken inside the act per Round Robin 3 item
   A's two named options and stated in the landing
   record — it is a form choice between two recorded
   options, not a new decision.
2. **The cycle–machinery join** (§2): `docs/job-cycle.md`
   amended so the cycle names its own machinery — the
   slice card and packet, the flow declaration — where
   the demo's cycle text operated its machinery directly.
   Text only; the phases and rules stand as migrated.
3. **The satellites' dispositions, stated in the tree**:
   whatever item (b) dispositions the transcription
   carries in, the tree's session-family docs state them
   where a reader of the family looks (the scope record
   itself is that statement; no separate edit is owed
   beyond it).

### What stays house-side (decisions and builds, not unweaving)

- **GR #1467 / step 24 (pc-offload's carry)** — a build
  with its own acceptance (the mechanism exercised by
  its own tests), already filed and blocked on the
  transcription. It unblocks in the transcription's act;
  its seat is the GameRight desk's, as filed.
- **GR #1391's disposition as a decision** — the
  settlement stands taken in #1334's record per #1466;
  the transcription carries it into the tree and #1391's
  acceptance closes against it. If the transcription's
  read of #1334 finds the settlement does *not* stand
  there in the form #1466 states, that is a disagreement
  to name on #1466's face — the decision then returns to
  the house as an open question, and nothing in the
  Refactorer's commission decides it.
- **The fusion's build** (item (d) beyond its settlement)
  — Issues/sub-issues/tasks as the task system's
  interface is a design programme the Author has posed
  and the Gather has scoped; building it is not
  transcription and is not in this packet's commission.
- **Any satellite whose item (b) disposition reads *in*
  but whose build needs a design the record hasn't
  taken** — the draft filings in §7 are filed by the
  house in the transcription's act, and their Understand
  is house work; the Refactorer's commission is the
  unweaving, not the builds.

### Acceptance shape for the restoration as a whole

- The scope record stands in the tree, routed, carrying
  items (a)–(f) with the weighing (GR #1466's acceptance,
  verbatim in the step-22 packet §1).
- Every satellite named in item (b) has its disposition
  stated in the tree, and each *in* disposition has a
  filed carrier: #1467 (pc-offload, standing), and the
  §7 filings for the rest, filed in the transcription's
  act or standing as drafts with the reason.
- `docs/job-cycle.md` names the machinery it operates;
  a reader starting from the cycle reaches the card, the
  packet, and the flow without leaving the family's docs.
- GR #1391's acceptance stands closed or its question
  stands re-posed on #1466's face as a named disagreement.
- No meaning changed anywhere: every text the unweaving
  touches says what the records already decided, in the
  form the demo's discipline prescribes.

## 7. Proposed filings (drafts — not filed by this packet)

Each draft is conditional in the same way: it files in
the transcription's act, and only if the scope record's
item (b) disposition for its satellite reads *in*. If a
disposition reads *out*, the draft dies and the scope
record's statement of the reason is the whole of the
matter.

### 7.1 The survey handoff, carried

**Title:** Carry the survey handoff: a survey becomes a resumable task artefact

**Body:**

## The gap

The demo's survey handoff (`design/build-handoff.md`)
turns a broad survey into a task artefact a later session
resumes from without repeating the survey: `slice.py
start --handoff` validates and saves the task — intent,
decisions, selected surfaces and order, baselines, failed
attempts, open questions — and prints the User's launcher;
`slice.py open --task ID` resumes from it. The demo
census (2026-12-19, §A8) graded it **missed**: GameRight's
starter lays down a handoff *doc* as a topic, and no
surface turns a survey into a resumable task artefact.
The session-carry scope record (GR #1466) carries this
satellite's disposition at its item (b); this filing
stands as its carrier on that disposition reading *in*.

## The build

The handoff as a verb on the carried machinery: a survey
act on the slice/task surfaces that writes a committed
task artefact in `gameright doc task`'s form, carrying
the demo's field set (intent, decisions, selected
surfaces/order, relevant baselines, files/functions,
failed attempts, open questions), validates and saves it,
and a resume act that restores it into a fresh session's
card without repeating the survey. The two continuity
species stay apart, as `docs/slice.md` already teaches:
the handoff is the committed, cross-session artefact;
the session-plan is per-worktree.

## Acceptance

- A survey saved through the new act stands as a task
  artefact carrying the demo's field set, validated on
  save.
- A fresh session resumes from the artefact: its card
  seeds from the artefact's record, and the survey's
  decisions and open questions stand in the resumed
  session's kept heads without the survey being re-run.
- `docs/slice.md` (or the scope record's home) states the
  handoff beside the card, the two species' boundary
  unchanged from the demo's statement.

Row: none — door:slice

### 7.2 The session load-audit, carried

**Title:** Carry the session load-audit: a session's pre-ask reads, audited

**Body:**

## The gap

The demo's `check.py load-audit` audits what a Build
session read before its first question — the
opening-gather discipline made checkable (census §D6,
**missed**: no load-audit or session-read audit in any
GameRight package or doc, and no ruling or disposition
names it). It is the audit twin of the slice gather: the
check that the Understand actually happened before the
first ask. The session-carry scope record (GR #1466)
carries its disposition at item (b); this filing stands
as its carrier on that disposition reading *in*.

## The build

A check over a session's recorded reads — the slice
machinery's own gather record (the adjust log and the
packet's provenance) — that reports whether the session's
first question was preceded by the gather its job's
packet declares: the core bodies read, the packet built
from the maintained index, no undeclared whole-tree
reads. Bot/CI-shaped, like the demo's: a check, not a
gate a builder grades for itself.

## Acceptance

- The check runs against a real session's gather record
  and reports its verdict from the record, naming any
  pre-ask read outside the declared gather.
- A session whose first ask precedes its gather is
  reported as such; a session in form passes.
- The check stands routed with the session family's
  checks, its rule stated in the family's docs.

Row: none — door:slice

### 7.3 The Build-startup simulation, carried

**Title:** Carry the startup simulation: a session's startup, rehearsed as a specimen

**Body:**

## The gap

The demo's `design/build-simulation.md` rehearses a
Build session's startup end-to-end — the boot reads, the
packet, the first actions — in a disposable fixture, so
the startup's defects surface before a real session hits
them (census §F7, **missed**: GameRight's suites and
benchmark arms test the machinery, but no surface runs a
declared session startup *as a session* and judges the
result). The session-carry scope record (GR #1466)
carries its disposition at item (b); this filing stands
as its carrier on that disposition reading *in*.

## The build

A rehearsal act in the demo's form: a disposable
worktree, a declared task pickup walked against the
actual commands (the slice start, the packet read, the
first gather), each implied tool call checked for
supported form, defaults, output paths and expected
evidence; misleading success, dead paths and surprising
defaults flagged; mechanical doc/tool errors fixed in
the act or filed, design questions named, never decided
in the rehearsal.

## Acceptance

- A declared startup stands rehearsed end-to-end in a
  disposable tree, its walk recorded step by step
  against the commands as they actually answer.
- Every defect the rehearsal surfaces stands fixed in
  the act or filed with its evidence; unverified steps
  are named as unverified, never smoothed.
- The procedure stands in the tree in the family's docs,
  re-runnable by the next session that wants the
  startup's current state.

Row: none — door:slice
