extends StaticBody2D
## Stub: a mechanical gate. Opens when the lantern state it
## reads matches the state it wants (see design/overview.md).

@export var wants_lit := true

func refresh(lantern_lit: bool) -> void:
	visible = lantern_lit == wants_lit
