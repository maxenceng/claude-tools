# app

Spring Boot 4 / Java 25. DDD bounded contexts with hexagonal layering.

## What this is

<!-- REPLACE-ME: delete this comment and the four prompts below once written. This file is
     read on every request, so keep the result to about the length it already is — four
     short paragraphs. Anything longer belongs in docs/ and is read when relevant. -->

*What the system does*, in two sentences, in the language of the domain rather than of the
stack. Everything below this section is stack; none of it says what is being built.

*Who uses it*, and whose vocabulary wins when a plain word and a technical one both fit.
This settles naming arguments before they reach the glossary.

*What is deliberately out of scope.* The most valuable line here, and the only one nothing
else in the project records — an agent will keep building, and a written fence makes "that
is out of scope" a fact rather than an argument.

*What stage it is at*: greenfield, live, or migrating. The same request deserves a
different answer before and after there are users.

## Commands

Use `make`, never `mvn` directly — the Makefile selects the Java 25 toolchain.

- `make doctor` — check the toolchain when something looks broken
- `make test` — all tests, architecture rules included
- `make test-one T=SomeTest` — one class or method, when the full run is too slow to iterate on
- `make fmt` / `make lint` — apply / verify formatting
- `make adr-check` — fail on a duplicate or missing ADR number, or a stale ADR index; run it before choosing one
- `make adr-index` — rewrite `docs/adr/README.md` after adding or superseding an ADR
- `make verify` — everything CI runs, in CI's order; `make ci` is the backend half of it
- `make verify-report` — the same run, into a log, printing the exit code and the totals
- `make pr-checks` — wait for CI on this branch's PR and exit on its verdict

## Structure

```
com.example.app.<context>.{published, domain, application, infrastructure.{primary, secondary}}
```

`published` holds the ids other contexts name this one by, and only exists once another
context needs one — ADR 0012.

One bounded context per direct subpackage of the root. `training` is a worked example —
delete it or rename it into your own domain, whichever comes first (ADR 0008); it answers
one HTTP read, `GET /api/courses/popularity`, so a frontend has an endpoint to copy
(ADR 0010); `shared` and `error` are kernels, not contexts.

The shape of a context is enforced by the rules below rather than copied from an
example, so `make arch` will tell you when a new one is wrong.

## Hard rules

Enforced by `ArchitectureTest` and `ModularityTest`. When one fails, fix the code;
do not weaken the rule without an ADR.

1. Dependencies point inward: infrastructure → application → domain.
2. The domain imports no framework — no Spring, no Jakarta, no Jackson.
3. Ports are interfaces in `domain`; adapters implement them in `infrastructure.secondary`.
   Only a domain service *holds* one — an adapter implements a port, it never depends on
   another. And nothing in `infrastructure.secondary` calls the application layer.
4. Other contexts are reached by ID through a context's `published` package, never by
   importing anything else of it. That package carries `@NamedInterface`; ADR 0012 says
   what may live in it. The one sanctioned exception: a context that needs more than a name
   calls a bean the other exposes from its own `@NamedInterface` `infrastructure.query` or
   `infrastructure.command` package — through a port of its own when its domain needs the
   answer, straight from the writing adapter when the answer only stands in for a foreign key.
5. Aggregates expose behaviour, not setters. A value object wraps one attribute; a domain
   record holding several holds value objects, never raw values.
6. One `@RestControllerAdvice`, in `error.infrastructure.primary`. Domain exceptions
   carry a `DomainErrorStatus`; only that handler knows about HTTP.
7. A context keeps its shape: `@Service` is an `*ApplicationService` in `application`,
   `@Repository` lives in `infrastructure.secondary`, `*Request`/`*Response` live in
   `infrastructure.primary`, domain exceptions extend `DomainException`, domain fields
   are final, and nothing is injected into a field — except a bean's own `@Value`-sourced
   config, which always is and never goes through a constructor (ADR 0013).
   Every collaborator (ports, managers, clients) stays a `final`, constructor-injected field.

## Conventions

For anything the rules above do not cover — adding a context, naming, test style —
invoke the `ddd-backend` skill instead of inferring from existing code.

## Defaults

Settled. Act on these rather than asking.

- A coverage gap closes in the ticket that opened it. Write the test, do not defer it.
- A decision someone could reverse later without knowing why gets an ADR, in the same change.
- Work lands on a branch and a PR, never straight to `main`. Push once `make ci` is green.
- Formatting is whatever `make fmt` produces. `.editorconfig` matches the spotless config;
  neither is up for negotiation per file.
- Re-check an acceptance criterion against the pushed commit, never against an earlier run.
- A review finding with one obvious fix and no design choice gets fixed in the same pass,
  not reported and left. Only a finding that forks the design waits to be raised.
- Nothing under `src/test/` carries a comment — no javadoc, no `//`. The test name is the
  explanation; why the behaviour is what it is belongs in the assertion's `.as(...)`, the
  ADR or the ticket. `make test-comment-check` enforces it. The one exemption is a file
  holding architecture rules, whose rules are fields rather than named methods — ADR 0007.
- A comment in a config file records the choice, never what the tool does, and fits in two
  lines. `make config-check` enforces the length; the rest is judgement.
- A limit deliberately chosen carries a `// deferred:` comment naming the ceiling *and* what
  would make it worth closing — `// deferred: <what it cannot do> — <what triggers closing it>`.
  Ceiling first, trigger second; a marker with no trigger never gets revisited. `/project-retro debt`
  collects these alongside ADR *Consequences* and ticket *Notes*. A limit nobody chose is not
  debt, it is an oversight — raise it instead.
- A new rule, check or guard is not done until it has been watched to fail on the case it
  exists for. A rule nobody has seen fail is a rule nobody has tested — and one that reads
  as protection while giving none is worse than no rule, because the next reader stops looking.
- A build result is read from a captured exit code — `make verify-report`, or
  `make verify > log 2>&1; echo $?` — never from a pipeline, which reports the last command's
  status and not `make`'s. `Skipped: 0` is part of the result; `make verify` fails on a skip.
- A guard under `scripts/check-*` has a fixture that trips it, run by `make guard-fixtures`;
  a guard with none fails the build — ADR 0015.
- An integration test that reads back what it wrote clears the persistence context first, or it
  asserts against Hibernate's first-level cache and would pass with no table at all. ADR 0014,
  enforced by `make round-trip-check`.
- A ticket is a GitHub issue, and the pull request that merges it closes it. No `#n` or issue
  URL appears outside `docs/adr/`, `docs/research/`, `docs/endpoints/` and `scripts/`, open or
  closed: name the behaviour, and let git and the ADRs remember which issue added it. A commit
  subject says the change in words, with no ticket id. `make ticket-check` enforces it with no
  network (ADR 0018).

Ask when the choice is a genuine trade-off rather than a default: a review that contradicts
something asked for explicitly, a change to a published contract, or a rule that would have
to carve out an exception to hold.

## Where to look

- GitHub Issues — features to do and their status; driven by `/ticket` (ADR 0017)
- `docs/glossary.md` — ubiquitous language; use these words in code
- `docs/context-map.md` — contexts and their relationships
- `docs/user-actions.md` — what a user can do and the command that tries it; `/ticket review` runs the rows a change touches
- `docs/adr/` — why things are the way they are
- `target/spring-modulith-docs/` — generated diagrams, refreshed by `make diagrams`
