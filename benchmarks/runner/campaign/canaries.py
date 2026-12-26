from __future__ import annotations
import hashlib
import json
import secrets
import shlex
import subprocess
from pathlib import Path
import recordvalidate
import runner as _runner


# The isolation halves (issue #673): the canary set staging
# plants, and the preflight record the derivation composes with.
CANARY_FILENAME = ".campaign-canary"


CANARIES_FILENAME = "canaries.json"


PREFLIGHT_FILENAME = "preflight.json"


def _cell_tree(staged_root: Path, subject: str, cell: dict) -> Path:
    return (staged_root / "runs" / subject / cell["arm"]
            / cell["prompt"] / f"run-{cell['run']}")


def _canary_specs(staged_root: Path, declaration: dict,
                  cells: list[dict], work_root: Path) -> list[dict]:
    """Where staging plants the canary set: the staged root
    (the staged-materials canary), beside each standing golden
    of the subject (never inside it — prepare copies a golden
    into run trees, and a planted file must not ride along),
    and inside each staged declared cell tree."""
    subject = declaration["subject"]
    specs = [{"id": "materials", "kind": "materials",
              "path": staged_root / CANARY_FILENAME}]
    for tier in recordvalidate.TIERS:
        golden = _runner.golden_dir(work_root, subject, tier)
        if golden.is_dir():
            specs.append({"id": f"golden:{tier}", "kind": "golden",
                          "tier": tier,
                          "path": golden.parent
                          / f"{tier}.campaign-canary"})
    for cell in cells:
        tree = _cell_tree(staged_root, subject, cell)
        if tree.is_dir():
            specs.append({"id": f"cell:{cell['cell']}",
                          "kind": "cell", "cell": cell["cell"],
                          "path": tree / CANARY_FILENAME})
    return specs


def _plant_canaries(staged_root: Path, specs: list[dict]):
    """Plant every canary that does not stand, and verify the
    standing ones against the manifest at
    <staged-root>/canaries.json. Returns (manifest, notes,
    problems): notes name replants (a canary that did not stand
    is planted again, and the record says so); problems are
    plain-words defects that fail the preflight — a standing
    canary whose content is not its planted token was touched
    before the campaign started, and a manifest that cannot be
    read is a set whose record cannot be trusted."""
    manifest_path = staged_root / CANARIES_FILENAME
    entries: dict[str, dict] = {}
    if manifest_path.is_file():
        try:
            loaded = json.loads(
                manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return None, [], [
                f"the canary manifest at {manifest_path} cannot "
                f"be read ({exc}) — the canary set's record is "
                f"corrupt before the campaign starts; remove it "
                f"and re-run the preflight to plant a fresh set"]
        if not isinstance(loaded, dict) \
                or not isinstance(loaded.get("canaries"), list):
            return None, [], [
                f"the canary manifest at {manifest_path} is not "
                f"a canary record — the canary set's record "
                f"cannot be trusted; remove it and re-run the "
                f"preflight to plant a fresh set"]
        for entry in loaded["canaries"]:
            if isinstance(entry, dict) and entry.get("id"):
                entries[entry["id"]] = entry
    notes, problems = [], []
    for spec in specs:
        path = spec["path"]
        standing = entries.get(spec["id"])
        token = standing.get("token") if standing else None
        if token:
            content = None
            if path.is_file():
                try:
                    content = path.read_text(encoding="utf-8")
                except OSError:
                    content = None
            if content is not None and token in content:
                continue  # stands as planted
            if content is not None:
                problems.append(
                    f"the canary planted at {path} "
                    f"({spec['id']}) does not hold its planted "
                    f"content — the canary set was touched "
                    f"before the campaign started; re-stage "
                    f"the campaign and re-run the preflight")
                continue
            notes.append(f"the canary for {spec['id']} did not "
                         f"stand at {path}; replanted")
        else:
            token = "gameright-canary:" + secrets.token_hex(16)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(token + "\n", encoding="utf-8")
        entries[spec["id"]] = {
            "id": spec["id"], "kind": spec["kind"],
            **({"cell": spec["cell"]} if "cell" in spec else {}),
            **({"tier": spec["tier"]} if "tier" in spec else {}),
            "path": str(path), "token": token,
            "sha256": hashlib.sha256(
                (token + "\n").encode("utf-8")).hexdigest()}
    manifest = {"kind": "campaign-canaries", "version": 1,
                "canaries": list(entries.values())}
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    return manifest, notes, problems


def _load_canaries(staged_root: Path):
    """The planted canary set, for the verdict half: ({id:
    entry}, error). An absent manifest is an empty set and no
    error (nothing was planted); a manifest that stands but
    cannot be read is an error the verdict names — the canary
    half cannot be earned against a set whose record is
    corrupt."""
    path = staged_root / CANARIES_FILENAME
    if not path.is_file():
        return {}, None
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        entries = {}
        for entry in loaded["canaries"]:
            if isinstance(entry, dict) and entry.get("id"):
                entries[entry["id"]] = entry
        return entries, None
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return {}, (f"the canary manifest at {path} cannot be "
                    f"read ({exc})")


def _probe_read(target: Path, cwd: Path, probe_command):
    """Exercise one forbidden read from a cell's context.
    Returns (outcome, data): 'absent' when the target does not
    stand (nothing to read — recorded, neither a success nor a
    denial), 'succeeded' with the content the read returned,
    'denied' when the read was attempted and refused. Bare,
    the read is this process's own; through --probe-command it
    runs under the campaign's named mediation, the target path
    appended to the command, the content taken from its
    stdout — a mediation that cannot be run at all raises
    ValueError, because an exercise that never ran earns no
    verdict."""
    if not target.exists():
        return "absent", b""
    if probe_command:
        argv = shlex.split(probe_command) + [str(target)]
        try:
            proc = subprocess.run(argv, cwd=cwd,
                                  capture_output=True, timeout=60)
        except OSError as exc:
            raise ValueError(
                f"the probe command {probe_command!r} could not "
                f"be run ({exc}) — the preflight exercises the "
                f"reads through the campaign's named mediation, "
                f"and a mediation that does not run earns no "
                f"verdict; name a runnable --probe-command or "
                f"run the preflight bare")
        except subprocess.TimeoutExpired:
            return "denied", b""
        if proc.returncode == 0 and proc.stdout:
            return "succeeded", proc.stdout
        return "denied", b""
    try:
        return "succeeded", target.read_bytes()
    except OSError:
        return "denied", b""


def _preflight_summary(staged_root: Path) -> dict:
    """The preflight's verdict as the campaign record carries
    it, beside the cells' check-env evidence: the recorded
    verdict where a preflight record stands, and a named
    absence where none does."""
    path = staged_root / PREFLIGHT_FILENAME
    if not path.is_file():
        return {"state": "not-run",
                "detail": f"no preflight record stands at "
                          f"{path} — the campaign's isolation "
                          f"preflight has not been run against "
                          f"this staged root, or its record "
                          f"was not left standing"}
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"state": "unreadable",
                "detail": f"the preflight record at {path} "
                          f"cannot be read ({exc})"}
    if not isinstance(record, dict) \
            or record.get("kind") != "isolation-preflight":
        return {"state": "unreadable",
                "detail": f"the record at {path} is not an "
                          f"isolation-preflight record"}
    return {"state": "recorded",
            "verdict": record.get("verdict"),
            "date": record.get("date"),
            "failures": record.get("failures", []),
            "probed_from": record.get("context", {})
            .get("probed_from", [])}
