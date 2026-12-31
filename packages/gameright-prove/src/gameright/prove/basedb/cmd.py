"""The baselines database routes (GR #2976): `baselines-cross`
loads a tree's standing populations into its repo schema;
`baselines-render` writes the tree's fold files (and the growth
ledger, where the schema carries it) from the database — the
design database's cross/render pair carried to prove's baselines.

The repo a tree belongs to is read from its git origin remote;
--repo names it outright where no remote speaks.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from . import fold as _fold
from . import load as _load
from . import schema as _schema


class BaseDbError(Exception):
    """A baselines-database refusal, in plain words."""


def resolve_dsn(env: dict | None = None) -> str:
    """The baselines database's DSN from the environment, or a
    refusal: GAMERIGHT_BASELINES_DSN first, the domain DSN as the
    same-server fallback (the design database's route form)."""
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
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
        )
        url = out.stdout.strip().lower()
    except OSError:
        url = ""
    if "gameright" in url:
        return "gameright"
    if "depthdriver" in url:
        return "depthdriver"
    raise BaseDbError(
        f"The tree at {root} names no repo: its git origin remote "
        "speaks for neither GameRight nor DepthDriver. Name the "
        "repo with --repo."
    )


def _connect():
    try:
        import psycopg
    except ImportError as exc:
        raise BaseDbError(
            "The PostgreSQL driver (psycopg) is not installed in this "
            "environment: the baselines database routes need it. "
            "Nothing was read or written."
        ) from exc
    return psycopg.connect(resolve_dsn())


def render_tree(conn, repo: str, root: Path) -> dict:
    """Write a tree's fold files from the database: each
    baseline's fold at its standing path, and the growth ledger
    where the schema carries growth rows. A fold problem refuses
    the render in the fold's words, before any file is written."""
    rendered: dict[str, int] = {}
    pending: list[tuple[Path, str]] = []
    for rel in _load.BASELINES[repo]:
        payload, _heads, problem = _fold.fold_payload(conn, repo, rel)
        if problem:
            raise BaseDbError(problem)
        pending.append((root / rel, _fold.fold_text(payload)))
        rendered[rel] = len(payload)
    growth = _fold.growth_payload(conn, repo)
    if growth:
        pending.append(
            (root / _load.GROWTH_FOLD, _fold.growth_text(growth))
        )
        rendered[_load.GROWTH_FOLD] = len(growth)
    if repo == "depthdriver":
        layer = _fold.layer_payload(conn, repo)
        if layer:
            pending.append(
                (root / _load.LAYER_BASELINE, _fold.layer_text(layer))
            )
            rendered[_load.LAYER_BASELINE] = len(layer)
    for path, text in pending:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    return rendered


def baselines_cross_cmd(ctx) -> tuple[str, dict]:
    """The registry handler for `gameright prove baselines-cross`."""
    root = Path(getattr(ctx.args, "root", None) or ".").resolve()
    try:
        repo = repo_for_root(root, getattr(ctx.args, "repo", None))
        with _connect() as conn:
            with conn.transaction():
                result = _load.cross_tree(conn, repo, root)
    except (BaseDbError, ValueError) as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"problem": str(exc)}
    for b in result["baselines"]:
        ctx.out.line(
            f"Crossed {b['records']} records ({b['claims']} claims, "
            f"{b['links']} links) for {b['baseline']}."
        )
    if result["growth"]:
        ctx.out.line(f"Crossed {result['growth']} growth records.")
    ctx.out.line(
        f"The {repo} baselines stand in the database "
        f"({_schema.SCHEMAS[repo]})."
    )
    return "PASS", {
        "repo": repo,
        "records": sum(b["records"] for b in result["baselines"]),
        "growth": result["growth"],
    }


def baselines_render_cmd(ctx) -> tuple[str, dict]:
    """The registry handler for `gameright prove baselines-render`."""
    root = Path(getattr(ctx.args, "root", None) or ".").resolve()
    try:
        repo = repo_for_root(root, getattr(ctx.args, "repo", None))
        with _connect() as conn:
            with conn.transaction():
                rendered = render_tree(conn, repo, root)
    except (BaseDbError, ValueError) as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"problem": str(exc)}
    for rel, count in rendered.items():
        ctx.out.line(f"Rendered {rel} ({count} entries) from the database.")
    return "PASS", {"repo": repo, "rendered": rendered}
