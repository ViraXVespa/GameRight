extends SceneTree
## The project's own boot check: the main scene loads and stands
## up. Speaks the prove RESULT line and exits with the verdict.
##   godot --headless --path . --script tools/check_boot.gd


func _init() -> void:
	var packed := load("res://main.tscn") as PackedScene
	if packed == null:
		print("RESULT FAIL main scene did not load")
		quit(1)
		return
	var scene := packed.instantiate()
	root.add_child(scene)
	print("RESULT PASS main scene loads")
	quit(0)
