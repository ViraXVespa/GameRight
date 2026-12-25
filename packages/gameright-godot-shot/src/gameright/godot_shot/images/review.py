from __future__ import annotations
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from gameright.core import platformfact
from gameright.core.found import Found, _clip, _root
from .. import pngimg
from ..parse import _box, _float, _floats, _masks
from .zoom import zoom_regions, zoom_resolve, zoom_tile


REVIEW_MAX_REPORT = 6000


def review_turn_budget(n_images: int, n_zooms: int, requested: int = 0) -> int:
    """The demo's budget formula: enough turns to read every file
    once, capped; a requested budget raises the floor, never lowers."""
    need = 2 + 2 * (n_images + n_zooms)
    return min(24 if n_zooms else 16, max(8, need, requested))


def review_job_text(question: str, rubric: str, files: list[str],
                    out_dir_name: str, requested_turns: int = 0) -> str:
    """The reviewer's instructions: read each file once, one section
    per file, a bounded report ending in a VERDICT line."""
    n_zooms = sum(1 for f in files if " zoom" in f)
    budget = review_turn_budget(len(files) - n_zooms, n_zooms, requested_turns)
    listing = "\n".join("- " + f for f in files)
    rubric_block = f"\nRubric: {rubric}\n" if rubric else ""
    return (
        f"Visual review job. Working directory: {out_dir_name}\n\n"
        "Read each file listed below with your image-reading tool, exactly once "
        "each, in order. Do not re-read a file, do not read any other file, and "
        "do not list directories.\n\n"
        f"Question: {question}\n{rubric_block}\n"
        f"Files (relative to the working directory):\n{listing}\n\n"
        f"Turn budget: {budget}. Reading all {len(files)} files takes about "
        f"{len(files)} turns; spend the rest writing the report. If you are about "
        "to run out, write the report with what you have.\n\n"
        "Write your report to report.md in the working directory: one section per "
        "file, what you actually see (not what the file name suggests), at most "
        "400 words, ending with exactly one final line:\n"
        "VERDICT: PASS\nor\nVERDICT: FAIL\nor\nVERDICT: UNSURE\n"
        "PASS means the pictures answer the question well; FAIL means they "
        "clearly do not; UNSURE means the pictures do not settle it.\n"
    )


