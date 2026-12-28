from __future__ import annotations


#: This migration's place in the carried-forward
#: tail (GR #2207's ledger, entry 14; built by
#: GR #2468): the tail composes by discovery in
#: declared landing order — migrations.py reads
#: every `migrations_*` module's ORDER and
#: STATEMENTS — so a migration landing births
#: its own module stating the next order and
#: touches no composition.
ORDER = 7

#: The desk pull-queue's domain notice (GR #2304), in
#: the delivery trigger's form: a row-level trigger on
#: desk_queue, carrying the domain channel's stated
#: payload. The key is the desk. It fires for an insert
#: and for a state change — a stand, a release, a take,
#: a finish each move the desk's picture, and the
#: feeding driver re-reads the queue on the notice, so
#: no narrower firing is owed. A write that leaves the
#: state standing (the take's re-read is a read, not a
#: write) fires nothing. On a fresh database the
#: trigger stands by this same statement and changes
#: nothing.
STATEMENTS: tuple[str, ...] = (
    """CREATE OR REPLACE FUNCTION
    domain_desk_queue_notify()
RETURNS trigger AS $$
BEGIN
    PERFORM pg_notify('gameright_domain',
        '{"id":' || NEW.id::text || ',"key":'
        || to_json(NEW.desk)::text
        || ',"table":"desk_queue"}');
    RETURN NULL;
END;
$$ LANGUAGE plpgsql""",
    "DROP TRIGGER IF EXISTS domain_desk_queue_notify"
    " ON desk_queue",
    """CREATE TRIGGER domain_desk_queue_notify
AFTER INSERT OR UPDATE OF state ON desk_queue
FOR EACH ROW
EXECUTE FUNCTION domain_desk_queue_notify()""",
)
