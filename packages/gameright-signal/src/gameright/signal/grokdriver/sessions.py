from __future__ import annotations
from pathlib import Path
from .helpers import _iso_z, _load_json


class SessionReads:
    def _session_dirs(self) -> dict[str, tuple[Path, dict]]:
        """session id -> (directory, summary): a session
        directory is one carrying summary.json, standing
        under a working-directory folder (or, in a partial
        copy, directly under the root)."""
        found: dict[str, tuple[Path, dict]] = {}
        if not self.root.is_dir():
            return found
        candidates: list[Path] = []
        for entry in sorted(self.root.iterdir()):
            if not entry.is_dir():
                continue
            if (entry / "summary.json").is_file():
                candidates.append(entry)
                continue
            for sub in sorted(entry.iterdir()):
                if sub.is_dir() and (sub / "summary.json").is_file():
                    candidates.append(sub)
        for path in candidates:
            summary = _load_json(path / "summary.json")
            if not isinstance(summary, dict):
                continue
            info = summary.get("info") or {}
            sid = info.get("id") or path.name
            found.setdefault(str(sid), (path, summary))
        return found

    def _metas(self, session_dir: Path) -> list[tuple[str, Path, dict]]:
        """(child id, meta path, meta) per spawn record a
        session directory carries, in child-id order."""
        subs = session_dir / "subagents"
        if not subs.is_dir():
            return []
        out = []
        for child_dir in sorted(subs.iterdir()):
            meta_path = child_dir / "meta.json"
            if not meta_path.is_file():
                continue
            meta = _load_json(meta_path)
            if not isinstance(meta, dict):
                continue
            child = str(meta.get("child_session_id")
                        or meta.get("subagent_id") or child_dir.name)
            out.append((child, meta_path, meta))
        return out

    @staticmethod
    def _header(session_id: str, birth: float,
                label: str = "") -> dict:
        record = {"type": "session_header", "version": 1,
                  "session_id": session_id,
                  "agent_id": session_id,
                  "created_at": _iso_z(birth)}
        if label:
            # The summary's own title for the session:
            # the label a root stands under, until a
            # spawn's brief names a joined session's work.
            record["label"] = label
        return {"agent": session_id, "session": session_id, "at": 0,
                "record": record}

    @staticmethod
    def _item(session_id: str, seq: int, at: float, body: dict,
              source: str | None = None) -> dict:
        record = {"type": "item", "seq": seq,
                  "created_at": _iso_z(at), "row_created_at": at,
                  "item": body}
        if source:
            record["source"] = source
        return {"agent": session_id, "session": session_id,
                "at": seq, "record": record}
