from __future__ import annotations
from gameright.core import protocolsrc
from .plan import _Plan
from .indexes import _protocol_doc
from .protocol_index import _protocol_index


def _protocol_files(plan: _Plan) -> dict[str, str]:
    files: dict[str, str] = {}
    files["protocol/README.md"] = _protocol_index(plan)
    files["protocol/agent-protocol.md"] = _protocol_doc(
        "Agent protocol",
        "starting or resuming work; any question about what an agent may do here",
        """The core working law for agents in this repo. The
folder index is `protocol/README.md`; the cycle a piece of
work follows is `protocol/work-cycle.md`.

## Authority

The owner's word governs. Docs state decisions that were
made; where two docs disagree, the more specific and more
recent decision governs, and the losing doc is corrected in
the same change that notices. Where no decision exists, the
question is the owner's — mark it as an open question in the
owning doc and ask; never fill it in by assumption.

## Scope

Do the work that was asked. Adjacent improvements are
reported, not smuggled into the change; a change that does
two things says so, or is two changes.

## Placeholders name decisions

Starter text in angle brackets is a decision the owner has
not made yet. Replacing it with invented project content —
a fake system, a plausible number, a benchmark nobody
measured — is the one unforgivable edit: it turns a visible
question into invisible fiction.

## Same-change upkeep

The docs move with the work: a change that moves code
patches the code map, a change that moves a design updates
its door and the routes, a finished task is closed through
the task command. The checks named in `protocol/prove.md`
run in CI; a red check is part of the change, not a later
chore.

## Honest reporting

Report what was verified and what was not, what is rough
and what is missing. A result that hides its limits reads
as a stronger claim than the work supports, and the next
session plans on it.""",
    )
    files["protocol/work-cycle.md"] = _protocol_doc(
        "Work cycle",
        "beginning any piece of work; resuming after a break",
        """Every piece of work runs the same cycle:

1. **Understand.** Read the door the routes send you to,
   the code-map row, and the open task if there is one.
   State what you are about to change and what would prove
   it.
2. **Implement.** Make the change, in the smallest coherent
   step. Keep the docs true as you go, not after.
3. **Verify.** Run the cheapest check that can falsify the
   claim the change makes (`protocol/prove.md`), and read
   its output — the whole output, not the exit code alone.
4. **Finish.** Update the task file (or close it through
   `gameright doc task done`), the code map, the routes and
   the indexes in the same change; add the changelog entry;
   report per `protocol/agent-protocol.md`.

## The context-break rule

When a session is about to end, compact, or hand off, the
state goes into the task file first — what is done, what is
not, the next step, and anything learned that the next
session would otherwise rediscover the hard way. Chat
history is not storage; the task file is. The handoff shape
is `protocol/handoff.md`.""",
    )
    files["protocol/agent-protocol.md"] = protocolsrc.render_doc("worker.md", protocolsrc.DEFAULT_OWNER)
    files["protocol/work-cycle.md"] = protocolsrc.render_doc("slice-cycle.md", protocolsrc.DEFAULT_OWNER)
    _cycle_topics = protocolsrc.resources.files("gameright.core").joinpath("data", "protocol", "slice-cycle")
    for _topic in sorted(_cycle_topics.iterdir(), key=lambda p: p.name):
        if _topic.name.endswith(".md"):
            files[f"protocol/slice-cycle/{_topic.name}"] = _topic.read_text(encoding="utf-8").replace("{{owner}}", protocolsrc.DEFAULT_OWNER)
    files["protocol/handoff.md"] = protocolsrc.render_doc("handoff.md", protocolsrc.DEFAULT_OWNER)
    files["protocol/pc-offload.md"] = protocolsrc.render_doc("pc-offload.md", protocolsrc.DEFAULT_OWNER)
    files["protocol/surface-local.md"] = protocolsrc.render_doc("surface-local.md", protocolsrc.DEFAULT_OWNER)
    files["protocol/surface-cloud.md"] = protocolsrc.render_doc("surface-cloud.md", protocolsrc.DEFAULT_OWNER)
    files["protocol/surface-web.md"] = protocolsrc.render_doc("surface-web.md", protocolsrc.DEFAULT_OWNER)
    files["protocol/web-phases.md"] = protocolsrc.render_doc("web-phases.md", protocolsrc.DEFAULT_OWNER)
    _legacy_handoff_unused = _protocol_doc(
        "Handoff",
        "surveying work, handing work off, or resuming someone else's work",
        """A handoff is a survey another session can resume from
without re-deriving anything. It lives in the task file
(`gameright doc task update`), or in the reply when there is
no task.

A handoff carries, in this order:

- **Goal** — what the work is for, in one or two sentences.
- **State** — what is done, what is in flight, what is
  untouched, each named plainly.
- **Decisions made** — and where each is recorded (the doc
  that now states it).
- **Failed attempts** — what was tried and ruled out, and
  why, so nobody pays for the same lesson twice.
- **Baselines and evidence** — the measurements or check
  outputs the state rests on, with their provenance.
- **Open questions** — the owner's decisions still unmade,
  marked as questions.
- **Remaining work** — the next steps, in order.
- **Resume** — the one line a fresh session starts from:
  the file to open and the first thing to do.""",
    )
    return files
