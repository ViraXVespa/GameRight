from __future__ import annotations
import os
import re
import shutil
from pathlib import Path
from gameright.core.found import Found, _git, _missing_root, _rel, _root, _walk, parse_routes
from gameright.core.doclayout import tree_path
from .runner import DEFAULT_GATE_TIMEOUT, DEFAULT_SMOKE_TIMEOUT, GodotRun, _negative_timeout, _no_godot, _not_a_project, _resolved, _run_cmd, godot_bin
from .load import gd_load, godot_import
from .warnscan import warnscan


_FATAL_SIGNS = ("SCRIPT ERROR", "Lambda capture at index", "SMOKE FAIL")


_FALSE_OK_RE = re.compile(r"^P\d+: .*?(?:^|[^A-Za-z0-9])ok=false\b")


def _smoke_fatal(line: str) -> bool:
    return any(sign in line for sign in _FATAL_SIGNS) or bool(_FALSE_OK_RE.search(line))


def smoke_fatal_lines(text: str, limit: int = 4) -> list[str]:
    """First distinct failing lines, with their `at:` continuations."""
    out: list[str] = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if _smoke_fatal(line):
            entry = "  " + line.strip()
            if entry not in out:
                out.append(entry)
                if i + 1 < len(lines) and lines[i + 1].strip().startswith("at:"):
                    out.append("    " + lines[i + 1].strip())
            if sum(1 for o in out if not o.startswith("    ")) >= limit:
                break
    return out


def smoke_phases_for(routes: dict, door: str = "", job: str = "") -> list[int]:
    """Phases for a door/job from routes data: job key, door key, default."""
    raw = routes.get("smokes") if isinstance(routes, dict) else None
    if not isinstance(raw, dict):
        raw = {}
    door = door or job.split(".", 1)[0]
    value = None
    for key in (job, door, "default"):
        if key and raw.get(key):
            value = raw[key]
            break
    return [
        int(x) for x in str(value or "1").replace(" ", "").split(",") if x.isdigit()
    ]


DEFAULT_SMOKE_FLAG = "--wdb-phase{phase}-smoke"


def smoke_flag_pattern(routes: dict) -> str:
    """The tree's declared phase-flag pattern, or the default.

    routes.yaml's top-level ``smoke_flag:`` names the flag the
    tree's game answers, with ``{phase}`` where the phase number
    goes. Undeclared — or not a routes dict at all — is the
    original ``--wdb-phase{phase}-smoke`` spelling.
    """
    raw = routes.get("smoke_flag") if isinstance(routes, dict) else None
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return DEFAULT_SMOKE_FLAG


def _smoke_argv(
    exe: Path, root: Path, phase: int, mode: str, flag: str
) -> tuple[list[str], dict]:
    """(argv, extra env) for one phase run in the given mode."""
    if mode == "display":
        argv = [
            str(exe), "--audio-driver", "Dummy", "--path", str(root),
            "--", flag,
        ]
        env: dict = {}
        if not os.environ.get("DISPLAY") and shutil.which("xvfb-run"):
            argv = ["xvfb-run", "-a", *argv]
        return argv, env
    return (
        [
            str(exe), "--headless", "--display-driver", "headless",
            "--audio-driver", "Dummy", "--path", str(root),
            "--", flag,
        ],
        {},
    )


def _run_smoke_phase(
    exe: Path, root: Path, phase: int, mode: str, timeout: int, flag: str
) -> tuple[bool, GodotRun]:
    argv, _env = _smoke_argv(exe, root, phase, mode, flag)
    run = _run_cmd(argv, root, timeout)
    bad = (
        run.timed_out
        or run.exit_code != 0
        or any(_smoke_fatal(line) for line in run.text.splitlines())
    )
    return bad, run


