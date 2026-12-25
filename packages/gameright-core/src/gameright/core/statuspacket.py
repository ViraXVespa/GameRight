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
"""
from __future__ import annotations

import base64
import copy
import hashlib
import json
import math
import os
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import scenarioprofile
from .found import (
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
from .doclayout import tree_path

CONFIG_REL = "design/status.yaml"
STATE_REL = "design/status-watermarks.json"
ROLLING_REL = "status-packet.json"
ARCHIVE_DIR_REL = "status-packets"
PACKET_KIND = "gameright-status-packet"
PACKET_VERSION = 1
MODES = ("rolling", "archive")
READ_SOURCES = ("checkout", "github", "db")
DEFAULT_READ = "checkout"
DEFAULT_REQUESTER = "default"
REPO_RE = re.compile(r"[^/\s]+/[^/\s]+$")
# The mechanism kinds the checkpoint mechanism gate
# (``gameright.core.statusmechanism``, issue #505) knows how to
# stand behind: each kind a step can name, and each resolved
# against a substrate the watch declares under ``mechanisms:``
# — or named unverified when it declares none.
MECHANISM_KINDS = ("queue", "cron", "worker")
# The signal gate's modes (``gameright.core.statussignal``,
# issue #526): shadow advises and never binds, binding
# makes the printed signal text the signal. Undeclared,
# the gate runs in shadow — the design's landing
# discipline (shadow first, binding only by declaration)
# is the default, not a step anyone must remember.
SIGNAL_MODES = ("shadow", "binding")
DEFAULT_SIGNAL_MODE = "shadow"
# The claims ledger's per-repo modes (issue #680): ``read``
# is the ledger's standing behaviour — the board is read
# and gated — and ``off`` is a declaration that the board
# is not read at all: the ledger and claims-check skip it,
# and the packet names it off, never silently absent. A
# repo with no mode declared stands at ``read`` — the
# declaration's absence never changes a board's treatment.
# The mode governs the house's reading, never the act of
# claiming: a §3 claim comment on an off board is still a
# comment, and only the protocol's own discipline governs
# the act.
CLAIMS_MODES = ("read", "off")
DEFAULT_CLAIMS_MODE = "read"
# The claims forms (issue #1460): how a board carries its
# claims. ``comment`` is the standing form — the §3 grammar
# in the issue's comments, with the `claimed`/`active`
# label pair as its board cache. ``assignment`` is the
# form the Author directed (2026-12-19): the holding state
# stands in the issue's assignment field, and the holder's
# identity stands in the signal journal's claim
# derivation, effected programmatically by the journal
# event that triggers the work (GR #1729). A repo
# with no form declared stands at ``comment`` — the
# declaration's absence never changes a board's treatment,
# and a board's form is the board's own: DepthDriver's
# label-and-comment discipline (its #2472) is a comment
# board's standing, not this family's to move.
CLAIMS_FORMS = ("comment", "assignment")
DEFAULT_CLAIMS_FORM = "comment"
_CONFIG_KEYS = (
    "mode", "read", "db", "repos", "requesters", "checkouts",
    "deadlines", "checkpoint", "bullets", "mechanisms", "gates",
    "dispatch", "signal", "claims", "decisions", "landing",
    "receipts", "claims_mode", "claims_form", "claims_journal",
    "seat_spans",
)
_PROFILE_KEYS = (
    "mode", "repos", "read", "db", "deadlines", "checkpoint", "bullets",
    "mechanisms", "gates", "dispatch", "signal", "claims", "decisions",
    "landing", "receipts", "claims_mode", "claims_form",
    "claims_journal", "seat_spans",
)


# ---------------------------------------------------------------------------
# the gh seam and the git probes come from gameright.core.found
# (issue #288): one `gh` call's stdout, or None on any failure, and
# read-only git probes whose failure degrades the provenance to
# unknown — callers degrade, never crash, never fail the packet.
# The packet's probes keep their 30-second fuse via _git's timeout
# parameter at the call sites in _provenance below.
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# time — gh answers ISO-8601 UTC; watermarks are stored the same way.
# ---------------------------------------------------------------------------


def _iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_ts(text: object) -> datetime | None:
    if not isinstance(text, str) or not text.strip():
        return None
    try:
        moment = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment


def _parse_deadline(text: object) -> datetime | None:
    """One declared deadline instant, or None when the text does
    not name one unambiguously. Two shapes name an instant:
    ISO-8601 carrying its own offset (``2027-01-01T00:00:00-06:00``,
    or a ``Z``), and a local time followed by its IANA zone name
    (``2027-01-01 00:00 America/Chicago``). A bare local time
    names no instant — two readers in two zones would count down
    to different moments — so it does not parse, and the config
    read names the accepted shapes instead of guessing."""
    if not isinstance(text, str) or not text.strip():
        return None
    text = text.strip()
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        moment = None
    if moment is not None and moment.tzinfo is not None:
        return moment
    head, sep, zone_name = text.rpartition(" ")
    if sep and "/" in zone_name:
        try:
            zone = ZoneInfo(zone_name)
        except (KeyError, ValueError):
            return None
        try:
            local = datetime.fromisoformat(head)
        except ValueError:
            return None
        if local.tzinfo is None:
            return local.replace(tzinfo=zone)
        return local
    return None


def _hhmmss(seconds: int) -> str:
    """An elapsed span in the report format's clock shape,
    ``hh:mm:ss``: minutes and seconds zero-padded to two digits,
    the hours zero-padded to two and unbounded above them — a
    448-hour countdown prints ``448:00:00``, never a wrapped
    day count."""
    seconds = int(seconds)
    sign = "-" if seconds < 0 else ""
    hours, rem = divmod(abs(seconds), 3600)
    minutes, secs = divmod(rem, 60)
    return f"{sign}{hours:02d}:{minutes:02d}:{secs:02d}"


# ---------------------------------------------------------------------------
# the config — design/status.yaml in the routes subset.
# ---------------------------------------------------------------------------


@dataclass
class Profile:
    mode: str = ""
    repos: list[str] = field(default_factory=list)
    read: str = ""
    db_deployment: str = ""
    deadlines: dict[str, str] = field(default_factory=dict)
    checkpoint: str = ""
    bullets: str = ""
    mechanisms: dict[str, str] = field(default_factory=dict)
    gates: str = ""
    dispatch: str = ""
    signal_mode: str = ""
    claims: list[str] = field(default_factory=list)
    decisions: str = ""
    landing: str = ""
    receipts: list[str] = field(default_factory=list)
    claims_mode: str = ""
    claims_form: str = ""
    claims_journal: dict = field(default_factory=dict)
    seat_spans: str = ""


@dataclass
class Config:
    mode: str = ""
    repos: list[str] = field(default_factory=list)
    requesters: dict[str, Profile] = field(default_factory=dict)
    checkouts: dict[str, str] = field(default_factory=dict)
    read: str = ""
    read_repos: dict[str, str] = field(default_factory=dict)
    db_deployment: str = ""
    deadlines: dict[str, str] = field(default_factory=dict)
    checkpoint: str = ""
    bullets: str = ""
    mechanisms: dict[str, str] = field(default_factory=dict)
    gates: str = ""
    dispatch: str = ""
    signal_mode: str = ""
    claims: list[str] = field(default_factory=list)
    decisions: str = ""
    landing: str = ""
    receipts: list[str] = field(default_factory=list)
    claims_mode: str = ""
    claims_form: str = ""
    claims_journal: dict = field(default_factory=dict)
    seat_spans: str = ""
    claims_modes: dict[str, str] = field(default_factory=dict)
    claims_forms: dict[str, str] = field(default_factory=dict)


def is_path_entry(entry: str) -> bool:
    """A pool entry naming a local tree instead of a repo
    (issue #944): it opens with a path marker (``/``, ``~``,
    ``./``, ``../``) or carries more path segments than a
    slug's one slash. A path entry has no GitHub board
    behind it — its board-derived sections read
    unmeasured-by-posture, and its gauges read from the
    tree at the path."""
    return (
        entry.startswith(("/", "~", "./", "../"))
        or entry.count("/") != 1
    )


def _repo_list(raw: object, where: str, problems: list[str]) -> list[str]:
    """A pool of repos from the parsed config: a list of owner/name
    strings, or path entries naming local trees (issue #944).
    Any other shape is a problem in plain words."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        problems.append(
            f"{where} must be a list of repos, one `- owner/name` line "
            f"each (or a flow list, [owner/name, ...]), not {raw!r}"
        )
        return []
    repos: list[str] = []
    for entry in raw:
        if not isinstance(entry, str) or not entry.strip() or any(
            ch.isspace() for ch in entry.strip()
        ) or (
            not REPO_RE.fullmatch(entry.strip())
            and not is_path_entry(entry.strip())
        ):
            problems.append(
                f"{where} names {entry!r}; a repo is owner/name "
                "(e.g. ViraXVespa/GameRight), or a path to a local "
                "tree (e.g. ../DepthDriver) for a tree with no "
                "GitHub home"
            )
            continue
        if entry.strip() not in repos:
            repos.append(entry.strip())
    return repos


def _mode(raw: object, where: str, problems: list[str]) -> str:
    if raw is None:
        return ""
    if not isinstance(raw, str) or raw.strip() not in MODES:
        problems.append(
            f"{where} is {raw!r}; the output modes are "
            f"{' and '.join(MODES)}"
        )
        return ""
    return raw.strip()


def _read_source(raw: object, where: str, problems: list[str]) -> str:
    """One read-source value: ``checkout``, ``github``, or
    ``db``, or a plain-words problem naming them."""
    if raw is None:
        return ""
    if not isinstance(raw, str) or raw.strip() not in READ_SOURCES:
        problems.append(
            f"{where} is {raw!r}; the roadmap read sources are "
            f"{', '.join(READ_SOURCES)} — checkout reads the "
            "local copy named in checkouts:, github reads the "
            "repo's default branch on GitHub, db reads the "
            "signal domain's prepared views on PostgreSQL"
        )
        return ""
    return raw.strip()


def _read_setting(
    raw: object, config: Config, problems: list[str]
) -> None:
    """The top-level ``read:`` setting: a scalar naming the source
    for every repo, or a map — ``default:`` plus one entry per
    repo it overrides — for a mixed pool (the per-repo shape
    ``checkouts:`` already establishes in this config)."""
    if raw is None:
        return
    if isinstance(raw, str):
        config.read = _read_source(raw, f"{CONFIG_REL} read", problems)
        return
    if not isinstance(raw, dict):
        problems.append(
            f"{CONFIG_REL} read must be a read source "
            f"({' or '.join(READ_SOURCES)}), or a mapping with a "
            "default: entry and one entry per repo it overrides, "
            f"not {raw!r}"
        )
        return
    for key, value in raw.items():
        source = _read_source(
            value, f"{CONFIG_REL} read for {key!r}", problems
        )
        if not source:
            continue
        if key == "default":
            config.read = source
        elif REPO_RE.fullmatch(str(key)):
            config.read_repos[str(key)] = source
        else:
            problems.append(
                f"{CONFIG_REL} read names {key!r}; a read map's "
                "keys are `default` or a repo (owner/name)"
            )


def _db_setting(raw: object, where: str, problems: list[str]) -> str:
    """The ``db:`` setting (issue #1845): a mapping whose
    one key, ``deployment``, names the signal deployment
    directory. The packet reads the domain database that
    deployment declares. The connection string never
    stands in the config."""
    if raw is None:
        return ""
    if not isinstance(raw, dict):
        problems.append(
            f"{where} must be a mapping carrying deployment: "
            f"(the signal deployment directory), not {raw!r}"
        )
        return ""
    for key in raw:
        if key != "deployment":
            problems.append(
                f"{where} names unknown key {key!r} — a db "
                "read declares only deployment. The database "
                "connection string does not stand in this file"
            )
    deployment = raw.get("deployment")
    if not isinstance(deployment, str) or not deployment.strip():
        problems.append(
            f"{where} deployment is {deployment!r}; it is the "
            "path of the signal deployment directory"
        )
        return ""
    return deployment.strip()


def _claims_mode_value(
    raw: object, where: str, problems: list[str]
) -> str:
    """One claims-mode value: ``read`` or ``off``, or a
    plain-words problem naming both."""
    if raw is None:
        return ""
    if not isinstance(raw, str) or raw.strip() not in CLAIMS_MODES:
        problems.append(
            f"{where} is {raw!r}; the claims modes are "
            f"{' and '.join(CLAIMS_MODES)} — read reads and "
            "gates the board, off skips it and names it off "
            "in the packet"
        )
        return ""
    return raw.strip()


def _claims_mode_setting(
    raw: object, config: Config, problems: list[str]
) -> None:
    """The top-level ``claims_mode:`` setting: a scalar naming
    the mode for every repo, or a map — ``default:`` plus one
    entry per repo it overrides — for a mixed pool (the
    per-repo shape the ``read:`` setting already establishes
    in this config)."""
    if raw is None:
        return
    if isinstance(raw, str):
        config.claims_mode = _claims_mode_value(
            raw, f"{CONFIG_REL} claims_mode", problems
        )
        return
    if not isinstance(raw, dict):
        problems.append(
            f"{CONFIG_REL} claims_mode must be a claims mode "
            f"({' or '.join(CLAIMS_MODES)}), or a mapping with "
            "a default: entry and one entry per repo it "
            f"overrides, not {raw!r}"
        )
        return
    for key, value in raw.items():
        mode = _claims_mode_value(
            value, f"{CONFIG_REL} claims_mode for {key!r}", problems
        )
        if not mode:
            continue
        if key == "default":
            config.claims_mode = mode
        elif REPO_RE.fullmatch(str(key)):
            config.claims_modes[str(key)] = mode
        else:
            problems.append(
                f"{CONFIG_REL} claims_mode names {key!r}; a "
                "claims_mode map's keys are `default` or a "
                "repo (owner/name)"
            )


def _claims_form_value(
    raw: object, where: str, problems: list[str]
) -> str:
    """One claims-form value: ``comment`` or ``assignment``,
    or a plain-words problem naming both."""
    if raw is None:
        return ""
    if not isinstance(raw, str) or raw.strip() not in CLAIMS_FORMS:
        problems.append(
            f"{where} is {raw!r}; the claims forms are "
            f"{' and '.join(CLAIMS_FORMS)} — comment carries "
            "claims in the §3 grammar in the issue's "
            "comments, assignment carries the holding state "
            "in the issue's assignment field with the holder "
            "named in the journal's claim derivation "
            "(issue #1460, GR #1729)"
        )
        return ""
    return raw.strip()


def _claims_form_setting(
    raw: object, config: Config, problems: list[str]
) -> None:
    """The top-level ``claims_form:`` setting, in the
    claims_mode setting's shape: a scalar naming the form
    for every repo, or a map — ``default:`` plus one entry
    per repo it overrides."""
    if raw is None:
        return
    if isinstance(raw, str):
        config.claims_form = _claims_form_value(
            raw, f"{CONFIG_REL} claims_form", problems
        )
        return
    if not isinstance(raw, dict):
        problems.append(
            f"{CONFIG_REL} claims_form must be a claims form "
            f"({' or '.join(CLAIMS_FORMS)}), or a mapping with "
            "a default: entry and one entry per repo it "
            f"overrides, not {raw!r}"
        )
        return
    for key, value in raw.items():
        form = _claims_form_value(
            value, f"{CONFIG_REL} claims_form for {key!r}", problems
        )
        if not form:
            continue
        if key == "default":
            config.claims_form = form
        elif REPO_RE.fullmatch(str(key)):
            config.claims_forms[str(key)] = form
        else:
            problems.append(
                f"{CONFIG_REL} claims_form names {key!r}; a "
                "claims_form map's keys are `default` or a "
                "repo (owner/name)"
            )


def _claims_journal_setting(
    raw: object, where: str, problems: list[str]
) -> dict:
    """The ``claims_journal:`` setting (issue #1460): the
    signal journal leg the assignment form's claim acts
    append their claim events through and the ledger reads
    them from — a mapping with ``url:`` (the deployment's
    publish door, its base URL) and ``actor:`` (the name
    the door's token authenticates). The token itself
    never stands in the config: it rides the run's
    environment (``GAMERIGHT_CLAIMS_JOURNAL_TOKEN``), as a
    credential belongs there and not in a file the tree
    carries. An empty mapping declares no journal."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        problems.append(
            f"{where} must be a mapping with url: and "
            f"actor: entries naming the journal's publish "
            f"door, not {raw!r}"
        )
        return {}
    journal: dict = {}
    for key in raw:
        if key not in ("url", "actor"):
            problems.append(
                f"{where} names unknown key {key!r} — a "
                "claims journal declares only url and actor"
            )
    url = raw.get("url")
    if not isinstance(url, str) or not url.strip().startswith(
        ("http://", "https://")
    ):
        problems.append(
            f"{where} url is {url!r}; the journal's publish "
            "door is named by its base URL (http:// or "
            "https://)"
        )
    else:
        journal["url"] = url.strip().rstrip("/")
    actor = raw.get("actor")
    if not isinstance(actor, str) or not actor.strip():
        problems.append(
            f"{where} actor is {actor!r}; the actor is the "
            "name the publish door's token authenticates"
        )
    else:
        journal["actor"] = actor.strip()
    return journal if len(journal) == 2 else {}


def _deadline_map(
    raw: object, where: str, problems: list[str]
) -> dict[str, str]:
    """A ``deadlines:`` setting: a mapping of deadline name to
    the instant it falls at. Every value is validated here, by
    :func:`_parse_deadline`, so an instant the countdown cannot
    stand on is a config problem in plain words — named at load,
    never discovered at packet time."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        problems.append(
            f"{where} must be a mapping of deadline name to its "
            f"instant, one `name: instant` line each, not {raw!r}"
        )
        return {}
    deadlines: dict[str, str] = {}
    for name, value in raw.items():
        name = str(name).strip()
        if not name:
            problems.append(f"{where} names a deadline with no name")
            continue
        if not isinstance(value, str) or _parse_deadline(value) is None:
            problems.append(
                f"{where} deadline {name!r} is {value!r}; an instant "
                "is ISO-8601 with its UTC offset "
                "(2027-01-01T00:00:00-06:00) or a local time with "
                "its IANA zone named after it "
                "(2027-01-01 00:00 America/Chicago)"
            )
            continue
        deadlines[name] = value.strip()
    return deadlines


def _path_setting(raw: object, where: str, problems: list[str]) -> str:
    """A single path setting (``checkpoint:`` / ``bullets:``):
    a non-empty string, or a plain-words problem."""
    if raw is None:
        return ""
    if not isinstance(raw, str) or not raw.strip():
        problems.append(f"{where} must be a path, not {raw!r}")
        return ""
    return raw.strip()


