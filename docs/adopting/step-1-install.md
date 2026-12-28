## Step 1 (simple): install, and pass the deps gate

Install per [install.md](../install.md) — the metapackage
(`pip install --upgrade gameright`) or only the toolsets you
need. Install the latest published release: GameRight is
latest-always, and the route's commands carry `--upgrade`
because a plain install against an older installed
GameRight changes nothing while reporting success; after
installing, `gameright setup install-check` reads the
install back and refuses a stale one in plain words.
Pinning is a project's
own opt-in — a project may pin the version it uses, as its
own choice; it is never a requirement and never the default
path. Run `gameright --version` and
record the version you installed in the setup record: the
resolved version is what is reported. GameRight is
installed tooling: the game repo carries no copy of it.

Then finish the machine setup ([setup.md](../setup.md)):

```
gameright prove deps
```

`prove deps` reads GameRight's **own** dependency manifests —
declared per toolset, each bundled inside its installed package.
It aggregates the manifests of the toolsets you actually installed
and prints one line per external program that install needs (on a
full install: Python, git, ffmpeg/ffprobe, Godot 4, Tesseract, and
the optional ones), found with its version and location or
`MISSING` with how to get it, and fails while any required program
is absent. A generic-only install is judged on the generic
toolsets' deps alone — Godot is not in its universe. Your project
may also carry a manifest of its own — a deps declaration at its root,
declaring the machine facts no toolset knows (a program your own
workflow shells out to, a shared dep your tree needs required
rather than optional) — and `prove deps` run in the tree judges
that carried manifest too, merged with the toolsets' declarations
under the same agreement rules. Setup is finished when it says
`RESULT PASS`.

**Payoff:** a working CLI and a machine provably set up.
**Cost:** one install, plus any missing programs the gate
names.
