"""CLI definitions for surface setup and enrolment (GR #2322)."""
from __future__ import annotations

from gameright.core.registry import Arg, Registry, stand_down, value
from .standup import _cmd


def _register_7(registry: Registry) -> None:
    registry.register(_cmd(
        "surface-setup",
        "Set up this machine's surface: declare its key, sign in with its credential method, and generate its verifier; enrolment completes at its first verified presentation. With --declare-for, a helper instance declares itself: the sign-in is its presentation, and the serve stands its registry row and its desk-for relation in the same act. With no --surface, list the surfaces.",
        "surface_setup_cmd",
        args=(
            Arg("surface", help="The surface key: muse, grok-cli, grok-build or grok-bot."),
            Arg("serve-url", help="Base URL of the domain serve."),
            Arg("client-id", help="Client ID of the gameright-signal GitHub App (github-device)."),
            Arg("credential", help="Credential method for a surface added to the layer: github-device | cloud-oidc."),
            Arg("out", help="Configuration path (default: ~/.config/gameright/surfaces/<surface>.json)."),
            Arg("declare-for", help="Self-declaration (issue #2795): the primary this instance works for — a desk name, or a standing surface's key. Names the desk-for relation the serve records beside the new row."),
            Arg("declare-type", help="Self-declaration: the surface type this instance stands as (its kind — grok-build, grok-bot, ...); the type supplies the row's shape, desk binding and credential form."),
            Arg("mode", help="Self-declaration: the mode this instance works in — pseudo-desk | co-orchestrator."),
            Arg("display-name", help="Self-declaration: the name the instance is known by, carried on its row beside its key."),
        ), access="write", posture=stand_down(
        "The signal surface-setup surface", "its surface configuration and sign-in"),
    ))
    registry.register(_cmd(
        "surface",
        "Enrol, revoke, list or read the setup coverage of the layer's surface rows; app prints or configures the one gameright-signal GitHub App.",
        "surface_cmd",
        args=(
            Arg("action", kind="positional", help="enroll | revoke | list | coverage | app."),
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
            Arg("type", help="Declare an instance of a surface type (issue #2766): the type supplies the shape, the desk binding and the credential form the declaration leaves unnamed. A kind is a type, not an identity — two instances of one type are two rows, told apart by what their presentations attest."),
            Arg("display-name", help="Declare the name the Author knows the instance by, carried on its row beside its key."),
            Arg("login", help="Declare the GitHub login the instance's device presentations attest, recorded on its row: the identity check reads each presentation's attested login against the row's recorded login alone."),
            Arg("bundle-taken-up", kind="flag", help="State the surface's own uptake on its row (issue #2766): its setup bundle taken up. Coverage's stated half — the layer records the statement, it fabricates none."),
            Arg("cadence", help="State the surface's cadence in its own words, beside the bundle statement on its row."),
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
