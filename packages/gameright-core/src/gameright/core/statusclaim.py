"""The claim command: the acting half of the contributor
protocol's §3 claims (issue #681).

The claims ledger (``statusclaims``, incorporation step 3)
reads the §3 grammar across the watched boards and gates
it — collisions, lapses, malformed blocks. Until this
command, the acting half was a ritual: a worker starting
work posted the grammar by hand, from memory, and the
ledger's malformed class exists precisely because
hand-posted grammar fails in the field. This command
performs the act the ledger reads, as one atomic
operation (the design comment on issue #681 settles the
shape; ``statusclaimtext`` composes the blocks and
derives the Row, ``statusclaimboard`` is the board seam,
``statusclaimact`` carries the two acts' flows):

- **the grammar block, posted by construction** —
  composed in one hand and verified against the
  ledger's own parser before posting, so the ledger
  reads the tool's output as a well-formed claim
  because it cannot be anything else;
- **the board's claim labels, in the same act** — the
  ``claimed`` label and its ``active`` companion
  (issue #1184) ensured and applied. Comment first,
  labels second — the comment is the claim's substance
  and the labels its cache. After both, the act re-reads
  the issue through the ledger and verifies; either
  half missing is named a half-act, with its remedy;
- **the Row keyed from the triage derivation, never
  typed** — the issue's derivation record supplies the
  key (row slug, or the door form); a record settling
  no key, or no record, refuses in plain words.

The guards are the ledger's own read of the issue,
taken before acting: another agent's live claim refuses
the act, naming the holder (§3's first claim wins — the
tool does not manufacture the collision the gate then
names); the same agent already holding the issue live
completes idempotently; a lapsed claim takes a fresh
block, the renewal supersession reads.

**The claims mode composes (#680).** On an ``off``
board the command refuses in plain words, naming the
mode and where it is set — the tool declining to act,
stated as such, never a claim that claiming is
impossible there. On ``read`` it acts. **The release
half is the same surface**: ``--release`` posts the
release in the grammar the ledger parses. Fixture
boards in tests stand in for live ones; the command
names its target on every run.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status claim`` is a **write** — it posts to the board.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from . import statusclaimact, statusclaimboard, statuspacket
from . import statusclaimrelease
from .found import Found, _root, github_stand_down, read_only_stand_down
from .statuspacket import _gh_on_path


def run_claim(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repo: str = "",
    issue: int = 0,
    agent: str = "",
    batch: str = "",
    note: str = "",
    release: bool = False,
    now: datetime | None = None,
) -> Found:
    """One claim act (or, with ``release``, one release
    act) against one issue on one board. Every refusal
    is plain words before any write; every write is
    verified by re-reading the issue through the ledger
    itself (``statusclaimact`` carries the two acts)."""
    moment = now if now is not None else datetime.now(timezone.utc)
    action = "release" if release else "claim"
    fields: dict = {
        "requester": requester,
        "repo": repo,
        "issue": issue,
        "agent": agent,
        "action": action,
    }
    lines: list[str] = []

    def fail(error: str, *extra: str) -> Found:
        return Found(
            lines=lines + list(extra),
            status="FAIL",
            fields={**fields, "error": error},
        )

    if not repo or "/" not in repo:
        return fail(
            "no-repo",
            "name the board with --repo owner/name — "
            "the act lands on one board, and a target is "
            "never guessed from the configured pool.",
        )
    if not issue or issue < 1:
        return fail(
            "no-issue",
            "name the issue with --issue N — the act "
            "lands on one issue.",
        )
    if not agent or not agent.strip():
        return fail(
            "no-agent",
            "name the claiming agent with --agent — the "
            "grammar's Agent: line is the claim's "
            "identity, and the tool does not invent one.",
        )
    agent = agent.strip()
    fields["agent"] = agent
    for value, name in ((agent, "--agent"), (batch, "--batch")):
        if "\n" in value or "\r" in value:
            return fail(
                "misshapen-field",
                f"{name} must stand on one line — it is "
                "written into the grammar block as one "
                "line, and a line break in it would "
                "corrupt the grammar the ledger reads.",
            )
    batch = batch.strip()
    config, problems = statuspacket.load_config(root)
    if problems:
        return Found(
            lines=problems + ["The act did not run."],
            status="FAIL",
            fields={**fields, "error": "bad-config"},
        )
    watch = statuspacket.resolve_watch(
        config, requester, [repo], "", ""
    )
    fields["requester"] = watch.requester
    if watch.claims_mode_for(repo) == "off":
        return fail(
            "claims-off",
            f"{repo}'s claims mode is off — declared "
            f"by `claims_mode:` in "
            f"{statuspacket.CONFIG_REL}, the setting "
            "#680 added — so this tool does not act "
            "there. The refusal is the tool declining "
            "to act, stated as such: the mode governs "
            "the house's reading and tooling, never the "
            "act of claiming, which the protocol's own "
            "discipline governs.",
        )
    if not _gh_on_path():
        return fail(
            "no-gh",
            "the GitHub CLI (`gh`) is not on PATH; the "
            "act posts through it. Install gh from "
            "https://cli.github.com and run "
            "`gh auth login` once.",
        )
    record, entry, problem = statusclaimboard.issue_entry(
        repo, issue, moment
    )
    if record is None:
        return fail("unread-issue", problem)
    if str(record.get("state", "")).upper() != "OPEN":
        return fail(
            "closed-issue",
            f"{repo} #{issue} is not open — the ledger "
            "reads open issues, and a claim on a closed "
            "issue would stand nowhere it can be read.",
        )
    act = statusclaimact.Act(
        repo=repo, issue=issue, agent=agent, moment=moment,
        lines=lines, fields=fields,
        checkouts=config.checkouts or {},
    )
    if watch.claims_form_for(repo) == "assignment":
        # The board's declared form chooses the acts
        # (issue #1460): on an assignment-form board the
        # claim stands in the assignment field and the
        # journal's derivation, and the comment form's
        # acts never run — the form's own hand acts
        # retired with GR #1729, and run_act carries the
        # retirement's refusal.
        from . import statusclaimassign

        return statusclaimassign.run_act(
            act, watch, batch, note, release
        )
    if release:
        return statusclaimrelease.run_release(act, entry, note)
    return act.run_claim(record, entry, batch, note)


def claim(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status claim``."""
    args = ctx.args
    for gate in (
        github_stand_down(
            _root(ctx), "The claim",
            "the claim's read of the issue and its comments",
        ),
        read_only_stand_down(
            _root(ctx), "The claim", "the claim's comment on the issue",
        ),
    ):
        if gate is not None:
            ctx.out.extend(gate.lines)
            return gate.status, dict(gate.fields)
    found = run_claim(
        _root(ctx),
        requester=str(
            getattr(args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repo=str(getattr(args, "repo", "") or ""),
        issue=int(getattr(args, "issue", 0) or 0),
        agent=str(getattr(args, "agent", "") or ""),
        batch=str(getattr(args, "batch", "") or ""),
        note=str(getattr(args, "note", "") or ""),
        release=bool(getattr(args, "release", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
