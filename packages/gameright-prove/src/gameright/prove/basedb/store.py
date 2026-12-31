"""The baselines database as the record acts' store (GR #2976,
the repoint): baselinerecords' working-tree acts — the fold,
the claims standing, the history, the claim and record
appends, the chaining, the fork cure — read and write rows
here when the tree's repo stands crossed, and the growth
ledger's assembly reads and appends its rows here too.

Context (the SQL Design desk's ruling on the step): a claim
carries the context that banked it. A tree's context is its
branch; the main line's context is 'landed' itself, whose
claims are the standing set the views fold. A tree read folds
the landed chains with the claims of 'landed' and of the
tree's own context — another context's claims are not this
tree's state. chain_claims at a landing moves the act's
context claims into the chain and retires the context.

Reachability: a crossed tree whose database cannot be
reached reads from its standing renders (the fold files in
the tree) and refuses its writes in plain words — a write
that fell back to files would fork the record the database
carries. A tree whose repo stands in no schema keeps the
file form whole.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from ..baselinerecords.record import record_digest, record_filename
from . import schema as _schema


class BaseDbError(Exception):
    """A baselines-database refusal, in plain words."""


def resolve_dsn(env: dict | None = None) -> str:
    """The baselines database's DSN from the environment, or a
    refusal: GAMERIGHT_BASELINES_DSN first, the domain DSN as
    the same-server fallback (the design database's route form)."""
    env = os.environ if env is None else env
    dsn = env.get("GAMERIGHT_BASELINES_DSN") or env.get("GAMERIGHT_DOMAIN_DSN")
    if not dsn:
        raise BaseDbError(
            "No baselines database is named: set GAMERIGHT_BASELINES_DSN "
            "(or GAMERIGHT_DOMAIN_DSN — the same shared server) to the "
            "PostgreSQL the baselines schemas stand on. Nothing was read "
            "or written."
        )
    return dsn


def repo_for_root(root: Path, named: str | None = None) -> str:
    if named:
        if named not in _schema.SCHEMAS:
            raise BaseDbError(
                f"{named!r} names no repo schema: the standing set is "
                f"{', '.join(sorted(_schema.SCHEMAS))}."
            )
        return named
    url = _origin_url(root)
    if "gameright" in url:
        return "gameright"
    if "depthdriver" in url:
        return "depthdriver"
    raise BaseDbError(
        f"The tree at {root} names no repo: its git origin remote "
        "speaks for neither GameRight nor DepthDriver. Name the "
        "repo with --repo."
    )


def _origin_url(root: Path) -> str:
    """The tree's origin URL, read from the git config files
    directly — no subprocess: this read stands on judge paths
    that count their spawns, and the config is a file. A
    worktree's .git file names its gitdir, whose commondir
    names the shared config's home. Falls back to the git
    subprocess only when no config file answers."""
    try:
        dotgit = root / ".git"
        config = None
        if dotgit.is_dir():
            config = dotgit / "config"
        elif dotgit.is_file():
            for line in dotgit.read_text(encoding="utf-8").splitlines():
                if line.startswith("gitdir:"):
                    gitdir = Path(line.split(":", 1)[1].strip())
                    if not gitdir.is_absolute():
                        gitdir = root / gitdir
                    commondir = gitdir / "commondir"
                    if commondir.is_file():
                        common = Path(
                            commondir.read_text(encoding="utf-8").strip()
                        )
                        if not common.is_absolute():
                            common = gitdir / common
                        config = common / "config"
                    else:
                        config = gitdir / "config"
                    break
        if config is not None and config.is_file():
            section = ""
            for line in config.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if stripped.startswith("["):
                    section = stripped
                elif section == '[remote "origin"]' and stripped.startswith(
                    "url"
                ):
                    return stripped.split("=", 1)[1].strip().lower()
            return ""
    except OSError:
        pass
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
        )
        return out.stdout.strip().lower()
    except OSError:
        return ""


def crossed_repo(root: Path) -> str | None:
    """The repo whose baselines schema the tree's records stand
    in, or None when the tree's repo stands in no schema (its
    records keep the file form)."""
    try:
        return repo_for_root(root)
    except BaseDbError:
        return None


