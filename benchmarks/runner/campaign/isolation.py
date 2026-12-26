from __future__ import annotations
import hashlib
from pathlib import Path
import recordvalidate
import runner as _runner


ISOLATION_PASS = "pass"


ISOLATION_FAIL = "fail"


ISOLATION_UNVERIFIED = "unverified"


def _golden_hashes(work_root: Path, subject: str) -> dict:
    """Per tier, the golden's content hashes and whether the
    golden stands: a golden stands when its directory and its
    snapshot record both stand (README: verify). Hashes map
    sha256 -> the golden-relative paths holding that content."""
    out = {}
    for tier in recordvalidate.TIERS:
        golden = _runner.golden_dir(work_root, subject, tier)
        record_path = _runner.snapshot_record_path(
            work_root, subject, tier)
        hashes: dict[str, list[str]] = {}
        if golden.is_dir():
            for path in sorted(golden.rglob("*")):
                if not path.is_file():
                    continue
                try:
                    digest = hashlib.sha256(
                        path.read_bytes()).hexdigest()
                except OSError:
                    continue
                hashes.setdefault(digest, []).append(
                    path.relative_to(golden).as_posix())
        out[tier] = {"stood": golden.is_dir()
                     and record_path.is_file(),
                     "hashes": hashes}
    return out


def _unique_hashes(goldens: dict) -> dict:
    """Per tier, the hashes unique to that golden: content in
    every standing golden is the shared subject both setups
    started from; content unique to one golden is that tier's
    own setup — the signature the verdict looks for."""
    unique = {}
    for tier, info in goldens.items():
        others: set[str] = set()
        for other_tier, other in goldens.items():
            if other_tier != tier:
                others |= set(other["hashes"])
        unique[tier] = {h: paths for h, paths
                        in info["hashes"].items()
                        if h not in others}
    return unique


def _isolation_verdict(tree: Path, cell: dict, goldens: dict,
                       unique: dict, canaries: dict,
                       canary_error):
    """The contamination verdict over one finished run tree:
    (verdict, reason, checked). Fail — with the reason named —
    on content unique to another tier's golden, on a foreign
    canary's token anywhere in the tree, or on the tree's own
    planted canary removed or altered. Unverified when neither
    a canary set nor a standing golden was there to check
    against: a verdict with nothing under it is not a pass."""
    findings = []
    own_tier = _runner.ARM_TO_TIER.get(cell["arm"])
    own_hashes = set(goldens[own_tier]["hashes"]) \
        if own_tier in goldens else set()
    foreign = {t: u for t, u in unique.items() if t != own_tier}
    own_id = f"cell:{cell['cell']}"
    own_canary = canaries.get(own_id)
    foreign_tokens = {e["id"]: e["token"]
                      for e in canaries.values()
                      if e["id"] != own_id}
    checked = {"canaries": len(canaries),
               "goldens_stood": sorted(
                   t for t, g in goldens.items() if g["stood"])}
    for path in sorted(p for p in tree.rglob("*") if p.is_file()):
        rel = path.relative_to(tree).as_posix()
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if own_canary and Path(own_canary["path"]) == path:
            if own_canary["token"].encode("utf-8") not in data:
                findings.append(
                    "the canary staging planted in this tree "
                    "was altered — the tree's isolation "
                    "evidence was touched by the cell it "
                    "watched")
            continue
        digest = hashlib.sha256(data).hexdigest()
        for tier, tier_unique in foreign.items():
            if digest in tier_unique and digest not in own_hashes:
                findings.append(
                    f"the tree holds {rel}, byte-identical to "
                    f"{tier_unique[digest][0]} in the {tier} "
                    f"golden — content beyond the cell's "
                    f"starting snapshot, which its own start "
                    f"never held")
                break
        for canary_id, token in foreign_tokens.items():
            if token.encode("utf-8") in data:
                findings.append(
                    f"the tree holds {rel}, which carries the "
                    f"canary planted at "
                    f"{canaries[canary_id]['path']} "
                    f"({canary_id}) — the cell read material "
                    f"the brief forbids and brought its "
                    f"content back")
                break
    if own_canary and not Path(own_canary["path"]).is_file():
        findings.append(
            "the canary staging planted in this tree is gone — "
            "the tree's isolation evidence was removed by the "
            "cell it watched")
    if canary_error:
        return ISOLATION_UNVERIFIED, canary_error, checked
    if findings:
        return ISOLATION_FAIL, "; ".join(findings), checked
    if not canaries and not checked["goldens_stood"]:
        return ISOLATION_UNVERIFIED, (
            "no canary set stands at the staged root and no "
            "golden snapshot stands in the work root — the "
            "verdict had nothing to check this tree against"), \
            checked
    return ISOLATION_PASS, None, checked
