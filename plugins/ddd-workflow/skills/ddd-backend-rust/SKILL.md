---
name: ddd-backend-rust
description: Conventions for writing backend code in a DDD/hexagonal Rust project on Laravel Rust (the `laravel-rust` crate) with Inertia pages — adding a bounded context, modelling an aggregate, declaring ports as traits bound in the container, `#[model]` persistence adapters, handlers, errors and tests. Load before writing or restructuring backend code in a Cargo project that depends on `laravel-rust`.
---

# DDD backend conventions — Rust on Laravel Rust

The Spring Boot counterpart is `ddd-backend`. The modelling judgement is the same in both
— where a rule lives, what a port is for, why a context holds only its core — and this
document restates only what changes in Rust and in this framework. Read `ddd-backend`'s
*Modelling* section, and its `references/modelling.md` and `references/application.md` for the
reasoning; read this one for the shapes.

Laravel Rust is a 0.x beta (first released 2026-12-01). Its APIs may break between
releases. `references/laravel-rust-api.md` lists the calls this document relies on and
which ones were checked against the official docs. When the project's `Cargo.lock` pins a
newer version, or a call does not compile, read the docs at `laravel.com/rust/docs`
before you work around it. A workaround written against a beta usually becomes dead
weight once the next release ships.

## Read the neighbour first

Before you write a type, open its counterpart in the most established context and match
it. Copy what it leaves out as well as what it includes. When you report back, name the
file you matched. The code is specific and this document is general, so where they
differ, the code wins.

## Crate layout

The framework expects the app's library crate to be named `app`, and its starter puts
`handlers` under `src/http/` and `models` under `src/models/`. Keep the framework's own
modules (`app.rs`, `main.rs`, `testing.rs`, `routes/`, `config/`, `console/`) where the
starter puts them. Bounded contexts are top-level modules beside them:

```
src/
├── lib.rs                     pub mod <context>; for every context — a missing `mod`
│                              line silently drops the whole module
├── app.rs                     Application::configure(): routes, migrations, errors
├── routes/web.rs              maps URIs to context handlers by path
├── error/                     shared kernel: DomainErrorStatus, DomainFailure, http_error
└── <context>/
    ├── mod.rs                 pub mod published; the rest pub(crate)
    ├── published.rs           ids and value types other contexts may name
    ├── domain/
    │   ├── <aggregate>.rs     aggregate root
    │   ├── <value>.rs         newtypes
    │   ├── <aggregate>_id.rs  identity
    │   ├── <aggregate>_manager.rs  domain service, when ordering matters
    │   ├── ports.rs           #[async_trait] traits the domain requires
    │   └── error.rs           the context's error enum
    ├── application/
    │   └── <use_case>.rs      application services
    └── infrastructure/
        ├── primary/           handlers, #[laravel::input] structs, Inertia props,
        │                      #[job]/#[command]/#[listener] entry points
        └── secondary/         #[model] structs, port implementations, vendor clients
```

Routes name handlers by full path: `route.get("/courses/{course}",
training::infrastructure::primary::courses::show)`. Do not move handlers into
`src/http/handlers` so that `resource!(courses)` resolves. That macro looks handlers up by
module path, and its convenience does not justify splitting a context across the tree.

Do not put an aggregate's `#[model]` struct in `src/models`. It is that context's
secondary adapter. The one exception is the `User` model the auth scaffolding generates,
which stays where the starter put it.

## Boundaries the compiler and one test enforce

Rust's visibility is the module boundary. A context's `mod.rs` declares `domain`,
`application` and `infrastructure` as `pub(crate)` at most. Another context that imports
`training::domain::Course` should fail review. To make it fail the build, add the
architecture test below. Only `published`, and a context's `infrastructure::query` /
`infrastructure::command` modules, are reachable from outside. They follow the same rules
as in `ddd-backend` § *Reaching another context*, with `*Payload` structs and a
`to_domain()`.

**The domain does not depend on the framework.** `domain/` uses no `laravel::`, no
`serde`, no `sqlx` and no `axum`, and neither `#[model]` nor `#[derive(Serialize)]`
appears on a domain type. One crate cannot stop this with visibility alone, so
`tests/architecture.rs` reads the source and fails on it:

