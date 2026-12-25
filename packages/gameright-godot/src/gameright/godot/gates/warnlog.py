from __future__ import annotations
import re
from dataclasses import dataclass, field


# (kind, regex on "TAG msg"). First match wins. Ported from the demo's
# bot_warnscan_lib KIND_RULES, trimmed to what a generic run produces.
_KIND_RULES: list[tuple[str, re.Pattern]] = [
    ("env-artifact", re.compile(r"Could not set V-Sync mode")),
    ("env-artifact", re.compile(
        r"res://addons/godot_ai/\S*' resulted in error 'File not found'"
        r"|Failed loading resource: res://addons/godot_ai/"
        r"|Failed to instantiate an autoload, can't load from path: res://addons/godot_ai/"
    )),
    ("leak", re.compile(r"leaked at exit|Cannot get path of node as it is not in a scene tree|RID allocations .* leaked|RIDs? of type .* leaked|resources? still in use")),
    ("script-error", re.compile(r"^SCRIPT ERROR|^USER SCRIPT")),
    ("shader", re.compile(r"^SHADER|(?i:shader)")),
    ("deprecated", re.compile(r"(?i)\bdeprecated\b")),
    ("load-failure", re.compile(r"Failed to load|Resource file not found|Cannot open file|Parse Error")),
    ("engine-condition", re.compile(r'Condition ".*" is true')),
    ("warning", re.compile(r"^(USER )?WARNING")),
    ("error", re.compile(r"^(USER )?ERROR")),
]


_SIGNATURES: list[tuple[str, re.Pattern]] = [
    ("leak", re.compile(r"^(Leaked instance:|Resource still in use:|Orphan StringName:|StringName: \d+ unclaimed|.*Pages in use exist at exit)")),
    ("crash", re.compile(r"handle_crash|Program crashed|Segmentation fault")),
    ("deprecated", re.compile(r"(?i)\bdeprecated\b")),
    ("load-failure", re.compile(r"^WARNSCAN: load_failed=|Failed to load|Parse Error|Compile Error")),
    ("engine-condition", re.compile(r'Condition ".*" is true')),
]


_PREFIX_RE = re.compile(r"^(?P<tag>(?:USER |SHADER )?(?:SCRIPT )?(?:ERROR|WARNING)):\s?(?P<msg>.*)$")


_RES_REF_RE = re.compile(r"(res://[^\s:()]+:\d+)")


_CPP_AT_RE = re.compile(r"^\s*at:\s*(?:.*?\()?([\w./-]+\.(?:cpp|h|mm|c):\d+)")


_BENIGN_RE = re.compile(r"^(P\d+|LOAD|MAP|WARNSCAN|Godot Engine v)\b")


# Kinds that fail a warnscan even with no baseline to diff against.
_HARD_KINDS = ("script-error", "load-failure", "crash", "error")


def _norm(text: str) -> str:
    text = re.sub(r"0x[0-9a-fA-F]+", "0x", text)
    text = re.sub(r":\d{6,}\b", ":ID", text)
    text = re.sub(r"\b\d+(?:\.\d+)?\b", "N", text)
    return re.sub(r"\s+", " ", text).strip()


@dataclass
class WarnFinding:
    kind: str
    msg: str
    norm: str
    site: str
    count: int = 0

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.kind, self.norm, self.site)

    def row(self) -> dict:
        return {"kind": self.kind, "norm": self.norm, "site": self.site}


def _classify(tag: str, msg: str) -> str:
    text = f"{tag} {msg}"
    for kind, rx in _KIND_RULES:
        if rx.search(text):
            return kind
    return "error"


def parse_warn_log(text: str) -> list[WarnFinding]:
    """De-duplicated findings from Godot stdout/stderr text.

    A finding is a WARNING/ERROR/SCRIPT ERROR line (with the ``at:``
    site that follows it) or a non-prefixed signature line (leaks,
    crashes). Harness banner lines are never findings.
    """
    found: dict[tuple[str, str, str], WarnFinding] = {}
    lines = text.splitlines()
    for i, raw in enumerate(lines):
        line = raw.strip()
        if not line or _BENIGN_RE.match(line):
            continue
        match = _PREFIX_RE.match(line)
        if match:
            tag, msg = match.group("tag"), match.group("msg").strip()
            site = ""
            ref = _RES_REF_RE.search(msg)
            if ref:
                site = ref.group(1)
            for nxt in lines[i + 1 : i + 4]:
                cpp = _CPP_AT_RE.match(nxt)
                if cpp:
                    site = site or cpp.group(1)
                    break
                if nxt.strip().startswith("at:") and "res://" in nxt:
                    ref = _RES_REF_RE.search(nxt)
                    if ref:
                        site = site or ref.group(1)
                    break
            kind = _classify(tag, msg)
            norm = _norm(f"{tag}: {msg}")
        else:
            kind = next((k for k, rx in _SIGNATURES if rx.search(line)), None)
            if kind is None:
                continue
            msg, site, norm = line, "", _norm(line)
        finding = WarnFinding(kind=kind, msg=msg, norm=norm, site=site)
        if finding.key in found:
            found[finding.key].count += 1
        else:
            finding.count = 1
            found[finding.key] = finding
    return sorted(found.values(), key=lambda f: (f.kind, f.norm, f.site))
