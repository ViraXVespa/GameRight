## 1. Install the toolsets on the machines that do the work

GameRight is installed tooling, not vendored code: the game
repo does not carry a copy of it. Install the metapackage, or
the toolsets the project uses, per [install.md](../install.md).
Install the latest published release: GameRight is
latest-always, and the default path installs the current
release and updates automatically. A project may pin the
version it uses as its own opt-in; pinning is never a
requirement. The version a machine runs is the
one its setup record reports (`gameright --version`).

Then finish the machine setup: the tools shell out to external
programs (Godot 4, ffmpeg, Tesseract, …) declared in
GameRight's deps declaration. [setup.md](../setup.md) covers it; the
gate is `gameright prove deps`, which fails while any required
dep is missing.