def smokes(
    root: Path,
    *,
    phases: list[int] | None = None,
    door: str = "",
    job: str = "",
    mode: str = "headless",
    timeout: int = DEFAULT_SMOKE_TIMEOUT,
    godot: str | None = None,
) -> Found:
    """Run the selected smoke phases; one verdict per phase and overall."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    root = _resolved(root)
    if not root.is_dir():
        return _missing_root(root, "a project to smoke")
    if not (root / "project.godot").is_file():
        return _not_a_project(root, "smoke")
    exe = godot_bin(godot)
    if exe is None:
        return _no_godot("smoke")

    routes_path = tree_path(root, 'design') / "routes.yaml"
    routes: dict = {}
    if routes_path.is_file():
        routes = parse_routes(routes_path.read_text(encoding="utf-8-sig", errors="replace"))

    selected = list(phases or [])
    if door or job:
        if not routes_path.is_file():
            return Found(
                lines=[
                    f"No routes file at design/routes.yaml under {root}.",
                    "Phase selection by --door/--job reads the target "
                    "repo's routes.yaml smokes: mapping; pass --phases "
                    "to select phases directly.",
                ],
                fields={"phases": ""},
            )
        doors = routes.get("doors") if isinstance(routes.get("doors"), dict) else {}
        if door and door not in doors:
            return Found(
                lines=[f"unknown door {door!r}. doors: {', '.join(sorted(doors))}"],
                status="FAIL",
                fields={"phases": ""},
            )
        selected = smoke_phases_for(routes, door=door, job=job)
    if not selected:
        if routes_path.is_file():
            selected = smoke_phases_for(routes)
    if not selected or any(n < 1 for n in selected):
        return Found(
            lines=[
                "No smoke phases selected: pass --phases, or --door/--job "
                "against a routes.yaml with a smokes: mapping.",
            ],
            fields={"phases": ""},
        )

    declared = routes.get("smoke_flag")
    if declared is not None and not (isinstance(declared, str) and declared.strip()):
        return Found(
            lines=[
                "design/routes.yaml declares smoke_flag as "
                f"{declared!r}; it must be one string holding the "
                'flag pattern, e.g. "--acme-phase{phase}-check".',
                "Nothing was run: a smoke_flag that is not one "
                "string cannot name the flags the game answers.",
            ],
            status="FAIL",
            fields={"phases": ",".join(str(n) for n in selected)},
        )
    pattern = smoke_flag_pattern(routes)
    if "{phase}" not in pattern:
        return Found(
            lines=[
                "design/routes.yaml declares smoke_flag "
                f"{pattern!r}, which has no {{phase}} placeholder.",
                "Nothing was run: without the placeholder every "
                "phase would pass the game the same flag.",
            ],
            status="FAIL",
            fields={"phases": ",".join(str(n) for n in selected)},
        )

    lines = [f"smoke ({mode}): phases {','.join(str(n) for n in selected)}"]
    failed = 0
    for phase in selected:
        flag = pattern.replace("{phase}", str(phase))
        bad, run = _run_smoke_phase(exe, root, phase, mode, timeout, flag)
        lines.append(f"P{phase}={'FAIL' if bad else 'PASS'}\texit={run.exit_code} ms={run.ms}")
        if bad:
            failed += 1
            lines += smoke_fatal_lines(run.text)
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields={
            "phases": ",".join(str(n) for n in selected),
            "failed": failed,
            "mode": mode,
            "godot": str(exe),
        },
    )


def build_gate(
    root: Path,
    *,
    timeout: int = DEFAULT_GATE_TIMEOUT,
    godot: str | None = None,
    baseline: str | None = None,
) -> Found:
    """import (+static) -> script-cap -> load-graph -> gd-load --all
    (-> warnscan when a baseline is given). One verdict."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    root = _resolved(root)
    if not root.is_dir():
        return _missing_root(root, "a project to gate")
    if not (root / "project.godot").is_file():
        found = _not_a_project(root, "build")
        found.status = "FAIL"
        return found
    exe = godot_bin(godot)
    if exe is None:
        return _no_godot("build")

    # load-graph is a generic check: it lives in the gameright-prove
    # package since step 4 (this distribution depends on it, like any
    # consumer of an installed toolset). script-cap is this group's
    # own Godot half, in the sibling prove module of this package.
    from gameright.prove.prove import load_graph

    from ..prove import script_cap

    steps: list[tuple[str, Found]] = [
        ("import", godot_import(root, timeout=timeout, godot=str(exe), static=True)),
        ("script-cap", script_cap(root)),
        ("load-graph", load_graph(root)),
        ("gd-load", gd_load(root, all_files=True, timeout=timeout, godot=str(exe))),
    ]
    if baseline:
        steps.append(
            ("warnscan", warnscan(root, baseline=baseline, timeout=timeout, godot=str(exe)))
        )

    lines = [f"build gate: {len(steps)} step(s)"]
    failed = 0
    for name, found in steps:
        lines.append(f"step {name}: {found.status}")
        if found.status == "FAIL":
            failed += 1
            lines += ["  " + line for line in found.lines]
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields={"steps": len(steps), "failed": failed, "godot": str(exe)},
    )
