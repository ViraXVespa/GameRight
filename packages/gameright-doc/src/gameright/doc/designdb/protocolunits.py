"""The protocol units' stated form, and the population act that
writes it (GR #3056; design §2, statements 108/109/122; the SQL
Design desk's verdict Beautiful, all five questions as proposed).

The ten units stand in the design database in the division
statement 122 settles: documents as pieces, data as typed tables.
A unit's text stands as sections on its piece (``protocol/<unit>.md``,
stratum prose — the class carried by the path's head), under the
slugs ``independent``, ``pairing``, ``history``, ``residue``; its
typed fields stand as rows in the protocol family of tables
(:mod:`gameright.doc.designdb.schema`): tier and mechanical share
on the unit row, artefacts in and out (successor notes among
them, a note's addressee a unit foreign key), tooling gaps,
tools, and the variants register — a variant's text rides the
unit piece's sections under ``variant/<name>/…`` slugs, so
versioning is the corpus's own restatement form and no second
machinery stands.

The stated form stands here as data, beside the schema: the ten
units' field tables as the course's Understand stated them from
the design's §2.3 prose (the build's stating, gated by the SQL
Design desk's verdict), and the two standing routings at unit
grain with every step ``required`` in the initial stating
(statement 121: expected for the stated sequence, required for
the steps a job is defective without — a GUIPD job without its
fold leaves its design changes uncarried; the standings are data,
restatable when the honing measures teach otherwise). The routes
family's own typed tables (worktree_roles and worktree_routings
as the file's sections) remain Course 3's crossing; where the two
stated forms disagree before GR #3058 reads them together, the
disagreement is a defect to file on sight, never a tie broken
silently at a reader (the verdict's precision).

The family's named gap, stated here because no unit owns it
(GR #3042's population, carried per the course's Understand):
the emission route's preconditions — the PYTHONPATH-and-sourced-
env form carried in every brief's first act (GR #3038's species,
standing open for emit itself). Dispatch is machinery, not a
unit; the gap stands named on the family data until its cure.
Universal substrate tools likewise stand unscoped (statement
132), named once here rather than repeated per unit: the shell,
the file reads and writes, and the GitHub route every unit's
work travels.

Every unit row and routing row carries its level and owner as
stated columns (statement 134; the SQL Design desk's addendum
to this step's verdict, GR #3056 comment 8279574649: the fields
are gained in the build, not by retrofit). The levels stand
separate in the data: this population states the harness's own
records — level ``harness``, owner ``GameRight`` — and enters
no project-level row; a project's protocols stand in its own
protocol record under its doc-system instance (statement 133),
stated as that project's, never merged into this corpus. The
child tables carry no level or owner of their own: theirs
stands on their unit and routing parents, one statement of
each, never two that could disagree.

The population act (:func:`populate`) is idempotent by reading:
it writes the stated form whole in the caller's transaction,
restating only what differs — a unit row updated where its
fields differ, child rows rewritten where their set differs,
a section appended only where the current section's text
differs (sections are append-only; a restatement is a newer
row). Run against a standing population that already carries
the stated form, it writes nothing. Its first act is this
step's migration (:func:`_ensure_level_owner_columns`): the
two columns stated on a standing table the earlier population
stood up without them — idempotent, beside the schema, an act
of the population and never of ``apply``, in the form the
schema module's discipline names for a shape change.
"""
from __future__ import annotations

from . import schema
from .store import DesignDbError

#: The four standing section slugs of a unit piece, in their
#: standing order (design §2.3's five-part entry, with share and
#: tier carried as the unit row's fields rather than a section).
SECTION_SLUGS: tuple[str, ...] = (
    "independent",
    "pairing",
    "history",
    "residue",
)


def _unit(
    letter: str,
    name: str,
    tier: str,
    share: str,
    sections: dict[str, str],
    artefacts: tuple = (),
    gaps: tuple = (),
    tools: tuple = (),
    variants: tuple = (),
    level: str = "harness",
    owner: str = "GameRight",
) -> dict:
    return {
        "letter": letter,
        "name": name,
        "piece": f"protocol/{name.split(' ')[0].lower()}.md",
        "tier": tier,
        "mechanical_share": share,
        "level": level,
        "owner": owner,
        "sections": sections,
        "artefacts": artefacts,
        "gaps": gaps,
        "tools": tools,
        "variants": variants,
    }


def _art(direction: str, name: str, kind: str = "artefact",
         addressed_to: str | None = None) -> tuple:
    return (direction, name, kind, addressed_to)


def _note(direction: str, name: str, addressed_to: str | None) -> tuple:
    return (direction, name, "successor-note", addressed_to)


def _tool(tool: str, form: str = "") -> tuple:
    return (tool, form)


