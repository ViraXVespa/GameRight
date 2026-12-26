"""Read run bodies from the playtest SQLite db, read-only."""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

from .config import ConfigError

IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def db_path(cfg: dict, flag: str | None, root: Path) -> Path:
    named = flag or cfg.get("db")
    if not named:
        raise ConfigError("no playtest db named: pass --db FILE or set \"db\" in the config. Nothing was read.")
    p = Path(str(named))
    if not p.is_absolute():
        p = p if p.is_file() else cfg["_dir"] / p
    if not p.is_file():
        raise ConfigError(f"playtest db not found: {named}. Nothing was read.")
    return p


def load_runs(path: Path, cfg: dict) -> list[dict]:
    table, body = cfg["table"], cfg["body_column"]
    for name in (table, body):
        if not IDENT.match(name):
            raise ConfigError(f"curve config: {name!r} is not a plain table or column name. Nothing was read.")
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.Error as exc:
        raise ConfigError(f"playtest db {path} could not be opened: {exc}. Nothing was read.") from None
    runs: list[dict] = []
    try:
        rows = conn.execute(f'SELECT "{body}" FROM "{table}"').fetchall()
    except sqlite3.Error as exc:
        raise ConfigError(f"playtest db {path}: cannot read {table}.{body}: {exc}. Nothing was read.") from None
    finally:
        conn.close()
    for (raw,) in rows:
        try:
            item = json.loads(raw) if isinstance(raw, (str, bytes)) else None
        except ValueError:
            item = None
        if isinstance(item, dict):
            runs.append(item)
    return runs
