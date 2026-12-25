## The local tool workflow

**pc-offload** carries the default tool workflow for a Local / Build
task (issue #1942): the whole-packet first read, the catalogue and MCP
commands that replace tree inventories, bounded summary reads instead
of raw `_logs/`, the staged one-off script runner, and isolated image
review. Its runner habits stand in `protocol/pc-offload.md`. It ships
unmeasured: a deliberate standalone, named here.
