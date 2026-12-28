"""Run the release proof on a scratch copy of the tree."""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

SKIP = {".git", "_logs", ".godot"}
AUTOLOAD = "GameRightReleaseDrive"


def _copy(root: Path, dest: Path) -> None:
    shutil.copytree(root, dest, ignore=lambda d, names: [n for n in names if n in SKIP], symlinks=True)


def _add_drive(proj: Path, drive: str) -> None:
    pg = proj / "project.godot"
    text = pg.read_text(encoding="utf-8") if pg.is_file() else ""
    line = f'{AUTOLOAD}="*res://{drive}"'
    if "[autoload]" in text:
        text = text.replace("[autoload]", "[autoload]\n\n" + line, 1)
    else:
        text = text.rstrip("\n") + "\n\n[autoload]\n\n" + line + "\n"
    pg.write_text(text, encoding="utf-8")


def _run(cmd: list[str], cwd: Path, timeout: float) -> tuple[int | None, str]:
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, f"timeout after {timeout:g}s"
    except OSError as exc:
        return None, f"could not start Godot: {exc}"
    return p.returncode, (p.stdout or "") + (p.stderr or "")


_PLATFORM_SUFFIX = {"macOS": ".zip", "Windows Desktop": ".exe", "Web": ".html",
                    "Android": ".apk", "iOS": ".ipa", "Linux": ".x86_64"}


def _export_name(proj: Path, preset: str) -> str:
    """A scratch export name in the format the preset writes:
    Godot refuses a macOS export under any other suffix (issue #2369)."""
    cfg = proj / "export_presets.cfg"
    text = cfg.read_text(encoding="utf-8", errors="replace") if cfg.is_file() else ""
    for block in re.split(r"(?m)^\[preset\.\d+\]\s*$", text)[1:]:
        head = block.split("\n[", 1)[0]
        fields = dict(re.findall(r'(?m)^(name|platform|export_path)="([^"]*)"', head))
        if fields.get("name") != preset:
            continue
        platform = fields.get("platform", "")
        suffix = Path(fields.get("export_path", "")).suffix
        if platform == "macOS" and suffix not in (".zip", ".app", ".dmg", ".pkg"):
            suffix = ".zip"
        return "game" + (suffix or _PLATFORM_SUFFIX.get(platform, ".bin"))
    return "game.bin"


def prove_release(root: Path, godot: Path, cfg: dict) -> tuple[bool, list[str]]:
    lines: list[str] = []
    with tempfile.TemporaryDirectory(prefix="gameright-release-") as tmp:
        proj = Path(tmp) / "project"
        _copy(root, proj)
        if cfg["drive"]:
            _add_drive(proj, str(cfg["drive"]))
            lines.append(f"drive: {cfg['drive']} added as an autoload in the scratch copy")
        if cfg["preset"]:
            out = Path(tmp) / "export" / _export_name(proj, str(cfg["preset"]))
            out.parent.mkdir()
            code, text = _run([str(godot), "--headless", "--path", str(proj), "--export-release", str(cfg["preset"]), str(out)], proj, cfg["timeout"])
            if code != 0:
                tail = next((ln for ln in reversed(text.splitlines()) if ln.strip()), "no output")
                return False, lines + [f"export of preset {cfg['preset']!r} failed: {tail[:200]}"]
            lines.append(f"export: preset {cfg['preset']!r} exported from the scratch copy")
        code, text = _run([str(godot), "--headless", "--path", str(proj), *cfg["args"]], proj, cfg["timeout"])
    if code is None:
        return False, lines + [f"release run did not finish: {text}"]
    found = cfg["marker"] in text
    errors = [ln for ln in text.splitlines() if "SCRIPT ERROR" in ln or "Parse Error" in ln]
    lines.append(f"run: exit {code}; marker {cfg['marker']!r} {'found' if found else 'missing'}"
                 + (f"; {len(errors)} script error line(s)" if errors else ""))
    if errors:
        lines.append("  " + errors[0].strip()[:200])
    return code == 0 and found and not errors, lines
