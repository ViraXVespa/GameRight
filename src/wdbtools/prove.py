"""``gameright prove`` static checks: the demo's check.py, rebuilt on the registry.

The tools audit folds check.py + gate.py + lint.py into ONE verification
surface, ``gameright prove``. This module is the first batch: the static check
half — no Godot runtime, no writers — rebuilt from check.py's set:

    contracts   the CLI contract (demo: tool-cli) — every registered
                command's handler resolves, the CLI parser carries
                every command, MCP tool names are unique, help exists
    catalogs    catalog vs definitions (demo: tool-docs) — a tree's
                generated surfaces match the registry, and ``gameright ...``
                command references in its docs name real commands
    script-cap  duplicate .gd basenames, stray .gd outside scripts/,
                and the per-file size cap (demo: script-cap)
    load-graph  design/routes.yaml vs the design docs it routes
                (demo: load-graph, its generic core)
    docs-size   the doc size sweep (demo: docs-size)
    selftests   run a target repo's own selftests (demo: selftests)
    prove       diff-driven: pick the checks a change set needs, run
                them, one verdict (demo: prove)

The Godot-runtime gates (gd-load, import, smoke, warnscan, build)
live in gates.py, the prove group's second batch; ``prove --gates``
adds gd-load to the selection below when scripts change. Still
deferred, deliberately: lint.py's writer commands (split, move,
requal, hostify).

The dupes/unused hygiene checks live in the standalone godot-qa kit
(packages/godot-qa), as the audit slated; the ``dupes`` and
``unused`` commands below are thin surfaces over it. The kit is a
separate package with its own pyproject (the imglib boundary), so
prove.py imports it lazily, inside the builders: this module stays
stdlib-only, and a checkout without the package installed gets a
plain-words INFO result naming the install, never a crash — the same
shape as the gates' missing-Godot result.

Rebuilt, not copied: the demo's modules lean on its boot/agent_log stack,
and several of its checks are married to that repo's own routing
machinery (citation budgets, parked jobs, boot chains). What carries
over is each check's *question*, asked generically of any tree passed
with ``--root``: a target that legitimately lacks the thing being
checked degrades to a plain-words INFO result with exit 0; real
violations are FAIL with exit 1. The builders are pure (tree in, lines
out) so they are testable without the CLI; the handlers at the bottom
are thin registry adapters.
"""
from __future__ import annotations

import importlib
import re
import subprocess
import sys
import time
from pathlib import Path

from gameright.core import generate as _generate
from gameright.core.registry import Registry, load_registry

from gameright.core.found import Found, _git, _missing_root, _rel, _root, _walk, parse_routes

# The demo's Bot script floor (BOT.md, via bot_gate_lib.SHIP_BYTES): a
# live script at or over this many bytes fails the cap.
SCRIPT_CAP_BYTES = 10_000

# The demo's docs-size default: docs at or over 8 KB are listed OVER.
DOCS_SIZE_BYTES = 8_000

# .gd files under these top-level folders are legitimate; anywhere else
# a .gd is a stray no cap, dupe or code-map scan sees (demo: STRAY_OK).
STRAY_OK_TOPS = ("scripts", "tools", "addons")

# Doc folders whose size is not the sweep's business (demo: SIZE_SKIP).
DOC_SKIP_PREFIXES = ("design/changelog/", "design/refs/", "design/tasks/")


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _gd_files(root: Path) -> list[Path]:
    out = []
    for dirpath, filenames in _walk(root):
        for name in filenames:
            if name.endswith(".gd"):
                out.append(dirpath / name)
    return sorted(out)


# --------------------------------------------------------------------------
# script-cap — duplicate basenames, strays, and the size cap
# --------------------------------------------------------------------------


