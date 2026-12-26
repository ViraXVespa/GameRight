"""The route declaration's reader: ``boot.routes`` and
``boot.profiles`` in a tree's design/routes.yaml, validated
against the capability model in agentroutes.py (issue #557).

The grammar, in the routes.yaml subset's block style:

    boot:
      routes:
        local:                # a preset: an empty entry
        review-tablet:        # a custom route: its four values
          reach: none
          code: emit
          execution: none
          persistence: session
      profiles:
        grok-build:           # a profile rides a route by name
          route: local
          boot: The user's first message names the command
          files:
            .grok/config.toml: Grok's project config
          allow:
            - the same-system work the task names
          ask:
            - a design decision
          addendum: Always write complete files.

A preset entry takes no capability lines of its own — the
preset's vector is fixed harness data; varying it means
declaring a custom route under another name. A profile names
a route (a preset, or a route declared in the same boot
section), or declares its own four capabilities — never
both. Beside its route, a profile declares its facts — the
facts slice S2's generation renders from: ``boot`` (the
command or first message that starts it), ``files`` (its
incorporation files: a mapping of tree-relative path to
what the file is), ``allow`` / ``ask`` (its permission
facts — lists of plain-words lines), ``addendum`` (a
fragment merged into the router file's starter section),
and ``skills`` (its skills placement, issue #947: the
directory the starter lays the bundled skills down under
for this profile's agent, in the placement form it names).
Three further facts state the typed pack members'
placements (issue #1003): ``hooks``, ``agents`` and
``mcp`` — each the directory the starter lays that type's
bundled artefacts down under for this profile, in the
placement form it names (``gameright.core.memberplace``
renders them). A profile receives a type's placements
only when its declaration carries that type's fact —
placement is declared, never inferred, for typed members
exactly as for skills. The facts live here because
design/routes.yaml is the one declaration home — the
generation (routegen.py) reads them from here and keeps
no second copy.

One fact is not about the agent but about who the profile's
files address (issue #950): ``operator`` — ``agent`` (the
default; absent means agent) or ``human``. A human profile
is a person operating the tree by hand: its generated file
is an operator doc in operator voice, not an agent setup
doc. The vocabulary is OPERATORS, validated here like every
other closed set in the declaration.
"""
from __future__ import annotations
from .declared_routes import declared_routes  # noqa: F401
from .slug import (
    AGENT_FORMS,  # noqa: F401
    FACT_KEYS,  # noqa: F401
    HOOK_FORMS,  # noqa: F401
    MCP_FORMS,  # noqa: F401
    OPERATORS,  # noqa: F401
    Profile,  # noqa: F401
    Route,  # noqa: F401
    SKILLS_FORMS,  # noqa: F401
    SkillsPlacement,  # noqa: F401
    TYPED_PLACEMENT_FACTS,  # noqa: F401
    TypedPlacement,  # noqa: F401
)
