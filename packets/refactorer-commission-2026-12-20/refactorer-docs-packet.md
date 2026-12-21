# The Refactorer commission — GameRight's documentation web, unweaved to the demo's split form

_Assembled by main (audit-form Gather, read-only on every repo), 2026-12-20 evening CST. Sources are named at each claim; anything not read is marked UNREAD. This packet is the commission's map. The asking is the Author's._

## The commission

GameRight's manuals left the boot set tonight (GR #1644: the boot read is now a 3-file chain, 13,347 bytes), but they still stand as whole unsplit books behind the routing — a job routes to its door and then opens the entire manual, up to 148,198 bytes for one status job. The commission: unweave the named documentation web to the split form the demo's refactor recipe defines — each fat manual becomes a door carrying its Job → Open table plus one sibling per job cluster, prose moved and never rewritten, no change of meaning anywhere — so the file a job names is the short section for that job, at the demo's caps. The Refactorer is asked because the forms are the demo's own: GameRight's doc system was ported from them, and the recipe (`design/doc-refactor.md` in WhatDwellsBelow-demo) is the standing method in its home repo.

## The method (the demo's machinery, as read)

Read in full from WhatDwellsBelow-demo, 2026-12-20:

- **`design/grok-bot-docs.md`** — the mandate. Caps (Bot-only): **a door stays under 4 KB** (Job table and rules), **a sibling under 8 KB** (one job cluster; split again if one `##` section dominates), **hard stop ~12 KB** — do not leave a touched topic file above it if a legal split exists. Rank over ~12 KB first, then over ~8 KB. One facade plus its new siblings per editing focus. "No change of meaning."
- **`design/doc-refactor.md`** — the recipe. Goal, in its words: "Cut routing tokens without losing comprehension. Do not change what the docs say. Move existing prose; fix links / README index rows." The model is the demo's content_pipeline door: one **door** (facade) keeps Status, Read when, Code (if any), and a **Job → Open** table; siblings hold the heavy sections tied to one job; callers keep linking the facade path unless they need one sibling. Pass order: (1) inventory by length, largest first, worklist shown before any edit; (2) split doors first, then other fat topics; (3) update the index so agents open the facade, then only the named sibling; (4) grep for stale "read the whole of X" wording and point it at the Job table. Facade checklist: the Job table covers every former top-level `##` cluster; preamble rules that apply to every job stay on the door; sibling bodies name no topic paths (job targets stay on the door's table and in the routes file); no cross-reference footer fields; no behavior or rule change.
- **The signal-to-noise sweep** (the mandate's second half, for trims rather than splits): one canonical home per repeated rule, a one-line pointer or nothing elsewhere; obsolete history prose, restating boilerplate, and empty stubs deleted; binding meaning and live rules stay.

GameRight's adaptation, stated once: the demo's per-PR changelog lands in `design/changelog/`; GameRight's standing form is a fragment under `changelog/unreleased/` in the same act. The recipe's checks (`tools/check.py docs-size` and kin) are the demo's; GameRight's equivalents are its own prove gates — the terms below govern.

## The inventory (GameRight main, read 2026-12-20 after GR #1644 landed)

Every `.md` file in `docs/`, `design/`, and `protocol/` on main, sizes from the git tree in one read, ranked largest first. Cap classes use the demo's figures: **door cap 4,096 · sibling cap 8,192 · hard stop 12,288**. 42 files, 878,509 bytes in total: **19 over the hard stop, 5 over the sibling cap, 9 over the door cap, 9 within the door cap.** (Bodies UNREAD by this packet — the inventory is sizes and routing; the Refactorer's own inventory pass reads headings.)

