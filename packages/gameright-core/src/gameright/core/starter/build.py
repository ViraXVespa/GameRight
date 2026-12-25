from __future__ import annotations
from ..found import (
    Found,
    _missing_root,
    _rel,
    _root,
    _tree_root_from,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from .run import _Run
from .author import _starter_author
from .declare import _starter_declare
from .finish import _starter_finish
from .record import _starter_record
from .resolve import _starter_resolve
from .write import _starter_write


def build_starter(root, *, topic: str = "first-topic",
                  surfaces: tuple[str, ...] | list[str] = (),
                  code_roots: tuple[str, ...] | list[str] = (),
                  modules: tuple[str, ...] | list[str] = (),
                  languages: tuple[str, ...] | list[str] = (),
                  machines: tuple[str, ...] | list[str] = (),
                  tool_areas: tuple[str, ...] | list[str] = (),
                  routes: tuple[str, ...] | list[str] = (),
                  agents: tuple[str, ...] | list[str] = (),
                  scenario: str | None = None,
                  engine: str | None = None,
                  source_control: str | None = None,
                  read_only: str | None = None,
                  understand_web_search: str | None = None,
                  roadmap_mode: str = "milestones",
                  force: bool = False,
                  available: set[str] | None = None) -> Found:
    """Lay the starter down under ``root``. ``available`` is the
    set of registered command ids the generator dispatches check
    against; None reads the live registry (tests inject it to
    pin the missing-toolset refusal in any environment)."""
    s = _Run()
    s.root = root
    s.topic = topic
    s.surfaces = surfaces
    s.code_roots = code_roots
    s.modules = modules
    s.languages = languages
    s.machines = machines
    s.tool_areas = tool_areas
    s.routes = routes
    s.agents = agents
    s.scenario = scenario
    s.engine = engine
    s.source_control = source_control
    s.read_only = read_only
    s.understand_web_search = understand_web_search
    s.roadmap_mode = roadmap_mode
    s.force = force
    s.available = available

    refused = _starter_resolve(s)
    if refused is not None:
        return refused
    refused = _starter_declare(s)
    if refused is not None:
        return refused
    refused = _starter_author(s)
    if refused is not None:
        return refused
    refused = _starter_write(s)
    if refused is not None:
        return refused
    refused = _starter_record(s)
    if refused is not None:
        return refused
    return _starter_finish(s)
