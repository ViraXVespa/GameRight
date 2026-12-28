from __future__ import annotations


#: This migration's place in the carried-forward
#: tail (GR #2207's ledger, entry 14; built by
#: GR #2468): the tail composes by discovery in
#: declared landing order — migrations.py reads
#: every `migrations_*` module's ORDER and
#: STATEMENTS — so a migration landing births
#: its own module stating the next order and
#: touches no composition.
ORDER = 5

#: The observed finish's domain notice (GR #2180), in
#: the presentation trigger's own idiom: a row-level
#: trigger on surface_observations, firing only for
#: the finished kind, carrying the domain channel's
#: stated payload (the table, the row's id, the row's
#: natural name — a key, never the record). The
#: Monitor's sink lands an observed finish with no
#: domain write beside it, and the refill loop stands
#: on the domain channel alone; this trigger is the
#: wake that joins the two, narrow by construction —
#: finishes are rare, and a re-derived finish whose
#: row already stands (the sink's ON CONFLICT) fires
#: no second notice. On a fresh database the trigger
#: stands by this same statement and changes nothing.
STATEMENTS: tuple[str, ...] = (
    """CREATE OR REPLACE FUNCTION
    domain_observed_finish_notify()
RETURNS trigger AS $$
BEGIN
    PERFORM pg_notify('gameright_domain',
        '{"id":' || NEW.id::text || ',"key":'
        || to_json(NEW.worker)::text
        || ',"table":"surface_observations"}');
    RETURN NULL;
END;
$$ LANGUAGE plpgsql""",
    "DROP TRIGGER IF EXISTS domain_observed_finish_notify"
    " ON surface_observations",
    """CREATE TRIGGER domain_observed_finish_notify
AFTER INSERT ON surface_observations
FOR EACH ROW WHEN (NEW.kind = 'finished')
EXECUTE FUNCTION domain_observed_finish_notify()""",
)
