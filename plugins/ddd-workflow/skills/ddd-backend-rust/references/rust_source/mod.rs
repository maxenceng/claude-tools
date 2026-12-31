//! Reading Rust source, for the tests that check it. What cannot be read is an error, never skipped.

use std::fs;
use std::path::{Path, PathBuf};

/// The `.rs` files under `dir`, without what is hidden, Cargo's `target` and `node_modules`.
pub fn rust_files(dir: &Path) -> Result<Vec<PathBuf>, String> {
    let cannot = |err: std::io::Error| format!("{} cannot be read: {err}", dir.display());
    let mut files = Vec::new();
    for entry in fs::read_dir(dir).map_err(cannot)? {
        let path = entry.map_err(cannot)?.path();
        let name = path.file_name().unwrap_or_default().to_string_lossy();
        if name.starts_with('.') {
            continue;
        }
        let is_build = name == "target" && dir.join("Cargo.toml").is_file();
        if path.is_dir() {
            if !is_build && name != "node_modules" {
                files.extend(rust_files(&path)?);
            }
        } else if name.ends_with(".rs") {
            files.push(path);
        }
    }
    files.sort();
    Ok(files)
}

pub fn read(path: &Path) -> Result<String, String> {
    fs::read_to_string(path).map_err(|err| format!("{} cannot be read: {err}", path.display()))
}

/// The words and punctuation of Rust source, `::` as one. Comments are gone, and a string literal is
/// one token that begins with `"`, so nothing inside it is taken for code.
pub fn tokens(source: &str) -> Vec<String> {
    let chars: Vec<char> = source.chars().collect();
    let is = |at: usize, wanted: char| chars.get(at) == Some(&wanted);
    let is_word = |at: usize| {
        chars
            .get(at)
            .is_some_and(|c| c.is_alphanumeric() || *c == '_')
    };
    let text = |from: usize, to: usize| chars[from..to.min(chars.len())].iter().collect::<String>();
    // Where the first `end` that no backslash escapes is.
    let find = |mut at: usize, end: char| {
        while at < chars.len() && chars[at] != end {
            at += if chars[at] == '\\' { 2 } else { 1 };
        }
        at
    };
    let mut tokens = Vec::new();
    let mut at = 0;
    while at < chars.len() {
        let start = at;
        if is(at, '/') && is(at + 1, '/') {
            while at < chars.len() && chars[at] != '\n' {
                at += 1;
            }
        } else if is(at, '/') && is(at + 1, '*') {
            let mut depth = 1;
            at += 2;
            while depth > 0 && at < chars.len() {
                let (opens, closes) = (
                    is(at, '/') && is(at + 1, '*'),
                    is(at, '*') && is(at + 1, '/'),
                );
                depth = depth + i32::from(opens) - i32::from(closes);
                at += if opens || closes { 2 } else { 1 };
            }
        } else if is(at, '"') {
            at = find(at + 1, '"') + 1;
            tokens.push(text(start, at - 1));
        } else if is(at, '\'') {
            // A lifetime is only its quote.
            let is_char = is(at + 1, '\\') || is(at + 2, '\'');
            at = if is_char {
                find(at + 1, '\'') + 1
            } else {
                at + 1
            };
        } else if is_word(at) {
            while is_word(at) {
                at += 1;
            }
            let word = text(start, at);
            let hashes = chars[at..].iter().take_while(|c| **c == '#').count();
            if matches!(word.as_str(), "r" | "br" | "cr") && is(at + hashes, '"') {
                // A raw string ends at a quote followed by as many hashes as it began with.
                let open = at + hashes;
                let closes =
                    |at: &usize| is(*at, '"') && (1..=hashes).all(|hash| is(at + hash, '#'));
                let end = (open + 1..chars.len()).find(closes).unwrap_or(chars.len());
                tokens.push(text(open, end));
                at = end + 1 + hashes;
            } else if word == "r" && hashes == 1 {
                // A raw identifier: the name follows the `r#`.
                at += 1;
            } else {
                tokens.push(word);
            }
        } else {
            at += if is(at, ':') && is(at + 1, ':') { 2 } else { 1 };
            if !chars[start].is_whitespace() {
                tokens.push(text(start, at));
            }
        }
    }
    tokens
}
