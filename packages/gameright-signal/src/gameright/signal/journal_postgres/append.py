from __future__ import annotations
import json
from ..envelope import Event, UnknownSchema
from ..journal import (
    GENESIS,
    HEALTH_ADVANCE_BUDGET,
    AppendResult,
    ChainFrontier,
    HealthResult,
    ReadResult,
    VerifyResult,
    _chain,
)
from .vocabulary import APPEND_LOCK_KEY, NOTIFY_CHANNEL


class PostgresAppend:
    def append(self, event: Event) -> AppendResult:
        return self._run(lambda db: self._append_once(db, event))

    def _append_once(self, db, event: Event) -> AppendResult:
        try:
            db.execute("SELECT pg_advisory_xact_lock(%s)", (APPEND_LOCK_KEY,))
            existing = db.execute(
                "SELECT seq FROM events WHERE dedupe_key = %s", (event.dedupe_key,)
            ).fetchone()
            if existing is not None:
                db.commit()
                return AppendResult(int(existing[0]), False)
            head = db.execute(
                "SELECT chain FROM events ORDER BY seq DESC LIMIT 1"
            ).fetchone()
            chain = _chain(head[0] if head else GENESIS, event)
            seq = db.execute(
                "INSERT INTO events (event_id, dedupe_key, type, occurred_at,"
                " observed_at, provenance, repo, envelope, chain)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING seq",
                (
                    event.event_id,
                    event.dedupe_key,
                    event.type,
                    event.occurred_at,
                    event.observed_at,
                    event.provenance,
                    event.repo,
                    event.canonical(),
                    chain,
                ),
            ).fetchone()[0]
            # NOTIFY is delivered when the transaction commits,
            # so issuing it here wakes listeners exactly when
            # the row becomes readable.
            payload = json.dumps(
                {"seq": int(seq), "event_id": event.event_id, "type": event.type},
                sort_keys=True, separators=(",", ":"),
            )
            db.execute("SELECT pg_notify(%s, %s)", (NOTIFY_CHANNEL, payload))
            from ..standing import project as project_standing

            claim_changes = project_standing(db, event, int(seq), postgres=True)
            # The claim changes ride their own channel in the
            # same transaction (GR #1729): a consumer LISTENing
            # on gameright_claims is woken by the change itself,
            # with the movement named in the payload — claims
            # managed entirely through SQL notifications, on
            # the store whose substrate carries them.
            from .. import claiming

            for change in claim_changes or []:
                db.execute(
                    "SELECT pg_notify(%s, %s)",
                    (claiming.CLAIMS_CHANNEL, claiming.notice_payload(change)),
                )
            db.commit()
        except self._unique_violation:
            # A writer outside the advisory discipline won the
            # dedupe key: a duplicate, reported — never a raise.
            db.rollback()
            existing = db.execute(
                "SELECT seq FROM events WHERE dedupe_key = %s", (event.dedupe_key,)
            ).fetchone()
            # The recovery read closes its transaction too
            # (GR #1685): the connection returns to idle
            # holding nothing, on this path as on the reads'.
            db.rollback()
            if existing is not None:
                return AppendResult(int(existing[0]), False)
            raise
        except Exception:
            try:
                db.rollback()
            except Exception:
                pass  # a lost connection has nothing to roll back;
                # the recovery reads the original failure
            raise
        return AppendResult(int(seq), True)
