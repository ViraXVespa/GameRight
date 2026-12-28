"""The surfaces' configuration rows (GR #2322)."""
from __future__ import annotations

#: The four surfaces the layer stands configured with:
#: (key, shape, desk, credential method).
SURFACE_ROWS: tuple[tuple[str, str, str, str], ...] = (
    ("muse", "local", "Muse", "github-device"),
    ("grok-cli", "local", "Grok CLI", "github-device"),
    ("grok-build", "cloud", "Grok Build", "cloud-oidc"),
    ("grok-bot", "cloud", "Grok Bot", "github-device"),
)

#: The personas the layer stands configured with
#: (GR #2271, slice 2: persona rows in a persona
#: shape): (key, host surface key, desk, credential
#: method). A persona is an identity standing on a
#: host surface — it holds no store, no desk and no
#: credential of its own; its desk is the routing
#: resolution its standing listeners key on (the
#: relay desk the drive's actuations proved), its
#: credential method is its host's (the presentation
#: form that enrols it), and its enrollment completes
#: at its host surface's verified presentation. The
#: five stand as Grok Bot's personas, named in the
#: corpus: the drive's relay and its four pairings.
PERSONA_ROWS: tuple[tuple[str, str, str, str], ...] = (
    ("refactorer", "grok-bot", "Refactorer", "github-device"),
    ("graphpaw", "grok-bot", "Refactorer", "github-device"),
    ("piper", "grok-bot", "Refactorer", "github-device"),
    ("toolio", "grok-bot", "Refactorer", "github-device"),
    ("bottie-boop", "grok-bot", "Refactorer", "github-device"),
)

_TABLES_PART_4 = (
    {
        # One row per surface. Enrollment fills the
        # verifier's hash, or the OIDC claims the
        # surface's token must carry, at the surface's
        # first verified presentation (GR #2406);
        # revocation clears them and leaves the
        # configuration standing. An operator's
        # confirmation of an enrolled row stands in
        # confirmed_at — recorded after the fact, by
        # the re-formed enroll act, and cleared with
        # the binding it stood on. A persona row
        # (GR #2271, slice 2) stands in the persona
        # shape with its host surface's key in host:
        # it holds no binding of its own, and its
        # enrollment stands on its host's verified
        # presentation — the enrolled check's third
        # alternative — the host's revocation
        # clearing it with the host's own binding.
        # The host column stands plain here and its
        # reference joins deferred in the tail's
        # address fragment (its target is this same
        # table, carried in one form with the
        # delivery addressee's).
        "name": "surfaces",
        "columns": (
            ("key", "TEXT PRIMARY KEY"),
            ("shape", "TEXT NOT NULL"),
            ("desk", "TEXT NOT NULL"),
            ("credential", "TEXT NOT NULL DEFAULT 'github-device'"),
            ("verifier_hash", "TEXT"),
            ("subject", "TEXT"),
            ("audience", "TEXT"),
            ("repos", "TEXT[] NOT NULL DEFAULT '{}'"),
            ("enrolled_at", "TIMESTAMPTZ"),
            ("confirmed_at", "TIMESTAMPTZ"),
            ("host", "TEXT"),
        ),
        "constraints": (
            "CHECK (shape IN ('local', 'cloud', 'chat-only', 'persona'))",
            "CHECK (credential IN ('github-device', 'cloud-oidc'))",
            "CHECK (verifier_hash IS NULL OR verifier_hash ~ '^[0-9a-f]{64}$')",
            "CHECK (enrolled_at IS NULL OR (credential = 'github-device' AND verifier_hash IS NOT NULL)"
            " OR (credential = 'cloud-oidc' AND subject IS NOT NULL AND audience IS NOT NULL"
            " AND cardinality(repos) > 0)"
            " OR (shape = 'persona' AND host IS NOT NULL))",
            "CHECK ((shape = 'persona') = (host IS NOT NULL))",
        ),
        "twin": False,
    },
)

_SURFACE_SEED: tuple[str, ...] = (
    "INSERT INTO surfaces (key, shape, desk, credential) VALUES "
    + ", ".join(f"('{k}', '{s}', '{d}', '{c}')" for k, s, d, c in SURFACE_ROWS)
    + " ON CONFLICT (key) DO NOTHING",
)

#: The persona seed (GR #2271, slice 2), standing
#: after the surface seed in the apply: the five
#: persona rows declared, unenrolled — their
#: enrollment completes at their host surface's
#: verified presentation, by the registry's act.
_PERSONA_SEED: tuple[str, ...] = (
    "INSERT INTO surfaces (key, shape, desk, credential, host) VALUES "
    + ", ".join(
        f"('{k}', 'persona', '{d}', '{c}', '{h}')"
        for k, h, d, c in PERSONA_ROWS)
    + " ON CONFLICT (key) DO NOTHING",
)
