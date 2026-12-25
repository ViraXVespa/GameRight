from __future__ import annotations
import io
import json
import sys
from fakebin import executable_form
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-media" / "src"))

from gameright.core import cli  # noqa: E402
from gameright.godot_shot import pngimg  # noqa: E402








DATA = {"movies": {"intro": {"scenario": "at-camp", "width": 16, "height": 16, "fps": 30}},
        "scenarios": {"at-camp": {"scene": "camp", "steps": []}}, "views": {}, "sets": {}}


SRCS = [str(p / "src") for p in sorted((Path(__file__).resolve().parents[2]).glob("gameright-*"))]


def run_cli(argv):
    stream = io.StringIO()
    return cli.main(argv, stream=stream), stream.getvalue()


def fake_godot(folder: Path, counter: Path, *, tag: str, sleep: bool = False,
               frames: int = 5) -> Path:
    import base64
    png = folder / "seed.png"
    if not png.exists():
        pngimg.write(png, pngimg.Image(64, 64, bytes((10, 20, 30, 255)) * 64 * 64))
    blob = base64.b64encode(png.read_bytes()).decode("ascii")
    script = folder / f"fake-{tag}.py"
    script.write_text(
        "#!/usr/bin/env python3\n"
        "import base64, sys, time\n"
        "from pathlib import Path\n"
        f"BLOB = {blob!r}\n"
        f"COUNTER = {str(counter)!r}\n"
        "argv = sys.argv[1:]\n"
        "if '--write-movie' not in argv:\n"
        "    sys.exit(0)\n"
        "with open(COUNTER, 'a') as fh:\n"
        f"    fh.write({tag!r} + '\\n')\n"
        + ("time.sleep(120)\n" if sleep else "")
        + "stem = Path(argv[argv.index('--write-movie') + 1])\n"
        "out = None\n"
        "for arg in argv:\n"
        "    if arg.startswith('--gameright-shot-out='):\n"
        "        out = Path(arg.split('=', 1)[1])\n"
        "stem.parent.mkdir(parents=True, exist_ok=True)\n"
        f"for i in range({frames}):\n"
        "    (stem.parent / ('f%08d.png' % i)).write_bytes(base64.b64decode(BLOB))\n"
        "if out:\n"
        "    out.parent.mkdir(parents=True, exist_ok=True)\n"
        "    out.write_bytes(base64.b64decode(BLOB))\n"
        "print('SHOT: mark name=start frame=0')\n"
        f"print('SHOT: mark name=end frame={frames - 1}')\n",
        encoding="utf-8")
    script.chmod(0o755)
    return executable_form(script)


def build_tree(base: Path, name: str) -> None:
    root = base / name
    (root / "tools" / "data").mkdir(parents=True)
    (root / "project.godot").write_text("; fake project\n", encoding="utf-8")
    (root / "tools" / "data" / "movies.json").write_text(json.dumps(DATA), encoding="utf-8")


def write_campaign(base: Path, builds: list[dict]) -> Path:
    path = base / "campaign.json"
    path.write_text(json.dumps({"name": "fixture", "builds": builds}), encoding="utf-8")
    return path


def recipe(name: str, godot: Path, **extra) -> dict:
    return {"id": name, "root": name, "movie": "intro", "out": f"clips/{name}.mp4",
            "godot": str(godot), **extra}
