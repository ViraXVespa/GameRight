from __future__ import annotations

import http.server
import json
import threading
import unittest

from gameright.signal.publish.domain_serve_handler import (
    _CARRIAGE_ATTEMPTS,
    _CarriageDown,
    post_delivery,
    publish_event,
)


class _Carriage:
    """A specimen serve at the carriage's far end: it
    answers in its standing form, eats answers on
    demand (closing the connection without a
    response, the Funnel's failure shape), and
    remembers every request it saw."""

    def __init__(self, *, eat: int = 0, status: int = 202,
                 body: dict | None = None):
        self.eat = eat
        self.status = status
        self.body = body if body is not None else {
            "writes": ["worker.opened"], "unmapped": []}
        self.requests: list[dict] = []
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                payload = self.rfile.read(length) if length else b""
                outer.requests.append({
                    "path": self.path,
                    "headers": dict(self.headers.items()),
                    "body": payload,
                })
                if outer.eat > 0:
                    outer.eat -= 1
                    # The eaten answer: the connection
                    # is torn down with no response at
                    # all — shut down hard, since the
                    # handler's buffered readers would
                    # otherwise hold the file descriptor
                    # half-alive past the polite close.
                    import socket as _socket
                    try:
                        self.connection.shutdown(_socket.SHUT_RDWR)
                    except OSError:
                        pass
                    self.connection.close()
                    self.close_connection = True
                    return
                data = json.dumps(outer.body).encode("utf-8")
                self.send_response(outer.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(
            target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def base(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class PublishEventCarriageTests(unittest.TestCase):
    """GR #3095: the publication client's carriage —
    no close rides the request, an eaten answer
    re-fires within the carriage attempts, a serve
    refusal is final and carries the serve's words,
    and an exhausted carriage refuses naming the
    uncertainty."""

    def setUp(self):
        self.carriage = None

    def tearDown(self):
        if self.carriage is not None:
            self.carriage.close()

    def stand(self, **kwargs) -> _Carriage:
        self.carriage = _Carriage(**kwargs)
        return self.carriage

    def test_an_answer_stands_and_no_close_rides(self):
        carriage = self.stand()
        result = publish_event(carriage.base, {"X-Signed": "yes"}, {
            "type": "worker.started", "source_key": "specimen:1"})
        self.assertEqual(result["writes"], ["worker.opened"])
        self.assertEqual(len(carriage.requests), 1)
        seen = carriage.requests[0]
        self.assertEqual(seen["path"], "/events")
        self.assertNotEqual(
            seen["headers"].get("Connection"), "close")

    def test_an_eaten_answer_re_fires_and_lands(self):
        carriage = self.stand(eat=1)
        result = publish_event(carriage.base, {}, {
            "type": "worker.started", "source_key": "specimen:2"})
        self.assertEqual(result["writes"], ["worker.opened"])
        self.assertEqual(len(carriage.requests), 2)

    def test_an_exhausted_carriage_refuses_naming_the_uncertainty(self):
        carriage = self.stand(eat=99)
        with self.assertRaises(_CarriageDown) as caught:
            publish_event(carriage.base, {}, {
                "type": "worker.started", "source_key": "specimen:3"})
        self.assertEqual(len(carriage.requests), _CARRIAGE_ATTEMPTS)
        words = str(caught.exception)
        self.assertIn("answer never arrived", words)
        self.assertIn("may stand", words)
        self.assertNotIn("nothing was written", words)

    def test_a_serve_refusal_is_final_and_carries_its_words(self):
        carriage = self.stand(
            status=503, body={"error": "the domain write refused "
                                       "the publication: its ground"})
        with self.assertRaises(RuntimeError) as caught:
            publish_event(carriage.base, {}, {
                "type": "worker.started", "source_key": "specimen:4"})
        self.assertEqual(len(carriage.requests), 1)
        self.assertIn("the serve refused the publication",
                      str(caught.exception))
        self.assertIn("its ground", str(caught.exception))


class PostDeliveryCarriageTests(unittest.TestCase):
    """GR #3095 on the delivery client: the same
    carriage form, and no re-fire — a delivery carries
    no dedupe key, so an eaten answer refuses naming
    the uncertainty rather than risking a second row."""

    def setUp(self):
        self.carriage = None

    def tearDown(self):
        if self.carriage is not None:
            self.carriage.close()

    def stand(self, **kwargs) -> _Carriage:
        self.carriage = _Carriage(**kwargs)
        return self.carriage

    def test_an_answer_stands(self):
        carriage = self.stand(body={"id": 7, "desk": "GameRight"})
        row = post_delivery(carriage.base, {}, {"kind": "note"})
        self.assertEqual(row["id"], 7)
        self.assertEqual(carriage.requests[0]["path"], "/deliveries")

    def test_an_eaten_answer_refuses_without_re_firing(self):
        carriage = self.stand(eat=99)
        with self.assertRaises(RuntimeError) as caught:
            post_delivery(carriage.base, {}, {"kind": "note"})
        self.assertEqual(len(carriage.requests), 1)
        self.assertIn("could not be reached", str(caught.exception))
        self.assertIn("may stand", str(caught.exception))

    def test_a_serve_refusal_carries_its_words(self):
        carriage = self.stand(
            status=400, body={"error": "the body must be a JSON object"})
        with self.assertRaises(RuntimeError) as caught:
            post_delivery(carriage.base, {}, {"kind": "note"})
        self.assertIn("the serve refused the delivery write",
                      str(caught.exception))
        self.assertIn("the body must be a JSON object",
                      str(caught.exception))


if __name__ == "__main__":
    unittest.main()