```rust
use std::fs;
use std::path::{Path, PathBuf};

const FORBIDDEN_IN_DOMAIN: [&str; 4] = ["laravel::", "serde", "sqlx", "axum"];

fn rust_files(dir: &Path) -> Vec<PathBuf> {
    fs::read_dir(dir)
        .into_iter()
        .flatten()
        .flatten()
        .map(|entry| entry.path())
        .flat_map(|path| match path.is_dir() {
            true => rust_files(&path),
            false => path.extension().filter(|ext| *ext == "rs").map(|_| path).into_iter().collect(),
        })
        .collect()
}

#[test]
fn domain_modules_do_not_depend_on_the_framework() {
    let src = Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
    let offenders: Vec<String> = rust_files(&src)
        .into_iter()
        .filter(|path| path.components().any(|c| c.as_os_str() == "domain"))
        .flat_map(|path| {
            let text = fs::read_to_string(&path).unwrap_or_default();
            FORBIDDEN_IN_DOMAIN
                .iter()
                .filter(|needle| text.contains(**needle))
                .map(|needle| format!("{} uses {}", path.display(), needle))
                .collect::<Vec<_>>()
        })
        .collect();
    assert!(offenders.is_empty(), "{offenders:#?}");
}
```

Add the cross-context rule the same way: a file under `src/<a>/` that names
`crate::<b>::domain` or `crate::<b>::application` fails. Before you trust either rule,
break it on purpose and watch the test go red. A rule that has never failed proves
nothing.

A scan that enforces a rule on test code has to read every place the project keeps tests:
`tests/` trees, `src/**/tests.rs` and `tests/` modules, and whole-file test modules such as
`*_tests.rs`. List the namings the project actually uses (`git ls-files '*test*'`) before you
write the filter. In one project, review found a scan that read only the first two and missed
the third.

When one context's domain grows big enough that a substring check gets noisy, move that
domain into its own workspace crate that has no `laravel-rust` dependency. The compiler
then enforces the rule and the test is no longer needed for that context. Record the move
in an ADR.

## Modelling

The rules from `ddd-backend` § *Modelling* carry over unchanged. The Rust shapes:

**Aggregate roots** are structs with private fields and no `pub` setters. A state change
takes `self` and returns `Result<Self, <Context>Error>`, so an aggregate the rule refused
cannot be used afterwards. Rules about presence and validity go in the constructor. A rule
about a *transition* goes on the method that performs the transition. When an aggregate
has more than a couple of fields, build it with a hand-written builder whose `build()`
returns `Result`. Do not use a derive-macro builder, which builds without the checks.

**Value objects** are newtypes over **one** value, such as `pub struct CourseTitle(String);`
with the field private. They are constructed through `TryFrom` or a `new` that returns
`Result`, so an invalid instance cannot exist. Expose the value through an accessor
(`as_str`, `get`), never a `pub` field. Name each one for what it is a value of.

**A sameness rule that is not an equivalence is a named method, never `PartialEq`.** When
two values count as "the same" by a rule that is not transitive (a missing serial matches
any serial, so `a` matches `b` and `c` while `b` and `c` differ), derive no `PartialEq` and
write `is_same_<thing>(&self, other)`. `==`, `dedup`, `contains` and `HashSet` all assume
an equivalence and give wrong answers on such a rule without any error.

**One real-world id, one value type, shared across contexts.** When two contexts check the
same outside id (a console serial, an ISBN, a country code), both use one newtype from a
module they can both depend on, not a check each. Two checks drift apart: one context
refuses ids that the other has accepted for years. When they already differ, the looser
rule that has already shipped wins, unless a source shows it accepts ids that cannot exist.
Tightening it refuses input that real users already have. A newtype can take a form enum
(`Serial::new(s, SerialForm::Ps3)`) when the same kind of id has a different form per
system. Do not make two near-identical types for it.

**Identities** are newtypes over `Uuid`, one per aggregate: `pub struct CourseId(Uuid);`.
Ids are UUID v7, which the framework generates when a `#[model]` with a `Uuid` key is
created. The domain does not generate an id itself when the adapter will mint one.

