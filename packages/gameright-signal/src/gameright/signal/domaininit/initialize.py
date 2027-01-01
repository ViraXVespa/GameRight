from __future__ import annotations
from .. import domainschema
from ..githubadapter import AdapterConfig, parse_ts
from .corpus import CorpusFetcher, DomainInitError
from .pull import (
    _iso, pull_board_relations, pull_corpus, pull_entryless_landings,
    pull_open_set, pull_undated, read_divergent_numbers,
    read_divergent_relations, read_entryless_landings, read_open_numbers,
    read_standing_relations, read_undated_numbers, read_watermark,
)
from .populate import (
    complete_divergence, complete_heal, complete_landings,
    complete_relations, divergence_reconciliation, gap_reconciliation,
    heal_reconciliation, landings_reconciliation, populate,
    relations_reconciliation,
)
from .manifest import manifest_for


def names_domain_database(ref: str) -> bool:
    """Whether a reference names the domain layer's
    database: a PostgreSQL DSN in either of psycopg's
    forms — a ``postgres://``/``postgresql://`` URI, or
    a keyword conninfo opening with a known assignment
    — read from the reference alone, by the package's
    own standing classifier (``journal_backend_for``,
    the verdict the domain surfaces read references
    with: setup refuses a non-Postgres DSN by it, and
    the typed store refuses a non-Postgres reference
    by it). A file path, the form another store's
    reference takes, names one of those stores instead
    and names nothing here. The eligibility is stated
    in the domain layer's own terms: the question is
    what the reference names, not which store some
    other layer would choose for it — and not whether
    the driver stands in this install. An absent
    driver is the connect call's refusal to state, in
    its own words; an eligibility read that borrows
    the driver's parser answers False for every
    reference where the driver is absent, and the
    refusal that speaks blames a DSN that stands good
    (GR #3076)."""
    if not ref or not str(ref).strip():
        return False
    from ..journal import journal_backend_for

    return journal_backend_for(str(ref)) == "postgres"


