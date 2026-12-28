from __future__ import annotations
import tempfile
from pathlib import Path
from gameright.core.found import Found, _git, _missing_root, _rel, _root, _walk, parse_routes
from . import runner
from .runner import DEFAULT_GATE_TIMEOUT, GodotRun, HARD_RE, _error_lines, _negative_timeout, _no_godot, _not_a_project, _resolved, godot_bin
# This check's default ruleset entry (GR #2474): the failure
# classes its failures carry by default, stated here — in the
# check's own module — and composed into DEFAULT_PROVE_RULES
# by the ruleset's vocabulary at load. A tree's ruleset
# (design/prove_rules.yaml, and its per-check fragments under
# design/prove_rules.d/) overrides it per check.
DEFAULT_RULE = {"classes": ()}


_LOADER_GD = """extends SceneTree
func _initialize() -> void:
\tvar f := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.READ)
\twhile not f.eof_reached():
\t\tvar p := f.get_line().strip_edges()
\t\tif p == "":
\t\t\tcontinue
\t\tvar s = ResourceLoader.load(p, "GDScript", ResourceLoader.CACHE_MODE_REPLACE)
\t\tvar ok: bool = s is GDScript and (s.can_instantiate() or s.is_abstract())
\t\tprint("GDLOAD %s %s" % ["ok" if ok else "FAIL", p])
\tquit(0)
"""


def _live_gd(root: Path) -> list[str]:
    """Every .gd the project owns: all of them except vendored addons/."""
    out = []
    for dirpath, filenames in _walk(root):
        for name in filenames:
            if name.endswith(".gd"):
                rel = _rel(root, dirpath / name)
                if not rel.startswith("addons/"):
                    out.append(rel)
    return sorted(out)


def _changed_gd(root: Path, base: str | None) -> list[str] | None:
    """Changed + untracked .gd paths vs a git ref (None: git unreadable)."""
    paths: set[str] = set()
    code, out, _err = _git(root, "diff", "--name-only", base or "HEAD")
    if code != 0:
        return None
    paths |= {line for line in out.splitlines() if line.strip()}
    code, out, _err = _git(root, "ls-files", "--others", "--exclude-standard")
    if code == 0:
        paths |= {line for line in out.splitlines() if line.strip()}
    return sorted(p for p in paths if p.endswith(".gd"))


def _load_scripts(
    exe: Path, root: Path, files: list[str], timeout: int
) -> tuple[dict[str, str], GodotRun]:
    """Load each res:// path in the project; {path: ok|FAIL} + the run."""
    with tempfile.TemporaryDirectory(prefix="wdb-gdload-") as td:
        tmp = Path(td)
        listing = tmp / "files.txt"
        loader = tmp / "loader.gd"
        listing.write_text("".join(f"res://{name}\n" for name in files), encoding="utf-8")
        loader.write_text(_LOADER_GD, encoding="utf-8")
        run = runner._run_godot(
            exe,
            root,
            [
                "--headless", "--audio-driver", "Dummy", "--path", str(root),
                "--script", str(loader), "--", str(listing),
            ],
            timeout,
        )
    seen: dict[str, str] = {}
    for line in run.out.splitlines():
        if line.startswith("GDLOAD "):
            _, status, path = line.split(" ", 2)
            seen[path] = status
    return seen, run


