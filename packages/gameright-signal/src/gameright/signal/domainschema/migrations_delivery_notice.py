from __future__ import annotations


#: This migration's place in the carried-forward
#: tail (GR #2207's ledger, entry 14; built by
#: GR #2468): the tail composes by discovery in
#: declared landing order — migrations.py reads
#: every `migrations_*` module's ORDER and
#: STATEMENTS — so a migration landing births
#: its own module stating the next order and
#: touches no composition.
ORDER = 6

#: The desk outbox's domain notice (GR #2256), in the
#: observed-finish trigger's form: a row-level trigger
#: on deliveries, firing for an insert, carrying the
#: domain channel's stated payload. The key is the
#: desk. An acknowledgement is an update and fires no
#: second notice. On a fresh database the trigger
#: stands by this same statement and changes nothing.
STATEMENTS: tuple[str, ...] = (
    """CREATE OR REPLACE FUNCTION
    domain_delivery_notify()
RETURNS trigger AS $$
BEGIN
    PERFORM pg_notify('gameright_domain',
        '{"id":' || NEW.id::text || ',"key":'
        || to_json(NEW.desk)::text
        || ',"table":"deliveries"}');
    RETURN NULL;
END;
$$ LANGUAGE plpgsql""",
    "DROP TRIGGER IF EXISTS domain_delivery_notify"
    " ON deliveries",
    """CREATE TRIGGER domain_delivery_notify
AFTER INSERT ON deliveries
FOR EACH ROW
EXECUTE FUNCTION domain_delivery_notify()""",
)
