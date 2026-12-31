//! Which module of this crate may use which. It reads the source, so a rule holds where visibility
//! cannot: inside one crate, every module sees what is `pub(crate)` (dev-dependency: tempfile).
//!
//! A check that finds nothing to read, or cannot read a file, reports that as a problem.

use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};

/// Each context, a module directly under `src/`, with the other contexts it may use.
const CONTEXTS: &[(&str, &[&str])] = &[("training", &["catalog"]), ("catalog", &[])];
/// Modules every context may use, and which use no context.
const SHARED: &[&str] = &["error"];
/// The modules that wire the contexts together, so they may use all of them.
const COMPOSITION: &[&str] = &["lib", "main", "bin"];
/// The layers of a context that no other context names, for contexts that have layers.
const CLOSED: [&str; 2] = ["domain", "application"];
/// What a `domain` module never names: every framework, serialisation and database crate in use.
/// Leave it empty only when no context has a `domain` module.
const FORBIDDEN_IN_DOMAIN: &[&str] = &["serde", "sqlx", "axum"];

/// The `.rs` files of each module directly under `src`: `x.rs`, the folder `x/`, or both.
fn modules(src: &Path) -> Result<BTreeMap<String, Vec<PathBuf>>, String> {
    let mut modules: BTreeMap<String, Vec<PathBuf>> = BTreeMap::new();
    for path in entries(src)? {
        if path.is_dir() || is_rust(&path) {
            let name = path.file_stem().unwrap_or_default().to_string_lossy();
            collect(&path, modules.entry(name.into_owned()).or_default())?;
        }
    }
    match modules.iter().find(|(_, files)| files.is_empty()) {
        Some((name, _)) => Err(format!("no .rs file in {}", src.join(name).display())),
        None if modules.is_empty() => Err(format!("no .rs file in {}", src.display())),
        None => Ok(modules),
    }
}

fn entries(dir: &Path) -> Result<Vec<PathBuf>, String> {
    let cannot = |err: std::io::Error| format!("{} cannot be read: {err}", dir.display());
    fs::read_dir(dir)
        .map_err(cannot)?
        .map(|entry| entry.map(|entry| entry.path()).map_err(cannot))
        .collect()
}

fn is_rust(path: &Path) -> bool {
    path.extension().is_some_and(|extension| extension == "rs")
}

/// Adds `path`, or the `.rs` files under it, to `files`.
fn collect(path: &Path, files: &mut Vec<PathBuf>) -> Result<(), String> {
    if path.is_dir() {
        for entry in entries(path)? {
            collect(&entry, files)?;
        }
    } else if is_rust(path) {
        files.push(path.to_owned());
    }
    Ok(())
}

/// The code of a file, without its comment lines: a comment may name any context.
fn code(path: &Path) -> Result<String, String> {
    let text = fs::read_to_string(path)
        .map_err(|err| format!("{} cannot be read: {err}", path.display()))?;
    let code = text
        .lines()
        .filter(|line| !line.trim_start().starts_with("//"));
    Ok(code.collect::<Vec<_>>().join("\n"))
}

/// What follows each use of `module` as a path: `module::…`, or `crate::module`.
fn uses<'a>(code: &'a str, module: &str) -> Vec<&'a str> {
    let is_word = |c: char| c.is_alphanumeric() || c == '_';
    code.match_indices(module)
        .map(|(at, _)| (&code[..at], &code[at + module.len()..]))
        .filter(|(before, after)| !before.ends_with(is_word) && !after.starts_with(is_word))
        .filter(|(before, after)| after.starts_with("::") || before.ends_with("crate::"))
        .map(|(_, after)| after)
        .collect()
}

/// The closed layer a path goes into, from what follows its context: `::domain::…` or
/// `::{domain::…}`.
fn closed_layer(after: &str) -> Option<&'static str> {
    let path = after.strip_prefix("::")?;
    let group = path
        .strip_prefix('{')
        .and_then(|group| group.split(';').next());
    CLOSED.into_iter().find(|layer| match group {
        Some(group) => !uses(group, layer).is_empty(),
        None => {
            path.split(|c: char| !c.is_alphanumeric() && c != '_')
                .next()
                == Some(*layer)
        }
    })
}

/// Every use of a context that `contexts` does not allow, and every module it does not list.
fn boundary_problems(src: &Path, contexts: &[(&str, &[&str])], shared: &[&str]) -> Vec<String> {
    let modules = match modules(src) {
        Ok(modules) => modules,
        Err(problem) => return vec![problem],
    };
    if contexts.is_empty() {
        return vec!["no context is listed, so nothing is checked".to_owned()];
    }
    let listed: Vec<&str> = contexts
        .iter()
        .map(|(name, _)| *name)
        .chain(shared.iter().copied())
        .collect();
    let mut problems: Vec<String> = listed
        .iter()
        .filter(|name| !modules.contains_key(**name))
        .map(|name| {
            format!(
                "`{name}` is listed, but {} has no such module",
                src.display()
            )
        })
        .collect();
    for (module, files) in &modules {
        let module = module.as_str();
        if COMPOSITION.contains(&module) {
            continue;
        }
        let allowed: Vec<&str> = match contexts.iter().find(|(name, _)| *name == module) {
            Some((_, used)) => used.iter().chain(shared).copied().collect(),
            None if shared.contains(&module) => shared.to_vec(),
            None => {
                problems.push(format!("`{module}` is not listed: say what it may use"));
                continue;
            }
        };
        for file in files {
            let code = match code(file) {
                Ok(code) => code,
                Err(problem) => {
                    problems.push(problem);
                    continue;
                }
            };
            for other in listed.iter().copied().filter(|other| *other != module) {
                let uses = uses(&code, other);
                if !uses.is_empty() && !allowed.contains(&other) {
                    problems.push(format!(
                        "{} uses `{other}`, which `{module}` may not",
                        file.display()
                    ));
                } else if !shared.contains(&other)
                    && let Some(layer) = uses.into_iter().find_map(closed_layer)
                {
                    problems.push(format!(
                        "{} reaches into `{other}::{layer}`",
                        file.display()
                    ));
                }
            }
        }
    }
    problems
}

