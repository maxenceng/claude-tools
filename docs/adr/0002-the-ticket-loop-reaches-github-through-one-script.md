# 2. The ticket loop reaches GitHub through one script

Date: 2027-01-01

## Status

Accepted. Written down when comments left the code; the script was already built this way.

## Context

Nine files each had their own idea of how to read a ticket.

## Decision

`/ticket`, `/ea`, `/wayfinder` and `/project-retro debt` reach GitHub through
`plugins/ddd-workflow/scripts/ticket-tracker` and no other way, so the rules for a readable ticket, the status
move in one edit and the refusal of a stale write exist once. `verify-plugin.sh` fails on a `gh issue` or
`gh api` line in a command or a step.

- It needs only Python's standard library and `gh`. It prints JSON.
- A refusal exits 1 with its reason. An unreachable GitHub exits 3, so `/project-retro debt` can tell "skipped"
  from "refused". Nothing is cached, and a verb that refuses writes nothing.
- You and the agent write from the same GitHub account, so only a hidden mark tells an answer from a comment.
- REST lists are read with `--paginate`; without it the API stops at 30 rows.
- It never pushes the default branch.
- `plugin-issue` is the only write outside the project: a fault in this plugin goes to this repository.
- Closing keywords stay at the end of a pull request's body, outside any section, whatever is rewritten.

## Consequences

- A list stops at 1000 issues or labels, and a larger repository loses the rest without a word. Page with
  `gh api` once a project nears it.
- A write checks that the issue has not changed, then writes: `gh issue edit` has no conditional write. An edit
  that lands between the two is lost. Close it if a second writer ever works in one repository.
