## Configuring the watch

`design/status.yaml` is written in the routes.yaml subset — block
style, two-space indents, no YAML library involved:

```yaml
requesters:
  hub:
```

This is the same example `gameright status about` prints, from
the one copy the tool itself carries; a test runs it through the
config parser, so the block cannot drift from the shape the tool
accepts. (The example declares the hub profile alone: what a
profile may declare — its mode, its read, and its pool, the
pool as a flow list on a single line, which the parser
carries, never folded over two lines — stands in words in the
key list below, and the worked config further down carries a
profile's full shape. The example declares no top-level
`repos:` pool either; that shape stands in words there too.)

A tree that reads roadmaps from local checkouts declares them
under `checkouts:` — a map of repo to the checkout's path, an
entry for any repo, watched or not:

```yaml
checkouts:
  acme/widgets: ~/workspace/widgets
```

- `--requester <name>` selects a profile. A name with no saved
  profile still works: it watches the default pool, under its
  own watermarks. `--repo owner/name` (repeatable) overrides the
  pool for one run; `--mode` overrides the output mode; `--read`
  overrides the roadmap read source for one run.
- A malformed config is a plain-words refusal before anything is
  written, and an empty pool refuses too — the tool never reports
  success over an empty universe.
