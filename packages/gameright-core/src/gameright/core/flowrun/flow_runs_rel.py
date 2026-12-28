from __future__ import annotations
import importlib
import json
import re
from pathlib import Path
from ..found import _clip, _rel, _subset_scan_problem, parse_routes
from ..found.codemaprows import read_codemap_rows
from ..doclayout import tree_path


FLOW_RUNS_REL = "flow-runs"


RECORD_NAME = "record.json"


PACKET_NAME = "packet.md"


MAX_TARGETS = 5


_RUN_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*$")


_WORD_RE = re.compile(r"[a-z0-9]+")


def _name_matches(name: str, lowered_task: str, task_words: set[str]) -> bool:
    """Whether the task names a declared area or route: the
    whole name in the task's text, or every word of the name
    (three letters or more) among the task's words."""
    name = name.strip().lower()
    if not name:
        return False
    if name in lowered_task:
        return True
    words = [word for word in _WORD_RE.findall(name) if len(word) >= 3]
    return bool(words) and all(word in task_words for word in words)


def _codemap_areas(root: Path) -> list[str]:
    """The tree's declared areas, in code-map order: the
    first cell of each table row, its text before the —
    gloss, from the code map's rows — the authored source
    design/code-map-rows.md where the split stands, else a
    materialized map (the candidates look context reads)."""
    path = None
    for candidate in (
        "design/code-map-rows.md",
        "design/code-map.md",
        "design/codemap.md",
    ):
        if (root / candidate).is_file():
            path = root / candidate
            break
    if path is None:
        return []
    if path == root / "design/code-map-rows.md":
        # The rows may stand as fragments (GR #2493): the
        # composed text is the read. This read is best-effort
        # context, so a refused composition yields no areas,
        # as an unreadable file does.
        composed, problem = read_codemap_rows(root)
        if problem or composed is None:
            return []
        text = composed
    else:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return []
    areas: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not cells:
            continue
        head = cells[0].split(" — ")[0].strip().strip("`").strip()
        if not head or head.lower() in ("system", "area", "name"):
            continue
        if set(head) <= set("-: "):
            continue
        if head not in areas:
            areas.append(head)
    return areas


def _route_names(root: Path) -> list[str]:
    """The tree's declared route names, in routes order:
    the top-level keys of design/routes.yaml."""
    path = tree_path(root, 'design') / "routes.yaml"
    if not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return []
    if _subset_scan_problem(text, "routes", lambda line: _clip(line, 80)):
        return []
    data = parse_routes(text)
    if not isinstance(data, dict):
        return []
    return [str(name) for name in data]


def derive_targets(root: Path, task: str) -> list[tuple[str, str]]:
    """(target, source) pairs derived from the task: the
    declared code-map areas and routes the task names, in
    declaration order (areas first), capped at MAX_TARGETS.
    No declared name matched: the one target is the task
    text itself, named as the fallback on its face — the
    keyword-keyed path, used only when the tree's declared
    vocabulary gives the step nothing to derive."""
    root = Path(root)
    lowered = task.lower()
    words = set(_WORD_RE.findall(lowered))
    targets: list[tuple[str, str]] = []
    for name in _codemap_areas(root):
        if _name_matches(name, lowered, words):
            targets.append((name, "code-map area"))
    for name in _route_names(root):
        if name not in {target for target, _source in targets} and (
            _name_matches(name, lowered, words)
        ):
            targets.append((name, "route"))
    targets = targets[:MAX_TARGETS]
    if not targets:
        targets = [(task.strip(), "the task text itself")]
    return targets


def _look_builder():
    """gameright-look's packet builder, lazily: the look
    toolset is an optional install, never a hard dependency
    of core. None when the install does not carry it."""
    try:
        module = importlib.import_module("gameright.look.context")
    except ImportError:
        return None
    return getattr(module, "build_packet", None)


def assemble_packet(
    root: Path, task: str, registry, packet_builder=None
) -> tuple[str, list, list, str]:
    """(packet text, targets, missing sources, problem):
    the assembly arm's gather — one look-context packet per
    derived target, composed under the step's own header
    into the one packet artefact. Pure over (tree, task):
    the header carries the task, the arm and the targets —
    no instant, no run id — so the same tree and task
    assemble byte-identical text."""
    builder = packet_builder if packet_builder is not None else _look_builder()
    if builder is None:
        return "", [], [], (
            "the assembly arm needs the gameright-look "
            "toolset (its look context packet builder), "
            "which is not installed for this Python — the "
            "gather did not run"
        )
    targets = derive_targets(root, task)
    sections: list[str] = []
    missing: list[str] = []
    for name, _source in targets:
        try:
            packet = builder(root, name, registry)
        except Exception as exc:  # the builder is another toolset's code
            return "", targets, missing, (
                f"the packet builder failed on target "
                f"{name!r}: {type(exc).__name__}: "
                f"{_clip(str(exc), 120)}"
            )
        sections.append("\n".join(packet.lines))
        for source in packet.missing:
            if source not in missing:
                missing.append(source)
    header = [
        "# Gather packet",
        f"task: {task.strip()}",
        "arm: assembly",
        "targets: "
        + "; ".join(f"{name} ({source})" for name, source in targets),
        "sources missing: " + (", ".join(missing) if missing else "none"),
    ]
    text = "\n".join(header) + "\n\n" + "\n\n".join(sections) + "\n"
    return text, targets, missing, ""


def run_dir(root: Path, run_id: str) -> Path:
    return Path(root) / FLOW_RUNS_REL / run_id


def _record_path(root: Path, run_id: str) -> Path:
    return run_dir(root, run_id) / RECORD_NAME


def read_record(root: Path, run_id: str) -> tuple[dict | None, str]:
    """(record, problem): the run's record, or (None, '')
    when no record stands under the id. A record that
    cannot be read as the record it names is a problem —
    continuing a run over a damaged record would fork the
    run's history."""
    path = _record_path(root, run_id)
    if not path.is_file():
        return None, ""
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, (
            f"the run record at {_rel(root, path)} cannot be "
            "read as JSON — the record is machine-written; "
            "repair or remove it before the run can continue"
        )
    if not isinstance(record, dict) or record.get("run") != run_id:
        return None, (
            f"the run record at {_rel(root, path)} does not "
            f"name run {run_id!r} — it is not this run's record"
        )
    return record, ""
