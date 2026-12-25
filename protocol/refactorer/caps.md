## Caps

The numbers are this repo's own, declared where the
checkers read them — the file types and limits in
`design/routes.yaml`, and the caps' built-in defaults where
the tree declares nothing. Two tiers, as in the demo:

- **The ship floor fails.** A file at or over its floor is
  a prove failure, not an opinion: `gameright prove
  file-cap` and `gameright prove script-cap` name it.
- **The sweep band is working pressure.** Below the floor,
  a tighter band — in the demo's shape, half the floor —
  marks the files a size sweep works on: split where whole
  functions can move; a single function over the band stays
  whole and is reported, never sawn in half. A file under
  its floor is never split "for cleanliness" outside a
  sweep.

Docs carry tiered budgets of the same shape — a topic door
tighter than a sibling, a hard stop above both — swept by
`gameright prove docs-size`. Boot files carry the byte
budgets `design/routes.yaml` declares, enforced by
`gameright prove load-graph`. Measure with the tools,
never by eye.
