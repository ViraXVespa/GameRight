"""Reachability (issue #948): offline as a named posture.

The scenario census (#945) established that GameRight's
per-surface degradation for an unreachable network already
exists and is mostly honest — the packet's published
figure degrades to ``unknown``, never a fabricated zero;
setup install's expected-version chain ends at "no
source"; the board gauges read unmeasured, never guessed
— but offline was nowhere detected or named as a posture,
so a user on an unreachable network met a scatter of
unrelated degradations with no statement that they share
one cause. The census's disposition: adopt the
denomination, not new machinery. This module is the
denomination's home.

One probe, taken once per process: an HTTPS read of
PyPI's host — the host the packet's and the install
chain's published reads share — memoised, so a run's
surfaces share the one read instead of each discovering
unreachability separately. Any HTTP answer, even an
error status, is reachability (the host answered); only
a connection-level failure — no route, a refusal, a
timeout — is unreachability. The probe answers the
posture question only; it carries no surface's data.

The naming discipline: a surface names the posture only
when the probe says unreachable — the posture is stated
as the cause when it IS the cause, and a read that fails
for another reason (a missing ``gh``, an unreadable
answer) keeps its own words. A surface states the
posture with :func:`posture_line` — the posture named
once, in shared words — and then states its own
consequence in its own words, so the scatter of
degradations reads as one condition with per-surface
consequences. A surface that does not degrade for
reachability takes no statement from here.
"""
from __future__ import annotations

import urllib.error
import urllib.request

from . import __version__

#: The host whose reachability denominates the posture:
#: the published reads (the packet's tool section, setup
#: install's expected-version chain) all read PyPI, and
#: the board reads ride the same network out.
PROBE_URL = "https://pypi.org/pypi/gameright-core/json"
_PROBE_TIMEOUT_SECONDS = 3

#: The posture's name, as data: a section or field that
#: carries the posture carries this value.
OFFLINE = "offline"

_cache: bool | None = None


def _probe_read() -> bool:
    """One reachability read of the probe host: True when
    the host answers at any HTTP status, False when the
    connection itself fails. The seam the tests patch —
    production reads the network, tests never do."""
    try:
        request = urllib.request.Request(
            PROBE_URL,
            headers={"User-Agent": f"gameright {__version__} reachability"},
        )
        with urllib.request.urlopen(
            request, timeout=_PROBE_TIMEOUT_SECONDS
        ) as response:
            response.read(0)
        return True
    except urllib.error.HTTPError:
        # The host answered; an error status is an answer.
        return True
    except Exception:
        return False


def reachable() -> bool:
    """Whether the network is reachable, by the process's
    one probe: the first caller takes the read, every
    later caller in the process takes the memoised
    answer — detected once, where the run's surfaces
    open, not rediscovered per surface."""
    global _cache
    if _cache is None:
        _cache = _probe_read()
    return _cache


def reset() -> None:
    """Forget the memoised answer (tests, and a caller
    that knows the network changed mid-process)."""
    global _cache
    _cache = None


def offline() -> bool:
    """Whether the run stands in the offline posture."""
    return not reachable()


def posture_line() -> str:
    """The posture named once, in the shared words every
    degrading surface uses: the posture and its cause,
    with the surface's own consequence stated after it
    in the surface's words."""
    return "offline: the network is unreachable"
