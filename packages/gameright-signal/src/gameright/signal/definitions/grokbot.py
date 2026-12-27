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
            Arg("token-env", default="GAMERIGHT_PUBLISH_TOKEN", help="Environment variable holding the bearer publish token."),
        ), access="write", posture=stand_down(
        "The signal grok-bot-setup surface",
        "its HMAC secret file and setup bundle writes",
    ),
    ))
    registry.register(_cmd(
        "observe",
        "Push one surface observation (started, activity, finished, screen) to the GameRight domain serve's POST /observations endpoint.",
        "observe_cmd",
        args=(
            Arg("serve-url", required=True, help="Base URL of the GameRight domain serve."),
            Arg("worker", required=True, help="Canonical worker id."),
            Arg("kind", required=True, help="Observation kind: started | activity | finished | screen."),
            Arg("desk", help="Canonical desk name (defaults to the token's agent on the server)."),
            Arg("summary", help="Short plain-text summary of the observation."),
            Arg("label", help="Work label for started observations."),
            Arg("source-key", help="Explicit idempotent source_key (derived deterministically if omitted)."),
            Arg("issue-ref", help="Optional issue reference carried in refs.issue_ref."),
            Arg("token-env", default="GAMERIGHT_PUBLISH_TOKEN", help="Environment variable holding the bearer publish token."),
        ), access="write", posture=stand_down(
        "The signal observe surface",
        "its observation POST to the domain serve",
    ),
    ))
