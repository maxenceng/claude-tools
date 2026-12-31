//! Rules on the source files of a Cargo project, one crate or a workspace: no file is too long, every
//! file is part of the build, and no crate depends on `mockall`.
//!
//! Each check takes the project root and returns what is wrong; one that finds nothing to read, or
//! cannot read a file, is itself wrong.

mod rust_source;

use std::collections::BTreeSet;
use std::fs;
use std::path::{Component, Path, PathBuf};

use rust_source::{read, rust_files, tokens};

const MAX_LINES: usize = 1000;
const BANNED_CRATE: &str = "mockall";
/// Folders of a crate whose files are compiled without a `mod` line: by a macro, a build script, or
/// a test that runs the compiler on them.
const LOADED_WITHOUT_MOD: &[&str] = &[];

/// Every `.rs` file of the project; the problem, when there is none.
fn sources(root: &Path) -> Result<Vec<PathBuf>, String> {
    // With no `..` left in it, a file is spelled the same whether listed or named by a `#[path]`.
    let root = fs::canonicalize(root)
        .map_err(|err| format!("{} cannot be read: {err}", root.display()))?;
    let files = rust_files(&root)?;
    if files.is_empty() {
        return Err(format!("no .rs file in {}", root.display()));
    }
    Ok(files)
}

/// The files of more than [`MAX_LINES`] lines.
fn long_files(root: &Path) -> Vec<String> {
    let check = |path: PathBuf| match read(&path) {
        Err(problem) => Some(problem),
        Ok(text) => {
            let (path, lines) = (path.display(), text.lines().count());
            (lines > MAX_LINES).then(|| {
                format!(
                    "{path} has {lines} lines, over {MAX_LINES}: split it by concern into modules"
                )
            })
        }
    };
    match sources(root) {
        Ok(files) => files.into_iter().filter_map(check).collect(),
        Err(problem) => vec![problem],
    }
}

/// The files that no `mod` line reaches from a crate root, which the compiler drops without a word,
/// their tests included.
fn unbuilt_files(root: &Path) -> Vec<String> {
    let files = match sources(root) {
        Ok(files) => files,
        Err(problem) => return vec![problem],
    };
    let mut problems = Vec::new();
    let mut reached = BTreeSet::new();
    // Each with whether its child modules are looked for beside it, as for `mod.rs`.
    let mut queue: Vec<(PathBuf, bool)> = Vec::new();
    for file in &files {
        if is_crate_root(file) {
            queue.push((file.clone(), true));
        } else if LOADED_WITHOUT_MOD
            .iter()
            .any(|folder| in_crate(file).starts_with(folder))
        {
            queue.push((file.clone(), false));
        }
    }
    while let Some((file, is_mod_rs)) = queue.pop() {
        if reached.insert(file.clone()) {
            match read(&file) {
                Ok(text) => queue.extend(modules(&file, is_mod_rs, &text)),
                Err(problem) => problems.push(problem),
            }
        }
    }
    let lost = files.iter().filter(|file| !reached.contains(*file));
    problems.extend(lost.map(|file| {
        format!(
            "{} is not part of the build: no `mod` line leads to it. Add the line to its parent module, or delete the file",
            file.display()
        )
    }));
    problems
}

/// `file` from the folder of its crate, the nearest one with a `Cargo.toml`.
fn in_crate(file: &Path) -> &Path {
    let crate_dir = file
        .ancestors()
        .skip(1)
        .find(|dir| dir.join("Cargo.toml").is_file());
    crate_dir
        .and_then(|dir| file.strip_prefix(dir).ok())
        .unwrap_or(file)
}

/// Whether Cargo builds `file` as a crate of its own, without being told to in the manifest.
fn is_crate_root(file: &Path) -> bool {
    let parts: Vec<&str> = in_crate(file)
        .iter()
        .filter_map(|part| part.to_str())
        .collect();
    matches!(
        parts.as_slice(),
        ["build.rs"]
            | ["src", "lib.rs" | "main.rs"]
            | ["src", "bin", _]
            | ["src", "bin", _, "main.rs"]
            | ["tests" | "examples" | "benches", _]
            | ["tests" | "examples" | "benches", _, "main.rs"]
    )
}

