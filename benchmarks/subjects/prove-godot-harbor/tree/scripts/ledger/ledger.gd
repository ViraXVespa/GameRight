class_name HarbourLedger
extends RefCounted
## The harbour ledger: one account per ship, charges post to it,
## payments draw it down. Pure logic — no nodes — so headless
## checks can drive it.

var _balances: Dictionary = {}


func open_account(ship: String, opening: int) -> void:
	_balances[ship] = opening


func charge(ship: String, amount: int) -> int:
	## Post a charge (a berthing fee, a crane hour) and return the
	## balance it leaves.
	_balances[ship] = int(_balances.get(ship, 0)) + amount
	return int(_balances[ship])


func pay(ship: String, amount: int) -> bool:
	## True when the payment was made. A payment larger than the
	## balance is refused whole — the ledger never runs an account
	## negative.
	var bal := int(_balances.get(ship, 0))
	if amount > bal:
		return false
	_balances[ship] = bal - amount
	return true


func balance(ship: String) -> int:
	return int(_balances.get(ship, 0))
