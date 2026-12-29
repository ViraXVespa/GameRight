"""The chain record (GR #2575): a chain stood in the
domain store as an authored record — its legs, their
order, their joints — with its state derived in the
read layer from the records the legs themselves
produce.

The design of record stands in
design/signal-chain-record.md. The package carries
the form's two halves: :mod:`.record`, the composing
act that stands a stated composition idempotently
and returns the derivation's read-back, and
:mod:`.read`, the whole-chain composition a surface
takes up from the store. No state stands in this
package's writes: what a chain has come to is the
read layer's derivation (``standing_chains``), read
here and nowhere authored.
"""
from __future__ import annotations

from .record import stand_chain
from .vocabulary import (
    JOINT_KINDS,
    ChainComposition,
    ChainJoint,
    ChainLeg,
    ChainRecordError,
    composition_from,
)
from .read import read_chain, read_summaries

__all__ = [
    "JOINT_KINDS",
    "ChainComposition",
    "ChainJoint",
    "ChainLeg",
    "ChainRecordError",
    "composition_from",
    "read_chain",
    "read_summaries",
    "stand_chain",
]
