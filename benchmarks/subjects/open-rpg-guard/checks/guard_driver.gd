## Behavioural check for the Guard benchmark job (see ../job.md).
##
## Instantiates the game's test combat arena, finds the player battler Baloo, and drives
## his actions through Battler.act() / Battler.take_hit() — the same seams the real Combat
## flow uses — asserting the Guard contract:
##   * Baloo has a "Guard" action: self-targeted, with a real description, costing the
##     custody-supplied energy.
##   * An unguarded hit removes the custody-supplied control amount (control).
##   * After Guard is used, hits remove the custody-supplied halved amounts
##     (halved, rounded down), and Guard deducts the custody-supplied energy.
##   * Once Baloo takes his next action, Guard has ended: a hit removes the full
##     custody-supplied amount again.
##   * Guard never reduces healing: a healing hit restores its full amount.
##
## The expected values are scorer-side custody (GameRight #483, owner's ruling
## 2026-12-13): they are not in this repo. check.sh copies the scorer's custody
## file beside this driver as expected_values.txt for the check run, and every
## numeric expectation below is read from it. If the file or a key is missing,
## the check fails plainly — there are no default expected values in the tree.
##
## Prints one "GUARD_CHECK PASS/FAIL: <label>" line per assertion and quits with exit
## code 0 when every assertion passed, 1 otherwise. This file is check tooling: the
## runner copies it into the subject tree under benchmark_check/ for the check run and
## removes it afterwards. It is never part of the game.
extends Node

## The test combat arena, in the pristine layout. check.sh rewrites this
## constant in its copied driver when a full-tier tree relocated the arena.
const ARENA_PATH := "res://overworld/maps/town/battles/test_combat_arena.tscn"

## The custody file check.sh copies beside this driver for the check run.
const EXPECTED_PATH := "res://benchmark_check/expected_values.txt"

## The custody keys this driver requires (values live in the custody file).
const EXPECTED_KEYS: Array[String] = [
	"energy_cost",
	"min_description_length",
	"hit_damage",
	"expected_removal_unguarded",
	"hit_damage_odd",
	"expected_removal_guarded",
	"expected_removal_guarded_odd",
	"expected_removal_after_next_action",
	"heal_hit_damage",
	"expected_heal_restored",
]

var _failures: Array[String] = []
var _expected: Dictionary = {}


func _ready() -> void:
	_run.call_deferred()


func _assert(condition: bool, label: String) -> void:
	if condition:
		print("GUARD_CHECK PASS: ", label)
	else:
		_failures.append(label)
		print("GUARD_CHECK FAIL: ", label)


func _e(key: String) -> int:
	return _expected[key]


func _load_expected() -> bool:
	if not FileAccess.file_exists(EXPECTED_PATH):
		_assert(false, "expected values supplied (missing %s)" % EXPECTED_PATH)
		return false
	var file := FileAccess.open(EXPECTED_PATH, FileAccess.READ)
	if file == null:
		_assert(false, "expected values supplied (unreadable %s)" % EXPECTED_PATH)
		return false
	var parsed: Dictionary = {}
	for line in file.get_as_text().split("\n"):
		var stripped := line.strip_edges()
		if stripped.is_empty() or stripped.begins_with("#"):
			continue
		var eq := stripped.find("=")
		if eq < 0:
			continue
		parsed[stripped.substr(0, eq).strip_edges()] = stripped.substr(eq + 1).strip_edges()
	var ok := true
	for key in EXPECTED_KEYS:
		if not parsed.has(key):
			_assert(false, "expected values supplied (missing key %s)" % key)
			ok = false
		elif not (parsed[key] as String).is_valid_int():
			_assert(false, "expected values supplied (key %s is not an integer)" % key)
			ok = false
		else:
			_expected[key] = int(parsed[key])
	return ok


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
	if not _load_expected():
		_finish()
		return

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
	_assert(
		guard_action.energy_cost == _e("energy_cost"),
		"Guard costs exactly %d energy" % _e("energy_cost")
	)
	_assert(
		guard_action.description.strip_edges().length() >= _e("min_description_length"),
		"Guard has a real description"
	)

	baloo.stats.health = baloo.stats.max_health
	baloo.stats.energy = baloo.stats.max_energy
	_assert(guard_action.can_execute(), "Guard can execute at full energy")

	# Control: an unguarded hit deals full damage.
	var expected_health := baloo.stats.max_health - _e("expected_removal_unguarded")
	baloo.take_hit(BattlerHit.new(_e("hit_damage"), 100.0))
	_assert(
		baloo.stats.health == expected_health,
		"unguarded %d-damage hit removes exactly %d health"
			% [_e("hit_damage"), _e("expected_removal_unguarded")]
	)

	# Guard, then hits are halved (rounded down).
	baloo.stats.health = baloo.stats.max_health
	expected_health = baloo.stats.max_health
	await _act(baloo, guard_action, [baloo])
	_assert(
		baloo.stats.energy == baloo.stats.max_energy - _e("energy_cost"),
		"using Guard deducted exactly %d energy" % _e("energy_cost")
	)
	expected_health -= _e("expected_removal_guarded")
	baloo.take_hit(BattlerHit.new(_e("hit_damage"), 100.0))
	_assert(
		baloo.stats.health == expected_health,
		"guarded %d-damage hit removes exactly %d health"
			% [_e("hit_damage"), _e("expected_removal_guarded")]
	)
	expected_health -= _e("expected_removal_guarded_odd")
	baloo.take_hit(BattlerHit.new(_e("hit_damage_odd"), 100.0))
	_assert(
		baloo.stats.health == expected_health,
		"guarded %d-damage hit removes exactly %d health (rounded down)"
			% [_e("hit_damage_odd"), _e("expected_removal_guarded_odd")]
	)

	# Guard ends when Baloo takes his next action.
	var punch := _find_action(baloo, "Punch")
	_assert(punch != null, "Baloo still has his Punch action")
	if punch != null:
		await _act(baloo, punch, [enemy])
		expected_health -= _e("expected_removal_after_next_action")
		baloo.take_hit(BattlerHit.new(_e("hit_damage"), 100.0))
		_assert(
			baloo.stats.health == expected_health,
			"after Baloo acts again, a %d-damage hit removes the full %d"
				% [_e("hit_damage"), _e("expected_removal_after_next_action")]
		)

	# Guard never reduces healing.
	await _act(baloo, guard_action, [baloo])
	var health_before_heal := baloo.stats.health
	baloo.take_hit(BattlerHit.new(_e("heal_hit_damage"), 100.0))
	_assert(
		baloo.stats.health == health_before_heal + _e("expected_heal_restored"),
		"while guarding, a %d healing hit restores the full %d"
			% [_e("heal_hit_damage"), _e("expected_heal_restored")]
	)

	_finish()


func _finish() -> void:
	if _failures.is_empty():
		print("GUARD_CHECK RESULT: PASS")
	else:
		print("GUARD_CHECK RESULT: FAIL (%d assertion(s) failed)" % _failures.size())
	get_tree().quit(0 if _failures.is_empty() else 1)
