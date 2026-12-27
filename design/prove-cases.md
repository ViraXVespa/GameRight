# Prove cases

Status: current plan  
Read when: prove cases' design — cases as data, their derivation, execution, ledger, coverage, and reach

A prove case is a proof stated as data: a named claim about the tree, the fixture or specimen it judges, and the verdict it returns. Cases exist so that a behaviour worth proving is declared once, in a form the machinery can derive, execute, and account for — rather than living as a test someone remembers writing.

## The parts

- **Derivation** (`casederive`): cases are derived from their declarations — the tree's case sources name what is to be proved, and the derivation produces the executable set. A case that cannot be derived from a declaration is hand-made mass, and the ratio record's discipline applies to it.
- **Execution** (`caseexec`, `caserunner`): a case runs in its declared environment and returns its verdict in the shared grammar. The runner is generic; everything case-specific stands in the case's data.
- **The ledger** (`caseledger`): every execution is recorded — the case, the tree it ran against, the verdict, the cost. The ledger is what makes a firing record possible: which cases have ever caught anything is a read of the ledger, not a recollection.
- **Coverage and reach** (`casecoverage`, `casereach`): coverage states which declared claims the standing cases actually judge; reach states which changes a case's verdict speaks for. A case whose reach no change can touch is mass without a verdict's value, and the coverage read names it.

## The discipline

Cases are functionality only where they serve a justification: a case is the sole proof of a real behaviour, or it is weight. The ledger's firing record is the evidence the judgement runs on — a case family that has never fired with a true catch is weighed as a family, and cut or kept on that record, per the test-ratio record ([test-ratio.md](test-ratio.md)). New cases are added as data with their claim stated; a case whose claim cannot be stated does not stand.