**Absence and variants**: a single optional field is `Option<T>`. When more than one field
varies together, use an `enum` with data-carrying variants, matched exhaustively with no
`_` arm on your own enums. `ddd-backend`'s rules on sealed types apply to enums: every
enum has at least one variant that carries data, and an enum must not restate one you
already have.

**Domain services** (`<Aggregate>Manager`) are structs holding `Arc<dyn Port>` fields, for
a sequence of steps that must not be reordered. Stateless domain logic is a plain
`pub fn`, not a registered service.

**Methods take domain types.** A domain or application method takes no `String`, `i64`,
`Timestamp` or `Duration`; wrap it in a newtype named for the concept. The application
service reads the clock (`laravel::now()`) and passes the time down as a domain type.

**Ports** are traits in `domain/ports.rs`, named for what the domain needs, with
`#[async_trait]` and `Send + Sync` bounds. They return the context's own error type, never
`laravel::Result`:

```rust
#[async_trait]
pub trait CoursesPort: Send + Sync {
    async fn get(&self, id: &CourseId) -> Result<Course, TrainingError>;
    async fn save(&self, course: &Course) -> Result<(), TrainingError>;
}
```

Only a domain service or an application service holds a port. A manager depends on ports
only, never on another manager.

When a new adapter does not fit a port's method, widen that method for every adapter. Do not
add a sibling method that some adapters implement and the others refuse: the type system then
accepts a call that fails only when it runs. For example, a method that edits one settings
file meets an adapter that also has to write a file beside it. Pass both through the one
method, as a struct the simpler adapter uses only part of.

## Errors

Each context has one error enum in `domain/error.rs`. Derive it with `thiserror` and name
each variant after the rule it enforces. Every variant reports a status through the
shared kernel's trait:

```rust
// src/error/mod.rs: shared kernel, deliberately not HTTP
pub enum DomainErrorStatus { NotFound, Conflict, Invalid, Unavailable }

pub trait DomainFailure: std::error::Error + Send + Sync + 'static {
    fn status(&self) -> DomainErrorStatus;
}
```

```rust
// src/training/domain/error.rs
#[derive(Debug, thiserror::Error)]
pub enum TrainingError {
    #[error("This course is full")]
    CourseFull,
    #[error("No course has this id")]
    CourseNotFound,
    #[error("The course store did not answer")]
    StoreUnavailable(#[source] Box<dyn std::error::Error + Send + Sync>),
}

impl DomainFailure for TrainingError {
    fn status(&self) -> DomainErrorStatus {
        match self {
            Self::CourseFull => DomainErrorStatus::Conflict,
            Self::CourseNotFound => DomainErrorStatus::NotFound,
            Self::StoreUnavailable(_) => DomainErrorStatus::Unavailable,
        }
    }
}
```

The single translation to HTTP lives in `error::infrastructure::primary`. It is the only
place that turns a `DomainErrorStatus` into a status code:

```rust
pub fn http_error<E: DomainFailure>(error: E) -> laravel::Error {
    let status = match error.status() {
        DomainErrorStatus::NotFound => 404,
        DomainErrorStatus::Conflict => 409,
        DomainErrorStatus::Invalid => 422,
        DomainErrorStatus::Unavailable => 503,
    };
    laravel::Error::new(status, error)
}
```

Handlers call `.map_err(http_error)?`. Do not use `#[derive(Status)]` or `#[status(409)]`
on a domain error. That puts both a framework derive and an HTTP code in the domain. Do
not register per-type `errors.status::<T>(…)` in `app.rs` either: it is a list someone
has to remember to extend for each new context, and the contexts nobody remembers leave
as 500s.

Choose the status by what it tells the caller, as `ddd-backend` § *Errors* describes:
`Conflict` when retrying later may succeed, `Invalid` when the request itself is wrong,
`Unavailable` when a dependency did not answer. Responses below 500 are not reported and
5xx responses are logged with their message hidden, so an `Unavailable` keeps its
diagnostics in `#[source]`, not in the message.

## Application layer

Application services orchestrate: load the aggregate through a port, call one method on
it, save it through the port, return the aggregate. They hold no business rules. An `if`
in an application service that encodes a policy belongs on the aggregate.

