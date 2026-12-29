from __future__ import annotations
import re
from pathlib import Path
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


# The commands the starter orchestrates: the roadmap and task
# generators. Without them the starter cannot keep its
# no-static-copies rule, so their absence is a refusal, not a
# degraded run.
REQUIRED_COMMANDS = ("doc roadmap", "doc task")


STARTER_BEGIN = "<!-- gameright-starter:begin -->"


STARTER_END = "<!-- gameright-starter:end -->"


ROADMAP_BEGIN = "<!-- roadmap:begin -->"


ROADMAP_END = "<!-- roadmap:end -->"


AGENTS_REL = "AGENTS.md"


README_REL = "README.md"


UNRELEASED_REL = "changelog/unreleased"


CHANGELOG_README_REL = "changelog/README.md"


SETUP_NOTES_REL = "SETUP_NOTES.md"


# The version a new project's line starts at — the anchor the
# laid-down changelog/README.md records. The house's new lines
# begin at 0.1.0: GameRight's own restart did, and the game
# versions from it.
STARTING_VERSION = "0.1.0"


# The starter task: the one piece of work every adopting tree
# genuinely has. Creating it through `doc task new` is also
# what materialises design/tasks/ and its generated index —
# the starter writes no task file by hand.
STARTER_TASK_ID = "start-here"


STARTER_TASK_TITLE = (
    "Make the starter yours: answer the overview, constraints "
    "and first-topic prompts"
)


# Doc folders whose contents are not the lay-down's business:
# task files belong to the task command, refs are per-task
# evidence, changelog notes belong to the changelog scheme.
# (prove load-graph exempts the same three.)
CORPUS_EXEMPT_PREFIXES = ("design/tasks/", "design/refs/", "design/changelog/")


KEBAB_RE = re.compile(r"[a-z0-9][a-z0-9-]*$")


# The opt-in module menu (issue #139's table): name -> the
# one-line description the refusal for an unknown name lists.
MODULES = {
    "graph": "protocol/load-graph.md — the human sketch of the routing graph and its citation rules",
    "sessions": "protocol/session-<surface>.md — one entry doc per recorded agent surface",
    "phases": "phase siblings for each session doc (discuss / plan / implement / verify); includes sessions",
    "worker": "protocol/worker.md + protocol/worker-jobs/ — a restricted worker's constitution and job charters",
    "language": "protocol/language-<name>.md — one language-law doc per --language",
    "refactor": "protocol/refactor.md — the code/doc split-and-move recipe",
    "tools-code-map": "design/tools-code-map.md — a second code map for the project's own tools",
    "tool-catalogues": "protocol/tools-<area>.md — one tool job catalogue per --tool-area",
    "machine": "protocol/machine-<name>.md — one machine/runner protocol per --machine",
    "media": "protocol/media-generation.md — isolation and review gates for generated media",
    "coverage": "protocol/coverage.md — a phase/acceptance checklist separate from constraints",
    "freeze": "protocol/freeze.md — governance for a frozen or maintenance-only tree",
    "archives": "design/archives.md — the catalogue of historical builds/artifacts by pinned commit",
    "automation": "protocol/automation.md — the protocol for scheduled jobs and local-model automation",
    "skills": "protocol/skills.md — how role workflows are packaged as reusable skills",
}


# Modules whose files are named from a parameter: module ->
# (arg name, the files' naming pattern in words). Selecting one
# without its parameter is a plain-words refusal before writing.
MODULE_PARAMS = {
    "language": ("language", "one protocol/language-<name>.md per language"),
    "machine": ("machine", "one protocol/machine-<name>.md per machine"),
    "tool-catalogues": ("tool-area", "one protocol/tools-<area>.md per tool area"),
}


PHASES = ("discuss", "plan", "implement", "verify")


def _title(slug: str) -> str:
    return slug.replace("-", " ").capitalize()


# The Decided record every protocol doc ends with — the shape
# docs/doc.md prescribes. gameright.doc.scaffold's protocol doc
# ends with the same record and imports it from here, so the
# wording lives in one place.
_DECIDED_SECTION = (
    "\n"
    "## Decided\n"
    "\n"
    "- <YYYY-MM-DD> — <the decision this doc rests on, and who "
    "made it. Delete this section if the doc rests on no dated "
    "owner decision.>\n"
)


# The prescribed finishing checks (issue #139's sequence, step
# 5): the laid-down tree must pass the starter's own checkers.
FINISHING_CHECKS = [
    ("prove load-graph", ["prove", "load-graph"]),
    ("doc code-map check", ["doc", "code-map", "check"]),
    ("doc task check", ["doc", "task", "check"]),
    ("doc roadmap check", ["doc", "roadmap", "check"]),
    ("setup ci --check", ["setup", "ci", "--check"]),
]


# The file shapes the starter owns, across every module —
# including modules a given run did not select. A file matching
# one is starter-owned (a previous lay-down's, kept as-is when
# its module is not re-selected), never foreign corpus.
_STARTER_PATH_RES = tuple(re.compile(p) for p in (
    r"design/(README|overview|constraints|code-map|tunables|tools-code-map|archives)\.md",
    r"state/benchmarks/README\.md",
    r"design/refs/README\.md",
    r"protocol/(README|agent-protocol|work-cycle|handoff|prove|tools|doc-library|release"
    r"|maintenance|load-graph|worker|refactor|media-generation|coverage|freeze|automation|skills)\.md",
    r"protocol/(session|language|machine|tools)-[a-z0-9][a-z0-9-]*\.md",
    r"protocol/worker-jobs/README\.md",
    r"protocol/route-[a-z0-9][a-z0-9-]*\.md",
    r"protocol/agent-[a-z0-9][a-z0-9-]*-setup\.md",
    r"protocol/operator-[a-z0-9][a-z0-9-]*\.md",
))


def _is_starter_path(rel: str) -> bool:
    return any(rx.fullmatch(rel) for rx in _STARTER_PATH_RES)


# Doc paths named anywhere in a routes file's text — the same
# extraction prove load-graph makes (kept local: core does not
# import the prove package).
_ROUTE_REF_RE = re.compile(r"(?<![\w.-])(?:[\w.-]+/)?(?:design|docs|protocol)/[\w./-]+\.md")


def _routed_refs(root: Path) -> set[str]:
    """The doc paths the tree's existing routes.yaml names —
    routed docs are part of the routing system, so a re-run
    with a different --topic does not mistake the previous
    run's door for foreign corpus."""
    routes = tree_path(root, 'design/routes.yaml')
    if not routes.is_file():
        return set()
    _data, problem = read_routes(routes)
    if problem:
        return set()
    return set(_ROUTE_REF_RE.findall(routes.read_text(encoding="utf-8", errors="replace")))


# ---------------------------------------------------------------------------
# the classification worksheet (--classify)
# ---------------------------------------------------------------------------

# Filename families the demo's audit found carrying protocol
# content inside design/ (issue #139 §3.5): a design doc whose
# name wears one of these is a protocol candidate whatever its
# header says.
_PROTOCOL_NAME_PREFIXES = (
    "build-", "web-", "bot-", "tools-", "refactor-", "versioning-",
    "doc-", "session-", "machine-", "language-", "pc-",
)
