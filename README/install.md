## Install

```
pip install --upgrade gameright          # everything, incl. the Godot toolsets
pip install --upgrade gameright-look gameright-prove gameright-doc \
            gameright-media gameright-img
                               # generic toolsets only — the portable
                               # path, for any engine (core comes with them)
```

All ten distributions are live on
[PyPI](https://pypi.org/project/gameright/), on the one
unified version line (the badge at the top shows the current
release); the metapackage pins the other nine at the
exact version, so the umbrella install is one tested combination.
Install into a virtual environment that belongs to the
project — [docs/install.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/install.md) states the
environment rule and the pick-and-choose details. The generic path on a
non-Godot project has its own page:
[docs/non-godot.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/non-godot.md).
