## If the source is lost

The renders are generated *from* the source, but they are not
useless without it. What survives in `ROADMAP.md` and the
README block:

- every item's id, title, and `want` text, grouped by group;
- which items are done (the Completed section) and which are
  open (What remains), and each pen item;
- stretch items (their own section, or folded into the counts
  in the stretch phase), and the group titles and states;
- linked issue numbers, shown as `#123` beside items.

What does **not** survive: statuses finer than done/open
(in-progress vs planned vs pending-verification), `needs:` and
subgroup keys, stretch marks on groups whose items are all
done, the mode line itself (though pillar-mode renders say
"pillar" throughout), and the start/deadline dates (the pace
snapshot shows the read as of its date, not the inputs).

To recreate: write a fresh `design/roadmap.yaml` in the
documented block style — mode first, groups, then items with
the fields the renders preserved — restore each item's
`issue:` from the numbers the renders carried (the state then
derives again on its own), set the remaining statuses as best
the renders support, then `render` and `check`. The recreated
source will not reproduce the old renders byte-for-byte where
detail was lost; that gap is the honest cost, and `check`
passing on the new source is the bar.
