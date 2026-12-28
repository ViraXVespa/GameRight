# GameRight without Godot — the portable path

Status: current
Read when: the portable path on an engine other than Godot

Part of [GameRight](../README.md). Six of the toolsets are
generic: they work on any project tree, whatever the engine —
Unity, Unreal, Godot, or a custom one. This page is the setup
for that path: install only the generic toolsets and skip the
Godot packages entirely. What the generic toolsets assume about
a project is a layout of documents and data files, not an
engine; the Godot-specific surface (the shot protocol, the
runtime gates, the godot-qa checkers, web export) lives in the
two Godot toolsets and the ship group, covered by
[game-setup.md](game-setup.md) §4 and the Godot pages.

| Job | Open |
| --- | --- |
| Install: only the generic toolsets, and what the machine needs | [install.md](non-godot/install.md) |
| The toolsets you get, and the Godot half you don't | [toolsets.md](non-godot/toolsets.md) |
| What a project adopts: the documents-and-data layout the generic commands read | [adoption.md](non-godot/adoption.md) |
| Known seams, named plainly | [seams.md](non-godot/seams.md) |
