from __future__ import annotations

"""- **The Document worker (GR #3032)** — the design
  corpus's fold, standing as a consumer. A design
  statement is a settlement dispatched before its
  piece's prose carries it; the fold is the act that
  carries it in — one section row on the statement's
  piece, established by the statement, its provenance
  carried in the fold's head. The worker is
  lightweight and protocol-scoped by design
  (statements 69/70): it wakes on the design schema's
  own notice channel, ``gameright_design`` — never a
  timer — and its areas are the design corpus's
  pieces, keyed by the statement's own piece (the
  area identity of statements 63/64).

  The notice is only the trigger: each cycle re-reads
  the unfolded set whole — standing statements on
  prose pieces at or above the worker's stated floor,
  carrying no fold — and folds what stands, each fold
  in its own transaction, through the fold route
  (gameright-doc's ``designdb.fold``, the SQL Design
  desk's verdicted writer on GR #3032). The route's
  acts are handed in at construction: this package
  requires only gameright-core and imports nothing of
  gameright-doc — the deployment's runner composes
  the two, as the estate's runners compose their
  consumers. A unit double stands in the same place
  in the consumer's specimens.

  The floor is stated data, carried at seating: the
  first statement of the population the fold's
  absence was named on (GR #3032's census — statement
  103, the first dispatched after the design-notice
  build landed). Statements below it stand carried by
  their era's forms and are not this worker's set;
  fact pieces' statements travel the fact route,
  never this one. The set's drain is the cycle's
  completion: the fold's own section write fires the
  sections notice, the wake it raises re-reads the
  set, and the set stands drained — the no-loop
  property is the read's, not a guard's: a folded
  statement carries its fold, so it never re-enters
  the set.

  Provenance the statements' own rows do not carry —
  a silent source, a relayed ruling's verbatim
  origin — is handed in at construction as the
  seating's stated data, read at the statements'
  origins (their commissioning cards' faces); it
  enters the folds' heads only, never the statements'
  rows.
"""
from .notices import DESIGN, WakeReread
from .results import DocumentResult


class DocumentConsumer(WakeReread):
    """The Document worker's cycle: on a design
    notice, fold the unfolded set whole.

    The fold route's two acts are handed in at
    construction, in gameright-doc's
    ``designdb.fold`` forms: ``read_set`` (the
    unfolded set's read — ``unfolded_statements``)
    and ``fold`` (one statement's fold —
    ``fold_statement``, called with the acting
    connection, the statement's id, and the
    provenance the seating supplies for it). The
    cycle reads the set through the route's own
    definition, never a second one composed here.
    """

    CHANNELS = (DESIGN,)

    CONNECTION_NAME = "consumer-document"

    def __init__(self, listener_db, db, *, fold, read_set,
                 floor_id, provenance=None, connect=None):
        super().__init__(listener_db, db, connect=connect)
        self._fold = fold
        self._read_set = read_set
        self._floor_id = floor_id
        self._provenance = provenance or {}

    def _act(self, notices, dead):
        # The grain is the statement (the wiring
        # consumer's per-trigger form, GR #2867): the
        # set is enumerated under a read that commits
        # first, and each fold runs in its own
        # transaction — a refusal names its statement
        # and never takes the cycle's other folds down
        # with it.
        result = DocumentResult(dead_letters=list(dead))
        standing = self._read_set(self.db, floor_id=self._floor_id)
        self.db.commit()
        for row in standing:
            statement_id = row["id"]
            supplied = self._provenance.get(statement_id, {})
            try:
                landed = self._transact(
                    lambda statement_id=statement_id,
                    supplied=supplied: self._fold(
                        self.db,
                        statement_id,
                        source=supplied.get("source"),
                        verbatim_origin=supplied.get(
                            "verbatim_origin", ""),
                    )
                )
            except Exception as exc:
                result.refused.append((statement_id, str(exc)))
                continue
            result.folded.append(
                (statement_id, landed["piece"], landed["section"]))
        return result
