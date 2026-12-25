from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry
from .review import _register_about, _register_record, _register_review
from .flows import _register_bake_check, _register_flows, _register_gaps
from .capture import _register_capture, _register_flow
from .bake import register_bake
from .curve import register_curve
from .images import _register_crop, _register_diff, _register_inspect, _register_ocr, _register_show, _register_zoom


def register(registry: Registry) -> None:
    _register_capture(registry)
    _register_flow(registry)
    _register_flows(registry)
    _register_diff(registry)
    _register_crop(registry)
    _register_inspect(registry)
    _register_gaps(registry)
    _register_zoom(registry)
    _register_ocr(registry)
    _register_record(registry)
    _register_review(registry)
    _register_show(registry)
    _register_bake_check(registry)
    _register_about(registry)
    register_curve(registry)
    register_bake(registry)
