"""Probe capture_argv for the shot flags a consumer has to honour.

Every ``--gameright-shot*`` token is bound to the ShotConfig field
(or the out path) whose perturbation moves it. A token no probe
explains raises ProtocolGenError — the artifact is not written
around a flag the derivation guessed.
"""
from __future__ import annotations

import dataclasses
from pathlib import Path

from .protocol import ShotConfig, capture_argv
from .protocol_shape import (
    ProtocolGenError,
    _ABSENT,
    _affected,
    _presence,
    _sig,
    _value_shape,
)


def _tokens(cfg: ShotConfig, out: Path) -> list[tuple[str, str | None]]:
    argv = capture_argv("godot", Path("."), out, cfg)
    rest = argv[argv.index("--") + 1 :]
    found = []
    for arg in rest:
        if not arg.startswith("--gameright-shot"):
            raise ProtocolGenError(f"unexplained argument after --: {arg}")
        if "=" in arg:
            name, value = arg.split("=", 1)
            found.append((name, value))
        else:
            found.append((arg, None))
    return found


def _flagmap(cfg: ShotConfig, out: Path) -> dict[str, str | None]:
    return dict(_tokens(cfg, out))


def _samples(value: object) -> list:
    if isinstance(value, bool):
        vals: list = [False, True]
    elif isinstance(value, int):
        vals = [-5, -1, 0, 1, 2, 9, value]
    elif isinstance(value, float):
        vals = [-1.0, 0.0, 1.5, 2.0, value]
    elif isinstance(value, str):
        vals = ["", "alpha", "beta", value]
    else:
        raise ProtocolGenError(f"no probe samples for {type(value).__name__}")
    out: list = []
    for item in vals:
        if item not in out:
            out.append(item)
    return out


def _enabled() -> ShotConfig:
    """A config that turns every conditional shot flag on."""
    return ShotConfig(
        scene="alpha", seed=9, floor=2, zoom=1.5, px="px", pz="pz",
        scale=9, width=9, height=2, settle_ms=9, hud=1, show=1,
        fixed_fps=9, aim_line=False, no_pixels=True, steps="steps.json",
        frames_dir="frames", movie="movie", texts=True, dpr=1.5,
    )


def _observe() -> dict:
    fields = [item.name for item in dataclasses.fields(ShotConfig)]
    base = ShotConfig()
    pinned = Path("out.png")
    runs = []
    for name in fields:
        for sample in _samples(getattr(base, name)):
            cfg = dataclasses.replace(base, **{name: sample})
            runs.append((name, sample, _flagmap(cfg, pinned)))
    outs = [Path("a.png"), Path("b.png"), Path("sub") / "c.png"]
    out_runs = [(path, _flagmap(base, path)) for path in outs]
    names: set[str] = set()
    for _, _, mapping in runs:
        names.update(mapping)
    for _, mapping in out_runs:
        names.update(mapping)
    by_flag = {}
    for flag in names:
        pairs = {name: [] for name in fields}
        for name, sample, mapping in runs:
            pairs[name].append((sample, mapping.get(flag, _ABSENT)))
        out_pairs = [(path, mapping.get(flag, _ABSENT)) for path, mapping in out_runs]
        by_flag[flag] = (pairs, out_pairs)
    return by_flag


def _override(flag: str, pairs: dict) -> dict | None:
    affected = _affected(pairs)
    if len(affected) != 2:
        return None

    def is_base(name: str) -> bool:
        return all(value == item for item, value in pairs[name])

    def is_over(name: str, base: str) -> bool:
        nonempty = [(item, value) for item, value in pairs[name] if item != ""]
        empty = [value for item, value in pairs[name] if item == ""]
        default = getattr(ShotConfig(), base)
        return bool(empty and nonempty) and all(value == item for item, value in nonempty) and all(value == default for value in empty)

    left, right = affected
    if is_base(left) and is_over(right, left):
        base, over = left, right
    elif is_base(right) and is_over(left, right):
        base, over = right, left
    else:
        return None
    plain = _flagmap(ShotConfig(**{base: "alpha", over: ""}), Path("out.png"))
    covered = _flagmap(ShotConfig(**{base: "alpha", over: "beta"}), Path("out.png"))
    if plain.get(flag) != "alpha" or covered.get(flag) != "beta":
        return None
    return {
        "flag": flag,
        "presence": "always",
        "source": base,
        "override": {"source": over, "when": "nonempty"},
        "value": {"shape": "str"},
    }


