# Harbourmaster

A small harbour-management game (Godot 4, GL Compatibility).
Ships berth at the harbour, book cargo against the hold's
capacity, and settle their accounts at the ledger; the harbour
board shows the manifest, the ledger, the tide table — and, when
the harbour clock completes a full watch and the storm event
fires, the storm board.

Layout:

- `scripts/harbour/` — berths and the storm watch (pure logic)
- `scripts/cargo/` — the cargo manifest and its capacity (pure logic)
- `scripts/ledger/` — harbour accounts and fees (pure logic)
- `scripts/ui/` — the harbour board and its modes
- `tools/shot_driver.gd` — the shot-session driver (inert unless
  launched with `--gameright-shot-*` arguments)
- `tools/check_boot.gd` — the project's own boot check
- `tools/data/shot-flows/` — the shot flows and the UI-state
  declarations the harness reads
- `design/code-map.md` — the map of the areas above
