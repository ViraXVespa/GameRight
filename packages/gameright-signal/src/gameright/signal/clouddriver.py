"""Grok Build Cloud's driver registration (GR #2287, GR #2322).

The surface reports through the serve's observation route, so
its Adapter carries no local reader. Its credential is the
platform's own identity token, minted per request.
"""
from __future__ import annotations

from .surfaceadapter import SurfaceAdapter, register_driver

SURFACE = "grok-build-cloud"


def factory(root=None, journal=None, deliver=None, cursor=None) -> SurfaceAdapter:
    return SurfaceAdapter(SURFACE, journal=journal, deliver=deliver, cursor=cursor)


register_driver(SURFACE, factory, shape="cloud", desk="Grok Build Cloud",
                credential="cloud-oidc")
