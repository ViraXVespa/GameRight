bump: patch
ship: yes
kind: fixed

The rebuilt live signal page's first published captures (issue #3214's landing read) showed two defects at the Author's screen width, both cured here. The Board panel's table and the Agents panel's enrolment table widened the page past the phone's frame — the tables' headers stood nowrap and their cells unwrapped, so a panel standing open pushed the document sideways; the tables now lay out fixed with wrapping headers and cells, the filter selects are bounded to the frame, and a fit test pins the class (a panel standing open never widens the page). And the capture engine's flyout view framed whatever the scroll had left standing instead of the flyout: the shoot now brings the flyout into the frame's centre before taking its view.
