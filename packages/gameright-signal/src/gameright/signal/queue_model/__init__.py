"""The GPU queue adapter's read model (signaling plan \u00a73.2) \u2014
the queue's record shapes as this package reads them: JobRecord,
ResultRecord, StagedEntry, QueueSnapshot, the deployment's
declared facts (QueueConfig), the purpose-class derivation
(classify_job), and the clock rule (epoch_of).

Split from queue_adapter.py at its own joints: read model,
live source (queue_source.py), differ (queue_adapter.py). The adapter's stated forms \u2014 baseline-
then-diff, the catch-up chain, the integrity freeze, the class
derivation, started-at evidence, clocks \u2014 stand in
queue_adapter.py's docstring, whole.
"""
from __future__ import annotations
from .records import (
    HOST_TZ,  # noqa: F401
    JobRecord,  # noqa: F401
    PRODUCTIVE,  # noqa: F401
    QueueReadError,  # noqa: F401
    ResultRecord,  # noqa: F401
    StagedEntry,  # noqa: F401
    UNCLASSIFIED,  # noqa: F401
    VERIFICATION,  # noqa: F401
    epoch_of,  # noqa: F401
)
from .snapshot import (
    QueueConfig,  # noqa: F401
    QueueSnapshot,  # noqa: F401
    SECTIONS,  # noqa: F401
    classify_job,  # noqa: F401
)
