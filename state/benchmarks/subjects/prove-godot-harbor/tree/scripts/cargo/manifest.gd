class_name CargoManifest
extends RefCounted
## The cargo manifest: crates booked against the harbour's hold
## capacity. Pure logic — no nodes — so headless checks can drive it.

const CAPACITY_KG := 1200

var _crates: Array[int] = []


func add_crate(weight_kg: int) -> bool:
	## True when the crate is booked. A crate is refused when it is
	## not a real weight, or when booking it would put the manifest
	## over capacity.
	if weight_kg <= 0:
		return false
	if total_weight() + weight_kg > CAPACITY_KG:
		return false
	_crates.append(weight_kg)
	return true


func total_weight() -> int:
	var t := 0
	for w in _crates:
		t += w
	return t


func crate_count() -> int:
	return _crates.size()
