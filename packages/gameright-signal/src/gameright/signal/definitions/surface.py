"""CLI definitions for surface setup and enrolment (GR #2322)."""
from __future__ import annotations

from gameright.core.registry import Arg, Registry, stand_down, value
from .standup import _cmd


def _register_7(registry: Registry) -> None:
    registry.register(_cmd(
        "surface-setup",
        "Set up this machine's surface from its driver: declare its identity, shape and desk, and sign in with the credential the driver declares. With no --surface, list the drivers.",
        "surface_setup_cmd",
        args=(
            Arg("surface", help="The driver to select, e.g. grok-build, grok-bot, grok-build-cloud, muse."),
            Arg("serve-url", help="Base URL of the domain serve."),
            Arg("desk", help="Desk identity (default: the driver's)."),
            Arg("client-id", help="Client ID of this surface's GitHub App (github-device)."),
            Arg("credential", help="Override the driver's credential method: github-device | cloud-oidc."),
            Arg("out", help="Configuration path (default: ~/.config/gameright/surfaces/<surface>.json)."),
        ), access="write", posture=stand_down(
        "The signal surface-setup surface", "its surface configuration and sign-in"),
    ))
    registry.register(_cmd(
        "surface",
        "Enrol, revoke or list the surfaces a deployment's serve verifies; app prints the GitHub App settings for one surface.",
        "surface_cmd",
        args=(
            Arg("action", kind="positional", help="enroll | revoke | list | app."),
            Arg("deployment", help="Deployment directory."),
            Arg("surface", help="The surface's driver name."),
            Arg("desk", help="Desk identity (default: the driver's)."),
            Arg("credential", help="Override the driver's credential method."),
            Arg("client-id", help="github-device: the surface App's client ID."),
            Arg("client-secret-file", help="github-device: a file holding the App's client secret."),
            Arg("owner", help="github-device: the GitHub login that must have approved the sign-in."),
            Arg("subject", help="cloud-oidc: the token's sub claim."),
            Arg("audience", help="cloud-oidc: the serve URL the token is minted for."),
            Arg("repos", help="cloud-oidc: comma-separated host/owner/repo the agent may run on."),
        ), access=lambda a: value(a, "action") in ("enroll", "revoke"), posture=stand_down(
        "The signal surface enrolment", "its surface enrolment and revocation",
        specimens=({"action": "enroll"}, {"action": "list"})),
    ))