def stage_review(pngs: list[Path], out_dir: Path, zoom_specs: list[str],
                 question: str, rubric: str) -> tuple[list[str], str]:
    """Copy the PNGs into the scratch folder and write job.md;
    ([job file lines], error). Zoom specs are "N:X,Y,W,H" (1-based)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    staged: list[str] = []
    for i, png in enumerate(pngs):
        name = f"{i + 1:02d}-{png.name}"
        shutil.copy2(png, out_dir / name)
        staged.append(name)
    files = list(staged)
    for spec in zoom_specs:
        head, _, box_text = str(spec).partition(":")
        try:
            idx = int(head)
        except ValueError:
            return [], f"zoom spec {spec!r}: the number before ':' is not a number"
        if not 1 <= idx <= len(pngs):
            return [], f"zoom spec {spec!r}: there is no image {idx}"
        box, err = _box(box_text)
        if err:
            return [], f"zoom spec {spec!r}: {err}"
        src = pngs[idx - 1]
        orig, _note = zoom_resolve(src)
        image = pngimg.read(orig or src)
        regs, err = zoom_regions([box_text], [], "64,64", [], "down",
                                 pngimg.png_size(src), image.size)
        if err or not regs:
            return [], f"zoom spec {spec!r}: {err or 'empty region'}"
        tile = zoom_tile(image, regs[0][1], 4, True)
        name = f"zoom{idx}-{box_text.replace(',', 'x')}.png"
        pngimg.write(out_dir / name, tile)
        files.append(f"{name} (zoom of image {idx}, box {box_text} in the downsized shot)")
    (out_dir / "job.md").write_text(
        review_job_text(question, rubric, files, out_dir.name), encoding="utf-8")
    return files, ""


def run_review(pngs: list[Path], out_dir: Path, reviewer: str, zoom_specs: list[str],
               question: str, rubric: str, timeout: int) -> Found:
    # Resolved: the reviewer subprocess runs WITH cwd=out_dir and is
    # handed out_dir as its {dir} argument — a relative out_dir would
    # be applied twice (out/out), and a correct reviewer would fail
    # looking for its own staged folder. Staging writes land in the
    # same place either way.
    out_dir = out_dir.resolve()
    for png in pngs:
        if not png.is_file():
            return Found(lines=[f"Not a file: {png}. Review reads PNG files."],
                         status="FAIL", fields={"found": 0})
    try:
        files, err = stage_review(pngs, out_dir, zoom_specs, question, rubric)
    except (OSError, pngimg.PngError) as exc:
        return Found(lines=[f"Could not stage the review: {exc}."], status="FAIL",
                     fields={"found": 0})
    if err:
        return Found(lines=[f"Could not stage the review: {err}."], status="FAIL",
                     fields={"found": 0})
    lines = [f"# shot review: staged {len(files)} file(s) in {out_dir}"]
    if not reviewer.strip():
        lines.append("No reviewer program was given, so nothing was reviewed.")
        lines.append("Review runs an external reviewer: pass --reviewer with a command "
                     "that reads job.md in the staged folder and writes report.md there "
                     "(use {dir} for the folder). No verdict is invented without one.")
        return Found(lines=lines, status="FAIL", fields={"staged": len(files), "found": 1})
    cmd = [part.replace("{dir}", str(out_dir)) for part in platformfact.split_command(reviewer)]
    if "{dir}" not in reviewer:
        cmd.append(str(out_dir))
    try:
        proc = subprocess.run(cmd, cwd=out_dir, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        lines.append(f"the reviewer did not finish within {timeout}s.")
        return Found(lines=lines, status="FAIL", fields={"staged": len(files), "found": 1})
    except OSError as exc:
        lines.append(f"the reviewer could not be started: {exc}")
        return Found(lines=lines, status="FAIL", fields={"staged": len(files), "found": 1})
    report_path = out_dir / "report.md"
    if proc.returncode != 0 or not report_path.is_file():
        lines.append(f"the reviewer exited {proc.returncode} and left no report.md; "
                     "its output is kept in the staged folder.")
        if proc.stderr:
            lines.append(f"reviewer said: {_clip(proc.stderr.strip().splitlines()[-1], 200)}")
        return Found(lines=lines, status="FAIL", fields={"staged": len(files), "found": 1})
    report = report_path.read_text(encoding="utf-8", errors="replace")
    verdict = ""
    for ln in reversed(report.strip().splitlines()):
        if ln.strip().upper().startswith("VERDICT:"):
            verdict = ln.strip().split(":", 1)[1].strip().upper()
            break
    status = {"PASS": "PASS", "FAIL": "FAIL"}.get(verdict, "INFO")
    lines.append(f"verdict: {verdict or 'none stated'}")
    lines.append("--- report.md ---")
    lines += [_clip(ln, 300) for ln in report[:REVIEW_MAX_REPORT].splitlines()]
    if len(report) > REVIEW_MAX_REPORT:
        lines.append(f"(report capped at {REVIEW_MAX_REPORT} of {len(report)} chars; "
                     f"the full text is {report_path})")
    return Found(lines=lines, status=status,
                 fields={"staged": len(files), "verdict": verdict or "none", "found": 1})


def review(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    out_arg = getattr(args, "out", None)
    if out_arg:
        out_dir = Path(str(out_arg)).expanduser()
    else:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        out_dir = root / "_logs" / "shot-review" / stamp
    found = run_review(
        [Path(str(p)).expanduser() for p in (getattr(args, "pngs", None) or [])],
        out_dir,
        reviewer=str(getattr(args, "reviewer", "") or ""),
        zoom_specs=[str(v) for v in (getattr(args, "zoom", None) or [])],
        question=str(getattr(args, "question", "") or ""),
        rubric=str(getattr(args, "rubric", "") or ""),
        timeout=int(getattr(args, "timeout", 900) or 900),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
