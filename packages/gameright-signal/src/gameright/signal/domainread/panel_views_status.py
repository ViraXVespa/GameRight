from __future__ import annotations


_PANEL_VIEW_PART_3 = (
    (
        # The noticing's other half: the reconciler's
        # corrections as they stand persisted (GR
        # #1822), newest first, each with its ground —
        # the pass's activity as standing state, not a
        # firing count.
        "standing_corrections",
        """CREATE OR REPLACE VIEW standing_corrections AS
SELECT c.id, c.kind, c.table_name AS "table", c.row_id,
       c.ground, c.corrected_at
FROM reconciler_corrections c
ORDER BY c.corrected_at DESC, c.id DESC""",
    ),
    (
        # The status packet's issue window (GR #1845).
        # These rows are not folded into standing_state:
        # a body does not belong on the diagnostic page.
        # The packet reads this view directly.
        "standing_status_issues",
        """CREATE OR REPLACE VIEW standing_status_issues AS
SELECT i.id,
       r.owner AS repo_owner, r.name AS repo_name,
       i.number, i.title, i.state,
       i.opened_at, i.closed_at, i.body
FROM issues i
JOIN repositories r ON r.id = i.repository_id""",
    ),
    (
        "standing_status_pull_requests",
        """CREATE OR REPLACE VIEW standing_status_pull_requests AS
SELECT p.id,
       r.owner AS repo_owner, r.name AS repo_name,
       p.number, p.title, p.state,
       p.opened_at, p.merged_at,
       COALESCE((
           SELECT array_agg(f.path ORDER BY f.path)
           FROM pull_request_files f
           WHERE f.pull_request_id = p.id
       ), '{}'::text[]) AS files
FROM pull_requests p
JOIN repositories r ON r.id = p.repository_id""",
    ),
    (
        "standing_status_documents",
        """CREATE OR REPLACE VIEW standing_status_documents AS
SELECT d.id,
       r.owner AS repo_owner, r.name AS repo_name,
       d.path, d.body, d.sha, d.read_at
FROM repo_documents d
JOIN repositories r ON r.id = d.repository_id""",
    ),
)
