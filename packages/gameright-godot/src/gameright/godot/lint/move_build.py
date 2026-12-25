from __future__ import annotations
import json
import subprocess
from datetime import datetime
from pathlib import Path
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _fail, _missing_root, _pass, _rel, code_roots, git_stand_down
from .common import Refused, _restore, _under_root
from .move import _build_moves, _find_residuals, _list_cluster, _record_move_run, _rename_basenames, _rewrite_map, _virtual_view


def build_move(root: Path, opts: dict) -> Found:
    """opts: stem, from_dir, to_dir, files, plan, map, list_cluster, wrapper, no_git, dry_run."""
    if not root.is_dir():
        return _missing_root(root, "a tree to move scripts in")
    root = root.resolve()
    dry_run = bool(opts.get("dry_run"))

    def resolve_arg(arg: str) -> Path:
        p = Path(arg)
        return (p if p.is_absolute() else root / p).resolve()

    if opts.get("list_cluster"):
        fac = resolve_arg(str(opts["list_cluster"]))
        lines = [_rel(root, f) for f in _list_cluster(fac.parent, fac.stem)]
        return Found(lines=lines, status="INFO", fields={"mode": "list-cluster", "files": len(lines)})

    names: list[tuple[str, str]] = []
    moves: list[tuple[Path, Path]] = []
    try:
        if opts.get("map"):
            map_path = Path(str(opts["map"]))
            if not map_path.is_file() and not map_path.is_absolute():
                map_path = root / str(opts["map"])
            try:
                raw = json.loads(map_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise Refused(f"cannot read map {opts['map']}: {exc}")
            if not isinstance(raw, dict):
                raise Refused("map must be a JSON object of {old_file: new_file}")
            for old, new in raw.items():
                src = resolve_arg(str(old))
                dst = resolve_arg(str(new))
                if not src.is_file():
                    raise Refused(f"missing file: {old}")
                moves.append((src, dst))
                uid = Path(str(src) + ".uid")
                if uid.exists():
                    moves.append((uid, Path(str(dst) + ".uid")))
            names = _rename_basenames(moves)
        elif opts.get("plan"):
            plan_path = Path(str(opts["plan"]))
            if not plan_path.is_file() and not plan_path.is_absolute():
                plan_path = root / str(opts["plan"])
            try:
                plan = json.loads(plan_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise Refused(f"cannot read plan {opts['plan']}: {exc}")
            if not isinstance(plan, dict) or not all(
                isinstance(k, str) and isinstance(v, list) and all(isinstance(n, str) for n in v)
                for k, v in plan.items()
            ):
                raise Refused("plan must be a JSON object of {to_dir: [file, ...]}")
            for dest, paths in plan.items():
                dest_dir = resolve_arg(str(dest))
                grp = []
                for f in paths:
                    fp = resolve_arg(str(f))
                    if not fp.is_file():
                        raise Refused(f"missing file: {f}")
                    grp.append(fp)
                moves += _build_moves(grp, dest_dir)
        else:
            if not opts.get("to_dir"):
                return _fail(["need --to-dir or --plan or --map; nothing moved."])
            to_dir = resolve_arg(str(opts["to_dir"]))
            file_args: list[str] = opts.get("files") or []
            if file_args:
                files = []
                for f in file_args:
                    p = resolve_arg(f)
                    if not p.exists() and opts.get("from_dir"):
                        # The demo's cluster workflow names files bare,
                        # relative to the cluster dir (--from-dir).
                        alt = resolve_arg(str(opts["from_dir"])) / f
                        if alt.exists():
                            p = alt
                    if not p.exists():
                        raise Refused(f"missing file: {f}")
                    files.append(p)
                moves = _build_moves(files, to_dir)
            else:
                if not opts.get("stem") or not opts.get("from_dir"):
                    return _fail(["need --stem/--from-dir or --files; nothing moved."])
                from_dir = resolve_arg(str(opts["from_dir"]))
                files = _list_cluster(from_dir, str(opts["stem"]))
                if not files:
                    raise Refused(
                        f"no cluster files for stem={opts['stem']} in {_rel(root, from_dir)}; "
                        "check --stem/--from-dir (--list-cluster FACADE shows a facade and its helpers)"
                    )
                moves = _build_moves([f.resolve() for f in files], to_dir, str(opts["stem"]))
    except Refused as exc:
        return _fail([f"refused, nothing moved: {exc}"])

    files = [s for s, _ in moves if s.suffix == ".gd"]
    # Preflight: every refusal the demo discovered mid-move, checked up front.
    seen_dst: set[Path] = set()
    for src, dst in moves:
        if not _under_root(root, src) or not _under_root(root, dst):
            return _fail([f"refused, nothing moved: {_rel(root, src)} -> {_rel(root, dst)} leaves the tree."])
        if src == dst:
            return _fail([f"refused, nothing moved: {_rel(root, src)} would move onto itself."])
        if dst.resolve() in seen_dst:
            return _fail([f"refused, nothing moved: two files would land on {_rel(root, dst)}."])
        seen_dst.add(dst.resolve())
        if dst.exists():
            return _fail([f"refused, nothing moved: destination exists: {_rel(root, dst)}"])
    if not opts.get("no_git") and not dry_run:
        probe = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True
        )
        if probe.returncode != 0 or probe.stdout.strip() != "true":
            return _fail(
                ["refused, nothing moved: this tree is not a git work tree, so git mv cannot run.",
                 "Pass --no-git to move with plain renames instead."]
            )
    pairs = _rewrite_map(root, moves)
    wrapper_sources = {src for src, _ in moves if src.suffix == ".gd"} if opts.get("wrapper") else set()
    view, originals = _virtual_view(root, moves, pairs, names, bool(opts.get("wrapper")))
    residuals = _find_residuals(root, view, pairs, moves, wrapper_sources)
    changed = sorted(
        _rel(root, p)
        for p in view
        if p in originals and view[p] != originals[p] and p not in wrapper_sources
    )

    report = [
        f"move cluster {datetime.now().astimezone().isoformat()}",
        "root=.",
        f"dry_run={dry_run} wrapper={bool(opts.get('wrapper'))}",
        f"files={len(files)} moves={len(moves)} rewrite_pairs={len(pairs)}",
        "",
        "## moves",
        *[f"{_rel(root, s)} -> {_rel(root, d)}" for s, d in moves],
        "",
        f"## rewrites files={len(changed)}",
        *changed,
    ]
    if opts.get("wrapper"):
        report += ["", f"## wrappers files={len(wrapper_sources)}", *sorted(_rel(root, s) for s in wrapper_sources)]
    report += ["", f"## residuals count={len(residuals)}", *residuals[:50]]

    if residuals:
        return _fail(
            report + ["refused, nothing moved: references would be left dangling (see residuals)."],
            moved=0,
            rewrite_files=len(changed),
            residuals=len(residuals),
            dry_run=dry_run,
        )
    if dry_run:
        return _pass(report, moved=0, rewrite_files=len(changed), residuals=0, dry_run=True)

    # Apply: moves first, then the rewrites at their post-move paths, then
    # wrappers. Any failure rolls the whole op back.
    done_moves: list[tuple[Path, Path]] = []
    written: dict[Path, bytes | None] = {}
    try:
        for src, dst in moves:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if opts.get("no_git"):
                src.rename(dst)
            else:
                subprocess.run(["git", "mv", "--", str(src), str(dst)], cwd=root, check=True, capture_output=True)
            done_moves.append((src, dst))
        for post, text in view.items():
            if post in originals and text != originals[post] and post not in wrapper_sources:
                written[post] = post.read_bytes() if post.is_file() else None
                post.write_bytes(text.encode("utf-8"))
        for src in sorted(wrapper_sources, key=lambda p: _rel(root, p)):
            dst = dict(moves)[src]
            written[src] = None
            src.parent.mkdir(parents=True, exist_ok=True)
            src.write_text(f'extends "res://{_rel(root, dst)}"\n', encoding="utf-8", newline="\n")
    except (OSError, subprocess.CalledProcessError) as exc:
        _restore(written)
        for src, dst in reversed(done_moves):
            try:
                dst.rename(src)
            except OSError:
                pass
        return _fail(report + [f"move failed midway ({exc}); rolled back — the tree is as it was."])
    note = f"moved={len(moves)} rewrite_files={len(changed)} residuals=0"
    log_rel = _record_move_run(root, report, "PASS", note)
    return _pass(
        report + [f"report: {log_rel}"],
        moved=len(moves),
        rewrite_files=len(changed),
        residuals=0,
        dry_run=False,
    )