def script_cap(root: Path, *, limit: int = SCRIPT_CAP_BYTES) -> Found:
    """Duplicate .gd basenames, stray .gd files, oversize scripts.

    The cap and the dupe scan cover the project's own scripts. Files
    under addons/ are vendored plugins: a legitimate home (never a
    stray), but not the project's code to cap or rename — the demo's
    own cap draws the same line (its live set is scripts/ + tools/).
    """
    if not root.is_dir():
        return _missing_root(root, "scripts to cap-check")
    files = _gd_files(root)
    if not files:
        return Found(
            lines=[
                f"No .gd files under {root}.",
                "Script-cap checks a Godot tree; this one has no scripts to check.",
            ],
            fields={"checked": 0},
        )
    own = [p for p in files if _rel(root, p).split("/")[0] != "addons"]
    vendored = len(files) - len(own)
    by_name: dict[str, list[str]] = {}
    for path in own:
        by_name.setdefault(path.name.lower(), []).append(_rel(root, path))
    dupes = sorted((name, paths) for name, paths in by_name.items() if len(paths) > 1)
    stray = sorted(
        _rel(root, path)
        for path in files
        if _rel(root, path).split("/")[0] not in STRAY_OK_TOPS
    )
    over = sorted(
        ((path.stat().st_size, _rel(root, path)) for path in own
         if path.stat().st_size >= limit),
        key=lambda row: (-row[0], row[1]),
    )
    lines = [f"script-cap: {len(own)} .gd files, cap {limit} bytes"]
    if vendored:
        lines.append(f"({vendored} vendored .gd files under addons/ not capped)")
    lines += [f"OVER\t{size}\t{rel}" for size, rel in over]
    lines += [f"DUPE\t{name}\t" + " | ".join(paths) for name, paths in dupes]
    lines += [f"STRAY\t{rel}" for rel in stray]
    if not (over or dupes or stray):
        lines.append("no oversize scripts, no duplicate basenames, no strays")
    problems = len(over) + len(dupes) + len(stray)
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={
            "checked": len(own),
            "vendored": vendored,
            "over": len(over),
            "dupes": len(dupes),
            "stray": len(stray),
            "limit": limit,
        },
    )


# --------------------------------------------------------------------------
# docs-size — the doc size sweep
# --------------------------------------------------------------------------


def _doc_files(root: Path) -> list[Path]:
    out: list[Path] = list(root.glob("*.md"))
    for base in ("design", "docs", ".grok/skills"):
        folder = root / base
        if folder.is_dir():
            out += list(folder.rglob("*.md"))
    result = []
    for path in out:
        if path.is_file() and not _rel(root, path).startswith(DOC_SKIP_PREFIXES):
            result.append(path)
    return sorted(set(result))


def docs_size(root: Path, *, limit: int = DOCS_SIZE_BYTES, list_all: bool = False) -> Found:
    """List docs at or over the size limit, largest first (a sweep)."""
    if not root.is_dir():
        return _missing_root(root, "docs to size")
    files = _doc_files(root)
    if not files:
        return Found(
            lines=[
                f"No Markdown docs under {root} (root, design/, docs/, .grok/skills/).",
                "Docs-size sweeps a documented tree; this one has no docs to size.",
            ],
            fields={"files": 0, "over": 0},
        )
    rows = sorted(
        ((path.stat().st_size, _rel(root, path)) for path in files),
        key=lambda row: (-row[0], row[1]),
    )
    over_rows = [row for row in rows if row[0] >= limit]
    lines = [f"docs-size: {len(files)} docs, {len(over_rows)} at or over {limit} bytes"]
    for size, rel in rows if list_all else over_rows:
        lines.append(f"{'OVER ' if size >= limit else ''}{rel} bytes={size}")
    if not over_rows and not list_all:
        lines.append("no docs at or over the limit")
    return Found(
        lines=lines,
        status="INFO",
        fields={"files": len(files), "over": len(over_rows), "limit": limit},
    )


# --------------------------------------------------------------------------
# load-graph — routes.yaml vs the design docs it routes
# --------------------------------------------------------------------------

_ROUTE_REF_RE = re.compile(r"(?:design|docs)/[\w./-]+\.md")


