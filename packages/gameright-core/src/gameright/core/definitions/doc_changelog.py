"""Core's doc command definitions, from ``doc changelog`` onward."""
from __future__ import annotations

from ..registry import (
    Arg,
    Command,
    Registry,
    ACTION_DRY_FORM,
    DEFERRED,
    DRY,
    Entry,
    READ_FORM,
    flag,
    read_form,
    stand_down,
    value,
)


def register_doc_changelog(registry: Registry) -> None:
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
                    help="Git ref whose pool a derivation reads: the change set is measured against it, its base entries and changelog read from it (check), `next` suggests against its pending pool and changelog instead of this tree's alone (next), or `land` assigns and corrects entry names against its live chain (land; required there unless --merged stands). Without one, `next` anchors to the base discovered for the tree — the remote's default branch (origin/HEAD, else origin/main) — and refuses when a remote stands but no base can be discovered.",
                ),
                Arg(
                    "merged",
                    kind="flag",
                    help="Land only: run the landing step as the merge act, on the merged tree — every versionless entry standing in the merged pool takes its number from the merged chain itself, in landing order, as one mechanical commit. The weekly derivation's only landing form (a branch-side weekly assignment reads a base that can move before the merge); --base-ref does not stand with it, because the merged tree is the base.",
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
            access=lambda a: value(a, "action") in ("assemble", "land")
    and not flag(a, "dry_run"),
            posture=read_form(DRY, ACTION_DRY_FORM, specimens=({"action": "assemble"}, {"action": "check"})),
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
            access="read",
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
            access=lambda a: value(a, "action") == "enumerate",
            posture=stand_down(
        "The mcp-providers surface",
        "the enumeration's write into the declaration file", specimens=({"action": "enumerate"}, {"action": "list"})),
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
            access="read",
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
            access="write",
            posture=Entry(READ_FORM, DEFERRED),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_doc_changelog
