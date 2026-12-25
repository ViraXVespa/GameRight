from __future__ import annotations
import json
from .claims import _outcome, fetch


def _pypi_record(name: str, fetch) -> tuple[dict | None, dict]:
    """(record, failure): the package's PyPI record,
    or the outcome that stands in its place — refuted
    when PyPI answers that no such package stands,
    unverifiable when the read cannot settle it."""
    read = fetch(f"https://pypi.org/pypi/{name}/json")
    if read.status is None:
        return None, _outcome(
            "unverifiable", f"the PyPI read did not land ({read.problem})"
        )
    if read.status == 404:
        return None, _outcome(
            "refuted", f"PyPI carries no package named {name}"
        )
    if read.status != 200:
        return None, _outcome(
            "unverifiable",
            f"the PyPI read answered {read.status}, a form "
            "the check does not spend",
        )
    try:
        info = json.loads(read.body).get("info", {})
    except ValueError:
        return None, _outcome(
            "unverifiable", "the PyPI record did not parse as JSON"
        )
    return {"name": info.get("name", name), "version": info.get("version", "")}, {}


def _check_pypi(fields: dict, fetch) -> dict:
    package = fields.get("package", "")
    if not package:
        return _outcome("unverifiable", "no source named: the claim names no package")
    record, failure = _pypi_record(package, fetch)
    if record is None:
        return failure
    claimed = fields.get("version", "")
    if claimed and claimed != record["version"]:
        return _outcome(
            "refuted",
            f"PyPI reads {record['name']} at version "
            f"{record['version']}, not {claimed}",
        )
    return _outcome(
        "verified",
        f"PyPI reads {record['name']} at version {record['version']}",
    )


def _check_pypi_family(fields: dict, fetch) -> dict:
    stem = fields.get("stem", "")
    members = fields.get("members", "").split()
    if not stem or not members:
        return _outcome(
            "unverifiable",
            "no source named: the claim names no stem or no members",
        )
    versions = []
    for member in members:
        if member != stem and not member.startswith(stem + "-"):
            return _outcome(
                "refuted", f"{member} does not stand under the stem {stem}"
            )
        record, failure = _pypi_record(member, fetch)
        if record is None:
            if failure["state"] == "refuted":
                return _outcome(
                    "refuted",
                    f"the family under {stem} does not stand: {failure['read']}",
                )
            return failure
        versions.append(f"{record['name']} {record['version']}")
    return _outcome(
        "verified", "PyPI reads the family standing: " + ", ".join(versions)
    )


def _check_domain(fields: dict, fetch) -> dict:
    name = fields.get("name", "")
    claimed = fields.get("state", "")
    if not name or claimed not in ("registered", "unregistered"):
        return _outcome(
            "unverifiable",
            "no source named: the claim names no domain, "
            "or no state of registered / unregistered",
        )
    read = fetch(f"https://rdap.org/domain/{name}")
    if read.status is None:
        return _outcome(
            "unverifiable", f"the RDAP read did not land ({read.problem})"
        )
    if read.status == 404:
        standing = "unregistered"
        detail = f"the RDAP read finds no registration for {name}"
    elif read.status == 200:
        standing = "registered"
        detail = f"the RDAP read finds {name} registered"
        try:
            record = json.loads(read.body)
            for entity in record.get("entities", []):
                if "registrar" in entity.get("roles", []):
                    handle = entity.get("handle", "")
                    if handle:
                        detail += f" (registrar {handle})"
                    break
        except ValueError:
            pass
    else:
        return _outcome(
            "unverifiable",
            f"the RDAP read answered {read.status}, a form "
            "the check does not spend",
        )
    if standing != claimed:
        return _outcome(
            "refuted", f"{detail}; the claim states {claimed}"
        )
    return _outcome("verified", detail)


def _check_handle(fields: dict, fetch) -> dict:
    handle = fields.get("handle", "")
    if not handle:
        return _outcome(
            "unverifiable", "no source named: the claim names no handle"
        )
    read = fetch(f"https://api.github.com/users/{handle}")
    if read.status is None:
        return _outcome(
            "unverifiable", f"the GitHub read did not land ({read.problem})"
        )
    if read.status == 404:
        return _outcome(
            "refuted", f"GitHub carries no account named {handle}"
        )
    if read.status != 200:
        return _outcome(
            "unverifiable",
            f"the GitHub read answered {read.status}, a form "
            "the check does not spend",
        )
    try:
        record = json.loads(read.body)
    except ValueError:
        return _outcome(
            "unverifiable", "the GitHub record did not parse as JSON"
        )
    kind = {"User": "user", "Organization": "org"}.get(record.get("type", ""))
    claimed = fields.get("kind", "")
    if claimed and claimed != kind:
        return _outcome(
            "refuted",
            f"the GitHub record reads {record.get('login', handle)} "
            f"as a {kind or record.get('type')}, not a {claimed}",
        )
    return _outcome(
        "verified",
        f"the GitHub record reads {record.get('login', handle)} "
        f"standing as a {kind or record.get('type')}",
    )


_CHECKERS = {
    "pypi": _check_pypi,
    "pypi-family": _check_pypi_family,
    "domain": _check_domain,
    "github-handle": _check_handle,
}
