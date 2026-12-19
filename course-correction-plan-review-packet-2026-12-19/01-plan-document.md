---
id: plan-document
date: 2026-12-18
kind: plan-document
sources:
  - house coordination record: coordination/course-correction-plan-2026-12-18.md (the operative plan; integrations run through 2026-12-19)
---

# Course-correction plan

Written under her order of 2026-12-18 12:13 CST: "Now we need to
pause everything except the GPU chain and Signal page work, then
come up with a plan to course correct everything to work the way
it was intended to work." In her form (2026-12-18 13:46 CST):
"What went wrong. Considerations. How to fix it." The record of
how this plan got here — the audits, the round robin, the passes'
notes — stands in the chats and on the issues' faces, not in this
document.

## 1. What went wrong

The intended system stands whole in the demo repo: **one address,
and everything resolving through it.** Navigation is only
`design/routes.yaml`; a door owns a system and `door.job` selects
one part of it; gather is one packet assembled from the map;
verification is selected by the address; the automated worker
does not choose work — a status tool prints one Job file from the
map; finishing updates the map in the same act. Above all, the
tools *use* the map: the route tools resolve a door or a
`door.job` to its file and error, naming the valid doors and
jobs, on anything else. The map is a key the tools must resolve.

In the living repos it became a reference the tools may consult —
checked for its own internal consistency, never enforced where
work is gathered, dispatched, verified, or reported. How:

- **The carry-over dropped the system.** When the working system
  was lifted into GameRight as the portable harness, what arrived
  was the map's shape without its substance: doors as a doc map,
  the job half deferred in the file's own header to a named
  persona's table — five maintenance sweeps claimed by no door —
  and the workflow's executable form carrying none of it: the
  word "door" occurs zero times across all 26 of GameRight's
  skill files, and routes.yaml is named once, as context to read
  during gather. The map crossed over as a reference to consult,
  not as the key the tools resolve.
- **The adoption followed the form it was handed.** DepthDriver
  adopted routes on 2026-12-09 as a doc map, with no record that
  the job half was considered and refused. Today its routes stand
  at 23 doors with exactly one `jobs:` key in the file, on one
  door, empty; GameRight's own routes carry 22 doors, every job
  list empty.
- **A nearer key won at each boundary.** Gather packets are keyed
  on the code-map row, with the door as context; the Muse layer's
  briefs are hand-assembled on top. Dispatch's December 17
  direction was matched in its act and drifted in its
  writing-down: the dispatch skill, the house rules' gloss, and
  the heavy-job queue's `--door` flag all define "door" as
  whatever batch a desk declares, bound to nothing in the map.
- **Prove and selection are map-blind.** No suite, check, shard,
  or report in any repo is keyed on a door or row (the alignment
  audit: 24 cells, 0 aligned). Selection runs on import graphs
  and hand-kept tables parallel to the code-map, drifting from it
  with no check noticing; the game tree runs its full suite on
  every change; and no record anywhere answers "which row does
  this suite prove."
- **Reporting is map-blind.** The status flow resolves no
  `door.job`; no result anywhere is reported by door or row, so a
  red result never lands on the desk holding its address.
- **The map fell out of currency as it grew.** DepthDriver's
  `tools/carry_guard.py` runs in CI and stands in no code-map
  row; 8 files in GameRight's `docs/` have no door against the
  file's own one-per-manual rule; door counts in house records
  went stale as the map grew.
- **The December 13 ruling was made on the house's derivation.**
  She adopted door/row — "Actually, fuck the pilot. Let's just
  adopt it." — with no record comparing the proposal against the
  demo's `door.job`; the designed meaning stood elsewhere. Her
  words on it since: "Yeah, and I didn't know that at the time."
  The GUIP cure landed as documentation while she assumed the
  addressing still stood: "The door.job stuff was supposed to
  remain." And when the system was not copied: "Why didn't you
  copy it, bro? That was the ask."
- **Measurement certified the practiced form.** Prove verdict
  lines gained a door only on 2026-12-18 — after every benchmark
  number in the tree, and door only, not job. The machinery built
  to compensate for the missing address — hand-built grouping
  flags beside the map's own checks, assignment staging held in
  desk continuity, findings routed as chat messages instead of
  board state — filled the space the system was supposed to
  occupy.
