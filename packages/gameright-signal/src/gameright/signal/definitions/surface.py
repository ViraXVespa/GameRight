"""CLI definitions for surface setup and enrolment (GR #2322)."""
from __future__ import annotations

from gameright.core.registry import Arg, Registry, stand_down, value
from .standup import _cmd


def _register_7(registry: Registry) -> None:
    registry.register(_cmd(
        "surface-setup",
        "Set up this machine's surface: declare its key, sign in with its credential method, and generate its verifier; enrolment completes at its first verified presentation. With no --surface, list the surfaces.",
        "surface_setup_cmd",
        args=(
            Arg("surface", help="The surface key: muse, grok-cli, grok-build or grok-bot."),
            Arg("serve-url", help="Base URL of the domain serve."),
            Arg("client-id", help="Client ID of the gameright-signal GitHub App (github-device)."),
            Arg("credential", help="Credential method for a surface added to the layer: github-device | cloud-oidc."),
            Arg("out", help="Configuration path (default: ~/.config/gameright/surfaces/<surface>.json)."),
        ), access="write", posture=stand_down(
        "The signal surface-setup surface", "its surface configuration and sign-in"),
    ))
    registry.register(_cmd(
        "surface",
        "Enrol, revoke or list the layer's surface rows; app prints or configures the one gameright-signal GitHub App.",
        "surface_cmd",
        args=(
            Arg("action", kind="positional", help="enroll | revoke | list | app."),
            Arg("deployment", help="Deployment directory."),
            Arg("surface", help="The surface key."),
            Arg("verifier-hash", help="github-device: the SHA-256 hash of the surface's verifier."),
            Arg("subject", help="cloud-oidc: the token's sub claim."),
            Arg("audience", help="cloud-oidc: the serve URL the token is minted for."),
            Arg("repos", help="cloud-oidc: comma-separated host/owner/repo the agent may run on."),
            Arg("shape", help="Add or change a surface row: local | cloud | chat-only | persona."),
            Arg("desk", help="Add or change a surface row: its desk."),
            Arg("credential", help="Add or change a surface row: github-device | cloud-oidc."),
            Arg("host", help="Declare a persona row (issue #2271, slice 2): the host surface's key. A persona stands on its host — it holds no credential of its own, and its enrolment completes at the host's verified presentation; the credential defaults to the host's method where none is given. Only a persona row names a host."),
            Arg("client-id", help="app: the gameright-signal App's client ID."),
            Arg("client-secret-file", help="app: the App's client secret (default: <deployment>/gameright-signal.secret)."),
            Arg("owner", help="app: the GitHub login that must have approved each sign-in."),
        ), access=lambda a: value(a, "action") in ("enroll", "revoke") or (
            value(a, "action") == "app" and bool(value(a, "client_id"))),
        posture=stand_down(
        "The signal surface enrolment", "its surface enrolment and revocation",
        specimens=({"action": "enroll"}, {"action": "list"})),
    ))

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_7
