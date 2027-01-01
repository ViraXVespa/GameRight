"""The status packet's door axis (issue #1228, plan step
8's code half): each repo section's counts, resolved by
door as well as by repo.

The packet carried, per repo, issue counts, PR counts, a
read window, roadmap figures and notes — and no count was
readable by door, so the surface the Author reads could
not show work the way the work is addressed. This module
is the axis: it derives an address for every work line the
packet carries, from the repo's own map — the same
``design/routes.yaml`` + ``design/code-map.md`` the rest
of the system resolves against — and counts the section's
work under those addresses. It lives in core, beside the
packet, and reads the map in core's own hand, exactly as
prove's doorjoin reads the join in prove's: the packages
carry no sideways dependency, each reads the one declared
map.

**The witnesses.** An address is derived, never guessed,
from the two witnesses the house's derivation grammar
(``gameright doc roadmap``'s row and door axes) sanctions,
in the form the packet's own reads can see:

- **An issue's record.** The derivation record standing
  in the issue's body — the birth form, the first record
  the text carries, in the settled grammar: ``Row
  (predicted): <row>`` names a code-map row, and the
  declared row→door join (a door's ``systems:`` list in
  routes.yaml) names its door; ``Row: none —
  door:<name>`` names a door outright, judged against the
  map's declared doors; ``Row: none — <reason>`` names an
  exception class (``programme``, a miss reason), which
  stands as the line's area, counted under its class,
  never as a guessed door. A record naming a row the
  code-map does not declare, or a door routes.yaml does
  not declare, is a **miss**: the line stands unaddressed
  and the miss is listed on the axis, naming the issue
  and what it named — a correctable defect on the issue,
  surfaced, not smoothed over. Records standing only in
  an issue's comments are the claims read's witnesses,
  not this read's: the packet's list read carries bodies,
  so a body with no record is unaddressed here even when
  a comment carries one.
- **A PR's files.** The measured witness: each file
  votes for the code-map row(s) whose ticks cover it; the
  primary row holds the majority (ties break by slug, so
  the answer is stable), and the join names its door.
  Where no file maps to a row, a door whose own doc
  stands in the file list names the door directly (the
  first by name — a door routes exactly one doc, so there
  is no majority to take). A PR with neither witness
  stands unaddressed.

The address a line carries is its **door**. The whole
``door.job`` stands where a witness names a job the door
carries; no witness in these reads names one for an issue
or a PR, so lines carry the door alone — prove's verdict
form exactly (the door alone where the joined door
carries no job for the work). Every address the axis
prints is checked against the repo's map at the read, so
each one resolves through ``gameright look route`` in
that repo's tree.

**The partition.** Every counted line lands in exactly
one bucket: a door's counts, an exception class's counts,
or the unaddressed counts — the buckets sum to the
section's own counts, never a double count and never a
silent drop. A row the map declares **doorless** counts
under the exception class ``doorless`` (the declared
no-door decision, named, not hidden in unaddressed); a
row with no join decision at all stands unaddressed —
the join's undecided rows are the map check's findings
to name, and this axis does not guess past them. A repo
carrying routes but no code-map (the game tree's shape)
derives door records and doc-file doors, and its row
records stand unaddressed: with no code-map there are no
declared rows to judge a record against, so none is
called a miss.

**Degradation.** The axis is additive: its failure never
fails the repo's read and never holds a watermark. A repo
GitHub (or its checkout) shows carrying no routes.yaml
carries no axis and no note — it simply has no map. A map
read that fails, or a routes file that cannot be parsed,
earns a note on the section naming why, and no axis. The
axis carries its map's provenance (the transport and the
blob shas, or the checkout it read), so which copy of the
map the addresses were derived from is part of the
packet, not an assumption behind it.
"""
from __future__ import annotations
from .axis import (
    FIELDS,  # noqa: F401
    axis_clause,  # noqa: F401
    build_axis,  # noqa: F401
    section_axis,  # noqa: F401
)
from .buckets import (
    issue_bucket,  # noqa: F401
    pr_bucket,  # noqa: F401
)
from .maps import (
    CODEMAP_REPO_PATH,  # noqa: F401
    DoorMap,  # noqa: F401
    ROUTES_REPO_PATH,  # noqa: F401
    Row,  # noqa: F401
    parse_codemap,  # noqa: F401
    parse_record,  # noqa: F401
)
from .reads import (
    DESIGN_INSTANCE_REPO,  # noqa: F401
    read_map_checkout,  # noqa: F401
    read_map_database,  # noqa: F401
    read_map_github,  # noqa: F401
    read_routes_database,  # noqa: F401
)