def load_graph(root: Path) -> Found:
    """Routes vs docs: routed docs exist; design docs are routed."""
    if not root.is_dir():
        return _missing_root(root, "routes")
    routes_path = root / "design" / "routes.yaml"
    if not routes_path.is_file():
        return Found(
            lines=[
                f"No routes file at design/routes.yaml under {root}.",
                "Load-graph checks a tree whose design docs are routed from "
                "design/routes.yaml (the game repos carry one; this tools "
                "repo does not).",
            ],
            fields={"found": 0},
        )
    text = routes_path.read_text(encoding="utf-8-sig", errors="replace")
    data = parse_routes(text)
    doors = data.get("doors") if isinstance(data.get("doors"), dict) else {}
    gates = data.get("gates") if isinstance(data.get("gates"), dict) else {}

    fails: list[str] = []
    door_files: dict[str, str] = {}
    for name, spec in sorted(doors.items()):
        if isinstance(spec, dict) and spec.get("file"):
            target = str(spec["file"])
            if target in door_files:
                fails.append(f"duplicate door file: {target} ({door_files[target]}, {name})")
            door_files[target] = name

    referenced = set(_ROUTE_REF_RE.findall(text))
    for rel in sorted(referenced):
        if not (root / rel).is_file():
            fails.append(f"routes names a doc that is not in the tree: {rel}")

    docs: list[str] = []
    design_dir = root / "design"
    if design_dir.is_dir():
        for path in sorted(design_dir.rglob("*.md")):
            rel = _rel(root, path)
            if not rel.startswith(DOC_SKIP_PREFIXES):
                docs.append(rel)
    for rel in docs:
        if rel not in referenced:
            fails.append(f"design doc not routed in routes.yaml: {rel}")

    job_count = sum(
        len(spec.get("jobs") or {}) for spec in doors.values() if isinstance(spec, dict)
    )
    lines = [
        f"load-graph: {len(doors)} doors, {job_count} jobs, {len(gates)} gates, "
        f"{len(docs)} design docs"
    ]
    lines += [f"FAIL\t{fail}" for fail in fails]
    if not fails:
        lines.append("every routed doc exists and every design doc is routed")
    return Found(
        lines=lines,
        status="FAIL" if fails else "PASS",
        fields={
            "doors": len(doors),
            "jobs": job_count,
            "docs": len(docs),
            "problems": len(fails),
        },
    )


# --------------------------------------------------------------------------
# contracts — the CLI contract (demo: tool-cli)
# --------------------------------------------------------------------------


def contracts_check(registry: Registry | None = None) -> Found:
    """Every registered command resolves, parses, and is uniquely named."""
    registry = registry if registry is not None else load_registry()
    from gameright.core import cli as cli_module

    commands = registry.commands()
    problems: list[str] = []

    for command in commands:
        if not command.help.strip():
            problems.append(f"{command.id}: missing help text")
        module_name, _, func_name = command.handler.partition(":")
        try:
            module = importlib.import_module(module_name)
            target = getattr(module, func_name, None)
        except Exception as exc:  # a handler that cannot import is a finding
            problems.append(
                f"{command.id}: handler {command.handler} does not import "
                f"({exc.__class__.__name__}: {exc})"
            )
            continue
        if not callable(target):
            problems.append(f"{command.id}: handler {command.handler} is not callable")

    for key in ("id", "tool_name"):
        seen: set[str] = set()
        for command in commands:
            value = getattr(command, key)
            if value in seen:
                problems.append(f"duplicate {key}: {value}")
            seen.add(value)

    parser = cli_module.build_parser(registry)
    group_action = next((a for a in parser._actions if a.dest == "group"), None)
    if group_action is None or not group_action.choices:
        problems.append("the CLI parser has no group subparsers")
    else:
        from gameright.core.registry import GROUP_NAMES

        for group in GROUP_NAMES:
            group_parser = group_action.choices.get(group)
            if group_parser is None:
                problems.append(f"the CLI parser has no {group} group")
                continue
            command_action = next(
                (a for a in group_parser._actions if a.dest == "command"), None
            )
            parsed = sorted(command_action.choices) if command_action else []
            expected = sorted(c.name for c in registry.commands(group))
            if parsed != expected:
                problems.append(
                    f"CLI parser commands for {group} differ from the registry: "
                    f"parser={parsed} registry={expected}"
                )

    lines = [f"contracts: {len(commands)} commands checked"]
    lines += [f"FAIL\t{problem}" for problem in problems]
    if not problems:
        lines.append(
            "every handler resolves, every command is in the CLI parser, "
            "MCP tool names are unique"
        )
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={"commands": len(commands), "problems": len(problems)},
    )


