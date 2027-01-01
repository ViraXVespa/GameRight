"""``gameright status packet``: a report-ready progress packet.

One run polls a pool of watched GitHub repos and writes one tight
JSON packet holding everything a coordinator needs to produce a
status report in Vira's format, without re-deriving any of it by
hand: per repo, the issues created and closed since the last run,
the issues still open, the PRs merged since the last run, the PRs
currently open (the stall-watching list), and — when the repo
carries a GameRight roadmap and a local checkout is configured —
the roadmap's progress (counted done/total and percent, the
holding pen, stretch state, and the deadline/pace read).

The "since the last run" windows are per **requester**: the tool's
only state is a watermark file mapping each (requester, repo) pair
to the instant its last successful read finished (issue #961: the
stamp rule, as the Author amended it — the stamp is taken when
the reading finishes, so consecutive windows tile exactly: the
next window opens where the last read's coverage ended, and the
since-last-report clock measures from the previous read's finish,
a true report-to-report interval). One agent's pull
never consumes another agent's delta. The anti-silent-loss rule:
a repo whose GitHub read fails does NOT advance its watermark —
the next run re-covers the gap — and a failed read never poisons
the other repos' sections. A requester's first run on a repo is a
**baseline**: it reports the current snapshot (open issues, open
PRs, roadmap) with empty delta lists, and deltas count from that
run on — the same baseline discipline the status-report format
itself keeps.

Configuration is optional and lives in the watching tree at
``design/status.yaml``, written in the routes.yaml subset
(:func:`gameright.core.found.parse_routes`): a default repo pool,
output mode and roadmap read source, named requester profiles
(each with its own pool, mode and read source), and a
``checkouts:`` map naming a local checkout per repo for the
checkout roadmap read. No config at all is fine — pass
``--repo`` for the pool. An empty pool is a plain-words refusal:
the tool never PASSes over an empty universe. The worked example
is ``CONFIG_EXAMPLE`` below: ``gameright status about`` prints
it, docs/status.md carries the same block, and a test runs it
through :func:`load_config`, so the discoverable shape cannot
drift from the shape the parser accepts (issue #170).

Output modes govern persistence only; the packet content is the
same. **Rolling** keeps one file, ``status-packet.json`` in the
watching tree, always holding the latest run. **Archive** keeps
one stamped file per run under ``status-packets/``, so
timer-driven runs leave a browsable trail. Watermarks live apart
from the packets, in ``design/status-watermarks.json`` — state
and output stay separate concerns.

Beside every written packet stands its **digest** (issue
#2723): the report's ordinary read — the clocks, the tool and
posture sections, per repo the counts, the door block and the
roadmap's headline figures, and the named exceptions — derived
whole from the packet by :func:`digest_for_packet` and written
next to it (``status-packet-digest.json`` in rolling mode, a
``-digest`` sibling in archive mode). The packet stands whole
as the record for the deep read; a coordinator's report reads
the digest.

The packet also carries its **two clocks** (issue #475), the
pair Vira's report format opens with. The deadline clock counts
down to the nearest future instant among the watch's declared
``deadlines:`` (a name → instant map in the config, layered like
the read source): no deadlines declared, or every one past, is
a named absence in the packet — never a fabricated zero. The
since-last-report clock measures from the requester's
pre-advance watermark — the previous read's finish, read before
this run moves it — and names that provenance; a requester's
first run is its baseline and carries the absence instead.
Beside the watermarks, the state remembers each repo's last-read
roadmap figures (``roadmaps`` in the same file, written from
state version 2; a version-1 state reads as an empty memory) —
the baseline the report renderer's Roadmap Progress delta
measures from. The state also carries each repo's **run stamp**
(issue #875, ``stamps`` in the same file, written from state
version 3; an earlier state reads as carrying no stamps): the
run time, the head identity the roadmap was read at, the
citation fingerprint the derivation stood on (each cited issue's
state, or *uncovered*), each cited item's derivation outcome,
the derivation entry as a whole, the run's board map, and the
section the run built. A later run whose probes find every one
of those inputs unchanged — the roadmap source identity, no
issue or PR record touched since the stamp, the repo's open
count, and the cited issues' states re-read directly — reuses
the stamped section instead of repeating the full read, and
names the stamp it reused (time + sha) on the packet's face; a
run that does read in full still reuses the stamped derivation
when the head and the citation fingerprint match the run's own.
A derivation failure stamps like any other outcome, so it is
paid once per change, not once per run. A probe that cannot
answer is *changed*, never *unchanged*: reuse stands only on
positive evidence, and a malformed stamp is no stamp. The packet also carries its **tool section**
(issue #566, ``gameright.core.statustool``): the running
package's own provenance, the per-repo discipline extended to
the tool itself — the version that produced the packet and,
where PyPI's current published figure could be read, its
distance from current as a named lag (a stated zero when
current), degrading to a named unknown when the figure could
not be read, never a fabricated zero. ``gameright status report``
(``gameright.core.statusreport``) renders the report itself from
one generated packet, the driver checkpoint's machine-lifted
Active Work block, and a bullets file. The report's run also
carries the block's entries into the packet build, which
cross-checks them against the boards it read and records the
verdicts as the packet's ``active_work`` section
(``gameright.core.statusactive``, issue #493).

Reads go through the `gh` CLI (the roadmap drift read's
discipline, mirrored): no `gh`, no network, or an unreadable repo
degrades that repo's section to a plain-words note inside the
packet — never a fabricated zero. The roadmap half reads the
repo's ``design/roadmap.yaml`` with the summary reader below: a
small subset scan that mirrors the roadmap model's own counting
rules (the plan is what counts; stretch joins the counts only in
the stretch phase; the pen never counts). Core cannot import the
doc toolset, so the reader stands on its own; a source outside
the subset it understands degrades the roadmap section to a
note, never a crash and never a guessed count.

Where the roadmap text comes from is the watch's **read source**
(issue #216): ``checkout`` (the default) reads the local checkout
named in ``checkouts:``; ``github`` reads the file from the
repo's default branch on GitHub, through the same `gh` seam as
the issue/PR reads — one parser, two transports. ``db`` (issue
#1845) reads the window counts, the roadmap text, and the door
map from the signal domain's prepared views on PostgreSQL. A
db read that cannot answer fails named and does not fall back
to a stamp or to either of the other transports. The source is
chosen per watch (the config's ``read:``, a requester profile's,
or ``--read`` for one run), with a per-repo map form at the top
level for mixed pools. A read section carries its provenance —
for a checkout, the git HEAD it was read at, the branch, and
whether the roadmap file itself has uncommitted changes, so a
stale copy wired into ``checkouts:`` is visible in the packet
itself (issue #171); for GitHub, the ref and blob sha the API
returned — so which copy was read is never an assumption behind
the packet. A plain folder without git reads as unversioned, and
a failed probe degrades the provenance to unknown, never the
section with it. A failed GitHub roadmap read is a failed read
in the watermark sense too: the repo's section degrades to a
note and its watermark does not advance, so the next run
re-covers the window.

MCP classification (see ``gameright.core.mcp.ACCESS``): a packet
run is a **write** — it writes the packet file and moves
watermarks — except a ``--dry-run`` run, which writes nothing and
classifies as a read. A report run is a write the same way: it
generates a packet.

The route carries its own precondition (GR #3038,
``statuspacket.treecheck``): run in the no-install form, the
packet's code is the coupled checkout's, and a stale or dirty
tree would silently freeze the packet — its watermarks advancing
over a frozen world reported as current. The handler therefore
checks the checkout holding the running code before the build's
first read: the tree must stand at its recorded ``origin/main``,
clean, or the run refuses in plain words naming which, writing
nothing and moving no watermark. The gate stands in the handler,
not in :func:`build_packet` — the build's other callers stand in
trees whose ordinary state is a branch, and the standing flow
runs this command first. A packaged install has no coupled tree;
the tool section's version-and-lag is that form's provenance.
"""
from __future__ import annotations
from ..found import (
    Found,
    _content_line,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _root,
    _yaml_scalar,
    parse_routes,
)
from .about import (
    CONFIG_EXAMPLE,
    about_lines,
)
from .citations import (
    _derivation_words,
    _github_words,
    _provenance_words,
)
from .config import load_config
from .configkeys import (
    ARCHIVE_DIR_REL,
    CLAIMS_FORMS,
    CLAIMS_MODES,
    CONFIG_REL,
    Config,
    DEFAULT_CLAIMS_FORM,
    DEFAULT_CLAIMS_MODE,
    DEFAULT_READ,
    DEFAULT_REQUESTER,
    DEFAULT_SIGNAL_MODE,
    DIGEST_KIND,
    DIGEST_VERSION,
    MECHANISM_KINDS,
    MODES,
    PACKET_KIND,
    PACKET_VERSION,
    Profile,
    READ_SOURCES,
    REPO_RE,
    ROLLING_REL,
    SIGNAL_MODES,
    STATE_REL,
    _hhmmss,
    _iso,
    _parse_deadline,
    _parse_ts,
)
from .configparse import is_path_entry
from .dbrecords import DbReadError
from .digest import digest_for_packet
from .packet import (
    build_packet,
    packet,
)
from .roadmap import roadmap_summary
from .roadmapgithub import (
    ROADMAP_REPO_PATH,
    _roadmap_section,
)
from .roadmapparse import _ROADMAP_GROUP_KEYS, _ROADMAP_ITEM_KEYS, _ROADMAP_SCALARS, _ROADMAP_SECTIONS
from .roadmapitems import _checkout_provenance, roadmap_item_states
from .roadmapread import (
    _entries,
    _read_repo,
)
from .state import (
    load_stamps,
    load_state,
    load_watermarks,
    save_state,
    save_watermarks,
)
from .watch import (
    Watch,
    resolve_watch,
)
