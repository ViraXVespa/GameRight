"""GR #2759: the serve's signed delivery write —
POST /deliveries stands a row through the same
write the direct form uses, its sender taken from
the verified presentation, never the body."""
from __future__ import annotations

import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from tempfile import TemporaryDirectory

from gameright.signal.publish.domain_serve import DomainServe
from gameright.signal.publish.domain_serve_handler import (
    make_domain_handler)

from domainservekit import _Http, _free_port
from surfaceauthkit import registry


class _Cursor:
    def __init__(self, rows=None, rowcount: int = 0):
        self._rows = list(rows or [])
        self.rowcount = rowcount

    def fetchall(self):
        return list(self._rows)

    def fetchone(self):
        return self._rows[0] if self._rows else None


# key -> (desk, enrolled_at standing or None)
_SURFACES = {
    "muse": ("GameRight", 1),
    "grok-bot": ("Grok Bot", 1),
    "graphpaw": ("WhatDwellsBelow", 1),
    "dormant": ("Grok Bot", None),
}


# subject key -> (mode, primary_name): the
# relation read the write's address resolution
# carries (GR #2845, GR #2846) — no surface in
# this specimen stands in a relation.
_RELATIONS: dict = {}


class _WriteDB:
    """The write's own SQL, in memory: the surfaces
    resolutions, the insert, and the read-back — plus
    the pending read the rows are read back through."""

    def __init__(self):
        self.deliveries: list[dict] = []
        self._next_id = 1

    def execute(self, sql: str, params=()):
        s = " ".join(sql.split())
        if s.startswith("SELECT sender FROM deliveries"):
            row = next((d for d in self.deliveries
                        if d["id"] == params[0]), None)
            return _Cursor(rows=[(row["sender"],)] if row else [])
        if s.startswith("SELECT enrolled_at FROM surfaces"):
            found = _SURFACES.get(params[0])
            return _Cursor(rows=[(found[1],)] if found else [])
        if s.startswith("SELECT desk, enrolled_at FROM surfaces"):
            found = _SURFACES.get(params[0])
            return _Cursor(rows=[found] if found else [])
        if s.startswith("SELECT mode, primary_name"
                        " FROM surface_relations"):
            found = _RELATIONS.get(params[0])
            return _Cursor(rows=[found] if found else [])
        if s.startswith("SELECT desk FROM surfaces"):
            found = _SURFACES.get(params[0])
            return _Cursor(rows=[(found[0],)] if found else [])
        if s.startswith("INSERT INTO deliveries"):
            (desk, kind, summary, ask, refs,
             sender, addressee) = params
            row = {"id": self._next_id, "desk": desk,
                   "kind": kind, "summary": summary, "ask": ask,
                   "refs": refs, "sender": sender,
                   "addressee": addressee, "delivered_at": None,
                   "created_at": None}
            self._next_id += 1
            self.deliveries.append(row)
            return _Cursor(rows=[(row["id"],)], rowcount=1)
        if s.startswith("SELECT id, desk, kind, summary, refs,"
                        " delivered_at, sender, ask, addressee"
                        " FROM deliveries"):
            row = next((d for d in self.deliveries
                        if d["id"] == params[0]), None)
            if row is None:
                return _Cursor(rows=[])
            return _Cursor(rows=[(
                row["id"], row["desk"], row["kind"],
                row["summary"], row["refs"],
                row["delivered_at"], row["sender"], row["ask"],
                row["addressee"])])
        if s.startswith("SELECT id, desk, sender, addressee,"
                        " kind, summary, ask, refs, created_at"
                        " FROM deliveries"):
            desk = params[0] if params else None
            rows = [
                (d["id"], d["desk"], d["sender"], d["addressee"],
                 d["kind"], d["summary"], d["ask"], d["refs"],
                 d["created_at"])
                for d in self.deliveries
                if d["delivered_at"] is None
                and (desk is None or d["desk"] == desk)]
            return _Cursor(rows=rows)
        raise AssertionError(f"unexpected SQL: {s}")

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        pass