def tree_context(root: Path) -> str | None:
    """The context a tree's claims bank under: its branch, with
    the main line naming 'landed' (the standing set is the main
    line's own claims). A detached HEAD banks under its commit;
    a tree no git stands over has no context, and its writes
    refuse — a claim without the context that banked it is the
    semantic loss the context column exists to prevent."""
    def git(*args: str) -> str:
        try:
            out = subprocess.run(
                ["git", "-C", str(root), *args],
                capture_output=True,
                text=True,
            )
        except OSError:
            return ""
        return out.stdout.strip() if out.returncode == 0 else ""

    branch = git("branch", "--show-current")
    if branch:
        return "landed" if branch == "main" else branch
    sha = git("rev-parse", "--short=12", "HEAD")
    if sha:
        return f"detached@{sha}"
    return None


def merged_contexts(root: Path) -> list[str]:
    """The contexts a landing act in this tree chains beside
    its own: the branches git reports merged into HEAD. In
    the file form the merged branch's claim files stand in
    the merged tree and the act chains what stands there;
    in the row form the claims stand under their banking
    context, and a merged branch's context is what the
    merge brought in. An unmerged branch's claims are not
    the landing's to chain."""
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "branch", "--merged", "HEAD",
             "--format=%(refname:short)"],
            capture_output=True,
            text=True,
        )
    except OSError:
        return []
    if out.returncode != 0:
        return []
    return [
        line.strip()
        for line in out.stdout.splitlines()
        if line.strip() and line.strip() != "main"
    ]


def connect():
    """A connection to the baselines database, or None when the
    driver is absent, no DSN stands, or the server cannot be
    reached quickly — reads fall back and writes refuse on
    None, each in its own words at its own site. The connect
    timeout is short: a judge's read must fail fast to its
    render, never stall on a dead route."""
    try:
        import psycopg
    except ImportError:
        return None
    try:
        dsn = resolve_dsn()
    except BaseDbError:
        return None
    try:
        return psycopg.connect(dsn, connect_timeout=3)
    except Exception:
        return None


def write_session(root: Path, rel: str):
    """(conn, repo, context, problem) for a write act on a
    tree: conn None and problem empty means the tree keeps
    the file form; conn None with a problem means the tree
    stands crossed but the write cannot bank — the database
    unreachable, or no context stands for the tree — and the
    act refuses in the returned words. The caller closes
    conn."""
    repo = crossed_repo(root)
    if repo is None:
        return None, None, None, ""
    from ..baselinerecords.record import _record_files_in

    if _record_files_in(root, rel):
        probe = connect()
        if probe is not None:
            try:
                schema = _schema.SCHEMAS[repo]
                with probe.cursor() as cur:
                    cur.execute(
                        f"SELECT count(*) FROM {schema}.records "
                        "WHERE baseline = %s",
                        (rel,),
                    )
                    standing = cur.fetchone()[0]
            finally:
                probe.close()
            if standing == 0:
                # Record files stand and no rows do: the tree
                # is pre-crossing and its files are the record.
                return None, None, None, ""
    conn = connect()
    if conn is None:
        return None, repo, None, (
            f"{rel}: this tree's baseline records stand in the "
            "baselines database, which cannot be reached from "
            "here, so the act cannot bank its decisions — a "
            "write to record files would fork the record the "
            "database carries. Nothing was written."
        )
    context = tree_context(root)
    if context is None:
        conn.close()
        return None, repo, None, (
            f"{rel}: no context stands for this tree (no git "
            "branch or commit names it), so its claims cannot "
            "carry the context that banked them. Nothing was "
            "written."
        )
    return conn, repo, context, ""


def _canonical(record) -> str:
    return json.dumps(record, sort_keys=True, separators=(",", ":"))


