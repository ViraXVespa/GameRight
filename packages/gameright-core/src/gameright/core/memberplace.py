"""Native placement for typed pack members: the bundled
hooks, agents and MCP servers, laid where each profile
declares that type is placed (issue #1003).

The skills placement (``gameright.core.skillplace``) is
the model: a store is a library, not a delivery
mechanism, and placement is a rendering of the store under
the same generation discipline — generated from the one
package-data source, never a second copy kept by hand.
This module is the typed members' rendering half: for
each profile that declares a placement for a type (the
``hooks`` / ``agents`` / ``mcp`` facts in
``gameright.core.routedecl``), it renders every bundled
artefact of that type into the profile's declared
directory, in the folder form each type's denomination
names (docs/skills.md, *Typed members*):

- a **hook** renders as one JSON record per hook,
  ``<dir>/<name>.json`` — the hook's name, version, event
  and command, with its provenance sentence: the declared
  record from which the tree's own hook surfaces are
  composed;
- an **agent** renders as one file per agent,
  ``<dir>/<name>.md`` — frontmatter ``name`` and
  ``description`` (the artefact's Summary, the delegation
  text the harness matches), a provenance comment naming
  the bundled artefact and the profile, then the
  artefact's title and body: the shape Claude Code's and
  OpenCode's agent folders document as their own;
- an **mcp server** renders as one JSON record per
  server, ``<dir>/<name>.json`` — exactly the server
  entry an MCP configuration denominates: ``command`` and
  ``args`` for a stdio server, ``url`` for an http server,
  with its provenance sentence.

A profile that declares no placement for a type renders
none of it — placement is declared, never inferred from
the agent's brand, for typed members exactly as for
skills. Two profiles rendering one path identically
share the file truthfully; different renderings at one
path are a PlacementError, as in the skills placement.
"""
from __future__ import annotations

import json

from .memberstore import Artefact, load_member_store
from .routedecl import Profile
from .skillplace import PlacementError

_TYPE_WORDS = {"hook": "hook", "agent": "agent", "mcp": "mcp server"}


def _provenance(artefact: Artefact, profile_name: str) -> str:
    """A placed artefact's claim of origin: the bundled
    artefact it renders, its version, and the profile it
    was placed for — the sentence the drift check's
    leftover scan reads."""
    return (
        f"Placed by `gameright setup starter` from the bundled "
        f"{_TYPE_WORDS[artefact.type]} `{artefact.name}` "
        f"(v{artefact.version}) for the `{profile_name}` profile. "
        "Generated from the bundled store: the text of record is "
        "the bundled artefact, which `gameright doc skills` "
        "prints under a pack that lists it; do not edit this "
        "file — change the source and re-run the starter."
    )


def render_hook_record(artefact: Artefact, profile_name: str) -> str:
    """One placed hook: its declared record as JSON."""
    record = {
        "name": artefact.name,
        "version": artefact.version,
        "event": artefact.event,
        "command": "\n".join(artefact.command_lines),
        "provenance": _provenance(artefact, profile_name),
    }
    return json.dumps(record, indent=2) + "\n"


def render_mcp_record(artefact: Artefact, profile_name: str) -> str:
    """One placed MCP server: exactly its server entry,
    plus its provenance sentence."""
    if artefact.transport == "stdio":
        record: dict = {
            "command": artefact.command,
            "args": list(artefact.args),
        }
    else:
        record = {"url": artefact.url}
    record["provenance"] = _provenance(artefact, profile_name)
    return json.dumps(record, indent=2) + "\n"


def render_agent_placement(artefact: Artefact, profile_name: str) -> str:
    """One placed agent file: frontmatter, provenance,
    then the artefact's title and body."""
    provenance = (
        f"<!-- {_provenance(artefact, profile_name)} -->"
    )
    return (
        "---\n"
        f"name: {artefact.name}\n"
        f"description: {artefact.summary}\n"
        "---\n"
        "\n"
        f"{provenance}\n"
        "\n"
        f"# {artefact.title}\n"
        "\n"
        f"{artefact.body}\n"
    )


_RENDERERS = {
    "hook": (render_hook_record, "json"),
    "agent": (render_agent_placement, "md"),
    "mcp": (render_mcp_record, "json"),
}


def typed_placements_for(
    profile: Profile,
    artefacts: list[Artefact],
) -> dict[str, str]:
    """Every typed placement one profile's declaration
    renders: one file per bundled artefact, for each type
    the profile declares a placement for. A profile with
    no typed facts renders none."""
    placed, _origins = _placements_and_origins(profile, artefacts)
    return placed


def _placements_and_origins(
    profile: Profile,
    artefacts: list[Artefact],
) -> tuple[dict[str, str], dict[str, tuple[str, str]]]:
    placed: dict[str, str] = {}
    origins: dict[str, tuple[str, str]] = {}
    facts = {
        "hook": profile.hooks,
        "agent": profile.agents,
        "mcp": profile.mcp,
    }
    for member_type, fact in facts.items():
        if fact is None:
            continue
        render, ext = _RENDERERS[member_type]
        for artefact in artefacts:
            if artefact.type != member_type:
                continue
            rel = f"{fact.dir}/{artefact.name}.{ext}"
            placed[rel] = render(artefact, profile.name)
            origins[rel] = (profile.name, f"{member_type} {artefact.name}")
    return placed, origins


def _merged(
    profiles: list[Profile],
) -> tuple[dict[str, str], dict[str, tuple[str, str]]]:
    """All profiles' typed placements, merged, with each
    path's origin (profile, "type name"). Two profiles
    rendering one path identically share the file
    truthfully; different renderings at one path are a
    PlacementError — the lay-down never lets one profile's
    placement silently stand in for another's."""
    artefacts = load_member_store()
    merged: dict[str, str] = {}
    origins: dict[str, tuple[str, str]] = {}
    for profile in profiles:
        placed, placed_origins = _placements_and_origins(profile, artefacts)
        for rel, text in placed.items():
            if rel in merged and merged[rel] != text:
                raise PlacementError(
                    f"the {origins[rel][0]} and {profile.name} "
                    f"profiles both place a typed member at {rel}, "
                    "and their placements differ. One path carries "
                    "one placement: give the profiles different "
                    "directories for that member type in "
                    "design/routes.yaml."
                )
            merged[rel] = text
            origins.setdefault(rel, placed_origins[rel])
    return merged, origins


def all_member_placements(profiles: list[Profile]) -> dict[str, str]:
    """Every typed placement the given profiles render,
    merged — the starter's rendered set beside the skills
    placements. Raises SkillError when a typed store is
    unreadable, PlacementError on a conflicting path."""
    merged, _origins = _merged(profiles)
    return merged


def member_placement_origins(
    profiles: list[Profile],
) -> dict[str, tuple[str, str]]:
    """Each typed placement path's origin — (profile,
    "type name") — for the drift check's account of what
    renders it."""
    _merged_placements, origins = _merged(profiles)
    return origins
