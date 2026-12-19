---
id: reformulation-runs-check
date: 2026-12-19
kind: check
sources:
  - house coordination record: coordination/reformulation-runs-check-2026-12-19.md
---

# Reformulation checked against the simulated-runs record

**Seat:** main's desk, 2026-12-19. **Commission:** the
reformulation (`plan-reformulation-2026-12-19.md`) was written
before the simulated-runs record existed; its carry steps were
divided on the documents' framing. This check reads each
carry-touching step against the record that has since landed
(`~/workspace/gameright-chat/demo-runs-2026-12-19.md`, GR #1358,
closed) and states, per step, whether the record leaves its
division standing, changes its premise, or changes its
division — with the record's own evidence cited. Where a
premise moves, the corrected step text stands written below.
Where the record and the reformulation disagree, the
disagreement is named and left unresolved.

**Scope checked:** section B whole (steps 21–29), step 56
(section E), step 65 (section G), and the weighing where it
prices the carry (§2, Decisions 2 and 4). Step 71 is noted at
the end: outside the commissioned scope, but its text cites
the runs record, so it is checked for that clause only.

**Result, totalled:** 11 steps checked. **7 stand** — division
and premise both unchanged (steps 21, 24, 25, 26, 27, 28, 29;
two of them carry state or evidence updates, noted on their
faces). **4 move on premise** — steps 22, 23, 56, 65; corrected
texts stand in §3. **0 change division** — the record re-aims
the carry; it does not re-divide it. No step splits, merges,
or is retired by anything the playing taught. **One
disagreement** between the record and the reformulation stands
named and unresolved (§4); it sits exactly where the plan
already seats it — inside step 22's Gather.

---

## 1. The steps that stand

**Step 21 (the simulated runs themselves) — stands; state
overtaken.** The step's premise — that playing the loop teaches
what documents never said — is the record's own vindication:
the boot's message-driven shape, the launcher's refusals, and
the addons junction that "lives only in the launcher's output"
are all things "no inventory of the demo's files conveys"
(Run 1; Run 2). The record stands and GR #1358 is closed, so
the step's state moves from *In flight* to complete, and the
reformulated tally moves with it (Landed 42 → 43, In progress
8 → 7) when main integrates. One enumeration note, recorded
not corrected: the step's lifecycle list "(open, start, plan,
adjust, expand)" omits the commit, which the playing shows is
part of the loop (Run 2 faced the commit gate and produced
commit `07f7f0d3` in the scratch clone). The omission is the
commission's wording, not a defect in the step; its
consequence lands on step 23, below.

**Step 24 (pc-offload's carry, stepped separately) — stands;
evidence added.** The record confirms the step's lineage
premise from inside the playing: the interface is the demo
repo's own, and the skill is its teaching form (Run 3). Two
pieces of played evidence now price the scope question the
step waits on, and neither was in the documents' framing:
(i) the stage/run/read-back loop is one mechanical shape —
`session.py py` staged the script, ran it, deleted it
(`cleaned=True`), and `session.py summary` read the run back
capped, work "addressed by job folder and read through
summaries, never by opening raw logs" (Run 3); (ii) the read
form has a defect the carry must price — `session.py summary`
"silently shows nothing for some job folders (warnscan,
smokes, godot-import-check returned empty in the summary form
while their folders stood on disk)," so a carry that
reproduces the read form without naming this reproduces a
silent-empty failure. The step's division (separate from step
23, scope settled at step 22) is untouched; Decision 4's
stated changer — step 22 ruling the carry is the skill only —
has not fired. The one disagreement the record raises against
the reformulation's framing of this step's question is named
in §4, unresolved.

**Step 25 (the coverage instrument) — stands; one seed-row
description corrected by the record.** The step's premise —
the commissioned census as the exceptional deep audit, this
census as the account's seed — is untouched. But the record's
disagreement 2 corrects the census's description of the seed
element the account will carry as a row: the census described
the session-plan seed as "mechanically seeded from the map";
played, the seed is "seeded from *routes.yaml's door/job
entry plus the code-map's declared names*," and it carries a
Card section restating the route that no inventory itemized.
The correction belongs in the account's seed row for that
element when step 25's build writes it; the step itself does
not move.

