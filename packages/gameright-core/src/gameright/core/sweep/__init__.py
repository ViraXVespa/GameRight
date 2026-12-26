"""``gameright sweep surface``: the handler (issue #676).

The door into ``sweepcore``'s pure classification. It
enumerates a repo's public surfaces — issue and PR bodies
and issue comments, through the GitHub API — finds the
pattern corpus's hits on each, applies the excision the
core plans for the one mechanical shape (a banned block
standing alone), and verifies every applied edit twice:
the plan is verified against the original before anything
is written, and the edited body is read back through the
API and required to stand byte-identical to the plan.
Any verification failure is a hard stop: the run fails,
names the item, and applies nothing further — the log
lines already printed are the record of what did land.

Everything the core queues — woven clauses, ruling
records, provenance recitals — is edited *not at all*:
the queue is printed as its own list, because the calls
on it are the sweep's value, not its toil. Edits are
silent: the tool posts no comment and no notice about a
removal, anywhere.

When the corpus carries a class line enabling the
credential-shaped class (issue #999, ``sweepcred``),
each item is also read by that class's own matcher —
fenced from the corpus's literals — and its matches are
filed as their own list of leads, under the class's own
stated form, in the run's output and log. A lead is
never excised and never merged into the corpus's
findings; with no class line the class is never
consulted and the run is the prose sweep alone.

With ``--history`` the sweep also reads committed files
— the tip and, through history, every commit — by
grepping a local clone (``--clone``). GitHub code search
is blind to committed files, so that read never goes
near it. History hits are reported, never excised:
rewriting history is its own governed act.

Reads and writes go through the ``gh`` seam in
``found`` — the same discipline the status packet reads
by. No ``gh``, or an unreadable repo, is a plain-words
refusal before anything is swept.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``sweep surface`` is a **write** — it edits public
surfaces when it applies an excision.
"""
from __future__ import annotations
import json
from ..found import _gh_on_path, github_stand_down, read_only_stand_down
from .surface import surface  # noqa: F401
