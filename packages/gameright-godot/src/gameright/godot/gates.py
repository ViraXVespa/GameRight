"""``gameright prove`` Godot-runtime gates: the demo's gate.py, rebuilt.

Batch 2 of the prove group (batch 1, the static checks, is prove.py).
The tools audit folds gate.py into the same ONE verification surface as
check.py, so these commands speak the same RESULT grammar, take the
same ``--root``, and degrade the same way: a tree that is not a Godot
project, or a machine with no Godot binary, is a plain-words INFO with
exit 0 — never a crash and never a fake PASS.

    gd-load   load scripts inside the real project (autoloads present),
              so a parse or compile error fails (demo: gate.py gd-load)
    import    headless editor import, then a static load of every live
              script — ``--import`` alone parses nothing (demo: import)
    smoke     the phase smokes, ONE command with a mode (demo: gate.py
              smokes + bot-smokes — see the note below)
    warnscan  warning sweep: parse a real Godot run's output into
              findings, optionally diffed against a saved baseline —
              per area (the run that produced each finding), reporting
              NEW and FIXED, failing only on NEW (demo: gate.py
              warnscan, its log parser + per-area baseline diff)
    build     the one batch gate: import + script-cap + load-graph +
              gd-load (+ warnscan when a baseline is given), one verdict
              (demo: gate.py build --batch, its generic core)

One smoke surface, not two: the demo grew ``smokes`` (PC, per
door/job) and ``bot-smokes`` (headless, per phase) into near-identical
commands a fresh session picks between wrongly (the audit names this a
sharp edge). Here there is only ``gameright prove smoke``: ``--mode
headless`` is the bot-smokes behaviour (the CI/Bot path, and the only
mode that runs on a box without a display), ``--mode display`` is the
PC behaviour (real renderer, via xvfb-run when no display is live).
Phase selection is identical in both modes: ``--phases``, or the
target repo's own routes.yaml ``smokes:`` mapping via ``--door`` /
``--job`` — phases are the target game's data, read through
``--root``, never baked into this tool. The phase flag itself is
the game's convention too: a tree declares its spelling as
routes.yaml's top-level ``smoke_flag:`` pattern, with ``{phase}``
where the phase number goes (``--acme-phase{phase}-check``);
undeclared, the default is the original
``--wdb-phase{phase}-smoke``.

Not ported, deliberately: gate.py's ``release`` smoke. It is married to
the demo's own release drive (a game-side autoload, its REL: protocol,
its scripts/debug/ layout) — game content, not a generic gate; the
audit's sketch keeps game-side machinery with the game repos. It stays
a named deferral until a game repo asks for it in its own terms.
Also not here: lint.py's writers (split/move/requal) and dupes/unused
(the audit slates dupes/unused for the later standalone godot-qa kit).

Godot runs write the project's ``.godot/`` import cache inside the
target tree — that is what a gate is; the demo's gates do the same.
Everything else (loader script, file lists) is written to a temp dir,
never into the target. Godot discovery is gameright-core's one
deps-driven finder (``gameright.core.deps.find_program`` over
deps.toml's [godot] entry): ``--godot``, then $GODOT_BIN, then a
``godot`` on PATH, then the pinned install under ~/.local/share/godot
— the same resolution `gameright prove deps` reports on. This module
moved from the root distribution's ``wdbtools`` into the Godot
toolset in step 5 of the reorganization, unchanged in behaviour.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from gameright.core import enginefact
from gameright.core.deps import find_program
from gameright.core.found import Found, _git, _missing_root, _rel, _root, _walk, parse_routes
from gameright.core.doclayout import tree_path

DEFAULT_GATE_TIMEOUT = 180
DEFAULT_SMOKE_TIMEOUT = 120

COMPILE_RE = re.compile(r"Parse Error|Compile Error|Failed to compile|Failed to load script")
HARD_RE = re.compile(r"SCRIPT ERROR:|Parse Error|Compile Error|ERROR: Failed|Lambda capture at index")


# --------------------------------------------------------------------------
# Godot discovery and running
# --------------------------------------------------------------------------


def godot_bin(explicit: str | None = None) -> Path | None:
    """Find a Godot binary: --godot, $GODOT_BIN, PATH, the pinned install.

    The resolution itself is gameright-core's one finder
    (``gameright.core.deps.find_program``, driven by deps.toml's
    [godot] entry) since the step-5 consolidation retired this
    module's own copy — the gates, ship's export, and shot's capture
    had each grown one, and they had diverged. This wrapper keeps
    the gates' long-standing name and signature over it.
    """
    return find_program("godot", explicit)


def _no_godot(what: str) -> Found:
    return Found(
        lines=[
            "No Godot binary found (--godot, $GODOT_BIN, a godot on PATH, "
            "or the pinned install under ~/.local/share/godot).",
            f"Nothing was run for {what}; a machine without Godot is not "
            "a failure of the tree.",
        ],
        fields={"godot": "missing"},
    )


def _not_a_project(root: Path, what: str) -> Found:
    # project_godot=missing, not godot=missing: this refusal is
    # reached before any binary lookup (trace X, #580).
    # The tree's engine fact (issue #949): when the tree
    # declares an engine, the refusal names it — the declared
    # engine is the reason this Godot surface stands down.
    # No fact stands: the standing words, unchanged.
    engine, declared, problem = enginefact.tree_engine(root)
    if problem is not None:
        return Found(lines=[problem], fields={"project_godot": "missing"})
    lines = [
        f"No project.godot under {root}.",
        f"{what} gates a Godot project; this tree has none to run.",
    ]
    if declared and engine == enginefact.GODOT:
        lines.append(
            "The tree declares engine: godot in SETUP_NOTES.md, "
            "but no project.godot stands at its root — the "
            "declaration and the tree disagree."
        )
    elif declared:
        lines.append(
            f"The tree declares engine: {engine} in SETUP_NOTES.md; "
            f"{what} serves Godot trees, and this tree declares "
            "it serves another engine."
        )
    return Found(
        lines=lines,
        fields={"project_godot": "missing"},
    )


def _negative_timeout(timeout: int) -> Found | None:
    """The refusal for a negative --timeout, or None when it is sane.

    A negative timeout expires before Godot starts, so the gate
    would report a timeout that never happened — the same silent
    acceptance the negative prove thresholds had (round-14 audit
    F1 sweep).
    """
    if timeout >= 0:
        return None
    return Found(
        lines=[
            f"--timeout must be 0 or more, got {timeout}: a negative "
            "timeout expires before Godot starts, so the run would "
            "report a timeout that never happened. Nothing was run."
        ],
        status="FAIL",
        fields={"error": "negative-timeout", "timeout": timeout},
    )


@dataclass
class GodotRun:
    exit_code: int | None  # None on timeout
    timed_out: bool
    ms: int
    out: str
    err: str

    @property
    def status(self) -> str:
        if self.timed_out:
            return "TIMEOUT"
        return f"EXIT={self.exit_code}"

    @property
    def text(self) -> str:
        return self.out + "\n" + self.err


def _run_cmd(cmd: list[str], root: Path, timeout: int) -> GodotRun:
    """Run one command line, capturing output; a timeout kills only this run."""
    start = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        return GodotRun(
            proc.returncode, False, int((time.time() - start) * 1000),
            proc.stdout, proc.stderr,
        )
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return GodotRun(None, True, int((time.time() - start) * 1000), out, err)
    except OSError as exc:
        return GodotRun(None, False, int((time.time() - start) * 1000), "", str(exc))


def _run_godot(
    exe: Path, root: Path, argv: list[str], timeout: int
) -> GodotRun:
    """Run Godot once, capturing output; a timeout kills only this run."""
    return _run_cmd([str(exe), *argv], root, timeout)


def _error_lines(text: str, limit: int = 8) -> list[str]:
    """Error/warning lines with their `at:` continuation, demo-style."""
    out: list[str] = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(("SCRIPT ERROR", "ERROR", "WARNING", "Unicode parsing error")):
            entry = line.strip()
            if i + 1 < len(lines) and lines[i + 1].strip().startswith("at:"):
                entry += " " + lines[i + 1].strip()
            if entry not in out:
                out.append(entry[:200])
        if len(out) >= limit:
            break
    return out


# --------------------------------------------------------------------------
# gd-load — load scripts inside the real project
# --------------------------------------------------------------------------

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
        run = _run_godot(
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


def _resolved(root: Path) -> Path:
    """The root as an absolute path. The gates run Godot with
    cwd=root AND --path str(root) built from the same root, so a
    relative root is applied twice (proj1/proj1): Godot exits 1 on a
    healthy project and every gate fails it. found._root resolves
    for CLI callers; resolving at each gate entry keeps the gates
    correct for programmatic callers too."""
    return root.resolve()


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
        _run_godot(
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


# --------------------------------------------------------------------------
# import — headless editor import + static load of every live script
# --------------------------------------------------------------------------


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

    run = _run_godot(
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


# --------------------------------------------------------------------------
# warnscan — parse a run's output into findings; baselines
# --------------------------------------------------------------------------

# (kind, regex on "TAG msg"). First match wins. Ported from the demo's
# bot_warnscan_lib KIND_RULES, trimmed to what a generic run produces.
_KIND_RULES: list[tuple[str, re.Pattern]] = [
    ("env-artifact", re.compile(r"Could not set V-Sync mode")),
    ("env-artifact", re.compile(
        r"res://addons/godot_ai/\S*' resulted in error 'File not found'"
        r"|Failed loading resource: res://addons/godot_ai/"
        r"|Failed to instantiate an autoload, can't load from path: res://addons/godot_ai/"
    )),
    ("leak", re.compile(r"leaked at exit|Cannot get path of node as it is not in a scene tree|RID allocations .* leaked|RIDs? of type .* leaked|resources? still in use")),
    ("script-error", re.compile(r"^SCRIPT ERROR|^USER SCRIPT")),
    ("shader", re.compile(r"^SHADER|(?i:shader)")),
    ("deprecated", re.compile(r"(?i)\bdeprecated\b")),
    ("load-failure", re.compile(r"Failed to load|Resource file not found|Cannot open file|Parse Error")),
    ("engine-condition", re.compile(r'Condition ".*" is true')),
    ("warning", re.compile(r"^(USER )?WARNING")),
    ("error", re.compile(r"^(USER )?ERROR")),
]

_SIGNATURES: list[tuple[str, re.Pattern]] = [
    ("leak", re.compile(r"^(Leaked instance:|Resource still in use:|Orphan StringName:|StringName: \d+ unclaimed|.*Pages in use exist at exit)")),
    ("crash", re.compile(r"handle_crash|Program crashed|Segmentation fault")),
    ("deprecated", re.compile(r"(?i)\bdeprecated\b")),
    ("load-failure", re.compile(r"^WARNSCAN: load_failed=|Failed to load|Parse Error|Compile Error")),
    ("engine-condition", re.compile(r'Condition ".*" is true')),
]

_PREFIX_RE = re.compile(r"^(?P<tag>(?:USER |SHADER )?(?:SCRIPT )?(?:ERROR|WARNING)):\s?(?P<msg>.*)$")
_RES_REF_RE = re.compile(r"(res://[^\s:()]+:\d+)")
_CPP_AT_RE = re.compile(r"^\s*at:\s*(?:.*?\()?([\w./-]+\.(?:cpp|h|mm|c):\d+)")
_BENIGN_RE = re.compile(r"^(P\d+|LOAD|MAP|WARNSCAN|Godot Engine v)\b")

# Kinds that fail a warnscan even with no baseline to diff against.
_HARD_KINDS = ("script-error", "load-failure", "crash", "error")


def _norm(text: str) -> str:
    text = re.sub(r"0x[0-9a-fA-F]+", "0x", text)
    text = re.sub(r":\d{6,}\b", ":ID", text)
    text = re.sub(r"\b\d+(?:\.\d+)?\b", "N", text)
    return re.sub(r"\s+", " ", text).strip()


@dataclass
class WarnFinding:
    kind: str
    msg: str
    norm: str
    site: str
    count: int = 0

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.kind, self.norm, self.site)

    def row(self) -> dict:
        return {"kind": self.kind, "norm": self.norm, "site": self.site}


def _classify(tag: str, msg: str) -> str:
    text = f"{tag} {msg}"
    for kind, rx in _KIND_RULES:
        if rx.search(text):
            return kind
    return "error"


def parse_warn_log(text: str) -> list[WarnFinding]:
    """De-duplicated findings from Godot stdout/stderr text.

    A finding is a WARNING/ERROR/SCRIPT ERROR line (with the ``at:``
    site that follows it) or a non-prefixed signature line (leaks,
    crashes). Harness banner lines are never findings.
    """
    found: dict[tuple[str, str, str], WarnFinding] = {}
    lines = text.splitlines()
    for i, raw in enumerate(lines):
        line = raw.strip()
        if not line or _BENIGN_RE.match(line):
            continue
        match = _PREFIX_RE.match(line)
        if match:
            tag, msg = match.group("tag"), match.group("msg").strip()
            site = ""
            ref = _RES_REF_RE.search(msg)
            if ref:
                site = ref.group(1)
            for nxt in lines[i + 1 : i + 4]:
                cpp = _CPP_AT_RE.match(nxt)
                if cpp:
                    site = site or cpp.group(1)
                    break
                if nxt.strip().startswith("at:") and "res://" in nxt:
                    ref = _RES_REF_RE.search(nxt)
                    if ref:
                        site = site or ref.group(1)
                    break
            kind = _classify(tag, msg)
            norm = _norm(f"{tag}: {msg}")
        else:
            kind = next((k for k, rx in _SIGNATURES if rx.search(line)), None)
            if kind is None:
                continue
            msg, site, norm = line, "", _norm(line)
        finding = WarnFinding(kind=kind, msg=msg, norm=norm, site=site)
        if finding.key in found:
            found[finding.key].count += 1
        else:
            finding.count = 1
            found[finding.key] = finding
    return sorted(found.values(), key=lambda f: (f.kind, f.norm, f.site))


# Kinds that never enter a baseline's diffable set: env artifacts are
# this machine, not the tree; leaks are the demo's exclusion — their
# counts vary run to run, so a leak row can neither stand in a baseline
# nor fail a diff as new (demo: the diffable set is the non-leak rows).
_NON_DIFFABLE_KINDS = ("env-artifact", "leak")


def _baseline_rows(findings: list[WarnFinding], area: str = "") -> list[dict]:
    """Baseline rows for one area of the scan: the diffable findings,
    each recorded against the area (the run — import, boot) that
    produced it. Rows from an older, unscoped baseline carry no area;
    ``_baseline_diff`` reads those as the legacy pool."""
    return [
        {"area": area, **f.row()}
        for f in findings
        if f.kind not in _NON_DIFFABLE_KINDS
    ]


def _merge_area_findings(
    findings_by_area: dict[str, list[WarnFinding]],
) -> list[WarnFinding]:
    """The scan's findings as one list for the report and the
    no-baseline verdict: de-duplicated across areas by finding key,
    counts summed — the same list the pre-scoping scan built by
    parsing the runs' joined output."""
    merged: dict[tuple[str, str, str], WarnFinding] = {}
    for area_findings in findings_by_area.values():
        for finding in area_findings:
            if finding.key in merged:
                merged[finding.key].count += finding.count
            else:
                merged[finding.key] = WarnFinding(
                    kind=finding.kind, msg=finding.msg, norm=finding.norm,
                    site=finding.site, count=finding.count,
                )
    return sorted(merged.values(), key=lambda f: (f.kind, f.norm, f.site))


