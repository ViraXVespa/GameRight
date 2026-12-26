from __future__ import annotations


class PostgresStanding:
    def standing_record(self, now: float | None = None) -> tuple[int, dict]:
        from ..standing import read_record

        return self._run_read(
            lambda db: read_record(db, postgres=True, now=now)
        )

    def standing_series(self) -> dict:
        from ..standing import series

        return self._run_read(lambda db: series(db, postgres=True))

    def standing_counts_at(self, at: float) -> dict:
        from ..standing import counts_at

        return self._run_read(lambda db: counts_at(db, at, postgres=True))

    def standing_claims(self) -> list[dict]:
        """The claim derivation's standing rows (GR #1729):
        every claim the journal's events currently hold,
        read off the projection — never a fold of the log
        and never a second ledger."""
        from ..standing import read_claims

        return self._run_read(
            lambda db: read_claims(db, postgres=True)
        )

    def standing_worktrees(self) -> list[dict]:
        """The worktree pool's standing rows (GR #1731):
        every tree the pool's events currently place —
        free, or held by the worker its assignment
        named — read off the projection, never a fold
        of the log and never git's registry read live."""
        from ..standing import read_worktrees

        return self._run_read(
            lambda db: read_worktrees(db, postgres=True)
        )
