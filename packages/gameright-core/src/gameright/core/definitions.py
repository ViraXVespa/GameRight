"""Core's own command definitions: ``doc changelog``, ``prove deps``, ``doc mcp``, ``doc mcp-fresh``, ``doc mcp-verify``, ``doc mcp-providers``, ``setup ci``, ``setup merge-driver``, ``setup generate``, ``setup consolidate``, ``setup starter``, ``status packet``, ``status report``, ``status populate``, ``status generate``, ``status bullets-gather``, ``status active-check``, ``status mechanism-check``, ``status claims-check``, ``status claim``, ``status claims-sweep``, ``status claims-event``, ``status issue-sort``, ``status issue-event``, ``status issue-route``, ``status closure-sweep``, ``status gauges-check``, ``status receipts-check``, ``status receipts-draft``, ``status gates-check``, ``status gate-check``, ``status figures-check``, ``status source-check``, ``status rows-check``, ``status dispatch``, ``status dispatch-check``, ``status signal``, ``status verify-check``, ``status pr-verify``, ``status landing-receipt``, ``status record-append``, ``status seat-span``, ``status seat-table``, ``status pr-sweep``, ``status decisions-check``, ``status scripture-check``, ``status lag-check``, ``status landing-check``, ``status orient``, ``status friction-scrape``, ``flow check``, ``flow steps``, ``flow gather``, ``flow understand``, ``flow implement``, ``flow prove``, ``flow review``, ``watch register``, ``watch unregister``, ``watch list``, ``watch verdict``, ``watch reconcile``, ``watch reconcile-act``, ``watch reconcile-course``, ``watch label-check``, ``watch queue``, ``watch serve``, ``sweep surface``, ``sweep retire-verify``, ``sweep retire-act``, ``sweep retire-restore``, ``sweep read-back``, ``sweep stale``.

The registry is federated (see ``registry.load_registry``): toolsets
register through the ``gameright.commands`` entry point, but these
commands are core's own — their handlers live in this package
(``changelog``, ``deps``, ``mcp``, ``cisetup``, ``starter``, ``statuspacket`` and ``statusreport``), they are the load-bearing mechanics every
consumer repo needs, and they must work with nothing but gameright-core
installed. Core registers them itself, before any discovered provider.
The ``setup``, ``status`` and ``flow`` groups are core's own too, so core registers
their ``about`` commands itself (no toolset provider carries them).

This module also carries the one handler every group shares:
``about``, which describes its group and lists the group's commands
*from the registry*, so what the user sees at runtime is the same data
the MCP list and the catalog are generated from. It lives in core —
not in any one toolset — because every toolset needs it; a provider
registers its group's ``about`` through ``register_about`` below.
"""
from __future__ import annotations

from .registry import Arg, Command, Context, Registry


def about(ctx: Context) -> tuple[str, dict]:
    """Describe this command's phase group and list its commands."""
    group_help = dict(ctx.registry.groups())[ctx.command.group]
    ctx.out.line(f"{ctx.command.group} — {group_help}")
    for cmd in ctx.registry.commands(ctx.command.group):
        line = f"  gameright {cmd.id:<18} {cmd.help}"
        if getattr(ctx.args, "verbose", False):
            line += f"  [{cmd.handler}]"
        ctx.out.line(line)
    if ctx.command.group == "status":
        # The status group carries a config schema (design/
        # status.yaml) that an adopter must be able to discover
        # from the CLI alone (#170): its about also prints the
        # worked example, from the one copy in statuspacket.
        from . import statuspacket

        for line in statuspacket.about_lines():
            ctx.out.line(line)
    return "INFO", {"group": ctx.command.group}


def register_about(registry: Registry, group: str) -> None:
    """Register a group's ``about`` command (every group carries one)."""
    args = ()
    if group == "look":
        # One flag, so the definition system has an argument to carry
        # through the CLI parser and both generated surfaces.
        args = (Arg("verbose", kind="flag", help="Also show each command's handler path."),)
    registry.register(
        Command(
            name="about",
            group=group,
            help=f"Describe the {group} phase group and list its commands.",
            handler="gameright.core.definitions:about",
            args=args,
        )
    )


