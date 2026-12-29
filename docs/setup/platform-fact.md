## The platform fact: the platform the tree serves

Beside the scenario and the engine, a tree carries its
platform as a declared fact. The starter detects the
platform it runs on (`windows`, `linux` or `macos`;
any other platform is recorded in the platform's own
words) and records it in `SETUP_NOTES.md` as data — a
machine-kept block between the `gameright-platform`
markers, in the scenario block's form: written at
lay-down, and recorded by a scenario-naming run on an
existing tree that carries none. A standing block is
the tree's declared fact, changed by editing it; a
tree with no block behaves exactly as it did before
the record existed, every reader taking the platform
as unstated.

What reads the fact is everything that constructs
something platform-shaped:

- **Program names.** The console script a surface
  resolves beside the running interpreter is named by
  the platform — `gameright.exe` on Windows.
- **Command lines.** A declared command (a prove
  case's `run:`, an MCP server command, a mechanism's
  substrate command, a reviewer command) is split by
  the platform's grammar: POSIX quoting off Windows,
  the Windows argv grammar on it, where a backslash is
  a path character rather than an escape. A case
  declaration whose quoting does not close is refused
  at declaration, naming the grammar it was judged by.
- **Generated CI.** The workflows' runner follows the
  recorded platform: `windows` generates
  `windows-latest` with the jobs' `run:` steps
  stated in bash (the shell the generated scripts
  are written in); `macos` generates `macos-latest`
  with the runner's default shell, bash, and its venv
  programs under `bin`; `linux`, and a tree recording
  nothing, generate the `ubuntu-latest` form they
  always generated. The provisioning follows: on
  Windows the Godot fetch names the win64 archive, and
  the package install becomes a verification that the
  declared programs stand on the runner. On macOS the
  Godot fetch names the `macos.universal` archive,
  checks it with `shasum -a 512` and keeps the
  `Godot.app` bundle whole, and the declared programs
  are installed with Homebrew. A dep that declares its
  platforms is provisioned only where it applies. A tree
  recording any other platform is refused at
  generation, in plain words — no runner form is
  stated for it yet — and a starter run that would
  generate CI refuses it before writing any files.
- **Line endings.** The files the setup writes carry
  `\n` endings on every platform; the write form names
  them rather than leaving them to the platform's text
  mode.
