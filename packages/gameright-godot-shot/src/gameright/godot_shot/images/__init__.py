"""Post-capture PNG work: diff, crop, inspect, zoom, OCR, the
external-review staging, and the show sheets. Nothing here
launches Godot; these commands read pictures the capture side (or
the game itself) already produced."""
from __future__ import annotations
from .crop import (
    build_crop,  # noqa: F401
    crop,  # noqa: F401
)
from .diff import (
    build_diff,  # noqa: F401
    compare_dirs,  # noqa: F401
    compare_pair,  # noqa: F401
    diff,  # noqa: F401
)
from .inspect import (
    build_inspect,  # noqa: F401
    inspect,  # noqa: F401
    inspect_facts,  # noqa: F401
)
from .ocr import (
    OCR_OK_CONF,  # noqa: F401
    OCR_OK_CONTRAST,  # noqa: F401
    OCR_OK_MATCH,  # noqa: F401
    OCR_OK_XH,  # noqa: F401
    build_ocr,  # noqa: F401
    ocr,  # noqa: F401
    ocr_analyse,  # noqa: F401
    ocr_contrast,  # noqa: F401
    ocr_format,  # noqa: F401
    ocr_rate,  # noqa: F401
    ocr_read_region,  # noqa: F401
    ocr_x_height,  # noqa: F401
    tesseract_exe,  # noqa: F401
)
from .pngio import _bad_png_out  # noqa: F401
from .review import (
    REVIEW_MAX_REPORT,  # noqa: F401
    review,  # noqa: F401
    review_job_text,  # noqa: F401
    review_turn_budget,  # noqa: F401
    run_review,  # noqa: F401
    stage_review,  # noqa: F401
)
from .show import (
    build_show,  # noqa: F401
    show,  # noqa: F401
    show_flow_key,  # noqa: F401
    show_parse_groups,  # noqa: F401
    show_sanitize,  # noqa: F401
    show_split_item,  # noqa: F401
)
from .zoom import (
    build_zoom,  # noqa: F401
    zoom,  # noqa: F401
    zoom_regions,  # noqa: F401
    zoom_resolve,  # noqa: F401
    zoom_tile,  # noqa: F401
    zoom_to_full,  # noqa: F401
)
