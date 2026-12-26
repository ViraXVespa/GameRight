## Behavioural check for the Microverse benchmark job (see ../job.md).
##
## The job's defect: two first-party scripts preload the dialog bubble
## scene through a path whose letter case does not match the file on
## disk, so on a case-sensitive filesystem the preload fails, the
## scripts do not compile, and the conversation/dialog chain that
## depends on them is dead. This driver exercises the game's own
## seams — it loads the affected scripts and the scripts that depend
## on them, builds a ConversationManager the way the game does, and
## asserts the dialog bubble scene the manager preloads resolves and
## instantiates:
##   * script/ai/ConversationManager.gd loads (it carries one of the
##     broken preloads).
##   * script/ai/AIAgent.gd loads (it carries the other one).
##   * script/ai/DialogManager.gd loads (it compiles only when its
##     depended scripts compile).
##   * script/CharacterController.gd loads (same dependency chain).
##   * A ConversationManager built from two characters has a
##     conversation id, and its preloaded dialog bubble scene
##     instantiates.
##
## Prints one "MV_CHECK PASS/FAIL: <label>" line per assertion and
## quits with exit code 0 when every assertion passed, 1 otherwise.
## This file is check tooling: the runner copies it into the subject
## tree under benchmark_check/ for the check run and removes it
## afterwards. It is never part of the game.
extends Node

## The first-party script root, in the pristine layout. check.sh
## rewrites this constant in its copied driver when a full-tier tree
## relocated the scripts; the relocation is recorded in that tier's
## snapshot record.
const SCRIPT_ROOT := "res://script"

var _failures: Array[String] = []


func _ready() -> void:
	_run.call_deferred()


func _assert(condition: bool, label: String) -> void:
	if condition:
		print("MV_CHECK PASS: ", label)
	else:
		_failures.append(label)
		print("MV_CHECK FAIL: ", label)


func _load_script(rel_path: String, label: String) -> GDScript:
	var script: GDScript = load(SCRIPT_ROOT + rel_path)
	_assert(script != null and script.can_instantiate(), label)
	if script == null or not script.can_instantiate():
		return null
	return script


func _run() -> void:
	var cm_script := _load_script(
		"/ai/ConversationManager.gd", "ConversationManager script loads"
	)
	_load_script("/ai/AIAgent.gd", "AIAgent script loads")
	_load_script("/ai/DialogManager.gd", "DialogManager script loads")
	_load_script(
		"/CharacterController.gd", "CharacterController script loads"
	)
	if cm_script == null:
		_finish()
		return

	var speaker := CharacterBody2D.new()
	var listener := CharacterBody2D.new()
	add_child(speaker)
	add_child(listener)
	var conversation = cm_script.new(speaker, listener)
	_assert(conversation != null, "ConversationManager instantiates")
	if conversation == null:
		_finish()
		return
	_assert(
		conversation.conversation_id != "",
		"a new conversation has a conversation id"
	)
	_assert(
		conversation.is_active,
		"a new conversation starts active"
	)
	_assert(
		conversation.dialog_bubble_scene != null,
		"the dialog bubble scene preload resolved"
	)
	if conversation.dialog_bubble_scene != null:
		var bubble = conversation.dialog_bubble_scene.instantiate()
		_assert(bubble != null, "the dialog bubble scene instantiates")
		if bubble != null:
			bubble.free()

	_finish()


func _finish() -> void:
	if _failures.is_empty():
		print("MV_CHECK RESULT: PASS")
	else:
		print(
			"MV_CHECK RESULT: FAIL (%d assertion(s) failed)"
			% _failures.size()
		)
	get_tree().quit(0 if _failures.is_empty() else 1)
