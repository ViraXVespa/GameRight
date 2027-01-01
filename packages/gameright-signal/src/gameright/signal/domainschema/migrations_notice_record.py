from __future__ import annotations


#: This migration's place in the carried-forward
#: tail (GR #2207's ledger): the tail composes by
#: discovery in declared landing order —
#: migrations.py reads every `migrations_*`
#: module's ORDER and STATEMENTS — so a migration
#: landing births its own module stating the next
#: order and touches no composition.
ORDER = 15

#: The notices record's firing form (GR #3027, the
#: SQL Design desk's verdict: capture at the firing,
#: in the firing's transaction, through one
#: recording function per schema). `record_notice`
#: is the layer's one recording function: it writes
#: the notice's row — channel as fired, payload as
#: fired, the moment stamped by the write with
#: clock_timestamp() — and fires pg_notify, in the
#: caller's transaction, so the row and the notice
#: commit together or neither does and the record
#: holds exactly the delivered notices. Every
#: notify site in the layer calls it where it fired
#: pg_notify before: the writers' notice loops, the
#: consumers that write wakes of their own, the
#: ingress and owner-note writes, and the schema's
#: own trigger functions — the three standing below
#: restated whole in this migration's later place,
#: their payloads unchanged, their firing routed
#: through the recording function. The design
#: schema keeps its own record and its own
#: recording function, under its own jurisdiction;
#: the page's read composes the two.
STATEMENTS: tuple[str, ...] = (
    """CREATE OR REPLACE FUNCTION
    record_notice(channel TEXT, payload TEXT)
RETURNS void AS $$
BEGIN
    INSERT INTO notices (channel, payload, fired_at)
    VALUES (channel, payload, clock_timestamp());
    PERFORM pg_notify(channel, payload);
END;
$$ LANGUAGE plpgsql""",
    """CREATE OR REPLACE FUNCTION
    domain_delivery_notify()
RETURNS trigger AS $$
BEGIN
    PERFORM record_notice('gameright_domain',
        '{"id":' || NEW.id::text || ',"key":'
        || to_json(NEW.desk)::text
        || ',"table":"deliveries"}');
    RETURN NULL;
END;
$$ LANGUAGE plpgsql""",
    """CREATE OR REPLACE FUNCTION
    domain_desk_queue_notify()
RETURNS trigger AS $$
BEGIN
    PERFORM record_notice('gameright_domain',
        '{"id":' || NEW.id::text || ',"key":'
        || to_json(NEW.desk)::text
        || ',"table":"desk_queue"}');
    RETURN NULL;
END;
$$ LANGUAGE plpgsql""",
    """CREATE OR REPLACE FUNCTION
    domain_observed_finish_notify()
RETURNS trigger AS $$
BEGIN
    PERFORM record_notice('gameright_domain',
        '{"id":' || NEW.id::text || ',"key":'
        || to_json(NEW.worker)::text
        || ',"table":"surface_observations"}');
    RETURN NULL;
END;
$$ LANGUAGE plpgsql""",
)