def _mechanism_map(
    raw: object, where: str, problems: list[str]
) -> dict[str, str]:
    """A ``mechanisms:`` setting: a mapping of mechanism kind
    to the command that reads that kind's substrate for the
    checkpoint mechanism gate (issue #505) — the laptop
    queue's status command under ``queue``, a cron listing
    under ``cron``, a running-worker listing under
    ``worker``. A kind the gate does not know, or a command
    that is not a non-empty string, is a config problem in
    plain words: a substrate declared in a shape the gate
    cannot run would read as silence at check time, and
    silence is exactly what the gate exists to refuse."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        problems.append(
            f"{where} must be a mapping of mechanism kind to "
            f"the command that reads its substrate, one "
            f"`kind: command` line each, not {raw!r}"
        )
        return {}
    mechanisms: dict[str, str] = {}
    for kind, command in raw.items():
        kind = str(kind).strip()
        if kind not in MECHANISM_KINDS:
            problems.append(
                f"{where} names mechanism kind {kind!r}; the "
                f"kinds the gate can stand behind are "
                f"{', '.join(MECHANISM_KINDS)}"
            )
            continue
        if not isinstance(command, str) or not command.strip():
            problems.append(
                f"{where} mechanism {kind!r} is {command!r}; "
                "a mechanism declares the command that reads "
                "its substrate (for the queue, its status "
                "command; for cron and worker, a command "
                "printing the live set, one entry per line)"
            )
            continue
        mechanisms[kind] = command.strip()
    return mechanisms


def _signal_setting(raw: object, where: str, problems: list[str]) -> str:
    """A ``signal:`` setting: a mapping carrying one key,
    ``mode``, whose value is one of the signal gate's
    modes (``shadow`` or ``binding``). Returns the mode,
    or "" when the level declares none. Any other shape
    is a problem in plain words: the setting decides
    whether a go-signal binds, so a value the gate cannot
    read must never default silently — least of all to
    binding."""
    if raw is None:
        return ""
    if not isinstance(raw, dict):
        problems.append(
            f"{where} must be a mapping carrying mode: "
            f"({' or '.join(SIGNAL_MODES)}), not {raw!r}"
        )
        return ""
    for key in raw:
        if key != "mode":
            problems.append(
                f"{where} names unknown key {key!r} — a signal "
                "setting declares only mode"
            )
    mode = raw.get("mode")
    if mode is None:
        return ""
    if not isinstance(mode, str) or mode.strip() not in SIGNAL_MODES:
        problems.append(
            f"{where} mode is {mode!r}; the signal modes are "
            f"{' and '.join(SIGNAL_MODES)} — shadow advises and "
            "never binds, binding makes the printed signal text "
            "the signal"
        )
        return ""
    return mode.strip()


def _path_list(raw: object, where: str, problems: list[str]) -> list[str]:
    """A list of paths from the parsed config: a list of
    non-empty strings (the ``claims:`` sources the
    verify check reads; the ``receipts:`` sources the
    bullets gather reads). Any other shape is a problem
    in plain words."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        problems.append(
            f"{where} must be a list of paths, one `- <path>` "
            f"line each (or a flow list), not {raw!r}"
        )
        return []
    paths: list[str] = []
    for entry in raw:
        if not isinstance(entry, str) or not entry.strip():
            problems.append(
                f"{where} names {entry!r}; a source is a path "
                "to a file that carries its records"
            )
            continue
        if entry.strip() not in paths:
            paths.append(entry.strip())
    return paths


def _report_settings(
    raw: dict, where: str, problems: list[str]
) -> tuple[dict[str, str], str, str, dict[str, str], str, str, str, list[str], str, str, list[str], str]:
    """The report wiring one config level declares: its
    (deadlines, checkpoint, bullets, mechanisms, gates,
    dispatch, signal mode, claims sources, decisions,
    landing declaration path, receipts batch sources,
    seat-span store path), each parsed by the same
    helpers at the top level and inside a profile, so
    the two levels can never drift into different
    shapes."""
    return (
        _deadline_map(raw.get("deadlines"), f"{where} deadlines", problems),
        _path_setting(raw.get("checkpoint"), f"{where} checkpoint", problems),
        _path_setting(raw.get("bullets"), f"{where} bullets", problems),
        _mechanism_map(raw.get("mechanisms"), f"{where} mechanisms", problems),
        _path_setting(raw.get("gates"), f"{where} gates", problems),
        _path_setting(raw.get("dispatch"), f"{where} dispatch", problems),
        _signal_setting(raw.get("signal"), f"{where} signal", problems),
        _path_list(raw.get("claims"), f"{where} claims", problems),
        _path_setting(raw.get("decisions"), f"{where} decisions", problems),
        _path_setting(raw.get("landing"), f"{where} landing", problems),
        _path_list(raw.get("receipts"), f"{where} receipts", problems),
        _path_setting(raw.get("seat_spans"), f"{where} seat spans", problems),
    )


def load_config(root: Path) -> tuple[Config, list[str]]:
    """(config, problems) for the tree's design/status.yaml.

    An absent file is an empty config, not a problem — profiles are
    a layer over the simple case. A present file whose shape the
    subset cannot carry, or whose values are not what the keys
    mean, comes back as problems in plain words: the config is the
    one input the watch stands on, so a broken one is reported,
    never silently defaulted past."""
    config = Config()
    path = tree_path(root, CONFIG_REL)
    if not path.exists():
        return config, []
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return config, [f"{CONFIG_REL} cannot be read as UTF-8 text"]
    data = parse_routes(text)
    problems: list[str] = []
    if not isinstance(data, dict):
        return config, [f"{CONFIG_REL} must be a mapping of settings, not a list"]
    for key in data:
        if key not in _CONFIG_KEYS:
            problems.append(
                f"{CONFIG_REL} names unknown key {key!r} — a status "
                f"config declares only {', '.join(_CONFIG_KEYS)}"
            )
    config.mode = _mode(data.get("mode"), f"{CONFIG_REL} mode", problems)
    _read_setting(data.get("read"), config, problems)
    config.db_deployment = _db_setting(
        data.get("db"), f"{CONFIG_REL} db", problems
    )
    _claims_mode_setting(data.get("claims_mode"), config, problems)
    _claims_form_setting(data.get("claims_form"), config, problems)
    config.claims_journal = _claims_journal_setting(
        data.get("claims_journal"),
        f"{CONFIG_REL} claims_journal",
        problems,
    )
    config.repos = _repo_list(data.get("repos"), f"{CONFIG_REL} repos", problems)
    (
        config.deadlines,
        config.checkpoint,
        config.bullets,
        config.mechanisms,
        config.gates,
        config.dispatch,
        config.signal_mode,
        config.claims,
        config.decisions,
        config.landing,
        config.receipts,
        config.seat_spans,
    ) = _report_settings(data, CONFIG_REL, problems)
    raw_profiles = data.get("requesters")
    if raw_profiles is not None:
        if not isinstance(raw_profiles, dict):
            problems.append(
                f"{CONFIG_REL} requesters must be a mapping of "
                "requester name to its profile (mode, repos)"
            )
        else:
            for name, raw_profile in raw_profiles.items():
                profile = Profile()
                if not isinstance(raw_profile, dict):
                    problems.append(
                        f"{CONFIG_REL} requester {name!r} must be a "
                        "mapping with mode, repos and/or read"
                    )
                else:
                    for key in raw_profile:
                        if key not in _PROFILE_KEYS:
                            problems.append(
                                f"{CONFIG_REL} requester {name!r} names "
                                f"unknown key {key!r} — a profile declares "
                                f"only {', '.join(_PROFILE_KEYS)}"
                            )
                    profile.mode = _mode(
                        raw_profile.get("mode"),
                        f"{CONFIG_REL} requester {name!r} mode",
                        problems,
                    )
                    raw_read = raw_profile.get("read")
                    if isinstance(raw_read, dict):
                        problems.append(
                            f"{CONFIG_REL} requester {name!r} read is "
                            "a mapping; a profile names one read "
                            "source for its whole pool — per-repo "
                            "read sources live in the top-level "
                            "read: map"
                        )
                    else:
                        profile.read = _read_source(
                            raw_read,
                            f"{CONFIG_REL} requester {name!r} read",
                            problems,
                        )
                    profile.db_deployment = _db_setting(
                        raw_profile.get("db"),
                        f"{CONFIG_REL} requester {name!r} db",
                        problems,
                    )
                    raw_claims_mode = raw_profile.get("claims_mode")
                    if isinstance(raw_claims_mode, dict):
                        problems.append(
                            f"{CONFIG_REL} requester {name!r} "
                            "claims_mode is a mapping; a profile "
                            "names one claims mode for its whole "
                            "pool — per-repo claims modes live "
                            "in the top-level claims_mode: map"
                        )
                    else:
                        profile.claims_mode = _claims_mode_value(
                            raw_claims_mode,
                            f"{CONFIG_REL} requester {name!r} "
                            "claims_mode",
                            problems,
                        )
                    raw_claims_form = raw_profile.get("claims_form")
                    if isinstance(raw_claims_form, dict):
                        problems.append(
                            f"{CONFIG_REL} requester {name!r} "
                            "claims_form is a mapping; a profile "
                            "names one claims form for its whole "
                            "pool — per-repo claims forms live "
                            "in the top-level claims_form: map"
                        )
                    else:
                        profile.claims_form = _claims_form_value(
                            raw_claims_form,
                            f"{CONFIG_REL} requester {name!r} "
                            "claims_form",
                            problems,
                        )
                    profile.claims_journal = _claims_journal_setting(
                        raw_profile.get("claims_journal"),
                        f"{CONFIG_REL} requester {name!r} "
                        "claims_journal",
                        problems,
                    )
                    profile.repos = _repo_list(
                        raw_profile.get("repos"),
                        f"{CONFIG_REL} requester {name!r} repos",
                        problems,
                    )
                    (
                        profile.deadlines,
                        profile.checkpoint,
                        profile.bullets,
                        profile.mechanisms,
                        profile.gates,
                        profile.dispatch,
                        profile.signal_mode,
                        profile.claims,
                        profile.decisions,
                        profile.landing,
                        profile.receipts,
                        profile.seat_spans,
                    ) = _report_settings(
                        raw_profile,
                        f"{CONFIG_REL} requester {name!r}",
                        problems,
                    )
                config.requesters[str(name)] = profile
    raw_checkouts = data.get("checkouts")
    if raw_checkouts is not None:
        if not isinstance(raw_checkouts, dict):
            problems.append(
                f"{CONFIG_REL} checkouts must be a mapping of "
                "owner/name to the local checkout's path"
            )
        else:
            for repo, raw_path in raw_checkouts.items():
                if not REPO_RE.fullmatch(str(repo)):
                    problems.append(
                        f"{CONFIG_REL} checkouts names {repo!r}; "
                        "a repo is owner/name"
                    )
                    continue
                if not isinstance(raw_path, str) or not raw_path.strip():
                    problems.append(
                        f"{CONFIG_REL} checkouts for {repo} must be a "
                        f"path, not {raw_path!r}"
                    )
                    continue
                config.checkouts[str(repo)] = raw_path.strip()
    return config, problems


@dataclass
class Watch:
    """One run's resolved watch: who is asking, what pool, what
    mode, where each repo's roadmap is read from, and the report
    wiring the run carries (the declared deadlines the packet
    counts down from, the checkpoint/bullets paths
    ``status report`` reads, the mechanism substrate
    commands the mechanism gate reads, the gates
    registry path the gates check reads, the dispatch
    store path the dispatch check reads, the seat-span
    store path the seat-table read renders, the signal
    gate's declared mode, the claims source paths
    the verify check reads, the claims ledger's
    per-repo modes (``claims_mode:``, issue #680), the decisions register
    path the decisions check reads, the landing
    declaration path the landing check reads, and the
    receipts batch sources the bullets gather reads)."""

    requester: str
    mode: str
    repos: list[str]
    read: str = DEFAULT_READ
    read_repos: dict[str, str] = field(default_factory=dict)
    db_deployment: str = ""
    deadlines: dict[str, str] = field(default_factory=dict)
    checkpoint: str = ""
    bullets: str = ""
    mechanisms: dict[str, str] = field(default_factory=dict)
    gates: str = ""
    dispatch: str = ""
    seat_spans: str = ""
    signal_mode: str = ""
    claims: list[str] = field(default_factory=list)
    decisions: str = ""
    landing: str = ""
    receipts: list[str] = field(default_factory=list)
    claims_mode: str = DEFAULT_CLAIMS_MODE
    claims_modes: dict[str, str] = field(default_factory=dict)
    claims_form: str = DEFAULT_CLAIMS_FORM
    claims_forms: dict[str, str] = field(default_factory=dict)
    claims_journal: dict = field(default_factory=dict)

    def read_for(self, repo: str) -> str:
        """The read source for one repo: its per-repo entry when
        the run carries one, else the run's source."""
        return self.read_repos.get(repo, self.read)

    def claims_mode_for(self, repo: str) -> str:
        """The claims mode for one repo: its per-repo entry
        when the run carries one, else the run's mode. A repo
        under ``off`` is not read by the claims ledger at
        all — the ledger skips it and names it off."""
        return self.claims_modes.get(repo, self.claims_mode)

    def claims_form_for(self, repo: str) -> str:
        """The claims form for one repo (issue #1460): its
        per-repo entry when the run carries one, else the
        run's form. The form states how the board carries
        its claims — the §3 comment grammar, or the
        assignment field with the journal's claim derivation —
        and every claims reader and act judges the board in
        its declared form."""
        return self.claims_forms.get(repo, self.claims_form)


def resolve_watch(
    config: Config,
    requester: str,
    repos_override: list[str] | None,
    mode_override: str,
    read_override: str = "",
) -> Watch:
    """The profile layer: --repo/--mode/--read win, then the
    requester's saved profile, then the config's defaults. A
    requester with no saved profile is still a requester — it
    watches the default pool under its own watermarks.

    The read source layers the same way, with one refinement:
    the top-level ``read:`` map's per-repo entries are pool
    defaults, so a profile's scalar ``read:`` (and a ``--read``
    override) replaces the whole map for the run — a watcher
    that declares its source reads every repo that way."""
    profile = config.requesters.get(requester)
    repos = repos_override or (profile.repos if profile else []) or config.repos
    mode = (
        mode_override
        or (profile.mode if profile else "")
        or config.mode
        or "rolling"
    )
    if read_override:
        read, read_repos = read_override, {}
    elif profile is not None and profile.read:
        read, read_repos = profile.read, {}
    else:
        read = config.read or DEFAULT_READ
        read_repos = dict(config.read_repos)
    db_deployment = (
        (profile.db_deployment if profile else "")
        or config.db_deployment
    )
    # The claims modes layer like the read source: a
    # profile's scalar claims_mode replaces the top-level
    # map whole for the run (a profile that declares its
    # mode reads every repo that way), and a run that
    # declares neither stands at the default, read.
    if profile is not None and profile.claims_mode:
        claims_mode, claims_modes = profile.claims_mode, {}
    else:
        claims_mode = config.claims_mode or DEFAULT_CLAIMS_MODE
        claims_modes = dict(config.claims_modes)
    # The claims forms layer like the claims modes: a
    # profile's scalar claims_form replaces the top-level
    # map whole for the run, and a run that declares
    # neither stands at the default, comment. The journal
    # leg layers like the checkpoint path: a profile's
    # declaration wins over the top-level one.
    if profile is not None and profile.claims_form:
        claims_form, claims_forms = profile.claims_form, {}
    else:
        claims_form = config.claims_form or DEFAULT_CLAIMS_FORM
        claims_forms = dict(config.claims_forms)
    claims_journal = (
        profile.claims_journal if profile else {}
    ) or config.claims_journal
    # The report wiring layers like the read source: a profile
    # that declares deadlines replaces the top-level map whole
    # (a profile's countdown is its own), and a profile's
    # checkpoint/bullets path wins over the top-level one.
    deadlines = (
        profile.deadlines
        if profile is not None and profile.deadlines
        else config.deadlines
    )
    checkpoint = (profile.checkpoint if profile else "") or config.checkpoint
    bullets = (profile.bullets if profile else "") or config.bullets
    # The mechanism substrates layer like the deadlines: a
    # profile that declares any replaces the top-level map
    # whole (a profile's substrates are its own).
    mechanisms = (
        profile.mechanisms
        if profile is not None and profile.mechanisms
        else config.mechanisms
    )
    # The gates registry path layers like the checkpoint path:
    # a profile's declaration wins over the top-level one.
    gates = (profile.gates if profile else "") or config.gates
    # The dispatch store path layers the same way.
    dispatch = (profile.dispatch if profile else "") or config.dispatch
    # The seat-span store path layers the same way.
    seat_spans = (profile.seat_spans if profile else "") or config.seat_spans
    # The signal gate's mode layers the same way: a profile's
    # declared mode wins over the top-level one, and a run
    # that declares neither runs in shadow (the constant,
    # applied by the signal command, not defaulted here —
    # an undeclared mode stays visible as one).
    signal_mode = (
        profile.signal_mode if profile else ""
    ) or config.signal_mode
    # The claims sources layer like the deadlines: a
    # profile that declares any replaces the top-level
    # list whole (a profile's claims channels are its
    # own).
    claims = (
        profile.claims
        if profile is not None and profile.claims
        else config.claims
    )
    # The decisions register path layers like the
    # dispatch store path.
    decisions = (profile.decisions if profile else "") or config.decisions
    # The landing declaration path layers the same way.
    landing = (profile.landing if profile else "") or config.landing
    # The receipts batch sources layer like the claims
    # sources: a profile that declares any replaces the
    # top-level list whole (a profile's receipts channels
    # are its own).
    receipts = (
        profile.receipts
        if profile is not None and profile.receipts
        else config.receipts
    )
    deduped: list[str] = []
    for repo in repos:
        if repo not in deduped:
            deduped.append(repo)
    return Watch(
        requester=requester, mode=mode, repos=deduped,
        read=read, read_repos=read_repos,
        db_deployment=db_deployment,
        deadlines=dict(deadlines), checkpoint=checkpoint, bullets=bullets,
        mechanisms=dict(mechanisms), gates=gates,
        dispatch=dispatch,
        seat_spans=seat_spans,
        signal_mode=signal_mode,
        claims=list(claims),
        decisions=decisions,
        landing=landing,
        receipts=list(receipts),
        claims_mode=claims_mode,
        claims_modes=claims_modes,
        claims_form=claims_form,
        claims_forms=claims_forms,
        claims_journal=dict(claims_journal),
    )


# The one worked example of the config's shape. `gameright status
# about` prints it (see about_lines), docs/status.md carries the
# same block, and the tests run it through load_config and pin all
# three to each other — it is written in block style, with
# its flow lists on single lines where the about budget
# needed the lines (see the ledger in about_lines): the
# shapes the subset parser carries (a flow list folded over
# two lines, as an earlier docs example had it, does NOT parse).
CONFIG_EXAMPLE = """\
requesters:
  hub:
"""


