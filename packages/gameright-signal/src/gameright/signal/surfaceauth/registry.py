"""The layer's surface rows and the check that a credential
belongs to the surface a request declares.

The rows stand in the instance grain (GR #2743's
settlement, GR #2766's build): a kind is a type, held
in the surface_types table, and each registry row is
an instance of its type, keyed on the key its
presentation attests. The verify's two checks stand
apart — the App check attests the token's login, and
the identity check reads that login against the
row's recorded login alone."""
from __future__ import annotations

import hashlib
import hmac
import json
import threading
import time
from pathlib import Path

from gameright.core.surfacecredential import (
    CLOUD_OIDC, GITHUB_DEVICE, METHODS, SHAPES, check_name, verifier_hash, write_private)

from . import github, oidc

APP_NAME = "gameright-signal"
APP_FILENAME = "gameright-signal-app.json"
SECRET_FILENAME = "gameright-signal.secret"
CACHE_SECONDS = 300
_COLUMNS = ("key", "shape", "desk", "credential", "verifier_hash", "subject", "audience", "repos",
            "confirmed_at", "host")
# The instance grain's read (GR #2766): the row's own
# columns, its type's name read through the reference,
# and the enrolled flag the standing read has always
# carried.
_READ_COLUMNS = ("key", "type_id", "type", "shape", "desk", "display_name", "credential",
                 "verifier_hash", "login", "subject", "audience", "repos",
                 "confirmed_at", "uptake_bundle_at", "uptake_cadence", "host",
                 "revoked_at")
_SELECT = (
    "SELECT s.key, s.type_id, t.name, s.shape, s.desk, s.display_name, s.credential,"
    " s.verifier_hash, s.login, s.subject, s.audience, s.repos,"
    " s.confirmed_at, s.uptake_bundle_at, s.uptake_cadence, s.host,"
    " s.revoked_at,"
    " s.enrolled_at IS NOT NULL FROM surfaces s"
    " LEFT JOIN surface_types t ON t.id = s.type_id")


def _split(text: str) -> list[str]:
    """A type row's list fact, stored comma-joined, as
    its members."""
    return [part for part in (p.strip() for p in (text or "").split(",")) if part]


def app_path(deployment) -> Path:
    return Path(deployment) / APP_FILENAME


def save_app(deployment, client_id: str, client_secret: str, owner: str) -> None:
    if not (client_id and client_secret and owner):
        raise ValueError(f"the {APP_NAME} App needs its client ID, client secret and owner")
    write_private(app_path(deployment),
                  {"client_id": client_id, "client_secret": client_secret, "owner": owner})


def load_app(path: Path) -> dict | None:
    try:
        app = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(app, dict) or not all(app.get(k) for k in ("client_id", "client_secret", "owner")):
        return None
    return app


