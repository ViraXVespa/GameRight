"""A capture set's filing slugs.

The slug a named view files under: the name folded to
lowercase words joined by dashes, every other
character a separator.
"""

from __future__ import annotations

import re

_SLUG = re.compile(r"[^a-z0-9]+")


def slugify(name: str) -> str:
    """A filing slug from a name."""
    return _SLUG.sub("-", name.lower()).strip("-")