def about_lines() -> list[str]:
    """The extra lines ``gameright status about`` prints after the
    command list: the design/status.yaml worked example, with each
    key explained in one line. The schema lives here, beside the
    parser that accepts it — the CLI surface an adopter meets
    first must show the shape, not just name the file (#170).
    The block is sized to the contract's stdout budget (35 lines
    for the whole about output); the tests pin that it fits, so
    an addition that would silently truncate fails there first.
    The separator line after the example is the line the
    ``active-check`` command's own list entry cost (issue
    #493), and the separator after this header is the line
    ``mechanism-check``'s entry cost (issue #505). The line
    ``claims-check``'s entry costs (issue #508) is the example's
    third hub repo (``acme/sprockets``): the example keeps two
    profile repos, and the point the third carried — a
    profile's pool may name repos outside the default pool —
    is stated in words on the ``requesters`` line below. The
    line ``gauges-check``'s entry costs (issue #511) is the
    example's second checkouts entry (``acme/gadgets``): one
    entry carries the map's shape, and the ``checkouts`` line
    below states that an entry may name any repo. The
    line ``receipts-check``'s entry costs (issue #513) is
    the example's second default-pool repo (``acme/gadgets``
    under the top-level ``repos:``): the hub profile's pool
    still shows a two-repo list, and the ``repos`` line
    below states the shape in words. The line
    ``gates-check``'s entry costs (issue #518) is the
    example's hub ``mode: archive`` line: the example's
    profiles now declare repos only, and the point that
    line carried — a profile may declare its own mode —
    is stated in words on the ``requesters`` line below.
    The line ``rows-check``'s entry costs (issue #522) is
    the example's top-level ``mode: rolling`` line: the
    ``mode`` line below states the default output mode in
    words, and a top-level mode declaration is the same
    shape the profiles' own modes already show. The
    lines ``signal``'s entry costs (issue #526) are the
    example's whole second profile (``gadget-watch``,
    three lines — the byte budget, not the line count,
    is what this entry's help text spends): a tree may
    carry several profiles, each with its own pool, and
    the ``requesters`` line below now states that in
    words. The same entry's bytes are also paid from
    prose trims on the header, ``mode``, ``read``,
    ``requesters`` and ``checkouts`` lines below: each
    trim shortens a summary whose full shape the manual
    (docs/status.md) carries — the checkouts line's
    gauges colour went the same way — and no point any
    line carried is lost to the shipped surface, only
    to this summary of it. The ``dispatch`` and
    ``dispatch-check`` entries (issue #531, the same
    programme's slice 2) draw on the same removal and
    the same trims, and pay the rest from the
    about-pointer sentence that seven command helps in
    this group each carried (``Run gameright status
    about for the design/status.yaml configuration
    example.``): in this listing the sentence pointed
    at the block it stood in, seven times over, and the
    block's own header below names the file and its
    shape, so the pointer's information stands on the
    block's face without the repetition — and from two
    sibling helps' detail the manual carries in full
    (gauges-check's checkout-state enumeration,
    receipts-check's cron mechanics). The ``dispatch:``
    path is stated in words on the ``requesters`` line
    below, beside ``gates:`` and ``signal:``. The two
    slices meeting on main cost a further round of the
    same species — sibling helps' detail the manual
    carries in full (the report's two-clocks gloss,
    active-check's live-work definition, claims-check's
    activity definition, gauges-check's transport
    parenthetical, receipts-check's unconfirmed
    enumeration, mechanism-check's substrate clause,
    gates-check's State-line phrase) — recorded here so
    the merged ledger names every payment once. The
    line and bytes ``verify-check``'s entry costs
    (issue #526, the same programme's slice 4) are
    paid from the example's ``checkouts:`` block (the
    shape stated in words on the ``checkouts`` line
    below and in the manual), a compressed wiring
    list on the ``requesters`` line (the defaults the
    manual carries in full are stated there, not
    repeated here), short trims of the header,
    ``mode``, ``read`` and ``checkouts`` lines below,
    and short trims of the sibling command lines (the
    receipts cron sentence, two no-packet tails, and
    phrases the manual carries in full). The lines
    and bytes the ``decisions-check`` and
    ``lag-check`` entries cost (issue #534, the same
    programme's slice 5, meeting slice 4 on the
    merged tree) are paid from the example's hub
    profile pool, which now stands as a one-line flow
    list — the parser carries the shape, and the
    example's point (a profile's two-repo pool) is
    unchanged — from the ``read`` line's per-repo-map
    tail (the manual carries the map's shape in
    full), and from short trims of sibling helps
    whose detail the manual carries (gates-check's
    release-citation phrase, receipts-check's
    coverage gloss, gauges-check's checkout
    enumeration, claims-check's liveness tail,
    mechanism-check's substrate clause,
    dispatch-check's class enumeration, signal's
    refusal tail, the report's input gloss) and a
    three-word trim of the status group line itself.
    The ``requesters`` line states the
    ``decisions:`` path in its compressed wiring
    list, beside ``claims:``, at the cost of one word.
    The line and bytes ``landing-check``'s entry
    costs (issue #538) are paid from the
    ``requesters`` line's watermark clause (the
    packet's own help and the manual carry per-
    requester watermarks), from short trims of the
    ``read`` and ``checkouts`` lines (the manual
    carries both shapes in full), and from sibling
    helps whose detail the manual carries in full
    (gates-check's go-signal tail and watermark
    clause, receipts-check's checkable-form example,
    gauges-check's checkout enumeration and
    watermark tail, verify-check's kind enumeration,
    mechanism-check's cadence tail, claims-check's
    grammar expansion, dispatch's store-entry gloss
    and refusal tail, dispatch-check's read clause,
    signal's entry and mode-key glosses, decisions-
    check's card-clause order) — and the
    ``requesters`` line's wiring list states the
    ``landing:`` path beside ``decisions:``.
    The line and bytes ``orient``'s entry costs
    (issue #615) are paid from the example's
    top-level ``read: github`` line (either level
    may declare the read source, stated in words
    on the ``read`` line below), from the orient
    entry's own compressed help (the manual
    carries the bundle's full account), and from
    sibling helps whose detail the manual carries
    in full (verify-check's weakness sentence,
    dispatch's brief-shape clause, receipts-
    check's verdict enumeration, decisions-
    check's citation expansion, signal's mode
    gloss, claims-check's collision sentence).
    The line and bytes ``bullets-gather``'s entry
    costs (issue #665) are paid from the example's
    top-level ``repos:`` block, which now stands as
    a one-line flow list — the parser carries the
    shape, and the example's point (a one-repo
    default pool) is unchanged — from the
    ``requesters`` line's wiring list, which states
    the ``receipts:`` path beside ``landing:`` at
    the cost of its ``by name`` phrase, from the
    ``checkouts`` line's checkout-mode clause (the
    manual carries which repos get a roadmap
    section), from the new entry's own compressed
    help (the manual carries the gather's full
    account), and from sibling helps whose detail
    the manual carries in full (gates-check's
    signal-time and vocabulary phrases, orient's
    derived-label expansion, landing-check's
    tests-exclusion sentence, mechanism-check's
    reported-unverified phrase, dispatch-check's
    and dispatch's resolution clauses,
    receipts-check's derivation verb, gauges-
    check's carried-as-current phrase, claims-
    check's protocol name, lag-check's bound
    clause, signal's plain-words phrase, verify-
    check's figures clause).
    The line and bytes ``receipts-draft``'s entry
    costs (issue #677) are paid from this block's
    header line, folded into the ``repos`` line
    below — the header's points (the file's name,
    its block style, its optionality) ride that
    line in words, and the manual carries the same
    facts — from the new entry's own compressed
    help (the manual carries the draft's full
    account), from short trims of the ``read``,
    ``requesters`` and ``checkouts`` lines below
    (the manual carries both shapes in full), and
    from sibling helps whose detail the manual
    carries in full (orient's bundle enumeration,
    gates-check's registry-shape clause,
    verify-check's substrate clause,
    dispatch-check's and landing-check's
    path-argument glosses).
    The line and bytes ``claim``'s entry costs
    (issue #681) are paid from the example's
    top-level ``repos:`` line — the example now
    declares the hub profile alone, the default
    pool's shape stated in words on the ``repos``
    line below — from the new entry's own
    compressed help (the manual carries the
    act's full account), and from sibling helps
    whose detail the manual carries in full
    (claims-check's scope phrase, active-
    check's cadence tail, decisions-check's
    stale clause, dispatch-check's verbatim
    tail and zero-entries clause, gates-
    check's state enumeration, landing-
    check's unrunnable tail, mechanism-
    check's substrate enumeration, orient's
    bundle enumeration, the report's
    rendering clause, verify-check's evidence
    enumeration, gauges-check's reason
    clause, receipts-check's PR-form clause,
    lag-check's bound phrase, bullets-
    gather's receipts-key gloss, signal's
    read-fresh clause, dispatch's authority
    gloss). The two slices meeting on the
    merged tree (issues #677 and #681) keep
    both payments' trims where they overlap —
    the shorter form stands — and pay the
    meeting's own bytes from claim's row-yield
    parenthetical and receipts-draft's
    repeatable gloss, whose detail the manual
    carries; the merged ledger names every
    payment once. The line and bytes
    ``scripture-check``'s entry costs (issue
    #675, meeting the same two slices on the
    merged tree) are paid from the same header
    line — already gone on the merged tree, its
    facts standing on the ``repos`` line below —
    from the entry's own compressed help (the
    manual carries the check's full account),
    from the ``read`` line's stale-copy clause,
    and from sibling helps whose detail the
    manual carries in full (verify-check's
    unreached clause, orient's grounding
    clause, receipts-check's board phrase,
    bullets-gather's window phrase, decisions-
    check's card clause, gates-check's state-
    but-sound tail, signal's Author phrase,
    mechanism-check's state-but-sound tail,
    active-check's mismatch conjunction — the
    trims this landing shares with the meeting
    above stand in their shorter form, named
    once). The meeting's own line — the header
    line spent once on the merged tree against
    two new entries — is paid from the
    ``checkouts`` line below: its explanation
    stands in words as a clause on the
    ``requesters`` line (the manual carries
    the checkouts shape in full), and the
    ``mode`` line's article is spent with it.
    The line and bytes ``friction-scrape``'s
    entry costs (issue #639) are paid from the
    ``mode`` line itself, folded into the
    ``read`` line below as a clause (mode's
    point — rolling keeps one packet file,
    archive one stamped file per run — stands
    in words there, and the manual carries
    the mode's shape in full), from the new
    entry's own compressed help (the manual
    carries the scrape's full account), and
    from sibling helps whose detail the
    manual carries in full (gates-check's
    defect enumeration, landing-check's
    local-only tail, scripture-check's
    surface parenthetical, decisions-check's
    one-card clause).
    The line and bytes ``closure-sweep``'s
    entry costs (issue #638) are paid from the
    ``repos`` line below, whose explanation now
    rides the ``requesters`` line as a clause
    (the checkouts fold's own species; the
    manual carries the pool's shape in full),
    from the new entry's own compressed help
    (the manual carries the sweep's full
    account), from short trims of the ``mode``
    and ``read`` lines below, and from sibling
    helps whose detail the manual carries in
    full (claim's re-read clause, gates-check's
    defect enumeration, receipts-draft's
    mechanical, orient's source participle).
    The two entries meeting on the merged tree
    (issues #638 and #639) keep both payments'
    trims where they overlap — the shorter form
    stands, named once — and the meeting's own
    line is spent from the two folds standing
    together: ``mode`` into ``read`` and
    ``repos`` into ``requesters`` — and the
    meeting's own bytes, the overshoot the
    two payments together leave, from
    sibling helps whose detail the manual
    carries in full (mechanism-check's
    mechanism enumeration, gauges-check's
    same-run clause) and the friction
    entry's own further compression — so
    the merged tree carries both new
    entries inside the budget.
    The line and bytes ``pr-verify``'s entry costs
    (issue #729) are paid from the ``read`` line
    itself, folded into the ``requesters`` line
    below as a clause — the read key's point
    (checkout the default, github through gh,
    either level may declare it, --read overrides
    one run) and the mode key's point it already
    carried ride that line in words, and the manual
    carries both shapes in full — from the new
    entry's own compressed help (the manual carries
    the verdict's full account), and from sibling
    helps whose detail the manual carries in full
    (verify-check's claim-shape enumeration,
    receipts-check's window gloss, claim's release
    tail, dispatch-check's defect clause,
    decisions-check's source gloss, gauges-check's
    read-time clause, gates-check's empty-pass
    tail, lag-check's unverified tail).
    The line and bytes ``pr-sweep``'s entry costs
    (issue #838) are paid from the example's hub
    ``repos:`` line — the example now declares the
    hub profile alone, a profile's pool (a flow
    list standing on a single line) stated in
    words on the ``requesters`` line below and
    carried in full by the manual's worked
    config — from the new entry's own compressed
    help (the manual carries the sweep's full
    account), from the status group line's trim,
    and from sibling helps whose detail the
    manual carries in full (claim's derivation-
    record parenthetical and release tail,
    receipts-check's derivation clause, friction-
    scrape's consumption clause, dispatch's and
    dispatch-check's resolution clauses, packet's
    poll enumeration, receipts-draft's landing
    enumeration, the report's generation clause,
    and short conjunction trims on decisions-
    check, gates-check, gauges-check, lag-check,
    landing-check, orient, scripture-check,
    verify-check, rows-check, signal, claims-
    check and mechanism-check).
    The lines and bytes ``claims-sweep``'s and
    ``claims-event``'s entries cost (issue #837) are
    paid from the entries' own compressed helps (the
    manual carries the sweep's full account) and —
    every fold this ledger records standing spent,
    the example at its two-line floor and every key's
    explanation riding the one ``requesters`` line —
    from the contract's budget itself:
    ``DEFAULT_MAX_LINES`` rises 30 to 32 and
    ``DEFAULT_MAX_BYTES`` 8192 to 9216 in
    gameright.core.contract, by exactly the two
    entries' weight, and the pins that copied the
    budget's numbers (the closure-sweep and
    scripture-check families' literals, the look
    context test's) move with it, named in their own
    comments.
    The lines and bytes ``issue-sort``'s,
    ``issue-event``'s and ``issue-route``'s entries
    cost (issue #841) are paid the same way, the
    folds standing spent: the three entries stand
    in compressed form (the manual carries the
    actors' full account), and the remainder comes
    from the contract's budget itself —
    ``DEFAULT_MAX_LINES`` rises 32 to 35 and
    ``DEFAULT_MAX_BYTES`` 9216 to 10240 in
    gameright.core.contract, by the three entries'
    measured weight (three lines, 979 bytes of
    entry text, the about standing at 35 lines /
    9848 bytes as they land), and the pins that
    copied the budget's numbers move with it,
    named in their own comments.
    The line and bytes ``figures-check``'s entry
    costs (issue #1046) are paid the same way, the
    folds standing spent: the entry stands in
    compressed form (the manual carries the check's
    full account), and the remainder comes from the
    contract's budget itself —
    ``DEFAULT_MAX_LINES`` rises 35 to 36 and
    ``DEFAULT_MAX_BYTES`` 10240 to 11264 in
    gameright.core.contract, by the entry's measured
    weight (one line, the about standing at 36
    lines / 10289 bytes as it lands), and the pins
    that copied the budget's numbers move with it,
    named in their own comments.
    The lines and bytes ``populate``'s and
    ``generate``'s entries cost (issue #961) are
    paid the same way, the folds standing spent:
    the two entries stand in compressed form (the
    manual carries the flow's full account), and
    the remainder comes from the contract's budget
    itself — ``DEFAULT_MAX_LINES`` rises 36 to 38
    and ``DEFAULT_MAX_BYTES`` 11264 to 12288 in
    gameright.core.contract, by the two entries'
    measured weight (two lines, 512 bytes of entry
    text, the about standing at 38 lines / 10801
    bytes as they land), and the pins that copied
    the budget's numbers move with it, named in
    their own comments.
    The line and bytes ``landing-receipt``'s entry
    costs (issue #1041) are paid the same way, the
    folds standing spent: the entry stands in
    compressed form (the manual carries the
    receipt's full account), and the remainder
    comes from the contract's budget itself —
    ``DEFAULT_MAX_LINES`` rises 38 to 39 and
    ``DEFAULT_MAX_BYTES`` 12288 to 13312 in
    gameright.core.contract, by the entry's
    measured weight (one line, 436 bytes of entry
    text, the about standing at 39 lines / 11237
    bytes as it lands), and the pins that copied
    the budget's numbers move with it, named in
    their own comments.
    The line and bytes ``source-check``'s entry
    costs (issue #1042) are paid the same way, the
    folds standing spent: the entry stands in
    compressed form (the manual carries the check's
    full account), and the remainder comes from the
    contract's budget itself —
    ``DEFAULT_MAX_LINES`` rises 39 to 40 and
    ``DEFAULT_MAX_BYTES`` 13312 to 14336 in
    gameright.core.contract, by the entry's measured
    weight (one line, 528 bytes of entry text, the
    about standing at 40 lines / 11765 bytes as
    the composition with landing-receipt's identical
    raise, landed the same night, stands), and the
    pins that copied the budget's numbers move with
    it, named in their own comments.
    The line ``gate-check``'s entry costs (issue
    #1043) is paid the same way, the folds standing
    spent: the entry stands in compressed form (the
    manual carries the check's full account), and
    the remainder comes from the contract's budget
    itself — ``DEFAULT_MAX_LINES`` rises 40 to 41
    in gameright.core.contract, by the entry's
    measured weight (one line, the about standing
    at 41 lines / 12537 bytes as it lands on
    the combined tree; the byte budget stands at
    14336, the entry's bytes inside it), and the
    pins that copied the budget's numbers move
    with it, named in their own comments.
    The line ``record-append``'s entry costs
    (issue #1049) is paid the same way, the folds
    standing spent: the entry stands in compressed
    form (the manual carries the tool's full
    account), and the remainder comes from the
    contract's budget itself —
    ``DEFAULT_MAX_LINES`` rises 41 to 42 in
    gameright.core.contract, by the entry's measured
    weight (one line, 751 bytes of entry text, the
    about standing at 42 lines / 13289 bytes
    as it lands on the tree merged with gate-check;
    the byte budget stands at 14336, the entry's
    bytes inside it), and the pins that copied the
    budget's numbers move with it, named in their
    own comments.
    The lines and bytes ``seat-span``'s and
    ``seat-table``'s entries cost (issue #1480) are
    paid from the contract's budget itself —
    ``DEFAULT_MAX_LINES`` rises 42 to 44 in
    gameright.core.contract, by the two entries'
    measured weight (the about standing at 44
    lines as they land, their bytes inside the
    byte budget) — and the ``seat_spans:`` word
    on the ``requesters`` line below (twelve
    bytes, no line) is paid from the entries' own
    compressed helps, the manual carrying the
    record's full account. The config key the word
    names is the seat-span store's own declaration,
    layered like ``dispatch:``.
    The bytes ``pr-verify``'s entry grows by its
    derived form (issue #1812 — no new line; the
    entry's help states the enrollment derivation
    beside the serve form) are paid from the
    entry's own compressed help — the cluster
    rule's gloss, the serve sentence's framing and
    the derivation's own prose all tightened, the
    manual (docs/status.md) carrying the full
    account of both forms — and the measured
    remainder from the contract's budget itself:
    ``DEFAULT_MAX_BYTES`` rises 14336 to 14504 in
    gameright.core.contract, the about standing at
    14504 bytes as the change lands.
    The budget is spent deliberately, never silently."""
    return [
        *CONFIG_EXAMPLE.splitlines(),
        "requesters — saved profiles: a profile declares only its own mode, repos and/or read; --requester <name> selects one. A profile's pool may name repos outside the default pool; a tree may carry several profiles. repos: names the default pool (a flow list or one `- owner/name` line each; optional) — the example declares none; its pool is the hub profile's. Either level may declare: deadlines:, checkpoint:/bullets:, mechanisms:, gates:/dispatch:/claims:/decisions:/landing:/receipts:/seat_spans:, and signal: (shadow or binding); checkouts: owner/name → a checkout's path. read: checkout (the default) reads the checkouts: copy; github reads the default branch through gh — either level may declare it, and --read overrides one run. mode: rolling keeps one status-packet.json, archive keeps one stamped file per run.",
    ]


