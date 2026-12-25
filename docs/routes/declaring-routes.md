## Declaring a project's routes

A project declares the routes its agents use in
`design/routes.yaml`, under the boot section — the same
file whose doors carry the tree's jobs, each job naming a
part of its door's system and the doc that carries it, with
`door.job` the address the tools resolve. A preset
is an empty entry under its name; a custom route declares
its four values; a name must be a slug (lowercase words
joined by dashes):

```yaml
boot:
  routes:
    local:
    cloud:
    review-tablet:
      reach: none
      code: emit
      execution: none
      persistence: session
```

A preset takes no capability lines of its own — its vector
is fixed. To vary a preset's capabilities, declare a custom
route under another name. The read renders what a tree
declares, and refuses a declaration outside the model in
plain words (an unknown capability, a value outside its
set, a route that is neither a preset nor a full vector):

```sh
gameright doc routes            # render the declaration
gameright doc routes --root .   # …in a named tree
```

The same read is the `routes` op of the MCP `gameright_doc`
root (read-only).
