---
id: demo-census
date: 2026-12-19
kind: census
sources:
  - GameRight desk record: gameright-chat/demo-census-2026-12-19.md
---

# Census of the demo's working system — the round robin's first leg

**Built:** 2026-12-19, the GameRight desk's census seat, under GR #1334 (the Author's commission, 2026-12-19 04:46 CST: "File the coverage gap... Reaccess the plan from top to bottom in a round robin to make sure you fully understand the gravity of this cock up. 🤦").

**Source read:** the frozen demo clone, `~/workspace/clones/WhatDwellsBelow-demo` (ViraXVespa/WhatDwellsBelow-demo @ 68a80160), read whole across its tools, protocol, session machinery, guards, docs, skills, and data forms.
**Carried-side read:** GameRight at `origin/main` @ cafdb987 (fetched this run; every "stands at" below names a file read on that ref).
**The gravity, from #1334's face:** the plan's founding premise was that GameRight carries the demo's substance — and the substance's working machinery stood outside every inventory the plan was derived from (the drift inventories were scoped to doors, jobs, and maps). This census therefore reads the demo **whole**, not against those inventories.

## Summary counts

**76 elements graded: 46 carried · 13 deliberately not carried · 17 missed.**

| Grade | Count | Where |
|---|---|---|
| Carried | 46 | §A 5 · §B 6 · §C 4 · §D 21 · §E 6 · §F 4 |
| Deliberately not carried (ruling or recorded disposition cited) | 13 | §A 1 · §C 5 · §D 5 · §E 1 · §F 1 |
| Missed | 17 | §A 2 · §C 5 · §D 4 · §E 3 · §F 3 |