This is the layer where the framework is allowed in, as Spring is in the Java version.
An application service may call `laravel::now()` and dispatch a job or event. It returns
`Result<T, <Context>Error>`, not `laravel::Result`, so a unit test can call it without the
framework.

Register an application service in the container from its own context, so that
`app.rs` does not grow a line for each use case:

```rust
// src/training/infrastructure/secondary/wiring.rs
#[singleton(as = dyn CoursesPort)]
async fn courses_port() -> laravel::Result<Arc<dyn CoursesPort>> {
    Ok(Arc::new(CoursesRepository))
}

#[singleton]
async fn enroll(courses: Inject<dyn CoursesPort>) -> laravel::Result<Enroll> {
    Ok(Enroll::new(courses.into_arc()))
}
```

`references/laravel-rust-api.md` marks which parts of this registration are checked and
which are inferred. The container never binds a struct's traits on its own, so every
port needs a `singleton_as` or `#[singleton(as = dyn …)]`. A port without one fails the
first time it is injected, not at boot. To find that out at boot, resolve each port in
`Application::configure().booted(…)`.

## Primary adapters

**Handlers** are `pub async fn` in `infrastructure/primary/<resource>.rs`. A handler takes
extractors, calls one application service, maps the result and returns. It contains no
`if` that decides anything.

**Request input** is a `#[laravel::input]` struct beside the handler, with
`#[validate(...)]` field rules and a `to_domain()` into the context's change type. The
authorization rule is required (`anyone`, `authenticated`, or `authorize(Policy::ability, …)`):
without it the handler fails to compile. Choose the narrowest rule that is true, and do
not reach for `anyone` just to make the build pass. Do not use `fills = Model` on an input
that crosses into a context. It ties the input to the persistence row and skips the domain.

Field validation in `#[validate]` covers the request's shape: required, length, format.
Domain rules stay in the value objects' constructors even when a `#[validate]` rule
already catches the same thing, because the aggregate is the last place that can still
refuse. When a domain `Invalid` error needs to land on a form field, the handler maps it
with `invalid!(field => "…")`, and that mapping stays in the handler.

**Inertia pages.** A handler that renders a page returns `laravel::Result<Page>` and
builds its props from a `#[derive(Serialize)]` props struct in the same module
(`CourseProps::from(&course)`). Never pass the aggregate itself, which would need serde
in the domain. Component names follow the context, `"Training/Courses/Show"`, so that
`resources/js/pages/Training/` holds the context's pages.

The props' TypeScript type is written by hand in the page, so nothing checks that it
matches the Rust struct, and a renamed field shows up as `undefined` at runtime. Pin each
page's props with an HTTP test that asserts the component and the prop names the page
reads (see *Tests*). `ddd-frontend` covers a separate React client generated from
OpenAPI. Its query hooks, MSW tests and generated types do not apply to Inertia pages.

**Other entry points** — a `#[command]`, a `#[job]`, a `#[listener]` — are primary adapters
too, and they take the same application services from the container
(`laravel::resolve::<Enroll>()`). They never build their own with `::new`. Two wirings of
the same use case drift apart.

## Secondary adapters

Persistence follows the shape in `ddd-backend` § *Adapters*. Each aggregate gets two types
in `infrastructure/secondary`:

| Type | Role |
|---|---|
| `<Aggregate>Row` | `#[model(table = "...")]` struct with `from_domain(&Aggregate)` and `to_domain(self) -> Result<Aggregate, <Context>Error>` |
| `<Aggregate>Repository` | implements the domain port, maps rows, translates `laravel::db` errors |

Name a repository for the port it implements, not for the technology behind it.

- **Queries use typed columns** (`CourseRow::query().filter(CourseRow::seats.gt(0))`).
  `db::raw!`/`db::query!` is for what the builder cannot express, and the reason goes in
  a comment.
- **No lazy loading exists.** A relation the mapping needs is eager-loaded with `.with(…)`.
  Without it the field is empty, not a query.
- **One aggregate is one transaction.** When saving an aggregate writes several rows, the
  repository wraps them in `db::transaction(async |tx| { … })`. A transaction never spans
  two port calls, and a use case that seems to need one is modelling two aggregates as
  one.
