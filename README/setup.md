## Setup

The tools shell out to external programs — ffmpeg, Godot,
Tesseract, and friends — and those programs are part of the setup,
not optional extras. They are declared per toolset, in each
toolset's own deps fragment set (the
[`deps/`](https://github.com/ViraXVespa/GameRight/blob/main/deps) set
at the root is core's manifest, and docs/core/deps.md the field
reference); setup is finished when
the gate says so:

```
gameright prove deps
```

It aggregates the manifests of the toolsets actually installed and
prints one line per dep that install needs — found, or MISSING
with how to get it — and fails while any required dep is absent.
A generic-only install is never asked for Godot; a full install is
checked against everything. The full story is
[docs/setup.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/setup.md).
