## Step 1 — Install GameRight

The signal system ships inside the `gameright`
metapackage. Install it into a virtual environment that
belongs to the work:

```console
$ python3 -m venv .venv
$ source .venv/bin/activate      # Scripts\activate on Windows
$ pip install --upgrade gameright
```

Verify: `gameright --version` answers, and
`gameright signal setup` on its own prints a list of
steps — that printout is the reference form of everything
this walk does the guided way.

Before the next step, read the serve.
`gameright doc mcp-fresh --form walk` names the version it
carries and its distance from landed main: the checkout's
head against origin/main, or the installed build's
provenance where no checkout stands behind the serve. A
stale serve is refused, or refreshed with `--refresh`, and
the line names which. Do not continue on a version that
read did not return.
