# claude-tools

[![CI](https://github.com/maxenceng/claude-tools/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/maxenceng/claude-tools/actions/workflows/ci.yml)
[![ddd-workflow](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmaxenceng%2Fclaude-tools%2Fmain%2Fplugins%2Fddd-workflow%2F.claude-plugin%2Fplugin.json&query=%24.version&prefix=v&label=ddd-workflow&color=D97757)](plugins/ddd-workflow)
[![ideation](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmaxenceng%2Fclaude-tools%2Fmain%2Fplugins%2Fideation%2F.claude-plugin%2Fplugin.json&query=%24.version&prefix=v&label=ideation&color=D97757)](plugins/ideation)
[![memory-sync](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmaxenceng%2Fclaude-tools%2Fmain%2Fplugins%2Fmemory-sync%2F.claude-plugin%2Fplugin.json&query=%24.version&prefix=v&label=memory-sync&color=D97757)](plugins/memory-sync)
[![License: MIT](https://img.shields.io/github/license/maxenceng/claude-tools)](LICENSE)

Claude Code plugins that take a ticket from an idea to a reviewed pull request, and a Spring Boot and
React template built for them. Projects install the plugins by reference: copied `.claude/` folders
drift apart within a couple of projects, and this does not.

| Plugin | What it is for |
|---|---|
| [`ddd-workflow`](#what-ddd-workflow-provides) | the ticket loop, and conventions for domain-driven backends (Java with Spring, Rust) and React frontends |
| [`ideation`](#ideation-plugin) | `/diverge`: new ideas on a topic, checked against prior art, as a mind map you can resume |
| [`memory-sync`](#memory-plugin) | search Claude Code's memory by meaning, across every project |

## Quick start

In Claude Code:

```bash
# once per machine
/plugin marketplace add maxenceng/claude-tools

# once per project
/plugin install ddd-workflow@maxence-tools
```

The ticket loop needs a project [started from the template](HOWTO.md#3-start-a-new-project), or one
that has a `make verify`, a `docs/context-map.md`, and the template's
[`.github/ISSUE_TEMPLATE/ticket.md`](templates/spring-ddd/.github/ISSUE_TEMPLATE/ticket.md). Tickets are
GitHub issues, so `gh auth status` must pass there. Then:

```bash
/ticket new Members can cancel a booking   # write the idea down
/ticket refine 14                          # questions, model, acceptance criteria
/ticket run 14                             # build it, review it, open the pull request
/ticket respond 14                         # answer your comments on it
/ticket done 14                            # after you merge
```

You refine, review and merge. Before the pull request opens, `make verify` passes, the change
is tried as a user would use it, and separate reviewers read it against the domain model and against the
ticket's criteria.

**[HOWTO.md](HOWTO.md)** is the working guide: starting a project, the ticket loop, where
your judgement is needed, recipes, and what to do when something breaks. This
file covers what the toolkit is; that one covers how to use it.

## Two layers

`plugins/` is the **advice** layer: agents, skills and commands, installed by reference.

`templates/spring-ddd/` is the **scaffolding** layer the advice assumes. The plugin's
files reference `make test`, `make arch`, `ArchitectureTest`, `docs/glossary.md` and the
error kernel. None of those exist in a bare `spring init`, so installing the plugin into
an unscaffolded project gives confident answers about commands that are not there.

Start new projects from the template, then install the plugin. They live in one repo so
they cannot drift apart.

## What `ddd-workflow` provides

### Agents

| Agent | Purpose | Model |
|---|---|---|
| `codebase-explorer` | Reads widely, reports briefly. Keeps exploration out of the main context. | haiku |
| `backend-ddd` | Backend features inside a bounded context. | sonnet |
| `frontend` | React/TypeScript against the generated API client. | sonnet |
| `devops` | CI, containers, build tooling. | sonnet |
| `architecture-reviewer` | Reviews modelling — boundaries, invariants, vocabulary — and the `ddd-*` conventions. | opus |
| `criteria-reviewer` | Judges each acceptance criterion from the ticket and the diff alone. | sonnet |

There is deliberately **no general code reviewer** here. The `code-review` and
`pr-review-toolkit` plugins already provide several, and a fourth would add confusion
rather than coverage. The two reviewers here cover what those cannot: whether the change
fits the domain model and this plugin's conventions, and whether it does what its ticket asked.

### Skills

- `ddd-backend` — conventions for aggregates, ports, adapters, error handling, the
  OpenAPI contract and tests. Loaded when writing backend code, not on every
  request.
- `ddd-backend-rust` — the same conventions for Rust: contexts as modules, ports as traits,
  one error enum per context, adapters that run programs or touch files, and a source-reading
  architecture test. `backend-ddd` picks it for any Cargo project. What is specific to Laravel
  Rust (0.x beta) with Inertia pages is in one reference, read only when `Cargo.toml` depends on
  `laravel-rust`. There is no Rust template yet.
- `ddd-frontend` — the frontend's counterpart: a context's folder, its query hooks and
  keys, how a ProblemDetail becomes a UI state, and MSW tests per state, with screens built
  from an in-house design system, copy through i18n, and ESLint enforcing both. The template's
  `frontend/src/training/` is the worked example it describes, and `architecture.test.ts`
  enforces the import rules. It uses Vercel's `vercel-react-best-practices` and
  `vercel-composition-patterns` skills when they are installed.
- `domain-modeling` — challenges a context's vocabulary while you design, and writes terms to
  `docs/glossary.md` and decisions to `docs/adr/` as they settle.
- `codebase-design` — rules for the shape of a module behind a port. The deep-module
  vocabulary itself is `mattpocock-skills:codebase-design`.
- `project-retro` — turns repeated work, repeated corrections, and duplicated code into
  build checks, Make targets, hooks or skills. `/project-retro dup` only scans for copy-paste.
  `/project-retro debt` collects the limits this project chose to live with, from ADR
  *Consequences* and ticket *Notes*, into one ledger.

### No comments in code

Code and config files carry no comments. A hook refuses an edit that adds one, and says where the
reason goes instead: a name, a test, an ADR or the ticket. Lines a tool reads stay, such as a shebang or a
lint exception with its reason. The hook is on in every project where the plugin is active; an empty
`.claude/allow-comments` file turns it off in one. Projects made from the template also run
`scripts/check-comments.py`, which fails when a changed file holds a comment.

### Commands

- `/ticket` — work a ticket end to end: capture, refine, start, design,
  review, respond to feedback, close. `design` is the frontend loop between `start` and
  `review`: screenshot, impeccable critique, a named move you pick, repeat until you call
  it done. Capture and analysis are separate verbs on purpose: `new` writes a
  `draft` per line and asks almost nothing, `refine` is where the questions, the modelling
  and the acceptance criteria happen and the ticket becomes `todo`. That split is what
  lets a whole backlog be written in one sitting without deciding six designs at once.
  A ticket is a GitHub issue named by its number, with labels for status, context and type;
  every step reaches GitHub through the plugin's one `scripts/ticket-tracker`, and the merged
  PR's `Closes #n` closes it. Each step names the agent or skill that owns it, so the reviewers are
  dispatched rather than suggested. `review` also uses what was built: it runs the commands of
  `docs/user-actions.md` that the change touches and puts their output in the pull request.
  `respond` turns a correction into a lint or a test where one can catch it. `run` takes a refined ticket through `start` and `review`
  in a fresh context each, relays their questions to you, and stops at the open PR.
- `/ea` — one session you hand anything to. It says what is waiting on you, picks the `/ticket` step
  for what you said, runs it with a subagent doing the work, and when a step fails it shows the
  error, finds the cause and offers a fix. A fault in this plugin becomes an issue here once you
  approve its text. It builds one ticket at a time, starts nothing unasked and never merges. Adapted from
  `ea` in [mattpocock/skills](https://github.com/mattpocock/skills) (MIT).
- `/wayfinder` — for an effort too big or too vague for one ticket: chart it as a map of
  decision tickets on GitHub Issues, then resolve them one at a time. Needs the
  `mattpocock-skills` plugin.
- `/trace-endpoint` — trace one endpoint from controller to adapter and write its sequence
  diagram to `docs/endpoints/`: Mermaid in Markdown for GitHub, and an
  interactive archify HTML beside it. `/ticket done` runs it on every endpoint the ticket
  touched, so the atlas grows with the work; `/onboard` reports diagrams whose code has
  moved since.
- `/onboard` — understand a project and refresh its architecture docs.

### Template and archetype

`templates/spring-ddd/` — Spring Boot 4 / Java 25 with hexagonal layering and a typed
React frontend, containing one minimal worked-example context (`training`, ADR 0008 in the
template) and no other business logic. This is the readable, buildable source:
`make verify` — the whole pipeline — passes on it directly. Keep it that way, because
scaffolding that fails on first run gets deleted rather than fixed.

It is an example to start an application from, not a production-ready base: it ships no
authentication, database migrations, observability or dependency updates. Add what your
application needs before you deploy it.

`templates/spring-ddd-archetype/` — a Maven archetype **generated from** that template by
`scripts/build-archetype.sh`. It is what you actually start projects from, because it
sets the package, coordinates and application name for you rather than leaving a rename
to be done by hand and half-finished.

After cloning this repository, run `./scripts/build-archetype.sh` once: the archetype is not
committed, so that a second hand-editable copy cannot exist. CI builds the template and, separately,
a project generated from the archetype, because the archetype can stop copying a file without the
template ever noticing.

Edit the template, re-run the script, `mvn install`. Never edit the archetype directly —
it is build output, and one source of truth is the whole point.

`scripts/new-ddd-project.sh com.acme billing` wraps the generate command. Symlink it onto
your PATH and it works from any directory, since the archetype resolves from `~/.m2`.

## Ideation plugin

```bash
/plugin install ideation@maxence-tools
```

`/diverge <topic>` charts new ideas as a resumable mind map in `ideas/<slug>/`. First it
researches the landscape. Then parallel explorers, each pushed off the model's obvious
answers by a random lens drawn with `shuf`, keep only low-probability ideas. Last, a
fact-checker under normal conditions checks assumptions and prior art. Open questions go
to background researchers, as wayfinder does with its research tickets.
`/diverge ideas/<slug> <node>` grows any idea in a later session.

[`plugins/ideation/README.md`](plugins/ideation/README.md) has the full guide, plus the
evidence and formal arguments for each lever, what is not proven, and how to measure it.

## Memory plugin

```bash
/plugin install memory-sync@maxence-tools
```

`memory-sync` mirrors Claude Code's memory files into a self-hosted Qdrant collection, so
`/memory search <query>` finds a memory by meaning across every project. The files stay the
source of truth. `/memory sync-docs <project-path>` does the same for one project's glossary,
ADRs and tickets, in a collection of its own. All of it needs `QDRANT_URL`, `QDRANT_API_KEY`
and `EMBEDDINGS_URL` in the environment.

Its hooks sync at the end of a session and remind Claude to save what is worth keeping: after
a command reads PR feedback, `/ticket respond` included, and across a compaction, where the
summary lists what is unsaved and Claude saves it when the session resumes. The reminders
need no Qdrant.

## Design rules for anything added here

**Push each rule to the cheapest layer that can enforce it.** A rule an ArchUnit test
can check should be a test, not a sentence in an agent prompt. Tests fail; prose is
advisory and is re-read on every request whether relevant or not.

**A new rule has to earn its place.** It becomes a lint or a test. Only when no check
can catch the mistake is it written down, and then it replaces an existing rule or the mistake was
seen at least twice. Anything else stays in the memory of the project
that found it until it recurs. `/ticket done` applies this at every close.

**Keep agent descriptions short.** Every description sits in the system prompt on every
request across every project. The body can be long — it loads only on invocation.

**Prefer skills to CLAUDE.md.** CLAUDE.md is always resident. A skill costs nothing
until it is needed.

**Do not duplicate an installed plugin.** Check what `code-review`, `pr-review-toolkit`
and `superpowers` already provide before adding something here.

**Depending on one is fine; depending silently is not.** A step that names an absent plugin does
nothing, and nothing reports it at runtime. Qualify an outside reference with its plugin:
`verify-plugin.sh` accepts a `plugin:` prefix as a declared dependency and lists it, and rejects a
bare name this plugin does not define, because unqualified there is no way to tell deliberate reuse
from a typo.

**Adapt a few lines rather than load a whole skill.** Where a step already says most of what an
outside skill would, write the missing lines into the step. `/ticket` used to invoke four
`superpowers` skills; each mostly repeated its step, sometimes contradicted it, and loaded its whole
body into every run to contribute a handful of rules.

## Companion tools

| Tool | Used by | Install |
|---|---|---|
| `code-review` or `pr-review-toolkit` | the general code review of `/ticket review` | `/code-review` comes with Claude Code; `claude plugins install pr-review-toolkit` |
| `mattpocock-skills` | `/wayfinder` | `claude plugins install mattpocock-skills` |
| [Impeccable](https://github.com/pbakaus/impeccable) | `/ticket design` and frontend reviews | `/plugin marketplace add pbakaus/impeccable`, then `/plugin install impeccable@impeccable` |
| [Archify](https://github.com/tt-a1i/archify) | `/trace-endpoint` | `npx skills add tt-a1i/archify -g`, then `plugins/ddd-workflow/scripts/archify-chrome.sh` for the Chrome its browser check needs (no sudo) |
| Vercel's React skills (optional) | `ddd-frontend` | `npx skills add vercel-labs/agent-skills@vercel-react-best-practices -g`, and the same with `vercel-composition-patterns` |

Skills that are not plugins are named in an allow-list in `verify-plugin.sh`.

## Credits

Parts of the steps are adapted from other projects, all MIT:

- [mattpocock/skills](https://github.com/mattpocock/skills): `/ea` from `ea`, `/wayfinder` from
  `wayfinder`, `refine`'s question rounds from `grilling`, `start`'s one-test-at-a-time loop and the
  tautological-assertion rule from `tdd`, the PR body's *Merge danger* from `pr`, `review`'s separate
  criteria and conventions readers from `code-review`, and `start`'s failing command first from
  `diagnosing-bugs`.
- [taste-skill](https://github.com/Leonxlnx/taste-skill): the app-screen rules in `ddd-frontend`, which
  are what the four states look like, `references/data-display.md`, and `refine`'s question, finding and job
  lines.
- [hallmark](https://github.com/Nutlope/hallmark): view state in the URL, and a sidebar earned by more
  than about seven destinations.

## License

[MIT](LICENSE)
