## Loading a skill

```sh
gameright doc skills                    # list the bundled skills
gameright doc skills oversized-files    # print one, whole
gameright doc skills --route web        # list only the skills serving web
gameright doc skills oversized-files --route web   # print its web form
gameright doc skills oversized-files --operator human   # print it for a human operator
```

The list names each skill, its version, the routes it
serves, and the line that says when it applies. Printing a
skill gives its full text — skills are sized to print
entire inside the tool contract's stdout budget, never
truncated. The same surface is on the MCP server as the
`skills` op of the `gameright_doc` root (read-only), so an
agent attached over MCP discovers it through `orient` like
every other op.