**Step 26 (the perf-bench framework) — stands.** The runs
record does not touch the perf door. Run 2's gate experience
(a signal that proved to be an environment property of the
VM's default Python, not the tree) is evidence about gate
reading, not about the bench framework's division or premise.

**Step 27 (the GDScript law's generalized articles) —
stands.** The record touches GDScript only as played material
(per-function bodies in the packet; `bow_mode_check.gd`'s
planted cases guarding the truth the audit's documents-only
read got wrong). Nothing in it moves the law's carry, its
split, or its premise.

**Step 28 (the §E6 pre-tool denial, decision only) — stands;
one specimen added to its Gather.** Run 3 records, in
passing, that the demo's read discipline is hook-enforced:
work is read through summaries, "never by opening raw logs —
the hook enforces it, per pc-offload.md." The demo's system
therefore already contains a played instance of tool-level
enforcement standing inside the carried system, which is
evidence the ruling's Gather did not have when the step was
written. The step stays decision-only; the specimen is an
input to the ruling, not a prejudgement of it.

**Step 29 (verify GR's map-system carry, narrowed) —
stands.** Its scope is the map system; the record's packet
findings concern the session layer, which step 71 verifies.
Nothing the playing taught reaches this step's enumeration.

---

## 2. The steps that move — all on premise, none on division

**Step 22 (the scope settlement) — premise changes in
sub-item (b); division stands.** The reformulation frames the
session family's satellites — the Build session flow, the
survey handoff, the session load-audit, the Build-startup
simulation — as satellites of the card, to be stated in or
out. The record's Run 4 dissolves that framing for the
handoff: "The handoff and the session plan are different
species, and the system keeps them apart on purpose" — the
handoff is "a committed task file, the User's launcher,
cross-session by design"; the session plan is "gitignored,
same-worktree only, 'not a task file and not a survey
handoff' (its own header)"; and "a carry that merges them
into one 'session file' would lose the boundary that makes
each trustworthy" (preserve-list item 14). The handoff is not
the card's satellite; it is a second continuity species with
a tool-enforced boundary (the survey session "is stopped by
the tool, not by its discipline" — the second `--handoff` run
validates, stashes the survey edits for the fresh session,
prints the User's launcher command, and declares "THIS
SESSION STOPS HERE; it does not implement"). A scope
statement that carries the handoff *into* the card would
carry it wrongly; the question is not only in-or-out but
in-as-what. The same correction reaches steps 56 and 65,
whose satellites clauses repeat the framing. Corrected text
in §3. Two further played findings enter step 22's decision
as named inputs the reformulation did not carry: the CLI
form's citizenship (disagreement 1 — the documents state the
MCP form "as if it were the only form; the CLI form is a full
citizen"), and the summary read-form's uneven coverage (Run
3, priced under step 24 above). Neither changes the step's
division: the decision is still one decision, still GR
#1334's Gather's, still owed on this record.

**Step 23 (the session-layer build) — premise changes: the
carry's aim; division stands.** The reformulation's text
names the right components — the seeded card, "the
tool-maintained index and its maintenance verb, the packet
built from the index" — but it frames the packet as a
co-equal surface and imports, as a directed input, GR
#1347's "per-call context read's hygiene as the packet
discipline." The record's disagreement 3 corrects that
framing on played evidence: expand's 2,000,000-char budget
"never binds in practice because the *index* rations"; the
played slice's full packet ran 97 lines, 7,067 chars; "What
the demo has that the improvisation lacks is not the budget
or the packet — it is the *maintained index with a delta
log* underneath the packet… the carry should aim at the
index, not the packet." The hygiene is the index's
consequence, not a discipline to import separately. Three
further gaps between the step's enumeration and the record's
16-item preserve list, each load-bearing in the playing:
(i) **the delta log is absent from the step's text** — every
adjust lands in `_logs/gather/delta.jsonl` "with its argv
and reason, replayable by `plan --refresh`" (Run 2; item 7);
an index without its delta log is not the maintained index
the record describes. (ii) **The seed's source is
mis-stated** — "keyed on the carried map" repeats the
census's compression that disagreement 2 corrects: the seed
runs from the route entry plus the code-map's declared
names, and the route stands in three printings (routes.yaml,
the start card, the plan's own Card section), of which the
documents describe one. (iii) **The lifecycle's enforcement
surfaces are unnamed** — the step carries the card and the
packet but not the refusal posture (item 1: tools "refuse
with a named route… and never fall back silently"), the
launcher-composes property (item 2: `open`'s product is "a
prompt and a worktree, not a running session"), the
message-driven boot (item 3), routing by recognized
situation (item 4), the start card as the session's whole
working law in one output (item 5), the seed's honesty
properties (item 6: the explicit `unresolved:` list,
candidates carrying conditions, stable item IDs), the
commit gate with no quiet bypass (item 12: a passing batch
gate, or a labelled confession — `--red-gate`,
`--gate-skipped` — "that the done notice must repeat"), or
the printed-output steps (item 15: the addons junction
"exists only in `open`'s output"; a carry that drops what
the tools' output instructs "will break the gate nine
minutes in"). The division stands — one build, one carrier
(GR #1334), its seat already checking the parked draft
against the preserve list line by line; nothing in the
record argues for splitting the build. The step's state line
is also overtaken: its hold condition was step 21's record
standing and read, and that condition stands discharged on
the record's face. Corrected text in §3.

**Step 56 (DD adopts the session-card form) — premise
changes, inherited from steps 22 and 23; division stands.**
The step's adoption object is listed card-first — "the card,
its maintained index, and the packet built from the index" —
which is the framing disagreement 3 corrects: what DD adopts
is the index-with-delta-log system, the card and the packet
its surfaces. And its satellites clause ("adopt with it to
the extent step 22's scope statement carries them") inherits
step 22(b)'s dissolved framing: the handoff, if carried,
adopts as its own species with its boundary intact, not as
part of the card. The step's staging (behind step 23), its
carrier, and its fresh-adoption premise ("not a restoration
owed by a prior disposition") all stand — the record
supports the last directly: the adoption is weighed "on the
card's own evidence, including step 21's runs record," and
the record is now the strongest part of that evidence.
Corrected text in §3.

**Step 65 (WDB adopts the session-card form) — premise
changes, the same two; division stands.** Identical
corrections to step 56, with the tree-specific weight
retained. One addition from the record's own ground: the
runs were played in this tree's ancestor, and Run 2's gate
experience — the junction instruction that exists only in
the launcher's output, the signal that proved to be an
environment property — is the descendant tree's lived
evidence for why the form's enforcement surfaces, not only
its artefacts, are the adoption's substance. Corrected text
in §3.

---

## 3. Corrected step texts

In the reformulation's form. Only the clauses the record
moves are rewritten; carriers and staging stand as written
except where a state line was overtaken by the record
itself.

**Step 22 (corrected).** Settle the session carry's scope in
GR #1334's Gather, on the simulated-runs record and the
rounds' evidence: (a) pc-offload's carry — the skill, or the
interface the skill taught (the Author's ruling stands: the
mechanism and its teaching form live in GameRight; two legs'
evidence weighs toward the interface; the runs record's own
showing — the skill as a routing discipline binding the
session to the repo's instruments, one discipline printed
three ways — stands in the Gather beside that framing,
unresolved, §4 of the runs check); (b) the session family's
remaining elements, each stated explicitly in or out, with
reasons — the Build session flow (census §A5), the session
load-audit (§D6), the Build-startup simulation (§F7) — and
the survey handoff (§A8) stated in or out *as its own
species*: the record shows the handoff and the session plan
are two continuity instruments with a tool-enforced boundary
between them (committed cross-session task file, the User's
launcher, vs gitignored same-worktree continuity), so if the
handoff is carried, its boundary with the card is carried
with it, never merged into one session file, and its
enforcement (the survey session stopped by the tool, its
Ledger confession) is part of its form; (c) the build's
premise stated in the corrected form: functions distributed,
form not carried (the #550 supersession claim does not stand
as equivalence, on GR #1347's test record) — with the runs
record's refinement standing in the same statement: the form
not carried is, at its centre, the maintained index with its
delta log. The decision prices two further played findings:
the packet's CLI form is a full citizen beside its MCP form
(the documents state the MCP form as if it were the only
one), and the offload read form's coverage is uneven
(`session.py summary` silently empty for some job folders
whose files stand on disk) — an interface-scope carry prices
that defect rather than inheriting it silently. —
*Carrier: GR #1334's Gather (GR desk).* — **Gather-stage**
(the decision is owed on step 21's record, which now stands;
the documentary Gather stands complete).

**Step 23 (corrected).** GameRight carries the session layer
as the worker protocol (GR #1334), aimed at the index, not
the packet: at its centre the tool-maintained index with its
delta log underneath — seeded shallow and honest from the
route's door.job entry and the code-map's declared names
(core bodies, names-only inventories, candidates carrying
conditions, an explicit unresolved list, stable item IDs),
maintained only through its verb, every adjustment logged
with its argv and reason in a delta log a refresh can
replay, bodies bought per-function with a stated why. The
session-plan card is the index's session surface: its kept
heads (Outcome, Open questions, Changed files, Latest
results) written by hand as facts land, its Approach written
only through the tool as the edit in the order to type it,
under hard form limits, with the weighing's content as the
Approach's required substance and the card's refusal behind
it — two write disciplines in one file, the file teaching
its own rules in its header. The packet is built from the
index and is small because the index is stingy; its check
and single-candidate forms stand carried. Around the centre,
the enforcement surfaces the playing showed are the system:
the refusal posture (named routes, no silent fallback — the
base is never the fallback), the launcher that composes a
worktree and a first message and does not execute, the
message-driven boot, routing by recognized situation from
one navigation source, the start card as the session's
whole working law in one output, the commit gate with no
quiet bypass (a passing batch gate, or a labelled
confession the done notice must repeat), the steps that
exist only in the tools' printed output carried as part of
the system, and the gate's verdict kept a count with deep
reads on demand. The route stands in its three printings
(the routes file, the start card, the plan's Card section).
Generalized: no Grok Build specifics, no weekly changelog
versioning. The improvisation's useful parts, named by GR
#1347's test, enter as directed inputs as corrected by the
runs record: the weighing's content as the Approach head's
required substance, with the card's refusal behind it; the
per-call context read's hygiene understood as the index's
consequence, not imported as a separate packet discipline.
The build is checked against the runs record's 16-item
carry-preserve list line by line. Where the runs' record and
the documents disagree, the landing record names the
disagreement. — *Carrier: GR #1334.* — **In progress** (the
hold at the boundary is discharged: step 21's record stands
and has been read; the build stands substantially drafted —
five modules exercised against real addresses — and proceeds
under the preserve-list check).

**Step 56 (corrected).** DepthDriver adopts the session form
when step 23 lands: the maintained index with its delta log,
the card as the index's session surface, and the packet
built from the index, in the carried form — a fresh adoption
weighed on the form's own evidence (including step 21's runs
record, whose disagreement 3 fixes the adoption's aim at the
index), not a restoration owed by a prior disposition. The
session family's remaining elements adopt with it to the
extent step 22's corrected scope statement carries them —
the survey handoff, if carried, adopting as its own species
with its boundary against the card intact, never merged
into the card. Until then DD's standing substitute is the
dispatch skill's prose, named as such. — *Carrier: DD desk
(filing owed in the landing act of step 23).* — **Staged
behind step 23.**

**Step 65 (corrected).** The game tree adopts the session
form when step 23 lands: the maintained index with its delta
log, the card as the index's session surface, and the packet
built from the index, through the harness, no local form —
a fresh adoption on the form's own evidence, including step
21's runs record (played in this tree's own ancestor; its
disagreement 3 fixes the adoption's aim at the index). The
tree-specific weight stands on the record: this tree is the
demo's own descendant and the future Build-programme
consumer; when agent build sessions run in this tree at
scale, the form's absence is felt here first. The family's
remaining elements adopt with it to the extent step 22's
corrected scope statement carries them — the survey handoff,
if carried, adopting as its own species with its boundary
against the card intact. — *Carrier: WDB desk (filing owed
in the landing act of step 23).* — **Staged behind step 23.**

---

## 4. The disagreement, named and unresolved

**The skill/interface binary.** The reformulation frames
step 22(a)'s question — and Decision 4's stepping of
pc-offload apart from the session carry — as a choice
between two objects: the skill, or the interface the skill
taught. The runs record's playing shows a third description
that fits neither side cleanly: "Skill, card, and protocol
doc are three printings of one discipline, which is why the
system feels coherent from inside: wherever you enter, the
same rules hand you onward" (Run 3); loading the skill
"grants nothing and runs nothing; it binds the session to
the repo's own instruments… and forbids the substitutes."
On that showing, the skill is not an alternative to the
interface but the interface's discipline in teaching form,
and the slice system itself is one of the interface's
surfaces (the packet is its bounded read; adjust its
bounded write). Whether that dissolves the binary, or merely
describes how the interface's parts present to a session, is
step 22's Gather's to settle on the whole record — this
check names the tension and resolves it toward neither side.
Decision 4's own terms absorb either outcome: if the Gather
rules the carry is one discipline, steps 23 and 24 land in
one act and the mapping records it; if it rules them
separable, the steps stand as divided.

**Decision 2 (the verification split) — stands, its content
now concrete.** The record neither adds to nor subtracts
from the split's weighing. It does make step 71's clause —
"step 21's runs record stands answered where it and the
documents disagreed" — a checkable enumeration rather than a
form: the record names three disagreements (the MCP/CLI
form, the seed's source, the packet-vs-index framing), and
step 71's verification reads the landing against those
three.

**Adjacent note — step 71 (outside the commissioned
scope).** Its premise and division stand on the record; its
session-layer clause ("a session opened on a named door.job
produces its card from the map, the Approach head refuses an
unwritten weighing, the packet builds from the maintained
index") reads consistently with the corrected step 23, and
its runs-record clause is the enumeration above. No
correction proposed.

---

*— Runs-check seat, main's desk, 2026-12-19. For main's
integration act: the per-step verdicts (§§1–2), the corrected
texts (§3), and the named disagreement (§4). Nothing in this
file lands anything.*
