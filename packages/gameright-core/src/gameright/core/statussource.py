"""The source check: a decision document's checkable
factual claims, verified against their live sources
(issue #1042).

Both type cases come from one review (the GameRight
rename assessment's, 2026-12-17), and both were caught
by hand, after the document was written: a cost
ledger's file count of 768 that a re-read under its
stated method corrected to 1,515 — the error a
partial-worktree read, invisible until the count was
re-run with its method denominated — and a candidate
name's .com reported clear on a DNS-delegation read,
where an RDAP read showed the domain registered: the
delegation read and the registration read answer
different questions, and the document had spent the
first as the second. This check moves the catching to
before the document is presented. It is the Critic
desk's fact-check battery in reusable harness form;
the desk's local instance stays local.

**The claims are handed to the check, denominated.**
The run takes a claims file (`--claims PATH`), one
claim per line, each in its class's stated form;
blank lines and `#` comments are skipped, and a line
in no denominated form is a **malformed claim**,
named with its line — never guessed into a claim.
Free-text extraction from the document's prose is not
the check's act: a document's checkable claims are
presented in this form, exactly as figures-check's
claims are handed to it. `--document PATH` names the
decision document the claims were drawn from; it
stands in the run's provenance and is not itself read
for claims.

The classes, and the live read that decides each:

- ``pypi: package = <name> [, version = <v>]`` — the
  package's existence on PyPI, and its current
  version when one is claimed, read from PyPI's own
  JSON record for the package.
- ``pypi-family: stem = <stem>, members = <name>
  [<name> ...]`` — the family under a stem: each
  member must stand under the stem (the stem itself,
  or the stem followed by ``-``) and exist on PyPI.
- ``domain: name = <domain>, state = registered |
  unregistered`` — the domain's registration state,
  read by RDAP (the registration read; a
  DNS-delegation read answers a different question
  and is never spent as this one).
- ``github-handle: handle = <login> [, kind = user |
  org]`` — the account's existence on GitHub, read
  from the account record itself, distinct from a
  repository name search; the kind, when claimed, is
  the record's own type.
- ``count: value = <n>, roots = <path> [<path> ...]
  [, include = <glob> ...] [, exclude = <glob> ...]
  [, kind = files | lines | matches] [, match =
  <literal>]`` — a count re-run under the method the
  claim itself states: the roots walked (a relative
  root reads against the claims file's own
  directory, as a quote's source does), the include
  and exclude globs applied to each file's path
  under its root, and files counted, their lines
  summed, or the literal's occurrences counted, as
  the kind names. A count claim naming no roots
  states no method and is unverifiable, not wrong.
- ``quote: source = <path>, text = <span>`` — a
  quotation read at its source file and compared:
  the span, its whitespace runs collapsed as the
  source's are, must stand in the source as read.

**Each claim is reported at its stated strength:**
**verified** (the live read carries what the claim
states), **refuted** (the live read carries
otherwise — the deciding read is named on the
claim's line), or **unverifiable**, with its reason:
no source named, no method stated, or the source
unreachable or answering in a form the check does
not spend (a refused or rate-limited read is
unverifiable, never a refutation). The run's state
is ``verified`` when every claim verified,
``refuted`` when any claim stands refuted or
malformed, and ``unverifiable`` otherwise — a
claims file that cannot be read, or one carrying no
claims at all, is unverifiable: the check does not
certify an empty universe (the family's
no-vacuous-pass rule). The run passes only on
``verified``.

The check judges no argument and repairs nothing:
its output is a per-claim denomination, not a
verdict on the document. It is standalone, like
figures-check: its inputs are the files it is
handed — no config is loaded, no board is read, no
watermark moves — and it is read-only: the live
sources are re-read fresh on every run (one read
per source, no retries; an unreachable source is a
reported state, not a retry loop) and nothing is
written.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status source-check`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations

import fnmatch
import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from .found import Found
from .statuspacket import _iso

PROVENANCE = (
    "the claims read at {at} from {claims}; every "
    "live source re-read in this run — the sources "
    "are verified, never edited"
)

_CLASSES = ("pypi", "pypi-family", "domain", "github-handle", "count", "quote")
_FIELD_SPLIT_RE = re.compile(r",\s*(?=[a-z_]+ =)")
_CLAIM_RE = re.compile(r"^(?P<cls>[a-z][a-z-]*):\s*(?P<rest>.+)$")


class Read:
    """One live source's answer: an HTTP status (None
    when the read never landed), the body as text,
    and the problem when the read failed."""

    def __init__(self, status, body="", problem=""):
        self.status = status
        self.body = body
        self.problem = problem


def fetch(url: str) -> Read:
    """The standing live read: one GET, no retries,
    the source's own answer or the failure named."""
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "gameright-status-source-check",
            "Accept": "application/json, application/rdap+json, text/plain",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return Read(
                response.status,
                response.read().decode("utf-8", errors="replace"),
            )
    except urllib.error.HTTPError as error:
        try:
            body = error.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        return Read(error.code, body)
    except (urllib.error.URLError, OSError, ValueError) as error:
        return Read(None, problem=str(error))


