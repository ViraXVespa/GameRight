class_name HarbourSim
extends RefCounted
## The harbour itself: which ships hold which berths, and the storm
## watch. Pure logic — no nodes — so headless checks can drive it.

const BERTH_COUNT := 3

var _berthed: Array[String] = []
var storm_active := false


func berth_ship(ship: String) -> int:
	## The berth index the ship now holds, or -1 when the harbour is
	## full. Berthing a ship that already holds a berth returns the
	## berth it holds.
	if _berthed.has(ship):
		return _berthed.find(ship)
	if _berthed.size() >= BERTH_COUNT:
		return -1
	_berthed.append(ship)
	return _berthed.size() - 1


func release_berth(ship: String) -> bool:
	## True when the ship held a berth and has left it.
	var i := _berthed.find(ship)
	if i < 0:
		return false
	_berthed.remove_at(i)
	return true


func berthed_count() -> int:
	return _berthed.size()


func raise_storm() -> void:
	storm_active = true


func clear_storm() -> void:
	storm_active = false
