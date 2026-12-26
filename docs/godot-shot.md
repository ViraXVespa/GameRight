# gameright-godot-shot — screenshots as evidence

Part of [GameRight](../README.md). The shot group —
`gameright-godot-shot` (PyPI) — is the evidence surface for
Godot projects: it drives a game through the shot protocol
(the game implements the `--gameright-shot-*` user args; the
full flag family and the protocol contract are in the
[package README](../packages/gameright-godot-shot/README.md))
and does post-capture image work with its own stdlib PNG
codec, never on imglib, by design.

## Topic pages

| Page | What it answers |
| --- | --- |
| [subject-shapes.md](godot-shot/subject-shapes.md) | Two subject shapes: what a shot subject must provide |
| [shot-group.md](godot-shot/shot-group.md) | The shot group: gameright shot <capture|flow|flows|diff|crop|zoom|inspect|gaps|bake-check|ocr|textsize|movie|bake|campaign|curve|timeline|fullmap|review|show|tutorial|about> |
