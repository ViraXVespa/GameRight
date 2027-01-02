"""The design database's command definitions (GR #2750; the fact
route, GR #2852): the write route, the fact-edit route, the
crossing, and the render leg, in the doc group's registry.

This package registers through the ``gameright.commands`` entry
point (see this package's pyproject) — core discovers and merges
these definitions with every other installed provider; nothing here
is imported by core.
"""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, flag, read_form, stand_down

from ..designdb.schema import ADOPTIONS, STATEMENT_KINDS

root_arg = Arg(
    "root",
    help="Tree to look in (default: the project tree the working directory is in).",
)


def register_designdb(registry: Registry) -> None:
    registry.register(
        Command(
            name="design-note",
            group="doc",
            help="Dispatch a design note to the design database, in the act it arises: one statement row on its piece (the piece must stand; its kind is the statement's kind), written whole through GAMERIGHT_DESIGN_DSN (or the domain layer's DSN — the same shared server; where neither stands in the environment, the deployment's standing env file supplies it).",
            handler="gameright.doc.designdb:design_note",
            args=(
                Arg("piece", help="The piece the note settles or opens: its repo path (e.g. design/signal.md)."),
                Arg("kind", choices=STATEMENT_KINDS, help="The statement's kind."),
                Arg("body", help="The note's text, whole."),
                Arg("standing", choices=("standing", "open", "superseded"), help="The statement's standing (default: standing; a question stands open)."),
                Arg("adoption", choices=ADOPTIONS, help="The statement's adoption naming (statement 112; default: boundary — its change takes effect at the next assembly boundary; immediate names a change whose continued use is itself the harm, its landing firing the interrupt)."),
                Arg("source", help="The record the note came from (e.g. GameRight#2750)."),
                Arg("author", help="The surface dispatching the note (e.g. the GameRight desk)."),
            ),
            access="write",
            posture=stand_down(
                "The design-note dispatch", "its statement-row writes"
            ),
        )
    )

    registry.register(
        Command(
            name="design-fact",
            group="doc",
            help="State or restate one fact record in the design database, in the siblings' form: one section row whole under an establishing statement the route writes in the same act, through GAMERIGHT_DESIGN_DSN (or the domain layer's DSN — the same shared server; where neither stands in the environment, the deployment's standing env file supplies it). The piece must stand and be a fact piece; the record is judged against the fact stratum's standing form and the piece's file's carriage before anything is written; a restatement appends a newer section and names the record it supersedes. The render leg follows in the same act, so the tree's rendered corpus never stands behind the rows.",
            handler="gameright.doc.designdb:design_fact",
            args=(
                Arg("piece", help="The fact piece the record stands on: its repo path (e.g. design/routes.d/doc.yaml)."),
                Arg("key", help="The record's key on its piece: a mapping key, or the [i] key of a list-grained record already standing."),
                Arg("record", help="The record as JSON text, whole."),
                Arg("ordinal", type="int", help="The record's ordinal on its piece (default: a restated record keeps its standing ordinal; a new record appends after the piece's last)."),
                Arg("statement_kind", choices=STATEMENT_KINDS, help="The establishing statement's kind (default: note)."),
                Arg("statement_body", help="The establishing statement's text (default: a mechanical line naming the act)."),
                Arg("source", help="The record the statement came from (e.g. GameRight#2972)."),
                Arg("author", help="The surface stating the fact (e.g. the GameRight desk)."),
                root_arg,
            ),
            access="write",
            posture=stand_down(
                "The design-fact statement", "its section and statement writes and the render that follows"
            ),
        )
    )

    registry.register(
        Command(
            name="design-fold",
            group="doc",
            help="The Document worker's fold (GR #3032): fold one standing statement into the corpus — one section row appended on its piece, established by the statement, its body carried whole under its provenance head (source, author, verbatim origin where relayed; the closed set, nothing beyond) — or, with --floor, fold the unfolded set whole (standing statements on prose pieces at or above the floor, carrying no fold). A statement already folded, not standing, or not standing `standing` is refused in plain words; nothing is written on a refusal.",
            handler="gameright.doc.designdb:design_fold",
            args=(
                Arg("statement", type="int", help="The statement to fold, by its id (the single-fold form)."),
                Arg("floor", type="int", help="Fold the unfolded set from this statement id (the worker's stated seating bound; the set form)."),
                Arg("source", help="Provenance the statement's own row does not carry, read at its origin (e.g. its commissioning card); enters the fold's head only — the statement's row is never edited."),
                Arg("verbatim_origin", help="The statement's verbatim origin where it is a relayed ruling (its commissioning words, quoted); enters the fold's head only."),
            ),
            access="write",
            posture=stand_down(
                "The design fold", "its section-row writes"
            ),
        )
    )

    registry.register(
        Command(
            name="design-cross",
            group="doc",
            help="The crossing: stand a tree's design/ corpus up in the design database — every piece a row by the census's stratum rule, the fact pieces' records crossed whole as section rows, their comment heads lifted to statement rows.",
            handler="gameright.doc.designdb:design_cross",
            args=(root_arg,),
            access="write",
            posture=stand_down(
                "The design crossing",
                "its piece, fact and statement row writes",
            ),
        )
    )

    registry.register(
        Command(
            name="design-protocol-populate",
            group="doc",
            help="The protocol family's population act (GR #3056): write the ten protocol units' stated form into the design database — each unit a piece at protocol/<unit>.md whose sections carry its text, its typed fields as rows (tier, mechanical share, level and owner, artefacts in and out with their successor notes, tooling gaps, tool set, the variants register), and the two standing routings at unit grain with every step required, each stating its level and owner — the harness's own records (level harness, owner GameRight) in this population, a project's records standing under its own instance — restating only what differs, so a run over a standing population writes nothing. The render leg follows in the same act, so the tree's rendered protocol files never stand behind the rows.",
            handler="gameright.doc.designdb:design_protocol_populate",
            args=(root_arg,),
            access="write",
            posture=stand_down(
                "The protocol population", "its piece, row and section writes and the render that follows"
            ),
        )
    )

    registry.register(
        Command(
            name="design-routes-populate",
            group="doc",
            help="The routes family's population act (GR #3063): derive the routes sections whose content is data into the design database's typed routes tables — the doors (design/routes.d/'s pieces: their file, read-when, systems and jobs, the job's uniqueness stated per door), the boot declarations (paths, files, budgets and their sets, requires — the boot section's owner/agents letterhead left standing in the section, never rows), the worktree roles (their units against the protocol family, the trunk's files riding with no unit rows) and routings (their steps as the authored names, never letters), the file components, the gates, and the indexes — from the current fact documents, restating only what differs, so a run over a standing population writes nothing and a door/job lookup answers from rows alone. A routing the two families state two ways is refused in plain words, the disagreement stated, nothing written. The triage weights' table stands in the family as Triage's stated home at zero rows, untouched by this act — no weights stand declared anywhere today, and this act invents none. The render leg follows in the same act, so the tree's rendered corpus never stands behind the rows.",
            handler="gameright.doc.designdb:design_routes_populate",
            args=(root_arg,),
            access="write",
            posture=stand_down(
                "The routes population", "its typed row writes and the render that follows"
            ),
        )
    )

    registry.register(
        Command(
            name="design-state-populate",
            group="doc",
            help="The State schema's population act (GR #3068, Course 4 step 1): stand the state schema in the design database and cross its two standing populations into rows. The firing record crosses at test grain whole from its authored file: the population executes the record's own definitions — the anchor's loader enumeration reproduced in an environment built from the anchor tree (the class-(c) elimination rule's stated source), the appendix's named sets with their evidence, the outside-population set derived from the mining record named at the act — reconciling every derived figure against the file's stated totals per family, and refusing in plain words, nothing written, where the enumeration cannot be reproduced or a figure disagrees. The benchmark results cross from their six files into the typed spine and the per-kind detail tables, reconciled per file by line count. Both legs restate only what differs, so a run over a standing population writes nothing.",
            handler="gameright.doc.designdb:design_state_populate",
            args=(
                root_arg,
                Arg("firings", help="GR #2025's mining record (its firings JSONL): the outside-population set's stated source, named at the act."),
                Arg("work", help="The anchor enumeration's scratch home: its worktree and environment stand there, reused where they stand at the anchor (default: a stated folder under the system temp)."),
            ),
            access="write",
            posture=stand_down(
                "The State population", "its schema stand-up and row writes"
            ),
        )
    )

    registry.register(
        Command(
            name="design-state-area-write",
            group="doc",
            help="Write one editable area's current account in the State schema (GR #3069): the area keyed by its code-map row's slug — the identity that survives restatement — its body stated whole as text and rewritten in place at each write, the last-write moment stamped by the act as the as-of source. The route validates at the write that the slug names a code-map row standing, refusing in plain words where no row names it or the row stands retired; a subject with no code-map row gets its row created first through the code-map route. Through GAMERIGHT_DESIGN_DSN (or the domain layer's DSN — the same shared server; where neither stands in the environment, the deployment's standing env file supplies it).",
            handler="gameright.doc.designdb:design_state_area_write",
            args=(
                Arg("slug", help="The area's key: its code-map row's slug (e.g. design-database)."),
                Arg("body", help="The area's current account, whole, as markdown text."),
            ),
            access="write",
            posture=stand_down(
                "The editable-area write", "its row write"
            ),
        )
    )

    registry.register(
        Command(
            name="design-state-area-read",
            group="doc",
            help="Read the State schema's editable areas at the asking (GR #3069): with --slug, one area whole — its body, the current code-map row it keys on, and its last-write moment; without, every standing area in slug order. An area no worker has written yet is answered in plain words, as is the home standing empty. Through GAMERIGHT_DESIGN_DSN (or the domain layer's DSN — the same shared server; where neither stands in the environment, the deployment's standing env file supplies it).",
            handler="gameright.doc.designdb:design_state_area_read",
            args=(
                Arg("slug", help="The area to read: its code-map row's slug. Omit to read every standing area."),
            ),
            access="read",
        )
    )

    registry.register(
        Command(
            name="design-state-working-course",
            group="doc",
            help="Open a working course's row in the State schema (GR #3070), or restate it in place: its stated key, its title as its own record states it, and its standing (standing or parked). A course is closed by the closure act (design-state-working-close), never restated closed here. Through GAMERIGHT_DESIGN_DSN (or the domain layer's DSN — the same shared server; where neither stands in the environment, the deployment's standing env file supplies it).",
            handler="gameright.doc.designdb:design_state_working_course",
            args=(
                Arg("course", help="The course's key: its stated name (e.g. course-correction-plan)."),
                Arg("title", help="The course's title, as its own record states it."),
                Arg("standing", choices=("standing", "parked"), help="The course's standing (default: standing)."),
            ),
            access="write",
            posture=stand_down(
                "The working-course write", "its row write"
            ),
        )
    )

    registry.register(
        Command(
            name="design-state-working-write",
            group="doc",
            help="Write one working item in the State schema (GR #3070), whole, under its course — or restate the item standing at its place: its section named exactly as the list states it, its account as one markdown body whole (its references stand in its prose, unparsed), its standing carried from the start and restated as the work moves (open, completed, struck, or carried — a carried item names its successor course, which must stand). Its place is its ordinal in its section, stated or the section's next place. Through GAMERIGHT_DESIGN_DSN (or the domain layer's DSN — the same shared server; where neither stands in the environment, the deployment's standing env file supplies it).",
            handler="gameright.doc.designdb:design_state_working_write",
            args=(
                Arg("course", help="The course's key: the course the item serves."),
                Arg("section", help="The item's section, exactly as the list states it (e.g. Building now)."),
                Arg("body", help="The item's account, whole, as markdown text."),
                Arg("standing", choices=("open", "completed", "struck", "carried"), help="The item's standing (default: open)."),
                Arg("ordinal", type="int", help="The item's place within its section (default: the section's next place; a stated place restates the item standing there)."),
                Arg("successor", help="The successor course's key, named on a carried item alone."),
            ),
            access="write",
            posture=stand_down(
                "The working-item write", "its row write"
            ),
        )
    )

    registry.register(
        Command(
            name="design-state-working-read",
            group="doc",
            help="Read the State schema's working state at the asking (GR #3070): with --course, the course's list composed in the files' own form — its row, then its sections and items in standing order; without, every standing course with its item count. A course that does not stand is answered in plain words, as is the home standing empty. Through GAMERIGHT_DESIGN_DSN (or the domain layer's DSN — the same shared server; where neither stands in the environment, the deployment's standing env file supplies it).",
            handler="gameright.doc.designdb:design_state_working_read",
            args=(
                Arg("course", help="The course's key. Omit to read every standing course."),
            ),
            access="read",
        )
    )

    registry.register(
        Command(
            name="design-state-working-close",
            group="doc",
            help="Close a working course in the State schema (GR #3070): the closure act — every item still standing open is resolved by its named disposition, stated as a JSON object keyed by \"Section|ordinal\" with values completed, struck, or carried; a carried item is written as a row under the successor course, both rows naming the successor, before the closing course's rows retire (deletion — the closure's account stands on the course's own record). The whole closure refuses in plain words, nothing deleted, where an open item names no disposition. Through GAMERIGHT_DESIGN_DSN (or the domain layer's DSN — the same shared server; where neither stands in the environment, the deployment's standing env file supplies it).",
            handler="gameright.doc.designdb:design_state_working_close",
            args=(
                Arg("course", help="The course's key: the course to close."),
                Arg("dispositions", help="The open items' dispositions as JSON text, keyed by \"Section|ordinal\" (e.g. {\"Building now|0\": \"completed\", \"Filed and staged|3\": \"carried\"})."),
                Arg("successor", help="The successor course's key, where items carry."),
                Arg("successor_title", help="The successor's title, where the closure opens its row in the act."),
            ),
            access="write",
            posture=stand_down(
                "The working-course closure", "its item resolutions, carried writes and row retirements"
            ),
        )
    )

    registry.register(
        Command(
            name="design-state-working-populate",
            group="doc",
            help="The working state's population act (GR #3070, Course 4 step 3): cross the Course Correction Plan's working list whole from its files (state/course-correction-working-list.md and its section files) into the State schema's working tables — the course row first, stating the plan's standing as parked, then the items of its four item-carrying sections with their sections and order as the files state them, each standing open, its account as one markdown body whole. The files' fifth section (Landed, a past-tense roll-up) crosses in neither form. Restating only what differs: a re-run over a standing population that matches the files writes nothing, and one that differs refuses in plain words. Through GAMERIGHT_DESIGN_DSN (or the domain layer's DSN — the same shared server; where neither stands in the environment, the deployment's standing env file supplies it).",
            handler="gameright.doc.designdb:design_state_working_populate",
            args=(root_arg,),
            access="write",
            posture=stand_down(
                "The working-state population", "its course and item row writes"
            ),
        )
    )

    registry.register(
        Command(
            name="design-state-view",
            group="doc",
            help="Read State's composed view at the asking (GR #3071): with --slug, one area whole — its editable account, the working state standing against it (the items naming it in their own prose, carried whole at their own grain, the naming stated as a naming), the derivations over its terrain (the firing standings for the suite its system names, where that join stands; the benchmark family's standings at their own subject grain), its divergence rows beside the accounts they judge, and the as-of moment on its face — the latest stamp among the sources composed, each source's own stamp stated beside its part. Without --slug, the glance: the whole standing set rendered in the retired hand table's successor form (area | stands now | divergence), authored nowhere, rendered at the asking. Through GAMERIGHT_DESIGN_DSN (or the domain layer's DSN — the same shared server; where neither stands in the environment, the deployment's standing env file supplies it).",
            handler="gameright.doc.designdb:design_state_view",
            args=(
                Arg("slug", help="The area to compose: its code-map row's slug. Omit for the glance over the whole standing set."),
            ),
            access="read",
        )
    )

    registry.register(
        Command(
            name="design-state-divergences",
            group="doc",
            help="Read the State schema's divergence derivation at the asking (GR #3071) — the whole of the currency question (statement 113), standing as views in the state schema: at area grain, one row per area where State's account and Design's record disagree in the typed facts that stand (the design record moved after the account's last write; an account standing for an area whose row stands retired), each row carrying both sides' standings and moments and its ground in words; at step grain, statement 121's comparison read in place — the stated routing steps against the layer's worker record, one row per (stated job, step) where they disagree, in the statement's own terms. An area with no row reads current, stated as the derivation's answer, never as a silence; a job stating no routing stands outside the step grain — the absence of a stated pattern is not a divergence. Through GAMERIGHT_DESIGN_DSN (or the domain layer's DSN — the same shared server; where neither stands in the environment, the deployment's standing env file supplies it).",
            handler="gameright.doc.designdb:design_state_divergences",
            args=(
                Arg("slug", help="The area to read: its code-map row's slug. Omit to read every standing divergence at both grains."),
            ),
            access="read",
        )
    )

    registry.register(
        Command(
            name="design-codemap-populate",
            group="doc",
            help="The codemap family's population act (GR #3065): the crossing's seed act — derive the code-map's rows from the tree's fragments (design/code-map-rows.md's head and design/code-map-rows.d/'s fragments, through the standing composition, its refusals carrying whole) into the design database's typed codemap tables: one append-only row per system keyed by its slug, the system cell authored whole, its paths as child rows (the tick as authored, its resolved path by the standing parse, the separator following it in the cell), the head piece's text restated from its file as a section on the piece, and the fragment pieces' registrations retired in the same act (a standing change, never a delete). Restating only what differs, so a run over a standing population writes nothing; where the tree's fragments do not stand, the act refuses in plain words — the seed derives from the fragments or not at all. Door and jobs are not populated: they derive at read through the routes family's join. The render leg follows in the same act, so the tree's rendered corpus never stands behind the rows.",
            handler="gameright.doc.designdb:design_codemap_populate",
            args=(root_arg,),
            access="write",
            posture=stand_down(
                "The codemap population", "its typed row writes, its head section and registration standings, and the render that follows"
            ),
        )
    )

    registry.register(
        Command(
            name="design-codemap-restate-head",
            group="doc",
            help="The codemap head piece's restatement leg (GR #3101; the SQL Design desk's verdict on GR #3224, Beautiful): restate the code-map rows' head text whole in the design database — design/code-map-rows.md's piece, its head section — under an establishing settlement the route writes in the same act: the fact route's two-row discipline one stratum over, standing beside the family's population act, not inside code-map patch (patch is the row write, and the head is not a row). The caller's statement body stands primary; where none is named, a mechanical body names the act and its commissioning card (--card), and an act naming neither is refused in plain words. A stated text equal to the standing head writes nothing. The render leg follows in the same act, so the tree's rendered corpus never stands behind the rows. Through GAMERIGHT_DESIGN_DSN (or the domain layer's DSN — the same shared server; where neither stands in the environment, the deployment's standing env file supplies it).",
            handler="gameright.doc.designdb:design_codemap_restate_head",
            args=(
                Arg("text", help="The restated head text, whole."),
                Arg("statement_body", help="The establishing settlement's text (default: a mechanical line naming the act and its commissioning card, --card)."),
                Arg("card", help="The act's commissioning card (e.g. GameRight#3101): named in the mechanical statement body where no --statement-body stands."),
                Arg("source", help="The record the statement came from (e.g. GameRight#3101)."),
                Arg("author", help="The surface restating the head (e.g. the GameRight desk)."),
                root_arg,
            ),
            access="write",
            posture=stand_down(
                "The codemap head restatement", "its statement and section writes and the render that follows"
            ),
        )
    )

    registry.register(
        Command(
            name="design-render",
            group="doc",
            help="The render leg: write the tree's fact files, its protocol pieces' files, the code-map rows' head file where its family stands, and design/design-snapshot.json from the design database (one direction — the database authors, the docs render). With --check, write nothing and fail naming every file whose records or text differ from its rows'.",
            handler="gameright.doc.designdb:design_render",
            args=(
                root_arg,
                Arg("check", kind="flag", help="Check only: report drift between the rows and the standing files; write nothing."),
            ),
            access=lambda a: not flag(a, "check"),
            posture=read_form(
                (("check", True),),
                "the drift check, nothing written",
                specimens=({}, {"check": True}),
            ),
        )
    )


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_designdb
