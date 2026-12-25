## The review: the opposite-route seat

A built diff is reviewed by a seat that is never the
builder's own engine by default. `gameright flow review`
seats the review of a run's standing implement attempt —
its sealed diff is the review's input — choosing the
reviewer from the profiles the tree declares under
boot.profiles in design/routes.yaml (see
[routes.md](../routes.md)) by **route distance** from the
builder named with `--builder`:

- The reviewer must differ from the builder in engine or
  route. Among the declared profiles, the seat goes to
  the one whose capability vector differs from the
  builder's on the most axes; declaration order breaks a
  tie. That seat is the **opposite-route** disposition.
- When every other profile rides the builder's own route,
  the seat differs in engine alone — the
  **opposite-engine** disposition.
- When the roster names no profile but the builder, no
  opposite seat stands: the builder reviews its own work
  under the **same-engine** disposition — named on the
  record and in the output, never a silent fallback.

The choice and its reason are stated on the run's
record, in its `reviews` list: the builder and the seat
beside their routes and vectors, the disposition, the
axes the seat differs on, and the diff under review with
its digest and the attempt it seals. A run gets one
review; a review in a terminal state is not re-seated
under the same run.

The review runs under the same assignment-and-deposit
contract the agent steps run under. The first invocation
seats the reviewer and records the assignment, the review
*awaiting*; the completing invocation deposits the
reviewer's answer at the contracted path
(`flow-runs/<id>/review.md`, via `--verdict FILE`), read
under the verdict grammar ADE's review stage uses:

- **APPROVE on the first line** — the diff stands
  approved as it stands; what follows the first line is
  the reviewer's prose.
- **A patch** — the deposit is a unified diff: the
  review answers the diff with a change, and the record
  names the paths the patch carries.
- **Neither** — the deposit speaks no verdict, and the
  review records *failed*, naming the grammar it was
  owed. A session that deposits nothing, or an empty
  review, records a failed review the same way. No
  verdict is fabricated over a deposit that did not
  speak one.

```sh
gameright flow review --run ID --builder grok-build
# seat the review; the assignment names the seat, the
# diff under review, and the verdict's contracted path
gameright flow review --run ID --verdict review.md
# deposit the reviewer's answer and seal the verdict
```
