# The architecture test

One crate cannot keep its contexts apart, or its domain free of a framework, with visibility alone,
so `tests/architecture.rs` reads the source and fails on it. Copy `architecture.rs`, beside this file,
into `tests/`, with `tempfile` as a dev-dependency, and fill in its tables:

```rust
const CONTEXTS: &[(&str, &[&str])] = &[("training", &["catalog"]), ("catalog", &[])];
const SHARED: &[&str] = &["error"];
const COMPOSITION: &[&str] = &["lib", "main", "bin"];
const FORBIDDEN_IN_DOMAIN: &[&str] = &["serde", "sqlx", "axum"];
```

- **`CONTEXTS`** says which context may use which. A context is a folder or a file directly under
  `src/`, with or without layers inside. One that is not listed fails, and so does an entry with no
  source.
- **No context names another's `domain` or `application`**, even one it may use.
- **`FORBIDDEN_IN_DOMAIN`** lists every framework, serialisation and database crate the project uses.
  It applies to every `domain` module, and fails when there is none.

It reads text, not types. It misses a context renamed inside braces (`use crate::{catalog as c}`),
and it takes a submodule that has another context's name for that context.

Before you trust either rule, break it on purpose and watch the test go red. A rule that has never
failed proves nothing.

A scan that enforces a rule on test code has to read every place the project keeps tests:
`tests/` trees, `src/**/tests.rs` and `tests/` modules, and whole-file test modules such as
`*_tests.rs`. List the namings the project actually uses (`git ls-files '*test*'`) before you
write the filter. In one project, review found a scan that read only the first two and missed
the third.

When one context's domain grows big enough that a substring check gets noisy, move that
domain into its own workspace crate that does not depend on the framework. The compiler
then enforces the rule and the test is no longer needed for that context. Record the move
in an ADR.