UNITS: tuple[dict, ...] = (
    _unit(
        "D", "Document", "machinery",
        "locating affected documents by area and applying a "
        "settled statement's text are machinery and local-model "
        "work; the worker wakes on the design notice, never a "
        "timer",
        {
            "independent": (
                "the fold — an append (a statement, a landing, a "
                "correction) is folded into the documents it "
                "belongs in, whole documents rewritten where they "
                "change, provenance carried; and, standing alone, "
                "the consolidation of design changes into the "
                "corpus. It descends from the demo cycle's Finish "
                "duty — \"update affected docs, code-map rows and "
                "any changed tunable documentation\" — performed "
                "there by the same worker as its closing act, and "
                "stands here as a unit of its own. Its worker is "
                "lightweight by design and protocol-scoped "
                "(statements 69/70; GR #3032)."
            ),
            "pairing": (
                "D closes courses (GUIPD, gather-uip-document) "
                "and stands alone on the declaration lane."
            ),
            "history": (
                "seated on a job whose prior letters produced "
                "design changes, D takes the consolidation form "
                "— the fold gathers the job's whole change-set, "
                "not one statement at a time."
            ),
            "residue": (
                "whether a fold's wording carries the statement's "
                "intent whole, judged at the fold's statement."
            ),
        },
        artefacts=(
            _art("in", "appends — statements, landings, corrections"),
            _art("in", "the job's whole change-set, where prior "
                       "letters produced design changes"),
            _art("out", "the folded corpus — sections on their "
                        "pieces, whole documents rewritten where "
                        "they change"),
            _note("out", "the fold's record, on the statement "
                         "folded", None),
        ),
        tools=(
            _tool("gameright doc design-note",
                  "the write route — a statement dispatched in "
                  "the act it arises"),
            _tool("gameright doc design-fold", "the fold route"),
            _tool("gameright doc design-render", "the render leg"),
            _tool("the gameright_design subscription",
                  "the wake — the worker wakes on the design "
                  "notice, never a timer"),
        ),
    ),
    _unit(
        "U", "Understand", "frontier",
        "retrieval over the packet is mechanical; the weighing "
        "is the frontier agent's own — the unit the tiers exist "
        "to protect",
        {
            "independent": (
                "to make certain that everything an agent needs "
                "to know to complete the work is known — that is "
                "the role, before anything else (her formulation, "
                "2027-01-01 01:50 CST). Its form is the demo's, "
                "honed there: one gather; a refined packet; the "
                "Approach written as a hypothesis and checked "
                "against the code — \"If the Approach disagrees "
                "with the code, trust the code\"; \"Outcome is "
                "one measurable line. Open questions lists only "
                "what is still unanswered\"; and, for a bug or "
                "performance miss, the reproduction distinguished "
                "from evidence of its cause before any fix is "
                "attempted — the demo carried that distinction "
                "here, in Understand, and it stands here still. "
                "The weighing — the question the task actually "
                "turns on separated from the question it appears "
                "to ask, consequences debated — serves the "
                "certainty, and the approach stands Proved in "
                "statement before I begins. U's text, with I's "
                "and P's, starts from the demo's honed wording: "
                "those three were documented and tested during "
                "the demo, and that wording is the build's prior "
                "art for them."
            ),
            "pairing": (
                "U is never merged into G; UIP is the core work "
                "segment, the other units its standalones and "
                "neighbours."
            ),
            "history": (
                "U reads the successor notes addressed to it — "
                "Gather's categorized uncertainties first among "
                "them — as part of its starting packet; an "
                "Understand after a Report weighs the defect's "
                "record as it stands, not as retold. The job's "
                "mechanically derived prove requirements, and "
                "the Before evidence captured under them, stand "
                "in U's packet where the work's diagnosis may "
                "need them (P's early half, §2.3 P)."
            ),
            "residue": "the judgment itself.",
        },
        artefacts=(
            _art("in", "Gather's session-context.md"),
            _art("in", "Gather's session-plan.md"),
            _note("in", "Gather's categorized uncertainties", "U"),
            _art("in", "the derived prove requirements and the "
                       "Before evidence (Prove's early half)"),
            _art("in", "a Report's defect record, after a Report"),
            _art("out", "the refined packet"),
            _art("out", "the Approach, written as a hypothesis "
                        "and checked against the code"),
            _art("out", "Outcome — one measurable line"),
            _art("out", "Open questions — only what is still "
                        "unanswered"),
            _note("out", "the approach, Proved in statement "
                         "before Implement begins", "I"),
        ),
        tools=(
            _tool("the slice machinery", "the packet's expansion"),
            _tool("code and record reads",
                  "the Approach checked against the code"),
        ),
    ),
    _unit(
        "C", "Census", "machinery",
        "almost wholly mechanical — a census by standing read "
        "takes seconds; local model for classification of "
        "prose-shaped populations",
        {
            "independent": (
                "the complete enumeration of a bounded "
                "population, classified; its output is the "
                "population accounted for, written to its course "
                "file first, bounded parts on the card. The demo "
                "carried this work as tooling (route digests, "
                "code-map checks) with no role over it; the unit "
                "is the naming of it."
            ),
            "pairing": (
                "a Census is the enumeration leg inside Audits, "
                "Estimates, and Triage; standing alone it opens "
                "programmes."
            ),
            "history": (
                "a Census on a job a prior Census has covered "
                "enumerates the delta against the standing "
                "population, not the world afresh."
            ),
            "residue": (
                "the population's boundary, where a "
                "classification is genuinely ambiguous."
            ),
        },
        artefacts=(
            _art("in", "a bounded population and its boundary"),
            _art("in", "the standing population, where a prior "
                       "Census covered the job"),
            _art("out", "the population accounted for — written "
                        "to its course file first, bounded parts "
                        "on the card"),
            _note("out", "the population", "A"),
            _note("out", "the population", "E"),
            _note("out", "the population", "T"),
        ),
        gaps=(),
        tools=(
            _tool("the standing enumeration reads",
                  "route digests, code-map checks — the demo's "
                  "tooling the unit names"),
            _tool("gameright status issue-file",
                  "the filing tool, in Census's form — its "
                  "population's cards (GR #3059)"),
        ),
    ),
    _unit(
        "T", "Triage", "frontier",
        "the board's mechanics — reads, labels, blocked-by "
        "relations, stale detection — are machinery; the staging "
        "calls are the agent's",
        {
            "independent": (
                "the board worked as ongoing staging around the "
                "bottleneck: traffic cleared, stale state struck, "
                "severity and priority weighed separately, every "
                "state readable from the board itself."
            ),
            "pairing": (
                "T stands at the head of programmes and runs as "
                "a standing cadence beside them; its staging is "
                "what Dispatch's machinery consumes; it stages "
                "with E's prices in hand. Triage weighs by "
                "per-repo weights: declared data, standing in "
                "the routes family's typed declarations (§4) "
                "beside the doors they weigh, one repo's urgency "
                "never silently priced in another's currency. "
                "And its sort is a stated rule — reliable and at "
                "least somewhat predictable (the Author, "
                "2027-01-01 02:13 CST): the same board state "
                "sorts the same way twice, and the rule it "
                "sorted by is readable from the board itself."
            ),
            "history": (
                "a Triage over a board its own prior pass staged "
                "works the delta — what moved, what went stale, "
                "what the bottleneck became — not the board "
                "afresh."
            ),
            "residue": (
                "what the bottleneck actually is, and what waits "
                "behind it."
            ),
        },
        artefacts=(
            _art("in", "the board as it stands"),
            _art("in", "Estimate's prices"),
            _art("in", "the per-repo weights (the routes "
                       "family's typed declarations)"),
            _art("out", "the staged board — traffic cleared, "
                        "stale state struck, severity and "
                        "priority weighed separately"),
            _note("out", "the staging, consumed by Dispatch's "
                         "machinery", None),
        ),
        gaps=(),
        tools=(
            _tool("the board reads and relations",
                  "in Triage's separate flow's form — reads, "
                  "labels, blocked-by relations, stale "
                  "detection, performed by the sort and route "
                  "actors (gameright status issue-sort, "
                  "issue-route, and their kin); the filing "
                  "family stands disjoint from it — Triage "
                  "files nothing (GR #3059)"),
        ),
    ),
    _unit(
        "A", "Audit", "frontier",
        "evidence collection is mechanical — machinery and "
        "local model; the findings' weighing is frontier work",
        {
            "independent": (
                "a read-only investigation of a named subject "
                "against a standard, dispatched with a door/job "
                "as its scope, outside the build pool; its "
                "output is findings — defects and "
                "nonconformities, named — and its clear findings "
                "are acted on without asking. Its nearest demo "
                "ancestor is Survey, the handoff form's broad "
                "look before implementation — a session kind "
                "there, a unit here."
            ),
            "pairing": (
                "an Audit heads a course when the terrain is "
                "unverified; its findings enter as filings in "
                "the filing step's form."
            ),
            "history": (
                "an Audit over terrain a Census has enumerated "
                "takes the population as given and investigates "
                "against it."
            ),
            "residue": (
                "what counts as a nonconformity, and whether a "
                "finding is clear or questionable."
            ),
        },
        artefacts=(
            _art("in", "a named subject and its standard"),
            _art("in", "a door/job, as its scope"),
            _art("in", "a Census population, where one stands, "
                       "taken as given"),
            _art("out", "findings — defects and "
                        "nonconformities, named"),
            _note("out", "the findings, as filings on the "
                         "board", "T"),
        ),
        gaps=(),
        tools=(
            _tool("gameright status issue-file",
                  "the filing tool, in Audit's form — its "
                  "findings as filings (GR #3059)"),
            _tool("the collection reads",
                  "logs, traces, the standing censuses"),
        ),
    ),
    _unit(
        "P", "Prove", "machinery",
        "the requirement derivation and the After runs are "
        "machinery end to end; the agent's part is reading the "
        "verdict against the requirements",
        {
            "independent": (
                "the prove requirements for a job are derived "
                "mechanically, early — before any change, so the "
                "Before evidence is captured while there is "
                "still a Before to capture, and stands in U's "
                "packet where the work's diagnosis may need it. "
                "P's own role is the After half: verifying the "
                "results of the mechanically run After prove "
                "steps against those requirements — the cheap "
                "gates local, the heavy runs on the board, the "
                "watcher read to green; a failed baseline is not "
                "evidence; one small corrective edit and one "
                "rerun, still red means stop and report. The "
                "demo's selection rule — \"the cheapest check "
                "that would fail if this outcome were wrong\" — "
                "is displaced as this unit's doctrine by the "
                "Author's ruling (2027-01-01 02:10 CST): it is a "
                "pitfall trap for underproved results, a "
                "price-first rule where the requirement must come "
                "first. What a job must prove is derived, not "
                "chosen cheaply. Where prove requirements cannot "
                "be mechanically derived, that is a decision "
                "with three named forms: expand the GameRight "
                "tooling, scratch a one-time proof, or create a "
                "project-specific testing suite for the "
                "scenario. The rest of the demo's standard "
                "stands: \"**Prove against intent, not "
                "yourself.** Compare with the intent and with a "
                "reference the User confirmed.\"; \"Say what was "
                "shown\" — report what the check showed, not the "
                "verdict word; and \"Read what you run\" — output "
                "not opened cannot be called harmless, and a "
                "check that does not cover the claim is not "
                "evidence of it. (The demo's cycle titled this "
                "phase Verify and deferred to the Prove standard "
                "standing beside it; the unit takes the "
                "standard's name.)"
            ),
            "pairing": (
                "P closes the loop before D folds it; a P "
                "failure routes to R when the failure is a "
                "defect in the world rather than in the work."
            ),
            "history": (
                "a Prove after a Report proves against the "
                "defect's record — the reproduction first, then "
                "the cure."
            ),
            "residue": (
                "the non-derivable case — which of its three "
                "forms the scenario takes — and whether the "
                "derived requirements actually cover the claim "
                "the work makes."
            ),
        },
        artefacts=(
            _art("in", "the mechanically derived prove "
                       "requirements (its own early half)"),
            _art("in", "the After runs' results"),
            _art("in", "a Report's defect record, after a Report"),
            _art("out", "Before evidence, captured while a "
                        "Before exists (into Understand's "
                        "packet)"),
            _art("out", "the verdict, read against the "
                        "requirements — what was shown, stated"),
            _note("out", "the loop closed, before the fold", "D"),
            _note("out", "a failure that is a defect in the "
                         "world rather than in the work", "R"),
        ),
        tools=(
            _tool("the cheap gates", "local, before the PR"),
            _tool("the board runs", "the heavy half on the board"),
            _tool("gameright status pr-verify",
                  "the watcher read to green"),
            _tool("prove selection by reach",
                  "the derived requirements' runs"),
        ),
    ),
    _unit(
        "E", "Estimate", "local-model",
        "the counting is mechanical — populations, diffs, token "
        "records from the logs, never reported by the seat; the "
        "local model assembles the price's shape",
        {
            "independent": (
                "the pricing of work — a build, a course, a "
                "population — stated as cost and shape before "
                "the work is charged: what it takes, what it "
                "touches, what it risks. Its standing limit is "
                "the Author's: an ask is a commission, not a "
                "pricing request; Estimate serves audits, "
                "censuses, and programme planning, never a gate "
                "on her asks."
            ),
            "pairing": (
                "E follows C (price the enumerated population) "
                "and A (price the findings' cures), and precedes "
                "T — a board is staged with prices in hand."
            ),
            "history": (
                "an Estimate on a job with measures standing "
                "prices from the recorded costs of its prior "
                "routings, not from first principles each time."
            ),
            "residue": (
                "the risk statement, and the call that a price "
                "is not worth paying."
            ),
        },
        artefacts=(
            _art("in", "a Census population"),
            _art("in", "Audit's findings"),
            _art("in", "the recorded costs of prior routings, "
                       "where measures stand"),
            _art("out", "the price — cost and shape stated "
                        "before the work is charged: what it "
                        "takes, what it touches, what it risks"),
            _note("out", "prices in hand", "T"),
        ),
        gaps=(),
        tools=(
            _tool("gameright signal worktrees",
                  "the measures read — recorded costs of prior "
                  "routings at routing and unit grain, the "
                  "four token kinds distinct, an unstated kind "
                  "never read as zero (GR #3059's migration)"),
            _tool("the counting tooling", "populations, diffs"),
        ),
    ),
    _unit(
        "R", "Report", "local-model",
        "evidence collection is mechanical and local-model "
        "work — logs, traces, reproductions scripted where they "
        "can be; the report's assembly is form-driven",
        {
            "independent": (
                "the defect discipline end to end — investigate "
                "a bug properly, then report it in the form "
                "triage can use: what was reproduced, what the "
                "evidence shows, what remains unproven, the "
                "door/job it belongs to. A reproduction is not "
                "evidence of a cause, and the report says which "
                "of the two it carries. Its unproven remainder "
                "is its standing note to whoever Proves against "
                "it."
            ),
            "pairing": (
                "R is entered from any unit on a defect's "
                "discovery; its filings enter T's board already "
                "triage-shaped. Its seam with A: Audit is an "
                "investigation as a dispatched standalone, "
                "whatever its subject; Report is the "
                "bug-specific arc from noticing to a correctly "
                "formed report. R also carries the family's "
                "issue reporting standards (the Author, "
                "2027-01-01 02:11 CST): a summary that actually "
                "contains a readable summary; the report's parts "
                "structured — reproduction, evidence, unproven "
                "remainder, door/job — as fields, not prose "
                "habits. The standards are what §2.5's filing "
                "forms enforce."
            ),
            "history": (
                "a Report on a job with prior steps reads their "
                "record before investigating — the defect may "
                "already stand half-proved by the step that "
                "surfaced it."
            ),
            "residue": (
                "the cause judgment — what the evidence actually "
                "supports claiming."
            ),
        },
        artefacts=(
            _art("in", "a defect's discovery, entered from any "
                       "unit"),
            _art("in", "the prior steps' record, read before "
                       "investigating"),
            _art("in", "logs and traces"),
            _art("out", "the report, in triage's form — "
                        "reproduction, evidence, unproven "
                        "remainder, door/job, as fields"),
            _note("out", "the unproven remainder, to whoever "
                         "Proves against it", None),
            _art("out", "the filings, entering Triage's board "
                        "already triage-shaped"),
        ),
        gaps=(),
        tools=(
            _tool("gameright status issue-file",
                  "the filing tool, in Report's form — "
                  "carrying the issue reporting standards in "
                  "its shape (GR #3059)"),
            _tool("the reproduction and log tooling",
                  "reproductions scripted where they can be"),
        ),
    ),
    _unit(
        "I", "Implement", "frontier",
        "the tooling's — gates, renders, regeneration, the "
        "catalogue's standing tools checked before any scratch; "
        "the building is frontier work",
        {
            "independent": (
                "the build, in slices, against U's stated "
                "approach: the named outcome, not a guessed "
                "cause; for a bug, the reproduction "
                "distinguished from evidence of its cause. "
                "Fixes found in course ride the work's own PR "
                "as freebies."
            ),
            "pairing": (
                "I is where routed courses converge — "
                "whole-course's build role carries GUIPD inside "
                "it."
            ),
            "history": (
                "an Implement whose job carries a completed "
                "Audit inherits the findings as standing context "
                "instead of re-deriving them; after a Report, it "
                "builds against the defect's record. It builds "
                "against prove requirements already derived "
                "(P's early half): the After steps are known "
                "before the first change is made."
            ),
            "residue": "the craft calls inside a settled design.",
        },
        artefacts=(
            _art("in", "Understand's stated approach"),
            _art("in", "prove requirements already derived"),
            _art("in", "a completed Audit's findings, as "
                       "standing context"),
            _art("in", "a Report's defect record, after a Report"),
            _art("out", "the build, in slices — the named "
                        "outcome, not a guessed cause"),
            _note("out", "the change set to prove", "P"),
        ),
        gaps=(
            "the slot install — distributions named explicitly, "
            "--no-cache-dir, the venv out of the tree, TMPDIR on "
            "the home volume, the direct_url read before any "
            "gate — performed from memory in every brief; no "
            "command performs or verifies it (GR #3042, "
            "tooling class)",
            "the local heavy-job queue — ruled a standing form; "
            "its built form is not pointed to by any standing "
            "read (GR #3042)",
        ),
        tools=(
            _tool("the command catalogue's standing tools",
                  "for the terrain, checked before any scratch"),
            _tool("the slot install",
                  "distributions named explicitly, the venv out "
                  "of the tree"),
            _tool("the gates and renders",
                  "the cheap gates local; renders regenerated "
                  "by their generators"),
        ),
    ),
    _unit(
        "G", "Gather", "frontier",
        "assembly is mechanical denoising from the record — "
        "door/job context, design corpus, code-map, the card — "
        "through the slice machinery: the mechanical seed (the "
        "floor every form falls back to), refined by the "
        "standing form, a gather session weighing the seed's "
        "index against the job; the local form stands measured "
        "and not chosen (GR #3061); the machinery checks the "
        "output",
        {
            "independent": (
                "the preparation of the session's two files — "
                "session-context.md and session-plan.md — scoped "
                "to the door/job, noise stripped, pure signal "
                "standing ready before the heavy work. Its "
                "output weighs nothing, recommends nothing, "
                "concludes nothing. Its categorized uncertainties "
                "are its standing note to Understand.\n\n"
                "The scout's rule is the unit's discipline in "
                "miniature: \"Choose a script only when the task "
                "requires that script's source to change.\"\n\n"
                "Proof, as re-verified in current surroundings "
                "(GR #3061, 2027-01-01; no demo verdict "
                "inherited): the three forms measured against "
                "the same population of four real jobs, each "
                "gathered on its pre-change tree against its "
                "merged change set. The seed's index is "
                "door-shaped and job-blind at file grain — Core "
                "recall 0.000 / 0.000 / 0.000 / 0.167 — it is "
                "the floor, not a gather. The local form as it "
                "stands (the single-call pick; the six-role "
                "chain was never carried into this system) "
                "promoted 18 (path, function) pairs across "
                "three completed runs: none in any job's change "
                "set, 15 naming functions that do not exist; "
                "the fourth run failed closed, as designed. "
                "The gather session measured Core recall 1.000 "
                "/ 0.500 / 0.381 / 0.833 and is the standing "
                "form, at frontier cost; the pick stands open, "
                "not chosen, its first defect named — it is "
                "offered the seed card's head, not the job's "
                "terrain. One limit stands named with the "
                "proof: the machinery's check resolves paths, "
                "not functions, so a pick-stamped card passes "
                "it with invented functions standing."
            ),
            "pairing": (
                "G heads every working course; inside a routing "
                "it is the first worker's whole assignment. Its "
                "two files are U's starting point, by artefact."
            ),
            "history": (
                "seated on a job that already holds session "
                "files, G refreshes them against what has "
                "changed rather than preparing fresh ones over "
                "the top."
            ),
            "residue": (
                "the scoping calls — what is signal for this "
                "task."
            ),
        },
        artefacts=(
            _art("in", "the door/job"),
            _art("in", "the design corpus"),
            _art("in", "the code-map"),
            _art("in", "the card"),
            _art("in", "the record the session prepares from"),
            _art("out", "session-context.md"),
            _art("out", "session-plan.md"),
            _note("out", "its categorized uncertainties", "U"),
        ),
        gaps=(),
        tools=(
            _tool("the slice machinery",
                  "the session files' assembly"),
            _tool("the session-file writes",
                  "session-context.md and session-plan.md"),
            _tool("the gather session",
                  "a frontier session refining the seed's "
                  "index through the slice adjust machinery; "
                  "the standing form"),
            _tool("the local pick (gather-pick)",
                  "one local-model call over the seed card's "
                  "first script paths; fails closed to the "
                  "seed; measured under GR #3061, not chosen"),
        ),
        variants=(
            ("mechanical-seed",
             "the floor every form falls back to",
             "standing",
             "The mechanical seed is the floor every form "
             "falls back to: instant, free of model cost, and "
             "job-blind at file grain (GR #3061's measures: "
             "Core recall 0.000 / 0.000 / 0.000 / 0.167 over "
             "four real jobs). It is the substrate every form "
             "starts from, never the gather itself."),
            ("gather-session",
             "the standing form: a frontier gather session "
             "refining the seed's index",
             "standing",
             "The standing form is a gather session: a "
             "frontier session refining the seed's index "
             "through the slice adjust machinery — promoting "
             "the job's terrain into the core, demoting the "
             "seed's door-general core, naming to-be-created "
             "files where the job creates them, and leaving "
             "its categorized uncertainties as its note to "
             "Understand. Chosen on GR #3061's measures "
             "(Core recall 1.000 / 0.500 / 0.381 / 0.833 over "
             "the same four jobs the seed measured 0.000 / "
             "0.000 / 0.000 / 0.167 on), at frontier cost."),
            ("local-model-chain",
             "a local-model chain of small role texts "
             "(scout/mark/follow/gap/trim/review), failing "
             "closed to the seed",
             "superseded",
             "The six-role local-model chain stood as the "
             "design's named form from the demo record; it "
             "was never carried into this system — no code "
             "stands for it in the current tree. Superseded "
             "by GR #3061's re-verification, which measured "
             "the local form as it actually stands (the "
             "single-call pick, its own variant below) and "
             "chose the gather session on the measures."),
            ("local-model-pick",
             "one local-model call over the seed card's first "
             "script paths, promoting accepted (path, "
             "function) pairs; fails closed to the seed",
             "open",
             "The local form as it stands: `gather-pick`, "
             "one local-model call (Ollama gpt-oss:20b) over "
             "the first script paths the seed card names. "
             "Measured under GR #3061 over four real jobs: "
             "18 accepted picks, none in any job's change "
             "set, 15 naming functions that do not exist, "
             "one run in four failing closed on a non-JSON "
             "reply. It stands open, not chosen: a future "
             "local form re-earns standing by re-measurement, "
             "and its first defect to cure is its offered "
             "set — the seed card's head, not the job's "
             "terrain."),
        ),
    ),
)

