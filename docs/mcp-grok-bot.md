# GameRight MCP for Grok Bot

How to install, verify, and register GameRight's stdio MCP server
on Grok Bot's Linux box. The host-neutral registration is
[mcp.md](mcp.md); editable checkout rules are in
[mcp-checkout.md](mcp-checkout.md).

## Durable checkout and virtual environment

Keep the checkout and virtual environment outside dot-prefixed
caches and rebuildable output folders (`dist`, `build`, `out`,
`coverage`, `target`) so box repairs do not wipe them. On the
box, `/workspace/mcp-servers/` is a durable location:

```bash
mkdir -p /workspace/mcp-servers
git clone https://github.com/ViraXVespa/GameRight.git /workspace/mcp-servers/GameRight
uv venv --python python3 /workspace/mcp-servers/venv-gameright
```

Install every workspace distribution under `packages/` plus the
root metapackage as editable (a root-only install pulls published
pins from PyPI):

```bash
GR_PKGS=$(for p in /workspace/mcp-servers/GameRight/packages/*; do
  [ -f "$p/pyproject.toml" ] && printf ' -e %s' "$p"
done)
uv pip install --python /workspace/mcp-servers/venv-gameright/bin/python \
  $GR_PKGS -e /workspace/mcp-servers/GameRight
```

GameRight's MCP server uses only the Python standard library for
JSON-RPC 2.0 over stdio; no third-party `mcp` package is needed.

## Verify the install and handshake

Confirm the import resolves inside the checkout and run the
mechanical surface check:

```bash
/workspace/mcp-servers/venv-gameright/bin/python -P -c \
  "import gameright.core; print(gameright.core.__file__)"
/workspace/mcp-servers/venv-gameright/bin/python -P -m gameright doc mcp-verify \
  --root /workspace/mcp-servers/GameRight \
  --server "/workspace/mcp-servers/venv-gameright/bin/python -P -m gameright doc mcp"
```

`RESULT PASS` with `lag=none` confirms the served surface matches
the checkout. Pass `-P` so Python does not prepend the host's
working directory to `sys.path`.

## Register in Grok Bot

Add the server as a local stdio MCP server in Grok Bot:

- **command:** `/workspace/mcp-servers/venv-gameright/bin/python`
- **args:** `["-P", "-m", "gameright", "doc", "mcp"]`

The server starts **read-only** by default. Append `"--write"` to
`args` only when write commands should be allowed. The same local
command runs on the box and is shared across agents on the account.

Board commands use the box's `gh` login. Do not place tokens in
the server's `env`.

## Keep it current

Because the install is editable, fast-forwarding the checkout
updates the server on its next start:

```bash
git -C /workspace/mcp-servers/GameRight pull --ff-only
```

Re-run the editable `uv pip install` command only when a
`pyproject.toml` dependency or entry point changes. Check
freshness from inside a session with `gameright_server` op
`server_info` (or `gameright doc mcp-fresh --form setup`).
