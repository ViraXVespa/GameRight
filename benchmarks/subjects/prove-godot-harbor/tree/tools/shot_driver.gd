extends Node
## The game's shot driver: an autoload that stays inert unless the
## process was launched with --gameright-shot-* user arguments.
##
## On a shot launch it stages the scene the arguments name, runs
## the flow steps the steps file lists, and captures the frames the
## steps ask for. Step vocabulary:
##   {"op": "wait", "frames": n}
##   {"op": "interact", "kind": "open", "mode": "<board mode>"}
##       — calls the board's show_<mode>().
##   {"op": "assert", "target": "host.ui.mode", "equals": "<value>"}
##       — resolves the dotted path from the staged scene ("host")
##       and fails the run when the value differs.
##   {"op": "shot", "name": "<frame name>"} — captures the frame.
##   {"op": "mark", "name": "<name>"} — prints a SHOT mark line.
## Captures print "SHOT: shot name=<name> size=<bytes>" lines; a
## failed assert pushes an error and exits non-zero.

const SCENES := {"harbour": "res://main.tscn"}

var _args := {}


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--gameright-shot-"):
			var body := a.trim_prefix("--gameright-shot-")
			var eq := body.find("=")
			if eq >= 0:
				_args[body.substr(0, eq)] = body.substr(eq + 1)
	if _args.is_empty():
		return
	call_deferred("_run")


func _run() -> void:
	var scene_name := str(_args.get("scene", "harbour"))
	var path := str(SCENES.get(scene_name, ""))
	if path == "":
		push_error("shot driver: no scene named " + scene_name)
		get_tree().quit(2)
		return
	get_tree().change_scene_to_file(path)
	await _frames(6)
	var steps: Array = []
	var steps_path := str(_args.get("steps", ""))
	if steps_path != "":
		var text := FileAccess.get_file_as_string(steps_path)
		var parsed: Variant = JSON.parse_string(text)
		if typeof(parsed) == TYPE_DICTIONARY and parsed.has("steps"):
			steps = parsed["steps"]
	var settle := int(_args.get("settle", "300"))
	if settle > 0:
		await get_tree().create_timer(settle / 1000.0).timeout
	for step in steps:
		if typeof(step) != TYPE_DICTIONARY:
			continue
		var ok := await _step(step)
		if not ok:
			get_tree().quit(1)
			return
	await _frames(3)
	print("SHOT: done steps=" + str(steps.size()))
	get_tree().quit(0)


func _frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame


func _step(step: Dictionary) -> bool:
	match str(step.get("op", "")):
		"wait":
			await _frames(int(step.get("frames", 1)))
		"interact":
			if str(step.get("kind", "")) == "open":
				var ui: Variant = _resolve("host.ui")
				if ui == null:
					push_error("shot driver: no board to open")
					return false
				ui.call("show_" + str(step.get("mode", "manifest")))
				await _frames(2)
		"assert":
			var target := str(step.get("target", ""))
			var actual: Variant = _resolve(target)
			if str(actual) != str(step.get("equals", "")):
				push_error(
					"shot driver: assert failed: " + target + " is "
					+ str(actual) + ", expected " + str(step.get("equals", ""))
				)
				return false
			print("SHOT: assert ok " + target + " = " + str(actual))
		"shot":
			await _frames(2)
			await RenderingServer.frame_post_draw
			var img := get_viewport().get_texture().get_image()
			var out := str(_args.get("out", ""))
			if out != "":
				DirAccess.make_dir_recursive_absolute(out.get_base_dir())
				img.save_png(out)
				var shot_name := str(step.get("name", "shot"))
				var sibling := out.get_base_dir().path_join(shot_name + ".png")
				if sibling != out:
					img.save_png(sibling)
				print("SHOT: shot name=" + shot_name + " size=" + str(FileAccess.get_file_as_bytes(out).size()))
		"mark":
			print("SHOT: mark name=" + str(step.get("name", "")) + " frame=" + str(Engine.get_process_frames()))
	return true


func _resolve(target: String) -> Variant:
	var parts := target.split(".")
	if parts.is_empty() or parts[0] != "host":
		return null
	var node: Variant = get_tree().current_scene
	for i in range(1, parts.size()):
		if node == null:
			return null
		var part := parts[i]
		if node is Node and node.has_node(part):
			node = node.get_node(part)
		elif node is Object:
			node = node.get(part)
		else:
			return null
	return node
