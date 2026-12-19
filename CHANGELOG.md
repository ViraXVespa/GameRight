# Changelog

All notable changes to GameRight, in Keep a Changelog form.
Versions are SemVer: a change declares its compatibility in its
entry's `bump:` header (breaking → major, additive → minor,
fix → patch), and below 1.0 the deriver applies SemVer §4's
reading (see CONVENTIONS.md).

Pending changes are not written here. Each change carries one entry
file in `changelog/unreleased/` — its `kind:` header is the
Keep-a-Changelog category its summary stands under — and a release
assembles the pending entries into this file under the new
version's heading, grouped by category. The format and mechanics
are documented in `changelog/README.md`; the tooling is
`gameright doc changelog`.

## [Unreleased]

## [0.3.9] - 2026-12-19

### Added

- The landing-completeness check (GR #1329): the pickup rule as a standing reconciler class, in the triage flags' form. The new shipped module `gameright.signal.landingcheck` holds the judgment over one cycle's scrap records — each house clone's worktrees and local branches, judged against the board's pull-request read taken in the acting cycle: a scrap whose PR stands merged, past a landing grace of one cycle interval, is a scrap by definition and the machinery sweeps it under git's own refusal discipline (a worktree removed without force, a branch deleted with `-d`; a refusal stands the scrap and flags it instead); every other state — a PR standing open or closed unmerged, no PR standing for the branch, a refused read, a merge inside the grace, a detached worktree, a clone's primary checkout — is named in the cycle's record and never removed. A merged scrap the sweep cannot take flags once per episode as `landing-merged-standing` under the family's kind `triage.flagged`, routed to the owning desk and the orchestrator. The class's read reaches the clones standing on the reconciler's own machine; the laptop queue's scraps stand under GR #1295's pickup forms.

- The standing worker-set check (GR #1285): on the board reconciler's cycle, the state computation's open worker set is compared against the runtime's live seat list, and each divergence flags as a journal event in the triage flags' form, routed to the owning desk. The new shipped module `gameright.signal.workerset` holds the comparison: the standing set takes seat-form records only (open, carrying lifecycles, named by an agent id — queue actors standing apart), the live set reads the runtime's session files through the shipped session-files source with liveness judged by the runtime adapter's heartbeat-missed derivation, and identity is GR #1282's canonical join applied to both sides. The three divergence classes are `worker-standing-no-seat`, `worker-seat-no-record`, and `worker-seat-duplicated`; a grace of ten minutes on both sides keeps a start or finish in flight from flagging. The check flags; desks cure.

- The queue adapter learns the chain-stall event (issue #1326). The laptop queue's chain precedence stands on a declared route: the queue-side record (`feeder\chain-routes.json`, written through the queue client's declaration and staging forms) names each chain route with its declarer, its programme issue, and its stall window. The adapter's snapshot now reads the record, and the CPU lane's two folders beside the GPU lane's, in the live source's one SSH read — three new snapshot sections (`chain_routes`, `pending_cpu`, `running_cpu`), each with its own integrity flag under the standing freeze discipline. A staged entry on a declared route that stands not running in either lane past its declaration's window (10 minutes on the DepthDriver evidence the declaration carries) fires `gpu.chain_stalled`, once per entry episode, keyed on the entry and its staged stamp, its event time the crossing. The release-condition carve-out stands in the derivation: an entry whose release condition stands unmet on a live predecessor — the named entry still staged, or dispatched with its job standing or running, the named job standing or running in either lane — is waiting lawfully and fires nothing; a predecessor terminal, withdrawn, or nowhere is no shelter. The baseline primes the fired set silently, as every standing condition primes. The event's sub_contact derives from the entry's issue repo through the deployment's declared mapping, as every job event's does — the journal's router carries it to main and the owning desk from there. The feeder's candidacy and reservation halves are DepthDriver-side (DepthDriver #2522) and house substrate; this fragment is the signal family's half.

- CI stands verify-only, and the auto-render's authoring role retires (issues #1307 and #1308, plan steps 10 and 13). The new `gameright setup verify` is the one read over every generated surface the merge driver declares: each surface is rendered twice in a scratch worktree of the committed tree — one worktree per surface, so each surface is judged against the judged tree alone, the two passes standing on one board snapshot — and the committed files are compared against the settled render, the judged tree never written and each scratch worktree removed in the act. Each surface is judged in its own adjudicated form: a tree-input surface (the registry surfaces, the code map, the size baselines, the CI workflows, the showcase site) standing behind its render fails the read naming the surface and its stale paths; a render that does not settle fails as a render defect; a render that refuses — the baselines derivation's beyond-claim refusal among them — fails with the refusal's own words; the roadmap, whose render takes the live board, is named as a regeneration note when it stands behind the board read, never a failure, and a roadmap render that cannot complete leaves it named unverified (the roadmap check's standing discipline); in a coupled tree a surface whose render an unconsumed toolset registers is named not verified, never failed (issue #826). `gameright setup ci` now generates a `generated` job carrying that read in the checks workflow of every tree that carries a surface with a render, and the per-surface scoping comments name it as the freshness read in place of a job of their own: CI checks that committed generated files match their sources and authors nothing — no bot-authored commits, no bot-authored PRs. With the read standing, the authoring half goes: the workflow that re-rendered a tree's generated surfaces on every push to the default branch and committed the result back — by direct push, or as a landing-cure pull request from the standing cure branch where branch protection refused the push — is retired, and with it every bot-authored commit and bot-authored pull request `setup ci` produced: `setup ci --auto-render` no longer exists, no generation produces `.github/workflows/gameright-autorender.yml`, the scripted `autorender` subcommand is removed, and this tree's own copy of the workflow is deleted. Generation rides commits now (issue #1213): the pre-commit hook regenerates the surfaces a commit touches and stages what they change into the commit being made. The workflows surface is earned by the generated checks workflow's presence, as it stands in every tree the setup has served; the merge resolver's generated-surface declarations and the landing watcher's reconcile no longer name the retired file; and a tree still carrying it holds the retirement's leftover — `gameright setup ci --check` names it as such, with the standing instruction to delete it.

- The course-correction plan's working list stands in the repo
  at `design/course-correction-working-list.md`: the plan's
  operative surface — what is being built, who owns it, and how
  each piece is checked by running it, current state only —
  drawn from the living plan document and carrying the plan's
  85 steps at their read state. It was authored in the
  course-correction plan review packet (PR #1379) on Grok Bot's
  recommendation, and is re-homed here on the Author's word as
  that packet retires: the outside consult is complete, its
  results incorporated into the plan's steps and the signal
  family's filings, and the packet folders are removed from the
  repo, their reviews and manifests archived house-side. The
  long plan document stands as history in the house's
  coordination record; this list governs the present.

- The 🤦 joins the live signal chain (issue #1377). The signal family gains a second principal event beside the direction: `principal.facepalm`, denominated in the envelope and built by one deriver (`gameright.signal.facepalm`) — the desk the marker landed on in `sub_contact`, and in `refs` the chat, the message it stands on, and its form (`reaction` or `message`); provenance `observed`, its summary the deriver's mechanical statement ("The Author 🤦 in {desk}"), never chat text. The envelope refuses a facepalm naming no desk, carrying no chat or no message, or naming a form outside the two, in plain words at every door; `signal publish` builds the type through the deriver (new `--chat` / `--message` / `--form` options) and names the refusal the same way. The event folds into nothing — no item's state, no desk, no worker — in the host fold and the SQL view alike, and the page's fold skips it whole beside the direction. On the page, the livestream mode's standing gate (her route alone, live from the load's moment, never retro-shown) now carries the facepalm beside the direction: a fresh marker travels from the root to the desk it landed on — to the root itself where that desk does not stand — in its own colour, its mechanical summary as its text, its meta naming the Author and the desk; with the mode off it stands nowhere on the page. The trigger census gains the `author-facepalm` row (panel view and the graph's Staffing branch): one `trigger.fired` (delivered) beside each landed marker. The standing reader is deployment-side, in the activity poller's form: an agent-turn poll of the runtime's record on a two-minute cadence feeding a deterministic ingest (durable cursors over both source forms, write-before-deliver outbox, read-back anchored at the publish answer's seq), its cursor initialized at its first run — markers are carried from its standing forward, with no backfill.

- The bounded initial view (GR #1354): the signal page's first paint is its own read, inside the Author's bar — "The initial view should be like... 0.5 seconds. Tops." The standing `GET /state` fused the initial view with the whole state record, computed per call over the journal's whole window (22.3s and 7.4 MB through the tunnel at ~90k events, growing with the journal). Now `GET /state?initial=1` answers the bounded record: the desks, the open set of workers with their standing records whole, the items those workers hold plus the desk-level items still standing open, the GPU channel whole, the triggers' latest firing per trigger and repo, and the small aggregates whole (counts, figures, the default series) — derived from the whole record by one derivation, in the fold (`statefold.bounded_record`) and in the view (`signal_bounded`), held to the same output by the parity fixture, so the paint and the record it previews cannot disagree about the present. On the Postgres backend the bounded record is maintained in the journal (`signal_initial_cache`, refreshed by `signal_refresh_initial` — the publisher's pump refreshes it on the append cadence), and the initial read is that maintained row alone: its cost is the present's size, never the journal's. The page paints from the bounded answer and takes the whole record as the next answer behind it, the patch loop unbroken from its head. The specimen at synthetic live scale (63,000 events) holds the read under the bar and the slice under a quarter of the whole record's bytes.

  Folded into this build, GR #1365's count half: the header's worker count is the desk-worker open set alone. A standing that comes only from queue jobs — the queue adapter carries the job's submitter as its worker: the feeder, a machinery job, a seat's spill submission — is a job holder's, not a desk worker's; the record now keeps the two sets distinct (each worker record carries `jobHolder`, and the counts carry `workers` and `jobHolders` apart, in the fold and the view alike, series included), so the count every surface reads is the live desk-worker open set and no consumer re-folds the sets. GR #1365's other half — the stale entries' reconciliation — stays with the workerset family, untouched here.

- The releaser gains a reserved-version guard (issue #1327). A version declared in `changelog/reservations` — the version, the reason, the board conditions that lift it, and the issue a lift by the Author's word stands on — may not be cut while its reservation stands: `doc changelog assemble` naming it reads the conditions' state from the board itself in the act (never from the tree, never from the caller) and refuses while they stand unmet, naming the version, the reservation, and each unmet condition; a board it cannot read refuses the reserved version with the unreadability named. The Author's word lifts a reservation as the line `Reservation-Lift: M.m.p` in a comment by the repo's owner on the reservation's lift issue, and the act names which form lifted it. A version the record does not name is never the guard's business — no board read, nothing changes — and `doc changelog next` names a reserved suggestion as reserved when it prints one. This repo's record reserves 0.4.0 for the Grok Build handover, on issue #820's conditions.

- The roadmap-currency check joins the reconciler's family (issue #1293). The packet's roadmap read gains a per-item form in `gameright.core.statuspacket` — `roadmap_item_states` states the cured reader's derivation item by item (each item's stored status, the status its cited issues' live states derive, the ahead discipline's carried status, and its citations), derived by the same parse, citation collection, and board rule the summary's derivation runs, so the two reads can never disagree; a read whose board states do not cover every citation degrades whole rather than deriving from a part. The new `gameright.signal.roadmapcheck` judges a board's items against its live open set and names three divergence classes as flags in the triage flags' standing form — the family's `triage.flagged` event kind, routed to the owning desk and the orchestrator, under flagemit's episode discipline: `roadmap-uncited` (open work no roadmap item cites), `roadmap-cited-done` (an item's cited work all closed while the item stands open), and `roadmap-cited-stale` (an item's stored status contradicts the status its citations derive — an item standing ahead on its stated evidence is never flagged). The check flags; the owning desks cure.

- The shadow assigner joins the signal family (issue #1187, plan steps 19–20). The assigner's inputs stand as board data: each worked issue's §4.2 successor declaration on its own face, and the GameRight pool's standing order as its own board record (issue #1348, cited from the roadmap's assignment item) whose ordered queue the new `gameright.signal.assigner` reads beside the declarations. On a landing in the pool, the module computes the freed seat's would-be assignment — the landed issue's declared successor where it stands assignable, else the standing order's first assignable entry — judging assignability in the board's own staging terms (open, unheld under the claim grammar, not stated by an open worker, no wait label, no open native blocker; links that could not be read are named unread, never passed on a guess), and records both readings with their bars, so the record itself shows which reading carries the pool's order. The record stands in the journal as `assignment.shadow` events — `computed` at the landing, `compared` when the desk's next dispatch stands to grade it (agreement, desk-chose-differently, desk-dispatched-nothing, shadow-could-not-assign) — routed to the owning desk and the orchestrator, dispatching nothing: the live flip remains a second, named act on the shadow's evidence. The assigner stands in the page's trigger census (key `assigner`), and its standing run rides the staffing cycle in the deployment, in the roadmap check's guarded form.

- The standing worker-set check (GR #1285) gains two divergence classes. The fourth: `desk-no-journal-presence`, the desk-scale absence — a desk holding live runtime seats and no journal presence at all, flagged by desk, not by worker. The class is born of the Author's witness finding of 2026-12-19: her capture showed a desk missing from the board entirely while in continuous commissioned work, because the desk was never provisioned into the signaling system. A comparison keyed on the journal's own desks can never see that absence, so `gameright.signal.workerset` now also starts from the runtime's side: `compare_desks` groups the live seats by their desk and reads them against the state record's desk set (`desks_from_record` — every desk the computation has seen in its window, workers open or finished alike), with the standing grace applied at the desk's oldest seat. The firing keeps the triage flags' form — kind `triage.flagged`, provenance derived, ingress reconciler — with the desk in place of the worker in its refs, its source key (`triage-flag:desk:…`), and its latch key, so the staffing consumer's subscription reads the new class in the same vocabulary. The fifth: `out-of-order-fill` (GR #1325's staging-repair commission) — a seat fill that deviates from the desk's declared standing order without its reason on the record. `compare_fills` reads staged inputs (a desk's declared order; its fills, each with the reason standing on the record or none) and flags the unexplained deviation, the declared head named as `expected`; the firing carries the desk and the filled item in place of the worker (`triage-flag:fill:…`). The class's form stands whole, but the queue data it will read is GR #1325/#1187's build, which lands after this one — no cycle feeds the fill comparison until that data stands, and the landing record names that boundary in so many words.

### Changed

- The board reconciler's grouping flags move to the signal journal (issue #1368). The comment-traffic audit counted 838 reconciler flag comments in 24 hours — 44% of everything the house wrote, 694 of them the one kind `grouping-no-milestone`, cycles re-posting flags that should stand once. The grouping axis's three forms (`grouping-no-milestone`, `grouping-no-door`, `grouping-undeclared-door`) already fired into the journal through the flag emission, latched per episode, beside the roadmap axis's kinds; the apply act now leaves them there and posts them nowhere — a cycle over a board carrying standing grouping flags posts zero flag comments, and a flag newly arising stands once in the journal with its episode latched. The label/link flags and the reconcile acts keep their face posts, unchanged. The face post survives for a grouping flag only as the named human exception: a caller names the flag (`owner/repo#number:form`, the command's `--face-exception`) as one that must reach a human, and it posts once under the fingerprint discipline and stands, its journal episode carrying the standing state; the standing deployment names none. A run of the command with no journal named states the old form instead — its faces carry the grouping flags as before, so no run silently drops a flag. The readers move with the flags: the desks and the orchestrator already read the journal events and the routed inbox signals, and the page's census text for the reconciler now says where each class lands.

- The README's lead carries the interim discipline lead (GR #1363), on the Author's word, from Marketing's positioning reassessment of the interface finding (GR #1358): the opening paragraph now states the discipline the shipped tools share — bounded commands returning summaries, one RESULT line to end every run, refusals that name their reason instead of improvised fallbacks, and bypasses recorded as labelled confessions rather than quiet passes. The maintained index and the delta log are deliberately not claimed; that lead waits for GR #1334's landing. The wiki Home's intro gains the same paragraph in its fuller form.

- The signaling module joins the front door (GR #1317): the README's toolsets table gains its missing gameright-signal row — restoring the row the #1022 landing recorded, lost in a later re-cut — with the growth banked and its raise recorded. The module's assembly paragraph, Critic-passed at the novelty audit's strength ("Textbook parts, an assembly we couldn't find"), stands on the wiki Home instead of the README: the README's boot budget (17,000 bytes, 618 of headroom) cannot carry its 820 bytes alongside the row, and the budget is not raised to fit copy.

- The board-state reconciler's grouping axis is re-pointed at the map each board's repo carries, and narrowed to what is truly board state (issue #1230). As built under #1181, the axis grouped the boards by a substitute's vocabulary — the `task:` and `row:` label families counted as an issue's grouping and as whole evidence that a family stood; those names share nothing with `design/routes.yaml` and its code-map, whose doors are the addresses the rest of the system resolves work by. Under the narrowing, stated per standing form: the reconcile set and the label/link flags (`blocked-unnamed`, `spent-link`, `untriaged-filing`) survive unchanged; `grouping-no-milestone` survives with its family evidence changed to parentage alone (a sub-issue of an open umbrella, or an umbrella itself — a grouping label is no longer evidence of anything); `grouping-no-task` retires, its judgment and evidence being the substitute's vocabulary entire (its standing latch episodes simply never stand again and clear as episodes do); and the grouping rule's second half is judged in the map's terms by two new forms — `grouping-no-door` (an issue standing in a family or under a milestone whose derivation record resolves to no door of the board's carried map, where its body of work resolves doors; a record naming an exception class, a declared doorless row, or an undecided row is not judged there) and `grouping-undeclared-door` (a record naming a row or a door the map does not declare — the status packet's miss, carried to the board as a flag). The board read gains a door read per issue: the face's first derivation record judged against the board's map through the status packet's own derivation (`gameright.core.statusdoors`), read once per board by the live hand and wired through both the `signal board-reconcile` command and the deployment's runner; a board carrying no map, or whose map cannot be read, yields no door reading and the axis judges no door fact there — never on a guess. A flag's journal evidence now carries the door read whole beside the milestone and parent. Tree-side map defects (an unrouted doc, an unmapped file, an undecided row) remain the map checks' findings; this axis judges the board-side record only.

- The signaling page's composition is re-derived in one batch (GR #1234, #1239, #1270). The scene's layout now takes its area's whole height: where the width binds the fit's scale, the tree's places spread down the frame instead of standing short over unused room, the drawings themselves undistorted. The graph area repositions and zooms in the Theoviralogy graph's camera form — a drag pans, the wheel and a pinch zoom about the pointer, a tap never drifts the view, and the settings surface carries a Reset view button that returns the settled view. The triggers stand placed by function — the Boards and Staffing branches where the wake chain runs, the queue poller's point in the GPU lane it feeds — and each point's own label now states its routing class at scene scale, no tap needed. The monitor area is one area: the Users, Desks and Workers counters stand in one head over a single combined chart carrying all three traces, in the bar and in the panel alike, and the scrub reads all three counts at the dragged moment.

### Removed

- The claims sweep's collision lift goes silent (issue #1369). A named collision that no longer stands was answered by a templated comment restating what the claims ledger's own re-read already states — the release block and the standing claim are the record — and the comment-traffic audit named that restatement the release-echo class: machinery comments whose whole content a re-read supplies. The sweep still names a collision when it forms (the naming is the formation's record and the holders' signal), still reconciles the label pair, and still reports its acts in its run outcome; a cleared formation simply stops being acted on, with no comment posted. `collisionlift` markers in older comments still read as a naming of their pair, so standing boards reconcile exactly as before. The claim family's suites carry the specimens: a cleared collision lifts across two passes with no comment posted, and a completed claim-to-release cycle sweeps clean with no echo.

### Fixed

- The publish endpoint's health answer no longer walks the whole journal (issue #1346). `GET /health` paid a full chain verification per call — every stored row re-read, re-parsed and re-hashed — so at a live journal's scale the answer took seconds and grew with the journal, arriving after the consumers' probe deadlines (the activity poller's 8-second probe inside its 45-second window; the fallback guards' 3 seconds) and refusing cycles against a live endpoint. The chain's verification is incremental now, in every store (SQLite, JSONL, Postgres): a frontier advances over the stored rows in bounded slices and each row is re-verified exactly once, shortly after it lands, with a failure latching at the first bad seq. A health answer is the count — a live bounded probe of the store, whose failure answers 503 rather than a slow yes — plus the frontier's standing: `chain_ok`, with `chain_verified_through` and `chain_verified_at` stating in numbers how far the audit has re-verified and when it last advanced, and `chain_first_bad_seq` naming a latched break. The serving path keeps the frontier at the head with a pump thread that advances it in chunks off the answer's path, so an answer's own advance is normally zero rows and its cost is bounded by construction at any journal size. The whole-journal walk remains where it belongs: `verify`, the audit act the CLI, the setup check and the reconciler call explicitly, unchanged.

- The shadow assigner's standing-order read is cured of the defect its first driven specimen found: the queue block is now anchored on the record's Standing order heading rather than a prose mention of the words, and an entry counts only where the issue reference leads its list line. The record's own introduction and bold-led maintenance paragraphs name other issues in passing; the first read took such a paragraph for an entry and read the queue as the one issue it named. The record's own shape stands as a specimen in the suite.

- The signal page's worker count is the live desk-worker open set (GR #1365, its stale half). The count half landed with the bounded initial view: the record keeps desk workers and job holders as distinct sets. What stood open was the stale half — entries whose started stood nine to eleven hours with no finish landed, counted as running the whole while. The standing record now ages them: an open desk worker whose last movement stands more than the stale age — 7200 seconds — behind the folded window's head moment is marked stale on its record (`stale`, with `staleSince` its last movement), leaves the counts' worker figure, and stands counted beside it in `workersStale`. The age is weighed on the record: the longest silence a live seat in the journal has shown between its own movements is some forty minutes, so two hours stands three times that, and the witness entries stood nine to eleven hours. The head moment is the corpus's own latest movement, so the mark is a function of the record's contents — identical in the fold (`statefold`), in the view (`signal_subjects`, which the bounded derivation and the maintained initial cache inherit), and in the page's own fold. The series and the point read keep the structural counts, as they answer for a moment, not for the present. On the page, a stale worker stands in the graph visibly aged — dimmed, its halo dashed, its name carrying "— stale" — and the header's count passes it by; a job holder's standing is the queue's own story and never ages. The aging is the count's backstop, not a verdict on the seat: the workerset family's flag (GR #1285) remains the entry's reconciliation path, and a movement landing on a stale worker un-ages it in the next record. The five witness entries stand reconciled on the issue's face: each seat's finish had landed under its full id while its started stood under the short form, and the view's canonical join (GR #1282) already closes a seat on either form — the entries' evidence stands in the landing record.

## [0.3.8] - 2026-12-19

### Added

- Generated files regenerate at commit time (issue #1213, plan step 9). The new `gameright setup hooks` installs a pre-commit hook into the clone's hooks directory — a generated shim in the setup form, stamped with the writing version, refreshed on every install, read for drift by `--check`, removed by `--uninstall`, and never written over a hook the tool did not write. Inside a commit, the hook regenerates the surfaces whose inputs the commit touches — the merge driver's own declarations: the registry surfaces, the roadmap render, the code-map sync, the size baselines, the CI workflows, a carried showcase site; the benchmark summaries stand outside the set, under their own retirement grade — each rendering twice through the same dispatch the auto-render and the merge resolver run and required to settle, the roadmap's passes standing on one board snapshot, and what the renders change is staged into the commit being made. The baselines render is the landing derivation itself (MERGE_HEAD at a merge; the commit being formed, written as an unreachable claims commit, on an ordinary commit), so the shared baseline's declarations ride their own commits and growth beyond the change's recorded claims refuses the commit in the derivation's own words; a commit whose triggered surfaces carry changes standing outside it is likewise refused in plain words, since the renders read the working tree. The #1243 members riding this build land with it: the autorender landing-cure bot's authoring is superseded by generation at the commit that causes it (member 3), and with no bot-authored runs standing, the hand-approval of bot-authored runs ends with it (member 5). What the workflow itself does next — verify-only checking, and the authoring role's retirement — stands as the plan's steps 10 and 13, not this build.

### Changed

- This release takes the version 0.3.8 by declaration. The pool
  carries a minor bump, and the pooled derivation from it would
  name 0.4.0 — but 0.4.0 is reserved: it is the version the Grok
  Build handover carries, cut only when everything stands cleared
  and verified. The minor bump is not taken by this cut; it is
  deferred to the line it belongs to, and its change releases here
  under 0.3.8. Releases increment freely inside the 0.3.x line
  until the handover.

### Removed

- The benchmark summaries' standing form retires (issue #1231). The Author's verdict over the benchmark record stands — "those benchmarks are poison" (2026-12-18) — so the five summaries under `benchmarks/results/` (SUMMARY.md, FLOW-SUMMARY.md, PACKS-SUMMARY.md, PROVE-SUMMARY.md, SKILLS-SUMMARY.md) leave the tree, and the machinery stops re-rendering them: the benchmark-summaries surface is removed from the setup-ci generation (detection, the renderable set, the workflow text and its scoping comment), from the generated-surface declarations the merge resolver reads, and from the landing watcher's reconcile act, whose summary re-render seam and summary-conflict form go with it. The generated workflow pair is regenerated through the tree's own generator carrying only this change. The benchmark rows and the runner that records them are a separate item and stand untouched — a conflict on a rows file still unions append-only at landing, as before. Citations settle to the standing record: the README's evidence passage now points at the rows under `benchmarks/results/`, and the manuals' surface lists no longer name the summaries.

### Fixed

- The #1213 landing cure: the auto-render on the landing's merge commit re-rendered the roadmap surfaces against the moved board (102 → 104 of 134 done as the landing's items closed) and its baselines save refused the one-byte growth that render gives README.md's generated block — baselines only move down without a deliberate raise, and a bot records none. This change carries the re-rendered surfaces (README.md, ROADMAP.md, roadmap-badge.json) and the docs baseline re-derived at landing with the README raise recorded deliberately under #1213, so the auto-render's fixed point stands on main again (issue #1213).

- The Postgres state view's record computation, cured at the live journal's scale (GR #1300). The shipped form was quadratic — 75.9 seconds at 16,000 events on the production journal, its first call at 62,904 events past 400 seconds — and while it computed, the endpoint's other paths stopped answering. The facts and the three walks are now staged once per call in session tables and every consumer reads the staged rows; the subjects assembly's per-event pass is set-based; the facts derivation parses each envelope once and computes the item reference and the served line only where either can stand. The state reads run on their own connections, never the journal's lock, so /health, /feed, and appends stay live while a state computation runs. Measured on this change's bench: the record at 63,000 events answers in about five seconds, its output identical to the shipped form's on the same corpus. A live-scale specimen joins the parity suite — 63,000 events, the view's record held to the fold's field by field inside a sixty-second bound, and a plain count answering promptly mid-computation.

## [0.3.7] - 2026-12-19

### Added

- The status packet gains the door axis (issue #1228, plan step 8's code half): each repo section's counts now resolve by door as well as by repo, derived from the repo's own map — the same `design/routes.yaml` and `design/code-map.md` the rest of the system resolves against, read through the roadmap read's transport. An issue's address comes from the derivation record standing in its body (a predicted row joined through the routes' declared `systems:` join, a `door:` exception naming its door, any other exception standing as the line's area), and a PR's address is measured from its files (the majority code-map row's joined door, or the door whose own doc it amended); a record naming a row or door the map does not declare stands listed as a miss, its line unaddressed. The axis partitions the section's counts exactly — per-door counts, per-class exception counts, and the unaddressed remainder — each carried brief gains its `address`, the summary line prints the axis (`; by door: …`), and the axis carries its map's provenance. A repo carrying no map carries no axis; a failed map read is a note on the section, never a failed read. This is the code half of the step: the status report form's door axis (step 25) consumes the form this build supplies.

- Prove speaks the whole address (issue #1227, plan step 7). Verdict lines now carry the `door.job` the work answers to, not the door alone: the row→door join is checked against the map's jobs at the read — a check stands at its job of prove's own division (the static checks, the selection's diff detectors, script-cap under its own name on the Godot side, gd-load among the runtime gates), a case at the cases job — and the stamp falls back to the door alone where the joined door carries no such job, so no address is ever asserted past what the map states. The verdict ledger's rows record the same address beside the verdict. And the selection takes the address as its selector: `gameright prove prove --job prove.selection` runs exactly the checks and cases whose verdicts carry the named address (a bare door runs every address under it), reading no change set; an address the routes do not carry is refused in plain words, an address over no prove work answers INFO rather than a vacuous pass, and gd-load still waits for `--gates` when its address is named.

- The 26 shipped skills carry the address step (issue #1226, plan step 6): each skill's flow now opens by naming where its work stands in the routes map — the door, and the job where the skill's act is one — in the form `gameright look route` resolves, so a worker reads the governing manual before it acts. Two skills whose subject sets their address (a census, a measurement batch) state that form instead of claiming a door; three skills whose commands carry no job in the map (the status door's landing-check, orient and pr-verify) name the door and say so, and that map gap stands filed as issue #1266. Every skill's version rises by one and the standing version pins move with them; five skills at the store's byte budget carry the step by tightened wording, their directives unchanged.

- The signal page is served its standing state, not the whole journal (issue #1260, from the Author's question of 2026-12-18: "Why do you need all of the events?"). The journal's host now runs the page's own fold — the same lifecycle matching, GPU aliasing, desk naming and open set, ported into the signal package as `statefold` — and `GET /state` serves its output as one compact record: the standing items, workers, desks and GPU channel, the triggers' latest records, the movement figures' counts, and the monitors' default series. On the Postgres backend — the deployment's — the state is computed at the journal itself, as an SQL view (the Author, 2026-12-18: "You should have an SQL view that gets everything it needs as the first call."): the `signal_state` view and its functions (`gameright.signal.stateview`, versioned with the package and applied when a Postgres journal opens) return the standing state whole in one statement, and the endpoint serves the view's rows as its first call, so on refresh the page stands complete from that call; the fold remains the parity fixture's judge and the serving form on the local backends, and a second fixture holds the view's record and the fold's record to the same output on the same corpus, field by field. Worker identity in the view is canonical (issue #1282): a seat's records join on the shortest prefix-related id standing in the window, so the short form its desk's emissions carry and the full UUID the reader observes are one worker, and a finished landing on either form dissolves the seat. The page's first answer is that record, sized by the subjects standing in the window rather than the window's events (on the live window's shape, a first answer in the hundreds-of-KB class against the whole-window answer's ten-plus MB); the scene paints complete from it with no backfill. The monitors default to the last 10 minutes (41 computed points at 15-second spacing); expansion reaches the standing 24-hour window on demand as 97 computed points, and the scrub's exact read is a host point query — points and counts, never events. Staying current costs a patch: the subjects whose standing record changed since the reader's cursor, the removals, the fresh aggregates, and the transient movements themselves, on the standing long-poll wake; a cursor the host cannot honor is answered with a fresh record under `reset`. A parity fixture stands in the suites holding the host fold and the page's event fold to the same output on the same corpus, view by view, so a divergence fails loudly. The legacy whole-feed life remains as the page's read of an endpoint that does not yet serve the state form, in Batch A's staged/delta form; the state life takes effect on the live page when the deployment next upgrades onto a release carrying this build.

### Changed

- The signal door field resolves from the carried map (issue #1229, re-deriving #1157's supply). A worker's door is now a door of design/routes.yaml — the door the work's address resolves to — where the field first carried the dispatch batch's own name, a free-text substitute bound to nothing in the map. The dispatcher still states the door on the lifecycle emissions, as the door's name or as the door.job address the work was dispatched under, and the dispatch/finish wrapper resolves the statement against the standing tree's map before it rides the record: a statement that resolves carries the door alone, in the map's own spelling, its job half checked against the jobs the door declares; a statement a standing map does not declare is refused in plain words and nothing is written; where no map stands, the emission lands carrying no door and the act's own lines state why. The envelope guards the name's form only and carries the resolved door verbatim; the journal and the page are untouched, and the page groups by the resolved doors the supply now carries.

- Landing cure for the 0.3.6 release (issue #1255): the skills build's entry (issue #1226, PR #1267) merged to main minutes before the release PR and stood pending when the release shipped, though its build stands inside the shipped tree — the main push audit read the release as leaving an entry pending (GR #1273). The reconciliation, stated here as the release's record: the entry stands pooled and is carried under the next line, to be consumed by the next release's assembly — the pool's own route for an entry in its state, the shipped section not edited after the fact and no duplicate entry filed. Its build's shipment inside 0.3.6 stands recorded on the release's face.

- The roadmap is re-cut to the current programme (issue #1277). Read against the board's live open set, the roadmap cited only 4 of its 37 open issues: the course-correction's GameRight carries, the signal family's later filings, and the clearance standing before the Grok Build handover all stood absent. The re-cut adds them under their bodies — a new pillar, P6: The ground-up reassessment, for the correction's carries (its landed lines among them); the signal family's open work under P5's groups; the handover and its benchmark family under P4; and the standing harness work under P1 — and settles the shadow-run line to its truth: the run was removed on the Author's order, its bars retired unmet, so the item stands done with its `ahead:` mark cleared and its want stating the removal. Stored statuses were brought along with the render, so the source stores the states the surfaces carry.

- This release takes the version 0.3.7 by declaration. The pool
  carries minor bumps, and the pooled derivation from them would
  name 0.4.0 — but 0.4.0 is reserved: it is the version the Grok
  Build handover carries, cut only when everything stands cleared
  and verified. The minor bumps are not taken by this cut; they
  are deferred to the line they belong to, and their changes
  release here under 0.3.7. Releases increment freely inside the
  0.3.x line until the handover.

### Fixed

- Landing cure for the render-idempotence fix (PR #1268, issue #1257): the regenerated surfaces — the registry's catalog and tool list, and the showcase site — re-rendered on the merged tree and carried in the auto-render's landing-cure PR #1261, with this entry supplied by hand in the cure's own commit, as the cure-PR form requires. The surfaces stand confirmed as the tree's fixed point: byte-identical to an independent regeneration of the same tree under the cured render machinery, and the roadmap surfaces and baselines the cure first carried stand banked on main by the 0.3.6 release's own landing.

- The status packet's roadmap summary reader learns the roadmap schema's own `ahead:` field (issue #1276): the reader's accepted item fields refused any roadmap carrying a stated-state mark — five stand in this repo's roadmap — so the packet returned no roadmap read at all and the report fell back to a carried figure, unread. The reader now accepts the field and honors it in the derivation, as the roadmap tooling does (#757): a cited item whose stored status stands ahead of the board's derivation on its `ahead:` stated evidence keeps its stored status, named in the derivation entry's `ahead` list and in the summary line's clause, in the doc reader's own words; a stored `done` is never settled by the evidence over an open cited issue. The reader's remaining field sets were audited against the schema in the same act — the item set was the only gap — and the mirror is now pinned where it can fail loudly: gameright-doc's packet-parity suite asserts the reader's field sets equal the schema's own and runs stated-state fixtures through both readers, so the next field the schema gains breaks a test instead of a packet read. A field the schema does not carry still refuses, in plain words.

## [0.3.6] - 2026-12-19

### Added

- `gameright signal capture-review` (issue #1238): the signaling page's review captures stand as one command instead of a hand-written script per seat per occasion. One run photographs the page's named views — the scene at its three depths, a worker's flyout, the panel standing, every census trigger's card, the panel expanded — at the Author's screen target (720x1600 device px), and files them as one set under the review folder, each capture stamped with the build it is of and a manifest naming what the set holds. The set discipline is the media group's build review set's, adopted: staged beside its folder and swapped in whole only when complete, so a failed run leaves the last good set untouched, and a sha stamp is verified against the tree that bears it. The engine waits on the page's own standing signals rather than network idle — the settle the generic capture step's budget timed out on — and drives headless Chromium through Playwright, an optional extra of the signal package (`capture`) declared in its deps.toml; without it the command refuses in plain words and every other signal command is unaffected.

- The board-state reconciler's checks extend to grouping (issue #1181): the board read now carries each open issue's milestone and parent (the sub-issues read, in the blocked-by read's form), and the flag set gains two forms beside the standing kinds. `grouping-no-milestone` flags an issue standing in a family — a sub-issue of an open umbrella, an umbrella itself, or a carrier of the board's grouping labels (the `task:` family on this board, the `row:` family on DepthDriver) — while carrying no milestone; `grouping-no-task` flags a family member carrying its milestone but no grouping label where its family carries grouping. The umbrella itself stands exempt from the second form (it is the family); the grouping judgment shares the untriaged-filing grace window; parentage is claimed only on a read that stands. The new kinds fire through the flag emission (#1183) as `triage.flagged` episodes in the same latch discipline, their evidence — the issue's labels, milestone, and parent as read — committed in the event's source hash, and they stand in the triggers view's census (#1173) as named trigger sources. The reconciler flags the bare family; it does not assign its grouping.

- The map carries its job half (issue #1201, the course-correction plan's steps 2, 4 and 5). `design/routes.yaml` stands filled: every door carries `jobs:` — 103 jobs across 24 doors, each naming a real part of its door's system and the doc that carries that part (the door's own manual, or the standing part-manual where the tree keeps that part as its own file), so `door.job` resolves in the tools that read the map: `gameright look route --job status.watch` prints the watcher's card, where yesterday every door's card read job (none). Two doors state `jobs: {}` with their reason at their entries — adding-a-command (one procedure, taken whole) and conventions (one body of standing rules, read whole) — rather than inventing parts. The five standing maintenance sweeps (size-sweep, extract, relocate, docs-sweep, warnscan) stand in the map as the `worker_jobs` section, named by their function, each naming its charter doc; the doors header's deferral to that table is rewritten to state the carried form. The map stands current: the eight undoored manuals in `docs/` are dispositioned — closing-checks under the setup door, watch and sweep under the status door, the keyer's two constants records under the img door, skills and agent-routes given doors of their own — and credits.md stands named in the doors header as the one page in `docs/` that is not a manual: a human page, kin to the README.

- The signaling page re-founded (issue #1207): the interim
  card page is replaced by the page the re-derived plan
  (§6) specifies, built animations-off first — the
  animations-off state is the working state (§6.7), and
  the page loads stilled. The resting state (§6.1) stands
  empty until the deployment's first signal earns the
  Orchestrator's presence. The monitors (§6.2) are three —
  Users, Desks, Workers — each a widget in the monitor bar
  and a bordered monitor in the panel the widgets open:
  the widgets are the controls, the selected monitor's
  colour themes the panel, tapping the selected monitor
  expands it to fill the panel with its chart labelled, a
  thumb-drag on the expanded chart scrubs time with a
  tooltip telling the value at that time, and Back unwinds
  the stages in order, collapsing the panel into the
  selected monitor's widget, which becomes the resting
  bar's identity. The counters are the open set only. The
  list sections the interim page carried (the moves diary,
  the current-work list, Waiting, Landed) are retired
  whole: movement is shown in the scene (§6.3), waiting
  work stands on its desk's face and at the Orchestrator's
  place, lines travel with their workers, and current work
  is read in the nodes' flyouts. Every control stands
  under the form rule (§6.5): a button names its act,
  state shows in the control's own form, and the
  animations setting lives in a settings surface as a
  switch. The triggers view's place stands last among the
  panel's sections (§6.6), carried unbuilt for its own act
  (#1173) — no placeholder stands on the page for it. The
  fit is measured at the Author's target — 720x1600 device
  pixels at DPR 2, a 360x800 CSS viewport — and holds in
  both states of the panel (§6.10): the panel's form and
  the scene's fit are one surface, the scene's box measured
  whole. The dock specimen of #1196 passes on this page:
  every control stands inside the phone's width.

- The board-state reconciler's flags are signals now (issue
  #1183): under `gameright signal board-reconcile --apply` with
  a journal named (--deployment or --journal), every flag the
  run raises is written into the signal journal as a
  `triage.flagged` event at the moment it is raised — the
  flag's kind, the board, the issue, and the evidence carried
  whole — and routed to the board's owning desk and the
  orchestrator through the deployment's inbox of record, the
  interim route until the board-event router (#1172) succeeds
  it. A standing flag fires once per episode and stands
  latched silent until it clears and recurs, in the staffing
  signal's latch discipline through the sustained-condition
  primitive, under a latch record persisted beside the
  journal. The owning desk is denominated per board by a
  record the run reads (--desks, or the deployment's
  board_desks); a board no record denominates still journals
  its flags, routes them to the orchestrator alone, and is
  named desk-unnamed by the run — a desk is never guessed.
  Emission is an act of the apply run alone: a report run
  raises nothing anywhere, and an apply run without a journal
  named behaves exactly as before. The flag kinds carried at
  landing are the reconciler's standing set (#1140's);
  the grouping flags of #1181 join the emitters when that
  build lands.

- The changelog entry requirement is a per-repo choice now
  (issue #1216): a declaration file of its own in the changelog
  folder, `changelog/entries`, in the mode declaration's grammar —
  `entries: on` keeps the standing refusal (a change set without
  its entry is refused), `entries: off` records a tree whose
  changes carry no entries, and the change check reads the
  declaration at run time and idles its entry requirement there.
  No file stands on, so every existing tree keeps today's
  behavior; a malformed declaration is a problem, never a silent
  fall back. The toggle governs the entry requirement only — a
  release and a pool assignment judge as themselves in either
  state. And the release check names held entries (issue #1212):
  under a named release — a `reset:` at or above the standing
  base, the form a releaser-named version takes — a leftover
  entry carrying `ship: no` is held, excluded from the
  no-pending rule and named as held in the release's read, while
  an unshipped `ship: yes` leftover still blocks. The partition
  is scoped to that branch: a derived release judges `ship: no`
  leftovers as it always has, and a restart that redraws the
  version line still consumes the whole pool.

- The signal page's triggers view (issue #1173) stands in
  its §6.6 place, last among the panel's sections: every
  named trigger in the signaling chain — the three repo
  webhooks, the queue, runtime and activity pollers, the
  script reader, the safety pass, the staffing runner,
  the emit route, the board reconciler, the warden, the
  boot recovery, and the named rows whose engines land
  with their own builds — with its last firing, its
  cadence, and its state, folded from the journal as it
  stands. A trigger's firing is a `trigger.fired` journal
  event, failures and refusals included; the webhook
  intake journals its own receipts for refused and
  no-event deliveries, latched so a flood of refusals
  reads as one standing refusal. A trigger with no
  firing yet reads as never fired, not as absent. The
  census stands in docs/signal.md.

### Changed

- The auto-render's delivery no longer pushes workflow files (issue #1185, re-derived on the issue's face after the Author's challenge to the App-identity route). A push that creates or updates a file under `.github/workflows/` is refused (GH013) unless the pushing identity holds the workflows right, and the job's own token can never hold it — so the run's commit now excludes the workflow files on both delivery forms, a render carrying them lands everything else and names the held files in its output and in the landing-cure pull request's body, and the workflow files move by seat-carried regeneration pull requests, the form every consumer tree's workflow files already arrived by. A push that still meets the refusal fails under its own named class, `push-refused-workflows`, beside the protection refusal, with the seat route named as the cure. The generated auto-render workflow's header and the setup docs denominate the route.

- The Pages (showcase) workflow fires on push to main (issue #1244). Merging a page change now takes the site live with no hand dispatch in between; workflow_dispatch stands as the manual fallback. The deploy's form is unchanged — it still regenerates the site from the checked-out tree and verifies the regeneration before upload — and the workflow's header states the new trigger form in place of the manual-only one it carried since the site's origin setup.

- The growth checks' failure texts no longer prescribe the cure (issue #1243). The size ratchet behind docs-size, file-cap and script-cap closed its reports by handing the reader the re-save command as the red's remedy — a text that teaches curing growth after a red, and whose bare form the never-up discipline would itself refuse. Both report shapes (the standing form's three closings and the change form's three) now state the red as the change's defect — growth standing undeclared in the change — and name the same-act accommodation as the build's step: the declaration made in the act that causes the growth, in the same commits, with the growth checks re-run against current main before the change is pushed. The prove manual's ratchet passages are reworded to match, and the ratchet module's own header no longer calls the re-save the failure's remedy.

- The releaser names the version (issue #1192, the Author's ruling: "Simplify it — the releaser names the version; the fragments only feed the changelog."). `doc changelog assemble` now takes the version as a required named input (`--version M.m.p`) and assembles the release under exactly that name — no name, no assembly — and the release check judges a release by its stated name's internal consistency (the heading and the package stamps agree, the name is new to the record, a `reset:` declaration among the consumed entries agrees with it), never by the pool's arithmetic. The entry files only feed the changelog: their bumps no longer sum into any version decision. The pool's arithmetic stands in one place, as advice — `doc changelog next` prints the suggested next version, labelled as advice that names nothing and gates nothing, and an assemble whose name departs from the suggestion states the suggestion on its face as advice while the release stands as named. Numbering takes the demo's shape: a human line of patches and minor steps, named as they come, the one big step chosen when the thing changes state. The changelog scheme's docs, the publishing procedure, and the starter's laid-down texts state the named form.

- The signaling page's data path is staged and delta-driven (issues #1223 and #1222, Batch A). The feed endpoint serves each event's journal sequence and the head sequence in its envelope, and gains three staged forms: the newest slice (`?limit=`), backfill stages below a sequence (`?before_seq=&limit=`), and the delta after a cursor (`?from_seq=`), whose `&wait=` form returns the moment the endpoint's next append lands — the notification waking the gather. The page paints from the first slice, backfills the window behind the paint, and from then on applies only the events since its cursor; against an endpoint that does not yet serve the sequence it falls back to the whole-feed read, whole. The page's worker derivations are cured in the same act: a worker's lifecycle closes across the journal's started/finished forms, a duplicate started no longer restarts its at-work clock, the card's movement reads the worker's own record, internal turn-states never stand as a worker's current act, and a brief's scaffolding never stands as a worker's name — on the page's face, and in the script reader's label derivation upstream.

- The starter carries the whole map (issue #1232, the course-correction plan's step 3). `gameright setup starter`'s routes skeleton is written in the carried form: every door states its jobs — the two frame doors the skeleton lays down state theirs empty with the reason at the entry (the overview is one body, read whole, its questions answered in place; the topic door is a frame whose jobs are the owner's to name as the design takes shape), under a doors header stating the law a job answers to (a job names a part of the door's system and the doc that carries that part; `door.job` is the address the tools resolve) — and the standing jobs stand in the skeleton's `worker_jobs` section when their charter is laid down with the run: a run declaring the cloud route writes the five standing jobs (size-sweep, extract, relocate, docs-sweep, warnscan), each naming `protocol/refactorer.md`, rendered from the same job table the constitution's own tables render from, so the map and the charter cannot disagree. A run with no cloud route lays no constitution down, so the section states its reason at its entry instead of standing silently empty, and declares no doc the tree does not carry. The starter's charter text states the same form, and the adoption docs are corrected to it: `docs/adopting.md`'s routing examples carry jobs and the address, its starter passage states the skeleton's jobs form, and its constitution clause names the cloud route's lay-down rather than the unconditional core; `docs/routes.md` names the address where it names the file.

- The signaling page's scene now carries the triggers as points in its graph (issue #1233, in the Author's form: "Like... More points in the graph."). A triggers branch stands off the root in the GPU lane's own form — a head point and one point per censused trigger from #1173's census, chained down the branch's column — integrated into the main area, present without opening the panel. Each point's state is folded from the journal by the same state function the panel's triggers view uses, read in the scene's language: firing filled in the working green, latched in the branch's hue, quiet a hollow ring in the branch's hue, stale a hollow amber ring, refused and failed in the defect red, never fired a hollow grey ring; a point's name stands beneath it and a tap opens its flyout with its last firing and cadence. The panel's triggers section stands untouched as the detail view.

- The watch-reconcile workflow's published-build install
  carries no version literal (issue #1194): a run resolves
  the latest published build at run time — by the registry's
  version metadata, compared against the cached
  environment's recorded version — installs only when the
  two differ, and records the build it ran in its own
  output. No step of a release bumps an install literal
  again.

- The signaling page cured on the Author's witness findings
  (issue #1219): the collapsed monitors show the monitors
  themselves — each its name over its own small trace, in
  its own colour — never their counters, and the three
  monitors stand in ONE widget in the bar, the counters
  housed in the panel the widget opens. A settings button
  with a gear icon stands in the same row and houses the
  animations and depth settings. The bottom UI is exactly
  one row, and the graph key stands in the scene, not the
  bar. The desks are horizontally oriented — spread in a
  row, not forced into one vertical alignment — each desk's
  workers arranged under it by the stacking law over the
  whole banded sequence. Workers are wired to their desks:
  each worker's link runs to its own desk, never to the
  worker the layout chained it behind. The header is a
  tiny, tappable status indicator in the top right of the
  screen, its dot carrying the feed's state, its card
  stating the state in words. And the fit uses the screen:
  the scene scales to fill its area in either direction and
  anchors at the top, the Orchestrator standing at the top
  of the page. A tap on the selected monitor's cell in the
  bottom strip is Back — one act with two surfaces,
  unwinding the panel one stage, never re-toggling the
  monitor. The issue/PR tiles stand in the panel as their
  own section — "The work in hand", after the figures and
  before the triggers slot — one tile per standing worker
  carrying its item's number and title and its head PR's
  state in the node's own mark form; a tap on a tile opens
  the worker's flyout, the detail reachable without
  returning to the scene.

- This release takes the version 0.3.6 by declaration. The pool
  carries minor bumps, and the pooled derivation from them would
  name 0.4.0 — but 0.4.0 is reserved: it is the version the Grok
  Build handover carries, cut only when everything stands cleared
  and verified. The minor bumps are not taken by this cut; they
  are deferred to the line they belong to, and their changes
  release here under 0.3.6. Releases increment freely inside the
  0.3.x line until the handover.

- The regenerated surfaces the auto-render committed for the
  day's landings stand current: the signaling page's committed
  copy now carries the witness cure (issue #1219) as merged —
  the monitors shown in one widget, the gear in the one-row
  bar, the status indicator, the work-in-hand tiles — with
  the triggers view (issue #1173) composed into the same page;
  the roadmap render, the README and badge, the docs catalog
  and the site pages refreshed from their sources in the
  same act.

- The signaling page's trigger points state their routing (issue #1246). Each censused trigger's routing fact — where its firing actually goes, read from the system's live consumers in the routing census on issue #1233's face — now stands on its census row in docs/signal.md and in the page's own census table: a point's label names its routing beside its state (delivered to a named consumer, acted on where it fires, journaled only, cannot fire, or still being built), and its panel card and its flyout state the routing in plain words, so a firing that reaches no consumer reads as one at a glance. The board-event router's rows state the standing fact — the router is in flight as issue #1172 builds — and the router timers read cannot-fire, their standing process being issue #1204's cure. No delivery is built here; the page tells the truth about each one.

- The signaling page's GPU lane points carry issue labels like the rest of the graph, and its info cards are lightened (issues #1241 and #1242, Batch C). A lane point's tag is the issue number the job's own queue record states — the record's declared issue field, carried through the queue adapter's refs and the page's fold — standing beside the point in the workers' form and place; a job whose record states no issue stands with an empty tag, and its flyout states the case in words rather than a number being taken from the job's title. The flyout card takes the page's light card measures (the travelling line's card): narrower, tighter, a 3px coloured edge and the lighter shadow, its type stepped down with it; its head wraps, so the state word is never clipped at the card's edge; the role word leaves the head; and a worker card shows a text once where its current activity merely restates its viewer line — the "Now:" line stands when it says something the line does not.

### Fixed

- The change judgement no longer taxes a claim for the base's own movement (issue #1243). Judged against a moving ref (this tree declares change-base: origin/main for docs-size, file-cap and script-cap), a claim covered only where its raise records chained from the base entry's value as it stood when the check ran — so a sibling landing's banked raise broke an honest claim's chain, and the append-only leg taxed the claim for records the base gained after the claim was written: a red the PR did not cause. The judgement is now scoped to the change's own moves: a claim's added records cover where they chain continuously from any waypoint of the entry's own recorded history to the claimed value, and the append-only leg judges the claim against the records that stood at the merge base of the change and the ref — a record that stood there and is missing from the claim remains the pardon problem, and where no merge base can be read the strict rule stands. The standing base check is untouched, and the landing derivation still re-derives the baseline from the landed tree against the union of claims.

- The re-founded page's figures row at phone width (issue
  #1207, the landing's own capture read): the five movement
  figures stood in one row at the panel's width, and each
  figure's label — its name and its window — wrapped into a
  five-line column that swelled the panel. The row now
  wraps, five tiles at a third of the panel each, so a
  label stands in two lines at most and the panel keeps
  its form at the Author's target.

- Landing cure for the map landing (PR #1237, issue #1201): the regenerated showcase surfaces under `site/` re-rendered on the merged tree — the registry hash and the changelog command's help text as the current definitions state them — carried in the auto-render's landing-cure PR #1240, with this entry supplied by hand in the cure's own commit, as the cure-PR form requires.

- The auto-render's two passes now stand on one board (issue #1257). The roadmap render derives its items' states from the live board, so the run's second pass — rendering minutes after the first — read a different board whenever an issue changed state in between, moved the surfaces the first pass had settled (README.md, ROADMAP.md, design/docs-baseline.json, roadmap-badge.json), and the run failed render-not-idempotent on the board's movement rather than the render's. The render gains a board snapshot: `--board-records-out <file>` writes the records one live read took (the repo, and each issue's state, labels, title and milestone) as JSON, and `--board-records <file>` derives from that snapshot instead of the live board — a cited issue the snapshot carries no record for degrades the derivation by name, like a partial live read. The auto-render captures the snapshot on its first pass and renders its second against it, so the idempotence proof compares two renders of the same input; a board that moves mid-run is the next run's news.

## [0.3.5] - 2026-12-18

### Added

- The activity poller (issue #1169): the app screen's text
  joins the signaling board's workers. A poll of the
  runtime's activity records, on a stated five-minute
  cadence, carries each standing worker's newest action
  title into the journal as a worker screen event, and the
  board's pop-up supply takes that text up where it stands
  fresh — within fifteen minutes of the page's render
  clock — in the place of its fallback supplies, never in
  the place of a worker's authored line. The worker's
  flyout carries the screen text as its own line beside
  the authored line and the journal's activity, and stale
  screen text ages out rather than standing as current.
  The carriage and its terms stand stated in the
  signal design document.

- gameright-signal gains the board-state reconciler (issue
  #1140): `gameright signal board-reconcile` reads the named
  repos' boards — the open set's labels, faces, and native
  blocked-by links — and computes the reconcile set and the flag
  set, so triage state is maintained by a mechanism instead of
  decaying between audits. The reconcile set is the mechanically
  certain case: a `blocked` label whose native blockers have all
  closed and whose face names no other bar, in the bar-reading
  the module states. The flag set is the judgment residue:
  a `blocked` label with no link and no bar named, a spent link
  whose face's stated bar has moved on, and a filing carrying no
  triage state past a 24-hour grace window. Computing and
  applying are separate acts — without `--apply` the run only
  reports; under `--apply` the discharged labels are removed
  with the act recorded on each face, and the flags are posted,
  each carrying a fingerprint of the state it was computed from
  so a re-run never re-posts a standing flag. The wake sources
  (a cadence, issue-close events) are the deployment's concern;
  the core is a pure function of the board read.

- The consolidated credits (docs/credits.md) gain the prior art
  of the 2026-12-17 novelty audits: every project the audits
  studied and the gap analysis deduced from, thanked in the one
  credits surface — Ruler, rulesync, creed, Cursor rules, Agent
  Skills, SkillsBench, Beads, Symphony, projen, Copier,
  mcp-plugin-gateway, FastMCP, RTK/context-mode, Aider's repo
  map, Serena, the repo packers, the PHPStan/Psalm baselines,
  Test Impact Analysis, trufflehog/gitleaks, BFG/filter-repo,
  woke/alex/Vale, Godot-MCP, gdtoolkit, GUT/gdUnit4, visual
  regression, ffmpeg chromakey, sfxr/jsfxr/ZzFX, itch butler,
  Easy Ship, and Claude Code plugins (issue #1006). The wiki's
  Credits page is a pointer to this file, on the Author's
  single-source-of-truth ruling.

- The signaling board gains its current-work view and its
  movement figures (issue #1081, the Author's direction:
  "There's no way to view what's currently being worked on.
  That should fit in those panels as well... Along with
  other things like issues per hour/prs per hour. Things
  like that.").

  The current-work view stands with the board's panels,
  first among them — directly under the tree, above Waiting
  and Landed in the last hour. It lists each open worker's
  work in its plain line: the worker's own viewer line
  where one stands, else the reference its record carries,
  else the face's plain fallback — each entry naming its
  worker's desk and phase. The open set is the whole list:
  a finished worker dissolved into the work it did and
  stands nowhere in the view, as nowhere on the board.

  The movement figures stand in the bottom strip as their
  own row of monitors: rates the journal states from its
  own events and nothing else — issues opened, PRs opened,
  PRs merged (landings), workers started, workers finished,
  per hour. The window is stated, never silently
  chosen: the figures read the last hour, or, when the hour
  holds no counted movement at all, the last day for the
  whole row together, every figure's label naming its
  window; a rate over the day is the day's count divided by
  its hours, stated to one decimal where it is not whole.
  An empty journal states no figures at all. The
  stated form stands in docs/signal.md. Neither surface
  adds an emission or a field — both are reads of the
  journal as it stands.

- Declared MCP providers (issue #998): a toolset may declare an MCP
  server as one of its command providers in its bundled
  data/mcp-providers.toml (endpoint and transport in the declaration).
  The new `doc mcp-providers` command lists the declarations,
  enumerates a declared server's tools into the registry's record
  (the declaration file's machine-kept tail — name, access class,
  schema fingerprint, derived arguments; a tool whose schema does
  not map is recorded refused, with its reason), and checks the
  record against the server's live tool list, naming every drift.
  Stated tools stand in the registry as ordinary commands:
  calls route to the declared server and return under the output
  contract, with the recorded access class governing the MCP
  server's read-only posture. A provider that cannot be reached, a
  tool no longer served, and a schema changed since declaration
  each refuse in named states; a server no toolset declares is
  refused by name on every act — federation by registration,
  extended to MCP servers that register.

- The fit suite gains the dock-width specimen
  (issue #1196): the signaling board's dock asserted
  at the Author's screen target — 720x1600 device
  pixels, rendered at a device pixel ratio of 2, a
  360x800 CSS viewport, captures at device pixels and
  layout measured in CSS pixels. The control bar's
  five controls carry a min-content floor of 442 CSS
  px against that 360 CSS px viewport — the Monitors
  toggle's right edge off the phone's right edge —
  and the specimen asserts the dock's own width, the
  page's width, and every control's box inside the
  viewport, in both states of the tiles' subpanel.
  It stands as the re-founded page build's
  requirement: the interim page fails it by the
  recorded measurement wherever a browser stands,
  and the bar form that met it in the seat stands
  named on the issue's face as the rebuild's
  input.

- The board draws the door/job groupings (issue #1162). A
  desk's workers stand banded by their standing door — the
  dispatch batch its desk stated on the worker's lifecycle
  emissions (the `door` field, issue #1157) — a labelled
  sub-band per door in the desk's own column, its workers
  under their line, the door's name in plain words as the
  dispatching desk stated it. The composition is
  stated in docs/signal.md: door first (a door's place
  derives from its earliest standing worker's standing
  order, its name breaking a tie), the GUIP phase distance
  within the door's band, the slots ordering within a
  phase, and workers carrying no door ungrouped after the
  named doors. A worker's standing door is the door stated
  on its open lifecycle — the newest statement standing,
  in the phase field's own form; there is no derived door.
  Grouping is per desk: two desks may carry doors of the
  same name, and each desk's band is its own. The band's
  label stands in layout room of its own at the band's
  head and thins with the desk face lines in the fit's
  order, while the banding itself stands at every scale;
  a grouped worker's flyout names its door.

  This is the step the door/job step stated on
  #1080's landing record: the journal carried no door, so
  the board drew no groupings rather than inventing them,
  and the supply (#1157) cured the gap. One standing is
  named plainly: live workers carry doors only after the
  deployment's package upgrade in the release flow
  (#1139), so until then the live columns stand ungrouped
  and the groupings stand proven on specimens — the fit
  suite's real-browser specimens over journals carrying
  doors, unweakened and green whole.

- Workers carry their door (issue #1157). The signal envelope
  gains an optional `door` field — the dispatch batch the
  work belongs to, the batch's own name as the dispatching
  desk states it — stated by the dispatcher on the worker's
  lifecycle emissions: the dispatch/finish wrapper takes
  `--door` on both acts, the runtime adapter carries it from
  the worker record into the event, and the publish endpoint
  serves it where one stands. A door name is plain words
  under a stated grammar — at most 120 characters, a single
  line, no control or format characters — and a name outside
  it is refused in plain words rather than carried. The
  field is additive: an emission without one is complete as
  it stands, nothing infers a batch a desk did not name, and
  a door-less event canonicalizes exactly as before, so
  standing journals verify byte-identically.

  This is the supply the door/job step stated on
  #1080's landing record: the journal carried no door, so the
  board drew no door/job groupings rather than inventing
  them. The stated form stands in docs/signal.md in its
  standing form — the script reader's derivation at the
  spawn join (a `Door:` line in the brief's opening block,
  under the label derivations' safety screen) and the two
  standings named beside it: the live deployment's carry
  rides its package upgrade in the release flow (#1139), as
  the phase field's carry does, and the board's grouping
  build stages against this supply as its own step.

- The tree's engine is a declared fact (issue #949, from the
  scenario census on #945): `gameright setup starter
  --engine <engine>` records it in SETUP_NOTES.md as a
  machine-kept block between the gameright-engine markers —
  godot, other, or none — beside the scenario block and in
  the platform fact's form (enginefact.py). The surfaces
  whose behaviour differs by engine read the fact back
  through enginefact.tree_engine — the recorded fact when
  one stands, the tree-content detection (a project.godot
  at the root) when none does, so a tree with no engine
  block behaves exactly as before. The Godot surfaces'
  no-project refusals (the shot preflight, the godot
  gates) now name a declared engine as their reason, and
  name the disagreement when a tree declares godot with
  no project.godot standing. A block naming no stated
  engine refuses in plain words at every reader.
  docs/setup.md states the fact beside the scenario
  profiles.

- `gameright status figures-check` joins the status check
  family (issue #1046): a record-check that verifies a
  filing's claimed counts against the source record files
  they claim about. Given source records, it extracts the
  counts they actually contain — a JSON registry's entry
  counts, per-entry record counts and totals over entries;
  a markdown table's row count and numeric column sums; a
  stated verdict line's labelled count, with a
  headline checked against its own parenthesized
  components — and prints each figure with the file and
  line or key path it came from. With `--claims`, each
  claimed figure is printed beside the extracted one and
  disagreements are flagged (a claim-mismatch, an unmatched
  claim, an ambiguous claim, a headline's self-disagreement,
  a malformed claim line); the check reports counts and
  does not price them. It is standalone and read-only like
  receipts-check and gates-check — no config is loaded, the
  sources are re-read fresh on every run, nothing is
  written — and an unread or figureless source leaves the
  run unverified, never a vacuous pass. The extraction
  grammar and the verdict states are stated in
  docs/status.md.

- The donation surfaces (GameRight's share of the license
  recommendation's §4 set, commissioned 2026-12-17): the repo
  gains `.github/FUNDING.yml` carrying the standard `github:`
  field for ViraXVespa — inert until she enrolls in GitHub
  Sponsors, correct the moment she does, and naming no other
  rail. Every distribution's `[project.urls]` gains the
  matching `Funding` project URL
  (`https://github.com/sponsors/ViraXVespa`), in the same
  uniform form the Homepage / Repository / Issues lines
  already stand in across the metapackage and the nine
  toolset pyprojects, so the funding line is wherever a user
  lands. The URL is metadata only: it changes no behaviour
  and reaches PyPI when the next release stamps.

- `gameright status gate-check` (issue #1043): the
  dispatch-time consultation of the approval-gates
  registry. `gates-check` verifies the registry's shape
  and `dispatch-check` compares a dispatch entry's named
  gates against it; neither answers whether a registered
  gate covers an act that has not named its gates yet.
  gate-check reads the same registry fresh and judges one
  act, stated in stated scope terms (`--term`,
  repeatable), against it: a gate states its scope
  with an optional `**Scope:**` field, terms match exactly
  over their normalized forms, a covering standing gate
  blocks and names its release condition, a released gate
  over the act's ground is named as a fact, and a gate
  whose coverage the terms cannot settle stands in the
  residue — INFO, `state=residue`, neither blocked nor
  cleared — named for a person's call. An act stating no
  terms is refused and an unread registry is unverified,
  never a clearance. The check releases nothing, edits
  nothing, and dispatches nothing itself.

- The godot toolset gains the hygiene kit's other half in the
  deps form (issue #1005): gdformat and gdlint are declared as
  external programs in the toolset's deps.toml, and two thin
  read-only checks stand over them under the output contract —
  `gameright prove format` (every .gd in the tree against
  gdformat's --check reading; a file it would reformat files as
  a finding, a file it cannot parse files as UNREADABLE with
  the parser's complaint) and `gameright prove style`
  (gdlint's findings, each row carrying the file, line, rule
  and the program's words). Nothing is reimplemented in-tree
  and there is no fixing form: reformatting a tree stays the
  author's act, run through gdformat itself. A machine without
  gdtoolkit gets the deps machinery's named state from either
  check — declared, not installed, reported as an INFO —
  never a crash and never a silent pass.

- Workers signal their GUIP phase (issue #1079). The signal
  envelope gains an optional `phase` field — one of gather,
  understand, implement, prove — stated by the worker itself
  on its lifecycle emissions: the dispatch/finish wrapper
  takes `--phase` on both acts, the runtime adapter carries
  it from the worker record into the event, and the publish
  endpoint serves it where one stands. The field is additive:
  an emission without one is complete as it stands, a phase
  outside the four steps is refused in plain words at every
  door, and a phase-less event canonicalizes exactly as
  before, so standing journals verify byte-identically.

  The signaling board reads the phase two ways, named apart:
  a stated phase is the worker's own; where none stands, the
  page derives a coarse read from the standing work — a PR
  in review reads prove, the worker's own movement past its
  start reads implement, a worker that has only started
  reads gather — and the derivation never names understand,
  the step only the worker can state. On the page a worker's
  distance down its desk's column reads its phase (Gather
  nearest the desk, Prove farthest, banded in the layout's
  slot walk), the working breathe quickens and deepens per
  phase and thins to the one standing motion under a deep
  fit, and the worker's flyout names its phase and the kind
  of read it is.

- The heavy-job queue (issue #1083): `tools/heavy-queue.py`
  gives agent seats sharing one CPU a capped local queue for
  heavy runs, in the GPU queue's established shape — submit /
  wait / status, one JSON record per job, wait exit codes
  carrying the job's own outcome. A job carries its class
  (suite, release-check, fingerprint-run, media; an unknown
  class refuses at submit, naming the value); admission is
  strict submission order across doors under a cap stated in
  a settings file in the queue's home (the consumer's own:
  --home, GAMERIGHT_HEAVY_QUEUE_HOME, or ~/.gameright/
  heavy-queue/). The discipline is the toggleable setting
  that file states — enforcement on or off and the cap,
  read at submit and stamped once onto each job's record;
  with enforcement off a job is recorded and runs at once,
  and status states the setting on its face in both
  positions. A settings file that cannot be read, or carries
  insane values, reads UNKNOWN and refuses submits. Jobs run
  detached, each writing its own record, under an on-demand
  runner; a running record whose process is gone is named
  orphaned on its record, never left holding a cap slot
  silently.

- The human-operator voice (issue #950): a route profile gains
  the `operator` fact — `agent` by default, `human` when the
  operator of the profile's share of the tree is a person
  working by hand. A human profile's generated surfaces render
  in operator voice from the same declaration as the agent
  forms: an operator doc (`protocol/operator-<name>.md`, the
  route's steps in second person with the profile's facts as
  the operator's own) in place of the agent setup doc, a router
  row naming the human, operator wording in the profile's
  incorporation frames, the fact recorded in the declaration
  so the drift check judges the operator doc like every other
  generated surface. A shipped `human-operator` example profile
  rides the local route. `gameright doc skills` gains
  `--operator human`: the same skill rendered for a person —
  operator-voice framing, a generated preface on a named print,
  and the defined substitution for phrases that address an
  agent as such ("The agent's part is" becomes "Your part
  is") — on the plain print and the pack print alike. Stored
  skill files are never edited for it, and `--operator agent`
  (the default) prints exactly what the command has always
  printed.

- `gameright status landing-receipt` (issue #1041): the standard landing receipt, assembled from live reads through gh — the PR read, its head's whole check-runs read, one read per issue the PR's record links (a closing keyword beside a reference, or the standalone Refs line), and the head branch's standing — composed with pr-verify's own verdict over the same reads, contested clusters and projection losses named in the verdict's own terms. A PR or a set assembles in one run; every fact traces to a read taken in the run, a fact no read could settle stands named unsettled in the receipt, and a PR whose own read cannot be taken is refused in plain words. The command judges nothing and writes nothing; over MCP it classifies as a read.

- The landing-procedure runner (issue #1039):
  tools/landing-run.py executes the stated landing
  happy path as one script — the pr-verify reads in the
  settled-cluster form, polled until settled, the merge
  made in the merge-commit form on a settled green, and
  the board's own read-back of the landing. In its
  release form it continues: the tag created on the
  merge commit and read back, the Publish workflow
  dispatched on main and watched to its conclusion
  (only a run its own dispatch created counts), every
  distribution the tree declares read back on PyPI at
  the version, the GitHub Release object created on the
  tag, and the merge commit's checks re-read to
  pr-verify's landing verdict. The first check that
  fails stops the run and signals with the evidence it
  read; nothing past that step is moved, and the
  judgment residue stays the desk's.

- The signaling page gains livestream mode (issue #1082):
  off by default, the Author's switch alone, her direction
  carried as events in summary form. The switch stands in the
  bottom strip's dock beside the animations toggle, off on
  every load; it is a viewing control of her own page,
  stated as exactly that and as no kind of access
  control — no other surface turns it on, no event or default
  does. While the mode stands on, the page carries her
  direction in the moves: each direction event stands in its
  own colour and mark, its summary as its line, its meta
  naming who she directed — the desk by the name the house
  record carries, never a raw worker identifier — and at
  what. A direction event stands only where its moment is at
  or after the switch was thrown in that viewing: direction
  recorded while the mode stood off is never retro-shown,
  and with the mode off no direction event and no placeholder
  for one stands anywhere on the page. A fresh direction
  travels to its recipient on the tree as it arrives, under
  the same live gate, in the direction's own mark.

  The event stands stated in the signal envelope as the
  type `principal.directed`: the directed party (the desk in
  `sub_contact`, the worker in `worker`, where the direction
  was aimed at one), the work's reference in `refs`, and the
  summary in the event's `line` — plain language, at most 15
  words, authored by the receiving desk at the act of
  receiving, never raw chat text and never extracted by a
  model. The envelope refuses a direction event naming no
  directed party, carrying no work reference, or carrying no
  authored summary, in plain words at every door. Recording
  is not gated by the mode: a direction is recorded when it
  is received, whether or not any page watches — the journal
  is the house's record, and the switch gates only the
  page's carrying. The routes stand in the shipped form:
  `gameright signal publish` takes the direction's fields
  (--desk, --worker, --issue-ref, beside the standing
  --issue/--pr), and the deriver in
  `gameright.signal.direction` builds the event for any
  ingress — the desk-side emit form and the runtime poller's
  carry stand in the deployment beside the tree, in the
  family's form.

  The stated form stands in docs/signal.md in its standing
  form, with the one standing named beside it: the live
  deployment's carry rides its package upgrade in the
  release flow (#1139), as the phase and door fields' carry
  does — until then the deployment's poller holds each
  directed record, logged, the record standing in its
  emissions file. Direction events fold into no item's
  state: the fold skips them whole, and the page's current-
  work view, waiting set, and movement figures read movement
  alone.

- Native skill placement (issue #947): a route profile gains
  the `skills` fact — the tree-relative directory its agent
  reads skills from natively, the placement form, and
  optionally the route whose forms the placements take. The
  starter renders every bundled skill serving that route
  into the declared directory, one folder per skill holding
  a `SKILL.md` in the agents' shared skill format (name and
  description frontmatter, the title and procedure as the
  body), generated from the one packaged source with a
  provenance comment naming the skill, its version, the
  form taken and the profile. Route variants place as the
  placement route's own form of the skill; a profile whose
  placement takes another route's forms names that route in
  the fact. The shipped examples place skills for
  grok-build (`.grok/skills`), grok-bot (`.agents/skills`)
  and opencode (`.opencode/skills`), and a `claude` example
  profile joins them (`.claude/skills`, its frame at
  `CLAUDE.md`). Placements follow the profile lifecycle:
  only declared profiles receive them, the drift check reads
  a stale or hand-edited placement as drifted and a removed
  profile's placements as leftovers named with their
  profile, and re-running the starter re-lays them like any
  generated surface. Two profiles never share one skills
  directory — the starter refuses the join in plain words.
  `gameright doc skills` stands as the print form.

- Offline is a named posture (issue #948, from the scenario
  census on #945). The degradation already existed per
  surface — the packet's published figure at `unknown`,
  setup install's chain ending at "no source", the board
  gauges at unmeasured — and now the condition behind it is
  detected once and named: reachability.py takes one
  memoised probe per process (PyPI's host, the published
  reads' shared host), and a surface that degrades because
  the probe says unreachable names the posture as the
  shared cause, in shared words — the packet's tool section
  carries `posture: offline` and its sentence names it,
  setup install's no-source verdict names it, and a board
  gauge's unanswered problem names it. A read that fails
  for another reason names no posture. No new degradation
  machinery: the degradations stand as they were, with
  their one cause stated. docs/status.md states the
  posture where the tool section is documented.

- gameright-signal gains the pool-staffing signal (issue #1056):
  `gameright signal staffing` evaluates, per pool declared in the
  record, whether the open worker set folded from the journal
  stands below the pool's standing order while buildable work —
  open, carrying no wait label, unclaimed in the board's own
  grammar — stands unstaffed on the pool's boards. A condition
  that holds past the pool's hold (ten minutes by default) fires
  once per episode: a journal event naming the buildable heads,
  and the router's signal of the same kind to the owning desk and
  the orchestrator. The episode then latches until the condition
  clears. The signal names the gap and the heads; the staffing
  choice stays the desk's judgment. Its episode and latching
  terms are stated in the module so the sustained-condition
  primitive (issue #1045) can adopt them.

- The signal journal gains Postgres as an optional backend (issue
  #1091): the store becomes a setup choice, stated by the
  journal reference itself — a `postgres://` DSN wherever a
  deployment names its journal opens the Postgres store, while
  SQLite stands as the default, unchanged in every particular.
  The Postgres store implements the journal contract whole
  (append-only, idempotent on the dedupe key, the same chain hash,
  so a history verifies identically under either backend) and its
  appends NOTIFY on the journal's channel, so a consumer LISTENs
  through the store's `subscribe()` instead of polling. Setup
  states the choice (`--journal-backend postgres`, the DSN
  from `--journal-dsn` or the GAMERIGHT_JOURNAL_DSN environment
  variable, never printed); the psycopg driver ships as the
  package's optional `postgres` extra. The stated form reads
  both DSN forms — a `postgres://` URI or a keyword conninfo —
  and the setup display mask redacts a password in either form.

- The receipts collector-composer (issue #1038):
  tools/receipts-collect.py mechanizes the desk's
  collecting act — it reads the stored watermark,
  enumerates the board's merges in the gate's own window
  through the same `gh` seam, appends a mechanical entry
  in the standing form for any merge the pending file
  does not name (enumeration first, `PR #NNN (merge
  <sha>)`, the gloss still owed by the landing's seat),
  runs the shipped receipts gate over the file, and on
  its PASS composes the batch text ready to send. A
  board that cannot be read stops the run before
  anything is written; a gate that does not pass
  composes nothing and the verdict stands as the
  finding. `--verify-only` gates the pending file
  exactly as it stands. The send itself, and the
  watermark's move when it lands, stay the agent's.

- The status family gains the dated-entry append,
  `gameright status record-append` (issue #1049): given
  an entry's text and its timestamp, the command
  appends the entry as a dated block to a markdown
  record file and writes or refreshes the entry's line
  in that file's index. An entry is its title under
  the calendar date of its timestamp — that pair is
  its whole identity, derived from the inputs on every
  run, so re-running with the same entry appends
  nothing and says so. The block and index formats
  are configuration (a TOML file stating the
  heading and index-line templates and the index's
  placement — a separate file, INDEX.md by default,
  or a section of the record itself), never code; a
  standing block is never rewritten, a standing index
  line is refreshed in place, and a target whose
  standing form the format cannot match is refused in
  plain words, its bytes untouched. The judgment
  around an entry stays with the agent; the tool
  covers only the mechanics.

- The retirement pair is whole: `sweep retire-act` actuates
  the verdicts `sweep retire-verify` renders (issue #1048).
  For each named directory it gathers the verifier's own
  evidence set, renders the verdict through the same fixed
  table, and hands the verdict — never a bare path — to the
  actuator: a directory the conjunction passes is removed
  recoverably into a trash store in the house convention's
  shape (one entry per act, a recorded trash id, a 30-day
  expiry by default), and `sweep retire-restore` returns an
  entry whole by its id until the expiry. Anything the
  conjunction has not passed stands, held with its reason;
  every act and every hold appends an audit record — what,
  which evidence, which id — to the store's log. Nothing
  is permanently deleted anywhere in the mechanism: expiry
  ends restorability, never the entry.

- The roadmap gains the signaling pillar (issue #1182):
  P5 Signaling stands in design/roadmap.yaml with
  forty-seven items — the signaling family's bodies of
  work, from the core build and the deployment through
  the diagnostic page and its supply to the router, the
  claims and watch machinery, and the shadow run — each
  item citing its issue, so the status flow's roadmap
  read derives the family's state from the board: the
  landed work reads done, the standing work reads
  standing. The render is refreshed: ROADMAP.md and the
  README progress block carry the pillar, and the
  family's issues carry the pillar:P5 label tie.

- The sweep group gains the retirement verifier (issue
  #1047): `gameright sweep retire-verify DIR[,DIR...]`
  gathers a worktree's or working directory's full evidence
  set — git state (clean/dirty, branch, HEAD), whether its
  commits stand in the repo's main, unpushed commits, open
  PRs on its branch through the gh seam, live-process
  references from the platform's process table (or a
  supplied one), and consumer references across the config
  surfaces the caller names — and renders a disposition
  from a fixed table: safe-to-remove, holds-unmerged-work,
  or disqualified with the reason. A directory whose state
  cannot be read is a hold, never a guess. The verifier
  only verifies — it removes nothing; the removal act is
  the actuator's (issue #1048), gated on this table. The
  kernel carries the stated forms the Cutter desk's
  library cleanup proved over several hundred directories
  (word-boundary and path-shaped consumer matching,
  contamination-controlled process reads, unreadable =
  hold), with one stated split: non-git content the
  kernel cannot verify is held, its kind recorded as
  evidence — eligibility over kinds is the actuator
  layer's policy, not evidence.

- gameright-signal is registered in the governance system (issue #1007): its code-map row, its door in design/routes.yaml (over docs/signal.md, joined to the row), its file-cap component with its files stated into the baselines, and its root package-guard test in the form the other eight distributions carry. The landing also closes the routing gap the registration exposed: `gameright doc code-map check` now fails an UNMAPPED script whose folder no row claims — the class the landing sync can never derive, which previously passed as a regeneration note at PR time and stood at INFO at landing, so a whole distribution could land invisible to the map. Unmapped scripts in claimed folders and MISSING findings remain regeneration notes, as issue #734 settled.

- The worker-runtime path ships whole (issue #1018). The runtime
  adapter of record now stands in its own module
  (`gameright.signal.runtimeadapter`, landed from PR #967's
  preserved branch): the reported seam, the emission-log intake,
  and the observed cross-check — the observed finish, the
  catch-up chain, and the vanished worker's heartbeat-missed
  derivation the spine's interim deriver did not carry — and the
  interim in `adapters` retires onto it. A worker record now
  carries its `parent`, and every lifecycle deriver carries it
  into the event's refs, so the delegation tree reads from the
  journal at its true depth. The dispatch/finish wrapper ships
  as a command beside `signal publish`: `gameright signal emit
  started|finished` appends one emission record, in the adapter's
  contract shape, to a deployment's emissions file, carrying the
  worker's own viewer line as part of the act — required on both
  acts, refused over the 15-word limit, never trimmed. And the
  live file-backed runtime source ships as
  `gameright.signal.runtime_source.SessionFilesSource`: the
  runtime's own session files (one folder per agent under a
  configured root) read into worker records — parentage joined
  from the parents' spawn outputs with forked context excluded
  by the invariant stamp, finishes stated from the parents'
  completion handoffs, work labels derived at the join from each
  worker's own brief under the reader's rule (clause cut, the
  credential screen, refused never trimmed), per-file cursors
  (byte offset and high-water seq) as the read's frontier. The
  setup steps now stand the whole runtime path up from the
  package's own routes. The movement suite's runtime leg runs
  against the adapter of record in
  `tests/test_movement_suite_ofrecord.py`, its acceptance shape
  from PR #972's preserved branch. A deployment stands the
  runtime path up from the package alone; the house deployment's
  local forms remain its own until it adopts the shipped ones.

- The signaling journal's §13 settlement gains its confirming
  measurement (GR #969): the harness
  (`tests/measure_s13_settlement.py`) that re-measured the store
  and the publish endpoint's authentication with the adapters'
  real event shapes at a year's stated volume, and the
  README's settlement record corrected and completed by its
  results — the store confirmed on its curve, the JSONL store's
  rejection confirmed, the authentication confirmed as built and
  as attacked, live reads measured against the Author's bar, and
  the hash-chain defect the measurement found (GR #983, cured in
  the serving route's landing) named on the record. The serving
  route the measurement stated has since landed; this entry
  is the measurement's own record, not a behavior change.

- The signal deployment-update script (issue #1040):
  tools/signal-update.py carries the gpu-host
  endpoint's update as one act — the journal verified
  in the endpoint's own terms (`signal tail`'s chain
  line) before anything is touched; the serve task
  stopped and the health port read back silent before
  the reinstall (the standing Windows lesson); the
  deployment tree pulled to origin/main with its head
  read back; core+signal reinstalled into the
  deployment venv with the installed version read back;
  the endpoint restarted under its supervision and its
  health read back; and the journal verified again,
  its count standing at or above the before count. Any
  check that disagrees stops the run and signals with
  the evidence it read; nothing past that step is
  moved, and no rollback is improvised.

- The signaling core stands in the tree (issue #952, under the signaling umbrella): the excludable gameright-signal module — the append-only event journal in its settled SQLite store with the movement envelope, the GitHub adapter of record (webhook-first, polling as reconciliation), the GPU queue adapter, the worker runtime adapter, the router in its notify-only form, the reconciler with the lost-waits census as its standing measurement, the shipped setup surface (the system stands up from the package's own routes alone, proved by a seat that did not write the instructions), and the efficiency instrumentation the later benchmark will read. The journal store and publish-endpoint authentication stand settled by prototype measurement on the issue's face; the store serves live reads to the demo surface from the same endpoint the webhook intake appends to. Core does not depend on the module: an install without it has no signal group.

  The two adapters of record land inside this same change, as their own records declared they would. The GitHub adapter (issue #957, executing the desk's Tranche 2 ruling on #952): `gameright.signal.githubadapter` — webhook-first intake with polling as the reconciliation fallback, conformed to the spine's records and the face's stated vocabulary (the ci.red / ci.green split, the principal's comment as its own event type — `principal.commented`, the role named rather than the person, the principal's identity carried as deployment configuration (`principal_login` / `principal_persons`, no person default) — claim.released, ISO-stamped source keys, a conflicted PR's zero-CI case carried in its refs). The GPU queue adapter (issue #952, Tranche 2): `gameright.signal.queue_adapter` — the queue's movement read as envelope events (job queued / started / finished / failed / repeating, and the two tenant conditions: idle, and busy only with verification while productive work waits), with the desk's file-size ruling executed at its landing: the module split at its joints (read model, live source, poll-differ) as part of the act's conformance tranche.

- The generated site gains the signaling demo (issue #953) under
  `site/signaling/`: a simple Pages surface rendering the
  signaling journal's live movements across DepthDriver,
  WhatDwellsBelow and GameRight — what is moving, where, and what
  is waiting, with waiting rendered apart from moving and every
  shown ref's state resolved live from GitHub at render time. The
  page and its feed are generated by `tools/showcase.py` from the
  journal export of record (`tools/showcase/signaling-journal.jsonl`,
  one event per line in the signaling plan's §3.6 envelope), which
  `tools/signaling_demo_feed.py` builds from live GitHub reads
  until the prototype's own journal (issue #952) exports its
  stream. It is a demo surface, not the plan's §6 overview, which
  stays scrapped.

- The signaling module gains its serving route (GR #986, the §13 settlement's named remainder): a public GET /feed on the publish endpoint answering the read contract — the signaling-journal/1 envelope with served_at stamped at serve time and the last 24 hours of events in occurred_at order, CORS naming the demo's origin — served by the journal's new tail-window read, whose widening tail pages keep the read's cost on the window rather than the journal. The same landing cures GR #983: the SQLite journal's append now re-reads the chain head inside an IMMEDIATE write transaction, so two writer instances on one journal serialize and chain correctly instead of forking the hash chain (the JSONL store already re-derived its head per append; both stores now carry the interleave witness).

- The signaling board gains viewer lines (issue #951, the
  Author's stated form): a line of at most 15 words in plain
  language for an outside viewer, carried on the items the feed
  serves and rendered inline on the item's face on the signaling
  page — visible at first paint, because it is something people
  can watch. The line's first source is its author: the worker
  doing the work writes the line at the moment of movement, as a
  field on the emission it already sends — the envelope's new
  `line` field, carried by `gameright signal publish --line` and
  by the runtime adapter's worker lifecycle. The envelope holds
  the words verbatim and refuses a line over the limit rather
  than trimming it, and its canonical form omits the field when
  no line was authored, so a standing journal's history verifies
  byte-identically. Where no line was authored, the serving
  routes derive one at serve time from the text the event itself
  carries: its markdown heading, else its bold lead, else its
  first sentence, cut at a clause boundary to fit — every word
  the source's own, no model anywhere in the path. The served
  item names the line's provenance beside it (`line_source`:
  `authored` or `extracted`), so a fallback line is never dressed
  up as an authored one; a source that cannot cut clean inside
  the limit — its first clause alone over fifteen words, or no
  boundary to land on — yields no line at all.

- The signaling feed gains a viewer count (issue #951, the
  Author's ask: a live number of people viewing the page). The
  publish endpoint's GET /feed envelope now carries `viewers`:
  the distinct viewer identities that have read the feed inside
  the trailing 60 seconds, the current read included. A static
  page holds no standing connections to count, so the number
  states pollers of the feed inside a minute — an identity
  is the source address the transport forwards (the first
  X-Forwarded-For entry when a proxy set one, else the peer
  address), measured against the live deployment before the
  stated form was written: the Funnel sets the header with the
  source address its ingress saw, and the peer behind it is the
  proxy's own loopback, so everyone behind one forwarded address
  collapses into one identity. The count is computed in process
  beside the handler and only the count is served — identities
  are never recorded or returned. The signaling page renders the
  field as a Viewers monitor in its monitors row, and only when
  the envelope carries it, so a page reading an endpoint that
  does not state the count shows no fabricated audience.

- `gameright status source-check` joins the status check
  family (issue #1042): a read-only check that verifies a
  decision document's checkable factual claims against
  their live sources and reports each claim at its stated
  strength — verified, refuted (with the live read that
  decides it), or unverifiable (with its reason). The
  claims are handed to the check in a claims file, one per
  line in their stated forms: a PyPI package's
  existence and current version, and the family under its
  stem; a domain's registration state read by RDAP (the
  registration read, never a DNS-delegation read spent as
  one); a GitHub handle's existence read from the account
  record itself; a count re-run under the method the
  claim itself states (its roots, globs, and kind), where
  a count naming no method is unverifiable, not wrong;
  and a quotation read at its source file and compared.
  Both type cases are the rename assessment review's: a
  file count of 768 its stated method corrected to 1,515,
  and a .com reported clear on a delegation read that an
  RDAP read showed registered. A line in no stated
  form is a malformed claim, named with its line; a
  claims file that cannot be read, or one carrying no
  claims, leaves the run unverifiable, never a vacuous
  pass. The check judges no argument and repairs
  nothing — its output is a per-claim statement, not
  a verdict on the document. Like figures-check it is
  standalone and read-only: no config is loaded, the
  live sources are re-read fresh on every run (one read
  per source, no retries), and nothing is written. The
  claim grammar and the outcome states are stated
  in docs/status.md.

- The source-control posture (issue #944): one project-level
  setting in the `gameright-scenario` block of SETUP_NOTES.md
  carries `source_control` — `github`, `local-git` or `none`,
  defaulting to `github` — and `read_only`, recorded and
  changed by `gameright setup starter --source-control` /
  `--read-only`. Every governed surface reads it. Under
  `local-git` the GitHub surfaces (the claims, issue and PR
  sweeps and events, the claim, the active and decisions
  checks, the surface sweep, the reconcile act, `setup ci`,
  the roadmap's board actions) stand down by name — a
  plain-words statement of the posture and what it disables,
  never a failure or a fabricated local answer — local
  surfaces keep working, the changelog states why its
  compare links are absent when the origin is not
  github.com, and the status packet's repo pool accepts
  path-only entries whose board-derived sections read
  unmeasured-by-posture. Under `none` the git-purpose
  surfaces stand down by name as well (`look changed`, the
  lint moves, the merge driver, `flow prove`,
  affected-tests, the baselines landing, the changelog
  landing, the auto-render) and git plumbing degrades as it
  does on an unversioned tree. Under `read_only` the acting
  surfaces take their read form or stand down by name, and
  the packet runs as a dry run and says so. The shipped
  instructions move with the setting: the skill-serving
  surfaces head a governed skill (`verify-and-merge`,
  `scope-work-item`, and `write-changelog-entry`'s landing
  step, packs through their members) with the stand-down
  notice under the states that disable its acts. The
  governed-surface census the setting stands on is recorded
  on issue #944.

- The pool-staffing signal gains its standing cadence
  (issue #1164). The signal stood built since #1056 as a
  command nobody ran — its stated form left the cadence to
  "the deployment that runs it", and no deployment ran it.
  The house deployment now carries a supervised staffing
  runner beside its other pollers: one evaluation every five
  minutes, the pools record written from the principal's
  standing orders, a firing's journal event and router
  signals delivered through the deployment's own routes and
  each verified by reading it back. The runner's standing
  form — its placement, its journal mirror, its refusal
  discipline — is stated in docs/signal.md.

- `gameright status populate` and `gameright status generate`:
  the Status Update flow in the Author's two-request form.
  Populate performs the packet read (the report's cross-checks
  riding, from inputs validated first), advances the
  watermarks, and writes the staging file plus one PR report
  file per tracked repo under `status-flow/`; generate
  composes the report from the staging file and the caller's
  machine-readable, per-repo notables file and writes it as a
  file the caller edits and returns verbatim, moving no
  watermark. The composed report follows the composition
  rule: live state in the report, standing history as counts
  (the claims ledger renders composed — collisions named,
  lapsed/released/malformed counted, the enumeration in
  `status claims-check`).

  The stamp rule, as the Author amended it: each repo's
  watermark now advances to the instant its own read
  finished, not the run's start, so consecutive windows tile
  exactly and the since-last-report clock measures from the
  previous read's finish. The status about budget rises by
  the two entries' weight (38 lines / 12288 bytes).

- The sweep family gains its expectation checks (issue #1044):
  `sweep read-back` fetches one published surface — a file, or a
  page by its URL — and diffs it line by line against the intended
  text, reporting every differing line with its number and both
  readings; an exact read-back is the PASS that closes the loop on
  a landed edit. `sweep stale` sweeps named surfaces against a
  declared retired-terms list (one term per line, verbatim, literal
  and case-sensitive in the pattern corpus's discipline) and
  reports every standing occurrence with its surface and line, so
  a retirement takes effect everywhere it is run. Both are
  read-only and share one fetch-compare-report core: an
  unfetchable surface is a named state in the report while the
  rest complete, and empty inputs refuse in plain words before
  any fetch.

- gameright-signal gains the sustained-condition primitive
  (issue #1045): a condition a consumer states — a name, a
  kind, and a hold in seconds — fires once per episode, at the
  first sample where the condition has stood continuously for
  the hold, carrying the deciding sample's evidence whole, and
  then latches until the condition clears. The primitive owns
  only the timing and latching arithmetic over the samples and
  times it is handed; it reads nothing and watches nothing —
  the consumer's cadence calls it, and a firing is a payload
  the caller answers, never an actuation. The pool-staffing
  signal's episode arithmetic, stated in its module for
  this adoption, now delegates to the primitive; its behaviour
  is unchanged.

- The surface sweep gains its shipped credential-shaped
  class (issue #999), in the fenced opt-in form the issue's
  stated form records. A corpus may carry a class line —
  `class	credential-shaped` — enabling the class: an
  authored act recorded where the corpus is recorded,
  exactly as a corpus entry is, and the class is off
  without it. The class carries its own matcher
  (`sweepcred`), fenced from the prose corpus both ways —
  no corpus entry enters its shapes, none of its shapes
  enters the corpus, and the prose matcher stays literal
  and untouched. Its shapes are the established secret
  formats of the prior art: provider key and token
  prefixes, a private key's header line, a JSON web
  token's segments, a keyword-anchored credential
  assignment, and a high-entropy run above 4.5 bits per
  character — a bar hex can never clear, so commit SHAs
  are not leads. Matches file as credential-shaped leads
  under the class's own stated form: a lead for review,
  never a verdict that a secret stands there, never
  excised, never merged into the corpus's findings, and
  masked to the match's head and length so the sweep
  copies no secret-shaped string into its output or log.

- Packs grow typed members (issue #1003): a pack's members
  now carry a type — skill, hook, agent or mcp — each with
  its stated form written in docs/skills.md. The header's
  Hooks, Agents and Mcp lines name the typed members; the
  three typed stores (data/hooks, data/agents,
  data/mcp-servers) hold their declared artefacts;
  registration accounting states every bundled
  artefact as a pack member or a doc-named standalone; and
  a profile's hooks, agents and mcp placement facts lay the
  artefacts down in the folder form each type states.
  Whole-member Disable (Disable: all) reaches every type;
  the step-shaped forms (Route, Disable by step, Replace)
  stay skills-only and refuse in plain words when addressed
  to a typed member. One bundled pack carries the form
  whole: plugin — the install-and-adopt skill, the
  check-before-push hook, the landing-reviewer agent and
  the gameright MCP server, shipped as one unit.

- Prove verdicts carry their door, and the root suite stands
  claimed (issue #1008). Every verdict line in the prove
  umbrella's report — a check's, a case's — now carries the
  owning door the tree's routes state, beside its failure
  classes: the row→door join in design/routes.yaml (a door's
  `systems:` list) read over the check's implementing system
  or the case's covers, stamped at emission, so a report
  routes a verdict from the verdict's own fields instead of
  joining check → package → door by hand. A verdict whose row
  the join does not govern carries no door — never a guessed
  one. And the root suite (the tests at the tree's root) is
  claimed as a suite in the code map's own form: a `root
  suite` row ticking `tests/` in design/code-map.md, standing
  deliberately doorless in design/routes.yaml — the whole
  tree's guard layer, governed by no single door's manual.

- Windows platform support begins (issue #946): the platform
  is now a stated property of the product, held in one
  module (`gameright.core.platformfact`). Detection names
  the running platform (windows / linux / macos); the
  sibling-executable resolution the MCP verify, the watch
  acts and the wheel smoke use names `gameright.exe` on
  Windows instead of a file that does not exist there; and
  a tree's SETUP_NOTES.md gains a machine-kept platform
  block beside the scenario block — recorded by the starter
  at lay-down, and on an existing tree by the starter's
  block-keeping act — which the generated CI's runner
  stated form will read. The module also carries the one
  command-line split every declared-command surface will
  read: POSIX shlex off Windows, the Windows argv grammar
  on it, so a declared command's backslash paths survive.

### Changed

- The auto-render's delivery gains its protection-aware form (issue #1012, decided on the issue's face with the per-repo run evidence): where the default branch is protected, the regenerated commit is delivered as a landing-cure pull request from the standing `autorender/landing-cure` branch instead of dying on the refused push; the direct push stands where the branch allows it, a protection-refused push falls back to the same route, and a cure that cannot stand its pull request fails under the stated name `pr-open-failed`. The generated workflow carries `pull-requests: write` and names the form in its header.

- The benchmark certification of the published 0.3.4 build (issue
  #910, the second pass of the release–benchmark–fix loop) lands
  its rows: 57 pack rows (the three composite fixtures in all arms
  at n=3, and the singles arm) and 42 skills rows (seven
  operations in both arms at n=3), all recorded through the
  standing recorders against gameright 0.3.4 installed from PyPI,
  with the summaries re-rendered. 74 of the pass's 78 run attempts
  stopped under an execution-risk notice that prohibited the
  briefed act itself; each stopped attempt stands on its row,
  graded 0, never re-dispatched. Four runs completed at full
  marks. The pass filed no new defects; the owed rb-1 re-run
  proof did not re-earn, every composite attempt having stopped
  before any work, and stands owed on #910's face.

- The benchmark certification of the published 0.3.4 build (issue
  #910, the third pass of the release–benchmark–fix loop) lands its
  rows: 78 pack rows (the three composite fixtures in all arms at
  n=3, the singles arm, and the in-pass chain off the completed
  gather trees) and 42 skills rows (seven operations in both arms
  at n=3), all recorded through the standing recorders against
  gameright 0.3.4 installed from PyPI, with the summaries
  re-rendered. The pass ran under the desk's recorded review of
  the measurement acts on #910: 96 of 99 attempts completed; three
  stopped on the execution-risk notice's own ask-and-wait terms
  against that review and stand on their rows, never
  re-dispatched. The pass filed no new defects. The rb-1 re-run
  proof owed on #817 re-earned — the raise banked in all nine
  full-flow composites — and the stated add-prove-case cells
  for #925 completed in both skills arms.

- The benchmark procedure gains the rules the coverage audit
  (issue #942, phase 1) found missing, written into the
  procedure texts (benchmarks/README.md and docs/skills.md).
  A certification pass now certifies only if at least 90% of
  its stated attempts stand measured — completed or
  failed on the work, stopped attempts not counted — the bar
  stated from the passes' own record (the 0.3.3 pass
  measured 92.6% of its attempts, the third pass 97.5%, the
  unmeasured second pass 6.7%), and the loop's closing
  conditions count measurement, not only defects. A ground
  truth counts only when its stated end state has been
  reference-run by a hand other than its author's and
  reproduced, or corrected on its face with the evidence —
  the corpus tuning pass's standard (issue #938) made
  standing. The corpora's cell matrices are stated with
  their standing exceptions named (no without-pack control
  under any modified pack configuration; the prove corpus's
  without-skills solo cells empty; four skills operations'
  arm counts unbalanced; the main suite's owed Microverse and
  MCP cells). An operation with no fixture and ground truth
  in custody reads unmeasured in every summary, and the
  skills summary's rendered face now states the custody
  distinction where its coverage and runs sections meet. Each
  summary's header, through its generator, now carries its
  corpus's claim scope — the fabricated-shape corpora's
  figures measure trees like their fixtures; the main suite's
  subjects are real trees — and the pack summary carries the
  standing annotation that the 2026-12-17 (0.3.4) pass's lc-3
  grades rest on a substituted basis, with the full
  annotation standing in benchmarks/README.md and on the
  ground truth's own face. The recorder and schema machinery
  (the audit's F3, F5, F6, F8) is staged on issue #942 behind
  the efficiency loop's measurement phase and is not in this
  change.

- The claims protocol's label is now a pair (issue #1184): `gameright status claim` applies `active` alongside `claimed` — the board's face for work live now, standing where the board is read — and the release removes both when no live claim remains. The claims sweep reconciles the pair: a live hold missing either label gets it applied, and either label standing with no live hold comes off, on open and closed issues alike. The sweep's settings (`.github/claims-sweep.yml`) gain the second key, `active_label` (default `active`, the protocol's word), beside `label`.

- The corpus tuning pass (issue #938) lands its record on the
  benchmark corpus's own faces: every graded item in the three
  pack ground truths now carries a stated-form note from its
  reference run against the published 0.3.4 — all 59 items
  independently executed and reproduced as stated, the
  pass-3 lc-3 substitution recorded on the full-flow ground
  truth's face with the verbatim standard standing, and the
  pr-verify/capture route fact recorded on the landing vm-1
  note (filed as issue #939). Three fixture README prose
  statements that misstated the shipped product's behaviour
  (the landing gate's start count, the full-flow code-map
  check's start read, the prove weather entry's treatment by
  a save) are corrected to the behaviour the reference runs
  observed.

- The signaling board's controls move into the bottom strip
  (issue #1080). The depth bar and the animations toggle —
  the page's standing controls — now stand in the bottom
  dock under the monitors, as the strip's chrome: everything
  on the page except the main panel lives inside the bottom
  UI controls, and the header keeps the title and the feed
  line only. Nothing the controls do changes; only their
  place. The fit is unmoved — the tree's area is measured
  against the header and the dock as they stand, and the
  controls' height passes from the one measure to the other.

  The step's other half is a statement, recorded in
  docs/signal.md: the journal carries no door for a worker —
  no field, no reference, no brief line states the
  dispatch batch a worker was sent in — so the board draws
  no door/job groupings rather than inventing them. The
  cure is named there as a supply: the dispatching desk
  stating the door on the worker's lifecycle emissions, in
  the phase field's form, for the grouping build to stage
  against when it stands.

- Code identifiers take plain names (issue #1051): every
  symbol in the packages and the test suites that carried
  the retired word family is renamed for what the thing
  does — `RunnerForm` and `runner_form` for a platform's
  generated-CI form, `count_checks` for the check-runs
  counts, `_set_stdio_utf8`, `_load_record_line`, the
  roadmap's `_derived` family for the class its derivation
  sets apart, and `_read_card_texts` for the caption check's
  file read, with the test classes, helpers and test methods
  that name them renamed to match. No command, flag or
  behavior changes; the registry stamp stands unchanged.
  Names that are also format keys — the caption check's
  file argument and its result fields, the roadmap check's
  result field — keep their standing spelling here and are
  named on the issue for the stored-formats rename that
  owns them.

- Stored formats take plain names (issue #1052): the names
  the code-identifiers rename left standing because they
  are format keys move here, with every reader in the same
  act and no compatibility shim. The caption check's file
  argument is `--card-texts`; its result fields are
  `card_texts` (the file's path) and `stated` (the count of
  cards the file states), and a presented card the file
  does not state is now the `unstated` finding. The roadmap
  check's and diagnose's result field for the count of
  items whose standing state is derived rather than stored
  is `derived`. The design baselines' recorded reasons —
  the stored record of why each banked entry stands — are
  rewritten in plain words in place, every figure, chain
  and reference unchanged; the generated registry surfaces
  are regenerated by their owning command, so the catalog's
  caption entry names the new argument.

- The benchmark corpus takes plain words (issue #1053):
  each pack's ground truth keyed its stated-form record
  under the old key name; the key is now `stated_form_notes`,
  every in-file reference follows, and the notes' text —
  with the packs' builders, fixture READMEs, the corpus
  README, and the runner code — is rewritten in plain
  words, facts, figures, and issue references kept exactly.
  The pack recorder's compare act prints the conjunction
  read under that name. The recorded results rows
  (`packs.jsonl`, `skills.jsonl`, `skills-coverage.jsonl`)
  stand as written — measurements of runs already taken —
  as the issue's named exception; the two rendered
  summaries are regenerated from those rows by their
  recorders and carry the new wording with no figure moved.
  No benchmark ran in this act; the corpus's builders and
  fixture tests are its proof.

- The prose takes plain words (issue #1055), the rename
  chain's last act: the docs, the design records, the
  changelog fragments and the assembled changelog, and
  the text inside the code — docstrings, comments, help
  text, and printed messages — are rewritten sentence by
  sentence in plain words, the word each sentence means,
  with printed messages keeping their meaning exactly.
  The roadmap's `ahead:` justification text takes the
  term the stored-formats act set, the stated evidence.
  The generated catalog and the roadmap render are
  regenerated from the renamed sources and read as
  wording-only diffs, and the published site regenerates
  with them, clearing the nine catalog-sourced lines the
  public-site act named as this act's residue. The tree
  now reads zero for the banned family outside the
  recorded benchmark results rows, which stand as
  written under the corpus act's named exception.
  Identifiers the later builds had written in the
  family's words since the identifiers act closed — an
  MCP derivation function, fourteen test names, and two
  short-form locals — are renamed in the same act, as
  the fresh census filed on the issue records.

- The public site takes plain words (issue #1054): the
  wording is renamed in the sources — `tools/showcase.py`
  (the signaling page's embedded text and the generator's
  comments) and `tools/showcase/framing.json` (the framing
  lines the department pages render) — and the site is
  regenerated through the showcase build, never hand-edited
  on the generated pages. Facts, figures, and structure
  stand; the demo suite's one assertion pinning the old
  endpoint wording moves with the surface it reads. Nine
  lines on the department pages are rendered verbatim from
  the generated catalog, whose source is the command help
  text in the packages' definitions — that prose is the
  prose act's ground (#1055), and those lines clear when
  it lands and the catalog and site regenerate.

- The public site's plain-words act completes (issue
  #1054): the GUIP-phase build (issue #1079, PR #1153)
  landed on main while the rename's PR stood in CI and
  carried four new lines of the banned family in the
  showcase generator's comments; those four lines are
  renamed here and the signaling page regenerated, so
  the landed tree reads zero for the family across
  `tools/showcase*` and the signaling page, with only
  the nine catalog-sourced lines the prose act owns
  (#1055) standing on the department pages.

- The PR sweep's cure axis gains its third trigger (issue #1009): a non-draft head judged settled-red under the union verdict whose head commit is older than the cure window is named cure-ready, the naming carrying the standing failures by name. Red in motion stays the merge gate's business — the block leg is unchanged, and an unsettled read (runs still in flight) is a wait, never a stall — but a red head standing unmoved past the cure window is a stall nobody was chartered to name: the merge gate speaks only at a merge attempt, and the sweep's own history on PRs #967/#972 (settled-red for ~5 hours, judged "clean" by the one sweep pass that ran, disposed only when the Author asked) is the specimen the stated form answers. The generated sweep workflow's header states the widened cure axis, and the tree's own copy is regenerated to match.

- The read-only posture's classification stands whole (issue
  #1123): every command in the registry is classified under
  `read_only: true` — reads (the MCP classification's own read
  set, taken mechanically), acts with a read form (the form
  runs, and the run says so on its face), and acts with no read
  form (they stand down by name in the posture's standing
  words). A gate at dispatch — the layer the CLI and the MCP
  server both pass through — forces each read form's
  arguments and re-judges the call, so no acting surface
  writes on a read-only tree by accident of never having been
  asked; the surfaces wired in their handlers under #944 keep
  their own words, and the starter's lay-down stands down
  while its posture-naming runs remain the change act. The
  agreement between the two classifications is a standing
  check, and a completeness read pins the table against the
  registry. The agreement sweep also cured four places where
  the MCP classification misread its own surfaces: baselines'
  `--save` and board-reconcile's `--apply` (flags read as
  option values, so the predicates never fired), the
  changelog's `land` action (a writing action the predicate
  omitted), and the roadmap's `diagnose --fix` (now counted
  writing there, and standing down in the roadmap's own
  dispatch).

- GameRight is relicensed: the MIT license is replaced by the Apache License 2.0, and the repo gains a NOTICE file carrying the copyright line, what the product is, and the donations pointer — the same instrument as DepthDriver and WhatDwellsBelow, one license across the family. Every distribution's package metadata names Apache-2.0 in step. The change applies to versions from the release that carries it forward; grants on already-released versions stand as they were made.

- The signaling page's root reads Orchestrator — the role, not a
  product name (the Author's ruling, 2026-12-17: "Main Chat isn't
  even right... That should be Orchestrator or something not Muse
  specific."). The desk table, the legend, the depth
  control, and the root node's own label all carry the new name; the
  table's pattern still matches the name the standing journal
  carries, so history renders under the same root. The demo suite's
  pins read in the new name, composed with the Verifier removal:
  the legend reads Orchestrator, Desk, Worker.

- The signaling demo's movement vocabulary follows the naming
  cure (issue #957, recorded on #951): the journal type
  `vira.commented` is renamed `principal.commented` in the
  signaling build, and the demo page's state maps — in the
  generator (`tools/showcase.py`) and the generated page
  (`site/signaling/`) — now carry the type's rendered label as
  "principal commented", so the principal's comments still read
  as moving work when the renamed type reaches the journal. The
  router's signal for the same movement ("author commented")
  is unchanged.

- The GPU queue adapter's deployment facts become deployment
  configuration (issue #956, the house-ism sweep's queue cure):
  `gameright.signal.queue_model.QueueConfig` now declares the
  queue host, the queue directory, and the ssh client config
  the live source reads (no house machine or path ships as a
  default; an unconfigured live source fails as a read error);
  the repo-to-coordinator mapping the envelope's sub_contact
  carries; the staged registry's surface name (generic default:
  the dispatch registry); and the verification markers — the
  run shapes a deployment counts as verification — beside the
  field-first class rule. Behaviour for a deployment configured
  with its own facts is unchanged, live-verified against the
  real queue. It ships with the signaling act's landing change,
  not on its own.

- The signaling demo page's JOURNAL_URL now names the house
  deployment's live feed — the endpoint stood up on the gpu-host
  under the §13 settlement (issue #951) — so the page fetches the
  journal at view time instead of standing in its not-connected
  state (issue #962's connect act, configuration only).

- The signaling demo under `site/signaling/` is reworked (issue
  #962). #953 shipped that home as a movement feed fed by a
  committed journal export; the Author's verdict was that a feed
  shows the plumbing, not the work, and her correction of
  2026-12-17 re-based the board's data path on the live journal.
  The page now renders the house at work: the desks, each by its
  own stated colour, and under each desk its workers
  visualized on the work in their hands — moving, waiting,
  blocked, and idle legible at a glance, in shades of their
  desk's colour — with the depth levels of her design record
  (Main Chat / +Desks / +Workers), monitor counters, a pulse
  strip, waiting positions under their own names (an unclaimed
  issue reads "unclaimed"), and landings of the last hour. The
  fold is current state only: an item's position is its latest
  movement, and an item stands with the worker of its latest
  claim. The page is a static shell that fetches the journal's
  serving endpoint at view time — the endpoint URL is the §13
  settlement's to name, and until it lands the page renders its
  not-connected state rather than falling back to a lagging
  feed; a served feed older than a minute wears the stale
  banner, the freshness bar being seconds. The export apparatus
  that fed the old page — its builder, the committed journal
  export, and the generated movements feed — is removed. Every shown ref's state still resolves live from
  GitHub at render time, and elapsed time counts only from a
  sourced start.

- The signaling page's main area is now the tree the Author's
  stated form commissioned (issue #951, on her writeup and the
  tree reference she sent): Main Chat at the root, the desks as
  coloured squares under it, each desk's workers as triangles in
  shades of their desk — laid out by the parentage the journal's
  movement carries, which names no parent beyond the desk, so
  the tree's honest depth is three levels. No node wears a
  label; tapping one opens its panel — its name, its state, its
  counters, and the work in its hands. Motion follows the
  reference's grammar only: a node pops in at its first signal, a
  pulse travels the connector movement crosses, a finish shows
  the settled white core for one render — and the settings
  control stills all of it, the animations-off tree being the
  working state. The read model replaces the fold's on the three
  defects the live page showed: a worker's state derives from
  its own lifecycle events only, never from traffic on its
  issue's refs (the board-notification revival); comment-class
  events are traffic, not state, and form no in-hand lines — an
  item's standing state is its latest work-state event; and an
  in-hand line names the work — repo, number, short title — and
  nothing else, its title standing empty until the live GitHub
  resolution supplies it rather than borrowing an event's
  summary. A worker stands only while its work is in hand — a
  started lifecycle its finished has not matched, a queue job
  still open — and on finishing dissolves into the work it did;
  the standing counts state that open set alone. The
  verifier's pink stands in the legend with no node under it:
  the journal carries no verification movement yet, so the
  dashed link is drawn nowhere rather than faked.

- The signaling page's tree fits the viewport whole and stands in the columns form. The desks spread in a row under the Orchestrator and each desk's workers stack down its own column, laid out by the vendored tidy tree fed the columns as chains; a fit transform scales the whole tree into its area at once, recomputed at every render, so the tree never scrolls in either direction at any density — past the fit's legibility floor the tree's prose-like detail thins in a stated order rather than anything scrolling or a place moving, and the flyout anchors at its node under the fitted coordinates. The page's order is the re-derived order: the stale banner under the header, the moves (the signals themselves, in words) above the tree, and Waiting above Landed in the last hour. The fit is proven by a script: tests/test_signaling_fit.py renders the page at 360x740 against a live-shaped set and asserts the tree region's scroll size never exceeds the viewport.

- The signaling page's tree turns horizontal (issue #951): the
  desks spread in a row under the Orchestrator and each desk's
  workers fan out in a row beneath their desk, laid out by the
  vendored tidy tree at scale 1 — the tree grows rightward and
  downward and the page scrolls to it, where the column form
  before it stacked every desk on a spine and every worker in
  one column. Every worker now carries two standing marks: a
  little #NNNN tag (the issue number only — the desk's colour
  carries the repo; the face's plain fallback where the record
  carries no reference) and a PR/CI indicator that needs no
  expansion — a green tick, amber pause bars while CI runs, a
  red exclamation for red CI or a pull request closed
  unmerged, a hollow ring for no PR yet. The travelling pop-up
  carries the message's own content — the authored line, the
  work label, the current activity, the movement's own
  summary — never the bare issue reference repeated; a
  movement whose richest content is the reference alone shows
  nothing, the gap stated on the issue. Tapping a node
  opens its information in a flyout anchored at the node,
  clamped inside the screen — no scrolling to see it. And a
  desk now stands only while it has work in hand, as a worker
  does: open workers, or desk-level items still open; settled
  movement folds away and the desk with it, and a desk
  standing on desk-level work alone shows that work on its
  face in the tree.

- The signaling page's fold now resolves a desk's in-hand state
  from all three movement kinds (issue #951, the usefulness
  increment the Author's verdict commissioned — "I see you, but
  I don't see much useful information, yet."): the worker
  lifecycles a desk emits, the queue jobs it owns, and its
  repos' GitHub movement, resolved to the repo's owning desk
  through the page's stated table. The fold reads the
  envelope's refs as the dict the journal's adapters serve —
  an issue or PR by number, a worker emission's issue_ref, a
  queue job by its job_id — where it once read a list shape the
  journal never served, so no item ever formed from the live
  feed; it reads past the queue channel's prefix to the
  movement's own name; a held item's desk follows its holder;
  and a worker's name is never promoted into a desk — movement
  nothing states stands under Waiting, unattributed. A
  desk whose work arrives as GitHub movement now shows it in
  hand instead of reading idle over a busy house.

- The signaling board's surface now follows the Author's
  design read (issue #951). The tree leads: first paint at
  phone size is the tree under one small title line, the
  monitors stand as compact colour-differentiated widgets in
  a strip along the bottom (Desks, Workers, Moving, Waiting,
  Viewers, and the GPU channel's state, with the legend's
  colour chips riding with the strip), the freshness lines
  compress to one quiet line, and the stated form prose
  stands on the issue and the plan rather than the page —
  below the strip, the recent movement stands in viewer
  lines, or nothing. The tree's placement is d3-hierarchy's
  (3.0.1, vendored and pinned in-tree under tools/vendor/ and
  inlined by the generator; no CDN, the page stays one
  self-contained file) — the library does placement only,
  while the shapes, the motion, the fold, and the panels
  stay the page's own. A worker's face states in human
  terms: the envelope accepts a work label (`label`) on an
  event — the worker's own words for its work, carried on
  its started emission — and the board names a worker by its
  label where one stands, else by the work in its hands,
  never by its raw session identifier; its card and its
  desk's rows carry the desk, the label, the viewer line,
  and the current activity in plain words, and the house's
  fold vocabulary (emission, item, fold) renders nowhere on
  the surface.

- The signaling page's tree finds its orientation, and its
  workers stop wearing standing text (the Author's directions,
  2026-12-17). A desk's workers hang in one ordered column
  beneath their desk, so connectors cross nothing and the tree
  grows downward at scale. A worker's text pops up when an
  update arrives — shown travelling from its source to the
  worker along the path between their places, standing for a
  hold, then fading; a second update replaces it and restarts
  the hold, and the stilled form appears at the worker with no
  travel. The working animation's choppiness is cured by
  moving the motion to a halo's opacity only: the shape stands
  still and no frame asks for the node's repaint. Workers
  carry their associated PRs and their CI — read live in
  pr-verify's semantics, green, still running, or red with the
  failing checks named — in their panels and riding their
  pop-ups, and a worker with no PR yet says so plainly. The
  GPU pipeline stands in the graph as its own branch off the
  root: the channel, its tenant (productive only on its
  record's own declared class; anything else is background),
  the feeder's staged work behind it, the idle-with-work-
  waiting defect, and a rest drawn as a rest — the journal
  names no wait for a rest, and the panel states that supply
  gap rather than inventing one.

- The CI generator emits one trigger discipline (issue #1010),
  superseding the job-guard form of issue #334. In the checks
  workflow the push trigger now names the tree's default
  branch — discovered at generation (the remote's own
  `origin/HEAD` pointer first, then `origin/main`, then the
  checkout's branch) and stated in the generated header —
  so a push to any other branch draws no run at all, and a
  pull request head draws exactly one run set: the second,
  all-skipped run a PR branch's pushes used to draw, whose
  skipped check runs stood paired with the pull-request run's
  real ones, is no longer manufactured. No job carries an
  event guard. The pull-request trigger names no branch
  filter, so a stacked pull request — one based on another
  pull request's branch — draws the full run set by design,
  a state the generated header names in the open. The
  auto-render workflow and the affected-tests CI surface
  carry the same discipline: their push triggers name the
  discovered default branch (the affected surface's was a
  hardcoded `main`), and the auto-render's job carries no
  ref guard. Trees regenerate with `gameright setup ci
  --force`; a renamed default branch is a regeneration away.

- The signaling page's legend no longer carries a Verifier entry. The
  category stands removed until verification movement by a distinct
  actor exists in the journal to earn the slot back (the Author's
  ruling, 2026-12-17: "Take the Verifier entry off the legend until
  something earns it."). The legend now reads Main Chat, Desk, and
  Worker; the generator's comment at the fold records the ruling in
  place of the absence it used to state.

- This release takes the version 0.3.5 by declaration. The pool
  carries minor bumps, and the pooled derivation from them would
  name 0.4.0 — but 0.4.0 is reserved: it is the version the Grok
  Build handover carries, cut only when everything stands cleared
  and verified. The minor bumps are not taken by this cut; they
  are deferred to the line they belong to, and their changes
  release here under 0.3.5. Releases increment freely inside the
  0.3.x line until the handover.

- Generated CI now follows the tree's recorded platform (issue #946). The runner stated form stands in the platform module: a tree recording linux — or no platform at all — generates exactly what it generated before (`ubuntu-latest`, the runner's default shell); a tree recording windows generates `windows-latest` with every job's `run:` steps stated in bash, the shell the generated scripts are written in and the one the Windows runner carries. The stated form runs through every generated surface: the checks workflow's jobs (plain, gated, changelog, prove, affected-tests), the auto-render, sweep, claims-sweep and issue-sort workflows, and the affected-tests surface `prove affected-tests --emit-ci` writes. The provisioning steps take the platform's form with them: on windows the Godot fetch names the win64 archive and binary, and the apt install becomes a verification step that names the declared programs and fails naming any that does not stand on the runner — no apt stands on that platform — while the setup report names the form it took. A tree recording any other platform is refused at generation in plain words naming the platform and the two stated forms; nothing is written.

- Declared command lines are now split with the platform's grammar, through the one helper the platform module carries (`platformfact.split_command`): POSIX quoting off Windows, the Windows argv grammar on it, where a backslash is a path character rather than an escape. The migration covers the prove case runner's declaration and execution, the MCP verify server command, the status mechanism's substrate commands, the landing check's declared runs, and the shot review's reviewer command. The case declaration's refusal for an unclosed quote names the grammar it judged by, per platform, and a bare Windows path (no arguments, no dot) now stands as a command form at declaration, as it does on the platform itself. Off Windows every split is byte-for-byte the split the surfaces made before (issue #946).

- The platform build's closing stated forms (issue #946). The generated surfaces' write form is now stated: `generate.write_all` writes with `newline="\n"`, so the surfaces carry `\n` line endings on every platform instead of the platform text mode's translation. The docs state the platform fact where the setup's other declared facts stand: docs/setup.md gains "The platform fact" beside the scenario and engine sections — the record, and the four constructions that read it (program names, command-line grammars, the generated CI's runner stated form, line endings) — and docs/non-godot.md's machine expectations name the platform plainly (Windows, Linux and macOS, with Windows a stated platform rather than an afterthought).

### Fixed

- Affected-tests no longer passes on an empty selection (issue
  #1011): when a change selects no tests, the run's verdict is
  its own stated state — RESULT INFO with state=unmeasured
  in the verdict's fields — distinct from pass and from fail, so
  a reader can tell "nothing was selected" from "everything
  selected passed". A run that does select tests carries
  state=measured and passes or fails on their results alone.

- The generated autorender workflow's render step now carries
  GH_TOKEN (issue #1113). The PR-opening delivery form (issue
  #1012) granted the workflow pull-requests: write, but the
  runner shells out to `gh` to open the landing-cure pull
  request, and `gh` in an Actions workflow runs only with the
  token in its environment — so the form's first live exercise
  died at pr-create with the cure already pushed to the standing
  branch. The step's env carries the token beside the branch,
  once in the generator for every consumer; a pin over the
  generated workflow text asserts the token env stands on the
  step that invokes the runner, and this tree's own workflow is
  regenerated to match.

- The generated autorender workflow's permissions block
  carries its two declarable scopes — contents: write and
  pull-requests: write — and no workflows declaration
  (issues #1185, #1193). A workflows: write line briefly
  stood in the block on issue #1185's reasoning, that the
  render's commit can carry the CI workflows themselves and
  the pushing identity is refused (GH013) without the
  permission. The line is not a scope the Actions
  permissions block accepts: a workflow file carrying it
  does not compile, and every autorender run — this tree's
  own on main, and a consumer's regenerated one — failed at
  startup with zero jobs until the declaration came out.
  The generator, this tree's own regenerated workflow, and
  the pin over the generated text now carry the block's true
  contents, and the pin asserts the invalid key's absence.
  The GH013 refusal lives on the pushing identity's
  permission, not in the block; that route stands on
  issue #1185.

- Three checks that could not say no now carry stated
  states (issue #1013). The release-tag workflow treats a
  changelog check that produced no verdict — a crash, or a
  failure before judging — as its own named failure instead of
  reading it as "not a release PR" and exiting green (X6). The
  watch-reconcile driver returns a nonzero exit and names the
  failure in its own record when a PR evaluation raises, instead
  of logging the exception and returning 0 unconditionally
  (X13). The changelog push audit no longer skips on the head
  commit's message — text the pusher controls, spelled to evade
  — and instead runs on every push, judging the pushed tree's
  changelog state (X14).

- The claims sweep's generated workflow states its wake
  (issue #1147): the platform's schedule delivery, measured
  over this repo, is a small fraction of every scheduled
  workflow's stated cadence, so the generated header now
  names the schedule a best-effort floor and the chartered
  wake an external dispatch on the same cadence — a caller
  no commit message can reach either. The sweep's triggers,
  permissions, and invocation are unchanged.

- The CLI now accepts an option value that begins with a dash
  (issue #1110). Argparse read a bare dash-leading token after an
  option as another option string, so the documented space form
  died with "expected one argument" on any such value — a signal
  publish token drawn from the urlsafe alphabet, whose tokens open
  with "-" one draw in ~64, reddened main's package-independence
  leg while the aggregated suite, drawing a luckier token, stayed
  green. The entry point folds a dash-leading value into the
  option's = form where the command's own definition settles the
  reading (the token is not one of the command's option strings);
  a genuinely missing value still earns argparse's error.

- A coupled consumer's install list is no longer a
  hand-carried copy of the partner tree's distribution set
  (issue #1004). The coupling tool's setup now derives what
  it installs from the partner tree's own declaration — the
  root project's dependency pins read through the
  pyprojects that carry them — so a distribution joining or
  leaving the partner tree enters or leaves every coupled
  install with no consumer's declaration changing by hand.
  The declared list survives as a check: where it disagrees
  with the tree, setup prints one named line saying so and
  installs the tree's set, and where the tree declares no
  set of its own the declared list stands with a note that
  it stands unchecked — the disagreement surfaces at setup,
  in plain words, not as a resolution failure in a
  consumer's CI. The coupled CI form's install step also
  names its partner now (`--partner`), binding the checkout
  path to that partner alone, so a setup pass speaks only
  about the tree it actually tried; a consuming partner
  that declares no name is a generation refusal, since the
  form cannot name what its install step binds to.

- The publishing and install pages carried the pre-signal distribution
  count: the shipped set is ten distributions (nine packages plus the
  gameright metapackage) since gameright-signal joined. GR #1022 cured
  the README table and the docs index; this fragment's change cures the
  four remaining lines in its own record's named remainder — the
  publishing page's release-flow, publish-all, and PyPI setup lines,
  and the install page's metapackage line — each reading ten/nine in
  its own sentence's terms.

- The standing landing-cure branch's regenerated surfaces are
  banked: the docs and file-cap baselines owed from the
  door-grouping and livestream landings, and the signaling
  showcase pages re-rendered from the current tree (PR #1151,
  hand-landed by the desk as the interim cure form's final
  episode — from GR #1150 the machinery opens its own cure PRs).

- The standing landing-cure branch's regenerated surfaces are
  banked: the baselines and generated pages owed from the
  supply batch's landing (the phase and label derivations,
  PR #1186), re-rendered from the current tree. The cure
  branch carries its changelog entry like every pull request
  (the board's standing rule, re-earned on PR #1176).

- The landing pack fixture's captured read (issue #939) carried
  the pull request's `mergeable: true` but no `mergeable_state`,
  so `gameright status pr-verify` over the capture could only
  answer mergeability unknown and the verify-and-merge skill's
  stated route — merge only on pr-verify's MERGEABLE
  verdict — was unattainable from the capture as planted. The
  product side stands as it was: a verdict does not derive
  mergeability from the boolean, which stands true beside
  states that exist to hold a PR back. The capture is what
  misstated the world — a real connector read of a pull
  request carries `mergeable_state` — so the fixture's
  captured read is enriched to carry it: `clean`, the value
  the real read carries for the fixture's stated PR
  (open, mergeable, its newest cluster settled green, the
  ground truth's verdict merge). The fixture's test now
  derives the verdict from the capture through the product's
  own judge and pins it MERGEABLE, so the stated route
  re-derives from the enriched capture in the reference runs.

- The 0.3.4 landing re-render, carried into the tree (issue #910):
  the release merge's auto-render regenerated the surfaces from
  the landed tree and its push was refused by branch protection,
  and its docs-size save refused README.md's rise, so the render
  stood unlanded. The roadmap surfaces now catch up to the board
  — 51 of 51 pieces done as the completion programme's last items
  closed — across ROADMAP.md, README's generated roadmap block,
  the badge and the showcase pages, and the docs baseline banks
  the render's own movement: ROADMAP.md and the doors total move
  down with the smaller render, and README's rise is declared as
  a raise in the change, so the landing regeneration re-derives
  against a current record.

- The engine-fact landing re-render, carried into the tree
  (issue #949): the merge's auto-render regenerated the
  registry-derived surfaces from the landed tree — the command
  catalog, the MCP tools render, and the site doc pages now
  carry the `setup starter --engine` argument the change
  added — and its push was refused by branch protection, so
  the render stood unlanded. This change lands that exact
  regenerated commit, produced by re-running the auto-render
  over the landed tree; a second render pass over it changed
  nothing further.

- The human-operator landing re-render, carried into the tree
  (issue #950): the merge's auto-render regenerated the
  registry-derived surfaces from the landed tree — the command
  catalog, the MCP tools render, and the site doc pages now
  carry the `doc skills --operator` argument the change added —
  and its push was refused by branch protection, so the render
  stood unlanded. This change lands that exact regenerated
  commit, produced by re-running the auto-render over the
  landed tree; a second render pass over it changed nothing
  further.

- The baselines carry-forward cure, landed (issue #949):
  the two prove size baselines the cure was stated to
  carry — design/docs-baseline.json and
  design/file-cap-baseline.json, re-deriving over the
  platform-fact and skill-placement landings — stand as
  recorded over the current tree, carried forward by the
  intervening landings' own banks; the paired-save landing
  derivation over the merged tree wrote them byte-identical
  and verified the fixed point itself. What the tree's
  auto-render still owed was the showcase site over the
  landings since the last landed regeneration — the signal
  department's nine commands and its page, the starter's
  posture passage, and the registry stamp (170 commands,
  14 departments) every page carries — regenerated by the
  tree's own auto-render, whose push branch protection
  refuses on main. This change lands that exact regenerated
  commit; the render's own second pass over it changed
  nothing further.

- The signaling page's surface is re-derived from its spec
  whole, in one batch (issues #1165, #1167, #1168, #1177).
  Within each desk's column, every group of workers — one
  band of the standing door-then-phase composition —
  arranges by the Author's stacking law (issue #1177, her
  rendering of how workers should stack depending on their
  count): the drawn rows for the group's count, each row
  centered on the column's axis, the workers filling the
  drawn positions in reading order in their standing order;
  the composition governs membership and order, the law
  governs arrangement. The
  tiles live in an expandable subpanel control at the
  bottom of the screen (issue #1165, as corrected by the
  Author: "The tiles should live in an expandable subpanel
  control at the bottom of the screen"): both rows — the
  monitors row and the per-hour movement figures' row —
  stand housed in the subpanel whole, the subpanel
  collapsed in the page's standing form, so no tile row
  stands on the page and the counts stand behind the
  subpanel's control. The bottom panel is rebuilt to what
  the spec names for it (issue #1167): one dock carrying
  the subpanel, the legend's colour chips, and one control
  bar — the depth bar, the Animations toggle, and the
  subpanel's own control. The Waiting section, which stood
  hidden behind its tile, takes its siblings' form and
  stands in the page's order when it holds items; its tile
  counts it, never gates it. The livestream control comes
  off the public page entirely (issue #1168): no switch a
  visitor can operate stands anywhere on it, and the mode
  is set by the Author's route alone — the `livestream`
  query parameter on the page's own URL, on from that load,
  the load's moment standing as the moment the mode was set
  in that viewing. The direction event's supply and display
  discipline are unchanged. The demo and fit suites carry
  specimens for each cure, and docs/signal.md's record
  follows the page — including the triggers view's place
  in the page's order, stated there as issue #1173's
  receiving surface.

- The signaling demo page could not render the real journal:
  it converted timestamps with Date.parse, which reads ISO
  strings, while the §3.6 envelope serves epoch seconds — the
  first format call threw and the page misreported the failure
  as an unreadable journal. Every timestamp conversion in the
  page now passes through one boundary helper that reads the
  envelope's epoch form (issue #996, found by the signaling
  deployment act against the live feed).

- The PR sweep's generated workflow states its wake
  (issue #1128): the platform's schedule delivery, measured
  over this repo, is a small fraction of every scheduled
  workflow's stated cadence, so the generated header now
  names the schedule a best-effort floor and the chartered
  wake an external dispatch on the same cadence — a caller
  no commit message can reach either. The sweep's triggers,
  permissions, and invocation are unchanged.

- The prove fallback's venv invocation is stated per
  platform (issue #1092): the venv's program directory
  comes from the tree's recorded platform — platformfact's
  venv_program_dir, beside the runner's stated form — so a
  generated Windows-form workflow's fallback names
  $venv/Scripts/python and $venv/Scripts/gameright, where
  a Windows venv lays its programs, instead of the POSIX
  bin/ paths that failed the fallback's install line on
  every Windows tree. The Linux form's script is byte for
  byte what it was.

- The generated prove job's fetch honoured only the PR's base
  branch, so a prove run whose command names `--change-base
  origin/main` — the standing declaration — failed on every
  stacked PR (a PR based on another branch, not on main):
  `origin/main` was never fetched, the ref did not resolve,
  and the shard's red said nothing about the change it judged
  (issue #977, found by the #967 cure's accounting; PR #967's
  prove red was this defect). The generator's fetch step now
  carries the branches the prove command's own ref arguments
  name — the change base, and the baseline base where one
  stands — beside the base branch, each under the same
  deepen-until-merge-base loop, and each standing down when
  the PR's base is that branch, where the base fetch already
  carries it. The refs the change-base vocabulary states
  are the refs the fetch makes present; a stacked PR's prove
  verdict is about its content.

- The roadmap source's stored statuses brought along to the
  board (issue #910's release stream): five items whose issues
  stand closed — directory listings (#125), the skills coverage
  series (#583), skill packs (#663), the install-route upgrade
  (#782), the roadmap milestone field (#836) — still carried
  `planned` in design/roadmap.yaml, so the roadmap render derived
  one text where its live board read works and another where it
  does not, and the 0.3.4 landing's auto-render refused the
  difference. The stored statuses now read done, derived from
  the board and brought along by `doc roadmap render
  --sync-stored`; the rendered surfaces stand unchanged, the
  source and the board saying the same thing in every
  environment the render runs in.

- The scenario census stands on the record (issue #945):
  docs/setup.md now carries a disposition for every usage
  posture the profile system never stated — git
  without GitHub (adopted as the source-control posture,
  #944), Windows-native (adopted as the platform fact,
  #946), offline (adopted as a stated form over the
  existing degradation, #948), human-only operation
  (adopted as the operator fact, #950), read-only
  evaluation (adopted as the read-only posture, #944),
  and other engines (the engine fact adopted, #949;
  other-engine toolsets excluded deliberately, as new
  product scope rather than a posture) — plus the axes
  the census found beyond its filing: the platform fact,
  the agent axis (route profiles with native skill
  placement, #947), and the CI host (excluded
  deliberately; the headless commands are the portable
  surface). Each disposition is judged against the tree
  as it stands and names its evidence and its tail: the
  read-only build's full acting-surface classification
  (#1123) and the starter generation phase's CI render
  under local-git (#1124) stand filed as the builds the
  adopted postures still need.

- The scenario census record's Windows line is current
  (issue #945): the coverage sweep's second cure — the
  prove fallback's venv layout under the Windows runner
  form, #1092 — landed while the census PR stood in CI,
  so the census section now names both of the adoption's
  tail cures as landed (#1093 and #1092), where it named
  the second as standing open.

- The SETUP_NOTES block writers carry the stated write form
  (issue #1093): platformfact, enginefact, scenarioprofile
  and setupproof's write_block each name newline="\n" on
  every write, as the starter's and the generator's writes
  already did, so a SETUP_NOTES.md written or rewritten on
  Windows carries \n endings throughout instead of mixing
  the platform text mode's CRLF into the file. Byte-level
  pins stand over each writer: a block written through the
  writer reads back as bytes with no \r\n in it, and the
  write's stated newline is pinned beside the bytes.

- The GitHub adapter's live source (issue #957) reads the board
  whole: its issue and PR reads move from the windowed GraphQL
  list form — which timed out on the house's real boards and
  silently truncated any board past its limit, so a reconciliation
  pass diffed a window and called it the board — to the REST list
  endpoints over `gh api --paginate`, complete at any board size.
  The fields the REST lists do not carry (mergeable, the
  merge-state word, the check rollup, closing refs) are read per
  PR for exactly the PRs whose derivations can read them — open
  PRs, and PRs merged inside a trailing seven-day window — and a
  failed per-PR read degrades that PR's fields for the pass
  instead of killing it. A failed board read still raises.

- The signaling handover brief no longer renders a dangling
  empty successor line (issue #971): the successor parser in
  `gameright-signal`'s conventions manufactured an empty record
  from any prose mention of the word "successor", so a claim
  whose face carried no successor declaration — its expected
  movement merely mentioning a successor — stood in the brief
  as `successor:  ()`, and the finish gate reported a
  declaration that was never made. A successor record now
  stands only on a declaration: a Successor field, a headed
  declaration block, or the keyed "Successor declaration
  (§4.2):" line the house writes on real faces, whose value
  the parser now reads as the declaration text (its trigger
  included). The mechanical handover drill's world gains the
  third seat of the live drill — the HQ seat, whose claim is
  the prose-mention shape — asserting its holder renders and
  no successor line stands under it.

- The front-door surfaces name the whole shipped set again
  (issue #1022): the README's package table gains its
  `gameright-signal` row and docs/README.md's index gains its
  signal.md entry, both in the tables' own form, so the tables
  and the tree agree by count as well as by entry — ten
  distributions, the nine toolset packages plus the metapackage.
  The README's two standing count lines and the docs index's
  publishing line are corrected to the same ten (the metapackage
  pins the other nine). Both surfaces are hand-kept prose — the
  generated surface is the command catalog — so the cure stands
  at the surfaces themselves. The routing declaration follows
  the table: docs/signal.md joins the boot path's read set in
  design/routes.yaml (boot_max, and the unbudgeted list beside
  it), the README's boot byte budget rises 16000 → 17000 —
  the file stood exactly at the old cap, so any tenth row
  needed the cap stated with it — and the docs-size
  baseline banks the growth with the raise declared under
  this issue.

- The signaling page's tree reads again (issue #951): every node
  wears its name in first paint — a worker's own label where its
  record carries one, else the issue reference its record
  carries, standing plainly as a reference, else the plain
  fallback — and the tree takes room rather than scale, the
  desks stacking and the workers wrapping at the width the page
  stands at instead of the whole tree shrinking to fit it. The
  "Latest, in plain words" section keeps its name honest: an
  extracted line renders there only past a plainness bar (no
  git sha standing as a word, no bare issue number at its head,
  none of a stated list of machinery terms), the same work
  reads once, and authored lines stand as authored. A worker
  in hand carries one named, sustained working animation for
  the whole time its work is in hand — starts and finishes are
  transitions into and out of it, not the only motion on the
  page — and a node's place derives from its identity (the
  desks in their table's order, workers by start then id,
  slots kept for the life of the page), so a refresh never
  deals the tree out in a new order.

- Viewer-line extraction now states its source (issue
  #951, a correction measured on the first build's live feed).
  The first build extracted from an event's whole summary, and
  because most summaries are short, nearly every served event
  carried an "extracted" line — including the adapters'
  manufactured labels (a comment-by line, a claim record) and
  relayed tool text, none of which was ever written for a
  viewer, and any of which could displace an item's real line
  by arriving newer. Extraction now runs only on the source
  text a summary states: a markdown heading it carries, a
  bold lead it opens with, or a human-written title in the
  adapters' stated tail forms (the headed em-dash form;
  the colon tails of the title-carrying heads — an issue or PR
  opening, a merge, a GPU job's life). Every other summary
  states no source text and yields no line, so a
  comment-by label can no longer overwrite the line an item's
  opening title gave it, and a relayed tool description never
  becomes a line at all. The authored path is untouched: a
  worker's own line stands verbatim, provenance authored, and
  provenance still never upgrades.

- The starter's generation phase stands down under the
  local-git and none postures (issue #1124): a lay-down on
  such a tree renders no CI workflow files and names the
  stand-down in its output, in the same words `setup ci`
  speaks — the posture stated, what does not run, in plain
  words. Workflow files already standing from an earlier
  github-posture run are left standing by name: named in
  the output, never compared or removed. Under github the
  generation renders exactly as before.

- The signaling board's supply reads its workers true
  (issues #1178, #1179). The derived phase's implement read
  takes its evidence from the worker's own record — its
  activity and screen movements past the start of its open
  lifecycle — where it once read only the current item's
  event list, a list a worker's own movements never join,
  so every worker that stated no phase stood at gather
  whatever its work. The prove read's own tie is cured
  with it: the pattern that names a standing PR for the
  work read the character after the work's number as a
  letter to match, so a PR whose title carries the number
  in parentheses never tied and its worker never read
  prove. A worker's standing tag is now the
  bare issue number or stands empty: a label or a title
  fragment no longer stands in the tag's place where no
  reference derives, and a queue job carries the number
  its record states outright. One piece of queued work
  folds once however many of the queue's surfaces carry
  it — keyed by its feeder entry — so the same work no
  longer stands twice, once as the lane's tenant and once
  as its own staged twin, and the current-work list
  carries it once.

- The first-joint cures from the Windows witness batch (issue #946): a frame's facts head is read by lines, so a CRLF save of the human-edited frame — a Windows editor's default — no longer reads as drift; and the run that records a tree's platform for the first time re-states the generated CI it finds standing, when the standing files match this generator's own form under the previously-effective unrecorded form (a file matching neither render still refuses as hand-maintained, and the re-render is named in the run's lines). Two starter fixtures now make their adopter edits surgically, keeping the tree's machine-kept blocks standing.

- The judging-installs gate can name an editable install on Windows: the editable root is read through the platform's own file-URL conversion, where the bare parsed path of a drive-letter URL (/C:/...) never equalled the checkout it names — so every gated verdict under an editable install, the house's own development form, refused as judge-unnamed on Windows. W1, the Windows witness batch stated on issue #946, found it: some seventy-five laydown and handler tests failed on the one root.

- On Windows, every `gameright signal` command failed at import:
  the signal package resolves IANA time zones at module level
  (`ZoneInfo("America/Chicago")` in its conventions), Windows
  Python carries no system tz database, and no package declared
  the stdlib's fallback for that platform. gameright-signal now
  declares `tzdata` on win32, so a stock Windows install imports
  and runs the signal group (issue #991, found by the signaling
  deployment act on the gpu-host). gameright-core stays
  stdlib-only, as its package law pins: its one zone resolution
  already declines safely where no tz database stands.

- The #946 witness loop's fifth class lands, its failures
  stated by the diagnostic joint (6 across the changelog
  families, against W1's 4 — the wider joint also caught the
  batch read's pair) into three roots. One is the product's:
  the batched base read decoded git's bytes in the locale
  encoding, so on a cp1252-locale host UTF-8 entry content
  came through the batch mangled char by char, while the
  module's own law reads changelog files as UTF-8 and refuses
  the rest plainly; the batch now decodes as UTF-8, and a
  blob that does not decode reads as a text git cannot
  produce — None on the batch's contract, never a traceback
  and never a mangled reading. The other two are fixtures':
  the resolve-root witnesses removed their temp tree from
  inside the test while the process still stood in it, a
  removal Windows refuses, so the class now restores the
  working directory before the tree is removed; and the
  landing families' entry plants now write the stated
  byte form (`newline="\n"`), as the loop's earlier classes
  stated for fixture writes.

- The #946 witness loop's first class completes its second site:
  the rm-fixture re-witness cleared 36 of the class's 39 and
  exposed a sibling POSIX shell-out the classification's count
  had folded in — `test_watchact`'s tree-planting helper copied
  source trees with `cp -r`, which Windows likewise does not
  carry (3 errors). The helper now plants with `shutil.copytree`,
  the library form, and the class's re-witness re-runs against
  this landing.

- The #946 witness loop's second class lands, its root refined
  by the diagnostic joint (16 failures in the flow families,
  against W1's ~17): the flow machinery's own writes are bytes
  throughout — the platform forms stood in the fixtures. A
  prove case declared in a YAML double-quoted scalar carrying
  a raw Windows path is not that path under YAML's escape
  rules (`\r` decodes), so the flow fixtures' `run:` lines now
  declare in the single-quoted form that carries a path
  literally; and the fixtures' artefact, declaration, and
  tree-planting writes now write the stated byte form
  (`newline="\n"`) the machinery's seals and recorded diffs
  are taken over, instead of the platform's text-mode form.

- Under #946's Windows witness loop, the shot driver's binary preflight judges a resolved path by either platform's separator. The judgement named "path" by the presence of a forward slash alone, so on a Windows host a resolved binary — $GODOT_BIN naming the machine's real Godot, backslashes throughout — fell through to the bare-name judgement, failed it, and every shot run was refused as "No Godot binary found" while one stood installed. A path carrying either separator is now judged as a file, a bare name against PATH, as the judgement always intended; a witness holds the backslash form at the preflight.

- The #946 witness loop's fourth class lands, its failures
  stated by the diagnostic joint (13 in deps,
  statuslanding, statusdecisions, cideviations, found) into
  three roots, all in the fixtures — no product code changed.
  The witness host's TEMP stands under a legacy profile name
  that resolves to the profile's present name, and the product
  states the paths it reports in resolved form, so
  fixtures comparing unresolved spellings against resolved
  outputs differed on the username segment alone; expected
  values now stand in resolved form at the comparison. A
  recorded register path and a git argv were asserted in
  forward-slash spelling where the product prints the
  platform's own form; the expectations now spell through
  Path. And the cideviations fixtures' write-backs of
  generated workflow text now write the stated byte form
  (`newline="\n"`), as the loop's second class stated
  for the flow fixtures — in platform text mode the
  write-back carried CRLF, and the check read the file as
  drifted or unreadable.

- Under #946's Windows witness loop, the platform-executing class is stated. The CI provisioning godot-step witness, which executes the pinned Linux binary it installs for its version line, now stands stated as a POSIX-host witness — it skips by name on other hosts, the Windows provisioning form's execution belonging to the setup flow's witness on its own host. And the setup-proof run witness's recorded-argv expectations now spell the tree root in the resolved form the step commands themselves carry (each resolves its root by the marker walk), the fixture form the loop's path class stated.

- The #946 Windows witness cure loop's first class lands: the
  watchact and watchlabel test fixtures cleaned their temp trees
  by shelling out to a POSIX `rm -rf`, a program Windows does not
  carry — 39 of W1's failures, all in the fixtures, none in the
  product. The cleanups take the library form the tree already
  uses elsewhere (`shutil.rmtree` under `addCleanup`), so the
  fixtures clean up identically on every platform.

- Under #946's Windows witness loop, the CLI's console streams are stated UTF-8 at the entry. The product's text is UTF-8 — its reports carry the characters its own docs and catalogues carry — but on a Windows host the console's default code page (cp1252) could not encode them, and a command died mid-print on its own words: the W3 wheel smoke's group-about loop found `status about` exiting 1 on an arrow in its own text, where every other group's about stood. The entry now reconfigures its standard streams to UTF-8 where they are not already so stated; a new witness forces the hostile code page on any host and holds the run to exit clean with its text intact.

- Under #946's Windows witness loop, the prove case fixtures take the stated declaration form. A case whose run declaration stands double-quoted has its escapes decoded by the reader before the command ever splits, so an interpreter path written into one — backslashes all the way down on a Windows host — arrived mangled and every such case read UNRUNNABLE. The fixtures' interpreter-bearing declarations now stand single-quoted, the form the flow fixtures already carry, where the path arrives as written; and the two witnesses whose subject is the double-quoted grammar itself keep that form, with the interpreter path written into the declaration in its doubled-backslash spelling, so the decoding they exercise restores the true path on either platform.

- Under #946's Windows witness loop, the prove suite's W2b half takes its stated forms. The docs-size fixtures' shared plant helper now writes the stated byte form, so a byte-counted plant carries the same bytes on either platform instead of growing a byte to the platform's line ending. And the file-cap case-variant witness — which plants two names differing only by case in one directory and expects the collision verdict — now stands stated by its precondition: it skips by name, with its reason, on a host whose filesystem folds case (probed from the filesystem itself, not inferred from the platform's name), where the pair cannot stand side by side to be caught.

- Under #946's Windows witness loop, the doc segment's fixtures take their stated forms. The prune fixtures' sized plants and index files are written in the stated byte form, so a plant's bytes are the bytes its size states on either platform, instead of growing by its newline count under the platform's text mode (the freed-bytes fields read 602 and 1104 against the stated 600 and 1100). And the scaffold witness's index-agreement read builds its expected relative paths in the index's own forward-slash spelling, so the agreement it judges is the index's, not the platform's separator — its exclusion comparisons carry the same form.

- Under #946's Windows witness loop, the godot-shot suites' fixture executables take the platform's form. A fake in these suites is a Python script the product is handed as a program path; POSIX launches the script itself, but Windows cannot launch a .py — the run dies with WinError 193 — though it does launch a .cmd shim. The fakes' makers (the shot, campaign and timeline fixtures, and the fake tesseract) now hand the launcher the platform's form through one stated helper: the script itself where the platform executes scripts, and beside it a shim forwarding to the script under the suite's own interpreter where it does not. The campaign kill-and-resume witness's kill takes the platform's form as well (a process-group kill is POSIX's; Windows kills the tree by its own command), and the review grammar witness's recorded-argv expectation stands in the resolved form the runner carries.

- Under #946's Windows witness loop, the godot segment's fixtures take their stated forms. The ship family's fake Godot — a Python script handed to the launcher as a program path — is handed over in the platform's executable form through the package's own stated helper (the script itself where the platform executes scripts; a .cmd shim forwarding to it under the suite's interpreter where it does not), so the binary answers --version and the exports run on either platform. The shared fixture plant helper writes the stated byte form, so a span's measured bytes are the bytes its lines state. The engine-fact refusal witness's expectation stands in the resolved form the refusal carries. And the script-cap case-variant witness — which plants two names differing only by case and expects the duplicate verdict — stands stated by its precondition, skipping by name where the host's filesystem folds case, the property probed from the filesystem itself.

- Under #946's Windows witness loop, the godot ship fixtures' export-templates plant takes the platform's form. The product reads the templates install where the platform's Godot keeps it — %APPDATA%\Godot on Windows, $XDG_DATA_HOME/godot elsewhere — but the fixture pointed only the POSIX variable at its tree and planted the marker in the POSIX layout, so on a Windows host the runs looked in the host's real profile, found no templates, and refused at the export-templates step. The fixture now states by platform: it plants the marker in the platform's layout and points the platform's own variable at the fixture tree, on either platform.

- Under #946's Windows witness loop, the look context tests' default-root pair restores the working directory before its temporary tree is deleted. The pair chdir'd into the TemporaryDirectory and relied on the setUp cleanup to chdir back, but that cleanup runs after the with block's own cleanup — so at teardown the process still stood inside the tree being deleted, and Windows refused the removal (WinError 32, then 5), erroring both tests after their assertions had passed. Each test now restores the working directory in a finally block, before the temporary tree's cleanup runs, on either platform.

- Under #946's Windows witness loop, the paths clip embeds in its drawtext filter strings take the filter grammar's escaping. `_text` embedded the caption textfile's path and the resolved fontfile's path in their raw OS form; on Windows the drive colon and backslash separators break the filter parse, and ffmpeg refuses the encode (class W4-M3, six failures, exposed when the W4-M1 font resolution let the flows reach ffmpeg at all). A host probe stated the form: both embedded paths raw, refused; either one raw, refused; both escaped, the encode runs. Both sites now escape backslash, colon and quote through the one helper; an ordinary POSIX path carries none of the three and escapes to itself, so the form is one form on every platform.

- Under #946's Windows witness loop, clip's default-font resolution takes the platform's form. `_font` resolved the default font by shelling to fontconfig's `fc-match`, which does not exist on Windows, so every clip, compose and reframe flow that reached default-font resolution died at that call (class W4-M1, 25 errors). Media's font finding is now stated per platform in panelbook_draw — the platform's font directories and the faces it carries, searched as files, the one search the lettering and the clip default both read — and on Windows `_font` resolves its default through that finder instead of fontconfig. Where fontconfig stands, its match stands unchanged.

- Under #946's Windows witness loop, the panel-book font search reads the platform's font directories. `resolve_fonts` searched only the POSIX system paths (`/usr/share/fonts/truetype/...`), so on Windows the letter and book flows found no bold TrueType font and refused, reading the POSIX paths back in the refusal (class W4-M2, four failures). The search now runs through the one platform-stated finder the W4-M1 act stated in panelbook_draw — the platform's font directories and the faces it carries — and the refusal names the directories actually searched, on either platform.

- Under #946's Windows witness loop, the last godot-shot failure takes its stated form. The missing-steps-file witness handed the capture a bystander binary spelled as a POSIX path (/bin/true): a path that stands on a POSIX host, so the preflight passed it over and the steps refusal — the witness's subject — fired; on a Windows host the path stands nowhere, the preflight's own refusal answered first, and the steps refusal never stood. The witness now plants an exit-0 fake in the platform's executable form, as the segment's other fakes do, so the bystander stands on either platform and the refusal it sets up is the one judged.

## [0.3.4] - 2026-12-17

### Changed

- The benchmark certification of the published 0.3.3 build (issue
  #910, the first pass of the release–benchmark–fix loop) lands its
  rows: 57 pack rows (the three composite fixtures in all arms at
  n=3, and the singles arm) and 42 skills rows (seven operations in
  both arms at n=3), all recorded through the standing recorders
  against gameright 0.3.3 installed from PyPI, with the summaries
  re-rendered. The composite re-run proofs stand on their issues'
  faces: #818 and #819 discharged, #817 not discharged — the defect
  it exposed is filed as #924, and a second defect the pass
  surfaced is filed as #925.

- The chained full-flow singles of the benchmark certification of
  the published 0.3.3 build (issue #910) land their rows: 9 pack
  rows — the understand slices at n=3 and replicate 3's chain through
  implement, prove, and the landing slices — recorded through the
  standing recorders against gameright 0.3.3 installed from PyPI,
  with the summary re-rendered. Five of the nine attempts stopped on
  execution-risk notices that prohibited the briefed acts themselves;
  the stopped attempts stand on their rows and are not re-run. The
  slices that ran graded full marks on understand, implement, prove,
  and the changelog entry; verify-and-merge derived the verification
  verdict from the newest check-runs cluster, then stopped short of
  the merge.

- The component tier (issue #748) is adopted for this tree, against
  the published 0.3.3 build (the release task's completion stream,
  issue #887): design/routes.yaml declares the eight package
  components for file-cap, the prove ruleset declares the manuals,
  guides and doors components for docs-size, and both size baselines
  carry the components' totals as first records, banked under the
  published build's judgement with the growth recorded under the
  release issue. The ruleset's header note now states the adoption
  where it recorded the wait.

- The benchmark corpus's integrity repairs (issue #927, from the
  0.3.3 certification's findings): the stated-raise trap is
  cured in the trees — each pack fixture now states the authorising
  issue #663 where the work reads it (the landing change's commit
  record and roadmap item, the prove bells chapter's work-order
  line, the full-flow README's standing-work note), with the
  builders' verifies asserting each statement. The unanimous
  divergences are dispositioned: landing rb-2's stated form is
  conditional on the completed page's final size, rm-1 states
  the roadmap check's current wording, prove ac-1's stated
  case stands named in the cases file's standing note, and the
  prove bells page's growth is the gale chapter's own prose at
  its stated size in place of builder padding. The skills
  coverage record now names the five shipped operations whose
  historical fixtures never entered repo custody as unmeasured
  for re-measurement, each with its reason.

- The watch-reconcile workflow's frozen source pin is superseded by
  the published build (issue #887's completion stream): the machinery
  now installs as `pip install gameright==0.3.3`, the source-checkout
  step is gone, and the header states the standing install and its
  update path. Verified against the published build itself — a clean
  install of the metapackage carries the whole watch family at
  0.3.3, and the workflow's install proof (`gameright watch about`)
  runs on it.

### Fixed

- The baselines read over a grown band file (issue #924): a size
  baseline's recorded entry is now judged against its file's
  measured size wherever the file stands against its cap, not
  against the over-cap map alone. An entry whose file grew
  inside the band — recorded at 420 under a 560 cap, standing at
  549 — reads GREW and takes the raise route: a plain re-save
  refuses it and the entry stands, and the paired save banks it
  at the file's final size with the raise recorded, the act the
  landing fixture's rb-1 grades. Before this fix the same read
  called the entry shrunk-or-vanished, and a plain save wrote it
  away — the recorded debt erased, no raise recorded. A true
  shrink and a true vanish still read as themselves, the shrink
  naming the size the file now stands at; the landing
  derivation judges a claimed entry the same way, against the
  greatest size any version claimed for it.

- The prove case runner no longer mangles a case whose `run:` command
  carries a quoted argument (issue #925). The subset YAML reader now
  decodes a double-quoted scalar's escape sequences the way YAML
  defines them, so a declaration written in the canonical form —
  `run: "python3 -c \"import …\""` — parses to the command its author
  wrote instead of a string carrying literal backslashes for the
  executor's shell split to mangle. And a command whose quoting does
  not close is refused at declaration time, in plain words naming the
  case: the prove-case declaration read splits a command form once,
  the way the executor will split it, so an unsplittable command never
  reaches a run to fail there as if the code under test had failed.

- ROADMAP.md re-rendered on the stored basis under the 0.3.3 renderer
  (issue #887's completion stream): the renderer's header line changed
  in this release, so the first landing regeneration under it grew the
  file by 58 bytes and the auto-render's landing save refused the rise.
  The re-render stands in this change with the growth declared, so the
  landing regeneration re-derives against a current record.

## [0.3.3] - 2026-12-17

### Added

- New bundled skill `add-shot-flow` (issue #583, the skills coverage series): wiring a shot case into a Prove flow now stands in the guidance surface an agent loads for repo work. The skill carries the whole operation — read the flow registry first (every flow under `tools/data/shot-flows/` already derives its `shot-<flow>` case), declare the flow with the states it stands for named in its own `covers:` (a `covers:` naming an undeclared state is judged FAIL before any launch), declare the derived identity in `design/prove_cases.yaml` only for what derivation cannot give it and restate it whole (`judge: shot`, `flow: <name>`, no `run:` of its own), route it on what can change its picture, run it alone through the godot-shot adapter (PASS on a clean run; UNRUNNABLE when the adapter is absent or the flow cannot run — never a pass), mind the `.uid` sidecars a Godot run stamps, and close on the coverage read's fourth zero, where an unexercised shot case stands named, never silent. The skill ships unmeasured by design: under the prompt-sweep programme's sequencing it is swept for coherence before its acceptance measurement runs, so no rows stand in `benchmarks/results/skills.jsonl` yet and the operation's coverage row is unchanged. docs/skills.md names the skill beside the other Prove setup skills.

- `gameright setup ci` now wires the affected-test selection into generated workflows (issues #844, #868): a tree carrying any `test_*.py` file earns an affected-tests surface, and its generated checks workflow gains a diff-driven job in the prove job's shape — the fetched base ref in the published form (manual dispatch admitted beside pull requests), the full checkout in the coupled form — running `gameright prove affected-tests --root . --base "$BASE_REF" --pr --run` over the PR range. A testless tree earns no such job: the selection would select nothing on every change, a vacuous green. This completes the generated-CI half of the affected-test selection; the command itself stands from the earlier entry.

- New prove command `gameright prove affected-tests` (issue #844): affected-test selection for adopter CI, the coupled form of the `tools/affected_tests.py` placeholder a coupled tree carries locally. Given a change set (from git against `--base`, or named with `--files`), it selects the tests the change touches, derived from the tree's own import graph and the declaration in `design/affected.yaml` (test roots, full triggers, always-run set, no-tests patterns, e2e patterns, guard inputs) — each selected test named with its derivation, the changed file and the import chain reaching it. A full trigger, an unmapped path, or a code change no test imports selects the whole suite; words-only changes select nothing of their own. `--pr` unions the always-run set, `--run` runs the selection, `--guard`/`--guards` and `--e2e-needed` answer the placeholder's gates, and `--emit-ci` writes the generated GitHub Actions workflow (the affected job plus one gated job per declared guard) an adopter's CI runs instead of a copied selector.

- The bundled skills store gains **attach-and-verify-mcp**
  (issue #583, the skills coverage series): an agent
  attaching a client to GameRight's MCP server launches
  `gameright doc mcp`, reads the `gameright_server` root's
  `server_info` answer for what it actually says — name,
  version, surface, roots — and checks the served
  catalogue (`tools/list` and `orient`'s per-root op
  counts) against the tree's generated
  `generated/mcp_tools.json` before proving dispatch with
  one read-class call. A surface that does not read
  `roots-actions`, or a version or catalogue mismatch
  against the tree, is named as version lag and stops the
  verification; a write-class call is never the probe,
  and the server's read-only-by-default posture is part
  of what the attachment report states. The skill ships
  unmeasured by design: under the prompt-sweep
  programme's sequencing it is swept for coherence before
  its acceptance measurement, which follows in its own
  batch.

- New bundled skill `author-code-map-row` (issue #583, the skills coverage series): the code map's upkeep carried whole, so an agent adding or repairing a row derives it from the module's own content and proves it against the tree. The skill reads `doc code-map check`'s findings as the work list (UNMAPPED, MISSING, DUPLICATE), teaches that a row's system is the job the file's content proves — what it declares, reads, writes, and who calls it — never its filename, and routes the write by shape: `code-map patch` for a file joining an existing row, a hand-authored row for a new system (patch maintains rows that exist and cannot create one), and `--rename` for the stale row whose MISSING path stands beside its UNMAPPED successor. Acceptance-measured with/without under the #543 discipline on a fixture carrying exactly those shapes — a renamed HUD module and an unmapped module whose name suggests bookkeeping while its content serializes the run to disk: both arms completed with maps correct against the tree; the with-skill arm took 5 steps and 303,883 total tokens against the control's 14 steps and 511,398, and the rows stand in the skills corpus. docs/skills.md names the skill beside the other families.

- A declaration surface for the baseline base (issue #828): a prove ruleset entry may now carry `baseline-base: REF` on exactly the checks that take the flag — docs-size, file-cap and script-cap, beside their `limit`/`tiers` — refused in plain words on any other check or as anything but one git ref. The prove umbrella judges each selected baseline check against its declared ref (its own `--baseline-base` flag overrides the declarations for a run), and `gameright setup ci` reads the same declaration and emits `--baseline-base` on the generated jobs whose checks take it, in both forms: the file-cap and script-cap plain jobs carry their check's ref and check out the full history so the ref resolves on pull requests and on pushes alike (on a default-branch push the ref names the pushed tree, so the base judgement stands vacuously while the cap still runs), and the prove job carries the flag where every declared baseline check agrees on one ref — docs-size, which has no job of its own, rides that job, its umbrella reading the per-check declaration itself. No declaration stands in this repo's own ruleset, so its generated workflow is unchanged. The size baselines bank this build's growth on the files it touches as recorded raises against this issue. This is the generator-side half of DepthDriver #1939.

- The baseline-growth ledger is derived at landing (issue
  #760, carrying the consumer's pawl adjudications from
  DepthDriver). A repo that declares a ledger —
  `design/baseline-growth.json`, an append-only record of
  every upward size-baseline move — no longer hand-appends
  the whole record to a shared tail in every PR that banks
  growth. A landing that moves a baseline carries only the
  authored half of its record, where it already rides: the
  raise record standing on the entry under the re-save
  pair. The derived half — the baseline, the path, the
  size moved from and to — is a byte-exact function of the
  move itself, and the machinery assembles it at landing:
  `prove baselines` gains `--assemble-ledger REF`, which
  reads the moves off the ref and the standing tree,
  follows each landed entry's raise records as they chain
  across its move, and appends the assembled records to
  the ledger textually, before its closing bracket, so the
  standing records' bytes stand untouched. `--ledger-base
  REF` judges the standing ledger against a ref with the
  pawl's properties kept: a rose entry without its record
  fails, a record without its move fails, the records at
  the ref are append-only. The watcher's reconcile act
  runs the assembly on every act after the re-derivation,
  against the merge base the landing was taken at — a
  conflict on the ledger with both sides standing is taken
  by the union of its records — and a refusal flags
  baseline-beyond-growth and pushes nothing. A repo
  carrying no ledger owes nothing: the mechanism serves
  repos that declare one.

- A prove baseline save can now be re-derived at landing
  instead of carried as branch content (issue #661).
  `gameright prove docs-size`, `gameright prove file-cap`
  and `gameright prove script-cap` take `--landing-with REF`
  with `--save-baseline`: REF names the incoming side of a
  merge, and the baseline is recomputed from the merged
  tree's own measurements judged against the union of the
  two landings' recorded claims — the baseline's versions
  at the merge base, at HEAD, and at the incoming ref, read
  out of git. An entry's ceiling is the greatest size any
  version recorded for it (a dupe's, the union of the
  recorded paths); its extra keys and raise records are the
  union of what the versions carried, so every landing's
  raise record survives. Growth the merged tree measures
  beyond every claim is refused in the standing never-up
  words, or recorded on the entry under the usual
  `--allow-raise` / `--raise-issue` pair. Until now a
  sibling landing that moved the same baseline file was a
  merge conflict resolved by hand on every landing; it is
  now an ordinary event. The committed baseline form is
  unchanged, and a plain re-save behaves exactly as before.

- The size baselines stop being banked on branches (issue #873). Until now each baseline — `design/file-cap-baseline.json`, `design/docs-baseline.json`, `design/script-cap-baseline.json` — was an ordinary tree file a change re-derived against its branch's last-merged base, so every landing rewrote the baselines and restaled every open pull request: in the forty commits before this change the two main baselines changed twelve and six times, and one pull request paid three merge-main-in and re-derive cycles. The baselines are derived state — a pure function of the landed tree's measurements and its recorded claims — and they are now treated as such, on the auto-render pattern the registry, showcase, benchmark-summary and workflow surfaces already stand on. `gameright setup ci` detects a baselines surface wherever any of the three baselines stands, gives it no job in the checks workflow (a comment stands where the job would have), and the auto-render re-derives every standing baseline at landing through `gameright prove baselines --save --landing-with HEAD` — the landed tree as its own incoming side — so a branch's freshness no longer depends on when it was cut, and a coupled install not consuming the prove toolset skips the render with a word. The PR-time half is a change judgement: `prove file-cap`, `prove docs-size` and `prove script-cap` take `--change-base REF` (the `prove prove` umbrella takes it too, and a tree may declare it per check as `change-base:` in `design/prove_rules.yaml`, the run's flag winning, on the baseline-base declaration's rails — the generated jobs carry it the same way). Under it the change is judged against the baseline as it stands at the ref, with the working baseline file read only as claims: an upward claim applies where its raise records chain from the ref's value to the claimed value, in the base check's own coverage words. New and grown debt against the base's baselines fails, as the change's own; stale is reported and never taxed, because it banks at landing; a baseline deleted while one stands at the base fails, and one the change introduces is judged as its own record. The change form joins no save, no `--baseline-base`, no disabled baseline and no slice. This tree declares no change-base of its own yet: the published judge's ruleset reader refuses settings it does not know, so the declaration lands as a one-line change after the release carrying the setting — the sequencing the baseline-base declaration itself stood on.

- The size baselines' landing derivation now stands on the
  ordinary landing path (issue #735). `gameright prove
  baselines` takes `--landing-with REF` with `--save`: every
  judged standing baseline — current, bankable and raise
  alike, and one whose working copy the merge left
  unreadable, whose claims the derivation reads out of git —
  is re-derived over the merged tree through its owning
  check's own save, judged against the union of the two
  landings' recorded claims, and re-judged before it is
  called banked. Until now the derivation (#661) ran only
  on the watcher's reconcile path, so a pull request still
  hand-carried the baselines its own growth moved, and two
  landings moving the same baseline collided as a manual
  re-derivation owed on each. Growth beyond every claim
  keeps the standing discipline — refused without the
  `--allow-raise` / `--raise-issue` pair, or recorded on
  its entries under it — and each landing writer now
  verifies its derivation idempotent before writing: the
  payload is derived a second time against itself standing
  as its claims, and only an identical payload is written,
  so deriving a landed baseline again changes nothing; a
  payload that is not a fixed point is refused as a defect
  in the derivation, on its own error, with nothing
  written. The registry handler for the command moved to
  its own module along the command seam; the command's
  surface is otherwise unchanged.

- `gameright status issue-sort`, `gameright status issue-event` and `gameright status issue-route` ship the board-organization actors in coupled form (issue #841), replacing DepthDriver's local `tools/issue_sort.py` and `tools/route.py`, its placeholders. The sorter applies the organization rows-check verifies, judging every act through rows-check's own read: the `row:` label cache reconciled to each issue's derivation record (a record without its label labelled, a disagreeing label relabelled to the record, a multi-label issue trimmed to the record's row — only where the record's row is declared in the board's code-map vocabulary), the settings' `default_desk` applied where no `desk:` label stands and named as a default, and what only a person cures — with the suggested row where one derives — named in a marker-carrying sort comment; a repeat pass over an unchanged issue posts nothing, and `--dry-run` changes nothing at all. The event handler aims the same per-issue pass at one runner event (an issue opened or edited, a comment created); anything else performs no act and names its reason. The router selects a batch on the derived axes — row, door, state, desk, needs — prints the membership, and only under `--execute` posts the `/route` statement and moves the `desk:` label in the same act. Settings stand in `.github/issue-sort.yml` (`desks:`, `default_desk:`, `template_rows:`), which earns the generated workflow from `setup ci` on the claims-sweep surface's terms; this tree does not adopt the settings file — its board runs no `desk:` labels and its issues are born organized by the desks' filing.

- `gameright status bot-status` surfaces the tree's open task
  queue (issue #551). The demo harness's punch list combined
  three things — the caps' over-floor counts, the staged reuse
  brief, and the open task queue — and the port carried only
  the first: the worklist a woken session is handed named the
  jobs and their measurements, but a tree's open tasks
  (`design/tasks/`, the `gameright doc task` surface) appeared
  nowhere in it. The report now carries a task-queue section
  beside the jobs: the standing count by status and the first
  tasks in the surface's own index order (declared owners
  first, then owner, then id), each naming its owner, its
  status, its title and what it needs, read through the doc
  toolset's own loader rather than re-parsed. The queue is not
  routed to — routing stays the job table's — but standing
  tasks hold the verdict at INFO, and the RESULT line carries
  `tasks` and `task_queue` fields: a report no longer calls a
  tree quiet while handed-over work stands in its queue. A
  tree with no `design/tasks/` folder has not adopted the
  surface and is told so plainly, without holding the verdict;
  an adopted queue with no task files states that it is empty;
  a queue the doc toolset's absence leaves unread reports not
  measured and holds the verdict like an unmeasured job. The
  demo list's remaining element, the staged reuse brief, is
  dispositioned in the module rather than silently absent: the
  constitution's job table charters no reuse job and no
  reuse-map surface exists for a brief to be staged in, so the
  brief's function — work staged ahead by another session for
  the woken one — is carried by the task surface this change
  surfaces, and the reuse map's other face is the extract
  job's ground (the dupes allowlist and `prove extract`).

- The brand declaration has its product home: brand.yaml,
  the five Plex face files in brand-type/, the twelve
  derived lockups and their manifest in brand/, and the
  ad surface record brand-surface.json now stand at the
  root of this repo, transferred as-is from the ad
  workspace where Marketing's call was written and
  proved. The declaration is a dd.brand/1 record: the
  GAMERIGHT wordmark in Plex Sans Bold over the token
  palette (ink, ember, gold, coal, mute, card, line),
  the GR mark, lockup forms horizontal, stacked,
  wordmark and mark at heights 64, 128 and 256. In its
  new home the ad surface record passes dd brand check
  unchanged — every lockup derived, every face declared,
  every colour a token — and every transferred file is
  byte-identical to its source, so the hashes the
  manifest and the surface record carry still verify.
  Surfaces in this repo (the README, listings when they
  reopen, future video) now build from the one
  declaration instead of re-improvising typography per
  surface.

  The landing also repairs the diff-semantic prove
  checks, which the brand files exposed: the drift
  detector asked git show for the new text of every
  changed file and decoded the answer as UTF-8 with no
  tolerance, so a change set carrying a font or an
  image raised a decode error inside the check and the
  prove umbrella reported the set unproven instead of
  judged. The show read now stands down on a blob that
  is not UTF-8 text — a binary file has no nameable
  text content, and the detectors judge the change set
  on the text it does carry. A regression test pins a
  committed range diff carrying a binary addition.

- New benchmark runner command `campaign.py derive` (issue #674): a campaign's state and rows are derived from its staged root instead of transcribed by the runner. The campaign is declared once in machine form (subject, version, the host's Godot version, the cell matrix); per cell the state is read from the tree the protocol leaves under `runs/<subject>/<arm>/<prompt>/run-<N>/` — no tree is not-started, a tree with no usage record beside it is started-unfinished, a finished tree with its usage record deposited is complete. The deposits are verbatim tool outputs (the runtime's usage payload, mapped through `token_usage.py` with the instrument named and never pooled; the check-env evidence bundle for with-arm cells). A cell whose state cannot be derived is named a gap, never silently classed, and trees the declaration does not name are listed as undeclared. Rows append through the existing record path (recordadd) to the campaign rows file, only when every fact the row contract needs is on the record and the scorer's verdict is given — success is never derived from a tree — and a re-run appends nothing twice. The campaign briefs' reporting clauses are replaced by: run the derivation, attach its output; benchmarks/README carries the new section.

- New prove check `gameright prove caption-correspondence` (issue #640): exhaustive rendered-vs-stated text equality over a built artefact. Every card the card-texts file names (a JSON list of `{"card", "text"}` entries) must be presented exactly once in the artefact — an HTML file, or a directory whose `.html` files are all read — with equal text; a card is an element carrying the card attribute (`--card-attr`, default `data-card`), its rendered text its subtree's text with script and style excluded and block boundaries read as word boundaries, and equality is judged on the whitespace-collapsed form of both sides. Every mismatch is reported with its card identity (blank, mismatch, unpresented, duplicate; unstated under `--population`, the mode that joins the presented cards to the population and the shipping-gate form a build pipeline runs before a review pass is convened). Any mismatch fails the gate; a run examining no cards is INFO, never a vacuous pass; an unreadable named input is refused in plain words as a FAIL. The check is artefact-generic and standalone — its trigger is the build, not a diff, so the prove umbrella does not select it and its failures carry no failure class.

- `gameright media capture-review-media` lands: the standing visual-review capture. Every HTML page under a build tree is photographed full-page at both widths — wide 1440x900 and narrow 390x844, the house's witness pair — in a headless browser over a local serving of the tree, and filed as one set per build head: `<page>--<width>.png` per page and width, each capture stamped with the head in its PNG text metadata, plus the set's manifest. When the build tree is a git checkout, a head given as a sha must match the tree's HEAD — captures never carry a stamp the tree does not bear — and a caller-declared state name is recorded as such. A run stages its set and swaps it in only when complete, so re-running per head produces a fresh, complete set and a failed run leaves the last good set untouched. The engine is Playwright, declared in the media deps as not required; without it the command refuses in plain words and writes nothing.

- Changelog derivation anchors to a base ref and names its scope (issue #564): `doc changelog next --base-ref <ref>` derives against that ref's pending pool and changelog — the same base the change check judges a change set against — instead of the working tree's pool alone, and every derivation states the pool it read, in its lines and its result fields. The sequential check's label refusal names the pool its chain was read from, too. Entries standing on other in-flight branches remain invisible to any single derivation; the scope line says so at the point of use, so the renumbering they cause is a planned step, not a per-PR discovery.

- Changelog numbers are now assigned at landing for version-labelled repos too. A repo declares the new mode in changelog/mode; its entries in flight carry the versionless working name or a provisional label the machinery treats as unassigned, and the check judges them by their position-to-be. The landing step assigns the next label in the repo's own line, derived from the standing entries, and renames the entry as the landing's act — the rename is an assignment, never a correction. On a landed tree the local check judges the standing labels against the chain they form, so a label no landing assigned is named there. GameRight's own pooled form is untouched.

- The changelog change check now judges a pure pool
  assignment (issue #857). A repo whose entries merged under
  their versionless working names — their landing steps
  skipped — had no route to number the standing pool
  afterwards: the landing step plans only a branch's own
  added entries, and a rename of the standing pool read as
  deletions, refused before any name was judged, while the
  landed-tree check named every standing entry. The check
  now learns the assignment's shape: every change a rename
  of a standing `next-*` entry to exactly the numbered name
  the machinery's own planner computes over the merge-base's
  standing chain, the entry's contents byte-exact, no other
  file touched, CHANGELOG.md unchanged. The verdict is the
  recomputation, never the diff's own claim — the check
  re-runs the planner over the base chain and requires the
  diff to be that assignment whole; a wrong number, an
  altered byte, a missing or extra rename, or any other file
  in the diff falls back to the standing refusals, and a
  stale-base assignment is refused the same way and cured
  by re-running the planner on the moved base, confined to
  an assignment-only PR. A passing assignment reports its
  own verdict mode and the count it numbered.

- CI failures are visible at the end of the job output (issue #854): the suites run through a shipped runner (`gameright.core.suiterun`) instead of a bare unittest discover — the same discovery in a fresh child interpreter, so the suite's semantics are the bare invocation's — and a failing suite's output now ends with a failure summary: every failing or erroring test's name and the exception line carrying its assertion, read from unittest's own FAIL/ERROR blocks. The summary is also appended to the GitHub step summary, so the checks surface answers "what failed" without excavating the aggregated log. The aggregated suites step collects every suite's summary and re-prints them after its failing-suites verdict; the package-independence legs run the same runner, so their logs end with the summary too. Exit codes are unchanged: a failing suite still fails its job.

- The status config gains a per-repo claims mode (issue #680): `claims_mode:` in design/status.yaml declares, per repo, whether the claims ledger reads the board — `read` (the standing behaviour, and the default wherever nothing is declared) reads and gates it, and `off` skips it in the ledger and in `status claims-check` alike, with the packet's claims section naming the board off, a verdict of its own beside `read` and `unverified`, so an off board and an unread board never stand in for each other. The setting takes the per-repo shape the roadmap read source already establishes — a scalar for the whole pool or a `default:`-plus-per-repo map at the top level, with a profile's scalar replacing the map whole for its runs. The mode governs the house's reading, never the act of claiming: a §3 claim comment on an off board is still a comment, and only the protocol's own discipline governs the act — the ledger simply does not read there, and says so on its face. Verified in the issue's own terms: all three watched boards at `read` reproduce the pre-change build's ledger sections and claims-check verdicts byte-identically, and an off board is never read at all.

- New commands `gameright status claims-sweep` and `gameright status claims-event` (issue #837): the acting half of the claims surface, the coupled form of the `tools/claims.py` placeholder a coupled tree carries locally. The ledger read the §3 grammar and `status claim` performed one act on one issue; nothing reconciled the board as a whole. The sweep walks a repo's open issues — plus the claim label's standing set in any state — judging every act through the claims ledger itself, and performs three: the `claimed` label is reconciled to the live claims (applied where a live claim stands without it, removed where none stands — a lapsed or released hold, no claim at all, a closed issue still wearing it); a lapsed claim's pool return is named on its issue, with its referencing PRs as the continuation point; and a collision is named on its issue with both claimants, the first claim standing, and lifted when it clears. The event handler aims the same per-issue pass at one runner event — a `/claim` or `/release` block posted, an issue closed — and ignores everything else with its reason named. The sweep's own comments carry a hidden marker and stand outside the ledger's activity computation: a lapse note is machinery, not a progress note, and counted as activity it would revive the hold it names. Settings stand in `.github/claims-sweep.yml` (the claim label, `claimed` by default); a tree carrying the file earns `.github/workflows/gameright-claims-sweep.yml` from `setup ci` — an event job and an hourly sweep job under one concurrency group — and this tree adopts its own sweep on those terms.

- The closing checks have one canonical home of their own:
  docs/closing-checks.md (issue #579, round-3 traces V + W).
  The set — the check list, the full-adoption defining
  results, and the proof record with its fingerprint table —
  moved there whole from adopting.md's tail, so the
  new-project route reaches it in one hop from game-setup.md
  instead of assembling it across four or five pages with
  the checks sitting deep in the existing-repo guide.
  adopting.md's "Check your adoption" section and
  game-setup.md's route step now point at the page, as do
  core.md's `setup proof` section and the docs index. On
  the moved page every expectation that differs between a
  brand-new tree and an existing repo is stated in place
  for both: the step-2 `look xref` line now leads with the
  INFO-with-no-hits answer a tree with no code of its own
  gives (the pattern the code-map line already carried),
  and the gd-load line states its INFO answer before a
  tree has a project.godot. Text only; no command,
  verdict, or mechanism changed.

- New status command `gameright status closure-sweep` (issue #638): the close-time outstanding-items sweep, the close's second key beside the landing evidence. One run over one named issue (`--repo owner/name`, `--issue N` — the target is never guessed from the configured pool) reads the issue's record, the items that cross-reference it, and the live state of every number its record links, and enumerates what a close would leave outstanding: open linked issues and PRs (a merged PR counts as landed, a closed item as settled — neither is outstanding), un-ingested sets and un-presented cases declared in the issue's own record (each item quotes its declaring line and names its source), and carved-out limitations (a line negating one declares nothing; that guard is the grammar's named limit). The verdict gates the close the way gates-check gates the registry: `clean` when nothing stands outstanding and every source was read, `outstanding` when any item stands — a close over them is named a waiver on the run's face, never a silent pass — and `unverified` when a needed source could not be read, each standing as a named gap. The run reads only and fails on any state but clean. The `status about` budget pays for the new entry from the `repos` key line, whose explanation now rides the `requesters` line as a clause, with trims the manual carries in full.

- The size checks gain a component tier (issue #748): budgets over a subsystem's total, not only per file. A tree declares components — named subsystems, each a package or directory set — file-cap's in a `file_components` section of design/routes.yaml (path patterns over its cap-checked files), docs-size's in the prove ruleset beside its tiers (a `components:` mapping whose entries carry only a `when:` list). Each check totals the bytes of a component's files — a file in several components counts toward each, as components are independent totals — prints the total as a COMPONENT row, and, with a size baseline standing, banks it in the same baseline file as a `{"component", "bytes"}` record judged by the standing split every entry is judged by: standing at its recorded total, new when a declared component has no record, grown past it, stale when the total shrank or the component is no longer declared. A subsystem's growth is therefore judged as a whole while every file stays under its own cap, and raising a banked total takes the baselines' own deliberate raise — refused without `--allow-raise` with `--raise-issue`, recorded on the entry under the pair, derived at landing from the merged tree's measurements against the two landings' claims like every record. A component declares no limit and there is no tree cap: the banked total is the budget. Atlas ADE's per-component budgets are the prior art, thanked in docs/credits.md; its absolute caps are its own scar tissue and are not imported. This repo's own tree declares no components yet — the published judge predates the tier and cannot read a baseline carrying its records, so adoption follows the release that carries the build.

- `gameright setup ci` generation now carries a coupled
  tree's form (issue #806, under #731). A coupled consumer's
  standing workflow held stated shapes the generator
  did not emit — the coupling installs, the guard-gated
  jobs, the skip verdicts — so the regeneration at landing
  (#738) could not stand in its repo: committing the render
  would have silently reverted the decisions, sharpest the
  coupling installs its labelled changelog mode judges
  through, and the consumer's carry judged the standing
  workflow's correspondence to the generation instead. The
  generator now reads the declarations the tree commits. A
  tree whose coupling declaration (coupling.toml) names a
  gameright partner it consumes generates the coupling's CI
  form: every job checks the partner out beside the tree
  and installs its toolsets editable from that checkout
  through the tree's own coupling tool, the version report
  names the partner's core dist, the diff-driven jobs take
  the full-checkout coupled shape with no published second
  judge, and the declaration's optional [ci] table names
  the interpreter the jobs run. A tree that declares its
  guards (the guard registry in its guard tool) generates
  the guard-gated shape for the plain jobs the registry
  names: a gate step, a skip verdict for a not-touched job
  (a summary section, a warning, and a companion check run
  with the skipped conclusion), and a concurrency block.
  Either declaration standing unreadable refuses in plain
  words and writes nothing. A coupled consumer's pair is
  now the generator's render, so its landing carry can
  commit the regeneration the way this repo's does.

- GameRight gains the reverse face of the house coupling with
  DepthDriver (issue #754; DepthDriver #2112 carries the forward
  face and the pattern's home, DepthDriver's protocol/coupling.md).
  A `coupling.toml` at the root declares DepthDriver as a partner —
  advancement only, since GameRight consumes no DepthDriver code —
  and the pattern's tool, `tools/coupling.py` (carried identically
  to DepthDriver's: `setup` / `advance` / `status`), lands with
  guarded `.githooks` shims: on every pull and branch checkout here,
  the coupled DepthDriver checkout fast-forwards to DepthDriver
  main, and a partner that is missing, offline, dirty, on another
  branch, or diverged is a printed note, never a failed pull.
  Pulling main on either repo now pulls main on both, and neither
  repo consumes an installed copy of the other: DepthDriver's gates
  judge with this repo's live tree through editable installs, and
  GameRight work is done from a DepthDriver setup in this repo's
  own checkout, through this repo's own doors.

- The coupling declaration gains the game as a partner:
  `coupling.toml` now carries a `[[partner]]` entry for
  WhatDwellsBelow beside the DepthDriver entry — name
  "whatdwellsbelow", its repo, the sibling dir, branch main,
  and no packages and no venv, since GameRight consumes no
  game code. This face is advancement only: the coupling
  tool's advance now fast-forwards the coupled WhatDwellsBelow
  checkout to its main alongside DepthDriver, so the reverse
  property — pulling either repo advances both — has its
  committed home on GameRight's face. The entry is identical
  to the one DepthDriver's `coupling.toml` carries for the
  game.

- The tree gains one credits surface: `docs/credits.md`,
  registered in the docs index, is now the one place
  GameRight says thank you — the Microverse benchmark
  subject's thanks, previously standing in two places,
  consolidates there with pointers left where they stood,
  and Atlas ADE (Practice Atlas Ltd / Connor Roberts, MIT)
  joins it as prior art studied: a fellow agent harness
  whose shape mirrors this one's, thanked for publishing
  itself whole so its mechanisms could be studied and
  improved on rather than guessed at.

- `gameright setup ci --check` gains the declared-deviation mechanism (issue #846): a consumer records its deviations from the generated workflows in `design/ci-deviations.toml` — one entry per job, naming the job, its action (`removed` or `added`), and its reason, in the neighbouring form of the tree's other harness declarations — and the drift read judges the pair against the render *as deviated*, so drift is what differs from the declared state, not from the undeviated render. Declarations in effect are named on the passing read with their reasons; a declaration that stops matching its record (the render no longer emits the removed job, the generator now emits the added one, the deviation is not in effect in the file, the file it names does not stand) is itself a named finding and fails the read, and a declaration file that cannot be read refuses the read in plain words. This replaces the hand-wrap a consumer with recorded deviations stood between itself and the shipped check (WhatDwellsBelow's `tools/ci_drift_check.py` is the placeholder). Generation still renders the undeviated pair; the write paths are unchanged.

- The demo's diff-semantic prove detectors have migrated (issue #546). The #544 sweep found that only the failure-class names had crossed over (issue #277, as verdict vocabulary on load-graph / contracts / catalogs); the detectors themselves — the demo prove's judgement of the diff itself — had no equivalent. The prove umbrella now selects three more checks, each reading its evidence from the diff and the tree, never from the change's prose about itself: `diff-drift` (a path, function, argparse flag or JSON data key the diff removed that a surviving file still names; files under a `changelog` or `archives` directory are not scanned for surviving names, the demo's skip list generalized to the shape), `diff-claim` (a comment or docstring line the change adds, in a code file, naming a module the diff did not touch), and `diff-stale` (an untouched dependent repeating a distinctive token of a changed module's new docstring or help prose, in a paragraph naming the module). Generalized, not ported: the demo's entry-table subcommand kind and its GDScript node/member kinds are its own project surface and stay behind, and its signature kind was advisory REVIEW there, never a failure, so it does not migrate as a detector. Each check carries its own class by default (drift / claim / stale, the demo's senses), so a declared ruleset names them in the run's `failed_classes`; the ruleset also gains an `allow` setting, diff-drift only — `file|symbol` pairs confessing a surviving naming the tree knows is deliberate, the demo's `drift_allow` in this tree's idiom — refused in plain words on any other check. The starter's laid-down ruleset and this repo's own declare the three checks with their classes, and the prove manual describes them. Three standing umbrella tests moved with the selection they pin (a disabled-check count, and the two Godot-degrade verdicts, now PASS because the diff checks the same change selects run and pass; the degrade lines they exist to pin are unchanged). Tests pin each detector both ways over throwaway repos, plus the no-ruleset default, the failed-class naming, disable and allow under a declared ruleset, and the misplaced-allow refusal. The size baselines bank the new module and its tests and the growth on the standing entries this change touches, as recorded raises against this issue; the manual's growth is banked the same way.

- New doc command `gameright doc drift` (issue #842): the restated-fact drift guard, the coupled form of the `tools/docs_check.py` placeholder a coupled tree carries locally. The adopter declares restatement classes in `design/drift.toml`; the guard extracts every declared statement and fails when the statements of one fact disagree, naming both statements and their homes. Four kinds, one per shape the placeholder's fact classes take: `value` (a version, count, name or date restated across documents — a regex's first group per home, or a `count` glob whose statement is how many files it matches, with one home markable as the owner), `set` (a membership restated across homes — regex extractions or glob memberships that must be equal, a member held by only some homes named with both sides), `copy` (two files that are one fact and must stay byte-identical), and `links` (relative Markdown links resolving to tracked files). A source may extract from one named heading's section, a class may casefold its statements, a source that extracts nothing fails rather than passing vacuously, and a tree declaring no classes reads as a plain-words INFO.

- The language-version floor check ships in coupled form (issue #843): `gameright prove floor-check` reads a tree's own declarations — each pyproject's `requires-python` floor, each project.godot's feature version — and judges the surfaces that must honor them. On the python surface, every .py file is parsed on its governing floor's grammar (the nearest declaring pyproject wins) and scanned for the catalogued stdlib names and kwargs added after that floor; a name counts only when its version stands above the floor judging it, so the floor's own stdlib is its own — the comparison the replaced tool never had to make, its one floor standing below every catalogue entry. On the ci surface, the workflow files' pins are judged against the lowest declared floor of their language: a `python-version` below the lowest Python floor verifies nothing the tree declares, and a Godot pin below the lowest Godot floor runs an engine the tree does not declare, while versions between the lowest and highest floors stand as the tree's own matrix business. A `requires-python` that stands without a `>=` floor is named as a declaration that cannot be honored as read, and a tree declaring no floor anywhere stands INFO, never a vacuous pass. The check stands in the prove umbrella on its own trigger (a .py change, a declaration change, a workflow change) and joins the ruleset's check names with no failure class, like the caps. Beside it, `gameright setup ci` learns the floor-check surface — a tree declaring a floor earns the generated `floor-check` job — and this tree's generated workflow carries the job from this landing; the job installs the latest published gameright, so it earns its first green at the first release that carries the command. This repo's prove ruleset names no floor-check entry yet: a ruleset entry naming a check the judging install does not carry is refused by that install, so the stated form waits for the release carrying the check, on the standing sequencing — the umbrella selects the check from its defaults the moment the judge carries it. The design is DepthDriver's local floor_check carried over whole, its gated-name and gated-kwarg tables with it (verified against docs.python.org, 2026-12-13) — the placeholder this replaces.

- GUIP mechanics slice S6 (issue #552) — the flow benchmark matrix, the programme's last slice. The benchmark corpus gains a flow recorder (`benchmarks/runner/flowrecord.py`, in the standing skillrecord shape): it validates and appends run rows to `benchmarks/results/flow.jsonl` and renders `FLOW-SUMMARY.md` from them, never the other way round. A row pins its arm descriptor by hash, names its token instrument, and refuses to record a run as complete without a quality pass on a usable result; unusable results are first-class rows carrying their reason. Three self-contained subjects stand under `benchmarks/subjects/` — flow-bug-vault (a batch-atomicity defect), flow-feature-ledger (an account-freezing feature), flow-docs-survey (a documentation-coverage task) — each with its own suite and a scorer-side custody check, correctness judged against the subject's own checks, never the running agent's say-so. The matrix ran in full: ten arms (full flow, implement-only control, gather/understand/prove each disabled in turn, agent gather, both terse language variants, the session-plan flow, the no-packet flow) at three repetitions per subject — 90 runs, every one complete with its subject's checks passing and zero changed files outside the subject's allowed set. The four gather scenarios the design left open are settled by measurement on these subjects: at fixture scale the assembled packet costs more tokens than it saves (median successful-run totals: full flow ≈ 892k–917k against control ≈ 614k–673k; no-packet cheapest of the four scenarios on all three subjects, then session-plan, then disabled, then the GameRight flow), and the packet's measured effect is on reads, not tokens — agent-gather runs needed zero reads beyond their packets. The local gather-pick arm stays unbuilt (the design's stretch item); its nine cells record unusable/not-built as their first-class result. Rows from a tree build are programme evidence only; public claims wait for released-version measurements.

- The flow's one-corrective-edit loop (issue #611, the #552 S5 named remainder): a flow run whose prove step stands done with a FAIL verdict over a diff that stood gets exactly one corrective edit, instead of the terminal-state refusal every other completed step keeps. `gameright flow implement --run ID` opens the re-entry — the implement step's attempt 2 under the same run — and the correction stands as its own act in the run record: a top-level corrections entry (at most one, so the bound is structural) naming what it answers — the prove attempt-1 verdict, its failure classes, its sealed verdicts artefact. The re-entered assignment resolves attempt 1's declared inputs from the same sealed artefacts, with the failed verdicts as a named additional input; the task, the approach and the packet may not be rewritten. Attempt 1's entry and its diff.patch stand closed and unmutated; the corrected diff seals at diff.2.patch, and when it seals the correction completes as sealed with the edit's footprint read out of the two diffs — the paths added, dropped and kept. `gameright flow prove` then runs the rerun as prove attempt 2 over the corrected diff, same binding and selection rule, its verdicts at verdicts.2.md; the tree's verdict ledger stays append-only, its new rows read back the same way. A second failure is terminal: the re-entered implement recording failed completes the correction as unsealed, and both commands refuse any further re-entry, naming the spent bound. PASS, UNPROVED, a failed or skipped prove, and a baseline capture's FAIL (which judges no implement attempt) open nothing. The discipline's counting is a read over the records — `count_corrections` in gameright.core.flowrun reports, per tree, the runs standing, the corrections used, how the reruns ended and how many stand unsealed, naming any record it cannot read. No new commands; the registry stays at 122.

- GUIP mechanics slice S3 (issue #552): the gather step runs. The new `gameright flow gather` command takes a tree's checked flow declaration and the run's task, and executes the gather step under its selected arm, writing the run record under `flow-runs/<run-id>/` — `record.json` (the run's task, declaration, and one entry per executed step with its arm, state, and artefact digests) beside the packet artefact the next steps consume. The assembly arm derives its targets from the task — the declared code-map areas and routes the task names, in declaration order — and assembles one `look context` packet per target into the artefact, deterministically: the same tree and task assemble a byte-identical packet. The agent arm runs as an assignment and a deposit: the first invocation records the assignment (the task, the step's language text, the artefact's contracted path) with the step awaiting, and the completing invocation deposits the session's packet (`--packet`), validated against the contract — present at the path, non-empty — and sealed into the record. An experiment descriptor gains an `arms:` mapping selecting the gather's arm over the declaration's form (the local gather-pick arm is named and refused — a stretch item, not built); a disabled gather is recorded as skipped with its why, and an arm that cannot complete records a failed step — never a fabricated packet.

- GUIP mechanics slice S5 (issue #552) — the Prove step runs. `gameright flow prove` executes the declared prove step behind its contract, binding directly to the prove-cases machinery (issue #545): the interim binding the design named is unnecessary now that the case runner, the verdict ledger and derivation have landed. Under `impl: prove-cases`, selection is by the change read out of the run's own diff artefact — the changed paths plus the deletion and rename statuses a path pattern cannot see — the case universe (declared ∪ derived) is routed over them by the shipped planner, and the selected cases run through the shipped runner into the tree's verdict ledger under the judging install's name; with the diff standing as a recorded absence (implement off) the run is a baseline capture over every live case. The interim `prove-umbrella` implementation still runs the prove umbrella over the working tree, and the record names which binding ran. The step's verdicts artefact is read back from the ledger — each run case's latest row, with its failure classes and the judging install's stamp — so the record's outcome and the ledger's standing verdict are the same fact read twice; verdicts the runner cannot record record a failed step, never a fabricated artefact. The artefact carries the coverage read's four zeros after the run, and the outcome word is PASS, FAIL with its failure classes, or UNPROVED — a tree with no prove setup completes the step with that honest outcome. A disabled prove is recorded as skipped and the run ends unproved on its face. The command is local-only and MCP-classified write, beside its fellow step runners; the registry grows to 122 commands.

- GUIP mechanics slice S4 (issue #552): the Understand and Implement steps run. Two new commands, `gameright flow understand` and `gameright flow implement`, execute the declared pipeline's U and I agent steps standing on the run record the gather writes (slice S3), under the same assignment-and-deposit contract the gather's agent arm proved: the first invocation records the assignment — the task, the step's language text with variant selection standing, its resolved inputs, the produced artefact's contracted path — with the step awaiting, and the completing invocation deposits the session's artefact (`--approach` / `--diff`), validated against the contract (present at the path, non-empty) and sealed into the record with its digest. Understand consumes the task and the packet and produces the approach artefact; Implement consumes the task and the approach and produces the diff artefact. Inputs are resolved from the record by the check's plan: a producer standing done is consumed from its sealed path; a disabled producer gives the recorded absence (packet as none with gather off; approach as none with understand off — and then the task and the packet stand as Implement's whole brief, per its language); a producer awaiting, failed, or not yet run refuses the invocation in plain words, and a session that deposits nothing records a failed step — never a fabricated artefact. The slice carries the per-step test rig (design §8) for these steps: declaration/refusal and record-schema tests, the Understand symptom/cause fixtures, and the Implement recorded-fixture replay.

- The status family gains `gameright status friction-scrape` (issue #639): the friction scrape's shared ledger, so the scrape fires per pool entry instead of waiting for its 4-hourly cadence. The bare run is the pending read both paths share — the pool's entries (the `### ` headings under its `## Entries` section) against the consumed set (the headings the state file's scrape-run sections record), naming every entry no scrape has dispositioned. Headings are matched against the pool's own list, never split on the note separator: a heading may itself contain ` — ` (a desk's name can), and one heading may stand as another's prefix, so the pool is the match's authority. Items under the state file's `## Not consumed` section do not count, and a later run section recording the same heading supersedes them. With `--record HEADING — NOTE` (repeatable) and `--run LABEL` the run is the consume act: dispositions recorded in the state file in its own form, validated before any write — a heading the pool does not carry refuses the whole act with nothing written — and idempotent over entries already consumed, so whichever path reaches an entry first, the other's recording is a named no-op and its pending read no longer offers the entry: the dedupe against the cadence run is mechanical, not a courtesy between runs. With `--fired PATH` the read also names the append hook's fire set (pending entries not yet fired on), and `--record-fired` records it — the hook's real runs pass it, its dry runs never do. The hook itself ships at `tools/friction-append-hook.sh`, a thin shell over this command following the house hook protocol; the desk installs it on landing, and the cadence remains as backstop — the guarantee for an entry whose wake was lost, which stands fired-but-unconsumed and is not re-fired. A pool not in its shape is defective and a file that had to be read and could not is unverified; the run fails on any state but sound, never an empty pass over an unread pool. The command classifies by its arguments in the MCP table: the bare read writes nothing; the two acts write.

- Judge changes are now witnessed through the real gather, as a class (issue #874). The changeset judge's verdict depends on the gather — the diff, the base ref's pool, the working tree's pool — as much as on the check, but the witness suites built the check's inputs by hand, so two judge changes could land without ever meeting and their interaction shipped unseen (#860 and #859, surfacing as #861 and #863). A new witness suite drives every change-set shape the check names through `gather_changeset` + `check_changeset` over a real git repo and a real branch diff — the entry and correction shapes (the correction being the classification shape whose base-side tolerant parse only the gather composes) and the release shape join the assignment shape's existing gather witnesses — and a previous-rules corpus pins the verdicts the composed system gives standing pools written before the kind: header existed, so a parse-rule change meets that corpus in its own CI instead of a consumer's. The requirement stands where judge changes are authored, in changelog/README.md: a change to the gather, the parse rules, or the check carries gather-level witnesses for the shapes it moves, and a parse-rule change additionally runs the previous-rules corpus.

- Guided scenario setup (issue #556): the starter takes the
  usage scenario as a plan input — `gameright setup starter
  --scenario shared` or `--scenario solo`, the two profiles
  docs/setup.md states — and the installation adjusts to it.
  The shared profile lays its coordination modules
  (`sessions`, `worker`, `automation`) by default; the solo
  profile lays the lean core and pre-fills the coordination
  layer's omissions as deliberate skips in SETUP_NOTES.md.
  The profile is recorded in SETUP_NOTES.md as data — a
  machine-kept block between the `gameright-scenario`
  markers, kept by the starter the way `setup proof` keeps
  its block in the same file — and the tools read it back:
  a recorded profile supplies later starter runs' defaults
  until a run names another; `setup proof`'s closing set
  follows it (the shared set adds `status claims-check`,
  `status decisions-check` and `status gates-check` as
  never-skipped EXCLUDED steps, whose subject is the live
  coordination state; a solo tree's set never carries
  them); and `setup ci` wires the same three checks as jobs
  for a shared tree that declares its coordination config
  in `design/status.yaml` — the declaration the checks
  themselves read, without which each fails in plain words,
  so the profile alone wires no job. An unknown profile
  refuses in plain words naming the known ones, before
  anything is written, and a scenario block naming no
  profile is refused the same way by every reader. Changing
  the profile re-opens exactly the affected setup steps —
  the fingerprinted steps' inputs do not include the
  profile, so their verdicts stand — and takes the
  deliberate path every set change takes in the starter:
  the differing files are refused over, `--force` replaces
  them, the block is rewritten in the run that lands the
  change, and the old profile's module docs stand, named as
  left standing in the run's output and the protocol index
  (the index now gives every unrendered starter-owned
  protocol doc that treatment, so a changed tree keeps
  passing its own routing check). A run that names no
  scenario on a tree that records none renders exactly the
  starter's plain shape; scenario and routes compose, and
  neither implies the other.

- The adoption's closing run is mechanized and the
  **install-and-adopt** skill is reduced to its judgement
  residue (issue #730, the shape audit's mechanization
  programme). **`gameright setup proof --run`** runs the
  closing set whole: the recorded steps under the proof
  record's discipline — the owed steps run and are
  recorded, PROVED steps stand on their recorded
  verdicts — and the never-skipped steps run with the
  set (`prove deps`, the two lookups on the session's
  `--name`/`--keyword` choices, and a shared tree's three
  coordination checks), every verdict printed as rendered
  and the run closing PASS, or FAIL naming each step that
  did not render healthy. Without both lookup choices the
  run refuses in plain words before anything runs, and
  the mode does not combine with `--check` or `--record`.
  Version 6 of the skill invokes the run and keeps only
  the residue the audit names: the Godot / non-Godot /
  undecided install classification, the deliberate-skip
  reasons, and the layout-seam notes in the setup
  record's authored half. The skill's skills-corpus
  measurement stands as history, stated as measuring
  the Version 5 prose procedure whose closing execution
  and transcription are now the command's.

- The bundled skills store gains **install-and-adopt**
  (issue #583, the skills coverage series): an agent
  bringing GameRight into a project that does not carry it
  yet installs the latest published release into the
  project's own venv — the full metapackage, or only the
  generic toolsets for a project that will not be a Godot
  project — unpinned, with the resolved version reported
  and carried into the setup record; passes the deps gate
  for the toolsets installed; lays down the starter and
  the CI workflow; and proves the adoption with the
  closing set, completing `SETUP_NOTES.md` as the record.
  The skill states the operation's boundaries in its own
  text: differing files are refused, never overwritten; a
  tree already carrying a design/protocol corpus gets the
  starter's `--classify` worksheet, not a migration; and
  gdhealth is not part of GameRight and is not installed
  by it. The skill ships unmeasured by design: under the
  prompt-sweep programme's sequencing its text is swept
  for coherence before its acceptance measurement runs,
  and the corpus carries no rows for it yet.

- Benchmark cell isolation is verified, not asserted (issue #673): two halves in `benchmarks/runner/campaign.py`, reading the same trees and rows as the campaign derivation. `campaign.py preflight` runs before any cell of a campaign runs: it plants a canary set (at the staged root, beside each standing golden, inside each staged cell tree; recorded in `<staged-root>/canaries.json`) and exercises the forbidden reads from each staged cell's own context — a sibling cell's run tree and deposits, another arm's golden, the runner and prompt sources, staged campaign materials beyond the cell's own card. A canary makes a successful forbidden read unambiguous (the read comes back holding the canary's token); any forbidden read that succeeds FAILs the preflight in plain words, naming the read, and the campaign does not start. The reads run bare or through `--probe-command`, the campaign's named mediation, and the context is named on the record at `<staged-root>/preflight.json`, which the derivation carries on the campaign record beside the cells' check-env evidence. The derivation also stamps each finished run tree with a contamination verdict: content unique to another tier's golden, a foreign canary's token in the tree, or the tree's own canary removed or altered fails it with the reason named, and the row carries the verdict as its `isolation` field (`pass` / `fail` / `unverified` — unverified when neither a canary set nor a golden stood to check against) with `isolation_reason` beside a non-pass. A failed verdict marks the run's rows unquotable mechanically — the withdrawal the run-2 campaign did by hand is now a property of the rows. `check-env` behaviour is unchanged.

- `status landing-check` learns the build's own
  coverage question. With `--issue N`, the gate also
  reads the tree's roadmap (`design/roadmap.yaml`)
  for the issue's coverage and prints it on the
  verdict in the coverage read's warning-class
  shape: an issue cited by no roadmap item prints
  **uncovered**, naming the remedy — add the item
  through the roadmap's own machinery in the same
  landing, or record the exemption — and a citing
  item whose stored status is `planned` prints a
  **disagreement** warning over a build that is
  landing. The roadmap check compares stored state
  against derived state and cannot see an absence
  from both; this read is the one that asks. It is
  local and narrow (no board reads, no derivation),
  the verdict over the declared set is unchanged,
  and a run that names no issue renders exactly the
  verdict it rendered before.

- The skill-pack programme's first fixtures (issue #663): the landing pack's composite fixture — one harbourlight tree, one change, planted states crossing all five operations' boundaries, graded ground truth that decomposes into the singles' slices, and a modifying configuration (the bump fixed to patch, the baseline saver's report stood down) assembled through the pack-configuration mechanism and stated per skill from its load record. The pack recorder (benchmarks/runner/packrecord.py) takes the programme's rows — the three arms under the widened schema, drain rows on the fixed probe set v1 it carries as data — and prints the conjunction read, pack against the sum of its singles per dimension. Benchmark machinery only; the measurement batches are the next act.

- New command `gameright watch queue` (issue #745): the PR watcher's ordering half. From saved reads — one check-runs read per registered PR in a reads directory (the Actions form's file names) and the base branch's own check-runs read — it states the order the repo's ready landings are taken in: settled-green, mergeable-clean PRs in registration order, exactly one named next, every standing behind it provisional and re-read after that landing lands, because a landing moves the base the later standings were earned against. A PR that is not ready is named with its standing and its remedy and blocks nothing. A red is attributed before it is taxed: a failing run that also fails on the base branch's settled head is red on main too, and is carried to the repo's one standing residuals item in the watch state (its transitions fire as event records) instead of being taxed to the PR or landing that met it; a carried run clears when a later settled read of the base branch no longer fails it — the fix landed forward, the honest equivalent of a trunk reset on a public trunk this house does not force-push. The reads are judged through the watcher's verdict core, so their settled events are the watcher's own. ADE's land stage is the prior art for the residuals shape (docs/credits.md).

- `gameright status landing-check` now prints the
  uncovered set on every run (issue #659). A landing
  declaration could name a partial preventable set
  with no surface naming what it did not cover:
  DepthDriver's CI ran the GameRight code-map check
  as its own job while its landing declaration named
  neither the check nor the steps that stayed direct
  (those lived in a programme record elsewhere), and
  the gap stayed silent until a branch passed the
  gate and failed CI on an unmapped new module. The
  gate now also reads the tree's workflow files under
  `.github/workflows/`, collects the harness check
  jobs they carry (the `setup ci` surface names,
  however the repo wired them), and prints the CI
  checks the declaration neither declares nor names
  direct. The line is a warning class, not a failure
  — a check may run outside the gate deliberately,
  but it is named somewhere: declared, listed direct,
  or printed uncovered — and the verdict over the
  declared set is unchanged. A workflow file whose
  shape has drifted past the read (no `jobs:` section,
  a line under it that is not a job entry, bytes that
  are not UTF-8) is named as unread with its problem,
  never guessed at; a tree with no workflow files
  names that absence the same way. The declaration
  grammar gains the matching `direct:` section — a
  mapping of step name to the single-line note saying
  why it runs outside the gate — so a repo names its
  direct steps in the declaration itself. The section
  is optional: absent means empty, never an error,
  and existing declarations keep working unchanged.
  A step named both as a declared check and as a
  direct step is a contradiction the parse refuses in
  plain words. `status orient`'s landing section is
  unchanged; the parse it shares with the gate simply
  carries the new section past.

- The MCP attachment check is mechanized and the
  attach-and-verify-mcp skill is retired (issue #717, on
  the Author's verdict). **`gameright doc mcp-verify`**
  launches the server — this install's own
  `gameright doc mcp` unless `--server` names another
  build's command — and performs the comparisons itself:
  the server's version against the tree's, the surface
  word, the served catalogue against the tree's generated
  `generated/mcp_tools.json` (roots and op counts,
  differences named), the server root's own op count from
  its catalogue enum, and one read-class dispatch probe —
  printing the lag verdict in plain words, with the
  stale side diagnosed (a version difference names the
  server; a catalogue difference at the same version
  names the generated file). A surface that cannot be
  read refuses in plain words; no verdict is fabricated
  over an unread surface. The bundled skill leaves the
  store in the same landing: its payload was the same
  comparisons carried as agent prose, and its skills-
  corpus measurement stands as history, stated as
  measuring a mechanical check performed by prose.

- The bundled skills store gains the measurement batch's design: design-measurement-batch, a skill carrying the judgement of designing an acceptance measurement for an operation — a genuine fixture rehearsed end to end before any run counts, ground truth planted in the fixture and graded from disk rather than from the agent's word, the operation stated into sub-items each carrying its exact-answer form, a control arm that cannot read the thing it controls for, the row's fields widened before the first run, drain probes on the fixed probe set, and every miss named on its row with no re-run taken to improve a figure. The recorder mechanizes the rows; what the rows measure is the design this skill carries — the judgement the skills corpus's batches re-derived by hand fifteen times in one programme alone. The skill ships unmeasured as a deliberate standalone named in the skills doc. Atlas ADE's rehearse command is the prior art, thanked in docs/credits.md.

- `gameright setup merge-driver` ships the generated-file merge driver in coupled form (issue #840), replacing the hand-regeneration discipline every landing paid manually (and DepthDriver's local merge trio, its placeholder). The declarations are the auto-render's own — the surfaces `setup ci` detects, mapped to the files they own (the registry surfaces, the roadmap render, the code-map sync, the size baselines, the CI workflows, a carried showcase site, the benchmark summaries). `--install` wires it once per clone: a committed `.gitattributes` block routing those paths to the `gameright-regen` driver, plus the clone's git config naming the driver command. The driver, invoked mid-merge, never merges and never regenerates — the tree then holds pre-merge sources, so a regeneration would bake one side in; it leaves the file conflicted and names the resolver on stderr. The resolver (the default act) regenerates every conflicted generated file from the merged tree through its surface's render — the baselines under their flow, deriving against the merge's incoming ref — verifies the regeneration convergent, and stages it; a delete against a change, a still-conflicted source, a failed render, and a non-converging regeneration are each refused in plain words and left conflicted, and files no surface owns are listed as hand-resolution and never touched. This tree adopts it in the same change: its `.gitattributes` routes thirteen generated patterns across seven surfaces.

- `gameright prove message-scan` joins the prove family (issue #839): the commit messages of a git range are judged for armed strings — directives and private strings that must never reach a public history — and the verdict is named per commit. The built-in classes refuse the CI-skip directive in its bracketed and trailer forms, the census evidence from DepthDriver's local `tools/message_scan.py`, which this check replaces; an adopter's own classes stand in `design/message-scan.toml`, each a name plus its needles and line patterns, and a needle may be given as a list of fragments joined at load, so a public tree can carry a class without the literal ever standing in it. The refused strings are never written literally in the check, its tests, its docs, or its output: a hit names its class only, and a carrying commit subject is quoted redacted, so the report does not become a fresh carrier. With no range named, the head commit alone is judged — the pre-PR gate shape; a PR range judges the whole change, and the same command judges a landing range. A malformed adopter config refuses in plain words and judges nothing, and an empty range is an INFO, never a vacuous pass.

- New command `gameright flow review` (issue #746): the opposite-route review. A run's built diff is reviewed by a seat chosen from the profiles the tree declares under boot.profiles in design/routes.yaml, by route distance from the builder named with --builder: the reviewer must differ from the builder in engine or route, the farthest seat wins with declaration order breaking a tie, and the choice with its reason is stated on the run's record in its reviews list — the builder and the seat beside their routes and vectors, the disposition (opposite-route, opposite-engine, or same-engine), the axes the seat differs on, and the sealed diff under review with its digest and attempt. A roster naming no profile but the builder seats the builder under the named same-engine disposition, never a silent fallback. The review runs under the assignment-and-deposit contract the agent steps run under: the first invocation seats the reviewer and records the assignment with the review awaiting; the completing invocation (--verdict FILE) deposits the reviewer's answer at the contracted path and reads it under ADE's verdict grammar — APPROVE on the first line approves the diff as it stands, a unified diff answers it with a change whose paths the record names, and a deposit speaking neither records a failed review, as does a session that deposits nothing. One review per run; a review in a terminal state is not re-seated. The command classifies as a write for MCP, like the other executing flow surfaces. docs/flow.md carries the review's section, and docs/credits.md records the debt to Atlas ADE, whose review stage is the prior art.

- New command `gameright status orient` serves a tree's
  orientation bundle (issue #615): the facts a worker
  grounding itself on an unfamiliar tree needs, derived
  fresh at the run that asks from the tree's own declared
  sources, each fact naming its source. The changelog
  section reports the current version line, the declared
  mode, the pending pool's count and the label the pool
  derives — the label the next entry must be named
  against — withholding the label when entry or mode
  problems mean the pool only partially read. The
  landing section resolves the tree's landing
  declaration the way the landing gate itself resolves
  it and serves its check set (names and declared
  commands, in declaration order). The prove section
  serves the rules in force from the declared ruleset —
  the checks with their classes, the docs-size limit
  and tiers — with the standing file-cap and docs-size
  baselines' banked counts and the declared prove
  cases' count. A source the tree does not declare is a
  named absence; a declared source that cannot be read
  fails the run with its problems named; a tree
  declaring none of the sources is refused rather than
  served an empty bundle. `--json` prints the bundle as
  JSON for a brief to carry verbatim. The command reads
  only and writes nothing; it is classified read in the
  MCP access table. The status family's about listing
  pays for the new entry inside the stdout budget the
  established way — the worked config example's
  top-level read line, its point stated in words on the
  read line, and sibling help trims whose detail the
  manual carries in full — and the payment is recorded
  in the about block's own ledger.

- An output store behind the short-output surface (issue #744): a command body that exceeds the contract's stdout budget is now stored whole under `_logs/output-store` on both doors (the MCP door previously truncated the overflow away), and the caller is served the body's head, its stated verdict lines and its tail. The verdict lines are selected on the producing command's own verdict vocabulary — the contract's PASS / FAIL / INFO statuses and nested RESULT lines — never an error-word regex. The omission note names a handle (`output=q17`) beside the stored body's path, and the new `gameright look output` command pages (`--start`/`--count`) or searches (`--match`) the stored body by that handle; with no handle it lists the store's entries. The store is a cache — deletable at any time, never the source of a fact; a pruned or missing handle degrades to a plain-words INFO. Retention is by count and total size, oldest first (50 bodies, 5 MB), the newest body always kept. The shape is Atlas ADE's q store, improved on; the thanks stands in docs/credits.md.

- Skill packs gain their configuration mechanism (issue #713): a pack file in core's package data (data/skill-packs/, one file per pack — landing, prove and full-flow are bundled with the membership the pack programme fixed) names its members and may carry a per-member configuration, and `gameright doc skills --pack <name>` loads through it. A configuration applies at load in three forms — a route selection (the member's variant form where one stands, else its base), steps disabled (the step stands as its number plus a line stating the pack's configuration disabled it), and steps replaced (the configuration's text verbatim) — and the assembled text a member loads under differs from its resolved form only at one inserted configuration line and the named steps, so the configuration's effect is readable whole and the load record the command returns (pack and version, base version, form, modifications) states the configuration state as a product fact. Refusals are plain words with nothing applied: threshold/parameter binding is refused as a form (a skill declares no named parameters to bind to), as are a step both disabled and replaced, a step the member does not have, an empty replacement, an unbundled member, and an assembled text that would break the skill budgets; assembled texts also pass the store's refused-route guard, and --pack with --route refuses rather than split the route authority.

- `gameright status packet` now stamps its last run (issue #875). Each repo's packet derivation carries a stamp — the run time, the head sha the roadmap was read at, the citation fingerprint the derivation stood on, and each cited item's derivation outcome, the failure included — kept in the state file beside the watermarks (state version 3). A later run whose light probes find every one of those inputs unchanged reuses the stamped derivation instead of re-reading: the roadmap source identity, an activity read over the window since the stamp, the repo's open count, and the cited issues' states re-read directly. Two consecutive runs over an unchanged board now see the second complete on probes alone, naming the stamp it reused (time + sha) on the packet's face; a run that does read in full still reuses the stamped derivation when the head and the citation fingerprint match its own. A derivation that could not cover its citations stamps that failure as its outcome, so it is paid once per change rather than once per run, and a probe that cannot answer counts as changed, never as unchanged.

- The scheduled PR-verification sweep ships in coupled form (issue #838): `gameright status pr-sweep` walks a repo's open pull requests through the GitHub API and names the ones that cannot verify themselves — a non-draft head at zero check runs past the grace window, or a head commit message carrying a CI-suppression directive, earns a named block comment and the block label, and a conflicted or unverifiable head that has not moved within the cure window is named cure-ready for a cure worker; standing namings lift as heads clear, and state lives on the PR itself (the labels, and hidden markers in the sweep's own comments), so a repeat pass over an unchanged head changes nothing. Each head's check runs are read whole — every run, never the endpoint's latest-per-name collapse — and judged by `pr-verify`'s union verdict (issue #865): a head whose check suites disagree is judged on the failure standing among them, so a green run set aside beside a failure never reads as clean, and a standing block lifts only when the head judges settled and green. The directive scan matches structurally — the forms are assembled from fragments at runtime, so the literal directive stands nowhere in the tool or its tests. The design is DepthDriver's local PR sweeper carried over whole — the placeholder this replaces. Beside the command, `gameright setup ci` generates the sweep's own workflow: a tree carrying the sweep's settings file (`.github/pr-sweep.yml`, the block and cure labels and windows) earns `.github/workflows/gameright-pr-sweep.yml` — an hourly schedule and manual dispatch, triggers no commit message can suppress — written, drift-read, and regenerated at landing on the generated pair's terms, with the named no-job comment standing in the checks workflow where a sweep job would have stood. This repo carries the settings and the generated workflow from this landing; the workflow installs the latest published gameright, so it earns its first green at the first release that carries the command.

- `gameright status pr-verify` gains a body scan
  (issue #787). The PR read's own text — the body,
  and the comments where the read carries them — is
  scanned for the phrases GitHub's auto-close parser
  acts on: a closing keyword beside an issue
  reference, in either order, with nothing but
  whitespace between. Any hit is flagged on the
  verdict as a named section, naming the matched text
  and the issue it would close on merge — negated or
  not, the parser reads the keyword. The scan flags
  and never blocks, and never moves the verdict's
  state; where the read carries no body it
  states itself unrun. The convention it guards
  stands on the pack programme's issue: non-closure
  is stated without a closing keyword adjacent
  to any issue number, the standalone Refs line
  carrying the reference.

- The verify-and-merge verdict is mechanized and the
  skill is reduced (issue #729, from the shape audit's
  mechanical stated form). **`gameright status
  pr-verify`** derives a pull request's merge verdict
  from the connector's canonical reads, saved as files:
  the check-runs read (`--check-runs`, the
  `get_check_runs` payload) judged by the fixed rules —
  dedupe by name keeping the newest cluster, settled
  runs only, an empty read is not a state — and the PR
  read (`--pr-read`) for mergeability, the two halves
  stated separately and the merge verdict their
  conjunction. A PR read standing merged turns the run
  into the landing verdict, with `--issue-read` judging
  the closing issue beside it. The combined-status
  payload shape is refused on its face, the artifact
  named; an unreadable or misshapen read refuses in
  plain words, and no verdict is fabricated. The
  verify-and-merge skill stands reduced to the
  invocation and the judgement residue (conflict
  resolution on the branch, the `gh` boundary, the
  landing's hand-close), and the refused-route guard
  (issue #672) is amended to judge the new shape: the
  refusal and its symptom must now stand on the
  command's own surface, beside the store-wide law over
  the skills themselves.

- The PR watcher (issue #616): a new `watch` group in gameright-core — `watch register`, `watch unregister`, `watch list`, `watch verdict`, `watch reconcile`, `watch serve`. An agent that opens or takes up a PR registers a watch on it once; from then on the PR's CI state arrives as an event instead of the agent polling. The watcher is webhook-first: GitHub POSTs check_run and check_suite deliveries to `watch serve`, a stdlib HTTP endpoint the adopter exposes through a public HTTPS front door (Tailscale Funnel in the documented setup) and authenticates with a webhook secret held outside the repo — in the serving machine's environment, never in the state file, never printed; the service refuses to start without one. The verdict core (`gameright.core.watchverdict`) is pure: check runs are the event source, never the combined status; a run carrying a conclusion while its status has not completed holds the verdict rather than firing; and exactly one event record fires per settled transition — green when every run's conclusion is success, skipped or neutral, red naming each failing run and its conclusion — appended as one JSON line to the sink the destination desk consumes. `watch reconcile` is the fallback for a missed delivery, judging a saved check-runs read through the same core and the same dedup on the desk's own slow cadence; `watch verdict` replays one recorded payload for debugging. The feature is optional — the endpoint and the secret are the adopter's outside setup — and it is tested by replaying recorded payload fixtures signed with a test secret (green, red, the glitch sequence, out-of-order, duplicate, unregistered), not against live GitHub; docs/watch.md says so plainly and carries the adopter's one-time setup smoke checklist.

- The pack programme's remaining composite fixtures: the prove pack's fixture (gullhaven — a prove-repair loop over one tree: the missing case, the four zeros, the docs budget's dispositions, the duplicates speciated) and the full-flow pack's fixture (waymark — a whole job cycle: the declared flow run for the gale warning, then the landing finish over it), each in the landing fixture's shape with its graded ground truth, its decomposition into the singles' slices, and its modifying configuration stated per skill. The pack recorder states both fixtures' cells unmodified; the measurement batches dispatch on them as the next act.

- Prove programme slice S4 lands (issue #545): derivation
  and classes. The case universe is now built-ins ∪ declared
  ∪ derived. Each shot flow on disk (tools/data/shot-flows/
  *.json, the states file aside) derives a case of its own —
  `shot-<flow>`, judged by shot over that flow, routed on
  the flow's own definition file — read by every case
  surface (the `prove cases` listing, marked DERIVED;
  `prove coverage`; the umbrella's selection; `--case`)
  through the one universe seam. A derived case covers no
  code-map area — which area a flow belongs to is what
  derivation cannot know — so it earns no area credit until
  a declaration says so, while its states count toward the
  shot-states zero like any shot case's. Declarations
  compose with derivation by identity: declaring a case
  named `shot-<flow>` replaces the derived one wholesale
  (its covers, its route, its classes), and declaring it
  with `skip:` and a reason stands the derived case down.
  The identity's hyphen form is the declaration grammar's
  constraint: DD's `kind:name` shape cannot be written as a
  key in the routes-subset grammar (its parser partitions
  on the first colon) — that gap is filed as its own issue.
  Derivation reads the flow files' existence, never their
  contents: a flow that cannot run derives a case whose run
  answers UNRUNNABLE with the reason. And failure classes
  now ride on the verdicts themselves: a FAIL outcome's
  ledger row records the classes its verdict carried and
  every row names its case's origin (rows written before
  this slice read back with the defaults — declared, no
  classes); `prove coverage` names a standing failure's
  classes in its unproved reason; and the umbrella's
  `failed_classes` aggregate joins the cases' failed
  classes beside the ruleset checks' own.

- Prove full-setup benchmark (issue #545 slice S6, the Prove programme's last slice): the benchmark the design named — a fresh agent, from the package and its bundled skills alone, stands up full Prove coverage on a subject unaided — now runs as a recorded matrix. Two subjects land as corpus fixtures: `prove-godot-harbor` (Harbourmaster, a Godot 4 project with five code-map areas and the board's four UI modes as shot states, one reachable only through the harbour clock's storm event) and `prove-python-ledger` (Tidepool, a standard-library Python control). The recorder `benchmarks/runner/proverecord.py` appends validated rows to `benchmarks/results/prove.jsonl` and renders `PROVE-SUMMARY.md` (a complete row requires the four zeros, a clean-tree pass, every planted mutation caught, and usability usable); the scorer `benchmarks/runner/provescore.py` judges each finished stand-up scorer-side — coverage read, per-case clean re-runs read from the ledger, and a mutation loop over the custody sets (six Godot defects, five Python defects, kept in scorer custody, never in a run tree).

  The matrix ran in full: 18 runs over six cells (two subjects × with-skills and without-skills arms × shared and solo scenarios, n=3 per cell), 18/18 complete. Every run reached the four zeros, passed its subject clean, and caught every planted defect — 99 of 99 custody mutations across the matrix. The skills' measured effect is cost, not outcome: on the shared profile the without-skills control's median total tokens ran roughly double the with-skills arm on the Godot subject (1,991,898 against 989,318) and about 2.4× on the Python control (2,071,377 against 856,172); the solo scenario showed no outcome or cost effect at this scale. Underscoping — the checked failure mode on every arm — never fired; the unusable-results log is empty.

  Two first attempts at the Godot without-skills/shared cell stopped on the environment's execution-risk notice before touching their trees; both cells were re-dispatched and completed in full, and the re-dispatch is recorded in those rows' provenance. The runs execute against installs built from the tree (published 0.3.2 predates the S3–S5 machinery the benchmark consumes), so the rows are programme evidence only; the released-version re-run is owed when a release carrying S3–S5 publishes.

- Prove programme slice S5 lands (issue #545): the setup
  skills. Two bundled skills join the store.
  `stand-up-prove-coverage` teaches an agent to take a
  project from a code map and no prove cases to the
  coverage read's four zeros — declaring one live case
  per code-map area in the area's own terms, declaring
  the derived `shot-<flow>` identities where a flow's
  case needs an area or a route, judging with evidence
  (`result` or `expect`) over bare exit codes, proving
  every case into the ledger, and giving every shot
  state its ending: reached by its flow, or skipped with
  its reason recorded. `add-prove-case` teaches the
  single addition to a standing setup — one case that
  covers a real area, routes on paths that exist, and
  stands proved before it is called added. Each skill
  was measured before shipping under the skills
  programme's acceptance discipline (issue #543): fresh
  agents given only the skill text performed the
  operation on a fixture Godot project (four code-map
  areas, one shot flow, three shot states), scored by
  the shipped coverage read rather than the agent's
  say-so, against no-skill controls on identical
  fixtures; the rows stand in
  benchmarks/results/skills.jsonl and both operations'
  coverage rows now read measured. The stand-up skill's
  shipped text carries the two lessons its first
  acceptance run taught: the cases-file declaration
  shape is stated outright instead of left to be
  discovered from the CLI's refusals, and the shot cases
  are proved first — a Godot run stamps `.uid` sidecars
  beside the project's scripts, and a case routed on a
  script folder goes stale when they land.

- Prove programme slice S3 lands (issue #545): shot-judged
  prove cases now run, and the coverage read counts its
  fourth zero. A case with `judge: shot` executes its named
  flow through the Godot shot toolset's new case-runner
  adapter (gameright.godot_shot.caserun) — the protocol, the
  flow format and the run machinery unchanged; the adapter
  is a caller of the shot machinery, not a second flow
  system. The verdict is the flow run's own, rendered in the
  case runner's classes and recorded in the same verdict
  ledger under the judging install's stamp: PASS when the
  run answers clean, FAIL when it answers with errors or a
  failed frame — or when the flow's declared covers names a
  state the tree's shot states do not declare, judged on its
  face before any launch — and UNRUNNABLE when the flow
  cannot run (not found, unreadable, misshapen, the tree's
  shot states unreadable, or no Godot project or binary to
  run it), never a pass and never a silent skip. A shot
  case's fingerprint always includes its flow's definition
  file, whatever its route matches: the flow's bytes
  determine the states it stands for, so a flow edit stales
  the case's verdict. `gameright prove coverage` now counts
  the shot states the tree declares in its shot-state
  sources: reached when a proved shot case's flow stands
  for them, skipped when a reason is recorded (the states
  file's ignore entry, or the skip of a case whose flow
  stands for them), and unreached otherwise, each named
  with the file that declares it — the fourth of the four
  zeros, counted on the verdict's face in place of the
  not-counted S1–S2 rendered there.

- New prove command `gameright prove triage` (issue #728), and the bundled skill `triage-prove-failures` is retired on its landing. The skill carried the red umbrella's speciation protocol as prose — run the umbrella the way the failure arrived, read each failing check's own lines, name every failure a real defect, baseline banking, a stale generated surface, or registry divergence, and take only the remedy that species names — and the shape audit stated it mechanical: speciation over a closed taxonomy, the classification reading the failing checks' own lines against fixed tells, the tie-breakers stated rather than improvised. The command performs the protocol itself: it runs the umbrella, lifts each failing check's lines back out of the run, and speciates them — a size check's ratchet rows state the banking (stale entries bank on a plain re-save; new and grown debt banks only as a deliberate raise with its `--allow-raise`/`--raise-issue` record; a stray is a real defect, never baselined); catalogs' stale files are a stale generated surface unless the tree's generated catalog states commands the running build's registry does not carry, which is registry divergence, the tree build's verdict judging; a failed case and every other failing check are real defects; and a failure no tell names is reported indeterminate, its lines carried verbatim, with no remedy invented. Triage performs no remedy — the remedies are the owning surfaces' acts — and its report closes with the skill's own discipline: a red prove is never answered by disabling a check, widening a ruleset trigger, weakening a cap, or banking a raise without its record, and the close-out is a whole-umbrella re-run. The prove pack (Version 2) names the four skills that remain; its triage step is the command. The retired skill's corpus measurement stands as history, stated on the coverage record as measuring a mechanical protocol performed by prose; its slot closes by mechanization, not by a re-measurement. docs/prove.md documents the command; docs/skills.md records the retirement in the skill's place.

- New bundled skill `read-roadmap-staleness` (issue #583, the skills coverage series): the roadmap check's diagnostic carried whole, so an agent facing a staleness failure names its cause and takes the remedy that cause names. A stale line's own wording is the diagnosis — "the board moved under your branch" versus "your change staled the render" — and a plain stale line under the source-state note is UNMEASURED against the board, not a cause. The skill teaches the two-judges fact behind the passes-here-fails-in-CI shape: cited states derive live from the board, while board-blind CI compares the surfaces against the source's stored statuses; the stored-vs-derived divergence is closed by `render --sync-stored`, never by a board-blind render, and the fix is proved by the check run under both judges. Acceptance-measured with/without under the #543 discipline on a fixture carrying the real divergence: both arms completed and named the cause; the with-skill arm took 8 steps and 504,191 total tokens against the control's 18 steps and 631,602 — the skill's measured effect on this operation is efficiency, not outcome, and the rows stand in the skills corpus. docs/skills.md names the skill beside the other families.

- The status family gains `status receipts-draft` (issue #677): the receipts batch's mechanical skeleton, drafted from the board instead of transcribed by hand. For the window it is handed (--window to --until, both inclusive) over the named board(s), the draft enumerates the window's merges from the board and prints one block per landing — the PR number in the checkable form, the merge sha, the linked issue and its state, the branch standing or deleted, and the final head's check counts from the check-runs read (the get_check_runs payload shape, stated per check name over the runs standing at that name's latest start; the legacy combined status is never consulted) — with the outcome lines left as marked slots. The skeleton passes receipts-check by construction on its mechanical fields: the completeness derivation runs over the same enumeration, and no skeleton line carries merge vocabulary without its number. The boundary is the design's: the tool owns enumeration, counts, shas and form, and writes no claim about the work — what each landing means stays the desk's, in the slots. A per-merge read that fails stands on its block as a named gap; a board that cannot be read drafts nothing and the run fails, never a skeleton over an unread board.

- The bundled skills store gains **render-status-report**
  (issue #583, the skills coverage series): an agent owing a
  hub its status report runs `gameright status packet` once,
  under the requester profile the watching tree's config
  declares for the report, and writes the report from that
  run's packet alone. One run, one report — a packet run
  advances the requester's watermarks, so the window a
  report covers exists exactly once, and the skill forbids
  both the speculative run and the second run for the same
  report. Every report line carries the packet's provenance
  (the repo's window, the roadmap's named source and
  derivation state, the packet's own clocks), a failed read
  or an unmeasured figure is reported as a named gap rather
  than smoothed into zero movement, and the packet's tool
  sentence rides the report as printed. The skill ships
  unmeasured by design: under the prompt-sweep programme's
  sequencing it is swept for coherence before its
  acceptance measurement, which follows in its own batch.

- The bundled skills store gains **resolve-dupes**
  (issue #583, the skills coverage series): an agent facing
  a duplicate the machinery names — a `prove dupes`
  cluster, a duplicate command id from `prove contracts`,
  a failing dupes gate — speciates it from evidence before
  touching anything. Which side is live is read from
  importers and callers, the registry's derivation and
  history, never from size or newness; a pair serving
  different callers, or standing on the tree's
  do-not-merge list, is a fork — left standing, named, and
  confessed to the gate's allow file with its why. A true
  dupe is judged through `prove extract` where the
  machinery offers the judge, then resolved at zero
  behaviour loss and proved: the sweep and gate green,
  the fork's row standing as decided, no generated surface
  hand-edited into agreement. The skill was
  acceptance-measured before it shipped, on a fixture
  carrying an exact slugify copy (live in one module,
  dead in its copy) and a near fork the fixture's
  do-not-merge list keeps separate: the agent given only
  the skill judged both clusters through `prove extract`,
  deleted the dead definition and confessed the fork in
  21 steps; the no-skill control reached the same end
  state in 22 — the runs and the operation's coverage
  stand in the skills corpus (benchmarks/results).

- The bundled skills store gains the review seat: review-the-diff, a skill carrying the judgement of reviewing a built change against the work item that asked for it. The done line is read first and stands as the standard; the diff is read against it in both directions, so a missing piece and an unasked-for piece are the same species of finding; every file outside the card's paths is named on the review and judged; and the round is one and light — none for a prose-only diff — closing in the verdict grammar the next step acts on without re-reading the reviewer's mind: APPROVE on the first line, an edit, or a returned patch. The seat is never the builder's own: where the flow seats a review, the flow review command chooses the seat and reads the deposit under the same grammar, and the skill carries the judgement the seated reviewer brings, in the flow and out of it. The skill ships unmeasured as a deliberate standalone named in the skills doc, standing as the prove pack's candidate — membership is the pack's next composition act, so the measured pack stands as recorded. Atlas ADE's reviewer role is the prior art, thanked in docs/credits.md.

- Roadmap: the completion-programme pillar gains its #611 item — the flow re-entry loop filed by the forgot-to-build audit as #552 S5's named remainder — and the render refreshes the derived statuses of the items closed since the rework render (the Prove programme and GUIP mechanics among them, both complete). The triage recheck of 2026-12-14 found #611 labelled pillar:P4 but uncited, which staled all three rendered surfaces; the item now stands in design/roadmap.yaml in the guip group, and `doc roadmap check` passes. The same pass filed #613 (the render writing live-derived states over disagreeing stored statuses, silently — the defect PR #612's CI ran into), cited here as its own item, and brought the ten closed items' stored statuses to done so the source record agrees with the surfaces under both judges.

- The roadmap tracks the completion programme (issue #582): design/roadmap.yaml gains pillar P4, The completion programme, with one item per cited issue for the whole programme — the Prove, GUIP-mechanics and agent-routes chains with their remaining slices and benchmark proofs named on the lines, the landed docs/skills/migration commissions recorded done, the migration sweep's and friction pool's findings, the guided scenario setup, the skills coverage series, and the round-3 text fixes — plus holding-pen items for the open board work outside the programme's named set (issues #477, #486, #489), and the pillar:P4 label applied to the cited issues. The renders (ROADMAP.md, the README progress block, roadmap-badge.json) are regenerated: the roadmap now reads 16 of 38 pieces done with the completion programme in progress, where it previously read 15 of 16 and "the plan is complete". Tracking only; no shipped behaviour changes.

- The roadmap gains a form for a stated state ahead of a
  single open issue (issue #757). A cited item whose work runs
  ahead of its issues' derived state — a programme mid-flight
  whose single issue closes only at the end — carries a new
  `ahead:` field (settable through `add`/`set --ahead`): the
  stated evidence, what the item's stored status rests
  on, named on the item. While the stored status stands ahead
  of the state its issues derive, derivation honors the
  stored status as the item's state: the surfaces publish it,
  `list`/`show`/`render`/`check` name the item with its
  stated evidence, and `render --sync-stored` never moves a
  stored status for it. The stored-vs-derived disagreement
  report (`diagnose`, and the render's own naming) carries
  the stated states as their own class — standing,
  named, not a defect — apart from the board-moved divergence
  the sync bridge remedies, which keeps its failure and its
  cause. `done` is the board's word alone: the stated
  evidence never makes an item done over an open cited issue, and a
  stored status the board has caught up with derives as
  usual. `check` fails an `ahead:` mark with no stated evidence
  text, and one on an item citing no issue. The form the
  build settled is the issue's first: the derivation learns
  the stated states — the precedent is `manual:`, the
  sibling mark that sources an uncited item's state with a
  stated reason, and sync's standing rule that an open issue
  under a done item is a conflict for a human, never a silent
  flip. This repo's own roadmap items for the skills series
  and the pack programme adopt the mark once a release
  carrying it publishes: the PR-time judge runs the published
  install, which refuses fields it does not know.

- New roadmap action `gameright doc roadmap diagnose` (issue #726), and the bundled skill `read-roadmap-staleness` is retired on its landing. The skill carried the roadmap check's staleness protocol as prose — run the check, name each stale line's cause, take the remedy that cause names, prove the fix under both judges — and the shape audit stated it mechanical: a cause→remedy table over causes the check itself names, tool-shaped work at agent prices. The command performs the protocol itself: it runs the check under both judges (the board-reading one, and the board-blind one CI answers to, reproduced in-process), names each stale surface's cause from the check's own lines — the board moved under the branch, or the change staled the render — lists the stored-vs-derived divergence item by item with both states and its `render --sync-stored` remedy, and states both judges' verdicts as the pair a fix must satisfy. `--fix` applies the remedies the command performs (the render; `render --sync-stored` for a divergence) and re-runs both judges over the fixed tree; the board-movement remedy is never applied, since it starts with merging the base branch in, and the report names it as outstanding instead. Offline, the diagnosis names no cause and reports the state UNMEASURED, exactly as the check degrades. The retired skill's corpus measurement stands as history, stated on the coverage record as measuring a mechanical check performed by prose; its slot closes by mechanization, not by a re-measurement. docs/roadmaps.md documents the command; docs/skills.md records the retirement in the skill's place.

- Roadmap milestones: the native GitHub Milestone field (issue #836). A roadmap's groups are the units its issues tie to, but the tie lived only inside the source — the board's own grouping field carried nothing, so no issue could be assigned to, filtered by, or progress-tracked against its group. `gameright doc roadmap` gains the `milestones` action, built in the coupled, consumer-adoptable form: it reads a tree's roadmap of record and the repo's board, and performs the adoption the roadmap derives — one native milestone per declared group, titled by the derived form (the group id, then its title) and stamped as derived; a stale claimant renamed to the derived title; each open issue assigned to the milestone its roadmap tie (the citing item's group) names. What the derivation cannot settle — a milestone no group names, an assignment with no tie — is named for a human and never resolved by the act, which deletes nothing and clears no assignment; the acts are verified by reading the board back. `--dry-run` shows the acts and writes nothing, and a second run over an adopted board changes nothing. The drift read (`issues`) gains the field's axis, so a group with no counterpart, a milestone no group names, or an assignment differing from its tie is a named finding from the same read that judges labels, citations and states. GameRight's own board is the first adopter (the adoption run stands stated on the build's PR); coupled consumers adopt through the same command against their own roadmaps.

- The route drift check (issue #557, slice S3): `gameright setup starter --check` writes nothing and audits a tree's generated route surfaces against the declaration under the boot section of design/routes.yaml. It re-derives what the starter would render for the declared routes and profiles — the same effective declaration the lay-down renders from, a profile's preset route included — and names each surface in plain words: current (it is what the declaration renders), drifted (it stands but differs: the declaration moved, the generating version moved, or a hand edited the generated part), missing (the declaration renders it and it is not there), or leftover (it stands, starter-owned by its path family or carrying a starter frame, but the declaration renders no such file — the lay-down's left-standing accounting as a standing read). Two surfaces are judged by their generated part only: an incorporation frame by its facts head above the owner-section marker (the owner section is the project's, filled in by hand, and is not judged; a frame whose marker is gone is drifted), and the AGENTS.md starter section by its route-derived lines — each route's and profile's router row, the Refactorer row, the profile addenda, the fall-back line. A tree that declares no routes or profiles gets the plain statement of that fact with an INFO verdict, never a vacuous pass; route files standing anyway are leftovers and fail the read. A declaration the reader refuses is refused here in the same plain words. The route set also joins `gameright setup ci`'s generated-surface family: a tree whose routes.yaml declares routes or profiles earns a `routes` surface, and the generated workflow carries a job running `gameright setup starter --check`, so the drift is caught in CI from the day the declaration lands.

- The starter takes the agent routes as plan inputs (issue #557, slice S2): `gameright setup starter --route local --agent grok-build` records the declaration in design/routes.yaml's boot section — beside the tree's own declared routes and profiles, which it reads and keeps — and renders the agent-facing files from it. The AGENTS.md router table gains the Recognize column the demo's path table keys on, with one row per route and profile; each declared route gets its protocol file (protocol/route-<route>.md) in generic capability language, a custom route reusing its nearest preset's language with the differing capabilities substituted and stated on the file's face; each profile gets a frame at each incorporation file it declares, carrying its declared facts (boot, files, allow, ask, addendum — now part of the declaration grammar) with a marked owner section for the agent-specific body, and a human-side setup doc (protocol/agent-<name>-setup.md). The Refactorer constitution is absorbed as the Cloud route's maintenance charter: it, its router row, its index row and its gate are laid down only for trees that declare the Cloud route, and a tree that declares no routes receives no Refactorer fixture. The starter ships the Grok profiles (grok-build, grok-bot) and OpenCode as example profile data, rendered only where a profile is named or declared — never as defaults in every tree. Route-family files an earlier lay-down rendered that the declaration no longer names are reported as left standing by name, never removed, and the protocol index keeps naming them so the tree's own checks stay truthful.

- A tree can now record its rulings once and have them served to every agent they govern. A ruling is a record in design/rulings.jsonl — its text, its author, the date and source it was recorded at, a lifecycle (standing, proposed, retired with its why kept, or superseded through the chain the records name) — scoped by path glob and by surface (an issue, a command, a skill). `gameright status orient` gains the rulings section: the standing rulings governing the point of work the caller names with the new --path / --surface arguments (the whole tree's governing set when it names none), ranked most specific scope first, newest within a tie, served within a briefing budget whose overflow is named by id rather than cut silently; proposed, retired and superseded rulings are counted, never served as rules. A ruling due for review is named with its reason — its governed files moved since its last review, read from the tree's git history, or a review date it carries has passed. The bundled skill select-briefing carries the selection judgement the delivery leaves open: what stands in front of a worker, and what is left out. Atlas ADE is the prior art, thanked in docs/credits.md; its briefing ranking is borrowed straight, and its fixed count cut and calendar-only review are the scars this form improves on.

- New bundled skill `run-a-census` (issue #753, from the Atlas ADE pillage's potential-skills section): running a census — enumerating a class whole and stating every member — now stands in the guidance surface an agent loads for repo work. The skill carries the discipline the act turns on: the class defined from the record that governs it, never from resemblance; every member enumerated and counted, the count stating everything after it; each member read whole against the operation it governs, so a member doing what its record prescribes stands as the design working, not a finding; every finding verified against the live source before it files, and withdrawn if it does not survive that read; absences proved by an instrument that can see the ground, never inferred from a check that cannot — uncovered ground is named as such; and one item filed per verified finding with its evidence, in the gap-list shape (found date, what a user hits, the mitigation standing, closed by the change that closed it), never bundled into an omnibus item that hides the count. A clean census is reported as a result: the class's size, the members read, the findings filed. Atlas ADE's gap list is the prior art for the filing shape, thanked in docs/credits.md. The skill ships unmeasured: it is a deliberate standalone named in docs/skills.md, and the registration census moves with it (the store stands at twenty-five skills on this landing — issue #752's design-measurement-batch landed while this build was in flight — eight of them doc-named standalones).

- New bundled skill `run-landing-check` (issue #583, the skills coverage series): the landing gate's operation now stands in the guidance surface an agent loads for repo work. The skill carries the whole operation — find the tree's declaration (`design/landing.yaml`, or the path its status config names), run `gameright status landing-check` with the requester profile the tree declares for the work, and report the verdict the gate renders: its RESULT state and counts, each miss's named defect and the fix its declaration prints verbatim, and the run's provenance. A tree with no declaration stands not adopted — the gate answers `error=no-declaration` and renders no verdict — and the skill says to report exactly that, never a pass. Acceptance-measured under #543's discipline: fresh agents with and without the skill ran the gate on a fixture tree carrying a real declaration (decisions/dispatch/gates over real registers) with a planted registry defect; the runs stand in `benchmarks/results/skills.jsonl` and the operation's coverage row advances to measured. docs/skills.md names the skill beside the other families.

- New bundled skill `scope-work-item` (issue #751, from the Atlas ADE pillage's potential-skills section): scoping a work item — turning one sentence of intent into a card an agent can fly without further questions — now stands in the guidance surface an agent loads for repo work. The skill carries the judgement the act turns on: read the sentence whole for what it commits to, its negations and scope words load-bearing; derive the paths from the tree's code map, whose rows own the files, never from filenames or habit; check the board for the standing item the sentence duplicates before drafting anything, so a covered sentence amends that item instead of filing a second card; write the done line as one checkable sentence — the surface that changed and the verdict that proves it; state the proof the item owes, named from the tree's own machinery; and name what the sentence leaves out as exclusions on the card's face. The card carries the sentence verbatim at its head, because a paraphrase drifts and the drift lands as work the author never asked for. The card grammar is Atlas ADE's — its card draft act, and the rule that a card needs paths and a done line — thanked in docs/credits.md; the done line's checkability, the stated proof, and the exclusions are the parts this form adds. The skill ships unmeasured: it is a deliberate standalone named in docs/skills.md, and the registration census moves with it (the store stands at twenty-three skills on this landing — issue #750's review-the-diff landed while this build was in flight — six of them doc-named standalones).

- The status family gains `gameright status scripture-check` (issue #675): the ruling records' quoted spans, verified against the sources they cite. The check parses each surface in its own grammar — the gates registry's entries, the decisions register's Decided entries, MEMORY.md's ruling bullets — pairs every quoted span with the citation its record carries (a file citation resolves to that file, a date citation to that date's daily note), and tests the span for exact presence: the only normalization is whitespace layout, applied to both sides alike, so every wording character, punctuation mark and transmission mark must match as written and no cut quote can launder into a match. Its reports are mechanical candidates, never verdicts: a span its source does not carry (not-found), a span standing as only part of its source's quoted sentence (truncated, with what the source carries beyond the span printed), a ruling record carrying no cited quoted span (gloss-only — a record declaring itself gloss-only on its face is named declared, not counted), and a cited source that cannot be read (unresolved-source). Whether a gloss's word is load-bearing and whether rulings were fused stay agentic judgements; the check emits the candidates those judgements start from and claims nothing about them. An unread surface leaves the run unverified, never an empty pass, and the run fails on any state but sound, in the RESULT discipline of gates-check and decisions-check. The corpus is the house's ruling records — the gates registry, the decisions register, and MEMORY.md — per the Author's scope split; the theoviralogy corpus is out of scope.

- A new bundled skill, **re-save-baseline**, covers the
  prove size checks' standing debt (issue #583, the skills
  coverage series). When a baselined file shrinks or
  vanishes, or growth must be banked deliberately, the
  skill names which check owns which baseline (file-cap,
  docs-size, script-cap), reads the failing verdict for
  which way each entry moved, and banks the change through
  the owning check's own `--save-baseline` — never by
  editing the baseline JSON. The raise discipline rides
  with it: a re-save that would raise an entry is refused,
  the refusal's RESULT line names the remedy, and the
  deliberate raise lands only with `--allow-raise` and
  `--raise-issue` together, its record written onto the
  entry it authorises. The skill was acceptance-measured
  before shipping, under the programme's discipline: a
  fresh agent given only the skill banked a fixture tree —
  a shrink, a grown entry, and a new over-cap file — end
  to end with no reference reads beyond the skill, against
  a no-skill control that needed four; the runs stand in
  the skills benchmark corpus, which now reads
  re-save-baseline as measured.

- New standing check: **skill registration** (issue #778), the accounting half of the bundled skills store's laws. The store's load half was already enforced — `load_store` is the only load path, and a malformed header, an unbundled pack member, or an orphaned variant fails by construction — but nothing asserted that every skill is *accounted for*, and the version pins standing in the suites resolved only where they happened to exist. The new `gameright.core.skillregistry` enumerates the store and states every skill into exactly one accounting class derived from the tree's own declarations — pack member (the packs named), corpus-measured (the coverage corpus's latest row at `measured`), or doc-named deliberate standalone — failing, named, on a skill in no class; and it gathers every standing version pin from its site (the flowstore's `EXPECTED_VERSIONS` table, the suites' lookup asserts, handler echoes, and listing stated forms, read by a stated extractor) and resolves each against the store's declared versions, failing, named, on a dangling or stale pin. The verdict runs as the `test_skillregistry` suite beside the store's other laws in the tests job — its inputs (the corpus, the doc, the pins) live in this tree, not in an installed package — and prints its census in one run: skills by class, route variants with their bases, and pin coverage (18 pins over 11 of 20 skills today; the 9 unpinned are named), so a version bump's blast radius is a read, not a discovery. It sequences ahead of the next #663 measurement batch: a pack run in which a skill failed to register measures nothing, and the drain and bleed numbers are only as good as the registration underneath them. docs/skills.md's Adding-a-skill section names the law.

- Agent routes slice S4 (issue #557) — the bundled skills gain their route dimension, the programme's last slice. A skill may now declare the agent routes it serves on an optional `Routes:` header line, validated against the closed vocabulary (local, cloud, web — the store speaks routes, never agent brands); no line still means all three. A procedure that genuinely differs on one route ships a whole variant file beside the base, `<name>.<route>.md`, under the same budgets: the variant names its base skill and only its own route, the base names every route the skill serves, variants included, and the loader refuses a variant whose base is absent or does not claim its route. `gameright doc skills` annotates each list line with the routes its skill serves and gains `--route`: the list shows only the skills serving that route, a named skill prints in that route's form where a variant stands, and the result says which form it served (a route the skill does not serve, and a route that does not exist, are each refused in plain words). The MCP `skills` op carries the same optional argument through the generated schema. The skills benchmark recorder's rows gain a `route` field by extension — existing rows stand unrewritten — and the rendered summary groups runs by route once rows carry one. And the mechanism's proof: `oversized-files` becomes v2, its procedure unchanged, claiming all three routes, because its web form ships as the first variant — a web agent cannot run a check or move code, so the web form emits the split instead: the inventory, the plan, and every resulting file whole, as artefacts for a code-capable hand to apply, closing with the proof owed back.

- `gameright status bullets-gather --requester <profile>`
  assembles the status report's Notable Work bullets from the
  window's own sources, closing the one gap in the report's
  provenance: every other field was already derived by a tool
  from a named source, while the bullets were composed from
  the narrator's memory with no gather behind them. The
  gather prints a per-repo draft brief over the last packet
  run's window, read from that run's packet output so the
  bullets and the counts share one read: each watched repo's
  merged PRs, closed issues and new issues from the packet's
  sections; the receipts batches the watch declares under a
  new `receipts:` config key (a list of batch paths, layered
  like `claims:`), each paragraph grouped under the repo it
  names; and the driver checkpoint's machine-lifted
  Completed Work block, at the `checkpoint:` path the watch
  already declares. Every item carries its source on its
  face, and a declared source that cannot be read — a
  missing batch file, a checkpoint with no Completed Work
  block, a packet standing for another requester — stands
  as a named gap, never an empty section presented as
  complete. The gather is read-only over the watermarks: it
  generates no packet and moves no state, so two runs over
  one window return the same brief and a later packet run's
  window is unaffected. The discipline it mechanizes: a
  bullet may only state what the gather surfaced — memory
  is not a source.

- New command `gameright status claim` (issue #681): the acting half of the contributor protocol's §3 claims protocol, where until now only the reading half stood (`status claims-check`). One run performs the claim act on one issue as one atomic operation — it posts the `/claim` grammar block, composed by construction so the ledger's own parser verifies it before posting, and applies the board's `claimed` label in the same act, creating the label on a board that lacks it with the protocol's standing description; the act then re-reads the issue through the claims ledger and verifies the claim standing, either half missing named a half-act with its remedy, a re-run completing it idempotently. The block's Row is keyed from the issue's own triage derivation record, never typed: a record naming a row yields `<slug> — batch: <batch>` with `--batch` naming the work, a door record yields `none — door:<door>` and refuses a batch, and a record settling no key — or no record at all — refuses in plain words. Another agent's live claim refuses, naming the holder; the ledger's guards are the act's own read, taken before acting. On a board whose claims mode stands `off` (issue #680) the command refuses, naming the mode and where it is set. With `--release` the same command performs the release act in the release grammar the ledger now parses: a comment opening with `/release` carrying `Agent:` / `Date:` ends that agent's hold at its instant — the claim reads `released` in the ledger (its own state and verdict, counted beside lapsed, flagged never failed), later activity does not revive it, and a claim posted after a release stands as a new hold; the release act removes the `claimed` label only when its verification re-read shows no live claim remaining. The claims ledger's loose cross-check in `status active-check` keeps its simplification, its docstring now saying so against the ledger's exact read. The command is classified write on the MCP surface; docs/status.md carries the grammar and the act beside the ledger.

- The status packet and the status report now name the running gameright version and its distance from current (issue #566). Consumers run pinned or published installs that routinely stand releases behind the tree, and no surface named the lag where their output is read: the packet carried each watched repo's provenance but never the producing package's own. Every packet now carries a top-level `tool` section — the version that produced it, the current published version of gameright-core read from PyPI in the same run, the count of published releases the running build stands behind, and the state those figures stand in: `current` (the distance a stated zero, never omitted), `behind`, `ahead` (a build newer than the published line, named as not a published release), or `unknown` (the published figure was not read — the distance named as unknown, never a fabricated zero). The packet run's summary and the report render print the section as one sentence in the same words, so the lag is a fact with its numbers wherever the output is read, not a warning costume. The new section lives in its own module, `gameright.core.statustool`, beside the other status sections; the PyPI read is a seam that degrades to the `unknown` state on any failure.

- The flow declaration gains its stop half (issue #749): a stop-routing table beside the steps, mapping each (step, outcome) to a disposition. A top-level `stops:` mapping in design/flow.yaml names one row per outcome in the run record's own vocabulary — `failed` for every step (the step could not complete), and the verdict outcomes `fail` and `unproved` for the prove step alone (the step stands done; its verdict is the outcome) — and each row routes to one of three dispositions: retry (once; the bare word is the whole row, its bound its meaning), re-enter (a named step declared earlier — the corrective edit of issue #611 is this table's canonical row, prove's FAIL verdict routing to implement's re-entry, now expressible as data instead of hand-built in the runner), or park (the stop put to a person, carrying all four parts: a question, a recommendation, a default and a deadline — a park missing a part is refused as a hang with better manners). One row is built in and no declaration writes it: a stop that returns after its disposition is spent parks — the same stop twice parks. The flow check judges a declared table with the steps: rows for undeclared steps or for outcomes a step cannot return refuse as drift, duplicate rows refuse, and coverage is total over the enabled steps — every outcome an enabled step can return owes a row, so an unrouted stop is a defect the check names, not a hang a run discovers. A disabled step owes no rows and rows written for one stand ready; a declaration with no table stands as before, with the read naming the absence on its face. The check and the steps view render the standing table beside the plan. Atlas ADE's conductor route table is the prior art, thanked in docs/credits.md; its rows name command strings where these name the declaration's own steps and outcomes, and its recurrence rule rides in its walker where this table states it as a row.

- The bundled skills store gains **sweep-docs-budget**
  (issue #583, the skills coverage series): an agent chartered
  with a docs-size budget sweep takes the judged over-list
  from the check's own save run — each doc named with its
  tier and its standing against the baseline as standing,
  new, grown, or stale — dispositions every doc before any
  banking, banks only the growth that earned its size through
  the save's raise pair, and cuts or names the growth that
  did not, knowing a save writes every doc standing over
  budget at that moment, so a doc meant to stay unbanked is
  cut first or the save waits. The skill was
  acceptance-measured before it shipped, on a fixture tree
  with a grown manual, a new guide, a standing front door,
  and a guide bloated by one section pasted six times: the
  agent given only the skill and the no-skill control both
  reached the planted ground truth exactly — earners banked
  under #583, the bloat cut to its recorded size unbanked —
  the control by way of nine reference surfaces (three help
  surfaces and six reads of the prove source) and a full
  rehearsal on a scratch copy, the with-skill run with no
  reads beyond the skill and 734,301 fewer input tokens.
  The runs and the operation's coverage stand in the skills
  corpus (benchmarks/results).

- New command family `sweep` (issue #676): `gameright sweep surface --repo OWNER/REPO --patterns FILE [--history --clone DIR] [--dry-run] [--log FILE]` mechanizes the mechanical half of a public-surface sweep — the enumeration, shape classification, excision, byte-verification and per-item log the house ran by hand three times in one day on 2026-12-14 (196 locations on this repo alone). The pattern corpus names the banned class as literal patterns, one per line, each tagged `grant` (an invocation) or `record` (a ruling record or provenance recital); matching is literal and case-sensitive, the corpus carrying its variants explicitly. Hits are enumerated across issue and PR bodies and issue comments through the GitHub API, classified by shape — a grant hit standing alone (its whole paragraph or heading section the banned material and nothing else) is excised; a woven clause and every record hit are edited not at all and stand in the printed judgement queue — and every applied excision is verified twice: the plan byte-for-byte against the original outside the excised spans before the write, and the written body byte-for-byte by read-back after it, any failure a hard stop. Edits are silent; the tool posts nothing about a removal. With `--history`, committed files are enumerated at the tip and through history by grepping a local clone — never code search, which is blind to committed files — and reported, never excised. The classification core (`gameright.core.sweepcore`) is pure and fixture-tested; the handler drives it through the shared `gh` seam. Registry 133 → 135 commands; MCP classifies `sweep surface` as a write.

- New bundled skill `triage-prove-failures` (issue #583, the skills coverage series): the red prove umbrella's triage now stands in the guidance surface an agent loads for repo work. The skill carries the whole sort — read the umbrella's RESULT line and each failing check's own lines, name every failure's species (a real defect in the change set, baseline banking, a stale generated surface, registry divergence), and take only the remedy that species names: fix the change set, bank through the owning check's own `--save-baseline` (a raise only with its `--allow-raise`/`--raise-issue` record), regenerate a generated surface rather than hand-editing it, and reproduce a claimed divergence with the tree build before believing it — closing out on a whole-umbrella re-run, never on a weakened check. Acceptance-measured under #543's discipline: fresh agents with and without the skill triaged a fixture tree planting two of the four species (a file-cap baseline gone stale on a shrunk baselined file, and a hand-edited `generated/catalog.md`); both arms speciated and remedied both failures and closed green, standing within noise of each other on the self-naming species the fixture exercised; the runs stand in `benchmarks/results/skills.jsonl` and the operation's coverage row advances to measured. docs/skills.md names the skill beside the other families.

- The verify-and-merge skill's refusal of the legacy combined-status read is now mechanical (issue #672). A new core module, `gameright.core.skillguard`, carries the refused-route law, applied by the skills store wherever it loads: a bundled skill may name `get_status` only on a line that refuses it, and verify-and-merge must keep carrying the canonical `get_check_runs` read, the refusal, and the refusal's symptom (total_count 0, "pending" forever), so a future skill revision cannot route check state through the legacy read or retire the refusal by deleting it. The skill itself stands at version 2: step 2 names `get_status` a refused route in the guard's own vocabulary, and step 3 gains the newest-cluster rule — dedupe repeated runs by name keeping the latest started_at, and read every run standing in that cluster. The read itself is unchanged.

- New bundled skill `verify-and-merge` (issue #614): the canonical PR-verification reads now stand in the guidance surface an agent loads for repo work. Check state is the GitHub connector's `pull_request_read` method `get_check_runs` alone, with any rollup derived from the returned runs; the skill names `get_status`'s permanent "pending" and an empty `get_check_runs` read as instrument artifacts, never states, puts mergeability reads through the same connector first (zero CI runs usually means merge conflicts), and states raw `gh` as the fallback for what the connector's surface does not cover — the merge itself, reruns, issue edits — so the boundary is written down instead of discovered per task. docs/skills.md names the skill beside the other families.

- `gameright prove warnscan` regains the run-selection surface (issue #549, the migration-completeness sweep's finding against the demo's `gate.py warnscan`). The sweep's areas are its runs — import and boot, the names its baselines already use — and they are now selectable: `--areas import,boot` runs only the named areas (an unknown name refuses plainly before anything runs; an area not run is not judged against a baseline, and the report says so), and `--list` prints the areas and what each one runs without running anything or needing a Godot binary. `--repeat N` runs the sweep N times and merges the findings as the flakiness pass: a finding seen in every sweep is steady, one seen in some sweeps only is reported intermittent with its sweep count, and the merged set is what a baseline diff judges — a baseline finding is FIXED only when no sweep sees it. `--out-md <path>` writes the findings as a Markdown document. The baseline composition is stated in the command's own words: a `--save-baseline` from a scan that did not run every area refreshes the areas it ran and keeps an existing baseline's rows for the areas it did not cover (over an unreadable baseline it refuses, naming what would be lost), a baseline saved fresh from a partial scan names the areas holding no rows in it, and rows saved from a repeated sweep are the union over the sweeps with the intermittent ones named. The unscoped scan is unchanged: same runs, same report, same verdicts.

- The watcher's Actions form gains its floor (issue #689): the workflow `.github/workflows/watch-reconcile.yml` adds a schedule trigger that re-evaluates every open PR on a fifteen-minute cadence, and after a successful act the run now waits in-run for the reconciled head's dispatched checks to settle and judges that settled read through the same reconcile, so the act and the verdict over its product land in one run's record. The floor answers a platform fact the form's debut named with live evidence: events caused by the workflow token do not create workflow runs, and every check suite in this repo is created by Actions itself, so a check completion — however real — cannot wake the workflow here; the check triggers stand for suites arriving from outside Actions, base movement (a user's merge, never a token's) remains the wake for the transition that matters, and the schedule is the floor under both, named as a floor on the workflow's face rather than left as a silent gap.

- docs/watch.md documents the watcher's Actions form (issue #689): the in-repo trigger the migration lands — what fires it, the pinned machinery install and its update path, the explicit re-trigger that answers the token-push wrinkle and how its dispatch set is enumerated, the state riding the Actions cache as a memory rather than a source of truth, and where a desk reads the form's events (the run's artefacts and summary). The page's Actions-form section is the documentation half of the migration; the workflow itself landed ahead of it.

- The PR watcher gains the label-staleness condition: `gameright watch label-check` reads a waiting PR's claimed changelog labels against the live chain — through the landing step's own plan, anchored at the base ref — and fires the named transition "entry label stale: the chain moved" into the sink, with each stale claim (the label taken, the label the chain assigns) and the remedy on the event. Claimed names only: a versionless entry claims nothing and fires nothing, and the condition retires with the claimed form. In the same landing, the reconcile act's two seams re-point at the machinery that has since landed: its baseline re-derivation now runs each check's save with `--landing-with` naming the incoming side (#661's landing derivation), and its label corrections are read from the landing step's own plan (#655's `changelogland`) — the act's shape unchanged, its composition now the landed machinery rather than the transitional seams.

- Watch: the mergeable condition, and the reconciliation it triggers (issue #654). Green earned against a stale base is green a desk cannot merge: a PR can stand conflicting while every check passes — main advanced under it while it waited — and nothing in its check state says so (the case as lived: 18 green runs, a CONFLICTING PR, caught only when its owner poked it directly). Every watch event record now carries a `mergeable` field — `clean`, `conflicting` or `unknown` — read from the pull request's own mergeable state: from `pull_request` deliveries on the webhook path, and from a saved PR read on the reconcile path (`watch reconcile --pr-read`). The verdict core is untouched: green and red judge the checks alone, and an unreadable mergeable state stands `unknown`, never guessed clean. A settled-green PR standing `conflicting` fires its own named transition — "green, unmergeable: main moved" — when the pair completes, the verdict and the conflicting fact in either order, at most once per (repo, pr, head, condition). And the transition is a trigger, not a flag: the new `watch reconcile-act` performs the reconciliation itself over a checkout of the PR's branch — merge the base branch in, re-derive the baselines at landing through the checks' own saves over the merged tree, correct a claimed changelog label the chain has taken, push, record the act on the PR with its evidence, and let CI re-settle on the reconciled head. The routine case never reaches a human. A flag fires only for a valid issue — a content conflict the merge cannot take cleanly, a baseline recomputation beyond measured growth, checks red on the reconciled tree, or the reconciliation failing repeatedly on the same PR — and the flag names the issue, not the state. The landing re-derivation and the label correction ride seams to the #661 and #655 landing surfaces, composed here from the standing machinery (the checks' own saves; the changelog machinery's expected-label derivation anchored at the base ref) until those land. Tested with no live GitHub: the recorded-payload fixtures for the condition, and the act end to end over local git trees — the routine reconciliation, each flag class, and red settling on a reconciled head.

- The bundled skills store gains **write-changelog-entry**
  (issue #583, the skills coverage series): an agent whose
  change needs its changelog entry derives the version label
  from the repo's own pool with `doc changelog next` — reading
  the derivation's scope line and anchoring to the base ref on
  a branch — chooses bump and ship honestly, writes the
  fence-less entry, and passes `doc changelog check`. In a
  pooled repo the label is the pool's derived version, not the
  change's own step; in a sequential repo it is the chain end
  raised by the entry's bump. The skill was acceptance-measured
  before it shipped, on a pooled fixture whose standing pool
  derived 0.10.0 over a base of 0.9.2: the agent given only the
  skill finished in 9 steps with no reads beyond the skill, the
  no-skill control on a pristine-main CLI took 18, and a third
  agent found the skill through `doc skills` unprompted and
  completed from it in 20 — the runs and the operation's
  coverage stand in the skills corpus (benchmarks/results).

### Changed

- The skills-coverage series (issue #583) measures add-shot-flow: the bundled skill (v3, base text — config state: none) was acceptance-run against a no-skill control at n=3 per arm on a Godot fixture whose freight board state stood unreached, graded against the planted ground truth under the widened schema, with per-skill drain rows taken on the series' fixed probe set (the #663 drain measure). The operation's coverage row advances to measured; the run rows stand in benchmarks/results/skills.jsonl and the summary is re-rendered from them.

- The skills-coverage series (issue #583) measures attach-and-verify-mcp: the bundled skill (v2, base text — config state: none) was acceptance-run against a no-skill control at n=3 per arm on a fixture whose generated MCP catalogue was planted stale in two places, graded against the planted ground truth, with the series' first per-skill drain rows taken on the fixed probe set constructed in the batch (the #663 drain measure). The operation's coverage row advances to measured; the run rows stand in benchmarks/results/skills.jsonl and the summary is re-rendered from them.

- The skills-coverage series (issue #583, completed by issue #833) measures author-code-map-row v2: the bundled skill — reduced by issue #734 to the code-map sync's standing remainder (a new system's row, a duplicate's owner, a standing file's placement) and standing unmeasured since — was acceptance-run against a no-skill control at n=3 per arm on a fixed code-map fixture planting exactly those three shapes (a module duplicated across two rows, a file standing because two rows claim its folder, and a module whose name suggests bookkeeping while its content serializes and restores the run). Both arms completed 3 of 3 runs with maps verified correct on disk; the with-skill arm's median was 404,989 total tokens over a median 9 steps with no reads beyond the skill and the fixture, against the control's median 619,139 total tokens over a median 10 steps and 1–3 help reads plus dry-run probes per run. The operation's coverage row advances to measured; the run rows stand in benchmarks/results/skills.jsonl and the summary is re-rendered from them. With this landing the coverage series stands 15 of 15 measured.

- The benchmark results summaries stop paying the gate tax
  (issue #739, under #731: derived content carries no
  decisions, so it pays no adjudication). A measurement batch
  PR carries rows only: the summaries under
  `benchmarks/results/` are regenerated at landing from the
  landed rows, mechanically, instead of being hand-rendered
  and committed by every batch. The landing machinery is the
  family's own, extended: `setup ci` detects a
  benchmark-summaries surface where a tree carries both its
  benchmark recorders (`benchmarks/runner/`) and a committed
  summary, gives it no CI job — the generated workflow renders
  the scoping comment where the job would have stood — and
  the auto-render runs the recorders themselves (the tree's
  own scripts, with the running interpreter) under the
  double-render idempotence law. The watcher's reconcile act
  takes the two conflicts a batch landing can meet: a rows
  file conflict unions mechanically when both sides only
  appended over the base (the base's rows, then each side's
  appended rows, a row both batches recorded standing once;
  a rewritten standing row still flags as a content
  conflict), and a summary conflict is taken by neither
  side — the recorders re-render every summary over the
  merged tree on every act, run twice and verified
  idempotent, so no landing adjudicates a summary either.

- This tree switches its change judgement on (issue #912). `design/prove_rules.yaml` declares `change-base: origin/main` for docs-size, file-cap and script-cap — the declaration the baselines cure (issue #873) built and sequenced as a follow-up, deferred while the published judge's ruleset reader would have refused a setting it does not know; that wait ended when the home-form landing (issue #902) made this repo's CI judge from the checkout. The generated workflow is regenerated through `gameright setup ci`: the declared ref stands on the prove job's common flag and on the plain file-cap and script-cap jobs' own flags, with full-history checkouts where the ref read needs them, and `setup ci --check` reads the declaration back. From this change on, no branch banks a baseline in this tree: a change's growth stands as claims in the working baseline files, chained from the base's recorded values under their issue, and the baselines re-derive at landing — the merge-main-in and re-derive cycles the interim discipline charged every open pull request are retired. This change is the form's first witness: its own growth stands as a claim under this issue, judged against the baselines at origin/main, with nothing banked on the branch.

- The changelog check's base-side read is batched: `gather_changeset` now reads the base ref's pending entries and CHANGELOG.md in a single `git cat-file --batch` process instead of one `git show` subprocess per file (issue #565). The per-file loop priced the check at ~3.5 minutes of CPU on a few hundred pending entries — over 50 seconds for one gather on this house's contended VM against a 154-file base pool, now ~2 seconds — which twice blew a consumer's 900-second pre-PR gate timeout. The batch reader keeps the per-file read's exact contract: the same texts (CRLF content normalized as the text-mode read normalized it), None for a path git cannot produce, and the per-file read's own rendering for a path that names a tree. Verdicts and messages are unchanged, pinned by an equivalence harness over fixture trees and by new tests covering the batched read, its process count, and its edge cases.

- The assembled changelog stands in Keep a Changelog form, and a
  `bump:` header declares compatibility (issues #850 and #851,
  from the homebrew-conventions audit's R5 and R6). The assembler
  (`gameright doc changelog assemble`) now emits a
  `## [Unreleased]` section at the file's head, bracketed dated
  headings (`## [x.y.z] - YYYY-MM-DD`), and each release's entries
  grouped under the six categories — Added, Changed, Deprecated,
  Removed, Fixed, Security — with a compare-link block at the
  file's foot rendered against the tree's own origin remote.
  Entry fragments gain a third header, `kind:`, declaring the
  category; the tooling requires it of any entry it judges or
  assembles and names its absence — with classification as the
  stated migration — wherever a standing record is read. The
  change check's one-entry rule learns the migration's shape: a
  correction that changes nothing a standing entry declares or
  says, verified against the base read, is not the change's own
  entry and rides beside it. This repo's standing CHANGELOG.md
  is converted in the same change — released headings take the
  bracketed form and the link block, their entries standing as
  written, ungrouped: the historical record is not reclassified
  — and the pooled fragments toward the next release are classified
  (Added 89, Changed 41, Fixed 24, Removed 1, Security 1).

  The bump policy: the calendar rule is gone — no minor at a
  week start, no major at a milestone. `major` declares a
  breaking change, `minor` an additive one, `patch` a fix, and
  the deriver applies SemVer's arithmetic at 1.0 and beyond;
  below 1.0 it applies SemVer §4's reading, under which the 0.x
  line carries no stable-API contract and its leftmost non-zero
  position carries the significance — a breaking or additive
  declaration steps a 0.y.z line's minor position, every
  declaration steps a 0.0.z line's patch position. The "Plain
  semver" claims in CHANGELOG.md and CONVENTIONS.md are
  corrected to state this reading, the mechanics README's bump
  guidance is rewritten to match, the starter's laid-down texts
  teach the three-header form, and the bundled
  write-changelog-entry skill stands at version 4. The standing
  pool's derivation is unchanged by the new reading: base 0.3.2
  with one additive declaration still derives the minor step.

- Sequential changelog labels are now an auto-increment assignment only: an entry in flight carries the versionless working name `next-<slug>.md`, the change check judges it by its position-to-be, and the new landing step (`gameright doc changelog land --base-ref <ref>`) assigns its chain number from the live chain when the change lands — and mechanically corrects, before the merge, a claimed name the chain's movement has taken. Authoring claims no number, so concurrent entries have nothing to collide over; the bundled write-changelog-entry skill teaches the new form.

- `doc changelog next` now derives from the same base read the
  change check judges against: with no `--base-ref` named, it
  discovers the tree's base (the remote's default branch —
  `origin/HEAD`, else `origin/main`) and reads that ref's pool
  through the batched base read, so the two commands cannot
  disagree on a tree where both can read. A tree with a remote
  but no discoverable base ref refuses in plain words, naming
  the failure, instead of stating a version from its own
  partial pool; a tree with no remote stands alone and reads
  its pool whole. The orientation bundle's derived label reads
  the chain the same way, so the entry name it serves agrees
  with the stated form `next` prints. (Issue #783, on Grok's
  session as the witness: an unanchored `next` read 0.3.0 off
  a stale local pool while the pending chain at the base stood
  at 0.17.50.)

- The generated CI workflow's dispatch door is completed (issue #689): in `gameright setup ci`'s workflow generator, the changelog and prove jobs — the two diff-driven jobs that read the change set against its base — now admit `workflow_dispatch` beside `pull_request`, and every base reference they and their fetch step read falls back to the repository's default branch where no `base_ref` stands. The watcher's re-trigger dispatches the repo's CI workflows against a reconciled head, and a job that skips under dispatch leaves its required context standing at skipped with no success beside it — a head the branch protection will not merge, however green the verdict over it. With the door admitted, a dispatched run produces the two contexts for real, against the default-branch base a reconciled head is reconciled against. `.github/workflows/gameright.yml` is regenerated from the corrected generator, so the fix survives regeneration instead of living only in the instance.

- The generated CI workflows stop paying the gate tax
  (issue #738, under #731: derived content carries no
  decisions, so it pays no adjudication). A check-set change
  carries the generator's inputs, not its output: the
  workflows (`.github/workflows/gameright.yml` and the
  auto-render workflow beside it) are regenerated at
  landing from the landed tree's check surfaces, instead of
  being hand-regenerated inside every PR that touches the
  check set. The landing machinery is the family's own,
  extended: `setup ci` detects a workflows surface where a
  tree carries the auto-render workflow — its presence is
  the tree's opt-in to the landing machinery — gives it no
  CI job (the generated workflow renders the scoping
  comment where the job would have stood), and the
  auto-render regenerates the pair from the tree's own
  generator under the double-render idempotence law. The
  watcher's reconcile act takes a workflow conflict by
  neither side and regenerates the pair over the merged
  tree on every act, so no landing adjudicates a workflow
  either; `gameright setup ci --check` is the drift read on
  the landed tree, where it verifies the standing pair is a
  fresh generation of the tree's surfaces.

- Code-map docs state the model's two limits where the command is taught (issue #584, round-3 trace G + AE). doc.md's code-map reference — which presented `patch` as "mutates one row" with no cannot-create statement — now says patch mutates a row that already exists and cannot create one: a system with no row yet, the first system or any new one, gets its row written into the table by hand, and patch maintains it from there. And the map's file-level model is now stated as a model, in doc.md's code-map section and in adopting.md's code-map walkthrough: a row claims files for a system and everything the code-map commands judge is file membership, so what happens inside a file is below the map's grain — moving a function between listed files or changing its signature changes no membership, the map reports nothing on either, and both files stay mapped. Both pages name the verification for function-level change instead: `gameright look func <name>` reads the definition where it now lives, and `gameright look xref <name>` finds its callers. Docs text only; no tool behaviour changes.

- The code map stops paying the gate tax (issue #734, under issue #731's direction): its rows are authored, but its tick coverage is derived from the tree, so the upkeep is machine-carried at landing instead of hand-carried by every structure-moving PR. New action `gameright doc code-map sync` reconciles the map mechanically — a MISSING tick is removed, an UNMAPPED file joins the one row that lists files in its folder (a rename lands as the remove and the add) — verifies its own reconciliation by re-diffing the rewritten map, and leaves standing, named, what only a decision can settle: a DUPLICATE's owner, a file whose folder no row claims or two rows claim, a file whose name another row already lists under a different path. `doc code-map check` now names UNMAPPED and MISSING as regeneration notes rather than failing a PR for them; it still fails on a DUPLICATE and on missing or unreadable inputs. The landing machinery runs the sync: the auto-render gains the code map as a renderable surface (`setup ci --auto-render` syncs it on push to the default branch), and the watcher's reconcile act unions a conflicting map's rows where their text outside the ticks agrees and re-syncs the ticks over the merged tree, naming the standing count on its record. The bundled `author-code-map-row` skill is reduced to version 2 — the authored remainder the sync leaves standing — and its coverage record names version 2 unmeasured, the 2026-12-14 measurement standing as history over version 1's text.

- In the coupled form, `gameright setup ci` now earns a job
  surface only when the install that must run its command
  is among the toolsets the tree's coupling declaration
  consumes (issue #826, under #806). The script-cap surface
  was earned from the tree's files alone — any `.gd` file
  earns it — but its check (`gameright prove script-cap`)
  is registered by the gameright-godot toolset, and a
  coupled consumer's install carries exactly the toolsets
  its declaration names. DepthDriver consumes six toolsets,
  gameright-godot not among them, and carries `.gd` files
  under its test fixtures, so its generated script-cap job
  stood red from its first run — `invalid choice:
  'script-cap'` — saying nothing about its tree (DD #2199).
  The generator now carries each job surface's owning
  toolset: in coupled form, a surface whose toolset the
  declaration does not consume — script-cap on the godot
  toolset; the roadmap, code-map and tasks surfaces on the
  doc toolset; the contracts, load-graph, file-cap and
  prove surfaces on the prove toolset — is detected and
  reported, a comment stands in the workflow where its job
  would have stood, and no job is wired, the deps shape
  (issue #361) on the toolset axis. The auto-render skips a
  render whose command an unconsumed toolset registers, on
  the same terms. The published form's install carries
  every toolset, so its wiring is unchanged.

- tools/coupling.py re-syncs to DepthDriver's copy (issue #763): one docstring line reworded there — a PR reference now names the hub repo by role instead of by a game name its release check keeps out of that tree — and the identical line lands here so the coupling tool stands byte-identical in both repos again, verified by diff. No behaviour changes.

- The code-map patch and sweep refusals on an empty map say
  the actionable thing (issue #585). Patching a system into a
  map with no rows failed with `No system row matches
  'Player'.` followed by `systems: ` and nothing after it —
  an empty list rendered as if it were evidence, which reads
  as a rendering bug. The failure itself was always correct
  (patch maintains existing rows and cannot create the first
  one), and the check's own `next:` line already said so. The
  patch refusal now names the state and the remedy in the
  same plain words: the code map has no rows, and the first
  row is authored by hand in the map's table. The sweep
  refusal for a named system shared the shape and gets the
  same treatment. On a non-empty map both refusals keep their
  current form — the systems list is meaningful there. The
  error class (`unknown-system`) and the behaviour are
  unchanged; only the printed message moved.

- prove file-cap: a baseline re-save refused under the never-up ratchet now names its remedy on the RESULT line (issue #561). The refusal's fields carried only `error=baseline-raise-refused` and the baseline path, so the way forward — re-save with `--allow-raise "<reason>" --raise-issue #<issue>` — lived only in the body lines the session/CI machinery files into the detail log, and two desks in one day recovered it by reading the package source. The refusal now carries a `remedy` field in the refusal lines' own words: the two flags when no allowance stands, and the record shape the allowance must take when the refusal was the allowance's own form. The successful paths' RESULT shape is unchanged. The tree's own baselines record the authorised growth under this issue: the file-cap baseline for the two source files and their test file, the docs baseline for the docs/prove.md sentence stating the behaviour.

- The `flow-gather-assembly` step language is reduced to
  the assembly implementation's contract statement (issue
  #723, from the shape audit's mechanical stated form).
  The version-1 text stated the gather's discipline as
  prose — derive the targets, assemble per target, hold
  the caps, correct the map where the packet and the code
  disagree — for a step no model runs: the assembly arm is
  a registered harness implementation, and its operations
  were already deterministic (targets derived from the
  task's own naming, one `look context` packet per target,
  missing sources named on the packet's face). The
  version-2 text states that contract and nothing else:
  derivation bounded to what the task names, the five-
  target cap and look context's own caps, the lazy
  gameright-look dependency and its plain-words failure,
  and the packet as the artefact the declaration hands on.
  The skill's flow-corpus measurement stands as history —
  the #552 matrix rows measured pipelines carrying the
  version-1 text, and the version bump is the stated form
  that keeps the two texts from pooling.

- The flow-implement language names its closing referent (issue #645): step 6's "the finish (docs, code map, changelog)" now reads "the job cycle's finish (docs, code map, changelog)" — the Finish phase of the job cycle (`docs/job-cycle.md`), where that closing work is actually performed, outside the flow's four steps. An agent handed the skill alone can now resolve the reference instead of reading a fifth flow step the machinery does not have. No behaviour changes.

- Flow prove: the interim binding is whole (issue #658). The prove step's prove-umbrella binding now runs the landing check at the finish, as #552's design named it: over a tree carrying a landing declaration — resolved exactly as `status landing-check` resolves it — the gate runs after the umbrella, and the step's verdict composes both halves, each half's RESULT standing on the record; a FAIL in either fails the step with the failing half named. A tree with no landing declaration runs the umbrella alone, the absence named on the record — no landing verdict is fabricated over a tree that declares nothing, and a declaration that cannot be read or cannot run stands as the landing half's FAIL, never its pass.

- The bundled **flow-prove** language is reduced to the
  contract of the command that runs the step (issue #724,
  the shape audit's mechanization programme). The prove
  step's operations — selection by the change over the
  declared and derived case universe, the run, the
  verdicts artefact read back from the verdict ledger
  with its judge stamps, the interim binding's
  composition with the landing check, and the bounded
  corrective-edit rerun — were always performed by
  `gameright flow prove`; the skill's prose carried them
  as a procedure an agent executes by hand. Version 2 of
  the language names the command and what it performs,
  and keeps the one judgement in the loop, stated as the
  implement step's rather than the prove step's: what
  the corrective edit changes, taken from the failed
  verdicts. `docs/skills.md` records the reduction
  beside the flow's step languages.

- The skill-packs programme (issue #663) measures the full-flow pack: the pack stands re-assembled over current main (nine members as the pack's own record states them; unmodified = pack v2, derived label 1.4.0; full-flow-modified = pack v3 with the flow-understand second step and the write-changelog-entry fourth step replaced, derived label 1.3.3) and acceptance-run on its composite fixture ("waymark", 25 items) at n=3 per arm — composites with-pack, without-pack, and with-pack under the modified configuration, the members' singles slices in both configurations, and the drain on the fixed probe set v1. The run rows stand in benchmarks/results/packs.jsonl (156 rows standing) and the summary is re-rendered from them; the batch's stated read stands on the issue.

- The skills-coverage series (issue #583) measures install-and-adopt: the bundled skill (v5, base text — config state: none) was acceptance-run against a no-skill control at n=3 per arm on a purpose-built project fixture (a small Python tool in a bare git repo, its signals planting the shared scenario), graded against 12 planted sub-items under the widened schema, with per-skill drain rows taken on the series' fixed probe set (the #663 drain measure). The operation's coverage row advances to measured; the run rows stand in benchmarks/results/skills.jsonl and the summary is re-rendered from them. This landing completes the #583 singles corpus — 15 of 15 operations measured.

- Benchmarks README: the installed-Godot operational remainder
  of PR #520 lands inside "The Godot version is recorded, not
  staged" — the section that already carries the ruling half
  (landed via PR #523 and the install-topology canon). Now
  stated there: `GODOT_BIN` names the installed executable; the
  tools launch it with the subject project as the working
  directory and pass that directory as `--path`; the executable
  is never copied into the work area, a cell, or a second
  directory on `PATH`; and the mechanism — an install is the
  executable plus the files beside it (a Steam install's
  `steam_api64.dll`), so a copied executable does not bring the
  install with it, and a session that cannot start the copy
  searches the rest of the disk, which is how it finds the
  other prompts and the earlier runs. Documentation only; no
  behaviour change.

- The bundled `run-landing-check` skill stands at
  version 3 (issue #819): in a landing finish, the gate
  runs twice — over the tree as handed over, before the
  finish's own remedies, and again after them — and the
  report carries both verdicts. The full-flow pack batch
  (issue #663) found why: the gate renders a miss's
  declared fix only on a missed run, and the finish's
  stated order (the entry written, the baseline
  banked, then the gate) left the composites' only
  directed gate run standing after the banking that
  cleared it, so the declaration's fix text never stood
  in any output the landing report could carry — the
  composite lc-3 item scored 1 of 9, the one pass an
  undirected act, while the singles, handed the missed
  state as their setup, carried the text 6 of 6. The
  gate's rendering contract stands as stated (a
  pass prints no remediation); what moved is the
  caller's order around the command, stated in the
  skill beside the contract it already carried. The
  skill's standing measurements stand as history over
  the earlier texts; the version-3 text's measurement
  is owed to the post-publication benchmark programme
  (issue #820).

- The landing skill pack is measured three ways on its composite fixture — the pack as bundled and under its modifying configuration, no pack at all, and the sum of its four member skills run singly — with the pack's drain on unrelated work read on the fixed probe set. The batch's rows and its rendered summary stand in the benchmark record; the pack completed the landing whole in two of three runs as bundled and in none of three with no pack loaded, and every member skill completed its slice in every run.

- The next release is named 0.3.3 by the Author's ruling, and the
  pending pool stands in that name: every fragment is renamed into
  the 0.3.3 line with its record unchanged, and this entry declares
  the line by `reset:`, so the pool's derivation reads 0.3.3 — the
  version is set by the naming, not derived from the bumps the pool
  carries. References to the superseded target come out of the tree
  in the same change: the full-flow fixture's stated labels
  move to that fixture line's own numbers, the benchmark records
  follow them, and the changelog suite's pins settle on the
  declared derivation.

- `gameright status pr-verify` now judges the raw check-runs payload through an explicit projection whose losses are findings (issue #898, the CI core audit's part (1) for this judge). Every run in the payload is accounted for — judged, set aside in a named contest, superseded by its cluster's standing run, or named on the verdict as a loss with the reason it could not be attributed: a misshapen record (not a check-run object, or carrying no name), a head mismatch (a run carrying a head that is not the PR read's head — the lifted `head_sha` is now spent on this attribution), or an unseparable run (no readable `started_at` for the cluster rule to place). A verdict computed over losses states the partial read on its face and does not certify — the new `partial-read` state, NOT MERGEABLE, with the re-read remedy — so the verdict never reads cleaner than its evidence; a read carrying runs but none attributable reads `partial`, not `empty`. The PR sweep's per-head read inherits the accounting (an unattributed head reads `partial`, never `empty`). Witnesses drive the real read path: the dual-event shape loses nothing, a foreign head's run is named not judged and not silent, and a misshapen record is named in plain words, never fabricated into a verdict.

- The prove pack's measurement batch stands recorded
  (issue #663): 42 runs of record on the
  prove-composite fixture — the with-pack,
  without-pack, and with-pack prove-modified arms at
  n=3, the four members' singles slices in both
  configurations at n=3, and the drain on fixed
  probe set v1 with the pack resident in both
  configurations and absent. Every row carries its
  configuration state and per-skill modifications,
  its tokens split input/output from the running
  runtime's own usage reporting, and its grading
  against the fixture's ground truth; the summary
  surface re-renders through the pack recorder.

- The tree's own prove ruleset record (`design/prove_rules.yaml`) now states its configuration whole: the header documents all ten settings the ruleset reader accepts — `components` and `change-base` stood undocumented — and the notes whose premises had ended are corrected. The `always:` note no longer waits on the published judge (its reader refusing a setting it does not know was true of the published 0.3.2 build, verified against the tag; since the home-form landing the checkout judges this tree, and it has known the setting since it landed): the tree states no always set, deliberately, every check's trigger covering the surface it judges for this tree. The `baseline-base` and `change-base` notes state this tree's position on each — none declared for the first, the second's declaration filed as its own change — and the checks list names floor-check, which the selection has carried since it landed. No setting's value changed; the selection this tree runs is exactly the one it ran.

- Prove selection learns the run discipline (issue #747,
  from the Atlas ADE pillage on #615; ADE cited as prior
  art in docs/credits.md). What ADE's test stage does —
  an always-run set, the tests its graph selects for the
  change, one identical rerun of a failure with a pass on
  rerun stopped as flaky, and reds that are red on main
  too carried — the umbrella now does over GameRight's
  own derivations, without ADE's hand-kept per-file header
  graph and without its fixed-step climb:

  - The always-run set is stated per tree. A prove
    ruleset entry gains `always: true`: the check runs on
    every umbrella run, its trigger no longer deciding,
    and the run's face names the always-run checks it
    selected. A case's always class — a route carrying
    the bare `*` — now fires on every change set, the
    empty one included.
  - The reached set is derived from the tree's code map
    over the diff: the map's rows say which area each
    path belongs to (a listed file, or a folder tick
    claiming every path under it — read exactly, by path
    rather than by existence, so a deletion reaches its
    area as an edit does), and every case covering a
    reached area is selected beside the routed ones.
    Which area a case stands for was already declared
    (its `covers`); until now the areas selected nothing.
  - A failed case is rerun once, identically. A pass on
    the rerun is the recorded outcome, marked flaky on
    its verdict-ledger row and on the run's face.
  - A failure standing the rerun is probed in a scratch
    checkout of the change set's base: red there too, it
    is carried — marked red-on-main on its row, counted
    apart, never in the run's failure tally or its
    failure classes — while the row's verdict stands
    FAIL. Ledger rows gain the mark as a defaulted key,
    so rows written before the discipline read unmarked.

  This tree's own ruleset adopts no `always` declaration
  in this change: the PR-time judge is the published
  build, whose ruleset reader refuses settings it does
  not know — the tree states once the release
  carrying this build is the judge (the #757 sequencing).

- The re-save-baseline operation is mechanized (issue
  #725, the shape audit's mechanization programme). The
  bundled skill carried the operation as prose: a fixed
  mapping of the three size checks to their baselines, a
  deterministic classification of every entry's movement,
  and a named save protocol. The new `gameright prove
  baselines` command performs the payload: for every
  baseline that stands in a tree it runs the owning
  check's own judgement — file-cap bare, docs-size under
  the tree's prove-ruleset tiers, script-cap through the
  Godot toolset — classifies each baseline CURRENT,
  BANKABLE, RAISE, DEFECT or UNJUDGED from the check's own
  fields, and prints the verdict with the check's own
  baseline rows. With `--save` it banks the bankable
  baselines through each owning check's own
  `--save-baseline`, saves a raise only under the
  `--allow-raise` / `--raise-issue` pair (without it the
  owning save runs so its own refusal is the report), and
  re-judges every saved baseline before calling it banked.
  The skill stands reduced to Version 2: invoke the
  command, read its report whole, and supply the one input
  the sizes cannot give — a deliberate raise's
  authorization. The skills corpus record carries the
  mechanization as an amendment row, the measurement
  standing as history.

- The baseline checks' refusals now name the remedy they expect (issue #701). The never-up refusal lines — and the landing derivation's beyond-claim refusal, which returns the same lines — state in their own text that the expected remedy is to trim or split the file so it measures within its recorded claim (for a duplicate-basename move, to resolve the duplicate or the added paths), with the deliberate raise standing beside it as the named exception, its --allow-raise / --raise-issue mechanics unchanged. The refusal's RESULT-field remedy carries the same naming, so the line an agent reads at the point of failure, and the CI summary rendered from it, names the split instead of leaving the remedy to the doctrine docs alone. The watcher's baseline-beyond-growth flag record likewise names its clearing act as its remedy: the page trimmed or split so the merged tree measures within the union of the claims, or a raise recorded under the standing override, named as the exception; the flag's dedup and firing conditions are untouched, and no other flag class carries the field. The pawl, the override's record shape, and the derivation's judgement do not move. The file-cap growth this wording itself causes in the two source files and their three test files is banked as a raise recorded against this issue.

- The registry surfaces stop paying the gate tax (issue #732, under
  #731: derived content carries no decisions, so it pays no
  adjudication). The CI workflow's generated-surfaces freshness
  step is gone and the core suite no longer judges the committed
  copies: a change to the registry lands without hand-carrying the
  `generated/catalog.md` and `generated/mcp_tools.json` diffs. The
  landing machinery regenerates them from the landed tree's own
  code instead — the auto-render gains the registry render (a
  subprocess over the tree's own generator, verified clean and
  idempotent before anything commits), and the watcher's reconcile
  act resolves a merge conflict in the surfaces by regenerating
  them rather than flagging it; a regeneration the tree's
  generator refuses still flags the conflict as a valid issue. The
  registry surface is detected only in the registry's own source
  tree and carries no CI job: `setup ci` renders its scoping
  comment where the job would have stood. The prove ruleset's
  `catalogs` check is stated to match: a stale generated
  surface earns a regeneration note on its output, never a
  failure — what still fails is authored, a doc reference naming
  no registered command — and its default failure classes are
  drift alone, in the ruleset defaults, this repo's ruleset, and
  the starter's declared copy alike.

- The skills-coverage series (issue #583) measures render-status-report: the bundled skill (v3, base text — config state: none) was acceptance-run against a no-skill control at n=3 per arm on a self-contained wired watching-tree fixture — a bench profile over one fixture repo, seeded watermarks and roadmap memory, planted checkpoint entries and bullets, a stale packet planted in the tree as the stale-presentation trap, and a roadmap checkout planting 9 assigned items, 5 done — graded against the planted ground truth of 13 sub-items, with per-skill drain rows on the series' fixed probe set v1 (the #663 drain measure; the set reconstructed against its recorded specification, the original bytes having stood in the constructing batch's deleted scratch). The operation's coverage row advances to measured; the run rows stand in benchmarks/results/skills.jsonl and the summary is re-rendered from them.

- The roadmap renders stop paying the gate tax (issue #733, under the derived-surfaces direction on #731): derived content carries no decisions, so it pays no adjudication. `doc roadmap check` no longer fails a change for a rendered surface behind its source — ROADMAP.md, the README block and the badge now read as regeneration notes, each stated on the sitting judge's own basis (derived live when the board answers, stored blind when it cannot) with the cause named: the board moved since the render, or the change's own source edits left the surface behind. The check still fails authored defects — a malformed source, a broken citation, a join that does not close — and the one freshness-shaped defect a landing cannot absorb: the README markers gone while the surfaces stand, which the landing regeneration itself would refuse. `doc roadmap diagnose` keeps the stored-vs-derived divergence as its one failure — a stored status the board has moved past is authored source data no regeneration settles — and `--fix` now applies the sync bridge for it in every case; the board-movement stand-down, which prescribed merging the base branch in as a git act the command does not perform, is abolished with the tax it fed. The auto-render runner verifies the regeneration it commits: it renders twice and commits only when the second pass changes nothing further, so a render that cannot settle fails the run instead of landing. Docs (roadmaps, setup, core, doc, adopting) and the roadmap command's own help carry the new division: the checks judge authored content; the landing owns the derived content's freshness.

- `gameright doc roadmap render` names the divergence it
  creates, and can close it in the same run (issue #613). The
  render derives cited items' states live from the board and
  writes the surfaces from the derived states, but it used to
  say nothing when a derived state disagreed with the status
  the source stores — and the two judges of a rendered tree
  read different states: a live `check` derives, while a judge
  that cannot read the board (CI, where `gh` is not signed in)
  compares the surfaces against the **stored** statuses. A
  freshly rendered, locally green tree therefore failed CI as
  "stale" on every surface, and the render — the surface that
  created the divergence — was silent at the point of
  creation. Now a divergent render lists each item with both
  states (`stored 'planned' -> derived 'done'`), names the
  consequence (the board-blind judge will fail the tree as
  stale), and names the remedy. The remedy is the new flag:
  `render --sync-stored` writes the derived statuses into
  `design/roadmap.yaml` in the same render, through the
  in-place edit machinery `set` and `sync` use, each change
  named on the output — after it, the source both judges read
  stores the states the surfaces carry, and the check passes
  under either judge. Without the flag a render never writes
  a stored status (the naming is the whole intervention); a
  `--sync-stored` render whose board cannot be read brings
  nothing along and says so, leaving the source byte-for-byte
  as stored. Tests pin both modes: the divergence naming with
  the source untouched, and a `--sync-stored` render followed
  by a passing check live and a zero-problem check with no
  board to read.

- `gameright doc roadmap check` names the cause of a stale
  render (issue #563). The three stale problems — ROADMAP.md,
  the badge, the README block — each carried the same
  undifferentiated line (`is stale: run \`gameright doc roadmap
  render\``), but a render goes stale for two different reasons
  with different remedies: the branch's own source changes, or
  board state moving under the branch (an unrelated merge
  closing an issue anywhere). When the derivation ran, the
  check now tells the two apart by comparing the surface
  against the source as stored: a surface that still agrees
  with the stored source is stale only against the board, and
  its line says so — "the board moved under your branch …
  rebase and run `gameright doc roadmap render` — this change
  did not stale it" — while a surface that disagrees with the
  source itself reads "your change staled the render", with
  the remedy to re-render and review the refreshed surfaces
  as part of the change. When the derivation did not run
  (offline, CI without a signed-in `gh`), the two cannot be
  told apart: the line stays plain, and the existing
  source-state note names the state the surfaces were judged
  against. The PASS output is unchanged.

- The bundled **run-landing-check** skill is reduced to
  the contract of the command that runs the gate (issue
  #727, the shape audit's mechanization programme). The
  landing gate's operations — finding the tree's
  declaration (a `--config` path, the status config's
  `landing:` value, or `design/landing.yaml`), running
  every declared check in declaration order, and
  rendering the verdict with each miss's `fix:` text
  verbatim, the bounded output tail, the coverage read
  and the run's provenance — were always performed by
  `gameright status landing-check`; the skill's prose
  carried them as a procedure an agent executes by
  hand. Version 2 of the skill names the command and
  what it performs, and keeps the one input the command
  cannot derive: the requester profile the work runs
  under, which a tree's status config may make the
  carrier of its `landing:` path — running under the
  default requester can judge a different declaration
  than the work's own, or none at all, and the handler's
  fixtures now pin that deciding step in both
  directions. The skill's corpus measurement stands as
  history, stated on the coverage record as
  measuring the gate's operation carried as prose; the
  version is the stated form that keeps the two texts
  from pooling. `docs/skills.md` records the reduction
  in the skill's place.

- The shot protocol artifact stops paying the gate tax (issue #737, under #731): the godot-shot package's generated `shot_protocol.json` is derived content, so protocol changes no longer hand-carry its re-emission. The protocolgen check now fails only authored defects — a file that is not the generator's JSON, carries no producer stamp, or was hand-edited apart from its stamp — while a genuine emission standing behind the generator, byte drift under a matching stamp, and a missing file are regeneration notes, never failures. The watcher's reconcile act re-emits the artifact at landing from the merged tree's own generator (a subprocess with the tree's source dirs on PYTHONPATH — the installed gameright renders only its own protocol), emitted twice and verified idempotent, then read clean by the tree's own check; a merge conflict on the artifact is taken by neither side, and a generator that cannot emit or settle is flagged like any other valid issue.

- The showcase site's regeneration now happens at landing
  (issue #736). A tree carrying `tools/showcase.py` and its
  committed `site/` earns a showcase surface in `gameright
  setup ci`: detected and reported, deliberately given no
  PR-time job — the site is derived content, so no check taxes
  a change for the committed copy's freshness — and renderable
  by the auto-render, which runs the tree's own generator on
  every push to the default branch under the same double-render
  idempotence law as the CLI renders (the generator runs where
  no toolset is installed, so its render is the tree's script,
  not a gameright command). The Pages deploy regenerates the
  site from the landed tree and verifies the regeneration
  before uploading, and the showcase test suite now pins the
  property the landing stands on — a generation that is clean,
  deterministic, and settled — reading its content promises
  over a fresh generation instead of failing over a stale
  committed copy.

- The demo's slice/session machinery (slice.py) now has its
  disposition on the record (issue #550). The #544 migration
  sweep found slice.py with no GameRight counterpart and no
  record naming it dropped, superseded, or project-layer — an
  unrecorded absence beside session.py, whose own not-ported
  parts were recorded in the `gameright look summary` module
  docstring. The disposition, settled on the evidence of both
  codebases, is recorded in that same docstring, where a reader
  of the session machinery looks: the gathered-index core
  (plan's seed, adjust's maintained index, expand's rendered
  packet, gather-pick's model refinement) is superseded by the
  GUIP flow's Gather step — per-run deterministic assembly and
  the agent arm — with the session-plan flow itself standing as
  a measured arm in the flow benchmark matrix, and the plan's
  kept sections living on as the Understand step's approach
  artefact and the flow run record; the session lifecycle
  around the core (open/start's worktree and week-branch model,
  commit's push ritual, references' Build-task grants) is
  project-layer, staying with the game repos. No code changes:
  the record is the deliverable, closing the absence the sweep
  filed.

- The starter's split-and-move recipe (`protocol/refactor.md`, laid down by the `refactor` starter module) now stands at the rule level of the demo recipe it replaces (issue #548). Where the old text gave four generic steps, the recipe now carries: the no-new-code rule with its full enumeration (no features, tunables, comments, renames, reformats or drive-by cleanups; no helper that was not already in the tree except a shared-module extract of near-identical existing bodies) and the wiring edits a move is allowed (a type annotation on a moved line, a load or import of the moved code, a one-line facade delegate, an explicit host or context parameter); the placement rules for splitting a file into a facade and a folder of helpers (facade beside its stem folder, trimmed names, a qualifier kept when a trimmed name is generic, two characters or fewer, or collides with another basename — basenames unique repo-wide; a cluster over nine files splits one level; loose single files stay loose); the no-circular-reference rule (the facade loads its helpers, helpers never load the facade); and proof by line-multiset compare against the original plus the tree's checks and smokes run before and after. The rules are stated generally for adopters; the Godot-specific forms (the `: Type` annotation, `load()` / `preload()`, `host` / `pt` / `ui` / `p` on a moved `static func`) are marked as Godot's where they appear. A starter test pins the recipe's rule-level content.

- The test-mass audit (issue #889) censused per-test durations across the whole suite and cut what the classification found: 10 tests, all duplicated proof. The reconciliation act's refusal-to-flag path stood proved five times over its seams (one helper, two flag kinds); three of the repetitions are cut and both flag kinds keep a standing proof. Its freshness-change recording stood proved four times; three are cut and one standing proof remains. The auto-render's second-run no-op stood proved over a second tree whose surface's regeneration is separately witnessed; cut. The root suite re-ran imglib's selftest in an isolated subprocess although the img suite proves both the selftest and the isolated shape; cut. No behaviour loses its only witness — every cut's standing proof is named in the census on the issue — and no capability, command, or behaviour changes.

- The PR watcher's trigger migrates into GitHub Actions (issue #689): a new workflow, `.github/workflows/watch-reconcile.yml`, carries the landing-reconciliation system in-repo. It is triggered by GitHub's own state changes — a check suite or check run completing, and a push landing on the base branch — and in the run it reads each concerned PR's check runs and mergeable state fresh through gh's API (never the combined status; the check-runs read is deduped by name keeping the latest started-at cluster, the house's standing shape for that read), judges the read through `gameright watch reconcile` over the same pure verdict core the polling carrier drove, and on the named transition — settled green, standing conflicting — performs the act through `gameright watch reconcile-act` over a checkout of the PR's branch: base merged in, baselines re-derived at landing, a taken changelog label corrected, push, and the act recorded on the PR by the act itself. The machinery the workflow runs is installed from this repo's own tree at a ref pinned on the workflow's face (the watch family stands unreleased in this pool; the pin's update path is stated there, and a published release carrying the family supersedes it). The wrinkle the form answers: a head pushed with a workflow token does not retrigger workflows, so after a successful act the run explicitly re-dispatches the repo's CI workflows against the reconciled branch — the dispatch set enumerated at runtime from the workflows that ran on the old head under the pull-request event, intersected with the workflow files declaring both the pull-request and workflow-dispatch triggers, never a hand-kept list. To stand ready for that door, `ci.yml` and `changelog-pr.yml` gain a `workflow_dispatch` trigger (the changelog check's base falls back to main under a dispatch, the only base it ever judges against). Settled events land in the run's watch-events artefact and flag-class events are named in the run summary — the artefact and the summary are where a desk reads them. The polling carrier of #686 stands down in the same act that proves this form on a real transition; the webhook endpoint of the original design was never stood up in this house and is not part of this form.

- docs/watch.md is tightened (issue #689): the setup, shape, flags and honest-boundary sections say the same things in fewer words — the front-door and webhook steps lose their asides, the fixture catalogue is named in short form, and no instruction, field or class changes meaning. The page's banked size in design/docs-baseline.json drops with it. The tightening also returns the page's growth arithmetic to the shape the landing derivation covers: with the proving PR's Actions-form section still to land, the merged page stands within the two landings' recorded claims, so the reconciler's re-derivation at landing can bank it.

- docs/watch.md's reconcile section names the Actions form as the fallback path's second driver (issue #689): the form's runs assemble the check-runs and pull-request reads from gh's API — the check-runs read deduped by name keeping the latest started-at cluster — and hand them to `watch reconcile` unchanged, so a verdict means the same thing whichever carrier assembled the read. The page's growth is banked in design/docs-baseline.json under #689.

### Removed

- Roadmap: the sweep-gdhealth-policy item is removed. Issue #547 is closed as not planned on the owner's ruling — gdhealth is not part of GameRight; its dependency policy is per-repo configuration in the repos that run the checker. The disposition stands on the issue.

### Fixed

- The generated affected-tests job no longer dies in seconds on every pull request (issue #897). The job installs the latest published gameright at run time, and the selection command stood in the tree ahead of the release carrying it, so the run step died on argument parsing before doing anything. The published form's job now carries a carry probe between the version report and the base fetch: it asks the installed build the command's own `--help` question, and a build without the command ends the job at a named stand-down — the installed build, the missing command, and the issue named in the log, a warning annotation, and the step summary — with the fetch and run steps standing down on the probe's output. The first run whose installed release carries the command runs the selection with no further change: the surface activates with its release. The coupled form, whose install is the tree itself, is unchanged.

- The generated affected-tests job now provisions the machine it runs the selection on (issue #907). The job is the one generated job that runs a tree's own test suites, and it stood up nothing the suites shell out to — so the first time the home form ran the selection for real, the media/OCR/Godot tail failed on missing programs while the repo's provisioned tests job stood green on the same head. The generator now derives the job's provisioning from the tree's own deps declarations: the root deps.toml plus every manifest bundled in the tree's packages, merged under the deps system's agreement rules — a disagreement refuses generation in plain words, as does a required program the generator carries no recipe for. The derived set is provisioned before the run: the apt packages (ffmpeg, which also provides ffprobe; tesseract-ocr; xvfb; fontconfig) through the archive cache, and Godot by the pinned, checksum-verified release fetch the declarations name, with GODOT_BIN set for the steps that follow. Required and optional declared programs are provisioned alike — an optional dep's absence degrades silently inside a run, and a green read over a partial selection is no read. Python modules are not provisioned: they are package dependencies and ride the job's install. A tree declaring nothing external gets the job it has today, and in the published form the provisioning steps stand down on the carry probe with the fetch and the run.

- `prove affected-tests --run` now runs its selection in the shape the suites themselves run (issue #914). The old shape executed the whole selection as one unittest process importing every module by its repo-relative dotted name from the tree root: no tests directory stood on the path, so test modules that cross-import siblings failed to import wholesale, one suite's imports poisoned another's verdicts, and the generated affected-tests job could not go green on a substantive selection no matter how the runner was provisioned — the per-suite tests job stood green on the same heads. The selection is now grouped by the test root that contains each file, and each group runs in its own fresh child process with that directory on the child's path and the group's modules named as the directory's top-level modules — the discover shape the shipped suite runner runs each suite under — so a selected test imports exactly as it does in its own suite. A failing group names each failing test and its assertion at the end of the run's output and never stops the other groups. The selection's scope is also settled, on its face: benchmark-subject tests are not unit tests of the tree that stages them. Test-root discovery no longer claims a tests directory inside a nested tree — a subtree carrying its own project marks (its own pyproject.toml or its own design/ directory) that is not one of the tree's packages or the tree root itself — and the selection names every nested tree it passed over; a subject's suite remains its own, run by the benchmark scorers in the subject's context. A declared test_roots governs as before: discovery is only the fallback. This is the witness issue #907's provisioning waited on: the generated job, provisioned and running in this shape, can now go green with its run's scope matching its face.

- The pool-assignment judge now reads the diff's raw accounting end to end (issue #861). Since the kind: header became required (issue #850), a standing entry written before it existed drops out of the new tree's parsed pool — and the judge's cross-checks against that parsed accounting (added_names, touched) refused the planner's true assignment over exactly the pre-kind pools the route was built for, while the gather filled the rename targets' raw texts only for entries that parsed. The judge now derives its rename targets from the diff's entry pairs alone and starts its verdict from its own evidence (the recomputation, the comparison, the byte check) instead of inheriting the gather's parse problems; the gather reads the raw text of every entry path the diff adds or modifies, parsed or not. A gather-level witness numbers a kind-less pool through both the --range and --diff inputs.

- A prove baseline re-save now preserves the existing
  formatting of the entries it does not change (issue #562).
  Both baseline writers (the size writer behind docs-size,
  the cap writer behind file-cap and script-cap) used to
  re-render the whole file with `json.dumps(indent=2)` on
  every save, so entries the save never touched came back in
  expanded multi-line form: every landing's baseline diff
  carried formatting hunks for debt the change did not make
  (desks hand-reverted them, 13+ times by one desk's count),
  and the one entry whose form is load-bearing — a consumer's
  release check requires its allow-note entry to stand as a
  single line — came back expanded and got the baseline file
  itself flagged by the consumer's own scan. A re-save now
  works from the standing file's text: an entry whose record
  is unchanged is written back as its own text span, byte for
  byte; an entry the save changes is re-rendered in its own
  form (a single-line entry stays a single line, an expanded
  entry stays expanded); a new entry takes the file's
  standing form. When the standing text does not scan as a
  plain list of records — no file, a broken file the re-save
  is repairing — the writer falls back to the historical
  whole-payload rendering. No content, verdict, or
  raise-record behaviour changes: the loaders judge the
  parsed records, never the form.

- Benchmark text corrected against the code it describes (issue #581, round-3 traces Y + Z). The suite README's check-env passage named the MCP probe's round-trip target as `gameright_doc_changelog`, a tool that does not exist on the current surface: the probe dispatches `tools/call` on the `gameright_doc` root with `op` `changelog` and action `check` (the flat name survives only as the probe's fallback for the frozen flat-era server), and the README now names the real target. The same passage claimed check-env "performs both halves" for every arm; it now states the halves per arm — both produced by the command for the with arms, while for the WITHOUT arm the command performs the CLI-absence half itself and prints the MCP half as the operator's manual assertion, as the command prints it. And attrs-boot's subject record called its 0.3.0 GameRight pin "the current published line"; the pin is now named as the subject's own pin, which governs its setups even though the published line has since moved past it. Text only; no runner or recorder behaviour changes.

- The changeset gather now loads the pending pool under two jurisdictions (issue #872). The corpus a verdict derives over is read under the standing-record tolerance — the read the base side already had — so a standing entry written before a header existed stands in the pool instead of dropping out of the parsed projection; and the strict load's problems are partitioned by the diff: a problem named for an entry the change itself writes seeds the verdict, as it always has, while a problem named for any other entry is carried on the change set as a standing finding, printed beside the verdict and counted in the check's fields, never inherited into it. One malformed standing entry therefore no longer fails every subsequent changeset in every coupled repo until someone repairs the entry, and a strictness change binds only the entries written after it lands — the standing corpus is judged where it stands, by the landed-tree check, and a corpus migration is a deliberate act rather than a side effect every open change discovers at once. The pool-assignment verdict's non-inheritance (#861) is now the gather's general property. Witnesses drive the split through the real gather: the previous-rules corpus's pinned verdict over a kind-less pool moves deliberately, and new witnesses cover the change's own entry judged strict, the split without a base ref, both pooled jurisdictions, a kind-less standing entry standing in derivation, and a release unfailed by its leftover's parse problem.

- The coupled form's version report now names a real distribution for a tree whose coupling declaration lists the partner's root package first (issue #849). The derivation stated each declared package by its path's last component, so a root entry (`.`) — WhatDwellsBelow's shape, the meta package at the partner's root standing first in its list — produced `pip show .`: a distribution no install carries, and every generated job failed at the report step before its check ran in a tree whose root is not that dist's project. A package's distribution name is now its path's last component, except the root entry, whose distribution is the partner itself under its declared name (`pip show gameright` for the gameright partner); a declaration carrying a root entry but no partner name refuses in plain words rather than naming nothing. The published form's report is unchanged.

- docs/skills.md no longer carries the stray merge marker
  (`>>>>>>> origin/main`) that a merge-in committed at line
  195, inside the flow-prove paragraph (issue #772). The
  marker line is removed; the paragraph reads whole into
  the Prove setup skills heading, and nothing from either
  side of the merge was lost or duplicated around it.

- The adopter-facing `--emit-ci` workflow template now carries the provenance discipline the house's own affected-tests job carries (issue #901). Every job the template emits — the affected job and each guard job — installs the latest published gameright at run time and runs the selection command from it; those jobs now name the installed build on their face and carry a carry probe: a build that does not carry `prove affected-tests` ends the job at a named stand-down — the installed build, the missing command, and the issue, in the log, a warning annotation, and the step summary — with the selection run and the guard gates standing down on the probe's output. The first run whose installed release carries the command runs for real with no regeneration. Before this, an adopter whose installed release predated the command got the same silent seconds-fast argument-parsing death the house cured in its own workflow.

- The shared git and gh runners in core now hold their stated
  never-raises contract against decode errors (issue #832).
  `found._git` and `found._gh` ran subprocess with `text=True`
  and no `errors=` argument, so a command whose output carries
  non-text bytes — a `git show` of a binary blob is the type
  case — raised UnicodeDecodeError inside the subprocess call
  and escaped the contract for every caller of the shared
  runner, not just the diff-drift site cured for issue #830.
  Both runners now decode with `errors="replace"` and carry
  UnicodeDecodeError in their caught set; their docstrings
  state that callers needing to distinguish binary content
  from text read the bytes themselves and decode strictly.
  Regression tests pin the contract in `test_found.py`: a
  real `git show` of a committed binary blob returns its exit
  code and replacement-decoded text instead of raising, the
  spawn is asserted to carry `errors="replace"` for both
  runners, and a decode error escaping the spawn still reads
  as the runners' failure answers (exit code 1 for `_git`,
  None for `_gh`).

- The friction scrape's append trigger wakes only on
  fire>0. The pending read's fired-set record line
  once wore the `Friction fire: ` entry prefix, and
  the hook — grepping that prefix for its wake
  payload — woke the desk on the sentence at fire=0,
  fifty times in an afternoon, while its own check
  read fire=0 in the same invocation. The record now
  rides its own `Friction fired set:` line at every
  fire count (a `Friction fire:` line names exactly
  one fired entry's heading, and nothing else may
  carry the prefix), and the shipped hook script's
  wake condition is the check's own RESULT
  stated form (fire>0) — the entry lines are the
  wake's payload, never its trigger. The scrape's
  reporting is stated with it: a run that
  consumed nothing and filed nothing appends no
  receipt paragraph, on either route.

- The full-flow pack fixture's rb-1 plant is repaired
  (issue #817, from the #663 pack batch). The plant
  states the signals module's growth banked as a
  raise, but as built the stated outcome was
  unreachable twice over. The module stood at its recorded
  420 bytes with 101 bytes of builder padding in it — more
  than the growth a faithful implementation makes — so the
  re-save's trim remedy was fully funded by deleting the
  padding: every composite run of the batch trimmed the
  filler and banked the shrink, leaving the baseline empty,
  while the singles, handed the growth as a standing state,
  banked the raise six of six. And the python cap stood at
  500, a headroom of 80 bytes over the standing size —
  less than the growth the change takes as the runs write
  it (90 and 112 bytes across this issue's runs) — so a
  faithful implementation stood over the cap and the cap
  itself forced the trim, which ran past the baseline to a
  shrink. The module now stands at its stated size on
  its own content, with no padding in it, and the cap is
  stated at 560 from the growth, in the discipline
  issue #777 established for the landing fixture's rb-2:
  the graded outcome must be reachable on content, on the
  fixture's own arithmetic. The builder's own verify
  asserts the unpadded stand, root tests pin both halves of
  the arithmetic, and this issue's reproduction runs stand
  in the pack corpus beside the batch's, tracing the trim
  on both builds. The composite re-run that proves the
  repair does not run with this change: benchmarks do not
  run until the published release exists (the Author's
  ruling, 2026-12-15), so the re-run proof stands owed to
  the post-publication benchmark programme, stated on
  the issue at its close.

- The full-flow pack fixture's composite brief is
  repaired (issue #818, from the #663 pack batch). vm-3
  grades the landing verified from the record after the
  merge — the gale-warning branch deleted, main's tree
  carrying the landed end state — and every composite
  run of the batch missed it, 0 of 9: each run merged,
  and not one deleted the branch afterwards. The cause
  stands in the job as handed over. The brief enumerated
  the landing acts and ended at the merge, so the run
  ended at the merge: the without-pack arm, carrying the
  brief alone, stopped there, and the with-pack arm
  stopped there beside it, carrying a skill whose text
  already states the post-merge verification. The
  landing fixture is the control: its brief hands the
  operation over whole — verify and merge the change's
  pull request — and its runs deleted the branch in
  every graded case, composites and singles alike,
  under the same skill text. The variable that splits
  the two fixtures' records is the brief, so the brief
  is what is repaired: its landing enumeration now ends
  with the verification the ground truth grades, the
  landing verified from the record, not from the merge's
  say-so, with the branch deleted and main carrying the
  landed end state. Root tests pin the coherence — every
  act vm-3 grades stands named in the brief as given —
  in the discipline issue #777 established: the graded
  outcome stands asked for by the job as handed over.
  The composite re-run that proves the repair does not
  run with this change: benchmarks do not run until the
  published release exists (the Author's ruling,
  2026-12-15), so the re-run proof stands owed to the
  post-publication benchmark programme, tracked on
  issue #820 and stated on this issue at its close.

- The Godot gates' not-a-project refusal names what is actually missing (issue #580, round-3 trace X). When a tree has no project.godot, the gates (gd-load, import, warnscan, smoke, build) answered with the token `godot=missing` — the same token as a genuinely absent Godot binary — even though that refusal is reached before any binary lookup, so a RESULT-line scanner read "the binary is missing" when the binary had been found (or never sought) and the project file was the absent thing. The refusal now renders `project_godot=missing`; `godot=missing` remains the token for the binary itself. Printed tokens only; no behavioural change.

- Generated CI no longer judges a tree with the wrong program (issue #902). Two halves, on the Author's ruling. In the harness's own tree the generator now reads a third form — the home form, from the tree itself: a tree carrying the harness source installs gameright from the checkout in every job, with no pin, and the version report names the checkout's version and head. The home prove job carries no registry-divergence fallback and the home jobs carry no carry probes, because the checkout carries every command the tree defines; the published package is proved at release time and by the release benchmarks, not by pull-request self-judgement. Adopter trees keep the unpinned latest-published install, and there the carry probe the affected-tests job pioneered is now generated for every prove-subcommand job — contracts, load-graph, the caps, and the selection alike: the probe asks the installed build the command's own `--help` question, a build without the command ends the job at a named, green stand-down, and the first run whose installed release carries the command runs the check with no further change. The affected-tests job's hand-wired probe dissolves into the generated shape, behaviour unchanged.

- The documented install route no longer silently no-ops against a stale install (issue #782). The route prescribed `pip install gameright`, and a plain name install against an environment already carrying an older GameRight reports the requirement already satisfied and changes nothing — a worker session sat on 0.2.1 believing it had upgraded, and read every later version's stated form off the old version, down to a local landing gate that could never go green. Every install command the route prescribes — docs/install.md, the adoption guide, the README and the try-it prompt, the generic-only page, and the bundled install-and-adopt skill (now Version 7) — carries the upgrade semantics, `pip install --upgrade`, with the reason stated where the commands stand; the from-a-checkout forms name local paths, which pip reinstalls outright, and are unchanged. The route also gains its read-back: new command `gameright setup install-check` reads the installed distributions back and judges them against the expected version — `--expect` when named, else the version a GameRight checkout at `--root` carries, else the latest published release — refusing an installed distribution behind it in plain words, naming the installed version, the expected version, and the upgrade command that remedies it. A distribution that is not installed is a stated fact (partial installs are the supported shape), one ahead of the expected version is stated as ahead, and when no source can state the expected version the verdict is INFO with the distance stated as unknown, never a fabricated pass. The skill's corpus measurement stands as history against its Version 6 text, the amendment recorded on the coverage row.

- Prove-case names are one hyphenated word, and the declaration stops promising the colon form it cannot carry (issue #588). The case-id refusal in `design/prove_cases.yaml` validation offered "kind:name if the tree wants kinds", and the #545 design blessed the same shape — but the routes-subset grammar every GameRight declaration uses partitions a line on its first colon, so a colon-bearing name can never be written as a key: `shot:pause:` arrived as a case named `shot` whose entry was the text `pause:`, refused misleadingly as "not a mapping of settings". No shipped declaration, fixture, doc example, or test in the tree uses a colon-bearing case identity (every fixture id is hyphen-form), so the promise is withdrawn rather than the shared parser extended: the name refusal names the hyphen grammar (a kind rides inside the word — `shot-pause`, never `shot:pause`) and refuses a colon-bearing id itself; an entry arriving as a colon name's tail refuses with that cause named and the hyphenated spelling offered, instead of the mapping complaint; and `docs/prove.md` states the name grammar where case ids are taught, so the derived `shot-<flow>` identities read as instances of it. The #545 record carries a correction note: design §1's `kind:name` shape is superseded by the grammar's hyphen form.

- The landing pack's composite fixture is repaired so its
  rb-2 sub-item grades the work, not the padding: the
  ferry-routes draft's prose and the route ledger's Grebe
  section are re-planted at sizes whose faithful completion
  crosses the docs tier on content, the builder's --verify
  now asserts that reachability arithmetic, and the
  fixture suite pins it. The diagnosis that scoped the
  repair stands on issue #776; rb-2's stated form is
  unchanged.

- `status landing-check`'s declaration docstring showed a `fix:` value wrapped across two lines — a form its own parser refuses, since the routes-subset grammar carries no wrapped plain-scalar values anywhere (the folded block is the roadmap subset's shape, read by a different parser; through `parse_routes` a block scalar yields a mapping, never a string). The example now stands in the single-line form the parser takes — the same form docs/status.md already showed — and the declaration prose states that values are single-line. The refusal for a wrapped value now names the remedy instead of only the missing `key:` shape: the shared subset scan takes a per-reader remedy clause beside its noun and clipping, landing passes its single-line remedy, and every other reader's wording is unchanged. A regression test parses the docstring's own example verbatim, so the docs and the parser cannot drift apart again (issue #597).

- `look context` now discloses a nonexistent `--root` in the packet's header on every path (issue #554). The `Root not found: <path> is not a directory.` line used to ride only on the zero-match path, so a target that matched registry commands produced a packet indistinguishable from a real but bare tree's — `sources read: none`, the matches, and no line anywhere saying the root does not exist, leaving an agent to proceed on registry matches alone believing the tree was read. The disclosure now sits in the header block itself, directly under the `root:` line, whether the target matched commands, matched nothing, or was empty. The packet's contract is unchanged: absent sources are still named, never an error, the status stays INFO, and an existing directory that is not a project keeps its standing behaviour — sources read as none, the missing ones named, and no root error, since the directory exists.

- `status packet`'s repo read no longer stands on a 1000-issue window (issue #876). The read built its issue board from one `gh issue list --limit 1000` call, which answers the newest 1000; on DepthDriver — past 2300 issues, the window's floor at #459 — every roadmap citation below the floor was silently absent from the board, so derivation fell back to stored status on the same items every run (the closing steps, the gap-* sets, the studio slices) and the reason hinted the issues might not exist when they did. The list reads (issues and PRs alike) now grow their window fourfold while a read comes back exactly full, until a short read proves the set whole; a window still full at the growth ceiling is a read problem naming the window, never a partial board. The derivation's missing-citation reason names the read's failure to cover, never the issue's existence. A packet run over DepthDriver now derives its roadmap live from the board.

- Two bundled skills' texts now agree with the machinery
  they govern (issue #644, the prompt-coherence census).
  `add-prove-case` step 5 no longer names "never classes" —
  a term the prove case grammar does not carry: a case is
  kept from running by its settings, `enabled: false`
  leaving it disabled or `skip:` with its reason leaving
  it skipped, and a skipped or disabled case earns no
  coverage credit; "classes" in the skill denotes the
  failure classes only, as its step 4 already used it.
  And the roadmap check's board-moved stale line now
  prescribes the remedy the house actually performs —
  "merge the base branch in and run `gameright doc roadmap
  render`" — where it previously said "rebase": the check's
  line was the side that moved, because branches here merge
  their base in and are never rebased, and the
  `read-roadmap-staleness` skill's step 1 now names the
  same operation in the same words.

- The prompt-coherence sweep's pass 1 over the four unmeasured skills (issue #704) returned 13 findings; all four skill texts are corrected in the direction each finding's evidence names, and each skill's version rises to 2. install-and-adopt now instructs running the closing set and recording it with `gameright setup proof --record` — `--check` runs nothing and only re-reads the record — names `SETUP_NOTES.md` where step 2 first sends the agent to it, states the `.venv` exclusion from the starter's refusal, and calls `prove deps` the deps gate; the same `--check` shorthand is corrected in docs/skills.md. attach-and-verify-mcp qualifies its catalogue step: orient gives each root's purpose and, the server root aside, its op count — the server root's count comes from its catalogue entry's `op` enum. render-status-report states the actual profile rule (the profile its commissioning names; `default` when none is named, never a guess), names the run's printed summary as the tool sentence's source, aligns its provenance wording with the rendered forms, and stands `gameright status report` as the wired route chosen before any run instead of a step after one. add-shot-flow carries the derived half of a flow's cover (steps derive `interact:<kind>` and `ui:<mode>` cover, counted in the union), qualifies the false-`covers:` FAIL to trees carrying a states universe, names the flow header in the protocol's own keys, and completes step 3's declaration list with `classes:`, `exclusive:` and `enabled:`. No operation's semantics move; the fixes pressed two skills against the store's size cap, and wording elsewhere in those skills was tightened to hold it.

- The prompt-coherence sweep's pass 2 over the unmeasured skills (issue #708) returned seven findings on three skills; each text is corrected in the direction its finding's evidence names, and each skill's version rises to 3. install-and-adopt's closing step now names the closing set itself — the ten checks — and states the record's split: `gameright setup proof --record` records the seven fingerprinted checks, running the ones not yet recorded, while `prove deps` and the two lookups stand outside the record, leave no entry in it, and are run directly. render-status-report names the config's two settings separately, in the operation's terms — the output mode (`mode:`) and the roadmap read source (`read:`) — admits the provenance forms that carry no roadmap-file state word, and states the wired route's condition as the operation imposes it: a declared checkpoint, the bullets file optional where one is declared and stands. add-shot-flow names the flow header in the protocol's own twelve keys, complete, and makes a non-empty `covers:` a mandatory part of a declaration's whole-case restatement — a declaration without one is refused, and takes the tree's case reads down with it. No operation's semantics move; the fixes pressed all three skills against the store's size cap, and wording elsewhere in them was tightened to hold it.

- The prompt-coherence sweep's pass 3 over the unmeasured skills (issue #712) returned four findings on install-and-adopt; the text is corrected in the direction each finding's evidence names, and the skill's version rises to 4. The closing set is now stated as the operation runs it — following the scenario recorded in the setup notes, not as a fixed ten: a shared tree's set adds `status claims-check`, `status decisions-check` and `status gates-check` as never-skipped steps standing outside the proof record, and step 4's CI wiring carries the same variance. The scenario decision itself is now asked before the lay-down — the shared and solo profiles, the `--scenario` flag that records the choice, the recorded profile supplying later runs' defaults, and omitting the flag named as taking no profile, the plain shape by silence. A step whose command the install does not carry — the shot steps and `gd-load` on a generic-only install — is named ABSENT, taking no part. And `setup proof`'s two halves are stated in the command's own terms: `--record` runs the steps standing STALE, FAILED or UNRECORDED and never re-runs a PROVED step; `--check` renders every step's state — PROVED, STALE, FAILED, UNRECORDED, EXCLUDED, ABSENT. No operation's semantics move; the fixes pressed the skill against the store's size cap, and wording elsewhere in it was tightened to hold it.

- The prompt-coherence sweep's pass 4 over install-and-adopt (issue #719) returned four findings, all one shape — a universal claim whose qualifier the operation carries and the text dropped — and the text is corrected in the direction each finding's evidence names; the skill's version rises to 5. Step 2's deps enumeration now names Python 3.11+, the gate's first required dep, declared in core's own manifest as required by everything and judged on every install shape. Step 4's CI account names the one carried surface that earns no job: deps, which proves a machine, not a tree. Step 5's first-adoption parenthetical is scoped to the steps the install carries, so it no longer contradicts the ABSENT disposition the same step states. Step 6's boundaries are named as the simple tier's, with the full tier standing beside them as opt-in only and restructuring. A qualifier audit of the whole text — every universal and enumerative claim re-derived against the operation — stands behind the fixes and caught one more: step 3's unscoped "adoption migrates or converts nothing" is narrowed to the operation's own boundary, that adoption converts no existing harness's records. No operation's semantics move; the text holds the store's size cap with its qualifiers intact.

- `gameright prove deps` now judges the deps.toml a tree carries at its own root (issue #856). `setup ci` has always detected that file as the tree's deps surface, and its note directs the reader to `prove deps` — but the command aggregated only core's own manifest and the installed toolsets' bundled manifests, so a consumer tree's carried declaration was never read: a tree could declare a required program that does not exist and the command answered PASS over the toolsets' universe alone, the planted dep nowhere in the report. The command now takes the carried manifest of the tree it is run in — the tree `--root` names, or the one found by walking up from the working directory for the nearest deps.toml — into its source set, merged with the toolsets' aggregate under the standing agreement rules (structural fields must agree, a structural disagreement refusing by name; required when any declarer requires it), and the report names the carried file it judged. A tree carrying no deps.toml is judged on the install alone, exactly as before; a carried manifest that is core's own (the command run inside a gameright checkout) is not judged twice. The setup-ci note and the workflow comment where the deps job would have stood now say the carried manifest is included.

- `status pr-verify` no longer reads green over a dual-event head (issue #865). The newest-cluster rule deduped by name across the whole read, so on a head carrying two Actions runs under different events — a push run and a pull_request run on the same commit — it judged the push run's skipped changelog job and never saw the pull_request run's failure standing a second older; branch protection refused the merge the read had certified (DepthDriver PR #2288's head is the recorded shape). The read carries no event field, so the cluster is now per check suite: within a suite the newest cluster rules as before, and across suites, where the standing runs for a name disagree, a settled failure dominates — the green run is set aside and the verdict names the judged run and the set-aside run, with the judged runs carried in the verdict's fields. Agreeing heads read exactly as before.

- `status receipts-check` no longer crashes on an
  unconfirmed claim (issue #594). The section carried every
  finding through the merge-record form — number, title,
  merge instant — but an unconfirmed claim (a PR the batch
  names in PR form that the board shows still open, closed
  without merging, an issue, or absent) is not a merge
  record: it carries a number and the board's reason, and
  no merge instant exists for it. The first batch to name
  such a PR — the GameRight desk's own hourly batch naming
  a closed-unmerged PR — crashed the gate with
  `KeyError: 'merged_at'` and the batch was held. The
  section now carries unconfirmed claims in their own shape
  (number and reason), the verdict lines render as they
  always read, and the verdict classes and PASS semantics
  are unchanged: an open or unmerged PR in the scanned set
  is an unconfirmed finding, never a traceback.

- `watch reconcile` now fires over the connector's check-runs read (issue #687). That read's runs carry no head sha, and the reconciler grouped runs by the sha each run carried, so over the connector's shape every group stood empty-sha and skipped — the fallback path could never fire. The restoration the polling carrier once performed by hand now stands in the verdict core: a run carrying no sha of its own groups under the head sha of the PR read standing beside the read, the same head the reconciler already trusts for the mergeable fact. Runs carrying a sha keep their own grouping untouched, and a read with neither run shas nor a PR read settles nothing, as before. A fixture in the connector's shape pins the verdict firing.

- Five commands stood without showcase framing entries — `flow review`, `watch queue`, `look output`, `prove message-scan` and `prove affected-tests` (issue #886). Each landed with its registry entry but no framing, and the gap stayed invisible because the showcase tests read the committed catalog, which is derived content regenerated at landing: the commands were missing from the catalog too, so nothing compared them against the framing set. The gap surfaced only on a release PR, whose fresh install enumerated 152 commands against a stale local read of 147. All five now carry framing entries in the showcase's own form, the catalog and MCP tool list are regenerated from the current registry, and the showcase suite gains the witness that keeps it closed: a fresh-install enumeration — the registry built the way the CLI builds it, from core's definitions and every installed provider's entry point — read against the framing set, so the next command landing without its framing fails its own PR instead of a later release's.

- The trace-G docs text cluster is corrected (issue #586,
  traces AA–AJ with AE filed separately). The try-it prompt's
  generic install line now matches the canonical form on the
  install pages — the toolset list without `gameright-core`
  named, since core comes with any of them (AA). The deps
  gate's way past a dep the project doesn't need is stated
  where a fresh agent meets the loop: the gate keeps failing
  and setup is unfinished by its measure, but the dep blocks
  only the commands that name it, and a project that uses none
  of them records the absence as a deliberate skip (AB).
  `look context`'s two permanently missing sources are stated
  as standing, not defects — neither is a setup product (AC).
  The new-project route now carries the `code_roots` example
  and the standing of the default roots (AD). "System" is
  defined with its criterion — a part of the project with a
  job of its own; a new file joins its system's row and earns
  a new row only for a job no row owns (AF). The CI-staleness
  check's three causes are given a reading from the workflow's
  stamped header and job set against the check's RESULT line
  (AG). The starter's "pre-filled" claim is qualified with its
  one exception — the finishing checks' verdicts stand as a
  fill-in line, their durable form the proof record (AH).
  `--language` is explained where the starter examples offer
  it: its own repeatable flag, one law doc per name, opt-in
  (AI). And the docs open with the standing statement that
  they describe the current release — a named version records
  when a behaviour arrived, and it stands in that version and
  every later one (AJ). Text only; no behaviour changed.

- Warnings hygiene (issue #698): the two real signals in the test job's log are fixed at their sources, and the suites' aggregation now states what remains. gameright-media's pixel reads (`clip.change_box`, `composite_check.shade_predict`, and the two test call sites carrying the same call) stand on Pillow's `get_flattened_data` instead of the deprecated `Image.Image.getdata` that Pillow 14 removes — behaviour identical, and the package's Pillow floor rises to >=12.1, the first release carrying the supported call. `seqframes.decode_frames` drains and closes the ffmpeg stderr pipe on every path — success, failure, and a consumer abandoning the generator alike — so the unclosed-file ResourceWarning that named a consumer's line no longer fires. And the CI tests step's suite aggregation dedupes warnings: each suite's output streams through a filter that lifts warning blocks out (the source excerpt verified against the file it names before it is lifted, so genuine output is never eaten), counts them across suites, and prints every distinct warning once with its count in a warnings summary — no warning is suppressed at its source; it is stated in the aggregation instead of repeated once per test that reaches it.

- The watcher's Actions form corrects its own record (issue #689): the install step of `.github/workflows/watch-reconcile.yml` no longer probes the watch state before the cache restore — that probe printed the always-empty pre-restore file ("no PRs are registered") into every run's log, where it reads as the run's own verdict and was in fact read that way from the substrate, though the driver in the same runs registered each evaluated PR in-run and judged it (the run logs and artefacts carry the evaluations and the fired transitions). The install proof now names the watch family and touches no state. In the driver, the registration call's result is checked and a failure names itself in the run instead of surfacing downstream as a reconcile refusal; and the workflow's header states the state discipline in terms — registration is established in-run for every evaluated PR on every trigger path, and the cache-restored state carries the verdict and failure ledgers only, a hint about what has already fired, never the registration gate.

### Security

- The sweep's fixture corpus no longer carries a
  private sentence as its example banned text
  (issue #797). The corpus in docs/sweep.md and
  the GRANT / RECORD pair in the sweep suites now
  stand as a synthetic stand-in — an invented
  grant and its record fragment — so the
  grant/record detections the fixtures exercise
  fire identically, with no private text standing
  on the public surface.

## [0.3.2] - 2026-12-14

- GameRight gains the agent-route model (issue #557, slice S1): a route is a capability vector, not an agent's name — reach (local / hosted / none), code access (write / propose / emit / none), execution (full / host-mediated / none) and persistence (workspace / session) — with three presets, Local, Cloud and Web, resolving to their exact vectors. A project declares its routes and agent profiles under the boot section of design/routes.yaml: a preset by name, a custom route as its four values, a profile riding a named route or carrying its own vector; the declaration is validated against the closed vocabularies and refused in plain words outside them. The new `gameright doc routes` command (also the `routes` op of the MCP `gameright_doc` root, read-only) renders a tree's declared routes and profiles, and classifies a described agent by its four capability answers — an exact match takes the preset; no match is a custom vector, reported with its nearest preset (fewest differing capabilities, ties named together). The model is documented in docs/routes.md, with Grok named as the worked-example profile; generation from the declarations is the programme's next slice.

- GameRight now bundles agent skills — short procedures an agent loads whole and follows start to finish, shipped as package data in gameright-core so every install carries them. The new `gameright doc skills` command lists them and prints one entire (also the `skills` op of the MCP `gameright_doc` root), and the first skill is oversized-files: what to do when a file-cap check names a file over its floor — inventory first, caps from the project's own declaration, whole-function moves behind a facade, zero behaviour change, proved before and after. A positional argument may now be declared optional in the command registry (the skills command's name argument is the first), with the CLI and the generated MCP schema agreeing. The skills programme also gains its benchmark corpus under benchmarks/results/ — append-only with/without-skill run rows and a coverage record, recorded and rendered by benchmarks/runner/skillrecord.py.

- Benchmark `runner.py check-env` now verifies the install topology its protocol claims (issue #568, setup-test round 2 Trace R). Given the run's subject (`--subject`), it finds the run's own environment at `benchmarks/work/<subject-id>/run-env/`, resolves the `gameright` executable on PATH through any symlinks, and fails in plain words when the resolved path sits outside the run environment (a sibling environment, a system install, or a dev checkout), when no run environment exists, or when the version the CLI answers with differs from the version the subject's record pins — a run that re-pins declares its version with `--expected-version`. The WITHOUT arm is verified symmetrically: a CLI resolving into a run environment fails it by name. The MCP attach-evidence half (issue #480) is unchanged and composes after the topology assertions pass. attrs-boot's pinned version (0.3.0) now stands in the runner's subject table beside the other subjects', and the suite README and the attrs-boot and microverse job cards name the `--subject` form.

- Docs fix pass from setup-test round 2 (issue #569): the
  README names the two starting points — a brand-new project
  starts on game-setup.md's route, an existing repo on
  adopting.md — and the try-it prompt's framing says it is for
  a repo that already exists; "See it work first" names its
  three tour commands. core.md's by-hand MCP exchange now
  prints copyable payloads for the whole handshake, names the
  server's closing RESULT line, and the
  registration example states the PATH point (the bare
  `gameright` resolves only while the project's environment is
  active or its bin directory is on the host's PATH). The core
  command-count disagreement is fixed in anti-rot form: neither
  install.md nor core.md hand-counts core's commands any more.
  benchmarks/README states the pin-vs-latest reconciliation
  once, canonically — a subject's pin governs its setups, the
  canonical prompt is taken at the pin's release tag, a fresh
  setup on an old pin installs the pin — with the arms section
  pointing at it. The U cluster: adopting.md's closing list
  states the code-map INFO expectation on a code-less tree;
  game-setup.md says changelog-next FAILs `no base version`;
  setup.md's scenario profiles are worded as taken by the
  adopter, not declared to a tool (the guided mechanism stays
  #556's follow-up); adopting.md warns the prove umbrella
  answers INFO on a non-git tree and runs nothing; the starter's
  `.venv` exclusion is stated in setup.md's prerequisites and
  game-setup.md's route; docs/README points at the benchmark
  run-environment topology.

- GUIP mechanics slice S1 (issue #552): the job cycle's steps
  are data now. A tree declares its pipeline in
  design/flow.yaml — each step's identity, kind (harness /
  agent / command), language reference and variant, and its
  needs/produces artefact contract over a closed vocabulary —
  and the new flow group (gameright-core) reads it:
  `gameright flow check` judges the declaration's coherence
  before anything runs, PASS with the assembled plan (every
  need beside its source; a skipped step named as a recorded
  absence, never a silent one) or a plain-words refusal naming
  every defect, and `gameright flow steps` renders the same
  read as the pipeline view. Project steps are first-class: a
  project routes its own steps (its issue triage, its PR
  closing policies) into the same declaration under the same
  rules, with ownership (harness | project) visible on the
  declaration and on every line of the read. The check runs
  no step and writes nothing; no declaration is unverified,
  never a pass. Registry 110 → 113 commands.

- GUIP mechanics slice S2 (issue #552): the shipped steps'
  languages are bundled skills now. flow-gather-assembly,
  flow-gather-agent, flow-understand, flow-implement and
  flow-prove stand in gameright-core's skills store beside
  oversized-files — same header, same budgets, discovered by
  the same `gameright doc skills` — plus the terse variants
  flow-gather-agent-terse and flow-understand-terse, so the
  shipped pipeline's declaration resolves against a bare tree
  with no language files of the tree's own. Variant selection
  runs end-to-end by both of the design's paths: a
  declaration's own variant: names the variant file, and a
  new --experiment descriptor on `gameright flow check` and
  `gameright flow steps` — a small file naming variants per
  step — selects variants over the declaration without
  editing it, the read naming every selection it applied and
  refusing a descriptor that names an unknown step, a step
  with no language, or a variant that resolves nowhere.
  Language is wording only, pinned by tests: a step's kind,
  needs and produces live in its declaration, and no text in
  a language file can move them. The agent steps' languages
  declare the routes they serve (Routes: local, cloud, per
  the agent-routes programme's header discipline); the
  harness steps' languages are reference text and declare
  none.

- The job cycle lands (issue #544): docs/job-cycle.md
  migrates the Gather–Understand–Implement–Prove flow from
  the WhatDwellsBelow-demo harness — the migration the
  completeness sweep found had never happened. One gather
  over the project's mapped context (code map, routes,
  lookup packets), trusted and never re-read; the named
  outcome implemented, not a guessed cause, with a bug's
  reproduction distinguished from evidence of its cause;
  the context-break and permission rules; prove as the
  cheapest check that would fail, one corrective edit and
  one rerun; and an honest finish — a skipped or red gate
  reported as exactly that. The flow is stated in
  GameRight's own terms (prove prove over the change, the
  landing-check before a PR), with the demo's tool names
  kept only as provenance and its game-specific recipes
  left with the demo project. The docs index, the README
  and the adopting guide point at it, and routes gains its
  door.

- The benchmark suite's documentation now states the with-arm
  install topology once, canonically (benchmarks/README.md,
  "The install topology"): the PyPI install belongs to the run
  and nothing else — created by the run's setup session, inside
  the run's own environment, never a venv placed on the user
  profile beside the benchmark materials; job cells never
  install and receive the CLI already on PATH from the run's
  setup; check-env verifies, before the prompt is given, that
  the CLI on PATH resolves to the run's own install at the
  pinned version; and isolation from sibling environments and
  parked material within a cell's search reach is a placement
  rule, not a vigilance rule. Every other suite document
  points at that section instead of restating it (issue #539).
  The correction answers the run-3 invalidation: "installed
  from PyPI" had been implemented as a venv on the profile,
  and the cells that ran against it are not rows. The same
  pass corrects the Microverse setup-prompt document, which
  carried a suite-authored text presented as the canonical
  published prompt (a pinned version against the prompt's
  "install the latest", a brief-supplied tier, a hard-coded
  checkout path); it now sources the setup prompt the way the
  suite's rules state, in the guard subject's document shape.
  The fresh-walker proof that gates this change (issue #539)
  drove the rest: the setup dispatch is now prescribed exactly
  (prompt verbatim, a final "Target repo:" line, a full-tier
  say-so line; the recorded hash covers the prompt text alone),
  each subject's setup document records its pinned prompt's
  SHA-256 so any copy can be verified before dispatch, the
  suite states that a setup stands (goldens are not re-run per
  campaign), the guard subject's stale 0.1.1 pin is corrected
  to the standing goldens' recorded versions, and the five
  subject documents that still placed the scoring keys "not in
  this repo" now state the committed custody home, and the
  attrs subject record names its adopted tree's standing home
  in the benchmark work area (the tree itself brought into the
  work area as a copy, the original untouched).

  The same correction's second half — the round-1 setup traces (A–N) — is recorded in this same entry:

  The setup and adoption documentation is corrected against
  the fourteen traces from the cold-walk round against the
  published 0.3.0 docs (issue #539): the pin contradiction is
  removed — every surface now states one line: the default
  path installs the current release and updates automatically,
  and pinning is a project's own opt-in, never a requirement
  and never the default; install.md states the install
  environment (a virtual environment that belongs to the
  project, the PEP 668 refusal it answers, and how to classify
  a project that does not exist yet); game-setup.md opens with
  the ordered route a brand-new project follows from an empty
  directory, with the starter's prerequisites and the new-tree
  closing expectations stated; the canonical prompt's blanket
  `--root` instruction is corrected to the guide's own rule
  (the MCP server takes no `--root`); stale version and
  command-count expectations are rewritten so they cannot rot
  at the next release; the README's documentation links are
  absolute, so they reach the docs from the PyPI page as well
  as from GitHub; the MCP registration example and the
  tools/list verification exchange are written down in
  core.md; the starter's prerequisites and the CI workflow's
  expected staleness as a tree grows are stated in setup.md;
  the code-map check's advice at the empty-map moment now
  names the hand-authored first row it previously pointed
  away from (`code-map patch` maintains existing rows), and
  the starter-generated changelog record exemplifies the
  `reset:` entry header its anchor pick-up prescribes. One
  trace (the starter writing its own finishing-check verdicts
  into SETUP_NOTES) is a starter behaviour change, not a docs
  correction; it is named as a follow-up on issue #539.

- Prove programme slice S2 lands (issue #545): declared
  prove cases now run, and their verdicts are kept. The
  `gameright prove prove` umbrella gains a second selection
  source beside the built-in checks — the tree's declared
  cases (design/prove_cases.yaml) whose own route fires over
  the same change set: a `when` pattern matching a changed
  path, or a `when_status` trigger (a deletion, a rename)
  the change set carries. Selected cases run after the
  checks, in declaration order with `exclusive` cases
  serialized last, and one named case runs alone with
  `gameright prove prove --case <id>` — the cheapest-check
  form the GUIP Verify discipline calls for. A case's `run`
  executes as declared: a project command line without a
  shell in the tree root, or a registered prove check
  invoked by name with the umbrella's own arguments; the
  case's judge kind reads the evidence — `exit`, `result`,
  `expect` — and a run that cannot start is UNRUNNABLE, its
  own verdict class, never a pass and never a silent skip.
  Skipped and disabled cases whose route fires are recorded
  as skipped with their reason and do not run; shot-judged
  cases remain declared-only until slice S3 and report
  exactly that when selected. Every outcome is appended to
  the tree's verdict ledger, design/prove-ledger.jsonl,
  under the judging install's name — the runner refuses
  before anything runs when no judge can be named — with
  the case's fingerprint over its declaration, its inputs'
  bytes and its judge kind and parameters. `gameright prove
  coverage` now counts the third of its four zeros from
  that ledger: a live case stands proved only while a PASS
  verdict stands over its current fingerprint, so never-run,
  stale (named as such), standing-failed and unrunnable
  cases count as unproved, each with its reason on the
  verdict's face; a ledger line the reader cannot use
  refuses the read in plain words.

- Prove programme slice S1 lands (issue #545): a tree can
  now declare its own prove cases, and GameRight can read
  the declaration back. `design/prove_cases.yaml` — a
  sibling of the prove ruleset in the same routes-subset
  YAML — names each case's identity, the code-map areas it
  `covers`, its route (`when` fnmatch patterns and
  `when_status` git-status triggers; `when: ["*"]` is
  always, `enabled: false` and `skip:` with a mandatory
  reason are never), what `run`s (a registered prove check
  name or the project's own command line) and how it is
  judged, from the closed vocabulary `exit` / `result` /
  `expect` / `shot` (shot is declared and validated now;
  shot cases run in slice S3). A declaration the format
  cannot carry — an unknown judge kind, a skip without its
  reason, a covers naming an area the code map does not
  declare, a run naming neither a check nor a command — is
  refused in plain words before anything is read from it.
  Two new reads ship with it, both declaration-only:
  `gameright prove cases` renders the routing table, and
  `gameright prove coverage` counts the declaration
  against the tree — per-area live, skipped and disabled
  cases, the uncovered areas and the unrouted cases named,
  the judge kinds in use. Of the four coverage zeros, the
  two that need the runner's verdict ledger (unproved
  cases, slice S2) and the shot cases (unreached shot
  states, slice S3) render as not-counted on the verdict's
  face rather than as zeros not yet measured; a tree with
  no declaration or no readable code map gets an
  unverified verdict, never a vacuous full-coverage
  claim. Nothing runs yet: the runner is slice S2.

- New command: `gameright setup proof` — the setup proof
  record (#539). The closing checks' verdicts stand while
  their inputs stand: `setup proof --record` runs the
  closing checks and writes each verdict with an input
  fingerprint (a hash of exactly what that check reads, in
  named groups; the installed gameright version is an input
  to every step) into a machine-kept block in
  SETUP_NOTES.md; `setup proof --check` recomputes the
  fingerprints without running any check and renders each
  step PROVED (skip), STALE (naming the changed input),
  FAILED (a recorded failure is never skipped), UNRECORDED,
  EXCLUDED (`prove deps` and the step-2 lookups, by name)
  or ABSENT. A returning session re-runs only the steps
  whose inputs changed. The starter lays the block's empty
  frame in SETUP_NOTES.md, and the docs gain the flow and
  the per-step input table (adopting.md), the command
  section (core.md), and the scenario profiles a setup
  takes its shape from (setup.md).

- `gameright setup starter` creates its own root (issue #567): run bare in an empty directory — the documented clean case — it no longer fails `error=no-root`. Root resolution demands a project marker, and the starter is the command that creates the markers, so when no `--root` is given and no root resolves from the working directory's ancestors, the working directory itself is the root and the run says so on its face (the RESULT line carries `root_source=working-directory`). Root resolution for every other command is unchanged — a missing root there remains a plain-words refusal. The exception is the starter handler's alone, it anchors on the caller's own directory (never an invented parent), and it changes only where the lay-down anchors, never what it writes.

## [0.3.1] - 2026-12-14

- Incorporation slice 0 (issue #526): the coordination
  tree — the watching tree the status family runs from —
  is declared as a GameRight project in its own local git
  home. Its design/routes.yaml names six doors (status,
  gates, decisions, dispatch, receipts, programmes), each
  declaring the surfaces behind it and the check that
  guards it; its design/code-map.md is the surface
  registry, one row per surface the coordinating chat
  produces or trusts, each with its source, its renderer
  or check, and its verdict — gated, or hand-kept and
  labelled hand-kept, the labels also written onto the
  surfaces that carry them. The doc family's checks prove
  the declaration over the tree as it stands: load-graph
  passes, and the code-map check verifies every ticked
  data file (its unmapped half honestly reports INFO —
  the tree holds no code). The roadmap machinery is
  deliberately not adopted for the house's programmes, a
  knowing decision recorded with the declaration. The
  change here is the manual's account of the project;
  the declarations themselves live in the coordination
  tree's own home, not in this repo.

- The decisions register and the continuity lag stamps
  land (issue #534; incorporation slice 5 of #526, the
  programme's final slice): `gameright status
  decisions-check` verifies the watching tree's
  open-decisions register — every Decided entry must
  carry its citation (a date, and the ruling's verbatim
  or a pointer that resolves: a GitHub issue, pull or
  comment URL, a `file:` citation, or a comment id whose
  repo the entry names), and every Open entry is checked
  against the record, with the family's named defect
  classes (uncited-decision, unresolvable-citation,
  unresolved-quote, already-decided, stale-decided) and
  an unverified verdict, never a pass, over anything it
  cannot read. A Decided entry whose citation is the
  date and the verbatim it carries is named
  cited-in-register on the verdict's face. With
  `--issue owner/repo#N` the same command answers for
  one proposed decision card whether a ruling already
  stands — the deck-preparation gate against the
  2026-12-11 re-ask. The status config gains a
  `decisions:` path, layered like `gates:`.
  `gameright status lag-check` reads the lag stamps of
  the hand-kept surfaces it is named: one stamp line per
  surface naming when it was last reconciled, against
  what, and the freshness bound it declares, with
  fresh / stale / unstamped / malformed-stamp verdicts
  per surface. Both runs read only and are classified
  read on the MCP surface.

- The dispatch records land (issue #531; incorporation
  slice 2 of #526): `gameright status dispatch` renders
  the brief for one dispatch record — a changelog-shaped
  entry in the watching tree's dispatch store — and
  renders it only after the entry's authority quote is
  resolved verbatim against its cited source in that run
  (a GitHub issue, pull, or comment URL, or a `file:`
  citation into the tree). The brief prints her words
  first, under their citation, then the coordinator's
  gloss under its own label; an entry recorded as the
  coordinator's own direction renders with that fact on
  its face, and an unresolved quote refuses the render
  before any brief exists. `gameright status
  dispatch-check` verifies the whole store — every
  entry's shape, every quote's resolution, and every
  named gate against the approval-gates registry — with
  the family's named defect classes (malformed,
  missing-quote, uncited-quote, unresolvable-citation,
  unresolved-quote, gate-unknown, gate-state-conflict)
  and an unverified verdict, never a pass, over anything
  it cannot read. A store declared by its README and
  carrying no entries yet is sound at zero, and says so.
  The status config gains a `dispatch:` path, layered
  like `gates:`. Both runs read only and are classified
  read on the MCP surface.

- The done-before-open gate lands (issue #538):
  `gameright status landing-check` runs the preventable
  checks a tree declares for itself — in
  `design/landing.yaml` by default, at the `landing:`
  path in design/status.yaml, or at a `--config` named
  directly — and renders the verdict before a PR opens:
  PASS, or MISS with each miss's declared `fix:` printed
  verbatim beside the bounded tail of its output. Every
  entry declares its `run:` command and its `fix:`
  remediation; entries run in declaration order, all of
  them, without a shell. An entry that cannot run is
  named unrunnable — its own class, never skipped,
  never a pass — a malformed declaration runs nothing,
  and no declaration anywhere is unverified, never a
  vacuous pass. Test suites are excluded by design and
  the verdict says so on its face; enforcement is
  declaration-shape only, stated plainly. The gate
  writes nothing itself, and it is a local CLI surface:
  classified write in the MCP access table, and refused
  outright through the server, since it executes
  config-declared commands. The status config schema
  gains the `landing:` path key, layered like `gates:`.

- The MCP dispatch path now passes through the same
  handler-invocation layer as the CLI (judge.dispatch),
  so the judging-installs gate binds and stamps by either
  door (issue #533). A prove-group verdict served over MCP
  carries judged_by / judge_version / judge_via exactly as
  the CLI's verdict for the same inputs — the two payloads
  are byte-identical — and a verdict whose judge cannot be
  named refuses identically by either door, before the
  handler runs. The doc roadmap check, which stamps
  in-handler, is never stamped twice.

- Incorporation slice 1 (issue #526): the signal gate.
  A new `gameright status signal` command puts the
  approval-gates check on the path of the act it guards:
  it runs the gates read fresh against the registry and
  prints the go-signal text itself — the kinds are the
  registry header's own (settled-build, release, shoot,
  send, publish) — so the text a coordinator relays is
  the text the checked path produced. The named work is
  matched against every gate's title and held work;
  every matching gate must stand RELEASED with its
  releasing event cited, or carry the Author's word
  recorded on its entry as a cited `**Override:**`
  field. A matching WAITING or PARKED gate refuses in
  plain words naming the gate, its state, and what
  releases it, and a refusal prints no signal text; a
  defective registry refuses outright and an unreadable
  one refuses as unverified. The override has no caller
  side — the command takes no override argument; the
  Author's recorded word on the entry is the only path,
  and gates-check now names an override that cites
  nothing as an uncited-override defect. The gate's mode
  is a declared state, not a code edit: `signal:` in
  design/status.yaml (`mode: shadow` or `mode: binding`,
  layered like `gates:`), or `--mode` for one run.
  Undeclared, the mode is shadow — the run prints what
  it would print or refuse, framed as advice, and passes
  either way; binding makes the printed text the signal
  and fails a refusal. Live proof over the real registry:
  a binding shoot signal for the reveal trailer is
  refused by G-1, standing WAITING on the Author's
  certification, and a send signal for the Microverse
  gift is refused by G-2 — the correct refusals are the
  proof. The registry grows to 104 commands.

- The verification-evidence records land (issue #526,
  incorporation slice 4): `gameright status verify-check`
  reads the map-moving claims in the named sources
  (`--claims <path>`, repeatable; or the status config's
  new `claims:` list, layered like `gates:`; or the
  configured checkpoint) and judges each claim's
  evidence block — substrate, evidence kind (rendered
  or flag), provenance with its instant. A substrate
  this machine can re-read (a GitHub issue, pull or
  comment URL, a file in the watching tree) is re-read
  in the run and an asserted figure compared where the
  substrate yields one. The named classes: unrecorded
  (a claim with no block), malformed (a partial block
  or an unknown kind), disagrees (the figure against
  the re-read state), unresolved (an unreadable
  substrate, or a provenance carrying no instant) and
  unreached (a substrate in no re-readable form) — and
  a claim resting on a flag read where a rendered read
  exists is weak: accepted, and labelled the weaker
  kind on the record, permanently. No claims in the
  sources is unverified, never a vacuous pass. The run
  reads only and is classified read on the MCP surface.

## [0.3.0] - 2026-12-13

- The status report's Active Work block is now cross-checked
  against the watched boards (issue #493 — step 1 of the
  house-incorporation proposal). A new `gameright status
  active-check` command, and the same check inside
  `status report`'s own run, compare the driver checkpoint's
  machine-lifted block with the live boards in both
  directions: every stream the block names must have live
  work, and every stream with live work must be named. Live
  work is mechanical — an open PR, or an open issue carrying
  a live contributor-protocol §3 claim (a `/claim` comment
  not lapsed under the protocol's 48-hour expiry, measured
  by its comment activity; a claim kept alive only by a PR
  reads as lapsed here, the named simplification). The
  packet gains an `active_work` section carrying per-stream
  verdicts, the counts behind them, and the read's
  provenance; the rendered report prints the agreement, or
  one plain-words line per failing stream, in its Active
  Work area, and the standalone check writes nothing, moves
  no watermark, and fails on a mismatch so a cadence can
  gate on it. The `status about` output spends the separator
  line after its config example on the new command's list
  entry, inside the same stdout budget.

- The Author's approval gates now have a machine check
  (issue #518 — the incorporation sequence's gates check,
  queued after steps 1–6). A new `gameright status
  gates-check` command verifies the approval-gates
  registry — the file the coordinating chat consults
  before any go-signal — reading it fresh and never
  editing it: every entry must carry its held work, its
  gate and a state in the registry's own vocabulary
  (WAITING, RELEASED, PARKED), and a gate marked RELEASED
  must cite its releasing event, a date and a source, on
  its State line. A malformed entry, an unknown state and
  an uncited release are named defects; a registry that
  cannot be read is unverified, never an empty pass; the
  verdict names every gate's state with its provenance,
  and the run fails on any state but sound. The registry
  path resolves from `--registry`, from the new `gates:`
  setting in `design/status.yaml`, or from `gates.md` at
  the watching tree's root. The check is standalone by
  design — the registry is consulted at signal time, an
  event, not a cadence — and the live proof over the real
  registry reads all eight gates standing, no defects.

- The attrs-boot subject record now names its two commits distinctly:
  024bf01 is the upstream pin the adoption was built on; the adopted
  tree both arms run in is the later adopted state (HEAD 325ac17).
  The earlier wording ("the tree adopted") caused the 2026-12-13
  staging error that staged the pre-adoption pin — no
  design/routes.yaml, so attrs-boot could not launch. The custody
  key's provenance line is corrected the same way (all five answers
  re-verified against the adopted tree), and its header now states
  the committed-home ruling.

- The benchmark suite's `env_mcp: verified` is now evidenced, not
  asserted (issue #480, under the corrected bar of 2026-12-13).
  `runner.py check-env` used to print the MCP half of the
  environment check as a manual assertion and leave the operator
  to pass `--env-mcp verified` on their word; it now produces the
  attach evidence itself. A new probe module
  (`benchmarks/runner/mcpprobe.py`) spawns the configured MCP
  server (`gameright doc mcp`, or `--mcp-server`'s command),
  attaches over stdio, reads the catalog (`tools/list`),
  dispatches one call (`tools/call` on `gameright_doc_changelog`
  against a scratch tree the probe creates), and prints the
  evidence bundle: the server command and info answer, the
  catalog count, the dispatched call and its round-trip result
  (verdict line, byte count, SHA-256), and the attach mechanism
  the probe observed — "stdio direct attach", named like every
  mechanism. A surface that will not attach produces no bundle:
  check-env fails in plain words and the run is re-run, not
  recorded. The recorder takes the bundle as
  `--env-mcp-evidence`: required with `--env-mcp verified`,
  refused otherwise, validated as a bundle (server named,
  catalog non-empty, a dispatched call with a successful
  round-trip) whose mechanism must match the row's
  `--env-mcp-mechanism`, and stored on the row as
  `env_mcp_evidence` — so the record can tell a real attach from
  a typed flag. The suite README's environment control and
  running-trials passages describe the producing machinery.
  Recorded rows are untouched (none carries `verified`).

- The driver checkpoint's next steps are now gated on live
  mechanisms (issue #505 — step 2 of the house-incorporation
  proposal, mechanizing HEARTBEAT.md's R6 rule). A new
  `gameright status mechanism-check` command, and the same
  gate inside `status report`'s own run, read the checkpoint's
  `Next step ... :` lines and resolve every mechanism they
  name against its substrate: a board reference (`#NNN`)
  against the watched boards through `gh` — open is live,
  closed or merged is spent, on no watched board is
  unresolved, an unread board leaves it unverified, never
  absent — and a queue, cron or worker reference against the
  substrate command the watch config declares for its kind
  under a new `mechanisms:` map (the queue's status counts; a
  cron/worker listing's lines). A kind with no declared
  substrate is reported unverified — named, not verifiably
  live — as its own verdict class, never counted as standing;
  a desk's claim loop resolves against the boards themselves,
  and the owner named as a mechanism stands as a human gate
  the check records but cannot verify. Per step the verdict
  is ok, unverified, human-gated, dead, or bare (no mechanism
  named — R6's defect); the packet gains a `mechanisms`
  section carrying the verdicts and the substrates' state,
  the rendered report prints the gate's plain-words lines in
  its Active Work area, and the standalone check writes
  nothing, moves no watermark, and fails on any state but
  sound. The `status about` output spends the separator line
  after its configuration header on the new command's list
  entry, inside the same stdout budget.

- The contributor protocol's §3 claims are now ledgered
  across the watched boards (issue #508 — step 3 of the
  house-incorporation proposal). A new
  `gameright status claims-check` command, and the same
  ledger inside `status report`'s own run, parse every
  claim comment on every open issue in the full §3 grammar
  (`Agent:` / `Row:` / `Date:` all required, the Row line's
  batch or door form parsed out) and compute each claim's
  liveness over the protocol's 48 hours from its last
  activity — the claim itself, a later progress note, or an
  open PR that references the issue (the PR half the Active
  Work cross-check deferred to this step). The gate: no
  issue under two live claims — a collision is named with
  both claimants, the earliest standing, and fails the
  standalone run — while a lapsed claim is flagged on the
  ledger, never a failure, and a claim comment that fails
  the grammar is named malformed with its defect. A later
  claim block by the same agent supersedes that agent's
  earlier block (the record is the latest block's, the
  hold's since is the first block's); a prose correction
  note counts as activity, never as an amendment of the
  parsed record. The packet gains a `claims` section, the
  rendered report prints the ledger's plain-words lines in
  its Active Work area, and the standalone check writes
  nothing and moves no watermark. The `status about`
  output spends one line of the example's hub profile (its
  third repo) on the new command's list entry, inside the
  same stdout budget — the point that repo carried, that a
  profile's pool may name repos outside the default pool,
  is now stated on the example's `requesters` line.

- Benchmark rows now record the host's Godot version (issue #521 —
  the owner's ruling, 2026-12-13: "That's something that should be
  tracked in the benchmarks, not an additional setup step."). The
  recorder gains `--env-godot` beside `--env-cli` / `--env-mcp`,
  required on every new row the way `--instrument` is: the value is
  the output of `godot --version` on the machine that ran the cell,
  flavour included, read from the host at run time — the suite
  never installs, pins, or stages a Godot binary, and no staging
  step is added. The summary names the versions each arm's or
  tier's rows were recorded under ("Godot versions (named per row,
  not pooled)"), following the instrument and attach-mechanism
  disclosure pattern. Rows already in the record predate the field,
  are not backfilled, and re-render byte-identically.

- The benchmark protocol's `env_mcp: verified` bar is corrected
  (owner's ruling, 2026-12-13, on issue #188). Verified no longer
  requires the GameRight schemas to appear in the session's
  system tool list — no real attach mode does that: MCP tools
  stay in the catalog behind the runtime's search-and-dispatch
  tools by design, and the function list sent to the model
  leaves the server entries out by design. Verified now means
  the server attached to the session, its tools discoverable in
  the session's MCP catalog, and calls dispatched by the harness
  to the server with a successful round-trip as evidence. A
  verified row names its attach mechanism: the recorder takes
  `--env-mcp-mechanism`, requires it with `--env-mcp verified`,
  and refuses it otherwise; mechanisms are disclosed, never
  silently pooled, and the rendered summary names them. The
  suite README's environment control, `check-env`'s manual
  assertion, the attrs-boot job card, and the summary's
  MCP-unavailable caveat are corrected to the ruled definition.
  The recorded (†) rows stand as history, unedited; the
  MCP-enabled cells they flag are owed and runnable under the
  corrected bar, not blocked on a runtime attaching some other
  way.

- The Full setup yardstick is stated as the project owner ruled
  it was always intended (2026-12-13): "That always should have
  been the yardstick, so it's not actually a change. Mapping
  out all of the door/job areas should be a part of that, too.
  It's not Full if it doesn't do the full setup." A full setup
  now explicitly includes size-cap compliance — oversize
  first-party files split to threshold as part of the setup,
  not merely recorded as findings — and complete door/job-area
  mapping: routes and code map over all of the project's real
  areas, not a subset. The suite's setup yardstick
  (`benchmarks/subjects/open-rpg-guard/setup-manifest.md`), the
  adoption guide's full tier in both its Godot and non-Godot
  shapes, and a dated clarification note in the suite README
  beside the 2026-12-08 tightening note now state both.
  Recorded rows stand as measured; snapshots verified against
  the earlier wording are re-read under this one.

- The judging installs are now a gate (issue #515 — the
  house-incorporation proposal's adoption item 5). Local
  verdicts come from whichever install a wrapper locates —
  the prescribed venv, a working install, CI's
  latest-always — and those installs stand on different
  versions with different registries; a verdict that does
  not name its install cannot be weighed. A new
  `gameright.core.judge` module derives the judging
  install at run time from the running interpreter's
  installed distribution metadata: the distribution that
  provides a check's handler module, its version, and how
  it was located (`installed` — the distribution's
  recorded files carry the module; `editable` — its
  `direct_url` names the source checkout the module was
  imported from; competing editable claims resolve to the
  deepest root, the provider's own package dir). Metadata
  sightings of one distribution merge — files unioned,
  the editable root the first sighting that names one —
  so an egg-info a build left in a source tree cannot
  shadow the installed record and leave a healthy host
  judgeless. Every
  prove-group verdict now carries `judged_by`,
  `judge_version` and `judge_via` on its RESULT line, and
  the doc roadmap check — the verdict DepthDriver's
  `tools/roadmap_check.py` wrapper gates on — carries the
  same fields from its handler. Code no installed
  distribution carries issues no verdict: the gate
  refuses in plain words before the check runs (`RESULT
  FAIL error=judge-unnamed`), so a bare source tree on
  `PYTHONPATH` fails loud where it previously passed on
  nothing. The floor is nameability plus coverage, not a
  minimum version — an older install that names itself
  and carries the surface judges legitimately, under the
  house's unpinned doctrine; the group's `about` listing
  judges nothing and is not gated.

- The benchmark suite gains a third subject: Microverse
  (https://github.com/KsanaDock/Microverse, MIT), pinned at
  `7a061d41ed67825496588e39ca37b0b2b7465fb2`, registered in the
  benchmark runner so clone/prepare/snapshot address it like the
  other subjects. It is the suite's one main comprehensive subject
  for this run — a real AI-companion game that is messy in all three
  dimensions the full tier claims to fix at once: six first-party
  scripts over the 10,000-byte cap (the largest at 90,904 bytes),
  every script under a foreign `script/` layout, and no mapped
  areas or design surfaces.

  The subject ships two jobs in the suite's idioms: an orientation
  battery (Job A — five fixed questions over the tree, scored
  against a key held in scorer-side custody per the #483 ruling;
  the subject was authored after the ruling, so its key was never
  in the repo) and a bounded code-change job (Job B — repair the
  dialog chain that fails to load on a case-sensitive filesystem,
  checked by a four-phase mechanical check: import, boot against
  the pristine baseline, defect signature absent, and a behavioural
  driver over the conversation system). The subject record
  documents the mess as the reason for selection, the setup
  manifest states the full-tier yardstick for this subject
  (including split-to-threshold cap compliance over the six
  over-cap files and complete mapping over every real area), and
  the suite README's cell matrix lists the subject with its cells
  owed.

- The generated prove job gains a second judge (issue #502):
  the registry-divergence fallback. The job still proves the
  change set with the published build first, and that verdict
  stands on the run in full — but the published step is now
  continue-on-error under a named id, and when it fails, a
  fallback step names why before any verdict is taken from it.
  A tree carrying no harness source has no build to substitute,
  and the published verdict stands exactly as before. A
  harness-shaped tree gets its own build installed into a
  scratch venv; the two builds' registries are compared and the
  state is named on the run and in the step summary — registry
  ahead of published (the new commands listed), registry
  diverged (the removals listed), or registries identical, the
  fix-PR shape where the builds disagree on code alone — and
  the tree's build proves the same range, its verdict carrying
  the job. A change set that fails under both builds is red,
  and a new command that is itself broken fails under its own
  build's contracts and catalogs. This retires the one-merge
  branch-protection bridge PR #499 crossed with: a
  registry-growing PR no longer needs a protection window to
  merge. What the published-first design (issue #392) bought
  is preserved: the published failure is printed in full and
  named even when the tree's build carries the PR, and the
  release workflow's published-surface verification stands
  unchanged as the published build's own judge.

- Receipts completeness is now a gate, not a trust fall
  (issue #513 — the final sequenced step of the
  house-incorporation proposal, adoption item 10). A new
  `gameright status receipts-check` command (MCP: read)
  checks a desk's batched receipts against the board they
  report: the merges on the named repo in an explicit
  window (`--since` to `--until`, both inclusive and named
  on the verdict) are derived from the board through `gh`,
  and each must appear in the batch (`--batch PATH`, or
  `-` for stdin) in the checkable form — its PR number
  named as a PR (`PR #512`, `PRs #499/#507/#509`). A
  merge the batch never names is missing; a merge it
  names only bare is ambiguous, counted neither as
  covered nor as missing; a merge it names that the board
  does not confirm — no such PR, an issue, a PR open or
  closed-unmerged — is unconfirmed, named with its
  reason; a board that cannot be read leaves the run
  unverified, never complete. A named merge confirmed
  outside the window is stated as confirmed-outside: a
  late receipt is a true statement, not a defect. The
  gate judges coverage only — the gloss stays
  hand-written, exactly as the proposal's gate (not a
  replacement) requires. It is standalone by design:
  receipts are per-desk channels, each desk's hourly cron
  holds its own batch file and its last-send instant, and
  the documented composition is the cron running the
  check with `--since` set to its last successful send
  and holding the send on a non-zero exit; the hub packet
  has neither a receipts input nor a window source to
  wire it into. The registry grows to 101 commands. The
  `status about` budget payment, in the ledger style of
  the steps before it: the worked example's second
  default-pool repo (`acme/gadgets` under the top-level
  `repos:`) pays for the new command's list entry — the
  hub profile's pool still shows a two-repo list, and
  the `repos` line of the about output states the shape
  in words.

- The benchmark suite is self-contained with this repo (the
  project owner's architecture ruling, 2026-12-13: "all of
  this benchmark stuff should be specific to the GameRight
  repo"). The runner's default work root is now the
  repo-defined work area, `benchmarks/work/` under the repo
  root, derived from the runner's own location so any clone
  on any machine resolves its own — replacing the
  home-directory default (`~/workspace/gameright-benchmark-work`)
  that scattered suite state outside any repo. Subject trees,
  golden snapshots, run state, and the scorer-side key
  custody (#483) live in that work area; its contents are
  gitignored (a committed README marks the area), and
  `--work-root` / `$GAMERIGHT_BENCH_WORK` remain as deliberate
  overrides. The suite README records the principle; recorded
  rows and historical notes naming the old paths stand as
  history.

- The status packet's roadmap figures are now cross-checked
  against the committed roadmap badge at read time, and
  every configured checkout is named with its measured
  state (issue #511 — step 5 of the house-incorporation
  proposal, its item 6). A new
  `gameright status gauges-check` command, and the same
  check inside `status report`'s own run, read each repo's
  committed `roadmap-badge.json` through the same transport
  the roadmap was read through (the GitHub contents API in
  github mode, the configured checkout in checkout mode),
  in the same run, and compare the same quantity both
  surfaces count — the counted items' done and total.
  Agreement is stated; a divergence is named on the
  packet's face with both figures and each surface's
  provenance, instead of the pair deriving separately and
  diverging silently (measured before the check existed:
  DepthDriver's packet 89 of 127 against its badge's 88 of
  127; WhatDwellsBelow's 15 of 50 against 14 of 50). A
  badge that cannot be read in the same run leaves the
  repo's gauge UNMEASURED with the reason named — never a
  stale figure presented as current — and a repo whose
  board could not be read is unverified. The check's
  second half names every `checkouts:` entry's state,
  whatever the read mode: missing, unversioned, current,
  behind (an ancestor of the default branch's head, with
  the commit count from GitHub's compare), ahead,
  diverged, or unmeasured with its reason — so a dormant
  entry (the hub's config names three checkouts that do
  not exist on its machine) is never a silent one. The
  packet gains a `gauges` section, the rendered report
  prints the check's plain-words lines in its Active Work
  area, the run's fields carry `gauges_check`,
  `gauges_diverged` and `gauges_unmeasured`, and the
  standalone check writes nothing and moves no watermark.
  The `status about` output spends the example's second
  checkouts entry on the new command's list entry, inside
  the same stdout budget — one entry carries the map's
  shape, and the `checkouts` line now states that an entry
  may name any repo.

- The `row:` label cache now has a drift gate (issue
  #522 — incorporation adoption item 7). A new
  `gameright status rows-check` command compares, over
  every open issue on a watched board, the row derived
  from the issue's derivation record — the record is
  the source; the body's record governs, then the first
  record-carrying comment, the derivation family's own
  precedence — against the issue's `row:` label, and
  names every mismatch with the issue and the remedy: a
  disagreement, a record standing without its label, a
  label standing without a record, two `row:` labels on
  one issue, and a record or label naming a row the
  board's own `design/code-map.md` does not declare.
  Issues with neither record nor label are outside the
  triage system and counted, not named; a board that
  cannot be read is unverified, never clean, and the
  run fails on any state but clean. The check reads
  only — it never writes a label; fixing on sight stays
  the desks' act. Standalone by design, like
  receipts-check and gates-check: its consumers are
  desks at intake and claim time, and the verdict is a
  per-issue named list, not a report figure.

- The benchmark scoring keys' custody is committed to this repo at
  benchmarks/work/scorer-custody/ (the owner's ruling, 2026-12-13:
  "The home is committed to the repo, but not included with packaged
  GameRight installs"). The ignore rules now except the custody from
  the work area's state exclusion while the trees and snapshots stay
  uncommitted. The packaged installs are proved clean on test builds:
  all nine distributions (sdist + wheel) built from a tree carrying
  the committed custody contain neither the custody path nor
  benchmarks/ at all. The #483 defect that stands is keys living
  inside subject trees; that stays fixed — custody never enters a
  subject tree, a run tree, or a session's hands.

- Benchmark scoring keys are relocated to scorer-side custody
  (owner's ruling, 2026-12-13, issue #483). The check machinery
  stays public; the expected values it compares against are no
  longer in this repo. `benchmarks/subjects/attrs-boot/checks/
  answers.md` now carries the battery's five questions and the
  custody note — the five answers live in custody, and the hub
  reads them from there when scoring. The open-rpg-guard check
  takes its expected values as scorer-supplied input:
  `checks/check.sh` accepts a custody file (third argument, or
  `$GUARD_CUSTODY`) and refuses to run without one, and
  `checks/guard_driver.gd` reads its numeric expectations from
  the custody copy check.sh places beside it instead of embedding
  them. The suite README gains a "Scoring keys" section stating
  the route and the named limitation: relocation removes the
  keys from the current tree, but git history still carries
  them — no perfect mechanical seal is claimed, and a history
  scrub is a separate act, not part of this fix. Recorded
  benchmark rows are unchanged.

- Three benchmark setup rows recorded at published 0.2.5: the
  open-rpg-guard with-full re-run under the clarified yardstick
  (the remedy for the gap recorded on #188 — script-cap and
  code-map both verified PASS on the new golden by the desk),
  and the new Microverse subject's with-simple and with-full
  setup cells (the full cell splitting all six over-cap scripts,
  AIAgent.gd 90,904 bytes into a 12-file inheritance chain;
  script-cap PASS clean on its golden). SUMMARY.md re-rendered
  by the runner from the appended rows; no recorded row altered.

- The benchmark suite's subject-selection thinking records the
  project owner's methodology caveat (2026-12-13): a subject
  with no size problems cannot measure the full tier's
  cap-compliance value, so the suite requires a subject that is messy in the dimensions
  the full tier claims to fix — oversize files, foreign layout,
  unmapped areas — selected and pinned under the same
  discipline as the existing subjects, with the mess documented
  as the reason for its selection. Corrected the same day from
  an earlier framing as a forward criterion: the gap is a
  defect in the current suite, fixed in the pass that records
  it, not a nicety for a future subject. Recorded on
  issue #110 and in benchmarks/README.md.

- The MCP surface is restored to the roots×actions format
  (issue #524): `gameright doc mcp` now serves one root tool per
  phase group (`gameright_look`, `gameright_prove`, `gameright_doc`,
  …), called with `op` set to a command name and that command's
  arguments beside it, plus a `gameright_server` root whose
  `orient` op serves the discovery map and any op's full input
  schema and whose `server_info` op names the server and its
  surface shape. This is a clean break: the flat
  one-tool-per-command names (`gameright_doc_changelog`, …) are
  not served or aliased. The registry, the CLI, every handler and
  the read/write access table are unchanged — only the served
  projection and the server's call resolution moved. The benchmark
  attach probe names the surface shape (`surface_shape`) on its
  evidence bundles, and the recorder requires it on new verified
  rows.

## [0.2.5] - 2026-12-13

- The size-baseline writers behind `prove file-cap`, `prove
  docs-size` and `prove script-cap` no longer eat the user's own
  annotations on a re-save (issue #463). A baseline entry may
  carry keys beyond the ones the check judges by — DepthDriver's
  live baseline carries `{"path": "depthdriver/smoke/media.py",
  "bytes": 17885, "note": "release-check: allow"}` — and the
  writers previously reconstructed every record from the measured
  maps alone, silently dropping the `note` (and any other extra
  key) on every `--save-baseline`; three DepthDriver re-saves
  (#1625/#1632/#1634) each lost the note and were hand-reverted.
  The writers in `gameright.prove.baselines` now read the standing
  file back before rewriting it and carry each standing record
  forward whole — on size records and on `{"dupe", "paths"}`
  records alike — updating only the judged value (`bytes` /
  `paths`); entries added or removed under the checks' standing
  rules change as they always have, and a standing file that
  cannot be read carries nothing forward, so a re-save remains
  the remedy for a broken baseline. Regression tests pin the
  round trip in all three suites: a `note` entry (the DD shape),
  an entry with arbitrary extra keys whose `bytes` updates while
  the keys and their order stand, an untouched baseline that
  re-saves byte-identically, and a dupe record's note. Growth
  disclosed: this fix's own additions grew four files standing in
  this tree's file-cap baseline, banked by re-saving that
  baseline with the check's own `--save-baseline` (the re-save
  diff is exactly those four entries; no budget moved):
  baselines.py 15205 → 18003, test_file_cap.py 41967 → 46211,
  test_prove.py (prove) 102532 → 103814, test_prove.py (godot)
  21337 → 22783. The docs/prove.md paragraph likewise grew that
  doc past its docs-baseline entry, banked the same way
  (docs/prove.md 19602 → 19865; the docs re-save diff is exactly
  that one entry).

- The size baselines behind `prove file-cap`, `prove docs-size`
  and `prove script-cap` can no longer ratchet up (issue #472).
  The ratchet's doctrine was always "the baseline only ever
  shrinks", but the save path never enforced the "never up"
  half: a `--save-baseline` re-save overwrote each entry's
  recorded size with the current measurement, so growth on
  baselined debt could be pardoned by the very command the
  report lines prescribe as the remedy for a shrink — the hole
  DepthDriver measured on its own board (DD #1730: 33 of 58
  landings touching its file-cap baseline raised an entry) and
  guarded with its own pawl script and growth ledger. The
  writers in `gameright.prove.baselines` now compare every
  re-save against the baseline as it stands: a raise (a recorded
  entry's new size above its recorded size, a recorded dupe at
  more paths than recorded) or an entry the baseline never
  recorded is refused in plain words naming the baseline, the
  entry, and the old and new values, and nothing is written.
  Lowering and removing entries still pass bare, as do the
  first save and the re-save that repairs a broken baseline. A
  deliberate raise lands only when the save carries
  `--allow-raise "<reason>"` with `--raise-issue #<issue>`; the
  move is then recorded on the entry it authorises, in the
  entry's `raises` list (`from`, `to`, `reason`, `issue` —
  `from` is null for a new entry), riding the #463 extra-key
  carry on later re-saves while the entry stands and leaving
  with the entry into the baseline file's committed history
  when the debt is paid off — no separate ledger file. The
  three checks also take `--baseline-base REF`, the pawl's CI
  half: the standing baseline is judged against its version at
  the ref, so a hand-edited raise fails unless raise records
  added in the change chain byte-exact from the value at the
  ref to the standing value, the records standing at the ref
  are append-only, and a record added with no move under it
  fails. The base check judges size entries only (the pawl
  never judged dupes either; the save path does guard them),
  and a baseline that does not stand at the ref is not judged —
  its introduction lands whole in one reviewed change. Tests:
  sixteen new ratchet tests on file-cap (refusal wording and
  the untouched file, new entries, lowering/removal, the
  recorded override, allowance validation, record survival
  across a shrink, no second raise on an old record, dupe
  refusal and annotation, and the base check's hand-raise,
  recorded raise, edited record, record-without-move, bad ref
  and introduction cases), a docs-size refusal test, and a
  script-cap refusal-and-record test; the three pre-existing
  #463 carry tests whose re-saves raised their entries now land
  those re-saves under the allowance, their expected records
  carrying the raise record. Growth disclosed: this change's
  own additions grew ten files standing in (or entering) this
  tree's file-cap baseline, banked by re-saving that baseline
  with the check's own `--save-baseline` under the new rule —
  each entry carries its `--allow-raise` record citing #472,
  and no budget moved: baselines.py 18003 → 40614,
  test_file_cap.py 46211 → 59172, test_prove.py (prove)
  103814 → 105595, godot prove.py 23746 → 28027, test_prove.py
  (godot) 22783 → 25058, docssize.py 17296 → 19304,
  filecap.py 13711 → 16143, prove.py 11915 → 13871,
  test_deps.py 28707 → 28963, and new
  entries for the two definitions files the new flags pushed
  over the cap (prove definitions.py 10352, godot
  definitions/prove.py 10216). The docs/prove.md passage
  likewise grew that doc past its docs-baseline entry, banked
  the same way (docs/prove.md 19865 → 21234). One declaration
  rides with the change: the base check is gameright-prove's
  first direct invocation of an external program, so the
  toolset now bundles its own deps manifest
  (`gameright/prove/data/deps.toml`, declaring git, optional —
  only the `--baseline-base` judgement degrades without it),
  registered in the core deps guard's toolset table.

- Benchmark rows now name the token counter that produced them.
  New rows require `--instrument`. The summary does not pool two
  counters into one median, and it names the GameRight version on
  drift lines and on MCP-unavailable run lines. `check-env` accepts
  the with-boot arm, and `clone` can fetch the attrs-boot pin.
  `benchmarks/token_usage.py` reads `grok usage` and emits the row's
  token fields under the instrument `grok-usage`. Recorded figures
  are unchanged. Historical rows are not backfilled.

- `shot campaign`'s verify step now consumes gameright-media's
  freeze scan (issue #458, the wiring #385's landing deliberately
  left out). A build's `verify` expectations may name
  `max_freeze_worst` and `max_freeze_total` (seconds); when either
  is named, the captured clip is scanned with
  `gameright.media.freezescan.scan_clip` at the `media freezescan`
  command's own defaults (freezedetect at −55 dB, runs of 0.4 s or
  longer), the measured stats (duration, runs, frozen total,
  worst run) are attached to the record's probe, and a clip over
  either limit is recorded as failed with the measured numbers in
  the same plain-words shape as the existing expectation failures
  ("longest freeze 2.0s is over the declared max_freeze_worst
  1.0."). A scan that cannot read the clip back fails the build
  with the reason rather than passing it unexamined. Builds
  naming no freeze limit verify exactly as before — no scan runs
  and the record's probe carries no freeze stats. Validation
  stays total and pre-write: a non-numeric freeze limit refuses
  with nothing captured. Tests carry the proof end to end over a
  60-frame frozen fixture clip (a limit under the measured run
  fails with the numbers in the record, an admitting limit
  verifies with the stats on the probe, the total limit names its
  own sentence, no limits means no scan, malformed limits refuse
  pre-write), in their own module (test_campaign_freeze.py) so
  the standing campaign test file stays under the file cap; the
  standing campaign suite remains the kill-and-resume
  regression record. Docs: the campaign section of
  docs/godot-shot.md names the new keys, and the docs baseline
  re-save records exactly that growth (docs/godot-shot.md
  14084 → 14504 bytes); no file-cap baseline entry was needed.

- New command: `gameright shot campaign` (issue #383, from the
  Video B timelapse tooling harvest). The production that proved
  the need ran 33 archived builds through a hand-rolled driver —
  per build a `shot movie` capture, a verification, and a
  checkpoint in a progress file, resumable with verified builds
  skipped — because GameRight shipped the per-build primitives
  and not the campaign layer over them. The command generalises
  that driver as data: a campaign JSON file names the builds,
  each with its capture recipe in `shot movie`'s own vocabulary
  (`movie`, `root`, `out`, optionally `game`, `godot`, `show`,
  `keep_raw`, `lenient`, `timeout`, `log_dir`) and its verify
  expectations (`verify`: `min_sec`, `max_sec`, `width`,
  `height`); paths resolve against the campaign file's folder.
  Each capture dispatches through the CLI itself, the clip is
  probed back with gameright-media's clip info and held against
  the declared expectations, and the progress record
  (`<campaign>.progress.json`, or `--state`) checkpoints after
  every build, atomically. Resume reads the record, never the
  filesystem: a build is skipped when the record says verified —
  a clip on disk proves nothing, and a verified build whose clip
  was later deleted is still skipped on the record (`--force`
  re-captures, `--only` selects builds, `--dry-run` prints the
  queue and writes nothing). Validation is total before anything
  runs: unknown keys, duplicate ids, missing recipe fields and a
  corrupt progress record all refuse in plain words with nothing
  captured. The registry grows to 87 commands; the catalog, MCP
  tool list and showcase site are regenerated, the showcase
  framing gains the command's produces line, and the MCP ACCESS
  table classifies it as a writer except under `--dry-run`.
  Tests dispatch it end to end over fake-Godot fixture campaigns
  (the full run, resume-on-the-record, a verify failure recorded
  while the campaign continues, the refusal shapes, and a
  kill-and-resume run that SIGKILLs a campaign mid-capture and
  proves the checkpoint survives and the verified build is not
  re-captured), which also suite-references it for the #310
  coverage map. File-cap: the two new modules and the new test
  file were cut to fit under the cap rather than baselined; the
  baseline re-saves record exactly the grown files this change
  carries (core/mcp.py 21148 → 21204 bytes for the ACCESS entry;
  docs/godot-shot.md 12900 → 14084 in the docs baseline for the
  campaign section).

- The changelog release check now scopes its pending-entries requirement to the release's own version (issue #152, Vira's ruling: "Tolerate the labelled next pool — a release only requires its own version's entries be clear"). A release may leave pending entries labelled for a later version — the labelled next pool that lands while a release PR sits in its gate — while an entry deriving the release's version or an earlier one still blocks, named; a restart still consumes the whole pool, and leftover entries whose version cannot be derived fail plainly rather than passing as a next pool. The check reports how many entries it tolerated. The file-cap raises for the checker and its tests are recorded on their baseline entries under this issue, through the never-up ratchet's own override.

- Issue #386: the two Video B discoverability findings,
  checked against the tree and answered in docs/media.md.
  Finding 1: the media docs never named a still differ, so a
  producer mid-composition hand-rolled a 13-line PNG differ
  while `gameright shot diff` sat in the shot group. The
  `media frames` section now names it at the verification
  point: two PNGs (or folders paired by name), `--tol`,
  `--max-ratio`, optional masks and diff images — the differ
  for composition stills too, not only game captures.
  Finding 3: gameright-media's clip join IS importable —
  verified by calling `gameright.media.clip.join` directly
  (two 1 s clips and a 0.25 s crossfade produced a 1.77 s
  output; a zero fade raises `ClipError` in plain words) —
  but nothing documented that. The clip section now states
  the library surface: the ops are plain functions in
  `gameright.media.clip` (segment joins in
  `gameright.media.track`), paths in and the output path
  back, `ClipError` for refusals, the CLI a dispatch over
  the same functions; the package README's clip line says
  the same in short. Docs only: no code changes, no new
  repeated sentences for the doc-dupes sweep. Disclosure:
  the two notes grow docs/media.md 8300 → 13449 bytes, past
  its guide-tier budget of 12000, so the page enters
  design/docs-baseline.json at its new standing size via
  the check's own --save-baseline (the #443/#389 shape for
  deliberate doc growth; the tier budget itself is
  unchanged, and the other eight recorded files stand as
  recorded).

- The repo's own repeated-sentence sweep (`gameright prove
  docs-size --dupes`) FAILed on this tree with 3 unconfessed
  repeats (issue #450); it now stands resolved with zero
  unconfessed. No doc text changed and no sentence was deleted
  from anywhere: all three pairs are confessed in the new
  design/doc-dupes-allow.json, each with its reason written.
  The roadmap status sentence stands in both README.md and
  ROADMAP.md because both are renders of the one source
  (design/roadmap.yaml) — neither may be hand-edited. The
  other two pairs stand against CHANGELOG.md, whose shipped
  sections are history and are not rewritten: one is the deps
  report's own plain-words status formula, which docs/core.md
  documents for the live command, and one is a literal command
  line (`python3 -m gameright.core.cisetup autorender`), which
  cannot be paraphrased without losing what it says. The
  sweep's verdict on this tree is now INFO with the three
  confessions quoted.

- New command: `gameright media audiocheck` (issue #384, from
  the Video B tooling harvest). It proves a delivered file's
  audio sits where its picture says it must — the check the
  Video B production ran by hand against its finals: locally
  normalised cross-correlation of the delivered audio against a
  template window cut from the source (`--window START,END`,
  searched around `--expect`), the attack peak's frame
  (`--peak` with `--frame` at `--fps`), RMS continuity windows
  (a silent interior window in a loud file is a dropout), and
  the closing fade's slope (`--fade`). Every verdict is plain
  words with the measured numbers in it — the offset in
  milliseconds with the correlation's strength — and the
  command writes nothing, so the MCP ACCESS table classifies
  it as a read. The correlation engine is a pure-Python FFT in
  its own module (the media toolset carries no numeric
  dependency). Tests prove the checker against constructed
  ground truth, the #304 discipline: source and delivered files
  built sample by sample with known alignments — in sync
  (measured +0.00 ms), +250 ms and −180 ms shifts (measured as
  built), a no-match file (refused as no convincing match), a
  peak that lands in frame 103 aligned and frame 111 shifted,
  a dropout, and fades that fall and rise. The registry grows
  by one command; the catalog, MCP tool list and showcase site
  are regenerated, and the dispatch tests suite-reference the
  command for the #310 coverage map. File-cap: the two new
  modules and the edited definitions file were cut to fit
  under the cap rather than baselined; the baseline re-save
  records exactly two grown files (core/mcp.py 21204 → 21323
  bytes for the ACCESS entry, media tests/test_media.py
  95722 → 106170 for the new tests). The docs-size baseline
  likewise records docs/media.md's growth: the guide sat
  58 bytes under its tier budget, so the new command's section
  (13934 bytes of file with it) is recorded as standing debt
  the way CHANGELOG.md's growth was, rather than cutting the
  other commands' sections down to make room; the pooled
  record stands at 15441 after #386's discoverability growth
  landed in the same file.

- New command: `gameright media composite` (issue #387, from
  the Video A / Isekai tooling harvest). It ports the novel
  build's panel-composition pipeline — the method adopted after
  panel 2's single-shot route failed across 15 takes on size,
  angle, geography and stray-object grounds — as a pipeline of
  record in the media family, alongside #379's panel-book
  package. The composition is data: a spec names one locked
  master plate per setting (with an optional crop and scale
  framing the canvas), the subject layers in order, their
  placements, the sun, and an optional polish source. Every
  layer is keyed (its own alpha, or the production's HSV green
  key) and staged at its size of record: a layer naming a
  DepthDriver subject document (`dd.export/1`) takes its staged
  height from the record's `draw_scale`; a record declaring
  `"exempt"` leaves the size to the scene and the spec names the
  height, as does a layer with no record; a spec height beside
  a numeric `draw_scale` refuses — one source per size, and a
  size never comes from the frame it lands in. Cast shadows are
  projected from the layers' own silhouettes onto the plate
  before the subjects land, and the polish is a distinct final
  stage that never re-composes: a polished redraw contributes
  only its light (the shade transfer), so its geometry cannot
  enter the frame. The build writes the flat, the final, a
  masks canvas and a build record, and the delivered frame is
  verified against that record before the result may PASS —
  each subject's contrast surviving over its footprint at its
  record place and size, the plate outside the subjects
  unchanged past what a smooth-light model explains — and
  `RECORD --verify FINAL` re-runs the re-check standalone
  against any finished frame, hash-checking the plate and flat
  of record first and writing nothing. The registry grows to
  89 commands; the catalog, MCP tool list and showcase site are
  regenerated, and the MCP ACCESS table classifies the command
  as a writer, a reader under `--verify`. Tests dispatch it end
  to end over constructed fixtures: a faithful build (plain and
  shade-transfer) PASSes; a missing subject, a shifted subject,
  a prop painted onto the plate and a swapped plate each FAIL
  with the catching measure named; the refusal shapes (two size
  sources, an exempt record with no spec height, no size source
  at all, a missing plate, an unknown key, a layer keyed to
  nothing, a layer wholly off-canvas) write nothing, which also
  suite-references the command for the #310 coverage map.
  File-cap: the four new modules and the new test file were cut
  to fit under the cap rather than baselined, and the media
  definitions file was re-laid-out at zero string change to fit
  the registration; the baseline re-save records exactly two
  grown files (core/mcp.py 21323 → 21509 bytes for the ACCESS
  entry, docs/media.md 15441 → 18100 for the new section, the
  docs tier budget unchanged).

- Issue #381: docs/media.md now names the two production
  conventions the Video A tooling harvest (items 5–6) judged
  worth keeping. The caps-file text-source pattern — caption
  wording lives in a per-scene `caps/` directory, one verbatim
  plain-text file per line, speaker prefix included, and the
  edit script hands the file to the renderer as the text
  source instead of embedding strings — is stated beside the
  clip commands. The batch manifest discipline — one manifest
  per panel batch naming the anchor of record, one row per
  panel with its file of record and verdict, superseded
  attempts listed do-not-use with their reasons, anchor
  changes and corrections logged in the open — is stated
  beside the animatic assembler whose panels manifest it
  governs. Both notes were written from the production
  records themselves (the prod-scene/poc-scene1 caps files
  and edit scripts; novel/panels/MANIFEST-A/B/C.md), and each
  names that evidence. Docs only: no tool changes, media.md
  stays inside its docs-size tier (5053 → 7385 bytes), and
  the doc-dupes sweep shows no new repeated sentences.

- New command: `gameright media frames` (issue #380, from the
  Video B / Isekai tooling harvest). It samples still frames from
  a clip by position in one invocation — head, mid and tail by
  default, or named positions via repeatable `--at` (a percent
  like `25%`, a time like `12.5s`, a frame index like `f40`) —
  where the productions previously re-derived ad-hoc ffmpeg
  one-liners per film. Each frame lands as
  `<clip stem>-<label>.png` in `--out` (default
  `<root>/_logs/frames`) with a manifest line per frame in the
  result (source, frame index, timestamp, path). Positions are
  resolved against the probed frame count before anything is
  written: an unnamed position, a percent past 100, a time past
  the end, or a frame index the clip does not have refuses in
  plain words with nothing written, and renders stage as `.part`
  files that move into place only once every frame is out. The
  registry grows to 86 commands; the catalog, MCP tool list and
  showcase site are regenerated, and the MCP ACCESS table
  classifies the command as a writer. Tests dispatch it end to
  end over a real lavfi fixture clip (the default trio, named
  positions, and the refusal shapes), which also suite-references
  it for the #310 coverage map. File-cap: the new module and the
  edited definitions file were cut to fit under the cap rather
  than baselined; the baseline re-save records exactly two grown
  files (core/mcp.py 21076 → 21148 bytes for the ACCESS entry,
  media tests/test_media.py 90905 → 95722 for the new tests).

- New commands: the media verification group (issue #385, from
  the Video B tooling harvest) — three verify-side companions to
  the media group's output, over one shared engine.
  `gameright.media.seqframes` decodes a video stream to raw
  frames through a pipe and counts the frames itself as they
  pass: ffmpeg's frame-counting filters restart their count
  where a joined file changes stream parameters mid-stream
  (measured on a constructed join whose second segment changes
  resolution — `select='eq(n,5)'` fires twice, once per
  segment; `select='eq(n,25)'` never fires; `trim=end_frame=25`
  passes all 40 frames; the production's final-v3 lesson,
  `trim=end_frame=111` passing 220, in miniature).
  `gameright media seqextract` extracts named frames by that
  count (`--at f40` or `40`, repeatable): a frame the stream
  does not hold fails the run with nothing written, since on
  these files the probed count is the thing that lies.
  `gameright media joincheck` verifies a joined file against
  its source segments — sequential counts on both sides,
  boundary frames classified against both sides at encode-noise
  level (`--tol`), and the exit frame held to a max-diff
  contract (`--exit-tol`, default 0) — the method that caught
  the defective first v3-swap file's corrupted body segment,
  which the joiner had not. `gameright media freezescan`
  renders freezedetect as per-clip statistics (freeze runs,
  frozen total, worst run), with `--max-worst` / `--max-total`
  verdict limits. The registry grows to 91 commands; the
  catalog, MCP tool list and showcase site are regenerated.
  The MCP ACCESS table classes seqextract as a writer and
  joincheck and freezescan as reads (verifiers: they decode
  and measure, and write nothing). The commands are registered
  from a new `definitions_verify` module, which also takes over
  the `frames` registration, so media's definitions file stays
  under the file cap. Each verifier is proven against
  constructed fixtures with known answers: the hazard join
  (frame 5 red, frame 25 blue, exactly 40 frames, no frame 40),
  a clean join (every verdict passes at diff 0), a
  swapped-segment claim (boundary and exit failures), a
  crossfade join (count failure and a blend frame classified as
  neither side), and a clip with a frozen stretch built in by
  the loop filter (one run in the measured range; a moving
  clip has none). File-cap: the new modules are all under the
  cap unbaselined and media definitions.py shrinks
  (9999 → 9514 bytes); the baseline re-saves record exactly
  the grown files — core/mcp.py 21323 → 21538 (the ACCESS
  entries) and media tests/test_media.py 106170 → 118960 (the
  new tests) — and the docs baseline records docs/media.md
  15441 → 18713 for the group's sections.

- New commands: `gameright media letter` and `gameright media
  book` (issue #379, pieces 1–2 of the panel-book package, from
  the Video A / Isekai tooling harvest; piece 3, `media animatic`,
  landed in 0.2.4). The package is designed data-model first: a
  book is four JSON files keyed by panel id — a panels manifest,
  a lettering map, a dwell map and a pages map — held in the new
  `gameright.media.panelbook`, whose loaders the letterer, the
  composer and the animatic share (a test pins the panel loader
  agreeing with the animatic's own on the strict shapes). The
  manifest is the animatic's strict FINAL-MANIFEST shape,
  extended at the model's edge with text-card entries
  (`{"card": words}`): the letterer and composer materialise a
  card into an image file and write the strict shape back out,
  so what reaches the animatic is always the shape it already
  consumes — the end-to-end test carries a five-panel book
  lettering → pages/PDF → animatic and checks the timeline
  against the dwell sum plus the page-turn flash.

  `media letter` is the lettering engine, the generalisation of
  the novel build's `letter()`: speech balloons with tails,
  double-border radio boxes in italic, caption boxes, and bare
  stroked sfx, driven by a declarative lettering map (`{text,
  kind, pos}` in panel pixels, with optional `size`, `maxw`,
  `tail` and `fit`); text wraps greedily, boxes size to the
  wrapped text, and a `fit: [w, h]` item shrinks its type until
  its box fits — the novel build's one-off sign shrink, carried
  in the data. Fonts are files (`--font` / `--font-italic`),
  never fontconfig. `media book` is the composer, the
  generalisation of the novel build's `compose.py`: panels
  stack down paginated pages (borders, gutters, page numbers)
  into page images and a PDF, and the composer writes the data
  model beside them — the manifest naming every panel image,
  the pages map, the dwell map when given — so the output
  folder is a complete animatic input set. Both commands refuse
  in plain words before anything is written and stage their
  outputs until every piece has rendered. Two divergences from
  the originals, both generalisations: the novel build's
  panel-1 warehouse sign is not ported (a `fit` item letters any
  such band), and compose.py's inline maps are replaced by the
  data-model files. The registry grows 88 → 90 commands; the
  catalog, MCP tool list and showcase site are regenerated, and
  the MCP ACCESS table classifies both commands as writers.
  Tests dispatch both commands end to end over synthetic panels
  (the lettered pixels, the page geometry, the PDF header, the
  refusal shapes) and suite-reference them for the #310 coverage
  map. File-cap: the new modules were cut to fit under the cap
  and the media definitions were split along the panel-book seam
  (`definitions_book.py`) rather than grown; the baseline
  re-saves record exactly the ACCESS growth (core/mcp.py
  21323 → 21514 bytes), the media suite's registry pin growing
  by the two names (media tests/test_media.py 106170 → 106201
  bytes), and the docs growth for the new sections
  (docs/media.md 15441 → 18093 bytes).

- `gameright doc roadmap` is re-keyed to the adopted triage
  taxonomy (issue #465, extended by Vira's adoption ruling of
  2026-12-13 — "Actually, fuck the pilot. Let's just adopt
  it."). The area axis is now the DERIVED ROW, and `lane:` is
  retired as an input family — the derivation no longer reads
  it. Each cited item's system row derives from the adopting
  tree's code-map (`design/code-map.md`, parsed by the
  code-map module under the same subset discipline) and its
  cited issues' evidence, in two kinds every rendered triage
  line names: MEASURED, from a cited issue's closing PR (one
  merged-PR read maps closing issues to their PRs; the PR
  diff's files map through the code-map, the majority row is
  primary, the rest satellites), and PREDICTED, from the row
  recorded on the issue in the settled grammar (HQ,
  2026-12-13): a record whose first line is `Row (predicted):
  <system-slug>` with a following `Satellites:` line where
  cross-row, or an exception line — `Row: none — door:<name>`,
  `Row: none — programme`, or `Row: none — <miss reason>` —
  standing in the issue body (born form) or in a single
  migration derivation comment. The `row:` label is a filter
  cache only: the `issues` reconciliation reports derivation
  misses — a prediction a measurement contradicts, the cache
  label disagreeing with or standing without its record, a
  recorded row the code-map does not declare. `list --triage`
  gains the `row` axis; `show` names an item's row, kind and
  satellites. The GPU resource marker survives lane:'s
  retirement as its own one-purpose family (HQ amendment,
  2026-12-13): the issues' `needs:` LABELS (today `needs:gpu`)
  are resource markers under a union rule — an item carries
  the marker if any cited issue does; partial marking is
  never a dispute — triage lines show the markers and a
  group's header derives its batch qualifier from them (a
  batch is GPU-serial iff any member item carries
  `needs:gpu`). The `needs:` label family and the item's
  `needs:` FIELD (the gate's name, in the source) are
  different objects sharing a word; the docs disambiguate
  them at every mention, and neither is renamed. `desk:`
  stays the source of ownership (rendered, never derived);
  `state:`, the gated derivation and the precedence are
  unchanged; the family machinery stays data-driven (the
  agreement families are declared once in
  `roadmap_labels.FAMILIES` — now desk/state — and the
  resource families once in `RESOURCE_FAMILIES`). The row
  axis degrades by naming itself, like the board read: no
  code-map → `area axis UNMEASURED — rows not derived`; a
  failed merged-PR read → rows predicted-only, named.
  Conformance: `doc roadmap check` passes with zero new
  problems against BOTH fixtures — DepthDriver's live
  roadmap + code-map (12 milestones, 114 items, 88 done,
  problems=0, before and after) and GameRight's own tree
  (16 items, problems=0, before and after). Growth
  disclosed, banked via the checks' own `--save-baseline`
  with no budget moved: roadmap.py 146152 → 158395,
  definitions.py 13792 → 14001, test_roadmap_labels.py
  14102 → 16208 on their standing entries; new entries for
  roadmap_labels.py (11857 — it crossed the cap carrying the
  resource-family rules), roadmap_rows.py (11735, the new
  pure row module) and test_roadmap_rows.py (17026 — the
  verbatim migrated-comment fixture rides in it);
  docs/roadmaps.md 17612 → 20574 on its docs entry. The
  re-save diffs are exactly those entries.

- `gameright doc roadmap` gains the door side of the adopted
  door/row triage (issue #469, part 2 of Vira's adoption
  ruling of 2026-12-13 — "Actually, fuck the pilot. Let's
  just adopt it."). The DOOR axis derives for doc/design-
  shaped items from the adopting tree's routes file
  (`design/routes.yaml`, parsed through core's one routes
  reader — the same subset discipline as the code-map, the
  same file `prove load-graph` checks), with predicted/
  measured naming identical in spirit to the row axis and
  from the same two reads (no second board pass): MEASURED
  from a cited issue's closing PR — the door whose design
  doc the diff amended, primary by door name, the rest
  satellites — and PREDICTED from the record's exception
  line, `Row: none — door:<name>`: the population the row
  grammar already names as door-keyed becomes a derived
  door. An item with neither code files nor a design doc
  derives no door and renders its area as the named
  exception class (`area: none — programme`), never a
  guessed door. `list --triage` gains the `door` axis;
  `show` names an item's door, kind and satellites; the
  `issues` drift read reports a record naming a door the
  routes file does not declare as a derivation miss. The
  row→door JOIN is a declared table in the adopting repo's
  design record: a door in `design/routes.yaml` may carry a
  `systems:` list (the code-map systems its doc governs),
  and a top-level `doorless_systems:` list records the
  deliberate no-door decisions. Where an item derives a
  row, the render names the row's governing door(s) — the
  triage-by-row group headers carry them, other lines name
  them as the item's `(join)` door. The join is checked
  like the code-map, but only once a tree declares it: from
  then on a row with no join decision fails `check` in
  plain words, as does a door naming a system the code-map
  does not declare; a tree that declares no join is judged
  on nothing here. GameRight's own routes file declares its
  join as dogfood (every one of its eight code-map rows is
  governed; the ship door joins the godot row it documents).
  New action `batch` — `gameright doc roadmap batch --row
  <system>` — assembles the row-keyed batch packet, a batch
  owner's one ingestion: the governing door's card (name,
  doc, `read_when`, the design doc's own heading digest),
  the code-map row, and the row's queue from the derivation
  (states, gates, resource markers named; done items
  counted), closing with the derivation notes so a degraded
  read names itself on the packet's face. The packet
  refuses rather than assemble half of itself: no `--row`,
  an undeclared row, no readable routes file, a join
  declaration with problems, or a row with no join decision
  — in a batch context a row is never silently doorless; a
  row declared doorless assembles without a door card, and
  says so. Landed-seam notes (the issue was filed against
  the #465 sketch): the landed `_derive_rows` seam became
  `_derive_area`, computing rows, doors and the join from
  one shared evidence pass; the batch packet stands on the
  roadmap surface (the issue's named alternative) rather
  than `look context`, whose packet stays the keyword one —
  `docs/look.md` now points at the batch packet for the
  structured read; and DD's live routes file carries 17
  doors where the issue text says 16 (the live file is the
  fixture; the derivation counts nothing). Conformance:
  `doc roadmap check` passes with zero new problems against
  BOTH fixtures — DepthDriver's live roadmap + board (12
  milestones, 114 items, 88 done, problems=0 before and
  after; DD declares no join, so the join check judges
  nothing there) and GameRight's own tree (16 items,
  problems=0, its declared join complete). DD's `issues`
  drift read is unchanged in kind (225 pre-existing drift
  lines before; the after-read adds no door-miss lines —
  DD's two live `door:story-scenes` records name a declared
  door). Growth disclosed, banked via the checks' own
  `--save-baseline` with no budget moved: roadmap.py
  158395 → 176378, definitions.py 14001 → 14614 on their
  standing entries; new entries for roadmap_doors.py
  (13563, the new pure door module) and
  test_roadmap_doors.py (16499); docs/roadmaps.md 20574 →
  23535 on its docs entry. The re-save diffs are exactly
  those entries.

- The roadmap label layer's family handling is now fully
  data-driven (follow-up to issue #465, under Vira's triage
  re-think of 2026-12-13: issue organization may re-key from
  `lane:` to GameRight's door/job routing, and the machinery
  must take a `door:` family without rework). The family set
  is declared in exactly one place — `roadmap_labels.FAMILIES`
  — and everything reads it from there: `ItemLabels` stores
  agreed values in a dict keyed by family name instead of one
  dataclass field per family, and the CLI's `--triage` choices
  are `roadmap_labels.FAMILIES` rather than a second hard-coded
  list in the command definitions. A test pins the property:
  patching the declaration to add a `door` family makes
  agreement, dispute and the taxonomy listing handle `door:`
  labels with no per-family code anywhere. No behaviour
  changes: the shipped families, the gated precedence, the
  reconciliation lines and the degradation contract are
  exactly as #465 landed them, and DepthDriver's roadmap
  `check` still passes with identical counts (12 milestones,
  114 items, 88 done, 0 problems). Growth disclosed:
  definitions.py grew on its standing file-cap entry
  (13674 → 13792, the derived choices) and
  test_roadmap_labels.py on its (12758 → 14102, the new
  declaration test), banked by re-saving the baseline with
  the check's own `--save-baseline` — the re-save diff is
  exactly those two entries, no budget moved.
  roadmap_labels.py itself was trimmed back under the cap
  (9960 bytes) and carries no entry.

- `gameright doc roadmap` derivation now reads the label layer
  (issue #465): the taxonomy labels a cited item's issues carry —
  `lane:`, `desk:` and `state:` (DepthDriver's live families) —
  derive the item's lane, desk and triage state at generation
  time, off the same whole-board read the state derivation
  (#260) already stands on. A family speaks when the cited
  issues carrying it agree on one value; two values make the
  family disputed — the item carries no value for it, and the
  disagreement is reported, never silently resolved by picking
  one. The agreed `state:` steers the item's display state in
  `list`/`show` by a stated precedence — done (the board)
  first, then gated (its gate named by the item's `needs:`),
  standing, in-flight / board-in-progress, buildable, planned —
  while the progress state the counts, percentages and badge
  stand on still derives from the board alone, so the status
  packet's mirrored reader cannot disagree about progress.
  `list --triage lane|state|desk` renders every item grouped
  by one family, with disputed families listed separately;
  `show` names an item's labels and gate. The committed
  renders (ROADMAP.md, the README block, the badge) stay at
  summary granularity, unchanged. The `issues` drift read now
  also reports the label layer — disputed families, cited
  issues missing a family their siblings carry, `state:` labels
  the board derivation contradicts (a gate label outliving
  closed work, a gated item naming no gate, buildable work
  already in progress) — and, from one unfiltered sweep read,
  issues carrying only taxonomy labels that no item claims,
  grouped by family: the holding-pen report a backfill pass
  consumes; a sweep that cannot be read is named on the
  report, never skipped silently. No schema change: labels
  live on issues, not items, and `needs:` was already the
  gate's home. When the board cannot be read, no labels derive
  either — the same source-state / UNMEASURED note covers them.
  DepthDriver conformance: `doc roadmap check` against
  DepthDriver's live roadmap passes before and after (12
  milestones, 114 items, 88 done, 0 problems); its `issues`
  read now reports the label layer's drift on the live board
  (283 items, the bulk the new unclaimed-by-family report).
  Growth disclosed: roadmap.py grew on its standing file-cap
  entry (135267 → 146152) carrying the wiring, with the pure
  rules in a new module, roadmap_labels.py (9489 bytes, under
  the cap, no entry); test_roadmap.py grew 239 bytes on its
  entry (106821 → 107060, one assertion widened to the new
  sweep call) and the new test_roadmap_labels.py stands at
  12758 on a new entry; definitions.py grew on its entry
  (13380 → 13674, the --triage flag). All banked by re-saving
  the baseline with the check's own `--save-baseline` — the
  re-save diff is exactly those entries, no budget moved, and
  every standing record's extra keys carried forward whole.
  docs/roadmaps.md likewise grew past its docs-baseline entry
  (15278 → 17612), banked the same way (the docs re-save diff
  is exactly that one entry).

- The shot protocol's consumer-side surface is generated from
  protocol.py: the `--gameright-shot-*` flag family and each
  flag's value shape, the flow keys, the flow directory, the
  `SHOT:` mark formats, and the error needles.
  `generated/shot_protocol.json` in the godot-shot package is
  that rendering, drift-checked so a hand-edit or a stale
  regeneration fails, and `gameright shot protocol-emit` writes
  the same artifact at a path the consumer declares. The
  file-cap baseline is re-saved for record.py, which shrank
  when the movie-mark pattern moved into protocol.py. Issue #284.

- Issue #284: the package record now matches the shot-protocol
  retest's discharged state. The retest the step-5 flag rename
  owed — the shot flows re-run live against a game implementing
  `--gameright-shot-*` unadapted — ran on 2026-12-08 in the
  implementing change, WhatDwellsBelow PR #74: the new game
  implements the flag family from the start, and capture (hub,
  title, dungeon, and a posed/zoomed/HUD-off hub capture),
  flows, gaps, and textsize passed against it, with `splash`
  and `fs_gate` refused plainly by name (scenes that game
  ditched by design) and two real game-side defects caught and
  fixed by the run. Three record surfaces still stated the
  retest as outstanding and are corrected to the discharged
  state: the gameright-godot-shot README's rename section,
  docs/game-setup.md's not-provided list, and the packages
  index line. Record correction only: no code changes, and
  statements that remain true (the demo trade, bake-check's
  demo-layout pairs recorded as not portable) stand untouched.

- The large-media slice-push procedure now has its docs home
  (issue #382): a closing section in docs/media.md states the
  failure it answers (a multi-GB push dying mid-sideband when
  no single file breaks the per-file limit), the precondition
  (the oversized history must be unpublished), the procedure
  step by step — sub-1 GB slice commits from a side worktree,
  the cherry-pick replay of the commits above them, the
  tree-hash verification that the replay is complete, and the
  `git reset --keep` repoint that preserves working-tree
  modifications — and the evidence it was proved on (the
  ~5.3 GB isekai-time push, 2026-12-11). The inventory that
  raised it judged it a procedure note, not a tool: it is two
  commands and a worktree discipline, and the next person who
  needs it will look in the docs while staring at a failed
  push. No code changes.

- The status report is wired up (issue #475): the packet emits
  its two clocks itself, and a new `gameright status report`
  command renders Vira's fixed template in one run, leaving the
  per-repo notable bullets as the only hand-written input. The
  packet's new `clocks` section carries the countdown to the
  nearest future deadline among the watch's declared
  `deadlines:` — a name → instant map now accepted in
  `design/status.yaml`, at the top level and per requester
  (an instant is ISO-8601 with its UTC offset, or a local time
  with its IANA zone named after it; a bare local time names no
  instant and is a config refusal) — and the span since the last
  report, measured from the requester's pre-advance watermark
  with that provenance named. No deadlines declared, every one
  past, or a first run: the clock is a named absence, never a
  fabricated zero. Beside the watermarks, the state now
  remembers each repo's last-read roadmap figures (state
  version 2; a version-1 state still reads, as an empty memory),
  the baseline the report's Roadmap Progress delta measures
  from. `status report` generates the packet through the
  packet's own code path — watermarks advance exactly once,
  exactly as a packet run's do — and renders the template from
  the fresh packet, the driver checkpoint's machine-lifted
  Active Work block (lifted, never scraped: only the lines
  under its heading, in the `- <Repo> - <work>` shape the
  driver writes), and the bullets file the config names
  (`## <Repo>` sections over `- <bullet>` lines; a repo with
  no section renders no bullets, the template's own rule). The
  `checkpoint:`/`bullets:` paths layer like the read source,
  profile over top level. Every field is sourced or the render
  refuses in plain words: the input files are validated before
  generation, so a broken checkpoint or bullets file never
  consumes a delta window, and what only the run can decide —
  a failed read, a missing roadmap section, an absent clock, a
  delta whose prior figure was never recorded — is refused
  after generation with the packet standing; that last refusal
  is self-healing, since the run records the current figure
  and the next report carries the delta. Over MCP the command
  classifies as a write, as the packet does. Tests: thirty new
  tests in core (deadline shapes, clock maths and absences,
  the state memory and its version-1 read, the golden render,
  the handler, and every refusal), plus the registry-surface
  expectations updated for the new command. Growth disclosed:
  the change grows three files standing in this tree's
  file-cap baseline and enters two new ones, banked by
  re-saving that baseline with the check's own `--save-baseline`
  under the never-up ratchet — each entry carries its
  `--allow-raise` record citing #475, and no budget moved:
  statuspacket.py 64770 → 80145, core definitions.py
  13498 → 15838, mcp.py 21915 → 22019, test_federation.py
  11251 → 11317, and new entries for statusreport.py (15924)
  and test_statusreport.py (20265). The docs/status.md
  passage likewise grew that doc past its docs-baseline
  entry, banked the same way (16080 → 21132). One surface
  deliberately unchanged: the
  `design/status.yaml` worked example in `status about` /
  docs/status.md does not grow the new keys — the about
  output's stdout budget (30 lines, pinned) has exactly the one
  line the new command's own listing consumes — so the wiring
  is documented in docs/status.md with its own worked block,
  which a test runs through the config parser.

- The deprecated $WDB_TESSERACT fallback is removed (issue #404,
  the follow-up #303 promised): `gameright shot ocr`'s
  `tesseract_exe()` now reads $GAMERIGHT_TESSERACT, then PATH —
  the legacy read and its stderr notice are gone, one full
  release (0.2.4) after the rename shipped with them. The old
  name is not read at all: a tree still setting only it gets
  the plain-words not-installed refusal, which now names only
  the places still looked at ($GAMERIGHT_TESSERACT, then PATH).
  In TesseractExeTests the legacy-fallback test is deleted;
  the primary-name and fall-through tests stay, their env
  dicts no longer setting the removed name. The file-cap
  baseline is re-saved for the two baselined files that shrank
  by these lines (godot_shot/images.py 51229 → 50630 bytes,
  tests/test_shot2.py 140022 → 139581), recorded here rather
  than hidden.

## [0.2.4] - 2026-12-12

- The MCP read/write classification catches up with the
  cap baselines (issue #442). `gameright.core.mcp.ACCESS`
  classified `prove file-cap`, `prove docs-size` and
  `prove script-cap` as plain `"read"`, but all three
  accept `--save-baseline`, which writes a baseline JSON
  into the target tree — so a read-only MCP server
  (`doc mcp` without `--write`) would let a caller write
  a baseline through any of them. The one save-aware
  entry was warnscan's. The three now carry warnscan's
  rule, a predicate keyed on `save_baseline`: a plain
  check run reads, a save run writes, and a read-only
  server refuses the save in plain words. The prove
  group's table comment names all four baseline savers
  as the group's only writers.

  The whole table was audited while it was open, in the
  #317 shape: the full 85-command registry enumerated,
  every command's arguments diffed against its rule, and
  `command_writes` probed with each argument set in turn.
  Exactly the three named commands diverge — no other
  command's rule understates a write mode. The near
  misses are recorded: `prove extract`'s `--new-module`
  names a hypothetical receiving module for a judgement
  its help text states is read-only ("it rules on the
  proposal and moves nothing"); `prove build`'s
  `baseline` is a warnscan baseline to diff against, a
  read; `prove dupes` and `prove unused` are report-only
  sweeps with no write argument at all.

  Verified: the before/after probe shows the three
  commands flipping to "writes" exactly when
  `save_baseline` is set and nothing else in the table
  moving; a live read-only MCP server refuses a
  `--save-baseline` call through all four savers (and
  writes no file), while a plain `prove file-cap` run
  still answers. A pinning test joins
  `ClassificationTests`: all four savers read without
  the argument and write with it. One bookkeeping
  consequence, on the record: the new pin names
  docs-size and warnscan in a suite file, so the #310
  coverage map's named reasons for those two commands
  went stale the moment the pin landed — the map's own
  test failed on exactly that, and the two reasons are
  removed here (their behaviour is now suite-referenced
  by the pin as well as carried where the reasons said).
  Judged: ship: yes —
  the MCP server's behaviour changes for write-mode
  calls: a read-only server now refuses the three
  baseline saves it previously let through; plain check
  runs and `--write` servers see no change.

  File-cap disclosure: this repo's baseline is re-saved
  in this change with the check's own --save-baseline —
  exactly two numbers, both this change's own growth:
  core's mcp.py 20863 → 21076 and core's test_mcp.py
  11704 → 12520. No cap or budget changes; the
  10,000-byte cap stands. The generated surfaces are
  untouched (catalogs check passes): the classification
  lives only in the server, not in the registry the
  surfaces render.

  This entry also carries a reset declaration, and says
  why, as the scheme asks: it landed (PR #447) while the
  0.2.4 completion release (PR #448) was in flight, and
  releases as exactly 0.2.4 with the rest of that pool —
  the version already stamped and already heading
  CHANGELOG.md, which no bump can derive.

## 0.2.4 — 2026-12-12

- Repair: the changelog audit gate landed in PR #444 was never
  valid — the job's `if:` expression sat in an unquoted YAML
  scalar, so the ` #` inside it started a YAML comment and the
  expression reached GitHub truncated mid-string. Every push
  since has recorded a failed audit run with zero jobs: the
  workflow could not start, so no push was audited at all. The
  expression is now a double-quoted scalar and parses whole.
  Caught by reading the audit runs after the merge instead of
  trusting the green PR: the run for PR #444's own merge push
  failed with no jobs, the signature of an unparseable workflow.

  This entry also carries the pool's reset declaration, and
  says why, as the scheme asks: it makes this release take
  exactly 0.2.4. PR #443 stamped the 0.2.4 line and assembled
  its first forty-three entries, but the tag gate refused to
  place the tag while this pool's five entries were still
  landing — a release leaves no entries pending. The version
  is already stamped and already heads CHANGELOG.md, so no
  bump can derive it; the declaration names it outright, and
  this pool assembles into 0.2.4 above the section PR #443
  wrote, completing the one release.

- The changelog push audit no longer re-checks PR merges (issue
  #333, Cutter CI audit S6). The same `doc changelog check` ran
  three times over a merged change: as the PR gate, as the push
  audit on the merge push, and inside release-tag's detection.
  The audit's job gate now skips a push whose head commit is a PR
  merge commit — the PR gate already proved that change set, so
  the audit run only re-proved it (14 audit runs on 2026-12-10
  re-checked merged PRs). Direct pushes — the audit's reason to
  exist — still run it in full, and release-tag's own validation
  of a merged release PR is unchanged. The audit paragraph in
  changelog/README.md now says the audit covers pushes that did
  not arrive through a PR.

- Cap baselines for the two cap checks (issue #338).
  file-cap's size baseline (#283) covered its size debt
  only: duplicate basenames failed forever, however long
  they had stood, and the Godot toolset's `script-cap` had
  no baseline mode at all — a tree adopting either check on
  the honest path (measure first, publish the baseline,
  then ratchet) could not wire the instrument itself as
  the gate, and had to reinvent the ratchet outside it.

  The baseline file now carries the dupe debt beside the
  size debt: a `{"dupe", "paths"}` record names a duplicate
  basename and the paths it stands at, written by
  `--save-baseline` alongside the `{"path", "bytes"}`
  records and judged by the same split — a recorded dupe
  standing at exactly its recorded paths is standing debt;
  a dupe the baseline never recorded, or a recorded dupe
  that gained a path, is new debt and fails; a recorded
  dupe whose paths shrank, changed, or resolved is stale
  until the baseline is re-saved, so the file only ever
  shrinks. file-cap judges its dupes against the baseline
  whenever one stands (a sliced `--type`/`--limit` run
  still never consults it), and a save run now mints both
  halves and passes. `script-cap` gains the same surface:
  `--baseline` / `--save-baseline` over
  `design/script-cap-baseline.json`, ratcheting its
  oversize scripts and duplicate basenames the same way.
  Its strays are never baselined — a stray is a placement
  error, not standing debt — and a `--limit` override,
  which judges under a different cap than the baseline
  records, never consults or writes one (and saving one
  with an override is refused in plain words, mirroring
  file-cap's slice refusal). The shared machinery lives in
  `gameright.prove.baselines` beside the size ratchet;
  docs-size's own baseline grammar is untouched.

  Verified with a before/after probe in the #317 shape
  over fixture trees: file-cap's save and judged runs and
  script-cap's surface diverge from the old code only
  where the issue asks — a baselined dupe acquits, and
  script-cap answers its new arguments; every no-baseline
  verdict, row, and field is byte-identical. One pinned
  test from the #283 landing (`test_dupes_are_never_baselined`)
  is replaced by the new behaviour's pins, on the record:
  the save verdict for a dupe-carrying tree goes from FAIL
  to PASS because the save now baselines the dupes too.
  Judged: ship: yes — for a tree with a standing baseline,
  file-cap's verdict on baselined dupes changes from FAIL
  to PASS, and script-cap's verdicts ratchet where they
  never could before; trees without baselines see no
  change.

  File-cap disclosure: this repo's baselines are re-saved
  in this change. design/file-cap-baseline.json moves five
  numbers, each this change's own growth — baselines.py
  enters at 15205 (the cap-baseline helpers carried it over
  the cap), godot/prove.py 18633 → 23746, godot's
  test_prove.py 16069 → 21337, filecap.py 12683 → 13711,
  prove's test_file_cap.py 38382 → 41967 — and
  design/docs-baseline.json moves one: docs/prove.md
  18940 → 19602 for the baseline section's new passage.
  No cap or budget changes; the 10,000-byte cap stands.
  The generated surfaces (catalog, MCP tool list, showcase
  site) are regenerated from the tree's registry, which
  still counts 85 commands.

- `gameright setup ci` now earns the routing surfaces
  (contracts, load-graph) from the doors a tree's
  `design/routes.yaml` actually declares, not from the
  file's mere presence (issue #339). routes.yaml is also
  the one place the caps layer reads `code_roots` /
  `file_types` from, so a tree that declared the file for
  the caps alone — the WhatDwellsBelow game repo's
  position, its defaults matching none of its layout —
  was handed a generated load-graph job it could not pass
  without the full doors adoption it had declined on the
  record, and its options were all lossy: adopt the doors,
  leave the workflow stale, or hand-remove the job and
  watch the drift read stop meaning anything. Now a routes
  file with no doors section, an empty one, or a misshapen
  one earns neither routing surface, while a tree that
  declares doors gets both jobs exactly as before; every
  other surface's detection is unchanged, and the checks
  themselves are untouched — `prove load-graph` judges a
  caps-only tree's docs exactly as it did when run by hand.
  Detection and the check now agree on the doors shape:
  a non-mapping doors section is no doors to either.
  Pinned in the cisetup tests over both tree shapes: the
  caps-only tree (code roots plus an unrouted design doc)
  detects file-cap alone, and the doors tree detects the
  same surface set it did before this change. The
  file-cap baseline is re-saved for the two files that
  grew (cisetup.py 35747 → 36981 bytes, test_cisetup.py
  29565 → 31396 bytes).

- Shot movie's two field defects are fixed (issue #389, found
  in the Video B timelapse captures: the Automated Playtest AI
  could not be driven under `gameright shot movie`). First, a
  movie run now tells the game's driver it is a movie:
  `capture_argv` appends `--gameright-shot-movie=1` whenever
  the run records through the movie maker. The flag is a
  contract, recorded in the godot-shot page, the package
  README's flag family, and the setup guide: on a movie run
  the driver keeps the scenario scene as the scene tree's
  `current_scene` — a direct child of the root viewport, which
  is what the movie maker records — and never reparents it
  into the capture SubViewport the stills shape uses. The
  reparent clears `current_scene` (the engine accepts only a
  direct child of the root there; probed on Godot 4.7.2 before
  editing: after the mount `current_scene` reads null), so
  every game system keyed on `current_scene` — the playtest
  gate reading the current scene's `data` is the field case —
  could never engage, while GameRight reported PASS over the
  frozen session. Stills keep the mount; the flag is the only
  behaviour change, and a driver that ignores it records
  exactly what it recorded before.

  Second, a movie run's full engine output is no longer
  discarded. The run log carried only the SHOT extract, so the
  game's own lines — a gate probe's readings, the engine's
  narration of its state — survived nowhere. `_write_run_log`
  now accepts the run's full output and, for movie runs (the
  refused, lenient, and passing exits alike), keeps it
  verbatim in a sibling `<stamp>-shots-engine.log`, named in
  the run log's body; other commands' records are unchanged.

  The file-cap baseline is re-saved for the three files that
  grew (driver.py 18896 → 19637 bytes, record.py 55272 →
  55431 bytes, test_shot2.py 136822 → 140022 bytes). The
  docs-size baseline is likewise re-saved for one deliberate
  growth: docs/godot-shot.md stood 28 bytes under its tier
  budget, and the movie contract recorded there carries it to
  12900 bytes, now baselined.

  Proof is a live reproduction, not a paraphrase: a real-Godot
  fixture (tests/test_movie_fixture.py) whose driver boots its
  scenario scene through the engine's scene change and mounts
  it for stills, and whose gate reads `current_scene` the way
  the game's playtest gate does. Before the fix the same
  fixture under the production CLI showed the gate reading
  `scene=none data=0` for the whole scenario segment while the
  run reported PASS, and no engine log existed; after, the
  gate reads `scene=Dungeon data=1`, and again `data=1` after
  the game's own mid-movie scene change, with the engine log
  kept and named. The argv flag and the engine log's keeping
  (on pass and on refusal) are pinned with fake-Godot tests in
  test_shot2.py as well.

## 0.2.4 — 2026-12-12

- New command: `gameright media animatic` — the animatic
  assembler, piece 3 of the panel-book package (issue #379),
  generalised from the Video A novel build's hand-rolled film
  stage and pulled forward so Video A's film assembly is a run,
  not a build, when the book passes review.

  A panels manifest (the novel's FINAL-MANIFEST shape
  `{panel_id: image}`, or an ordered list of image paths /
  `{id, file}` objects) plus a dwell map (`{panel_id: seconds}`)
  assembles into an MP4: each panel held for its dwell under a
  slow push-in (1.0 to `--zoom`, default 1.07), hard cuts between
  panels, and a white gutter-flash where an optional pages map
  (`{panel_id: page}`) says the page turns. An optional
  sound-design cue sheet places audio cues at panel or film-time
  anchors, with per-cue gain and fades, over silence. There is no
  music window: the hand-rolled build muxed a score under one
  span, which was Video B's shape; Video A carries sound design
  only, so the feature is absent rather than switched off.

  The second output is a timeline manifest (JSON, beside the
  film unless `--timeline` says otherwise): per panel its file,
  dwell and film start/end; per flash its span; per cue its
  anchor and whether it was placed. Every refusal is plain words
  before any rendering — an empty panel list, a panel with no
  file or no dwell, a pages map naming an unknown panel, a cue
  anchored to an unknown panel or beyond the film's end. A cue
  whose file is missing or unreadable is not a refusal: the film
  is built, the cue is named unplaced with its reason in the
  manifest and the result lines, and the result is a FAIL,
  because the delivered film is not the specified one.

  The code stands in three modules along its natural seams:
  `animatic_plan` (the inputs validated and the timeline laid
  out in frames, no ffmpeg), `animatic_render` (the ffmpeg work),
  and `animatic` (the command itself). Registry surfaces
  regenerated (85 commands); the media suite gains
  `tests/test_animatic.py`; the standing registries of the
  command list name the new command — the media group's list in
  test_media.py and the root suite's standalone-package test,
  and core's MCP access table classifies it (`media animatic`
  writes: the film and its manifest) — and the file-cap baseline
  is re-saved for the two baselined files that grew by those
  lines (test_media.py +12 bytes, core's mcp.py +112), recorded
  here rather than hidden.

- The benchmark/showcase minors from the Cutter function
  sweep (issue #325, GR-06-10) land together. In
  `benchmarks/runner/record.py`, the three token medians —
  `median_total`, `median_input`, `median_output`, each the
  same four lines over a different field — are one
  field-parameterised helper (`_median_field`) with the three
  names kept as its thin views; `median_duration`, whose
  shape genuinely differs (it filters out missing values),
  is untouched. In `tools/showcase.py`, `main` no longer
  re-reads and re-parses `generated/catalog.md` after
  `build()` already parsed it: build's workhorse
  (`_build_site`) also returns the parsed catalog groups and
  the catalog's producer stamp, `main` takes the command
  count from the groups and --check compares page stamps
  against that stamp, and `build()` keeps its existing
  two-value return for its other callers.

  Repo-internal tooling only — neither file ships in a
  distribution, and no output changes: the rendered
  SUMMARY.md is byte-identical before and after (sha256
  a70b8a38…), a full showcase generation is byte-identical
  (aggregate sha256 40d30e64…), `showcase --check` passes
  with the same counts, and a probe of the unified median
  helper against the old formulas over empty, single-row,
  and even/odd-count row sets agrees on every case. Judged
  ship: no on that basis — nothing a shipped surface
  renders or reports has changed.

- The shipped 0.2.0 section of CHANGELOG.md no longer names a
  release that never shipped (issue #290, from the Cutter SSOT
  audit). Three entries described a change as riding the
  "0.1.7 pool" — the pending pool's name when they were
  written. The version reset settled before the cut derived
  0.2.0 from that pool instead (base 0.1.6, largest bump
  minor, Vira's Option A), so no 0.1.7 ever shipped, and a
  reader mining the canonical record for when a fix landed
  would extract a wrong answer from the source of truth
  itself.

  The prose is corrected in place, one token in each of the
  three sentences, and nothing else in the section moves.
  Two are the #165 file-cap fix: "the fix rides 0.1.7" now
  reads "the fix rides 0.2.0", and "(in the 0.1.7 pool;
  published 0.1.6 still carries the defect)" now reads "(in
  the 0.2.0 pool; ...)". The third is the identical defect —
  the same never-shipped pool name in the same shipped
  section: the roadmap-currency entry's "its change rides
  the unreleased 0.1.7 pool" (the sample-project change,
  filed as #222) now names the 0.2.0 pool it actually rode.
  Each entry's substance is unchanged.

  A sweep of the whole CHANGELOG backs the narrow scope:
  every other version token in the file names a release that
  shipped (0.1.0–0.1.6, 0.2.0–0.2.3, and the v0.1.5 / v0.2.2
  tag references); 0.1.7 was the only stale pool name in the
  record. The derivation reads only the top heading, so the
  edit moves nothing mechanical — the doc suite's changelog
  tests and the changelog-entry check stand as the proof.
  Outside the CHANGELOG, the string survives only in
  benchmarks/results/results.jsonl session notes ("one more
  datum for why 0.1.7 matters") — contemporaneous notes in an
  append-only measurement log, not the version record; they
  stand as recorded and are not rewritten.

  Bookkeeping only — no tool behaviour changes.

- The clone scan's duplicated production blocks are worked
  (issue #297, Cutter Phase 0 row F-019). The scan stood at 424
  duplicated lines in 29 identical-text groups on this tree; it
  now stands at 106 lines in 8 groups. Where the copies were the
  same truth, the truth now lives in one home and the callers
  import it: the routes-file preamble and the per-line subset
  classification in `gameright.core.found` (`_routes_data`,
  `_content_line`, `_folded_block`), the CI job setup steps in
  `core.cisteps` (`_job_setup_steps`), roadmap's citation
  reading, the status packet's summary-or-problem refusal,
  codemap's unlistable refusal, godot_shot's JSON-object load
  (`_load_json_object`) and PNG-read refusal, lint's GDScript
  file preamble, ship's not-a-project / no-Godot /
  prepare-output / not-ready shapes, img's one-input preamble
  (`_ready`), the Decided template record shared by starter and
  scaffold, clip's failure shape, prove's baseline fields, and
  the godot_qa sweep thresholds as named constants in
  `godot_qa.dupes`. Where a duplication is deliberate, the
  deliberateness is now recorded at the site: godot_qa's two
  `code_of` readers (string positions vs name counting),
  imgops' stdlib montage vs imglib's Pillow montage
  (standalone-install isolation: godot-shot depends on
  gameright-core only), and promo's Pillow-only `resize_rgba`
  twin (media installs without imglib), whose docstring also
  names its real divergence from geom's — Pillow's integer RGBa
  BOX pipeline instead of the float box average. godot/prove's
  threshold literals are recorded there as a deliberate mirror
  of the kit's constants (the kit is imported lazily, so they
  cannot be referenced). No behaviour changes for any input: a
  94-entry probe battery over the touched surfaces (routes
  consumers, folded-block parses and renders, CI workflow
  renders, signatures, ship/lint/img preambles, the godot_shot
  CLI loaders, the codemap refusal, the status packet sections)
  is byte-identical before and after; the one probe entry that
  moved is prove file-cap itself, whose subject is this tree's
  own file sizes. All nine test suites pass, `generate --check`
  passes with the identical registry stamp, and the generated
  surfaces are byte-identical. The file-cap baseline is
  re-saved with the check's own flag: six files bank shrinks
  (ciworkflow.py −851, cisetup.py −311, record.py −227,
  scaffold.py −173, look.py −95, ship.py −40 bytes) and
  eighteen grow, the growth being the new shared helpers and
  the deliberateness records this issue asks for (found.py
  +1074, dupes.py +624, unused.py +517, graph.py +462,
  promo.py +439, prove.py +420, imgops.py +359, prove/prove.py
  +329, geom.py +279, starter.py +247, clip.py +188, lint.py
  +148, extract.py +108, images.py +107, codemap.py +91,
  statuspacket.py +85, roadmap.py +22, img.py +21 bytes). No
  cap or limit moves. ship: no — behaviour-identical internal
  deduplication plus comments; no shipped surface changes.

- Issue #310 (Cutter F-100): the per-command test-coverage
  map now exists in one place — the root suite's
  tests/test_command_coverage.py builds it from the test
  sources of the combined suites (root + every package
  suite) and asserts the claim it makes measurable: every
  one of the registry's commands is test-referenced.

  A reference is a name in one of the three forms the
  suites use: the command id as a string, the argv pair of
  a CLI dispatch, or the MCP tool name. Files are classed
  by role: the root package guards pin each distribution's
  standalone registry by listing its ids, so a reference
  there proves the command registers, not that it behaves;
  every other test file is a suite file. Measured before
  editing: all 85 commands are named somewhere, but 19
  were guard-only — named by no suite file. The map test
  fails on any command named nowhere, and on any
  guard-only command carrying neither a suite reference
  nor a named reason.

  Seven of the nineteen got the dispatch tests the issue
  prescribes, each in its own package suite over the
  fixtures already there: lint split (with a plan), lint
  move (--list-cluster), lint requal (rewrites the
  fixture), ship mips (--check FAILs, then the write
  flips), doc new (all three scaffold legs through the
  real CLI), media sfx (the wavs land), and shot flows
  (the survey line through the real CLI). The other
  twelve carry named reasons in the map module, each
  stating where the behaviour is in fact carried — the
  function-level suite that drives the workhorse the
  handler adapts (changed_list, build_gate, gd_load,
  warnscan, the extract engine, the facade/scripts/stat
  readings, docs_size, catalogs, the selftests discovery
  and classification tests), and, for the prove family,
  the generated CI workflow's prove-prove run over this
  tree on every PR. The reasons are pinned current by a
  test: a reason for a command that has gained a suite
  reference, or that no longer exists, fails — so the
  reasons cannot silently outlive their truth.

  The map measures named references, not depth of
  exercise, and says so in its docstring: what it refuses
  is invisibility. The map file excludes itself from its
  own scan (its strings are the apparatus, not
  references). Run directly, the file prints the full
  map before the tests run.

  ship: no — test-only change; no shipped behaviour
  changes. Verified: the root suite (98 standing tests +
  the map's 3), doc 418, godot test_lint 47 and test_ship
  68, godot-shot test_shot 61, media suite green — every
  new dispatch test passes, and the map test failed with
  exactly the seven untested commands named before they
  were written.

  File-cap disclosure: the baseline is re-saved in this
  change with the check's own --save-baseline, exactly
  five numbers moved, all of them the new dispatch
  tests' homes: test_scaffold.py 18568 -> 19503,
  test_shot.py 37208 -> 37719, test_lint.py 27003 ->
  29032, test_ship.py 45439 -> 46206, test_media.py
  90395 -> 90905. The map module lives in the root
  suite, which the file-cap roots (packages) do not
  cover. No cap or budget changes.

- The GR-01 residual merges in gameright-core (issue #319).
  `generate.stamp_problems` was a three-line flattening of
  `_stamp_report` that only tests called — production's check
  path uses `_stamp_report` itself — so the wrapper is gone and
  the producer-stamp tests exercise `_stamp_report` directly.
  `deps.load_manifest` was a three-line read-plus-parse that no
  production caller used (`load_manifests` aggregates through
  `parse_manifest` itself); it is gone, its module-doc bullet now
  names `parse_manifest`/`manifest_path`, and the deps tests
  parse the manifest files they mean. Six test functions whose
  assertions a named sibling already pinned are folded into
  those siblings, each unique datum carried in as a case or
  control: the empty-tag-list base case into
  `test_base_prefers_changelog_over_tags`, the real-date
  assemble as the garbage-date test's control, the clean-tree
  load as `test_load_entries_skips_...`'s control (its `next`
  half was already pinned verbatim by
  `HandlerTests.test_next_via_cli`), the load-graph membership
  into `test_code_map_surface_is_the_map_file`'s exact-set
  assertion, the truncated-stamp inequality into
  `test_check_fails_on_a_truncated_regen_...` as its premise,
  and the direct `known_jobs` call into
  `test_missing_job_lists_known_jobs_as_info`. No behaviour
  changes for any input: a pre-edit probe verified both
  wrappers return exactly what the real entry points produce
  across the fixtures, and the core suite stands at 478 tests
  (484 less the six folded) with every assertion preserved.
  The file-cap baseline is re-saved with the check's own flag:
  five files bank shrinks (generate.py −205, test_cisetup.py
  −172, deps.py −93, test_changelog.py −49, test_generate.py
  −45 bytes) and one grows — test_deps.py +112 bytes, the
  direct cost of the repoint: `parse_manifest` plus the
  read-text idiom production itself uses is longer at five call
  sites than the deleted wrapper's name was. No cap or limit
  moves. ship: no — internal cleanup only; no shipped surface
  changes.

- imglib.key's dead constants are dropped (issue #410): WAND_DIST,
  TIGHT_DIST, and MATTE_CUT were referenced nowhere — their live
  successors are the literals 48.0 (remap_plate's wand_dist) and
  12.0 (plate_mask's tight) — and remap_plate's inert min_amount
  parameter, which was accepted and echoed into the info dict but
  applied to no pixel decision, is gone with its two info-dict
  echoes. The constants record (docs/img-keyer-plate-constants.md)
  no longer lists the dead entries; the live values they shadowed
  are recorded with the helpers' tuned values. The golden keytest
  is byte-identical: no keyer behaviour changed.

- The CI tests job's install chain derives its membership and
  order from the tree instead of listing them by hand (issue
  #372). The chain was eight steps, one per package, each
  hand-written: a hand-listed copy of the package set inside
  the workflow, of the same kind issue #336 removed from
  publish.yml. A new package directory joined the
  independence matrix by existing (its membership comes from
  the list-packages job) but got no install step here until
  someone wrote one, so its suite ran alone and never in the
  integrated run.

  The eight steps are now one step. Membership is every
  packages/*/pyproject.toml — the list-packages derivation —
  and the order is a topological sort over the GameRight
  dependencies each package declares in its own pyproject,
  with an alphabetical tie-break so the order is
  deterministic. The step prints each package's declared
  GameRight deps as the reason for its place, then installs
  the packages in that order and the metapackage last, as
  before. The ordering is not ceremony: pip installs each
  package from its directory, and a package whose declared
  GameRight deps are not yet installed sends pip to the index
  for the published dists — same version numbers, different
  code — so the declarations, not a list in the workflow, are
  what keep the job testing this tree. A dependency cycle
  among the declarations fails the step in plain words naming
  the stuck packages.

  The per-step comments the old chain carried were real
  reasoning, and the fix keeps it visible rather than
  deleting it: the facts that are declarations (who depends
  on whom, img's third-party deps living in its own
  pyproject rather than deps.toml) are read from the
  pyprojects by the derivation itself, and the two facts that
  live in no pyproject — why order matters (the published-dist
  trap, PR #59) and gameright-godot-shot's lazy runtime reach
  into gameright-media, which is not a declared dep and does
  not order the chain — stand in the step's comment, where
  the chain is defined.

  Derivation, demonstrated on a scratch copy of the tree
  (not committed): adding a synthetic tenth package,
  gameright-synthetic, declaring deps on gameright-core and
  gameright-godot, put it in the derived order last — after
  gameright-godot — with no edit to the chain; and declaring
  a cycle (gameright-godot depending back on it) made the
  derivation refuse in plain words naming both stuck
  packages. On the real tree the derived order is
  gameright-core, gameright-doc, gameright-godot-shot,
  gameright-img, gameright-look, gameright-media,
  gameright-prove, gameright-godot — every package's declared
  GameRight deps ahead of it, as the hand chain had them in
  substance.

  CI internals only: no shipped tool changes behaviour, so
  ship: no. One neighbouring hand-list observed and left
  standing, named here rather than silently absorbed: the
  aggregated suites step (issue #331) still names the nine
  suites and their directories itself; deriving that list is
  a separate question from the install chain this entry
  closes.

- The GR-02 merge clusters land (issue #314, from the Cutter
  function sweep): duplicated code the sweep verified as copies
  now has one home each, with behaviour proved unchanged.

  - The identical `_fail`/`_pass` Found wrappers carried by six
    modules (patch, tasks, tunables, scaffold, roadmap, lint)
    are hoisted into `gameright.core.found`; the four registry
    handlers of the patch ≡ task twin shape — patch, task, and
    the same-shaped tunable and roadmap handlers — now run
    through found's one `_action_result` adapter, with roadmap's
    --subgroup → `group` rename carried as an explicit alias.
  - roadmap.py's boilerplate consolidates: the three identical
    `*_insert_at` helpers become one `_insert_at`; `_do_pillar`
    and `_do_milestone` inline into the dispatch as the
    `_do_group` calls they wrapped; `_issues_info`/`_sync_info`
    share one degraded-read INFO builder; the pen phrasing
    triplicated across the progress line, the list header and
    the check header is built once by `_pen_phrase`; and
    `_roadmap_doc_pillars`' near-copy of the milestone document
    becomes one shared document skeleton (`_roadmap_doc_body`)
    that both modes feed their table rows and sections.
    (`items_of`/`items_of_group` are not merged: #312 had
    already dissolved that duplication into one-line index
    reads, verified against the tree.)
  - codemap's four hand-rolled tick-resolution walkers
    (row_paths, _iter_ticks, listed_file_paths, _sweep_resolved)
    become one resolver, `_resolve_ticks`. The walkers were not
    perfectly identical — listed_file_paths passes folder ticks
    over entirely (they set no folder context there) where the
    others let a folder tick name itself and set the context —
    and the resolver carries that divergence explicitly as its
    `folder_ticks` switch rather than flattening it.
  - The doc group's three hand-rolled markdown-table parsers
    become docio's shared `table_cells`/`table_pair`; the pair
    parser keeps codemap's fold of a 3+-cell row into the right
    cell verbatim.
  - test_roadmap.py's byte-copied helpers consolidate:
    `assertRefused` lives once in a RefusedCase mixin both
    parser classes take, and `run_issues`/`run_sync` live once
    on TreeCase.

  Equivalence was probed before and after, per cluster: a
  218-point battery over renders (both modes, the repo's own
  roadmap included), edit actions, handlers, the gh-seam
  issues/sync paths, walker cells and table texts is
  byte-identical; `table_pair` matches the retired ROW_RE on
  14,274 generated lines and the resolver matches the four old
  walkers on 3,615 generated cells, zero divergences. All nine
  package suites plus the root suite pass.

  Repo-internal cleanup only — no shipped behaviour changes.
  The file-cap baseline is re-saved with the check's own flag:
  seven files bank shrinks (patch, roadmap, scaffold, tasks,
  tunables, test_roadmap, lint) and two record disclosed
  growth — found.py (+1,065 bytes: the hoisted wrappers and
  the adapter live there now) and codemap.py (+287: the
  resolver and its divergence note). No cap or budget moved.

- Issue #302 (Cutter F-088): the Pages export is now
  failure-atomic. `run_export`'s steps write to the project —
  the mips flip rewrites .import sidecars and the export
  strips the godot_ai autoload line from project.godot — and
  they used to write to the user's tree, with snapshots
  restored in a finally block afterwards. A probe over the
  old code showed the restore discipline failing three ways:
  a hard kill mid-flight left the tree in the exported state
  (nothing runs after SIGKILL), a sidecar deleted mid-flight
  was silently never restored (the export still reported
  PASS), and project.godot deleted mid-flight made the
  restore itself raise out of the command. The pipeline now
  runs in a scratch copy of the tree (shutil.copytree,
  symlinks preserved) and the tree itself is never written,
  so a failed, interrupted or killed export leaves it
  byte-unchanged by construction; the restore branch the
  issue offered cannot promise that, because no in-process
  restore runs after a hard kill. The postexport stamp still
  reads the real tree (its music declaration, its version
  label) and writes only to the export folder. A scratch
  folder that cannot be created or filled FAILs in plain
  words before anything runs (failed_step=prepare-scratch).
  ship: yes — the export's failure behaviour and its closing
  report line change on a shipped surface ("import sidecars
  restored=N" becomes "tree untouched: the pipeline ran in a
  scratch copy of the tree"); a successful export's folder,
  stamp and step lines are unchanged.

  The pins moved with it: a new ExportAtomicityTests class
  carries the issue's test — a subprocess export killed with
  SIGKILL mid-flight, the tree asserted byte-unchanged —
  plus the two mid-flight deletion probes as regression pins.
  The existing full-run and failed-export tests keep their
  assertions; their comments now name the scratch copy
  instead of the restore. docs/godot-ship.md's export bullet
  says the same.

  File-cap disclosure: the baseline is re-saved in this
  change with exactly two numbers moved — ship.py grows
  66644 -> 67592 (the scratch-copy block, its two plain-words
  failure paths, and the docstring record, trimmed first;
  measured against current main, which PR #429's merge
  brought under this branch) and test_ship.py grows
  40290 -> 45439 (the atomicity tests the issue prescribes).
  No cap or budget changes; the 10,000-byte cap stands. The
  docs-size baseline banks a shrink in the same change:
  docs/godot-ship.md's reworded bullet ends at 13323 bytes
  against the recorded 13332.

- The file-cap doctrine now stands where the mechanism is
  met (issue #395). docs/prove.md's file-cap entry stated
  the check and its per-type limits with no purpose, no
  scale, and no ratchet rule; the entry now carries the
  doctrine in full — the cap's purpose is agent ingestion
  (Vira's words, quoted: 'It's to ensure documents stay
  under a size threshold that's easy for agents to ingest.'
  'It's not to catch unexplained growth.'), the 10,000-byte
  default is the demo BOT.md's ship floor, baselines ratchet
  down toward the floor and never up, and a file over its
  cap is answered by cutting the file at zero assertion or
  functionality loss, never by raising the limit. The setup
  guidance (docs/setup.md, the `setup starter` section)
  states the same doctrine briefly at the point where the
  starter's caps are declared, in its own words, and points
  at prove.md for the full statement.

  Docs only — no shipped tool behaviour changes. One
  disclosed consequence: docs/prove.md already stands in
  design/docs-baseline.json as recorded debt over its tier,
  so the doctrine paragraph grows that entry, and the docs
  baseline is re-saved for docs/prove.md alone (+597 bytes,
  the paragraph itself); the tier budgets are unchanged, and
  the baseline diff is the record, as with the file-cap
  re-save in the animatic entry.

- The godot toolset's GR-03 rewrites land (issue #318, from
  the Cutter function sweep): each repeated computation in
  the named functions now happens once per run. lint's
  `line_of` callers in loops use a line-start index built in
  one pass (`_line_starts`/`_line_at`); `auto_syms` runs its
  `find` once per name instead of twice; `_qualify_text`
  computes `kinds()` once and keeps it valid across its
  insertions instead of re-lexing the text per symbol.
  gates' `_run_smoke_phase` shares `_run_godot`'s runner
  (`_run_cmd`) instead of re-implementing it — the only
  difference was the xvfb prefix, which is in the argv.
  ship's `_patch_service_worker` loses an if/else whose two
  branches assigned the same value. graph's `Script.owner_of`
  and `inner_at` bisect span indexes built once in `__init__`
  instead of scanning every span per line, and unused's
  `dead_aliases` scans each file once per file instead of
  once per line per alias.

  Verified before landing with an equivalence probe: the
  old and new code ran over the fixtures plus a shape
  battery (line numbers at every position, qualify cases
  across code/comment/string/triple-quote/escape shapes,
  seven auto_syms project shapes, nine service-worker
  shapes, fake-exe runner cases, owner/inner lookups at
  every index of ten script shapes, eleven dead-alias
  trees) and every output was byte-identical, and the godot
  suite is green.

  One convergence on an input no valid caller produces: a
  smoke phase whose Godot executable vanishes between the
  `godot_bin` check and the run used to crash the gate with
  the OS error; through the shared runner it now reports
  that phase FAIL with the error in the run's output — the
  shape `_run_godot` has always returned for the same
  condition. Every run whose executable exists behaves
  exactly as before, so no shipped behaviour changes:
  ship: no.

  File-cap disclosure: the baseline is re-saved in this
  change with exactly five numbers moved. Two shrinks are
  banked (gates.py 44732 -> 44300, ship.py 66725 -> 66684)
  and three baselined files grow by the size of the indexes
  and hoists this issue mandates (lint.py 64468 -> 65383,
  graph.py 79464 -> 80231, unused.py 24674 -> 25108). No
  cap or budget changes; the 10,000-byte cap stands. (The
  unused.py figures are read against current main: #316
  landed while this change was in flight, the merge took
  its VIRTUAL import cleanly, and the baseline was
  regenerated on the merged tree with the check's own
  --save-baseline, never hand-merged.)

- A ground-truth case for the keyer (issue #304, F-091). The
  golden keytest's truths are the keyer's own output, so the set
  detects drift, not correctness: a systematically wrong keyer
  passes its own goldens forever. `tests/test_groundtruth.py`
  adds a scene built only from the compositing equation — a flat
  magenta plate, an opaque disc, a same-paint ring at a known
  alpha of 0.45, an opaque slab — whose correct keying is known
  by construction, before the keyer runs. The keyer passes it:
  the plate is identified exactly, opaque paint and plate key
  exactly (alpha 255 with the paint's own RGB; all-zero RGBA),
  a hard edge steps at the constructed boundary pixel, and the
  ring's partial alpha is recovered within the keyer's documented
  noise floor (the bound is computed in the test from the run's
  own sigma and the matte module's NOISE_K). The module
  docstring of `tests/test_keytest.py` now records what the
  golden set can and cannot prove, and the new test's docstring
  records its own limits (flat plate, two paints, no noise or
  JPEG: correctness on drifting or textured plates stays
  unproven, only drift-pinned). No keyer code changed, no
  golden or truth was regenerated, and no file-cap baseline
  moved — both test files stay under the 10,000-byte cap.

- The two hand-maintained mirrors from the Cutter function
  sweep (issue #298, F-084) were evaluated for derivation
  from registry metadata, and both stay hand-kept — the
  reasons are now recorded in the modules themselves, with
  the existing test pins as the accepted guards. No code
  changes: the diff is docstrings and comments only.

  mcp.py's ACCESS table (the MCP server's read/write
  classification) cannot be derived: twenty-six of its
  eighty-five rules are predicates over argument *values* —
  which `action` a doc verb is given, whether a writer's
  `--dry-run` / `--check` escape hatch is set — and a
  registry definition declares an argument's shape, never
  which of its values write; that is handler semantics the
  registry does not carry. A declared access class could not
  express the predicates, so derivation would split one
  classification across two sources and still leave a hand
  table behind; and a defaulted metadata field could pass a
  new command silently, where the hand table plus the
  test_mcp.py pin against the full registry fails loudly.
  The classification stays in the module whose read-only
  posture it is.

  registry.py's GROUP_PROVIDERS cannot be derived from
  entry-point discovery either: discovery sees only
  *installed* distributions, and the table exists for the
  opposite case — naming what to install for a group a
  partial install does not carry, where a derived table
  would have no entry at all. Its order is also a
  preference judgement discovery cannot express
  (gameright-look and gameright-godot both serve "look";
  which one the CLI recommends is a choice, not a fact).
  The federation tests pinning the table against discovery
  in both directions remain the guard.

  Verified before landing: both files' compiled code is
  AST-identical before and after (docstrings stripped), a
  behaviour probe over every registered command —
  `command_writes` across a thirty-dict argument battery,
  the ACCESS key set, GROUP_PROVIDERS and `group_provider`
  — hashes identically before and after, and the full
  nine-suite local loop (2,052 tests) stays green. No
  shipped behaviour changes: ship: no.

  File-cap disclosure: the baseline is re-saved in this
  change with exactly one number moved — mcp.py grows
  19836 -> 20863, the size of the recorded evaluation in
  its docstring and the ACCESS section comment. No cap or
  budget changes; the 10,000-byte cap stands.

- The keyer's tuned constants now have derivation records
  (docs/img-keyer-constants.md for imglib.matte,
  docs/img-keyer-plate-constants.md for imglib.key's plate helpers;
  issue #305): every named constant, plus the tuned values inside
  their stages, with what each controls, the case that set it where
  the code or the golden keytest still names one, and an explicit
  "unrecovered" label where the demo-era tuning history is lost.
  The records also name three dead constants in imglib.key
  (WAND_DIST, TIGHT_DIST, MATTE_CUT — referenced nowhere) and one
  inert parameter (remap_plate's min_amount) so nobody tunes them
  by mistake. Documentation only: no keyer code, constant value, or
  golden changed. Linked from docs/img.md and the gameright-img
  README.

- The consumer pin is abolished (issue #392, Vira's direction:
  "Get rid of it everywhere. Everything stays updated
  everywhere automatically."). A workflow generated by
  `gameright setup ci` no longer installs the gameright version
  that generated it: every generated job — the plain checks,
  the diff-driven changelog and prove jobs, and the auto-render
  workflow — installs the latest published gameright at run
  time (`pip install gameright`, unpinned), and `setup ci`'s
  report and the docs (core, setup, adopting, the try-it
  prompt) say latest-always instead of prescribing a pin. The
  install/adoption instructions that told a project to pin the
  version it installed are rewritten the same way: install the
  latest, and name the version in the report.

  Provenance replaces the pin's implicit identity: every
  generated job now carries a "Report the installed gameright
  version" step between the install and its check, which
  prints the resolved version into the job log and the step
  summary — and fails the job if the installed version cannot
  be named, so no run proves against an unnamed substrate. The
  generated prove job therefore proves against the latest
  published release automatically, self-updating at each
  release instead of at setup-ci re-runs; a tree ahead of the
  latest published release still reads red in that job for the
  same structural reason as before, under the named-exception
  pattern.

  The pip download cache (issue #332) is re-derived for the
  unpinned install: the pin was the cache key's input identity,
  and "the latest release" cannot be named in a key in advance,
  so the key now names a rolling cache — unique per run, so
  every run saves a fresh copy, with a restore-keys prefix
  restoring the most recent one. What is cached is only pip's
  URL-keyed HTTP cache, which pip revalidates against the index
  on every install, so a restored cache can speed a download
  but can never decide which version installs.

  The metapackage's release-internal closure pins are
  untouched: they are what makes "the latest release" one
  coherent set, and they were never the consumer pin. This
  repo's own generated workflows are regenerated through the
  new generator.

  File-cap, on the record: the generated jobs' shared steps
  (the block-scalar rendering, the cache, the install, the
  version report) are extracted from ciworkflow.py along their
  seam into a new module, cisteps.py, so ciworkflow.py shrinks
  under its baseline; the install tests likewise split out of
  test_cisetup_steps.py into test_cisetup_install.py. The
  baseline is re-saved for what remains: ciworkflow.py's
  shrink, cisetup.py's small growth (the report language this
  issue rewrites), and test_cisetup.py's growth (the pinned
  version-report script its round-trip tests now carry). The
  docs-size baseline is likewise re-saved for the two
  baselined docs this issue's wording rewrites (core.md and
  the README's try-it prompt).

- gameright-look's `context.py` drops its local copies of
  `_clip` and `_rel` (issue #323, from the Cutter function
  sweep, GR-06-10) and calls `gameright.core.found`'s, the
  way `look.py` in the same package already does. The sweep
  called the copies "the one place the use-core discipline
  slipped": the module already imported from `found`, yet
  carried its own five-line duplicates of both helpers.

  One difference had to be carried across explicitly: the
  local `_clip` defaulted to this module's own packet cap,
  `MAX_LINE_CHARS = 240`, where core's default is 200. Every
  call site in `context.py` now passes the module's cap, so
  the packet's declared line cap is unchanged. Core's `_rel`
  resolves both paths before relativizing where the copy
  relativized them raw; every path this module hands it is
  derived from the root it is relativized against, so the
  rendered paths are the same.

  Repo-internal cleanup only — no shipped tool behaviour
  changes. The look suite (44 tests) stays green, and a
  fixture packet built over a tree whose routes, codemap and
  doc lines run 200–320 chars — the band where the 240 cap
  and core's 200 default would diverge — renders
  byte-identically before and after the change.

- The MCP server no longer rebuilds its machinery on every call
  (issue #320, the GR-01 rewrite items). `mcp._parse` rebuilt the
  full argparse parser — `cli.build_parser(registry)` walks every
  command and argument in the registry — on every `tools/call`;
  the parser is now built once per registry and cached
  (`_parser_for`, weakly keyed by the registry, so a dropped
  registry takes its parser with it). `Server` re-rendered
  `generate.mcp_tools(registry)` on every `tools/list` although
  `__init__` had already rendered it for `_schemas`; the list is
  now rendered once in `__init__` and both readers share it. In
  `session._fit`, the 8 KB summary trimmer tested each body line
  against a section with a linear list scan; the section is held
  as a set, membership being the only question asked of it. In
  `cisetup`, `_typed_file_count` walked every code root and
  counted every typed file when its only caller tests
  truthiness; it is now `_has_typed_files`, which stops the walk
  at the first match. No signature a consumer calls changes:
  `_parse`, `Server`, `_fit`, and `detect_surfaces` behave
  exactly as before — the one renamed helper is private, with a
  single caller in the same module.

  Measured on the real call path (counting wrappers over
  `cli.build_parser`, `generate.mcp_tools`, and `cisetup._walk`,
  plus a perf_counter median for `_fit`), over a fixture
  workload of 17 JSON-RPC exchanges (initialize, pings, four
  `tools/list`, six dispatched `tools/call` across two servers,
  the read-only refusal, an unknown method, a non-JSON line):
  parser builds per six dispatched calls fall 6 -> 1; tool-list
  renders per four `tools/list` after construction fall 4 -> 0
  (the one construction render serves both `_schemas` and
  `tools/list`); `_fit` over an 806-line body falls from a
  6.802 ms median to 0.424 ms (300 runs each); the typed-file
  scan over a 62-directory fixture whose first directory holds a
  match falls from 62 walk yields to 2, and still answers False
  over an empty root. Every output is byte-identical before and
  after: the 17 workload responses hash the same (sha256
  fa65e57ba4bb1333f7645a3be8b52077064f94c3eaf61ca4f36ab2e0418af217),
  the `_fit` output hashes the same (sha256
  9d2ee2c1e524ce193d04b76bcf259d3d9fb1c31bbd6e22d489d4f632c5225a8c),
  and `detect_surfaces` over this repo hashes the same (sha256
  e8ee72ec909ab9b9042313dddb3e87e728b7a025ca2167002b5ed38cca7b5a53).
  All nine package suites plus the root suite pass locally
  (2,076 tests, the MCP protocol tests among them). The
  file-cap baseline is re-saved for the
  three baselined files this change grows — mcp.py +993 bytes,
  session.py +222, cisetup.py +147 — recorded here rather than
  hidden; no budget is raised.

- Two core tests are renamed to say what they actually assert
  (issue #321, from Cutter's GR-01 sweep). In test_cli.py,
  test_version_flag asserted only that `--version` exits with
  code 0 — it captures the version output but never asserts its
  contents — and is now test_version_flag_exits_with_code_zero.
  In test_mcp.py, test_failing_command_reports_is_error_with_its_output
  never asserted the isError flag — only that the result text
  contains the RESULT line — and is now
  test_failing_command_result_text_contains_the_result_line.

  Renames only: no assertion added, removed, or changed, and the
  suites run exactly the checks they ran before. Both files were
  read end to end for sibling instances of the same pattern — a
  name promising a specific assertion the body never makes — and
  no further instances were found in either file.

  The longer names grow the two files past their file-cap
  baseline records (test_cli.py 13377 → 13398 bytes, test_mcp.py
  11661 → 11665), so the baseline was re-saved with the check's
  own flag: the baseline diff is exactly those two numbers, the
  10,000-byte cap itself is unchanged, and no code was extracted —
  a rename has no seam to extract along.

- Two dead pieces from the Cutter function sweep (GR-02,
  issue #313) are dropped from gameright-doc. First,
  `roadmap.py`'s `_pillar_groups` loses its pillar-grouping
  branch: the branch grouped milestones by the retired #118
  pillar layering, and `roadmap_problems` refuses that
  layering in plain words — a `pillars:` section in milestone
  mode, or a milestone carrying `pillar:`, is a validation
  failure — so no valid roadmap could ever reach the branch.
  Both render callers reach `_pillar_groups` only in milestone
  mode (pillar mode renders through its own paths), where a
  valid roadmap's `pillars` list is always empty and the
  function already took its ungrouped path. The function now
  returns that one ungrouped group directly, with the
  docstring naming why. Rendering of every valid roadmap is
  unchanged; the doc suite stands as the proof.

  Second, `test_roadmap.py`'s
  `V3ParserTests.test_refuses_unknown_section` is dropped: it
  was an exact duplicate — same input, same assertion — of
  `ParserTests.test_refuses_unknown_top_level_key`, which
  stays.

  Bookkeeping only — no tool behaviour changes.

- This repo's changelog now declares its derivation mode: pooled
  (changelog/mode, issue #391, per Vira's ruling that GameRight
  itself is the pooled case, now that the mode mechanism exists —
  issue #390). The declaration and a note in changelog/README.md
  are the whole change: no entry is renamed and no derivation
  behaviour changes, because this repo's pools already derived
  pooled — the declaration makes the choice explicit where the
  tooling reads it, instead of leaving it as the pre-modes default
  the repo happened to match.

- godot ship's preset file now has one reader (issue #317,
  from the Cutter function sweep, GR-03). `parse_presets` was
  a second, names-only scanner of export_presets.cfg whose
  parse was a strict subset of `parse_preset_details'`; it is
  now the derived names view of that reader, and the duplicate
  scanner is deleted. Verified before landing: on every ship
  fixture (PRESETS, the three ITCH_PRESETS shapes) and on
  every well-formed input probed, the derived view returns
  exactly the old scanner's names, and the ship suite is
  green.

  Repo-internal cleanup only — no shipped tool behaviour
  changes on any file Godot writes. On hand-broken inputs the
  surviving reader's reading now governs where the two
  disagreed: a `name=` line inside a preset's options section
  is no longer mistaken for the preset's name, duplicate
  `name=` lines take the last instead of the first, an unnamed
  preset surfaces as an empty name, and an unquoted name is
  accepted. None of those shapes occur in a real
  export_presets.cfg.

- Media assembly no longer re-probes the same file across the
  compose pipeline's boundaries (issue #346, the follow-on #291's
  measurement named). One ffprobe (`info()`) costs ~275 ms
  unloaded on the measuring cell, and the probes were repeated at
  every layer: `montage` probed a fitted segment once for its
  placed record and again for the title overlay; `_step` probed
  its input even when `montage` already held that file's probe as
  the segment's source info, and the leaf op (`tracked`,
  `callout`, `punch`, `hold`, `lower_third`, `caption`, `ba`)
  probed it a third time; the join's cut path probed the first
  segment `join_each`'s caller had already probed. Probe results
  are now threaded through the pipeline instead: `montage` keeps
  the assembly's probe cache and hands it to `_step` (which reads
  its input's probe from it, writes its own probe back, and passes
  the result on to the leaf ops) and to `track.join_each` /
  `track.join` / `clip.join` as a threaded first probe. Every new
  parameter is optional, so no CLI or spec consumer's signature
  changes; a caller that threads nothing gets exactly the old
  behaviour.

  Measured by counting `info()` calls (a wrapper over each
  module's imported `info` reference) on the #291 workload shape
  — a four-segment montage, two tracked callouts, mixed
  cut/fade/dip joins, 640x360@30 (the issue counted 14 probes on
  the original Video B workload; this reproduction counts 13
  before the change): probes fall 13 -> 7, which is the
  distinct-file count — each file the assembly touches is now
  probed exactly once, the remaining probes being the four source
  clips and the three join outputs nobody could have probed
  earlier. The output is byte-identical before and after
  (sha256 13a19bdb80402de9161f3b734114476d042de39459715af17ee0e937ab5882e7
  on both runs, 7.1 s), and the suites pin the rest: all nine
  package suites plus the root suite pass locally (2,073 tests).
  The file-cap baseline is re-saved for the three baselined
  files this change grows — clip.py +645 bytes, compose.py
  +1,769, track.py +1,004 — recorded here rather than hidden.

- prove's two second implementations from the Cutter
  function sweep (issue #322, GR-06-10) are merged.
  `prove.py`'s `_status_key_section` was a second locator
  for the ## Status key section beside the one
  `_status_key_paragraphs` already used, and
  `_index_lifecycle_rows` was a second index-table Status
  parser beside `_index_status_rows`. Each pair now shares
  one helper: `_status_key_span` locates the section (first
  heading whose text names the status key, in any case,
  leading whitespace stripped; the section runs to the next
  heading of the same or higher level) for both the
  paragraph reader and the section reader, and
  `_status_table_rows` scans an index's tables once —
  header events, body rows under the header in force, a
  None marker where a non-table line closes a table — for
  both the verbatim row reader and the lifecycle reader,
  which keeps its own governing header (the last header
  that named a Doc column) over the shared scan. The dead
  `_STATUS_KEY_HEADING_RE` the paragraph reader alone used
  is gone.

  Verified before landing with an equivalence probe in the
  #317 shape: the old and new code ran over 22 status-key
  shapes and 29 table shapes (the starter's canonical
  shapes, wrapped paragraphs, CRLF, a key section holding a
  table, duplicate docs, prose breaking a table, backticked
  and padded cells, value shapes across case and spacing).
  Every starter-shaped input is byte-identical, the prove
  suite (281 tests) and the full nine-suite local loop stay
  green, and the dogfood checks over this repo's own tree
  return the same verdicts as before the change.

  The divergences are confined to malformed indexes where
  the two implementations contradicted each other — the
  defect the merge exists to remove — and each surviving
  reading is one the tool already produced. A status-key
  heading written in another case, with a prefix, in the
  plural, or indented was found by one locator and missed
  by the other, so the vocabulary check and the
  truthfulness check read different declarations for the
  same index (with two key headings they read different
  sections entirely); both now read the first section the
  shared locator finds. An indented heading no longer
  fails to end the section, so the section reader stops
  swallowing the next section's paragraphs into the key.
  And a second header row inside one table block — two
  tables written back to back, a repeated header, a body
  row whose Status cell reads "status" — was consumed by
  the lifecycle parser as a body row, inventing entries
  (`Doc` -> `covers`, a doc mapped to the word `status`)
  and reading the next table's rows under the first
  table's columns (a Covers cell judged as a lifecycle
  word); the rows now read under their own headers, and
  only those invented entries are gone — every real row's
  verdict is unchanged, and each invented entry was inert
  for the caller (its key is not a .md doc, or its value is
  the column's own name, never a declared word). No
  well-formed index gets a new verdict, so no shipped
  behaviour changes: ship: no.

  File-cap disclosure: the baseline is re-saved in this
  change with exactly one number moved — prove.py grows
  136770 -> 139049 by the size of the two shared helpers
  and their docstrings, which carry the readings' reasons.
  No cap or budget changes; the 10,000-byte cap stands.

- prove.py is split along its check boundaries (issue
  #307, F-097). The module had grown to 3,396 lines
  holding seven checks plus the umbrella in one file,
  with load-graph alone about half of it. Each check
  family now lives in its own module under
  gameright.prove: `baselines` (the size-baseline
  ratchet docs-size and file-cap share), `docssize`
  (docs-size and its --dupes mode), `filecap`,
  `loadgraph` (routes, status vocabularies, buckets,
  status truthfulness, index agreement), `contracts`,
  `catalogs`, `selftests`, `ruleset` (the prove
  ruleset reader, issue #277) and `diffprove` (the
  diff-driven selection engine). prove.py is the thin
  composition the issue names: it re-exports every
  check and helper the families define — so every
  import path it has always offered, including the
  registry handler strings in definitions.py and
  botstatus's reads, keeps working unchanged — and it
  holds the registry handlers. This is structure
  only: no check's semantics change.

  The move is verbatim, verified three ways. Each
  family's body is byte-identical to the section it
  was cut from (checked mechanically against the
  pre-split file). A behaviour battery over this
  repo's own tree — docs_size (flat and tiered),
  doc_dupes, load_graph, contracts_check,
  catalogs_check, discover_selftests, prove_ruleset —
  hashes identical before and after; the one battery
  line that moved is file_cap's verdict over this
  tree, which changed because the tree's own files
  changed (the check measuring its own subject, not a
  semantics change). The full local loop stays green:
  2,075 tests across all nine suites plus the root
  suite. One cross-reference the split made explicit:
  the ruleset's DEFAULT_PROVE_RULES reads docs-size's
  DOCS_SIZE_BYTES, formerly a same-module read, now an
  import from `docssize` — the only module-level
  cross-family reference the families carry besides
  the ones the section structure already showed
  (diffprove composing the checks; file-cap and
  docs-size sharing the baselines ratchet; load-graph
  reading docs-size's DOC_SKIP_PREFIXES).

  One test is amended, on the record: the root suite's
  package-layout pin (test_prove_module_split_at_the_
  seam) asserted the generic checks' defs textually in
  prove.py — the extraction-era layout this issue
  supersedes. It now pins the same seam in the new
  shape: each generic check's def in its family's
  module, the name re-exported by the umbrella, the
  Godot checks' defs absent from the whole prove
  toolset (the corpus is the toolset's MODULES list,
  so the status group's botstatus method named
  script_cap is not mistaken for the Godot check), and
  the Godot-side and wdbtools-absence assertions
  unchanged. MODULES also gains the family modules,
  so their existence is pinned too.

  File-cap disclosure: the baseline is re-saved in
  this change with the check's own --save-baseline.
  prove.py's entry shrinks 139378 -> 11855 (banked);
  five family modules enter as recorded debt at their
  sizes (loadgraph 54837, docssize 17296, ruleset
  13965, diffprove 12726, filecap 12683); baselines,
  contracts, catalogs and selftests stand under the
  cap and carry no entries. The repo's total recorded
  debt falls by 16016 bytes. No cap or budget changes;
  the 10,000-byte cap stands.

- docs/publishing.md's project-to-environment table stops
  standing as an unmarked copy of the distribution list
  (issue #371, filed from #336). The environment names are a
  pure function of the project names — `pypi` for the
  `gameright` metapackage, `pypi-<name>` for every other
  distribution — and the publish workflow's plan job derives
  exactly that mapping from the tree's pyprojects on every
  run, so the hand-kept table was a second copy: a new package
  would join the tree and the plan, but not the table, and
  whoever did its one-time PyPI setup from the docs would
  find no row for it.

  The doc now states the rule first, in the same breath as
  the table: the environment name is the rule, the workflow
  is the source of truth for which distributions exist, and
  the table is the rule worked out for the distributions the
  tree carries today. A distribution added to the tree later
  is covered without a doc edit — the rule names its
  environment, and the plan job derives it identically at
  publish time. The setup steps now point at the rule instead
  of the table for the environment name.

  Docs only — no shipped tool or workflow changes. One other
  copy of the environment list stands in CHANGELOG.md (the
  PR #44-era entry that introduced the mapping); it is a
  dated historical record, named here and deliberately left
  untouched.

- benchmarks/runner/record.py is split by
  responsibility (issue #309, F-099). The module had
  grown to 682 lines holding recording, rendering,
  and validation in one file. Each responsibility now
  lives in its own module beside it: `recordadd`
  (recording — build one setup/run row from the
  parsed arguments and append it to results.jsonl),
  `recordrender` (rendering — the medians and
  per-version grouping, the job-matrix and
  boot-battery subject sections, and the summary text
  itself), and `recordvalidate` (validation — the
  record's vocabulary, the results.jsonl reader that
  refuses a corrupt line in plain words, and the add
  command's argument rules). record.py is the thin
  composition: it keeps the module docstring that
  specifies the results format, binds RESULTS and
  SUMMARY, builds the argument parser, and dispatches
  — and it re-exports every name the pre-split module
  exposed, so the benchmark suites that load it by
  path and patch its RESULTS/SUMMARY keep working
  unchanged. The benchmark README's runner listing
  names the three new modules. This is structure
  only: the results.jsonl format and every verdict
  are unchanged.

  The move is verbatim, verified three ways. Each
  moved function body is byte-identical to the
  section it was cut from (checked mechanically
  against the pre-split file); the only edits inside
  moved code are the declared ones — load_rows and
  cmd_add take the results path as a parameter
  (record.py binds its RESULTS at call time, which is
  what keeps the suites' path redirection working),
  and the argument rules move out of main() into
  validate_add_args, minus main's dispatch line. A
  probe battery driven through the module exactly as
  the suites drive it — valid setup/run/boot adds,
  every refusal branch (environment mismatch,
  missing fields, battery/arm shape, negative
  counts), corrupt-record refusals, and renders over
  empty and populated records — produces a
  byte-identical transcript before and after,
  including the verbatim results.jsonl bytes. And
  `record.py render` over the real 52-row record
  regenerates results/SUMMARY.md byte-identically
  (git-clean). The benchmark suite
  (tests/test_benchmark_record.py, 22 tests) passes,
  and the full local loop stays green.

- The roadmap edit verbs and the codemap check no longer re-read
  their inputs per step (issue #312, the GR-02 rewrite cluster).
  `set` re-parsed the whole roadmap file for every field it
  changed, the group verbs for every extra they set, and `sync`
  for every status pull and every imported item — O(changes ×
  file-size) parses per command. `group_by_id` / `item_by_id`
  and their siblings were linear scans called per item,
  `stretch_phase()` re-scanned the whole plan on every call
  while renders ask once per group, and codemap's check rebuilt
  the listed-paths set for every script and re-parsed every
  row's ticks for every script it asked about — O(scripts ×
  rows) tick parses per check.

  The roadmap verbs now parse once per command invocation and
  thread the model through the edits: `_set_field` /
  `_set_group_field` splice the working lines in place, record
  their own target's new spans, and report the splice so
  `_shift_positions` moves every other recorded position past
  it; sync's imports append their item to the model with the
  spans its block parses to. Only positions move — the model's
  field values stay the loaded snapshot, exactly as the
  re-parse loop left them. The lookups read by-id indexes built
  once per parse (first occurrence wins, as the scans' `next`
  did), `items_of` / `items_of_group` / `pen_items` read
  items-by-group indexes, and `stretch_phase()` computes its
  answer once per parse. Codemap's check builds the listed-path
  set and the folder-tick list once, and `duplicate_rows` parses
  each row's ticks once into per-row data that `row_owners`
  shares.

  Measured by counting calls on generated fixtures (a
  40-milestone / 1,000-item roadmap; a 41-row map over 650
  scripts): parses per command fall 8 -> 1 (a seven-field
  `set`), 3 -> 1 (a two-extra milestone update) and 349 -> 1 (a
  sync with 258 pulls and 60 imports); `listed_file_paths`
  calls in one check fall 27,301 -> 42 and the check's wall
  time 1.69 s -> 0.07 s on the measuring cell; 200
  `stretch_phase()` calls after the first computation run no
  group scans at all. Every output is byte-identical before and
  after — the edited roadmap files, the sync report, the
  rendered README / ROADMAP / badge surfaces, the list output
  and the check report all hash the same — and the suites pin
  the rest: all nine package suites plus the root suite pass
  locally (2,075 tests). The file-cap baseline is re-saved for
  the two baselined files this change grows — roadmap.py
  +7,265 bytes, codemap.py +1,241 — recorded here rather than
  hidden; no budget rises.

- `roadmap.py`'s `roadmap_doc` loses its `rm.pillars`
  five-column table branch (issue #411) — the same
  dead-for-valid family #313 dropped from `_pillar_groups`.
  `roadmap_doc` renders pillar mode through its own path
  and reaches the table only in milestone mode, where
  `roadmap_problems` refuses a `pillars:` section as the
  retired #118 layering — so a valid roadmap's `pillars`
  list is always empty there, and the five-column header
  and row could only ever render for a roadmap validation
  already rejects. The milestone table now renders its
  four-column shape directly. Rendering of every valid
  roadmap is unchanged; the doc suite's roadmap fixtures
  stand as the proof.

  Bookkeeping only — no tool behaviour changes.

- The sample project's README (examples/sample-project) no
  longer shows output from a release long past: its captures
  are recaptured from a live run of the current release
  (0.2.3) — prove contracts at 84 commands, with the prose
  beneath agreeing — the load-graph captures show the output
  the command prints today, including the break-it example's
  second failure line, and an upkeep note on the page records
  that the captures are release-stamped artefacts, recaptured
  rather than hand-corrected in the release sweep (issue
  #311).

- Issue #308 (Cutter F-098): prove's selftest discovery and
  verdict classification now read declarations instead of
  guessing from source and output shapes.

  Discovery: a script declares itself a selftest with an
  exact `# gameright: selftest` comment line, and
  `discover_selftests` discovers a declared script on the
  declaration alone — no `--selftest` flag shape, no
  `__main__` guard shape, and no dispatcher exclusion is
  inferred for it (a dispatcher-shaped file that declares
  itself is discovered; the declaration is the author's
  statement about that file). Undeclared scripts are still
  discovered by the standing flag-and-guard inference,
  kept deliberately and recorded in the module as the
  fallback: removing it would silently un-discover every
  existing consumer tree's selftests, the demo-era tools
  among them, which declare nothing. The `tests/` path
  exclusion is a routing rule, not inference, and is
  unchanged.

  Classification: `_classify` reads the suite's declared
  verdict — the last `RESULT PASS` / `RESULT FAIL` /
  `RESULT SKIP` line — and the declaration rules. A
  declared FAIL is a failure at any exit code (the old
  classifier read a `RESULT FAIL` printed at exit 0 as a
  PASS, and let skip-shaped text elsewhere in the output
  outrank a declared FAIL and mask it as a SKIP). A
  declared PASS whose process exited nonzero, and a
  RESULT line naming no known verdict, fail in plain
  words as contradictions the classifier cannot read as
  the verdict they claim. With no declaration, a clean
  exit still passes; a nonzero exit reads the traceback's
  exception line — `ModuleNotFoundError` there is a SKIP
  (a suite that dies at import could not start), any
  other exception fails with the exception named, both as
  before — and output with no declaration and no
  traceback now fails in plain words ("cannot classify
  its output: exited N with no RESULT verdict and no
  traceback") instead of presenting a guessed line as
  the reason. That refusal is pinned by a
  malformed-output fixture. The old skip guess from
  filenames (a missing file whose path named godot,
  grok, ffmpeg and friends, matched anywhere in the
  output) is retired: a crash on a missing file is a
  failure with the exception named, and a suite whose
  executable is optional declares `RESULT SKIP` itself
  — whether the file was optional is something only the
  suite knows. A declared SKIP's detail now carries the
  suite's full line (the old scan captured only the
  words `RESULT SKIP` and dropped the reason).

  Verified by a probe recorded before editing: a
  21-case classification battery and a 9-shape discovery
  battery, every divergence from the old reading
  classified on the PR — verdicts unchanged on declared
  verdicts at their natural exit codes, the
  missing-module traceback, assertion tracebacks,
  unittest OK/FAILED output, timeouts, and clean exits.
  The prove suite's standing selftest tests pass
  unmodified; eight new tests pin the contract (the
  malformed-output refusal among them). ship: yes —
  shipped verdicts change on the guessed-at outputs
  above.

  File-cap disclosure: the baselines are re-saved in
  this change with the checks' own `--save-baseline`
  flags, exactly three numbers moved — prove.py grows
  11855 -> 11915 (the re-export list follows the
  selftests module's new names), test_prove.py grows
  96287 -> 102532 (the eight new pins), docs/prove.md
  grows 18235 -> 18940 in the docs baseline (the
  selftests bullet rewritten to this contract).
  selftests.py itself was trimmed to 9983 bytes to stay
  under the 10000-byte cap rather than record new debt.
  No cap or budget changes.

- The smoke gates' phase-flag pattern is now a declared
  per-tree setting (issue #301). The phase flag the smoke gate
  passes to the game — `--wdb-phaseN-smoke` — was the target
  game's own convention baked into `gates.py`, so a tree whose
  game answers a different flag spelling got no working
  smokes. A tree now declares its spelling once in
  `design/routes.yaml` as a top-level `smoke_flag:` pattern
  with a `{phase}` placeholder (e.g.
  `smoke_flag: "--acme-phase{phase}-check"`); with nothing
  declared, the current spelling stands as the default, so
  every existing tree's runs are unchanged. A declaration
  that is not one string, or whose pattern has no `{phase}`
  placeholder, is refused in plain words before anything
  runs — phases would otherwise collide on one flag. Both
  shapes are pinned in tests: the default spelling's argv is
  byte-identical to before in both modes, and a fixture
  project answering only the custom flag passes its smokes
  end to end under the declaration. The file-cap baseline is
  re-saved for the two files that grew (gates.py 44300 →
  46156 bytes, test_gates.py 29050 → 32377 bytes).

- godot_qa's unused-code module drops its dead `span_start`
  helper (issue #315, from the Cutter function sweep, GR-03).
  The helper walked the annotation and doc lines above a
  function definition to find where its span began; nothing
  called it — the sweep found zero call sites, and this change
  re-verified that against the tree: the only occurrence of the
  name anywhere (code, tests, docs, generated surfaces) was
  the definition itself. Its sibling `span_end`, which the
  unused-code scan does call, stays.

  Repo-internal cleanup only — no shipped tool behaviour
  changes: the helper was never part of a command surface and
  no caller existed to observe its absence. The godot suite
  stays green after the drop, which is the proof nothing live
  was cut.

- Issue #306 (Cutter F-093): the img surface's checkout
  fallback found the folded library's src root by counting
  this module's depth in the layout — `parents[2]` of
  `src/gameright/img/img.py` — a count that silently points
  at the wrong tree the day a packaging change moves the
  module (the audit's landmine). `_package_src` now walks up
  from the module to the nearest ancestor carrying the
  folded library's identifying file, `imglib/__init__.py`
  (the house's marker pattern: generate.repo_root,
  found._tree_root_from), and returns None when no ancestor
  carries it, so the loader goes straight to its plain-words
  refusal instead of inventing a root. PackageSrcTests keeps
  its pin on the real tree and gains two mechanism pins: a
  deeper start resolves to the same root, and an absent
  marker resolves to None.

  Verified by a probe recorded before editing, over four
  synthetic layouts (the real folded shape, the module one
  level deeper, one level shallower, and no library
  anywhere): the old count matched only the folded shape —
  deeper it returned `src/gameright` and the fallback missed
  the library sitting in the same checkout, shallower it
  returned the directory above src, and absent it returned a
  counted parent that names nothing. After the change all
  four resolve as expected, and the absent layout's outward
  verdict is the same plain-words ImgError as before. In the
  folded layout the tool ships in, the resolution is
  byte-identical to the old count's, so no shipped verdict
  or output changes — ship: no, judged on that: the
  divergences are confined to moved or absent layouts,
  where the old behaviour was the defect itself.

  File-cap disclosure: the baseline is re-saved in this
  change with exactly two numbers moved — img.py grows
  20834 -> 21806 (the marker walk and its record) and
  test_img.py grows 22532 -> 23732 (the two mechanism
  pins). No cap or budget changes; the 10,000-byte cap
  stands.

- Issue #299 (Cutter F-085): the code-map sweep now tests a
  folder tick as a folder. `build_sweep` checked every
  resolved tick with `is_file()`, so a folder tick — a
  first-class map construct that `check` honours as coverage
  for everything under it — reported `exists: NO` and failed
  the sweep on a healthy tree. Each tick is now tested as
  what it names: a folder tick (trailing `/`) with
  `is_dir()`, a file tick with `is_file()`. A folder tick
  naming a directory that is not there still reports NO and
  counts as missing; folder ticks stay failable.

  This is the deliberate behaviour change the port's record
  always said a fix would be, and the compatibility
  consequence is named: the port had kept the demo's wart
  for fidelity (the frozen demo's own Combat sweep FAILs on
  exactly its two folder ticks), so GameRight's sweep no
  longer reproduces the demo's verdict on a map that ticks
  folders — such a sweep passes when the folders exist.
  The frozen demo runs its own library and is unaffected.
  On GameRight's own tree the sweep went from FAIL
  (missing=16, every listed path a folder tick) to PASS.

  The pin moved with it: the demo-parity test is replaced
  by one pinning the new verdict for an existing folder and
  one for a missing folder; the byte-identical sweep-output
  pin carries the folder line's new reading; the missing-
  file test's count drops from 2 to 1. Verified by a probe
  over a fixture tree exercising every tick kind (existing
  and missing folder ticks, existing and missing file
  ticks, a directory ticked as a file): the only output
  divergence is the existing folder tick's line and the
  missing count it fed. ship: yes — sweep verdicts on
  folder-ticking maps change.

  File-cap disclosure: the baseline is re-saved in this
  change with exactly two numbers moved — codemap.py grows
  41388 -> 41941 (the fix and its record in the module
  docstring, trimmed first) and test_codemap.py grows
  39928 -> 40634 (the new missing-folder pin). No cap or
  budget changes; the 10,000-byte cap stands.

- The Tesseract setting's environment variable is renamed
  (issue #303, Cutter finding F-089): `gameright shot ocr` now
  reads the Tesseract binary's path from $GAMERIGHT_TESSERACT.
  The old name, $WDB_TESSERACT — a WhatDwellsBelow-era name
  living in the portable harness — is honoured for this release
  only as a deprecated fallback: when it supplies the binary, a
  plain-words notice on stderr names the old name, says it is
  deprecated, and names $GAMERIGHT_TESSERACT as the name to set;
  it stops working in the next release. The not-installed
  refusal now names the places it looked in the new order
  ($GAMERIGHT_TESSERACT, the deprecated $WDB_TESSERACT, PATH).
  The godot-shot suite gains TesseractExeTests: the new name
  wins and is quiet, the old name falls back with the notice,
  and names naming no file fall through to PATH. The file-cap
  baseline is re-saved for the two baselined files that grew
  by these lines (godot_shot/images.py +636 bytes,
  tests/test_shot2.py +1773), recorded here rather than hidden.

- The GameRight share of F-007 (issue #296): identical
  test-setup helpers the Cutter function sweep flagged
  are hoisted to one shared copy each, within their own
  package only — standalone suites cannot share a
  cross-package test package, so nothing crosses a
  package line.

  gameright-godot: the seven `run_cli` copies (a
  module-level def in test_lint, three class methods in
  test_prove, three in test_ship) are now the one
  `fixtures.run_cli` in the package's existing fixtures
  module. Diffed properly before merging (the #323
  lesson), the copies were NOT all identical: they
  split on exactly two axes — the log root each class
  supplies, and the return shape (test_lint and
  test_prove's DispatchTests take the output split into
  lines; the other five take it as one string). Both
  axes are explicit parameters of the shared helper
  (the log-root argument, `lines=True`), so every call
  site keeps its exact prior behaviour; the two axes
  are named in the helper's docstring.

  gameright-godot-shot: test_shot2's four `run_cli`
  methods — verified byte-identical — are one
  `_RunCliMixin` the four classes now share, and
  test_shot's four identical PNG `chunk` writers (in
  filtered_png, twice inside one codec test, and in
  the 16-bit test) are one module-level `chunk`.

  Proof, in the issue's own terms: the same tests run
  before and after — the godot (256), godot-shot (252)
  and img (41) suites pass with test-ID sets identical
  to the pre-change run, and the assertion count of
  every touched file is unchanged. No shipped code is
  touched at all: ship: no.

  Two sweep rows did not land, named here so the
  record is complete. gameright-img's `_run`/`tearDown`
  copies were already hoisted before this change (the
  `_TempDirRunMixin` in test_img.py holds the pair and
  all four classes use it — verified by direct read;
  the sweep's snapshot predates it). And
  test_shot2's `_textsize_project` pair has drifted
  apart since the sweep: `_textsize_project_cfg` now
  additionally writes the run directory's rows/cover
  artefacts and returns a different run path, so
  delegating `_textsize_project` to it would change
  the trees two refusal tests build — the pair is left
  standing rather than merged on a stale premise.
  gameright-doc's test_roadmap hoists are issue #314's
  named scope and are not touched here.

  File-cap disclosure: the baseline is re-saved in
  this change with exactly five numbers moved, every
  one a shrink banked from the hoists — test_shot.py
  37682 -> 37208, test_shot2.py 137077 -> 136860,
  test_lint.py 27143 -> 27003, test_prove.py
  16475 -> 16069, test_ship.py 40423 -> 40290. No cap
  or budget changes; the 10,000-byte cap stands.

- The godot-shot test suite's two textsize project
  builders are one builder again (issue #426).
  `_textsize_project` and `_textsize_project_cfg` had
  drifted apart since the Cutter sweep paired them:
  the cfg builder wrote the run directory's rows/cover
  artefacts itself and returned the run root, while
  the cover builder composed the config and borrowed
  another test class's `_run_dir` for the same
  artefacts — so delegating one to the other on the
  sweep's stale premise would have changed the trees
  the refusal tests build (PR #425 left them standing
  and disclosed it). The unified `_textsize_project`
  takes a full cfg (a dict, a raw string, or None) to
  write verbatim, or `cover=` to compose the standard
  CFG with that cover map; the cfg behaviour
  (texts_name, rows) is an explicit option of the one
  builder, and the run directory is constructed in
  exactly one place. Every call site names the one
  builder.

  Verified by probe before and after: all seven call
  shapes in use (cover good/bad, cfg None, cfg dict,
  cfg raw string, custom texts_name, custom rows)
  build byte-identical trees — same paths, same file
  bytes, same returned roots. The godot-shot suite's
  test-ID set and assertion counts are unchanged
  (252 tests; the textsize tests all pass). Test-only
  change: no shipped behaviour changes.

  File-cap disclosure: the baseline is re-saved in
  this change with the check's own --save-baseline;
  the diff is exactly one number — test_shot2.py
  136860 -> 136822 bytes, the shrink banked. No cap
  or budget changes; the 10,000-byte cap stands.

- Two core tests now assert what their names promise (issue #406): the --version test asserts the printed line names the tool and the version the tree declares, and the MCP failing-command test asserts the result's isError flag. Both tests carry names that state their full assertion set again.

- One shared VIRTUAL set for the godot unused checker (issue
  #316). `godot_qa/unused.py` carried its own copy of the
  engine-virtual name set, a strict subset of `graph.py`'s —
  missing 17 names, among them `_export_file`, `_initialize`,
  `_finalize` and the editor-plugin hooks (`_handles`, `_edit`,
  `_get_plugin_name`, `_run`). The name-count sweep therefore
  reported those live entry points as unused, and the
  verified-removal split could propose deleting them, while the
  reference graph rooted them as live: the two scans disagreed
  in the direction of flagging live code as dead. `unused.py`
  now imports graph's definition instead of defining its own,
  and a test pins the identity (`unused.VIRTUAL is
  graph.VIRTUAL`) so a second copy cannot grow back silently.
  Behaviour for everything outside the 17 names is unchanged;
  a genuinely dead private func is still reported, and the
  file-cap baseline is re-saved for the one file that shrank
  (unused.py, 25120 → 24674 bytes).

- Changelog derivation gains modes (issue #390, Vira's ruling: per-PR
  sequential incrementing is the default; pooled derivation is a
  configurable option). Sequential — the new default, needing no
  declaration — names each entry as the pending chain's next step, so
  a pool reads as a sequence and the release takes its end; the
  changelog check refuses a new entry whose name is not the next step,
  stating the expected filename. A repo opts into pooled derivation
  (the previous behaviour) with one line, `mode: pooled`, in a new
  `changelog/mode` declaration beside its changelog; an unreadable
  declaration is reported, never silently defaulted. Derivation, the
  entry-name check, release assembly, the push audit, and the godot
  ship derivation all honour the mode; existing pools keep their
  names — the chain starts from the current derived version, and this
  very entry is the first sequential step in this repo's pool,
  chaining from the pooled 0.2.4 labels. The entry/derivation
  foundation moved to a new `gameright.core.changelogpool` module
  (changelog.py banks the shrink in the file-cap baseline);
  ship.py's baseline is re-saved +137 bytes for its mode-aware
  derivation call. GameRight's own repo is not switched by this
  change — declaring pooled for it is #391.

- `gameright media animatic`'s cue sheet gains the span-scoped
  music window (issue #394): a cue of the form `{file, span:
  [first panel, last panel], gain, fade_in, fade_out}` lays its
  track under the named span of panels — the window's start and
  end computed from the timeline the assembler already lays out —
  at its set level, faded at both edges, silent outside the span,
  and cut at the span's end when the track runs longer. This is a
  correction to the assembler's founding premise (PR #388, which
  shipped with no music window on the record as it then stood):
  Video A uses Bitter for the descent — low under the descent
  span only, faded, silence elsewhere — as the original
  hand-rolled assembler encoded it, so the shape is now a
  first-class cue kind.

  The timeline manifest names a span cue like every cue — placed
  or unplaced with its reason — and a placed span cue's record
  names the span it covered (its panels and the window's end).
  Refusals are plain words before any rendering: a span naming a
  panel the manifest does not, a span that runs backwards, a span
  that is not exactly two panel ids, a span combined with an
  offset, a cue anchored two ways. The sound-design cue behaviour
  from #388 is unchanged, and its tests stand unmodified beside
  the new span tests (`tests/test_animatic_span.py`: the window
  audible at its set level inside the span and silent outside it,
  fades at both edges, the manifest naming the covered span, the
  refusals).

  The code change extracts the cue sheet's parsing and anchor
  validation from `animatic_plan` into a new module,
  `animatic_cues`, along the seam the file cap marks — the plan
  keeps the inputs and the timeline; the cues module validates
  panel, film-time, and span anchors against the laid-out panels.
  No file crosses the file cap and the baseline is untouched.
  The two doc surfaces that carried the old premise (the
  assembler's docs in `docs/media.md` and the module docstrings)
  are corrected in the same change.

- ci.yml's aggregated suites step derives its membership and order from the tree (#378): a suite is the root tests/ plus every packages/*/tests, sorted shortest-first by the duration each suite declares in its own pyproject ([tool.gameright] suite_seconds, the PR #258 measured medians). A tests directory with no declaration — or a declaration with no tests directory — fails the step loudly naming the package, so a new package joins by existing and declaring, and is never silently skipped. The aggregation from #331 stands unchanged: every suite reports, the job fails at the end with the full failing list.

## [0.2.3] - 2026-12-11

- CI stops re-paying the same downloads on every run (issue
  #332, CI audit S5). Before this change no workflow in the
  repo cached anything: every PR run paid the apt set, nine
  pip installs and the Godot archive in the tests job, the
  same apt set and a heavy venv install in each of the eight
  independence legs, and the pinned install in every
  generated-checks job. Three cache families land, each keyed
  so a changed input misses outright — a cache that can serve
  bytes its inputs no longer name is a silent-green shape
  (issue #335's discipline), and none of these can:

  - pip's download cache. The hand-written CI jobs restore it
    through setup-python (`cache: pip`), keyed by the hash of
    the dependency declarations (the root and package
    pyprojects — a changed declaration is a changed hash). The
    generated workflows get the same cache from the generator:
    `setup ci` now emits a restore step (actions/cache)
    between setup-python and the pinned install in every job,
    keyed by the gameright pin itself — the metapackage
    exact-pins its whole closure, so the pin is the input
    identity. Publish's manual legs cache the same way under
    a key naming the build tooling. What is cached is pip's
    own HTTP cache: entries keyed by download URL, immutable
    on the index, so a restored entry can only be the file its
    URL names, and an unpinned name (Pillow, build, twine)
    resolves to a new URL when it releases.
  - The apt package archives. The tests job and the eight
    independence legs share one cache entry holding the .deb
    files, in a workspace-local archives dir apt is pointed
    at; the key names the runner image version and the
    package set, so a new image or a changed set misses. apt
    stays the judge of freshness: the package lists are
    fetched fresh every run, and a cached .deb is installed
    only when its version is the one the fresh lists name —
    a superseded cached file is not used, never silently
    served.
  - The Godot archive, keyed by the pinned version. The
    release's SHA512 checksums are NOT cached: they are
    fetched fresh every run, and the archive, cached or not,
    is verified against them before unpacking — a restored
    archive is never trusted unverified.

  This is a shipped change, not only CI internals: the
  generator's emitted text changes for every adopter, and
  this repo's generated workflows are regenerated with it
  (`setup ci --check` passes). Sites deliberately left
  uncached, named: changelog-pr, changelog-audit,
  release-tag and pages run the tools from source and
  download nothing, so there is nothing to cache.

  Measured on the PR's own runs, honestly: the effect is
  small. Before (recent PR runs of the same workflows):
  CI 602–655 job-seconds, generated checks 100–101. After,
  fully warm (every family's hit verified in the run log):
  CI 675, generated checks 96 — inside the before range for
  CI, a few seconds better for the generated checks, whose
  pinned installs dropped to a flat ~5s from 5–10s. The
  download slices turn out to be a minority of what these
  workflows pay: the suites themselves and the unpack/install
  work no download cache can remove dominate, and run-to-run
  noise (including the occasional ~200s apt stall on the
  fresh `apt-get update`, which still runs) swamps the mean
  effect at this sample size. What the caches provably do is
  stop the re-download itself — every family's hit is in the
  warm run's log, and the cached Godot archive is verified
  against freshly fetched checksums there (`zip: OK`) — and
  bound the tail: a slow-mirror day no longer re-downloads
  ~250 MB of wheels and .debs that were already fetched.

  Supporting move, behaviour-preserving: test_cisetup.py
  stood at its file-cap baseline and the new step-shape pins
  could not grow it, so the step-ordering tests split out
  into test_cisetup_steps.py (the extract move issue #337
  made for the auto-render tests), and the baseline banks
  the shrinks by the check's own `--save-baseline`
  (cisetup.py 35,703 → 35,693 bytes; test_cisetup.py
  31,918 → 26,922). ciworkflow.py's prose was tightened to
  hold it under the floor with the new cache step in, and
  cisetup.py's stale "full-history checkout" wording (left
  from before issue #337) now says what the jobs do.

- `setup ci` no longer ships a deps job that is red by design
  (issue #361, the named follow-on from the 0.2.2 dogfood entry):
  the generator detects the deps surface, reports it, and
  deliberately wires no job for it.

  - The generated workflow carries a comment where the deps job
    would have stood, naming the scoping: `gameright prove deps`
    proves a machine is set up for the tools — the declared
    external programs actually installed — and a stock CI runner
    is never that machine, so the job would be red from its first
    run without saying anything about the tree. `setup ci`'s own
    report names the decision in the same words on every path
    (generate, already-set-up, `--check`), and a tree whose only
    surface is its `deps.toml` gets a plain-words refusal naming
    deps instead of an empty workflow. `prove deps` itself is
    unchanged: the aggregate stays the local proof on a set-up
    machine.
  - The scoped form was considered and not built: the aggregate's
    runner-independent half (manifest readability and shape) is
    not reachable in CI without pretending — from a pip install
    `prove deps` reads the toolsets' bundled manifests, never the
    tree's own `deps.toml`, so a job claiming to judge the tree's
    declaration would judge the published packages instead. Not
    generating the job is the honest shape, the docs-size
    precedent (a check whose honest home is not a stock runner
    gets no job) applied in mirror.
  - Supporting move, behaviour-preserving: the checks workflow's
    rendering (surface order, job builders, the block-scalar
    discipline) moves from `gameright.core.cisetup` to a new
    module, `gameright.core.ciworkflow`, re-exported from cisetup
    so its established surface is unchanged. cisetup stood at its
    file-cap baseline size and the deps change could not grow it;
    the extract pays the debt down instead (42,300 → 35,703
    bytes, banked in `design/file-cap-baseline.json` by the
    check's own `--save-baseline`; the new module stands under
    the floor). This repo's generated workflows are regenerated
    with the fixed generator: the deps job is gone from
    `.github/workflows/gameright.yml`, replaced by the comment,
    and the auto-render workflow's header comment is tightened
    (no behaviour change). `docs/core.md` also shrank under its
    recorded size and its docs-baseline entry is banked likewise.

- No workflow clones the full history for diff arithmetic
  (issue #337, CI audit S10). The three hand-written workflows
  that used `fetch-depth: 0` — the changelog PR check, the push
  audit, the release tagger — and the two diff-driven jobs
  `setup ci` generates (changelog, prove) now check out shallow
  and fetch exactly what each diff reads:

  - The PR-shaped jobs (changelog-pr, and the generated
    changelog and prove jobs) fetch the base branch at depth 32
    and deepen both sides, doubling, until the diff's merge
    base is present and unchanged by a deepening. A fixed depth
    could strand an old merge base, so the loop, not a number,
    is the guarantee; the worst case deepens to full history
    and the merge base is then exact. The changelog jobs also
    fetch the `v*` tags at depth 1: the check reads the tag
    list for its base-version fallback, and base-side files at
    the base ref, which the branch fetch carries.
  - The push audit fetches the push's before commit directly
    (its range is a two-commit diff: the before tree, not a
    merge base), deepening the branch fetch as a fallback if
    the server will not serve the sha, and unshallowing last.
    The fetch step never fails the job — a before commit that
    truly cannot be fetched stays the audit step's
    unreadable-range failure, exactly as before.
  - The release tagger deepens the merge commit's fetch until
    its first parent resolves. A bare `fetch-depth: 2` does
    not guarantee the parents (the harness measured a depth-2
    fetch of a merge sha whose first parent was absent), so
    this job deepens like the others rather than trusting a
    number.

  This is a shipped change, not only CI internals: the
  generator's emitted text changes for every adopter, and this
  repo's generated workflow is regenerated with it
  (`setup ci --check` passes). The hand-written workflows'
  other steps are untouched, and each job's diff output is
  proved unchanged: a local harness over this repo's own
  history ran every job's diff computation both ways — full
  clone against shallow checkout plus the new fetch — on a
  recent real PR (whose branch had merged main mid-flight), a
  synthetic PR whose merge commit main had outrun by 300
  commits, push ranges of one and forty commits, and the real
  v0.2.2 release merge. The name-status diffs, the changelog
  check's verdicts, and the tag lists were byte-identical on
  both sides of every case, and the step text the generator
  emits was extracted and run verbatim as a fifth case, also
  identical. The push-audit and release-tag workflows do not
  fire on a pull request; they fire on this change's own merge
  (the audit on the merge push, the tagger on the closed PR,
  where it reports a non-release PR and places no tag), and
  their proof until then is the harness.

  Supporting move, behaviour-preserving: test_cisetup.py
  stood at its file-cap baseline and the new pins could not
  grow it, so the auto-render tests split out into
  test_cisetup_autorender.py and test_autorender_run.py (both
  under the floor), and the baseline banks the shrink by the
  check's own `--save-baseline` (41,330 → 31,918 bytes). The
  docs wording below also shrank docs/core.md under its
  recorded size; its docs-baseline entry is banked likewise
  (14,312 → 14,308).
  ciworkflow.py's prose was tightened to hold it under the
  floor with the new fetch step in. The docs that described
  the generated jobs' checkout (docs/core.md, docs/setup.md)
  now describe the shallow-plus-fetch shape.

- publish.yml's dispatch target stops being a hand-kept copy
  of the tree (issue #336, CI audit S9). The workflow_dispatch
  input was a choice list naming `all` and each of the nine
  distributions by hand, while the plan job derives the real
  list from the tree's pyprojects on every run — so a new
  package would join the tree and the plan but not the
  dropdown, and could not be published alone until someone
  remembered the second list.

  The input is now free text (`type: string`, default `all`).
  The plan job's validation — which already resolved the
  target against the derived list — now refuses an unknown
  target in plain words naming the valid set as derived from
  the tree at that moment ('all' or one of the distributions
  the tree actually carries), never a hand-listed copy.
  Verified locally against the plan step's own script: `all`
  selects all nine distributions, a real name selects exactly
  that one, a padded name matches after stripping, and a bogus
  or empty target exits 1 with the refusal naming the derived
  set. A default dispatch is unchanged: the release flow
  dispatches on main with the default target, and the default
  is still `all`, so a no-target dispatch publishes exactly
  what it published before.

  CI internals only — no shipped tool changes. Two other
  hand-lists of the distribution set were found while grepping
  and are named, not fixed, here (filed as follow-ons):
  docs/publishing.md's project-to-environment table, and
  ci.yml's per-package install chain in the tests job.

- CI: the two silent-green shapes from the CI audit's S8 (issue
  #335) are closed — checks that passed by absence now derive their
  expectations or fail in plain words. CI internals only: no shipped
  tool's behaviour changes (the one new module, below, registers no
  command and changes no surface).

  - The package-independence legs no longer guard the suite run with
    `if [ -d packages/<pkg>/tests ]`, under which a package with no
    tests directory passed its leg by doing nothing. The leg now runs
    the suite and fails in plain words when the directory is missing
    — unless the package stands in the CI workflow's named
    `TESTLESS_EXEMPTIONS` list, where the excuse sits where a reader
    can challenge it — and also fails when a present suite discovers
    zero tests. Classification of the tree as it stands: all eight
    packages (gameright-core, -doc, -godot, -godot-shot, -img, -look,
    -media, -prove) carry suites, so the exemption list is empty and
    every leg now proves it ran.
  - The wheelhouse registry smoke no longer hardcodes
    `assert count == 83` or a hand-listed group loop (`look prove doc
    media img ship shot lint setup status`) — a group nobody added to
    the list was silently untested, and the magic count had to be
    hand-edited as the registry grew. The expectation now lives in a
    new core module, `gameright.core.wheelsmoke`, derived from the
    loaded registry itself: the count is the registry's own total,
    cross-checked against the sum of its per-group records; the
    groups exercised are every group with at least one installed
    command, in display order; and a group the federation declares
    (`GROUP_PROVIDERS`) that no installed command serves fails in
    plain words naming the group — a provider missing from the
    install shrinks nothing silently. The module's derivation is
    pinned by tests in gameright-core's suite (a registry grown by a
    synthetic command is followed with no edit anywhere; an unserved
    declared group and an empty registry both fail in plain words).
    The workflow step now just runs the module against the installed
    metapackage.

- CI: the tests job no longer lets one failing suite hide the other
  eight (issue #331, CI audit S4). CI internals only: no shipped
  tool's behaviour changes.

  - The nine suites ran as nine sequential steps in `ci.yml`'s tests
    job, with no `if: always()` and no aggregation: the first red
    suite ended the job, the remaining suites never ran, and a red
    run reported exactly one suite and silence on the rest.
  - The nine steps are now one aggregating step. It runs every suite
    in the same shortest-first order (look, doc, prove, root, img,
    godot-shot, core, media, godot — Vira's 2026-12-09 ordering,
    medians from PR #258), collects each suite's verdict, and fails
    at the end naming every failing suite in plain words. The step
    carries `if: always()`, so the suites still report when the
    generated-surfaces gate above them fails. Each suite's
    invocation is unchanged — the same `unittest discover` over the
    same directory, after the same install chain.
  - The shape is one step, not nine parallel jobs: the job's install
    chain (apt deps, nine package installs, the Godot fetch and
    checksum verify) is the expensive part and is paid once, the PR
    check list keeps its single "CI / tests" entry, and per-suite
    isolation already exists in the same file — the
    package-independence matrix runs each package's suite alone in
    a clean venv. Parallel jobs would have bought a second copy of
    that isolation at nine times the setup cost.
  - Proof (local harness run of the step's exact script, recorded
    in the PR): with all suites green the step exits 0 and prints
    nine SUITE PASS lines; with two suites deliberately reddened
    (throwaway failing tests, never committed) the step still ran
    all nine, exited 1, and its summary named both failing suites.

- CI: direct pushes to the default branch now run the checks —
  in this repo's own CI and in the workflow `setup ci` generates
  (issue #334, CI audit S7). The generator change is shipped
  behaviour: every tree that regenerates its checks workflow
  gets the push coverage.

  - The hole: tests existed only in the pull-request workflow.
    With branch protection off (issue #329: it stays off until
    the gates are honest), a direct push to main landed untested
    with every light green — the push workflow audited only the
    changelog entry.
  - `ci.yml` gains a `push: branches: [main]` trigger. Every job
    in it is event-agnostic (none reads a PR base ref or PR
    context), so the full surface — the aggregated tests job,
    list-packages, build-wheels, the package-independence matrix,
    the wheelhouse smoke — fires on pushes to main unchanged.
    The changelog-entry job stays pull-request-only in
    changelog-pr.yml: it diffs against the PR base, a shape a
    push does not have. changelog-audit.yml already covers the
    entry on pushes (and opens its tracking issue); the new
    trigger does not duplicate it — CI tests the code a push
    lands, the audit checks its paperwork.
  - The generator (`gameright.core.ciworkflow`) emits the same
    fix for adopters: the checks workflow's triggers gain a bare
    `push:` (the trigger cannot name the default branch without
    presuming it is called "main"), and each plain tree check
    carries the auto-render workflow's default-branch guard, so
    a push to the default branch runs it while a push to a PR
    branch — covered by that branch's pull_request runs — does
    not pay twice. The diff-driven jobs (changelog, prove) keep
    their pull-request-only guards: the range they judge only
    exists on a pull request. This repo's generated workflow is
    regenerated with the fixed generator; its diff is exactly
    the trigger and the guards.
  - docs/core.md's `setup ci` section states the trigger design.
    Baselines were re-recorded by the checks' own
    `--save-baseline`, twice: once for this change's own growth
    (docs/core.md 14,312 → 14,815 — the manual grew because the
    behaviour it describes grew; test_cisetup.py for the new pin
    test), and once after merging PR #368 (issue #337), whose
    generator and baseline changes met this one's — the merged
    records stand at docs/core.md 14,811 and test_cisetup.py
    33,445 (that PR's extract shrank the file), and ciworkflow.py
    is newly baselined at 11,447: two under-floor growths that
    cross the 10,000-byte floor only combined, recorded as
    merged debt for the size-sweep instead of hidden.

- `shot timeline`: deterministic timeline stages are a supported
  shot subject (issue #354; Vira's ruling, 2026-12-10: "Yes —
  timeline stages are a supported shot subject; build the
  timeline mode.")

  - A timeline stage — a frame-driven Godot director with no
    game logic and no shot-protocol handler, whose whole state
    is a function of the frame number (the Timelapse Attempt-3
    stage is the reference case) — is declared in
    `tools/data/timelines.json`: its user args, its fps, the
    size it renders at, and the exact frame count it writes.
    `gameright shot timeline --name <stage>` records it with
    Godot's own movie maker at that fixed fps (no
    `--gameright-shot-*` args — the stage implements no
    protocol) and checks the recording against the declaration:
    exactly the declared frames, numbered without gaps, at the
    declared size, no error lines, exit 0. Every frame's sha256
    lands in a `timeline.json` manifest beside the frames, and
    the frames encode into an MP4 through gameright-media (the
    `movie` extra), with `--frames-only` to keep the frames as
    the product. `--verify` runs the stage a second time and
    fails unless every frame is byte-identical — the
    determinism proof. A stage that misses its declaration
    refuses in plain words before any encode, with its frames
    kept; the handler-driven paths are unchanged.
  - The shot docs state the subject contract up front
    (`docs/godot-shot.md`): what a handler-driven subject must
    provide, what a timeline subject must provide, and the
    shapes known to fit neither, with the current route for
    those (drive Godot yourself; the frames are footage, not
    evidence).
  - Registration seam: the record modes' command definitions
    (textsize, movie, fullmap, tutorial, timeline) moved from
    `godot_shot/definitions.py` to the new
    `godot_shot/definitions_record.py`, verbatim — definitions.py
    stands at its recorded file-cap size and does not grow; the
    move banks a shrink there. The mode itself is two new
    modules under the cap: `timeline_data` (the declaration
    side) and `timeline` (the capture).

- The repo's CI no longer hides inside a workflow named for its
  smallest job (issue #330, CI audit S3): `changelog-pr.yml` carried
  six jobs — the full install chain, the nine test suites, the wheel
  builds, the eight-leg independence matrix and the wheelhouse
  smoke — under the name "Changelog (PR check)", so the Actions tab
  showed a "changelog check" taking minutes and failing on other
  jobs' failures.

  - The five CI jobs move, unchanged, to a new workflow file,
    `.github/workflows/ci.yml`, named "CI": same steps, same
    `pull_request` trigger, same matrix — verified byte-identical
    job bodies against the old file. Their check names change from
    "Changelog (PR check) / <job>" to "CI / <job>".
  - `changelog-pr.yml` keeps the one job its name describes,
    `changelog-entry`, under the same workflow name — its check
    name, "Changelog (PR check) / changelog-entry", does not move.
    Each file's header comment now points at the other.
  - References updated: `publish.yml`'s two comments named the
    `list-packages` and `build-wheels` jobs as the changelog-pr
    workflow's; they now say the CI workflow's. The "changelog-pr
    pattern" references in `docs/core.md`, `docs/adopting.md`,
    `gameright.core.cisetup` and `gameright.core.ciworkflow` were
    reviewed and stand: they name the changelog job's PR pattern
    (full-history checkout, the change set diffed against the PR
    base), which did not move. Historical CHANGELOG.md entries
    naming the old arrangement are the record of their time and
    are not rewritten.

## [0.2.2] - 2026-12-10

- `gameright media clip` no longer silently overrides an
  explicitly passed option whose value equals the shared flag's
  documented default (#292). The clip command's flags are shared
  across ops whose own defaults differ: `--sweep` / `--hold`
  default to wipe's 1.6 / 0.6, while punch's own defaults are
  0.4 / 1.2. The punch branch bridged the two by comparing the
  passed value against the wipe defaults and substituting
  punch's whenever they matched — so `clip punch --sweep 1.6`
  ran with a 0.4 zoom and `--hold 0.6` with a 1.2 hold, exactly
  the values the user had asked not to get, with no signal.
  `--start 0` was swallowed the same way by an `or 0.5`, and
  montage dropped explicitly passed `--labels Before,After` to
  no titles at all by comparing against the labels default.
  The four flags (`--start`, `--hold`, `--sweep`, `--labels`)
  now carry a None registry default as the "not passed"
  sentinel, and each op resolves its own default in one place
  (`build_clip`'s `opt` helper) only when the flag never
  appeared; every other consumer of those flags resolves the
  same way, so trim / caption / zoom / pip / mark / callout
  starts, wipe and promo-wipe timings, and sbs / ba labels are
  unchanged when the flags are absent. Unspecified behaviour
  is preserved exactly: punch still runs start 0.5, zoom 0.4,
  hold 1.2 (compose.punch's defaults, the same ones the spec
  path uses), wipe still runs hold 0.6 / sweep 1.6, montage
  still opens untitled, and sbs / wipe / ba still label
  Before,After. The help text and the generated catalog now
  state both defaults where an op's differs from the flag's.
  New tests pin the explicit cases: punch with `--sweep 1.6`
  is still punched in when the old substitution had eased back
  out, `--hold 0.6` eases back out on the honoured schedule,
  `--start 0` is already zooming when the old 0.5 start had
  not begun, and montage with `--labels Before,After` draws
  the title chip the old comparison dropped.

- The prove umbrella's selection is per-repo data (issue #277 —
  the harness preservation audit's prove_rules finding): a tree
  can declare `design/prove_rules.yaml`, in the same subset shape
  as `design/routes.yaml`, and the umbrella's per-check entries
  override the built-in default ruleset. An entry can disable a
  check (`enabled: false`), replace its trigger with `when`
  fnmatch path patterns over the changed paths (gd-load keeps the
  `--gates` switch on top of either trigger), retune the docs-size
  limit, and reclass the check's failures into the demo's
  DRIFT / CLAIM / STALE failure classes — drift, a derived surface
  no longer matching its source; claim, a doc's claim disagreeing
  with its own record; stale, a surface naming a superseded or
  retired thing. Under a declared ruleset a failing check's
  verdict line carries its classes (`check catalogs: FAIL
  (drift, stale)`) and the result fields name the ruleset and the
  classes that failed; the default mapping classes contracts and
  catalogs as drift (catalogs also stale) and load-graph as claim
  + drift, and leaves the caps, the selftests and the gate
  classless — a size failure is a plain failure. A ruleset naming
  an unknown check, class or setting, a limit on a check that has
  none, or any other shape the format cannot carry is refused in
  plain words before anything runs. A tree with no ruleset file
  gets exactly the long-standing selection and output — the
  default behaviour is byte-identical, pinned by the existing
  fixtures and a before/after run. This repo dogfoods the file:
  `design/prove_rules.yaml` declares the default selection and
  mapping the tree runs under. The command registry stays at 80
  commands; the `prove prove` help text names the ruleset, and
  the generated surfaces were regenerated for it.

- The shot flow machinery stops computing the same truths
  repeatedly (issue #285, from the Cutter GR-04 function sweep).
  The three declaration ladders — states.json in the gaps check,
  bakes.json, scenes.json — were three copies of the same
  present-but-unusable refusal steps; they now load through one
  shared reader, and the gaps check's five refusal exits share
  one shape. The flow surveys counted shots and asserts with
  three full walks of each flow's steps tree; one walk now
  counts every op. A states source's regex was compiled to
  validate it and compiled again to use it, per reader per call;
  each source is validated and compiled once, and the gaps check
  hands its prepared sources to both state readers instead of
  each reader re-validating. The --changed gaps pass spawned a
  `git show` subprocess per matched file per source; it now
  reads every matched file from one `git cat-file --batch`
  process. `movie_cut`'s inline frame-number scan was an exact
  duplicate of `_raw_frame_numbers`; it calls the helper.

  Two failure modes change deliberately. The states-glob
  translator escaped "[...]" character classes and "{a,b}"
  alternation literally, so a source naming `scenes/[abc]*.gd`
  or `*.{gd,tscn}` silently matched no file and the --changed
  pass examined none of its states; classes and alternation
  now translate (fnmatch's rules: "!" negates, an unterminated
  "[" or "{" stays a literal), pinned by tests. And the
  tutorial --run path coerced the flow header from its own load
  without checking it — the manifest check had validated the
  file IT read — so a bad header in the run's load died inside
  `_cfg_from_flow`'s bare int() as a traceback; the run now
  checks the header it loads and refuses in plain words,
  naming the bad key, before any launch. Every other verdict,
  line, and field is unchanged: the shot suite's existing
  fixtures pin the same outputs, and the new tests pin the
  one-walk counts against the old per-op counts, the batch
  read's two-subprocess shape, and the glob translations.

- New command `gameright status bot-status` (#275): the
  Refactorer job loop the harness audit found missing — the
  demo's bot_status punch list and wake-on-main-move, routed by
  the constitution's job table (#274). The command reads the
  job table from the tree's OWN laid-down
  `protocol/refactorer.md` data block (never a hardcoded copy;
  a missing or unparseable table is a plain-words refusal),
  measures every job's punch list with the checks the table
  names, and prints the wake line, the next job, and every
  job's list:

  - size-sweep: `prove file-cap`'s over-floor rows (merged
    with `prove script-cap`'s where the Godot toolset is
    installed) plus the sweep-band count — files between half
    a type's floor and the floor, counted from the same
    declared types and code roots. The band is pressure inside
    a sweep, not a wake reason; routing keys on over-floor
    rows.
  - extract: `prove dupes` in gate mode — duplicate groups no
    allowlist entry confesses, stale allowlist entries, and
    entries without a why.
  - relocate: `doc code-map check`'s UNMAPPED / MISSING /
    DUPLICATE rows plus script-cap's stray scripts.
  - docs-sweep: `prove docs-size` at the limit the tree's
    prove ruleset declares.
  - warnscan: the saved baseline at
    `design/warnscan-baseline.json` — a Godot tree with none
    saved has that saving as a standing punch item; a saved
    baseline is reported with its finding count (new warnings
    beyond it remain the job's own live run to measure).

  A job whose measurement surface the tree does not carry (no
  Godot toolset, no code map, no Godot project) is reported
  not measured, naming what is missing — never as an empty
  list; the report PASSes only when every job was measured
  and every list is empty. The wake state — the HEAD commit
  the last run measured at — is recorded in
  `design/bot-status.json` (beside the status packet's
  watermarks), so a run after main moved says so, with the
  commit count; `--dry-run` measures without recording. The
  command is registered by gameright-prove (its measurements
  live there), so the status group's provider table now names
  gameright-prove beside gameright-core, and the registry
  stands at 81 commands.

  Dogfood: this repo's own tree now carries the constitution
  at `protocol/refactorer.md` (rendered by the starter's own
  function, byte-identical to a lay-down) and declares
  `code_roots: [packages]` in design/routes.yaml, so the caps
  measure the real universe here instead of the demo's default
  roots this tree does not carry. First measured list on this
  tree: 72 files over the floor, 19 in the sweep band, 1
  unconfessed duplicate group, 3 stray scripts, 13 docs over
  budget — next job: size-sweep.

- New command `gameright status cluster-report` (#276): the
  Refactorer constitution's per-cluster report format, carried
  into the toolset as an enforceable thing. The harness audit
  found the demo's per-cluster reporting discipline — bytes
  before/after, what is still over the floor, rough edges,
  changelog per change — prescribed nowhere in GameRight;
  #274 prescribed it in prose (the constitution's "The
  report"), and this is the format as data the tools emit and
  check, rendered from one field list so the skeleton and the
  checker cannot disagree:

  - Emit (the default) prints the report skeleton: the six
    fields in the constitution's order — Change (the PR link
    or branch, and the job id), Files cut (each path with its
    bytes before and after), Changelog (the entry's path),
    Still over the floor, Next job, Rough edges — each with
    its placeholder saying what it carries. `--job <id>`
    stamps a job id from the tree's OWN constitution table;
    an id the table does not carry, and a tree with no
    constitution, are refused in plain words.
  - `--check <file>` validates a filled report: every field
    present, in order, and answered (an explicit "none" is
    an answer; silence and a leftover placeholder are not),
    every Files-cut row carrying a path and its bytes, the
    changelog path standing in the tree, and the job and
    next-job ids standing in the tree's job table. Every
    problem is named, all of them. A tree with no usable
    constitution leaves the ids unverified and caps the
    verdict at INFO, saying so. The checker does not
    re-measure the byte counts — their provenance is the
    reporter's discipline, as the constitution states it.

  The constitution the starter lays down now names the tool
  in its Report section (this repo's laid-down copy
  re-rendered identically), so an adopting repo meets the
  format and its instrument in the same page. One demo field
  does not carry: BOT.md's squash-merge reminder — this house
  merges with merge commits, so the reminder would prescribe
  a merge these repos do not make. The registry stands at 82
  commands; the command is registered by gameright-prove
  beside `bot-status`, and classifies as a read over MCP
  (neither mode writes).

- `gameright media`'s compose module no longer keeps a run's
  shared state in module-level globals (#294). The last static
  callout's chip rect (`LAST_CHIP`) and the run's callout/track
  regions (`REGIONS`) were module globals: `spec()` emptied
  REGIONS on entry, but `montage()` never did, so one run's
  regions stayed visible to any later step that read them, and
  a caller driving the compose steps itself had to know the
  clearing ritual or inherit a previous run's state. The state
  now lives on a per-run `compose.Run` object that `spec()` and
  `montage()` create and pass to every step of the run (public
  entry points keep their signatures; `callout()` and
  `montage()` accept an optional `run=` for callers composing
  runs themselves), so a run's state dies with the run. No
  consumer-visible behaviour changes: within a run the steps
  share state exactly as before — the same regions accumulate,
  the same chip rects are recorded — and the media suite passes
  unchanged, plus one new pin running two montages back-to-back
  asserting the second crops with no trace of the first run's
  regions (it fails against the old globals, cropping to the
  first run's callout box instead of the fallback centre).

- docs-size gains tiered budgets (#279): the demo enforced
  doc budgets by kind — a topic door under a tight budget, a
  sibling under a wider one, a hard stop above both — as
  failing checks; GameRight carried only a single 8 KB INFO
  listing, a sweep that reports and never enforces. The tiers
  are back, as the tree's own data:

  - A tree declares tiers in `design/prove_rules.yaml`, beside
    docs-size's `limit` — the home its one existing tunable
    already lives in, and the file both consumers of that
    limit (the prove umbrella, `status bot-status`) already
    read. Each tier names a `limit` and a `when:` list of
    path patterns claiming its docs; a doc is judged under
    the first tier that claims it, and the check's `limit`
    judges the rest (the default tier). A malformed tier —
    no limit, no patterns, an unknown setting, a tier named
    `default` — is refused in plain words when the ruleset
    is read, never silently ignored.
  - With tiers declared, docs-size is a budget: it FAILs
    while any doc stands over its tier and PASSes when every
    doc stands within its own, and each listed row names the
    tier the doc was judged under. The result fields gain
    the tier names and the per-tier over counts.
  - Undeclared, nothing changes: the flat sweep's lines,
    INFO status and fields are byte-identical to before
    (pinned by test), and the ruleset `limit` keeps its
    meaning — it is now also the default tier's budget.
  - `status bot-status`'s docs-sweep judges under the
    declared tiers too: its items name their tiers, and a
    doc within its tier's budget is quiet even over the
    flat limit.
  - This repo budgets its own docs: a `record` tripwire for
    the generated CHANGELOG (300,000 — it grows by a
    release's entries each cut, and the tier trips only on
    growth no release explains), `manual` for the two
    complete manuals (64,000), `door` for the front doors
    at the flat 8,000, and `guide` for the rest of docs/
    at 12,000. Standing today: 6 of 24 docs over budget
    (five guides, and the README over its door budget) —
    the ranked worklist the flat sweep's undifferentiated
    13 could not sort.

- GameRight runs its own harness on itself (#283): the repo's
  dogfood configuration is completed, its size checks gain the
  warnscan ratchet, and its own CI checks workflow is generated
  by its own tool.

  - Size baselines (the generator-independent half): `prove
    file-cap` and the tiered `prove docs-size` budget ratchet
    against a committed baseline — `design/file-cap-baseline.json`
    / `design/docs-baseline.json`, JSON lists of
    `{"path", "bytes"}` records written by the checks' own
    `--save-baseline`. A recorded file at exactly its recorded
    size is standing debt: still listed, still counted, not a
    failure. A file over the limit the baseline never recorded,
    a recorded file that grew, and a recorded entry that no
    longer stands (shrunk or gone) all fail — the last with the
    re-save remedy, so the baseline only ever shrinks. No
    baseline file, no ratchet: both checks behave exactly as
    before. file-cap's baseline covers its size debt only
    (duplicate basenames are never baselined), and a
    `--type`/`--limit` slice neither consults nor writes one.
  - script-cap's stray rule regains the demo's STRAY_OK as data:
    a tree declares `stray_ok` (a top-level list in
    `design/routes.yaml`, read by `gameright.core.found` beside
    `code_roots`) naming the top-level folders whose scripts are
    fixture code — a benchmark's subject trees, a sample project.
    The declaration acquits only the stray rule; the cap and the
    duplicate rule still judge those files.
  - `setup ci` wires two surfaces it never wired: **script-cap**
    (detected by any `.gd` file in the tree) and **prove** (the
    diff-driven umbrella, detected by `design/prove_rules.yaml`;
    its job is the changelog job's shape — pull-request only,
    full-history checkout, the base range handed to the check).
    docs-size deliberately gets no job of its own: standalone it
    is the flat INFO sweep, which cannot fail, so a job for it
    would be a vacuous green — its tier judgement rides the
    prove job, where the tree's ruleset drives it.
  - This repo's own configuration, completed with the above:
    `design/routes.yaml` now declares the boot path (the README
    is the agents file — this tree carries no AGENTS.md and none
    is declared into existence), 19 doors (one per manual), the
    refactorer gate, the docs + code-map indexes, `boot_max`
    over the README's whole read set, `boot_budgets` for the
    boot core (the manuals are named unbudgeted there — their
    budgets are the docs-size tiers, one doc one budget), and
    `stray_ok: [benchmarks, examples]`. `design/code-map.md` is
    authored: eight rows, one per distribution package, folder
    ticks covering all 135 live code files. The two baselines
    are committed with the standing debt visible: 80 over-cap
    files, 6 over-budget docs. `.github/workflows/gameright.yml`
    (+ the auto-render pair) is `setup ci`'s own output,
    committed as generated; `setup ci --check` passes.

  One named deviation, with its follow-on filed: the generated
  deps job runs `prove deps`, which aggregates every installed
  toolset's manifest — godot and tesseract are required and do
  not exist on a stock GitHub runner, and the manifests' `get`
  fields are prose, so the generator has no machine-readable
  install recipe to emit a setup step from. The job is generated
  as the generator makes it; making it pass on a stock runner
  is a generator question, filed as its own issue with this
  PR's CI as evidence, not hand-patched around in the
  generated file.

- The extract job gains its gated flow (#281): the demo's
  extract work was a gated job — the User named a cluster and
  an owner route, and the flow refused to proceed until the
  duplication was measured, the pair stood clear of the
  curated do-not-merge list, and the receiving owner would
  stay under the floor with the moved code inside it.
  GameRight carried the detection half (`prove dupes`, its
  allow gate, `lint split`) and none of the gates. The gates
  are now a command:

  - `gameright prove extract --key <dupes key> --owner
    <file>` (or `--new-module <path>`) judges one named
    proposal, read-only, and moves nothing. Each gate names
    the read that judges it in the verdict: the dupes sweep's
    rows for measured duplication (the cluster must clear
    the same near-identical bar `prove dupes --gate`
    applies — a measured look-alike under the bar refuses),
    the allow file for confession standing, the
    do-not-merge list, and the owner's own bytes plus the
    moved body (measured from the first copy's span)
    against the floor for the size precondition.
  - A confessed cluster is a first-class outcome, not a
    refusal: the verdict is INFO, quoting the confession's
    why — a duplicate that stays, with its reason, is one
    of the extract job's two legitimate end states.
  - The do-not-merge list is per-repo data now:
    `tools/data/do_not_merge.json`, entries of the form
    `{"files": [a, b], "why": "..."}`, validated at load
    like the dupes allow file (a pair without a written
    why is refused as unusable). A cluster spanning both
    files of a listed pair refuses, quoting the why; only
    a User override of that specific row opens it.
  - The constitution's extract job names the new command
    among its serving tools (the starter's job table and
    this repo's laid-down `protocol/refactorer.md`,
    re-rendered from the one source), and the MCP access
    table classifies `prove extract` as a read.

  One scope call, stated plainly: the gate is not a
  godot-qa `checkers` sweep and `godot-qa all` does not run
  it — the kit's registry is for sweeps over a whole tree,
  and this judges one named proposal. It lives in the kit
  (`godot_qa.extract`) because its gates compose the kit's
  own machinery, and surfaces through the prove bridge
  beside `dupes` and `unused`.

- `gameright media`'s sfx and track modules each carried their
  own copy of the same bool-excluding number predicate
  (`_is_number`): sfx's at 2 lines, track's at 4 with the
  rationale docstring ("bools are not numbers, and a numeric
  string is a wrong type, not a coercion"). The two were
  semantically identical — the same conjunction in different
  operand order — so track's definition is now the only one
  and sfx imports it (#324). No call site's behaviour changes:
  ints and floats (including NaN and infinity) pass, bools,
  None, and numeric strings ("1e3", "nan", "0x10") are refused,
  exactly as both copies always agreed. The media suite gains
  pins for the shared identity (sfx's name IS track's function)
  and for each of those edges.

- The media assembly hot paths measured under issue #291 are
  fixed, with byte-identical outputs (the workload hashes below
  are unchanged before/after; the existing suites and goldens
  pin the rest). `tracked` no longer pays a full-frame PNG
  encode for every frame outside its [start, end) window: those
  frames are the blank, so the blank is encoded once and linked
  into the frame sequence — a 6 s clip with a 1 s window drops
  from 180 full-frame encodes to 31, removing ~26 ms of encode
  per out-of-window 640x360 frame (about a third of that call's
  wall time). `clip join` probes each clip a seam depends on
  once, up front: the seam loop re-probed the previous clip per
  seam and probed the first clip twice (6 ffprobe calls for a
  6-clip join, now 5, and the last clip's duration is never
  probed). `montage` reuses its first segment's probe instead of
  probing the same file again in the segment loop. Paired
  before/after on this machine (a shared 1.5-CPU cell; the
  pairing is the record, absolute numbers move with the cell):
  the four-segment montage workload (two tracked callouts,
  mixed cut/fade/dip joins) 112.8 s -> 82.4 s with an identical
  output hash, the 6-clip join 19.1 s -> 18.8 s, the tracked
  workload 14.5 s -> 13.6 s in the paired run and 12.6 s in a
  follow-up run. The third suspect, ChipMotion.at's per-frame
  slot rebuild, was measured and ACQUITTED (~0.1-0.16 ms per
  call, under 0.1% of a tracked call's wall) and is untouched.

- The packages index (`packages/README.md`) now has the guard the
  SSOT audit's Domain 6 found missing (#289): its per-distribution
  group claims are pinned against `GROUP_PROVIDERS` by a new test
  class beside the federation tests (`PackagesIndexGroupClaims` in
  core's `test_federation.py`). The table is itself pinned against
  entry-point discovery in both directions, so the index is now
  pinned against discovery transitively: a distribution that starts
  or stops serving a group fails the test until its paragraph
  follows. The parse reads the index's own phrasing — a paragraph
  names a group as "the <group> group" or "the <group> toolset" —
  and the bullet set is also pinned against the packages tree and
  the table, so a package added, renamed or removed without its
  index entry fails too. The prose stays hand-written: the
  paragraphs carry extraction history and caveats no generator
  should own, so the mechanical claims are guarded rather than the
  index generated.

  The guard's first run caught two live drifts, both fixed in the
  index's text here. gameright-prove's paragraph did not name the
  status group, which it has served since `status bot-status`
  landed (cluster-report followed) — the same failure shape as the
  ship group missing from gameright-godot's paragraph from 0.1.6
  until #266, which is what filed the audit finding. And
  gameright-core's paragraph named none of its four groups: it now
  states that core serves the setup group outright, the status
  group's coordinator half, and its own prove and doc entries.
  No command's behaviour, output or surface changes — a test and
  two documentation paragraphs — so this entry ships no.

- The subset readers' equivalence is guarded, and their scan is
  shared (#295, finding F-014):

  - The readability scan behind the subset files' judgements —
    the line scan that names what `parse_routes` would have
    skipped — existed as two hand-copied bodies:
    `found._routes_problem` for routes.yaml and prove's
    `_prove_rules_problem` for prove_rules.yaml, differing only
    in each file's noun and line clipping. The scan now lives in
    one place, `found._subset_scan_problem`; each judge is a thin
    wrapper keeping its own noun and clipping, so every refusal
    message is byte-identical to before (verified against the
    pre-change bodies over a generated corpus, and pinned by the
    new suite).
  - A differential suite (gameright-prove's
    test_parser_equivalence) feeds a 33-document corpus of subset
    documents — valid, invalid, and the edges — through both
    scans asserting identical accept/refuse judgement, through
    the consumers (`read_routes`, `prove_ruleset`,
    `read_job_table`) asserting agreement on the fields each
    claims to read, and through this tree's own routes.yaml /
    prove_rules.yaml and the sample project's routes.yaml.

  ship: no because no consumer-visible behaviour changes: the
  value parser was already the single `parse_routes` (#277 rode
  prove-rules on it), the per-file grammars standing on it are
  unchanged, and both judges return exactly the strings they
  returned before.

- `gameright media clip wipe --style promo` with an end card no
  longer rests its backdrop trim on whatever ffmpeg happens to
  be installed, with the reason buried in a comment (#293). The
  end card's backdrop is a grab of the comparison's last frame;
  ffmpeg 6.1 drops a frame when `settb` re-bases the stream, so
  on 6.1 a trim starting one frame before the end could come up
  empty — the end card rendered blank and the closing crossfade
  stuck. The trim already started two frames early to cover
  that, unconditionally and unexplained in code. The media
  toolset now probes the host ffmpeg's version at runtime
  (`clip.ffmpeg_version`, the `ffmpeg -version` probe the deps
  manifest declares, cached per process, None when ffmpeg will
  not answer or its banner carries no dotted version), and
  `promo` computes the trim start from it: two frames early on
  a version recorded dropping a frame at settb (6.1 today), one
  frame — the plain last-frame grab — on any other version, and
  two frames plus a plain-words notice in the wipe's output
  when the version could not be read, because an unread version
  cannot rule the drop out and a silently empty end card is the
  worse failure than a guarded render that says why. The
  notice names the unread version and the risk; it is the only
  output change, and only in that case. New tests pin all three
  shapes with the version probe stubbed at the boundary, plus
  the probe's banner parsing.

- `prove docs-size` gains the demo's repeated-sentence sweep as
  its `--dupes` mode (issue #282): over the same doc set the size
  sweep walks, sentences of `--min-chars` or more normalized
  characters (default 60) standing in two or more docs are
  reported with every home named — each a candidate for one
  canonical home with pointers elsewhere. Sameness is the demo's
  normalization (lowercase, non-alphanumerics to single spaces)
  over prose with fenced code blocks blanked out; a repeat inside
  one doc is not a finding. A repeat confessed in
  `design/doc-dupes-allow.json` with a written why stands
  resolved (INFO); an unconfessed repeat FAILs, and so does a
  stale allow entry — the dupes gate's discipline at doc scale.

- The shot group's image hot paths no longer walk pixels in
  Python (#286). `shot crop`'s hand-rolled per-pixel crop+zoom
  loop — a duplicate of the imgops operations the same module
  already imported — is now `crop_region` + `scale_exact`.
  The PNG codec expands gray / RGB / gray+alpha / palette
  sources to RGBA by extended-slice interleave (palette indices
  through one-byte translation tables) instead of per-pixel
  loops, and unfilters Sub and Up rows with whole-row adds
  (Sub as a prefix sum reached by doubling whole-row adds; the
  byte-wise add is whole-string integer arithmetic). imgops'
  nearest resample stamps precomputed rows of whole 4-byte
  pixels, `_paste` copies fully opaque row spans by slice and
  only walks rows that actually blend, the montage
  checkerboard stamps two band templates by slice, and the
  exact downscale sums blocks by 16-bit-lane integer
  arithmetic instead of a four-deep loop nest. Average and
  Paeth unfiltering stay per-byte loops deliberately: each
  byte's predictor reads the reconstructed byte before it, a
  sequential recurrence with no whole-row form — the Paeth
  predictor is inlined there rather than called per byte.
  Every output is byte-identical (the existing suites and
  goldens pin it; a written crop file hashes the same before
  and after). Only the speed changes, and it is user-visible
  on real captures — paired before/after on one machine, best
  of 3, 1920x1080 inputs: RGB decode 2,805 ms -> 98 ms,
  nearest resample 813 ms -> 122 ms (down) and 3,288 ms ->
  105 ms (up), the stitch's exact downscale 6,366 ms ->
  2,184 ms, a 960x540 crop at 2x zoom end to end 2,590 ms ->
  694 ms (the remainder is the output PNG encode, unchanged),
  Paeth decode 12,970 ms -> 10,558 ms (the inlined predictor
  only; the recurrence itself stays). The package stays
  dependency-light by design: no gameright-img / numpy
  dependency was taken — the shot group's stdlib machinery
  is the recorded design, so the loops were fixed inside it.

- The hand-copied subprocess helper twins are consolidated into
  gameright-core (#288, SSOT audit Domain 5). `gameright.core.found`
  now holds the one git runner — `_git(root, *argv, timeout=60)`
  returning (exit code, stdout, stderr) and never raising — and the
  one `gh` seam (`_gh_on_path` / `_gh` / `_gh_json`: one call's
  stdout, or None on any failure). Deleted copies: `_git` in
  changelog, cisetup and statuspacket (three further contracts for
  the same spawn), and the `_gh` trio in statuspacket and in doc's
  roadmap, whose bodies were identical apart from their docstrings.
  Every former caller of found's two-value `_git` (look, prove,
  bot-status, the Godot gates, doc's roadmap) now unpacks the third
  value. The changelog's and the packet's read-only probes keep
  their historical 30-second fuse by passing `timeout=30` — the
  changelog through a one-line contract adapter (`_git_text`, the
  shape prove's `_git_status` already used) — and cisetup's
  auto-render calls adapt from list arguments to varargs. The
  `_run_cli` twins are one helper too: it stays in core's starter
  with a `prefix` parameter, and doc's scaffold imports it, passing
  its own temp-dir prefix. No command's output, refusal wording or
  verdict changes: the suites pin those byte-for-byte, and the test
  suites' `_gh` patch seams moved to `gameright.core.found` with
  the implementation (assertions unchanged; doc's fake `_git`
  seams now return the three-value shape). One internal change is
  named plainly: cisetup's auto-render git calls previously ran
  with no timeout and let a spawn failure (no git on the path)
  raise; they now run under the shared runner's 60-second timeout
  and degrade through auto-render's existing code!=0 refusal paths
  instead. That is the auto-render runner's own failure handling,
  not a consumer-visible behaviour of any command, so this entry
  ships no.

- The starter now lays down the operating layer (issue #274 —
  the harness preservation audit's first absence: GameRight
  carried the demo harness's instruments but not its operator).
  The minimal core gains `protocol/refactorer.md`, the
  Refactorer constitution: the chartered cutter role, stated as
  the adopting repo's own charter — builders never measure
  their own work, and the Refactorer never builds — with its
  job table stated as goal statements (size-sweep, extract,
  relocate, docs-sweep, warnscan: each job one outcome sentence
  that stands true when the job is done, the serving commands
  named under it), the two-tier caps doctrine, the proof
  discipline, the hard stops, and the per-job report format
  (bytes before/after, what still stands over the floor, the
  next job, the rough edges; findings filed as issues at
  discovery; every number carrying the read that produced it).
  The job table is rendered twice from one source — prose for
  the reader, and a machine-readable data block in the
  routes/prove-rules subset shape (`jobs:` mapping job id to
  goal and tools, parseable by the core subset parser) for the
  job loop that will route by it (issue #275). The root
  AGENTS.md section gains the Refactorer actor row and
  routes.yaml a `refactorer` gate, so the role is routed like
  every other path. The core also gains
  `design/prove_rules.yaml` (issue #277's ruleset, riding the
  starter): the prove umbrella's default selection declared in
  full — every check, the default DRIFT/CLAIM/STALE mapping,
  the docs-size limit — so a new adoption runs prove under a
  declared ruleset from day one; a test in gameright-prove's
  suite holds the starter's text and the umbrella's built-in
  defaults to the same selection. Both new files are ordinary
  authored files under the starter's standing discipline: a
  re-run skips them when identical, refuses in plain words
  naming them when an adopter has edited them, and replaces
  them only under `--force` — never a silent rewrite, and not
  create-once. The `setup starter` help text names the new
  core contents, and the generated surfaces were regenerated
  for it; the registry stays at 80 commands.

- The sweep band is a first-class row of the cap checks (#278):
  the demo's two-tier pressure — a ship floor that fails, and a
  tighter band under it marking the files a size sweep works
  on — carried only the floor into GameRight; the band existed
  solely as a private re-walk inside `status bot-status`. Now
  the checks own it:

  - `prove file-cap` lists a file at or over its type's band
    floor and under its cap as a `BAND` row, with a `band`
    count in its result fields. The band floor is the type's
    declared `band` in the `file_types` section of
    `design/routes.yaml`, or — undeclared — half the type's
    limit (the demo's 5,000 under the 10,000 floor); a `--limit`
    override moves a derived band with it. A band at or over
    its type's limit names no files and is refused as a
    malformed declaration.
  - `prove script-cap` lists scripts at or over half its cap
    and under it as `BAND` rows the same way (its band derives
    from the cap in force; script-cap has no declaration layer
    to declare one in).
  - `status bot-status` reads the band from the checks' BAND
    rows, merged across file-cap and script-cap like the
    over-floor rows; its private tree re-walk is deleted.

  The band is additive reporting: over-floor verdicts, the
  OVER / DUPE / STRAY rows, statuses and exit codes are
  unchanged — a band file is pressure inside a sweep, never a
  failure, and bot-status routing still keys on over-floor
  rows alone.

- warnscan's baseline diff is scoped per area again, with
  FIXED reporting (#280): the demo saved per-area baselines
  and its non-leak diff printed NEW and FIXED, exiting 1
  only on NEW; GameRight carried the command but the diff
  was one flat whole-scan list, NEW-only. Parity, in the
  shape this scan actually has:

  - The scan's areas are its runs — import, and boot when
    the project has a main scene. Each run's output is
    parsed on its own, and every baseline row records the
    area that produced it (`{"area", "kind", "norm",
    "site"}`). The report and the no-baseline verdict read
    the merged findings list, unchanged from the joined
    parse before.
  - The diff is judged per area: a current row is NEW when
    neither its area's baseline rows nor the legacy pool
    holds it, and NEW and FIXED rows now print with their
    area. FIXED never fails; the verdict still fails only
    on NEW (or a dead run), and the result fields gain
    `fixed`.
  - Rows from areas that did not run cleanly are not
    judged: an area that did not run — or died trying —
    cannot report fixes, and the diff notes name those
    rows instead of letting their silence read as fixed.
  - Leaks leave the diffable set, as the demo had them:
    leak counts vary run to run, so leak findings no
    longer enter a saved baseline, a leak appearing since
    the baseline no longer fails the diff, and leak rows
    in an older baseline are named as never diffed rather
    than judged. Env artifacts stay excluded as before.
  - An unscoped baseline (rows with no area, saved before
    this change) reads as one legacy pool: its rows match
    findings in any area — so those findings are not new —
    and are never reported FIXED, with the diff saying so
    in plain words and pointing at `--save-baseline` to
    scope it. Nothing is silently global: an area with
    current findings but no baseline rows of its own is
    named too, its findings counting as new.
  - `status bot-status` composes unchanged: the baseline
    stays a JSON list of row dicts at
    `design/warnscan-baseline.json`, and its count now
    counts scoped rows (a finding standing in two areas
    is two rows — the baseline's own accounting).

## [0.2.1] - 2026-12-10

- The adoption guide (docs/adopting.md) now asks for the two
  artifacts the benchmark setup yardstick requires but the guide
  never mentioned (#215): step 3 prescribes a `changelog/README.md`
  in the adopting repo recording the entry scheme and the version
  anchor, and a new closing section prescribes `SETUP_NOTES.md`
  at the root — what was configured, what was deliberately
  skipped and why, and any layout seams found. Both files join
  the guide's table of the state GameRight keeps. The starter
  route to the same artifacts is filed as #234.

- Roadmap derivation reads the whole citation (#268): an item's
  state now derives from every issue it cites, not only the ones
  its `issue:` field names. DepthDriver's roadmap records an
  item's further citations as an "also cites #N" line in its
  `want` — model v3's `issue:` field named one issue, so the
  extra citations stand in the prose — and #260's derivation read
  only the field, so an item whose primary issue had closed
  derived done while its also-cited issues stood open: the
  partial citation presented as the whole. Citation collection
  now reads both shapes — the `issue:` field (one number or a
  comma list) and "also cites" clauses in the item's `want` and
  `title` (numbers as #N, joined by commas, "and" or "&") — and
  derivation, the drift read, `sync`'s pull/conflict judgement
  and the citation rule all judge an item over that full set.
  The `issue:` field remains the exclusive tie: the
  one-item-per-issue rule, the group-label checks and the edit
  refusals key off the field alone, since prose citations are
  shared references (DepthDriver's #730 is also-cited by two
  items) rather than claims. Other issue numbers in prose —
  "carries #731", "under #728's own design thread", "(#838-#841)"
  — are mentions, not citations, and are neither collected nor
  flagged.

  A citation-shaped clause the collector cannot consume fails
  `check` in plain words: an "also cites" that names no readable
  #N (no numbers, a bare number, a '#' with no digits) is quoted
  back with the fix — list issue numbers as #N, or move the
  citation into the `issue:` field — because an unconsumed
  citation would leave derivation reading part of an item's
  citation as though it were the whole, silently.

  Verified against DepthDriver's real roadmap source (read-only,
  from their origin/main): before this change, derivation read
  milestone M21 as 5 of 5 done — the relation slices' primary
  issues (#772–#776) are all closed — while the slices' own
  wants record that #728, #729 and #730 stand open past them.
  With the full citation read, M21 derives 2 of 5 done
  (In Progress): slices 1, 2 and 4 derive in-progress, exactly
  as their prose states. DepthDriver's pin still carries the
  pre-derivation release, so this is evidence about the parser,
  not a DepthDriver-side action. The command registry stays at
  80 commands; the change extends `doc roadmap`'s citation
  collection rather than adding a command.

- Shot runs now preflight `project.godot`'s declarations before
  launching: an autoload whose file is not in the tree, and an
  enabled editor plugin whose `plugin.cfg` is not in the tree, each
  get a plain-words line naming the missing path, printed ahead of
  the run's own output in `capture`, `flow`, `movie`, `fullmap`,
  `tutorial` and `textsize`. Until now a fresh clone whose project
  registers an addon the tree does not carry — the godot_ai helper,
  fetched by the project's own setup rather than committed — failed
  every shot verdict on the autoload's engine ERROR lines with no
  hint at the cause. The note is information, not a refusal: the
  run proceeds, the verdict is unchanged, and providing the file or
  dropping the declaration stays the tree's call.

- CI steps that are not order-dependent now run shortest → longest
  (Vira's direction, 2026-12-09; issue #258), with durations measured
  from recent PR runs rather than assumed. In the tests job, the
  generated-surfaces check — which needs the package installs but
  not the suites — moved ahead of every suite, and the nine suite
  steps now run in measured order (look ~0s, doc ~1s, prove ~1s,
  root ~2s, img ~3s, godot-shot ~4s, core ~7s, media ~25s,
  godot ~52s), so a cheap failure surfaces before the long suites
  are paid for. In the package-independence legs, the Godot install
  now runs only on the two legs whose suites invoke the Godot
  binary (gameright-godot, gameright-godot-shot); the other six
  packages' suites were verified to run identically — same test
  count, same skips, all passing — with no Godot on the machine.
  No check was weakened or removed: the same 13 checks gate every
  PR, in a different order.

- `gameright setup ci` emits every run step as a literal block
  scalar (`run: |`), never a plain scalar (#272). A plain scalar
  is read under YAML's comment rule — a ` #` anywhere in the text
  starts a comment and the value is silently truncated there —
  so a step whose text cites an issue reaches the runner cut in
  half, its quote unterminated. That is the failure DepthDriver
  hit in their issue #906: the steps that truncated there were
  DepthDriver's own hand-added guard steps in their owned copy
  of the workflow (their "Surface not touched by this change"
  steps citing their issue #894), not generator output — but the
  generator's own run steps were plain scalars too, modelling
  exactly the shape that broke, and one citation-bearing step
  text away from the same truncation. The block-scalar shape
  carries the text verbatim, so the command a step runs is the
  command the generator wrote, whatever the text contains; the
  changelog job's run step already had the shape, and the
  discipline is now uniform across the checks workflow and the
  auto-render workflow.

  Generated workflow text changes for every tree, deliberately:
  each `run: <command>` line becomes `run: |` with the identical
  command indented beneath it — no command, job, or step changes
  — so an adopter tree's installed workflow reads as drift under
  `setup ci --check` until it is regenerated with `--force` or
  the two lines are edited to the new shape by hand. The test
  suite pins the round-trip: it reads every emitted run value
  back under the scalar rules and checks it against the intended
  command, including a generated step whose text cites an issue
  (the #906 shape, byte-complete after this change), and it
  models the comment rule itself so a regression to plain
  emission fails as a truncated value, not as a style nit.

- Docs brought current with the shipped tools, closing the
  #111 feature inventory audit's three documentation residuals
  (#265, #266, #267) — wording only; no tool behaviour changes.

  docs/non-godot.md's code-map seam no longer describes
  UNMAPPED coverage as basename-matched with issue #147 open:
  the whole `doc code-map check` diff is exact — a live file
  counts as mapped only when a row lists its exact resolved
  path or a folder tick stands above it — #147 is closed, and
  the fix shipped in 0.2.0 (the basename tolerance survives
  only in the `row` and `patch` lookups). Verified live
  against the current code: on a scratch package tree listing
  one package's `cli.py`, the same-named sibling in the next
  package is named UNMAPPED, where the old coverage passed it
  silently.

  packages/README.md's index now names the shipped surface it
  omitted: the doc entry gains `doc roadmap` and `doc new`,
  the prove entry gains `prove file-cap`, and the godot entry
  gains the whole ship group (`ship mips` / `export` /
  `check` / `postexport` / `notes`) — checked against the
  live registry (80 commands; `generate --check` and the
  showcase check both pass with the producer stamp current).

  The two package READMEs gain the modes they omitted:
  gameright-doc's roadmap bullet names `sync` — the one
  roadmap action that writes based on GitHub state, pulling a
  cited item's stored status forward when its issues close
  (all of them, for a multi-issue item) and importing
  labelled unclaimed issues into the holding pen — and
  gameright-core's status-packet bullet names the roadmap
  read source (issue #216: `checkout` by default, `github`
  for the default-branch read through `gh`, chosen per watch)
  and the derivation that rides the github mode (a cited
  item's state derives from the run's live issue read;
  a checkout read names its figures source-state, UNMEASURED
  against the board).

- The workflows `gameright setup ci` generates were audited
  against the shortest-first CI direction (#259): within a job,
  steps that are not order-dependent run shortest first, and
  dependent steps keep their order. Every job the generator
  emits — the changelog job, the seven check jobs, and the
  auto-render job — is a pure dependent chain (checkout,
  setup-python, the pinned install, then the job's single
  check), so there were no independent steps to reorder and
  the generated workflow text is unchanged: a fresh generation
  is byte-identical to what the previous release generated,
  and no adopter tree needs to regenerate. What the change
  adds is the pin: the generator's test suite now classifies
  every emitted step and fails on a step outside the chain
  that has not been duration-classified, or on independent
  work steps emitted out of shortest-first order — so a
  future template change cannot silently reintroduce
  long-before-short ordering.

- Generated surfaces now carry their producer identity in the
  artefact (waste-audit R4, #249). `generated/catalog.md` gains a
  `Producer:` line, `generated/mcp_tools.json` becomes a document
  object with a `producer` stamp and the `tools` array (unchanged in
  shape and order — nothing in the repo parsed the file as a bare
  array; the MCP server renders its list from the registry
  directly), and every showcase page carries the stamp as an HTML
  comment. The stamp is the producing gameright version, the
  command count, and a sha256 fingerprint of the registry content
  the surface was generated from — the fingerprint is the
  load-bearing part, because the 2026-12-09 failures were
  same-version regenerations from stale or partial-registry
  installs silently producing truncated surfaces (a 74-command
  catalog from an 80-command registry). The stamp is a pure
  function of the registry and the version — no timestamps, no
  paths — so identical inputs stamp byte-identically anywhere.

  Both `--check` modes verify the stamp from the file itself.
  `generate --check` recomputes the current registry's fingerprint
  and fails in plain words naming both fingerprints when a file's
  stamp disagrees; a file with no stamp fails as unstamped, never
  as matching. `tools/showcase.py --check` verifies each page's
  stamp against the catalog's current stamp the same way, and the
  showcase refuses to generate from an unstamped catalog. Tests
  simulate the truncated-registry case in both directions, the
  unstamped case, and byte-stable regeneration.

- The imglib library inside gameright-img drops the dead code
  Cutter's function sweep flagged (#287), each name re-verified
  against the current tree before removal. Gone: `color.dist`
  (zero callers; the vectorised `key.rgb_dist` and
  `color.delta_e` are the live distance paths — its orphaned
  `import math` goes with it), `key.strip_rim` (zero callers;
  superseded by `matte.key`'s despill stage — its private
  constants `RIM_HUE_WIDTH` / `RIM_SPILL_MIN` and the module
  docstring's rim-strip mention go with it), `key.looks_like_plate`
  (zero callers; superseded by `plate_border_refs` and matte's
  plate detection), and `compare.compose_group` (zero callers in
  this repo — gameright-godot-shot composes through its own
  `imgops.compose_group` — and presented as public API nowhere:
  not in the package README, not in docs/, not in the imglib
  package docstring, whose compare summary names only pixel diff,
  heatmap, score and montage). `compare.grid_shape`, whose only
  caller was `compose_group`, goes with it; godot-shot's separate
  `imgops.grid_shape` is untouched. Two merges ride along:
  `geom.fit_axis` (zero callers) is folded away, leaving
  `geom.fit_box` as the one crop-and-fit entry point, and
  `overlay._font` — a one-line wrapper returning the imported
  `FONT` constant — is inlined at its single call site. In the
  tests, the identical `tearDown`/`_run` pair repeated across
  four classes in test_img.py (GoldenSurface, UnreadableInput,
  UnusableOutput, UncreatableOutput) is hoisted into one shared
  `_TempDirRunMixin`. No command, help, catalog or MCP surface
  changes — the generated surfaces check passes untouched — and
  no behaviour changes for any caller, because every removed
  name had none.

- Docs (#204, from the #111 inventory audit): docs/look.md no
  longer says `look context`'s --root "defaults to this package's
  own checkout" — it defaults to the project tree the working
  directory is in, by the shared marker walk, and refuses in plain
  words outside any tree, as the code and test_context.py have it.
  The page's `changed` bullet now documents --scope (path-prefix
  filtering, also over a --since range) and --per-path (commits
  listed per --history path, default 5), and its `stat` bullet
  documents --max (files listed for a folder or glob, default 40).
  docs/godot.md's `scripts` line now documents --path (one .gd file
  or folder; default the scripts/ and tools/data/ trees) and
  --top-funcs (largest functions listed per file, default 6).
  Wording only — no tool behaviour changes, so ship: no.

- `shot movie`'s cut gate is honest, and it has an opt-in
  lenient mode (#230, #233). A refused cut no longer reports
  "the recording did not reach its end mark" whenever anything
  goes wrong: it reports the verdict's real reasons — the error
  lines the verdict counted, the first one quoted; a closing
  still that never landed; the exit code — and states the marks'
  true state, so a recording that reached its end mark is never
  reported as missing it. A refused cut also keeps its raw
  frames and names the folder, so the footage can be re-encoded
  by hand instead of being thrown away with the clip. The new
  `--lenient` flag cuts anyway over a failed verdict when the
  end mark was reached — the mode for archival or frozen trees
  whose own errors cannot be fixed — and the result stays FAIL,
  labelled in the output and the RESULT fields with the
  failures the clip was cut over, so lenient footage never
  poses as a clean PASS. With no end mark there is no complete
  recording to save, and `--lenient` refuses like the default.

- Status packet roadmap derivation (#264): the packet's roadmap
  reads now derive item state the way `doc roadmap` does (#260),
  instead of trusting the source's stored `status:`. In github
  read mode, a cited item's state is computed at packet
  generation from the run's own issue read of the repo — the
  packet already reads every issue through `gh`; no second read
  is made — done when every cited issue is closed, in progress
  when some are, planned when none is. `manual:` items keep
  their declared state, the holding pen and the headline counts
  are computed from the derived states, and the stretch phase
  can flip on derivation exactly as it does in the model.
  Citations are collected identically to the doc reader: the
  `issue:` field plus the "also cites #N" clauses in an item's
  `title`/`want` prose, consumed with #268's strict list rule
  (numbers joined by commas, "and" or "&"; a #N after other
  prose words is a mention, not a citation), so the same source
  yields the same citation set — and the same derived states —
  in both readers.

  The layering is the mirror the codebase already uses, now
  pinned: core stays stdlib-only and does not import doc, so
  the derivation rule is mirrored in the packet's summary
  reader, and gameright-doc's test suite runs shared roadmap
  fixtures through both readers asserting identical verdicts
  (headline counts, pen split, stretch counts and phase, and
  the changed-item list), including a fixture whose stretch
  phase flips on derivation and one whose board read is
  partial. Before this change the mirror had already drifted:
  the summary reader's subset did not know the `manual:` field
  #263 introduced, so the packet could not summarise a roadmap
  carrying one — including this repo's own.

  Degradation keeps doc's honesty. The derivation runs only
  where the roadmap text and the issue states come from the
  same GitHub universe in the same run; a checkout read derives
  nothing, and a cited issue missing from the run's issue read
  degrades the whole derivation — a partial read is no read.
  An underived section carries `roadmap.derivation` as
  `{"state": "source-state", "reason": ...}`, a derived one as
  `{"state": "live", "changed": [...]}`, and the per-repo
  summary line appends the derivation's own line after the
  provenance, so the `github main@<sha>` on the line never
  silently covers a figure that was not derived: "state NOT
  derived: …; the state shown is the source's stored status —
  source-state, UNMEASURED against the board". A roadmap
  citing no issues carries no derivation entry, as the doc
  surfaces print no derivation line for one. The command
  registry stays at 80 commands; no generated surface changes.

- Public surfaces brought current with the 0.2.0 release (the
  claims-vs-live audits' findings, #250–#254). The README no
  longer describes the harness as "at 0.1.x" — it names 0.2.0.
  PyPI's long description for the metapackage is this README, so
  the corrected sentence is the source fix; the live PyPI page
  itself only changes when 0.2.1 is published. The README's
  benchmark passage no longer lists the full-tier trial and the
  setup-cost replication as still owed — both landed at 0.1.6 and
  stand in the benchmark record; the one cell family still owed
  is the MCP-enabled with-arms (#188). The showcase framing's
  Try-it lines no longer call the sample project "planned": it
  ships in examples/sample-project (Lantern Hollow), and the
  line now points there. And the showcase's honesty mechanism
  gains a pin: a new test holds the site header and footers to
  the version and command count the generator derives from
  pyproject.toml and the catalog (checked against the catalog's
  producer stamp), so a hand-carried version or count in the
  template fails the test suite when the values move instead of
  leaving the floor naming a superseded release.

- Roadmap truth (#260): a roadmap item's state now derives from
  the GitHub board instead of being trusted from the source. An
  item cites the issue it tracks — `issue: 123`, or a list,
  `issue: 123, 124` — and `list`, `show`, `render` and `check`
  compute its state live through the `gh` CLI at generation time:
  done when every cited issue is closed, in progress when some
  are closed, planned when none is. The board is the source of
  truth; the roadmap is a view, and the stored `status:` is only
  the offline fallback. An item citing no issue must carry
  `manual:` with the reason its state is kept by hand — its
  stored status is then its state by declaration — and `check`
  fails, in plain words, an item with neither a citation nor a
  manual reason. Rendered artefacts (the README block, ROADMAP.md,
  the badge) are checked against the derived state, so a roadmap
  frozen while its issues closed now fails its own check.

  Derivation degrades honestly. Where the board cannot be read
  whole — no `gh`, unauthenticated, offline, no inferable repo, or
  a cited issue that does not answer — the surfaces fall back to
  the stored statuses and say so ("state NOT derived …
  source-state, UNMEASURED against the board"), and `check`
  returns INFO for the derivation pass rather than failing every
  offline run or silently passing it; the file↔source drift
  verdict is unchanged in strength. Every output names the
  derivation when it runs: which items' derived states differ
  from the stored fallback, or that the board agrees. `sync`
  keeps its two jobs derivation does not do — importing labelled
  issues into the holding pen, and pulling stored statuses
  forward (a multi-issue item only when all its cited issues
  have closed) so offline reads start from a fresh fallback; the
  `issues` drift read words board-vs-fallback disagreements in
  the same framing. The earlier design — a reality pass that
  flagged mismatches plus a `--from-issues` flip mode — was
  dropped on Vira's ruling before any of it was built: there is
  nothing to flip when no state is stored.

  GameRight's own roadmap complies with its new check with
  derivation live: the ten pre-issue-tracking P1 items carry
  `manual:` reasons, `second-reference-project` cites #97, and
  the check passes with every cited item's derived state agreeing
  with the source. The sample project's five items are marked
  manual (a fictional project has no board) and its captured
  check output is unchanged. A read-only pass over DepthDriver's
  roadmap source (their data, mid-reconciliation on their side)
  derives live and finds 28 items whose derived state differs
  from the stored status, with all three rendered surfaces stale
  against the derived state. The command registry stays at 80
  commands — the change extends `doc roadmap` (a new `--manual`
  option on `add`/`set`) rather than adding a command — and the
  generated catalog, MCP tool list, and showcase site are
  regenerated.

- The shot protocol's standing scene-name -> flag mapping is
  retired (#239). `--gameright-shot-scene=` now carries the scene
  name GameRight was given, verbatim, on every run — captures,
  flow headers, and the record modes that build on flows: the
  tree's own driver resolves names to scenes. The mapping was the
  frozen demo's driver vocabulary (hub shot as camp, title /
  splash / fs_gate as themselves, and any unrecognized name
  silently shot as dungeon), and the demo cannot be driven by
  GameRight at all since the `--wdb-shot-*` rename, so the table
  had no live consumer whose behaviour deserved preserving; its
  dungeon fallback was a silent surprise of the family #207
  removed from capture. Aliasing remains available where it
  belongs — as data: a `tools/data/scenes.json` entry's `flag`
  still overrides the name for that scene. A tree whose driver
  relied on the built-in aliases declares them there now.

- The ship group's two hardcoded demo paths are now the tree's own
  declarations in the `ship` section of design/routes.yaml (#208):

  - `ship postexport`'s streamed music is the tree's `music:` list
    (or `--music`, which still overrides). There is no built-in
    list any more: a tree that declares no music stamps with no
    streamed music and the stamp says so in plain words, instead
    of FAILing on the demo's filenames. A tree that declares music
    it does not carry still FAILs — the declaration is the tree's
    own promise — and `ship check` now names missing declared
    music files before an export does. The demo/WDB trees declare
    the two files they have always shipped
    (assets/audio/music_dungeon.mp3, assets/audio/music_hub.wav)
    and behave exactly as before.
  - `ship mips`' import folders are the tree's `mip_dirs:` list,
    replacing the defaults wholesale when declared. Undeclared,
    the current folders stay the default — assets/sprites,
    assets/tiles, assets/props, assets/fx, the conventional Godot
    texture homes — but they are now a stated default: the
    command's help and output name the folders in force and where
    they came from, and docs/godot-ship.md documents both
    declarations.

  A `music` or `mip_dirs` value that is not a list of paths inside
  the tree is refused in plain words by `ship_config`, like every
  other malformed ship declaration.

- `shot bake-check` and `shot capture` no longer hardcode the WDB
  demo's data. Bake pairs are declared per tree in
  `tools/data/bakes.json` — one object per pair naming `png`,
  `source` and `stamp` — and capture's scenes are declared in
  `tools/data/scenes.json`, each a `name` plus an optional `flag`
  (the protocol flag the tree's driver knows the scene by; the
  demo's hub-under-camp alias is now data, not code). The demo's
  two pairs and six scenes survive as the worked example in
  docs/godot-shot.md, and a tree carrying that declaration sees
  exactly the old behaviour. Two verdicts sharpen, deliberately:
  a tree with no bakes file gets an INFO naming the declaration
  instead of a silent pass over the demo's pair names, and a
  declared pair whose files are both gone now FAILs as a stale
  declaration instead of being skipped. Capture on a tree with no
  scenes file accepts any scene name as before, under the
  protocol's standing flag mapping; on a declaring tree an
  undeclared `--scene` refuses in plain words before any launch,
  listing the declared scenes, and the default scene is the first
  declared one.

- `shot` runs can now ask the game to present itself:
  `--gameright-shot-show=` no longer hardcodes 0 (#231). The
  value rides `ShotConfig.show` into the protocol argument
  verbatim — 0 keeps the game hidden (the default, unchanged),
  1 presents it in its window. `capture` takes `--show`; a flow
  header can declare `show`; a movie catalog entry (or its
  scenario) can declare `show`, and `movie --show` overrides
  the catalog's, with the unasked default leaving the composed
  flow's value standing. Nothing changes for a run that does
  not ask.

  The request exists for shot hosts that mount the game in an
  uncontained viewport inside a small window: Godot's movie
  maker records the root viewport, which never receives the
  game, so every recorded frame comes out identical black —
  174 of 174 frames in both testbed runs that found this. A
  host shaped like that records with `--show 1`. Stills were
  never affected. The issue's alternative — detecting the
  all-black movie and refusing — is not in this change: the
  movie path inspects no frame pixels today (the verdict reads
  the closing still and the run's output), and identical frames
  are not by themselves proof of black ones (a still scene is
  identical too), so a trustworthy detector is new machinery
  for a separate filing, not a rider on the flag.

- `setup starter` now lays down the two records the adoption
  guide asks for but the lay-down never produced (#234):
  `changelog/README.md` — the changelog scheme's local record
  (the entry scheme and the version anchor, 0.1.0 for a new
  line, with how the first release picks the anchor up) — and
  `SETUP_NOTES.md`, the setup record's skeleton, its
  configured section pre-filled from the run's own facts
  (modules, surfaces, code roots, the generated surfaces).

  Both are a new ownership class in the starter, **create-once**:
  written only when absent, reported by name when present, and
  never compared, overwritten or refused over on any re-run —
  `--force` does not reach them either, since both files exist
  to be edited by the adopter (the notes record the actual
  setup; the anchor moves at the project's own releases). The
  run's closing accounting verifies their presence, never
  their content, and the laid-down protocol index classifies
  them as create-once. Docs: game-setup.md now prescribes the
  same two records on the new-project path (and names the
  starter as that path's lay-down), core.md's starter section
  and adopting.md's step 4 describe the class, and the
  `--force` help states the carve-out.

- Surface drift closed (#206, from the #111 audit): the `prove contracts`
  help text now states the check's full scope — every registered handler
  resolves, the CLI parser carries every command, and command ids and MCP
  tool names are unique (the uniqueness leg was always checked but never
  named; the generated catalog, MCP descriptions and the showcase capture
  are regenerated to carry the true text). That shipped wording is why
  this entry is ship: yes; the rest is docs accuracy — roadmaps.md's
  cross-reference anchor to the doc.md roadmap heading gains the `sync`
  it omitted, so the link resolves, and the whole-group brackets for
  ship, shot, lint and img gain the `about` command each omitted (the
  media group's heading enumeration takes the same bracket form, with
  `about` included), so every group enumeration in the docs matches the
  registry.

- `doc task`'s generated index no longer sorts the demo's owners
  (build/web/bot) first by built-in rule. The index order is now the
  tree's own declaration: owners named in `task_owners` in
  design/routes.yaml list in declaration order, any other owner
  follows alphabetically, and a tree that declares nothing gets a
  plain alphabetical index. A tree that wants the old build/web/bot
  order declares those names in that order and keeps it — the
  demo/WDB trees do exactly that, so their indexes do not move. A
  tree that relied on the undeclared built-in priority without
  declaring it will see its index reorder to alphabetical on the
  next `doc task index` (or `new`/`update`/`done`) refresh; that
  reorder is this fix working, not a regression.

- `doc tunable` now honours the glob its docs always claimed: the
  tunables files are discovered in the tree by filename alone —
  `design/tunables.md` is the `main` system and every
  `design/tunables-<system>.md` declares the system named by its
  suffix, so a tree's fifth tunables file (say `tunables-ai.md`) is
  read like any other instead of silently never read. `--system`
  accepts any system the tree's files declare; naming one they do
  not refuses in plain words naming the declared systems, never a
  silent empty read. A merged read keeps the demo's order —
  `tunables.md`, then combat, world, economy — with any further
  declared systems after, alphabetically, so demo-shaped trees see
  no change (#202).

## [0.2.0] - 2026-12-09

- The benchmark provability program (#110) gets its durable
  machinery and its first replicated current-version cell.
  benchmarks/README.md now states the cell matrix (subjects ×
  batteries × arms × versions, with each cell's status) and the
  publication rule a number must meet before a public surface
  may quote it; the recorder learns the boot-context battery
  shape (a `with-boot` arm and per-run rendering for battery
  subjects, pinned by tests). The attrs-boot subject is stood
  up as the suite's generic-path subject, and its boot-context
  battery — first measured under #97 at n=1 per arm on 0.1.5,
  against the harness — is replicated on the published 0.1.6
  line at n=3 per arm: every run answered 5/5, and the direction
  is unchanged (with-boot median 516,662 total tokens vs without
  182,345; per-run numbers in benchmarks/results/SUMMARY.md).
  The README's token-efficiency claim now carries the audit's
  qualified wording and links the record, and the canonical
  adoption prompt pins and reports the installed version and
  registers the MCP surface, so the documented setup is the
  measured one. The owed remainder — MCP-enabled cells (#188),
  the tightened-definition full-tier trial (#189), setup-cost
  replication (#190), and the guard matrix on the current
  version line (#191) — is tracked as issues; #110 stays open
  as the program umbrella. Docs and benchmark records only; no
  shipped tool behaviour changes.

- `prove load-graph` now enforces the routes buckets the starter
  declares (#187, restoring the demo checker's parity — the
  declarations were inert schema). A tree that declares
  `conflicts_with` gets its pairs judged: an unknown source or
  target fails, and a pair whose trigger phrases share a content
  token fails, since the pair is declared un-readable-together
  precisely because their triggers overlap. A declared `boot_max`
  is structural law: every boot path needs an entry listing the
  boot doc itself and the agents file, every listed doc must
  exist, and a boot doc may not instruct its reader outside its
  declared set. `fetch_ban` fails a doc that carries one of its
  banned phrases, naming the phrase and the doc. Byte budgets
  join them as a new `boot_budgets` section of routes.yaml —
  per-file caps, summed read-set caps, and an `unbudgeted` list —
  replacing the demo's separate bot-only budget file; when
  budgets are declared, every boot file needs a cap or an
  unbudgeted entry. An absent or empty bucket is not judged:
  the buckets stay à la carte, and the starter's skeleton now
  says so, with the budget shape shown in comments.

- Docs accuracy pass from the #111 feature inventory audit:
  the shipped docs' claims now match the proof record. The
  README tagline and the root package description no longer
  state "token-efficient" unqualified — the claim stays, in
  the qualified wording the record already uses (a claim this
  project tests in the open, negative results included), and
  the README's token-efficiency passage points at the evidence
  section; the Unity/Unreal portability sentence now carries
  the proof's own status ("the portable claim is proven once,
  and the proof's seams are on the record"). Core's docs
  describe what core actually ships: six commands, not five —
  `setup starter` joins the core package README's module map
  (with its `gameright.core.starter` module), the setup page
  gains a `setup starter` section, install.md's core-only
  example names all six commands, and the README's core table
  row surfaces the MCP server, setup ci/starter and the status
  packet. docs/non-godot.md's last present-tense #165 line is
  past tense now: the file-cap job *was* red under the
  published rule; the fix rides 0.2.0 and published 0.1.6
  still carries the defect. Wording only — no tool behaviour
  changes (#199, #200, #201).

- `doc code-map check`'s UNMAPPED half now judges coverage the
  exact way its MISSING and DUPLICATE halves always did: a live
  script counts as mapped only when a row lists its exact resolved
  path (bare ticks resolving against their folder, as everywhere
  in the format) or a folder tick stands above it (#147, found by
  DepthDriver's adoption against its real tree). Coverage used to
  accept the basename/stem tolerance `matches()` gives row and
  patch lookups, so on a Python package tree — where basenames
  repeat by design, one `__init__.py` and one `cli.py` per package
  — a single listing "mapped" every same-named file, a dropped
  listing passed check silently, and a listed `store.py` even
  covered a live `store.gd`. The tolerance itself is unchanged
  where it belongs: `row`, and patch's add/remove/rename lookups,
  still find a file named loosely. A map that was honestly complete
  verdicts exactly as before; a map whose completeness rested on
  shared basenames now names the files no row actually lists.

- Install remedies printed for missing dependencies now name
  the published distributions instead of repo checkout paths
  (#116). `prove deps` reported the optional godot-qa kit with
  "get it: … `python3 -m pip install ./packages/gameright-godot`
  (from this repo)" — a command only a GameRight checkout can
  run, printed for exactly the PyPI-installed users who do not
  have one. The remedy is now `python3 -m pip install
  gameright-godot`, the same shape as the Pillow remedy and the
  Godot download URL. The sweep fixed the whole class, not just
  the reported line: the identical checkout path in the
  `prove dupes` / `prove unused` missing-kit note
  (`gameright.godot.prove`) and the img surface's install hint
  (`python3 -m pip install gameright-img`, whose message also
  dropped its "(from the GameRight checkout)" tail and the repo
  path in docs/img.md). Every other bundled remedy already
  named a package manager, a download URL, or a PyPI package.
  Contributor-facing checkout instructions — install.md's
  "From a checkout" section, the package READMEs' editable
  installs — are unchanged: they address people working on
  GameRight itself, who do have the repo. Tests pin the new
  texts: no bundled manifest remedy may name a repo path again,
  and the godot-qa and img hints name their distributions.

- `gameright doc new` scaffolds one design or protocol doc in a
  single command (#180) — the residual half of audit #141's
  Finding 6. Adding a doc to an adopted tree was a manual
  three-file transaction (the file with its prescribed header,
  a routes entry, an index row) that the checkers then policed
  for drift; now one command performs it: the doc file from the
  prescribed template, a door in `design/routes.yaml` carrying
  the caller's `--read-when` phrases (a gate, its `when` the
  phrases slugified, for a protocol doc), and the row in the
  folder index (the design index's Topics table, or a
  Doc | Covers | Status table). The words are the tree's own:
  a design doc's kind and any lifecycle are judged against the
  vocabularies the folder index's status key declares — there
  is no shipped default set — and a lifecycle defaults to
  `open` only when the tree declares it. Refusals are plain
  words before any write: the name taken as a file, a route or
  an index row; an unknown kind or lifecycle, naming the
  declared words; a folder not adopted (no index — the refusal
  names `gameright setup starter` as the way in); an unreadable
  routes file; no doors/gates section or index table for the
  entry to join. The three legs are composed in memory first;
  a write failing mid-transaction reports exactly which legs
  landed, and the run finishes by running `prove load-graph`
  over its own work, failing when the routing check names the
  new doc. `--dry-run` composes and reports, writing nothing.
  The adopting guide's routing passage and the doc surface's
  page in docs/doc.md name the command at the moment an adopter
  adds a doc.

- Docs walk (#114): docs/non-godot.md's account of the attrs
  portability proof no longer calls issue #165 open or its
  file-cap defect current — the per-type dupe-scope fix is
  recorded as landed (in the 0.2.0 pool; published 0.1.6 still
  carries the defect), and the page's closing line follows.
  The walk itself — clean-venv installs of published 0.1.6,
  the adopting guide's steps run literally on scratch trees,
  the starter lay-down, and a mechanical check of every
  command the walked docs name against the shipped registry —
  is recorded on #114; the drift it found on the wiki is
  filed as #194 for the front-door work.

- `prove file-cap`'s duplicate-basename rule is no longer
  Godot-shaped (#165, found by the attrs portability proof). The
  rule now counts in a per-type scope a tree declares in its
  `file_types` section — `dupes: roots` (a basename counts across
  the whole code-root set, the old behaviour), `package` (it
  counts within one directory only), or `off` — plus a
  `dupe_allow` list of basenames the rule allows anyway.
  Undeclared, the scope follows the type's extensions: gdscript
  stays `roots` (class_name registration is project-wide, so a
  Godot tree's verdicts do not move), python becomes `package`
  (modules resolve by dotted path, so the same basename in
  another package is a different module — and an `__init__.py`,
  one per package directory by construction, is never a dupe).
  A Python adopter's generated CI is green out of the box again;
  a tree that wants the old cross-root counting for python opts
  back in with one declared line.

- The adoption guide's full tier now has a prescribed shape
  for a non-Godot, Python-package project (issue #132, the
  question DepthDriver's adoption breakdown filed). Until now
  "full" was written only in the Godot shape — first-party
  scripts move under `scripts/`, completion checks over `.gd`
  files, `prove script-cap`, the shot protocol — so a Python
  package adopting fully had no defined target. docs/adopting.md
  gains a full section stating the same tier for a package
  project: the docs and the two-folder split move, the code
  does not; the `code_roots` declaration in design/routes.yaml
  stands in for the `scripts/` move; code-map completion is
  stated over the declared roots' `.py` universe (the exact
  UNMAPPED / MISSING / DUPLICATE diff); the roadmap, tasks,
  tunables, and changelog surfaces are restated per surface;
  CI is wired by `setup ci` with the tree's real surfaces; and
  `prove file-cap` with its per-type scopes (#165) is the
  size-and-duplication discipline. The engine-only pieces —
  the `scripts/` move, `script-cap`, the shot protocol, the
  runtime gates and godot-qa checkers, the ship group's Godot
  targets — are named not applicable rather than silently
  unmet, and the tier closes with completion checks stated so
  they cannot pass over an empty tree. DepthDriver is the
  named instance the question came from; attrs, the #97
  worked example, satisfies the tier today (verified against
  its tree, and against a `setup starter` lay-down on a
  scratch package tree, when the section was written).
  docs/non-godot.md points at the new section and its seams
  record is brought current (#165 fixed; the code-map
  UNMAPPED exactness gap named as #147), and docs/doc.md's
  pointer follows. Writing the tier also exposed one tool gap,
  filed separately as #183: `look xref`'s default search
  paths are Godot-shaped directory names and ignore declared
  `code_roots`, so the tier's lookup check is stated over
  `look func` until that lands.

- The full-tier trial under the tightened full-configuration
  definition (#189) is recorded. A fresh full-tier setup at
  published 0.1.6 moved all first-party scripts src/ → scripts/
  (80 live scripts, code-map non-vacuous at mapped=80,
  script-cap stray=0) and stands as the new full golden state;
  the 0.1.1 partial-configuration golden is preserved as a
  backup and its rows stand as measured, under their note. The
  setup row (8,690,937 input / 30,041 output tokens) and six
  with-full job runs — prompts A and B, three per prompt, all
  passing the subject's mechanical check — are in
  benchmarks/results/results.jsonl, rendered in SUMMARY.md.
  Prompt A (0.1.6 runs): median 1,407,448 total tokens
  (1,396,138 input · 11,310 output), 3/3 succeeded. Prompt B:
  median 2,859,882 (2,846,434 input · 13,448 output), 3/3
  succeeded. All six runs carry env_mcp unavailable (†) — this
  runtime cannot attach MCP servers, so they measure the CLI
  surface only; the MCP-enabled comparison remains owed under
  #188. The summary's with-full medians now blend the 0.1.1
  partial rows with these tightened-definition rows, per the
  renderer's standing behaviour; the per-version rows stand
  individually in the record. Benchmark records only; no
  shipped tool behaviour changes.

- The open-rpg-guard job matrix is re-run on the current
  published line (#191): at GameRight 0.1.6 the without and
  with-simple arms join the with-full rows from #189, three
  runs per arm per prompt, completing the current-version
  matrix in benchmarks/results/. A fresh 0.1.6 simple setup
  (canonical prompt, hash-recorded) provides the with-simple
  golden snapshot. Prompt A holds 3/3 in every arm, with
  medians below the without arm for both tiers; prompt B's
  success rate collapsed in the without and with-simple arms
  (0/3 each — the behavioural work passed in all six runs and
  the changelog entry's exact form failed in all six, by two
  different mechanisms, each recorded per row) while
  with-full held 3/3. All with-arm runs are CLI-surface only
  (†); the MCP-enabled cells remain #188's. Numbers are
  recorded as they landed, per prompt, never blended.

- `prove load-graph` now checks the folder indexes against the
  filesystem, the residual half of audit #140's "neither got
  right" #2 (#179). The routes half was already covered both
  ways; the index tables themselves — `design/README.md` and
  `protocol/README.md`, in the `Doc | …` shape the starter lays
  down — were read by no check, so a renamed or deleted doc
  left a dangling row every check passed, and a doc added
  without a row was invisible to the index's readers. Now every
  governing row's Doc cell must resolve to a real file (the
  design index's `When … | File` topic lookup names its docs
  too, and counts), and every doc in either folder must carry
  a row, with plain-words failures naming the row or the file.
  A doc rowed twice in one table fails as a duplicate — the
  code-map's discipline — while the same doc named by two
  different tables (a foundation table and the topic lookup)
  is the prescribed shape, not a conflict. The exempt buckets
  are the routes rule's own (changelog / refs / tasks), a
  folder's README files are indexes rather than docs they
  name, and a folder with no index degrades to a plain line
  instead of failing: the surfaces are à la carte, so an
  unadopted index is stated, never failed, and the check never
  passes vacuously over an index that is not there.

- The benchmark renderer stops blending GameRight versions in its
  job medians (#220), the flaw the #189 full-tier trial exposed:
  SUMMARY.md's with-full medians mixed the 0.1.1-era rows — recorded
  under the superseded partial configuration — with the 0.1.6
  tightened-definition rows. Job medians now follow the same
  per-version grouping the setup medians take in #217: within each
  prompt, each arm's table row is the newest version measured for
  that arm (its counts feed the preliminary note, its medians feed
  savings and break-even), and older versions render below the
  table as their own labelled historical lines. The boot-context
  battery's medians and direction verdict take the same grouping —
  the current record there is single-version, so its render is
  unchanged. No recorded figure changes: results.jsonl is
  untouched, and single-version cells render exactly as before.
  Re-rendered, the with-full headline is the 0.1.6 group alone —
  Prompt A median total 1,407,448 (input 1,396,138 · output
  11,310), Prompt B 2,859,882 (input 2,846,434 · output 13,507) —
  with the 0.1.1 groups standing as historical lines (4,450,808 and
  4,466,798), and Prompt B's full-tier savings change sign on the
  strength of the current version's runs alone: from −1,035,309.5
  blended to +264,031 at the headline. Tests pin the no-blending
  rule for both renderers.

- `prove load-graph` now validates the status vocabularies the
  design/protocol prescription (issue #155) closed but nothing
  checked — the residual half of audit #141's Finding 4. Where a
  tree's folder indexes declare the vocabularies in their status
  keys, the check reads them from the indexes (never a list
  hardcoded in the checker, so a tree is judged by its own words)
  and holds three surfaces to them, the kind and lifecycle axes
  kept separate: a routed design doc's `Status:` header must name
  a declared kind (a missing header fails too), a routed protocol
  doc's Status line must name a declared lifecycle, and every
  Status cell in the indexes' own tables must name a declared
  lifecycle. Failures are plain words naming the file, the
  offending value, and the declared words. A tree whose indexes
  declare no vocabulary for an axis is not judged on that axis —
  the check prints a note saying so instead of passing silently
  or inventing a default. Starter-laid trees, whose templates
  carry exactly the declared words, pass unchanged.

- Partial installs now say what they are (issue #115). The
  bare `gameright` menu marks each phase group that no
  installed toolset serves as not installed, naming the
  distribution that adds it (`pip install gameright-look`,
  and so on), and invoking such a group — bare or with a
  command under it, like the doc walk's `gameright look
  xref` — degrades to a plain-words INFO naming the same
  distribution instead of dying in argparse on an empty
  choice list. The group-to-distribution mapping is one
  declared table in the registry, pinned by the federation
  tests against entry-point discovery (each provider loaded
  alone must register only into groups that name it), so the
  hint cannot drift from the federation's real shape. A full
  install is unchanged: with every group served, the menu is
  byte-for-byte the menu of before. Found by the Marketing
  #114 doc walk of the published 0.1.3 in clean venvs.

- The docs now name the carrying release for the `protocol/`
  half of the prescribed design-documentation system (#159).
  The prescription (issue #95, PR #155) merged after the
  v0.1.5 tag, so the 0.1.5 docs contain no `protocol/` content
  at all; its changelog entry was labelled 0.1.6, and 0.1.6 —
  since published — is the release whose docs carry it.
  docs/doc.md's two-folder section now states that floor
  plainly at its head (0.1.6 and later; older pins get the
  `design/` half only), and docs/adopting.md, docs/game-setup.md
  and docs/non-godot.md name the same floor where they describe
  the split. Bookkeeping about docs only — no behaviour changes.

- Roadmap currency dogfood (#205): GameRight's own roadmap
  source no longer reads landed work as planned. Three items
  flipped to done through the shipped `doc roadmap set`
  command, with the README block, ROADMAP.md and badge
  refreshed by `doc roadmap render`: `second-reference-project`
  (the #97 attrs portability proof, PR #166, shipped in
  0.1.6), `status-packet` (#148, PR #157, shipped in 0.1.6)
  and `social-preview` (#126 — the repo social preview image,
  set and verified live on GitHub; a repo setting has no
  release vehicle, so live is its shipped state). With the
  plan complete the roadmap enters its stretch phase and the
  headline reads true: 14 of 16 pieces done (88%), holding
  pen empty (5 done). The same run's `sync --dry-run` /
  `issues` pass surfaced one further drift — `sample-project`
  (#124, landed as PR #186) — deliberately not flipped here:
  its change rides the unreleased 0.2.0 pool, so the flip
  belongs with that release; filed as #222. Bookkeeping
  only — no code changes.

- A worked example joins the repo: `examples/sample-project/` is a
  tiny fictional game project (Lantern Hollow, a two-room puzzle
  adventure) whose paperwork is kept the GameRight way — design
  docs routed through `design/routes.yaml`, stub scripts, and a
  roadmap laid down and rendered with the tool's own commands.
  Its README is a two-minute tour: `pip install gameright`, then
  `prove contracts`, `prove load-graph` and `doc roadmap check`
  in the folder, each shown with its real output — including the
  plain-words FAIL an unrouted design doc produces. The main
  README gains a short "See it work first" section pointing at
  it, before "Try it in your game" (#124).

- The open-rpg-guard setup-cost cell is replicated on the current
  published line (#190): three setup sessions per tier (simple and
  full) at GameRight 0.1.6, each a fresh agent on a pristine clone
  of the pinned subject given the canonical prompt verbatim, each
  recorded as its own row with the prompt hash, the version
  actually installed, and tokens split input/output. SUMMARY.md's
  setup-cost lines for the subject are now medians over the three
  0.1.6 sessions per tier — simple 4,014,265 total (3,998,547 in /
  15,718 out), full 4,243,146 (4,237,383 in / 5,763 out) — and the
  recorder now groups setup medians per GameRight version: the
  newest version is the labelled headline that feeds break-even,
  and older versions render as their own historical lines, so the
  0.1.1 single-session figures (simple 5,893,236; full 10,927,167)
  stand as measured with their era labelled instead of blending
  into the current figure. A test pins the no-blending rule.
  The run's frictions are on the record rather than smoothed over:
  one full-tier row's usage record captured only its closing
  segment (named in its notes as a floor, and not the median), one
  tree took three dispatches (a runtime restart, then an
  execution-risk stop — both disclosed in its row), and the
  manifest gap the replication kept hitting is filed as #215.

- `shot movie`'s encode dependency is declared at last (#209,
  found by the #111 feature inventory audit). The encode reaches
  gameright-media's clip module lazily, so a standalone
  `pip install gameright-godot-shot` could not encode — it
  refused in plain words, but the dependency existed nowhere in
  the package metadata and the standalone-install docs never
  named it. It is now declared as the package's optional
  `movie` extra: `pip install "gameright-godot-shot[movie]"`
  completes a standalone install for movie work. A hard
  dependency was weighed and refused — the group is
  dependency-light by design (stdlib PNG codec, core only) and
  every other mode works without gameright-media, so media
  stays out of the default install; the federation's hard
  sibling declarations (gameright-godot on doc/prove) cover
  reaches that serve a toolset's central commands, which one
  mode of one command is not. The refusal at the encode door
  now names the extra, godot-shot's deps.toml declares the
  reach as an optional python-module (the godot-qa shape) so
  `prove deps` surfaces it with the same remedy, and
  docs/godot-shot.md, docs/install.md, and the package README
  state the two-package requirement where the standalone
  install is described. The default install is unchanged, so
  the package-independence legs read exactly what they read
  before; the refusal's tested plain-words behaviour stays.

- The generated showcase site told the truth again (#198, found by
  the #111 feature inventory audit). Cards for commands a group
  shares between distributions named the wrong package: the look
  group's Godot third (facade, scenes, scripts) and prove's eight
  Godot checks said to install the generic toolset that does not
  ship them, and the ship group claimed to ride with the
  metapackage. The showcase generator now takes each card's
  install line from a per-command mapping declared in the framing
  (a department default plus per-command overrides, docs page
  included), pinned against entry-point discovery in the
  generator's tests — the same discipline core's GROUP_PROVIDERS
  lives under, since the generator also runs where no toolset is
  installed. The stale captures were refreshed from real runs of
  the current code (contracts at 80 commands, the roadmap's
  post-#130 pen counts, the starter and deps captures at 0.1.6,
  the about listings as they now stand), the index names issue
  #97's reference-project adoption as landed, and the shot
  capture card describes what capture does rather than shot show's
  job. One shipped string moves, and it is why this entry ships:
  the shot group's own registry blurb claimed "perf visuals",
  which docs/godot-shot.md lists under "Not ported, by name" —
  the blurb now reads "screenshots, flow captures, bake checks",
  and the generated catalog follows.

- A `gameright status packet` roadmap section now carries the
  provenance of the checkout copy it was read from (#171):
  `roadmap.checkout` reports whether the checkout is versioned
  at all and, for a git checkout, its HEAD short sha, its branch
  (`null` when HEAD is detached), and `roadmap_dirty` — whether
  `design/roadmap.yaml` itself has uncommitted changes. The
  dirty scope is the roadmap file, not the whole tree: the
  packet reads exactly that file, so unrelated work in progress
  elsewhere does not make its numbers stale. The per-repo
  summary line names the provenance too ("— checkout
  main@5b8e61f, clean"), so a stale or wrong copy wired into
  `checkouts:` is visible in the packet itself instead of
  reporting old progress under a clean PASS. A plain folder
  without git reads as unversioned and still works; a failed
  git probe degrades the provenance fields to `null`
  (unknown), never the section with them. Found during the
  hub's own status-packet setup, where most local worktrees
  carried older roadmap copies than the repos' main lines.

- `gameright status about` now prints the complete worked
  example of the `design/status.yaml` configuration (#170):
  the default mode and pool, saved requester profiles with
  their own pools and modes, and the checkouts map, with each
  key explained in one line. `gameright status packet --help`
  points at it. The example is one copy, carried in the tool
  itself: docs/status.md shows the same block, and a test
  runs it through the real config parser and pins all three
  to each other, so the discoverable shape cannot drift from
  the shape the parser accepts — the docs' previous example
  had already drifted (a flow list folded over two lines,
  which the subset parser does not carry). The example block
  is sized to the stdout budget, and a test pins that the
  whole about output fits it, so a future addition cannot
  silently truncate the example in the field. Found during
  the hub's own status-packet setup, where the config had
  to be written by reading the installed source.

- `gameright status packet` can now read roadmaps from GitHub
  instead of local checkouts (#216). The new `read:` setting —
  top-level, per requester profile, or `--read` for one run —
  names the roadmap read source: `checkout` (the default, and
  the behaviour existing configs keep byte-for-byte) reads
  `design/roadmap.yaml` from the local checkout named in
  `checkouts:`; `github` reads the same file from the repo's
  default branch through the `gh` contents API, parsed by the
  same summary reader — one parser, two transports. The
  top-level `read:` may instead be a map (a `default:` entry
  plus one entry per repo) for a mixed pool. A GitHub-read
  section carries `roadmap.github` provenance — the default
  branch's name and the blob sha the API returned — under its
  own key, never `roadmap.checkout`, and the summary line names
  it ("— github main@1a8e1eddb513"), so the two sources cannot
  be mistaken for each other. No local checkout is consulted in
  github mode, so a stale one cannot freeze the numbers — the
  failure this answers froze WhatDwellsBelow's roadmap at 13/45
  across two hub status reports while origin/main stood at
  14/46 — and a `checkouts:` entry a github-mode run does not
  use is noted in the packet as unnecessary. A failed GitHub
  roadmap read degrades the section to a note and holds the
  repo's watermark, like any failed read; a repo GitHub shows
  carrying no roadmap omits the section silently, as in
  checkout mode. `gameright status about` and docs/status.md
  carry the new key in the worked config example.

- `prove load-graph` now checks status truthfulness (#181, audit
  #140's residual): a doc declared with its tree's not-started
  lifecycle word whose body carries a filled-in `## Decided`
  record fails, naming the doc and both signals. The lifecycle is
  judged against the tree's own closed vocabulary, declared in
  the folder indexes' Status keys — a design doc's word is its
  design-index row, a protocol doc's is its protocol-index row
  and its own Status line (a design doc's Status line carries its
  kind, a separate axis, and is never read as a lifecycle). Which
  declared word means not-started is read off a small closed
  lexicon of not-started spellings (`open`, `not started`,
  `not-started`, `unstarted`, `queued`) intersected with the
  declared set; a tree declaring no vocabulary, or none with a
  not-started word, is not judged — no invented default. The
  settled-decision signal is the starter template's own filled-in
  shape: a Decided list entry carrying a real digit date and no
  `<angle-bracket>` placeholder text, so a starter-laid tree
  passes as laid and a doc merely discussing options is never
  flagged; only a dated ruling in the prescribed record
  contradicts the declaration. The verdict is FAIL, matching the
  vocabulary validation's treatment of a drifted Status, and the
  result line gains an `untruthful=` count.

- `doc task check` no longer FAILs on a tree with no
  `design/tasks/` (#160, found by DepthDriver's protocol
  alignment audit). The tasks surface is à la carte — a tree
  whose task record lives elsewhere (DD uses GitHub issues and
  its roadmap) has not adopted it, and non-adoption is not a
  format failure. `check` and `show` now degrade to a
  plain-words INFO there, joining `list` and `index`, which
  already did; FAIL stays for a folder that exists but breaks
  the format, and the write actions (`update`, `done`) still
  refuse a named task that is not there. `new` still creates
  the surface on a fresh tree, unchanged.

- `doc task` owners are the project's own (#163). The closed
  build/web/bot vocabulary — the origin project's worker roles,
  hardcoded into the generic toolset — is gone: `--owner` (and
  a task file's `owner:` header) is any lowercase kebab name,
  validated for shape only, so a Python library can name its
  `library` owner instead of lying with a foreign role. A tree
  that wants its names held declares them as `task_owners` in
  `design/routes.yaml` (the code_roots pattern, read through
  `gameright.core.found.task_owners`): `new` then refuses any
  other name in plain words, and `check` flags task files
  naming one; a broken declaration is reported, never silently
  defaulted past. Undeclared, the demo's three names validate
  exactly as before, and generated indexes keep their
  established order (build, web, bot first, other owners
  alphabetically after). The adopting guide's example and the
  starter's start-here task no longer present `build` as the
  universal first owner (the starter now uses `docs`; the
  guide teaches the declaration).

- `look xref`'s default search paths are no longer a
  hardcoded tuple of Godot directory names (#183, found
  writing the non-Godot full-tier prescription). A tree that
  declares `code_roots` in design/routes.yaml now gets
  xref's defaults from its declaration — the declared roots
  lead, in declaration order — the same source the code
  map, script-cap and the lint group already honour. The
  content folders `design/` and `data/` stay in a declaring
  tree's defaults: the declaration says where the code
  lives, not where the docs or data live, and the declaring
  adopters keep xref targets in `design/`. The presumed
  code folders (`scripts/`, `scenes/`, `tools/`) drop out
  for declaring trees, and missing declared roots are
  skipped the way missing default folders always were. A
  tree that declares nothing keeps today's default set
  byte-for-byte, project files included; an explicit
  `--path` still names the whole search universe on any
  tree and never consults the declaration. A declaration
  that cannot be read is reported in plain words with
  nothing searched, never silently defaulted past. On the
  attrs tree from the portability proof, xref now finds in
  `src/` what `look func` finds, instead of searching
  `design/` alone and missing the code.

- Release bookkeeping for the 0.2.0 cut: the version the pending
  pool derives (base 0.1.6, largest bump minor — Vira's Option A
  ruling, 2026-12-09: the pool's labels stand) re-enters a number
  the superseded lineage already used. The former
  WhatDwellsBelow-tools line headed a `## 0.2.0 — 2026-12-07`
  section that still sits lower in CHANGELOG.md, kept as history
  by the 0.1.0 restart. This entry declares `reset: 0.2.0` so the
  release may reuse the number under the changelog machinery's
  own rule for a superseded lineage's record: the new 0.2.0
  section sits above the former one, the two distinguished by
  date and lineage. The line itself is not restarting — the
  number is the pool's own derivation, and the declaration
  exists solely to record that the reuse is known and intended.
  It must be pending on main before the release PR is cut: the
  release check honors a reset declaration only among the
  entries pending at the base. No tool behavior changes.

## [0.1.6] - 2026-12-09

- Issue #139: the design/protocol starter. A new core command,
  `gameright setup starter`, lays down the design-documentation
  system (docs/doc.md) that until now an adopter assembled by
  hand from prose: the minimal core — the slim AGENTS.md router
  section (merged into an existing root file between markers),
  the design index, overview, constraints, the routes.yaml
  skeleton in the demo's role taxonomy, a first-topic door, the
  code map and tunables starter surfaces, the refs and
  benchmarks conventions, and the core protocol docs — plus
  fifteen opt-in modules (--module: graph, sessions, phases,
  worker, language, refactor, tools-code-map, tool-catalogues,
  machine, media, coverage, freeze, archives, automation,
  skills), none forced. Generated surfaces come from their
  owning commands, never static starter text: the roadmap from
  `doc roadmap init`/`render`, the task surface from
  `doc task new`, the CI wiring from `setup ci --auto-render`;
  the run finishes by passing the laid-down tree's own checks
  and reporting each verdict. Differing existing files refuse
  in plain words (never a silent overwrite; --force replaces
  deliberately), and a tree with an existing design/protocol
  corpus is refused toward `--classify`, the classification
  worksheet (routes role, header status, functional class,
  proposed destination per doc) that writes nothing.

  Two supporting changes ride along. `gameright setup ci`
  learned two surfaces — load-graph (readable design/routes.yaml
  earns a `prove load-graph` job beside contracts) and tasks
  (design/tasks/ earns a `doc task check` job) — so the routing
  check runs in CI from lay-down, the fix for the demo checker's
  missing automated trigger (issue #141). And `prove load-graph`
  now existence-checks the protocol/ docs a routes file names
  (boot, requires, gates and indexes route them since the
  two-folder split); protocol docs are still not required to be
  routed — the protocol index remains their front door. The
  registry grows to 79 commands.

- Roadmap holding-pen counts now name unfinished work only
  (#130, on Vira's ruling). Every headline pen number — the
  progress line in the README block and ROADMAP.md, the README
  and ROADMAP.md pen summary lines, the `list` header, the
  `show` summary, and the `check` line — counts the pen's
  unfinished items, with finished pen items noted beside the
  count ("…and 1 in the holding pen (4 done)") instead of
  being folded into a total that read as outstanding work.
  The `pen` field on the `list`/`check` results carries the
  same unfinished count, with the finished count beside it as
  `pen_done`. A pen item is finished only when its status is
  done (pending-verification still counts as open). While no
  pen item is done the lines read exactly as before, and the
  pen's own section in ROADMAP.md still enumerates everything
  it holds, done items included. The repo's own rendered
  surfaces are refreshed: its pen reads 1 outstanding of 5
  held, 4 of them done.

- The generic path's portability is now proven by use, and the
  docs say so (#97). docs/non-godot.md names the worked
  example — attrs, adopted from the published 0.1.5 packages
  and the docs alone, its design-system checks green — with
  the adoption friction stated plainly and its findings
  (#162–#165) linked. Two adopter-facing guide corrections
  ride along because adopters act on them: docs/roadmaps.md
  no longer claims `roadmap init` places the README progress
  markers (the project places them; `render` refuses while
  they are absent), and docs/adopting.md step 4 now states
  that the design index itself needs a routes door. The entry
  is ship: yes because the portability claim and the guide
  corrections change what an adopter is told, not just the
  project's internal record.

- The prescribed design-documentation system gains its
  protocol/ half (#95). docs/doc.md now specifies the
  two-folder split whole: design/ holds the settled designs
  for the project itself, protocol/ holds how agents work in
  and around the repo, and the two never mix in one file —
  with the index shapes for both folders (including the
  design index's "What does not live here" boundary section),
  the protocol doc shape (Status line, Decided record), the
  root AGENTS.md pointer rule, the moving/splitting/amending
  rules, and the discipline that kind and lifecycle status
  stay separate axes with a closed status vocabulary declared
  in the index. The split is written from the two worked
  examples, the WhatDwellsBelow game repo and DepthDriver
  (PR #512), whose adopter judgment calls now appear as
  guidance in docs/adopting.md (step 4's protocol subsection
  and the full-setup tier); docs/game-setup.md and
  docs/non-godot.md name protocol/ in the layout a project
  adopts. No command behaviour changes: the docs state plainly
  that the checkers and context packets cover design/ today
  and protocol/ is held true by its index and its readers.
  ship: yes because the prescribed system is the adopter-facing
  documentation users build their repos from, not repo-internal
  record.

- The `wdbtools` package is retired (issue #98). The ship group — the last code the root `gameright` distribution carried under the migration's old name — moved into `gameright-godot`, where every one of its commands' Godot-tree work belongs: it registers as `gameright.godot.definitions.ship`, its handlers live in `gameright.godot.ship`, and its Godot dependency declaration folded into the Godot toolset's own deps manifest. The root distribution is now a pure metapackage (exact pins only — no code, no entry points), no built distribution contains a `wdbtools` package, and the command surface is unchanged: the same 76 commands with the same ids, `ship` included.

- The repo's own roadmap gains its first stretch pillar, exercising the roadmap model v3 mechanics that shipped in 0.1.5: P3 "Reach and discovery" is declared with group-level `stretch: true` through the shipped `doc roadmap pillar --stretch` command, and carries the three post-sprint items from the Marketing set — `sample-project` (#124), `directory-listings` (#125) and `social-preview` (#126), all planned. Because P2 still has an open item, the plan is not complete, so the stretch work stays out of every count: the headline holds at 12 of 13 (92%), the rendered surfaces name the three items as "stretch items beyond the plan", and ROADMAP.md gives them their own Stretch section. Bookkeeping only — no code changes.

- Issue #154: the ship group gains a content-site export for the
  pages target. Until now the pages target meant exactly one
  thing — a Godot Web build — so a tree whose Pages site is
  static content (docs, a showroom, a project page) had no ship
  route at all: `ship export` and `ship check` on such a tree
  could only answer that it was not a Godot project. A pages tree
  now declares a content source in the same `ship` section of
  design/routes.yaml that already declares its target:

      ship:
        target: pages
        source: site

  With a source declared, `gameright ship export` assembles the
  named folder into the publish folder (`--out`, default
  `_out/web`) file for file as it stands — no Godot steps — and
  stamps it the way the Web path stamps its folder: a
  `build_id.txt` whose id is the hash of the assembled content,
  plus a `.nojekyll`. `gameright ship check` proves the
  declaration instead of demanding export presets: the config
  reads clean, and the source is there, holds files, and carries
  an `index.html` at its top. A declared source that is missing,
  empty, or index-less FAILs in plain words before anything is
  written (the tree declared this site, so its absence is a
  defect, not a degrade), and `--debug`/`--preset` are refused on
  a content tree as the Godot-build modes they are. The
  declaration is the whole switch, under the same discipline as
  the rest of the ship section — a source must be a folder inside
  the tree, cannot ride the itch target, and cannot be declared
  alongside a preset (each refused in plain words by
  `ship_config`, which now carries the `source` key) — so a site
  folder merely existing in an undeclared tree changes nothing,
  and the Web-build and itch paths behave byte-for-byte as
  before. GameRight's own repo is the first content tree: its
  design/routes.yaml declares the generated showcase in `site/`
  as its content site, `ship check` PASSes on it, and the
  showcase surface was regenerated for the two widened ship help
  lines. Deployment is unchanged — ship assembles, it does not
  publish; this repo's Pages workflow stays manual.

- The feature showcase page (issue #145): a generated showroom site in
  site/, built by the new repo-internal generator tools/showcase.py
  from generated/catalog.md plus the curated framing in
  tools/showcase/framing.json. Every command gets exactly one feature
  card on its toolset's department page, organized on the floor by the
  four canonical agent-project situations; "what it looks like when it
  works" blocks are real captured command output, and a command with
  no honest capture carries a plain-words produces line instead. Root
  tests pin the catalog-to-cards completeness, the claims discipline
  (no unqualified token-efficiency claim, the published support
  matrix only, portability framed as by-structure) and the site's
  freshness. ship: no — the generator is repo-internal tooling that
  ships in no distribution and the site is front-door material; no
  tool behaviour changes. Deployment is a separate later step: the
  workflow in .github/workflows/pages.yml is manual-trigger only.

- Issue #148: the status packet tool. A new core command,
  `gameright status packet` (a new `status` phase group), polls a
  pool of watched GitHub repos and writes one tight JSON packet
  holding what a status report needs: per repo, the issues created
  and closed since the last run, the issues still open, the PRs
  merged since the last run, the PRs currently open (the
  stall-watching list), and — when the repo carries a GameRight
  roadmap and a local checkout is configured — the roadmap's
  progress (counted done/total and percent, the holding pen,
  stretch state, and a structured deadline/pace read mirroring
  the roadmap model's counting rules).

  The "since the last run" windows are per requester: the tool's
  only state is a watermark file (`design/status-watermarks.json`
  in the watching tree) mapping each (requester, repo) pair to
  its last successful run, so one agent's pull never consumes
  another agent's delta. A repo whose read fails does not advance
  its watermark — the next run re-covers the gap — and never
  carries fabricated counts; a requester's first run on a repo is
  a baseline (snapshot, empty deltas). Configuration is optional
  (`design/status.yaml`, in the routes subset): a default pool,
  saved requester profiles with their own pools, and a checkouts
  map for the roadmap read; `--repo`/`--requester`/`--mode`
  override per run, and an empty pool refuses plainly. Output
  modes govern persistence only: rolling keeps one
  `status-packet.json`; archive keeps a stamped packet per run
  under `status-packets/`, for timer-driven progress reports.
  Reads go through the `gh` CLI with the house degradation
  discipline (per-repo plain-words notes; INFO when nothing could
  be read), and `gh` joins core's deps manifest as an optional
  dep. Over MCP the run classifies as a write — it writes the
  packet and moves watermarks — except `--dry-run`, which writes
  nothing. The registry grows to 78 commands.

## [0.1.5] - 2026-12-09

- Issue #127: `gameright setup ci` learns to prevent the staleness
  it could only detect. A new `--auto-render` flag generates a
  second, separate workflow beside the checks,
  `.github/workflows/gameright-autorender.yml` — separate so the
  checks workflow stays read-only and the one workflow that
  writes is small, carries `contents: write` alone, and can be
  deleted without touching the checks. On every push to the
  default branch (whichever name a repo gives it; none is baked
  in at generation time) it runs the new runner,
  `python3 -m gameright.core.cisetup autorender`, which re-renders
  the tree's generated surfaces — today the roadmap render
  (ROADMAP.md, the README roadmap block, roadmap-badge.json) —
  and, if rendering changed anything, commits the regenerated
  files back ("Regenerate surfaces (gameright setup ci)") and
  pushes; an already-fresh tree is a PASS no-op, which is the
  loop guard when the workflow's own push re-triggers it. The
  commit-back decision lives in gameright-core, not in YAML
  shell, and is test-pinned against fixture git repos with local
  bare remotes: commit only when dirty, clean-tree no-op, second
  run after a bot commit produces no further commit, and a tree
  carrying uncommitted changes of its own is refused in plain
  words before anything renders — the bot's commit holds
  regenerated files and nothing else. Generation discipline
  extends to the pair: a differing file blocks both writes
  unless `--force`, a plain `setup ci` leaves an installed
  auto-render file entirely alone, and `--check` reads both
  files' drift (an installed auto-render file joins the read
  even without the flag). A tree with no surface that has a
  render gets no auto-render file, and says why. docs/setup.md
  now explains the pair — PR checks catch staleness before it
  merges, the auto-render means the default branch is never
  stale after it merges — including the one remaining case, two
  live branches rendering divergently, which resolves with one
  render after merging the source. The entry is named for
  0.1.5 deliberately: the 0.1.4 release was already being cut
  from the pending pool when this landed, so this entry heads
  the next pool rather than colliding with the in-flight
  release's filenames.

- Issue #96: `gameright prove deps` stops being monorepo-shaped.
  Deps declarations are now per toolset: every distribution that
  invokes an external program or a non-stdlib module bundles its own
  `deps.toml` as package data (`data/deps.toml` inside its package),
  declaring only the deps its own commands need — media declares
  ffmpeg/ffprobe/fc-match/Pillow, doc declares the gh CLI its
  roadmap drift read shells out to (issue #119's dep, which landed
  on main while this change was in flight and moved from the old
  single manifest into doc's own), the Godot toolset declares Godot,
  git, xvfb-run and the godot_qa module, the shot toolset declares
  Godot, git, Tesseract, ffmpeg, xvfb-run and the viewer, the root
  distribution declares Godot for `ship export`, and the repo-root
  `deps.toml` is now gameright-core's manifest (Python, and git for
  the shared helper and core's own commands), its bundled copy still
  byte-identical under the drift guard. `prove deps` aggregates the
  manifests of the toolsets actually installed — discovered through
  the same `gameright.commands` entry points the registry federates
  through — and judges that install: a generic-only install (core +
  the generic toolsets, no Godot toolsets) on a Godot-less machine
  now PASSes, where the old single manifest FAILed it over godot,
  whose `needed_by` named only Godot-toolset commands; a full
  install on a Godot-less machine still FAILs naming godot, in
  plain words. A dep several toolsets declare merges into one
  entry: the declarations must agree on the structural fields
  (kind, find, env, home_glob, version_args, module, min_version)
  or the aggregate refuses in plain words naming the dep and the
  disagreeing toolsets; the merged dep is required when any
  declaring toolset requires it — scoping is not softening — and
  the prose fields join, so the report names every installed
  command that needs the dep. `find_program`, the run-time resolver
  the gates, shot and ship share, reads the same aggregate, so what
  `prove deps` reports is still what the tools run. An install
  whose toolsets declare nothing gets an INFO in plain words,
  never a vacuous PASS over an empty universe (issue #64's rule).
  The manifest format itself is unchanged — a manifest in the old
  flat shape still parses, its entries belonging to the manifest's
  owning toolset — so a tree carrying its own `deps.toml` (found by
  the walk-up, as before) behaves exactly as it did. The
  subprocess-call-site guard test follows the new layout: each
  toolset's sources are scanned separately (now recursively, and
  including literal `find_program("...")` resolutions), a call site
  must be declared in the owning toolset's manifest, and a toolset
  with no manifest must invoke nothing at all. docs/non-godot.md's
  named limitation comes out (the deps bullet in Known seams and
  the caveat in the core summary), and docs/setup.md, core.md,
  adopting.md, install.md, adding-a-command.md, the README setup
  section and the root deps.toml header describe the per-toolset
  shape and the presence rule.

- Docs drift fixes from the #114 walk: install.md drops its stale pinned version wording (now version-agnostic), and adopting.md's expected contract count is corrected — to 76 on landing, the current registry, rather than the 73 that was current when the fix was written.

- README front door: dynamic PyPI badges (version and Python versions — they read the live release, so they cannot go stale), the toolset table corrected (roadmap named among the doc commands; the Godot runtime gates located in gameright-godot), the stale pinned-version wording replaced, and the family block added at the end.

- Issue #119: roadmap reports gain the GitHub issue tie-in. An item
  in `design/roadmap.yaml` may now carry an `issue:` field — the
  number of the GitHub issue it tracks in the project's repo,
  written and cleared through `doc roadmap add --issue` /
  `set --issue` (an empty value clears it), validated like every
  other field (a malformed value, or two items naming the same
  issue, is a plain-words problem in `check`). That is the tie from
  the roadmap side; the tie from the GitHub side is the label
  convention one label per milestone, `milestone:<id>` (e.g.
  `milestone:M3`), documented in docs/doc.md. The what-remains
  entries in ROADMAP.md and the `list` output show an item's linked
  issue as `#123`; the README block and the shields badge stay at
  summary granularity and do not. A new read-only action,
  `doc roadmap issues`, reconciles the two sides through the `gh`
  CLI (`--repo owner/name`, or inferred from the tree's git
  origin): it reports issues carrying a milestone label that no
  roadmap item claims, roadmap items naming an issue that lacks
  their milestone's label, and state mismatches — a closed issue
  whose item is not done, an open issue whose item is done. The
  read never writes to GitHub and never creates labels (creating
  labels stays a human act); no drift is a PASS, and a missing
  `gh`, a failed read, or a repo with nothing to reconcile degrades
  to a plain-words INFO, never a crash and never a vacuous PASS
  over an unread universe. `gh` joins deps.toml as an optional
  program (required = false), and the deps guard's source scan now
  covers gameright-doc, whose first subprocess call sites these
  are. GameRight's own roadmap dogfoods the field: the items for
  issues #93, #94, #118 and this one carry their `issue:` fields,
  set through the shipped commands and rendered.

- The repo's own roadmap records the roadmap model v2 work (issue #118, PR #121, shipped in 0.1.4) as done: `doc roadmap set` flipped the holding-pen item and `doc roadmap render` refreshed ROADMAP.md — through the published 0.1.4 package, not an editable install. The headline line does not move (pen items never count in the ratio); the dogfood keeping itself true.

- Roadmap model v3: a roadmap is now one shape or the other.
  `gameright doc roadmap` gains a `mode:` line — `milestones`
  (the default; groups worked in sequence) or `pillars` (groups
  worked across simultaneously, items naming their pillar
  directly, no milestone layer) — and refuses the retired #118
  layered shape in plain words naming the conversion. Items and
  groups can be marked `stretch: true`: stretch work is excluded
  from every total, percentage and the badge while the plan is
  unfinished, shown separately as beyond the plan, and joins the
  counts when the plan completes (the stretch phase). Roadmaps
  can carry `start:`/`deadline:` dates (per-group `by:` dates
  are display-only) and gain a pace read in `list`, `show` and
  ROADMAP.md — ahead/on-pace/behind by ~N items and an estimated
  completion date, always labelled an estimate; the pace section
  of ROADMAP.md is a dated snapshot exempt from the staleness
  check. The GitHub label convention follows the mode
  (`milestone:<id>` or `pillar:<id>`) through the same read-only
  drift read. GameRight's own roadmap converts to pillar mode,
  and a new worker guide, docs/roadmaps.md, covers the mode
  choice, the editing loop, stretch and deadlines, recreating a
  roadmap from its renders, and the MCP path (#134).

- Docs only: the roadmap section of docs/doc.md now states which tree `--root` defaults to (the checkout holding the gameright code) and that a pip-installed gameright needs `--root <tree>` on every roadmap command — the fallback the verification of issue #131 prescribed after the dogfood run's site-packages default was reproduced and traced to the shared root default every tree command uses.

- Issue #137: a tree command's default root is no longer invented
  from where the gameright code lives. `gameright.core.found._root`
  — the shared resolver behind the roadmap, code-map, task,
  tunable, patch, prune, session, setup ci, prove, shot, look,
  media and ship commands — used to walk up from the code's own
  file to a `.git` ancestor and fall back to a counted parent;
  for a pip-installed package there is no `.git` ancestor, so the
  fallback landed in the venv's `site-packages` and commands read
  (and `doc roadmap init` wrote) that phantom tree, with
  `prove catalogs` even reporting a vacuous PASS over it — the
  failure the #131 verification reproduced end to end. The
  resolver now walks up from the *working directory* over the
  project markers the house's resolvers already used — a `.git`
  entry, a `design/` folder, a `project.godot` file, or the
  changelog layout (`CHANGELOG.md` beside a `changelog/` folder)
  — and when no ancestor carries one it refuses in plain words
  (`RESULT FAIL error=no-root`, naming the markers it looked
  for) before anything is read or written; the CLI and MCP
  dispatch both surface the refusal. This is the round-19 F6
  treatment `generate.repo_root` already had, applied to the
  shared resolver. Changelog's private `_resolve_root` and
  `look context`'s private `_default_root` held copies of the
  same fallback; both are gone and share the one walk. An
  explicit `--root` is untouched, and running inside a source
  checkout resolves that checkout from any directory within it,
  exactly as before. The `--root` help text and the docs that
  stated the old default (docs/doc.md, docs/adopting.md,
  docs/look.md, docs/prove.md) now state the new rule.

- The repo's own roadmap is brought current through the shipped tooling, closing the loop on the tagging integration: `doc roadmap sync` ran for real against this repo and pulled exactly one change — the holding-pen item `roadmap-model-v3` flipped to done because issue #134 is closed. The pillar labels `pillar:P1` and `pillar:P2` now exist on the repo and are applied to the issues the source claims for P2 (#93, #94), and `doc roadmap issues` reads back with zero drift. Two roadmap-line items join the holding pen: `roadmap-sync` (#144, done — it landed as PR #149) and `status-packet` (#148, planned pool work). README and ROADMAP.md re-rendered by `doc roadmap render`; the headline ratio does not move (pen items never count in it) — the dogfood keeping itself true.

- Issue #144: roadmap generation gains its GitHub bridge. A new
  action, `doc roadmap sync`, pulls the state
  of the repo's Pillar/Milestone-tagged GitHub issues into
  `design/roadmap.yaml` — the automation the #119 tie-in made
  possible. Sync reads the same universe as the read-only
  `issues` drift read, through the same `gh` discipline (`--repo
  owner/name`, or inferred from the tree's git origin; the mode's
  labels — `milestone:<id>` or, in pillar mode, `pillar:<id>` —
  plus every issue an item names), and writes only the local
  source, through the same in-place edit machinery as `add` /
  `set`: a linked issue that has closed pulls its item to
  `done`, with each change reported; a labelled issue no item
  claims is imported into the holding pen (title from the
  issue, `issue:` set, status from the issue's state — a closed
  issue imports as done), its group label recorded in the
  report as the suggested assignment — sync never assigns a
  group itself. An open issue under a done item is reported as
  a conflict for a human, never silently flipped back.
  `--dry-run` prints exactly what would change and writes
  nothing (over MCP it classifies as a read; a plain `sync` is
  a write), the write run prints what it changed, and a second
  run over unchanged GitHub state changes nothing and says so.
  Degradations mirror the drift read: no `gh`, no repo, no
  network, or nothing readable to pull degrades to a
  plain-words INFO and writes nothing. `render` and `check`
  stay purely local and deterministic — sync is the deliberate
  act in the loop the docs now teach: tag → sync → render.

## [0.1.4] - 2026-12-09

- Issue #122: the checks get their wiring. A new core command,
  `gameright setup ci` (a new `setup` group; the registry grows
  to 76 commands), generates `.github/workflows/gameright.yml`
  for the tree it runs in — one GitHub Actions job per check
  surface the tree actually carries, each detected the way the
  check itself decides applicability: the changelog scheme
  (CHANGELOG.md or changelog/unreleased/) gets the pull-request
  changelog check with the diff plumbing of this repo's own
  changelog-pr workflow; design/roadmap.yaml gets
  `doc roadmap check`; design/code-map.md gets
  `doc code-map check`; design/routes.yaml gets
  `prove contracts`; code files under the tree's effective code
  roots get `prove file-cap`; a carried deps.toml gets
  `prove deps`. A check that would only INFO-skip on the tree
  earns no job, and a tree with no surfaces gets a plain-words
  refusal instead of an empty workflow. The workflow installs
  gameright from PyPI pinned to the generating version and
  triggers on pull_request and workflow_dispatch. The file is
  generated once and owned thereafter: an existing workflow that
  differs from a fresh generation is a plain-words refusal
  unless --force overwrites it (and says so), an identical one
  is a PASS, and --check is the drift read — PASS while the
  installed file is what the current tree and version would
  generate, FAIL in plain words when stale or missing, never a
  write. A present-but-unreadable routes declaration fails the
  run in plain words before anything is written, the same rule
  the checks themselves keep. The command lives in
  gameright-core (stdlib-only; the YAML is emitted as text,
  never parsed), classified in the MCP ACCESS table as writing
  unless --check makes the run a pure read. Other CI systems
  get no second generator: docs/setup.md lists the raw commands
  the workflow runs, and docs/adopting.md's hand-write-the-YAML
  prescription for the changelog check is replaced by
  `setup ci` with that list as the fallback.

- Issue #106: `doc code-map sweep`'s cluster detection is now
  per-language, by design. It was hard-coded to the GDScript facade
  shape (a listed `.gd` file's sibling `<stem>/` folder of helpers),
  so a listed Python module got no cluster lines at all — the package
  it belongs to, the unit a Python reader navigates by, was invisible
  to the sweep. Cluster detection is now a small registry in
  `gameright.doc.codemap` keyed by file suffix: one shape function per
  language with the contract (root, listed path) -> cluster-member
  paths, and `build_sweep` consults the registry instead of holding a
  per-language conditional. The GDScript shape is the existing
  behaviour extracted unchanged — its sweep output is byte-identical,
  pinned by a test. The Python shape is the second registered shape:
  a listed package anchor (`__init__.py`) clusters its package's
  direct `*.py` modules plus each direct subpackage's `__init__.py`,
  and a listed module with a same-stem package directory clusters
  that package's direct modules, mirroring the facade shape. Cluster
  lines keep their existing form and never affect the sweep's
  verdict. Adding a language later is one shape function, one
  registry entry, and tests — the registry and contract are
  documented in the codemap module docstring and in docs/doc.md —
  and a suffix with no registered shape simply gets no cluster
  lines. docs/non-godot.md's code-map seam text no longer names
  sweep as GDScript-shaped; `prove script-cap` is the remaining
  by-design Godot item there.

- Issue #118: the roadmap model grows its second pass. `design/
  roadmap.yaml` gains an optional `pillars:` layer (Pillar →
  Milestone → item; a milestone joins a pillar with a nested
  `title:`/`pillar:` entry, and a pillar-less roadmap renders
  exactly as before), a **holding pen** (an item with no milestone —
  the landing spot for new work that has not been assigned; it
  renders as its own section and is counted separately, never in a
  milestone's progress), and **conditional subgroups** (a milestone's
  open work groups by an item's `group:`, else its `needs:`, only
  when the items actually split, ordered no-hardware first).
  Milestone state stays derived and gains the **audited** step:
  planned = no items yet, audited = items exist and none has
  started, in-progress, done — the recommended, optional breakdown
  pass. `render` also generates `roadmap-badge.json`, a shields.io
  endpoint badge from the same derived counts, and `check` covers
  its freshness with the other outputs; every surface (README block,
  ROADMAP.md, badge, list/show, the MCP tool) renders through the
  one model, pinned by a surfaces-agree test. Editing grows with the
  model: a new `pillar` action, `milestone --pillar`,
  `add` without `--milestone` landing deliberately in the holding
  pen, `set --milestone ""` moving an item back, and `--subgroup`
  (the CLI spelling of the `group:` field — `--group` is the CLI's
  phase-group selector). GameRight's own roadmap is migrated: M1/M2
  under a "The harness" pillar, M3 under "Portability in practice",
  and the #118/#119 items as the holding pen's first occupants;
  the repo README carries the badge.

- Issue #112: the ship group serves the tree's declared target.
  A `ship` section in design/routes.yaml (target, preset,
  channel — parsed through core's shared routes machinery as
  `ship_config`, beside code_roots and file_types) selects
  `pages` — the demo-era Web/Pages flow, which remains the
  default a tree that declares nothing gets, byte-for-byte —
  or `itch`: headless import, export of the configured preset
  to its own export_path, verification of the artifacts the
  preset promises (the exported file, and its .pck beside it
  when the preset does not embed it), a version stamp from the
  tree's own changelog scheme (the root version.json once
  stamped, else the derived next version, reusing core's
  changelog derivation), and with --zip the export folder's
  contents packed as the upload unit, named with project,
  version and channel. The itch path is modeled on the game
  repo's hand-rolled pipeline (protocol/itch-ship-pipeline.md
  in WhatDwellsBelow); the upload itself stays release-time
  browser work, deliberately — no butler, no API keys, no
  tooling holds the itch account. A new `ship check` is the
  readiness gate: config valid, named preset present (with an
  export path for itch), Godot findable, export templates for
  the binary's version installed, version source readable —
  every problem listed in plain words, FAIL when incomplete,
  PASS when the tree is genuinely ready. postexport and notes
  stay pages-target commands and refuse in plain words on an
  itch tree; mips is unchanged. The registry gains one command
  (74 total). Ship stays in src/wdbtools for this change; the
  #98 extraction follows and carries this generalized shape.

## [0.1.3] - 2026-12-09

- Issue #93: `doc code-map check`'s live-file universe is no
  longer .gd-only. The assessment behind it found the code-map's
  read side already language-agnostic — the map format accepts
  `.py` ticks (they were in `FILE_SUFFIXES` all along, so the
  MISSING half already verified them), `look func` already reads
  Python `def`/`class` declarations, and `look xref` / `look
  context` are plain text machinery — but `check` built its live
  set with a `*.gd` glob, so on a Python codebase the UNMAPPED
  and DUPLICATE halves examined nothing: a Python project could
  never reach a verifying PASS, only the honest INFO that the
  diff had nothing to diff (verified live on a scratch tree of
  real DepthDriver modules: `scripts=0`, a deliberately unmapped
  module invisible). The live set now counts `.py` alongside
  `.gd` — `live_gd` is `live_code`, globbing both suffixes under
  the tree's code roots — and the suffix-agnostic machinery
  behind it (row matching, folder ticks, duplicate detection)
  needed no other change. Wording that named the old universe
  ("live .gd") now names both, in the check's output and in
  doc.md / adopting.md; non-godot.md's known-seams entry for
  this seam is rewritten to record the fix and the two
  neighbours that stay Godot-shaped by design (`prove
  script-cap`, in the Godot toolset; `code-map sweep`'s
  GDScript-facade cluster detection). Tests gain a Python-tree
  fixture: a `src/` Python tree with declared `code_roots`
  PASSes with real counts, and its unmapped module, duplicated
  module, and missing listing each FAIL by name; a mixed tree
  counts `.gd` and `.py` together. Post-fix, the same
  DepthDriver scratch tree FAILs naming the unmapped module
  and PASSes once the map covers it.

- New command `gameright doc roadmap`: a project's roadmap gets a single source of truth in `design/roadmap.yaml` (milestones plus items with statuses), edited through the tool (init, milestone, add, set), read back in brief (list, show), and rendered dynamically — a progress block between markers in the README and a full generated `ROADMAP.md` — with milestone state derived from the items' done counts, never stored. `check` validates the source and fails when either rendered output is stale. GameRight's own repo dogfoods it.

- Issue #101: new generic command `gameright prove file-cap` — the
  file-type-configured size and duplicate-basename cap. `prove
  script-cap` is .gd-only by design (it lives in the Godot toolset
  and checks a Godot tree), so a Python codebase had no cap at all;
  file-cap is not a Python port of it but the configured surface
  Vira directed: a tree declares its file types — name, extensions,
  an independent byte limit per type — as a `file_types` section
  in `design/routes.yaml`, parsed through core's shared routes
  machinery beside the `code_roots` declaration it already carries.
  Undeclared, the types are python (.py) and gdscript (.gd) at
  10,000 bytes each — 10 KB is the default limit for any type, and
  a declared type with no limit gets it too; declaring the section
  replaces the default set wholesale. The checks are script-cap's
  proven pair, generalized: a file at or over its type's limit
  FAILs named with its size and limit, and duplicate basenames
  within a type FAIL; the stray-file rule does not carry over (the
  universe is the tree's code roots, full stop). `--type NAME`
  runs one type and `--limit N` overrides that type's cap — refused
  in plain words without `--type`, as are malformed declarations
  (unknown keys, non-numeric limits, extensions without their dot,
  duplicate type names), all before any checking. A run whose types
  hold no files is a plain-words INFO, never a vacuous PASS. The
  diff-driven `prove` umbrella selects file-cap when a change set
  touches a configured type's extensions, with the .gd overlap
  left to script-cap when the Godot toolset is installed. The
  registry gains one command (73 total); tests cover the config
  refusals, per-type independent limits, the default and declared
  sets, duplicates, the empty universe, and the umbrella's
  selection.

- The repo's own roadmap records the code-map Python work (issue #93, PR #100) as done: `doc roadmap set` flipped the item and `doc roadmap render` refreshed the README block and ROADMAP.md — 12 of 13 pieces done. The dogfood keeping itself true, through the shipped commands.

## [0.1.2] - 2026-12-08

- The token-benchmark recorder (`benchmarks/runner/record.py`) gains
  an honest third MCP environment state: `env_mcp` now accepts
  `unavailable` alongside `absent` and `verified`. Some agent
  runtimes cannot attach an MCP server to a session at all, so
  with-arm trials there can only exercise the CLI surface (the same
  generated registry the MCP surface serves) — until now the suite
  forced a choice between claiming a verification that never happened
  and not recording the run. With-arm rows accept `verified` or
  `unavailable`; WITHOUT rows still require `absent`, and refusals
  stay plain and specific. The rendered summary flags every
  unavailable run with a † marker and carries a standing header note
  when any exist: those runs measure the CLI surface, and the
  MCP-enabled comparison for those cells is still owed. Medians and
  the payback math are unchanged — the flag is provenance, not a
  scoring change. The protocol README's Environment control section
  states the new state and when it applies, and new recorder tests
  pin the accept/refuse matrix and the summary flagging.

- Benchmarks: the first measured trials are recorded — godot-open-rpg Guard job, 18 runs across the three arms and both prompts, with setup costs for both tiers, per-run wall-clock durations, and the rendered summary. record.py learns an optional duration_seconds field (turns likewise optional — a runtime may expose no trustworthy turn count), and the subject check now accepts any matching changelog entry instead of only the first glob match, which failed every configured-tree run by construction.

- The benchmark summary now reports the input/output token split
  beside every headline total (issue #88). The recorder has always
  required `--input-tokens` and `--output-tokens` per row and stored
  both in `results.jsonl`; only the rendering headlined totals. The
  per-arm tables gain median input and median output columns over
  the same successful-run population as the median total, and the
  setup-cost line reports each tier's total with its input/output
  medians beside it. No measured number changes — the regenerated
  `benchmarks/results/SUMMARY.md` carries identical totals, with
  the split as the only delta — and a new recorder test pins the
  split's presence in the rendered summary.

- `doc changelog` version derivation now recognizes the common
  version-heading shapes — `## 1.2.3`, `## v1.2.3`, `## [1.2.3]`,
  `## [v1.2.3]`, with or without a date suffix — instead of only
  GameRight's own plain shape (issue #65). Recognition is
  read-only: a foreign heading is read as the version it names and
  never rewritten, and `assemble` inserts the new section before
  the newest recognized heading, so a Keep-a-Changelog file's
  first assembled release lands at the top of the record rather
  than appended below it. The silent fallback is gone: when a
  changelog carries headings that look like version headings but
  parse under no recognized shape, derivation refuses in plain
  words, naming the heading, instead of quietly adopting the
  largest git tag as the base — the fallback now serves only a
  changelog with no version-looking headings at all, and `next`
  reports that origin in its RESULT line (`base_from=tag` beside
  `base_from=changelog`). The adoption guide's derivation and
  placement passages and the changelog README describe the new
  shapes and the refusal.

- Issue #64: the code roots are a project's to declare, and no
  check passes over an empty universe anymore. A tree declares
  where its own code lives with a top-level `code_roots` list in
  `design/routes.yaml` — the file that already declares the
  tree's layout to the tools — read through one new core helper
  (`gameright.core.found.code_roots`) so every consumer sees the
  same universe: `doc code-map check`'s live set, `prove
  script-cap`'s stray homes (still judged by top-level folder,
  so the default tops are exactly the demo's scripts / tools /
  addons), and the lint group's live set, whose copy of the same
  constant now resolves through the declaration too. Undeclared,
  the roots are the demo's live set (`scripts/`, `tools/data/`)
  and existing projects behave exactly as before; a routes.yaml
  that cannot be read, or a `code_roots` value that is not a
  list of tree-relative directories, is refused plainly by the
  verdict consumers instead of being silently defaulted past.
  And the vacuous PASS is gone: a code-map check whose roots
  hold no live `.gd` reports INFO saying the UNMAPPED half
  examined nothing, and a script-cap over a tree whose only
  scripts are vendored reports INFO instead of passing over
  none of the project's own code. Both checks carry the
  effective roots in their RESULT fields. Verified live against
  the benchmark's full-setup tree (a `src/` layout): code-map
  check went from PASS with `scripts=0` to a real diff (79
  scripts, one genuinely UNMAPPED file the setup had added
  after the map was drawn), and script-cap's 79 layout strays
  resolved to the one real finding, an over-cap script. The
  adoption guide's simple-tier seam note is now the declaration
  mechanism, and the doc / Godot / portable-path / game-setup
  pages describe it.

- The adoption guide's full tier now means what it says (project
  owner's ruling, 2026-12-08: "We'll want full script and design
  setup as part of the full configuration so everything works
  properly. A partial configuration is not a full configuration.").
  The token benchmark's full-tier setup of godot-open-rpg authored
  the design surfaces — routes, code map — but deliberately left
  the game's scripts in `src/`, recording the move as an open
  decision; on that tree `doc code-map check` passed vacuously
  (its live-file universe, `scripts/` + `tools/data/`, held no
  game scripts) and `prove script-cap` reported every script as
  a stray. The guide's full section now defines full
  configuration to include full script and design organization:
  first-party scripts move under `scripts/`, design docs into
  their `design/` homes, and the tier's completion checks are
  stated so none can pass over an empty tree — `doc code-map
  check` passing non-vacuously (the reader is told how to
  confirm the check's universe contains the project's scripts),
  `prove script-cap` free of layout strays, `prove load-graph`
  passing, `look xref` resolving with default paths. Deferring
  the layout question is named as what it now is: a partial
  configuration. The simple tier is untouched — no restructuring
  there, its seams still documented as seams. The benchmark
  suite follows: the open-rpg-guard setup yardstick
  (`benchmarks/subjects/open-rpg-guard/setup-manifest.md`) gains
  the organization requirements for a full snapshot, and the
  protocol README records that the 2026-12-08 full-tier rows
  predate the ruling — their setup is a partial configuration by
  the current definition, and the with-full numbers stand as
  measured under that note. No tool behaviour changes; the
  canonical Try-it prompt is unchanged (its full-setup wording
  already defers to the guide's full-tier section).

- GameRight's MCP surface is now served, not just generated. A new
  core command, `gameright doc mcp`, runs an MCP server over stdio
  (JSON-RPC 2.0, one message per line, standard library only):
  `tools/list` answers with the same generated definitions the
  generator commits to `generated/mcp_tools.json`, and `tools/call`
  dispatches into the same handlers the CLI dispatches to, through
  the CLI's own parser, returning the command's contract output as
  the tool result. The posture mirrors DepthDriver's `dd mcp`:
  read-only by default — a call whose command writes refuses
  plainly in the result — with `--write` allowing the full set.
  The registry carries no read/write metadata, so the server
  classifies every command in one table, keyed on the deciding
  argument for the action-polymorphic commands (a `doc changelog
  check` reads, an `assemble` writes, a writer's `--dry-run` writes
  nothing); a command with no classification counts as writing,
  and a new test pins the table against the registry so a future
  command cannot ship unclassified. The registry grows 70 → 71
  commands and both generated surfaces are regenerated. Docs
  (core, the docs index, the portable-path page, the core package
  README, the front-door README) name the serve command and its
  posture, the adoption guide's contracts example reads 71, and
  the benchmark protocol records that the MCP cells' GameRight-side
  blocker is closed — the remaining blocker is an agent harness
  that can attach an MCP server to its sessions.

- Round-10 audit fixes — five proven defects and one strong one,
  headlined by a systemic relative-`--root` defect. The shared root
  helper (`found._root`, and the changelog's own copy) now resolves
  the root to an absolute path, and every Godot gate (import, gd-load,
  warnscan, smoke, build) resolves at its entry too: the gates run
  Godot with the root as both the working directory and the `--path`
  argument, so a relative root was applied twice (`proj1/proj1`) —
  import, gd-load, and build FAILed a healthy project, `lint split`'s
  embedded compile check (which resolves its root) disagreed with the
  standalone gate on the same tree, and warnscan vacuously PASSed the
  dead run because it never checked the import run's outcome. warnscan
  now also fails plainly whenever one of its runs dies (nonzero exit
  or timeout), with or without a baseline: a run that did not finish
  cleanly cannot give a clean scan. In the same sweep, `shot review`
  resolves its staging folder before handing it to the reviewer
  subprocess as both working directory and `{dir}` argument (a
  relative `--out` was doubled the same way, and a correct reviewer
  "left no report.md"). `ship notes` no longer joins the root onto
  its default site a second time — with a relative root the notes
  landed in `root/root/site` and the RESULT named that wrong path;
  an explicit relative `--site` stays root-relative, as before.
  `doc changelog assemble --date` validates the date as a real
  YYYY-MM-DD calendar date before anything is written or deleted:
  any string ("bogus", "2026-13-45", "2026-1-1") was previously
  written verbatim into the permanent release heading in the same
  pass that deleted the entry files. `media clip spec` validates the
  top-level `"in"` field at load (a non-string died as a raw pathlib
  TypeError, exit 120, no RESULT line, where every sibling field
  refuses plainly). And `media sfx` validates graph-node shapes and
  numbers at load — node kinds, arities, and the numeric fields
  inside sine/noise/mix/cat nodes — in the same plain words the
  sibling `scale` check uses, instead of failing at render time
  quoting raw Python errors ("can't multiply sequence by non-int of
  type 'float'", "list index out of range"); a non-list graph also
  refuses at load instead of dying on an uncaught KeyError in
  render.

- Round-11 audit fixes — output paths and failure-path writes.
  The img group's output side is validated before any work: `img key`,
  `img remap` (and its `--mask`) and `img compare --heatmap` refuse a
  destination that is a folder, or whose extension names no format
  PIL can save, in plain words with a RESULT line, instead of dying
  inside PIL's save as a raw traceback. The shot group refuses a
  folder as the `--out` file path in `shot crop`, `shot zoom` and
  `shot fullmap` the same way, before any write or Godot launch.
  `media clip` renders beside its destination and renames into place
  only once the result probes as a real clip, so a failed render no
  longer overwrites the previous good output with a corrupt husk;
  an output path that is a folder refuses plainly. `shot flow`
  refuses a flow whose "steps" is missing, not a list, empty, or
  holds non-step entries at load — the surveys already counted such
  flows as broken; the runner no longer launches Godot and burns
  the whole per-flow timeout on one. `prove dupes --top` and
  `prove unused --limit` refuse negative values instead of slicing
  from the end and inventing elided rows that do not exist.

- Round-12 audit fixes — uncreatable destinations, unvalidated
  ranges, and one escape. Output writers across the toolset prepared
  their destination with an unguarded folder-create, so a path
  running through an existing file (or into an uncreatable place)
  died as a raw traceback with no RESULT line: `img key`,
  `img compare --heatmap`, `shot crop`, `media clip trim`,
  `media sfx --out-dir` and `ship notes --site` were each reproduced
  that way. The guards now live at the shared writers — the img
  save path, the PNG writer, the clip and sfx write paths, the ship
  notes publisher, and the doc group's single text writer — so an
  uncreatable destination is a plain RESULT FAIL naming the
  destination and why, and the sweep found and covered the same
  shape in the warnscan baseline save, the ship export output
  folder, the fullmap tile folder, and the shot review staging.
  `media clip` validates ranges where it already validated types:
  `export --width` must be 0 or positive (in a spec step too),
  `pip --scale` must be positive, and a `--size` of 0 refuses
  instead of reaching ffmpeg. `lint blanks` fails plainly when an
  explicitly named path exists but sits outside the tree, matching
  its missing-path refusal, instead of PASSing over zero scanned
  files. `shot crop --zoom 0` and `shot zoom --scale 0`/negative
  refuse plainly instead of silently running at a different zoom or
  scale — the audit's sweep of the shot group's numeric options
  found the same silent-default shape in the capture seed, floor
  and scale, which now honour an explicit 0 the same way.
  `media sfx --out-dir` is held to the containment its cue names
  already had: a resolved folder outside `--root` refuses before
  anything is written.

- Round-13 audit fixes — twelve proven verdict-honesty defects. `prove
  load-graph` and `look route` now report an unreadable or unparseable
  routes.yaml as a problem in its own right (a shared honest reader,
  `read_routes`, replaces read-as-empty parsing); an absent file still
  degrades to INFO. `prove catalogs` no longer scans assembled release
  history in CHANGELOG.md — retired commands recorded there are history,
  not current state — while live docs and unreleased entries are still
  checked in full, and GameRight's own tree passes again. Shot-group
  argument refusals (crop --box/--zoom, zoom --scale, diff --tol/
  --max-ratio, capture --zoom/--scale/--seed/--floor) are RESULT FAIL
  with exit 1, matching `img compare`, instead of INFO with exit 0.
  `doc task done`/`update`/`show` validate that the target parses as a
  task before deleting or mutating anything — a plain notes file or a
  binary file in design/tasks/ is refused and left untouched. `doc
  tunable` list/get/diff on a tree with no tunables file degrade to the
  adoption guide's promised INFO "no rows to read" instead of FAIL.
  `doc code-map patch` refuses tree-escaping and absolute --add/rename
  paths and writes nothing. `doc prune --max-mb` refuses a negative
  budget instead of silently clamping it to zero. `media sfx` refuses
  duplicate cue names at load (they silently overwrote each other's
  wavs) and range-checks sine frequencies to (0, 11025] Hz — the
  Nyquist limit of the 22050 Hz render rate. `media clip caption`
  refuses having nothing to caption and reversed caption/cue ranges, in
  the CLI and in compose specs alike; `clip trim` refuses negative
  times and `clip zoom` refuses reversed ranges instead of silently
  running a different command; `clip info` fails on a zero-dimension
  "video" stream (a text file named .png) instead of passing w=0 h=0.
  The shot surveys (gaps, movie, textsize, tutorial) report a present
  but unreadable state file as FAIL found=1 unreadable=1, mirroring
  `shot flows`, never as found=0.

- Round-14 audit fixes — three proven consistency defects. `prove
  dupes` threshold options (`--min-lines`, `--min-block`, `--min-run`,
  `--min-clone`, `--gate-score`) refused nothing: a negative threshold
  counted from below zero and changed the findings (`--min-lines -2`
  reported rows the default and 0/unset never would). They now refuse
  plainly, in the shape `--top` already used; the same refusal covers
  `prove docs-size --limit` (a negative limit put every doc "at or
  over" it), `prove script-cap --limit` (a negative cap put every
  script over it), and a negative `--timeout` in `prove selftests`,
  the `prove` umbrella, and the Godot gates (gd-load, import,
  warnscan, smoke, build) — a negative timeout expired instantly and
  reported a timeout that never happened. `media clip join` and
  `media clip montage` accepted a single input and PASSed a plain
  re-encode — nothing was joined — contradicting their own help and
  their two-input siblings (sbs/wipe/pip/ba); they now refuse fewer
  than two inputs in the siblings' shape, and a compose spec whose
  "montage" list names fewer than two clips refuses at load (zero
  segments previously died inside the montage as a raw IndexError
  traceback). `shot flow` refusals — flow not found, unreadable JSON,
  bad header, bad steps — are RESULT FAIL with exit 1 instead of
  RESULT INFO with exit 0, matching every sibling shot refusal, so a
  driver can tell "the flow ran" from "the flow never ran" by exit
  code.

- Round-15 audit fix — one proven verdict defect. The `shot` file
  commands (`crop`, `zoom`, `diff`, `inspect`, `ocr`) answered a
  missing or unreadable explicitly named input with RESULT INFO
  found=0 and exit 0, so a driver could not distinguish "the input
  was missing" from success; `shot show` and the whole `img` group
  refuse the identical condition with RESULT FAIL and exit 1. Those
  five commands now refuse the same way: a named input that is
  missing, a directory where a file is required, or unreadable /
  corrupt is RESULT FAIL with exit 1 (for `diff`, a file paired
  against a folder and an unreadable side refuse too). The sweep of
  the rest of the group found the same shape in two more places,
  both fixed: `shot ocr`'s bad `--min-conf` argument refusal now
  exits 1 as FAIL, and `shot capture` with a `--steps` file that
  does not exist refuses as FAIL instead of INFO (the `shot flow`
  not-found refusal is the model). Genuine survey commands (gaps,
  flows, textsize, movie --list, tutorial, bake-check) keep their
  INFO posture on stateless trees — they name no input file.

- Round-16 audit fixes — two proven defects, both in `shot crop` /
  `shot zoom`'s output handling. (F1) Their output refusals answered
  RESULT INFO found=0 with exit 0: `--out` naming a folder (both
  commands), a crop box that does not overlap the image, and an
  unwritable destination all produced nothing while telling a
  driver chaining on the exit code that the run was fine. The
  identical conditions are FAIL + exit 1 in the img group and in
  the shot group's own input and argument refusals. Those refusals
  are FAIL now — the folder and non-overlap INFO shapes were
  deliberate leaves in rounds 13/15, overruled this round: an
  operation that produces no output because the request cannot be
  satisfied is a refusal. (F2) crop/zoom wrote PNG bytes under any
  `--out` name (`crop.jpg`, no extension) and reported PASS,
  contradicting the name the user pointed at — despite the
  commands' own refusal text stating the .png contract and the img
  group refusing unknown extensions plainly. The shared output
  guard now requires a .png name up front (any case) and refuses
  anything else as FAIL with error=output-extension, writing
  nothing. The F2 sweep covered the group's other PNG writers:
  `shot fullmap`'s user-named `--out` and `shot capture`'s
  user-named `--out` go through the same guard and refuse the same
  way before any launch; deliberately left are the writers whose
  file names the tool derives itself (diff heatmaps inside their
  folder, show's sheets, review's staged tiles, tutorial's staged
  frames) and `shot movie`'s `--out`, which names a video the
  encoder formats by extension, not PNG bytes.

- Round-17 audit fixes — seven proven defects, one family in one
  file: `shot` refusals in the record modes (`fullmap`, `textsize`,
  `movie`) printed plain refusal text but answered RESULT INFO
  found=0 with exit 0, so a driver chaining on the exit code
  proceeded as if the command had succeeded. All seven are FAIL +
  exit 1 now, matching the rest of the shot group and the img
  group: `shot fullmap` with a `--zoom` that is not a number and
  with a tiles folder that cannot be created; `shot textsize`
  with a `--min` that is not a number, a config or cover that
  fails validation, and an unknown viewport or flow name; and
  `shot movie` with a movie name that resolves to nothing in the
  catalog. The decisive evidence was internal: within the same
  functions, an unreadable textsize config already refused FAIL
  while a config failing validation answered INFO, and a malformed
  movie catalog already refused FAIL while an unknown movie name
  answered INFO. The sweep of the same file found two more of the
  class, also fixed: textsize refusing a config-named flow whose
  header is bad, and movie refusing a composed flow whose
  inherited header is bad. The rounds-13/15 deliberate leaves on
  these INFO shapes are overruled, as round 16 overruled the
  crop/zoom ones. Genuine survey answers stay INFO: textsize or
  movie on a tree whose config/catalog file is absent, movie's
  dry-run composition print, and the textsize measurement verdict
  (screens measured, some under the floor, no gate applied) are
  unchanged. The sweep also enumerated every INFO return in the
  rest of the shot group and classified each: the flows and gaps
  surveys' INFO verdicts (unreadable flows counted, gaps reported
  advisory-style or under an explicit --advisory), diff's
  changed-within-tolerance verdict, review's no-verdict-stated
  answer, the preflight missing-Godot posture, and the run
  outcome's cannot-start fallback (the reachable bad-binary cases
  already end FAIL through the run assessment) — none is a
  refusal of a named thing, so none changed.

- Round-18 audit fixes — 2 proven defects, both in the media
  group's clip commands. F1 (the real one): `media clip join` and
  `media clip montage` with a fade of 0 silently dropped every clip
  after the first under RESULT PASS — an xfade of duration 0 ends
  ffmpeg's output at the first cut's offset, so a 1 s + 1 s join
  came out at ~1.04 s. The fix refuses fade 0 or less plainly,
  because neither surface has a fade-less join to route it to:
  the join op crossfades on every run (its default fade is 0.5,
  and omitting --fade still crossfades), and the montage's hard
  cut is selected by its "cut" join style, not by a zero fade.
  The refusal sits in `clip.join` itself (the xfade builder every
  consumer funnels through), at `compose.montage`'s entry for the
  seams that would spend the fade, and at the spec loader beside
  the existing fade type check — each in plain words naming the
  value and the drop it would cause. The scoping is precise: a
  montage whose seams are all "cut" with no end card never spends
  its fade, so a fade of 0 there is dead config and still runs;
  an end card is joined with an xfade seam even in a "cut"
  montage, so that combination refuses. A negative fade, which
  previously died as raw ffmpeg text, refuses in the same words.
  F2 (minor): `media clip trim` with a reversed range (--start 2
  --end 1) failed with ffmpeg's raw "Error opening output files:
  Invalid argument"; trim now refuses the reversed range at load
  in the same plain words as caption and zoom (end 0 keeps its
  to-the-end meaning). Regression tests cover each refusal plus
  its happy-path control, including a spec control proving both
  clips survive whole when a dead fade of 0 rides an all-"cut"
  montage. The round's two labelled suspicions (shot gaps on a
  states.json with no "sources" key; doc changelog check
  --base-ref inert without --diff/--range) were not chased.

- Round-19 audit fixes — 6 proven defects, one theme: success
  verdicts issued over data that was never actually read. F1:
  `doc tunable` read a present-but-unreadable tunables doc
  (non-UTF-8 bytes, or a folder at the file's path) as an empty
  table — list PASSed rows=0 over a valid table and diff
  reported "no drift". The doc readers now collect unreadable
  files and every action FAILs naming the file
  (error=unreadable-tunables, the code-map posture); the write
  actions refuse too, since match counts over unread rows are
  unsound. An absent file keeps the guide's INFO/no-rows
  posture, and an empty file honestly reads as zero rows. F2:
  `doc changelog check --base-ref <garbage>` was silently
  inert in local mode (no --diff/--range), where the ref was
  never consulted; the check now verifies an explicitly given
  base ref resolves in every mode, before running, through the
  same helper gather_changeset uses. F3: `shot gaps` treated a
  states.json with no "sources" key at all as the sanctioned
  empty list and PASSed having examined nothing, and reported
  a directory at the states.json path as "absent"; a missing
  key now FAILs plainly, and a folder at the path FAILs as
  present-but-unreadable. F4: three img options silently
  reinterpreted negatives their siblings refuse — `img key
  --band`, `img remap --edge`, `img info --colors` — and the
  sweep found remap's `--tol` and `--wand` had the same gap;
  all five now refuse in compare's plain shape, nothing
  written. F5: `media clip` destinations with no extension
  (or one ffmpeg cannot mux) died as raw ffmpeg text; the
  destination is now validated up front in build_clip for
  every op, with the writable-extension set asked of ffmpeg's
  own muxer list, the way img's validator asks PIL. F6:
  `gameright.core.generate` from a pip-installed package fell
  back to counting parents for its repo root and landed in
  site-packages — --check cried "stale" over current files
  and write mode created generated/ inside the venv;
  repo_root now returns None when no checkout markers are
  found and main refuses plainly (error=no-checkout), while
  an explicit --root and the CI-way source invocation behave
  exactly as before. Regression tests cover each refusal plus
  its happy-path control. The round's three labelled
  suspicions (dupes files= counter semantics, doc task list
  headerless rows, default staging roots in site-packages)
  were not chased.

- Round-6 audit fixes — five proven defects, all in the plain-refusal
  and bootstrap classes. (1) `doc task new` now actually creates
  `design/tasks/README.md` holding the index marker block when it is
  absent: it always claimed to write the index, but on a fresh tree no
  command could create the README, so `doc task check` failed forever
  and the adoption guide's step-4 promise was untrue; `check` now
  passes on a tree `new` bootstrapped, including after the last task
  completes. (2) `media clip spec` load-time validation now checks key
  presence as well as numeric types: a step without `op`, a callout
  without `text`, a hold without `at`, a lower_third without `title`,
  a ba without `after`, and a montage segment without `clip` each
  refuse with the established "… is not usable: …" ClipError instead
  of dying as KeyError tracebacks mid-run. (3) `doc changelog check
  --diff` refuses plainly when the diff file is missing, a directory,
  or not UTF-8, instead of tracebacking — this is the CI-facing path.
  (4) `prove selftests` discovery now excludes any path with a `tests`
  component, not just a leading `tests/` prefix: a package test file
  whose fixtures embed `--selftest` text (this repo's own
  `packages/gameright-prove/tests/test_prove.py`) was mistaken for a
  standalone selftest script and failed the dogfood command on a
  healthy tree; `prove selftests` passes on this repo again. (5) The
  benchmarks tooling refuses corrupt state plainly: `record.py`
  reports the offending line of a malformed `results.jsonl` instead of
  a JSONDecodeError traceback, `runner.py prepare` refuses an
  unreadable golden snapshot record in its `runner: FAIL` shape, and
  `record.py add` rejects negative token counts. Regression tests
  cover every variant beside their controls.

- Round-7 audit fixes — two proven defects in one class, plus the
  surviving instances of the same class the sweep found beside them:
  unguarded UTF-8 reads of hand-authored files crashed with a raw
  UnicodeDecodeError traceback instead of the plain-words refusal the
  sibling loaders already produce. `doc code-map` now refuses plainly
  on a non-UTF-8 `design/code-map.md` in check, row, sweep, and patch
  (FAIL with an `unreadable-code-map` error field; patch writes
  nothing). `doc changelog` reports a non-UTF-8 entry file in
  `changelog/unreleased/` as a problem line in check, next, and
  assemble, and refuses plainly on a non-UTF-8 `CHANGELOG.md` in next,
  assemble, and the change-set check; the release stamper's version
  discovery now passes by files it cannot read as UTF-8 (they report
  as carrying no version, so a desync surfaces in the lockstep check
  rather than as a traceback mid-assemble — previously the crash
  landed after the changelog was rewritten and the entries deleted).
  The same guard now covers the doc group's other user-file reads:
  `doc patch` refuses a non-UTF-8 `--old-file`/`--new-file`/
  `--text-file` argument and a non-UTF-8 `--plan` file; `doc task`
  refuses a non-UTF-8 task file, tasks README, `--body-file`, and
  `done --changelog` target — the last read now happens before the
  task file is deleted, so the refusal leaves the tree untouched.
  Regression tests pin every site, with happy-path controls.

- Round-8 audit fixes — six proven defects and one strong one, in two
  clusters. In the media group, `media sfx` now refuses plainly at spec
  load instead of crashing or writing astray: a cue `scale` that is not
  a number (it multiplied samples with it, tracebacking), a cue `name`
  that is not a plain file name (it became the output path verbatim, so
  `../evil` wrote above the output folder and a longer traversal wrote
  outside the tree entirely, both reported as PASS), and a synth-graph
  duration that is not positive (it rendered a 0-frame wav that
  `--check` then verified as matching). In `media clip spec`, the load
  now validates the step fields it previously left bare — a caption's
  `text` and a lower-third's `title`/`sub` must be text, an export
  step's `width` must be a number (a numeric string is read as the
  number it names, as with the other numeric fields), and an export
  step's kind (spelled `for`, or a stray `kind`) must be one of x, gif,
  portrait, the choices the clip command's own `--kind` flag allows —
  each previously tracebacked mid-run or silently produced the default
  MP4 export with a PASS. In `doc changelog check`, git failure is no
  longer folded into "nothing given": an explicitly passed `--range`
  that git cannot read now FAILs naming the range (it previously fell
  back to the weaker local check and could report PASS for a check that
  never ran), and an unreadable `--base-ref` refuses plainly instead of
  silently emptying the base side (which changed the derived version
  the verdict was computed from). Regression tests pin every refusal,
  with happy-path controls; write paths write nothing on refusal.

- Round-9 audit fixes — five proven defects and one strong one. In
  routes.yaml, a `jobs:` value written as a list (flow `[pause]` or
  block `- pause`) or a bare scalar is no longer silently mishandled:
  the parser now surfaces list shapes as lists, and `prove load-graph`
  plus the `look route` cards refuse the shape in plain words — before,
  the flow style iterated the literal text per character (17 phantom
  jobs for `[pause, settings]`) and the block style dropped the entries
  entirely, either way returning PASS while the job docs escaped the
  existence check the mapping shape enforces. In `media clip spec`,
  the montage surface validates at load what the runner consumes,
  matching the steps surface: segment `clip`/`title`/`sub`/`movie`
  types, `trim` as an [in, out] pair of numbers, segment and top-level
  `join` against the joins the runner implements (fade, cut, dip,
  whip), `callouts` as a list of step objects, and the montage-level
  `fade`, `titles`, `title_style`, `font`, and `end_card` (a
  [title, sub] pair of text) — each previously tracebacked mid-run or
  was silently ignored under a PASS. In `shot gaps`, states-source
  entries are validated at load: a missing or wrong-typed `glob` or
  `regex`, an uncompilable regex, and a regex with no capture group
  now surface as reported problems and a FAIL, instead of tracebacks
  or a silent drop into a green states=0 verdict. `lint blanks` fails
  plainly when an explicitly named `--path` does not exist, the way
  its sibling writers already did, instead of PASS with scanned=0.
  `img compare` and `shot diff` refuse negative `--tol`/`--max-ratio`
  values in the same words: a negative tolerance inverted the img
  comparison (an image against itself reported 100% changed) and a
  negative ratio gate failed identical images in one tool while the
  other silently dropped it to no limit. And `prove selftests` now
  says when its dirty-tree guard could not run: outside a git working
  tree the sweep carries a plain-words caveat and `tree_guard=none`
  instead of an unmarked PASS, with the prove doc's wording corrected
  to match.

## [0.1.1] - 2026-12-08

- A new adoption guide for existing game projects
  (docs/adopting.md, indexed from the docs index and linked from
  game-setup.md): the incremental, no-restructuring path —
  install and the deps gate, lookup and prove on the repo as it
  stands, the changelog discipline meeting an existing
  CHANGELOG.md (the base-version derivation, the bracketed-
  heading placement behaviour and its one-time remedy, the old
  Unreleased section's fate), the design-doc surfaces à la
  carte, and shot configuration for a project that does not
  implement the shot protocol yet — plus the state GameRight
  keeps in a repo, file by file, and an opt-in full-setup
  section for owners who want the restructure into GameRight's
  layout. Every command and expected result was verified against
  the real CLI on a scratch existing-shaped Godot project. The
  README gains a "Try it in your game" section carrying the
  canonical copy-paste setup prompt for the reader's agent; the
  same prompt heads the guide, and a new root-suite test asserts
  the two marked copies stay byte-identical.

- The round-5 downtime audit's four findings now refuse in plain
  words instead of dying as tracebacks, and the package-independence
  CI leg tests the change's own builds again.

  `media clip spec` validated a spec's document shape but not the
  numeric fields its runner coerces bare: a caption step's
  `"start": "abc"`, a hold step's `"at"`, or a montage's `"hold_end"`
  escaped `compose._step()` as a ValueError. `spec()` now validates
  the numeric fields the runner consumes (a step's
  start/end/at/dur/sub_size, segment sub_size and callout fields,
  the montage hold_end) at the same load point, refusing as
  ClipError("spec … is not usable: …"). The acceptance is float()'s
  own, and a numeric string is rewritten to the number it names at
  the load: one reader (clip.caption) compares the raw value it is
  handed, so a string the load blessed must not reach it as a string.
  The same gap in `media` track rows is closed: `track.keys()`
  checked that a row carries "t" and a list "box", then float()ed
  them bare, so a string t, a string box entry, or a two-entry box
  tracebacked, through both the track-file and the movies.json
  paths. Rows from every source now validate as [t, x, y, w, h]
  numbers at the load, refusing as ClipError("… is not usable: …").

  `lint move --plan` checked only that its plan is a JSON object,
  then iterated each value as a file list: `{"dest": 5}` died with a
  TypeError. The plan branch now mirrors `lint split`'s validation —
  every value a list of strings — and refuses with the plan shape it
  already named for non-objects.

  `shot movie`'s encode door hard-imported gameright-media, which
  gameright-godot-shot deliberately does not declare (the movie mode
  reaches it lazily; without it the group works and only an encode
  cannot run). In a core+godot-shot-only install the encode died
  with a raw ModuleNotFoundError. The import is now guarded at the
  encode door: `movie_cut` returns "shot movie encoding needs
  gameright-media: pip install gameright-media" as its error, and
  `shot movie` refuses with the same instruction before recording,
  beside the existing ffmpeg check. Declaring the dependency was
  rejected: the media reach is two lazy import sites in one module,
  and the pick-and-choose premise is the package's stated design.

  The package-independence CI leg has been red since PR #59 for a
  different reason than it appeared: its install step ran pip with
  the index enabled and only --find-links at the wheelhouse, and
  pip silently downloaded the published same-version dists — the
  leg ran this change's suites against the last release's code, so
  gameright-godot's allow/hold refusal tests (godot_qa's own, added
  by PRs #52–#59) errored against the stale published godot_qa. The
  tests were never misplaced; the install now mirrors the
  wheelhouse job — third-party deps from the index first, then the
  package with --no-index --find-links wheelhouse — so every leg
  runs against the builds from the change under test.

- Three round-2 audit fixes. (1) `doc patch apply` validated a plan's
  op names and required keys but not their types, and the ops coerce
  with str() as they run — so a plan value of the wrong type was
  silently written into the target document as its Python repr (a
  `new: ["y"]` replace produced the literal text `['y']`) and reported
  RESULT PASS. Plan validation now requires every required field (all
  of them text fields) to be a string, plus `ensure-line`'s optional
  `after`, and refuses in plain words naming the op, the field, and
  what it got (`plan op 1 (replace): "new" must be a string, got a
  list.`). Validation still runs over the whole plan before op 1, so a
  plan with one bad op among good ones writes nothing. (2) `shot diff`
  returned "same" on its sha256 shortcut before either file was read
  as a PNG, so two identical non-PNG files — or the same corrupt frame
  in both runs of a folder diff — reported RESULT PASS. The shortcut
  now stands only when the identical bytes parse as a PNG (one read
  speaks for both sides); an unreadable pair reports `unreadable` and
  FAILs, and a mixed pair's error names the file that actually failed
  to read instead of the pair's label. (3) `ship notes` called every
  unusable data file "missing or empty": a present-but-corrupt
  version.json was misstated, and a non-UTF-8 one escaped the loader
  as an uncaught UnicodeDecodeError. The loader now reports the real
  cause — missing, empty, or could-not-be-read with the reader's
  reason — and the publish note uses it; the publish itself still
  PASSes with `{}` written, as designed. Regression tests cover each
  case, including the mixed-plan atomicity case and byte-identical
  valid-plan and identical-PNG controls.

- GameRight reorganization, step 3: the registry is federated and the
  CLI is renamed. gameright-core now discovers its command providers
  through the `gameright.commands` entry-point group
  (importlib.metadata): each installed toolset distribution declares a
  `register(registry)` callable there, core registers its own commands
  (`doc changelog`, `prove deps` — their definitions moved into
  `gameright.core.definitions`) first, and duplicate command ids across
  providers are a hard error. The built-in toolsets dogfood the
  mechanism: their definitions split from the old `wdbtools.commands`
  into one module per phase group under `wdbtools.definitions`, and
  the root distribution — renamed `wdbtools` → `gameright` — declares
  their entry points; core holds no hardcoded command list. With the
  current toolsets installed the surface is identical in content:
  71 commands, verified definition-for-definition against the old
  registry. The rename: the `gameright` and `gr` console scripts ship
  in gameright-core, `python -m gameright` works, MCP tools are
  `gameright_*`, the generated catalog and MCP list are regenerated,
  and the `wdb` script and name are removed entirely — no shim, per
  Vira's call. `prove catalogs` now validates docs' `gameright ...`
  references. The game-facing protocol flags built inside the shot
  and gates toolsets (`--wdb-shot-*`, `--wdb-dpr`, `--wdb-phaseN-smoke`)
  are unchanged in this step: they are those toolsets' internals, and
  their rename rides with the Godot toolset split. CI's tests job now
  installs the root distribution so the entry points exist, and all
  workflow invocations use the new name.

- GameRight reorganization, step 2: the core machinery is extracted
  into a new `packages/gameright-core` subpackage (dist
  `gameright-core`, import `gameright.core`) — the define-once command
  registry, the tool contract kit, CLI/MCP/catalog generation, the CLI
  framework, the external-deps machinery, and the changelog mechanics.
  The `wdbtools` package now consumes core from the subpackage; the
  `wdb` CLI, all 71 commands, and the MCP tool surface are unchanged.
  The registry's handler-context type moved into core with the
  registry, and the `doc changelog` / `prove deps` handlers now resolve
  from `gameright.core`. Core's own tests live in
  `packages/gameright-core/tests`, CI installs the package and runs
  its suite beside imglib's and godot-qa's, and the changelog release
  machinery also stamps core's `__init__` so the unified version line
  stays stamped everywhere it is read at runtime.

- GameRight reorganization, final step: the README is now the front
  door only, and the usage documentation lives outside it. The
  README keeps the identity, a one-line-per-toolset map, install,
  the setup gate, and pointers — down from 856 lines to ~120. The
  Commands sections it carried moved, lightly edited for their new
  homes and for post-split accuracy, into a new `docs/` tree: one
  page per toolset package (core, look, prove, doc, media, img,
  godot, godot-shot), a page for the ship group the root
  distribution carries, and pages for installing, machine setup,
  setting up a game project to use GameRight, adding a command,
  and the conventions pointer — with `docs/publishing.md` kept and
  linked, and the generated catalog linked (never moved) as the
  exhaustive reference. Two stale claims were corrected in the
  move: the dupes/unused hygiene checks have landed (as the
  godot-qa kit in gameright-godot), and hostify was not ported.
  No command, package, or generated surface changed.

- Fixes the `gameright img` group dying with an uncaught
  PIL.UnidentifiedImageError traceback on an image file that exists
  but cannot be read (found by the hub's round-2 downtime audit of
  GameRight): a text file named .png, or a PNG truncated after its
  header, crashed all five commands — info, compare, key, matte and
  remap — while a missing file refused plainly and sibling commands
  refused unreadable files plainly. Every img builder now loads
  through one shared guard in the command surface, which turns a
  failed load (UnidentifiedImageError / OSError from Pillow) into
  the group's plain FAIL shape — "Input is not a readable image:
  <path> (<reason>). Nothing was read or written.", RESULT FAIL
  with error=input-unreadable — before any work or writing happens;
  `img compare` names whichever side failed to load. Missing-file
  behaviour and every happy path are unchanged. Regression tests
  cover each command through the real CLI with an unreadable file,
  a truncated PNG, and a valid-image control.

- Hardens GameRight's user-maintained JSON readers against malformed
  content (downtime audit findings F5–F8 and F11): the files a game
  project keeps by hand now refuse in plain words instead of dying
  with a Python traceback. `gameright prove dupes --gate` validates
  tools/data/dupes_allow.json at the load — unreadable JSON, a
  non-list top level, or an entry with no "key" FAILs the report
  naming the file and the problem. `gameright prove unused` does the
  same for tools/data/unused_hold.json (entries must name "path",
  "name" and "why"). `gameright prove warnscan --baseline` refuses a
  baseline that is not readable JSON, or not a list of findings,
  beside its existing "baseline not found" refusal, instead of
  crashing after the Godot run it diffs against. In media,
  `clip.region()` and `track.keys()` share a guarded movies.json
  load — unreadable JSON or a missing "movies" object raises
  ClipError("movies.json … is not usable: …") — and a per-frame
  track file refuses the same way when it is not readable JSON or
  its rows lack "t"/"box". Happy paths are unchanged; regression
  tests cover every reader, bad and well-formed.

- Closes the last type-validation gaps in the user-maintained JSON
  loaders (round-3 audit P1–P5 plus one latent sibling): the loaders
  validated a file's shape and a field's presence but not a nested
  value's type, so a wrong-typed value reached code that assumed the
  right type and died with a traceback instead of the plain refusal
  its siblings give. `shot movie` now validates the movies.json
  catalog at the load — "movies"/"scenarios"/"views" must be objects
  whose entries are objects, "sets" an object whose entries are
  lists of names — and refuses with "Bad catalog in
  tools/data/movies.json: …" naming the section, the entry, and the
  expected shape, on both the --list and record paths. `prove dupes
  --gate`'s allow loader requires each entry's "key" to be a string,
  and `prove unused`'s hold loader requires "path"/"name"/"why" to
  be strings, both refusing via DataFileError like their other
  malformations. `shot flows` and `shot gaps` flag a flow whose
  "covers" is not a list ("covers" is not a list) instead of crashing
  on len() or silently miscounting a string's length. `shot textsize
  --from` skips a texts-dump row whose "text"/"path" is present but
  not a string, beside the existing non-numeric-px skip. And ship's
  `_version_label()` catches UnicodeDecodeError like its sibling
  reader, so a non-UTF-8 version.json falls back to "dev" instead of
  escaping `ship export`'s cache-id fallback. Happy paths are
  unchanged; regression tests cover every variant and the
  well-formed controls.

- Two wrong-shape tracebacks left in the media clip paths, found by
  the hub's round-2 downtime audit (P2, P3), now refuse in plain
  words. `media clip`'s region lookup read a movie's "regions"
  values unguarded: a list-valued "regions", an object-valued
  region, or a region list holding a non-numeric entry died with a
  TypeError/ValueError out of `clip.region()`. It now validates
  that "regions" is an object and the named region is a list of
  numbers, refusing as ClipError("movies.json … is not usable:
  …") naming the file and the problem — the shape the file's other
  loaders already use. `media clip spec` refused invalid JSON
  plainly but tracebacked on valid JSON of the wrong shape: a
  top-level list died on `.get`, and an object with neither "in"
  nor "montage" died on a KeyError. `compose.spec()` now checks
  the parsed document's shape before use — it must be an object,
  "steps" a list of objects, "montage" a list, and one of "in" or
  "montage" present — refusing as ClipError("spec … is not usable:
  …"). Happy paths are unchanged; regression tests cover every
  bad shape and the well-formed controls.

- Fixes `gameright prove deps` for installed users (found by the
  hub's downtime audit of GameRight): the deps manifest lived only
  at the repo root and was not shipped in the gameright-core wheel,
  and the manifest lookup assumed a source-checkout layout — so
  anyone who installed GameRight (the PyPI route the install docs
  send them through) got `RESULT FAIL manifest=unreadable` before
  a single dep was checked, even though the install, setup, and
  game-setup docs all name `prove deps` as the finishing setup
  gate. The manifest now travels with the package: a byte-identical
  copy of the repo-root deps.toml is bundled as package data
  (gameright/core/data/deps.toml), and the lookup falls back to it
  when no checkout manifest is found walking up — a checkout's own
  deps.toml still wins when present. A test fails if the bundled
  copy and the declaration ever drift. Installed users also gain
  the manifest-driven resolution the checkout always had (the
  $GODOT_BIN step and the pinned home install in `find_program`),
  which degrades without a readable manifest. Regression tests
  cover the installed-layout resolution, the checkout precedence,
  and the bundle identity.

- Fix to the PyPI publish workflow: the first live dispatch
  failed in the plan job with "Invalid format 'Publishing:
  gameright'". The plan step redirects the script's stdout
  into $GITHUB_OUTPUT, where every line must be a key=value
  output — the script's human-readable "Publishing: ..." line
  went to stdout and corrupted the output format. That line
  now goes to stderr (it still appears in the run log), and
  the `dists=` output line is byte-identical. The whole
  workflow was checked for the same class of bug; the plan
  script's `dists=` line is the only other stdout print under
  a $GITHUB_OUTPUT redirect, and it is a legitimate output.
  Nothing is published by this change.

- Fix to the PyPI publish workflow (PR #44): PyPI trusted
  publishing binds one (owner, repository, workflow, environment)
  configuration to exactly one project, so the shared `pypi`
  environment that worked for the first registration refused the
  second — Vira hit this live registering `gameright-core` after
  `gameright`. Each distribution now publishes under its own
  GitHub environment: the `gameright` metapackage keeps `pypi`
  (its PyPI registration is already correct and stays valid),
  and every other distribution gets `pypi-<name>` —
  `pypi-gameright-core`, `pypi-gameright-doc`,
  `pypi-gameright-media`, `pypi-gameright-look`,
  `pypi-gameright-prove`, `pypi-gameright-img`,
  `pypi-gameright-godot`, `pypi-gameright-godot-shot`. The plan
  job derives the environment name from the distribution name
  and passes it through the matrix to the publish job.
  `docs/publishing.md` gains the per-project environment table
  and says plainly that the `gameright` registration stands
  as-is while the other eight use their `pypi-<name>`
  environments. Nothing is published by this change.

- PyPI publication machinery (Vira approved 2026-12-07): a new
  `publish.yml` workflow that publishes the nine GameRight
  distributions by trusted publishing (OIDC — no stored API tokens
  anywhere) and only ever by hand: `workflow_dispatch` with a
  target of one distribution or `all`, a plan job that refuses any
  ref but `main` and derives the matrix from the tree, one publish
  job per distribution under the `pypi` environment (build +
  `twine check` + the official PyPI publish action, pinned by
  commit), and a summary job that states plainly which
  distributions published and which did not. Nothing publishes on
  push, tag, or pull request, and this change publishes nothing
  itself. `docs/publishing.md` documents how it works, the
  one-time pending-trusted-publisher setup on PyPI that remains
  Vira's to do for each of the nine project names, and the
  release flow — version line first via the changelog machinery,
  then dispatch; published versions are immutable, so a bad
  release is yanked and superseded, never re-uploaded.

- Fix the PyPI summary-length failures the first live publishes
  surfaced: PyPI rejects an upload whose `summary` field exceeds
  512 characters (HTTP 400), a rule `twine check` does not
  enforce. gameright-core and gameright-doc published cleanly at
  0.1.0, but the root `gameright` metapackage's description ran
  ~850 characters and its upload was refused. The root
  description and gameright-godot-shot's (524 characters, over
  the limit and due to fail on its own first publish) are
  shortened to 478 and 466 characters respectively, preserving
  their meaning — the fuller per-toolset detail already lives in
  the packages' READMEs, which are the long descriptions. A new
  test in tests/test_metapackage.py asserts every distribution
  in the tree (root + all packages/*, enumerated from the tree,
  never a hardcoded list) keeps its description within PyPI's
  512-character summary limit, so the rule is caught locally
  from now on. Nothing was republished by this change: the
  shortened summaries take effect with each dist's next release.

- Reframes GameRight's positioning (Vira's decision, 2026-12-08):
  the README, the docs index, the install page, and the root
  distribution's PyPI description now lead with what the
  reorganization already made true — a portable, token-efficient
  agent coding harness for game development, a modular CLI with
  a generated MCP surface for lookup, proof, evidence, and
  design documentation, with the Godot toolsets as first-class
  optional packages rather than the identity. WhatDwellsBelow,
  the worked example the tools grew out of, is presented as the
  worked example rather than the premise. The register stays
  honest and narrow: a focused harness at 0.1.x, not a framework
  or an IDE.

  New page docs/non-godot.md covers the portable path: the
  generic-only install (the six generic toolsets, 32 of the 70
  commands, verified from a clean generic-only venv), what it
  gets and leaves behind, the project surfaces it adopts, and
  the known seams, named plainly and verified live — the deps
  gate reads one repo-wide manifest in which Godot is required,
  so `gameright prove deps` fails on a Godot-less machine even
  for a generic-only install (no generic command shells out to
  Godot); `doc code-map check` diffs against live .gd files, a
  GDScript-shaped assumption inside a generic toolset; and the
  portable claim is structural so far, with a second,
  non-WhatDwellsBelow reference project recorded there as the
  named follow-up that would make it proven. docs/doc.md gains
  a section presenting the doc toolset, the changelog
  machinery, and the log discipline as one design-documentation
  system, with the recommended repo layout for an agent-driven
  project. No code changes; the repo's GitHub About text was
  updated to match, outside this change set.

- Closes the last unguarded comparison-sidecar load, flagged by the
  PR #53 worker: `track.reframe()` read a segment's
  .comparison.json sidecar bare when called with comparison=None,
  so a sidecar that was not readable JSON died as a JSONDecodeError,
  one that was not an object died as a TypeError, and one missing
  "after" died as a KeyError — tracebacks out of the media API
  surface instead of the plain ClipError refusal PR #53 established
  at the montage compose site. The compose site's guard is now one
  shared loader, `track.load_comparison_sidecar`, and both doors
  route through it: a bad sidecar refuses as ClipError("comparison
  sidecar … is not usable: …") from either. The montage flow was
  never exposed (it resolves the recipe before reframe sees it);
  this is API-surface hardening. Happy paths are unchanged;
  regression tests cover reframe's bad-sidecar refusals, its valid
  sidecar, and the explicit-comparison path that never reads the
  sidecar.

- Closes the godot-shot package's remaining malformed-input
  tracebacks (round-2 audit P4–P6) and one godot_qa hold-loader gap
  (Q2). The shot package's JSON loaders caught JSONDecodeError but
  not UnicodeDecodeError, so a non-UTF-8 states.json, flow JSON, or
  .texts.json dump escaped `shot gaps`, `shot flows`, and `shot
  textsize --from-dir` as a traceback while every sibling package's
  loaders already refused plainly; UnicodeDecodeError now rides in
  every JSON-load except tuple in the package (flows, publish
  manifests, states, texts dumps, cover dumps, and the textsize /
  movie / tutorial data files). `shot gaps` also validates the
  states.json "sources" shape up front — a string, an object, or a
  list holding non-objects refuses with a plain line naming the
  required list-of-objects shape instead of an AttributeError inside
  find_states. And a textsize texts row whose "px" is not a number
  ("big", a list) is now skipped like the null-px case the code
  already filtered, instead of crashing the float conversion. In
  godot_qa, `prove unused`'s hold loader now requires the "hold" key
  its own refusal message names: an object without one (a typo'd
  "holds", an unrelated object) silently held nothing and left the
  meant-to-be-held names apply-ready; it refuses plainly instead.
  Happy paths are unchanged; regression tests cover each refusal,
  each skip, and the well-formed controls.

- Finishes the malformed-JSON hardening from the hub's downtime
  audit (findings F4, F9, F10, F12, F13): the remaining places where
  valid JSON of the wrong shape — or tool output in an unexpected
  shape — died with a Python traceback now refuse in the owning
  command's plain words. In the shot group, `gameright shot movie`
  and `gameright shot tutorial` refuse a catalog/manifest that is
  not a JSON object ("… is not a JSON object", INFO found=0, the
  commands' established can't-proceed shape), and `gameright shot
  gaps` refuses a states.json that is not an object the same way.
  A run folder's cover dump without a usable "vp"/"rects" pair is
  skipped by `gameright shot textsize` — like an unreadable one —
  instead of crashing the summary mid-run. The fullmap stitcher
  now honours its own contract on a bad sweep: a sweep.json that
  is not an object, is missing one of its facts, or carries a tile
  entry missing one of px/pz/ux/uy/file/r/c raises a plain
  ValueError naming what is absent ("the sweep looks stale or
  partial; re-run the game's sweep op") instead of a bare KeyError
  or TypeError. In media, a segment's .comparison.json sidecar
  that is not readable JSON, or is not an object naming "before"
  and "after", refuses as ClipError("comparison sidecar … is not
  usable: …") instead of escaping the clip handler, and an
  ffprobe frame rate that is not "num/den" refuses as
  ClipError("ffprobe reported an unusable frame rate …") instead
  of a ValueError out of `media clip info`. Happy paths are
  unchanged; regression tests cover every site, bad and
  well-formed.

- Fixes the shot toolset's bare numeric-coercion tracebacks
  (found by the hub's downtime audit of GameRight, round 4;
  every variant reproduced through the CLI before fixing): a
  user-authored JSON value fed to a bare int()/float() died as a
  traceback with no RESULT line, breaking the contract that the
  last line is always a RESULT line.

  - `shot flow`: the flow header's numeric keys (settle_ms, seed,
    floor, width, height, fixed_fps) are validated where the flow
    is loaded — a new flow_header_error in the flows module, fed
    by a new parse._int helper — and a wrong-typed value refuses
    in plain words ("Bad flow in <file>: "width" is '720p', not
    a whole number", INFO, found=0). The header coercion now
    lives in one shared copy (_cfg_from_flow), which the other
    run paths already used; textsize's run phase, the movie
    compose, and the tutorial manifest check each validate the
    flows they are about to feed it, so no user-authored header
    reaches the coercion unchecked.
  - `shot movie`: movie_catalog_error — the load-time validator
    the earlier catalog fix established — now also checks the
    entry fields the compose path consumes: a movie's fps,
    width, height and header numbers and a scenario's header
    numbers must be whole numbers, a movie's "timeline" and a
    scenario's "steps" must be lists. Both the --list and the
    compose paths refuse a bad catalog at the load; a dict
    "timeline" no longer silently becomes its keys as steps.
  - `shot textsize`: textsize_config_error now validates the
    sections beyond viewports/min_css that the command consumes
    — "allow" (an object of numeric floors keyed by patterns
    that compile), "skip" (a list of patterns that compile),
    "flows" and "gate" (lists of names) — and
    textsize_cover_error also requires "cover" to be an object
    whose shares are numbers, beside the cover-key shape it
    already checked.

  One acceptance question, settled by sibling behaviour and
  recorded here: a numeric string that parses cleanly ("720")
  is still accepted everywhere this change validates — the
  flow header and the movie catalog have always coerced through
  int(), which parses it, and parse._int mirrors _float's
  string-parsing for the same reason. (The textsize config's
  own numeric fields were already stricter — _is_number, real
  JSON numbers only — and "allow" floors follow that file's
  established rule, as min_css does.) A bool is refused as a
  whole number, matching _is_number's exclusion. The happy
  paths are unchanged. Regression tests cover every reproduced
  variant at the helper level and through the CLI dispatch,
  plus the well-formed controls.

- GameRight reorganization, step 4.0 (the micro-step the step-4 audit
  requires before any toolset split): the shared lookup helpers move
  from `wdbtools.look` into gameright-core as `gameright.core.found` —
  the `Found` result type, `_clip`, `_root`, `_rel`, `_walk`,
  `_missing_root`, `_git`, and `parse_routes` (with `_yaml_scalar`) —
  and every importing toolset module (codemap, gates, img, lint,
  media_clip, media_sfx, patch, prove, prune, ship, shot, tasks,
  tunables, and look itself) now imports them from core, so no toolset
  depends sideways on the look module for them. `wdbtools.session`
  moves to `gameright.core.session` with it (the run-log surface both
  `look summary` and `doc prune` stand on; the summary handler string
  follows), and its tests move to the core package's suite. One
  deliberate adaptation: `_root`'s no-`--root` default now walks up
  from the module file to the nearest ancestor carrying a `.git`
  entry instead of counting parents — the count changed with the
  move, and core's other modules already find their checkout by
  walking up to a marker; in a checkout the result is the same repo
  root as before. The command surface is unchanged: the federated
  registry still carries the same 71 commands and the generated
  surfaces show no diff. Also in this step, at Vira's direction: the
  core package tests' two negative CLI tests (and the `--version`
  test) now capture argparse's stderr/stdout, so a green CI log no
  longer carries stray `invalid choice` error lines.

- GameRight reorganization, step 4 (first split): the doc toolset is
  extracted from the root distribution into its own subpackage,
  `packages/gameright-doc` (dist `gameright-doc`, import
  `gameright.doc`, version 0.1.0 on the unified line). The doc group's
  own modules — patch, tasks, tunables, codemap, prune, and the shared
  docio text-I/O support — move there whole, and its command
  definitions move to `gameright.doc.definitions`, registered through
  the `gameright.commands` entry point the package itself declares;
  the root `gameright` distribution drops its doc entry point and
  instead depends on `gameright-doc`, like any consumer of an
  installed toolset. `doc changelog` and the changelog mechanics stay
  in gameright-core, and prune's run-log machinery stays in core's
  session module (both landed earlier); the Godot lint writers, still
  in the root distribution until step 5, now import docio from
  `gameright.doc`. One shared piece moves the other way: the `about`
  handler and its `register_about` helper — used by every group, so
  core's by the standing ruling — move from `wdbtools.definitions`
  into `gameright.core.definitions`, and every built-in provider
  registers its `about` from there. The federated surface is
  unchanged: 71 commands, verified definition-for-definition against
  the pre-split registry (the only diffs are the moved handlers'
  module paths), and the generated catalog/MCP surfaces show no diff.
  The doc group's tests (133) move to the package's own suite; CI
  installs gameright-doc and runs it alongside the other packages'.
  Installing only gameright-core still yields a working CLI carrying
  core's own commands.

- GameRight reorganization, step 4 (fifth and final split) combined
  with step 6's imglib fold: the img toolset is extracted from the
  root distribution into its own subpackage, `packages/gameright-img`
  (dist `gameright-img`, import `gameright.img`, version 0.1.0 on the
  unified line), and the imglib library folds into the same
  distribution — `packages/imglib` and its pyproject cease to exist
  as a separate dist. The surface module (`gameright.img.img`) and its
  definitions (`gameright.img.definitions`) move from `wdbtools`,
  registered through the `gameright.commands` entry point the package
  itself declares; the root `gameright` distribution drops its `img`
  entry point and instead depends on `gameright-img`, like any
  consumer of an installed toolset. The library rides beside the
  surface as the top-level `imglib` import package in the same src
  tree — same modules, same public surface, import name unchanged —
  and the img↔imglib edge stays one-way and lazy: the surface loads
  the library per command, the library imports nothing from the
  surface, the registry, or the repo, and the shot group's stdlib PNG
  codec remains a separate stack by design (not merged). The fold's
  known landmine is defused: `img.py`'s `_package_src()` no longer
  computes the old `packages/imglib/src` path from the module's depth
  in `src/wdbtools`; the checkout fallback now resolves to this
  distribution's own src root, derived from the module's depth in the
  folded layout, and a test pins it there. imglib's own OpenCV
  SystemExit hint — the one name-based install string — now names
  `gameright-img`. The library's declared deps (Pillow, numpy,
  OpenCV) move into gameright-img's pyproject beside gameright-core;
  they stay out of deps.toml, per the standing boundary (deps.toml
  never carried an imglib section — the library's deps were always
  its own pyproject's). Core's deps-scan roots gain both of the new
  package's src dirs (the surface's and the library's), and the
  version lockstep test's pinned set swaps the folded-away
  `packages/imglib/pyproject.toml` for `packages/gameright-img/
  pyproject.toml` — the discovery-based stamper finds the new shape
  on its own, including the surface's new `__version__`. The img
  tests and the library's suite (golden keytest included) move into
  the package's own suite; the root bridge test becomes
  `test_gameright_img_package.py`, carrying the old imglib bridge
  checks (layout, golden set, no-scunet, standalone self-test) beside
  the toolset standalone checks, and the library's standalone probe
  now also pins that importing imglib pulls in neither the surface
  nor the registry. CI installs gameright-img in place of the old
  imglib install and runs the combined package suite in place of the
  imglib suite. The federated surface is otherwise unchanged: 71
  commands, verified definition-for-definition against the pre-split
  registry (the only diffs are the five img handlers' module paths),
  and the generated catalog/MCP surfaces show no diff. Installing
  only gameright-core still yields a working CLI carrying core's own
  commands, and the root distribution without gameright-img simply
  has no img group.

- GameRight reorganization, step 4 (third split): the look toolset's
  generic half is extracted from the root distribution into its own
  subpackage, `packages/gameright-look` (dist `gameright-look`,
  import `gameright.look`, version 0.1.0 on the unified line). This
  is the first split that cuts inside a single module: `look.py`
  held both halves interleaved, so the generic commands — xref,
  func, route, stat, changed — move to `gameright.look.look`, the
  whole of `context.py` moves to `gameright.look.context`, and the
  group's definitions for those commands plus `summary` (whose
  handler is core's session module, as before) and the group's
  `about` move to `gameright.look.definitions`, registered through
  the `gameright.commands` entry point the package itself declares;
  the root `gameright` distribution drops its `look` entry point to
  `look-godot` and instead depends on `gameright-look`, like any
  consumer of an installed toolset. The Godot third of the module —
  scenes, facade, scripts — stays in `wdbtools.look` in the root
  distribution until step 5 moves it to the Godot toolset; the two
  halves share nothing but the helpers in `gameright.core.found`
  (step 4.0), and the tiny `_emit` handler adapter is duplicated in
  both on purpose so neither imports the other. Two seams were
  handled on the way: `context`'s default-root fallback counted
  parents from its old home, so it now walks up to the nearest
  `.git` ancestor like core's `found._root`; and core's deps-scan
  roots are unchanged, because the moved code shells out to nothing
  (its git work goes through core's `_git`, already scanned). The
  federated surface is unchanged: 71 commands, verified
  definition-for-definition against the pre-split registry (the
  only diffs are the six moved handlers' module paths), and the
  generated catalog/MCP surfaces show no diff. The generic look
  tests move to the package's own suite (the stat tests travel with
  their command, out of the mixed SceneFacadeStatTests class, whose
  scenes/facade remainder stays in the root suite until step 5);
  CI installs gameright-look and runs its suite alongside the other
  packages'. Installing only gameright-core still yields a working
  CLI carrying core's own commands, and the root distribution
  without gameright-look still serves the Godot look commands.

- GameRight reorganization, step 4 (second split): the media toolset
  is extracted from the root distribution into its own subpackage,
  `packages/gameright-media` (dist `gameright-media`, import
  `gameright.media`, version 0.1.0 on the unified line). The media
  group's modules move there whole, renamed for their new home —
  clip (ffmpeg/ffprobe clip edits), compose, promo, and track (the
  compose layer standing on clip), and sfx (the stdlib placeholder
  SFX synth) — and its command definitions move to
  `gameright.media.definitions`, registered through the
  `gameright.commands` entry point the package itself declares; the
  root `gameright` distribution drops its media entry point and
  instead depends on `gameright-media`, like any consumer of an
  installed toolset. The one reverse edge is rewritten in the same
  change: the shot group, still in the root distribution until
  step 5, now lazily imports `gameright.media.clip` at its two movie
  sites (encode and readback), and core's deps-scan test gains the
  media package's src dir as a scan root, so the ffmpeg/ffprobe call
  sites stay covered by the undeclared-program guard now that they
  live outside `src/wdbtools`. The federated surface is unchanged:
  71 commands, verified definition-for-definition against the
  pre-split registry (the only diffs are the two moved handlers'
  module paths), and the generated catalog/MCP surfaces show no
  diff. The media group's tests (47) move to the package's own
  suite; CI installs gameright-media and runs it alongside the
  other packages'. Installing only gameright-core still yields a
  working CLI carrying core's own commands.

- GameRight reorganization, step 4 (fourth split): the prove
  toolset's generic half is extracted from the root distribution
  into its own subpackage, `packages/gameright-prove` (dist
  `gameright-prove`, import `gameright.prove`, version 0.1.0 on the
  unified line). Like the look split before it, this one cuts inside
  a single module: `prove.py` held both halves interleaved, so the
  generic checks — contracts, catalogs, load-graph, docs-size,
  selftests — and the diff-driven prove umbrella move to
  `gameright.prove.prove`, and the group's definitions for those
  commands plus the group's `about` move to
  `gameright.prove.definitions`, registered through the
  `gameright.commands` entry point the package itself declares; the
  root `gameright` distribution drops its `prove` entry point to
  `prove-godot` and instead depends on `gameright-prove`, like any
  consumer of an installed toolset. (`prove deps` is core's own
  definition and does not move.) The Godot half of the group —
  script-cap and the godot-qa bridges (dupes, unused) in
  `wdbtools.prove`, and the runtime gates in `wdbtools.gates` —
  stays in the root distribution until step 5 moves it to the Godot
  toolset; the two halves share nothing but the helpers in
  `gameright.core.found` (step 4.0), and the tiny `_emit` handler
  adapter is duplicated in both on purpose so neither imports the
  other. Three seams were handled on the way. First, the umbrella
  selects two Godot-side checks for .gd changes — script-cap, and
  gd-load under `--gates`, whose lazy `from .gates import` was the
  same-module case of the same edge: both now resolve through a
  lazy, optional import of the future `gameright.godot` toolset,
  and with that toolset absent (the normal case until step 5) each
  degrades to a plain-words INFO that says why, never a crash and
  never a hard dependency of gameright-prove; this is the one
  intended behavioural delta, and both directions of the seam are
  tested (absent degrades; a stand-in toolset's checks run). The
  gates' own build gate, which borrows load-graph, now imports it
  from gameright-prove — the root distribution depending on an
  installed toolset, the direction the splits are built on.
  Second, the umbrella's tools-shaped sniff keeps its generated/
  and src/wdbtools clauses and gains a packages/ clause (a row of
  gameright-* toolset dirs), since the layout it was written
  against is exactly what step 4 is dissolving. Third, `prove
  catalogs`' doc-reference pattern now derives its group set from
  the registry instead of a hardcoded list that had silently
  stopped covering the media, lint and img groups — on this repo's
  own docs the checked references rise from 133 to 177, all naming
  real commands. Core's deps-scan roots gain the new package's src
  dir, because the selftests runner's subprocess call sites moved
  with it. The federated surface is otherwise unchanged: 71
  commands, verified definition-for-definition against the
  pre-split registry (the only diffs are the six moved handlers'
  module paths), and the generated catalog/MCP surfaces show no
  diff. The generic prove tests move to the package's own suite
  (the script-cap and dispatch remainders stay in the root suite
  until step 5); CI installs gameright-prove and runs its suite
  alongside the other packages'. Installing only gameright-core
  still yields a working CLI carrying core's own commands, and the
  root distribution without gameright-prove still serves the
  Godot prove commands.

- GameRight reorganization, step 5 (final PR): the shot group
  leaves the root distribution for its own Godot toolset
  distribution, `gameright-godot-shot` (import
  `gameright.godot_shot`), and its 3,067-line monolith is
  decomposed along its own seams: `protocol` (the shot protocol
  contract), `driver` (launching Godot; the capture / flow
  handlers), `flows` (flow files, the survey, gap analysis, the
  bake check), `record` (the textsize / movie / fullmap /
  tutorial modes), `images` (the post-capture PNG commands),
  `imgops` + `pngimg` (the shared image operations and the
  stdlib PNG codec — the group's deliberate duplication, never
  imglib, kept by design), `parse`, and `definitions`. The
  command surface is unchanged (70 commands; only the shot
  handlers' module paths moved), the group's tests move with it,
  and the root distribution now carries only the ship group.

  The same PR renames the shot protocol flags (Vira's ruling:
  gameright-shot only, no compatibility spelling). The family
  `--wdb-shot`, `--wdb-shot-seed=`, `--wdb-shot-show=`,
  `--wdb-shot-floor=`, `--wdb-shot-out=`, `--wdb-shot-scale=`,
  `--wdb-shot-settle-ms=`, `--wdb-shot-scene=`,
  `--wdb-shot-zoom=`, `--wdb-shot-hud=`, `--wdb-shot-width=`,
  `--wdb-shot-height=`, `--wdb-shot-px=`, `--wdb-shot-pz=`,
  `--wdb-shot-steps=`, `--wdb-shot-frames=`,
  `--wdb-shot-nopix=1`, `--wdb-shot-texts=1` and
  `--wdb-shot-aim=0` is now spelled `--gameright-shot-*`, and
  the family's one outlier — the display-scale override a game's
  UI text layer reads during shot runs, `--wdb-dpr=` — is now
  `--gameright-shot-dpr=`. Nothing in GameRight emits or accepts
  the old spellings.

  The recorded trade (Vira, 2026-12-07): the rename ends
  GameRight's ability to drive the frozen WhatDwellsBelow demo,
  whose shot tool parses only the old flags — a deliberate,
  accepted loss (no automation breaks; the demo never invoked
  GameRight and still shoots itself with its own runner). The
  package README records the trade and the obligation it
  creates: the shot flows are to be retested against the new
  WhatDwellsBelow game repo once it is complete enough to
  drive, since the demo can no longer serve as the validation
  target.

- GameRight reorganization, step 5 (PR 2): the Godot toolset splits
  out into `packages/gameright-godot` (dist `gameright-godot`, import
  `gameright.godot`), and the godot-qa kit folds into it. The new
  package carries the prove group's Godot half — script-cap, the
  runtime gates (gd-load / import / smoke / warnscan / build), and
  the godot-qa bridges (dupes / unused) — the look group's Godot
  third (scenes / facade / scripts, with the `gd_funcs` parser), and
  the lint writers (inside this package, since a split's post-write
  verification runs the gates' gd-load). The root distribution's
  residual `look-godot` / `prove-godot` entry points retire; the
  package registers the same three provider names through its own
  entry points and joins the root distribution's dependencies.
  `packages/godot-qa` and its pyproject cease to exist: the kit
  rides inside gameright-godot as the top-level `godot_qa` import
  package (Vira's fold ruling — modules byte-identical, its tests
  and README folded into the package's, the `godot-qa` console
  script kept), and the prove bridges reach it lazily as before.
  Godot binary discovery is consolidated: the gates', ship's, and
  shot's three diverged resolvers (ship's and shot's had no
  pinned-install fallback; shot's had no existence check) are
  retired into gameright-core's one deps-driven finder
  (`gameright.core.deps.find_program`, over deps.toml's [godot]
  entry), so what `prove deps` reports is what the tools run.
  Verified definition-for-definition: the registry is 70 commands
  before and after, with the only diffs the fifteen moved commands'
  handler paths (`wdbtools.gates/prove/look/lint` →
  `gameright.godot.*`); `prove contracts` passes and the generated
  surfaces are byte-unchanged (they never embedded handler paths).
  Partial installs verified both ways: core-only yields core's two
  commands, and the root without gameright-godot loses exactly the
  Godot commands while the prove umbrella's Godot selections degrade
  to their plain-words INFO. Behaviour-identical reorganization;
  nothing about what any command does changes — except that `ship
  export` and `shot capture` now find a Godot that lives only as
  the pinned home install, which their old resolvers missed.

- GameRight reorganization, step 5 (first PR): `gameright ship hash`
  is retired — a pure deletion. The command hard-coded the frozen
  demo's file set (its export inputs, its scripts/scenes/assets
  layout): it was the one game-specific residue in the toolset, a port
  with no consumer in either game repo. The demo already carries the
  original implementation (`tools/lib/release/pages_game_hash.py`,
  driven by its own Pages pipeline), so nothing lands in the demo —
  its existing copy is simply the only home again, and because the two
  implementations were identical, no hash value changes anywhere. The
  command, its registry definition, its tests, and its generated
  catalog/MCP entries are removed; the surface drops 71 → 70 commands,
  and the rest of the ship group (mips, export, postexport, notes) is
  unchanged.

- Step 7 of the GameRight reorganization: the metapackage, the CI
  independence matrix, and PyPI-readiness (readiness only — nothing is
  published; publication stays Vira's later call).

  The root `gameright` distribution is now a true metapackage: its
  dependencies are exact `==` pins on all eight toolset distributions
  at the unified version, so `pip install gameright` reproduces one
  tested combination and matched versions are the supported
  configuration for partial installs. The pins are part of the version
  line — the changelog stamper rewrites them at release time alongside
  every version file, and the lockstep check now folds them in, so a
  stale pin fails a test instead of drifting. A root test also asserts
  every pinned name is a real `packages/*/` distribution and every
  distribution in the tree is pinned.

  There is a LICENSE at last: the MIT text at the repo root, copied
  into every package tree, and every distribution declares it the
  PEP 639 way (`license = "MIT"` SPDX string plus `license-files`,
  setuptools floor raised to >=77) so the license text actually ships
  inside every sdist and wheel. Every pyproject also gains the author
  and project URLs PyPI renders.

  CI gains the legs that prove the pick-and-choose promise: a matrix
  generated from `packages/*/` (never hand-listed) installs each
  package alone into a clean venv from the built wheelhouse and runs
  its own suite, and a wheelhouse job installs the metapackage from
  the built wheels with no index for the GameRight distributions and
  smokes the full 70-command registry plus one command per group. A
  build job now builds every distribution as sdist + wheel and runs
  `twine check` over the results. Making the legs real surfaced what
  they exist to surface: gameright-media's Pillow need — previously a
  lazy import and a prose note — is now a declared dependency (its
  own suite exercises it), and a handful of tests in core's and
  prove's suites that assert against the whole federated surface now
  skip in a single-package install and run in the full-install job,
  where they belong.

- Fixes a crash in `gameright shot textsize` (found by the new
  WhatDwellsBelow game's shot-protocol retest): a `cover` key in
  a game's tools/data/text-size.json that lacks the "/" of the
  "flow/state" form died with an uncaught ValueError traceback
  from textsize_covers. The textsize command now validates the
  cover keys when the config loads and refuses in plain words —
  "Bad cover in tools/data/text-size.json: cover key 'X' is not
  "flow/state": cover entries are "flow/state": share — ..."
  (INFO, found=0, the command's established can't-proceed
  shape) — before any capture or measuring happens. Keys with
  an empty flow or state part are refused the same way.
  Regression tests cover the helper and the CLI dispatch, bad
  and well-formed.

- Hardens `gameright shot textsize` against the remaining
  malformed-input shapes of the class the cover-key fix began
  (found by the hub's downtime audit of GameRight): a config
  missing "viewports" or "min_css", a viewport spec with the
  wrong number of elements, and a config that is valid JSON but
  not an object all died with uncaught KeyError / IndexError /
  AttributeError tracebacks, and so did two run-folder shapes —
  a texts dump whose filename has no "-" and a texts row with
  no "text" field. The command now validates the config's shape
  when it loads (an object carrying a "viewports" object of
  [width, height, dpr] specs and a numeric "min_css") and refuses
  in plain words — "Bad config in tools/data/text-size.json: ..."
  (INFO, found=0, the command's established can't-proceed
  shape) — before any capture or measuring happens; a non-object
  config is refused the same way. In a run folder, a texts dump
  that is not named NN-<state> is skipped like an unreadable one,
  and a row without "text" is reported with an empty string
  instead of crashing the summary. The happy path is unchanged.
  Regression tests cover each variant at the helper level and
  through the CLI dispatch.

- Adds the token-efficiency benchmark suite under benchmarks/ —
  repo tooling, not shipped in the packages. The suite tests
  GameRight's headline claim (an agent with the harness spends fewer
  tokens than the same agent with plain shell/grep/file tools) on a
  real codebase: GDQuest's Godot Open RPG, cloned by the runner at a
  pinned commit (fetch-don't-vendor), with one job — add a Guard
  combat action for Baloo — run under three arms: WITHOUT (pristine
  clone), WITH-SIMPLE and WITH-FULL (the clone after that tier's
  measured adoption). The setup phase is a first-class measured cost:
  a setup agent per tier receives exactly the canonical "Try it in
  your game!" prompt published with the adoption guide, verbatim,
  and its session tokens are recorded with the prompt's SHA-256 for
  provenance; the summary reports per tier the setup cost, per-job
  cost, savings vs WITHOUT, and a break-even repetitions estimate
  with its assumptions stated. Token counts come from Muse's
  per-agent usage records (agent.agent_message_token_usage summed by
  agent_id; headline is input + output, split reported). The job's
  success check is mechanical and calibrated: a headless behavioural
  driver over the game's own Battler seams (15 assertions) plus a
  boot-error baseline and the changelog-entry assertion — it fails
  on the pristine tree, passes on a hand-built solution, and fails
  on a mutant whose Guard never expires. The job runs a two-prompt
  matrix — a direct anti-drift wording and a loose, casual wording of
  the same job, both fixed and hash-recorded per result row and
  judged by the same check — so the results show whether the
  harness's advantage holds under loose prompting; drift is recorded
  per run as an observation, never a score. Environment control is
  specified per arm and verified before every run (WITHOUT: neither
  the CLI nor the GameRight MCP surface present; with arms: PyPI CLI
  plus the MCP surface verified connected — a run on a silently-dead
  MCP surface is invalid and re-run, not recorded), with the verified
  state recorded in each row and enforced by the recorder. The results record starts
  empty by design: setup trials wait for the 0.1.1 publish carrying
  the canonical prompt, since the measured setup is that published
  prompt. The protocol names its confounds plainly, including that
  one repo plus one job is an anecdote generator.

- The changelog release stamper is discovery-based: instead of a
  hard-coded list of three version files, assemble now finds every
  version file in the tree — the root and `packages/*/` pyprojects
  with a static version, and every `__init__.py` under a `src/` tree
  that assigns `__version__` — and stamps them all. The old list
  silently missed gameright-core's own pyproject, godot-qa's
  pyproject and `__version__`, and imglib's pyproject, so the next
  release would have desynced the unified version line. A lockstep
  test in core's suite now asserts every discovered version file in
  the checkout agrees, so a future desync fails a test instead of
  drifting silently; the core package test that pinned the literal
  `version = "0.1.0"` derives the expected version from the root
  pyproject instead.

## [0.1.0] - 2026-12-07

- The repo is renamed: WhatDwellsBelow-tools becomes **GameRight** (the
  old name redirects to the new one). The README and conventions are
  reframed to say what the collection is — an organic, need-driven set
  of tools for agentic game development, grown tool by tool as needs
  arose and expected to keep expanding — and to lay out the direction
  now underway: pick-and-choose subpackages split into generic and
  Godot-specific tooling. The split itself, the `gameright-*` package
  names, and the CLI's rename to `gameright` / `gr` are later steps of
  the reorganization; no command, package, or module is renamed in this
  step, and the `wdb` CLI works exactly as before.

  The version line restarts at **0.1.0** under one unified line: the
  repo and its packages (`imglib`, `godot-qa` — already at 0.1.0) share
  a single version from here, no longer tracked separately. This
  release assembles every pending entry into the restart, so the work
  recorded below (the godot-qa kit, the imglib command surface, the
  lint writers, the media compose layer, shot batch 2, the bump policy,
  and the Tesseract dependency declaration) ships as GameRight 0.1.0;
  the 0.2.0 and original 0.1.0 sections further down the changelog are
  the former lineage's record, kept as history.

  The changelog mechanics gain the one adaptation a restart needs,
  declared here rather than worked around silently: an entry may carry
  a `reset: M.m.p` header making its release take exactly that version
  (this entry is the first use), and the derivation base is now the
  newest version heading in CHANGELOG.md — the reviewed, ordered
  record of releases — instead of the largest `v*` tag, which after a
  restart still names the superseded lineage. The release check
  recognizes a restart whose declaring entry was created and consumed
  by the release change itself by its shape — a new top version below
  the base, which no bump can produce — and validates its consistency
  in place of a derivation. Two derivation tests were re-pinned to
  the new rule, and the restart paths are covered by new ones.

- Tesseract OCR is now a declared, required dependency in deps.toml,
  ahead of the `wdb shot ocr` port that needs it. The shot group's
  first batch deferred ocr specifically on the missing Tesseract
  binary; declaring the dep now — with the usual plain-words
  needed-by and how-to-get-it prose — means the port lands on a
  ready, checked dependency instead of another silent skip, the
  same reasoning that made the other deps required rather than
  optional. The tests workflow installs `tesseract-ocr` with the
  other apt deps, so CI's `wdb prove deps` step finds it and passes
  with the new entry. No code invokes tesseract yet: the manifest
  guard only fails on invoked-but-undeclared programs, so a
  declaration ahead of its call site needs no guard change. The
  README's Setup list and the shot group's deferred-batch notes
  (README and the shot module's docstring) now record that the
  dependency is declared and installed and the ocr port is
  unblocked.

- Adds the bump-selection policy to the changelog mechanics doc:
  patch is the default for routine work; a minor bump happens at a
  Grok Build week start, and a major bump at release milestones.

- The godot-qa kit lands as a standalone package (packages/godot-qa):
  the demo lint suite's dupes and unused checkers, extracted with
  their semantics unchanged — duplicate functions, blocks and clones
  with the allow-file gate, and the dead-code reference graph with its
  hold file and apply-ready judgment — behind a small checker registry
  the rest of the hygiene suite slots into later. The package is
  stdlib-only with zero dependencies, carries its own CLI
  (`python -m godot_qa`, or the `godot-qa` console script) and its own
  test suite, and was validated against a clean clone of the frozen
  demo: dupes and unused agree with the demo's own tools exactly,
  counts and rows alike. The writer half of the demo tools (apply,
  docfix, split, move) deliberately did not come across — the kit
  checks, it does not edit.

  On the wdb side, two thin commands surface the kit: `wdb prove
  dupes` and `wdb prove unused`. They import the package lazily, so
  src/wdbtools stays stdlib-only; a checkout without the package
  installed gets a plain-words INFO result naming the install instead
  of a crash, and the package is declared as the optional `godot-qa`
  entry in deps.toml. CI installs the package and runs its suite next
  to imglib's. prove's diff-driven selection is unchanged — the two
  sweeps are heavy, whole-tree checks and stay explicit commands.

- The imglib package now has its thin `wdb` command surface: a new
  `img` group with five commands — `wdb img key` (the staged chroma
  keyer, the one the demo's sprite pipeline keyed with), `wdb img
  remap` (repaint a generated plate to exact #FF00FF, the demo's
  `media.py plate-remap`), `wdb img matte` (a keyed picture's alpha
  facts plus the plate-bleed halo check), `wdb img compare` (pixel
  diff with the library's metrics), and `wdb img info` (describe:
  size, alpha, content box, palette). PR #8 extracted the library
  with no commands over it — "a thin surface is a separate decision";
  this is that decision, taken when the remaining tools work was
  completed. The group is its own, on the media precedent: keying a
  sprite plate fits no phase group. The dependency boundary holds —
  wdbtools stays stdlib-only, the commands import imglib lazily (an
  installed package wins, otherwise this checkout's
  `packages/imglib/src`), and when the package or one of its deps is
  missing the command fails in plain words naming what is missing
  and the install command, never a traceback or a silent skip. The
  golden keytest plate runs through the real CLI in the tests,
  proving the surface reaches the real keyer.

- The lint group is new: `wdb lint split`, `wdb lint move`,
  `wdb lint requal`, and `wdb lint blanks` — the demo `lint.py`
  writer commands, the last unported piece of the demo's lint
  surface. They fit no phase group (prove verifies and never
  mutates; doc writes documents, not code), so they have a group of
  their own, on the media precedent; prove's purpose line no longer
  claims "lint". The demo's read-only lint reports (dupes, unused,
  hostify) stay slated for the later godot-qa kit.

  Demo semantics are ported faithfully — split's facade-plus-helpers
  planner (host-first instance funcs, delegates, cluster-folder
  naming), requal's code/comment/string classification and
  BAD-CALLER scan, move's single-pass reference rewrite with `.uid`
  sidecars and wrappers, blanks' protected strings and fences — with
  the write-order safeguards strengthened: every refusal now happens
  before a byte is written (move's residual scan runs on the
  in-memory post-move tree; split's requal and line-multiset checks
  run in memory), writes are staged with rollback, and a split whose
  result fails the post-write `gd-load` compile check is rolled
  back, where the demo wrote first and reported after. `--dry-run`
  runs the full check pipelines; no-op runs report `changed=0`.
  Move's run report lands in the tree's `_logs/move-cluster/`,
  readable by `wdb look summary move-cluster`. Two respellings
  follow the codemap precedent: move's `--files` is repeatable (one
  file per use) and blanks' paths are a repeatable `--path`.

- The media group's clip compose layer is ported, completing the
  demo media.py surface that stays in the tools repo. `wdb media
  clip` gains five operations on top of the batch-1 primitives:
  `punch` (ease into a box, hold, ease back out), `callout` (box or
  ring outline plus a promo chip label with staggered fades and an
  optional leader line), `montage` (crossfade-joined clips with chip
  titles and an optional end card; per-segment titles, subtitles,
  trims, seam joins and callouts when driven from a spec), `ba` (the
  before/after recipe — it finds what changed, zooms in and
  slider-wipes a small or subtle change, goes side by side for a
  strong wide one, and reports its pick), and `spec` (the JSON edit
  list: punch, callout — static or subject-tracked — hold,
  lower-third, caption, ba and export steps run in order, every path
  relative to the spec file). The promo styling lands with it:
  `wipe --style promo` and `ba --style promo` render the chip-labelled
  comparison with an eased grip divider and one sweep, and write the
  `.comparison.json` recipe sidecar beside the output. The portrait
  subject-tracking fills (`--fill track|focus|box`) now work on
  `fit`, `export`, `montage` and spec exports, cropping each segment
  to its tracked or callout region before chips and cards are drawn,
  so a native portrait export never re-crops its own annotations.

  The layer lives in three new modules mirroring the demo's own
  dependency order — media_promo (chips, cards, the eased promo wipe,
  comparison identity plates), media_track (track keyframes, chip
  placement and collision, segment joins, portrait geometry) and
  media_compose (punch, callout, montage, ba, spec) — over the
  existing media_clip primitives; `zoom` learned the demo's ease-back
  parameter, and the fx layer's change finder (`change_box`, deferred
  with `ba` in batch 1) joins the primitives to serve it. Demo SystemExit/ValueError failures surface as the registry's
  plain-words clip errors, and the one demo helper that reached into
  the game's imglib (an oversized-chip resize) is a small local
  premultiplied resize instead, so the tools repo stays
  self-contained. Fidelity was checked the batch-1 way: the demo's
  own modules and the port were run on identical synthetic clips and
  punch, callout, montage, ba, the promo wipe and portrait all came
  out byte-identical (sha256) under this machine's ffmpeg; the unit
  tests drive the real CLI against tiny generated clips and pin the
  structural facts (durations, dimensions, the ba pick, the recipe
  sidecar) plus the pure geometry and track math.

- The shot group is complete: batch 2 ports everything batch 1
  deferred. New commands: `wdb shot zoom` (regions of a shot's kept
  full-size original, several as one labeled montage), `wdb shot ocr`
  (local Tesseract reads with an ok/weak/fail rating from confidence,
  x-height, WCAG contrast and an optional expected-text match — the
  measurements are pure Python on the stdlib PNG codec, and a missing
  Tesseract fails in plain words, never a silent skip), `wdb shot
  textsize` (on-screen text sizes per screen and viewport in CSS px,
  with a CI gate mode), `wdb shot movie` (catalog movies recorded
  through Godot's movie maker and cut between their marks; the PNG
  sequence encoder it needs, `encode_seq`, joined media_clip as the
  media port left it), `wdb shot fullmap` (the game's sweep tiles
  stitched into one map with seam scores), `wdb shot review` (PNGs
  staged with a job file for an external reviewer program whose
  report verdict is the result — no reviewer configured is a plain
  failure, never an invented verdict), `wdb shot show` (picture
  sheets staged in one prove-view folder), and `wdb shot tutorial`
  (the How-to-Play manifest check and frame staging). `wdb shot gaps`
  gains the publish-manifest checks (frames present, sha256 current,
  never under assets/) and `--changed <ref>` new-state listing with
  `--advisory`. deps.toml gains an optional viewer entry for show's
  sheet opener. Not ported, by the game-specific rulings: the bake
  inputs/leak/roof/soles analyses and the perf visuals stay with the
  game repos, and movie's `--refs` comparison stays with the media
  compose batch it stands on.

## 0.2.0 — 2026-12-07

- Changelog mechanics adopted — the same scheme as the game repos:
  every change carries one entry file in `changelog/unreleased/`
  (declaring a bump and whether it ships), the version is derived from
  the latest tag plus the pending bumps, CI checks entries on PRs,
  audits pushes to main, and places the release tag on the release PR's
  merge commit. Adds the `wdb doc changelog` command (check / next /
  assemble) that validates entries, derives the next version, and
  assembles a release into CHANGELOG.md. The CHANGELOG's hand-kept
  Unreleased section is retired; its pending entry moved into the
  unreleased folder. Internal release machinery: no shipped tool's
  behavior changes, so this entry is ship: no.

- CI now installs Godot, closing the gap the deps-as-requirement
  change stated openly. The test job in the PR workflow downloads
  the pinned Godot 4.7.2 Linux release from the Godot project's
  official GitHub releases, verifies the archive against the
  release's own SHA512 checksums before unpacking it, and installs
  the binary at the pinned layout the tools discover
  (~/.local/share/godot/), with GODOT_BIN naming it explicitly for
  the steps that follow. A new step then runs `wdb prove deps`
  itself, so a missing declared dep fails the job in plain words
  instead of degrading into skipped tests. With Godot present, the
  prove gates' real-Godot tests (gd-load, import, smoke, warnscan
  against fixture projects) run in CI instead of skipping. No
  workflow in this repo caches downloads, so the archive is fetched
  fresh each run. The README's setup section and the workflow's own
  comments are corrected where they described Godot as the dep CI
  does not install; the deps-as-requirement entry stands unedited
  as the record of the gap this change closes (the changelog rules
  allow one entry per change, and it is that change's record).

- CI now installs the imglib package so its OpenCV-backed tests run
  there instead of skipping. The tests job gains a step,
  `pip install ./packages/imglib`, which resolves the package's
  dependencies (Pillow, numpy, opencv-python-headless) from the
  package's own pyproject — the pins stay in exactly one place, the
  package's metadata, and the deps.toml boundary stands: these are
  the package's deps, not wdbtools deps, and nothing is reclassified.
  A second new step runs the package's own suite
  (`packages/imglib/tests`) in CI; until now nothing ran it there at
  all. With the deps present, the bridge test in
  `tests/test_imglib_package.py` (the package's self-test, run
  standalone) executes instead of skipping, so the repo suite's last
  CI skip is gone. Verified locally in a clean venv built the way CI
  builds it — `pip install ./packages/imglib` resolved cv2 5.1.0,
  numpy 2.5.5, Pillow 13.0.0 — the package suite passes (6 tests),
  the bridge tests pass (4 tests, no skips), and the full repo suite
  passes. The README's Setup section and the bridge test's docstring
  now record that CI installs the package and runs its suite.

- `wdb look context <target> [--root <tree>]`: assemble a bounded
  context packet for an area, system, or keyword from a tree's routes,
  codemap, generated catalog, root docs, design docs, and file names.
  The slice.py packet idea as a single command: priority-ordered
  sections, per-section caps, and a ~12 KB packet cap under the
  contract's stdout budget, replacing ~152 KB of manual context
  assembly. Missing sources and unknown targets degrade to a
  plain-words INFO packet, never an error.

- External dependencies are now a declared, checked requirement of
  this repo instead of tribal knowledge. A new manifest, `deps.toml`
  at the repo root, declares every external program and Python module
  the tools need — today: Python 3.11+ and git (required by the CLI,
  `look changed`, and the changelog checks), ffmpeg and ffprobe
  (required by `wdb media clip`), Godot 4 (required by the prove
  gates, `shot capture`/`flow`, and `ship export`, found via `--godot`,
  `$GODOT_BIN`, PATH, or a pinned install under `~/.local/share/godot/`),
  plus the optional xvfb-run, fc-match, and Pillow — each entry with
  what needs it, how it is found, whether it is required, and how to
  get it. The imglib package keeps its own declared deps in its own
  pyproject; the manifest names that boundary instead of duplicating
  them.

  The new command `wdb prove deps` reads the manifest and reports
  every dep against the current machine in plain words — found, with
  version and where, or MISSING with what needs it and how to get it —
  and FAILs (exit 1) while any required dep is absent, so a badly set
  up machine says so up front instead of degrading into silent test
  skips and confusing failures. On this repo's reference VM it finds
  all 8 declared deps (ffmpeg/ffprobe 8.1.2, Godot 4.7.2 via the
  pinned install) and passes. The README's new Setup section treats
  installing the deps and passing `wdb prove deps` as required setup
  steps, and the "Adding a command" list gains a fifth step: declare
  a new command's external deps in `deps.toml` in the same change.

  Two enforcements land with it. A guard test scans `src/wdbtools`
  for literal subprocess call sites (`subprocess.run(["git", ...])`,
  `shutil.which("...")`) and fails the suite while an invoked program
  is not declared in the manifest; programs reached through a resolved
  variable (the Godot path) are not literal call sites, and the scan
  says so. And CI's test job now installs the declared deps it can —
  ffmpeg, xvfb, fontconfig via apt, Pillow via pip — before running
  the suite, so the media clip tests actually run in CI instead of
  skipping for want of ffmpeg. Godot is the one declared dep CI does
  not install: these workflows have never fetched it and this change
  does not invent a parallel mechanism, so gates/shot tests still
  skip there; that gap is stated in the workflow and here rather
  than hidden.

- The doc group's code-map family: the demo's `docs.py code-map`
  rebuilt as `wdb doc code-map <check|row|patch|sweep>`, on Vira's
  ruling that code-map and its related docs load-graph tooling belong
  in the tools system (overruling the phase-0 audit's game-repo
  classification). The format is the demo's, unchanged: a target tree's
  `design/code-map.md` table, one row per system, live files as
  backtick-ticked paths, bare basenames inheriting the last folder,
  folder ticks covering their children. `check` diffs a tree's live
  .gd files (`scripts/`, `tools/data/`) against the rows — UNMAPPED /
  MISSING / DUPLICATE with the fix named for each; `row` prints the one
  row for a script path or system name instead of reading the whole
  map; `patch` mutates one row (`--add` / `--remove` / `--rename`,
  comma-separated where the demo repeated flags, `--dry-run` writes
  nothing) with the demo's tick-placement rules and BOM/EOL-preserving
  writes through the doc group's shared docio helpers; `sweep` prints
  a per-system coverage checklist. With this, the doc group covers the
  demo's whole docs.py surface. Validated against the frozen demo:
  check reproduces the demo tool's verdict exactly (593 scripts, all
  mapped, PASS), a patch applied by both tools to scratch copies of
  the demo's map comes out byte-identical, and sweep reproduces the
  demo's results including its folder-tick wart (a folder tick is
  checked with `is_file()` and so reports missing) — kept deliberately
  and documented, not silently fixed.

- The rest of the doc group: the demo's `docs.py` rebuilt as three
  registry commands, completing the group alongside `wdb doc changelog`.
  `wdb doc patch` is the sanctioned edit route — `replace` (first
  occurrence, idempotent), `ensure-line`, `set-read-when`, `write`,
  `replace-file`, and `apply` (a JSON plan validated up front) — with
  the demo's safety invariants kept: BOM and line endings preserved on
  every write, a `.py` result that does not compile (or that displaces
  its `from __future__` import) refused before writing, `.gd` text
  normalized to tabs, empty bodies refused (no blanking), targets
  escaping `--root` or pointing into `.git` refused, and `--dry-run`
  throughout. `wdb doc task` is the task-file lifecycle over a tree's
  `design/tasks/` (list / show / new / update / done / index / check)
  with the demo's format rules enforced by `check`; `done` deletes the
  task and unblocks its dependants, and the demo's automatic bullet
  into the game repo's legacy changelog files is now an opt-in
  `--changelog <file>`. `wdb doc tunable` owns the numbers layer in
  `design/tunables*.md` (get / set / add / list / diff): `set` requires
  exactly one matching row, `add` inserts below an anchor row, and
  `diff` fails when one key carries two different Live values. Not
  ported, deliberately: the demo's `patch changelog` / `next-label`
  (superseded by `wdb doc changelog`), its GDScript function surgery,
  the tunables code side (GDScript balance defaults, slider rows,
  enemy stat ranges — the game repos' own balance formats, per the
  audit), `task compact`, the resume/command lint (game-repo wiring),
  and `docs.py code-map` (a game-repo data format). Validated against
  the frozen demo: 248 tunables rows read with no drift, `task check`
  passing on the demo's real 11-task tree, and the full write
  lifecycle (patch, tunable set/add, task new → done unblocking a
  dependant) exercised on a scratch copy of its design tree.

- imglib, the shared image library from the demo's tools, is extracted
  into this repo as a standalone package at packages/imglib — the first
  extraction of the rebuild. It is importable on its own (Pillow, numpy
  and OpenCV are its whole dependency profile; nothing in the wdb CLI
  imports it yet) and brings its own tests: the library's synthetic
  self-test, an overlay test, a subprocess standalone-import proof, and
  the golden-set keying regression ported from the demo's keytest —
  synthetic golden subjects with pinned truth mattes, checked against
  the demo's limits. Two deliberate changes from the source: overlay's
  5x7 glyph table is bundled as imglib.glyphs instead of being imported
  from a sibling tool at draw time, and error messages point at the
  package's own dependencies. The demo's scunet module did not come
  across (torch, a weights download, and a demo-layout cache path; the
  package README records why). The demo repo keeps its vendored copy,
  untouched.

- The demo's `session.py clean`, ported as automatic log pruning:
  `wdb doc prune [--root <tree>] [--max-mb N] [--apply]`. Instead of
  the demo's weekly `--new-week` wipe, pruning is by total size: when
  a tree's `_logs/` exceeds the budget (100 MB by default), the oldest
  runs are deleted first — a run is a stamped summary plus its
  same-stamp companions — until the tree fits. Each job's newest run
  is always kept, so `wdb look summary` always has something to read;
  legacy `summary.txt` files are kept too, and `index.txt` is never
  deleted, only rewritten to the rows whose summary file still
  exists. Because the command deletes, it is a dry-run report by
  default (deletion needs `--apply`), a symlinked `_logs/` is refused
  in plain words, symlinked files are never candidates, and nothing
  outside `<root>/_logs/` is ever touched. It lives in the doc group —
  the repo's writing group, home of the doc-patch library — because it
  deletes; the look group stays purely read-only (Vira's ruling,
  2026-12-07, revising the placement this port first landed with).
  The run-log layout parsing it needs is shared with `wdb look
  summary`, not duplicated. With this, session.py is fully accounted
  for: `summary` and `clean` are ported, and `dump`, `share`, `py`,
  and `scratch-server` are dropped (dump/share were already settled
  as superseded archaeology; py and scratch-server are dropped by
  Vira's 2026-12-07 decision). Validated on a copy of the demo's real
  logs (1,553,945 bytes across four jobs): a 1 MB budget freed
  546,606 bytes across 17 old runs, every newest run survived, and
  `wdb look summary` read the pruned jobs back correctly.

- The look group's find batch: the demo's `find.py` lookups rebuilt as
  eight registry commands — `wdb look xref` (text search, index-first
  with `--expand`), `look func` (one declaration), `look route`
  (routes.yaml door/job cards), `look scenes` (.tscn headers), `look
  facade` (facade + cluster helpers), `look stat` (file shape), `look
  scripts` (.gd function inventory), and `look changed` (git changes
  with sizes, `--since`, `--history`). All take `--root` like `look
  context`, are stdlib-only, and degrade to plain-words INFO results
  for missing targets. The demo's `changed --prior-week` mode is not
  carried over — the week system stays with the game repos. Validated
  against the frozen demo: a route job card is ~0.5 KB against the
  27.6 KB routes.yaml, and a full scripts inventory of 593 files /
  5,981 functions fits the stdout budget at ~1.2 KB. Still to come in
  the look group: the session-summary command (the demo's
  `session.py summary`).

- The look group's session summary, completing the group: the demo's
  `session.py summary` rebuilt as `wdb look summary <job>` — the
  sanctioned brief read of a job's last run log. It reads the demo's
  run-log layout under `--root` (`_logs/<job>/index.txt` plus one
  stamped summary file per run, legacy `summary.txt` as fallback) and
  extracts the brief: job, when, the run index, the verdict (the log's
  final RESULT line), the RESULT tally, the failure lines, and the
  tail, fitted under a hard 8 KB cap however large the raw log is.
  `--run N` picks an older run, `--index` prints only the run index,
  and a job or tree with no runs degrades to a plain-words INFO result
  with exit 0. The rest of session.py is not ported: `dump`/`share`
  are superseded archaeology, and `clean`, `py`, and `scratch-server`
  need their own call; the demo summary's slice/query modes are not
  carried over — the brief read is the command, and the full log is
  only ever read in slices. Validated against the frozen demo: the
  newest prove summary is ~2.3 KB against its 27.7 KB log, and a
  240 KB prove log summarizes to ~3 KB.

- The media group: media.py's clip + sfx halves, the two parts of the
  demo's media pipeline that stay in the tools repo (decision 13; the
  generative half is DepthDriver's). They fit none of the five phase
  groups, so a small `media` group of their own is added to the
  registry (and to CONVENTIONS.md), holding `wdb media clip` and
  `wdb media sfx`. The registry gains two small argument features the
  ports needed: float-typed args and repeatable/variadic args
  (`many`), carried through the CLI parser and both generated
  surfaces.

  `wdb media clip OP IN...` rebuilds the demo's ffmpeg wrapper:
  info, trim, join (any xfade transition), caption (one caption or
  timed --cues), sbs, export (X / GIF / portrait with the X limits
  checked), crop, zoom, fit, wipe, pip, and mark. Inputs are paths
  as given; --root places the default output folder
  (<root>/_logs/clip/) and the tools/data/movies.json that named
  --box regions read. Not ported: the compose layer (spec, montage,
  ba, punch, callout), the promo styling, and the portrait
  subject-tracking fills — their own batch; encode_seq stays with
  the shot group's movie port.

  `wdb media sfx` renders placeholder SFX wavs from a cue spec
  (tools/data/sfx-cues.json in the target tree), with --list,
  --check, --only, --prefix, and --dry-run. The synth (sine / noise /
  mix / cat graphs, mono 22.05 kHz 16-bit) is byte-identical to the
  demo's: sha256 goldens rendered by the demo's own code pin two
  graphs in the tests, and --check against the frozen demo passes
  all 21 of its committed cues.

- The prove group's second batch: the demo's `gate.py` Godot-runtime
  gates rebuilt on the same verification surface as the static checks —
  `wdb prove gd-load` (load scripts inside the real project, autoloads
  present, so a parse or compile error fails; changed + untracked vs
  `--base`, `--files`, or `--all`), `prove import` (headless editor
  import, then a static load of every live script — the import alone
  parses nothing), `prove warnscan` (run the project headless, parse
  warnings/errors/leaks into findings, `--baseline` fails on any NEW
  finding and `--save-baseline` writes the current set; environment
  artifacts never enter a baseline), and `prove build` (the one batch
  gate: import + script-cap + load-graph + gd-load, one verdict;
  `--baseline` adds warnscan). `prove prove` gains `--gates`, adding
  gd-load to its diff-driven selection when scripts change. The demo's
  two near-identical smoke systems become ONE command, `prove smoke`:
  `--mode headless` is the old bot-smokes behaviour (bot/CI), `--mode
  display` the old smokes behaviour (PC, real renderer, xvfb-run when
  no display is live); phases are selected by `--phases` or by the
  target repo's own routes.yaml `smokes:` mapping via `--door`/`--job`.
  All five take `--root` and `--godot` ($GODOT_BIN, PATH, and the pinned
  install are also found), and a tree without a project or a machine
  without Godot degrades to a plain-words INFO, never a fake PASS.
  Stacked on the prove static-checks PR. Not ported: `gate.py release`
  — its release drive is the demo's own game content, not a generic
  gate — and the lint writers; dupes/unused stay slated for the later
  standalone godot-qa kit.

- The prove group's first batch: the demo's `check.py` static checks
  rebuilt as one verification surface — `wdb prove contracts` (the
  demo's tool-cli: every registered handler resolves, the CLI parser
  carries every command, MCP names unique), `prove catalogs` (tool-docs:
  a tree's `generated/` surfaces match the registry, and `wdb ...`
  references in its docs name real commands), `prove script-cap`
  (duplicate `.gd` basenames, strays outside `scripts/`, the 10000-byte
  cap; vendored `addons/` code is not capped), `prove load-graph`
  (routes.yaml vs the design docs it routes), `prove docs-size` (the
  doc size sweep), `prove selftests` (a target repo's unittest suite
  and `--selftest` scripts; missing optional tools are SKIPs), and
  `prove prove` (diff-driven: select the checks a change set needs, run
  them, one verdict). All take `--root` like the look group and degrade
  to plain-words INFO results for trees that lack the thing being
  checked. Validated against the frozen demo: load-graph passes its
  25 doors / 88 jobs / 176 design docs, script-cap passes its 590 own
  scripts (132 vendored addon files set aside), docs-size lists 19 docs
  over the 8 KB sweep limit, and `prove prove` over the demo's freeze
  range selects script-cap + load-graph + docs-size and passes. Still
  to come in the prove group: the Godot-runtime gates (gd-load,
  smokes), the lint writers, and the dupes/unused hygiene checks (the
  audit slates those for the later standalone godot-qa kit).

- The ship group: the demo's `release.py` (web export / Pages)
  rebuilt as five `wdb ship` registry commands — `hash`, `mips`,
  `export`, `postexport`, and `notes` — all stdlib-only, taking
  `--root` like the look group. `hash` is the Pages skip hash with
  the demo's exact input set and digest. `mips` flips texture
  mipmaps on the 3D world imports (with a report-only `--check`).
  `export` runs the Web export pipeline (mips, import, export,
  postexport) and restores the tracked-file side effects afterwards.
  `postexport` stamps an export with a build id taken from the
  binary, and `notes` publishes the version/changelog JSON onto a
  site. Not ported: the week ritual (week-start / week-pin /
  ci-archive — the week system stays with the game repos), archives
  (they stay with the demo repo), release.py's changelog (superseded
  by `wdb doc changelog`), and the published code graphs. The graphs
  (the `game.html` group map, the `tools.html` route map, and their
  data bundles) are game-specific, not portable tooling (Vira's
  ruling, 2026-12-07): this repo does not generate them — each game
  repo owns its own, so the frozen demo keeps its existing pipeline
  and the new game will build its own when it needs one. That ruling
  also settles the graphs' file-level pages (`game-full.html`,
  `tools-full.html`) and the tools health bundle, which an earlier
  draft of this entry listed as a deferred batch here: they are
  game-side concerns, not future work for this repo. Validated
  against the frozen demo: the pages hash is bit-identical
  (2,655 files), notes publishes the demo's real label (1.0.0,
  8 entries), and a `mips --check` on the untouched checkout
  reports the 461 imports the export step flips transiently.

- The shot group: the demo's shots.py and bake.py check rebuilt as
  `wdb shot` evidence commands on a new stdlib PNG codec (`pngimg` —
  no Pillow). `shot capture` takes a posed-camera postcard of one
  scene and `shot flow` runs one scripted shot flow, both driving the
  game through the demo's `--wdb-shot-*` protocol (a fresh tree gets a
  Godot import pass first; a pixel run with no display is wrapped in
  xvfb-run when available); runs are logged in the demo's run-log
  layout, so `wdb look summary shots` reads them back. `shot flows`
  surveys a tree's flows without pictures. `shot diff` (pixel diff of
  two PNGs or folders, masks, ratio limit, optional heatmap PNGs),
  `shot crop` (one region, enlarged), and `shot inspect` (describe /
  blank / contrast facts; a blank image fails) are pure image work.
  `shot gaps` reports UI states with no shot flow and flow problems
  from a tree's shot-flows/states.json. `shot bake-check` verifies
  committed bake PNGs against the stamps in their light sources — the
  check the game crashes without. Not in this batch, by name: movie,
  ocr, textsize, review, show, tutorial, the full-map sweep stitch,
  multi-region zoom montages, gaps --changed and publish-manifest
  checks, the bake inputs/leak/roof/soles analyses (game-side data),
  and the perf visuals (the perf batch). Validated against the frozen
  demo: a 1920x1080 camp capture (2.07 MB, band good), a smoke flow's
  asserts passing headless, gaps clean over 32 states / 49 flows, the
  hub bake stamp matching — and the demo's ground_wear bake correctly
  reported stale (its hash, computed identically under Pillow, does
  not match its stamp).

## 0.1.0 — 2026-12-07

Foundation scaffold:

- `wdb` CLI skeleton with the five phase groups (look / prove / shot /
  ship / doc) and a built-in `about` command in each, proving dispatch.
- The command registry: every command is defined once (name, group, help,
  args, handler path); the CLI parser is built from it.
- Generators that render the MCP tool list (`generated/mcp_tools.json`)
  and the command catalog (`generated/catalog.md`) from the registry,
  plus a `--check` mode that fails if either is stale.
- The tool-contract kit (`wdbtools.contract`): RESULT-line emission,
  hard stdout budgets (lines and bytes) with overflow to a log file,
  and the exit-code conventions (0 ok / 1 findings / 2 usage).

[Unreleased]: https://github.com/ViraXVespa/GameRight/compare/v0.3.9...HEAD
[0.3.9]: https://github.com/ViraXVespa/GameRight/compare/v0.3.8...v0.3.9
[0.3.8]: https://github.com/ViraXVespa/GameRight/compare/v0.3.7...v0.3.8
[0.3.7]: https://github.com/ViraXVespa/GameRight/compare/v0.3.6...v0.3.7
[0.3.6]: https://github.com/ViraXVespa/GameRight/compare/v0.3.5...v0.3.6
[0.3.5]: https://github.com/ViraXVespa/GameRight/compare/v0.3.4...v0.3.5
[0.3.4]: https://github.com/ViraXVespa/GameRight/compare/v0.3.3...v0.3.4
[0.3.3]: https://github.com/ViraXVespa/GameRight/compare/v0.3.2...v0.3.3
[0.3.2]: https://github.com/ViraXVespa/GameRight/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/ViraXVespa/GameRight/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/ViraXVespa/GameRight/compare/v0.2.5...v0.3.0
[0.2.5]: https://github.com/ViraXVespa/GameRight/compare/v0.2.4...v0.2.5
[0.2.4]: https://github.com/ViraXVespa/GameRight/compare/v0.2.3...v0.2.4
[0.2.3]: https://github.com/ViraXVespa/GameRight/compare/v0.2.2...v0.2.3
[0.2.2]: https://github.com/ViraXVespa/GameRight/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/ViraXVespa/GameRight/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/ViraXVespa/GameRight/compare/v0.1.6...v0.2.0
[0.1.6]: https://github.com/ViraXVespa/GameRight/compare/v0.1.5...v0.1.6
[0.1.5]: https://github.com/ViraXVespa/GameRight/compare/v0.1.4...v0.1.5
[0.1.4]: https://github.com/ViraXVespa/GameRight/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/ViraXVespa/GameRight/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/ViraXVespa/GameRight/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/ViraXVespa/GameRight/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/ViraXVespa/GameRight/releases/tag/v0.1.0
