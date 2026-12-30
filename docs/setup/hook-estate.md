# The hook estate — the runtime hooks, carried in the repos

Status: current
Read when: setting up a machine's Muse runtime, or
standing a hook up

Part of [setup](setup.md). The house's Muse runtime
runs on hooks: small definitions and scripts standing in
a home's `~/hooks/` that the runtime polls, waking a desk
chat when the surface a hook reads moves — the desk wake
hooks that carry the signal layer's wakes into the desk
chats, the boot-recovery hook that restores the signal
deployment after a VM replacement, the friction and
size-sweep couriers, the GPU lane's guards, and the rest
of the standing set.

The estate once lived only on one VM, unrecorded in any
repo. That invisibility is the mechanism that let six of
its members outlive the system they read (the journal's
readers, GR #2897's population): a census of the repos
cannot find what stands only in a home directory, and the
deaths announced nothing because every reader failed
silent by design. The Author's ruling (2026-12-30,
GR #2903): the hooks are included and documented as part
of the setup process for Muse in the repos.

## The carried set and the act

The estate stands as data in gameright-core —
`data/hook-estate/` — the one distribution every install
carries: the standing definitions, their scripts, and
the archived records, with its `estate.md` naming every
member (its purpose, the surface it reads, its failure
form, its owning card, its standing, and the disposition
of every retired member). The setup act is:

```
gameright setup hook-estate            # install into ~/hooks/
gameright setup hook-estate --check    # the drift read; writes nothing
gameright setup hook-estate --force    # restate a differing file
gameright setup hook-estate --uninstall
```

`--home` names the home to act on (default: the user's
home). The install writes every carried file in its
standing form; a standing file that differs from the
carried one refuses the install in plain words and
nothing is written — `--force` restates it from the
carried copy. The check reads the standing estate back:
every divergence named, and a file standing on the
machine that the carried set does not name reported as
**unrecorded**. A definition is read with its runtime
bookkeeping stamps (`created_at_ms`, `updated_at_ms`)
set aside — the runtime restamps them by its own acts;
scripts are read byte-for-byte.

The duty travels with the act: **a hook added or changed
on a machine is restated into the package in the same
act** — its definition and script copied into
`data/hook-estate/`, its row added to `estate.md` — so
the check's clean read is the estate's standing form,
and a readers-census (GR #2902's form) walking the repos
finds the estate because the estate stands in them.

Not carried: hook state (cursors, fired sets), hook
logs, and the runtime itself. A fresh stand seeds its
state by the hooks' own forms. A retired hook is not
deleted from the record: its definition moves to the
estate's archive leg with its ground stated in
`estate.md` (the heartbeat's archived record names the
Author's 2026-12-18 removal ruling, and stands as a
record only — no heartbeat hook is installed from it),
or — where the retirement's act removes the definition
outright, as GR #2897 retired wiring-fired and
orchestrator-first-movement — its script stands in the
set's scripts as a record with its ground and its ask's
carrier stated beside it.

Two runtime behaviors shape the estate's standing
forms, and the setup act carries them as they stand:
the runtime invokes hook scripts with `$0` = bash, so a
script keys its identity off the runtime's
`HATCH_HOOK_ID`, never its own filename; and an update
to a hook versions its script into a `-2` file
(`hooks.update`), which is why the staffing family's
generic script stands under four `-2` names.

## The estate, per surface kind

The estate is a Muse runtime estate, and it is
VM-resident: its hooks are polled by the Muse runtime
on the machine whose `~/hooks/` they stand in, and
their wakes are delivered into that machine's Muse
chats. What each surface kind's setup carries:

- **The Muse desks** (Local, the house VM) carry the
  estate whole: the setup act above is part of standing
  a Muse machine up, beside [install.md](../install.md)'s
  read-back and `gameright prove deps`. The desks' wake
  hops, the boot recovery, and the couriers are theirs.
- **Grok CLI** (Local, its own machine) is not a Muse
  surface and cannot run Muse hook definitions. It
  sets up through `gameright signal setup`'s printed
  steps ([signal-grok-cli-setup.md](../signal-grok-cli-setup.md)),
  standing its own chain up or joining one; its chain's
  consumers on its own machine are its equivalent.
  Nothing of this estate is missing to it: the wake hops
  deliver into Muse chats, which are not its chats, and
  layer events addressed to the desks are carried by the
  VM-resident consumers and the re-pointed wake hooks.
- **Grok Bot** (Cloud) enrols through its self-setup
  bundle ([signal-grok-self-setup.md](../signal-grok-self-setup.md))
  with a GitHub App sign-in and a verifier; it has no
  disk and no store a driver can read, so it structurally
  cannot run VM-local hooks. Its routing stands in its
  own walk: its wake back is its platform's (PR comments,
  CI results), and its house route is publish and read
  through the serve — the signal layer is Bot's
  hook-equivalent, and it already stands.
- **Grok Build** (Cloud) is the same shape in the
  cloud-oidc form ([signal-grok-build-setup.md](../signal-grok-build-setup.md)):
  hosted runs from a fresh clone, no database reach, its
  wake back its platform's. Nothing in the house polls
  for it, and it polls for nothing.

No hook-equivalents are built for the cloud surfaces: a
cloud equivalent would be a second wake system polling
the same layer those surfaces already publish and read
through — a duplicate route. What the estate does **on
their behalf** on the VM — the staffing wakes routing to
desks, the boot recovery restoring the deployment their
serve runs in, the consumers carrying their deliveries —
is the VM-resident Muse surfaces' to run, and this page
is where a setting-up surface of any kind reads that it
stands, who owns it, and how its own work routes without
carrying it.

| Job | Open |
| --- | --- |
| The carried set and its index | gameright-core's `data/hook-estate/` (`estate.md`) |
| The wake hop's re-pointing | GR #2897 (the hooks' reads are its course, not this page's) |
| Retirements census their readers | GR #2902 |
