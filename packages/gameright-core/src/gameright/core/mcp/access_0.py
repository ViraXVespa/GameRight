from __future__ import annotations
from .protocol_version import _flag, _value


_ACCESS_0: dict[str, object] = {
    # look — the group's purpose is read-only lookups; every command reads.
    "look about": "read",
    "look changed": "read",
    "look context": "read",
    "look facade": "read",
    "look func": "read",
    "look output": "read",
    "look route": "read",
    "look scenes": "read",
    "look scripts": "read",
    "look stat": "read",
    "look summary": "read",
    "look xref": "read",
    # prove — a read-only verification surface (CONVENTIONS.md); the
    # only writers are the baseline savers — warnscan, docs-size,
    # file-cap and script-cap each write only when --save-baseline
    # is given (issue #442), and baselines only when --save is
    # given (issue #725).
    "prove about": "read",
    "prove affected-tests": lambda a: bool(_value(a, "emit_ci")),
    "prove baselines": lambda a: _flag(a, "save"),
    "prove build": "read",
    "prove caption-correspondence": "read",
    "prove cases": "read",
    "prove catalogs": "read",
    "prove classify": "read",  # derives the CI classification; its only writes are the runner's own GitHub output files, never the tree
    "prove conditional-deps": lambda a: _flag(a, "exercise"),  # the check reads; --exercise builds venvs, installs and runs suites
    "prove contracts": "read",
    "prove coverage": "read",
    "prove deps": "read",
    "prove docs-size": lambda a: bool(_value(a, "save_baseline")),
    "prove dupes": "read",
    "prove extract": "read",
    "prove facade-graph": "read",  # judges facade units; writes nothing
    "prove file-cap": lambda a: bool(_value(a, "save_baseline")),
    "prove floor-check": "read",  # judges declared floors; writes nothing
    "prove format": "read",
    "prove gd-load": "read",
    "prove import": "read",
    "prove release": "read",  # runs on a scratch copy; the caller's tree is never edited
    "prove load-audit": "read",  # audits a session log of reads before its first ask; reads only
    "prove load-graph": "read",
    "prove mcp-parity": "read",  # judges this install's registry and the server over it; writes nothing
    "prove message-scan": "read",
    "prove prove": "read",
    "prove re-gate": "read",
    "prove script-cap": lambda a: bool(_value(a, "save_baseline")),
    "prove selftests": "read",
    "prove smoke": "read",
    "prove style": "read",
    "prove triage": "read",
    "prove unused": lambda a: bool(_value(a, "plan_out")),  # reads unless --plan-out writes the chunk plan block
    "prove chunk-finish": lambda a: bool(_value(a, "plan_out")),  # reads unless --plan-out writes the chunk plan block
    "prove word-ban": "read",  # censuses a tree's hand text against its declared banned classes; reads only
    "prove warnscan": lambda a: bool(_value(a, "save_baseline")),
    # lint — the GDScript hygiene writers; each has a read-only mode.
    "lint about": "read",
    "lint blanks": lambda a: not _flag(a, "dry_run"),
    "lint hostify": "read",  # advisory scan of live .gd; reads only
    "lint move": lambda a: not (_flag(a, "dry_run") or _value(a, "list_cluster")),
    "lint requal": lambda a: not (_flag(a, "check") or _flag(a, "dry_run")),
    "lint split": lambda a: bool(_value(a, "plan"))
    and not (_flag(a, "dry_run") or _flag(a, "list")),
    "lint pysplit": lambda a: bool(_value(a, "plan"))
    and not _flag(a, "dry_run"),  # --outline and --refs only read; --plan writes unless --dry-run
    # shot — evidence production: captures and staged sheets write;
    # surveys and measurements read, unless they drive a capture.
    "shot about": "read",
    "shot bake": lambda a: not _flag(a, "list"),  # runs bake steps that write their outputs; --list only lists
    "shot bake-check": "read",
    "shot campaign": lambda a: not _flag(a, "dry_run"),
    "shot capture": "write",
    "shot crop": "write",
    "shot diff": lambda a: bool(_value(a, "out")),
    "shot flow": "write",
    "shot flows": "read",
    "shot fullmap": "write",
    "shot gaps": "read",
    "shot inspect": "read",
    "shot movie": lambda a: not (_flag(a, "list") or _flag(a, "dry_run")),
    "shot ocr": "read",
    "shot protocol-emit": "write",
    "shot review": "write",
    "shot show": "write",
    "shot textsize": lambda a: bool(_value(a, "out")) or not _value(a, "from_dir"),
    "shot curve": "read",  # reads a playtest db; reads only
    "shot timeline": lambda a: not (_flag(a, "list") or _flag(a, "dry_run")),
    "shot tutorial": lambda a: _flag(a, "run"),
    "shot zoom": "write",
    # media — clip renders files (its info op only reads); frames
    # writes the stills it samples; sfx renders wavs unless listing,
    # checking or dry-running; the animatic assembler always writes
    # (the film and its timeline manifest); audiocheck only reads
    # (a verifier: it decodes and measures, and writes nothing);
    # composite builds (writes the flat, the final, the masks and
    # the record) unless --verify is given, which only reads.
    # seqextract writes the stills it extracts; joincheck and
    # freezescan only read (verifiers, like audiocheck); the
    # panel-book letterer and composer always write (lettered
    # panels and their manifest; pages, the PDF and the data model);
    # capture-review-media writes its capture set (the page PNGs
    # and the set's manifest).
    "media about": "read",
    "media animatic": "write",
    "media audiocheck": "read",
    "media book": "write",
    "media capture-review-media": "write",
    "media clip": lambda a: _value(a, "op") != "info",
    "media composite": lambda a: not _value(a, "verify"),
    "media frames": "write",
    "media freezescan": "read",
    "media joincheck": "read",
    "media letter": "write",
    "media seqextract": "write",
    "media sfx": lambda a: not (
        _flag(a, "list") or _flag(a, "check") or _flag(a, "dry_run")
    ),
    # img — key/remap write images; compare writes only its heatmap.
    "img about": "read",
    "img compare": lambda a: bool(_value(a, "heatmap")),
    "img info": "read",
    "img key": "write",
    "img keytest": lambda a: _flag(a, "make_truth"),  # reads unless --make-truth rewrites the truths
    "img matte": "read",
    "img remap": "write",
    # ship — exports and publishing write; mips only in its check mode reads.
    "ship about": "read",
    "ship check": "read",
    "ship export": "write",
    "ship mips": lambda a: not _flag(a, "check"),
    "ship notes": "write",
    "ship pages-hash": lambda a: bool(_value(a, "out")),  # reads unless --out writes a stamp
    "ship postexport": "write",
    # doc — the doc writers are action-polymorphic: the read actions
    # (check / next / get / list / show / row) read, the rest write,
    # and every writer honours --dry-run.
    "doc about": "read",
    "doc changelog": lambda a: _value(a, "action") in ("assemble", "land")
    and not _flag(a, "dry_run"),
    "doc code-map": lambda a: _value(a, "action") in ("patch", "sweep", "sync")
    and not _flag(a, "dry_run"),
    "doc drift": "read",
    "doc mcp": "write",  # the server itself; dispatch refuses it outright
    "doc mcp-verify": "write",  # launches a server and probes it; its own probe is read-class
}
