# GDScript law — the generalized articles

Status: protocol
Read when: editing or emitting GDScript

The Godot toolset's carried articles (issue #1361): the
generalized substance of the demo's GDScript law, carried so
a consumer project adopts them by declaration — the starter
lays them down as the project's `protocol/language-gdscript.md`
when the toolset stands installed. Tabs, types, and warnings
live only here. Do not copy these rules back into an agents
file. What is a project's own — its warning configuration,
its placement instantiations — stands apart from the
articles, in the section that closes this document, and is
never graded against them.

## Indent

Live `.gd` uses tabs. A writer emitting GDScript into a
tabbed file must not emit four-space indentation against
it: a leading run of four spaces maps to one tab on write.
Only the line prefix. Mid-line spaces stay. `.py` / `.md` /
other suffixes are untouched.

## Types

New or rewritten lines only. Do not convert a file for style.

- `:=` is allowed only when the engine infers the type from
  a literal or a typed built-in constant/constructor: `0`,
  `1.5`, `true`, `false`, `"male"`, `Vector2.DOWN`,
  `Vector3.ZERO`, `Color.WHITE`, and the same class of
  built-ins.
- Otherwise write `var name: Type = ...`. Do not put a
  Dictionary, Array, `as` cast, `load()`, `preload()`
  assigned to `var`, `get_node()`, function result, or
  ternary on `:=`.
- A value read off another object is not inferable: untyped
  helper fields and helper return values carry no type for
  the engine to find. Write `var x: Type = host.field` /
  `var items: Array[Control] = host._focusables()`. Do not
  use `:=` there.
- Every `func` / `static func` has typed arguments and a
  `->` return type.
- Typed collections when the value is a collection:
  `Array[String]`, `Dictionary`, or
  `Dictionary[String, float]` when that is the truth. Not
  `var rows := []`.

## Warnings

Keep the engine's output log clean. New or rewritten lines
must not introduce these warnings.

- Unused parameter or local: prefix `_` (`_host`, `_v`,
  `_p`). Do not delete a parameter the caller still passes.
- Do not name locals or parameters `wrap`, `mini`, `name`,
  `size`, `seed`, `owner`, or `show`. Those shadow built-ins
  or `Node` / `Control` members. Use `shell`, `mini_map`,
  `doc_name`, `font_px`, `rng_seed`, `parent_ctrl`, `show_ui`.
- Integer division: write `int(a / float(b))` when the
  discarded remainder is intended. Do not leave bare
  `int / int`.
- Enum fields (`JoyAxis`, `JoyButton`, `Key`, `MouseButton`):
  assign with `as ThatEnum`, not a raw int.
- Narrowing float → int / `Vector2i`: wrap the float in
  `int(...)` at the write site.
- A private field read only through its host by sibling
  helper code is not unused: keep the var on the host. Do
  not delete the field on a warning's say-so; the reader
  stands behind the host.
- Do not use `@warning_ignore` to hide a real unused value
  or a live shadow.

## Placement

New script files and helpers go in the facade's cluster
folder — the folder the facade's stem names, beside the
facade — with trimmed unique names. A script stands with
the facade it serves, never in a flat pile at a tree's
root. Which stems a project carries and how its clusters
are laid out are the project's own instantiations of this
article, recorded in its own tree.

## What stands apart

A project's own warning configuration — which warnings its
`project.godot` silences, and the rationale it records for
each — and its placement instantiations are the project's
own calls, recorded in its own tree. They stand apart from
these articles and are never graded against them: the
articles govern the code's form; the project governs its
configuration. A consumer adopts the articles by declaring
them — the starter's language doc, laid down with the
articles as its body and the project's own configuration
recorded under its own head, apart.
