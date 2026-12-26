extends Control
## The harbour board: one board, four modes. Which mode the board
## shows is the game's UI state; the shot flows assert on it.

var mode := "manifest"


func show_manifest() -> void:
	mode = "manifest"
	_refresh()


func show_ledger() -> void:
	mode = "ledger"
	_refresh()


func show_tide() -> void:
	mode = "tide"
	_refresh()


func show_storm() -> void:
	mode = "storm"
	_refresh()


func _refresh() -> void:
	var label := get_node_or_null("ModeLabel") as Label
	if label:
		label.text = "Harbour board: " + mode
