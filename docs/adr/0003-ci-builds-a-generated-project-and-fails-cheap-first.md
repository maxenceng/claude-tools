# 3. CI builds a generated project, and fails cheap first

Date: 2027-01-01

## Status

Accepted. Written down when comments left the code; CI and the scripts already worked this way.

## Context

People install the plugin and generate projects from the template. A fault in either shows up in someone
else's session, with an error that does not name the file.

## Decision

**CI.** The `plugin` job is the cheapest and always runs. `template` and `archetype` take minutes, so they run only
when their files changed. That is a plain `git diff`, so no third-party action runs; an unknown base runs
everything. Workflows only read, and a superseded run is cancelled. `BASE_REF` goes through `env`, so a branch
name is never read as shell. The version check is for pull requests, as a push has nothing to compare with.
`claude plugin validate` is a second check of the manifest that Anthropic maintains. The `template` job runs the
template's own `make verify`, so every check a generated project gets is run here.

**`verify-archetype.sh`** generates a project and builds it. The template building says nothing about what the
archetype copies, filters or makes executable. Each of its checks is for something that broke once:

- `mvn clean install`, because Maven never removes a deleted resource from `target/`, which hides a missing file.
- `.gitignore` is there, or the first `git add` commits `target/`; `mvnw` is executable, or no `make` target runs.
- Every `scripts/*.sh` is executable, as the archetype's list of them is kept by hand.
- Markdown keeps its headings, because Velocity reads `##` as a comment and deleted them.
- The brief in `CLAUDE.md` and the check in `doctor.sh` that looks for it agree.
- The wrapper `new-ddd-project.sh` generates too, as it repeats the archetype's coordinates.

The generated project is committed to `main` before its `make verify`, because its comment check needs a branch
to compare with.

**`new-ddd-project.sh`** refuses to run inside a Maven project, which would bury the new one in it.

**`verify-plugin.sh`** compares a command's verbs, its step files and its `argument-hint`, because they drifted:
`refine` shipped while the hint did not name it. It fails on a skill or agent name the plugin does not define,
as an agent that cannot find one carries on without it. A name with a `plugin:` prefix is another plugin's, and
accepted. Skills installed with `npx skills` have no prefix, so each is listed with its install line.
It also runs the tests in `tests/`, so that CI's plugin job and a local run are the same command.

## Consequences

`scripts/build-archetype.sh` and `scripts/check-plugin-version-bump.sh` still hold comments of their own. Their
reasons move when those files are next changed.
