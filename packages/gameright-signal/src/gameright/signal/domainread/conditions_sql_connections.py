from __future__ import annotations
from .conditions_declare import FIRED, Branch


#: The connection bound (GR #1692): every standing
#: connection the layer holds names itself through
#: its application_name (domainconn's form — the
#: consumers at their listen, the pool at its
#: cycle, the Monitor's sink at its assignment, the
#: serve at its connects), and this branch pictures
#: any name standing over its stated bound, on the
#: layer's own database (the production cluster's
#: working database is the layer's; the branch
#: reads pg_stat_activity scoped to it, so a
#: scratch database's tests picture only their
#: own backends).
#:
#: The bounds state each holder's designed standing
#: set, read off its lifecycle at this build's
#: census: a WakeReread consumer stands two (its
#: listener and its acting connection, opened at
#: its stand and never re-opened); the pool and
#: the Monitor stand one each; the serve stands
#: one write connection and one refresher, and its
#: reads are per-act transients — closed in the
#: act's finally — so their bound is a concurrency
#: bound, twelve in flight at once, far above any
#: honest burst the page and the desks' reads
#: stand together. The local Grok surface's three
#: deployment scripts stand one each, named at
#: their open in the serve's at-birth form
#: (GR #2383): its egress listener and its feeding
#: driver each hold one connection for life (the
#: feed's per-act connections close in the act and
#: stand unnamed as transients, under the unnamed
#: guard's own exemption), and its Surface Monitor
#: script holds one — named at its open, so the
#: sink's check-first naming keeps the script's
#: name and never stamps "monitor" over it. A count over its bound is
#: accumulation by definition: the holder's own
#: form opens no third (or second, or thirteenth)
#: standing connection, so the excess is a leak
#: path the census has not named, standing visible
#: while it forms — the 2026-12-21 specimen (98 of
#: 100 slots, the pile invisible until the
#: database refused opens) is the shape this
#: branch exists to picture first.
_CONNECTION_BOUNDS = {
    "consumer-router": 2,
    "consumer-reconciler": 2,
    "consumer-wiring": 2,
    "consumer-course": 2,
    "consumer-disposal": 2,
    "consumer-landing": 2,
    "consumer-refill": 2,
    "consumer-revival": 2,
    "consumer-ownernotes": 2,
    # The verification sweeps' crank (GR #1579,
    # slice 3): a WakeReread consumer in the same
    # form — its listener and its acting connection.
    "consumer-verification-sweep": 2,
    # The verification assignment's crank (GR
    # #1579, slice 4): the same form again — its
    # listener and its acting connection.
    "consumer-verification-assignment": 2,
    "monitor": 1,
    "pool": 1,
    "serve-write": 1,
    "serve-refresh": 1,
    "serve-read": 12,
    "grok-cli-monitor": 1,
    "grok-cli-egress": 1,
    "grok-cli-feed": 1,
}


#: The unnamed guards, the specimen's own shape:
#: a connection that stands unnamed on the layer's
#: database past a quarter hour is no transient —
#: a command act lives seconds — so a standing
#: unnamed set over two is a pile, or a consumer
#: whose naming has failed, and either way it
#: names itself here. (A single consumer whose
#: naming reverted stands at two unnamed and
#: stays under this guard by design: its own
#: bound cannot see it either, and the total
#: ceiling below is the backstop that pictures
#: the class whole.) The ceiling stands at 60 of
#: max_connections' 100: the designed standing
#: set is 21, honest transients stand in single
#: digits, and a picture at 60 leaves forty slots
#: of refusal headroom named in the ground.
_UNNAMED_STANDING_SECONDS = 900
_UNNAMED_STANDING_MAX = 2
_TOTAL_STANDING_MAX = 60


def _connections_branch(bounds=None,
                        unnamed_seconds=None,
                        unnamed_max=None,
                        total_max=None) -> str:
    """The branch's SQL, built from the stated
    constants — interpolated at import in the
    cycle branch's form, never a hand-copied copy
    in the SQL that could drift from them. The
    parameters stand for the tests, which scale
    the unnamed age to their span; production
    reads the module's own values."""
    bounds = _CONNECTION_BOUNDS if bounds is None else bounds
    unnamed_seconds = (_UNNAMED_STANDING_SECONDS
                       if unnamed_seconds is None
                       else unnamed_seconds)
    unnamed_max = (_UNNAMED_STANDING_MAX
                   if unnamed_max is None else unnamed_max)
    total_max = (_TOTAL_STANDING_MAX
                 if total_max is None else total_max)
    legs = []
    for name, bound in bounds.items():
        legs.append(
            "SELECT 'consumer-connection-bound',"
            " 'pg_stat_activity',\n"
            "       min(a.pid), '" + name + "',\n"
            "       'the connection holder " + name
            + " stands at '\n"
            "       || count(*)::text || ' connections"
            " on the layer''s database against its"
            " stated bound of " + str(bound) + " —"
            " its lifecycle opens no more; the excess"
            " is accumulation standing visible while"
            " it forms (GR #1692)',\n"
            "       min(a.backend_start)\n"
            "FROM pg_stat_activity a\n"
            "WHERE a.datname = current_database()\n"
            "  AND a.application_name = '" + name + "'\n"
            "GROUP BY a.application_name\n"
            "HAVING count(*) > " + str(bound))
    legs.append(
        "SELECT 'consumer-connection-bound',"
        " 'pg_stat_activity',\n"
        "       min(a.pid), 'unnamed',\n"
        "       'connections stand unnamed on the"
        " layer''s database past "
        + str(unnamed_seconds) + " seconds: '\n"
        "       || count(*)::text || ' of them, the"
        " oldest standing since '\n"
        "       || min(a.backend_start)::text || ' —"
        " no transient lives so long; the set is a"
        " pile, or a holder whose naming has failed"
        " (GR #1692)',\n"
        "       min(a.backend_start)\n"
        "FROM pg_stat_activity a\n"
        "WHERE a.datname = current_database()\n"
        "  AND coalesce(a.application_name, '') = ''\n"
        "  AND a.backend_start < clock_timestamp()"
        " - interval '" + str(unnamed_seconds)
        + " seconds'\n"
        "HAVING count(*) > " + str(unnamed_max))
    legs.append(
        "SELECT 'consumer-connection-bound',"
        " 'pg_stat_activity',\n"
        "       min(a.pid), 'all connections',\n"
        "       'the layer''s database stands at '\n"
        "       || count(*)::text || ' client"
        " connections against the ceiling of "
        + str(total_max) + " (max_connections '\n"
        "       || (SELECT setting FROM pg_settings"
        " WHERE name = 'max_connections') || ') —"
        " the designed standing set is 21 and honest"
        " transients stand in single digits; the"
        " excess is the pile the bound stands"
        " against (GR #1692)',\n"
        "       min(a.backend_start)\n"
        "FROM pg_stat_activity a\n"
        "WHERE a.datname = current_database()\n"
        "HAVING count(*) > " + str(total_max))
    return "\nUNION ALL\n".join(legs)


#: The branch as the view carries it, built from
#: the module's own constants at import.
_CONNECTIONS_BRANCH = _connections_branch()


#: This module's declaration (GR #2356): the
#: connection bound's kind and posture, stated
#: once here; the composition in conditions_sql
#: discovers it, and the reconciler's firing set
#: composes from it.
BRANCHES = (
    Branch("consumer-connection-bound", _CONNECTIONS_BRANCH,
           FIRED),
)
