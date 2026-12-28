"""Surface Adapter registration for the Grok Bot surface."""
from __future__ import annotations

from ..surfaceadapter import SurfaceAdapter, register_driver
from .helpers import SIGNATURE_HEADER, SURFACE
from .ingestion import GrokBotIngestion
from .realization import GrokBotRealization


def factory(
    root=None,
    journal=None,
    deliver=None,
    cursor=None,
    *,
    desk: str = "",
    webhook_url: str = "",
    secret: str = "",
    signature_header: str = SIGNATURE_HEADER,
) -> SurfaceAdapter:
    """Build the Grok Bot SurfaceAdapter with ingress and egress drivers."""
    return SurfaceAdapter(
        SURFACE,
        ingestion=GrokBotIngestion(root, default_desk=desk),
        realization=GrokBotRealization(
            desk=desk,
            webhook_url=webhook_url,
            secret=secret,
            signature_header=signature_header,
        ),
        journal=journal,
        deliver=deliver,
        cursor=cursor,
    )


register_driver(SURFACE, factory, shape="cloud", desk="Grok")

__all__ = ["SURFACE", "factory"]