def _row_key(row: dict) -> tuple[str, str, str]:
    return (str(row.get("kind")), str(row.get("norm")), str(row.get("site")))


def _baseline_diff(
    base_data: list[dict],
    rows_by_area: dict[str, list[dict]],
    clean_areas: set[str],
) -> tuple[list[dict], list[dict], list[str]]:
    """Diff the current scan's rows against a saved baseline, per area
    (demo: the non-leak diff — NEW and FIXED, failing only on NEW).

    A current row is NEW when neither its own area's baseline rows nor
    the legacy pool holds it. A scoped baseline row is FIXED when its
    area ran cleanly in this scan and the finding no longer stands
    there; rows whose area did not run cleanly are not judged — an
    area that did not run cannot report fixes. Legacy rows (no area:
    baselines saved before per-area scoping) match findings in any
    area and are never reported FIXED; the notes name every one of
    these shapes plainly rather than letting a scope pass silently.
    """
    scoped: dict[str, dict[tuple[str, str, str], dict]] = {}
    legacy: dict[tuple[str, str, str], dict] = {}
    undiffable = 0
    for row in base_data:
        if str(row.get("kind")) in _NON_DIFFABLE_KINDS:
            undiffable += 1
            continue
        area = str(row.get("area") or "")
        if area:
            scoped.setdefault(area, {})[_row_key(row)] = row
        else:
            legacy[_row_key(row)] = row

    current: dict[str, dict[tuple[str, str, str], dict]] = {
        area: {_row_key(r): r for r in rows}
        for area, rows in rows_by_area.items()
    }

    new_rows: list[dict] = []
    for area, rows in rows_by_area.items():
        area_keys = scoped.get(area, {})
        for row in rows:
            key = _row_key(row)
            if key not in area_keys and key not in legacy:
                new_rows.append(row)

    fixed_rows: list[dict] = []
    unjudged: dict[str, int] = {}
    for area, rows in scoped.items():
        if area not in clean_areas:
            unjudged[area] = len(rows)
            continue
        here = current.get(area, {})
        # Rebuilt from the key, not the file's dict: a hand-written
        # baseline row may carry non-string or missing fields, and
        # the report renders these rows directly.
        fixed_rows += [
            {"area": area, "kind": k[0], "norm": k[1], "site": k[2]}
            for k in rows
            if k not in here
        ]

    notes: list[str] = []
    if undiffable:
        notes.append(
            f"baseline holds {undiffable} row(s) of kinds that are "
            "never diffed (env artifacts and leaks — this machine and "
            "run-to-run counts, not the tree); they are neither new "
            "nor fixed here."
        )
    if legacy:
        notes.append(
            f"baseline holds {len(legacy)} row(s) with no area — they "
            "predate per-area scoping: they match findings in any area "
            "(so those findings are not new) and are never reported "
            "fixed. Re-save the baseline (--save-baseline) to scope it."
        )
    if unjudged:
        names = ", ".join(
            f"{area} ({count})" for area, count in sorted(unjudged.items())
        )
        notes.append(
            f"not judged: baseline rows in area(s) {names} — those "
            "areas did not run cleanly in this scan, so their rows "
            "are neither new nor fixed."
        )
    if not legacy:
        for area, rows in rows_by_area.items():
            if rows and area not in scoped:
                notes.append(
                    f"area '{area}' has no rows in the baseline — its "
                    f"{len(rows)} finding(s) count as new (the area "
                    "was clean, or did not run, when the baseline "
                    "was saved)."
                )
    return new_rows, fixed_rows, notes


