"""A surface registry over a fake GitHub, for serve tests."""
from __future__ import annotations

import base64
import io
import json
import urllib.error
from pathlib import Path

from gameright.core import surfacecredential as cred
from gameright.signal.domainschema.tables_surfaces import SURFACE_ROWS, SURFACE_TYPE_ROWS
from gameright.signal.surfaceauth import SurfaceRegistry
from gameright.signal.surfaceauth.registry import app_path, save_app

# The fake's type table, in the schema seed's own
# form: ids in the seed's order, the list facts
# comma-joined as the table stores them.
_TYPE_ROWS = [
    {"id": index + 1, "name": name, "shape": shape,
     "credential_forms": ", ".join(credentials), "desk_binding": desk,
     "route_forms": ", ".join(routes), "setup_population": ", ".join(setup)}
    for index, (name, shape, credentials, desk, routes, setup)
    in enumerate(SURFACE_TYPE_ROWS)
]
_TYPE_IDS = {t["name"]: t["id"] for t in _TYPE_ROWS}


class FakeGitHub:
    def __init__(self):
        self.tokens: dict[str, tuple[str, str]] = {}
        self.calls = 0

    def __call__(self, request, timeout=None):
        self.calls += 1
        client_id = request.full_url.split("/")[-2]
        basic = base64.b64decode(request.get_header("Authorization").split()[1]).decode()
        token = json.loads(request.data)["access_token"]
        app, login = self.tokens.get(token, ("", ""))
        if app != client_id or basic != f"{client_id}:secret-{client_id}":
            raise urllib.error.HTTPError(request.full_url, 404, "nf", {}, None)
        return io.BytesIO(json.dumps({"app": {"client_id": app}, "user": {"login": login}}).encode())


class MemoryRows:
    """The surfaces table's seeded rows, in memory.

    The seed carries the instance grain as the migrated
    layer carries it (GR #2766): each standing row's
    type, its display name (its desk's name, as the
    settlement's table carries them), and the device
    rows' recorded login — the fake's owner login,
    "owner", as the layer's carries the Author's. The
    owner identity stands as its own row (GR #3074),
    carrying the fake's owner login in the record's
    own form."""

    def __init__(self):
        self.rows = {}
        self.relations = {}
        for key, shape, desk, credential in SURFACE_ROWS:
            self.configure(key, shape, desk, credential,
                           type_id=_TYPE_IDS[key], display_name=desk,
                           login="owner" if credential == "github-device" else None)
        self.configure("owner", "user", "", "github-device",
                       type_id=_TYPE_IDS["user"], display_name="Owner",
                       login="owner")

    def _typed(self, row):
        row = dict(row)
        row["type"] = next((t["name"] for t in _TYPE_ROWS
                            if t["id"] == row.get("type_id")), None)
        return row

    def all(self):
        return [self._typed(r) for _, r in sorted(self.rows.items())]

    def get(self, key):
        row = self.rows.get(key)
        return self._typed(row) if row else None

    def configure(self, key, shape, desk, credential, host=None, *, type_id=None,
                  display_name="", login=None):
        standing = self.rows.get(key) or {}
        self.rows[key] = {"key": key, "shape": shape, "desk": desk, "credential": credential,
                          "verifier_hash": None, "subject": None, "audience": None, "repos": [],
                          "enrolled": False, "confirmed_at": None, "revoked_at": None,
                          "host": host,
                          "type_id": type_id if type_id is not None
                          else standing.get("type_id"),
                          "display_name": display_name or standing.get("display_name", ""),
                          "login": login if login is not None
                          else standing.get("login"),
                          "uptake_bundle_at": standing.get("uptake_bundle_at"),
                          "uptake_cadence": standing.get("uptake_cadence", "")}

    def type_row(self, name):
        return next((dict(t) for t in _TYPE_ROWS if t["name"] == name), None)

    def type_rows(self):
        return [dict(t) for t in _TYPE_ROWS]

    def identity_holder(self, type_id, *, verifier_hash="", subject=""):
        if not type_id or not (verifier_hash or subject):
            return None
        for key, row in self.rows.items():
            if row.get("type_id") != type_id:
                continue
            if verifier_hash and row.get("verifier_hash") == verifier_hash:
                return key
            if subject and row.get("subject") == subject:
                return key
        return None

    def record_login(self, key, login):
        row = self.rows.get(key)
        if not row or row.get("login"):
            return False
        row["login"] = login
        return True

    def record_uptake(self, key, *, bundle=False, cadence=""):
        row = self.rows.get(key)
        if not row or not (bundle or cadence):
            return False
        if bundle:
            row["uptake_bundle_at"] = "recorded"
        if cadence:
            row["uptake_cadence"] = cadence
        return True

    def enroll_personas(self, host):
        host_row = self.rows.get(host)
        if not host_row or not host_row["enrolled"]:
            return False
        stamped = False
        for row in self.rows.values():
            if row.get("host") == host and row["shape"] == "persona" and not row["enrolled"]:
                row["enrolled"] = True
                stamped = True
        return stamped

    def confirm(self, key):
        row = self.rows.get(key)
        if not row or not row["enrolled"]:
            return False
        row["confirmed_at"] = "recorded"
        return True

    def enroll_first(self, key, *, verifier_hash):
        row = self.rows.get(key)
        if not row or row["enrolled"]:
            return False
        row.update(verifier_hash=verifier_hash, enrolled=True)
        return True

    def enroll_first_claims(self, key, *, subject, audience, repos):
        row = self.rows.get(key)
        if not row or row["enrolled"]:
            return False
        row.update(subject=subject, audience=audience, repos=list(repos), enrolled=True)
        return True

    def revoke(self, key):
        row = self.rows.get(key)
        if not row or not row["enrolled"]:
            return False
        self.configure(key, row["shape"], row["desk"], row["credential"])
        # The stamp lands after the configure that
        # clears it (GR #2795): a re-declaration is
        # what clears a revocation, never the
        # revocation's own act.
        self.rows[key]["revoked_at"] = "recorded"
        for other in self.rows.values():
            if other.get("host") == key and other["enrolled"]:
                other["enrolled"] = False
                other["confirmed_at"] = None
        return True

    def set_relation(self, subject, mode, primary):
        self.relations[subject] = {"subject": subject, "mode": mode,
                                   "primary": primary}

    def relation(self, subject):
        found = self.relations.get(subject)
        return dict(found) if found else None

    def desk_stands(self, name):
        return bool(name) and any(
            row["desk"] == name for row in self.rows.values())


