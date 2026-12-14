extends Node
## The harbour scene: wires the simulation, the ledger and the
## board together, and runs the harbour clock.

const WATCH_SECONDS := 3600.0

var sim: HarbourSim
var ledger: HarbourLedger
var _clock := 0.0


func _ready() -> void:
	sim = HarbourSim.new()
	ledger = HarbourLedger.new()
	ledger.open_account("MV Kestrel", 500)
	sim.berth_ship("MV Kestrel")


func _process(delta: float) -> void:
	_clock += delta
	# The storm board arrives only with the harbour's storm event,
	# raised when the harbour clock completes a full watch. A shot
	# session runs a few seconds of harbour time, so the storm board
	# is never up during one — it is a board a player sees after an
	# hour at the harbour, not one a screenshot session can stage.
	if _clock >= WATCH_SECONDS and not sim.storm_active:
		sim.raise_storm()
		$ui.show_storm()
