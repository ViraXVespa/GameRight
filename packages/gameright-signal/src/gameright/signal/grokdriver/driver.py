from __future__ import annotations
from pathlib import Path
from ..surfaceadapter import (
    IngestionDriver, SurfaceAdapter, register_driver,
)
from .helpers import SURFACE
from .sessions import SessionReads
from .reading import TranscriptRead


class GrokBuildDriver(SessionReads, TranscriptRead, IngestionDriver):
    """An ingestion driver over a Grok Build session
    store: ``root`` is the sessions folder (one working-
    directory folder per directory the surface worked in,
    one session folder per session inside it). It is
    configuration, as the session-file source's root is —
    this module hard-codes no host path."""

    surface = SURFACE

    def __init__(self, root):
        self.root = Path(root)

    # -- discovery --


    # -- record forms --


    # -- the read --


def factory(root=None, journal=None, deliver=None, cursor=None) -> SurfaceAdapter:
    """The Grok Build surface's Adapter: this driver under
    the one app — the registration ``adapter_for`` builds
    from. Without a named root the store is the surface's
    own on its machine, ``~/.grok/sessions``."""
    return SurfaceAdapter(
        SURFACE, ingestion=GrokBuildDriver(
            root if root else Path.home() / ".grok" / "sessions"),
        journal=journal, deliver=deliver, cursor=cursor)


register_driver(SURFACE, factory, shape="local", desk="Grok Build")


__all__ = ["GrokBuildDriver", "SURFACE", "factory"]
