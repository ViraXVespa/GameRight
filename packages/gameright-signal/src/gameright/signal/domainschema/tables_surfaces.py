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

_TABLES_PART_4 = (
    {
        # One row per surface. Enrollment fills the
        # verifier's hash, or the OIDC claims the
        # surface's token must carry; revocation clears
        # them and leaves the configuration standing.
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
        ),
        "constraints": (
            "CHECK (shape IN ('local', 'cloud', 'chat-only'))",
            "CHECK (credential IN ('github-device', 'cloud-oidc'))",
            "CHECK (verifier_hash IS NULL OR verifier_hash ~ '^[0-9a-f]{64}$')",
            "CHECK (enrolled_at IS NULL OR (credential = 'github-device' AND verifier_hash IS NOT NULL)"
            " OR (credential = 'cloud-oidc' AND subject IS NOT NULL AND audience IS NOT NULL"
            " AND cardinality(repos) > 0))",
        ),
        "twin": False,
    },
)

_SURFACE_SEED: tuple[str, ...] = (
    "INSERT INTO surfaces (key, shape, desk, credential) VALUES "
    + ", ".join(f"('{k}', '{s}', '{d}', '{c}')" for k, s, d, c in SURFACE_ROWS)
    + " ON CONFLICT (key) DO NOTHING",
)
