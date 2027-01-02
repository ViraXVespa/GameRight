from __future__ import annotations
from gameright.core.registry import Arg, Registry
from .standup import _cmd


def _register_11(registry: Registry) -> None:
    registry.register(_cmd(
        "lane",
        "The lane report (issue #2861): one parent card's emergency lane rendered from the read layer's derivation (standing_lane_cards) alone — per lane card, its standing, its worker's last movement, and the carrying PR's check standing from the layer's ingested GitHub record, composed by the layer's own verdict composition (the cluster rule pr-verify judges by). The lane is the parent's children carrying the emergency mark — the Priority field standing at critical on the card's field record (GR #3187) — as the layer states both the parentage and the mark; the parent stands as OWNER/REPO#N (default: the Monitor phase parent, ViraXVespa/GameRight#2709). The lines are the report itself: mechanical, deterministic, a database read in seconds — the form that replaces an agent waking every five minutes to curl the served state, make board calls, and compose prose. A standing the layer cannot state stands as its named absence on the card's own line (no worker stands on its record; no carrying PR stands linked in the layer) — stated, never filled in and never read as a zero. The DSN is never printed.",
        "lane_cmd",
        args=(
            Arg("parent", kind="positional", optional=True, help="The parent card as OWNER/REPO#N whose emergency lane the report renders (default: ViraXVespa/GameRight#2709)."),
            Arg("dsn", help="The Postgres DSN of the domain layer; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access="read",
    ))


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_11
