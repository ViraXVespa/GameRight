# MCP from a checkout

For someone working on GameRight itself. The server has to be
this checkout, not the package published on PyPI. The
published install and the host-neutral registration are
[mcp.md](mcp.md). Grok Build's project file is
[grok-build.md](../protocol/grok-build.md).

## Install this tree

`pip install -e .` from the repo root does not install this
tree's toolsets. The root project is a metapackage: it
depends on each toolset at a published pin, and it ships no
code of its own. An editable install of the root alone still
fetches those pins from PyPI.

Install every distribution in the checkout as editable, the
toolsets and then the metapackage, so the entry points
resolve to this tree:

```
python -m pip install -e ./packages/gameright-core -e ./packages/gameright-doc -e ./packages/gameright-look -e ./packages/gameright-prove -e ./packages/gameright-media -e ./packages/gameright-img -e ./packages/gameright-godot -e ./packages/gameright-godot-shot -e ./packages/gameright-signal -e .
```

Pull to refresh. An editable install follows the files it
was pointed at. Run the same command again when a
`pyproject.toml` dependency changes.

## How this differs from the PyPI form

The PyPI form installs the published package and runs
`gameright doc mcp` from that install. This form runs:

```
python -m gameright doc mcp
```

`python` is the interpreter that received the editable
install above. That command loads this tree. There is no
second copy of the repo.

Grok Build records that command in `.grok/config.toml`. The
file is on [grok-build.md](../protocol/grok-build.md). Any other host
uses the same command in the entry [mcp.md](mcp.md)
describes.

## Prove it is this checkout

A matching version is not enough. The published package can
carry the same version.

The import path sits inside the checkout:

```
python -c "import gameright.core; print(gameright.core.__file__)"
```

The printed file is
`packages/gameright-core/src/gameright/core/__init__.py`
under this clone. A path in `site-packages` that is not this
tree is some other install.

Then launch the same command the host will launch, and
judge it against this tree:

```
python -m gameright doc mcp-verify --root . --server "python -m gameright doc mcp"
```

A pass says the served surface is this tree's surface.
Name `--server`, because the default looks for a
`gameright` executable beside the interpreter, and the
command above is `python -m`.

Currency is a separate question. `gameright doc mcp-fresh --form setup`
reads this checkout's head against origin/main and refuses
when it is behind, or fast-forwards it with `--refresh`,
and says which. Do not work on a version that read did not
return.

## Token

Board commands the server dispatches use the `gh` login on
the machine. Do not put a token in the server's
environment, in the repo, or in a chat. Where a deployment
needs its own token, that step is
[GR #1586](https://github.com/ViraXVespa/GameRight/issues/1586).
This page never carries a value.
