"""The GPU queue adapter's sources (signaling plan \u00a73.2) \u2014
where snapshots of the queue's state come from: the QueueSource
contract, DictQueueSource (the fixture source of the scripted
movement suite, \u00a79), snapshot_from_state (the plain-dict
builder both sources share), and LiveQueueSource (one SSH read
of the real queue on the GPU host).

Split from queue_adapter.py at its own joints; the read
model stands in queue_model.py and the differ in
queue_adapter.py, whose docstring carries the adapter's
stated forms whole.
"""
from __future__ import annotations
from .live import LiveQueueSource  # noqa: F401
from .powershell import (
    decode_host_output,  # noqa: F401
    live_ps,  # noqa: F401
    watch_ps,  # noqa: F401
)
from .snapshots import (
    DictQueueSource,  # noqa: F401
    QueueSource,  # noqa: F401
    snapshot_from_state,  # noqa: F401
)
