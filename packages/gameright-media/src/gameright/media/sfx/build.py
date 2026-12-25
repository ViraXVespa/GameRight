from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _rel, _root
from .synth import DEFAULT_OUT_DIR, DEFAULT_SPEC, MAX_LISTED, render, wav_bytes, write_wav
from .cues import load_cues, select_cues, split_names


def build_sfx(
    root: Path,
    *,
    spec: str = DEFAULT_SPEC,
    only: str | None = None,
    prefix: str = "",
    out_dir: str = DEFAULT_OUT_DIR,
    list_only: bool = False,
    check: bool = False,
    dry_run: bool = False,
) -> Found:
    spec_path = Path(spec)
    if not spec_path.is_absolute():
        spec_path = root / spec_path
    try:
        all_cues = load_cues(spec_path)
    except ValueError as exc:
        return Found(
            lines=[
                f"{exc}.",
                "The spec is a JSON file with a \"cues\" list; each cue has a "
                "name, a synth graph, and a scale. In a game repo it lives at "
                f"{DEFAULT_SPEC} — pass --root with that tree, or --spec with "
                "another path.",
            ],
            status="FAIL",
            fields={"cues": 0, "found": 0},
        )
    only_names = split_names(only)
    missing = [n for n in only_names if n not in {c["name"] for c in all_cues}]
    if missing:
        return Found(
            lines=[
                f"Unknown cue(s): {', '.join(missing)}.",
                f"The spec at {_rel(root, spec_path)} defines "
                f"{len(all_cues)} cue(s); --list shows their names.",
            ],
            status="FAIL",
            fields={"cues": len(all_cues), "found": 0},
        )
    cues = select_cues(all_cues, only_names, prefix)
    out_path = Path(out_dir)
    if not out_path.is_absolute():
        out_path = root / out_path
    # --out-dir is documented as relative to --root, and cue names
    # already refuse to escape the tree; the directory itself did
    # not — "../../escaped" wrote its wavs outside the root and
    # reported PASS. Hold the resolved directory to the same
    # containment: inside the root (or the root itself) is fine,
    # anything else refuses before a byte is written or read.
    root_resolved = root.resolve()
    out_resolved = out_path.resolve()
    if out_resolved != root_resolved and root_resolved not in out_resolved.parents:
        return Found(
            lines=[
                f"--out-dir {out_dir} resolves to {out_resolved}, outside "
                f"the tree at {root_resolved}. The output folder stays "
                "inside --root; nothing was written.",
            ],
            status="FAIL",
            fields={"cues": len(all_cues), "found": 0},
        )
    out_path = out_resolved

    if list_only:
        lines = [cue["name"] for cue in cues]
        if not lines:
            lines = ["No cues match the filter."]
        return Found(lines=lines, status="INFO", fields={"cues": len(cues), "found": 1})

    if check:
        differ: list[str] = []
        for cue in cues:
            try:
                fresh = wav_bytes(render(cue["graph"]), cue["scale"])
            except (ValueError, IndexError, TypeError) as exc:
                differ.append(f"{cue['name']}.wav (cannot render: {exc})")
                continue
            real = out_path / f"{cue['name']}.wav"
            if not real.is_file() or real.read_bytes() != fresh:
                differ.append(f"{cue['name']}.wav")
        lines = [f"differs {name}" for name in differ[:MAX_LISTED]]
        if len(differ) > MAX_LISTED:
            lines.append(f"... and {len(differ) - MAX_LISTED} more")
        if differ:
            lines.append(
                f"next: {len(differ)} cue(s) differ from {_rel(root, out_path)}; "
                "if the spec change is intended, run `gameright media sfx` to rewrite, "
                "else revert the spec."
            )
        else:
            lines.append(f"all {len(cues)} cue(s) match {_rel(root, out_path)}")
        return Found(
            lines=lines,
            status="FAIL" if differ else "PASS",
            fields={"checked": len(cues), "differ": len(differ), "found": 1},
        )

    written = 0
    lines = []
    for i, cue in enumerate(cues):
        path = out_path / f"{cue['name']}.wav"
        try:
            samples = render(cue["graph"])
        except (ValueError, IndexError, TypeError) as exc:
            return Found(
                lines=[f"Cue {cue['name']!r} cannot be rendered: {exc}. Nothing further was written."],
                status="FAIL",
                fields={"cues": len(cues), "written": written, "found": 0},
            )
        if not dry_run:
            try:
                write_wav(path, samples, cue["scale"])
            except ValueError as exc:
                return Found(
                    lines=[f"Cue {cue['name']!r} cannot be written: {exc}. Nothing further was written."],
                    status="FAIL",
                    fields={"cues": len(cues), "written": written, "found": 0},
                )
            written += 1
        if i < MAX_LISTED:
            lines.append(f"sfx {_rel(root, path)}" + (" (dry-run)" if dry_run else ""))
    if len(cues) > MAX_LISTED:
        lines.append(f"... +{len(cues) - MAX_LISTED} more cues")
    if dry_run:
        lines.append("dry run: nothing was written")
    return Found(
        lines=lines,
        status="PASS",
        fields={"written": written, "cues": len(cues), "dir": _rel(root, out_path), "found": 1},
    )


def sfx(ctx) -> tuple[str, dict]:
    found = build_sfx(
        _root(ctx),
        spec=str(getattr(ctx.args, "spec", "") or DEFAULT_SPEC),
        only=getattr(ctx.args, "only", None),
        prefix=str(getattr(ctx.args, "prefix", "") or ""),
        out_dir=str(getattr(ctx.args, "out_dir", "") or DEFAULT_OUT_DIR),
        list_only=bool(getattr(ctx.args, "list", False)),
        check=bool(getattr(ctx.args, "check", False)),
        dry_run=bool(getattr(ctx.args, "dry_run", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
