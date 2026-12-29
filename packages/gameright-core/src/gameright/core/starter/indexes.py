from __future__ import annotations
from .constants import _DECIDED_SECTION, _title
from .plan import _Plan


def _protocol_doc(title: str, read_when: str, body: str) -> str:
    """A protocol doc in the prescribed shape (docs/doc.md): title,
    Status line carrying the lifecycle, Read when, plain-words
    body, and the Decided record the doc rests on."""
    return (
        f"# {title}\n"
        "\n"
        "Status: open — decided by <the project owner>, <YYYY-MM-DD>\n"
        f"Read when: {read_when}\n"
        "\n"
        f"{body.rstrip()}\n"
        + _DECIDED_SECTION
    )


def _design_doc(title: str, read_when: str, body: str, *, kind: str = "current plan",
                code: str | None = None) -> str:
    """A design doc with the demo's header: kind in the Status
    line, the Read when trigger, the optional Code trace line."""
    lines = [f"# {title}", "", f"Status: {kind}", f"Read when: {read_when}"]
    if code is not None:
        lines.append(f"Code: {code}")
    lines += ["", body.rstrip(), ""]
    return "\n".join(lines)


def _design_index(plan: _Plan) -> str:
    """design/README.md in the prescribed shape: intro, the
    two-axis status key, house rules, the foundation table, the
    When → File topic table, and the boundary section."""
    extra_foundation = ""
    if plan.has("tools-code-map"):
        extra_foundation += (
            "| design/tools-code-map.md | The second code map: the "
            "project's own tools, one row per system |\n"
        )
    if plan.has("archives"):
        extra_foundation += (
            "| design/archives.md | The catalogue of historical "
            "builds and artifacts, by pinned commit |\n"
        )
    return f"""# Design index

Status: index

The human index of `design/`: what the project is — its settled
designs, its plan, its numbers. This file is the topic index
only: it is not a boot file, and no session opens its tables
"for context". Agents are routed by `AGENTS.md` and
`design/routes.yaml`; this index is for humans and for topic
discovery.

## Status key

Two axes, kept separate — a doc's *kind* (what it is) and its
*lifecycle* (where it stands). Neither is free text: both
vocabularies are closed, declared here and in
`protocol/README.md` and nowhere else, so a new word is a
deliberate amendment to this key, never a drift.

Kinds (the `Status:` header in a design doc): `current plan`
(a design the project is building to), `index` (a front door
like this one), `record` (a measured or decided record of
what happened).

Lifecycle (the Status column in this index's tables):
`settled` (decided and in force), `in build` (decided, being
built), `open` (questions still the owner's to answer).

## House rules

- One concern per file. A design doc that grows a procedure —
  how agents build, run or check the thing — splits that part
  into `protocol/`; the two folders never mix in one file.
- An unmade owner decision stays an open question in the doc,
  never an agent-filled assumption.
- Numbers live in `design/tunables.md`, not in prose.
- Every design doc is routed in `design/routes.yaml`, and the
  routing is checked (`gameright prove load-graph`) — in CI,
  not by memory.
- The code map is patched in the same change as the code it
  maps.

## Foundation documents

| Doc | What it is |
|---|---|
| design/overview.md | The project's purpose, scope, principles and open questions |
| design/constraints.md | The hard constraints a change may not cross |
| design/routes.yaml | The routing graph: the machine-readable map of these docs |
| design/code-map.md | One row per system, naming its live files |
| design/tunables.md | The numbers layer |
| design/roadmap.yaml | The plan (the source; rendered as `ROADMAP.md`) |
| design/tasks/ | One file per open task, with a generated index |
| state/benchmarks/README.md | Measured records and their provenance rules |
| design/refs/README.md | The task-reference convention |
{extra_foundation}
## Topics

| When the work is about… | File |
|---|---|
| project purpose, scope, principles | design/overview.md |
| <the triggers for {_title(plan.topic)} — the owner replaces these> | design/{plan.topic}.md |

## What does not live here

- `protocol/` — how agents work: procedures, checklists,
  standing rules. Its own index is `protocol/README.md`.
- `changelog/` — the release record: one entry per change
  under `changelog/unreleased/`, assembled into the record by
  `gameright doc changelog`. A record, not design.
- `ROADMAP.md` and `roadmap-badge.json` — generated from
  `design/roadmap.yaml` by `gameright doc roadmap render`;
  never edited by hand.
- <Any neighbouring doc system the project already keeps — a
  legacy `docs/` tree, a decisions log — named here by the
  owner, with the path a note takes to be promoted into
  `design/` when it earns one.>
"""


def _standing_covers(rel: str) -> str:
    """The protocol index's Covers line for a route-family file
    left standing by an earlier declaration (issue #557 S2):
    the file exists, so the index names it — marked as standing
    outside the current declaration, so the tree's own load
    graph stays truthful until the owner deletes it or declares
    the route or profile that renders it again."""
    if rel == "protocol/maintenance.md":
        return ("The Maintenance constitution — left standing: "
                "the current declaration does not render it")
    name = rel.removeprefix("protocol/").removesuffix(".md")
    if name.startswith("route-"):
        return (f"The {name[len('route-'):]} route's protocol — "
                "left standing: the current declaration does not "
                "render it")
    if name.startswith("agent-") and name.endswith("-setup"):
        return (f"Setting up the {name[len('agent-'):-len('-setup')]} "
                "agent — left standing: the current declaration "
                "does not render it")
    if name.startswith("operator-"):
        return (f"Operating as the {name[len('operator-'):]} human "
                "operator — left standing: the current declaration "
                "does not render it")
    if name.startswith("session-"):
        return (f"The {name[len('session-'):]} surface's session "
                "entry — left standing: the current selection "
                "does not render it")
    if name == "worker":
        return ("The restricted worker's constitution — left "
                "standing: the current selection does not render it")
    if name == "automation":
        return ("Scheduled jobs and local-model automation — left "
                "standing: the current selection does not render it")
    return ("A protocol doc — left standing: the current "
            "selection does not render it")


def _state_index() -> str:
    """state/README.md: the front page of the current-state folder."""
    return (
        "# State\n\n"
        "Where this project stands now, and where that differs from "
        "the design of record, plus benchmark results. A state page "
        "describes the present; it is not a history of changes.\n\n"
        "- `design/` holds the settled record: what the project is and why.\n"
        "- `protocol/` holds agent procedures, step by step.\n"
        "- `docs/` holds one-off studies and one-shot setup guides, outside the harness.\n"
    )
