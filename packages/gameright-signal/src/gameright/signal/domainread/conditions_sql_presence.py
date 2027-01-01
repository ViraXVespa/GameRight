from __future__ import annotations
from .conditions_declare import PICTURED, Branch


# The Author-presence expectation (GR #3039, fork
# (ii) as main weighed it and the SQL Design desk
# confirmed at the gate): the layer holds the
# expectation — the Author's presence is a standing
# derivation over the interactions record
# (standing_user_presence, GR #3025's supply) — and
# the bounded instance is the expectation standing
# unmet: the presence read's freshness bound crossed
# with no Author observation landed. The bound is a
# stated value the derivation reads — thirty
# minutes, in the stale family's manner — never a
# polling interval: no cadence stands anywhere in
# this chain. The branch pictures one instance per
# user-kind identity whose newest landed observation
# stands past the bound, and one where no
# observation stands landed at all — its since is
# the schema's own standing moment, the earliest
# moment the record could have carried one. The
# instance's since is the gap's opening: the newest
# landed act's moment, the bound the woken pull
# reads to (its bounded read of the runtime record
# covers the gap from there). The posture is
# pictured, in the died-unexpectedly signature
# (GR #3051): the branch stands in the view alone
# and its consumer is a reader — the detection form
# that asks the layer for this kind's set and wakes
# the standing agent, whose pull lands the gap's
# observations through the gated writer form
# (domainwrite's user_interactions landing) in the
# same act. The firing machinery itself — the hook
# that reads the set and wakes the agent — is the
# deployment's VM machinery in the
# signal-detection-pull form, not this repo's; what
# stands here is the expectation and its detection,
# in the layer's own state.
_AUTHOR_PRESENCE_UNMET_BRANCH = """SELECT 'author-presence-unmet', 'user_interactions', COALESCE(latest.id, 0),
       owner.key,
       CASE
           WHEN latest.id IS NULL THEN
               'no Author observation stands landed in'
               ' the interactions record; the presence'
               ' expectation stands unmet'
           ELSE
               'the newest landed Author observation'
               ' is the act at ' || latest.acted_at::text
               || '; the presence freshness bound'
               ' (30 minutes) stands crossed with no'
               ' newer observation landed'
       END,
       COALESCE(latest.acted_at,
                (SELECT applied_at FROM schema_standings
                 WHERE id = 1))
FROM surfaces owner
JOIN surface_types kind
  ON kind.id = owner.type_id AND kind.name = 'user'
LEFT JOIN LATERAL (
    SELECT i.id, i.acted_at
    FROM user_interactions i
    WHERE i.subject = owner.key
    ORDER BY i.acted_at DESC, i.id DESC
    LIMIT 1
) latest ON TRUE
WHERE latest.id IS NULL
   OR latest.acted_at
      < clock_timestamp() - interval '30 minutes'"""


#: This module's declaration (GR #2356): the
#: presence expectation's kind and posture, stated
#: once here; the standing-conditions composition
#: discovers it.
BRANCHES = (
    Branch("author-presence-unmet",
           _AUTHOR_PRESENCE_UNMET_BRANCH, PICTURED),
)