#: The two standing routings at unit grain (design §2.4): name,
#: label (labels stand as they stand — the notation does not
#: rename them), their level and owner (the harness's own,
#: statement 134), and the step sequence as (unit, standing) in
#: order. Every step stands ``required`` in the initial stating.
ROUTINGS: tuple[dict, ...] = (
    {
        "name": "gather-uip-document",
        "label": "GUIPD",
        "level": "harness",
        "owner": "GameRight",
        "steps": tuple(
            (letter, "required") for letter in ("G", "U", "I", "P", "D")
        ),
    },
    {
        "name": "whole-course",
        "label": "",
        "level": "harness",
        "owner": "GameRight",
        "steps": tuple(
            (letter, "required") for letter in ("G", "U", "I", "P", "D")
        ),
    },
)


def _rows(conn, sql: str, params: tuple = ()) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def _ensure_piece(conn, unit: dict) -> tuple[int, bool]:
    """The unit's piece, standing: inserted where absent, its
    standing read back — (piece_id, created). A piece standing at
    the path in another stratum is a refusal — the path's head
    carries the class, and a prose path holding a fact piece is
    a crossed record, not a population target."""
    rows = _rows(
        conn,
        f"SELECT id, stratum FROM {schema.SCHEMA}.pieces WHERE path = %s",
        (unit["piece"],),
    )
    if rows:
        piece_id, stratum = rows[0]
        if stratum != "prose":
            raise DesignDbError(
                f"The piece {unit['piece']} stands as a {stratum} "
                "piece: a protocol unit's piece is prose, its class "
                "carried by its path's head. Nothing was written."
            )
        return piece_id, False
    with conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {schema.SCHEMA}.pieces (path, title, stratum)
                VALUES (%s, %s, 'prose') RETURNING id""",
            (unit["piece"], unit["name"]),
        )
        return cur.fetchone()[0], True


def _restate_children(conn, table: str, unit_letter: str,
                      stated: list[tuple], columns: str,
                      ordered: bool = True) -> bool:
    """One child table's rows for a unit, restated where their set
    differs: the standing rows read, the stated set compared as
    data, and the table's rows for the unit rewritten only where
    the two differ. Returns True where a write stood. An unordered
    table (the variants register) compares as a set and orders by
    its first column."""
    order = "ordinal" if ordered else columns.split(",")[0].strip()
    standing = _rows(
        conn,
        f"SELECT {columns} FROM {schema.SCHEMA}.{table} "
        f"WHERE unit = %s ORDER BY {order}",
        (unit_letter,),
    )
    mine = [tuple(r) for r in standing]
    theirs = stated if ordered else sorted(stated)
    if mine == theirs:
        return False
    with conn.cursor() as cur:
        cur.execute(
            f"DELETE FROM {schema.SCHEMA}.{table} WHERE unit = %s",
            (unit_letter,),
        )
        cur.executemany(
            f"INSERT INTO {schema.SCHEMA}.{table} "
            f"(unit, {columns}) VALUES (%s, "
            + ", ".join(["%s"] * len(columns.split(",")))
            + ")",
            [(unit_letter, *row) for row in stated],
        )
    return True


def _restate_sections(conn, piece_id: int, unit: dict) -> int:
    """The unit's sections, appended only where the current text
    differs: the standing slugs (the four, then the variants'
    text slugs) in their standing order, each compared against
    the current section's body and appended as a newer row where
    the stated text is not the standing text. Returns the number
    of sections appended."""
    stated: list[tuple[str, str]] = [
        (slug, unit["sections"][slug]) for slug in SECTION_SLUGS
    ]
    for name, _purpose, _standing, text in unit["variants"]:
        stated.append((f"variant/{name}/text", text))
    current = {
        slug: body
        for pid, slug, body, _ordinal in _current_texts_for(conn, piece_id)
    }
    appended = 0
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT COALESCE(MAX(ordinal), -1) + 1
                FROM {schema.SCHEMA}.sections WHERE piece_id = %s""",
            (piece_id,),
        )
        next_ordinal = cur.fetchone()[0]
        for slug, text in stated:
            if current.get(slug) == text:
                continue
            cur.execute(
                f"""INSERT INTO {schema.SCHEMA}.sections
                    (piece_id, slug, ordinal, body, document,
                     statement_id)
                    VALUES (%s, %s, %s, %s, NULL, NULL)""",
                (piece_id, slug, next_ordinal, text),
            )
            next_ordinal += 1
            appended += 1
    return appended


