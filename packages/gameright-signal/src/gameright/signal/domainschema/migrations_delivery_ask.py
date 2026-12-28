from __future__ import annotations


#: This migration's place in the carried-forward
#: tail (GR #2207's ledger, entry 14; built by
#: GR #2468): the tail composes by discovery in
#: declared landing order — migrations.py reads
#: every `migrations_*` module's ORDER and
#: STATEMENTS — so a migration landing births
#: its own module stating the next order and
#: touches no composition.
ORDER = 9

#: This fragment stands at order 9: order 8
#: stands taken by the delivery-sender fragment
#: (GR #2271, slice 1), which landed while this
#: course was in flight — the tail composes in
#: declared order, both substances whole.
#:
#: The delivery's ask (GR #2448): the deliveries
#: table gains the ask column the fresh schema's
#: records part carries — what the delivery asks
#: its addressed surface to take up, in plain
#: words. NULL carries the notice form, a
#: delivery that asks for nothing and is filed
#: quietly by design; standing rows stand
#: ask-less as history, so the carried-forward
#: form adds the column and backfills nothing.
#: On a fresh database the column stands by the
#: schema's own statement and this changes
#: nothing.
STATEMENTS: tuple[str, ...] = (
    "ALTER TABLE deliveries"
    " ADD COLUMN IF NOT EXISTS ask TEXT",
)