# ---------------------------------------------------------------------------
# the watermark state — the tool's only state, kept apart from output.
# ---------------------------------------------------------------------------


def _load_state_file(root: Path) -> tuple[dict | None, str]:
    """(state mapping, problem) for the state file, the one read
    the watermark and roadmap-memory loads share, so the two can
    never disagree about the file's shape.

    A missing file is an empty state. A present file that cannot
    be read or is not the state's shape is a problem, never a
    silent reset — resetting would quietly widen every window the
    state exists to bound."""
    path = tree_path(root, STATE_REL)
    if not path.exists():
        return {}, ""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None, (
            f"{STATE_REL} cannot be read as the watermark state "
            "(JSON mapping requesters to repos to instants). Nothing "
            "was written; fix or remove the file to start over."
        )
    if not isinstance(data, dict) or not isinstance(data.get("watermarks", {}), dict):
        return None, (
            f"{STATE_REL} is not the watermark state's shape "
            "({'watermarks': {requester: {repo: instant}}}). Nothing "
            "was written; fix or remove the file to start over."
        )
    return data, ""


def load_state(
    root: Path,
) -> tuple[
    dict[str, dict[str, str]],
    dict[str, dict[str, dict[str, int]]],
    str,
]:
    """(watermarks, roadmap memory, problem) for the state file.

    The watermarks map {requester: {repo: iso instant}}. The
    roadmap memory maps {requester: {repo: {done, total,
    percent}}}: the roadmap figures the requester's last
    successful run read for each repo — the baseline the report's
    Roadmap Progress delta measures from (issue #475). A state
    written before the memory existed (version 1, no ``roadmaps``
    key) reads as an empty memory: the figures were never
    recorded, and the report says so rather than inventing a
    baseline."""
    data, problem = _load_state_file(root)
    if data is None:
        return {}, {}, problem
    marks: dict[str, dict[str, str]] = {}
    for requester, per_repo in data.get("watermarks", {}).items():
        if not isinstance(per_repo, dict):
            continue
        marks[str(requester)] = {
            str(repo): str(instant)
            for repo, instant in per_repo.items()
            if isinstance(instant, str) and _parse_ts(instant) is not None
        }
    memory: dict[str, dict[str, dict[str, int]]] = {}
    raw_memory = data.get("roadmaps", {})
    if isinstance(raw_memory, dict):
        for requester, per_repo in raw_memory.items():
            if not isinstance(per_repo, dict):
                continue
            entry: dict[str, dict[str, int]] = {}
            for repo, figures in per_repo.items():
                if isinstance(figures, dict) and all(
                    isinstance(figures.get(key), int)
                    for key in ("done", "total", "percent")
                ):
                    entry[str(repo)] = {
                        key: figures[key]
                        for key in ("done", "total", "percent")
                    }
            memory[str(requester)] = entry
    return marks, memory, ""


def load_watermarks(root: Path) -> tuple[dict[str, dict[str, str]], str]:
    """(watermarks, problem): {requester: {repo: iso instant}} —
    the watermark half of :func:`load_state`, kept for the callers
    that track windows only."""
    marks, _memory, problem = load_state(root)
    return marks, problem


def _stamp_ok(stamp: object) -> bool:
    """Whether one stored run stamp carries every field the
    reuse path stands on, in the shape that path reads. A stamp
    that fails this is no stamp: the run reads in full rather
    than reusing a record it cannot stand behind."""
    if not isinstance(stamp, dict):
        return False
    if _parse_ts(stamp.get("run_at")) is None:
        return False
    if not isinstance(stamp.get("head"), dict):
        return False
    citations = stamp.get("citations")
    if not isinstance(citations, dict) or not all(
        isinstance(number, str)
        and (state is None or isinstance(state, str))
        for number, state in citations.items()
    ):
        return False
    items = stamp.get("items")
    if not isinstance(items, dict) or not all(
        isinstance(item_id, str) and isinstance(status, str)
        for item_id, status in items.items()
    ):
        return False
    derivation = stamp.get("derivation")
    if derivation is not None and not isinstance(derivation, dict):
        return False
    issue_states = stamp.get("issue_states")
    if not isinstance(issue_states, dict) or not all(
        isinstance(number, str) and isinstance(state, str)
        for number, state in issue_states.items()
    ):
        return False
    if not isinstance(stamp.get("open_total"), int):
        return False
    section = stamp.get("section")
    if not isinstance(section, dict) or not isinstance(
        section.get("roadmap"), dict
    ):
        return False
    return True


def load_stamps(root: Path) -> dict[str, dict[str, dict]]:
    """The run stamps: {requester: {repo: stamp}} (issue #875).

    A state written before stamps existed (version 2 and
    earlier, no ``stamps`` key) reads as carrying none. Each
    entry is shape-checked on the way in (:func:`_stamp_ok`):
    a malformed stamp is dropped, never reused and never a
    refusal — the run it would have served simply reads in
    full, exactly as a run with no stamp does."""
    data, _problem = _load_state_file(root)
    stamps: dict[str, dict[str, dict]] = {}
    if not isinstance(data, dict):
        return stamps
    raw = data.get("stamps", {})
    if not isinstance(raw, dict):
        return stamps
    for requester, per_repo in raw.items():
        if not isinstance(per_repo, dict):
            continue
        entry = {
            str(repo): stamp
            for repo, stamp in per_repo.items()
            if _stamp_ok(stamp)
        }
        if entry:
            stamps[str(requester)] = entry
    return stamps


def save_state(
    root: Path,
    marks: dict[str, dict[str, str]],
    memory: dict[str, dict[str, dict[str, int]]],
    stamps: dict[str, dict[str, dict]] | None = None,
) -> None:
    """Write the whole state — watermarks, roadmap memory and
    run stamps in one file, one write, so a run can never
    advance a window without recording what it read beside it.
    State version 3: version 1 carried the watermarks alone,
    version 2 added the roadmap memory, and version 3 the run
    stamps (issue #875); the loads still read every earlier
    version. A caller that passes no stamps preserves the ones
    already on disk, exactly as it preserves the memory."""
    if stamps is None:
        data, _problem = _load_state_file(root)
        raw = data.get("stamps", {}) if isinstance(data, dict) else {}
        stamps = raw if isinstance(raw, dict) else {}
    path = tree_path(root, STATE_REL)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = (
        json.dumps(
            {
                "version": 3,
                "watermarks": marks,
                "roadmaps": memory,
                "stamps": stamps,
            },
            indent=2,
        )
        + "\n"
    )
    path.write_text(body, encoding="utf-8")


def save_watermarks(root: Path, marks: dict[str, dict[str, str]]) -> None:
    """Save the watermarks, preserving the roadmap memory and
    the run stamps already on disk — the old call shape over
    :func:`save_state`."""
    _marks, memory, _problem = load_state(root)
    save_state(root, marks, memory)


# ---------------------------------------------------------------------------
# the roadmap summary reader — a subset scan of design/roadmap.yaml
# that mirrors the roadmap model's counting rules. It reads only
# what the packet reports: mode, dates, groups (id + stretch), and
# items (status, group, stretch, and the citation fields the
# derivation below stands on). Anything outside that subset is a
# plain-words problem, so the section degrades to a note instead
# of a guessed count.
#
# The derivation mirrors gameright.doc.roadmap's (#260): a cited
# item's state is computed from its issues' live states, a
# `manual:` item keeps its declared state, a cited item carrying
# `ahead:` stated evidence whose stored status stands ahead of
# the board's derivation keeps that stored status (#757), and
# the stored `status:` is only the fallback for when no board
# read stands behind the summary. Core cannot import the doc
# toolset, so the rule is mirrored here — and the mirror is
# pinned, not trusted: gameright-doc's test suite runs shared
# roadmap fixtures through both readers and asserts the same
# derived counts (test_roadmap_packet_parity.py). The field
# sets below are part of the mirror and pinned the same way:
# the parity suite asserts them equal to the schema's own sets
# in gameright.doc.roadmap (ITEM_KEYS, the group keys, the top
# keys), so a field the schema gains fails that suite loudly
# instead of silently taking a packet read down (#1276).
# Citation collection is part of
# the mirror: the `issue:` field plus the "also cites #N" clauses
# in an item's `title`/`want` prose, consumed with the doc
# reader's strict list rule (DepthDriver's recorded convention
# for multi-issue items, #268) — the same source must yield the
# same citation set in both readers, or the two derivations can
# disagree while each looks complete.
# ---------------------------------------------------------------------------

_ROADMAP_SCALARS = ("mode", "start", "deadline")
_ROADMAP_SECTIONS = ("pillars", "milestones", "items")
_ROADMAP_ITEM_KEYS = {
    "id", "title", "milestone", "pillar", "issue", "status",
    "needs", "group", "stretch", "want", "manual", "ahead",
}
_ROADMAP_GROUP_KEYS = {"title", "stretch", "by", "pillar"}
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}$")


def _summary_value(
    lines: list[str], i: int, raw_value: str, indent: int
) -> tuple[str, int, str]:
    """One entry's value on line ``i`` → (text, next line, problem).

    Mirrors the roadmap parser's folded-block handling: a ``>`` /
    ``>-`` value consumes the following deeper-indented lines and
    folds them to one string; a literal block is outside the subset."""
    value = raw_value.strip()
    if value.startswith("|"):
        return "", i + 1, (
            f"line {i + 1}: literal blocks (`|`) are outside the "
            "roadmap subset the summary reader understands"
        )
    if value not in (">", ">-"):
        return _yaml_scalar(value), i + 1, ""
    text, nxt = _folded_block(lines, i, indent)
    return text, nxt, ""


def _truthy(value: str) -> bool:
    return value.strip().lower() == "true"


def _pace(
    start_s: str, deadline_s: str, done: int, total: int, today: date
) -> dict | None:
    """The structured pace read, mirroring gameright.doc.roadmap's
    pace_lines rules with every piece weighing 1: counted items
    only, verdict by the rounded delta against the schedule's
    expectation, the ETA from the burn rate with the same epsilon
    guard against float dust rounding an exact projection up."""
    if not start_s and not deadline_s:
        return None
    open_count = total - done
    start = date.fromisoformat(start_s) if start_s else None
    deadline = date.fromisoformat(deadline_s) if deadline_s else None
    if deadline is not None and start is None:
        days = (deadline - today).days
        pace: dict = {"deadline": deadline_s, "days_remaining": days}
        if open_count <= 0:
            pace["state"] = "done"
        elif days > 0:
            pace.update(
                state="open",
                open_pieces=open_count,
                needed_per_day=round(open_count / days, 2),
            )
        elif days == 0:
            pace.update(state="due-today", open_pieces=open_count)
        else:
            pace.update(
                state="passed", open_pieces=open_count, days_overdue=-days
            )
        return pace
    assert start is not None
    pace = {"start": start_s}
    if deadline is not None:
        pace["deadline"] = deadline_s
    elapsed = (today - start).days
    if elapsed < 0:
        pace["state"] = "not-started"
        return pace
    if deadline is not None and deadline <= start:
        pace["state"] = "no-pace"
        return pace
    if open_count <= 0:
        pace["state"] = "complete"
        return pace
    if elapsed == 0 or done <= 0:
        pace["state"] = "no-pace-yet"
        return pace
    rate = done / elapsed
    eta = date.fromordinal(
        today.toordinal() + math.ceil(open_count / rate - 1e-9)
    ).isoformat()
    pace["eta"] = eta
    pace["rate_per_day"] = round(rate, 2)
    if deadline is not None:
        period = (deadline - start).days
        expected = total * min(elapsed, period) / period
        delta = done - expected
        if round(delta) == 0:
            pace["state"] = "on-pace"
        elif delta > 0:
            pace.update(state="ahead", by_pieces=int(round(delta)))
        else:
            pace.update(state="behind", by_pieces=int(round(-delta)))
        if today > deadline:
            pace["deadline_passed"] = True
    else:
        pace["state"] = "no-deadline"
    return pace


_ALSO_CITES_RE = re.compile(r"also\s+(?:cites?|citing)\b", re.IGNORECASE)
_CITE_STEP_RE = re.compile(r"\s*(?:,|&|\band\b)?\s*#(\d+)")


def _issue_numbers(raw: str) -> list[int]:
    """The ``issue:`` field as numbers — one number or a
    comma-separated list. Mirrors gameright.doc.roadmap's
    ``Item.issues`` exactly: malformed parts are skipped here
    (naming them is the doc check's job, not a reader's)."""
    out: list[int] = []
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit() and int(part) >= 1:
            out.append(int(part))
    return out


def _consume_cites(rest: str) -> list[int]:
    """The #N list an "also cites" clause names, consumed from
    the start of ``rest``: numbers joined by commas, "and" or
    "&", stopping at the first word that is not part of the
    list — so "also cites #729 and #730" collects both, while
    the #731 in "also cites #729, the related #731 work" is a
    mention, not a citation, and is left alone. Mirrors
    gameright.doc.roadmap's consumer (#268) exactly: the same
    prose must yield the same numbers in both readers. A clause
    naming no consumable number contributes nothing here —
    naming that garbled shape is the doc check's job, not a
    reader's (the doc derivation likewise reads what it can)."""
    out: list[int] = []
    pos = 0
    while True:
        m = _CITE_STEP_RE.match(rest, pos)
        if m is None:
            break
        out.append(int(m.group(1)))
        pos = m.end()
    return out


def _prose_citations(text: str) -> list[int]:
    """One prose field's citations: every "also cites" clause's
    numbers, in order — the extra citations an item's prose
    carries under DepthDriver's recorded convention for
    multi-issue items (roadmap model v3's ``issue:`` field
    named one issue; DD PR #887, GameRight #268). Any other
    issue number in prose ("carries #731") is a mention, not a
    citation, and is not collected."""
    out: list[int] = []
    for m in _ALSO_CITES_RE.finditer(text):
        out.extend(_consume_cites(text[m.end():]))
    return out


def _citations(item: dict) -> list[int]:
    """Every issue an item cites, in gameright.doc.roadmap's
    ``cited_issues`` order: the ``issue:`` field's numbers,
    then the prose citations from ``title`` and ``want`` (the
    prose fields #268 reads), each once — a repeat changes no
    derived state, and the missing-citation read names each
    number once."""
    out: list[int] = []
    nums = _issue_numbers(item["issue"])
    for key in ("title", "want"):
        nums += _prose_citations(item[key])
    for num in nums:
        if num not in out:
            out.append(num)
    return out


def _derived_status(states: list[str]) -> str:
    """One cited item's state from its issues' live states —
    gameright.doc.roadmap's rule, mirrored: done when every
    cited issue is closed, in-progress when some are closed,
    planned when none is."""
    if states and all(s == "CLOSED" for s in states):
        return "done"
    if any(s == "CLOSED" for s in states):
        return "in-progress"
    return "planned"


# The lifecycle's order, for the ahead comparison (#757) —
# gameright.doc.roadmap's _STATUS_RANK, mirrored.
_STATUS_RANK = {
    "planned": 0,
    "in-progress": 1,
    "pending-verification": 2,
    "done": 3,
}


def _stands_ahead(item: dict, board: str) -> bool:
    """Whether a cited item's stored status stands ahead of
    the board's derivation on its `ahead:` stated evidence —
    gameright.doc.roadmap's ``_derived`` (#757), mirrored: the
    item carries the mark with its evidence, the stored status
    sits further along the lifecycle than the state its issues
    derive, and the stored status is not `done` — done is the
    board's word alone, so a stored done over an open cited
    issue is never settled by the stated evidence. A stored
    status outside the lifecycle's order never stands ahead —
    the mirror's one softening: the packet degrades to the
    plain derivation on such a file rather than failing the
    run over a status the schema's own check names."""
    if not item["ahead"].strip() or item["status"] == "done":
        return False
    return _STATUS_RANK.get(item["status"], -1) > _STATUS_RANK[board]


def _stamp_head_words(head: dict) -> str:
    """A stamp's head identity in one compact clause for the
    summary line, e.g. ``github main@1a8e1eddb513`` — the same
    words the section's own provenance prints, so the stamp a
    line names is the source the section names."""
    if head.get("source") == "github":
        return _github_words(head)
    sha = head.get("head")
    if sha:
        branch = head.get("branch")
        return f"checkout {branch}@{sha}" if branch else f"checkout detached@{sha}"
    return "checkout unversioned"


def _derivation_words(derivation: dict) -> str:
    """The derivation's honesty in one clause for the summary
    line — gameright.doc.roadmap's derivation line, word for
    word where the packet's structured form carries the same
    facts, so a reader who knows one surface reads the other.
    The clause rides on the summary line itself, after the
    provenance: a ``main@<sha>`` must never silently cover a
    figure that was not derived. A derivation reused from a
    run stamp (issue #875) names the stamp — its run time and
    head — in the same clause: the figure's provenance is the
    stamp, and the line says so rather than claiming a fresh
    derivation."""
    reused = derivation.get("reused_stamp")
    reuse = ""
    if isinstance(reused, dict):
        reuse = (
            f"; the derivation is the stamp of {reused['run_at']} "
            f"at {reused['head']}, reused — its inputs are "
            "unchanged since that run"
        )
    if derivation["state"] == "live":
        parts: list[str] = []
        changed = derivation["changed"]
        if changed:
            parts.append(
                f"{len(changed)} item(s) differ from the source's "
                f"stored status ({', '.join(changed)})"
            )
        ahead = derivation.get("ahead") or []
        if ahead:
            parts.append(
                f"{len(ahead)} item(s) stand ahead of the "
                "board's derivation on their `ahead:` "
                f"stated evidence ({', '.join(ahead)}) — their "
                "stored status is the state the surfaces carry"
            )
        if parts:
            return (
                "state derived live from GitHub issues: "
                + "; ".join(parts)
            ) + reuse
        return (
            "state derived live from GitHub issues: every cited "
            "item's derived state agrees with the source"
        ) + reuse
    return (
        f"state NOT derived: {derivation['reason']}; the state "
        "shown is the source's stored status — source-state, "
        "UNMEASURED against the board"
    ) + reuse


