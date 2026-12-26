from __future__ import annotations
import re
from pathlib import Path
from gameright.core.found import (
    Found,
    _clip,
    _git,
    _missing_root,
    _rel,
    _root,
    _routes_data,
    _walk,
    code_roots,
    git_stand_down,
    read_routes,
    routes_jobs,
)
from .emit import _emit


def _split_scope(scope: str | None) -> list[str]:
    if not scope:
        return []
    return [part.strip("/") for part in re.split(r"[,\s]+", scope) if part.strip("/")]


def _in_scope(rel: str, scope: list[str]) -> bool:
    if not scope:
        return True
    return any(rel == item or rel.startswith(item + "/") for item in scope)


def changed_list(
    root: Path,
    *,
    scope: str | None = None,
    since: str | None = None,
    history: str | None = None,
    per_path: int = 5,
    head: bool = False,
    log_count: int = 10,
) -> Found:
    """Git-changed paths with on-disk bytes, or per-path change history."""
    if not root.is_dir():
        return _missing_root(root, "git changes")
    code, _out, _err = _git(root, "rev-parse", "--git-dir")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not a git working tree.",
                "Changed-path lookups need a repo checkout; pass --root with one.",
            ],
            fields={"count": 0},
        )
    prefixes = _split_scope(scope)

    if history:
        paths = [p.strip("/") for p in re.split(r"[,\s]+", history) if p.strip("/")]
        lines = [f"# changed history: {len(paths)} path(s), {per_path} commit(s) each"]
        stamps: dict[str, int] = {}
        _dirty_code, dirty_out, _err = _git(root, "status", "--porcelain")
        dirty = {
            line[3:].split(" -> ")[-1].strip().strip('"')
            for line in dirty_out.splitlines() if len(line) > 3
        }
        for rel in paths:
            if not (root / rel).exists():
                lines.append(f"{rel}  (no such path)")
                stamps[rel] = 0
                continue
            code, out, _err = _git(
                root, "log", "-n", str(max(1, per_path)),
                "--format=%ct%x09%cs%x09%h%x09%s", "--", rel,
            )
            rows = [r.split("\t", 3) for r in out.splitlines() if code == 0 and r.count("\t") >= 3]
            stamps[rel] = int(rows[0][0]) if rows else 0
            note = " (uncommitted edits)" if rel in dirty else ""
            lines.append(f"{rel}{note}" + ("" if rows else "  no commits"))
            lines.extend(f"  {r[1]} {r[2]} {_clip(r[3], 100)}" for r in rows)
        if len(paths) > 1:
            ranked = sorted(paths, key=lambda p: -stamps[p])
            if stamps[ranked[0]] > stamps[ranked[1]]:
                days = (stamps[ranked[0]] - stamps[ranked[1]]) / 86400
                lines.append(
                    f"newer={ranked[0]} (last changed {days:.1f} days after {ranked[1]})"
                )
            else:
                lines.append("newer=same (same commit time): ask if the subjects do not settle it")
        return Found(lines=lines, fields={"paths": len(paths)})

    rows: list[tuple[int, str, str]] = []
    label = ""
    if since:
        code, sha, _err = _git(root, "rev-parse", "--verify", f"{since}^{{commit}}")
        if code != 0 or not sha.strip():
            return Found(
                lines=[f'"{since}" is not a commit in this repo. Give a sha, tag, or branch.'],
                fields={"count": 0},
            )
        code, out, _err = _git(root, "diff", "--name-status", "--find-renames", sha.strip(), "HEAD")
        if code != 0:
            return Found(lines=[f"git diff from {since} failed."], fields={"count": 0})
        seen: set[str] = set()
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            rel = parts[-1].strip().strip('"').replace("\\", "/")
            if rel in seen or not _in_scope(rel, prefixes):
                continue
            seen.add(rel)
            full = root / rel
            rows.append((full.stat().st_size if full.is_file() else 0, parts[0][:1], rel))
        label = f" since {since}"
    else:
        _code, out, _err = _git(root, "status", "--porcelain", "--untracked-files=all")
        seen = set()
        for line in out.splitlines():
            if len(line) < 4:
                continue
            status, rest = line[:2], line[3:]
            rel = rest.split(" -> ")[-1].strip().strip('"').replace("\\", "/")
            if rel in seen or not _in_scope(rel, prefixes):
                continue
            seen.add(rel)
            full = root / rel
            if full.is_dir():
                continue
            rows.append((
                full.stat().st_size if full.exists() else 0,
                "D" if not full.exists() else status.strip(),
                rel,
            ))
    rows.sort(key=lambda row: (-row[0], row[2]))
    lines = [f"# changed{label}: {len(rows)} path(s)"]
    if prefixes:
        lines.append("scope=" + ",".join(prefixes))
    lines.append("state\tbytes\tpath")
    lines.extend(f"{state}\t{size}\t{rel}" for size, state, rel in rows)
    fields: dict = {"count": len(rows)}
    if head:
        _code, sha, _err = _git(root, "rev-parse", "HEAD")
        lines.append(f"HEAD={sha.strip()}")
        _code, log, _err = _git(root, "log", "-n", str(max(0, log_count)), "--oneline")
        lines.extend(f"  {entry}" for entry in log.splitlines())
        fields["head"] = sha.strip()[:12]
    return Found(lines=lines, fields=fields)


def changed(ctx) -> tuple[str, dict]:
    down = git_stand_down(
        _root(ctx), "The changed list",
        "the read of what changed — there is no git "
        "history to read the change from",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    return _emit(
        ctx,
        changed_list(
            _root(ctx),
            scope=getattr(ctx.args, "scope", None),
            since=getattr(ctx.args, "since", None),
            history=getattr(ctx.args, "history", None),
            per_path=int(getattr(ctx.args, "per_path", 5) or 5),
            head=bool(getattr(ctx.args, "head", False)),
            log_count=int(getattr(ctx.args, "log_count", 10) if getattr(ctx.args, "log_count", None) is not None else 10),
        ),
    )