- **This plan's own first form repeated the pattern,** and the
  corrections stand as its part of the record: it asked her six
  questions her words had already settled ("Most of these
  questions are retarded and make me fear the plan isn't worth
  my reading."); it carried the old setup's named things as its
  own vocabulary instead of stating them by what they do; it
  braided the claims system into the
  correction's scope ("The claims have fuck all to do with
  this."). Each was corrected on her word, in the open.
- **And its derivation repeated the carry's scoping** (the
  round robin's census, GR #1334, 2026-12-19): the inventories
  this plan was derived from were scoped to doors, jobs, and
  maps — the same scoping that dropped the substance in the
  original lift. The demo's working system is larger than the
  address system this section describes: its session layer
  (the mechanically seeded session-plan card, its kept heads
  over a tool-maintained index, the packet built from the
  index, the Build session flow that runs on them) and its
  teaching layer (the skills and law docs by which the harness
  teaches an agent its methods) stood outside every inventory,
  this plan's included. The census reads the demo whole: 76
  elements — 46 carried, 13 deliberately not carried with
  their rulings, 17 missed, the missed clustering in the
  session layer, the teaching layer, and three tool doors no
  record dispositions. §1's account above stands for the
  address system; it was never the whole of what the demo's
  working system was, and the plan's premise is corrected at
  §2 accordingly.

## 2. Considerations

The fix runs under these standing constraints. None of them is a
question this plan asks.

- **The pause stands** (her order, 2026-12-18 12:13 CST):
  everything is paused except the GPU chain (DepthDriver #2340's
  line) and Signal page work. No step in §3 starts until the
  pause lifts on her word; no step's work is staged onto the GPU
  channel.
- **The settlement is the premise, not a request.** Her words
  restored the address: `door.job` is the key the tools resolve.
  Stated plainly, this revisits the December 13 ruling — on the
  record that it was made without the demo's form in front of
  her. The row does not disappear: the address re-joins the row
  under its door. Where December 13 set the claim key, that
  stands as the ruling's own record.
- **The cure is a carry-over, carried once.** The cause sat in
  the lift into GameRight, so the cure lives there too:
  GameRight carries the demo's substance — the whole map, the
  tools resolving through it, the workflow's steps in its
  skills, verdicts and status addressed by the map, generation
  at commit time — generalized, as one carried system. Every
  consumer step in §3 is an *adoption* of what GameRight
  carries, in the carried form. A step that hand-authors its
  own local form instead repeats the cause; that à-la-carte
  shape is what failed, and no step in this plan is written in
  it. *Correction (the round robin's census, GR #1334,
  2026-12-19): "carries" in this premise is graded by the
  census's three classes, not by the plan's inventories.
  GameRight carries the map system whole; the demo's session
  layer and teaching layer and three tool doors (the game
  perf-bench door, the bake runners, the local AI tuner) were
  not carried and stand missed on the census, with GR #1334's
  build commissioned for the session layer's core and the
  round's rulings owed on the rest. A consumer step adopts
  what stands carried at its landing; where the census grades
  an element missed, no step's adoption reaches it until the
  carry lands, and the step's record says so rather than
  adopting a local form in its place.*
- **Claims are out of scope.** The claims system is the house's
  hold-an-issue overlay, a separate apparatus; the census graded
  its correspondence failure as a routing defect, separately from
  door/job. The two claims items in the blocked set (DD #2462,
  GR #1200) belong to that apparatus's own account, not to this
  plan's steps.
- **CI verifies; it does not author.** Generated files regenerate
  at commit time through a pre-commit hook and ride the same
  commit; CI checks that committed files match their sources
  (her principle, GR #1213). "github-actions[bot]. That's the
  system that should not be."
- **The benchmark record is poison** (her verdict, 2026-12-18).
  No decision rests on it, nothing waits on benchmark numbers,
  and no benchmark work is proposed. Her standing benchmarking
  stop holds: numbers re-earn only after the set-up is valid.
  The Grok Build handover (GR #820) and the Microverse gift gate
  (G-2) proceed only on evidence earned on the corrected system,
  when she calls them.
- **Acceptances are read on the material.** Her standard
  (2026-12-18): "You guys really gotta be looking at what you're
  testing." Every step in §3 completes on its material read —
  the file, the board state, the output itself — not on a tally
  or a report of it; that is what each step's completion line
  means when it names a board state, a refusal, or a check.
- **Stated by function, not by the old setup's names.** Her
  direction (2026-12-18): the named things from her old setup
  are generalized and consolidated, not carried as names — the
  plan states them by what they do (the maintenance sweeps; the
  automated worker). Recorded on GR #1224. The frozen demo's
  own texts are its history and are not a correction target.
- **The game tree's refusal stands.** WhatDwellsBelow #135
  declined routes, and its revisit trigger is that repo settling
  a door taxonomy *of its own* — an event the house-wide
  restoration does not fire. §3 touches the game tree only in
  its codemap joins and in #376's completion as the tree's
  adoption of the generation mechanism step 9 carries (step
  52), sequenced last, at the tree's own pace:
  the joins are the tree's own act on its own codemap, and what
  they adopt is the carried *forms* — citation, path-keyed
  selection, row-reporting — not another tree's taxonomy.
  WhatDwellsBelow releases January 1, 2027; nothing here crowds
  that line.
- **Her standing lines hold:** the smoke hold (no smoke results
  reach her until the new Smoke UX is done); her approval gates
  (G-2, G-6, G-7 untouched); branch protection on all repos;
  free and open source, Apache-2.0 with NOTICE; routing through
  main as her governance, which stands untouched.
- **Nothing she asked for is removed.** The one retirement is
  the autorender's authoring role, already her settled principle
  under #1213; its checking role survives.
- **One item is left to evidence, not to a ruling:** "the chain"
  in programmatic assignment (GR #1187) — the native blocked-by
  order, or the family's recorded order standing as data. Its
  shadow phase exists to settle the reading on evidence; it
  returns to her only if the evidence cannot. Its live flip
  remains hers.
  *Correction, 2026-12-19 — marked in place, per this
  packet's discipline:* the last sentence above stands
  superseded by the Author's release-rule correction
  (2026-12-19 06:57 CST): a clean shadow pass flips live
  in the act without her approval, reported as a status
  line; only an unreliable pass reaches her as a
  decision. See the correction note at step 20 below.
- **The blocked set stands blocked** until the settlement's
  steps land; the dispositions in §3 take effect as they land,
  and nothing blocked is worked meanwhile. The paused set
  resumes from its recorded points when the pause lifts.

## 3. How to fix it

Staged around the bottleneck, ordered by the cause, and shaped
by it: the drift began in the carry-over — the working system
translated into GameRight as a schema, a template, and a
deferral, and DepthDriver adopted following GameRight's form —
so the cure is a carry-over too. GameRight carries the demo's
substance, generalized, as one system; every step after that is
an adoption of what it carries, in the carried form, never a
fresh local authoring. (Her corrections: on the order,
2026-12-18 13:56 CST — "I don't see how your 'How' can start at
DepthDriver when the root cause would have to be in not
carrying over the proper stuff into tge GameRight repo in the
first place." ("tge" as transmitted.); on the count, 13:51 CST —
"Bro. 40 was just a random number, not a target. It should take
as many steps as it takes."; and on the reassessment itself,
14:04 CST — "Okay... Did you reaccess the entire plan around
that fundamental change?" The steps divide as the acts divide;
the count is an outcome, not a target. Each step's completion
reads as a board state, a tool refusing, or a check running —
never as a report's word.)

The steps below stand re-derived from the ground-up
reassessment she commissioned at 14:12 CST — "Yeah, so
EVERYTHING needs to be reacessed from the ground up." — on its
four inventories: DepthDriver's (HQ; nine findings filed, DD
#2471–#2479, grades on the standing faces), GameRight's (23
items; seven filings, GR #1226–#1232, grades on seven carriers),
the game tree's (sixteen items, filed whole as WDB #396), and
the house slice (main's own; ~/workspace/coordination/
house-slice-inventory-2026-12-18.md). Steps the inventories
found already standing in the carried form stand as they were;
the re-derivation note at this document's end records what
entered, what was amended, and what was checked and left.

**GameRight carries it — the carry-over made whole**

1. State the settlement on the record: the address is restored;
   `door.job` is the key the tools resolve, and GameRight
   carries the system the address belongs to. (This plan is the
   act; the steps below start when the pause lifts on her word.)
2. GameRight carries the whole map: its routes stand filled —
   every door carries `jobs:`, each door's jobs named as
   subordinate parts of its system, in the demo's form,
   generalized — as the harness's own substance, the form every
   consumer adopts.
3. GameRight's starter carries the whole map (GR #1232): its
   skeleton writes filled routes — doors with their jobs, the
   standing jobs placed — and its charter stands true of what
   it writes, so no adopting tree inherits the drop.
   *Correction of authority (Vira, 2026-12-18 21:03 CST: "The
   GameRight starting set is just an example, btw."): the
   starter is a worked example of the carried form, not a
   standard — it demonstrates the form; the schema and the map
   govern. An adopting tree derives its own doors from its own
   systems; nothing is graded against the example, and no
   project is expected to need the same doors.*
4. GameRight carries the standing jobs: the five maintenance
   sweeps stand in its map as the standing-jobs section, named
   by their function.
5. GameRight's map stands current: the 8 undoored `docs/`
   manuals given doors, or the file's rule corrected to name
   them as exceptions (GR #1201's currency half; its jobs half
   lands with step 2).
6. GameRight's skills carry the system's steps: gather by
   packet, dispatch by the map's batches, prove by the job's
   mapped checks — written into all 26 skill files, so the
   workflow a worker follows is the system GameRight carries
   (GR #1226).
7. GameRight's prove carries the address whole (GR #1227): its
   verdict lines carry `door.job` (GR #1008's door-only form
   completed) and its selection keys on the address — the
   verdict and selection forms consumers adopt.
8. GameRight's status flow resolves through the map it carries:
   counts and red results readable by door, the door axis
   standing in the packet — the reporting form consumers adopt
   (GR #1228's code half).
9. GameRight carries generation at commit time (GR #1213): the
   pre-commit hook that regenerates a tree's generated files
   from their sources, riding the same commit — the mechanism
   consumer trees adopt.
10. GameRight's CI stands in the carried form: verify-only —
    CI checks that committed files match their sources and
    authors nothing; no bot-authored commits, no bot-authored
    PRs.
11. Cure PR #1220's file-cap red inside the PR — the pair's two
    unbanked growths banked as declared raises.
12. Land the changelog pair from its recorded resume point
    (GR #1216 + #1212): the changelog discipline as a carried
    GameRight capability, its requirement a toggleable option
    per repo (GameRight's own tree on), held entries excluded
    from the release-mode no-pending rule — the form consumer
    trees adopt by configuration, not by local invention.
13. Retire the autorender's authoring role; its checking role
    stands as the surviving form.
14. Retire the benchmark record's standing summaries (GR
    #1231): the five summaries come down, and their entry comes
    out of the autorender's per-push regeneration set — the
    poison record stops being re-rendered.
15. Revert the Actions create-and-approve setting (GR #1150):
    workflow permissions back to read, the power to approve PRs
    off, by the route that granted it.
16. Revert the fork-PR approval policy to the standing form the
    settings record shows before the relaxation.
17. The Signal page's door field (GR #1157) resolves from the
    map GameRight carries — and the field's supply chain takes
    the carried meaning in its own shipped text, which today
    states the substitute verbatim (GR #1229) — inside the
    continuing Signal line, on its own order.
18. Narrow the board reconciler (GR #1140/#1181/#1183): the
    map's own checks carry map state (an unrouted doc, an
    unmapped file, an undecided row); its grouping flags shrink
    to the triage classes that are truly board state (spent
    links, unnamed blocks) — and the grouping that stands reads
    the map's doors, not label prefixes that share no names
    with them (GR #1230).
19. Carry programmatic assignment's inputs as board data — the
    successor declarations standing as data, not held in desk
    continuity (GR #1187).
20. Run the assigner in shadow; the reading of "the chain" is
    settled by its evidence, and the live flip remains hers.
    *Correction, 2026-12-19 — marked in place, per this
    packet's discipline:* step 20's last clause above
    stands superseded. On the Author's correction
    (2026-12-19 06:57 CST) the flip follows her release
    rule: the shadow proves itself on a few tests, and a
    clean pass flips live in the act without her approval,
    reported as a status line; only an unreliable pass
    reaches her as a decision. The living plan's step 20
    stands in that form (amended 2026-12-19 07:34 CST,
    both instances); GR #1187's terms stand amended on
    its face (comment 7867430860). This snapshot predates
    the fix and is read under this note. Grok Bot's
    outside review (PR #1383) caught the stale text; its
    second look caught that the correction stood only in
    the packet's index, not marked here.
21. The house's dispatch skill takes the carried meaning:
    "door" means the map's doors, and a batch that is not a
    door is called a batch.
22. The house rules' door entries take the same carried
    meaning — both of them: the batching entry's gloss and the
    standing-triage entry's "task or door" phrase (the house
    slice's item 1).
23. The heavy-job queue's `--door` flag takes the same carried
    meaning.
24. Main's ledger re-keys on the address (the house slice's
    item 5): work stands tracked by `door.job` as the carried
    map lands; the desk key retires to a routing fact.
    Routing-through-main stands as her governance, untouched —
    it is the ledger's key that changes, not the governance.
25. The status report form gains the door axis (the house
    slice's item 4; GR #1228's form half): the template she
    reads resolves counts and red results by door, in the form
    step 8's packet supplies.
26. Verify GameRight: its routes read back whole and its `docs/`
    listing and doors agree, or the exceptions stand named in
    the file; a fresh adoption derives its doors from its own
    systems and carries filled routes in the carried form,
    read against the schema and its own map — never against
    the starter example's set (her correction at step 3); the skill texts read back carrying the address
    steps, read in place by the accepting seat; a prove verdict
    line on a real PR carries its `door.job`; the status packet
    prints its door axis; a generated file's regeneration rides
    its worker's commit, and no bot-authored commit stands on
    main for it; the changelog gate obeys the toggle in both
    positions; the five benchmark summaries stand nowhere in
    the tree or its regeneration set.

**DepthDriver adopts what GameRight carries**

27. DepthDriver adopts the carried map form: its routes stand
    filled from what GameRight carries — every door carrying
    `jobs:`, its jobs named under the carried schema, not
    authored fresh against the demo.
28. DepthDriver's organization layer re-derives onto the
    carried address (DD #2471): `design/issue-organization.md`
    restated — the address, not the row, is the work address —
    the sorter deriving door-first from the map, and `route.py`
    routing by the address; the documents that constitute the
    substitute take the carried form.
29. Map `tools/carry_guard.py` in DepthDriver's code-map
    (DD #2366) — the map-currency act the carried form requires.
30. Close DD #2461 as #2366's duplicate.
31. Close DD #2463 when every door in both files carries the
    `jobs:` key — filled, or stated empty with its reason.
32. Close DD #2465 when the jobs build lands; it converts into
    steps 2 and 27 and closes on their evidence.
33. Close DD #2460 on the adoption's evidence: DepthDriver's
    filing keys on the address the carried map holds.
34. Read DD #1949, #1931, #1930, #1923, #1909 against the map
    work; close each on evidence where its work stands done,
    naming the superseding step on its face; carry where live
    work remains. Nothing in them is deleted.
35. Close DD #1906 as superseded when the map is re-derived,
    her benchmark verdict named on its face.
36. DepthDriver's gather adopts the carried packet form:
    packets assemble by `door.job` — the map's own assembly for
    that address — and a multi-system job's packet lists every
    system it touches. *Census note (2026-12-19): what this
    step adopted is the assembly form — the per-run packet the
    flow's Gather derives from the tree's declared sources.
    The demo's other packet form, the packet built from a
    maintained session index (the census's §C6, graded
    missed), is GR #1334's build; DepthDriver's adoption of
    the session-card form when it lands is not yet a step, and
    stands named in the round robin's HQ pass below so the
    integration can step it rather than discover it.*
37. DepthDriver's prove verdicts and reporting adopt the carried
    verdict form: `door.job` on its results, so a red result
    lands on the desk holding that address's work.
38. DepthDriver's suite-to-address record stands in the carried
    form (DD #2367): every suite names the row it proves, in
    the record shape GameRight carries.
39. DepthDriver's hand-kept test tables are derived from the
    map, or checked against it by the carried agreement check
    standing in CI (DD #2368) — converting that drift from
    silent to loud; `prove_rules.yaml`, the hand-kept selection
    surface #2368's face never named, stands inside this step's
    scope (DD #2474).
40. The feeder's route names resolve against the carried map
    (DD #2473): the queue's failure-scoping key is read from
    the map it names, or the job refuses — no address-like key
    stands unresolved by any tool.
41. The Studio's three forms resolve to the carried one
    (DD #2477): the SPA, the legacy tree, and the demo's
    mirrored API stand as one form, in the shape step 54's
    resumed build (DD #2456) first lands.
42. The probe suite's hop inventory re-derives as the carried
    forms land (DD #2479): its named forms read against the
    carried forms, and re-stated where they name the
    substitute.
43. DepthDriver's CI adopts the carried verify-only form (DD
    #2478): its carry workflows' unchecked landings on main are
    cured, and its required contexts cannot read green without
    running — this tree's adoption of the form steps 9–10
    carry, and the correction's largest unadopted surface
    until it lands.
44. The tuning corpora's record form carries the declaration
    (DD #2475): a specimen's record gains the slot for the
    declaration the chain settles against, and a mark for a
    property no read reaches — riding #2340's excepted line,
    sequenced before the specimen-list write, so that write
    does not bake the broken shape into the meter's list.
45. Close DD #2464 when no standing record carries a fixed door
    count as its text; counts are derived, never fixed.
46. Verify DepthDriver: its routes read back whole; the
    load-graph check passes on the merged tree; the code-map
    check passes with carry_guard standing in a row; the
    organization layer reads back on the carried address; a
    gather packet for a named job is produced by the packet
    tool from the map, not pasted from a brief; a prove verdict
    line carries its `door.job`; the suite-to-address record
    answers, for a named suite, which row it proves; the
    table-agreement check (or derivation) runs and passes in
    CI; a feeder route name resolves against the map or the
    job refuses; DepthDriver's CI contexts read as running,
    not as green-without-running.

**The game tree adopts the carried forms, on its codemap's terms**

47. The game tree's citations re-earn in the carried citation
    form (WDB #373; WDB #396's re-earn): its suite files cite
    their codemap rows — the suite files under tests/ (the
    *_check.gd suites and the test_*.py suites), from 17 of 48
    uncited to cited, each
    citation read by the accepting seat against the row it
    cites — and the design-doc citation practice re-earns
    across the tree's design files, from 16 of 41 citing
    toward cited, the count read back at step 51.
48. The codemap joins the board and CI (WDB #394), selection
    keying on its paths in the carried selection form rather
    than running the full suite by default; failures report by
    row; and the codemap is consumed in its own tree — the
    tree's tools resolve through it, a shot tool of its own
    among them (WDB #396's core item). The step carries #394
    whole: with the joins, the check surface gains its single
    manifest in the carried form (the generated workflow set as
    the manifest, the tree's recorded deviations named in it),
    the codemap's header is made true of the tree it heads, and
    the board's blocked-label population is read against the
    native blocked-by state and cured to match.
49. The game tree's caps and changelog complexes adopt the
    carried forms (WDB #396): the hand-built layer from the
    pre-carry era re-derives — the changelog complex onto the
    capability step 12 carries, the caps complex in the carried
    form, the tree's recorded deviations named in the manifest
    step 48 carries.
50. Settle the affected-tests verdict's consumption with the
    codemap-keyed selection it gates (WDB #372).
51. Verify: a game-tree PR's checks select by the codemap's
    paths; a failure report names its CM- row; the design-doc
    citation count reads back against its 16-of-41 base, and
    the suites citation count reads back on its stated
    population against its 17-of-48 base.
52. Complete WDB #376's witness as the game tree's adoption of
    the mechanism step 9 carries: the witness completes in
    #1213's form when that step names the consumer mechanism;
    no separate cure is built for it.

**What resumes, named — not correction steps**

53. DD #2392 resumes from its preserved Gather when the pause
    lifts, Attempt 002 behind it, as before.
54. DD #2456 resumes from its recorded point, its draft PR
    standing.
55. GR #1192's merge is taken from its recorded resume point —
    its PR stands open, mergeable, 24/24 green — when the pause
    lifts.
56. GR #1181's live-proof cycle and bookkeeping pair run from
    their recorded resume point.
57. The GameRight clearance programme resumes in its own order
    when the pause lifts, re-read against the settlement where
    it touches the address.
58. The game hub's census adoption sequence resumes in its own
    order, likewise re-read.

The signal chain's filed gaps (GR #1204–#1208 and kin) stay in
the Signal family's own order, inside its continuing line.

**Reassessment pass — the game hub (2026-12-18):** every
game-tree step (37–41, 47) and every game-tree-facing claim
checked against the carry-over premise and the board's live
record. The steps stand in adoption form throughout — the joins
adopt the carried forms onto the tree's own codemap, and #135's
refusal stands exactly as it left it (§2's consideration states
it in the issue's own terms). The blocked set's four game items
stand verified live at this pass (#394, #373, #372, #376, each
open and blocked with its bar named), and all four are carried
by the steps: #373 by step 37, #372 by step 39, #376 by step 41,
#394 by step 38. Two corrections of completeness, written in
above: step 38 now carries #394 whole — its manifest, header,
and blocked-label items named beside the joins, where the step
had enumerated the joins alone — and §2's game-tree
consideration now names step 41's mechanism adoption beside the
joins, where it had said the joins only. No game-tree fact in
the plan failed its live read, and no step needed restating out
of build form. Count correction at the pause's lifting (the
game hub, 2026-12-18): step 47's design-doc base stood as "17
of 199" in this note's source inventory (WDB #396, item 3) —
the 199 counted the tree's 157 changelog fragments as design
files. The design docs proper are 41, of which 16 cite a row;
steps 47 and 51 now carry the true base, and #396's face is
corrected in the same act.

**Re-derivation from the ground-up reassessment (main,
2026-12-18):** §3 stands re-derived from the reassessment's
four inventories, at main's pen. Step numbers in the passes'
notes above refer to the numbering at their writing; the steps
stand renumbered here as the acts divide. What entered: the
starter as a carry obligation (step 3, GR #1232); the benchmark
summaries' retirement (step 14, GR #1231); DepthDriver's
organization layer (step 28, DD #2471), its CI adoption (step
43, DD #2478), the tuning corpora's record form (step 44, DD
#2475), the feeder's route names (step 40, DD #2473), the
Studio's three forms (step 41, DD #2477), and the probe
inventory (step 42, DD #2479); the game tree's caps and
changelog complexes (step 49, WDB #396) and its codemap's
in-tree consumption (inside step 48); main's ledger key (step
24) and the status report form's door axis (step 25), the house
slice's two gaps. What was amended in place: prove's selection
joined its verdicts (step 7, GR #1227); the Signal supply
chain's own text (step 17, GR #1229); the reconciler's grouping
re-keyed onto the map's doors (step 18, GR #1230); both house-
rules entries named (step 22); `prove_rules.yaml` named inside
the table step (step 39, DD #2474); the game tree's citations
carried as a re-earn across its design files (step 47). What
was checked and left: the inventories' remaining grades ride
the steps and faces they already stand on (DD #2472's
disposition stays in the claims apparatus's own account, per
§2; DD #2476's re-earn rides #2340's line with the VL family;
the game tree's stands and the house slice's stands needed no
step). The count stands at 58 — an outcome of the acts
dividing, not a target.

**Figure audit (main, 2026-12-18, on her rule of 15:11 CST —
"Any time you hit something like that, stop building the plan,
audit the plan for similar issues, integrate any findings into
the plan, then resume building the updated plan."):** the
occasion was the hub's citation count (17 of 199), which proved
wrong in its base — it had counted the tree's changelog
fragments as design files — and which this plan had taken up
unverified; the hub's own correction (16 of 41) stands in steps
47 and 51. Every other figure of that class in this plan was
read against its live source (fresh clones of origin/main:
GameRight bdf585f, DepthDriver ed59c1c; the game tree at its
hub checkout cb52cf4; Cutter's audit on disk). Verified as
stated: the word "door" zero times across GameRight's 26 skill
files; DepthDriver's routes at 23 doors with exactly one
`jobs:` key, empty; the 8 undoored `docs/` manuals; the
maintenance table's five sweeps; the benchmark record's five
standing summaries; the alignment audit's 24 cells, 0 aligned.
Verified with its reconciliation recorded: GameRight's routes
carry 22 doors, of which 21 carry `jobs:` — every one empty —
and one omits the key, which is the inventory's "21 doors at
jobs: {}, one omitting" read whole; §1's "every job list
empty" stands on that read. One figure failed: step 47's
suites count, "22 of 54 uncited," whose population was never
stated and which no natural population reproduces — on the
population now stated in the step (the suite files under
tests/: 20 *_check.gd and 28 test_*.py) the live count is 17
uncited of 48, and steps 47 and 51 stand corrected to it. The
plan resumed building on the corrected text the same day.

**Reassessment pass — the evening's execution (main,
2026-12-18, on her word: "Reaccess the plan."):** every step
read against the live boards and the evening's corrections
(issue states read 21:10 CST; the two settings read through
the workflow-permissions route the grants used). Where the
plan stands: 14 of 58 steps landed outright (GameRight's
carries 1–7, 11, 12; DepthDriver's 44; the resumes 53–56),
and step 47 stands landed in substance, its remainder exactly
the eight named suite gaps riding step 48. In flight and
seated: step 8's code half (GR #1228), step 9 (GR #1213, its
landing sequence running; steps 10 and 13 ride it), step 14
(GR #1231), step 27 (DD's routes fill), step 49's Gather,
steps 57 and 58 in their orders. Open and unseated with no
bar named: step 17 (GR #1229, next in its desk's order) and
step 18 (GR #1230). The blocked set verified open and
holding as designed: DepthDriver's adoption block behind
steps 27–28, the game tree's four (#373, #394, #372, #376)
with their bars named, GR #1200 in the claims apparatus's
own account per §2. No step's premise failed its live read;
§1's account stands, and §2's pause consideration is spent —
the lift was her word at 15:06 CST and the steps are
executing under it.

What the reassessment finds, in the order it matters:

- **Six steps stand ownerless in practice, and five of them
  are main's.** Steps 15 and 16 — the two settings reverts —
  verified still unexecuted at this pass (workflow
  permissions read `write`, the power to approve PRs reads
  on, the fork-PR relaxation in force): minutes of work,
  granted by main's route, carried in no desk's order, never
  seated. House steps 21–24 verified by read in their drifted
  forms (the dispatch skill's door still reads as the desk's
  batch; the heavy queue's `--door` still takes desk names as
  free text, its own doc examples among them; the house
  rules' two entries unamended; main's ledger still keyed by
  desk) — unblocked since step 2 landed and never dispatched,
  because their owner is main and main staged the desks'
  steps first. The plan named no staging owner for its own
  house steps; that is a defect of the plan's execution
  shape, recorded here, and the steps are main's to execute,
  not to re-route.
- **The plan assumed landings refill their seats; tonight
  they did not, until she poked.** Step 27 stood unseated a
  hundred minutes after its bar lifted; at her correction
  (20:58 CST — "We SHOULD have more active seats. That we
  don't is the issue.") the pools read HQ 1 of 3, the hub 0
  of 3, GameRight 4 of 5, against boards holding the plan's
  next steps unblocked. All desks stood at cap by 21:01 on
  her correction. The dispatch form's successor rule exists;
  nothing in this plan named who watches the refill between
  landings. Recorded as the same execution-shape gap as the
  item above: staging is a standing act, not a property of
  the plan's text.
- **Step 27's numbering bit its first dispatch.** HQ's fill
  named the organization-layer build (step 28's carrier, DD
  #2471) as the adoption head; the seat's Gather read its
  conditions live, found step 27 unlanded, and stood down
  rather than build on the unfilled map. The plan's steps
  stand as written — the confusion was in the reading, not
  the text — and the sequence stands explicit here: step 27
  lands, then step 28's build re-stages behind it.
- **The Signal family's own order absorbed the evening's
  three filings** as §3's closing line provides: worker
  identity not canonical in the state (GR #1282, from her
  captures), the boot-recovery trigger's cadence (GR #1283,
  amending GR #951's arrangement on her tap), and the
  standing worker-set reconciliation (GR #1285). No plan
  step changes for them; step 17 rides the same line in its
  order.
- **Step 3's authority correction stands written into the
  step** (her ruling, 21:03 CST): the starter is a worked
  example of the carried form, not a standard. The desk's
  sweep found no surface grading against it; the one close
  surface (the re-run refusal) stands judged on GR #1232's
  face, and the descriptions cure is filed as GR #1288.

**Round-robin reassessment (commissioned by the Author,
2026-12-19 04:46 CST — "Reaccess the plan from top to bottom
in a round robin"): the coverage gap and the census.** The
occasion: the demo's slice system — the loop's machinery, the
mechanically seeded session-plan card that forced the
Understand before code — stood in neither GameRight nor
DepthDriver, and no inventory of 2026-12-18 had graded it:
the four inventories were scoped to doors, jobs, and maps,
and the session layer fell between them. Filed as GR #1334
(GameRight carries the slice form as the worker protocol,
generalized; the improvisation tested first as GR #1347, its
record standing, act 2 seated). The round's instrument is the
GameRight desk's census of the demo's whole working system
(~/workspace/gameright-chat/demo-census-2026-12-19.md): 76
elements — 46 carried, 13 deliberately not carried with
their rulings cited, 17 missed — the missed clustering in
the session layer (§C2–§C6, §A5, §A8, §D6, §F7), the
teaching layer (§E8, §E9, §F3), and the unrecorded tool
doors (§D20, §D21, §D29), with §F6 the sharpest single miss:
coverage.md, the demo's standing instrument for noticing a
missing piece, itself missing.

The round's state at this note: the census stands complete
(05:00 CST). DD's leg was dispatched at 05:38 — the census
reached main at 05:00 and main did not pass it on in the
act; the delay is main's, recorded here because it is the
round's own specimen of the staging failure the plan keeps
naming. The WDB desk's leg was commissioned at 04:46 and staged
the same hour; its release waited on the same pass — HQ's
leg reached main and main did not pass it on in the act
either (released 05:52 CST), the round's second specimen
of the same delay, named by main itself. The WDB desk's leg
stands executed below; main's integration closes the round.
Main's house-slice leg stands executed in this note:

- **The house's continuity forms are the improvisation's
  home.** The house slice graded the memory indexing
  "re-derive, in her court" on the address axis alone. The
  census adds the session axis: the house's continuity is
  hand-maintained prose with no maintained-index form (the
  #1347 test's specimens are the desks' own continuity
  files; main's memory system is the same shape at one
  remove — its index re-derived by background passes and
  attention, no verb able to say which lines are stale).
  When #1334's worker protocol lands, the house's
  continuity forms are its first consumer question: adopt
  the card form, or stand named as a deliberate house-layer
  exception with its reason. This leg names the question;
  it does not decide it.
- **Steps 21–25 re-read against the census.** Step 21's
  scope is amended in place by an input it did not have:
  the dispatch skill it re-derives is the improvisation's
  prose half, and #1347's debt record is its evaluation —
  the re-derivation reads that record, and reckons with the
  protocol the skill will sit under when #1334 lands.
  Steps 22, 23, and 25 stand as written. Step 24 stands,
  sharpened: the ledger's key is desk and chat because no
  address resolves the work *and* no session artefact
  carries it; the re-key's full form waits on both the
  address and the card.
- **The round's closing question is the coverage
  instrument.** Every inventory this house has run —
  2026-12-18's four, this census — was commissioned after
  an incident, most of them after the Author found the gap
  in use. The demo's form was a standing phase checklist for finding
  gaps in the live build (design/coverage.md, "Read when:
  complete-checklist audit, absent-system survey"); the
  per-release, against-a-named-source form is round robin
  2's generalization of its function onto the harness,
  adopted in that round's leg below — the demo's text does
  not carry the cadence or the source account, and the
  plan does not attribute them to it. (Corrected on round
  robin 2 leg 1's evidence, 2026-12-19.) The
  round closes when the plan carries its standing form: a
  coverage pass over the carried system against its source,
  on a cadence, in the reconciler family's keeping — or the
  round rules, on the record, that the commissioned census
  repeated is the instrument. Until one of those stands,
  the next coverage gap is discovered the way this one
  was: by her.

**Round-robin reassessment — DD's leg (2026-12-19, on her
commission of 04:46 CST):** the plan re-read against the
GameRight desk's census of the demo's working system (GR
#1334; 76 elements: 46 carried · 13 deliberately not carried
with their rulings · 17 missed), for DepthDriver's adoption.
The census stands at
~/workspace/gameright-chat/demo-census-2026-12-19.md; this
pass's findings are integrated above (§1's scoping bullet,
§2's correction to the carry premise, step 36's census note)
and recorded whole here.

- **No DepthDriver step's premise failed the census.** Steps
  27–46 adopt the map system, and the census grades that
  system carried — the routes and declaration taxonomy (§B1),
  the code-map (§B2), the prove umbrella and its rules data
  (§D5, §E1), generation at commit time (§D1/§D4), the doc
  system (§B4–§B6). The failure the census names is not in
  the steps but in the frame they were derived under: §1's
  "the intended system" was the address system, and the
  demo's system was larger. The corrections stand in §1 and
  §2 in place, per her 2026-12-18 rule — a defect found in a
  plan stops the plan, the plan is audited for its class, the
  findings integrate, and building resumes from the updated
  plan. The class here was inventory scoping, and the audit
  is the census itself.
- **The session layer (§C2–§C6, §A5, §A8, §D6, §F7 — all
  missed):** DepthDriver adopts through the harness, as its
  other carries land — no DD step builds a local form of the
  card, the seed, adjust, or expand, per §2's rule against
  à-la-carte adoption. Until GR #1334's build lands, DD's
  standing substitute is the one the census's closing names:
  the dispatch skill's prose (the brief form, the weighing
  clause added 2026-12-19) — prose standing where the demo
  put a card. DD's adoption of the card form, when the carry
  lands, is unstepped and stands named at step 36 so the
  integration steps it. The family's satellites grade the
  same way for DD: the load-audit (§D6) is the check that a
  session's Understand happened before its first ask — DD's
  Gather discipline is prose in the dispatch skill today —
  and the startup simulation (§F7) rehearses the session
  this layer serves; both reach DD through the same carry.
- **The teaching layer carries two DD-named items.**
  (1) *The isolated-media skill set (§E9, missed):* the
  method — produce on white, key, then composite — is
  DepthDriver's own product substance; its door stands
  carried (§D19) and its library with it, but the skill set
  that teaches an agent the method stands nowhere, in
  GameRight's bundled set or in DD's own custom skills (which
  cover dispatch, triage, and continuity review — not the
  media method). The agentic loop found DD #2505's keying
  corruption by running into it; a taught method is the form
  that knowledge was supposed to travel in. The set's
  natural owner is this desk, as the method's owner, whether
  it lands as GameRight bundled skills or DD-local; the
  disposition is the round's to make at integration, and
  this leg names DD as the standing volunteer and the
  method's evidence base (the attempts' records). (2) *The
  pc-offload skill (§E8, missed):* the house operates this
  exact pattern as machinery around GameRight — DD's laptop
  queue and the heavy-job queue with its spill are the daily
  instance, and the chain-precedence build (GR #1326) is
  hardening it this week. The element missed is the skill,
  the shippable teaching form; DD's practice is the specimen
  the packaging would be written from. No DD step stands
  against it; it is named for the integration.
  *Disposition and correction (the Author, 2026-12-19
  05:40–05:44 CST, at the integration):* her ruling — "I
  figure a lot of those PC offload things should be in
  GameRight instead of DD." The mechanism and its teaching
  form live in GameRight; DD's live lane operation is
  untouched; the build's Gather scopes her "a lot of"
  honestly. **And this leg's framing stood inverted, and is
  corrected on her word:** pc-offload is demo tooling that
  was supposed to be incorporated into GameRight, and it
  predates anything that became DepthDriver by months —
  DD's queue is its descendant, not its source, and the
  specimen the GameRight form is written from is the demo's
  own. The dates, verified by main: the demo's pc-offload
  skill carries git history from 2026-09-16/17; DD's
  laptop-queue material dates to 2026-12-09. Her fuller
  statement of the miss stands for the integration, in her
  words (2026-12-19 05:43 CST): "The fundamental fuck up
  this time: pc-offload was basically a tooling interface
  for everything that became GameRight." The loss is
  architectural, not a missing skill: the tools crossed
  into GameRight, the interface they ran against did not,
  and the house's queues are piecemeal re-implementations
  of it built without knowing.
  §E8's grade as a missed skill stands; what the element
  *is* is larger than the grade's wording, and the
  integration carries it at its true size.
- **Examined for DD and found not DD's:** the game perf-bench
  door (§D20), the bake runners (§D21), and the local AI
  tuner (§D29) — all missed, none dispositioned anywhere —
  are game-layer subjects: their benches, bakes, and balance
  data belong to a game tree, and DD's own analogues already
  stand in its native surfaces (its imaging tools, its
  #2340 tuning programme, which tunes instruments, not
  balance). The GDScript law (§F3) is likewise the game
  tree's. These stand for the WDB desk's leg to weigh as the game
  tree's adoption question; this leg records only that DD
  claims no adoption of them and builds no local form.
- **The coverage checklist (§F6, missed) is DD's instance
  too.** The demo carried a standing instrument that asks
  what the source system has that the carried one doesn't;
  GameRight doesn't, and neither does DepthDriver — DD's
  derived-surfaces census of 2026-12-15 was its one-shot
  version, and every inventory since (this plan's included)
  was commissioned per incident, which is the census's
  closing point in DD's own history. If the round stands the
  instrument up in the carried system, DD adopts it as a
  consumer on the same terms as its other carries; the leg
  names DD's want of it rather than building a local one.
- **What this leg did not find:** no carried element the
  census grades carried that DD has failed to adopt beyond
  the steps' own standing record; no DD step whose text the
  census falsifies (step 41's shape question was answered on
  its face this night from its own record, a separate act);
  and no missed element whose cure is a DD-local build under
  §2's rule. The WDB desk's leg stages behind this one; main's
  integration closes the round.

**Round-robin reassessment — the WDB desk's leg (2026-12-19,
on her commission of 04:46 CST):** the plan re-read against
the census for the game tree (WhatDwellsBelow), this desk's
own reads taken live from both trees at the leg's staging
and re-read against the census's item list at its release.

- **No game-tree step's premise failed the census.** Steps
  47–52 and 58 adopted the carried forms — caps, changelog,
  the codemap on the tree's own terms, selection,
  commit-time generation, the ship declaration — and the
  census grades those systems carried (§B1–§B6, §D1–§D5,
  §D23, §E1–§E2). As with DD's leg, the failure is in the
  frame the steps were derived under, not in the steps:
  every game-tree inventory of 2026-12-18 was scoped to
  doors, jobs, and maps, and the session layer fell between
  them in this tree too.
- **The session layer (§C2–§C6, §A5, §A8, §D6, §F7 — all
  missed) is this tree's birthright and its absence.**
  The demo is this game's own earlier form; the slice
  system was its Build programme's loop. The new tree's
  sessions run on the house's dispatch skill — briefs as
  prose, GUIP as prose — with hand-maintained continuity
  files per chat: a different answer to the same need,
  built house-side, never reconciled against the demo's
  in-tree system until this census. Verified live at the
  leg: no slice.py, no session.py, no session-plan.md
  stands anywhere in the game tree. The tree adopts the
  card form through the harness when GR #1334's build
  lands — no local form, per §2's rule — and its standing
  substitute until then is the one the census's closing
  names: the dispatch skill's prose, continuity files
  standing where the demo put a maintained index. The
  adoption is unstepped and stands named here so the
  integration steps it; the tree-specific weight is that
  this tree is also the future Build-programme consumer —
  when agent build sessions run in this tree at scale, the
  card's absence is felt here first. The family's
  satellites (the Build flow doc, the survey handoff, the
  load-audit, the startup simulation) ride the same carry
  and the same adoption.
- **The four elements DD's leg left to this one, weighed as
  game-layer subjects:**
  - *The perf-bench door (§D20, missed):* the game tree
    has no perf-bench tooling at all (verified: tools/
    holds no perf or bench surface). Missed for this tree
    — and no consumer stands yet: the game's perf phase
    has not opened (content generation stands M2-gated;
    the January ship is the current build line). The want
    stands named with its trigger: when the game's own
    perf work opens, the door is adopted in its carried
    form if the harness has it by then — the phase does
    not open bench-less by default, the way this tree's
    session layer stood absent by default. No local build.
  - *The bake runners (§D21, missed in GameRight):* **not
    a miss for this tree — a scope call, on evidence.**
    The new game's art pipeline is DepthDriver's export,
    not renderer bakes: the graphics-rebuild rule
    (2026-12-11) made the demo's content reference-only,
    and the tree carries no bake stamps, no baked data,
    no runner-shaped hole (verified live: no bake
    machinery stands in the tree; §D22's carried check has
    no subject here). The demo's bakes produced the demo's
    art; this tree's equivalent production is the DD
    content pipeline. What would change the grade: the
    game adopting a baked-art technique in its own design
    — none stands.
  - *The local AI tuner (§D29, missed):* for this tree,
    premature rather than absent. The tuner trains on
    recorded playtest decisions; this tree has no playtest
    corpus, and no balance system of the demo's shape
    stands in it (no tunables docs stand in the tree —
    the carried doc-tunable layer is unadopted here). The
    want stands named behind the game's playtest phase,
    paired with §D20's: the content phase will need both,
    and neither is built locally in the meantime.
  - *The GDScript law (§F3, missed):* **this tree's
    sharpest live want of the four.** Its GDScript is
    written by agent seats daily, and no law doc stands
    anywhere in it (verified live: no law or constraints
    doc in design/ — the starter's constraints form was
    never laid down here; the tree's protocol/ is the
    adoption record set, not a boot set). The law's
    articles are engine law — carried-form material for
    the Godot toolset's docs — and the tree authors no
    local copy (§2). Until the carried law stands, the
    lint writers (§D17, carried) are the only enforcement
    in reach. When the law lands in the toolset, this
    tree's adoption is a boot-set act, named here so it
    is not left to be noticed.
- **The teaching layer, for this tree (§E8, §E9).** The
  isolated-media set's owner question is DD's (the method
  is DD's substance); this tree consumes the method
  through DD's content and claims no ownership. Pc-offload
  (§E8): this tree's heavy work — its exports, its suite
  runs — already runs through the house's queues, the
  demo skill's descendant practice under the corrected
  lineage; but a fresh seat in this tree finds that
  teaching only as house prose, in no tree doc and no
  harness skill. Missed as teaching for this tree too;
  the mechanism's home is GameRight under the Author's
  ruling, and the tree adopts the skill when it ships.
- **The coverage checklist (§F6, missed) is this tree's
  instance too.** The tree's check-surface manifest
  accounts its checks, not its coverage of the source
  system; this desk's inventories of the tree were
  commissioned per incident like everyone else's (step
  51's verification itself exists because a figure was
  wrong). If the round stands the instrument up in the
  carried system, the tree adopts it as a consumer on the
  same terms as its other carries; the leg names the
  want rather than building a local checklist.
- **What this leg did not find:** no carried element the
  tree has failed to adopt beyond the steps' own standing
  record; no game-tree step whose text the census
  falsifies; and no missed element whose cure is a
  tree-local build under §2's rule. The deliberate
  exclusions stand for this tree as recorded — the week
  system (§A7) is the demo's, and this tree versions by
  its changelog chain: the exclusion is the tree's lived
  form, not only a record. The round's integration is
  main's; this leg's named wants (§C's adoption, §D20,
  §D29, §F3, §F6) stand on the plan's face for it.

**The round closes (main, 2026-12-19, in the act the hub's
leg landed — her word at 05:52 CST: "Make sure you react to
that when it's done this time.").** All four legs stand: the
GameRight desk's census, DD's leg for DepthDriver, the
WDB desk's leg for the game tree, and main's house-slice leg,
each integrated into this plan's text in its act. The
round's verdict, whole: **no step's premise failed the
census on any board** — the steps adopt systems the census
grades carried — and the failure stands in the frame the
steps were derived under, integrated at §1 and §2: the
derivation repeated the carry's scoping, and the demo's
session and teaching layers stood outside every inventory
the plan was built from, this plan's included. The session
layer is missed in all three adopting trees, and each
tree's adoption of the card form when GR #1334 lands stands
named as unstepped work for the integration to step —
DepthDriver's at step 36's census note, the game tree's on
this round's face — rather than discovered at the landing.
The hub's weighing of the four elements HQ left it stands
in its leg: the perf-bench door missed with its want behind
the game's perf phase; the bake runners a scope call for
this tree, not a miss, on the evidence of its DepthDriver-
export art pipeline; the tuner premature rather than
absent, its want paired with perf's behind the playtest
phase; the GDScript law the sharpest live want of the
four, carried-form material for the toolset's docs with
the boot-set adoption named. The round's residue passes to
round robin 2 (commissioned 2026-12-19 05:42 CST) by name:
the tool doors' and teaching layer's remaining
dispositions, §E9's home, the coverage instrument answered
rather than posed, and the provenance audit — the class
this morning's pc-offload correction exposed, its type
case carried at full size in the census's §E8 as amended.
The round's two specimens of its own disease stand in its
notes: main's 38 minutes on the census, and the pass to
the hub unmade for thirteen more. They are recorded here
because the round exists to make them visible, not because
recording them cures them; the cure is the staging data
and the consumer (GR #1325, GR #1309), and the round's
close claims nothing beyond its text.

**Round Robin 2 — the GameRight desk's leg (2026-12-19):**
the first leg closed the first round's open dispositions
and audited the provenance class. Record whole:
~/workspace/gameright-chat/round-robin-2-leg-1.md,
summarized on GR #1334's face. The dispositions: §D20
splits (bench machinery harness, subjects and baselines
consumer); §D21 consumer whole; §D29 consumer whole; §E9
to DepthDriver's layer, on a corrected inventory; §F3
splits (the substantive generalized law harness, project
overlays consumer); §F6 answered — the instrument stands
up in the carried system (below). The provenance audit:
the census's counts and the plan's map figures verified;
the pc-offload lineage and scale corrections confirmed as
the class's type case, with the same backward-description
failure found in the census's §E8, §E9, and §F6
descriptions (each corrected on evidence, each grade
standing); the #550 supersession claim corrected to
"functions distributed, form not carried"; and the
audit-era decision numbers (10, 12, 13, 16) recorded as
unrecorded provenance — the dispositions stand in the
carrying modules, and no independent audit record stands
behind the numbers. DD's leg takes this record as its
Gather input; the WDB desk's leg stages behind DD's, as
commissioned.

**The coverage instrument (Round Robin 2, answering
§F6).** GameRight carries a standing source-coverage
account, in the reconciler family's keeping. The carried
system declares its source (tree, revision, inventory
roots); the account holds one row per source element —
its carried counterpart or its disposition with the
record cited, the evidence the grade rests on, and when
the row was last exercised — in the starter `coverage`
module's table extended with the source columns, which is
also the account's lay-down form for adopters. The
reconciler family's check flags, on its cycle and in its
existing `triage.flagged` form: a source element with no
row or disposition; a row whose cited source path no
longer stands; a carried claim whose cited evidence does
not stand. The account re-runs at each release and
whenever the source declaration changes. The commissioned
census stands as the exceptional deep audit — after an
incident, or when the account's own flags distrust it —
and this round's census is the account's seed. Route: a
filing in the reconciler/supply family for the check and
the account's first standing form; the session layer's
source set enters as a GR #1334 Gather input. Until the
filing lands, the next coverage gap is discovered the way
this one was — by the Author, in use — and the plan
carries that sentence as the filing's cost of delay, not
as a status.

**The dispositions, as the plan carries them (Round
Robin 2, leg 1):** §D20 perf — machinery to the harness (a
Godot perf door, framework only, by filing), subjects and
baselines to the consumer; §D21 bake runners — consumer
whole, the carried hash check and the declared-command
form being the harness's whole share; §D29 local AI tuner
— consumer whole, its data contract being the game's
balance system. The teaching layer's remainder: §E9
isolated-media — DepthDriver's layer, on the corrected
inventory (three repo skills, the protocol doc, the
runner; the bundled bodies external and not carried from
this source); §F3 GDScript law — the substantive
generalized articles to the Godot toolset (by filing,
building on the starter's language scaffold), the
project's warning configuration and placement
instantiations to the consumer. §E8's disposition stands
as the Author recorded it, with its lineage and scale
corrected and its scope question — the skill, or the
interface the skill taught — posed to GR #1334's Gather
as a named input, the leg's evidence weighing toward the
interface.

**Round Robin 2 — the DD leg (2026-12-19):** the
DepthDriver leg, on leg 1's record as its Gather input.
Record whole: ~/workspace/coordination/round-robin-2-leg-2.md.
§E9 is CONFIRMED as DepthDriver's layer, on the corrected
inventory (three repo skills, the protocol doc, the runner;
the bundled bodies external and not carried): the set lands
as DD-local skills, generalized where DD's own evidence
supports it — the stills, keying, and review skills on the
attempts' evidence now; the i2v generalization carrying the
video drive's evidence as it accumulates. The build is
staged in DD's order as commissioned DD work. The remaining
dispositions as they touch DD: §D20's split accepted (no DD
adoption; round robin 1's game-layer grouping corrected on
DD's record, so the WDB leg inherits the split); §D21 and
§D29 consumer whole, no DD form owed; §F3 no DD surface;
§F6's instrument confirmed for DD's consumer adoption, with
DD's first source set named (its carried forms against
GameRight's set: routes, gather, prove, table-derivation).
To #1334's Gather, from the descendant operator: the §E8
scope evidence weighs toward the interface — what DD
rebuilt piecemeal (the queues, the feeder, the precedence
claim) is an interface's pieces, produced one incident at
a time by a desk that never set out to rebuild it — and
the #550 correction ("functions distributed, form not
carried") accepted as DD's adoption premise. DD's
provenance audit over its own claims: the pc-offload
lineage correction stands integrated from the morning; the
§E9 method description corrected to the corrected
inventory (written from the census, not the demo's texts —
the backward-description failure at description scale);
and one claim honestly classed as relied-on, not verified
(the assembly-form distinction, whose primary read is the
simulated-runs record's to make). The WDB leg stages
behind this one.

**Round Robin 2 — the WDB desk's leg (2026-12-19):** the
game tree's leg, on legs 1 and 2 as its Gather inputs.
Record whole: ~/workspace/coordination/round-robin-2-leg-3.md.
The inheritances as they land: §D20 is a framework
adoption (leg 1's split) — the tree adopts GR #1360's
framework when it stands and supplies its own subjects
and baselines; the want's trigger stands at the game's
perf phase, and the tree builds no bench door of its own.
§D21 consumer whole, composing with round robin 1's scope
call: the runners are this tree's to build if its design
ever adopts a baked technique; none stands, and nothing
is owed. §D29 consumer whole and premature here — no
playtest corpus, no tunables in the tree; its want stands
behind the playtest phase. §F3's overlay is the tree's
half of the split, and it stands empty: the tree's
project.godot carries no GDScript warning configuration
at all, so the adoption (when GR #1361's law stands)
stands the overlay up in the same act as the law enters
the boot set. §F6's instrument is confirmed for the
tree's consumer adoption, its first source set named
(the steps 47–58 carried forms against GameRight's set),
with SETUP_NOTES.md standing as the account's prose seed.
§E9's consumer half confirmed: the kind table, Bible
rules, and art jobs stay with the tree. The #550
correction is accepted as this tree's adoption premise
for the session layer. This desk's provenance audit: its
tree-state claims verified on live reads at both rounds;
two corrections — round robin 1's §D20 game-layer framing
(corrected by leg 1's split, as at DD) and its §F3
holding, which understated the tree (no law, and no
warning configuration either); and one claim classed
relied-on (the census's carried-side grades, not re-read
first-hand by this desk). The round's integration is
main's.

**Round Robin 2 closes (main, 2026-12-19, in the act the
WDB leg landed).** All legs stand: GR's, DD's, and WDB's,
each integrated into this plan's text in its act, and
main's integrations under main's hand in the acts they
arrived. The round's commissioned work is done: the first
round's open dispositions are closed, every one with its
weighing — §D20 split (perf machinery to the harness, GR
#1360; subjects and baselines consumer), §D21 and §D29
consumer whole, §E9 to DepthDriver's layer as DD-local
skills (staged in DD's order), §F3 split (the generalized
law to the Godot toolset, GR #1361; project overlays
consumer — WDB's leg finding its own tree's overlay
standing empty, to be stood up in the same act the law
enters its boot set), and §F6 answered: the coverage
instrument stands up in the carried system (GR #1362),
the commissioned census ruled the exceptional deep audit
and this census its seed. The provenance audit's yield,
by class: the census's counts and the plan's map figures
verified; corrected on evidence — the pc-offload lineage
and scale (the class's type case), the census's own
§E8/§E9/§F6 descriptions, the #550 supersession claim
("functions distributed, form not carried," now the
adoption premise on all three boards), and two inherited
framings at DD and WDB; unrecorded — the audit-era
decision numbers standing in their carrying modules with
no independent record behind them, hostify's reason, the
bundled media skills' provenance. What the round produced
stands in the desks' orders as filed work: GR #1360,
#1361, #1362; DD's isolated-media build; and GR #1334's
Gather carrying its named inputs — the §E8 scope question
with two legs' evidence weighing toward the interface,
the §F6 account's session-layer source set, and the
simulated-runs record (GR #1358) the build does not start
without. The round claims nothing beyond its text; its
two specimens of the staging disease stand in round robin
1's close, and this round's legs moved in their acts.

---

# Reformulation — the step list re-derived (main, 2026-12-19)

On the Author's word (06:02 CST: the step count should have
changed; a complete reformulation to accommodate the
findings). The step list below supersedes §3's 58 as the
plan's operative list: **79 steps**, renumbered and
interleaved by dependency in nine sections. All 58 old
steps are accounted in the mapping — 58 carried, 21 new,
none split, merged, or retired; the count moved entirely
by addition, because both rounds read the old list whole
and found no step whose act had evaporated. Two carried
steps stand expressly narrowed (the map-system
verifications). Three premises failed, none an individual
step's: the frame premise itself, the #550 supersession
claim, and the closing verifications' scope as written.
The full working record stands at
~/workspace/coordination/plan-reformulation-2026-12-19.md;
the list, its weighing, its mapping, and its failed
premises stand incorporated here.

## 1. The reformulated step list

States are carried over honestly from the standing record at
2026-12-19 ~06:00 CST. "Landed" means the act stands complete
on its board or record evidence, as the rounds read it.

### A. GameRight carries the map system (old steps 1–20, carried)

1. State the settlement on the record: the address is restored;
   `door.job` is the key the tools resolve, and GameRight carries
   the system the address belongs to. — *Carrier: this plan
   itself.* — **Landed.**
2. GameRight carries the whole map: its routes stand filled —
   every door carries `jobs:`, each door's jobs named as
   subordinate parts of its system, generalized. — *Carrier:
   GR desk (map cluster).* — **Landed.**
3. GameRight's starter carries the whole map (GR #1232): its
   skeleton writes filled routes, and its charter stands true of
   what it writes — with the starter's authority corrected on
   the record: a worked example of the carried form, not a
   standard. — *Carrier: GR #1232.* — **Landed.**
4. GameRight carries the standing jobs: the five maintenance
   sweeps stand in its map as the standing-jobs section, named
   by their function. — *Carrier: GR desk (map cluster).* —
   **Landed.**
5. GameRight's map stands current: the 8 undoored `docs/`
   manuals given doors, or the file's rule corrected to name
   them as exceptions. — *Carrier: GR #1201 (currency half).* —
   **Landed.**
6. GameRight's skills carry the system's steps — gather by
   packet, dispatch by the map's batches, prove by the job's
   mapped checks — written into all 26 skill files. — *Carrier:
   GR #1226.* — **Landed.**
7. GameRight's prove carries the address whole: verdict lines
   carry `door.job`, and selection keys on the address. —
   *Carrier: GR #1227.* — **Landed.**
8. GameRight's status flow resolves through the map it carries:
   counts and red results readable by door, the door axis
   standing in the packet. — *Carrier: GR #1228 (code half;
   the form half is step 34 below).* — **Landed.**
9. GameRight carries generation at commit time: the pre-commit
   hook that regenerates a tree's generated files from their
   sources, riding the same commit. — *Carrier: GR #1213.* —
   **Landed.**
10. GameRight's CI stands in the carried form: verify-only —
    CI checks that committed files match their sources and
    authors nothing. — *Carrier: GR desk (steps 9–10 landed
    together, PR #1313).* — **Landed.**
11. Cure PR #1220's file-cap red inside the PR — the pair's two
    unbanked growths banked as declared raises. — *Carrier:
    GR desk.* — **Landed.**
12. Land the changelog pair from its recorded resume point
    (GR #1216 + #1212): the changelog discipline as a carried
    GameRight capability, its requirement a toggleable option
    per repo, held entries excluded from the release-mode
    no-pending rule. — *Carrier: GR #1216 + #1212.* — **Landed.**
13. Retire the autorender's authoring role; its checking role
    stands as the surviving form. — *Carrier: GR desk (landed
    with steps 9–10).* — **Landed.**
14. Retire the benchmark record's standing summaries (GR
    #1231): the five summaries come down, and their entry comes
    out of the autorender's per-push regeneration set. —
    *Carrier: GR #1231.* — **Landed.**
15. Revert the Actions create-and-approve setting (GR #1150):
    workflow permissions back to read, the power to approve PRs
    off, by the route that granted it. — *Carrier: GR desk
    (executed and read back: the setting reads off).* —
    **Landed.**
16. Revert the fork-PR approval policy to the standing form the
    settings record shows before the relaxation. — *Carrier:
    GR desk (executed and read back: the policy reads
    all_external_contributors).* — **Landed.**
17. The Signal page's door field (GR #1157) resolves from the
    map GameRight carries, and the field's supply chain takes
    the carried meaning in its own shipped text. — *Carrier:
    GR #1229, inside the continuing Signal line.* — **Landed.**
18. Narrow the board reconciler (GR #1140/#1181/#1183): the
    map's own checks carry map state; its grouping flags shrink
    to the triage classes that are truly board state, and the
    grouping that stands reads the map's doors. — *Carrier:
    GR #1230.* — **Landed** — *with its remainder standing
    open on the face: GR #1230's deployment read-back (the
    reconciler's first completed cycle on the narrowed code)
    waits on the journal-endpoint latency cure, GR #1346. The
    step is not re-opened; the remainder rides GR #1346's own
    line, not this plan's count.*
19. Carry programmatic assignment's inputs as board data — the
    successor declarations standing as data, not held in desk
    continuity. — *Carrier: GR #1187.* — **In progress** (the
    build is seated; the assigner runs in shadow behind it).
20. Run the assigner in shadow; the reading of "the chain" is
    settled by its evidence, and the live flip remains the
    Author's. — *Carrier: GR #1187.* — **In progress** (rides
    step 19's build; the flip is hers and is not in the build).
    *Correction, 2026-12-19 — marked in place, per this
    packet's discipline:* the flip terms above stand
    superseded by the Author's release-rule correction
    (2026-12-19 06:57 CST), as the correction note at
    step 20 in the step list above states: a clean shadow
    pass flips live in the act without her approval; only
    an unreliable pass reaches her as a decision. The
    living plan's step 20 stands in the corrected form
    (amended 2026-12-19 07:34 CST).

### B. GameRight carries what the frame missed (new, except step 29)

21. Play the simulated runs in the demo repo (GR #1358): the
    demo's working loop run end to end as its intended user —
    fresh-instance boot on the demo's own protocol, the slice
    lifecycle (open, start, plan, adjust, expand), work staged
    and read back through the pc-offload interface, the survey
    handoff — and record what the runs teach that the documents
    never said. The record is a required Gather input to steps
    22–24; no build under them starts from documents alone. —
    *Carrier: GR #1358.* — **In flight** (the runs seat is
    dispatched and playing).
22. Settle the session carry's scope in GR #1334's Gather, on
    the simulated-runs record and the rounds' evidence: (a)
    pc-offload's carry — the skill, or the interface the skill
    taught (the Author's ruling stands: the mechanism and its
    teaching form live in GameRight; two legs' evidence weighs
    toward the interface); (b) the session family's satellites
    — the Build session flow (census §A5), the survey handoff
    (§A8), the session load-audit (§D6), the Build-startup
    simulation (§F7) — stated explicitly in or out, with
    reasons; (c) the build's premise stated in the corrected
    form: functions distributed, form not carried (the #550
    supersession claim does not stand as equivalence, on GR
    #1347's test record). — *Carrier: GR #1334's Gather (GR
    desk).* — **Gather-stage** (the decision is owed on step
    21's record; the documentary Gather stands complete).
23. GameRight carries the session layer as the worker protocol
    (GR #1334): the mechanically seeded session-plan card keyed
    on the carried map (door.job → the card with its kept
    heads), the tool-maintained index and its maintenance verb,
    the packet built from the index, and the protocol routing
    design preserved — generalized: no Grok Build specifics,
    no weekly changelog versioning. The improvisation's useful
    parts, named by GR #1347's test, enter as directed inputs
    (the weighing's content as the Approach head's required
    substance, with the card's refusal behind it; the per-call
    context read's hygiene as the packet discipline). Where
    the runs' record and the documents disagree, the landing
    record names the disagreement. — *Carrier: GR #1334.* —
    **In progress, held at the boundary** (the build stands
    substantially drafted in a scratch worktree — five modules
    exercised against real addresses — and does not proceed
    until step 21's record stands and has been read).
24. GameRight carries pc-offload's mechanism and teaching form
    at the scope step 22 settles (GR #1334's family; if the
    Gather splits it from #1334, the GR desk files it in the
    act and the filing becomes this step's carrier). The
    demo's own tooling is the source (design doc 2026-09-12;
    skill 2026-09-16); DepthDriver's queue practice is a
    descendant, not the specimen, and DD's live lane operation
    is untouched. — *Carrier: GR #1334's Gather, then its
    build.* — **Gather-stage** (rides step 22's decision).
25. Build the coverage instrument (GR #1362): GameRight
    carries a standing source-coverage account in the
    reconciler family's keeping — the carried system declares
    its source (tree, revision, inventory roots); one row per
    source element (its carried counterpart, or its disposition
    with the record cited, the evidence the grade rests on,
    when the row was last exercised), in the starter `coverage`
    module's table extended with the source columns, which is
    also the account's lay-down form for adopters; the
    reconciler family's check flags, on its cycle and in its
    `triage.flagged` form, a source element with no row or
    disposition, a row whose cited source path no longer
    stands, and a carried claim whose cited evidence does not
    stand; the account re-runs at each release and whenever
    the source declaration changes. This census is the
    account's seed; the commissioned census stands as the
    exceptional deep audit, not the instrument. — *Carrier:
    GR #1362.* — **Filed, staged in GR's order.**
26. Carry the perf-bench framework (GR #1360): a Godot perf
    door in the harness, framework only — the bench declaration
    form (a subject addressed by door.job), the isolated
    bench-environment and session contract, frame-time sampling
    and reduction, the baseline file schema and comparison
    discipline, the report form, the runner adapters as forms.
    Subjects, walks, thresholds, and baselines stay with the
    consumer. — *Carrier: GR #1360.* — **Filed, staged in GR's
    order.**
27. Carry the GDScript law's generalized articles (GR #1361):
    the substantive law stated engine-generally in the Godot
    toolset's docs and as the content the starter's language
    scaffold lays down — version-specific matter carried as
    engine-keyed notes, not silent defaults. Project warning
    configuration and placement instantiations stay with the
    consumer (steps 67 carries WDB's half). — *Carrier:
    GR #1361.* — **Filed, staged in GR's order.**
28. Disposition the role-scoped pre-tool denial (census §E6):
    the enforcement twin of the carried role taxonomy — a
    PreToolUse hook denying the tools a role may not use —
    stands missed with no ruling anywhere. This step is the
    decision, not a build: harness mechanism, or host-platform
    layer by ruling. Until it is ruled, no step builds it and
    no account closes the element as dispositioned. —
    *Carrier: GR desk, for the ruling (the Author's, or the
    round's successor act on the record).* — **Open — ruling
    owed.** (This is the one missed element neither round
    dispositioned; it is stepped here so it cannot drop
    silently a second time.)
29. Verify GameRight's map-system carry (old step 26, carried
    with narrowed scope): its routes read back whole and its
    `docs/` listing and doors agree, or the exceptions stand
    named in the file; a fresh adoption derives its doors from
    its own systems and carries filled routes in the carried
    form, read against the schema and its own map — never
    against the starter example's set; the skill texts read
    back carrying the address steps; a prove verdict line on a
    real PR carries its `door.job`; the status packet prints
    its door axis; a generated file's regeneration rides its
    worker's commit, and no bot-authored commit stands on main
    for it; the changelog gate obeys the toggle in both
    positions; the five benchmark summaries stand nowhere in
    the tree or its regeneration set. — *Carrier: GR desk,
    closing verification for section A.* — **Open** (closing
    step for its scope; the reformulated whole is verified at
    step 71).

### C. The house takes the carried meaning (old steps 21–25, carried; step 35 new)

30. The house's dispatch skill takes the carried meaning:
    "door" means the map's doors, and a batch that is not a
    door is called a batch. — *Carrier: main (house step;
    old step 21).* — **Open** (main's to execute).
31. The house rules' door entries take the same carried
    meaning — both of them: the batching entry's gloss and the
    standing-triage entry's "task or door" phrase. — *Carrier:
    main (house step; old step 22).* — **Open.**
32. The heavy-job queue's `--door` flag takes the same carried
    meaning. — *Carrier: main (house step; old step 23).* —
    **Open.**
33. Main's ledger re-keys on the address: work stands tracked
    by `door.job` as the carried map lands; the desk key
    retires to a routing fact. Routing-through-main stands as
    her governance, untouched. — *Carrier: main (house step;
    old step 24).* — **Open** — *sharpened by round robin 1:
    the re-key's full form waits on both the address and the
    card (step 23); the desk-and-chat key is also the absence
    of a session artefact, not only of an address.*
34. The status report form gains the door axis: the template
    she reads resolves counts and red results by door, in the
    form step 8's packet supplies. — *Carrier: main (house
    step; old step 25; GR #1228's form half; the report's
    assembly tooling, GR #1331, sequences behind it).* —
    **Open.**
35. Decide the house's continuity forms against the card
    (new): the house's continuity is hand-maintained prose with
    no maintained-index form — the desks' continuity files and
    main's memory system alike (GR #1347's specimens). When
    step 23 lands, the house either adopts the card form for
    its continuity, or stands named as a deliberate house-layer
    exception with its reason on the record. Round robin 1
    named this question and did not decide it; this step is
    the decision and, if adoption is chosen, the adoption. —
    *Carrier: main.* — **Open — decision owed** (falls due
    when step 23 lands).

### D. DepthDriver adopts the map system (old steps 27–46, carried)

36. DepthDriver adopts the carried map form: its routes stand
    filled from what GameRight carries — every door carrying
    `jobs:`, its jobs named under the carried schema. —
    *Carrier: DD desk.* — **Landed.**
37. DepthDriver's organization layer re-derives onto the
    carried address (DD #2471): `design/issue-organization.md`
    restated — the address, not the row, is the work address —
    the sorter deriving door-first from the map, and `route.py`
    routing by the address. — *Carrier: DD #2471.* — **Landed.**
38. Map `tools/carry_guard.py` in DepthDriver's code-map. —
    *Carrier: DD #2366.* — **Landed.**
39. Close DD #2461 as #2366's duplicate. — *Carrier: DD desk.*
    — **Landed.**
40. Close DD #2463 when every door in both files carries the
    `jobs:` key — filled, or stated empty with its reason. —
    *Carrier: DD desk.* — **Landed.**
41. Close DD #2465 when the jobs build lands; it converts into
    steps 2 and 36 and closes on their evidence. — *Carrier:
    DD desk.* — **Landed.**
42. Close DD #2460 on the adoption's evidence: DepthDriver's
    filing keys on the address the carried map holds. —
    *Carrier: DD desk.* — **Landed.**
43. Read DD #1949, #1931, #1930, #1923, #1909 against the map
    work; close each on evidence where its work stands done,
    naming the superseding step on its face; carry where live
    work remains. — *Carrier: DD desk.* — **Landed, with
    remainders named** (the five carried with blocks lifted
    and remainders standing on their faces; nothing deleted).
44. Close DD #1906 as superseded when the map is re-derived,
    her benchmark verdict named on its face. — *Carrier:
    DD desk.* — **Landed.**
45. DepthDriver's gather adopts the carried packet form:
    packets assemble by `door.job`, and a multi-system job's
    packet lists every system it touches. — *Carrier: DD
    desk.* — **Landed** — *scope note, from the step's own
    census note: what landed is the assembly form (the per-run
    packet derived from the tree's declared sources). The
    packet built from a maintained session index is step 23's
    build; DD's adoption of it is step 56, not this step.*
46. DepthDriver's prove verdicts and reporting adopt the
    carried verdict form: `door.job` on its results. —
    *Carrier: DD desk.* — **Landed.**
47. DepthDriver's suite-to-address record stands in the carried
    form: every suite names the row it proves, in the record
    shape GameRight carries. — *Carrier: DD #2367 (PR #2515;
    the record stands at 233 entries).* — **Landed.**
48. DepthDriver's hand-kept test tables are derived from the
    map, or checked against it by the carried agreement check
    standing in CI — converting that drift from silent to
    loud; `prove_rules.yaml` stands inside this step's scope.
    — *Carrier: DD #2368, with DD #2474 riding inside it.* —
    **In progress** (dispatched in step 47's landing act).
49. The feeder's route names resolve against the carried map:
    the queue's failure-scoping key is read from the map it
    names, or the job refuses. — *Carrier: DD #2473.* —
    **Open — decision owed** (the Gather returned; the
    route-form design question stands open on its face — three
    forms, the seat's stated recommendation (b), a standing
    line in a registry the map carries; the decision is the
    route form's owner's. Nothing on the #2340 channel waits
    on it).
50. The Studio's three forms resolve to the carried one (DD
    #2477): the SPA, the legacy tree, and the demo's mirrored
    API stand as one form, in the shape step 75's resumed build
    (DD #2456) first lands. — *Carrier: DD #2477 (draft PR
    #2509).* — **In progress** (the landing act is in flight:
    DD #2516's name-ask restoration, the bundle exception with
    its rebuild-and-diff proof, the e2e port, then the strict
    merge and family closures, in that order).
51. The probe suite's hop inventory re-derives as the carried
    forms land: its named forms read against the carried forms,
    and re-stated where they name the substitute. — *Carrier:
    DD #2479.* — **Open** (rides behind steps 47–50).
52. DepthDriver's CI adopts the carried verify-only form (DD
    #2478): its carry workflows' unchecked landings on main are
    cured, and its required contexts cannot read green without
    running. — *Carrier: DD #2478.* — **Open** (rides behind
    steps 47–50; the correction's largest unadopted surface
    until it lands).
53. The tuning corpora's record form carries the declaration
    (DD #2475): a specimen's record gains the slot for the
    declaration the chain settles against, and a mark for a
    property no read reaches — riding #2340's excepted line,
    sequenced before the specimen-list write. — *Carrier:
    DD #2475.* — **Landed.**
54. Close DD #2464 when no standing record carries a fixed door
    count as its text; counts are derived, never fixed. —
    *Carrier: DD desk.* — **Landed.**
55. Verify DepthDriver's map-system adoption (old step 46,
    carried with narrowed scope): its routes read back whole;
    the load-graph check passes on the merged tree; the
    code-map check passes with carry_guard standing in a row;
    the organization layer reads back on the carried address; a
    gather packet for a named job is produced by the packet
    tool from the map, not pasted from a brief; a prove verdict
    line carries its `door.job`; the suite-to-address record
    answers, for a named suite, which row it proves; the
    table-agreement check (or derivation) runs and passes in
    CI; a feeder route name resolves against the map or the
    job refuses; DepthDriver's CI contexts read as running, not
    as green-without-running. — *Carrier: DD desk, closing
    verification for section D.* — **Open** (the packet clause
    reads on the assembly form step 45 adopted; the card form
    is verified at step 72).

### E. DepthDriver adopts what the frame missed (new)

56. DepthDriver adopts the session-card form when step 23
    lands: the card, its maintained index, and the packet built
    from the index, in the carried form — a fresh adoption
    weighed on the card's own evidence (including step 21's
    runs record), not a restoration owed by a prior disposition.
    The session family's satellites (the Build flow loop, the
    survey handoff, the load-audit, the startup simulation)
    adopt with it to the extent step 22's scope statement
    carries them. Until then DD's standing substitute is the
    dispatch skill's prose, named as such. — *Carrier: DD desk
    (filing owed in the landing act of step 23).* — **Staged
    behind step 23.**
57. DepthDriver builds the isolated-media skill set as DD-local
    skills: the stills-isolation, keying, and review skills
    generalized now, on the attempts' evidence (DD #2505,
    #1816, and the attempts' records); the i2v generalization
    carrying the video drive's evidence as it accumulates,
    written when that evidence base stands or generalized
    provisionally and marked as such, the choice stated on the
    build's record. Written from the demo's repo-owned three
    skills, its protocol doc, and DD's own records — never
    from the bundled bodies, which no carry can take from this
    source. The WDB kind table, Bible rules, and art jobs stay
    with the game tree as consumer content. — *Carrier: DD
    desk (commissioned DD work from round robin 2's leg 2;
    filing owed in DD's order).* — **Staged in DD's order**
    (behind the #2340 chain and the in-flight seats).
58. DepthDriver adopts the coverage instrument as a consumer
    when step 25 stands: its first source set is named — DD's
    carried forms against GameRight's carried set (its routes
    and jobs, steps 36–37; its gather and prove forms, steps
    45–47; its table derivation, step 48) — so the adoption is
    not re-derived when the instrument lands. DD builds no
    local instrument. — *Carrier: DD desk.* — **Staged behind
    step 25.**

### F. The game tree adopts the carried forms (old steps 47–52, carried)

59. The game tree's citations re-earn in the carried citation
    form (WDB #373; WDB #396's re-earn): its suite files cite
    their codemap rows (from 17 of 48 uncited to cited, on the
    stated population), and the design-doc citation practice
    re-earns across the tree's design files (from 16 of 41
    citing toward cited). — *Carrier: WDB #373 / #396.* —
    **Landed in substance** (its remainder — the eight named
    suite gaps — rides step 60, as the evening pass recorded).
60. The codemap joins the board and CI (WDB #394), selection
    keying on its paths in the carried selection form; failures
    report by row; the codemap is consumed in its own tree.
    The step carries #394 whole: the check surface's single
    manifest in the carried form, the codemap's header made
    true, and the board's blocked-label population cured to
    match the native blocked-by state. — *Carrier: WDB #394.*
    — **Landed.**
61. The game tree's caps and changelog complexes adopt the
    carried forms (WDB #396): the hand-built layer from the
    pre-carry era re-derives — the changelog complex onto the
    capability step 12 carries, the caps complex in the carried
    form, the tree's recorded deviations named in the manifest
    step 60 carries. — *Carrier: WDB #396.* — **Landed.**
62. Settle the affected-tests verdict's consumption with the
    codemap-keyed selection it gates. — *Carrier: WDB #372.*
    — **Landed.**
63. Verify the game tree's adoptions: a game-tree PR's checks
    select by the codemap's paths; a failure report names its
    CM- row; the design-doc citation count reads back against
    its 16-of-41 base, and the suites citation count reads
    back on its stated population against its 17-of-48 base. —
    *Carrier: WDB desk.* — **Landed.**
64. Complete WDB #376's witness as the game tree's adoption of
    the mechanism step 9 carries: the witness completes in
    #1213's form when that step names the consumer mechanism;
    no separate cure is built for it. — *Carrier: WDB #376.*
    — **Landed.**

### G. The game tree adopts what the frame missed (new)

65. The game tree adopts the session-card form when step 23
    lands: the card form through the harness, no local form —
    a fresh adoption on the card's own evidence, including
    step 21's runs record. The tree-specific weight stands on
    the record: this tree is the demo's own descendant and the
    future Build-programme consumer; when agent build sessions
    run in this tree at scale, the card's absence is felt here
    first. The family's satellites adopt with it to the extent
    step 22's scope statement carries them. — *Carrier: WDB
    desk (filing owed in the landing act of step 23).* —
    **Staged behind step 23.**
66. The game tree adopts the perf framework when step 26
    stands, and supplies its own subjects and baselines: its
    walks, its flows, its thresholds — facts about this game's
    scenes on its target hardware. The tree builds no bench
    door of its own. — *Carrier: WDB desk.* — **Held — trigger
    named:** the game's perf phase, which has not opened
    (content generation stands M2-gated; the January 1, 2027
    ship is the current build line). The phase does not open
    bench-less by default.
67. The game tree adopts the GDScript law when step 27 stands,
    in two halves in one act: the law enters the tree's boot
    set, and the tree's overlay is stood up in the same act —
    its warning configuration chosen against its own
    architecture, with its rationale written (including whether
    the demo's cross-facade host-helper pattern exists in this
    tree's layout; that is this tree's call on its own code,
    not a setting to inherit). The overlay stands empty today:
    the tree's project.godot carries no GDScript warning
    configuration at all. No local law is authored in the
    meantime. — *Carrier: WDB desk.* — **Staged behind
    step 27.**
68. The game tree adopts the coverage instrument as a consumer
    when step 25 stands: its first source set is named — the
    tree's carried forms against GameRight's carried set (the
    caps baselines and their ratchet, step 61; the changelog
    chain and its carried check, step 61; the codemap and its
    citation discipline, steps 59/60/63, in the tree's own CM-
    form; the selection declaration and its consumption, step
    62; commit-time generation and its drift judgement, step
    64; the ship declaration, step 79) — with SETUP_NOTES.md
    standing as the account's prose seed, its rows written
    from records when the instrument stands. The tree builds
    no local instrument. — *Carrier: WDB desk.* — **Staged
    behind step 25.**
69. The local AI tuner, as this tree's own consumer build —
    weighed and built here when its evidence stands: the tuner
    trains on recorded playtest decisions, and this tree has
    no playtest corpus and no balance system of the demo's
    shape. No harness surface is owed (round robin 2's
    disposition: consumer whole; its data contract is the
    game's balance system). — *Carrier: WDB desk.* — **Held —
    trigger named:** the game's playtest phase, paired with
    step 66's subjects half.
70. The bake runners, as this tree's own consumer build — only
    if its design ever adopts a baked-art technique. Round
    robin 1's scope call stands on evidence: this tree's art
    pipeline is DepthDriver's export, and the tree carries no
    bake stamps, no baked data, no runner-shaped hole. The
    harness's whole share already stands carried (the hash
    check; the declared-command form). — *Carrier: WDB desk.*
    — **Held — trigger named:** a design act adopting a baked
    technique. None stands; nothing is owed by anyone until
    one does.

### H. Verify the reformulated whole (new)

71. Verify GameRight's reformulated carry: the session layer
    read back as a working loop, not as documents — a session
    opened on a named door.job produces its card from the map,
    the Approach head refuses an unwritten weighing, the packet
    builds from the maintained index, and step 21's runs record
    stands answered where it and the documents disagreed; the
    coverage account stands seeded from the census with its
    check running on the reconciler's cycle; the perf framework
    and the GDScript law stand in the toolset as filed; step
    28's ruling stands on the record, whichever way it falls. —
    *Carrier: GR desk, closing verification.* — **Open**
    (runs as sections A–B land).
72. Verify DepthDriver's reformulated adoption: a DD session
    resumes from its card after a compaction, on the card's own
    read; the isolated-media skills stand in DD's custom-skills
    set and an attempt's record shows the method travelled by
    teaching, not by friction; DD's coverage rows stand written
    from its named source set. — *Carrier: DD desk, closing
    verification.* — **Open** (runs as sections D–E land).
73. Verify the game tree's reformulated adoption: a WDB
    session runs on the card form in the tree's own work; the
    law stands in the boot set with the overlay stood up beside
    it, its rationale written; the tree's coverage rows stand
    written from SETUP_NOTES.md and the census, not re-derived.
    Steps 66, 69, and 70 verify only if their triggers have
    fired; an unfired trigger verifies as a named want, not as
    a gap. — *Carrier: WDB desk, closing verification.* —
    **Open** (runs as sections F–G land).

### I. What resumes, named — not correction steps (old steps 53–58, carried)

74. DD #2392 resumes from its preserved Gather when the pause
    lifts, Attempt 002 behind it, as before. — *Carrier:
    DD #2392.* — **Resumed and closed** on the standing record.
75. DD #2456 resumes from its recorded point, its draft PR
    standing. — *Carrier: DD #2456.* — **Resumed and closed**
    (its shape is consumed by step 50's build, DD #2477).
76. GR #1192's merge is taken from its recorded resume point —
    its PR stands open, mergeable, green — when the pause
    lifts. — *Carrier: GR #1192.* — **Resumed and closed** on
    the standing record.
77. GR #1181's live-proof cycle and bookkeeping pair run from
    their recorded resume point. — *Carrier: GR #1181.* —
    **Resumed and closed** (its machinery is consumed by step
    18's build, GR #1230).
78. The GameRight clearance programme resumes in its own order
    when the pause lifts, re-read against the settlement where
    it touches the address. — *Carrier: GR desk (the clearance
    programme).* — **In progress** (in its own order; the desk
    does not stand down until its buildable set is empty).
79. The game tree's census adoption sequence resumes in its own
    order, likewise re-read. — *Carrier: WDB desk (the adoption
    sequence, steps 59–64's programme).* — **In progress**
    (the sequence's acts stand landed; its ship leg stands at
    its honest stop — the declaration landed and proved
    readable, and the export re-proof waits on the ship
    machinery's cure, GR #1321, under the Godot 4.8-target
    ruling; tools/build.py does not retire until the re-proof
    runs).

The Signal chain's filed gaps (GR #1204–#1208 and kin) stay in
the Signal family's own order, inside its continuing line —
unchanged from the old list's closing line.

### State tally (for the current-state representation)

- **Landed: 42** — steps 1–18, 36–47, 53, 54, 59–64, 74–77.
  (Step 18 landed with its read-back remainder on GR #1346's
  line; step 43 landed with remainders named; step 59 landed
  in substance with its remainder riding step 60.)
- **In progress: 8** — steps 19, 20, 48, 50, 78, 79 (carried),
  and 21, 23 (new).
- **Gather-stage: 2** — steps 22, 24.
- **Filed, staged in the owning desk's order: 3** — steps 25,
  26, 27.
- **Staged behind a named carry: 5** — steps 56, 58, 65, 67, 68.
- **Staged in DD's order: 1** — step 57.
- **Held behind a named trigger: 3** — steps 66, 69, 70.
- **Open: 15** — steps 29, 30, 31, 32, 33, 34, 35, 49, 51, 52,
  55, 71, 72, 73, and 28. (Steps 30–34 are main's house steps,
  unblocked and unexecuted; step 49's decision is its owner's;
  step 28's ruling is owed; step 35's decision falls due at
  step 23's landing; steps 29, 55, 71–73 are closing
  verifications for their scopes.)

42 + 8 + 2 + 3 + 5 + 1 + 3 + 15 = 79. ✓

---

## 2. The weighing

Decisions in this reformulation that divide the acts one way
rather than another, with their Understand written, per the
house's standing form.

**Decision 1 — Interleave the new acts by dependency, and
renumber, rather than appending them as steps 59–79 of the old
list.** The new acts are not a tail: the house steps' full form
(step 33) waits on the card, DD's and WDB's adoptions (steps 56,
65) hang from GR's carry (step 23), and the closing verifications
had to move behind everything they verify. Appending would have
preserved every old number and falsified the staging — the list
would read as if the session layer were an afterthought bolted
behind the resumes, which is the frame failure repeated as
formatting. *Far-side cost, priced:* every citation of an old
step number in the pass notes, the desks' batches, and the
issues' faces now needs the mapping in §3 to resolve — a real
cost, paid once, here; the alternative (a permanently misleading
sequence) is paid on every read forever. *Presumption named:*
the step list is staging logic first and an archival record
second; the archive lives in the mapping and the pass notes,
which keep their old numbers as written. *What would change
the choice:* evidence that a desk's live order resolves work by
old step numbers mechanically (a tool, not a reader) — then the
numbers freeze as aliases and the new acts take suffixed numbers
instead.

**Decision 2 — Split the closing verifications: the old
verifications (steps 29, 55) carry with narrowed scope, and new
verifications (steps 71–73) close the reformulated whole.**
*Far-side cost, priced:* two verification passes per desk, with
some surfaces read twice (routes, packets). *Cost of the
alternative, priced:* leaving old steps 26 and 46 as the only
verifications would let either one run green, as written, while
the session layer stood unbuilt and unadopted — a verification
certifying a whole its text never names, which is the census's
§A5 failure (protocol language standing for a working loop) at
plan scale. *Presumption named:* a verification verifies the
scope its text enumerates, no more; where the frame grows, the
verification set grows with it rather than stretching the old
text. *What would change the choice:* steps 23 and 25 landing
before steps 29 and 55 are ever run — then main can merge each
pair into one verification at integration and retire the split.

**Decision 3 — Step the conditional consumer wants (steps 66,
69, 70) as held steps with named triggers, rather than leaving
them as prose wants on the rounds' faces.** *Far-side cost,
priced:* the plan carries three dormant steps that may never
fire, and the count (79) overstates the work anyone will ever
do — a reader who totals the list without the states will
misread the programme's size. *Cost of the alternative, priced:*
both rounds' history says prose wants are how things drop —
the session layer itself was a prose-adjacent absence for a
month. A held step with a named trigger is findable by the
coverage account (step 25) and by any future census; a want in
a leg's record is findable by neither. *Presumption named:*
the plan is the house's staging surface, and what is not on it
is not staged. *What would change the choice:* the Author
ruling that trigger-held wants live on the roadmaps only, not
in the plan — then these three move to the roadmaps at
integration and the count falls to 76.

**Decision 4 — Step pc-offload separately (step 24) from the
session-layer carry (step 23), with its scope settled at step
22.** *Far-side cost, priced:* if the Gather rules the interface
is inside #1334's scope, two steps land in one act and the
list carries a distinction the build did not — a small
redundancy. *Cost of the alternative, priced:* folding offload
into step 23's text buries the Author's own ruling and the
round's type case inside the slice step — the exact
understatement (a skill's wording for an interface's loss)
that the census's §E8 grade committed and the Author corrected
twice in one morning. *Presumption named:* an element the
Author has personally re-sized twice gets its own step until
its scope is settled on evidence. *What would change the
choice:* step 22's Gather ruling the carry is the skill only,
delivered inside #1334 — then step 24 merges into step 23 at
its landing and the mapping records the merge.

**Decision 5 — Step the §E6 pre-tool denial as a decision only
(step 28), with no build attached.** *Far-side cost, priced:*
an open ruling sits in the middle of GR's section, and someone
must eventually spend a decision on a mechanism that may
belong to the host platform entirely. *Cost of the alternative,
priced:* omitting it repeats the census's own history — §E6 is
the one missed element neither round dispositioned, and an
unstepped, undispositioned element is precisely the coverage
gap's shape. *Presumption named:* a plan reformulation that
accounts for 16 of 17 missed elements and silently drops the
17th has failed its own commission. *What would change the
choice:* the ruling itself — once it falls, the step either
becomes a build (harness) or closes as dispositioned
(host-platform layer), and either way it leaves the open list.

**Decision 6 — Step the house's continuity question (step 35)
as a decision that falls due at the carry's landing, rather
than deciding it here.** Round robin 1's house-slice leg named
the question and expressly did not decide it, and this seat's
commission is the step list, not the house's memory policy —
deciding it in a reformulation would be a decision without its
Gather (the card's landed form is the decision's main input,
and it does not exist yet). *Far-side cost, priced:* the house
runs on the improvisation's prose forms until step 23 lands and
step 35 is decided — the desks' continuity files keep their
known defect (no verb can say which lines are stale) for that
span. *Presumption named:* a decision whose decisive input is
an unbuilt artefact is staged behind the artefact, not taken
blind to look decisive. *What would change the choice:* the
Author ruling the house adopts the card form (or stands as an
exception) ahead of the landing — then step 35 executes on her
word whenever she gives it.

---

## 3. Mapping — old 58 to new 79

Every old step accounted. Categories: **carried** (the act
stands in the new list, same act, state carried over);
**carried, scope narrowed** (the act stands, its verification
scope expressly bounded, the balance of its closing function
moved to a named new step); **new** (no old step; the act
enters from the rounds' records). No old step is retired, and
none is merged into another: both rounds read the old list
whole and found no step whose act had evaporated — the defect
was never in the steps, it was in what the derivation never
saw. (The two scope narrowings and the one scope note are the
only alterations to carried acts, and each is stated on its
step's face in §1.)

| Old | New | Category | Note |
|---|---|---|---|
| 1 | 1 | carried | Landed. |
| 2 | 2 | carried | Landed. |
| 3 | 3 | carried | Landed; the starter-authority correction stands in the step's text. |
| 4 | 4 | carried | Landed. |
| 5 | 5 | carried | Landed. |
| 6 | 6 | carried | Landed. |
| 7 | 7 | carried | Landed. |
| 8 | 8 | carried | Landed (code half); its form half is old 25 → new 34. |
| 9 | 9 | carried | Landed. |
| 10 | 10 | carried | Landed. |
| 11 | 11 | carried | Landed. |
| 12 | 12 | carried | Landed. |
| 13 | 13 | carried | Landed. |
| 14 | 14 | carried | Landed. |
| 15 | 15 | carried | Landed (executed by the GR desk; read back). |
| 16 | 16 | carried | Landed (executed by the GR desk; read back). |
| 17 | 17 | carried | Landed. |
| 18 | 18 | carried | Landed; its deployment read-back remainder stands on GR #1346's line, named on the step. |
| 19 | 19 | carried | In progress (GR #1187 build seated). |
| 20 | 20 | carried | In progress (shadow; the flip remains the Author's). |
| 21 | 30 | carried | Open (main's house step). Scope input added by round robin 1: its re-derivation reads GR #1347's record and reckons with step 23's protocol. |
| 22 | 31 | carried | Open (main's house step). |
| 23 | 32 | carried | Open (main's house step). |
| 24 | 33 | carried | Open (main's house step); sharpened by round robin 1 — the full re-key waits on the card as well as the address. |
| 25 | 34 | carried | Open (main's house step; step 8's form half). |
| 26 | 29 | carried, scope narrowed | Open. Verifies the map-system carry only; the reformulated whole's GR verification is new step 71. Moved ahead of the house section so GR's section closes on its own verification, as DD's does (old 46 → new 55). |
| 27 | 36 | carried | Landed. |
| 28 | 37 | carried | Landed. |
| 29 | 38 | carried | Landed. |
| 30 | 39 | carried | Landed. |
| 31 | 40 | carried | Landed. |
| 32 | 41 | carried | Landed. |
| 33 | 42 | carried | Landed. |
| 34 | 43 | carried | Landed, with remainders named on the five issues' faces. |
| 35 | 44 | carried | Landed. |
| 36 | 45 | carried | Landed, with its census scope note: the assembly form landed; the maintained-index packet is new step 23's build and DD's adoption of it is new step 56. |
| 37 | 46 | carried | Landed. |
| 38 | 47 | carried | Landed (PR #2515; the record at 233 entries). |
| 39 | 48 | carried | In progress (DD #2368 with DD #2474 riding). |
| 40 | 49 | carried | Open — the route-form decision stands on DD #2473's face. |
| 41 | 50 | carried | In progress (DD #2477; the landing act in flight). |
| 42 | 51 | carried | Open (rides behind new 47–50). |
| 43 | 52 | carried | Open (rides behind new 47–50). |
| 44 | 53 | carried | Landed. |
| 45 | 54 | carried | Landed. |
| 46 | 55 | carried, scope narrowed | Open. Verifies DD's map-system adoption; its packet clause reads on the assembly form. The reformulated whole's DD verification is new step 72. |
| 47 | 59 | carried | Landed in substance; its remainder rides old 48 → new 60. |
| 48 | 60 | carried | Landed. |
| 49 | 61 | carried | Landed. |
| 50 | 62 | carried | Landed. |
| 51 | 63 | carried | Landed. |
| 52 | 64 | carried | Landed. |
| 53 | 74 | carried | Resumed and closed on the standing record. |
| 54 | 75 | carried | Resumed and closed; its build shape is consumed by new step 50. |
| 55 | 76 | carried | Resumed and closed on the standing record. |
| 56 | 77 | carried | Resumed and closed; its machinery is consumed by new step 18. |
| 57 | 78 | carried | In progress (the GR clearance, in its own order). |
| 58 | 79 | carried | In progress (the adoption sequence; the ship re-proof waits on GR #1321). |

**New steps (21), each entering from the rounds' records:**

| New | Act | Enters from |
|---|---|---|
| 21 | Simulated runs in the demo repo (GR #1358) | The Author's commission, 2026-12-19 05:45 CST ("play out some simulated runs in the demo repo"); filed as GR #1358 and recorded on GR #1334's face as a required input. |
| 22 | The session carry's scope settled in GR #1334's Gather | The §E8 scope question as posed on GR #1334's face, with two legs' evidence; the satellites' explicit in/out, from the census's §A5/§A8/§D6/§F7 grades. |
| 23 | The session layer carried as the worker protocol (GR #1334) | GR #1334, commissioned 2026-12-19 04:46 CST; the census's §C2–§C6 missed family. |
| 24 | Pc-offload's mechanism and teaching form carried in GR | The Author's ruling, 2026-12-19 05:40 CST, with its lineage correction (05:41) and deepening (05:43). |
| 25 | The coverage instrument built (GR #1362) | Round robin 2, leg 1's §F6 answer: the instrument stands up; filed as GR #1362. |
| 26 | The perf-bench framework carried (GR #1360) | Round robin 2, leg 1's §D20 split; filed as GR #1360. |
| 27 | The GDScript law's generalized articles carried (GR #1361) | Round robin 2, leg 1's §F3 split; filed as GR #1361. |
| 28 | The §E6 pre-tool denial dispositioned | The census's §E6 grade (missed, no ruling); neither round dispositioned it. Stepped as a decision so it cannot drop silently. |
| 35 | The house's continuity forms decided against the card | Round robin 1's house-slice leg (main's own), which named the question and did not decide it. |
| 56 | DD adopts the session-card form | Round robin 1's DD leg and step 36's census note: "not yet a step… stands named… so the integration can step it." Stepped here. |
| 57 | DD builds the isolated-media skill set | Round robin 2's §E9 disposition (DD's layer), confirmed by DD's leg on its own evidence; staged in DD's order. |
| 58 | DD adopts the coverage instrument as a consumer | Round robin 2's DD leg: adoption confirmed, first source set named. |
| 65 | WDB adopts the session-card form | Round robin 1's WDB leg: the adoption "unstepped and stands named here so the integration steps it." Stepped here. |
| 66 | WDB adopts the perf framework, supplies subjects | Round robin 2's WDB leg, on leg 1's §D20 split; trigger: the game's perf phase. |
| 67 | WDB adopts the GDScript law and stands up its overlay | Round robin 2's WDB leg: the overlay stands empty (no warning configuration in project.godot at all). |
| 68 | WDB adopts the coverage instrument as a consumer | Round robin 2's WDB leg: adoption confirmed, first source set and prose seed named. |
| 69 | The local AI tuner as WDB's consumer build | Round robin 2's disposition (consumer whole); round robin 1's WDB holding (premature, want behind the playtest phase). |
| 70 | The bake runners as WDB's consumer build, conditionally | Round robin 2's disposition (consumer whole); round robin 1's WDB scope call (not a miss for this tree, on evidence). |
| 71 | Verify GameRight's reformulated carry | Decision 2 in §2: the old verification's scope does not reach the new sections. |
| 72 | Verify DepthDriver's reformulated adoption | Decision 2 in §2. |
| 73 | Verify the game tree's reformulated adoption | Decision 2 in §2. |

*Correction, 2026-12-19 — marked in place, per this packet's
discipline:* row 20's state line in the table above ("the flip
remains the Author's") stands superseded by the Author's
release-rule correction (2026-12-19 06:57 CST), as the
correction notes at step 20 in this file state.

**Mapping shape, totalled:** 58 carried (56 unchanged in act,
2 with narrowed scope — old 26 and old 46), 21 new, 0 split
into multiple steps, 0 merged, 0 retired. The count moves
58 → 79 entirely by addition: the old list's acts all stand;
what the old derivation never saw now stands stepped beside
them.

---

## 4. Premises the corrected frame fails

Named plainly, with the evidence. Nothing below is carried
forward for smoothness; each item states what the
reformulation does about it.

1. **The plan's founding frame premise — that the demo's
   working system is the address system, and GameRight's carry
   of it is the cure's whole shape (§1/§2 as originally
   written). FAILED.** Evidence: the census, read whole — 17
   of 76 elements missed, clustering in the session layer,
   the teaching layer, and three tool doors no inventory had
   graded; §1's own scoping bullet (integrated by round robin
   1) records that the plan's derivation repeated the carry's
   scoping. *Disposition in this reformulation:* the premise
   stands corrected in the plan's text (§1, §2) by the rounds;
   the step list now carries sections B, E, and G, which the
   failed premise had made invisible. No step derived under
   the premise is re-opened on this ground — both rounds read
   every step against the census and found each step's own
   premise standing (see item 4) — but no step is read as
   covering ground its derivation never saw.

2. **The #550 supersession claim — that the flow's Gather
   "superseded" the maintained-index model, so the session
   layer was dispositioned rather than dropped. FAILED as
   equivalence.** Evidence: GR #1347's function-by-function
   test (the functions were distributed into flow steps and
   records; the card form — one standing artefact, one
   sanctioned writer for its Approach, re-read whole after a
   compaction — was never carried, and the maintenance verb
   and maintained packet have no counterpart); round robin 2
   leg 1's correction C8; the Author's later commission, GR
   #1334, treating the family as a coverage gap to build.
   *Disposition:* step 22(c) states the build's premise in the
   corrected form, and steps 56 and 65 record the adoptions as
   fresh adoptions on the card's own evidence — not
   restorations owed by a prior disposition.

3. **The closing verifications' premise, as written — that
   old steps 26 and 46 verify their desks' adoptions whole.
   FAILED in scope.** Evidence: old step 26's enumeration and
   old step 46's enumeration name only map-system surfaces;
   old step 46's packet clause is satisfied by the assembly
   form (step 45's scope note), which the census grades as
   the packet idea's partial relative, not the maintained-
   index packet (§C6). Run as written today, either
   verification could pass while the session layer stood
   unbuilt and unadopted, and the plan would read as verified
   whole. *Disposition:* both steps carry with expressly
   narrowed scope (new steps 29 and 55), and new steps 71–73
   verify the reformulated whole. This is the one place the
   reformulation alters a carried act's meaning, and it is
   stated on both steps' faces rather than smoothed over.

4. **What did NOT fail — stated so the correction is not
   over-read.** Both rounds' verdicts stand: no individual
   step's premise failed the census on any board (round robin
   1's close, for DD, WDB, and the house slice alike). The
   map-system steps adopt systems the census grades carried
   (§B1–§B6, §D1–§D5, §D15, §D23, §E1–§E2), and their landed
   states are not disturbed by this reformulation. The
   failure was the frame's, and the reformulation's additions
   are priced as additions — not as repairs to steps that
   were never broken.

5. **Residues the rounds named but no leg weighed — not
   stepped, and not dropped.** (a) The retired-tools
   discipline (census §B5, rule 6): GameRight's retire*
   modules are a different thing from the demo's
   retired-commands home; the census named the gap for the
   round and no leg dispositioned it. (b) Hostify's reason
   (census §D18; round robin 2's unrecorded class U2): the
   fact stands, the reason stands nowhere. (c) The audit-era
   decision numbers (10, 12, 13, 16) rest on the carrying
   modules' own say-so, with no independent audit record
   (round robin 2's U1) — the "deliberately not carried"
   grades that cite them stand, priced accordingly. *Dispo-
   sition:* all three enter the coverage account (step 25) as
   rows in its seed — the census is the account's seed, and
   its named residues are rows with dispositions owed — rather
   than as steps here. Stepping them from this seat would
   invent the weighings the rounds did not perform; dropping
   them would repeat the coverage failure. If step 25's
   account flags any of them as load-bearing, it returns to
   the plan as a step at that act, on evidence.

---

*— Reformulation seat, main's desk, 2026-12-19. For main's
integration act: the list (§1), its weighing (§2), the mapping
(§3), and the failed premises (§4). Nothing in this file lands
anything.*

---

# Integration — the reformulation checked against the simulated-runs record (main, 2026-12-19)

The reformulation was written before the simulated-runs
record (GR #1358) landed; on the Author's catch, the
carry-touching steps were checked against the record
(~/workspace/coordination/reformulation-runs-check-2026-12-19.md).
Of 11 steps checked: 7 stand entire; 4 move on premise —
22, 23, 56, 65 — and none moves on division; the count
stands at 79. The corrected texts below govern for those
four steps, superseding their texts in the reformulation
section above. Step 21 stands complete (the record
stands; GR #1358 closed) — the tally moves to 43 landed,
7 in progress. Step 23's hold-at-the-boundary condition
stands discharged on the record's face. One disagreement
stands named and unresolved in the check record: the
reformulation's skill-or-interface framing against the
record's "three printings of one discipline"; it sits
inside step 22's Gather, where the plan already seats it.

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


---

# Adoption (the Author, 2026-12-19 06:25 CST)

Her words: "I think everything is good now. Can we make
it so?" The reformulated plan — 79 steps as integrated
and checked against the simulated-runs record — stands
adopted as the house's operative plan on her word. The
58-step derivation of 2026-12-18 is superseded entire.
The desks' orders read from the 79 from this act: GR
carries 1–29, the house steps 30–35 stand at main's
hand, DD carries 36–58, WDB carries 59–70, the
verifications of the whole stand at 71–73, and the
resumes at 74–79.

---

# Integration — the scoped pass on the fusion direction (main, 2026-12-19)

Commissioned by the Author (06:40 CST), sequenced behind
the Issues-as-task-system audit, and integrated in this
act. The pass read the twelve in-scope steps against the
audit's record and the fusion direction (Issues as the
interface, the demo's discipline underneath, the product
a machine-friendly ledger of the user-directed end).
Result: 5 steps stand entire (24, 30, 31, 32, 34); 7 take
text changes (22, 23, 28, 33, 35, 56, 65), none moves on
premise; GR #1200's scoping stands with its seam named.
Three new steps stand added as steps 80–82 (the
native-fields discipline; the Acceptance head at birth;
the label-vs-field cure on WhatDwellsBelow as its own
step). The plan now carries 82 steps. The escalation
test, applied on the record: bounded — a full round
robin is not warranted; all four task-system premises
stand on the audit's evidence, and what would change
that verdict is named in the pass's §5. The changed
texts, the new steps, and the verdict stand incorporated
below from ~/workspace/coordination/plan-scoped-pass-fusion-2026-12-19.md.
Her qualification on the carry's source (06:42 CST) also
rides: the demo's session system was still in
development, with rough edges, and the carried system
must accommodate configurations on the local-AI and Grok
model/subagent-routing front — named as an input to step
22's Gather.

## 3. The steps that change — text only, no premise moves

Each change below is additive or a state correction; the
governing texts (the reformulation as corrected by the
runs-check integration) stand except where a changed clause
is written out. Carriers and staging stand as written except
where a state line was overtaken by events.

**Step 22 — text changes (a fourth Gather item).** Items
(a)–(c) stand as corrected by the runs check. The fusion
direction poses a question the Gather does not yet carry:
the card's relationship to the issue. The audit's evidence:
an issue does not seed a session, and the survey→task
handoff has no board analog (§2.9, graded missing, the
session card the named carrier); the fusion read seats the
task grain *on* the card the issue seeds (§3.3) and makes
the issue itself the card of the ledger form (§3.4). Add:

> (d) the card's relationship to the issue, settled under
> the Author's fusion direction on the audit's record: the
> issue as the card's interface — the card seeded from the
> issue (the survey→task handoff's board form), the issue's
> task-grain steps living on the card, and the issue's own
> state (its fields, its kept-heads body) kept true under
> the ledger discipline the fusion states, so the two cards
> — the board's and the session's — are one task read at two
> grains, not two records that can disagree. GR #1200's
> resolution is a named input to this item (§2 of the
> scoped pass).

State line stands: **Gather-stage** (step 21's record
stands; the documentary Gather stands complete; the desk
already holds the fusion direction as a named input to this
Gather, staged in GR #1334's landing record).

**Step 23 — text changes (an interface clause).** The build
as corrected aims at the index; the fusion adds what the
build must state about its surface. Add to the build's
terms, after the preserve-list sentence:

> The build states the card's interface to the issue in the
> form step 22's item (d) settles: the card is seeded from
> an issue, its task items are that issue's finest grain,
> and nothing the card knows about the task's state
> contradicts the issue's surface. If item (d) settles after
> this build's draft stands, the seam is named in the
> landing record rather than smoothed.

Carrier and state stand: **In progress** (GR #1334; the
build's landing does not reopen on the fusion — the
question is the Gather's, as the desk has already staged
it).

**Step 28 — text changes (the ruling stands; the step's act
converts).** The plan's text reads "Open — ruling owed."
The ruling stands: the Author's (2026-12-19 06:27 CST,
verbatim: "A, and it's configurable/toggleable.") — (a)
GameRight ships the denial as its own mechanism, against the
desk's recommended split, which stands on the record as the
weighed alternative she ruled over; the mechanism ships
configurable and toggleable as part of the ruling. The
fusion does not move the step's substance — role denial is
enforcement, orthogonal to the ledger's grains; the audit
does not grade census §E6. Replacement text:

> **Step 28 (as ruled).** Build the role-scoped pre-tool
> denial as GameRight's own mechanism, under the Author's
> ruling (2026-12-19: form (a), configurable/toggleable):
> the denial sets ship in the harness, and the mechanism
> stands configurable and toggleable wherever it lands. The
> desk's split (denial sets as carried data, enforcement a
> host obligation) stands on the record as the weighed
> alternative the ruling ruled over. Until the build lands
> on its evidence, census §E6 stays open as
> un-dispositioned: the ruling settles the question, the
> build settles the element. — *Carrier: GR desk (the
> build's filing stands written with the desk's pending
> filings, behind the content-creation window).* —
> **Ruled; build owed.**

**Step 33 — text changes (the re-key's completion condition
widens).** The step re-keys main's ledger on the address;
its own sharpening already waits on the address and the
card. The fusion names what the re-keyed ledger must be
able to *read*: the audit's ledger requirement (§3.4) —
state readable from the boards' surfaces, deltas in the
signal journal, comments carrying neither — and its warning
(§2.8): a view over entries that don't state their state is
a reconstruction, which is what the re-key exists to end.
Add to the step's text, after "the desk key retires to a
routing fact":

> The re-key's completion is read against the ledger form,
> not the key alone: the ledger stands re-keyed when main's
> tracking reads a task's state from the board's surface
> and the journal's deltas — the address as its key, the
> card (step 23) as its session form, and the boards'
> entries stating their state under the native-fields
> discipline (proposed step N1) — rather than from
> continuity prose. Until the entries state their state,
> the re-key stands partial and says so.

Carrier and state stand: **Open** (main's to execute).

**Step 35 — text changes (the decision's question restated
in the ledger form; the decision and its due-date stand).**
The step poses: adopt the card form for house continuity,
or stand as a named exception. The audit reframes the
choice's terms: the house's continuity prose is one instance
of the general defect — state carried in prose because no
form states it — and the fusion's split is the general
answer (the card states the present; the journal appends
the past; comments are neither, audit §3.4). This is a
widening of the question, not a failure of its premise: the
decision is still main's, still falls due when step 23
lands, and the exception option still stands. Replacement
for the step's question clause:

> When step 23 lands, the house decides its continuity
> against the ledger form, not the card alone: either the
> house's continuity takes the fusion's split — a card
> surface stating the present, kept true by one writer and
> compacted, over the signal journal as the delta log the
> house already keeps — or the house stands named as a
> deliberate exception to that form, with its reason on the
> record. The desks' continuity files and main's memory
> system are decided together, as one form or one
> exception.

Carrier and state stand: **Open — decision owed** (falls
due when step 23 lands).

**Step 56 — text changes (the interface clause).** The
corrected text stands; add:

> The adoption includes the issue↔card seam as settled at
> step 22's item (d): DepthDriver's sessions seed their
> cards from issues, and the board discipline the seam
> presupposes (the grains and native fields of proposed
> step N1) is read as part of this adoption's evidence when
> it lands, not discovered after.

Carrier and state stand: **Staged behind step 23.**

**Step 65 — text changes (the interface clause, and a named
precondition).** The corrected text stands; add:

> The adoption includes the issue↔card seam as settled at
> step 22's item (d), through the harness, no local form.
> It presupposes the tree's board entries standing in
> their native fields — the label-vs-field cure of
> proposed step N3 — which is that step's act, not this
> one's; this adoption's landing record names whether the
> cure stood when the adoption landed.

Carrier and state stand: **Staged behind step 23.**

## 4. New steps proposed — candidates, weighed

Numbering is main's at integration; the candidates are
cited as N1–N3 here.

**N1. The native-fields discipline: families and waits
carried as data.** GameRight carries the filing form —
families stand as sub-issue membership under their parent
(the platform's rollup computing the parent's completion),
waits stand as native blocked-by links, grouping stands in
the native milestone field — and the reconciler family's
check flags the prose substitutes (a `blocked` label with
an empty blocked-by list; a family named in a body with no
sub-issue membership; a milestone carried as a label where
the field stands empty). The desks adopt the form on their
boards as it lands. *Evidence:* audit §2.4 (dependencies
missing in practice — DepthDriver #2473's `blocked` label
standing over an empty blocked-by list), §2.5 (the internal
queue missing — sub-issue totals 0 on all fourteen
specimens, families carried in prose, no parent showing its
own completion), §2.11 (state split across four surfaces
that can disagree), §4 items 2–3 ("the single cheapest
ledger upgrade available, since the field already exists").
*Weighing:* buys machine-followable dependencies and
computed parent progress — the ledger's §3.4 requirement
that state be readable from the surface — for no new
machinery: the fields exist and the platform computes the
rollup the demo ticked by hand. Costs: a filing-form change
at three desks and a one-time conversion of standing prose
families and waits into membership and links, at
content-creation prices the house currently feels. What
would change it: evidence that the reconciler's inference
already reconstructs families and waits reliably — the
audit reads the opposite (§2.4: the reconciler exists
substantially to reconstruct by inference what a `needs:`
line stated as data). Presumption named: that desks will
file in the form when the form is checkable — the same
presumption the claim grammar already vindicates on two
boards (§2.10).

**N2. The Acceptance head at birth.** A filing carries its
done-when as a required `## Acceptance` head in the body —
a checkable completion statement in the form GR #1365
exemplifies — checked at birth by the same family that
checks the rest of the filing form; an issue filed without
one is an unfinished filing, returned the way a landing
without a successor is returned. *Evidence:* audit §2.3
(done-when partial: the best filings honour the convention,
nothing enforces it — DepthDriver #2477's strong Gather
carries no acceptance head; WhatDwellsBelow #367 is a
527-character stub with no done-when of any kind; "the demo
required the line at creation; the board discovers its
absence at landing") and §3.2 (the discipline stated as the
fusion's birth rule). *Weighing:* buys checkable completion
at the grain the ledger needs — an issue whose done-when a
machine can hold it to — and it is the one fusion
discipline no in-flight work carries (steps 22–23 carry the
card; the comment dispositions carry the stream; nothing
carries the issue's own form at filing). Costs: filing
friction on every desk, and the standing risk that a
required head decays into boilerplate — priced against the
house's own test rule (a form that would pass anyway adds
nothing); the mitigation is in the form itself, that the
head must state a *checkable* equality or act, as #1365's
does, not a sentiment. What would change it: specimens of
acceptance heads standing checkable-but-unread at landings
— the landing record already cites the head or the landing
is incomplete, which is existing discipline, not new
machinery.

**N3. The label-vs-field cure on WhatDwellsBelow.** The
WhatDwellsBelow desk moves its grouping into the native
fields its labels currently impersonate — the milestone
into the milestone field — restates its desk convention in
the cured form, and brings its closure practice to the
house form (a landing record on the issue's face, in the
fixed form, as the closing act). *Evidence:* audit §2.2
(WhatDwellsBelow distorted: milestone carried as a label,
the native field empty on every specimen), §4 item 1 (the
distortion's mechanism — the reconciler reads the field,
flags `grouping-no-milestone`, and re-posts; WhatDwellsBelow
#367's entire comment stream is three copies of that flag:
the board disagreeing with itself in public, at
comment-budget prices), §2.7 and §4 item 4 (closure
desk-uneven — #427 closed with zero comments and no record
on its face). *Weighing:* the cheapest of the three
candidates and the only one whose defect is actively
spending the shared budget today; desk-local, specimen-
grade evidence, no dependency on N1's general form. Costs:
a label migration across the desk's open set and the
convention rewrite. The overlap with N1 is named, not
hidden: N1's WhatDwellsBelow adoption and N3 converge, and
if both stand, N3 is the desk's instance landing first —
folding N3 into N1 would stage a cheap, live cure behind a
three-board form change, which is the staging error the
house keeps naming. What would change it: the desk's label
convention proving load-bearing for some consumer the audit
didn't read — none stood in the specimens, and the desk's
own grouping pass read the native field as the target.

## 5. The escalation test, applied on the record

The test the commission states: do the plan's task-system
premises fail wholesale — which would warrant a full round
robin — or is the failure bounded to the scoped set?

The plan's premises that touch the task system, read against
the audit:

1. **The address (door.job) is the work address.** The audit
   confirms it: identity carried and improved (§2.1),
   grouping carried on two boards (§2.2). Stands.
2. **The missing session layer is a form, and GR #1334
   carries it.** The audit confirms it: resume and handoff
   graded missing *with the card as the named carrier*
   (§2.9), its absence priced by GR #1347's test. Stands.
3. **The boards can serve as the task system's surface once
   the discipline is carried.** The audit's fusion read is
   exactly this premise, stated by the Author and graded
   element by element: the platform's native machinery is
   "strictly stronger than the demo's hand-built
   equivalents" (§5), and every failing element's cure is a
   discipline the house already owns or has in flight — its
   own closing finding: "the gap is not capability, it is
   that the demo's discipline was treated as part of its
   tooling." Stands, with the disciplines now stepped
   (N1–N3, the text changes above).
4. **Claims stand outside the plan's steps, in their own
   apparatus's account.** Stands as an account boundary,
   with the seam named (§2 above) — the audit grades the
   apparatus's grammar as ledger-grade, which strengthens
   the plan's reliance on it without moving its ownership.

Against the wholesale test, the comparison cases are the
house's own: the census inverted a frame premise (the plan
had scoped to doors, jobs, and maps what was in fact a
session and teaching system), and the runs record inverted
a build premise (the packet was the product; the index was).
The audit inverts neither kind. No in-scope step's act has
evaporated; no step's founding assumption is contradicted by
its specimens. What the audit proves failing is *practice on
the boards* — fields standing empty, grains standing unused,
a stream standing in for a ledger — graded at the element
level, each failure with a carrier in flight (GR #1334; the
comment-traffic dispositions) or proposed in this pass as an
addition (N1–N3). Additions and text changes are the scoped
instrument's whole output; a re-reading of all 79 steps
against the fusion would re-spend the heavy instrument on
steps the direction does not touch, four days after the last
one closed.

**Verdict: bounded. A full round robin is not warranted.**
What would change it: evidence that the fusion's
disciplines cannot be enforced on the platform — sub-issue
rollup or blocked-by semantics failing at scale, the
Acceptance head decaying wholesale into boilerplate — which
would put premise 3 itself in question. That evidence does
not exist yet, and no further pass over documents can
manufacture it; it can only come from the stepped work
landing and being read.

---

*Pass record: 12 steps in scope (22, 23, 24, 28, 30, 31, 32,
33, 34, 35, 56, 65) — 5 stand, 7 take text changes, 0
premise moves; GR #1200's scoping stands with its seam
named; 3 new steps proposed (N1 native fields, N2 Acceptance
at birth, N3 the WhatDwellsBelow cure); escalation verdict
bounded, no full round robin. Sources: the audit whole; the
adopted plan's reformulation, runs-check integration, and
adoption sections; step 28's ruling and the fusion
direction in the Author's words as recorded in the main
chat, 2026-12-19.*

---

# Integration — the scoped pass on the Author's qualification note (main, 2026-12-19)

Commissioned by the Author (06:43 CST: "Do the same
thing for this note, I guess.") and integrated in this
act. The pass hunt the adopted 82 for two assumptions
her note (06:42 CST) withdraws — the demo's session form
treated as finished, and a single fixed routing
configuration presumed. Fifteen steps in scope: 6 stand
(21, 25, 26, 27, 28, 29); 9 take text changes (22, 23,
24, 35, 56, 65, 71, 72, 73); no premise moves; no new
steps — two candidates weighed and declined with
change-conditions named. The maturity presumption sat
in one governing sentence (step 23's preserve list, now
a discipline checklist with a maturity valve); the
configuration presumption was an absence — no step
stated the routing points vary, though the demo varied
at four of them within one discipline. The
configuration requirements CR1–CR4 stand stated for step
22's Gather to adopt or amend. Escalation: bounded —
a full round robin is not warranted; what would change
the verdict is named in the pass's §6. The changed
texts, the requirements, and the verdict stand
incorporated below from
~/workspace/coordination/plan-scoped-pass-qualification-2026-12-19.md.
The count stands at 82.

## 3. The steps that change — text only, no premise moves

Each change is additive or a clause replacement, written
out below; carriers and staging stand as written. The
changes carry two threads throughout: **(M)** the source
was in development — preservation is of the discipline,
not a freeze of the played form; **(C)** the routing
points are configuration, under the requirements stated
in §4.

**Step 22 — text changes (a fifth Gather item).** Items
(a)–(d) stand as corrected by the runs check and the
fusion pass. The note poses two questions the Gather does
not yet carry: the source's maturity, and the
configuration surface. Add:

> (e) the carry's configuration surface and its source's
> maturity, settled on the Author's qualification
> (2026-12-19: the demo's session-plan/session-context
> system "was still in development and may have some
> rough edges," and she "was still tinkering with local
> AI and Grok model/subagent routing on that to hone the
> token efficiency" — "there will be some configurations
> we'll have to accommodate on that front"): (i) the
> routing points stated as configuration, each with its
> named default — the launcher actor, the
> gather-refinement arm (the demo's local-model pick,
> §C7 of the census, against the carried agent arm), the
> packet's consumption form (MCP lookup, CLI file), the
> offload targets per work class — under the requirements
> of the qualification pass's §4, which the Gather adopts
> or amends on its record; (ii) the played form's rough
> edges stated element by element — carried as-is, cured
> in the carry, or left to configuration — with reasons,
> in the same explicit in/out discipline as item (b): the
> runs record's named roughness (the summary read form's
> uneven coverage, already priced at item (a); the
> documents-vs-lived divergence of disagreement 1; the
> printed-output-only steps of preserve item 15; the
> gate's count-not-diagnosis verdict of item 16) is the
> starting list, not the whole of it.

State line stands: **Gather-stage.**

**Step 23 — text changes (the maturity valve, and the
configuration clause).** The corrected text's governing
sentence for the build's check — "The build is checked
against the runs record's 16-item carry-preserve list
line by line" — treats the played form of an
in-development system as a specification. Replace that
sentence with:

> The build is checked against the runs record's 16-item
> carry-preserve list line by line — as a discipline
> checklist, not a freeze: the source system was still in
> development when it was played (the Author's
> qualification, 2026-12-19), and where a preserved item
> is an artefact of that unfinished state, the build
> cures it and names the cure in the landing record,
> under the same naming discipline as a disagreement.
> Preservation is of the discipline the items state; a
> preserve item the Gather's item (e)(ii) settles as a
> rough edge is checked against its settled disposition,
> not against the played form.

And add to the build's terms, after the
"Generalized: no Grok Build specifics, no weekly
changelog versioning" sentence:

> The protocol's routing points are configuration, not
> fixed form, under step 22's item (e) settlement: the
> build ships a named default configuration — the demo's
> played form as the reference configuration — and the
> points vary by declaration from it, never by silent
> fallback (the refusal posture applies to configuration:
> an undeclared point takes the named default or refuses;
> it does not improvise). Token efficiency is the
> configuration surface's stated purpose: a configuration
> declares the context spend its choices imply, so
> configurations are compared by reading, not by
> impression — the tinkering the Author was doing on the
> source becomes, in the carry, a measurable surface
> rather than one frozen tinker-state.

Carrier and state stand: **In progress** (GR #1334; the
build's draft stands — the clauses govern its landing
record and its Gather-dependent terms, and reopen nothing
already drafted except where the draft presumes a fixed
routing the settlement moves).

**Step 24 — text changes (the offload's routing stated
as configuration).** The step carries pc-offload's
mechanism and teaching form at step 22's settled scope.
The offload is itself a routing discipline — which work
leaves the session for the User's PC — and its text
currently carries the demo's practice as the form. Add:

> The offload's routing — which classes of work go to the
> User's PC, through which queue, under what declaration
> — is carried as configuration in step 22's item (e)
> settlement: declared per adopting tree, defaulting to
> the demo's discipline, and never silently re-routed.
> DepthDriver's live lane operation is untouched, as the
> step already states; what the configuration governs is
> the carried form an adopter declares, not DD's standing
> practice.

Carrier and state stand: **Gather-stage** (rides step
22's decision, now including item (e)).

**Step 35 — text changes (the decision's evidence gains
the house's own configurations).** The step's question,
as restated by the fusion pass, falls due when step 23
lands. The house's sessions do not run on the demo's
stack: main's and the desks' sessions run under this
house's own hosts and model/subagent configurations,
which are the qualification note's subject at the house
layer. Add to the step's text, after the replacement
question clause the fusion pass wrote:

> The decision reads the configuration question as part
> of its evidence: the house's continuity must serve the
> hosts and routing configurations the house actually
> runs — not the demo's — and a card form that only
> serves one host's sessions is, for the house's
> purposes, a named exception of the same kind the step
> already contemplates, stated on the decision's record
> either way.

Carrier and state stand: **Open — decision owed** (falls
due when step 23 lands).

**Step 56 — text changes (adoption under the desk's
declared configuration).** The corrected text stands;
add:

> The adoption is made under DepthDriver's declared
> configuration of the carried protocol's routing points
> (step 22's item (e) settlement): which launcher,
> gather arm, packet form, and offload targets DD's
> sessions run is DD's declaration on its adoption
> record — DD operates local AI as standing practice, and
> its configuration is expected to differ from the
> reference — not an inheritance of the demo's
> tinker-state or of GameRight's default.

Carrier and state stand: **Staged behind step 23.**

**Step 65 — text changes (adoption under the tree's
declared configuration).** The corrected text stands;
add:

> The adoption is made under the tree's declared
> configuration of the carried protocol's routing points
> (step 22's item (e) settlement), stated on the
> adoption's filing: this tree's Build sessions are the
> demo's own descendant line, and where the tree keeps
> the demo's routing by choice it states that as a
> choice — the reference configuration adopted
> deliberately, not inherited silently.

Carrier and state stand: **Staged behind step 23.**

**Step 71 — text changes (the verification names its
configurations).** The step verifies the session layer
"read back as a working loop." As written, the loop is
read in one unstated configuration — by default, the
reference. Add to the step's text, after "the packet
builds from the maintained index":

> — read in the reference configuration, and in at least
> one declared variant that differs from it at a routing
> point the Gather's item (e) settled as load-bearing
> (a different gather arm, or a different packet form):
> the loop stands verified as a *configurable* loop, not
> as one configuration's loop, and the verification
> record names the configurations it exercised and any
> point where a variant's behaviour diverged from the
> reference's,

Carrier and state stand: **Open** (runs as sections A–B
land).

**Step 72 — text changes (the verification reads DD's
declared configuration).** Add to the step's text, after
"on the card's own read":

> in the configuration DepthDriver declared at step 56's
> adoption — the verification reads the adoption as made,
> not the reference configuration in its place,

Carrier and state stand: **Open.**

**Step 73 — text changes (the verification reads the
tree's declared configuration).** Add to the step's text,
after "a WDB session runs on the card form in the tree's
own work":

> under the configuration the tree declared at step 65's
> adoption,

Carrier and state stand: **Open.**

## 4. The configuration requirements

Stated here for step 22's Gather to adopt or amend on its
record (step 22's item (e) cites this section). They are
requirements on the carried form, not on any one build's
internals.

- **CR1 — The routing points are declared configuration,
  at tree grain.** Four points, from the demo's own
  variation (§1): (a) the *launcher actor* — what
  composes a session's first message and launches it;
  (b) the *gather-refinement arm* — local model, agent
  step, or none, over the mechanical seed as the floor;
  (c) the *packet consumption form* — MCP lookup or CLI
  file; (d) the *offload targets* per work class — local
  execution or the User's PC queue. The grain is the
  adopting tree's declared configuration (the profile
  layer the starter already ships, census §A4), with a
  per-route (door) override where a door's work genuinely
  differs — not per-session improvisation: the start card
  must be able to state the session's whole working law
  in one output (preserve item 5), and a configuration
  the card cannot state is one the session cannot be
  held to.
- **CR2 — A named default ships; variation is by
  declaration, never by fallback.** The default is the
  reference configuration: the demo's played form, whole.
  An adopter with no opinion gets the played system. A
  point an adopter's declaration does not mention takes
  the named default or refuses — the source's refusal
  posture (preserve item 1: named routes, no silent
  fallback, the base is never the fallback) applies to
  configuration exactly as to routing.
- **CR3 — Token efficiency is the surface's stated
  purpose, and configurations declare their spend.** The
  tinkering the note names was *for* token efficiency;
  the carry makes it measurable: a configuration
  declares, per routing point, the context spend its
  choice implies (which arms run, what bodies they buy,
  at what cap), so two configurations are compared by
  reading their declarations and their sessions' delta
  logs — not by impression. A configuration that cannot
  state its spend is not a configuration the form
  accepts.
- **CR4 — Carried-from-development is a marked state.**
  Elements carried from the in-development source are
  named as such in the carry's records (the coverage
  account's rows, step 25, can cite the mark), and the
  landing record's disagreement clause extends to
  maturity deviations: a rough edge cured in the carry
  is named as cured, a rough edge carried as-is is named
  as carried — neither silently preserved nor silently
  dropped. The mark retires element by element as the
  carried form's own evidence replaces the played
  record's.

## 5. New steps proposed — candidates, weighed

**Candidate Q1. A second playing: the loop under a
variant configuration and a larger task.** The runs
record names its own limits (one small doc-edit task;
the loop unexercised under a large, multi-system change;
one configuration played). A second playing — a
multi-system task, the gather arm varied — would price
CR1–CR3's defaults on played evidence rather than on the
demo's single tinker-state. *Weighing:* the benefit is
real but the sequencing is wrong as a step: steps 22–24
are the plan's long pole and the Gather can commission
playings as its own evidence without a plan step
standing over it — the first playing was itself
commissioned inside the round's work, not as a
pre-existing step's act, and step 21 stands in the list
because the round needed the record to exist before the
Gather, which is not this candidate's situation. The
configuration defaults do not wait on it either: CR2 sets
the default as the played form, and adopters' readings
(step 71's variant clause, as changed above) generate
the comparative evidence in the ordinary course. *What
would change it:* the Gather finding a routing point
whose default it cannot set from the demo's record — a
point where the played form is silent and the choice is
load-bearing. Then a playing is the Gather's evidence to
commission, and if it must precede the settlement, main
can step it at integration on the Gather's record.
**Recommendation: no new step; the watch condition is
named.**

**Candidate Q2. The configuration surface as its own
build step, split from step 23.** *Weighing:* the
configuration surface is a property of the worker
protocol's form — its points are the protocol's own
joints (launcher, gather, packet, offload) — and
splitting it into a second carrier would stage a second
build over GR #1334's in-flight draft, the staging error
the fusion pass declined for update discipline on the
same ground. Its settlement belongs in the Gather (step
22, item (e) as added) and its build inside step 23's
terms (the clauses as changed). **Recommendation: no new
step.**

## 6. The escalation test, applied on the record

The test, as the fusion pass stated it: does the note
invert a premise the plan stands on — which would
warrant a full round robin — or is its effect bounded to
the scoped set?

The plan's premises the note could touch:

1. **The missing session layer is a form, and GR #1334
   carries it.** The note does not say the form is not
   missing, or that the carry is wrongly aimed. It
   qualifies the *source* the form is carried from — in
   development, rough-edged — and the runs record and
   census already carry that qualification's evidence in
   pieces (§1). A source's immaturity changes how its
   form is preserved (discipline, not freeze — step 23's
   changed clause); it does not evaporate the carry's
   act. **Stands.**
2. **The played record is the carry's fullest evidence,
   and steps 22–24 rightly treat it as a required
   input.** The note does not contradict the record; it
   warns against over-reading it — and the record warns
   the same way about itself (its task-load weighing).
   The pass's changes price the warning into the steps
   that consume the record. **Stands.**
3. **The carried protocol is one protocol, adopted by
   the trees in the carried form (steps 23, 56, 65).**
   This is the premise nearest the note: if
   "configurations we'll have to accommodate" meant the
   carry is a *family* of protocols, step 23's premise
   would move from carrying a form to carrying a family,
   and 56/65 with it. On the evidence it does not mean
   that: the demo's own system already varied at the four
   points of §1 *within* one discipline — one index, one
   card, one refusal posture, three printings of one law
   (the runs record's own finding) — and the starter
   already generalizes the entry layer into profiles
   without ceasing to be one harness. Configuration at
   declared points inside one form is the demo's own
   shape, stated at last. **Stands, with the watch
   condition named below.**
4. **The boards and the house can adopt the carried form
   as their working surface.** Untouched by the note;
   graded by the fusion pass's audit and standing there.
   **Stands.**

Against the wholesale test, the comparison cases remain
the house's own: the census inverted a frame premise,
the runs record inverted a build premise, the audit
inverted neither and this note inverts neither. No
in-scope step's act has evaporated; no founding
assumption is contradicted. What the note proves is that
two properties of the carry — the source's maturity and
the routing's configurability — stood *unstated* in the
steps that most depend on them. Unstated properties are
cured by text: a Gather item, two clauses in the build,
one clause in each adoption, a naming duty in the
verifications. That is the scoped instrument's whole
output, again.

**Verdict: bounded. A full round robin is not
warranted.** What would change it, named as the fusion
pass named its own: (i) evidence that the demo's session
system was *abandoned* mid-development rather than in
development — a dead end, not a reference — which would
put premise 1 in question; nothing in the record says
so, and the runs played the system as a working loop
that completed a real task end to end. (ii) The Gather,
at step 22's item (e), finding a routing point where
configurations diverge so far that no single form holds
them — premise 3's watch condition — which would be a
division question for the Gather to bring back, not a
failure this pass can manufacture from documents. Both
conditions can only be settled by the stepped work
landing and being read, which is where the plan already
puts them.

---

*Pass record: 15 steps in scope (21–29, 35, 56, 65,
71–73) — 6 stand (21, 25, 26, 27, 28, 29), 9 take text
changes (22, 23, 24, 35, 56, 65, 71, 72, 73), 0 premise
moves; the remaining 67 steps searched and cleared by
class, with steps 49 and 69 read and cleared in place.
Configuration requirements CR1–CR4 stated for step 22's
Gather. Two new-step candidates weighed, both declined
with their change-conditions named. Escalation verdict
bounded, no full round robin. Sources: the adopted plan
whole (the reformulation, the runs-check integration, the
adoption, the fusion scoped pass's integration); the
census whole; the simulated-runs record whole; the
Author's note in her words as recorded in the main chat,
