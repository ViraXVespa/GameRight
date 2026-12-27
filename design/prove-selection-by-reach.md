# Selection by reach

Status: current plan  
Read when: how a change's selection is derived — the classes, the keying, the safe default

A change's selection is the set of suites that can judge what the change can break. The derivation reads the change, not the tree's habits: scope follows the change.

## The classes

Every change set falls to a class by what it can break, and the class names its selection:

- **Words-only** — words and generated surfaces (docs, markdown, changelog, banked records). No suite judges them; the change selects nothing of its own, and the board's classify verdict stands the tests job down whole — unless the change removes one of them and standing code reads it: the removal's readers judge it, under the derivation's removal leg below.
- **CI-only** — the run plan's own text (the workflows). Its judges are the CI-setup suites and the tree's guards: the prove door's suites plus the always-run root suite. No other area's suites stand in its selection.
- **Single-area** — one package or door. Its selection is that area's suites, reached through the import graph and the door keying, plus the always-run root suite.
- **Full** — the whole corpus, in two shapes: a change to the selection's own inputs (the declaration, the routes map it keys from), which the classifier cannot price against its own map; and a change to the root build declaration, which carries the install chain every suite stands on.

## The derivation's order

1. **The import graph** — a changed module selects the tests that reach it through the graph, transitively, every selected test named with its derivation, so the selection can be judged, not trusted.
2. **Removal readers** — a changed path that does not stand in the tree is a removal (or a rename away), and a deletion's blast radius is its readers, who stand on paths the change never touches. The consumer graph derives them: the tests that reach the removed surface through the tree's path references (a read position — a `read_text` receiver, a read-mode `open`, a module loader's argument) and its imports, each named with its chain. The leg fires before the no-tests classes are consulted — a removed surface's class is no answer to its readers — and a removed path no standing file reads derives nothing and falls through to the classes below. Readers standing in non-Python text are not derived, and a path merely named as data is not a read; the boundary stands stated where the derivation lives.
3. **Door keying** — where the graph is silent (a baseline, a rules file, an unimported module), the changed path keys to its doors and selects those doors' suites whole: an unimported module earns its door's suite instead of the corpus. A path standing in a doorless suite keys to that suite itself.
4. **The no-tests classes** — words and generated surfaces select nothing; their freshness is other machinery's read.
5. **The safe default** — a code path no graph reach and no key of any kind reaches selects the whole suite.

## The always-run root suite

The root suite is the tree's guard layer — the package guards, the command-coverage map, the metapackage records — and the only judge of the no-tests fixture classes: the benchmark runner's code, the sample project, the fit readers of the docs and showcase surfaces. Its verdict depends on the tree as a whole, so the PR selection unions it into every selection that runs. It is the design's standing tax, named here and priced in the budgets — an exception stated in the open, not an accident of the union.

## The safe default, and its price

The default exists so a new module with no test cannot pass by running nothing. Its price is blast radius: one unkeyed path widens a scoped change to the whole corpus. The design's answer is keying by measurement: housekeeping shapes — merge-time configuration, banked records, the board's own cache artifacts — are keyed or placed in the no-tests class as measurement names them, with their reasons stated in the declaration. The default itself is never weakened; it narrows only as the map learns.

## Widening

Widening is this system's defect form, wherever it occurs: a selection that runs suites no path in the change touches — by an unkeyed path falling to the default, by a trigger line standing where a keying belongs, or by a runner executing at a coarser grain than the derivation states. The run plan's precision figure reads it on the plan's face: the selected suites that touch the change against the suites the plan covers. A widened run fails the standard whatever its total time says.
