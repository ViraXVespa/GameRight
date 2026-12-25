## `gameright setup install-check`: the install, read back

The install route's read-back (issue #782): after an install,
the installed GameRight distributions are read back and
judged against the expected version, so a stale install is
refused in plain words at install time instead of surfacing
later as a gate that cannot pass. The expected version is
`--expect` when named, else the version a GameRight checkout
at `--root` carries, else the latest published release; when
no source answers, the verdict is INFO naming the installed
versions with the distance stated as unknown, never a
fabricated pass. A distribution that is not installed is a
stated fact (partial installs are the supported shape), and
one ahead of the expected version is stated as ahead; what
fails is an installed distribution behind the expected
version — each refusal naming the installed version, the
expected version, and the remedy, `pip install --upgrade`,
because a plain install reports the installed version
already satisfied and changes nothing. The route's own
commands (install.md, the adoption guide, the bundled
install-and-adopt skill) carry the `--upgrade` form, so the
surfaces state the same commands this check enforces.
Writes nothing.

```
gameright setup install-check                  # judge this environment's install
gameright setup install-check --expect 0.3.2   # …against a named version
```