- **Translate the specific failure.** A unique-constraint violation becomes the domain
  variant it means (`TrainingError::AlreadyEnrolled`). Every other database error becomes
  `Unavailable` with the original error as its source. Never turn a database error into
  `Invalid`.
- **The adapter maps; it does not compute.** A sum, a clamp or picking the first match is
  a rule, so it becomes a domain function the adapter calls with the raw values.
- **Migrations are forward-only.** Generate one with `laravel make:migration <name>`.
  Never edit a migration that has run anywhere. Changes go in a new file. On MySQL and
  MariaDB, keep one table change per file, because DDL commits implicitly.

**A vendor client** is a secondary adapter implementing a port. Inject it with
`#[singleton(as = dyn Port)]` and read its config from a `#[derive(Section)]` struct. Before
you write OAuth, signing or retry logic yourself, look for it in the framework's HTTP
client or a maintained crate.

**Every call to an external program has a time limit**, beside the two rules in `ddd-backend`'s
`references/adapters.md`. `Command::output()` waits for good, so a tool that hangs hangs the caller, and
a status query (`--help`, a process list) is no safer than a long job. Run it through one
shared helper that kills the child at the limit and returns a timeout error. Test the helper
with a script that never exits.

**A schedule or a long-running process** is a `#[job]` or a `#[workflow]`, not a handler.
A type stored in a job payload is stored by key and reloaded when the job runs, so a job
carries ids, not aggregates.

## Tests

- **Domain and application tests** are plain `#[test]` (or `#[tokio::test]` for async
  application services). They live in a `#[cfg(test)] mod tests` at the bottom of the
  file under test and boot no app. If a rule needs `#[laravel::test]` to be exercised, it
  is in the wrong layer.
- **Ports are faked by hand** with an in-memory implementation of the trait, defined once
  in the context's `tests` support module and reused. Do not use `mockall`
  expectations for a port with state. A fake that stores what was saved shows what was
  saved, where an expectation only shows that `save` was called.
- **A fake proves the engine, not the program behind the port.** When a port drives an
  external program (a spawned binary, a sandbox, a display server), a criterion about what
  that program does is ticked only after a run against the real one, recorded where the
  review can see it. Fakes model what you believed the program does: in one project, seven
  failures passed every fake and showed up only on the first real runs (a window-close
  request lost on disconnect, environment variables the sandbox overwrote, a folder link
  the program wrote through). Each one found this way gets a fake that reproduces it and a
  test that fails without the fix.
- **A test calls an action and compares with a named fixture**:
  `assert_eq!(course().enroll(student())?, enrolled_course());`. A test that only reads
  back what it constructed proves nothing.
- **An error test matches the variant**: `assert!(matches!(result,
  Err(TrainingError::CourseFull)))`. Compare the message only when it is what tells two
  cases apart.
- **HTTP tests** go in `tests/<context>_<resource>.rs` with `#[laravel::test] async fn
  …(app: Application)`. They use the real database, which `refresh_database()` rebuilds per
  test and rolls back afterwards. Assert the status, the redirect or Inertia component,
  and `assert_database_has` for writes. Swap a vendor port with `app.swap_as(Arc::new(fake)
  as Arc<dyn Port>)`. Leave a persistence port real.
- **Each test file under `tests/` is its own crate** that sees only `pub` items, so HTTP
  tests drive the app through routes rather than reaching into context internals.
- **Helpers shared across crates' tests go in a dev-only workspace crate** (`<project>-testkit`),
  not in a feature-gated module of a production crate. Then production code cannot reach them,
  and a source scan kept there runs from outside the crates it scans. A test in the testkit
  reads every `Cargo.toml` and fails when one names it outside `[dev-dependencies]`.
- **A test that runs a script it wrote writes the script from a child process.** If the test
  writes the file with `fs::write` and then makes it executable, its process holds a write
  handle. A `fork` on another test thread inherits that handle until its child execs, and an
  exec of the script in that window fails with "text file busy" (ETXTBSY). Usually the exec
  happens inside the code under test, where the test cannot retry it. Pipe the bytes to
  `/bin/sh -c 'cat > "$1" && chmod 755 "$1"' sh <path>` through one testkit helper, and add a
  source scan that fails on an executable mode set anywhere else in test code. In one
  project, in-process writes gave 65–77 ETXTBSY per round of 2400 runs on 8 threads, and
  child-process writes gave none. Per-file locks only serialise one test binary.