# ---------------------------------------------------------------------------
# the claims read — pure over the claims file's text.
# ---------------------------------------------------------------------------


def parse_claims(text: str) -> tuple[list[dict], list[dict]]:
    """(claims, malformed) from a claims file's text:
    one denominated claim per line, each a dict with
    its class, its fields, and its line number; a
    line in no denominated form is malformed, named
    with its line — never guessed into a claim."""
    claims: list[dict] = []
    malformed: list[dict] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = _CLAIM_RE.match(line)
        if match is None or match.group("cls") not in _CLASSES:
            malformed.append({"line": number, "text": line})
            continue
        fields: dict[str, str] = {}
        bad = False
        for part in _FIELD_SPLIT_RE.split(match.group("rest")):
            if " = " not in part:
                bad = True
                break
            key, value = part.split(" = ", 1)
            fields[key.strip()] = value.strip()
        if bad or not fields:
            malformed.append({"line": number, "text": line})
            continue
        claims.append(
            {"cls": match.group("cls"), "fields": fields, "line": number}
        )
    return claims, malformed


def _outcome(state: str, read: str) -> dict:
    return {"state": state, "read": read}


# ---------------------------------------------------------------------------
# the live reads — one per claim class.
# ---------------------------------------------------------------------------


def _pypi_record(name: str, fetch) -> tuple[dict | None, dict]:
    """(record, failure): the package's PyPI record,
    or the outcome that stands in its place — refuted
    when PyPI answers that no such package stands,
    unverifiable when the read cannot settle it."""
    read = fetch(f"https://pypi.org/pypi/{name}/json")
    if read.status is None:
        return None, _outcome(
            "unverifiable", f"the PyPI read did not land ({read.problem})"
        )
    if read.status == 404:
        return None, _outcome(
            "refuted", f"PyPI carries no package named {name}"
        )
    if read.status != 200:
        return None, _outcome(
            "unverifiable",
            f"the PyPI read answered {read.status}, a form "
            "the check does not spend",
        )
    try:
        info = json.loads(read.body).get("info", {})
    except ValueError:
        return None, _outcome(
            "unverifiable", "the PyPI record did not parse as JSON"
        )
    return {"name": info.get("name", name), "version": info.get("version", "")}, {}


def _check_pypi(fields: dict, fetch) -> dict:
    package = fields.get("package", "")
    if not package:
        return _outcome("unverifiable", "no source named: the claim names no package")
    record, failure = _pypi_record(package, fetch)
    if record is None:
        return failure
    claimed = fields.get("version", "")
    if claimed and claimed != record["version"]:
        return _outcome(
            "refuted",
            f"PyPI reads {record['name']} at version "
            f"{record['version']}, not {claimed}",
        )
    return _outcome(
        "verified",
        f"PyPI reads {record['name']} at version {record['version']}",
    )


