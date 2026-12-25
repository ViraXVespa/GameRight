# Reference image access
Skill: reference-access
Version: 1
Applies when: a task needs visual source references, or direct image reads are requested
Summary: Rule text for visual references: isolated review by default, direct reads only under an explicit task grant recorded by slice references.
Routes: local, cloud

Images default to isolated review (`gameright shot review`), which returns a text report, not the pixels. Shape, colour and proportion review does not need OCR. Text-reading questions use local OCR first.

If the agent must actually see references to do the task, use an explicit grant:

1. Start the named task normally. A missing or different session does not get access; do not manufacture one.
2. Select exact image files and state why a text-only review is insufficient. Allowed roots are the project's configured reference roots (default `assets/`, `design/refs/`, `_logs/references/`) and the task's own reference folders. No folders, globs, hidden paths, symlinks, traversal or outside files.
3. Opt in transparently: `gameright slice references grant --task ID --reason "..." --path <exact image>`, repeating `--path`, or `--manifest` from `gameright slice references export`. The command does not read images into the conversation.
4. Use the normal direct image-read tool on those files only. The grant binds the task and the file contents and expires after two hours. Changed contents or another task invalidate it.
5. Check with `gameright slice references status`; remove it with `gameright slice references revoke`.

Granted images are read-only. A grant is a project workflow exception, not permission to bypass host security, secret handling or generation policy. It does not allow shell image readers, arbitrary inline code, installs or new permissions. Do not disguise a command or change the working directory to get around the pre-tool hook.
