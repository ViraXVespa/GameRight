"""The source check: a decision document's checkable
factual claims, verified against their live sources
(issue #1042).

Both type cases come from one review (the GameRight
rename assessment's, 2026-12-17), and both were caught
by hand, after the document was written: a cost
ledger's file count of 768 that a re-read under its
stated method corrected to 1,515 — the error a
partial-worktree read, invisible until the count was
re-run with its method stated — and a candidate
name's .com reported clear on a DNS-delegation read,
where an RDAP read showed the domain registered: the
delegation read and the registration read answer
different questions, and the document had spent the
first as the second. This check moves the catching to
before the document is presented. It is the Critic
desk's fact-check battery in reusable harness form;
the desk's local instance stays local.

**The claims are handed to the check, stated.**
The run takes a claims file (`--claims PATH`), one
claim per line, each in its class's stated form;
blank lines and `#` comments are skipped, and a line
in no stated form is a **malformed claim**,
named with its line — never guessed into a claim.
Free-text extraction from the document's prose is not
the check's act: a document's checkable claims are
presented in this form, exactly as figures-check's
claims are handed to it. `--document PATH` names the
decision document the claims were drawn from; it
stands in the run's provenance and is not itself read
for claims.

The classes, and the live read that decides each:

- ``pypi: package = <name> [, version = <v>]`` — the
  package's existence on PyPI, and its current
  version when one is claimed, read from PyPI's own
  JSON record for the package.
- ``pypi-family: stem = <stem>, members = <name>
  [<name> ...]`` — the family under a stem: each
  member must stand under the stem (the stem itself,
  or the stem followed by ``-``) and exist on PyPI.
- ``domain: name = <domain>, state = registered |
  unregistered`` — the domain's registration state,
  read by RDAP (the registration read; a
  DNS-delegation read answers a different question
  and is never spent as this one).
- ``github-handle: handle = <login> [, kind = user |
  org]`` — the account's existence on GitHub, read
  from the account record itself, distinct from a
  repository name search; the kind, when claimed, is
  the record's own type.
- ``count: value = <n>, roots = <path> [<path> ...]
  [, include = <glob> ...] [, exclude = <glob> ...]
  [, kind = files | lines | matches] [, match =
  <literal>]`` — a count re-run under the method the
  claim itself states: the roots walked (a relative
  root reads against the claims file's own
  directory, as a quote's source does), the include
  and exclude globs applied to each file's path
  under its root, and files counted, their lines
  summed, or the literal's occurrences counted, as
  the kind names. A count claim naming no roots
  states no method and is unverifiable, not wrong.
- ``quote: source = <path>, text = <span>`` — a
  quotation read at its source file and compared:
  the span, its whitespace runs collapsed as the
  source's are, must stand in the source as read.

**Each claim is reported at its stated strength:**
**verified** (the live read carries what the claim
states), **refuted** (the live read carries
otherwise — the deciding read is named on the
claim's line), or **unverifiable**, with its reason:
no source named, no method stated, or the source
unreachable or answering in a form the check does
not spend (a refused or rate-limited read is
unverifiable, never a refutation). The run's state
is ``verified`` when every claim verified,
``refuted`` when any claim stands refuted or
malformed, and ``unverifiable`` otherwise — a
claims file that cannot be read, or one carrying no
claims at all, is unverifiable: the check does not
certify an empty universe (the family's
no-vacuous-pass rule). The run passes only on
``verified``.

The check judges no argument and repairs nothing:
its output is a per-claim stated form, not a
verdict on the document. It is standalone, like
figures-check: its inputs are the files it is
handed — no config is loaded, no board is read, no
watermark moves — and it is read-only: the live
sources are re-read fresh on every run (one read
per source, no retries; an unreachable source is a
reported state, not a retry loop) and nothing is
written.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status source-check`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations
from .check import (
    compute_section,  # noqa: F401
    run_source_check,  # noqa: F401
    section_lines,  # noqa: F401
    source_check,  # noqa: F401
)
from .claims import (
    PROVENANCE,  # noqa: F401
    Read,  # noqa: F401
    fetch,  # noqa: F401
    parse_claims,  # noqa: F401
)