def _roadmap_group_field(
    lines: list[str], i: int, content: str, cur_group: dict | None
) -> tuple[int, str]:
    key, sep, value = content.partition(":")
    key = key.strip()
    if not sep or key not in _ROADMAP_GROUP_KEYS:
        return i + 1, (
            f"line {i + 1}: a group field is one of "
            f"{', '.join(sorted(_ROADMAP_GROUP_KEYS))}, not {content!r}"
        )
    text, nxt, problem = _summary_value(lines, i, value, 4)
    if problem:
        return nxt, problem
    if key == "stretch" and cur_group is not None:
        cur_group["stretch"] = text
    return nxt, ""


def _roadmap_item_field(
    lines: list[str], i: int, content: str, cur_item: dict | None
) -> tuple[int, str]:
    key, sep, value = content.partition(":")
    key = key.strip()
    if not sep or key not in _ROADMAP_ITEM_KEYS:
        return i + 1, (
            f"line {i + 1}: an item field is one of "
            f"{', '.join(sorted(_ROADMAP_ITEM_KEYS))}, not {content!r}"
        )
    text, nxt, problem = _summary_value(lines, i, value, 4)
    if problem:
        return nxt, problem
    if key in (
        "id", "title", "status", "milestone", "pillar",
        "stretch", "issue", "manual", "want", "ahead",
    ) and cur_item is not None:
        cur_item[key] = text
    return nxt, ""


def _parse_roadmap_subset(
    lines: list[str],
) -> tuple[dict | None, str]:
    """(parsed, problem): the summary reader's subset scan of a
    roadmap source, shared by every consumer of the mirror — the
    summary's counting (``roadmap_summary``) and the per-item
    derivation read (``roadmap_item_states``) walk the same
    parse, so the two can never disagree about what the source
    says. ``parsed`` carries the mode, the dates, the groups and
    the items, each item a dict over the mirror's field set with
    ``status`` defaulted to ``planned``."""
    mode_value = ""
    start_s = ""
    deadline_s = ""
    groups: list[dict] = []
    items: list[dict] = []
    section: str | None = None
    cur_group: dict | None = None
    cur_item: dict | None = None

    i = 0
    while i < len(lines):
        raw = lines[i]
        content = _content_line(raw)
        if content is None:
            i += 1
            continue
        stripped, indent = content
        if indent == 0:
            key, sep, value = stripped.partition(":")
            key = key.strip()
            if not sep or key not in _ROADMAP_SCALARS + _ROADMAP_SECTIONS:
                return None, (
                    f"line {i + 1}: expected a roadmap top-level line "
                    f"(mode/start/deadline/pillars/milestones/items), "
                    f"not {stripped!r}"
                )
            if key in _ROADMAP_SCALARS:
                text, nxt, problem = _summary_value(lines, i, value, 0)
                if problem:
                    return None, problem
                if key == "mode":
                    mode_value = text
                elif key == "start":
                    start_s = text
                else:
                    deadline_s = text
                section = None
                cur_group = None
                cur_item = None
                i = nxt
                continue
            section = key
            cur_group = None
            cur_item = None
            i += 1
            continue
        if section in ("pillars", "milestones"):
            if indent == 2:
                key, sep, value = stripped.partition(":")
                gid = key.strip()
                if not sep or not gid:
                    return None, f"line {i + 1}: a group entry is `ID: title`"
                cur_group = {"id": gid, "stretch": ""}
                groups.append(cur_group)
                if value.strip():
                    _text, nxt, problem = _summary_value(lines, i, value, 2)
                    if problem:
                        return None, problem
                    i = nxt
                else:
                    i += 1
                continue
            if indent == 4 and cur_group is not None:
                nxt, problem = _roadmap_group_field(lines, i, stripped, cur_group)
                if problem:
                    return None, problem
                i = nxt
                continue
            return None, f"line {i + 1}: unexpected indentation in the {section} section"
        if section == "items":
            if indent == 2 and (stripped == "-" or stripped.startswith("- ")):
                cur_item = {
                    "id": "", "title": "", "status": "planned",
                    "milestone": "", "pillar": "", "stretch": "",
                    "issue": "", "manual": "", "want": "", "ahead": "",
                }
                items.append(cur_item)
                rest = stripped[1:].strip()
                if rest:
                    nxt, problem = _roadmap_item_field(lines, i, rest, cur_item)
                    if problem:
                        return None, problem
                    i = nxt
                else:
                    i += 1
                continue
            if indent == 4 and cur_item is not None:
                nxt, problem = _roadmap_item_field(lines, i, stripped, cur_item)
                if problem:
                    return None, problem
                i = nxt
                continue
            return None, f"line {i + 1}: unexpected indentation in the items section"
        return None, f"line {i + 1}: content before any roadmap section"

    for label, value in (("start", start_s), ("deadline", deadline_s)):
        if value and not _DATE_RE.fullmatch(value):
            return None, f"`{label}:` is {value!r}; a YYYY-MM-DD date is expected"
        if value:
            try:
                date.fromisoformat(value)
            except ValueError:
                return None, f"`{label}:` is {value!r}; not a real calendar date"

    return {
        "mode": mode_value, "start": start_s, "deadline": deadline_s,
        "groups": groups, "items": items,
    }, ""


def roadmap_item_states(
    text: str,
    issue_states: dict[int, str] | None = None,
) -> tuple[dict | None, str]:
    """(read, problem): the per-item derivation read over one
    roadmap source — the cured reader's derivation (#260, #757,
    #1276) stated per item instead of folded into a summary's
    counts, for a consumer that must name the items themselves
    (the roadmap-currency check, issue #1293).

    The read mirrors ``roadmap_summary``'s derivation exactly —
    the same parse (``_parse_roadmap_subset``), the same citation
    collection (``_citations``), the same board rule
    (``_derived_status``) and the same ahead discipline
    (``_stands_ahead``) — so a divergence this read names is the
    divergence the packet's own derivation would name, never a
    second opinion. Each item's record carries its ``id``,
    ``title`` and group, its ``stored`` status, the board's
    derived status as ``board`` (None when the item cites
    nothing — there is nothing to derive), whether it stands
    ahead on its ``ahead:`` stated evidence, the state the
    surfaces carry as ``carried`` (the stored status for an
    ahead item, the board's derivation otherwise), and its
    ``citations``.

    The derivation degrades whole, as the summary's does: when
    no board read stands behind the read (``issue_states`` is
    None) or the read cannot cover a cited issue, the read
    stands ``live: False`` with the reason named and no item
    carries a derived state — a partial read is no read. A
    roadmap citing no issues is live by construction."""
    parsed, problem = _parse_roadmap_subset(text.split("\n"))
    if problem:
        return None, problem
    items = parsed["items"]
    mode = "pillars" if parsed["mode"] == "pillars" else "milestones"
    group_key = "pillar" if mode == "pillars" else "milestone"
    cited = [(it, _citations(it)) for it in items]
    cited = [(it, nums) for it, nums in cited if nums]

    live = True
    reason = ""
    if cited and issue_states is None:
        live = False
        reason = (
            "no board read stands behind the read — the item "
            "states are the source's stored statuses, underived"
        )
    elif cited:
        missing = [
            (it, [n for n in nums if n not in issue_states])
            for it, nums in cited
        ]
        missing = [(it, nums) for it, nums in missing if nums]
        if missing:
            names = ", ".join(
                f"item {it['id']} (issue "
                f"{', '.join(str(n) for n in nums)})"
                for it, nums in missing
            )
            live = False
            reason = (
                f"the issue(s) cited by {names} could not be "
                "read in the board read — a partial read is "
                "no read"
            )

    records: list[dict] = []
    cited_by_item = {id(it): nums for it, nums in cited}
    for it in items:
        nums = cited_by_item.get(id(it), [])
        board = None
        ahead = False
        if live and nums:
            board = _derived_status([issue_states[n] for n in nums])
            ahead = _stands_ahead(it, board)
        carried = it["status"] if (board is None or ahead) else board
        records.append({
            "id": it["id"], "title": it["title"],
            "group": it[group_key], "stored": it["status"],
            "board": board, "ahead": ahead, "carried": carried,
            "citations": nums,
        })
    return {"live": live, "reason": reason, "items": records}, ""


def roadmap_summary(
    text: str,
    today: date,
    issue_states: dict[int, str] | None = None,
    stamp: dict | None = None,
    head: dict | None = None,
) -> tuple[dict | None, str]:
    """(section, problem) for one roadmap source's text.

    The counting mirrors the roadmap model: an item's group is its
    ``pillar:`` in pillar mode, its ``milestone:`` otherwise; an
    item is stretch when it or its group is marked; the counted
    total is the plan (assigned, non-stretch), with stretch joining
    once every plan item is done (the stretch phase); pen items
    never count.

    The states counted are DERIVED, like the model's (#260,
    #264): an item citing issues takes its state from
    ``issue_states`` — the run's own live read of the repo's
    issues, {number: state} — a ``manual:`` item keeps its
    declared (stored) state, and an item citing nothing has
    nothing to derive. A cited item carrying ``ahead:`` stated
    evidence whose stored status stands ahead of the board's
    derivation keeps its stored status (#757) and is named in
    the derivation entry's ``ahead`` list rather than
    ``changed``; a stored ``done`` is never honored over an
    open cited issue. The section then carries a ``derivation``
    entry: ``{"state": "live", "changed": [...]}`` naming the
    items whose derived state differs from the stored fallback,
    or ``{"state": "source-state", "reason": ...}`` when the
    derivation could not run — no board read stands behind the
    summary (``issue_states`` is None, the checkout transport),
    or a cited issue is missing from the read (a partial read is
    no read: the whole derivation degrades, never half of it).
    A roadmap citing no issues carries no ``derivation`` entry —
    there is nothing to derive and nothing to confess, exactly
    as the doc surfaces print no derivation line for one.

    A caller standing on a stored run stamp (issue #875) passes
    it as ``stamp`` with the source identity it read the text
    at as ``head``: when the stamp's head and its citation
    fingerprint — each cited number's state in the board read,
    or *uncovered* — both match this run's, the stamped per-item
    outcomes and derivation entry are applied and the entry
    names the reuse (``reused_stamp``), instead of the
    derivation running again over identical inputs. Either way,
    when ``head`` is given the section carries a ``stamp``
    entry — the head, the fingerprint, the per-item outcomes,
    and whether they were reused — for the caller to persist
    as the repo's new stamp."""
    parsed, problem = _parse_roadmap_subset(text.split("\n"))
    if problem:
        return None, problem
    mode_value = parsed["mode"]
    start_s = parsed["start"]
    deadline_s = parsed["deadline"]
    groups = parsed["groups"]
    items = parsed["items"]

    # Derivation, before any counting: cited items take their
    # state from the board read; the rest keep the stored state
    # (a manual item's declared state, or an uncited item's —
    # there is nothing to derive for either). When the read
    # cannot cover every citation, nothing is derived: the
    # counts below stand on the stored statuses and the section
    # says so, so the provenance printed beside them never
    # covers a non-derived figure.
    cited = [(it, _citations(it)) for it in items]
    cited = [(it, nums) for it, nums in cited if nums]
    # The citation fingerprint (issue #875): the derivation's
    # exact inputs from this run's board read — each cited
    # number's state, or None where the read did not cover it
    # (or where no board read stands behind the summary at
    # all). A stored stamp whose head and fingerprint both
    # match this run's has already paid for this derivation:
    # its outcomes are applied below and named as reused.
    fingerprint: dict[str, str | None] | None = None
    if cited:
        fingerprint = {}
        for _item, nums in cited:
            for number in nums:
                fingerprint[str(number)] = (
                    issue_states.get(number)
                    if issue_states is not None
                    else None
                )
    outcomes: dict[str, str] = {}
    stamp_reused = False
    stored_derivation = (
        stamp.get("derivation") if isinstance(stamp, dict) else None
    )
    derivation: dict | None = None
    if (
        cited
        and isinstance(stamp, dict)
        and head is not None
        and isinstance(stored_derivation, dict)
        and stamp.get("head") == head
        and stamp.get("citations") == fingerprint
    ):
        stamp_reused = True
        outcomes = dict(stamp.get("items") or {})
        for item, _nums in cited:
            if item["id"] in outcomes:
                item["status"] = outcomes[item["id"]]
        derivation = copy.deepcopy(stored_derivation)
        derivation["reused_stamp"] = {
            "run_at": stamp["run_at"],
            "head": _stamp_head_words(head),
        }
    elif cited:
        if issue_states is None:
            derivation = {
                "state": "source-state",
                "reason": (
                    "the roadmap was read from a local checkout; "
                    "the packet derives item state only from the "
                    "live issue read that stands behind a GitHub "
                    "roadmap read, and no such read stands behind "
                    "this summary"
                ),
            }
        else:
            missing = [
                (it, [n for n in nums if n not in issue_states])
                for it, nums in cited
            ]
            missing = [(it, nums) for it, nums in missing if nums]
            if missing:
                names = ", ".join(
                    f"item {it['id']} (issue "
                    f"{', '.join(str(n) for n in nums)})"
                    for it, nums in missing
                )
                derivation = {
                    "state": "source-state",
                    "reason": (
                        f"the issue(s) cited by {names} could not "
                        "be read in this run's GitHub read of the "
                        "repo's issues — the read failed to cover "
                        "them; a partial read is no read"
                    ),
                }
            else:
                changed: list[str] = []
                ahead: list[str] = []
                for it, nums in cited:
                    derived = _derived_status(
                        [issue_states[n] for n in nums]
                    )
                    if _stands_ahead(it, derived):
                        # The stated item (#757): its stored
                        # status stands ahead of the board's
                        # derivation on its `ahead:` evidence,
                        # so the stored status is the state the
                        # counts carry — named in the derivation
                        # entry's `ahead` list, not `changed`:
                        # the source and the board do not
                        # disagree here, the source declares a
                        # standing lead.
                        ahead.append(it["id"])
                        continue
                    if derived != it["status"]:
                        it["status"] = derived
                        changed.append(it["id"])
                derivation = {"state": "live", "changed": changed}
                if ahead:
                    derivation["ahead"] = ahead
                outcomes = {
                    item["id"]: item["status"] for item, _nums in cited
                }

    mode = "pillars" if mode_value == "pillars" else "milestones"
    group_key = "pillar" if mode == "pillars" else "milestone"
    by_id = {g["id"]: g for g in groups}

    def is_stretch(it: dict) -> bool:
        if _truthy(it["stretch"]):
            return True
        group = by_id.get(it[group_key])
        return group is not None and _truthy(group["stretch"])

    assigned = [it for it in items if it[group_key]]
    pen = [it for it in items if not it[group_key]]
    plan = [it for it in assigned if not is_stretch(it)]
    stretch = [it for it in assigned if is_stretch(it)]
    stretch_phase = all(it["status"] == "done" for it in plan)
    counted = assigned if stretch_phase else plan
    done = sum(1 for it in counted if it["status"] == "done")
    total = len(counted)
    summary: dict = {
        "mode": mode,
        "done": done,
        "total": total,
        "percent": int(100 * done / total + 0.5) if total else 0,
        "holding_pen": {
            "items": len(pen),
            "done": sum(1 for it in pen if it["status"] == "done"),
        },
        "stretch": {
            "items": len(stretch),
            "done": sum(1 for it in stretch if it["status"] == "done"),
            "phase": stretch_phase,
        },
    }
    if derivation is not None:
        summary["derivation"] = derivation
    if head is not None:
        # The run stamp's packet face (issue #875): the head
        # the derivation stands on, the citation fingerprint
        # and per-item outcomes it produced (or reused), and
        # the run time it was born at — this run's, filled in
        # by the caller, when fresh; the stamp's own when
        # reused, so the packet names the run its figures
        # actually rest on.
        summary["stamp"] = {
            "run_at": stamp["run_at"] if stamp_reused else None,
            "head": head,
            "citations": fingerprint or {},
            "items": outcomes,
            "reused": stamp_reused,
        }
    if start_s:
        summary["start"] = start_s
    if deadline_s:
        summary["deadline"] = deadline_s
    pace = _pace(start_s, deadline_s, done, total, today)
    if pace is not None:
        summary["pace"] = pace
    return summary, ""


def _checkout_provenance(checkout: Path) -> dict:
    """Where the roadmap file being read actually stands, so a
    stale copy wired into ``checkouts:`` is visible in the packet
    itself instead of reporting old progress under a clean PASS
    (issue #171).

    A plain folder (no ``.git``) is honestly ``versioned: False``
    — the section still works, the signal just says what it is.
    A git checkout reports its HEAD short sha, its branch (None
    when HEAD is detached), and ``roadmap_dirty``: whether
    design/roadmap.yaml itself carries uncommitted changes. The
    dirty scope is the roadmap file, not the whole tree — the
    packet reads exactly that file, so unrelated work in progress
    elsewhere in the tree does not make its numbers stale, and a
    dirty roadmap file is precisely the copy whose numbers may
    not match any commit. A failed probe degrades its field to
    None (unknown), never fails the section."""
    if not (checkout / ".git").exists():
        return {"versioned": False}
    code, out, _err = _git(checkout, "rev-parse", "--short", "HEAD", timeout=30)
    head = out if code == 0 else None
    if head is None:
        return {
            "versioned": True, "head": None, "branch": None,
            "roadmap_dirty": None,
        }
    code, out, _err = _git(
        checkout, "symbolic-ref", "--short", "-q", "HEAD", timeout=30
    )
    branch = out if code == 0 else None
    code, out, _err = _git(
        checkout, "status", "--porcelain", "--", "design/roadmap.yaml",
        timeout=30,
    )
    status = out if code == 0 else None
    return {
        "versioned": True,
        "head": head.strip(),
        "branch": branch.strip() if branch and branch.strip() else None,
        "roadmap_dirty": None if status is None else bool(status.strip()),
    }


def _provenance_words(prov: dict) -> str:
    """The provenance in one compact clause for the summary line,
    e.g. ``checkout main@5b8e61f, clean``."""
    if not prov.get("versioned"):
        return "checkout unversioned"
    head = prov.get("head")
    if not head:
        return "checkout provenance unknown"
    branch = prov.get("branch")
    words = f"checkout {branch}@{head}" if branch else f"checkout detached@{head}"
    dirty = prov.get("roadmap_dirty")
    if dirty is True:
        words += ", roadmap file has uncommitted changes"
    elif dirty is False:
        words += ", clean"
    return words