def load_records(conn, repo: str, rel: str, contexts: list[str]):
    """[(filename, record)] — the records standing for one
    baseline in the named contexts: the landed chains, and the
    claims of the named contexts (the landed set and the
    reading tree's own). Each record is rebuilt whole from its
    record_json, so digests recompute exactly as the file form
    computes them."""
    schema = _schema.SCHEMAS[repo]
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT record_json::text FROM {schema}.records
                WHERE baseline = %s
                  AND ((NOT is_claim AND context = 'landed')
                       OR (is_claim AND context = ANY(%s)))""",
            (rel, contexts),
        )
        rows = cur.fetchall()
    records = []
    for (text,) in rows:
        if text is None:
            continue
        record = json.loads(text)
        records.append((record_filename(record), record))
    return records


def insert_record(conn, repo: str, rel: str, record: dict, context: str) -> bool:
    """Write one record as a row under a context; True when the
    row was written, False when the same decision already
    stands there (the file form's same-filename idempotence)."""
    from ..baselinerecords.fold import _entry_key_of

    schema = _schema.SCHEMAS[repo]
    digest = record_digest(record)
    key_kind, key_name = _entry_key_of(record["key"])
    with conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {schema}.records
                (digest, context, baseline, kind, key_kind, key_name,
                 entry, record_json, is_claim, source_file)
                VALUES (%s, %s, %s, %s, %s, %s, %s::json, %s::json, %s, %s)
                ON CONFLICT (digest, context) DO NOTHING""",
            (
                digest,
                context,
                rel,
                record["kind"],
                key_kind,
                key_name,
                _canonical(record["entry"])
                if record.get("entry") is not None
                else None,
                _canonical(record),
                "after" not in record,
                "",
            ),
        )
        written = cur.rowcount > 0
        if written:
            cur.executemany(
                f"""INSERT INTO {schema}.record_links
                    (digest, position, after_digest)
                    VALUES (%s, %s, %s) ON CONFLICT DO NOTHING""",
                [
                    (digest, position, after)
                    for position, after in enumerate(record.get("after") or [])
                ],
            )
    return written


def claims_of(conn, repo: str, rel: str, context: str):
    """[(filename, record)] — one context's claims for one
    baseline, exactly that context's: the chaining act chains
    its own context's claims, never another's."""
    schema = _schema.SCHEMAS[repo]
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT record_json::text FROM {schema}.records
                WHERE baseline = %s AND is_claim AND context = %s""",
            (rel, context),
        )
        rows = cur.fetchall()
    records = []
    for (text,) in rows:
        if text is None:
            continue
        record = json.loads(text)
        records.append((record_filename(record), record))
    return records


def landed_records(conn, repo: str, rel: str):
    """[(filename, record)] — the landed context's chained
    records for one baseline (claims excluded)."""
    schema = _schema.SCHEMAS[repo]
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT record_json::text FROM {schema}.records
                WHERE baseline = %s AND NOT is_claim AND context = 'landed'""",
            (rel,),
        )
        rows = cur.fetchall()
    records = []
    for (text,) in rows:
        if text is None:
            continue
        record = json.loads(text)
        records.append((record_filename(record), record))
    return records


def delete_claim(conn, repo: str, digest: str, context: str) -> None:
    """Remove one claim row — the chaining act's consumption of
    a claim as its chained record is written."""
    schema = _schema.SCHEMAS[repo]
    with conn.cursor() as cur:
        cur.execute(
            f"DELETE FROM {schema}.records WHERE digest = %s AND context = %s",
            (digest, context),
        )


def growth_entries(conn, repo: str) -> list[dict]:
    """The growth ledger's standing entries, in standing order."""
    from . import fold as _fold

    return _fold.growth_payload(conn, repo)


def append_growth(conn, repo: str, appended: list[dict]) -> None:
    """Append entries to the growth ledger's rows: they ride
    the standing tail — the last source's positions continued —
    so the fold's (source_file, position) order states them
    last, as an append to the ledger's text states them."""
    schema = _schema.SCHEMAS[repo]
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT source_file, max(position) FROM {schema}.growth_records "
            "GROUP BY source_file ORDER BY max(position) DESC NULLS LAST LIMIT 1"
        )
        row = cur.fetchone()
        source, position = (row[0], row[1] + 1) if row else ("landing", 0)
        rows = []
        for entry in appended:
            rows.append(
                (
                    source,
                    position,
                    entry.get("baseline"),
                    entry.get("path"),
                    entry.get("from"),
                    entry.get("to"),
                    entry.get("reason"),
                    entry.get("issue"),
                    json.dumps(entry, ensure_ascii=False),
                )
            )
            position += 1
        cur.executemany(
            f"""INSERT INTO {schema}.growth_records
                (source_file, position, baseline, path, from_bytes,
                 to_bytes, reason, issue, entry)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::json)
                ON CONFLICT DO NOTHING""",
            rows,
        )
