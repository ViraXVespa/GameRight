"""A tiny ledger: one account, integer cent postings."""


class LedgerError(Exception):
    """The ledger's refusal base."""


class InvalidAmount(LedgerError):
    """A posting's amount was not a nonzero integer of cents."""


class Account:
    def __init__(self, name):
        self.name = name
        self._balance = 0

    def balance(self):
        return self._balance

    def post(self, amount):
        if not isinstance(amount, int) or isinstance(amount, bool) or amount == 0:
            raise InvalidAmount(f"amount {amount!r} is not a nonzero integer of cents")
        self._balance += amount
