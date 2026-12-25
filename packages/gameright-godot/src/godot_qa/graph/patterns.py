from __future__ import annotations
import re


FUNC_RE = re.compile(r"^(?:static[ \t]+)?func[ \t]+([A-Za-z_]\w*)[ \t]*\(")


VAR_RE = re.compile(r"^(?:@\w+(?:\([^)]*\))?[ \t]+)*(?:static[ \t]+)?var[ \t]+([A-Za-z_]\w*)")


ALIAS_RE = re.compile(r"(?:const|var)[ \t]+([A-Za-z_]\w*)[ \t]*(?::[^=]*)?:?=[ \t]*[\w.]*\([ \t]*[\"']res://([^\"']+\.gd)[\"'][ \t]*\)(?=[ \t]*(?:as[ \t]+\w+[ \t]*)?(?:$|[;#]))")


CALL_RES_RE = re.compile(r"\([ \t]*[\"']res://([^\"']+\.gd)[\"'][ \t]*\)[ \t]*(?:as[ \t]+\w+[ \t]*)?$")


DBG_ALIAS_RE = re.compile(r"(?:const|var)[ \t]+([A-Za-z_]\w*)[ \t]*(?::[^=]*)?:?=[ \t]*(?:Dbg\.)?(?:script|make)\([ \t]*\"([\w/]+)\"[ \t]*\)(?=[ \t]*(?:as[ \t]+\w+[ \t]*)?(?:$|[;#]))")


DBG_CALL_RE = re.compile(r"\b(?:Dbg\.)?(?:script|make)\([ \t]*\"([\w/]+)\"")


CLASS_RE = re.compile(r"^class_name[ \t]+([A-Za-z_]\w*)")


EXTENDS_RE = re.compile(r"^extends[ \t]+(?:\"res://([^\"]+\.gd)\"|([A-Za-z_]\w*))")


RES_RE = re.compile(r"res://([\w./-]+\.(?:gd|tscn|tres))")


UID_RE = re.compile(r"uid://[a-z0-9]+")


PATH_RE = re.compile(r"(?<![\w/])((?:scripts|tools/data|scenes)/[\w./-]+\.(?:gd|tscn|tres))")


DIR_PREFIX_RE = re.compile(r"[\"']res://([\w/]+/)[\"']")


TYPE_RE = re.compile(r"(?:\bvar[ \t]+)?([A-Za-z_]\w*)[ \t]*(?::[ \t]*([A-Z]\w*)\b[^=]*=?|:?=[ \t]*([A-Z]\w*)\.new\()")


RETCALL_RE = re.compile(r"(?:const|var)[ \t]+([A-Za-z_]\w*)[ \t]*(?::[^=]*)?:?=[ \t]*(?:pre)?load\([ \t]*[\"']res://([^\"']+\.gd)[\"'][ \t]*\)\.([A-Za-z_]\w*)\([ \t]*\)(?=[ \t]*(?:as[ \t]+\w+[ \t]*)?(?:$|[;#]))")


INNER_RE = re.compile(r"^class[ \t]+([A-Za-z_]\w*)")


INNER_DECL_RE = re.compile(r"^[ \t]+(?:static[ \t]+)?(?:func|var|const|signal)[ \t]+([A-Za-z_]\w*)", re.M)


LOCAL_RE = re.compile(r"\b(?:var|const|for)[ \t]+([A-Za-z_]\w*)")


# `var U = _util()` in a func body: U is whatever script `_util()` returns (`return load("res://..")`).
LOCAL_HELPER_RE = re.compile(r"^[ \t]+var[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*\w+[ \t]*)?:?=[ \t]*([A-Za-z_]\w*)\([ \t]*\)[ \t]*$")


RET_LOAD_RE = re.compile(r"return[ \t]+(?:pre)?load\([ \t]*[\"']res://([^\"']+\.gd)[\"'][ \t]*\)(?:[ \t]+as[ \t]+\w+)?$")


METHOD_POS_RE = re.compile(r"\b(?:call|call_deferred|callv|has_method|connect|disconnect|is_connected|rpc|rpc_id|emit_signal|tween_method)[ \t]*\([ \t]*[\"'](\w+)[\"']|\bCallable[ \t]*\([^,()]+,[ \t]*[\"'](\w+)[\"']|[\"']method[\"'][ \t]*:[ \t]*[\"'](\w+)[\"']")


CHAIN_RE = re.compile(r"[ \t]*(?:static[ \t]+)?var[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*\w+[ \t]*)?:?=[ \t]*([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+)[ \t]*$")


LIST_HEAD_RE = re.compile(r"^[ \t]*(?:const|var)[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*[^=]+)?=?[ \t]*\[(.*)$")


FOR_IN_RE = re.compile(r"\bfor[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*[A-Za-z_]\w+[ \t]*)?in[ \t]+([A-Za-z_]\w*)\b")


ASSIGN_ALIAS_RE = re.compile(r"\b(?:const|var)[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*[A-Z]\w+[ \t]*)?:?=[ \t]*([A-Z]\w+)[ \t]*(?:\.new\s*\(|$|[;#])")


REBIND_ALIAS_RE = re.compile(r"^[ \t]*([A-Za-z_]\w*)[ \t]*:?=[ \t]*([A-Z]\w+)[ \t]*(?:\.new\s*\(|$|[;#])")


