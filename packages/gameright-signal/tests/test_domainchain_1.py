from __future__ import annotations
from domainchainkit import *  # noqa: F401,F403
import unittest
from gameright.signal import (  # noqa: E402
    domainassign,
    domainconsume,
    domainread,
    domainschema,
    domainshadow,
)


class DomainChainShapeTests(unittest.TestCase):
    """The experiment's naming, no server: the chain
    reading stands as the machinery's second named
    experiment, and the consumer's standing experiment
    remains the standing draw — the chain reading
    stands as no live experiment on this build."""

    def test_the_chain_experiment_is_named(self):
        self.assertEqual(
            domainshadow.EXPERIMENT_CHAIN_READING, "chain-reading")

    def test_the_consumer_stands_no_chain_experiment(self):
        self.assertEqual(
            domainconsume.RefillConsumer.SHADOW_EXPERIMENT,
            domainshadow.EXPERIMENT_STANDING_DRAW)
