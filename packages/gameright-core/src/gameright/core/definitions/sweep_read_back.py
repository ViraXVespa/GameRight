"""Core's sweep command definitions, from ``sweep read-back`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry


def register_sweep_read_back(registry: Registry) -> None:
    registry.register(
        Command(
            name="read-back",
            group="sweep",
            help="Verify one published surface against the intended text (issue #1044): fetch the surface (--surface FILE or URL — a repo file, a wiki page, a store page) and diff it line by line against the intended text (--intended FILE, the staging copy the edit was made from). The comparison is literal — universal newlines, whitespace significant, a trailing final newline not itself a line. An exact read-back is a PASS; every differing line is reported with its number and both readings, every line standing in one text with no counterpart in the other is named, and the run is a FAIL: a landing is not verified until its surface reads back as intended. A surface that cannot be fetched is named in the report and the run fails unverified. Read-only — nothing is edited or written; an intended text that cannot be read or stands empty is refused in plain words before any fetch.",
            handler="gameright.core.sweepverify:read_back",
            args=(
                Arg("surface", help="The published surface to verify: a file path, or an http(s) URL."),
                Arg("intended", help="The intended text: the staging copy the edit was made from."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="stale",
            group="sweep",
            help="Sweep named surfaces for retired terms (issue #1044): the retired-terms list (--terms FILE — one term per line, verbatim; blank lines declare nothing and a term listed twice is one term; matching is literal and case-sensitive, the list carrying its variants explicitly, in the pattern corpus's discipline) against every named surface (--surface FILE or URL, repeatable — repo files, wiki pages, fetched public pages). Every standing occurrence is reported with its surface and line; a clean set is a PASS, any standing occurrence a FAIL. A surface that cannot be fetched is named in the report, the rest complete, and the run fails — an unchecked surface stands unverified. An empty terms list, or no surface named, refuses the run in plain words before any fetch. Read-only: the sweep reports, and fixing a surface is the caller's act on the report.",
            handler="gameright.core.sweepverify:stale",
            args=(
                Arg("terms", help="The retired-terms list: one term per line, verbatim."),
                Arg("surface", many=True, help="A surface to sweep: a file path, or an http(s) URL. Repeatable."),
            ),
            access="read",
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_sweep_read_back
