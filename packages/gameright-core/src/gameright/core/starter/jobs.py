from __future__ import annotations


# The Maintenance's job table (issue #274): the jobs the
# constitution charters, each stated as a goal — the outcome
# sentence that stands true when the job is done — with the
# commands that serve it named under it. The constitution
# renders this table twice from this one source: as prose for
# the reader, and as a data block in the routes / prove-rules
# subset shape for the job loop that routes by it (the loop
# is issue #275's work; the table it reads is laid down
# here). One source, two renderings, so the two can never
# disagree. Job ids are stable: a tree's reports and records
# name jobs by them, so an id, once laid down, is not renamed
# lightly.
MAINTENANCE_JOBS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "size-sweep",
        "Every live source file stands under the ship floor this repo "
        "declares, and every file in the sweep band has been split "
        "wherever whole functions could move without changing behaviour.",
        (
            "gameright prove file-cap",
            "gameright prove script-cap",
            "gameright lint split",
            "gameright look facade",
        ),
    ),
    (
        "extract",
        "Every duplicate the dupes check names has one owner, or stands "
        "confessed in the dupes allowlist with a written why, and the "
        "receiving owner stands under the floor with the moved code "
        "inside it.",
        (
            "gameright prove dupes",
            "gameright prove extract",
            "gameright prove unused",
            "gameright lint split",
        ),
    ),
    (
        "relocate",
        "Every file lives in the folder its owning system claims, and "
        "the code map, the routes and every reference name the tree "
        "as it now stands.",
        (
            "gameright lint move",
            "gameright doc code-map patch",
            "gameright doc code-map check",
        ),
    ),
    (
        "docs-sweep",
        "Every doc stands under the byte budget of its tier, and every "
        "standing rule has exactly one canonical home, with pointers — "
        "never copies — everywhere else.",
        (
            "gameright prove docs-size",
            "gameright prove load-graph",
            "gameright doc patch",
        ),
    ),
    (
        "warnscan",
        "The saved baseline names every warning the tree carries, and "
        "the work leaves no new warning against it — fixed warnings "
        "are reported as fixed, never silently dropped.",
        ("gameright prove warnscan",),
    ),
)


def _job_table_prose() -> str:
    """The job table as the constitution's reader meets it: one
    row per job — the id, the goal statement, the serving
    tools."""
    return "\n".join(
        f"| {job_id} | {goal} | {', '.join(f'`{tool}`' for tool in tools)} |"
        for job_id, goal, tools in MAINTENANCE_JOBS
    )


def _job_table_data() -> str:
    """The same table as data, in the subset shape
    `gameright.core.found.parse_routes` reads (the shape
    design/routes.yaml and design/prove_rules.yaml are written
    in): a `jobs` mapping of job id to its goal and tools. This
    is the block a job loop parses out of the constitution —
    the prose table above it is for humans, and the two are
    rendered from the same source so they cannot drift."""
    lines = ["jobs:"]
    for job_id, goal, tools in MAINTENANCE_JOBS:
        lines.append(f"  {job_id}:")
        lines.append(f"    goal: {goal}")
        lines.append(f"    tools: [{', '.join(tools)}]")
    return "\n".join(lines)
