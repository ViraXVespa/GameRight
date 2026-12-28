"""Grok Build's driver registration (GR #2287, GR #2322).

The surface reports through the serve's observation route, so
its Adapter carries no local reader.
"""
from __future__ import annotations

from .surfaceadapter import SurfaceAdapter, register_driver

SURFACE = "grok-build"


def factory(root=None, journal=None, deliver=None, cursor=None) -> SurfaceAdapter:
    return SurfaceAdapter(SURFACE, journal=journal, deliver=deliver, cursor=cursor)


register_driver(SURFACE, factory)
