"""The steps every generated CI job shares.

The setup prefix of :mod:`gameright.core.ciworkflow`'s jobs,
split out along its seam (the file-cap extract): a run step's
literal-block-scalar rendering, the pip download cache, the
install, the resolved-version report, and the job header
(runs-on + steps opening) every job stands on. What a job
checks lives in ciworkflow; how every job sets up lives here.

A tree's form (issue #806, :mod:`gameright.core.ciform`)
varies the prefix: the published form installs the latest
published gameright and reports what resolved; the coupled
form checks the declared partner out beside the tree and
installs its toolsets from a scratch copy of that checkout
into the job's environment (GR #2962), so the job judges
with the partner's live main as an installed build, and
its version report names the partner's core dist and the
checkout's head. The home form (issue #902) installs
the checkout's own build — the harness's own tree judging
itself — and its version report names the checkout's
version and head. A guard-gated job's prefix is the same
steps under the gate: each step after the checkout carries
the gate's condition, so a not-touched surface installs
nothing.
"""
from __future__ import annotations
from .setup import (
    CLASSIFY_DOWN_IF,  # noqa: F401
    CLASSIFY_IF,  # noqa: F401
    GATE_IF,  # noqa: F401
    _checkout_step,  # noqa: F401
    _run_lines,  # noqa: F401
)
from .version import (
    _classified_setup_steps,  # noqa: F401
    _job_setup_steps,  # noqa: F401
    _post_gate_steps,  # noqa: F401
    _runner_lines,  # noqa: F401
)
