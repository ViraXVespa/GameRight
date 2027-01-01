"""The benchmark recorders' row store (GR #3068): where a
recorded row lives, decided in one place.

From GR #3068's landing the results record's home is the
State schema's rows in the design database — the spine and
the per-kind detail tables behind ``gameright.doc.designdb``'s
state faces. The recorders reach that home through this
adapter, under one rule:

- At the recorders' own standing results directory (this
  folder's sibling ``results/``), the database form is the
  record: a write appends a row through the state face, a
  read recomposes the rows, and where no design database is
  named in the environment (GAMERIGHT_DESIGN_DSN, or the
  domain layer's DSN — the same shared server) the act
  refuses in plain words rather than quietly writing a file
  the record no longer reads.
- At a caller-named directory (the benchmark suites' temp
  form), the file form stands as the caller's stated form:
  rows append to and read from the JSONL files there, as
  before.

The DSN resolves from the environment only — deliberately
not the design route's deployment-file discovery, so a test
process that happens to share a machine with the deployment
never writes the live record by accident. ``provenance()``
names where the last load or append went, for the render
lines to state.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

STANDING_RESULTS = Path(__file__).resolve().parents[1] / "results"

_LAST = {"provenance": "the results files"}


class StateRowsError(Exception):
    """A row act refused, in plain words."""


def provenance() -> str:
    return _LAST["provenance"]


def _dsn() -> str | None:
    return (
        os.environ.get("GAMERIGHT_DESIGN_DSN")
        or os.environ.get("GAMERIGHT_DOMAIN_DSN")
    )


def _standing(path: Path) -> bool:
    return path.parent.resolve() == STANDING_RESULTS.resolve()


def _db_rows():
    dsn = _dsn()
    if not dsn:
        raise StateRowsError(
            "the results record stands in the design database "
            "at the recorders' standing directory, and no "
            "design database is named in this environment "
            "(GAMERIGHT_DESIGN_DSN or GAMERIGHT_DOMAIN_DSN) — "
            "no row was written or read"
        )
    try:
        from gameright.doc.designdb import statepopulate, store
    except ImportError as exc:
        raise StateRowsError(
            "the design database's state faces are not "
            f"importable here ({exc}) — the record writes "
            "rows through the installed gameright-doc package"
        ) from exc
    return statepopulate, store.connect(dsn)


def append(path: Path, row: dict) -> None:
    """Append one recorded row at the path's home: the state
    rows at the standing directory, the file elsewhere."""
    if _standing(path):
        statepopulate, conn = _db_rows()
        try:
            with conn.transaction():
                from gameright.doc.designdb import stateschema

                stateschema.apply(conn)
                statepopulate.append_result_row(
                    conn, row, path.name
                )
        finally:
            conn.close()
        _LAST["provenance"] = (
            "the state rows in the design database"
        )
        return
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    _LAST["provenance"] = "the results files"


def load(path: Path) -> list[dict]:
    """Read the recorded rows at the path's home, in standing
    order: recomposed from the state rows at the standing
    directory, parsed from the file elsewhere."""
    if _standing(path):
        statepopulate, conn = _db_rows()
        try:
            rows = statepopulate.read_result_rows(conn, path.name)
        finally:
            conn.close()
        _LAST["provenance"] = (
            "the state rows in the design database"
        )
        return rows
    _LAST["provenance"] = "the results files"
    if not path.is_file():
        return []
    rows = []
    for lineno, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            raise StateRowsError(
                f"results record {path} line {lineno} is not "
                "valid JSON — fix or remove that line and "
                "re-run"
            )
        if not isinstance(row, dict):
            raise StateRowsError(
                f"results record {path} line {lineno} is not "
                "a JSON object — fix or remove that line and "
                "re-run"
            )
        rows.append(row)
    return rows
