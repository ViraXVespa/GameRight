bump: minor
ship: yes
kind: added

The Document worker (GR #3032): design statements now fold into the corpus. A new write route in the design database's family, `gameright doc design-fold`, folds a standing statement into its piece as one section row established by the statement — its text carried whole under a provenance head of the closed set (source, author, verbatim origin where relayed) — or folds the unfolded set whole at a stated floor; a statement not standing, not `standing`, or already folded is refused in plain words. Beside it, the Document worker stands as a consumer in the signal layer's wake-and-reread form on the design schema's own notice channel: woken by a design write, it re-reads the unfolded set and folds what stands, each fold in its own transaction, so a settlement dispatched through `design-note` is carried into the corpus by machinery instead of sitting uningested.
