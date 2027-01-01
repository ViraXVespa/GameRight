bump: patch
ship: yes
kind: fixed

The live suite's claim read named a full_name column the repositories table does not carry — the scoped re-run of the claims leg (GR #3028) raised on it after the take's notice had already matched under the new field matching. The read now joins on the table's owner and name parts, splitting the run's full repo form at the join. The defect stood hidden behind the leg's earlier needle failure: the leg had never reached its holder read in a live run until the field-matching cure landed.