def _spec_for(flag: str, pairs: dict, out_pairs: list) -> dict:
    affected = _affected(pairs)
    out_moves = len({_sig(value) for _, value in out_pairs}) > 1
    if not affected and not out_moves:
        values = {_sig(value) for samples in pairs.values() for _, value in samples}
        if values == {("val", None)}:
            return {"flag": flag, "presence": "always", "value": {"shape": "bare"}}
        raise ProtocolGenError(f"{flag}: constant value has no source field")
    if out_moves and affected:
        raise ProtocolGenError(f"{flag}: bound to {affected} and to the out path")
    if out_moves:
        presence, when = _presence("out", out_pairs)
        spec = {"flag": flag, "presence": presence, "source": "out", "value": _value_shape(flag, out_pairs)}
        if when:
            spec["when"] = when
        return spec
    if len(affected) == 2:
        spec = _override(flag, pairs)
        if spec is None:
            raise ProtocolGenError(f"{flag}: {affected} affect it and neither overrides")
        return spec
    if len(affected) != 1:
        raise ProtocolGenError(f"{flag}: affected by {affected}")
    field = affected[0]
    presence, when = _presence(field, pairs[field])
    spec = {"flag": flag, "presence": presence, "source": field, "value": _value_shape(flag, pairs[field])}
    if when:
        spec["when"] = when
    return spec


def derive_flags() -> list[dict]:
    """Flag specs probed from capture_argv, in the fully-set flag order."""
    observed = _observe()
    order = [name for name, _ in _tokens(_enabled(), Path("out.png"))]
    missing = set(observed) - set(order)
    if missing:
        raise ProtocolGenError(
            "capture_argv emits shot flags the fully-set config hides: "
            + ", ".join(sorted(missing))
        )
    specs = []
    for flag in order:
        pairs, out_pairs = observed[flag]
        specs.append(_spec_for(flag, pairs, out_pairs))
    return specs


def _holds(spec: dict, cfg: ShotConfig) -> bool:
    if spec["presence"] == "always":
        return True
    when = spec["when"]
    source = getattr(cfg, when["source"])
    if "gt" in when:
        return source > when["gt"]
    if when.get("nonempty"):
        return source != ""
    if "is" in when:
        return bool(source) is bool(when["is"])
    raise ProtocolGenError(f"{spec['flag']}: presence cannot be evaluated")


def _spell(spec: dict, cfg: ShotConfig, out: Path) -> str | None:
    shape = spec["value"]
    if shape["shape"] == "bare":
        return None
    if shape["shape"] == "const":
        return shape["const"]
    raw = out if spec.get("source") == "out" else getattr(cfg, spec["source"])
    over = spec.get("override")
    if over and over["when"] == "nonempty" and getattr(cfg, over["source"]) != "":
        raw = getattr(cfg, over["source"])
    if shape["shape"] == "int":
        number = int(raw)
        if "clamp_min" in shape:
            number = max(shape["clamp_min"], number)
        if shape.get("map") == "nonzero-to-1":
            number = 1 if number else 0
        return str(number)
    if shape["shape"] == "float":
        return "%g" % float(raw) if shape.get("format") == "%g" else str(raw)
    if shape["shape"] == "str":
        return str(raw)
    if shape["shape"] == "path":
        return str(Path(str(raw)).resolve()) if shape.get("resolved") else str(raw)
    raise ProtocolGenError(f"{spec['flag']}: shape {shape['shape']} cannot be spelled")


def predicted_tokens(cfg: ShotConfig, out: Path, specs: list | None = None) -> list[str]:
    """The ``--gameright-shot*`` tokens the derived spec says capture_argv emits."""
    if specs is None:
        specs = checked_flags()
    tokens = []
    for spec in specs:
        if _holds(spec, cfg):
            value = _spell(spec, cfg, out)
            tokens.append(spec["flag"] if value is None else f"{spec['flag']}={value}")
    return tokens


def verify_flags(specs: list) -> None:
    """Refuse a spec that does not predict capture_argv, token for token."""
    cases = [ShotConfig(), _enabled(), ShotConfig(scene="alpha", scene_flag="beta")]
    cases.append(ShotConfig(scene="alpha", scene_flag=""))
    base = ShotConfig()
    for item in dataclasses.fields(ShotConfig):
        for sample in _samples(getattr(base, item.name)):
            cases.append(dataclasses.replace(base, **{item.name: sample}))
    cases.append(ShotConfig(
        hud=0, seed=0, floor=0, settle_ms=-4, width=0, height=8, dpr=2.0,
        aim_line=True, movie="m", texts=True, no_pixels=True, steps="s.json",
        frames_dir="fr", px="p", pz="", show=1, zoom=2.0, fixed_fps=30,
        scene_flag="over",
    ))
    known = {spec["flag"] for spec in specs}
    for cfg in cases:
        for out in (Path("out.png"), Path("other.png"), Path("sub") / "c.png"):
            got = [name if value is None else f"{name}={value}" for name, value in _tokens(cfg, out)]
            extra = {name for name, _ in _tokens(cfg, out)} - known
            if extra:
                raise ProtocolGenError(
                    "capture_argv emits shot flags the spec does not explain: "
                    + ", ".join(sorted(extra))
                )
            want = predicted_tokens(cfg, out, specs)
            if got != want:
                raise ProtocolGenError(f"spec does not predict capture_argv: got {got} want {want}")


def checked_flags() -> list[dict]:
    specs = derive_flags()
    verify_flags(specs)
    return specs