# The scan's areas: the runs a sweep performs, named as the
# baselines name them. --areas selects among them (the demo's
# run-selection surface, in this scan's own terms); --list prints
# the table.
_WARNSCAN_AREAS: tuple[tuple[str, str], ...] = (
    ("import", "the headless editor import — the project loaded as "
               "the editor loads it"),
    ("boot", "the main scene run headless for 30 frames — the game's "
             "own startup path; runs only when project.godot "
             "declares a main scene"),
)


def _warnscan_area_selection(
    spec: str | None,
) -> tuple[list[str], Found | None]:
    """The areas a --areas spec selects, or the refusal for a bad one.

    No spec selects every area. An unknown name — or a spec naming
    nothing — refuses before anything runs: a sweep scoped to an
    area that does not exist would scan nothing and call it clean.
    """
    names = [name for name, _ in _WARNSCAN_AREAS]
    if spec is None:
        return names, None
    picked = [p for p in re.split(r"[,\s]+", spec.strip()) if p]
    bad = [p for p in picked if p not in names]
    if bad or not picked:
        what = (
            f"unknown warnscan area(s): {', '.join(bad)}"
            if bad
            else "--areas named no areas"
        )
        return [], Found(
            lines=[
                f"{what} — the scan's areas are {', '.join(names)} "
                "(see --list). Nothing was run."
            ],
            status="FAIL",
            fields={"error": "unknown-area", "areas": ",".join(bad)},
        )
    return [n for n in names if n in picked], None


