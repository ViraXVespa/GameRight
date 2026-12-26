from __future__ import annotations
import io
import tempfile
from pathlib import Path
from .. import (
    cisetup,
    enginefact,
    memberplace,
    platformfact,
    routegen,
    scenarioprofile,
    skillplace,
)
from ..found import (
    Found,
    _missing_root,
    _rel,
    _root,
    _tree_root_from,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from ..doclayout import canonical_rel, relocate_rel, relocate_text, tree_path
from .constants import AGENTS_REL, CORPUS_EXEMPT_PREFIXES, KEBAB_RE, MODULES, MODULE_PARAMS, README_REL, ROADMAP_BEGIN, ROADMAP_END, STARTER_BEGIN, STARTER_END, _is_starter_path, _routed_refs


def _run_cli(
    argv: list[str], prefix: str = "gameright-starter-"
) -> tuple[int, list[str]]:
    """Dispatch one command through the CLI itself — the path a
    user takes — with its output captured. Mirrors
    commitrender's CLI dispatch: the buffer is the stream, the log
    root is a throwaway temp dir. The one copy of this helper
    (issue #288): doc's scaffold imports it and passes its own
    ``prefix`` so its temp dirs keep the scaffold name."""
    from .. import cli

    buffer = io.StringIO()
    with tempfile.TemporaryDirectory(prefix=prefix) as logs:
        try:
            code = cli.main(argv, stream=buffer, log_root=Path(logs))
        except SystemExit:
            code = 2
    lines = [line for line in buffer.getvalue().splitlines() if line.strip()]
    return code, lines


def _result_line(lines: list[str]) -> str:
    for line in reversed(lines):
        if line.startswith("RESULT"):
            return line
    return lines[-1] if lines else "(no output)"


def _validate(plan_args: dict) -> str | None:
    """The plain-words argument refusals, checked before
    anything is read or written. Returns the problem, or None."""
    topic = plan_args["topic"]
    if not KEBAB_RE.fullmatch(topic):
        return (
            f"--topic {topic!r} is not a kebab-case slug "
            "(lowercase letters, digits and dashes, starting with "
            "a letter or digit); the topic names the door file "
            f"design/<topic>.md, so it must be one."
        )
    for label, values in (
        ("surface", plan_args["surfaces"]),
        ("language", plan_args["languages"]),
        ("machine", plan_args["machines"]),
        ("tool-area", plan_args["tool_areas"]),
        ("code-root", plan_args["code_roots"]),
        ("route", plan_args["routes"]),
        ("agent", plan_args["agents"]),
    ):
        for value in values:
            if label == "code-root":
                if not value or value.startswith("/") or ".." in value.split("/"):
                    return (
                        f"--code-root {value!r} is not a plain "
                        "tree-relative folder name; code roots are "
                        "descriptive names inside the tree, never "
                        "absolute paths."
                    )
            elif not KEBAB_RE.fullmatch(value):
                return (
                    f"--{label} {value!r} is not a kebab-case slug; "
                    f"it names a file (protocol/{label}-<name>.md "
                    "or a routes key), so it must be one."
                )
    scenario = plan_args.get("scenario")
    if scenario is not None and scenario not in scenarioprofile.PROFILES:
        return scenarioprofile.unknown_problem(scenario, flag=True)
    engine = plan_args.get("engine")
    if engine is not None and engine not in enginefact.ENGINES:
        return enginefact.unknown_problem(engine, flag=True)
    source_control = plan_args.get("source_control")
    if (
        source_control is not None
        and source_control not in scenarioprofile.SOURCE_CONTROL_STATES
    ):
        return scenarioprofile.source_control_problem(
            source_control, flag=True)
    read_only = plan_args.get("read_only")
    if read_only is not None and read_only not in ("true", "false"):
        return scenarioprofile.read_only_problem(read_only, flag=True)
    understand_web_search = plan_args.get("understand_web_search")
    if understand_web_search is not None and understand_web_search not in (
        "true",
        "false",
    ):
        return scenarioprofile.understand_web_search_problem(
            understand_web_search, flag=True
        )
    unknown = [m for m in plan_args["modules"] if m not in MODULES]
    if unknown:
        menu = ", ".join(sorted(MODULES))
        return (
            f"Unknown starter module(s): {', '.join(unknown)}. "
            f"The menu is: {menu}. Nothing was written."
        )
    for module, (param, _pattern) in MODULE_PARAMS.items():
        if module in plan_args["modules"] and not plan_args[
            {"language": "languages", "machine": "machines",
             "tool-area": "tool_areas"}[param]
        ]:
            return (
                f"The {module} module names its files from "
                f"--{param}, and none was given: it would lay "
                "down nothing while claiming to be installed. "
                f"Pass at least one --{param}, or drop "
                f"--module {module}. Nothing was written."
            )
    return None


def _existing_corpus(root: Path, plan_files: dict[str, str]) -> list[str]:
    """Docs under design/ or protocol/ that the starter did not
    write and does not own — the signal that this tree needs the
    classification worksheet before any lay-down."""
    routed = _routed_refs(root)
    found: list[str] = []
    for folder in ("design", "protocol"):
        base = tree_path(root, folder)
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.md")):
            rel = _rel(root, path)
            canon = canonical_rel(root, rel)
            if rel in plan_files or canon.startswith(CORPUS_EXEMPT_PREFIXES):
                continue
            if _is_starter_path(canon) or rel in routed or canon in routed:
                continue
            found.append(rel)
    return found


def _agents_plan(root: Path, section: str, force: bool) -> tuple[str, str | None]:
    """What happens to AGENTS.md: (action, problem). Actions:
    create / append / skip / replace / conflict."""
    path = root / AGENTS_REL
    if not path.is_file():
        return "create", None
    text = path.read_text(encoding="utf-8", errors="replace")
    if STARTER_BEGIN not in text:
        return "append", None
    begin = text.index(STARTER_BEGIN)
    end = text.index(STARTER_END) + len(STARTER_END) if STARTER_END in text else -1
    if end < 0:
        return "conflict", (
            f"{AGENTS_REL} has a starter begin marker without its "
            "end marker; fix the markers by hand, then re-run."
        )
    if text[begin:end] == section:
        return "skip", None
    if force:
        return "replace", None
    return "conflict", None


def _readme_plan(root: Path) -> str:
    """What happens to the root README.md: create / append-markers
    / skip. Its prose is never the starter's to rewrite."""
    path = root / README_REL
    if not path.is_file():
        return "create"
    text = path.read_text(encoding="utf-8", errors="replace")
    if ROADMAP_BEGIN in text and ROADMAP_END in text:
        return "skip"
    return "append-markers"
