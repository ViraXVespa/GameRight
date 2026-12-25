"""The checkpoint mechanism gate: R6, mechanized
(incorporation step 2, issue #505).

The driver checkpoint names each program's next step, and
the house rule (HEARTBEAT.md's R6) is that every next step
names a **live mechanism** — a running worker, a cron, a
queue job, another named, checkable live thing — and that a
mechanism-less next step is a defect to report, not a state
to note. Until this check, the rule was enforced by the
heartbeat's eyeball over the checkpoint's prose. The gate
reads the checkpoint's next-step lines and resolves every
mechanism they name against the substrate that can stand
behind it:

- a **board reference** (``#NNN``, or ``owner/repo#NNN``)
  resolves against the watched boards through ``gh``: open
  is **live**; closed or merged is **spent** — the named
  thing finished, so the step as written stands on nothing
  live; on no watched board is **unresolved**; and a board
  that could not be read makes the reference **unverified**,
  never absent — absence of evidence is not read as
  evidence of absence.
- a **queue**, **cron** or **worker** reference resolves
  against the substrate command the watch config declares
  for that kind under ``mechanisms:`` — the queue's status
  command (read for its pending/running counts), a cron or
  worker listing whose non-blank lines are the live set. A
  kind with no declared substrate, or whose substrate read
  fails, is **unverified**: named, but not verifiably live.
  That is the phantom-wave failure in a new coat — a
  mechanism merely named, reported as standing — so the
  check names it as its own verdict class and never counts
  it as live.
- a desk's claim→fix→verify→merge **loop** resolves
  against the boards themselves: the loop is live while any
  watched board carries live work in step 1's sense (an
  open PR, or an open issue carrying a live §3 claim).
- the **owner herself** (Vira) named as a step's mechanism
  — a release, a review pass — is a real named mechanism
  the check cannot mechanically verify: its own class,
  standing as recorded, never counted as verified.

The grammar is the checkpoint's own. A next step is a line
opening ``Next step ... :`` — the file writes ``Next step
(live mechanism): <text>``, one per program under its
``## `` heading, and the heading is the step's recorded
context. The checkpoint's prose stays hand-kept: the check
judges only the step lines' references, never the
narrative around them. A checkpoint carrying no step lines
at all yields the named **no-steps** state — either the
steps stand in another shape or none stand, and the check
says which it cannot do rather than passing over the
silence.

Per step the verdict is ``ok`` (a reference verified live),
``unverified`` (no live reference, and at least one the
check could not stand behind), ``human-gated`` (the
standing mechanism is the owner's), ``dead`` (references
named, and every one spent, unresolved or not-live), or
``bare`` (no reference at all — R6's defect, verbatim). The
section's state is ``sound`` when every step is ``ok`` or
``human-gated``, ``defective`` when any step is ``dead`` or
``bare``, ``partial`` when nothing is defective but some
step is ``unverified``, and ``no-steps`` as above.

The named simplifications, in step 1's discipline: a bare
``#NNN`` resolves against the watched boards in config
order — the first board carrying the number decides its
state — while an explicit ``owner/repo#NNN`` is judged
against its own repo, watched or not. Queue verification
reads standing work (pending/running counts), not wedge
detection: a queue job repeating in a restart loop is the
heartbeat's eyeball watch, not this read's. Cron and
worker references judge at kind level — the kind stands or
does not — not by matching a named job inside the step's
prose.

The check runs inside ``status report``'s code path — the
report passes the checkpoint's parsed steps to the packet
build, which computes this section from its own repo read,
after the report's input validation — and standalone as
``gameright status mechanism-check``, which reads the same
inputs and substrates, writes nothing, moves no watermark,
and exits non-zero on any state but ``sound``. The packet
section is the structured record (per-step verdicts, the
verdict behind every reference, the substrates' state, the
read's provenance); the rendered report prints the
section's plain-words lines in its Active Work area.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status mechanism-check`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations
from .check import (
    PROVENANCE_STANDALONE,  # noqa: F401
    mechanism_check,  # noqa: F401
    run_mechanism_check,  # noqa: F401
)
from .grammar import (
    extract_references,  # noqa: F401
    parse_next_steps,  # noqa: F401
)
from .judge import compute_section  # noqa: F401
from .section import (
    PROVENANCE_PACKET,  # noqa: F401
    section_for_packet,  # noqa: F401
    section_lines,  # noqa: F401
)
from .substrates import (
    _substrate_output,  # noqa: F401
    read_substrates,  # noqa: F401
    resolve_references,  # noqa: F401
)
