## The prior art of the 2026-12-17 novelty audits

- **The prior art of the 2026-12-17 novelty audits** — on
  2026-12-17 the house ran two novelty audits over this
  product's mechanisms, checking each against the closest
  existing work it could find, and then mined those same
  projects for gaps the comparison exposed. Every project
  below was pulled from — studied, compared, or deduced
  from — and is thanked for publishing work sharp enough to
  measure against. Links are the sources the audits
  themselves cited.
  - **Ruler** — [github.com/intellectronica/ruler](https://github.com/intellectronica/ruler).
    Thanked for the one-source distribution of agent
    instructions to every agent's native files: the form
    setup-as-rendering was measured against.
  - **rulesync** — [dyvertex.com](https://dyvertex.com/blog/one-source-of-truth-for-claude-codex-and-copilot).
    Thanked for write-once generation of every per-tool file,
    with a drift gate on top.
  - **creed** — [github.com/TechGodHQ/creed](https://github.com/TechGodHQ/creed).
    Thanked for a canonical instruction source emitting the
    Claude, Codex, Cursor, Copilot, Gemini, and OpenCode
    layouts, with sync and check.
  - **Cursor rules** — [cursor.com/docs/rules](https://cursor.com/docs/rules#project-rules).
    Thanked for read-when routing by description, file
    pattern, and manual mention: the standard the design-doc
    routing was checked against.
  - **Agent Skills** — [agentskills.io](https://agentskills.io).
    Thanked for the open skill format and its progressive
    disclosure, which the bundled skills follow and the
    benchmarking measures.
  - **SkillsBench** — [arxiv.org/abs/2602.12670](https://arxiv.org/abs/2602.12670).
    Thanked for the first published benchmark treating Skills
    as first-class artifacts: "benchmark the skill file" is
    theirs, ceded in the audit — and for the comparison that
    exposed the external-corpus gap (issue #1001).
  - **Beads** — [github.com/gastownhall/beads](https://github.com/gastownhall/beads).
    Thanked for the agent issue tracker whose dependency
    graph neighbours the checkable records on GitHub issues —
    and for making the opposite storage choice in the open,
    so this one's could be taken knowingly.
  - **Symphony** — [github.com/openai/symphony](https://github.com/openai/symphony).
    Thanked for the issue tracker as a control plane that
    dispatches agents: the acting counterpart this product's
    notify-only signaling posture defines itself against.
  - **projen** — [github.com/projen/projen](https://github.com/projen/projen).
    Thanked for project synthesis with an anti-tamper check:
    the form the adoption and CI-generation machinery was
    measured against.
  - **Copier** — thanked for template projects whose recorded
    answers and three-way-merge updates keep generated
    projects current; the comparison is what proved this
    product's re-render-with-declared-deviations a different
    answer rather than a gap.
  - **mcp-plugin-gateway** — [glama.ai](https://glama.ai/mcp/servers/DominikOcsofszki/mcp-plugin-gateway).
    Thanked for entry-point federation generating an
    aggregate MCP server and a CLI from the same schemas:
    the closest prior art to the define-once registry, and
    the project the external-MCP aggregation gap was deduced
    from (issue #998).
  - **FastMCP and fastmcp-extensions** — [pypi.org/project/fastmcp-extensions](https://pypi.org/project/fastmcp-extensions/0.19.0/).
    Thanked for one codebase wearing two generated front-ends
    — the other half of the substrate's ≈known verdict.
  - **RTK and context-mode** — [blog.whoait.com](https://blog.whoait.com/en/blog/claude-code-token-saving-tools/).
    Thanked for output filtering and spill-to-store for agent
    CLIs: the neighbours the verdict-preserving spill was
    distinguished from.
  - **Aider's repo map** — [agentpatterns.ai](https://www.agentpatterns.ai/context-engineering/repository-map-pattern/).
    Thanked for the tree-sitter symbol graph ranked under a
    token budget, needing no declarations: the
    derived-from-code counterpart to the declared routes, and
    half the deduction behind the semantic-lookup gap
    (issue #1000).
  - **Serena** — [unfamiliarcode.com](https://unfamiliarcode.com/guides/serena-mcp).
    Thanked for LSP-backed symbol operations over MCP: the
    other half of the same deduction.
  - **Repomix, Gitingest, and code2prompt** — [codetycoon.dev](https://codetycoon.dev/blog/repomix-vs-gitingest-vs-code2prompt).
    Thanked for whole-repo packing with token counts, the
    generic form of the context packet.
  - **PHPStan and Psalm baselines** — [zeroexp.dev](https://zeroexp.dev/library/phpstan-vs-psalm).
    Thanked for the baseline-and-ratchet pattern the prove
    machinery descends from and re-derives at landing.
  - **Test Impact Analysis** — Nx affected, Turborepo, Bazel,
    Jest `--changedSince`, and Meta's Predictive Test
    Selection ([playerzero.ai](https://playerzero.ai/resources/test-impact-analysis-run-only-what-changed)).
    Thanked for affected-test selection, the known form of
    prove's reached set.
  - **trufflehog and gitleaks** — thanked for
    credential-pattern scanning, trufflehog's including
    GitHub issue and PR comments: the same surfaces the sweep
    covers with literal patterns, and the deduction behind
    the credential-shaped class question (issue #999).
  - **BFG and git filter-repo** — [butlermindhub.com](https://butlermindhub.com/blogs/remove-secret-from-git-history).
    Thanked for text replacement across git history, the
    known form of the sweep's history mode.
  - **woke, alex, and Vale** — [Microsoft's inclusive-linting recipes](https://microsoft.github.io/code-with-engineering-playbook/CI-CD/recipes/inclusive-linting/).
    Thanked for banned-term linting with shipped rule sets:
    the sweep's prose half, in its older form.
  - **Godot-MCP** — [github.com/yanhuifair/Godot-MCP](https://github.com/yanhuifair/Godot-MCP).
    Thanked for hundreds of tools against a live Godot editor
    and running game: the scale the shot toolbelt was measured
    against.
  - **gdtoolkit** — [github.com/Scony/godot-gdscript-toolkit](https://github.com/Scony/godot-gdscript-toolkit).
    Thanked for gdlint, gdformat, gdparse, and gdradon — and
    for the comparison that named the formatter and style
    linter godot_qa doesn't carry (issue #1005).
  - **GUT and gdUnit4** — thanked for the established Godot
    test frameworks and their headless CI runners: the
    deduction behind the test-suite-runner gap (issue #1002).
  - **Playwright screenshots and BackstopJS** — [argos-ci.com](https://argos-ci.com/blog/self-hosted-visual-regression-testing).
    Thanked for visual regression testing, the known form of
    the shot diffing checks.
  - **ffmpeg's chromakey filters** — thanked for the keying
    underneath the img toolset's own keyer.
  - **sfxr, jsfxr, and ZzFX** — [doctorallen.github.io](https://doctorallen.github.io/tycho/docs/study/sound.html).
    Thanked for placeholder sound-effect generation from
    parameters, a form older than most of the tools thanked
    on this page.
  - **itch's butler** — [hexagonnico.codeberg.page](https://hexagonnico.codeberg.page/blog/export-and-publish/).
    Thanked for the export-and-push route the ship toolset
    rides on.
  - **Easy Ship** — [glama.ai](https://glama.ai/mcp/servers/Saladin2020/easyship).
    Thanked for doctor/plan/build/upload for Godot: its
    doctor is the counterpart `ship check` was verified
    against.
  - **Claude Code plugins** — thanked for skills, commands,
    agents, hooks, and MCP config bundled as one installable
    unit: the form the pack-members gap was deduced from
    (issue #1003).
