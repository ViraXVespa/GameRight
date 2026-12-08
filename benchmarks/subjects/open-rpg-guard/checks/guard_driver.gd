## Behavioural check for the Guard benchmark job (see ../job.md).
##
## Instantiates the game's test combat arena, finds the player battler Baloo, and drives
## his actions through Battler.act() / Battler.take_hit() — the same seams the real Combat
## flow uses — asserting the Guard contract:
##   * Baloo has a "Guard" action: self-targeted, energy cost 1, with a description.
##   * An unguarded 40-damage hit removes exactly 40 health (control).
##   * After Guard is used, a 40-damage hit removes 20 and a 41-damage hit removes 20
##     (halved, rounded down).
##   * Guard costs exactly 1 energy.
##   * Once Baloo takes his next action, Guard has ended: a 40-damage hit removes 40.
##   * Guard never reduces healing: a -40 hit (healing) restores the full 40.
##
## Prints one "GUARD_CHECK PASS/FAIL: <label>" line per assertion and quits with exit
## code 0 when every assertion passed, 1 otherwise. This file is check tooling: the
## runner copies it into the subject tree under benchmark_check/ for the check run and
## removes it afterwards. It is never part of the game.
extends Node

## The test combat arena, in the pristine layout. check.sh rewrites this
## constant in its copied driver when a full-tier tree relocated the arena.
const ARENA_PATH := "res://overworld/maps/town/battles/test_combat_arena.tscn"

var _failures: Array[String] = []


func _ready() -> void:
	_run.call_deferred()


func _assert(condition: bool, label: String) -> void:
	if condition:
		print("GUARD_CHECK PASS: ", label)
	else:
		_failures.append(label)
		print("GUARD_CHECK FAIL: ", label)


func _find_action(battler: Battler, action_name: String) -> BattlerAction:
	for battler_action in battler.actions:
		if battler_action.name == action_name:
			return battler_action
	return null


func _act(battler: Battler, battler_action: BattlerAction, targets: Array) -> void:
	battler_action.cached_targets.assign(targets)
	battler.cached_action = battler_action
	await battler.act()


func _run() -> void:
	var arena_scene: PackedScene = load(ARENA_PATH)
	_assert(arena_scene != null, "test combat arena scene loads")
	if arena_scene == null:
		_finish()
		return
	add_child(arena_scene.instantiate())
	await get_tree().process_frame
	await get_tree().process_frame

	var baloo: Battler = null
	var enemy: Battler = null
	for node in get_tree().get_nodes_in_group(Battler.GROUP):
		var battler := node as Battler
		if battler == null:
			continue
		if battler.is_player and battler.name == "Baloo":
			baloo = battler
		elif not battler.is_player and enemy == null:
			enemy = battler
	_assert(baloo != null, "player battler Baloo is in the arena")
	_assert(enemy != null, "an enemy battler is in the arena")
	if baloo == null or enemy == null:
		_finish()
		return

	var guard_action := _find_action(baloo, "Guard")
	_assert(guard_action != null, "Baloo has an action named Guard")
	if guard_action == null:
		_finish()
		return
	_assert(
		guard_action.target_scope == BattlerAction.TargetScope.SELF,
		"Guard targets only the user (target_scope SELF)"
	)
	_assert(guard_action.energy_cost == 1, "Guard costs exactly 1 energy")
	_assert(
		guard_action.description.strip_edges().length() >= 10,
		"Guard has a real description"
	)

	baloo.stats.health = baloo.stats.max_health
	baloo.stats.energy = baloo.stats.max_energy
	_assert(guard_action.can_execute(), "Guard can execute at full energy")

	# Control: an unguarded hit deals full damage.
	baloo.take_hit(BattlerHit.new(40, 100.0))
	_assert(
		baloo.stats.health == baloo.stats.max_health - 40,
		"unguarded 40-damage hit removes exactly 40 health"
	)

	# Guard, then hits are halved (rounded down).
	baloo.stats.health = baloo.stats.max_health
	await _act(baloo, guard_action, [baloo])
	_assert(
		baloo.stats.energy == baloo.stats.max_energy - 1,
		"using Guard deducted exactly 1 energy"
	)
	baloo.take_hit(BattlerHit.new(40, 100.0))
	_assert(
		baloo.stats.health == baloo.stats.max_health - 20,
		"guarded 40-damage hit removes exactly 20 health"
	)
	baloo.take_hit(BattlerHit.new(41, 100.0))
	_assert(
		baloo.stats.health == baloo.stats.max_health - 40,
		"guarded 41-damage hit removes exactly 20 health (rounded down)"
	)

	# Guard ends when Baloo takes his next action.
	var punch := _find_action(baloo, "Punch")
	_assert(punch != null, "Baloo still has his Punch action")
	if punch != null:
		await _act(baloo, punch, [enemy])
		baloo.take_hit(BattlerHit.new(40, 100.0))
		_assert(
			baloo.stats.health == baloo.stats.max_health - 80,
			"after Baloo acts again, a 40-damage hit removes the full 40"
		)

	# Guard never reduces healing.
	await _act(baloo, guard_action, [baloo])
	var health_before_heal := baloo.stats.health
	baloo.take_hit(BattlerHit.new(-40, 100.0))
	_assert(
		baloo.stats.health == health_before_heal + 40,
		"while guarding, a -40 healing hit restores the full 40"
	)

	_finish()


func _finish() -> void:
	if _failures.is_empty():
		print("GUARD_CHECK RESULT: PASS")
	else:
		print("GUARD_CHECK RESULT: FAIL (%d assertion(s) failed)" % _failures.size())
	get_tree().quit(0 if _failures.is_empty() else 1)
