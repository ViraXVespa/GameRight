# The shot protocol

Status: current plan
Read when: the shot protocol's design — the contract between the tool and a game it captures

The shot protocol is the contract by which the shot group treats a capture as evidence rather than footage: the game implements a driver, the tool launches it with declared arguments, and the run's output is judged against a return contract. A run that cannot be checked is not given a verdict.

## Two subject shapes

Every capture drives one of two subject shapes, and a tree can tell which one it is.

- **A handler-driven subject** (capture, flow, movie, fullmap, tutorial): a game whose in-game driver takes the `--gameright-shot-*` args, poses the game, runs flow steps, writes the PNGs, and prints `SHOT:` mark lines. What it must provide is that driver, plus its declarations where a command reads them (scenes, flows, the movie catalog). A game without the driver cannot be posed, and these commands have no other grip on it.
- **A timeline subject** (`timeline`): a deterministic timeline stage — a frame-driven director with no game logic and no handler, whose whole state is a function of the frame number and which quits at its authored end. It declares itself in `tools/data/timelines.json` (its user args, its fps, its render size, its exact frame count); the tool records it with the engine's movie maker at that fixed fps — no protocol args are passed, there is no driver to receive them — and checks the recording against the declaration.

A subject that fits neither shape — frames driven by wall clock, unseeded randomness, or live input mid-capture — gets no faked verdict: shot has no grip to check such a run against, and the record says so.

## The flag family

The capture side launches Godot with the `--gameright-shot-*` user-arg family (`--gameright-shot`, `-seed=`, `-show=`, `-floor=`, `-out=`, `-scale=`, `-settle-ms=`, `-scene=`, `-zoom=`, and the conditional `-hud=`, `-width=`, `-height=`, `-px=`, `-pz=`, `-steps=`, `-frames=`, `-movie=1`, `-nopix=1`, `-texts=1`, `-aim=0`; the display-scale override rides in-family as `--gameright-shot-dpr=`). The scene name among them goes verbatim: the tree's own driver resolves names to scenes, and a `tools/data/scenes.json` entry's `flag` is the one declared override.

**The rename decision (Vira, 2026-12-07).** The family is `gameright-shot` only; there is no compatibility spelling — nothing in GameRight emits or accepts the predecessor `--wdb-shot-*` flags. The cost was recorded with the decision: it ends GameRight's ability to drive the frozen WhatDwellsBelow demo, whose game-side parser speaks only the old spelling and will never learn the new one. No automation broke (the demo never invoked this CLI), and the retest obligation that replaced the lost route — the flows retested against the new game repo once it implemented the protocol — stands discharged (2026-12-08, WhatDwellsBelow PR #74).

## The return contract

A capture run passes only on all of: no timeout, no error lines, the PNG written to the `--gameright-shot-out=` path within a sane size band, and exit code 0. `SHOT:` mark lines are the game's own segmentation of the run — the movie mode cuts between them. For a timeline subject the contract is the declaration itself: exactly the declared frames, numbered without gaps, at the declared size, no error lines; every frame's sha256 lands in a manifest, and `--verify` re-runs the stage and fails unless every frame is byte-identical — determinism is proved, not assumed.

## The tree declares the vocabulary

The protocol's nouns are the project's own declarations, read by the tool and never invented by it: capture's scenes from `tools/data/scenes.json` (a declaring tree's undeclared `--scene` refuses in plain words before any launch), flow files from `tools/data/shot-flows/*.json`, UI states from `states.json` (the gaps survey's ground), bake pairs from `tools/data/bakes.json`, timelines from `tools/data/timelines.json`. The flows module reads projects; it never launches Godot.

## The consumer surface is generated

`protocolgen` renders the protocol's consumer surface — flags and value shapes, flow keys, `SHOT:` mark formats, error needles — into `generated/shot_protocol.json`. The artifact is derived content: no change hand-carries its re-emission (the watcher's reconcile act re-emits it at landing), and its `--check` fails only authored defects — a file that is not the generator's JSON, carries no producer stamp, or was hand-edited apart from its stamp. Byte drift under a matching stamp, and a missing file, are regeneration notes, never failures. `gameright shot protocol-emit` writes the same artifact at a path the consumer declares.
