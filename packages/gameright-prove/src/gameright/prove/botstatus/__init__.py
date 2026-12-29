"""``gameright status bot-status``: the Maintenance's standing worklist.

The demo harness had a job loop (its ``tools/bot_status.py``, work
in ``bot_punch_list.py``): CI woke the Bot when main moved, the Bot
read a punch list — the caps' own over-floor counts, the staged
reuse brief, the open task queue — took the top job, shipped one
PR, and stopped. The constitution GameRight's starter lays down
(``protocol/maintenance.md``, issue #274) charters the jobs as goal
statements in a table rendered twice from one source — prose, and a
data block in the routes subset shape. This command is the loop
that routes by that table (issue #275): it reads the tree's OWN
laid-down table (never a hardcoded copy), measures every job's
punch list with the checks the table names, and prints the one
answer a woken Maintenance needs first — the next job, its goal
quoted from the table, and its first item.

The measurements are the checks' own, never re-derived here:

    size-sweep  ``prove file-cap``'s over-floor rows (plus
                ``prove script-cap``'s, merged, when the Godot
                toolset is installed), and the sweep band — the
                checks' own BAND rows (issue #278): the files
                at or over a type's band floor and under its
                cap, reported by the cap checks themselves,
                never re-walked or recomputed here. The band is
                working pressure inside a sweep, not a wake
                reason: the demo's rule stands (over-floor 0 is
                a quiet tree), so routing keys on over-floor
                rows alone.
    extract     ``prove dupes`` in gate mode: the duplicate
                groups no allowlist entry confesses (NEW), the
                allowlist entries naming code that no longer
                stands (STALE), and entries without a why.
    relocate    ``doc code-map check``'s UNMAPPED / MISSING /
                DUPLICATE rows, plus script-cap's STRAY scripts
                (a file outside the code roots is a file not
                living where its system claims).
    docs-sweep  ``prove docs-size`` at the limit — and under
                the tiers, where it declares them — the tree's
                prove ruleset declares (the built-in defaults
                where it declares none).
    warnscan    the saved baseline the constitution's Boot
                names: ``design/warnscan-baseline.json``. A
                Godot tree with none saved has the job's first
                work standing as a punch item; a saved baseline
                is reported with its finding count — the new
                warnings beyond it are the job's own live run
                to measure, and a status read does not launch
                the engine to fake one.

Beside the jobs stands the queue half of the demo's punch
list: the tree's open tasks (``design/tasks/``, read through
the doc toolset's own loader, ``gameright.doc.tasks`` — never
re-parsed here). The demo's opt queue was the Bot's own task
files (owner ``bot``, ``opt-*`` ids); the task surface dropped
its closed owner vocabulary when it was ported (issue #163),
so the queue here is the tree's whole standing queue, in the
surface's own index order (declared owners first, then owner,
then id), each item naming its owner, its status, its title
and what it needs. The queue is not routed to — routing is
the job table's — but a report that called a tree quiet while
handed-over work stood in its queue would hide half the punch
list, so standing tasks hold the verdict at INFO. A tree with
no ``design/tasks/`` has not adopted the surface (issue
#160's à-la-carte posture) and is told so plainly: that is a
fact about the tree, not missing work, and it does not hold
the verdict. An adopted queue with no task files says it is
empty; a queue the doc toolset's absence leaves unread is
not measured, and holds the verdict the way an unmeasured
job does.

The demo punch list's remaining element, the staged reuse
brief — the numbered ``## Brief`` section of the demo's
``design/reuse-map.md``, worked as a job of its own — is
deliberately not read here, and the disposition is recorded
so the absence is not a silence (issue #551): the
constitution's job table charters no reuse job, and no
reuse-map surface exists in the toolset for a brief to be
staged in. The brief's function — work staged ahead by
another session for the woken one, which the worker must
never invent — is carried by the task surface above: in
this shape a staged directive is a task file, carrying an
owner, a done-when and a resume line, and the queue is
where it stands. The reuse map's other face — where
extracted code already lives, so a sweep reuses an owner
instead of growing a copy — is the extract job's ground:
the dupes allowlist confesses the standing duplicates with
their whys, and ``prove extract`` routes code to its owner.

A job whose measurement surface does not exist in the tree (no
Godot toolset for the dupes sweep, no code map to judge against,
no Godot project to scan) reports that plainly as not measured,
naming what is missing — never as an empty list dressed as
"nothing to do" (issue #64's rule: no PASS over an empty
universe). A job the table names but this tool wires no
measurement for is reported the same way. Only when every job
was measured, every list is empty, and the task queue stands
empty (or was never adopted) does the report PASS: a quiet
tree is a result, and the report says which jobs were
actually measured to earn it.

Wake-on-main-move: a run records the HEAD commit it measured at
in ``design/bot-status.json`` — the tree's bookkeeping home,
beside the status packet's watermarks and the warnscan baseline
convention above. The next run compares: main moved (the old and
new commits, and how many commits between them, or that the
history was rewritten), main unmoved, or no earlier measurement
(this run is the baseline). The punch list is measured fresh
either way; the record exists so a cutter booting against a
moved main is TOLD the ground shifted, instead of trusting
numbers from a tree that is no longer there. ``--dry-run``
measures and reports but records nothing. A tree with no git
history to stand on is told plainly that the wake signal cannot
be tracked there, and nothing is recorded.

MCP classification (see ``gameright.core.mcp.ACCESS``): a run is
a **write** — it records the wake state — except under
``--dry-run``, which writes nothing.
"""
from __future__ import annotations
from .bot import (
    bot_status,  # noqa: F401
    bot_status_cmd,  # noqa: F401
)
from .line import _Tree  # noqa: F401
from .measure import (
    _measure_extract,  # noqa: F401
    _measure_size_sweep,  # noqa: F401
)
from .measurequeue import (
    QueueMeasure,  # noqa: F401
    _measure_task_queue,  # noqa: F401
)
from .measurerelocate import (
    _measure_docs_sweep,  # noqa: F401
    _measure_relocate,  # noqa: F401
    _measure_warnscan,  # noqa: F401
)
from .read import (
    CONSTITUTION_REL,  # noqa: F401
    ITEMS_SHOWN,  # noqa: F401
    JobMeasure,  # noqa: F401
    STATE_REL,  # noqa: F401
    TASKS_REL,  # noqa: F401
    WARN_BASELINE_REL,  # noqa: F401
    read_job_table,  # noqa: F401
)
