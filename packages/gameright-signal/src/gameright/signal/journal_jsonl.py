"""The JSONL journal store (§13 item 1): one canonical envelope
per line, appended under an exclusive file lock with an fsync per
append. The §13 measurement settled SQLite as the journal store;
this is the export/interchange form — and a store in its own
right for deployments that want a text file. Split from
journal.py at the file cap: the two stores and the token store
are separate joints behind one journal interface.
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX
    fcntl = None  # type: ignore[assignment]

from .envelope import Event, UnknownSchema
from .journal import (
    GENESIS,
    HEALTH_ADVANCE_BUDGET,
    AppendResult,
    ChainFrontier,
    HealthResult,
    ReadResult,
    VerifyResult,
    _chain,
)


class JsonlJournal:
    """The measured alternative (§13 item 1): one canonical envelope
    per line, appended under an exclusive file lock with an fsync per
    append. Kept as the journal's export/interchange form and as a
    store in its own right for deployments that want a text file."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)
        self._lock = threading.Lock()
        self._last_chain = GENESIS
        self._count = 0
        self._frontier = ChainFrontier()
        self._refresh_tail()

    def _lines(self) -> list[str]:
        return self.path.read_text(encoding="utf-8").splitlines()

    def _refresh_tail(self) -> None:
        lines = [ln for ln in self._lines() if ln.strip()]
        self._count = len(lines)
        if lines:
            try:
                self._last_chain = json.loads(lines[-1])["chain"]
            except (ValueError, KeyError):
                self._last_chain = GENESIS

    def append(self, event: Event) -> AppendResult:
        with self._lock:
            with open(self.path, "a+", encoding="utf-8") as fh:
                if fcntl is not None:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
                fh.seek(0)
                lines = [ln for ln in fh.read().splitlines() if ln.strip()]
                for idx, line in enumerate(lines, start=1):
                    try:
                        seen = json.loads(line)["event"]
                    except (ValueError, KeyError):
                        continue
                    if f"{seen.get('type')}|{seen.get('source_key')}" == event.dedupe_key:
                        return AppendResult(idx, False)
                prev = GENESIS
                if lines:
                    try:
                        prev = json.loads(lines[-1])["chain"]
                    except (ValueError, KeyError):
                        prev = GENESIS
                chain = _chain(prev, event)
                row = {"seq": len(lines) + 1, "chain": chain, "event": event.to_dict()}
                fh.seek(0, os.SEEK_END)
                fh.write(json.dumps(row, sort_keys=True) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
                self._last_chain = chain
                self._count = len(lines) + 1
                return AppendResult(self._count, True)

    def standing_claims(self) -> list[dict]:
        """The claim derivation's standing rows (GR #1729),
        folded from the log on the ask: this store stands
        no standing projection (it is the export/interchange
        form), so no claim stands projected for it between
        asks — the fold is the derivation's own rules
        (claiming.fold_claims) over the whole log, and its
        cost is the log's length, stated rather than hidden."""
        from . import claiming

        read = self.read()
        return claiming.fold_claims(
            [(seq, ev.to_dict()) for seq, ev in read.events]
        )

    def standing_worktrees(self) -> list[dict]:
        """The worktree pool's standing rows (GR #1731),
        folded from the log on the ask, on the same
        terms as this store's claims: no projection
        stands between asks, and the fold is the
        derivation's own rules (worktreepool.fold_pool)
        over the whole log."""
        from . import worktreepool

        read = self.read()
        return worktreepool.fold_pool(
            [(seq, ev.to_dict()) for seq, ev in read.events]
        )

    def read(self, from_seq: int = 1, limit: int | None = None) -> ReadResult:
        result = ReadResult()
        taken = 0
        for idx, line in enumerate(self._lines(), start=1):
            if idx < from_seq or not line.strip():
                continue
            if limit is not None and taken >= limit:
                break
            try:
                row = json.loads(line)
                result.events.append((idx, Event.from_dict(row["event"])))
            except (UnknownSchema, ValueError, TypeError, KeyError) as exc:
                result.dead_letters.append((idx, f"{type(exc).__name__}: {exc}"))
            taken += 1
        return result

    def tail(self, n: int = 50) -> ReadResult:
        total = self.count()
        return self.read(from_seq=max(1, total - n + 1))

    def read_window(self, since: float, page: int = 4096) -> ReadResult:
        """The serving route's read, in this store's form — the same
        widening tail-page walk as the settled store's (see
        SqliteJournal.read_window), over the file's lines."""
        n = page
        while True:
            result = self.tail(n)
            if len(result.events) < n or not result.events:
                break
            if min(ev.occurred_at for _, ev in result.events) <= since:
                break
            n *= 2
        result.events = [(s, ev) for s, ev in result.events if ev.occurred_at >= since]
        return result

    def count(self) -> int:
        return len([ln for ln in self._lines() if ln.strip()])

    def verify(self) -> VerifyResult:
        prev = GENESIS
        checked = 0
        for idx, line in enumerate(self._lines(), start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                event = Event.from_dict(row["event"])
            except (UnknownSchema, ValueError, TypeError, KeyError) as exc:
                return VerifyResult(False, checked, idx, f"unreadable row: {exc}")
            if _chain(prev, event) != row.get("chain"):
                return VerifyResult(False, checked, idx, "chain hash mismatch — history altered or reordered")
            prev = row["chain"]
            checked += 1
        return VerifyResult(True, checked)

    def _chain_rows(self, after_seq: int, limit: int) -> list:
        """The frontier's bounded fetch (GR #1346): the stored
        rows after ``after_seq`` — a row's seq is its line's
        position, as ``verify`` walks them — at most ``limit``
        of them, in order. A line that does not parse as a row
        stands in the slice with no envelope, and the frontier
        reads it as unreadable, as ``verify`` does."""
        rows = []
        for idx, line in enumerate(self._lines(), start=1):
            if idx <= after_seq or not line.strip():
                continue
            try:
                row = json.loads(line)
                rows.append((idx, json.dumps(row["event"]), row.get("chain")))
            except (ValueError, KeyError, TypeError):
                rows.append((idx, None, None))
            if len(rows) >= limit:
                break
        return rows

    def advance_verification(self, max_rows: int) -> int:
        """Move the chain frontier forward over at most
        ``max_rows`` unverified rows (GR #1346); returns how
        many rows it moved over."""
        if not self._frontier.ok:
            return 0
        rows = self._chain_rows(self._frontier.through, max_rows)
        return self._frontier.advance_rows(rows)

    def health(self) -> HealthResult:
        """The health answer's facts (GR #1346): the count is
        the bounded probe — a store that cannot answer it does
        not answer health either, and the raise says so — and
        the chain's standing is the frontier's, advanced by at
        most HEALTH_ADVANCE_BUDGET rows on this call."""
        events = self.count()
        self.advance_verification(HEALTH_ADVANCE_BUDGET)
        return self._frontier.result(events)

    def close(self) -> None:
        pass


