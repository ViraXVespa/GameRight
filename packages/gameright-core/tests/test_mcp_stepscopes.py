"""The step registration's specimens (GR #3059;
design statements 120 and 132): a session that has
registered no step is served the standing full
surface, unchanged; a session that reports a step
is served that unit's declared set plus the
substrate, its out-of-set calls refused in plain
words and recorded as findings carrying both facts
— the reported step, and the called command's
declared units — and a restatement of the declared
set from that evidence serves the formerly
out-of-set command to a fresh registration (the
second signal: the calls observed, weighed, and
the configuration adjusted). The scopes data
itself is specimened against the registry and
against the design population's literal command
names.
"""
from __future__ import annotations
import json
import unittest
from unittest import mock
from gameright.core import mcp
from gameright.core.mcp import scopes
from gameright.core.registry import load_registry
from mcpkit import ServerTestCase, call_tool, requires_full_surface, result_text, rpc


def _tools(server):
    reply = rpc(server, "tools/list")
    return reply["result"]["tools"]


def _ops(tools, root):
    tool = next(t for t in tools if t["name"] == root)
    return tool["inputSchema"]["properties"]["op"]["enum"]


def _register(server, step, **facts):
    result = call_tool(
        server, "gameright_server",
        {"op": "register_step", "step": step, **facts})
    assert not result.get("isError"), result
    return json.loads(result_text(result))


def _record(server):
    result = call_tool(server, "gameright_server", {"op": "step_record"})
    return json.loads(result_text(result))


@requires_full_surface
class RegistrationSurfaceTests(ServerTestCase):
    def test_an_unregistered_session_sees_the_standing_surface(self):
        fresh = mcp.Server(load_registry())
        self.assertEqual(_tools(self.server), _tools(fresh))

    def test_registration_scopes_the_surface(self):
        before = _ops(_tools(self.server), "gameright_doc")
        self.assertIn("design-note", before)
        got = _register(
            self.server, "U", assignment="GameRight#3059",
            routing="whole-course", phase="build")
        self.assertEqual(got["registration"]["step"], "U")
        self.assertEqual(got["registration"]["assignment"],
                         "GameRight#3059")
        self.assertIn("slice expand", got["effective_commands"])
        self.assertNotIn("doc design-note",
                         got["effective_commands"])
        tools = _tools(self.server)
        doc_ops = _ops(tools, "gameright_doc")
        self.assertNotIn("design-note", doc_ops)
        self.assertIn("code-map", doc_ops)
        slice_ops = _ops(tools, "gameright_slice")
        self.assertIn("expand", slice_ops)
        # The substrate stands under the registration.
        self.assertIn("about", _ops(tools, "gameright_look"))
        self.assertIn("orient", _ops(tools, "gameright_status"))

    def test_an_out_of_set_call_refuses_and_records_a_finding(self):
        _register(self.server, "U")
        result = call_tool(
            self.server, "gameright_doc", {"op": "design-note"})
        self.assertTrue(result.get("isError"))
        text = result_text(result)
        self.assertIn("U (Understand)", text)
        self.assertIn("D (Document)", text)
        self.assertIn("register_step", text)
        record = _record(self.server)
        self.assertEqual(len(record["findings"]), 1)
        finding = record["findings"][0]
        self.assertEqual(finding["command"], "doc design-note")
        self.assertEqual(finding["step"], "U")
        self.assertEqual(finding["declared_units"], ["D"])
        self.assertEqual(finding["outcome"], "refused-out-of-set")

    def test_an_in_set_call_is_served_and_recorded(self):
        _register(self.server, "U")
        result = call_tool(
            self.server, "gameright_look", {"op": "about"})
        self.assertFalse(result.get("isError"))
        record = _record(self.server)
        served = [c for c in record["calls"]
                  if c["command"] == "look about"]
        self.assertEqual(len(served), 1)
        self.assertEqual(served[0]["outcome"], "served")
        self.assertEqual(record["findings"], [])

    def test_a_reregistration_moves_the_configuration(self):
        _register(self.server, "U")
        _register(self.server, "P")
        tools = _tools(self.server)
        self.assertIn("pr-verify", _ops(tools, "gameright_status"))
        self.assertIn("gameright_prove",
                      [t["name"] for t in tools])

    def test_a_restated_set_serves_the_formerly_out_of_set_call(self):
        # The second signal's loop, in specimen form:
        # the finding stands, the declared set is
        # restated from the evidence, and a fresh
        # session under the restated set serves the
        # command.
        _register(self.server, "U")
        refused = call_tool(
            self.server, "gameright_doc", {"op": "design-note"})
        self.assertTrue(refused.get("isError"))
        widened = dict(scopes.SCOPES["U"])
        widened["commands"] = (
            *widened["commands"], "doc design-note")
        with mock.patch.dict(scopes.SCOPES, {"U": widened}):
            fresh = mcp.Server(load_registry())
            _register(fresh, "U")
            tools = _tools(fresh)
            self.assertIn("design-note",
                          _ops(tools, "gameright_doc"))

    def test_registration_refuses_an_unknown_letter(self):
        reply = rpc(self.server, "tools/call", {
            "name": "gameright_server",
            "arguments": {"op": "register_step", "step": "Z"}})
        self.assertIn("error", reply)
        self.assertIn("no unit is lettered", reply["error"]["message"])


@requires_full_surface
class ScopesDataTests(unittest.TestCase):
    def test_every_named_command_stands_in_the_registry(self):
        registry = load_registry()
        for letter in scopes.UNITS:
            for cid in scopes.SCOPES[letter]["commands"]:
                self.assertTrue(
                    scopes._stands(registry, cid),
                    f"{letter}'s set names {cid}, which does "
                    f"not stand in the registry")

    def test_the_populations_literal_commands_stand_in_their_sets(self):
        from gameright.doc.designdb.protocolunits import UNITS
        registry = load_registry()
        for unit in UNITS:
            for tool, _form in unit["tools"]:
                if tool.startswith("gameright "):
                    cid = tool.removeprefix("gameright ")
                    self.assertIn(
                        cid,
                        scopes.unit_commands(registry, unit["letter"]),
                        f"{unit['letter']}'s population names "
                        f"{cid} literally; its scope must carry it")

    def test_triage_carries_no_filing_command(self):
        registry = load_registry()
        self.assertNotIn(
            "status issue-file",
            scopes.unit_commands(registry, "T"))
        for letter in ("C", "A", "R"):
            self.assertIn(
                "status issue-file",
                scopes.unit_commands(registry, letter))
