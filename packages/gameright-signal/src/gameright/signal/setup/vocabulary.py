from __future__ import annotations
import os
import re
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from ..journal import journal_backend_for


#: The environment variable a deployment may name its Postgres
#: DSN through, so the value need not ride a command line
#: (GR #1091). The DSN names the deployment's database — on a
#: domain-declared deployment, the domain layer's home — so
#: the variable carries the domain name (GR #1837); it carried
#: the journal's name while the domain layer's database stood
#: declared as a journal. Setup reads it only when no
#: --domain-dsn is given.
DSN_ENV = "GAMERIGHT_DOMAIN_DSN"


#: The file a deployment keeps its standing environment
#: in — the domain DSN among the names it carries, in the
#: file the deployment's own acts source. The discovery's
#: target (GR #3076, in GR #3038's form).
DEPLOYMENT_ENV_FILE = "domain-pg.env"


def deployment_dirs(env: dict, named: str | None = None) -> list[Path]:
    """The deployment's standing places, in the order the
    discovery seeks its env file: the directory the caller
    named (a --deployment act's own directory), the
    directory ``GAMERIGHT_SIGNAL_DEPLOYMENT`` names (the
    deployment's own declared place — the idiom the
    pr-verify route already reads), the guided form's
    default place in the home directory, and the house's
    standing coordination place. A directory named twice
    is sought once."""
    home = Path(env.get("HOME") or Path.home())
    dirs: list[Path] = []
    if named and str(named).strip():
        dirs.append(Path(str(named)).expanduser())
    declared = (env.get("GAMERIGHT_SIGNAL_DEPLOYMENT") or "").strip()
    if declared:
        dirs.append(Path(declared).expanduser())
    dirs.append(home / GUIDED_ROOT_NAME)
    dirs.append(home / "workspace" / "coordination" / "signal-deployment")
    seen: list[Path] = []
    for directory in dirs:
        if directory not in seen:
            seen.append(directory)
    return seen


def env_file_dsn(path: Path) -> str | None:
    """The domain DSN a deployment env file names, or
    None: the file's ``GAMERIGHT_DOMAIN_DSN``, read from
    ``NAME=value`` lines (an ``export`` prefix and
    surrounding quotes tolerated). Only that name is
    read; no value read here is printed or logged
    anywhere. An unreadable or absent file names
    nothing."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return None
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name = name.strip()
        if name.startswith("export "):
            name = name[len("export "):].strip()
        if name != DSN_ENV:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if value:
            return value
    return None


def discovered_dsn(env: dict | None = None,
                   named: str | None = None) -> str:
    """The domain layer's DSN discovered in the
    deployment's standing places, or "" where no place
    names one: the first place whose env file names a
    DSN supplies it. The discovery fills an absence —
    it stands last in every resolution that reads it,
    behind a deployment's declaration, --dsn, and the
    environment variable, and it never overrides a
    presence (GR #3076, in GR #3038's form for the
    design route)."""
    env = os.environ if env is None else env
    for directory in deployment_dirs(env, named):
        found = env_file_dsn(directory / DEPLOYMENT_ENV_FILE)
        if found:
            return found
    return ""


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
