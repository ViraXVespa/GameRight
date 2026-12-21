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

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status pr-verify`` is a **read** — it reads the
named read files and writes nothing.
"""
from __future__ import annotations

import json
from pathlib import Path

from .statusprjudge import check_facts, judge, pr_facts

# The standing text the refused-route guard judges:
# this module's own docstring, which carries the
# canonical read's name, the refusal, and the
# refusal's symptom on the command's surface.
SURFACE_TEXT = __doc__ or ""


def unwrap(payload: object) -> object:
    """One level of the connector's envelope: a
    mapping whose ``result`` carries ``content``
    entries holding the payload as JSON text unwraps
    to the payload itself; anything else stands as
    handed."""
    if not isinstance(payload, dict):
        return payload
    result = payload.get("result")
    if not isinstance(result, dict):
        return payload
    content = result.get("content")
    if not isinstance(content, list):
        return payload
    for entry in content:
        if isinstance(entry, dict) and isinstance(entry.get("text"), str):
            try:
                return json.loads(entry["text"])
            except json.JSONDecodeError:
                return payload
    return payload


def load_read(path: Path) -> tuple[object | None, str | None]:
    """(payload, problem) for one saved read: the
    file's JSON, envelope-unwrapped. A file that
    cannot be read or parsed is a problem, never an
    empty payload."""
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        return None, f"the read at {path} cannot be read ({exc})"
    try:
        return unwrap(json.loads(raw)), None
    except json.JSONDecodeError as exc:
        return None, f"the read at {path} is not JSON ({exc})"


def _read_arg(ctx, name: str) -> tuple[object | None, str | None]:
    """(payload, problem) for one named read argument:
    an unnamed argument is no payload and no problem
    (the verdict names the unread half); a named file
    that cannot be read is a problem."""
    raw = str(getattr(ctx.args, name, "") or "")
    if not raw:
        return None, None
    return load_read(Path(raw).expanduser())


def _judged_table(checks_payload, pr_payload) -> list[str]:
    """Kept runs, one row each: name, status, conclusion (issue #1236)."""
    pr = None
    if pr_payload is not None:
        pr, problem = pr_facts(pr_payload)
        if problem is not None:
            return []
    head = pr["head_sha"] if pr else None
    kept, _contests, _losses, problem = check_facts(checks_payload, head)
    if problem or not kept:
        return []
    rows = ["PR verify: judged checks: name, status, conclusion"]
    for fact in kept:
        conclusion = fact["conclusion"]
        if conclusion is None:
            conclusion = "none"
        rows.append(f"{fact['name']}\t{fact['status']}\t{conclusion}")
    return rows


def pr_verify(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status pr-verify``.

    The two connector reads are named as files
    (--check-runs, --pr-read; --issue-read for the
    landing's second half). An unreadable or
    misshapen read refuses in plain words before any
    verdict — the command never fabricates a verdict
    over a read it cannot parse."""
    checks_payload, problem = _read_arg(ctx, "check_runs")
    if problem is not None:
        ctx.out.line(f"PR verify refused: {problem}. No verdict was derived.")
        return "FAIL", {"state": "refused", "error": "bad-read"}
    if checks_payload is None:
        ctx.out.line(
            "PR verify refused: no check-runs read is named — pass "
            "--check-runs FILE holding the connector's get_check_runs "
            "read for the PR. The command derives no verdict over "
            "reads it was never handed."
        )
        return "FAIL", {"state": "refused", "error": "no-check-runs-read"}
    pr_payload, problem = _read_arg(ctx, "pr_read")
    if problem is not None:
        ctx.out.line(f"PR verify refused: {problem}. No verdict was derived.")
        return "FAIL", {"state": "refused", "error": "bad-read"}
    issue_payload, problem = _read_arg(ctx, "issue_read")
    if problem is not None:
        ctx.out.line(f"PR verify refused: {problem}. No verdict was derived.")
        return "FAIL", {"state": "refused", "error": "bad-read"}
    found = judge(checks_payload, pr_payload, issue_payload)
    from . import scenarioprofile

    posture, posture_problem = scenarioprofile.recorded_posture(Path.cwd())
    if posture_problem is None and posture.source_control != "github":
        ctx.out.line(
            "posture: this tree's source-control posture is "
            f"{posture.source_control} (recorded in SETUP_NOTES.md); "
            "the verdict judges the saved read handed to it — the "
            "sweep that produces such a read stands down under this "
            "posture (issue #944)."
        )
    for line in _judged_table(checks_payload, pr_payload):
        ctx.out.line(line)
    for line in found.lines:
        ctx.out.line(line)
    return found.status, dict(found.fields)
