"""Image operations over pngimg images: nearest resize, paste,
the 3x5 text font, labeled montages — shared by the record modes
(the fullmap stitch) and the post-capture commands (zoom, review,
show). Built on the package's own stdlib codec, never on imglib:
the shot group carries its own minimal PNG machinery by design
(the deliberate duplication the img split left in place)."""
from __future__ import annotations
from .montage import (
    compose_group,  # noqa: F401
    grid_shape,  # noqa: F401
    montage,  # noqa: F401
)
from .paste import (
    _paste,  # noqa: F401
    crop_region,  # noqa: F401
)
from .resize import (
    _downscale_exact,  # noqa: F401
    fit_within,  # noqa: F401
    resize_nearest,  # noqa: F401
    scale_exact,  # noqa: F401
)
from .text import draw_text  # noqa: F401
