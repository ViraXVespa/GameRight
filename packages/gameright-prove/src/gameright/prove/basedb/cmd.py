"""The baselines database routes (GR #2976): `baselines-cross`
loads a tree's standing populations into its repo schema;
`baselines-render` writes the tree's fold files (and the growth
ledger, where the schema carries it) from the database — the
design database's cross/render pair carried to prove's baselines.

The repo a tree belongs to is read from its git origin remote;
--repo names it outright where no remote speaks.
"""

from __future__ import annotations

from pathlib import Path

from . import fold as _fold
from . import load as _load
from . import schema as _schema
from .store import BaseDbError, repo_for_root, resolve_dsn  # noqa: F401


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
