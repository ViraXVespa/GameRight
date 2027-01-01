## Adding a skill

Add one file under `data/skills/` in the format above, plus
the changelog entry every change owes. No registry, code or
index edit is needed — the command derives its list from the
package contents, and the format tests fail a file whose
header is malformed or whose size breaks the budgets.
The skill must also *register*: the registration check
(`test_skillregistry`, issue #778) enumerates the store and
states every skill into exactly one accounting class —
a pack member, a corpus-measured skill, or a deliberate
standalone named in this doc — and resolves every standing
version pin in the suites against the store. A skill in no
class fails the suite, named, so a skill cannot ship
loadable and unaccounted for; the check prints its census
(skills by class, pinned and unpinned) in one run.
Whether a new skill *earns* its place is measured, not
assumed: the skills programme keeps a benchmark corpus
(the benchmark results record — the `state` schema's
rows in the design database since GR #3068, with its rendered
summary) recording with-skill and without-skill runs of the
operations the skills cover — tokens, steps, extra reads and
completion — so a skill that does not streamline its
operation is a measured fact, not an opinion. Runs are
measured per skill × route served, and each row records the
route it exercised; rows from before the route dimension
carry none and stand unrewritten.
