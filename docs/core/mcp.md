## `gameright doc mcp`: the MCP server

The MCP tool list has always been generated from the registry
(it materializes as `generated/mcp_tools.json` — an
unversioned instance since issue #1747, generated wherever
it is read rather than committed);
this command is the server that serves it. It speaks JSON-RPC 2.0
over stdio, one message per line, standard library only:

```
gameright doc mcp            # read-only
gameright doc mcp --write    # write commands allowed
```

`tools/list` answers with the generated definitions in the
roots×actions shape (issue #524): one root tool per phase group
(`gameright_doc`, `gameright_prove`, …), each called with `op`
set to a command name and that command's arguments beside it,
plus the `gameright_server` root — its `orient` op serves the
discovery map and any op's full input schema, composed from the
live registry, and its `server_info` op names the server, its
version, its surface shape, and its distance from origin/main.
`tools/call` validates the
arguments against the resolved command's own generated schema,
then dispatches into the same handlers the CLI dispatches to,
through the CLI's own parser, returning the command's contract
output (body + RESULT line) as the tool result. The posture
mirrors DepthDriver's `dd mcp`: **read-only by default** — a call
whose command writes refuses plainly in the result, and
`--write` allows the full set.

**Registering and verifying it.** A host that speaks MCP over
stdio registers the server as a command — in the JSON shape
most hosts share:

```json
{
  "mcpServers": {
    "gameright": { "command": "gameright", "args": ["doc", "mcp"] }
  }
}
```

The bare `gameright` in that example resolves the way any
command name does: the host finds it on its PATH. GameRight
installs into the project's own environment (per
[install.md](../install.md)), so the name resolves while that
environment is active, or while its `bin` directory
(`Scripts` on Windows) is on the host's PATH. A host that
launches outside the activated environment will not find
it — point the registration's `command` at the
environment's `gameright` binary instead. Whichever install
the PATH resolves to is the one that serves.

The host-neutral entry and the check that it answered are
[mcp.md](../mcp.md). Grok Build's project file is
[grok-build.md](../../protocol/grok-build.md). A server that must be this
checkout, not the published package, is
[mcp-checkout.md](../mcp-checkout.md).

To verify the surface by hand, the exchange is one JSON-RPC
message per line over the server's stdio — these three
lines, verbatim, are the whole handshake:

```json
{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "by-hand", "version": "0"}}}
{"jsonrpc": "2.0", "method": "notifications/initialized"}
{"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
```

The first line opens a session (the `clientInfo` names your
client — any name serves); the second is the notification
that the client is ready (it carries no `id`, and
notifications get no answer); the third asks for the tool
list. The server answers the two requests, one line each:
the `initialize` answer names the server and its version,
and the `tools/list` answer is the root tools named above.
One more line follows when the server exits (its stdin
closing): its `RESULT` line — `RESULT INFO tools=…
write=…` — the contract summary every command ends with.
It is the server's sign-off, not a fourth message of the
exchange. A host that attaches the server performs the same handshake
itself; "verify it answers a tools/list" means that
exchange, by whichever route the host gives you.

Which commands write is classified per command in the server module
(`gameright.core.mcp`), keyed on the deciding argument for the
action-polymorphic commands (a `doc changelog check` reads; an
`assemble` writes; a writer's `--dry-run` writes nothing). A
command with no classification counts as writing, and a test pins
the table against the registry so a new command cannot ship
unclassified. The server is the surface whatever toolsets are
installed provide: install only the generic toolsets and the
roots are the generic groups.

## The progressive door: lookup, check, protocol

The demo's Build-facing MCP offered three read-only tools instead of
one tool per command. `gameright doc mcp --progressive` serves that
door over stdio; the full registry server above is unchanged and stays
the default.

- `lookup` reads code and docs: `action` names an existing command
  (`func`, `xref`, `scripts`, `facade`, `scenes`, `stat`, `changed`,
  `route`, `context`, `summary`, `output`, `about`, `code-map`, `task`),
  and `args` holds that command's own arguments.
- `check` runs one check: `target` names a `prove` command, `args` its
  arguments.
- `protocol` says what to do now: `action=now` lists the doors,
  `door=<name>` or `job=<door.job>` prints that card, and
  `packet target=<area>` assembles a context packet.

Omitting `action` or `target` lists the choices. Every call runs the
named command through the registry server's own dispatch, and a call
that would write is refused, so the door is read-only whatever
arguments it gets. A Build host starts it with
`gameright doc mcp --progressive` as the server command. The code is
`packages/gameright-core/src/gameright/core/progressive/`.
