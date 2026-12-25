"""The departure supervisor (GR #1609, GR #1584).

One client, one process. Append one ``worker.departed``
when it exits and the SQLite journal has no graceful-exit
row; append none when that row is there. ``worker`` names
the client. ``sub_contact`` is the desk the record is
addressed to. A graceful-exit row is ``worker.finished``
for that client in its current lifecycle — at or after
the client's latest ``worker.started`` row. An earlier
lifecycle's finish is not this lifecycle's grace.

Linux: ``os.pidfd_open``, then ``poll``. ``os.waitid`` with
``P_PIDFD`` waits only for the caller's own child, so a
client this process did not spawn is the poll. Windows:
``OpenProcess`` with ``SYNCHRONIZE`` (0x00100000) and
``PROCESS_QUERY_LIMITED_INFORMATION`` (0x1000), then
``WaitForSingleObject``. A recycled pid is a different
process. If the open fails because the process is already
gone, the journal is still read before any departure. No
Postgres listener, no second store, no Windows Service.
"""
from __future__ import annotations
from .process_wait import (
    DEPARTED,  # noqa: F401
    GRACEFUL_EXIT,  # noqa: F401
    STARTED,  # noqa: F401
    _POLLIN,  # noqa: F401
    _linux_start,  # noqa: F401
    _wait_linux,  # noqa: F401
    wait_for_client,  # noqa: F401
)
from .supervise import (
    departure_event,  # noqa: F401
    main,  # noqa: F401
    open_and_supervise,  # noqa: F401
    supervise,  # noqa: F401
)
