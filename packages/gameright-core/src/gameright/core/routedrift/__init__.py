"""The route drift check: ``gameright setup starter --check``
(issue #557, slice S3).

The starter renders a tree's agent-facing route files from the
declaration under the boot section of design/routes.yaml
(slice S2): one ``protocol/route-<route>.md`` per route, one
``protocol/agent-<profile>-setup.md`` per agent profile (a
human profile's ``protocol/operator-<profile>.md`` instead,
issue #950), a frame at
each incorporation path a profile declares, the placed skills
a profile's skills placement renders (issue #947 — whole
renderings, compared by their bytes, and found as leftovers
by the claim of origin in their provenance comment), the
Refactorer constitution when a Cloud-preset route is
declared, and the router rows those declarations add inside
the AGENTS.md starter section. This module is the audit the
design's §3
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

Two scoping rules, both from the design: **a frame is
compared by its facts head only** (the owner section below
the marker is the project's, written by hand — judging it
would report every filled-in frame as drift forever; a
frame whose marker is gone is drifted), and **the AGENTS.md
surface is the section's route-derived lines** (the whole
section renders from plan facts beyond the declaration,
which a declaration-only read cannot re-derive; the rest of
the section is the lay-down's compare-before-write business,
as the design assigns it). The standing-surface readers
(frame heads, the section's route lines, the leftover scan)
live in routestanding.py, with the rules stated there.

A tree that declares no routes or profiles gets the plain
statement of that fact and an INFO verdict — never a vacuous
pass over surfaces it never claimed. If route-family files
stand anyway, they are leftovers and the read fails on them:
an undeclared tree with the family's files standing is drift,
not emptiness.
"""
from __future__ import annotations
from .check_route_drift import check_route_drift  # noqa: F401
from .routes_rel import (
    REFACTORER_REL,  # noqa: F401
    ROUTES_REL,  # noqa: F401
)
