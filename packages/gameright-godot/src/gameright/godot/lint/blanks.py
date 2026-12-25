from __future__ import annotations
import re
from pathlib import Path
from gameright.doc import docio
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _fail, _missing_root, _pass, _rel, code_roots, git_stand_down
from .common import _tree_root, _under_root


BLANK_SKIP = {".git", "_logs", "archives", ".archive_worktrees", "__pycache__"}


BLANK_SKIP_REL = ("design/changelog/", "scripts/data/changelog.json")


TRIPLE = re.compile(r'"""|\'\'\'')


def _force_lf(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def collapse_blanks(text: str, suffix: str) -> str:
    """Collapse blank runs outside protected regions: py/gd triple-quoted
    strings and markdown ``` fences are content and kept."""
    lines = _force_lf(text).split("\n")
    out: list[str] = []
    blank, inside = 0, ""
    for line in lines:
        if inside:
            out.append(line)
            if (inside == "```" and line.lstrip().startswith("```")) or (inside != "```" and line.count(inside) % 2 == 1):
                inside = ""
            continue
        if line.strip() == "":
            blank += 1
            if blank == 1 and out:
                out.append("")
            continue
        blank = 0
        out.append(line)
        if suffix == ".md" and line.lstrip().startswith("```"):
            inside = "```"
        elif suffix in (".py", ".gd"):
            q = TRIPLE.findall(line)
            if len(q) % 2 == 1:
                inside = q[-1]
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + ("\n" if out else "")


def _blank_files(root: Path, paths: list[str], exts: set[str]) -> list[Path]:
    hits: list[Path] = []
    for item in paths or ["."]:
        target = Path(item)
        if not target.is_absolute():
            target = (root / target).resolve()
        if target.is_file():
            if target.suffix.lstrip(".").lower() in exts:
                hits.append(target)
            continue
        if target.is_dir():
            for p in sorted(target.rglob("*")):
                if not p.is_file():
                    continue
                if any(part in BLANK_SKIP for part in p.parts):
                    continue
                try:
                    rel = p.relative_to(root).as_posix()
                except ValueError:
                    continue
                if rel.startswith(BLANK_SKIP_REL):
                    continue
                if p.suffix.lstrip(".").lower() in exts:
                    hits.append(p)
    return hits


def build_blanks(root: Path, opts: dict) -> Found:
    """opts: path (list[str]), ext (str), dry_run."""
    if not root.is_dir():
        return _missing_root(root, "files to normalize")
    root = root.resolve()
    named = [str(p) for p in opts.get("path") or []]
    for item in named:
        target = Path(item)
        if not target.is_absolute():
            target = (root / target).resolve()
        if not target.exists():
            return _fail(
                [f"named path is not in the tree: {item}. Nothing was changed."],
                changed=0,
                scanned=0,
                dry_run=bool(opts.get("dry_run")),
            )
        if not _under_root(root, target):
            # An explicitly named path that exists but sits outside
            # the tree is never scanned (the scan below skips it) —
            # letting it fall through reported PASS scanned=0, a
            # green verdict for a file the user named and the
            # command silently did nothing to. Refuse it the way
            # the missing-path case above is refused.
            return _fail(
                [f"named path is not in the tree: {item}. Nothing was changed."],
                changed=0,
                scanned=0,
                dry_run=bool(opts.get("dry_run")),
            )
    exts = {e.strip().lstrip(".").lower() for e in str(opts.get("ext") or "md,py,gd").split(",") if e.strip()}
    files = _blank_files(root, named, exts)
    changed: list[str] = []
    lines = ["normalize-blanks", f"scanned={len(files)}"]
    for path in files:
        if not _under_root(root, path):
            continue
        try:
            tf = docio.read_text(path)
        except (OSError, UnicodeDecodeError):
            continue
        cleaned = collapse_blanks(tf.text, path.suffix.lower())
        if cleaned == tf.text:
            continue
        if not opts.get("dry_run"):
            try:
                docio.write_text(path, cleaned, eol=tf.eol, bom=tf.bom)
            except docio.WriteError as exc:
                return _fail(
                    lines + [str(exc)],
                    changed=len(changed),
                    scanned=len(files),
                    dry_run=bool(opts.get("dry_run")),
                )
        changed.append(_rel(root, path))
    lines += changed
    lines.append(f"changed={len(changed)}")
    return _pass(
        lines,
        changed=len(changed),
        scanned=len(files),
        dry_run=bool(opts.get("dry_run")),
    )


def blanks(ctx) -> tuple[str, dict]:
    args = ctx.args
    found = build_blanks(
        _tree_root(ctx),
        {
            "path": getattr(args, "path", None) or [],
            "ext": getattr(args, "ext", None),
            "dry_run": bool(getattr(args, "dry_run", False)),
        },
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
