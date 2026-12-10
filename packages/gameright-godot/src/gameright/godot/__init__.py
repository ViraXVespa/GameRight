"""GameRight Godot toolset: the Godot-shaped commands — the look
group's .tscn/.gd third (scenes / facade / scripts), the prove
group's Godot half (script-cap, the runtime gates, the godot-qa
bridges), the lint group's GDScript hygiene writers, and the ship
group entire (release exports for a tree's declared target; moved
here from the root distribution in issue #98, retiring the old
``wdbtools`` package) — over gameright-core's federated registry
(step 5 of the GameRight reorganization). The godot_qa hygiene kit
is folded into this same distribution as the top-level ``godot_qa``
import package — the prove bridges reach it lazily, and the kit
imports nothing from the toolset or the registry."""

__version__ = "0.2.2"
