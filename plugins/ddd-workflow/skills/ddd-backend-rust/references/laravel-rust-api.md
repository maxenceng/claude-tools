# Laravel Rust API notes

These notes were taken from laravel.com/rust/docs on 2026-12-08, against `laravel-rust`
0.1 (beta). Pre-1.0 releases may break APIs. Each section is marked **checked** (the call
appears verbatim in the official docs) or **inferred** (not shown in the docs, or not
shown in this shape). Before an inferred call becomes a convention, compile it once.

## Project

- **checked**: `laravel new <app> --rust`, `laravel dev`, `laravel migrate`,
  `laravel migrate:fresh --seed`, `laravel route:list`, `laravel make:migration <name>`.
  `make:migration` is the only `make:*` generator the docs show.
- **checked**: Rust 1.99 or later. The library crate is named `app` (keep `[lib] name = "app"`).
  `laravel-rust = { version = "0.1", features = ["database-postgres"] }`. Swap in
  `database-sqlite` or `database-mysql` (which covers MariaDB), and add `redis` or `sqs`
  for those queue backends.
- **checked**: modules are only compiled when declared. A file without a `mod` line is
  skipped silently.

## Routing and handlers

- **checked**: `pub fn routes(route: &mut Router) { route.get("/x", handler); }`, registered
  through `.with_routing(|routing, _| { routing.web(routes::web::routes); })`.
- **checked**: extractors `Params<T>`, model arguments (route-model binding returns 404
  when missing), `Inject<T>`, `Inject<dyn Trait>`, `Valid<T>`, `Authenticated<User>`,
  `Query<T>`, `Request`.
- **checked**: `Valid<T>` must be the last argument when `Request` is also taken.
- **checked**: returns `laravel::Result<Page | Redirect | Json<T>>`, `Created(x)`, and
  `NoContent`. `redirect!(module::handler, &model)` is checked at compile time.
- **checked**: `#[laravel::routing::debug_handler]` explains handler compile errors.
- **inferred**: route files can name handlers outside `src/http/handlers` by full path,
  since a handler is a plain function. `resource!` resolves under `http::handlers`.

## Input and validation

- **checked**:
  ```rust
  #[laravel::input]
  #[validate(authenticated)]
  pub struct EnrollInput {
      #[validate(required, max_length(255))]
      title: String,
  }
  ```
  An input without `anyone`, `authenticated`, or `authorize(...)` does not compile.
- **checked**: `invalid!(field => "message")` returns a field error: browsers are
  redirected back, API clients get a 422 JSON response.
- **checked**: `#[policy] impl CoursePolicy { pub fn update(user: &User, course: &CourseRow) -> bool }`,
  `user.authorize(CoursePolicy::update, &row).await?`.
- **inferred**: `#[laravel::input]` without `fills = …` is accepted. Every example in the
  docs shows `fills`.

## Errors

- **checked**: anything implementing `std::error::Error` converts into `laravel::Error`
  through `?` and becomes a 500.
  `laravel::Error::new(409, error)` sets the status at the return site.
- **checked**: `#[derive(thiserror::Error, Status)] #[status(409)]` exists. The skill
  avoids it in the domain on purpose.
- **checked**: `.with_errors(|errors, _| { errors.status::<T>(503); })`, `errors.report`,
  `errors.render`, `errors.dont_report`.
- **checked**: statuses below 500 are not reported. A 5xx response is logged and its
  message hidden.

## Container

- **checked**: `app.singleton(async |app| Ok(T))`, `app.bind(...)` (one instance per
  request), `app.instance(v)`, `app.singleton_as(async |app| Ok(Arc::new(x) as Arc<dyn Trait>))`.
- **checked**: `#[singleton] async fn x(config: Section<C>) -> laravel::Result<T>`, `#[bind]`,
  and `#[singleton(as = dyn Trait)]`. The module must be declared.
- **checked**: `laravel::resolve::<T>().await?` works outside handlers, and
  `.booted(async |app| { app.resolve::<T>().await?; Ok(()) })` builds services eagerly.
- **checked**: traits need `async-trait = "0.1"` and `Send + Sync`. The container never
  binds a struct's traits on its own.
- **inferred**: an `Inject<…>` argument on a `#[singleton]` factory, and
  `Inject::into_arc()`. The docs show `app.resolve::<T>()` inside a closure factory. If
  the attribute form does not accept `Inject`, register the service in `app.rs` with
  `singleton` and `app.resolve`.

## Models and database

- **checked**: `#[model] pub struct Row { pub id: Uuid, … }`. `#[model]` derives
  `Clone`, `Debug` and `Serialize`. Use `#[model(table = "...")]` and `#[column("...")]`.
  `Option<T>` maps to a nullable column. A `Uuid` key is generated as v7 on create.
- **checked**: `Row::query().filter(Row::col.gt(1) & Row::other.is_null()).get().await?`,
  `Row::find(id)`, `find_or_fail`, `.with(Row::relation)`, `.paginate(n)`. Lazy loading
  does not exist.
- **checked**: `create!(Row { … }).await?`, `update!(row { field: v }).await?`, `row.delete().await?`.
- **checked**: `db::transaction(async |tx| { …; Ok(()) }).await?` commits on `Ok` and
  rolls back on `Err`. A nested transaction becomes a savepoint.
  `db::transaction_with_attempts(n, …)` retries on deadlock, and `db::after_commit`
  defers work until the commit.
- **inferred**: `create!`/`update!` inside a `db::transaction` closure join that
  transaction. The docs show `db::query!(tx, …)` inside one. Check before relying on it.
- **checked**: migrations live in `database/migrations/<timestamp>_<name>.rs` with
  `pub async fn migrate(tx: &mut Transaction<'_>) -> laravel::Result<()>`. They are
  forward-only and have no `down`.

## Inertia

- **checked in examples, but the reference page was not read**:
  `inertia::render("Dir/Page", props! { "key" => &value })` returns a `Page`, which maps to
  `resources/js/pages/Dir/Page.tsx`. Shared props come from `inertia::Middleware::share`,
  and `inertia::defer` and `inertia::lazy` exist.

## Jobs, events, commands

- **checked**: `#[derive(Queueable)] struct J { … }` with
  `#[job(tries = 3)] impl J { async fn handle(self) -> laravel::Result<()> }`. Dispatch with
  `J { … }.dispatch().await?`. A dispatch inside a transaction waits for the commit.
- **checked**: `#[derive(Event)]`, `.dispatch().await?`, and
  `#[listener] pub async fn f(event: Event<E>) -> laravel::Result<()>`.
  Listeners are auto-discovered.
- **checked**: `#[command("name")] pub async fn f(arg: i64, console: &mut Console) -> laravel::Result<()>`.

## Tests

- **checked**: `#[laravel::test] async fn t(app: Application) { app.get("/").await.assert_ok(); }`.
  Test files live in `tests/` and run with `cargo test`.
- **checked**: `refresh_database()` gives each test its own database copy, rolled back
  after the test. PostgreSQL and MySQL need permission to create databases.
- **checked**: `.acting_as(&user)`, `.form([...])`, `.json(json!(…))`, `assert_redirect_to`,
  `assert_invalid(&["field"])`, `assert_database_has`, `assert_inertia`,
  `app.swap_as(Arc::new(fake) as Arc<dyn Trait>)`, `event::fake()`, `queue::fake()`,
  `app.freeze_time()`.
- **checked**: `Row::factory().count(3).create().await?` with `#[factory(Row)]`.
