# The ship group — carried by the `gameright-godot` distribution

Status: current
Read when: the ship group, web export, or post-export stamping

Part of [GameRight](../README.md). The ship group ships in the
`gameright-godot` distribution, registered through the same
`gameright.commands` entry point as every toolset. It was the
last group to leave the root distribution (issue #98 retired
the `wdbtools` package it lived in): every ship command works
on a Godot tree, so the group belongs with the Godot toolset.
It is Godot-specific tooling: release exports for the tree's
declared target, and the Pages post-export stamping — plus,
since issue #154, the assembly of a declared *content site*
for pages trees whose Pages site is static content (docs, a
showroom, a project page) rather than a game build.

| Job | Open |
| --- | --- |
| Targets: the tree declares where it ships | [targets.md](godot-ship/targets.md) |
| The ship group: gameright ship <mips|export|check|postexport|notes|about> | [ship-group.md](godot-ship/ship-group.md) |
| Adopting ship in a new game | [adopting-ship-in-a-new-game.md](godot-ship/adopting-ship-in-a-new-game.md) |
| Shipping a content site instead of a game | [shipping-a-content-site-instead-of-a-game.md](godot-ship/shipping-a-content-site-instead-of-a-game.md) |
