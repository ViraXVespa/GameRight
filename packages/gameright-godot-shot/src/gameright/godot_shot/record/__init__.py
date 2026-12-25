"""The record and sweep modes: textsize measurement runs, catalog
movies, the fullmap sweep, and the tutorial captures. Each drives
Godot through the driver module and assembles its evidence —
tables, MP4s, the stitched map, staged frames — afterwards."""
from __future__ import annotations
import json
from ..flows import _cfg_from_flow, _flows_by_name, flow_header_error, load_flow
from .fullmap import (
    fullmap,  # noqa: F401
    stitch_full_map,  # noqa: F401
)
from .movie import movie  # noqa: F401
from .movie_catalog import (
    _movie_marks_line,  # noqa: F401
    _movie_verdict_reasons,  # noqa: F401
    _raw_frame_numbers,  # noqa: F401
    build_movie_list,  # noqa: F401
    movie_catalog_error,  # noqa: F401
)
from .movie_flows import (
    MEDIA_MISSING,  # noqa: F401
    MOVIE_DATA,  # noqa: F401
    MOVIE_HEADER,  # noqa: F401
    _media_clip,  # noqa: F401
    movie_compose,  # noqa: F401
    movie_cut,  # noqa: F401
    movie_marks,  # noqa: F401
    movie_scenario_flow,  # noqa: F401
    movie_state_flow,  # noqa: F401
)
from .textsize import (
    TEXTSIZE_DATA,  # noqa: F401
    textsize_config_error,  # noqa: F401
    textsize_cover_share,  # noqa: F401
    textsize_screen_rows,  # noqa: F401
    textsize_summarize,  # noqa: F401
)
from .textsize_cmd import textsize  # noqa: F401
from .textsize_covers import (
    _load_json_object,  # noqa: F401
    build_textsize,  # noqa: F401
    textsize_cover_error,  # noqa: F401
    textsize_covers,  # noqa: F401
    textsize_table,  # noqa: F401
)
from .tutorial import (
    TUTORIAL_DATA,  # noqa: F401
    TUTORIAL_ID_RE,  # noqa: F401
    tutorial,  # noqa: F401
    tutorial_problems,  # noqa: F401
)
