"""The route to the serve (GR #3112): a reader
standing where the runtime's proxy stands between
it and the open internet reaches the serve's
tailnet name through that proxy's general port —
the carriage that closed mid-body on the serve's
larger answers. The tailnet port of the same
proxy reaches the name over the tailnet, whole.

These tests are the derivation's proof: the
tailnet route stands only where both of its
facts stand (the environment names the runtime
proxy at its general port; the target's host is
a tailnet name), the derived address is the
environment's own address with only its port
changed, and everywhere else the opener is
urllib's own urlopen — the identical callable
the readers stood on before the route existed.
"""
from __future__ import annotations

import unittest
import urllib.request

from gameright.core import serveroute


SERVE = "https://vincentv-laptop.tail34b98c.ts.net"
RUNTIME = {"HTTPS_PROXY": "http://proxy.example:3128"}


class TunnelProxyTests(unittest.TestCase):
    def test_the_runtime_proxy_derives_its_tailnet_form(self):
        self.assertEqual(
            serveroute.tunnel_proxy(RUNTIME),
            "http://proxy.example:3130")

    def test_the_address_stands_whole_but_for_its_port(self):
        env = {"HTTPS_PROXY": "http://reader:secret@proxy.example:3128"}
        self.assertEqual(
            serveroute.tunnel_proxy(env),
            "http://reader:secret@proxy.example:3130")

    def test_the_lowercase_name_answers_too(self):
        env = {"https_proxy": "http://proxy.example:3128"}
        self.assertEqual(
            serveroute.tunnel_proxy(env),
            "http://proxy.example:3130")

    def test_no_proxy_named_derives_nothing(self):
        self.assertIsNone(serveroute.tunnel_proxy({}))
        self.assertIsNone(serveroute.tunnel_proxy({"HTTPS_PROXY": ""}))

    def test_a_proxy_at_any_other_port_derives_nothing(self):
        env = {"HTTPS_PROXY": "http://proxy.example:8080"}
        self.assertIsNone(serveroute.tunnel_proxy(env))

    def test_a_proxy_without_a_port_derives_nothing(self):
        env = {"HTTPS_PROXY": "http://proxy.example"}
        self.assertIsNone(serveroute.tunnel_proxy(env))


class RouteForTests(unittest.TestCase):
    def test_a_tailnet_serve_under_the_runtime_proxy_routes(self):
        self.assertEqual(
            serveroute.route_for(SERVE + "/state", RUNTIME),
            "http://proxy.example:3130")

    def test_a_tailnet_name_without_the_proxy_does_not_route(self):
        self.assertIsNone(serveroute.route_for(SERVE + "/state", {}))

    def test_a_public_name_never_routes(self):
        self.assertIsNone(
            serveroute.route_for("https://example.com/state", RUNTIME))

    def test_a_local_serve_never_routes(self):
        self.assertIsNone(
            serveroute.route_for("http://127.0.0.1:8790/state", RUNTIME))


class OpenerForTests(unittest.TestCase):
    def test_the_default_stands_where_no_route_derives(self):
        self.assertIs(
            serveroute.opener_for("http://127.0.0.1:8790/state", RUNTIME),
            urllib.request.urlopen)
        self.assertIs(
            serveroute.opener_for(SERVE + "/state", {}),
            urllib.request.urlopen)

    def test_a_routed_serve_opens_through_the_tailnet_proxy(self):
        opener = serveroute.opener_for(SERVE + "/state", RUNTIME)
        self.assertIsNot(opener, urllib.request.urlopen)
        director = opener.__self__
        handlers = [
            h for h in director.handlers
            if isinstance(h, urllib.request.ProxyHandler)]
        self.assertEqual(len(handlers), 1)
        self.assertEqual(
            handlers[0].proxies,
            {"http": "http://proxy.example:3130",
             "https": "http://proxy.example:3130"})


if __name__ == "__main__":
    unittest.main()