def _check_pypi_family(fields: dict, fetch) -> dict:
    stem = fields.get("stem", "")
    members = fields.get("members", "").split()
    if not stem or not members:
        return _outcome(
            "unverifiable",
            "no source named: the claim names no stem or no members",
        )
    versions = []
    for member in members:
        if member != stem and not member.startswith(stem + "-"):
            return _outcome(
                "refuted", f"{member} does not stand under the stem {stem}"
            )
        record, failure = _pypi_record(member, fetch)
        if record is None:
            if failure["state"] == "refuted":
                return _outcome(
                    "refuted",
                    f"the family under {stem} does not stand: {failure['read']}",
                )
            return failure
        versions.append(f"{record['name']} {record['version']}")
    return _outcome(
        "verified", "PyPI reads the family standing: " + ", ".join(versions)
    )


def _check_domain(fields: dict, fetch) -> dict:
    name = fields.get("name", "")
    claimed = fields.get("state", "")
    if not name or claimed not in ("registered", "unregistered"):
        return _outcome(
            "unverifiable",
            "no source named: the claim names no domain, "
            "or no state of registered / unregistered",
        )
    read = fetch(f"https://rdap.org/domain/{name}")
    if read.status is None:
        return _outcome(
            "unverifiable", f"the RDAP read did not land ({read.problem})"
        )
    if read.status == 404:
        standing = "unregistered"
        detail = f"the RDAP read finds no registration for {name}"
    elif read.status == 200:
        standing = "registered"
        detail = f"the RDAP read finds {name} registered"
        try:
            record = json.loads(read.body)
            for entity in record.get("entities", []):
                if "registrar" in entity.get("roles", []):
                    handle = entity.get("handle", "")
                    if handle:
                        detail += f" (registrar {handle})"
                    break
        except ValueError:
            pass
    else:
        return _outcome(
            "unverifiable",
            f"the RDAP read answered {read.status}, a form "
            "the check does not spend",
        )
    if standing != claimed:
        return _outcome(
            "refuted", f"{detail}; the claim states {claimed}"
        )
    return _outcome("verified", detail)


def _check_handle(fields: dict, fetch) -> dict:
    handle = fields.get("handle", "")
    if not handle:
        return _outcome(
            "unverifiable", "no source named: the claim names no handle"
        )
    read = fetch(f"https://api.github.com/users/{handle}")
    if read.status is None:
        return _outcome(
            "unverifiable", f"the GitHub read did not land ({read.problem})"
        )
    if read.status == 404:
        return _outcome(
            "refuted", f"GitHub carries no account named {handle}"
        )
    if read.status != 200:
        return _outcome(
            "unverifiable",
            f"the GitHub read answered {read.status}, a form "
            "the check does not spend",
        )
    try:
        record = json.loads(read.body)
    except ValueError:
        return _outcome(
            "unverifiable", "the GitHub record did not parse as JSON"
        )
    kind = {"User": "user", "Organization": "org"}.get(record.get("type", ""))
    claimed = fields.get("kind", "")
    if claimed and claimed != kind:
        return _outcome(
            "refuted",
            f"the GitHub record reads {record.get('login', handle)} "
            f"as a {kind or record.get('type')}, not a {claimed}",
        )
    return _outcome(
        "verified",
        f"the GitHub record reads {record.get('login', handle)} "
        f"standing as a {kind or record.get('type')}",
    )


