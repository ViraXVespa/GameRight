bump: patch
ship: yes
kind: fixed

The live suite's second run (GR #3028) refused at its own started emission: the run worker's id derived the seat's course, and the emission's pool take refused because the tree no longer stood on the seat's branch — the run's record had been made to depend on a seat's occupation of the tree it runs from. The run is watched work, not a dispatch: its own started and finished emissions now stand readonly, the form that derives no course and takes no tree, so the run's record stands on the page for exactly the run's duration whatever branch the tree stands on. The specimen pairs already stood in this form; the run's own record now matches them.
