# No comments

This is the one statement of the rule, for every language. Source code, scripts, Makefiles,
Dockerfiles, YAML, TOML, SQL, XML and properties files carry no comment. Documentation comments count:
`///`, `//!`, Javadoc, TSDoc, Python docstrings and any other string that stands alone as a statement.

A comment is a second description that nothing keeps in step. No compiler checks it and no test fails
when it goes stale. `Seats` was documented as rejecting zero while its assertion accepted zero, and the
comment read more authoritatively than the code.

## Only what a tool reads stays

| Kept | For example |
|---|---|
| a shebang | `#!/usr/bin/env bash` |
| a shellcheck directive | `# shellcheck source=bin/lib.sh` |
| a lint exception with its reason | `// eslint-disable-next-line no-console -- the command prints` |
| a Makefile target's help | `test: ## Run every test` |
| the `syntax` line that opens a Dockerfile | `# syntax=docker/dockerfile:1` |
| a Python script's `# /// script` block | `# dependencies = ["pyyaml"]` between `# /// script` and `# ///` |

The list is fixed, and the last two are kept only where their tool reads them. `# syntax=` comes before the first
instruction, blank line and ordinary comment, with nothing after its value. The script block is closed, there is
one, and it holds TOML with no other top-level names than `requires-python`, `dependencies` and `tool`. A comment
inside the block is refused.

`// SAFETY:` is not on it: the reason goes in the name of the function that holds the
`unsafe` block, or an ADR. A lint exception without a reason is refused, `shellcheck disable` included. In Rust
the exception is an attribute: `#[expect(lint, reason = "...")]`.

## Where a reason goes

- **A name.** `isAskable(title)` needs no note on what the condition is for.
- **A test.** `shouldNotBuildIfSeatsIsNull` states a rule and fails when it stops holding.
- **Text the tool prints.** A rule's `.because(...)`, an assertion's `.as(...)`, an error message.
- **An ADR**, for a decision someone could reverse without knowing why.
- **The ticket's *Notes***, for the rest. A limit you chose goes there or in an ADR's *Consequences*: what it
  cannot do, then what would make it worth closing. `/project-retro debt` collects those.

Names rot too. A fixture called `invalidCourse` that returns a valid course sends every reader looking for
the invalidity.

A `TODO` or a `FIXME` is work: do it, or open a ticket.

## Clearing a file

A file you change ends up with no comment at all, old ones included. Before you delete one, ask whether its
reason is written anywhere else. If not, move it first.

Some comments are text a program reads. Python's `__doc__` can be a script's `--help`, and with clap a `///`
is. Move that text to an argument or an attribute, and compare the output before and after.

`@ApiResponse`, `@Schema` and the like are code. They ship to another codebase, so check their codes
against the handler that produces them.

## What holds it

- This plugin's hook refuses an Edit or Write that adds a comment. It lets an edit through beside old ones,
  and asks you to clear the file. An empty `.claude/allow-comments` turns the hook off in a project.
- `${CLAUDE_PLUGIN_ROOT}/scripts/check-comments.py` fails when a file changed since the merge base with
  `main` holds a comment. `--files <file>...` lists the comments of any file. A project keeps a copy in
  `scripts/` and runs it in `make ci`, as CI has no plugin installed; its checkout needs the full history.
- Neither sees a comment inside a heredoc, a YAML block scalar or a `<script>` element. The rule holds
  there too. The hook does not see what a shell command writes; the check does.
- Files marked `linguist-generated` in `.gitattributes` are left out of the check, not of
  the hook: change what generates them.
