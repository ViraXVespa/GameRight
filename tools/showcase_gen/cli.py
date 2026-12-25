from __future__ import annotations
import argparse
from pathlib import Path
from .build import _build_site
from .catalog import catalog_stamp, stamp_text
from .story_assets import _story_assets


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate the GameRight showcase site into site/."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Write nothing; RESULT FAIL if site/ differs from a fresh generation.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="Repo root (default: the tree holding this script).",
    )
    args = parser.parse_args(argv)
    root = args.root
    files, problems, groups, stamp = _build_site(root)
    if problems:
        for problem in problems:
            print(f"problem: {problem}")
        print(f"RESULT FAIL problems={len(problems)}")
        return 1
    site = root / "site"
    total_commands = sum(len(g["commands"]) for g in groups)
    if args.check:
        current_stamp = stamp
        stale = []
        for rel, content in sorted(files.items()):
            path = site / rel
            if not path.is_file():
                stale.append(rel)
                print(
                    f"missing: site/{rel} — the page is absent, so it "
                    "carries no producer stamp; regenerate it"
                )
                continue
            committed = path.read_text(encoding="utf-8")
            if committed == content:
                continue
            stale.append(rel)
            if not rel.endswith(".html"):
                print(f"stale: site/{rel}")
                continue
            page_stamp = catalog_stamp(committed)
            if page_stamp is None:
                print(
                    f"unstamped: site/{rel} carries no producer stamp — "
                    "it predates producer stamps, or was written by "
                    "something other than this generator; regenerate it"
                )
            elif page_stamp != current_stamp:
                print(
                    f"stale: site/{rel} was generated from a different "
                    f"registry — its stamp names {stamp_text(page_stamp)}, "
                    "but generated/catalog.md's stamp names "
                    f"{stamp_text(current_stamp)}; regenerate the site"
                )
            else:
                print(
                    f"stale: site/{rel} — its producer stamp matches the "
                    "catalog's, but its content differs from a fresh "
                    "generation; regenerate it"
                )
        for asset in _story_assets(root):
            target = site / "signaling" / asset.name
            if not target.is_file() or target.read_bytes() != asset.read_bytes():
                stale.append(f"signaling/{asset.name}")
                print(
                    f"stale: site/signaling/{asset.name} — the story "
                    f"asset differs from tools/showcase/assets/{asset.name}; "
                    "regenerate the site"
                )
        if stale:
            print(
                "the committed site differs from a fresh generation — "
                "run `python3 tools/showcase.py` and commit the result"
            )
            print(f"RESULT FAIL stale={len(stale)} files={len(files)}")
            return 1
        print(f"site/ is current: {len(files)} files, {total_commands} commands")
        print(f"RESULT PASS files={len(files)} commands={total_commands} stale=0")
        return 0
    site.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        target = site / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    assets = _story_assets(root)
    for asset in assets:
        target = site / "signaling" / asset.name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(asset.read_bytes())
    print(f"wrote {len(files)} files to site/ ({total_commands} commands)")
    if assets:
        print(f"copied {len(assets)} story assets to site/signaling/")
    print(f"RESULT PASS files={len(files)} commands={total_commands}")
    return 0