def initialize(db, repo: str, fetcher: CorpusFetcher, *,
               config: AdapterConfig | None = None,
               catch_up: bool = False, full: bool = False) -> dict:
    """The initialization act for one repo: stand the
    schema, then populate — unless the repo already
    stands populated and neither operator act was
    directed, in which case name the standing state and
    pull nothing. The operator's two acts on a standing
    repo are distinct and name themselves: ``catch_up``
    is the outage case in its watermark form (GR #1802)
    — the gap pull under the standing corpus's
    watermark, carrying the undated heal beside it
    (GR #1917): the rows standing without their
    stamps are re-read by number in the same act,
    the bound being unable to reach them — and the
    divergence leg beside that (GR #2478): a lost
    delivery's transition, its stamp fallen behind
    the standing maximum once later traffic lands,
    is read as divergence against the board's open
    set and landed in the same act, the bound being
    unable to ask for it — and
    ``full`` is the full re-pull, the
    reconciliation of last resort, which lands the
    corpus whole. Returns the manifest (``act``:
    ``initialized``, ``caught-up``, ``full-repull``, or
    ``already-populated``)."""
    domainschema.apply_schema(db)
    if catch_up and full:
        raise DomainInitError(
            "the two operator acts are distinct: --catch-up is "
            "the watermark form and --full the re-pull of last "
            "resort — name one, not both")
    owner, _, name = repo.partition("/")
    row = db.execute(
        "SELECT (SELECT count(*) FROM issues i JOIN repositories r"
        " ON r.id = i.repository_id WHERE r.owner = %s AND r.name = %s)",
        (owner, name)).fetchone()
    standing = int(row[0]) if row else 0
    if standing and not catch_up and not full:
        return {
            "repo": repo, "act": "already-populated",
            "issues_rows": standing,
            "note": ("the repo already stands populated; no pull "
                     "was made — this act does not re-pull a "
                     "standing server. The catch-up form (signal "
                     "populate --catch-up) pulls on the operator's "
                     "word when an outage gap stands."),
        }
    if standing and catch_up:
        watermark = read_watermark(db, repo)
        if watermark is None:
            raise DomainInitError(
                f"no watermark stands for {repo}: the standing "
                "corpus carries no updated_at — it landed before "
                "the tables carried the fact (GR #1802) — so the "
                "catch-up has no bound to pull under and does not "
                "guess one. The cure is the full re-pull (signal "
                "populate --full), which lands the corpus whole, "
                "its updated_at with it; the watermark stands "
                "from that landing.")
        since = _iso(watermark)
        # The undated heal's eligibility is read
        # beside the watermark (GR #1917): the rows
        # standing without their stamps, which no
        # bound can reach — the bound asks for
        # records by their true stamps, and a missing
        # stamp is the one key it cannot match. The
        # eligible records are re-read by number and
        # land in the one populate, beside the gap's.
        eligible = read_undated_numbers(db, repo)
        pull = pull_corpus(repo, fetcher, since=since)
        gap_issues = pull["issues"]
        heal_pull = pull_undated(repo, fetcher, eligible)
        # The divergence leg's read (GR #2478): the
        # board's open set against the standing rows.
        # A delivery lost to a dead serve leaves its
        # transition's stamp behind the standing
        # maximum the moment later traffic lands, so
        # the bound cannot ask for it — the leg reads
        # the divergence itself instead: the numbers
        # the board holds open that the tables hold
        # stale or not at all, and the numbers the
        # tables hold open that the board's set does
        # not carry. The board-open divergent land
        # from the set's own records; the standing-open
        # divergent are re-read by number, in the
        # undated heal's read form. A number a sister
        # leg already carries is not carried twice.
        standing_open = read_open_numbers(db, repo)
        open_pull = pull_open_set(repo, fetcher)
        board_open = open_pull["issues"]
        carried = {int(item["number"]) for item in gap_issues}
        carried.update(int(item["number"])
                       for item in heal_pull["issues"])
        divergent = [n for n in read_divergent_numbers(
            db, repo, board_open) if n not in carried]
        board_by_number = {int(item["number"]): item
                           for item in board_open}
        div_records = [board_by_number[n] for n in divergent
                       if n in board_by_number]
        div_reread = pull_undated(
            repo, fetcher,
            [n for n in divergent if n not in board_by_number])
        div_records = div_records + div_reread["issues"]
        # The relations leg's read (GR #2870): the
        # board's parentage against the standing rows.
        # A sub-issue relation's delivery can be
        # refused by a dead serve and is never
        # redelivered, and no bound or state read can
        # state the relation — it stands in no corpus
        # record — so the leg reads the relation
        # itself, from the board's own sub-issue
        # lists, for the parents either standing
        # names. The landing leg's eligibility (GR
        # #2869) is read beside it: the merged pull
        # requests standing entry-less inside the
        # link's era, whose re-read — body and
        # commits — the leg's pull makes below.
        standing_parented = len(read_standing_relations(db, repo))
        relations_pull = pull_board_relations(
            db, repo, fetcher, board_open)
        board_relations = relations_pull["relations"]
        divergent_relations = read_divergent_relations(
            db, repo, board_relations, relations_pull["parents_read"])
        landing_eligible = read_entryless_landings(db, repo)
        landings_pull = pull_entryless_landings(
            repo, fetcher, landing_eligible["numbers"])
        pull["issues"] = gap_issues + heal_pull["issues"] + div_records
        pull["requests"] = (pull["requests"] + heal_pull["requests"]
                            + open_pull["requests"]
                            + div_reread["requests"]
                            + relations_pull["requests"]
                            + landings_pull["requests"])
        counts = populate(db, repo, pull, config=config)
        complete_heal(db, repo, heal_pull["issues"])
        complete_divergence(db, repo, div_records)
        relation_records = dict(relations_pull["records"])
        for item in pull["issues"]:
            relation_records.setdefault(
                int(item["number"]), item)
        complete_relations(
            db, repo, board_relations, divergent_relations,
            relation_records, config=config)
        landing_completion = complete_landings(
            db, repo, landings_pull["landings"], config=config)
        return manifest_for(
            repo, {**pull, "issues": gap_issues}, counts,
            act="caught-up",
            bound={"form": "watermark", "watermark": since,
                   "since": since},
            gap=gap_reconciliation(
                db, repo, {**pull, "issues": gap_issues}),
            heal=heal_reconciliation(
                db, repo, eligible, heal_pull["absent"],
                len(heal_pull["issues"])),
            divergence=divergence_reconciliation(
                db, repo, board_open, divergent, div_reread["absent"],
                len(div_reread["issues"]), len(standing_open)),
            relations=relations_reconciliation(
                db, repo, board_relations,
                relations_pull["parents_read"], divergent_relations,
                relations_pull["absent"], standing_parented,
                len(relations_pull["parents_read"])),
            landings=landings_reconciliation(
                db, repo, landing_eligible["numbers"],
                landings_pull["absent"], landing_completion,
                eligible_total=landing_eligible["eligible_total"]))
    pull = pull_corpus(repo, fetcher)
    counts = populate(db, repo, pull, config=config)
    return manifest_for(repo, pull, counts,
                        act="full-repull" if standing else "initialized")


def apply_read_layer_or_refuse(db) -> None:
    """The initialization's read-layer step, with its
    one named refusal. The read layer is part of the
    initialization, not a later act (GR #1769): the
    prepared presentation state is what the serve's
    state poll answers from, so the setup act stands it
    before any serve starts; applying it is idempotent
    in domainread's own form (views replaced,
    materialized views created once and refreshed, the
    refresh recorded).

    The refusal: a database a journal has opened
    carries the journal's projection standing as tables
    under the read layer's own view names — the two
    layers claim the same names in one schema, the
    collision GR #1769's cutover found — and the read
    layer cannot stand over them. That state is met in
    plain words, never as the driver's raw error: the
    domain layer's home is a database the journal does
    not stand in, as the cutover left the live
    deployment's. The schema and any population already
    landed stand landed; the act completes on the
    domain layer's own database."""
    from .. import domainread

    try:
        domainread.apply_read_layer(db)
    except Exception as exc:
        import psycopg

        if isinstance(exc, psycopg.errors.WrongObjectType):
            raise DomainInitError(
                "the read layer cannot stand on this database: "
                f"{exc} — a journal has opened this database and "
                "its projection stands under the read layer's "
                "names (the two layers claim the same names in "
                "one schema, GR #1769). The domain layer's home "
                "is a database the journal does not stand in; "
                "the schema and any population above stand "
                "landed, and this act completes on the domain "
                "layer's own database.") from exc
        raise
