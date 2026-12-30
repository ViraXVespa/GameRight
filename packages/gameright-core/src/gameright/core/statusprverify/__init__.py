"""``gameright status pr-verify``: the verify-and-merge
verdict, derived mechanically (issue #729).

The verify-and-merge skill carried this loop as agent
prose (issue #614): one named probe, a verdict derived
by fixed rules, a merge made or refused on that read,
and the landing verified from the record. The shape
audit (2026-12-15) stated the skill mechanical —
deterministic comparisons, a fixed enumeration, a
named probe: tool-shaped work carried as prose, the
agent the careful executor of a deterministic read
protocol at token prices. This command is the
mechanization, in the disposition shape of the type
case (attach-and-verify-mcp, issue #717): the command
performs the payload itself and prints the verdict in
plain words; the skill is reduced to invoking it and
keeping the judgement residue — conflict resolution
on the branch, which is real work no verdict derives.

The canonical read stands here, on the command's
surface, where the payload now lives. Check state is
one read: the GitHub connector's ``pull_request_read``
method ``get_check_runs``, saved to a file, beside the
same connector's read of the pull request itself.
``get_status`` is a refused route for check state — not part of the route this command judges: the legacy combined-status read answers total_count 0 / "pending" forever where CI reports as check-runs, for merged fully green PRs included.
A payload in that shape is refused on its face below,
and the skills store's refused-route guard
(``gameright.core.skillguard``, issue #672) now judges
this surface for the refusal and its symptom, beside
the store-wide law it keeps over the skills
themselves.

The derivation is the skill's fixed rules, unchanged:

- runs repeat across pushes: dedupe by name keeping
  the latest ``started_at``, and read every run
  standing in the newest cluster — two workflow
  families can carry one name in the same second, so
  a per-name latest alone can hide a run. The
  cluster is per check suite (issue #865): one head
  can carry two Actions runs under different events
  (a push run and a pull_request run on the same
  commit), the read carries no event field, and
  where two suites' standing runs for a name
  disagree — one settled and failing, another
  green — the failure dominates and the green run
  is set aside, named in the verdict beside the
  judged run; the newest cluster alone never
  carries a name over a failure in another suite;
- only settled runs count as verdicts: status
  ``completed``, conclusion read. A run still in
  progress — including the glitch shape, a conclusion
  standing on an uncompleted status — is a wait, not
  a colour;
- every run in the payload is accounted for (issue
  #898): the lift from the raw payload is an explicit
  projection, and a run it cannot attribute — a
  misshapen record, a run carrying a head that is
  not the PR read's head, a run with no readable
  ``started_at`` for the cluster rule to place — is
  named on the verdict as a loss with its reason,
  never dropped in silence; a verdict computed over
  losses does not certify, so the read never reads
  cleaner than its evidence;
- an empty read is not a state: a check-runs read
  carrying no runs concludes nothing, and the verdict
  says so — unless the PR read explains it: zero runs
  beside a conflicting PR is the conflict's own shape,
  and the verdict names it as one;
- mergeability is read from the PR read, never
  folded into the check verdict: the two halves are
  stated separately and the merge verdict is their
  conjunction — settled green AND mergeable, or not
  mergeable, with every reason named;
- the PR read's text is body-scanned (issue #787,
  ``statusprscan``): a closing keyword beside an
  issue reference is flagged and never blocks;
- after the merge, the same command judges the
  landing from fresh reads: a PR read standing
  closed with a merge instant is the PR merged; an
  issue read, when one is named, must stand closed —
  auto-close can miss, and the remedy (close it by
  hand, with the landing note) stands on the verdict.
  The branch's deletion is no connector read's
  field: the verdict names it as the one remaining
  read, taken through ``gh`` — the fallback the skill
  always named for what the connector's surface does
  not cover (the merge itself, reruns, issue edits).

The reads are files because the connector call is the
caller's: the command judges what it is handed and
fabricates nothing over a read it cannot parse — an
unreadable file, or a payload that is not the
canonical read's shape, is a plain-words refusal with
no verdict. The connector's envelope (a ``result``
whose content carries the payload as text) is
unwrapped one level, so a read saved straight from
the connector's CLI judges the same as the bare
payload.

On a red verdict the console names why, beside the
per-check table (issue #1842). Each failing judged
check — settled, and a conclusion outside success,
skipped, and neutral — prints its name, its
conclusion, and the fail reason the source read
states. The file form reads that from the handed
``get_check_runs`` payload: the run's output title
and summary, its failure and warning annotations,
or, where those are absent, a short tail of its
output text. It does not fetch another page. The
payload's annotations mix the platform's own with
the job's — where any carries a title, the reason
composes from the titled annotations alone, the
statement a derivation made under its own name
(issue #2864); the untitled pieces contribute only
where no titled piece stands. The
serve form spends no GitHub API. It prints a reason
the serve's answer carries, and where the answer
carries none it prints an explicit
reason-unavailable line for each failing judged
check the table names. The layer's reduced run
set carries no check output, so the reason does not
ride the composition and today's answer names it
unavailable rather than polling for one. Any other
verdict — green, unsettled, empty, partial, a
conflict, a draft — prints no reason line. The
verdict's rules are unchanged.

The serve form (issue #1698): with ``--serve URL``
the command asks the signal serve for the verdict
instead of judging handed reads — the serve composes
it from the layer's record (the PR's own movements, judged
through this same judge, in this same output form),
and the seat spends no GitHub API on the asking. The
Author's ruling stands at its head: "PR watchers
shouldn't be polling at all... That's not how a
signal system works." The file form stands untouched
beside it — the watcher's reconcile fallback hands
reads to the same judge through it.

The derived form (issue #1812): with no door named —
no ``--serve``, and the ask carrying the serve form's
target (``--repo``/``--pr``) or nothing at all — the
command derives the door from the operating surface's
enrollment in the signal chain, in the Author's words:
the watcher "should dynamically change how it reads
depending on whether or not the operating surface is
opted in to the signal chain." The surface's
enrollment is its own standing state: a signal
deployment standing in the surface's discovery place
(the directory ``$GAMERIGHT_SIGNAL_DEPLOYMENT`` names,
else the guided form's default ``~/signal-deployment``)
whose ``deployment.json`` declares the serve's
endpoint, and whose serve answers its health route at
the read's moment. Enrolled, the verdict is the
chain's composition, asked at the derived endpoint
through the serve form itself; not enrolled — no
deployment stands, or its serve does not answer — the
verdict is the file form's, over the GitHub reads the
caller hands. The derivation runs fresh on every
invocation and keeps no state: a surface crossing
enrollment — a deployment laid down, a serve started
or stopped — changes its next read's door with no
restart and no configuration act, and the verdict's
fields carry the derivation's outcome as
``enrollment`` (``enrolled`` / ``not-enrolled``)
whenever the door was derived. A door the caller
names itself — ``--serve``, or reads handed with no
chain target named — stands as the caller's own act
and is judged exactly as before, unmarked.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status pr-verify`` is a **read** — it reads the
named read files and writes nothing.
"""
from __future__ import annotations
import os
import urllib.error
import urllib.parse
import urllib.request
from ..statusprjudge import check_facts, judge, pr_facts
from .deployment import (
    DEPLOYMENT_DIR_NAME,  # noqa: F401
    DEPLOYMENT_ENV,  # noqa: F401
    _deployment_dir,  # noqa: F401
    _deployment_endpoint,  # noqa: F401
    _serve_answers,  # noqa: F401
    derived_serve,  # noqa: F401
)
from .reads import (
    load_read,  # noqa: F401
    unwrap,  # noqa: F401
)
from .serve import _serve_read  # noqa: F401
from .verify import pr_verify  # noqa: F401


# The standing text the refused-route guard judges:
# this module's own docstring, which carries the
# canonical read's name, the refusal, and the
# refusal's symptom on the command's surface.
SURFACE_TEXT = __doc__ or ""
