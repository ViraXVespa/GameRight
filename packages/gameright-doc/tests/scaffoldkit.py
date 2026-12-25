"""``gameright doc new`` tests: the one-command doc scaffold.

The transaction is the point: the doc file, the routes entry and
the index row land together or not at all, so every refusal case
asserts the whole tree is byte-for-byte unchanged afterwards —
a scaffold that writes two legs of three on a refused run is the
drift machine the command exists to replace.
"""

import sys
import tempfile
import unittest
from gameright.core.doclayout import relocate_text, tree_path
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.registry import load_registry






COMMAND_IDS = {c.id for c in load_registry().commands()}


FULL_TOOLSET = {"doc task", "doc roadmap", "prove load-graph"} <= COMMAND_IDS


DESIGN_INDEX = """# Design index

Status: index

The human index of `design/`: what the project is.

## Status key

Two axes, kept separate — a doc's *kind* (what it is) and its
*lifecycle* (where it stands). Neither is free text: both
vocabularies are closed, declared here and in
`protocol/README.md` and nowhere else.

Kinds (the `Status:` header in a design doc): `current plan`
(a design the project is building to), `index` (a front door
like this one), `record` (a measured or decided record of
what happened).

Lifecycle (the Status column in this index's tables):
`settled` (decided and in force), `in build` (decided, being
built), `open` (questions still the owner's to answer).

## Foundation documents

| Doc | What it is |
|---|---|
| design/overview.md | The project's purpose, scope, principles and open questions |
| design/routes.yaml | The routing graph: the machine-readable map of these docs |

## Topics

| When the work is about… | File |
|---|---|
| project purpose, scope, principles | documentation/design/overview.md |
"""


DESIGN_INDEX_STATUS_TABLE = """# Design index

Status: index

The human index of `design/`: what the project is.

## Status key

Kinds (the `Status:` header in a design doc): `current plan`
(a design the project is building to), `index` (a front door
like this one), `record` (a measured or decided record of
what happened).

Lifecycle (the Status column in this index's tables):
`settled` (decided and in force), `in build` (decided, being
built), `open` (questions still the owner's to answer).

## Areas

| Doc | Covers | Status |
|---|---|---|
| design/overview.md | The project's purpose | settled |
"""


PROTOCOL_INDEX = """# Agent protocol

The index of `protocol/`: how agents work in and around this
repo. The entry point is the root `AGENTS.md`.

## Status key

A protocol doc's Status line carries its *lifecycle*, one of
a closed set: `settled` (decided and in force), `in build`
(decided, being built), `open` (questions still the owner's
to answer). A doc's *kind* — procedure, checklist, standing
rule — is a separate axis, stated in its Covers line here.

| Doc | Covers | Status |
|---|---|---|
| protocol/agent-protocol.md | The core working law | open |
| protocol/work-cycle.md | The work cycle | open |

## What is authored, generated, tool-maintained, CI-derived

| File | Class | Kept by |
|---|---|---|
| protocol/README.md | authored | the project |
"""


ROUTES = """version: 1

boot:
  agents: AGENTS.md
  paths:
    default: protocol/work-cycle.md

indexes:
  topics: design/README.md
  protocol: protocol/README.md

doors:
  overview:
    file: design/overview.md
    read_when: "project purpose, scope, principles, non-goals"
    jobs: {}

gates:
  agent_protocol:
    file: protocol/agent-protocol.md
    when: starting_or_resuming_work

recipes: {}
"""


OVERVIEW = "# Overview\n\nStatus: current plan\nRead when: project purpose\n\nThe project.\n"


AGENT_PROTOCOL = "# Agent protocol\n\nStatus: open — decided by the owner, 2026-01-01\nRead when: starting work\n\nThe law.\n"


WORK_CYCLE = "# Work cycle\n\nStatus: open — decided by the owner, 2026-01-01\nRead when: doing the work\n\nThe cycle.\n"


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel: str, text: str) -> Path:
        path = tree_path(self.root, rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(relocate_text(self.root, text).encode("utf-8"))
        return path

    def read(self, rel: str) -> str:
        return tree_path(self.root, rel).read_text(encoding="utf-8")

    def snapshot(self) -> dict[str, bytes]:
        return {
            str(p.relative_to(self.root)): p.read_bytes()
            for p in sorted(self.root.rglob("*"))
            if p.is_file()
        }

    def adopt(self, design_index: str = DESIGN_INDEX) -> None:
        self.write("design/README.md", design_index)
        self.write("protocol/README.md", PROTOCOL_INDEX)
        self.write("design/routes.yaml", ROUTES)
        self.write("design/overview.md", OVERVIEW)
        self.write("protocol/agent-protocol.md", AGENT_PROTOCOL)
        self.write("protocol/work-cycle.md", WORK_CYCLE)
