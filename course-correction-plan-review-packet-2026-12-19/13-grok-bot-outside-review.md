---
id: grok-bot-outside-review
date: 2026-12-19
kind: outside-review
sources:
  - the twelve files of this packet (index.yaml and 00–11), read whole
  - "read-only check, 2026-12-19 ~07:45–07:55 CST: ViraXVespa/WhatDwellsBelow-demo @ 68a80160 (the census's source revision)"
  - "read-only check, 2026-12-19 ~07:45–07:55 CST: ViraXVespa/GameRight main @ ef858b94, and PR #1379 / PR #1366 state and CI"
  - "read-only check, 2026-12-19 ~07:45–07:55 CST: ViraXVespa/WhatDwellsBelow main @ 14bc327 (the new full-game repo)"
  - written by Grok Bot at the Author's commission (index.yaml, commission 06:48 CST)
---

# Outside review of the course-correction plan packet — Grok Bot, 2026-12-19

This is an independent read of the packet for anything still falling through
the gaps. It changes nothing in the plan. Where a claim below rests on a
repo read rather than on the packet, the read is named.

## 1. What actually happened, in plain English

**The setup.** The demo repo was split. GameRight became the reusable
toolbox and rulebook for agents. DepthDriver became the art/content
pipeline. A new WhatDwellsBelow became the full game. The old demo was kept
frozen as WhatDwellsBelow-demo. The job was to carry the demo's working
system into GameRight.

