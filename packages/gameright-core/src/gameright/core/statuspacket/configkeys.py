from __future__ import annotations
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo


CONFIG_REL = "design/status.yaml"


STATE_REL = "design/status-watermarks.json"


ROLLING_REL = "status-packet.json"


ARCHIVE_DIR_REL = "status-packets"


PACKET_KIND = "gameright-status-packet"


PACKET_VERSION = 1


DIGEST_KIND = "gameright-status-digest"


DIGEST_VERSION = 1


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
# identity stands in the domain layer's claim
# derivation, effected programmatically by the event
# that triggers the work (GR #1729). A repo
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
    "receipts", "claims_mode", "claims_form", "claims_domain",
    "seat_spans", "stand_downs",
)


_PROFILE_KEYS = (
    "mode", "repos", "read", "db", "deadlines", "checkpoint", "bullets",
    "mechanisms", "gates", "dispatch", "signal", "claims", "decisions",
    "landing", "receipts", "claims_mode", "claims_form",
    "claims_domain", "seat_spans", "stand_downs",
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
    claims_domain: dict = field(default_factory=dict)
    seat_spans: str = ""
    stand_downs: str = ""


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
    claims_domain: dict = field(default_factory=dict)
    seat_spans: str = ""
    stand_downs: str = ""
    claims_modes: dict[str, str] = field(default_factory=dict)
    claims_forms: dict[str, str] = field(default_factory=dict)