class TestDomainServeDeliveryWrite(unittest.TestCase):
    def _make_server(self):
        db = _WriteDB()
        serve = object.__new__(DomainServe)
        serve._write_lock = threading.Lock()
        serve._write_db = db
        serve._connect = lambda: db
        return db, serve

    def _personas(self, surfaces):
        # The registry's persona rows, in the
        # instance grain: graphpaw hosted by
        # grok-bot, toolio hosted by muse — the
        # host relation the persona sender reads.
        surfaces.rows.configure(
            "graphpaw", "persona", "WhatDwellsBelow",
            "github-device", host="grok-bot")
        surfaces.rows.configure(
            "toolio", "persona", "Grok Bot",
            "github-device", host="muse")
        surfaces.rows.enroll_personas("grok-bot")
        surfaces.rows.enroll_personas("muse")

    def test_the_signed_delivery_write(self):
        db, domain = self._make_server()
        with TemporaryDirectory() as tmp:
            surfaces, signed = registry(tmp, "muse", "grok-bot")
            self._personas(surfaces)
            port = _free_port()
            handler = make_domain_handler(domain, surfaces, "whsec")
            httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
            thread = threading.Thread(
                target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                base = f"http://127.0.0.1:{port}"
                unauth = _Http(base)
                status, _ = unauth.call(
                    "POST", "/deliveries",
                    {"summary": "a notice", "to": "graphpaw"})
                self.assertEqual(status, 401)
                self.assertEqual(db.deliveries, [])

                bot = _Http(base, signed=signed["grok-bot"])
                # The addressed write: the body names a
                # sender that is not the presentation's —
                # the row's sender is the presentation's
                # key, never the body's say-so.
                status, row = bot.call("POST", "/deliveries", {
                    "summary": "the trial's charge",
                    "ask": "Take it up and answer.",
                    "to": "graphpaw", "sender": "muse",
                    "refs": {"issue": 2759}})
                self.assertEqual(status, 201, row)
                self.assertEqual(row["sender"], "grok-bot")
                self.assertEqual(row["addressee"], "graphpaw")
                self.assertEqual(row["desk"], "WhatDwellsBelow")
                self.assertEqual(row["refs"], {"issue": 2759})
                original_id = row["id"]

                # The reply: written by the addressed
                # surface's host presentation, its address
                # derived from the original's sender.
                status, reply = bot.call("POST", "/deliveries", {
                    "summary": "the answer stands",
                    "reply_to": original_id})
                # grok-bot sent the original, so its own
                # reply answers itself in this double —
                # the derivation is what stands proved:
                # the addressee is the original's sender.
                self.assertEqual(status, 201, reply)
                self.assertEqual(reply["addressee"], "grok-bot")
                self.assertEqual(reply["refs"]["reply_to"],
                                 original_id)

                # A reply from the other side: muse answers
                # a delivery grok-bot sent it.
                muse = _Http(base, signed=signed["muse"])
                status, second = muse.call("POST", "/deliveries", {
                    "summary": "a question for the bot",
                    "to": "grok-bot"})
                self.assertEqual(status, 201, second)
                status, answer = bot.call("POST", "/deliveries", {
                    "summary": "the bot's answer",
                    "reply_to": second["id"]})
                self.assertEqual(status, 201, answer)
                self.assertEqual(answer["addressee"], "muse")
                self.assertEqual(answer["desk"], "GameRight")
                self.assertEqual(answer["sender"], "grok-bot")

                # The persona sender (GR #2759, defect
                # 2): the presentation verified as the
                # host names a persona it hosts, and the
                # row's sender stands as the persona.
                status, spoken = bot.call("POST", "/deliveries", {
                    "summary": "GraphPaw speaks in its own name",
                    "to": "muse", "persona": "graphpaw"})
                self.assertEqual(status, 201, spoken)
                self.assertEqual(spoken["sender"], "graphpaw")
                self.assertEqual(spoken["addressee"], "muse")

                # The refusals answer 400 and stand no row.
                before = len(db.deliveries)
                for body in (
                        {"summary": "no address at all"},
                        {"summary": "to a ghost", "to": "ghost"},
                        {"summary": "to a dormant row",
                         "to": "dormant"},
                        {"summary": "answering nothing",
                         "reply_to": 9999},
                        {"summary": "bad reply id",
                         "reply_to": "4674"},
                        {"to": "graphpaw"},
                        # A persona the presenter does not
                        # host, a surface named as a
                        # persona, and a name with no row:
                        # the relation fails, in its forms.
                        {"summary": "another surface's persona",
                         "to": "muse", "persona": "toolio"},
                        {"summary": "a surface, not a persona",
                         "to": "muse", "persona": "muse"},
                        {"summary": "no such persona",
                         "to": "muse", "persona": "ghost"},
                ):
                    status, refusal = bot.call(
                        "POST", "/deliveries", body)
                    self.assertEqual(status, 400, (body, refusal))
                self.assertEqual(len(db.deliveries), before)

                # The stood rows read back through the
                # pending read, whole.
                status, read = bot.call(
                    "GET", "/deliveries?desk=GameRight")
                self.assertEqual(status, 200)
                by_id = {d["id"]: d
                         for d in read["deliveries"]}
                self.assertEqual(
                    by_id[answer["id"]]["refs"]["reply_to"],
                    second["id"])
                self.assertEqual(
                    by_id[answer["id"]]["addressee"], "muse")
            finally:
                httpd.shutdown()
                httpd.server_close()


if __name__ == "__main__":
    unittest.main()
