"""Sources of record: the interfaces the adapters and the router
read, and their implementations.

The signaling layer never keeps state of its own about the world;
it reads the systems of record through these sources — at intake
(the adapters) and again at handling time (the router's live
resolution, §3.7). Three implementations stand behind each
interface:

- **Fixture sources** — in-memory, scripted, clock-controlled. The
  scripted movement suite runs against these: a sandbox board and a
  fixture queue, as the test plan (§9) specifies.
- **Live sources** — the real reads: GitHub through the ``gh`` CLI
  (§3.1), the GPU queue through a deployment-configured command
  (its argv is the deployment's declaration, not a hard-coded host
  path), worker emissions through the file the dispatch/finish
  wrappers append to.

Records are plain dataclasses with a canonical ``record_dict`` —
the adapter hashes it into the event's ``source_hash``, tying the
event to the exact record it was derived from.
"""
from __future__ import annotations
from .fixtures import (
    FileGates,  # noqa: F401
    FixtureFlags,  # noqa: F401
    FixtureGates,  # noqa: F401
    FixtureGitHub,  # noqa: F401
    FixtureQueue,  # noqa: F401
    FixtureRuntime,  # noqa: F401
    GatesSource,  # noqa: F401
    GitHubSource,  # noqa: F401
    QueueSource,  # noqa: F401
    RuntimeSource,  # noqa: F401
)
from .records import (
    CommentRecord,  # noqa: F401
    FlagRecord,  # noqa: F401
    GateRecord,  # noqa: F401
    IssueRecord,  # noqa: F401
    JobRecord,  # noqa: F401
    PRRecord,  # noqa: F401
    WorkerRecord,  # noqa: F401
)
