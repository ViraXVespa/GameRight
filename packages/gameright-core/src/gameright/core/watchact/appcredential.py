from __future__ import annotations

"""The landing leg's machinery identity: the
gameright-signal App's installation-token git
credential (GR #2815, leg 2 — the Author's ruled
form (a)).

The ruling: the leg pushes as the App, through an
installation-token git credential in the deployment,
and a ruleset names that identity for assignment
commits only. This module is the credential half of
that form. The App's private key stands in the
deployment's store (a file the deployment names,
mode 0600); the token is minted per cycle from it —
an RS256 JWT signed with the key, the installation
read under it, the installation token struck from
the installation — and cached beside the key in the
surface credential record's own shape (0600, the
expiry carried, re-minted inside its last minutes).
Git itself draws the token: the leg's clone, fetch
and push run under a credential helper git invokes
(this module, run as ``python -m
gameright.core.watchact.appcredential <key> <app
id>``), which answers for github.com alone. The
token stands in no URL, no argument, no file but
its cache, and no log; the key's content stands in
no record at all.

The signing is the standard library alone, in
``gameright.signal.surfaceauth.oidc``'s hand-rolled
idiom — the mirror of its RS256 verification: the
same DigestInfo prefix, the private exponent in
place of the public. Core carries no dependencies,
and this leg introduces none: a freshly fetched
third-party artifact is a stop the Author's
standing clearance names, and the machinery's
identity is not the place to spend one.

Where the deployment has configured the credential
but the key does not stand, nothing here answers in
another identity's name: the leg's reads proceed as
they stand, and an assignment's push refuses in
this module's plain words — the leg never falls
back to the host's credential in silence, because
that fallback is the defect this form retires (the
leg pushing as the Author, refused by the
protection, its commits wearing a person's name).
"""
import base64
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

APP_SLUG = "gameright-signal"
API = "https://api.github.com"
_SHA256_INFO = bytes.fromhex(
    "3031300d060960864801650304020105000420")
#: Re-mint inside the token's last five minutes, so
#: a cycle never starts on a token that dies inside
#: it.
_TOKEN_MARGIN = 300.0
#: The JWT's own span: issued a minute in the past
#: against clock skew, dead nine minutes out —
#: inside GitHub's ten-minute cap.
_JWT_BACKDATE = 60
_JWT_SPAN = 540


class AppCredentialProblem(Exception):
    """The machinery identity cannot be presented,
    in plain words."""


def _shell_path(path) -> str:
    """A path rendered for a shell string: every
    backslash a forward slash. The rendering is
    exact for the composed paths this machinery
    hands a shell (see ``AppCredential.git_args``)
    and the identity on a POSIX path."""
    return str(path).replace("\\", "/")


# -- the key: a minimal DER reader, and RS256
#    signing in oidc's idiom --


def _read_tlv(data: bytes, offset: int):
    """One DER value at ``offset``: its tag, its
    content bytes, and the offset past it. Only the
    definite short and long forms a key carries."""
    if offset + 2 > len(data):
        raise AppCredentialProblem(
            "the App key's encoding ends mid-value")
    tag = data[offset]
    first = data[offset + 1]
    offset += 2
    if first & 0x80:
        count = first & 0x7F
        if count == 0 or count > 2 or offset + count > len(data):
            raise AppCredentialProblem(
                "the App key's encoding carries a length "
                "this reader does not take")
        length = int.from_bytes(data[offset:offset + count], "big")
        offset += count
    else:
        length = first
    if offset + length > len(data):
        raise AppCredentialProblem(
            "the App key's encoding ends mid-value")
    return tag, data[offset:offset + length], offset + length


def _read_sequence(data: bytes, offset: int = 0):
    """The elements of the SEQUENCE at ``offset``:
    a list of (tag, content) pairs."""
    tag, body, _ = _read_tlv(data, offset)
    if tag != 0x30:
        raise AppCredentialProblem(
            "the App key's encoding does not open with "
            "a sequence")
    elements = []
    at = 0
    while at < len(body):
        etag, content, at = _read_tlv(body, at)
        elements.append((etag, content))
    return elements


def _integer(content: bytes) -> int:
    return int.from_bytes(content, "big")


