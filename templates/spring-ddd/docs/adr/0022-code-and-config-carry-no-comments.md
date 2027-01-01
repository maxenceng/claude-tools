# 22. Code and config carry no comments

Date: 2027-01-01

## Status

Accepted. Replaces [7. Architecture rule holders are the one exemption from the no-comment rule](0007-architecture-rule-holders-are-the-one-exemption-from-the-no-comment-rule.md).

## Context

ADR 0007 kept comments out of tests and exempted the files that hold architecture rules. Everywhere else
a comment was allowed, up to two lines. A comment is a second description that nothing keeps in step: no
compiler checks it and no test fails when it goes stale, in `src/main` as much as in `src/test`.

ADR 0007 exempted the rule holders because an `ArchRule` field has no name that could say why. It has
`.because(...)`, which also prints the reason when the rule fails.

## Decision

Source code, scripts, Makefiles, Dockerfiles, YAML, TOML, SQL, XML and properties files carry no comment.
Documentation comments, Python docstrings and strings that stand alone as a statement are comments. There is
no exemption for a folder or a kind of file.

Only what a tool reads stays, from one list: a shebang, a `shellcheck` directive, a lint exception with its
reason, the `## ` help of a Makefile target, the `# syntax=` line that opens a Dockerfile, and a Python script's
`# /// script` block. A lint exception without a reason fails.

A reason goes in a name, a test, a rule's `.because(...)`, an assertion's `.as(...)`, an ADR or the ticket.
A limit chosen on purpose is written in the ticket's *Notes* or an ADR's *Consequences*.

`scripts/check-comments.py` (`make comment-check`, part of `make ci`) fails when a file changed since the
merge base with `main` holds a comment. It reads tokens, so `//` in a URL or `#` in a string is not one. It
checks whole files, so a file is clear of comments once it is touched. It leaves out what `.gitattributes`
marks `linguist-generated`. Without a merge base it fails, which is why CI fetches the full history.

The script is a copy of the one in the `ddd-workflow` plugin, whose hook refuses an edit that adds a comment.
An empty `.claude/allow-comments` turns the hook off in this project, and leaves the check on.

It also replaces the `no-jsx-comments` lint rule of ADR 0011. What is left of that rule,
`no-empty-jsx-expression`, fails on the `{}` a deleted comment leaves behind.

## Consequences

Files nobody has touched keep their comments until somebody does.

The copy can fall behind the plugin's. Nothing in a generated project compares the two.

A comment inside a heredoc, a YAML block scalar or a `<script>` element is text to the check, and is not
reported.

A directive that is not on the list, such as `/// <reference>` in TypeScript or a `--changeset` line of a
Liquibase SQL file, is refused. Use what the tool offers instead: `compilerOptions.types`, or a YAML changelog.

An empty diff passes, so a push straight to `main` checks nothing. A pull request does.

## Reasons that stood only in comments

- **`Makefile`**: it is the one set of commands for people, hooks, CI and agents. `verify` runs what CI runs, in
  that order; a step added to one alone makes "it passed locally" meaningless. A `JAVA_HOME` that is already
  right is kept, since CI sets one. A JRE is skipped, because it looks fine until something compiles.
- **CI**: a workflow is read-only by default, and a job that publishes widens its own permissions. `make ci` holds
  the list of checks, so a new one needs no second edit. `make no-skipped-tests` is there because a
  Testcontainers test skips, not fails, without Docker. `make openapi-check` is there because the frontend would
  otherwise typecheck against an API that no longer exists.
- **`TestConventionsTest`**: it knows a Spring test by its annotation's name, not by importing the slices, so the rule
  needs no test dependency a project has not added.
- **`eslint.config.js`**: Vercel's style guide is archived and needs `.eslintrc`, so its rules are rebuilt on
  maintained plugins. Every rule is an `error`, since nobody follows a warning. The design system may use unions,
  for its token axes (`tone`, `gap`). `main.tsx` may import stylesheets, as it loads the global ones. Tests may hold
  literal copy, inline patterns and `!`: the copy is not the product's, a pattern is the assertion itself, and
  an absent node fails loudly. Tests of lint rules hold source code in strings, template literals included.
