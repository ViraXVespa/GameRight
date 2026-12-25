## 2. Prepare and implement

- Add the cheapest missing signal, gated so shipping behavior is unchanged. If blocked or awaiting design, update the task and stop that work.
- Implement the named outcome, not a guessed cause. New systems need an agreed owner, design doc, save/entry behavior, and prove coverage before code. Helpers inside one system are implementer decisions; a new cross-system owner, live-module replacement, or greenfield rewrite needs approval first.
- Update mapped assertions for behavior you change. Add a check or runner only when existing coverage cannot express the requirement.
- Run the project's load check for changed code once edits are complete. Tool or doc-only work does not need a gameplay run merely to obtain a screenshot.
- **Second topic door:** any second system touched needs its own source and doc review; unresolved design goes to {{owner}} before implementation.
