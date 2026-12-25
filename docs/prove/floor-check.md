## Language-version floors: `gameright prove floor-check`

A floor is a promise a tree makes in its own declarations —
`requires-python` in a pyproject, the feature version in a
project.godot — and `floor-check` (issue #843) judges whether
the tree's surfaces honor it. It is the coupled form of
DepthDriver's local `tools/floor_check.py`. PR CI habitually
runs the newest interpreter only, so a call the floor does
not have passes every PR gate and fails a day later on the
floor leg or the nightly; this is the PR-time gate that
names it, per surface:

- **python** — every .py file is parsed on its governing
  floor's grammar (the nearest declaring pyproject wins: the
  root's floor for the root's files, a package's for its own)
  and scanned for the catalogued stdlib names and kwargs
  added after that floor. A name is a violation only when
  its version stands *above* the floor judging it — the
  floor's own stdlib is its own.
- **ci** — the workflow files' version pins: a
  `python-version` below the tree's *lowest* declared Python
  floor verifies nothing the tree declares, and a Godot pin
  below the lowest declared Godot floor runs an engine the
  tree does not declare. Versions between the lowest and
  highest floors are the tree's own matrix business — a
  floor leg is deliberate, and the check does not
  second-guess it.
- **godot** — a project.godot's `config/features` declares
  the floor for its subtree; GDScript carries no grammar a
  stdlib parser can hold against a floor, so the surface's
  judged content is its pins, and the floor itself is
  reported.

A pyproject whose `requires-python` stands but names no
`>=` floor is named as a declaration that cannot be honored
as read. A tree declaring no floor anywhere stands INFO —
nothing judged, never a vacuous pass. The check stands in
the prove umbrella (selected by a .py change, a declaration
change, or a workflow change) and, for a tree declaring a
floor, as a generated job from `setup ci`. It reads only;
over MCP it classifies as a **read**.
