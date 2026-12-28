## Install

```
pip install --upgrade gameright-look gameright-prove gameright-doc \
            gameright-media gameright-img
```

`gameright-core` comes with any of them — it is the foundation
every toolset stands on — so the line above is the whole
install: a working `gameright` CLI (alias `gr`) whose surface
is exactly the generic groups. Matched versions are the
supported configuration; the distributions share one unified
version line. See [install.md](../install.md) for the full and
from-checkout shapes.

Machine expectations beyond pip: **Python 3.11+** and **git**
(everything needs them). **ffmpeg/ffprobe** if you install
`gameright-media` — its clip commands shell out to them. The
image library's Python deps (numpy, OpenCV, Pillow) are
declared in `gameright-img`'s own pyproject and install with
it. Nothing on this path needs a Godot binary, a display, or
an engine install of any kind.

The platform itself is an expectation this path states
plainly: the toolsets run on **Windows, Linux and macOS**,
and Windows is a stated platform, not an afterthought —
the console script resolves by its Windows name, declared
command lines split by the Windows argv grammar, and a tree
records its platform as a declared fact its generated CI
follows (setup.md, "The platform fact", states the record
and what reads it).
