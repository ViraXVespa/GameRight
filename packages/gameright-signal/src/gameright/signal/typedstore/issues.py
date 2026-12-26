from __future__ import annotations
import json
from ..sources import IssueRecord
from .schema import _CLAIM_LABEL


class TypedStoreIssues:
    def table_issue_row(self, record: dict) -> None:
        """Stand one issue record's row: the board's standing
        state for the issue, as the boundary read it. The
        record is a sources/ record_dict (or the same shape
        read from a webhook payload)."""
        labels = [str(x) for x in (record.get("labels") or [])]
        repo = str(record.get("repo") or "")
        number = int(record.get("number") or 0)
        with self._lock:
            self._exec(
                "INSERT INTO typed_issues (repo, number, title, state, labels,"
                " milestone, updated_at, body) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT (repo, number) DO UPDATE SET title = excluded.title,"
                " state = excluded.state, labels = excluded.labels,"
                " milestone = excluded.milestone, updated_at = excluded.updated_at,"
                " body = excluded.body",
                (
                    repo, number,
                    str(record.get("title") or ""), str(record.get("state") or "open"),
                    json.dumps(labels),
                    str(record.get("milestone") or ""),
                    float(record.get("updated_at") or 0.0),
                    str(record.get("body") or ""),
                ),
            )
            self._exec(
                "DELETE FROM typed_issue_labels WHERE repo = ? AND number = ?",
                (repo, number),
            )
            for label in labels:
                self._exec(
                    "INSERT INTO typed_issue_labels (repo, number, label)"
                    " VALUES (?, ?, ?)",
                    (repo, number, label),
                )
            self._commit()

    def issue_records(self, repo: str) -> list[IssueRecord]:
        """The board as the store stands it, in the sources'
        own record shape: the staffing comparison's board. A
        standing claim stands in the record's labels as the
        ``claimed`` label — the claim grammar's board-neutral
        form — so the comparison's claimed reading is the
        table's answer, and no comment text is re-read."""
        claimed = {
            (r, n) for (r, n, _a) in self.standing_claims() if r == repo
        }
        with self._lock:
            rows = self._exec(
                "SELECT repo, number, title, state, milestone, updated_at, body"
                " FROM typed_issues WHERE repo = ? ORDER BY number",
                (repo,),
            ).fetchall()
            label_rows = self._exec(
                "SELECT number, label FROM typed_issue_labels"
                " WHERE repo = ? ORDER BY label",
                (repo,),
            ).fetchall()
            self._close_read()
        by_number: dict[int, list[str]] = {}
        for number, label in label_rows:
            by_number.setdefault(int(number), []).append(str(label))
        records = []
        for r, n, title, state, milestone, updated, body in rows:
            labels = tuple(by_number.get(int(n), ()))
            if (r, n) in claimed and _CLAIM_LABEL not in labels:
                labels = labels + (_CLAIM_LABEL,)
            records.append(IssueRecord(
                repo=r, number=int(n), title=title, state=state,
                labels=labels, milestone=milestone,
                updated_at=float(updated or 0.0), body=str(body or ""),
            ))
        return records

    def issue_record(self, repo: str, number: int) -> IssueRecord | None:
        for record in self.issue_records(repo):
            if record.number == number:
                return record
        return None

    def issues_table_empty(self, repo: str) -> bool:
        with self._lock:
            row = self._exec(
                "SELECT COUNT(*) FROM typed_issues WHERE repo = ?", (repo,)
            ).fetchone()
            self._close_read()
        return int(row[0]) == 0

    def _claims_derivation(self) -> list[dict]:
        """The journal derivation's standing claims, their
        repos translated to this store's full-name form
        where the store's issues name one."""
        with self._lock:
            if self._pg:
                row = self._exec(
                    "SELECT to_regclass('standing_claims')"
                ).fetchone()
                if row is None or row[0] is None:
                    return []
            else:
                row = self._exec(
                    "SELECT name FROM sqlite_master"
                    " WHERE type = 'table' AND name = 'standing_claims'"
                ).fetchone()
                if row is None:
                    return []
            from ..standing import read_claims

            rows = read_claims(self._db, postgres=self._pg)
            known = {
                str(r[0])
                for r in self._exec(
                    "SELECT DISTINCT repo FROM typed_issues"
                ).fetchall()
            }
            self._close_read()
        by_tail: dict[str, str] = {}
        for full in known:
            by_tail.setdefault(full.rsplit("/", 1)[-1], full)
        for row in rows:
            if row["repo"] not in known:
                full = by_tail.get(row["repo"].rsplit("/", 1)[-1])
                if full is not None:
                    row["repo"] = full
        return rows

    def standing_claims(self) -> list[tuple[str, int, str]]:
        """Every standing hold: (repo, number, agent) rows —
        routing's matching read, as a query over the
        journal's claim derivation (GR #1729)."""
        return [
            (row["repo"], row["number"], row["worker"])
            for row in self._claims_derivation()
        ]

    def holders(self, repo: str, number: int) -> list[str]:
        """Who holds this issue, by the journal's claim
        derivation — the router's question, answered from
        the one source. A claim whose repo no typed row
        names yet stands under the journal's short form;
        the ask matches it by the full name's tail, the
        segment the journal's refs carry."""
        tail = repo.rsplit("/", 1)[-1]
        return [
            a for (r, n, a) in self.standing_claims()
            if n == number and r in (repo, tail)
        ]
