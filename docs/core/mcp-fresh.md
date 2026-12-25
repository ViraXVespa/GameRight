## `gameright doc mcp-fresh`: the version and its distance

A surface that attaches the server reads, in one call, the
version the serve carries and its distance from landed main.
That call is `gameright_server` op `server_info`. The
`freshness` object is the read: on a checkout, the served
head against `origin/main`; where no checkout stands behind
the running file, the installed build's provenance.

```
gameright doc mcp-fresh --form setup
gameright doc mcp-fresh --form walk
gameright doc mcp-fresh --form setup --refresh
```

A stale serve — the checkout is behind `origin/main` — is
refused, or fast-forwarded when `--refresh` is set, and the
line names which. A refresh does not change the process
already attached; that process still carries the code it
started with until it is started from the refreshed tree
and read again. A version that was not read, or a distance
that was not read, is a refusal. An install with no checkout
behind it may proceed once its provenance has been read.
`--server` names another build's server, as
`gameright doc mcp-verify` does. The command launches its
own serve.

