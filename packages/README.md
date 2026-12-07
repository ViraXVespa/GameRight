# packages/

Standalone packages extracted from the tools (CONVENTIONS.md:
"universal gets extracted"). One directory per package; each is
self-contained — its own `pyproject.toml`, README, and tests — and
importable without the `wdb` CLI or the rest of this repo.

- `imglib/` — the shared image library (keying, geometry, colour,
  comparison, inspection). The first extraction.
- `godot-qa/` — the GDScript hygiene kit: the dupes and unused
  checkers, stdlib-only, behind a checker registry the rest of the
  hygiene suite slots into. Surfaced thinly as `wdb prove dupes` /
  `wdb prove unused` (lazy import; the tools package stays
  stdlib-only).

Future extractions land here the same way (the tool-contract kit is
next in the audit's order). A package here may later graduate to its
own repo, at which point this repo consumes it like any other user.
