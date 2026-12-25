## Starting from nothing

```bash
gameright doc roadmap init                     # milestone mode (the default)
gameright doc roadmap init --mode pillars      # pillar mode
```

`init` writes a starter `design/roadmap.yaml` (declaring the
mode, so the choice is on the record). It refuses, writing
nothing, when a roadmap already exists. The README progress
markers are yours to place: put the pair
`<!-- roadmap:begin -->` / `<!-- roadmap:end -->` where the
rendered block should live in your README (before the first
`##` heading, or at the end, are the usual spots) before the
first `render` — `render` refuses in plain words while they
are absent and writes nothing.

Then declare the groups and the first items:

```bash
gameright doc roadmap milestone --id M1 --title "Core harness"
gameright doc roadmap pillar --id P1 --title "Foundations"        # pillar mode
gameright doc roadmap add --id first-piece --title "First piece" --milestone M1
gameright doc roadmap add --id side-quest --title "Side quest" --pillar P1   # pillar mode
gameright doc roadmap add --id new-idea --title "New idea"        # no group: the holding pen
gameright doc roadmap render
```

`render` generates the README block, `ROADMAP.md`, and
`roadmap-badge.json` (a shields.io endpoint badge carrying the
derived counts; embed it with the one-liner in
[doc.md](../doc.md)). Commit the source and the renders together.
