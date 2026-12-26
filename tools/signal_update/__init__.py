#!/usr/bin/env python3
"""The signal deployment-update script (issue #1040):
stop, pull, reinstall, restart, verify — as one act.

Updating the signal endpoint on the gpu-host is a
stated procedure a seat executes by hand each
time: verify the journal, stop the endpoint before
reinstalling into its venv (the standing lesson —
Windows holds the running build's files), pull the
tree, reinstall, restart under its supervision, and
verify the journal again. The steps are fixed; only
their failures vary. So the act stands here as a
script (the Author's standing rule: everything
deterministic should be deterministic), carrying the
ordered steps, the journal verification in the
endpoint's own terms at both ends, and a
stop-with-the-evidence signal at any check that
disagrees. The judgment residue — diagnosis when a
check disagrees mid-procedure — stays with the agent
the signal wakes.

The steps, each driven over SSH as one PowerShell
act (multi-line PowerShell rides -EncodedCommand,
the house form) and printed as it stands:

  verify-before  the journal read in the endpoint's
                 own terms — `gameright signal tail`
                 over the deployment: the chain must
                 verify before anything is touched.
                 A journal that does not verify is
                 not updated over; the run stops here.
  stop           the serve task stopped, stragglers
                 cleared, and the health port read
                 back silent — the endpoint is down
                 before the reinstall, by proof, not
                 by assumption.
  pull           the deployment checkout fetched and
                 reset to origin/main (a deployment
                 copy, not a working checkout — the
                 reset is its stated form), its
                 new head read back.
  reinstall      core+signal reinstalled into the
                 deployment venv with the endpoint
                 down, and the installed signal
                 version read back.
  restart        the serve task started and the
                 health endpoint read back answering
                 under its supervision.
  verify-after   the journal read again: the chain
                 verifies and the count stands at or
                 above the before count — an update
                 that loses events is not an update,
                 whatever else it did.

Any step that fails prints `SIGNAL: step <name> —
<evidence>` and the run exits non-zero having moved
nothing past that step — no improvised rollback: a
deployment left stopped at a named step, with the
evidence printed, is the honest state the desk's
judgment resumes from.
"""
from __future__ import annotations
from .cli import main  # noqa: F401
from .remote import (
    Remote,  # noqa: F401
    Signal,  # noqa: F401
)
from .update import update  # noqa: F401
from .remote import _CHAIN_RE, _encode, _tail  # noqa: E402,F401