def _current_texts_for(conn, piece_id: int) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT piece_id, slug, body, ordinal
                FROM {schema.SCHEMA}.current_sections
                WHERE piece_id = %s AND body IS NOT NULL
                ORDER BY ordinal""",
            (piece_id,),
        )
        return cur.fetchall()


def _ensure_level_owner_columns(conn) -> None:
    """This step's migration (statement 134): the level and
    owner columns stated on the two tables that carry them, in
    the columns' one stated form — the same definition the
    schema's specs state for a fresh table. Idempotent: a table
    already carrying the columns is untouched, and a standing
    row takes the stated defaults (the harness's own standing:
    level ``harness``, owner ``GameRight``), which the
    population's restate comparison then confirms as data."""
    with conn.cursor() as cur:
        for table in ("protocol_units", "protocol_routings"):
            cur.execute(
                f"""ALTER TABLE {schema.SCHEMA}.{table}
                    ADD COLUMN IF NOT EXISTS level TEXT NOT NULL
                        DEFAULT 'harness'
                        CHECK (level IN ('harness', 'project'))"""
            )
            cur.execute(
                f"""ALTER TABLE {schema.SCHEMA}.{table}
                    ADD COLUMN IF NOT EXISTS owner TEXT NOT NULL
                        DEFAULT 'GameRight'"""
            )


