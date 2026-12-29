from __future__ import annotations


#: This migration's place in the carried-forward
#: tail (GR #2207's ledger, entry 14; built by
#: GR #2468): the tail composes by discovery in
#: declared landing order — migrations.py reads
#: every `migrations_*` module's ORDER and
#: STATEMENTS — so a migration landing births
#: its own module stating the next order and
#: touches no composition. This fragment stands
#: at 11: the address fragment (GR #2271, slice
#: 2) landed at 10, and the later lander takes
#: the next free order at its landing.
ORDER = 11

#: The opening's two standings (GR #2534, leg
#: 2's write leg), carried onto a schema that
#: already stands: the pull request row's draft
#: standing, armed standing, and the instant the
#: armed standing was last read standing, in the
#: ensure's idempotent form — the columns added
#: where they stand absent, on the live table
#: and on its history twin both (the twin's
#: closing function names the live row's columns
#: whole, so a column the twin lacks is a
#: function that fails at the first update it
#: closes). On a fresh database the spec already
#: carries the columns and every one of these
#: changes nothing.
STATEMENTS: tuple[str, ...] = (
    "ALTER TABLE pull_requests"
    " ADD COLUMN IF NOT EXISTS draft BOOLEAN",
    "ALTER TABLE pull_requests"
    " ADD COLUMN IF NOT EXISTS armed BOOLEAN",
    "ALTER TABLE pull_requests"
    " ADD COLUMN IF NOT EXISTS armed_at TIMESTAMPTZ",
    "ALTER TABLE pull_requests_history"
    " ADD COLUMN IF NOT EXISTS draft BOOLEAN",
    "ALTER TABLE pull_requests_history"
    " ADD COLUMN IF NOT EXISTS armed BOOLEAN",
    "ALTER TABLE pull_requests_history"
    " ADD COLUMN IF NOT EXISTS armed_at TIMESTAMPTZ",
)