/// The files the `mod x;` lines of `file` load, each with whether it is read as a `mod.rs`.
fn modules(file: &Path, is_mod_rs: bool, text: &str) -> Vec<(PathBuf, bool)> {
    let beside = file.parent().unwrap_or(Path::new(""));
    let own = if is_mod_rs {
        beside.to_owned()
    } else {
        file.with_extension("")
    };
    let tokens = tokens(text);
    let tokens: Vec<&str> = tokens.iter().map(String::as_str).collect();
    let mut found = Vec::new();
    // One entry for each open brace: the folder of the inline module it opens, if it opens one.
    let mut braces: Vec<Option<PathBuf>> = Vec::new();
    // The `path` attributes ahead of the next module, each with whether it always holds: one in a
    // `cfg_attr` may not, so the usual places count beside it.
    let mut path_attributes: Vec<(&str, bool)> = Vec::new();
    let mut at = 0;
    while at < tokens.len() {
        match &tokens[at..] {
            ["path", "=", value, ..] if value.starts_with('"') => {
                path_attributes.push((&value[1..], tokens[..at].ends_with(&["#", "["])));
                at += 2;
            }
            ["mod", name, end @ (";" | "{"), ..] => {
                let inline = braces.iter().rev().flatten().next();
                let folder = inline.unwrap_or(&own);
                // A `#[path]` outside every inline module starts from the file's own folder.
                let start = inline.map_or(beside, PathBuf::as_path);
                let mut always = None;
                for (path, holds) in path_attributes.drain(..) {
                    let path = normal(&start.join(path));
                    if holds {
                        always = Some(path);
                    } else if *end == ";" && path.symlink_metadata().is_ok() {
                        // Another platform's file may be absent here.
                        found.push((path, true));
                    }
                }
                if *end == "{" {
                    braces.push(Some(always.unwrap_or_else(|| folder.join(name))));
                } else if let Some(path) = always {
                    found.push((path, true));
                } else {
                    // Neither is there when the crate does not compile, or a `cfg_attr` names the file.
                    let plain = (folder.join(format!("{name}.rs")), false);
                    let nested = (folder.join(name).join("mod.rs"), true);
                    let is_there = |(path, _): &(PathBuf, bool)| path.symlink_metadata().is_ok();
                    found.extend([plain, nested].into_iter().find(is_there));
                }
                at += 2;
            }
            [end @ ("{" | "}" | ";"), ..] => {
                path_attributes.clear();
                match *end {
                    "{" => braces.push(None),
                    "}" => drop(braces.pop()),
                    _ => {}
                }
            }
            _ => {}
        }
        at += 1;
    }
    found
}

/// `path` with its `.` and `..` resolved by name.
fn normal(path: &Path) -> PathBuf {
    let mut out = PathBuf::new();
    for part in path.components() {
        match part {
            Component::CurDir => {}
            Component::ParentDir => drop(out.pop()),
            part => out.push(part),
        }
    }
    out
}

/// The crates of the project that depend on [`BANNED_CRATE`] themselves, read from `Cargo.lock`: a
/// package with no `source` is one of the project's, and its `dependencies` hold its renamed, dev,
/// build and target-specific ones too. `--locked` builds keep the file current.
fn mockall_users(root: &Path) -> Vec<String> {
    let lock = match read(&root.join("Cargo.lock")) {
        Ok(lock) => lock,
        Err(problem) => return vec![problem],
    };
    let own: Vec<&str> = lock
        .split("[[package]]")
        .skip(1)
        // The last one is followed by other tables, such as `[[patch.unused]]`.
        .map(|package| package.split("\n[").next().unwrap_or(package))
        .filter(|package| !package.contains("\nsource = "))
        .collect();
    if own.is_empty() {
        return vec!["Cargo.lock names no crate of this project".to_owned()];
    }
    own.into_iter()
        .filter(|package| {
            let dependencies = package.split("\ndependencies = [").nth(1).unwrap_or_default();
            let mut names = dependencies.split('"').skip(1).step_by(2);
            names.any(|name| name.split(' ').next() == Some(BANNED_CRATE))
        })
        .map(|package| {
            let name = package.split('"').nth(1).unwrap_or("?");
            format!("`{name}` depends on {BANNED_CRATE}: remove it, and fake the port by hand, in memory")
        })
        .collect()
}

/// The folder of the workspace this crate is in, or of the crate when it is in none.
fn project_root() -> &'static Path {
    let own = Path::new(env!("CARGO_MANIFEST_DIR"));
    let is_workspace = |dir: &&Path| {
        read(&dir.join("Cargo.toml")).is_ok_and(|manifest| {
            manifest.contains("\n[workspace") || manifest.starts_with("[workspace")
        })
    };
    own.ancestors().find(is_workspace).unwrap_or(own)
}

fn assert_none(problems: &[String]) {
    assert!(problems.is_empty(), "\n{}", problems.join("\n"));
}

#[test]
fn no_rust_file_is_too_long() {
    assert_none(&long_files(project_root()));
}

#[test]
fn every_rust_file_is_part_of_the_build() {
    assert_none(&unbuilt_files(project_root()));
}

#[test]
fn no_crate_depends_on_mockall() {
    assert_none(&mockall_users(project_root()));
}

/// The checks themselves, on throwaway projects.
mod the_checks {
    use super::*;

    /// A crate at the root and one in `crates/a`, holding these `(path, contents)` files.
    fn tree(files: &[(&str, &str)]) -> tempfile::TempDir {
        let root = tempfile::tempdir().expect("a temp dir");
        for (path, contents) in [("Cargo.toml", ""), ("crates/a/Cargo.toml", "")]
            .iter()
            .chain(files)
        {
            let path = root.path().join(path);
            fs::create_dir_all(path.parent().expect("a parent")).expect("create dirs");
            fs::write(path, contents).expect("write a file");
        }
        root
    }