## Rust idioms

- No `unwrap()`, `expect()` or `panic!` outside tests. Deny `clippy::unwrap_used` and
  `clippy::expect_used` in `lib.rs`. `?` and an error variant say what went wrong. A panic
  in a handler becomes a 500 with no message. Set `allow-unwrap-in-tests = true` and
  `allow-expect-in-tests = true` in `clippy.toml`, so tests may unwrap under
  `--all-targets -D warnings` and shipped code still may not.
- `cargo clippy --all-targets -- -D warnings`. A new warning on a line you touched is a
  defect in your change.
- Iterator chains, not a `mut` accumulator filled in a loop. `match` that returns a value,
  not one that assigns to a `let mut`.
- Only `ErrorKind::NotFound` means a file is absent. `read_to_string(path).unwrap_or_default()`
  and `.ok()` also turn a denied permission or invalid UTF-8 into "no file", so the code goes
  on with defaults the user never chose. Match `NotFound` for the default, return every other
  error, and test a file that exists but cannot be read. The caller does not undo this by
  turning that error into a skip: a unit whose input cannot be read is refused and reported,
  not left out of a run that then reports success. A skipped unit looks the same as one
  with nothing to do.
- A guard or a verifier fails closed. When a check that protects something (the user's files
  are unchanged, a download matches its digest) cannot read what it checks, a path it cannot
  stat or a folder it cannot list, it reports a change or refuses. It never reports a pass.
  An `Err` that becomes "unchanged" is how a guard reports that it protected files it never
  looked at.
- A path built from an outside value is checked before anything is deleted through it. A
  commit id, a tag or a name read from a remote or a file is matched against the exact shape
  it must have (64 lowercase hex digits, a known tag pattern) before it is joined onto a
  folder. An empty string, `.`, `..` or a `/` collapses the join to the parent, so a removal
  meant for `cache/<emulator>/<commit>/` takes the whole `cache/<emulator>/`. A value that fails
  the check is an error naming it, never a folder to remove.
- Exhaustive `match` on your own enums, with no `_` arm, so a new variant breaks every
  place that has to decide about it.
- Clone an `Arc` to share a service. Never clone an aggregate to get around the borrow
  checker. Take `self` and return the new state.
- Inside async code, use `tokio::sync::Mutex`, never `std::sync::Mutex`, when the guard
  lives across an `.await`. When a handler fails with "this function can't handle
  requests", add `#[laravel::routing::debug_handler]` to see the cause.
- Split a module by concern before it nears 1000 lines, and before the PR, not after
  review asks: a loader becomes one file per thing it reads plus one for the checks across
  them. A reviewer reads a long file as several changes tangled together.
- Comments follow `ddd-backend` § *Comments*: explain the decision, not the mechanics.

## Verifying

Read the result from a captured exit code, never from a pipeline:

```
cargo fmt --check; echo $?
cargo clippy --all-targets -- -D warnings > clippy.log 2>&1; echo $?
cargo test > test.log 2>&1; echo $?
```

If the project has a Makefile, use its targets instead. HTTP tests need the database
`DATABASE_URL` points at, plus permission to create databases. When that database is
missing, the tests fail. Do not report a run as green if the database tests were
filtered out.

## Frequent mistakes

`ddd-backend`'s `references/frequent-mistakes.md` applies in full. The ones specific to this stack:

- A missing `pub mod` line. Rust drops the file without a warning, including its
  `#[singleton]`, `#[listener]` and tests.
- A `#[model]` struct used as the aggregate because it already has the fields. The
  domain then depends on the framework and the table's shape.
- Using `#[validate(anyone)]` to get past the compile error when the right rule is
  `authenticated` or a policy.
- A `#[status]` derive on a domain error.
- Passing an aggregate or a `#[model]` to `props!`, which exposes every column to the
  browser.
- Using `laravel::Result` as a port's return type, which brings the framework into the
  domain through the signature.
