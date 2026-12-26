from __future__ import annotations
import re
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from ..journal import journal_backend_for, open_journal


#: The environment variable a deployment may name its Postgres
#: DSN through, so the value need not ride a command line
#: (GR #1091). The DSN names the deployment's database — on a
#: domain-declared deployment, the domain layer's home — so
#: the variable carries the domain name (GR #1837); it carried
#: the journal's name while the domain layer's database stood
#: declared as a journal. Setup reads it only when no
#: --journal-dsn is given.
DSN_ENV = "GAMERIGHT_DOMAIN_DSN"


#: The guided form's standing defaults (GR #1556), stated in
#: the guide the form is walked by: the directory a guided
#: stand-up lays the deployment down in when the operator
#: names none — a single-machine deployment in the operator's
#: own home — and the name the local surface (the operator's
#: own Muse, the deployment's first agent) is enrolled under
#: when the operator names no agents. An operator's own
#: --root / --agents always displace them; they are the
#: guide's stated defaults, not hidden ones.
GUIDED_ROOT_NAME = "signal-deployment"


GUIDED_LOCAL_AGENT = "muse"


#: One publish token per deployment (GR #1659). Surfaces share
#: that bearer and name themselves with --desk and --worker.
#: The server stamps ingress from the bearer. Setup issues the
#: one token; the token command's issue path refuses with this
#: reason, and names it in the answer.
ONE_TOKEN_REASON = (
    "one publish token per deployment: surfaces share that bearer "
    "and name themselves with --desk and --worker; the server stamps "
    "ingress from the bearer. This command does not mint a token per surface."
)


def guided_root() -> Path:
    """The guided form's default deployment directory."""
    return Path.home() / GUIDED_ROOT_NAME


_CONNINFO_PASSWORD = re.compile(r"(?i)(password\s*=\s*)('[^']*'|\"[^\"]*\"|\S+)")


def mask_dsn(dsn: str) -> str:
    """A DSN with its password removed, for display: the host and
    database a reader needs, never the credential. Both of the
    DSN's forms are masked — the URI form drops its userinfo
    password; a keyword conninfo's ``password=`` value (quoted or
    bare) is redacted where it stands."""
    text = str(dsn)
    if journal_backend_for(text) == "postgres" and not text.startswith(
        ("postgres://", "postgresql://")
    ):
        return _CONNINFO_PASSWORD.sub(r"\1***", text)
    parts = urlsplit(text)
    netloc = parts.hostname or ""
    if parts.username:
        netloc = f"{parts.username}@{netloc}"
    if parts.port:
        netloc = f"{netloc}:{parts.port}"
    return urlunsplit((parts.scheme, netloc, parts.path, "", ""))