def _bad_repeat(repeat: int) -> Found | None:
    """The refusal for a --repeat under 1, or None when it is sane."""
    if repeat >= 1:
        return None
    return Found(
        lines=[
            f"--repeat must be 1 or more, got {repeat}: a sweep that "
            "runs zero times scans nothing and would call the silence "
            "clean. Nothing was run."
        ],
        status="FAIL",
        fields={"error": "bad-repeat", "repeat": repeat},
    )


def _warnscan_document(
    root: Path,
    *,
    status: str,
    sweeps: list[dict[str, GodotRun]],
    findings: list[WarnFinding],
    presence: dict[tuple[str, str, str], int],
    repeat: int,
    new_rows: list[dict],
    fixed_rows: list[dict],
    notes: list[str],
    baseline: str | None,
) -> str:
    """The findings as a Markdown document (the demo's --out-md):
    the same facts the report prints, in the form a reader keeps."""
    out = [
        f"# warnscan findings — {root}",
        "",
        f"- verdict: {status}",
        f"- sweeps: {repeat}",
        "- runs: " + "; ".join(
            ", ".join(f"{name} {run.status}" for name, run in sweep.items())
            for sweep in sweeps
        ),
        f"- findings: {len(findings)} distinct "
        f"({sum(f.count for f in findings)} lines)",
        "",
        "## Findings",
        "",
    ]
    if findings:
        out += ["| kind | finding | site | lines |"
                + (" sweeps |" if repeat > 1 else ""),
                "| --- | --- | --- | --- |" + (" --- |" if repeat > 1 else "")]
        for f in findings:
            row = (
                f"| {f.kind} | {f.msg[:140].replace('|', '/')} "
                f"| {f.site} | {f.count} |"
            )
            if repeat > 1:
                row += f" {presence.get(f.key, 0)} of {repeat} |"
            out.append(row)
    else:
        out.append("No findings.")
    if baseline:
        out += ["", f"## Baseline diff (vs {baseline})", ""]
        out += [f"NEW\t{r['area']}\t{r['kind']}\t{r['norm'][:140]}"
                for r in new_rows]
        out += [f"FIXED\t{r['area']}\t{r['kind']}\t{r['norm'][:140]}"
                for r in fixed_rows]
        if not new_rows and not fixed_rows:
            out.append("No differences.")
        out += [f"- {note}" for note in notes]
    return "\n".join(out) + "\n"


