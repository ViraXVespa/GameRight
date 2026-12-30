bump: patch
ship: yes
kind: fixed

The design crossing no longer eats the render's own notice (issue #2750). A crossing run over a rendered tree — the standing form after the render lands — read each rendered fact file's generated notice as the file's comment head: the notice lifted as a statement row on 43 pieces and titled all 43 with itself. The liftable head is now the file's own prose, the leading comment with the generated notice removed; a rendered fact file keeps the title its first crossing read from the hand-written file, and the notice never lifts. The store specimen pins statements and titles across a re-cross of the rendered tree.
