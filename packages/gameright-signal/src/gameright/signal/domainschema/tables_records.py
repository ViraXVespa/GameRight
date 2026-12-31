from __future__ import annotations
from .vocabulary import FIGURE_FLAGS, _IDENTITY, _PERIOD


_TABLES_PART_3 = (
    {
        "name": "flag_stops",
        "columns": (
            ("id", _IDENTITY),
            ("worker_id", "BIGINT NOT NULL REFERENCES workers(id)"),
            ("species", "TEXT NOT NULL"),
            ("act", "TEXT NOT NULL DEFAULT ''"),
            ("tree", "TEXT NOT NULL DEFAULT ''"),
            ("stopped_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("cleared_at", "TIMESTAMPTZ"),
            ("clearance", "TEXT"),
            ("owner_word", "TEXT"),
        ),
        "constraints": (
            "CHECK (cleared_at IS NULL OR cleared_at >= stopped_at)",
        ),
        "twin": False,
    },
    {
        "name": "samples",
        "columns": (
            ("id", _IDENTITY),
            ("at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("viewers", "INTEGER"),
            ("desks", "INTEGER"),
            ("workers", "INTEGER"),
            ("users", "INTEGER"),
        ),
        "constraints": (),
        "twin": False,
    },
    {
        # The host-load series (GR #2788): one row per
        # minute from the VM deployment's sampler — the
        # host's three load averages and the standing
        # workers count at the same moment, so each row
        # prices its own traffic. The boot stamp bounds
        # one machine's span inside the series: a VM
        # replacement changes it, and a read crosses
        # the change knowingly instead of mixing two
        # machines' loads into one day. Written once,
        # never rewritten; no twin — the rows are a
        # record, not a standing state. The CPU Audit
        # (GR #2711) established the layer carried no
        # load figure at all before this table; its
        # retention stands under GR #1760's open
        # history question, as the samples series'
        # does.
        "name": "host_samples",
        "columns": (
            ("id", _IDENTITY),
            ("at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("host", "TEXT NOT NULL"),
            ("boot", "TEXT NOT NULL"),
            ("load1", "DOUBLE PRECISION NOT NULL"),
            ("load5", "DOUBLE PRECISION NOT NULL"),
            ("load15", "DOUBLE PRECISION NOT NULL"),
            ("workers_standing", "INTEGER NOT NULL"),
        ),
        "constraints": (),
        "twin": False,
    },
    {
        # The serve's access record (GR #2760): one
        # row per verified act on the routes the layer
        # recorded nowhere — a publication, a
        # deliveries read, a claims read, a signed
        # state read — naming the route in its closed
        # vocabulary, the presenting surface's
        # verified key, and the moment, with the
        # publication's event type carried as the
        # row's detail. The record is the publisher
        # stamp's home: a publication's acts land on
        # rows other writers rewrite across their
        # lives, so the stamp stands on the
        # publication's own record, in the form
        # surface_observations stands for movements.
        # The serve writes it best-effort at the
        # act's own point — the record is a log,
        # never a gate on the act it records.
        # Written once, never rewritten; no twin —
        # the rows are a traffic record, not a
        # standing state, and their retention stands
        # under GR #1760's open history question, as
        # host_samples' does.
        "name": "serve_access",
        "columns": (
            ("id", _IDENTITY),
            ("at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("surface", "TEXT NOT NULL"),
            ("route", "TEXT NOT NULL"),
            ("detail", "TEXT NOT NULL DEFAULT ''"),
        ),
        "constraints": (
            "CHECK (route IN ('publish', 'deliveries-read',"
            " 'claims-read', 'state-read'))",
        ),
        "twin": False,
    },
    {
        # The enrolment's derived record (GR #2851):
        # one row per enrolment moment of a surface —
        # enrolled, renewed, expired, revoked — each
        # derived from a primary record and stating
        # the moment that record carries, never the
        # derivation's own clock: the registry leg is
        # stamped by the registry's own acts in their
        # transaction (source 'registry'), and the
        # store leg derives from the surface store's
        # standings on its own host — its credential
        # record's write moment and standing expiry,
        # read for those standings alone, never a
        # token value (source 'surface-store'). The
        # source key dedupes a derivation re-run, as
        # surface_observations' key dedupes the
        # Monitor's. Written once, never rewritten;
        # no twin — the rows are a record, not a
        # standing state. A moment no primary record
        # carries stands nowhere here either: the
        # record states only what its sources state
        # (the pre-record silence stands filed as
        # GR #2853).
        "name": "surface_enrolments",
        "columns": (
            ("id", _IDENTITY),
            # The enrolment record keys on the registry
            # row in fact (rebuild Step 6a, GR #2986):
            # enrollment is per instance, and the
            # record's surface is the instance's key.
            # The foreign key itself joins deferred, in
            # the enrollment-grain migration fragment —
            # this table's part stands before the
            # surfaces part, the surface-relations
            # fragment's own ground.
            ("surface", "TEXT NOT NULL"),
            ("standing", "TEXT NOT NULL"),
            ("at", "TIMESTAMPTZ NOT NULL"),
            ("source", "TEXT NOT NULL"),
            ("source_key", "TEXT NOT NULL UNIQUE"),
        ),
        "constraints": (
            "CHECK (standing IN ('enrolled', 'renewed',"
            " 'expired', 'revoked'))",
            "CHECK (source IN ('registry', 'surface-store'))",
        ),
        "twin": False,
    },
    {
        # The livestream condensation's output in its
        # own table, read by the page in place of the
        # source rows (GR #1730's direction). The figures
        # live here as a flags value on the row — the
        # closed set above, enforced by the CHECK — and
        # the figures accounting is a count over the rows
        # carrying a value. There is no figure table.
        "name": "sanitized_texts",
        "columns": (
            ("id", _IDENTITY),
            ("source_ref", "TEXT NOT NULL"),
            ("body", "TEXT NOT NULL"),
            ("flags", "TEXT[] NOT NULL DEFAULT '{}'"),
            ("created_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
        ),
        "constraints": (
            "CHECK (flags <@ ARRAY["
            + ", ".join(f"'{flag}'" for flag in FIGURE_FLAGS)
            + "]::text[])",
        ),
        "twin": False,
    },
    {
        # The outbox — the one event-shaped table, and a
        # queue, not a record: rows written in the same
        # transaction as the work they announce, relayed,
        # marked delivered, deletable. Built because the
        # design's settled mechanism names it; it stands
        # questioned with its two siblings on the card's
        # face, as the module head records. The ask
        # (GR #2448): what the delivery asks its
        # addressed surface to take up, in plain words —
        # NULL carries the notice form, a delivery that
        # asks for nothing and is filed quietly by
        # design; standing rows stand ask-less as
        # history.
        "name": "deliveries",
        "columns": (
            ("id", _IDENTITY),
            ("desk", "TEXT NOT NULL"),
            # The sender (GR #2271, slice 1): the
            # surface speaking, as a surfaces-table
            # key — never free text. The column stands
            # plain here and its reference joins
            # deferred (the surfaces table stands in a
            # later part), carried by the tail's
            # delivery-sender fragment. Rows written
            # before the sender stood, and the
            # machinery's derived rows, stand
            # sender-less: history, in the crossing's
            # form.
            ("sender", "TEXT"),
            # The addressee (GR #2271, slice 2): the
            # enrolled surface or persona key the
            # delivery addresses, standing beside the
            # sender — the write resolves it against
            # the surfaces table to the row's desk, the
            # routing resolution, and a key that does
            # not stand enrolled is refused whole. The
            # column stands plain here and its
            # reference joins deferred with the
            # sender's, carried by the tail's address
            # fragment. Rows written by the desk form,
            # and the machinery's derived rows, stand
            # address-less: the crossing's form.
            ("addressee", "TEXT"),
            ("kind", "TEXT NOT NULL"),
            ("summary", "TEXT NOT NULL DEFAULT ''"),
            ("ask", "TEXT"),
            ("refs", "JSONB NOT NULL DEFAULT '{}'::jsonb"),
            ("created_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("delivered_at", "TIMESTAMPTZ"),
        ),
        "constraints": (),
        "twin": False,
    },
    {
        # The orchestrator's wake surface (GR #1855):
        # one row per event of the classes main's job
        # turns on, written by the occasioning write in
        # its own transaction — the rows are the record
        # each wake ends in, and the wake itself is the
        # NOTIFY the write fires on the wake channel
        # (domainwake). Append-shaped in the relay
        # entries' form, no twin: a row closes on itself,
        # by its disposition — acted, or no-act with its
        # reason — the disposition triple standing or
        # falling together as the claim pair does, and a
        # no-act without its reason refused here. The
        # row names its subject by the foreign key its
        # class carries, exactly one: a card event its
        # issue, an outside opening its pull request, a
        # stop its worker (a relay stop its entry
        # beside the worker), an unrefilled seat the
        # worker whose finish freed it, a grouping's
        # discharge its umbrella issue (GR #1890).
        "name": "wake_entries",
        "columns": (
            ("id", _IDENTITY),
            ("kind", "TEXT NOT NULL"),
            ("subject", "TEXT NOT NULL DEFAULT ''"),
            ("issue_id", "BIGINT REFERENCES issues(id)"),
            ("pull_request_id", "BIGINT REFERENCES pull_requests(id)"),
            ("worker_id", "BIGINT REFERENCES workers(id)"),
            ("relay_id", "BIGINT REFERENCES relay_entries(id)"),
            ("refs", "JSONB NOT NULL DEFAULT '{}'::jsonb"),
            ("entered_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("disposition", "TEXT"),
            ("disposition_reason", "TEXT NOT NULL DEFAULT ''"),
            ("disposed_at", "TIMESTAMPTZ"),
        ),
        "constraints": (
            "CONSTRAINT wake_entries_kind_check"
            " CHECK (kind IN ('blocker-card', 'outside-pr',"
            " 'worker-stopped', 'seat-unrefilled',"
            " 'grouping-discharged', 'standing-condition',"
            " 'principal-comment', 'claim-refused'))",
            "CONSTRAINT wake_entries_object_check"
            " CHECK (num_nonnulls(issue_id, pull_request_id,"
            " worker_id) = 1 OR (kind = 'standing-condition'"
            " AND num_nonnulls(issue_id, pull_request_id,"
            " worker_id) <= 1))",
            "CHECK (disposition IS NULL OR"
            " disposition IN ('acted', 'no-act'))",
            "CHECK ((disposition IS NULL) = (disposed_at IS NULL))",
            "CHECK (disposition <> 'no-act'"
            " OR length(disposition_reason) > 0)",
        ),
        "twin": False,
    },
    {
        # The assignment record's shadow half (GR
        # #1187, slice S1): one row per shadow
        # computation — a named draw behaviour's
        # would-be seating, computed by the refill
        # consumer at a finish it answers, under a
        # savepoint it always rolled back, so no claim,
        # worktree, Job, or delivery of the computation
        # stands anywhere; the row is the computation's
        # only standing write. The pick and the leg
        # stand or fall together, as the claim pair
        # does: a seating's account in the pick, or the
        # leg in the assignment act's own vocabulary
        # with the member it names. The grading is the
        # row's second half, landed against the next
        # seating that stands for the desk: its class,
        # its words, and its moment, the triple
        # standing or falling together likewise. The
        # grading updates the row, so the twin stands
        # beside it, as it stands beside every row the
        # layer rewrites.
        "name": "assignment_shadow",
        "columns": (
            ("id", _IDENTITY),
            ("experiment", "TEXT NOT NULL"),
            ("desk", "TEXT NOT NULL DEFAULT ''"),
            ("freed_worker_id", "BIGINT REFERENCES workers(id)"),
            ("seat_worker_id", "BIGINT REFERENCES workers(id)"),
            ("grouping_issue_id", "BIGINT REFERENCES issues(id)"),
            ("member_issue_id", "BIGINT REFERENCES issues(id)"),
            ("pick", "JSONB"),
            ("leg", "TEXT"),
            ("computed_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("grade", "TEXT"),
            ("grade_detail", "TEXT NOT NULL DEFAULT ''"),
            ("graded_at", "TIMESTAMPTZ"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (
            "CHECK (num_nonnulls(pick, leg) = 1)",
            "CHECK ((grade IS NULL) = (graded_at IS NULL))",
        ),
        "twin": True,
    },
    {
        # The Surface Monitor's derived movements
        # (GR #1957): one row per movement, keyed by
        # the Monitor's own source key — the same
        # movement derived by two polls, or by the
        # Monitor and the runtime adapter's observed
        # path, lands once, as the journal's dedupe
        # landed it once. The worker is the Monitor's
        # key (the session the spawn record joined),
        # not a workers-table row: observation precedes
        # any seating record, and the read layer joins
        # the two by name where a surface draws them
        # together. Written once, never rewritten.
        "name": "surface_observations",
        "columns": (
            ("id", _IDENTITY),
            ("worker", "TEXT NOT NULL"),
            ("kind", "TEXT NOT NULL"),
            ("summary", "TEXT NOT NULL DEFAULT ''"),
            ("label", "TEXT NOT NULL DEFAULT ''"),
            ("desk", "TEXT NOT NULL DEFAULT ''"),
            ("issue_ref", "TEXT NOT NULL DEFAULT ''"),
            ("occurred_at", "TIMESTAMPTZ NOT NULL"),
            ("source_key", "TEXT NOT NULL UNIQUE"),
            ("observed_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
        ),
        "constraints": (
            "CHECK (kind IN ('started', 'finished',"
            " 'activity', 'screen'))",
        ),
        "twin": False,
    },
    {
        # The schema's own standing record (GR #2048):
        # one row, written by the apply itself in the
        # apply's own transaction — the fingerprint of
        # the statements the database last adopted, the
        # statement count, and the moment. The read
        # layer's conditions picture the row when its
        # fingerprint differs from the fingerprint the
        # deployed code carries: a schema amendment
        # landed but unadopted, standing as a condition
        # rather than surfacing as a surprise. No twin
        # stands beside it: the row is a standing
        # record, updated in place at each adoption;
        # the adoptions' history is the deployment
        # record's own (the update cycle's acts), not a
        # second truth in the schema.
        "name": "schema_standings",
        "columns": (
            ("id", "BIGINT PRIMARY KEY"),
            ("statements_hash", "TEXT NOT NULL"),
            ("statements", "INTEGER NOT NULL"),
            ("applied_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
        ),
        "constraints": (
            "CHECK (id = 1)",
        ),
        "twin": False,
    },
    {
        # The deployment cycle's own standing record
        # (GR #2255): one row, written by the cycle
        # itself in its completion act — the moment
        # the cycle last completed, its result word,
        # and the head it carried. The read layer's
        # conditions picture the row when its moment
        # ages past the cycle's bound: a cycle that
        # stops completing derives a condition while
        # it is happening, not at the next human read
        # of its log. No twin stands beside it, on
        # schema_standings' reasoning: the row is a
        # standing record, updated in place at each
        # completion; the completions' history is the
        # deployment record's own (the update log),
        # not a second truth in the schema. The
        # failure run's clock stands beside the
        # completion's own fields (GR #2345): the
        # moment the standing run of failed
        # completions began, held while the run
        # stands and cleared by a completion that
        # does not fail — the read layer's failing
        # species ages that moment, since a failing
        # cycle refreshes its completion's moment
        # forever and the completion alone can
        # never age.
        "name": "deployment_cycle_standings",
        "columns": (
            ("id", "BIGINT PRIMARY KEY"),
            ("completed_at", "TIMESTAMPTZ NOT NULL"),
            ("result", "TEXT NOT NULL"),
            ("head", "TEXT"),
            ("failed_since", "TIMESTAMPTZ"),
        ),
        "constraints": (
            "CHECK (id = 1)",
        ),
        "twin": False,
    },
)


_TABLES_PART_8 = (
    {
        # The private sphere's marks (GR #2793): one
        # row per name a dispatch marked private, in
        # the dispatch's own act — the worker name the
        # dispatch emits under, and the seat's agent id
        # where its started record states it, the two
        # names the ingestion paths key differently
        # standing as two rows of one mark (one
        # marked_at, one stating desk). The row carries
        # no content of the session: a name, a moment,
        # a desk — the minimum the paths' checks read.
        # Every landing point reads this table before
        # it lands a worker's standing (the write side's
        # worker events, the Monitor sink's movements),
        # and the read layer's composed standings
        # exclude a name whose mark stands at or before
        # its earliest evidence — the mark governs what
        # enters from the marked dispatch forward, and
        # a name whose evidence predates its mark is
        # pre-mark history the mark does not reach. No
        # twin stands beside it: a mark is a standing
        # record that does not change once written —
        # there is no unmark act; a dispatch that
        # should not have been private is a new
        # dispatch, not a retraction.
        "name": "private_marks",
        "columns": (
            ("id", _IDENTITY),
            ("name", "TEXT NOT NULL UNIQUE"),
            ("marked_at", "TIMESTAMPTZ NOT NULL"),
            ("desk", "TEXT NOT NULL DEFAULT ''"),
        ),
        "constraints": (),
        "twin": False,
    },
)