IDENT_ONLY_RE = re.compile(r"^[A-Za-z_]\w*$")


HOSTS = frozenset({"host", "_host", "h", "fac", "_fac", "p", "pt", "ui", "_ui", "owner_host"})


TOKEN_RE = re.compile(r"[A-Za-z_]\w*")


USE_RE = re.compile(r"(?:([A-Za-z_]\w*)[ \t]*\.[ \t]*|(\.)[ \t]*)?\b([A-Za-z_]\w*)\b")


IDENT = re.compile(r"[A-Za-z_]\w*")


SCHEMA_KEY_RE = re.compile(r'\[\s*["\']([A-Za-z_]\w*)["\']\s*,')


DYN_PROP_RE = re.compile(r"(?:\b(?:host|self)\.)?get\s*\(\s*name\s*\)|\b(?:host|self)\.set\s*\(\s*name\s*,")


STR_RE = re.compile(r"\"([^\"\\\n]*(?:\\.[^\"\\\n]*)*)\"|'([^'\\\n]*(?:\\.[^'\\\n]*)*)'")


# `(load("res://x.gd") as GDScript).call("fn", ..)`: a literal method on a literal-path script resolves to that script.
LOAD_CALL_RE = re.compile(r"\b(?:pre)?load[ \t]*\([ \t]*\"res://([^\"]+\.gd)\"[ \t]*\)(?:[ \t]+as[ \t]+GDScript)?[ \t]*\)?[ \t]*\.[ \t]*"
                          r"(?:call|call_deferred|callv)[ \t]*\([ \t]*[\"'](\w+)[\"']")


# `for skin in (load(FRAME_SET) as GDScript).get("SKINS")`: the loop var walks that script's preload list.
FOR_LOAD_LIST_RE = re.compile(r"\bfor[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*\w+[ \t]*)?in[ \t]+\(?[ \t]*(?:pre)?load\([ \t]*(?:\"res://([^\"]+\.gd)\"|([A-Za-z_]\w*))[ \t]*\)"
                              r"(?:[ \t]+as[ \t]+GDScript)?[ \t]*\)?[ \t]*\.[ \t]*get\([ \t]*\"([A-Za-z_]\w*)\"[ \t]*\)")


NEW_INIT_RE = re.compile(r"\bvar[ \t]+([A-Za-z_]\w*)[ \t]*:[ \t]*\w+[ \t]*=[ \t]*([A-Z]\w*)\.new\(")


WRAP_LOAD_RE = re.compile(r"\([ \t]*(?:pre)?load\([ \t]*[\"']res://([^\"']+\.gd)[\"'][ \t]*\)[ \t]+as[ \t]+GDScript[ \t]*\)$")  # `(load("res://x.gd") as GDScript).fn(..)`


SELF_NEW_RE = re.compile(r"^[ \t]+var[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*\w+[ \t]*)?:?=[ \t]*new\(")  # `var ui := new()`: own script


PATH_CONST_RE = re.compile(r"^const[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*String[ \t]*)?:?=[ \t]*\"res://([^\"]+\.gd)\"[ \t]*$")


# `skin.callv("dress", ..)` on a receiver bound to a known script union: the method on each member that defines it.
RECV_CALL_RE = re.compile(r"\b([A-Za-z_]\w*)[ \t]*\.[ \t]*(?:call|call_deferred|callv)[ \t]*\([ \t]*\"(\w+)\"")


CALLISH = re.compile(r"\b(?:call|call_deferred|callv|Callable|has_method|connect|emit_signal|method|bind|callback|rpc)\b")


PREFIX_RE = re.compile(r"[\"']([A-Za-z_]\w*_)[\"'][ \t]*\+")


SUFFIX_RE = re.compile(r"\+[ \t]*[\"'](_\w+)[\"']")


FMT_RE = re.compile(r"[\"'](\w*)%s(\w*)[\"']")


FLOW_RE = re.compile(r"\"target\"\s*:\s*\"script:([\w/]+)\"[^{}]*?\"method\"\s*:\s*\"(\w+)\"|\"method\"\s*:\s*\"(\w+)\"[^{}]*?\"target\"\s*:\s*\"script:([\w/]+)\"")


FLOW_PROP_RE = re.compile(r"script:([\w/]+)\.(\w+)")  # shot-flow script:debug/foo.plant_x property get


# shot-flow `{"op": "call", "target": "host.ui", "method": "m"}` (a node, not script:): live when m has one def.
FLOW_OBJ_RE = re.compile(r"\{[^{}]*\"method\"\s*:\s*\"(\w+)\"[^{}]*\}")


METHOD_RE = re.compile(r"(?:\bmethod\s*=\s*|\"method\"\s*:\s*)\"(\w+)\"")


WRITE_AFTER = re.compile(r"[ \t]*(?:[-+*/%|&^]|<<|>>)?=(?!=)")


SKIP_PARTS = frozenset({"node_modules", "__pycache__", ".godot", ".git", "_logs", ".archive_worktrees", ".archive_export_cache", "retired"})


STRONG = ("call", "self", "alias", "super", "override", "host", "hook", "scene", "flow", "dynamic", "file", "load_call", "recv_call")


WEAK = ("unresolved", "dynamic_ambiguous", "arity_mismatch")
