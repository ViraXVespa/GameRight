"""The route drift check: ``gameright setup starter --check``
(issue #557, slice S3).

The starter renders a tree's agent-facing route files from the
declaration under the boot section of design/routes.yaml
(slice S2): one ``protocol/route-<route>.md`` per route, one
``protocol/agent-<profile>-setup.md`` per profile, a frame at
each incorporation path a profile declares, the Refactorer
constitution when a Cloud-preset route is declared, and the
router rows those declarations add inside the AGENTS.md
starter section. This module is the audit the design's §3
names for them — the declaration-vs-files read, in the shape
of the repo's other generated-surface checks (``setup ci
--check`` is the neighbour): re-derive what the starter would
render for the tree's declared routes and profiles, compare
it against what stands on disk, and name every surface, in
plain words, as one of

- **current** — the file (or, for a frame, its facts head) is
  what the declaration renders;
- **drifted** — it stands, but differs from the render: the
  declaration moved, the generating version moved, or a hand
  edited the generated part;
- **missing** — the declaration renders it and it is not
  there;
- **leftover** — it stands, starter-owned by its path family
  or carrying a starter frame, but the declaration renders no
  such file: the route, profile or file that rendered it is
  no longer declared. (Slice S2's lay-down reports the same
  set as *left standing*; this check is that accounting as a
  standing read, not a lay-down side effect.)

Two scoping rules, both from the design:

- **A frame is compared by its facts head only.** An
  incorporation frame is a marked-section file: the facts the
  profile declares stand above the owner-section marker, and
  the body below it is the project's, written by hand — the
  same discipline the starter section of AGENTS.md is under.
  Judging the owner section would report every filled-in
  frame as drift forever; the head is the generated part, so
  the head is what is compared. A frame whose marker is gone
  is drifted — the generated shape itself is not standing.
- **The AGENTS.md surface is the section's route-derived
  lines.** The whole section is rendered from the full plan
  (surfaces and modules enter it), which a declaration-only
  read cannot re-derive; the rows the routes and profiles
  render — each route's row, each profile's row, the
  Refactorer row, the profile addenda, the fall-back line —
  are a pure function of the declaration, so those lines are
  extracted from both the standing section and the render and
  compared. The rest of the section is the lay-down's
  compare-before-write business, as the design assigns it.

A tree that declares no routes or profiles gets the plain
statement of that fact and an INFO verdict — never a vacuous
pass over surfaces it never claimed. If route-family files
stand anyway, they are leftovers and the read fails on them:
an undeclared tree with the family's files standing is drift,
not emptiness.
"""
from __future__ import annotations

import re
from pathlib import Path

from .agentroutes import PRESETS, RouteError
from .found import Found, _clip, _missing_root, _rel, _walk, read_routes
from .routedecl import Profile, Route, declared_routes
from .starter import (
    AGENTS_REL,
    STARTER_BEGIN,
    STARTER_END,
    _Plan,
    _agents_section,
    _refactorer_doc,
    _route_files,
)

ROUTES_REL = "design/routes.yaml"
REFACTORER_REL = "protocol/refactorer.md"

# The two frame shapes' claims of origin (routegen renders
# both): a comment frame's head names its profile in the
# "laid down" sentence; a markdown frame names it in its
# second line. A standing file carrying either sentence — and
# an owner-section marker — is a starter frame, wherever it
# stands; that is how a removed profile's frames are found.
_FRAME_MARKERS = (
    re.compile(
        r"Laid down by `gameright setup starter` from the "
        r"([a-z0-9][a-z0-9-]*) profile"
    ),
    re.compile(
        r"The ([a-z0-9][a-z0-9-]*) profile's incorporation file, "
        r"laid down by `gameright setup starter`"
    ),
)

# How much of a standing file the leftover scan reads: both
# frame shapes carry their claim of origin and their
# owner-section marker well inside this bound.
_SCAN_BYTES = 8192


def _owner_section_index(lines: list[str]) -> int | None:
    """The line index of a frame's owner-section marker.

    The markdown shape's marker is its ``## Owner section``
    heading; the comment shapes carry ``--- owner section:``
    inside the file's comment prefix. The frames' prose also
    *mentions* the owner section (the introduction explains
    it) — those lines are neither shape's marker, and the two
    tests below are what keep them from splitting the head.
    """
    for index, line in enumerate(lines):
        if line.startswith("## Owner section") or "--- owner section:" in line:
            return index
    return None