class SurfaceRows:
    """The ``surfaces`` table, read and written on short-lived
    connections."""

    def __init__(self, connect):
        self._connect = connect

    def _run(self, sql: str, params=(), *, fetch: bool = True):
        db = self._connect()
        try:
            cursor = db.execute(sql, params)
            rows = cursor.fetchall() if fetch else cursor.rowcount
            db.commit()
            return rows
        finally:
            db.close()

    def _select(self, where: str = "", params=()) -> list[dict]:
        rows = self._run(_SELECT + where + " ORDER BY s.key", params)
        return [dict(zip(_READ_COLUMNS + ("enrolled",), row)) for row in rows]

    def all(self) -> list[dict]:
        return self._select()

    def get(self, key: str) -> dict | None:
        rows = self._select(" WHERE s.key = %s", (key,))
        return rows[0] if rows else None

    def configure(self, key: str, shape: str, desk: str, credential: str,
                  host: str | None = None, *, type_id: int | None = None,
                  display_name: str = "", login: str | None = None) -> None:
        """Declare a row, in the instance grain: the
        type reference, display name and recorded login
        the declaration names stand with the standing
        configuration, an unnamed one leaving the
        standing value as it stands; the binding resets
        as a re-declaration has always reset it."""
        self._run("INSERT INTO surfaces (key, type_id, shape, desk, display_name,"
                  " credential, login, host)"
                  " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
                  " ON CONFLICT (key) DO UPDATE SET"
                  " type_id = COALESCE(EXCLUDED.type_id, surfaces.type_id),"
                  " shape = EXCLUDED.shape, desk = EXCLUDED.desk,"
                  " display_name = CASE WHEN EXCLUDED.display_name <> ''"
                  " THEN EXCLUDED.display_name ELSE surfaces.display_name END,"
                  " credential = EXCLUDED.credential,"
                  " login = COALESCE(EXCLUDED.login, surfaces.login),"
                  " host = EXCLUDED.host,"
                  " verifier_hash = NULL, subject = NULL,"
                  " audience = NULL, repos = '{}', enrolled_at = NULL, confirmed_at = NULL,"
                  " revoked_at = NULL",
                  (key, type_id, shape, desk, display_name, credential, login, host),
                  fetch=False)

    def type_row(self, name: str) -> dict | None:
        """A surface type's row — the kind's own facts —
        or None where no type stands under the name."""
        rows = self._run(
            "SELECT id, name, shape, credential_forms, desk_binding,"
            " route_forms, setup_population FROM surface_types WHERE name = %s",
            (name,))
        if not rows:
            return None
        keys = ("id", "name", "shape", "credential_forms", "desk_binding",
                "route_forms", "setup_population")
        return dict(zip(keys, rows[0]))

    def type_rows(self) -> list[dict]:
        """Every surface type's row, in standing order."""
        keys = ("id", "name", "shape", "credential_forms", "desk_binding",
                "route_forms", "setup_population")
        return [dict(zip(keys, row)) for row in self._run(
            "SELECT id, name, shape, credential_forms, desk_binding,"
            " route_forms, setup_population FROM surface_types ORDER BY id")]

    def identity_holder(self, type_id, *, verifier_hash: str = "",
                        subject: str = "") -> str | None:
        """The key of the row of this type already
        carrying the attested identity — the device
        leg's verifier hash, or the cloud leg's subject
        — or None where no row of the type carries it.
        The cross-row refusal reads this (GR #2743): an
        attested identity already standing on another
        row of the same type enrols no fresh row."""
        if not type_id or not (verifier_hash or subject):
            return None
        rows = self._run(
            "SELECT key FROM surfaces WHERE type_id = %s"
            " AND ((%s <> '' AND verifier_hash = %s)"
            " OR (%s <> '' AND subject = %s))",
            (type_id, verifier_hash, verifier_hash, subject, subject))
        return rows[0][0] if rows else None

    def record_login(self, key: str, login: str) -> bool:
        """Record the login a first verified presentation
        attested, where the row records none yet
        (GR #2766): the identity the later presentations
        are checked against. A recorded login is never
        rewritten by a presentation."""
        return self._run("UPDATE surfaces SET login = %s"
                         " WHERE key = %s AND login IS NULL",
                         (login, key), fetch=False) > 0

    def record_uptake(self, key: str, *, bundle: bool = False,
                      cadence: str = "") -> bool:
        """Record the surface's own uptake statement
        (GR #2743's coverage, the stated half): the
        bundle taken up, stamped at the statement, and
        its cadence in the surface's own words. The
        layer records the statement; it fabricates
        neither element."""
        sets, params = [], []
        if bundle:
            sets.append("uptake_bundle_at = COALESCE(uptake_bundle_at, now())")
        if cadence:
            sets.append("uptake_cadence = %s")
            params.append(cadence)
        if not sets:
            return False
        return self._run(f"UPDATE surfaces SET {', '.join(sets)} WHERE key = %s",
                         (*params, key), fetch=False) > 0

    def count_observations(self, key: str) -> int:
        """The layer's record of an instance's published
        acts: its surface-observation rows, counted by
        its source keys — the derivation ground the
        coverage read reads (GR #2766)."""
        return self._run(
            "SELECT count(*) FROM surface_observations"
            " WHERE source_key LIKE %s", (key + ":%",))[0][0]

    def count_deliveries(self, key: str) -> tuple[int, int]:
        """The deliveries addressed to an instance, and
        how many of them stand delivered — the coverage
        read's deliveries derivation (GR #2766)."""
        row = self._run(
            "SELECT count(*), count(delivered_at) FROM deliveries"
            " WHERE addressee = %s", (key,))[0]
        return row[0], row[1]

    def coverage(self) -> list[dict]:
        """Setup coverage over this store — the
        composition stands in surfaceauth.coverage,
        beside the registry it reads."""
        from .coverage import read_coverage

        return read_coverage(self)

    def enroll_personas(self, host: str) -> bool:
        """Stamp a host surface's declared persona rows
        enrolled (GR #2271, slice 2): a persona holds no
        binding of its own, and its enrollment completes
        at its host surface's verified presentation — the
        stamp lands only while the host's own row stands
        enrolled, so the act is safe to fire on any
        verified presentation and lands on no other
        ground. A persona row already stamped is left as
        it stands."""
        return self._run(
            "WITH stamped AS ("
            " UPDATE surfaces AS persona SET enrolled_at = now()"
            " WHERE persona.host = %s AND persona.shape = 'persona'"
            " AND persona.enrolled_at IS NULL"
            " AND EXISTS (SELECT 1 FROM surfaces AS host_row"
            " WHERE host_row.key = %s"
            " AND host_row.enrolled_at IS NOT NULL)"
            " RETURNING persona.key, persona.enrolled_at)"
            " INSERT INTO surface_enrolments"
            " (surface, standing, at, source, source_key)"
            " SELECT key, 'enrolled', enrolled_at, 'registry',"
            " 'registry:' || key || ':enrolled:' ||"
            " enrolled_at::text FROM stamped"
            " ON CONFLICT (source_key) DO NOTHING",
            (host, host), fetch=False) > 0

    def confirm(self, key: str) -> bool:
        """Record an operator's confirmation on a row
        standing enrolled (GR #2406): the re-formed
        enroll act's whole substance — the binding stands
        exactly as the surface's verified presentation
        left it, and only an enrolled row takes one."""
        return self._run("UPDATE surfaces SET confirmed_at = now()"
                         " WHERE key = %s AND enrolled_at IS NOT NULL",
                         (key,), fetch=False) > 0

    def enroll_first(self, key: str, *, verifier_hash: str) -> bool:
        """Store a credential row's hash at its first verified
        presentation (GR #2406): the store lands only while the
        row stands unenrolled, so a race's loser stores nothing
        and reads the winner's hash back to be checked against.
        The enrolment's derived row lands in the same
        statement (GR #2851): the act that stamps the row
        stamps the record, at the stamp's own moment."""
        return self._run("WITH stamped AS ("
                         " UPDATE surfaces SET verifier_hash = %s,"
                         " enrolled_at = now()"
                         " WHERE key = %s AND enrolled_at IS NULL"
                         " RETURNING key, enrolled_at)"
                         " INSERT INTO surface_enrolments"
                         " (surface, standing, at, source, source_key)"
                         " SELECT key, 'enrolled', enrolled_at,"
                         " 'registry', 'registry:' || key ||"
                         " ':enrolled:' || enrolled_at::text"
                         " FROM stamped"
                         " ON CONFLICT (source_key) DO NOTHING",
                         (verifier_hash, key), fetch=False) > 0

    def enroll_first_claims(self, key: str, *, subject: str, audience: str, repos) -> bool:
        """Store an OIDC row's claims at its first verified
        presentation (GR #2406): the store lands only while
        the row stands unenrolled, so a race's loser stores
        nothing and its token is checked against the
        winner's recorded claims. The enrolment's derived
        row lands in the same statement (GR #2851), as
        enroll_first's does."""
        return self._run("WITH stamped AS ("
                         " UPDATE surfaces SET subject = %s,"
                         " audience = %s, repos = %s,"
                         " enrolled_at = now()"
                         " WHERE key = %s AND enrolled_at IS NULL"
                         " RETURNING key, enrolled_at)"
                         " INSERT INTO surface_enrolments"
                         " (surface, standing, at, source, source_key)"
                         " SELECT key, 'enrolled', enrolled_at,"
                         " 'registry', 'registry:' || key ||"
                         " ':enrolled:' || enrolled_at::text"
                         " FROM stamped"
                         " ON CONFLICT (source_key) DO NOTHING",
                         (subject, audience, list(repos), key),
                         fetch=False) > 0

    def revoke(self, key: str) -> bool:
        # The revocation stamp (GR #2795) lands with
        # the clearing: a stamped row enrols nothing
        # at any presentation until a host
        # re-declaration clears it, so revocation
        # holds against the revoked surface's own
        # next presentation — told apart from a row
        # that merely never enrolled, whose first
        # verified presentation still enrols it.
        # The revocation's derived row lands in the
        # same statement (GR #2851), at the stamp's
        # own moment, as the enrolment's does.
        gone = self._run("WITH stamped AS ("
                         " UPDATE surfaces SET verifier_hash = NULL,"
                         " subject = NULL, audience = NULL,"
                         " repos = '{}', enrolled_at = NULL,"
                         " confirmed_at = NULL, revoked_at = now()"
                         " WHERE key = %s AND enrolled_at IS NOT NULL"
                         " RETURNING key, revoked_at)"
                         " INSERT INTO surface_enrolments"
                         " (surface, standing, at, source, source_key)"
                         " SELECT key, 'revoked', revoked_at,"
                         " 'registry', 'registry:' || key ||"
                         " ':revoked:' || revoked_at::text"
                         " FROM stamped"
                         " ON CONFLICT (source_key) DO NOTHING",
                         (key,), fetch=False) > 0
        # A host's personas unenrol with it (GR #2271,
        # slice 2): their enrollment stood on the host's
        # presentation, and no presentation stands behind
        # them once the host's binding is cleared. The
        # persona rows themselves stand, declared. Their
        # derived rows land with the clearing (GR #2851).
        self._run("WITH cleared AS ("
                  " UPDATE surfaces SET enrolled_at = NULL,"
                  " confirmed_at = NULL"
                  " WHERE host = %s AND enrolled_at IS NOT NULL"
                  " RETURNING key)"
                  " INSERT INTO surface_enrolments"
                  " (surface, standing, at, source, source_key)"
                  " SELECT key, 'revoked', now(), 'registry',"
                  " 'registry:' || key || ':revoked:' ||"
                  " now()::text FROM cleared"
                  " ON CONFLICT (source_key) DO NOTHING",
                  (key,), fetch=False)
        return gone

    def set_relation(self, subject: str, mode: str, primary: str) -> None:
        """Stand an instance's desk-for relation
        (GR #2795): the subject instance, the mode it
        stands in, and the primary it works for — the
        relational configuration the routing reads
        beside the registry's desk field. One row per
        subject; a re-declaration restates it."""
        self._run("INSERT INTO surface_relations (subject_key, mode, primary_name)"
                  " VALUES (%s, %s, %s)"
                  " ON CONFLICT (subject_key) DO UPDATE SET"
                  " mode = EXCLUDED.mode, primary_name = EXCLUDED.primary_name,"
                  " declared_at = now()",
                  (subject, mode, primary), fetch=False)

    def relation(self, subject: str) -> dict | None:
        """An instance's desk-for relation, or None
        where the instance stands in no working-as
        mode — every standing house surface reads
        None here, and takes no scoping from it."""
        rows = self._run(
            "SELECT subject_key, mode, primary_name FROM surface_relations"
            " WHERE subject_key = %s", (subject,))
        if not rows:
            return None
        return {"subject": rows[0][0], "mode": rows[0][1],
                "primary": rows[0][2]}

    def relations_for_primary(self, primary: str) -> list[dict]:
        """The relations standing on one primary
        (GR #2846): the subjects working for the
        named primary — a surface key, or a desk
        name — each with its mode. The merged
        read's other direction: a primary reads
        its pairing from the same table the
        subjects' scoping reads."""
        rows = self._run(
            "SELECT subject_key, mode, primary_name FROM surface_relations"
            " WHERE primary_name = %s", (primary,))
        return [{"subject": row[0], "mode": row[1],
                 "primary": row[2]} for row in rows]

    def desk_stands(self, name: str) -> bool:
        """Whether a desk stands in the layer under
        this name: a surface stands at it, or traffic
        stands addressed to it. The declaration's
        primary is read against this — a desk-for
        declaration names a desk the layer carries,
        never one it has never heard of."""
        if not name:
            return False
        rows = self._run(
            "SELECT 1 FROM surfaces WHERE desk = %s"
            " UNION ALL SELECT 1 FROM deliveries WHERE desk = %s"
            " LIMIT 1", (name, name))
        return bool(rows)


