# Laravel Rust

For a project whose `Cargo.toml` depends on `laravel-rust`. Read it after `SKILL.md`, whose rules
hold here too.

Laravel Rust is a 0.x beta (first released 2026-12-01). Its APIs may break between
releases. `laravel-rust-api.md`, beside this file, lists the calls this document relies on and
which ones were checked against the official docs. When the project's `Cargo.lock` pins a
newer version, or a call does not compile, read the docs at `laravel.com/rust/docs`
before you work around it. A workaround written against a beta usually becomes dead
weight once the next release ships.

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

## Domain and errors

The domain uses no `laravel::` and no `#[model]`; add `laravel::` to the architecture test's list.
A port returns the context's error type, never `laravel::Result`. The application layer may call
`laravel::now()` and dispatch a job or event, and still returns `Result<T, <Context>Error>`, so a unit
test can call it without the framework.

Ids are UUID v7, which the framework generates when a `#[model]` with a `Uuid` key is created.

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

Responses below 500 are not reported and 5xx responses are logged with their message hidden, so an
`Unavailable` keeps its diagnostics in `#[source]`, not in the message.

## Wiring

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

`laravel-rust-api.md` marks which parts of this registration are checked and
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
reads (see *Tests* below). `ddd-frontend` covers a separate React client generated from
OpenAPI. Its query hooks, MSW tests and generated types do not apply to Inertia pages.

**Other entry points** — a `#[command]`, a `#[job]`, a `#[listener]` — are primary adapters
too, and they take the same application services from the container
(`laravel::resolve::<Enroll>()`). They never build their own with `::new`. Two wirings of
the same use case drift apart.

## Secondary adapters

`<Aggregate>Row` is a `#[model(table = "...")]` struct.

- **Queries use typed columns** (`CourseRow::query().filter(CourseRow::seats.gt(0))`).
  `db::raw!`/`db::query!` is for what the builder cannot express, and the reason goes in
  a comment.
- **No lazy loading exists.** A relation the mapping needs is eager-loaded with `.with(…)`.
  Without it the field is empty, not a query.
- **A transaction** is `db::transaction(async |tx| { … })`.
- **Migrations are forward-only.** Generate one with `laravel make:migration <name>`.
  Never edit a migration that has run anywhere. Changes go in a new file. On MySQL and
  MariaDB, keep one table change per file, because DDL commits implicitly.

**A vendor client** is injected with `#[singleton(as = dyn Port)]` and reads its config from a
`#[derive(Section)]` struct. Look for OAuth, signing and retries in the framework's HTTP client first.

**A schedule or a long-running process** is a `#[job]` or a `#[workflow]`, not a handler.
A type stored in a job payload is stored by key and reloaded when the job runs, so a job
carries ids, not aggregates.

## Tests

If a rule needs `#[laravel::test]` to be exercised, it is in the wrong layer.

- **HTTP tests** go in `tests/<context>_<resource>.rs` with `#[laravel::test] async fn
  …(app: Application)`. They use the real database, which `refresh_database()` rebuilds per
  test and rolls back afterwards. Assert the status, the redirect or Inertia component,
  and `assert_database_has` for writes. Swap a vendor port with `app.swap_as(Arc::new(fake)
  as Arc<dyn Port>)`. Leave a persistence port real.
- **Each test file under `tests/` is its own crate** that sees only `pub` items, so HTTP
  tests drive the app through routes rather than reaching into context internals.
- When a handler fails with "this function can't handle requests", add
  `#[laravel::routing::debug_handler]` to see the cause.

HTTP tests need the database `DATABASE_URL` points at, plus permission to create databases. When
that database is missing, the tests fail. Do not report a run as green if the database tests were
filtered out.

## Frequent mistakes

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
