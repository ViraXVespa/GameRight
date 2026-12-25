from __future__ import annotations
import hashlib
from pathlib import Path
from gameright.core.found import (
    Found,
    _clip,
    _missing_root,
    _rel,
    _root,
    ship_config,
)


def _content_files(source_dir: Path) -> list[Path]:
    """The site's files, sorted by tree-relative path."""
    return sorted(
        (p for p in source_dir.rglob("*") if p.is_file()),
        key=lambda p: p.relative_to(source_dir).as_posix(),
    )


def _content_problem(source_dir: Path, source: str) -> str:
    """Why the declared source cannot ship, or "" when it can.

    Shared by the export and the check so both name the same
    defects in the same words: the folder is not there, it holds
    nothing, or it has no index page at its top.
    """
    if not source_dir.is_dir():
        return (
            f"the declared content source {source}/ is not in the "
            "tree — the ship section names a folder the export "
            "assembles, and that folder does not exist"
        )
    if not _content_files(source_dir):
        return (
            f"the declared content source {source}/ holds no "
            "files — there is no site to assemble"
        )
    if not (source_dir / "index.html").is_file():
        return (
            f"the declared content source {source}/ has no "
            "index.html at its top — a Pages site needs an index "
            "page"
        )
    return ""


def run_export_content(root: Path, out_dir: Path, *, source: str) -> Found:
    """Assemble a declared content site into the publish folder.

    The declared folder is copied file for file (same-named files
    in the publish folder are overwritten; nothing there is
    deleted), then stamped the way the Web path stamps its folder:
    a build_id.txt whose id is the hash of the assembled content,
    and a .nojekyll. A source that cannot ship — missing, empty,
    no index page — FAILs before anything is written: the tree
    declared this site, so its absence is a defect, not a degrade.
    """
    if not root.is_dir():
        return _missing_root(root, "the export")
    source_dir = root / source
    problem = _content_problem(source_dir, source)
    if problem:
        return Found(
            lines=[
                problem + ".",
                "Nothing was exported.",
            ],
            status="FAIL",
            fields={
                "found": 1,
                "target": "pages",
                "source": source,
                "failed_step": "content-source",
            },
        )
    source_resolved = source_dir.resolve()
    out_resolved = out_dir.resolve()
    if (
        out_resolved == source_resolved
        or source_resolved in out_resolved.parents
        or out_resolved in source_resolved.parents
    ):
        return Found(
            lines=[
                f"The publish folder {out_dir} and the declared "
                f"content source {source_dir} overlap — the export "
                "copies the source into the publish folder, so the "
                "two must be separate folders.",
                "Nothing was exported; pass --out with a folder "
                "outside the source (and the source outside it).",
            ],
            status="FAIL",
            fields={
                "found": 1,
                "target": "pages",
                "source": source,
                "failed_step": "content-out",
            },
        )
    files = _content_files(source_dir)
    digest = hashlib.sha256()
    total = 0
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        for path in files:
            rel = path.relative_to(source_dir)
            data = path.read_bytes()
            digest.update(rel.as_posix().encode("utf-8"))
            digest.update(data)
            total += len(data)
            dest = out_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
    except OSError as exc:
        return Found(
            lines=[
                f"The content site could not be assembled into "
                f"{out_dir}: {exc.strerror or exc}.",
                "The publish folder must be one this process can "
                "create and write in.",
            ],
            status="FAIL",
            fields={
                "found": 1,
                "target": "pages",
                "source": source,
                "failed_step": "content-copy",
            },
        )
    build_id = digest.hexdigest()[:16]
    (out_dir / "build_id.txt").write_text(build_id + "\n", encoding="utf-8")
    (out_dir / ".nojekyll").touch()
    listing = ", ".join(
        f"{p.relative_to(source_dir).as_posix()} {p.stat().st_size}" for p in files
    )
    return Found(
        lines=[
            f"export content site (pages target, source {source}/) from {root}",
            f"assembled {len(files)} file(s), {total} bytes into {out_dir}",
            f"stamped {out_dir} with build id {build_id} (the id follows the content)",
            "files: " + listing,
        ],
        status="PASS",
        fields={
            "found": 1,
            "target": "pages",
            "source": source,
            "out": str(out_dir),
            "build_id": build_id,
            "files": len(files),
        },
    )
