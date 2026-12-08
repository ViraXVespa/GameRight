# Setup — external deps are required, not optional

Part of [GameRight](../README.md). Machine setup is the other
half of [installing](install.md): the packages come from PyPI,
the programs they shell out to do not.

The tools shell out to external programs, and those programs are part
of the setup, on the same footing as checking out the repo: without
them you get silent test skips and confusing failures instead of
working tools. They are declared once, in [`deps.toml`](../deps.toml) —
what each one is, which commands need it, how it is found, and how to
get it. The required ones today:

- **Python 3.11+** and **git** — the CLI itself, `look changed`, and
  the changelog checks.
- **ffmpeg** and **ffprobe** — `gameright media clip`; the media tests skip
  without them.
- **Godot 4** — the prove gates, `shot capture`/`flow`, and
  `ship export`. Found via `--godot`, `$GODOT_BIN`, PATH, or a pinned
  install under `~/.local/share/godot/`.
- **Tesseract OCR** — `gameright shot ocr` reads shot text with it and
  rates the read; a missing Tesseract fails the command in plain
  words, never a silent skip.

Optional deps (only the named commands degrade): **xvfb-run** for
display-mode runs on headless Linux, **fc-match** (fontconfig) for
caption font lookup, **Pillow** for `media clip mark`, and a desktop
**viewer** (xdg-open / open) for `shot show`.

Setup is finished when the check says so:

```
gameright prove deps
```

It prints one line per declared dep — found (with version and where)
or MISSING with how to get it — and **fails** while any required dep
is absent. Run it after installing, and run it first when a tool
misbehaves on a new machine. CI installs the declared deps it can
(ffmpeg, xvfb, fontconfig, tesseract-ocr, Pillow) before running the test suite, so
dep-backed tests actually run there instead of skipping. CI also
installs the gameright-img package from `packages/gameright-img`
— the imglib library's deps
(numpy, OpenCV, Pillow) stay declared in that package's own
pyproject, per the deps.toml boundary — and runs the package's own
suite, so the OpenCV-backed tests run in CI too.
