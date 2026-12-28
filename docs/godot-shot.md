# gameright-godot-shot — screenshots as evidence

Status: current
Read when: screenshots or the shot protocol

Part of [GameRight](../README.md). The shot group —
`gameright-godot-shot` (PyPI) — is the evidence surface for
Godot projects: it drives a game through the shot protocol
(the game implements the `--gameright-shot-*` user args; the
full flag family and the protocol contract are in the
[package README](../packages/gameright-godot-shot/README.md))
and does post-capture image work with its own stdlib PNG
codec, never on imglib, by design.

| Job | Open |
| --- | --- |
| Two subject shapes: what a shot subject must provide | [subject-shapes.md](godot-shot/subject-shapes.md) |
| The shot group: gameright shot <capture|flow|flows|diff|crop|zoom|inspect|gaps|bake-check|ocr|textsize|movie|bake|campaign|curve|timeline|fullmap|review|show|tutorial|about> | [shot-group.md](godot-shot/shot-group.md) |
| `gameright shot bake`: declared bake steps | [bake.md](godot-shot/bake.md) |
| `gameright shot curve`: the playtest curve | [curve.md](godot-shot/curve.md) |
