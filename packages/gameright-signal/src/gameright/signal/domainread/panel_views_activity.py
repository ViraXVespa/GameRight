from __future__ import annotations


#: The surface-activity view (GR #2753): one row per
#: (surface, instance, route) carrying the route's
#: standing in the layer — whether the layer records
#: the route at all, how many acts stand, the last
#: act's moment, and (for the deliveries-ack route)
#: how many addressed rows still stand undelivered.
#:
#: The derivation, route by route, from the tables
#: that already stand:
#:
#: - observations: ``surface_observations``. The
#:   serve stamps the verified surface into the
#:   write, and the source key's standing form opens
#:   with that surface's key; a persona's acts stand
#:   under its host's prefix with the persona named
#:   in the key's second segment, so the host's row
#:   and the persona's instance row both count them.
#: - deliveries-ack: ``deliveries`` rows addressed
#:   to the surface with ``delivered_at`` standing,
#:   in the layer's two address forms: the direct
#:   form (the addressee naming the surface's key
#:   or one of its persona keys) and the desk form
#:   the standing population mostly stands in (the
#:   addressee empty, the desk naming a desk the
#:   surface or its personas carry — a persona
#:   desk shared by the host's personas attributes
#:   to the host at its own instance, the split
#:   being no surface's to derive). ``pending``
#:   counts the addressed rows still undelivered,
#:   stated beside the ack because an unacked
#:   delivery standing is the shape a footprint
#:   question asks about first.
#: - deliveries-written: ``deliveries`` rows whose
#:   sender names the surface's key or a persona
#:   key — a surface's delivery writes, the reply
#:   leg among them.
#: - publish, deliveries-read, claims-read and
#:   state-read: ``serve_access`` (GR #2760) — the
#:   serve's own access record, one row per
#:   verified act naming the route, the presenting
#:   surface's verified key and the moment, the
#:   publication's event type carried as the row's
#:   detail: the publisher stamp stands on the
#:   publication's own record there. These routes
#:   stood ``recorded = false`` until that record
#:   landed — the layer recorded the acts a
#:   publication writes but not their publisher,
#:   and kept no record of a serve read at all;
#:   the view stated the fact as a row, never as a
#:   zero, and the cure was GR #2760's card. The
#:   counts stand from the record's adoption
#:   forward: no backfill stands, because a
#:   backfill would fabricate a record the layer
#:   never kept.
#:
#: The instance grain: an act attributed to a
#: persona stands under its host surface with the
#: persona's key as its instance; every other act
#: carries the surface's own key. One instance per
#: kind stands today; the grain is the field the
#: instance design (GR #2743) fills when it lands,
#: and the view's shape does not change then.
#:
#: No state stands on the base tables for this
#: read; the view is the derivation's only home,
#: as standing_chains is for the chain record.
_PANEL_VIEW_PART_6 = (
    (
        "standing_surface_activity",
        """CREATE OR REPLACE VIEW standing_surface_activity AS
WITH instances AS (
    SELECT key AS surface, key AS instance
    FROM surfaces WHERE shape <> 'persona'
    UNION ALL
    SELECT host AS surface, key AS instance
    FROM surfaces WHERE shape = 'persona'
),
routes AS (
    SELECT route, recorded
    FROM (VALUES
        ('observations', TRUE),
        ('publish', TRUE),
        ('deliveries-read', TRUE),
        ('deliveries-ack', TRUE),
        ('deliveries-written', TRUE),
        ('claims-read', TRUE),
        ('state-read', TRUE)
    ) AS r(route, recorded)
),
obs AS (
    SELECT s.key AS surface,
           COALESCE(p.key, s.key) AS instance,
           count(*) AS acts,
           max(o.observed_at) AS last_act,
           0::bigint AS pending
    FROM surface_observations o
    JOIN surfaces s
      ON s.key = split_part(o.source_key, ':', 1)
     AND s.shape <> 'persona'
    LEFT JOIN surfaces p
      ON p.shape = 'persona' AND p.host = s.key
     AND p.key = lower(split_part(o.source_key, ':', 2))
    GROUP BY s.key, COALESCE(p.key, s.key)
),
ack AS (
    SELECT a.surface, a.instance,
           count(*) FILTER (
               WHERE a.delivered_at IS NOT NULL) AS acts,
           max(a.delivered_at) AS last_act,
           count(*) FILTER (
               WHERE a.delivered_at IS NULL) AS pending
    FROM (
        SELECT d.delivered_at,
               COALESCE(p.host, sf.key, pd.host,
                        sd.key) AS surface,
               COALESCE(p.key, sf.key, pd.host,
                        sd.key) AS instance
        FROM deliveries d
        LEFT JOIN surfaces p
          ON p.shape = 'persona' AND p.key = d.addressee
        LEFT JOIN surfaces sf
          ON sf.shape <> 'persona' AND sf.key = d.addressee
        LEFT JOIN (
            SELECT DISTINCT desk, host FROM surfaces
            WHERE shape = 'persona'
        ) pd ON pd.desk = d.desk AND d.addressee IS NULL
        LEFT JOIN surfaces sd
          ON sd.shape <> 'persona' AND sd.desk = d.desk
         AND d.addressee IS NULL
    ) a
    WHERE a.surface IS NOT NULL
    GROUP BY a.surface, a.instance
),
written AS (
    SELECT COALESCE(p.host, d.sender) AS surface,
           d.sender AS instance,
           count(*) AS acts,
           max(d.created_at) AS last_act,
           0::bigint AS pending
    FROM deliveries d
    LEFT JOIN surfaces p
      ON p.key = d.sender AND p.shape = 'persona'
    WHERE d.sender IN (SELECT key FROM surfaces)
    GROUP BY COALESCE(p.host, d.sender), d.sender
),
access AS (
    SELECT surface, surface AS instance, route,
           count(*) AS acts,
           max(at) AS last_act,
           0::bigint AS pending
    FROM serve_access
    GROUP BY surface, route
),
acts AS (
    SELECT surface, instance, 'observations' AS route,
           acts, last_act, pending FROM obs
    UNION ALL
    SELECT surface, instance, 'deliveries-ack' AS route,
           acts, last_act, pending FROM ack
    UNION ALL
    SELECT surface, instance, 'deliveries-written' AS route,
           acts, last_act, pending FROM written
    UNION ALL
    SELECT surface, instance, route,
           acts, last_act, pending FROM access
)
SELECT i.surface, i.instance, r.route, r.recorded,
       COALESCE(a.acts, 0) AS acts, a.last_act,
       COALESCE(a.pending, 0) AS pending
FROM instances i
CROSS JOIN routes r
LEFT JOIN acts a
  ON a.surface = i.surface AND a.instance = i.instance
 AND a.route = r.route""",
    ),
    (
        # The enrolment standing (GR #2851; re-grained
        # per instance, rebuild Step 6a, GR #2986): per
        # registry row standing in the enrolment
        # record, the latest row's standing — its
        # standing, the moment the primary record
        # carries, and the source it derived from —
        # overridden by the registry's revocation
        # stamp: a stamped row derives 'revoked'
        # whatever its record says, reporting the
        # stamp's moment, and a host's stamp derives
        # its personas revoked with it (the design's
        # §2). A registry row carrying no enrolment
        # rows derives nothing: enrollment is the act
        # that brings a surface into the derivation.
        # The record itself is the derivation's home;
        # this view is only its current-standing read,
        # as the activity view is the footprint's.
        # The row carries its kind and shape from the
        # registry's own type record (GR #3016): a
        # consumer tells an application from a persona
        # from a deployment instance by the record the
        # registry keeps, never by the key's name —
        # the page listed a deployment instance as a
        # peer surface and a persona twice (its own
        # block and its host's) while the record that
        # could tell them apart never travelled.
        "standing_surface_enrolments",
        """CREATE OR REPLACE VIEW standing_surface_enrolments AS
SELECT latest.surface,
       CASE WHEN COALESCE(own.revoked_at, host.revoked_at)
                 IS NOT NULL
            THEN 'revoked' ELSE latest.standing END AS standing,
       COALESCE(own.revoked_at, host.revoked_at, latest.at) AS at,
       latest.source,
       types.name AS kind,
       own.shape AS shape,
       own.host AS host
FROM (SELECT DISTINCT ON (surface)
             surface, standing, at, source
      FROM surface_enrolments
      ORDER BY surface, at DESC, id DESC) latest
JOIN surfaces own ON own.key = latest.surface
LEFT JOIN surfaces host ON host.key = own.host
LEFT JOIN surface_types types ON types.id = own.type_id""",
    ),
    (
        # The user's presence (GR #3018, the Board
        # Views reimagining requirement: users stand
        # on the graph as moving presences in
        # livestream mode, at the surface they are
        # interacting with). The course's first read
        # — what presence signal the standing
        # machinery holds — stands as this view's
        # shape: the record separates no user's own
        # hand from their account's traffic (the
        # house's comments post under the owner's
        # account, and the surface screen records
        # state the desks' activity, not the user's
        # attention), so the one presence fact the
        # record states is the owner's own acts
        # entering through the ingress: the newest
        # principal-comment wake, the place it names
        # (the repo's desk, where the repo stands
        # assigned), and its moment. The row states
        # its source, and the page states the source
        # and the age on the figure's face: a last
        # known place, never an invented liveness.
        # When a presence source that separates the
        # user's hand stands — the owner login's
        # reads written as their own record — this
        # view re-points at it and the page's form
        # does not change. The user is the record's
        # own owner: the login the newest principal
        # act names (its subject opens with it), the
        # repositories' standing owner as the
        # fallback — never a name the view invents,
        # and never one row per repository owner the
        # table happens to carry: the population
        # holds rows whose owner field carries a
        # desk's name, and the first form of this
        # view (DISTINCT over that column) stated
        # three users where one stands, caught at
        # the landing's own verification (GR #3020).
        "standing_user_presence",
        """CREATE OR REPLACE VIEW standing_user_presence AS
WITH act AS (
    SELECT subject, entered_at
    FROM wake_entries
    WHERE kind = 'principal-comment'
    ORDER BY entered_at DESC, id DESC
    LIMIT 1
),
owner AS (
    SELECT COALESCE(
        (SELECT split_part(subject, '/', 1) FROM act),
        (SELECT owner FROM repositories
         GROUP BY owner ORDER BY count(*) DESC
         LIMIT 1)) AS login
)
SELECT owner.login AS "user",
       'github' AS surface,
       desk.name AS desk,
       act.subject AS last_act,
       act.entered_at AS at,
       'wake' AS source
FROM owner
LEFT JOIN act ON TRUE
LEFT JOIN repositories repo
  ON repo.owner = owner.login
 AND repo.name = substring(act.subject from
        '^[^/]+/([^#]+)#')
LEFT JOIN assignments a ON a.repository_id = repo.id
LEFT JOIN workers desk ON desk.id = a.root_worker_id""",
    ),
)