# --------------------------------------------------------------------------
# catalogs — generated surfaces and doc references (demo: tool-docs)
# --------------------------------------------------------------------------

_GAMERIGHT_REF_RE = re.compile(r"gameright\s+(look|prove|shot|ship|doc)\s+([a-z][a-z0-9-]*)")


def catalogs_check(root: Path, registry: Registry | None = None) -> Found:
    """A tree's generated surfaces match the registry; its docs' ``gameright``
    command references name real commands."""
    if not root.is_dir():
        return _missing_root(root, "catalogs")
    registry = registry if registry is not None else load_registry()
    problems: list[str] = []
    notes: list[str] = []

    stale: list[str] = []
    if (root / "generated").is_dir():
        stale = _generate.stale_files(root, registry)
        for name in stale:
            problems.append(
                f"generated/{name} is stale against the registry (regenerate it)"
            )
    else:
        notes.append(
            "no generated/ folder in this tree — the generated-surface "
            "check does not apply here"
        )

    known = {(c.group, c.name) for c in registry.commands()}
    refs = 0
    bad_refs: set[str] = set()
    for dirpath, filenames in _walk(root):
        for name in filenames:
            if not name.endswith(".md"):
                continue
            text = (dirpath / name).read_text(encoding="utf-8-sig", errors="replace")
            for match in _GAMERIGHT_REF_RE.finditer(text):
                refs += 1
                if (match.group(1), match.group(2)) not in known:
                    bad_refs.add(
                        f"{_rel(root, dirpath / name)}: `gameright {match.group(1)} "
                        f"{match.group(2)}` is not a registered command"
                    )
    problems += sorted(bad_refs)

    lines = [
        f"catalogs: {refs} gameright command references in docs, "
        f"{len(stale)} stale generated files"
    ]
    lines += notes
    lines += [f"FAIL\t{problem}" for problem in problems]
    if not problems:
        lines.append(
            "generated surfaces are current and every gameright reference "
            "names a real command"
        )
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={"refs": refs, "stale": len(stale), "problems": len(problems)},
    )


# --------------------------------------------------------------------------
# selftests — run a target repo's own selftests
# --------------------------------------------------------------------------

# A selftest that cannot run because an optional executable or module is
# missing is a SKIP, never a FAIL (demo: check_selftests classify).
_SKIP_RE = re.compile(
    r"ModuleNotFoundError: No module named '[\w.]+'"
    r"|No such file or directory: '[^']*(?:godot|grok|ffmpeg|ffprobe|tesseract"
    r"|chrome|chromium|msedge)[^']*'"
    r"|RESULT SKIP\b",
    re.I,
)

_DISCOVER_MAX_BYTES = 2_000_000

# An actual main guard, not a prose mention of one: this module's own
# source talks about ``__main__`` blocks and --selftest in its docs, and
# a substring test would discover (and run) the checker itself.
_MAIN_GUARD_RE = re.compile(r"^if __name__ == ['\"]__main__['\"]", re.M)

# A real --selftest flag, the demo's own test (check_prove SELFTEST_FLAG):
# an add_argument('--selftest'...) call or a '--selftest' in sys.argv
# test — not a prose or dispatch-table mention of the word.
_SELFTEST_FLAG_RE = re.compile(
    r"""^\s*(?:\w+\.add_argument\(\s*['"]--selftest|.*['"]--selftest['"]\s+in\s+(?:sys\.)?argv\b)""",
    re.M,
)

# Entry dispatchers (a COMMANDS/MODULE table) carry their subcommands'
# flags in prose; the flags live in the modules they dispatch to.
_DISPATCHER_RE = re.compile(r"^(?:COMMANDS|MODULE)\s*=", re.M)