def gd_load(
    root: Path,
    *,
    files: list[str] | None = None,
    all_files: bool = False,
    base: str | None = None,
    timeout: int = DEFAULT_GATE_TIMEOUT,
    godot: str | None = None,
) -> Found:
    """Load the selected .gd files in the project; compile errors fail."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    root = _resolved(root)
    if not root.is_dir():
        return _missing_root(root, "scripts to load")
    if not (root / "project.godot").is_file():
        return _not_a_project(root, "gd-load")
    exe = godot_bin(godot)
    if exe is None:
        return _no_godot("gd-load")

    missing: list[str] = []
    if files:
        wanted = [name.replace("\\", "/").lstrip("./") for name in files]
        selected = [name for name in wanted if (root / name).is_file()]
        missing = [name for name in wanted if name not in selected]
    elif all_files:
        selected = _live_gd(root)
    else:
        changed = _changed_gd(root, base)
        if changed is None:
            return Found(
                lines=[
                    f"git could not read the change set in {root}.",
                    "Pass --files, --all, or a --base git understands.",
                ],
                fields={"files": 0},
            )
        selected = [name for name in changed if (root / name).is_file()]

    if not selected and not missing:
        return Found(
            lines=["gd-load: no .gd files selected to load."],
            status="PASS",
            fields={"files": 0, "failed": 0, "godot": str(exe)},
        )

    lines: list[str] = []
    if not (root / ".godot" / "imported").is_dir():
        lines.append("no .godot/imported — importing the project first")
        runner._run_godot(
            exe, root,
            ["--headless", "--editor", "--import", "--path", str(root), "--quit"],
            timeout,
        )

    seen, run = _load_scripts(exe, root, selected, timeout)
    bad = [name for name in selected if seen.get(f"res://{name}") != "ok"]
    errors = _error_lines(run.text)
    lines.append(
        f"gd-load: {len(selected)} script(s), {len(bad)} failed, godot {run.status}"
    )
    for name in bad:
        note = "" if f"res://{name}" in seen else " (never reported: the run ended first)"
        lines.append(f"FAIL\t{name}{note}")
        lines += [f"    {e}" for e in errors if name in e][:4]
    lines += [f"MISSING\t{name} (named with --files, not in the tree)" for name in missing]
    if not bad and not missing:
        lines.append(f"ok: {len(selected)} script(s) load and compile with autoloads present")
    other = [e for e in errors if not any(name in e for name in bad)]
    if other:
        lines.append(f"other Godot error lines: {len(other)} (first shown)")
        lines += [f"    {e}" for e in other[:4]]
    failed = len(bad) + len(missing)
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields={
            "files": len(selected),
            "failed": failed,
            "godot": str(exe),
            "status_godot": run.status,
        },
    )


def godot_import(
    root: Path,
    *,
    timeout: int = DEFAULT_GATE_TIMEOUT,
    godot: str | None = None,
    static: bool = True,
) -> Found:
    """Editor import, then (unless --no-static) load every live script."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    root = _resolved(root)
    if not root.is_dir():
        return _missing_root(root, "a project to import")
    if not (root / "project.godot").is_file():
        return _not_a_project(root, "import")
    exe = godot_bin(godot)
    if exe is None:
        return _no_godot("import")

    run = runner._run_godot(
        exe, root,
        ["--headless", "--editor", "--import", "--path", str(root), "--quit"],
        timeout,
    )
    hits = _error_lines(run.text, limit=30)
    hard = [h for h in hits if HARD_RE.search(h)]
    lines = [
        f"import: godot {run.status} ms={run.ms} "
        f"errBytes={len(run.err.encode('utf-8'))}"
    ]
    static_failed = 0
    static_files = 0
    if static:
        live = _live_gd(root)
        static_files = len(live)
        if live:
            seen, _ = _load_scripts(exe, root, live, timeout)
            bad = [n for n in live if seen.get(f"res://{n}") != "ok"]
            static_failed = len(bad)
            lines.append(
                f"static load: {static_files} script(s), {static_failed} failed"
            )
            lines += [f"FAIL\t{name}" for name in bad[:10]]
        else:
            lines.append("static load: no live scripts")
    lines += hits[:10] if hits else ["(no SCRIPT ERROR / WARNING highlights)"]
    clean = run.exit_code == 0 and not run.timed_out and not hard and not static_failed
    return Found(
        lines=lines,
        status="PASS" if clean else "FAIL",
        fields={
            "clean": str(clean).lower(),
            "godot": str(exe),
            "status_godot": run.status,
            "static_files": static_files,
            "static_failed": static_failed,
        },
    )
