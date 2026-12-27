"""Generate the MCP tool list and the catalog from the command registry.

Redesign 2 from the tools audit — *one surface, generated twice*: commands
are defined once in ``registry/``; this module renders the derived
surfaces into ``generated/``:

- ``mcp_tools.json`` — the MCP ``tools/list`` entries: one root per
  phase group plus the server root (the roots×actions projection).
  An unversioned instance (issue #1747): generated, not committed.
- ``catalog.md`` — the human/agent-readable command catalog.
  Committed.
- ``jobs.md`` — the job-first index: one row per command (the
  command, the first sentence of its help, its group), grouped
  by group. Committed beside the catalog. A command with no
  row or a row that names no command (issue #1811) is the
  merge act's read-back to catch: since GR #2027 ``prove
  catalogs`` states the disagreement as a note, never a
  failure — the index renders at the merge, so no agreement
  is owed in a branch. Byte-staleness stays a regeneration
  note (issue #732).

``python -m gameright.core.generate`` rewrites them;
``python -m gameright.core.generate --check`` exits 1 (RESULT FAIL) if one is
stale. Since issue #732 the surfaces are regenerated at landing: a
definition change lands on its own, and the landing machinery
regenerates the surfaces from the landed tree's own code —
:func:`run_tree_generate` — with ``--check`` as the verification that
the regeneration is clean and idempotent on the landed tree. Since
GR #2027 that machinery is the merge act, `gameright setup
merge-render`, fired by the push to the default branch: it renders
the surfaces on the merged tree and commits the result itself, its
read-back (the rendered index agreeing with the landed registry)
standing as the surfaces' verdict. No PR-time gate taxes a change
for its committed copies' freshness: derived content carries no
decisions, so it pays no adjudication (issue #731). Output is
deterministic: no timestamps, stable ordering from the registry.

Every surface carries its *producer stamp* (waste-audit R4): the
gameright version that produced it, the command count, and a sha256
fingerprint of the registry content it was generated from, embedded in
the artefact itself. The fingerprint is the load-bearing part — the
2026-12-09 failures were same-version regenerations from stale or
partial-registry installs that silently produced truncated surfaces;
a version alone would not have caught them. The stamp is a pure
function of the registry and the version (no timestamps, no paths),
so identical inputs stamp identically on any machine. ``--check``
verifies each file's stamp against the current registry and names
both fingerprints when they disagree; a file with no stamp fails as
unstamped, never as matching.
"""
from __future__ import annotations
from .render import (
    RETRIEVAL_JOBS,  # noqa: F401
    _stamp_report,  # noqa: F401
    catalog_md,  # noqa: F401
    catalog_reading,  # noqa: F401
    compare_retrieval,  # noqa: F401
    index_reading,  # noqa: F401
    job_line,  # noqa: F401
    jobs_disagreements,  # noqa: F401
    jobs_md,  # noqa: F401
    mcp_document,  # noqa: F401
    parse_job_rows,  # noqa: F401
    render_all,  # noqa: F401
    retrieval_verdict,  # noqa: F401
    stale_files,  # noqa: F401
    write_all,  # noqa: F401
)
from .schema import (
    SERVER_OPS,  # noqa: F401
    SERVER_ROOT,  # noqa: F401
    _command_schema,  # noqa: F401
    mcp_argument_key,  # noqa: F401
    mcp_op_schema,  # noqa: F401
    mcp_op_schemas,  # noqa: F401
    mcp_tools,  # noqa: F401
    root_name,  # noqa: F401
)
from .stamps import (
    CATALOG_FILE,  # noqa: F401
    JOBS_FILE,  # noqa: F401
    MCP_FILE,  # noqa: F401
    REGISTRY_FILES,  # noqa: F401
    file_stamp,  # noqa: F401
    producer_stamp,  # noqa: F401
    registry_fingerprint,  # noqa: F401
    stamp_text,  # noqa: F401
)
from .tree import (
    SOURCE_MODULE_REL,  # noqa: F401
    SOURCE_PACKAGE_REL,  # noqa: F401
    carries_source,  # noqa: F401
    main,  # noqa: F401
    repo_root,  # noqa: F401
    run_tree_generate,  # noqa: F401
    tree_source_paths,  # noqa: F401
)