def _classify(rc: int | None, text: str) -> tuple[str, str]:
    if rc is None:
        return "FAIL", "timeout"
    match = _SKIP_RE.search(text)
    if rc == 0:
        if match and match.group(0).upper().startswith("RESULT SKIP"):
            return "SKIP", match.group(0).strip()[:120]
        return "PASS", ""
    if match:
        return "SKIP", match.group(0).strip()[:120]
    lines = [line for line in text.splitlines() if line.strip()]
    # With a traceback, the detail is the exception line after it, not
    # the "Traceback" header or an earlier planted failure (demo's rule).
    tb = max(
        (i for i, line in enumerate(lines) if line.startswith("Traceback")),
        default=-1,
    )
    if tb >= 0:
        exc = [line for line in lines[tb + 1:] if not line[:1].isspace()]
        if exc:
            return "FAIL", ("Traceback: " + exc[0].strip())[:160]
    first = next(
        (line for line in lines if re.search(r"FAIL|Error|Traceback", line)),
        lines[-1] if lines else f"exit {rc}",
    )
    return "FAIL", first.strip()[:160]


def _run(root: Path, argv: list[str], timeout: int) -> tuple[str, str, float]:
    start = time.time()
    try:
        proc = subprocess.run(
            argv,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        status, why = _classify(proc.returncode, proc.stdout + "\n" + proc.stderr)
    except subprocess.TimeoutExpired:
        status, why = _classify(None, "")
    except OSError as exc:
        status, why = "SKIP", f"could not run: {exc}"[:120]
    return status, why, time.time() - start


def discover_selftests(root: Path) -> list[tuple[str, list[str]]]:
    """Standalone ``--selftest`` scripts: any .py outside tests/ that
    advertises the flag and has a ``__main__`` block. The tests/ folder
    itself is run through unittest discovery instead."""
    items: list[tuple[str, list[str]]] = []
    for dirpath, filenames in _walk(root):
        for name in filenames:
            if not name.endswith(".py"):
                continue
            path = dirpath / name
            rel = _rel(root, path)
            if rel.startswith("tests/"):
                continue
            try:
                if path.stat().st_size > _DISCOVER_MAX_BYTES:
                    continue
                src = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if (
                _SELFTEST_FLAG_RE.search(src)
                and _MAIN_GUARD_RE.search(src)
                and not _DISPATCHER_RE.search(src)
            ):
                items.append((rel, [sys.executable, rel, "--selftest"]))
    return sorted(items)


def _git_status(root: Path) -> str | None:
    code, out = _git(root, "status", "--porcelain", "--untracked-files=all")
    return out if code == 0 else None


def selftests_run(root: Path, *, timeout: int = 120) -> Found:
    """Run the target's unittest suite and its --selftest scripts."""
    if not root.is_dir():
        return _missing_root(root, "selftests")
    before = _git_status(root)

    rows: list[tuple[str, str, str, float]] = []
    tests_dir = root / "tests"
    if tests_dir.is_dir() and any(tests_dir.glob("test_*.py")):
        status, why, secs = _run(
            root, [sys.executable, "-m", "unittest", "discover", "-s", "tests"], timeout
        )
        rows.append((status, "tests/ (unittest discover)", why, secs))
    for rel, argv in discover_selftests(root):
        status, why, secs = _run(root, argv, timeout)
        rows.append((status, rel, why, secs))

    if not rows:
        return Found(
            lines=[
                f"No selftests found under {root}: no tests/test_*.py and "
                "no --selftest scripts.",
                "Nothing was run; a tree without selftests is not a failure.",
            ],
            fields={"run": 0},
        )

    tree_changed = before is not None and _git_status(root) != before
    lines = [
        f"{status:4} {secs:5.1f}s {label}" + (f" :: {why}" if why else "")
        for status, label, why, secs in rows
    ]
    if tree_changed:
        lines.append(
            "FAIL\tthe sweep changed the working tree "
            "(git status differs before/after)"
        )
    counts = {key: sum(1 for row in rows if row[0] == key) for key in ("PASS", "FAIL", "SKIP")}
    failed = counts["FAIL"] + (1 if tree_changed else 0)
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields={
            "run": len(rows),
            "passed": counts["PASS"],
            "failed": failed,
            "skipped": counts["SKIP"],
        },
    )


