"""The owner gate (GR #2338): the repo owner's own login
on the signal page, in GR #2322's form.

The surfaces authenticate to the serve by a declared
key and a credential that verifies it; the owner
authenticates as herself. The one signal App carries
both flows in its landed registration
(``surfaceauth.setup.app_registration``: Callback URL
the serve's ``/auth/callback``, Device Flow on), so
the gate stands on the web flow where a browser
redirect can complete and on the device flow where
it cannot. Either way the serve verifies the issued
token is the owner's minted by the App (the surface
registry's own attestation), and holds the session
server-side. The browser holds only an opaque session
cookie; her token never leaves the serve, and her
identity in the chain is the owner's, never a desk's.

Behind the gate stands the intake write: a design
note the owner drops from the page lands as one
``owner_notes`` row in her layer, its home derived
from the note's own marks at the write, and the
homing cycle (``publish.domain_serve_ownernotes``,
the serve-estate cycle GR #3040's leg 7 seated
beside the database in the deleted consumer's
place) lands it in her repo. No agent pass stands
in the path.
"""
from __future__ import annotations

from .gate import OwnerGate
from .marks import derive_home
from .notes import OwnerNotes

__all__ = ["OwnerGate", "OwnerNotes", "derive_home"]
