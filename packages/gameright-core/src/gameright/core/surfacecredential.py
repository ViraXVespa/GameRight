"""A surface's own configuration and the credential it presents
to a signal serve (GR #2322).

The configuration names the surface, its serve and its
credential method. The credential only verifies that name:
every request carries the declared surface in
``X-GameRight-Surface`` beside the credential, and a
github-device surface also carries its own verifier in
``X-GameRight-Verifier``. This lives in core
because core's claims read presents it too.

A github-device configuration may also carry the App's
``client_secret``, provisioned by the serve at enrolment
(GR #2464): the refresh grant sends it when it stands,
because GitHub's endpoint refuses this App's refresh
without it.

The route a reader travels to the configured serve
stands here too (``opener_for``, GR #3112): the serve's
readers open through it, so the carriage is stated in
the one place the configuration itself is read.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import secrets
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SURFACE_HEADER = "X-GameRight-Surface"
VERIFIER_HEADER = "X-GameRight-Verifier"
CONFIG_ENV = "GAMERIGHT_SURFACE_CONFIG"
SURFACE_ENV = "GAMERIGHT_SURFACE"
GITHUB_DEVICE = "github-device"
CLOUD_OIDC = "cloud-oidc"
METHODS = (GITHUB_DEVICE, CLOUD_OIDC)
#: The registry's shape vocabulary (GR #2271, slice 2):
#: the three shapes a surface stands in, and the persona
#: shape — an identity standing on a host surface, holding
#: no store, no desk and no credential of its own, declared
#: as a row in the layer and enrolled by its host surface's
#: verified presentation. A persona never holds a surface
#: configuration; the vocabulary stands here because the
#: registry's declaration act judges against it.
SHAPES = ("local", "cloud", "chat-only", "persona")
DEVICE_CODE_URL = "https://github.com/login/device/code"
ACCESS_TOKEN_URL = "https://github.com/login/oauth/access_token"
AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")


class CredentialProblem(Exception):
    """The surface cannot present a credential, in plain words."""


def check_name(name: str) -> str:
    if not _NAME.match(name or ""):
        raise CredentialProblem(
            f"surface name {name!r} must be lowercase letters, digits and hyphens")
    return name


def config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "gameright" / "surfaces"


def config_path(surface: str) -> Path:
    return config_dir() / f"{check_name(surface)}.json"


def credential_path(path: Path) -> Path:
    return path.with_name(path.stem + ".credential")


def verifier_path(path: Path) -> Path:
    return path.with_name(path.stem + ".verifier")


def verifier_hash(verifier: str) -> str:
    return hashlib.sha256(verifier.encode("utf-8")).hexdigest()


def verifier(path: Path) -> str:
    """This surface's verifier, generated on first use and kept
    in its own 0600 file beside the configuration."""
    target = verifier_path(path)
    try:
        return json.loads(target.read_text(encoding="utf-8"))["verifier"]
    except FileNotFoundError:
        value = secrets.token_urlsafe(32)
        write_private(target, {"verifier": value})
        return value
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise CredentialProblem(f"no readable verifier at {target}") from exc


def write_private(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        json.dump(data, out, indent=2, sort_keys=True)
        out.write("\n")
    os.chmod(tmp, 0o600)
    tmp.replace(path)


def validate(config: dict) -> dict:
    check_name(str(config.get("surface") or ""))
    if config.get("credential") not in METHODS:
        raise CredentialProblem(f"credential method must be one of {', '.join(METHODS)}")
    if not str(config.get("serve_url") or "").strip():
        raise CredentialProblem("the surface configuration names no serve_url")
    if config["credential"] == GITHUB_DEVICE and not config.get("client_id"):
        raise CredentialProblem("github-device needs the gameright-signal App's client_id")
    if "client_secret" in config:
        # The App's client secret, provisioned by the
        # serve at enrolment (GR #2464): it stands in
        # the configuration so the refresh grant can
        # send it. Only the device leg can spend it —
        # the cloud leg holds no store and no refresh —
        # so a cloud configuration carrying one is
        # written wrongly, and is refused in plain
        # words rather than carried silently.
        if config["credential"] != GITHUB_DEVICE:
            raise CredentialProblem(
                "a client_secret stands only on a github-device configuration:"
                " the cloud-oidc method holds no store for it to sustain")
        if not str(config.get("client_secret") or "").strip():
            raise CredentialProblem("the configuration's client_secret stands empty")
    return config


def locate(named: str | None = None) -> Path:
    """The configuration a run uses: the named path or surface,
    then GAMERIGHT_SURFACE_CONFIG, then GAMERIGHT_SURFACE, then
    the one configuration standing."""
    named = named or os.environ.get(CONFIG_ENV) or os.environ.get(SURFACE_ENV) or ""
    if named:
        path = Path(named).expanduser()
        if path.suffix == ".json" or path.is_file():
            return path
        return config_path(named)
    standing = sorted(config_dir().glob("*.json")) if config_dir().is_dir() else []
    if len(standing) == 1:
        return standing[0]
    if standing:
        names = ", ".join(p.stem for p in standing)
        raise CredentialProblem(f"several surfaces are configured ({names}); name one with --surface")
    raise CredentialProblem(
        "no surface is configured on this machine: run `gameright signal surface-setup`")


def load(named: str | None = None) -> tuple[Path, dict]:
    path = locate(named)
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CredentialProblem(
            f"no readable surface configuration at {path}: run `gameright signal surface-setup`") from exc
    if not isinstance(config, dict):
        raise CredentialProblem(f"{path} is not a surface configuration")
    return path, validate(config)


def _post_form(url: str, fields: dict, opener=None) -> dict:
    request = urllib.request.Request(
        url, data=urllib.parse.urlencode(fields).encode("ascii"),
        headers={"Accept": "application/json"}, method="POST")
    try:
        with (opener or urllib.request.urlopen)(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise CredentialProblem(f"GitHub did not answer {url}: {exc}") from exc


def _keep(path: Path, answer: dict, now: float) -> str:
    if not answer.get("access_token"):
        raise CredentialProblem(
            f"GitHub issued no token: {answer.get('error_description') or answer.get('error') or 'empty answer'}")
    record = {"access_token": answer["access_token"]}
    if answer.get("expires_in"):
        record["expires_at"] = now + float(answer["expires_in"])
    if answer.get("refresh_token"):
        record["refresh_token"] = answer["refresh_token"]
    write_private(credential_path(path), record)
    return record["access_token"]


def device_sign_in(path: Path, config: dict, *, say=print, opener=None,
                   sleep=time.sleep, clock=time.time) -> None:
    """GitHub's device flow for the gameright-signal App."""
    client_id = config["client_id"]
    start = _post_form(DEVICE_CODE_URL, {"client_id": client_id, "scope": "offline_access"}, opener)
    if not start.get("device_code"):
        raise CredentialProblem(
            f"GitHub refused the device sign-in: {start.get('error_description') or start.get('error')}")
    say(f"Open {start.get('verification_uri', 'https://github.com/login/device')} "
        f"and enter {start['user_code']} to sign in {config['surface']}.")
    interval = float(start.get("interval") or 5)
    deadline = clock() + float(start.get("expires_in") or 900)
    while clock() < deadline:
        sleep(interval)
        answer = _post_form(ACCESS_TOKEN_URL, {
            "client_id": client_id, "device_code": start["device_code"],
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code"}, opener)
        error = answer.get("error")
        if error == "authorization_pending":
            continue
        if error == "slow_down":
            interval = float(answer.get("interval") or interval + 5)
            continue
        _keep(path, answer, clock())
        return
    raise CredentialProblem("the device sign-in code expired before it was approved")


def _record(path: Path, config: dict) -> dict:
    try:
        record = json.loads(credential_path(path).read_text(encoding="utf-8"))
        record["access_token"]
        return record
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise CredentialProblem(
            f"{config['surface']} is not signed in: run `gameright signal surface-setup`") from exc


def _fresh(record: dict, now: float) -> bool:
    expires = record.get("expires_at")
    return expires is None or now < float(expires) - 60


def _github_token(path: Path, config: dict, opener=None, clock=time.time) -> str:
    record = _record(path, config)
    if _fresh(record, clock()):
        return record["access_token"]
    # A refresh token works once, so one process refreshes at a time.
    lock = path.with_name(path.stem + ".lock")
    deadline = time.monotonic() + 30
    while True:
        try:
            os.close(os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > 60:
                    lock.unlink(missing_ok=True)
                    continue
            except FileNotFoundError:
                continue
            if time.monotonic() > deadline:
                raise CredentialProblem(f"{config['surface']}'s sign-in refresh is held by another process")
            time.sleep(0.1)
    try:
        record = _record(path, config)
        if _fresh(record, clock()):
            return record["access_token"]
        if not record.get("refresh_token"):
            raise CredentialProblem(
                f"{config['surface']}'s sign-in expired: run `gameright signal surface-setup`")
        grant = {"client_id": config["client_id"], "grant_type": "refresh_token",
                 "refresh_token": record["refresh_token"]}
        if config.get("client_secret"):
            # The refresh grant carries the App's
            # secret when the store stands provisioned
            # (GR #2464): GitHub's endpoint refuses the
            # grant for this App without it — the refusal
            # that killed every enrolment at its first
            # refresh. A store not yet provisioned sends
            # the grant's old form, as it always has.
            grant["client_secret"] = config["client_secret"]
        answer = _post_form(ACCESS_TOKEN_URL, grant, opener)
        return _keep(path, answer, clock())
    finally:
        lock.unlink(missing_ok=True)


class _UnixConnection(http.client.HTTPConnection):
    def __init__(self, path: str):
        super().__init__("cursor-agent", timeout=10)
        self._path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self._path)


def audience(config: dict) -> str:
    return str(config.get("audience") or config["serve_url"]).rstrip("/")


def _cloud_token(config: dict) -> str:
    sock = os.environ.get("CURSOR_AGENT_SOCKET", "")
    if not sock or not hasattr(socket, "AF_UNIX"):
        raise CredentialProblem(
            "cloud-oidc needs a Grok Build cloud agent's identity socket (CURSOR_AGENT_SOCKET)")
    conn = _UnixConnection(sock)
    try:
        conn.request("POST", "/v1/tokens/oidc", body=json.dumps({"aud": audience(config)}),
                     headers={"Content-Type": "application/json"})
        response = conn.getresponse()
        answer = json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise CredentialProblem(f"the identity socket did not answer: {exc}") from exc
    finally:
        conn.close()
    if response.status != 200 or not answer.get("token"):
        raise CredentialProblem(f"the identity socket refused to mint a token (HTTP {response.status})")
    return answer["token"]


def credential(path: Path, config: dict, *, opener=None) -> str:
    if config["credential"] == CLOUD_OIDC:
        return _cloud_token(config)
    return _github_token(path, config, opener)


def headers(config: dict, token: str, surface_verifier: str = "") -> dict:
    signed = {"Authorization": f"Bearer {token}", SURFACE_HEADER: config["surface"]}
    if surface_verifier:
        signed[VERIFIER_HEADER] = surface_verifier
    return signed


def signed_headers(named: str | None = None) -> tuple[dict, dict]:
    path, config = load(named)
    token = credential(path, config)
    if config["credential"] != GITHUB_DEVICE:
        return config, headers(config, token)
    if not verifier_path(path).is_file():
        raise CredentialProblem(
            f"{config['surface']} has no verifier: run `gameright signal surface-setup`")
    return config, headers(config, token, verifier(path))


#: The runtime proxy's stated pair: the general
#: port, through which ordinary traffic leaves,
#: and the tailnet port, through which the same
#: proxy reaches the fleet's own machines.
GENERAL_PORT = 3128
TAILNET_PORT = 3130

#: A tailnet name's suffix (MagicDNS): the serve
#: a surface configuration names stands under it,
#: and so does every machine on the fleet.
TAILNET_SUFFIX = ".ts.net"


def tunnel_proxy(env: dict | None = None) -> str | None:
    """The tailnet form of the standing runtime
    proxy: its address read from the environment,
    its port set to the tailnet port. None where
    the environment names no proxy in the runtime
    form (no proxy at all, or a proxy standing at
    any other port) — the derivation claims only
    the one standing form it can name whole."""
    env = os.environ if env is None else env
    raw = env.get("HTTPS_PROXY") or env.get("https_proxy") or ""
    if not raw.strip():
        return None
    parts = urllib.parse.urlsplit(raw.strip())
    if parts.scheme not in ("http", "https"):
        return None
    if not parts.hostname or parts.port != GENERAL_PORT:
        return None
    authority = ""
    if parts.username:
        authority = parts.username
        if parts.password:
            authority += ":" + parts.password
        authority += "@"
    host = parts.hostname
    if ":" in host:
        host = f"[{host}]"
    return f"{parts.scheme}://{authority}{host}:{TAILNET_PORT}"


def route_for(url: str, env: dict | None = None) -> str | None:
    """The proxy a request for `url` travels, or
    None for the standing default route: the
    tailnet route stands only for a tailnet
    name's serve, and only where the environment
    names the runtime proxy to derive it from."""
    host = urllib.parse.urlsplit(url).hostname or ""
    if not host.endswith(TAILNET_SUFFIX):
        return None
    return tunnel_proxy(env)


def opener_for(url: str, env: dict | None = None):
    """The opener a request to the configured
    serve opens with (GR #3112). The serve stands
    on the fleet's tailnet under its MagicDNS
    name, fronted publicly by the funnel; a reader
    standing where the runtime's proxy stands
    between it and the open internet reached that
    funnel through the proxy's general port — a
    carriage that closed mid-body on the serve's
    larger answers, the state document truncated
    at the asking while the serve's own answer
    stood whole at its source and the tailnet
    carriage delivered it whole. Where
    `route_for` derives the tailnet route, the
    request travels it; everywhere else the
    opener is urllib's own urlopen — the identical
    callable the readers stood on before this
    route existed, so a reader whose serve stands
    anywhere else (the serve machine itself, a
    scratch serve, a test's fake) is untouched.
    No address stands written here: the proxy's
    address is read from the environment at the
    asking, and only its port is the runtime's
    stated pair."""
    proxy = route_for(url, env)
    if proxy is None:
        return urllib.request.urlopen
    handler = urllib.request.ProxyHandler(
        {"http": proxy, "https": proxy})
    return urllib.request.build_opener(handler).open


def main(argv=None) -> int:
    """Print this surface's request headers, one per line, for a
    shell caller such as the wake hook."""
    args = sys.argv[1:] if argv is None else argv
    try:
        _, signed = signed_headers(args[0] if args else None)
    except CredentialProblem as exc:
        print(exc, file=sys.stderr)
        return 1
    for key, value in signed.items():
        print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
