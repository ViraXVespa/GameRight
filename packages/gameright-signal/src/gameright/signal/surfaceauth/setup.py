"""One surface's setup: select its driver, declare its identity,
and sign in with the credential that driver declares."""
from __future__ import annotations

from pathlib import Path

from gameright.core import surfacecredential as cred

from ..surfaceadapter import driver_setup
from . import oidc
from .registry import SurfaceRegistry


def declare(surface: str, serve_url: str, *, desk: str = "", client_id: str = "",
            credential: str = "", out: str = "") -> tuple[Path, dict]:
    config = driver_setup(surface)
    config["serve_url"] = serve_url.rstrip("/")
    if desk:
        config["desk"] = desk
    if credential:
        config["credential"] = credential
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
    """Complete the method's sign-in and return what the
    deployment's owner enrols for this surface."""
    name = config["surface"]
    if config["credential"] == cred.CLOUD_OIDC:
        claims = oidc.claims_of(cred.credential(path, config))
        repos = ",".join(claims.get("repo_urls") or [])
        return [
            f"{name} mints its identity token on this machine; nothing is stored.",
            "Enrol it on the deployment's host:",
            f"  gameright signal surface enroll --deployment <dir> --surface {name} "
            f"--desk \"{config['desk']}\" --subject {claims.get('sub')} "
            f"--audience {cred.audience(config)} --repos {repos}",
        ]
    try:
        cred.credential(path, config, opener=opener)
        return [f"{name} is already signed in."]
    except cred.CredentialProblem:
        cred.device_sign_in(path, config, say=say, opener=opener)
    return [f"{name} is signed in with its GitHub App."]


def enroll(registry: SurfaceRegistry, surface: str, *, desk: str = "", credential: str = "",
           **fields) -> dict:
    entry = driver_setup(surface)
    entry.pop("surface")
    if desk:
        entry["desk"] = desk
    if credential:
        entry["credential"] = credential
    entry.update({k: v for k, v in fields.items() if v})
    registry.enroll(surface, entry)
    return entry


def app_registration(surface: str) -> list[str]:
    """The GitHub App settings the owner registers for one surface."""
    method = driver_setup(surface)["credential"]
    note = [] if method == cred.GITHUB_DEVICE else [
        f"{surface}'s driver uses {method}; an App is needed only with --credential github-device."]
    return note + [
        f"GitHub App for {surface} (https://github.com/settings/apps/new):",
        f"  GitHub App name: gameright-{surface}",
        "  Homepage URL: https://github.com/ViraXVespa/GameRight",
        "  Callback URL: none",
        "  Expire user authorization tokens: on",
        "  Enable Device Flow: on",
        "  Webhook Active: off",
        "  Repository, organization and account permissions: none",
        "  Where can this GitHub App be installed: Only on this account",
        "  After creating it, generate a client secret and save it to a 0600 file",
        "  on the deployment's host. The App needs no installation.",
    ]
