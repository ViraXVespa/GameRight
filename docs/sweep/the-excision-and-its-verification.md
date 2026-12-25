## The excision, and its verification

An excision is planned as whole line ranges, with one
blank line dropped at a seam where a removal stood between
two blanks. The plan is verified against the original
before anything is written — the edited text must stand
byte-identical to the original everywhere outside the
excised spans — and after the edit is applied through the
API, the body is read back and required to stand
byte-identical to the plan. Any verification failure is a
hard stop: the run fails, names the item, and applies
nothing further.

Edits are silent. The tool posts no comment, no notice,
nothing about a removal, anywhere.