def rsa_private_numbers(pem: str):
    """(n, e, d) from a PEM RSA private key — the
    PKCS#8 wrapper GitHub's download carries, or a
    bare PKCS#1 key. Anything else is refused in
    plain words: a key this reader cannot parse is
    a key the leg cannot sign with, named as such."""
    lines = [line.strip() for line in pem.splitlines()
             if line.strip() and not line.startswith("-----")]
    try:
        der = base64.b64decode("".join(lines), validate=True)
    except (ValueError, TypeError) as exc:
        raise AppCredentialProblem(
            "the App key does not decode as a PEM key") from exc
    elements = _read_sequence(der)
    if (len(elements) >= 3 and elements[1][0] == 0x30
            and elements[2][0] == 0x04):
        # PKCS#8: version, algorithm, the key itself
        # wrapped in an octet string.
        elements = _read_sequence(elements[2][1])
    if len(elements) < 4 or any(
            tag != 0x02 for tag, _ in elements[:4]):
        raise AppCredentialProblem(
            "the App key is not an RSA private key in a "
            "form this reader takes")
    _, n, e, d = (_integer(content)
                  for _, content in elements[:4])
    if n.bit_length() < 2048:
        raise AppCredentialProblem(
            "the App key stands under 2048 bits — GitHub "
            "issues no such App key")
    return n, e, d


def sign_rs256(numbers, signing_input: bytes) -> bytes:
    """RSASSA-PKCS1-v1_5 over SHA-256, the mirror of
    oidc.rs256: the same DigestInfo prefix and
    padding, the private exponent in place of the
    public."""
    n, _, d = numbers
    size = (n.bit_length() + 7) // 8
    digest = _SHA256_INFO + hashlib.sha256(signing_input).digest()
    encoded = (b"\x00\x01" + b"\xff" * (size - len(digest) - 3)
               + b"\x00" + digest)
    return pow(int.from_bytes(encoded, "big"), d, n).to_bytes(
        size, "big")


def _b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def app_jwt(numbers, app_id, *, clock=time.time) -> str:
    """The App's JWT for one mint: issued a minute
    back against skew, dead inside GitHub's cap,
    the App's ID as issuer."""
    now = int(clock())
    header = _b64u(json.dumps(
        {"alg": "RS256", "typ": "JWT"},
        separators=(",", ":")).encode())
    payload = _b64u(json.dumps(
        {"iat": now - _JWT_BACKDATE,
         "exp": now - _JWT_BACKDATE + _JWT_SPAN,
         "iss": str(app_id)},
        separators=(",", ":")).encode())
    signing_input = f"{header}.{payload}".encode()
    return (f"{header}.{payload}."
            f"{_b64u(sign_rs256(numbers, signing_input))}")


# -- the mint: the installation read and the token,
#    over the App's standing HTTPS forms --


