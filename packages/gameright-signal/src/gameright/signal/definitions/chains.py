from __future__ import annotations
from gameright.core.registry import Arg, Registry, stand_down, value
from .standup import _cmd


def _register_8(registry: Registry) -> None:
    registry.register(_cmd(
        "chain",
        "The chain record (issue #2575): a chain stood in the domain layer as an authored record — its legs, their order, their joints — with its state derived from the records the legs themselves produce, so a successor surface takes the chain up whole from the store instead of re-composing it from a card's comments and a chat. stand is the composing act: a stated composition (--file, the JSON form the composer writes: the chain's name, its authoring desk, its done condition in the composer's words, the record it stands from, its legs with their refs — each an issue or pull request the layer carries — and its joints with their kinds: sequence | succession | run-out | absorption | waits-on | feeds | proof, and what each carries) stood idempotently: a chain standing in the stated form is left untouched, a moved form is updated in place with the history twin carrying the prior version, a leg or joint the statement no longer carries is removed and named in the act's lines, and a ref naming a repository that does not stand in the layer refuses the act whole, naming it. The act returns the derivation's read-back. read composes one chain whole from the store (--name: its frame, its legs in stated order with their derived states — landed when every ref stands terminal, in-course when some stand terminal or an open ref stands claimed, unstarted otherwise — its joints, and the chain's state with its current leg), or every standing chain's summary where no name stands. No state is written by either act: a chain's state is a read, never a record a composer keeps. The DSN is never printed.",
        "chain_cmd",
        args=(
            Arg("action", kind="positional", default="read", help="The act: stand | read (default read)."),
            Arg("file", help="The stated composition's file (stand): the JSON form the composer writes."),
            Arg("name", help="The chain's stated name (read: one chain whole; without one, every standing chain's summary)."),
            Arg("dsn", help="The Postgres DSN of the domain layer; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access=lambda a: value(a, "action") == "stand", posture=stand_down(
        "The signal chain surface", "its chain record writes", specimens=({"action": "read"}, {"action": "stand"})),
    ))


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_8
