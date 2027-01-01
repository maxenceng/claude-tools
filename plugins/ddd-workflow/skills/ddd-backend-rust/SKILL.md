---
name: ddd-backend-rust
description: Conventions for writing backend code in a DDD/hexagonal Rust project, with or without a web framework (Laravel Rust has its own reference) — adding a bounded context, modelling an aggregate, declaring ports as traits, adapters, errors and tests. Load before writing or restructuring code in a Cargo project that has bounded contexts.
---

# DDD backend conventions — Rust

The Spring Boot counterpart is `ddd-backend`. The modelling judgement is the same in both — where
a rule lives, what a port is for, why a context holds only its core. Read `ddd-backend`'s
*Modelling* section for the rules; this document gives their Rust shapes and what is Rust's own.

## Read the neighbour first

Before you write a type, open its counterpart in the most established context and match it,
including what it leaves out. Where the code and this document differ, the code wins. Name the
file you matched when you report back.

## Read what the work needs

| Before you write | Read |
|---|---|
| anything in a project whose `Cargo.toml` depends on `laravel-rust` | `references/laravel.md` |
| an aggregate, a domain service, or a rule several use cases need | `ddd-backend`'s `references/modelling.md` and `references/application.md` |
| an adapter that runs a program, or reads or deletes files | `references/programs-and-files.md` |
| a test beyond a plain unit test | `references/tests.md` |
| a boundary rule, or a new project's first context | `references/architecture-test.md` |
| anything in a project with no `disallowed-methods` in `clippy.toml` or no `tests/source_files.rs` | `references/build-checks.md` |

Before a self-review, read `ddd-backend`'s `references/frequent-mistakes.md`.

## Contexts and boundaries

A context is a module (or a workspace crate) holding `domain`, `application` and
`infrastructure::{primary, secondary}`, all `pub(crate)` at most, and a `published` module for the
ids and value types others may name. Other contexts reach only `published`,
`infrastructure::query` and `infrastructure::command`, as in `ddd-backend` § *Reaching another
context*, with `*Payload` structs and a `to_domain()`.

`tests/architecture.rs` says which context may use which. It fails on any other use, on another
context's layers that are not open to it, and on a framework, `serde` or a database crate in a domain.

## Modelling

- **Aggregates** are structs with private fields and no `pub` setters. A state change takes `self`
  and returns `Result<Self, <Context>Error>`, so a refused aggregate cannot be used afterwards.
  With more than a couple of fields, write the builder by hand with a `build()` that returns
  `Result`; a derive-macro builder skips the checks.
- **Value objects** are newtypes over **one** private value, built through `TryFrom` or a `new`
  returning `Result`, read through an accessor (`as_str`, `get`). Identities are newtypes over
  `Uuid`, one per aggregate; the domain does not generate an id the adapter will mint.
- **A sameness rule that is not an equivalence is a named method, never `PartialEq`.** If a missing
  serial matches any serial, `==`, `dedup`, `contains` and `HashSet` give wrong answers with no
  error. Write `is_same_<thing>(&self, other)`.
- **One real-world id, one value type, shared across contexts.** Two checks of a console serial or
  an ISBN drift apart. When they already differ, the looser rule that has shipped wins, unless a
  source shows it accepts ids that cannot exist. A form enum covers a per-system difference
  (`Serial::new(s, SerialForm::Ps3)`).
- **Several fields that vary together** are an `enum` with data-carrying variants, matched
  exhaustively with no `_` arm on your own enums. An enum never restates one you already have.
- **Domain services** (`<Aggregate>Manager`) hold `Arc<dyn Port>` fields and fix an order of steps.
  Stateless domain logic is a plain `pub fn`.
- **Methods take domain types**: no `String`, `i64`, `Duration` or timestamp in a domain or
  application signature, except an error that is text (§ *Errors*). The application service reads the
  clock and passes the time down.

## Ports

A port is a trait in `domain/ports.rs`, named for what the domain needs, `Send + Sync`, returning the
context's own error type and never a framework's. An async port held as `dyn` needs
`#[async_trait]`:

