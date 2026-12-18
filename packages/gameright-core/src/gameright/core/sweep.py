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
denomination, in the run's output and log. A lead is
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
from pathlib import Path

from . import sweepapi, sweepcore, sweepcred, sweepcut, sweepgrep
from .found import _gh_on_path, github_stand_down, read_only_stand_down


def _log_record(log, record: dict) -> None:
    if log is not None:
        log.write(json.dumps(record, sort_keys=True) + "\n")
        log.flush()


def surface(ctx) -> tuple[str, dict]:
    """Handler for ``gameright sweep surface``."""
    repo = str(getattr(ctx.args, "repo", "") or "").strip()
    patterns_arg = str(getattr(ctx.args, "patterns", "") or "").strip()
    dry_run = bool(getattr(ctx.args, "dry_run", False))
    want_history = bool(getattr(ctx.args, "history", False))
    clone_arg = str(getattr(ctx.args, "clone", "") or "").strip()
    log_arg = str(getattr(ctx.args, "log", "") or "").strip()

    for gate in (
        github_stand_down(
            Path.cwd(), "The surface sweep",
            "the sweep of the repo's surface through the GitHub API",
        ),
        read_only_stand_down(
            Path.cwd(), "The surface sweep", "its filings on the board",
        ) if not dry_run else None,
    ):
        if gate is not None:
            for line in gate.lines:
                ctx.out.line(line)
            return gate.status, dict(gate.fields)

    def refuse(message: str, error: str) -> tuple[str, dict]:
        ctx.out.line(f"sweep surface: {message}")
        return "FAIL", {"error": error}

    if not repo or "/" not in repo:
        return refuse("the sweep names a repo as OWNER/REPO (--repo). Nothing was swept.", "bad-repo")
    if not patterns_arg:
        return refuse("the sweep names a pattern corpus (--patterns FILE). Nothing was swept.", "bad-patterns")
    try:
        corpus_text = Path(patterns_arg).expanduser().read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return refuse(f"the pattern corpus at {patterns_arg} cannot be read ({exc}). Nothing was swept.", "bad-patterns")
    patterns, classes, problem = sweepcore.parse_corpus(corpus_text)
    if problem:
        return refuse(problem, "bad-patterns")
    credential = sweepcred.CLASS_NAME in classes
    if want_history and not clone_arg:
        return refuse(
            "--history reads committed files from a local clone: name it with --clone DIR "
            "(code search is blind to committed files, so the sweep never reads them that way). "
            "Nothing was swept.",
            "bad-clone",
        )
    if not _gh_on_path():
        return refuse(
            "the GitHub CLI (`gh`) is not on PATH; the sweep enumerates and edits through it. "
            "Install gh from https://cli.github.com and run `gh auth login` once. Nothing was swept.",
            "no-gh",
        )

    log = None
    if log_arg:
        try:
            log = Path(log_arg).expanduser().open("a", encoding="utf-8")
        except OSError as exc:
            return refuse(f"the log file at {log_arg} cannot be opened ({exc}). Nothing was swept.", "bad-log")

    counts = {"hits": 0, "excised": 0, "queued": 0, "history": 0}
    if credential:
        counts["credential"] = 0
    queue_lines: list[str] = []
    lead_lines: list[str] = []
    try:
        items, problem = sweepapi.enumerate_items(repo)
        if problem:
            return refuse(f"{problem}. Nothing was swept.", "unreadable-repo")
        for item in items:
            if credential:
                for lead in sweepcred.find_leads(item.body):
                    counts["credential"] += 1
                    lead_lines.append(
                        f"{item.label} [{sweepcred.CLASS_NAME}: {lead.shape}] "
                        f"line {lead.line}: {lead.masked}"
                    )
                    _log_record(log, {
                        "item": item.label, "kind": item.kind,
                        "class": sweepcred.CLASS_NAME, "shape": lead.shape,
                        "action": "reported", "verified": False,
                        "match": lead.masked,
                    })
            plan = sweepcore.classify_item(item.body, patterns)
            if not plan.blocks:
                continue
            counts["hits"] += len(sweepcore.find_hits(item.body, patterns))
            for block in plan.queued:
                counts["queued"] += 1
                label = (
                    f"{item.label} [{block.shape}] lines {block.start_line + 1}-{block.end_line}: "
                    f"{'; '.join(block.patterns)}"
                )
                queue_lines.append(label)
                _log_record(log, {
                    "item": item.label, "kind": item.kind, "class": block.shape,
                    "action": "queued", "verified": False,
                    "patterns": block.patterns,
                })
            if not plan.excisable:
                continue
            problem = sweepcut.verify_excision(item.body, plan.new_text, plan.removed)
            if problem:
                ctx.out.line(
                    f"sweep surface: HARD STOP at {item.label}: the planned excision "
                    f"does not verify ({problem}). Nothing further was applied."
                )
                return "FAIL", {"error": "plan-unverified", **counts}
            if dry_run:
                counts["excised"] += 1
                ctx.out.line(f"{item.label}: would excise {len(plan.excisable)} block(s) — dry run, nothing written")
                _log_record(log, {
                    "item": item.label, "kind": item.kind, "class": "block",
                    "action": "planned", "verified": True,
                    "patterns": [p for b in plan.excisable for p in b.patterns],
                })
                continue
            if not sweepapi.api_patch(item.endpoint, plan.new_text):
                ctx.out.line(
                    f"sweep surface: HARD STOP at {item.label}: the edit could not be "
                    "applied through the API. Nothing further was applied."
                )
                return "FAIL", {"error": "edit-failed", **counts}
            live = sweepapi.api_body(item.endpoint)
            if live != plan.new_text:
                ctx.out.line(
                    f"sweep surface: HARD STOP at {item.label}: the read-back does not "
                    "stand byte-identical to the verified plan. Nothing further was applied."
                )
                return "FAIL", {"error": "readback-mismatch", **counts}
            counts["excised"] += 1
            ctx.out.line(f"{item.label}: excised {len(plan.excisable)} block(s), read-back verified")
            _log_record(log, {
                "item": item.label, "kind": item.kind, "class": "block",
                "action": "excised", "verified": True,
                "patterns": [p for b in plan.excisable for p in b.patterns],
            })

        if want_history:
            hits, problem = sweepgrep.grep_clone(Path(clone_arg).expanduser(), patterns, history=True)
            if problem:
                return refuse(f"{problem}. The API surfaces above stand as swept.", "bad-clone")
            counts["history"] = len(hits)
            for hit in hits:
                ctx.out.line(
                    f"{hit.where} {hit.path}:{hit.line} [{hit.pattern.tag}] {hit.pattern.text}"
                )
                _log_record(log, {
                    "item": f"{hit.where} {hit.path}:{hit.line}", "kind": "history",
                    "class": hit.pattern.tag, "action": "reported", "verified": False,
                    "patterns": [hit.pattern.text],
                })
    finally:
        if log is not None:
            log.close()

    if queue_lines:
        ctx.out.line("judgement queue (edited nothing — the calls are the sweep's, by hand):")
        for line in queue_lines:
            ctx.out.line(f"  {line}")
    if lead_lines:
        ctx.out.line(
            "credential-shaped leads (edited nothing — a shape match is a lead "
            "for review, never a verdict that a secret stands there):"
        )
        for line in lead_lines:
            ctx.out.line(f"  {line}")
    mode = " (dry run — nothing was written)" if dry_run else ""
    leads = f", {counts['credential']} credential-shaped lead(s)" if credential else ""
    ctx.out.line(
        f"sweep surface over {repo}: {counts['hits']} hit(s), {counts['excised']} item(s) "
        f"excised, {counts['queued']} queued, {counts['history']} history hit(s) reported{leads}{mode}."
    )
    return "PASS", {"repo": repo, "dry_run": dry_run, **counts}