def _summary_or_problem(
    repo: str,
    text: str,
    today: date,
    issue_states: dict[int, str] | None = None,
    stamp: dict | None = None,
    head: dict | None = None,
) -> tuple[dict | None, str]:
    """(section, note): roadmap_summary with the refusal wording
    both transports share — a source outside the summary subset
    comes back as a note naming why, in the same words whichever
    read produced the text. The run stamp and the source's head
    identity thread through to the summary (issue #875)."""
    section, problem = roadmap_summary(
        text, today, issue_states, stamp=stamp, head=head
    )
    if problem:
        return None, (
            f"roadmap not summarised for {repo}: design/roadmap.yaml "
            f"is outside the summary reader's subset ({problem})"
        )
    return section, ""


def _roadmap_section(
    root: Path, config: Config, repo: str, today: date,
    read: str = DEFAULT_READ,
    issue_states: dict[int, str] | None = None,
    stamp: dict | None = None,
) -> tuple[dict | None, str, bool]:
    """(section, note, read_failed) for one repo's roadmap.

    The transport is the run's read source for the repo. The
    checkout read stands on a configured local checkout. No
    checkout: a note, no section. A checkout with no
    design/roadmap.yaml: no section and no note — the repo simply
    has no roadmap, and the packet omits the section entirely. A
    checkout that is not there, or a source outside the summary
    subset: a note naming why. A read section carries its
    provenance (see :func:`_checkout_provenance` and
    :func:`_github_roadmap`), so which copy was read is part of
    the packet, not an assumption behind it. ``read_failed`` is
    the GitHub transport's failure signal — a checkout read never
    sets it, so checkout-mode watermark behaviour is exactly what
    it has always been.

    ``issue_states`` is the run's live read of the repo's issues
    (from :func:`_read_repo`); it threads to the GitHub transport
    only. The checkout transport deliberately derives nothing:
    its text is a local copy whose relationship to the live
    board is exactly what is unmeasured, so its figures carry
    the source-state naming whenever the roadmap cites issues."""
    if read == "github":
        return _github_roadmap(repo, today, issue_states, stamp)
    raw_path = config.checkouts.get(repo)
    if not raw_path:
        return None, (
            f"roadmap not read for {repo}: no local checkout is "
            f"configured for it in {CONFIG_REL} (checkouts:)"
        ), False
    checkout = Path(raw_path).expanduser()
    if not checkout.is_absolute():
        checkout = root / checkout
    checkout = checkout.resolve()
    if not checkout.is_dir():
        return None, (
            f"roadmap not read for {repo}: the configured checkout "
            f"{checkout} is not a directory"
        ), False
    source = tree_path(checkout, 'design') / "roadmap.yaml"
    if not source.exists():
        return None, "", False
    try:
        text = source.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None, f"roadmap not read for {repo}: {source} cannot be read as UTF-8 text", False
    provenance = _checkout_provenance(checkout)
    # The stamp's head identity for a checkout (issue #875):
    # the provenance's own fields plus a hash of the roadmap
    # text itself, so a dirty file's identity is the copy
    # actually read, not the commit it diverges from.
    head = {
        "source": "checkout",
        "head": provenance.get("head"),
        "branch": provenance.get("branch"),
        "roadmap_dirty": provenance.get("roadmap_dirty"),
        "text_sha256": hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest(),
    }
    section, note = _summary_or_problem(
        repo, text, today, stamp=stamp, head=head
    )
    if note:
        return None, note, False
    assert section is not None
    section["checkout"] = provenance
    return section, "", False


ROADMAP_REPO_PATH = "design/roadmap.yaml"


def _github_roadmap_absent(repo: str) -> bool:
    """Whether GitHub positively shows the repo carries no
    design/roadmap.yaml: the design/ listing answers without the
    file in it, or the root listing answers without a design/
    entry at all. A `gh` call answers None for a 404 and for a
    network failure alike, so absence is only ever claimed from a
    listing that DID answer — anything less is a failed read,
    never a silent omission."""
    listing = _gh_json("api", f"repos/{repo}/contents/design")
    if isinstance(listing, list):
        return all(
            not (isinstance(entry, dict) and entry.get("name") == "roadmap.yaml")
            for entry in listing
        )
    root_listing = _gh_json("api", f"repos/{repo}/contents")
    if isinstance(root_listing, list):
        return all(
            not (isinstance(entry, dict) and entry.get("name") == "design")
            for entry in root_listing
        )
    return False


def _github_roadmap(
    repo: str, today: date,
    issue_states: dict[int, str] | None = None,
    stamp: dict | None = None,
) -> tuple[dict | None, str, bool]:
    """(section, note, read_failed): the roadmap read from the
    repo's default branch on GitHub, through the same `gh` seam
    as the issue/PR reads — the contents API returns the file's
    text (base64) and its blob sha in one call, and the summary
    reader above does the counting, exactly as for a checkout:
    one parser, two transports. No local checkout is consulted,
    so a stale or missing one cannot freeze the numbers (#216).

    ``issue_states`` (the run's issue read of this same repo)
    lets the summary derive cited items' states from the board:
    the roadmap text and the issue states then come from the
    same GitHub universe in the same run, which is the only
    pairing derivation is honest over.

    The section carries ``github`` provenance — the default
    branch's name and the blob sha the API returned — and never a
    ``checkout`` key, so the two sources cannot be mistaken for
    each other. A repo GitHub shows carrying no roadmap omits the
    section silently, as in checkout mode. A transport failure
    (no `gh`, no network, an undecodable answer) degrades the
    section to a note and reports ``read_failed`` — the caller
    holds the repo's watermark, the anti-silent-loss rule."""
    failed = (
        f"roadmap not read for {repo}: the GitHub read of "
        f"{ROADMAP_REPO_PATH} failed (no network, or `gh` is not "
        "signed in)"
    )
    if not _gh_on_path():
        return None, (
            f"roadmap not read for {repo}: the GitHub CLI (`gh`) "
            "is not on PATH; the github roadmap read goes through "
            "it. Install gh from https://cli.github.com and run "
            "`gh auth login` once"
        ), True
    info = _gh_json("api", f"repos/{repo}")
    ref = None
    if isinstance(info, dict) and isinstance(info.get("default_branch"), str):
        ref = info["default_branch"]
    blob = _gh_json("api", f"repos/{repo}/contents/{ROADMAP_REPO_PATH}")
    content = blob.get("content") if isinstance(blob, dict) else None
    if not isinstance(content, str) or (not content and blob.get("size")):
        if _github_roadmap_absent(repo):
            return None, "", False
        return None, failed, True
    try:
        text = base64.b64decode(content).decode("utf-8-sig")
    except (ValueError, UnicodeDecodeError):
        return None, failed, True
    sha = blob.get("sha")
    # The stamp's head identity for a GitHub read (issue
    # #875): the ref and the blob sha the API returned — the
    # same pair the section's provenance carries. A read
    # whose blob carries no sha has no identity to stamp or
    # reuse against, so it passes none.
    head = (
        {"source": "github", "ref": ref, "sha": sha}
        if isinstance(sha, str) and sha
        else None
    )
    section, note = _summary_or_problem(
        repo, text, today, issue_states, stamp=stamp, head=head
    )
    if note:
        return None, note, False
    assert section is not None
    section["github"] = {
        "ref": ref,
        "sha": sha if isinstance(sha, str) and sha else None,
    }
    return section, "", False


def _github_words(prov: dict) -> str:
    """The GitHub provenance in one compact clause for the summary
    line, e.g. ``github main@1a8e1eddb513`` — the ref and blob sha
    the API returned, each degrading to absent rather than
    invented."""
    ref = prov.get("ref")
    sha = prov.get("sha")
    if sha:
        return f"github {ref}@{sha[:12]}" if ref else f"github @{sha[:12]}"
    if ref:
        return f"github {ref}"
    return "github provenance unknown"


def _db_words(prov: dict) -> str:
    """The database provenance in one compact clause, e.g.
    ``db gameright_signal@2026-12-22T22:00:00Z`` — the
    database's own name and the clock it was read at."""
    database = prov.get("database")
    read_at = prov.get("read_at")
    if database and read_at:
        return f"db {database}@{read_at}"
    if database:
        return f"db {database}"
    return "db provenance unknown"


class DbReadError(Exception):
    """A db read that could not answer. The message is safe
    to print: it does not carry a connection string."""


# Tests replace this with a callable ``(deployment, repo) ->
# records``. The default reads the prepared views.
_db_reader = None


def _deployment_domain(deployment: str) -> tuple[str, str]:
    """(connection string, problem) for one signal deployment.

    The problem never includes the connection string. The
    pointer is the deployment's declared domain database
    (deployment.json's ``domain`` key, GR #1837): a
    deployment declaring no domain database names no home
    for this read, and a declared database that is not
    PostgreSQL is refused — the domain record stands on
    PostgreSQL."""
    path = Path(deployment).expanduser() / "deployment.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return "", f"{path} cannot be read as a signal deployment"
    domain = data.get("domain") if isinstance(data, dict) else None
    if not isinstance(domain, str) or not domain.strip():
        return "", (f"the deployment at {deployment} names no "
                    "domain database")
    try:
        from gameright.signal.journal import journal_backend_for
    except ImportError:
        return "", "the domain read layer is not installed"
    if journal_backend_for(domain.strip()) != "postgres":
        return "", (
            f"the deployment at {deployment} is not on PostgreSQL"
        )
    return domain.strip(), ""


def _load_db_records(watch: Watch, repo: str) -> dict:
    """The prepared-view records for one repo. A failure
    raises :class:`DbReadError`."""
    deployment = watch.db_deployment or os.environ.get(
        "GAMERIGHT_SIGNAL_DEPLOYMENT", ""
    )
    if _db_reader is not None:
        try:
            loaded = _db_reader(deployment, repo)
        except DbReadError:
            raise
        except Exception:
            raise DbReadError(
                f"db read for {repo}: the domain read did not answer"
            ) from None
        if not isinstance(loaded, dict):
            raise DbReadError(
                f"db read for {repo}: the domain read did not "
                "answer with records"
            )
        return loaded
    dsn = ""
    if deployment:
        dsn, problem = _deployment_domain(deployment)
        if problem:
            raise DbReadError(f"db read for {repo}: {problem}")
    else:
        dsn = os.environ.get("GAMERIGHT_DOMAIN_DSN", "")
    if not dsn:
        raise DbReadError(
            f"db read for {repo}: no signal deployment is "
            "configured (db.deployment in design/status.yaml, "
            "or GAMERIGHT_SIGNAL_DEPLOYMENT)"
        )
    try:
        from gameright.signal.statusread import (
            StatusReadError, read_repo,
        )
    except ImportError:
        raise DbReadError(
            f"db read for {repo}: the domain read layer is not "
            "installed"
        ) from None
    try:
        loaded = read_repo(dsn, repo)
    except StatusReadError as exc:
        raise DbReadError(str(exc)) from None
    return loaded


def _db_moment_problem(repo: str, issues: list, prs: list) -> str:
    """A named refusal when a row the window must classify
    carries no moment. An open count alone is not a window."""
    for row in issues:
        number = row.get("number")
        if not row.get("opened_at"):
            return (
                f"db read for {repo}: issue {number} carries no "
                "opened_at in standing_status_issues, so the "
                "window cannot be counted"
            )
        if str(row.get("state") or "").lower() == "closed" and not row.get(
            "closed_at"
        ):
            return (
                f"db read for {repo}: issue {number} is closed and "
                "standing_status_issues carries no closed_at, so "
                "the window cannot be counted"
            )
    for row in prs:
        number = row.get("number")
        if not row.get("opened_at"):
            return (
                f"db read for {repo}: pull request {number} carries "
                "no opened_at in standing_status_pull_requests, so "
                "the window cannot be counted"
            )
        if str(row.get("state") or "").lower() == "merged" and not row.get(
            "merged_at"
        ):
            return (
                f"db read for {repo}: pull request {number} is merged "
                "and standing_status_pull_requests carries no "
                "merged_at, so the window cannot be counted"
            )
    return ""


def _db_board_records(
    issues: list, prs: list
) -> tuple[list[dict], list[dict]]:
    """View rows in the shape the window counter and the door
    axis already read from a GitHub list."""
    issue_records = []
    for row in issues:
        state = str(row.get("state") or "").lower()
        issue_records.append({
            "number": int(row["number"]),
            "title": str(row.get("title") or ""),
            "state": "OPEN" if state == "open" else "CLOSED",
            "createdAt": row.get("opened_at") or "",
            "closedAt": row.get("closed_at"),
            "body": str(row.get("body") or ""),
        })
    pr_records = []
    for row in prs:
        state = str(row.get("state") or "").lower()
        if state == "merged":
            gh_state = "MERGED"
        elif state == "closed":
            gh_state = "CLOSED"
        else:
            gh_state = "OPEN"
        pr_records.append({
            "number": int(row["number"]),
            "title": str(row.get("title") or ""),
            "state": gh_state,
            "createdAt": row.get("opened_at") or "",
            "mergedAt": row.get("merged_at"),
            "files": [
                {"path": str(path)} for path in (row.get("files") or [])
            ],
        })
    return issue_records, pr_records


def _db_axis(repo: str, documents: list, records: dict, section: dict):
    """(axis, problem) from the document view. No routes.yaml
    in a listing that answered is a repo with no map. A
    routes file that does not parse cannot answer the door
    counts, and that is a problem."""
    from .statusdoors import DoorMap, build_axis, parse_codemap

    by_path = {str(item.get("path")): item for item in documents}
    if "design/routes.yaml" not in by_path:
        return None, ""
    routes = parse_routes(str(by_path["design/routes.yaml"].get("body") or ""))
    if not isinstance(routes, dict) or not routes:
        return None, (
            f"db read for {repo}: design/routes.yaml in "
            "standing_status_documents could not be parsed, so "
            "the door counts cannot be read"
        )
    codemap = by_path.get("design/code-map.md")
    rows = (
        parse_codemap(str(codemap.get("body") or ""))
        if codemap is not None else None
    )
    axis, issue_addresses, pr_addresses = build_axis(
        DoorMap(routes, rows),
        {"source": "db"},
        records.get("issues") or [],
        records.get("prs") or [],
        section,
    )
    for entry in section["issues"]["new"] + section["issues"]["closed"]:
        entry["address"] = issue_addresses.get(entry["number"], "")
    for entry in section["prs"]["merged"] + section["prs"]["open"]:
        entry["address"] = pr_addresses.get(entry["number"], "")
    return axis, ""


def _db_roadmap(
    repo: str, documents: list, today: date,
    issue_states: dict[int, str], provenance: dict,
):
    """(section, note, read_failed) for the roadmap text in
    the document view. A listing that answered without
    design/roadmap.yaml omits the section. Empty text, or a
    text outside the summary subset, is a named failure of
    the roadmap read."""
    by_path = {str(item.get("path")): item for item in documents}
    if "design/roadmap.yaml" not in by_path:
        return None, "", False
    doc = by_path["design/roadmap.yaml"]
    text = str(doc.get("body") or "")
    if not text.strip():
        return None, (
            f"roadmap not read for {repo}: standing_status_documents "
            "carries design/roadmap.yaml with no text"
        ), True
    sha = doc.get("sha")
    head = {
        "source": "db",
        "database": provenance.get("database"),
        "read_at": provenance.get("read_at"),
        "sha": sha if isinstance(sha, str) and sha else None,
    }
    section, note = _summary_or_problem(
        repo, text, today, issue_states, head=head
    )
    if note:
        return None, note, True
    assert section is not None
    section["db"] = {
        "database": provenance.get("database"),
        "read_at": provenance.get("read_at"),
        "sha": sha if isinstance(sha, str) and sha else None,
    }
    return section, "", False


def _db_repo_section(
    watch: Watch, repo: str, since: datetime | None, moment: datetime,
):
    """(section, problem, issue_states, notes, roadmap_failed).

    The db transport never consults ``gh`` and never reuses a
    stamp. A view that cannot answer is a problem, and the
    caller keeps the watermark where it stands."""
    try:
        loaded = _load_db_records(watch, repo)
    except DbReadError as exc:
        return {}, str(exc), {}, [], False
    issues = loaded.get("issues") or []
    prs = loaded.get("prs") or []
    documents = loaded.get("documents") or []
    if not isinstance(issues, list) or not isinstance(prs, list) or not isinstance(documents, list):
        return {}, (
            f"db read for {repo}: the prepared views did not "
            "answer with issue, pull request, and document lists"
        ), {}, [], False
    if not documents:
        return {}, (
            f"db read for {repo}: standing_status_documents carries "
            "no design documents, so the roadmap and the door "
            "counts cannot be read"
        ), {}, [], False
    problem = _db_moment_problem(repo, issues, prs)
    if problem:
        return {}, problem, {}, [], False
    provenance = {
        "database": str(loaded.get("database") or ""),
        "read_at": str(loaded.get("read_at") or ""),
    }
    if not provenance["database"] or not provenance["read_at"]:
        return {}, (
            f"db read for {repo}: the domain database did not name "
            "itself and the time it was read"
        ), {}, [], False
    issue_records, pr_records = _db_board_records(issues, prs)
    section, issue_states = _section_from_records(
        repo, issue_records, pr_records, since
    )
    records = {"issues": issue_records, "prs": pr_records}
    axis, door_problem = _db_axis(repo, documents, records, section)
    if door_problem:
        return {}, door_problem, {}, [], False
    notes: list[str] = []
    roadmap, note, roadmap_failed = _db_roadmap(
        repo, documents, moment.date(), issue_states, provenance
    )
    section["read"] = "ok"
    section["db"] = dict(provenance)
    section["window"] = {
        "since": _iso(since) if since is not None else None,
        "until": _iso(moment),
        "baseline": since is None,
    }
    if axis is not None:
        section["doors"] = axis
    if roadmap is not None:
        section["roadmap"] = roadmap
    if note:
        notes.append(note)
    return section, "", issue_states, notes, roadmap_failed


# ---------------------------------------------------------------------------
# one repo's GitHub read — issues and PRs through gh.
# ---------------------------------------------------------------------------


def _entries(records: object) -> list[dict]:
    """gh's JSON list → the dict records with an integer number."""
    if not isinstance(records, list):
        return []
    return [
        rec for rec in records
        if isinstance(rec, dict) and isinstance(rec.get("number"), int)
    ]


def _brief(rec: dict) -> dict:
    return {"number": rec["number"], "title": str(rec.get("title") or "")}


# The list read's opening window and its growth ceiling
# (issue #876): a `gh` list call answers the NEWEST `--limit`
# records, so a read that comes back exactly full may be a
# truncation rather than the whole set. The read quadruples
# its window while reads come back full; a short read is the
# proof the set is whole. A window still full at the ceiling
# is a problem, never a partial board.
_LIST_WINDOW = 1000
_LIST_WINDOW_CEILING = 1_000_000


