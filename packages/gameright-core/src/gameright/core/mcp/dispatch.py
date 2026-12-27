from __future__ import annotations
import contextlib
import io
from pathlib import Path
from .. import __version__, contract, generate, judge, mcpdecl, outputstore
from ..registry import Command, Context, Registry
from .access_3 import _parse, _resolve_handler


def _dispatch(registry: Registry, command: Command, arguments: dict) -> dict:
    """Run one command through its handler and capture its contract output."""
    parsed = _parse(registry, command, arguments)
    handler = _resolve_handler(command)
    buffer = io.StringIO()

    def body(out: contract.Reporter) -> tuple[str, dict]:
        ctx = Context(command, parsed, out, registry)
        # Through the CLI's own invocation layer (judge.dispatch):
        # the judging-installs gate binds here too (issue #533).
        return judge.dispatch(command, handler, ctx)

    # The reporter writes to the buffer; stray prints land there too,
    # never on the protocol stream. An over-budget body is stored
    # whole in the output store (issue #744), as on the CLI door —
    # before the store, this door truncated the overflow away. A
    # whole-body command (contract.WHOLE_BODY_COMMANDS, issue
    # #2126) is served whole on this door too, at the same budget
    # the CLI door serves it.
    store = outputstore.OutputStore(outputstore.store_dir(Path.cwd()))
    with contextlib.redirect_stdout(buffer):
        if command.id in contract.WHOLE_BODY_COMMANDS and (
            command.id != "slice expand" or getattr(parsed, "all", False)
        ):
            code = contract.run(body, stream=buffer, store=store, label=command.id, max_lines=contract.WHOLE_BODY_MAX_LINES, max_bytes=contract.WHOLE_BODY_MAX_BYTES)
        else:
            code = contract.run(body, stream=buffer, store=store, label=command.id)
    text = buffer.getvalue()
    result: dict = {"content": [{"type": "text", "text": text}]}
    if code != 0:
        result["isError"] = True
    return result


def _plain(exc: BaseException) -> str:
    """The plain-words message of an error, as the CLI would print it."""
    return str(exc) or exc.__class__.__name__


def _unproject(command: Command, arguments: dict) -> dict:
    """A root call's arguments under the command's own key names.

    Validation ran against the projected schema (``generate``'s
    ``mcp_argument_key``); the ACCESS predicates and the argv
    rebuild key on the command's own argument names, so a projected
    key (today only ``media clip``'s ``clip_op``) is translated back
    here, before either of them sees the call.
    """
    result = dict(arguments)
    for arg in command.args:
        key = arg.name.replace("-", "_")
        projected = generate.mcp_argument_key(command, arg)
        if projected != key and projected in result:
            result[key] = result.pop(projected)
    return result
