## The `about` commands

Every group carries a per-group `about` command
(`gameright look about`, `gameright prove about`, …), which describes
its group and lists the group's commands from the registry. The full,
generated list lives in the [catalog](../../generated/catalog.md).

The listing serves three forms. The default is the index: the group's
name and purpose, then one line per command — its name and the
one-line purpose the job index (generated/jobs.md) carries for it —
closing with a pointer to the whole form. `gameright <group> about
<name>` serves one command's full text, the standing prose line the
whole form carries for it. `gameright <group> about --all` serves the
whole listing: every command's full text and, for the status group,
the design/status.yaml worked example the listing has always carried.
