from __future__ import annotations
from ..domainschema import schema_fingerprint
from .conditions_declare import PICTURED, Branch


#: The adoption's condition (GR #2048): the schema's
#: standing record against the fingerprint this
#: build's code carries. The branch is built with
#: the fingerprint interpolated — the value is the
#: code's own, computed from its statements at
#: import, never a hand-copied constant (a restated
#: copy would drift silently, the shape GR #2046
#: cured). Pictured, not fired, in GR #2046's
#: discipline: its consumer is the desk by reading,
#: and its cure is the adoption act itself — the
#: deployment update's schema step, or the course's
#: hand form where that stands refused. The branch
#: stands in its own module in the family's standing
#: split (conditions_sql_stale's form), so the
#: conditions module itself does not grow.
_ADOPTION_BRANCH = """SELECT 'schema-unadopted', 'schema_standings', s.id,
       'schema',
       'the database''s last schema adoption stands at '
       || 'the form ' || left(s.statements_hash, 12)
       || ' (' || s.statements::text || ' statements, '
       || 'adopted ' || s.applied_at::text || '); the '
       || 'deployed code carries the form '
       || '""" + schema_fingerprint()[:12] + """'
       || ' — a schema amendment stands landed but '
       || 'unadopted; the adoption is the machinery''s '
       || 'act (GR #2048)',
       s.applied_at
FROM schema_standings s
WHERE s.statements_hash <> '""" + schema_fingerprint() + """'"""


#: This module's declaration (GR #2356): the
#: adoption's kind and posture, stated once here;
#: the composition in conditions_sql discovers it.
BRANCHES = (
    Branch("schema-unadopted", _ADOPTION_BRANCH, PICTURED),
)