def _request(opener, method, path, jwt, *, data=None):
    request = urllib.request.Request(
        API + path, data=data, method=method,
        headers={"Authorization": f"Bearer {jwt}",
                 "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28",
                 "User-Agent": APP_SLUG})
    try:
        with (opener or urllib.request.urlopen)(
                request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise AppCredentialProblem(
            f"GitHub refused the machinery identity's "
            f"{method} {path} ({exc.code}) — the App's "
            f"installation or its permissions do not "
            f"stand as the deployment names them") from exc
    except OSError as exc:
        raise AppCredentialProblem(
            f"GitHub could not be reached for the "
            f"machinery identity's token: {exc}") from exc


def _installation_id(numbers, app_id, *, opener) -> int:
    """The App's one installation. The deployment's
    terrain names exactly one (the Author's account);
    none standing, or several, is a ground this
    reader names rather than chooses inside."""
    answer = _request(opener, "GET", "/app/installations",
                      app_jwt(numbers, app_id))
    rows = answer if isinstance(answer, list) else []
    if len(rows) != 1:
        raise AppCredentialProblem(
            f"the App stands under {len(rows)} installations "
            f"— the machinery identity names exactly one")
    return int(rows[0]["id"])


def _mint(numbers, app_id, *, opener, clock):
    jwt = app_jwt(numbers, app_id, clock=clock)
    installation = _installation_id(numbers, app_id, opener=opener)
    answer = _request(
        opener, "POST",
        f"/app/installations/{installation}/access_tokens",
        jwt, data=b"")
    token = str(answer.get("token") or "")
    stamp = str(answer.get("expires_at") or "")
    if not token or not stamp:
        raise AppCredentialProblem(
            "GitHub's installation answer carried no token "
            "or no expiry — nothing was kept")
    expires = datetime.strptime(
        stamp, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc).timestamp()
    return token, expires


def _cache_path(key_path: Path) -> Path:
    return key_path.with_name(key_path.name + ".token.json")


def _cached(cache: Path, *, clock):
    try:
        record = json.loads(cache.read_text(encoding="utf-8"))
        token = str(record["token"])
        expires = float(record["expires_at"])
    except (OSError, ValueError, KeyError, TypeError):
        return ""
    return token if expires - clock() > _TOKEN_MARGIN else ""


def installation_token(key_path, app_id, *, opener=None,
                       clock=time.time) -> str:
    """The installation token for the leg's next
    act: the cached one while it stands inside its
    margin, a fresh mint otherwise, kept beside the
    key in the credential record's shape. A key that
    does not stand is refused in plain words — this
    module answers for no other identity."""
    key_path = Path(key_path)
    if not key_path.is_file():
        raise AppCredentialProblem(
            f"the machinery identity does not stand: no "
            f"App private key stands at {key_path}")
    cache = _cache_path(key_path)
    token = _cached(cache, clock=clock)
    if token:
        return token
    numbers = rsa_private_numbers(
        key_path.read_text(encoding="utf-8"))
    token, expires = _mint(numbers, app_id, opener=opener,
                           clock=clock)
    from gameright.core import surfacecredential
    surfacecredential.write_private(
        cache, {"token": token, "expires_at": expires})
    return token


class AppCredential:
    """The deployment's configuration of the
    machinery identity: the App key's path and the
    App's ID, as the deployment names them. One of
    these stands per leg the ruling covers — today,
    the landing leg's assignment performance alone.
    """

    def __init__(self, key_path, app_id, *, opener=None,
                 clock=time.time):
        self.key_path = Path(key_path)
        self.app_id = str(app_id)
        self._opener = opener
        self._clock = clock

    def standing(self) -> bool:
        """The key stands where the deployment names
        it. Until it does, the identity is a named
        absence, not a fallback."""
        return self.key_path.is_file()

    def refusal_ground(self) -> str:
        """The push refusal's ground where the
        identity is configured but does not stand."""
        return (f"the assignment commit's push refused: "
                f"the machinery identity does not stand — "
                f"no App private key stands at "
                f"{self.key_path}, and the leg does not "
                f"push as the Author in its place")

    def bot_identity(self):
        """The commit author the leg's commits stand
        under while the identity stands: the App's
        bot name and its noreply address, from the
        App's ID."""
        return (f"{APP_SLUG}[bot]",
                f"{self.app_id}+{APP_SLUG}[bot]"
                f"@users.noreply.github.com")

    def git_args(self, *, python=None):
        """The git configuration the leg's own
        invocations run under: the inherited helpers
        reset first (the host's credential answers
        for the leg's other work, not for this), then
        this module as the helper. The token itself
        travels only through the helper's answer.

        The helper string rides git's shell (the
        ``!`` form), and the shell eats a backslash
        path's backslashes as escapes — on a host
        whose interpreter and key paths carry
        backslashes the helper never stands, and git
        dies at its prompt fallback (GR #3111, the
        estate's recorded refusal). Both paths are
        therefore rendered forward-slashed, which the
        shell carries whole on both hosts and the
        interpreter and the key's read accept on
        both. The rendering is on the string form,
        not the host's path flavour: the paths this
        string carries are composed by this machinery
        (the interpreter's own, the deployment's key)
        and carry no backslash as a name character on
        any host, so rendering each backslash a slash
        is exact for every path the string can carry
        — and the identity on a POSIX path, where the
        standing form is unchanged."""
        helper = (f"!{_shell_path(python or sys.executable)}"
                  f" -m "
                  f"gameright.core.watchact.appcredential "
                  f"{_shell_path(self.key_path)} {self.app_id}")
        return ["-c", "credential.helper=",
                "-c", f"credential.helper={helper}"]

    def token(self) -> str:
        return installation_token(
            self.key_path, self.app_id,
            opener=self._opener, clock=self._clock)


def main(argv=None, *, opener=None, clock=time.time,
         stdin=None, stdout=None) -> int:
    """The credential helper's entry, in git's own
    protocol: ``<key> <app id> <operation>``. Only
    ``get`` answers, and only for github.com over
    https — the helper carries one identity for one
    host, and is silent for everything else, as a
    credential helper stands. The answer is the
    token and nothing else; a refusal is printed to
    stderr in plain words and git fails the act on
    it, the leg's record carrying the ground."""
    argv = list(sys.argv[1:] if argv is None else argv)
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    if len(argv) != 3:
        print("the App credential helper takes a key path, "
              "an app id, and git's operation", file=sys.stderr)
        return 2
    key_path, app_id, operation = argv
    if operation != "get":
        return 0
    fields = {}
    for line in stdin:
        line = line.strip()
        if not line:
            break
        name, _, value = line.partition("=")
        fields[name] = value
    if (fields.get("host") != "github.com"
            or fields.get("protocol", "https") != "https"):
        return 0
    try:
        token = installation_token(
            key_path, app_id, opener=opener, clock=clock)
    except AppCredentialProblem as exc:
        print(str(exc), file=sys.stderr)
        return 1
    stdout.write(f"username=x-access-token\npassword={token}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