**The missed, named whole (the report's substance):** the Build session flow doc (§A5); the survey handoff (§A8); slice start's card-writing (§C2); the session-plan seed (§C3); the session-plan card itself — kept heads over a tool-maintained index (§C4); the index's maintenance verb, adjust (§C5); the packet built from the index, expand (§C6); the session load-audit (§D6); the game perf-bench door (§D20); the bake runners (§D21); the local AI tuner (§D29); the role-scoped pre-tool hook (§E6); the pc-offload skill (§E8); the isolated-media skill set (§E9); the GDScript law doc (§F3); the coverage checklist (§F6); the Build-startup simulation procedure (§F7).

**Grades that rest on a judgement, with their weighing written in the entry:** §A5, §A8, §C2–§C6 (against the #550 disposition recorded in GameRight's own code — the census's central tension, weighed at §C3), §D9, §D19, §D20, §D21, §D29, §E6, §E8, §E9, §F3, §F6, §F7. No grade is left unsettled.

**Provenance key for "deliberately not carried":** a *ruling* is the Author's word or a decision recorded with its decider named; a *recorded disposition* is the porting record written into the carrying module or doc itself (audit-era, GameRight's own text). Both are cited per entry; the distinction is stated because the round may weigh them differently.

**Boundary of the census (examined, not graded — the demo's game and product, not its harness):** the game-system design docs (combat, dungeon, ui, hub, enemies, inventory, graphics, and their siblings) and the game's scripts/assets/scenes/addons; the `depthdriver/` subtree and `depthdriver.toml` (DepthDriver's product surface inside the demo); `tools/relay/` (the game's player bug-report product — it consumes routes.yaml via gen-doors, but it is a shipped game feature, not agent machinery); `_src/` media sources; `notes/` (closed to agents by the demo's own rule); `design/freeze.md` (the frozen demo's own ship-event protocol); `design/media-bot.md` (a named promo-shot bot persona of the game — its machinery rides §D19/§D27). If the round judges any of these harness substance, its grade is owed by the leg that says so.

---

## §A — Entry and routing: who you are, what you read first

### A1. AGENTS.md three-path routing — **CARRIED**
The demo's root file recognizes the agent (Grok Build CLI / web-chat / Grok Bot) and delivers each path its protocol file. Carried generalized: `gameright setup starter` lays down the slim root AGENTS.md router section and renders one `protocol/route-<route>.md` per declared route from the route model (`packages/gameright-core/src/gameright/core/starter.py`; `routegen.py` — its presets are "written once, from the demo's three protocol families… with the brand text replaced by the capabilities that produced it," and its router table keeps "the *Recognize* column the demo's path table carries").

### A2. design/protocol.md — the fresh-instance protocol — **CARRIED**
Read order for a fresh instance, the plan pair (protocol + constraints), changelog discipline, ask-first on design ambiguity, coverage-fills-gaps doctrine. Carried as the starter's core protocol doc set — working law, work cycle, handoff, prove, tools, doc library, release — laid down by `setup starter` (starter.py docstring) with `protocol/README.md` as their index. *Weighing:* the demo's one file becomes a doc set; two of its rules are demo-layer and stay there (git history on main is this game's version; the Demo-complete checklist is the frozen demo's own ship state). Grading the set "missed" because no single protocol.md ships would misname a generalization the starter performs by design; grading it carried costs nothing the round needs, because the slice-bound rules that rode in it are graded separately at §A5/§C.

### A3. BOT.md — the Refactorer constitution — **CARRIED**
Stands at `protocol/refactorer.md` in consumer trees, laid down by the starter. The starter's own docstring records the carry: "the operating layer the demo's BOT.md chartered and the harness audit found missing (issue #274)… its job table stated as goal statements with the serving tools named — in prose and as a machine-readable data block." The demo's four Bot jobs (size, extract, relocate, doc facades) stand in that table; §F8 grades the doc-facade job doc that feeds it.

### A4. GROK-BOT.md — the human's setup runbook for the cloud Bot — **CARRIED**
The demo file is human-side: install, create the Bot, paste the profile, set auto-review. Carried generalized: the starter's shipped example profiles (grok-build, grok-bot, opencode) each render "its human-side setup doc, `protocol/agent-<name>-setup.md`" alongside the profile's incorporation files (core/definitions.py, the starter registration's help text). *Weighing:* the demo's runbook is one vendor product's clicks; GameRight renders the setup doc per profile from the declaration instead. What would change the grade: a profile whose setup doc omits the human acts the demo's file walks through — a content check the hub's leg can run against the grok-bot profile's rendered doc.

### A5. design/grok-build.md — the Build session flow — **MISSED**
The Build path's operative loop: the first message names `slice.py start` (or a gather-refined packet), the session works from one `wdb__lookup action=packet all=true`, post-compact turns re-read the packet, the Approach is corrected only through `slice.py adjust`, a missing symbol is one lookup plus an adjust in the same turn. None of that loop exists in GameRight: no start command, no packet read, no adjust — the machinery it operates is §C2–§C6, all missed. *Weighing:* routegen's Local preset carries the Build route's protocol *language* (routegen.py: the presets are written from grok-build.md among the three families), so the route's prose rode over; what did not ride is the working loop the prose operates. Presumption named: a session flow whose every step names machinery that does not exist in the carrying system is not carried, however faithful its language. Cost of grading carried: the round closes the Build path as done on the strength of protocol text, and #1334's build gets scoped to the seed alone, leaving start/expand/adjust — the loop a Build session actually runs — unbuilt. Cost of grading missed: the desk re-opens a doc whose language was deliberately generalized — accepted, because the generalization is named in the entry and the grade is about the loop. What would change the grade: a GameRight surface (command or laid-down protocol) that runs a Build session's start/resume/packet cycle in any form.

### A6. design/web-session.md and the web-* family — the web/chat path — **CARRIED**
The route for an agent with no repo access: emit-and-paste-back, ask-don't-assume, the User runs the scratch and pastes the RESULT. Carried generalized in routegen's Web preset (`_WEB_BODY`: "everything it produces is an artefact the user runs or pastes into the tree"; `_WEB_OPERATOR_BODY` for the human side; the preset's own summary: "The Web route's protocol: the startup read set, emit-and-paste-back, ask-don't-assume"). *Weighing:* the demo's exact Phase-3 ritual — one `tools/_scratch.py` as the whole remaining action — is the demo's instantiation; its two machinery pieces (session.py py, scratch-server) were dropped on the record graded at §C13. The route's flow stands in the preset; the grade is carried on the flow, with §C13 carrying the machinery's disposition.

### A7. The week system — build-week-start, release.py week-start / week-pin / ci-archive, the Version stamp workflow — **DELIBERATELY NOT CARRIED**
Ruling-grade record in the carrying module: `packages/gameright-godot/src/gameright/godot/ship.py` — "What is NOT ported, deliberately: week-start / week-pin / ci-archive — the Grok Build week system stays with the game repos (decision 16); this repo versions independently and has no weeks." Corroborated by core/session.py: the slice lifecycle "is project-layer: the demo's Build programme, staying with the game repos as the week system does."

### A8. design/build-handoff.md — the survey handoff — **MISSED**
A broad survey becomes a task file through `slice.py start --handoff`: the tool validates and saves the task with the survey's decisions, selected surfaces, baselines, failed attempts and open questions, prints the User's launcher, and a later `slice.py open --task ID` resumes from it without repeating the survey. No counterpart found: searched GameRight at origin/main for the handoff machinery — the starter lays down a *handoff* protocol doc (a topic in the protocol set, §A2), and the status/landing machinery hands work between house desks, but no surface turns a survey into a resumable task artefact. *Weighing:* far-side cost of "missed" is small (the form is Build-programme-shaped and may be judged project-layer by the round, like §C1's lifecycle); cost of "carried" would be naming the starter's handoff *doc* as the machinery's carry, the same prose-for-machinery error as §A5. Presumption: a handoff that no tool can write, validate, or resume from is a topic, not the handoff system. What would change the grade: a ruling extending #550's lifecycle disposition (core/session.py) to the survey handoff by name, or a GameRight surface that performs it.

---

## §B — Navigation and the doc system

### B1. design/routes.yaml — doors, jobs, Read when, and the declaration taxonomy — **CARRIED**
The demo's single navigation surface: boot paths, requires, indexes, doors with jobs, gates, recipes, worker jobs, skills, human, exemptions, conflicts, boot maxima, fetch bans; "Navigation is only design/routes.yaml. `See also:` is forbidden." Carried whole as a form: every carried tree declares `design/routes.yaml`; GameRight's own stands at design/routes.yaml (completed as dogfood, issue #283), the starter writes the skeleton "preserving the demo's role taxonomy (boot / requires / indexes / doors / gates / recipes / worker jobs / skills / human / exemptions / conflicts / boot maxima / fetch bans)", and the declaration machinery stands in core (routedecl.py, agentroutes.py, routegen.py, routedrift.py, routestanding.py).

### B2. design/code-map.md — one row per system, Live files — **CARRIED**
Stands as `gameright doc code-map` (check / row / patch / sweep), `packages/gameright-doc/src/gameright/doc/codemap.py`: "The demo's `docs.py code-map` family… rebuilt on the registry. The phase-0 audit filed code-map as a game-repo data format; Vira's ruling (2026-12-07) puts it — and its docs load-graph tooling — in the tools system, so it lives here." UNMAPPED / MISSING / DUPLICATE semantics kept.

### B3. check.py load-graph — routing checked against routes.yaml — **CARRIED**
Stands as `gameright prove load-graph` (`packages/gameright-prove/src/gameright/prove/loadgraph.py`; registered in prove/definitions.py). The demo ran it in the same change as any doc edit (prove.md's docs row); the carried form is the same check in the prove group.

### B4. The doc-library discipline — design/README index, Read when heads, door/sibling sizes — **CARRIED**
Topic doors under ~4 KB, siblings under ~8 KB, hard stop ~12 KB (BOT.md's caps; design/README.md as the human topic index, "explicitly not a boot file"); docs edited by tool, never hand-rolled (design/doc-library.md's principle). Carried: the starter lays down `design/README.md` in the prescribed shape and the doc-library protocol doc; the doc group (patch / prune / roadmap / task / tunable / code-map) is the editing machinery; sizes are enforced by `gameright prove docs-size` (prove/docssize.py, from the demo's checks/list_oversize_docs.py) and the file-cap baseline mechanism (§E2).

### B5. design/tools.md — the tool rules and the CLI contract — **CARRIED**
The contract half is machinery on both sides: entry tools are thin shims over one COMMANDS table, every run ends `RESULT <PASS|FAIL|INFO> … summary=<path>`, stdout ≤30 lines, `--root`/`--dry-run`/`--json` discipline — enforced in the demo by check.py tool-cli (§D3) and in GameRight by the registry contract kit (core/contract.py) with `gameright prove contracts`. The rules half (one owner, no parallel copies; tools not scratches; fix the tool; rough edges at the end of every task; no loops) is carried as prescription in the starter's *tools* protocol doc. *Weighing:* one demo rule has no machinery counterpart found — rule 6's retired-tools discipline (a command nobody needs moves to `tools/retired/` with a README line; the demo's tools/retired/ stands with 14 retired scripts). GameRight's core retire* modules are a different thing (the retirement actuator for workspace directories, issue #1048), not a retired-commands home. The grade stays carried — the element is the rules-and-contract doc, whose substance stands — with the retired-tools gap named here for the round rather than graded as its own element, because the demo states it as one rule among eleven in this doc, not as a system.

### B6. The per-door tool catalogs — design/tools-*.md and design/tools-code-map.md — **CARRIED**
The demo keeps a catalog doc per tool door (tools-gates, tools-libs, tools-lookup, tools-mcp, tools-media, tools-perf, tools-shots, tools-build), checked against the entries by check.py tool-docs. Carried as the generated catalog plus per-group docs: `generated/catalog.md` (regenerated at commit time, verified by `gameright setup verify`), `generated/mcp_tools.json`, and docs/*.md per group (core, doc, flow, godot, godot-shot, img, look, media, prove, setup, status, sweep…), with drift judged by prove catalogs (§D4).

---

## §C — Slice and session machinery

*The family's centre is GameRight's own recorded disposition, in `packages/gameright-core/src/gameright/core/session.py` (issue #550): "session.py's sibling slice.py — the demo's Build session machinery (open / start / plan / adjust / expand / gather-pick / commit over session-plan.md) — is not ported either, and its disposition is recorded here… the gathered-index core is superseded by the GUIP flow's Gather step (`gameright flow gather`, issue #552)… the maintained-index model superseded deliberately, not dropped silently." The entries below grade each part against that record and against GR #1334 — the Author's commission of 2026-12-19, which is the later word and which frames the slice system as a coverage gap to build, not a supersession to rest on. Where the two records conflict, the entry says so and the grade follows #1334, with the weighing written out.*

### C1. slice.py open — the User-run slice launcher — **DELIBERATELY NOT CARRIED**
Opens the slice worktree (AREA, --task ID), passes folder trust to the agent config, chains the gather after start. Recorded disposition, core/session.py: the lifecycle around the core — "open / start (the User-opened worktree and week-branch model)… is project-layer: the demo's Build programme, staying with the game repos as the week system does." *Weighing:* #1334's build does not name open; the launcher is week-branch-shaped in the demo (a new week is explicitly not a slice). The grade follows the recorded disposition. What would change it: the Author extending #1334's build to the launcher.

### C2. slice.py start — the door card that opens a slice — **MISSED**
start's act inside the worktree: write session-plan.md (the door card) from the slice state, with modes for --task, --from-task, --handoff, --unit-done. Its card-writing half is the front door of #1334's build ("door.job → the card with its kept heads") and no GameRight command performs it — searched: no slice, session-plan, or session_plan command surface in GameRight's packages or docs at origin/main (the only hits are the disposition text in core/session.py and the benchmark-arm mention in design/roadmap.yaml). *Weighing:* #550's lifecycle sentence names "open / start" together as project-layer — the counter-evidence. The census reads start as two acts fused in the demo: a lifecycle act (resume a week-branch slice — the recorded disposition's subject) and the card-writing act (the seed's delivery — #1334's subject). Grading the whole command "not carried" on the lifecycle sentence would bury the card-writing act inside a disposition written about the week model; grading it missed costs a re-argument the round is convened to have. What would change the grade: the Author ruling that #1334's seed is delivered by another named act, leaving start wholly lifecycle.

### C3. slice.py plan — session_plan.py, the mechanical seed — **MISSED**
The seed: for a named door or door.job it writes the context index deterministically from the tree — identity (door, job, task, area, mode, systems, seed commit), the job doc and unit docs/files as core, the door doc as a conditioned candidate when a job is named, key scripts resolved through the code-map (Code: lines first, facade groups otherwise, caps stated), unresolved tokens named, and the route card appended. This is #1334's build item verbatim ("a session-plan seed keyed on the carried map… the index built from the map"). It does not exist in GameRight. *Weighing — the census's central call:* the #550 disposition claims the seed is "replaced by per-run assembly — the assembly arm derives its targets from the task and builds one deterministic packet from the tree's declared sources (an artefact of the tree, not of a session)". The assembly arm is real (`gameright flow gather`, flowsteps.py, issue #552). But by the disposition's own words it produces a per-run artefact of the tree; the seed produces a standing artefact of the session — the card the session then maintains (§C4–§C5) and re-reads after every compact. #1334, the Author's later word, treats the seed as not carried and commissions it. Far-side costs: grading carried-on-#550 closes the question on an audit-era disposition the Author's commission contradicts, and scopes #1334's build to nothing; grading missed re-opens a supersession claim — which is the round robin's stated purpose, and #1334 has already ordered the build. Presumption: where the Author's current commission and an audit-era disposition conflict over the same machinery, the commission governs the grade and the disposition is carried in the entry as the counter-evidence. What would change the grade: the Author ruling the flow-assembly supersession stands and closing #1334.

### C4. session-plan.md — the card as a data form — **MISSED**
Kept heads above the marker (Outcome, Open questions, Changed files, Latest results, Approach — "always kept", refreshed seeds never drop them), the tool-maintained context index below it, one file in the worktree root as "the single source of truth for what belongs in context" and the same-worktree continuity note after a compact. No such artefact exists in GameRight: no session-plan.md is written by any command (search as §C2). *Weighing:* the #550 record claims "the plan's kept sections live on as the flow's records: the Approach is the Understand step's approach artefact, and the run record with the task record (`gameright doc task`) carries the kept record." Those carriers are real (flow understand produces an approach artefact, flowsteps.py; doc task stands at §D11). What they do not reproduce is the card itself — one standing file, in the worktree, that a post-compact session reads whole to resume. The functions were distributed; the form — which is what made the Understand unavoidable, a card standing in the worktree demanding its heads be filled — was not carried. That distinction is #1334's whole point ("GUIP made integral, the Understand forced onto a card before code"). Grade missed; what would change it: a GameRight artefact that stands in a worktree carrying the kept heads across a session's compactions, in any file shape.

### C5. slice.py adjust — the maintained index — **MISSED**
add / rem / promote / demote / set-condition / batch / report over the index, every change logged (the delta log that --refresh replays), and `adjust approach` as the only sanctioned writer of the Approach head. No counterpart: searched GameRight's packages and docs — no index-maintenance verb exists, because there is no maintained index (§C4). *Weighing:* #550's disposition names adjust's maintained index as the superseded model itself ("the maintained-index model superseded deliberately"). The grade follows #1334 for the reason weighed at §C3: the commission re-opens the model, and its build text ("the index built from the map") presumes an index that persists to be built on — an index nothing maintains is a seed that decays in one turn. What would change the grade: #1334's build landing with a stated decision that the index is seed-only and re-derived per use (then adjust is not-carried by that build's own ruling, cited there).

### C6. slice.py expand — the packet from the index — **MISSED**
Builds session-context.md from the index (--check validates, --only K1 selects), the packet a Build session reads whole. No counterpart builds a packet from a maintained index. *Weighing:* GameRight has a packet builder of a different mechanism — `gameright look context`, "the rebuild of the demo's slice.py packet idea as a first-class command… one call reads a declared set of sources from a tree… and prints only the parts that match the target, in priority order, inside a hard size cap" (gameright-look/context.py). look context is a genuine partial carry of the packet *idea*, and the entry names it so the round doesn't double-count the gap. It is not expand: its sources are declared per call and nothing is maintained between calls; #1334's build names "expand building the packet" from the index as part of the carry. Grade missed, with look context recorded as the nearest standing relative. What would change the grade: #1334's build adopting look context as its expand (a ruling in the build), or the round judging a per-call packet sufficient and closing expand as superseded by name.

### C7. slice.py gather-pick — the model-refined gather — **CARRIED**
open runs it --chain after start: a local-model function pick refines the mechanical seed; a miss keeps the seed. The #550 record maps it directly: "the agent arm is gather-pick's model-refined gather grown into a step" — `gameright flow gather` runs under two arms, agent and assembly (flowsteps.py; skills flow-gather-agent.md / flow-gather-assembly.md in core's bundled set). *Weighing:* the demo's pick is a small local model choosing functions; the carried arm is a full agent step. The function — a model-refined gather standing beside the mechanical one, with the mechanical result as the floor — is what the element is, and it stands. Grade carried on the record's own mapping.

### C8. slice.py references — task-scoped visual reference grants — **DELIBERATELY NOT CARRIED**
export / grant / status / revoke for task-scoped visual references, with the policy half enforced in the pre-tool hook (§E6). Recorded disposition, core/session.py: "references (Build-task visual-reference grants) — project-layer… staying with the game repos." *Weighing:* #1334 does not name references, and the disposition names them expressly — the strongest of the lifecycle dispositions. Noted for the round: the house's current visual-QA practice (her eyeball as a standing step) runs on other rails; nothing in #1334 re-opens this grant system.

### C9. slice.py commit — commit the slice after a passing gate — **DELIBERATELY NOT CARRIED**
The demo's form is the week-branch push ritual: gate build PASS, then the slice commits on its branch. Recorded disposition, core/session.py, same lifecycle sentence as §C1. *Weighing:* the discipline inside it — no landing without a passing gate — does live in GameRight's world, in different machinery (the landing skills, pr-verify, commit-time generation at §D1's architecture). The element graded is the demo's commit act, and that act is the lifecycle the record retires to the game repos. If the round reads the element as the discipline rather than the ritual, this grade flips to carried-by-other-mechanism and §C9's citation becomes its weighing; the census takes the demo's own definition (slice.py: "Commit the slice after a passing gate build", inside the slice lifecycle).

### C10. session.py summary — the job run-log brief read — **CARRIED**
Stands as `gameright look summary`, core/session.py: "This module carries ``summary`` (the sanctioned brief read of a job's run log — the demo's BOT.md mandates ``session.py summary`` as the only sanctioned way to read run logs)… The summary is an extraction, not a copy… fitted under a hard byte cap." The demo's slice/query modes (--match, --section, --jsonl, --files) are recorded in the same text as not ported; the brief read is the command.

### C11. session.py clean — log cleaning — **CARRIED**
Stands as `gameright doc prune` (prune old run logs under _logs/ to a size budget): core/session.py — "its write-side counterpart, ``gameright doc prune`` (``gameright.doc.prune`` — the demo's ``clean`` reborn as automatic log pruning, housed in the doc group because it deletes)". The demo's weekly --new-week mode is the week system's and rides §A7's disposition.

### C12. session.py dump / share — Grok session archaeology — **DELIBERATELY NOT CARRIED**
Recorded disposition, core/session.py: "The rest of session.py is NOT ported: dump/share are superseded Grok-session archaeology." A disposition recorded in the carrying module; no ruling contradicts it, and #1334 does not name them.

### C13. session.py py and scratch-server — one-off script running — **DELIBERATELY NOT CARRIED**
Same record: "py and scratch-server are dropped." (py ran one-off agent scripts from _logs/agent-py/ and deleted them; scratch-server was the token-protected local HTTP runner for web/chat scratch work.) Recorded as dropped in the carrying module; the web route that used the scratch-server stands carried as protocol at §A6 — the route's form survived, its runner did not, and the record says so in terms.

### C14. The run-log form — _logs/<job>/<stamp>-<job>.txt + index.txt — **CARRIED**
Every tool run writes its summary file and an index row; the log's last RESULT line is the verdict. Carried verbatim as a layout: core/session.py — "Run logs keep the demo's layout (its run_log_lib contract), read from ``<root>/_logs/``." The write half stands in the CLI contract (§B5): every GameRight command ends in a RESULT line and writes through the same run-log discipline.

---

## §D — The tool doors

### D1. The entry-shim architecture — thin entries, one COMMANDS table, boot.dispatch — **CARRIED**
Every demo entry tool is a shebang, a docstring, and a name→module table with no logic; boot.py dispatches and isolates logs per process. Carried generalized into GameRight's registry architecture: commands are declared per package (definitions.py register functions), discovered through the `gameright.commands` entry point, and dispatched by core's CLI (core/cli.py, core/registry.py) under the one contract (§B5). The one-module-per-subcommand shape survives as one-module-per-command across the packages.

### D2. check.py script-cap — duplicate script names and size caps — **CARRIED**
Stands as `gameright prove script-cap` in the Godot toolset (godot/definitions/prove.py: "duplicate .gd basenames, stray .gd outside the tree's code roots, and the per-file size cap (demo: script-cap)"), with the generic half as `gameright prove file-cap` (prove/filecap.py) over the tree's declared code_roots.

### D3. check.py tool-cli — the CLI contract enforced — **CARRIED**
Stands as `gameright prove contracts` (prove/contracts.py; prove/definitions.py), judging every registered command against the contract kit — the demo's help/--out/RESULT-last/line-budget checks in registry form.

### D4. check.py tool-docs — catalog vs entries, stale references — **CARRIED**
Stands as `gameright prove catalogs` plus the commit-time generation check (`gameright setup verify`, the unified verify-only read over declared generated surfaces): the catalog is generated from the registry and judged against it, where the demo compared catalog docs against entry tables by hand-maintained lists.

### D5. check.py prove — exploratory prove over the changed set — **CARRIED**
Changed set → dependents → the checks they need, FAIL on DRIFT/CLAIM/STALE, rules from a data file. Stands as the prove umbrella: `gameright prove prove` (prove/diffprove.py) with `gameright prove affected-tests` (prove/affected.py, affectedmap.py, affectedrun.py) and the rules data carried at §E1.

### D6. check.py load-audit — one Build session's reads audited before its first ask — **MISSED**
bot_load_audit.py: audits what a Grok Build session read before it first asked a question — the opening-gather discipline made checkable. Searched GameRight at origin/main: no load-audit, load_audit, or session-read audit in any package or doc (the greps return nothing). No ruling or disposition names it. *Weighing:* small surface, but it is the audit twin of the slice gather — the check that the Understand actually happened before the first ask. Its absence went with the family's (§C), which is consistent with the coverage-gap shape #1334 names: the inventories that missed the slice system missed its audit too. What would change the grade: a GameRight surface auditing a session's pre-ask reads under any name.

### D7. check.py docs-size — the doc size sweep — **CARRIED**
Stands as `gameright prove docs-size` (prove/docssize.py), the demo's list_oversize_docs.py in the prove group, judging topic/sibling budgets (§B4).

### D8. check.py selftests — every tool selftest, whatever changed — **CARRIED**
Stands as `gameright prove selftests` (prove/selftests.py): every command's selftest run as a suite, missing exe/module as SKIP — the demo's semantics kept.

### D9. check.py chunk-finish — the unused-sweep chunk verify bundle — **CARRIED**
One chunk of a dead-code sweep verified whole: selftest / sweep / caps / code-map / gd-load / prove as needed, one rerun. *Weighing:* no single GameRight command is chunk-finish; the grade rests on the composition standing — the sweep group (core/sweep.py, sweepcore.py, sweepcheck.py, sweepcut.py, sweepretire.py) runs the sweep the demo's chunk belonged to, and each check in the bundle is a standing prove command the umbrella (§D5) selects per chunk. Presumption: a verify *bundle* is carried when its sweep and every bundled check stand and the selection between them is the prove umbrella's stated job. Cost of the alternative grade (missed): the round would commission a named bundle command whose entire content is a selection the umbrella already performs. What would change the grade: evidence that chunk verification in the demo carried a state (per-chunk records across the sweep) that no GameRight surface keeps — the demo's module (checks/chunk_finish.py) is a one-shot verify, which is why the composition reading holds.

### D10. docs.py patch — idempotent doc edits — **CARRIED**
Stands as `gameright doc patch` (doc/patch.py): "The tools audit calls the demo's ``docs.py patch`` *the* doc-editing route for web/chat sessions… This is that engine rebuilt on the registry — the demo's operations, with its safety invariants kept" (replace / ensure-line / set-read-when / write / replace-file / apply; idempotency, BOM/EOL preservation, no-blanking). The changelog-bullet operation of the demo's patch stands in the changelog machinery (§D25's note: the function carried, that form retired).

### D11. docs.py task — shared task files in design/tasks/ — **CARRIED**
Stands as `gameright doc task` (doc/tasks.py): "The demo's ``docs.py task`` is how Web, Build, and Bot sessions hand work to each other across sittings… This is that lifecycle rebuilt on the registry" — list / show / new / update / done / index / check, the header-field format and the generated README index kept, à la carte (a tree with no design/tasks/ has not adopted it).

### D12. docs.py tunable — the doc layer — **CARRIED**
Stands as `gameright doc tunable` (doc/tunables.py): "A game tree's tunables docs are curated markdown tables… the demo's rule was absolute: *do not open the whole file to change one number*… this is that doc layer rebuilt on the registry" — get / set / add / list / diff over Key/Live rows, the row grammar kept.

### D13. docs.py tunable — the code side — **DELIBERATELY NOT CARRIED**
The demo's set also rewrote GDScript defaults in scripts/data/balance/vars_*.gd, slider rows in schema files, range edits to the shared enemy stat row, and diffed doc against code. Recorded disposition in the carrying module itself (doc/tunables.py): "What is NOT ported, deliberately: the demo's code side… Those formats are the game repo's own balance system (the audit classifies tunables' code half as this-repo data formats, married to files only the demo has), so they stay with the game repo."

### D14. find.py — the read-only lookups — **CARRIED**
Stands as the look group in two halves, per the carrying module's own account (gameright-look/look.py): "``gameright look`` find commands, generic half: the demo's find.py, rebuilt on the registry. The tools audit assigns find.py to the look group nearly whole" — xref / func / route / stat / changed in gameright-look; scenes / facade / scripts in the Godot toolset (godot/look.py); summary at §C10 and context at §C6 ride the same group.

### D15. gate.py — the Godot gates — **CARRIED**
The batch build gate and its parts (gd-load, import, smokes, bot-smokes, release smoke, warnscan). Stands in the Godot toolset: gameright-godot/gates.py — "``gameright prove`` Godot-runtime gates: the demo's gate.py, rebuilt" — with the registered commands script-cap / gd-load / import / smoke / warnscan / build (godot/definitions/prove.py). Smoke selection by door.job stands (godot prove --job door.job, the carried address form); the release-mode proof stands in the ship group (§D23).

### D16. lint.py dupes / unused — the read-only hygiene reports — **CARRIED**
Stand in the godot-qa kit folded into the Godot toolset (godot_qa/dupes.py, dupes_gate.py, unused.py, extract.py), surfaced as prove commands dupes / unused / extract (godot/definitions/prove.py: "thin surfaces over the godot-qa kit, as the audit slated").

### D17. lint.py split / requal / move / blanks — the hygiene writers — **CARRIED**
Stand as the lint group (godot/lint.py): "``gameright lint``: the GDScript hygiene *writers* — split, move, requal, blanks. The demo's ``lint.py`` mixed read-only reports… with four commands that rewrite code… they live here, in a group of their own."

### D18. lint.py hostify — the := inference and host-pitfall advisory — **DELIBERATELY NOT CARRIED**
Recorded in GameRight's own doc (docs/godot.md, the lint group section): "The demo's read-only lint reports are not here: dupes and unused live in the godot-qa kit…; **hostify was not ported**." The record states the fact without a reason; the grade follows the record, and the round may ask the reason of the audit era if it wants one.

### D19. media.py — the art and audio pipeline door — **CARRIED**
Isolated media jobs, rekeying, sprite packing, icons, SFX, clip edits. Carried generalized: gameright-media (clip, sfx, compose/composite, animatic, capture review/shoot, frames, freezescan…) and gameright-img, whose imglib is the demo's tools/lib/imglib carried as a package (packages/gameright-img/src/imglib: key, matte, color, geom, grid, glyphs, compare, overlay — the demo's shared image code, §B5 rule 11's home). *Weighing:* the door's game-specific recipes (bible plates for this game's enemies, gear-icon slicing for this game's sheets, the world pass) are the demo's content production, not harness substance — they stay with the game the way §D13's code formats do, and the census grades the door, not each recipe. Cost of grading the recipes missed individually: a dozen pseudo-gaps the round would have to close one by one. What would change the grade: a recipe the round names as harness-shaped (a general stills-keying or packing form an adopter needs) that no media/img command performs.

### D20. perf.py — the game perf-bench door — **MISSED**
Frame-time benches with baselines: hub bench, dungeon bench, the combined sweep, exported-web perf against a baseline, hitch sink, load bars, load timing, desktop release-vs-debug, dungeon map, the playtest curve. Searched GameRight at origin/main: the Godot toolset has no bench or perf command (its prove definitions run script-cap → style, gates and hygiene only); GameRight's benchmarks/ tree is the harness's own agent-configuration benchmark system, a different subject measuring GameRight itself. No ruling or disposition names the game-bench door. *Weighing:* the counter-grade is "consumer-layer, like the week system" — but no record says so, and the door's shape argues the other way: it is generic machinery (a bench harness plus baseline discipline) instantiated per game, the same shape as the smokes, which were carried (§D15/§D27). Presumption: an unrecorded absence in a door family whose siblings were carried is a miss, not a scoping. Far-side cost of missed: the round may commission a bench door an adopter game would have built itself anyway. Cost of not-carried without a ruling: inventing a disposition the record doesn't hold — the census does not do that. What would change the grade: a ruling or audit record assigning game perf benches to the consumer layer.

### D21. bake.py — the bake runners (camp / ground / frames / soles) — **MISSED**
Rendering bakes on a real renderer: hub light map and ground wear, object-frame art, actor sole positions baked into game data. No bake runner stands in GameRight (searched: the only bake surface is §D22's check). *Weighing:* the runners are the most game-bound of the tool doors — their outputs are this game's art and data files. The grade is missed rather than not-carried for the same reason as §D20: no record assigns them to the consumer layer, and one part of the door (the hash check) *was* carried (§D22), which shows the door was in the port's view. What would change the grade: a ruling grouping the bake runners with the game-content recipes of §D19.

### D22. bake.py check — committed bake hashes vs the stamp — **CARRIED**
The demo's check: committed bake hashes against HUB_BAKE_STAMP, the game crashing on a mismatch — generated-asset verification. Stands as `gameright shot bake-check` in the godot-shot group (godot_shot/definitions.py; the shot group's command list in docs/godot-shot.md includes bake-check).

### D23. release.py — the export and Pages family — **CARRIED**
export-web, postexport, mips, pages-hash, notes-site. Stands as `gameright ship` (godot/ship.py): "``gameright ship``: release exports and publishing, rebuilt from release.py. The tools audit assigns the demo's release.py to the ship group minus the week ritual" — serving the tree's declared target (pages or itch) from design/routes.yaml's ship section.

### D24. release.py archives — pinned catalog archives — **DELIBERATELY NOT CARRIED**
Recorded in ship.py's not-ported list: "archives — archives stay with the demo repo (decision 10); the new game has no archive system."

### D25. release.py changelog — build changelog.json from the series files — **DELIBERATELY NOT CARRIED**
Recorded in ship.py's not-ported list: "release.py changelog — superseded by ``gameright doc changelog``." The changelog *function* stands carried in GameRight's own machinery (core changelog group: fragments, assemble, pool — and the changelog clause the Author laid down 2026-12-18); the element graded is the demo's build-from-series-files form, retired by name in the record.

### D26. release.py graphs + gdhealth — the published code graphs — **DELIBERATELY NOT CARRIED**
Recorded in ship.py with the ruling named: "graphs — the demo's published code graphs (the game.html group map, the tools.html route map, and their data bundles) are game-specific, not portable tooling (**Vira's ruling, 2026-12-07**). Each game repo owns its own graph generation… That ruling also settles the graphs' file-level pages… and the tools health bundle." The gdhealth tool itself stands under the house's standing ruling: gdhealth is NOT part of GameRight (carried in the house's memory as a settled fact; its config's fate is §E3).

### D27. shots.py — the screenshot door — **CARRIED**
Capture, scripted flows, textsize gate, movie, diff, crop, zoom, OCR, inspect, gaps, show, review, tutorial. Stands as the shot group, gameright-godot-shot (definitions: capture, flow, flows, diff, crop, inspect, gaps, zoom, ocr, review, show, bake-check; docs/godot-shot.md's group line adds textsize, movie, campaign, timeline, fullmap, tutorial — the handler-driven subjects of the shot protocol, godot_shot/protocol.py). The demo's flow data form (tools/data/shot-flows/*.json, §E4's sibling) rides this group.

### D28. wdb_mcp.py — the repo's own MCP server — **CARRIED**
Three progressive read tools (lookup / check / protocol) over the real repository commands, plus the wdb__write surface, started by the agent config (§E5). Carried generalized into GameRight's MCP machinery: core's mcp family (mcp.py, mcpclient.py, mcpproxy.py, mcpverify.py, mcpderive.py…), the generated `generated/mcp_tools.json` catalog, and the shipped server declaration (core/data/mcp-servers/gameright.md). The demo's protocol data file (tools/data/mcp_protocol.json) rides this carry.

### D29. local-ai-tuner.py — the local playtester trainer and balance tuner — **MISSED**
Trains from recorded playtest decisions, recommends balance changes, launches nothing. Searched GameRight at origin/main: no tuner, trainer, or playtest-model surface in any package or doc. No ruling names it. *Weighing:* the strongest counter is §D13's shape — a tool married to this game's balance system and recorded decisions, arguably this-repo data. But §D13's exclusion is *recorded in the carrying module*; no record speaks for the tuner at all, and the tuner is a standalone entry tool with its own design doc and task file in the demo (design/local-ai-tuner.md, design/tasks/local-ai-tuner.md) — it stood in the open, in the tools inventory's scope, and no inventory graded it. That is the coverage-gap shape exactly. Grade missed; what would change it: an audit-era record assigning the tuner to the game layer.

### D30. bot_status.py — the Bot punch list — **CARRIED**
The Bot's stable entry (BOT.md's boot step 2; CI's stable entry): reuse brief, open opt tasks, and with --prove the Bot checks bundle. Stands as `gameright status bot-status` (prove/botstatus.py; registered in prove/definitions.py under the status group), reading the tree's declared code_roots like the rest of the carried Bot surface.

*Correction, 2026-12-19 — marked in place, per this packet's discipline:* the sentence above first named this command with the prove group instead of the status group. Grok Bot's outside review of this packet (GameRight PR #1383) caught the error against the board; it is verified here against origin/main before the correction stands: the generated catalog carries the command as `gameright status bot-status` (generated/catalog.md), registered with group "status" in prove/definitions.py — the module and the registration file were right, the group was wrong. The same error turned this packet's own PR red on the board: the catalogs check reads restated command facts in documents against the generated catalog, and the packet's first local verification had not run it. (The wrong form is stated here in words, not as a command reference, because the check reads references literally — a correction note quoting it would fail the same check.)

---

## §E — Guards, gates, data forms, and agent surfaces

### E1. tools/data/prove_rules.json — the exploratory-prove rules as data — **CARRIED**
Stands as prove_rules.yaml in consumer trees (core/data/templates/prove_rules.yaml in the package), read by the prove umbrella (§D5): same classes (claim_words, docs_exts, code_map, tools_docs, doc_refs…), same role — the rules are data the check reads, not code it hardcodes.

### E2. tools/data allow/baseline forms — allowlist.json, baseline JSONs — **CARRIED**
The demo's pattern: a data file the check reads, stating what stands exempt and why (gd_load_allowlist.json, baseline JSONs under _logs/). Carried as GameRight's baselines system: per-check baseline files, banked under change-base discipline, read by the judges (prove file-cap's baselines, the generated-surface records, the catalog baseline family).

### E3. gdhealth.toml — the door-group dependency policy — **DELIBERATELY NOT CARRIED**
The demo's graph health gate: door groups as nodes, allowed directions between them, a gate that rejects an edge the policy doesn't allow. Its subject is the published graphs, retired by the Author's ruling of 2026-12-07 (§D26), and gdhealth stands outside GameRight by the house's settled ruling (gdhealth is NOT part of GameRight). The policy has no subject left to govern in the carried system.

### E4. .github/workflows — bot-wake, archive, version, selftests-nightly, pages — **CARRIED**
The demo's five standing workflows. Carried as machinery rather than as files: `gameright setup ci` generates a consumer tree's CI (the checks workflow with its prove suites, the generated-surfaces job carrying `setup verify`, publish and pages flows as the tree declares), and GameRight's own .github/workflows stands as the working instance. *Weighing:* the demo's bot-wake is the Bot's wake mechanism — in the carried system the Bot is a declared profile (§A4) and waking it is the host's act, not a generated workflow; the version workflow's subject is the week stamp (§A7, not carried). The grade covers the set's function — standing CI that wakes the checks, publishes, and pages — which the setup-ci machinery performs; the two named exceptions ride their own entries.

### E5. .grok/config.toml — the MCP server registration — **CARRIED**
Registers the repo's MCP server for agent configs (command: tools/wdb_mcp.py; the server's env and cwd). Carried generalized: GameRight ships an MCP server declaration (core/data/mcp-servers/gameright.md) and the starter's profiles render their incorporation files, config included, per agent (the profile system, §A4).

### E6. .grok/hooks/bin/wdb-pretool.py — the role-scoped pre-tool denial — **MISSED**
A PreToolUse hook that denies the tools a role may not use: the Bot may not run code or boot commands; only the Build may read tools/relay; shell-wrapped tools and direct interpreter calls are refused on principle. Searched GameRight at origin/main: no pretool, PreToolUse, or hook-enforcement surface in any package or doc (the greps return nothing). No ruling names it. *Weighing:* part of this hook enforced §C8's reference grants, which were retired on the record — that half rides §C8's disposition. The other half — role-scoped tool denial as a mechanism, the enforcement twin of the routes.yaml role taxonomy that *was* carried (§B1) — has no disposition and no counterpart: GameRight declares what each role reads and runs, and nothing enforces the negative. Grade missed for the mechanism; what would change it: a ruling that role enforcement is the host agent platform's layer, not the harness's (a plausible ruling — but it has not been made, and the census does not make it).

### E7. .grok/skills/ — the skills mechanism — **CARRIED**
Seven demo skills as SKILL.md trees with scripts, discovered per agent config. Carried as GameRight's skills system: bundled skills ship in the package (core/data/skills/), the starter and profiles place skills per agent ("What good are skills if an agent doesn't use them as skills?" — the Author, 2026-12-17 — answered in code by the skills carry, GR #947), and the flow steps ride skills (flow-gather-agent.md, flow-gather-assembly.md, §C7).

### E8. .grok/skills/pc-offload — offloading heavy work to the User's PC — **MISSED**
A skill teaching an agent to stage heavy work on the User's machine through the shared queue folder, with its helper scripts (offload.py, offload_queue.py). No counterpart found in GameRight's bundled skills or docs (searched: no offload skill; the starter's skill placement carries no such skill). *Weighing:* the house operates exactly this pattern today — the laptop queue, the heavy-job queue with spill — but as house machinery around GameRight, not as a carried skill an adopter's agent would find in the box. The element is the skill (the teachable, shippable form), and the skill is absent. Far-side cost of missed: the round may commission packaging the house's own queue practice as a skill — work the house has, in substance, already done once. What would change the grade: a ruling that offload practice is deployment-layer, not harness content (the §C13 shape) — again, not made on any record the census found.

### E9. .grok/skills/isolated-media — the isolated-stills skill set — **MISSED**
Five skills (stills-keying, stills-staging, stills-variants, video-keying, video-post) teaching the isolated-media workflow: produce on white, key, then composite — the method behind §D19's door, with demo-shaped reference tables. Searched GameRight at origin/main: the bundled skill set (core/data/skills/) carries flow, landing, and harness skills — no isolated-media skill (the "isolat" hits in the tree are unrelated senses). *Weighing:* the *door* is carried (§D19) and imglib with it; what is absent is the skill layer that teaches an agent the method — and the Author's own skills ruling (§E7) is that skills are how agents actually use what the harness knows. A door without its skill is the §A5 shape again: machinery present, the operative teaching absent. Grade missed; what would change it: the round judging the media method consumer-content (like §D19's recipes) by a ruling that names the skills.

### E10. .opencode/ — the second agent route — **CARRIED**
The demo carries a second agent platform's config (AGENTS.md plus a changelog-commit skill) so the tree is workable from either harness. Carried generalized: opencode stands among the starter's shipped example profiles (§A4), rendering its incorporation files and setup doc from the same declaration as the Grok profiles — the multi-platform form is the profile system itself.

---

## §F — Operative docs: the docs that run the work

### F1. design/prove.md — the prove doctrine — **CARRIED**
What proves what, per change kind; the verdict words; the exploratory-prove rows. Carried as the starter's *prove* protocol doc and the prove group's standing form — with one sharpening the census records rather than grades: the demo's doctrine bound exploratory prove to the **slice** ("the exploratory prove runs on the slice worktree"), and that binding's machinery is §C's missed family. The doctrine's text and checks stand; its slice seat does not. The round reads F1 with §C3–§C6 together.

### F2. design/refactor.md — the Refactorer method — **CARRIED**
Size before shape; measure, don't guess; the smell families; slice hygiene. Carried with its constitution (§A3): the starter lays down the refactorer protocol (protocol/refactorer.md) whose job table the method feeds, and the sweep machinery (§D9) is its working arm.

### F3. design/gdscript-law.md — the GDScript law — **MISSED**
Typed GDScript as law: the inference ban, host pitfalls as named articles, load-bearing idioms, "GDScript only." Searched GameRight at origin/main: no gdscript-law doc, and no law doc in the Godot toolset's docs (docs/godot.md covers the toolset's groups and rulings; the law's articles do not stand there). *Weighing:* parts of the law are enforced in machinery that was carried — the := and host-pitfall substance lives in the lint writers (§D17) and the retired hostify advisory (§D18) — but the law as a doc, the thing a Build session reads at boot (it stands in the demo's boot set), is absent, and the demo treats it as a first-class operative doc, not commentary. Grade missed; what would change it: the Godot toolset's docs gaining the law in any form, or a ruling that engine law is consumer content.

### F4. design/versioning.md — the V<series>.<week>.<day>.<patch> scheme — **DELIBERATELY NOT CARRIED**
The demo's version stamp, whose series field *is* the week ("weeks are how this repo versions"). Its subject is the week system, retired on the record at §A7 ("this repo versions independently and has no weeks", ship.py). *Weighing:* the demo file also carries content with no week in it — the Generated banners rule and the Version stamp workflow's mechanics. The banners rule's substance stands in GameRight's generated-files machinery (commit-time generation, §D1/§D4); the stamp workflow rides §E4's exception. The grade follows the scheme, which is the file's stated subject; the banners residue is named here so the round doesn't re-derive it as a gap.

### F5. design/constraints.md — the never/always form — **CARRIED**
The plan pair's second half: short imperatives, never/always, the first doc a worker reads. Carried as a form: the starter lays down `design/constraints.md` in the prescribed shape (one topic door in the starter's doc set, read with the protocol at boot — the pair survives as starter structure, §A2).

### F6. design/coverage.md — the coverage checklist — **MISSED**
The standing checklist the fresh-instance protocol points at: every route, door, and system accounted, "coverage fills gaps, never duplicates" — the demo's own instrument for noticing a missing piece before it ships. Searched GameRight at origin/main: no coverage checklist or equivalent standing self-account in the starter's doc set or the docs. *Weighing:* this is the census's most pointed miss — the demo carried an instrument whose entire function is the one whose absence #1334 records. The house has audit machinery (the sweep family, the reconciler's flags), but those audit boards and code, not the harness's own coverage of its source system; nothing in GameRight asks, standing, "what does the source system have that we don't?" Presumption: a checklist that runs per release against a named source is not replaced by general audit machinery with a different subject. What would change the grade: a standing GameRight surface that accounts the carried system against a named source — or the round ruling this census itself, repeated, is that instrument (a ruling the round can make; the census notes the demo's form was standing and cheap, not commissioned per incident).

*Correction, 2026-12-19 — marked in place, per this packet's discipline:* the passage above misdescribes the demo's coverage.md. Read against the demo itself (Grok Bot's outside review of this packet, PR #1383, §3.1, verified again in the ruling act): coverage.md is a checklist of the game's nine build phases, from Foundation to Final Polish — not a standing account of every route, door, and system. The port-carry reading was this census's own generalization; round robin 2's provenance audit corrected it in part, and this note corrects it in full. The instrument the round built on the reading (GR #1362; the plan's step 25) takes its light form on the Author's ruling (2026-12-19 08:08 CST, verbatim: "I do not want the heavier form."): a short carry checklist, run once per port or release and kept with the release it ran for — no standing account, and nothing in the reconciler family keeps or flags it. What stands of the grade: no surface in GameRight accounts the carried system against a named source; the checklist is the form that need takes.

### F7. design/build-simulation.md — the Build-startup simulation — **MISSED**
The procedure that rehearses a Build session's startup end-to-end (the boot reads, the packet, the first actions) so the startup's defects surface before a real session hits them. Searched GameRight at origin/main: no build-simulation, startup rehearsal, or session-simulation surface in packages or docs. *Weighing:* GameRight tests its machinery heavily — suites per package, selftests (§D8), the harness's own benchmark arms — but a rehearsal of an *agent session's startup as a session* is a different instrument from a test suite: it grades the carried system's usability by its intended user. Its subject is also partly §C's family (the startup it rehearses is the slice startup), so the miss is consistent with the family's: the loop and its rehearsal went together. What would change the grade: a GameRight surface that runs a declared session startup as a specimen and judges the result — the flow machinery's drills would be its nearest relative, and if the round reads them as this element's carry, the grade flips with that reading recorded.

### F8. design/doc-refactor.md — the doc-facade job doc — **CARRIED**
The Refactorer's fourth job as a worked doc: when a doc outgrows its reader, extract a facade and leave a pointer. Carried with the constitution it serves (§A3): the starter's refactorer protocol carries the job in its table ("doc facades" among the four jobs, with the serving tools named), and the doc group's patch/prune machinery is its arm.

---

## Closing — what the census hands the round

The carried system is real and large: 46 of 76 elements stand, most of them generalized rather than copied — the registry architecture, the doc system, the prove umbrella, the Godot toolset, the starter. The 13 deliberate exclusions are recorded where an auditor can pull on them, and several carry the Author's own rulings by date.

The 17 missed elements are not scattered. They cluster in three places:

1. **The session layer (§C2–§C6, §A5, §A8, §D6, §F7)** — the slice system's working core and everything that audited or rehearsed it. This is #1334's named gap, and the census confirms its shape: the port recorded a supersession (§C3's weighing) that distributed the card's *functions* into flow steps and task records while the card *form* — the standing artefact that forced the Understand — went nowhere. The prose stopgap (the dispatch skill's weighing clause) stands until the build lands.
2. **The teaching layer (§E8, §E9, §F3)** — skills and law docs: the forms by which the harness teaches an agent its methods. The doors they teach stand (§D19, §D17); the teaching does not. Under the Author's skills ruling, that layer is not decoration.
3. **The unrecorded tool doors (§D20, §D21, §D29)** — perf, bake runners, the tuner: doors whose siblings were carried, with no disposition anywhere. Whether they are misses or consumer-layer is a ruling the round can now make *with the elements named* — which is the difference between this census and the inventories that preceded it.

And one instrument (§F6): the demo carried a standing coverage checklist whose function was to catch exactly this class of loss. GameRight does not. The round's last question writes itself.

*— Census seat, GameRight desk, 2026-12-19. Internal instrument: nothing public touched, nothing filed from this leg. The round's findings integrate into the plan's text by the legs that own them.*

---

## Disposition recorded after the census (2026-12-19 05:40 CST)

The Author, via main, verbatim: "Hm... I figure a lot of those PC offload things should be in GameRight instead of DD."

Reading, for the record: on this census's §E8 (the pc-offload skill, graded missed) and the offload practice generally — the mechanism and its teaching form belong in GameRight, the generalized harness, not in DepthDriver's local machinery. DD's queue practice stands as the specimen the GameRight form is written from, and DD's live operation of its lane is untouched; what moves is where the mechanism and the skill live. This answers §E8's open disposition in the harness direction and is carried into the round's integration; the "a lot of" is scoped honestly in the build's Gather (what crosses, what stays DD-local, with reasons).

**Correction to the disposition above (2026-12-19 05:41 CST):** the Author, verbatim: "Huh? The pc-offload was part of the demo tooling that was supposed to be incorporated into GameRight. It predated anything that became DepthDriver by months." Verified by main against the trees: the demo's .grok/skills/pc-offload stands in the demo clone with git history from 2026-09-16/17; DepthDriver's laptop-queue material dates to 2026-12-09. She is right, and the disposition note's framing — "DD's queue practice stands as the specimen the GameRight form is written from" — inverts the lineage. The demo's skill is the carry's source; DD's queue is a later descendant practice of the same tooling (evidence the pattern stayed needed), not its origin. §E8's disposition reads with this lineage.

**Deepening of the §E8 disposition (2026-12-19 05:43 CST):** the Author, verbatim: "The fundamental fuck up this time: pc-offload was basically a tooling interface for everything that became GameRight." For the record: §E8's grade — a skill missing — understates the loss. Pc-offload was the tooling interface the demo's system ran its heavy work through, for essentially everything that became GameRight; the port carried the tools and not the interface they ran against, and the house rebuilt the pattern piecemeal around GameRight (the laptop queue, the heavy queue, spill) without recognizing it as the missing carried piece. This stands as round robin 2's provenance-class type case at full scale — the house misread the size of the thing it lost, not only its lineage — and as the question posed to GR #1334's Gather: whether the carry's scope is the skill, or the interface the skill taught.