def _count_under_method(fields: dict, base: Path) -> dict:
    raw_value = fields.get("value", "")
    roots = fields.get("roots", "").split()
    if not raw_value or not roots:
        return _outcome(
            "unverifiable",
            "no method stated: the claim names no value, "
            "or no roots to re-run the count over",
        )
    try:
        claimed = int(raw_value.replace(",", ""))
    except ValueError:
        return _outcome(
            "unverifiable",
            f"no method stated: the claimed value {raw_value} is not a count",
        )
    kind = fields.get("kind", "files")
    if kind not in ("files", "lines", "matches"):
        return _outcome(
            "unverifiable",
            f"no method stated: the kind {kind} is not one of "
            "files / lines / matches",
        )
    needle = fields.get("match", "")
    if kind == "matches" and not needle:
        return _outcome(
            "unverifiable",
            "no method stated: a matches count names no literal to count",
        )
    includes = fields.get("include", "").split()
    excludes = fields.get("exclude", "").split()

    def wanted(relative: str, name: str) -> bool:
        if includes and not any(
            fnmatch.fnmatch(relative, glob) or fnmatch.fnmatch(name, glob)
            for glob in includes
        ):
            return False
        parts = relative.split("/")
        return not any(
            fnmatch.fnmatch(relative, glob)
            or fnmatch.fnmatch(name, glob)
            or any(fnmatch.fnmatch(part, glob) for part in parts)
            for glob in excludes
        )

    total = 0
    for root_text in roots:
        root = Path(root_text).expanduser()
        if not root.is_absolute():
            root = base / root
        if not root.exists():
            return _outcome(
                "unverifiable",
                f"the method's root {root_text} cannot be read: "
                "it does not stand",
            )
        files = [root] if root.is_file() else sorted(
            path for path in root.rglob("*") if path.is_file()
        )
        for path in files:
            relative = (
                path.name if root.is_file()
                else path.relative_to(root).as_posix()
            )
            if not wanted(relative, path.name):
                continue
            if kind == "files":
                total += 1
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="strict")
            except (OSError, UnicodeDecodeError):
                return _outcome(
                    "unverifiable",
                    f"the method's file {relative} cannot be "
                    "read as UTF-8 text",
                )
            total += (
                len(text.splitlines()) if kind == "lines"
                else text.count(needle)
            )
    method = f"roots {' '.join(roots)}, kind {kind}"
    if claimed != total:
        return _outcome(
            "refuted",
            f"the count re-run under its stated method "
            f"({method}) reads {total}, not {claimed}",
        )
    return _outcome(
        "verified", f"the count re-run under its stated method ({method}) reads {total}"
    )


def _check_quote(fields: dict, base: Path) -> dict:
    source = fields.get("source", "")
    span = fields.get("text", "")
    if not source or not span:
        return _outcome(
            "unverifiable",
            "no source named: the claim names no source, or no span",
        )
    path = Path(source).expanduser()
    if not path.is_absolute():
        path = base / path
    if not path.is_file():
        return _outcome(
            "unverifiable", f"the quoted source {source} cannot be read"
        )
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return _outcome(
            "unverifiable",
            f"the quoted source {source} cannot be read as UTF-8 text",
        )
    def collapse(value: str) -> str:
        return re.sub(r"\s+", " ", value).strip()

    if collapse(span) in collapse(text):
        return _outcome(
            "verified", f"the span stands in {source} as read"
        )
    return _outcome(
        "refuted", f"{source} reads whole and does not carry the span"
    )


_CHECKERS = {
    "pypi": _check_pypi,
    "pypi-family": _check_pypi_family,
    "domain": _check_domain,
    "github-handle": _check_handle,
}


def _describe(claim: dict) -> str:
    fields = claim["fields"]
    if claim["cls"] == "pypi":
        text = f"pypi package {fields.get('package', '?')}"
        if fields.get("version"):
            text += f" at version {fields['version']}"
        return text
    if claim["cls"] == "pypi-family":
        return f"pypi family under {fields.get('stem', '?')}: {fields.get('members', '')}"
    if claim["cls"] == "domain":
        return f"domain {fields.get('name', '?')} {fields.get('state', '?')}"
    if claim["cls"] == "github-handle":
        text = f"github handle {fields.get('handle', '?')}"
        if fields.get("kind"):
            text += f" ({fields['kind']})"
        return text
    if claim["cls"] == "count":
        return f"count {fields.get('value', '?')} over {' '.join(fields.get('roots', '').split()) or '?'}"
    return f"quote from {fields.get('source', '?')}"


# ---------------------------------------------------------------------------
# the section and the run.
# ---------------------------------------------------------------------------