/// Every `domain` module that names one of `forbidden`.
fn domain_problems(src: &Path, forbidden: &[&str]) -> Vec<String> {
    let modules = match modules(src) {
        Ok(modules) => modules,
        Err(problem) => return vec![problem],
    };
    let is_domain = |file: &&PathBuf| {
        file.strip_prefix(src).is_ok_and(|file| {
            file.iter()
                .any(|part| part == "domain" || part == "domain.rs")
        })
    };
    let files: Vec<&PathBuf> = modules.values().flatten().filter(is_domain).collect();
    if files.is_empty() && !forbidden.is_empty() {
        return vec![format!(
            "no `domain` module in {}, so nothing is checked",
            src.display()
        )];
    }
    files
        .into_iter()
        .flat_map(|file| match code(file) {
            Err(problem) => vec![problem],
            Ok(code) => forbidden
                .iter()
                .filter(|name| code.contains(**name))
                .map(|name| format!("{} uses `{name}`", file.display()))
                .collect(),
        })
        .collect()
}

fn src() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("src")
}

#[test]
fn a_context_uses_only_what_the_table_allows() {
    let problems = boundary_problems(&src(), CONTEXTS, SHARED);
    assert!(problems.is_empty(), "\n{}", problems.join("\n"));
}

#[test]
fn the_domain_names_no_framework() {
    let problems = domain_problems(&src(), FORBIDDEN_IN_DOMAIN);
    assert!(problems.is_empty(), "\n{}", problems.join("\n"));
}

/// The checks themselves, on throwaway trees: `a` may use `b`, and `kernel` is shared.
mod the_checks {
    use super::*;

    const TABLE: &[(&str, &[&str])] = &[("a", &["b"]), ("b", &[])];

    /// The problems of a tree that passes, once `path` holds `text`.
    fn problems_with(path: &str, text: &str) -> Vec<String> {
        let root = tempfile::tempdir().expect("a temp dir");
        for (path, text) in [
            ("lib.rs", "mod a; mod b; mod kernel;"),
            (
                "a/mod.rs",
                "// not b::domain\nuse crate::b::published::Id;\nuse crate::kernel;",
            ),
            ("a/domain/mod.rs", ""),
            ("b.rs", "pub mod published;"),
            ("b/published.rs", "pub struct Id;"),
            ("kernel.rs", ""),
            (path, text),
        ] {
            let path = root.path().join(path);
            fs::create_dir_all(path.parent().expect("a parent")).expect("create dirs");
            fs::write(path, text).expect("write a file");
        }
        let mut problems = boundary_problems(root.path(), TABLE, &["kernel"]);
        problems.extend(domain_problems(root.path(), &["serde"]));
        problems
    }

    #[test]
    fn each_violation_is_the_one_problem() {
        assert_eq!(
            problems_with("lib.rs", "use a::domain::X;"),
            Vec::<String>::new()
        );
        for (path, text, problem) in [
            ("b/x.rs", "use crate::a::published::Id;", "uses `a`"),
            (
                "b/x.rs",
                "use crate::{a, kernel};\nfn f() { a::go() }",
                "uses `a`",
            ),
            ("b/x.rs", "use crate::a as other;", "uses `a`"),
            ("kernel.rs", "use crate::b::published::Id;", "uses `b`"),
            ("a/x.rs", "use crate::b::domain::Thing;", "into `b::domain`"),
            (
                "a/x.rs",
                "use crate::b::{published::Id, application::Go};",
                "into `b::application`",
            ),
            ("a/domain/x.rs", "use serde::Serialize;", "uses `serde`"),
            ("c/mod.rs", "", "`c` is not listed"),
        ] {
            let problems = problems_with(path, text);
            assert_eq!(problems.len(), 1, "{text}: {problems:#?}");
            assert!(problems[0].contains(problem), "{text}: {problems:#?}");
        }
    }

    #[test]
    fn nothing_to_read_is_a_problem() {
        let empty = tempfile::tempdir().expect("a temp dir");
        for src in [empty.path(), &empty.path().join("missing")] {
            assert_ne!(boundary_problems(src, TABLE, &[]), Vec::<String>::new());
            assert_ne!(domain_problems(src, &["serde"]), Vec::<String>::new());
        }
        fs::write(empty.path().join("lib.rs"), "").expect("write a file");
        assert_eq!(
            boundary_problems(empty.path(), TABLE, &[]).len(),
            TABLE.len()
        );
        assert_eq!(boundary_problems(empty.path(), &[], &[]).len(), 1);
        assert_eq!(domain_problems(empty.path(), &["serde"]).len(), 1);
    }

    #[test]
    fn a_file_that_cannot_be_read_is_a_problem() {
        let root = tempfile::tempdir().expect("a temp dir");
        let domain = root.path().join("a/domain");
        fs::create_dir_all(&domain).expect("create dirs");
        fs::write(domain.join("x.rs"), [0xff]).expect("write a file that is not text");
        for problems in [
            boundary_problems(root.path(), &[("a", &[])], &[]),
            domain_problems(root.path(), &["serde"]),
        ] {
            assert_eq!(problems.len(), 1, "{problems:#?}");
            assert!(problems[0].contains("cannot be read"), "{problems:#?}");
        }
    }
}
