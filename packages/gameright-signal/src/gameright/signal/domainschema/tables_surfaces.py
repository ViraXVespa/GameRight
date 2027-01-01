"""The surfaces' configuration rows (GR #2322),
re-grained by GR #2743's settlement and GR #2766's
build: the surface types stand as their own table —
a kind is a type, not an identity — and the registry
carries the instances, each row keyed on the key its
presentation attests, its kind read through the type
reference, never from the row's key or name."""
from __future__ import annotations

_IDENTITY = "BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY"

#: The four surfaces the layer stands configured with:
#: (key, shape, desk, credential method). Under the
#: instance grain these are the standing instances the
#: migration re-reads in place — each takes its type
#: from the kind its key has always named.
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

#: The name the Author knows each persona by — its
#: display name under the instance grain. (The desk
#: column above is the routing resolution the relay
#: keys on, Refactorer for all five; the display name
#: is the persona's own.)
PERSONA_DISPLAY_NAMES: dict[str, str] = {
    "refactorer": "Refactorer",
    "graphpaw": "GraphPaw",
    "piper": "Piper",
    "toolio": "Toolio",
    "bottie-boop": "Bottie Boop",
}

# The kinds as the types table's rows (GR #2743): each
# carries the kind's own facts — its name, its shape,
# the credential forms a presentation of the kind may
# carry, the desk an instance of the kind binds to by
# default, the route forms its reach travels, and the
# setup population its coverage is read against. A
# persona holds no credential of its own and travels
# no route but its deliveries; its population is the
# uptake-stated half alone.
SURFACE_TYPE_ROWS: tuple[tuple[str, str, tuple, str, tuple, tuple], ...] = (
    ("muse", "local", ("github-device",), "Muse",
     ("events", "observations", "deliveries-read", "deliveries-ack",
      "claims", "state"),
     ("credential", "routes", "bundle", "cadence")),
    ("grok-cli", "local", ("github-device",), "Grok CLI",
     ("events", "observations", "deliveries-read", "deliveries-ack",
      "claims", "state"),
     ("credential", "routes", "bundle", "cadence")),
    ("grok-build", "cloud", ("cloud-oidc",), "Grok Build",
     ("events", "observations", "deliveries-read", "deliveries-ack",
      "claims", "state"),
     ("credential", "routes", "bundle", "cadence")),
    ("grok-bot", "cloud", ("github-device",), "Grok Bot",
     ("events", "observations", "deliveries-read", "deliveries-ack",
      "claims", "state"),
     ("credential", "routes", "bundle", "cadence")),
    ("persona", "persona", (), "",
     ("deliveries-read", "deliveries-ack"),
     ("bundle", "cadence")),
    # The deployment kind (rebuild Step 6a, GR #2986,
    # the SQL Design desk's verdict): the kinds the
    # instances settlement names are the standing
    # population, not a closed set — a kind is data.
    # The deployment surface's standing instance
    # (deployment-laptop) takes its type from this row.
    ("deployment", "local", ("github-device",), "Signal Deployment",
     ("events", "observations", "deliveries-read", "deliveries-ack",
      "claims", "state"),
     ("credential", "routes", "bundle", "cadence")),
    # The user kind (GR #3074, the SQL Design desk's
    # verdict; the kind word settled on GR #3025):
    # user names the species — statement 82's own
    # word, the general model's User — and the owner
    # identity stands as a record of this kind, its
    # owner standing the record's own data (its key
    # and its recorded login), never a kind of its
    # own. The record is not a surface: it presents
    # no credential, binds no desk, travels no
    # route, and stands in no uptake population.
    ("user", "user", (), "",
     (),
     ()),
)

# The recorded login the standing rows' restatement
# carries (GR #2743's table): the device rows' attested
# GitHub login. The cloud row's identity stands in its
# recorded subject instead, and the personas record
# none.
SURFACE_LOGINS: dict[str, str] = {
    "muse": "ViraXVespa",
    "grok-cli": "ViraXVespa",
    "grok-bot": "ViraXVespa",
}