def _gh_list(
    repo: str, verb: str, noun: str, fields: str
) -> tuple[list | None, str]:
    """(records, problem): one repo's whole `gh <verb> list`
    read, its window grown until the read proves itself
    complete (issue #876).

    The packet's issue read once stood on a single 1000-record
    window: on any repo past 1000 issues the older tail was
    silently absent, and every roadmap citation into the tail
    degraded as though the issue did not exist. This read
    starts at the standing window and quadruples it while a
    read comes back exactly full, so the records it returns
    are the repo's whole set — or the read is a problem: a
    failed call in the caller's plain failure words, and a
    window still full at the growth ceiling in words naming
    the window as the reason."""
    limit = _LIST_WINDOW
    while True:
        records = _gh_json(
            verb, "list", "--repo", repo, "--state", "all",
            "--limit", str(limit), "--json", fields,
        )
        if not isinstance(records, list):
            return None, (
                f"could not read {noun} from {repo} through `gh` "
                "(no network, or `gh` is not signed in)"
            )
        if len(records) < limit:
            return records, ""
        if limit >= _LIST_WINDOW_CEILING:
            return None, (
                f"could not read {noun} from {repo} through "
                f"`gh`: the list read still fills a {limit}-record "
                "window at the growth ceiling, so the read cannot "
                "prove it covers the repo whole"
            )
        limit *= 4


def _read_repo(
    repo: str, since: datetime | None, records_out: dict | None = None
) -> tuple[dict, str, dict[int, str]]:
    """(section, problem, issue_states) for one repo's issues
    and PRs.

    The window is (since, now]: created/closed/merged strictly
    after the watermark. A baseline read (since is None) reports
    the snapshot with empty delta lists — deltas count from the
    baseline run on. Any failed read is a problem and no section:
    never a fabricated zero. ``issue_states`` is the read's
    {number: state} map over every issue it returned — the board
    the roadmap derivation stands on; the list reads grow their
    windows until a short read proves the set whole (see
    :func:`_gh_list`), so the board is the repo's full issue
    set, and a cited issue absent from it is a partial read,
    and the summary degrades accordingly.

    The issue read also carries each issue's ``body`` and the
    PR read each PR's ``files`` — the door axis's witnesses
    (issue #1228): a caller that passes ``records_out`` gets
    the read's full records in it (``issues`` / ``prs``), so
    the axis derives from this same read, never a second one
    that could disagree with it."""
    if not _gh_on_path():
        return {}, (
            "the GitHub CLI (`gh`) is not on PATH; the packet reads "
            "issues and PRs through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once"
        ), {}
    issues, problem = _gh_list(
        repo, "issue", "issues",
        "number,title,state,createdAt,closedAt,body",
    )
    if issues is None:
        return {}, problem, {}
    prs, problem = _gh_list(
        repo, "pr", "PRs",
        "number,title,state,createdAt,mergedAt,files",
    )
    if prs is None:
        return {}, problem, {}
    if records_out is not None:
        records_out["issues"] = issues
        records_out["prs"] = prs
    issue_records = _entries(issues)
    pr_records = _entries(prs)
    section, issue_states = _section_from_records(
        repo, issue_records, pr_records, since
    )
    return section, "", issue_states


def _section_from_records(
    repo: str,
    issue_records: list[dict],
    pr_records: list[dict],
    since: datetime | None,
) -> tuple[dict, dict[int, str]]:
    """The window section both transports share.

    The window is (since, now]: created, closed, and merged
    strictly after the watermark. A baseline (since is None)
    reports the snapshot with empty delta lists."""

    def after(rec: dict, key: str) -> bool:
        if since is None:
            return False
        moment = _parse_ts(rec.get(key))
        return moment is not None and moment > since

    new_issues = sorted(
        (_brief(r) for r in issue_records if after(r, "createdAt")),
        key=lambda e: e["number"],
    )
    closed_issues = sorted(
        (
            _brief(r) for r in issue_records
            if str(r.get("state")) == "CLOSED" and after(r, "closedAt")
        ),
        key=lambda e: e["number"],
    )
    open_issues = sum(
        1 for r in issue_records if str(r.get("state")) == "OPEN"
    )
    merged_prs = sorted(
        (_brief(r) for r in pr_records if after(r, "mergedAt")),
        key=lambda e: e["number"],
    )
    open_prs = sorted(
        (_brief(r) for r in pr_records if str(r.get("state")) == "OPEN"),
        key=lambda e: e["number"],
    )
    section = {
        "repo": repo,
        "issues": {
            "new": new_issues,
            "closed": closed_issues,
            "new_count": len(new_issues),
            "closed_count": len(closed_issues),
            "remaining_open": open_issues,
        },
        "prs": {
            "merged": merged_prs,
            "open": open_prs,
            "merged_count": len(merged_prs),
            "open_count": len(open_prs),
        },
    }
    issue_states = {
        rec["number"]: str(rec.get("state")) for rec in issue_records
    }
    return section, issue_states


# ---------------------------------------------------------------------------
# the run stamp (issue #875): the probes that stand behind a
# whole-repo reuse, and the stored stamp a fresh read leaves.
# ---------------------------------------------------------------------------


def _citation_states_now(
    repo: str, numbers: list[int]
) -> dict[str, str | None] | None:
    """The cited issues' current states, re-read in one GraphQL
    call: {number-as-string: state, or None for an issue GitHub
    no longer has}. None — the whole answer — when the call
    fails or its shape is not the one the query names: a probe
    that cannot answer is *changed*, never *unchanged*. A cited
    issue that answers null reads as uncovered, exactly as the
    citation fingerprint records it."""
    owner, _, name = repo.partition("/")

    def esc(text: str) -> str:
        return text.replace("\\", "\\\\").replace('"', '\\"')

    fields = " ".join(
        f"c{k}: issue(number: {number}) {{ state }}"
        for k, number in enumerate(numbers)
    )
    query = (
        f'query {{ repository(owner: "{esc(owner)}", '
        f'name: "{esc(name)}") {{ {fields} }} }}'
    )
    resp = _gh_json("api", "graphql", "-f", f"query={query}")
    if not isinstance(resp, dict):
        return None
    data = resp.get("data")
    repository = data.get("repository") if isinstance(data, dict) else None
    if not isinstance(repository, dict):
        return None
    states: dict[str, str | None] = {}
    for k, number in enumerate(numbers):
        entry = repository.get(f"c{k}")
        if entry is None:
            states[str(number)] = None
        elif isinstance(entry, dict) and isinstance(
            entry.get("state"), str
        ):
            states[str(number)] = entry["state"]
        else:
            return None
    return states


def _stamp_reuse(
    root: Path,
    config: Config,
    watch: Watch,
    repo: str,
    stamp: dict,
    since: datetime | None,
    moment: datetime,
) -> tuple[dict, dict[int, str]] | None:
    """The stamp reuse, guarded: the probes are an evidence
    layer over the full read, never a new way for a run to
    fail — any probe that raises or misanswers declines to
    the full read, exactly as a probe that answers *changed*
    does."""
    try:
        return _stamp_reuse_probed(
            root, config, watch, repo, stamp, since, moment
        )
    except Exception:
        return None


def _stamp_reuse_probed(
    root: Path,
    config: Config,
    watch: Watch,
    repo: str,
    stamp: dict,
    since: datetime | None,
    moment: datetime,
) -> tuple[dict, dict[int, str]] | None:
    """(section, issue_states) reusing the repo's run stamp, or
    None to read in full (issue #875).

    The probes — each a light read, each required to answer
    positively; any failure, ambiguity or mismatch declines
    the reuse and the run reads in full, exactly as a run with
    no stamp does:

    - the repo's open count (the repository read's own
      ``open_issues_count``, open issues and PRs together)
      against the stamp's;
    - the roadmap source identity: for a GitHub read, the
      roadmap blob's sha on the default branch; for a
      checkout, its HEAD, branch, dirty flag and the roadmap
      text's own hash;
    - board activity: the issues read ``since`` the stamp's
      run time must come back empty, and short of a full
      page — any record touched since the stamp, or a page
      too full to prove the set whole, declines;
    - the cited issues' states, re-read directly, against
      the stamp's citation fingerprint.

    A reuse that stands builds the repo's section from the
    stamp's stored section: the new window's delta lists are
    empty by the activity probe's own evidence, the counts
    and the roadmap are the stamp's, and the derivation names
    the stamp it rests on. The reuse is only ever attempted
    over a window that starts at or after the stamp's run
    time — the probes cover (stamp, now], so a window
    reaching back before the stamp could hide deltas the
    probes never saw."""
    if since is None or _iso(since) < stamp["run_at"]:
        return None
    if not _gh_on_path():
        return None
    info = _gh_json("api", f"repos/{repo}")
    if not isinstance(info, dict):
        return None
    open_total = info.get("open_issues_count")
    if not isinstance(open_total, int) or open_total != stamp["open_total"]:
        return None
    if watch.read_for(repo) == "github":
        blob = _gh_json(
            "api", f"repos/{repo}/contents/{ROADMAP_REPO_PATH}"
        )
        content = blob.get("content") if isinstance(blob, dict) else None
        sha = blob.get("sha") if isinstance(blob, dict) else None
        if not isinstance(content, str) or not isinstance(sha, str) or not sha:
            return None
        ref = info.get("default_branch")
        head_now: dict = {
            "source": "github",
            "ref": ref if isinstance(ref, str) else None,
            "sha": sha,
        }
    else:
        raw_path = config.checkouts.get(repo)
        if not raw_path:
            return None
        checkout = Path(raw_path).expanduser()
        if not checkout.is_absolute():
            checkout = root / checkout
        checkout = checkout.resolve()
        source = tree_path(checkout, 'design') / "roadmap.yaml"
        if not checkout.is_dir() or not source.exists():
            return None
        try:
            text = source.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return None
        provenance = _checkout_provenance(checkout)
        head_now = {
            "source": "checkout",
            "head": provenance.get("head"),
            "branch": provenance.get("branch"),
            "roadmap_dirty": provenance.get("roadmap_dirty"),
            "text_sha256": hashlib.sha256(
                text.encode("utf-8")
            ).hexdigest(),
        }
    if head_now != stamp["head"]:
        return None
    activity = _gh_json(
        "api",
        f"repos/{repo}/issues?since={stamp['run_at']}"
        "&state=all&per_page=100",
    )
    if not isinstance(activity, list) or len(activity) >= 100 or activity:
        return None
    citations = stamp["citations"]
    if citations:
        numbers = sorted(int(number) for number in citations)
        if _citation_states_now(repo, numbers) != citations:
            return None
    section = copy.deepcopy(stamp["section"])
    section["window"] = {
        "since": _iso(since) if since is not None else None,
        "until": _iso(moment),
        "baseline": since is None,
    }
    # The stored section's delta lists are the stamp run's
    # window, not this one: this window's are empty, by the
    # activity probe's evidence above. The open lists and
    # counts are the stamp's, probed unchanged.
    section["issues"]["new"] = []
    section["issues"]["closed"] = []
    section["issues"]["new_count"] = 0
    section["issues"]["closed_count"] = 0
    section["prs"]["merged"] = []
    section["prs"]["merged_count"] = 0
    roadmap = section["roadmap"]
    derivation = roadmap.get("derivation")
    if isinstance(derivation, dict):
        derivation["reused_stamp"] = {
            "run_at": stamp["run_at"],
            "head": _stamp_head_words(stamp["head"]),
        }
    entry = roadmap.get("stamp")
    if isinstance(entry, dict):
        entry["reused"] = True
    issue_states = {
        int(number): state
        for number, state in stamp["issue_states"].items()
    }
    return section, issue_states


def _stamp_from_section(
    section: dict, issue_states: dict[int, str], moment: datetime
) -> dict | None:
    """The stored run stamp for one repo's fresh read (issue
    #875), or None when the roadmap carries no stamp entry —
    a read with no head identity has nothing to stamp. The
    stored section is the section as built, minus its window
    (each run's window is its own) and with the derivation's
    reuse naming removed: the stamp records the derivation
    itself, and a later reuse names itself when it happens."""
    roadmap = section.get("roadmap")
    if not isinstance(roadmap, dict):
        return None
    entry = roadmap.get("stamp")
    if not isinstance(entry, dict) or not isinstance(
        entry.get("head"), dict
    ):
        return None
    stored_section = copy.deepcopy(section)
    stored_section.pop("window", None)
    stored_roadmap = stored_section["roadmap"]
    stored_derivation = stored_roadmap.get("derivation")
    if isinstance(stored_derivation, dict):
        stored_derivation.pop("reused_stamp", None)
    stored_entry = stored_roadmap.get("stamp")
    run_at = entry.get("run_at")
    if not isinstance(run_at, str) or not run_at:
        run_at = _iso(moment)
    if isinstance(stored_entry, dict):
        stored_entry["reused"] = False
        stored_entry["run_at"] = run_at
    derivation = roadmap.get("derivation")
    if isinstance(derivation, dict):
        derivation = copy.deepcopy(derivation)
        derivation.pop("reused_stamp", None)
    else:
        derivation = None
    return {
        "run_at": run_at,
        "head": entry["head"],
        "citations": entry.get("citations") or {},
        "items": entry.get("items") or {},
        "derivation": derivation,
        "issue_states": {
            str(number): state for number, state in issue_states.items()
        },
        "open_total": (
            section["issues"]["remaining_open"]
            + section["prs"]["open_count"]
        ),
        "section": stored_section,
    }


def _repo_summary_line(
    repo: str, section: dict, since: datetime | None
) -> str:
    """One repo's summary line for the packet's output — the
    counts, the roadmap figures with their provenance, and the
    derivation's own clause (which names a reused stamp where
    the figures rest on one, issue #875)."""
    issues = section["issues"]
    prs = section["prs"]
    summary = (
        f"{repo}: {issues['new_count']} new issue(s), "
        f"{issues['closed_count']} closed, "
        f"{issues['remaining_open']} open; "
        f"{prs['merged_count']} PR(s) merged, "
        f"{prs['open_count']} open"
    )
    if "roadmap" in section:
        rm = section["roadmap"]
        summary += f"; roadmap {rm['done']} of {rm['total']} done ({rm['percent']}%)"
        if "github" in rm:
            summary += f" — {_github_words(rm['github'])}"
        elif "checkout" in rm:
            summary += f" — {_provenance_words(rm['checkout'])}"
        elif "db" in rm:
            summary += f" — {_db_words(rm['db'])}"
        if "derivation" in rm:
            summary += f"; {_derivation_words(rm['derivation'])}"
    elif section.get("db"):
        summary += f" — {_db_words(section['db'])}"
    if "doors" in section:
        # The door axis (issue #1228): the section's counts
        # by door, in the line's compact form — absent
        # whole when the section carries no axis (a repo
        # with no map, or a stamp from before the axis
        # stood), never an empty clause.
        from . import statusdoors

        clause = statusdoors.axis_clause(section["doors"])
        if clause:
            summary += f"; {clause}"
    if since is None:
        summary += " (first packet for this requester: baseline set, deltas count from this run)"
    return summary


# ---------------------------------------------------------------------------
# the clocks — the report format's opening pair, computed by the
# packet itself (issue #475) so no coordinator re-derives them.
# ---------------------------------------------------------------------------


def _clocks(
    watch: Watch,
    per_requester: dict[str, str],
    moment: datetime,
) -> dict:
    """The packet's ``clocks`` section, from the watch's declared
    deadlines and the requester's pre-advance watermarks.

    The deadline clock names the nearest future deadline among
    the declared ones; with none declared, or every one past, the
    clock is the named absence — the report renderer refuses on
    it rather than printing a countdown to nothing. The
    since-last-report clock measures from the newest pre-advance
    watermark across the pool (the previous read's finish: every
    repo that read advanced carries the instant its own read
    finished), and names the state file it read as its
    provenance; a requester with no
    watermark standing is on its baseline run and carries the
    absence instead."""
    declared: list[tuple[datetime, str]] = []
    for name, text in watch.deadlines.items():
        instant = _parse_deadline(text)
        if instant is not None:
            declared.append((instant, name))
    deadline_clock: dict
    if not declared:
        deadline_clock = {"state": "none-declared"}
    else:
        future = [(i, n) for i, n in declared if i > moment]
        if future:
            instant, name = min(future)
            remaining = int((instant - moment).total_seconds())
            deadline_clock = {
                "state": "live",
                "name": name,
                "at": _iso(instant),
                "remaining_seconds": remaining,
                "remaining": _hhmmss(remaining),
            }
        else:
            instant, name = max(declared)
            deadline_clock = {
                "state": "all-passed",
                "nearest_past": {"name": name, "at": _iso(instant)},
            }
    previous: datetime | None = None
    for repo in watch.repos:
        instant = _parse_ts(per_requester.get(repo, ""))
        if instant is not None and (previous is None or instant > previous):
            previous = instant
    since_clock: dict
    if previous is None:
        since_clock = {
            "state": "first-run",
            "source": (
                f"no watermark stands in {STATE_REL} for requester "
                f"{watch.requester!r} — this run is its baseline"
            ),
        }
    else:
        elapsed = int((moment - previous).total_seconds())
        since_clock = {
            "state": "measured",
            "seconds": elapsed,
            "elapsed": _hhmmss(elapsed),
            "previous_run_at": _iso(previous),
            "source": (
                f"the {STATE_REL} watermark for requester "
                f"{watch.requester!r}, read before this run "
                f"advanced it (the previous read finished "
                f"{_iso(previous)})"
            ),
        }
    return {"deadline": deadline_clock, "since_last_report": since_clock}


def _clock_line(clocks: dict) -> str:
    """The two clocks in one summary line for the packet's own
    output — the same facts the packet's ``clocks`` section
    carries, in words."""
    deadline = clocks["deadline"]
    if deadline["state"] == "live":
        words = (
            f"{deadline['remaining']} to the {deadline['name']} "
            f"deadline ({deadline['at']})"
        )
    elif deadline["state"] == "all-passed":
        past = deadline["nearest_past"]
        words = (
            f"every declared deadline has passed (the nearest, "
            f"{past['name']}, fell at {past['at']}), so no "
            "countdown is carried"
        )
    else:
        words = (
            "no deadline is declared for this watch, so no "
            "countdown is carried"
        )
    since = clocks["since_last_report"]
    if since["state"] == "measured":
        words += (
            f"; {since['elapsed']} since the last report "
            f"({since['previous_run_at']})"
        )
    else:
        words += (
            "; this run is the requester's baseline, so no "
            "since-last-report span is carried"
        )
    return f"clocks: {words}."


# ---------------------------------------------------------------------------
# the packet run.
# ---------------------------------------------------------------------------


def _packet_path(root: Path, watch: Watch, moment: datetime) -> Path:
    if watch.mode == "rolling":
        return root / ROLLING_REL
    stamp = moment.astimezone(timezone.utc).strftime("%Y%m%d-%H%M%S")
    folder = root / ARCHIVE_DIR_REL
    candidate = folder / f"{watch.requester}-{stamp}.json"
    counter = 2
    while candidate.exists():
        candidate = folder / f"{watch.requester}-{stamp}-{counter}.json"
        counter += 1
    return candidate


