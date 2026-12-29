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
#:   state-read stand with ``recorded = false``:
#:   the layer records the acts a publication
#:   writes but not their publisher, and it keeps
#:   no record of a serve read at all. The view
#:   states the fact as a row, never as a zero —
#:   a zero would claim a silence the layer cannot
#:   prove. The set's cure stands filed as its own
#:   card (GR #2760).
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
        ('publish', FALSE),
        ('deliveries-read', FALSE),
        ('deliveries-ack', TRUE),
        ('deliveries-written', TRUE),
        ('claims-read', FALSE),
        ('state-read', FALSE)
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
acts AS (
    SELECT surface, instance, 'observations' AS route,
           acts, last_act, pending FROM obs
    UNION ALL
    SELECT surface, instance, 'deliveries-ack' AS route,
           acts, last_act, pending FROM ack
    UNION ALL
    SELECT surface, instance, 'deliveries-written' AS route,
           acts, last_act, pending FROM written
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
)