_TABLES_PART_4 = (
    {
        # The surface types (GR #2743, GR #2766): the
        # kinds as rows, each carrying the kind's own
        # facts. An instance's kind is read through its
        # reference to this table, never from the
        # instance's key or name — two instances of one
        # kind are two rows in the registry, told apart
        # by what their presentations attest, and a
        # kind's facts change in one place.
        "name": "surface_types",
        "columns": (
            ("id", _IDENTITY),
            ("name", "TEXT NOT NULL UNIQUE"),
            ("shape", "TEXT NOT NULL DEFAULT ''"),
            ("credential_forms", "TEXT NOT NULL DEFAULT ''"),
            ("desk_binding", "TEXT NOT NULL DEFAULT ''"),
            ("route_forms", "TEXT NOT NULL DEFAULT ''"),
            ("setup_population", "TEXT NOT NULL DEFAULT ''"),
        ),
        "constraints": (),
        "twin": False,
    },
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
        # The instance grain (GR #2743, GR #2766): the
        # row's kind stands as its type_id reference
        # into surface_types; display_name is the name
        # the Author knows the instance by (it equals
        # the desk name where the two have always
        # agreed, and stands free where they part);
        # the device leg's recorded login stands beside
        # the verifier hash it attests — the identity
        # the identity check reads, recorded at
        # declaration or at the first verified
        # presentation; and the uptake columns carry
        # coverage's stated half (GR #2743): the moment
        # the surface's own uptake stated its bundle
        # taken up, and its cadence in its own words —
        # open until the surface states them, the layer
        # fabricating neither. The shape, desk and
        # credential columns stand as the row's own
        # declaration: a declaration names them or
        # takes them from its type, and the verify
        # reads the row, never the type, so a standing
        # row's facts never move under it when a kind's
        # facts are restated.
        "name": "surfaces",
        "columns": (
            ("key", "TEXT PRIMARY KEY"),
            ("type_id", "INTEGER REFERENCES surface_types(id)"),
            ("shape", "TEXT NOT NULL"),
            ("desk", "TEXT NOT NULL"),
            ("display_name", "TEXT NOT NULL DEFAULT ''"),
            ("credential", "TEXT NOT NULL DEFAULT 'github-device'"),
            ("verifier_hash", "TEXT"),
            ("login", "TEXT"),
            ("subject", "TEXT"),
            ("audience", "TEXT"),
            ("repos", "TEXT[] NOT NULL DEFAULT '{}'"),
            ("enrolled_at", "TIMESTAMPTZ"),
            ("confirmed_at", "TIMESTAMPTZ"),
            # The revocation stamp (GR #2795): a
            # revoked row enrols nothing at any
            # presentation until a host re-declaration
            # clears the stamp — revocation told apart
            # from never-enrolled, so the act holds
            # against the revoked surface's own next
            # presentation. Configure clears it with
            # the binding it resets.
            ("revoked_at", "TIMESTAMPTZ"),
            ("uptake_bundle_at", "TIMESTAMPTZ"),
            ("uptake_cadence", "TEXT NOT NULL DEFAULT ''"),
            ("host", "TEXT"),
        ),
        "constraints": (
            "CHECK (shape IN ('local', 'cloud', 'chat-only', 'persona', 'user'))",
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
    {
        # The desk-for relation (GR #2795): one row
        # per instance standing in a working-as mode
        # — the relational configuration the routing
        # reads beside the registry's desk field. The
        # subject is the instance's registry key; the
        # mode is the mode it stands in (pseudo-desk
        # for another surface, co-orchestrator beside
        # a paired primary); the primary names what it
        # works for — a desk name, or a standing
        # surface key, which resolves to that surface's
        # desk at read. The relation is configuration:
        # it stands across revocation, and routes
        # nothing while its subject stands unenrolled.
        # Its subject reference joins deferred in its
        # own tail fragment, in the presence-guarded
        # form the address fragment set.
        "name": "surface_relations",
        "columns": (
            ("subject_key", "TEXT PRIMARY KEY"),
            ("mode", "TEXT NOT NULL"),
            ("primary_name", "TEXT NOT NULL"),
            ("declared_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
        ),
        "constraints": (
            "CHECK (mode IN ('pseudo-desk', 'co-orchestrator'))",
        ),
        "twin": False,
    },
)

#: The types seed (GR #2766), standing before the
#: surface seed in the apply: the five kinds as the
#: types table's rows, each carrying its own facts.
_TYPES_SEED: tuple[str, ...] = (
    "INSERT INTO surface_types (name, shape, credential_forms, desk_binding,"
    " route_forms, setup_population) VALUES "
    + ", ".join(
        "('{}', '{}', '{}', '{}', '{}', '{}')".format(
            name, shape, ", ".join(credentials), desk,
            ", ".join(routes), ", ".join(setup))
        for name, shape, credentials, desk, routes, setup
        in SURFACE_TYPE_ROWS)
    + " ON CONFLICT (name) DO NOTHING",
)

_SURFACE_SEED: tuple[str, ...] = (
    "INSERT INTO surfaces (key, shape, desk, credential, type_id,"
    " display_name, login) VALUES "
    + ", ".join(
        "('{k}', '{s}', '{d}', '{c}',"
        " (SELECT id FROM surface_types WHERE name = '{k}'), '{d}', {login})"
        .format(k=k, s=s, d=d, c=c,
                login=f"'{SURFACE_LOGINS[k]}'" if k in SURFACE_LOGINS
                else "NULL")
        for k, s, d, c in SURFACE_ROWS)
    + " ON CONFLICT (key) DO NOTHING",
)

#: The persona seed (GR #2271, slice 2), standing
#: after the surface seed in the apply: the five
#: persona rows declared, unenrolled — their
#: enrollment completes at their host surface's
#: verified presentation, by the registry's act.
#: Under the instance grain (GR #2766) each carries
#: the persona type and its own display name; its
#: host stands as its host instance's key, as it
#: always has.
_PERSONA_SEED: tuple[str, ...] = (
    "INSERT INTO surfaces (key, shape, desk, credential, host, type_id,"
    " display_name) VALUES "
    + ", ".join(
        "('{k}', 'persona', '{d}', '{c}', '{h}',"
        " (SELECT id FROM surface_types WHERE name = 'persona'),"
        " '{name}')".format(k=k, d=d, c=c, h=h,
                            name=PERSONA_DISPLAY_NAMES[k])
        for k, h, d, c in PERSONA_ROWS)
    + " ON CONFLICT (key) DO NOTHING",
)

#: The owner identity's record (GR #3074), standing
#: after the surface seed in the apply: one row in
#: the registry keyspace, of the user kind (the
#: kind word settled on GR #3025: user names the
#: species; owner names the role this record stands
#: in, carried as the record's own data — its key
#: and its recorded login), carrying the owner's
#: recorded login — the row the serve's owner check
#: reads (the verdict on item (4)(i): the check
#: reads a recorded owner identity, and the identity
#: assets record's subject names the same row). It
#: enrols nothing and is enrolled by nothing: the
#: row stands by this seed, on a fresh database as
#: on a standing one, and a deployment whose owner
#: differs restates the row's login as its own
#: stated configuration — the seed never overwrites
#: a login that stands (ON CONFLICT DO NOTHING), so
#: the record's restatement is an act, not an apply.
_OWNER_SEED: tuple[str, ...] = (
    "INSERT INTO surfaces (key, shape, desk, credential, type_id,"
    " display_name, login) VALUES"
    " ('owner', 'user', '', 'github-device',"
    " (SELECT id FROM surface_types WHERE name = 'user'),"
    " 'Vira', 'ViraXVespa')"
    " ON CONFLICT (key) DO NOTHING",
)
