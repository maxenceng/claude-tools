# The architecture test

One crate cannot keep its domain free of a framework with visibility alone, so
`tests/architecture.rs` reads the source and fails on it. List every framework, serialisation and
database crate the project uses:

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
domain into its own workspace crate that does not depend on the framework. The compiler
then enforces the rule and the test is no longer needed for that context. Record the move
in an ADR.
