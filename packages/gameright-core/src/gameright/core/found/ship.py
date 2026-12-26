from __future__ import annotations


# --------------------------------------------------------------------------
# ship target — the project's declared release target
# --------------------------------------------------------------------------

# The release targets the ship group knows (issue #112). "pages" is
# the demo-era default — a Godot Web export plus a Pages site — and
# "itch" is platform builds for itch.io channels. A target the tools
# do not know is refused, never guessed at: the export path a target
# selects is the whole behaviour of the ship commands.
SHIP_TARGETS = ("pages", "itch")


# The pages target's preset when a tree declares none: the Web
# preset the demo's pipeline always exported.
SHIP_DEFAULT_PRESET = "Web"


_SHIP_KEYS = ("target", "preset", "channel", "source", "music", "mip_dirs")


# The ship section's scalar keys (single string values); music and
# mip_dirs are the list keys, validated by _ship_path_list.
_SHIP_SCALAR_KEYS = ("target", "preset", "channel", "source")


def _ship_path_list(raw: dict, key: str, kind: str) -> tuple[tuple[str, ...] | None, str]:
    """(paths, problem) for one of the ship section's list keys.

    ``kind`` is "file" for music (each entry names a file the tree
    carries) or "folder" for mip_dirs (each entry names a folder).
    An absent key is (None, "") — undeclared, which the consumers
    read their own way (no music; the default mip folders). A
    declared list comes back as a tuple of tree-relative paths,
    backslashes normalized and trailing slashes stripped,
    duplicates dropped in declaration order. Anything else — not
    a list, an entry that is not a path inside the tree — is a
    problem in plain words.
    """
    if key not in raw:
        return None, ""
    value = raw[key]
    example = (
        "music: [assets/audio/theme.mp3]"
        if kind == "file"
        else "mip_dirs: [assets/sprites, assets/tiles]"
    )
    if not isinstance(value, list):
        return None, (
            f"design/routes.yaml ship {key} must be a list of "
            f"{kind} paths inside the tree, e.g. {example} — "
            f"got {value!r}"
        )
    paths: list[str] = []
    for entry in value:
        if not isinstance(entry, str) or not entry.strip():
            return None, (
                f"design/routes.yaml ship {key} entry {entry!r} is "
                f"not a {kind} path — entries are {kind} paths "
                "inside the tree, written one per line or in a "
                "[...] list"
            )
        path = entry.strip().replace("\\", "/").rstrip("/")
        if path.startswith("/") or path == "." or ".." in path.split("/"):
            return None, (
                f"design/routes.yaml ship {key} entry {entry!r} is "
                f"not a {kind} path inside the tree — write it "
                "relative to the tree root, with no '..'"
            )
        if path not in paths:
            paths.append(path)
    return tuple(paths), ""
