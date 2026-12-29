"""The bench declaration form (issue #1360).

One JSON file in the consumer tree declares every bench subject
as data — the demo declared only its web flows this way
(tools/data/web-perf-flows.json) and hardcoded its frame
subjects as game flags in runner code; the generalized form
declares all of them the same way, so the machinery runs any
tree's subjects without carrying any tree's names.

Default path: tools/data/bench.json under the tree root
(--decl overrides). Sections, each optional except the one a
command reads:

  machine    the record's machine identity (see bench.env)
  hitch_path the hitch sink's intake path (default "/hitch")
  shell      {"boot_id": the web shell's boot element id,
              "music_global": the page global naming the music
              context, for the web audio probe}
  subjects   frame subjects: {name: {flag, args, query,
              timeout_sec, split_keys, web_export}}
  flows      web flows in the demo's form: {name: {steps,
              query, boot, assert, assert_phase, playtest,
              marks_only, audio, mbps, expect_change,
              play_expect, play_limits}, "_boot": [steps]}
  desktop    {"builds": {name: {preset, binary, export_flag}},
              "phases": [{name, sec, before, during, load}],
              "record": a markdown file --write-md appends to}
  bars       {fill_id, track_id, pct_id, status_id, boot_id,
              trace, boot_query}
  loads      timing legs: {name: {flag, title, timeout_sec}}

A missing file, an unreadable file, or a subject the file does
not name is a plain-words refusal — the machinery guesses
nothing about a tree it was not told.
"""
from __future__ import annotations

import json
from pathlib import Path

DEFAULT_DECL = "tools/data/bench.json"


class DeclRefusal(Exception):
    """The declaration cannot carry the act asked of it; the
    message is the plain-words refusal the command returns."""


def load_decl(root: Path, decl_arg: str = "") -> tuple[dict, Path]:
    path = (root / decl_arg) if decl_arg else (root / DEFAULT_DECL)
    if not path.is_file():
        raise DeclRefusal(
            "no bench declaration at %s — the bench machinery runs declared subjects only; "
            "declare the tree's subjects there (docs/godot/bench.md) or pass --decl" % path
        )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DeclRefusal("bench declaration at %s is not readable JSON: %s" % (path, exc))
    if not isinstance(data, dict):
        raise DeclRefusal("bench declaration at %s is not a JSON object" % path)
    return data, path


def section(decl: dict, name: str) -> dict:
    data = decl.get(name)
    return data if isinstance(data, dict) else {}


def subject(decl: dict, name: str) -> dict:
    found = section(decl, "subjects").get(name)
    if not isinstance(found, dict) or not found.get("flag"):
        raise DeclRefusal(
            "the bench declaration names no frame subject %r with a game flag — "
            "subjects standing: %s" % (name, ", ".join(sorted(section(decl, "subjects"))) or "(none)")
        )
    return found


def flows(decl: dict) -> tuple[list[dict], dict]:
    """(the shared boot steps, the named flows) — the demo's
    `_boot` key is a step list prepended to flows that ask."""
    data = section(decl, "flows")
    boot = data.get("_boot")
    named = {k: v for k, v in data.items() if k != "_boot" and isinstance(v, dict)}
    return (boot if isinstance(boot, list) else []), named


def flow(decl: dict, name: str) -> dict:
    _, named = flows(decl)
    if name not in named:
        raise DeclRefusal(
            "the bench declaration names no web flow %r — flows standing: %s"
            % (name, ", ".join(sorted(named)) or "(none)")
        )
    return named[name]


def load_leg(decl: dict, name: str) -> dict:
    found = section(decl, "loads").get(name)
    if not isinstance(found, dict) or not found.get("flag"):
        raise DeclRefusal(
            "the bench declaration names no load leg %r with a game flag — "
            "legs standing: %s" % (name, ", ".join(sorted(section(decl, "loads"))) or "(none)")
        )
    return found


def hitch_path(decl: dict) -> str:
    return str(decl.get("hitch_path") or "/hitch")


def shell(decl: dict) -> dict:
    return section(decl, "shell")