def registry(root, *surfaces, desk: str = ""):
    """(registry, {surface: signed headers})."""
    github = FakeGitHub()
    save_app(root, "Iv1.signal", "secret-Iv1.signal", "Owner")
    reg = SurfaceRegistry(MemoryRows(), app_path(root), opener=github)
    github.tokens["ghu_owner"] = ("Iv1.signal", "owner")
    signed = {}
    for name in surfaces or ("muse",):
        if desk:
            standing = reg.rows.get(name)
            reg.rows.configure(name, standing["shape"], desk, standing["credential"])
        reg.rows.enroll_first(name, verifier_hash=cred.verifier_hash(f"v-{name}"))
        signed[name] = cred.headers({"surface": name}, "ghu_owner", f"v-{name}")
    reg.github = github
    return reg, signed


def signed_in(root, surface: str = "muse", serve_url: str = "http://127.0.0.1:8790") -> str:
    """A signed-in surface configuration; returns its path."""
    path = Path(root) / f"{surface}.json"
    cred.write_private(path, {"surface": surface, "serve_url": serve_url,
                              "credential": cred.GITHUB_DEVICE, "client_id": "Iv1.signal"})
    cred.write_private(cred.credential_path(path), {"access_token": "ghu_owner"})
    cred.write_private(cred.verifier_path(path), {"verifier": f"v-{surface}"})
    return str(path)

# A throwaway RSA key used only to sign test identity tokens.
TEST_N = int(
    "adb7b1bedd16aeb4dbb567a3e916786d1e2806019fa756a340e7107f0821564f"
    "6df10314f83f99f96420fa93d28365b1ea684ae1bfca0756a250b67b50e2318a"
    "c6b0d6dd1cbbe0ffe305df54bf06458ed1c3c6d00b562554a1b8e2288b10a3f3"
    "ee3e5c1380b60b03779e94f22a23e95a0775b789dc9a66f8235c2e9404fec0d6"
    "dc8027ddcd947242ee4bda35de2aa411dcfdca73ffd682e7a00ab7729afc668f"
    "dbd0d8d0bb842527ca6b592ba4487d2f0805b93d93a7dc78dcbe3bd968a762d2"
    "a43f9925a75bc7cd5aaf202c40330ffe345ed30df0d53cdf8c0b5cb9d11f1b5a"
    "2b94d8eb48805b995b8b2f4ee803b9fa5d593e4df8191a7671cf3a0bff3f2f3d", 16)
TEST_D = int(
    "03a4b3232422ea261be789956bf98f2c06b26331dc85d770d4172486ed863977"
    "b0001a86f18fefec4597d5798d3439494a77c67e4695f7a26f040f57b5c210b4"
    "eee6dd92c49c02238bc0df46b93ce9ef8d61b4453fbf9e47d09e7e8bc822e0b5"
    "687d41541d627407ae1612dca35a9e75c76b461eab94476d93dc4693cf2902a5"
    "561fcfeea0587fdac8bc159ae8f71aa37718365d720fc627463389a16b6ca7af"
    "308d334ed07680a660005af28643bea2950d3a930c41306c38c3965a95630ca8"
    "d2e22850de5057503fe763f5520e5b1f21a5d5cbdf7abc6405d63160b0ec6aa5"
    "866eb6f84f84558f57c3263662c084039376be02e9677d6ead4a5d03282a1817", 16)
