## Routes: one store, three kinds of agent

Agents differ in what they can do — a **local** agent edits
a checkout where it runs, a **cloud** agent works a hosted
workspace, a **web** agent is a chat interface that cannot
touch code at all ([the route model](../routes.md)). A skill
declares the routes it serves on its `Routes:` header line;
no line means it serves all three. Asking with `--route`
filters the list to the skills serving that route, and
printing a skill for a route serves that route's **variant
file** where one stands — a whole second form of the
procedure, written for what that route's agent can actually
do — and otherwise the base form; the result line says
which form it served. Asking with no route named returns
the base form, exactly as a route-blind caller has always
been served. The first variant is `oversized-files`' web
form: the base procedure drives checks and moves code,
which a web agent cannot do, so the web form emits the
split instead — the inventory, the plan, and every
resulting file whole, as artefacts for a code-capable hand
to apply.

Load a skill when its applies-when line matches the work in
front of you, then follow it as written: a skill is
self-contained — the whole process, start to finish, with no
other reading required.