def populate(conn) -> dict:
    """Write the stated form whole, in the caller's transaction:
    the ten pieces and unit rows, their child rows, their
    sections, the variants register, and the two routings with
    their steps — restating only what differs, so a second run
    over a standing population writes nothing. Returns the
    counts of what the act did."""
    _ensure_level_owner_columns(conn)
    counts = {"pieces": 0, "units": 0, "sections": 0, "children": 0,
              "routings": 0}
    # Two passes: every unit row stands before any child row is
    # written, because a successor note's addressee is a unit
    # foreign key and the notation's order is not the dependency
    # order (Census's notes address Audit, Estimate, and Triage,
    # which stand after it in DUCTAPE RIG).
    piece_ids: dict[str, int] = {}
    for ordinal, unit in enumerate(UNITS):
        piece_id, created = _ensure_piece(conn, unit)
        piece_ids[unit["letter"]] = piece_id
        if created:
            counts["pieces"] += 1
        standing = _rows(
            conn,
            f"""SELECT piece_id, name, tier, mechanical_share, ordinal,
                       level, owner
                FROM {schema.SCHEMA}.protocol_units WHERE letter = %s""",
            (unit["letter"],),
        )
        stated_row = (piece_id, unit["name"], unit["tier"],
                      unit["mechanical_share"], ordinal,
                      unit["level"], unit["owner"])
        if not standing:
            with conn.cursor() as cur:
                cur.execute(
                    f"""INSERT INTO {schema.SCHEMA}.protocol_units
                        (letter, piece_id, name, tier,
                         mechanical_share, ordinal, level, owner)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                    (unit["letter"], *stated_row),
                )
            counts["units"] += 1
        elif tuple(standing[0]) != stated_row:
            with conn.cursor() as cur:
                cur.execute(
                    f"""UPDATE {schema.SCHEMA}.protocol_units
                        SET piece_id = %s, name = %s, tier = %s,
                            mechanical_share = %s, ordinal = %s,
                            level = %s, owner = %s
                        WHERE letter = %s""",
                    (*stated_row, unit["letter"]),
                )
            counts["units"] += 1
    for unit in UNITS:
        piece_id = piece_ids[unit["letter"]]
        counts["sections"] += _restate_sections(conn, piece_id, unit)
        artefacts = [
            (direction, name, kind, addressed_to, i)
            for i, (direction, name, kind, addressed_to)
            in enumerate(unit["artefacts"])
        ]
        if _restate_children(
            conn, "protocol_artefacts", unit["letter"], artefacts,
            "direction, name, kind, addressed_to, ordinal",
        ):
            counts["children"] += 1
        gaps = [(gap, i) for i, gap in enumerate(unit["gaps"])]
        if _restate_children(
            conn, "protocol_tooling_gaps", unit["letter"], gaps,
            "gap, ordinal",
        ):
            counts["children"] += 1
        tools = [
            (tool, form, i)
            for i, (tool, form) in enumerate(unit["tools"])
        ]
        if _restate_children(
            conn, "protocol_tools", unit["letter"], tools,
            "tool, form, ordinal",
        ):
            counts["children"] += 1
        variants = [
            (name, purpose, standing)
            for name, purpose, standing, _text in unit["variants"]
        ]
        if _restate_children(
            conn, "protocol_variants", unit["letter"], variants,
            "name, purpose, standing", ordered=False,
        ):
            counts["children"] += 1
    for routing in ROUTINGS:
        standing = _rows(
            conn,
            f"SELECT label, level, owner FROM "
            f"{schema.SCHEMA}.protocol_routings "
            f"WHERE name = %s",
            (routing["name"],),
        )
        stated_routing = (routing["label"], routing["level"],
                          routing["owner"])
        if not standing:
            with conn.cursor() as cur:
                cur.execute(
                    f"""INSERT INTO {schema.SCHEMA}.protocol_routings
                        (name, label, level, owner)
                        VALUES (%s, %s, %s, %s)""",
                    (routing["name"], *stated_routing),
                )
            counts["routings"] += 1
        elif tuple(standing[0]) != stated_routing:
            with conn.cursor() as cur:
                cur.execute(
                    f"""UPDATE {schema.SCHEMA}.protocol_routings
                        SET label = %s, level = %s, owner = %s
                        WHERE name = %s""",
                    (*stated_routing, routing["name"]),
                )
            counts["routings"] += 1
        steps = _rows(
            conn,
            f"""SELECT unit, standing
                FROM {schema.SCHEMA}.protocol_routing_steps
                WHERE routing = %s ORDER BY ordinal""",
            (routing["name"],),
        )
        stated_steps = [tuple(s) for s in routing["steps"]]
        if [tuple(s) for s in steps] != stated_steps:
            with conn.cursor() as cur:
                cur.execute(
                    f"""DELETE FROM {schema.SCHEMA}."""
                    f"""protocol_routing_steps WHERE routing = %s""",
                    (routing["name"],),
                )
                cur.executemany(
                    f"""INSERT INTO {schema.SCHEMA}."""
                    f"""protocol_routing_steps
                        (routing, ordinal, unit, standing)
                        VALUES (%s, %s, %s, %s)""",
                    [
                        (routing["name"], i, letter, standing)
                        for i, (letter, standing)
                        in enumerate(stated_steps)
                    ],
                )
            counts["routings"] += 1
    return counts


def read_units(conn) -> list[dict]:
    """The ten units read back from the database itself, in
    DUCTAPE RIG order: each with its piece, its fields, its
    artefacts, gaps, tools, variants, and its current sections —
    the acceptance read the card names."""
    units = []
    for row in _rows(
        conn,
        f"""SELECT u.letter, u.name, u.tier, u.mechanical_share,
                   u.ordinal, p.path, u.level, u.owner
            FROM {schema.SCHEMA}.protocol_units u
            JOIN {schema.SCHEMA}.pieces p ON p.id = u.piece_id
            ORDER BY u.ordinal""",
    ):
        letter, name, tier, share, ordinal, path, level, owner = row
        unit = {
            "letter": letter,
            "name": name,
            "tier": tier,
            "mechanical_share": share,
            "level": level,
            "owner": owner,
            "ordinal": ordinal,
            "piece": path,
            "artefacts": [
                {
                    "direction": r[0], "name": r[1], "kind": r[2],
                    "addressed_to": r[3],
                }
                for r in _rows(
                    conn,
                    f"""SELECT direction, name, kind, addressed_to
                        FROM {schema.SCHEMA}.protocol_artefacts
                        WHERE unit = %s ORDER BY ordinal""",
                    (letter,),
                )
            ],
            "gaps": [
                r[0]
                for r in _rows(
                    conn,
                    f"""SELECT gap
                        FROM {schema.SCHEMA}.protocol_tooling_gaps
                        WHERE unit = %s ORDER BY ordinal""",
                    (letter,),
                )
            ],
            "tools": [
                {"tool": r[0], "form": r[1]}
                for r in _rows(
                    conn,
                    f"""SELECT tool, form
                        FROM {schema.SCHEMA}.protocol_tools
                        WHERE unit = %s ORDER BY ordinal""",
                    (letter,),
                )
            ],
            "variants": [
                {"name": r[0], "purpose": r[1], "standing": r[2]}
                for r in _rows(
                    conn,
                    f"""SELECT name, purpose, standing
                        FROM {schema.SCHEMA}.protocol_variants
                        WHERE unit = %s ORDER BY name""",
                    (letter,),
                )
            ],
        }
        piece_id = _rows(
            conn,
            f"SELECT id FROM {schema.SCHEMA}.pieces WHERE path = %s",
            (path,),
        )[0][0]
        unit["sections"] = {
            slug: body
            for _pid, slug, body, _o in _current_texts_for(conn, piece_id)
        }
        units.append(unit)
    return units


def read_routings(conn) -> list[dict]:
    """The routings read back: each with its label, its level
    and owner, and its steps in order, each step's unit and
    standing."""
    routings = []
    for name, label, level, owner in _rows(
        conn,
        f"SELECT name, label, level, owner FROM "
        f"{schema.SCHEMA}.protocol_routings "
        f"ORDER BY name",
    ):
        routings.append(
            {
                "name": name,
                "label": label,
                "level": level,
                "owner": owner,
                "steps": [
                    {"unit": r[0], "standing": r[1]}
                    for r in _rows(
                        conn,
                        f"""SELECT unit, standing
                            FROM {schema.SCHEMA}."""
                        f"""protocol_routing_steps
                            WHERE routing = %s ORDER BY ordinal""",
                        (name,),
                    )
                ],
            }
        )
    return routings
