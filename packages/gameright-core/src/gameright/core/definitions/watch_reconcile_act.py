"""Core's watch command definitions, from ``watch reconcile-act`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, STAND_DOWN, handler_wired, stand_down


def register_watch_reconcile_act(registry: Registry) -> None:
    registry.register(
        Command(
            name="reconcile-act",
            group="watch",
            help="The watcher's hands: perform the reconciliation a named transition triggers, for one registered PR (--repo, --pr) from a saved pull-request read (--pr-read FILE) over a checkout of its branch (--checkout DIR). On a settled-green PR standing conflicting because the base moved: merge the base branch in, re-derive the baselines at landing through the checks' own saves with --landing-with naming the incoming side, correct a claimed changelog label the chain has taken (the corrections read from the landing step's own plan), push, and record the act on the PR with its evidence — the routine case never reaches a human. On a settled-red PR failing only the generated-surfaces check with the base moved under it (the generated-stale transition), the same hands serve a clean or conflicting PR: the registry surfaces are regenerated over the merged tree on every such act, and the composed tree is read by the verify read (setup verify) before anything pushes — a tree that still stands stale pushes nothing and flags what the read names. On a PR still waiting on its checks standing conflicting (the waiting-conflicted transition), the same hands serve the conflicting PR in the same course — merge in, regenerate, re-derive, verify, push — and a content conflict the merge cannot take cleanly flags to the holder, so the holder is woken with the conflict named either way. A flag fires only for a valid issue: a content conflict the merge cannot take cleanly, a baseline recomputation beyond measured growth, a composed tree still stale after regeneration, or repeated reconciliation failure on the same PR; checks red on the reconciled tree flag where they settle. Writes the watch state (--state) and the sink (--sink); pushes the PR's branch.",
            handler="gameright.core.watchact:reconcile_act_command",
            args=(
                Arg("repo", help="The repo, as OWNER/REPO."),
                Arg("pr", type="int", help="The registered PR to reconcile."),
                Arg("checkout", help="A checkout of the PR's branch, carrying the git identity its commits stand under."),
                Arg("pr-read", help="A file holding the pull-request read (JSON, the pull_request_read shape) whose mergeable_state and head/base refs the act judges from."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
                Arg("sink", help="The event sink file to append the act's events to (JSON lines)."),
            ),
            access="write",
            posture=handler_wired(STAND_DOWN),
        )
    )
    registry.register(
        Command(
            name="reconcile-course",
            group="watch",
            help="The stale-PR merge-up and regeneration course (issue #1929): read one PR's board — its head's check runs and every failing check's own lines (annotations and job log) — and speciate its red from those lines, never from a check's name alone, through the standing tools' own staleness vocabulary (the baselines derivation's refusals and banked-record states, the generated surfaces' stale statements, the catalogs check's derived-content payload). When every failing check speciates as the staleness class alone, the course completes the named transition — 'red, staleness alone: main moved' — for the head and the reconcile act serves it unattended in its course form: merge the base branch in, regenerate the generated surfaces, re-derive the baselines at landing record by record, read the composed tree with the verify read, re-prove the failing checks' local forms over the composed tree (the prove triage over the landing range and every board-named failing test re-run), and push — the course's acts recorded on the PR's face. A red that speciates as a build defect, or one no species names, stops the course before any git act, with the stop and the lines read stated on the PR's face; a true merge conflict stops it at the act's own flag, likewise recorded. The course never lands the PR it serves and never cures a defect it meets. An unregistered PR is registered in the act under the course's own destination (watch unregister reverses it). Writes the watch state (--state) and the sink (--sink); pushes the PR's branch.",
            handler="gameright.core.watchcourse:reconcile_course_command",
            args=(
                Arg("repo", help="The repo, as OWNER/REPO."),
                Arg("pr", type="int", help="The PR to run the course for."),
                Arg("checkout", help="A checkout of the PR's branch, carrying the git identity its commits stand under."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
                Arg("sink", help="The event sink file to append the course's events to (JSON lines)."),
            ),
            access="write",
            posture=handler_wired(STAND_DOWN),
        )
    )
    registry.register(
        Command(
            name="label-check",
            group="watch",
            help="Read one registered PR's claimed changelog labels against the live chain, from a checkout of its branch (--checkout DIR standing on that branch), and fire the named transition — 'entry label stale: the chain moved' — into the sink (--sink) when a landing ahead of the PR has taken a label its entry claims. The staleness read derives through the landing step's own plan (doc changelog land's machinery, anchored at --base-ref, default origin/main): the name reported stale is the name the landing step assigns. Claimed names only: an entry under the versionless working name (next-<slug>.md) claims no number, so the chain can take nothing from it and the condition has nothing to fire on — it retires with the claimed form. Surface and trigger only: the correction is the landing step's and the reconcile act's, never the watcher's; this command renames, merges and pushes nothing. The transition dedups per (repo, PR, head, condition): a re-read at the same head fires nothing, a new head fires again. Writes the watch state (--state) and the sink.",
            handler="gameright.core.watchact:label_check_command",
            args=(
                Arg("repo", help="The repo, as OWNER/REPO."),
                Arg("pr", type="int", help="The registered PR whose claimed labels to read."),
                Arg("checkout", help="A checkout of the PR's branch, standing on that branch."),
                Arg("base-ref", help="The ref the live chain is read from (default: origin/main) — the base the landing step judges against."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
                Arg("sink", help="The event sink file to append the fired transition to (JSON lines)."),
            ),
            access="write",
            posture=handler_wired(STAND_DOWN),
        )
    )


def register_watch_land(registry: Registry) -> None:
    registry.register(
        Command(
            name="land",
            group="watch",
            help="The standing landing act (issue #2188): judge one PR (--repo, --pr) from its board — the PR, its head's check runs, the base branch protection's required contexts, its reviews, the cards its Refs lines name, the sweep's settings — and, where it stands settled green, land it as a standing act: the statement posted on the PR's face and the merge performed by merge commit in the same act, naming the judged head so a moved head refuses the merge itself. The merge's second half is the changelog assignment (DD #3131): where --checkout-root stands, the merge act (doc changelog land --merged) runs on the merged tree in the same act and its mechanical commit pushes as part of the landing, the assignments or the refusal stated on the PR's face; landings no consumer drives are assigned by the landing consumer's post-merge leg over the identical act. Every settled-green PR resolves as machinery — no desk's or main's hand in the path. The emergency mark is read for the record, not as a gate: a named card standing open with priority:critical, or the PR carrying it, and a marked landing carries the statement's emergency form, with the mark's face record and the emergency transfer standing on it. Settled green: the head's runs settled green under the verdict core, with every required context standing green among them. No cure standing: no reviewer's standing change request, and neither of the sweep's labels (its block label, its cure label — read from the repo's own pr-sweep settings at act time) on the PR. A refusal is posted on the PR's face with its ground, once per head — the refusal is the exception's signal, for every PR; a wait (unsettled, mergeable unread, draft) posts nothing. The act is the standing landing leg — the domain layer's LandingConsumer cranks it; a hand may also run it. An unregistered PR is registered in the act under the act's own destination (watch unregister reverses it). Writes the watch state (--state) and the sink (--sink); merges the PR.",
            handler="gameright.core.watchact:land_command",
            args=(
                Arg("repo", help="The repo, as OWNER/REPO."),
                Arg("pr", type="int", help="The PR to judge and, on a whole pass, land."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
                Arg("sink", help="The event sink file to append the act's events to (JSON lines)."),
                Arg("checkout-root", help="The checkout root the landing's second half stands its merged-tree checkout under (DD #3131): on a landing, the merge act (doc changelog land --merged) runs on the merged tree there and its mechanical commit pushes as part of the landing. Unset, the assignment stands down by name in the act's answer — it is the landing consumer's post-merge leg's work, in the leg's deployment form."),
            ),
            access="write",
            posture=stand_down(
        "The watch land surface", "its landing and watch-state writes"
    ),
        )
    )

def register_watch_compose(registry: Registry) -> None:
    registry.register(
        Command(
            name="compose",
            group="watch",
            help="The composition act (DD #3095): judge one DepthDriver pull request from its board — open, not draft, armed (auto-merge standing on it), and uncomposed against the current main tip — and, where the composition is owed, perform it in the checkout of the pull request's branch (--checkout DIR): the pre-composition head merged to the tip, the five landing functions in DepthDriver protocol's standing order over the merged tree (changelog land; baselines chaining; growth assembly; ledger render; fingerprint land), the composition pushed to the branch under the machinery's identity and stated on the pull request's face in the same act. The composition is composed always from the pre-composition head, never from the machinery's own partial output, and re-executes on main's every move beneath the armed pull request. A refusal — the merge conflicting on the work's own files, a function refusing a claim it cannot chain, work standing over a composition that cannot be re-stood — is stated on the face with its ground, once per standing ground (the pre-composition head and the tip), and nothing pushes behind it; an unarmed, out-of-scope, or already-composed pull request stands down in silence. The act is the composition leg — the domain layer's CompositionConsumer cranks it; a hand may also run it. An unregistered pull request is registered in the act under the act's own destination (watch unregister reverses it). Writes the watch state (--state) and the sink (--sink); pushes the pull request's branch.",
            handler="gameright.core.watchact:compose_command",
            args=(
                Arg("repo", help="The repo, as OWNER/REPO."),
                Arg("pr", type="int", help="The PR whose composition the act judges and, where owed, performs."),
                Arg("checkout", help="A checkout of the PR's branch, standing on that branch at its head — the course consumer's per-PR worktree, or a hand's own checkout for a specimen. The act reads and writes this tree."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
                Arg("sink", help="The event sink file to append the act's events to (JSON lines)."),
            ),
            access="write",
            posture=stand_down(
        "The watch compose surface", "its composition and watch-state writes"
    ),
        )
    )

def register_watch_open(registry):
    """`watch open`: the opening act — the claim
    read and effected in the board's own form, the
    body composed with its closing pair, the PR
    created, auto-merge armed in the same act, and
    the PR registered with the watcher."""
    registry.register(Command(
        name="open",
        group="watch",
        help="Open a pull request as one act: the "
             "claim first, in the board's own form — "
             "the board's claims carriage is read "
             "from its declarations (the repo's own "
             "claims settings where the board "
             "carries its own bot; else the status "
             "config's claims form for the repo). "
             "The opener's live claim proceeds; a "
             "claimable issue is claimed in that "
             "form in the act; another holder, or an "
             "issue gated, blocked or closed, "
             "refuses before anything is created — "
             "and on an assignment-form board the "
             "act reads the derived hold and refuses "
             "if none stands, manufacturing none. "
             "The body is composed with Closes #N "
             "beside the standalone Refs #N line at "
             "its head, the opener's own prose "
             "carried under the pair. The PR is "
             "created through the API and auto-merge "
             "is armed in the same act, the arming "
             "read back from the board: an arming "
             "failure fails the act loudly with the "
             "PR named — an opening never returns "
             "success standing unarmed. The opened "
             "PR is registered with the watcher "
             "under the act's own destination "
             "(watch-open; watch unregister reverses "
             "it). The branch stands pushed before "
             "the act runs; the serve layer owns no "
             "part of the opening.",
        handler="gameright.core.watchact:open_command",
        args=(
            Arg("repo", help="Repository as OWNER/REPO."),
            Arg("issue", type="int",
                help="The issue the opening claims and closes."),
            Arg("branch",
                help="The branch the PR opens from, as it stands on the board."),
            Arg("agent",
                help="The claiming identity, in the board's claim form."),
            Arg("title",
                help="The PR's title — the opener's, carried as given."),
            Arg("body",
                help="The opener's prose for the body; the act stands the closing pair at its head."),
            Arg("base",
                help="The base branch (default: the repo's default branch)."),
            Arg("batch",
                help="The Row key the standing claim act requires on a board whose Row form names one (comment form only)."),
            Arg("root",
                help="The watching tree: holds design/status.yaml — the claims form declarations (default: found upward)."),
            Arg("requester",
                help="The status packet's requester name (default: the packet default)."),
            Arg("state",
                help="Watch state file (default: ~/.gameright/watch.json)."),
            Arg("sink",
                help="Append the opening's event as JSONL to this file."),
        ),
        access="write",
        posture=stand_down(
            "The opening act",
            "its claim and pull request on the board"),
    ))


def register(registry: Registry) -> None:
    """The definitions composition entry (GR #2460): this
    module's own register functions, in the order the retired
    chain called them."""
    register_watch_reconcile_act(registry)
    register_watch_land(registry)
    register_watch_compose(registry)
    register_watch_open(registry)