def _read_finish(now: datetime | None) -> datetime:
    """The stamp for a read that has just finished (issue
    #961's stamp rule): the run's own instant when the caller
    pinned one — tests pin windows by passing an explicit run
    instant, and a pinned run's reads finish at the pinned
    instant — else the wall clock at the moment the read
    completed. Each repo's watermark advances to its own
    read's finish, so the next window opens exactly where
    this read's coverage ended."""
    return now if now is not None else datetime.now(timezone.utc)


def build_packet(
    root: Path,
    *,
    requester: str = DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    mode_override: str = "",
    read_override: str = "",
    dry_run: bool = False,
    now: datetime | None = None,
    active_work: list[tuple[str, str]] | None = None,
    next_steps: list[dict] | None = None,
    claims_ledger: bool = False,
    gauges: bool = False,
) -> tuple[Found, dict | None]:
    """Build one packet over the resolved watch. Returns
    (Found, packet) — the packet dict is None when the run refused
    before building one (bad config, unreadable state, empty pool).

    The watermark for a repo advances to the instant that
    repo's own read finished (issue #961's stamp rule), and
    only for repos that read successfully, and only after the
    packet file is written — a failed read or a failed write
    leaves every window where it was. A failed GitHub roadmap
    read counts as a failed read for this purpose: the repo's
    issues/PRs still land in the packet, but its watermark stays,
    so the next run re-covers the window.

    The packet's ``clocks`` are computed from the pre-advance
    state, before any of it moves (see :func:`_clocks`), and the
    state save that advances the watermarks also records each
    advancing repo's roadmap figures in the roadmap memory and
    its fresh run stamp (issue #875), in the same write. A repo
    whose stored stamp's probes all answer *unchanged* is not
    read in full at all: its section is the stamp's, its
    watermark advances on the probes' evidence, and the packet
    names the stamp it reused.

    A caller carrying the checkpoint's Active Work entries
    (the report, which validated them before generation) gets
    the cross-check section beside the repo sections: see
    ``gameright.core.statusactive``. A plain packet run passes
    none and carries no such section.

    The same caller may carry the checkpoint's parsed next
    steps, and then the packet also carries the mechanism
    gate's section (``gameright.core.statusmechanism``, issue
    #505): each step's named mechanisms resolved against the
    boards this run read, the issue states it read beside
    them, and the substrate commands the watch declares. The
    gate reads only, exactly as the cross-check does.

    A caller asking for the claims ledger
    (``claims_ledger=True`` — the report, whose inputs are
    validated before generation) gets the ledger's section
    beside them (``gameright.core.statusclaims``, issue
    #508): every §3 claim on the watched boards, parsed and
    judged, from one claims read per repo. A repo whose
    claims mode is ``off`` (issue #680) is not read at all —
    its ledger entry names it off, never silently absent. The ledger needs
    no checkpoint input — its source is the boards alone —
    and it reads only, exactly as the checks beside it do.

    A caller asking for the gauges (``gauges=True`` — the
    same report) gets the gauges section beside them
    (``gameright.core.statusgauges``, issue #511): each
    repo's committed roadmap badge read through the same
    transport in this same run and compared against the
    figures above, and every configured checkout's state
    measured and named. The gauges read only, exactly as
    the checks beside them do."""
    moment = now if now is not None else datetime.now(timezone.utc)
    config, problems = load_config(root)
    if problems:
        return Found(
            lines=problems + ["Nothing was written."],
            status="FAIL",
            fields={"requester": requester, "error": "bad-config"},
        ), None
    marks, memory, problem = load_state(root)
    if problem:
        return Found(
            lines=[problem],
            status="FAIL",
            fields={"requester": requester, "error": "bad-state"},
        ), None
    watch = resolve_watch(
        config, requester, repos_override, mode_override, read_override
    )
    if not watch.repos:
        return Found(
            lines=[
                f"no repos are configured for requester "
                f"{watch.requester!r}: pass --repo owner/name, or "
                f"name a pool in {CONFIG_REL} (a top-level repos: "
                "list, or the requester's own). A packet over an "
                "empty pool would say nothing, so nothing was written."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-repos"},
        ), None

    per_requester = marks.get(watch.requester, {})
    stamps = load_stamps(root)
    finish_by_repo: dict[str, datetime] = {}
    pending_stamps: dict[str, dict] = {}
    reused_repos: list[str] = []
    clocks = _clocks(watch, per_requester, moment)

    # The posture (issue #944): the running tree's recorded
    # posture governs the run — a block the reader cannot
    # read past refuses before anything is built; the
    # read-only posture makes the run a dry run, said on
    # its face; and each repo's own posture (below) governs
    # its board read.
    root_posture, posture_problem = scenarioprofile.recorded_posture(root)
    if posture_problem:
        return Found(
            lines=[posture_problem, "Nothing was written."],
            status="FAIL",
            fields={"requester": watch.requester, "error": "bad-posture"},
        ), None
    posture_forced_dry_run = False
    if root_posture.read_only and not dry_run:
        dry_run = True
        posture_forced_dry_run = True

    def repo_posture(repo: str) -> tuple[str, str]:
        """(state, naming) for one pool entry's board read:
        "github" reads as usual; any other state degrades
        the entry's board-derived sections, with the naming
        saying why in plain words."""
        if is_path_entry(repo):
            return "path", (
                "the pool entry names a path, not a repo — no "
                "GitHub board stands behind it, so its "
                "board-derived sections read unmeasured; its "
                "local gauges read from the tree at the path"
            )
        if root_posture.source_control != "github":
            return root_posture.source_control, (
                "the running tree's source-control posture is "
                f"{root_posture.source_control} (recorded in "
                "SETUP_NOTES.md), so no repo's board is read "
                "from GitHub in this run"
            )
        raw = config.checkouts.get(repo)
        if raw:
            checkout = Path(raw).expanduser()
            if not checkout.is_absolute():
                checkout = root / checkout
            own, problem = scenarioprofile.recorded_posture(checkout)
            if problem:
                return "problem", problem
            if own.source_control != "github":
                return own.source_control, (
                    f"{repo}'s own tree records the "
                    f"source-control posture {own.source_control} "
                    "(in its SETUP_NOTES.md), so its board is "
                    "not read from GitHub"
                )
        return "github", ""

    # The tool section (issue #566): the running package's own
    # provenance, computed once and carried in the packet and
    # the summary alike, so the lag is named wherever this
    # run's output is read.
    from . import statusdoors, statustool

    tool = statustool.section_for_packet()
    sections: list[dict] = []
    states_by_repo: dict[str, dict] = {}
    read_ok: list[str] = []
    failed: list[str] = []
    held: list[str] = []
    lines: list[str] = [
        f"status packet for requester {watch.requester!r} "
        f"({watch.mode} mode, {len(watch.repos)} repo(s))",
        _clock_line(clocks),
        statustool.section_line(tool),
    ]
    if root_posture.source_control != "github" or root_posture.read_only:
        lines.append(
            "posture: source control "
            f"{root_posture.source_control}, read-only "
            f"{'on' if root_posture.read_only else 'off'} "
            "(recorded in SETUP_NOTES.md; issue #944)."
        )
    if posture_forced_dry_run:
        lines.append(
            "posture: the read-only posture is on, so this "
            "packet run is a dry run — nothing is written "
            "and no watermark moves."
        )
    for repo in watch.repos:
        if watch.read_for(repo) == "db":
            since = _parse_ts(per_requester.get(repo, ""))
            (
                section, read_problem, issue_states, notes, roadmap_failed,
            ) = _db_repo_section(watch, repo, since, moment)
            if read_problem:
                failed.append(repo)
                section = {
                    "repo": repo, "read": "failed",
                    "problem": read_problem,
                }
                lines.append(
                    f"{repo}: not read — {read_problem}; "
                    "its watermark did not move."
                )
            else:
                read_ok.append(repo)
                states_by_repo[repo] = issue_states
                lines.append(
                    _repo_summary_line(repo, section, since) + "."
                )
                if roadmap_failed:
                    held.append(repo)
                    lines.append(
                        f"{repo}: its roadmap read from the domain "
                        "database failed, so its watermark did not "
                        "move — the next run re-covers the window."
                    )
            if not read_problem:
                finish = _read_finish(now)
                finish_by_repo[repo] = finish
                section["window"]["until"] = _iso(finish)
            if notes:
                section["notes"] = notes
            sections.append(section)
            continue
        posture_state, posture_naming = repo_posture(repo)
        if posture_state != "github":
            failed.append(repo)
            section = {
                "repo": repo, "read": "posture",
                "problem": posture_naming,
            }
            lines.append(
                f"{repo}: not read — {posture_naming}; "
                "its watermark did not move."
            )
            sections.append(section)
            continue
        since = _parse_ts(per_requester.get(repo, ""))
        stamp = stamps.get(watch.requester, {}).get(repo)
        reused = (
            _stamp_reuse(root, config, watch, repo, stamp, since, moment)
            if stamp is not None
            else None
        )
        if reused is not None:
            # The stamp reuse (issue #875): the probes found
            # every input the stamped section rests on
            # unchanged, so the full read is not repeated —
            # the section is the stamp's, its window this
            # run's, and the reuse is named on the face. The
            # probes are this run's read of the repo, so its
            # stamp is the probes' finish (issue #961): they
            # verified coverage up to that instant.
            section, issue_states = reused
            finish = _read_finish(now)
            finish_by_repo[repo] = finish
            if isinstance(section.get("window"), dict):
                # The reused section's window is this run's
                # (the reuse's own stated form), and its
                # close is this run's finish — the watermark
                # and the window must agree, or the span
                # between them is covered by neither window
                # and the tiling breaks on the reuse path.
                section["window"]["until"] = _iso(finish)
            read_ok.append(repo)
            states_by_repo[repo] = issue_states
            reused_repos.append(repo)
            lines.append(_repo_summary_line(repo, section, since) + ".")
            lines.append(
                f"{repo}: the full read was not repeated — the "
                f"run stamp of {stamp['run_at']} at "
                f"{_stamp_head_words(stamp['head'])} stands, "
                "its inputs probed unchanged."
            )
            sections.append(section)
            continue
        records: dict = {}
        section, read_problem, issue_states = _read_repo(
            repo, since, records
        )
        notes: list[str] = []
        if read_problem:
            failed.append(repo)
            section = {"repo": repo, "read": "failed", "problem": read_problem}
            lines.append(f"{repo}: not read — {read_problem}; its watermark did not move.")
        else:
            read_ok.append(repo)
            states_by_repo[repo] = issue_states
            section["read"] = "ok"
            section["window"] = {
                "since": _iso(since) if since is not None else None,
                "until": _iso(moment),
                "baseline": since is None,
            }
            # The door axis (issue #1228): the section's
            # counts resolved by door, derived from the
            # repo's own map and this same read's records,
            # attached before the run stamp is built so a
            # reused section carries its axis with it. The
            # axis is additive — its failure is a note on
            # the section, never a failed read.
            axis, axis_note = statusdoors.section_axis(
                root, config, repo, watch.read_for(repo),
                records, section,
            )
            if axis is not None:
                section["doors"] = axis
            if axis_note:
                notes.append(axis_note)
            roadmap, note, roadmap_failed = _roadmap_section(
                root, config, repo, moment.date(), watch.read_for(repo),
                issue_states, stamp,
            )
            if roadmap is not None:
                section["roadmap"] = roadmap
                # The run stamp (issue #875): a fresh
                # derivation's stamp is born this run (a
                # reused one already carries its birth run),
                # and the section as built here — before any
                # notes attach — is the stamp the next run
                # may stand on.
                entry = roadmap.get("stamp")
                if isinstance(entry, dict):
                    if entry.get("run_at") is None:
                        entry["run_at"] = _iso(moment)
                    if entry.get("reused"):
                        reused_repos.append(repo)
                    fresh_stamp = _stamp_from_section(
                        section, issue_states, moment
                    )
                    if fresh_stamp is not None:
                        pending_stamps[repo] = fresh_stamp
            if note:
                notes.append(note)
            if roadmap_failed:
                held.append(repo)
            if watch.read_for(repo) == "github" and repo in config.checkouts:
                notes.append(
                    f"the checkouts: entry for {repo} is not used "
                    "for its roadmap read: this run reads roadmaps "
                    "from GitHub (read: github), so the entry is "
                    "unnecessary while that source stands"
                )
            lines.append(_repo_summary_line(repo, section, since) + ".")
            if roadmap_failed:
                lines.append(
                    f"{repo}: its roadmap read from GitHub failed, "
                    "so its watermark did not move — the next run "
                    "re-covers the window."
                )
        if not read_problem:
            # The stamp rule (issue #961): this repo's read —
            # board and roadmap — has finished, so its window
            # closes at the finish and its watermark (below)
            # advances to it; the next window opens exactly
            # where this read's coverage ended.
            finish = _read_finish(now)
            finish_by_repo[repo] = finish
            section["window"]["until"] = _iso(finish)
        if notes:
            section["notes"] = notes
        sections.append(section)

    packet = {
        "kind": PACKET_KIND,
        "version": PACKET_VERSION,
        "requester": watch.requester,
        "mode": watch.mode,
        "generated_at": _iso(moment),
        "clocks": clocks,
        "tool": tool,
        "posture": {
            "source_control": root_posture.source_control,
            "read_only": root_posture.read_only,
        },
        "repos": sections,
    }
    if active_work is not None:
        # The Active Work cross-check (issue #493): the caller
        # — the report, which lifted and validated the block
        # before generation — hands the block's entries in, and
        # the check is computed here, over this run's own repo
        # read plus one claims read per repo, so the packet
        # carries the verdicts beside the figures they judge.
        # The check consumes no delta window of its own: it
        # reads only, and the watermark movement below is the
        # packet's, exactly as a run without the check moves it.
        from . import statusactive

        packet["active_work"] = statusactive.section_for_packet(
            active_work, sections, moment,
            {repo: watch.claims_form_for(repo) for repo in watch.repos},
        )
    if next_steps is not None:
        # The checkpoint mechanism gate (issue #505): the same
        # caller hands the checkpoint's parsed next steps in,
        # and the gate is computed here, over this run's own
        # repo read (the open sets and issue states above), the
        # claims read the cross-check already made when it
        # stands in the packet, and the substrate commands the
        # watch declares — so the packet carries the verdicts
        # beside the state they judge.
        from . import statusmechanism

        packet["mechanisms"] = statusmechanism.section_for_packet(
            next_steps,
            sections,
            states_by_repo,
            packet.get("active_work"),
            watch.mechanisms,
            root,
            moment,
        )
    if claims_ledger:
        # The claims ledger (issue #508): the same caller
        # asks for it, and the ledger is computed here, over
        # this run's own repo read plus one claims read per
        # repo, so the packet carries the ledger beside the
        # boards it judges. It consumes no delta window of
        # its own: it reads only, and the watermark movement
        # below is the packet's, exactly as a run without the
        # ledger moves it.
        from . import statusclaims

        packet["claims"] = statusclaims.section_for_packet(
            sections, moment,
            {repo: watch.claims_mode_for(repo) for repo in watch.repos},
            {repo: watch.claims_form_for(repo) for repo in watch.repos},
            watch.claims_journal,
        )
    if gauges:
        # The roadmap gauges (issue #511): the same caller
        # asks for them, and the cross-check is computed
        # here, over this run's own roadmap sections — the
        # badge read goes through the transport each
        # roadmap was read through, in this run — so the
        # packet carries the verdicts beside the figures
        # they judge. The repos whose roadmap read failed
        # (their watermarks are held below) are named to
        # the check, so it judges them unverified rather
        # than roadmap-less. It reads only, exactly as the
        # checks beside it do.
        from . import statusgauges

        packet["gauges"] = statusgauges.section_for_packet(
            sections, config, watch, root, moment, held
        )
    fields: dict = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "read": len(read_ok),
        "failed": len(failed),
        "mode": watch.mode,
        "stamps_reused": len(reused_repos),
    }
    if dry_run:
        lines.append("dry run: the packet was built but nothing was written — no packet file, no watermark movement.")
        fields["advanced"] = 0
        fields["packet"] = ""
        status = "PASS" if read_ok else "INFO"
        return Found(lines=lines, status=status, fields=fields), packet

    out_path = _packet_path(root, watch, moment)
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(packet, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        lines.append(
            f"the packet could not be written to {out_path} "
            f"({exc.strerror or exc}); no watermark moved."
        )
        fields["advanced"] = 0
        fields["packet"] = ""
        return Found(lines=lines, status="FAIL", fields=fields), packet
    fields["packet"] = str(out_path)

    advanced = 0
    advancing = [repo for repo in read_ok if repo not in held]
    if advancing:
        per = dict(per_requester)
        for repo in advancing:
            # Each repo's watermark is its own read's finish
            # (issue #961), not the run's start: the windows
            # tile, with no interval between two runs claimed
            # by both or covered by neither.
            per[repo] = _iso(finish_by_repo.get(repo, moment))
            advanced += 1
        marks[watch.requester] = per
        # The roadmap memory advances with the watermarks, in the
        # same write: each advancing repo's figures from this run
        # become the baseline its next report's delta measures
        # from. A repo that did not advance keeps its remembered
        # figures, like its watermark.
        remembered = dict(memory.get(watch.requester, {}))
        by_repo = {section["repo"]: section for section in sections}
        for repo in advancing:
            roadmap = by_repo[repo].get("roadmap")
            if roadmap is not None:
                remembered[repo] = {
                    "done": roadmap["done"],
                    "total": roadmap["total"],
                    "percent": roadmap["percent"],
                }
        memory[watch.requester] = remembered
        # The run stamps save in the same write (issue #875):
        # each advancing repo's fresh stamp replaces its old
        # one; a repo that did not advance keeps its stamp,
        # like its watermark and its remembered figures.
        if pending_stamps:
            per_stamps = dict(stamps.get(watch.requester, {}))
            per_stamps.update(pending_stamps)
            stamps[watch.requester] = per_stamps
        try:
            save_state(root, marks, memory, stamps)
        except OSError as exc:
            lines.append(
                f"the packet was written to {out_path}, but the "
                f"watermark state could not be saved "
                f"({exc.strerror or exc}); the next run re-covers "
                "these windows."
            )
            fields["advanced"] = 0
            return Found(lines=lines, status="FAIL", fields=fields), packet
    fields["advanced"] = advanced
    lines.append(
        f"packet written to {out_path}; watermarks advanced for "
        f"{advanced} of {len(watch.repos)} repo(s)."
    )
    status = "PASS" if read_ok else "INFO"
    return Found(lines=lines, status=status, fields=fields), packet


def packet(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status packet``."""
    found, _packet = build_packet(
        _root(ctx),
        requester=str(getattr(ctx.args, "requester", "") or DEFAULT_REQUESTER),
        repos_override=getattr(ctx.args, "repo", None) or None,
        mode_override=str(getattr(ctx.args, "mode", "") or ""),
        read_override=str(getattr(ctx.args, "read", "") or ""),
        dry_run=bool(getattr(ctx.args, "dry_run", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
