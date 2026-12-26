from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402




DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


def event(i: int, ingress: str = "test"):
    return make_event(
        "issue.updated",
        occurred_at=2000.0 + i,
        observed_at=2000.0 + i,
        provenance="reported",
        source_key=f"test:{ingress}:{i}",
        source_record={"i": i},
        ingress=ingress,
        repo="ViraXVespa/GameRight",
        summary=f"event {i}",
    )


class FakeOperationalError(Exception):
    """The driver's lost-connection word, in the fake's form."""


class FakeInterfaceError(Exception):
    """The driver's used-after-close word, in the fake's form."""


class FakeUniqueViolation(Exception):
    pass


class FakeCursor:
    def __init__(self, rows=()):
        self._rows = list(rows)

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)

    def __iter__(self):
        return iter(self._rows)


class FakeServer:
    """The recovery specimens' server: while ``up`` stands it
    answers connects and statements; dropped, every standing
    connection raises the lost-connection error and every
    connect is refused — the filed specimen's sever, in
    process, so the recovery's logic carries a proof on any
    machine (the live sever stands in the DSN-gated class
    above). Its table is the handful of statements the
    journal's main-connection paths speak."""

    def __init__(self):
        self.up = True
        self.rows = 0
        self.dedupe: dict[str, int] = {}
        self.head_chain = None

    def connect(self, dsn, **kwargs):
        if not self.up:
            raise FakeOperationalError("connection to server refused")
        return FakeConnection(self)


class FakeConnection:
    def __init__(self, server: FakeServer):
        self._server = server
        self.closed = False

    def execute(self, sql, params=()):
        if self.closed or not self._server.up:
            raise FakeOperationalError("the connection is closed")
        server = self._server
        if "COUNT(*)" in sql or "events_total" in sql:
            return FakeCursor([(server.rows,)])
        if "COALESCE(MAX(seq)" in sql:
            return FakeCursor([(server.rows,)])
        if "WHERE dedupe_key" in sql:
            seq = server.dedupe.get(params[0])
            return FakeCursor([(seq,)] if seq is not None else [])
        if "RETURNING seq" in sql:
            server.rows += 1
            server.dedupe[params[1]] = server.rows
            server.head_chain = params[8]
            return FakeCursor([(server.rows,)])
        if "SELECT chain FROM events" in sql:
            return FakeCursor([(server.head_chain,)] if server.rows else [])
        return FakeCursor()

    def commit(self):
        if self.closed or not self._server.up:
            raise FakeOperationalError("the connection is closed")

    def rollback(self):
        pass

    def close(self):
        self.closed = True


class FakePsycopg:
    """The psycopg module's shape, over a FakeServer — the
    store's ``_driver`` seam is where it plugs in."""

    OperationalError = FakeOperationalError
    InterfaceError = FakeInterfaceError

    class errors:  # noqa: N801 - the driver's own shape
        UniqueViolation = FakeUniqueViolation

    def __init__(self, server: FakeServer):
        self._server = server

    def connect(self, dsn, **kwargs):
        return self._server.connect(dsn, **kwargs)