| Bytes | File | Class |
|---:|---|---|
| 148,198 | docs/status.md | over hard stop |
| 89,459 | docs/signal.md | over hard stop |
| 71,212 | docs/prove.md | over hard stop |
| 61,711 | docs/adopting.md | over hard stop |
| 50,694 | docs/skills.md | over hard stop |
| 48,628 | docs/doc.md | over hard stop |
| 39,878 | docs/core.md | over hard stop |
| 38,815 | docs/setup.md | over hard stop |
| 29,009 | docs/roadmaps.md | over hard stop |
| 25,448 | docs/media.md | over hard stop |
| 22,197 | docs/flow.md | over hard stop |
| 22,065 | docs/watch.md | over hard stop |
| 15,446 | docs/game-setup.md | over hard stop |
| 14,960 | docs/credits.md | over hard stop |
| 14,514 | docs/godot-shot.md | over hard stop |
| 13,421 | docs/sweep.md | over hard stop |
| 13,323 | docs/godot-ship.md | over hard stop |
| 13,104 | docs/routes.md | over hard stop |
| 12,655 | docs/godot.md | over hard stop |
| 11,483 | docs/non-godot.md | over sibling cap |
| 10,275 | design/course-correction-working-list.md | over sibling cap |
| 10,204 | docs/closing-checks.md | over sibling cap |
| 8,960 | protocol/refactorer.md | over sibling cap |
| 8,498 | docs/filing.md | over sibling cap |
| 8,044 | docs/look.md | over door cap |
| 7,699 | docs/signal-grok-self-setup.md | over door cap |
| 7,279 | docs/img-keyer-constants.md | over door cap |
| 6,837 | docs/README.md | over door cap (boot chain link — see note) |
| 6,672 | docs/slice.md | over door cap |
| 6,225 | docs/job-cycle.md | over door cap |
| 6,143 | docs/install.md | over door cap |
| 5,878 | docs/publishing.md | over door cap |
| 5,808 | design/freeze-pull-generate.md | over door cap |
| 3,810 | docs/grok-build.md | within door cap |
| 3,366 | docs/mcp.md | within door cap |
| 2,890 | docs/adding-a-command.md | within door cap (its defect is form, not size — below) |
| 2,871 | docs/img.md | within door cap |
| 2,735 | docs/mcp-checkout.md | within door cap |
| 2,644 | docs/img-keyer-plate-constants.md | within door cap |
| 2,570 | protocol/coupling.md | within door cap |
| 2,481 | design/code-map.md | within door cap |
| 400 | docs/conventions.md | within door cap |

