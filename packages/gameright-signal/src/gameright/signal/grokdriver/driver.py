from __future__ import annotations
from pathlib import Path
from ..surfaceadapter import (
    IngestionDriver, SurfaceAdapter, register_driver,
)
from .helpers import SURFACE
from .sessions import SessionReads
from .reading import TranscriptRead


class GrokCliDriver(SessionReads, TranscriptRead, IngestionDriver):
    """An ingestion driver over a Grok CLI session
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
    """The Grok CLI surface's Adapter: this driver under
    the one app — the registration ``adapter_for`` builds
    from. Without a named root the store is the surface's
    own on its machine, ``~/.grok/sessions``."""
    return SurfaceAdapter(
        SURFACE, ingestion=GrokCliDriver(
            root if root else Path.home() / ".grok" / "sessions"),
        journal=journal, deliver=deliver, cursor=cursor)


register_driver(SURFACE, factory)


__all__ = ["GrokCliDriver", "SURFACE", "factory"]
