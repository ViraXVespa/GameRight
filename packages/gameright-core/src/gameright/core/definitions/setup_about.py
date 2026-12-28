"""Core's setup command definitions, from ``setup about`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, flag, read_form

from .about import register_about


def register_setup_about(registry: Registry) -> None:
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
            access=lambda a: not flag(a, "check"),
            posture=read_form((("check", True),), "the drift check", specimens=({}, {"check": True})),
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
            access=lambda a: not flag(a, "list"),
            posture=read_form((("list", True),), "the driver listing", specimens=({}, {"list": True})),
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
            access=lambda a: not flag(a, "check"),
            posture=read_form((("check", True),), "the hook check", specimens=({}, {"check": True})),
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
            access=lambda a: not flag(a, "check"),
            posture=read_form((("check", True),), "the hook check", specimens=({}, {"check": True})),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_setup_about
