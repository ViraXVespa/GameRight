# Census — everything that touches the db and the signaling system

Status: current plan
Read when: signal — The touchers census: every toucher of the db and the signaling system, its design standing, and the three verdicts (the Author's census, 2026-12-30)

Census date: 2026-12-30. Charge: the Author, main chat 2026-12-30 13:26 CST —
"We need a complete inventory of everything that touches the db or signaling
system in any way so we can actually know what pieces are missing, unnecessary,
or inefficient... And so you can actually map everything out for the signal
page."

Form: run-a-census (packaged skill v2) — the class is defined from the records
that govern it, every member enumerated and counted, each read against the
operation it governs, absences proved by an instrument that can see the ground,
the unseeable stated as uncovered ground (§8).

**Class definition.** A toucher is any standing thing — db object, deployment
unit or runner, serve route, code module, runtime hook, surface process, or
handed invocation — that reads, writes, derives, routes, consumes, or carries
state for the PostgreSQL database `gameright_signal` (the domain layer) or the
signaling system built on it (the serve, the consumers, the Monitor, the page,
the wake fabric). Membership is read off the standing estate: the live db
catalog, the installer's declared unit set, the serve's handler code, the
repos' source trees, `~/hooks/`, and the surfaces' standing material — never
off the design docs. The design corpus is the comparison column (§7), read at
its face in `design/` of the GameRight checkout (64 `signal-*.md` pieces plus
`signal.md`).

**Population size, by category** (each section counts its own members):

| Category | Count |
|---|---|
| Db objects | 2 schemas · 58 base tables · 43 layer views · ~100 trigger rows · 15 functions · 5 NOTIFY channels |
| Deployment units | 15 declared services + 2 timer-driven services · 20 deployment-local runner/tool scripts |
| Serve routes | 19 paths (16 answering, 2 answering 410 by design, 1 answering live with its handler unlocated — §8) |
| Code modules (gameright-signal) | 386 files; the touching families counted per family in §4 |
| Code in other packages | gameright-core statuspacket (2 files) · gameright-doc design-db route (its command family) |
| Runtime hooks touching a signal surface | 7 of 20 definitions (6 journal-family + boot-recovery) |
| Surfaces and handed invocations | 8 named touchers (§6) |

Design-standing terms, used in every section: **D+S** = in the design and
standing · **S¬D** = standing but not in the design (the corpus is silent, or
carries only a superseded form) · **D¬S** = in the design but not standing.

---

## §1 The db itself (live catalog read, 2026-12-30, read-only session)

Schemas: `public` (the domain layer) and `design` (the design database,
GR #2750 — a tenant of the same server, never the layer's tables).

### 1a. Base tables — public (55)

Grouped by write family; every table named. Writers/readers are the code
families of §4–§5, named here by their standing short names: **DW** =
DomainWriter (domainwrite), **ING** = domainingress, **CONS** = the consumers
(domainconsume), **SERVE** = the serve's write handlers, **MON** = the Monitor
cycle, **CMD** = the `gameright signal` command family, **UPD** = the
deployment updater / adopt-schema.

| Tables | Writers | Readers |
|---|---|---|
| repositories, issues, issue_labels, pull_requests, pull_request_files, pushes | ING (GitHub webhook + catch-up writes via DW), CONS reconcile legs | standing views (§1c), SERVE /state, CMD |
| workers, work_records, assignments, assignment_shadow (+ their `_history` twins), chains, chain_legs, chain_joints (+ `_history` twins) | DW (emit/dispatch/close paths), CONS (course, refill, revival, landing) | standing views, SERVE, CMD lane/activity |
| deliveries | DW deliveries, SERVE /events + /deliveries routes, grokbotdriver (§6) | CONS disposal, SERVE /deliveries, CMD deliver |
| wake_entries | CONS conditions firing pass, DW wakes, domainwake writers | CONS disposal + conditionroute, standing_wake_entries |
| triggers, trigger_fires | CMD trigger-arm, CONS wiring | standing_triggers, CONS wiring |
| surfaces, surface_types, surface_relations, surface_enrolments, surface_observations | SERVE (declare/events/observations routes), MON enrolment pass, CMD surface-setup | standing_surface_* views, SERVE /state |
| worktree_queue | DW worktree paths, CONS pool/course | standing_worktree_entries, CMD queue/worktrees |
| resource_queue, desk_queue | DW resources/deskqueue, CONS sweep | standing_resource_entries, standing_queue_lanes |
| owner_notes | SERVE /intake/notes, page panel via SERVE | CONS ownernotes (homing) |
| flag_stops | emit flag-stopped path (DW) | standing_flag_stops, standing_open_flag_stops, CONS revival |
| host_samples | host-samples unit (deployment runner) | CMD host-load, standing reads |
| samples | SERVE /state (note_sample) | domainread series read |
| serve_access | SERVE (every request) | standing reads, GR #2760's record |
| private_marks, presentation_privacy_marks | CMD emit --private, SERVE marks | SERVE /state projection |
| sanitized_texts, repo_documents, routing_measures, triage_mistakes, regression_records, reconciler_corrections, verification_assignments, verification_sweeps, issue_verifications, deployment_cycle_standings, read_layer_standings, schema_standings, presentation_refreshes, relay_entries | DW/CONS/MON per family (verification crank + sweeps; reconciler corrections; relay writer; UPD adopt standings) | standing views per family, CMD verify/checks |

Standing: **D+S** for the population as a whole (the domain layer is the
design's flagship form, `design/signal.md` and the pieces corpus). Per-table
design silence is not claimed either way where a table's family piece carries
it; the families above are each named in at least one design piece.

### 1b. Base tables — design schema (3)

`pieces`, `facts`, `statements` — the design database (GR #2750, landed;
routes: design-note, design-cross, design-render, design-fact — the last by
GR #2852). Writers: the `gameright doc` design commands. Readers: the same
family's render/cross reads. **D+S.**

### 1c. Views — public (43 layer views + 2 extension views)

`issue_claim` plus 42 `standing_*` views: standing_board_issues,
standing_board_pull_requests, standing_chains, standing_condition_kinds,
standing_conditions, standing_conditions_window, standing_correction_kinds,
standing_corrections, standing_corrections_window, standing_current_workers,
standing_doors, standing_figures, standing_flag_stops, standing_flow_window,
standing_groupings, standing_issue_verifications, standing_issues,
standing_lane_cards, standing_open_flag_stops, standing_orders,
standing_pull_requests, standing_queue_lanes, standing_relations,
standing_relay_entries, standing_resource_entries, standing_scene_workers,
standing_state, standing_status_documents, standing_status_issues,
standing_status_pull_requests, standing_surface_activity,
standing_surface_enrolments, standing_surface_observations,
standing_triggers, standing_verification_pools, standing_wake_entries,
standing_work_records, standing_work_window, standing_worker_extent,
standing_worker_movements, standing_workers, standing_worktree_entries.
(The 2 `pg_stat_statements` views are the extension's, not the layer's —
counted here so the catalog read is whole, excluded from the layer's 43.)

Views are derivations: their writers are the domainschema view definitions
(adopted by UPD's adopt-schema) and their readers are SERVE /state's
composition (domainread panels), CMD reads, and MON. **D+S** — the ViewModel
settlement (the page's model is these derivations; GR #2776/#2872) stands
landed in this population.

### 1d. Triggers and functions

- `domainread_notify` (AFTER INSERT/UPDATE/DELETE, statement-level) on 19
  tables (the NOTIFIED_TABLES set in domainread/notify.py: repositories,
  workers, issues, issue_labels, pull_requests, assignments, resource_queue,
  worktree_queue, work_records, triggers, trigger_fires, flag_stops,
  sanitized_texts, deliveries, reconciler_corrections, relay_entries,
  wake_entries, surface_observations, pushes) — fires
  `pg_notify('gameright_presentation', <table name>)`.
- Per-table notify triggers from the schema migrations on ~26 tables firing
  the domain notify functions: `domain_delivery_notify` (deliveries),
  `domain_desk_queue_notify` (desk_queue), `domain_observed_finish_notify`
  (surface_observations), and the migrations' domain function firing
  `gameright_domain`.
- History-close triggers (`*_history_close`, BEFORE UPDATE/DELETE) on
  assignment_shadow, assignments, chain_joints, chain_legs, chains, issues,
  pull_requests, workers — backed by 8 `domainschema_close_*` functions.
- Parentage triggers (`issues_parentage`, `workers_parentage`, BEFORE
  INSERT/UPDATE) backed by `domainschema_*_level` functions.
- 15 functions total in the catalog's non-system schemas (the above plus the
  pg_stat_statements pair).

Standing: **D+S** (the writes-are-triggers form is the design's stated ingress
doctrine). One stated asymmetry: two notify generations stand side by side —
the migrations' per-table domain triggers and GR #2776-era `domainread_notify`
— both firing on overlapping table sets (deliveries carries both). Neither is
retired; the layer's consumers LISTEN on the channels, not the triggers, so
the overlap is invisible to them. Carried to §9 as an inefficiency candidate
priced from this row.

### 1e. NOTIFY channels (5)

| Channel | Fired by | LISTENed by |
|---|---|---|
| gameright_domain | domainwrite writer at commit; migrations' notify functions; domainingress author writes | domainconsume notices (WakeReread form), consumers generally |
| gameright_claims | claiming changes (claiming/changes.py) | claiming notices readers |
| gameright_wake | domainwake records (WakeListener's channel) | domainwake disposition listener, CONS |
| gameright_relay | domainrelay vocabulary | relay readers |
| gameright_presentation | domainread_notify triggers (§1d) | the serve's prepared-state refresh (domainread refresh) |

**D+S** — `design/signal-consumption-wake-and-reread.md` carries the form:
a consumer LISTENs, a notice wakes it, it re-reads current state.


---

## §2 The deployment (the declared set, read from install-boot-units.sh)

The installer's UNITS set declares **15 services**; two further services stand
timer-driven beside them (deployment-update, catchup). Two deployments carry
the set: the VM deployment (all consumers) and the laptop deployment (the
serve + the deployment updater only — verified firsthand by the desk,
2026-12-30, GR #2867's course; every consumer session reaches the laptop db
through the VM's forward). Unit → runner → what it runs:

| Unit | Runner (deployment dir) | Touches |
|---|---|---|
| signal-queue-poller | (the queue poller's runner form in the deployment tree) | reads GitHub board state → DW writes (issues/pulls) |
| signal-reconciler | (reconciler runner; state files reconciler-*.json) | CONS reconcile + conditions firing pass — writes corrections, wake_entries |
| signal-router | run-router.sh / domain_runner family | routes board events → DW |
| signal-wiring | wiring runner + trigfire.py + wiring_conditions.py | CONS wiring — reads triggers, writes trigger_fires, fires armed conditions |
| signal-course | course_runner.py → CourseConsumer | worktree_queue, workers — course takes |
| signal-refill | refill_runner.py → RefillConsumer | standing reads → DW writes (notices, derived, discharge) |
| signal-monitor | monitor_runner.py → FeedMonitorRunner + GrokMonitorRunner + DomainSurfaceSink | Surface Monitor: reads runtime records + surface stores → derivations, surface_enrolments (GR #2883's pass), conditions |
| signal-disposal | disposal_runner.py | CONS disposal — wake_entries disposition |
| signal-compose | compose_runner.py → domainconsume | CompositionConsumer — PR composition (GitHub writes; layer reads) |
| signal-landing | landing_runner.py | LandingConsumer — settled-green PR landings (GitHub writes; verification entries) |
| signal-pool | pool_runner.py → DomainPool / worktreepool | worktree_queue pool fill/reap |
| signal-revival | revival_runner.py | CONS revival — flag-revival wakes |
| signal-ownernotes | ownernotes_runner.py | CONS ownernotes — owner_notes homing to cards |
| signal-host-samples | host_samples_runner.py → hostsamples | writes host_samples |
| signal-conditionroute | conditionroute_runner.py | the condition→owner route (wake_route_condition family) |
| signal-deployment-update (timer) | deployment_updater.py | pulls landed main, reinstalls venvs, runs adopt-schema (UPD) — both deployments |
| signal-catchup (timer) | catchup_runner.py | the board catch-up: GitHub reads → DW writes; relations + landing legs (GR #2870/#2869) |

Deployment-local scripts standing beside the units (each a toucher or a
former toucher, named so the census is whole): `trigfire.py` (fires wiring
triggers by hand/tool), `catchup_runner.py`, `deployment_updater.py`,
`staffing_runner.py` + `staffing_listener.py` (the pre-domain staffing form —
**S¬D in their standing form**: the staffing consumer's journal-era shape,
superseded by the domain consumers; no unit in the declared set runs them),
`poller.py` (the retired runtime poller — **D¬S by design**: GR #2820 retired
it and struck its unit; the file stands in the tree as a record),
`domain_runner.py` (a runner importing the legacy `gameright.signal.signals`
form beside domainconsume — a legacy-form toucher standing in the tree),
`activity_ingest.py`, `wiring_export.py`, `test_subscription.py`,
`test_wiring_conditions.py` (deployment-local test scripts).
File outboxes standing beside the db in the deployment tree: `outbox.jsonl`,
`trigger-outbox.jsonl`, `wiring-outbox.jsonl`, `reconciler-outbox.jsonl`,
`runtime-outbox.jsonl`, `script-outbox.jsonl`, `emissions.jsonl`,
`compose-events.jsonl`, `landing-events.jsonl` — file-form queues beside the
layer's own tables (carried to §9).
`.pre-*` generations standing beside their successors in the same tree
(landing_runner.py ×3, deployment_updater.py ×3, catchup.json, desk-map.json,
deployment-update.json ×2, poller.py, trigfire.py, runtime_poller.py) — the
deployment tree keeps prior generations as files (carried to §9).

Standing: the 15+2 units **D+S** (`design/signal.md`, the deployment's own
SUPERVISION.md/DEPLOYMENT-UPDATE.md). The staffing pair and domain_runner's
legacy import: **S¬D**.

## §3 The serve's routes (handler code, publish/ family; live probes 2026-12-30)

The serve stands on the laptop deployment (127.0.0.1:8790), fronted by the
Tailscale Funnel (https://vincentv-laptop.tail34b98c.ts.net). Routes:

| Route | Method | Touches | Readers/writers standing |
|---|---|---|---|
| / and /page | GET | reads (the serve's own root page, page.py — itself fetches /state) | browsers |
| /state | GET | read — the composed document (domainread panels over standing views); writes a samples row per read | the published page, capture-review, desks, main |
| /wake | GET (SSE) | read — the wake stream (GR #2687's landed form, PR #2799) | the published page's wake leg |
| /feed | GET | **410 Gone** — the retired journal feed | the published page still fetches it (GR #2894); orchestrator-first-movement hook (disabled) polled it |
| /tail | GET | **410 Gone** — the retired journal tail | the six journal-family hooks still poll it (GR #2897) |
| /health | GET | read — serve health | deployment checks, GR #2142's production read |
| /pr-verdict | GET | read — prverdict over the layer + GitHub | CMD pr-verify (serve form), desks |
| /deliveries | GET | read — a desk's undelivered deliveries | desks' surfaces, grokbotdriver |
| /claims | GET | read — claims standing | surfaces under relation scope (GR #2795) |
| /events | POST | write — signed surface events → DW (emissions land here since GR #2820) | every surface's emit path |
| /observations | POST | write — surface observations → surface_observations | surfaces, Bot |
| /deliveries/ack | POST | write — delivery acknowledgement | surfaces, grokbotdriver |
| /webhooks/github | POST | write — GitHub webhooks (6 repos) → ING | GitHub |
| /auth/authorize, /auth/callback | GET | owner sign-in flow | the Author |
| /auth/device/start, /auth/device/poll | owner paths | surface enrolment device flow | surfaces at enrolment |
| /auth/session, /auth/logout | owner paths | session standing | the Author, surfaces |
| /intake/notes | owner path | write — owner notes intake → owner_notes | the Author (page panel, GR #2817) |
| /surfaces/declare | POST | write — surface declaration + relation (GR #2795) | surfaces at declaration |

Route count: 19 paths. /feed and /tail stand as designed retirements answering
410 (**D+S as retirements; their standing readers are the defect**, §9).
/wake answers 200 live (probed in this census) and its landed form stands on
GR #2687's record; its handler was not located by literal search in this
checkout's publish package — stated as an instrument limit in §8, not smoothed.

## §4 The code — gameright-signal (386 files; touching families)

Families counted from the source tree (build/ copies excluded — §8 names the
build trees standing in the checkout):

| Family | Files | How it touches |
|---|---|---|
| domainschema | 13 | write — the schema itself: tables, views, triggers, migrations, adopt-schema |
| domainwrite | 22 | write — DomainWriter: every write path fires pg_notify at commit |
| domainingress | 3 | write — GitHub ingress + the Author's ingress route |
| github_webhook, githubadapter, github_live, ghaccess, github_checks | 16 | read/write — GitHub reads and the webhook's writes |
| domainconsume | 21 | consume — board, conditions, course, discharge, disposal, landing, notices, ownernotes, reconcile (+checks), refill (+derived/draw/observed/reads), results, revival, seating, sweep, wiring |
| domainread | 25 | derive/read — the standing derivations: conditions_sql_* (11 files: the conditions census), panel_views_* (the page's bindings), panels, reads, refresh, verdict, notify |
| domainwake | 3 | route — wake records, the WAKE_CHANNEL listener, disposition |
| domainrelay | 5 | route — relay entries over gameright_relay |
| domainassign | 8 | write/read — the assignment draw |
| claiming | 3 | write/read — claims over gameright_claims |
| publish | 14 | route — the serve (domain_serve*, domain_handler_*) + page_shape |
| surfacemonitor | 4 | derive — monitor, events, digests (the Surface Monitor's local form) |
| domainmonitor.py, grokmonitor.py, domainmonitor family | 3 | derive — DomainSurfaceSink (the deployment Monitor cycle's sink) |
| grokbotdriver | 6 | route/consume — Bot's in-serve wake dispatch (GR #2758/PR #2777) |
| grokdriver | 6 | read/route — Grok CLI's driver: layer reads, NOTIFY egress |
| clouddriver.py | 1 | route — the cloud driver's form |
| surfaceadapter, runtimeadapter, surfaceauth, ownerauth, privacy | 23 | read/write — surface presentation, auth, privacy marks |
| worktreepool, domainpool.py, queue_adapter, queue_source, resourcequeue | 17 | write/consume — the worktree pool and queues |
| boardstate, boardroute, statefold, standing | 29 | derive — board state folds and standing compositions |
| router | 8 | route — the board router |
| prverdict | 4 | read — the PR verdict composition |
| capturereview, captureshoot, capturefetch, capturecards | 9 | read — capture-review: fetches /state, renders the page |
| commands | 20 | the handed CLI surface (§6) |
| definitions | 10 | the command registry's signal definitions |
| emit, flagemit, finish, staffingwake, landingwake, ciwake, successorwake | 8 | write — emission forms (emit publishes via the serve's /events since GR #2820) |
| census.py, page.py, deliveryread.py, deliveries.py | 4 | read — the layer's own census/read helpers and the serve root page (a fifth module stood in this row at the census date — the packet's dedicated status read route; it retired whole in rebuild Step 6d, GR #2992, and the packet's db read composes in domainread now) |
| domainshadow, journal, musedriver, signals-era modules | ~10 | **the retired generations standing in the tree** — domainshadow (the shadow run's form), journal (the retired journal's pair), musedriver (named on GR #2699's record as standing whole) — **S¬D as live code; they stand as records the murder course left named** |
| remaining support families (envelope, conventions, sources*, typedstore, workerset, setup, roadmapcheck, landingcheck/record/read/close, doorresolve, dependents, direction, lines, questions, sustained, heavy_adapter, gpustanding, ingressmodes, agentfeed, adapters, convert, domainconn, domainlaunch, domainorder, domainruntime, domaindispatch) | ~90 | support — connection (domainconn), dispatch, launch, and adapter forms the families above run on |

Other packages: **gameright-core** — `statuspacket/dbrecords.py` reads the
layer for the status packet (§6, main): at the census date through a
dedicated status-read route of its own (psycopg, GAMERIGHT_DOMAIN_DSN);
since rebuild Step 6d (GR #2992) through domainread's composed
read_repo_status, the DSN standing as configuration at the packet's face. **gameright-doc** — the design-db route family
(design-note/cross/render/fact) connects to the same server's design schema.

Standing: the families **D+S** in the main; the retired-generation modules
**S¬D** as noted; the page's own legs are §5's rows.

## §5 The page's legs (the published signal page)

Source: tools/showcase_gen/templates/signaling_body.txt (the generated page,
https://viraxvespa.github.io/GameRight/signaling/).

| Leg | Touches | Standing |
|---|---|---|
| STATE_URL fetch — https://…ts.net/state | read — the composed document; the page's model (GR #2776's settlement: the Monitor's derivations only) | D+S |
| JOURNAL_URL fetch — https://…ts.net/feed | read — **the retired route, answering 410**; the page's liveness derives over the fall-through and claims Live (the Author's 2026-12-30 phone read) | the fetch stands, its target retired — **GR #2894's build** |
| /wake (SSE) | read — GR #2687's wake leg, the designed liveness form | D+S (landed; the page's binding of it stands in GR #2687/#2894's terrain) |
| api.github.com fetches (issue/PR detail) | read — GitHub directly, not the layer | standing; named here because the page's whole touch set is this census's population |
| capture-review (capturereview family, §4) | read — fetches the page's assets + /state, renders at 720x1600 (the desk's acceptance instrument) | D+S |


## §6 Surfaces and handed invocations

| Toucher | How it touches | Owning card / standing |
|---|---|---|
| **muse** (this house's surfaces) | write — `signal emit` via the serve's signed /events (GR #2820); read — /state, `signal lane`, `signal activity`, `signal deliver` (deliveries write + read); enrolment via surface-setup + the serve's provisioning (GR #2464) | D+S |
| **main** (the orchestrator chat) | read — the status packet: gameright-core's statuspacket reads the layer **directly by DSN** (dbrecords.py) beside the serve's /state; pr-verify through the serve form; the packet's roadmap leg reads GitHub | the direct-DSN leg is a second read route to the same layer (§9) |
| **The desks** (GameRight, DepthDriver, WhatDwellsBelow, and the side chats) | write/read — the same emit/deliver/lane/activity command family, run from their seats against the deployment; their seats' started/finished emissions are the workers/work_records population's source | D+S |
| **Grok Bot (graphpaw)** | read/write — deliveries read + ack through the serve; the in-serve wake dispatch (grokbotdriver, PR #2777) POSTs wakes to persona webhooks; the laptop egress scripts stand retiring at GR #2758's cutover (Bot stood down on the Author's word; enrolment held) | D+S for the in-serve form; the laptop egress generation **S¬D beside it until the cutover** |
| **Grok Build** | read — its courses read the layer/board through its setup material; the laptop grok-build egress/feed/monitor scripts stand on the laptop (their db touches read from GR #2758's record — §8) | partially enumerated (§8) |
| **Grok CLI** | read/route — grokdriver: layer reads, egress woken by PostgreSQL NOTIFY on the domain channel (its design form) | D+S (CLI stands down as a dev route until ~2027-01-07, a dated absence) |
| **The Author** | read/write — the page (§5), the owner routes (sign-in, /intake/notes, the Work panel's note drop → owner_notes), her verdicts on cards | D+S |
| **GitHub** | write — webhooks into /webhooks/github for six repos; read — the catch-up/reconciler/composition consumers' gh reads are the layer's board source | D+S (the design's ingress doctrine: GitHub, the Surface Monitor, the Resource Monitor, internal writers) |
| **The Resource Monitor / host sampling** | write — host_samples via the host-samples unit | D+S (GR #2788) |

## §7 The runtime estate — hooks (GR #2903's inventory as input, read against this population)

20 definitions stand in ~/hooks/ (13 enabled, 7 disabled), 27 scripts. The
hooks that touch a signal surface — 7:

| Hook | Touches | Standing |
|---|---|---|
| staffing-wake-main / -gameright / -depthdriver / -wdb (4, enabled) | read — poll the journal tail (127.0.0.1:18790/tail) to wake desks' chats | **the dead hop**: the endpoint died 2026-12-24; 8,577 of 8,586 polls failed silent in main's log alone (the lapse Audit) — **GR #2897 re-points them** |
| wiring-fired (enabled) | read — the same journal tail; its payload's desk is main | same dead read — GR #2897, widened population |
| orchestrator-first-movement (disabled) | read — polls the retired public /feed | disposition priced on GR #2897 (re-point vs retire) |
| signal-boot-recovery (enabled) | carries — restores the deployment's units/timers/shims after a VM replacement; reports into the GameRight chat | D+S (its charter GR #951; its courses half is GR #2893 leg 2) |

The remaining 13 definitions do not touch the db or a signal surface (checked
against this population): gameright-friction-append and gameright-size-sweep
(desk tooling over files and repos; the size-sweep's declaration stands down
under GR #2868), gpu-board-list-derivation, gpu-lane-empty-watch,
grok-bot-pr-watch, library-sweep, smoke-flag-verdict, smoke-watcher-reseat
(DepthDriver surfaces), and the disabled records (dd-3055-landing-watch,
dd-3129-landing-watch, grok-bot-1977-board-watch, session8-dispatch-courier,
vira-question-prod-gate). Orphan scripts (7, no definition) stand as GR #2903's
record names them — heartbeat-checks.sh among them (the heartbeat the Author
removed 2026-12-18; its script stands).

Design standing for the whole hook leg: **S¬D** — no document in the repos
names any standing hook (main's firsthand check, 2026-12-30: zero mentions
across docs/, README, AGENTS.md). GR #2903 is the carriage build.

## §8 Unenumerated ground (stated, not smoothed)

1. **/wake's handler home.** The route answers 200 live (probed in this
   census) and GR #2687's record carries its landed form (PR #2799, SSE);
   literal search of this checkout's publish package locates no /wake handler.
   The census names the route standing and its record; the code home is
   unlocated by this census's instruments.
2. **The laptop deployment's local scripts** (grok-build egress/feed/monitor,
   grok-bot egress) — their db touches are read from GR #2758's record, not
   firsthand in this census (the laptop is a dated absence until ~2027-01-07;
   no queue act was spent on enumeration).
3. **Bot's local store on the laptop** — whether the observed path stands
   readable for Bot is GR #2709's open design question (its observation note);
   the census enumerates Bot's serve-side touches (§6) only.
4. **Other checkouts** — ~/workspace/GameRight-566 and the clones/ tree stand
   on this VM; any local tooling in them touching the layer is unenumerated.
   The coupled DepthDriver checkout (DD #2112) touches the layer only through
   the gameright CLI family (§6, the desks' row); no direct DSN or emit code
   stands in DepthDriver's or WhatDwellsBelow's trees by the patterns searched
   (GAMERIGHT_DOMAIN_DSN, signal emit) — an absence proved only for those
   patterns.
5. **The design schema's rows** — the census read its schema (3 tables), not
   its statement population.
6. **Per-table design silence** — §1a attributes design standing by family;
   a table-by-table design-piece census is a deeper act than this charge's
   (the corpus's signal pieces name families, not every table).

## §9 The three verdicts (a separate, named section — priced from the rows above)

### Missing (designed, not standing)

1. **The wake hop's re-pointed form** — designed by the lapse Audit's Break 2
   and charged as GR #2897; not yet standing. Rows: §3 (/tail 410), §7 (the
   six hooks polling it). Until it lands, every routed wake's last hop is a
   dead read — the system's largest standing absence.
2. **The recovery's courses half** — designed on GR #2893 leg (2) (the
   recovery acting on dead courses through the chain's own routes, in its
   act); the installer charter still ends at units, timers, shims. Rows: §2,
   §7 (signal-boot-recovery).
3. **The hook estate's repo carriage** — the Author's ruling (2026-12-30
   13:15 CST) and GR #2903's build; the estate stands VM-local only today.
   Rows: §7 whole.
4. **The Bot cutover's in-serve form, live** — PR #2777 landed the in-serve
   wake dispatch; the cutover's standing acts (persona registration, the
   laptop relay's stand-down) wait on the Author standing Bot back up and
   the enrolment hold. Rows: §6 (Grok Bot).
5. **The page's liveness over the standing wake form** — the designed form
   (GR #2687's /wake + /state) stands in the serve; the published page's feed
   leg still reads the retired route. GR #2894's build. Rows: §3, §5.

### Unnecessary (standing, no design ground)

1. **The six hooks' journal reads themselves** — polling a route retired by
   design (410 since the journal scrub, GR #2796), failing silent: standing
   acts with no design ground and no reader of their failure. GR #2897
   dispositions the population (re-point or retire, per hook). Rows: §7.
2. **The retired generations standing as live code in gameright-signal** —
   domainshadow, the journal pair, musedriver: named on the murder course's
   records as standing whole (GR #2699's correction), carrying no design
   ground as live modules. Rows: §4.
3. **The deployment-local legacy forms** — staffing_runner.py +
   staffing_listener.py (the pre-domain staffing shape; no unit runs them)
   and poller.py (retired by GR #2820, its unit struck; the file stands).
   Rows: §2.
4. **Bot's laptop egress generation beside the in-serve form** — two
   generations of one system standing in parallel until GR #2758's cutover
   stands the relay down. Rows: §6.

### Inefficient (standing and designed, in a wasteful form)

1. **A poll where a trigger stands** — the staffing hooks' 60-second poll of
   an HTTP tail is the wake fabric's last hop while the layer's own form is
   NOTIFY (gameright_wake stands LISTENed inside the deployment; the hop to a
   chat is the one leg with no trigger form). Priced as the class's shape,
   cured by GR #2897's re-point to the layer's wake read. Rows: §1e, §7.
2. **File outboxes beside the layer** — eight .jsonl outboxes in the
   deployment tree (outbox, trigger-outbox, wiring-outbox, reconciler-outbox,
   runtime-outbox, script-outbox, emissions, compose/landing events) stand
   beside the db's own tables for the same facts — a duplicate route class:
   each file queue is a second standing for a fact the layer carries, priced
   per file in its owner's next course, not cured here. Rows: §2.
3. **`.pre-*` generations in the deployment tree** — at least ten prior
   generations standing beside their successors: substrate preservation in
   file form; the tree's readers must know which file is live. Rows: §2.
4. **Two notify generations on overlapping tables** — the migrations'
   per-table domain triggers and domainread_notify both fire on deliveries
   and 18 sibling tables; consumers LISTEN on channels, so the duplication
   is invisible and unpaid-for until a reader prices it. Rows: §1d.
5. **A hand act where a derivation stands** — the consumers' pass-long
   transactions (refill, disposal priced; GR #2867's widened ground: any
   consumer holding one transaction across a pass) tax every view adoption;
   and the status packet's refresh act (the desk's pull + reinstall before
   every packet) stands as a hand act in main's own read path — GR #2830
   prices its one-command form. Rows: §2, §6.
6. **A duplicate read route** — main's status packet reads the layer directly
   by DSN (gameright-core statuspacket/dbrecords.py) beside the serve's
   /state composition of the same facts: two read routes to one layer, each
   maintained. Rows: §4, §6.
7. **The page's fall-through liveness** — the page fetches a 410 route and
   derives Live over the fall-through: a standing read whose cost is the
   Author's trust in the page, priced on GR #2894. Rows: §5.

## §10 The page leg — what this inventory gives the page family

This inventory is the map base for GR #2020's envisioned-vs-standing
comparison and for the page family's remaining courses:

- **GR #2891** (enrolments/activity undrawn; the counts disagreement): the
  supply side stands whole in the rows — standing_surface_enrolments and
  standing_surface_activity (§1c) are bound into the /state composition
  (GR #2872), and the counts disagreement's two sides are both named rows:
  the served document's worker rows (standing_workers / standing_scene_workers)
  against standing_worker_extent (§1c) — the extents-vs-rows ground the course
  prices. The Agents tile's failure is page code (§5's template), not a
  supply gap: this census leaves it open as a page-leg defect, correctly
  homed in #2891.
- **GR #2892** (the Live pill over a retired poller): the population stands
  named — triggers + trigger_fires (§1a), standing_triggers (§1c), and the
  retired rows' species (§2's poller row, §7's dead reads). The row-level
  disposition is #2892's course; its population is no longer re-derived.
- **The closing verification** (GR #2687's capture clause + the wake charge's
  two reads): the page's whole touch set stands in §5 (four legs: /state,
  /feed, /wake, GitHub API) and the serve's whole route table in §3 — the
  verification reads the rendered page against exactly these rows.
- **GR #2894** is §5's JOURNAL_URL row and §9's Missing 5 / Inefficient 7.

Census closed: population 58 base tables, 43 layer views, ~100 trigger rows,
15 functions, 5 channels; 17 deployment units + 20 local scripts; 19 serve
routes; 386 gameright-signal files in the families counted; 7 signal-touching
hooks of 20; 8 surface touchers. Unenumerated ground: §8, six items, stated.
