"""Typed pack members: the hook, agent and MCP-server
artefact stores, and their registration accounting
(issue #1003).

A pack's members are not only skills. A member carries a
type — skill, hook, agent or mcp — and a type stands in
the grammar only with its denomination written (docs/
skills.md, *Typed members*): a declared artefact, a
declared placement per profile, and registration
accounting like a skill member's. This module is the
artefact half: the three typed stores that stand beside
the skills store in the package data, their parser, and
the accounting check. The pack grammar that names the
members is ``gameright.core.skillpacks``; the placement
half is ``gameright.core.memberplace``.

Each artefact stands in the skills' plain-header
discipline — a title, then ``Key: value`` lines, then the
body — in its own data directory:

- a **hook** (``data/hooks/<name>.md``) declares an
  event-bound action: ``Hook:``, ``Version:``, ``Event:``
  (one of HOOK_EVENTS), ``Summary:`` — and the body is
  the command the hook runs, verbatim;
- an **agent** (``data/agents/<name>.md``) declares a
  subordinate agent's brief: ``Agent:``, ``Version:``,
  ``Summary:`` — the summary is the delegation text — and
  the body is the agent's instructions, whole. An agent's
  body is prose, not a procedure: it has no steps;
- an **mcp server** (``data/mcp-servers/<name>.md``)
  declares one MCP server: ``Mcp:``, ``Version:``,
  ``Transport:`` (one of MCP_TRANSPORTS), ``Summary:``,
  and the transport's own lines — ``Command:`` and
  ``Args:`` for stdio, ``Url:`` for http. The header is
  the whole declaration; an mcp artefact carries no body.

A header line the type's denomination does not name
refuses, as does a header line the type requires and the
file omits: what is not denominated does not enter, at
the level of a single line as at the level of a type.

The accounting denominates every bundled artefact into
exactly one class, derived from the tree's own
declarations, as a skill member's accounting does:
**pack member** (a bundled pack's membership lines name
it, of its type) or **doc-named standalone** (docs/
skills.md names it as a deliberate standalone). An
artefact in neither fails the check, named.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from importlib import resources

from gameright.core.skillregistry import DOC_STANDALONE, PACK_MEMBER, _doc_names
from gameright.core.skills import SkillError

MEMBER_TYPES = ("skill", "hook", "agent", "mcp")
TYPED_MEMBER_TYPES = ("hook", "agent", "mcp")
HOOK_EVENTS = ("session-start", "before-push")
MCP_TRANSPORTS = ("stdio", "http")

# Each typed store: its data directory, its name key, and
# the header lines its denomination names. The transport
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
            f"{member_type!r} is not a denominated member type — "
            f"the types are {', '.join(MEMBER_TYPES)}, and a type "
            "enters only with its denomination written",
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
                f"one a {member_type} artefact's denomination "
                f"names — a {member_type} header carries "
                f"{', '.join(allowed)}; what is not denominated "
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
                f"denominated hook event — the events are "
                f"{', '.join(HOOK_EVENTS)}",
            )
        if not body.strip():
            raise _fail(
                stem,
                "the hook carries no command — a hook's body is "
                "the command it runs, verbatim; an event with no "
                "command does nothing and denominates nothing",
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
                f"denominated transport — the transports are "
                f"{', '.join(MCP_TRANSPORTS)}",
            )
        fields["transport"] = transport
        if body.strip():
            raise _fail(
                stem,
                "an mcp artefact carries no body — its header is "
                "the whole declaration; the lines after it "
                "denominate nothing and do not stand",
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


def _store_entries(member_type: str) -> list:
    dirname = _STORES[member_type][0]
    data = resources.files("gameright.core").joinpath("data", dirname)
    if not data.is_dir():
        return []
    return sorted(
        (entry for entry in data.iterdir() if entry.name.endswith(".md")),
        key=lambda entry: entry.name,
    )


def load_member_store() -> list[Artefact]:
    """Every bundled typed artefact, by type then name,
    from the package data."""
    artefacts: list[Artefact] = []
    for member_type in TYPED_MEMBER_TYPES:
        for entry in _store_entries(member_type):
            artefacts.append(
                parse_artefact(
                    entry.read_text(encoding="utf-8"),
                    entry.name[:-3],
                    member_type,
                )
            )
    return artefacts


def check_member_accounting(
    artefacts: list[Artefact],
    packs: list,
    doc_text: str,
) -> tuple[list[str], list[str]]:
    """The typed artefacts' registration verdict: census
    lines (always rendered) and failure lines (empty when
    every bundled artefact stands accounted).

    ``packs`` is the bundled packs (their typed membership
    lines are read through the Pack record's own fields).
    """
    lines: list[str] = []
    failures: list[str] = []
    if not artefacts:
        lines.append("typed artefacts enumerated: 0")
        return lines, failures
    pack_of: dict[tuple[str, str], list[str]] = {}
    for pack in packs:
        for member_type, name in pack.typed_members:
            pack_of.setdefault((member_type, name), []).append(pack.name)
    in_doc = _doc_names(doc_text, [a.name for a in artefacts])
    lines.append(f"typed artefacts enumerated: {len(artefacts)}")
    accounted: list[Artefact] = []
    standalones: list[Artefact] = []
    for artefact in artefacts:
        key = (artefact.type, artefact.name)
        if key in pack_of:
            accounted.append(artefact)
            lines.append(
                f"  {artefact.name} ({artefact.type}, "
                f"v{artefact.version}) — {PACK_MEMBER}: packs: "
                + ", ".join(sorted(pack_of[key]))
            )
        elif artefact.name in in_doc:
            standalones.append(artefact)
            lines.append(
                f"  {artefact.name} ({artefact.type}, "
                f"v{artefact.version}) — {DOC_STANDALONE}: named "
                "in docs/skills.md"
            )
        else:
            failures.append(
                f"{artefact.name}: a bundled {artefact.type} "
                "artefact registered nowhere — no pack lists it "
                "as a member and docs/skills.md does not name "
                "it; account for it in a pack, or name it in "
                "docs/skills.md as a deliberate standalone"
            )
            lines.append(
                f"  {artefact.name} ({artefact.type}, "
                f"v{artefact.version}) — registered nowhere"
            )
    lines.append(f"{PACK_MEMBER}: {len(accounted)}")
    lines.append(f"{DOC_STANDALONE}: {len(standalones)}")
    return lines, failures
