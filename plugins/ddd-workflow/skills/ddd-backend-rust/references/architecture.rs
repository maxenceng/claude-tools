//! Which module of this crate may use which. It reads the source, so a rule holds where visibility
//! cannot: inside one crate, every module sees what is `pub(crate)` (dev-dependency: tempfile).
//!
//! A check that finds nothing to read, or cannot read a file, reports that as a problem.

mod rust_source;

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

use rust_source::{read, rust_files, tokens};

/// Each context, a module directly under `src/`, with the other contexts it may use.
const CONTEXTS: &[(&str, &[&str])] = &[("training", &["catalog"]), ("catalog", &[])];
/// Modules every context may use, and which use no context.
const SHARED: &[&str] = &["error"];
/// The modules that wire the contexts together, so they may use all of them.
const COMPOSITION: &[&str] = &["lib", "main", "bin"];
/// What no other context names, even one that may use the context.
const CLOSED: [&str; 4] = [
    "domain",
    "application",
    "infrastructure::primary",
    "infrastructure::secondary",
];
/// What a `domain` module never names: every framework, serialisation and database crate in use.
/// Leave it empty only when no context has a `domain` module.
const FORBIDDEN_IN_DOMAIN: &[&str] = &["serde", "sqlx", "axum"];

/// The `.rs` files of each module directly under `src`: `x.rs`, the folder `x/`, or both.
fn modules(src: &Path) -> Result<BTreeMap<String, Vec<PathBuf>>, String> {
    let mut modules: BTreeMap<String, Vec<PathBuf>> = BTreeMap::new();
    for file in rust_files(src)? {
        let inside = file.strip_prefix(src).unwrap_or(&file);
        let top = Path::new(inside.iter().next().unwrap_or_default());
        let name = top.file_stem().unwrap_or_default().to_string_lossy();
        modules.entry(name.into_owned()).or_default().push(file);
    }
    if modules.is_empty() {
        return Err(format!("no .rs file in {}", src.display()));
    }
    Ok(modules)
}

/// Every path of the source, a group written out: `a::{b, c::d as e}` is `a::b` and `a::c::d as`.
fn paths(tokens: &[String]) -> Vec<Vec<&str>> {
    let mut paths = Vec::new();
    // One entry for each open brace: the path before it, empty for a block.
    let mut groups: Vec<Vec<&str>> = Vec::new();
    let mut path: Vec<&str> = Vec::new();
    let mut previous = "";
    for token in tokens.iter().map(String::as_str) {
        let after_colons = previous == "::";
        if token == "{" {
            // The first item starts from the path before the brace.
            groups.push(if after_colons {
                path.clone()
            } else {
                Vec::new()
            });
            path = groups.last().cloned().unwrap_or_default();
        } else if token.starts_with(|c: char| c.is_alphanumeric() || c == '_') {
            if !after_colons && previous != "{" && previous != "," && token != "as" {
                paths.push(std::mem::take(&mut path));
            }
            path.push(token);
        } else if token == "*" && after_colons {
            path.push(token);
        } else if token != "::" {
            paths.push(std::mem::take(&mut path));
            if token == "}" {
                groups.pop();
            } else if token == "," {
                path = groups.last().cloned().unwrap_or_default();
            }
        }
        previous = token;
    }
    paths.push(path);
    paths
}

/// What follows `context` in a path that uses it: `x` for `crate::context::x` and `context::x`. A
/// path of another crate, such as `std::context`, does not use it.
fn within<'a>(path: &'a [&'a str], context: &'a str) -> Option<&'a [&'a str]> {
    let start = path
        .iter()
        .take_while(|part| matches!(**part, "crate" | "super"))
        .count();
    let rest = path[start..].strip_prefix(&[context])?;
    // Alone, the name is a variable or the like.
    if start == 0 && matches!(rest.first(), None | Some(&"as")) {
        return None;
    }
    Some(rest.strip_prefix(&["self"]).unwrap_or(rest))
}

