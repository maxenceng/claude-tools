# How to use this

`README.md` says what this toolkit *is*. This says how to work with it.

Written for the person driving, not for the agent. The surface you touch is small on
purpose: anything mechanical either fails the build or is done for you, and what is left
is judgement.

---

## 1. Which situation are you in

| | Do this |
|---|---|
| Starting a new project | [Start from the template](#3-start-a-new-project) |
| Existing project, same shape | [Install the plugin](#4-add-the-toolkit-to-an-existing-project), then `/onboard` |
| Existing project, different shape | Install it, then delete or rewrite `ddd-backend` — see [limits](#10-limits) |
| Just want to work a ticket | [The daily loop](#5-the-daily-loop) |

---

## 2. One-time, per machine

```bash
/plugin marketplace add maxenceng/claude-tools
```

The marketplace is `maxence-tools`. `ddd-workflow` is the plugin this guide covers; `ideation`
and `memory-sync` are optional and described in `README.md`.

For the design loop and the endpoint atlas, add two more:

```bash
/plugin marketplace add pbakaus/impeccable
/plugin install impeccable@impeccable
npx skills add tt-a1i/archify -g
bash plugins/ddd-workflow/scripts/archify-chrome.sh   # the Chrome archify's browser gate needs
# optional: the frontend skill uses these when installed
npx skills add vercel-labs/agent-skills@vercel-react-best-practices -g
npx skills add vercel-labs/agent-skills@vercel-composition-patterns -g
```

`/wayfinder` also needs Matt Pocock's skills:

```bash
claude plugins install mattpocock-skills
```

`/ticket`, `/wayfinder` and `/project-retro debt` work tickets on GitHub Issues through the `gh` CLI, so
`gh auth status` must pass in the project's repository. They need the network: without it
they refuse and write nothing, and `/project-retro debt` reports its ticket source as skipped.

If you forked, use `<your-owner>/<your-repo>` instead. Everything below works the same
from a fork, with one thing to change: the archetype's coordinates are `dev.maxenceng`
in `scripts/build-archetype.sh` and `scripts/new-ddd-project.sh`. Change both together
or generation stops resolving — `scripts/verify-archetype.sh` will tell you if you miss
one.

---

## 3. Start a new project

The plugin assumes scaffolding — `make` targets, `ArchitectureTest`, `docs/glossary.md`,
the error kernel. A bare `spring init` has none of it, and the agents will confidently
reference commands that do not exist. So start from the template:

Build and install the archetype once per machine. The archetype is generated from the
template rather than committed, so this step is also what a fresh clone needs:

```bash
git clone https://github.com/maxenceng/claude-tools.git
cd claude-tools
./scripts/build-archetype.sh
mvn -f templates/spring-ddd-archetype/pom.xml clean install
```

Put the wrapper on your PATH once — anywhere on your `PATH` works, `~/.local/bin` is
just a common choice:

```bash
ln -s "$PWD/scripts/new-ddd-project.sh" ~/.local/bin/new-ddd-project
```

Then generate as many projects as you like, from anywhere:

```bash
new-ddd-project com.acme billing
cd billing && git init -b main && git add -A && git commit -m "Generated project"
```

The package defaults to `<groupId>.<artifactId>` with hyphens removed, since a hyphen is
legal in an artifactId and not in a Java package — `billing-service` gives
`com.acme.billingservice`. Pass a third argument to override it.

Generation resolves the archetype from `~/.m2`, so this needs no path to the clone. It
refuses to run inside an existing Maven project, which otherwise succeeds and buries the
new project inside the old one.

Without the wrapper, the underlying command is:

```bash
mvn archetype:generate \
  -DarchetypeGroupId=dev.maxenceng \
  -DarchetypeArtifactId=spring-ddd-archetype \
  -DarchetypeVersion=1.0.0-SNAPSHOT \
  -DgroupId=com.acme -DartifactId=billing -Dpackage=com.acme.billing \
  -DinteractiveMode=false
```

Nothing needs renaming. The package directories, every `package` and `import`
declaration, `ArchitectureTest`'s scanned package, the pom coordinates and
`spring.application.name` are all set from those three properties.

Verify before writing a line of your own:

```bash
make doctor      # toolchain
make fe-install  # frontend dependencies, once
make verify      # everything CI runs, backend and frontend, in CI's order
```

All three pass on a fresh copy. If they do not, fix that first — debugging scaffolding
and a new domain model at the same time is how people end up abandoning the scaffolding.

`training` ships as a worked example (ADR 0008 in the template) — delete it, or rename it
into your own first context, whichever comes first; either way it demonstrates the
outbound-client pattern and one HTTP read, `GET /api/courses/popularity`, not persistence.
Once your own context uses `@Service`, `@Repository` and a controller, delete
`src/test/resources/archunit.properties`: it exists only so the architecture rules tolerate
a project where nothing does, which is what you have after deleting `training`. Once
something does, you want the strict default back, because a rule that suddenly matches
nothing is telling you something.

And write the `## What this is` brief at the top of `CLAUDE.md`, replacing the four
prompts it ships with. Everything else in a generated project describes how to build;
that section is the only thing saying what is being built, and without it an agent will
infer a purpose from the code and be confidently wrong about scope. `make doctor` reports
it as unwritten until you replace it. Keep it to the length it arrives at — the file is
read on every request.

---

## 4. Add the toolkit to an existing project

```bash
/plugin install ddd-workflow@maxence-tools
```

Then `/onboard`. It reads the project through the `codebase-explorer` agent, regenerates
the architecture diagrams, and reports where the code and the documentation disagree.
Run it again whenever you come back to a project after a few weeks.

---

## 5. The daily loop

A ticket is a GitHub issue, named by its number. Its status, context and type are labels
(`status:todo`, `context:billing`, `type:feature`), its body holds the `##` sections, and the
pull request's `Closes #14` closes it at the merge. Every step reaches GitHub through the
plugin's `scripts/ticket-tracker`, which refuses a ticket it cannot read (two status labels, a
`todo` with no context or type, an issue closed as not planned) and says why. "What state was
this in when we merged" is answered by the issue's timeline.

```
/ea                         # hand it anything: it picks the step, or says what waits on you
/ticket                     # the board: what is draft, todo, in progress, in review
/ticket new <description>   # capture only: one draft per line, asks almost nothing
/ticket refine 14   # the questions, the model decision, the criteria
/ticket run 14      # start, then review, up to the open PR; asks you what they need
/ticket start 14    # branch, then implement test-first
/ticket design 14   # frontend only: critique, pick a move, repeat until done
/ticket review 14   # make verify, try it as a user would, three independent reviews, PR
/ticket respond 14  # act on PR comments; repeat as often as needed
/ticket done 14     # after merge; notes, retro, ADR if warranted

/wayfinder <effort>         # an effort too big for one ticket, as a map of decisions
/project-retro              # repeated work and corrections, turned into checks
/project-retro debt         # the ledger: limits this project chose to live with
/project-retro dup          # copy-pasted code, and whether it is worth extracting
/onboard                    # re-read the project and refresh its architecture docs
/trace-endpoint POST /api/orders   # one endpoint's call flow into docs/endpoints/
```

`/ea` is the way in when you do not want to think about which step comes next. Type it once, then talk:
"142 and 140", "I commented on the PR", "merged", "why is this slow?". It names the step it starts, so
you can always type that step yourself. When a step fails you see the error, the cause and a
proposed fix, and it tries one fix before handing the problem back to you.

`new` and `refine` are deliberately two verbs. `new` captures — one draft per line of the
argument, in the words they were given in, asking nothing about design. `refine` is where
the questioning, the model decision and the acceptance criteria happen, one ticket at a
time, and it is what moves a `draft` to `todo`. `start` refuses a `draft`, so nothing
skips it. Writing a backlog down and deciding six designs are separate sittings, which is
the whole point of the split.

`run` is `start` and `review` in one command. Each gets a subagent with a fresh context, so the
reviewer is never the builder and you do not `/clear` between them. A subagent cannot open a
question dialog, so it hands its questions back, your session asks them, and the same subagent
carries on with your answers. Once the PR is open you are asked its `Open` points too; one you
skip stays on the PR. It stops after `start` when a frontend ticket's look is not settled (run
`/ticket design`, then `run` again), stops when a step fails, and never merges. The separate
verbs still work on their own, and running `run` again picks up from the ticket's status.

`review` also uses what was built. `docs/user-actions.md` lists what a user can do and the command
that tries each one; the rows a change touches are run on the branch, and the output goes in the
PR under *Tried*. It asks before running anything that starts a program you did not write, downloads
something or touches real data.

`respond` is the one that repeats. Leave comments on the PR — inline on a line is best,
since the file and line come along with the text — then run it. It collects every comment
endpoint, checks each item against the code before implementing it, commits the answer as
one change and pushes, then re-verifies the acceptance criteria the change touched and
replies to each comment, in its thread when it has one, saying what changed or why nothing did. It ends
with a count from GitHub of what is still unanswered. Disagreeing with a comment
is a valid outcome and gets written down.

It pushes before re-verifying on purpose: CI starts services and boots the application, so
it demonstrates criteria a local shell often cannot, and waiting for it beats unticking a
box the pipeline is about to prove.

`design` is the frontend's loop and the only verb that never decides it is finished. Each
round fixes what impeccable's detector flags, then shows you a screenshot with a critique
and asks you to pick a move. The direction it builds toward was settled at `refine`, from
`PRODUCT.md` — run `/impeccable init` once per project to write that.

`done` also writes the endpoint atlas: every endpoint the ticket touched gets its sequence
diagram re-traced into `docs/endpoints/`, from the merged code. `done` runs after the merge: it
writes *Notes* into the issue, clears leftover labels, closes an issue the merge left
open, and opens a pull request only for files it changed.

The `context:` label is the bounded context the work sits in, and the script refuses one that
`docs/context-map.md` does not name (`cross-context` excepted). A ticket you cannot place is
usually two tickets — or a context you have not named yet. Either is worth discovering
before the code, which is the whole reason the label is not free-form.

Between `start` and `review` you mostly read and answer questions. That is the intended
shape, not a sign something is wrong.

Of everything here this is the least exercised part, and unlike the template and the
archetype nothing in CI can check it — a command is prose, and prose only fails when a
person runs it. Read what it proposes before agreeing, at least for the first few.

`/ticket` with no argument is the board. Because every ticket is an issue, GitHub's own issue
list, labels and search work on the same data from anywhere, a phone included.

---

## 6. Where you decide

Everything below is a judgement no test can make. The rest of the system is built so that
it fails loudly without you.

**The model decision on every ticket.** New behaviour on an existing aggregate, a new
aggregate, or a new context? `/ticket refine` is where it is made and `/ticket start`
refuses to run without it. This is the most expensive thing to get wrong and the only one
nothing can check.

**Which word wins.** Once a term is in `docs/glossary.md` the code follows. Before that,
two names for one concept quietly split the model in half.

**What a failing architecture rule means.** Usually the code is wrong. Occasionally the
rule is. Choosing "the rule is wrong" means writing an ADR — which is the point: it makes
reversing a decision deliberate rather than convenient.
A generated project asks you before Claude edits a rule file (`ArchitectureTest`,
`ModularityTest`, the ESLint config and rules, `tsconfig.json`), through a file tool or a shell
command that names it. Say no when the edit only makes a failure go away.

**Which review findings to accept.** The reviewers are advisory, and are meant to be
argued with.

**Whether work is thrown away.** A generated project refuses Claude the git commands that
discard work for good: `reset --hard`, `clean -f`, a forced push without `--force-with-lease`,
restoring the whole tree, `stash clear`. Run one yourself with `!` when you mean it. The list is
`deny` in `.claude/settings.json`; it matches the usual spellings and is not a sandbox.

**Scope.** An agent will keep building. Deciding what *not* to do stays yours.

---

## 7. Recipes

### Add a bounded context

1. `<your root package>.<context>` with a `package-info.java` carrying `@ApplicationModule`.
2. `domain`, `application`, `infrastructure.primary`, `infrastructure.secondary` beneath it.
3. Expose to other contexts from the context **root** package only.
4. Add its row to `docs/context-map.md` and its terms to `docs/glossary.md`, in this change.
5. `make arch`.

Most of the shape is enforced rather than advised, so run the tests and read the failures
instead of checking a list by eye.

### Change the API

Change the controller, then recapture — three steps, and skipping to the last is the
standard way the frontend silently breaks:

```bash
make run              # in another shell
make openapi          # writes docs/openapi.json
make openapi-client   # writes the typed client
```

Commit `docs/openapi.json`. `@ApiResponse` codes are the contract; check them against
`GlobalExceptionHandler` rather than guessing, and never document a code no handler emits.

### Rename a domain word

Glossary first, then code, then the displaced word into the "words we deliberately avoid"
table with the reason. Doing it in that order means the reason survives; doing it in the
other order means only the diff does.

### Record a limit you chose to live with

A guard covering one column of two, a one-second window left open, a query proved only
where Docker runs. Write it in the ticket's *Notes*, or in the
*Consequences* of the ADR that decided it:

> The condition names the hashed password only, so a write that moves the floor alone is unguarded. Name
> the floor too once "log out everywhere" exists.

Ceiling first, then the trigger. One with no trigger is the kind that rots, because
nothing will ever say it is time. `/project-retro debt` sweeps both into one ledger, and tags the ones with no trigger — those are the rows
worth reading twice.

A limit nobody decided on is not debt, it is an oversight. Raise it as one.

### Allow comments in one project

The plugin refuses an edit that adds a comment, in every project. To turn that off in one, commit an
empty file there:

```bash
touch .claude/allow-comments
```

`make comment-check` stays on. Remove it from `ci` in the `Makefile` too if the project wants comments.

### Handle duplication

`/project-retro dup`. Not every duplicate should be merged — two blocks that look alike but
change for different reasons should stay apart. Never extract across a context boundary.

---

## 8. What to read

Yours, and it is about five minutes of material:

- `CLAUDE.md` — what this project is, and the hard rules; deliberately short
- `docs/glossary.md` — the words
- `docs/context-map.md` — the contexts
- `docs/adr/` — why things are as they are
- GitHub Issues — what is in flight

Not yours: `skills/ddd-backend/`, written for the agent.
That asymmetry is the design — prose for the machine, enforcement for the build, a small
honest surface for you.

---

## 9. When something breaks

| Symptom | Cause | Fix |
|---|---|---|
| `make lint` fails on import order | Spotless is stricter than your editor | `make fmt` |
| `release version 25 not supported` | `mvn`/`./mvnw` called directly | Use `make` — it selects the JDK |
| ArchUnit: *failed to check any classes* | A rule matches nothing | In a fresh template, expected. Anywhere else, something was renamed out from under it |
| A frontend field is `undefined`, but typed | Client generated from a stale schema | Full three-step recapture |
| `npm ci` fails | No lockfile | Commit `package-lock.json` |
| `@WebMvcTest` will not resolve | Boot 4 moved the MVC slice | Add `spring-boot-webmvc-test` |
| Tests pass but you do not believe them | Possibly justified | Break the code and watch the test fail |
| CI says the schema is stale | Backend changed, nobody recaptured | `make run`, `make openapi`, `make openapi-client` |
| `make ci` green, CI red | `make ci` is the backend job's first step only | `make verify` — it runs the whole pipeline, in the pipeline's order |
| `make verify` green, CI red | The two have drifted apart | A defect in the `Makefile`, not a step to run by hand. Fix `verify` so it matches the workflow again |
| A `/ticket` step silently does nothing | It names a skill from `impeccable` or `code-review`/`pr-review-toolkit` that is not installed | Install the plugin the step names |
| `ddd-backend`'s advice contradicts a project's own ADR | The repo and the installed copy have drifted, or the repo itself never absorbed what the project just learned | Diff `plugins/ddd-workflow/skills/` against `~/.claude/plugins/cache/maxence-tools/ddd-workflow/<version>/skills/`; fix the repo, never the cache, then bump `plugin.json` |
| CI fails: a plugin changed but its version didn't | `check-plugin-version-bump.sh` compares against the PR's base branch | Bump the changed plugin's `plugin.json` version |

`make doctor` first whenever the build looks wrong before your change should have touched
it. It checks the toolchain, which is the usual culprit.

---

## 10. Limits

Worth knowing before you rely on any of it.

**The plugin assumes this project shape.** On something different, `ddd-backend` names
types and `make` targets that do not exist. A Rust project gets
`ddd-backend-rust` instead, but no template scaffolds one, and its Laravel Rust notes track a 0.x
beta that may have moved on. Install it, then delete or rewrite that skill
rather than letting it answer confidently and wrongly. `project-retro`,
`criteria-reviewer` and `codebase-explorer` travel fine.

**`/ticket` leans on outside plugins, and fails quietly without them.** The general code
review goes to `code-review` or `pr-review-toolkit`, and frontend tickets go through
`impeccable:impeccable`. Reusing those rather than reimplementing them is deliberate, but a
named skill that is not installed does not announce itself — the step simply proceeds
without it, and the result looks like the command being loose rather than a missing
dependency. Install them alongside this, or expect those steps to be advisory.

**The archetype is generated, not hand-maintained.** `templates/spring-ddd` is the
readable, buildable source; `scripts/build-archetype.sh` derives the archetype from it.
Edit the template, re-run the script, `mvn install`. Never edit anything under
`templates/spring-ddd-archetype/`.

**The archetype is installed, not published.** `mvn install` puts it in your own `~/.m2`,
so it exists on the machine that built it and nowhere else. That is fine for one person
and not fine for a team: everyone runs the clone-and-install above, and nothing tells
them when the template has moved on. Deploying the archetype to a shared repository is
the fix, and this toolkit does not do it for you.

**Dependencies are pinned and unwatched.** The template fixes Spring Boot, Java and the
frontend toolchain at the versions it was written against, with no Dependabot or Renovate
configuration. A project generated a year from now starts a year behind.

**Verify before pushing.** `make verify` runs the first three checks below and the comment check, and `make test` only
the test suites. `./scripts/verify-plugin.sh` checks every plugin's manifests
and frontmatter; `claude plugin validate .` is a second, independently maintained gate on
the marketplace manifest; `./scripts/check-plugin-version-bump.sh <base-ref>` fails when a
plugin's files changed without its `plugin.json` version moving — required because `claude
plugin update` only refreshes a client's cache when the version does; `./scripts/verify-archetype.sh`
generates a project, builds both halves, and generates again through the wrapper. CI runs
all four, plus the template's own suite.

**Prose is the part that rots.** The build catches a broken archetype, a stale schema and
a violated boundary. It cannot catch a skill recommending a method that does not exist,
which had happened here and was found by reading rather than by CI. When a document and
the code disagree, the code is the one that ran.

**A cache edit outlives the session and fools nobody but you.** `/plugin install`/`update`
unpacks the plugin into `~/.claude/plugins/cache/maxence-tools/ddd-workflow/<version>/`, and
nothing stops an edit landing there directly instead of in the repo. It works immediately in
that session, which is exactly what makes it easy to do and forget — the fix never reaches
the repo, never reaches any other project using the plugin, and is gone the next update. Edit
`plugins/ddd-workflow/` here, bump `plugin.json`'s version, and let install or update do the
copying. This had already happened once — see the ticket-close step's own reminder to carry a
project's learning back here rather than into the cache.

**The ticket loop needs the network, on purpose.** There is no cache and no offline mode: a second
copy of status is what the move to Issues removed. The build never needs the network, so `make
verify` still runs on a plane, and `make ticket-check` fails on any `#n` or issue URL outside
`docs/adr/`, `docs/research/`, `docs/endpoints/` and `scripts/` without asking GitHub.
