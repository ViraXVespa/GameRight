from __future__ import annotations
import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _load_generator():
    spec = importlib.util.spec_from_file_location(
        "showcase", ROOT / "tools" / "showcase.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _site_text() -> str:
    """The floor's text, read over a fresh generation (issue
    #736): the deploy serves a fresh generation of the landed
    tree, so the content promises are pinned against what the
    generator produces, not against the committed copy — whose
    freshness is the landing regeneration's office, not a
    PR-time test's."""
    showcase = _load_generator()
    files, problems = showcase.build(ROOT)
    if problems:
        raise AssertionError(f"the generation is not clean: {problems}")
    return "\n".join(
        content for rel, content in sorted(files.items()) if rel.endswith(".html")
    )
