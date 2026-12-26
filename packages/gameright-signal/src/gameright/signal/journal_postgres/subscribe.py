from __future__ import annotations
import json
from .vocabulary import AppendNotice, NOTIFY_CHANNEL
from .. import journal_postgres as _journal_postgres


class PostgresSubscribe:
    def subscribe(self, timeout: float | None = None):
        """The push path: yield one ``AppendNotice`` per appended
        row, as its transaction commits. The subscription holds
        its own connection (a listening connection does no other
        work) and ends when the generator is closed, or — with a
        ``timeout`` — after that many quiet seconds. Under SQLite
        the corresponding consumer polls ``tail``."""
        psycopg = _journal_postgres._driver()
        conn = psycopg.connect(self._dsn, autocommit=True)
        try:
            conn.execute(
                psycopg.sql.SQL("LISTEN {}").format(
                    psycopg.sql.Identifier(NOTIFY_CHANNEL)
                )
            )
            for notify in conn.notifies(timeout=timeout):
                try:
                    data = json.loads(notify.payload)
                    yield AppendNotice(
                        seq=int(data["seq"]),
                        event_id=str(data["event_id"]),
                        type=str(data["type"]),
                    )
                except (ValueError, KeyError, TypeError):
                    continue  # not this store's payload shape; not ours to read
        finally:
            conn.close()

    def subscribe_claims(self, timeout: float | None = None):
        """The claim changes, pushed (GR #1729): yield one
        ``ClaimNotice`` per claim change, as the append
        that effected it commits. The subscription holds
        its own connection, LISTENing on the claims
        channel (``claiming.CLAIMS_CHANNEL``) the appends
        NOTIFY on — a consumer manages claims from the
        notifications themselves and reads the derived
        rows the notice names, never polling a ledger.
        Under SQLite the corresponding consumer registers
        an in-process listener on the appending journal,
        or reads its ``standing_claims``."""
        from .. import claiming

        psycopg = _journal_postgres._driver()
        conn = psycopg.connect(self._dsn, autocommit=True)
        try:
            conn.execute(
                psycopg.sql.SQL("LISTEN {}").format(
                    psycopg.sql.Identifier(claiming.CLAIMS_CHANNEL)
                )
            )
            for notify in conn.notifies(timeout=timeout):
                notice = claiming.ClaimNotice.from_payload(notify.payload)
                if notice is not None:
                    yield notice
        finally:
            conn.close()
