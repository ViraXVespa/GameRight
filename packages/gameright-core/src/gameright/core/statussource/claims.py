from __future__ import annotations
import re
import urllib.error
import urllib.request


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


def parse_claims(text: str) -> tuple[list[dict], list[dict]]:
    """(claims, malformed) from a claims file's text:
    one stated claim per line, each a dict with
    its class, its fields, and its line number; a
    line in no stated form is malformed, named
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