Machinery, not reading matter (named so the web is whole; not split targets): `design/docs-baseline.json` 125,016 (the size tiers' banked baselines — generated), `design/roadmap.yaml` 61,840, `design/file-cap-baseline.json` 54,923 (generated), `design/routes.yaml` 15,202 (the routing record itself), `design/prove_rules.yaml` 10,846, `design/affected.yaml` 3,080, `design/doc-dupes-allow.json` 964.

Note on `docs/README.md`: it is a link in the landed boot chain (with AGENTS.md and CONVENTIONS.md, 13,347 bytes as a set against the 32,768 set budget). Its trim, if any, is bounded by GR #1644's landed budgets — it is not a free split target.

## What the routing makes a job read today (design/routes.yaml, read 2026-12-20)

The split's necessity, in the routes file's own current state:

- **signal door — 7 jobs** (journal, adapters, runtime, router, reconciler, measures, merge-regen), **every one opens `docs/signal.md` whole: 89,459 bytes.**
- **status door — 9 jobs**; 7 of them (packet, report, claims, board-actors, receipts, gates, cross-checks) **open `docs/status.md` whole: 148,198 bytes.** Two jobs already point at their own files (watch → `docs/watch.md`, sweep → `docs/sweep.md`) — the target form, standing in miniature. GR #1266 (open) covers the three jobs the door still lacks (landing-check, orient, pr-verify); the split gives every status job, those three included, a section file to point at.
- **core door — 4 jobs** (changelog, mcp, generation, deps), **every one opens `docs/core.md` whole: 39,878 bytes.**
- **refactorer door — 5 maintenance jobs** (size-sweep, extract, relocate, docs-sweep, warnscan), **every one opens `protocol/refactorer.md` whole: 8,960 bytes** — one constitution for every job, GR #1643's specimen in its smallest form.
- **adding-a-command** still stands as a door with `jobs: {}` and the comment "one procedure, taken whole" (routes.yaml lines 317–321, read in the act). Its file is small (2,890); the defect is the form — a how-to holding a door slot and an empty job list, where the demo carries the same procedure as one row of the owning tool's manual (the demo's Rule 5, as quoted in GR #1643; the demo text itself UNREAD by this packet beyond that quotation).

## The audit's remaining gaps — what tonight's boot cure did NOT take

GR #1643 (the GameRight Efficiency Audit, open, priority:high) named four gaps and filed no successors. GR #1644 took **one leg of one gap**:

- **Gap 4, boot half — TAKEN by #1644.** `boot_max` went from 19 files / 486,795 bytes to the 3-file chain at 13,347; every chain file budgeted; the unbudgeted list gone.
- **Gap 2, the job read — NOT taken.** #1644 narrowed the cold start; it did not split a single manual. Every job above still opens its door's whole book. #1643's shape is this commission's core: "the file a job names is the section for that job. One home for the rule, a pointer everywhere else."
- **Gap 3, adding-a-command — NOT taken.** The door stands (above). #1643's shape: the procedure lives as a short section of the manual for the tool the command extends; the routes file stops giving a how-to its own door. GR #1378 and GR #1200 (both open) mention the door and treat it as real; neither accepts retiring it.
- **Gap 4, off-boot half — NOT taken.** `docs/status.md` at 148,198 is not on the boot list and is still what a status job opens; "the godot, media, and ship manuals sit in the same budget. They are this gap, not a second one." And the mechanism under it stands: the docs-size tiers bank each file's current size as its baseline (the baselines live in `design/docs-baseline.json`), so a large file is inside its budget by construction. GR #1405 (open) covers sweeps when a size trigger hits; per #1643 it does not cure a read file — where a sweep cannot clean, its acceptance raises the baseline instead. The split resets the baselines to the split sizes as it lands; a baseline raised above a file's present size is not an accepted outcome for any file a job reads.
- **Gap 1, the store shape — not documentation work.** Named here only so the web is whole: it stands on #1643's face, uncovered, and is no part of this commission.

Already covering pieces, for the record: GR #1224 (the rename — excluded below), GR #1266 (the status door's three missing jobs — composes with the split, does not do it), GR #1405 (trigger sweeps — partial cover, above), GR #1595 (the demo merge-list census — #1643 names it twice as this split's list home: "the short file is the read. #1595 is the list that specimen belongs on"; its seeds as filed do not name the split). No open issue's acceptance, as filed, performs the splits themselves — the board search in this act (open issues by doc/split/refactor terms) returned #1621, #1620, #1594, #1376, none of which is a doc-split scope.

## The worklist (the recipe's pass order)

Inventory first (this packet), worklist shown before edits (the recipe's step 1 — this list), then splits in the mandate's ranking: **over the hard stop first, largest first; then the over-sibling band.** One facade plus its new siblings per PR. Target shape for every manual: the door keeps Status, Read when, and the Job → Open table (preamble rules that bind every job stay on the door); each job cluster moves to a sibling under the sibling cap; the routes file's job entries point at the siblings; callers keep linking the facade path.

**Pass 1 — over the hard stop (19), largest first:**
1. `docs/status.md` — 148,198 → door + one sibling per job cluster (9 jobs standing; the #1266 three accommodated in the table's shape).
2. `docs/signal.md` — 89,459 → door + siblings for its 7 jobs.
3. `docs/prove.md` — 71,212 → door + siblings.
4. `docs/adopting.md` — 61,711 → door + siblings.
5. `docs/skills.md` — 50,694 → door + siblings.
6. `docs/doc.md` — 48,628 → door + siblings.
7. `docs/core.md` — 39,878 → door + siblings for its 4 jobs.
8. `docs/setup.md` — 38,815 → door + siblings.
9. `docs/roadmaps.md` — 29,009 → door + siblings.
10. `docs/media.md` — 25,448 → door + siblings.
11. `docs/flow.md` — 22,197 → door + siblings.
12. `docs/watch.md` — 22,065 → door + siblings.
13. `docs/game-setup.md` — 15,446 → door + siblings.
14. `docs/credits.md` — 14,960 → door + siblings.
15. `docs/godot-shot.md` — 14,514 → door + siblings.
16. `docs/sweep.md` — 13,421 → door + siblings.
17. `docs/godot-ship.md` — 13,323 → door + siblings.
18. `docs/routes.md` — 13,104 → door + siblings.
19. `docs/godot.md` — 12,655 → door + siblings.

**Pass 2 — over the sibling cap (5):**
20. `docs/non-godot.md` — 11,483 → door + siblings, or trim to under the sibling cap where one job cluster is the whole file.
21. `design/course-correction-working-list.md` — 10,275 → split or trim (the plan's working surface; its operative text moves whole, never reworded).
22. `docs/closing-checks.md` — 10,204 → door + siblings or trim.
23. `protocol/refactorer.md` — 8,960 → one short file per maintenance job (5), the shared preamble staying on the door. The split only — the file's name and the door's name are untouched by this item (see Exclusions).
24. `docs/filing.md` — 8,498 → door + siblings or trim.

**Pass 3 — over the door cap (9), trim-or-split at the seat's weighing, stated in the PR:** `docs/look.md` 8,044 · `docs/signal-grok-self-setup.md` 7,699 · `docs/img-keyer-constants.md` 7,279 · `docs/README.md` 6,837 (bounded by #1644's budgets, above) · `docs/slice.md` 6,672 · `docs/job-cycle.md` 6,225 · `docs/install.md` 6,143 · `docs/publishing.md` 5,878 · `design/freeze-pull-generate.md` 5,808.

**Form item (rides Pass 1's routes edits):** retire the `adding-a-command` door — the procedure becomes a section of the manual for the tool the command extends, and `design/routes.yaml` no longer carries it as a door with an empty job list. (Drafted as its own filing below, since GR #1643 gives it its own acceptance shape and two open issues touch the door.)

**With every split:** the size-tier baselines for the touched files reset to the split sizes in the same PR — the split is the baseline's new banked figure, never a raised one.

## Exclusions (stated plainly)

- **No change of meaning, anywhere.** Prose moves; links and index rows are fixed; nothing is reworded for sense, shortened for style, or "improved." Where a trim is taken (the signal-to-noise form), only the recipe's own noise classes go — repeated rules reduced to a pointer at their one home, obsolete history prose, restating boilerplate, empty stubs — and binding meaning and live rules stay.
- **The refactorer name is not in this commission.** GR #1224 (open, priority:medium — "Generalize the old setup's named maintenance persona: the living texts carry the function, consolidated, not the proper noun") owns the question of the name in `gates.refactorer`, `protocol/refactorer.md`, and the living texts. This commission splits `protocol/refactorer.md` by job and leaves every name exactly as it stands; whether the persona's name stays is #1224's to settle on the house side, and no split PR renames, retitles, or consolidates the persona.
- **Settled text is transcribed, never re-decided.** The design record's rulings, the plan's operative text (including the course-correction working list), and every issue's stated acceptance move whole. A split that would change what a text says is out of scope by definition; a text whose meaning the seat believes is wrong is a finding to file, not a split to perform.
- **GR #1643's store-shape gap is out of scope** (not documentation), as are the signal chain's builds and the demo census itself (#1595's own work).

## Terms

- PRs land through house review under the full Prove discipline: the cheap gates local before the PR, the heavy half on board CI, the PR watcher read to settled green before merge.
- One facade plus its new siblings per PR (the recipe's editing focus); a PR never mixes a split with a live code change.
- Each PR names the files it split and their before/after sizes, and carries its changelog fragment in the same act.
- The design record moves with the change: routes entries, the docs index, and any "read the whole of X" wording are corrected inside the same PR that makes them stale.
- Splits are verified by read-back: after a split lands, the door's Job table covers every former top-level section cluster of the original file (the recipe's facade checklist), and no sibling exceeds the sibling cap.

## Filings (filed in the delivery act, 2026-12-20 evening CST)

Filing 1 stands as **GR #1646** (priority:high) and Filing 2 as **GR #1647** (priority:medium), filed as drafted below. The drafts are kept in the packet so the commission and its carriers read as one document.

### Filing 1 — the commission (GR #1646)

**Title:** The manuals take the demo's split form: a door and its siblings, so the file a job names is the section for that job

**Labels:** priority:high, task:doc · **Milestone:** Ground-up reassessment · **Grouping:** filed onto GR #1595's merge list per GR #1643's pointer ("the short file is the read — #1595 is the list that specimen belongs on")

**Body:**

Row: none — door:doc

## The cost

GR #1644 (landed 2026-12-20) took the boot read down to a 3-file chain at 13,347 bytes. It split nothing. Behind the routing, the manuals still stand as whole books, and `design/routes.yaml` points a door's jobs at the door's whole manual: the signal door's 7 jobs each open `docs/signal.md` (89,459 bytes); 7 of the status door's 9 jobs each open `docs/status.md` (148,198); the core door's 4 jobs each open `docs/core.md` (39,878); the refactorer door's 5 maintenance jobs each open `protocol/refactorer.md` (8,960). Across `docs/`, `design/`, and `protocol/`: 42 markdown files, 878,509 bytes — 19 over the demo's ~12 KB hard stop, 5 more over its 8 KB sibling cap. GR #1643 named this as its job-read gap and its size gap's off-boot half, and filed no successor; this issue is that successor. The size tiers do not cure it: a tier banks a file's current size as its baseline, so a large manual stands inside its budget by construction (GR #1405's trigger sweeps are the partial cover, and their form raises baselines where a sweep cannot clean).

## The form

The demo's, adopted: WhatDwellsBelow-demo's `design/doc-refactor.md` (the recipe) and `design/grok-bot-docs.md` (the mandate). A door stays under 4,096 bytes and keeps Status, Read when, and the Job → Open table; a sibling holds one job cluster under 8,192; no touched topic file stands above ~12,288 where a legal split exists. Prose moves; meaning does not change; callers keep linking the facade path. The worklist runs in the recipe's pass order — over the hard stop first, largest first (status, signal, prove, adopting, skills, doc, core, setup, roadmaps, media, flow, watch, game-setup, credits, godot-shot, sweep, godot-ship, routes, godot), then the over-sibling band (non-godot, the course-correction working list, closing-checks, protocol/refactorer by job, filing) — one facade plus its siblings per PR, the routes entries and baselines corrected in the same PR.

## Acceptance

- Every file in Pass 1 and Pass 2 of the commission's worklist stands split (or, where the worklist allows it, trimmed) to the demo's caps: its door under 4,096 bytes carrying a Job → Open table that covers every former top-level section cluster, each sibling under 8,192, no resulting file over 12,288.
- In `design/routes.yaml`, no door's job entry names the door's whole manual where a sibling for that job exists; the refactorer door's five jobs name five files, not one constitution.
- The size-tier baselines for every touched file stand at the split sizes; no baseline for a file a job reads stands raised above that file's post-split size as the split's outcome.
- No split changes meaning: each landing PR's diff moves prose and fixes links, index rows, and routes entries only, and names its files' before/after sizes; the facade-checklist read-back (every former section cluster covered by the Job table) stands recorded on the PR.

### Filing 2 — the form item (GR #1647)

**Title:** adding-a-command is a procedure, not a door: it lives as a section of the owning tool's manual

**Labels:** priority:medium, task:doc · **Milestone:** Ground-up reassessment

**Body:**

Row: none — door:doc

## The defect

`design/routes.yaml` carries `adding-a-command` as a door: `file: docs/adding-a-command.md`, `jobs: {}`, and the comment "one procedure, taken whole." A how-to holds a door slot with an empty job list. In the demo, the same procedure is one row of the manual for the tool that owns the area (Rule 5, as quoted in GR #1643). GR #1643 named this its third gap and filed no successor. GR #1378 and GR #1200 both treat the door as a real door in their derivations; neither accepts retiring it — this issue is the retirement, and their records take the door's new form from it when it lands.

## Acceptance

- `docs/adding-a-command.md`'s procedure stands as a section of the manual for the tool the command extends (the core manual's command surface), carrying its text whole.
- `design/routes.yaml` no longer declares `adding-a-command` as a door; references that named the door name its new home.
- The docs index and any text that routed a reader to the door route to the section instead, corrected in the same act.

---

_Packet ends. UNREAD, for the record: the bodies of the 42 inventoried files (sizes and routing only); GR #1595's, #1266's, #1378's, #1200's, and #1405's bodies beyond their titles and GR #1643's account of them; the demo's `design/tools.md` Rule 5 text (carried as GR #1643's quotation). Read whole: GR #1643, the demo's `design/grok-bot-docs.md` and `design/doc-refactor.md`, GameRight's `design/routes.yaml` (boot set, doors, and job tables), GR #1224's face line, and the git tree of GameRight main._
