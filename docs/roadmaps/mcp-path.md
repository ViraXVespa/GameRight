## The MCP path

The same command is exposed over MCP through the **`gameright_doc`
root**: call the root with `op` set to `roadmap` and the command's
arguments beside it — the command's own `action` argument included,
unchanged — dispatching to the very same handler, so MCP and CLI
output cannot disagree. (The server's surface is roots×actions:
one root per command group, `op` naming the command. The
`gameright_server` root's `orient` op serves any op's full input
schema on demand.)

The server is **read-only by default**. Actions are classified
in the server's access table:

- **Reads** (allowed read-only): `list`, `show`, `check`,
  `issues` — and `sync` with `dry_run` set, which only reads.
- **Writes** (refused read-only, in plain words — the refusal
  names the command and how to start the server with `--write`):
  `init`, `pillar`, `milestone`, `add`, `set`, `render`, and
  `sync` without `dry_run` (it writes the source based on
  GitHub state).

Start the server with `--write` (`gameright doc mcp --write`)
only when you mean the caller to change roadmaps. A worked
example — creating a pillar-mode roadmap and its first pillar
through MCP-shaped calls, on a write-enabled server:

```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
  "name": "gameright_doc",
  "arguments": {"op": "roadmap", "action": "init", "mode": "pillars", "root": "/path/to/tree"}}}
{"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
  "name": "gameright_doc",
  "arguments": {"op": "roadmap", "action": "pillar", "id": "P1", "title": "Foundations",
                "root": "/path/to/tree"}}}
{"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
  "name": "gameright_doc",
  "arguments": {"op": "roadmap", "action": "add", "id": "first-piece", "title": "First piece",
                "pillar": "P1", "root": "/path/to/tree"}}}
{"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
  "name": "gameright_doc",
  "arguments": {"op": "roadmap", "action": "render", "root": "/path/to/tree"}}}
```

Each reply carries the command's own output text — the same
lines the CLI prints, `RESULT` line included. On a read-only
server the first call comes back with the refusal above and
nothing is written; the read actions still work, which is the
posture to use for status checks and reporting.