def _frame_head(text: str) -> str | None:
    """A frame's generated part: everything above the
    owner-section marker, trailing blank lines aside — or
    None when the text carries no marker (not standing as a
    frame at all)."""
    lines = text.split("\n")
    index = _owner_section_index(lines)
    if index is None:
        return None
    return "\n".join(lines[:index]).rstrip()


def _frame_profile(text: str) -> str | None:
    """The profile a standing frame names as its origin, from
    its claim-of-origin sentence — or None when the text is
    not a starter frame (no claim, or no owner section: a
    prose quote of the first sentence is not a frame)."""
    if _owner_section_index(text.split("\n")) is None:
        return None
    for pattern in _FRAME_MARKERS:
        match = pattern.search(text)
        if match:
            return match.group(1)
    return None


def _effective_routes(
    routes: list[Route], profiles: list[Profile]
) -> list[Route]:
    """The routes a lay-down renders files for: the declared
    routes, plus the preset route of any profile that rides
    one not itself declared — the starter's own rule (a
    profile's route joins the declared routes with it)."""
    effective = list(routes)
    names = {route.name for route in effective}
    for profile in profiles:
        if (
            profile.route
            and profile.route not in names
            and profile.route in PRESETS
        ):
            effective.append(
                Route(profile.route, dict(PRESETS[profile.route]), profile.route)
            )
            names.add(profile.route)
    return effective


def _route_lines(section: str) -> list[str]:
    """The route-derived lines of an AGENTS.md starter
    section: the router rows the declared routes and profiles
    render, the Refactorer row, the profile addenda, and the
    fall-back line that stands only when routes are declared.
    Every other line of the section renders from plan facts
    beyond the declaration (surfaces, modules) and is not this
    check's to re-derive."""
    lines: list[str] = []
    for line in section.splitlines():
        if line.startswith("| ") and (
            "`protocol/route-" in line
            or "`protocol/agent-" in line
            or "`protocol/refactorer.md`" in line
        ):
            lines.append(line)
        elif line.startswith("**") and " addendum.** " in line:
            lines.append(line)
        elif line.startswith("If no row matches you, ask"):
            lines.append(line)
    return lines


def _standing_leftovers(
    root: Path, expected: dict[str, str]
) -> list[tuple[str, str | None]]:
    """(rel, frame profile or None) for every starter-owned
    route-family file standing in the tree that the
    declaration does not render: the protocol path family's
    files, the charter when it is not rendered, and any frame
    standing anywhere whose profile is no longer rendered
    there."""
    leftovers: dict[str, str | None] = {}
    protocol_dir = root / "protocol"
    if protocol_dir.is_dir():
        for pattern in ("route-*.md", "agent-*-setup.md"):
            for path in sorted(protocol_dir.glob(pattern)):
                rel = _rel(root, path)
                if rel not in expected:
                    leftovers[rel] = None
        refactorer = protocol_dir / "refactorer.md"
        if REFACTORER_REL not in expected and refactorer.is_file():
            leftovers[REFACTORER_REL] = None
    for dirpath, filenames in _walk(root):
        for name in filenames:
            path = dirpath / name
            rel = _rel(root, path)
            if rel in expected or rel in leftovers:
                continue
            try:
                head = path.read_bytes()[:_SCAN_BYTES].decode(
                    "utf-8", errors="ignore"
                )
            except OSError:
                continue
            profile = _frame_profile(head)
            if profile is not None:
                leftovers[rel] = profile
    return sorted(leftovers.items())


