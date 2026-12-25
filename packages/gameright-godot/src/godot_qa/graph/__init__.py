"""Reference graph behind the godot-qa unused checker: which GDScript funcs, vars and files are reachable from real roots.

Extracted from the demo's tools/lib/lint/unused_graph.py; the analysis
semantics are the demo's, unchanged. The demo's own path conventions
(the debug folder, the shot-flow folder, the hold file, which folders
hold live scripts) are GraphConfig fields with the demo's values as
defaults, so another Godot project can retarget the same engine by
passing a config instead of forking the code.

Roots: project.godot (autoloads, main scene), scenes a root reaches, paths named by tools/CI/flow data (CLI and test
roots), lifecycle hooks of every reached script, scene signal callbacks and flow `"method"` ops.
Edges are file/module aware: `Alias.fn` (const/var preload or load, class_name, autoload, `Dbg.script("x")` locals),
bare and `self.` calls through the extends chain, `super.`, overrides, `"res://dir/" + name` loaders whose stems are
named as strings, and string callbacks (`call("fn")`, `"prefix_" + x`). A call on a receiver we cannot type
(`host.fn`, `x.fn`, `).fn`) first resolves to same-named defs in related files (loaders, loaded files, siblings,
the extends chain: the facade convention) and otherwise reaches every same-named def as an UNRESOLVED edge.
Anything reached only through unresolved or ambiguous dynamic edges is reported `ambiguous`, never dead.
Nothing here deletes; `verified()` picks the rows `--apply` may remove and says why each other row is refused."""
from __future__ import annotations
from .config import (
    DEFAULT_CONFIG,  # noqa: F401
    GraphConfig,  # noqa: F401
    VIRTUAL,  # noqa: F401
)
from .files import Graph  # noqa: F401
from .hold import (
    load_hold,  # noqa: F401
    verified,  # noqa: F401
)
from .patterns import (
    ALIAS_RE,  # noqa: F401
    ASSIGN_ALIAS_RE,  # noqa: F401
    CALLISH,  # noqa: F401
    CALL_RES_RE,  # noqa: F401
    CHAIN_RE,  # noqa: F401
    CLASS_RE,  # noqa: F401
    DBG_ALIAS_RE,  # noqa: F401
    DBG_CALL_RE,  # noqa: F401
    DIR_PREFIX_RE,  # noqa: F401
    DYN_PROP_RE,  # noqa: F401
    EXTENDS_RE,  # noqa: F401
    FLOW_OBJ_RE,  # noqa: F401
    FLOW_PROP_RE,  # noqa: F401
    FLOW_RE,  # noqa: F401
    FMT_RE,  # noqa: F401
    FOR_IN_RE,  # noqa: F401
    FOR_LOAD_LIST_RE,  # noqa: F401
    FUNC_RE,  # noqa: F401
    HOSTS,  # noqa: F401
    IDENT,  # noqa: F401
    IDENT_ONLY_RE,  # noqa: F401
    INNER_DECL_RE,  # noqa: F401
    INNER_RE,  # noqa: F401
    LIST_HEAD_RE,  # noqa: F401
    LOAD_CALL_RE,  # noqa: F401
    LOCAL_HELPER_RE,  # noqa: F401
    LOCAL_RE,  # noqa: F401
    METHOD_POS_RE,  # noqa: F401
    METHOD_RE,  # noqa: F401
    NEW_INIT_RE,  # noqa: F401
    PATH_CONST_RE,  # noqa: F401
    PATH_RE,  # noqa: F401
    PREFIX_RE,  # noqa: F401
    REBIND_ALIAS_RE,  # noqa: F401
    RECV_CALL_RE,  # noqa: F401
    RES_RE,  # noqa: F401
    RETCALL_RE,  # noqa: F401
    RET_LOAD_RE,  # noqa: F401
    SCHEMA_KEY_RE,  # noqa: F401
    SELF_NEW_RE,  # noqa: F401
    SKIP_PARTS,  # noqa: F401
    STRONG,  # noqa: F401
    STR_RE,  # noqa: F401
    SUFFIX_RE,  # noqa: F401
    TOKEN_RE,  # noqa: F401
    TYPE_RE,  # noqa: F401
    UID_RE,  # noqa: F401
    USE_RE,  # noqa: F401
    VAR_RE,  # noqa: F401
    WEAK,  # noqa: F401
    WRAP_LOAD_RE,  # noqa: F401
    WRITE_AFTER,  # noqa: F401
)
from .script import Script  # noqa: F401
from .text import (
    code_of,  # noqa: F401
    listing,  # noqa: F401
    mask_multiline,  # noqa: F401
    strings_of,  # noqa: F401
)
