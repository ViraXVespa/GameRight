"""message-scan — commit messages judged for armed strings (issue #839).

Split out of ``prove.py`` along the check boundaries (issue
#307); the generic answer to DepthDriver's local
``tools/message_scan.py``, which this check replaces.

A commit message is a public surface with one armed reader: the
CI host reads the head commit's message for skip directives —
the bracketed verb/target forms and the checks trailer — and
suppresses every workflow run when one stands there, while the
suppressed state reads green. The directive is an unauthenticated
off-switch that travels in ordinary prose, so this scan refuses
it before it lands or publishes, alongside whatever private
strings an adopter's own history must not carry.

The refused strings are never written literally in this module,
its tests, its docs, or its output: the built-in classes are
assembled at runtime from fragments, and a hit names its class
only — never the string. A report that must quote a carrying
text (a commit's subject, say) quotes it through :func:`redact`,
so the report does not become a fresh carrier. A future edit
that needs a literal to make a test pass has misunderstood the
tool.

The registry is the extension point, and it is per-adopter data:
a class is a name (the description a hit prints) plus its
needles — substrings matched case-insensitively — and line
patterns for the forms that only count standing as a line. The
built-in registry carries the CI-skip directive in its bracketed
and trailer forms, the census evidence from the replaced tool.
An adopter adds its own classes in ``design/message-scan.toml``:

    include_defaults = true        # optional; the built-ins judge

    [[class]]
    name = "the adopter's own class"
    needles = ["a literal the adopter keeps in its own config",
               ["frag", "ments joined at load"]]
    line_patterns = ["^a regex the class stands as$"]

A needle given as a list is joined from its fragments at load,
so a public tree can carry a class without the literal ever
standing in it — the same construction the built-ins use. A
malformed config refuses in plain words and judges nothing: a
partial armed list silently at work is worse than no verdict.
"""
from __future__ import annotations
from .config import (
    MESSAGE_SCAN_CONFIG,  # noqa: F401
    Refusal,  # noqa: F401
    default_classes,  # noqa: F401
    load_config_classes,  # noqa: F401
    redact,  # noqa: F401
    scan_message,  # noqa: F401
)
from .message import message_scan  # noqa: F401
