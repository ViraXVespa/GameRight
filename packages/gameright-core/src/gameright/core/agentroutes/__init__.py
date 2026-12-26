"""Agent routes: the capability model behind ``gameright doc routes``.

A route is a capability vector, not an agent's name (issue
#557). Four capabilities, each a small closed vocabulary:

- ``reach`` — where the agent runs relative to the user's
  machine: ``local`` (the user's own environment), ``hosted``
  (a provider workspace) or ``none`` (a chat surface with no
  environment at all).
- ``code`` — its code access: ``write`` (edits the checkout
  directly), ``propose`` (branches and pull requests it cannot
  land itself), ``emit`` (artefacts a human or another agent
  applies) or ``none``.
- ``execution`` — ``full`` (runs the project's tools itself),
  ``host-mediated`` (a human or host runs what it emits and
  pastes results back) or ``none``.
- ``persistence`` — ``workspace`` (a durable checkout between
  sessions) or ``session`` (the conversation only).

Three presets name the vectors the harness ships language
for — Local, Cloud and Web (see PRESETS). A project declares
its routes in ``design/routes.yaml``, under the boot section:
a preset by name (an empty entry), or a custom route as its
four values; an agent profile rides a route, or declares its
own vector. The declaration's reader is routedecl.py; the
model in prose is docs/routes.md.

This module is the model and the read itself: render a tree's
declared routes and profiles, and classify a described agent
against the presets — an exact match takes the preset; no
match is a custom vector, reported with its nearest preset.
"""
from __future__ import annotations
from .axes import (
    AXES,  # noqa: F401
    AXIS_NAMES,  # noqa: F401
    PRESETS,  # noqa: F401
    PRESET_BLURBS,  # noqa: F401
    RouteError,  # noqa: F401
    classify,  # noqa: F401
    nearest_text,  # noqa: F401
    validate_vector,  # noqa: F401
    vector_text,  # noqa: F401
)
from .routes import routes  # noqa: F401