class SurfaceRegistry:
    """Verifies a declared surface against the one signal App
    and the surface's row in the layer."""

    def __init__(self, rows, app_file, *, opener=None, clock=time.time):
        self.rows = rows
        self.app_file = Path(app_file)
        self._opener = opener
        self._clock = clock
        self._lock = threading.Lock()
        self._login_cache: dict = {}
        self._keys = oidc.KeySet(opener=opener, clock=clock)

    def enroll(self, key: str, *, shape: str = "", desk: str = "", credential: str = "",
               host: str = "", type_name: str = "", display_name: str = "",
               login: str = "", bundle: bool = False, cadence: str = "") -> dict:
        """The host enroll act, re-formed as revocation-and-
        confirmation (GR #2406): it writes no binding.
        Given a configuration (--shape, --desk or
        --credential) it declares the row — configuration
        declares, and the row's enrolment completes at the
        surface's first verified presentation. Given none,
        it records the operator's confirmation on a row
        standing enrolled, the binding unaltered; on a row
        standing unenrolled it enrols nothing by itself.

        A persona declaration (GR #2271, slice 2) names
        its host with --host: the host must stand as a
        row of its own and not itself be a persona, the
        credential defaults to the host's method (the
        presentation form that will enrol the persona),
        and the persona's enrolment completes at the
        host's verified presentation, never at a
        presentation of its own — a persona holds no
        credential to present.

        The instance form (GR #2766): a declaration may
        name the instance's type (--type), and the type
        supplies what the declaration leaves unnamed —
        its shape, its desk binding as the desk, its
        first credential form as the credential. The
        declaration may also name the display name the
        Author knows the instance by, and the login its
        presentations will attest, recorded on the row
        for the identity check to read. Setup stands per
        instance by this construction: the configuration
        and the verifier stand under the instance's own
        key, no other instance's act touching them.
        Given an uptake statement instead (--bundle-taken-up
        or --cadence), the act records the surface's own
        uptake on its standing row and does nothing else:
        coverage's stated half, the surface's words on
        its own record."""
        check_name(key)
        row = self.rows.get(key)
        if bundle or cadence:
            if row is None:
                raise ValueError(f"{key} has no configuration row: give --shape and --desk to add one")
            self.rows.record_uptake(key, bundle=bundle, cadence=cadence)
            return self.rows.get(key)
        if shape or desk or credential or host or type_name or display_name or login:
            standing = row or {}
            given_credential = credential
            trow = None
            if type_name:
                trow = self.rows.type_row(type_name)
                if trow is None:
                    raise ValueError(f"{type_name} is not a standing surface type")
                shape = shape or trow["shape"]
                desk = desk or trow["desk_binding"]
                if not credential:
                    forms = _split(trow["credential_forms"])
                    credential = forms[0] if forms else credential
            type_id = trow["id"] if trow else standing.get("type_id")
            display_name = display_name or standing.get("display_name", "")
            login = login or standing.get("login")
            shape = shape or standing.get("shape", "")
            desk = desk or standing.get("desk", "")
            credential = credential or standing.get("credential", "")
            if shape == "persona":
                host = host or standing.get("host") or ""
                host_row = self.rows.get(host) if host else None
                if host_row is None or host_row.get("shape") == "persona":
                    raise ValueError(
                        f"{key} is declared a persona: --host must name a standing"
                        " surface row of its own, and a persona's host is never"
                        " another persona")
                if not given_credential and not standing.get("credential"):
                    credential = host_row["credential"]
                if shape not in SHAPES or not desk or credential not in METHODS:
                    raise ValueError(f"{key} has no configuration row: give --shape and --desk to add one")
                self.rows.configure(key, shape, desk, credential, host=host,
                                    type_id=type_id, display_name=display_name,
                                    login=login)
                return self.rows.get(key)
            if host:
                raise ValueError(
                    f"{key} names a host: only a persona row stands on a host —"
                    " declare --shape persona, or leave the host unnamed")
            credential = credential or GITHUB_DEVICE
            if shape not in SHAPES or not desk or credential not in METHODS:
                raise ValueError(f"{key} has no configuration row: give --shape and --desk to add one")
            self.rows.configure(key, shape, desk, credential,
                                type_id=type_id, display_name=display_name,
                                login=login)
            return self.rows.get(key)
        if row is None:
            raise ValueError(f"{key} has no configuration row: give --shape and --desk to add one")
        if not row.get("enrolled"):
            raise ValueError(f"{key} stands unenrolled: enroll writes no binding by itself —"
                             " enrolment completes at the surface's first verified presentation")
        self.rows.confirm(key)
        return self.rows.get(key)

    def revoke(self, key: str) -> bool:
        return self.rows.revoke(key)

    def desk(self, key: str) -> str:
        return self.rows.get(key)["desk"]

    def relation(self, key: str) -> dict | None:
        """An instance's desk-for relation (GR #2795),
        or None where it stands in no working-as mode."""
        return self.rows.relation(key)

    def co_orchestrator_subjects(self, key: str) -> list[str]:
        """The subject keys standing paired with
        one surface as co-orchestrators (GR
        #2846): the relations whose primary names
        this surface's key, or this surface's
        desk where the primary names the desk —
        the pair's other side, for the primary's
        merged read. A surface with no
        co-orchestrator subjects reads an empty
        list, and takes no pairing from it."""
        row = self.rows.get(key)
        if row is None:
            return []
        names = {key, row["desk"]}
        subjects = []
        for name in names:
            for relation in self.rows.relations_for_primary(name):
                if relation["mode"] == "co-orchestrator":
                    subjects.append(relation["subject"])
        return subjects

    def relation_desk(self, key: str) -> str | None:
        """The desk an instance's relation resolves to
        — the desk it works for: the primary surface's
        desk where the primary stands as a registry
        key, the primary itself where it names a desk.
        None where the instance stands in no relation.
        The routing reads this beside the desk field,
        under the same standing: a relation on an
        unenrolled instance resolves for no route."""
        relation = self.rows.relation(key)
        if relation is None:
            return None
        primary = self.rows.get(relation["primary"])
        if primary is not None:
            return primary["desk"]
        return relation["primary"]

    def attest_standalone(self, token: str, verifier: str = "") -> dict | None:
        """A presentation's standalone proof, before
        any row stands (GR #2795): the fact a
        self-declaration stands on. On the cloud leg,
        the token verifies on its own proof and its
        recordable claims are the identity; on the
        device leg, the App check attests the token's
        login and the verifier stands present — its
        hash is the identity the enrolment will bind.
        None where the presentation proves nothing
        standalone: a declaration made on it declares
        nothing and enrols nothing."""
        if not token:
            return None
        now = self._clock()
        if token.startswith("ghu_"):
            if not verifier:
                return None
            login = self._attested_login(token, now)
            if login is None:
                return None
            return {"method": GITHUB_DEVICE, "login": login,
                    "verifier_hash": verifier_hash(verifier)}
        if token.count(".") == 2:
            claims = oidc.recordable(token, self._keys, now)
            if claims is None:
                return None
            return {"method": CLOUD_OIDC, "claims": claims}
        return None

    def declare(self, key: str, *, type_name: str, display_name: str = "",
                mode: str, primary: str, token: str,
                verifier: str = "") -> dict:
        """A surface's self-declaration (GR #2795):
        the helper case of the declaration act, made
        by the surface itself over the signed route.
        The declaration writes the registry row and
        its desk-for relation; the presentation that
        carries it — proved standalone first — is the
        instance's first verified presentation, and
        enrolment completes over the just-written row
        by the standing verify, in that order
        (GR #2320's form stands: the declaration
        declares, the credential verifies, and the
        credential creates nothing). Every refusal
        stands in plain words and writes nothing."""
        check_name(key)
        proof = self.attest_standalone(token, verifier)
        if proof is None:
            raise ValueError(
                "the presentation does not prove standalone — a declaration"
                " is made under a presentation that verifies on its own"
                " proof (the cloud token's signature and claims, or the"
                " device token's App attestation with its verifier), and"
                " this one does not")
        if self.rows.get(key) is not None:
            raise ValueError(
                f"{key} already stands declared in the registry — a declared"
                " instance is re-declared by the host act, never by this"
                " route")
        trow = self.rows.type_row(type_name)
        if trow is None:
            raise ValueError(f"{type_name} is not a standing surface type")
        forms = _split(trow["credential_forms"])
        if proof["method"] not in forms:
            raise ValueError(
                f"a {type_name} instance presents {' or '.join(forms)}, not"
                f" {proof['method']} — the declaration's presentation is not"
                " in its type's form")
        if mode not in ("pseudo-desk", "co-orchestrator"):
            raise ValueError(
                "the declaration names its mode — pseudo-desk or"
                " co-orchestrator; orchestration is a mode, and a helper"
                " instance stands in one of the two")
        primary_row = self.rows.get(primary)
        if primary_row is None and not self.rows.desk_stands(primary):
            raise ValueError(
                f"{primary} names neither a standing surface nor a desk"
                " standing in the layer — a desk-for declaration names the"
                " desk it works for, and the layer carries no such desk")
        if proof["method"] == GITHUB_DEVICE:
            holder = self.rows.identity_holder(
                trow["id"], verifier_hash=proof["verifier_hash"])
            identity = "its verifier"
        else:
            holder = self.rows.identity_holder(
                trow["id"], subject=proof["claims"]["subject"])
            identity = "its subject"
        if holder is not None:
            raise ValueError(
                f"the attested identity already stands on {holder}, another"
                f" row of the {type_name} type — one identity stands on"
                " exactly one row of its type, and this declaration enrols"
                " no second")
        self.enroll(key, type_name=type_name, display_name=display_name,
                    login=proof.get("login") or "")
        self.rows.set_relation(key, mode, primary)
        row = self.verify(key, token, verifier)
        if row is None:
            raise ValueError(
                f"{key} stands declared but its presentation did not enrol"
                f" it — the declaration stands and {identity} did not verify"
                " against the row it wrote; the host act reads the row")
        return row

    def app(self) -> dict | None:
        """The one App's configuration as this serve
        holds it (client ID, secret, owner), or None
        where no App stands configured."""
        return load_app(self.app_file)

    def owner_login(self) -> str | None:
        """The recorded owner identity's login (GR
        #3074): the owner identity standing as its own
        record in the registry keyspace — a row of the
        user kind (user names the species, statement
        82; the kind word settled on GR #3025), its
        owner standing the record's own data: the row
        the keyspace names 'owner', the row the
        identity assets record's subject names — read
        for its recorded login alone. No owner record
        standing (or a record carrying no login)
        answers None: the identity is a recorded fact,
        and a check that needs it reads the record,
        never a configuration file's say-so."""
        for row in self.rows.all():
            if row.get("key") == "owner" \
                    and row.get("type") == "user":
                login = row.get("login")
                return str(login) if login else None
        return None

    def owner_attested(self, token: str) -> bool:
        """The token is the owner's, minted by the
        signal App — the attestation the owner gate
        (GR #2338) stands its sessions on."""
        return self._owner_attested(token, self._clock())

    def _owner_attested(self, token: str, now: float) -> bool:
        app = load_app(self.app_file)
        if app is None:
            return False
        login = self._attested_login(token, now)
        owner = self.owner_login()
        return bool(login) and owner is not None \
            and login.lower() == owner.lower()

    def _attested_login(self, token: str, now: float) -> str | None:
        """The login the token attests, under the App
        check alone (GR #2766): the token minted by the
        one App, its login named — cached as the owner's
        check has always been cached. Whose login it
        must be is the identity check's, made against
        the row the presentation stands for."""
        app = load_app(self.app_file)
        if app is None:
            return None
        key = hashlib.sha256(json.dumps([app, token], sort_keys=True).encode("utf-8")).hexdigest()
        with self._lock:
            hit = self._login_cache.get(key)
            if hit and hit[1] > now:
                return hit[0]
        login = github.attest(app, token, self._opener)
        if login:
            with self._lock:
                self._login_cache = {k: v for k, v in self._login_cache.items() if v[1] > now}
                self._login_cache[key] = (login, now + CACHE_SECONDS)
        return login

    def verify(self, surface: str, token: str, verifier: str = "") -> dict | None:
        """The declared surface's row when its credential verifies it.

        The device leg's two checks stand apart
        (GR #2766): the App check attests the token's
        login before the row is read — a foreign App's
        token is refused there, whoever it attests —
        and the identity check then reads that login
        against this row's recorded login alone: a
        stranger's token, minted by the one App for
        another GitHub user, is refused here, and one
        user's two instances stand as two rows under
        the one recorded login, told apart by their
        bindings."""
        if not surface or not token:
            return None
        now = self._clock()
        method = GITHUB_DEVICE if token.startswith("ghu_") else CLOUD_OIDC
        login = None
        if method == GITHUB_DEVICE:
            login = self._attested_login(token, now)
            if login is None:
                return None
        if method == CLOUD_OIDC and token.count(".") != 2:
            return None
        try:
            row = self.rows.get(surface)
        except Exception:
            return None
        if row is None or row["credential"] != method:
            return None
        if row.get("revoked_at"):
            # A revoked row enrols nothing (GR #2795):
            # the stamp tells revocation apart from a
            # row that never enrolled, and it stands
            # until a host re-declaration clears it —
            # the revoked surface's own presentation,
            # however sound, is refused here.
            return None
        if method == GITHUB_DEVICE:
            recorded = row.get("login")
            if recorded and recorded.lower() != login.lower():
                return None
            if not row.get("enrolled"):
                # Enrolment at first verified presentation
                # (GR #2406): the token stands App-attested
                # above, its login checked against the row's
                # recorded login, and the request presents
                # the verifier only its holder can present —
                # the serve enrols the hash of that very
                # verifier, on the presentation's own proof.
                # A request carrying no verifier enrols
                # nothing. The cross-row refusal stands
                # first (GR #2743): a binding already
                # standing on another row of this type
                # enrols no fresh row here.
                if not verifier:
                    return None
                digest = verifier_hash(verifier)
                holder = self.rows.identity_holder(
                    row.get("type_id"), verifier_hash=digest)
                if holder and holder != surface:
                    return None
                self.rows.enroll_first(surface, verifier_hash=digest)
                row = self.rows.get(surface)
                if row is None or not row.get("enrolled"):
                    return None
                if not row.get("login"):
                    # The row's recorded login is the
                    # identity later presentations are
                    # checked against: where the declaration
                    # named none, the first verified
                    # presentation records its own.
                    self.rows.record_login(surface, login)
                    row = self.rows.get(surface)
                elif row["login"].lower() != login.lower():
                    # A race's winner recorded another
                    # login: this presentation is not the
                    # winner's, and is refused against it.
                    return None
            ok = bool(verifier) and hmac.compare_digest(verifier_hash(verifier), row["verifier_hash"] or "")
            if ok:
                # The host's verified presentation enrols
                # its declared personas with it (GR #2271,
                # slice 2): they hold no presentation of
                # their own to stand on.
                self.rows.enroll_personas(surface)
            return row if ok else None
        if not row.get("enrolled"):
            # Enrolment at first verified presentation
            # (GR #2406): the token verifies on its own proof
            # — signature, issuer, a managed runtime, its
            # lifetime — and the serve records the subject,
            # audience and repositories it carries. The
            # request then answers under the just-recorded
            # claims, checked by the standing act below like
            # any later one; a token that does not verify, or
            # carries no claims to record, enrols nothing.
            # The cross-row refusal stands first (GR #2743):
            # a subject already standing on another row of
            # this type enrols no fresh row here.
            claims = oidc.recordable(token, self._keys, now)
            if claims is None:
                return None
            holder = self.rows.identity_holder(
                row.get("type_id"), subject=claims["subject"])
            if holder and holder != surface:
                return None
            self.rows.enroll_first_claims(surface, **claims)
            row = self.rows.get(surface)
            if row is None or not row.get("enrolled"):
                return None
        if oidc.verify(row, token, self._keys, now) > now:
            # The host's verified presentation enrols its
            # declared personas with it (GR #2271, slice 2).
            self.rows.enroll_personas(surface)
            return row
        return None
