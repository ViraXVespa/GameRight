# Rendering a status report from the packet
Skill: render-status-report
Version: 6
Applies when: a status report is owed for a hub — the watched repos' movement since the last report must be rendered from the packet machinery, not from memory or re-derivation
Summary: Produce a hub's status report from the packet machinery, under the requester profile its commissioning names — one run, its window spent exactly once, every line carrying the packet's provenance, gaps named as gaps, the tool section's version sentence riding it.
Routes: local, cloud

Address: `status.report` — resolve it (`gameright look route --job status.report`) only on FAIL or for a flag; its packet stands at `status.packet`.

One run, one report: a packet run advances the requester's watermarks, so its window exists exactly once — never run it speculatively, nor twice for one report: the second run re-windows the deltas and the first window is gone. A `--dry-run` writes and moves nothing: a preview, never a report.

1. Stand in the watching tree (or pass `--root`): the tree whose `design/status.yaml` declares the watch. Read that config: it names the repo pool, the output mode (`mode:`), the roadmap read source (`read:`), and the requester profiles — and designates none of them for a report. The report runs under the profile its commissioning names, passed as `--requester <profile>` — a commissioning that names none runs under `default`, never a guessed one: each requester keeps its own watermarks, so another profile's run consumes its window, not the report's.
<!-- gameright-setting:status_mode:rolling:start -->
The packet file a run writes is `status-packet.json` in the watching tree.
<!-- gameright-setting:status_mode:rolling:end -->
<!-- gameright-setting:status_mode:archive:start -->
The packet file a run writes is the stamped file under `status-packets/`, named for the requester and the run's UTC moment.
<!-- gameright-setting:status_mode:archive:end -->
<!-- gameright-setting:status_route:packet:start -->
2. Run it once: `gameright status packet --requester <profile>`. A malformed config and an empty pool refuse in plain words before anything is written: deliver the refusal, never a report over an empty universe. A repo whose read fails holds its watermark; its section says `read: failed` with the problem: carry it into the report as a named gap, never as zero movement.
3. Write the report from this run's packet — the file it just wrote — and from nothing else, with one companion: the run's printed summary, step 5's source for the tool sentence. A packet file standing when you arrive is an earlier run's window — never present its period as this one.
4. Carry the packet's provenance into the report: each repo's `window` (the `since`/`until` it covers), the roadmap's source as its section names it (a checkout in its rendered forms — `<branch>@<head sha>`, `detached@<head sha>`, `unversioned`, `provenance unknown` — the branch and detached forms carrying `clean` or `roadmap file has uncommitted changes` when the file's state was probed, no state word when not, or the GitHub copy's ref and blob sha), and the derivation state — a `source-state` roadmap is UNMEASURED against the board, and the report says so beside its figures. The clocks are the packet's own (`clocks.deadline`, `clocks.since_last_report`), never recomputed. A first run is a baseline: snapshot, empty deltas; say baseline and invent no movement.
5. The tool section rides the report: the sentence the run printed in its summary — the running `gameright` version against the published one (the packet's `tool` section carries the fact as data, not the sentence) — stands in the report as printed. An `unknown` state names the distance unknown — never zero; never drop the sentence.
<!-- gameright-setting:status_route:packet:end -->
<!-- gameright-setting:status_route:wired:start -->
2. Run the wired route: `gameright status report --requester <profile>`. The tree wires the report — its config declares a checkpoint for the watch — and the command is the whole route: it runs the packet itself and renders the fixed template, from the fresh packet and the checkpoint's Active Work block; the bullets file, where one is declared, is the only hand-written input — without one the render carries none. Never run a packet run of your own beside it: the forbidden second run. Deliver what the run produced; where a step refused or failed, deliver that naming, not a report.
<!-- gameright-setting:status_route:wired:end -->
