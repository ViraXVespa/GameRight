"""CLI definitions for Grok Bot Surface Adapter commands."""
from __future__ import annotations

from gameright.core.registry import Arg, Registry, stand_down
from .standup import _cmd


def _register_6(registry: Registry) -> None:
    registry.register(_cmd(
        "grok-bot-setup",
        "Generate an HMAC signing secret (0600) and machine-readable setup bundle (grok-bot-driver.json) for a dedicated Grok Bot desk.",
        "grok_bot_setup_cmd",
        args=(
            Arg("desk", required=True, help="Canonical desk name for this Grok Bot environment."),
            Arg("serve-url", required=True, help="Base URL of the GameRight domain serve."),
            Arg("webhook-url", help="Grok Bot webhook routine URL (optional at initial setup)."),
            Arg("out-dir", help="Output directory for grok-bot-driver.json (default: current directory)."),
            Arg("secret-file", help="Path for the 0600 HMAC secret file (default: <out-dir>/<desk>.hmac.secret)."),
        ), access="write", posture=stand_down(
        "The signal grok-bot-setup surface",
        "its HMAC secret file and setup bundle writes",
    ),
    ))
    registry.register(_cmd(
        "grok-bot-webhook",
        "Register one Grok Bot persona's webhook routine URL and HMAC signing secret in the deployment's grok-bot-webhooks.json (0600), which the serve reads to send that persona's signed webhook wakes.",
        "grok_bot_webhook_cmd",
        args=(
            Arg("deployment", required=True, help="The deployment directory the serve runs from."),
            Arg("persona", required=True, help="The persona's key, lowercase and hyphenated (refactorer, graphpaw, piper, toolio, bottie-boop)."),
            Arg("webhook-url", required=True, help="The persona routine's webhook URL."),
            Arg("secret-file", required=True, help="File holding the persona routine's HMAC signing secret (read, never printed)."),
        ), access="write", posture=stand_down(
        "The signal grok-bot-webhook surface",
        "its deployment-side webhook registration write",
    ),
    ))
    registry.register(_cmd(
        "observe",
        "Push one surface observation (started, activity, finished, screen) to the GameRight domain serve's POST /observations endpoint.",
        "observe_cmd",
        args=(
            Arg("serve-url", help="Base URL of the GameRight domain serve (default: the surface configuration's)."),
            Arg("worker", required=True, help="Canonical worker id."),
            Arg("kind", required=True, help="Observation kind: started | activity | finished | screen."),
            Arg("desk", help="Canonical desk name (default: the surface's row in the layer)."),
            Arg("summary", help="Short plain-text summary of the observation."),
            Arg("label", help="Work label for started observations."),
            Arg("source-key", help="Explicit idempotent source_key (derived deterministically if omitted)."),
            Arg("issue-ref", help="Optional issue reference carried in refs.issue_ref."),
            Arg("surface", help="The surface configuration to sign with (default: the one configured)."),
        ), access="write", posture=stand_down(
        "The signal observe surface",
        "its observation POST to the domain serve",
    ),
    ))

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_6
