from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class GraphConfig:
    """A project's layout conventions for the unused graph; defaults are the demo's."""

    script_prefixes: tuple[str, ...] = ("scripts/", "tools/data/", "addons/")
    script_root: str = "scripts"
    debug_dir: str = "scripts/debug"
    flow_dirs: tuple[str, ...] = ("tools/data/shot-flows/",)
    hold_rel: str = "tools/data/unused_hold.json"
    # Text files under these prefixes never hold an apply plan (the demo
    # excluded its own lint sources, whose fixtures name symbols).
    text_skip_prefixes: tuple[str, ...] = ("tools/lib/lint/",)


DEFAULT_CONFIG = GraphConfig()


VIRTUAL = frozenset({
    "_init", "_static_init", "_enter_tree", "_exit_tree", "_ready", "_process", "_physics_process", "_input",
    "_shortcut_input", "_unhandled_input", "_unhandled_key_input", "_gui_input", "_draw", "_notification",
    "_get_configuration_warnings", "_get_property_list", "_validate_property", "_set", "_get",
    "_property_can_revert", "_property_get_revert", "_to_string", "_iter_init", "_iter_next", "_iter_get",
    "_can_drop_data", "_drop_data", "_get_drag_data", "_make_custom_tooltip", "_get_minimum_size", "_has_point",
    "_clips_input", "_mouse_enter", "_mouse_exit", "_import", "_export_begin", "_export_end", "_export_file",
    "_initialize", "_finalize", "_integrate_forces", "_input_event", "_mouse_shape_enter", "_mouse_shape_exit",
    "_get_tooltip", "_structured_text_parser", "_run", "_handles", "_edit", "_make_visible",
    "_get_plugin_name", "_has_main_screen", "_get_import_options", "_get_recognized_extensions",
})