    /// That the problems are one for each of `expected`, and contain it.
    fn assert_problems(problems: &[String], expected: &[&str]) {
        assert_eq!(problems.len(), expected.len(), "{problems:#?}");
        for (problem, expected) in problems.iter().zip(expected) {
            assert!(problem.contains(expected), "not `{expected}`: {problem}");
        }
    }

    #[test]
    fn one_line_over_the_limit_is_a_problem() {
        let at_limit = "//\n".repeat(MAX_LINES);
        let root = tree(&[
            ("src/lib.rs", &at_limit),
            ("target/debug/generated.rs", &format!("{at_limit}//\n")),
            ("crates/a/src/lib.rs", &format!("{at_limit}//\n")),
            (
                "crates/a/src/target/unterminated.rs",
                &format!("{at_limit}//"),
            ),
        ]);

        let expected = ["lib.rs has 1001 lines", "unterminated.rs has 1001 lines"];
        assert_problems(&long_files(root.path()), &expected);
    }

    #[test]
    fn a_file_no_mod_line_reaches_is_a_problem() {
        let root = tree(&[
            (
                "src/lib.rs",
                "// mod lost;\n/* outer /* inner */ mod lost; */\nconst A: &str = \"\\\" mod lost;\";\n\
                 const B: &str = r#\"\" mod lost;\"#; const C: char = '\"'; fn f<'a>(_: &'a str) {}",
            ),
            ("src/lost.rs", ""),
            ("crates/a/scripts/gen.rs", ""),
        ]);

        let expected = [
            "gen.rs is not part of the build",
            "lost.rs is not part of the build",
        ];
        assert_problems(&unbuilt_files(root.path()), &expected);
    }

    #[test]
    fn modules_are_found_where_rustc_looks_for_them() {
        let root = tree(&[
            ("build.rs", ""),
            ("src/main.rs", ""),
            ("src/bin/one.rs", ""),
            ("src/bin/two/main.rs", "mod part;"),
            ("src/bin/two/part.rs", ""),
            ("examples/e.rs", ""),
            ("crates/a/tests/t.rs", "mod support;"),
            ("crates/a/tests/support/mod.rs", "mod rig;"),
            ("crates/a/tests/support/rig.rs", ""),
            (
                "src/lib.rs",
                "pub(crate) mod plain; mod r#type;\n#[path = \"else/renamed.rs\"]\n#[cfg(unix)]\nmod moved;\n\
                 mod inline { mod nested; #[path = \"other.rs\"] mod second; }\n\
                 #[cfg_attr(unix, path = \"unix.rs\")]\n#[cfg_attr(windows, path = \"windows.rs\")]\nmod imp;\n\
                 #[cfg_attr(windows, path = \"absent.rs\")]\nmod usual;",
            ),
            (
                "src/plain.rs",
                "mod child; #[path = \"beside.rs\"] mod beside; mod block { mod deep; }",
            ),
            ("src/plain/child.rs", ""),
            ("src/plain/block/deep.rs", ""),
            ("src/beside.rs", "mod after_path;"),
            ("src/after_path.rs", ""),
            ("src/type.rs", ""),
            ("src/else/renamed.rs", ""),
            ("src/inline/nested.rs", ""),
            ("src/inline/other.rs", ""),
            ("src/unix.rs", ""),
            ("src/windows.rs", ""),
            ("src/usual.rs", ""),
        ]);

        assert_none(&unbuilt_files(&root.path().join("crates/..")));
    }

    #[test]
    fn only_a_crate_of_the_project_may_not_depend_on_mockall() {
        let lock = "version = 4\n\n[[package]]\nname = \"b\"\nsource = \"registry+x\"\ndependencies = [\n \"mockall\",\n]\n\n\
                    [[package]]\nname = \"c\"\ndependencies = [\n \"b\",\n \"mockall_like\",\n]\n\n\
                    [[package]]\nname = \"a\"\ndependencies = [\n \"b\",\n \"mockall 0.13.0\",\n]\n\n\
                    [[patch.unused]]\nname = \"d\"\nsource = \"git+x\"\n";
        let root = tree(&[("Cargo.lock", lock)]);

        assert_problems(&mockall_users(root.path()), &["`a` depends on mockall"]);
    }

    #[test]
    fn nothing_to_read_is_a_problem() {
        let empty = tree(&[("Cargo.lock", "version = 4\n")]);
        for root in [empty.path(), &empty.path().join("missing")] {
            for problems in [long_files(root), unbuilt_files(root), mockall_users(root)] {
                assert_eq!(problems.len(), 1, "{problems:#?}");
            }
        }
    }

    #[test]
    fn a_file_that_cannot_be_read_is_a_problem() {
        let root = tree(&[("src/lib.rs", "mod bad;")]);
        for file in ["src/bad.rs", "Cargo.lock"] {
            fs::write(root.path().join(file), [0xff]).expect("write a file that is not text");
        }
        for problems in [
            long_files(root.path()),
            unbuilt_files(root.path()),
            mockall_users(root.path()),
        ] {
            assert_problems(&problems, &["cannot be read"]);
        }
    }
}
