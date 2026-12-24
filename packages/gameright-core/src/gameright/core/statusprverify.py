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
serve form spends no GitHub API. It prints a reason
the serve's answer carries, and where the answer
carries none it prints an explicit
reason-unavailable line for each failing judged
check the table names. The journal's reduced run
set carries no check output, so the reason does not
ride the composition and today's answer names it
unavailable rather than polling for one. Any other
verdict — green, unsettled, empty, partial, a
conflict, a draft — prints no reason line. The
verdict's rules are unchanged.

The serve form (issue #1698): with ``--serve URL``
the command asks the signal serve for the verdict
instead of judging handed reads — the serve composes
it from the journal (the PR's own movements, judged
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

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from .statusprjudge import check_facts, judge, pr_facts
from .watchverdict import GREEN_CONCLUSIONS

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


# The fail-reason lines (issue #1842). Printed only
# when the verdict's state is red, one line per
# failing judged check, beside the per-check table.
# The reason is whatever the source read already
# states — never a second fetch.
_REASON_CAP = 400
_TEXT_TAIL_LINES = 8


def _one_line(text: str) -> str:
    """One console line: the source's words, with
    its own line breaks collapsed."""
    return " ".join(text.split())


def _cap_reason(text: str) -> str:
    """The reason, bounded so a log does not become
    the verdict. A short reason is unchanged."""
    text = _one_line(text)
    if len(text) <= _REASON_CAP:
        return text
    return text[: _REASON_CAP - 3].rstrip() + "..."


def _parse_started(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None


def _suite_id(run: dict):
    suite = run.get("check_suite")
    if isinstance(suite, dict):
        return suite.get("id")
    return None


def _shown_conclusion(conclusion: object) -> str:
    if conclusion is None:
        return "none"
    return str(conclusion)


def _reason_line(name: str, conclusion: object, reason: str | None) -> str:
    shown = _shown_conclusion(conclusion)
    if reason:
        return f"PR verify: fail reason: {name} ({shown}) — {reason}"
    return (
        f"PR verify: fail reason: {name} ({shown}) — "
        "reason unavailable; the source read carries none."
    )


def _match_run(fact: dict, runs: list) -> dict | None:
    """The raw check run the kept fact was projected
    from. A run id matches that run and no other.
    Without one, the name, status, conclusion, and
    suite match, and the cluster's own started_at
    wins where the payload carries it."""
    if fact.get("run_id") is not None:
        for run in runs:
            if isinstance(run, dict) and run.get("id") == fact["run_id"]:
                return run
        return None
    matched = []
    for run in runs:
        if not isinstance(run, dict):
            continue
        if str(run.get("name") or "") != fact["name"]:
            continue
        if str(run.get("status") or "") != str(fact.get("status") or ""):
            continue
        if run.get("conclusion") != fact.get("conclusion"):
            continue
        if fact.get("suite") is not None and _suite_id(run) != fact.get("suite"):
            continue
        matched.append(run)
    if not matched:
        return None
    started = fact.get("started")
    if started is not None:
        stamped = [
            run for run in matched
            if _parse_started(run.get("started_at")) == started
        ]
        if stamped:
            matched = stamped
    return matched[-1]


def _annotation_piece(ann: dict) -> str | None:
    """One annotation's words, or None for a notice
    and for an annotation that states nothing. A
    missing level is kept: the source stated the
    message, and only notice is set aside."""
    level = ann.get("annotation_level")
    if isinstance(level, str) and level.lower() not in ("failure", "warning"):
        return None
    bits = []
    title = ann.get("title")
    message = ann.get("message")
    if isinstance(title, str) and title.strip():
        bits.append(_one_line(title))
    if isinstance(message, str) and message.strip():
        piece = _one_line(message)
        if piece not in bits:
            bits.append(piece)
    if not bits:
        return None
    text = " — ".join(bits)
    path = ann.get("path")
    if isinstance(path, str) and path.strip():
        where = path.strip()
        line = ann.get("start_line")
        if isinstance(line, int) and not isinstance(line, bool):
            where = f"{where}:{line}"
        text = f"{where}: {text}"
    return text


def _reason_from_run(run: object) -> str | None:
    """The fail reason one check run states, or None
    where it states none. Title and summary first,
    then failure and warning annotations, then a
    short tail of the output text. The tail is the
    fallback, not a second copy of a reason the
    structured fields already state."""
    if not isinstance(run, dict):
        return None
    parts: list[str] = []
    output = run.get("output")
    if isinstance(output, dict):
        for key in ("title", "summary"):
            value = output.get(key)
            if isinstance(value, str) and value.strip():
                piece = _one_line(value)
                if piece not in parts:
                    parts.append(piece)
    annotations = run.get("annotations")
    if isinstance(annotations, list):
        for ann in annotations:
            if isinstance(ann, dict):
                piece = _annotation_piece(ann)
                if piece and piece not in parts:
                    parts.append(piece)
    if parts:
        return _cap_reason(" — ".join(parts))
    if isinstance(output, dict):
        body = output.get("text")
        if isinstance(body, str) and body.strip():
            tail = [line.strip() for line in body.splitlines() if line.strip()]
            if tail:
                return _cap_reason(" ".join(tail[-_TEXT_TAIL_LINES:]))
    return None


def _failing_kept(checks_payload, pr_payload) -> list[dict]:
    """The kept runs a red verdict failed on: settled,
    and a conclusion outside the green set. The same
    rule the verdict uses, over the same projection,
    so a superseded or set-aside run is not a line."""
    pr = None
    if pr_payload is not None:
        lifted, problem = pr_facts(pr_payload)
        if problem is not None:
            return []
        pr = lifted
    head = pr["head_sha"] if pr else None
    kept, _contests, _losses, problem = check_facts(checks_payload, head)
    if problem or not kept:
        return []
    failing = [
        fact for fact in kept
        if fact["status"] == "completed"
        and fact["conclusion"] not in GREEN_CONCLUSIONS
    ]
    failing.sort(
        key=lambda fact: (
            fact["name"],
            "" if fact.get("run_id") is None else str(fact["run_id"]),
        )
    )
    return failing


def _fail_reason_lines(checks_payload, pr_payload) -> list[str]:
    """One reason line per failing kept run, read from
    the handed check-runs payload."""
    runs: list = []
    if isinstance(checks_payload, dict):
        raw = checks_payload.get("check_runs")
        if isinstance(raw, list):
            runs = raw
    lines = []
    for fact in _failing_kept(checks_payload, pr_payload):
        run = _match_run(fact, runs)
        reason = _reason_from_run(run) if run is not None else None
        lines.append(_reason_line(fact["name"], fact["conclusion"], reason))
    return lines


def _table_failing(table) -> list[tuple[str, str]]:
    """(name, conclusion) for each failing row of the
    judged table. The header and every non-failing
    row are not checks."""
    rows = []
    for line in table or []:
        parts = str(line).split("\t")
        if len(parts) != 3:
            continue
        name, status, conclusion = parts
        if status == "completed" and conclusion not in GREEN_CONCLUSIONS:
            rows.append((name, conclusion))
    return rows


def _carried_reason(reasons, name: str, conclusion: str) -> str | None:
    """The reason the serve answer states for one
    failing check, or None where it states none for
    that check. A missing list and a list that omits
    the check are the same fact."""
    if not isinstance(reasons, list):
        return None
    for item in reasons:
        if not isinstance(item, dict):
            continue
        if str(item.get("name") or "") != name:
            continue
        item_conclusion = item.get("conclusion")
        if item_conclusion is None:
            item_conclusion = "none"
        if str(item_conclusion) != conclusion:
            continue
        reason = item.get("reason")
        if isinstance(reason, str) and reason.strip():
            return _cap_reason(reason)
        return None
    return None


def _serve_reason_lines(answer: dict) -> list[str]:
    """Reason lines for a red serve answer. The
    failing checks are the table's. A reason the
    answer carries for that check is printed as the
    answer states it; every other failing check is
    named reason-unavailable. Any verdict that is
    not red prints nothing — the serve form does
    not go looking."""
    fields = answer.get("fields")
    if not isinstance(fields, dict):
        fields = {}
    state = fields.get("state") or answer.get("state")
    if state != "red":
        return []
    return [
        _reason_line(name, conclusion, _carried_reason(
            answer.get("reasons"), name, conclusion
        ))
        for name, conclusion in _table_failing(answer.get("table") or [])
    ]


def _serve_read(url: str) -> tuple[dict | None, str | None]:
    """(answer, problem) for one serve read: the
    pr-verdict route's JSON. An unreachable serve, an
    HTTP refusal, or an answer that is not the route's
    shape is a problem in plain words — the serve form
    derives no verdict over an answer it cannot parse,
    exactly as the file form derives none over a read
    it cannot parse."""
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read() or b"{}").get("error", "")
        except (ValueError, AttributeError):
            detail = ""
        return None, f"the serve refused the read (HTTP {exc.code})" + (
            f": {detail}" if detail else ""
        )
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return None, f"the serve at {url} cannot be reached ({exc})"
    try:
        answer = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as exc:
        return None, f"the serve's answer is not JSON ({exc})"
    if not isinstance(answer, dict) or not isinstance(answer.get("lines"), list):
        return None, "the serve's answer is not the pr-verdict route's shape"
    return answer, None


def _serve_verdict(ctx, serve: str) -> tuple[str, dict]:
    """The serve form of the verdict (issue #1698):
    ask the signal serve, print its composition in the
    standing output form, and return its standing. The
    asking spends no GitHub API — the serve composes
    from the journal, through the one judge."""
    repo = str(getattr(ctx.args, "repo", "") or "").strip()
    pr_raw = str(getattr(ctx.args, "pr", "") or "").strip()
    issue_raw = str(getattr(ctx.args, "issue", "") or "").strip()
    parts = repo.split("/")
    if len(parts) != 2 or not all(parts) or not pr_raw.isdigit():
        ctx.out.line(
            "PR verify refused: the serve form names its PR — pass "
            "--repo OWNER/REPO and --pr N beside --serve URL. No "
            "verdict was derived."
        )
        return "FAIL", {"state": "refused", "error": "no-serve-target"}
    query = {"repo": repo, "pr": pr_raw}
    if issue_raw:
        if not issue_raw.isdigit():
            ctx.out.line(
                "PR verify refused: --issue names an issue number. "
                "No verdict was derived."
            )
            return "FAIL", {"state": "refused", "error": "bad-issue"}
        query["issue"] = issue_raw
    url = f"{serve.rstrip('/')}/pr-verdict?{urllib.parse.urlencode(query)}"
    answer, problem = _serve_read(url)
    if problem is not None:
        ctx.out.line(f"PR verify refused: {problem}. No verdict was derived.")
        return "FAIL", {"state": "refused", "error": "serve-read"}
    for line in answer.get("table") or []:
        ctx.out.line(str(line))
    for line in _serve_reason_lines(answer):
        ctx.out.line(line)
    for line in answer["lines"]:
        ctx.out.line(str(line))
    fields = dict(answer.get("fields") or {})
    fields.setdefault("state", answer.get("state"))
    return str(answer.get("status") or "FAIL"), fields


# ----------------------------------------------------------------
# The derived form (issue #1812): the door read from the
# operating surface's enrollment in the signal chain.


#: The environment variable naming the surface's signal
#: deployment directory when it stands outside the
#: guided default place — the watch state path's own
#: idiom ($GAMERIGHT_WATCH_STATE): state the surface's
#: own stand-up sets, never a per-read choice.
DEPLOYMENT_ENV = "GAMERIGHT_SIGNAL_DEPLOYMENT"

#: The guided form's standing deployment directory name
#: (gameright.signal.setup's guided default, stated
#: here as the data fact it is — core never imports a
#: toolset).
DEPLOYMENT_DIR_NAME = "signal-deployment"

#: The enrollment probe's patience: long enough for a
#: local serve to answer its health route, short
#: enough that an unenrolled surface's read is not
#: held up by the asking.
_PROBE_TIMEOUT = 5


def _deployment_dir() -> Path:
    """The surface's signal deployment directory: the
    directory $GAMERIGHT_SIGNAL_DEPLOYMENT names, else
    the guided form's default place in the home
    directory."""
    named = os.environ.get(DEPLOYMENT_ENV, "").strip()
    if named:
        return Path(named).expanduser()
    return Path.home() / DEPLOYMENT_DIR_NAME


def _deployment_endpoint(directory: Path) -> str | None:
    """The serve URL a standing deployment declares, or
    None: deployment.json's host and port, read as data
    — no other field is read, and nothing read is
    printed. A directory without the file, an
    unreadable or misshapen file, or a file declaring
    no endpoint names no chain door: the surface's
    state does not stand enrolled."""
    try:
        config = json.loads(
            (directory / "deployment.json").read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        return None
    if not isinstance(config, dict):
        return None
    host = config.get("host")
    port = config.get("port")
    if isinstance(port, str) and port.isdigit():
        port = int(port)
    if not isinstance(host, str) or not host.strip():
        return None
    if isinstance(port, bool) or not isinstance(port, int):
        return None
    if not 0 < port < 65536:
        return None
    return f"http://{host.strip()}:{port}"


def _serve_answers(url: str) -> bool:
    """The enrollment probe: the chain's serve answers
    its health route with a JSON object. Any failure —
    unreachable, refused, unparseable — is the serve
    not standing at this read's moment, which is what
    not enrolled means to the derivation."""
    try:
        with urllib.request.urlopen(
            f"{url}/health", timeout=_PROBE_TIMEOUT
        ) as response:
            answer = json.loads(response.read())
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return False
    return isinstance(answer, dict)


def derived_serve() -> str | None:
    """The surface's chain door, derived from its
    enrollment at this read's moment (issue #1812):
    the serve URL its standing deployment declares,
    where the deployment stands and its serve answers;
    None where the surface stands unenrolled. Derived
    fresh on every call — nothing is cached and
    nothing is configured, so a surface crossing
    enrollment changes its next read's door without a
    restart or a configuration act."""
    url = _deployment_endpoint(_deployment_dir())
    if url is None:
        return None
    return url if _serve_answers(url) else None


def _file_verdict(ctx) -> tuple[str, dict]:
    """The file form: the verdict over the connector
    reads named as files (--check-runs, --pr-read;
    --issue-read for the landing's second half). An
    unreadable or misshapen read refuses in plain
    words before any verdict — the command never
    fabricates a verdict over a read it cannot parse."""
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
    if found.fields.get("state") == "red":
        for line in _fail_reason_lines(checks_payload, pr_payload):
            ctx.out.line(line)
    for line in found.lines:
        ctx.out.line(line)
    return found.status, dict(found.fields)


def pr_verify(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status pr-verify``.

    The door is the caller's where the caller names
    one: --serve asks the named serve (issue #1698);
    reads handed with no chain target named are judged
    as handed. Where no door is named, the door is
    derived from the operating surface's enrollment in
    the signal chain (issue #1812): enrolled — a
    deployment stands in the surface's discovery place
    and its serve answers — the verdict is the chain's
    composition at the derived endpoint; not enrolled,
    the file form's verdict over the GitHub reads the
    caller hands, its refusals unchanged. A derived
    verdict's fields carry the derivation's outcome as
    ``enrollment``; a named door's fields stand
    exactly as they stood before the derivation."""
    serve = str(getattr(ctx.args, "serve", "") or "").strip()
    if serve:
        return _serve_verdict(ctx, serve)
    derived = derived_serve()
    repo = str(getattr(ctx.args, "repo", "") or "").strip()
    pr_raw = str(getattr(ctx.args, "pr", "") or "").strip()
    checks_named = bool(str(getattr(ctx.args, "check_runs", "") or "").strip())
    if derived is not None and (not checks_named or (repo and pr_raw)):
        status, fields = _serve_verdict(ctx, derived)
        fields["enrollment"] = "enrolled"
        return status, fields
    status, fields = _file_verdict(ctx)
    fields["enrollment"] = "enrolled" if derived is not None else "not-enrolled"
    return status, fields