def warnscan(
    root: Path,
    *,
    baseline: str | None = None,
    save_baseline: str | None = None,
    timeout: int = DEFAULT_SMOKE_TIMEOUT,
    godot: str | None = None,
    areas: str | None = None,
    list_areas: bool = False,
    repeat: int = 1,
    out_md: str | None = None,
) -> Found:
    """Run the project headless, parse its output, diff vs a baseline."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    if (bad := _bad_repeat(repeat)) is not None:
        return bad
    root = _resolved(root)
    if not root.is_dir():
        return _missing_root(root, "a project to scan")
    if not (root / "project.godot").is_file():
        return _not_a_project(root, "warnscan")
    selected, refusal = _warnscan_area_selection(areas)
    if refusal is not None:
        return refusal
    project_text = (root / "project.godot").read_text(encoding="utf-8", errors="replace")
    has_main = bool(re.search(r"run/main_scene\s*=", project_text))
    if list_areas:
        lines = [
            "warnscan areas — the runs a sweep performs "
            "(--areas selects among them):",
        ]
        lines += [f"{name} — {desc}" for name, desc in _WARNSCAN_AREAS]
        if not has_main:
            lines.append(
                "boot will not run on this tree: project.godot "
                "declares no main scene."
            )
        return Found(
            lines=lines,
            fields={"areas": ",".join(name for name, _ in _WARNSCAN_AREAS)},
        )
    exe = godot_bin(godot)
    if exe is None:
        return _no_godot("warnscan")

    # The sweep runs once per repeat (the flakiness pass): each area
    # runs in every sweep, and the scan reads the union — a finding
    # seen in any sweep stands in the scan, and its presence count
    # (in how many sweeps it appeared) names it intermittent when
    # it did not appear in all of them.
    sweeps: list[dict[str, GodotRun]] = []
    for _ in range(repeat):
        runs: dict[str, GodotRun] = {}
        if "import" in selected:
            runs["import"] = _run_godot(
                exe, root,
                ["--headless", "--editor", "--import", "--path", str(root),
                 "--quit"],
                timeout,
            )
        if "boot" in selected and has_main:
            runs["boot"] = _run_godot(
                exe, root,
                ["--headless", "--audio-driver", "Dummy", "--path", str(root),
                 "--quit-after", "30"],
                timeout,
            )
        sweeps.append(runs)

    # Each run is parsed on its own so every finding keeps the area
    # (the run — import, boot) that produced it; baselines are scoped
    # per area, as the demo's were. The report and the no-baseline
    # verdict read the merged list, exactly as the joined parse read.
    findings_by_area: dict[str, list[WarnFinding]] = {}
    presence: dict[tuple[str, str, str], int] = {}
    for runs in sweeps:
        seen: set[tuple[str, str, str]] = set()
        for name, run in runs.items():
            parsed = parse_warn_log(run.text)
            findings_by_area[name] = _merge_area_findings(
                {name: findings_by_area.get(name, []), "sweep": parsed}
            )
            seen |= {f.key for f in parsed}
        for key in seen:
            presence[key] = presence.get(key, 0) + 1
    findings = _merge_area_findings(findings_by_area)
    rows_by_area = {
        name: _baseline_rows(area_findings, name)
        for name, area_findings in findings_by_area.items()
    }
    rows = [row for area_rows in rows_by_area.values() for row in area_rows]
    by_kind: dict[str, int] = {}
    for finding in findings:
        by_kind[finding.kind] = by_kind.get(finding.kind, 0) + 1

    lines: list[str] = []
    if repeat > 1:
        for i, runs in enumerate(sweeps, 1):
            lines.append(
                f"warnscan sweep {i} of {repeat}: "
                + ", ".join(f"{name} {run.status}" for name, run in runs.items())
            )
    else:
        lines.append(
            "warnscan: "
            + ", ".join(
                f"{name} {run.status}"
                for name, run in sweeps[0].items()
            )
        )
    if areas is not None:
        skipped = [n for n, _ in _WARNSCAN_AREAS if n not in selected]
        lines.append(
            "areas: " + ", ".join(selected)
            + (
                f" (not scanned: {', '.join(skipped)} — their "
                "baseline rows are not judged)"
                if skipped else ""
            )
        )
    if "boot" in selected and not has_main:
        lines.append(
            "area boot did not run: project.godot declares no main "
            "scene (its baseline rows, if any, are not judged)."
        )
    lines.append(
        f"findings: {len(findings)} distinct "
        f"({sum(f.count for f in findings)} lines) — "
        + (", ".join(f"{k}={v}" for k, v in sorted(by_kind.items())) or "none")
    )
    if repeat > 1:
        intermittent = [f for f in findings if presence.get(f.key, 0) < repeat]
        lines.append(
            f"repeat: {repeat} sweeps — "
            f"{len(findings) - len(intermittent)} finding(s) in every "
            f"sweep, {len(intermittent)} intermittent"
        )
    for finding in findings[:15]:
        lines.append(
            f"{finding.kind}\t{finding.msg[:140]}"
            + (f"\t({finding.site})" if finding.site else "")
            + (f"\tx{finding.count}" if finding.count > 1 else "")
            + (
                f"\tintermittent: in {presence.get(finding.key, 0)} "
                f"of {repeat} sweeps"
                if repeat > 1 and presence.get(finding.key, 0) < repeat
                else ""
            )
        )

    # A run that died (nonzero exit, or killed on timeout) produced no
    # trustworthy output to scan: before the relative-root fix, a dead
    # import run parsed to zero findings and this scan PASSed a project
    # it never actually ran. A dead run fails the scan outright,
    # whatever the findings — or the baseline — say.
    dead = [
        f"{name} {run.status}"
        + (f" (sweep {i})" if repeat > 1 else "")
        for i, sweep in enumerate(sweeps, 1)
        for name, run in sweep.items()
        if run.timed_out or run.exit_code != 0
    ]
    if dead:
        lines.append(
            "run failure: " + ", ".join(dead) + " — a run that did not "
            "finish cleanly cannot give a clean scan, so the scan "
            "fails whatever the findings say."
        )

    new_rows: list[dict] = []
    fixed_rows: list[dict] = []
    notes: list[str] = []
    if save_baseline:
        target = Path(save_baseline).expanduser()
        # A save writes the areas this scan ran. When some area did
        # not run (scoped by --areas, or boot with no main scene to
        # run), an existing baseline's rows for the uncovered areas
        # are kept: a partial scan may refresh what it saw, it may
        # not erase what it did not.
        uncovered = [
            name for name, _ in _WARNSCAN_AREAS
            if name not in findings_by_area
        ]
        kept: list[dict] = []
        if uncovered and target.is_file():
            try:
                existing = json.loads(target.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                existing = None
            if not isinstance(existing, list) or not all(
                isinstance(r, dict) for r in existing
            ):
                return Found(
                    lines=lines + [
                        f"baseline at {target} exists but is not "
                        "readable JSON; this scan did not cover "
                        f"area(s) {', '.join(uncovered)}, so saving "
                        "over it would lose their rows. Fix or remove "
                        "the file, or save to a new path. Nothing "
                        "was written."
                    ],
                    status="FAIL",
                    fields={"findings": len(findings), "new": 0, "fixed": 0},
                )
            kept = [
                r for r in existing
                if str(r.get("area") or "") not in findings_by_area
            ]
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                json.dumps(kept + rows, indent=1) + "\n", encoding="utf-8"
            )
        except OSError as exc:
            return Found(
                lines=lines + [
                    f"baseline could not be saved to {target}: "
                    f"{exc.strerror or exc}"
                ],
                status="FAIL",
                fields={"findings": len(findings), "new": 0, "fixed": 0},
            )
        lines.append(f"baseline saved: {target} ({len(kept) + len(rows)} findings)")
        if uncovered and kept:
            lines.append(
                "scoped save: this scan covered "
                f"{', '.join(sorted(findings_by_area))}; {len(kept)} "
                f"row(s) for the area(s) it did not cover "
                f"({', '.join(uncovered)}) were kept from the "
                "existing baseline — a partial scan does not erase "
                "the areas it did not run."
            )
        elif uncovered:
            lines.append(
                "scoped save: this baseline holds rows for "
                f"{', '.join(sorted(findings_by_area))} only — "
                f"{', '.join(uncovered)} "
                f"{'has' if len(uncovered) == 1 else 'have'} no rows "
                "in it, so their findings will count as new against "
                "this baseline."
            )
        if repeat > 1:
            shaky = [
                r for r in rows
                if presence.get((r["kind"], r["norm"], r["site"]), 0) < repeat
            ]
            if shaky:
                lines.append(
                    f"the saved rows are the union over {repeat} "
                    f"sweeps; {len(shaky)} of them are intermittent "
                    f"(seen in fewer than {repeat} sweeps) and stand "
                    "in the baseline — a later scan reports them "
                    "fixed only when no sweep sees them."
                )
    if baseline:
        base_path = Path(baseline).expanduser()
        if not base_path.is_file():
            return Found(
                lines=lines + [f"baseline not found: {base_path}"],
                status="FAIL",
                fields={"findings": len(findings), "new": 0, "fixed": 0},
            )
        try:
            base_data = json.loads(base_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return Found(
                lines=lines + [f"baseline is not readable JSON: {base_path}"],
                status="FAIL",
                fields={"findings": len(findings), "new": 0, "fixed": 0},
            )
        if not isinstance(base_data, list) or not all(isinstance(r, dict) for r in base_data):
            return Found(
                lines=lines + [f"baseline is not a list of findings: {base_path}"],
                status="FAIL",
                fields={"findings": len(findings), "new": 0, "fixed": 0},
            )
        # FIXED is judged only for areas whose runs finished
        # cleanly — in every sweep, when the scan repeats: an area
        # that did not run (or died trying) cannot report fixes —
        # its baseline rows stand unjudged, and the diff notes say
        # so (demo: rows from areas not run are not FIXED).
        clean_areas = {
            name
            for name in findings_by_area
            if all(
                not sweep[name].timed_out and sweep[name].exit_code == 0
                for sweep in sweeps
                if name in sweep
            )
        }
        new_rows, fixed_rows, notes = _baseline_diff(
            base_data, rows_by_area, clean_areas
        )
        lines.append(
            f"baseline diff: {len(new_rows)} new finding(s), "
            f"{len(fixed_rows)} fixed"
        )
        lines += [
            f"NEW\t{r['area']}\t{r['kind']}\t{r['norm'][:140]}"
            + (f"\t({r['site']})" if r["site"] else "")
            for r in new_rows[:10]
        ]
        lines += [
            f"FIXED\t{r['area']}\t{r['kind']}\t{r['norm'][:140]}"
            + (f"\t({r['site']})" if r["site"] else "")
            for r in fixed_rows[:10]
        ]
        lines += notes
        failed = bool(new_rows) or bool(dead)
    else:
        hard = [f for f in findings if f.kind in _HARD_KINDS]
        failed = bool(hard) or bool(dead)
        if hard:
            lines.append(f"{len(hard)} hard finding(s) fail the scan (no baseline given)")
    status = "FAIL" if failed else "PASS"
    fields: dict = {
        "findings": len(findings),
        "new": len(new_rows),
        "fixed": len(fixed_rows),
        "godot": str(exe),
    }
    if areas is not None:
        fields["areas"] = ",".join(selected)
    if repeat > 1:
        fields["repeat"] = repeat
    if out_md:
        doc_target = Path(out_md).expanduser()
        document = _warnscan_document(
            root,
            status=status,
            sweeps=sweeps,
            findings=findings,
            presence=presence,
            repeat=repeat,
            new_rows=new_rows,
            fixed_rows=fixed_rows,
            notes=notes,
            baseline=baseline,
        )
        try:
            doc_target.parent.mkdir(parents=True, exist_ok=True)
            doc_target.write_text(document, encoding="utf-8")
        except OSError as exc:
            return Found(
                lines=lines + [
                    f"findings document could not be written to "
                    f"{doc_target}: {exc.strerror or exc}"
                ],
                status="FAIL",
                fields=fields,
            )
        lines.append(f"findings document: {doc_target}")
        fields["document"] = str(doc_target)
    return Found(lines=lines, status=status, fields=fields)


# --------------------------------------------------------------------------
# smoke — ONE surface; headless (bot) and display (PC) are modes
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# build — the one batch gate, composing the others
# --------------------------------------------------------------------------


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

    from .prove import script_cap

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


# --------------------------------------------------------------------------
# handlers — thin registry adapters
# --------------------------------------------------------------------------


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _split(value) -> list[str]:
    if not value:
        return []
    return [part for part in re.split(r"[,\s]+", str(value)) if part]


def gd_load_cmd(ctx) -> tuple[str, dict]:
    files = _split(getattr(ctx.args, "files", None)) or None
    return _emit(
        ctx,
        gd_load(
            _root(ctx),
            files=files,
            all_files=bool(getattr(ctx.args, "all", False)),
            base=getattr(ctx.args, "base", None),
            timeout=int(getattr(ctx.args, "timeout", DEFAULT_GATE_TIMEOUT) or DEFAULT_GATE_TIMEOUT),
            godot=getattr(ctx.args, "godot", None),
        ),
    )


def import_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        godot_import(
            _root(ctx),
            timeout=int(getattr(ctx.args, "timeout", DEFAULT_GATE_TIMEOUT) or DEFAULT_GATE_TIMEOUT),
            godot=getattr(ctx.args, "godot", None),
            static=not bool(getattr(ctx.args, "no_static", False)),
        ),
    )


def smoke_cmd(ctx) -> tuple[str, dict]:
    raw = _split(getattr(ctx.args, "phases", None))
    phases: list[int] = []
    for token in raw:
        if not token.isdigit():
            return _emit(
                ctx,
                Found(
                    lines=[
                        f"bad phase {token!r} in --phases (comma list of "
                        "phase numbers, e.g. 1,2,6)."
                    ],
                    status="FAIL",
                    fields={"phases": ""},
                ),
            )
        phases.append(int(token))
    return _emit(
        ctx,
        smokes(
            _root(ctx),
            phases=phases or None,
            door=str(getattr(ctx.args, "door", "") or ""),
            job=str(getattr(ctx.args, "job", "") or ""),
            mode=str(getattr(ctx.args, "mode", "headless") or "headless"),
            timeout=int(getattr(ctx.args, "timeout", DEFAULT_SMOKE_TIMEOUT) or DEFAULT_SMOKE_TIMEOUT),
            godot=getattr(ctx.args, "godot", None),
        ),
    )


def warnscan_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        warnscan(
            _root(ctx),
            baseline=getattr(ctx.args, "baseline", None),
            save_baseline=getattr(ctx.args, "save_baseline", None),
            timeout=int(getattr(ctx.args, "timeout", DEFAULT_SMOKE_TIMEOUT) or DEFAULT_SMOKE_TIMEOUT),
            godot=getattr(ctx.args, "godot", None),
            areas=getattr(ctx.args, "areas", None),
            list_areas=bool(getattr(ctx.args, "list", False)),
            repeat=int(getattr(ctx.args, "repeat", 1) or 1),
            out_md=getattr(ctx.args, "out_md", None),
        ),
    )


def build_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        build_gate(
            _root(ctx),
            timeout=int(getattr(ctx.args, "timeout", DEFAULT_GATE_TIMEOUT) or DEFAULT_GATE_TIMEOUT),
            godot=getattr(ctx.args, "godot", None),
            baseline=getattr(ctx.args, "baseline", None),
        ),
    )
