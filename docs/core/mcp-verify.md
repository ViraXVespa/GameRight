## `gameright doc mcp-verify`: the attachment, verified mechanically

An attachment can silently bind to the wrong build — a pin
that failed — so the surface a server serves is verified
against the tree before work rides on it. That check used to
be a bundled skill's prose; it is this command now:

```
gameright doc mcp-verify                       # this install's own server, read-only
gameright doc mcp-verify --server "<command>"  # another build's server, named whole
gameright doc mcp-verify --write               # launch the server in its write posture
```

The command launches the server command (its own install's
`gameright doc mcp` by default), speaks one stdio session —
`initialize`, `tools/list`, the `gameright_server` root's
`server_info` and `orient` ops, and one read-class dispatch
probe (the `gameright_doc` root's `skills` op, verified
read-class before it is dispatched; a write-class call is
never the probe) — and judges the answers against the tree's
side: the running version and the tree's generated
`generated/mcp_tools.json` (the `--root` tree's —
materialized from the tree's own registry on the read when
it does not stand, issue #1747). Eight items
print, each on its own line: the surface word, the server's
identity, version agreement, the root diff, the op-count
diff, the server root's own op count (from its catalogue
`op` enum — `orient` prints none for it), the probe's
answer, and the posture the server was launched in. The
diagnosis closes it: a version difference names the server
as the lagging side (another build — a tree is never
verified against another build's answers); a catalogue
difference at the same version names the tree's generated
file as the stale side; no difference is a verified
attachment. A surface that cannot be read at all — the
server does not start or never answers, the tree's
catalogue is missing or unparseable — refuses in plain
words before any verdict: no verdict is ever fabricated
over an unread surface.