# --------------------------------------------------------------------------
# prove — diff-driven selection over the checks above
# --------------------------------------------------------------------------


def _changed_paths(root: Path, range_spec: str | None) -> list[str] | None:
    """Changed paths for a git range, or the working tree when omitted.

    Returns None when git cannot read the range."""
    if range_spec:
        code, out = _git(root, "diff", "--name-only", range_spec)
        if code != 0:
            return None
        return sorted({line for line in out.splitlines() if line.strip()})
    paths: set[str] = set()
    code, out = _git(root, "diff", "--name-only", "HEAD")
    if code == 0:
        paths |= {line for line in out.splitlines() if line.strip()}
    code, out = _git(root, "ls-files", "--others", "--exclude-standard")
    if code == 0:
        paths |= {line for line in out.splitlines() if line.strip()}
    return sorted(paths)


def prove_diff(
    root: Path,
    *,
    range_spec: str | None = None,
    timeout: int = 120,
    registry: Registry | None = None,
    gates: bool = False,
) -> Found:
    """Select the checks a change set needs, run them, one verdict."""
    if not root.is_dir():
        return _missing_root(root, "a change set")
    code, _ = _git(root, "rev-parse", "--git-dir")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not a git working tree.",
                "Prove reads the change set from git; pass --root with a "
                "repo checkout.",
            ],
            fields={"checks": 0},
        )
    changed = _changed_paths(root, range_spec)
    if changed is None:
        return Found(
            lines=[
                f"git could not read the range {range_spec!r} in {root}.",
                "Pass --range with a range git understands (e.g. "
                "origin/main...HEAD), or omit it for the working tree.",
            ],
            fields={"checks": 0},
        )

    registry = registry if registry is not None else load_registry()
    has_gd = any(path.endswith(".gd") for path in changed)
    has_docs = any(
        path.startswith("design/") or path.endswith(".md") for path in changed
    )
    has_py = any(path.endswith(".py") for path in changed)
    tools_shaped = (root / "generated").is_dir() or (root / "src" / "wdbtools").is_dir()

    plan: list[tuple[str, Found]] = []

    def run(name: str, found: Found) -> None:
        plan.append((name, found))

    if has_gd:
        run("script-cap", script_cap(root))
        if gates:
            from .gates import gd_load

            run(
                "gd-load",
                gd_load(root, base=range_spec, timeout=timeout),
            )
    if has_docs:
        run("load-graph", load_graph(root))
        run("docs-size", docs_size(root))
    if tools_shaped and (has_py or any(p.startswith("generated/") for p in changed)):
        run("contracts", contracts_check(registry))
        run("catalogs", catalogs_check(root, registry))
    if has_py:
        run("selftests", selftests_run(root, timeout=timeout))

    scope = f"range {range_spec}" if range_spec else "working tree"
    if not plan:
        return Found(
            lines=[
                f"prove: {len(changed)} changed path(s) in the {scope}; "
                "no checks selected for them.",
                "Checks are selected by what changed: .gd -> script-cap "
                "(+ gd-load with --gates), design/docs -> load-graph + "
                "docs-size, .py -> selftests (+ contracts/catalogs in a "
                "tools-shaped tree).",
            ],
            fields={"changed": len(changed), "checks": 0},
        )

    lines = [
        f"prove: {len(changed)} changed path(s) in the {scope}, "
        f"{len(plan)} check(s) selected"
    ]
    failed = 0
    saw_pass = False
    for name, found in plan:
        lines.append(f"check {name}: {found.status}")
        if found.status == "FAIL":
            failed += 1
            lines += ["  " + line for line in found.lines]
        elif found.status == "PASS":
            saw_pass = True
    status = "FAIL" if failed else ("PASS" if saw_pass else "INFO")
    return Found(
        lines=lines,
        status=status,
        fields={"changed": len(changed), "checks": len(plan), "failed": failed},
    )


# --------------------------------------------------------------------------
# godot-qa kit surface — dupes / unused (packages/godot-qa)
# --------------------------------------------------------------------------