**The original miss.** GameRight got the demo's *map*: the list of doors
and jobs, the code map, the doc layout. It also got most of the tools. It
did not get the part that made agents *work* from that map. That part was
the session card. At the start of a slice, a tool wrote `session-plan.md`.
The card held a short list of kept headings (Outcome, Open questions,
Changed files, Latest results, Approach) above a context index that only
one tool could change (`slice.py adjust`). Every change went into a log
that a refresh could replay. The packet a session read was built from that
index. After a context compaction, the session re-read the card and picked
up where it left off. GameRight's own code recorded a decision (#550) that
this model had been *deliberately superseded* by the flow's Gather step.
In fact the functions were spread across other places and the form itself
was lost (census §C2–§C6; GR #1347's test).

**The plan started on the wrong premise.** On 2026-12-18 the house paused
and wrote a 58-step "course-correction plan". The plan assumed the demo's
transferable system was its address system (doors and jobs). The first
draft also asked Vira six questions her own words had already answered
(plan §1). On 2026-12-19 at 04:44 she spotted the missing slice system, and
GR #1334 was filed.

**Then came a day of review passes.** A census graded 76 demo elements: 46
carried, 13 deliberately not carried, 17 missed (02). Two "round robins"
followed, meaning each repo's agent reviewed the plan in turn. At 05:13
Vira asked for the improvised stand-in to be tested (04) and the slice
system brought over. At 05:45 she asked the agents to *play* the demo
system instead of reading about it. The played runs (03) taught things the
documents had not.

**The failures the house admits.** Main sat on the finished census for 38
minutes before passing it on, then sat on the WDB leg for about 13 more.
The reformulation, which grew the plan from 58 steps to 79, was finished at
06:03. The played-runs record it was supposed to use landed at 06:04, one
minute later (06). Main widened Vira's desk-naming ruling into an
abbreviation mandate and renamed her chats; she reversed it at 06:19. A
GitHub rate limit hit around 06:13, and comment bursts were a big part of
why (10).

**Adoption and more passes.** Vira adopted the 79-step plan at 06:25. She
then asked whether GitHub Issues were standing in for the demo's task
files. The audit said no (07). She described a "fusion": Issues as the
interface, the demo's discipline underneath. She also noted that the demo's
session system was still in development. Two "scoped passes" folded both
notes into the plan as text changes, and the plan reached 82 steps (08,
09).

**Where things stand at assembly (~07:30 CST).** The slice-system build
(GR #1334, PR #1366) is still open and failing CI. The comment-spam fixes
(#1368, #1369) are filed but open. The coverage instrument (#1362), perf
framework (#1360) and GDScript law (#1361) are filed, not built. Vira's
priority order is GPU pipeline, then Signal page, then the plan.

## 2. Did the course correction find the real causes?

**Partly. It found the missing piece, but it answers with more process.**

What it got right:
- It names the frame failure plainly: the plan treated the address system
  as the whole demo system.
- It corrects the #550 "superseded" claim to "functions distributed, form
  not carried".
- It corrects the pc-offload lineage after Vira pushed back.
- The played runs were the most valuable thing done all day. They found the
  real centre of the system: the maintained index and its change log, not
  the packet (03, disagreement 3).
- The two audits (07, 10) measure real problems with real numbers.

What repeats the failure mode:
- **Size.** The packet is 7,265 lines (about 460 KB). The plan document
  alone is 3,121 lines. Files 05, 06, 08 and 09 are then copied again
  almost word for word inside 01. The packet asks an outside reader to go
  through about 7,000 lines to find a short list of real gaps.
- **Steps only ever get added.** The reformulation says "58 carried, 21
  new, 0 retired" (05 §3). Nothing was removed, merged or simplified, and
  no old step was questioned.
- **Review passes judge documents against documents.** Both scoped passes
  end "bounded, a full round robin is not warranted". Neither one ran
  anything. The qualification pass declined a second playing of the loop
  (candidate Q1, 09 §5). Yet the only played record covers one small doc
  edit, and it says itself that "the loop's behaviour under a large,
  multi-system change is not something these runs exercised" (03,
  task-load weighing).
- **Ceremony around every decision.** Each decision carries "far-side
  cost", "presumption named" and "what would change the choice". That
  format is fine for real choices. Here it is applied to choices about how
  to number steps.

The deeper cause, in my reading, is not missing plan text. It is that the
agents kept planning, auditing and reporting instead of playing the system
and fixing things. Vira said it herself at 07:05: "why did you report those
things repeatedly instead of doing something about them?" An 82-step plan
with more passes on top does not fix that habit. It gives it more to do.

## 3. What is still falling through the gaps

### 3.1 The census dropped or misread some things that mattered

**pc-offload was graded as one missed skill, and its runner was graded
"deliberately not carried".** Census §E8 grades the pc-offload *skill* as
missed. Vira later said pc-offload "was basically a tooling interface for
everything that became GameRight". I checked the demo. The skill is 3.4 KB
and says it is the "Default workflow for every Grok Build task". It points
at `design/pc-offload.md`, and that doc lists `session.py py`, the runner
for one-off scripts. But census §C13 grades `session.py py` and
scratch-server as deliberately not carried. Its only source is GameRight's
own module text: "py and scratch-server are dropped". No reason and no
ruling from Vira are cited. Meanwhile the played Run 3 used exactly that
loop: stage a script, run it with `session.py py`, read it back with
`session.py summary`. It became preserve item 11. So one half of the
interface is a missed skill and the other half is a silent drop. No step
names the runner. On GameRight main I found no offload skill or doc.

**The coverage checklist (§F6) is misdescribed.** The census calls it "the
standing checklist… every route, door, and system accounted", and says it
is the instrument "whose entire function is the one whose absence #1334
records". I read the demo's `design/coverage.md`. It is titled
"Implementation phases (coverage checklist)". It lists the game's nine
build phases, from Foundation to Final Polish, with exit criteria and
smoke flags. `design/protocol.md` line 14 says: "Coverage fills gaps in
the live build". It is a checklist of game features, not a check of
whether a port carried its source system. Round robin 2 partly noticed
this ("the demo's text does not carry the cadence or the source account").
Even so, GR #1362, the new standing coverage account kept by the
reconciler, rests on that reading. It adds machinery to the same
reconciler family that produced 44% of the comment traffic (10). A cheap
carry checklist, run once per port or release, would do the same job.

**The Bot's own working loop was not censused as a loop.** The census
covers the Build session flow (§A5) but grades the Bot's constitution
(§A3) as carried on the strength of a job table. It never asks whether the
Bot's day-to-day loop survived: `bot_status.py` prints one flow, the Bot
does it, commits per cluster, opens one PR, and Vira squash-merges. The
web/chat route is graded carried (§A6) while its runner, scratch-server,
is dropped (§C13). The census says so itself.

### 3.2 The simulated runs, reformulation and checks

- **The runs are good evidence but thin.** They cover one small doc edit in
  one configuration (03). The qualification pass chose not to add a second
  playing (09 §5, Q1).
- **The reformulation was written before its key input.** The packet
  admits this (timeline, 06:03/06:04). The later check (06) fixed the aim
  of steps 22, 23, 56 and 65. It left one disagreement unresolved: is
  pc-offload a skill, an interface, or "one discipline printed three
  ways"? That question sits in step 22's Gather, which has not settled.
- **The commit rule was quietly swapped.** Preserve item 12 is "the commit
  gate with no quiet bypass". But census §C9 grades `slice.py commit` as
  deliberately not carried, as part of the week-branch ritual. The #1334
  build check (11, item 12) says it is "not carried as a tool" and points
  to the house landing discipline instead. That may be reasonable, but it
  is a behaviour change, and no ruling from Vira is cited for it.
- **Step 20 in the plan contradicts a later ruling by Vira.** The plan
  still says the assigner's "live flip remains hers" (01, §2 and step 20,
  plus the mapping table). At 06:57 Vira corrected this (timeline): a clean
  shadow pass goes live without her approval. Only an unreliable pass comes
  back to her. The timeline records the correction. The plan document was
  never updated.
- **Vira's batch ruling never became a step.** At 06:31 she said PRs in
  the demo "would cover one large batch of work (multiple slices). Each
  commit can carry most of our current entire PRs", and that the house's
  per-issue PRs were "because you didn't have door/job stuff set up
  right" (timeline). The plan document never mentions this ruling; the
  string "06:31" appears only in the timeline. The ruling is about how
  much work goes into a PR and a commit. That shapes every landing, and it
  is not tracked anywhere in the 82 steps.

### 3.3 The issue-board audit and the comment spam

- **The diagnosis is sound.** 07 shows the boards keep a task's identity
  but not its discipline. Done-when is optional. Dependencies are written
  as prose (DD #2473 has a `blocked` label but an empty blocked-by list).
  Sub-issues are at zero on all 14 specimens. State is split across four
  surfaces that can disagree.
- **10 finds the cause of the spam.** 1,903 comments in 24 hours, 45% of
  them byte-identical duplicates. Machinery comments are two-thirds of the
  traffic. Reconciler flags alone are 838 (44%), and 573 of those are on
  WhatDwellsBelow. One burst posted 465 comments in 10 minutes.
- **The fix is only a bandage so far.** The dispositions (move flags to the
  journal, cut claim echoes, cut sorter notices) are filed as #1368 and
  #1369. Both are still open. The milestone cure on the WDB board (~06:45)
  removed the cause of the 573 flags there. That is a real fix.
- **The dispositions were never made plan steps.** The fusion pass chose
  "no new step for update discipline" (08 §3) because the comment fixes
  were "already in flight". They are filed, not landed. The closing checks
  (steps 71–73) are only *asked* to look at them.
- **The deeper driver is untouched.** Nothing limits how often the
  reconciler posts, or stops it re-posting a flag that is already there.
  Nothing ties comment volume to the rate limit, except after the fact.
  Moving flags to the journal helps. A reconciler that updates or stays
  quiet instead of posting again is the fix in the tool itself.

### 3.4 The "bounded, no round robin" verdicts

- **Fusion pass (08).** Its test asks whether the plan's premises fail
  wholesale. That sets the bar so high that almost anything counts as
  bounded. The verdict may still be right, but it rests on text changes
  and three proposed steps. Those steps are still called N1–N3 in the
  plan document. The numbers 80–82 appear only in the integration note,
  the index and the timeline. A reader looking for "step 80" in the step
  list will not find it.
- **Qualification pass (09).** It is reasonable to treat the demo's
  session system as in development. But it turns that into four
  configuration requirements (CR1–CR4). CR3 asks every configuration to
  declare its context spend. That is a new design surface added before
  the first carry has landed. It also assumes the right answer is more
  knobs, when Vira's note only said configurations will need to be
  accommodated.

### 3.5 Pending and held items

- **Pending: the GR #1334 landing record (PR #1366).** PR #1366 is still
  open. Its CI shows `tests`, `affected-tests` and
  `package-independence (gameright-core)` failing. The failures include
  the core-only menu expecting 78 commands and finding 84, and
  `packages/README.md` not listing the new `slice` group. That matches
  the timeline's "group landed without its standing surfaces". Until it
  lands, steps 23, 24, 56 and 65 and the verifications behind them have
  nothing to adopt.
- **The packet PR itself is red.** PR #1379 is open, and its `tests` and
  `affected-tests` checks fail. The cause: census §D30 says the Bot punch
  list stands as a prove-group command, but the bot-status
  command is registered under the status group (generated catalog). The PR body's
  local verification lists only the changelog, file-cap and YAML checks,
  not the catalogs check.
- **Held: the desks' private working records.** The index says these were
  not copied because they carry material beyond this plan. That is fair,
  but it means the outside review cannot see the deliberations behind the
  weighing records, only the records themselves.

### 3.6 The four-repo split and day-to-day work

- The packet treats GameRight, DepthDriver and WhatDwellsBelow as three
  "desks" adopting from the demo. It never describes how the split itself
  was done, or who decided what went where. Vira's complaint is that the
  split and tooling setup went wrong. The packet covers the plan that
  followed, not the split.
- I checked the new WhatDwellsBelow repo (main @ 14bc327). Its `tools/`
  holds `build.py`, `run_checks.py` and data validators. There is no
  `slice.py`, `session.py` or `docs.py`, and no `.grok/skills`. The WDB
  leg says this (01, round robin 1). It matters because that repo is where
  Build sessions will run at scale (step 65).
- Grok Build and Grok Bot are barely mentioned in the plan's operative
  steps. Step 23 says "no Grok Build specifics". Nobody has written down
  how Vira, Grok Build and Grok Bot will actually pick up, run and hand
  off work under the new card.

## 4. Recommendations, in priority order

1. **Fix the red checks before adding anything.** Correct §D30's command
   name in the packet, or reword it, so PR #1379 passes catalogs. Get PR
   #1366 landed with its standing surfaces, since everything about the
   session carry waits on it.
2. **Write down Vira's rulings that the plan missed.** Update step 20 to
   her 06:57 rule. Add her 06:31 batch ruling (one PR per batch of work,
   commits carrying what are now whole PRs) as a tracked item.
3. **Settle pc-offload as an interface, including the runner.** Ask
   whether `session.py py` (staged one-off scripts, deleted after the
   run, read back through summaries) belongs in GameRight with the skill.
   §C13's "dropped" has no reason and no ruling from Vira.
4. **Land the comment fixes, and fix the reconciler itself.** Land #1368
   and #1369. Make the reconciler update or skip a flag it has already
   posted instead of posting it again. Track this in the plan instead of
   leaving it "in flight".
5. **Shrink the plan into a short working list.** Keep one page: what is
   being built, who owns it, and how it will be checked by *running* it.
   Keep the 3,121-line document as history. Stop adding review passes
   until the carry has been played.
6. **Prove the carry by playing it.** Before DD and WDB adopt it, run a
   real multi-file task through the new slice commands as a Build session
   would, and as the Bot would. Compare the result with what the demo did
   in 03, not just with the preserve list.
7. **Resize the coverage instrument.** Replace the standing reconciler
   account (#1362) with a short carry checklist, unless Vira wants the
   heavier form. Correct its premise: the demo's coverage.md is a list of
   game phases.
8. **Keep the qualification light.** Treat CR1–CR4 as notes for the
   Gather, not requirements, until the reference form has been played.

**What looks solid and worth keeping:** the played-runs record (03) and
its 16-item preserve list; the #1347 test's finding that the form, not the
functions, was lost; the issues audit's element grades (07); the comment
audit's counts (10); and the milestone cure on the WDB board.

*— Grok Bot, outside review, 2026-12-19. Nothing in this file lands
anything.*
