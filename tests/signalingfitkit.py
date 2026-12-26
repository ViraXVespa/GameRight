"""Shared setup for the signaling fit suite (split from tests/test_signaling_fit.py, issue #1942)."""
from signalingfitfeeds_a import *  # noqa: F401,F403
import unittest
from signalingfitkit_a import *  # noqa: F401,F403
from signalingfitkit_b import *  # noqa: F401,F403
from signalingfitkit_c import *  # noqa: F401,F403
from signalingfitkit_d import *  # noqa: F401,F403
from signalingfitkit_e import *  # noqa: F401,F403
from signalingfitkit_f import *  # noqa: F401,F403


@unittest.skipUnless(sync_playwright is not None,
                     "playwright is not installed on this machine — "
                     "the fit assertion runs wherever a browser stands")


class SignalingFitFixture(SignalingFitKitA, SignalingFitKitB, SignalingFitKitC, SignalingFitKitD, SignalingFitKitE, SignalingFitKitF, unittest.TestCase):
    """The fit suite's shared browser setup and helpers."""
