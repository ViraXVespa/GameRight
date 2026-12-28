"""Core's setup command definitions, from ``setup verify`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, stand_down


def register_setup_verify(registry: Registry) -> None:
    registry.register(
        Command(
            name="verify",
            group="setup",
            help="Generated files, verified against their sources — the verify-only read (issue #1307): every branch-rendered surface the merge driver declares (the size baselines, the CI workflows; the benchmark summaries stand outside the set, under their own retirement grade) is rendered twice in a scratch worktree of the committed tree (HEAD) — one worktree per surface, so each surface is judged against the judged tree alone — through the same dispatch the commit-time hook and the merge resolver run, the two passes standing on one board snapshot, and the committed files are compared against the settled render. The judged tree is never written and each scratch worktree is removed in the act. Each surface is judged in its own adjudicated form: a tree-input surface standing behind its render FAILs the read, naming the surface and its stale paths; a render that does not settle FAILs as a render defect; a render that refuses (the baselines derivation's beyond-claim refusal among them) FAILs with the refusal's own words. The publish-rendered surfaces (the registry surfaces, the roadmap render, the code-map sync, a carried showcase site — GR #2027) are not judged here at all: they render at the Pages publish by `setup merge-render`, whose read-back is their verdict, so this read names them publish-rendered and renders nothing for them — CI checks conformance (the registry definitions ride as ordinary code and are judged as code), and the publish act does the generation. In a coupled tree a surface whose render an unconsumed toolset registers is named not verified, never failed (issue #826). This is the read the generated CI's generated-surfaces job runs: CI checks that committed generated files match their sources and authors nothing — no bot-authored commits, no bot-authored PRs. Handed a change set (--diff, issue #1399), the read renders only the surfaces the change triggers — the commit-time hook's triggering discipline over the same declarations — and names the rest as not triggered, so a pull request pays only for the surfaces it could have staled; the unscoped read stands as the form a push and a manual run receive.",
            handler="gameright.core.commitrender:verify",
            args=(
                Arg(
                    "root",
                    help="Repo tree to verify (default: the project tree the working directory is in).",
                ),
                Arg(
                    "diff",
                    help="Scope the read to a change set (issue #1399): a file holding `git diff --name-status` output — the dialect the changelog check consumes. Only the surfaces the change triggers are rendered, by the commit-time hook's own triggering discipline over the same declarations (a surface stands triggered when a changed path stands in its declared inputs or outputs; the baselines surface by its own rule); every surface not rendered is named not triggered, with the rule stated, so a scoped pass never reads as a full one. A diff file that cannot be read, or one naming no changed path, refuses the read in plain words rather than verifying nothing and passing. Without --diff the read stands over every declared surface, as it always has — the form a push, a manual run, and any caller without a diff receives.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="generate",
            group="setup",
            help="Generated files, pulled and remade before a pull request opens (issue #1505): the one call that performs the pull and the remake as a single programmatic step in the seat's own tree. The pull fetches the remote's default branch and judges the current branch's currency with it; a merge (or a fast-forward of the default branch itself) is performed only when --merge asks for it — unasked, a branch standing behind refuses in plain words naming the merge it did not run, because a regeneration does not move a branch unasked in whatever tree it is invoked in (issue #1676) — and asked, the merge stands as the report's headline, its line first; the remake then regenerates every branch-rendered surface the merge driver declares (the size baselines, the CI workflows; the benchmark summaries stand outside the set, under their own retirement grade) — the publish-rendered surfaces (the registry surfaces, the roadmap render, the code-map sync, a carried showcase site — GR #2027) stand outside the remake: they render at the Pages publish by `setup merge-render`, never in-branch, and the act names them as standing outside rather than carrying them through the same render dispatch the commit-time hook, the merge resolver and the verify read run — each surface twice, and it must settle, the double-render idempotence law — and what the renders changed is staged, in the commit-time hook's form, so the seat's next commit carries the composed surfaces and the PR opens composed. The roadmap's two passes stand on one board snapshot (the one-board discipline); the baselines render is the landing derivation naming the pulled ref — the commit MERGE_HEAD named during the pull's merge — or HEAD when the branch already stood current, and growth beyond every recorded claim refuses the act in the derivation's own words: a raise still takes its recorded, deliberate act, never a silent banking. The refusals are plain: a merge already in progress (that state belongs to the commit and the resolver), a detached head (the pull merges into a branch), and a pull whose merge stops on conflicts — the generated ones name `setup merge-driver`, the rest are a person's, the merge stands exactly as it stopped, and nothing is rendered over a half-merged tree. A render that fails or does not settle refuses likewise and names its surface; the surfaces already remade stand remade and the act is re-runnable — over a composed tree it renders everything and changes nothing. The act never pushes and never opens the PR: it is the step the seat form runs immediately before, so a PR's first board round reads the work, not the drift. --no-pull runs the remake alone over the standing tree, the form a caller that has just pulled by hand or has no remote to pull receives; a tree whose remote names no default branch pulls nothing and says so in the report while the remake proceeds.",
            handler="gameright.core.generateall:generate",
            args=(
                Arg(
                    "root",
                    help="Repo tree to pull and remake (default: the project tree the working directory is in).",
                ),
                Arg(
                    "no-pull",
                    kind="flag",
                    help="Skip the pull: remake every declared surface over the standing tree and stage what changes. The form a caller that has just pulled by hand, or a tree with no remote to pull, receives; a merge standing in progress still refuses the act, as it does with the pull.",
                ),
                Arg(
                    "merge",
                    kind="flag",
                    help="Ask the pull to perform the merge it judges necessary: merge the remote's default branch into the current branch (fast-forwarding when the tree stands on the default branch itself) before the remake, announced as the report's headline. Without it, a branch standing behind the default branch refuses, naming the unrun merge — the act does not move a branch unasked (issue #1676).",
                ),
                Arg(
                    "full",
                    kind="flag",
                    help="Run the remake ungated: render every declared surface in the standing form, whether or not its inputs moved. Without it, the remake is gated (issue #1717): a surface whose declared sources and own outputs stand exactly as its last settled render left them — priced from the tree's own state, never a clock — is left untouched and named gated in the report, and the roadmap's board read is taken once, in one scoped request, to price its board input; a gated run and a full run over the same tree state produce identical surfaces, byte for byte.",
                ),
            ),
            access="write",
            posture=stand_down(
        "The pre-PR generation surface", "its pull, remake and staging"
    ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_setup_verify
