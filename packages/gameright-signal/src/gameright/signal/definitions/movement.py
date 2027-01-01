from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry, stand_down, value
from .standup import _cmd


def _register_2(registry: Registry) -> None:
    registry.register(_cmd(
        "emit",
        "The dispatch/finish wrapper: build one worker emission record, derive its event in the act, and publish it through the serve's signed /events route under the emitting surface's credential (GR #2820) — no file and no poller in the path; the act reports the serve's answer or fails in plain words having written nothing.",
        "emit_cmd",
        args=(
            Arg("kind", kind="positional", help="started | finished | flag-stopped | flag-cleared — the wrapper act being reported."),
            Arg("worker", help="The worker's id."),
            Arg("issue", help="The work's anchor, e.g. GameRight#951 (carried as the record's issue_ref)."),
            Arg("desk", help="The emitting desk's board name (the envelope's sub_contact)."),
            Arg("line", help="The worker's own viewer line: plain language, at most 15 words, required — refused without one, never trimmed."),
            Arg("label", help="The worker's work label, its own words for the work in its hands (started only)."),
            Arg("phase", help="The worker's GUIP phase, stated by the worker itself: gather | understand | implement | prove (issue #1079)."),
            Arg("door", help="The worker's door: a door of the carried map (design/routes.yaml) — the door the work's address resolves to — stated as the door's name or as the door.job address the work was dispatched under; the wrapper resolves it against the standing tree's map and carries the door alone (issues #1157, #1229)."),
            Arg("assignment", help="The worker's declared assignment (started only, GR #3026): the steps the worker is supposed to be doing, stated by the assigning side — the protocol's letters A (Audit) C (Census) G (Gather) U (Understand) I (Implement) P (Prove) D (Document), each at most once, in that canonical order (e.g. UIP, GUIPD). It stands on the worker's record beside its current item; a malformed set is refused, never repaired."),
            Arg("assignment-routing", help="The routing the assignment was made by naming one (started only, GR #3026): stated beside --assignment where the assigner assigned by a routing's name, as the assignment's stated provenance; the record carries it as stated and no reader expands it into the set."),
            Arg("parent", help="The worker that spawned this one, where the record knows it."),
            Arg("readonly", kind="flag", help="The worker's read-only standing (started only): a read/measure/report-only worker, excluded from the pool-staffing comparison's counted set (issue #1453)."),
            Arg("agent-id", help="The seat's agent id (started only, issue #2793): the runtime's own id for the seat, the id the Surface Monitor's legs key on — stated so the layer's records join the two names the paths key differently."),
            Arg("private", kind="flag", help="The dispatch's private mark (started only, issue #2793): the session does not stand in the layer at all — no worker row, no movement, no count in any figure or extent. The mark is recorded in the layer under every name the record states and honored at every ingestion path from the moment it stands; it is never inferred from content and never reaches back over rows already standing."),
            Arg("proof", help="The finish's proof reference (finished only)."),
            Arg("species", help="The flag's species (flag-stopped only, issue #1693): review-checkpoint | approval — the kind of stop the flag made, never the notice's text or the flagged content."),
            Arg("act-blocked", help="The act the flag blocked, in plain words (flag-stopped only): the read, the push, the install it stopped."),
            Arg("tree", help="The tree the stopped seat stood in (flag-stopped only)."),
            Arg("clearance", help="The clearance's form (flag-cleared only, issue #1693): re-seat | review-pass."),
            Arg("owner-word", help="The record that the owner's word was given (flag-cleared only, issue #2277): given — where the stop's species is approval, the clearance records it; her word is the authority the clearance answers to, not a form beside the others."),
            Arg("started-at", type="float", help="The start's epoch moment (finished: the start it closes; default: now)."),
            Arg("finished-at", type="float", help="The finish's epoch moment (finished only; default: now)."),
            Arg("file", help="Retired (GR #2820): the emissions file route — an emission publishes through the serve's signed route in the act, and a named --file is refused in plain words as the retired route's signpost."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, the dispatch's course tree stands on its declared database."),
            Arg("serve-url", help="The serve the emission publishes to (default: the surface configuration's serve_url)."),
            Arg("surface", help="The surface whose credential signs the emission (default: the configuration the surface store resolves)."),
            Arg("course", help="The dispatch's course (started only, issue #2246): the course's tree stands ready in the act — a prepared tree taken from the worktree pool and bound to the course in its slot (branch seat/<course>; the take names the slot, the seat's storage home), or born at the dispatch where the pool stands empty — and the queue row records the take. A dispatch that names no course derives it from the worker id's course form (issue #2790); an id carrying no course form emits exactly as before."),
            Arg("role", help="The course's declared role (started with --course, issue #2361 slice 3): the role the job's first phase runs under, as the course's configuration declares it — the binding records it on the queue row, and the take cuts the tree's protocol and skill set to exactly what the role requires (the tree's design/routes.yaml worktree_roles table, assembled in the tree's protocol-cut dir; the corpus itself untouched). The phases that follow declare theirs at their boundary exits (worktrees exit --role). A role the corpus does not declare, or a set naming a file the tree does not carry, refuses the dispatch. A dispatch that names no role takes its tree uncut, as before."),
            Arg("merge-beneath", kind="flag", help="The merge-beneath flag (started with --course, issue #2361 slice 5): the binding records it on the queue row, and while it stands the queue's cycle pulls origin/main into the job's tree when a main merge lands beneath the job — a clean pull stands as a merge in the tree with the pulled head recorded on the row and the write's NOTIFY fired; a conflicting pull is aborted whole, the tree as it stood, with the conflicted paths recorded on the row and named by the worktrees list read until the worker's own resolving merge clears them; a pull git refuses for another cause defers to the next cycle. A dispatch that does not declare the flag is never pulled."),
            Arg("routing", help="The course's declared routing (started with --course, issue #2361 slice 6): the phase-to-worker grouping the job runs under, as the course's configuration declares it — a routing named in the tree's design/routes.yaml worktree_routings table, its workers in order, each under the role it runs under and carrying the steps named for it. The binding records it on the queue row, and the take's role is the routing's first worker's role (a --role stated beside it that names a different first worker refuses the dispatch). The routing is verified whole before the binding stands: declared in the tree's corpus, every worker carrying steps, every worker's role's cut set verified whole. While it stands, the queue's prep turn derives each phase's worker from it — a phase boundary stands wherever the routing puts a worker's edge — and the course's token cost, stated at its completion (worktrees measure), accumulates on the routing measure's record under its name. A dispatch that names no routing walks its course as its exits declare, as before."),
            Arg("repo", help="The repo the course serves (started with --course; default: the repo the issue ref carries)."),
            Arg("workspace", help="The workspace root the course's tree is pooled from (started with --course; default: the home workspace). Name it where the dispatch runs away from the standing root — a root that does not stand refuses the dispatch in plain words, and nothing is emitted."),
            Arg("root", help="The tree whose carried map (design/routes.yaml) the stated door resolves against (default: the nearest tree carrying the map over the working directory)."),
        ), access="write", posture=stand_down(
        "The signal emit surface", "its signed publish to the serve's /events route"
    ),
    ))
    registry.register(_cmd(
        "adapter",
        "One cycle of a surface's Surface Adapter process (issue #1723): poll the surface's input through its drivers, and print the notices its realization derives from the cycle's own events.",
        "adapter_cmd",
        args=(
            Arg("surface", default="muse", help="The surface whose Adapter runs (default muse). A surface is added by registering its drivers, never by forking the app."),
            Arg("root", help="The surface's input root (the driver's default if unnamed; for Muse, the agents root)."),
            Arg("state", help="Cursor state file, kept across cycles and restarts."),
        ), access="write", posture=stand_down(
        "The signal adapter surface", "its cursor-state writes"
    ),
    ))
    registry.register(_cmd(
        "worktrees",
        "The worktree assignment pool's fill (issues #1731, #1958): prepared worktrees standing in the domain layer's worktree_queue for the assignment draw to take — prepare a repo's slots to their configured arrangement (the slot form, issue #2361: a standing dir per seat, holding its tree, its install, and its scratch, the scratch cleaned in place by the fill's acts), release a taken tree by the reset act, run one cycle (reap the takes whose Job stands finished, stand the pool back up, and take the queue's prep turn for the taken rows standing at a phase boundary), move a taken row's phase flags (the phase choreography, issue #2361: enter stands a worker in the tree, advance increments its job_phase within its phase, exit clears in_use and ready and increments job_phase at the boundary — each change firing the item's NOTIFY on the domain channel), or list the queue's standing rows, never git's registry. The protocol cutting (issue #2361, slice 3): a taken row carries its declared role, and the cycle's prep turn cuts the tree's protocol and skill set to exactly what the role requires before ready stands again — the set the tree's corpus declares (design/routes.yaml's worktree_roles), assembled in the tree's protocol-cut dir, the corpus itself untouched; a role the corpus does not declare refuses that row's prep, named on the cycle's line. The merge-beneath flag (issue #2361, slice 5): a taken row may carry the flag its dispatch declared, and the cycle's pull turn — between the fill and the prep turn, on the fill's fresh refs — pulls origin/main into the flagged job's tree where main has moved beneath it, recording the pulled head on the row; a conflicting pull is aborted whole and its account stands on the row, named by the list read; a refused pull defers, named on the cycle's line. An unflagged row is never pulled. The routing variable (issue #2361, slice 6): a taken row may carry the routing its dispatch declared (the tree's design/routes.yaml worktree_routings table), and the cycle's prep turn derives each standing phase's worker from it — the worker whose declared step run contains the row's job_phase — cutting and preparing for that worker's role and standing the derived role on the row in the prep act; a derivation the corpus refuses is named on the cycle's line, and a course standing past its routing's last step is left for the reap. The measure act is the course's completion act: the finishing worker states its course's measure — the token total (--cost), the four kinds as their own figures where its surface reports them (--cached-input / --input / --output / --reasoning, each nullable on the record, an unstated kind never read as zero, cached never derived from or summed into input), at the routing grain or at a named unit's grain (--unit, GR #3059) — which stands on the routing measure's record under the course's routing, one row per completed job at each grain stated; the measures read renders the record by routing and unit (completed jobs, each figure summed over the rows that state it with the count of rows stating it as its basis), the comparison the sweet spot is adopted on. An unrouted course accumulates no measure. The assignment itself is the draw's act (the assignment act, issue #1766), not this command's.",
        "worktrees_cmd",
        args=(
            Arg("action", kind="positional", default="list", help="The act: prepare | release | cycle | list | enter | advance | exit | measure | measures (default list)."),
            Arg("repo", help="The repo whose pool the act serves, in the domain's full name (owner/name; every act but list names one; measures narrows by it where one is named)."),
            Arg("course", help="The course whose taken row a phase act moves (enter | advance | exit) or whose completion the measure act states (measure)."),
            Arg("cost", type="int", help="The completed course's token total in tokens (measure only, issue #2361 slice 6; the kinds and unit grain GR #3059): stated by the finishing worker, it stands on the routing measure's record under the routing the course ran under as the total-only carrier — one measure per completed job at each grain stated, and a second statement at a grain writes nothing. A statement may carry the kinds beside or instead of the total; a course under no declared routing accumulates no measure."),
            Arg("cached-input", type="int", help="The completed course's cached input tokens (measure only, GR #3059): the kind as its own figure, stated only where the course's surface reports it — an unstated kind stands null on the record, never zero, and cached is never derived from or summed into input."),
            Arg("input", type="int", help="The completed course's input tokens (measure only, GR #3059): the kind as its own figure, stated only where the surface reports it; an unstated kind stands null, never zero."),
            Arg("output", type="int", help="The completed course's output tokens (measure only, GR #3059): the kind as its own figure, stated only where the surface reports it; an unstated kind stands null, never zero."),
            Arg("reasoning", type="int", help="The completed course's reasoning tokens (measure only, GR #3059): the kind as its own figure, stated only where the surface reports it — reasoning stands only where a surface reports it; an unstated kind stands null, never zero."),
            Arg("unit", help="The protocol unit letter the measure stands at (measure only, GR #3059): one of the ten (DUCTAPE RIG). With it, the stated figures stand as that unit's row for the course; without it, they stand as the routing grain's row. Each grain completes once per course."),
            Arg("role", help="The role the next phase runs under (exit only, issue #2361 slice 3): stated by the terminating worker at the boundary, it stands on the row in the exit's own act, and the queue's prep turn cuts the tree to exactly that role's declared set before ready stands again. Unstated, the standing role carries — a one-role job never restates it. Under a declared routing (slice 6) the queue derives the next phase's role from the routing at the prep, and the statement does not move the derivation."),
            Arg("worker", help="The worker whose taken tree a release returns (release; the path names it instead when the worker is unnamed)."),
            Arg("path", help="The tree a release returns (release)."),
            Arg("config", help="Pool config file (JSON: repos -> clone, pool_root, size, seats). Without one, the standing shape: every repo cloned at the workspace root pools under worktrees/<repo>."),
            Arg("workspace", help="Workspace root the default config shape reads (default ~/workspace)."),
            Arg("size", type="int", help="The named repo's standing pool size, overriding the config for this act."),
            Arg("seats", type="int", help="The named repo's seat arrangement — the slot count the fill stands (issue #2361), overriding the config for this act."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access=lambda a: value(a, "action") not in ("list", "measures"), posture=stand_down(
        "The signal worktrees surface", "its pool acts' domain and tree writes", specimens=({"action": "assign"}, {"action": "list"})),
    ))
    registry.register(_cmd(
        "desk-queue",
        "A desk's pull-queue (issue #2304): the desk's triaged feed standing as desk_queue rows in the domain layer, in triaged order, for the desk to take in order — stand writes an item (at the tail or a named position; --held where its staging has not landed), take takes the head queued item (a taken item re-reads as its current work), finish closes an item on its outcome, naming the next standing — the taken item, or the row --id names (issue #2331: a session's finish; a supersede close of a re-formed charge's row, its outcome naming the re-stand), hold stands a queued or taken item held at its place (issue #2326: it holds its place without holding the queue — the take passes it by, release stands it queued again), list reads the queue as it stands. Until the queue stood, a desk's feed was card text and its work arrived as pushes: deliveries consumed into an egress inbox in the layer's sense only, nothing downstream actuating the surface, the surface idle when the push ran out. Any desk identity, enrolled or listener-watched; no worker row is derived on the path. The DSN is never printed.",
        "desk_queue_cmd",
        args=(
            Arg("action", kind="positional", default="list", help="The act: stand | list | take | finish | release | hold (default list)."),
            Arg("desk", help="The desk identity whose queue the act works (every act but list)."),
            Arg("item", help="The item itself, in plain words — the charge the desk's session is handed (stand)."),
            Arg("refs", help="The row's refs as JSON text — the cards the item names (stand; default {}). Unparseable text is refused whole."),
            Arg("position", type="int", help="The position the item stands at (stand; default the tail)."),
            Arg("held", kind="flag", help="Stand the item held: visible in the queue, untakeable until released (stand)."),
            Arg("id", type="int", help="The row's id (release: the held row; hold: the queued or taken row; finish: the row it closes)."),
            Arg("outcome", help="What the item's work came to (finish; required — an item closes on its outcome's word, never on silence)."),
            Arg("dsn", help="The Postgres DSN of the domain layer; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access=lambda a: value(a, "action") != "list", posture=stand_down(
        "The signal desk-queue surface", "its desk_queue writes", specimens=({"action": "take"}, {"action": "list"})
    ),
    ))
    registry.register(_cmd(
        "verify",
        "The verification state (issue #1579): a landing moves its issue into verification — one issue_verifications entry per landing, written by the merge delivery itself — and closure is a verification outcome recorded by a deliberate act. record writes the outcome on an issue's newest unoutcomed entry (passed: the landed work verified — on a partial entry its landed part, the issue standing on the remainder the entry carries; failed: the issue returned to the work), naming its recorder; standing reads the standings as they stand, each issue's derived from its newest entry. pools reads the verification pools as they stand (slice 2): each in-verification issue's pool derived from the verify: labels it carries — human, agent, programmatic, and unsorted where no method label stands — with the triage-mistake record's standing stated beside the pools as their calibration; mistake records one triage mistake against an issue (wrong-pool | wrong-severity | wrong-door | missed-duplicate; a wrong-pool record names its pool), by a named recorder — the record the pools are calibrated against. The sweeps (slice 3) read the pools by door: regression records one regression result for a repository's door (regressed | clean), by a named recorder — the record the sweeps read, homed in the layer standing empty, its contents landing by the recording act; sweep cranks every pool standing due once (or one named pool) — a pool's members grouped by the door their faces derive, the newest regression record for a door since a member's entry judging it: clean records passed, regressed records failed, no record since the entry leaves the member standing, a door unread on an unheld map leaves it standing counted unread — with the sweep's tallies standing on its own row; sweeps reads the sweep record, the declared sweep configuration, and the regression record's standing. A pool's interval is declared in the layer's triggers ledger under the verification-sweep name, read at every crank; no interval is a constant, and an undeclared pool is never due. The assignment (slice 4) is the outcome's platform consequence: assign cranks the standing candidates once — each issue whose newest entry carries an outcome no assignment stands for takes the act its outcome determines: a full pass closes it on the platform with the result standing on its face as the closing comment (a comment alone where the platform already stands it closed), a partial pass posts the result and leaves the issue standing on its remainder, a failure posts the result and reopens it where the platform stands it closed — the platform judged fresh from the platform in each act, the assignment's row written per act as it lands, a refusal writing nothing and standing named for the next crank; assignments reads the assignment record and the candidates standing unacted. The assignment consumer cranks the same act on the layer's own wakes; no timed poll stands in the chain. Until this state stood, a merge closed its issue as a consequence and nothing examined the closure; a closure carrying no outcome now stands pictured by the closed-without-verification condition. The DSN is never printed.",
        "verify_cmd",
        args=(
            Arg("action", kind="positional", default="standing", help="The act: record | standing | pools | mistake | regression | sweep | sweeps | assign | assignments (default standing)."),
            Arg("repo", help="The repo whose issue the act names, in the domain's full name (owner/name; record, mistake and regression name one, standing and pools narrow by it)."),
            Arg("issue", type="int", help="The issue's number (record and mistake name one; standing narrows by it)."),
            Arg("outcome", help="The verdict the verification came to: passed | failed (record)."),
            Arg("by", help="The act's recorder — a sweep, a desk, a hand (record, mistake and regression; required: an unowned act is a stamp, not a verification)."),
            Arg("note", help="The act's note, standing on the row in the recorder's words (record, mistake, regression)."),
            Arg("kind", help="The triage mistake's kind: wrong-pool | wrong-severity | wrong-door | missed-duplicate (mistake)."),
            Arg("pool", help="A pool's name: human | agent | programmatic | unsorted (mistake: the pool a wrong-pool record names; pools: narrow the read to one pool; sweep: crank only this pool)."),
            Arg("door", help="A door's name, as the repository's own map names it (regression)."),
            Arg("verdict", help="The regression run's verdict: regressed | clean (regression)."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access=lambda a: value(a, "action") in ("record", "mistake", "regression", "sweep", "assign"), posture=stand_down(
        "The signal verify surface", "its issue_verifications outcome writes", specimens=({"action": "record"}, {"action": "standing"})
    ),
    ))
    registry.register(_cmd(
        "census",
        "The lost-waits census over the named repos' live boards.",
        "census_cmd",
        args=(Arg("repos", help="Comma-separated repos, e.g. owner/repo,owner/repo."),), access="read",
    ))
    registry.register(_cmd(
        "privacy",
        "Derive the per-repo privacy marks from GitHub (issue #1471): read each repo's own visibility and write the marks file the serve layer censors private repos by — the census rhythm's refresh act, never a hand-kept list.",
        "privacy_cmd",
        args=(
            Arg("repos", help="Comma-separated repos, e.g. owner/repo,owner/repo (without --deployment)."),
            Arg("deployment", help="Deployment directory: the repos are its config's own, and the marks file lands beside it under its standing name."),
            Arg("out", help="The marks file to write (default with --deployment: privacy-marks.json beside it)."),
        ), access="write", posture=stand_down(
        "The signal privacy surface", "its marks-file write"
    ),
    ))

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_2
