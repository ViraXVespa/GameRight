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
the deps declaration's [godot] entry): ``--godot``, then $GODOT_BIN, then a
``godot`` on PATH, then the pinned install under ~/.local/share/godot
— the same resolution `gameright prove deps` reports on. This module
moved from the root distribution's ``wdbtools`` into the Godot
toolset in step 5 of the reorganization, unchanged in behaviour.
"""
from __future__ import annotations
import subprocess
from .baseline import _baseline_rows  # noqa: F401
from .commands import (
    build_cmd,  # noqa: F401
    gd_load_cmd,  # noqa: F401
    import_cmd,  # noqa: F401
    smoke_cmd,  # noqa: F401
    warnscan_cmd,  # noqa: F401
)
from .load import (
    gd_load,  # noqa: F401
    godot_import,  # noqa: F401
)
from .runner import (
    COMPILE_RE,  # noqa: F401
    DEFAULT_GATE_TIMEOUT,  # noqa: F401
    DEFAULT_SMOKE_TIMEOUT,  # noqa: F401
    GodotRun,  # noqa: F401
    HARD_RE,  # noqa: F401
    godot_bin,  # noqa: F401
)
from .smoke import (
    DEFAULT_SMOKE_FLAG,  # noqa: F401
    _smoke_argv,  # noqa: F401
    _smoke_fatal,  # noqa: F401
    build_gate,  # noqa: F401
    smoke_fatal_lines,  # noqa: F401
    smoke_flag_pattern,  # noqa: F401
    smoke_phases_for,  # noqa: F401
    smokes,  # noqa: F401
)
from .warnlog import (
    WarnFinding,  # noqa: F401
    parse_warn_log,  # noqa: F401
)
from .warnscan import warnscan  # noqa: F401