/// Whether the use of a context, given what follows its name, keeps from view what it reaches: a
/// rename, a `*`, or `infrastructure` itself, which has open and closed layers.
fn is_hidden(after: &[&str]) -> bool {
    match after {
        ["infrastructure"] | ["infrastructure", "self", ..] => true,
        ["infrastructure", rest @ ..] | rest => matches!(rest.first(), Some(&"as" | &"*")),
    }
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
            let tokens = match read(file) {
                Ok(text) => tokens(&text),
                Err(problem) => {
                    problems.push(problem);
                    continue;
                }
            };
            let paths = paths(&tokens);
            for other in listed.iter().copied().filter(|other| *other != module) {
                let uses: Vec<&[&str]> = paths
                    .iter()
                    .filter_map(|path| within(path, other))
                    .collect();
                let file = file.display();
                if !uses.is_empty() && !allowed.contains(&other) {
                    problems.push(format!("{file} uses `{other}`, which `{module}` may not"));
                } else if !shared.contains(&other) {
                    if uses.iter().any(|path| is_hidden(path)) {
                        problems.push(format!(
                            "{file} hides what it uses of `{other}`: import that by name"
                        ));
                    }
                    let is_used = |closed: &str| {
                        uses.iter().any(|path| {
                            (path.join("::") + "::").starts_with(&format!("{closed}::"))
                        })
                    };
                    if let Some(closed) = CLOSED.into_iter().find(|closed| is_used(closed)) {
                        problems.push(format!("{file} reaches into `{other}::{closed}`"));
                    }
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
        .flat_map(|file| match read(file) {
            Err(problem) => vec![problem],
            Ok(text) => {
                let mut code = tokens(&text);
                code.retain(|token| !token.starts_with('"'));
                let code = code.concat();
                forbidden
                    .iter()
                    .filter(|name| code.contains(**name))
                    .map(|name| format!("{} uses `{name}`", file.display()))
                    .collect()
            }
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
    use std::fs;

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
    fn right_code_passes() {
        for (path, text) in [
            ("lib.rs", "use a::domain::X;"),
            ("templates/page.html", "a::x"),
            (
                "a/x.rs",
                "use crate::{b::{published::Id}, a::domain::Course};",
            ),
            ("a/x.rs", "use crate::b::{self, published};"),
            (
                "a/x.rs",
                "use crate::b::infrastructure::{query::Q, command};",
            ),
            ("b/x.rs", "use std::a::Thing;\nuse std::{fmt, a};"),
            ("b/x.rs", "fn f(a: u32) -> u32 { a } // a::x\n/* a::x */"),
            (
                "b/x.rs",
                "const A: &str = \"a::x\"; const B: &str = r#\"\" a::x\"#;",
            ),
            (
                "b/x.rs",
                "const Q: char = '\"'; fn f<'a>(x: &'a str) -> &'a str { x }",
            ),
            ("a/domain/x.rs", "// serde\nconst A: &str = \"serde\";"),
        ] {
            assert_eq!(problems_with(path, text), Vec::<String>::new(), "{text}");
        }
    }

    #[test]
    fn each_violation_is_the_one_problem() {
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
            (
                "a/x.rs",
                "use crate::b::{domain, published};",
                "into `b::domain`",
            ),
            (
                "a/x.rs",
                "use crate::{kernel, b::{published::Id, domain}};",
                "into `b::domain`",
            ),
            (
                "a/x.rs",
                "use crate::b;\nfn f() { b::infrastructure::secondary::go() }",
                "into `b::infrastructure::secondary`",
            ),
            (
                "a/x.rs",
                "use crate::b as other;",
                "hides what it uses of `b`",
            ),
            (
                "a/x.rs",
                "use crate::{kernel, b as other};",
                "hides what it uses of `b`",
            ),
            (
                "b/x.rs",
                "fn f() { let q = '\\''; super::super::a::go(q) }",
                "uses `a`",
            ),
            (
                "a/x.rs",
                "use crate::b::infrastructure;",
                "hides what it uses of `b`",
            ),
            (
                "a/x.rs",
                "use crate::b::infrastructure as c;",
                "hides what it uses of `b`",
            ),
            (
                "a/x.rs",
                "use crate::b::infrastructure::{self};",
                "hides what it uses of `b`",
            ),
            (
                "a/x.rs",
                "use crate::b::infrastructure::*;",
                "hides what it uses of `b`",
            ),
            ("a/x.rs", "use crate::b::*;", "hides what it uses of `b`"),
            (
                "a/x.rs",
                "use crate::b::{self as other};",
                "hides what it uses of `b`",
            ),
            ("b/x.rs", "fn f(x: u32) { x as crate::a::T }", "uses `a`"),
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
