# The build checks

These checks hold the rules below, so the skill does not repeat them. A project that lacks one adds
it before new code relies on it.

| The build fails on | Held by |
|---|---|
| `unwrap`, `expect` or `panic!` outside tests | clippy |
| `output`, `status`, `wait` or `wait_with_output` on an external program, which wait with no time limit | clippy, `disallowed-methods` |
| a Rust file over 1000 lines: split it by concern | `tests/source_files.rs` |
| a Rust file no `mod` line reaches, which the compiler drops without a word, tests included | `tests/source_files.rs` |
| a dependency on `mockall`: fake the port by hand | `tests/source_files.rs` |
| a context using one it may not, or a layer another context keeps to itself, or a framework in the domain | `tests/architecture.rs`, see `architecture-test.md` |

Before you trust a check, break its rule on purpose and watch it fail.

## Clippy

In the root `Cargo.toml` (`[lints.rust]` and `[lints.clippy]` in a project of one crate):

```toml
[workspace.lints.rust]
unsafe_code = "deny"

[workspace.lints.clippy]
dbg_macro = "deny"
todo = "deny"
unwrap_used = "warn"
expect_used = "warn"
panic = "warn"
disallowed_methods = "warn"
```

In a workspace, every member's `Cargo.toml` also needs this. A member without it is not checked,
and nothing says so:

```toml
[lints]
workspace = true
```

`clippy.toml`, at the root:

```toml
disallowed-methods = [
    { path = "std::process::Command::output", reason = "waits forever; use `capped::output` with a time limit" },
    { path = "std::process::Command::status", reason = "waits forever; use `capped::output` with a time limit" },
    { path = "std::process::Child::wait", reason = "waits forever; poll `try_wait` up to a deadline" },
    { path = "std::process::Child::wait_with_output", reason = "waits forever; use `capped::output` with a time limit" },
    { path = "tokio::process::Command::output", reason = "waits forever; use the helper with a time limit" },
    { path = "tokio::process::Command::status", reason = "waits forever; use the helper with a time limit" },
    { path = "tokio::process::Child::wait", reason = "waits forever; use the helper with a time limit" },
    { path = "tokio::process::Child::wait_with_output", reason = "waits forever; use the helper with a time limit" },
]
```

Leave the `tokio` lines out when the project has `tokio` without its `process` feature: clippy warns
that it cannot find them. Without `tokio` they do nothing. With it, the helper is a function
that awaits the call inside `tokio::time::timeout`, on a command set to `kill_on_drop(true)`, and
carries the `#[expect]` below.

Clippy runs twice, because its `allow-*-in-tests` settings miss a helper function in `tests/`, and
`disallowed_methods` has none. `TEST_ALLOWS` is what a test may do and shipped code may not; an example is
shipped code, as people copy it:

```make
TEST_ALLOWS := -A clippy::unwrap_used -A clippy::expect_used -A clippy::panic -A clippy::disallowed_methods

lint: ## Fail on a format diff or a clippy warning
	cargo fmt --all --check
	cargo clippy --workspace --lib --bins --examples --locked -- -D warnings
	cargo clippy --workspace --all-targets --locked -- -D warnings $(TEST_ALLOWS)
```

- Leave out `--lib` when no crate has a library: Cargo refuses it.
- `capped.rs`, beside this file, is the bounded call `clippy.toml` names. Copy it into the crate that
  runs programs. It answers `TimedOut` too when a program it started keeps the output open after it ended. A
  command that ends just inside the limit still gets a moment (`DRAIN_GRACE`) to have its output read.
  Each reader thread is left to end by itself when the last holder of the pipe does. By then nobody may be
  listening, so the result of its `send` is ignored.
- A call that cannot wait long, such as a `wait` on a child already killed, carries
  `#[expect(clippy::disallowed_methods, reason = "...")]`. Unlike an `allow`, it fails once the call
  is gone.
- A dev-only testkit crate is compiled by the first pass, so its `lib.rs` opens with
  `#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::disallowed_methods, reason = "...")]`.
- `clippy::panic` does not see `assert!` or `unreachable!`.

## Source files

Copy `source_files.rs` and the folder `rust_source/`, beside this file, into `tests/` of one crate, with
`tempfile` as a dev-dependency. It finds the workspace the crate is in and reads every crate below it.
Have `rust_files` skip a folder of vendored crates.

It follows `mod` lines from the crate roots Cargo finds by itself. A `[[bin]]` with its own `path`, or a
file that only an `include!` names, is reported as not built. A crate missing from the workspace's `members` is not reported. List in `LOADED_WITHOUT_MOD` a folder whose
files a macro loads, or that holds fuzz targets or compile-fail cases (`tests/ui`).

A `mod` line inside a `cfg_attr` path, or for another platform, may name a file that is not there, and that is
not reported. The `mockall` check reads `Cargo.lock`, which also lists renamed, dev, build and
target-specific dependencies; build with `--locked` so the file is current. The last package
is cut at the next table, such as `[[patch.unused]]`. The root is canonicalised, so that a file is spelled the
same whether it is listed or named by a `#[path]`.
