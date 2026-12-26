from __future__ import annotations
from dataclasses import dataclass, field
from gameright.core.skills import SkillError


MEMBER_TYPES = ("skill", "hook", "agent", "mcp")


TYPED_MEMBER_TYPES = ("hook", "agent", "mcp")


HOOK_EVENTS = ("session-start", "before-push")


MCP_TRANSPORTS = ("stdio", "http")


# Each typed store: its data directory, its name key, and
# the header lines its stated form names. The transport
# lines of an mcp artefact are validated against the
# declared transport, not merely admitted.
_STORES = {
    "hook": ("hooks", "Hook", ("Hook", "Version", "Event", "Summary")),
    "agent": ("agents", "Agent", ("Agent", "Version", "Summary")),
    "mcp": (
        "mcp-servers",
        "Mcp",
        ("Mcp", "Version", "Transport", "Summary", "Command", "Args", "Url"),
    ),
}


@dataclass(frozen=True)
class Artefact:
    """One typed member's declared artefact."""

    type: str
    name: str
    version: int
    summary: str
    text: str
    title: str = ""
    body: str = ""
    fields: dict = field(default_factory=dict)

    @property
    def event(self) -> str | None:
        return self.fields.get("event")

    @property
    def command_lines(self) -> tuple[str, ...]:
        return tuple(self.body.splitlines()) if self.body else ()

    @property
    def transport(self) -> str | None:
        return self.fields.get("transport")

    @property
    def command(self) -> str | None:
        return self.fields.get("command")

    @property
    def args(self) -> tuple[str, ...]:
        return self.fields.get("args", ())

    @property
    def url(self) -> str | None:
        return self.fields.get("url")


def _fail(stem: str, why: str) -> SkillError:
    return SkillError(f"{stem}: {why}")


def parse_artefact(text: str, stem: str, member_type: str) -> Artefact:
    """Parse one typed artefact's text, or raise SkillError
    naming why. ``stem`` is the filename without ``.md``:
    the header's name line must equal it, as a skill's must.
    """
    if member_type not in _STORES:
        raise _fail(
            stem,
            f"{member_type!r} is not a stated member type — "
            f"the types are {', '.join(MEMBER_TYPES)}, and a type "
            "enters only with its stated form written",
        )
    _dirname, name_key, allowed = _STORES[member_type]
    lines = text.splitlines()
    if not lines or not lines[0].startswith("# "):
        raise _fail(stem, "the first line must be the title ('# ...')")
    header: dict[str, str] = {}
    index = 1
    while index < len(lines) and lines[index].strip():
        key, sep, value = lines[index].partition(":")
        key = key.strip()
        if not sep or key not in allowed:
            raise _fail(
                stem,
                f"the header line {lines[index].strip()!r} is not "
                f"one a {member_type} artefact's stated form "
                f"names — a {member_type} header carries "
                f"{', '.join(allowed)}; what is not stated "
                "does not enter",
            )
        if key in header:
            raise _fail(stem, f"the header names {key} twice")
        header[key] = value.strip()
        index += 1
    required = [name_key, "Version", "Summary"]
    if member_type == "hook":
        required.append("Event")
    if member_type == "mcp":
        required.append("Transport")
    missing = [key for key in required if not header.get(key)]
    if missing:
        raise _fail(
            stem,
            f"header is missing {', '.join(missing)} — a "
            f"{member_type} artefact carries {', '.join(required)} "
            "under its title",
        )
    if header[name_key] != stem:
        raise _fail(
            stem,
            f"the header names the {member_type} "
            f"{header[name_key]!r}, which is not the filename — "
            "the two must agree",
        )
    try:
        version = int(header["Version"])
    except ValueError:
        raise _fail(
            stem, f"Version must be an integer, got {header['Version']!r}"
        ) from None
    body = "\n".join(lines[index:]).strip("\n")
    fields: dict = {}
    if member_type == "hook":
        if header["Event"] not in HOOK_EVENTS:
            raise _fail(
                stem,
                f"Event names {header['Event']!r}, which is not a "
                f"stated hook event — the events are "
                f"{', '.join(HOOK_EVENTS)}",
            )
        if not body.strip():
            raise _fail(
                stem,
                "the hook carries no command — a hook's body is "
                "the command it runs, verbatim; an event with no "
                "command does nothing and states nothing",
            )
        fields["event"] = header["Event"]
    elif member_type == "agent":
        if not body.strip():
            raise _fail(
                stem,
                "the agent carries no instructions — an agent's "
                "body is its brief, whole; a brief with no text "
                "delegates nothing",
            )
    else:  # mcp
        transport = header["Transport"]
        if transport not in MCP_TRANSPORTS:
            raise _fail(
                stem,
                f"Transport names {transport!r}, which is not a "
                f"stated transport — the transports are "
                f"{', '.join(MCP_TRANSPORTS)}",
            )
        fields["transport"] = transport
        if body.strip():
            raise _fail(
                stem,
                "an mcp artefact carries no body — its header is "
                "the whole declaration; the lines after it "
                "state nothing and do not stand",
            )
        if transport == "stdio":
            if not header.get("Command"):
                raise _fail(
                    stem,
                    "a stdio server names no Command — the "
                    "transport's own lines are Command and Args; "
                    "a stdio server with no command cannot start",
                )
            if header.get("Url"):
                raise _fail(
                    stem,
                    "a stdio server carries a Url line — Url is "
                    "the http transport's line; the two "
                    "transports' lines do not mix",
                )
            fields["command"] = header["Command"]
            fields["args"] = tuple(
                part.strip()
                for part in header.get("Args", "").split(",")
                if part.strip()
            )
        else:  # http
            if not header.get("Url"):
                raise _fail(
                    stem,
                    "an http server names no Url — the "
                    "transport's own line is Url; an http server "
                    "with no url cannot be reached",
                )
            if header.get("Command") or header.get("Args"):
                raise _fail(
                    stem,
                    "an http server carries a Command or Args "
                    "line — those are the stdio transport's "
                    "lines; the two transports' lines do not mix",
                )
            fields["url"] = header["Url"]
    return Artefact(
        member_type,
        stem,
        version,
        header["Summary"],
        text,
        title=lines[0][2:].strip(),
        body=body,
        fields=fields,
    )
