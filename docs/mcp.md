# Configuring the MCP server

What a host needs in order to launch GameRight's MCP server
and tell that it answered. The server's behavior is
[core.md](core.md) (`gameright doc mcp`). Grok CLI's
project file is [grok-cli.md](../protocol/grok-cli.md). Running the
server from a GameRight checkout, rather than from the
published package, is [mcp-checkout.md](mcp-checkout.md).
Grok Bot's box setup is [mcp-grok-bot.md](mcp-grok-bot.md).

## The process

The server speaks JSON-RPC 2.0 over stdio, one message per
line. The host starts a process:

- command: `python`, or `gameright` when that name on `PATH`
  is the install you mean
- arguments: `-m`, `gameright`, `doc`, `mcp` after `python`;
  or `doc`, `mcp` after `gameright`
- `--write` only when write commands should be allowed. Without
  it the server is read-only and a write refuses in the result

The process is the install. `python -m gameright` is the
`python` you installed into. A bare `gameright` is whichever
executable the host finds.

The working directory is the project the tools should read.
GameRight walks up from there to find the tree.

## The entry

Most hosts share this JSON shape. This is the `python -m`
form, which does not depend on a console script being on
`PATH`:

```json
{
  "mcpServers": {
    "gameright": {
      "command": "python",
      "args": ["-m", "gameright", "doc", "mcp"]
    }
  }
}
```

The `gameright` / `doc` / `mcp` form is the same server when
`gameright` is the install you mean. [core.md](core.md) shows
that form beside the server.

Nothing in the entry is a credential. Board commands use the
machine's `gh` login. Do not put a token in the server's
environment. Where a deployment needs its own token, that
step is
[GR #1586](https://github.com/ViraXVespa/GameRight/issues/1586).
This page never carries a value.

A permission allow, folder trust, or other host rule is that
host's page. Grok CLI's is [grok-cli.md](../protocol/grok-cli.md).

## Prove it answers

Either speak the handshake, or run the mechanical check.

The handshake is three lines on the server's stdin, one
JSON-RPC message per line. The second line is a
notification and gets no answer:

```json
{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "by-hand", "version": "0"}}}
{"jsonrpc": "2.0", "method": "notifications/initialized"}
{"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
```

The server answers the two requests. `initialize` names the
server and its version. `tools/list` returns the root tools.
A host that attaches the server does this exchange itself.

The mechanical check launches the same command and judges
the answers against a tree:

```
python -m gameright doc mcp-verify --root <project> --server "python -m gameright doc mcp"
```

A pass says the attachment serves that tree's surface. The
command's own lines name a lag when it does not. A version
number on its own does not say which install is running;
the checkout page has that path check.

## The distance from landed main

Attaching does not say whether the serve is current. One
call does: the `gameright_server` tool, op `server_info`,
field `freshness`. A checkout is that tree's head against
origin/main. Where no checkout stands behind the serve, the
distance is the installed build's provenance.
`gameright doc mcp-fresh --form setup` and
`gameright doc mcp-fresh --form walk` refuse a stale serve,
or refresh it with `--refresh`, and say which. Do not
proceed on a version that read did not return.

## What is required

Required: stdio, and a command that reaches `doc mcp` in the
install you mean.

Optional: `--write`; a working directory, when the host has
a place to set one; the host's own permission rules.

Not part of the entry: a token, a second copy of the repo,
or a pin that is meant to track a checkout. The checkout
install is [mcp-checkout.md](mcp-checkout.md).
