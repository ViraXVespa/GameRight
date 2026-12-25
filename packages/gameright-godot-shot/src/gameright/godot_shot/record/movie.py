from __future__ import annotations
import json
import shutil
from pathlib import Path
from gameright.core.found import Found, _clip, _missing_root, _rel, _root
from ..driver import (
    _absent_ref_notes,
    _ensure_imported,
    _log_dir,
    _preflight,
    _run_godot,
    _write_run_log,
)
from ..flows import _cfg_from_flow, _flows_by_name, flow_header_error, load_flow
from .movie_flows import MOVIE_DATA, _media_clip, movie_compose, movie_cut, movie_marks
from .textsize_covers import _load_json_object
from .movie_catalog import _movie_marks_line, _movie_verdict_reasons, _raw_frame_numbers, build_movie_list, movie_catalog_error


def movie(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    if not root.is_dir():
        found = _missing_root(root, "the movie catalog")
        ctx.out.extend(found.lines)
        return found.status, found.fields
    data_path = root / MOVIE_DATA
    if not data_path.is_file():
        ctx.out.line(f"No {_rel(root, data_path)} under this root.")
        ctx.out.line("Movies are catalogued in tools/data/movies.json "
                     "(movies, scenarios, views, sets); this tree has none.")
        return "INFO", {"found": 0}
    data, failure = _load_json_object(
        ctx, root, data_path,
        "Movies are catalogued in that file as an object "
        "(movies, scenarios, views, sets); a bare value has "
        "no catalog to read.",
    )
    if failure is not None:
        return failure
    cat_err = movie_catalog_error(data)
    if cat_err:
        ctx.out.line(f"Bad catalog in {_rel(root, data_path)}: {cat_err}.")
        return "FAIL", {"found": 1, "unreadable": 1}
    name = str(getattr(args, "name", "") or "")
    if bool(getattr(args, "list", False)) or not name:
        lines = build_movie_list(data)
        ctx.out.line(f"# shot movie: {len(data.get('movies', {}))} movie(s) in {_rel(root, data_path)}")
        ctx.out.extend(lines)
        return "PASS", {"movies": len(data.get("movies", {})), "found": 1}
    flows = _flows_by_name(root)
    flow, err = movie_compose(data, name, root, flows)
    if err:
        # A named movie that cannot be composed is a refusal, not a
        # survey answer: FAIL, like this command's bad-catalog
        # refusal above and `shot flow` on a missing flow.
        # (Round-17 audit F1.)
        ctx.out.line(f"Cannot compose movie: {err}.")
        return "FAIL", {"found": 0}
    header_err = flow_header_error(flow)
    if header_err:
        # The catalog's own fields are checked at the load; a bad
        # number can still ride in from the flow a scenario cuts,
        # whose header the composed flow inherits.
        ctx.out.line(f"Cannot compose movie: composed flow header {header_err}.")
        return "FAIL", {"found": 0}
    if bool(getattr(args, "dry_run", False)):
        ctx.out.line(f"# shot movie {name}: composed flow (dry run, nothing recorded)")
        for ln in json.dumps(flow, indent=1).splitlines():
            ctx.out.line(ln)
        return "INFO", {"movie": name, "steps": len(flow["steps"]), "found": 1}
    game_arg = str(getattr(args, "game", "") or "")
    game = Path(game_arg).expanduser() if game_arg else root
    binary, blocked = _preflight(game, str(getattr(args, "godot", "") or ""))
    if blocked is not None:
        ctx.out.extend(blocked.lines)
        return blocked.status, blocked.fields
    if shutil.which("ffmpeg") is None:
        ctx.out.line("ffmpeg is not on PATH; the recorded frames cannot be encoded without it.")
        ctx.out.line("It is a declared, required dependency (deps.toml); run `gameright prove deps`.")
        return "FAIL", {"found": 0}
    if _media_clip() is None:
        ctx.out.line("gameright-media is not installed; the recorded frames cannot be encoded without it.")
        ctx.out.line(
            "Shot movie encoding needs gameright-media: "
            'pip install "gameright-godot-shot[movie]" (or pip install gameright-media).'
        )
        return "FAIL", {"found": 0}
    log_dir_arg = getattr(args, "log_dir", None)
    log_base = Path(str(log_dir_arg)).expanduser() if log_dir_arg else root / "_logs" / "movie"
    out_arg = getattr(args, "out", None)
    out = Path(str(out_arg)).expanduser() if out_arg else log_base / name / f"{name}.mp4"
    if not out.is_absolute():
        out = root / out
    work = out.parent
    work.mkdir(parents=True, exist_ok=True)
    (work / "movie-flow.json").write_text(json.dumps(flow, indent=1) + "\n", encoding="utf-8")
    raw = work / "raw"
    shutil.rmtree(raw, ignore_errors=True)
    raw.mkdir(parents=True)
    cfg = _cfg_from_flow(flow)
    show_arg = getattr(args, "show", None)
    show_arg = -1 if show_arg is None else int(show_arg)
    if show_arg not in (-1, 0, 1):
        ctx.out.line(f"Bad --show: {show_arg} is not 0 or 1. "
                     "1 presents the game window while recording, 0 keeps it hidden.")
        return "FAIL", {"movie": name, "found": 0}
    if show_arg >= 0:
        # An explicit --show beats the catalog's own show value;
        # -1 (not asked) leaves the composed flow's value standing.
        cfg.show = show_arg
    cfg.steps = str(work / "movie-flow.json")
    cfg.frames_dir = str(work)
    cfg.movie = str(raw / "f.png")
    timeout = int(getattr(args, "timeout", 1800) or 1800)
    _ensure_imported(game, binary, timeout)
    ref_notes = _absent_ref_notes(game)
    outcome = _run_godot(game, binary, work / "end.png", cfg, timeout)
    at = movie_marks(outcome.output.splitlines())
    lines = [f"# shot movie: {name} scenario={data['movies'][name].get('scenario')} game={game}"]
    lines += ref_notes
    lines += outcome.lines
    lenient = bool(getattr(args, "lenient", False))
    end_reached = "end" in at
    over_failure = False
    if outcome.status != "PASS" or not end_reached:
        reasons = _movie_verdict_reasons(outcome)
        if lenient and end_reached and outcome.status != "PASS":
            # --lenient (#233): the recording is complete; only the
            # verdict stands in the way. Cut anyway, with the
            # failures stated in the output and the result — the
            # clip never poses as a clean PASS.
            lines.append(
                "--lenient: cutting the clip anyway, over the failed verdict: "
                + "; ".join(reasons) + ".")
            over_failure = True
        else:
            # A refused cut says what actually stopped it (#230):
            # the verdict's real reasons, and the marks' true
            # state — never a missed end mark that was reached.
            if outcome.status != "PASS":
                lines.append(
                    f"no clip was cut: the run's verdict is {outcome.status}: "
                    + "; ".join(reasons) + ".")
            else:
                lines.append(
                    "no clip was cut: the run passed its verdict, but the "
                    "recording never reached its end mark.")
            lines.append(_movie_marks_line(at))
            kept = _raw_frame_numbers(raw)
            if kept:
                hint = ("re-run with --lenient to cut over the failed verdict, or "
                        "re-encode the frames with gameright-media's clip tools"
                        if outcome.status != "PASS" and end_reached else
                        "re-encode the frames with gameright-media's clip tools")
                lines.append(
                    f"raw frames kept: {len(kept)} frame(s) in {_rel(root, raw)}"
                    f" — the footage is not lost: {hint}.")
            else:
                lines.append("no raw frames were written; there is no footage to recover.")
            ctx.out.extend(lines)
            fields = dict(outcome.fields)
            fields["movie"] = name
            fields["raw_frames"] = len(kept)
            _write_run_log(root, log_base, lines, "FAIL", fields,
                           engine_output=outcome.output)
            return "FAIL", fields
    first, count, cut_err = movie_cut(
        raw, at, int(flow["fixed_fps"]), out, (int(flow["width"]), int(flow["height"])))
    if cut_err:
        lines.append(f"cut failed: {cut_err}")
        ctx.out.extend(lines)
        return "FAIL", {"movie": name, "found": 1}
    if not bool(getattr(args, "keep_raw", False)):
        shutil.rmtree(raw, ignore_errors=True)
    info_line = ""
    try:
        from gameright.media import clip as media_clip

        got = media_clip.info(out)
        info_line = f"clip: {_rel(root, out)} {got['w']}x{got['h']} fps={got['fps']} sec={got['sec']} mb={got['mb']}"
    except Exception as exc:  # ffprobe trouble is reported, not fatal
        info_line = f"clip: {_rel(root, out)} (ffprobe could not read it back: {exc})"
    lines.append(f"frames {first}..{first + count - 1} ({count}) -> {out}")
    lines.append(info_line)
    ctx.out.extend(lines)
    if over_failure:
        # The clip exists, but the run's verdict stands: the result
        # stays FAIL and carries the failures the cut was made over.
        fields = {"movie": name, "out": str(out), "frames": count, "found": 1,
                  "lenient": 1, "verdict": outcome.status,
                  "errors": int(outcome.fields.get("errors", 0) or 0)}
        _write_run_log(root, log_base, lines, "FAIL", fields,
                       engine_output=outcome.output)
        ctx.out.line(f"run log: {_rel(root, log_base)} (read it back with `gameright look summary movie`)")
        return "FAIL", fields
    fields = {"movie": name, "out": str(out), "frames": count, "found": 1}
    _write_run_log(root, log_base, lines, "PASS", fields,
                   engine_output=outcome.output)
    ctx.out.line(f"run log: {_rel(root, log_base)} (read it back with `gameright look summary movie`)")
    return "PASS", fields
