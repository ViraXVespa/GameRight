"""A tiny vault: named accounts holding integer cent balances."""


class VaultError(Exception):
    """The vault's refusal base."""


class UnknownAccount(VaultError):
    """A posting named an account the vault does not hold."""


class InvalidAmount(VaultError):
    """A posting's amount was not a positive integer of cents."""


class Vault:
    def __init__(self):
        self._balances = {}

    def open(self, name):
        if name in self._balances:
            raise VaultError(f"account {name!r} already stands")
        self._balances[name] = 0

    def balance(self, name):
        if name not in self._balances:
            raise UnknownAccount(f"no account named {name!r}")
        return self._balances[name]

    def post(self, name, amount):
        if name not in self._balances:
            raise UnknownAccount(f"no account named {name!r}")
        if not isinstance(amount, int) or isinstance(amount, bool) or amount == 0:
            raise InvalidAmount(f"amount {amount!r} is not a nonzero integer of cents")
        self._balances[name] += amount

    def post_batch(self, entries):
        """Post a batch of (name, amount) entries in order."""
        for name, amount in entries:
            self.post(name, amount)
