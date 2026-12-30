"""One surface's setup on its own host: declare its key, sign
in with its credential method, and generate its verifier."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path

from gameright.core import surfacecredential as cred

from ..domainschema.tables_surfaces import SURFACE_ROWS
from . import oidc
from .registry import APP_NAME, SECRET_FILENAME


def declare_at_serve(path: Path, config: dict, *, type_name: str,
                     mode: str, primary: str, display_name: str = "",
                     opener=None) -> dict:
    """Present this surface's self-declaration to the
    serve (GR #2795): the declaration act a helper
    instance makes on its own person's word, over the
    signed route the standing reads travel. The body
    names the type it stands as, the mode it works in,
    and the primary it works for; the presentation in
    the headers is the sign-in this setup just made —
    the declaration is made under it, and the serve
    enrols the instance over the row the declaration
    writes, in the same act. A refusal comes back in
    the serve's own plain words and is carried to the
    surface unchanged: nothing stands declared where
    the serve refused."""
    token = cred.credential(path, config, opener=opener)
    verifier = (cred.verifier(path)
                if config["credential"] == "github-device" else "")
    signed = cred.headers(config, token, verifier)
    body = json.dumps({
        "type": type_name, "mode": mode, "primary": primary,
        "display_name": display_name,
    }).encode("utf-8")
    request = urllib.request.Request(
        config["serve_url"].rstrip("/") + "/surfaces/declare",
        data=body, method="POST",
        headers={**signed, "Content-Type": "application/json"})
    open_url = opener or urllib.request.urlopen
    try:
        with open_url(request) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            words = json.loads(
                exc.read().decode("utf-8")).get("error", "")
        except (ValueError, UnicodeDecodeError):
            words = ""
        raise RuntimeError(
            words or f"the serve refused the declaration ({exc.code})"
        ) from exc


def known_surfaces() -> list[str]:
    return [key for key, *_ in SURFACE_ROWS]


def declare(surface: str, serve_url: str, *, client_id: str = "", credential: str = "",
            out: str = "") -> tuple[Path, dict]:
    cred.check_name(surface)
    seeded = {key: method for key, _, _, method in SURFACE_ROWS}
    if surface not in seeded and not credential:
        raise ValueError(f"{surface} is not one of {', '.join(seeded)}; "
                         "name --credential for a surface added to the layer")
    config = {"surface": surface, "serve_url": serve_url.rstrip("/"),
              "credential": credential or seeded[surface]}
    path = Path(out).expanduser() if out else cred.config_path(surface)
    standing = cred.load(str(path))[1] if path.is_file() else {}
    if config["credential"] == cred.GITHUB_DEVICE:
        config["client_id"] = client_id or standing.get("client_id", "")
    cred.validate(config)
    if standing.get("client_id") != config.get("client_id"):
        cred.credential_path(path).unlink(missing_ok=True)
    cred.write_private(path, config)
    return path, config


def sign_in(path: Path, config: dict, *, say=print, opener=None) -> list[str]:
    """Complete the method's sign-in and return the setup's
    closing lines. Nothing in them waits on a second act:
    enrolment completes at the surface's first verified
    presentation (GR #2406)."""
    name = config["surface"]
    if config["credential"] == cred.CLOUD_OIDC:
        claims = oidc.claims_of(cred.credential(path, config))
        repos = ",".join(claims.get("repo_urls") or [])
        return [
            f"{name} mints its identity token on this machine; nothing is stored.",
            f"claims: subject {claims.get('sub')}, audience {cred.audience(config)}, "
            f"repositories {repos}",
            "Enrolment completes at its first verified presentation: the serve records"
            " those claims from the first token that verifies. No host act follows.",
        ]
    try:
        cred.credential(path, config, opener=opener)
        state = f"{name} is already signed in."
    except cred.CredentialProblem:
        cred.device_sign_in(path, config, say=say, opener=opener)
        state = f"{name} is signed in with the {APP_NAME} App."
    digest = cred.verifier_hash(cred.verifier(path))
    return [
        state,
        f"verifier: {cred.verifier_path(path)} (mode 0600)",
        f"verifier hash: {digest}",
        "Enrolment completes at its first verified presentation: the serve stores"
        " that hash when the surface's first signed request verifies under it."
        " No host act follows.",
    ]


def app_registration() -> list[str]:
    """The settings of the one GitHub App the signal system uses."""
    return [
        "The signal system's GitHub App (https://github.com/settings/apps/new):",
        f"  GitHub App name: {APP_NAME}",
        "  Homepage URL: https://github.com/ViraXVespa/GameRight",
        "  Callback URL: https://vincentv-laptop.tail34b98c.ts.net/auth/callback",
        "  Expire user authorization tokens: on",
        "  Enable Device Flow: on",
        "  Webhook Active: off",
        "  Repository, organization and account permissions: none",
        "  Where can this GitHub App be installed: Only on this account",
        f"  Save its client secret to <deployment>/{SECRET_FILENAME} (mode 0600) on the host.",
        "  The App needs no installation.",
        "  Then: gameright signal surface app --deployment <dir> --client-id <id> --owner <login>",
    ]
