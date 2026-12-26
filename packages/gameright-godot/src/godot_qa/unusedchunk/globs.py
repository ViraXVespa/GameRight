"""Chunk globs for `prove unused --paths`, with the demo's glob meaning.

`dir/**`, `dir/x*.gd`; a bare directory or `x*` means everything under it.
"""
from __future__ import annotations

import re

SUFFIXES = (".gd", ".py", ".tscn", ".md", ".json")


def glob_re(globs: list[str]) -> re.Pattern:
    parts = []
    for raw in globs:
        for g in raw.split(","):
            g = g.strip().strip("/")
            if not g:
                continue
            if not any(c in g for c in "*?[") and not g.endswith(SUFFIXES):
                g += "/**"
            rx = re.escape(g).replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*").replace(r"\*", "[^/]*").replace(r"\?", "[^/]")
            last = g.rsplit("/", 1)[-1]
            if last != "**" and "*" in last and "." not in last:
                rx += "(?:/.*)?"
            parts.append(rx)
    return re.compile("^(?:" + "|".join(parts or ["$^"]) + ")$")


def in_chunk(rx: re.Pattern, rel: str) -> bool:
    return bool(rx.match(str(rel).replace("\\", "/")))
