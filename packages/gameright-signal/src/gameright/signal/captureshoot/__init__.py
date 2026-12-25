"""The capture engine behind ``gameright signal
capture-review``: headless Chromium driven through
Playwright over the signaling page — the published page
by URL, or a local tree's ``site/`` served on an
ephemeral loopback port.

The command fetches the page and its feed itself and
hands both to the browser, which drives states, not
networks: a sandboxed browser's own egress is not the
page's property, and a run must not stand or fall on
it. The page's code path is untouched — it asks its
own URL for its document and its journal URL for its
feed, and the engine's routes answer both from the
copies fetched at the run's start, so a set is one
moment across its views. The page's staged feed forms
— a limit, a before_seq backfill, a from_seq delta —
are sliced from that same captured feed. A state URL
is not the feed, so the page falls through to the
staged life. The engine waits on the
page's own standing signals, never on network idle:
the feed never idles, and a settle budget spent
waiting for it is the step that timed out in the
audit harness's record. Playwright is imported
lazily here; its absence is a refusal in the caller.
"""
from __future__ import annotations
from .feed import (
    INSTALL,  # noqa: F401
    ShootError,  # noqa: F401
    answer_captured_feed,  # noqa: F401
    feed_request,  # noqa: F401
    playwright_ready,  # noqa: F401
    slice_captured_feed,  # noqa: F401
)
from .shoot import shoot  # noqa: F401
