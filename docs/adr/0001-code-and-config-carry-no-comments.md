# 1. Code and config carry no comments

Date: 2027-01-01

## Status

Accepted.

## Context

The written rule allowed two lines explaining a decision, and none in Java tests. In practice files filled
with comments, and the template's two checks covered only test sources and the length of config comments.

## Decision

No comment in any code or config file, in any project. The rule and the fixed list of lines that stay are in
`plugins/ddd-workflow/skills/ddd-backend/references/comments.md`, and nowhere else in the plugin.

It is enforced twice, by one script, `plugins/ddd-workflow/scripts/check-comments.py`:

- a `PreToolUse` hook on Edit and Write refuses an edit that adds a comment. It compares the whole file before
  and after, so old comments do not block an edit. It is on wherever the plugin is, unless the project
  holds `.claude/allow-comments`. A plugin option would be stored per user, so it could not say that;
- a check fails when a file changed since the merge base with `main` holds a comment.

The script reads tokens. A text search over emukeep gave 189 wrong hits, all in strings. For Python it uses
the interpreter's own tokenizer. Every other language has a small scanner, as a parser would be a dependency.

Python docstrings are comments, as Javadoc and TSDoc are, and so is any string that is a statement by itself.
Left out, they would be where comments go next.

`# syntax=` at the top of a Dockerfile and a Python script's `# /// script` block are on the list, because their
tools have no other place to read them from. Each is accepted only in the form its tool reads, so neither can
carry an ordinary comment. A lint exception needs a reason in every language, `shellcheck disable` included.

The template holds a copy, because CI has no plugin installed. A test compares the two.

## Consequences

Files nobody has touched keep their comments.

- A copy in another project can fall behind the plugin's, and nothing says so. Worth closing once a fix to the
  script has to reach several projects.
- A comment inside a heredoc, a YAML block scalar or a `<script>` element is not reported. Worth closing if
  comments start to move there.
- The hook does not see what a shell command writes. The check does, later.
- The hook judges a file marked `linguist-generated`, and the check leaves it out.
- The hook lets through a Python file it cannot parse, and the check fails on one.
- A file with a `# /// script` block can only be checked by Python 3.11 or later, which reads TOML. An older one fails
  the check, and the hook lets the file through.
- In YAML, an unquoted value that wraps onto a line starting with an unclosed quote is misread, and a later `#` in
  a string can be reported. Quote the value.
- A directive that is not on the list is refused even when a tool reads it: `/// <reference>` in TypeScript,
  `# escape=` in a Dockerfile, `--changeset` in Liquibase SQL. Worth adding one to the list when a
  project needs it and has no other way to say it.
- An empty diff passes, so a push to `main` checks nothing. The pull request did.
