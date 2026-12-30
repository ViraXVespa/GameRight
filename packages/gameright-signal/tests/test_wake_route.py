"""GR #2687: the /wake route's form — the serve holds
the page's push channel as a server-sent-events feed:
the standing generation is handed at the channel's
stand, a publish lands as a wake frame naming its
generation, a silent channel stands on its heartbeat,
and a serve standing no hub refuses by name. The
domain standing behind the handler here is a stub —
the route's contract is the channel's, and the layer
behind it is the domainserve families' own ground."""
from __future__ import annotations

import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer

from domainservekit import _free_port
from gameright.signal.publish.domain_handler_reads import (
    DomainHandlerReads)
from gameright.signal.publish.domain_serve_handler import (
    DomainHandler)
from gameright.signal.publish.receipts import (
    ReceiptLatch, ViewerWindow)
from gameright.signal.publish.wake_hub import WakeHub


class _StubDomain:
    def __init__(self, hub):
        self.wake_hub = hub


class _StubServe:
    def __init__(self, domain):
        self.domain = domain
        self.owner_gate = None
        self.viewers = ViewerWindow()
        self.refusals = ReceiptLatch()
        self.privacy_marks = None
        self.view_scope = None

    def current_marks(self):
        from gameright.signal import privacy

        return privacy.EMPTY_MARKS


def _stand(hub):
    handler = type("WakeHandler", (DomainHandler,),
                   {"_serve": _StubServe(_StubDomain(hub))})
    httpd = ThreadingHTTPServer(("127.0.0.1", _free_port()), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd


def _read_frame(response):
    """Read one SSE frame (a blank-line-delimited block)
    off the channel's stream."""
    lines = []
    while True:
        line = response.fp.readline()
        if not line:
            raise AssertionError("the channel closed mid-frame")
        if line in (b"\n", b"\r\n"):
            return b"".join(lines).decode("utf-8")
        lines.append(line)


class WakeRouteTests(unittest.TestCase):
    def test_the_channel_hands_the_standing_generation_then_wakes(self):
        hub = WakeHub()
        hub.publish(12)
        httpd = _stand(hub)
        try:
            conn = http.client.HTTPConnection(
                "127.0.0.1", httpd.server_address[1], timeout=10)
            conn.request("GET", "/wake")
            response = conn.getresponse()
            self.assertEqual(response.status, 200)
            self.assertEqual(
                response.getheader("Content-Type"),
                "text/event-stream")
            # The retry counsel, then the standing wake.
            self.assertEqual(_read_frame(response), "retry: 3000\n")
            frame = _read_frame(response)
            self.assertIn("event: wake", frame)
            data = json.loads(
                frame.split("data: ", 1)[1].strip())
            self.assertEqual(data, {"generation": 12})
            # A publish lands as the next wake frame.
            hub.publish(13)
            frame = _read_frame(response)
            self.assertIn("event: wake", frame)
            data = json.loads(
                frame.split("data: ", 1)[1].strip())
            self.assertEqual(data, {"generation": 13})
            conn.close()
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_a_silent_channel_stands_on_its_heartbeat(self):
        hub = WakeHub()
        httpd = _stand(hub)
        standing = DomainHandlerReads._WAKE_HEARTBEAT_SECONDS
        DomainHandlerReads._WAKE_HEARTBEAT_SECONDS = 0.2
        try:
            conn = http.client.HTTPConnection(
                "127.0.0.1", httpd.server_address[1], timeout=10)
            conn.request("GET", "/wake")
            response = conn.getresponse()
            self.assertEqual(response.status, 200)
            self.assertEqual(_read_frame(response), "retry: 3000\n")
            self.assertEqual(_read_frame(response), ": heartbeat\n")
            conn.close()
        finally:
            DomainHandlerReads._WAKE_HEARTBEAT_SECONDS = standing
            httpd.shutdown()
            httpd.server_close()

    def test_a_disconnect_drops_the_subscriber(self):
        hub = WakeHub()
        httpd = _stand(hub)
        try:
            conn = http.client.HTTPConnection(
                "127.0.0.1", httpd.server_address[1], timeout=10)
            conn.request("GET", "/wake")
            response = conn.getresponse()
            self.assertEqual(_read_frame(response), "retry: 3000\n")
            self.assertEqual(hub.subscriber_count, 1)
            response.close()
            conn.close()
            # The drop lands at the next publish or
            # heartbeat write against the closed channel;
            # publish until the hub stands empty.
            for _ in range(200):
                hub.publish(99)
                if hub.subscriber_count == 0:
                    break
                threading.Event().wait(0.05)
            self.assertEqual(hub.subscriber_count, 0)
        finally:
            httpd.shutdown()
            httpd.server_close()


if __name__ == "__main__":
    unittest.main()
