"""Core's sweep command definitions, from ``sweep about`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, STAND_DOWN, handler_wired, stand_down

from .about import register_about


def register_sweep_about(registry: Registry) -> None:
    register_about(registry, "sweep")
    registry.register(
        Command(
            name="surface",
            group="sweep",
            help="Sweep one repo's public surfaces for a banned text class named by a pattern corpus (--patterns FILE: one literal pattern per line, each tagged by class — `grant` for an invocation of the class, `record` for a ruling record or provenance recital). Enumerates every hit across issue and PR bodies and issue comments through the GitHub API, classifies each hit by shape, and excises the one mechanical shape — a grant hit standing alone, its whole paragraph or heading section the banned material and nothing else — verifying the plan byte-for-byte outside the excised spans before it writes and the written body byte-for-byte by read-back after; any verification failure is a hard stop and nothing further is applied. Woven clauses and every record hit are edited not at all: they stand in the printed judgement queue for a hand to judge. A corpus may also carry a class line (`class<TAB>credential-shaped`) enabling the shipped credential-shaped class (issue #999): named and off by default, enabled only by that authored line in the corpus, carrying its own pattern matcher fenced from the corpus's literals — its matches on the same surfaces file as credential-shaped leads for review under the class's own stated form, never excised and never merged into the corpus's findings, each lead naming the item, the shape and the line with the match masked to its head and length. Edits are silent — the tool posts nothing about a removal. With --history, committed files are enumerated too, at the tip and through history, by grepping a local clone (--clone DIR) — never code search, which is blind to committed files; history hits are reported, never excised (rewriting history is its own act). --dry-run plans and verifies every excision and writes nothing; --log FILE appends the per-item log (item, class, action, verified) as JSON lines.",
            handler="gameright.core.sweep:surface",
            args=(
                Arg("repo", help="The repo to sweep, as OWNER/REPO."),
                Arg("patterns", help="The pattern corpus file: one `TAG<TAB>pattern` line per pattern, TAG grant or record."),
                Arg("history", kind="flag", help="Also enumerate committed files at the tip and through history, from the local clone --clone names."),
                Arg("clone", help="A local clone of the repo, read for the --history enumeration (clone+grep, never code search)."),
                Arg("dry-run", kind="flag", help="Plan and verify every excision, write nothing."),
                Arg("log", help="A file the per-item log is appended to, one JSON record per hit (item, class, action, verified)."),
            ),
            access="write",
            posture=handler_wired(STAND_DOWN),
        )
    )
    registry.register(
        Command(
            name="retire-verify",
            group="sweep",
            help="Verify worktrees and working directories for retirement (issue #1047): for each named directory, gather the full evidence set — git state (clean/dirty, branch, HEAD), whether its commits stand in the repo's main (--main, default main), unpushed commits, open PRs on its branch (through gh), live-process references, and consumer references across the config surfaces --consumer-root names — and render a disposition from the fixed table: safe-to-remove, holds-unmerged-work, or disqualified, with the reason. A directory whose state cannot be read is a hold, never a guess. The verifier only verifies: it removes nothing (the actuator is issue #1048). Origin refs are fetched (metadata only) unless --no-fetch; the process table is read from the operating system, or from --process-table (pid<TAB>cwd<TAB>command line rows) — where no table can be read, every directory holds.",
            handler="gameright.core.sweepretire:retire_verify",
            args=(
                Arg("paths", kind="positional", help="The directories to verify, comma-separated."),
                Arg("main", help="The main branch name the merged read judges against (default: main)."),
                Arg("no-fetch", kind="flag", help="Judge against the refs as they stand; fetch nothing."),
                Arg("consumer-root", help="Directories whose files are consumer surfaces, comma-separated: config files naming a candidate's path, or records naming it, count as consumer references against it."),
                Arg("process-table", help="A process table file (pid<TAB>cwd<TAB>command line, one row per process) to judge live-process references from, in place of the operating system's own."),
            ),
            access="write",
            posture=stand_down(
        "The retire-verify surface", "its origin fetch"
    ),
        )
    )
    registry.register(
        Command(
            name="retire-act",
            group="sweep",
            help="Act on the retirement verifier's verdicts (issue #1048): for each named directory, gather the same evidence set and render the same disposition as retire-verify, then hand the verdict — never a bare path — to the actuator. A directory the conjunction passes (safe-to-remove) is removed RECOVERABLY into the trash store (--trash-root, else $GAMERIGHT_TRASH_ROOT, else the house store the standard trash tooling reads): one entry per act with a recorded trash id and an expiry (--expiry-days, default 30), restorable whole by retire-restore until the expiry. Anything else stands, held with its reason. Every act and every hold appends an audit record (what, which evidence, which id) to the store's retire-audit.jsonl. Nothing is ever permanently deleted; expiry ends restorability, not the entry. A run that completes is a PASS however the verdicts fall.",
            handler="gameright.core.sweepretireact:retire_act",
            args=(
                Arg("paths", kind="positional", help="The directories to verify and act on, comma-separated."),
                Arg("main", help="The main branch name the merged read judges against (default: main)."),
                Arg("no-fetch", kind="flag", help="Judge against the refs as they stand; fetch nothing."),
                Arg("consumer-root", help="Directories whose files are consumer surfaces, comma-separated: config files naming a candidate's path, or records naming it, count as consumer references against it."),
                Arg("process-table", help="A process table file (pid<TAB>cwd<TAB>command line, one row per process) to judge live-process references from, in place of the operating system's own."),
                Arg("trash-root", help="The recoverable trash store's root (default: $GAMERIGHT_TRASH_ROOT, else the house trash store)."),
                Arg("expiry-days", type="int", default=30, help="Days an entry stays restorable (default: 30, the house convention). Expiry ends restorability only; it deletes nothing."),
            ),
            access="write",
            posture=stand_down(
        "The retire-act surface", "its moves into the trash store"
    ),
        )
    )
    registry.register(
        Command(
            name="retire-restore",
            group="sweep",
            help="Restore one directory trashed by retire-act, whole, by its recorded trash id (issue #1048): the entry returns to its original path and the record is marked restored. Refuses in plain words — and audit-records the refusal — when the id names no standing record, the record is already spent, the entry's expiry has passed (an expired entry stands in the store, unrestorable; expiry deletes nothing), its payload is gone, or the original path stands occupied. The store is --trash-root, else $GAMERIGHT_TRASH_ROOT, else the house trash store.",
            handler="gameright.core.sweepretireact:retire_restore",
            args=(
                Arg("id", kind="positional", help="The trash id retire-act recorded for the entry."),
                Arg("trash-root", help="The recoverable trash store's root (default: $GAMERIGHT_TRASH_ROOT, else the house trash store)."),
            ),
            access="write",
            posture=stand_down(
        "The retire-restore surface", "its moves out of the trash store"
    ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_sweep_about
