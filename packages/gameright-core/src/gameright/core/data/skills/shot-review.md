# Shot capture and isolated review
Skill: shot-review
Version: 1
Applies when: a session needs a screenshot as visual proof, or a text assessment of shot images
Summary: Capture shots with the repository shot commands and review images in isolation, returning text; never invent a verdict.
Routes: local, cloud

Capture: use `gameright shot` capture commands from the repository root. Read the result with `gameright look summary shots`, index first. Do not force a headless display for a picture that needs a renderer. For pictures the owner should see, use the shot show command; it does not give the working session visual context.

Review: use isolated review when a text assessment is enough: `gameright shot review PNG... --question "..."`. The runner stages images and helpers outside the repository and returns a text report with a verdict. Review only the unit being changed. Open small shots first and zoom into full-size originals only when needed.

- Text questions use local OCR first; vision only when OCR is weak, fails, is unavailable, or meaning is needed. An OCR attempt is not a visual pass.
- `RESULT FAIL` means no valid review happened: report the reason and do not invent a verdict. Never write a placeholder review.
- A passing gate is reported as "gates pass", never "proved". Visual acceptance stays unverified until the owner confirms.
- If the tool is awkward, fix the tool; do not work around it. When the picture needs a state the tool cannot set, extend the tool as part of the task. A Bot asks the owner before creating a new tool.
- Necessary direct references use the explicit grant described in the reference-access skill. Neither path is a generation exception.