```rust
#[async_trait]
pub trait CoursesPort: Send + Sync {
    async fn get(&self, id: &CourseId) -> Result<Course, TrainingError>;
    async fn save(&self, course: &Course) -> Result<(), TrainingError>;
}
```

Only a domain or application service holds a port, and a manager never holds another manager.

When a new adapter does not fit a port's method, widen that method for every adapter, for example
with a struct the simpler ones use only part of. A sibling method that some adapters refuse is a
call that compiles and fails only when it runs.

## Errors

Return a typed error where the caller reacts differently to each case, and text (`String`) where the
error is only shown to the user. The signatures in this document show the typed case.

The typed error is one `thiserror` enum per context, in `domain/error.rs`, a variant per rule. Every
variant reports a status through the shared kernel's trait, and one place in the primary layer turns
that status into an HTTP code or an exit code:

```rust
pub enum DomainErrorStatus { NotFound, Conflict, Invalid, Unavailable }

pub trait DomainFailure: std::error::Error + Send + Sync + 'static {
    fn status(&self) -> DomainErrorStatus;
}
```

`Conflict` when retrying later may succeed, `Invalid` when the request itself is wrong,
`Unavailable` when a dependency did not answer, with its diagnostics in `#[source]`.

## Application layer

Load through a port, call one method, save, return the aggregate. An `if` that encodes a policy
belongs on the aggregate. The service returns `Result<T, <Context>Error>`, so a test calls it with
no framework.

## Adapters

- **Every entry point** (a route, a command, a job) takes the application services from one
  composition root and never builds its own. Two wirings of a use case drift apart.
- **A handler** maps its input with `to_domain()`, calls one application service and maps the
  result. Its shape checks do not replace the value objects' rules. Never serialise the aggregate.
- **Persistence** is `<Aggregate>Row`, with `from_domain` and `to_domain(self) -> Result<…>`, and
  `<Aggregate>Repository`, which implements the port and is named for it.
- **One aggregate is one transaction.** A transaction never spans two port calls; a use case
  that seems to need one has two aggregates modelled as one.
- **Translate the specific failure**: a unique violation becomes the variant it means, anything
  else `Unavailable` with its source, never `Invalid`.
- **An adapter maps and never computes.** A sum, a clamp or a first match is a domain function.
- **A migration that has run anywhere is never edited.**
- Look for OAuth, signing or retries in a maintained crate before writing them.
- **Reading the output of a program started with `spawn()` has a time limit too.** Clippy refuses only
  the calls that wait for the program.

## Tests

- Domain and application tests are plain `#[test]` in a `#[cfg(test)] mod tests` and boot nothing.
- Fake a port by hand, in memory, once per context.
- A fake proves the engine, not the program behind the port: a criterion about a real program needs a
  run against it.
- A test calls an action and compares with a named fixture:
  `assert_eq!(course().enroll(student())?, enrolled_course())`. An error test matches the variant.

## Rust idioms

- Iterator chains, not a `mut` accumulator; a `match` that returns a value, not one that assigns.
- **Only `ErrorKind::NotFound` means a file is absent.** `.ok()` and `unwrap_or_default()` also turn
  a denied permission into "no file". Return every other error, and never turn it into a skip.
- **A guard fails closed.** When it cannot read what it checks, it refuses.
- **A path built from an outside value is matched against its exact shape before anything is
  deleted through it.** An empty string or `..` turns the join into the parent folder.
- Clone an `Arc` to share a service, never an aggregate to please the borrow checker.
- `tokio::sync::Mutex` when the guard lives across an `.await`.
- Write no comment, `///`, `//!` and `// SAFETY:` included:
  `${CLAUDE_PLUGIN_ROOT}/skills/ddd-backend/references/comments.md`.

## Verifying

Use the project's `make` targets where it has them. Otherwise `cargo fmt --check`, the two clippy
passes in `references/build-checks.md` and `cargo test`, each read from its own captured exit
code, never from a pipeline. A new warning on a touched line is a defect of the change.