def compute_section(
    claims, malformed, claims_problem, base, fetch, moment, claims_label
):
    outcomes = []
    for claim in claims:
        if claim["cls"] == "count":
            result = _count_under_method(claim["fields"], base)
        elif claim["cls"] == "quote":
            result = _check_quote(claim["fields"], base)
        else:
            result = _CHECKERS[claim["cls"]](claim["fields"], fetch)
        outcomes.append({**claim, **result})
    counts = {
        "claims": len(outcomes),
        "verified": sum(1 for item in outcomes if item["state"] == "verified"),
        "refuted": sum(1 for item in outcomes if item["state"] == "refuted"),
        "unverifiable": sum(
            1 for item in outcomes if item["state"] == "unverifiable"
        ),
        "malformed": len(malformed),
    }
    if claims_problem or not outcomes:
        state = "unverifiable"
    elif counts["refuted"] or counts["malformed"]:
        state = "refuted"
    elif counts["unverifiable"]:
        state = "unverifiable"
    else:
        state = "verified"
    return {
        "state": state,
        "counts": counts,
        "outcomes": outcomes,
        "malformed": malformed,
        "claims_problem": claims_problem,
        "provenance": PROVENANCE.format(at=_iso(moment), claims=claims_label),
    }


def section_lines(section: dict) -> list[str]:
    lines = []
    if section["claims_problem"]:
        lines.append(f"unverifiable: {section['claims_problem']}")
    for item in section["outcomes"]:
        lines.append(
            f"claim {item['line']} [{item['cls']}] "
            f"{_describe(item)} — {item['state']}: {item['read']}"
        )
    for item in section["malformed"]:
        lines.append(
            f"malformed claim (line {item['line']}): {item['text']} — "
            "a line in no denominated form is named, never guessed into a claim"
        )
    return lines


def run_source_check(
    claims_path: Path,
    document_path: Path | None = None,
    *,
    fetch=fetch,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over the named
    claims file. Every live source is re-read on the
    run; nothing is written. The run passes only
    when every claim stands verified."""
    moment = now if now is not None else datetime.now(timezone.utc)
    claims: list[dict] = []
    malformed: list[dict] = []
    claims_problem = ""
    if not claims_path.is_file():
        claims_problem = f"the claims path {claims_path} is not a file"
    else:
        try:
            claims_text = claims_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            claims_problem = (
                f"the claims file {claims_path} cannot be read as UTF-8 text"
            )
        else:
            claims, malformed = parse_claims(claims_text)
    if document_path is not None and not document_path.is_file():
        claims_problem = (
            f"the document path {document_path} is not a file; "
            "no claim is verified against an unread document"
        )
        claims, malformed = [], []
    section = compute_section(
        claims,
        malformed,
        claims_problem,
        claims_path.parent,
        fetch,
        moment,
        str(claims_path),
    )
    if document_path is not None:
        section["provenance"] += (
            f"; the claims drawn from the document {document_path}"
        )
    counts = section["counts"]
    lines = [
        f"source check over {counts['claims']} claim(s) "
        f"({counts['verified']} verified, {counts['refuted']} "
        f"refuted, {counts['unverifiable']} unverifiable, "
        f"{counts['malformed']} malformed)"
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "verified" else "FAIL"
    fields = {"state": section["state"], **counts}
    return Found(lines=lines, status=status, fields=fields), section


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def source_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status source-check``."""
    args = ctx.args
    claims_arg = str(getattr(args, "claims", "") or "")
    if not claims_arg:
        return _refusal(
            ctx,
            [
                "name the claims: --claims PATH, the "
                "document's checkable claims in their "
                "denominated forms, one per line. A check "
                "over no claims would say nothing, so "
                "the check did not run."
            ],
            "no-claims",
        )
    document_arg = str(getattr(args, "document", "") or "")
    found, _section = run_source_check(
        Path(claims_arg).expanduser(),
        Path(document_arg).expanduser() if document_arg else None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