def check_route_drift(root) -> Found:
    """The drift read over a tree's generated route surfaces.

    Writes nothing. PASS when every surface the declaration
    renders stands current and nothing starter-owned stands
    unrendered; FAIL naming the first defect class otherwise;
    INFO with the plain statement when the tree declares no
    routes or profiles and nothing of the family stands.
    """
    root_path = Path(root)
    if not root_path.is_dir():
        return _missing_root(root_path, "a tree to check the route files in")

    routes_file = root_path / ROUTES_REL
    data: dict | None = None
    if routes_file.is_file():
        data, problem = read_routes(routes_file)
        if problem:
            return Found(
                lines=[problem],
                status="FAIL",
                fields={"error": "routes-unreadable", "declared": False},
            )
        try:
            declared, profiles = declared_routes(data or {})
        except RouteError as exc:
            return Found(
                lines=[str(exc)],
                status="FAIL",
                fields={"error": "routes-declaration", "declared": False},
            )
    else:
        declared, profiles = [], []

    if not declared and not profiles:
        leftovers = _standing_leftovers(root_path, {})
        if not leftovers:
            if data is None:
                statement = (
                    "This tree has no design/routes.yaml, so it "
                    "declares no agent routes or profiles, and no "
                    "generated route files stand in it. Nothing "
                    "was judged."
                )
            else:
                statement = (
                    "This tree declares no agent routes or "
                    "profiles: design/routes.yaml's boot section "
                    "carries no routes, and no generated route "
                    "files stand in it. Nothing was judged."
                )
            return Found(
                lines=[statement],
                status="INFO",
                fields={
                    "declared": False, "routes": 0, "profiles": 0,
                    "current": 0, "drifted": 0, "missing": 0, "leftover": 0,
                },
            )
        lines = [
            "This tree declares no agent routes or profiles, but "
            "starter-owned route files stand in it:"
        ]
        for rel, profile in leftovers:
            lines.append(_leftover_line(rel, profile))
        return Found(
            lines=lines,
            status="FAIL",
            fields={
                "declared": False, "routes": 0, "profiles": 0,
                "current": 0, "drifted": 0, "missing": 0,
                "leftover": len(leftovers), "error": "route-surface-leftover",
            },
        )

    routes = _effective_routes(declared, profiles)
    plan = _Plan(
        topic="first-topic", surfaces=["default"], code_roots=[],
        modules=[], languages=[], machines=[], tool_areas=[],
        routes=routes, profiles=profiles,
    )
    expected: dict[str, str] = dict(_route_files(plan))
    why: dict[str, str] = {}
    for route in routes:
        why[f"protocol/route-{route.name}.md"] = (
            f"the {route.name} route's protocol"
        )
    for profile in profiles:
        why[f"protocol/agent-{profile.name}-setup.md"] = (
            f"the {profile.name} profile's setup doc"
        )
        for path, _what in profile.files:
            why[path] = f"a frame for the {profile.name} profile"
    if plan.cloud:
        expected[REFACTORER_REL] = _refactorer_doc()
        why[REFACTORER_REL] = "the Cloud route's maintenance charter"
    frame_paths = {
        path for profile in profiles for path, _what in profile.files
    }

    lines: list[str] = []
    counts = {"current": 0, "drifted": 0, "missing": 0, "leftover": 0}
    first_error: str | None = None

    def record(kind: str, slug: str) -> None:
        nonlocal first_error
        counts[kind] += 1
        if kind != "current" and first_error is None:
            first_error = slug

    route_names = ", ".join(route.name for route in routes)
    profile_names = ", ".join(profile.name for profile in profiles)
    lines.append(
        "Declaration (design/routes.yaml, boot): "
        f"routes {route_names or 'none'}; "
        f"profiles {profile_names or 'none'}."
    )

    # The AGENTS.md starter section's route-derived lines.
    canonical_lines = _route_lines(_agents_section(plan))
    agents_path = root_path / AGENTS_REL
    if not agents_path.is_file():
        lines.append(
            f"No file at {AGENTS_REL} under {root_path} — the "
            "starter section carrying the router table is not "
            "standing. Run `gameright setup starter` to lay it "
            "down. Nothing was written."
        )
        record("missing", "route-surface-missing")
    else:
        text = agents_path.read_bytes().decode("utf-8", errors="replace")
        begin = text.find(STARTER_BEGIN)
        end = text.find(STARTER_END)
        if begin < 0 or end < begin:
            lines.append(
                f"{AGENTS_REL} carries no starter section (the "
                f"{STARTER_BEGIN} markers are absent), so the "
                "router rows the declaration renders are not "
                "standing. Run `gameright setup starter` — it "
                "appends its section without touching the rest "
                "of the file. Nothing was written."
            )
            record("drifted", "route-surface-stale")
        else:
            section = text[begin:end + len(STARTER_END)]
            standing_lines = _route_lines(section)
            if standing_lines == canonical_lines:
                lines.append(
                    f"{AGENTS_REL}: the starter section carries "
                    "the router rows the declaration renders — "
                    "current."
                )
                record("current", "")
            else:
                detail: list[str] = []
                for line in canonical_lines:
                    if line not in standing_lines:
                        detail.append(
                            f"the row {_clip(line)} is missing"
                        )
                        break
                for line in standing_lines:
                    if line not in canonical_lines:
                        detail.append(
                            f"the row {_clip(line)} stands but "
                            "the declaration renders no such row"
                        )
                        break
                lines.append(
                    f"{AGENTS_REL}: the starter section's router "
                    "rows differ from the rows the declaration "
                    "renders — " + "; ".join(detail) + ". Re-run "
                    "`gameright setup starter` to rewrite its own "
                    "marked section in place. Nothing was written."
                )
                record("drifted", "route-surface-stale")

    # The rendered files themselves.
    for rel in sorted(expected):
        path = root_path / rel
        if not path.is_file():
            lines.append(
                f"No file at {rel} under {root_path} — the "
                f"declaration renders it ({why[rel]}). Run "
                "`gameright setup starter` to lay it down. "
                "Nothing was written."
            )
            record("missing", "route-surface-missing")
            continue
        rendered = expected[rel]
        standing_bytes = path.read_bytes()
        if rel in frame_paths:
            standing = standing_bytes.decode("utf-8", errors="replace")
            profile_name = next(
                profile.name
                for profile in profiles
                if any(path_rel == rel for path_rel, _w in profile.files)
            )
            rendered_head = _frame_head(rendered)
            standing_head = _frame_head(standing)
            if standing_head is None:
                lines.append(
                    f"{rel} is declared as the {profile_name} "
                    "profile's incorporation file, but the frame "
                    "the starter lays down is not standing there "
                    "— the file carries no owner-section marker. "
                    "Restore the frame by re-running "
                    "`gameright setup starter --force`, or take "
                    "the file out of the profile's declaration. "
                    "Nothing was written."
                )
                record("drifted", "route-surface-stale")
            elif rendered_head is not None and standing_head == rendered_head:
                lines.append(
                    f"{rel}: the frame's facts head matches the "
                    f"{profile_name} profile's declaration — "
                    "current (the owner section below the marker "
                    "is the project's and is not judged)."
                )
                record("current", "")
            else:
                lines.append(
                    f"{rel}: the frame's facts head differs from "
                    f"what the {profile_name} profile's "
                    "declaration renders (the owner section below "
                    "the marker is the project's and is not "
                    "judged). Bring the head back to the declared "
                    "facts, or change the declaration in "
                    "design/routes.yaml. Nothing was written."
                )
                record("drifted", "route-surface-stale")
            continue
        if standing_bytes == rendered.encode("utf-8"):
            lines.append(
                f"{rel} is what the declaration renders — current."
            )
            record("current", "")
        else:
            lines.append(
                f"{rel} differs from what the declaration "
                "renders: the declaration moved since it was "
                "written, the generating version moved, or the "
                "file was edited by hand. The starter never "
                "overwrites silently — merge by hand, or re-run "
                "`gameright setup starter --force` to replace "
                "it deliberately. Nothing was written."
            )
            record("drifted", "route-surface-stale")

    for rel, profile in _standing_leftovers(root_path, expected):
        lines.append(_leftover_line(rel, profile))
        record("leftover", "route-surface-leftover")

    fields: dict = {
        "declared": True,
        "routes": len(routes),
        "profiles": len(profiles),
        **counts,
    }
    if first_error is not None:
        return Found(
            lines=lines, status="FAIL",
            fields={**fields, "error": first_error},
        )
    return Found(lines=lines, status="PASS", fields=fields)


def _leftover_line(rel: str, profile: str | None) -> str:
    if profile is not None:
        return (
            f"{rel} carries the frame the starter laid down for "
            f"the {profile} profile, but the declaration renders "
            "no such file — the profile, or that file in its "
            "declaration, is no longer declared. Delete it by "
            "hand, or declare it again. Nothing was written."
        )
    return (
        f"{rel} stands in the tree, but the declaration renders "
        "no such file — the route or profile that rendered it "
        "is no longer declared. It stays starter-owned by its "
        "path family: delete it by hand, or declare the route "
        "or profile that renders it. Nothing was written."
    )