def _godot_qa_missing(what: str) -> Found:
    return Found(
        lines=[
            f"{what} needs the godot-qa package (packages/godot-qa), which "
            "is not installed for this Python.",
            "Install it with: python3 -m pip install ./packages/godot-qa "
            "(from the tools repo), or run the checker standalone: "
            "python -m godot_qa.",
        ],
        fields={"godot_qa": "missing"},
    )


def dupes_check(
    root: Path,
    *,
    lang: str = "all",
    min_lines: int = 4,
    min_block: int = 8,
    min_run: int = 4,
    min_clone: int = 6,
    gate: bool = False,
    gate_score: int = 12,
    top: int = 40,
) -> Found:
    """Duplicate-code sweep over a tree, via the godot-qa kit's dupes checker."""
    if not root.is_dir():
        return _missing_root(root, "a tree to sweep for duplicates")
    try:
        from godot_qa import dupes as _dupes
    except ImportError:
        return _godot_qa_missing("prove dupes")
    rep = _dupes.run(
        root,
        lang=lang,
        min_lines=min_lines,
        min_block=min_block,
        min_run=min_run,
        min_clone=min_clone,
        gate=gate,
        gate_score=gate_score,
        top=top,
    )
    return Found(lines=rep.lines, status=rep.status, fields=rep.fields)


def unused_check(root: Path, *, limit: int = 24) -> Found:
    """Dead-code sweep over a tree, via the godot-qa kit's unused checker."""
    if not root.is_dir():
        return _missing_root(root, "a tree to sweep for dead code")
    try:
        from godot_qa import unused as _unused
    except ImportError:
        return _godot_qa_missing("prove unused")
    rep = _unused.run(root, limit=limit)
    return Found(lines=rep.lines, status=rep.status, fields=rep.fields)


# --------------------------------------------------------------------------
# handlers — thin registry adapters
# --------------------------------------------------------------------------


def contracts(ctx) -> tuple[str, dict]:
    return _emit(ctx, contracts_check(ctx.registry))


def catalogs(ctx) -> tuple[str, dict]:
    return _emit(ctx, catalogs_check(_root(ctx), ctx.registry))


def script_cap_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        script_cap(
            _root(ctx), limit=int(getattr(ctx.args, "limit", SCRIPT_CAP_BYTES) or SCRIPT_CAP_BYTES)
        ),
    )


def load_graph_cmd(ctx) -> tuple[str, dict]:
    return _emit(ctx, load_graph(_root(ctx)))


def docs_size_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        docs_size(
            _root(ctx),
            limit=int(getattr(ctx.args, "limit", DOCS_SIZE_BYTES) or DOCS_SIZE_BYTES),
            list_all=bool(getattr(ctx.args, "all", False)),
        ),
    )


def selftests(ctx) -> tuple[str, dict]:
    return _emit(
        ctx, selftests_run(_root(ctx), timeout=int(getattr(ctx.args, "timeout", 120) or 120))
    )


def prove(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        prove_diff(
            _root(ctx),
            range_spec=getattr(ctx.args, "range", None),
            timeout=int(getattr(ctx.args, "timeout", 120) or 120),
            registry=ctx.registry,
            gates=bool(getattr(ctx.args, "gates", False)),
        ),
    )


def dupes_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        dupes_check(
            _root(ctx),
            lang=str(getattr(ctx.args, "lang", "all") or "all"),
            min_lines=int(getattr(ctx.args, "min_lines", 4) or 4),
            min_block=int(getattr(ctx.args, "min_block", 8) or 8),
            min_run=int(getattr(ctx.args, "min_run", 4) or 4),
            min_clone=int(getattr(ctx.args, "min_clone", 6) or 6),
            gate=bool(getattr(ctx.args, "gate", False)),
            gate_score=int(getattr(ctx.args, "gate_score", 12) or 12),
            top=int(getattr(ctx.args, "top", 40) or 40),
        ),
    )


def unused_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        unused_check(
            _root(ctx),
            limit=int(getattr(ctx.args, "limit", 24) or 24),
        ),
    )
