from __future__ import annotations
from gameright.core.agentroutes import (
    AXIS_NAMES,
    PRESET_BLURBS,
    classify,
    vector_text,
)
from gameright.core.routedecl import Profile, Route, declared_routes
from .setup_doc import _COMMENT_PREFIX, _suffix


def incorporation_text(profile: Profile, path: str, what: str) -> str:
    """The frame the starter writes at one declared incorporation
    path. A frame, not a finished config: the profile's declared
    facts stand in it, and the agent-specific body — the server
    declarations, hooks and settings in the file's own format —
    is the owner's marked section, the way every starter
    template carries prompts instead of invented content."""
    # A human profile's frames speak of the operator, not an
    # agent (issue #950); the claim-of-origin sentences above
    # the changed lines stay byte-identical in both voices —
    # the drift check's frame recognition reads them.
    specific = "operator-specific" if profile.human else "agent-specific"
    if _suffix(path) == ".md":
        lines = [
            f"# {what}",
            "",
            f"The {profile.name} profile's incorporation file, laid "
            "down by `gameright setup starter` from the profile "
            "declared in `design/routes.yaml` (boot.profiles). "
            "This file is a frame: the facts the profile declares "
            "stand below, and the marked owner section is where "
            f"the {specific} body goes.",
            "",
            "## The profile's facts",
            "",
        ]
        lines += _fact_lines(profile)
        lines += [
            "",
            f"## Owner section — the {specific} body",
            "",
            "<The content this file exists to carry, in the form "
            "its reader expects — written by the project, kept "
            "true by hand from here.>",
            "",
        ]
        return "\n".join(lines)
    prefix = _COMMENT_PREFIX.get(_suffix(path), "")
    lines = [
        f"{prefix}Laid down by `gameright setup starter` from the "
        f"{profile.name} profile declared in design/routes.yaml",
        f"{prefix}(boot.profiles). This file is a frame, not a "
        "finished config: the facts the profile declares stand",
        f"{prefix}below; the marked owner section is where the "
        f"{specific} body goes, in this file's own format.",
        prefix.rstrip(),
        f"{prefix}What this file is: {what}",
        prefix.rstrip(),
    ]
    facts = _fact_lines(profile)
    if facts:
        lines.append(f"{prefix}The profile's facts this file carries:")
        lines += [f"{prefix}  {line}" for line in facts]
        lines.append(prefix.rstrip())
    if profile.human:
        tail = [
            f"{prefix}<the config itself, in this file's own format — "
            "the server declarations, hooks and settings your",
            f"{prefix}tooling reads. The facts above are what it must "
            "encode.>",
        ]
    else:
        tail = [
            f"{prefix}<the config itself, in this file's own format — "
            "the server declarations, hooks and settings the agent's",
            f"{prefix}tooling reads. The facts above are what it must "
            "encode.>",
        ]
    lines += [
        f"{prefix}--- owner section: the {specific} body ---",
        *tail,
        "",
    ]
    return "\n".join(lines)


def _fact_lines(profile: Profile) -> list[str]:
    facts = []
    if profile.boot:
        facts.append(f"- Boot: {profile.boot}")
    if profile.allow:
        facts.append(
            "- May do without asking: " + "; ".join(profile.allow)
        )
    if profile.ask:
        facts.append("- Must ask first: " + "; ".join(profile.ask))
    return facts


def incorporation_files(profile: Profile) -> dict[str, str]:
    """Every incorporation file a profile declares, rendered."""
    return {
        path: incorporation_text(profile, path, what)
        for path, what in profile.files
    }


def _yaml_scalar_out(value: str) -> str:
    """A scalar as the subset writer emits it: bare unless the
    parser would mishandle it (a leading bracket, brace, quote
    or comment mark, or an empty string), when it is quoted."""
    if value and not value.startswith(("[", "{", "#", '"', "'")):
        return value
    return '"' + value.replace('"', "'") + '"'


def boot_decl_lines(routes: list[Route], profiles: list[Profile]) -> list[str]:
    """The `routes:` / `profiles:` lines for the boot section, at
    boot's indent. A preset is an empty entry; a custom route is
    its four values; a profile is its route (or its four values)
    plus its declared facts, in declaration order."""
    lines: list[str] = []
    if routes:
        lines.append("  routes:")
        for route in routes:
            lines.append(f"    {route.name}:")
            if not route.preset:
                for axis in AXIS_NAMES:
                    lines.append(f"      {axis}: {route.vector[axis]}")
    if profiles:
        lines.append("  profiles:")
        for profile in profiles:
            lines.append(f"    {profile.name}:")
            if profile.route:
                lines.append(f"      route: {profile.route}")
            else:
                for axis in AXIS_NAMES:
                    lines.append(f"      {axis}: {profile.vector[axis]}")
            if profile.human:
                # Only the human value is written: agent is the
                # default, and writing it would drift every
                # standing declaration (issue #950).
                lines.append("      operator: human")
            if profile.boot:
                lines.append(f"      boot: {_yaml_scalar_out(profile.boot)}")
            if profile.files:
                lines.append("      files:")
                for path, what in profile.files:
                    lines.append(f"        {path}: {_yaml_scalar_out(what)}")
            if profile.skills is not None:
                lines.append("      skills:")
                lines.append(f"        dir: {profile.skills.dir}")
                lines.append(f"        form: {profile.skills.form}")
                if profile.skills.route is not None:
                    lines.append(f"        route: {profile.skills.route}")
            for key, items in (("allow", profile.allow), ("ask", profile.ask)):
                if items:
                    lines.append(f"      {key}:")
                    for item in items:
                        lines.append(f"        - {_yaml_scalar_out(item)}")
            if profile.addendum:
                lines.append(
                    f"      addendum: {_yaml_scalar_out(profile.addendum)}"
                )
    return lines