def register(registry: Registry) -> None:
    register_about(registry, "setup")
    registry.register(
        Command(
            name="ci",
            group="setup",
            help="Generate the GitHub Actions workflow for this tree's GameRight checks (.github/workflows/gameright.yml); a tree carrying a surface with a render also gets the generated-surfaces job, which runs the verify-only read (`setup verify`) — CI checks that committed generated files match their sources and authors nothing (issue #1307). A tree serving the shared scenario profile (recorded in SETUP_NOTES.md) that declares its coordination config in design/status.yaml also gets the coordination checks (status claims-check, status decisions-check, status gates-check) as jobs.",
            handler="gameright.core.cisetup:ci",
            args=(
                Arg(
                    "root",
                    help="Repo tree to set up (default: the project tree the working directory is in).",
                ),
                Arg(
                    "check",
                    kind="flag",
                    help="Drift read only: PASS while the installed workflow is what this tree and version would generate; write nothing.",
                ),
                Arg(
                    "force",
                    kind="flag",
                    help="Overwrite an existing workflow that differs from a fresh generation (without it, a differing file is a refusal).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="merge-driver",
            group="setup",
            help="Generated files, merged by regeneration instead of as text (issue #840). With no flag, the resolver: in a tree where a merge has stopped on conflicts, every conflicted file a generated surface owns (the same declarations the commit-time hook and the verify read read — the registry surfaces, the roadmap render, the code-map sync, the size baselines, the CI workflows, a carried showcase site) is regenerated from the merged tree through its surface's render, verified convergent (the render runs twice and must settle), and staged; a file one side deleted while the other changed it, a file whose sources are themselves still conflicted, a render that fails, and a regeneration that does not converge are each refused in plain words and left conflicted, and files no surface owns are listed as hand-resolution and never touched. --install wires the merge driver once per clone: a .gitattributes block routing the tree's declared generated paths to the gameright-regen driver, plus this clone's git config naming its command — the driver itself never merges and never regenerates mid-merge (the tree then holds pre-merge sources, so a regeneration would bake one side in); it leaves the file conflicted and names the resolver on stderr, where git passes it through. --uninstall removes the block and the config. --list prints the declared generated paths and their surfaces.",
            handler="gameright.core.mergeregen:merge_driver",
            args=(
                Arg(
                    "root",
                    help="Repo tree to act on (default: the project tree the working directory is in).",
                ),
                Arg(
                    "install",
                    kind="flag",
                    help="Wire the clone's merge driver: write the .gitattributes block for the tree's declared generated paths and the git config naming the driver command.",
                ),
                Arg(
                    "uninstall",
                    kind="flag",
                    help="Remove the .gitattributes block and this clone's merge-driver config.",
                ),
                Arg(
                    "list",
                    kind="flag",
                    help="Print the tree's declared generated paths and the surfaces owning them; write nothing.",
                ),
                Arg(
                    "resolve",
                    kind="flag",
                    help="Regenerate every conflicted generated file from the merged tree and stage it (the default act, named for scripts).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="pretool",
            group="setup",
            help="The pre-tool denial hook (#1370): registers python -m gameright.core.pretool as a PreToolUse hook under .grok/hooks/ and records the project's setting in design/pretool.json. The hook denies the default tools the pc-offload workflow replaces (directory grep, tree and root listings, git inventory, python -c, raw _logs/ reads, direct image reads) and points each denial at the repository command. --off turns it off for this project and --on turns it back on; --check reports the registration and setting and writes nothing; --uninstall removes only the registration this tool wrote.",
            handler="gameright.core.pretoolsetup:pretool_setup",
            args=(
                Arg("root", help="Project tree to act on (default: the project tree the working directory is in)."),
                Arg("on", kind="flag", help="Turn the hook on for this project."),
                Arg("off", kind="flag", help="Turn the hook off for this project."),
                Arg("check", kind="flag", help="Report the registration and the project setting; write nothing."),
                Arg("uninstall", kind="flag", help="Remove the hook registration this tool wrote."),
            ),
        )
    )
    registry.register(
        Command(
            name="hooks",
            group="setup",
            help="Generated files, regenerated at commit time (issue #1213): a pre-commit hook regenerates the generated surfaces a commit touches and stages what they change into the commit being made, so the surfaces ride the commit that causes them and no bot authors them after the fact. The surfaces are the merge driver's own declarations (the registry surfaces, the roadmap render, the code-map sync, the size baselines, the CI workflows, a carried showcase site; the benchmark summaries stand outside the set, under their own retirement grade), a surface's inputs are its declared sources and its own outputs, and each triggered surface renders twice through the same dispatch the merge resolver and the verify read run and must settle. The hook's act refuses a commit — in plain words, naming the paths — whose triggered surfaces' inputs or outputs carry changes standing outside the commit (the renders read the working tree; the baselines derivation measures all of it), and a baselines derivation that measures growth beyond the change's recorded claims refuses the commit in the derivation's own words: a raise still takes its recorded, deliberate act before the commit, never a silent banking by the hook. With no flag, the install: the hook (a generated shim naming the installing interpreter, stamped with its version) is written into this clone's hooks directory — hooks are the clone's own, never committed — and refreshed on every run; an existing hook this tool did not write is never overwritten, and refuses the install in plain words. --check reads the installed hook against a fresh generation (current, missing, drifted or foreign) and writes nothing; --uninstall removes the hook this tool wrote and leaves any other exactly as it stands.",
            handler="gameright.core.commitrender:hooks",
            args=(
                Arg(
                    "root",
                    help="Repo tree to act on (default: the project tree the working directory is in).",
                ),
                Arg(
                    "check",
                    kind="flag",
                    help="Drift read only: PASS while the installed hook is what this tree and version would write; write nothing.",
                ),
                Arg(
                    "uninstall",
                    kind="flag",
                    help="Remove the pre-commit hook this tool wrote from this clone's hooks directory; a hook it did not write is left exactly as it stands.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="verify",
            group="setup",
            help="Generated files, verified against their sources — the verify-only read (issue #1307): every surface the merge driver declares (the registry surfaces, the roadmap render, the code-map sync, the size baselines, the CI workflows, a carried showcase site; the benchmark summaries stand outside the set, under their own retirement grade) is rendered twice in a scratch worktree of the committed tree (HEAD) — one worktree per surface, so each surface is judged against the judged tree alone — through the same dispatch the commit-time hook and the merge resolver run, the two passes standing on one board snapshot, and the committed files are compared against the settled render. The judged tree is never written and each scratch worktree is removed in the act. Each surface is judged in its own adjudicated form: a tree-input surface standing behind its render FAILs the read, naming the surface and its stale paths; a render that does not settle FAILs as a render defect; a render that refuses (the baselines derivation's beyond-claim refusal among them) FAILs with the refusal's own words; the roadmap, whose render takes the live board — an input outside the tree — is named as a regeneration note when it stands behind the board read, never a failure, and a roadmap render that cannot complete leaves it named unverified (the roadmap check's standing discipline). In a coupled tree a surface whose render an unconsumed toolset registers is named not verified, never failed (issue #826). This is the read the generated CI's generated-surfaces job runs: CI checks that committed generated files match their sources and authors nothing — no bot-authored commits, no bot-authored PRs. Handed a change set (--diff, issue #1399), the read renders only the surfaces the change triggers — the commit-time hook's triggering discipline over the same declarations — and names the rest as not triggered, so a pull request pays only for the surfaces it could have staled; the unscoped read stands as the form a push and a manual run receive.",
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
        )
    )
    registry.register(
        Command(
            name="generate",
            group="setup",
            help="Generated files, pulled and remade before a pull request opens (issue #1505): the one call that performs the pull and the remake as a single programmatic step in the seat's own tree. The pull fetches the remote's default branch and judges the current branch's currency with it; a merge (or a fast-forward of the default branch itself) is performed only when --merge asks for it — unasked, a branch standing behind refuses in plain words naming the merge it did not run, because a regeneration does not move a branch unasked in whatever tree it is invoked in (issue #1676) — and asked, the merge stands as the report's headline, its line first; the remake then regenerates every surface the merge driver declares (the registry surfaces, the roadmap render, the code-map sync, the size baselines, the CI workflows, a carried showcase site; the benchmark summaries stand outside the set, under their own retirement grade) through the same render dispatch the commit-time hook, the merge resolver and the verify read run — each surface twice, and it must settle, the double-render idempotence law — and what the renders changed is staged, in the commit-time hook's form, so the seat's next commit carries the composed surfaces and the PR opens composed. The roadmap's two passes stand on one board snapshot (the one-board discipline); the baselines render is the landing derivation naming the pulled ref — the commit MERGE_HEAD named during the pull's merge — or HEAD when the branch already stood current, and growth beyond every recorded claim refuses the act in the derivation's own words: a raise still takes its recorded, deliberate act, never a silent banking. The refusals are plain: a merge already in progress (that state belongs to the commit and the resolver), a detached head (the pull merges into a branch), and a pull whose merge stops on conflicts — the generated ones name `setup merge-driver`, the rest are a person's, the merge stands exactly as it stopped, and nothing is rendered over a half-merged tree. A render that fails or does not settle refuses likewise and names its surface; the surfaces already remade stand remade and the act is re-runnable — over a composed tree it renders everything and changes nothing. The act never pushes and never opens the PR: it is the step the seat form runs immediately before, so a PR's first board round reads the work, not the drift. --no-pull runs the remake alone over the standing tree, the form a caller that has just pulled by hand or has no remote to pull receives; a tree whose remote names no default branch pulls nothing and says so in the report while the remake proceeds.",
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
        )
    )
    registry.register(
        Command(
            name="consolidate",
            group="setup",
            help="Generated-file consolidation as one script call (issue #1403): the post-merge sibling of setup generate. The act aligns every declared version stamp to the newest version the changelog records — a stamp no changelog entry records is the named inconsistency and stops the act in plain words — then renders every surface the merge driver declares, ungated, through the same dispatch the commit-time hook, the merge resolver, the verify read and setup generate run, each surface judged settled by rendering twice and comparing every output byte for byte. The baselines render is the standing derivation: it banks the raises the renders measure, and the derivation itself composes resolve records over a standing fork (issue #1874), so a forked chain is the act's course, not its refusal; a raise beyond every recorded claim refuses the act in the derivation's own words and nothing commits. With --commit the act stages exactly its own outputs — the renders' outputs and the stamp leg's moved files, nothing else the tree carries — commits them under the tool identity (the setup ci identity: a consolidation commit is machinery's, never a person's), and runs the verify read over the committed tree, reporting its verdict as the act's own; without it the outputs stand in the working tree and the report names the read that judges them once committed. The act never pushes and never moves a branch (issue #1676): its landing route is the caller's. No seat judgment stands inside the act — the stamps, the renders, the banking and the commit are the tree's own machinery, sequenced; it is the call the generated-stale loop's course drives after a landing moves a generated source, and the call a seat runs by hand in the same place, instead of re-deriving surfaces by hand.",
            handler="gameright.core.consolidate:consolidate",
            args=(
                Arg(
                    "root",
                    help="Repo tree to consolidate (default: the project tree the working directory is in).",
                ),
                Arg(
                    "commit",
                    kind="flag",
                    help="Commit the act's outputs under the tool identity and verify the committed tree. The tree must stand clean before the act and on a branch: the commit carries exactly the act's outputs, so standing changes are refused in plain words rather than swept in, and a detached head is refused rather than committed onto. Without the flag the outputs stand in the working tree, uncommitted.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="starter",
            group="setup",
            help="Lay down the design/protocol starter: the minimal core (slim AGENTS.md router section, design index, routes.yaml skeleton, first-topic door, code map, tunables, the core protocol docs, the Refactorer constitution when the cloud route is declared — protocol/refactorer.md, the Cloud route's maintenance charter: the chartered cutter role and its job table of goal statements — and design/prove_rules.yaml, the prove umbrella's default selection declared as data) plus any opt-in modules named with --module and the agent routes and profiles named with --route/--agent (one protocol/route-<route>.md per route, per-profile incorporation files and setup docs, all recorded under the boot section of design/routes.yaml); generated surfaces come from their owning commands (doc roadmap, doc task, setup ci), and the run finishes by passing the laid-down tree's own checks. Two files are create-once — changelog/README.md (the changelog scheme's local record) and SETUP_NOTES.md (the setup's record): written only when absent, and never compared or replaced on any re-run. SETUP_NOTES.md carries machine-kept sections: the proof block between the gameright-proof markers, which `setup proof` maintains; — when a scenario is recorded — the scenario block between the gameright-scenario markers, which the starter maintains when a run names --scenario; and — when an engine is recorded — the engine block between the gameright-engine markers, which the starter maintains when a run names --engine (the tree's declared engine fact: godot, other, or none, read back by the surfaces whose behaviour differs by engine). The scenario block also carries the tree's posture (issue #944) — --source-control (github, local-git or none) and --read-only (true or false) — which the starter maintains when a run names either, and which the governed surfaces read back: under local-git the GitHub surfaces stand down by name while local surfaces keep working, under none the git-purpose surfaces stand down by name too, and under read-only the acting surfaces take their read form or stand down by name. The block also carries the tree's settings (issue #1439) — --understand-web-search (true or false) — which the starter maintains when a run names it, and which the governed texts' renders read back: the Understand step's language is re-rendered from the recorded value at every serve, so the text an agent reads is the one unconditional form its tree's value shapes. With --scenario <profile>, the run lays the starter down for one of the usage scenario profiles docs/setup.md states (shared: several people and agents work in the repo at once — the coordination machinery; solo: one operator — the lean core): the profile's module set is laid down by default, and the profile is recorded in SETUP_NOTES.md as data that `setup proof`'s closing set and `setup ci`'s check set read back; a recorded profile supplies later runs' defaults until a run names another, and changing it re-opens exactly the setup steps the new profile's set adds or drops. With --classify, print the classification worksheet for an existing corpus instead (writes nothing). With --check, write nothing and read the route drift instead: the generated route surfaces compared against the declaration in design/routes.yaml, each named current, drifted, missing or leftover.",
            handler="gameright.core.starter:starter",
            args=(
                Arg(
                    "root",
                    help="Repo tree to lay the starter into (default: the project tree the working directory is in — or, in an empty directory with no project tree above it, the working directory itself: the starter creates its own root).",
                ),
                Arg(
                    "topic",
                    help="Slug of the first design topic; names its door file design/<topic>.md (default: first-topic).",
                ),
                Arg(
                    "surface",
                    many=True,
                    help="An actor surface to record in the AGENTS.md path table and the routes boot paths (repeatable; default: a single surface named 'default').",
                ),
                Arg(
                    "code-root",
                    many=True,
                    help="A folder holding the project's own code, declared as code_roots in design/routes.yaml (repeatable; omitted: the checkers' default roots apply and no line is written).",
                ),
                Arg(
                    "module",
                    many=True,
                    help="An opt-in starter module to lay down beside the core (repeatable): graph, sessions, phases, worker, language, refactor, tools-code-map, tool-catalogues, machine, media, coverage, freeze, archives, automation, skills. None is forced; an unselected module leaves no file, route or index row.",
                ),
                Arg(
                    "language",
                    many=True,
                    help="A language the language module writes a law doc for, protocol/language-<name>.md (repeatable; required by --module language).",
                ),
                Arg(
                    "machine",
                    many=True,
                    help="A machine the machine module writes a protocol for, protocol/machine-<name>.md — a descriptive name, never a path (repeatable; required by --module machine).",
                ),
                Arg(
                    "tool-area",
                    many=True,
                    help="A tool area the tool-catalogues module writes a catalogue for, protocol/tools-<area>.md (repeatable; required by --module tool-catalogues).",
                ),
                Arg(
                    "route",
                    many=True,
                    help="An agent route to declare and render for (repeatable): a preset — local, cloud, web — or a custom route already declared under boot.routes in design/routes.yaml. Routes select the agent-facing files: one protocol/route-<route>.md per route, the router table's Recognize column, and — for cloud — the Refactorer constitution as the route's maintenance charter. Recorded under boot.routes in design/routes.yaml.",
                ),
                Arg(
                    "agent",
                    many=True,
                    help="An agent profile to incorporate (repeatable): a profile declared under boot.profiles in design/routes.yaml, or a shipped example profile (grok-build, grok-bot, opencode). Renders the profile's incorporation files (a frame at each declared path) and its human-side setup doc, protocol/agent-<name>-setup.md, and declares the profile's route with it.",
                ),
                Arg(
                    "scenario",
                    help="The usage scenario profile this setup serves: shared (several people and agents work in the repo at the same time; the starter lays the coordination modules — sessions, worker, automation — by default, and the closing set and the generated CI carry the coordination checks) or solo (one operator; the lean core, with the coordination layer recorded as deliberate skips in SETUP_NOTES.md). The profile is recorded in SETUP_NOTES.md's gameright-scenario block as data the tools read back, and supplies later runs' defaults until a run names another. Omit to take no profile — the starter's plain shape; a scenario composes with --route/--agent and neither implies the other.",
                ),
                Arg(
                    "engine",
                    help="The engine this tree serves, recorded as a declared fact: godot (the tree is a Godot project), other (an engine that is not Godot), or none (the tree serves no engine). Recorded in SETUP_NOTES.md's gameright-engine block as data — the surfaces whose behaviour differs by engine read it back to say which engine they took, falling back to the tree's own content (a project.godot at the root) when no fact stands. The fact carries no module set and changes no defaults. Omit to record no engine fact.",
                ),
                Arg(
                    "source-control",
                    help="The tree's source-control posture, recorded in the same gameright-scenario block as data the governed surfaces read back (issue #944): github (the board lives on GitHub; board surfaces read and write it — the default when no state is recorded), local-git (git works; the board lives outside GitHub, so GitHub surfaces stand down by name and local surfaces keep working) or none (source control is off: git-purpose surfaces stand down by name, and git plumbing degrades as it does on an unversioned tree). A recorded state supplies later runs' defaults until a run names another; naming one is the change act, and the block is rewritten in the run that lands it.",
                    choices=("github", "local-git", "none"),
                ),
                Arg(
                    "read-only",
                    help="The tree's read-only posture, recorded in the same gameright-scenario block (issue #944): true — acting surfaces take their read form or stand down by name — or false, the default when no state is recorded. A recorded state supplies later runs' defaults until a run names another.",
                    choices=("true", "false"),
                ),
                Arg(
                    "understand-web-search",
                    help="The tree's Understand web-search setting, recorded in the same gameright-scenario block (issue #1439): true — an Understand facing ground it is uncertain of (a mechanism or failure class not yet solved, a cause not established, an approach with no named precedent) runs a web prior-art search as part of the step, before any design hardens, the search's returns forming a packet that joins the step's inputs as collection — or false, the default when no state is recorded. The setting governs the Understand step's language texts, which every serve re-renders from the recorded value; the text itself carries no branch. A recorded state supplies later runs' defaults until a run names another; naming one is the change act, and the run that lands it re-renders the tree's placed Understand texts in the new value's form.",
                    choices=("true", "false"),
                ),
                Arg(
                    "roadmap-mode",
                    help="The roadmap mode the starter's `doc roadmap init` scaffolds: milestones (default) or pillars.",
                    choices=("milestones", "pillars"),
                ),
                Arg(
                    "classify",
                    kind="flag",
                    help="Worksheet only: classify the tree's existing design/ and protocol/ docs (routes role, header status, functional class, proposed destination) and write nothing. The migration path for a tree that already has a corpus.",
                ),
                Arg(
                    "check",
                    kind="flag",
                    help="Read only: the route drift check (issue #557) — compare the generated route surfaces against the declaration under the boot section of design/routes.yaml and write nothing. Each surface the declaration renders (one protocol/route-<route>.md per route, one protocol/agent-<profile>-setup.md per profile, a frame at each incorporation path a profile declares, protocol/refactorer.md when a cloud route is declared, and the router rows inside the AGENTS.md starter section) is named current or drifted, a rendered surface absent from the tree is named missing, and a starter-owned route file the declaration no longer renders is named as a leftover. A tree declaring no routes or profiles gets the plain statement of that fact, never a vacuous pass.",
                ),
                Arg(
                    "force",
                    kind="flag",
                    help="Replace starter-managed files that already exist with different content (without it, a differing file is a refusal and nothing is written). Create-once files (changelog/README.md, SETUP_NOTES.md) are never replaced, with or without --force.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="proof",
            group="setup",
            help="The setup proof record in SETUP_NOTES.md (issue #539): the closing checks' verdicts stand while their inputs stand, so a returning session does not re-run what is already proved. --check recomputes each closing check's input fingerprint without running any check and renders per step PROVED (skip), STALE (naming the changed input group), FAILED (a recorded failure is never skipped), UNRECORDED, EXCLUDED (prove deps and the step-2 lookups, named in docs/adopting.md) or ABSENT (not in this install); --record runs only the STALE, FAILED and UNRECORDED steps and rewrites the machine-kept block between the gameright-proof markers. --run runs the closing set whole (issue #730): the owed recorded steps run and are recorded as --record runs them, PROVED steps stand on their recorded verdicts, and the EXCLUDED steps run with the set — prove deps, the two lookups on the session's --name/--keyword choices, and a shared tree's coordination steps — every verdict printed as rendered, closing PASS when every step that took part rendered healthy and FAIL naming the steps that did not. The installed gameright version is an input to every step: a version change invalidates the whole record. The closing set follows the scenario recorded in SETUP_NOTES.md (issue #556): a tree serving the shared profile adds the coordination verification steps (status claims-check, status decisions-check, status gates-check) as EXCLUDED steps — always re-run, never skipped — and a solo tree's set never carries them. The three modes do not combine. With no flag, the read (--check) runs.",
            handler="gameright.core.setupproof:proof",
            args=(
                Arg(
                    "root",
                    help="Repo tree whose SETUP_NOTES.md carries the record (default: the project tree the working directory is in).",
                ),
                Arg(
                    "check",
                    kind="flag",
                    help="Read only: recompute the fingerprints, render each step's state, run nothing (the default).",
                ),
                Arg(
                    "record",
                    kind="flag",
                    help="Run the steps that are STALE, FAILED or UNRECORDED — never a PROVED one — and rewrite the proof block with their fresh verdicts and fingerprints.",
                ),
                Arg(
                    "run",
                    kind="flag",
                    help="Run the closing set whole: the owed recorded steps (recorded as they run; PROVED steps stand) plus every never-skipped step this install carries, each verdict printed as rendered, closing with the set's verdict.",
                ),
                Arg(
                    "name",
                    help="The fresh name the closing run's look xref step looks up — a name from the tree's own code, the session's choice (--run only).",
                ),
                Arg(
                    "keyword",
                    help="The keyword the closing run's look context step assembles context for — the session's choice (--run only).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="install-check",
            group="setup",
            help="Read the installed GameRight distributions back and judge them against the expected version (issue #782): the install route's read-back, so a stale install is refused in plain words at install time instead of surfacing later as a gate that cannot pass. The expected version is --expect when named, else the version a GameRight checkout at --root carries, else the latest published release; when no source answers, the verdict is INFO naming the installed versions with the distance stated as unknown, never a fabricated pass. A distribution that is not installed is a stated fact (partial installs are the supported shape), and one ahead of the expected version is stated as ahead; what fails is an installed distribution behind the expected version — each refusal naming the installed version, the expected version, and the upgrade command (pip install --upgrade) that remedies it, because a plain pip install reports the installed version already satisfied and changes nothing. Writes nothing.",
            handler="gameright.core.setupinstall:install_check",
            args=(
                Arg(
                    "root",
                    help="Tree the expected version may be read from when it is a GameRight checkout (default: the project tree the working directory is in).",
                ),
                Arg(
                    "expect",
                    help="The version the route states as expected; wins over the checkout's version and the published line.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="changelog",
            group="doc",
            help="Changelog mechanics: check entries, suggest the next version, land a change (assign its entry's number at landing), assemble a release under the version the releaser names.",
            handler="gameright.core.changelog:changelog",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do: check a change set, print the suggested next version (advice — the releaser names the version), land a change set, or assemble a release.",
                    choices=("check", "next", "assemble", "land"),
                ),
                Arg(
                    "root",
                    help="Repo tree to work on (default: the project tree the working directory is in).",
                ),
                Arg(
                    "diff",
                    help="File holding `git diff --name-status` output for the change set (check only).",
                ),
                Arg(
                    "range",
                    help="Git range to diff for the change set, e.g. origin/main...HEAD (check only).",
                ),
                Arg(
                    "base-ref",
                    help="Git ref whose pool a derivation reads: the change set is measured against it, its base entries and changelog read from it (check), `next` suggests against its pending pool and changelog instead of this tree's alone (next), or `land` assigns and corrects entry names against its live chain (land; required there). Without one, `next` anchors to the base discovered for the tree — the remote's default branch (origin/HEAD, else origin/main) — and refuses when a remote stands but no base can be discovered.",
                ),
                Arg(
                    "date",
                    help="Release date for the assembled heading, YYYY-MM-DD (assemble only; default: today).",
                ),
                Arg(
                    "version",
                    help="The version the releaser names for the release (assemble only; required there): the release is assembled under exactly this name — the entry files feed the changelog, and no derivation names or gates the version; `next`'s suggestion stands as advice beside the name.",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Preview without writing anything: the assembled release (assemble) or the landing step's assignments and corrections (land).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="skills",
            group="doc",
            help="The agent skills bundled with GameRight — procedures an agent loads whole and follows start to finish: list them, or print one with doc skills <name>. The first is oversized-files: what to do when a file-cap check names a file over its floor.",
            handler="gameright.core.skills:skills",
            args=(
                Arg(
                    "name",
                    kind="positional",
                    optional=True,
                    help="The skill to print whole; omit to list the bundled skills.",
                ),
                Arg(
                    "route",
                    help="Serve the skills for one agent route — local, cloud or web: the list shows only the skills serving it (each line names the routes its skill serves), and a named skill prints in that route's form where a variant file stands, the result saying which form it served.",
                ),
                Arg(
                    "pack",
                    help="Load through a bundled skill pack: with no skill name, list the pack's members in load order with the configuration each loads under; with a name, print that member's assembled text — its form as the pack's configuration modifies it (route selection, steps disabled or replaced), the result carrying the load record (pack, base version, form, modifications). A pack's configuration is the route authority for its members, so --pack and --route do not stand together.",
                ),
                Arg(
                    "operator",
                    help="Who the print addresses — agent (the default: the skill as stored, for an agent to load whole) or human (the same skill rendered for a person working by hand: the framing speaks to the operator, a generated preface says you run the steps yourself, and phrases that address an agent as such are rendered in operator voice; the stored skill text itself never changes).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="mcp-providers",
            group="doc",
            help="Declared MCP providers (issue #998): the MCP servers toolsets declare as command providers in their bundled data/mcp-providers.toml. list (the default) prints every declaration with its stated tools and recorded refusals; enumerate speaks the MCP handshake to each declared server and writes what it declares into the declaration file's machine-kept tail — the re-declaration act; check re-reads each server's live tool list against the record and names every difference (drift, an unreachable provider, a provider never enumerated). A server no toolset declares is refused by name on every act: undeclared servers are not enumerated, checked, or served.",
            handler="gameright.core.mcpproviders:mcp_providers",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    optional=True,
                    help="What to do: list the declarations (the default), enumerate them, or check them against their servers' live tool lists.",
                    choices=("list", "enumerate", "check"),
                ),
                Arg(
                    "provider",
                    help="Act on one declared provider, named as its declaration names it (default: every declared provider).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="routes",
            group="doc",
            help="Agent routes: the capability model that classifies an agent as Local, Cloud or Web — render the routes and agent profiles a tree declares under the boot section of design/routes.yaml, or classify an agent by answering the four capabilities (--reach, --code, --execution, --persistence, all four together).",
            handler="gameright.core.agentroutes:routes",
            args=(
                Arg(
                    "root",
                    help="Tree to look in (default: the project tree the working directory is in).",
                ),
                Arg(
                    "reach",
                    help="Classify an agent: where it runs — local (the user's own environment), hosted (a provider workspace) or none (a chat surface with no environment).",
                ),
                Arg(
                    "code",
                    help="Classify an agent: its code access — write, propose, emit or none.",
                ),
                Arg(
                    "execution",
                    help="Classify an agent: whether it runs the project's tools itself — full, host-mediated or none.",
                ),
                Arg(
                    "persistence",
                    help="Classify an agent: what survives between its sessions — workspace or session.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="mcp",
            group="doc",
            help="Serve the command registry as an MCP server over stdio: every command as a tool, read-only unless --write.",
            handler="gameright.core.mcp:mcp",
            args=(
                Arg(
                    "write",
                    kind="flag",
                    help="Allow write commands; without it the server is read-only and write commands refuse plainly.",
                ),
                Arg(
                    "progressive",
                    kind="flag",
                    help="Serve the Build-facing progressive door instead: three read-only tools, lookup, check and protocol, each running an existing command. Always read-only.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="mcp-verify",
            group="doc",
            help="Verify an MCP attachment mechanically: launch the server (this install's own `gameright doc mcp` unless --server names another command), read its server_info, compare its served catalogue against the tree's generated one, prove dispatch with one read-class call, and print the lag verdict.",
            handler="gameright.core.mcpverify:mcp_verify",
            args=(
                Arg(
                    "root",
                    help="Tree to verify against: its generated/mcp_tools.json is the tree's side of the comparison (default: the project tree the working directory is in).",
                ),
                Arg(
                    "server",
                    help="The server command line to launch and verify (default: this install's own `gameright doc mcp`). Name another build's server here to prove it serves this tree's surface.",
                ),
                Arg(
                    "write",
                    kind="flag",
                    help="Launch the server in its write posture (--write is appended to the server command) and report that posture; without it the server is launched read-only.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="mcp-fresh",
            group="doc",
            help="Read the version an attached MCP serve carries and its distance from landed main — the served checkout's head against origin/main, or the installed build's provenance where no checkout stands behind the serve — then refuse or refresh a stale serve for a setup or a walk, and say which.",
            handler="gameright.core.mcpfreshcmd:mcp_fresh",
            args=(
                Arg(
                    "form",
                    required=True,
                    choices=("setup", "walk"),
                    help="Which form is reading: setup or walk. A stale serve is refused, or fast-forwarded when --refresh is set, and the line names which. The surface does not proceed on a version this read did not return.",
                ),
                Arg(
                    "refresh",
                    kind="flag",
                    help="Fast-forward the served checkout to origin/main when the serve is behind. The process already attached still carries the code it started with until it is started again and read again.",
                ),
                Arg(
                    "server",
                    help="The server command line to launch and read (default: this install's own `gameright doc mcp`). Name another build's server here, as `gameright doc mcp-verify` does.",
                ),
                Arg(
                    "root",
                    help="Working directory for the launched server (default: the project tree the working directory is in).",
                ),
            ),
        )
    )
    register_about(registry, "status")
    registry.register(
        Command(
            name="packet",
            group="status",
            help="Poll the watched repos and write one status packet, windowed per requester since its last run.",
            handler="gameright.core.statuspacket:packet",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml, the watermark state, and the packet output (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool and output mode — and its own watermarks, so one agent's pull never consumes another's delta. An unconfigured name watches the default pool under its own watermarks.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Watch this repo (owner/name) instead of the configured pool; repeatable.",
                ),
                Arg(
                    "mode",
                    choices=("rolling", "archive"),
                    help="Output mode for this run, overriding the profile's: rolling keeps one status-packet.json holding the latest run; archive keeps one stamped file per run under status-packets/.",
                ),
                Arg(
                    "read",
                    choices=("checkout", "github", "db"),
                    help="Roadmap read source for this run, overriding the profile's and the config's: checkout reads each repo's design/roadmap.yaml from the local checkout named in design/status.yaml (checkouts:); github reads it from the repo's default branch on GitHub, so a stale or missing local checkout cannot freeze the numbers; db reads the signal domain's prepared views on PostgreSQL (issue #1845) — a db read that cannot answer fails named and never falls back to a stamp.",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Build the packet and print the summary, but write nothing: no packet file, no watermark movement.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="report",
            group="status",
            help="Generate the packet and render the status report: the packet's clocks, Active Work from the driver checkpoint, and the Progress lines; the only hand-written input is the bullets file the config names.",
            handler="gameright.core.statusreport:report",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml, the watermark state, and the packet output (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool, its deadlines, and its checkpoint/bullets paths — and its own watermarks, so one agent's pull never consumes another's delta. An unconfigured name watches the default pool under its own watermarks.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Watch this repo (owner/name) instead of the configured pool; repeatable.",
                ),
                Arg(
                    "mode",
                    choices=("rolling", "archive"),
                    help="Output mode for the generated packet, overriding the profile's: rolling keeps one status-packet.json holding the latest run; archive keeps one stamped file per run under status-packets/.",
                ),
                Arg(
                    "read",
                    choices=("checkout", "github", "db"),
                    help="Roadmap read source for the generated packet, overriding the profile's and the config's: checkout reads each repo's design/roadmap.yaml from the local checkout named in design/status.yaml (checkouts:); github reads it from the repo's default branch on GitHub; db reads the signal domain's prepared views on PostgreSQL (issue #1845) — a db read that cannot answer fails named and never falls back to a stamp.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="populate",
            group="status",
            help="The Status Update flow's first request (issue #961): perform the packet read, advance the watermarks to each repo's read finish, and write the staging file plus one PR report file per tracked repo under status-flow/.",
            handler="gameright.core.statusflow:populate",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml, the watermark state, and the status-flow/ output (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool, its deadlines, and its checkpoint path — and its own watermarks, so one agent's pull never consumes another's delta. An unconfigured name watches the default pool under its own watermarks.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Watch this repo (owner/name) instead of the configured pool; repeatable.",
                ),
                Arg(
                    "mode",
                    choices=("rolling", "archive"),
                    help="Output mode for the generated packet, overriding the profile's: rolling keeps one status-packet.json holding the latest run; archive keeps one stamped file per run under status-packets/.",
                ),
                Arg(
                    "read",
                    choices=("checkout", "github", "db"),
                    help="Roadmap read source for the generated packet, overriding the profile's and the config's: checkout reads each repo's design/roadmap.yaml from the local checkout named in design/status.yaml (checkouts:); github reads it from the repo's default branch on GitHub; db reads the signal domain's prepared views on PostgreSQL (issue #1845) — a db read that cannot answer fails named and never falls back to a stamp.",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Build the staging and print the summary, but write nothing: no flow files, no watermark movement.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="generate",
            group="status",
            help="The Status Update flow's second request (issue #961): compose the report from populate's staging file and the caller's notables file (JSON, per-repo separated) and write it as an editable file under status-flow/. Moves no watermark.",
            handler="gameright.core.statusflow:generate",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds the status-flow/ staging file populate wrote (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): names the staging file to compose from — staging-<requester>.json, populated for that same requester.",
                ),
                Arg(
                    "notables",
                    help="The caller's notables file: JSON, {\"repos\": {\"owner/name\": [\"<bullet>\", ...]}} — the notable work per repo, written from the PR report files populate produced. Without it the report composes with no Notable Work sections.",
                ),
                Arg(
                    "out",
                    help="Where the composed report is written (default: status-flow/report-<requester>.md in the watching tree).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="bullets-gather",
            group="status",
            help="Assemble the draft brief for the report's Notable Work bullets from the last packet's lists, the config's receipts batches, and the checkpoint's Completed Work block — each item sourced, an unreadable source a named gap. Reads only.",
            handler="gameright.core.statusbullets:bullets_gather",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml, the watermark state, and the packet output the gather reads (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool, its checkpoint path and its receipts: batch sources — and its own last packet. An unconfigured name watches the default pool.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Gather for this repo (owner/name) instead of the configured pool; repeatable.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="active-check",
            group="status",
            help="Cross-check the driver checkpoint's Active Work block against the watched repos' live boards: every stream the block names must have live work, and every stream with live work must be named. Reads only; the run fails on a mismatch.",
            handler="gameright.core.statusactive:active_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml and the checkpoint it names (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool and its checkpoint path. An unconfigured name watches the default pool.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Watch this repo (owner/name) instead of the configured pool; repeatable.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="dispatch",
            group="status",
            help="Render the brief for one dispatch record (--entry PATH): its authority quote resolves verbatim against its cited source before the brief prints. An own-direction entry renders labelled; an unresolved quote refuses — no brief exists. Reads only.",
            handler="gameright.core.statusdispatch:dispatch_render",
            args=(
                Arg(
                    "entry",
                    help="The dispatch entry file to render (its path, as given). File citations in the entry resolve against the tree that holds its store.",
                ),
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Used for file citations when the entry does not stand in a dispatch.d store.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="dispatch-check",
            group="status",
            help="Verify the dispatch store (--store, the dispatch: path, or dispatch.d at the root): every entry's authority quote resolves verbatim; the gates half compares each entry's named gates with the registry. An unread store or source is unverified, never a pass. Reads only.",
            handler="gameright.core.statusdispatch:dispatch_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused for the store when --store names it directly; the config still resolves the registry path unless --registry is given.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its dispatch: and gates: paths win over the top-level ones.",
                ),
                Arg(
                    "store",
                    help="The dispatch store directory to verify, named directly: overrides the configured dispatch: path and the dispatch.d default.",
                ),
                Arg(
                    "registry",
                    help="The approval-gates registry the gates half compares against, named directly: overrides the configured gates: path and the gates.md default.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="verify-check",
            group="status",
            help="Verify the evidence records behind map-moving claims in the named sources: each claim must carry its evidence block; a re-readable substrate is re-read and compared, an unreadable one leaves it unresolved. No claims: unverified, never a vacuous pass. Reads only.",
            handler="gameright.core.statusverify:verify_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused for the sources when --claims names them directly; file substrates still resolve against it.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its claims: list wins over the top-level one. Unused when --claims names the sources directly.",
                ),
                Arg(
                    "claims",
                    many=True,
                    help="A claims source to verify, named directly (a receipts batch, the checkpoint, any file carrying claims); repeatable. Overrides the configured claims: list, and the config is not loaded at all.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="pr-verify",
            group="status",
            help="A PR's merge verdict: the canonical check-runs read (--check-runs) judged by the fixed rules — settled runs only, failures dominating, an empty read is no state — with the PR read (--pr-read), a merged one making the landing verdict. With --serve URL, the serve's composition instead (no GitHub API spent, issue #1698). With no door named, the door derives from the surface's chain enrollment (issue #1812): the chain's composition where a standing serve answers, else the file form's over the handed reads; the outcome in the fields as enrollment. On a red verdict, each failing judged check prints its conclusion and the source's fail reason, or a reason-unavailable line where it has none (issue #1842); other verdicts print none. Reads only.",
            handler="gameright.core.statusprverify:pr_verify",
            args=(
                Arg(
                    "check-runs",
                    help="A file holding the check-runs read (JSON, the get_check_runs shape: a check_runs list; the connector's envelope is unwrapped one level).",
                ),
                Arg(
                    "pr-read",
                    help="A file holding the pull-request read (JSON, the pull_request_read shape) whose state, merge instant and mergeable_state the verdict judges from; without it mergeability stands unread and nothing certifies.",
                ),
                Arg(
                    "issue-read",
                    help="A file holding the closing issue's read (JSON), judged only when the PR read stands merged: the landing's issue half. Without it that half stands unread, named on the verdict.",
                ),
                Arg(
                    "serve",
                    help="The signal serve's URL: ask it for the verdict composed from the journal (issue #1698), instead of handing reads. Names its PR with --repo and --pr. Omit it and the door is derived from the surface's enrollment in the chain (issue #1812) whenever the ask names --repo/--pr or names nothing.",
                ),
                Arg(
                    "repo",
                    help="The repo the serve form names, OWNER/REPO.",
                ),
                Arg(
                    "pr",
                    help="The PR number the serve form names.",
                ),
                Arg(
                    "issue",
                    help="The closing issue number the serve form names, judged only for a landing.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="landing-receipt",
            group="status",
            help="Assemble the standard landing receipt for one PR or a set (issue #1041) from live reads through gh: the PR read, its head's whole check-runs read, one read per issue the PR's record links, and the head branch's standing — composed with pr-verify's own verdict over the same reads, every fact traced to its read and a fact no read settles named unsettled. Judges nothing, writes nothing. Reads only.",
            handler="gameright.core.statusprreceipt:landing_receipt",
            args=(
                Arg(
                    "pr",
                    many=True,
                    help="A PR to receipt: NNN (its repo is --repo's) or OWNER/REPO#NNN; repeatable — a set assembles one receipt per PR in one run.",
                ),
                Arg(
                    "repo",
                    help="The repo (OWNER/REPO) a bare --pr number belongs to. A --pr in OWNER/REPO#NNN form names its own repo and wins.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="record-append",
            group="status",
            help="Append a dated entry to an agent record file and maintain its index (issue #1049): the entry (--title under the calendar date of --at, an ISO 8601 instant) is filed as a block in the file's standing format and its line written or refreshed in the index — a separate file (INDEX.md beside the record by default) or a section of the record itself, the format stated by --config (a TOML file: heading and index_line templates, one index placement), never by code. Append-only and safe to re-run: an entry is its date and title, a standing block is never rewritten, a standing index line is refreshed in place, and a target whose standing form the format cannot match is refused in plain words, its bytes untouched.",
            handler="gameright.core.statusrecord:record_append",
            args=(
                Arg(
                    "file",
                    help="The record file the entry is appended to; created when it does not stand, in a directory that does.",
                ),
                Arg(
                    "title",
                    help="The entry's title: with the --at date, the entry's whole identity — a re-run under the same pair appends nothing.",
                ),
                Arg(
                    "entry",
                    help="The entry's text, filed exactly as handed (taken line-wise, edge blank lines trimmed). Name it once: this or --entry-file.",
                ),
                Arg(
                    "entry-file",
                    help="A file holding the entry's text; the other form of --entry.",
                ),
                Arg(
                    "at",
                    help="The entry's timestamp, an ISO 8601 instant; its calendar date, read in its own offset, dates the entry (default: the current UTC instant).",
                ),
                Arg(
                    "config",
                    help="The record file's format config (TOML): heading and index_line templates naming {date} and {title} (either also {timestamp}), and at most one of index_file / index_heading. No config stands on the stated defaults.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="seat-span",
            group="status",
            help="Record one seat's cycle as phase spans (issue #1480): setup, survey, build, the Prove leg's two halves as separate figures (--prove-cheap the local gates, --prove-heavy-local a heavy suite run locally), CI wait, re-gates and landing, appended to the seat-span store (--store, the seat_spans: path, or seat-spans.d at the root). One record per seat: a seat that already stands refuses, first writing stands.",
            handler="gameright.core.statusseat:seat_span",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused for the store when --store names it directly, and the config is not loaded at all then.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its seat_spans: path wins over the top-level one.",
                ),
                Arg(
                    "store",
                    help="The seat-span store directory, named directly: overrides the configured seat_spans: path and the seat-spans.d default.",
                ),
                Arg(
                    "seat",
                    required=True,
                    help="The seat's own id, as it claimed and emitted under; it names the record's file, so a plain id (letters, digits, '.', '_' or '-').",
                ),
                Arg(
                    "repo",
                    required=True,
                    help="The repo the cycle carried (owner/name).",
                ),
                Arg(
                    "issue",
                    required=True,
                    help="The issue number the cycle carried.",
                ),
                Arg(
                    "size",
                    required=True,
                    choices=("small", "large"),
                    help="The build's size class: small (a form change, a toggle, a label cure — the class the acceptance's median is stated over) or large (an honestly big build).",
                ),
                Arg(
                    "date",
                    help="The landing's date, YYYY-MM-DD (default: today, UTC).",
                ),
                Arg(
                    "contention",
                    help="The pool state the cycle ran under, in the seat's own short words (the seats it shared the machine with, or that it ran alone).",
                ),
                Arg(
                    "setup",
                    type="int",
                    required=True,
                    help="Setup span, whole seconds: the tree, the worktree and the environment, ready to build.",
                ),
                Arg(
                    "survey",
                    type="int",
                    required=True,
                    help="Survey span, whole seconds: Gather and Understand — the reads the build stood on.",
                ),
                Arg(
                    "build",
                    type="int",
                    required=True,
                    help="Build span, whole seconds: Implement — the writing.",
                ),
                Arg(
                    "prove-cheap",
                    type="int",
                    required=True,
                    help="The Prove leg's cheap half, whole seconds: the local gates in the seat's own tree.",
                ),
                Arg(
                    "prove-heavy-local",
                    type="int",
                    required=True,
                    help="The Prove leg's heavy half run locally, whole seconds: a suite-scale run on this machine instead of the board — stated apart from the cheap half, never folded into it.",
                ),
                Arg(
                    "ci-wait",
                    type="int",
                    required=True,
                    help="CI wait, whole seconds: the heavy half on the board, PR open to settled.",
                ),
                Arg(
                    "regates",
                    type="int",
                    required=True,
                    help="How many times the seat re-gated against a moved main.",
                ),
                Arg(
                    "landing",
                    type="int",
                    required=True,
                    help="Landing span, whole seconds: the landing act itself — merge, release, receipt, pickup.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="seat-table",
            group="status",
            help="Render the seat-span store as the phase table (issue #1480): one row per recorded seat with its spans, and the medians under it — the whole store's, and the small builds' own against the acceptance's 30 minutes. A record the table cannot parse fails the read and names its file. Reads only.",
            handler="gameright.core.statusseattable:seat_table",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused for the store when --store names it directly, and the config is not loaded at all then.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its seat_spans: path wins over the top-level one.",
                ),
                Arg(
                    "store",
                    help="The seat-span store directory to render, named directly: overrides the configured seat_spans: path and the seat-spans.d default.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="pr-sweep",
            group="status",
            help="Sweep a repo's open PRs for the ones that cannot verify themselves: a non-draft head at zero judged runs past grace, or a head message carrying a CI-suppression directive, earns a block comment and the block label; a stalled conflicted or unverifiable head is named cure-ready; blocks lift on a settled-green head. Settings: .github/pr-sweep.yml; acts through the GitHub API (GITHUB_TOKEN).",
            handler="gameright.core.statusprsweep:pr_sweep",
            args=(
                Arg(
                    "repo",
                    help="The repo to sweep, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).",
                ),
                Arg(
                    "root",
                    help="The tree the sweep's settings stand in: .github/pr-sweep.yml under it (default: the working directory's tree). A tree without the file sweeps under the default settings.",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Print what the sweep would do and change nothing: no comments, no labels.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="mechanism-check",
            group="status",
            help="Gate the driver checkpoint's next steps on live mechanisms (R6): every mechanism a step names is resolved against its substrate. A mechanism-less step is a defect; a spent or absent reference is named; an unverifiable mechanism is unverified, never standing. Reads only.",
            handler="gameright.core.statusmechanism:mechanism_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml and the checkpoint it names (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool, its checkpoint path, and its mechanism substrates. An unconfigured name watches the default pool.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Watch this repo (owner/name) instead of the configured pool; repeatable.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="claims-check",
            group="status",
            help="Read the claims ledger across the watched repos: every §3 claim parsed in the §3 grammar, its liveness computed over 2 hours. A lapsed claim is flagged, never a failure; a malformed claim is named with its defect. Reads only.",
            handler="gameright.core.statusclaims:claims_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool. An unconfigured name watches the default pool.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Watch this repo (owner/name) instead of the configured pool; repeatable.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="claim",
            group="status",
            help="The §3 claims protocol's acting half, on one issue (--repo owner/name, --issue N, --agent NAME): post the /claim grammar block and apply the board's claimed label in the same act. Another agent's live claim refuses, naming the holder; an off board (claims_mode) refuses, naming the mode. --release posts the /release block instead. Writes to the board.",
            handler="gameright.core.statusclaim:claim",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml, whose claims_mode for the target repo the act reads (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its claims_mode layering decides the target repo's mode.",
                ),
                Arg(
                    "repo",
                    help="The board the act lands on (owner/name). Required: an act's target is never guessed from the configured pool.",
                ),
                Arg(
                    "issue",
                    type="int",
                    help="The issue number the act lands on.",
                ),
                Arg(
                    "agent",
                    help="The claiming (or releasing) agent's name, written into the grammar's Agent: line. Required: the tool does not invent an identity.",
                ),
                Arg(
                    "batch",
                    help="The work's batch name, for a row-keyed claim ('<slug> — batch: <batch>'). The row itself is derived from the issue's derivation record, never typed; the door form carries no batch.",
                ),
                Arg(
                    "note",
                    help="Prose appended after the grammar block, as the board's real claims carry.",
                ),
                Arg(
                    "release",
                    kind="flag",
                    help="Perform the release act instead: post the /release block ending the named agent's hold, and reconcile the claimed label on the verification re-read.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="claims-sweep",
            group="status",
            help="Sweep a repo's claim-carrying issues once, judging each through the claims ledger: the claimed label reconciled to the live claims, a lapsed claim's pool return named on its issue, a collision named with both claimants and lifted when it clears. Settings: .github/claims-sweep.yml; acts through the GitHub API (GITHUB_TOKEN).",
            handler="gameright.core.statusclaimssweep:claims_sweep",
            args=(
                Arg(
                    "repo",
                    help="The repo to sweep, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).",
                ),
                Arg(
                    "root",
                    help="The tree the sweep's settings and the status config stand in: .github/claims-sweep.yml and design/status.yaml under it (default: the working directory's tree). A tree without the settings file sweeps under the default settings.",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Print what the sweep would do and change nothing: no comments, no labels.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="claims-event",
            group="status",
            help="Handle one board event (GITHUB_EVENT_PATH / GITHUB_EVENT_NAME): a well-formed /claim or /release block posted, or an issue closed, gets the claims sweep's acts on that issue; anything else is ignored, its reason named. Settings: .github/claims-sweep.yml; acts through the GitHub API (GITHUB_TOKEN).",
            handler="gameright.core.statusclaimssweep:claims_event",
            args=(
                Arg(
                    "repo",
                    help="The repo the event stands on, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).",
                ),
                Arg(
                    "root",
                    help="The tree the sweep's settings and the status config stand in: .github/claims-sweep.yml and design/status.yaml under it (default: the working directory's tree).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="issue-sort",
            group="status",
            help="Sort a repo's open issues once, judging each through the rows check's own read: the row: label cache reconciled to the derivation record, the settings' default desk applied where no desk stands, each act and the suggested row named in a sort comment. Settings: .github/issue-sort.yml; acts through the GitHub API (GITHUB_TOKEN).",
            handler="gameright.core.statusissuesort:issue_sort",
            args=(
                Arg(
                    "repo",
                    help="The repo to sort, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).",
                ),
                Arg(
                    "root",
                    help="The tree the sorter's settings stand in: .github/issue-sort.yml under it (default: the working directory's tree). A tree without the settings file sorts under the empty settings.",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Print what the sorter would do and change nothing: no comments, no labels.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="issue-event",
            group="status",
            help="Handle one board event (GITHUB_EVENT_PATH / GITHUB_EVENT_NAME): an issue opened or edited, or a comment created, gets the sorter's per-issue pass; anything else is ignored, its reason named. Settings: .github/issue-sort.yml; acts through the GitHub API (GITHUB_TOKEN).",
            handler="gameright.core.statusissuesort:issue_event",
            args=(
                Arg(
                    "repo",
                    help="The repo the event stands on, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).",
                ),
                Arg(
                    "root",
                    help="The tree the sorter's settings stand in: .github/issue-sort.yml under it (default: the working directory's tree).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="issue-route",
            group="status",
            help="Route a batch selected on the derived axes (--row, --door, --state, --desk, --needs) to a desk (--to-desk): the membership prints first, and only --execute posts the /route statement and moves the desk: label. Settings: .github/issue-sort.yml; acts through the GitHub API (GITHUB_TOKEN).",
            handler="gameright.core.statusissuesort:issue_route",
            args=(
                Arg(
                    "repo",
                    help="The repo to route on, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).",
                ),
                Arg(
                    "root",
                    help="The tree the sorter's settings stand in: .github/issue-sort.yml under it (default: the working directory's tree).",
                ),
                Arg(
                    "row",
                    help="Select on the derived row (a code-map row slug, e.g. smoke): the derivation record first, the row: cache label second.",
                ),
                Arg(
                    "door",
                    help="Select on a door (design/routes.yaml), by its exception or its systems join.",
                ),
                Arg(
                    "state",
                    help="Select on the derived state (the consolidated vocabulary: blocked, needs-design-decision, awaiting-verdict, waiting-external, claimed, audit, blind, buildable).",
                ),
                Arg(
                    "desk",
                    help="Select on the current desk: label.",
                ),
                Arg(
                    "needs",
                    help="Select on a needs: label (e.g. gpu).",
                ),
                Arg(
                    "to-desk",
                    help="The destination desk the batch is routed to. Required: a route's target is never guessed.",
                ),
                Arg(
                    "execute",
                    kind="flag",
                    help="Perform the route (default: dry run — membership printed, nothing posted).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="closure-sweep",
            group="status",
            help="The close-time sweep for one issue (--repo owner/name, --issue N): open linked issues and PRs, un-ingested sets, un-presented cases, carved-out limits. Non-empty names the close a waiver. Reads only.",
            handler="gameright.core.statusclosure:closure_sweep",
            args=(
                Arg(
                    "repo",
                    help="The board the issue stands on (owner/name). Required: a sweep's target is never guessed from the configured pool.",
                ),
                Arg(
                    "issue",
                    type="int",
                    help="The issue number the sweep answers for.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="decisions-check",
            group="status",
            help="Verify the open-decisions register (--register PATH, or the decisions: path in design/status.yaml, or open-decisions.md): a Decided entry must carry its citation; an Open entry whose subject stands decided is stale. An unread register is unverified, never a pass. Reads only.",
            handler="gameright.core.statusdecisions:decisions_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --register names the register directly.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its decisions: path wins over the top-level one. Unused when --register names the register directly.",
                ),
                Arg(
                    "register",
                    help="The open-decisions register to verify, named directly: overrides the configured decisions: path and the open-decisions.md default, and the config is not loaded at all.",
                ),
                Arg(
                    "issue",
                    many=True,
                    help="Answer for one proposed decision card instead of verifying the whole register: the issue it names, as owner/repo#N; repeatable, one verdict per card.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="gauges-check",
            group="status",
            help="Cross-check the watched repos' roadmap gauges: each repo's committed roadmap-badge.json against the packet's recomputed figures — a divergence is named with both figures, failing the run; an unreadable badge leaves the gauge UNMEASURED. Reads only.",
            handler="gameright.core.statusgauges:gauges_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool and read source. An unconfigured name watches the default pool.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Watch this repo (owner/name) instead of the configured pool; repeatable.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="lag-check",
            group="status",
            help="Read the lag stamps on the surfaces named with --surface PATH (repeatable): each carries a stamp line naming its last reconciliation, its basis, and its bound; the run names each surface fresh, stale, unstamped or malformed. Reads only.",
            handler="gameright.core.statusdecisions:lag_check",
            args=(
                Arg(
                    "surface",
                    many=True,
                    help="A hand-kept surface whose lag stamp the run reads; repeatable. A relative path stands on the working directory.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="receipts-check",
            group="status",
            help="Check a receipts batch's coverage against its board: every merge on the named repo(s) in the window (--since to --until, read through gh) must appear in the batch (--batch PATH, or - for stdin) in the checkable form. An unread board leaves the run unverified, never complete. Reads only.",
            handler="gameright.core.statusreceipts:receipts_check",
            args=(
                Arg(
                    "repo",
                    many=True,
                    help="The board whose merges the batch must cover (owner/name); repeatable.",
                ),
                Arg(
                    "batch",
                    help="The receipts batch to check: a file path, or - to read the batch from stdin.",
                ),
                Arg(
                    "since",
                    help="The window's opening instant (ISO; a merge at exactly this instant is in the window). A desk's receipts cron passes its last successful send.",
                ),
                Arg(
                    "until",
                    help="The window's closing instant (ISO, inclusive; default: the run's instant).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="receipts-draft",
            group="status",
            help="Draft the receipts batch's skeleton for the window (--window to --until) from the named board(s): one block per landing (PR, merge sha, issue, branch standing, the final head's check counts), outcome lines left as slots. Reads only.",
            handler="gameright.core.statusreceiptsdraft:receipts_draft",
            args=(
                Arg(
                    "repo",
                    many=True,
                    help="The board whose window the draft answers for (owner/name); repeatable.",
                ),
                Arg(
                    "window",
                    help="The window's opening instant (ISO; a landing at exactly this instant is in the window). A desk's receipts cron passes its last successful send.",
                ),
                Arg(
                    "until",
                    help="The window's closing instant (ISO, inclusive; default: the run's instant).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="gates-check",
            group="status",
            help="Verify the Author's approval-gates registry: the registry (--registry, the gates: path, or gates.md) read fresh. Every entry must carry its held work, its gate and a state; a RELEASED gate must cite its releasing event. An unread registry is unverified. Reads only.",
            handler="gameright.core.statusgates:gates_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --registry names the registry directly.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its gates: path wins over the top-level one. Unused when --registry names the registry directly.",
                ),
                Arg(
                    "registry",
                    help="The approval-gates registry to verify, named directly: overrides the configured gates: path and the gates.md default, and the config is not loaded at all.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="gate-check",
            group="status",
            help="The dispatch-time consultation of the approval-gates registry (issue #1043): read the registry (--registry, the gates: path, or gates.md) fresh and judge one act, stated in stated scope terms (--term, repeatable; --act names it for the record), against it. A standing gate whose Scope field's terms meet the act's blocks, named with its release condition; a gate whose coverage the terms cannot settle stands in the residue, named for a person's call (INFO, state=residue — neither blocked nor cleared); a released gate over the act's ground is named as a fact. An act stating no terms is refused, and an unread registry is unverified, never a clearance. The check releases nothing, edits nothing, and dispatches nothing. Reads only.",
            handler="gameright.core.statusgatecheck:gate_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --registry names the registry directly.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its gates: path wins over the top-level one. Unused when --registry names the registry directly.",
                ),
                Arg(
                    "registry",
                    help="The approval-gates registry to consult, named directly: overrides the configured gates: path and the gates.md default, and the config is not loaded at all.",
                ),
                Arg(
                    "act",
                    help="The act about to be dispatched, named in one line for the record (its scope is stated by --term; this line states nothing).",
                ),
                Arg(
                    "term",
                    many=True,
                    help="One stated scope term of the act (repeatable): matched exactly — case-folded, whitespace squeezed — against each gate's Scope field terms. At least one term is required; an act stating no terms cannot be checked.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="figures-check",
            group="status",
            help="Verify a filing's claimed counts against the record files they claim about: the counts the sources (--source PATH, repeatable) actually contain — a registry's entries and totals, a table's rows and column sums, a verdict line's labelled count — each with its file and line, the claimed figures (--claims PATH) beside them, disagreements flagged. An unread or figureless source is unverified. Reads only.",
            handler="gameright.core.statusfigures:figures_check",
            args=(
                Arg(
                    "source",
                    many=True,
                    help="A source record file whose figures the run extracts: a JSON registry or a markdown record (tables, verdict lines); repeatable.",
                ),
                Arg(
                    "claims",
                    help="The filing's claimed figures, one per line as '<name> = <figure>' (or '<file> :: <name> = <figure>' naming the figure in one source): each is printed beside the extracted figure it names, and disagreements are flagged. Without it, the run prints the extracted figures alone.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="source-check",
            group="status",
            help="Verify a decision document's checkable factual claims against their live sources: the claims (--claims PATH), one per line in their stated forms — a PyPI package's existence and version (and the family under its stem), a domain's registration state read by RDAP, a GitHub handle's existence, a count re-run under the method the claim itself states, a quotation read at its source — each reported verified, refuted (with the deciding read), or unverifiable (with its reason). Reads only.",
            handler="gameright.core.statussource:source_check",
            args=(
                Arg(
                    "claims",
                    help="The document's checkable claims, one per line in their stated forms ('pypi: package = <name>, version = <v>', 'domain: name = <domain>, state = registered', 'count: value = <n>, roots = <path> ...', 'quote: source = <path>, text = <span>', and the rest of the classes docs/status.md states). A line in no stated form is a malformed claim, named with its line.",
                ),
                Arg(
                    "document",
                    help="The decision document the claims were drawn from: named in the run's provenance, not itself read for claims.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="scripture-check",
            group="status",
            help="Verify the ruling records' quoted spans against their cited sources: a span the source does not carry, a span standing in a longer sentence, or a record with no cited span. An unread surface is unverified, never a pass. Reads only.",
            handler="gameright.core.statusscripture:scripture_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --surface names the surfaces directly.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its gates: and decisions: paths win over the top-level ones. Unused when --surface names the surfaces directly.",
                ),
                Arg(
                    "surface",
                    many=True,
                    help="A ruling-record surface to verify, named directly: repeatable, and the config is not loaded at all. Without it, the surfaces are the gates registry, the decisions register, and MEMORY.md at the home directory.",
                ),
                Arg(
                    "sources",
                    many=True,
                    help="A directory cited sources resolve against, after the citing surface's own directory and before the home directory; repeatable.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="signal",
            group="status",
            help="The go-signal for gated work, or its refusal: every gate naming the work (--work) must stand RELEASED with its releasing event cited, or carry a cited Override — a WAITING or PARKED gate refuses, as does a defective registry. Reads only.",
            handler="gameright.core.statussignal:signal",
            args=(
                Arg(
                    "kind",
                    help="The signal's kind: settled-build, release, shoot, send, or publish — the go-signals the registry's header names.",
                ),
                Arg(
                    "work",
                    help="The work the signal releases, named as the registry's entries name it: matched against every gate's title and held work.",
                ),
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --registry names the registry directly.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its gates: path and signal: mode win over the top-level ones. Unused when --registry names the registry directly.",
                ),
                Arg(
                    "registry",
                    help="The approval-gates registry to consult, named directly: overrides the configured gates: path and the gates.md default, and the config is not loaded at all.",
                ),
                Arg(
                    "mode",
                    help="The gate's mode for this run: shadow (advise, pass either way) or binding (the printed text is the signal; a refusal fails). Wins over the configured signal: mode; undeclared everywhere, the run is shadow.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="rows-check",
            group="status",
            help="Compare every open issue's row: label with its derivation record's row, on every watched board, naming each mismatch — disagreement, record without label, label without record, second label, undeclared row. An unread board is unverified, never clean. Reads only.",
            handler="gameright.core.statusrows:rows_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool. An unconfigured name watches the default pool.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Watch this repo (owner/name) instead of the configured pool; repeatable.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="landing-check",
            group="status",
            help="Run the tree's checks before a PR opens: PASS, or MISS with the fix verbatim. The set is the tree's declaration (--config, the landing: path, or design/landing.yaml); what cannot run is named unrunnable, never skipped. --issue adds the roadmap-coverage warning.",
            handler="gameright.core.statuslanding:landing_check",
            args=(
                Arg(
                    "root",
                    help="The tree the declared checks run in: holds design/status.yaml (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its landing: path wins over the top-level one. Unused when --config names the declaration directly.",
                ),
                Arg(
                    "config",
                    help="The landing declaration to run, named directly: overrides the configured landing: path and the design/landing.yaml default, and the status config is not loaded at all.",
                ),
                Arg(
                    "issue",
                    type="int",
                    help="The issue this build lands: the gate also reads the tree's roadmap (design/roadmap.yaml) for the issue's coverage and prints a warning — never a miss — when no roadmap item cites it, or when the citing item's stored status is planned over a build that exists. Without it, no issue read runs and the verdict is unchanged.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="orient",
            group="status",
            help="Serve the tree's orientation bundle — version, landing checks, prove rules, rulings — each from its declared source. An undeclared source is a named absence, an unreadable one fails the run, a tree declaring none refused. --json prints it. Reads only.",
            handler="gameright.core.statusorient:orient",
            args=(
                Arg(
                    "root",
                    help="The tree to orient by (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its landing: path wins over the top-level one. Unused when --config names the declaration directly.",
                ),
                Arg(
                    "config",
                    help="The landing declaration to read, named directly: overrides the configured landing: path and the design/landing.yaml default, and the status config is not loaded at all.",
                ),
                Arg(
                    "path",
                    many=True,
                    help="A file the work touches, tree-relative: the rulings section serves the standing rulings governing the named paths and surfaces, ranked most specific first. Repeatable. With neither --path nor --surface, it serves the whole tree's governing set.",
                ),
                Arg(
                    "surface",
                    many=True,
                    help="A surface the work touches, as the rulings record states it: issue:<n>, command:<words> or skill:<name>. Repeatable; joins --path in scoping the rulings section.",
                ),
                Arg(
                    "json",
                    kind="flag",
                    help="Print the bundle as JSON instead of the prose rendering — the machine form a packet assembly embeds.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="friction-scrape",
            group="status",
            help="The friction scrape's ledger: name the pool entries no scrape has dispositioned (--pool against --state's consumed set), or record dispositions (--record, --run); consumption hides an entry from the other path. The append hook fires on the --fired set. Writes only on the acts.",
            handler="gameright.core.statusfrictionact:friction_scrape",
            args=(
                Arg(
                    "pool",
                    required=True,
                    help="The friction pool: the house file the desks append entries to, read fresh.",
                ),
                Arg(
                    "state",
                    required=True,
                    help="The consumed-set state file: the headings of entries a scrape has dispositioned, in its run sections. Absent means nothing consumed yet; the consume act creates it.",
                ),
                Arg(
                    "fired",
                    help="The append hook's fired-set file (a JSON list of headings): the read names the fire set — pending entries not yet in it — beside the pending set.",
                ),
                Arg(
                    "record-fired",
                    kind="flag",
                    help="Record this run's fire set into the fired-set file. The hook's real runs pass it; a dry run never does, so a dry run consumes no detection.",
                ),
                Arg(
                    "record",
                    many=True,
                    help="A disposition to record in the consumed set: HEADING — NOTE, the heading verbatim from the pool. Repeatable. With --run, the run is the consume act and no pending read prints.",
                ),
                Arg(
                    "run",
                    help="The consume act's run label: the state file's new section heading (e.g. \"2026-12-15 scrape (append trigger)\"). Required with --record.",
                ),
            ),
        )
    )
    register_about(registry, "flow")
    registry.register(
        Command(
            name="check",
            group="flow",
            help="Read the tree's declared GUIP pipeline (design/flow.yaml, or --config PATH) and judge its coherence before anything runs: PASS with the assembled plan — each step's owner, kind, language, and every need beside its source, skipped steps named as recorded absences — or a plain-words refusal naming every defect. No declaration is unverified, never a pass. An experiment descriptor (--experiment PATH) may select step-language variants over the declaration without editing it. The check runs no step and writes nothing.",
            handler="gameright.core.flowcheck:flow_check",
            args=(
                Arg(
                    "root",
                    help="The tree whose pipeline is declared (default: the project tree the working directory is in).",
                ),
                Arg(
                    "config",
                    help="The flow declaration to read, named directly: overrides the design/flow.yaml default.",
                ),
                Arg(
                    "experiment",
                    help="An experiment descriptor to read with the declaration: a file naming variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The read names every selection it applied.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="steps",
            group="flow",
            help="Render the tree's declared GUIP pipeline (design/flow.yaml, or --config PATH) as the pipeline view: every step in declaration order with its owner, kind, language, needs with their sources, and produces — skipped steps shown as skipped. The same coherence read as flow check; a defective declaration renders its defects instead. An experiment descriptor (--experiment PATH) may select step-language variants over the declaration without editing it.",
            handler="gameright.core.flowcheck:flow_steps",
            args=(
                Arg(
                    "root",
                    help="The tree whose pipeline is declared (default: the project tree the working directory is in).",
                ),
                Arg(
                    "config",
                    help="The flow declaration to read, named directly: overrides the design/flow.yaml default.",
                ),
                Arg(
                    "experiment",
                    help="An experiment descriptor to read with the declaration: a file naming variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The read names every selection it applied.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="gather",
            group="flow",
            help="Run the declared pipeline's gather step once, under its selected arm, and write the run record (flow-runs/<run-id>/): the assembly arm derives its targets from the task and assembles the packet deterministically; the agent arm assigns the step's language and completes when the session's packet is deposited (--packet FILE) at the contracted path. A disabled gather is recorded as skipped; an arm that cannot complete records a failed step — never a fabricated packet. Local only: it executes a step and writes the record, and MCP refuses it.",
            handler="gameright.core.flowrun:flow_gather",
            args=(
                Arg(
                    "root",
                    help="The tree whose pipeline is declared (default: the project tree the working directory is in).",
                ),
                Arg(
                    "config",
                    help="The flow declaration to read, named directly: overrides the design/flow.yaml default.",
                ),
                Arg(
                    "experiment",
                    help="An experiment descriptor to read with the declaration: variants: {step: variant} and arms: {gather: assembly|agent}, selecting the step's language variant and the gather arm over the declaration's own — the benchmark arm's data form. The run names every selection it applied.",
                ),
                Arg(
                    "task",
                    help="The task the run exists for — the run's seed, in words: the gather derives its targets from it. A continuing run (--run) may omit it: the record carries its task.",
                ),
                Arg(
                    "task-file",
                    help="A file holding the task text, read instead of --task.",
                ),
                Arg(
                    "run",
                    help="The run's id: the run stands under flow-runs/<id>/ — continue that run (an awaiting agent gather is completed by naming its run with --packet), or start a new run under the id. Default: a fresh id from the instant.",
                ),
                Arg(
                    "packet",
                    help="Agent arm only: the packet file the agent session produced, deposited as the run's packet artefact and validated against the step's contract (present at the contracted path, non-empty).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="understand",
            group="flow",
            help="Run the declared pipeline's understand step once and write the run record (flow-runs/<run-id>/): the step is an agent step — the first invocation records the assignment (the task, the step's language text, its resolved inputs: the gather's packet standing in the record, or the recorded absence with gather off) with the step awaiting; the completing invocation deposits the session's approach (--approach FILE) at the contracted path, validated against the contract (present, non-empty) and sealed into the record. An input that does not stand refuses in plain words; a disabled understand is recorded as skipped. Local only: it executes a step and writes the record, and MCP refuses it.",
            handler="gameright.core.flowsteps:flow_understand",
            args=(
                Arg(
                    "root",
                    help="The tree whose pipeline is declared (default: the project tree the working directory is in).",
                ),
                Arg(
                    "config",
                    help="The flow declaration to read, named directly: overrides the design/flow.yaml default.",
                ),
                Arg(
                    "experiment",
                    help="An experiment descriptor to read with the declaration: variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The run names every selection it applied.",
                ),
                Arg(
                    "task",
                    help="The task the run exists for — the run's seed, in words. A continuing run (--run) may omit it: the record carries its task.",
                ),
                Arg(
                    "task-file",
                    help="A file holding the task text, read instead of --task.",
                ),
                Arg(
                    "run",
                    help="The run's id: the run stands under flow-runs/<id>/ — continue that run (an awaiting understand is completed by naming its run with --approach), or start a new run under the id. Default: a fresh id from the instant.",
                ),
                Arg(
                    "approach",
                    help="The approach file the agent session produced, deposited as the run's approach artefact and validated against the step's contract (present at the contracted path, non-empty).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="implement",
            group="flow",
            help="Run the declared pipeline's implement step once and write the run record (flow-runs/<run-id>/): the step is an agent step — the first invocation records the assignment (the task, the step's language text, its resolved inputs: the understand's approach standing in the record, or — with understand off — the recorded absence, with the task and the packet as the whole brief) with the step awaiting; the completing invocation deposits the session's diff (--diff FILE) at the contracted path, validated against the contract (present, non-empty) and sealed into the record. An input that does not stand refuses in plain words; a disabled implement is recorded as skipped. One exception to the terminal-state rule: when the run's prove step stands done with a FAIL verdict over a diff that stood, this command opens the run's one corrective edit — the implement step's re-entry as attempt 2 under the same run, the failed verdicts among its inputs, the correction its own act in the record; a second failure is terminal. Local only: it executes a step and writes the record, and MCP refuses it.",
            handler="gameright.core.flowsteps:flow_implement",
            args=(
                Arg(
                    "root",
                    help="The tree whose pipeline is declared (default: the project tree the working directory is in).",
                ),
                Arg(
                    "config",
                    help="The flow declaration to read, named directly: overrides the design/flow.yaml default.",
                ),
                Arg(
                    "experiment",
                    help="An experiment descriptor to read with the declaration: variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The run names every selection it applied.",
                ),
                Arg(
                    "task",
                    help="The task the run exists for — the run's seed, in words. A continuing run (--run) may omit it: the record carries its task.",
                ),
                Arg(
                    "task-file",
                    help="A file holding the task text, read instead of --task.",
                ),
                Arg(
                    "run",
                    help="The run's id: the run stands under flow-runs/<id>/ — continue that run (an awaiting implement is completed by naming its run with --diff), or start a new run under the id. Default: a fresh id from the instant.",
                ),
                Arg(
                    "diff",
                    help="The diff file the agent session produced, deposited as the run's diff artefact and validated against the step's contract (present at the contracted path, non-empty).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="prove",
            group="flow",
            help="Run the declared pipeline's prove step once and write the run record (flow-runs/<run-id>/): the step is a harness step binding directly to the prove-cases machinery — selection by the change read out of the run's diff artefact (a baseline capture over every live case when the diff stands as a recorded absence), the selected cases run through the shipped runner, and the verdicts artefact (verdicts.md) is read back from the tree's verdict ledger with the coverage read's four zeros, sealed into the record with the outcome (PASS, FAIL with its failure classes, or UNPROVED). The interim prove-umbrella binding runs the prove umbrella over the working tree. Verdicts the runner cannot record record a failed step instead; a disabled prove is recorded as skipped and the run ends unproved. After a corrective re-entry (the implement step's attempt 2, opened by a FAIL verdict), this command runs the rerun as prove attempt 2 over the corrected diff, its verdicts at verdicts.2.md; a second FAIL is terminal for the run. Local only: it executes a step and writes the record, and MCP refuses it.",
            handler="gameright.core.flowprove:flow_prove",
            args=(
                Arg(
                    "root",
                    help="The tree whose pipeline is declared (default: the project tree the working directory is in).",
                ),
                Arg(
                    "config",
                    help="The flow declaration to read, named directly: overrides the design/flow.yaml default.",
                ),
                Arg(
                    "experiment",
                    help="An experiment descriptor to read with the declaration: variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The run names every selection it applied.",
                ),
                Arg(
                    "task",
                    help="The task the run exists for — the run's seed, in words. A continuing run (--run) may omit it: the record carries its task.",
                ),
                Arg(
                    "task-file",
                    help="A file holding the task text, read instead of --task.",
                ),
                Arg(
                    "run",
                    help="The run's id: the run stands under flow-runs/<id>/ — continue that run (its gather, understand and implement steps stand in its record), or start a new run under the id. Default: a fresh id from the instant.",
                ),
                Arg(
                    "timeout",
                    type="int",
                    default=120,
                    help="Seconds allowed per prove case (default 120).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="review",
            group="flow",
            help="Seat the review of a run's built diff under the opposite-route rule (issue #746): the reviewer is chosen from the profiles the tree declares under boot.profiles in design/routes.yaml by route distance from the builder (--builder, a declared profile) — the farthest seat wins, the seat and its reason are stated on the run's record, and a roster naming no profile but the builder seats the builder under the named same-engine disposition, never a silent fallback. The review runs under the assignment-and-deposit contract the steps run under: the first invocation seats the reviewer and records the assignment (the verdict at flow-runs/<id>/review.md); the completing invocation (--verdict FILE) deposits the review, read under the verdict grammar — APPROVE on the first line, or a patch. Writes the run record.",
            handler="gameright.core.flowreview:flow_review",
            args=(
                Arg(
                    "root",
                    help="The tree whose run is reviewed (default: the project tree the working directory is in).",
                ),
                Arg(
                    "task",
                    help="The task the run exists for. Optional: a named task must match the run's recorded task, or the review is refused — a run is one task's run.",
                ),
                Arg(
                    "task-file",
                    help="A file holding the task text, read instead of --task.",
                ),
                Arg(
                    "run",
                    help="The run's id (required): the run stands under flow-runs/<id>/, its implement step's sealed diff the review's input. A review never starts a run.",
                ),
                Arg(
                    "builder",
                    help="The declared profile that built the run's diff: the seat is chosen against its declared route. Seating names it; a completing invocation may omit it when the seat already stands.",
                ),
                Arg(
                    "verdict",
                    help="The review file the reviewer session produced: deposited at the contracted path (flow-runs/<id>/review.md) and read under the verdict grammar — APPROVE on the first line, or a patch.",
                ),
            ),
        )
    )
    register_about(registry, "watch")
    registry.register(
        Command(
            name="register",
            group="watch",
            help="Register a PR with the PR watcher: repo (--repo OWNER/REPO), PR number (--pr) and the event's destination (--destination — the desk, chat or queue that will act on the settled event); --branch records the PR's head branch, the fallback the watcher resolves a delivery by when its payload names no PR. Registration is part of the flow: an agent that opens or takes up a PR registers its watch, and the settled event — green, or red naming the failing runs — goes to the destination exactly once per settled transition. Writes the watch state (--state, or $GAMERIGHT_WATCH_STATE, or the default under the user's state directory).",
            handler="gameright.core.watch:register",
            args=(
                Arg("repo", help="The repo, as OWNER/REPO."),
                Arg("pr", type="int", help="The PR number to watch."),
                Arg("destination", help="Where the settled event goes: the owning desk, chat or queue, named as the destination's consumer names it."),
                Arg("branch", help="The PR's head branch: the fallback resolution when a delivery's payload names no PR."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
            ),
        )
    )
    registry.register(
        Command(
            name="unregister",
            group="watch",
            help="Remove a PR's registration from the PR watcher (--repo, --pr): no further events fire for it. A PR that was never registered refuses in plain words. Writes the watch state (--state).",
            handler="gameright.core.watch:unregister",
            args=(
                Arg("repo", help="The repo, as OWNER/REPO."),
                Arg("pr", type="int", help="The PR number to stop watching."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
            ),
        )
    )
    registry.register(
        Command(
            name="list",
            group="watch",
            help="List the PR watcher's standing registrations and how many settled transitions stand fired on record, read from the watch state (--state). Reads only.",
            handler="gameright.core.watch:registrations",
            args=(
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
            ),
        )
    )
    registry.register(
        Command(
            name="verdict",
            group="watch",
            help="Replay one recorded webhook payload (--payload FILE, --event check_run|check_suite) at the watcher's verdict core over a throwaway state seeded from --repo/--pr, and print what it settles: held, or the event record it fires. The debugging door the fixture tests use; a single delivery rarely carries a whole settled state, so replay a sequence to see the fire. With --signature (the delivery's X-Hub-Signature-256 value), the payload's raw bytes are verified against $GAMERIGHT_WATCH_SECRET first. Writes nothing.",
            handler="gameright.core.watchserve:verdict",
            args=(
                Arg("payload", help="A file holding one recorded webhook payload (JSON)."),
                Arg("event", help="The delivery's event type: check_run or check_suite."),
                Arg("repo", help="The repo to seed the throwaway registration with, as OWNER/REPO."),
                Arg("pr", type="int", help="The PR number to seed the throwaway registration with."),
                Arg("destination", help="The seeded registration's destination (default: 'verdict')."),
                Arg("signature", help="The delivery's X-Hub-Signature-256 header value; when given, the payload is verified against $GAMERIGHT_WATCH_SECRET before it is judged."),
            ),
        )
    )
    registry.register(
        Command(
            name="reconcile",
            group="watch",
            help="The watcher's fallback: judge one saved check-runs read (--check-runs FILE, the canonical get_check_runs output) for one registered PR (--repo, --pr) through the same verdict core the webhook path uses, and append any settled event to the sink (--sink). For a missed delivery or a down endpoint, on the desk's own slow cadence — no part of the watcher polls. With --pr-read FILE (a saved pull-request read for the same PR), the read's mergeable state rides the event record beside the verdict, and a settled-green PR standing conflicting fires its own named transition — 'green, unmergeable: main moved' — the reconciler's trigger (watch reconcile-act), with the remedy on the event. With --base-fact FILE (a saved base fact for the same PR: {head_sha, base_head, merge_base}, the host's compare read in the watcher's own shape), a settled red whose only failing check is the generated-surfaces job fires its own named transition — 'red, generated stale: main moved' — when the fact shows the base moved under the head, the same trigger in its generated form. The PR read's mergeable state also completes the waiting-conflicted condition for its head: a conflicting PR whose checks have not settled fires its own named transition — 'waiting, conflicted: main moved' — the same trigger in its waiting form, judged whether the read settles or not. A read that settles nothing new (unsettled, or its verdict already fired) fires nothing and says so. Writes the watch state (--state) and the sink.",
            handler="gameright.core.watch:reconcile",
            args=(
                Arg("repo", help="The repo, as OWNER/REPO."),
                Arg("pr", type="int", help="The registered PR the read belongs to."),
                Arg("check-runs", help="A file holding the check-runs read (JSON, the get_check_runs shape: a check_runs list)."),
                Arg("pr-read", help="A file holding the pull-request read (JSON, the pull_request_read shape) whose mergeable_state judges the event's mergeable field; without it the field stands unknown."),
                Arg("base-fact", help="A file holding the base fact (JSON: {head_sha, base_head, merge_base} — the head's standing sha, the base branch's standing head, and the head's merge-base with the base, from the host's compare read); without it the generated-stale condition cannot complete."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
                Arg("sink", help="The event sink file to append settled events to (JSON lines)."),
            ),
        )
    )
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
        )
    )
    registry.register(
        Command(
            name="queue",
            group="watch",
            help="The landing queue (issue #745): state the order the repo's registered PRs land in, from saved reads — one check-runs read per PR in --reads DIR (named pr-<N>-check-runs.json, an optional saved PR read beside it as pr-<N>-read.json, the Actions form's names) and the base branch's own check-runs read at --main-read FILE. Ready landings (settled green, mergeable clean) are taken one at a time in registration order: exactly one is named next, and every standing behind it is provisional, re-read after that landing lands, because a landing moves the base the later standings were earned against. A PR that is not ready is named with its standing and its remedy and blocks nothing. A red is attributed before it is taxed: a failing run that also fails on the base branch's settled head is red on main too, and is carried to the repo's one standing residuals item in the watch state instead of being taxed to the PR that met it; a carried run clears from the item when a later settled read of the base branch no longer fails it — the fix landed forward. The reads are judged through the same verdict core as the reconciler, so the settled events they fire are the watcher's own. The queue merges and pushes nothing: it states the order and the attribution. Writes the watch state (--state) and the sink (--sink).",
            handler="gameright.core.watchqueue:queue",
            args=(
                Arg("repo", help="The repo whose landing queue to state, as OWNER/REPO."),
                Arg("reads", help="A directory holding one saved check-runs read per registered PR (pr-<N>-check-runs.json) and, where the desk saved one, its PR read (pr-<N>-read.json). A PR with no read in the directory stands unknown, named as such."),
                Arg("main-read", help="A file holding the base branch's check-runs read (the get_check_runs shape) at its current head: its settled standing attributes the PRs' reds and folds into the residuals item. Without it, the last settled main standing on record is used and named as such."),
                Arg("destination", help="Where the residuals transitions go (default: the earliest registered destination for the repo)."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
                Arg("sink", help="The event sink file to append settled events to (JSON lines)."),
            ),
        )
    )
    registry.register(
        Command(
            name="serve",
            group="watch",
            help="Run the PR watcher's webhook endpoint until stopped: a stdlib HTTP service (--host, --port) that verifies each delivery's signature against the watch secret ($GAMERIGHT_WATCH_SECRET, or --secret-file outside the repo — never the state file, never printed, and the service refuses to start without one), folds check_run/check_suite payloads into the watch state (--state) — pull_request payloads fold their mergeable fact beside the verdict, and a settled-green PR standing conflicting fires its own named transition, as does a conflicting PR no verdict stands fired for (the waiting-conflicted transition) — and appends each settled transition's event record to the sink (--sink, default watch-events.jsonl beside the state). Expose it through a public HTTPS front door (Tailscale Funnel in the documented setup, docs/watch.md) and point the repo's GitHub webhook at it. Local only: it executes a server and writes state and sink, and MCP refuses it.",
            handler="gameright.core.watchserve:serve",
            args=(
                Arg("host", help="Interface to bind (default: 127.0.0.1 — the front door is the public face)."),
                Arg("port", type="int", default=8765, help="Port to listen on (default: 8765)."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
                Arg("sink", help="The event sink file (default: watch-events.jsonl beside the state file)."),
                Arg("secret-file", help="A file holding the webhook secret, read when $GAMERIGHT_WATCH_SECRET is unset. Keep it outside the repo."),
            ),
        )
    )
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
        )
    )
    registry.register(
        Command(
            name="retire-verify",
            group="sweep",
            help="Verify worktrees and working directories for retirement (issue #1047): for each named directory, gather the full evidence set — git state (clean/dirty, branch, HEAD), whether its commits stand in the repo's main (--main, default main), unpushed commits, open PRs on its branch (through gh), live-process references, and consumer references across the config surfaces --consumer-root names — and render a disposition from the fixed table: safe-to-remove, holds-unmerged-work, or disqualified, with the reason. A directory whose state cannot be read is a hold, never a guess. The verifier only verifies: it removes nothing (the actuator is issue #1048). Origin refs are fetched (metadata only) unless --no-fetch; the process table is read from /proc where it stands, or from --process-table (pid<TAB>cwd<TAB>command line rows) — where no table can be read, every directory holds.",
            handler="gameright.core.sweepretire:retire_verify",
            args=(
                Arg("paths", kind="positional", help="The directories to verify, comma-separated."),
                Arg("main", help="The main branch name the merged read judges against (default: main)."),
                Arg("no-fetch", kind="flag", help="Judge against the refs as they stand; fetch nothing."),
                Arg("consumer-root", help="Directories whose files are consumer surfaces, comma-separated: config files naming a candidate's path, or records naming it, count as consumer references against it."),
                Arg("process-table", help="A process table file (pid<TAB>cwd<TAB>command line, one row per process) to judge live-process references from, for platforms with no readable process table."),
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
                Arg("process-table", help="A process table file (pid<TAB>cwd<TAB>command line, one row per process) to judge live-process references from, for platforms with no readable process table."),
                Arg("trash-root", help="The recoverable trash store's root (default: $GAMERIGHT_TRASH_ROOT, else the house trash store)."),
                Arg("expiry-days", type="int", default=30, help="Days an entry stays restorable (default: 30, the house convention). Expiry ends restorability only; it deletes nothing."),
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
        )
    )
    registry.register(
        Command(
            name="read-back",
            group="sweep",
            help="Verify one published surface against the intended text (issue #1044): fetch the surface (--surface FILE or URL — a repo file, a wiki page, a store page) and diff it line by line against the intended text (--intended FILE, the staging copy the edit was made from). The comparison is literal — universal newlines, whitespace significant, a trailing final newline not itself a line. An exact read-back is a PASS; every differing line is reported with its number and both readings, every line standing in one text with no counterpart in the other is named, and the run is a FAIL: a landing is not verified until its surface reads back as intended. A surface that cannot be fetched is named in the report and the run fails unverified. Read-only — nothing is edited or written; an intended text that cannot be read or stands empty is refused in plain words before any fetch.",
            handler="gameright.core.sweepverify:read_back",
            args=(
                Arg("surface", help="The published surface to verify: a file path, or an http(s) URL."),
                Arg("intended", help="The intended text: the staging copy the edit was made from."),
            ),
        )
    )
    registry.register(
        Command(
            name="stale",
            group="sweep",
            help="Sweep named surfaces for retired terms (issue #1044): the retired-terms list (--terms FILE — one term per line, verbatim; blank lines declare nothing and a term listed twice is one term; matching is literal and case-sensitive, the list carrying its variants explicitly, in the pattern corpus's discipline) against every named surface (--surface FILE or URL, repeatable — repo files, wiki pages, fetched public pages). Every standing occurrence is reported with its surface and line; a clean set is a PASS, any standing occurrence a FAIL. A surface that cannot be fetched is named in the report, the rest complete, and the run fails — an unchecked surface stands unverified. An empty terms list, or no surface named, refuses the run in plain words before any fetch. Read-only: the sweep reports, and fixing a surface is the caller's act on the report.",
            handler="gameright.core.sweepverify:stale",
            args=(
                Arg("terms", help="The retired-terms list: one term per line, verbatim."),
                Arg("surface", many=True, help="A surface to sweep: a file path, or an http(s) URL. Repeatable."),
            ),
        )
    )
    registry.register(
        Command(
            name="deps",
            group="prove",
            help="Check this machine against the toolsets' and the tree's deps.toml manifests: every dep they need, found or missing.",
            handler="gameright.core.deps:deps",
            args=(
                Arg(
                    "root",
                    help="Tree whose carried deps.toml is judged with the toolsets' manifests (default: the tree the working directory stands in, found by walking up for the nearest deps.toml).",
                ),
            ),
        )
    )
    register_about(registry, "slice")
    registry.register(
        Command(
            name="open",
            group="slice",
            help="Open a worktree for one door.job and seed its session-plan card from the carried map (design/routes.yaml + design/code-map.md) before any work begins: git worktree add on the slice's branch (slice/<area>, or --branch), the card seeded in the new worktree, the packet written beside it (session-context.md), and both names recorded in the repo's .git/info/exclude — no tracked file edited, no week model, no agent config touched. The address is judged against the map before anything is created; a gather halt standing in the source tree (_logs/gather/halt) refuses the launch, naming its reason. Local only: it creates a worktree and writes files, and MCP refuses it.",
            handler="gameright.core.sliceopen:open_slice",
            args=(
                Arg("area", kind="positional", help="The slice's area label: it names the worktree folder and the branch."),
                Arg("root", help="The source tree to open the worktree from (default: the project tree the working directory is in)."),
                Arg("door", help="Door name from the tree's routes.yaml."),
                Arg("job", help="Job id, door.job, from the tree's routes.yaml."),
                Arg("task", help="Task id stored in the card's identity; its task file (design/tasks/<id>.md) joins the seed's core when it stands."),
                Arg("branch", help="Branch to create for the worktree (default: slice/<area>)."),
                Arg("path", help="Where the worktree stands (default: the sibling folder <tree>-<area>)."),
                Arg("run", help="A flow run id to name in the card's identity; expand then cites that run record's step states as the Latest results' source."),
                Arg("no-decides", kind="flag", help="Seed the card with decides: no — this slice decides nothing, so its Approach needs no weighing. The opt-out stands in the identity, in every packet."),
            ),
        )
    )
    registry.register(
        Command(
            name="start",
            group="slice",
            help="The door card that opens a slice inside a worktree: seed session-plan.md from the carried map when it is missing (the same seed as slice plan); when a card already stands, print the card's standing law (its header block) and its identity and write nothing — the standing card is the session's state, and resuming reads it, it is not re-seeded over.",
            handler="gameright.core.sliceplan:start",
            args=(
                Arg("root", help="Tree to seed the card in (default: the project tree the working directory is in)."),
                Arg("door", help="Door name from the tree's routes.yaml."),
                Arg("job", help="Job id, door.job, from the tree's routes.yaml."),
                Arg("task", help="Task id stored in the card's identity; its task file (design/tasks/<id>.md) joins the seed's core when it stands."),
                Arg("area", help="Area label stored in the card (default: the job, else the door)."),
                Arg("mode", help="Mode label stored in the card's identity."),
                Arg("run", help="A flow run id to name in the card's identity; expand then cites that run record's step states as the Latest results' source."),
                Arg("no-decides", kind="flag", help="Seed the card with decides: no — this slice decides nothing, so its Approach needs no weighing. The opt-out stands in the identity, in every packet."),
                Arg("failed", kind="flag", help="Print actual failed runs from _logs/ as Did not work lines."),
                Arg("handoff", kind="flag", help="Create or validate a survey handoff skeleton and print the owner launch command."),
                Arg("from-task", help="Resume from a saved handoff task ID without repeating the survey."),
                Arg("from-handoff", help="Resume from a saved handoff file path without repeating the survey."),
                Arg("unit-done", kind="flag", help="Advance units:/done: progress in the named task file."),
                Arg("unit", help="Specific unit name to mark done with --unit-done (defaults to next remaining unit)."),
            ),
        )
    )
    registry.register(
        Command(
            name="plan",
            group="slice",
            help="The mechanical seed: write session-plan.md for a named door or door.job from the carried map — identity, the job doc and the door's key files as core, the door doc and the files the job doc names as candidates with their conditions, and the route card. The seed is an index, never a paste. The address is resolved against the map before writing and the written card is read back and judged against it: an undeclared door, a job the door does not carry, a system the code-map does not, or a missing door/job doc refuses the seed, naming each miss. --refresh re-seeds the index and replays the logged adjustments (_logs/gather/delta.jsonl); --clean drops them instead. The kept heads above the marker are never dropped.",
            handler="gameright.core.sliceplan:plan",
            args=(
                Arg("root", help="Tree to seed the card in (default: the project tree the working directory is in)."),
                Arg("door", help="Door name from the tree's routes.yaml."),
                Arg("job", help="Job id, door.job, from the tree's routes.yaml."),
                Arg("task", help="Task id stored in the card's identity; its task file (design/tasks/<id>.md) joins the seed's core when it stands."),
                Arg("area", help="Area label stored in the card (default: the job, else the door)."),
                Arg("mode", help="Mode label stored in the card's identity."),
                Arg("run", help="A flow run id to name in the card's identity; expand then cites that run record's step states as the Latest results' source."),
                Arg("no-decides", kind="flag", help="Seed the card with decides: no — this slice decides nothing, so its Approach needs no weighing. The opt-out stands in the identity, in every packet."),
                Arg("refresh", kind="flag", help="Re-seed the index and replay the logged adjustments. Keeps the sections above the marker."),
                Arg("clean", kind="flag", help="With --refresh: drop the logged adjustments instead of replaying them."),
                Arg("dry-run", kind="flag", help="Render the seed and report its size; write nothing."),
            ),
        )
    )
    registry.register(
        Command(
            name="adjust",
            group="slice",
            help="Change the session-plan context index (below the gathered marker), logging every change in the same step (_logs/gather/delta.jsonl): add-func/add-file/add-doc/add-names, rem, promote, demote, set-condition, batch, report, and approach — the Approach head's only sanctioned writer. An Approach is refused when it is empty, over 4000 characters, or carries a ## heading; and while the card's identity carries decides: yes (the seed's default) an Approach without a --weighing (the far-side costs priced, the presumptions named, what would change the choice) is refused the same way. A candidate needs a condition (--when). Errors print in full, also under --dry-run, and a dry run writes no delta rows.",
            handler="gameright.core.sliceadjust:adjust",
            args=(
                Arg("op", kind="positional", many=True, help="The op, then its arguments: add-func|add-file|add-doc|add-names|rem|rem-func|rem-file|rem-doc|promote|demote|set-condition|batch|report|approach, followed by the op's own arguments (a path, an id, a condition's words). approach and report take no arguments — their text rides --text."),
                Arg("root", help="Tree whose card to adjust (default: the project tree the working directory is in)."),
                Arg("cand", kind="flag", help="Add as a candidate (needs --when)."),
                Arg("when", help="Candidate condition: read if / read when."),
                Arg("why", help="Core note: why it is in context."),
                Arg("lines", help="add-file / add-doc line range A-B."),
                Arg("reason", help="Optional reason, logged with the op."),
                Arg("text", help="report: the door/job judgment. approach: the edit, in the order to type it (max 4000 characters)."),
                Arg("weighing", help="approach: the weighing the Approach carries (far-side costs, presumptions, what would change the choice); required while the card carries decides: yes."),
                Arg("halt", help="report: halt reason; slice open then refuses to launch."),
                Arg("batch-op", many=True, help="batch: one op as a quoted string (repeatable); no stdin or file needed."),
                Arg("dry-run", kind="flag", help="Apply the ops in memory only: no card write, no delta rows."),
            ),
        )
    )
    registry.register(
        Command(
            name="expand",
            group="slice",
            help="Build the context packet from the session-plan index: the kept heads first (Approach leading), then the identity, then core bodies pasted whole inside the budget, then the candidates listed with their conditions and the route card. Sources are declared — they are the index, nothing else is read in; bodies past --budget characters are listed with the --only that opens them, never silently dropped; an item that no longer resolves stands in the packet as UNRESOLVED and fails the run. --check resolves every item and writes nothing, FAIL listing the bad ones; --only ID opens named items (candidates too) on demand; --out FILE writes the packet to a file. Where the card's identity names a flow run, the packet cites that run record's step states as the Latest results' standing source.",
            handler="gameright.core.sliceexpand:expand",
            args=(
                Arg("root", help="Tree whose card to expand (default: the project tree the working directory is in)."),
                Arg("check", kind="flag", help="Resolve every item; write nothing; FAIL lists unresolved items."),
                Arg("out", help="Write the packet to this file (relative to the root), e.g. session-context.md."),
                Arg("only", help="Comma list of item ids or refs to expand (candidates too)."),
                Arg("budget", type="int", default=60000, help="Characters of core bodies before the rest are listed only (default 60000)."),
                Arg("all", kind="flag", help="Print the entire expanded packet whole to stdout without truncation."),
            ),
        )
    )
    registry.register(
        Command(
            name="commit",
            group="slice",
            help="Commit staged slice work after verifying a passing gate newer than the edits (or recording --gate-skipped / --red-gate honestly). Refuses on main/master, refuses staged _logs/ or session cards, and never pushes.",
            handler="gameright.core.slicecommit:commit_slice",
            args=(
                Arg("root", help="Worktree root to commit in (default: current tree)."),
                Arg("message", help="Commit message text."),
                Arg("message-file", help="Path to a file containing the commit message."),
                Arg("gate-skipped", help="Honest reason why the prove gate was not run (recorded in commit trailer)."),
                Arg("red-gate", help="Log path of a red gate run (recorded in commit trailer)."),
            ),
        )
    )
    registry.register(
        Command(
            name="py",
            group="slice",
            help="Run a staged one-off script (part of the pc-offload interface): a script under _logs/agent-py/ runs with this interpreter from the tree root and is deleted afterward unless --keep-script; a script elsewhere is never deleted, and --cleanup outside _logs/agent-py/ is refused. Output is kept short on stdout and written whole to _logs/agent-py/. Reusable work belongs under an owning command with a catalogue row.",
            handler="gameright.core.slicepy:slice_py",
            args=(
                Arg("root", help="Tree to run in (default: the project tree the working directory is in)."),
                Arg("script", help="Python source file to run, usually staged under _logs/agent-py/."),
                Arg("keep-script", kind="flag", help="Keep a staged script after the run."),
                Arg("cleanup", kind="flag", help="Delete the script after the run (only scripts under _logs/agent-py/)."),
                Arg("script-arg", many=True, help="Arguments passed to the script."),
            ),
        )
    )
    registry.register(
        Command(
            name="gather-pick",
            group="slice",
            help="Ask the configured local model which functions to inline for this slice. The endpoint and model come from design/gather.json or --endpoint/--model. Fails closed: with no model, a reply that is not JSON, or nothing accepted, the mechanical seed stays and the exit is non-zero. A pick that passes records gather: agent and the accepted edits in the card and the adjust log.",
            handler="gameright.core.slicegatherpick:gather_pick",
            args=(
                Arg("root", help="Slice worktree whose card to refine (default: the project tree the working directory is in)."),
                Arg("task", help="Task id whose design/tasks/<id>.md text is given to the model."),
                Arg("model", help="Model tag (default: design/gather.json model, else gpt-oss:20b)."),
                Arg("endpoint", help="Model endpoint URL (default: design/gather.json endpoint, else a local server)."),
                Arg("dry-run", kind="flag", help="Print what would change; write nothing."),
            ),
        )
    )
    registry.register(
        Command(
            name="references",
            group="slice",
            help="Task-scoped visual reference grant: export, grant, status, revoke. A grant names exact image files under the project's reference roots (design/references.json roots; default assets/, design/refs/, _logs/references/) for one task, lasts two hours, pins file contents, and is recorded in _logs/reference-access.json. It changes no host permission and allows no shell image reader.",
            handler="gameright.core.slicereferences:slice_references",
            args=(
                Arg("action", kind="positional", optional=True, help="export, grant, status or revoke (default: status)."),
                Arg("root", help="Tree holding the grant (default: the project tree the working directory is in)."),
                Arg("task", help="Exact task id."),
                Arg("reason", help="Why this task needs direct reference access."),
                Arg("path", many=True, help="Exact image path to grant; repeat, no globs or directories."),
                Arg("manifest", help="Grant the exact images from this task's exported manifest."),
                Arg("source", many=True, help="export: image file or folder to copy (repeatable)."),
                Arg("out", help="export: fresh output folder under _logs/references/TASK."),
                Arg("dry-run", kind="flag", help="Report what would change; write nothing."),
            ),
        )
    )
